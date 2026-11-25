# Drills and race scoring

fpv-sensei's drills are **ordinary Liftoff tracks and races**: the same kind of files Liftoff's
in-game track editor saves. You fly them in Liftoff's race mode, with its own checkpoints and
timer. The logger then scores every run in more detail than the game does.

The game itself is never modified.

## Install

```sh
python3 make_tracks.py --install
```

Restart Liftoff, or reload its track list. The drills appear among your own tracks and races,
named `Sensei - …`. Running the command again updates the same drills rather than adding copies.

Liftoff **doesn't save replays of race runs**, so keep the logger running while you fly them:

```sh
python3 fpv_logger.py --coach
```

## The drills

Both drills are on the **Minus Two** map (an underground car park) and start from its default
spawn point. Every checkpoint box spans only **0.4 to 1.8 m** above the floor. If you skim the
floor or the ceiling while passing one, you miss that checkpoint. That's on purpose: both drills
train precise height control in a tight space.

### Sensei - Garage Line (L12)

Based on Lesson 12 of Joshua Bardwell's *Learn to Fly* series, "Extreme altitude limitation".

1. From the spawn point, fly **slowly** up the lane through 5 boxes, at about 1 m height.
2. Turn around after the last glowing cone on the floor.
3. Fly back through all 5 boxes.

That's 10 checkpoints. Aim for a **clean run**: every checkpoint, no floor or ceiling touches.
Speed isn't the goal. Bardwell's advice is to fly as slowly as you need to. A good target is
15 to 20 km/h, which takes about 20 s for the whole drill.

### Sensei - Garage Slalom (L4+L12), experimental

The Garage Line with tight S-turns around pillars (Lessons 4 and 12). It's new and hasn't had
many runs yet.

1. Fly through the start box.
2. Cut **left** through the pillar gap marked by the first glowing cone, then **right** through
   the next gap.
3. Carry on up the lane through 2 boxes, and turn around after the last cone.
4. Weave back the same way: right gap, left gap, start box.

That's 10 checkpoints and 4 S-turns. Every turn has to stay inside the 0.4 to 1.8 m band, which
is exactly where most pilots lose height.

## Reading your results

During a drill run, the voice coach stays quiet. After each run, it says one sentence about how
it went, naming the place on the course ("the right gap", "the turnaround"). Every few runs it
adds a tip about your trouble spot. The terminal shows the same, plus a running tally:

```
Race Sensei - Garage Slalom (L4+L12): FINISHED in 23.4 s (2 floor touches)
  Coach: Finished in 23 seconds, two floor touches, both after the right gap on the way back. Most of your floor touches are after the right gap on the way back. Go in higher.
  Sensei - Garage Slalom (L4+L12) this session: 3 runs, 3 finished, 1 clean, best 20.6 s. Trouble spot: ...
```

When you stop the logger (Ctrl+C), you get a session summary compared with your previous session:

```
Session summary
  Sensei - Garage Slalom (L4+L12): 3 runs, 3 finished, 1 clean, best 20.6 s
    previous session (24 Nov 16:16): 90 runs, 17 finished, 1 clean, best 19.6 s
    trouble spot: after the right gap on the way back (floor)
```

Your progress across every session:

```sh
python3 progress.py            # every race you've flown
python3 progress.py slalom     # just the slalom
```

```
Sensei - Garage Slalom (L4+L12)
  session            runs  finished  clean  best      trouble spot
  24 Nov 15:49         13         0      0  -         after the left gap (floor)
  24 Nov 16:16         90        17      1  19.6 s    after the left gap (floor)
```

A session is a group of flights with no gap longer than 20 minutes.

### The ladder

Each drill has three ranks, and each rank has to be earned within **one session**, so it means
you can do it on the day:

| Drill | Bronze | Silver | Gold |
|---|---|---|---|
| Garage Line | finish 3 runs | 3 clean runs | 5 clean runs at 25 km/h or slower |
| Garage Slalom (after Garage Line Silver) | finish 3 runs | 3 clean runs | 3 clean runs in a row |
| Ouroboros (after Garage Slalom Silver) | reach checkpoint 15 | reach checkpoint 25 | finish |

```sh
python3 ladder.py          # your pilot rank, your rank on each drill, and what comes next
python3 ladder.py weeks    # best rank per drill and pilot rank, week by week
python3 ladder.py best     # your best clean flight on each style and footage measure
```

The coach announces a new rank as soon as you earn it: *"New rank: Silver on the Garage Line."*
Ranks are defined in `LADDER` at the top of `ladder.py`.

### Pilot ranks

On top of the drill ranks, you have one pilot rank. Each needs the one before it:

| Pilot rank | Needs |
|---|---|
| Student | where everyone starts |
| Garage Rat | Garage Line Silver |
| Gap Threader | Garage Line Gold + Garage Slalom Silver |
| Line Holder | Garage Slalom Gold, with smooth sticks and coordinated turns on the same runs |
| Cinematic | Ouroboros Gold, with smooth sticks, coordinated turns and height held on the same runs |

The style checks are judged only on the **clean runs that earned the medal**, all together:
any 3 clean runs in a row for Slalom Gold, and one clean finish for Ouroboros Gold (a finish
with a floor touch earns the Ouroboros medal but can't make you Cinematic). Each check is
measured from the start gate to the finish:

- **smooth sticks**: jerky stick moments (the same check as the coach's "Smooth" cue). Not
  judged on 10 Hz replays.
- **coordinated turns**: share of turns under 10° sideslip (`detect_coordination.py`)
- **height held**: share of banked turns that lose less than the limit per 90° of turn
  (`detect_height_loss.py`): 0.5 m indoors and 1.5 m outdoors, depending on the map

A check needs at least 6 turns to be judged. Each bar is set to **your own best clean flight**
on that measure (`python3 ladder.py best`), so to pass you have to fly every qualifying run as
well as your best one. When your best flights get better, raise the bars (`SMOOTH_MAX_PER_MIN`,
`COORD_MIN_SHARE`, `HOLD_MIN_SHARE` in `ladder.py`). The coach says *"You're now a Gap
Threader."* when you move up. Check results only give numbers, never advice.

### The session report

When you stop the logger, a report opens in your browser. Make one for any day with
`python3 report.py 2026-11-24 --open`. For each drill in the session it shows:

- your pilot rank at the top, then your rank, and the session's numbers next to your previous session's
- the **biggest problem**, in one sentence, compared with your best run
- **footage**: camera shake, camera snaps, throttle pumps and height wobble on straights, for
  this session's clean runs against your best clean run (see
  [analysis.md](analysis.md#detectors))
- **the course from above**: every run in gray, your best run coloured by height, and every floor
  touch, ceiling touch and crash marked (hover for details)
- **height along the course**, inside the band of the checkpoint boxes: your typical run this
  session against your best run (hover to read off values)
- the section table (now with height wobble per section), and your sessions over time

Reports are saved as `sessions/<date>/report_<time>.html`.

### Section by section, against your best run

```sh
python3 progress.py sections slalom
```

```
Sensei - Garage Slalom (L4+L12): session 24 Nov 16:16 (90 runs), section by section, worst first
  compared with your best clean run (flight_164136, 23.5 s)
  section                                     problems   lowest point        sink       speed
                                               per run     you / best  you / best  you / best
  after the right gap on the way back             0.96    0.03 / 0.69   1.3 / 0.5     16 / 18
  at the turnaround                               0.49    0.21 / 0.93   1.2 / 0.9     20 / 20
  ...
```

Each run is split into **sections**, the stretches between consecutive checkpoints. The table
shows your latest session's typical numbers for each section next to your **best clean run**
(the clean run that kept the most room above the floor). The worst section is listed first.
In the example, the right gap on the way back is the problem. You fly it at the same speed as your
best run, but sink more than twice as fast, so the fix is height and throttle, not slowing down.

Scored runs are kept in `sessions/runs.jsonl`, so reports are instant. A new flight is scored
the first time a report needs it. `python3 runs.py --rebuild` rescores everything.

### Every run, in detail

The logger also prints one line per run:

```
Race Sensei - Garage Line (L12): FINISHED in 11.1 s - clean
Race Sensei - Garage Line (L12): FINISHED in 17.2 s (4 floor touches)
Race Sensei - Garage Line (L12): reached the end but missed #8 (1 ceiling touch)
Race Sensei - Garage Line (L12): 9/10 checkpoints, stopped by the floor
```

For a whole session, run:

```sh
python3 tracks.py 2026-11-24                 # every flight that day
python3 tracks.py sessions/2026-11-24/flight_144426.csv ...   # chosen flights
```

```
=== Sensei - Garage Line (L12)  (MinusTwo, 10 checkpoints): 17 attempts
  flight_144426      10/10  FINISHED  1 f-touch   15.4s
  ...
  Best: 10/10 (flight_145119)   Finished 12x, fastest 11.1 s
  Missed checkpoints: #8: 1x, #7: 1x
  Clean runs (every checkpoint, no floor or ceiling touch): 2 of 17
  Where runs stopped (checkpoint they were going for): #10: 2, #6: 1
  What ended them: wall/object 2, floor 1
    floor hits: typical sink -1.8 m/s at 33 km/h
  First half vs second half (typical checkpoints reached): 10 -> 10
  Checkpoint   passes  height  speed   off-centre   (box centre height)
   #1           17   1.03 m   26 km/h   0.1 m      1.10 m
   #2           17   1.25 m   36 km/h   0.3 m      1.10 m
   ...
```

What to look at:

- **Clean runs** is the number that matters most.
- **Where runs stopped** and **what ended them** show your problem spot. For example, most runs
  ending on the floor before checkpoint 7 points to one particular turn.
- **The checkpoint table** shows how you flew through each box. If your speed keeps climbing
  through the run (26 → 54 km/h in the example above), you're speeding up when you should be
  holding steady.
- **First half vs second half.** If you get worse as the session goes on, you're probably tired.
  Take a break.

### Any Liftoff race, not just ours

`tracks.py` reads every race on your Mac, including ones you build yourself and Steam Workshop
races you subscribe to. List them with:

```sh
python3 tracks.py
```

A flight is matched to a race by where you spawned, and where several races share a spawn
point, by which one you actually flew through. A race is skipped if its track isn't installed,
for example a race built on one of Liftoff's own built-in tracks, which aren't stored as files
on your Mac.

**Free flight on a drill map.** Liftoff's telemetry doesn't say whether you're in race mode. So
if you fly through a drill's start box in free flight, fpv-sensei treats it as a drill run: the
voice goes quiet and you get a run summary.

## Making your own drill

Drills are defined in `make_tracks.py` as plain Python dictionaries:

```python
GARAGE_LINE = {
    "key": "garage-line",                       # folder name in tracks/ and part of the fixed IDs
    "name": "Sensei - Garage Line (L12)",       # name shown in Liftoff
    "description": "...",
    "env": "MinusTwo",                          # Liftoff map
    "boxes": {                                  # checkpoint boxes, each with a glowing cone under it
        "b1": {"pos": (15.6, -56), "face": "z", "width": 3.5},
        ...
    },
    "cones": [(15.6, 2)],                       # extra floor cones (e.g. the turnaround mark)
    "order": ["b1", "b2", ..., "b2", "b1"],     # the order to fly through the boxes
    "added": "2026-11-24 14:40",                # flights before this aren't counted as runs of it
    "labels": {"b1": "first box", ...},         # spoken names, for feedback between runs
}
```

- **`pos`** is `(x, z)` in Liftoff's map coordinates, in metres. You can read them from your own
  flight CSVs (`pos_x`, `pos_z`).
- **`face`** says which way you fly through the box: `"z"` means along the map's z axis, `"x"`
  along its x axis.
- **`order`** can reuse a box: an out-and-back drill passes each box twice.
- **Height** is set for all boxes by `BOX_Y` and `BOX_H` (centre 1.1 m, height 1.4 m).

Add your drill to the `DRILLS` list and run `python3 make_tracks.py --install`.

**Finding open space.** You can't see a map's walls and pillars in a file. The safest way to
place boxes is where you've already flown. Minus Two's pillars stand on a 7.8 m grid, at
`x = 3.9 + 7.8i` and `z = 3.9 + 7.8j`, so the open lanes are at x = 7.8, 15.6, 23.4… and the gaps
between pillars at z = −46.8, −39.0…. The default spawn is at (15.8, −66.5), facing +z.

Please share drills that work well. See [CONTRIBUTING](../CONTRIBUTING.md).
