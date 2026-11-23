# Lesson 12: Extreme Altitude Limitation

Joshua Bardwell, *Learn to Fly an FPV Drone* series, flown in Liftoff.
Video: https://www.youtube.com/watch?v=EGDxYVLIfbw (~5:10)

Key points are our own summaries. Quotes are short excerpts from the auto-captions.
**Status:** `unverified` = taken from captions only. `verified` = the pilot watched the
timestamp and confirmed it. The coach only uses `verified` points.

**Map:** Liftoff level **"Minus Two"**, a parking garage with a roof and about 2 m between
floor and ceiling. Its internal name in replay files isn't known yet. It will show up in the
`.json` next to the first replay you save there.

## Key points

### 1. A ceiling keeps you honest about throttle control (0:38 to 1:17)
> "it has a roof so it is going to keep you honest about your throttle management"
> "this is where we really start to find out how good you are"

With a floor and a ceiling 2 m apart, any sloppy throttle shows up straight away. This is the
warehouse situation from the pilot's notes.

- **We measure:** floor touches ("Height" cue in `coach.py`). Ceiling hits aren't measured yet,
  because telemetry doesn't know where the ceiling is.
- **Status:** `unverified`

### 2. Exercise: fly slowly in a straight line, off the floor and off the ceiling (1:25 to 2:40)
> "use the throttle to stay off the floor and stay off the ceiling and fly straight forward as slowly as you need to"
> "try not to do this boinky boinky boinky boink"

Hover at about 1 m, anywhere between floor and ceiling is fine. Fly forward slowly while the
throttle holds your height. Don't bounce along the floor. If you lose control, it's fine to
set down, coast on the floor, and yaw to face a new direction.

- **We could measure:**
  - Height variation during straight runs (smaller = better).
  - Floor touches per minute.
  - Ceiling hits, by detecting a sudden stop while climbing.
- **Status:** `unverified`. **Key point to check.**

### 3. Exercise: add turns around pillars, 90° then 180°, both directions (2:40 to 3:37)
> "if you can make a 90° turn without just going all into the ceiling you're doing great"
> "we got to stay symmetrical right"

Pick a pillar and turn around it. Start with 90°, then 180°, and do left and right turns. If you
end a turn off your line, slide over with roll (Lesson 6).

- **We measure:** height change through turns (`detect_height_loss.py`). In a garage, a climb
  matters as much as a sink.
- **Status:** `unverified`

### 4. Too fast? Pitch back and slow down (3:37 to 3:45)
> "remember you can pitch back you can slow down get your speed under control"

- **We measure:** speed (not yet judged against a target for indoor flying).
- **Status:** `unverified`

### 5. Tiny, precise throttle and stick movements (3:54 to 4:17)
> "focus on making those tiny precise throttle movements and tiny little movements of the sticks"

- **We could measure:** throttle smoothness, meaning how fast and how often the throttle
  stick moves. The current "Smooth" cue only checks roll, pitch and yaw.
- **Status:** `unverified`. **Key point to check.**

### 6. Practise it for at least 30 minutes (4:52)
> "work on this for a half hour minimum"

- **We could track:** total time flown on Minus Two per week (Phase 3 progress tracking).
- **Status:** `unverified`

## Drill: Minus Two garage

1. Straight lines at about 1 m, slow, no floor or ceiling contact.
2. Then add 90° and 180° turns around pillars, both directions.
3. At least 30 minutes.

**Possible scores:**
- Height variation on straight runs.
- Floor and ceiling contacts per minute.
- Throttle smoothness.
- Height change per turn.
- Left vs right turns compared.

- **Status:** `unverified`

## What this changes for the coach

| Finding | Cue / advice | From |
|---|---|---|
| Near the floor and sinking | "Height" (exists) | 1:42 |
| Near the ceiling and climbing | "Ceiling". Needs the ceiling height, e.g. a `--ceiling 2.0` option for garage sessions | 1:42 |
| Jerky throttle in a tight space | "Small throttle". Extends "Smooth" to the throttle stick | 4:00 |
| Too fast indoors | "Pitch back" | 3:37 |
