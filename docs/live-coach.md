# Live coach and debrief

Start the logger with `--coach` and fpv-sensei speaks short cues while you fly, then prints a
debrief at the end of every flight.

```sh
python3 fpv_logger.py --coach
```

## Cues

Cues are one or two words, so you can react without taking your eyes off the screen. Each is
also printed in the terminal, with the numbers behind it:

```
  >>   30.0s  Height         0.3 m up, sinking -0.6 m/s
  >>   47.4s  Clean turn     31 deg, 0.7s, lost 0.1 m
  >>   56.9s  Throttle       sinking -1.3 m/s, bank 28
```

| Cue | When you hear it | What to do |
|---|---|---|
| **Throttle** | You're banked more than 25° and sinking faster than 1 m/s | Add throttle: a banked drone has less lift |
| **Clean turn** / **Lost N metres** | A banked turn just ended. It's clean if you lost less than 1 m | Feedback on the turn you just flew |
| **Height** | Under 1.5 m and on course to hit the ground within 0.5 s | Catch the sink with throttle, now |
| **Smooth** | A stick moved faster than 3.5 full-stick lengths per second | Smaller, slower inputs |
| **Hold speed** | Speed drifted more than 30% during a straight pass | Hold pitch steady to hold speed |

Three more cues come from Joshua Bardwell's lessons. They stay **off** until you've watched the
lesson clip they're based on and confirmed it (see [lessons.md](lessons.md)):

| Cue | When | Needs |
|---|---|---|
| **Lean into the turn** | The path is turning but the drone is sliding sideways (skidding) | L5.5, L5.9, L6.5 |
| **Keep moving** | Hovering in place | L3.6 |
| **Safety position** | Drifting sideways or backwards at low speed | L4.7 |

### Not too chatty

- At most one cue every 3 seconds, and the same cue at most every 6 seconds.
- **Throttle** and **Height** are urgent and skip the 3-second wait.

## On a drill: quiet, with feedback between runs

Once you fly through a race's start box, the coach stops speaking for the rest of that run. In
testing, mid-run cues came too late to act on: most floor hits develop in under a second, faster
than a word can be spoken and acted on. Mid-turn, it's also hard to tell what a one-word cue
wants you to do. The checkpoints are your feedback during the run.

Instead, the coach speaks one plain sentence while you reset, naming the place on the course:

```
Clean run, 24 seconds. That's 2 clean runs this session.
Finished in 21 seconds, three floor touches, after the right gap on the way back and after the left gap.
Down after the right gap on the way back.
```

Every few runs, if the same place keeps going wrong, it adds one tip for the next run:
*"Most of your floor touches are at the turnaround. Go in higher."* See [drills.md](drills.md#reading-your-results).

Cues are still logged (marked "not spoken") so the debrief can use them.

## Indoor and outdoor

A car park has about 2 m between floor and ceiling. Outdoors you have 20 m or more. So indoors,
turns are judged more strictly:

| | Outdoor | Indoor |
|---|---|---|
| A turn counts as clean if it lost less than | 1 m | 0.3 m (otherwise "Lost height") |
| Debrief: turn height loss flagged above (per 90°) | 1.5 m | 0.5 m |

The profile is picked from where you spawn. Minus Two is indoor, and every other map is outdoor
for now. To add an indoor map, put it in `INDOOR_MAPS` in `tracks.py` along with its spawn point
in `DEFAULT_SPAWN`. To force a profile:

```sh
python3 fpv_logger.py --coach --space indoor
python3 coach.py --space indoor <flight.csv>
```

Outdoors, "Clean turn" meant losing up to 1 m. In the garage, that let the coach say
"Clean turn" just before a floor hit. With the indoor limit, that dropped from 4 times to 1 across
53 Minus Two runs that ended on the floor.

We also tried warning earlier indoors, plus an "Up" cue before each checkpoint box. Across 90
slalom runs, the pilot found them late and hard to act on, so they were dropped in favour of
feedback between runs.

## Debrief

When a flight ends (crash, reset or map change), the debrief names the **one main thing to work
on**, plus up to three other things it saw:

```
Debrief: sessions/2026-11-24/flight_094811.csv  (156 s)
  Main thing to work on: Close calls with the ground: 8x (3.1 per minute)
    Lesson advice for this is waiting on your check: L12 3:54, L12 1:25  (then: python3 knowledge.py verify L12.5 L12.2)
  Also seen: Skidding turns: 3 of 12 turns slid sideways (median sideslip 23°, coordinated is under 10°); ...
```

Once you've verified the matching lesson points, the "waiting on your check" line becomes the
advice itself, with a YouTube link that jumps to the right timestamp.

What it looks for:

| Problem | Measured as |
|---|---|
| Losing height in turns | Banked turns that lost more than 1.5 m per 90° of turn |
| Skidding turns | Turns where the nose pointed 30°+ away from the direction of travel |
| Close calls with the ground | "Height" moments per minute |
| Drifting sideways or backwards | "Safety position" moments per minute |
| Hovering | "Keep moving" moments per minute |
| Jerky sticks | "Smooth" moments per minute |
| Speed drifting | "Hold speed" moments per minute |

Problems are ranked by how often they happened, times a weight. By default, height loss in
turns, skidding and ground close calls count 3x, because they matter most for smooth footage.
Change `WEIGHT` in `debrief.py` to match what you're working on.

Debrief any saved flight, the newest one by default:

```sh
python3 debrief.py                                   # newest flight
python3 debrief.py sessions/2026-11-24/flight_094811.csv
python3 debrief.py --preview <flight.csv>            # also show advice you haven't verified yet
```

## Replaying the coach on an old flight

```sh
python3 coach.py sessions/2026-11-24/flight_094811.csv
python3 coach.py --preview <flight.csv>              # include the Bardwell cues that are still off
```

This prints every cue the coach would have spoken. It's useful when tuning thresholds. Stick
smoothness isn't judged on Liftoff replays, because they're recorded at only 10 samples per second.

## Tuning

Every threshold is a named constant at the top of `coach.py`, with a comment. For example:

```python
SINK_CUE_MS = 1.0            # sinking faster than this mid-turn -> "Throttle"
LOW_HEIGHT_M = 1.5           # above the launch height
STICK_RATE_LIMIT = 3.5       # stick units per second, measured over STICK_WINDOW_S
GLOBAL_COOLDOWN_S = 3.0      # never speak more often than this
```

Heights are measured from where the flight started, so "1.5 m" means 1.5 m above your take-off
point.
