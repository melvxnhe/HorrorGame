#!/usr/bin/env python3
"""check_walkable.py - the player can still walk freely (owner: layout; fill pass U2, Tools/world/fill/PLAN.md).

Checks on Assets/Iwatsuki/Layout/iwatsuki_layout.json:
  route     walk_route and walk_route_2: every 0.25 m of the route has a free cross-section run >= --clear (1.2 m) that
            reaches within 0.8 m of the route line (the walker may shift a little, never squeeze);
  pavement  every pavement (sidewalk_left / sidewalk_right of a core road), every 0.5 m: a free run >= --clear across it.
            A pavement narrower than --clear needs its full width. Narrow pavements (< 2.0 m) may be pinched by kerb-line
            street furniture that stands there in the real town (utility poles, signal / sign posts, curve mirrors,
            guardrails, lamp posts) down to 0.6 m (0.3 m at the corners of a signalled junction, within 11 m of it, where the
            signal poles stand): reported as WAIVE, never by anything else. Stations within 10 m of a
            closed-road boundary (road works, hoarding, closed crossing) are skipped: the pavement ends there;
  spawn     nothing that blocks walking within 2.0 m of a spawn point (a wall / guardrail running past a pavement spawn may
            come to 0.75 m: the spawn stands on a 1.5 m pavement beside it);
  drive     (U2 round 3, review U2-2 layout SHOULD 1) every lot with a parked car in it is joined to a road carriageway by a
            strip at least --drive (2.5 m, RESEARCH_U2 4: flag-lot pole 2-3 m) wide: buildings, walls, poles, lamp posts,
            blocking plants and props (not cars, carports, wheel stops, lock plates, nor props standing in the lot itself)
            block; pavements and kerbs do not (drive crossings).
Obstacles (footprints from Tools/world/layout/kit_sizes.py, the table check_clearance.py uses too): buildings (the plaza canopy
by its posts only), walls (0.2 m thick), kit props (not lock plates, wheel stops, address plates: under 0.15 m or on a wall),
plants that block walking (not weeds / grass / tall weeds / vines), utility poles (r 0.2), lamp posts without a pole (r 0.12).
Raster 0.1 m. Prints PASS / FAIL with the offending ids; exit 1 on FAIL.

  /home/user/bpyvenv/bin/python Tools/world/layout/check_walkable.py [--layout X.json] [--clear 1.2] [--png out.png]
"""
import argparse
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kit_sizes as KS  # noqa: E402
from geom import Poly, rect_poly, points_in_poly, bdir  # noqa: E402

REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
DEFAULT = os.path.join(REPO, "Assets", "Iwatsuki", "Layout", "iwatsuki_layout.json")
RES = 0.1
SKIP_KITS = ("Prop_LockPlate", "Prop_WheelStop", "Prop_AddressPlate")
KERB_FURNITURE = ("Prop_PedSignal", "Prop_TrafficSignalArm", "Prop_SignRound", "Prop_SignStop", "Prop_SignDirection",
                  "Prop_SignVertical", "Prop_CurveMirror", "Prop_HydrantSign", "Prop_StoneBollard", "Prop_SteelBollard")
NARROW = 2.0
PINCH_MIN = 0.6
BND_SKIP = 10.0
SPAWN_WALL = 0.75
SPAWN_R = 2.0


class Shapes:
    def __init__(self, L):
        core = np.array(next(b for b in L["boundaries"] if b["id"] == "bnd_core")["polyline"], float)
        self.x0, self.z0 = core.min(0) - 6
        x1, z1 = core.max(0) + 6
        self.W, self.H = int((x1 - self.x0) / RES) + 1, int((z1 - self.z0) / RES) + 1
        self.occ = np.zeros((self.H, self.W), np.int32)       # 0 free, else index + 1 into self.items
        self.items = []                                      # (id, kind, shape)

    def _win(self, lo, hi):
        j0 = max(0, int((lo[0] - self.x0) / RES)); j1 = min(self.W, int((hi[0] - self.x0) / RES) + 2)
        i0 = max(0, int((lo[1] - self.z0) / RES)); i1 = min(self.H, int((hi[1] - self.z0) / RES) + 2)
        if j1 <= j0 or i1 <= i0:
            return None
        xs = self.x0 + (np.arange(j0, j1) + 0.5) * RES
        zs = self.z0 + (np.arange(i0, i1) + 0.5) * RES
        X, Z = np.meshgrid(xs, zs)
        return (i0, i1, j0, j1), np.stack([X.ravel(), Z.ravel()], 1)

    def _mark(self, win, mask, tag):
        (i0, i1, j0, j1), _ = win
        m = mask.reshape(i1 - i0, j1 - j0)
        sub = self.occ[i0:i1, j0:j1]
        sub[m & (sub == 0)] = tag

    def poly(self, oid, kind, poly):
        poly = np.asarray(poly, float)
        self.items.append((oid, kind, ("poly", poly)))
        win = self._win(poly.min(0), poly.max(0))
        if win:
            self._mark(win, points_in_poly(win[1], poly), len(self.items))

    def disc(self, oid, kind, c, r):
        c = np.asarray(c, float)
        self.items.append((oid, kind, ("disc", c, r)))
        win = self._win(c - r, c + r)
        if win:
            self._mark(win, np.linalg.norm(win[1] - c, axis=1) <= r, len(self.items))

    def line(self, oid, kind, pts, hw):
        pts = np.asarray(pts, float)
        self.items.append((oid, kind, ("line", pts, hw)))
        for a, b in zip(pts[:-1], pts[1:]):
            win = self._win(np.minimum(a, b) - hw, np.maximum(a, b) + hw)
            if not win:
                continue
            P = win[1]
            ab = b - a
            t = np.clip(((P - a) @ ab) / max(ab @ ab, 1e-9), 0, 1)
            d = np.linalg.norm(P - (a + np.outer(t, ab)), axis=1)
            self._mark(win, d <= hw, len(self.items))

    def at(self, pts):
        pts = np.asarray(pts, float)
        j = ((pts[:, 0] - self.x0) / RES).astype(int)
        i = ((pts[:, 1] - self.z0) / RES).astype(int)
        ok = (i >= 0) & (i < self.H) & (j >= 0) & (j < self.W)
        out = np.zeros(len(pts), np.int32)
        out[ok] = self.occ[i[ok], j[ok]]
        return out


def build_shapes(L):
    S = Shapes(L)
    for b in L["buildings"]:
        if b.get("type") == "canopy":                # the forecourt canopy: posts along both long edges only
            f, r = bdir(b["facing"]), bdir(b["facing"] + 90)
            w, d = b["size"]
            c = np.asarray(b["center"], float)
            sp = float(b.get("post_spacing", 4.0))
            n = max(1, int(d // sp))
            for k in range(n + 1):
                for sg in (-1, 1):
                    S.disc(b["id"], "canopy_post", c + f * (-d / 2 + k * d / n) + r * sg * (w / 2 - 0.15), 0.1)
            continue
        if np.linalg.norm(np.asarray(b["center"]) - np.array([S.x0 + S.W * RES / 2, S.z0 + S.H * RES / 2])) > 600:
            continue
        S.poly(b["id"], "building", rect_poly(b["center"], b["size"], b["facing"]))
    for w in L["walls"]:
        S.line(w["id"], "wall", w["polyline"], 0.1)
    for p in L["props"]:
        if p["kit"] in SKIP_KITS:
            continue
        S.poly(p["id"], p["kit"], KS.prop_rect(p["kit"], (p["pos"][0], p["pos"][2]), p["facing"]))
    for v in L["vegetation"]:
        if v.get("on_mound"):                         # on top of the mound, behind the 3.8 m retaining wall
            continue
        sh = KS.veg_shape(v)
        if sh is None:
            continue
        if sh[0] == "disc":
            S.disc(v["id"], v["kind"], sh[1], sh[2])
        else:
            S.poly(v["id"], v["kind"], sh[1])
    for p in L["poles"]:
        S.disc(p["id"], "pole", p["pos"], 0.2)
    for lp in L["lamps"]:
        if lp.get("pole") is None:
            S.disc(lp["id"], "lamp_post", tuple(lp.get("post_pos") or (lp["pos"][0], lp["pos"][2])), 0.12)
    return S


def runs(free, step):
    """(start, end) index pairs of the True runs of a 1-D bool array."""
    out, s = [], None
    for k, v in enumerate(free):
        if v and s is None:
            s = k
        if not v and s is not None:
            out.append((s, k - 1)); s = None
    if s is not None:
        out.append((s, len(free) - 1))
    return out


def blockers(S, pts):
    ids = S.at(pts)
    return sorted({S.items[k - 1][0] for k in ids[ids > 0]})


def check_routes(L, S, clear, fails):
    n = 0
    for rk in ("walk_route", "walk_route_2"):
        rt = L.get(rk) or []
        if len(rt) < 2:
            continue
        pl = Poly(rt)
        s = 0.0
        while s <= pl.length:
            p, tan = pl.at(s)
            nrm = np.array([tan[1], -tan[0]])
            offs = np.arange(-2.5, 2.5 + 1e-6, 0.05)
            pts = p + np.outer(offs, nrm)
            free = S.at(pts) == 0
            ok = False
            for a, b in runs(free, 0.05):
                w = offs[b] - offs[a] + 0.05
                if w >= clear and offs[a] <= 0.8 and offs[b] >= -0.8:
                    ok = True
                    break
            if not ok:
                fails.append(("route", "%s s=%.1f at (%.1f, %.1f)" % (rk, s, p[0], p[1]), blockers(S, pts[np.abs(offs) <= 1.4])))
            n += 1
            s += 0.25
    return n


def check_pavements(L, S, clear, fails, waives):
    core = np.array(next(b for b in L["boundaries"] if b["id"] == "bnd_core")["polyline"], float)
    roads = L["roads"]
    n = 0
    for r in roads:
        if r.get("zone") == "backdrop":
            continue
        pl = Poly(r["polyline"])
        hw = r["width"] / 2.0
        for side, key, sg in (("left", "sidewalk_left", -1), ("right", "sidewalk_right", 1)):
            sw = r.get(key)
            if not sw:
                continue
            wid = float(sw["width"])
            s = 0.25
            while s < pl.length:
                p, tan = pl.at(s)
                nrm = np.array([tan[1], -tan[0]]) * sg
                offs = np.arange(hw + 0.025, hw + wid, 0.05)
                pts = p + np.outer(offs, nrm)
                inside = points_in_poly(pts, core)
                if (inside.mean() < 0.8 or _on_other_road(pts, roads, r["id"]).mean() > 0.2
                        or _near_closed(L, p) < BND_SKIP):
                    s += 0.5
                    continue
                occ = S.at(pts)
                free = occ == 0
                best = max([offs[b] - offs[a] + 0.05 for a, b in runs(free, 0.05)] or [0.0])
                need = min(clear, wid - 0.05)
                if best < need - 1e-6:
                    ids = sorted({S.items[k - 1][0] for k in occ[occ > 0]})
                    kinds = {S.items[k - 1][1] for k in occ[occ > 0]}
                    furn = all(k in ("pole", "lamp_post", "wall") or k in KERB_FURNITURE for k in kinds)
                    guard = all(k != "wall" or _is_guard(L, i) for k, i in ((S.items[q - 1][1], S.items[q - 1][0]) for q in occ[occ > 0]))
                    tag = "%s %s s=%.1f at (%.1f, %.1f) free %.2f m of %.1f" % (r["id"], side, s, p[0], p[1], best, wid)
                    pmin = 0.3 if _near_signal(L, p) < 11.0 else PINCH_MIN
                    if wid < NARROW and furn and guard and best >= pmin - 1e-6:
                        waives.append(("pavement", tag, ids))
                    else:
                        fails.append(("pavement", tag, ids))
                n += 1
                s += 0.5
    return n


_GUARD = None
_CLOSED = None


def _near_signal(L, p):
    return min([float(np.linalg.norm(np.asarray(j["pos"]) - p)) for j in L["junctions"] if j.get("signal")] or [1e9])


def _near_closed(L, p):
    global _CLOSED
    if _CLOSED is None:
        _CLOSED = [np.asarray(b["polyline"], float) for b in L["boundaries"]
                   if b["kind"] in ("road_closed", "hoarding", "crossing_closed")]
    from geom import dist_point_polyline
    return min([abs(dist_point_polyline(p, q)) for q in _CLOSED] or [1e9])


def _is_guard(L, wid):
    global _GUARD
    if _GUARD is None:
        _GUARD = {w["id"] for w in L["walls"] if w["kind"] in ("guardrail",)}
    return wid in _GUARD


def _on_other_road(pts, roads, own):
    out = np.zeros(len(pts), bool)
    from geom import signed_dist_to_polyline
    for q in roads:
        if q["id"] == own:
            continue
        line = np.asarray(q["polyline"], float)
        lo, hi = line.min(0) - 30, line.max(0) + 30
        if (pts[:, 0].max() < lo[0] or pts[:, 0].min() > hi[0] or pts[:, 1].max() < lo[1] or pts[:, 1].min() > hi[1]):
            continue
        d, _ = signed_dist_to_polyline(pts, line)
        out |= d < q["width"] / 2.0
    return out


def check_spawns(L, S, fails):
    for sp in L["spawns"]:
        c = np.array([sp["pos"][0], sp["pos"][2]])
        g = np.arange(-SPAWN_R, SPAWN_R + 1e-6, 0.05)
        X, Z = np.meshgrid(g, g)
        m = X ** 2 + Z ** 2 <= SPAWN_R ** 2
        pts = c + np.stack([X[m], Z[m]], 1)
        occ = S.at(pts)
        rr = np.linalg.norm(pts - c, axis=1)
        bad = (occ > 0) & ~(np.array([S.items[k - 1][1] == "wall" for k in np.maximum(occ, 1)]) & (rr >= SPAWN_WALL))
        ids = sorted({S.items[k - 1][0] for k in occ[bad]})
        if ids:
            fails.append(("spawn", "%s at (%.1f, %.1f)" % (sp["id"], c[0], c[1]), ids))


CAR_KITS = ("Prop_KeiCar", "Prop_Minivan", "Prop_Car")
DRIVE_SKIP = CAR_KITS + ("Prop_Carport",) + SKIP_KITS


def check_drives(L, S, drive, fails):
    """Lots holding a car: a disc of diameter `drive` must be able to move from inside the lot onto a carriageway."""
    from scipy import ndimage
    cars = [np.array([p["pos"][0], p["pos"][2]]) for p in L["props"] if p["kit"] in CAR_KITS and not p.get("on_road")]
    kinds = np.array([it[1] for it in S.items] or ["-"])
    ids = [it[0] for it in S.items]
    pid_pos = {p["id"]: np.array([p["pos"][0], p["pos"][2]]) for p in L["props"]}
    roads = [r for r in L["roads"] if r["kind"] != "railway"]
    n = 0
    for lot in L["lots"]:
        poly = np.asarray(lot["outline"], float)
        if lot["use"] in ("building", "plaza", "railway_land") or not cars:
            continue
        inside = points_in_poly(np.array(cars), poly)
        if not inside.any():
            continue
        n += 1
        lo, hi = poly.min(0) - 45.0, poly.max(0) + 45.0
        win = S._win(lo, hi)
        if win is None:
            continue
        (i0, i1, j0, j1), P = win
        occ = S.occ[i0:i1, j0:j1].ravel()
        blk = occ > 0
        k = np.maximum(occ, 1) - 1
        kk = kinds[k]
        blk &= ~np.isin(kk, DRIVE_SKIP)
        # props standing in this lot (signs, bollards, sheds at the back) do not close the lot itself
        own = {ids[q] for q in np.unique(k[blk]) if ids[q] in pid_pos and points_in_poly(pid_pos[ids[q]][None], poly)[0]}
        if own:
            blk &= ~np.isin(np.array(ids, dtype=object)[k], list(own))
        blk = blk.reshape(i1 - i0, j1 - j0)
        dist = ndimage.distance_transform_edt(~blk) * RES
        ok = dist >= drive / 2.0
        lab, _ = ndimage.label(ok)
        inlot = points_in_poly(P, poly).reshape(blk.shape)
        cw = np.zeros(blk.shape, bool)
        for r in roads:
            pts = np.asarray(r["polyline"], float)
            for a, b in zip(pts[:-1], pts[1:]):
                ab = b - a
                t = np.clip(((P - a) @ ab) / max(ab @ ab, 1e-9), 0, 1)
                d = np.linalg.norm(P - (a + np.outer(t, ab)), axis=1)
                cw |= (d <= r["width"] / 2.0).reshape(blk.shape)
        a_ = set(np.unique(lab[inlot & ok])) - {0}
        b_ = set(np.unique(lab[cw & ok])) - {0}
        if not (a_ & b_):
            fails.append(("drive", "%s (%s) at (%.1f, %.1f): no %.1f m drive to a road" % (lot["id"], lot["use"], poly[:, 0].mean(),
                                                                                         poly[:, 1].mean(), drive), [lot["id"]]))
    return n


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--layout", default=DEFAULT)
    ap.add_argument("--clear", type=float, default=1.2)
    ap.add_argument("--drive", type=float, default=2.5)
    ap.add_argument("--verbose", action="store_true")
    a = ap.parse_args()
    L = json.load(open(a.layout, encoding="utf-8"))
    S = build_shapes(L)
    fails, waives = [], []
    nr = check_routes(L, S, a.clear, fails)
    npv = check_pavements(L, S, a.clear, fails, waives)
    check_spawns(L, S, fails)
    nd = check_drives(L, S, a.drive, fails)
    print("[walkable] layout v%s: %d obstacles; %d route stations, %d pavement stations, %d spawns, %d car lots"
          % (L["meta"].get("version"), len(S.items), nr, npv, len(L["spawns"]), nd))
    # group consecutive failures by their blockers
    def group(rows):
        out = {}
        for kind, where, ids in rows:
            key = (kind, tuple(ids))
            out.setdefault(key, []).append(where)
        return out
    gw = group(waives)
    print("[walkable] WAIVE (narrow pavement pinched by kerb-line street furniture, >= %.1f m left): %d stations, %d places"
          % (PINCH_MIN, len(waives), len(gw)))
    if a.verbose:
        for (kind, ids), ws in sorted(gw.items()):
            print("  waive %-8s %-50s %s (+%d)" % (kind, ",".join(ids)[:50], ws[0], len(ws) - 1))
    gf = group(fails)
    for (kind, ids), ws in sorted(gf.items()):
        print("  FAIL %-8s blockers %-60s %s%s" % (kind, ",".join(ids) or "-", ws[0], (" (+%d stations)" % (len(ws) - 1)) if len(ws) > 1 else ""))
    print("[walkable] %d failing stations in %d places" % (len(fails), len(gf)))
    print("[walkable]", "PASS" if not fails else "FAIL")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
