"""Load a flight CSV and add derived channels (tilt, bank, heading, horizontal speed)."""
import csv
import math

MIN_FLIGHT_S = 3.0
MIN_TRAVEL_M = 5.0


def tilt_deg(qx, qz):
    """Angle between the drone's up axis and world up (0 = level). Unity Y-up."""
    return math.degrees(math.acos(max(-1.0, min(1.0, 1 - 2 * (qx * qx + qz * qz)))))


def bank_deg(qx, qy, qz, qw):
    """Roll away from level: how far the drone's right axis (local +X) points up or down.
    0 = wings level, 90 = on its side. Ignores pitch, so a nose-down dive reads ~0."""
    right_y = 2 * (qx * qy + qw * qz)
    return math.degrees(math.asin(max(-1.0, min(1.0, abs(right_y)))))


def load_flight(path):
    """Return dict of column lists plus tilt, bank, speed (m/s horizontal) and heading (deg, unwrapped).
    Returns None for junk flights (too short or barely moved)."""
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    if len(rows) < 2 or "vel_x" not in rows[0]:
        return None
    d = {k: [float(r[k]) for r in rows] for k in rows[0]}
    if d["t"][-1] - d["t"][0] < MIN_FLIGHT_S:
        return None
    if math.hypot(max(d["pos_x"]) - min(d["pos_x"]), max(d["pos_z"]) - min(d["pos_z"])) < MIN_TRAVEL_M:
        return None
    d["tilt"] = [tilt_deg(x, z) for x, z in zip(d["att_x"], d["att_z"])]
    d["bank"] = [bank_deg(x, y, z, w) for x, y, z, w in zip(d["att_x"], d["att_y"], d["att_z"], d["att_w"])]
    d["speed"] = [math.hypot(x, z) for x, z in zip(d["vel_x"], d["vel_z"])]
    heading, prev, offset = [], None, 0.0
    for vx, vz in zip(d["vel_x"], d["vel_z"]):
        h = math.degrees(math.atan2(vx, vz))
        if prev is not None:
            delta = h - prev
            offset += -360.0 if delta > 180 else 360.0 if delta < -180 else 0.0
        prev = h
        heading.append(h + offset)
    d["heading"] = heading
    return d
