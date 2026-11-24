# fpv-sensei

Flight coach for the Liftoff FPV simulator. Read `README.md` and the guides in `docs/` first.

## Context

- Users are FPV pilots practising in Liftoff, aimed at **cinematic freestyle** (not racing):
  height hold through turns, coordinated turns, smooth sticks, steady speed, indoor precision.
- Liftoff streams UDP telemetry: Timestamp, Position, Attitude, Velocity, Gyro, Input. That's
  18 little-endian floats (72 bytes) in Unity coordinates (Y up). See `docs/liftoff-formats.md`.
- The logger saves one CSV per flight in `sessions/<date>/` (git-ignored personal data).
- Drills are ordinary Liftoff track/race files written by `make_tracks.py`. Never modify the game.
- Coaching advice comes from Joshua Bardwell's Learn to Fly series. Points stay `unverified`
  until the pilot checks them, and only verified points reach the pilot. Never commit transcripts.

## Stack

Python 3.9+, standard library only, macOS (voice via `say`).

## Roadmap

1. Logger (done)
2. Mistake detectors: height loss in turns, smoothness, speed consistency, coordination (done; line repeatability open)
3. Drills inside Liftoff with race scoring (in progress); progress tracking over weeks
4. Plain-language coaching and next-drill suggestions from session stats

## How to work

- Small incremental phases, ship fast, no premature optimisation.
- Thresholds are named constants with a comment.
- Ask clarifying questions when things are ambiguous.
- Present a plan and wait for approval before multi-step changes.
