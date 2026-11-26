#!/usr/bin/env python3
"""The Minus Two curriculum: skills, scored separately, measured by the Minus Two Check.

The Check (make_tracks.MINUS_TWO_CHECK) is one short course that touches every skill: low
straights, a left loop with a high straight, a right loop with a slow crawl. Each stretch between
two boxes tests one skill, so a session of Check runs gives a skill profile: how often each
skill held up ("7 of 9 left turns") and a medal per skill. Fly it about 5 times, once a week, as
your benchmark.

A stretch counts as held when you got through it to the next box without touching the floor or
ceiling, plus a skill-specific bar (turns: lowest point at least TURN_MIN_H_M; the crawl: at or
under SLOW_MAX_KMH). A missed box or a crash in the stretch counts as not held. Stretches a run
never reached don't count either way.

Usage:
  python3 curriculum.py           skill profile of your latest Check session, vs the one before
  python3 curriculum.py history   every Check session, one line per session
"""
import sys

CHECK_RACE = "Sensei - Minus Two Check"

SKILLS = {   # key: (name, what it means)
    "low":    ("Height hold, low", "straights in the 0.3-1.0 m boxes, no floor touch"),
    "high":   ("Height hold, high", "straights in the 1.4-2.1 m boxes, no ceiling touch"),
    "left":   ("Left turns", "the four left turns around the x = 11.7 pillars, height held"),
    "right":  ("Right turns", "the three right turns around the x = 19.5 pillars, height held"),
    "slow":   ("Slow precision", "the crawl through the two narrow boxes, slowly"),
    "flow":   ("Flow", "whole laps: clean finishes"),
    "smooth": ("Smoothness", "clean laps with no jerky stick moments"),
}

# Which skill each stretch of the Check tests: stretch k runs from passage k to passage k + 1
# (make_tracks.MINUS_TWO_CHECK["order"]). Take-off to the first low box (k0) and the way out
# through the start (k12) aren't judged.
CHECK_STRETCHES = {1: "low", 2: "left", 3: "left", 4: "high", 5: "left", 6: "left", 7: "low",
                   8: "right", 9: "right", 10: "slow", 11: "right"}

TURN_MIN_H_M = 0.3       # a turn holds height if its lowest point stays at least this high
SLOW_MAX_KMH = 12.0      # the crawl: typical speed between the two narrow boxes at or under this
MIN_ATTEMPTS = 4         # fewer attempts than this: "not enough to judge" (no medal)
MEDALS = [("Gold", 0.9), ("Silver", 0.75), ("Bronze", 0.5)]   # share held to earn each medal


def _stretch_ok(skill, sec):
    if sec["ended"] or sec["floor"] or sec["ceiling"]:
        return False
    if skill in ("left", "right"):
        return sec["min_h"] >= TURN_MIN_H_M
    if skill == "slow":
        return sec["speed"] <= SLOW_MAX_KMH
    return True


def _hit(run, k):
    """Did this run pass checkpoint k (0-based)?"""
    return k < run["reached"] and (k + 1) not in run["missed"]


def stretch_results(run):
    """[(skill, held?, stretch k)] for every judged stretch this run flew into."""
    secs = {s["k"]: s for s in run["sections"]}
    out = []
    for k, skill in CHECK_STRETCHES.items():
        if k in secs:
            out.append((skill, _stretch_ok(skill, secs[k]), k))
        elif _hit(run, k) and (k + 2) in run["missed"]:      # got to k but missed the next box
            out.append((skill, False, k))
    return out


def _smooth(run):
    st = run.get("style")
    if not st or st.get("low_rate") or not st.get("minutes"):
        return None
    import ladder
    return st["jerky"] / st["minutes"] <= ladder.SMOOTH_MAX_PER_MIN


def medal(held, tried):
    if tried < MIN_ATTEMPTS:
        return None
    return next((m for m, share in MEDALS if held / tried >= share), None)


def profile(runs):
    """One session's Check runs -> {skill: {"held", "tried", "medal"}}."""
    tally = {k: [0, 0] for k in SKILLS}
    for r in runs:
        for skill, ok, _ in stretch_results(r):
            tally[skill][0] += ok
            tally[skill][1] += 1
        tally["flow"][0] += bool(r["finished"] and not any(r["touches"].values()))
        tally["flow"][1] += 1
        sm = _smooth(r)
        if sm is not None:
            tally["smooth"][0] += sm
            tally["smooth"][1] += 1
    return {k: {"held": h, "tried": n, "medal": medal(h, n)} for k, (h, n) in tally.items()}


def weakest(prof):
    """The skill to practise next: lowest share held among skills with enough attempts."""
    judged = [(v["held"] / v["tried"], k) for k, v in prof.items() if v["tried"] >= MIN_ATTEMPTS]
    return min(judged)[1] if judged else None


def check_race(races):
    return next((r for r in races if r["name"] == CHECK_RACE), None)


def sessions(races=None):
    """Your Check sessions, oldest first: [(start time, [run records])]."""
    import progress
    import tracks
    races = races or tracks.load_races()
    race = check_race(races)
    return progress.sessions_for(race, races=races) if race else []


def profile_lines(prof, before=None):
    """Text lines: one per skill, with a bar, held/tried, medal, and the change since `before`."""
    lines = []
    for k, (name, _) in SKILLS.items():
        v = prof[k]
        if not v["tried"]:
            lines.append(f"  {name:<18} {'':10}  not flown yet")
            continue
        share = v["held"] / v["tried"]
        bar = "█" * round(share * 10) + "░" * (10 - round(share * 10))
        m = v["medal"] or ("-" if v["tried"] >= MIN_ATTEMPTS else "not enough to judge")
        was = ""
        if before and before[k]["tried"]:
            d = share - before[k]["held"] / before[k]["tried"]
            was = f"   ({'+' if d >= 0 else ''}{d * 100:.0f} pts)"
        lines.append(f"  {name:<18} {bar}  {v['held']:>2} of {v['tried']:<3} {m}{was}")
    w = weakest(prof)
    if w:
        lines.append(f"  Weakest: {SKILLS[w][0].lower()} ({SKILLS[w][1]}).")
    return lines


def main():
    hist = sessions()
    if not hist:
        print(f"No Check runs yet. Install the drills (python3 make_tracks.py --install), then fly "
              f"'{CHECK_RACE}' in Liftoff's race mode about 5 times.")
        return
    if sys.argv[1:] == ["history"]:
        print("  session        runs  " + "".join(f"{SKILLS[k][0][:12]:<14}" for k in SKILLS))
        for t, rs in hist:
            p = profile(rs)
            cells = [p[k]["medal"] or (f"{p[k]['held']}/{p[k]['tried']}" if p[k]["tried"] else "-") for k in SKILLS]
            print(f"  {t:%d %b %H:%M}  {len(rs):5}  " + "".join(f"{c:<14}" for c in cells))
        return
    (t, rs), prev = hist[-1], (profile(hist[-2][1]) if len(hist) > 1 else None)
    print(f"Minus Two Check, {t:%d %b %H:%M} ({len(rs)} runs)" + (f", vs {hist[-2][0]:%d %b}" if prev else ""))
    print("\n".join(profile_lines(profile(rs), prev)))


if __name__ == "__main__":
    main()
