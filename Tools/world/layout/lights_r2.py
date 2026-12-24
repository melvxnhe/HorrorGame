#!/usr/bin/env python3
"""lights_r2.py - the small lamps of graphics round 2 (package P1, DECISIONS FR-292): every one has a fitting one can see (Tools/world/blender/light_build.py
builds Light_Fittings.fbx from these entries) and a light (IwWorldBuilder.Lighting.cs, LampKind).

build_layout.py calls run() after v2_lamps(). The committed layout has entries that later steps wrote (the cafe), so a change of these lamps alone goes in with
    python3 Tools/world/layout/lights_r2.py          # replaces the entries lamp_g2_* of the committed layout and `fill` / `throw` of the lamps in FILL / THROW, touches nothing else
Kinds: votive (wooden lantern post, pos = middle of the light box; "bare" = the fitting is somebody else's), eave_bulb (bulb under an enamel shade, `hang` = metres up to the roof), canopy and
canopy_eve (round lamp under the canopy; the second one is off at night), park_post (post with a flat round head), relay_mast (lamp on the mast beside a
relay cabinet of the railway), wall_arm (enamel shade on a bent arm out of a wall), wall_box (bulkhead lamp on a wall; `reach` = metres from the fitting to the light, only where a
pale wall would burn), ground_spot (`aim` = degrees over the horizon), board_arm (enamel shade on an arm over a notice board) and soffit_row (flat panels under the canopy of a shop,
one area light for the row: `size` = length and depth). All values are [I] (invented, plausible).
How strong and how far (FR-623): the light on a face goes into the picture as strength x (cosine / (1 + 25 d2 / range2)) ** 0.45, and from 0.8 of the range on it runs out to nothing
(measured on the full bake). So a lamp near a wall needs a range that ends beyond the wall; else its sphere cuts a disc of light out of the wall.
"""
import json
import math
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
OUT_JSON = os.path.join(REPO, "Assets", "Iwatsuki", "Layout", "iwatsuki_layout.json")
PREFIX = "lamp_g2_"
CANOPY = "b_plaza_canopy"
CANOPY_UNDER = 2.78          # underside of the roof between the beams
CANOPY_STEP = 8.0            # a lamp in every second bay
CANOPY_ON = (1, 3, 5, 7)     # of nine: the ones that burn all night
EAVE = {                     # doll shops: under the pent roof in front of the glass: metres along the front (from its middle), out of it, height, up to the roof
    # FR-717: close under the roof, before the dark beam over the glass. At 2.78 m it stood before the lit ceiling of the shop and seemed to hang inside it
    "b_pref2_dollshop2": (0.957, 0.70, 3.02, 0.21),      # before the post between the glass and the shutters: at 1.7 the post cut the light off and the right shutter stayed black (FR-707)
    "b_p2se_08": (-1.9, 0.70, 3.02, 0.21),
}


WALLS = {                    # graphics round 3 (FR-438): house walls that were one black area in a picture: point on the wall (x, height, z), where it looks, kind, reach, strength
    "garage": ((2.350, 3.10, 7.543), 191.2, "wall_arm", 5.0, 2.0),            # over the shutter beside the first crossing
    "shutter": ((-31.755, 3.25, 52.240), 273.5, "wall_arm", 5.0, 2.0),        # over the closed shop at the bend of the station road
    "junipers": ((12.030, 2.02, 10.012), 191.2, "wall_box", 4.5, 1.6),        # beside the house door behind the junipers
    "home_side": ((34.850, 2.38, 86.247), 227.0, "wall_box", 4.5, 1.6),       # the side of the house with the blue roof, over the empty lot
    "flats_mlse": ((48.923, 2.25, 79.053), 317.0, "wall_box", 4.5, 1.6),      # flats on the mound lane, under the first corridor
    # メゾン若葉 (b_mlse_03), under its first corridor, for the last stretch of the first walk, the darkest of all (walk_023; the next pool is 28 m away). Weak, and 3.7 m to the right of the
    # middle: there the posts of the bicycle shelter stand black before a dim brick wall, and none of them hides the lamp (FR-651)
    "flats_wakaba": ((22.446, 2.25, 54.061), 317.0, "wall_box", 4.5, 0.8),
    # flats of the eighties: the end wall to the south. Between two planks of the stair landing (seen whole from st_railroad and walk_004; at 2.5 the roof of the bicycle shelter hides it, at
    # 3.05 to 3.25 a plank cuts it) and half a metre out of the pale wall, which burnt to white (FR-576)
    "flats_gable": ((-27.300, 2.95, 34.600), 180.0, "wall_box", 5.0, 1.0, {"reach": 0.44}),
    # over the painted sign 貸店舗 / 二階事務所も可 at the first crossing: 3.0 x 2.0 m, its middle (-44.596, 2.60, 22.946) and upper edge 3.60 as built (`side_wall_marks` in buildings.py);
    # weak, because the sign is yellow and the walk passes 3 m in front of it (FR-625)
    "rent": ((-44.606, 4.35, 22.948), 101.23, "wall_arm", 6.0, 1.1),
    # front of b_rrd_01 beside its door: the bamboo and the trunks at the foot of the mound (FR-577). On the side wall round the corner nobody saw it, and the grove glowed without a reason (FR-701)
    "mound_foot": ((-18.530, 2.90, 61.540), 317.0, "wall_box", 9.0, 1.0, {"reach": 0.44}),
}
ARM = 0.90                   # metres from the wall to the middle of the shade: far enough to shine past the shutter box (0.4 m deep) onto the shutter


SPOT = (338.77, 9.45), 280.0, 2.20       # the willow's trunk, the way the lamp looks, metres between them
BOARD = (359.910, 12.040), 325.0         # pr_infoboard_002, the town map on the plaza: middle of its face, where it looks
HALL = "b_r122s_10", 1.30, 4.70, 3.10     # the open hall under a cram school: metres to the right and before the middle of the house (a metre behind the row of pillars), underside of the slab
# street lamps whose weak second light differs. rail_road_R03: the cone looks away from the retaining wall, only the fill lights it (FR-624); R02 has a THROW in its place; r122_L04 hangs 2.4 m
# from a pale house wall, which burnt to white (FR-705)
FILL = {"lamp_sec_rail_road_R03": 1.4, "lamp_rail_road_R02": 0.0, "lamp_r122_L04": 0.35}
# a second cone from the head of a street lamp, for a thing beside its pool: bearing, degrees under the horizon, cone, range, strength (x core x lampFillScale). Baked, with a rim as soft as that of
# the pools. R02: the retaining wall behind it, on which the end of the fill (7.5 m) drew a hard arch (FR-702). R04: sign and barrier of the level crossing, just outside its pool (FR-704)
THROW = {"lamp_rail_road_R02": (137.0, 20.0, 130.0, 14.0, 2.25), "lamp_rail_road_R04": (283.4, 39.0, 46.0, 18.0, 0.76)}
STORE = "b_p3_store", 2.60, 6.53, 7.70   # the convenience store: underside of its canopy; glass and front edge of the canopy, metres before the middle of the house


def bdir(b):
    return math.sin(math.radians(b)), math.cos(math.radians(b))


def lamp(name, pos, kind, facing, rng, intensity, color="warm", **more):
    d = {"id": PREFIX + name, "pos": [round(v, 3) for v in pos], "kind": kind, "facing": round(facing % 360.0, 1), "color": color, "mixed": False,
         "range": rng, "intensity": intensity, "pole": None, "label": "I"}
    d.update(more)
    return d


def no_arch(lp, b):
    """Stops when the light of `lp` ends on a wall of house `b` it stands beside: its range draws a round arch there (C5E-3)."""
    f, r, c = bdir(b["facing"]), bdir(b["facing"] + 90.0), b["center"]
    dx, dz = lp["pos"][0] - c[0], lp["pos"][2] - c[1]
    for along, off, half, depth in ((dx * r[0] + dz * r[1], dx * f[0] + dz * f[1], b["size"][0] / 2, b["size"][1] / 2), (dx * f[0] + dz * f[1], dx * r[0] + dz * r[1], b["size"][1] / 2, b["size"][0] / 2)):
        d = abs(off) - depth                                                    # metres before the wall
        far = math.sqrt(d * d + (half + abs(along)) ** 2 + max(lp["pos"][1], b["height"] - lp["pos"][1]) ** 2)
        if d > 0 and abs(along) < half + 1.0 and d < lp["range"] / 2 and lp["range"] < far:
            raise SystemExit("lights_r2: %s stands %.2f m before a wall of %s whose farthest corner is %.1f m away, but its light ends at %.1f m: a round arch on the wall" % (lp["id"], d, b["id"], far, lp["range"]))


def make(layout_buildings, mound):
    out = []
    # the shrine on the mound (FR-340): a wooden lantern at the foot of the steps and one beside the torii, clear of the cheek walls; the hall has its own
    # paper lantern (nature_shrine.py, IW_Lamp_LanternShrine), so there is only a light here, no fitting ("bare")
    sx, sz = mound["shrine"]["stairs_from"]
    hx, hz = mound["shrine"]["pos"]
    n = math.hypot(hx - sx, hz - sz)
    ux, uz = (hx - sx) / n, (hz - sz) / n                       # up the steps
    px, pz = uz, -ux                                            # to the right of one who climbs
    def at(t, s, y):
        return [sx + ux * t + px * s, y, sz + uz * t + pz * s]
    out.append(lamp("shrine_foot", at(-0.45, 1.30, 1.33), "votive", 137.0, 9.0, 1.3, base=0.02))      # 2.3 m from the wall of b_mound_boxhouse: at a range of 5 it drew a round arch there and left the risers of the steps black (FR-623)
    no_arch(out[-1], next(q for q in layout_buildings if q["id"] == "b_mound_boxhouse"))
    out.append(lamp("shrine_top", at(4.75, -1.40, 5.98), "votive", 137.0, 5.0, 2.0, base=4.62))
    out.append(lamp("shrine_hall", [15.45, 6.62, 84.29], "votive", mound["shrine"]["facing"], 4.5, 2.0, bare=True))
    # the plaza: the canopy from the street to the museum, posts at the bicycle stands and at two benches
    b = next(q for q in layout_buildings if q["id"] == CANOPY)
    a = bdir(b["facing"])
    half = b["size"][1] * 0.5
    k = 0
    t = half - 2.0
    while t > -half + 1.0:
        out.append(lamp("canopy_%02d" % k, [b["center"][0] + a[0] * t, CANOPY_UNDER - 0.13, b["center"][1] + a[1] * t], "canopy" if k in CANOPY_ON else "canopy_eve",
                        b["facing"], 5.5, 1.7, "cool"))
        k += 1
        t -= CANOPY_STEP
    out.append(lamp("park_bikes", [329.75, 3.45, 14.49], "park_post", 145.0, 9.0, 1.0, "cool"))
    out.append(lamp("park_benches", [350.95, 3.45, 18.35], "park_post", 145.0, 9.0, 0.9, "cool"))
    out.append(lamp("park_square", [351.76, 3.45, -5.87], "park_post", 325.0, 9.0, 1.0, "cool"))
    # between the two benches before the row of trees, which was one dark area from the town map: an empty bench under a lamp (FR-626)
    out.append(lamp("park_row", [367.20, 3.45, 17.30], "park_post", 235.0, 9.0, 0.7, "cool"))
    # beside the bench on the way to the willow: bench, bin and planter were black before black at night (FR-708)
    out.append(lamp("park_bench2", [341.60, 3.45, -2.60], "park_post", 145.0, 9.0, 0.6, "cool"))
    # under the willow, from the bed up into its strands (FR-455, FR-509: a spot, not a point light, or the red flowers of the ring burn). Mixed: the tree is lit by probes, a baked lamp would not reach
    # it; no other Mixed lamp within its box. 2.2 m from the trunk and half as strong on it (FR-578: at 1.35 m the bark was brighter than every window); no leaf within 0.8 m before the glass.
    # Aimed at 45 degrees with a wide cone whose rim fades: at 55 its hard lower edge met the bark 0.46 m over the ground, a lit wedge on a black foot (FR-700)
    (tx, tz), az, off = SPOT
    d = bdir(az)
    out.append(lamp("plaza_willow", [tx - d[0] * off, 0.34, tz - d[1] * off], "ground_spot", az, 7.0, 2.4, aim=45.0, mixed=True))
    # over the town map between the museum and the canopy: the walk goes towards it (FR-579)
    (bx, bz), look = BOARD
    d = bdir(look)
    out.append(lamp("plaza_map", [bx + d[0] * 0.52, 2.27, bz + d[1] * 0.52], "board_arm", look, 4.5, 1.4, arm=0.52, top=1.92))
    # the convenience store: panels under its canopy, so that the shop stands on lit ground (FR-580)
    b = next(q for q in layout_buildings if q["id"] == STORE[0])
    d, m = bdir(b["facing"]), (STORE[2] + STORE[3]) * 0.5
    out.append(lamp("store_canopy", [b["center"][0] + d[0] * m, STORE[1], b["center"][1] + d[1] * m], "soffit_row", b["facing"], 10.0, 1.0, "cool", size=[b["size"][0] - 1.6, 0.5], count=7))
    # one lamp left burning in the open hall under the cram school on Route 122: the pillars stand before a cold floor (FR-627)
    b = next(q for q in layout_buildings if q["id"] == HALL[0])
    d, r = bdir(b["facing"]), bdir(b["facing"] + 90.0)
    out.append(lamp("pilotis_juku", [b["center"][0] + r[0] * HALL[1] + d[0] * HALL[2], HALL[3] - 0.13, b["center"][1] + r[1] * HALL[1] + d[1] * HALL[2]], "canopy", b["facing"], 7.0, 1.7, "cool"))
    # the doll shops on the prefectural road: one bulb each under the pent roof
    for i, (bid, (al, dep, y, hang)) in enumerate(EAVE.items()):
        b = next(q for q in layout_buildings if q["id"] == bid)
        f, r = bdir(b["facing"]), bdir(b["facing"] + 90.0)
        d = b["size"][1] * 0.5 + dep
        out.append(lamp("eave_%s" % bid[2:], [b["center"][0] + f[0] * d + r[0] * al, y, b["center"][1] + f[1] * d + r[1] * al], "eave_bulb", b["facing"], 5.0, 1.0, hang=hang))
    # the railway: the lamp of a relay cabinet on the track side of the fence, 0.75 m behind it, before the dark stretch of the wall; weak, because the weeds stand 2.7 m under it (FR-706)
    fx, fz = 137.0 + 180.0, None
    d = bdir(fx)
    foot = (-2.40 + d[0] * 0.75, 96.10 + d[1] * 0.75)
    out.append(lamp("rail_relay", [foot[0] - d[0] * 0.22, 3.3, foot[1] - d[1] * 0.22], "relay_mast", 137.0, 8.0, 1.2, "cool", post_pos=[round(foot[0], 3), round(foot[1], 3)]))
    for name, ((x, y, z), look, kind, rng, strength, *more) in WALLS.items():
        d, f = ARM if kind == "wall_arm" else 0.06, bdir(look)
        out.append(lamp("wall_" + name, [x + f[0] * d, y, z + f[1] * d], kind, look, rng, strength, "cool" if name.startswith(("flats", "mound")) else "warm", **({"arm": ARM} if kind == "wall_arm" else more[0] if more else {})))
    return out


def run(lamps, buildings, mound):
    """Puts the entries at the end of `lamps` (old ones of this file go)."""
    lamps[:] = [q for q in lamps if not q["id"].startswith(PREFIX)] + make(buildings, mound)
    for q in lamps:
        q.pop("fill", None)                     # a lamp taken out of FILL or THROW gets its own light back
        q.pop("throw", None)
        if q["id"] in FILL:
            q["fill"] = FILL[q["id"]]
        if q["id"] in THROW:
            q["throw"] = dict(zip(("to", "down", "cone", "range", "strength"), THROW[q["id"]]))
    lost = (set(FILL) | set(THROW)) - {q["id"] for q in lamps}
    if lost:
        raise SystemExit("lights_r2: no lamp %s in the layout" % ", ".join(sorted(lost)))
    print("P1 lamps: %d small lamps" % sum(q["id"].startswith(PREFIX) for q in lamps))


def main():
    with open(OUT_JSON, encoding="utf-8") as f:
        layout = json.load(f)
    run(layout["lamps"], layout["buildings"], layout["mound"])
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(layout, f, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
