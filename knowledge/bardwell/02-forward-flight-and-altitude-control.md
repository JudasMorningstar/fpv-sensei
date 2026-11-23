# Lesson 2: Forward Flight and Altitude Control

Joshua Bardwell, *Learn to Fly an FPV Drone* series, flown in Liftoff (Straw Bale map).
Video: https://www.youtube.com/watch?v=CNJQduiIBos (~8:30)

Key points are our own summaries. Quotes are short excerpts from the auto-captions.
**Status:** `unverified` = taken from captions only. `verified` = the pilot watched the
timestamp and confirmed it. The coach only uses `verified` points.

## Key points

### 1. From a hover at treetop height, pitch forward very slightly to move (0:38 to 1:20)
> "push the right stick forward very slightly to pitch the quad forward"

- **Status:** `unverified`

### 2. Good enough to move on: height held within about 20 m; within 5 m is excellent (1:42 to 1:58)
> "if you can hold your altitude within about a 20 m window then you're probably good to go"
> "within like a 5 m window you might be doing better than me"

This is a beginner standard for open, high flying. It's not the target for low or indoor work
(Lesson 12 has about 2 m).

- **Status:** `unverified`

### 3. Acro sticks command rotation, not position: nudge and recentre. DJI habits don't transfer (1:58 to 3:46)
> "if you are used to flying a DJI style of drone you may be used to holding the stick forward in order to fly forward"
> "you are always inputting rotational commands not positional commands"
> "if I continue to hold the stick forward it will continue to rotate till it crashes"

In Acro, holding a stick keeps the drone **rotating**. You nudge to set an angle, then recentre.
A GPS-style DJI drone treats the stick as "move there".

- **Relevance:** you fly a DJI Avata 2. In **Manual** mode it's acro, so this applies. If you
  also fly Normal or Sport mode, those habits (holding the stick to keep going) will fight you.
- **We could measure:** long held stick deflections during straight flight (holding instead of
  nudging).
- **Status:** `unverified`. **Key point to check.**

### 4. Pitching forward makes you sink, so raise the throttle and find the new position (3:46 to 5:13)
> "when I pitch forward ... less of my thrust is pushing down and therefore I will begin to descend"
> "as you pitch forward you also need to adjust throttle to maintain your altitude in fact you need to increase throttle"

The general rule behind Lesson 4's "rolling makes you sink": **any tilt away from level takes
thrust away from holding you up**. Forward flight needs a higher throttle position than hovering.

- **We measure:** height loss (`detect_height_loss.py`, the "Throttle" cue).
- **Could add:** height loss when speeding up on straight runs, not just in turns.
- **Status:** `unverified`. **Key point to check.**

### 5. His number one advice: much smaller, slower inputs (5:45 to 6:36)
> "if I could give one piece of advice to everyone learning to fly it would be make much much smaller inputs"
> "make tiny little corrections slow corrections"
> "you have to be able to do the slow stuff first and then you can do the fast stuff"

- **We measure:** stick rate ("Smooth" cue in `coach.py`). He includes **throttle**, which "Smooth"
  doesn't check yet (see Lesson 12).
- **Status:** `unverified`. **Key point to check.**

### 6. Final exam: fly low, climb over the trees, come back down, no bouncing (6:45 to 8:07)
> "a common mistake would be to just drop throttle entirely and then ... bounce off the ground"
> "as soon as you start seeing yourself begin to descend that's the correct throttle position"

Hover at hay-bale height, fly forward low, raise throttle to clear the trees, lower it **just
enough** to start descending, and raise it again near the ground to stop the descent.

- **Relevance:** following the terrain, which is basic for cinematic outdoor shots.
- **We could measure:**
  - Sink rate after you cut throttle.
  - Floor touches after a descent: the "Height" cue.
- **Status:** `unverified`

## Drill: low, over the trees, and back down (Straw Bale, 6:45)

**Possible scores:**
- Height held at low level.
- Smooth climb over the trees.
- No ground bounce on the way back down.
- Throttle smoothness.

- **Status:** `unverified`

## What this changes for the coach

| Finding | Cue / advice | From |
|---|---|---|
| Sinking as you speed up | "Throttle": any tilt needs more throttle, not only turns | 4:43 |
| Big, sudden throttle cut then ground bounce | "Small throttle": just enough to start descending | 7:33 |
| Holding a stick deflected (DJI habit) | "Nudge and recentre" | 2:07 |
