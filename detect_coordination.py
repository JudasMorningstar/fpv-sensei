#!/usr/bin/env python3
"""Phase 2: coordinated turns (roll vs yaw).

Sideslip = angle between where the nose points and where the drone is actually travelling
(horizontal plane). In a coordinated cinematic turn the camera looks where the drone goes:
  under 10 deg  coordinated
  10-30 deg     slipping (footage looks like it's drifting sideways)
  over 30 deg   skidding (yaw is doing the turning, the path isn't bending)

A turn = path heading changing faster than TURN_RATE_DPS for at least MIN_TURN_S, above
SPEED_FLOOR (sideslip means nothing when hovering), turning at least MIN_HEADING_CHANGE.
Tumbles and bounces (tilt past FLIP_TILT_DEG, or travelling backwards) are ignored. Also reports yaw-only time: yaw stick in
use with roll centred while the path is turning - a flat skid instead of a banked turn. Yaw on a
straight path is a deliberate style move (Bardwell Lesson 6, 5:22) and isn't counted.

Concepts and thresholds from liftoff-flight-analyzer (MIT, Harold Hormaechea):
https://github.com/HaroldHormaechea/liftoff-flight-analyzer

Usage: python3 detect_coordination.py [csv ...]     (default: every flight CSV in sessions/)
"""
import math
import sys
from pathlib import Path

from analysis.load import load_flight

TURN_RATE_DPS = 25.0
SPEED_FLOOR = 15 / 3.6       # m/s
MIN_TURN_S = 0.4
MIN_HEADING_CHANGE = 20.0    # deg
FLIP_TILT_DEG = 100.0
BACKWARDS_DEG = 120.0        # sideslip this big = going backwards (crash bounce), not a turn
RATE_WINDOW_S = 0.3          # turn rate measured over this span (smooths 10 Hz replays)
COORDINATED_DEG = 10.0
SKID_DEG = 30.0
YAW_ACTIVE = 0.15            # |yaw stick| above this = yawing
ROLL_CENTRED = 0.05          # |roll stick| below this = no roll


def wrap(a):
    return (a + 180.0) % 360.0 - 180.0


def sideslip(d):
    """Signed sideslip per sample (deg), None where it isn't meaningful."""
    out = []
    for i in range(len(d["t"])):
        qx, qy, qz, qw = d["att_x"][i], d["att_y"][i], d["att_z"][i], d["att_w"][i]
        fx, fz = 2 * (qx * qz + qw * qy), 1 - 2 * (qx * qx + qy * qy)   # nose = local +Z
        if d["speed"][i] < SPEED_FLOOR or math.hypot(fx, fz) < 0.3:     # hovering / nose vertical
            out.append(None)
            continue
        travel = math.atan2(d["vel_x"][i], d["vel_z"][i])
        out.append(wrap(math.degrees(travel - math.atan2(fx, fz))))
    return out


def turn_rates(d):
    t, hd, n = d["t"], d["heading"], len(d["t"])
    rates, j = [], 0
    for i in range(n):
        j = max(j, i)
        while j < n - 1 and t[j] - t[i] < RATE_WINDOW_S:
            j += 1
        rates.append((hd[j] - hd[i]) / (t[j] - t[i]) if t[j] > t[i] else 0.0)
    return rates


def find_turns(d, slip):
    t, rate = d["t"], turn_rates(d)
    turns, i, n = [], 0, len(t)
    while i < n:
        if abs(rate[i]) < TURN_RATE_DPS or d["speed"][i] < SPEED_FLOOR:
            i += 1
            continue
        j = i
        while j < n and abs(rate[j]) >= TURN_RATE_DPS and d["speed"][j] >= SPEED_FLOOR:
            j += 1
        seg = [k for k in range(i, j) if slip[k] is not None]
        tumble = (max(d["tilt"][k] for k in range(i, j)) >= FLIP_TILT_DEG
                  or any(abs(slip[k]) > BACKWARDS_DEG for k in seg))
        if (t[j - 1] - t[i] >= MIN_TURN_S and seg and not tumble
                and abs(d["heading"][j - 1] - d["heading"][i]) >= MIN_HEADING_CHANGE):
            abs_slip = sorted(abs(slip[k]) for k in seg)
            turns.append({
                "t": t[i], "dur": t[j - 1] - t[i],
                "heading": d["heading"][j - 1] - d["heading"][i],
                "slip": sum(abs_slip) / len(abs_slip), "slip_max": abs_slip[-1],
                "bank": max(d["bank"][k] for k in range(i, j)),
                "roll": sum(abs(d["roll"][k]) for k in range(i, j)) / (j - i),
                "yaw": sum(abs(d["yaw"][k]) for k in range(i, j)) / (j - i),
                "speed": sum(d["speed"][k] for k in range(i, j)) / (j - i),
            })
        i = j
    return turns


def yaw_only_share(d):
    """Of the time spent yawing while the path is turning, how much had roll centred.
    Yaw on a straight path is a style move (Bardwell Lesson 6, 5:22), so it isn't counted."""
    yawing = yaw_only = 0.0
    t, rate = d["t"], turn_rates(d)
    for i in range(1, len(t)):
        if (d["speed"][i] < SPEED_FLOOR or abs(d["yaw"][i]) < YAW_ACTIVE
                or abs(rate[i]) < TURN_RATE_DPS):
            continue
        dt = t[i] - t[i - 1]
        yawing += dt
        if abs(d["roll"][i]) < ROLL_CENTRED:
            yaw_only += dt
    return yaw_only / yawing if yawing else None, yawing


def grade(slip):
    return "coordinated" if slip < COORDINATED_DEG else "slipping" if slip < SKID_DEG else "SKIDDING"


def report(path):
    d = load_flight(path)
    if d is None:
        print(f"{path}: skipped (junk, too short, or no velocity)")
        return [], 0.0, 0.0
    turns = find_turns(d, sideslip(d))
    share, yawing = yaw_only_share(d)
    good = sum(x["slip"] < COORDINATED_DEG for x in turns)
    print(f"\n{path}: {len(turns)} turns, {good} coordinated"
          + (f", yaw-only {share:.0%} of {yawing:.0f}s yawing" if share is not None else ""))
    for x in sorted(turns, key=lambda x: -x["slip"])[:5]:
        print(f"   t={x['t']:7.1f}s  turn {x['heading']:+5.0f}°  {x['dur']:.1f}s  {x['speed'] * 3.6:3.0f} km/h  "
              f"bank {x['bank']:3.0f}°  sticks roll {x['roll']:.2f} / yaw {x['yaw']:.2f}  "
              f"sideslip {x['slip']:4.1f}° (max {x['slip_max']:3.0f}°)  {grade(x['slip'])}")
    return turns, (share or 0.0) * yawing, yawing


def main():
    paths = sys.argv[1:] or sorted(str(p) for p in Path("sessions").glob("*/*.csv")
                                   if not p.stem.endswith("_cues"))
    all_turns, yaw_only, yawing = [], 0.0, 0.0
    for p in paths:
        turns, yo, yw = report(p)
        all_turns += turns
        yaw_only += yo
        yawing += yw
    if all_turns:
        slips = sorted(x["slip"] for x in all_turns)
        good = sum(s < COORDINATED_DEG for s in slips)
        skid = sum(s >= SKID_DEG for s in slips)
        print(f"\nTotal: {len(slips)} turns, {good / len(slips):.0%} coordinated, {skid / len(slips):.0%} skidding, "
              f"median sideslip {slips[len(slips) // 2]:.1f}°"
              + (f", yaw-only {yaw_only / yawing:.0%} of yawing time" if yawing else ""))


if __name__ == "__main__":
    main()
