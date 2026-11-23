# fpv-sensei

Personal FPV flight coach for the Liftoff simulator. Read `README.md` and `fpv_logger.py` first.

## Context

- The pilot is an aspiring cinematic FPV pilot. They fly a DJI Avata 2 in Manual (acro) mode, mostly outdoor nature shots, but struggle with indoor control (warehouse events).
- Goal: objective feedback on flying so they improve faster. Focus is cinematic freestyle, not racing.
- Weak spots: losing height in turns, control in fast sharp turns, and slow-speed precision indoors.
- Stack: Python 3, standard library where possible, macOS.
- Liftoff streams UDP telemetry: Timestamp, Position, Attitude, Velocity, Gyro, Input. That is 72 bytes of little-endian floats (18 floats), in Unity coordinates (Y up).
- The logger saves one CSV per flight in `sessions/<date>/`.

## Roadmap

1. Logger (done)
2. Mistake detectors: height loss in banked turns, stick/attitude smoothness, speed consistency, coordinated turns (roll vs yaw), line repeatability
3. Drills (height-locked orbits, figure-8s, constant-speed passes) with progress tracked over weeks
4. AI coach: plain-language feedback and next-drill suggestions from session stats

## How to work

- Small incremental phases, ship fast, no premature optimisation.
- Ask clarifying questions when things are ambiguous.
- Present a plan and wait for approval before multi-step changes.
