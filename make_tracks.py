#!/usr/bin/env python3
"""Write fpv-sensei drill tracks (and their races) as Liftoff files.

Uses only what Liftoff's own track editor saves: a .track file (objects on a map) and a
.race file (checkpoints in order). Nothing in the game is modified. IDs are fixed, so
running this again updates the same track instead of adding a new one.

Copies are kept in tracks/ in this repo; --install also puts them in Liftoff's folders.

Usage: python3 make_tracks.py [--install]
"""
import sys
import uuid
from pathlib import Path

from tracks import LIFTOFF

GAME_VERSION = "1.7.8"
NS = uuid.UUID("6f0c3c1e-6b55-4f1e-9a52-5e17ce5e0001")   # fixed namespace for our IDs
OUT = Path(__file__).parent / "tracks"

# ---- drill definitions ---------------------------------------------------------------------
# Garage Line (Bardwell Lesson 12): slow straight line down Minus Two's spawn lane, about 1 m up,
# off the floor and the ceiling. Out through 5 boxes, turn around past the last cone, back again.
# The boxes only cover 0.4-1.8 m, so in-game a floor or ceiling skim is a missed checkpoint.
# Lane x=15.6 is where Liftoff spawns you and where you have flown most (clear of pillars).
GARAGE_LINE = {
    "key": "garage-line",
    "name": "Sensei - Garage Line (L12)",
    "description": "Bardwell Learn to Fly lesson 12 drill. Fly slowly at about 1 m: out through 5 boxes, "
                   "turn around past the last cone, back through them. Boxes span 0.4-1.8 m.",
    "env": "MinusTwo",
    "lane_x": 15.6,
    "box_z": [-56, -44, -32, -20, -8],
    "box_y": 1.1, "box_h": 1.4, "box_w": 3.5,
    "turn_cone_z": 2,
}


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


def build_out_and_back(d):
    """Track + race for a straight out-and-back drill. Returns {filename: (track_id, text)}."""
    track_id, race_id = _id(d["key"], "track"), _id(d["key"], "race")
    x, inst, parts, box_ids = d["lane_x"], 1, [], []
    for z in d["box_z"]:
        parts.append(_blueprint("TrackBlueprintFlexibleFlag", "CheckpointBoxFlexible01", inst,
                                (x, d["box_y"], z), (d["box_w"], d["box_h"], 0.1)))
        box_ids.append(inst)
        parts.append(_blueprint("TrackBlueprintFlag", "DiscConeGITD01", inst + 1, (x, 0, z)))   # floor marker
        inst += 2
    parts.append(_blueprint("TrackBlueprintFlag", "DiscConeGITD01", inst, (x, 0, d["turn_cone_z"])))
    track = (_header("Track", track_id, "TRACK", d["name"], d["description"])
             + "  <dependencies />\n" + f"  <environment>{d['env']}</environment>\n  <blueprints>\n"
             + "".join(parts) + "  </blueprints>\n  <hideDefaultSpawnpoint>false</hideDefaultSpawnpoint>\n</Track>\n")

    # Out through every box, back through every box (the last one twice: out, then on the way back).
    seq = box_ids + box_ids[::-1]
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
            + "  <requiredLaps>1</requiredLaps>\n  <validity>Valid</validity>\n  <spawnPointID>-1</spawnPointID>\n"
            + "  <checkPointPassages>\n" + "".join(passages) + "  </checkPointPassages>\n"
            + "  <enableCompetitiveFeaturesWithGameMods>false</enableCompetitiveFeaturesWithGameMods>\n</Race>\n")
    return {("Tracks", track_id, ".track"): track, ("Races", race_id, ".race"): race}


def main():
    install = "--install" in sys.argv
    for kind_dir, item_id, ext in (files := build_out_and_back(GARAGE_LINE)):
        text = files[(kind_dir, item_id, ext)]
        name = f"{item_id}_0001{ext}"
        local = OUT / GARAGE_LINE["key"] / name
        local.parent.mkdir(parents=True, exist_ok=True)
        local.write_text(text)
        print(f"  wrote {local.relative_to(Path(__file__).parent)}")
        if install:
            dest = LIFTOFF / kind_dir / item_id / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(text)
            print(f"  installed {dest}")
    if not install:
        print("Not installed. Run with --install to copy into Liftoff.")


if __name__ == "__main__":
    main()
