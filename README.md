# fpv-sensei

A flight coach for the [Liftoff](https://www.liftoff-game.com) FPV drone simulator.

fpv-sensei records your flights through Liftoff's telemetry stream and tells you, in plain
language, what to work on. It speaks short cues while you fly, gives a debrief after every flight,
and adds practice drills to Liftoff as ordinary custom race tracks, then scores every run.

It was built for **cinematic freestyle**, not racing. It focuses on the basics that make footage
look smooth: holding height through turns, coordinated turns, smooth sticks, steady speed and
precise low-altitude control indoors.

What you see after a run on one of the built-in drills:

```
  saved sessions/2026-11-24/flight_145119.csv  50.5s, 5047 samples (~100 Hz), height 0.0..1.4 m

Debrief: sessions/2026-11-24/flight_145119.csv  (50 s)
  Main thing to work on: Skidding turns: 1 of 1 turns slid sideways (median sideslip 81°, coordinated is under 10°)
    Lesson advice for this is waiting on your check: L5 8:53, L4 6:36, L5 13:42  (then: python3 knowledge.py verify L5.4 L4.5 L5.9)
  Also seen: Jerky stick movements: 2x (2.4 per minute)

Race Sensei - Garage Line (L12): FINISHED in 11.1 s - clean
```

## What it does

| | |
|---|---|
| **Live voice coach** | Short spoken cues as you fly: "Throttle" when you sink in a turn, "Height" before you hit the floor, "Smooth" on a jerky stick. |
| **Debrief** | After each flight: the one main thing to work on, plus anything else it saw. |
| **Drills inside Liftoff** | Practice tracks you fly in Liftoff's own race mode, e.g. a low-ceiling line, a pillar slalom and a skill test in the Minus Two garage. |
| **Race scoring** | Checkpoints passed, missed ones, floor and ceiling touches, and what ended each run, for any Liftoff race including Steam Workshop ones. |
| **Skill test** | The Minus Two Check: one short course that scores seven skills separately (low and high height hold, left and right turns, slow precision, flow, smoothness), so you see what to practise. |
| **Ladder, pilot ranks and session report** | Bronze / Silver / Gold on each drill, pilot ranks from Student to Cinematic, and a report that opens after each session: the course from above with every touch and crash, your height along the course against your best run, footage smoothness, and the section that cost you most. |
| **Feedback between runs** | On a drill, the coach stays quiet while you fly. Between runs it says one plain sentence ("Down after the right gap on the way back") and tips on your trouble spot. `progress.py` shows every session over time. |
| **Lesson-based advice** | Advice is linked to timestamps in Joshua Bardwell's *Learn to Fly* series. It only appears once you've watched the clip and confirmed the summary. |
| **Analysis tools** | Height loss in turns, turn coordination (sideslip), footage smoothness (camera shake and snaps, throttle pumps, height wobble), and imports of Liftoff's own replays. |

Everything runs locally, with Python's standard library only. Nothing is uploaded anywhere.

## Quick start

You need **macOS**, **Liftoff** (Steam) and **Python 3.9+**. macOS already includes `python3`.

```sh
git clone https://github.com/JudasMorningstar/fpv-sensei.git
cd fpv-sensei

# 1. Turn on Liftoff's telemetry stream
cp TelemetryConfiguration.json ~/Library/Application\ Support/LuGus\ Studios/Liftoff/

# 2. Install the practice drills into Liftoff
python3 make_tracks.py --install

# 3. Start the logger with the voice coach, then fly
python3 fpv_logger.py --coach
```

Leave the logger running while you fly. Each flight is saved to `sessions/<date>/` and gets a
debrief as soon as you crash or reset. Stop the logger with Ctrl+C.

To skip the Terminal step, run `python3 coach_service.py install` once: the coach then starts
whenever Liftoff opens and stops when you quit it (see
[Start the coach with Liftoff](docs/setup.md#5-start-the-coach-with-liftoff-optional)).

Full instructions, including how to check telemetry is working, are in **[docs/setup.md](docs/setup.md)**.

## Guides

- [Setup](docs/setup.md): install, telemetry, first flight, troubleshooting
- [Live coach and debrief](docs/live-coach.md): every cue, what triggers it, and how to tune it
- [Drills and race scoring](docs/drills.md): the built-in drills, how to fly them, reading your results, making your own
- [Lesson-based advice](docs/lessons.md): how the Bardwell lesson notes work and how to verify them
- [Analysis tools](docs/analysis.md): detectors, Liftoff replays, the flight CSV format
- [Liftoff file formats](docs/liftoff-formats.md): telemetry, replays, tracks and races, as far as we've worked them out

## Status

fpv-sensei is a personal project that's being opened up. It works day to day, but expect rough
edges:

- **macOS only** for now. The voice uses macOS `say`, and Liftoff's folders are looked up at
  their macOS locations. Windows and Linux support would mostly be path changes, and
  contributions are welcome.
- **Drills are calibrated for the Minus Two map.** Garage Slalom is new and still experimental.
- The debrief puts extra weight on three common weak spots: height loss in turns, skidding
  turns, and floor touches. Change `WEIGHT` in `debrief.py` to fit your own flying.

## Contributing

Bug reports, new drills and ports to other platforms are all welcome. See
[CONTRIBUTING.md](CONTRIBUTING.md).

## Credits and disclaimer

- Lesson advice is based on Joshua Bardwell's
  [Learn to Fly an FPV Drone](https://www.youtube.com/playlist?list=PLwoDb7WF6c8lCKhQOTy-Vb9LfW0VAIrTP)
  series. The notes in `knowledge/bardwell/` are our own summaries with short quotes and
  timestamped links. Watch the videos; they're the real thing.
- The replay format and several turn-analysis ideas come from
  [liftoff-flight-analyzer](https://github.com/HaroldHormaechea/liftoff-flight-analyzer) by Harold Hormaechea (MIT).
- fpv-sensei is an independent fan project. It is not affiliated with or endorsed by LuGus
  Studios (makers of Liftoff) or Joshua Bardwell. It doesn't modify the game: it reads the
  telemetry Liftoff can send, and writes ordinary track files like the ones Liftoff's own track
  editor saves.

## License

[MIT](LICENSE)
