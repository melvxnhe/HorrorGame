"""fill_u2.py - fill pass U2 of the Iwatsuki layout (owner: layout; Tools/world/fill/PLAN.md, layout_U2.md).

Asked by the human (2026-12-09): "fill every space that's sort of empty". Called by build_layout.py main() after every v5 item
exists (fix_car_clearance, fix_prop_clearance), so every v5 id, position and rng draw stays as it was; U2 only appends items
(ids continue each kit's / kind's counter) and moves three v5 props that blocked a pavement or a spawn (U2_NUDGE).

Passes (each with its own rng sub-seed, so a change in one does not reshuffle the others):
  1 lots      coin parkings: a wheel stop per bay, more cars; the civic / store car parks: wheel stops, a few cars; empty lots:
              tall weeds, sale sign, rope fence, tarp / tyres / pallets; vegetable plots: crop rows, sunflowers, shed, barrels
  2 plaza     P8 forecourt, the hall forecourt and the plaza east: trees, benches, beds, bollards, clock, bus stop, phone booth,
              smoking stand, planters, bicycle parking, info board; clear walking corridors kept
  3 backland  second-row plots like the real town: infill houses A / B / C / E and type J workshops on flag-lot paths, with
              plot-divider walls; small monthly car parks, vegetable plots, gardens, gravel yards, concrete pads
  4 fronts    every core building front: 2-5 items per 10 m by type, never in front of doors, shutters, gates or pads
  5 roadside  hydrant signs, fire-extinguisher boxes, utility boxes, garbage stations at real spacing; weeds at wall bases,
              vines on some walls
  7 r3        (round 3, review U2-2, append-only so every earlier id stays): car lots with no 2.5 m drive become plots, the
              plaza island off the walk-route-2 axis, crape myrtles, house / pad fronts (pots, bicycles, scooters at real
              clearance), hydrant signs at 100-150 m, `stones: false` on work yards
  6 tile      (round 2, replaces the round-1 "remainder" sprinkle) every piece of open ground that is still in no lot becomes a
              plot (yard / side gap, garden, vegetable plot, 月極 car park) with dividers; contents are clearance-checked
Round 2 (review U2-1): every prop is tested against walls (centre line + 0.2 m), building footprints (+0.25 m, sheds +0.5 m),
poles, lamps and tree trunks with its kit box + 0.05 m, nudged up to 0.6 m or dropped (Ctx.exact_ok / Ctx.prop); new
buildings keep 0.6 m from every prop, pole and lamp; dividers are placed before the yard props.
Placement keeps clear: roads (+ pavements, with a 1.2 m path), the walk routes (+-0.9 m), buildings, walls, poles, existing
props and plants (footprints from kit_sizes.py), door / pad zones, the mound, the railway and the core boundary.
"""
import math

import numpy as np
from scipy import ndimage

import kit_sizes as KS
from geom import Frame, Poly, bdir, bearing_of, norm_b, point_in_poly, points_in_poly, rect_poly, signed_dist_to_polyline

RES = 0.25          # placement raster
MRES = 0.5          # metric raster (= audit_empty.py)
EMPTY = 4.0
REACH = 30.0
PROP_R = {"Prop_KeiCar": 1.7, "Prop_Minivan": 2.0, "Prop_Car": 1.9, "Prop_BicycleShelter": 2.0, "Prop_VendingMachine": 0.8,
          "Prop_RoadworksBarrier": 0.8, "Prop_Bicycle": 0.8, "Prop_NoticeBoard": 0.8, "Prop_InfoBoard": 0.8}
NONBLOCK_VEG = ("weeds", "grass_patch", "tall_weeds", "vine_wall")
LOW_KITS = ("Prop_WheelStop", "Prop_LockPlate")
TALL = 2.25          # props taller than this keep 1.1 m off facades (eaves, door canopies)
U2_NAMES = [("佐野設備", "plumbing contractor"), ("北村板金", "sheet-metal works"), ("小林建具店", "joinery"),
            ("大島自動車整備", "car repair workshop"), ("岩崎造園", "garden contractor")]
STATS = {}
# u2 props that check_clearance.py found in a v5 building / wall / pole mesh or straddling a kerb (cars), by kit and position
# (written by `fill_u2.py --skip-from <check_clearance --json>`; hits on b_u2_* from a buildings FBX of an older v6 run are
# not listed: those buildings moved since)
import json as _json
import os as _os
SKIP_PATH = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "u2_skip.json")
SKIP = _json.load(open(SKIP_PATH)) if _os.path.exists(SKIP_PATH) else []


def skipped(kit, pos):
    return any(k == kit and abs(x - pos[0]) < 0.3 and abs(z - pos[1]) < 0.3 for k, x, z in SKIP)


def _pr(kit):
    for k, r in PROP_R.items():
        if kit.startswith(k):
            return r
    return 0.6


WALL_HW = 0.2       # a prop box keeps this from a wall centre line (block 0.15 thick + cap / posts + 0.05 margin)
TRUNK_KINDS = ("street_tree", "crape_myrtle", "garden_tree", "broadleaf", "cherry", "ginkgo", "pine_niwaki", "juniper_column", "weeping_willow",
               "bamboo")
THIN_POSTS = ("Prop_CurveMirror", "Prop_Sign", "Prop_PedSignal", "Prop_CrossingLights", "Prop_TrafficSignalArm", "Prop_PSign",
              "Prop_StorePoleSign", "Prop_HydrantSign", "Prop_PoleClock", "Prop_BusStop")


def wall_hw(w):
    """Half width a prop box keeps from a wall centre line: block walls >= 1.2 m carry buttress piers (控え壁), low stone
    walls are 0.35 thick."""
    if w["kind"] in ("block", "block_fence") and float(w.get("height", 1.0)) >= 1.2:
        return 0.8 if w.get("u2") else 0.45          # buttress piers and footing: check_clearance meets the wall mesh up to ~0.75 m from the line
    if w["kind"] == "low_stone":
        return 0.3
    return WALL_HW


def _seg_seg_dist(a, b, c, d):
    def pt_seg(p, a, b):
        ab = b - a
        t = np.clip((p - a) @ ab / max(ab @ ab, 1e-12), 0, 1)
        return float(np.linalg.norm(p - (a + t * ab)))
    def cross(o, p, q):
        return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])
    d1, d2, d3, d4 = cross(c, d, a), cross(c, d, b), cross(a, b, c), cross(a, b, d)
    if ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)):
        return 0.0
    return min(pt_seg(a, c, d), pt_seg(b, c, d), pt_seg(c, a, b), pt_seg(d, a, b))


def seg_rect_dist(a, b, rect):
    if point_in_poly(a, rect) or point_in_poly(b, rect):
        return 0.0
    return min(_seg_seg_dist(a, b, rect[k], rect[(k + 1) % 4]) for k in range(4))


def point_rect_dist(p, rect):
    if point_in_poly(p, rect):
        return 0.0
    return min(_seg_seg_dist(p, p, rect[k], rect[(k + 1) % 4]) for k in range(4))


def convex_overlap(P, Q):
    """Separating-axis test of two convex polygons."""
    for poly in (P, Q):
        n = len(poly)
        for k in range(n):
            e = poly[(k + 1) % n] - poly[k]
            ax = np.array([-e[1], e[0]])
            pa, qa = P @ ax, Q @ ax
            if pa.max() <= qa.min() or qa.max() <= pa.min():
                return False
    return True


class Grid:
    def __init__(self, x0, z0, x1, z1, res):
        self.x0, self.z0, self.res = x0, z0, res
        self.W, self.H = int((x1 - x0) / res) + 1, int((z1 - z0) / res) + 1

    def layer(self, dtype=bool):
        return np.zeros((self.H, self.W), dtype)

    def win(self, lo, hi):
        r = self.res
        j0 = max(0, int((lo[0] - self.x0) / r)); j1 = min(self.W, int((hi[0] - self.x0) / r) + 2)
        i0 = max(0, int((lo[1] - self.z0) / r)); i1 = min(self.H, int((hi[1] - self.z0) / r) + 2)
        if j1 <= j0 or i1 <= i0:
            return None
        xs = self.x0 + (np.arange(j0, j1) + 0.5) * r
        zs = self.z0 + (np.arange(i0, i1) + 0.5) * r
        X, Z = np.meshgrid(xs, zs)
        return (i0, i1, j0, j1), np.stack([X.ravel(), Z.ravel()], 1)

    def poly_cells(self, poly):
        poly = np.asarray(poly, float)
        w = self.win(poly.min(0), poly.max(0))
        if w is None:
            return None, None
        (i0, i1, j0, j1), P = w
        return (slice(i0, i1), slice(j0, j1)), points_in_poly(P, poly).reshape(i1 - i0, j1 - j0)

    def disc_cells(self, c, r):
        c = np.asarray(c, float)
        w = self.win(c - r, c + r)
        if w is None:
            return None, None
        (i0, i1, j0, j1), P = w
        return (slice(i0, i1), slice(j0, j1)), (np.linalg.norm(P - c, axis=1) <= r).reshape(i1 - i0, j1 - j0)

    def line_cells(self, pts, hw):
        out = []
        pts = np.asarray(pts, float)
        for a, b in zip(pts[:-1], pts[1:]):
            w = self.win(np.minimum(a, b) - hw, np.maximum(a, b) + hw)
            if w is None:
                continue
            (i0, i1, j0, j1), P = w
            ab = b - a
            t = np.clip(((P - a) @ ab) / max(ab @ ab, 1e-9), 0, 1)
            d = np.linalg.norm(P - (a + np.outer(t, ab)), axis=1)
            out.append(((slice(i0, i1), slice(j0, j1)), (d <= hw).reshape(i1 - i0, j1 - j0)))
        return out

    def mark(self, layer, sl, m, val=True):
        if sl is not None:
            layer[sl][m] = val

    def any(self, layer, sl, m):
        return sl is not None and bool(layer[sl][m].any())

    def ij(self, p):
        return int((p[1] - self.z0) / self.res), int((p[0] - self.x0) / self.res)

    def xy(self, i, j):
        return np.array([self.x0 + (j + 0.5) * self.res, self.z0 + (i + 0.5) * self.res])


class Ctx:
    """Rasters and bookkeeping of the fill."""

    def __init__(self, bl):
        self.bl = bl
        core = np.asarray(bl.CORE_POLY, float)
        x0, z0 = core.min(0) - 4
        x1, z1 = core.max(0) + 4
        self.core = core
        self.G = Grid(x0, z0, x1, z1, RES)
        self.M = Grid(x0, z0, x1, z1, MRES)
        G, M = self.G, self.M
        self.walk = [np.asarray(bl.build_walk_route(), float), np.asarray(bl.build_walk_route_2(), float)]
        # --- placement layers
        self.inside = self._poly_layer(G, core)
        self.road = G.layer()          # carriageway (+0.15)
        self.pave = G.layer()          # pavements
        self.roadm = G.layer()         # carriageway + pavement + 1.0 m (no plots / back-land items)
        self.hard = G.layer()          # buildings, walls, poles, rail, mound: never
        self.bfoot = G.layer()         # building footprints only
        self.taken = G.layer()         # blocking props / plants
        self.route = G.layer()         # walk route corridors
        self.keep = G.layer()          # keep-clear: doors, pads, corridors, parking aisles, spawns
        self.lotid = G.layer(np.int16)  # 1 + index into bl.LOTS
        self.yard = G.layer(np.int16)  # 1 + index of the core building whose front yard / strip this is
        self.failed = M.layer()
        self.passage = G.layer()       # u2 passages (flag-lot paths), a goal for later paths
        self._roads()
        for b in bl.BUILDINGS:
            self.add_building_mask(b)
        for k, lot in enumerate(bl.LOTS):
            sl, m = G.poly_cells(lot["outline"])
            if sl is not None:
                sub = self.lotid[sl]
                sub[m & (sub == 0)] = k + 1
            if lot["use"] == "railway_land":
                G.mark(self.hard, sl, m)
        sl, m = G.poly_cells(bl.MOUND["outline"])
        G.mark(self.hard, sl, m)
        for w in bl.WALLS:
            for sl, m in G.line_cells(w["polyline"], 0.2):
                G.mark(self.hard, sl, m)
        for p in bl.POLES:
            sl, m = G.disc_cells(p["pos"], 0.45)
            G.mark(self.hard, sl, m)
        for lp in bl.LAMPS:
            if lp.get("pole") is None:
                sl, m = G.disc_cells((lp["pos"][0], lp["pos"][2]), 0.35)
                G.mark(self.hard, sl, m)
        for p in bl.PROPS:
            self.take_prop(p)
        for v in bl.VEG:
            self.take_veg(v)
        for rt in self.walk:
            for sl, m in G.line_cells(rt, 0.9):
                G.mark(self.route, sl, m)
        for s in bl.build_spawns():
            sl, m = G.disc_cells((s["pos"][0], s["pos"][2]), 2.3)
            G.mark(self.keep, sl, m)
        # --- metric layers (audit_empty.py)
        self.m_inside = self._poly_layer(M, core)
        self.m_road = M.layer()
        self.m_reach = M.layer()
        for r in bl.ROADS:
            for sl, m in M.line_cells(r["_poly"].p, r["width"] / 2.0):
                M.mark(self.m_road, sl, m)
            for sl, m in M.line_cells(r["_poly"].p, REACH):
                M.mark(self.m_reach, sl, m)
        for rt in self.walk:
            for sl, m in M.line_cells(rt, REACH):
                M.mark(self.m_reach, sl, m)
        self.m_rail = M.layer()
        for lot in bl.LOTS:
            if lot["use"] == "railway_land":
                sl, m = M.poly_cells(lot["outline"])
                M.mark(self.m_rail, sl, m)
        self.m_bldg = M.layer()
        self.m_dress = M.layer()
        cm = core.mean(0)
        for b in bl.BUILDINGS:
            if np.linalg.norm(np.asarray(b["center"]) - cm) <= 400:
                self.m_add_building(b)
        for w in bl.WALLS:
            self.m_line(w["polyline"])
        for p in bl.PROPS:
            self.m_disc((p["pos"][0], p["pos"][2]), _pr(p["kit"]))
        for v in bl.VEG:
            self.m_disc(v["pos"], max(0.4, float(v.get("radius", 0.5))))
        for p in bl.POLES:
            self.m_disc(p["pos"], 0.3)
        for lp in bl.LAMPS:
            self.m_disc((lp["pos"][0], lp["pos"][2]), 0.3)
        sl, m = M.poly_cells(bl.MOUND["outline"])
        M.mark(self.m_dress, sl, m)
        # --- exact clearance (round 2): wall segments, building rectangles, discs (poles, lamps, trunks, thin posts)
        self.wsegs = np.zeros((0, 5))
        for w in bl.WALLS:
            self.add_wsegs(w["polyline"], wall_hw(w))
        for b in bl.BUILDINGS:
            self.add_front_wall(b)
        self.bpolys = []
        for b in bl.BUILDINGS:
            if b.get("type") != "canopy" and np.linalg.norm(np.asarray(b["center"]) - cm) <= 400:
                self.bpolys.append((rect_poly(b["center"], b["size"], b["facing"]), b["type"]))
        self.discs = [(p["pos"][0], p["pos"][1], 0.2) for p in bl.POLES]
        self.discs += [(lp["pos"][0], lp["pos"][2], 0.15) for lp in bl.LAMPS]
        self.discs += [(v["pos"][0], v["pos"][1], 0.3) for v in bl.VEG if v["kind"] in TRUNK_KINDS]
        self.discs += [(p["pos"][0], p["pos"][2], 0.12) for p in bl.PROPS if p["kit"].startswith(THIN_POSTS)]

    # ---------------------------------------------------------------- exact clearance (review U2-1 layout MUST 1)
    def add_front_wall(self, b):
        """Walled front yards are part of the building mesh (gate piers, block wall at the yard edge): treat them as walls."""
        if b.get("zone") != "core" or (b.get("front") or {}).get("wall") in (None, "none"):
            return
        yd = float(b.get("yard_depth", 0) or 0)
        if yd < 1.0:
            return
        c, f, rr = self.bl.bframe(b)
        w, d = b["size"]
        p0, p1 = c + f * (d / 2) - rr * (w / 2), c + f * (d / 2) + rr * (w / 2)
        q0, q1 = p0 + f * yd, p1 + f * yd
        self.add_wsegs([p0, q0, q1, p1])

    def add_wsegs(self, pts, hw=None):
        pts = np.asarray(pts, float)
        if len(pts) >= 2:
            col = np.full((len(pts) - 1, 1), WALL_HW if hw is None else hw)
            self.wsegs = np.vstack([self.wsegs, np.hstack([pts[:-1], pts[1:], col])])

    def exact_ok(self, kit, pos, facing, bmargin=None, size=None):
        """Kit box (+0.05 m) clear of every wall (centre line + WALL_HW), building footprint (+bmargin), pole / lamp / trunk."""
        if size is None and kit in self.bl.CAR_ENVELOPE:
            w_, l_ = self.bl.CAR_ENVELOPE[kit]
            size = (w_, l_, 1.6)
        # the collider box may sit off the kit origin (the carport's post line): shift like check_clearance.ColBox
        coll = KS._colliders().get(kit)
        if coll is not None and size is None and abs(float(coll["center"][0])) > 1e-3:
            pos = np.asarray(pos, float) + bdir(facing - 90) * float(coll["center"][0])
        # sheds (roof drip lips), barrels (tap, blocks) and laundry stands reach past their collider box: wider wall margin
        wpad = (0.7 if kit.startswith("Prop_Shed_B") else 0.5 if kit.startswith("Prop_Shed") else
                0.35 if kit.startswith(("Prop_WaterBarrel", "Prop_LaundryPole", "Prop_Carport")) else 0.0)
        rect = KS.prop_rect(kit, pos, facing, pad=0.05 + wpad, size=size)
        lo, hi = rect.min(0) - 1.0, rect.max(0) + 1.0
        S = self.wsegs
        if len(S):
            sel = ~((np.maximum(S[:, 0], S[:, 2]) < lo[0]) | (np.minimum(S[:, 0], S[:, 2]) > hi[0]) |
                    (np.maximum(S[:, 1], S[:, 3]) < lo[1]) | (np.minimum(S[:, 1], S[:, 3]) > hi[1]))
            for a0, a1, b0, b1, hw in S[sel]:
                if seg_rect_dist(np.array([a0, a1]), np.array([b0, b1]), rect) < hw:
                    return False
        if bmargin is None:
            # buildings carry back doors with steps, AC units and water heaters up to 0.6 m deep (buildings_U2.md): 0.7 m
            bmargin = 0.8
        big = KS.prop_rect(kit, pos, facing, pad=0.05 + bmargin, size=size)
        for poly, t in self.bpolys:
            pc = poly.mean(0)
            if np.abs(pc - np.asarray(pos)).max() > 30:
                continue
            if convex_overlap(big, poly):
                return False
        for x, z, r in self.discs:
            if lo[0] - r < x < hi[0] + r and lo[1] - r < z < hi[1] + r:
                if point_rect_dist(np.array([x, z]), rect) < r:
                    return False
        return True

    def bldg_clear(self, fp, margin=0.6):
        """A new building footprint keeps `margin` from every prop box, pole, lamp and trunk (review U2-1 MUST 1 d)."""
        fp = np.asarray(fp, float)
        c = fp.mean(0)
        big = c + (fp - c) * 1.0
        lo, hi = fp.min(0) - margin - 3, fp.max(0) + margin + 3
        for p in self.bl.PROPS:
            q = np.array([p["pos"][0], p["pos"][2]])
            if not (lo[0] < q[0] < hi[0] and lo[1] < q[1] < hi[1]):
                continue
            size = None
            if p["kit"] in self.bl.CAR_ENVELOPE:
                w_, l_ = self.bl.CAR_ENVELOPE[p["kit"]]
                size = (w_, l_, 1.6)
            r = KS.prop_rect(p["kit"], q, p["facing"], pad=margin, size=size)
            if convex_overlap(r, big):
                return False
        for x, z, r in self.discs:
            if lo[0] < x < hi[0] and lo[1] < z < hi[1] and point_rect_dist(np.array([x, z]), fp) < r + margin:
                return False
        return True

    # ---------------------------------------------------------------- layers
    def _poly_layer(self, G, poly):
        L = G.layer()
        sl, m = G.poly_cells(poly)
        G.mark(L, sl, m)
        return L

    def _roads(self):
        G, bl = self.G, self.bl
        for r in bl.ROADS:
            line = r["_poly"].p
            cl, cr = bl.road_clear_sides(r)
            hw = r["width"] / 2.0
            reach = max(cl, cr) + 1.2
            lo, hi = line.min(0) - reach, line.max(0) + reach
            w = G.win(lo, hi)
            if w is None:
                continue
            (i0, i1, j0, j1), P = w
            d, side = signed_dist_to_polyline(P, line)
            sw = np.where(side > 0, cl, cr)
            sl = (slice(i0, i1), slice(j0, j1))
            sh = (i1 - i0, j1 - j0)
            self.road[sl] |= (d <= hw + 0.15).reshape(sh)
            self.pave[sl] |= ((d > hw) & (d <= sw)).reshape(sh)
            self.roadm[sl] |= (d <= sw + 1.0).reshape(sh)

    def add_building_mask(self, b):
        G = self.G
        poly = rect_poly(b["center"], b["size"], b["facing"])
        sl, m = G.poly_cells(poly)
        G.mark(self.bfoot, sl, m)
        if b.get("type") == "canopy":
            return
        if hasattr(self, "bpolys"):
            self.bpolys.append((poly, b["type"]))
        G.mark(self.hard, sl, m)
        if b.get("zone") == "core" and b["type"] not in ("G", "H", "I_station", "bell_tower"):
            k = self.bl.BUILDINGS.index(b) + 1
            yd = float(b.get("yard_depth", 1.0) or 0.0)
            c, f, rr = self.bl.bframe(b)
            w, d = b["size"]
            depth = yd + 0.4
            yc = c + f * (d / 2 + depth / 2)
            sl, m = G.poly_cells(rect_poly(yc, (w, depth), b["facing"]))
            if sl is not None:
                sub = self.yard[sl]
                sub[m & (sub == 0)] = k

    def m_add_building(self, b):
        M = self.M
        sl, m = M.poly_cells(rect_poly(b["center"], b["size"], b["facing"]))
        if sl is None:
            return
        M.mark(self.m_bldg, sl, m)
        er = m & ~ndimage.binary_erosion(m)
        M.mark(self.m_dress, sl, er)

    def m_disc(self, c, r):
        M = self.M
        i, j = M.ij(c)
        rr = max(1, int(np.ceil(r / MRES)))
        for di in range(-rr, rr + 1):
            for dj in range(-rr, rr + 1):
                if di * di + dj * dj <= rr * rr and 0 <= i + di < M.H and 0 <= j + dj < M.W:
                    self.m_dress[i + di, j + dj] = True

    def m_line(self, pts):
        for sl, m in self.M.line_cells(pts, 0.3):
            self.M.mark(self.m_dress, sl, m)

    def take_prop(self, p):
        if p["kit"] in LOW_KITS or p["kit"] == "Prop_AddressPlate":
            return
        pad = 0.45 if p["kit"] in self.bl.CAR_ENVELOPE else 0.0
        size = None
        if p["kit"] in self.bl.CAR_ENVELOPE:
            w_, l_ = self.bl.CAR_ENVELOPE[p["kit"]]
            size = (w_, l_, 1.6)
        sl, m = self.G.poly_cells(KS.prop_rect(p["kit"], (p["pos"][0], p["pos"][2]), p["facing"], pad=pad, size=size))
        self.G.mark(self.taken, sl, m)

    def take_veg(self, v):
        sh = KS.veg_shape(v)
        if sh is None:
            return
        if sh[0] == "disc":
            sl, m = self.G.disc_cells(sh[1], sh[2])
        else:
            sl, m = self.G.poly_cells(sh[1])
        self.G.mark(self.taken, sl, m)

    # ---------------------------------------------------------------- tests
    def free(self, poly, *, pave=False, yard=False, lots=(), keep=False, taken=True, route=True, roadm=False, pad=0.0):
        """True when the plan polygon is inside the core and clear of the given layers."""
        G = self.G
        poly = np.asarray(poly, float)
        if pad:
            c = poly.mean(0)
            poly = c + (poly - c) * (1 + pad / max(0.3, np.linalg.norm(poly - c, axis=1).min()))
        sl, m = G.poly_cells(poly)
        if sl is None or not m.any():
            return False
        if not self.inside[sl][m].all():
            return False
        if self.hard[sl][m].any() or self.road[sl][m].any():
            return False
        if taken and self.taken[sl][m].any():
            return False
        if route and self.route[sl][m].any():
            return False
        if not keep and self.keep[sl][m].any():
            return False
        if not pave and self.pave[sl][m].any():
            return False
        if roadm and self.roadm[sl][m].any():
            return False
        if not yard and self.yard[sl][m].any():
            return False
        lid = self.lotid[sl][m]
        if lots == "any":
            pass
        elif (lid > 0).any():
            uses = {self.bl.LOTS[k - 1]["use"] for k in np.unique(lid[lid > 0])}
            ids = {self.bl.LOTS[k - 1]["id"] for k in np.unique(lid[lid > 0])}
            if not (uses <= set(lots) or ids <= set(lots)):
                return False
        return True

    def near_facade(self, c, dist):
        """True when a building footprint lies within dist of point c (tall props vs eaves / canopies)."""
        sl, m = self.G.disc_cells(c, dist)
        return sl is not None and bool(self.bfoot[sl][m].any())

    # ---------------------------------------------------------------- adders
    def prop(self, kit, pos, facing, variant=0, check=None, bmargin=None, nudge=0.6, **extra):
        """Place a kit prop. check: raster test (Ctx.free kwargs). Every prop (not wheel stops / lock plates) must also pass
        exact_ok(); on a hit it is nudged up to `nudge` m (8 directions, 0.1 m steps, facing kept), else dropped."""
        pos0 = np.asarray(pos, float)
        cands = [pos0]
        if kit not in LOW_KITS and nudge > 0:
            for dd in np.arange(0.1, nudge + 1e-6, 0.1):
                for a in range(0, 360, 45):
                    cands.append(pos0 + bdir(facing + a) * dd)
        pos = None
        for q in cands:
            if check is not None:
                if not self.free(KS.prop_rect(kit, q, facing), **check):
                    continue
                if KS.kit_size(kit)[2] > TALL and self.near_facade(q, 1.1):
                    continue
            if kit not in LOW_KITS and not self.exact_ok(kit, q, facing, bmargin):
                continue
            pos = q
            break
        if pos is None:
            STATS["dropped"] = STATS.get("dropped", 0) + 1
            STATS["drop:" + kit] = STATS.get("drop:" + kit, 0) + 1
            return None
        if np.linalg.norm(pos - pos0) > 1e-6:
            STATS["nudged"] = STATS.get("nudged", 0) + 1
        p = self.bl.add_prop(kit, pos, facing, variant, label="I", u2=True, **extra)
        if p is None:
            return None
        self.take_prop(p)
        self.m_disc(pos, _pr(kit))
        STATS[kit] = STATS.get(kit, 0) + 1
        return p

    def veg(self, kind, pos, height, radius, facing=0.0, variant=0, check=None, **extra):
        pos = np.asarray(pos, float)
        d = {"kind": kind, "pos": pos, "radius": radius, "facing": facing}
        d.update(extra)
        sh = KS.veg_shape(d)
        if check is not None:
            if sh is None:
                if not self.free(np.array([pos + [-.3, -.3], pos + [.3, -.3], pos + [.3, .3], pos + [-.3, .3]]),
                                 **dict(check, taken=False)):
                    return None
            elif sh[0] == "disc":
                c, r = sh[1], sh[2]
                if not self.free(np.array([c + [-r, -r], c + [r, -r], c + [r, r], c + [-r, r]]) * 1.0, **check):
                    return None
            elif not self.free(sh[1], **check):
                return None
        v = self.bl.add_veg(kind, pos, height, radius, facing, variant, "I", u2=True, **extra)
        if v is None:
            return None
        if kind in TRUNK_KINDS:
            self.discs.append((float(pos[0]), float(pos[1]), 0.3))
        self.take_veg(v)
        self.m_disc(pos, max(0.4, radius))
        STATS["veg:" + kind] = STATS.get("veg:" + kind, 0) + 1
        return v

    def wall(self, pts, kind, height, **extra):
        k = sum(1 for w in self.bl.WALLS if w.get("u2")) + 1
        w = self.bl.add_wall("w_u2_%03d" % k, pts, kind, height, "I", u2=True, **extra)
        self.add_wsegs(w["polyline"], wall_hw(w))
        for sl, m in self.G.line_cells(w["polyline"], 0.2):
            self.G.mark(self.hard, sl, m)
        self.m_line(w["polyline"])
        STATS["wall:" + kind] = STATS.get("wall:" + kind, 0) + 1
        return w

    def lot(self, outline, use, note, **extra):
        k = sum(1 for l_ in self.bl.LOTS if l_.get("u2")) + 1
        lot = self.bl.add_lot("lot_u2_%03d" % k, outline, use, "I", u2=True, note=note, **extra)
        sl, m = self.G.poly_cells(outline)
        if sl is not None:
            sub = self.lotid[sl]
            sub[m] = len(self.bl.LOTS)
        STATS["lot:" + use] = STATS.get("lot:" + use, 0) + 1
        return lot

    def keep_poly(self, poly):
        sl, m = self.G.poly_cells(poly)
        self.G.mark(self.keep, sl, m)

    def wall_run(self, a, b, kind, height, step=0.25, min_len=1.5, **extra):
        """Wall from a to b, cut where it would cross anything (buildings, walls, roads, lots, routes, props); returns count."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        L = float(np.linalg.norm(b - a))
        if L < min_len:
            return 0
        u = (b - a) / L
        n = int(L / step) + 1
        ok = []
        # block walls >= 1.2 m get buttress piers about 0.75 m out (check_clearance meets them): keep 0.75 m from props
        dk = 3 if (kind in ("block", "block_fence") and height >= 1.2) else 1
        D = np.asarray(self.discs, float) if self.discs else np.zeros((0, 3))
        near = D[(np.abs(D[:, 0] - (a[0] + b[0]) / 2) < L / 2 + 2) & (np.abs(D[:, 1] - (a[1] + b[1]) / 2) < L / 2 + 2)] \
            if len(D) else D
        for k in range(n):
            q = a + u * min(L, k * step)
            if len(near) and (np.hypot(near[:, 0] - q[0], near[:, 1] - q[1]) < near[:, 2] + 0.35).any():
                ok.append(False)
                continue
            i, j = self.G.ij(q)
            good = (0 <= i < self.G.H and 0 <= j < self.G.W and self.inside[i, j] and not self.hard[i, j]
                    and not self.roadm[i, j] and not self.taken[max(0, i - dk):i + dk + 1, max(0, j - dk):j + dk + 1].any()
                    and not self.route[i, j] and not self.keep[i, j]
                    and not self.yard[i, j] and not self.pave[i, j])
            if good and self.lotid[i, j] > 0 and not self.bl.LOTS[self.lotid[i, j] - 1].get("u2"):
                good = False
            ok.append(good)
        cnt = 0
        s = None
        for k, g in enumerate(ok + [False]):
            if g and s is None:
                s = k
            if not g and s is not None:
                e = k - 1
                if (e - s) * step >= min_len:
                    p0 = a + u * (s * step + 0.1)
                    p1 = a + u * min(L, e * step - 0.1)
                    self.wall([p0, p1], kind, height, **extra)
                    cnt += 1
                s = None
        return cnt

    # ---------------------------------------------------------------- metric
    def metric(self):
        open_g = self.m_inside & ~self.m_road & ~self.m_bldg & ~self.m_rail & self.m_reach
        dist = ndimage.distance_transform_edt(~self.m_dress) * MRES
        return open_g, dist


# ====================================================================================================================
# pass 0: v5 props that blocked a pavement or a spawn (check_walkable.py)
# ====================================================================================================================
U2_NUDGE = {
    # id: (towards its front, towards its left, yaw) as in PROP_NUDGE, applied after it
    "pr_garbagenet_003": (0.0, -1.6, 0),       # folded net on the 1.5 m Route 122 pavement beside pole R04: along, then off the
                                               # pavement onto the strip behind it (pass_nudge sets its offset from the road)
    "pr_infoboard_002": (0.0, 1.2, 0),         # 2.0 m from the plaza spawn: 1.2 m along the plaza
}


def pass_nudge(C):
    bl = C.bl
    byid = {p["id"]: p for p in bl.PROPS}
    for pid_, (df, dl, dyaw) in U2_NUDGE.items():
        p = byid[pid_]
        c = np.array([p["pos"][0], p["pos"][2]])
        q = c + bdir(p["facing"]) * df + bdir(p["facing"] - 90) * dl
        p["pos"] = bl.r3(q, p["pos"][1])
        p["facing"] = norm_b(p["facing"] + dyaw)
        p["u2_nudge"] = [df, dl, dyaw]
    # the garbage net: its centre 0.3 m behind the Route 122 south pavement (the folded net lies on the strip / yard edge)
    p = byid["pr_garbagenet_003"]
    q = np.array([p["pos"][0], p["pos"][2]])
    r = bl.RD["r122"]
    d, side = signed_dist_to_polyline(np.asarray([q]), r["_poly"].p)
    a_, o_ = bl.F122.inv(q)                       # Route 122 frame: o > 0 = south side
    q2 = bl.F122(a_, r["width"] / 2 + r["sidewalk_right"]["width"] + 0.3)
    p["pos"] = bl.r3(q2, p["pos"][1])
    p["u2_nudge"].append("offset %.2f from the Route 122 centre line" % (r["width"] / 2 + r["sidewalk_right"]["width"] + 0.3))
    # the apartment bicycle shelter U1 r3 pushed onto the rail-road pavement: beside its block, along the side wall
    p = byid["pr_bicycleshelter_002"]
    c0 = np.array([p["pos"][0], p["pos"][2]])
    best = None
    for b in bl.BUILDINGS:
        if np.linalg.norm(np.asarray(b["center"]) - c0) < 14 and b["type"] == "E":
            c, f, rr = bl.bframe(b)
            w, d = b["size"]
            for sg in (1, -1):
                for back in np.arange(0.0, d, 0.5):
                    q = c + rr * sg * (w / 2 + 2.7) + f * (d / 2 - 2.0 - back)
                    fac = b["facing"] + (90 if sg > 0 else -90)
                    fac = b["facing"] - 90 * sg
                    poly = KS.prop_rect("Prop_BicycleShelter", q, fac + 180)
                    if C.free(poly, yard=True, taken=False, lots="any") and not C.near_facade(q, 2.6):
                        best = (q, fac + 180)
                        break
                if best:
                    break
        if best:
            break
    if best:
        p["pos"] = bl.r3(best[0], p["pos"][1])
        p["facing"] = norm_b(best[1])
        p["u2_moved_from"] = bl.r2(c0)
        C.take_prop(p)          # round 2: the divider walls must see it at its new place
    else:
        print("WARN fill_u2: no place beside the block for pr_bicycleshelter_002")


# ====================================================================================================================
# pass 1: lots
# ====================================================================================================================
CAR_COLORS = ["white", "silver", "pale_blue", "cream", "pale_green", "black", "pink_beige", "dark_blue"]


def lot_frame(lot):
    o = np.asarray(lot["outline"], float)
    c = o.mean(0)
    fac = lot.get("facing")
    if fac is None:
        e = o[1] - o[0]
        fac = bearing_of(e) - 90
    f, rr = bdir(fac), bdir(fac + 90)
    loc = np.array([[(q - c) @ rr, (q - c) @ f] for q in o])
    w = loc[:, 0].max() - loc[:, 0].min()
    d = loc[:, 1].max() - loc[:, 1].min()
    return c, f, rr, w, d, fac


def pass_lots(C):
    bl = C.bl
    R = bl.rng("u2:lots")
    byid = {p["id"]: p for p in bl.PROPS}
    cars = [p for p in bl.PROPS if p["kit"] in bl.CAR_ENVELOPE]
    plates = [p for p in bl.PROPS if p["kit"] == "Prop_LockPlate"]
    for lot in list(bl.LOTS):
        use = lot["use"]
        if use == "coin_parking":
            c, f, rr, w, d, fac = lot_frame(lot)
            mine = sorted([p for p in plates if point_in_poly((p["pos"][0], p["pos"][2]), lot["outline"])], key=lambda p: p["id"])
            occ = [any(np.linalg.norm(np.array([cc["pos"][0], cc["pos"][2]]) - np.array([p["pos"][0], p["pos"][2]])) < 1.6
                       for cc in cars) for p in mine]
            n = len(mine)
            # RESEARCH_U2 8: 40-70 % occupied at dusk, at least 2 cars (review U2-1 layout SHOULD 4)
            want = max(2, min(n - 1, int(round(R.uniform(0.4, 0.7) * n)))) if n >= 3 else n
            free_k = [k for k in range(n) if not occ[k]]
            R.shuffle(free_k)
            add = set(free_k[:max(0, want - sum(occ))])
            for k, pl_ in enumerate(mine):
                q = np.array([pl_["pos"][0], pl_["pos"][2]])
                ws = q - f * 1.85          # back of the bay (the plate is 2.6 m from the back edge)
                C.prop("Prop_WheelStop", ws, fac, 0, check=None, lot=lot["id"])
                if k in add:
                    kit = "Prop_KeiCar" if R.random() < 0.65 else "Prop_Minivan"
                    hl = bl.CAR_ENVELOPE[kit][1] / 2
                    cp = ws + f * (0.25 + hl)
                    car = C.prop(kit, cp, fac, R.randint(0, 9), check=None, nudge=0.0, color=R.choice(CAR_COLORS), lot=lot["id"],
                                 note="parked in a coin-parking bay, nose to the street")
                    if car:
                        cars.append(car)
            # review U2-1 streets SHOULD 1 / layout SHOULD 5: the painted bay row (streets_world.build_lots paints from the first
            # outline edge inwards) must hold the plates: start the outline at the back edge, the one nearest the plates
            o = np.asarray(lot["outline"], float)
            if mine:
                pm = np.mean([[p["pos"][0], p["pos"][2]] for p in mine], axis=0)
                k0 = int(np.argmin([float(np.linalg.norm((o[k] + o[(k + 1) % 4]) / 2 - pm)) for k in range(4)]))
                # nearest edge midpoint is a side edge when the lot is narrow: take the edge the plates are 2.6 m from
                dist = []
                for k in range(4):
                    a_, b_ = o[k], o[(k + 1) % 4]
                    t_ = (b_ - a_) / np.linalg.norm(b_ - a_)
                    nn = np.array([-t_[1], t_[0]])
                    dist.append(np.mean([abs(float((np.array([p["pos"][0], p["pos"][2]]) - a_) @ nn)) for p in mine]))
                k0 = int(np.argmin([abs(x - 2.6) for x in dist]))
                if k0:
                    lot["outline"] = [list(map(float, o[(k0 + j) % 4])) for j in range(4)]
                lot["bay_edge"] = 0
                lot["bay_pitch"] = 2.6
                a_ = np.asarray(lot["outline"][0]); t_ = np.asarray(lot["outline"][1]) - a_; t_ = t_ / np.linalg.norm(t_)
                lot["bay_centres"] = sorted(round(float((np.array([p["pos"][0], p["pos"][2]]) - a_) @ t_), 2) for p in mine)
                lot["u2_outline_rotated"] = k0
            # bays and aisle stay clear of other dressing
            C.keep_poly(rect_poly(c, (w - 0.4, d - 0.4), fac))
        elif use == "car_park" and lot["id"] == "lot_civic_carpark":
            F2 = bl.F2
            ex = [np.array([p["pos"][0], p["pos"][2]]) for p in cars]
            for row, (lat_ws, lat_car, fc) in enumerate(((43.9, 46.0, 325.0), (66.1, 64.0, 145.0))):
                for k in range(19):
                    u = 59.6 + 2.5 * k
                    C.prop("Prop_WheelStop", F2(u, lat_ws), fc, 0, lot=lot["id"])
                    q = F2(u, lat_car)
                    if all(np.linalg.norm(q - e) > 2.45 for e in ex) and R.random() < 0.12:
                        kit = "Prop_KeiCar" if R.random() < 0.6 else "Prop_Minivan"
                        car = C.prop(kit, q, fc, R.randint(0, 9), color=R.choice(CAR_COLORS), lot=lot["id"])
                        if car:
                            ex.append(q)
            C.keep_poly([F2(58.5, 42), F2(105.5, 42), F2(105.5, 69.8), F2(58.5, 69.8)])
        elif use == "car_park" and lot["id"] == "lot_p3_carpark":
            F = bl.F122
            ex = [np.array([p["pos"][0], p["pos"][2]]) for p in cars]
            for k in range(9):
                a = 50.0 + 2.6 * k
                C.prop("Prop_WheelStop", F(a, 44.6), F.b - 90, 0, lot=lot["id"])
                q = F(a, 41.5)
                if all(np.linalg.norm(q - e) > 2.45 for e in ex) and R.random() < 0.45:
                    kit = "Prop_KeiCar" if R.random() < 0.7 else "Prop_Minivan"
                    car = C.prop(kit, q, F.b + 90, R.randint(0, 9), color=R.choice(CAR_COLORS), lot=lot["id"])
                    if car:
                        ex.append(q)
            C.keep_poly(lot["outline"])
        elif use == "empty_lot":
            c, f, rr, w, d, fac = lot_frame(lot)
            walled = lot["id"] == "lot_p1_ne_empty"
            front = c + f * (d / 2 - 0.3)
            # sign inside the rope line (review U2-1 layout SHOULD 7: the rope runs along the whole street side)
            C.prop("Prop_SaleSign", front + rr * (w / 2 - 1.4) - f * 0.7, fac, R.randint(0, 1),
                   text=R.choice(["売地", "管理地"]), lot=lot["id"], nudge=0.3)
            if not walled:
                n = max(1, int(math.ceil((w - 0.5) / 3.0)))
                span = w - 0.5 - 3.0
                for k in range(n):
                    x = -span / 2 + (span * k / (n - 1) if n > 1 else span / 2)
                    C.prop("Prop_RopeFence", front + rr * x, fac, k, lot=lot["id"], nudge=0.2)
            # one forgotten object per lot (RESEARCH_U2 4)
            junk = R.choice(["Prop_BlueSheet", "Prop_TireStack", "Prop_Pallets"])
            C.prop(junk, c - f * (d / 2 - 1.3) + rr * (w / 2 - 1.5), fac + R.uniform(-20, 20), R.randint(0, 2), lot=lot["id"])
            for k in range(int(w * d / 18) + 2):
                q = c + rr * R.uniform(-w / 2 + 1.0, w / 2 - 1.0) + f * R.uniform(-d / 2 + 1.0, d / 2 - 1.5)
                C.veg("tall_weeds", q, R.uniform(0.6, 1.1), R.uniform(0.9, 1.3), R.uniform(0, 360), R.randint(0, 5), lot=lot["id"])
        elif use == "vegetable_plot":
            c, f, rr, w, d, fac = lot_frame(lot)
            if "reserved" in lot.get("note", ""):
                for k in range(int(w // 3)):     # the player-house plot W§9 stays empty: summer weeds along its back edge only
                    C.veg("tall_weeds", c - f * (d / 2 - 0.7) + rr * (-w / 2 + 1.5 + 3 * k), R.uniform(0.6, 1.0), 1.0, 0, k,
                          lot=lot["id"])
                continue
            veg_plot_contents(C, R, c, f, rr, w, d, fac, lot["id"])
        elif use == "garden":
            c, f, rr, w, d, fac = lot_frame(lot)
            C.veg("garden_mix", c + rr * (w / 2 - 1.0) - f * (d / 2 - 1.2), 1.0, 0.75, fac, R.randint(0, 3), lot=lot["id"])
            C.veg("flower_bed", c - rr * (w / 2 - 0.6) + f * (d / 2 - 1.0), 0.5, 0.5, fac + 90, R.randint(0, 3), lot=lot["id"])
            C.veg("flower_bed", c - rr * (w / 2 - 0.6) - f * 1.5, 0.5, 0.5, fac + 90, R.randint(0, 3), lot=lot["id"])


def veg_plot_contents(C, R, c, f, rr, w, d, fac, lid):
    """Rows of crops (3 m segments across the plot, 1.6 m apart), sunflowers at the front corner, a shed and water barrels at the
    back (RESEARCH_U2 vegetable plot)."""
    rows = 0
    y = -d / 2 + 2.2
    while y < d / 2 - 1.2:
        x = -w / 2 + 2.6
        while x + 1.4 < w / 2 - 0.6:
            q = c + rr * x + f * y
            C.veg("crop_row", q, R.uniform(0.9, 1.4), 1.5, fac, R.randint(0, 3), length=3.0, lot=lid,
                  crop=R.choice(["eggplant", "tomato", "cucumber", "taro", "edamame"]))
            x += 3.2
        y += 1.6
        rows += 1
    C.veg("sunflower", c + rr * (w / 2 - 0.8) + f * (d / 2 - 0.8), R.uniform(1.6, 2.0), 0.6, 0, R.randint(0, 3), lot=lid)
    if R.random() < 0.6:
        C.veg("sunflower", c - rr * (w / 2 - 0.8) + f * (d / 2 - 0.8), R.uniform(1.6, 2.0), 0.6, 0, R.randint(0, 3), lot=lid)
    C.prop(R.choice(["Prop_Shed", "Prop_Shed_B"]), c - rr * (w / 2 - 1.3) - f * (d / 2 - 0.9), fac, R.randint(0, 1), lot=lid)
    C.prop("Prop_WaterBarrel", c - rr * (w / 2 - 2.8) - f * (d / 2 - 0.6), fac, R.randint(0, 1), lot=lid)
    if R.random() < 0.6:
        C.prop("Prop_WaterBarrel", c + rr * (w / 2 - 0.6) - f * (d / 2 - 0.6), fac, R.randint(0, 1), lot=lid)
    return rows


# ====================================================================================================================
# pass 2: plazas
# ====================================================================================================================
def pass_plaza(C):
    bl = C.bl
    F2 = bl.F2
    R = bl.rng("u2:plaza")
    side0 = bl.RD["pref2"]["width"] / 2 + 4.0 + 0.3
    pv = bl.RD["pref2"]["width"] / 2
    fac_in = F2.b + 90      # facing into the plaza (away from the road)
    fac_rd = F2.b - 90      # facing the road
    # keep-clear corridors: canopy (+1 m), walk route 2 (+-1.5 m), the hall entrance axis, the museum axis
    C.keep_poly([F2(127.2, side0), F2(132.8, side0), F2(132.8, 44), F2(127.2, 44)])
    for sl, m in C.G.line_cells(C.walk[1], 1.5):
        C.G.mark(C.keep, sl, m)
    C.keep_poly([F2(78.0, side0), F2(86.0, side0), F2(86.0, 21.5), F2(78.0, 21.5)])
    C.keep_poly([F2(60.0, 18.6), F2(104.0, 18.6), F2(104.0, 21.2), F2(60.0, 21.2)])   # along the hall front
    chk = dict(lots="any", keep=False, yard=True)
    # --- P8 museum forecourt (round 2, review U2-1 layout MUST 5: dressed edges, open middle, nothing loose) ----------
    # trees with grates in lines along the west, north and east edges; one bench between each pair of trees, facing the open
    # middle, in line with the row
    rows = [("W", [(110.8, 17.0), (110.8, 26.0), (110.8, 35.0)], F2.b),                 # west row, benches face +u
            ("N", [(117.0, 40.0), (123.5, 40.0), (137.0, 40.0), (143.5, 40.0), (149.5, 40.0)], fac_rd),
            ("E", [(149.6, 33.0), (149.6, 26.0), (149.6, 19.0), (149.6, 12.0)], F2.b + 180)]
    for name, pts, fb in rows:
        for u, o in pts:
            C.veg("street_tree", F2(u, o), R.uniform(5.5, 7.0), 2.2, 0, R.randint(0, 3), check=chk,
                  species=R.choice(["zelkova", "dogwood"]), grate=True)
        for (u0, o0), (u1, o1) in zip(pts[:-1], pts[1:]):
            if abs(u1 - u0) + abs(o1 - o0) > 9.0:       # the canopy gap in the north row
                continue
            um, om = (u0 + u1) / 2, (o0 + o1) / 2
            C.prop("Prop_Bench" if name != "E" else "Prop_Bench_B", F2(um, om), fb, R.randint(0, 2), check=chk, nudge=0.3)
    # flower beds: continuous runs along the low road-side walls (inside) and a closed ring round the willow
    for u in np.arange(110.0, 124.0, 1.0):
        C.veg("flower_bed", F2(u, side0 + 1.1), 0.45, 0.5, fac_in, R.randint(0, 3), check=chk)
    for u in np.arange(136.5, 151.0, 1.0):
        C.veg("flower_bed", F2(u, side0 + 1.1), 0.45, 0.5, fac_in, R.randint(0, 3), check=chk)
    for k in range(20):
        a = 18.0 * k
        q = F2(120.0, 20.0) + bdir(F2.b + a) * 3.0
        C.veg("flower_bed", q, 0.45, 0.5, F2.b + a, R.randint(0, 3), check=dict(chk, taken=False), ring="willow")
    # steel bollards along the west edge (hall side), 1.4 m apart; the canopy mouth keeps the v5 stone bollards
    for o in np.arange(side0 + 1.5, 16.5, 1.4):
        C.prop("Prop_SteelBollard", F2(108.6, o), F2.b, 0, check=chk, nudge=0.0)
    # eye-catcher by the pavement: the pole clock at the canopy mouth; phone booth and smoking stand in the corners, info board
    # beside the canopy, bus stop at the kerb
    C.prop("Prop_PoleClock", F2(125.4, 11.2), fac_rd, 0, check=chk, nudge=0.3)
    C.prop("Prop_PhoneBooth", F2(146.5, 11.4), fac_rd, 0, check=chk, text="公衆電話", nudge=0.3)
    C.prop("Prop_SmokingStand", F2(146.5, 38.0), fac_in, 0, check=chk, text="喫煙所", nudge=0.3)
    C.prop("Prop_InfoBoard", F2(134.8, 37.5), fac_rd, 3, check=chk, text="岩槻城下町 まち歩きマップ", nudge=0.3)
    # bicycle parking in a row behind the west road-side bed, nearest the pavement entrance (30-50 % full)
    for k in range(2):
        rk = C.prop("Prop_BicycleRack", F2(113.6 + 3.8 * k, 11.6), fac_rd, k, check=chk, slots=6, nudge=0.2)
        if rk:
            for i in range(R.randint(2, 4)):
                C.prop("Prop_Bicycle", F2(112.2 + 3.8 * k + i * 0.62, 11.8), fac_rd + 90, R.randint(0, 5),
                       in_rack=True, basket=R.random() < 0.6, nudge=0.0)
    # planter groups (2 planters + a bench beside them) at the edges: north-west and north-east corners, east of the canopy
    for (u, o, fp_) in ((114.0, 38.0, fac_rd), (140.2, 37.6, fac_rd), (147.6, 16.0, F2.b + 180)):
        for du in (-0.7, 0.7):
            q = F2(u + (du if fp_ == fac_rd else 0.0), o + (0.0 if fp_ == fac_rd else du))
            C.prop("Prop_Planter", q, fp_, R.randint(0, 2), check=chk, nudge=0.3)
    C.prop("Prop_BusStop", F2(144.0, pv + 0.45), fac_rd, 0, check=dict(chk, pave=True), text="本町二丁目 バス停", nudge=0.3)
    # one designed island east of the canopy (review U2-1 MUST 5 "edge band or a designed island"): a shade tree with a grate
    # and two benches back to back, so the 3 m axis and the canopy path stay clear
    if C.veg("street_tree", F2(140.0, 21.0), 6.5, 2.2, 0, R.randint(0, 3), check=chk, species="zelkova", grate=True, island=True):
        C.prop("Prop_Bench", F2(140.0, 22.3), fac_in, 0, check=chk, nudge=0.2)
        C.prop("Prop_Bench", F2(140.0, 19.7), fac_rd, 1, check=chk, nudge=0.2)
    # --- hall forecourt ---------------------------------------------------------------------------------------------
    for u in (62.0, 70.0, 94.0, 102.0):
        C.veg("street_tree", F2(u, 11.6), R.uniform(5.5, 6.5), 2.0, 0, R.randint(0, 3), check=chk, species="zelkova", grate=True)
        C.prop(R.choice(["Prop_Bench", "Prop_Bench_B"]), F2(u + 3.0, 12.2), fac_in, R.randint(0, 2), check=chk)
    for u in np.arange(59.0, 106.0, 1.2):
        if not (77.0 < u < 87.0):
            C.veg("flower_bed", F2(u, 18.0), 0.45, 0.5, fac_rd, R.randint(0, 3), check=chk)
    for u in np.arange(58.8, 106.0, 1.6):
        if not (77.5 < u < 86.5):
            C.prop("Prop_SteelBollard", F2(u, side0 + 0.45), fac_rd, 0, check=chk)
    C.prop("Prop_PoleClock", F2(76.0, 13.5), fac_rd, 1, check=chk)
    C.prop("Prop_InfoBoard", F2(88.5, 13.0), fac_rd, 4, check=chk, text="本町 地域案内")
    for k in range(3):
        rk = C.prop("Prop_BicycleRack", F2(66.0 + 3.6 * k, 15.8), fac_rd, k, check=chk, slots=6)
        if rk:
            for i in range(R.randint(2, 5)):
                C.prop("Prop_Bicycle", F2(64.7 + 3.6 * k + i * 0.6, 16.3), fac_rd + 90, R.randint(0, 5), in_rack=True,
                       basket=R.random() < 0.7)
    for u in (90.5, 98.0):
        C.prop("Prop_Planter", F2(u, 15.5), fac_rd, R.randint(0, 2), check=chk)
    C.prop("Prop_VendingMachine", F2(104.6, 12.0), fac_rd, 3, check=chk, color="white", lit=True, group="vm_hall")


# ====================================================================================================================
# pass 3: back land
# ====================================================================================================================
# round 2 (review U2-1 layout MUST 3): back land is >= 60 % houses (second-row A / B on flag lots or shared yards), J <= 25 %
MIX_U2 = {"A": 58, "B": 24, "E": 5, "C": 8, "F": 5}
J_MAX_SHARE = 0.22
DARK_MAX = 4          # buildings SHOULD 2: at most a few near-black galvalume_dark walls in the back land


def spec_j(R):
    w, d = round(R.uniform(4.5, 8.0), 2), round(R.uniform(5.0, 9.0), 2)
    return {"type": "J", "w": w, "d": d, "storeys": 1, "height": round(R.uniform(3.4, 4.8), 2),
            "roof": R.choice(["shed", "gable", "flat"]), "roof_color": R.choice(["grey", "grey", "dark_grey"]),
            "wall": R.choice(["siding_metal", "siding_metal", "siding_metal", "white_panel", "mortar_grey", "galvalume_dark"]),
            "ground": "garage_shutter",
            "front": {"wall": "none", "gate": "none", "parking_pad": False}, "shop": None, "setback": R.uniform(1.6, 3.0)}


def near_business(C, q, dist=22.0):
    """True near a shop, office or builder (J workshops belong to builder's yards next to the 工務店 / shops)."""
    for b in C.bl.BUILDINGS:
        if b.get("zone") == "core" and (b.get("shop") or b["type"] in ("F", "J")) and \
                np.linalg.norm(np.asarray(b["center"]) - q) < dist:
            return True
    return False


def nearest_road(C, q):
    best = None
    for r in C.bl.ROADS:
        if r["kind"] == "railway" or (r.get("zone") == "backdrop" and r["kind"] == "backdrop" and r.get("zone") != "core_edge"):
            continue
        line = r["_poly"].p
        d, _ = signed_dist_to_polyline(np.asarray([q]), line)
        if best is None or d[0] < best[0]:
            # nearest point on the line
            seg = np.diff(line, axis=0)
            P = line[:-1]
            t = np.clip(((q - P) * seg).sum(1) / np.maximum((seg * seg).sum(1), 1e-9), 0, 1)
            pts = P + seg * t[:, None]
            k = int(np.linalg.norm(pts - q, axis=1).argmin())
            best = (float(d[0]), pts[k], r)
    return best


def grid_bearing(C, q):
    """Facing of the nearest core building (the street grid around q)."""
    best, bf = 1e9, 0.0
    for b in C.bl.BUILDINGS:
        if b.get("zone") != "core" or b["type"] in ("G", "canopy"):
            continue
        dd = np.linalg.norm(np.asarray(b["center"]) - q)
        if dd < best:
            best, bf = dd, b["facing"]
    return bf


def pass_backland(C):
    bl = C.bl
    R = bl.rng("u2:backland")
    G = C.G
    # free space for plots: inside the core, off roads (+1 m), yards, lots, routes, keep zones, hard things, props
    def free_mask():
        lots_old = C.lotid > 0
        return (C.inside & ~C.hard & ~C.roadm & ~C.taken & ~C.route & ~C.keep & (C.yard == 0) & ~lots_old & ~C.bfoot)
    nb = 0
    fails = 0
    idx = 0
    C.failed_g = G.layer()
    while fails < 400:
        fm = free_mask()
        rad = ndimage.distance_transform_edt(fm) * RES
        rad[C.failed_g] = 0
        k = int(rad.argmax())
        i, j = divmod(k, G.W)
        rmax = rad[i, j]
        if rmax < 2.6:
            break
        q = G.xy(i, j)
        placed = place_plot(C, R, q, rmax, idx)
        if placed:
            idx += 1
            nb += placed == "bldg"
        else:
            fails += 1
            sl, m = G.disc_cells(q, max(1.0, rmax * 0.6))
            G.mark(C.failed_g, sl, m)
            continue
    print("fill_u2 backland: %d plots (%d buildings), %d misses" % (idx, nb, fails))


def place_plot(C, R, q, rmax, idx):
    bl = C.bl
    base = grid_bearing(C, q)
    nr = nearest_road(C, q)
    to_road = bearing_of(nr[1] - q) if nr else base
    # facing: the grid direction that points most towards the nearest road
    facs = [norm_b(base + k * 90) for k in range(4)]
    facs.sort(key=lambda fb: -float(bdir(fb) @ bdir(to_road)))
    roll = R.random()
    nb = STATS.get("bl_total", 0)
    nj = STATS.get("bldg:J", 0)
    j_ok = (nj + 1) <= J_MAX_SHARE * (nb + 1) + 0.5 and near_business(C, q)
    kinds = []
    if rmax >= 3.4:
        kinds = ["bldg", "lot"] if roll < 0.75 else ["lot", "bldg"]
        if j_ok:
            kinds.insert(1, "bldg_j")
    elif rmax >= 3.0:
        kinds = (["bldg_j"] if j_ok else []) + ["lot", "small"]
    else:
        kinds = ["lot", "small"]
    for kind in kinds:
        for fac in facs[:2] + facs[2:]:
            if kind.startswith("bldg"):
                if place_house(C, R, q, fac, small=(kind == "bldg_j"), idx=idx):
                    return "bldg"
            elif kind == "lot":
                if place_lot(C, R, q, fac):
                    return "lot"
            else:
                if place_small(C, R, q, fac):
                    return "small"
    return None


def place_house(C, R, q, fac, small, idx):
    bl = C.bl
    t = "J" if small else bl.pick(MIX_U2, R)
    if t == "J":
        sp = spec_j(R)
    else:
        sp = bl.spec(t, R, detailed=False)
        if t == "A":
            sp["w"], sp["d"] = min(sp["w"], 8.6), min(sp["d"], 9.5)
        if t == "C":
            sp["ground"], sp["shop"] = "garage_shutter", None
        if t == "F":
            n, note = U2_NAMES[idx % len(U2_NAMES)]
            sp["shop"] = {"name_ja": bl.name(n, "invented; small back-land business office (U2)"), "sign": "band",
                          "colors": ["white", "blue"]}
            sp["ground"] = "house"
        if t == "E":
            sp["w"], sp["d"] = min(sp["w"], 14.0), min(sp["d"], 10.0)
            sp["apartment_name"] = None
    if sp.get("wall") == "galvalume_dark" and STATS.get("dark_walls", 0) >= DARK_MAX:
        sp["wall"] = R.choice(["siding_metal", "mortar_beige", "white_panel"])
    w, d = sp["w"], sp["d"]
    yd = sp["setback"] if t != "J" else sp["setback"]
    yd = float(min(max(yd, 1.6), 4.4))
    f, rr = bdir(fac), bdir(fac + 90)
    for scale in (1.0, 0.88, 0.78):
        ww, dd = round(max(4.5, w * scale), 2), round(max(5.0, d * scale), 2)
        if t in ("A", "B") and (ww < 5.4 or dd < 6.2):
            continue
        for off in ((0, 0), (0, -1.5), (0, 1.5), (-1.5, 0), (1.5, 0), (0, -3.0)):
            # q is the centre of the whole plot (house + front yard); the house sits at the back
            pc = q + rr * off[0] + f * off[1]
            c = pc - f * (yd / 2)
            fp = rect_poly(c, (ww, dd), fac)
            plot = rect_poly(pc, (ww + 1.1, dd + yd + 0.8), fac)
            if not C.free(plot, roadm=True, lots=()):
                continue
            if not points_in_poly(fp, C.core).all():
                continue
            if bl.blocked(fp, 1.0) and not _only_soft_block(bl, fp):
                continue
            if not C.bldg_clear(fp, 0.6):
                continue
            path = find_path(C, pc + f * ((dd + yd + 1.0) / 2 + 0.2), plot)
            pad = bool(t in ("A", "B") and yd >= 3.6)
            front = {"wall": "none", "gate": "none", "parking_pad": pad}
            if t == "A":
                front = {"wall": R.choice(["block", "block_fence", "block"]), "gate": "slide" if R.random() < 0.4 else "none",
                         "parking_pad": pad}
            elif t == "E":
                front = {"wall": "block", "gate": "none", "parking_pad": False}
            bid = "b_u2_%s_%03d" % (t.lower(), sum(1 for b in bl.BUILDINGS if b.get("u2")) + 1)
            extra = {}
            if t == "E":
                extra["apartment_name"] = bl.name(bl.APT_POOL[bl.SHOP_IDX["apt"] % len(bl.APT_POOL)] + "II",
                                                  "invented; apartment block name (U2 back land)")
                bl.SHOP_IDX["apt"] += 1
            b = bl.add_building(bid, t, c, (ww, dd), fac, storeys=sp["storeys"], height=sp["height"], roof=sp["roof"],
                                roof_color=sp["roof_color"], wall=sp["wall"], ground=sp["ground"], front=front,
                                shop=sp.get("shop"), variant=R.randint(0, 9999), label="I", zone="core",
                                yard_depth=round(yd, 2), u2="backland",
                                notes=("type J one-storey workshop / storage building (U2 back land)" if t == "J"
                                       else "catalogue %s, second-row infill house (U2 back land)" % t), **extra)
            C.add_building_mask(b)
            C.m_add_building(b)
            C.add_front_wall(b)
            STATS["bldg:" + t] = STATS.get("bldg:" + t, 0) + 1
            STATS["bl_total"] = STATS.get("bl_total", 0) + 1
            if sp["wall"] == "galvalume_dark":
                STATS["dark_walls"] = STATS.get("dark_walls", 0) + 1
            # the plot: front yard keep-clear (pad / door), flag-lot path to the road, divider walls
            yc = c + f * (dd / 2 + yd / 2)
            C.keep_poly(rect_poly(yc, (ww, yd), fac))
            if path is not None:
                b["access"] = "passage"
                b["access_len_m"] = round(sum(float(np.linalg.norm(q2 - q1)) for q1, q2 in zip(path[:-1], path[1:])), 1)
                path_lots(C, b, path)
            else:
                b["access"] = "shared_yard"      # old blocks: reached across the neighbour's yard (RESEARCH_U2 4)
            # the plot itself is a lot (house + yard), so the ground under the yard is a garden / gravel yard, not base dirt
            yl = rect_poly(c + f * (dd / 2 + 0.1 + yd / 2), (ww + 1.0, yd - 0.1), fac)
            C.lot(yl, "garden" if t in ("A", "B", "C") and R.random() < 0.6 else "yard",
                  "front yard of %s (second-row %s)" % (bid, "workshop" if t == "J" else "house"), facing=norm_b(fac),
                  plot_of=bid, **({} if t in ("A", "B", "C") else {"paving": "gravel"}))
            # dividers first, then the yard props (review U2-1 layout MUST 1 a)
            kind, h = divider(R)
            for sg in (-1, 1):
                divider_run(C, R, kind, h, c + rr * sg * (ww / 2 + 0.5) + f * (dd / 2 + yd - 0.3),
                            c + rr * sg * (ww / 2 + 0.5) - f * (dd / 2 + 0.5))
            divider_run(C, R, kind, h, c - f * (dd / 2 + 0.5) - rr * (ww / 2 + 0.5), c - f * (dd / 2 + 0.5) + rr * (ww / 2 + 0.5))
            backland_yard(C, R, b, t, ww, dd, yd, c, f, rr, fac)
            return True
    return False


DIVIDERS = [("block", 45, 1.2), ("aluminium_fence", 30, 1.2), ("chainlink", 12, 1.2), ("hedge", 10, 1.4), ("bamboo_fence", 3, 1.5)]


def divider(R):
    """Plot-divider kind by the RESEARCH_U2 section 10 shares; block walls 0.8-1.6 m, some with a fence on top."""
    x = R.uniform(0, 100)
    for k, wgt, h in DIVIDERS:
        x -= wgt
        if x <= 0:
            if k == "block" and R.random() < 0.3:
                return "block_fence", 1.6
            if k == "block":
                return "block", R.choice([0.8, 1.0, 1.2, 1.4])
            return k, h
    return "block", 1.2


def divider_run(C, R, kind, h, a, b):
    """A divider wall, or a hedge (vegetation row, nature's Tree_Hedge) along the same line."""
    if kind != "hedge":
        return C.wall_run(a, b, kind, h, plot_divider=True)
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = float(np.linalg.norm(b - a))
    n = 0
    for k in range(int(L // 1.2)):
        q = a + (b - a) * ((k + 0.5) * 1.2 / L)
        if C.veg("hedge", q, h, 0.6, bearing_of(b - a), R.randint(0, 3), check=dict(lots=(), roadm=True), plot_divider=True):
            n += 1
    return n


def _only_soft_block(bl, fp):
    """bl.blocked() also counts the 'pin' squares of props; the placement raster already checked those."""
    return False


def find_path(C, start, block_poly, maxr=36.0, half=1.05):
    """Shortest passage (4-connected, 0.25 m cells, clear half-width `half`) from start to a road / pavement edge through free
    back land, u2 yards / car parks / pads. Returns a list of world points (start .. road) or None."""
    from collections import deque
    G = C.G
    w = G.win(start - maxr, start + maxr)
    if w is None:
        return None
    (i0, i1, j0, j1), _ = w
    sl = (slice(i0, i1), slice(j0, j1))
    lot_ok = C.lotid[sl] == 0
    for k in np.unique(C.lotid[sl]):
        if k > 0 and C.bl.LOTS[k - 1].get("u2") and C.bl.LOTS[k - 1]["use"] in ("yard", "car_park", "parking_pad"):
            lot_ok |= C.lotid[sl] == k
    roadish = C.road[sl] | C.pave[sl]
    pas = C.inside[sl] & ~C.hard[sl] & ~C.bfoot[sl] & ~C.taken[sl] & (C.yard[sl] == 0) & lot_ok & ~roadish
    bsl, bm = G.poly_cells(block_poly)
    if bsl is not None:
        tmp = np.zeros_like(C.hard)
        tmp[bsl][bm] = True
        pas &= ~tmp[sl]
    rr = int(round(half / RES))
    yy, xx = np.mgrid[-rr:rr + 1, -rr:rr + 1]
    st = (xx * xx + yy * yy) <= rr * rr
    core_ = ndimage.binary_erosion(pas, structure=st)
    goal = (ndimage.binary_dilation(roadish, iterations=rr + 2) | C.passage[sl]) & core_
    if not goal.any():
        return None
    H, W = core_.shape
    si, sj = G.ij(start)
    si, sj = si - i0, sj - j0
    best = None
    for di in range(-10, 11):
        for dj in range(-10, 11):
            a, b_ = si + di, sj + dj
            if 0 <= a < H and 0 <= b_ < W and core_[a, b_]:
                d = di * di + dj * dj
                if best is None or d < best[0]:
                    best = (d, a, b_)
    if best is None:
        return None
    prev = -np.ones(H * W, np.int64)
    s0 = best[1] * W + best[2]
    prev[s0] = s0
    dq = deque([s0])
    flat = core_.ravel()
    gflat = goal.ravel()
    end = None
    while dq:
        k = dq.popleft()
        if gflat[k]:
            end = k
            break
        a, b_ = divmod(k, W)
        for na, nb in ((a + 1, b_), (a - 1, b_), (a, b_ + 1), (a, b_ - 1)):
            if 0 <= na < H and 0 <= nb < W:
                n = na * W + nb
                if flat[n] and prev[n] < 0:
                    prev[n] = k
                    dq.append(n)
    if end is None:
        return None
    pts = []
    k = end
    while True:
        a, b_ = divmod(k, W)
        pts.append(G.xy(a + i0, b_ + j0))
        if k == s0:
            break
        k = prev[k]
    pts = pts[::-1]
    # extend the last point onto the road edge, simplify to corners
    if len(pts) * RES > maxr * 1.6:
        return None
    out = [np.asarray(start, float), pts[0]]
    for k in range(1, len(pts) - 1):
        d1 = pts[k] - pts[k - 1]
        d2 = pts[k + 1] - pts[k]
        if abs(d1[0] * d2[1] - d1[1] * d2[0]) > 1e-9:
            out.append(pts[k])
    out.append(pts[-1])
    e_i, e_j = G.ij(pts[-1])
    nr = None if C.passage[e_i, e_j] else nearest_road(C, pts[-1])
    if nr:
        v = nr[1] - pts[-1]
        ln = float(np.linalg.norm(v))
        r = nr[2]
        cl, crr = C.bl.road_clear_sides(r)
        edge = max(0.0, ln - max(cl, crr) + 0.2) if ln > 0 else 0
        if ln > 0:
            out.append(pts[-1] + v / ln * min(edge, 2.0))
    return out


def path_lots(C, b, pts, width=1.8):
    """Lots (use yard, concrete) along a passage polyline; marked keep-clear."""
    made = 0
    for a, q in zip(pts[:-1], pts[1:]):
        L = float(np.linalg.norm(q - a))
        if L < 0.3:
            continue
        mid = (a + q) / 2
        poly = rect_poly(mid, (width, L + width * 0.9), bearing_of(q - a))
        if not _path_ok2(C, poly):
            poly = rect_poly(mid, (width, L), bearing_of(q - a))
            if not _path_ok2(C, poly):
                continue
        sl_, m_ = C.G.poly_cells(poly)
        C.G.mark(C.passage, sl_, m_)
        C.lot(poly, "yard", "flag-lot path / private passage (路地状敷地) to %s, concrete" % b["id"], paving="concrete",
              access_for=b["id"])
        C.keep_poly(poly)
        made += 1
    return made


def _path_ok2(C, poly):
    c = np.asarray(poly, float).mean(0)
    big = c + (np.asarray(poly, float) - c) * 1.0
    e = np.asarray(poly, float)
    u = (e[1] - e[0]) / max(np.linalg.norm(e[1] - e[0]), 1e-9)
    v = (e[2] - e[1]) / max(np.linalg.norm(e[2] - e[1]), 1e-9)
    big = np.array([e[0] - u * 0.3 - v * 0.3, e[1] + u * 0.3 - v * 0.3, e[2] + u * 0.3 + v * 0.3, e[3] - u * 0.3 + v * 0.3])
    sl, m = C.G.poly_cells(big)
    if sl is None:
        return False
    if C.bfoot[sl][m].any() or C.hard[sl][m].any() or (C.yard[sl][m] > 0).any():
        return False
    lid = C.lotid[sl][m]
    return all(C.bl.LOTS[k - 1].get("u2") for k in np.unique(lid[lid > 0]))


def flag_path(C, b, front, f, ww):
    """路地状敷地: a 1.8 m path from the yard front to the nearest road straight ahead, when nothing is in the way."""
    G = C.G
    for L in np.arange(1.0, 30.0, 0.5):
        q = front + f * L
        i, j = G.ij(q)
        if not (0 <= i < G.H and 0 <= j < G.W):
            return
        if C.road[i, j] or C.pave[i, j]:
            if L < 1.5:
                return
            a, bq = front + f * 0.05, front + f * (L - 0.1)
            poly = rect_poly((a + bq) / 2, (1.8, float(np.linalg.norm(bq - a))), bearing_of(f))
            if C.free(poly, roadm=False, yard=False, lots=(), taken=True, keep=True) or _path_ok(C, poly):
                C.lot(poly, "yard", "flag-lot path (路地状敷地) to the back-land plot %s, concrete" % b["id"], paving="concrete",
                      access_for=b["id"])
                C.keep_poly(poly)
                b["access"] = "flag_path"
            return
        if C.hard[i, j] or C.bfoot[i, j] or C.lotid[i, j] > 0 or C.taken[i, j]:
            return


def _path_ok(C, poly):
    G = C.G
    sl, m = G.poly_cells(poly)
    if sl is None:
        return False
    return not (C.hard[sl][m].any() or C.bfoot[sl][m].any() or (C.lotid[sl][m] > 0).any() or C.taken[sl][m].any()
                or (C.yard[sl][m] > 0).any())


def backland_yard(C, R, b, t, ww, dd, yd, c, f, rr, fac):
    """A few things behind / beside a back-land house: laundry pole, shed, AC-side bins, water barrel."""
    back = c - f * (dd / 2 + 0.9)
    chk = dict(lots="any", yard=True)
    if t in ("A", "B", "C"):
        if R.random() < 0.5:
            C.prop(R.choice(["Prop_LaundryPole", "Prop_LaundryPole", "Prop_LaundryPole_B"]), back + rr * R.uniform(-1, 1), fac,
                   R.randint(0, 2), check=chk)
        if R.random() < 0.45:
            C.prop(R.choice(["Prop_Shed", "Prop_Shed_B"]), c + rr * (ww / 2 + 1.15) - f * (dd / 2 - 1.0), fac + 90, R.randint(0, 1),
                   check=chk)
        if R.random() < 0.6:     # pot cluster by the door of the second-row house (RESEARCH_U2 10)
            C.veg("potted_cluster", c + f * (dd / 2 + 0.45) + rr * (ww / 2 - 0.5), 0.7, 0.6, fac, R.randint(0, 3), check=chk)
        if R.random() < 0.4:
            C.prop("Prop_Bicycle", c + f * (dd / 2 + 0.55) - rr * (ww / 2 - 1.2), fac + 90, R.randint(0, 5), check=chk)
    elif t == "J":
        if R.random() < 0.5:     # one forgotten object at a workshop (review U2-1 SHOULD 1)
            sp = R.choice(["Prop_TireStack", "Prop_Pallets", "Prop_BlueSheet"])
            C.prop(sp, c + rr * (ww / 2 + 0.45 + KS.kit_size(sp)[0] / 2) + f * (dd / 2 - 1.0), fac, R.randint(0, 2), check=chk)


def place_lot(C, R, q, fac):
    """Vegetable plot / small monthly car park / garden / gravel yard / concrete pad with carport."""
    bl = C.bl
    f, rr = bdir(fac), bdir(fac + 90)
    roll = R.random()
    if roll < 0.32:
        use, sizes = "vegetable_plot", [(10.0, 8.0), (8.0, 6.5), (6.5, 5.5)]
    elif roll < 0.52:
        use, sizes = "car_park", [(12.5, 11.0), (10.0, 11.0), (7.5, 11.0)]
    elif roll < 0.72:
        use, sizes = "garden", [(8.0, 6.0), (6.0, 5.0), (4.5, 4.0)]
    elif roll < 0.86:
        use, sizes = "yard", [(7.0, 6.0), (5.5, 5.0), (4.0, 4.0)]
    else:
        use, sizes = "parking_pad", [(6.0, 6.0), (3.4, 6.0)]
    for w, d in sizes:
        for off in ((0, 0), (0, -1.0), (0, 1.0), (-1.0, 0), (1.0, 0)):
            c = q + rr * off[0] + f * off[1]
            poly = rect_poly(c, (w, d), fac)
            if not C.free(rect_poly(c, (w + 0.6, d + 0.6), fac), roadm=True, lots=()):
                continue
            outline = poly if use != "car_park" else np.array([poly[2], poly[3], poly[0], poly[1]])   # bay row on edge 0
            lot = C.lot(outline, use, {"vegetable_plot": "back-land vegetable plot (家庭菜園)", "car_park": "monthly car park (月極駐車場)",
                                       "garden": "back garden", "yard": "gravel yard", "parking_pad": "concrete pad with carport"}[use],
                        facing=norm_b(fac), **({"paving": "gravel"} if use == "yard" else {"paving": "concrete"} if use == "parking_pad" else {}))
            lid = lot["id"]
            # dividers first (review U2-1 layout MUST 1 a): back and one side
            kind, h = divider(R)
            if use == "car_park":
                kind, h = "chainlink", 1.2
            divider_run(C, R, kind, h, c - f * (d / 2 + 0.25) - rr * (w / 2), c - f * (d / 2 + 0.25) + rr * (w / 2))
            sg = 1 if R.random() < 0.5 else -1
            divider_run(C, R, kind, h, c + rr * sg * (w / 2 + 0.25) - f * (d / 2), c + rr * sg * (w / 2 + 0.25) + f * (d / 2))
            if use == "vegetable_plot":
                veg_plot_contents(C, R, c, f, rr, w, d, fac, lid)
            elif use == "car_park":
                nb = int(w // 2.5)
                lot["bays"] = nb
                lot["bay_edge"] = 0
                lot["bay_pitch"] = 2.5
                # 月極: 70-90 % full at dusk (RESEARCH_U2 8)
                full = set(R.sample(range(nb), max(1, int(round(R.uniform(0.7, 0.9) * nb)))))
                for k in range(nb):
                    x = -w / 2 + 1.25 + 2.5 * k
                    C.prop("Prop_WheelStop", c + rr * x - f * (d / 2 - 0.8), fac, 0, lot=lid)
                    if k in full:
                        kit = "Prop_KeiCar" if R.random() < 0.7 else "Prop_Minivan"
                        hl = bl.CAR_ENVELOPE[kit][1] / 2
                        C.prop(kit, c + rr * x - f * (d / 2 - 0.55 - hl), fac, R.randint(0, 9), color=R.choice(CAR_COLORS), lot=lid,
                               nudge=0.3)
                C.prop("Prop_ParkingSignWhite", c + rr * (w / 2 - 0.4) + f * (d / 2 - 0.3), fac, 0, text="月極駐車場", lot=lid, nudge=0.4)
                C.veg("tall_weeds", c - rr * (w / 2 - 0.5) + f * (d / 2 - 0.6), 0.7, 0.9, 0, R.randint(0, 5), lot=lid)
                C.keep_poly(poly)
            elif use == "garden":
                garden_contents(C, R, c, f, rr, w, d, fac, lid)
            elif use == "yard":
                yard_contents(C, R, c, f, rr, w, d, fac, lid)
            elif use == "parking_pad":
                if w >= 5.0:
                    cpt = C.prop("Prop_Carport", c - rr * (w / 4), fac, R.randint(0, 1), lot=lid, nudge=0.4)
                    kit = "Prop_KeiCar" if R.random() < 0.7 else "Prop_Minivan"
                    # the car stands under the roof, 0.4 m away from the post line (posts on the carport's kit +X side)
                    cq = (np.array([cpt["pos"][0], cpt["pos"][2]]) if cpt else c - rr * (w / 4)) - bdir(fac - 90) * 0.4
                    C.prop(kit, cq, fac + (180 if R.random() < 0.5 else 0), R.randint(0, 9), color=R.choice(CAR_COLORS), lot=lid,
                           nudge=0.3)
                    C.prop(R.choice(["Prop_Shed", "Prop_Shed_B"]), c + rr * (w / 4) - f * (d / 2 - 0.8), fac, R.randint(0, 1), lot=lid)
                    if R.random() < 0.5:
                        C.prop("Prop_Scooter", c + rr * (w / 4) + f * 0.8, fac + 90, R.randint(0, 2), lot=lid)
                else:
                    C.prop("Prop_KeiCar", c, fac, R.randint(0, 9), color=R.choice(CAR_COLORS), lot=lid, nudge=0.3)
                C.keep_poly(poly)
            return True
    return False


def garden_contents(C, R, c, f, rr, w, d, fac, lid):
    chk = dict(lots="any", yard=True, keep=True)
    C.veg("garden_mix", c - f * (d / 2 - 1.0) + rr * R.uniform(-w / 4, w / 4), 1.1, 0.75, fac, R.randint(0, 3), lot=lid, check=chk)
    if w >= 3.5 and d >= 3.5:
        C.veg(R.choice(["pine_niwaki", "shrub", "broadleaf", "shrub"]), c + rr * (w / 2 - 1.2) - f * (d / 2 - 1.3),
              R.uniform(2.0, 3.5), 1.0, fac, R.randint(0, 3), lot=lid, check=chk)
    if w >= 3.0:
        C.veg("flower_bed", c + f * (d / 2 - 0.6) - rr * (w / 4), 0.5, 0.5, fac, R.randint(0, 3), lot=lid, check=chk)
        C.veg("flower_bed", c + f * (d / 2 - 0.6) + rr * (w / 4), 0.5, 0.5, fac, R.randint(0, 3), lot=lid, check=chk)
    C.veg("potted_cluster", c - rr * (w / 2 - 0.7) + f * 0.3, 0.6, 0.6, fac, R.randint(0, 3), lot=lid, check=chk)
    if w * d > 30 and R.random() < 0.35:
        C.prop(R.choice(["Prop_LaundryPole", "Prop_LaundryPole_B"]), c + f * 0.5, fac, R.randint(0, 2), lot=lid, check=chk)


def yard_contents(C, R, c, f, rr, w, d, fac, lid):
    """Gravel yard: a shed, at most one heap, maybe a barrel or a laundry stand (review U2-1 SHOULD 1: 1 junk item per yard)."""
    chk = dict(lots="any", yard=True, keep=True)
    if min(w, d) >= 2.2 and R.random() < 0.7:
        C.prop(R.choice(["Prop_Shed", "Prop_Shed_B"]), c - f * (d / 2 - 0.8) - rr * (w / 2 - 1.3), fac, R.randint(0, 1), lot=lid,
               check=chk)
    r = R.random()
    if r < 0.3:
        C.prop(R.choice(["Prop_Pallets", "Prop_TireStack", "Prop_BlueSheet"]), c - f * (d / 2 - 1.0) + rr * (w / 2 - 1.2),
               fac + R.uniform(-15, 15), R.randint(0, 2), lot=lid, check=chk)
    elif r < 0.5:
        C.prop("Prop_WaterBarrel", c + f * (d / 2 - 0.6) - rr * (w / 2 - 0.5), fac, R.randint(0, 1), lot=lid, check=chk)
    elif r < 0.75 and w * d > 16:
        C.prop(R.choice(["Prop_LaundryPole", "Prop_LaundryPole_B"]), c, fac, R.randint(0, 2), lot=lid, check=chk)
    C.veg("tall_weeds", c + f * (d / 2 - 0.7) + rr * (w / 2 - 0.8), 0.7, 0.9, 0, R.randint(0, 5), lot=lid)


def place_small(C, R, q, fac):
    f, rr = bdir(fac), bdir(fac + 90)
    chk = dict(lots=(), yard=False, roadm=True)
    roll = R.random()
    if roll < 0.3:
        if C.prop(R.choice(["Prop_Shed", "Prop_Shed_B"]), q, fac, R.randint(0, 1), check=chk):
            return True
    elif roll < 0.5:
        if C.veg("garden_mix", q, 1.0, 0.75, fac, R.randint(0, 3), check=chk):
            return True
    elif roll < 0.65:
        if C.prop(R.choice(["Prop_LaundryPole", "Prop_LaundryPole_B"]), q, fac, R.randint(0, 2), check=chk):
            return True
    return bool(C.veg("tall_weeds", q, R.uniform(0.6, 1.1), 1.1, R.uniform(0, 360), R.randint(0, 5), check=chk))


# ====================================================================================================================
# pass 4: building fronts
# ====================================================================================================================
def zones_forbidden(b, w, cars_local):
    """Local x intervals (from the building centre, along +rr) to keep clear: door candidates, the pad, the garage shutter."""
    t = b["type"]
    out = []
    pad = (b.get("front") or {}).get("parking_pad")
    if t in ("A", "J"):
        out += [(w / 2 - 1.95, w / 2), (-w / 2, -w / 2 + 1.95)]
    if t == "B":
        out += [(-w / 2, w / 2 * 0.1)] if True else []
        out += [(-w / 2, -w / 2 + 0.3), (w / 2 - 0.3, w / 2)]
    if pad:
        if cars_local:
            xs = [x for x, _ in cars_local]
            sg = 1 if np.mean(xs) > 0 else -1
            out.append((w / 2 - 3.1, w / 2) if sg > 0 else (-w / 2, -w / 2 + 3.1))
            for x, hwid in cars_local:
                out.append((x - hwid - 0.4, x + hwid + 0.4))
        else:
            out += [(w / 2 - 3.1, w / 2), (-w / 2, -w / 2 + 3.1)]
    if t == "C" and b.get("ground") == "garage_shutter":
        sw = float(b.get("shutter_width", min(3.5, w - 1.0)))
        out.append((-sw / 2 - 0.3, sw / 2 + 0.3))
    if t in ("C", "D", "F", "E") and b.get("ground") != "garage_shutter":
        out.append((-w / 2 + 0.95, w / 2 - 0.95))      # shop fronts / lobbies / pilotis: only the ends
    if t == "J":
        out.append((-w / 2 + 0.6, w / 2 - 0.6))
    return out


def allowed(x, half, zones, w):
    if x - half < -w / 2 + 0.3 or x + half > w / 2 - 0.3:
        return False
    return all(x + half <= a or x - half >= b for a, b in zones)


HOUSE_ITEMS = [("potted_cluster", "veg", 0.6), ("garden_mix", "veg", 0.75), ("flower_bed", "veg", 0.5),
               ("green_curtain", "veg", 0.9), ("Prop_TrashBin", "prop", 0.25), ("Prop_TrashBin_B", "prop", 0.3),
               ("Prop_Mailbox", "prop", 0.2), ("Prop_HoseReel", "prop", 0.25), ("Prop_EntranceLight", "prop", 0.12),
               ("Prop_Bicycle", "prop", 0.35), ("Prop_Scooter", "prop", 0.4), ("Prop_WaterBarrel", "prop", 0.3),
               ("potted", "veg", 0.3)]
SHOP_ITEMS = [("Prop_Nobori", 0.25), ("Prop_Nobori_B", 0.25), ("Prop_ABoard", 0.28), ("Prop_ShopRack", 0.62), ("Prop_Crates", 0.25),
              ("potted_cluster", 0.6)]
APT_ITEMS = [("Prop_RecycleCage", 0.78), ("Prop_Mailbox", 0.2), ("Prop_Scooter", 0.4), ("Prop_Scooter", 0.4), ("potted_cluster", 0.6),
             ("Prop_TrashBin_B", 0.3)]


def pass_fronts(C):
    bl = C.bl
    R = bl.rng("u2:fronts")
    cars = [p for p in bl.PROPS if p["kit"] in bl.CAR_ENVELOPE]
    n_items = 0
    for b in list(bl.BUILDINGS):
        if b.get("zone") != "core" or b["type"] in ("G", "H", "I_station", "bell_tower", "canopy"):
            continue
        if b["type"] == "J":
            c, f, rr = bl.bframe(b)
            w, d = b["size"]
            face = c + f * d / 2
            for x in (-w / 2 + 0.3, w / 2 - 0.3):
                n_items += bool(C.veg("potted", face + rr * x + f * 0.4, 0.7, 0.3, b["facing"], R.randint(0, 5),
                                      check=dict(yard=True, lots="any", keep=True), front_of=b["id"]))
            continue
        c, f, rr = bl.bframe(b)
        w, d = b["size"]
        yd = float(b.get("yard_depth", 1.0) or 0.0)
        face = c + f * d / 2
        cl = []
        for p in cars:
            q = np.array([p["pos"][0], p["pos"][2]]) - face
            x, y = float(q @ rr), float(q @ f)
            if abs(x) < w / 2 + 1.0 and -0.5 < y < yd + 1.0:
                cl.append((x, 1.0))
        zones = zones_forbidden(b, w, cl)
        walled = (b.get("front") or {}).get("wall") in ("block", "block_fence")
        ymax = min(3.0, (yd - 0.45) if walled else (yd + 0.4 - 0.05))
        t = b["type"]
        chk = dict(yard=True, lots="any", keep=True, pave=False)
        if t in ("C", "D", "F") and b.get("shop"):
            n_items += shop_front(C, R, b, c, f, rr, w, yd, face, zones, ymax)
            continue
        if t == "E":
            want = [it for it in APT_ITEMS]
            R.shuffle(want)
            target = max(2, int(round(R.uniform(2.6, 4.6) * w / 10.0)))
        else:
            # house fronts by RESEARCH_U2 10 shares (review U2-1 layout SHOULD 1 / 3): pot cluster at 80 %, mailbox, bicycle at
            # every second house, scooter 13 %, green curtain 8 %, gate light, hose reel; no water barrels, no bins on Route 122
            r122 = str(b.get("frontage", "")).startswith("r122")
            want = []
            for name_, kind, half, p_ in (("green_curtain", "veg", 0.9, 0.14), ("potted_cluster", "veg", 0.6, 0.8), ("Prop_Mailbox", "prop", 0.2, 0.7),
                                          ("Prop_Bicycle", "prop", 0.35, 0.5), ("Prop_EntranceLight", "prop", 0.12, 0.55 if walled else 0.0),
                                          ("Prop_Scooter", "prop", 0.4, 0.24),
                                          ("Prop_HoseReel", "prop", 0.25, 0.3), ("garden_mix", "veg", 0.75, 0.35),
                                          ("flower_bed", "veg", 0.5, 0.3), ("Prop_TrashBin", "prop", 0.25, 0.0 if r122 else 0.2),
                                          ("potted", "veg", 0.3, 0.45), ("Prop_WaterBarrel", "prop", 0.3, 0.03)):
                if R.random() < p_:
                    want.append((name_, kind, half))
            target = max(2, int(round(R.uniform(3.0, 5.0) * w / 10.0)))
        placed = 0
        xs = list(np.arange(-w / 2 + 0.5, w / 2 - 0.45, 0.45))
        for item in want:
            if placed >= target:
                break
            if len(item) == 2:
                name_, half = item
                kind = "veg" if not name_.startswith("Prop_") else "prop"
            else:
                name_, kind, half = item
            R.shuffle(xs)
            for x in xs:
                if not allowed(x, half, zones, w):
                    continue
                if kind == "prop":
                    kd = KS.kit_size(name_)[1]
                    if name_ in ("Prop_Bicycle", "Prop_Scooter"):
                        kd = 0.65
                    y = (1.0 if t == "E" else 0.3) + kd / 2
                    if y + kd / 2 > ymax + 0.05:
                        break
                    q = face + rr * x + f * y
                    fac = b["facing"] + (90 if name_ in ("Prop_Bicycle", "Prop_Scooter") else 0)
                    bm = 0.6 if name_ in ("Prop_Bicycle", "Prop_Scooter", "Prop_TrashBin", "Prop_TrashBin_B") else 0.45
                    if C.prop(name_, q, fac, R.randint(0, 3), check=chk, front_of=b["id"], nudge=0.2, bmargin=bm):
                        placed += 1
                        break
                else:
                    rad = {"potted_cluster": 0.6, "garden_mix": 0.7, "flower_bed": 0.5, "green_curtain": 0.3, "potted": 0.3}[name_]
                    dep = 0.4 if name_ in ("flower_bed", "green_curtain") else 2 * rad
                    if 0.25 + dep > ymax + 0.05:
                        break
                    q = face + rr * x + f * (0.2 + dep / 2)
                    h = {"potted_cluster": 0.7, "garden_mix": 1.0, "flower_bed": 0.5, "green_curtain": 2.2, "potted": 0.8}[name_]
                    if C.veg(name_, q, h, rad, b["facing"], R.randint(0, 3), check=chk, front_of=b["id"]):
                        placed += 1
                        break
        if placed < 2:
            # narrow strips and pad fronts: a pot or a mailbox at the facade corners
            extra_x = [x for x in np.arange(-w / 2 + 0.4, w / 2 - 0.35, 0.5) if allowed(x, 0.3, zones, w)]
            for x in [-w / 2 + 0.4, w / 2 - 0.4, -w / 2 + 0.8, w / 2 - 0.8] + extra_x:
                if placed >= 2:
                    break
                q = face + rr * x + f * 0.42
                if ymax >= 0.75 and C.veg("potted", q, 0.6, 0.25, b["facing"], R.randint(0, 5), check=chk, front_of=b["id"],
                                          at="corner"):
                    placed += 1
                    continue
                kit = R.choice(["Prop_Mailbox", "Prop_HoseReel"])
                kd = KS.kit_size(kit)[1]
                g0 = 1.0 if t == "E" else 0.3
                q = face + rr * x + f * (g0 + kd / 2)
                if g0 + kd <= ymax + 0.05 and C.prop(kit, q, b["facing"], R.randint(0, 3), check=chk, front_of=b["id"], at="corner",
                                                     nudge=0.2, bmargin=0.45):
                    placed += 1
        n_items += placed
    print("fill_u2 fronts: %d items" % n_items)


def shop_front(C, R, b, c, f, rr, w, yd, face, zones, ymax):
    """Shop fronts by RESEARCH_U2 2 / 10 (review U2-1 layout MUST 6). Open shops (glass fronts, D shop houses): 2-4 nobori
    1.2-1.5 m apart at the kerb side of the shop's own frontage (1.2 m path kept), an A-board, racks / crates and pots at the
    facade ends (the glass door's bay is not known to the layout: the middle stays free), 1-3 bicycles. Shuttered shops: 0-2."""
    bl = C.bl
    open_ = b.get("ground") == "shop_glass" or b["type"] == "D"
    r = next((x for x in bl.ROADS if x["id"] == b.get("frontage")), None)
    gap, pave_w = None, 0.0
    if r is not None:
        dd, side = signed_dist_to_polyline(np.asarray([face]), r["_poly"].p)
        cl_, cr_ = bl.road_clear_sides(r)
        hw = r["width"] / 2
        gap = float(dd[0]) - hw                                   # facade -> carriageway edge
        pave_w = (cl_ if side[0] > 0 else cr_) - hw
    placed = 0
    chk_p = dict(yard=True, lots="any", keep=True, pave=True)
    chk = dict(yard=True, lots="any", keep=True, pave=False)
    ends = [-w / 2 + 0.75, w / 2 - 0.75]
    R.shuffle(ends)
    if not open_:
        for x in ends + [-w / 2 + 0.45, w / 2 - 0.45]:
            if placed >= 2:
                break
            kit = R.choice(["Prop_Crates", "Prop_Nobori", "potted", "potted"])
            if kit == "potted":
                placed += bool(C.veg("potted", face + rr * x + f * 0.45, 0.7, 0.3, b["facing"], R.randint(0, 5), check=chk,
                                     front_of=b["id"]))
            else:
                kd = KS.kit_size(kit)[1]
                if 0.3 + kd <= max(ymax, yd - 0.05):
                    placed += bool(C.prop(kit, face + rr * x + f * (0.3 + kd / 2), b["facing"], R.randint(0, 3), check=chk,
                                          front_of=b["id"], nudge=0.2, bmargin=0.6 if kit == "Prop_Bicycle" else 0.25))
        return placed
    # --- nobori row at the kerb side
    if gap is not None:
        if pave_w >= 1.75:
            yk = gap - 0.32                    # on the pavement, at the kerb
        elif pave_w <= 0.01 and gap - yd >= 0.25:
            yk = gap - 0.42                    # no pavement: at the road edge, off the carriageway
        else:
            yk = None
        n = R.randint(2, 4)
        if yk is not None and yk > 0.3:
            pitch = R.uniform(1.2, 1.5)
            x0 = R.choice([-1, 1]) * (w / 2 - 0.5)
            sgn = -np.sign(x0)
            k = 0
            for i in range(8):
                if k >= n:
                    break
                x = x0 + sgn * pitch * i
                if abs(x) > w / 2 - 0.3:
                    break
                if C.prop(R.choice(["Prop_Nobori", "Prop_Nobori_B"]), face + rr * x + f * yk, b["facing"], R.randint(0, 3),
                          check=chk_p, front_of=b["id"], nudge=0.15, bmargin=0.25, text=R.choice(["営業中", "氷", "冷やし中華", "大売出し"])):
                    k += 1
            placed += k
            # A-board at the kerb line beside the flags, or at the facade end
            xa = x0 + sgn * pitch * (k + 0.3)
            if abs(xa) < w / 2 - 0.3 and R.random() < 0.7:
                placed += bool(C.prop("Prop_ABoard", face + rr * xa + f * yk, b["facing"], R.randint(0, 3), check=chk_p,
                                      front_of=b["id"], nudge=0.2, bmargin=0.25))
    # --- racks / crates / pots / bicycles at the facade ends (strip or the back edge of a wide pavement)
    back_y = None
    if gap is not None and pave_w >= 3.0:
        back_y = gap - pave_w + 0.05            # back edge of a wide pavement (Pref Rd 2: 4 m, 2.4 m+ stay free)
    for x in ends:
        for kit in (R.choice(["Prop_ShopRack", "Prop_Crates", "Prop_ShopRack"]), "potted_cluster", "Prop_Bicycle"):
            if kit == "potted_cluster":
                q = face + rr * (x + (0.0 if x < 0 else 0.0)) + f * 0.55
                if ymax >= 1.0 and C.veg("potted_cluster", q, 0.7, 0.5, b["facing"], R.randint(0, 3), check=chk, front_of=b["id"]):
                    placed += 1
                    break
                continue
            kd = KS.kit_size(kit)[1] if kit != "Prop_Bicycle" else 0.65
            fac = b["facing"] + (90 if kit == "Prop_Bicycle" else 0)
            ys = []
            if 0.3 + kd <= max(ymax, yd - 0.05):
                ys.append((0.3 + kd / 2, chk))
            if back_y is not None:
                ys.append((back_y + kd / 2, chk_p))
            ok = False
            for y, ck in ys:
                xx = x if kit != "Prop_Bicycle" else x * (w / 2 - 1.1) / max(abs(x), 1e-6)
                if C.prop(kit, face + rr * xx + f * y, fac, R.randint(0, 3), check=ck, front_of=b["id"], nudge=0.2,
                          bmargin=0.6 if kit == "Prop_Bicycle" else 0.25):
                    placed += 1
                    ok = True
                    break
            if ok and kit != "Prop_Bicycle":
                continue
    return placed


# ====================================================================================================================
# pass 5: roadside
# ====================================================================================================================
ROADSIDE = {   # kit: (spacing per road, m, jitter, roads); RESEARCH_U2 sections 5 and 10
    "Prop_HydrantSign": (120.0, 20.0, ("route122", "pref2", "railway_road", "lane")),
    "Prop_FireExtBox": (110.0, 15.0, ("route122", "pref2", "railway_road", "lane")),
    "Prop_RecycleCage": (55.0, 12.0, ("railway_road", "lane")),
    "Prop_UtilityBox": (90.0, 10.0, ("pref2",)),
}


def pass_roadside(C):
    bl = C.bl
    R = bl.rng("u2:roadside")
    core_roads = [r for r in bl.ROADS if r["kind"] in ("route122", "pref2", "railway_road", "lane")
                  and r.get("zone", "core") in ("core", "core_edge")]
    for kit, (spacing, jit, kinds) in ROADSIDE.items():
        kd = KS.kit_size(kit)[1]
        for r in core_roads:
            if r["kind"] not in kinds:
                continue
            pl = r["_poly"]
            hw = r["width"] / 2
            s = R.uniform(0.25, 0.75) * spacing
            sides = [("L", -1, "sidewalk_left"), ("R", 1, "sidewalk_right")]
            k = R.randint(0, 1)
            while s < pl.length - 3:
                placed = False
                for ds in (0.0, 2.0, -2.0, 4.0, -4.0, 6.0, -6.0, 8.0, 10.0, 12.0):
                    for side, sg, key in (sides[k % 2], sides[(k + 1) % 2]):
                        ss = s + ds
                        if not (2.0 < ss < pl.length - 2.0):
                            continue
                        p, tan = pl.at(ss)
                        nrm = np.array([tan[1], -tan[0]]) * sg
                        sw = r.get(key)
                        wid = float(sw["width"]) if sw else 0.0
                        if kit == "Prop_HydrantSign":     # round 2: 0.35 m off the kerb line (clear of the carriageway band)
                            offs = ([hw + 0.35, hw + wid + 0.2] if wid >= 1.7 else [hw + wid + 0.2] if wid > 0
                                    else [hw + 0.35, hw + 0.55])
                        elif wid - 1.25 >= kd + 0.15:
                            offs = [hw + 0.15 + kd / 2]               # kerb side of a wide pavement
                        elif wid > 0:
                            offs = [hw + wid + 0.12 + kd / 2]         # just behind a narrow pavement
                        else:
                            offs = [hw + 0.25 + kd / 2, hw + 0.45 + kd / 2]   # lane edge, off the carriageway
                        fac = bearing_of(-nrm) if kit != "Prop_HydrantSign" else bearing_of(-nrm) + 90
                        for o in offs:
                            q = p + nrm * o
                            onpave = wid > 0 and o - kd / 2 < hw + wid
                            poly = KS.prop_rect(kit, q, fac, pad=0.1)
                            if not C.free(poly, pave=onpave, yard=(kit == "Prop_HydrantSign"), lots="any", keep=False):
                                continue
                            if C.near_facade(q, 0.6 + kd / 2):
                                continue
                            extra = {"Prop_HydrantSign": {"text": "消火栓"}, "Prop_FireExtBox": {"text": "消火器"},
                                     "Prop_RecycleCage": {"net_color": "green", "note": "garbage station, empty at dusk"},
                                     "Prop_UtilityBox": {}}[kit]
                            if C.prop(kit, q, fac, R.randint(0, 2), u2_roadside=True, road=r["id"], **extra):
                                placed = True
                                break
                        if placed:
                            break
                    if placed:
                        break
                k += 1
                s += spacing + R.uniform(-jit, jit)
    # weeds at wall bases (both sides), vines on some block walls
    Rw = bl.rng("u2:wallweeds")
    for w in list(bl.WALLS):
        pts = np.asarray(w["polyline"], float)
        if w["kind"] in ("guardrail", "hoarding", "low_stone"):
            continue
        for a, b in zip(pts[:-1], pts[1:]):
            L = float(np.linalg.norm(b - a))
            if L < 1.0:
                continue
            u = (b - a) / L
            nrm = np.array([u[1], -u[0]])
            s = Rw.uniform(0.5, 2.5)
            while s < L - 0.3:
                sg = 1 if Rw.random() < 0.5 else -1
                q = a + u * s + nrm * sg * 0.35
                if C.free(np.array([q + [-.25, -.25], q + [.25, -.25], q + [.25, .25], q + [-.25, .25]]), taken=False,
                          lots="any", yard=True, keep=True, pave=False) or _soft_ok(C, q):
                    C.veg("weeds", q, Rw.uniform(0.25, 0.6), Rw.uniform(0.4, 0.7), 0, Rw.randint(0, 5), at_wall=w["id"])
                s += Rw.uniform(2.5, 5.0)
            if w["kind"] in ("block", "block_fence", "board") and Rw.random() < 0.3 and L > 2.5:
                q = a + u * (L * Rw.uniform(0.3, 0.7)) + nrm * 0.12
                C.veg("vine_wall", q, min(float(w["height"]), 1.8), 1.0, bearing_of(nrm), Rw.randint(0, 3), on_wall=w["id"], length=2.0)


def _soft_ok(C, q):
    i, j = C.G.ij(q)
    return (0 <= i < C.G.H and 0 <= j < C.G.W and C.inside[i, j] and not C.road[i, j] and not C.pave[i, j]
            and not C.route[i, j] and not C.bfoot[i, j])


# ====================================================================================================================
# pass 6 (round 2): tile the open ground that is still in no lot into plots (review U2-1 layout MUST 2 / MUST 4)
# ====================================================================================================================
def unlotted_mask(C):
    """audit_empty.py 'unlotted' on the 0.5 m metric raster: open ground in no lot, off the pavement band, > 2 m from a
    building, not the mound."""
    bl, M = C.bl, C.M
    open_g = C.m_inside & ~C.m_road & ~C.m_bldg & ~C.m_rail & C.m_reach
    lotm = M.layer()
    for lot in bl.LOTS:
        if lot["use"] != "railway_land":
            sl, m = M.poly_cells(lot["outline"])
            M.mark(lotm, sl, m)
    walk = M.layer()
    for r in bl.ROADS:
        if r["kind"] == "railway":
            continue
        swm = max([(sw or {}).get("width", 0.0) for sw in (r.get("sidewalk_left"), r.get("sidewalk_right"))] + [0.0])
        for sl, m in M.line_cells(r["_poly"].p, r["width"] / 2.0 + swm + 0.3):
            M.mark(walk, sl, m)
    near = ndimage.binary_dilation(C.m_bldg, iterations=int(2.0 / MRES))
    mound = M.layer()
    sl, m = M.poly_cells(bl.MOUND["outline"])
    M.mark(mound, sl, m)
    return open_g & ~lotm & ~walk & ~near & ~mound, open_g


def max_rect(A):
    """Largest all-True axis-aligned rectangle of a boolean matrix: (area, i0, i1, j0, j1) (end exclusive)."""
    H, W = A.shape
    h = np.zeros(W, int)
    best = (0, 0, 0, 0, 0)
    for i in range(H):
        h = np.where(A[i], h + 1, 0)
        st = []
        for j in range(W + 1):
            cur = h[j] if j < W else 0
            start = j
            while st and st[-1][1] >= cur:
                s0, hh = st.pop()
                area = hh * (j - s0)
                if area > best[0]:
                    best = (area, i - hh + 1, i + 1, s0, j)
                start = s0
            st.append((start, cur))
    return best


def pass_tile(C):
    unl0 = None
    for it, (amin, cmin) in enumerate(((1.5, 2), (0.75, 1), (0.5, 1))):
        u = tile_once(C, amin, cmin, it)
        unl0 = u if unl0 is None else unl0
    backdrop_fence(C)
    unl2, _ = unlotted_mask(C)
    print("fill_u2 tile: %d plots; unlotted %.0f -> %.0f m2" % (STATS.get("tile_plots", 0), unl0, unl2.sum() * MRES * MRES))


def backdrop_fence(C):
    """Review U2-1 layout SHOULD 6: north of Pref Rd 2 the back yards look out on the bare backdrop plain: a 1.8 m board fence
    along the core boundary (cut wherever a building, yard, lot or prop is in the way) closes the view at eye height."""
    core = C.core
    cm = core.mean(0)
    for a, b in ((np.array([222.28, -15.97]), np.array([357.44, 78.67])),):
        t = (b - a) / np.linalg.norm(b - a)
        n = np.array([-t[1], t[0]])
        if not point_in_poly((a + b) / 2 + n * 0.5, core):
            n = -n
        C.wall_run(a + n * 0.5 + t * 1.0, b + n * 0.5 - t * 1.0, "board", 1.8, min_len=2.0, backdrop_screen=True)


def tile_once(C, amin, cmin, it):
    bl, M, G = C.bl, C.M, C.G
    R = bl.rng("u2:tile:%d" % it)
    unl, open_g = unlotted_mask(C)
    lab, n = ndimage.label(unl, structure=np.ones((3, 3)))
    STATS["tile_regions"] = int(n)
    made = 0
    for k in range(1, n + 1):
        reg = lab == k
        if reg.sum() * MRES * MRES < amin:
            continue
        ii, jj = np.nonzero(reg)
        pts = np.array([M.xy(i, j) for i, j in zip(ii, jj)])
        c0 = pts.mean(0)
        fac = grid_bearing(C, c0)
        f, rr = bdir(fac), bdir(fac + 90)
        lx, ly = pts @ rr, pts @ f
        x0, y0 = lx.min() - 0.5, ly.min() - 0.5
        nx, ny = int((lx.max() - x0) / MRES) + 2, int((ly.max() - y0) / MRES) + 2
        A = np.zeros((ny, nx), bool)
        # local cell centres -> world -> region membership (nearest metric cell)
        XX, YY = np.meshgrid(x0 + (np.arange(nx) + 0.5) * MRES, y0 + (np.arange(ny) + 0.5) * MRES)
        W_ = XX[..., None] * rr + YY[..., None] * f
        wi = ((W_[..., 1] - M.z0) / MRES).astype(int)
        wj = ((W_[..., 0] - M.x0) / MRES).astype(int)
        ok = (wi >= 0) & (wi < M.H) & (wj >= 0) & (wj < M.W)
        A[ok] = reg[wi[ok], wj[ok]]
        for _ in range(40):
            area, i0, i1, j0, j1 = max_rect(A)
            if area * MRES * MRES < amin or min(i1 - i0, j1 - j0) < cmin:
                break
            A[i0:i1, j0:j1] = False
            # rectangle in local coords (cell edges), shrunk 0.05 m so neighbouring lots do not overlap
            pad = 0.05 if it == 0 else 0.15        # later passes reach over the slivers between lots a little
            xa, xb = x0 + j0 * MRES + 0.05 - pad, x0 + j1 * MRES - 0.05 + pad
            ya, yb = y0 + i0 * MRES + 0.05 - pad, y0 + i1 * MRES - 0.05 + pad
            rect = shrink_clear(C, xa, xb, ya, yb, rr, f)
            if rect is None:
                continue
            xa, xb, ya, yb = rect
            w, d = xb - xa, yb - ya
            c = rr * (xa + xb) / 2 + f * (ya + yb) / 2
            # face the side nearest a road (the lot's 'front')
            nr = nearest_road(C, c)
            fl = fac
            if nr is not None:
                to = nr[1] - c
                cand = [(float(bdir(fac + 90 * q) @ to), q) for q in range(4)]
                q = max(cand)[1]
                fl = norm_b(fac + 90 * q)
                if q % 2:
                    w, d = d, w
            if tile_plot(C, R, c, w, d, fl):
                made += 1
    STATS["tile_plots"] = STATS.get("tile_plots", 0) + made
    return unl.sum() * MRES * MRES


def shrink_clear(C, xa, xb, ya, yb, rr, f):
    """Move each side of a local rectangle inwards (0.25 m steps) until the rectangle is off buildings, roads, pavements, walls
    and other lots on the 0.25 m raster; None when it gets too small."""
    G = C.G
    for _ in range(12):
        if xb - xa < 0.45 or yb - ya < 0.45:
            return None
        poly = np.array([rr * xa + f * ya, rr * xb + f * ya, rr * xb + f * yb, rr * xa + f * yb])
        sl, m = G.poly_cells(poly)
        if sl is None:
            return None
        bad = (C.bfoot[sl] | C.road[sl] | C.pave[sl] | (C.lotid[sl] > 0) | ~C.inside[sl]) & m
        if not bad.any():
            return xa, xb, ya, yb
        bi, bj = np.nonzero(bad)
        (i0, _), (j0, _) = (sl[0].start, 0), (sl[1].start, 0)
        P = np.array([G.xy(i + i0, j + j0) for i, j in zip(bi, bj)])
        px, py = P @ rr, P @ f
        # push the side closest to the conflicts
        dists = [(np.abs(px - xa).min(), "xa"), (np.abs(xb - px).min(), "xb"), (np.abs(py - ya).min(), "ya"),
                 (np.abs(yb - py).min(), "yb")]
        side = min(dists)[1]
        if side == "xa":
            xa += 0.25
        elif side == "xb":
            xb -= 0.25
        elif side == "ya":
            ya += 0.25
        else:
            yb -= 0.25
    return None


def tile_plot(C, R, c, w, d, fac):
    """One tile of leftover ground -> a lot: side gap (gravel yard), garden, vegetable plot, gravel yard or 月極 car park."""
    f, rr = bdir(fac), bdir(fac + 90)
    poly = rect_poly(c, (w, d), fac)
    a = w * d
    small = min(w, d)
    roll = R.random()
    if small < 2.2:
        use, note = "yard", "side gap: gravel strip between plots (RESEARCH_U2 4)"
    elif a >= 70 and small >= 7.0 and roll < 0.18:
        use, note = "car_park", "monthly car park (月極駐車場)"
    elif a >= 30 and small >= 4.0 and roll < 0.45:
        use, note = "vegetable_plot", "back-land vegetable plot (家庭菜園)"
    elif roll < 0.75:
        use, note = "garden", "back garden"
    else:
        use, note = "yard", "gravel yard"
    if use == "car_park":
        outline = np.array([poly[2], poly[3], poly[0], poly[1]])
    else:
        outline = poly
    extra = {"paving": "gravel"} if use == "yard" else {}
    if small < 2.2:
        extra["side_gap"] = True          # narrow strip: plain gravel, no stepping stones / pads (nature_ground)
    lot = C.lot(outline, use, note, facing=norm_b(fac), tile=True, **extra)
    lid = lot["id"]
    # dividers: back edge always, one side edge on plots (not on side gaps: their neighbours' walls already run there)
    if small >= 2.2:
        kind, h = divider(R)
        if use == "car_park":
            kind, h = "chainlink", 1.2
        divider_run(C, R, kind, h, c - f * (d / 2 - 0.15) - rr * (w / 2 - 0.15), c - f * (d / 2 - 0.15) + rr * (w / 2 - 0.15))
        sg = 1 if R.random() < 0.5 else -1
        divider_run(C, R, kind, h, c + rr * sg * (w / 2 - 0.15) - f * (d / 2 - 0.15), c + rr * sg * (w / 2 - 0.15) + f * (d / 2 - 0.15))
    if use == "vegetable_plot":
        veg_plot_contents(C, R, c, f, rr, w, d, fac, lid)
    elif use == "garden":
        garden_contents(C, R, c, f, rr, w, d, fac, lid)
    elif use == "yard" and small >= 2.2:
        yard_contents(C, R, c, f, rr, w, d, fac, lid)
    elif use == "car_park":
        nb = int(w // 2.5)
        lot["bays"] = nb
        lot["bay_edge"] = 0
        lot["bay_pitch"] = 2.5
        full = set(R.sample(range(nb), max(1, int(round(R.uniform(0.7, 0.9) * nb)))))
        for k in range(nb):
            x = -w / 2 + 1.25 + 2.5 * k
            C.prop("Prop_WheelStop", c + rr * x - f * (d / 2 - 0.8), fac, 0, lot=lid)
            if k in full:
                kit = "Prop_KeiCar" if R.random() < 0.7 else "Prop_Minivan"
                hl = C.bl.CAR_ENVELOPE[kit][1] / 2
                C.prop(kit, c + rr * x - f * (d / 2 - 0.55 - hl), fac, R.randint(0, 9), color=R.choice(CAR_COLORS), lot=lid, nudge=0.3)
        C.prop("Prop_ParkingSignWhite", c + rr * (w / 2 - 0.4) + f * (d / 2 - 0.3), fac, 0, text="月極駐車場", lot=lid, nudge=0.4)
        C.keep_poly(poly)
    elif use == "yard" and a > 6 and R.random() < 0.35:
        # side gap: a bin or a hose reel at the wall, weeds along it
        C.prop(R.choice(["Prop_TrashBin", "Prop_HoseReel", "Prop_TrashBin_B"]), c + (rr if w > d else f) * (max(w, d) / 2 - 0.6),
               fac, R.randint(0, 2), lot=lid, check=dict(lots="any", yard=True, keep=True))
    return True


def _inb(G, q):
    i, j = G.ij(q)
    return 0 <= i < G.H and 0 <= j < G.W


def roadside_item(C, R, q):
    """An empty stretch of pavement: a planter / street tree / hydrant sign at the kerb, 1.2 m path kept."""
    bl = C.bl
    best = nearest_road(C, q)
    if not best:
        return False
    d, p, r = best
    hw = r["width"] / 2
    v = q - p
    nv = np.linalg.norm(v)
    if nv < 1e-6:
        return False
    nrm = v / nv
    side_w = r["sidewalk_right"] if float(np.cross(np.append(r["_poly"].p[-1] - r["_poly"].p[0], 0), np.append(nrm, 0))[2]) < 0 else r["sidewalk_left"]
    wid = float(side_w["width"]) if side_w else 1.5
    fac = bearing_of(-nrm)
    for kit, off in (("Prop_Planter", 0.45), ("Prop_HydrantSign", 0.2)):
        kd = KS.kit_size(kit)[1]
        if off + kd / 2 > wid - 1.25 and kit != "Prop_HydrantSign":
            continue
        qq = p + nrm * (hw + off)
        if C.prop(kit, qq, fac if kit != "Prop_HydrantSign" else fac + 90, R.randint(0, 2), check=dict(pave=True, lots="any", yard=True)):
            return True
    if wid >= 3.0:
        return bool(C.veg("street_tree", p + nrm * (hw + 0.7), 6.0, 1.8, 0, R.randint(0, 3), check=dict(pave=True, lots="any", yard=True),
                          grate=True))
    return False


# ====================================================================================================================
def run(bl):
    C = Ctx(bl)
    pass_nudge(C)
    pass_lots(C)
    pass_plaza(C)
    pass_backland(C)
    pass_tile(C)
    pass_fronts(C)
    pass_roadside(C)
    pass_r3(C)
    open_g, dist = C.metric()
    og = open_g.sum() * MRES * MRES
    em = (open_g & (dist > EMPTY)).sum() * MRES * MRES
    print("fill_u2: metric (own raster) open %.0f m2, empty %.0f m2 (%.1f %%), p90 %.2f m" % (
        og, em, 100 * em / max(og, 1), float(np.percentile(dist[open_g], 90))))
    return STATS


# ====================================================================================================================
# pass 7: round 3 (review U2-2), append-only: earlier passes and their rng draws are untouched, so every id stays
# ====================================================================================================================
def _lot_frame(lot):
    """Centre, front dir, right dir, width (along rr), depth (along f) of a rectangular u2 lot."""
    P = np.asarray(lot["outline"], float)
    c = P.mean(0)
    fac = float(lot.get("facing", 0.0))
    f, rr = bdir(fac), bdir(fac + 90)
    w = float((P @ rr).max() - (P @ rr).min())
    d = float((P @ f).max() - (P @ f).min())
    return c, f, rr, w, d, fac


def _drive_fails(C):
    """Lot ids with a parked car and no 2.5 m drive to a carriageway (check_walkable.check_drives on the layout in memory)."""
    import check_walkable as CW
    bl = C.bl
    L = {"boundaries": [{"id": "bnd_core", "polyline": [list(map(float, q)) for q in C.core]}],
         "buildings": bl.BUILDINGS, "walls": bl.WALLS, "props": bl.PROPS, "vegetation": bl.VEG, "poles": bl.POLES,
         "lamps": bl.LAMPS, "lots": bl.LOTS,
         "roads": [{"kind": r["kind"], "polyline": [list(map(float, q)) for q in r["_poly"].p], "width": r["width"]} for r in bl.ROADS]}
    S = CW.build_shapes(L)
    fails = []
    CW.check_drives(L, S, 2.5, fails)
    return [w[2][0] for w in fails]


def r3_drives(C, R):
    """Review U2-2 layout SHOULD 1: a car lot or pad the cars could not have reached becomes a vegetable plot / garden; its cars,
    carport, wheel stops and 月極 sign go (sheds, scooters and weeds stay)."""
    bl = C.bl
    bad = _drive_fails(C)
    gone = ("Prop_KeiCar", "Prop_Minivan", "Prop_Car", "Prop_Carport", "Prop_WheelStop", "Prop_LockPlate", "Prop_ParkingSignWhite")
    out = []
    for lid in bad:
        lot = next(l_ for l_ in bl.LOTS if l_["id"] == lid)
        if not lot.get("u2"):
            continue
        drop = [p for p in bl.PROPS if p.get("lot") == lid and p["kit"] in gone]
        for p in drop:
            bl.PROPS.remove(p)
            STATS[p["kit"]] = STATS.get(p["kit"], 0) - 1
            pad = 0.45 if p["kit"] in bl.CAR_ENVELOPE else 0.0
            size = (bl.CAR_ENVELOPE[p["kit"]][0], bl.CAR_ENVELOPE[p["kit"]][1], 1.6) if p["kit"] in bl.CAR_ENVELOPE else None
            sl, m = C.G.poly_cells(KS.prop_rect(p["kit"], (p["pos"][0], p["pos"][2]), p["facing"], pad=pad, size=size))
            C.G.mark(C.taken, sl, m, False)
        c, f, rr, w, d, fac = _lot_frame(lot)
        for p in bl.PROPS:                     # re-mark what still stands near the lot
            if abs(p["pos"][0] - c[0]) < 12 and abs(p["pos"][2] - c[1]) < 12:
                C.take_prop(p)
        for v in bl.VEG:
            if abs(v["pos"][0] - c[0]) < 12 and abs(v["pos"][1] - c[1]) < 12:
                C.take_veg(v)
        was = lot["use"]
        for k in ("bays", "bay_edge", "bay_pitch", "paving"):
            lot.pop(k, None)
        lot["r3_was"] = was
        if was == "car_park" and w * d >= 30 and min(w, d) >= 4.0:
            lot["use"], lot["note"] = "vegetable_plot", "back-land vegetable plot (家庭菜園); r3: was a car park with no drive"
            veg_plot_contents(C, R, c, f, rr, w, d, fac, lid)
        else:
            lot["use"], lot["note"] = "garden", "back garden; r3: was a %s with no drive" % was.replace("_", " ")
            garden_contents(C, R, c, f, rr, w, d, fac, lid)
        out.append((lid, was, lot["use"], sum(1 for p in drop if p["kit"] in bl.CAR_ENVELOPE)))
    STATS["r3_drives"] = out
    print("fill_u2 r3 drives: %d lots converted %s" % (len(out), out))


def r3_plaza(C, R):
    """Review U2-2 layout SHOULD 2 / 4: the designed island 3.7 m off the walk-route-2 loop, inside it between the canopy and the
    route, dead ahead of the plaza spawn (9.7 m); its tree is a crape myrtle in bloom. One east-row street tree becomes a crape
    myrtle (kind changed in place, id kept)."""
    bl = C.bl
    F2 = bl.F2
    fac_in, fac_rd = F2.b + 90, F2.b - 90
    chk = dict(lots="any", keep=False, yard=True)
    u, o = 136.6, 21.8
    t = C.veg("crape_myrtle", F2(u, o), 4.4, 2.0, 0, R.randint(0, 3), check=chk, species="crape_myrtle", grate=True, island=True)
    n = 0
    if t:
        n += bool(C.prop("Prop_Bench", F2(u, o + 1.3), fac_in, 0, check=chk, nudge=0.2, island=True))
        n += bool(C.prop("Prop_Bench", F2(u, o - 1.3), fac_rd, 1, check=chk, nudge=0.2, island=True))
        for du in (-1.9, 1.9):            # a planter at each end of the island, in line with the benches
            n += bool(C.prop("Prop_Planter", F2(u + du, o), F2.b, R.randint(0, 2), check=chk, nudge=0.2, island=True))
    # crape myrtle accent: the middle tree of the east row
    for v in bl.VEG:
        if v["kind"] == "street_tree" and v.get("u2") and v.get("grate") and np.linalg.norm(np.asarray(v["pos"]) - F2(149.6, 26.0)) < 0.8:
            v["kind"], v["species"], v["height"] = "crape_myrtle", "crape_myrtle", 4.6
            v["r3_note"] = "was a street_tree (zelkova / dogwood); crape myrtle plaza accent (review U2-2 layout SHOULD 4)"
            break
    print("fill_u2 r3 plaza: island tree %s, %d benches / planters" % (bool(t), n))


def _props_near_ok(C, kit, q, fac, gap, skip=()):
    """Kit box + gap clear of every other prop box (cars by their envelope)."""
    bl = C.bl
    me = KS.prop_rect(kit, q, fac, pad=gap)
    for p in bl.PROPS:
        if p["kit"] in LOW_KITS or p["id"] in skip:
            continue
        if abs(p["pos"][0] - q[0]) > 6 or abs(p["pos"][2] - q[1]) > 6:
            continue
        size = None
        if p["kit"] in bl.CAR_ENVELOPE:
            size = (bl.CAR_ENVELOPE[p["kit"]][0], bl.CAR_ENVELOPE[p["kit"]][1], 1.6)
        if convex_overlap(me, KS.prop_rect(p["kit"], (p["pos"][0], p["pos"][2]), p["facing"], size=size)):
            return False
    return True


def _veg_near_ok(C, q, r):
    for v in C.bl.VEG:
        sh = KS.veg_shape(v)
        if sh is None or abs(v["pos"][0] - q[0]) > 5 or abs(v["pos"][1] - q[1]) > 5:
            continue
        if sh[0] == "disc":
            if np.linalg.norm(sh[1] - q) < sh[2] + r:
                return False
        elif point_rect_dist(q, sh[1]) < r:
            return False
    return True


R3_SKIP = set(_json.load(open(_os.path.join(_os.path.dirname(SKIP_PATH), "u2_r3_skip.json")))) if \
    _os.path.exists(_os.path.join(_os.path.dirname(SKIP_PATH), "u2_r3_skip.json")) else set()


def r3_fronts(C, R):
    """Review U2-2 layout SHOULD 3: house fronts at real clearance (RESEARCH_U2 10): pot cluster at the gate 0.15 m off the wall,
    bicycles parallel to the front wall 0.3 m off at about every second house, scooters on the pad beside the car (nose to the
    wall), mailbox / hose reel 0.1 m off; crape myrtles in a few deep front gardens. Only houses (A, B) and apartments (E)."""
    bl = C.bl
    cars = [p for p in bl.PROPS if p["kit"] in bl.CAR_ENVELOPE]
    have = {}
    for p in bl.PROPS:
        if p.get("front_of"):
            have.setdefault(p["front_of"], []).append(p["kit"])
    for v in bl.VEG:
        if v.get("front_of"):
            have.setdefault(v["front_of"], []).append(v["kind"])
    chk = dict(yard=True, lots="any", keep=True, pave=False)
    cnt = {}
    n_cm = 0
    from collections import Counter
    WHY = Counter()          # rejection reasons (debug print)
    bi = 0
    for b in bl.BUILDINGS:
        if b.get("zone") != "core" or b["type"] not in ("A", "B", "E") or b.get("shop"):
            continue
        c, f, rr = bl.bframe(b)
        w, d = b["size"]
        yd = float(b.get("yard_depth", 1.0) or 0.0)
        face = c + f * d / 2
        walled = (b.get("front") or {}).get("wall") in ("block", "block_fence")
        ymax = min(4.5, (yd - 0.35) if walled else (yd + 0.4 - 0.05))
        if ymax < 0.6:
            continue
        cl, mycars = [], []
        for p in cars:
            q = np.array([p["pos"][0], p["pos"][2]]) - face
            x, y = float(q @ rr), float(q @ f)
            if abs(x) < w / 2 + 1.0 and -0.5 < y < yd + 1.0:
                cl.append((x, 1.0))
                mycars.append((p, x, y))
        zones = zones_forbidden(b, w, cl)
        r122 = str(b.get("frontage", "")).startswith("r122")
        got = have.get(b["id"], [])
        bi += 1
        R = bl.rng("u2:r3f:" + b["id"])
        if b["id"] in R3_SKIP:
            # check_clearance found the pad / yard mesh of this front (pad edging, piers) in the way of a pad bicycle / scooter:
            # list written from its report (u2_r3_skip.json), so the run is deterministic
            continue
        xs = list(np.arange(-w / 2 + 0.45, w / 2 - 0.4, 0.3))

        def put_prop(kit, y, fac, half, bm):
            R.shuffle(xs)
            for x in xs:
                if not allowed(x, half, zones, w):
                    continue
                q = face + rr * x + f * y
                if not C.free(KS.prop_rect(kit, q, fac), **chk):
                    continue
                if not _props_near_ok(C, kit, q, fac, 0.15) or not _veg_near_ok(C, q, 0.35):
                    continue
                pp = C.prop(kit, q, fac, R.randint(0, 3), check=None, front_of=b["id"], nudge=0.0, bmargin=bm, r3=True)
                if pp:
                    zones.append((x - half - 0.15, x + half + 0.15))
                    cnt[kit] = cnt.get(kit, 0) + 1
                    return pp
            return None

        def put_veg(kind, y, rad, h):
            R.shuffle(xs)
            for x in xs:
                if not allowed(x, rad, zones, w):
                    continue
                q = face + rr * x + f * y
                if not _props_near_ok(C, "Prop_Mailbox", q, b["facing"], rad) or not _veg_near_ok(C, q, rad):
                    continue
                v = C.veg(kind, q, h, rad, b["facing"], R.randint(0, 3), check=chk, front_of=b["id"], r3=True)
                if v:
                    zones.append((x - rad - 0.1, x + rad + 0.1))
                    cnt[kind] = cnt.get(kind, 0) + 1
                    return v
            return None

        # pot cluster at the gate (0.15 m off the wall)
        if "potted_cluster" not in got and ymax >= 1.35 and (r122 or R.random() < 0.5):
            put_veg("potted_cluster", 0.15 + 0.6, 0.6, 0.7)
        # bicycle parallel to the front wall, 0.3 m off, at about every second house (all Route 122 houses lacking one)
        if "Prop_Bicycle" not in got and ymax >= 0.95 and (R.random() < (0.6 if r122 else 0.35)):
            put_prop("Prop_Bicycle", 0.7 + 0.32, b["facing"] + 90, 0.95, 0.7)
        # scooters (RESEARCH_U2 10: 10-15 % of houses, 1-3 per apartment) parallel to the wall; spots on the pad beside the car were
        # tried in round 3 and dropped: buildings.py's pad mesh (edging, piers) stands there (check_clearance box hits)
        nsc = got.count("Prop_Scooter")
        want_sc = (R.randint(1, 2) if b["type"] == "E" else (1 if (mycars and R.random() < 0.3) or R.random() < 0.06 else 0)) - nsc
        for _ in range(max(0, want_sc)):
            done = None                   # pad spots: buildings.py's pad mesh (edging, piers) is in the way, see layout_U2 r3
            if ymax >= 0.95:
                done = put_prop("Prop_Scooter", 0.7 + 0.33, b["facing"] + 90, 0.85, 0.7)
        # mailbox at the gate when there is none (0.1 m off)
        if "Prop_Mailbox" not in got and ymax >= 0.4 and R.random() < 0.5:
            put_prop("Prop_Mailbox", 0.5 + 0.1, b["facing"], 0.2, 0.45)
        # crape myrtle in a deep front garden (RESEARCH_U2 3: crape myrtle in bloom at old houses)
        if b["type"] == "A" and walled and yd >= 3.6 and not mycars and n_cm < 4 and R.random() < 0.5:
            if put_veg("crape_myrtle", yd - 0.9, 0.6, round(R.uniform(3.8, 4.4), 2)):
                n_cm += 1
    # 1-3 scooters at the end of the apartment bicycle shelters (RESEARCH_U2 7), parallel to the shelter, default 0.8 m margins
    for sh in [p for p in bl.PROPS if p["kit"] == "Prop_BicycleShelter"]:
        q0 = np.array([sh["pos"][0], sh["pos"][2]])
        ax = bdir(sh["facing"] + 90)
        k = 0
        for sg in (1, -1):
            for dx in (2.35, 2.6, 3.1, 3.6):
                if k >= R.randint(1, 2):
                    break
                q = q0 + ax * sg * dx
                fac = sh["facing"]
                if not C.free(KS.prop_rect("Prop_Scooter", q, fac), yard=True, lots="any", keep=True, pave=False):
                    continue
                if not _props_near_ok(C, "Prop_Scooter", q, fac, 0.2) or not _veg_near_ok(C, q, 0.45):
                    continue
                if C.prop("Prop_Scooter", q, fac, R.randint(0, 3), nudge=0.0, r3=True, at="bicycle_shelter", shelter=sh["id"]):
                    cnt["Prop_Scooter"] = cnt.get("Prop_Scooter", 0) + 1
                    k += 1
                    break
    print("fill_u2 r3 fronts:", cnt, dict(WHY))
    STATS["r3_fronts"] = cnt


def r3_hydrants(C, R):
    """Review U2-2 layout SHOULD 3: hydrant signs at 1 per 100-150 m of core street (RESEARCH_U2 5): pole 0.45 m behind the kerb
    line (the 0.4 m plate clears the carriageway band), or on the wall side of the pavement, or 0.45-0.65 m off a lane edge; real
    clearance (0.25 m) to facades; none within 70 m of another sign, 12 m of a junction or 3 m of a spawn."""
    bl = C.bl
    kit = "Prop_HydrantSign"
    have = [np.array([p["pos"][0], p["pos"][2]]) for p in bl.PROPS if p["kit"] == kit]
    from collections import Counter
    HWHY = Counter()
    junc = [np.asarray(j["pos"], float)[[0, -1]] if len(j["pos"]) == 3 else np.asarray(j["pos"], float) for j in bl.JUNCTIONS]
    n = 0
    for r in bl.ROADS:
        if r["kind"] not in ("route122", "pref2", "railway_road", "lane") or r.get("zone", "core") not in ("core", "core_edge"):
            continue
        pl = r["_poly"]
        hw = r["width"] / 2
        s = 6.0
        while s < pl.length - 6.0:
            p, tan = pl.at(s)
            if min([np.linalg.norm(p - h) for h in have] or [1e9]) < 70.0 or min([np.linalg.norm(p - j) for j in junc] or [1e9]) < 12:
                s += 4.0
                continue
            placed = None
            for ds in (0.0, 3.0, -3.0, 6.0, -6.0, 9.0):
                for sg, key in ((1, "sidewalk_right"), (-1, "sidewalk_left")):
                    pp, tt = pl.at(min(max(s + ds, 2.0), pl.length - 2.0))
                    nrm = np.array([tt[1], -tt[0]]) * sg
                    sw = r.get(key)
                    wid = float(sw["width"]) if sw else 0.0
                    offs = ([hw + 0.5, hw + wid - 0.3] if wid >= 1.5 else ([hw + wid + 0.25] if wid > 0 else [hw + 0.5, hw + 0.7]))
                    fac = bearing_of(-nrm) + 90
                    for o in offs:
                        q = pp + nrm * o
                        if min(np.linalg.norm(q - np.array([sp["pos"][0], sp["pos"][2]])) for sp in bl.build_spawns()) < 3.0:
                            continue
                        # the kerb-line strip of a core road may lie just outside the core polygon: test the layers, not the core
                        sl_, m_ = C.G.poly_cells(KS.prop_rect(kit, q, fac))
                        if sl_ is None or not m_.any():
                            continue
                        bad_ = [lay for lay in ("hard", "road", "taken") if getattr(C, lay)[sl_][m_].any()]
                        if bad_ or not _inb(C.G, q) or not point_in_poly(q, C.core + 0.0) and \
                                min(np.linalg.norm(q - np.asarray(cq)) for cq in C.core) > 40:
                            HWHY[",".join(bad_) or "outside"] += 1
                            continue
                        placed = C.prop(kit, q, fac, R.randint(0, 2), u2_roadside=True, road=r["id"], text="消火栓", nudge=0.1,
                                        bmargin=0.25, r3=True)
                        if placed:
                            break
                        HWHY["exact"] += 1
                    if placed:
                        break
                if placed:
                    break
            if placed:
                have.append(np.array([placed["pos"][0], placed["pos"][2]]))
                n += 1
                s += 100.0
            else:
                s += 4.0
    print("fill_u2 r3 hydrant signs: +%d" % n, dict(HWHY))


def r3_stones(C):
    """Review U2-2 layout NICE 2: gravel work yards beside a J workshop or a parking pad get the concrete pad only."""
    bl = C.bl
    js = [rect_poly(b["center"], b["size"], b["facing"]) for b in bl.BUILDINGS if b["type"] == "J" and b.get("zone") == "core"]
    pads = [np.asarray(l_["outline"], float) for l_ in bl.LOTS if l_["use"] == "parking_pad"]
    n = 0
    for lot in bl.LOTS:
        if not lot.get("u2") or lot["use"] != "yard" or lot.get("side_gap") or lot.get("access_for"):
            continue
        P = np.asarray(lot["outline"], float)
        c = P.mean(0)
        big = c + (P - c) * (1 + 1.5 / max(0.5, np.linalg.norm(P - c, axis=1).min()))
        if any(convex_overlap(big, q) for q in js + pads):
            lot["stones"] = False
            n += 1
    print("fill_u2 r3 work yards without stepping stones: %d" % n)


def pass_r3(C):
    R = C.bl.rng("u2:r3")
    r3_drives(C, R)
    r3_plaza(C, R)
    r3_fronts(C, R)
    r3_hydrants(C, R)
    r3_stones(C)


def write_skip(clearance_json, layout_json):
    """Append the u2 props with a real clearance hit (not on a b_u2_* building of an older run) to u2_skip.json."""
    r = _json.load(open(clearance_json))
    L = _json.load(open(layout_json))
    P = {p["id"]: p for p in L["props"]}
    out = list(SKIP)
    rows = [(h["id"], h["what"]) for h in r.get("_props", [])]
    rows += [(cid, h["what"]) for cid, res in r.items() if cid != "_props" for h in res["hits"]]
    for pid_, what in rows:
        p = P.get(pid_)
        if not p or not p.get("u2") or "b_u2_" in what:
            continue
        e = [p["kit"], p["pos"][0], p["pos"][2]]
        if e not in out:
            out.append(e)
    _json.dump(out, open(SKIP_PATH, "w"), indent=0)
    print("u2_skip.json: %d entries" % len(out))


if __name__ == "__main__":
    import sys
    if "--skip-from" in sys.argv:
        write_skip(sys.argv[sys.argv.index("--skip-from") + 1],
                   _os.path.join(_os.path.dirname(SKIP_PATH), "..", "..", "..", "Assets", "Iwatsuki", "Layout", "iwatsuki_layout.json"))
