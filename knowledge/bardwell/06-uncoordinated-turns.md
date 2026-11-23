# Lesson 6: Un-coordinated Turns

Joshua Bardwell, *Learn to Fly an FPV Drone* series, flown in Liftoff.
Video: https://www.youtube.com/watch?v=umj9YW45sj0 (~8:10)

Key points are our own summaries. Quotes are short excerpts from the auto-captions.
**Status:** `unverified` = taken from captions only. `verified` = the pilot watched the
timestamp and confirmed it. The coach only uses `verified` points.

## Key points

### 1. Yaw changes where you look, not where you move. Roll and pitch change where you move, not where you look (0:40 to 1:12)
> "the yaw axis affects which way you're looking but not which way you're moving"
> "the pitch and roll axis change which way the quadcopter is moving ... but they don't change which way the quadcopter is looking"

This is the basic rule behind both lessons: only roll and pitch bend the path. Yaw on its
own just turns the camera.

- **We measure:** sideslip (look direction vs travel direction) and path turn rate
  (`detect_coordination.py`).
- **Status:** `unverified`. **Key point to check.**

### 2. Roll alone slides the drone sideways for small line corrections (1:20 to 3:07)
> "simply roll to the left and cause the quadcopter to kind of slide to the left"
> "just input a little bit of roll and come on over while still using the yaw stick to look down the fence"

To fix being slightly off your line, slide over with roll instead of turning toward it.
Uncoordinated on purpose, and correct.

- **Coach rule:** sideways slides while the path is roughly straight are **not** a fault.
  Only flag sideslip when the path is actually turning. `detect_coordination.py` already
  does this: it only judges turns where the path bends at least 20° at 25°/s or more.
- **Status:** `unverified`

### 3. Always be able to see where you're moving (3:07 to 3:32)
> "you always want to have a visual reference for where the quadcopter is moving"

When sliding or yawing, you're travelling somewhere other than where the camera points. If
that direction is off-screen, you can't see what you'll hit. He crashes into a silo to show
it.

- **We measure:** nothing yet. Possible check: sideslip larger than half the camera's
  horizontal field of view means you're flying blind. That needs Liftoff's FOV setting.
- **Status:** `unverified`

### 4. Line up gaps first, then fix small misses with roll, not yaw (4:16 to 5:05)
> "if I line it up so I can see the far window through the near window then I know I'm going to fly straight through"
> "roll to the left a little bit and try to get through there without putting in too much yaw and kind of destabilizing myself"

For two gaps in a row: line them up so the far one is visible through the near one, and
correct with small rolls instead of a yaw turn.

- **We measure:** nothing yet. Relevant to indoor flying (doorways, warehouse gaps).
- **Status:** `unverified`

### 5. Yaw on its own is for style moves, once your line is set (5:22 to 6:01)
> "isolating the yaw axis is usually not that useful for flying it's more useful just for doing impressive things that look cool"
> "I would know that I was still going to make that gap if I had it lined up correctly before I started putting the yaw in"

Yawing around to pass through sideways or backwards is fine, because yaw doesn't change your
path. Set the line first, then add yaw.

- **Coach rule:** deliberate yaw while the path stays straight (spins, side-on reveals) is
  **not** a fault. This matters for cinematic shots.
- **Fix needed:** the "yaw-only time" figure in `detect_coordination.py` currently counts
  any yaw with roll centred, including deliberate yaw on a straight path. It should only
  count yaw-only **while the path is turning**.
- **Status:** `unverified`. **Key point to check.**

### 6. Sliding is "uncoordinated" by definition, and that's fine when it's what you need (6:09 to 6:33)
> "technically these are uncoordinated ways"
> "that's fine if that's what you need to do"

- **Coach rule:** "uncoordinated" only means a fault when you meant to make a smooth turn.
- **Status:** `unverified`. **Key point to check.**

## Drill: fence squares, finishing each turn centred over the fence (6:33 to 7:54)

Keep flying the Lesson 5 rectangles, but now finish each turn **directly over the fence**.
Judge the turn so it ends on the line. Starting early with a big wide turn is fine. Aim for
one smooth turn, not one with lots of corrections. If you end up slightly off, slide back over
with roll.

- **We could measure:**
  - Corrections per turn: how often the roll stick changes direction (smooth = few).
  - Line accuracy: distance from a reference line. Needs the fence position or a repeated
    path (the "line repeatability" item on the roadmap).
- **Status:** `unverified`

## What this changes for the coach

| Situation | Before | After this lesson |
|---|---|---|
| Path turning, yaw without roll, big sideslip | fault | still a fault: "Lean into the turn" |
| Path straight, rolled sideways (slide) | not judged | correct technique, never flag |
| Path straight, yawing around (style move) | counted in yaw-only time | correct, exclude from yaw-only time |
| Travelling well outside the camera view | not judged | worth a cue later ("Look where you're going") |
