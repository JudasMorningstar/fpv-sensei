#!/usr/bin/env python3
"""Score flights against Liftoff races: checkpoints reached, where runs stopped, why they ended.

Reads races and tracks from Liftoff's own folders (your tracks, and Steam Workshop
subscriptions). A race is a list of checkpoint boxes in order; a flight 'passes' a box
when it crosses the box's thin face inside its width and height (+ DRONE_MARGIN_M).

Usage:
  python3 tracks.py                    list the races found
  python3 tracks.py 2026-11-24         session report for every flight that day on a race
  python3 tracks.py flight.csv [...]   same, for chosen flights
"""
import csv
import glob
import math
import re
import statistics
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

LIFTOFF = Path.home() / "Library/Application Support/LuGus Studios/Liftoff"
STEAM_LIBRARIES = Path.home() / "Library/Application Support/Steam/steamapps/libraryfolders.vdf"
LIFTOFF_APP_ID = "410340"
XSI = "{http://www.w3.org/2001/XMLSchema-instance}type"

DRONE_MARGIN_M = 0.3        # a box counts if the drone's centre is this close to the edge
MAX_SKIP = 2                # a missed checkpoint doesn't end matching; look this far ahead
SPAWN_MATCH_M = 3.0         # flight start must be this close to the race spawn
# Where Liftoff spawns you when a track doesn't place its own spawn point (from logged flights).
DEFAULT_SPAWN = {"MinusTwo": (15.8, -66.5), "StrawBale": (1037.4, 971.2)}
CEILING_M = {"MinusTwo": 2.45}   # roof height, for telling ceiling hits from wall hits
INDOOR_MAPS = {"MinusTwo"}   # the coach uses its indoor profile on these (see coach.INDOOR)
IMPACT_DECEL = 25.0         # m/s^2 speed loss that counts as hitting something
FLOOR_M = 0.25
TOUCH_FLOOR_M = 0.10        # below this = skimming the floor (drone body on the ground)
TOUCH_CEILING_GAP_M = 0.15  # this close to the roof = touching it


# ---- reading Liftoff files ----------------------------------------------------------------

def _content_dirs():
    """Your own Liftoff folder plus every Steam Workshop folder for Liftoff."""
    dirs = [LIFTOFF]
    if STEAM_LIBRARIES.exists():
        for lib in re.findall(r'"path"\s+"([^"]+)"', STEAM_LIBRARIES.read_text()):
            ws = Path(lib) / "steamapps/workshop/content" / LIFTOFF_APP_ID
            if ws.exists():
                dirs.append(ws)
    return dirs


def _latest(paths):
    """Liftoff keeps every saved version (<id>_0001, _0002 ...); use the newest per item."""
    newest = {}
    for p in paths:
        key = p.stem.rsplit("_", 1)[0]
        if key not in newest or p.stem > newest[key].stem:
            newest[key] = p
    return list(newest.values())


def _vec(el):
    return tuple(float(el.findtext(k)) for k in "xyz")


def load_track(path):
    root = ET.parse(path).getroot()
    boxes, spawns = {}, {}
    for b in root.find("blueprints"):
        inst = b.findtext("instanceID")
        if b.get(XSI) == "TrackBlueprintSpawnpoint":
            spawns[inst] = _vec(b.find("position"))
        elif b.find("scale") is not None and "Checkpoint" in b.findtext("itemID", ""):
            boxes[inst] = {"pos": _vec(b.find("position")), "yaw": float(b.find("rotation").findtext("y")),
                           "size": _vec(b.find("scale"))}
    return {"id": root.findtext("localID/str"), "name": root.findtext("name"),
            "env": root.findtext("environment"), "boxes": boxes, "spawns": spawns,
            "default_spawn": root.findtext("hideDefaultSpawnpoint") != "true"}


def race_order(root):
    """Checkpoint IDs in flying order: follow nextPassageIDs from Start, ending at Finish."""
    passages = {p.findtext("uniqueId"): p for p in root.iter("RaceCheckpointPassage")}
    start = next((p for p in passages.values() if p.findtext("passageType") == "Start"), None)
    order, cur, seen = [], start, set()
    while cur is not None and cur.findtext("uniqueId") not in seen:
        seen.add(cur.findtext("uniqueId"))
        order.append(cur.findtext("checkPointID"))
        nxt = cur.findall("nextPassageIDs/string")
        cur = passages.get(nxt[0].text) if nxt else None
    return order


def load_races():
    """Every race whose track is installed, with its boxes in flying order."""
    tracks, races = {}, []
    for d in _content_dirs():
        for p in _latest(Path(d).rglob("*.track")):
            if not p.name.startswith("._"):
                t = load_track(p)
                tracks[t["id"]] = t
    for d in _content_dirs():
        for p in _latest(Path(d).rglob("*.race")):
            if p.name.startswith("._"):
                continue
            root = ET.parse(p).getroot()
            dep = root.findtext("dependencies/dependency/str")
            track = tracks.get(dep)
            order = race_order(root)
            if not track or not order or any(c not in track["boxes"] for c in order):
                continue
            sid = root.findtext("spawnPointID")
            spawn = track["spawns"].get(sid) or (DEFAULT_SPAWN.get(track["env"]) if track["default_spawn"] else None)
            races.append({"name": root.findtext("name"), "id": root.findtext("localID/str"), "track": track,
                          "env": track["env"], "order": order, "spawn": spawn})
    return races


# ---- scoring a flight ---------------------------------------------------------------------

def read_flight(path):
    with open(path, newline="") as f:
        r = csv.reader(f)
        head = next(r, None)
        if not head:
            return []
        i = {k: head.index(k) for k in ("t", "pos_x", "pos_y", "pos_z", "vel_x", "vel_y", "vel_z")}
        out = []
        for row in r:
            try:
                out.append({k: float(row[j]) for k, j in i.items()})
            except (ValueError, IndexError):     # half-written last line
                pass
        return out


def _local(p, box):
    """Drone position in the box's own frame (box rotation is yaw only)."""
    (cx, cy, cz), th = box["pos"], math.radians(box["yaw"])
    dx, dz = p["pos_x"] - cx, p["pos_z"] - cz
    return dx * math.cos(th) - dz * math.sin(th), p["pos_y"] - cy, dx * math.sin(th) + dz * math.cos(th)


def crossed(a, b, box):
    """If moving from sample a to b passes through the box: (off_centre_m, height_m), else None."""
    sx, sy, sz = box["size"]
    n, w = (2, 0) if sz < sx else (0, 2)          # thin axis = the face you fly through
    width = sx if w == 0 else sz
    la, lb = _local(a, box), _local(b, box)
    if (la[n] < 0) == (lb[n] < 0):
        return None
    f = la[n] / (la[n] - lb[n])
    across, up = la[w] + f * (lb[w] - la[w]), la[1] + f * (lb[1] - la[1])
    if abs(across) <= width / 2 + DRONE_MARGIN_M and abs(up) <= sy / 2 + DRONE_MARGIN_M:
        return across, up + box["pos"][1]
    return None


def passes(rows, race):
    """Checkpoints crossed in race order: list of (index, t, off_centre_m, height_m, speed_kmh)."""
    boxes = [race["track"]["boxes"][c] for c in race["order"]]
    hits, nxt = [], 0
    for a, b in zip(rows, rows[1:]):
        if nxt >= len(boxes):
            break
        for k in range(nxt, min(nxt + MAX_SKIP + 1, len(boxes))):
            c = crossed(a, b, boxes[k])
            if c:
                hits.append((k, a["t"], c[0], c[1], math.hypot(a["vel_x"], a["vel_z"]) * 3.6))
                nxt = k + 1
                break
    return hits


def end_cause(rows, env):
    """What stopped the run: first impact after take-off, judged by height."""
    airborne = False
    for a, b in zip(rows, rows[1:]):
        airborne = airborne or a["pos_y"] > 0.3
        dt = b["t"] - a["t"]
        if not airborne or dt <= 0:
            continue
        va = math.sqrt(a["vel_x"] ** 2 + a["vel_y"] ** 2 + a["vel_z"] ** 2)
        vb = math.sqrt(b["vel_x"] ** 2 + b["vel_y"] ** 2 + b["vel_z"] ** 2)
        if va > 2 and (va - vb) / dt > IMPACT_DECEL:
            h = a["pos_y"]
            kind = ("floor" if h < FLOOR_M else
                    "ceiling" if env in CEILING_M and h > CEILING_M[env] - 0.35 else "wall/object")
            return {"kind": kind, "t": a["t"] - rows[0]["t"], "height": h, "climb": a["vel_y"],
                    "speed": math.hypot(a["vel_x"], a["vel_z"]) * 3.6}
    return None


def touch_events(rows, hits, env):
    """Floor and ceiling touches between the first and last checkpoint passed: [(kind, t), ...]."""
    if not hits:
        return []
    out, prev = [], None
    roof = CEILING_M.get(env)
    for r in rows:
        if not hits[0][1] <= r["t"] <= hits[-1][1]:
            continue
        now = "floor" if r["pos_y"] < TOUCH_FLOOR_M else \
              "ceiling" if roof and r["pos_y"] > roof - TOUCH_CEILING_GAP_M else None
        if now and now != prev:
            out.append((now, r["t"]))
        prev = now
    return out


def touches(rows, hits, env):
    """Floor and ceiling touch counts between the first and last checkpoint passed."""
    ev = touch_events(rows, hits, env)
    return {k: sum(e[0] == k for e in ev) for k in ("floor", "ceiling")}


def _near(spawn, x, z):
    return spawn and math.hypot(spawn[0] - x, spawn[-1] - z) < SPAWN_MATCH_M


def env_at(x, z, races=()):
    """Map name for a flight that started at (x, z), or None if the spawn isn't known."""
    for env, spawn in DEFAULT_SPAWN.items():
        if _near(spawn, x, z):
            return env
    return next((r["env"] for r in races if _near(r["spawn"], x, z)), None)


def space_at(x, z, races=()):
    """'indoor' or 'outdoor' for a flight that started at (x, z)."""
    return "indoor" if env_at(x, z, races) in INDOOR_MAPS else "outdoor"


def start_boxes_at(x, z, races):
    """The start box of every race that begins here (flying through one = a drill run started)."""
    return [r["track"]["boxes"][r["order"][0]] for r in races if _near(r["spawn"], x, z)]


def match(rows, races):
    """The race this flight was on (spawn position must match), or None."""
    if not rows:
        return None
    x0, z0 = rows[0]["pos_x"], rows[0]["pos_z"]
    near = [r for r in races if r["spawn"] and math.hypot(r["spawn"][0] - x0, r["spawn"][-1] - z0) < SPAWN_MATCH_M]
    if not near:
        return None
    scored = [(len(passes(rows, r)), r) for r in near]
    best = max(scored, key=lambda s: s[0])
    return best[1] if best[0] > 0 else None


def score(path, races, rows=None, race=None):
    rows = rows if rows is not None else read_flight(path)
    race = race or match(rows, races)
    if not race:
        return None
    hits = passes(rows, race)
    tev = touch_events(rows, hits, race["env"])
    done = {h[0] for h in hits}
    missed = [k + 1 for k in range(hits[-1][0] + 1) if k not in done] if hits else []
    return {"path": str(path), "race": race, "hits": hits, "total": len(race["order"]),
            "reached": hits[-1][0] + 1 if hits else 0,
            "missed": missed,
            "finished": bool(hits) and hits[-1][0] == len(race["order"]) - 1 and not missed,
            "touches": {k: sum(e[0] == k for e in tev) for k in ("floor", "ceiling")},
            "touch_at": tev, "t0": rows[0]["t"],
            "time": hits[-1][1] - hits[0][1] if hits else None,
            "end": end_cause(rows, race["env"]), "dur": rows[-1]["t"] - rows[0]["t"]}


def flight_line(path, races=None):
    """One-line summary for the logger after each flight (None if not on a known race)."""
    s = score(path, races if races is not None else load_races())
    return result_line(s) if s else None


def result_line(s):
    """'Race <name>: FINISHED in 11.1 s - clean' etc. for a scored run."""
    end = s["end"]
    tc = s["touches"]
    marks = ", ".join(f"{v} {k} touch{'es' if v > 1 else ''}" for k, v in tc.items() if v)
    if s["finished"]:
        how = f"FINISHED in {s['time']:.1f} s" + (f" ({marks})" if marks else " - clean")
    elif s["reached"] == s["total"]:
        how = f"reached the end but missed #{', #'.join(map(str, s['missed']))}" + (f" ({marks})" if marks else "")
    else:
        how = f"{s['reached']}/{s['total']} checkpoints" + (f", stopped by the {end['kind']}" if end else "")
    return f"Race {s['race']['name']}: {how}"


# ---- session report -----------------------------------------------------------------------

def report(paths):
    races = load_races()
    runs = [s for s in (score(p, races) for p in paths) if s]
    if not runs:
        print("No flights on a known race.")
        return
    for name in sorted({r["race"]["name"] for r in runs}):
        rr = [r for r in runs if r["race"]["name"] == name]
        total = rr[0]["total"]
        print(f"\n=== {name}  ({rr[0]['race']['env']}, {total} checkpoints): {len(rr)} attempts")
        for r in rr:
            e = r["end"]
            print(f"  {Path(r['path']).stem:<18} {r['reached']:2}/{total}"
                  + ("  FINISHED" if r["finished"] else "")
                  + (f"  missed #{',#'.join(map(str, r['missed']))}" if r["missed"] else "")
                  + "".join(f"  {v} {k[0]}-touch" for k, v in r["touches"].items() if v)
                  + (f"  {r['time']:5.1f}s" if r["time"] else "")
                  + (f"  ended: {e['kind']} at {e['height']:.2f} m, {e['speed']:.0f} km/h" if e and r["reached"] < total else ""))
        fin = [r for r in rr if r["finished"]]
        best = max(rr, key=lambda r: (r["reached"], -(r["time"] or 0)))
        print(f"\n  Best: {best['reached']}/{total} ({Path(best['path']).stem})"
              + (f"   Finished {len(fin)}x, fastest {min(r['time'] for r in fin):.1f} s" if fin else "   Never finished"))
        stops = Counter(r["reached"] + 1 for r in rr if r["reached"] < total)
        miss = Counter(k for r in rr for k in r["missed"])
        if miss:
            print("  Missed checkpoints: " + ", ".join(f"#{k}: {v}x" for k, v in miss.most_common()))
        clean = sum(r["finished"] and not any(r["touches"].values()) for r in rr)
        print(f"  Clean runs (every checkpoint, no floor or ceiling touch): {clean} of {len(rr)}")
        print("  Where runs stopped (checkpoint they were going for): "
              + ", ".join(f"#{k}: {v}" for k, v in sorted(stops.items(), key=lambda kv: -kv[1])[:5]))
        ends = Counter(r["end"]["kind"] for r in rr if r["end"] and r["reached"] < total)
        print("  What ended them: " + ", ".join(f"{k} {v}" for k, v in ends.most_common()))
        floor = [r["end"] for r in rr if r["end"] and r["end"]["kind"] == "floor"]
        if floor:
            print(f"    floor hits: typical sink {statistics.median(e['climb'] for e in floor):.1f} m/s "
                  f"at {statistics.median(e['speed'] for e in floor):.0f} km/h")
        if len(rr) >= 6:
            half = len(rr) // 2
            a, b = (statistics.median(r["reached"] for r in x) for x in (rr[:half], rr[half:]))
            print(f"  First half vs second half (typical checkpoints reached): {a:.0f} -> {b:.0f}")
        per = {}
        for r in rr:
            for k, t, across, h, sp in r["hits"]:
                per.setdefault(k, []).append((h, sp, across))
        print("  Checkpoint   passes  height  speed   off-centre   (box centre height)")
        boxes = [rr[0]["race"]["track"]["boxes"][c] for c in rr[0]["race"]["order"]]
        for k in sorted(per):
            v = per[k]
            print(f"   #{k + 1:<3}       {len(v):4}   {statistics.median(x[0] for x in v):4.2f} m "
                  f"{statistics.median(x[1] for x in v):4.0f} km/h  {statistics.median(abs(x[2]) for x in v):4.1f} m"
                  f"      {boxes[k]['pos'][1]:.2f} m")


def main():
    args = sys.argv[1:]
    if not args:
        races = load_races()
        print(f"{len(races)} races found:")
        for r in races:
            print(f"  {r['name']:<32} {r['env']:<12} {len(r['order'])} checkpoints"
                  + ("" if r["spawn"] else "  (spawn unknown: can't match flights yet)"))
        return
    paths = []
    for a in args:
        if a.endswith(".csv"):
            paths.append(a)
        else:
            paths += sorted(p for p in glob.glob(f"sessions/{a}/*.csv") if not p.endswith("_cues.csv"))
    report(paths)


if __name__ == "__main__":
    main()
