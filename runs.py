#!/usr/bin/env python3
"""Run history: every drill run scored once and kept in sessions/runs.jsonl.

Scoring a flight means reading thousands of rows, so doing it for every report gets slow as
sessions pile up. Instead each flight is scored the first time it's seen, and the result is
stored as one JSON line. Flights that aren't on any race are stored too (race_id null), so
they're skipped next time. Bump VERSION when scoring changes and everything is rescored.

A run record:
  file, start (ISO time), race_id, race, total, reached, finished, missed, time, touches,
  end ({kind, height, speed} or null), problems ([kind, place] list),
  sections: one per stretch between two consecutive checkpoints, plus the stretch where the run
  ended: {k, place, time, min_h, h_in, h_out, sink, speed, floor, ceiling, ended}

Usage: python3 runs.py            update the store and print a count per race
       python3 runs.py --rebuild  rescore everything
"""
import json
import statistics
import sys
from datetime import datetime
from pathlib import Path

import tracks

SESSIONS = Path(__file__).parent / "sessions"
STORE = SESSIONS / "runs.jsonl"
VERSION = 1


def _key(path):
    st = path.stat()
    return f"{VERSION}:{st.st_size}:{int(st.st_mtime)}"


def _start(path):
    try:
        return datetime.strptime(f"{path.parent.name} {path.stem.split('_')[1]}", "%Y-%m-%d %H%M%S")
    except (ValueError, IndexError):
        return None


def sections(rows, s):
    """Per-stretch numbers between consecutive checkpoints (and the stretch the run ended in)."""
    import progress
    race, hits = s["race"], s["hits"]
    out = []
    spans = [(a, b) for a, b in zip(hits, hits[1:]) if b[0] == a[0] + 1]
    if not s["finished"] and hits and s["end"]:
        spans.append((hits[-1], None))          # the stretch you didn't get through
    for a, b in spans:
        t_end = b[1] if b else s["t0"] + s["end"]["t"]
        seg = [r for r in rows if a[1] <= r["t"] <= t_end]
        if len(seg) < 2:
            continue
        speeds = sorted((r["vel_x"] ** 2 + r["vel_z"] ** 2) ** 0.5 * 3.6 for r in seg)
        out.append({
            "k": a[0], "place": progress.place(race, a[0]), "time": round(t_end - a[1], 2),
            "min_h": round(min(r["pos_y"] for r in seg), 2),
            "h_in": round(a[3], 2), "h_out": round(b[3], 2) if b else None,
            "sink": round(min(r["vel_y"] for r in seg), 2),
            "speed": round(speeds[len(speeds) // 2], 1),
            "floor": sum(1 for kind, t in s["touch_at"] if kind == "floor" and a[1] <= t <= t_end),
            "ceiling": sum(1 for kind, t in s["touch_at"] if kind == "ceiling" and a[1] <= t <= t_end),
            "ended": None if b else s["end"]["kind"],
        })
    return out


def record(path, races):
    """Score one flight file into a run record (race_id None if it wasn't on a race)."""
    import progress
    path = Path(path)
    base = {"file": str(path.relative_to(SESSIONS.parent)) if path.is_absolute() else str(path),
            "key": _key(path), "start": (_start(path) or datetime.fromtimestamp(path.stat().st_mtime)).isoformat()}
    rows = tracks.read_flight(path)
    start = datetime.fromisoformat(base["start"])
    races = [r for r in races if not progress.added(r) or progress.added(r) <= start]   # drill existed yet?
    race = tracks.match(rows, races) if rows else None
    if not race:
        return {**base, "race_id": None}
    s = tracks.score(path, races, rows=rows, race=race)
    e = s["end"]
    return {**base, "race_id": race["id"], "race": race["name"], "total": s["total"],
            "reached": s["reached"], "finished": s["finished"], "missed": s["missed"],
            "time": round(s["time"], 2) if s["time"] is not None else None, "touches": s["touches"],
            "end": {"kind": e["kind"], "height": round(e["height"], 2), "speed": round(e["speed"], 1)} if e else None,
            "problems": [list(p) for p in progress.problems(s)],
            "sections": sections(rows, s)}


def load(races=None, rebuild=False, quiet=True):
    """All drill runs, oldest first. Scores any flight files not yet in the store."""
    known = {}
    if STORE.exists() and not rebuild:
        for line in STORE.read_text().splitlines():
            try:
                r = json.loads(line)
                known[r["file"]] = r
            except (json.JSONDecodeError, KeyError):
                pass
    files = sorted(p for p in SESSIONS.glob("*/flight_*.csv") if not p.stem.endswith("_cues"))
    todo = [p for p in files if (r := known.get(str(p.relative_to(SESSIONS.parent)))) is None or r["key"] != _key(p)]
    if todo:
        races = races if races is not None else tracks.load_races()
        if not quiet:
            print(f"Scoring {len(todo)} new flight(s)...")
        for p in todo:
            try:
                r = record(p, races)
            except Exception as e:                 # a broken file shouldn't stop everything
                r = {"file": str(p.relative_to(SESSIONS.parent)), "key": _key(p), "race_id": None, "error": str(e)}
            known[r["file"]] = r
        STORE.write_text("".join(json.dumps(r) + "\n" for r in known.values()))
    return sorted((r for r in known.values() if r.get("race_id")), key=lambda r: r["start"])


def best_run(runs):
    """Your reference run: the clean finish with the most room above the floor at its lowest point."""
    clean = [r for r in runs if r["finished"] and not any(r["touches"].values())]
    return max(clean, key=lambda r: min(s["min_h"] for s in r["sections"]), default=None)


def section_table(runs, reference=None):
    """Per section: how often it went wrong, typical numbers, and the reference run's numbers.
    Sorted worst first. 'trouble' = touches + crashes per time you flew into that section."""
    by_k = {}
    for r in runs:
        for s in r["sections"]:
            by_k.setdefault(s["k"], []).append(s)
    ref = {s["k"]: s for s in reference["sections"]} if reference else {}
    out = []
    for k, ss in by_k.items():
        n = len(ss)
        crashes = sum(1 for s in ss if s["ended"])
        touches = sum(s["floor"] + s["ceiling"] for s in ss)
        out.append({"k": k, "place": ss[0]["place"], "entered": n, "crashes": crashes, "touches": touches,
                    "trouble": (crashes + touches) / n,
                    "min_h": statistics.median(s["min_h"] for s in ss),
                    "sink": statistics.median(s["sink"] for s in ss),
                    "speed": statistics.median(s["speed"] for s in ss),
                    "ref": ref.get(k)})
    return sorted(out, key=lambda x: -x["trouble"])


def main():
    runs = load(rebuild="--rebuild" in sys.argv, quiet=False)
    counts = {}
    for r in runs:
        counts[r["race"]] = counts.get(r["race"], 0) + 1
    for name, n in counts.items():
        print(f"  {name}: {n} runs")
    print(f"Store: {STORE}")


if __name__ == "__main__":
    main()
