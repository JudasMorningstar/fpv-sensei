# Analysis tools

Everything here works on the flight files in `sessions/`. With no arguments, each tool runs on
every flight there. Pass one or more CSV paths to choose.

## Detectors

```sh
python3 detect_height_loss.py [flight.csv ...]
python3 detect_coordination.py [flight.csv ...]
python3 detect_footage.py [flight.csv ...]
```

**Height loss in turns** (`detect_height_loss.py`) finds banked turns (roll over 25°, at least
0.5 s, at least 20° of heading change) and measures the height lost, scaled to a 90° turn.
More than 1.5 m per 90° is flagged. Dives you'd already started before the turn, and flips,
aren't counted.

**Turn coordination** (`detect_coordination.py`) measures **sideslip**: the angle between where
the nose points and where the drone is actually going. In a coordinated turn the camera looks
where the drone goes.

| Sideslip | Grade | On video |
|---|---|---|
| under 10° | coordinated | camera looks along the path |
| 10 to 30° | slipping | drifts sideways a little |
| over 30° | skidding | yaw is turning the camera, the path isn't bending |

```
flight_094811.csv: 12 turns, 0 coordinated, yaw-only 24% of 10s yawing
   t=   73.6s  turn   +46°  1.3s   29 km/h  bank  26°  sticks roll 0.11 / yaw 0.33  sideslip 62.3° (max  86°)  SKIDDING
```

It also reports **yaw-only** time: yaw stick in use with roll centred, while the path is turning.
That's a flat skid instead of a banked turn. Yaw on a straight path is a deliberate style move,
so it isn't counted. Turns slower than 15 km/h aren't judged either, because a slow indoor yaw
pivot is the right technique there.

**Footage smoothness** (`detect_footage.py`) grades what the camera records, not just what the
sticks do. Clean, coordinated flying can still give bumpy footage. Lower is smoother on all four:

| Measure | What it is | On video |
|---|---|---|
| camera shake | jitter in the rotation rates: gyro minus its own 0.3 s average, RMS in deg/s | buzz, sawing |
| camera snaps | rotation speeding up faster than 1000 deg/s², per minute | a jerk into or out of a turn |
| throttle pumps | throttle reversals with a swing of 0.15 or more, on straight passes, per minute | bobbing, surging |
| height wobble | how far height strays from a straight line on straight passes, RMS in cm | the horizon floating up and down |

Straight passes are stretches of at least 1 s with bank under 15° and speed over 3 m/s. In turns,
adding throttle on the way in and easing off on the way out is expected, so throttle pumps only
count on straights. Replays have no gyro, so shake and snaps aren't measured on them.

```
flight_164136.csv: 41 s  shake 5.5 deg/s, 0 snaps (0/min), on 21 s of straights: 7 throttle pumps (20/min), height wobble 10.1 cm
```

For drill runs, these are measured from the start gate to the finish on every clean run and shown
in the session report. `python3 ladder.py best` shows your best clean flight on each one.

## Race scoring

`python3 tracks.py <date>`. See [drills.md](drills.md#reading-your-results).

## Liftoff's own replays

Liftoff saves replays when you choose to save a recording, plus a "Current flight" one. fpv-sensei
imports them so they can be analysed like logged flights:

```sh
python3 import_replays.py
```

The logger also does this every time it starts. Each new replay is:

1. copied untouched to `replays/` (Liftoff overwrites replays that share a name), then
2. converted to `sessions/<date>/replay_<time>_<map>.csv`, plus a `.json` with the map, game
   mode, drone and camera angle.

Replays are recorded at about 10 samples per second, with no gyro or velocity. Velocity is
worked out from position, so turn, height and speed analysis works. Stick smoothness is skipped.
Heights in replays are measured from the take-off point, so on outdoor maps, "close to the
ground" may not match the actual terrain.

Already-imported replays are skipped, so it's safe to run any time.

## Flight CSV format

One row per telemetry packet (about 100 per second for logged flights):

| Column | Meaning |
|---|---|
| `t` | seconds since the drone was reset |
| `pos_x`, `pos_y`, `pos_z` | position in metres. **Y is up** (Unity coordinates) |
| `att_x`, `att_y`, `att_z`, `att_w` | attitude quaternion |
| `vel_x`, `vel_y`, `vel_z` | velocity in m/s; `vel_y` is climb (+) or sink (−) |
| `gyro_pitch`, `gyro_roll`, `gyro_yaw` | the drone's own rotation rates in deg/s: about its side axis, its nose, and its up axis (`nan` in replays) |
| `thr`, `yaw`, `pitch`, `roll` | stick positions, −1 to 1 (throttle −1 = idle) |

Useful formulas, as used throughout the code (`analysis/load.py`):

```
bank (roll only)   = asin(|2(qx·qy + qw·qz)|)
tilt (total)       = acos(1 − 2(qx² + qz²))
nose direction     = atan2(2(qx·qz + qw·qy), 1 − 2(qx² + qy²))     # forward is local +Z
travel direction   = atan2(vel_x, vel_z)
sideslip           = travel direction − nose direction (wrapped to ±180°)
```

`analysis.load.load_flight(path)` loads a flight as columns, plus `tilt`, `bank`, `speed` and
`heading`. It's a good starting point for your own analysis.

**Older files.** Flights logged before velocity was added to the stream have 15 columns.
`python3 backfill_velocity.py` adds estimated velocity to them. It's safe to re-run.
