# Lesson 7: A More Complicated Environment

Joshua Bardwell, *Learn to Fly an FPV Drone* series, flown in Liftoff.
Video: https://www.youtube.com/watch?v=8nuLwkJTWb4 (~11:10)

Key points are our own summaries. Quotes are short excerpts from the auto-captions.
**Status:** `unverified` = taken from captions only. `verified` = the pilot watched the
timestamp and confirmed it. The coach only uses `verified` points.

**Maps:**
- **Bando City:** Free Flight, Skyliner drone. A construction zone with streets, street lights, a
  roundabout and buildings with open floors. Its internal replay name isn't known yet.
- Lessons 2 to 6 were flown on **Straw Bale** (0:30: "finally leave the Straw Bale map"). Your
  replay "01 - Field Day" was on Straw Bale (`StrawBale` in the replay file).

## Key points

### 1. Now add precision: obstacles, lower height, defined lines (0:30 to 1:39)
> "try to refine and add precision to what you've been doing so far"

- **Status:** `unverified`

### 2. Exercise 1: fly the street below street-light height, smooth turns, then the centre line as low as you can (1:39 to 4:36)
> "drop down to the level of the street lights or lower"
> "we don't want to be bouncing off the ground ... and we don't want to be going above the street lights"
> "try to fly over the center line"
> "try to fly as low as you can without tapping the ground"

Steps:
1. Fly down the street at a controlled speed, below the street lights.
2. Turn right around the roundabout at tree height or lower, "nice smooth turn".
3. 180° at the end, then back down the street.
4. When that's easy: hold the centre line, and get as low as you can without touching.

**Judging height:** look at the horizon and at the ground at the bottom of the screen (3:51).

- **We could measure:**
  - Height band: stay between floor and a ceiling (street lights). The same idea as Lesson 12's
    `--ceiling`.
  - Floor touches.
  - Line holding: repeat laps compared with each other (the "line repeatability" roadmap item).
- **Status:** `unverified`

### 3. Exercise 2: fly through gaps in a building: move slowly, line up, centre with roll (4:45 to 6:47)
> "fly slowly forward we'll pick a gap ... we'll line up on that gap and we will fly straight through"
> "I'm going to use the roll axis to get myself onto line centered up through the gap"

Don't hover; keep moving slowly. Line up from the side with more room. Centre with roll, as in
Lesson 6. The second floor is narrower: "very precise with our throttle" and "very small stick
movements".

- **Status:** `unverified`

### 4. Call your shot: only the gap you picked counts (6:47 to 7:36)
> "if you're going for the rightmost gap then get the rightmost gap"
> "it only counts if you call the shot"
> "you're only fooling yourself if you're training"

- **Coach rule:** drills need a target defined **before** the attempt, and scoring should be
  against that target, not "it looked fine".
- **Status:** `unverified`. **Key point to check.**

### 5. Turning inside a building: slow down, turn with yaw, then tiny pitch and roll (7:45 to 8:50)
> "it's going to be very challenging for you to avoid moving the throttle as you turn yaw and bouncing around"
> "you fly in you kind of level out to slow down you make that turn with yaw and then you very very carefully with pitch and roll with very small movements try and fly out"

Inside, he recommends a **slow yaw pivot**, not a banked turn: almost stop, yaw to face the exit,
then creep out with very small pitch and roll. The risk is bumping the throttle while yawing.

- **Coach rule:** at **very low speed indoors**, a yaw-only pivot is the **recommended**
  technique, not a skid. `detect_coordination.py` only judges turns above 15 km/h. Whether that's
  the right cut-off for "pivot" vs "turn" still needs deciding.
- **We could measure:** throttle steadiness during yaw pivots (bouncing).
- **Status:** `unverified`. **Key point to check.**

### 6. Self-paced progression (8:50 to 9:06)
Street → bottom-floor gaps → second floor → through a third-floor window → in a window, turn inside,
out another side. Move on when you're ready.

- **Status:** `unverified`

## Drills (Bando City)

1. **Street run:** below street-light height, roundabout turn, 180°, back. Then centre line, as
   low as possible.
   - **Possible scores:** height band, floor touches, line consistency across laps.
2. **Gaps:** call a gap, fly through it. Bottom floor, then second floor, then a third-floor window.
3. **Indoor turn:** in a window, slow pivot with yaw, out another side.
   - **Possible score:** throttle steadiness during the pivot.

- **Status:** `unverified`

## What this changes for the coach

| Finding | Cue / advice | From |
|---|---|---|
| Over the height band ceiling (e.g. street lights) | "Ceiling" (same as Lesson 12) | 2:11 |
| Throttle bouncing during a slow indoor yaw pivot | "Steady throttle" | 8:27 |
| Slow indoor yaw pivot | **Not** a fault, don't say "Lean into the turn" | 8:42 |
| Drill scoring | Only count the target you named beforehand | 7:28 |
