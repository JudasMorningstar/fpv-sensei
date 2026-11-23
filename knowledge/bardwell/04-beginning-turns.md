# Lesson 4: Beginning Turns

Joshua Bardwell, *Learn to Fly an FPV Drone* series, flown in Liftoff.
Video: https://www.youtube.com/watch?v=x0eBWQqKpeg (~10:30)

Key points are our own summaries. Quotes are short excerpts from the auto-captions.
**Status:** `unverified` = taken from captions only. `verified` = the pilot watched the
timestamp and confirmed it. The coach only uses `verified` points.

## Key points

### 1. Flying a drone means rotating it and changing its thrust, so turning is harder than it looks (0:46 to 1:20)
> "flying a drone is about rotating the drone and changing the thrust"

He builds the turn up in stages, one input at a time.

- **We measure:** nothing directly. Background for the other points.
- **Status:** `unverified`

### 2. Yaw is like rotating a turret: it changes where you look, not where you move (2:22 to 3:51)
> "the yaw stick is almost like just rotating a turret on top of the drone"
> "it isn't changing the direction that the thrust vector is pointing"

The same rule as Lesson 6 point 1, shown from the outside view.

- **We measure:** sideslip and path turn rate (`detect_coordination.py`).
- **Status:** `unverified`

### 3. Yawing 90° turns forward pitch into sideways lean (4:00 to 5:07)
> "when I yaw to the left that forward tilt is translated into right lean"

The physics behind Lesson 5 point 3: yaw during forward flight tilts the drone to the
**outside** of the turn, so it slides outward.

- **We measure:** sideslip during turns.
- **Status:** `unverified`

### 4. Roll is what changes your direction, and rolling makes you sink, so add throttle (5:24 to 6:06)
> "the answer to being able to turn the drone is the roll axis"
> "you will begin to descend and you will need to raise the throttle if you don't want to fall into the ground"

Tilting the drone points some of the thrust sideways, so less of it holds you up. This
matches your **height loss in turns** directly: the fix is more throttle as you roll in.

- **We measure:** height lost in banked turns (`detect_height_loss.py`); live "Throttle" cue
  (`coach.py`).
- **Status:** `unverified`. **Key point to check.**

### 5. First turn: roll to start moving sideways, then yaw to look where you're going (6:13 to 7:48)
> "roll to the left and begin moving left and then yaw to the left to look in the direction I'm going"
> "you want to see the ground moving up towards you in a straight line"

How to tell you're looking where you're going: the ground comes **straight** toward you on
screen. If it moves in at an angle, you're "cocked off to the side". He practises this high up
(40 to 50 m) to stay away from the ground.

- **We measure:** sideslip. Near 0° means the ground comes straight at you. This is a visual
  check the pilot can use while flying.
- **Status:** `unverified`. **Key point to check.**

### 6. Throttle for height, pitch for speed, all the time (7:48)
> "adjusting our altitude with the throttle and adjusting our speed with pitch"

The same rule as Lesson 5 point 7.

- **Status:** `unverified`

### 7. The safety position: how to recover when things go wrong (7:57 to 10:07)
> "the first thing you're going to do is use the yaw stick to turn and look in the direction that the drone is moving"
> "use the roll stick to level the horizon"
> "use pitch to slow down our speed"
> "we don't want to be hovering because if we try to hover we are probably going to end up drifting backwards, drifting sideways and crashing"

Three steps, in order:
1. **Yaw** to look where you're moving (the ground comes toward you and underneath you).
2. **Roll** to level the horizon.
3. **Pitch** back to slow down.

The result: moving forward **slowly**, horizon level. Don't stop to hover, because you'll drift
backwards or sideways into something. Always keep moving slightly forward.

- **Relevance:** your indoor weak spot (slow-speed precision). The low flights from 23 Nov
  had the most skidding and the most floor touches.
- **We could measure:**
  - Time spent hovering or drifting sideways/backwards at low speed.
  - Whether you recover in his order (yaw, then roll, then pitch) after a big slide.
- **Possible live cue:** "Safety position" when you're sliding sideways or backwards at low
  speed.
- **Status:** `unverified`. **Key point to check.**

## Drills

1. **Yaw only (2:15):** fly forward and yaw. Notice you keep moving the same way while the view
   turns.
2. **Roll only (5:24):** from a hover, roll left and right to slide. Add throttle to hold
   height.
3. **Roll then yaw (6:36):** at 40 to 50 m, roll to slide, then yaw until the ground comes
   straight at you. Both directions.
4. **Safety position (7:57):** whenever you lose control, yaw to look where you're going, roll
   level, pitch back, and keep moving slowly forward.

- **Status:** `unverified`

## What this changes for the coach

| Finding | Cue / advice | From |
|---|---|---|
| Sinking in a banked turn | "Throttle". Rolling tilts thrust sideways, so add throttle as you roll in | 5:43 |
| Skidding turn | Check the ground comes straight at you | 6:52 |
| Sliding sideways/backwards at low speed | "Safety position": yaw to look, roll level, pitch back, keep moving forward | 7:57 |
