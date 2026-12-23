#!/usr/bin/env python3
"""build_layout.py - the Iwatsuki street world layout (owner: layout, WORLD.md).

Writes  Assets/Iwatsuki/Layout/iwatsuki_layout.json   (single source of truth for positions, WORLD.md schema)
then runs validate_layout.py on it and draws Captures/world/map_topdown.png + map_world.png (draw_map.py).

Run:   /home/user/bpyvenv/bin/python Tools/world/layout/build_layout.py [--no-map]
Deterministic: every random choice comes from a named sub-seed (rng(name)), so a change in one section does not
reshuffle the others and ids stay stable.

Coordinates: brief W§2 grid, origin P0 = Street View spot, x east, z north, metres; bearings compass.
Labels: "V" verified, "M" measured, "I" inferred (brief's); every item carries one.
"""
import json
import math
import os
import random
import sys
import zlib

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from geom import (Frame, Poly, bdir, bearing_of, fillet, norm_b, point_in_poly, poly_overlap,  # noqa: E402
                  rect_poly, sample_perimeter, signed_dist_to_polyline, dist_point_polyline, points_in_poly)

REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT_JSON = os.path.join(REPO, "Assets", "Iwatsuki", "Layout", "iwatsuki_layout.json")
SEED = 20261208
VERSION = 6          # 6 = U2 fill pass (fill_u2.py: back land, fronts, plaza, roadside, lots; Tools/world/fill/layout_U2.md)
                     # 4 = U1 r2 car clearance (parked cars clear of buildings, kerbs, plants); 5 = U1 r3 prop clearance
                     # (bicycles, wall props, mirrors, signal arms clear of buildings / walls; Tools/world/upgrade/layout_U1.md)


def rng(name):
    return random.Random(SEED ^ zlib.crc32(name.encode()))


def r2(p):
    return [round(float(p[0]), 2), round(float(p[1]), 2)]


def r3(p, y=0.0):
    return [round(float(p[0]), 2), round(float(y), 2), round(float(p[1]), 2)]


# ----------------------------------------------------------------------------------------------------------------
# Key points W§2.1 (brief values, unchanged)
# ----------------------------------------------------------------------------------------------------------------
POINTS = {
    "P0": (0.0, 0.0), "P1": (-38.0, 10.0), "P2": (15.0, -17.5), "P3": (15.0, -35.0), "P4": (5.0, 90.0),
    "P5": (0.0, 100.0), "P6": (40.0, 130.0), "P7": (229.0, -43.0), "P8": (323.0, 19.0), "P9": (320.0, -16.0),
    "P10": (395.0, -47.0), "P11": (539.0, 42.0), "P12": (-240.0, -110.0), "P13": (425.0, -200.0),
}
P = {k: np.array(v) for k, v in POINTS.items()}

# Route 122 frame: P1 -> P7, bearing ~101.2 (W§2.2). o > 0 = south side.
F122 = Frame(P["P1"], bearing_of(P["P7"] - P["P1"]))
L122 = float(np.linalg.norm(P["P7"] - P["P1"]))
# Railway frame: bearing 47 through (-6, 100). o > 0 = south-east (road side). Chosen so that P4 (wall) is 14.8 m and
# P6 9.4 m SE of the track centre and the line runs through the station P12 (W§2.1 [M] +-10 m); the brief's "~40" is
# a map estimate, 47 fits all four points. (DECISIONS row W-layout-1 proposed in README.)
FR = Frame((-6.0, 100.0), 47.0)
# Prefectural Road 2 frame: through P7 at bearing 55 (W§2.2). o > 0 = south-east (museum side).
F2 = Frame(P["P7"], 55.0)

T_CROSS = 54.1          # railway chainage of the level crossing (closest point to P6)
O_RROAD = 9.5           # railway-road centre offset from the track centre
O_LANE = 46.5           # mound-lane centre offset

# ----------------------------------------------------------------------------------------------------------------
# Roads W§2.2
# ----------------------------------------------------------------------------------------------------------------
ROADS = []
RD = {}


def add_road(rid, name_ja, kind, pts, width, lanes, centre, edge, strip, swl, swr, label, zone="core", **extra):
    pl = [r2(p) for p in pts]
    r = {"id": rid, "name_ja": name_ja, "kind": kind, "polyline": pl, "width": width, "lanes": lanes,
         "centre_line": centre, "edge_lines": edge, "strip": strip, "sidewalk_left": swl, "sidewalk_right": swr,
         "markings": [], "label": label, "zone": zone}
    r.update(extra)
    ROADS.append(r)
    RD[rid] = r
    r["_poly"] = Poly(pl)
    return r


def sw(width, paving="concrete", kerb=0.15, **kw):
    d = {"width": width, "paving": paving, "kerb_height": kerb}
    d.update(kw)
    return d


def build_roads():
    # Route 122, P1 -> P7. Green strip on the north (left) edge, no pavement north; narrow south pavement (W§2.2 [V]).
    add_road("r122", "国道122号", "route122", [P["P1"], F122(39.2), P["P7"]], 9.5, 2, "orange", True,
             {"side": "left", "color": "green", "width": 1.0}, None, sw(1.5, "concrete"), "V",
             paving_spans=[{"side": "right", "s0": 44.0, "s1": 72.0, "paving": "redgrey", "tint": "redbrown",
                            "note": "red-brown blocks in front of the brick clinic P2 (W§2.2 [V])"}],
             speed_limit=40)
    # Route 122 west of P1 (backdrop continuation towards the station; stops short of the railway).
    Fw = Frame(P["P1"], F122.b + 180)
    add_road("r122_w", "国道122号", "route122", [P["P1"], Fw(42)], 9.5, 2, "orange", True, None,
             sw(1.2), sw(1.2), "I", zone="core_edge")
    # South leg of the P1 crossroads.
    add_road("p1_south", "", "backdrop", [P["P1"], P["P1"] + np.array([-2.0, -70.0])], 6.5, 2, "white", True, None,
             sw(1.0), sw(1.0), "I", zone="core_edge")
    # Railway road: north from P1, then along the railway to and past P6 (W§3.5).
    x0 = P["P1"][0]
    t_corner = (x0 - FR.o[0] - FR.n[0] * O_RROAD) / FR.d[0]
    corner = FR(t_corner, O_RROAD)
    pts = fillet([P["P1"], corner, FR(95, O_RROAD)], 14.0)
    add_road("rail_road", "", "railway_road", pts, 7.0, 2, "orange", True, None, None,
             sw(1.5, "concrete", 0.0, guardrail=True), "V")
    # Mound lane (W§3.5 [V] 4 m, ochre-green strip on the mound side), with a crank at its south-west end.
    x_lane = -13.0
    z122 = float(F122(F122.inv((x_lane, 0))[0])[1])
    t_jog = (-6.0 - FR.o[0] - FR.n[0] * O_LANE) / FR.d[0]
    jog = FR(t_jog, O_LANE)
    add_road("lane_mound", "", "lane", [(x_lane, z122 + 0.0), (x_lane, 25.0), (-6.0, 25.0), jog, FR(T_CROSS, O_LANE)],
             4.0, 1, "none", False, {"side": "left", "color": "ochre", "width": 0.6}, None, None, "V",
             crank=True)
    # Cross road at P6: over the level crossing, past P6 and the mound lane, south-east to a road-closed barrier.
    add_road("p6_cross", "", "lane", [FR(T_CROSS, -30), FR(T_CROSS, O_RROAD), FR(T_CROSS, O_LANE), FR(T_CROSS, 80)],
             5.0, 2, "none", True, None, None, None, "I")
    # Back lane A: loop south of Route 122 with two crank bends (W§2.2 [V] lanes, [I] shape).
    add_road("lane_a", "", "lane", [F122(36, 0), F122(36, 25), F122(41, 30.5), F122(119, 30.5), F122(124, 25.5),
                                    F122(124, 0)], 4.5, 1, "none", True, None, None, None, "I", crank=True)
    # Back lane B: dead end with a road-closed barrier.
    add_road("lane_b", "", "lane", [F122(166, 0), F122(166, 24), F122(160, 30), F122(160, 58)], 3.8, 1, "none", False,
             {"side": "left", "color": "green", "width": 0.5}, None, None, "I", dead_end=True)
    # Prefectural Road 2 (W§2.2, W§3.6): wide red-grey pavements, bike arrows, 県道2号.
    add_road("pref2", "県道2号", "pref2", [F2(-75), P["P7"], F2(200)], 7.5, 2, "orange", True, None,
             sw(4.0, "redgrey"), sw(4.0, "redgrey"), "V", speed_limit=40)
    # Backdrop roads
    add_road("bd_station", "", "backdrop", [P["P1"] + np.array([-2.0, -70.0]), (-150, -82), (-230, -98)], 6.0, 2,
             "white", True, None, sw(1.0), sw(1.0), "I", zone="backdrop")
    add_road("bd_north", "", "backdrop", [FR(T_CROSS, -30), FR(T_CROSS, -110)], 5.0, 1, "none", True, None, None, None,
             "I", zone="backdrop")
    add_road("bd_east", "", "backdrop", [F2(170, 0), F2(170, 140)], 5.0, 1, "none", True, None, None, None, "I",
             zone="backdrop", note="museum east side towards Urakoji (P13)")
    add_road("bd_south", "", "backdrop", [F122(124, 25.5), F122(124, 95)], 4.5, 1, "none", False, None, None, None,
             "I", zone="backdrop")
    add_road("bd_bell", "", "backdrop", [F2(200), (560, 70)], 7.5, 2, "orange", True, None, sw(3.0, "redgrey"),
             sw(3.0, "redgrey"), "I", zone="backdrop", note="Pref Rd 2 onwards past the bell tower")


def road_clear_sides(r):
    hw = r["width"] / 2.0
    sl = r["sidewalk_left"]["width"] if r["sidewalk_left"] else 0.0
    sr = r["sidewalk_right"]["width"] if r["sidewalk_right"] else 0.0
    return hw + sl, hw + sr


# ----------------------------------------------------------------------------------------------------------------
# Obstacles (spatial bookkeeping for placement)
# ----------------------------------------------------------------------------------------------------------------
OBST = []   # (poly np.array, tag)


def blocked(poly, road_margin=0.25, ignore_tags=()):
    poly = np.asarray(poly, float)
    if road_hit(poly, road_margin):
        return True
    for q, tag in OBST:
        if tag in ignore_tags:
            continue
        if poly_overlap(poly, q, shrink=0.0):
            return True
    return False


def road_hit(poly, margin=0.25, roads=None):
    pts = sample_perimeter(poly, 0.5)
    bx0, bz0 = pts.min(0)
    bx1, bz1 = pts.max(0)
    for r in (roads or ROADS):
        cl, cr = road_clear_sides(r)
        reach = max(cl, cr) + margin
        line = r["_poly"].p
        if (bx1 < line[:, 0].min() - reach - 1 or bx0 > line[:, 0].max() + reach + 1 or
                bz1 < line[:, 1].min() - reach - 1 or bz0 > line[:, 1].max() + reach + 1):
            continue
        d, side = signed_dist_to_polyline(pts, line)
        need = np.where(side > 0, cl, cr) + margin
        if (d < need).any():
            return r["id"]
        if points_in_poly(line, poly).any():
            return r["id"]
    return None


# ----------------------------------------------------------------------------------------------------------------
# Railway, mound, fixed lots
# ----------------------------------------------------------------------------------------------------------------
LOTS = []
WALLS = []


def add_lot(lid, outline, use, label="I", obstacle=True, **extra):
    d = {"id": lid, "outline": [r2(p) for p in outline], "use": use, "label": label}
    d.update(extra)
    LOTS.append(d)
    if obstacle:
        OBST.append((np.array(outline, float), "lot:" + use))
    return d


def add_wall(wid, pts, kind, height, label="I", **extra):
    d = {"id": wid, "polyline": [r2(p) for p in pts], "kind": kind, "height": height, "label": label}
    d.update(extra)
    WALLS.append(d)
    return d


def build_railway():
    t0, t1 = -420.0, 260.0
    rail = {"polyline": [r2(FR(t0)), r2(FR(t1))], "tracks": 2, "gauge": 1.067, "track_spacing": 3.8,
            "bearing": 47.0, "sleepers": "concrete", "catenary_masts_every": 50.0, "label": "V",
            "note": "the real commuter line (no operator name or logo in the world, W§5a). Bearing 47 fits P4/P5/P6/P12, see README.",
            "fence": [], "crossing": None}
    # Board fence on the road side (W§3.5 [V]); open at the crossing.
    t_c0 = (FR.inv(RD["rail_road"]["_poly"].p[1])[0]) - 4.0
    f1 = [FR(t, 5.3) for t in (t_c0, T_CROSS - 4.5)]
    f2 = [FR(t, 5.3) for t in (T_CROSS + 4.5, 96.0)]
    rail["fence"] = [{"id": "fence_rail_1", "polyline": [r2(p) for p in f1], "side": "right", "kind": "board",
                      "height": 1.2, "label": "V"},
                     {"id": "fence_rail_2", "polyline": [r2(p) for p in f2], "side": "right", "kind": "board",
                      "height": 1.2, "label": "I"}]
    add_wall("w_railfence_1", f1, "board", 1.2, "V", note="low weathered board fence, road side of the tracks")
    add_wall("w_railfence_2", f2, "board", 1.2, "I")
    # Far-side fence (chain-link, backdrop).
    add_wall("w_railfence_nw", [FR(-120, -5.3), FR(T_CROSS - 4.5, -5.3)], "chainlink", 1.5, "I")
    rail["crossing"] = {"id": "crossing_p6", "pos": r2(FR(T_CROSS, 0)), "road": "p6_cross", "facing": 137.0,
                        "barriers": 2, "label": "V", "note": "black-and-yellow barriers, red flashing lights (W§3.5)"}
    rail["platforms"] = None
    # Railway land: everything within 5.3 m of the track centre is off limits for buildings.
    add_lot("lot_railway", [FR(t0, -5.3), FR(t1, -5.3), FR(t1, 5.3), FR(t0, 5.3)], "railway_land", "V")
    return rail


def build_mound():
    o_w = O_RROAD + 3.5 + 1.5   # wall face: road edge + 1.5 m pavement
    outline = [FR(-30, o_w), FR(36, o_w), FR(39, 20), FR(37, 30.5), FR(-6.5, 30.5), FR(-9, 40), FR(-14, 43.8),
               FR(-27, 43.8), FR(-32, 32), FR(-32, 20)]
    m = {"id": "mound_atago", "outline": [r2(p) for p in outline], "top_height": 5.0,
         "retaining_wall": {"polyline": [r2(FR(-30, o_w)), r2(FR(36, o_w))], "height": 3.8, "plaque": r2(FR(1.0, o_w)),
                            "label": "V", "note": "grey concrete, stained vertical streaks, small bronze plaque at P4"},
         "shrine": {"pos": r2(FR(6, 25)), "facing": 137.0, "name_ja": "愛宕神社", "stairs_from": r2(FR(6, 33.5)),
                    "label": "V"},
         "memorial": {"pos": r2(FR(-12, 26)), "label": "V", "note": "1894-95 war memorial stone"},
         "label": "V", "note": "remnant of the Ogamae earth rampart; slopes everywhere except the road-side wall"}
    OBST.append((np.array(outline), "mound"))
    # Guardrail at the road edge in front of the wall pavement (W§3.5 [V]).
    add_wall("w_guardrail_mound", [FR(-30, O_RROAD + 3.6), FR(36, O_RROAD + 3.6)], "guardrail", 0.8, "V",
             color="black")
    return m


# ----------------------------------------------------------------------------------------------------------------
# Building catalogue W§4
# ----------------------------------------------------------------------------------------------------------------
BUILDINGS = []
BIDS = set()

INVENTED = {}   # name -> note


def name(n, note):
    INVENTED[n] = note
    return n


SHOP_POOL = [
    ("田端酒店", "liquor shop"), ("クリーニング白鷺", "dry cleaner"), ("理容カワセ", "barber"), ("中島精肉店", "butcher"),
    ("花の木村", "florist"), ("大和屋豆腐店", "tofu shop"), ("たばこ小松", "tobacco shop"), ("電器の三浦", "electrical shop"),
    ("荒井畳店", "tatami maker"), ("和菓子 松乃井", "sweets shop"), ("青柳表具店", "mounting / framing shop"),
    ("鍵の岡本", "locksmith"), ("米穀 丸三", "rice dealer"), ("手芸の小鳩", "craft shop"), ("つきしろ不動産", "estate agent"),
    ("美容室 凪", "hair salon"), ("岡野塗装", "painter"), ("久禮田印房", "seal maker"), ("喫茶 松風", "coffee shop"),
    ("麺処 かねこ", "noodle shop"),
]
DOLL_POOL = [("人形の翠華", "doll shop"), ("人形のひなた堂", "doll shop (renamed 2026-12-09: the earlier name read as eerie)"), ("雛人形 久寿堂", "doll workshop"),
             ("人形工房 千萩", "doll workshop")]
APT_POOL = ["コーポ柊", "ハイツ椿", "メゾン若葉", "コーポ朝凪", "ハイツ黒松", "レジデンス小町"]

MIX_MAIN = {"A": 38, "B": 28, "C": 14, "E": 6, "F": 10, "I": 10}
MIX_PREF2 = {"A": 24, "B": 12, "C": 30, "D": 5, "E": 10, "F": 8, "I": 10}
MIX_LANE = {"A": 48, "B": 30, "C": 5, "E": 6, "F": 2, "I": 10}
MIX_BACK = {"A": 55, "B": 15, "C": 10, "E": 15, "F": 5}


def pick(mix, R):
    tot = sum(mix.values())
    x = R.uniform(0, tot)
    for k, v in mix.items():
        x -= v
        if x <= 0:
            return k
    return list(mix)[-1]


SHOP_IDX = {"shop": 0, "doll": 0, "apt": 0}


def next_shop(kind):
    if kind == "doll":
        n, note = DOLL_POOL[SHOP_IDX["doll"] % len(DOLL_POOL)]
        SHOP_IDX["doll"] += 1
    else:
        n, note = SHOP_POOL[SHOP_IDX["shop"] % len(SHOP_POOL)]
        SHOP_IDX["shop"] += 1
    return name(n, "invented; " + note)


def spec(t, R, detailed=True):
    """Random catalogue spec for type t (W§4). Returns dict with w, d, setback and the JSON fields."""
    s = {"type": t, "shop": None, "front": {"wall": "none", "gate": "none", "parking_pad": False}}
    if t == "A":
        s.update(w=R.uniform(7.0, 9.0), d=R.uniform(8.0, 10.0), storeys=2, height=round(R.uniform(7.5, 8.5), 2),
                 roof=R.choice(["hip", "gable", "hip_tile", "gable"]),
                 roof_color=("blue_glazed" if R.random() < 0.12 else R.choice(["grey", "dark_grey", "dark_grey"])),
                 wall=R.choice(["mortar_beige", "mortar_grey", "siding_metal", "mortar_beige"]), ground="house")
        pad = R.random() < 0.6
        s["front"] = {"wall": R.choice(["block", "block_fence", "block"]), "gate": "slide" if R.random() < 0.5 else "none",
                      "parking_pad": pad}
        s["setback"] = R.uniform(3.8, 4.4) if pad else R.uniform(1.5, 2.6)
    elif t == "B":
        s.update(w=R.uniform(6.0, 8.0), d=R.uniform(8.0, 10.0), storeys=2, height=round(R.uniform(6.4, 7.4), 2),
                 roof=R.choice(["flat", "shed"]), roof_color="dark_grey",
                 wall=R.choice(["galvalume_dark", "galvalume_dark", "white_panel"]), ground="house")
        s["front"] = {"wall": "none", "gate": "none", "parking_pad": True}
        s["setback"] = R.uniform(4.0, 5.0)
    elif t == "C":
        st = R.choice([2, 2, 3])
        s.update(w=R.uniform(6.0, 9.0), d=R.uniform(9.0, 12.0), storeys=st, height=round(st * 3.1 + R.uniform(0.4, 1.2), 2),
                 roof=R.choice(["flat", "gable", "flat"]), roof_color=R.choice(["grey", "dark_grey"]),
                 wall=R.choice(["mortar_grey", "siding_metal", "white_panel", "mortar_beige"]),
                 ground=R.choice(["shop_shutter", "shop_shutter", "garage_shutter", "shop_glass"]))
        s["setback"] = R.uniform(0.4, 1.0)
        if s["ground"] != "garage_shutter":
            s["shop"] = {"name_ja": next_shop("shop") if detailed else None, "sign": R.choice(["band", "band", "vertical"]),
                         "colors": R.choice([["red", "white"], ["blue", "white"], ["green", "white"], ["white", "black"]])}
    elif t == "D":
        s.update(w=R.uniform(9.0, 12.0), d=R.uniform(10.0, 12.0), storeys=2, height=round(R.uniform(8.0, 9.0), 2),
                 roof="hip_tile", roof_color="dark_grey", wall="timber_dark", ground="shop_glass")
        s["setback"] = R.uniform(0.5, 1.0)
        s["shop"] = {"name_ja": next_shop("doll") if detailed else None, "sign": "roof", "colors": ["black", "gold"]}
    elif t == "E":
        st = R.choice([3, 3, 4])
        s.update(w=R.uniform(12.0, 17.0), d=R.uniform(9.0, 11.0), storeys=st, height=round(st * 2.9 + 0.6, 2),
                 roof="flat", roof_color="grey", wall=R.choice(["brick_tile", "brick_tile", "concrete_white"]),
                 ground="lobby")
        s["front"] = {"wall": "block", "gate": "none", "parking_pad": False}
        s["setback"] = R.uniform(1.8, 3.0)
        if detailed:
            s["apartment_name"] = name(APT_POOL[SHOP_IDX["apt"] % len(APT_POOL)], "invented; apartment block name")
            SHOP_IDX["apt"] += 1
    elif t == "F":
        st = R.choice([2, 3, 3, 4])
        s.update(w=R.uniform(10.0, 14.0), d=R.uniform(10.0, 13.0), storeys=st, height=round(st * 3.3 + 0.5, 2),
                 roof="flat", roof_color="grey", wall=R.choice(["mosaic_white", "brick_tile", "mortar_grey"]),
                 ground="pilotis")
        s["setback"] = R.uniform(0.8, 1.6)
        s["shop"] = {"name_ja": next_shop("shop") if detailed else None, "sign": "band", "colors": ["white", "blue"]}
    s["w"] = round(s["w"], 2)
    s["d"] = round(s["d"], 2)
    return s


def add_building(bid, t, center, size, facing, *, storeys, height, roof, roof_color, wall, ground, front=None,
                 shop=None, variant=0, notes="", label="I", zone=None, **extra):
    assert bid not in BIDS, bid
    BIDS.add(bid)
    poly = rect_poly(center, size, facing)
    b = {"id": bid, "type": t, "zone": zone or zone_of(center), "center": r2(center),
         "size": [round(size[0], 2), round(size[1], 2)], "facing": norm_b(facing), "storeys": storeys,
         "height": round(height, 2), "roof": roof, "roof_color": roof_color, "wall": wall, "ground": ground,
         "front": front or {"wall": "none", "gate": "none", "parking_pad": False}, "shop": shop,
         "variant": int(variant), "notes": notes, "label": label}
    b.update(extra)
    b["_poly"] = poly
    BUILDINGS.append(b)
    OBST.append((poly, "bldg"))
    return b


CORE_POLY = None
CORE_ROADS = ("route122", "pref2", "railway_road", "lane")


def zone_of(c):
    if CORE_POLY is None:
        return "core"
    if not point_in_poly(c, CORE_POLY):
        return "backdrop"
    for r in ROADS:
        if r["kind"] in CORE_ROADS and r.get("zone", "core") == "core":
            if dist_point_polyline(c, r["_poly"].p) < 30.0:
                return "core"
    return "backdrop"


def front_off(r, side):
    cl, cr = road_clear_sides(r)
    return (cl if side == "L" else cr) + 0.4


def place_on(r, side, s0, w, d, setback):
    """Centre and facing of a building whose front-left corner starts at arc length s0 on road r, side L/R."""
    pl = r["_poly"]
    p, tan = pl.at(s0 + w / 2.0)
    rn = np.array([tan[1], -tan[0]])
    sg = 1.0 if side == "R" else -1.0
    c = p + rn * sg * (front_off(r, side) + setback + d / 2.0)
    facing = bearing_of(-rn * sg)
    return c, facing


GAPS = []   # (lot id, frontage width) for share statistics


def fill_frontage(rid, side, s0, s1, mix, tag, detailed=True, depth_max=None, R=None):
    r = RD[rid]
    R = R or rng("fill:" + tag)
    s = s0
    n = 0
    prev = None
    while s < s1 - 5.0:
        t = pick(mix, R)
        if t == "I":
            use = R.choice(["coin_parking", "empty_lot", "empty_lot", "vegetable_plot"])
            w = R.uniform(10.0, 15.0) if use == "coin_parking" else R.uniform(8.0, 12.0)
            d = R.uniform(12.0, 16.0) if depth_max is None else min(depth_max, R.uniform(12, 16))
            if s + w > s1:
                break
            c, facing = place_on(r, side, s, w, d, -0.2)
            poly = rect_poly(c, (w, d), facing)
            if blocked(poly, 0.15):
                s += 1.5
                continue
            lid = "lot_%s_%02d" % (tag, n)
            n += 1
            lot = add_lot(lid, poly, use, "I", frontage=rid, facing=norm_b(facing))
            GAPS.append((lid, w, use, zone_of(c)))
            if use == "coin_parking":
                coin_parking_props(lot, c, w, d, facing)
            prev = None
            s += w + R.uniform(0.5, 1.0)
            continue
        sp = spec(t, R, detailed)
        w, d, sb = sp["w"], sp["d"], sp["setback"]
        if depth_max is not None:
            d = min(d, depth_max - sb)
        if s + w > s1:
            # try a narrower house to close the row
            if t in ("A", "B") and s1 - s > 6.0:
                w = s1 - s - 0.3
            else:
                break
        ok = False
        for dd in (d, d - 1.5, d - 3.0):
            if dd < 6.5:
                break
            c, facing = place_on(r, side, s, w, dd, sb)
            poly = rect_poly(c, (w, dd), facing)
            if not blocked(poly):
                ok = True
                d = dd
                break
        if not ok:
            s += 1.5
            prev = None
            continue
        bid = "b_%s_%02d" % (tag, n)
        n += 1
        b = add_building(bid, t, c, (w, d), facing, storeys=sp["storeys"], height=sp["height"], roof=sp["roof"],
                         roof_color=sp["roof_color"], wall=sp["wall"], ground=sp["ground"], front=sp["front"],
                         shop=sp["shop"], variant=R.randint(0, 9999), label="I", frontage=rid, side=side,
                         yard_depth=round(sb, 2))
        if "apartment_name" in sp:
            b["apartment_name"] = sp["apartment_name"]
        b["notes"] = "catalogue %s, filler" % t
        if prev is not None:
            gap_between(prev, b, R)
        prev = b
        s += w + R.uniform(0.5, 1.0)
    return n


# ----------------------------------------------------------------------------------------------------------------
# Props, vegetation, poles, lamps, ...
# ----------------------------------------------------------------------------------------------------------------
PROPS = []
VEG = []
_pid = {}


def pid(prefix):
    _pid[prefix] = _pid.get(prefix, 0) + 1
    return "%s_%03d" % (prefix, _pid[prefix])


PIN_PHASE = [True]


def inside_building(pos, pad=0.0):
    p = np.asarray(pos, float)
    for b in BUILDINGS:
        c = np.array(b["center"])
        if abs(c[0] - p[0]) > 40 or abs(c[1] - p[1]) > 40:
            continue
        if point_in_poly(p, b["_poly"]):
            return True
        if pad > 0 and np.linalg.norm(c - p) < max(b["size"]) / 2 + pad:
            q = b["_poly"]
            from geom import dist_point_polyline as dpl
            if dpl(p, np.vstack([q, q[:1]])) < pad:
                return True
    return False


def reserve(pos, r=0.7):
    """During the pin phase, keep the filler off a pinned prop / tree."""
    if PIN_PHASE[0]:
        x, z = float(pos[0]), float(pos[1])
        OBST.append((np.array([[x - r, z - r], [x + r, z - r], [x + r, z + r], [x - r, z + r]]), "pin"))


def add_prop(kit, pos, facing, variant=0, text=None, label="I", y=0.0, **extra):
    if not PIN_PHASE[0] and inside_building(pos, 0.3):
        return None
    reserve(pos)
    d = {"id": pid("pr_" + kit[5:].lower()), "kit": kit, "pos": r3(pos, y), "facing": norm_b(facing),
         "variant": int(variant), "label": label}
    if text is not None:
        d["text"] = text
    d.update(extra)
    PROPS.append(d)
    return d


def add_veg(kind, pos, height, radius, facing=0.0, variant=0, label="I", **extra):
    if kind not in ("weeds", "grass_patch") and not PIN_PHASE[0] and inside_building(pos, 0.3):
        return None
    if kind not in ("weeds", "grass_patch"):
        reserve(pos, min(radius, 1.2))
    d = {"id": pid("v_" + kind), "kind": kind, "pos": r2(pos), "height": round(height, 2), "radius": round(radius, 2),
         "facing": norm_b(facing), "variant": int(variant), "label": label}
    d.update(extra)
    VEG.append(d)
    return d


def bframe(b):
    """Front centre, front dir, right dir of a building."""
    c = np.array(b["center"])
    f = bdir(b["facing"])
    rr = bdir(b["facing"] + 90)
    return c, f, rr


def gap_between(b1, b2, R):
    """AC units / gas cylinders / pots in the 0.5-1 m gap between neighbours (W§4 [I])."""
    if b1["zone"] != "core":
        return
    c1, f1, r1 = bframe(b1)
    c2, _, _ = bframe(b2)
    mid = (c1 + c2) / 2.0
    x = R.random()
    if x < 0.45:
        add_prop("Prop_ACUnit", mid + f1 * R.uniform(-2, 2), b1["facing"] + 90, R.randint(0, 3))
    elif x < 0.7:
        add_prop("Prop_GasCylinder", mid + f1 * R.uniform(-3, 0), b1["facing"], R.randint(0, 1), count=2)
    elif x < 0.85:
        add_prop("Prop_WaterHeater", mid + f1 * R.uniform(-3, 0), b1["facing"] + 90, 0)


def coin_parking_props(lot, c, w, d, facing):
    f = bdir(facing)
    rr = bdir(facing + 90)
    front = c + f * d / 2
    add_prop("Prop_PSign", front + rr * (w / 2 - 0.6) - f * 0.4, facing, 0, "P", label="V",
             note="blue-white square P sign on a pole, made-up operator")
    add_prop("Prop_PayMachine", front - rr * (w / 2 - 0.8) - f * 1.2, facing, 0)
    nb = max(2, int(w // 2.6))
    for i in range(nb):
        x = -w / 2 + 2.6 * (i + 0.5) + (w - 2.6 * nb) / 2
        p = c - f * (d / 2 - 2.6) + rr * x
        add_prop("Prop_LockPlate", p, facing, 0)
    lot["bays"] = nb
    lot["operator_ja"] = name("ひばり駐車場", "invented coin-parking operator (no パーク / タイムズ / リパーク: real brands)")


POLES = []
WIRES = []
LAMPS = []


def build_poles():
    R = rng("poles")
    cfg = {  # road id: (spacing, wire count, lamp every n, sides)
        "r122": (34.0, 12, 2, "LR"), "r122_w": (34.0, 10, 2, "LR"), "rail_road": (33.0, 8, 2, "R"),
        "lane_mound": (32.0, 5, 2, "R"), "p6_cross": (32.0, 5, 2, "L"), "lane_a": (30.0, 5, 2, "L"),
        "lane_b": (30.0, 4, 2, "L"), "pref2": (36.0, 10, 0, "LR"), "p1_south": (34.0, 6, 2, "L"),
    }
    plate_chome = lambda p: "さいたま市岩槻区本町" + ("6丁目" if p[0] > 200 else ("3丁目" if p[0] > 40 else "2丁目"))
    for rid, (sp, wcount, lamp_every, sides) in cfg.items():
        r = RD[rid]
        pl = r["_poly"]
        for side in sides:
            s = 6.0 + (0.0 if side == "L" else sp / 2.0)
            chain = []
            k = 0
            while s < pl.length - 4.0:
                p, tan = pl.at(s)
                rn = np.array([tan[1], -tan[0]])
                sg = 1 if side == "R" else -1
                cl, cr = road_clear_sides(r)
                off = (cr if side == "R" else cl)
                # pole stands on the pavement kerb line, or just off the asphalt where there is no pavement
                if (r["sidewalk_right"] if side == "R" else r["sidewalk_left"]):
                    off = r["width"] / 2 + 0.35
                else:
                    off = r["width"] / 2 + 0.3
                pos = p + rn * sg * off
                if not pole_ok(pos, rid):
                    s += 3.0
                    continue
                pid_ = "pole_%s_%s%02d" % (rid, side, k)
                k += 1
                pole = {"id": pid_, "pos": r2(pos), "height": round(R.uniform(12.0, 14.0), 1),
                        "crossarms": R.choice([1, 2, 2, 3]), "transformer": R.random() < 0.28,
                        "lamp": None, "guard_sleeve": R.random() < 0.4,
                        "plates": [plate_chome(pos), "本町幹%d" % (k + (10 if side == "R" else 40))],
                        "road": rid, "side": side, "facing": norm_b(bearing_of(-rn * sg)), "label": "V"}
                POLES.append(pole)
                if lamp_every and (k % lamp_every == 1):
                    lp = pos - rn * sg * 1.3
                    lamp = {"id": "lamp_" + pid_[5:], "pos": r3(lp, 7.2), "kind": "pole_arm",
                            "facing": norm_b(bearing_of(-rn * sg)), "color": "cool", "mixed": False, "range": 12.0,
                            "intensity": 1.0, "pole": pid_, "label": "V"}
                    LAMPS.append(lamp)
                    pole["lamp"] = lamp["id"]
                if chain:
                    WIRES.append({"id": "wire_%s_%s%02d" % (rid, side, k), "from": chain[-1]["id"], "to": pid_,
                                  "count": wcount, "sag": round(R.uniform(0.35, 0.6), 2), "kind": "line"})
                chain.append(pole)
                s += sp + R.uniform(-3.0, 3.0)
    # Wires crossing the street diagonally (W§3.1 "at least 10 cables crossing above the road")
    by_road = {}
    for p_ in POLES:
        by_road.setdefault(p_["road"], []).append(p_)
    for rid, ps in by_road.items():
        L = [p_ for p_ in ps if p_["side"] == "L"]
        Rr = [p_ for p_ in ps if p_["side"] == "R"]
        if not L or not Rr:
            continue
        for i, a in enumerate(L):
            pa = np.array(a["pos"])
            best = min(Rr, key=lambda q: np.linalg.norm(np.array(q["pos"]) - pa))
            if np.linalg.norm(np.array(best["pos"]) - pa) < 30:
                WIRES.append({"id": "wire_x_%s_%02d" % (rid, i), "from": a["id"], "to": best["id"],
                              "count": 3 if rid != "pref2" else 2, "sag": 0.5, "kind": "cross"})


def pole_ok(pos, own):
    for r in ROADS:
        if r["id"] == own:
            continue
        cl, cr = road_clear_sides(r)
        if dist_point_polyline(pos, r["_poly"].p) < max(cl, cr) + 0.6:
            return False
    for q, tag in OBST:
        if tag in ("bldg", "mound", "lot:railway_land", "lot:plaza", "lot:car_park") and point_in_poly(pos, q):
            return False
    for p_ in POLES:
        if np.linalg.norm(np.array(p_["pos"]) - pos) < 6.0:
            return False
    return True


def service_drops():
    if not POLES:
        return
    pp = np.array([p_["pos"] for p_ in POLES])
    n = 0
    for b in BUILDINGS:
        if b["zone"] != "core" or b["type"] in ("G", "canopy", "station", "bell_tower", "H"):
            continue
        c, f, _ = bframe(b)
        front = c + f * b["size"][1] / 2
        d = np.linalg.norm(pp - front, axis=1)
        k = int(d.argmin())
        if d[k] > 30.0:
            continue
        y = min(b["height"] - 1.2, 5.6)
        WIRES.append({"id": "wire_drop_%s" % b["id"][2:], "from": POLES[k]["id"],
                      "to": [round(float(front[0]), 2), round(y, 2), round(float(front[1]), 2)],
                      "count": 2, "sag": 0.25, "kind": "service_drop", "building": b["id"]})
        n += 1
    return n


def lantern_posts():
    """Dark-green triple-lantern posts every ~27 m on both pref2 pavements (W§3.6 [V]); warm."""
    r = RD["pref2"]
    pl = r["_poly"]
    s_p7 = 75.0
    for side, sg in (("L", -1), ("R", 1)):
        s = s_p7 - 20.0 + (0 if side == "L" else 13.0)
        k = 0
        while s < s_p7 + 170.0:
            p, tan = pl.at(s)
            rn = np.array([tan[1], -tan[0]])
            pos = p + rn * sg * (r["width"] / 2 + 0.55)
            ok = all(dist_point_polyline(pos, q["_poly"].p) > road_clear_sides(q)[0] + 0.3
                     for q in ROADS if q["id"] != "pref2")
            if ok and all(np.linalg.norm(np.array(p_["pos"]) - pos) > 2.5 for p_ in POLES):
                LAMPS.append({"id": "lamp_pref2_lantern_%s%02d" % (side, k), "pos": r3(pos, 4.8), "kind": "lantern3",
                              "facing": norm_b(bearing_of(-rn * sg)), "color": "warm", "mixed": False, "range": 10.0,
                              "intensity": 1.0, "pole": None, "post_height": 5.5, "post_color": "dark_green",
                              "globes": 3, "label": "V"})
                k += 1
                s += 27.0
            else:
                s += 3.0


def mark_mixed():
    """A handful of Mixed lamps where the player stands; everything else Baked (WORLD.md budgets, §10.3 step 6)."""
    wanted = [P["P0"], FR(-8, 11), F2(118, 12), F2(95, 9), P["P1"] + np.array([6.0, -4.0]), FR(T_CROSS - 4, 9.5)]
    used = set()
    for w in wanted:
        best = min((l_ for l_ in LAMPS if l_["id"] not in used),
                   key=lambda l_: np.linalg.norm(np.array([l_["pos"][0], l_["pos"][2]]) - w))
        best["mixed"] = True
        used.add(best["id"])


# ----------------------------------------------------------------------------------------------------------------
# Pinned places (brief W§3)
# ----------------------------------------------------------------------------------------------------------------
def pin_on(rid, side, s0, w, d, sb, bid, t, **kw):
    r = RD[rid]
    c, facing = place_on(r, side, s0, w, d, sb)
    b = add_building(bid, t, c, (w, d), facing, frontage=rid, side=side, yard_depth=round(sb, 2), **kw)
    return b


def build_pins():
    R = rng("pins")
    r = RD["r122"]
    SO = -3.3   # shift of the origin row along Route 122 (frames the W§3.1 view at heading 49)
    # --- Origin view W§3.1, north side of Route 122 (left), arc length ~ 39 at x = 0 -----------------------------
    pin_on("r122", "L", (37.5 + SO), 8.0, 10.0, 0.3, "b_origin_garage", "C", storeys=2, height=6.6, roof="flat",
           roof_color="grey", wall="siding_metal", ground="garage_shutter", label="V",
           notes="W§3.1: garage house, grey-white corrugated siding upstairs, ~3.5 m grey steel shutter, flat roof edge",
           shutter_width=3.5)
    b = pin_on("r122", "L", (46.3 + SO), 8.4, 9.0, 4.6, "b_origin_juniper_house", "A", storeys=2, height=8.0,
               roof="hip_tile", roof_color="dark_grey", wall="mortar_beige", ground="house",
               front={"wall": "block_fence", "gate": "slide", "parking_pad": False}, label="V",
               notes="W§3.1: house behind the five columnar junipers, block wall 1.0 m + black steel fence 0.6 m")
    fo = front_off(r, "L")
    # Front wall + fence and the junipers (left side: offset negative in road terms)
    p_a = F122((46.3 + SO), -fo - 0.3)
    p_b = F122((55.0 + SO), -fo - 0.3)
    add_wall("w_origin_blockfence", [p_a, p_b], "block_fence", 1.6, "V", block_height=1.0, fence_height=0.6,
             fence_color="black")
    for i in range(5):
        add_veg("juniper_column", F122((47.4 + SO) + i * 1.75, -fo - 1.25), R.uniform(2.6, 3.0), 0.55, 191.0, i, "V",
                row="origin")
    # gate posts + black sliding gate to the narrow drive
    add_prop("Prop_GatePost", F122((55.3 + SO), -fo - 0.3), 191.0, 0, label="V")
    add_prop("Prop_SlidingGate", F122((56.9 + SO), -fo - 0.3), 191.0, 0, label="V", width=3.0, color="black")
    add_prop("Prop_GatePost", F122((58.5 + SO), -fo - 0.3), 191.0, 0, label="V")
    add_lot("lot_origin_drive", rect_poly(F122((56.9 + SO), -fo - 6.0), (3.0, 11.0), F122.b + 90), "building", "V",
            obstacle=True, note="narrow concrete drive behind the black sliding gate")
    # Coin car park + white two-storey house/office W§3.1
    c, facing = place_on(r, "L", (59.2 + SO), 11.0, 13.0, -0.2)
    poly = rect_poly(c, (11.0, 13.0), facing)
    lot = add_lot("lot_origin_coinpark", poly, "coin_parking", "V", frontage="r122", facing=norm_b(facing))
    coin_parking_props(lot, c, 11.0, 13.0, facing)
    GAPS.append(("lot_origin_coinpark", 11.0, "coin_parking", "core"))
    add_prop("Prop_ParkingSignWhite", F122((60.0 + SO), -fo - 0.6), 191.0, 0, "月極・時間貸 駐車場", label="V",
             note="white lockable-parking sign")
    pin_on("r122", "L", (70.9 + SO), 8.2, 9.0, 1.6, "b_origin_white_office", "F", storeys=2, height=7.2, roof="flat",
           roof_color="grey", wall="plaster_white", ground="house", label="V",
           shop={"name_ja": name("ひばり駐車場 管理事務所", "invented; parking office in the white house"),
                 "sign": "band", "colors": ["blue", "white"]},
           notes="W§3.1: white two-storey house used as coin car park office")
    for i in range(5):
        add_prop("Prop_Bicycle", F122((71.8 + SO) + i * 0.7, -fo - 0.7), 191.0 + 180, i, label="V", in_rack=True)
    add_prop("Prop_BicycleRack", F122((73.2 + SO), -fo - 0.7), 191.0, 0, label="V", slots=6)
    pin_on("r122", "L", (80.0 + SO), 8.0, 10.5, 1.0, "b_origin_cream3", "C", storeys=3, height=10.2, roof="flat",
           roof_color="grey", wall="mortar_beige", ground="shop_shutter", label="V",
           shop={"name_ja": name("スナック夕霧", "invented; small bar, vertical sign"), "sign": "vertical",
                 "colors": ["white", "red"]}, notes="W§3.1: cream three-storey building, vertical shop sign")
    add_prop("Prop_KeiCar", F122((84.0 + SO), -(r["width"] / 2 - 1.0)), 101.2, 0, label="V", color="silver", on_road=True,
             note="kei car parked along the front, made-up make, no badge")
    # --- West view W§3.2 -------------------------------------------------------------------------------------
    pin_on("r122", "R", 9.0, 15.0, 10.5, 0.8, "b_west_brown4", "E", storeys=4, height=12.6, roof="flat", roof_color="grey",
           wall="brick_tile", ground="lobby", label="V", apartment_name=name("ハイツ栗原", "invented; apartment name"),
           notes="W§3.2: brown tile four-storey block, small barred windows, gas meter cabinet, rain pipes")
    c, facing = place_on(r, "L", 7.0, 16.0, 15.0, -0.2)
    poly = rect_poly(c, (16.0, 15.0), facing)
    add_lot("lot_p1_ne_empty", poly, "empty_lot", "V", note="W§3.2: empty lot behind chain-link, rusty block wall",
            facing=norm_b(facing))
    GAPS.append(("lot_p1_ne_empty", 16.0, "empty_lot", "core"))
    add_wall("w_p1_chainlink", [poly[0], poly[1]], "chainlink", 1.8, "V")
    add_wall("w_p1_rustyblock", [poly[1], poly[2], poly[3]], "block", 1.4, "V", note="rusty stained block wall")
    for i in range(6):
        q = c + bdir(facing + 90) * R.uniform(-6, 6) + bdir(facing) * R.uniform(-5, 5)
        add_veg("weeds", q, R.uniform(0.5, 1.1), R.uniform(1.0, 2.2), 0, i, "V")
    rw = RD["r122_w"]
    pin_on("r122_w", "R", 9.0, 12.0, 11.0, 0.8, "b_west_pharmacy3", "C", storeys=3, height=10.5, roof="flat",
           roof_color="grey", wall="concrete_white", ground="shop_glass", label="V",
           shop={"name_ja": name("ひばり堂薬局", "invented; pharmacy, red sign on the roof edge"), "sign": "roof",
                 "colors": ["red", "white"]}, notes="W§3.2: white three-storey shop across the crossroads")
    # --- P2 brick clinic, pilotis car park (W§3.3 [V]) -----------------------------------------------------------
    b = pin_on("r122", "R", 47.5, 20.0, 15.0, 2.6, "b_p2_clinic", "F", storeys=2, height=8.4, roof="flat",
               roof_color="grey", wall="brick_tile", ground="pilotis", label="V",
               shop={"name_ja": name("芦田内科", "invented; clinic, red sign with a white cross"), "sign": "band",
                     "colors": ["red", "white"]},
               notes="W§3.3: P2 red-brick ground floor, white curved upper floor, pilotis car park, chain at entry, "
                     "bay numbers, red paving", upper_wall="white_panel", curved_corner=True)
    c, f, rr = bframe(b)
    add_prop("Prop_ChainBarrier", c + f * 7.6, b["facing"], 0, label="V", width=6.0, color="yellow_black")
    # --- P3 convenience store behind its car park, pole sign at P3 (W§3.3 [V]) ---------------------------------
    fa = RD["lane_a"]
    # lane_a east-west leg runs at F122 o = 30.5; store on its south side
    store_c = F122(61.0, 30.5 + 2.25 + 17.0 + 7.0)
    add_lot("lot_p3_carpark", rect_poly(F122(61.0, 30.5 + 2.25 + 0.3 + 8.25), (24.0, 16.5), F122.b - 90), "car_park",
            "V", note="convenience store car park, cones and orange posts at the edge")
    add_building("b_p3_store", "C", store_c, (22.0, 13.0), F122.b - 90, storeys=1, height=5.0, roof="flat",
                 roof_color="grey", wall="white_panel", ground="shop_glass", label="V",
                 shop={"name_ja": name("ともしびマート", "invented convenience-store chain (purple / yellow on white; no real chain uses it)"),
                       "sign": "band", "colors": ["purple", "yellow", "white"], "lit": True},
                 notes="W§3.3: flat white store set back behind its car park; the only bright place at night",
                 frontage="lane_a", side="R", yard_depth=17.0)
    add_prop("Prop_StorePoleSign", P["P3"], F122.b - 90, 0, "ともしびマート", label="V", height=8.0,
             lit=True)
    for i in range(5):
        add_prop("Prop_Cone", F122(49.5 + i * 1.2, 33.4), 0, i, label="V")
    for i in range(4):
        add_prop("Prop_OrangePost", F122(70.0 + i * 1.5, 33.4), 0, i, label="V")
    for i, col in enumerate(["white", "dark_blue", "silver"]):
        add_prop("Prop_KeiCar" if i != 1 else "Prop_Minivan", F122(52.0 + i * 3.0, 41.5), F122.b + 90, i, color=col)
    add_prop("Prop_VendingMachine", store_c + bdir(F122.b - 90) * 6.8 + bdir(F122.b) * 9.5, F122.b - 90, 1,
             label="I", color="blue_white", lit=True, group="vm_store")
    add_prop("Prop_VendingMachine", store_c + bdir(F122.b - 90) * 6.8 + bdir(F122.b) * 10.5, F122.b - 90, 2,
             label="I", color="red", lit=True, group="vm_store")
    # --- Builder's office in white mosaic tile, cherry tree (W§3.4 [V]) --------------------------------------
    b = pin_on("r122", "L", 170.0, 11.0, 10.5, 1.2, "b_builder_office", "F", storeys=2, height=7.4, roof="flat",
               roof_color="grey", wall="mosaic_white", ground="house", label="V",
               shop={"name_ja": name("楠田工務店", "invented builder; old raised characters on the facade"),
                     "sign": "raised_letters", "colors": ["white", "dark_grey"]},
               notes="W§3.4: builder's office, white mosaic tile, old raised characters")
    add_lot("lot_builder_garden", rect_poly(F122(184.5, -front_off(r, "L") - 4.5), (6.0, 9.0), F122.b + 90), "garden",
            "V", note="small garden with the cherry tree next to the builder's office (W§3.4)")
    add_veg("cherry", F122(184.5, -front_off(r, "L") - 3.0), 7.0, 3.5, 0, 0, "V")
    # vending machine group on Route 122 (north side)
    for i, col in enumerate(["red", "blue_white", "white"]):
        add_prop("Prop_VendingMachine", F122(120.5 + i * 1.05, -front_off(r, "L") - 0.6), F122.b + 90, i, label="I",
                 color=col, lit=True, group="vm_r122")
    # --- 1980s white apartment with scaffolding + café, SW of the mound (W§3.5 [V]) -----------------------------
    rr_ = RD["rail_road"]
    b = pin_on("rail_road", "R", 22.0, 16.0, 10.0, 1.0, "b_mound_apartment80s", "E", storeys=3, height=9.4, roof="flat",
               roof_color="grey", wall="concrete_white", ground="shop_glass", label="V", scaffolding=True,
               apartment_name=name("コーポ朝凪", "invented; apartment name"),
               shop={"name_ja": name("喫茶ひぐらし", "invented; small café on the ground floor"), "sign": "band",
                     "colors": ["brown", "cream"]},
               notes="W§3.5: 1980s three-storey white block, external balconies, wrapped in steel scaffolding")
    # --- Mound lane: box house B, hiraya plot (reserved), blue-roof old house (W§3.5, W§9) ----------------------
    ml = RD["lane_mound"]
    s_ne0 = ml["_poly"].cum[3]                    # arc length where the NE leg starts
    t_ne0 = FR.inv(ml["_poly"].p[3])[0]

    def s_at_t(t):
        return s_ne0 + (t - t_ne0)
    pin_on("lane_mound", "L", s_at_t(-3.0), 8.0, 8.5, 4.5, "b_mound_boxhouse", "B", storeys=2, height=6.9,
           roof="flat", roof_color="dark_grey", wall="galvalume_dark", ground="house",
           front={"wall": "none", "gate": "none", "parking_pad": True}, label="V",
           notes="W§3.5: modern dark-grey box house in metal siding, concrete forecourt")
    for i, col in enumerate(["pale_green", "cream"]):
        q, tan = ml["_poly"].at(s_at_t(-0.8 + i * 3.2))
        rn = np.array([tan[1], -tan[0]])
        add_prop("Prop_KeiCar", q - rn * (2.4 + 2.2), 137.0 + 180, i, label="V", color=col)
    q0, _ = ml["_poly"].at(s_at_t(6.0))
    hp = rect_poly(FR(13.0, O_LANE - 2.4 - 5.2), (13.0, 10.4), 137.0)
    add_lot("lot_hiraya_reserved", hp, "vegetable_plot", "I",
            note="reserved: player house candidate W§9 (single-storey rental house, hiraya). No building placed.")
    pin_on("lane_mound", "L", s_at_t(20.5), 8.6, 9.0, 1.6, "b_mound_blueroof", "A", storeys=2, height=7.8,
           roof="hip", roof_color="blue_glazed", wall="mortar_grey", ground="house",
           front={"wall": "block", "gate": "none", "parking_pad": False}, label="V",
           notes="W§3.5: old house with a blue glazed-tile roof")
    # --- Prefectural Road 2 (W§3.6) --------------------------------------------------------------------------
    s7 = 75.0   # arc length of P7 on pref2
    pin_on("pref2", "L", s7 + 13.0, 11.0, 11.0, 0.6, "b_pref2_dollshop", "D", storeys=2, height=8.6, roof="hip_tile",
           roof_color="dark_grey", wall="timber_dark", ground="shop_glass", label="V",
           shop={"name_ja": name("人形の松葉屋", "invented doll shop (人形の○○ style)"), "sign": "roof",
                 "colors": ["black", "gold"]},
           notes="W§3.6: traditional two-storey wooden shop house, heavy clay-tile roof, deep eave, wide glass windows")
    for bid, side, a0 in (("b_pref2_dollshop2", "R", 6.0), ("b_pref2_dollshop3", "L", 62.0)):
        pin_on("pref2", side, s7 + a0, 10.0, 10.5, 1.5, bid, "D", storeys=2, height=8.4, roof="hip_tile",
               roof_color="dark_grey", wall="timber_dark", ground="shop_glass", label="I",
               shop={"name_ja": next_shop("doll"), "sign": "roof", "colors": ["black", "gold"]},
               notes="W§4 D: traditional wooden shop house (doll shop) on Prefectural Road 2")
    pin_on("pref2", "L", s7 + 24.8, 7.5, 10.0, 0.6, "b_pref2_yellowsign", "C", storeys=2, height=7.2, roof="gable",
           roof_color="grey", wall="mortar_beige", ground="shop_glass", label="V",
           shop={"name_ja": name("菓子処 黄梅堂", "invented sweets shop, yellow sign board"), "sign": "band",
                 "colors": ["yellow", "black"]}, notes="W§3.6: shop with a yellow sign board")
    pin_on("pref2", "L", s7 + 107.0, 12.0, 12.0, 0.6, "b_pref2_motoshop", "C", storeys=2, height=7.0, roof="flat",
           roof_color="grey", wall="mortar_grey", ground="shop_shutter", label="V",
           shop={"name_ja": name("野辺モータース", "invented motorcycle shop, red-white sign band"), "sign": "band",
                 "colors": ["red", "white"]}, notes="W§3.6: motorcycle shop with grey roll-up shutters")
    pin_on("pref2", "L", s7 + 119.8, 16.0, 11.0, 2.0, "b_pref2_brick4", "E", storeys=4, height=12.2, roof="flat",
           roof_color="grey", wall="brick_tile", ground="lobby", label="V",
           apartment_name=name("ハイツ黒松", "invented; apartment name"),
           notes="W§3.6: four-storey apartment block in brown brick tiles with balconies")
    # vending recess between the apartments and the next house
    rp = RD["pref2"]
    fo2 = front_off(rp, "L")
    for i, col in enumerate(["red", "blue_white"]):
        q, tan = rp["_poly"].at(s7 + 136.6 + i * 1.05)
        rn = np.array([tan[1], -tan[0]])
        add_prop("Prop_VendingMachine", q - rn * (fo2 + 0.9), 145.0, i, label="V", color=col, lit=True,
                 group="vm_pref2_recess", recess=True)
    add_lot("lot_pref2_vm_recess", rect_poly(F2(s7 + 137.1 - 75.0, -fo2 - 1.5), (2.6, 3.0), 145.0), "building", "V",
            note="vending machine recess (W§3.6)")
    # Civic: community hall with café (P9), car park, museum (P10), forecourt plaza P8 with canopy (W§3.6 [V])
    side0 = rp["width"] / 2 + 4.0 + 0.3
    add_lot("lot_plaza_p8", [F2(108, side0), F2(152, side0), F2(152, 42), F2(108, 42)], "plaza", "V",
            paving="stone_grey_asphalt", note="W§3.6 museum forecourt: wide, flat, empty")
    add_lot("lot_hall_forecourt", [F2(58, side0), F2(106, side0), F2(106, 19), F2(58, 19)], "plaza", "I",
            paving="stone_grey")
    add_lot("lot_civic_carpark", [F2(58, 41.5), F2(106, 41.5), F2(106, 70), F2(58, 70)], "car_park", "V",
            bays=40, note="~40-car car park between hall and museum (satellite)")
    add_building("b_hall_p9", "G", F2(82, 30.0), (40.0, 18.0), F2.b - 90, storeys=2, height=8.5, roof="hip",
                 roof_color="dark_metal", wall="timber_dark", ground="shop_glass", label="V",
                 shop={"name_ja": name("カフェ ひなまち", "invented café name in the community hall (not the real one)"),
                       "sign": "band", "colors": ["dark_grey", "white"]},
                 notes="W§3.6 community hall with café (P9): long, low, dark timber-look louvres, large glass walls, "
                       "shallow Japanese-style dark metal roof", civic="community_hall", zone="core")
    add_building("b_museum_p10", "G", F2(133.7, 98.6), (45.0, 45.0), F2.b - 90, storeys=1, height=7.0, roof="hip",
                 roof_color="dark_metal", wall="timber_dark", ground="shop_glass", label="V",
                 shop={"name_ja": "岩槻人形博物館", "sign": "low_wall", "colors": ["dark_grey", "white"]},
                 notes="W§3.6 P10: public doll museum (real public name allowed), single storey, solar panels on the "
                       "flat central roof", civic="museum", solar=True, zone="backdrop")
    add_building("b_plaza_canopy", "canopy", F2(130.0, (side0 + 76.0) / 2), (3.6, 76.0 - side0), F2.b - 90, storeys=1,
                 height=3.0, roof="flat", roof_color="dark_metal", wall="none", ground="pilotis", label="V",
                 notes="W§3.6 long flat steel canopy on thin black posts from the road to the museum entrance",
                 post_spacing=4.0, zone="core")
    # remove the canopy from obstacles that matter to the plaza contents (it sits on the plaza lot)
    # Willow, low walls, bollards, fences, post box, info boards
    add_veg("weeping_willow", F2(120.0, 20.0), 6.0, 3.0, 0, 0, "V", bed=[2.4, 2.4])
    add_wall("w_plaza_lowwall_1", [F2(108.5, side0 + 0.3), F2(124.0, side0 + 0.3)], "low_stone", 0.7, "V",
             color="dark_grey", plates=["岩槻人形博物館"])
    add_wall("w_plaza_lowwall_2", [F2(136.0, side0 + 0.3), F2(151.5, side0 + 0.3)], "low_stone", 0.7, "V",
             color="dark_grey", plates=["岩槻人形博物館"])
    add_wall("w_plaza_fence_e", [F2(151.7, side0 + 0.5), F2(151.7, 41.8)], "steel_fence", 0.6, "V", color="black")
    add_wall("w_carpark_fence", [F2(58, 70.2), F2(106, 70.2)], "steel_fence", 1.0, "I", color="black")
    for i in range(6):
        add_prop("Prop_StoneBollard", F2(125.0 + i * 2.0, side0 + 0.5), 325.0, i, label="V")
    add_prop("Prop_PostBox", F2(108.9, side0 + 0.9), 325.0, 0, label="V", color="red", note="square-topped")
    add_prop("Prop_InfoBoard", F2(112.0, side0 + 3.0), 325.0, 0, "岩槻人形博物館 案内", label="V")
    add_prop("Prop_InfoBoard", F2(140.0, 30.0), 325.0, 1, "岩槻城下町 案内図", label="I")
    for i in range(10):
        add_prop("Prop_KeiCar" if i % 3 else "Prop_Minivan", F2(61.0 + i * 4.6, 46.0 + (i % 2) * 18.0),
                 145.0 if i % 2 else 325.0, i, color=["white", "silver", "black", "pale_blue", "cream"][i % 5])
    # --- Landmarks in the backdrop --------------------------------------------------------------------------
    add_building("b_bell_tower", "bell_tower", P["P11"], (4.5, 4.5), 180.0, storeys=2, height=10.5, roof="hip_tile",
                 roof_color="dark_grey", wall="timber_dark", ground="pilotis", label="V", zone="backdrop",
                 name_ja="時の鐘", platform_height=2.1, posts=[0.25, 0.25],
                 notes="W§3.7 Toki no Kane: open timber frame on 4 posts, earth platform 2.1 m, total 10.5 m")
    add_veg("ginkgo", P["P11"] + np.array([7.0, 2.0]), 18.0, 6.0, 0, 0, "V", planted=1896)
    add_prop("Prop_InfoBoard", P["P11"] + np.array([8.0, -3.0]), 270.0, 2, "時の鐘", label="V")
    st_c = FR(-314.0, 0.0)
    add_building("b_station_p12", "I_station", st_c, (45.0, 12.0), 47.0, storeys=2, height=17.0, roof="flat",
                 roof_color="grey", wall="white_panel", ground="lobby", label="V", zone="backdrop",
                 name_ja="岩槻駅", notes="W§5: steel-frame bridge-type station, 17 m high, 9 x 45 m free passage over "
                                       "the tracks (2017); no operator logo", straddles_railway=True)
    add_building("b_condo_tower", "H", (-200.0, -30.0), (36.0, 16.0), 145.0, storeys=14, height=43.0, roof="flat",
                 roof_color="grey", wall="mortar_beige", ground="lobby", label="V", zone="backdrop",
                 notes="W§3.5/§4 H: 14-storey beige condominium near the station, horizontal balcony bands",
                 apartment_name=name("シエルコート槻野", "invented; condominium name (槻野 is not a real place name here)"))


# ----------------------------------------------------------------------------------------------------------------
# Fill the frontages
# ----------------------------------------------------------------------------------------------------------------
def build_fill():
    L = lambda rid: RD[rid]["_poly"].length
    fill_frontage("r122", "L", 0.0, L("r122"), MIX_MAIN, "r122n", depth_max=13.0)
    fill_frontage("r122", "R", 0.0, L("r122"), MIX_MAIN, "r122s", depth_max=13.0)
    s7 = 75.0
    fill_frontage("pref2", "L", s7 - 70.0, s7 + 175.0, MIX_PREF2, "p2nw", depth_max=14.0)
    fill_frontage("pref2", "R", s7 - 70.0, s7 + 55.0, MIX_PREF2, "p2se", depth_max=14.0)
    fill_frontage("pref2", "R", s7 + 152.5, s7 + 190.0, MIX_PREF2, "p2se2", depth_max=14.0)
    fill_frontage("rail_road", "R", 0.0, L("rail_road"), MIX_LANE, "rrd", depth_max=12.0)
    fill_frontage("rail_road", "L", 0.0, 40.0, MIX_LANE, "rrw", depth_max=12.0)
    fill_frontage("lane_mound", "R", 0.0, L("lane_mound"), MIX_LANE, "mlse", depth_max=11.0)
    fill_frontage("lane_mound", "L", 0.0, L("lane_mound"), MIX_LANE, "mlnw", depth_max=11.0)
    fill_frontage("p6_cross", "L", 0.0, L("p6_cross"), MIX_LANE, "p6l", depth_max=11.0)
    fill_frontage("p6_cross", "R", 0.0, L("p6_cross"), MIX_LANE, "p6r", depth_max=11.0)
    for side in "LR":
        fill_frontage("lane_a", side, 0.0, L("lane_a"), MIX_LANE, "la" + side.lower(), depth_max=11.0)
        fill_frontage("lane_b", side, 0.0, L("lane_b"), MIX_LANE, "lb" + side.lower(), depth_max=11.0)
        fill_frontage("r122_w", side, 0.0, L("r122_w"), MIX_MAIN, "r122w" + side.lower(), depth_max=12.0)
        fill_frontage("p1_south", side, 0.0, L("p1_south"), MIX_LANE, "p1s" + side.lower(), depth_max=11.0)
    for rid in ("bd_station", "bd_north", "bd_east", "bd_south", "bd_bell"):
        for side in "LR":
            fill_frontage(rid, side, 0.0, L(rid), MIX_BACK, rid[3:] + side.lower(), detailed=False, depth_max=12.0)


def fill_area(tag, polygon, bearing, R, mix=MIX_BACK, row=13.0):
    """Backdrop rows inside a polygon on a rotated grid (W§2.3 backdrop ring, low detail)."""
    poly = np.asarray(polygon, float)
    Fg = Frame((0, 0), bearing)
    loc = np.array([Fg.inv(p) for p in poly])
    a0, o0 = loc.min(0)
    a1, o1 = loc.max(0)
    n = 0
    o = o0 + 2.0
    while o < o1 - 4:
        a = a0 + R.uniform(0, 4)
        while a < a1 - 4:
            t = pick(mix, R)
            sp = spec(t, R, detailed=False)
            w, d = sp["w"], min(sp["d"], row - 2.0)
            c = Fg(a + w / 2, o + d / 2)
            facing = Fg.b - 90 if (n % 2 == 0) else Fg.b + 90
            fp = rect_poly(c, (w, d), facing)
            if points_in_poly(fp, poly).all() and not blocked(fp, 0.6):
                add_building("b_bd_%s_%03d" % (tag, n), t, c, (w, d), facing, storeys=sp["storeys"],
                             height=sp["height"], roof=sp["roof"], roof_color=sp["roof_color"], wall=sp["wall"],
                             ground=sp["ground"], front=sp["front"], shop=None, variant=R.randint(0, 9999),
                             label="I", zone="backdrop", notes="backdrop block, low detail")
                n += 1
                a += w + R.uniform(0.6, 2.5) + (R.uniform(6, 14) if R.random() < 0.08 else 0)
            else:
                a += 2.0
        o += row + R.uniform(0.0, 3.0)
    return n


def build_backdrop():
    R = rng("backdrop")
    cx0, cz0, cx1, cz1 = bbox(CORE_POLY)
    ring = 75.0
    areas = [
        ("w", [(cx0 - ring, cz0 - 40), (cx0, cz0 - 40), (cx0, cz1), (cx0 - ring, cz1)], 47.0),
        ("s", [(cx0 - 20, cz0 - ring), (300, cz0 - ring), (300, cz0 + 8), (cx0 - 20, cz0 + 8)], F122.b),
        ("int", [(60, 0), (100, -12), (205, -28), (215, -5), (90, 75), (70, 90)], 47.0),
        ("n", [FR(-60, -8), FR(140, -8), FR(140, -70), FR(-60, -70)], 47.0),
        ("ne", [FR(62, 12), FR(150, 12), F2(150, -40), F2(40, -40), (215, -5), (90, 75)], 47.0),
        ("e", [F2(160, 75), F2(260, 75), F2(260, -60), F2(185, -60)], 55.0),
        ("se", [F2(-60, 20), F2(55, 20), F2(55, 120), F2(-60, 120)], 55.0),
    ]
    tot = 0
    for tag, poly, brg in areas:
        tot += fill_area(tag, poly, brg, R)
    return tot


def build_backdrop_field():
    """The open field behind the museum's car park: from the station plaza the ground ran out to a bare edge 230 m away between bearings 142 and 172 (C4B-2).
    Called last, with its own seed, so nothing else of the layout moves."""
    return fill_area("sm", [F2(50, 87), F2(152, 87), F2(152, 128), F2(50, 128)], 55.0, rng("backdrop_field"))


def bbox(poly):
    a = np.asarray(poly)
    return float(a[:, 0].min()), float(a[:, 1].min()), float(a[:, 0].max()), float(a[:, 1].max())


# ----------------------------------------------------------------------------------------------------------------
# Markings, junctions, signals, mirrors, misc props
# ----------------------------------------------------------------------------------------------------------------
JUNCTIONS = []


def leg_dirs(pos, rids):
    """Outgoing unit directions of each road leaving junction pos."""
    out = []
    for rid in rids:
        pl = RD[rid]["_poly"]
        d0 = np.linalg.norm(pl.p[0] - pos)
        d1 = np.linalg.norm(pl.p[-1] - pos)
        # find the arc position nearest the junction
        ss = np.linspace(0, pl.length, int(pl.length) + 2)
        pts = np.array([pl.at(s)[0] for s in ss])
        k = int(np.linalg.norm(pts - pos, axis=1).argmin())
        s = ss[k]
        if s > 1.0:
            out.append((rid, -pl.at(max(s - 1.0, 0))[1]))
        if s < pl.length - 1.0:
            out.append((rid, pl.at(min(s + 1.0, pl.length))[1]))
    return out


def build_junctions():
    defs = [
        ("j_p1", P["P1"], ["r122", "r122_w", "rail_road", "p1_south"], True, "V"),
        ("j_p7", P["P7"], ["r122", "pref2"], True, "V"),
        ("j_lane_mound", RD["lane_mound"]["_poly"].p[0], ["r122", "lane_mound"], False, "I"),
        ("j_lane_a_w", RD["lane_a"]["_poly"].p[0], ["r122", "lane_a"], False, "I"),
        ("j_lane_a_e", RD["lane_a"]["_poly"].p[-1], ["r122", "lane_a"], False, "I"),
        ("j_lane_b", RD["lane_b"]["_poly"].p[0], ["r122", "lane_b"], False, "I"),
        ("j_p6", FR(T_CROSS, O_RROAD), ["rail_road", "p6_cross"], False, "V"),
        ("j_p6_lane", FR(T_CROSS, O_LANE), ["p6_cross", "lane_mound"], False, "I"),
        ("j_p8", F2(112.6, 0), ["pref2"], False, "V"),
    ]
    for jid, pos, rids, signal, label in defs:
        pos = np.asarray(pos, float)
        j = {"id": jid, "pos": r2(pos), "roads": rids, "signal": signal, "zebras": [], "label": label}
        legs = leg_dirs(pos, rids)
        maxw = max(RD[r]["width"] for r in rids)
        for rid, u in legs:
            r = RD[rid]
            hw = r["width"] / 2
            rn = np.array([u[1], -u[0]])
            if signal or jid == "j_p8":
                dist = maxw / 2 + 4.0 if jid != "j_p8" else 0.0
                if jid == "j_p8" and j["zebras"]:
                    continue
                zc = pos + u * dist
                j["zebras"].append({"a": r2(zc - rn * hw), "b": r2(zc + rn * hw), "road": rid, "width": 4.0})
                r["markings"].append({"kind": "zebra", "at": r2(zc), "facing": norm_b(bearing_of(u))})
                if jid != "j_p8":
                    # rn is the right-hand side looking away from the junction = the left half for the driver who comes in (FR 07-6)
                    sl = pos + u * (dist + 3.0) + rn * (hw / 2)
                    r["markings"].append({"kind": "stop_line", "at": r2(sl), "facing": norm_b(bearing_of(-u)),
                                          "length": round(hw, 2)})
                # pedestrian signals both ends of every zebra
                for sg in (-1, 1):
                    add_prop("Prop_PedSignal", zc + rn * sg * (hw + 0.8), bearing_of(-rn * sg), 0, label="V")
                if signal:
                    # vehicle signal on an arm over the approach lane (left-hand traffic: inbound lane is u's right side)
                    add_prop("Prop_TrafficSignalArm", pos + u * (dist + 1.5) + rn * (hw + 0.9), bearing_of(u), 0,
                             label="V", arm_length=round(hw + 0.5, 2), heads="horizontal_3")
            elif r["kind"] == "lane":
                # 止まれ on the lane at the mouth, curve mirror at the corner
                st = pos + u * (maxw / 2 + 6.0 if rid.startswith("lane") or rid == "p6_cross" else 0)
                if r["width"] < 6.0:
                    # text upstream of the stop line (7.5 m) with 1 m clear paint: centre = 7.5 + 0.225 + 1.0 + 5.0 / 2
                    # (review 2026-12-09); 1.5 m wide x 5.0 m long, characters elongated along the lane (streets owner)
                    r["markings"].append({"kind": "stop_text", "at": r2(pos + u * 11.25), "facing": norm_b(bearing_of(-u)),
                                          "text": "止まれ", "width": 1.5, "length": 5.0, "stop_line_at": r2(pos + u * 7.5)})
                    r["markings"].append({"kind": "stop_line", "at": r2(pos + u * 7.5), "facing": norm_b(bearing_of(-u)),
                                          "length": round(r["width"], 2)})
        JUNCTIONS.append(j)
    # curve mirrors at lane mouths and crank corners (W§5 [I])
    mirror_spots = []
    for j in JUNCTIONS:
        if not j["signal"] and j["id"] != "j_p8":
            mirror_spots.append(np.array(j["pos"]))
    for rid in ("lane_a", "lane_mound", "lane_b"):
        for p_ in RD[rid]["_poly"].p[1:-1]:
            mirror_spots.append(p_)
    for k, mp in enumerate(mirror_spots):
        best = None
        for rad in (5.5, 7.0, 8.5):
            for ang in range(15, 360, 30):
                q = mp + bdir(ang) * rad
                ok = all(dist_point_polyline(q, r["_poly"].p) > max(road_clear_sides(r)) + 0.2 for r in ROADS)
                ok = ok and not any(point_in_poly(q, b["_poly"]) for b in BUILDINGS)
                if ok:
                    best = (q, ang + 180)
                    break
            if best:
                break
        if best:
            add_prop("Prop_CurveMirror", best[0], best[1], k % 2, label="I", pole_color="orange", mirrors=1 + (k % 2))
    # road markings along roads
    for r in ROADS:
        pl = r["_poly"]
        if r["kind"] == "pref2":
            for s in np.arange(10.0, pl.length - 5, 20.0):
                p_, tan = pl.at(s)
                rn = np.array([tan[1], -tan[0]])
                for sg in (-1, 1):
                    fac = bearing_of(tan) if sg > 0 else bearing_of(-tan)
                    r["markings"].append({"kind": "bike_arrow", "at": r2(p_ + rn * sg * (r["width"] / 2 - 0.6)),
                                          "facing": norm_b(fac), "color": "blue"})
            for s in (60.0, 120.0, 205.0):
                p_, tan = pl.at(s)
                rn = np.array([tan[1], -tan[0]])
                r["markings"].append({"kind": "route_text", "at": r2(p_ + rn * 1.8), "facing": norm_b(bearing_of(tan)),
                                      "text": "県道2号"})
        if r["id"] == "r122":
            for s in (90.0, 200.0):
                p_, tan = pl.at(s)
                rn = np.array([tan[1], -tan[0]])
                r["markings"].append({"kind": "route_text", "at": r2(p_ + rn * 2.3), "facing": norm_b(bearing_of(tan)),
                                      "text": "122"})


def build_misc_props():
    R = rng("misc")
    # Garbage points with nets on lanes and Route 122, next to poles (W§5 [I])
    k = 0
    for p_ in POLES:
        if p_["road"] in ("lane_a", "lane_mound", "lane_b", "r122", "p6_cross", "rail_road") and R.random() < 0.22:
            q = np.array(p_["pos"]) + bdir(p_["facing"] + 90) * 1.2 + bdir(p_["facing"] + 180) * 0.4
            add_prop("Prop_GarbageNet", q, p_["facing"], R.randint(0, 1), label="I",
                     net_color=R.choice(["green", "blue"]), schedule_board=True)
            k += 1
    # Kei cars on parking pads, bicycles at houses, potted plants, planters (W§5, W§6)
    for b in BUILDINGS:
        if b["zone"] != "core":
            continue
        c, f, rr = bframe(b)
        front = c + f * b["size"][1] / 2
        yd = b.get("yard_depth", 1.0)
        if b["front"].get("parking_pad") and R.random() < 0.65 and yd > 3.4:
            kit = "Prop_KeiCar" if R.random() < 0.8 else "Prop_Minivan"
            add_prop(kit, front + f * (yd / 2) + rr * (b["size"][0] / 2 - 1.6), b["facing"] + (180 if R.random() < 0.5 else 0),
                     R.randint(0, 9), color=R.choice(["white", "silver", "pale_blue", "cream", "pale_green", "black",
                                                      "pink_beige", "dark_blue"]))
        if b["type"] in ("A", "C", "E") and R.random() < 0.35:
            add_prop("Prop_Bicycle", front + f * 0.5 - rr * (b["size"][0] / 2 - 0.6), b["facing"] + 90, R.randint(0, 5),
                     basket=True)
        if b["type"] in ("A", "B", "D") and R.random() < 0.5 and yd > 0.9:
            for i in range(R.randint(1, 3)):
                add_veg("potted", front + f * 0.35 + rr * (R.uniform(-1, 1) * b["size"][0] / 3), R.uniform(0.4, 1.1),
                        0.3, 0, R.randint(0, 5))
        if b["type"] == "E":
            add_prop("Prop_BicycleShelter", c - rr * (b["size"][0] / 2 + 1.0) * 0 + f * (b["size"][1] / 2 + yd * 0.5)
                     + rr * (b["size"][0] / 2 - 2.0), b["facing"], 0, bikes=R.randint(3, 7))
            add_prop("Prop_MeterCabinet", front + f * 0.15 - rr * 1.5, b["facing"], 0, kind="gas_water")
            add_prop("Prop_NoticeBoard", front + f * 0.3 + rr * 0.5, b["facing"], 0)
    # Pref Rd 2: niwaki pines in front gardens of A / D houses, planters and bollards on the pavement (W§3.6, W§6)
    for b in BUILDINGS:
        if b.get("frontage") == "pref2" and b["type"] in ("A", "D", "B") and b["zone"] == "core":
            c, f, rr = bframe(b)
            front = c + f * b["size"][1] / 2
            if b.get("yard_depth", 0) >= 1.4 or b["type"] == "A":
                add_veg("pine_niwaki", front + f * 0.9 + rr * (b["size"][0] / 2 - 1.2), R.uniform(2.5, 3.5), 1.3,
                        b["facing"], R.randint(0, 3), "V")
    rp = RD["pref2"]
    for s in np.arange(75.0 - 18.0, 75.0 + 165.0, 31.0):
        p_, tan = rp["_poly"].at(s)
        rn = np.array([tan[1], -tan[0]])
        for sg in (-1, 1):
            q = p_ + rn * sg * (rp["width"] / 2 + 3.4)
            if all(not point_in_poly(q, l_["outline"]) for l_ in LOTS if l_["use"] == "plaza"):
                add_prop("Prop_Planter", q, bearing_of(-rn * sg), R.randint(0, 2), label="V")
        q = p_ + rn * (rp["width"] / 2 + 0.45)
        add_prop("Prop_StoneBollard", q, bearing_of(tan), 0, label="V")
    # Blue signs: pedestrian/bicycle round signs + vertical blue sign at the mound wall (W§3.5 [V])
    add_prop("Prop_SignRound", FR(-20, O_RROAD + 4.2), 227.0, 0, "自転車及び歩行者専用", label="V", sign="ped_bike")
    add_prop("Prop_SignRound", FR(25, O_RROAD + 4.2), 47.0, 1, "自転車及び歩行者専用", label="V", sign="ped_bike")
    add_prop("Prop_SignVertical", FR(-5, O_RROAD + 4.2), 317.0, 0, "愛宕神社", label="V", color="blue")
    add_prop("Prop_SignDirection", F2(-8.0, -(rp["width"] / 2 + 1.0)), 235.0, 0,
             "岩槻駅 Iwatsuki Sta. ← / 岩槻人形博物館 Iwatsuki Ningyo Museum →", label="V")
    add_prop("Prop_SignDirection", F2(150.0, -(rp["width"] / 2 + 1.0)), 235.0, 1, "時の鐘 → / 本町", label="V")
    add_prop("Prop_SignDirection", F122(150.0, 6.4), 281.0, 2, "岩槻駅 Iwatsuki Sta. / 国道122号", label="I")
    add_prop("Prop_SignRound", F122(30.0, 6.4), 281.0, 2, "40", label="I", sign="speed_limit")
    add_prop("Prop_SignRound", F122(200.0, -5.2), 101.0, 2, "40", label="I", sign="speed_limit")
    for rid, s in (("lane_a", 12.0), ("lane_mound", 10.0), ("lane_b", 10.0)):
        p_, tan = RD[rid]["_poly"].at(s)
        rn = np.array([tan[1], -tan[0]])
        add_prop("Prop_SignRound", p_ + rn * (RD[rid]["width"] / 2 + 0.4), bearing_of(-tan), 3, "30", label="I",
                 sign="speed_limit")
    # Address plates on walls (district and chome only, W§5a)
    for i, b in enumerate([b for b in BUILDINGS if b["zone"] == "core" and b["type"] in ("A", "E")][::9]):
        c, f, rr = bframe(b)
        add_prop("Prop_AddressPlate", c + f * (b["size"][1] / 2 + 0.05) + rr * (b["size"][0] / 2 - 0.4), b["facing"], 0,
                 "さいたま市岩槻区本町" + ("6丁目" if c[0] > 200 else ("3丁目" if c[0] > 40 else "2丁目")), y=1.8)
    # Level crossing furniture
    for sg in (-1, 1):
        q = FR(T_CROSS + sg * 3.6, sg * 4.5)
        add_prop("Prop_CrossingBarrier", q, 47.0 + (90 if sg > 0 else -90), 0, label="V", length=5.0,
                 colors=["black", "yellow"])
        add_prop("Prop_CrossingLights", FR(T_CROSS - sg * 3.6, sg * 4.5), 137.0 if sg > 0 else 317.0, 0, label="V",
                 lights="red_flashing")
    # Weeds along the railway road and gutters (W§6)
    Rw = rng("weeds")
    for t in np.arange(-45.0, 95.0, 5.5):
        if abs(t - T_CROSS) < 6:
            continue
        add_veg("weeds", FR(t + Rw.uniform(-1, 1), 5.6 + Rw.uniform(0, 0.4)), Rw.uniform(0.4, 1.0), Rw.uniform(0.6, 1.4),
                0, Rw.randint(0, 5), "V")
        add_veg("weeds", FR(t + Rw.uniform(-1, 1), Rw.uniform(2.8, 4.6)), Rw.uniform(0.3, 0.8), Rw.uniform(0.5, 1.2),
                0, Rw.randint(0, 5), "V", trackside=True)
    for l_ in LOTS:
        if l_["use"] in ("empty_lot", "vegetable_plot"):
            poly = np.array(l_["outline"])
            c = poly.mean(0)
            for i in range(4 if l_["use"] == "empty_lot" else 2):
                q = c + (poly[i % 4] - c) * Rw.uniform(0.2, 0.7)
                add_veg("weeds" if l_["use"] == "empty_lot" else "grass_patch", q, Rw.uniform(0.4, 1.2),
                        Rw.uniform(1.0, 2.5), 0, Rw.randint(0, 5))
    # Cherry trees in gardens on Route 122 (W§6 [V])
    for s, sg in ((105.0, -1), (232.0, 1)):
        p_, tan = RD["r122"]["_poly"].at(s)
        rn = np.array([tan[1], -tan[0]])
        q = p_ + rn * sg * (front_off(RD["r122"], "R" if sg > 0 else "L") + 1.2)
        if not any(point_in_poly(q, b["_poly"]) for b in BUILDINGS):
            add_veg("cherry", q, 6.5, 3.2, 0, 1, "V")


def build_mound_veg():
    R = rng("moundveg")
    poly = np.array(MOUND["outline"])
    x0, z0, x1, z1 = bbox(poly)
    n = 0
    tries = 0
    pts = []
    while n < 70 and tries < 4000:
        tries += 1
        q = np.array([R.uniform(x0, x1), R.uniform(z0, z1)])
        if not point_in_poly(q, poly):
            continue
        if np.linalg.norm(q - np.array(MOUND["shrine"]["pos"])) < 5.0:
            continue
        if any(np.linalg.norm(q - p_) < 3.6 for p_ in pts):
            continue
        pts.append(q)
        roll = R.random()
        if roll < 0.55:
            add_veg("broadleaf", q, R.uniform(10.0, 17.0), R.uniform(3.5, 6.0), 0, R.randint(0, 9), "V",
                    on_mound=True, species=R.choice(["zelkova", "camphor", "oak"]))
        elif roll < 0.8:
            add_veg("bamboo", q, R.uniform(7.0, 11.0), R.uniform(1.5, 2.5), 0, R.randint(0, 3), "V", on_mound=True)
        else:
            add_veg("shrub", q, R.uniform(1.2, 2.5), R.uniform(1.0, 1.8), 0, R.randint(0, 5), "V", on_mound=True)
        n += 1


# ----------------------------------------------------------------------------------------------------------------
# Emitters, spawns, boundaries, walk route
# ----------------------------------------------------------------------------------------------------------------
def build_emitters():
    E = []
    E.append({"id": "em_bell", "kind": "bell", "pos": r3(P["P11"], 9.0), "times": ["06:00", "12:00", "18:00"],
              "label": "V"})
    E.append({"id": "em_crossing", "kind": "crossing_bell", "pos": r3(FR(T_CROSS, 4.5), 3.0), "label": "V"})
    E.append({"id": "em_train", "kind": "train_line", "pos": r3(FR(T_CROSS, 0), 1.0),
              "polyline": [r2(FR(-420)), r2(FR(260))], "label": "I"})
    E.append({"id": "em_traffic_r122", "kind": "traffic_line", "pos": r3(P["P0"], 0.5),
              "polyline": RD["r122"]["polyline"], "label": "I"})
    E.append({"id": "em_traffic_pref2", "kind": "traffic_line", "pos": r3(P["P7"], 0.5),
              "polyline": RD["pref2"]["polyline"], "label": "I"})
    groups = {}
    for p_ in PROPS:
        if p_["kit"] == "Prop_VendingMachine":
            groups.setdefault(p_.get("group", p_["id"]), []).append(p_)
    for g, ps in sorted(groups.items()):
        c = np.mean([[q["pos"][0], q["pos"][2]] for q in ps], axis=0)
        E.append({"id": "em_vending_" + g, "kind": "vending_hum", "pos": r3(c, 1.0), "label": "I"})
    for p_ in POLES:
        if p_["transformer"] and p_["road"] in ("r122", "rail_road", "lane_mound"):
            E.append({"id": "em_tr_" + p_["id"][5:], "kind": "transformer_hum", "pos": r3(p_["pos"], 10.5),
                      "pole": p_["id"], "label": "I"})
    for k, p_ in enumerate([p_ for p_ in PROPS if p_["kit"] == "Prop_ACUnit"]):      # every unit hums (R4A-1); two sources play the nearest
        E.append({"id": "em_ac_%02d" % k, "kind": "ac_unit", "pos": p_["pos"], "label": "I"})
    E.append({"id": "em_cicadas_mound", "kind": "cicadas", "pos": r3(FR(2, 25), 8.0), "label": "I"})
    E.append({"id": "em_cicadas_plaza", "kind": "cicadas", "pos": r3(F2(120, 20), 5.0), "label": "I"})
    E.append({"id": "em_crows_mound", "kind": "crows", "pos": r3(FR(-10, 28), 15.0), "label": "I"})
    E.append({"id": "em_crows_wires", "kind": "crows", "pos": r3(F122(150, 0), 12.0), "label": "I"})
    return E


def build_spawns():
    return [
        {"id": "origin", "pos": r3(P["P0"]), "facing": 49.0, "pitch": 0.0, "eye_height": 1.6,
         "note": "W§3.1 / W§10: Street View spot, heading 49 (garage, junipers, gate, white P house, wires)"},
        {"id": "west", "pos": r3(P["P0"]), "facing": 300.0, "pitch": 0.0, "eye_height": 1.6,
         "note": "W§3.2: crossroads P1 ahead, brown tile block left, empty lot right, white pharmacy across"},
        {"id": "mound", "pos": r3(FR(-14.0, 11.6)), "facing": 47.0, "pitch": 3.0, "eye_height": 1.6,
         "note": "W§3.5 / W§10: retaining wall with trees right, road, tracks behind the board fence left"},
        {"id": "plaza", "pos": r3(F2(142.0, 30.0)), "facing": 292.0, "pitch": -2.0, "eye_height": 1.6,
         "note": "W§3.6 / W§10: museum forecourt P8 from inside the plaza, looking back NW: canopy left, willow, "
                 "low dark walls along Pref Rd 2, the hall P9 beyond"},
        {"id": "crossing", "pos": r3(FR(T_CROSS + 8.0, O_RROAD + 1.5)), "facing": 250.0, "pitch": 0.0,
         "eye_height": 1.6, "note": "W§3.5: the level crossing P6 seen from the railway road"},
    ]


def build_core_poly():
    rr = RD["rail_road"]
    pts = [
        (-60.0, -75.0), (-60.0, 50.0), tuple(FR(-62, 5.4)), tuple(FR(T_CROSS - 4.6, 5.4)), tuple(FR(T_CROSS + 4.6, 5.4)),
        tuple(FR(78, 5.4)), tuple(FR(78, 30)), tuple(FR(T_CROSS + 14, 80.0)), tuple(F122(118, -26)),
        tuple(F122(250, -26)), tuple(F2(10, -26)), tuple(F2(175, -26)),
        tuple(F2(175, 44)), tuple(F2(108, 44)), tuple(F2(56, 44)), tuple(F2(-15, 30)), (175.0, -85.0),
        tuple(F122(166, 62)), (-60.0, -75.0)]
    return np.array(pts[:-1])


# ----------------------------------------------------------------------------------------------------------------
# Full-game review (FR): changes after every seeded step, so nothing else of the layout moves
# ----------------------------------------------------------------------------------------------------------------
START_POS = (0.0, 0.15, -3.3)      # y = the pavement (kerb 0.15 m)
START_FACING = 290.0

# FR 14-10: the name pools are shorter than the town, so one name stood on up to four doors. The first (street) door keeps the name, the
# others get their own: invented, with rare surnames or poetic words (a web search on 2026-12-21 showed no shop of these names; it is a fuzzy
# search, so that is a weak check).
RENAME_SHOP = {
    "b_p2se_07": ("鴫沢塗装", "painter"), "b_p6l_00": ("雨貝豆腐店", "tofu shop"), "b_r122n_12": ("三輪田測量設計", "land surveyor"),
    "b_r122s_10": ("学習塾 かやの木", "cram school"), "b_r122s_14": ("雪下精肉店", "butcher"), "b_mlnw_02": ("理容ウドノ", "barber"),
    "b_rrd_00": ("鮎貝生花店", "florist"), "b_p2se_08": ("雛人形 久寿堂", "doll workshop"), "b_p2nw_11": ("人形工房 千萩", "doll workshop"),
}
RENAME_APT = {"b_p2nw_03": "レジデンス小町", "b_mlse_07": "コーポ早蕨", "b_p2se2_01": "ハイツ橡", "b_lbr_00": "メゾン花筏",
              "b_p1sr_04": "コーポ藤袴"}


def fr_spawn():
    """Not part of build_spawns: the seeded fill pass keeps those clear, and `origin` stays the first one (IwLayout.FindSpawn falls back on it)."""
    return {"id": "start", "pos": [START_POS[0], START_POS[1], START_POS[2]], "facing": START_FACING, "pitch": 0.0, "eye_height": 1.6,
            "note": "FR 07-1: a new game starts here, on the south pavement of Route 122 beside the Street View spot, looking down the "
                    "street to the crossroads P1. `origin` lies on a driving line: captures and tests only"}


def fr_names():
    """Field `name_was` = the name of the drawing order: the sign atlas keeps every old cell where it is (buildings_textures.tex_signs)."""
    byid = {b["id"]: b for b in BUILDINGS}
    for bid, (n, note) in RENAME_SHOP.items():
        s = byid[bid]["shop"]
        s["name_was"], s["name_ja"] = s["name_ja"], name(n, "invented; " + note)
    for bid, n in RENAME_APT.items():
        b = byid[bid]
        b["apartment_name_was"], b["apartment_name"] = b["apartment_name"], name(n, "invented; apartment block name")
    used = {b["shop"].get("name_ja") for b in BUILDINGS if b.get("shop")} | {b.get("apartment_name") for b in BUILDINGS}
    print("FR names: %d shops, %d apartment blocks renamed" % (len(RENAME_SHOP), len(RENAME_APT)), "| all in use:",
          all(n in used for n, _ in RENAME_SHOP.values()))


def fr_signs():
    """FR 13-5: the hoarding across the south leg of P1 says that people may pass, and where: the gap at its west end (the reader looks
    south, so west is on his right). Route 122's 岩槻駅 board (its arrow points left) turns round: it stood with its face to drivers for whom
    the station lies behind."""
    add_prop("Prop_DetourBoard", (-42.5, -39.985), 0.0, 0, "歩行者通路 岩槻駅 Iwatsuki Sta. →", label="I", site="p1south")
    p = next(p_ for p_ in PROPS if p_["id"] == "pr_signdirection_003")
    p["facing"] = norm_b(p["facing"] + 180.0)


# FIX4: what the banners (nobori) say, by the shop behind them. fill_u2 draws the words at random: cold noodles and shaved ice stood in front of
# doll shops, the estate agent and the barber. Only words change here: no banner moves, no random number is drawn.
BANNERS = {
    "pr_nobori_002": "営業中",        # スナック夕霧
    "pr_nobori_003": "健康診断",      # 芦田内科
    "pr_nobori_006": "営業中",        # 楠田工務店
    "pr_nobori_b_001": "氷",          # よたか珈琲店
    "pr_nobori_b_002": "雛人形",      # 人形の翠華
    "pr_nobori_b_005": "雛人形", "pr_nobori_b_006": "営業中",        # 人形のひなた堂
    "pr_nobori_b_007": "水ようかん", "pr_nobori_b_008": "営業中",    # 菓子処 黄梅堂
    "pr_nobori_009": "営業中",        # 野辺モータース
    "pr_nobori_010": "大売出し",      # 手芸の小鳩
    "pr_nobori_011": "入居者募集",    # つきしろ不動産
    "pr_nobori_014": "営業中",        # 久禮田印房
    "pr_nobori_016": "氷",            # 麺処 かねこ (its two other banners say 冷やし中華)
    "pr_nobori_b_010": "雛人形", "pr_nobori_b_011": "営業中",        # 人形工房 千萩
    "pr_nobori_021": "雛人形", "pr_nobori_b_012": "営業中",          # 雛人形 久寿堂
    "pr_nobori_022": "営業中",        # 理容ウドノ
}


def fr_banners(props):
    byid = {p_["id"]: p_ for p_ in props}
    for pid_, text in BANNERS.items():
        assert byid[pid_]["kit"].startswith("Prop_Nobori"), pid_
        byid[pid_]["text"] = text
    print("FR banners: %d of %d have the words of their shop" % (len(BANNERS), sum(p_["kit"].startswith("Prop_Nobori") for p_ in props)))


# ----------------------------------------------------------------------------------------------------------------
# Graphics loop, package V2 (light): the lamps of the lanes hang lower, five small security lamps, a light at the home bike spot and at the
# scooter ports. Runs last, draws no random number and moves nothing else.
# ----------------------------------------------------------------------------------------------------------------
LANE_LAMP_ROADS = ("lane_mound", "lane_a", "lane_b", "p6_cross")
LANE_LAMP_Y, LANE_LAMP_OUT, LANE_LAMP_RANGE = 4.8, 0.85, 10.0      # ST-5: head 4.8 m up on a short arm (security lamps stand at about 4.5 m)
SECURITY_POLES = {                                                 # LI-11: small LED heads, 4.5 m; colour "green" = the old weak one
    "pole_rail_road_R03": "cool", "pole_lane_mound_R01": "cool", "pole_lane_mound_R03": "green", "pole_p6_cross_L01": "cool", "pole_lane_a_L01": "cool",
}
# Kept dark on purpose: pole_rail_road_R01 and the retaining wall beside it (route 1, the bend below the mound) and pole_lane_a_L03.
DARK_POLES = ("pole_rail_road_R01", "pole_lane_a_L03", "pole_lane_b_L01")
SHARE_JSON = os.path.join(REPO, "Assets", "Game", "Content", "share.json")
HOME_LIGHT = ((33.62, 79.02), 137.0)                                 # beside the home bike (32.70, 77.56), inside the plot edge


def v2_lamps():
    poles = {p_["id"]: p_ for p_ in POLES}
    for l_ in LAMPS:
        pl = poles.get(l_.get("pole"))
        if pl is None or pl["road"] not in LANE_LAMP_ROADS:
            continue
        q = np.array(pl["pos"]) + bdir(l_["facing"]) * LANE_LAMP_OUT
        l_["pos"], l_["range"] = r3(q, LANE_LAMP_Y), LANE_LAMP_RANGE
    for pid_, col in SECURITY_POLES.items():
        pl = poles[pid_]
        assert pl["lamp"] is None and pid_ not in DARK_POLES
        q = np.array(pl["pos"]) + bdir(pl["facing"]) * 0.62
        lamp = {"id": "lamp_sec_" + pid_[5:], "pos": r3(q, 4.5), "kind": "security", "facing": pl["facing"], "color": col, "mixed": False,
                "range": 7.0, "intensity": 0.6 if col == "green" else 1.0, "pole": pid_, "label": "I"}
        LAMPS.append(lamp)
        pl["lamp"] = lamp["id"]
    # LI-6: a slim post with the same small head behind the sign of each scooter port in town (GameAssembler.Share: the sign stands
    # 0.25 m beside the last slot, 0.9 m behind the slot line, and is read from the front)
    with open(SHARE_JSON, encoding="utf-8") as f:
        ports = json.load(f)["ports"]
    for po in ports:
        if po.get("listOnly"):
            continue
        rt, fw = bdir(po["yaw"] + 90.0), bdir(po["yaw"])
        c = np.array([po["x"], po["z"]])
        q = c + rt * (po["slots"] * po["pitch"] * 0.5 + 0.25) + fw * 1.32
        LAMPS.append({"id": "lamp_" + po["id"], "pos": r3(q - fw * 0.75, 3.1), "kind": "port_post", "facing": norm_b(po["yaw"] + 180.0),
                      "color": "cool", "mixed": False, "range": 6.0, "intensity": 1.0, "pole": None, "post_pos": r2(q), "post_height": 3.25,
                      "label": "I"})
    add_prop("Prop_EntranceLight", HOME_LIGHT[0], HOME_LIGHT[1], 0, label="I", site="home")
    print("V2 lamps: %d lamps, %d on lanes at %.1f m, %d security lamps" % (len(LAMPS), sum(l_["pos"][1] == LANE_LAMP_Y and l_["kind"] == "pole_arm" for l_ in LAMPS), LANE_LAMP_Y, len(SECURITY_POLES)))



def build_boundaries():
    B = []
    cp = CORE_POLY
    B.append({"id": "bnd_core", "polyline": [r2(p) for p in list(cp) + [cp[0]]], "kind": "invisible", "height": 4.0,
              "note": "closes the playable core; colliders follow this ring"})
    B.append({"id": "bnd_railfence_1", "polyline": WALLS[0]["polyline"], "kind": "barrier", "height": 1.8,
              "note": "railway board fence (raise the collider above the 1.2 m boards)"})
    B.append({"id": "bnd_railfence_2", "polyline": WALLS[1]["polyline"], "kind": "barrier", "height": 1.8})
    B.append({"id": "bnd_crossing", "polyline": [r2(FR(T_CROSS - 3.0, 4.6)), r2(FR(T_CROSS + 3.0, 4.6))],
              "kind": "crossing_closed", "height": 1.5, "note": "barriers stay down: the line is the edge of the world"})
    B.append({"id": "bnd_p6_cross_se", "polyline": [r2(FR(T_CROSS - 3.0, 74)), r2(FR(T_CROSS + 3.0, 74))],
              "kind": "road_closed", "height": 1.2})
    B.append({"id": "bnd_lane_b", "polyline": [r2(F122(158.0, 54.0)), r2(F122(162.0, 54.0))], "kind": "road_closed",
              "height": 1.2, "note": "dead end, road-closed barrier"})
    B.append({"id": "bnd_lane_a_south", "polyline": [r2(F122(121.5, 36.0)), r2(F122(126.5, 36.0))],
              "kind": "road_closed", "height": 1.2, "note": "lane leaving the core southwards"})
    B.append({"id": "bnd_p1_south", "polyline": [r2((-44.0, -40.0)), r2((-32.0, -40.0))], "kind": "hoarding",
              "height": 3.0, "note": "construction hoarding across the south leg of P1 (road works)"})
    B.append({"id": "bnd_r122_west", "polyline": [r2(Frame(P["P1"], F122.b + 180)(24, -7)),
                                                  r2(Frame(P["P1"], F122.b + 180)(24, 7))], "kind": "road_closed",
              "height": 4.0, "works": True,
              "note": "W§2.3: road works across Route 122 west (barriers, cones, works van: props with site r122w); "
                      "the streets owner builds no red-white bar where works is true"})
    B.append({"id": "bnd_rail_road_ne", "polyline": [r2(FR(80, 5.4)), r2(FR(80, 15))], "kind": "road_closed",
              "height": 1.2})
    B.append({"id": "bnd_pref2_sw", "polyline": [r2(F2(-22, -9)), r2(F2(-22, 9))], "kind": "road_closed", "height": 4.0,
              "works": True, "note": "W§2.3: road works across Pref Rd 2 south-west (props with site pref2sw)"})
    B.append({"id": "bnd_pref2_ne", "polyline": [r2(F2(172, -9)), r2(F2(172, 9))], "kind": "road_closed", "height": 4.0,
              "works": True, "note": "W§2.3: road works across Pref Rd 2 north-east (props with site pref2ne)"})
    B.append({"id": "bnd_carpark", "polyline": [r2(F2(58, 70.2)), r2(F2(106, 70.2))], "kind": "barrier",
              "height": 1.2, "note": "museum car-park fence"})
    B.append({"id": "bnd_roofs_mlse", "polyline": [[24.3, 58.95], [28.1, 54.9]], "kind": "invisible", "height": 8.5,
              "note": "R4F-1: between the flats b_mlse_03 and b_mlse_04, 2.2 m off the lane: closes the way from the outside stairs over the roofs into the "
                      "closed front yards (check_ways_back.py)"})
    return B


def build_roadworks():
    """W§2.3 'visibly closed' main-road ends (review 2026-12-09): the three invisible boundaries across open main roads become road
    works: a row of yellow-black barriers with flasher lamps on the line, a 通行止め stand in the middle, a taper of cones on the core
    side and a parked works van beyond the line. The boundary collider stays (Unity builder)."""
    fr_w = Frame(P["P1"], F122.b + 180)
    sites = [("r122w", fr_w, 24.0, -1, 7.0, "r122_w"), ("pref2sw", F2, -22.0, 1, 9.0, "pref2"), ("pref2ne", F2, 172.0, -1, 9.0, "pref2")]
    for tag, fr, u0, core, hw, rid in sites:
        fwd = bearing_of(fr(u0 + core, 0) - fr(u0, 0))           # towards the core: the barriers' front faces it
        nb = int((2 * hw - 0.4) // 1.9)
        for i in range(nb):
            o = -hw + 0.2 + 0.95 + i * 1.9
            add_prop("Prop_RoadworksBarrier", fr(u0, o), fwd, i, label="I", site=tag)
        add_prop("Prop_RoadworksSign", fr(u0 + core * 0.9, 0.0), fwd, 0, "通行止め", label="I", site=tag)
        for k in range(4):                                       # cone taper in front of the line
            add_prop("Prop_Cone", fr(u0 + core * (1.6 + 1.3 * k), -hw + 1.2 + 1.0 * k), 0, k, label="I", site=tag)
            add_prop("Prop_Cone", fr(u0 + core * (1.6 + 1.3 * k), hw - 1.2 - 1.0 * k), 0, k + 4, label="I", site=tag)
        # works van parked on the closed side along the road (no text, no logo)
        # U1 r2 car clearance (REVIEW_U1_1 Integration 3): the van stands wholly in the lane, its side WORKS_VAN_KERB_GAP off the
        # kerb (Pref Rd 2 is 7.5 m wide: -hw * 0.4 = -3.6 put it astride the kerb at -3.75)
        ov = -min(hw * 0.4, RD[rid]["width"] / 2 - WORKS_VAN_KERB_GAP - CAR_ENVELOPE["Prop_Minivan"][0] / 2)
        add_prop("Prop_Minivan", fr(u0 - core * 6.5, ov), bearing_of(fr(u0 - core * 7.5, 0) - fr(u0 - core * 6.5, 0)),
                 1, label="I", color="white", site=tag, note="works van")


def build_stop_signs():
    """W§5 / review 2026-12-09: a red inverted-triangle 止まれ sign (Prop_SignStop) at every painted 止まれ, on the approaching
    driver's left (left-hand traffic) next to the stop line, its face towards the driver."""
    for r in ROADS:
        for mk in r.get("markings", []):
            if mk["kind"] != "stop_text":
                continue
            f = bdir(mk["facing"])                       # the driver's direction of travel
            left = bdir(mk["facing"] - 90.0)
            sl = np.array(mk.get("stop_line_at", mk["at"]))
            for off in (r["width"] / 2 + 0.45, r["width"] / 2 + 0.25, r["width"] / 2 - 0.2):
                q = sl - f * 0.6 + left * off
                if add_prop("Prop_SignStop", q, mk["facing"] + 180.0, 0, "止まれ", label="I", road=r["id"]) is not None:
                    break


def build_walk_route_2():
    """Second capture route (W§10 step 1, review 2026-12-09), about 2-3 min at walking pace: P7 junction, north-east along the
    south-east pavement of Pref Rd 2, into the museum forecourt P8, round the willow and along the canopy, back to the road and on
    towards the north-east road works."""
    side = RD["pref2"]["width"] / 2 + 2.0                        # middle of the 4 m pavement
    pts = [F2(4.0, side)]
    for u in np.arange(14.0, 104.0, 10.0):
        pts.append(F2(u, side))
    # into the forecourt west of the low wall, past the willow, under the canopy between two post pairs (posts every 4.21 m from
    # lateral 8.35; 27.3 is mid-way), round and back out through the bollard row (bollards every 2 m from 125 m) at 134 m
    pts += [F2(107.6, 6.0), F2(107.6, 11.0), F2(115.0, 24.5), F2(124.0, 27.3), F2(137.0, 27.3), F2(142.0, 21.0), F2(134.0, 14.0),
            F2(134.0, side)]
    for u in np.arange(142.0, 164.0, 8.0):
        pts.append(F2(u, side))
    return [r2(p_) for p_ in pts]


def build_walk_route():
    rr = RD["rail_road"]["_poly"]
    pts = [F122(39.2, 2.2), F122(20.0, 2.4), F122(4.0, 2.4)]
    # north on the railway road (east half), then NE along the wall to P6
    for s in np.arange(6.0, rr.length - 40.0, 6.0):
        p_, tan = rr.at(s)
        if FR.inv(p_)[0] > T_CROSS - 2:
            break
        rn = np.array([tan[1], -tan[0]])
        pts.append(p_ + rn * 2.2)
    pts.append(FR(T_CROSS - 1.0, O_RROAD + 2.0))
    # SE down the cross road to the mound lane, then SW along the lane
    pts.append(FR(T_CROSS - 1.0, 30.0))
    pts.append(FR(T_CROSS - 2.0, O_LANE))
    for t in np.arange(T_CROSS - 8.0, -12.0, -8.0):
        pts.append(FR(t, O_LANE + 0.6))
    return [r2(p_) for p_ in pts]


def route_len(route):
    a = np.array(route)
    return float(np.linalg.norm(np.diff(a, axis=0), axis=1).sum())


# ----------------------------------------------------------------------------------------------------------------
# U1 round 2: parked-car clearance (REVIEW_U1_1 Integration 1-3; checker Tools/world/upgrade/check_clearance.py)
# ----------------------------------------------------------------------------------------------------------------
# Body envelope (width, length) per layout kit, the largest piece the vehicles owner may swap in (Prop_Instances.json):
# Prop_KeiCar* 1.52 x 3.42, Prop_Minivan / Minivan_2 1.82 x 4.72 (Prop_Car_Hatch 1.75 x 3.97 fits inside it).
CAR_ENVELOPE = {"Prop_KeiCar": (1.52, 3.42), "Prop_Minivan": (1.82, 4.72)}
WORKS_VAN_KERB_GAP = 0.6
# Nudges in the car's own frame, metres: (towards its front, towards its left). Each is the smallest move found by
# `check_clearance.py --suggest` against the U1 FBX (buildings round 2 pads, 2026-12-09) that clears the house body / yard
# wall for the 4.7 m minivan envelope with no kerb, step or carriageway clash; the 3.95 m hatch fits in the same place.
CAR_NUDGE = {
    "pr_minivan_007": (-0.30, 0.0),     # rear in the r122n_03 front wall and downpipe -> 0.30 towards Route 122
    "pr_minivan_008": (-0.35, 0.0),     # rear in b_r122n_13 front wall
    "pr_minivan_009": (-0.35, 0.0),     # rear in b_rrd_04 front wall
    "pr_minivan_010": (0.35, 0.0),      # nose in b_mlse_08 front wall
    "pr_minivan_011": (0.65, 0.0),      # nose 0.63 into b_p1sl_03 (house + meter box)
    "pr_minivan_012": (0.55, 0.0),      # nose in b_lar_05 (REVIEW: pier through the bonnet)
    "pr_minivan_013": (-0.50, 0.0),     # rear in b_southl_03 (0.10 clears the hatch it is today, 0.50 the 4.7 m minivan)
}
# A filler car that landed on a pinned car: moved to a free coin-parking bay (car centre over the bay's lock plate,
# reversed in, nose to the street as most Japanese drivers park). Ids stay.
CAR_RELOCATE = {
    "pr_minivan_006": "pr_lockplate_007",   # was on top of the pinned pr_keicar_004 at b_mound_boxhouse (W§3.5)
}
VEG_CAR_PAD = 0.3                       # no trunk / pot within the car envelope + 0.3 m (REVIEW_U1_1 Integration 2) ...
VEG_POT_EXTRA = 0.1                     # ... + 0.1 m for a pot's own radius
VEG_TREE_EXTRA = 0.5                    # ... + 0.5 x crown radius for trees (niwaki pads must not reach into the car)


def car_frame(p):
    """(centre, front unit, left unit, half width, half length) of a layout car with its kit envelope."""
    w, l_ = CAR_ENVELOPE["Prop_Minivan" if p["kit"].startswith("Prop_Minivan") else "Prop_KeiCar"]
    f = bdir(p["facing"])
    return np.array([p["pos"][0], p["pos"][2]]), f, bdir(p["facing"] - 90), w / 2, l_ / 2


def veg_clear_dist(v):
    if v["kind"] == "potted":
        return VEG_CAR_PAD + VEG_POT_EXTRA
    return VEG_CAR_PAD + VEG_TREE_EXTRA * float(v.get("radius", 0.0))


def on_carriageway(q, pad=0.2):
    for r in ROADS:
        pl = r["_poly"].p
        if abs(dist_point_polyline(q, pl)) < r["width"] / 2 + pad:
            return True
    return False


def fix_car_clearance():
    """U1 r2: relocate / nudge the parked cars in CAR_RELOCATE / CAR_NUDGE, then move every plant (not weeds or grass) whose
    trunk or pot lies within a car envelope + its clearance out of it, by the smallest move that is not in a building, on a
    carriageway or in another car's zone. Runs after every other prop and plant exists; uses no rng, so ids and the
    rest of the layout are unchanged."""
    byid = {p["id"]: p for p in PROPS}
    cars = [p for p in PROPS if p["kit"] in CAR_ENVELOPE]
    for cid, plate in CAR_RELOCATE.items():
        p, lp = byid[cid], byid[plate]
        p["pos"] = [lp["pos"][0], 0.0, lp["pos"][2]]
        p["facing"] = lp["facing"]
        p["u1r2_relocated"] = plate
    for cid, (df, dl) in CAR_NUDGE.items():
        p = byid[cid]
        c, f, lft, _, _ = car_frame(p)
        q = c + f * df + lft * dl
        p["pos"] = r3(q, p["pos"][1])
        p["u1r2_nudge"] = [df, dl]
    moved = 0
    for v in VEG:
        if v["kind"] in ("weeds", "grass_patch"):
            continue
        need = veg_clear_dist(v)
        q0 = np.array(v["pos"], float)

        def blockers(q):
            out = []
            for p in cars:
                c, f, lft, hw, hl = car_frame(p)
                if np.abs(q - c).max() > 8:
                    continue
                d = q - c
                u, w = float(d @ lft), float(d @ f)
                if abs(u) < hw + need and abs(w) < hl + need:
                    out.append((p, c, f, lft, hw, hl, u, w))
            return out

        hits = blockers(q0)
        if not hits:
            continue
        p, c, f, lft, hw, hl, u, w = hits[0]
        cands = []
        for side in (1, -1):        # sideways first (across the yard), then along the car (towards its ends)
            cands.append((abs(side * (hw + need + 0.02) - u), q0 + lft * (side * (hw + need + 0.02) - u)))
            cands.append((abs(side * (hl + need + 0.02) - w) + 0.5, q0 + f * (side * (hl + need + 0.02) - w)))
        for cost, q in sorted(cands, key=lambda t: t[0]):
            if blockers(q) or inside_building(q, 0.25) or on_carriageway(q):
                continue
            v["u1r2_moved_from"] = r2(q0)
            v["pos"] = r2(q)
            moved += 1
            break
        else:
            print("WARN fix_car_clearance: no free place for", v["id"], "near", p["id"])
    print("car clearance (U1 r2): %d cars relocated, %d nudged, %d plants moved out of car envelopes"
          % (len(CAR_RELOCATE), len(CAR_NUDGE), moved))


# ----------------------------------------------------------------------------------------------------------------
# U1 round 3: other kit props clear of buildings, walls, poles (REVIEW_U1_2 Layout 1-2; check_clearance.py, all props)
# ----------------------------------------------------------------------------------------------------------------
# Nudges in the prop's own frame: (towards its front, towards its left, metres; yaw change, degrees). Each is the smallest
# move `check_clearance.py --suggest` found against the U1 round-2 FBX (buildings / streets / nature, 2026-12-09) that clears
# the prop's LOD0 mesh by >= 2 cm (GAP_MIN; 2-5 cm with the 5 cm grid) and its Prop_Colliders box of every building mesh
# (eaves, canopies, *_detail included), yard / street wall and pole, keeps it on the same ground (a yard bicycle stays in its
# yard), out of other props, cars and plants, and a yard prop out of the carriageway. House bicycles (build_misc_props) had
# their rear half in the yard-wall side return: they slide 0.5 m along their own axis, away from it, still leaning along
# the house front; a few also step 0.3-0.4 m off a porch step or meter box, or turn 90 deg to lean along the side wall.
# Gas cylinders / water heaters in the 0.5-1 m gaps between houses turn to stand along the side wall, 2-5 cm off it.
PROP_NUDGE = {
    "pr_acunit_001": (0.05, -0.05, 0),                  # in a wall / eave / pole (0.05-0.4 m)
    "pr_acunit_002": (-0.05, 0.00, 0),                  # in a wall / eave / pole (0.05-0.4 m)
    "pr_acunit_005": (0.10, 0.00, 0),                   # in a wall / eave / pole (0.05-0.4 m)
    "pr_acunit_006": (-0.25, 0.30, 0),                  # in a wall / eave / pole (0.05-0.4 m)
    "pr_bicycle_001": (-0.15, 0.00, 0),                 # rack at the station office: handlebars in its wall
    "pr_bicycle_002": (-0.15, 0.00, 0),                 # rack at the station office: handlebars in its wall
    "pr_bicycle_003": (-0.15, 0.00, 0),                 # rack at the station office: handlebars in its wall
    "pr_bicycle_004": (-0.15, 0.00, 0),                 # rack at the station office: handlebars in its wall
    "pr_bicycle_005": (-0.15, -0.30, -25),              # rack end bike: handlebar in the office wall and the pole; turned 25 deg
    "pr_bicycle_009": (0.50, 0.70, 0),                  # rear in the side return, on the porch step: along the house front + in front of the step
    "pr_bicycle_012": (0.50, 0.00, 0),                  # rear half in the yard-wall side return
    "pr_bicycle_013": (0.50, 0.70, 0),                  # rear in the side return, on the porch step: along the house front + in front of the step
    "pr_bicycle_016": (0.50, 0.00, 0),                  # rear half in the yard-wall side return
    "pr_bicycle_017": (0.70, 0.00, 0),                  # rear half in the yard-wall side return
    "pr_bicycle_018": (0.55, 0.75, 0),                  # rear in the side return, on the porch step: along the house front + in front of the step
    "pr_bicycle_019": (0.50, 0.00, 0),                  # rear half in the yard-wall side return
    "pr_bicycle_021": (0.50, 0.00, 0),                  # rear half in the yard-wall side return
    "pr_bicycle_022": (0.55, 0.00, 0),                  # rear half in the yard-wall side return
    "pr_bicycle_023": (0.55, 0.70, 0),                  # rear in the side return, on the porch step: along the house front + in front of the step
    "pr_bicycle_024": (0.50, 0.00, 0),                  # rear half in the yard-wall side return
    "pr_bicycle_025": (0.50, 0.70, 0),                  # rear in the side return, on the porch step: along the house front + in front of the step
    "pr_bicycle_026": (0.50, 0.70, 0),                  # rear in the side return, on the porch step: along the house front + in front of the step
    "pr_bicycle_028": (0.50, 0.00, 0),                  # rear half in the yard-wall side return
    "pr_bicycle_029": (0.00, 0.25, 0),                  # rear in the side return + porch step / meter box
    "pr_bicycle_030": (0.50, 0.70, 0),                  # rear in the side return, on the porch step: along the house front + in front of the step
    "pr_bicycle_031": (0.50, 0.00, 0),                  # rear half in the yard-wall side return
    "pr_bicycle_032": (0.50, 0.70, 0),                  # rear in the side return, on the porch step: along the house front + in front of the step
    "pr_bicycle_033": (0.50, 0.30, 0),                  # rear in the side return + porch step / meter box
    "pr_bicycle_034": (0.00, 0.25, 0),                  # rear in the side return + porch step / meter box
    "pr_bicycle_035": (0.50, 0.70, 0),                  # rear in the side return, on the porch step: along the house front + in front of the step
    "pr_bicycle_036": (0.50, 0.35, 0),                  # rear in the side return + porch step / meter box
    "pr_bicycle_037": (0.50, 0.00, 0),                  # rear half in the yard-wall side return
    "pr_bicycle_038": (0.50, 0.00, 0),                  # rear half in the yard-wall side return
    "pr_bicycle_039": (2.25, 0.00, 0),                  # rear in the side return; the door side of the yard is full
    "pr_bicycleshelter_001": (0.00, 2.00, 0),           # 1.96 m shelter in a 0.8 m apartment yard: along the frontage to where the yard is open
    "pr_bicycleshelter_002": (1.50, 0.00, 0),           # 1.96 m shelter in a 1.0 m apartment yard: out of the house front
    "pr_chainbarrier_001": (0.15, 0.00, 0),             # in a wall / eave / pole (0.05-0.4 m)
    "pr_curvemirror_006": (0.20, -0.05, 0),             # in a wall / eave / pole (0.05-0.4 m)
    "pr_curvemirror_010": (0.30, -0.15, 0),             # right mirror head through the b_lar_07 door canopy
    "pr_curvemirror_011": (-0.15, 0.00, 0),             # in a wall / eave / pole (0.05-0.4 m)
    "pr_garbagenet_004": (-0.35, 0.00, 0),              # net folded against the house wall: off the wall
    "pr_garbagenet_005": (-0.35, -0.05, 0),             # net folded against the house wall: off the wall
    "pr_gascylinder_001": (0.00, -0.15, -90),           # pair across a 0.5-1 m house gap: turned to stand along the side wall
    "pr_gascylinder_003": (0.00, 0.20, -90),            # pair across a 0.5-1 m house gap: turned to stand along the side wall
    "pr_gascylinder_004": (0.00, 0.15, 90),             # pair across a 0.5-1 m house gap: turned to stand along the side wall
    "pr_noticeboard_001": (-0.20, 0.00, 0),             # in a wall / eave / pole (0.05-0.4 m)
    "pr_orangepost_004": (-0.30, 0.00, 0),              # in a wall / eave / pole (0.05-0.4 m)
    "pr_pedsignal_007": (-0.25, -0.05, 0),              # pole in a utility pole
    "pr_pedsignal_010": (-0.15, 0.00, 0),               # in a wall / eave / pole (0.05-0.4 m)
    "pr_pedsignal_016": (-0.15, -0.05, 0),              # pole in a utility pole
    "pr_roadworksbarrier_017": (-0.40, 0.05, 0),        # in a wall / eave / pole (0.05-0.4 m)
    "pr_signstop_001": (0.00, 0.35, 0),                 # in a wall / eave / pole (0.05-0.4 m)
    "pr_trafficsignalarm_004": (0.00, 0.35, 0),         # pole into the b_r122wl_00 eave corner
    "pr_trafficsignalarm_005": (0.00, 0.65, 0),         # pole and arm into b_r122n_16
    "pr_vendingmachine_001": (0.20, 0.00, 0),           # 0.2 m in the store front wall
    "pr_vendingmachine_002": (0.20, 0.05, 0),           # 0.2 m in the store front wall
    "pr_vendingmachine_006": (0.00, -0.30, 0),          # pair in the vending recess slides 0.3 m together
    "pr_vendingmachine_007": (0.00, -0.30, 0),          # 0.29 m in b_p2nw_08: the pair slides 0.3 m along the recess
    "pr_waterheater_001": (0.00, -1.15, 0),             # slides along the gap to where it fits (b_lar_04 / 05)
    "pr_waterheater_002": (0.20, 0.10, 0),              # in a wall / eave / pole (0.05-0.4 m)
    "pr_waterheater_003": (-0.10, -0.35, -90),          # turned to stand along the side wall
    "pr_waterheater_004": (0.20, 0.00, 0),              # in a wall / eave / pole (0.05-0.4 m)
}


PROP_GONE = {
    "pr_keicar_032",         # yard of b_lal_00 at the bend of lane_a: the ground between house and lane is a triangle, the car stood 2.6 m deep in the lane (R4S-6)
    "pr_bicycle_058",        # beside the café: right through the flower box pr_planter_003 (R5S-2)
    "pr_mailbox_018",        # a second letter box of the same house, 7 cm beside pr_mailbox_017 (R5S-2)
    "pr_shed_026",           # stood in pr_shed_b_003 (R5S-2)
    "pr_laundrypole_006",    # outside its garden fence, 0.44 m from the edge of lane_mound; no room behind the fence (C4F-3, FR-581)
}


# Props that stood in other props (front, left, yaw as in PROP_NUDGE; found by check_clearance.py run_pairs). Applied last, after
# every pass that looks at its neighbours, so that nothing else moves. Only within 40 m of a walk route; the others are listed in
# check_clearance.PAIR_KNOWN.
PROP_NUDGE_PAIRS = {
    "pr_nobori_015": (0.00, -0.30, 0),                  # banner foot and cloth in the crates pr_crates_009: along the shop front
    "pr_curvemirror_008": (0.00, 0.15, 0),              # twin mirrors at the bend of lane_a: hood through the pole of pr_curvemirror_007
    "pr_bluesheet_002": (0.00, -0.15, 0),               # sheet over the foot of the gas bottles pr_gascylinder_002
    "pr_roadworksbarrier_016": (-0.25, 0.10, 0),        # last of its row: touched the ropes of pr_ropefence_008 / _009
}


# A bicycle stands in a free slot of its rack (six hoops 0.55 m apart), front wheel in the hoops, every second one 0.2 m further out so
# that handlebars pass each other. slots by number of bicycles (metres along the rack), distance from the rack's middle by turns.
RACK_SLOTS = {2: (-1.10, 0.00), 3: (-1.10, 0.00, 0.55), 4: (-1.10, -0.55, 0.55, 1.10), 5: (-1.10, -0.55, 0.00, 0.55, 1.10)}
RACK_BACK = (0.78, 0.98)


def rack_bicycles(props):
    """fill_u2 set the bicycles of the plaza and hall racks along the row instead of across it: 0.6 m apart nose to tail, each one
    through the next. Done here and not there, so that no random draw and no neighbour moves."""
    for r in props:
        if r["kit"] != "Prop_BicycleRack" or not r.get("u2"):
            continue
        c, front, along = np.array([r["pos"][0], r["pos"][2]]), bdir(r["facing"]), bdir(r["facing"] + 90)
        mine = []
        for p in props:
            d = np.array([p["pos"][0], p["pos"][2]]) - c
            if p["kit"] == "Prop_Bicycle" and p.get("u2") and p.get("in_rack") and abs(d @ along) < 1.8 and abs(d @ front) < 1.5:
                mine.append((float(d @ along), p))
        for a, (_, p) in zip(RACK_SLOTS[len(mine)], sorted(mine, key=lambda t: t[0])):
            p["pos"] = r3(c + along * a - front * RACK_BACK[round(a / 0.55) % 2], p["pos"][1])
            p["facing"] = r["facing"]


def fix_prop_pairs():
    rack_bicycles(PROPS)
    byid = {p["id"]: p for p in PROPS}
    for pid_, (df, dl, dyaw) in sorted(PROP_NUDGE_PAIRS.items()):
        p = byid[pid_]
        p["pos"] = r3(np.array([p["pos"][0], p["pos"][2]]) + bdir(p["facing"]) * df + bdir(p["facing"] - 90) * dl, p["pos"][1])
        p["facing"] = norm_b(p["facing"] + dyaw)
        p["pair_nudge"] = [df, dl, dyaw]


def fix_prop_clearance():
    """U1 r3: apply PROP_NUDGE (ids, kits, variants unchanged; field u1r3_nudge = [front, left, yaw])."""
    byid = {p["id"]: p for p in PROPS}
    n = 0
    for pid_, (df, dl, dyaw) in sorted(PROP_NUDGE.items()):
        p = byid.get(pid_)
        if p is None:
            print("WARN fix_prop_clearance: no prop", pid_)
            continue
        c = np.array([p["pos"][0], p["pos"][2]])
        q = c + bdir(p["facing"]) * df + bdir(p["facing"] - 90) * dl
        p["pos"] = r3(q, p["pos"][1])
        p["facing"] = norm_b(p["facing"] + dyaw)
        p["u1r3_nudge"] = [df, dl, dyaw]
        n += 1
    print("prop clearance (U1 r3): %d props nudged" % n)


# ----------------------------------------------------------------------------------------------------------------
def main():
    global CORE_POLY, MOUND
    build_roads()
    CORE_POLY = build_core_poly()
    railway = build_railway()
    MOUND = build_mound()
    build_pins()
    PIN_PHASE[0] = False
    build_fill()
    nbd = build_backdrop()
    build_junctions()
    build_poles()
    lantern_posts()
    mark_mixed()
    service_drops()
    build_misc_props()
    build_mound_veg()
    build_roadworks()
    build_stop_signs()
    fix_car_clearance()
    fix_prop_clearance()
    import fill_u2                      # U2 fill pass: appends only (and moves three v5 props off a pavement / spawn)
    u2stats = fill_u2.run(sys.modules[__name__])
    fr_names()
    fr_signs()
    fr_banners(PROPS)
    import fill_small                   # graphics round 2, P4: bottles, buckets, boxes, umbrella stands at the wall foot (own ids pr_p4_*)
    fill_small.apply(PROPS)
    PROPS[:] = [p for p in PROPS if p["id"] not in PROP_GONE]          # last, so that no other id moves
    fix_prop_pairs()
    v2_lamps()
    walk = build_walk_route()
    walk2 = build_walk_route_2()
    import plants_r2                    # graphics round 2, P6: garden trees beside lamps (FR-343)
    plants_r2.run(VEG)
    cx0, cz0, cx1, cz1 = bbox(CORE_POLY)
    import lights_r2                    # graphics round 2, P1: the small lamps (shrine, plaza, doll shops, railway)
    lights_r2.run(LAMPS, BUILDINGS, MOUND)
    nbd += build_backdrop_field()
    allx = [b["center"][0] for b in BUILDINGS] + [p_[0] for p_ in POINTS.values()]
    allz = [b["center"][1] for b in BUILDINGS] + [p_[1] for p_ in POINTS.values()]
    world = [math.floor(min(allx) - 30), math.floor(min(allz) - 30), math.ceil(max(allx) + 30), math.ceil(max(allz) + 30)]
    for b in BUILDINGS:
        b.pop("_poly", None)
    roads_out = []
    for r in ROADS:
        d = {k: v for k, v in r.items() if not k.startswith("_")}
        d["length"] = round(r["_poly"].length, 1)
        roads_out.append(d)
    layout = {
        "meta": {"origin_latlon": [35.9512255, 139.6956013], "origin_heading": 49.0, "version": VERSION,
                 "brief": "Tools/world/brief/iwatsuki-world-design-prompt.md",
                 "generator": "Tools/world/layout/build_layout.py", "seed": SEED,
                 "units": "metres; x east, z north, y up; bearings compass (0 = N, 90 = E)",
                 "notes": ["Positions are [M]/[I] unless an item says label V; brief points P0-P13 unchanged.",
                           "Railway bearing 47 (brief ~40) so the line fits P4, P5, P6 and P12 within +-10 m.",
                           "Core bounds are the bbox of meta.core_polygon (L-shaped walkable area), larger than the "
                           "brief's 280 x 200 m estimate because P8/P9 lie 95 m east of P7.",
                           "Shop names are invented (Tools/world/layout/NAMES.md); no house numbers, no nameplates.",
                           "zone core = within 30 m of a core street inside the core polygon; backdrop = low detail.",
                           "v4 (U1 r2 car clearance): parked cars nudged / relocated clear of buildings, kerbs and other "
                           "cars, plants moved out of car envelopes (fields u1r2_*; Tools/world/upgrade/layout_U1.md).",
                           "v5 (U1 r3 prop clearance): bicycles, gas cylinders, water heaters, garbage nets, mirrors, signal "
                           "arms and other kit props nudged clear of buildings (eaves, canopies), walls and poles (field "
                           "u1r3_nudge; check_clearance.py checks every prop).",
                           "v6 (U2 fill pass, fill_u2.py): back-land plots (infill houses, type J workshops, monthly car "
                           "parks, vegetable plots, gardens, yards, plot-divider walls), dressing on every core front, the "
                           "plaza / hall forecourt furniture, roadside furniture, lot contents; every v5 id kept; items "
                           "carry u2: true (Tools/world/fill/layout_U2.md)."],
                 "core_polygon": [r2(p_) for p_ in CORE_POLY], "walk_route_length_m": round(route_len(walk), 1),
                 "walk_route_2_length_m": round(route_len(walk2), 1),
                 "frames": {"route122": {"origin": r2(F122.o), "bearing": round(F122.b, 3)},
                            "railway": {"origin": r2(FR.o), "bearing": FR.b},
                            "pref2": {"origin": r2(F2.o), "bearing": F2.b}}},
        "bounds": {"core": [round(cx0, 1), round(cz0, 1), round(cx1, 1), round(cz1, 1)], "world": world},
        "points": {k: list(v) for k, v in POINTS.items()},
        "roads": roads_out,
        "junctions": JUNCTIONS,
        "railway": railway,
        "mound": MOUND,
        "lots": LOTS,
        "buildings": BUILDINGS,
        "walls": WALLS,
        "poles": POLES,
        "wires": WIRES,
        "lamps": LAMPS,
        "props": PROPS,
        "vegetation": VEG,
        "emitters": build_emitters(),
        "spawns": build_spawns() + [fr_spawn()],
        "boundaries": build_boundaries(),
        "walk_route": walk,
        "walk_route_2": walk2,
    }
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(layout, f, ensure_ascii=False, indent=1)
    write_names()
    print("wrote", os.path.relpath(OUT_JSON, REPO), "buildings", len(BUILDINGS), "backdrop fill", nbd)
    import validate_layout
    ok = validate_layout.validate(layout, gaps=GAPS)
    if "--no-map" not in sys.argv:
        import draw_map
        draw_map.draw(layout)
    return 0 if ok else 1


def write_names():
    path = os.path.join(HERE, "NAMES.md")
    lines = ["# Invented names in the Iwatsuki layout (W§5a)", "",
             "Written by `build_layout.py`; do not edit by hand. Every private shop, apartment, parking operator and "
             "chain name in `iwatsuki_layout.json` is **invented** for this game. None is meant to be a real business. "
             "They were checked only against the denylist in `validate_layout.py` and the author's knowledge, not "
             "against a business register: the human or lead should glance over them before release (a common "
             "surname shop could exist somewhere by chance). Real public names used on purpose (WORLD.md list): "
             "岩槻, 岩槻駅, 国道122号, 県道2号, 本町, さいたま市岩槻区本町 + 丁目, 時の鐘, 愛宕神社, 岩槻人形博物館.", "",
             "| Name | Note |", "|---|---|"]
    for n, note in sorted(INVENTED.items()):
        lines.append("| %s | %s |" % (n, note))
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def banners_only():
    """--banners: writes the words of BANNERS into the committed layout (the café step has changed it since; a full run would undo that)."""
    with open(OUT_JSON, encoding="utf-8") as f:
        layout = json.load(f)
    fr_banners(layout["props"])
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(layout, f, ensure_ascii=False, indent=1)
    return 0


def small_only():
    """--small: writes the pr_p4_* pieces of fill_small.py into the committed layout, for the same reason."""
    import fill_small
    with open(OUT_JSON, encoding="utf-8") as f:
        layout = json.load(f)
    fill_small.apply(layout["props"])
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(layout, f, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(banners_only() if "--banners" in sys.argv else small_only() if "--small" in sys.argv else main())
