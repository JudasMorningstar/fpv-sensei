#!/usr/bin/env python3
"""Import Liftoff's own saved replays into sessions/, in the same CSV format as fpv_logger.py.

Liftoff saves replays (pause/finish screen "save recording", plus "Current flight") as XML in
  ~/Library/Application Support/LuGus Studios/Liftoff/Recordings/<GameMode>/<name>.xml
The flight is a base64 block of 48-byte records, 12 little-endian floats at ~10 Hz:
  [0:3] position x,y,z (m, Y up)  [3:7] attitude quaternion x,y,z,w
  [7:11] throttle (0..1), yaw, pitch, roll (-1..1)  [11] timestamp (s)

Format reverse-engineered by liftoff-flight-analyzer (MIT, Harold Hormaechea):
https://github.com/HaroldHormaechea/liftoff-flight-analyzer - including that replay throttle
is 0..1 where the UDP stream is -1..1 (telemetry = 2 * replay - 1).

Liftoff overwrites replays that share a name, so each one is first copied to replays/
(named by its own creationTime), then the copy is converted to
  sessions/<date>/replay_<HHMMSS>_<map>.csv  (+ .json with map, drone and camera angle)
Velocity is differentiated from position; gyro columns are NaN (not recorded).
Already-imported replays are skipped, so it is safe to run any time.

Usage: python3 import_replays.py [--root RECORDINGS_DIR]
"""
import argparse
import base64
import csv
import json
import shutil
import struct
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path.home() / "Library/Application Support/LuGus Studios/Liftoff/Recordings"
ARCHIVE = Path("replays")
SESSIONS = Path("sessions")
RECORD = struct.Struct("<12f")
FIELDS = ["t", "pos_x", "pos_y", "pos_z", "att_x", "att_y", "att_z", "att_w",
          "vel_x", "vel_y", "vel_z", "gyro_pitch", "gyro_roll", "gyro_yaw",
          "thr", "yaw", "pitch", "roll"]   # same as fpv_logger.py


def safe(s):
    return "".join(c if c.isalnum() else "-" for c in (s or "unknown")).strip("-")


def stamp_of(root, src):
    """creationTime is YYYYMMDD.hhmmss; it identifies a replay even after Liftoff renames it."""
    c = root.findtext("creationTime") or ""
    if "." in c:
        d, t = c.split(".", 1)
        return d, t[:6].ljust(6, "0")
    from datetime import datetime
    dt = datetime.fromtimestamp(src.stat().st_mtime)
    return dt.strftime("%Y%m%d"), dt.strftime("%H%M%S")


def archive(src):
    root = ET.parse(src).getroot()
    d, t = stamp_of(root, src)
    dest = ARCHIVE / f"{d}-{t}_{safe(root.findtext('environment'))}_{safe(root.findtext('gamemode'))}.xml"
    if not dest.exists():
        ARCHIVE.mkdir(exist_ok=True)
        shutil.copy2(src, dest)
    return dest, root, d, t


def decode(root):
    raw = base64.b64decode(root.findtext("statesByte") or "")
    layout = root.findtext("stateLayout")
    if layout != "POSITION_STICKS" or len(raw) % RECORD.size:
        raise ValueError(f"unknown replay format (layout {layout}, {len(raw)} bytes)")
    rows = []
    for (px, py, pz, qx, qy, qz, qw, thr, yaw, pitch, roll, t) in RECORD.iter_unpack(raw):
        if rows and t <= rows[-1][0]:
            continue                       # duplicate / out-of-order timestamp
        rows.append([t, px, py, pz, qx, qy, qz, qw, 0.0, 0.0, 0.0, "nan", "nan", "nan",
                     2 * thr - 1, yaw, pitch, roll])
    n = len(rows)
    for i, r in enumerate(rows):          # central-difference velocity
        a, b = rows[max(i - 1, 0)], rows[min(i + 1, n - 1)]
        dt = b[0] - a[0]
        if dt > 0:
            r[8:11] = [(b[k] - a[k]) / dt for k in (1, 2, 3)]
    return rows


def metadata(root, src):
    dc = root.find("droneConfiguration")
    get = lambda path: dc.findtext(path) if dc is not None else None
    angle = get("Blueprint/camera/angle")
    return {
        "source": "liftoff_replay",
        "original_file": src.name,
        "name": root.findtext("name"),
        "environment": root.findtext("environment"),
        "gamemode": root.findtext("gamemode"),
        "crashed": root.findtext("isCrashed") == "true",
        "created": root.findtext("creationTime"),
        "total_time_s": float(root.findtext("totalTime") or 0),
        "game_version": root.findtext("gameVersion"),
        "drone": get("name"),
        "flight_controller": get("SelectedController"),
        "flight_mode": get("FlightControllers/Settings/flightMode/selected"),
        "camera_angle_deg": round(float(angle), 1) if angle else None,
    }


def import_one(src):
    """Return the CSV path if newly imported, None if it was already there."""
    arch, root, d, t = archive(src)
    day = f"{d[:4]}-{d[4:6]}-{d[6:]}"
    out = SESSIONS / day / f"replay_{t}_{safe(root.findtext('environment'))}.csv"
    if out.exists():
        return None
    rows = decode(root)
    if len(rows) < 2:
        return None
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(FIELDS)
        for r in rows:
            w.writerow([x if isinstance(x, str) else f"{x:.5f}" for x in r])
    meta = metadata(root, src)
    meta.update(archived_as=str(arch), samples=len(rows),
                duration_s=round(rows[-1][0] - rows[0][0], 2))
    out.with_suffix(".json").write_text(json.dumps(meta, indent=2) + "\n")
    return out


def import_all(root=ROOT, quiet=False):
    root = Path(root)
    new = []
    for src in sorted(root.rglob("*.xml")) if root.exists() else []:
        try:
            out = import_one(src)
        except (ET.ParseError, ValueError, OSError) as e:
            if not quiet:
                print(f"  ! {src.name}: {e}")
            continue
        if out:
            new.append(out)
            if not quiet:
                print(f"  imported {src.parent.name}/{src.name} -> {out}")
    return new


def main():
    ap = argparse.ArgumentParser(description="Import Liftoff saved replays into sessions/")
    ap.add_argument("--root", default=str(ROOT), help="Liftoff Recordings folder")
    args = ap.parse_args()
    if not Path(args.root).exists():
        raise SystemExit(f"No Recordings folder at {args.root}")
    new = import_all(args.root)
    print(f"{len(new)} new replay(s) imported." if new else "No new replays.")


if __name__ == "__main__":
    main()
