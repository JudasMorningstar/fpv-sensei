#!/usr/bin/env python3
"""Run history: every drill run scored once and kept in sessions/runs.jsonl.

Scoring a flight means reading thousands of rows, so doing it for every report gets slow as
sessions pile up. Instead each flight is scored the first time it's seen, and the result is
stored as one JSON line. Flights that aren't on any race are stored too (race_id null), so
they're skipped next time. Bump VERSION when scoring changes and everything is rescored.

A run record:
  file, start (ISO time), race_id, race, total, reached, finished, missed, time, touches,
  end ({kind, height, speed} or null), problems ([kind, place] list),
  style: for clean finished runs only, see style() (else null)
  sections: one per stretch between two consecutive checkpoints, plus the stretch where the run
  ended: {k, place, time, min_h, h_in, h_out, sink, speed, wobble, floor, ceiling, ended}
  (wobble = height wobble on that stretch's straight passes in cm, null if it had none)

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
VERSION = 3                 # 2: style numbers on clean finished runs; 3: footage smoothness


def _key(path):
    st = path.stat()
    return f"{VERSION}:{st.st_size}:{int(st.st_mtime)}"


def _safe_key(path):
    """_key, or None if the file has just been deleted."""
    try:
        return _key(path)
    except FileNotFoundError:
        return None


def _start(path):
    try:
        return datetime.strptime(f"{path.parent.name} {path.stem.split('_')[1]}", "%Y-%m-%d %H%M%S")
    except (ValueError, IndexError):
        return None


def sections(rows, s, d=None):
    """Per-stretch numbers between consecutive checkpoints (and the stretch the run ended in).
    d: the loaded flight (analysis.load), for height wobble; None = no wobble."""
    import detect_footage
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
        wob = detect_footage.wobble(detect_footage.window(d, a[1], t_end))[0] if d else None
        out.append({
            "k": a[0], "place": progress.place(race, a[0]), "time": round(t_end - a[1], 2),
            "min_h": round(min(r["pos_y"] for r in seg), 2),
            "h_in": round(a[3], 2), "h_out": round(b[3], 2) if b else None,
            "sink": round(min(r["vel_y"] for r in seg), 2),
            "speed": round(speeds[len(speeds) // 2], 1),
            "wobble": None if wob is None else round(wob, 1),
            "floor": sum(1 for kind, t in s["touch_at"] if kind == "floor" and a[1] <= t <= t_end),
            "ceiling": sum(1 for kind, t in s["touch_at"] if kind == "ceiling" and a[1] <= t <= t_end),
            "ended": None if b else s["end"]["kind"],
        })
    return out


def style(path, s, races, d):
    """Style numbers for one clean finished run, measured from the start gate to the finish only
    (take-off and landing don't count). Used by the pilot ranks in ladder.py and the report.
    {minutes, turns, coordinated, banked, held, jerky, low_rate, space,
     footage: {shake, snaps, pumps, straight_s, wobble} (see detect_footage.py)}"""
    import debrief
    import detect_footage
    from detect_coordination import COORDINATED_DEG, find_turns as coord_turns, sideslip
    from detect_height_loss import INDOOR_LOSS_LIMIT_M, LOSS_LIMIT_M, find_turns as height_turns
    if d is None or not s["hits"]:
        return None
    t_a, t_b = s["hits"][0][1], s["hits"][-1][1]
    w = detect_footage.window(d, t_a, t_b)
    f = detect_footage.measure(d, t_a, t_b)
    space = tracks.space_at(d["pos_x"][0], d["pos_z"][0], races)
    limit = INDOOR_LOSS_LIMIT_M if space == "indoor" else LOSS_LIMIT_M
    ct, ht = coord_turns(w, sideslip(w)), height_turns(w)
    events, low_rate = debrief.coach_events(path, space)
    return {"minutes": round((t_b - t_a) / 60, 3), "space": space, "low_rate": low_rate,
            "turns": len(ct), "coordinated": sum(x["slip"] < COORDINATED_DEG for x in ct),
            "banked": len(ht), "held": sum(x["loss90"] <= limit for x in ht),
            "jerky": sum(e[1] == "Smooth" and t_a <= e[0] <= t_b for e in events),
            "footage": {k: f[k] for k in ("shake", "snaps", "pumps", "straight_s", "wobble")} if f else None}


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
    from analysis.load import load_flight
    d = load_flight(path)
    e = s["end"]
    return {**base, "race_id": race["id"], "race": race["name"], "total": s["total"],
            "reached": s["reached"], "finished": s["finished"], "missed": s["missed"],
            "time": round(s["time"], 2) if s["time"] is not None else None, "touches": s["touches"],
            "end": {"kind": e["kind"], "height": round(e["height"], 2), "speed": round(e["speed"], 1)} if e else None,
            "problems": [list(p) for p in progress.problems(s)],
            "style": style(path, s, races, d) if s["finished"] and not any(s["touches"].values()) else None,
            "sections": sections(rows, s, d)}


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
    todo = [p for p in files if (r := known.get(str(p.relative_to(SESSIONS.parent)))) is None or r["key"] != _safe_key(p)]
    if todo:
        races = races if races is not None else tracks.load_races()
        if not quiet:
            print(f"Scoring {len(todo)} new flight(s)...")
        for p in todo:
            if not p.exists():                     # the logger deletes junk flights right after writing them
                continue
            try:
                r = record(p, races)
            except Exception as e:                 # a broken file shouldn't stop everything
                if not p.exists():
                    continue
                r = {"file": str(p.relative_to(SESSIONS.parent)), "key": _key(p), "race_id": None, "error": str(e)}
            known[r["file"]] = r
        STORE.write_text("".join(json.dumps(r) + "\n" for r in known.values()))
    return sorted((r for r in known.values() if r.get("race_id")), key=lambda r: r["start"])


def best_run(runs):
    """Your reference run: the clean finish with the most room above the floor at its lowest point."""
    clean = [r for r in runs if r["finished"] and not any(r["touches"].values())]
    return max(clean, key=lambda r: min(s["min_h"] for s in r["sections"]), default=None)


def _median_or_none(xs):
    xs = [x for x in xs if x is not None]
    return statistics.median(xs) if xs else None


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
                    "wobble": _median_or_none(s.get("wobble") for s in ss),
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
