# fpv-sensei

A personal FPV flight coach for [Liftoff](https://www.liftoff-game.com). It logs Liftoff's UDP telemetry and (soon) scores cinematic freestyle skills: height hold through turns, smoothness, speed control and line repeatability.

Training target: DJI Avata 2 in Manual mode, indoor and outdoor cinematic flying.

## Setup (macOS)

1. Copy `TelemetryConfiguration.json` to `~/Library/Application Support/LuGus Studios/Liftoff/`
2. Run the logger: `python3 fpv_logger.py`
3. Fly in Liftoff. Each flight is saved to `sessions/<date>/flight_<time>.csv`.

Liftoff reloads the config on every drone reset.

## Telemetry format

`Timestamp, Position, Attitude, Velocity, Gyro, Input`: 18 little-endian floats (72 bytes) per packet. Unity coordinates, Y is up.

## Roadmap

- [x] Phase 1: logger
- [ ] Phase 2: mistake detectors (height loss in turns, smoothness, speed consistency)
- [ ] Phase 3: drills and progress tracking
- [ ] Phase 4: AI coach feedback
