# Lesson-based advice

fpv-sensei's advice comes from Joshua Bardwell's
[Learn to Fly an FPV Drone](https://www.youtube.com/playlist?list=PLwoDb7WF6c8lCKhQOTy-Vb9LfW0VAIrTP)
series. It was flown in Liftoff, so its lessons map directly to what the logger measures.

## The rule: you check it before the coach uses it

A coach that confidently gives wrong advice is worse than no coach. So every piece of lesson
advice starts out **unverified**, and the coach won't give it until you've:

1. watched the timestamped clip it's based on, and
2. confirmed that our one-line summary matches what Bardwell says and shows.

Until then, the debrief tells you which clip is waiting on you:

```
Lesson advice for this is waiting on your check: L12 3:54, L12 1:25  (then: python3 knowledge.py verify L12.5 L12.2)
```

## Commands

```sh
python3 knowledge.py                    # list the key points and which coach features are on
python3 knowledge.py verify L12.2 L12.5 # mark points as checked
python3 knowledge.py unverify L12.2     # undo
```

```
0 of 21 key points verified

  [ ] L2.3   L2 1:58-3:46  Nudge the stick and let it recentre. Holding it keeps the drone rotating (a DJI habit).
  [ ] L2.4   L2 3:46-5:13  Pitching forward makes you sink. Raise the throttle a little to hold height.
  ...
Features:
  off  cue: Lean into the turn   (needs L5.5, L5.9, L6.5)
```

Point IDs are `L<lesson>.<point>`, e.g. `L12.5` is point 5 of Lesson 12.

## What verifying switches on

| Feature | Needs |
|---|---|
| Live cue "Lean into the turn" | L5.5, L5.9, L6.5 |
| Live cue "Keep moving" | L3.6 |
| Live cue "Safety position" | L4.7 |
| Debrief advice for a problem | that problem's points (see `ADVICE` in `knowledge.py`) |

Once a problem's points are verified, the debrief shows the advice with a link that opens the
video at the right moment:

```
Bardwell L12 "Extreme altitude limitation" 3:54-4:17: Tiny, precise throttle and stick movements.
  https://youtu.be/EGDxYVLIfbw?t=234
```

`--preview` shows unverified advice too, clearly marked, so you can see what you'd get:
`python3 debrief.py --preview <flight.csv>`.

## The notes

`knowledge/bardwell/` holds our notes for the 8 lessons that matter most for freestyle control:
2, 3, 4, 5, 6, 7, 12 and 14. Each file has the key points with timestamps, short quotes, his
drills, and what the lesson changes for the coach. The [README](../knowledge/bardwell/README.md)
there lists the rules that repeat across lessons, the places where lessons seem to disagree
and how the coach handles them, and a checklist of the 21 key points.

The key points and their advice live in `knowledge/bardwell/points.json`. `knowledge.py verify`
updates that file and the status lines in the notes.

The notes are our own summaries, with short quotes and timestamped links. Full transcripts
aren't included. Watch the videos.
