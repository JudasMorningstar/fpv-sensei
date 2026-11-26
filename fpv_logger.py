#!/usr/bin/env python3
"""
FPV Coach - Phase 1 logger for Liftoff telemetry.

Listens for Liftoff's UDP telemetry stream and writes every flight to its own CSV
in ./sessions/<date>/. A new flight starts whenever Liftoff's timestamp resets
(crash / reset / new map) or the stream goes quiet for a few seconds.

Matches this TelemetryConfiguration.json StreamFormat (order matters):
  Timestamp, Position, Attitude, Velocity, Gyro, Input  -> 18 floats, 72 bytes per packet

Usage:
  python3 fpv_logger.py               # listen on 127.0.0.1:9001
  python3 fpv_logger.py --port 9001 --out sessions
  python3 fpv_logger.py --coach       # also speak live coaching cues (see coach.py)
  python3 fpv_logger.py --coach --with-liftoff   # stop by itself when Liftoff quits (start_coach.sh)
Stop with Ctrl+C.

No dependencies beyond the Python standard library.
"""

import argparse
import csv
import math
import socket
import struct
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

FIELDS = [
    "t",                                  # Timestamp (s since drone reset)
    "pos_x", "pos_y", "pos_z",            # Position (m) - Unity: Y is up
    "att_x", "att_y", "att_z", "att_w",   # Attitude quaternion
    "vel_x", "vel_y", "vel_z",            # Velocity (m/s) - vel_y is climb/sink rate
    "gyro_pitch", "gyro_roll", "gyro_yaw",  # Angular velocity
    "thr", "yaw", "pitch", "roll",        # Stick inputs
]
PACKET = struct.Struct("<" + "f" * len(FIELDS))  # little-endian floats
IDLE_GAP_S = 3.0        # no packets this long -> close the flight
MIN_FLIGHT_S = 2.0      # throw away flights shorter than this (instant crashes / menu blips)
LIFTOFF_CHECK_S = 3.0   # --with-liftoff: look for the Liftoff process this often
LIFTOFF_WAIT_S = 180.0  # --with-liftoff: give up if Liftoff hasn't started within this long


def liftoff_running():
    """Is the Liftoff game open? (its macOS process is called 'Liftoff')"""
    return subprocess.run(["pgrep", "-x", "Liftoff"], capture_output=True).returncode == 0


def bank_angle_deg(qx, qy, qz, qw):
    """Tilt of the drone away from level (0 = flat, 90 = on its side), from the quaternion.
    Unity up axis is Y, so tilt = angle between the drone's local up and world up."""
    up_y = 1 - 2 * (qx * qx + qz * qz)
    return math.degrees(math.acos(max(-1.0, min(1.0, up_y))))


class Flight:
    def __init__(self, out_dir: Path):
        self.started = datetime.now()
        day_dir = out_dir / self.started.strftime("%Y-%m-%d")
        day_dir.mkdir(parents=True, exist_ok=True)
        self.path = day_dir / f"flight_{self.started.strftime('%H%M%S')}.csv"
        self.f = open(self.path, "w", newline="")
        self.w = csv.writer(self.f)
        self.w.writerow(FIELDS)
        self.rows = 0
        self.first_t = None
        self.last_t = None
        self.min_y = math.inf
        self.max_y = -math.inf

    def add(self, vals):
        self.w.writerow([f"{v:.5f}" for v in vals])
        self.rows += 1
        t, y = vals[0], vals[2]
        if self.first_t is None:
            self.first_t = t
        self.last_t = t
        self.min_y = min(self.min_y, y)
        self.max_y = max(self.max_y, y)

    @property
    def duration(self):
        return 0.0 if self.first_t is None else self.last_t - self.first_t

    def close(self):
        self.f.close()
        if self.duration < MIN_FLIGHT_S:
            self.path.unlink(missing_ok=True)
            return False
        hz = self.rows / self.duration if self.duration else 0
        print(f"\n  saved {self.path}  "
              f"{self.duration:.1f}s, {self.rows} samples (~{hz:.0f} Hz), "
              f"height {self.min_y:.1f}..{self.max_y:.1f} m")
        return True


def main():
    ap = argparse.ArgumentParser(description="Log Liftoff telemetry to CSV")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=9001)
    ap.add_argument("--out", default="sessions")
    ap.add_argument("--coach", action="store_true", help="speak live coaching cues (coach.py)")
    ap.add_argument("--space", choices=["indoor", "outdoor"],
                    help="force the coach's indoor/outdoor profile (default: decided from the map)")
    ap.add_argument("--with-liftoff", action="store_true",
                    help="end the session and stop when Liftoff quits (used by start_coach.sh)")
    args = ap.parse_args()

    out_dir = Path(args.out)
    try:  # pick up any replays saved in Liftoff since last time (never block logging on it)
        from import_replays import import_all
        new = import_all(quiet=True)
        if new:
            print(f"Imported {len(new)} new Liftoff replay(s) into sessions/")
    except Exception as e:
        print(f"(replay import skipped: {e})")
    coach = None
    if args.coach:
        from coach import Coach
        coach = Coach(space=args.space)
    try:   # races on this Mac, for scoring drill runs and feedback between them
        import progress
        import tracks
        races, session = tracks.load_races(), progress.Session()
    except Exception as e:
        races, session = [], None
        print(f"(race scoring off: {e})")

    def end_flight(f):
        kept = f.close()
        if coach:
            coach.end(keep=kept)
            if kept:
                try:
                    from debrief import summarize
                    print("\n" + summarize(str(f.path), space=args.space) + "\n")
                except Exception as e:      # never let the debrief stop the logger
                    print(f"(debrief failed: {e})")
        if kept and session:
            try:
                s = tracks.score(f.path, races)
                if s:
                    said, tip, status = session.add(s)
                    print(tracks.result_line(s))
                    print(f"  Coach: {said}" + (f" {tip}" if tip else ""))
                    print(f"  {status}\n")
                    if coach:
                        coach.voice.say(said + (f" {tip}" if tip else ""), interrupt=True)
            except Exception as e:
                print(f"(race scoring failed: {e})")
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((args.host, args.port))
    sock.settimeout(0.5)
    print(f"Listening on {args.host}:{args.port} - start flying in Liftoff (Ctrl+C to stop)")
    if coach:
        coach.voice.say("Coach ready.")
    started, last_check, liftoff_seen = time.time(), 0.0, False
    live = sys.stdout.isatty()

    flight = None
    last_packet = 0.0
    bad_size_warned = False
    last_print = 0.0

    try:
        while True:
            if args.with_liftoff and time.time() - last_check > LIFTOFF_CHECK_S:
                last_check = time.time()
                if liftoff_running():
                    liftoff_seen = True
                elif liftoff_seen:
                    print("\nLiftoff closed - ending the session.")
                    break
                elif last_check - started > LIFTOFF_WAIT_S:
                    print("\nLiftoff didn't start - stopping.")
                    break
            try:
                data, _ = sock.recvfrom(1024)
            except socket.timeout:
                if flight and time.time() - last_packet > IDLE_GAP_S:
                    end_flight(flight)
                    flight = None
                continue

            if len(data) != PACKET.size:
                if not bad_size_warned:
                    print(f"\n! Got {len(data)}-byte packets, expected {PACKET.size}. "
                          f"Check StreamFormat in TelemetryConfiguration.json matches this script.")
                    bad_size_warned = True
                continue

            vals = PACKET.unpack(data)
            now = time.time()
            last_packet = now

            # Liftoff resets its timestamp when the drone resets -> new flight
            if flight and flight.last_t is not None and vals[0] < flight.last_t - 0.05:
                end_flight(flight)
                flight = None
            if flight is None:
                flight = Flight(out_dir)
                if coach:
                    coach.start(flight.path.with_name(flight.path.stem + "_cues.csv"))

            flight.add(vals)
            if coach:
                coach.feed(vals)

            if live and now - last_print > 0.1:  # live readout, 10x/s (not when logging to a file)
                bank = bank_angle_deg(*vals[4:8])
                vx, vy, vz = vals[8:11]
                speed_kmh = math.sqrt(vx * vx + vy * vy + vz * vz) * 3.6
                sys.stdout.write(
                    f"\r  t {vals[0]:6.1f}s  height {vals[2]:6.1f} m  climb {vy:+5.1f} m/s  "
                    f"speed {speed_kmh:5.1f} km/h  tilt {bank:5.0f}°  thr {vals[14]:+.2f}   "
                )
                sys.stdout.flush()
                last_print = now
    except KeyboardInterrupt:
        pass
    finally:
        if flight:
            end_flight(flight)
        sock.close()
        if session and session.runs:
            print(session.report())
            try:                     # the picture of this session, opened in the browser
                import report
                out = report.build()
                if out:
                    print(f"\nReport: {out}")
                    subprocess.run(["open", str(out)])
                    if coach:          # let the last run's sentence finish first
                        if coach.voice.proc:
                            coach.voice.proc.wait()
                        coach.voice.say(" ".join(x for x in ("Session over.", session.spoken(),
                                                             "Your report is open.") if x))
                        coach.voice.proc and coach.voice.proc.wait()
            except Exception as e:
                print(f"(report failed: {e})")
        print("\nStopped.")


if __name__ == "__main__":
    main()
