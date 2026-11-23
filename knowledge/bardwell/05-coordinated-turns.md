# Lesson 5: Coordinated Turns

Joshua Bardwell, *Learn to Fly an FPV Drone* series, flown in Liftoff.
Video: https://www.youtube.com/watch?v=E2V9aPlLSrQ (14:59)

Key points are our own summaries. Quotes are short excerpts from the auto-captions.
**Status:** `unverified` = taken from captions only. `verified` = the pilot watched the
timestamp and confirmed it. The coach only uses `verified` points.

## Key points

### 1. A turn uses roll and yaw in the same direction, plus a little pitch back (4:34)
> "put both of the sticks in the same direction that you want to make the turn"
> "left yaw, left roll and a little bit of pitch back are how you would do a left turn"

- **We measure:** roll and yaw sticks pushed the same way during turns; yaw-only time
  (`detect_coordination.py`).
- **Status:** `unverified`

### 2. Beginner breakdown: yaw, then roll to level the horizon, then pitch forward (6:02 to 7:45)
> "yaw, roll to level the horizon, and pitch forward to begin moving forward"

He has you do the three steps one at a time first, then blend them (14:08).

- **We measure:** nothing directly yet. This is a drill (Phase 3).
- **Status:** `unverified`

### 3. Yaw alone tilts the horizon to the outside of the turn (8:00 to 8:44)
> "I can already see that the horizon is tilting away from me"
> "I'm tilted outside of the turn"

Too much yaw without roll and the drone slides out of the turn. At 9:43 he shows it going
backwards.

- **We measure:** sideslip and yaw-only time. This is the "skidding" result in
  `detect_coordination.py`.
- **Status:** `unverified`

### 4. Hold a little yaw steady and steer the horizon with roll (8:53 to 9:36)
> "put in a little bit of yaw and I'm just going to hold it"
> "let's use the roll axis to steer the horizon"

- **We measure:** whether the yaw stick stays steady during a turn while roll does the
  correcting (not built yet).
- **Status:** `unverified`. **Key point to check.**

### 5. Lean into the turn like a motorcyclist, and keep the horizon angle constant (9:59 to 11:39)
> "I'm leaned into the turn, think about a motorcyclist going around a curve"
> "just the right amount of roll so that the horizon stays at the same angle"

Too much roll makes the horizon steeper and you fall into the ground. Too little and the
horizon flattens, then tilts the other way. He suggests about 20° of horizon tilt at most
"it depends on how fast you're going" (10:52).

- **We measure:** whether bank angle stays steady through the turn (not built yet). The
  20° figure is a beginner guide at his speed, not a target. Faster turns need more bank.
- **Status:** `unverified`. **Key point to check.**

### 6. Use pitch to keep the horizon still on screen (11:39 to 12:04)
> "so that the horizon is neither climbing nor falling in the screen"

Pitched back too far, the horizon falls on screen. Not back enough, it climbs and you end
up pointing at the ground.

- **We measure:** pitch stick during turns; height loss in turns (`detect_height_loss.py`).
- **Status:** `unverified`

### 7. Throttle controls height, pitch controls speed (7:45, 13:08)
> "manage our speed by pitching forward and pitching back"
> "manage our altitude by raising and lowering the throttle"

- **We measure:** height loss (throttle) and speed consistency (pitch).
- **Status:** `unverified`

### 8. Enter turns at a moderate, steady speed (3:57 to 4:19)
> "not too fast, not too slow, so that you can make the turn without having to adjust your
> speed at the same time"

- **We measure:** speed change across a turn (not built yet); "Hold speed" cue on passes.
- **Status:** `unverified`

### 9. Definition: a coordinated turn means no sideways force (13:42 to 14:08)
> "coordinated turn is the term that we use to describe this style of turn where the quad is
> leaned nicely into the turn"
> "you would just feel a nice gravity vector, acceleration vector, down through the bottom of
> the seat"

This is the physics behind our sideslip measure: in a coordinated turn the drone travels
where it's pointing and nothing pushes it sideways.

- **We measure:** sideslip (`detect_coordination.py`).
- **Status:** `unverified`. **Key point to check.**

## Drill: rectangles around the fence (12:59 to 13:42)

Follow the field fence in rectangles, doing both left and right turns. Stay about treetop
height, climbing and descending with the ground. Control speed with pitch and height with
throttle. Start with the broken-down turn (point 2), then blend yaw and roll (point 4).

- **Map:** the field with a fence he flies in this lesson. Name not stated, so still to
  identify.
- **Status:** `unverified`

## Setup note (1:03 to 2:03)

He makes a custom copy of the Skyliner in Tools → Workbench → Drone editor, with the camera
lowered from the default 40° to 25° (the lowest the editor allowed). He normally flies 15°.
For comparison, the drone in your saved replays uses 45°.

## Ideas for live cues (from his wording)

| Fault we detect | Cue | From |
|---|---|---|
| Skidding / yaw-only turn | "Lean into the turn" | 9:59 |
| Bank angle wandering mid-turn | "Hold the horizon" | 11:09 |
| Roll and yaw opposite or roll missing | "Roll with your yaw" | 4:40 |
