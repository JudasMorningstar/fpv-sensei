# Setup

## What you need

- **macOS.** The voice coach uses the built-in `say` command, and fpv-sensei looks for Liftoff
  in its macOS folders. Other platforms aren't supported yet (see [CONTRIBUTING](../CONTRIBUTING.md)).
- **Liftoff** from Steam.
- **Python 3.9 or newer.** macOS includes `python3`; check with `python3 --version`. Nothing else
  needs installing, since fpv-sensei uses only the standard library.
- A radio or gamepad you already fly Liftoff with.

## 1. Get the code

```sh
git clone https://github.com/JudasMorningstar/fpv-sensei.git
cd fpv-sensei
```

Run every command below from this folder.

## 2. Turn on Liftoff's telemetry

Liftoff can stream your drone's position, attitude, speed and stick inputs to a local network
port. It does this when it finds a file called `TelemetryConfiguration.json` in its settings
folder. Copy the one from this repo there:

```sh
cp TelemetryConfiguration.json ~/Library/Application\ Support/LuGus\ Studios/Liftoff/
```

The file tells Liftoff to send 6 values (`Timestamp, Position, Attitude, Velocity, Gyro,
Input`) to `127.0.0.1:9001`. Keep the values in that order: the logger expects exactly that
layout.

Liftoff reads this file when the drone resets. If the game is already open, reset or crash
once after copying it.

## 3. Install the drills (optional)

```sh
python3 make_tracks.py --install
```

This adds fpv-sensei's practice tracks to Liftoff's own track and race folders. Restart
Liftoff, or reload its track list, to see them. See [drills.md](drills.md) for how to fly them.

## 4. Fly

```sh
python3 fpv_logger.py --coach
```

You should see:

```
Listening on 127.0.0.1:9001 - start flying in Liftoff (Ctrl+C to stop)
```

Take off in Liftoff. A live status line shows your height, climb rate, speed, tilt and throttle.
Each time you crash, reset or change map, the logger saves that flight, prints a debrief and, if
you were on a race, the race result. You'll hear the voice cues while you fly.

Without `--coach` the logger only records. You can analyse flights later (see [analysis.md](analysis.md)).

| Option | Default | Meaning |
|---|---|---|
| `--coach` | off | speak live cues and print a debrief after each flight |
| `--space` | from the map | `indoor` or `outdoor`: force the coach's profile (see [live-coach.md](live-coach.md#indoor-and-outdoor)) |
| `--port` | `9001` | must match `EndPoint` in `TelemetryConfiguration.json` |
| `--host` | `127.0.0.1` | address to listen on |
| `--out` | `sessions` | where flights are saved |
| `--with-liftoff` | off | end the session and stop when Liftoff quits (used by `coach_service.py`) |

Stop with **Ctrl+C**. The flight in progress is saved first. When a session included drill runs,
it prints a summary and opens the [session report](drills.md#the-session-report).

## 5. Start the coach with Liftoff (optional)

Instead of running the logger in Terminal, you can have the coach start by itself whenever
Liftoff opens:

```sh
python3 coach_service.py install
```

This adds a small macOS login item that checks every 5 seconds whether Liftoff is open. When it
is, it starts the coach and you hear "Coach ready". When you quit Liftoff, the coach finishes the
session: it says "Session over", opens your report and stops. While Liftoff is closed only that
quick check runs. Everything the coach prints goes to `sessions/coach.log`.

```sh
python3 coach_service.py status      # is it on, and is the coach running?
python3 coach_service.py uninstall   # turn it off
```

If you move the fpv-sensei folder, run `install` again. If you start `fpv_logger.py` by hand
while it's on, the login item sees it and doesn't start a second one.

(Steam's per-game launch options can't be used for this on macOS: Steam fails to start the
game when they point at a script.)

## Where things are saved

```
sessions/
  2026-11-24/
    flight_145119.csv         one row per telemetry packet (~100 per second)
    flight_145119_cues.csv    every cue the coach gave during that flight
    report_1616.html          session report (drill sessions)
    replay_093412_MinusTwo.csv / .json   imported Liftoff replays (see analysis.md)
  runs.jsonl                  every scored drill run (history, ladder)
  coach.log                   output of the coach when it starts with Liftoff
replays/                      untouched copies of Liftoff's replay files
```

`sessions/` and `replays/` are your personal flight data. They're git-ignored, so they stay
on your machine.

## Troubleshooting

**"Listening…" but nothing happens when I fly.**
Check that the config file is in
`~/Library/Application Support/LuGus Studios/Liftoff/TelemetryConfiguration.json`, then reset
the drone in Liftoff so it reloads the file. Also check nothing else is using port 9001:
`lsof -nP -iUDP:9001`.

**"Got 60-byte packets, expected 72".**
Liftoff is still using an older version of the config with fewer values. Copy the file again
and reset the drone.

**A long flight file appeared while I was in the menus.**
Liftoff keeps streaming while it's open, even if you aren't flying. The debrief skips flights where
the drone barely moved, but the file is still saved. Stop the logger when you take a break.

**No voice.**
Check the Mac's volume and that `say hello` works in Terminal. The cues are also printed in
the terminal (lines starting with `>>`).
