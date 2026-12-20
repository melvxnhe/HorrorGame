"""transit_common.py - shared data of the transit owner (Design/Transit/BUILD_PROMPT.md 8): bus-stop pole positions, the taxi pick-up
points and the off-map fade point, all in the world grid of WORLD.md (x east, z north, metres; facing = compass bearing of the kit front).

Pole spots were picked by a clearance scan of iwatsuki_layout.json (2026-12-20): kerb line of the road, more than 1.6 m from every prop,
pole, lamp and plant, more than 18 m from a junction, more than 1.5 m from a driveway or parking pad (DECISIONS TX-3). With left-hand
traffic the westbound bus (towards 府内一丁目, dir 0) stops on the south / south-east kerb, the eastbound bus (dir 1) on the north /
north-west kerb. Kit front (timetable side) faces the pavement, away from the road; the stop plate faces along the road.
"""
import json
import math
import os

REPO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
LAYOUT = os.path.join(REPO, "Assets", "Iwatsuki", "Layout", "iwatsuki_layout.json")
TIMETABLE = os.path.join(REPO, "Assets", "Iwatsuki", "Layout", "iwatsuki_buses.json")
OUT_JSON = os.path.join(REPO, "Assets", "Iwatsuki", "Layout", "iwatsuki_transit.json")
TEX_DIR = os.path.join(REPO, "Assets", "Iwatsuki", "Art", "Textures")
ART_DIR = os.path.join(REPO, "Assets", "Iwatsuki", "Art", "Transit")
REGISTRY = os.path.join(REPO, "Tools", "world", "materials", "transit.json")

ROADS = {"r122": ((0.45, 2.37), (229.0, -43.0)), "pref2": ((229.0, -43.0), (393.0, 72.0))}

# stop id, dir, road, distance along the segment (m), side (+1 left of the segment direction, -1 right), kerb offset (m), bench
POLES = [
    ("honcho3", 0, "r122", 149.95, -1, 5.3, True),     # south kerb, 1.5 m concrete pavement (bench fits)
    ("honcho3", 1, "r122", 145.0, +1, 5.3, False),    # north kerb, 1 m green strip
    ("museum", 0, "pref2", 84.0, -1, 4.4, False),     # south-east kerb, museum side, 4 m red-grey pavement
    ("museum", 1, "pref2", 86.0, +1, 4.4, False),     # north-west kerb
]

COLOUR_RING = (0, 116, 108)      # invented community-bus teal (answer 8: invented colours)
COLOUR_ACCENT = (232, 150, 30)


def bearing(dx, dz):
    return (math.degrees(math.atan2(dx, dz)) + 360.0) % 360.0


def pole_frames():
    out = []
    for stop, d, road, t, side, off, bench in POLES:
        (ax, az), (bx, bz) = ROADS[road]
        L = math.hypot(bx - ax, bz - az)
        ux, uz = (bx - ax) / L, (bz - az) / L
        nx, nz = -uz, ux                                   # left normal
        x = ax + ux * t + nx * off * side
        z = az + uz * t + nz * off * side
        facing = bearing(nx * side, nz * side)             # away from the road
        bus_heading = bearing(-ux, -uz) if d == 0 else bearing(ux, uz)
        out.append({"id": "busstop_%s_%d" % (stop, d), "stop": stop, "dir": d, "road": road, "s": round(t, 2),
                    "pos": [round(x, 2), 0.0, round(z, 2)], "facing": round(facing, 2), "busHeading": round(bus_heading, 2),
                    "kit": "Transit_BusStop_%s_%d" % (stop, d), "bench": bench})
    return out


def load_timetable():
    with open(TIMETABLE, encoding="utf-8") as f:
        return json.load(f)
