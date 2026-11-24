#!/usr/bin/env python3
"""Phase 2: height loss in banked turns.

A turn = bank (roll) above TURN_BANK_DEG for at least MIN_TURN_S, never flipping past FLIP_TILT_DEG,
moving faster than MIN_SPEED, and changing heading by at least MIN_HEADING_CHANGE.
Pitch is ignored, so nose-down dives don't count as turns. Turns entered while already sinking
faster than DESCENT_ENTRY_MS are treated as deliberate descents and skipped.
Banked stretches longer than MAX_TURN_S (orbits, spirals) are split into MAX_TURN_S windows.
Height loss = entry height - lowest height during the turn, scaled to metres per 90 deg of
heading change. Over LOSS_LIMIT_M per 90 deg is a mistake.

Usage: python3 detect_height_loss.py [csv ...]     (default: every CSV in sessions/)
"""
import sys
from pathlib import Path

from analysis.load import load_flight

TURN_BANK_DEG = 25.0
FLIP_TILT_DEG = 100.0
MIN_TURN_S = 0.5
MIN_SPEED = 3.0           # m/s horizontal
MIN_HEADING_CHANGE = 20.0  # deg
MAX_TURN_S = 5.0
LOSS_LIMIT_M = 1.5        # m lost per 90 deg of heading change
INDOOR_LOSS_LIMIT_M = 0.5 # same, indoors (about 2 m of room; see coach.INDOOR)
DESCENT_ENTRY_MS = 1.5    # already sinking faster than this at entry -> deliberate descent


def find_turns(d):
    t, tilt, bank, spd, y, hd = d["t"], d["tilt"], d["bank"], d["speed"], d["pos_y"], d["heading"]
    vy = d["vel_y"]
    turns, i, n = [], 0, len(t)
    while i < n:
        if bank[i] <= TURN_BANK_DEG:
            i += 1
            continue
        j = i
        while j < n and bank[j] > TURN_BANK_DEG:
            j += 1
        a = i
        while a < j:
            b = a
            while b < j and t[b] - t[a] < MAX_TURN_S:
                b += 1
            seg = range(a, b)
            turn_deg = abs(hd[b - 1] - hd[a])
            if (t[b - 1] - t[a] >= MIN_TURN_S
                    and max(tilt[k] for k in seg) < FLIP_TILT_DEG
                    and min(spd[k] for k in seg) > MIN_SPEED
                    and turn_deg >= MIN_HEADING_CHANGE
                    and vy[a] > -DESCENT_ENTRY_MS):
                low = min(seg, key=lambda k: y[k])
                loss = y[a] - y[low]
                turns.append({
                    "t": t[a], "dur": t[b - 1] - t[a], "heading": hd[b - 1] - hd[a],
                    "bank": max(bank[k] for k in seg), "speed": sum(spd[k] for k in seg) / len(seg),
                    "loss": loss, "loss90": loss * 90.0 / turn_deg,
                    "thr": sum(d["thr"][k] for k in seg) / len(seg),
                })
            a = b
        i = j
    return turns


def report(path):
    d = load_flight(path)
    if d is None:
        print(f"{path}: skipped (junk, too short, or no velocity)")
        return []
    turns = find_turns(d)
    bad = [x for x in turns if x["loss90"] > LOSS_LIMIT_M]
    print(f"\n{path}: {len(turns)} turns, {len(bad)} lost more than {LOSS_LIMIT_M} m/90°")
    for x in sorted(turns, key=lambda x: -x["loss90"])[:5]:
        flag = "!" if x["loss90"] > LOSS_LIMIT_M else " "
        print(f" {flag} t={x['t']:6.1f}s  turn {x['heading']:+5.0f}°  {x['dur']:.1f}s  "
              f"bank {x['bank']:3.0f}°  {x['speed'] * 3.6:4.0f} km/h  thr {x['thr']:+.2f}  lost {x['loss']:+.1f} m ({x['loss90']:.1f} m/90°)")
    return turns


def main():
    paths = sys.argv[1:] or sorted(str(p) for p in Path("sessions").glob("*/*.csv") if not p.stem.endswith("_cues"))
    all_turns = [x for p in paths for x in report(p)]
    if all_turns:
        bad = sum(x["loss90"] > LOSS_LIMIT_M for x in all_turns)
        print(f"\nTotal: {len(all_turns)} turns, {bad} ({bad / len(all_turns):.0%}) lost more than {LOSS_LIMIT_M} m/90°, "
              f"worst {max(x['loss90'] for x in all_turns):.1f} m/90°")


if __name__ == "__main__":
    main()
