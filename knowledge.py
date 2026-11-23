#!/usr/bin/env python3
"""Lesson points the coach is allowed to use (Joshua Bardwell's Learn to Fly series).

Points live in knowledge/bardwell/points.json. A point is 'unverified' until the pilot has
watched its timestamp and confirmed our summary. Coach features list the points they depend on
and stay switched off until every one of them is verified.

Usage:
  python3 knowledge.py                    list points and which features are on
  python3 knowledge.py verify L5.4 L5.5   mark points verified (also updates the lesson notes)
  python3 knowledge.py unverify L5.4      undo
"""
import json
import re
import sys
from pathlib import Path

DIR = Path(__file__).parent / "knowledge" / "bardwell"
POINTS = DIR / "points.json"

# Coach features and the lesson points they rely on. A feature is on only when all are verified.
FEATURES = {
    "cue: Lean into the turn": ["L5.5", "L5.9", "L6.5"],     # skid = fault, but straight-line yaw isn't
    "cue: Keep moving": ["L3.6"],
    "cue: Safety position": ["L4.7"],
}

# Debrief issues and the advice points shown for them (verified ones only).
ADVICE = {
    "height_turns": ["L4.4", "L2.4"],
    "skidding": ["L5.4", "L4.5", "L5.9"],
    "floor": ["L12.5", "L12.2"],
    "jerky": ["L2.5", "L12.5"],
    "speed": ["L3.2"],
    "hovering": ["L3.6"],
    "backwards": ["L4.7"],
}


def load():
    return json.loads(POINTS.read_text())


def _secs(ts):
    m, s = ts.split(":")
    return int(m) * 60 + int(s)


def describe(pid, data=None):
    """Dict with lesson, title, timestamps, link and advice for one point."""
    data = data or load()
    p = data["points"][pid]
    lesson = pid[1:].split(".")[0]
    info = data["lessons"][lesson]
    return {
        "id": pid, "lesson": lesson, "title": info["title"], "start": p["start"], "end": p["end"],
        "advice": p["advice"], "status": p["status"],
        "url": f"https://youtu.be/{info['video']}?t={_secs(p['start'])}",
    }


def verified(pid, data=None):
    data = data or load()
    return data["points"].get(pid, {}).get("status") == "verified"


def feature_on(name, data=None):
    data = data or load()
    return all(verified(p, data) for p in FEATURES[name])


def advice_for(issue, include_unverified=False, data=None):
    """Advice points for a debrief issue. Unverified ones only if asked (preview)."""
    data = data or load()
    return [describe(p, data) for p in ADVICE.get(issue, [])
            if include_unverified or verified(p, data)]


def pending_for(issue, data=None):
    data = data or load()
    return [describe(p, data) for p in ADVICE.get(issue, []) if not verified(p, data)]


# ---- changing status ----------------------------------------------------------------------

def _update_notes(pid, status, data):
    """Set the status line under '### N.' in the lesson notes, then refresh the README count."""
    lesson, n = pid[1:].split(".")
    notes = DIR / data["lessons"][lesson]["notes"]
    text = notes.read_text()
    head = re.search(rf"^### {n}\. .*$", text, re.M)
    if not head:
        print(f"  ! couldn't find point {n} in {notes.name}")
        return
    nxt = re.search(r"^##+ ", text[head.end():], re.M)
    end = head.end() + (nxt.start() if nxt else len(text) - head.end())
    section = re.sub(r"\*\*Status:\*\* `\w+`", f"**Status:** `{status}`", text[head.end():end], count=1)
    notes.write_text(text[:head.end()] + section + text[end:])

    readme = DIR / "README.md"
    rt = readme.read_text()
    statuses = _point_statuses(notes.read_text())
    done, total = statuses.count("verified"), len(statuses)
    rt = re.sub(rf"(\[{lesson.zfill(2)}\]\({re.escape(notes.name)}\) \| )\d+ / \d+",
                rf"\g<1>{done} / {total}", rt)
    readme.write_text(rt)


def _point_statuses(text):
    """Status of each numbered key point ('### N.' sections only, not header or drills)."""
    out = []
    for head in re.finditer(r"^### \d+\. .*$", text, re.M):
        rest = text[head.end():]
        nxt = re.search(r"^##+ ", rest, re.M)
        m = re.search(r"\*\*Status:\*\* `(\w+)`", rest[:nxt.start()] if nxt else rest)
        if m:
            out.append(m.group(1))
    return out


def set_status(ids, status):
    data = load()
    for pid in ids:
        pid = pid.upper()
        if pid not in data["points"]:
            print(f"  ! unknown point {pid}  (see: python3 knowledge.py)")
            continue
        data["points"][pid]["status"] = status
        _update_notes(pid, status, data)
        print(f"  {pid} -> {status}")
    POINTS.write_text(json.dumps(data, indent=2) + "\n")


def show():
    data = load()
    pts = data["points"]
    print(f"{sum(p['status'] == 'verified' for p in pts.values())} of {len(pts)} key points verified\n")
    for pid in pts:
        d = describe(pid, data)
        mark = "x" if d["status"] == "verified" else " "
        print(f"  [{mark}] {pid:<6} L{d['lesson']} {d['start']}-{d['end']}  {d['advice']}")
    print("\nFeatures:")
    for name, req in FEATURES.items():
        missing = [p for p in req if not verified(p, data)]
        print(f"  {'ON ' if not missing else 'off'}  {name}" + (f"   (needs {', '.join(missing)})" if missing else ""))


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        show()
    elif args[0] in ("verify", "unverify") and len(args) > 1:
        set_status(args[1:], "verified" if args[0] == "verify" else "unverified")
    else:
        print(__doc__)
        sys.exit(1)
