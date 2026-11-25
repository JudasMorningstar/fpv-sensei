#!/usr/bin/env python3
"""Footage smoothness: what the camera sees, not just what the sticks do.

Four measures, each between two times (a drill run: start gate to finish):
  shake        jitter in the camera's rotation: gyro minus its own 0.3 s rolling average, as an
               RMS in deg/s. Sawing the sticks and prop wash show up here.
  snaps        moments the rotation speeds up hard (angular acceleration over SNAP_LIMIT_DPS2),
               like a snapped turn entry. Counted at most once per SNAP_GAP_S.
  pumps        throttle direction changes with a swing of at least THR_PUMP_MIN on straight passes,
               per minute of straight flying. Each one is a bob in height or a surge in speed on
               the footage. (In turns, adding throttle on entry and easing off on exit is expected,
               so turns aren't counted.)
  wobble       height wandering on straight passes: how far height strays from a straight line
               (so a steady climb or descent doesn't count), as an RMS in cm.

The gyro is the drone's body rates in deg/s: gyro_pitch about its side axis, gyro_roll about its
nose, gyro_yaw about its up axis (checked against the attitude quaternion). Replays have no gyro,
so shake and snaps aren't judged on them.

Usage: python3 detect_footage.py [csv ...]     (default: every flight CSV in sessions/)
"""
import math
import sys
from pathlib import Path

from analysis.load import load_flight

SHAKE_WINDOW_S = 0.3        # rotation slower than this is flying; faster wiggles are shake
SNAP_WINDOW_S = 0.1         # angular acceleration measured over this span
SNAP_LIMIT_DPS2 = 1000.0    # deg/s per second; your two smoothest Slalom runs (24 Nov 16:41, 21:26)
                            # stay under it, your rough ones go over it 5-19 times a minute
SNAP_GAP_S = 0.5            # one snap per this long at most
THR_PUMP_MIN = 0.15         # throttle swing (stick units, -1..1) that counts as a pump; smaller swings
                            # are normal height-keeping (0.10 counted ~100/min on every run)
STRAIGHT_MAX_BANK_DEG = 15.0  # a straight pass: bank under this (same as the coach's speed check)
STRAIGHT_MIN_SPEED = 3.0    # m/s horizontal; slower is hovering or landing
STRAIGHT_MIN_S = 1.0        # straight passes shorter than this aren't judged
GYRO = ("gyro_pitch", "gyro_roll", "gyro_yaw")


def window(d, t_a=None, t_b=None):
    """The part of a loaded flight between t_a and t_b (whole flight if None)."""
    t_a = d["t"][0] if t_a is None else t_a
    t_b = d["t"][-1] if t_b is None else t_b
    idx = [i for i, t in enumerate(d["t"]) if t_a <= t <= t_b]
    return {k: [v[i] for i in idx] for k, v in d.items() if isinstance(v, list) and len(v) == len(d["t"])}


def _has_gyro(w):
    return len(w["t"]) > 10 and any(any(abs(x) > 1e-6 for x in w[k]) for k in GYRO)


def _rolling_mean(t, xs, span):
    """Centred rolling mean over `span` seconds (two-pointer, O(n))."""
    out, lo, hi, total = [], 0, 0, 0.0
    for i in range(len(t)):
        while hi < len(t) and t[hi] <= t[i] + span / 2:
            total += xs[hi]
            hi += 1
        while t[lo] < t[i] - span / 2:
            total -= xs[lo]
            lo += 1
        out.append(total / (hi - lo))
    return out


def shake(w):
    """RMS of the gyro's fast wiggles, deg/s (None without gyro)."""
    if not _has_gyro(w):
        return None
    t = w["t"]
    sq = [0.0] * len(t)
    for k in GYRO:
        smooth = _rolling_mean(t, w[k], SHAKE_WINDOW_S)
        for i, (g, m) in enumerate(zip(w[k], smooth)):
            sq[i] += (g - m) ** 2
    return math.sqrt(sum(sq) / len(sq))


def snaps(w):
    """Times of hard rotation changes (None without gyro)."""
    if not _has_gyro(w):
        return None
    t, out, j = w["t"], [], 0
    for i in range(len(t)):
        while t[j] < t[i] - SNAP_WINDOW_S:
            j += 1
        dt = t[i] - t[j]
        if dt < SNAP_WINDOW_S * 0.8:
            continue
        acc = math.sqrt(sum((w[k][i] - w[k][j]) ** 2 for k in GYRO)) / dt
        if acc > SNAP_LIMIT_DPS2 and (not out or t[i] - out[-1] >= SNAP_GAP_S):
            out.append(t[i])
    return out


def pumps(w):
    """Times the throttle turned round after a swing of at least THR_PUMP_MIN."""
    out, hi, lo, going = [], None, None, 0
    for t, x in zip(w["t"], w["thr"]):
        if hi is None:
            hi = lo = x
            continue
        if going >= 0 and x > hi:
            hi = x
        if going <= 0 and x < lo:
            lo = x
        if going >= 0 and hi - x >= THR_PUMP_MIN:      # was rising, now fell by a full swing
            if going > 0:
                out.append(t)
            going, lo = -1, x
        elif going <= 0 and x - lo >= THR_PUMP_MIN:    # was falling, now rose by a full swing
            if going < 0:
                out.append(t)
            going, hi = 1, x
    return out


def straights(w):
    """Straight passes: [(start index, end index)]."""
    out, start = [], None
    n = len(w["t"])
    for i in range(n + 1):
        ok = i < n and w["bank"][i] < STRAIGHT_MAX_BANK_DEG and w["speed"][i] >= STRAIGHT_MIN_SPEED
        if ok and start is None:
            start = i
        elif not ok and start is not None:
            if w["t"][i - 1] - w["t"][start] >= STRAIGHT_MIN_S:
                out.append((start, i - 1))
            start = None
    return out


def _part(w, a, b):
    return {k: v[a:b + 1] for k, v in w.items()}


def straight_pumps(w):
    """Throttle pumps on straight passes: (times, seconds of straight flying)."""
    st = straights(w)
    return ([t for a, b in st for t in pumps(_part(w, a, b))],
            sum(w["t"][b] - w["t"][a] for a, b in st))


def wobble(w):
    """Height wandering on straight passes, RMS cm around each pass's own straight-line trend.
    Returns (rms cm or None, seconds of straight flying)."""
    sq, n, secs = 0.0, 0, 0.0
    for a, b in straights(w):
        t, y = w["t"][a:b + 1], w["pos_y"][a:b + 1]
        mt, my = sum(t) / len(t), sum(y) / len(y)
        var = sum((x - mt) ** 2 for x in t)
        slope = sum((x - mt) * (v - my) for x, v in zip(t, y)) / var if var else 0.0
        sq += sum((v - (my + slope * (x - mt))) ** 2 for x, v in zip(t, y))
        n += len(t)
        secs += t[-1] - t[0]
    return (math.sqrt(sq / n) * 100 if n else None), secs


def measure(d, t_a=None, t_b=None):
    """All four measures between t_a and t_b of a loaded flight."""
    w = window(d, t_a, t_b)
    if len(w["t"]) < 2:
        return None
    minutes = (w["t"][-1] - w["t"][0]) / 60
    sn, wob, (pu, straight_s) = snaps(w), wobble(w), straight_pumps(w)
    sh = shake(w)
    return {"minutes": round(minutes, 3), "straight_s": round(straight_s, 1),
            "shake": None if sh is None else round(sh, 1),
            "snaps": None if sn is None else len(sn), "snap_at": sn,
            "pumps": len(pu), "pump_at": pu,
            "wobble": None if wob[0] is None else round(wob[0], 1)}


def report(path):
    d = load_flight(path)
    if d is None:
        print(f"{path}: skipped (junk, too short, or no velocity)")
        return None
    m = measure(d)
    rate = lambda n, mins: f"{n / mins:.0f}/min" if mins else "-"
    print(f"{path}: {m['minutes'] * 60:.0f} s  "
          + (f"shake {m['shake']:.1f} deg/s, {m['snaps']} snaps ({rate(m['snaps'], m['minutes'])}), "
             if m["shake"] is not None else "no gyro (replay), ")
          + (f"on {m['straight_s']:.0f} s of straights: {m['pumps']} throttle pumps "
             f"({rate(m['pumps'], m['straight_s'] / 60)}), height wobble {m['wobble']:.1f} cm"
             if m["wobble"] is not None else "no straight passes"))
    return m


def main():
    paths = sys.argv[1:] or sorted(str(p) for p in Path("sessions").glob("*/*.csv")
                                   if not p.stem.endswith("_cues"))
    for p in paths:
        report(p)


if __name__ == "__main__":
    main()
