#!/usr/bin/env python3
"""Session report: one HTML page showing how a drill session went.

At the top: your pilot rank and what the next one needs. For each race flown in the session:
  - your rank on the ladder and what the next rank needs
  - the session in numbers, against your previous session
  - footage smoothness of the clean runs (camera shake and snaps, throttle pumps and height
    wobble on straights), against your best clean run
  - a top-down map of the course: every run's path, your best run coloured by height,
    and every floor touch and crash
  - a height profile along the course, inside the box band, with the session's typical run and
    your best run
  - the sections, worst first, against your best run
  - your sessions over time

Usage: python3 report.py [YYYY-MM-DD] [--open]
  Default: the latest session. With a date: the latest session that day.
  Writes sessions/<date>/report_<HHMM>.html. --open opens it in your browser.
"""
import html
import json
import statistics
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import ladder
import progress
import runs
import tracks

ROOT = Path(__file__).parent
STATUS = {"floor": ("#d03b3b", "✕", "Floor"), "wall/object": ("#ec835a", "▲", "Wall or pillar"),
          "ceiling": ("#fab219", "◆", "Ceiling")}
LOW, MID, HIGH = (0xe3, 0x49, 0x48), (0x89, 0x87, 0x81), (0x2a, 0x78, 0xd6)   # diverging: red / gray / blue
PILLAR_GRID = {"MinusTwo": (3.9, 7.8)}   # pillars at offset + n * step on both axes (see docs/drills.md)
MAX_BEST_POINTS = 600
FAINT_STRIDE = 15                        # every Nth sample for the faint per-run lines (~7 per second)
PROFILE_BIN = 0.05                       # course-position bin for the typical (median) run


def esc(s):
    return html.escape(str(s))


# ---- choosing the session -----------------------------------------------------------------

def pick_session(all_runs, date=None):
    """The latest session (optionally on a given date): runs with no gap over SESSION_GAP_S."""
    rs = [r for r in all_runs if date is None or r["start"].startswith(date)]
    if not rs:
        return []
    out = [rs[-1]]
    for r in reversed(rs[:-1]):
        gap = (datetime.fromisoformat(out[0]["start"]) - datetime.fromisoformat(r["start"])).total_seconds()
        if gap > progress.SESSION_GAP_S:
            break
        out.insert(0, r)
    return out


# ---- geometry helpers ---------------------------------------------------------------------

def height_colour(h, lo, hi):
    """Diverging colour: red below the band centre, gray at it, blue above."""
    mid = (lo + hi) / 2
    if h < mid:
        f, a, b = min((mid - h) / (mid - 0.0), 1.0), MID, LOW
    else:
        f, a, b = min((h - mid) / (hi + 0.4 - mid), 1.0), MID, HIGH
    return "#%02x%02x%02x" % tuple(round(a[i] + (b[i] - a[i]) * f) for i in range(3))


def course_points(s, rows, seg_time, step=3):
    """(course position, height, t) along the run. Position k.f = between checkpoint k and k+1."""
    hits = s["hits"]
    if not hits:
        return []
    t_stop = s["t0"] + s["end"]["t"] if (s["end"] and not s["finished"]) else hits[-1][1]
    pts, j = [], 0
    for r in rows[::step]:
        t = r["t"]
        if t < hits[0][1] or t > t_stop:
            continue
        while j + 1 < len(hits) and hits[j + 1][1] <= t:
            j += 1
        k, tk = hits[j][0], hits[j][1]
        if j + 1 < len(hits):
            k2, t2 = hits[j + 1][0], hits[j + 1][1]
            pos = k + (k2 - k) * (t - tk) / max(t2 - tk, 1e-6)
        else:
            pos = k + min((t - tk) / seg_time.get(k, 2.0), 0.95)
        pts.append((pos, r["pos_y"], t))
    return pts


# ---- SVG pieces ---------------------------------------------------------------------------

def run_window(r):
    """The part of a run worth drawing: from just before the start box to where it ended."""
    s, rows = r["s"], r["rows"]
    if not s["hits"]:
        return []
    t_stop = s["t0"] + s["end"]["t"] + 0.3 if (s["end"] and not s["finished"]) else s["hits"][-1][1] + 1.0
    return [q for q in rows if s["hits"][0][1] - 1.5 <= q["t"] <= t_stop]


def _pieces(pts, jump=3.0):
    """Split a path where it jumps (Liftoff respawning the drone), so no straight-line artefacts."""
    out, cur = [], []
    for p in pts:
        if cur and ((p["pos_x"] - cur[-1]["pos_x"]) ** 2 + (p["pos_z"] - cur[-1]["pos_z"]) ** 2) ** 0.5 > jump:
            out.append(cur)
            cur = []
        cur.append(p)
    return out + [cur] if cur else out


def svg_map(race, scored, best, band):
    """Top-down map, turned so the course runs left to right (start on the left). Up = the pilot's left."""
    boxes = [race["track"]["boxes"][c] for c in race["order"]]
    uniq = list({id(b): b for b in boxes}.values())
    xs = [b["pos"][0] for b in uniq]
    zs = [b["pos"][2] for b in uniq]
    pad = 6
    x0, x1, z0, z1 = min(xs) - pad, max(xs) + pad, min(zs) - pad - 4, max(zs) + pad + 10
    W = 940
    sc = W / (z1 - z0)
    H = (x1 - x0) * sc
    X = lambda x, z: (z - z0) * sc          # screen x from course z
    Y = lambda x, z: (x - x0) * sc          # screen y from course x
    out = [f'<svg viewBox="0 0 {W:.0f} {H:.0f}" class="map" role="img" aria-label="Top-down map of the course">']
    grid = PILLAR_GRID.get(race["env"])
    if grid:
        off, step = grid
        i0, i1 = int((x0 - off) // step), int((x1 - off) // step) + 1
        j0, j1 = int((z0 - off) // step), int((z1 - off) // step) + 1
        for i in range(i0, i1 + 1):
            for j in range(j0, j1 + 1):
                px, pz = off + i * step, off + j * step
                if x0 <= px <= x1 and z0 <= pz <= z1:
                    out.append(f'<rect class="pillar" x="{X(px, pz) - 4:.1f}" y="{Y(px, pz) - 4:.1f}" width="8" height="8" rx="1"/>')
    for r in scored:                                     # every run, faint
        for piece in _pieces(run_window(r)[::FAINT_STRIDE]):
            if len(piece) > 1:
                d = " ".join(f"{X(p['pos_x'], p['pos_z']):.0f},{Y(p['pos_x'], p['pos_z']):.0f}" for p in piece)
                out.append(f'<polyline class="run" points="{d}"/>')
    if best:                                             # best run, coloured by height
        pts = run_window(best)
        pts = pts[::max(1, len(pts) // MAX_BEST_POINTS)]
        for piece in _pieces(pts):
            for a, b in zip(piece, piece[1:]):
                out.append(f'<line x1="{X(a["pos_x"], a["pos_z"]):.1f}" y1="{Y(a["pos_x"], a["pos_z"]):.1f}" '
                           f'x2="{X(b["pos_x"], b["pos_z"]):.1f}" y2="{Y(b["pos_x"], b["pos_z"]):.1f}" '
                           f'stroke="{height_colour(a["pos_y"], *band)}" class="best"/>')
    names = progress._places(race)
    seen, labels = set(), []
    for k, b in enumerate(boxes):                        # checkpoint boxes, named once
        if id(b) in seen:
            continue
        seen.add(id(b))
        bx, _, bz = b["pos"]
        sx, _, sz = b["size"]
        if sz < sx:      # flown through along z: a line across x
            out.append(f'<line class="box" x1="{X(bx - sx / 2, bz):.1f}" y1="{Y(bx - sx / 2, bz):.1f}" x2="{X(bx + sx / 2, bz):.1f}" y2="{Y(bx + sx / 2, bz):.1f}"/>')
            lx, ly = X(bx + sx / 2, bz), Y(bx + sx / 2, bz) + 14
        else:
            out.append(f'<line class="box" x1="{X(bx, bz - sz / 2):.1f}" y1="{Y(bx, bz - sz / 2):.1f}" x2="{X(bx, bz + sz / 2):.1f}" y2="{Y(bx, bz + sz / 2):.1f}"/>')
            lx, ly = X(bx, bz), Y(bx, bz) - 8
        label = names[k] if names else f"#{k + 1}"
        labels.append(f'<text class="boxlabel" x="{lx:.1f}" y="{ly:.1f}" text-anchor="middle">{esc(label)}</text>')
    for r in scored:                                     # touches and crashes
        name = Path(r["rec"]["file"]).stem.split("_")[1]
        name = f"{name[:2]}:{name[2:4]}:{name[4:]}"
        for kind, t in r["s"]["touch_at"]:
            p = min(r["rows"], key=lambda q: abs(q["t"] - t))
            where = progress.place(race, progress._passed_before(r["s"], t))
            out.append(_marker(X(p["pos_x"], p["pos_z"]), Y(p["pos_x"], p["pos_z"]), kind, 5,
                               f"{STATUS[kind][2]} touch · run at {name} · {where}"))
        e = r["s"]["end"]
        if e and not r["s"]["finished"]:
            t = r["s"]["t0"] + e["t"]
            p = min(r["rows"], key=lambda q: abs(q["t"] - t))
            where = progress.place(race, r["s"]["reached"] - 1)
            out.append(_marker(X(p["pos_x"], p["pos_z"]), Y(p["pos_x"], p["pos_z"]), e["kind"], 7,
                               f"Run ended: {STATUS[e['kind']][2].lower()} · run at {name} · {where}"))
    out += labels                                        # on top, so markers never hide them
    out.append("</svg>")
    return "\n".join(out)


def _marker(x, y, kind, size, tip):
    colour = STATUS[kind][0]
    if kind == "floor":
        s = size * 0.7
        return (f'<g class="mk" data-tip="{esc(tip)}"><circle cx="{x:.1f}" cy="{y:.1f}" r="{size + 6}" class="hit"/>'
                f'<path d="M{x - s:.1f},{y - s:.1f}L{x + s:.1f},{y + s:.1f}M{x - s:.1f},{y + s:.1f}L{x + s:.1f},{y - s:.1f}" '
                f'stroke="{colour}" stroke-width="2.5" stroke-linecap="round"/></g>')
    if kind == "wall/object":
        return (f'<g class="mk" data-tip="{esc(tip)}"><circle cx="{x:.1f}" cy="{y:.1f}" r="{size + 6}" class="hit"/>'
                f'<path d="M{x:.1f},{y - size:.1f}L{x + size:.1f},{y + size * 0.8:.1f}L{x - size:.1f},{y + size * 0.8:.1f}Z" '
                f'fill="{colour}" class="ring"/></g>')
    return (f'<g class="mk" data-tip="{esc(tip)}"><circle cx="{x:.1f}" cy="{y:.1f}" r="{size + 6}" class="hit"/>'
            f'<path d="M{x:.1f},{y - size:.1f}L{x + size:.1f},{y:.1f}L{x:.1f},{y + size:.1f}L{x - size:.1f},{y:.1f}Z" '
            f'fill="{colour}" class="ring"/></g>')


def svg_profile(race, scored, best, band, roof):
    n = len(race["order"])
    W, H, ml, mr, mt, mb = 940, 300, 44, 70, 14, 70
    top = (roof or band[1] + 0.6)
    X = lambda p: ml + p / (n - 1) * (W - ml - mr)
    Y = lambda h: mt + (top - h) / top * (H - mt - mb)
    out = [f'<svg viewBox="0 0 {W} {H}" class="profile" role="img" aria-label="Height along the course">']
    out.append(f'<rect class="band" x="{ml}" y="{Y(band[1]):.1f}" width="{W - ml - mr}" height="{Y(band[0]) - Y(band[1]):.1f}"/>')
    for h in [0, 0.5, 1.0, 1.5, 2.0, 2.5]:
        if h <= top:
            out.append(f'<line class="grid" x1="{ml}" x2="{W - mr}" y1="{Y(h):.1f}" y2="{Y(h):.1f}"/>'
                       f'<text class="tick" x="{ml - 6}" y="{Y(h) + 4:.1f}" text-anchor="end">{h:g}</text>')
    out.append(f'<text class="tick" x="{ml - 6}" y="{mt - 2}" text-anchor="end">m</text>')
    names = progress._places(race)
    for k in range(n):
        out.append(f'<line class="cp" x1="{X(k):.1f}" x2="{X(k):.1f}" y1="{mt}" y2="{H - mb}"/>')
        label = names[k] if names else f"#{k + 1}"
        out.append(f'<text class="cplabel" transform="translate({X(k) + 4:.1f},{H - mb + 12}) rotate(35)">{esc(label)}</text>')
    out.append(f'<text class="bandlabel" x="{W - mr - 4}" y="{Y(band[1]) + 13:.1f}" text-anchor="end">box height {band[0]:g}–{band[1]:g} m</text>')
    for r in scored:
        if r["pts"]:
            d = " ".join(f"{X(p):.0f},{Y(h):.0f}" for p, h, _ in r["pts"][::FAINT_STRIDE // 3])
            out.append(f'<polyline class="run" points="{d}"/>')
    bins = {}
    for r in scored:
        for p, h, _ in r["pts"]:
            bins.setdefault(round(p / PROFILE_BIN), []).append(h)
    need = max(3, len(scored) // 5)
    med = [(b * PROFILE_BIN, statistics.median(v)) for b, v in sorted(bins.items()) if len(v) >= need]
    series = {}
    if med:
        out.append('<polyline class="s1" points="' + " ".join(f"{X(p):.1f},{Y(h):.1f}" for p, h in med) + '"/>')
        series["typical"] = med
        p, h = med[-1]
        out.append(f'<text class="dl s1t" x="{X(p) + 6:.1f}" y="{Y(h) + 4:.1f}">typical</text>')
    if best and best["pts"]:
        bp = [(p, h) for p, h, _ in best["pts"]]
        out.append('<polyline class="s2" points="' + " ".join(f"{X(p):.1f},{Y(h):.1f}" for p, h in bp[::2]) + '"/>')
        series["best"] = [(round(p, 3), round(h, 3)) for p, h in bp[::2]]
        out.append(f'<text class="dl s2t" x="{X(bp[0][0]) + 6:.1f}" y="{Y(bp[0][1]) - 8:.1f}">best run</text>')
    out.append(f'<line class="xhair" x1="0" x2="0" y1="{mt}" y2="{H - mb}" visibility="hidden"/>')
    out.append(f'<rect class="hover" x="{ml}" y="{mt}" width="{W - ml - mr}" height="{H - mt - mb}" '
               f'data-n="{n}" data-ml="{ml}" data-w="{W - ml - mr}"/>')
    out.append("</svg>")
    data = {"series": {k: [[round(p, 3), round(h, 3)] for p, h in v] for k, v in series.items()},
            "places": [progress.place(race, k) for k in range(n)]}
    return "\n".join(out), data


def svg_history(sessions):
    sessions = sessions[-10:]
    W, H, ml, mb, mt = 460, 170, 30, 34, 10
    top = max(max(progress.stats(rs)["finished"] for _, rs in sessions), 3)
    gw = (W - ml - 10) / len(sessions)
    bw = min(16, gw / 2 - 4)
    Y = lambda v: mt + (1 - v / top) * (H - mt - mb)
    out = [f'<svg viewBox="0 0 {W} {H}" class="hist" role="img" aria-label="Finished and clean runs per session">']
    for v in sorted({0, top // 2, top}):
        out.append(f'<line class="grid" x1="{ml}" x2="{W - 10}" y1="{Y(v):.1f}" y2="{Y(v):.1f}"/>'
                   f'<text class="tick" x="{ml - 6}" y="{Y(v) + 4:.1f}" text-anchor="end">{v}</text>')
    for i, (t, rs) in enumerate(sessions):
        st = progress.stats(rs)
        cx = ml + gw * i + gw / 2
        for j, (key, cls) in enumerate([("finished", "s1f"), ("clean", "s2f")]):
            v = st[key]
            x = cx - bw - 1 + j * (bw + 2)
            tip = f"{t:%d %b %H:%M} · {st['runs']} runs · {st['finished']} finished · {st['clean']} clean"
            if v:
                out.append(f'<path class="{cls} mk" data-tip="{esc(tip)}" d="{_bar(x, Y(v), bw, Y(0) - Y(v))}"/>')
            out.append(f'<rect class="hit mk" data-tip="{esc(tip)}" x="{x:.1f}" y="{mt}" width="{bw:.1f}" height="{Y(0) - mt:.1f}"/>')
        out.append(f'<text class="tick" x="{cx:.1f}" y="{H - mb + 14}" text-anchor="middle">{t:%d %b}</text>'
                   f'<text class="tick" x="{cx:.1f}" y="{H - mb + 26}" text-anchor="middle">{t:%H:%M}</text>')
    out.append(f'<line class="axis" x1="{ml}" x2="{W - 10}" y1="{Y(0):.1f}" y2="{Y(0):.1f}"/></svg>')
    return "\n".join(out)


def _bar(x, y, w, h, r=4):
    """Bar with rounded top, square base on the baseline."""
    r = min(r, w / 2, h)
    return (f"M{x:.1f},{y + h:.1f}V{y + r:.1f}Q{x:.1f},{y:.1f} {x + r:.1f},{y:.1f}"
            f"H{x + w - r:.1f}Q{x + w:.1f},{y:.1f} {x + w:.1f},{y + r:.1f}V{y + h:.1f}Z")


# ---- page ---------------------------------------------------------------------------------

FOOTAGE = [  # (key, label, unit, per): per = how a run's count is turned into a rate
    ("shake", "Camera shake", "deg/s", None),
    ("snaps", "Camera snaps", "/min", "minutes"),
    ("pumps", "Throttle pumps on straights", "/min", "straight_s"),
    ("wobble", "Height wobble on straights", "cm", None),
]


def _foot(rec, key, per):
    st = rec.get("style") or {}
    f = st.get("footage") or {}
    v = f.get(key)
    if v is None or per is None:
        return v
    span = st["minutes"] if per == "minutes" else f["straight_s"] / 60
    return v / span if span else None


def footage_row(recs, every):
    """Footage tiles: this session's typical clean run against your best clean run on each measure."""
    clean = [r for r in recs if r.get("style")]
    if not clean:
        return '<p class="muted">Footage: no clean runs this session, so nothing to judge.</p>'
    out = ""
    for key, label, unit, per in FOOTAGE:
        now = [v for r in clean if (v := _foot(r, key, per)) is not None]
        ever = [v for r in every if r.get("style") and (v := _foot(r, key, per)) is not None]
        if not now:
            continue
        val = f"{statistics.median(now):.1f} {unit}" if unit != "/min" else f"{statistics.median(now):.0f}{unit}"
        best = (f"{min(ever):.1f} {unit}" if unit != "/min" else f"{min(ever):.0f}{unit}") if ever else "–"
        out += (f'<div class="tile"><div class="tlabel">{esc(label)}</div><div class="tval">{val}</div>'
                f'<div class="delta">your best clean run: {best}</div></div>')
    return (f'<div class="tlabel" style="margin-top:10px">Footage, typical of {len(clean)} clean '
            f'run{"s" * (len(clean) != 1)} (lower is smoother)</div><div class="tiles">{out}</div>')


def race_section(race, recs, all_recs, races):
    hist = progress.sessions_for(race, races=races)
    every = [r for _, rs in hist for r in rs]
    ref_rec = runs.best_run(every)
    seg_time = {}
    for r in every:
        for s in r["sections"]:
            if not s["ended"]:
                seg_time.setdefault(s["k"], []).append(s["time"])
    seg_time = {k: statistics.median(v) for k, v in seg_time.items()}
    first = race["track"]["boxes"][race["order"][0]]
    band = (round(first["pos"][1] - first["size"][1] / 2, 2), round(first["pos"][1] + first["size"][1] / 2, 2))

    def load(rec):
        rows = tracks.read_flight(ROOT / rec["file"])
        s = tracks.score(ROOT / rec["file"], races, rows=rows, race=race)
        return {"rec": rec, "rows": rows, "s": s, "pts": course_points(s, rows, seg_time)}

    scored = [load(r) for r in recs]
    best = load(ref_rec) if ref_rec else None
    st = progress.stats(recs)
    prev = [rs for t, rs in hist if datetime.fromisoformat(recs[0]["start"]) > t
            and not any(r["file"] == recs[0]["file"] for r in rs)]
    pst = progress.stats(prev[-1]) if prev else None

    def tile(label, val, prev_val=None, fmt="{}"):
        delta = ""
        if prev_val is not None:
            delta = f'<div class="delta">previous session: {fmt.format(prev_val)}</div>'
        return f'<div class="tile"><div class="tlabel">{esc(label)}</div><div class="tval">{val}</div>{delta}</div>'

    best_t = f"{st['best']:.1f} s" if st["best"] else "–"
    tiles = (tile("Runs", st["runs"], pst and pst["runs"]) + tile("Finished", st["finished"], pst and pst["finished"])
             + tile("Clean", st["clean"], pst and pst["clean"])
             + tile("Best time", best_t, (f"{pst['best']:.1f} s" if pst and pst["best"] else "–") if pst else None))

    foot_html = footage_row(recs, every)

    step = next((x for x in ladder.LADDER if x["race"] == race["name"]), None)
    rank_html = ""
    if step:
        stand = next(x for x in ladder.standing({race["name"]: hist}) if x["step"] is step)
        rank = stand["rank"] or "No rank yet"
        nxt = "".join(f'<li>{esc(text)} <span class="muted">(best so far: {v} of {t})</span></li>'
                      for text, v, t in stand["progress"])
        rank_html = (f'<div class="rank"><div class="tlabel">Ladder</div><div class="tval rank-{esc(rank.lower().split()[0])}">'
                     f'{esc(rank)}</div>' + (f'<div class="next">Next, {esc(stand["next"])}:<ul>{nxt}</ul></div>' if nxt else
                                             '<div class="next">Top rank.</div>') + '</div>')

    table = runs.section_table(recs, ref_rec)
    rows_html = ""
    worst = max((x["trouble"] for x in table), default=1) or 1
    for i, x in enumerate(table):
        r = x["ref"] or {}
        fmt = lambda key, f: format(abs(r[key]) if key == "sink" else r[key], f) if key in r else "–"
        bar = f'<span class="tbar" style="width:{x["trouble"] / worst * 80:.0f}px"></span>'
        rows_html += (f'<tr class="{"top" if i == 0 else ""}"><td>{esc(x["place"])}</td>'
                      f'<td class="num">{bar}{x["trouble"]:.2f}</td>'
                      f'<td class="num">{x["min_h"]:.2f} <span class="muted">/ {fmt("min_h", ".2f")}</span></td>'
                      f'<td class="num">{abs(x["sink"]):.1f} <span class="muted">/ {fmt("sink", ".1f")}</span></td>'
                      f'<td class="num">{x["speed"]:.0f} <span class="muted">/ {fmt("speed", ".0f")}</span></td>'
                      f'<td class="num">{"–" if x["wobble"] is None else format(x["wobble"], ".0f")} '
                      f'<span class="muted">/ {"–" if r.get("wobble") is None else format(r["wobble"], ".0f")}</span></td>'
                      f'<td class="num">{x["entered"]}</td></tr>')
    headline = ""
    if table and table[0]["trouble"] > 0:
        t0 = table[0]
        r = t0["ref"]
        headline = f"Biggest problem: <b>{esc(t0['place'])}</b>, {t0['trouble']:.2f} touches or crashes per pass."
        if r:
            headline += (f" Your best run went through it at {r['speed']:.0f} km/h, sinking {abs(r['sink']):.1f} m/s at most."
                         f" This session: {t0['speed']:.0f} km/h, sinking {abs(t0['sink']):.1f} m/s.")

    map_svg = svg_map(race, scored, best, band)
    prof_svg, prof_data = svg_profile(race, scored, best, band, tracks.CEILING_M.get(race["env"]))
    hist_svg = svg_history(hist) if len(hist) > 1 else '<p class="muted">Only one session so far.</p>'
    ref_note = (f"Best run = your clean run with the most room above the floor ({esc(Path(ref_rec['file']).stem)}, "
                f"{ref_rec['time']:.1f} s)." if ref_rec else "No clean run yet, so no best run to compare with.")
    legend_status = "".join(f'<span class="lg"><span class="sym" style="color:{c}">{sym}</span>{esc(lbl)}</span>'
                            for c, sym, lbl in STATUS.values())
    return f"""
<section class="race">
  <h2>{esc(race['name'])}</h2>
  <div class="tiles">{tiles}{rank_html}</div>
  {foot_html}
  <p class="headline">{headline}</p>
  <figure>
    <figcaption>The course from above, start on the left. Up is your left as you fly out. Gray: every run this session. Coloured: {'your best run, by height' if best else 'no best run yet'}.</figcaption>
    {map_svg}
    <div class="legend">
      <span class="lg"><span class="grad"></span>best run height: low · on target · high</span>
      {legend_status}
      <span class="lg"><span class="pil"></span>pillar (estimated)</span>
    </div>
  </figure>
  <figure>
    <figcaption>Height along the course, from the start box to the finish. The shaded band is the checkpoint boxes' height.</figcaption>
    <div class="profwrap" data-profile='{esc(json.dumps(prof_data))}'>{prof_svg}</div>
    <div class="legend"><span class="lg"><span class="key s1k"></span>typical run this session</span><span class="lg"><span class="key s2k"></span>your best run</span><span class="lg"><span class="key runk"></span>each run</span></div>
  </figure>
  <div class="cols">
    <div class="right">
      <h3>Sections, worst first</h3>
      <table class="sections">
        <thead><tr><th>Section</th><th class="num">Problems per pass</th><th class="num">Lowest point, m<br><span class="muted">you / best</span></th>
        <th class="num">Fastest sink, m/s<br><span class="muted">you / best</span></th><th class="num">Speed, km/h<br><span class="muted">you / best</span></th><th class="num">Height wobble, cm<br><span class="muted">you / best</span></th><th class="num">Passes</th></tr></thead>
        <tbody>{rows_html}</tbody>
      </table>
      <p class="note">{ref_note} Problems = floor or ceiling touches plus crashes. "You" = this session's typical value.</p>
    </div>
    <div class="histcol">
      <h3>Sessions</h3>
      {hist_svg}
      <div class="legend"><span class="lg"><span class="key s1k"></span>finished</span><span class="lg"><span class="key s2k"></span>clean</span></div>
    </div>
  </div>
</section>"""


CSS = """
.viz-root{color-scheme:light;--surface:#fcfcfb;--page:#f9f9f7;--ink:#0b0b0b;--ink2:#52514e;--muted:#898781;--grid:#e1e0d9;
 --axis:#c3c2b7;--s1:#2a78d6;--s2:#eb6834;--band:#2a78d61a;--run:#898781;--pillar:#c3c2b7;--border:rgba(11,11,11,.10)}
@media (prefers-color-scheme:dark){:root:where(:not([data-theme="light"])) .viz-root{color-scheme:dark;--surface:#1a1a19;--page:#0d0d0d;
 --ink:#f0efec;--ink2:#c3c2b7;--muted:#898781;--grid:#2c2c2a;--axis:#383835;--s1:#3987e5;--s2:#d95926;--band:#3987e526;--run:#898781;--pillar:#52514e;--border:rgba(255,255,255,.10)}}
:root[data-theme="dark"] .viz-root{color-scheme:dark;--surface:#1a1a19;--page:#0d0d0d;--ink:#f0efec;--ink2:#c3c2b7;--grid:#2c2c2a;--axis:#383835;
 --s1:#3987e5;--s2:#d95926;--band:#3987e526;--pillar:#52514e;--border:rgba(255,255,255,.10)}
body{margin:0;background:var(--page)}
.viz-root{font-family:system-ui,-apple-system,"Segoe UI",sans-serif;color:var(--ink);background:var(--page);padding:24px;max-width:1000px;margin:auto}
h1{font-size:22px;margin:0 0 4px} h2{font-size:18px;margin:0 0 12px} h3{font-size:14px;margin:18px 0 8px;color:var(--ink2)}
.sub,.muted,.note,figcaption,.tlabel,.delta{color:var(--ink2)} .note{font-size:12px} figcaption{font-size:13px;margin-bottom:6px}
.race{background:var(--surface);border:1px solid var(--border);border-radius:10px;padding:20px;margin:20px 0}
.tiles{display:flex;gap:12px;flex-wrap:wrap} .tile,.rank{border:1px solid var(--border);border-radius:8px;padding:10px 14px;min-width:110px}
.tlabel{font-size:12px} .tval{font-size:26px;font-weight:600} .delta{font-size:11px}
.rank{min-width:260px} .rank ul{margin:4px 0 0 18px;padding:0;font-size:13px} .next{font-size:13px;color:var(--ink2)}
.headline{font-size:15px;margin:14px 0}
.cols{display:flex;gap:24px;align-items:flex-start;flex-wrap:wrap} .right{flex:1 1 520px} .histcol{flex:0 1 340px}
figure{margin:16px 0} .map{overflow:hidden}
svg{display:block;width:100%;height:auto} svg text{font-family:inherit}
.map .run,.profile .run{fill:none;stroke:var(--run);stroke-width:1;opacity:.22}
.map .best{stroke-width:2.5;stroke-linecap:round}
.map .box{stroke:var(--ink);stroke-width:3;stroke-linecap:round} .map .pillar{fill:var(--pillar)}
.boxlabel{font-size:11px;fill:var(--ink);paint-order:stroke;stroke:var(--surface);stroke-width:3px;stroke-linejoin:round} .ring{stroke:var(--surface);stroke-width:1.5}
.hit{fill:transparent} .mk{cursor:default}
.profile .band{fill:var(--band)} .grid{stroke:var(--grid);stroke-width:1} .axis{stroke:var(--axis)}
.cp{stroke:var(--grid);stroke-dasharray:2 3} .tick,.cplabel,.bandlabel{font-size:11px;fill:var(--muted)}
.s1{fill:none;stroke:var(--s1);stroke-width:2} .s2{fill:none;stroke:var(--s2);stroke-width:2}
.dl{font-size:11px;fill:var(--ink2)} .xhair{stroke:var(--muted);stroke-width:1}
.hover{fill:transparent} .s1f{fill:var(--s1)} .s2f{fill:var(--s2)}
.legend{display:flex;gap:14px;flex-wrap:wrap;font-size:12px;color:var(--ink2);margin-top:6px}
.lg{display:inline-flex;align-items:center;gap:5px} .sym{font-size:13px;font-weight:700}
.key{width:14px;height:3px;border-radius:2px;display:inline-block} .s1k{background:var(--s1)} .s2k{background:var(--s2)} .runk{background:var(--run);opacity:.5}
.grad{width:36px;height:6px;border-radius:3px;background:linear-gradient(90deg,#e34948,#898781,#2a78d6)}
.pil{width:8px;height:8px;border-radius:1px;background:var(--pillar)}
table.sections{border-collapse:collapse;width:100%;font-size:13px} .sections th{font-weight:600;text-align:left;color:var(--ink2);font-size:12px;border-bottom:1px solid var(--axis);padding:4px 6px}
.sections td{border-bottom:1px solid var(--grid);padding:5px 6px} .num{text-align:right;white-space:nowrap} .sections tr.top td{font-weight:600}
.tbar{display:inline-block;height:6px;border-radius:0 3px 3px 0;background:var(--muted);margin-right:6px;vertical-align:middle}
table.skills{border-collapse:collapse;width:100%;font-size:14px} .skills td{padding:6px 8px;border-bottom:1px solid var(--grid)}
.skills td:first-child{width:170px} .sbar{width:55%} .medal{font-weight:600;white-space:nowrap}
.track{position:relative;display:block;height:10px;border-radius:5px;background:var(--grid)}
.fill{position:absolute;left:0;top:0;bottom:0;border-radius:5px;background:var(--s1)}
.was{position:absolute;top:-3px;width:2px;height:16px;margin-left:-1px;background:var(--ink)}
.wask{display:inline-block;width:2px;height:12px;background:var(--ink)}
#tip{position:fixed;pointer-events:none;background:var(--surface);color:var(--ink);border:1px solid var(--border);border-radius:6px;
 padding:6px 8px;font-size:12px;box-shadow:0 2px 8px rgba(0,0,0,.15);display:none;z-index:9;max-width:320px}
"""

JS = """
const tip=document.getElementById('tip');
function show(e,t){tip.innerHTML=t;tip.style.display='block';tip.style.left=(e.clientX+12)+'px';tip.style.top=(e.clientY+12)+'px'}
function hide(){tip.style.display='none'}
document.querySelectorAll('[data-tip]').forEach(el=>{el.addEventListener('mousemove',e=>show(e,el.dataset.tip));el.addEventListener('mouseleave',hide)});
document.querySelectorAll('.profwrap').forEach(w=>{
  const d=JSON.parse(w.dataset.profile),svg=w.querySelector('svg'),hv=svg.querySelector('.hover'),xh=svg.querySelector('.xhair');
  const n=+hv.dataset.n,ml=+hv.dataset.ml,pw=+hv.dataset.w;
  const near=(s,p)=>{let b=null,bd=1e9;for(const [q,h] of s){const dd=Math.abs(q-p);if(dd<bd){bd=dd;b=h}}return bd<0.15?b:null};
  hv.addEventListener('mousemove',e=>{
    const pt=svg.createSVGPoint();pt.x=e.clientX;pt.y=e.clientY;const l=pt.matrixTransform(svg.getScreenCTM().inverse());
    const p=(l.x-ml)/pw*(n-1);if(p<0||p>n-1)return;xh.setAttribute('x1',l.x);xh.setAttribute('x2',l.x);xh.setAttribute('visibility','visible');
    const k=Math.min(Math.floor(p),n-2),rows=[`<b>${d.places[k]}</b>`];
    for(const [name,s] of Object.entries(d.series)){const h=near(s,p);if(h!==null)rows.push(`${name==='best'?'best run':'typical'}: ${h.toFixed(2)} m`)}
    show(e,rows.join('<br>'))});
  hv.addEventListener('mouseleave',()=>{hide();xh.setAttribute('visibility','hidden')});
});
"""


def skill_section(recs, races):
    """The skill profile from this session's Check runs, with the previous Check session as a tick."""
    import curriculum
    race = curriculum.check_race(races)
    mine = [r for r in recs if race and r["race_id"] == race["id"]]
    if not mine:
        return ""
    now = curriculum.profile(mine)
    t0 = datetime.fromisoformat(mine[0]["start"])
    past = [rs for t, rs in progress.sessions_for(race, before=t0, races=races)]
    before = curriculum.profile(past[-1]) if past else None
    rows = []
    for k, (name, what) in curriculum.SKILLS.items():
        v = now[k]
        if not v["tried"]:
            rows.append(f'<tr><td>{esc(name)}</td><td colspan="3" class="muted">not flown yet</td></tr>')
            continue
        share = v["held"] / v["tried"]
        m = v["medal"] or ("&ndash;" if v["tried"] >= curriculum.MIN_ATTEMPTS else "not enough to judge")
        tick = ""
        if before and before[k]["tried"]:
            b = before[k]["held"] / before[k]["tried"]
            tick = (f'<span class="was" style="left:{b * 100:.0f}%" '
                    f'data-tip="previous Check: {before[k]["held"]} of {before[k]["tried"]}"></span>')
        rows.append(f'<tr data-tip="{esc(what)}"><td>{esc(name)}</td>'
                    f'<td class="sbar"><span class="track"><span class="fill" style="width:{share * 100:.0f}%"></span>{tick}</span></td>'
                    f'<td class="num">{v["held"]} of {v["tried"]}</td><td class="medal">{m}</td></tr>')
    w = curriculum.weakest(now)
    head = (f'Weakest: <b>{esc(curriculum.SKILLS[w][0].lower())}</b> ({esc(curriculum.SKILLS[w][1])}).' if w
            else "Fly a few more Check runs to judge your skills.")
    legend = ('<div class="legend"><span class="lg"><span class="key s1k"></span>share held this session</span>'
              + ('<span class="lg"><span class="wask"></span>previous Check</span>' if before else "") + '</div>')
    return f"""
<section class="race">
  <h2>Skill profile · Minus Two Check</h2>
  <div class="headline">{head}</div>
  <table class="skills">{"".join(rows)}</table>
  {legend}
  <div class="note">Each stretch of the Check tests one skill. Held = through to the next box with no floor or
  ceiling touch (turns: lowest point {curriculum.TURN_MIN_H_M} m or higher; the crawl: {curriculum.SLOW_MAX_KMH:.0f} km/h
  or slower). Medals: Bronze {curriculum.MEDALS[2][1]:.0%}, Silver {curriculum.MEDALS[1][1]:.0%}, Gold {curriculum.MEDALS[0][1]:.0%}
  held, from {curriculum.MIN_ATTEMPTS} attempts.</div>
</section>"""


def build(date=None):
    races = tracks.load_races()
    all_recs = runs.load(races)
    session = pick_session(all_recs, date)
    if not session:
        return None
    by_race = {}
    for r in session:
        by_race.setdefault(r["race_id"], []).append(r)
    race_by_id = {r["id"]: r for r in races}
    start = datetime.fromisoformat(session[0]["start"])
    pilot = ladder.pilot_rank(ladder.sessions_by_race(races))
    needs = "".join(f"<li>{esc(n)}</li>" for n in pilot["needs"])
    pilot_html = (f'<div class="tiles"><div class="rank"><div class="tlabel">Pilot rank</div>'
                  f'<div class="tval">{esc(pilot["rank"])}</div>'
                  + (f'<div class="next">Next, {esc(pilot["next"])}:<ul>{needs}</ul></div>' if pilot["next"]
                     else '<div class="next">Top rank.</div>') + '</div></div>')
    body = skill_section(session, races) + "".join(race_section(race_by_id[rid], recs, all_recs, races)
                   for rid, recs in by_race.items() if rid in race_by_id)
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>fpv-sensei · session {start:%d %b %Y %H:%M}</title><style>{CSS}</style></head>
<body><div class="viz-root">
<h1>Session {start:%A %d %b %Y, %H:%M}</h1>
<div class="sub">{len(session)} drill runs · fpv-sensei</div>
{pilot_html}
{body}
<div id="tip"></div></div><script>{JS}</script></body></html>"""
    out = ROOT / "sessions" / f"{start:%Y-%m-%d}" / f"report_{start:%H%M}.html"
    out.write_text(page)
    return out


def main():
    args = [a for a in sys.argv[1:] if a != "--open"]
    out = build(args[0] if args else None)
    if not out:
        sys.exit("No drill runs found.")
    print(f"Report: {out}")
    if "--open" in sys.argv:
        subprocess.run(["open", str(out)])


if __name__ == "__main__":
    main()
