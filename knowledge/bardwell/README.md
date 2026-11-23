# Joshua Bardwell: Learn to Fly an FPV Drone

Playlist: https://www.youtube.com/playlist?list=PLwoDb7WF6c8lCKhQOTy-Vb9LfW0VAIrTP
(20 lessons, flown in Liftoff)

The coach's advice is based on this series. Each lesson file has our own summaries, short
quotes and timestamps. A point is `verified` once the pilot has watched the timestamp and
confirmed it. The coach only uses `verified` points. Full transcripts are kept locally in
`transcripts/` (git-ignored).

## Lessons

| # | Lesson | Map | Covers for us | Notes | Verified |
|---|---|---|---|---|---|
| 2 | Forward flight and altitude control | Straw Bale | tilt needs throttle; small inputs; acro vs DJI | [02](02-forward-flight-and-altitude-control.md) | 0 / 6 |
| 3 | How to slow down | Straw Bale | pitch = speed; no brakes; don't hover | [03](03-how-to-slow-down.md) | 0 / 7 |
| 4 | Beginning turns | Straw Bale | roll makes you sink; safety position | [04](04-beginning-turns.md) | 0 / 7 |
| 5 | Coordinated turns | Straw Bale | roll + yaw; lean into the turn | [05](05-coordinated-turns.md) | 0 / 9 |
| 6 | Un-coordinated turns | Straw Bale | when sliding / yaw is correct | [06](06-uncoordinated-turns.md) | 0 / 6 |
| 7 | A more complicated environment | Bando City | height bands, gaps, indoor pivots | [07](07-a-more-complicated-environment.md) | 0 / 6 |
| 12 | Extreme altitude limitation | Minus Two | 2 m garage, throttle precision | [12](12-extreme-altitude-limitation.md) | 0 / 6 |
| 14 | Panic stops | open area / building | braking test; pitch back + throttle | [14](14-panic-stops.md) | 0 / 7 |

Not transcribed (beginner basics or advanced freestyle): 1, 8 to 11, 13, 15 to 20.

## Rules that repeat across lessons

| Rule | Lessons | Weak spot it targets |
|---|---|---|
| Throttle controls height, pitch controls speed | 2, 3, 4, 5, 12 | height loss, speed consistency |
| Any tilt (pitch **or** roll) makes you sink, so add throttle | 2, 4 | height loss in turns and when speeding up |
| Yaw changes where you look; roll and pitch change where you move | 4, 5, 6 | skidding turns |
| A turn = roll and yaw the same way + a little pitch back; lean into it | 5 | skidding turns |
| Small, slow inputs (his "one piece of advice") | 2, 3, 7, 12 | indoor precision, smoothness |
| Keep moving slowly forward: don't hover, don't drift backwards | 3, 4, 7 | slow-speed indoor control |
| No brakes: start slowing early; hard stop = pitch back + throttle | 3, 14 | indoor walls, fast stops |

## Where lessons seem to disagree

1. **Slowing down.** Lesson 3 says to level out and coast. Lesson 14 says that was the beginner
   version, and a real stop is pitch back plus added throttle. **Coach uses Lesson 14.**
2. **Turning on yaw.** Lesson 5 says a proper turn uses roll and yaw together, and yaw alone
   skids. Lesson 7 recommends a slow **yaw pivot** when turning inside a building. **Coach rule:**
   at very low indoor speed, a yaw pivot is correct. Above that, judge coordination.
   `detect_coordination.py` currently ignores turns under 15 km/h. That cut-off is ours, not his,
   and still needs choosing.
3. **Holding height.** Lesson 2 calls a 20 m window good enough to move on. Lesson 12 has a 2 m
   garage. Both are right for their level. **Coach judges height against the space you're
   flying in**, e.g. a `--ceiling` setting indoors.

## Verification checklist (key points only: 21 of 54)

Watch each range and confirm the summary matches what he says and shows.

| Lesson | Watch | Check |
|---|---|---|
| 2 | 1:58 to 3:46 | Acro sticks set rotation, not position: nudge and recentre (vs DJI) |
| 2 | 3:46 to 5:13 | Pitching forward makes you sink, so raise throttle |
| 2 | 5:45 to 6:36 | "Much much smaller inputs" is his number one advice |
| 3 | 1:41 to 2:52 | Pitch, not throttle, controls speed |
| 3 | 2:52 to 3:33 | No brakes: levelling out means coasting |
| 3 | 5:31 to 5:55 | Don't hover; keep moving slightly forward |
| 4 | 5:24 to 6:06 | Roll changes direction; rolling makes you sink, so add throttle |
| 4 | 6:36 to 7:14 | Ground coming straight at you = looking where you're going |
| 4 | 7:57 to 9:51 | Safety position: yaw to look, roll level, pitch back, keep moving forward |
| 5 | 8:53 to 9:36 | Hold yaw steady, steer the horizon with roll |
| 5 | 10:46 to 11:39 | Constant horizon angle; about 20° is a rough guide that depends on speed |
| 5 | 13:42 to 14:08 | Coordinated = leaned in, force straight down through the seat |
| 6 | 0:40 to 1:12 | Yaw = where you look; roll/pitch = where you move |
| 6 | 5:22 to 6:01 | Yaw on its own is for style moves once your line is set |
| 6 | 6:09 to 6:33 | Sliding is uncoordinated, and fine when it's what you need |
| 7 | 6:47 to 7:36 | Call your shot: only the gap you picked counts |
| 7 | 8:18 to 8:50 | Indoor turn: slow down, yaw pivot, then tiny pitch and roll |
| 12 | 1:25 to 2:40 | Garage: slow straight line, off floor and ceiling, no bouncing |
| 12 | 3:54 to 4:17 | Tiny precise throttle and stick movements |
| 14 | 3:37 to 4:45 | Braking test: stop without climbing or sinking |
| 14 | 6:16 to 7:19 | Hard stop = pitch back **and** add throttle |
