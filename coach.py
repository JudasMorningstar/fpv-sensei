#!/usr/bin/env python3
"""Phase 2.5: realtime voice coach.

Fed one telemetry packet at a time (same 18 values as fpv_logger.py). Speaks short cues with
macOS `say` and writes every cue to <flight>_cues.csv next to the flight CSV.

Cues:
  "Throttle"         banked turn and sinking            (live, once per turn)
  "Clean turn" /     verdict when a banked turn ends
  "Lost N metres"
  "Height"           close to the ground and sinking
  "Smooth"           a stick moved too abruptly
  "Hold speed"       speed drifting during a straight pass

Indoors (a map in tracks.INDOOR_MAPS, or --space indoor) a turn only counts as clean if it lost
under 0.3 m, because a garage has about 2 m of room, not 20.

On a drill (once you fly through a race's start box) the coach goes quiet: mid-run cues come too
late to act on, so feedback is given between runs instead (see progress.py). Cues are still logged.

Cues from Joshua Bardwell's Learn to Fly lessons. Each is off until its lesson points are
verified (python3 knowledge.py):
  "Lean into the turn"  path turning but sliding sideways (skid)    L5.5, L5.9, L6.5
  "Keep moving"         stopped in the air                          L3.6
  "Safety position"     drifting sideways/backwards at low speed     L4.7

Live:   python3 fpv_logger.py --coach
Replay: python3 coach.py [--preview] [--space indoor|outdoor] sessions/<date>/flight_x.csv   (prints the cues it would have spoken;
        --preview also shows Bardwell cues that are still waiting on verification)
"""
import csv
import math
import subprocess
import sys
from collections import deque

import knowledge
import tracks
from analysis.load import bank_deg, tilt_deg

# Turns (matches detect_height_loss.py)
TURN_BANK_DEG = 25.0
TURN_EXIT_BANK_DEG = 20.0    # hysteresis so a wobble at 25 deg doesn't split a turn
MIN_TURN_SPEED = 3.0         # m/s horizontal
MIN_TURN_S = 0.5
MIN_HEADING_CHANGE = 20.0    # deg
DESCENT_ENTRY_MS = 1.5       # already sinking this fast at entry -> deliberate descent, ignore
SINK_CUE_MS = 1.0            # sinking faster than this mid-turn -> "Throttle"
SINK_CUE_HOLD_S = 0.3
LOSS_LIMIT_M = 1.0           # verdict: lost more than this -> "Lost N metres"

# Ground
LOW_HEIGHT_M = 1.5           # above the launch height
LOW_TIME_TO_GROUND_S = 0.5   # at this sink rate you'd hit the ground within this long
CUE_RATE_WPM = 230            # live cues are spoken this fast (words/min) so they finish quickly
LOW_MIN_SPEED = 2.0          # m/s horizontal; slower than this is probably a landing

# Sticks (roll/pitch/yaw, full range -1..1). Your p99 today was ~2/s.
STICK_RATE_LIMIT = 3.5       # stick units per second, measured over STICK_WINDOW_S
STICK_WINDOW_S = 0.1

# Speed passes
PASS_MAX_BANK_DEG = 15.0
PASS_MIN_SPEED = 5.0         # m/s
PASS_SETTLE_S = 1.5          # ignore the acceleration at the start of a pass
PASS_WINDOW_S = 2.0
PASS_DRIFT = 0.30            # (max - min) / mean over the window

# Skid (Lesson 5) - matches detect_coordination.py
SKID_MIN_SPEED = 15 / 3.6    # m/s; slower turns may be indoor yaw pivots (Lesson 7), not judged
SKID_TURN_RATE_DPS = 25.0
SKID_RATE_WINDOW_S = 0.3
SKID_DEG = 30.0
SKID_HOLD_S = 0.4
BACKWARDS_DEG = 100.0        # sideslip past this = moving sideways-to-backwards

# Low-speed control (Lessons 3 and 4)
AIRBORNE_M = 0.3             # above launch height
HOVER_SPEED = 0.5            # m/s horizontal
HOVER_HOLD_S = 2.5
DRIFT_MIN_SPEED, DRIFT_MAX_SPEED = 1.0, 5.0
DRIFT_HOLD_S = 0.7
FLIP_TILT_DEG = 100.0

# Indoor profile: replaces the matching values above when flying indoors.
INDOOR = {
    "LOSS_LIMIT_M": 0.3,           # a turn that loses more than this is "Lost height" (2 m garage)
}

# Talking
GLOBAL_COOLDOWN_S = 3.0      # never speak more often than this
CUE_COOLDOWN_S = 6.0         # same cue not repeated sooner than this
PRIORITY = {"Throttle": 0, "Height": 0, "backwards": 1, "turn": 1, "lean": 1,
            "Smooth": 2, "hovering": 2, "Hold speed": 3}
GATED = {"lean": "cue: Lean into the turn", "hovering": "cue: Keep moving",
         "backwards": "cue: Safety position"}


class Voice:
    """Non-blocking macOS `say`. Drops a cue if the previous one is still being spoken."""

    def __init__(self, enabled=True):
        self.enabled = enabled
        self.proc = None

    def say(self, text, interrupt=False):
        """interrupt: stop whatever is being said (for the run summary, which must not be dropped)."""
        if not self.enabled:
            return True
        if self.proc and self.proc.poll() is None:
            if not interrupt:
                return False
            self.proc.terminate()
        # short live cues are sped up; the between-run sentences use the voice's natural pace
        rate = [] if interrupt else ["-r", str(CUE_RATE_WPM)]
        self.proc = subprocess.Popen(["say", *rate, text],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True


class Coach:
    def __init__(self, voice=None, echo=True, check_sticks=True, gate=True, pace=True, space=None):
        """gate: only use Bardwell cues whose lesson points are verified.
        pace: apply the talking cooldowns (off when the debrief just wants every event).
        space: "indoor" / "outdoor" to force a profile; None = decide from the spawn point."""
        self.voice = voice or Voice()
        self.check_sticks = check_sticks   # off for 10 Hz replays: too coarse to judge
        self.echo = echo
        self.pace = pace
        kb = knowledge.load()
        self.enabled = {key: (not gate) or knowledge.feature_on(f, kb) for key, f in GATED.items()}
        self.cue_file = None
        self.space_forced = space
        try:
            self.races = tracks.load_races()
        except Exception:            # no Liftoff folders: still coach, just never in drill mode
            self.races = []
        self.reset()

    # ---- flight lifecycle -------------------------------------------------------------

    def start(self, cue_path=None):
        """Call when a new flight starts. cue_path: where to write the cue log (optional)."""
        self.end()
        self.reset()
        if cue_path:
            self.cue_path = cue_path
            self.cue_file = open(cue_path, "w", newline="")
            self.cue_writer = csv.writer(self.cue_file)
            self.cue_writer.writerow(["t", "cue", "detail"])

    def end(self, keep=True):
        if self.cue_file:
            self.cue_file.close()
            self.cue_file = None
            if not keep:
                self.cue_path.unlink(missing_ok=True)

    def reset(self):
        self.events = []           # (t, key, text, detail) for every cue that fired
        self.ground_y = None
        self.headings = deque()    # (t, unwrapped path heading) for turn rate
        self.skid_since = self.hover_since = self.drift_since = None
        self.last_spoken = -math.inf
        self.last_by_cue = {}
        self.turn = None
        self.sink_since = None
        self.sticks = deque()      # (t, roll, pitch, yaw)
        self.speeds = deque()      # (t, speed) while in a straight pass
        self.pass_start = None
        self.heading_prev = None
        self.heading_unwrapped = 0.0
        self.space = self.space_forced or "outdoor"
        self.p = self._profile(self.space)
        self.start_boxes = []      # start box of every race that begins at this spawn
        self.on_drill = False      # flew through one of them: stay quiet for the rest of the run
        self.prev_pos = None

    # ---- per packet -------------------------------------------------------------------

    def feed(self, v):
        t, y = v[0], v[2]
        qx, qy, qz, qw = v[4:8]
        vx, vy, vz = v[8:11]
        roll, pitch, yaw = v[17], v[16], v[15]
        speed = math.hypot(vx, vz)
        bank = bank_deg(qx, qy, qz, qw)
        heading = self._heading(vx, vz, speed)
        if self.ground_y is None:            # first packet: where are we?
            self.ground_y = y
            x, z = v[1], v[3]
            self.space = self.space_forced or tracks.space_at(x, z, self.races)
            self.p = self._profile(self.space)
            self.start_boxes = tracks.start_boxes_at(x, z, self.races)

        self._turns(t, y, vy, bank, speed, heading)
        self._ground(t, y, vy, speed)
        if self.check_sticks:
            self._sticks(t, roll, pitch, yaw)
        self._speed(t, bank, speed)
        self._slip(t, y, speed, heading, qx, qy, qz, qw)
        if self.start_boxes and not self.on_drill:
            pos = {"t": t, "pos_x": v[1], "pos_y": y, "pos_z": v[3]}
            if self.prev_pos and any(tracks.crossed(self.prev_pos, pos, b) for b in self.start_boxes):
                self.on_drill = True
            self.prev_pos = pos

    @staticmethod
    def _profile(space):
        p = {"LOW_TIME_TO_GROUND_S": LOW_TIME_TO_GROUND_S, "LOSS_LIMIT_M": LOSS_LIMIT_M,
             "SINK_CUE_MS": SINK_CUE_MS}
        if space == "indoor":
            p.update(INDOOR)
        return p

    def _heading(self, vx, vz, speed):
        self.heading_prev_v = (vx, vz)
        if speed < 0.5:              # heading is noise when hovering
            return self.heading_unwrapped
        h = math.degrees(math.atan2(vx, vz))
        if self.heading_prev is not None:
            d = h - self.heading_prev
            d -= 360.0 if d > 180 else -360.0 if d < -180 else 0.0
            self.heading_unwrapped += d
        self.heading_prev = h
        return self.heading_unwrapped

    def _turns(self, t, y, vy, bank, speed, heading):
        tr = self.turn
        if tr is None:
            if bank > TURN_BANK_DEG and speed > MIN_TURN_SPEED:
                self.turn = {"t0": t, "y0": y, "low": y, "h0": heading,
                             "descent": vy < -DESCENT_ENTRY_MS, "cued": False}
                self.sink_since = None
            return
        if bank > TURN_EXIT_BANK_DEG and speed > MIN_TURN_SPEED:
            tr["low"] = min(tr["low"], y)
            if not tr["descent"] and not tr["cued"]:
                if vy < -self.p["SINK_CUE_MS"]:
                    self.sink_since = self.sink_since if self.sink_since is not None else t
                    if t - self.sink_since >= SINK_CUE_HOLD_S:
                        tr["cued"] = self._cue(t, "Throttle", f"sinking {vy:.1f} m/s, bank {bank:.0f}")
                else:
                    self.sink_since = None
            return
        # turn ended
        self.turn = None
        dur, turned = t - tr["t0"], abs(heading - tr["h0"])
        if tr["descent"] or dur < MIN_TURN_S or turned < MIN_HEADING_CHANGE:
            return
        loss = tr["y0"] - tr["low"]
        detail = f"{turned:.0f} deg, {dur:.1f}s, lost {loss:.1f} m"
        if loss > self.p["LOSS_LIMIT_M"]:
            n = round(loss)
            text = f"Lost {n} metre{'s' if n != 1 else ''}" if n >= 1 else "Lost height"
            self._cue(t, text, detail, key="turn")
        else:
            self._cue(t, "Clean turn", detail, key="turn")

    def _ground(self, t, y, vy, speed):
        h = y - self.ground_y
        if 0.2 < h < LOW_HEIGHT_M and vy < 0 and speed > LOW_MIN_SPEED and h / -vy < self.p["LOW_TIME_TO_GROUND_S"]:
            self._cue(t, "Height", f"{h:.1f} m up, sinking {vy:.1f} m/s")

    def _sticks(self, t, roll, pitch, yaw):
        s = self.sticks
        s.append((t, roll, pitch, yaw))
        while s and t - s[0][0] > STICK_WINDOW_S:
            s.popleft()
        if len(s) < 2 or t - s[0][0] < STICK_WINDOW_S * 0.8:
            return
        dt = t - s[0][0]
        names = ("roll", "pitch", "yaw")
        rates = [abs(s[-1][i + 1] - s[0][i + 1]) / dt for i in range(3)]
        worst = max(range(3), key=lambda i: rates[i])
        if rates[worst] > STICK_RATE_LIMIT:
            self._cue(t, "Smooth", f"{names[worst]} stick {rates[worst]:.1f}/s")

    def _speed(self, t, bank, speed):
        sp = self.speeds
        if bank > PASS_MAX_BANK_DEG or speed < PASS_MIN_SPEED:
            sp.clear()
            self.pass_start = None
            return
        if self.pass_start is None:
            self.pass_start = t
        if t - self.pass_start < PASS_SETTLE_S:
            return
        sp.append((t, speed))
        while sp and t - sp[0][0] > PASS_WINDOW_S:
            sp.popleft()
        if t - sp[0][0] < PASS_WINDOW_S * 0.9:
            return
        vals = [x[1] for x in sp]
        mean = sum(vals) / len(vals)
        drift = (max(vals) - min(vals)) / mean
        if drift > PASS_DRIFT:
            if self._cue(t, "Hold speed", f"{min(vals) * 3.6:.0f}-{max(vals) * 3.6:.0f} km/h"):
                sp.clear()

    def _slip(self, t, y, speed, heading, qx, qy, qz, qw):
        """Skids, backwards drift and hovering: the cues from Lessons 3, 4 and 5."""
        h = self.headings
        h.append((t, heading))
        while len(h) > 2 and t - h[1][0] >= SKID_RATE_WINDOW_S:
            h.popleft()
        rate = (h[-1][1] - h[0][1]) / (t - h[0][0]) if t > h[0][0] else 0.0
        airborne = y - self.ground_y > AIRBORNE_M
        upright = tilt_deg(qx, qz) < FLIP_TILT_DEG

        fx, fz = 2 * (qx * qz + qw * qy), 1 - 2 * (qx * qx + qy * qy)   # nose = local +Z
        slip = None
        if speed > 0.5 and math.hypot(fx, fz) > 0.3 and upright:
            travel = math.degrees(math.atan2(self.heading_prev_v[0], self.heading_prev_v[1]))
            slip = abs((travel - math.degrees(math.atan2(fx, fz)) + 180) % 360 - 180)

        def held(attr, cond, hold):
            if not cond:
                setattr(self, attr, None)
                return False
            if getattr(self, attr) is None:
                setattr(self, attr, t)
            return t - getattr(self, attr) >= hold

        if held("skid_since", slip is not None and speed >= SKID_MIN_SPEED
                and abs(rate) >= SKID_TURN_RATE_DPS and SKID_DEG < slip < BACKWARDS_DEG, SKID_HOLD_S):
            if self._cue(t, "Lean into the turn", f"sideslip {slip:.0f} deg, turning {abs(rate):.0f} deg/s", key="lean"):
                self.skid_since = None
        if held("drift_since", airborne and slip is not None and slip >= BACKWARDS_DEG
                and DRIFT_MIN_SPEED <= speed <= DRIFT_MAX_SPEED, DRIFT_HOLD_S):
            if self._cue(t, "Safety position", f"moving {slip:.0f} deg off the nose at {speed * 3.6:.0f} km/h", key="backwards"):
                self.drift_since = None
        if held("hover_since", airborne and upright and speed < HOVER_SPEED, HOVER_HOLD_S):
            if self._cue(t, "Keep moving", f"stopped {y - self.ground_y:.1f} m up", key="hovering"):
                self.hover_since = None

    # ---- speaking ---------------------------------------------------------------------

    def _cue(self, t, text, detail="", key=None):
        key = key or text
        if not self.enabled.get(key, True):
            return False
        urgent = PRIORITY.get(key, 9) == 0
        if self.pace and not urgent and t - self.last_spoken < GLOBAL_COOLDOWN_S:
            return False
        if t - self.last_by_cue.get(key, -math.inf) < CUE_COOLDOWN_S:
            return False
        quiet = self.on_drill
        if self.pace and not quiet and not self.voice.say(text) and not urgent:
            return False
        self.last_spoken = t
        self.last_by_cue[key] = t
        self.events.append((t, key, text, detail))
        if self.cue_file:
            self.cue_writer.writerow([f"{t:.2f}", text, detail + (" (drill: not spoken)" if quiet else "")])
        if self.echo and not quiet:
            sys.stdout.write(f"\n  >> {t:6.1f}s  {text:<14} {detail}\n")
            sys.stdout.flush()
        return True


def replay(path, preview=False, space=None):
    """Run a saved flight through the coach, as if it were live (no timing, just the cues)."""
    with open(path, newline="") as f:
        rows = list(csv.reader(f))
    header, rows = rows[0], rows[1:]
    if "vel_x" not in header:
        print(f"{path}: no velocity columns, run backfill_velocity.py first")
        return
    ts = sorted(float(b[0]) - float(a[0]) for a, b in zip(rows, rows[1:]))
    low_rate = ts[len(ts) // 2] > 0.03     # Liftoff replays are ~10 Hz, the UDP log ~100 Hz
    coach = Coach(voice=Voice(enabled=False), check_sticks=not low_rate, gate=not preview, space=space)
    coach.start()
    print(f"{path}" + ("  (10 Hz replay: 'Smooth' check off)" if low_rate else ""))
    for i, r in enumerate(rows):
        coach.feed([float(x) for x in r])
        if i == 0:
            print(f"  space: {coach.space}" + (f", drill spawn ({len(coach.start_boxes)} races)" if coach.start_boxes else ""))
    coach.end()


if __name__ == "__main__":
    args = sys.argv[1:]
    preview = "--preview" in args
    space = None
    if "--space" in args:
        space = args[args.index("--space") + 1]
        args = [a for a in args if a not in ("--space", space)]
    paths = [a for a in args if a != "--preview"]
    if not paths:
        print(__doc__)
        sys.exit(1)
    for p in paths:
        replay(p, preview, space)
