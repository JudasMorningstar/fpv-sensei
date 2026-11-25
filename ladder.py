#!/usr/bin/env python3
"""The drill ladder: Bronze / Silver / Gold on each drill, earned within a single session,
and pilot ranks on top of it (Student -> Garage Rat -> Gap Threader -> Line Holder -> Cinematic).

A rank has to be earned in one session (not added up over weeks), so it means you can do it
on the day. Each drill recommends the rank to reach on the previous one before you move on.
Like aim-trainer benchmarks: clear the lower rungs first.

The top two pilot ranks also need style checks (smooth sticks, coordinated turns, height held
in turns), judged on the same clean runs that earned the medal, so the rank means "clean and
smooth on the same runs". Each bar is your own best clean flight on that measure (ladder.py best).

Usage:
  python3 ladder.py          your pilot rank, your rank on each drill, and what comes next
  python3 ladder.py weeks    best rank per drill and pilot rank, week by week
  python3 ladder.py best     your best clean flight on each style and footage measure (where the bars come from)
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


# Pilot ranks, in order; each needs the one before it. A requirement is (drill, medal) or
# (drill, medal, checks): the checks must pass on the clean runs that earned that medal.
PILOT_RANKS = [
    ("Student", []),
    ("Garage Rat", [("Garage Line", "Silver")]),
    ("Gap Threader", [("Garage Line", "Gold"), ("Garage Slalom", "Silver")]),
    ("Line Holder", [("Garage Slalom", "Gold", ("smooth", "coordinated"))]),
    ("Cinematic", [("Ouroboros", "Gold", ("smooth", "coordinated", "height"))]),
]

# Style check bars: your best clean flight on each measure (python3 ladder.py best), judged over
# all the qualifying runs together. Raise them when your best flights get better.
SMOOTH_MAX_PER_MIN = 0.0    # jerky stick moments per minute; best: 0 (Slalom 24 Nov 16:41 and 21:26)
COORD_MIN_SHARE = 0.25      # share of turns under 10 deg sideslip; best: 1 of 4 (Slalom 24 Nov 16:41 and 21:21)
HOLD_MIN_SHARE = 1.0        # share of banked turns within the height-loss limit; best: all (Slalom 24 Nov 16:41, 21:24, 22:13, 22:15)
MIN_TURNS = 6               # fewer turns than this can't show a pattern: "not enough turns to judge"
CHECK_NAMES = {"smooth": "smooth sticks", "coordinated": "coordinated turns", "height": "height held in turns",
               # footage measures (detect_footage.py): shown by `ladder.py best`, not rank checks (yet)
               "shake": "camera shake", "snaps": "camera snaps", "pumps": "throttle pumps (straights)",
               "wobble": "height wobble (straights)"}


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


# ---- style checks ------------------------------------------------------------------------

def qualifying_sets(step, medal, runs):
    """The groups of clean runs in one session that earn `medal` on their own, for judging the
    style checks on. Only clean finished runs count. A medal for n runs (clean, in a row, or
    finished) is judged on every n consecutive clean runs; consecutive in the session for streaks."""
    n = max(c[1] for c in step["ranks"][medal] if c[0] != "reached")
    cap = next((c[2] for c in step["ranks"][medal] if c[0] == "clean" and len(c) > 2), None)
    ok = lambda r: _clean(r) and r.get("style") and (cap is None or run_speed(r) <= cap)
    if any(c[0] == "clean_streak" for c in step["ranks"][medal]):
        return [runs[i:i + n] for i in range(len(runs) - n + 1) if all(ok(r) for r in runs[i:i + n])]
    good = [r for r in runs if ok(r)]
    return [good[i:i + n] for i in range(len(good) - n + 1)]


def check(name, runs):
    """One style check over a group of runs: (passed, text with the numbers)."""
    st = [r["style"] for r in runs]
    if name == "smooth":
        if any(x["low_rate"] for x in st):
            return False, "smooth sticks: not judged on 10 Hz replays"
        n, mins = sum(x["jerky"] for x in st), sum(x["minutes"] for x in st)
        need = "none" if not SMOOTH_MAX_PER_MIN else f"{SMOOTH_MAX_PER_MIN:g} per minute or fewer"
        return n / mins <= SMOOTH_MAX_PER_MIN, \
            f"smooth sticks: {n} jerky moment{'s' * (n != 1)} in {mins * 60:.0f} s (needs {need})"
    got, total, bar, label = {"coordinated": ("coordinated", "turns", COORD_MIN_SHARE, "coordinated turns"),
                              "height": ("held", "banked", HOLD_MIN_SHARE, "height held in turns")}[name]
    got, total = sum(x[got] for x in st), sum(x[total] for x in st)
    if total < MIN_TURNS:
        return False, f"{label}: {total} turns, not enough to judge (needs {MIN_TURNS})"
    return got / total >= bar, f"{label}: {got} of {total} turns (needs {bar:.0%})"


def _judge(checks, runs):
    res = [check(c, runs) for c in checks]
    return all(p for p, _ in res), sum(p for p, _ in res), [t for _, t in res]


def requirement(req, sessions):
    """Is one pilot-rank requirement met? sessions: that drill's [(start, runs)].
    Returns (met, when, notes): notes say what's missing."""
    short, medal, checks = req[0], req[1], (req[2] if len(req) > 2 else ())
    step = next(x for x in LADDER if x["short"] == short)
    medal_sessions = [(t, rs) for t, rs in sessions if not _better(medal, session_rank(step, rs))]
    if not medal_sessions:
        return False, None, [f"{short} {medal}"]
    if not checks:
        return True, medal_sessions[0][0], []
    best = None                              # closest attempt: (checks passed, texts)
    for t, rs in medal_sessions:
        for group in qualifying_sets(step, medal, rs):
            passed, n, texts = _judge(checks, group)
            if passed:
                return True, t, []
            if best is None or n > best[0]:
                best = (n, texts)
    names = [CHECK_NAMES[c] for c in checks]
    head = f"{short} {medal} with {', '.join(names[:-1])} and {names[-1]} on the same clean runs"
    return False, None, [head, "closest so far: " + "; ".join(best[1]) if best
                         else f"no clean {short} {medal} runs to judge yet"]


def pilot_rank(sessions):
    """Your pilot rank: {rank, earned, next, needs}. sessions: race name -> [(start, runs)]."""
    by_short = {s["short"]: sessions.get(s["race"], []) for s in LADDER}
    rank, earned = PILOT_RANKS[0][0], None
    for name, reqs in PILOT_RANKS[1:]:
        res = [requirement(r, by_short[r[0]]) for r in reqs]
        if not all(m for m, _, _ in res):
            return {"rank": rank, "earned": earned, "next": name,
                    "needs": [n for m, _, notes in res if not m for n in notes]}
        rank, earned = name, max([w for _, w, _ in res] + ([earned] if earned else []))
    return {"rank": rank, "earned": earned, "next": None, "needs": []}


def best_style(sessions):
    """Your best clean flight on each style measure: {measure: (value, text, [run starts])}."""
    out = {}
    every = [r for rs in sessions.values() for _, runs in rs for r in runs if _clean(r) and r.get("style")]
    foot = lambda x: x.get("footage") or {}
    for key, val, text in [
        ("smooth", lambda x: None if x["low_rate"] or not x["minutes"] else x["jerky"] / x["minutes"],
         lambda x: f"{x['jerky']} jerky moments"),
        ("coordinated", lambda x: x["coordinated"] / x["turns"] if x["turns"] else None,
         lambda x: f"{x['coordinated']} of {x['turns']} turns coordinated"),
        ("height", lambda x: x["held"] / x["banked"] if x["banked"] else None,
         lambda x: f"{x['held']} of {x['banked']} banked turns held"),
        ("shake", lambda x: foot(x).get("shake"), lambda x: f"{foot(x)['shake']:.1f} deg/s"),
        ("snaps", lambda x: None if foot(x).get("snaps") is None else foot(x)["snaps"] / x["minutes"],
         lambda x: f"{foot(x)['snaps']} snaps"),
        ("pumps", lambda x: foot(x)["pumps"] / foot(x)["straight_s"] * 60 if foot(x).get("straight_s") else None,
         lambda x: f"{foot(x)['pumps']} pumps in {foot(x)['straight_s']:.0f} s of straights"),
        ("wobble", lambda x: foot(x).get("wobble"), lambda x: f"{foot(x)['wobble']:.1f} cm"),
    ]:
        scored = [(val(r["style"]), r) for r in every if val(r["style"]) is not None]
        if not scored:
            continue
        pick = max if key in ("coordinated", "height") else min
        top = pick(v for v, _ in scored)
        tops = [r for v, r in scored if v == top]
        out[key] = (top, text(tops[0]["style"]), [f"{r['race']} {r['start'][:16]}" for r in tops])
    return out


# ---- standing -----------------------------------------------------------------------------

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


def pilot_by_week(sessions):
    """Pilot rank at the end of each ISO week you flew a ladder drill: {(year, week): rank}."""
    out = {}
    for wk in weeks(sessions):
        end = datetime.fromisocalendar(wk[0], wk[1], 7).replace(hour=23, minute=59, second=59)
        upto = {race: [(t, rs) for t, rs in ss if t <= end] for race, ss in sessions.items()}
        out[wk] = pilot_rank(upto)["rank"]
    return out


def main():
    sessions = sessions_by_race()
    if sys.argv[1:] == ["best"]:
        print("Your best clean flight on each style and footage measure (the pilot-rank bars come from these)")
        for key, (_, text, where) in best_style(sessions).items():
            print(f"  {CHECK_NAMES[key]:<27} {text}  ({', '.join(where)})")
        return
    if sys.argv[1:] == ["weeks"]:
        pilot = pilot_by_week(sessions)
        print(f"  {'week':<10}" + "".join(f"{s['short']:<16}" for s in LADDER) + "Pilot rank")
        for (y, w), ranks in weeks(sessions).items():
            print(f"  {y}-W{w:02}  " + "".join(f"{ranks.get(s['short']) or '-':<16}" for s in LADDER)
                  + pilot[(y, w)])
        return
    p = pilot_rank(sessions)
    print(f"Pilot rank: {p['rank'].upper()}" + (f"  (earned {p['earned']:%d %b})" if p["earned"] else ""))
    if p["next"]:
        print(f"  next, {p['next']}:")
        for n in p["needs"]:
            print(f"    {n}")
    else:
        print("  top rank.")
    print()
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
