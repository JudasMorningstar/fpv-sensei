#!/usr/bin/env python3
"""Post-flight debrief: the one main thing to work on, with the matching Bardwell lesson.

Runs the detectors on a flight, scores each problem (weighted towards the pilot's weak spots),
and names the biggest one. Lesson advice is only shown for points the pilot has verified
(python3 knowledge.py). --preview also shows unverified advice, clearly marked.

Usage: python3 debrief.py [--preview] [csv ...]   (default: the newest flight in sessions/)
"""
import csv
import statistics
import sys
from pathlib import Path

import knowledge
from analysis.load import load_flight
from coach import Coach, Voice
from detect_coordination import SKID_DEG, find_turns as coord_turns, sideslip
import tracks
from detect_height_loss import INDOOR_LOSS_LIMIT_M, LOSS_LIMIT_M, find_turns as height_turns

# Weight per problem: the pilot's stated weak spots count more.
WEIGHT = {"height_turns": 3, "skidding": 3, "floor": 3, "backwards": 2,
          "hovering": 1.5, "jerky": 1, "speed": 1}
RATE_FULL = 4.0   # events per minute that count as "every time" for event-type problems


def coach_events(path, space=None):
    """Every cue-worthy moment in the flight (all cues on, no talking cooldowns)."""
    with open(path, newline="") as f:
        rows = list(csv.reader(f))[1:]
    ts = sorted(float(b[0]) - float(a[0]) for a, b in zip(rows, rows[1:]))
    low_rate = bool(ts) and ts[len(ts) // 2] > 0.03
    coach = Coach(voice=Voice(enabled=False), echo=False, check_sticks=not low_rate,
                  gate=False, pace=False, space=space)
    coach.start()
    for r in rows:
        coach.feed([float(x) for x in r])
    return coach.events, low_rate


def find_issues(path, space=None):
    d = load_flight(path)
    if d is None:
        return None, []
    minutes = max((d["t"][-1] - d["t"][0]) / 60, 0.25)
    events, low_rate = coach_events(path, space)
    space = space or tracks.space_at(d["pos_x"][0], d["pos_z"][0], tracks.load_races())
    limit = INDOOR_LOSS_LIMIT_M if space == "indoor" else LOSS_LIMIT_M
    count = lambda key: sum(e[1] == key for e in events)
    issues = []

    ht = height_turns(d)
    bad = [x for x in ht if x["loss90"] > limit]
    if bad:
        issues.append(("height_turns", len(bad) / len(ht),
                       f"Losing height in turns: {len(bad)} of {len(ht)} banked turns lost more than "
                       f"{limit} m per 90°, worst {max(x['loss'] for x in bad):.1f} m"))

    ct = coord_turns(d, sideslip(d))
    skids = [x for x in ct if x["slip"] >= SKID_DEG]
    if skids:
        med = statistics.median(x["slip"] for x in ct)
        issues.append(("skidding", len(skids) / len(ct),
                       f"Skidding turns: {len(skids)} of {len(ct)} turns slid sideways "
                       f"(median sideslip {med:.0f}°, coordinated is under 10°)"))

    for key, issue, label in [
        ("Height", "floor", "Close calls with the ground"),
        ("backwards", "backwards", "Drifting sideways or backwards at low speed"),
        ("hovering", "hovering", "Stopped in the air (hovering)"),
        ("Smooth", "jerky", "Jerky stick movements"),
        ("Hold speed", "speed", "Speed drifting on straight passes"),
    ]:
        n = count(key)
        if n:
            issues.append((issue, min(n / minutes / RATE_FULL, 1.0), f"{label}: {n}x ({n / minutes:.1f} per minute)"))

    issues.sort(key=lambda x: -x[1] * WEIGHT[x[0]])
    return {"minutes": minutes, "low_rate": low_rate}, issues


def summarize(path, preview=False, space=None):
    info, issues = find_issues(path, space)
    if info is None:
        return f"{path}: nothing to debrief (too short or barely moved)"
    replay_note = "  Note: on outdoor replays, ground height is measured from the take-off point." \
        if Path(path).name.startswith("replay_") else None
    lines = [f"Debrief: {path}  ({info['minutes'] * 60:.0f} s"
             + (", 10 Hz replay: stick smoothness not judged)" if info["low_rate"] else ")")]
    if not issues:
        return "\n".join(lines + ["  Nothing flagged. Clean flight."])
    issue, _, text = issues[0]
    lines.append(f"  Main thing to work on: {text}")
    kb = knowledge.load()
    for a in knowledge.advice_for(issue, include_unverified=preview, data=kb):
        tag = "" if a["status"] == "verified" else " [UNVERIFIED]"
        lines.append(f"    Bardwell L{a['lesson']} \"{a['title']}\" {a['start']}-{a['end']}{tag}: {a['advice']}")
        lines.append(f"      {a['url']}")
    pending = knowledge.pending_for(issue, kb)
    if pending and not preview:
        ids = " ".join(p["id"] for p in pending)
        lines.append(f"    Lesson advice for this is waiting on your check: "
                     + ", ".join(f"L{p['lesson']} {p['start']}" for p in pending)
                     + f"  (then: python3 knowledge.py verify {ids})")
    if len(issues) > 1:
        lines.append("  Also seen: " + "; ".join(t for _, _, t in issues[1:4]))
    if replay_note and any(i[0] == "floor" for i in issues):
        lines.append(replay_note)
    return "\n".join(lines)


def main():
    args = sys.argv[1:]
    preview = "--preview" in args
    paths = [a for a in args if a != "--preview"]
    if not paths:
        flights = sorted((p for p in Path("sessions").glob("*/*.csv") if not p.stem.endswith("_cues")),
                         key=lambda p: p.stat().st_mtime)
        if not flights:
            sys.exit("No flights in sessions/")
        paths = [str(flights[-1])]
    for p in paths:
        print(summarize(p, preview) + "\n")


if __name__ == "__main__":
    main()
