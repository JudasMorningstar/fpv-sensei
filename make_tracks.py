#!/usr/bin/env python3
"""Write fpv-sensei drill tracks (and their races) as Liftoff files.

Uses only what Liftoff's own track editor saves: a .track file (objects on a map) and a
.race file (checkpoints in order). Nothing in the game is modified. IDs are fixed, so
running this again updates the same track instead of adding a new one.

Copies are kept in tracks/ in this repo; --install also puts them in Liftoff's folders.

Usage: python3 make_tracks.py [--install]
"""
import json
import sys
import uuid
from pathlib import Path

from tracks import LIFTOFF

GAME_VERSION = "1.7.8"
NS = uuid.UUID("6f0c3c1e-6b55-4f1e-9a52-5e17ce5e0001")   # fixed namespace for our IDs
OUT = Path(__file__).parent / "tracks"

# ---- drill definitions ---------------------------------------------------------------------
# Each drill: checkpoint boxes (with a floor cone under each), extra cones, and the order to fly
# them in. Box "face": "z" = you fly through it along the garage (north/south), "x" = across it.
# All boxes span 0.4-1.8 m (Lesson 12's "about 1 m, off the floor and ceiling"), so a floor or
# ceiling skim misses the checkpoint in-game.
#
# Minus Two layout (worked out from logged crashes and the Ouroboros race): pillars stand on a
# 7.8 m grid at x = 3.9 + 7.8i and z = 3.9 + 7.8j (e.g. x 11.7 / 19.5, z -42.9 / -50.7). Open lanes
# run between them (x = 7.8, 15.6, 23.4 ...; z = -46.8, -39.0 ...). Liftoff spawns you at
# (15.8, -66.5) facing north up lane x = 15.6.
BOX_Y, BOX_H = 1.1, 1.4     # default box: 0.4-1.8 m. A box can set its own "band": (bottom, top) in m.
LOW_BAND = (0.3, 1.0)       # Minus Two Check: low straights
HIGH_BAND = (1.3, 2.1)      # high straights (ceiling ~2.45 m)
SLOW_BAND = (0.6, 1.4)      # the narrow crawl boxes

GARAGE_LINE = {
    # Lesson 12: slow straight line up the spawn lane, turn around past the last cone, back again.
    "key": "garage-line",
    "name": "Sensei - Garage Line (L12)",
    "description": "Bardwell Learn to Fly lesson 12 drill. Fly slowly at about 1 m: out through 5 boxes, "
                   "turn around past the last cone, back through them. Boxes span 0.4-1.8 m.",
    "env": "MinusTwo",
    "boxes": {f"b{i}": {"pos": (15.6, z), "face": "z", "width": 3.5}
              for i, z in enumerate([-56, -44, -32, -20, -8], 1)},
    "cones": [(15.6, 2)],
    "order": ["b1", "b2", "b3", "b4", "b5", "b5", "b4", "b3", "b2", "b1"],
    "added": "2026-11-24 14:40",    # flights before this can't have been on this drill
    "labels": {"b1": "first box", "b2": "second box", "b3": "middle box", "b4": "fourth box", "b5": "last box"},
}

GARAGE_SLALOM = {
    # Garage Line plus tight S-turns (Lessons 4 and 12): weave around two pillars of the x = 11.7
    # column (the same gaps Ouroboros checkpoints 4-6 use), carry on up the lane, turn around past
    # the cone, and weave back. Every turn has to hold height inside the 0.4-1.8 m band.
    "key": "garage-slalom",
    "name": "Sensei - Garage Slalom (L4+L12)",
    "description": "Bardwell lessons 4 and 12. Garage Line with a pillar slalom: start box, cut left "
                   "through the gap at the first glowing cone, right through the next, up the lane, "
                   "turn around past the last cone, and weave back. Boxes span 0.4-1.8 m.",
    "env": "MinusTwo",
    "boxes": {
        "start": {"pos": (15.6, -58.5), "face": "z", "width": 3.5},    # between pillars at z -58.5
        "left":  {"pos": (11.7, -46.8), "face": "x", "width": 6.0},    # gap between pillars z -50.7 / -42.9
        "right": {"pos": (11.7, -39.0), "face": "x", "width": 6.0},    # gap between pillars z -42.9 / -35.1
        "lane1": {"pos": (15.6, -19.5), "face": "z", "width": 3.5},
        "lane2": {"pos": (15.6, -3.9), "face": "z", "width": 3.5},
    },
    "cones": [(15.6, 4)],
    "order": ["start", "left", "right", "lane1", "lane2", "lane2", "lane1", "right", "left", "start"],
    "added": "2026-11-24 15:45",
    "labels": {"start": "start box", "left": "left gap", "right": "right gap",
               "lane1": "middle lane box", "lane2": "last lane box"},
}

MINUS_TWO_CHECK = {
    # The skill test (curriculum.py): a figure-8 around the two pillar columns either side of the
    # spawn lane. Up the spawn lane low, a left loop around the x = 11.7 column with a high straight
    # down lane x = 7.8, up the spawn lane low again, then a right loop around the x = 19.5 column
    # with a slow crawl through two narrow boxes down lane x = 23.4, and back out through the start.
    # Each stretch between two boxes tests one skill (curriculum.CHECK_STRETCHES). The low and high
    # boxes sit a full pillar row past each turn, so you change height on a straight, not mid-turn.
    "key": "minus-two-check",
    "name": "Sensei - Minus Two Check",
    "description": "fpv-sensei skill test. Up the spawn lane LOW (0.3-1.0 m), left loop with a HIGH "
                   "straight (1.3-2.1 m), up the lane low again, right loop with a SLOW crawl through two "
                   "narrow boxes, out through the start. Fly it 5 times for your skill profile.",
    "env": "MinusTwo",
    # Its own spawn, 4 m up the lane from the map's default one. The other drills start from the
    # same start box, and Liftoff doesn't tell us which race you picked, so the spawn position
    # is how a run that ends at the first box is still known to be the Check (tracks.match).
    "spawn": (15.6, -62.4),
    "boxes": {
        "start": {"pos": (15.6, -58.5), "face": "z", "width": 3.5},
        "low1":  {"pos": (15.6, -42.9), "face": "z", "width": 3.5, "band": LOW_BAND},
        "low2":  {"pos": (15.6, -35.1), "face": "z", "width": 3.5, "band": LOW_BAND},
        "tl":    {"pos": (11.7, -31.2), "face": "x", "width": 6.0},    # gap between pillars z -35.1 / -27.3
        "high1": {"pos": (7.8, -42.9), "face": "z", "width": 3.5, "band": HIGH_BAND},
        "high2": {"pos": (7.8, -50.7), "face": "z", "width": 3.5, "band": HIGH_BAND},
        "bl":    {"pos": (11.7, -54.6), "face": "x", "width": 6.0},    # gap between pillars z -58.5 / -50.7
        "tr":    {"pos": (19.5, -31.2), "face": "x", "width": 6.0},
        "slow1": {"pos": (23.4, -35.1), "face": "z", "width": 1.6, "band": SLOW_BAND},
        "slow2": {"pos": (23.4, -50.7), "face": "z", "width": 1.6, "band": SLOW_BAND},
        "br":    {"pos": (19.5, -54.6), "face": "x", "width": 6.0},
    },
    "cones": [],
    "order": ["start", "low1", "low2", "tl", "high1", "high2", "bl", "low1", "low2",
              "tr", "slow1", "slow2", "br", "start"],
    "added": "2026-11-26 09:55",      # v2 layout (v1 03:33: height changes inside the turns)
    "labels": {"start": "start box", "low1": "first low box", "low2": "second low box",
               "tl": "top left gap", "high1": "first high box", "high2": "second high box",
               "bl": "bottom left gap", "tr": "top right gap", "slow1": "first slow box",
               "slow2": "second slow box", "br": "bottom right gap"},
}

DRILLS = [GARAGE_LINE, GARAGE_SLALOM, MINUS_TWO_CHECK]


def _id(*parts):
    return str(uuid.uuid5(NS, "/".join(parts)))


def _blueprint(kind, item, inst, pos, scale=None):
    x, y, z = pos
    s = (f"\n      <scale>\n        <x>{scale[0]}</x>\n        <y>{scale[1]}</y>\n        <z>{scale[2]}</z>\n"
         f"      </scale>") if scale else ""
    return (f'    <TrackBlueprint xsi:type="{kind}">\n      <itemID>{item}</itemID>\n'
            f"      <instanceID>{inst}</instanceID>\n      <position>\n        <x>{x}</x>\n        <y>{y}</y>\n"
            f"        <z>{z}</z>\n      </position>\n      <rotation>\n        <x>0</x>\n        <y>0</y>\n"
            f"        <z>0</z>\n      </rotation>{s}\n    </TrackBlueprint>\n")


def _header(tag, local_id, kind, name, description):
    return (f'<?xml version="1.0" encoding="utf-8"?>\n<{tag} xmlns:xsd="http://www.w3.org/2001/XMLSchema" '
            f'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">\n  <gameVersion>{GAME_VERSION}</gameVersion>\n'
            f"  <localID>\n    <str>{local_id}</str>\n    <version>1</version>\n    <type>{kind}</type>\n  </localID>\n"
            f"  <name>{name}</name>\n  <description>{description}</description>\n")


def build_course(d):
    """Track + race files for a drill. Returns {(folder, id, extension): text}."""
    track_id, race_id = _id(d["key"], "track"), _id(d["key"], "race")
    inst, parts, box_inst = 1, [], {}
    for key, b in d["boxes"].items():
        x, z = b["pos"]
        lo, hi = b.get("band", (BOX_Y - BOX_H / 2, BOX_Y + BOX_H / 2))
        y, h = round((lo + hi) / 2, 3), round(hi - lo, 3)
        scale = (b["width"], h, 0.1) if b["face"] == "z" else (0.1, h, b["width"])
        parts.append(_blueprint("TrackBlueprintFlexibleFlag", "CheckpointBoxFlexible01", inst, (x, y, z), scale))
        box_inst[key] = inst
        parts.append(_blueprint("TrackBlueprintFlag", "DiscConeGITD01", inst + 1, (x, 0, z)))   # floor marker
        inst += 2
    for x, z in d["cones"]:
        parts.append(_blueprint("TrackBlueprintFlag", "DiscConeGITD01", inst, (x, 0, z)))
        inst += 1
    spawn_id = -1                       # -1 = the map's default spawn
    if d.get("spawn"):                  # our own spawn point, facing north (+z) like the default one
        x, z = d["spawn"]
        parts.append(_blueprint("TrackBlueprintSpawnpoint", "SpawnPointSingle02", inst, (x, 0.25, z)))
        spawn_id, inst = inst, inst + 1
    track = (_header("Track", track_id, "TRACK", d["name"], d["description"])
             + "  <dependencies />\n" + f"  <environment>{d['env']}</environment>\n  <blueprints>\n"
             + "".join(parts) + "  </blueprints>\n"
             + f"  <hideDefaultSpawnpoint>{'true' if d.get('spawn') else 'false'}</hideDefaultSpawnpoint>\n</Track>\n")

    seq = [box_inst[k] for k in d["order"]]
    pids = [_id(d["key"], "passage", str(i)) for i in range(len(seq))]
    passages = []
    for i, (cp, pid) in enumerate(zip(seq, pids)):
        kind = "Start" if i == 0 else "Finish" if i == len(seq) - 1 else "Pass"
        nxt = f"\n        <string>{pids[i + 1]}</string>\n      " if i + 1 < len(seq) else ""
        passages.append(
            f"    <RaceCheckpointPassage>\n      <uniqueId>{pid}</uniqueId>\n      <checkPointID>{cp}</checkPointID>\n"
            f"      <checkPointSubID />\n      <passageType>{kind}</passageType>\n"
            f"      <directionality>Undefined</directionality>\n"
            + (f"      <nextPassageIDs>{nxt}</nextPassageIDs>\n" if nxt else "      <nextPassageIDs />\n")
            + "    </RaceCheckpointPassage>\n")
    race = (_header("Race", race_id, "RACE", d["name"], d["description"])
            + f"  <dependencies>\n    <dependency>\n      <str>{track_id}</str>\n      <version>1</version>\n"
              f"      <type>TRACK</type>\n    </dependency>\n  </dependencies>\n"
            + "  <requiredLaps>1</requiredLaps>\n  <validity>Valid</validity>\n"
            + f"  <spawnPointID>{spawn_id}</spawnPointID>\n"
            + "  <checkPointPassages>\n" + "".join(passages) + "  </checkPointPassages>\n"
            + "  <enableCompetitiveFeaturesWithGameMods>false</enableCompetitiveFeaturesWithGameMods>\n</Race>\n")
    return {("Tracks", track_id, ".track"): track, ("Races", race_id, ".race"): race}


def main():
    install = "--install" in sys.argv
    for d in DRILLS:
        files = build_course(d)
        for (kind_dir, item_id, ext), text in files.items():
            name = f"{item_id}_0001{ext}"
            local = OUT / d["key"] / name
            local.parent.mkdir(parents=True, exist_ok=True)
            local.write_text(text)
            print(f"  wrote {local.relative_to(Path(__file__).parent)}")
            if install:
                dest = LIFTOFF / kind_dir / item_id / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(text)
                print(f"  installed {dest}")
        # Spoken names for each passage, used for feedback between runs (progress.py).
        info = OUT / d["key"] / "drill.json"
        info.write_text(json.dumps({"race_id": _id(d["key"], "race"), "name": d["name"], "added": d["added"],
                                    "places": [d["labels"][k] for k in d["order"]]}, indent=2) + "\n")
        print(f"  wrote {info.relative_to(Path(__file__).parent)}")
    if not install:
        print("Not installed. Run with --install to copy into Liftoff.")


if __name__ == "__main__":
    main()
