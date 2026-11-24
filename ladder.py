#!/usr/bin/env python3
"""The drill ladder: Bronze / Silver / Gold on each drill, earned within a single session.

A rank has to be earned in one session (not added up over weeks), so it means you can do it
on the day. Each drill recommends the rank to reach on the previous one before you move on.
Like aim-trainer benchmarks: clear the lower rungs first.

Usage:
  python3 ladder.py          your rank on each drill, and what the next rank needs
  python3 ladder.py weeks    best rank per drill, week by week
"""
import sys
from datetime import datetime

RANKS = ["Bronze", "Silver", "Gold"]

# Criteria, all checked within one session:
#   ("finished", n)                 finish n runs
#   ("clean", n)                    n clean runs (every checkpoint, no floor or ceiling touch)
#   ("clean", n, max_kmh)           ... each with typical speed at or under max_kmh
#   ("clean_streak", n)             n clean runs in a row
#   ("reached", k)                  get as far as checkpoint k
LADDER = [
    {"race": "Sensei - Garage Line (L12)", "short": "Garage Line", "after": None,
     "ranks": {"Bronze": [("finished", 3)], "Silver": [("clean", 3)], "Gold": [("clean", 5, 25)]}},
    {"race": "Sensei - Garage Slalom (L4+L12)", "short": "Garage Slalom", "after": ("Garage Line", "Silver"),
     "ranks": {"Bronze": [("finished", 3)], "Silver": [("clean", 3)], "Gold": [("clean_streak", 3)]}},
    {"race": "[Sho] Ouroboros", "short": "Ouroboros", "after": ("Garage Slalom", "Silver"),
     "ranks": {"Bronze": [("reached", 15)], "Silver": [("reached", 25)], "Gold": [("finished", 1)]}},
]


def _clean(r):
    return r["finished"] and not any(r["touches"].values())


def run_speed(r):
    """Typical speed of a run: median of its sections' typical speeds (km/h)."""
    sp = sorted(s["speed"] for s in r["sections"])
    return sp[len(sp) // 2] if sp else 0.0


def measure(runs, crit):
    """How far one session's runs got on one criterion: (value, target)."""
    kind, n = crit[0], crit[1]
    if kind == "finished":
        return sum(r["finished"] for r in runs), n
    if kind == "clean":
        cap = crit[2] if len(crit) > 2 else None
        return sum(_clean(r) and (cap is None or run_speed(r) <= cap) for r in runs), n
    if kind == "clean_streak":
        best = cur = 0
        for r in runs:
            cur = cur + 1 if _clean(r) else 0
            best = max(best, cur)
        return best, n
    if kind == "reached":
        return max((r["reached"] for r in runs), default=0), n
    raise ValueError(kind)


def describe(crit):
    kind, n = crit[0], crit[1]
    if kind == "finished":
        return f"finish {n} run{'s' if n > 1 else ''} in a session"
    if kind == "clean":
        return f"{n} clean runs in a session" + (f" at {crit[2]} km/h or slower" if len(crit) > 2 else "")
    if kind == "clean_streak":
        return f"{n} clean runs in a row"
    if kind == "reached":
        return f"reach checkpoint {n}"
    return kind


def session_rank(step, runs):
    """Highest rank whose criteria are all met by this one session's runs (None if none)."""
    got = None
    for rank in RANKS:
        if all(v >= t for v, t in (measure(runs, c) for c in step["ranks"][rank])):
            got = rank
        else:
            break
    return got


def _better(a, b):
    return (RANKS.index(a) if a else -1) > (RANKS.index(b) if b else -1)


def standing(sessions_by_race):
    """For each ladder step: best rank so far, and progress towards the next one.
    sessions_by_race: race name -> [(start time, [run records])]."""
    out = []
    for step in LADDER:
        sess = sessions_by_race.get(step["race"], [])
        best, when = None, None
        for t, runs in sess:
            r = session_rank(step, runs)
            if _better(r, best):
                best, when = r, t
        nxt = "Bronze" if best is None else RANKS[RANKS.index(best) + 1] if best != "Gold" else None
        progress = []
        if nxt:
            for c in step["ranks"][nxt]:
                v = max((measure(runs, c)[0] for _, runs in sess), default=0)
                progress.append((describe(c), v, c[1]))
        out.append({"step": step, "rank": best, "earned": when, "next": nxt, "progress": progress,
                    "flown": bool(sess)})
    return out


def sessions_by_race(races=None):
    import progress
    import tracks
    races = races or tracks.load_races()
    by_name = {r["name"]: r for r in races}
    return {s["race"]: progress.sessions_for(by_name[s["race"]], races=races)
            for s in LADDER if s["race"] in by_name}


def weeks(sessions):
    """Best rank per drill per ISO week: {(year, week): {short name: rank}}."""
    out = {}
    for step in LADDER:
        for t, runs in sessions.get(step["race"], []):
            wk = tuple(t.isocalendar()[:2])
            r = session_rank(step, runs)
            cur = out.setdefault(wk, {}).get(step["short"])
            if _better(r, cur):
                out[wk][step["short"]] = r
    return dict(sorted(out.items()))


def main():
    sessions = sessions_by_race()
    if sys.argv[1:] == ["weeks"]:
        print(f"  {'week':<10}" + "".join(f"{s['short']:<16}" for s in LADDER))
        for (y, w), ranks in weeks(sessions).items():
            print(f"  {y}-W{w:02}  " + "".join(f"{ranks.get(s['short']) or '-':<16}" for s in LADDER))
        return
    st = standing(sessions)
    ranks = {x["step"]["short"]: x["rank"] for x in st}
    print("Ladder")
    for i, x in enumerate(st, 1):
        step = x["step"]
        head = f"  {i}. {step['short']:<15} {(x['rank'] or '-').upper():<8}"
        if x["rank"]:
            head += f" earned {x['earned']:%d %b}"
        print(head)
        if step["after"] and not _better(ranks.get(step["after"][0]), RANKS[RANKS.index(step["after"][1]) - 1]):
            print(f"       recommended after {step['after'][0]} {step['after'][1]}")
        if not x["flown"]:
            print("       not flown yet")
        elif x["next"]:
            for text, v, target in x["progress"]:
                print(f"       next, {x['next']}: {text}  (best so far: {v} of {target})")
        else:
            print("       top rank. Keep it by flying it in your weekly benchmark.")


if __name__ == "__main__":
    main()
