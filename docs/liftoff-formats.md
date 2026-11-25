# Liftoff file formats

What fpv-sensei knows about Liftoff's data, worked out from its files and from
[liftoff-flight-analyzer](https://github.com/HaroldHormaechea/liftoff-flight-analyzer). None of
this is officially documented, so treat it as "works with Liftoff 1.7.x" rather than a spec.
Corrections are welcome.

All paths are macOS. Liftoff's settings folder is:

```
~/Library/Application Support/LuGus Studios/Liftoff/
```

## UDP telemetry

Liftoff streams telemetry if the settings folder contains `TelemetryConfiguration.json`:

```json
{
  "EndPoint": "127.0.0.1:9001",
  "StreamFormat": ["Timestamp", "Position", "Attitude", "Velocity", "Gyro", "Input"]
}
```

- Each UDP packet holds the chosen values in that order, as **little-endian 32-bit floats**.
  With the format above that's 18 floats (72 bytes):

  | Value | Floats | Notes |
  |---|---|---|
  | Timestamp | 1 | seconds since the drone was reset; jumps back to 0 on a reset |
  | Position | 3 | x, y, z in metres, Unity coordinates (**Y is up**) |
  | Attitude | 4 | quaternion x, y, z, w |
  | Velocity | 3 | m/s |
  | Gyro | 3 | pitch, roll, yaw rates in **deg/s**, in the drone's own frame (about its side axis, nose and up axis; checked against the attitude quaternion) |
  | Input | 4 | throttle, yaw, pitch, roll, each −1 to 1 |

- The file is re-read when the drone resets. Until then, Liftoff may keep sending the old layout.
- Liftoff keeps streaming while the game is open, including in menus.

## Replays

Saved replays are XML files in `Recordings/<GameMode>/<name>.xml`. Useful fields:

| Field | Example |
|---|---|
| `environment` | `MinusTwo`, `StrawBale` |
| `gamemode` | `FreeFlight` |
| `trackID/str` | the track's ID |
| `creationTime` | `20260709.212728` |
| `droneConfiguration` | full drone setup; camera angle at `Blueprint/camera/angle` |
| `statesByte` | the flight itself, base64-encoded |

`statesByte` decodes to 48-byte records (about 10 per second) of 12 little-endian floats:

| Floats | Meaning |
|---|---|
| 0–2 | position x, y, z |
| 3–6 | attitude quaternion x, y, z, w |
| 7 | throttle, **0 to 1** (telemetry throttle = 2 × this − 1) |
| 8–10 | yaw, pitch, roll sticks, −1 to 1 |
| 11 | timestamp |

Replays seen so far come from free flight. We haven't seen Liftoff save one for a race run.

## Tracks

Your own tracks are in `Tracks/<id>/<id>_<version>.track`, one file per saved version.
Steam Workshop tracks are in
`<Steam library>/steamapps/workshop/content/410340/<workshop id>/`. Steam lists its library
folders in `~/Library/Application Support/Steam/steamapps/libraryfolders.vdf`. Liftoff's built-in
tracks are packed inside the game and aren't readable files.

A track is XML: a header (`localID`, `name`, `environment`) plus a list of `blueprints`, one per
object:

```xml
<TrackBlueprint xsi:type="TrackBlueprintFlexibleFlag">
  <itemID>CheckpointBoxFlexible01</itemID>
  <instanceID>142</instanceID>
  <position><x>0</x><y>1.25</y><z>-66.3</z></position>
  <rotation><x>-0</x><y>0</y><z>0</z></rotation>
  <scale><x>7.1</x><y>2.5</y><z>0.1</z></scale>
</TrackBlueprint>
```

- `position` is the object's centre, in the same coordinates as telemetry.
- `rotation` is in degrees. Checkpoint boxes seen so far only use `y`, which is the heading.
- **`CheckpointBoxFlexible01`** is a resizable checkpoint box: `scale` is its size in metres. The
  thin side is the face you fly through.
- `xsi:type` is `TrackBlueprintFlag` for fixed-size objects (gates, cones, flags),
  `TrackBlueprintFlexibleFlag` for resizable ones, and `TrackBlueprintSpawnpoint` for a spawn
  point (item `SpawnPointSingle02`).
- `hideDefaultSpawnpoint` = `true` means the track's own spawn point replaces the map's default.

Object IDs we've seen: `CheckpointBoxFlexible01`, `DiscConeGITD01` (glow-in-the-dark floor cone),
`AirgateLiftoffFinishDark01`, `Airgate3DLuGusStudios01`, `LedFlag01`, `LedFlagGreen01`,
`TlTrackLight01`, `LiftoffCrowdControlBarrier01`, `TapeYellowBlack01`.

## Races

A race is a separate file, `Races/<id>/<id>_<version>.race`, that points to a track and lists
checkpoint **passages**:

```xml
<dependencies><dependency><str>TRACK-ID</str><version>1</version><type>TRACK</type></dependency></dependencies>
<requiredLaps>1</requiredLaps>
<validity>Valid</validity>
<spawnPointID>-1</spawnPointID>          <!-- instanceID of a spawn point, or -1 for the map default -->
<checkPointPassages>
  <RaceCheckpointPassage>
    <uniqueId>…</uniqueId>
    <checkPointID>142</checkPointID>    <!-- instanceID of a checkpoint in the track -->
    <passageType>Start</passageType>    <!-- Start, Pass or Finish -->
    <directionality>Undefined</directionality>
    <nextPassageIDs><string>…next passage's uniqueId…</string></nextPassageIDs>
  </RaceCheckpointPassage>
  …
</checkPointPassages>
```

- **Flying order follows the `nextPassageIDs` links** from the `Start` passage, not the order in
  the file.
- The same checkpoint can appear in several passages. Out-and-back drills pass each box twice,
  and the start and finish can be the same box.
- `directionality` = `Undefined` accepts either direction. fpv-sensei's drills use it, and
  Liftoff accepts them. Workshop races also use `LeftToRight`.

## Maps

| Map | `environment` | Default spawn (x, z) | Notes |
|---|---|---|---|
| Minus Two | `MinusTwo` | (15.8, −66.5), facing +z | car park; ceiling about 2.45 m; pillars on a 7.8 m grid at x, z = 3.9 + 7.8n |
| Straw Bale | `StrawBale` | (1037.4, 971.2) | outdoor field |

Spawn points were measured from logged flights. `tracks.py` uses them to match flights to races.
