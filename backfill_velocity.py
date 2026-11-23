#!/usr/bin/env python3
"""Add vel_x/vel_y/vel_z (m/s) to old 15-column session CSVs, estimated from position.

Central difference of position over t; columns go after att_w to match fpv_logger.py.
Files that already have vel_x are skipped, so it is safe to re-run.

Usage: python3 backfill_velocity.py [sessions_dir]
"""
import csv
import sys
from pathlib import Path


def backfill(path: Path) -> bool:
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows or "vel_x" in rows[0]:
        return False
    names = list(rows[0].keys())
    t = [float(r["t"]) for r in rows]
    pos = [[float(r[k]) for r in rows] for k in ("pos_x", "pos_y", "pos_z")]
    n = len(rows)
    for i, r in enumerate(rows):
        a, b = max(i - 1, 0), min(i + 1, n - 1)
        dt = t[b] - t[a]
        for axis, k in enumerate(("vel_x", "vel_y", "vel_z")):
            r[k] = f"{(pos[axis][b] - pos[axis][a]) / dt:.5f}" if dt > 0 else "0.00000"
    cut = names.index("att_w") + 1
    out = names[:cut] + ["vel_x", "vel_y", "vel_z"] + names[cut:]
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=out)
        w.writeheader()
        w.writerows(rows)
    return True


def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "sessions")
    for p in sorted(root.glob("*/*.csv")):
        print(("backfilled " if backfill(p) else "skipped    ") + str(p))


if __name__ == "__main__":
    main()
