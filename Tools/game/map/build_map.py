"""build_map.py - the map app's picture, walking graph and places (owner: phone, Design/PhaseC/PLAN.md C3 / C7, RP R4).

    /home/user/bpyvenv/bin/python Tools/game/map/build_map.py [--debug /tmp/walkgraph_debug.png]

Reads Assets/Iwatsuki/Layout/iwatsuki_layout.json (the one source of truth of the world, WORLD.md) and writes, deterministically:
  Assets/Game/Art/Map/map_day.png, map_night.png  the map picture (RP R4): 4 px per metre, north up, Japanese map conventions
                                                   (land #F1EEE8, buildings darker grey with outlines, Route 122 pale yellow with a
                                                   darker casing, other roads white with grey casing, railway grey with white dashes,
                                                   mound / park green, station grounds pale brown, a torii symbol for the shrine),
                                                   labels in Japanese (Noto Sans CJK JP, the same font the world signs use), a small
                                                   English gloss on the player's own places (Work, Home, Station; PLAN 1 #8).
  Assets/Game/Content/walkgraph.json               the walking graph for A* at run time (map transform, nodes, edges, road names) and
                                                   the railway line (the phone's dot while the player rides the train)
  Assets/Game/Content/places.json                  the map places (id, Japanese name, English name for the phone UI (C-52),
                                                   gloss, marker position, route target)

World-to-map transform (documented here, mirrored by Game.MapTransform in C#, tested by test_build_map.py and
Game.EditorTools.PhoneTests):
    px = (x - x0) * ppm          py = (z1 - z) * ppm          (pixels, origin at the TOP-LEFT of the PNG, y down)
    u  = (x - x0) / (x1 - x0)    v  = (z - z0) / (z1 - z0)    (Unity texture UV, origin bottom-left)
with x east and z north in metres (WORLD.md), ppm = 4, and (x0, z0, x1, z1) the map extent written to walkgraph.json "map".
The extent is the core bounds plus every place, with a 25 m margin, snapped to whole metres.

Walking graph (RP R4 "Route drawing"):
  * every road gives walk lines: a sidewalk line in the middle of each sidewalk (cost x1.0); a side without a sidewalk gives an
    "edge" line 0.6 m inside the carriageway (cost x1.5); a narrow lane (both sides without sidewalk, < 6 m) gives one
    centre line (cost x1.5);
  * walk lines are cut where they enter the carriageway of another main road (>= 5.5 m wide, not a lane) and where they cross a
    boundary (barriers, road works, the core edge), so a road can be crossed only on a crossing;
  * crossings: every zebra of a junction (cost x1.0), and at junctions without a zebra on a main road one straight crossing
    across that road through the junction (cost x1.5);
  * intersections of walk lines become nodes, loose ends within 2 m of another walk line are linked to it;
  * the way to the station (STATION_WAY): round the west end of the hoarding across P1's south leg and along the station road
    to the edge of the town where the walk to the station starts (GameAssembler.Rail StationEdge; DECISIONS FR-100);
  * the component that holds P0 is kept, straight chains of nodes are merged.
"""
import argparse
import heapq
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "Tools", "world", "layout"))
from geom import bdir, point_in_poly, rect_poly  # noqa: E402

LAYOUT = os.path.join(REPO, "Assets", "Iwatsuki", "Layout", "iwatsuki_layout.json")
BUSES = os.path.join(REPO, "Assets", "Iwatsuki", "Layout", "iwatsuki_buses.json")
ART = os.path.join(REPO, "Assets", "Game", "Art", "Map")
CONTENT = os.path.join(REPO, "Assets", "Game", "Content")
FONT_R = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
FONT_B = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
FONT_INDEX_JP = 0  # face 0 of the collection = Noto Sans CJK JP

PPM = 4            # pixels per metre (RP R4)
SS = 2             # supersampling of the shapes (labels are drawn at the final size)
MARGIN = 25.0      # metres around the core and the places

MAIN_ROAD_MIN_WIDTH = 5.5
EDGE_INSET = 0.6
COST_SIDEWALK, COST_ROAD, COST_ZEBRA, COST_CROSSING, COST_LINK = 1.0, 1.5, 1.0, 1.5, 1.0
LINK_RADIUS = 2.0
ZEBRA_SNAP = 4.0

# The open way round the west end of the P1 hoarding (bnd_p1_south, x -44..-32 at z -40) to the station edge (trigger centre
# (-58.4, -64)). The first point snaps to the west sidewalk of p1_south; the clearance (>= 0.8 m to every obstacle of the
# layout) is tested by test_build_map.py. DECISIONS FR-100.
STATION_WAY = [(-43.1, -37.5), (-45.9, -39.9), (-43.6, -44.0), (-43.9, -55.6), (-47.4, -59.0), (-56.5, -63.5)]

ROAD_NAMES_EN = {"route122": "Route 122", "pref2": "Pref. Road 2", "railway_road": "the railway road", "lane": "the lane",
                 "backdrop": "the side street"}

# ------------------------------------------------------------------ palettes (RP R4, Toyota / GSI conventions [S])
PALETTES = {
    "day": dict(land=(0xF1, 0xEE, 0xE8), bldg=(0xDB, 0xD6, 0xCE), bldg_core=(0xD3, 0xCD, 0xC4), bldg_line=(0xB4, 0xAD, 0xA2),
                r122=(0xFB, 0xE8, 0x9C), r122_case=(0xD8, 0xB4, 0x55), road=(0xFF, 0xFF, 0xFF), road_case=(0xC4, 0xBF, 0xB6),
                sidewalk=(0xEC, 0xE9, 0xE2), rail=(0x8E, 0x8E, 0x8E), rail_dash=(0xFF, 0xFF, 0xFF), green=(0xCF, 0xE3, 0xBF),
                green_line=(0xA9, 0xC8, 0x95), station=(0xE9, 0xDB, 0xC3), plaza=(0xE9, 0xE5, 0xDE), parking=(0xE4, 0xE3, 0xEA),
                plot=(0xDE, 0xE9, 0xCC), text=(0x3A, 0x38, 0x35), text_soft=(0x77, 0x72, 0x6A), halo=(0xF1, 0xEE, 0xE8),
                shrine=(0xC8, 0x3C, 0x2C), place=(0x2F, 0x2C, 0x29), gloss=(0x2D, 0x7F, 0xF9), shield=(0x2D, 0x5B, 0xB5),
                shield_pref=(0x3A, 0x8A, 0x55), district=(0xB9, 0xB2, 0xA6)),
    "night": dict(land=(0x22, 0x24, 0x29), bldg=(0x31, 0x34, 0x3B), bldg_core=(0x36, 0x39, 0x41), bldg_line=(0x45, 0x49, 0x52),
                  r122=(0x5C, 0x53, 0x36), r122_case=(0x73, 0x67, 0x40), road=(0x45, 0x48, 0x50), road_case=(0x2C, 0x2E, 0x34),
                  sidewalk=(0x3A, 0x3D, 0x44), rail=(0x6A, 0x6C, 0x72), rail_dash=(0x2A, 0x2C, 0x31), green=(0x2A, 0x38, 0x2D),
                  green_line=(0x35, 0x48, 0x39), station=(0x3B, 0x36, 0x2E), plaza=(0x2E, 0x30, 0x36), parking=(0x2C, 0x2E, 0x36),
                  plot=(0x2B, 0x33, 0x2A), text=(0xD2, 0xD5, 0xDB), text_soft=(0x9A, 0x9E, 0xA6), halo=(0x22, 0x24, 0x29),
                  shrine=(0xD8, 0x6A, 0x58), place=(0xE6, 0xE8, 0xEC), gloss=(0x6F, 0xA8, 0xFF), shield=(0x3E, 0x6C, 0xC8),
                  shield_pref=(0x4A, 0x96, 0x66), district=(0x4C, 0x50, 0x58)),
}
LOT_KEY = {"coin_parking": "parking", "car_park": "parking", "plaza": "plaza", "vegetable_plot": "plot", "garden": "green",
           "empty_lot": "plaza", "railway_land": None, "building": None}


# ------------------------------------------------------------------ transform
class MapTransform:
    """World (x east, z north, metres) <-> map pixels (top-left origin) and texture UV (bottom-left origin)."""

    def __init__(self, x0, z0, x1, z1, ppm=PPM):
        self.x0, self.z0, self.x1, self.z1, self.ppm = float(x0), float(z0), float(x1), float(z1), int(ppm)
        self.width = int(round((self.x1 - self.x0) * self.ppm))
        self.height = int(round((self.z1 - self.z0) * self.ppm))

    def to_px(self, p, k=1):
        return ((p[0] - self.x0) * self.ppm * k, (self.z1 - p[1]) * self.ppm * k)

    def to_world(self, px):
        return (px[0] / self.ppm + self.x0, self.z1 - px[1] / self.ppm)

    def to_uv(self, p):
        return ((p[0] - self.x0) / (self.x1 - self.x0), (p[1] - self.z0) / (self.z1 - self.z0))

    def pts(self, arr, k=1):
        return [self.to_px(p, k) for p in arr]

    def as_json(self):
        return {"x0": self.x0, "z0": self.z0, "x1": self.x1, "z1": self.z1, "ppm": self.ppm, "width": self.width,
                "height": self.height, "day": "Art/Map/map_day.png", "night": "Art/Map/map_night.png",
                "formula": "px = (x - x0) * ppm, py = (z1 - z) * ppm (top-left origin); u = (x - x0) / (x1 - x0), v = (z - z0) / (z1 - z0)"}


# ------------------------------------------------------------------ geometry helpers
def offset_line(line, off):
    """Offset a polyline; positive = to the RIGHT of the direction of travel (draw_map.py convention)."""
    line = np.asarray(line, float)
    out = []
    for i in range(len(line)):
        if i == 0:
            t = line[1] - line[0]
        elif i == len(line) - 1:
            t = line[-1] - line[-2]
        else:
            a = line[i] - line[i - 1]
            b = line[i + 1] - line[i]
            a /= np.linalg.norm(a) + 1e-12
            b /= np.linalg.norm(b) + 1e-12
            t = a + b
            # mitre: keep the offset distance true on both legs
            n_a = np.array([a[1], -a[0]])
            tt = t / (np.linalg.norm(t) + 1e-12)
            n = np.array([tt[1], -tt[0]])
            k = 1.0 / max(0.3, float(n @ n_a))
            out.append(line[i] + n * off * k)
            continue
        t = t / (np.linalg.norm(t) + 1e-12)
        out.append(line[i] + np.array([t[1], -t[0]]) * off)
    return np.array(out)


def seg_point_dist(p, a, b):
    ab = b - a
    t = float(np.clip(((p - a) @ ab) / max(ab @ ab, 1e-12), 0.0, 1.0))
    q = a + ab * t
    return float(np.linalg.norm(p - q)), t, q


def poly_dist(p, line):
    best = (1e18, 0, 0.0, None)
    for i in range(len(line) - 1):
        d, t, q = seg_point_dist(p, line[i], line[i + 1])
        if d < best[0]:
            best = (d, i, t, q)
    return best


def seg_intersect(p1, p2, p3, p4):
    """Proper intersection of segments p1p2 and p3p4: (t, u) parameters or None."""
    d1 = p2 - p1
    d2 = p4 - p3
    den = d1[0] * d2[1] - d1[1] * d2[0]
    if abs(den) < 1e-12:
        return None
    w = p3 - p1
    t = (w[0] * d2[1] - w[1] * d2[0]) / den
    u = (w[0] * d1[1] - w[1] * d1[0]) / den
    if -1e-9 <= t <= 1 + 1e-9 and -1e-9 <= u <= 1 + 1e-9:
        return t, u
    return None


def densify(line, step):
    out = [np.asarray(line[0], float)]
    for i in range(len(line) - 1):
        a, b = np.asarray(line[i], float), np.asarray(line[i + 1], float)
        n = max(1, int(math.ceil(np.linalg.norm(b - a) / step)))
        for k in range(1, n + 1):
            out.append(a + (b - a) * (k / n))
    return np.array(out)


def rdp(pts, eps):
    if len(pts) < 3:
        return pts
    a, b = pts[0], pts[-1]
    dmax, idx = -1.0, 0
    for i in range(1, len(pts) - 1):
        d = seg_point_dist(pts[i], a, b)[0]
        if d > dmax:
            dmax, idx = d, i
    if dmax > eps:
        left = rdp(pts[: idx + 1], eps)
        right = rdp(pts[idx:], eps)
        return np.vstack([left[:-1], right])
    return np.array([a, b])


def r2(v):
    return [round(float(v[0]), 2), round(float(v[1]), 2)]


# ------------------------------------------------------------------ extent and places
def cafe_entrance(L):
    """Café よたか珈琲店 (CAFE_DESIGN.md §2): building b_cafe_yotaka (12 m front x 14 m deep, front bearing 145, written into the
    layout by Tools/world/cafe/cafe_layout.py), entrance lobby at local x 10.2-12.0 of the front (x = 0 at the NE end, rising
    towards the SW end at the junction). Falls back to the old doll-shop lot. Returns (route target on the pavement, marker)."""
    b = next((b for b in L["buildings"] if b["id"] == "b_cafe_yotaka"), None)
    grow = 0.0
    if b is None:
        b = next(b for b in L["buildings"] if b["id"] == "b_pref2_dollshop")
        grow = 1.0
    c = np.array(b["center"], float)
    w, d = b["size"]
    f = bdir(b["facing"])
    r = bdir(b["facing"] + 90.0)  # to the right when facing out = towards the SW end (the junction)
    front_mid = c + f * d / 2
    door = front_mid + r * (w / 2 + grow - 0.9)
    return door + f * 2.0, c


def places_of(L):
    """The map places (PLAN C7, Shift 0 placeholder). Japanese names are real public names (WORLD.md W§5a) or the invented ones
    of the layout / café design; `name_en` = the name the phone shows in its destination list and card (DECISIONS C-52; the
    picture keeps the Japanese labels); `gloss` = small English label on the player's own places (PLAN 1 #8)."""
    pts = L["points"]
    B = {b["id"]: b for b in L["buildings"]}
    lots = {l["id"]: l for l in L["lots"]}
    door, cafe_c = cafe_entrance(L)
    store = B["b_p3_store"]
    store_front = np.array(store["center"]) + bdir(store["facing"]) * (store["size"][1] / 2 + 2.0)
    home_c = np.mean(np.array(lots["lot_hiraya_reserved"]["outline"]), axis=0)
    shrine = L["mound"]["shrine"]
    museum = B["b_museum_p10"]
    plaza = next(s for s in L["spawns"] if s["id"] == "plaza")
    works_ne = next(b for b in L["boundaries"] if b["id"] == "bnd_pref2_ne")
    st = B["b_station_p12"]
    return [
        dict(id="cafe", name_ja="よたか珈琲店", name_en="Yotaka Coffee", gloss="Work", symbol="cafe", pos=r2(cafe_c), routeTo=r2(door), routable=True,
             note="the café on the NE corner of P7 (CAFE_DESIGN.md §2), entrance on Pref. Road 2"),
        dict(id="home", name_ja="", name_en="", gloss="Home", symbol="home", pos=r2(home_c), routeTo=r2(home_c), routable=True,
             note="reserved lot lot_hiraya_reserved (W§9 player house candidate); no building yet"),
        dict(id="station", name_ja="岩槻駅", name_en="Iwatsuki Station", gloss="Station", symbol="station", pos=r2(st["center"]),
             routeTo=r2(STATION_WAY[-1]), routable=True,
             note="P12, outside the playable core; the route goes past the hoarding of P1's south leg to the station edge, where the walk to the station starts (STATION_WAY)"),
        dict(id="shrine", name_ja="愛宕神社", name_en="Atago Shrine", gloss="", symbol="shrine", pos=r2(shrine["pos"]), routeTo=r2(shrine["stairs_from"]),
             routable=True, note="on the Atago mound, stairs from the lane side"),
        dict(id="museum", name_ja="岩槻人形博物館", name_en="Iwatsuki Ningyo Museum", gloss="", symbol="museum", pos=r2(museum["center"]),
             routeTo=r2([plaza["pos"][0], plaza["pos"][2]]), routable=True, note="P10; the route ends on its forecourt P8"),
        dict(id="bell", name_ja="時の鐘", name_en="Toki no Kane Bell Tower", gloss="", symbol="bell", pos=r2(B["b_bell_tower"]["center"]),
             routeTo=r2(np.mean(np.array(works_ne["polyline"]), axis=0) + np.array([-3.0, -2.0])), routable=False,
             note="P11, outside the playable core; Pref. Road 2 north-east is closed by road works (bnd_pref2_ne)"),
        dict(id="konbini", name_ja="ともしびマート", name_en="Tomoshibi Mart", gloss="", symbol="store", pos=r2(store["center"]), routeTo=r2(store_front),
             routable=True, note="invented convenience store of the layout (P3)"),
    ] + bus_places()


def bus_places():
    """Community-bus stops (transit owner, Design/Transit/BUILD_PROMPT.md B1): one place per stop between its two poles, routed to
    the pole where a bus can be boarded: at the last stop of a direction inside the town everyone gets off (`last_core_stop` of
    iwatsuki_buses.json, DECISIONS FR-101). Poles from iwatsuki_transit.json."""
    p = os.path.join(REPO, "Assets", "Iwatsuki", "Layout", "iwatsuki_transit.json")
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8") as f:
        T = json.load(f)
    with open(BUSES, encoding="utf-8") as f:
        last = json.load(f)["last_core_stop"]
    out = []
    for s in T["stops"]:
        poles = [q for q in T["poles"] if q["stop"] == s["id"]]
        c = np.mean(np.array([[q["pos"][0], q["pos"][2]] for q in poles]), axis=0)
        r = next((q for q in poles if last[q["dir"]] != s["id"]), poles[0])
        en = {"museum": "Ningyo Museum bus stop", "honcho3": "Honcho 3-chome bus stop"}.get(s["id"], s["id"] + " bus stop")
        out.append(dict(id="bus_" + s["id"], name_ja=s["name_ja"], name_en=en, gloss="Bus stop", symbol="bus", pos=r2(c),
                        routeTo=r2([r["pos"][0], r["pos"][2]]), routable=True,
                        note="community bus stop No.%d (weekdays only); poles in iwatsuki_transit.json" % s["no"]))
    return out


def extent_of(L, places):
    c = L["bounds"]["core"]
    xs = [c[0], c[2]] + [p["pos"][0] for p in places]
    zs = [c[1], c[3]] + [p["pos"][1] for p in places]
    return (math.floor(min(xs) - MARGIN), math.floor(min(zs) - MARGIN), math.ceil(max(xs) + MARGIN), math.ceil(max(zs) + MARGIN))


# ------------------------------------------------------------------ walking graph
def is_main(r):
    return r["width"] >= MAIN_ROAD_MIN_WIDTH and r["kind"] != "lane"


def walk_lines(L):
    lines = []
    for r in L["roads"]:
        pl = np.array(r["polyline"], float)
        hw = r["width"] / 2
        swl, swr = r.get("sidewalk_left"), r.get("sidewalk_right")
        if not swl and not swr and r["width"] < 6.0:
            lines.append(dict(road=r["id"], kind="centre", cost=COST_ROAD, pts=pl))
            continue
        for sw, sign in ((swl, -1.0), (swr, 1.0)):
            if sw:
                lines.append(dict(road=r["id"], kind="sidewalk", cost=COST_SIDEWALK, pts=offset_line(pl, sign * (hw + sw["width"] / 2))))
            else:
                lines.append(dict(road=r["id"], kind="edge", cost=COST_ROAD, pts=offset_line(pl, sign * (hw - EDGE_INSET))))
    return lines


def barrier_segments(L):
    segs = []
    for b in L["boundaries"]:
        pl = np.array(b["polyline"], float)
        if b["id"] == "bnd_core":
            pl = np.vstack([pl, pl[:1]])
        for i in range(len(pl) - 1):
            segs.append((pl[i], pl[i + 1]))
    return segs


def cut_pieces(L, line, mains, barriers, core_poly):
    pts = densify(line["pts"], 0.5)
    keep = []
    for p in pts:
        ok = point_in_poly(p, core_poly)
        if ok:
            for r in mains:
                if r["id"] == line["road"]:
                    continue
                if poly_dist(p, r["_pl"])[0] < r["width"] / 2 - 0.05:
                    ok = False
                    break
        keep.append(ok)
    pieces, cur = [], []
    for i, p in enumerate(pts):
        if not keep[i]:
            if len(cur) >= 2:
                pieces.append(np.array(cur))
            cur = []
            continue
        if cur:
            a = np.array(cur[-1])
            if any(seg_intersect(a, p, b0, b1) for b0, b1 in barriers):
                if len(cur) >= 2:
                    pieces.append(np.array(cur))
                cur = []
        cur.append(p)
    if len(cur) >= 2:
        pieces.append(np.array(cur))
    return [rdp(pc, 0.03) for pc in pieces if np.linalg.norm(pc[-1] - pc[0]) > 0.4]


class Graph:
    def __init__(self):
        self.nodes = []
        self.index = {}
        self.edges = {}

    def node(self, p):
        key = (round(float(p[0]) / 0.05), round(float(p[1]) / 0.05))
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                k = (key[0] + dx, key[1] + dz)
                if k in self.index:
                    return self.index[k]
        self.index[key] = len(self.nodes)
        self.nodes.append(np.array([float(p[0]), float(p[1])]))
        return self.index[key]

    def edge(self, a, b, cost, kind, road):
        if a == b:
            return
        k = (min(a, b), max(a, b))
        length = float(np.linalg.norm(self.nodes[a] - self.nodes[b]))
        if length < 1e-3:
            return
        old = self.edges.get(k)
        if old is None or old["cost"] * old["len"] > cost * length:
            self.edges[k] = dict(a=k[0], b=k[1], len=length, cost=cost, kind=kind, road=road)


def build_graph(L):
    mains = [r for r in L["roads"] if is_main(r)]
    for r in L["roads"]:
        r["_pl"] = np.array(r["polyline"], float)
    barriers = barrier_segments(L)
    core_poly = [tuple(p) for p in L["meta"]["core_polygon"]]
    pieces = []  # dict(road, kind, cost, pts, extra=[(seg_index, t, point)])
    for ln in walk_lines(L):
        for pc in cut_pieces(L, ln, mains, barriers, core_poly):
            pieces.append(dict(road=ln["road"], kind=ln["kind"], cost=ln["cost"], pts=pc, extra=[]))

    # intersections between pieces
    for i in range(len(pieces)):
        for j in range(i + 1, len(pieces)):
            A, B = pieces[i]["pts"], pieces[j]["pts"]
            for s in range(len(A) - 1):
                for u in range(len(B) - 1):
                    hit = seg_intersect(A[s], A[s + 1], B[u], B[u + 1])
                    if hit:
                        q = A[s] + (A[s + 1] - A[s]) * hit[0]
                        pieces[i]["extra"].append((s, hit[0], q))
                        pieces[j]["extra"].append((u, hit[1], q))

    links = []  # (point a, point b, cost, kind, road)

    def nearest_on_pieces(p, exclude, radius):
        best = None
        for k, pc in enumerate(pieces):
            if k == exclude:
                continue
            d, s, t, q = poly_dist(p, pc["pts"])
            if d <= radius and (best is None or d < best[0]):
                best = (d, k, s, t, q)
        return best

    # loose ends: link to the nearest other walk line within LINK_RADIUS
    for i, pc in enumerate(pieces):
        for end in (pc["pts"][0], pc["pts"][-1]):
            near = nearest_on_pieces(end, i, LINK_RADIUS)
            if near is None:
                continue
            d, k, s, t, q = near
            if any(seg_intersect(end, q, b0, b1) for b0, b1 in barriers):
                continue  # never link across a barrier (road works, closed crossing, the core edge)
            pieces[k]["extra"].append((s, t, q))
            if d < 0.05:
                continue
            links.append((end, q, COST_LINK, "link", pc["road"]))

    # zebras (RP R4: crossings only at zebras or junctions)
    zebra_roads = set()
    for j in L["junctions"]:
        for z in j.get("zebras", []):
            zebra_roads.add((j["id"], z["road"]))
            ends = []
            for p in (np.array(z["a"], float), np.array(z["b"], float)):
                near = nearest_on_pieces(p, -1, ZEBRA_SNAP)
                if near is None:
                    break
                d, k, s, t, q = near
                pieces[k]["extra"].append((s, t, q))
                ends.append(q)
            if len(ends) == 2:
                links.append((ends[0], ends[1], COST_ZEBRA, "zebra", z["road"]))

    # junction crossings over main roads without a zebra there
    roads = {r["id"]: r for r in L["roads"]}
    for j in L["junctions"]:
        jp = np.array(j["pos"], float)
        for rid in j["roads"]:
            r = roads[rid]
            if not is_main(r) or (j["id"], rid) in zebra_roads:
                continue
            d, s, t, q = poly_dist(jp, r["_pl"])
            tang = r["_pl"][s + 1] - r["_pl"][s]
            tang /= np.linalg.norm(tang)
            n = np.array([tang[1], -tang[0]])
            reach = r["width"] / 2 + 6.0
            a, b = q - n * reach, q + n * reach
            sides = {1: None, -1: None}
            for k, pc in enumerate(pieces):
                if pc["road"] != rid:
                    continue
                P = pc["pts"]
                for u in range(len(P) - 1):
                    hit = seg_intersect(a, b, P[u], P[u + 1])
                    if hit:
                        side = 1 if hit[0] > 0.5 else -1
                        dist = abs(hit[0] - 0.5)
                        pt = P[u] + (P[u + 1] - P[u]) * hit[1]
                        if sides[side] is None or dist < sides[side][0]:
                            sides[side] = (dist, k, u, hit[1], pt)
            if sides[1] and sides[-1]:
                for sd in (1, -1):
                    _, k, u, tt, pt = sides[sd]
                    pieces[k]["extra"].append((u, tt, pt))
                links.append((sides[-1][4], sides[1][4], COST_CROSSING, "crossing", rid))

    # the way to the station (the graph ends at the hoarding otherwise)
    way = [np.array(p, float) for p in STATION_WAY]
    near = nearest_on_pieces(way[0], -1, LINK_RADIUS)
    if near is None or pieces[near[1]]["road"] != "p1_south":
        raise SystemExit("STATION_WAY does not start on the sidewalk of p1_south: the layout changed, set the points again")
    _, k, s, t, q = near
    pieces[k]["extra"].append((s, t, q))
    way[0] = q
    for a, b in zip(way, way[1:]):
        if any(seg_intersect(a, b, b0, b1) for b0, b1 in barriers):
            raise SystemExit("STATION_WAY crosses a barrier at %s: the layout changed, set the points again" % r2(b))
        links.append((a, b, COST_SIDEWALK, "sidewalk", "bd_station"))

    # assemble
    G = Graph()
    for pc in pieces:
        P = pc["pts"]
        seq = []
        for s in range(len(P)):
            seq.append((s, 0.0, P[s]))
        for (s, t, q) in pc["extra"]:
            seq.append((s, t, q))
        seq.sort(key=lambda e: (e[0], e[1]))
        ids = []
        for _, _, q in seq:
            n = G.node(q)
            if not ids or ids[-1] != n:
                ids.append(n)
        for a, b in zip(ids, ids[1:]):
            G.edge(a, b, pc["cost"], pc["kind"], pc["road"])
    for a, b, cost, kind, road in links:
        G.edge(G.node(a), G.node(b), cost, kind, road)

    # keep the component of P0
    adj = {i: [] for i in range(len(G.nodes))}
    for e in G.edges.values():
        adj[e["a"]].append(e["b"])
        adj[e["b"]].append(e["a"])
    p0 = np.array(L["points"]["P0"], float)
    start = min(range(len(G.nodes)), key=lambda i: np.linalg.norm(G.nodes[i] - p0))
    seen, stack = {start}, [start]
    while stack:
        v = stack.pop()
        for w in adj[v]:
            if w not in seen:
                seen.add(w)
                stack.append(w)
    edges = [e for e in G.edges.values() if e["a"] in seen and e["b"] in seen]
    # merge straight chains (degree 2, same attributes, turn < 2 degrees)
    edges = merge_chains(G.nodes, edges)
    used = sorted({e["a"] for e in edges} | {e["b"] for e in edges})
    remap = {old: new for new, old in enumerate(used)}
    nodes = [r2(G.nodes[i]) for i in used]
    out_edges = []
    for e in sorted(edges, key=lambda e: (min(remap[e["a"]], remap[e["b"]]), max(remap[e["a"]], remap[e["b"]]))):
        a, b = remap[e["a"]], remap[e["b"]]
        if a > b:
            a, b = b, a
        length = float(np.linalg.norm(np.array(nodes[a]) - np.array(nodes[b])))
        out_edges.append(dict(a=a, b=b, len=round(length, 2), cost=e["cost"], kind=e["kind"], road=e["road"]))
    return nodes, out_edges


def merge_chains(nodes, edges):
    changed = True
    edges = list(edges)
    while changed:
        changed = False
        inc = {}
        for idx, e in enumerate(edges):
            inc.setdefault(e["a"], []).append(idx)
            inc.setdefault(e["b"], []).append(idx)
        for v, lst in sorted(inc.items()):
            if len(lst) != 2:
                continue
            e1, e2 = edges[lst[0]], edges[lst[1]]
            if (e1["kind"], e1["cost"], e1["road"]) != (e2["kind"], e2["cost"], e2["road"]):
                continue
            a = e1["a"] if e1["b"] == v else e1["b"]
            b = e2["a"] if e2["b"] == v else e2["b"]
            if a == b:
                continue
            d1 = nodes[v] - nodes[a]
            d2 = nodes[b] - nodes[v]
            cosang = float(d1 @ d2 / (np.linalg.norm(d1) * np.linalg.norm(d2) + 1e-12))
            if cosang < math.cos(math.radians(2.0)):
                continue
            new = dict(a=a, b=b, len=float(np.linalg.norm(nodes[a] - nodes[b])), cost=e1["cost"], kind=e1["kind"], road=e1["road"])
            edges = [e for k, e in enumerate(edges) if k not in lst] + [new]
            changed = True
            break
    return edges


# ------------------------------------------------------------------ A* (reference for the C# version, used by the tests)
def snap(nodes, edges, p):
    best = None
    P = np.array(p, float)
    for k, e in enumerate(edges):
        a, b = np.array(nodes[e["a"]]), np.array(nodes[e["b"]])
        d, t, q = seg_point_dist(P, a, b)
        if best is None or d < best[0]:
            best = (d, k, t, q)
    return best


def astar(nodes, edges, start, goal):
    """Route between two world points: both snapped to the nearest edge; returns (polyline, walked metres)."""
    s = snap(nodes, edges, start)
    g = snap(nodes, edges, goal)
    n = len(nodes)
    adj = {}
    for k, e in enumerate(edges):
        adj.setdefault(e["a"], []).append((e["b"], e["len"] * e["cost"], e["len"]))
        adj.setdefault(e["b"], []).append((e["a"], e["len"] * e["cost"], e["len"]))
    S, T = n, n + 1
    pos = {i: np.array(nodes[i]) for i in range(n)}
    pos[S], pos[T] = s[3], g[3]
    es, eg = edges[s[1]], edges[g[1]]

    def nb(v):
        out = list(adj.get(v, []))
        if v == S:
            for w, frac in ((es["a"], s[2]), (es["b"], 1 - s[2])):
                out.append((w, es["len"] * frac * es["cost"], es["len"] * frac))
            if s[1] == g[1]:
                dd = abs(s[2] - g[2]) * es["len"]
                out.append((T, dd * es["cost"], dd))
        for w, frac in ((eg["a"], g[2]), (eg["b"], 1 - g[2])):
            if v == w:
                out.append((T, eg["len"] * frac * eg["cost"], eg["len"] * frac))
        return out

    openq = [(0.0, 0.0, S)]
    best = {S: 0.0}
    prev = {}
    while openq:
        f, cost, v = heapq.heappop(openq)
        if v == T:
            break
        if cost > best.get(v, 1e18) + 1e-9:
            continue
        for w, c, _ in nb(v):
            nc = cost + c
            if nc < best.get(w, 1e18) - 1e-9:
                best[w] = nc
                prev[w] = v
                heapq.heappush(openq, (nc + float(np.linalg.norm(pos[w] - pos[T])), nc, w))
    path = [T]
    while path[-1] != S:
        path.append(prev[path[-1]])
    path.reverse()
    poly = [pos[v] for v in path]
    length = sum(float(np.linalg.norm(poly[i + 1] - poly[i])) for i in range(len(poly) - 1))
    return poly, length


# ------------------------------------------------------------------ drawing
def font(size, bold=False):
    return ImageFont.truetype(FONT_B if bold else FONT_R, size, index=FONT_INDEX_JP)


def draw_shapes(L, M, pal):
    k = SS
    img = Image.new("RGB", (M.width * k, M.height * k), pal["land"])
    d = ImageDraw.Draw(img)
    s = M.ppm * k  # pixels per metre at the supersampled size
    # station grounds (pale brown): the station building and the railway land around it
    st = next(b for b in L["buildings"] if b["id"] == "b_station_p12")
    d.polygon(M.pts(rect_poly(st["center"], (st["size"][0] + 40, st["size"][1] + 34), st["facing"]), k), fill=pal["station"])
    # lots
    for lot in L["lots"]:
        key = LOT_KEY.get(lot["use"])
        if key:
            d.polygon(M.pts(lot["outline"], k), fill=pal[key])
    # mound (green, park convention)
    m = L["mound"]
    d.polygon(M.pts(m["outline"], k), fill=pal["green"], outline=pal["green_line"])
    # roads: casings, sidewalks, fills (all casings first so junctions merge)
    jpos = [np.array(j["pos"], float) for j in L["junctions"]]

    r_cap = 8.0

    def wline(pl, width_m, col):
        w = max(1, int(round(width_m * s)))
        d.line(M.pts(pl, k), fill=col, width=w, joint="curve")
        for p in (pl[0], pl[-1]):
            if any(np.linalg.norm(p - jp) < r_cap for jp in jpos):
                continue  # no round cap where the road ends in a junction (the other road covers it)
            q = M.to_px(p, k)
            rr = w / 2.0
            d.ellipse([q[0] - rr, q[1] - rr, q[0] + rr, q[1] + rr], fill=col)
    roads = L["roads"]
    order = sorted(roads, key=lambda r: (r["kind"] == "route122", r["width"]))
    # a road that ends in a junction where another road passes straight through stops at that road's edge (T-junction at P7:
    # Pref. Road 2 runs on, Route 122 ends at its kerb), so the through road reads as continuous
    byid = {r["id"]: r for r in roads}
    draw_pl = {}
    for r in roads:
        pl = np.array(r["polyline"], float)
        for end in (0, -1):
            for j in L["junctions"]:
                if np.linalg.norm(pl[end] - np.array(j["pos"])) > 1.0:
                    continue
                for oid in j["roads"]:
                    o = byid.get(oid)
                    if o is None or oid == r["id"]:
                        continue
                    op = np.array(o["polyline"], float)
                    if min(np.linalg.norm(op[0] - pl[end]), np.linalg.norm(op[-1] - pl[end])) > 1.0:
                        nxt = pl[1] if end == 0 else pl[-2]
                        u = (nxt - pl[end]) / np.linalg.norm(nxt - pl[end])
                        pl[end] = pl[end] + u * (o["width"] / 2)
        draw_pl[r["id"]] = pl
    for r in order:
        pl = draw_pl[r["id"]]
        full = r["width"] + sum((r.get(sk) or {}).get("width", 0.0) for sk in ("sidewalk_left", "sidewalk_right"))
        wline(pl, full + 1.4, pal["r122_case"] if r["kind"] == "route122" else pal["road_case"])
    for r in order:
        pl = draw_pl[r["id"]]
        hw = r["width"] / 2
        for key, sg in (("sidewalk_left", -1), ("sidewalk_right", 1)):
            sw = r.get(key)
            if sw:
                d.line(M.pts(offset_line(pl, sg * (hw + sw["width"] / 2)), k), fill=pal["sidewalk"],
                       width=max(1, int(round(sw["width"] * s))), joint="curve")
    for r in order:
        pl = draw_pl[r["id"]]
        wline(pl, r["width"], pal["r122"] if r["kind"] == "route122" else pal["road"])
    # roads that run straight through a junction where Route 122 ends are drawn again on top (sidewalks, fill)
    for r in roads:
        pl = np.array(r["polyline"], float)
        over = False
        for j in L["junctions"]:
            jp = np.array(j["pos"], float)
            if r["id"] not in j["roads"] or min(np.linalg.norm(pl[0] - jp), np.linalg.norm(pl[-1] - jp)) < 1.0:
                continue
            if any(byid[o]["kind"] == "route122" for o in j["roads"] if o != r["id"]):
                over = True
        if not over or r["kind"] == "route122":
            continue
        hw = r["width"] / 2
        for key, sg in (("sidewalk_left", -1), ("sidewalk_right", 1)):
            sw = r.get(key)
            if sw:
                d.line(M.pts(offset_line(pl, sg * (hw + sw["width"] / 2)), k), fill=pal["sidewalk"],
                       width=max(1, int(round(sw["width"] * s))), joint="curve")
        d.line(M.pts(pl, k), fill=pal["road"], width=max(1, int(round(r["width"] * s))), joint="curve")
    # buildings (darker grey with outlines; the core a shade darker)
    for b in L["buildings"]:
        if b["type"] == "canopy":
            continue
        poly = rect_poly(b["center"], b["size"], b["facing"])
        col = pal["bldg_core"] if b["zone"] == "core" else pal["bldg"]
        d.polygon(M.pts(poly, k), fill=col, outline=pal["bldg_line"], width=max(1, k))
    # railway: grey band with white dashes (private line, consumer-map style, RP R4)
    rl = np.array(L["railway"]["polyline"], float)
    d.line(M.pts(rl, k), fill=pal["rail"], width=int(round(2.6 * s)))
    a, b = rl[0], rl[-1]
    L_ = float(np.linalg.norm(b - a))
    u = (b - a) / L_
    dash, gap = 12.0, 12.0
    t = 0.0
    while t < L_:
        p0, p1 = a + u * t, a + u * min(L_, t + dash)
        d.line([M.to_px(p0, k), M.to_px(p1, k)], fill=pal["rail_dash"], width=max(1, int(round(1.2 * s))))
        t += dash + gap
    return img.resize((M.width, M.height), Image.LANCZOS)


class Labels:
    def __init__(self, img, pal):
        self.img = img
        self.d = ImageDraw.Draw(img)
        self.pal = pal
        self.boxes = []

    def free(self, box):
        for b in self.boxes:
            if not (box[2] < b[0] or box[0] > b[2] or box[3] < b[1] or box[1] > b[3]):
                return False
        return True

    def text(self, xy, txt, fnt, fill, anchor="mm", halo=2, force=False):
        box = self.d.textbbox(xy, txt, font=fnt, anchor=anchor)
        box = (box[0] - 2, box[1] - 2, box[2] + 2, box[3] + 2)
        if not force and not self.free(box):
            return False
        if halo:
            self.d.text(xy, txt, font=fnt, fill=fill, anchor=anchor, stroke_width=halo, stroke_fill=self.pal["halo"])
        else:
            self.d.text(xy, txt, font=fnt, fill=fill, anchor=anchor)
        self.boxes.append(box)
        return True

    def rotated(self, xy, txt, fnt, fill, angle_deg):
        tmp = Image.new("RGBA", (600, 120), (0, 0, 0, 0))
        td = ImageDraw.Draw(tmp)
        td.text((300, 60), txt, font=fnt, fill=fill + (255,), anchor="mm", stroke_width=3, stroke_fill=self.pal["halo"] + (255,))
        tmp = tmp.rotate(angle_deg, resample=Image.BICUBIC, expand=False)
        bb = tmp.getbbox()
        if bb is None:
            return
        tmp = tmp.crop(bb)
        x, y = int(xy[0] - tmp.width / 2), int(xy[1] - tmp.height / 2)
        box = (x, y, x + tmp.width, y + tmp.height)
        if not self.free(box):
            return
        self.img.paste(tmp, (x, y), tmp)
        self.boxes.append(box)


def draw_torii(d, c, size, col):
    x, y = c
    s = size
    d.line([(x - s * 0.62, y - s * 0.55), (x + s * 0.62, y - s * 0.55)], fill=col, width=max(2, int(s * 0.18)))
    d.line([(x - s * 0.45, y - s * 0.25), (x + s * 0.45, y - s * 0.25)], fill=col, width=max(1, int(s * 0.12)))
    d.line([(x - s * 0.32, y - s * 0.55), (x - s * 0.38, y + s * 0.6)], fill=col, width=max(1, int(s * 0.14)))
    d.line([(x + s * 0.32, y - s * 0.55), (x + s * 0.38, y + s * 0.6)], fill=col, width=max(1, int(s * 0.14)))


def draw_labels(L, M, img, pal, places):
    lab = Labels(img, pal)
    d = lab.d
    f_place = font(22, True)
    f_gloss = font(15, True)
    f_road = font(17, True)
    f_shop = font(13)
    f_district = font(46, True)
    # places first (they win every overlap)
    for p in places:
        q = M.to_px(p["pos"])
        if p["symbol"] == "shrine":
            draw_torii(d, (q[0], q[1] - 2), 18, pal["shrine"])
            lab.boxes.append((q[0] - 14, q[1] - 14, q[0] + 14, q[1] + 14))
            lab.text((q[0], q[1] + 24), p["name_ja"], f_place, pal["place"], force=True)
        elif p["symbol"] == "station":
            box = d.textbbox((q[0], q[1]), p["name_ja"], font=f_place, anchor="mm")
            d.rectangle([box[0] - 8, box[1] - 6, box[2] + 8, box[3] + 6], fill=pal["halo"], outline=pal["place"], width=2)
            lab.text((q[0], q[1]), p["name_ja"], f_place, pal["place"], halo=0, force=True)
            lab.text((q[0], q[1] + 28), p["gloss"], f_gloss, pal["gloss"], force=True)
        elif p["symbol"] == "bus":
            # bus stop: small teal rounded square with a white bus front (own glyph); the stop name is placed like a shop label
            rr = 8
            d.rounded_rectangle([q[0] - rr, q[1] - rr, q[0] + rr, q[1] + rr], radius=3, fill=(0, 116, 108), outline=pal["halo"], width=2)
            d.rectangle([q[0] - 4, q[1] - 5, q[0] + 4, q[1] + 2], fill=(255, 255, 255))
            d.rectangle([q[0] - 3, q[1] - 4, q[0] + 3, q[1] - 1], fill=(0, 116, 108))
            d.rectangle([q[0] - 4, q[1] + 3, q[0] - 2, q[1] + 5], fill=(255, 255, 255))
            d.rectangle([q[0] + 2, q[1] + 3, q[0] + 4, q[1] + 5], fill=(255, 255, 255))
            lab.boxes.append((q[0] - rr, q[1] - rr, q[0] + rr, q[1] + rr))
            lab.text((q[0], q[1] + 20), p["name_ja"], f_shop, pal["place"])
        elif p["symbol"] == "home":
            rr = 7
            d.ellipse([q[0] - rr, q[1] - rr, q[0] + rr, q[1] + rr], fill=pal["gloss"], outline=pal["halo"], width=2)
            lab.text((q[0], q[1] + 20), p["gloss"], f_gloss, pal["gloss"], force=True)
        else:
            rr = 6
            col = pal["gloss"] if p["gloss"] else pal["place"]
            d.ellipse([q[0] - rr, q[1] - rr, q[0] + rr, q[1] + rr], fill=col, outline=pal["halo"], width=2)
            lab.text((q[0], q[1] - 22), p["name_ja"], f_place, pal["place"], force=True)
            if p["gloss"]:
                lab.text((q[0], q[1] + 18), p["gloss"], f_gloss, pal["gloss"], force=True)
    # road names along the main roads, route shields (GSI: national route number in an inverted shield, prefectural in a hexagon)
    for r in L["roads"]:
        if not r["name_ja"] or r.get("zone") == "backdrop":
            continue
        pl = np.array(r["polyline"], float)
        segs = [(float(np.linalg.norm(pl[i + 1] - pl[i])), i) for i in range(len(pl) - 1)]
        length, i = max(segs)
        if length < 60:
            continue
        for frac in (0.3, 0.72):
            p = pl[i] + (pl[i + 1] - pl[i]) * frac
            v = pl[i + 1] - pl[i]
            ang = math.degrees(math.atan2(v[1], v[0]))
            if ang > 90:
                ang -= 180
            if ang < -90:
                ang += 180
            lab.rotated(M.to_px(p), r["name_ja"], f_road, pal["text"], ang)
        p = pl[i] + (pl[i + 1] - pl[i]) * 0.5
        q = M.to_px(p)
        num = "122" if r["kind"] == "route122" else "2"
        if r["kind"] == "route122":
            pts = [(q[0] - 16, q[1] - 11), (q[0] + 16, q[1] - 11), (q[0] + 12, q[1] + 9), (q[0], q[1] + 13), (q[0] - 12, q[1] + 9)]
            d.polygon(pts, fill=pal["shield"], outline=(255, 255, 255))
        else:
            pts = [(q[0] - 14, q[1]), (q[0] - 7, q[1] - 11), (q[0] + 7, q[1] - 11), (q[0] + 14, q[1]), (q[0] + 7, q[1] + 11), (q[0] - 7, q[1] + 11)]
            d.polygon(pts, fill=pal["shield_pref"], outline=(255, 255, 255))
        d.text((q[0], q[1] - 1), num, font=font(13, True), fill=(255, 255, 255), anchor="mm")
        lab.boxes.append((q[0] - 16, q[1] - 13, q[0] + 16, q[1] + 13))
    # district name (real public name allowed, WORLD.md W§5a)
    lab.text(M.to_px((150.0, 40.0)), "本町", f_district, pal["district"], halo=0)
    # shop names in the core (invented names of the layout, NAMES.md), skipped where they would overlap
    for b in sorted(L["buildings"], key=lambda b: b["id"]):
        if b["zone"] != "core" or not b.get("shop") or not b["shop"].get("name_ja") or b["id"] == "b_pref2_dollshop":
            continue
        lab.text(M.to_px(b["center"]), b["shop"]["name_ja"], f_shop, pal["text_soft"])
    # scale bar (50 m) and north arrow, top-left corner of the picture
    x0, y0 = M.width - 50 * M.ppm - 24, M.height - 30
    d.rectangle([x0, y0, x0 + 50 * M.ppm, y0 + 5], fill=pal["text_soft"])
    d.text((x0, y0 - 6), "50 m", font=font(14, True), fill=pal["text_soft"], anchor="ls")
    return img


# ------------------------------------------------------------------ main
def build(debug=None):
    with open(LAYOUT, encoding="utf-8") as f:
        L = json.load(f)
    places = places_of(L)
    M = MapTransform(*extent_of(L, places))
    os.makedirs(ART, exist_ok=True)
    os.makedirs(CONTENT, exist_ok=True)
    for name, pal in PALETTES.items():
        img = draw_shapes(L, M, pal)
        img = draw_labels(L, M, img, pal, places)
        img.save(os.path.join(ART, "map_%s.png" % name), optimize=False, compress_level=9)
    nodes, edges = build_graph(L)
    roads = {r["id"]: {"name_ja": r["name_ja"], "name_en": ROAD_NAMES_EN.get(r["kind"], "the street"), "kind": r["kind"]}
             for r in L["roads"]}
    graph = {"version": 1, "generator": "Tools/game/map/build_map.py", "source": "Assets/Iwatsuki/Layout/iwatsuki_layout.json",
             "layoutVersion": L["meta"]["version"], "map": M.as_json(),
             "costs": {"sidewalk": COST_SIDEWALK, "road": COST_ROAD, "zebra": COST_ZEBRA, "crossing": COST_CROSSING, "link": COST_LINK},
             "roads": [dict(id=k, **v) for k, v in sorted(roads.items())],
             "railway": [{"x": float(p[0]), "z": float(p[1])} for p in L["railway"]["polyline"]],
             "nodes": [{"x": p[0], "z": p[1]} for p in nodes], "edges": edges}
    with open(os.path.join(CONTENT, "walkgraph.json"), "w", encoding="utf-8") as f:
        json.dump(graph, f, ensure_ascii=False, indent=1)
        f.write("\n")
    pl = {"version": 1, "placeholder": True, "generator": "Tools/game/map/build_map.py",
          "note": "placeholder content (chapter Shift 0): map places; positions from the layout, names per WORLD.md W5a",
          "places": [dict(id=p["id"], name_ja=p["name_ja"], name_en=p["name_en"], gloss=p["gloss"], symbol=p["symbol"], x=p["pos"][0], z=p["pos"][1],
                          routeX=p["routeTo"][0], routeZ=p["routeTo"][1], routable=p["routable"], note=p["note"]) for p in places]}
    with open(os.path.join(CONTENT, "places.json"), "w", encoding="utf-8") as f:
        json.dump(pl, f, ensure_ascii=False, indent=1)
        f.write("\n")
    total = sum(e["len"] for e in edges)
    print("map %dx%d px, extent %s, %d nodes, %d edges, %.0f m of walk lines" % (M.width, M.height, (M.x0, M.z0, M.x1, M.z1),
                                                                                 len(nodes), len(edges), total))
    if debug:
        img = Image.open(os.path.join(ART, "map_day.png")).convert("RGB")
        d = ImageDraw.Draw(img)
        col = {"sidewalk": (0, 150, 0), "edge": (230, 120, 0), "centre": (200, 0, 200), "zebra": (0, 0, 255), "crossing": (255, 0, 0),
               "link": (0, 200, 200)}
        for e in edges:
            d.line([M.to_px(nodes[e["a"]]), M.to_px(nodes[e["b"]])], fill=col[e["kind"]], width=2)
        for p in nodes:
            q = M.to_px(p)
            d.ellipse([q[0] - 2, q[1] - 2, q[0] + 2, q[1] + 2], fill=(0, 0, 0))
        cafe = next(p for p in places if p["id"] == "cafe")
        poly, length = astar(nodes, edges, L["points"]["P0"], cafe["routeTo"])
        d.line([M.to_px(p) for p in poly], fill=(45, 127, 249), width=5)
        print("debug: P0 -> café %.1f m" % length)
        img.save(debug)
    return L, M, nodes, edges, places


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--debug", help="write a PNG with the walking graph and the P0 -> café route over the day map")
    a = ap.parse_args()
    build(a.debug)
