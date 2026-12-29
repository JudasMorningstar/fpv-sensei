#!/usr/bin/env python3
"""Feedback between drill runs, and progress across sessions.

During a drill the coach stays quiet (mid-run cues come too late to act on). Instead, after each
run the logger says one plain sentence about it, naming places on the course ("the right gap",
"the turnaround"), and now and then one tip about your trouble spot for the next run.

Usage:
  python3 progress.py            every race you've flown: one line per session, oldest first
  python3 progress.py slalom     only races whose name contains "slalom"
  python3 progress.py sections slalom   latest session, section by section, vs your best clean run
"""
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import tracks

DRILLS_DIR = Path(__file__).parent / "tracks"
SESSION_GAP_S = 20 * 60     # flights further apart than this belong to different sessions
TIP_WINDOW = 6              # the tip looks at your last this-many runs
TIP_MIN = 3                 # a place needs at least this many problems in the window to be the trouble spot
TIP_EVERY = 3               # at most one tip every this-many runs

ENDED = {"floor": "Down", "ceiling": "Hit the ceiling", "wall/object": "Hit a wall"}
TIPS = {
    "floor": "Most of your floor touches are {place}. Go in higher.",
    "ceiling": "You keep touching the ceiling {place}. Stay a little lower.",
    "wall/object": "Most crashes are {place}. Slow down before it.",
}
NUMBER_WORDS = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]


# ---- naming places on the course ----------------------------------------------------------

_drills = None


def _drill(race):
    """Our info for one of fpv-sensei's drills (tracks/<drill>/drill.json), or {} for other races."""
    global _drills
    if _drills is None:
        _drills = {}
        for f in DRILLS_DIR.glob("*/drill.json"):
            info = json.loads(f.read_text())
            _drills[info["race_id"]] = info
    return _drills.get(race["id"], {})


def added(race):
    """When one of our drills was created (None for other races)."""
    a = _drill(race).get("added")
    return datetime.strptime(a, "%Y-%m-%d %H:%M") if a else None


def _places(race):
    """Spoken name of each checkpoint passage (None for races that aren't ours)."""
    return _drill(race).get("places")


def place(race, k):
    """Where on the course you are after passing checkpoint index k (-1 = not started yet)."""
    order = race["order"]
    turn = next((i for i in range(len(order) - 1) if order[i] == order[i + 1]), None)
    if k < 0:
        return "before the start"
    if k >= len(order) - 1:
        return "after the finish"
    if k == turn:
        return "at the turnaround"
    names = _places(race)
    where = f"after the {names[k]}" if names else f"after checkpoint {k + 1}"
    return where + (" on the way back" if turn is not None and k > turn else "")


def _passed_before(s, t):
    return max((h[0] for h in s["hits"] if h[1] <= t), default=-1)


def problems(s):
    """Everything that went wrong in a run, as (kind, place). Works on live scores and stored runs."""
    if "problems" in s:
        return [tuple(p) for p in s["problems"]]
    race = s["race"]
    out = [(kind, place(race, _passed_before(s, t))) for kind, t in s["touch_at"]]
    if not s["finished"] and s["end"]:
        out.append((s["end"]["kind"], place(race, _passed_before(s, s["t0"] + s["end"]["t"]))))
    return out


# ---- what to say after a run --------------------------------------------------------------

def _count(n, word):
    """'two floor touches' (word ends in 'touch')."""
    return f"{NUMBER_WORDS[n] if n < len(NUMBER_WORDS) else n} {word}{'es' if n != 1 else ''}"


def _touch_phrase(s):
    where = Counter(p for kind, p in problems(s) if kind == "floor")
    n = sum(where.values())
    parts = []
    if n:
        top = where.most_common(2)
        if len(top) == 1:
            lead = "both " if n == 2 else "all " if n > 2 else ""
            parts.append(f"{_count(n, 'floor touch')}, {lead}{top[0][0]}")
        else:
            parts.append(f"{_count(n, 'floor touch')}, {top[0][0]} and {top[1][0]}")
    if s["touches"]["ceiling"]:
        parts.append(_count(s["touches"]["ceiling"], "ceiling touch"))
    return "; ".join(parts)


def sentence(s, earlier):
    """One plain sentence about this run. earlier = this session's previous runs on the same race."""
    if s["finished"]:
        secs = round(s["time"])
        if not any(s["touches"].values()):
            clean = 1 + sum(e["finished"] and not any(e["touches"].values()) for e in earlier)
            best = all(s["time"] < e["time"] for e in earlier if e["finished"])
            return (f"Clean run, {secs} seconds. "
                    + ("Your first clean run this session." if clean == 1 else f"That's {clean} clean runs this session.")
                    + (" New best time." if best and any(e["finished"] for e in earlier) else ""))
        return f"Finished in {secs} seconds, {_touch_phrase(s)}."
    if s["reached"] == s["total"]:
        names = _places(s["race"])
        missed = Counter(f"the {names[k - 1]}" if names else f"checkpoint {k}" for k in s["missed"])
        said = [m + (" twice" if n == 2 else f" {n} times" if n > 2 else "") for m, n in missed.items()]
        return f"Reached the end, but missed {' and '.join(said)}."
    if s["end"]:
        return f"{ENDED[s['end']['kind']]} {place(s['race'], s['reached'] - 1)}."
    return f"Run stopped {place(s['race'], s['reached'] - 1)}."


def trouble_spot(runs, window=TIP_WINDOW):
    """(kind, place, count) that went wrong most in the last `window` runs (None = all), or None."""
    c = Counter(p for s in runs[-window if window else 0:] for p in problems(s))
    if not c:
        return None
    (kind, where), n = c.most_common(1)[0]
    return (kind, where, n) if n >= TIP_MIN else None


def stats(runs):
    fin = [s for s in runs if s["finished"]]
    return {"runs": len(runs), "finished": len(fin),
            "clean": sum(not any(s["touches"].values()) for s in fin),
            "best": min((s["time"] for s in fin), default=None)}


class Session:
    """Keeps this logger session's drill runs, and decides what to say after each one."""

    def __init__(self):
        self.runs = defaultdict(list)      # race id -> scores, in order
        self.last_tip = {}                 # race id -> (tip, run number it was given at)
        self.started = datetime.now()
        self.rank = {}                     # race name -> best ladder rank so far (incl. this session)
        self.pilot = None                  # pilot rank so far (incl. this session)

    def _rank_up(self, s):
        """'New rank: Silver on the Garage Line.' the first time this session earns a higher rank."""
        import ladder
        import runs
        step = next((x for x in ladder.LADDER if x["race"] == s["race"]["name"]), None)
        if not step:
            return None
        if step["race"] not in self.rank:      # best rank before this session started
            past = sessions_for(s["race"], before=self.started)
            best = None
            for _, rs in past:
                r = ladder.session_rank(step, rs)
                best = r if ladder._better(r, best) else best
            self.rank[step["race"]] = best
        upto = runs._start(Path(s["path"])) or datetime.now()
        now_runs = [r for r in runs.load() if r["race_id"] == s["race"]["id"]
                    and self.started.replace(second=0, microsecond=0) <= datetime.fromisoformat(r["start"]) <= upto]
        r = ladder.session_rank(step, now_runs)
        said = []
        if ladder._better(r, self.rank[step["race"]]):
            self.rank[step["race"]] = r
            said.append(f"New rank: {r} on the {step['short']}.")
        p = self._pilot_up()
        if p:
            said.append(p)
        return " ".join(said) or None

    def _pilot_up(self):
        """"You're now a Gap Threader." the first time this session earns a higher pilot rank."""
        import ladder
        names = [n for n, _ in ladder.PILOT_RANKS]
        sessions = ladder.sessions_by_race()
        if self.pilot is None:                 # pilot rank before this session started
            before = {race: [(t, rs) for t, rs in ss if t < self.started] for race, ss in sessions.items()}
            self.pilot = ladder.pilot_rank(before)["rank"]
        now = ladder.pilot_rank(sessions)["rank"]
        if names.index(now) > names.index(self.pilot):
            self.pilot = now
            return f"You're now a {now}."
        return None

    def add(self, s):
        """Returns (sentence, tip or None, status line)."""
        rid = s["race"]["id"]
        earlier = self.runs[rid]
        said = sentence(s, earlier)
        try:
            up = self._rank_up(s)
        except Exception:                  # ranks are a bonus; never break the feedback
            up = None
        if up:
            said = f"{said} {up}"
        earlier.append(s)
        tip = None
        spot = trouble_spot(earlier)
        if spot:
            text = TIPS[spot[0]].format(place=spot[1])
            prev = self.last_tip.get(rid)
            if not prev or len(earlier) - prev[1] >= TIP_EVERY:
                tip = text
                self.last_tip[rid] = (text, len(earlier))
        st = stats(earlier)
        status = (f"{s['race']['name']} this session: {st['runs']} runs, {st['finished']} finished, "
                  f"{st['clean']} clean" + (f", best {st['best']:.1f} s" if st["best"] else "")
                  + (f". Trouble spot: {spot[1]} ({spot[0].split('/')[0]}, {spot[2]}x in the last {min(len(earlier), TIP_WINDOW)} runs)" if spot else ""))
        return said, tip, status

    def report(self):
        """End-of-session summary, compared with your previous session on each race."""
        if not self.runs:
            return ""
        lines = ["", "Session summary"]
        for rid, runs in self.runs.items():
            race = runs[0]["race"]
            now = stats(runs)
            lines.append(f"  {race['name']}: {_fmt(now)}")
            past = sessions_for(race, before=self.started)
            if past:
                lines.append(f"    previous session ({past[-1][0]:%d %b %H:%M}): {_fmt(stats(past[-1][1]))}")
            spot = trouble_spot(runs, window=None)
            if spot:
                lines.append(f"    trouble spot: {spot[1]} ({spot[0].split('/')[0]})")
        prof = self.check_profile()
        if prof:
            import curriculum
            now, before = prof
            lines += ["", "Skill profile (Minus Two Check)" + (" vs your previous Check" if before else "")]
            lines += curriculum.profile_lines(now, before)
        return "\n".join(lines)

    def check_profile(self):
        """(this session's skill profile, previous Check session's) if you flew the Check, else None."""
        import curriculum
        import runs
        race = next((rs[0]["race"] for rs in self.runs.values() if rs[0]["race"]["name"] == curriculum.CHECK_RACE), None)
        if not race:
            return None
        since = self.started.replace(second=0, microsecond=0)
        recs = [r for r in runs.load() if r["race_id"] == race["id"] and datetime.fromisoformat(r["start"]) >= since]
        past = sessions_for(race, before=self.started)
        return curriculum.profile(recs), (curriculum.profile(past[-1][1]) if past else None)

    def spoken(self):
        """A short line for the end of the session ('' if there's nothing to add)."""
        try:
            prof = self.check_profile()
        except Exception:
            return ""
        if not prof:
            return ""
        import curriculum
        w = curriculum.weakest(prof[0])
        return f"Your weakest skill today: {curriculum.SKILLS[w][0].lower()}." if w else ""


def _fmt(st):
    return (f"{st['runs']} runs, {st['finished']} finished, {st['clean']} clean"
            + (f", best {st['best']:.1f} s" if st["best"] else ""))


# ---- history ------------------------------------------------------------------------------

def sessions_for(race, before=None, races=None):
    """Your sessions on this race, oldest first: [(start time, [run records])]."""
    import runs
    out, last = [], None
    for r in runs.load(races):
        if r["race_id"] != race["id"]:
            continue
        t = datetime.fromisoformat(r["start"])
        if before and t >= before:
            continue
        if last is None or (t - last).total_seconds() > SESSION_GAP_S:
            out.append((t, []))
        out[-1][1].append(r)
        last = t
    return out


def print_sections(race, hist):
    """Latest session, section by section, against your best clean run."""
    import runs
    every = [r for _, rs in hist for r in rs]
    ref = runs.best_run(every)
    t, latest = hist[-1]
    table = runs.section_table(latest, ref)
    print(f"\n{race['name']}: session {t:%d %b %H:%M} ({len(latest)} runs), section by section, worst first")
    if ref:
        print(f"  compared with your best clean run ({Path(ref['file']).stem}, {ref['time']:.1f} s)")
    print(f"  {'section':<42}{'problems':>10}{'lowest point':>15}{'sink':>12}{'speed':>12}{'wobble':>12}")
    print(f"  {'':<42}{'per run':>10}{'you / best':>15}{'you / best':>12}{'you / best':>12}{'you / best':>12}")
    for x in table:
        r = x["ref"] or {}
        best = lambda key, fmt: format(r[key], fmt) if key in r else "-"
        print(f"  {x['place']:<42}{x['trouble']:>10.2f}"
              f"{x['min_h']:>8.2f} / {best('min_h', '.2f'):<5}"
              f"{-x['sink']:>5.1f} / {best('sink', '.1f').lstrip('-'):<5}"
              f"{x['speed']:>5.0f} / {best('speed', '.0f'):<5}"
              f"{'-' if x['wobble'] is None else format(x['wobble'], '.0f'):>5} / "
              f"{'-' if r.get('wobble') is None else format(r['wobble'], '.0f'):<5}")
    print("  problems per run = floor/ceiling touches + crashes, per time you flew that section")
    print("  lowest point in m, sink = fastest drop in m/s, speed = typical km/h,")
    print("  wobble = height wandering on straight passes in cm (- = no straight pass there)")


def main():
    args = sys.argv[1:]
    detail = bool(args) and args[0] == "sections"
    want = " ".join(args[1:] if detail else args).lower()
    races = tracks.load_races()
    for race in [r for r in races if want in r["name"].lower()]:
        hist = sessions_for(race, races=races)
        if not hist:
            continue
        if detail:
            print_sections(race, hist)
            continue
        print(f"\n{race['name']}")
        print("  session            runs  finished  clean  best      trouble spot")
        for t, runs_ in hist:
            st, spot = stats(runs_), trouble_spot(runs_, window=None)
            best = f"{st['best']:.1f} s" if st["best"] else "-"
            print(f"  {t:%d %b %H:%M}       {st['runs']:4}  {st['finished']:8}  {st['clean']:5}  {best:<8}  "
                  + (f"{spot[1]} ({spot[0].split('/')[0]})" if spot else ""))


if __name__ == "__main__":
    main()
