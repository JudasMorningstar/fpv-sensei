# fpv-sensei

A personal FPV flight coach for [Liftoff](https://www.liftoff-game.com). It logs Liftoff's UDP telemetry and (soon) scores cinematic freestyle skills: height hold through turns, smoothness, speed control and line repeatability.

Training target: DJI Avata 2 in Manual mode, indoor and outdoor cinematic flying.

## Setup (macOS)

1. Copy `TelemetryConfiguration.json` to `~/Library/Application Support/LuGus Studios/Liftoff/`
2. Run the logger: `python3 fpv_logger.py`
3. Fly in Liftoff. Each flight is saved to `sessions/<date>/flight_<time>.csv`.

Liftoff reloads the config on every drone reset.

## Live voice coach

`python3 fpv_logger.py --coach` logs as usual and also speaks short cues while you fly:

| Cue | When |
|---|---|
| "Throttle" | banked over 25° and sinking faster than 1 m/s |
| "Clean turn" / "Lost N metres" | verdict when a banked turn ends |
| "Height" | under 1.5 m and about to hit the ground within 0.5 s |
| "Smooth" | a stick moved faster than 3.5 full-stick lengths per second |
| "Hold speed" | speed drifting more than 30% during a straight pass |

Every cue is saved to `flight_<time>_cues.csv` next to the flight. To see what the coach would have said on an old flight: `python3 coach.py sessions/<date>/flight_<time>.csv`. Thresholds are constants at the top of `coach.py`.

## Coaching from Joshua Bardwell's Learn to Fly series

The coach's lesson-based advice comes from Joshua Bardwell's
[Learn to Fly](https://www.youtube.com/playlist?list=PLwoDb7WF6c8lCKhQOTy-Vb9LfW0VAIrTP) series,
which is flown in Liftoff. Our notes, quotes and timestamps are in `knowledge/bardwell/`.
**Nothing reaches the pilot as advice until they've watched the timestamp and confirmed it.**

- `python3 knowledge.py` lists the 21 key points, and which coach features are on.
- `python3 knowledge.py verify L5.4 L5.5` marks points verified after you watch them.

Features that switch on once their points are verified:

| Feature | Needs |
|---|---|
| Live cue "Lean into the turn" (skidding while the path turns) | L5.5, L5.9, L6.5 |
| Live cue "Keep moving" (stopped in the air) | L3.6 |
| Live cue "Safety position" (drifting sideways/backwards at low speed) | L4.7 |
| Lesson advice in the debrief | the points for that problem |

**Debrief:** with `--coach`, every flight ends with a debrief that names the one main thing to work
on and, once verified, the lesson and timestamp to watch. On any flight:
`python3 debrief.py [flight.csv]`. Add `--preview` to see unverified advice, marked as such.
`python3 coach.py --preview <flight.csv>` does the same for live cues.

## Liftoff replays

Liftoff saves its own replays (pause/finish screen, plus "Current flight") in
`~/Library/Application Support/LuGus Studios/Liftoff/Recordings/`. `python3 import_replays.py`
copies each new one to `replays/` (Liftoff overwrites replays with the same name) and converts
it to `sessions/<date>/replay_<time>_<map>.csv` in the same format as the logger, plus a `.json`
with the map, drone and camera angle. The logger also does this every time it starts.

Replays are 10 Hz with no gyro or velocity (velocity is calculated from position), so they
work for turns, height and speed but are too coarse for the stick-smoothness check.
Format credit: [liftoff-flight-analyzer](https://github.com/HaroldHormaechea/liftoff-flight-analyzer) (MIT).

## Races and drill tracks

`python3 tracks.py` finds every Liftoff race on this Mac (your own, and Steam Workshop
subscriptions) and scores flights against it: which checkpoints you passed, in order, with height,
speed and distance off-centre at each, plus what ended the run (floor, ceiling, or wall/object).
The flight is matched to a race by where you spawned.

- `python3 tracks.py`: list races found
- `python3 tracks.py 2026-11-24`: session report (best run, where runs stopped, why, first half vs second half)
- The logger prints a one-line race result after each flight.

Liftoff doesn't save replays of race runs, so keep the logger running when flying races.

`python3 make_tracks.py --install` writes fpv-sensei's own drill tracks as ordinary Liftoff
track and race files (the same files the in-game editor saves; the game itself isn't modified).
Copies live in `tracks/`. Currently:

- **Sensei - Garage Line (L12)** on Minus Two: Bardwell's low-ceiling drill. From the default
  spawn, fly slowly out through 5 checkpoint boxes, turn around past the last floor cone, and fly
  back through them. The boxes cover only 0.4-1.8 m, so a floor or ceiling skim misses one.

## Analysis

- `python3 detect_height_loss.py`: height lost in banked turns
- `python3 detect_coordination.py`: sideslip per turn (coordinated < 10°, skidding > 30°) and yaw-only turning
- `python3 coach.py <flight.csv>`: what the live coach would have said

All default to every flight in `sessions/`.

## Telemetry format

`Timestamp, Position, Attitude, Velocity, Gyro, Input`: 18 little-endian floats (72 bytes) per packet. Unity coordinates, Y is up.

## Roadmap

- [x] Phase 1: logger
- [ ] Phase 2: mistake detectors (height loss in turns, smoothness, speed consistency)
- [x] Phase 2.5: live voice coach (`--coach`)
- [ ] Phase 3: drills and progress tracking
- [ ] Phase 4: AI coach feedback
