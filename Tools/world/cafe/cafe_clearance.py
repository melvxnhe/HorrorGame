"""cafe_clearance.py - walk-path clearance and wall-hung overlap checks for よたか珈琲店 (review C1-B: D1 blocker, D2). Owner: café
modeller. Runs inside cafe_build.py after the content file is written, or alone with the bpy venv from the repository root:

    /home/user/bpyvenv/bin/python Tools/world/cafe/cafe_clearance.py [--png]

What it does (café-local frame, cafe_common.py):
  1. Obstacle raster (2.5 cm cells) of everything a capsule (radius 0.30, height 1.80, GamePlayer) can hit between 0.30 m and 1.80 m
     above the local floor: every world-chunk polygon except Small_* (no colliders) and horizontal floors, the kit pieces that
     GameAssembler.Cafe gives a solid collider (doors and gates in their OPEN pose for the route, CLOSED for the door fronts; chairs,
     A-board, caution sign, shutters, nobori, the save bench), and the layout's potted olives / gate post near the café (olive 2 at
     its patched position C.OLIVE_2).
  2. Clearance = distance from a cell to the nearest obstacle (scipy EDT). A path is "w wide" where clearance >= w / 2.
  3. ROUTE (the night route, review D1): staff door -> corridor -> back door -> yard -> side passage -> gate -> street, in the night
     scene. For each leg, the widest possible path (max-min clearance) must be >= 0.90 m, or >= 0.80 m inside a door opening that is
     itself 0.85-0.90 m wide (the leaf thickness takes the rest).
  4. DOOR FRONTS: a 0.9 m deep zone the width of the opening in front of every door, on every side a player stands, must be free
     of obstacles (doors closed).
  5. GUEST routes (evening scene, chairs out): reported, not enforced.
  6. WALL: every wall-hung box / sign / wall kit (back within 1 cm of a wall face, depth <= 0.35 m, above 0.5 m) is tested against
     the others on the same face: no interpenetration, no sign buried inside a box (review D2).
Exit code 1 (and FAIL lines) when 3, 4 or 6 fail.
"""
import argparse
import math
import os
import sys

import numpy as np
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import cafe_common as C  # noqa: E402

RES = 0.025
X_MIN, X_MAX, Y_MIN, Y_MAX = -1.0, 14.5, -2.0, 16.5
NX, NY = int(round((X_MAX - X_MIN) / RES)), int(round((Y_MAX - Y_MIN) / RES))
BAND = (0.30, 1.80)
REQ = 0.90
REQ_DOORWAY = 0.80

# blocking kit colliders (GameAssembler.Cafe: CafeBox non-trigger)
JAMB = 0.05
SOLID_INTERACT = {"DoorHinged", "DoorSliding", "Drawer", "SavePoint"}
SOLID_PROP_PREFIX = ("Cafe_Chair", "Cafe_ABoard", "Cafe_CautionSign", "Cafe_Shutter", "Cafe_Roll", "Cafe_Nobori")


def floor_at(x, y):
    if 0.0 <= x <= C.WIDTH and 0.0 <= y <= C.DEPTH:
        return 0.0
    if y < 0.0 and x <= C.WIDTH:
        return -C.FFL + 0.15            # pavement top
    return C.YARD_Z


# ------------------------------------------------------------------------------------------------ geometry helpers
def clip_z(poly, z0, z1):
    def clip(pts, keep, inter):
        out = []
        n = len(pts)
        for i in range(n):
            a, b = pts[i], pts[(i + 1) % n]
            ka, kb = keep(a), keep(b)
            if ka:
                out.append(a)
            if ka != kb:
                out.append(inter(a, b))
        return out
    def at(z):
        def f(a, b):
            t = (z - a[2]) / (b[2] - a[2])
            return (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]), z)
        return f
    p = clip(poly, lambda q: q[2] >= z0, at(z0))
    if len(p) < 2:
        return []
    p = clip(p, lambda q: q[2] <= z1, at(z1))
    return p


class Raster:
    def __init__(self):
        self.occ = np.zeros((NY, NX), dtype=bool)

    def ij(self, x, y):
        return (y - Y_MIN) / RES, (x - X_MIN) / RES

    def poly2d(self, pts, dilate=True):
        """Fill a convex 2D polygon (or a degenerate one: a wall seen edge-on) into the raster. dilate: also every cell whose centre
        lies within 0.71 cell of an edge (obstacles are conservative); False for test zones (cell centres inside only)."""
        if not pts:
            return
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        if x1 < X_MIN or x0 > X_MAX or y1 < Y_MIN or y0 > Y_MAX:
            return
        i0, i1 = max(0, int((y0 - Y_MIN) / RES) - 1), min(NY - 1, int((y1 - Y_MIN) / RES) + 1)
        j0, j1 = max(0, int((x0 - X_MIN) / RES) - 1), min(NX - 1, int((x1 - X_MIN) / RES) + 1)
        jj, ii = np.meshgrid(np.arange(j0, j1 + 1), np.arange(i0, i1 + 1))
        cx = X_MIN + (jj + 0.5) * RES
        cy = Y_MIN + (ii + 0.5) * RES
        n = len(pts)
        # distance of each cell centre to the polygon: inside (convex) or within half a cell of an edge
        inside = np.ones_like(cx, dtype=bool)
        area = sum(pts[k][0] * pts[(k + 1) % n][1] - pts[(k + 1) % n][0] * pts[k][1] for k in range(n))
        sgn = 1.0 if area >= 0 else -1.0
        near = np.zeros_like(cx, dtype=bool)
        h = RES * 0.71
        for k in range(n):
            ax, ay = pts[k]; bx, by = pts[(k + 1) % n]
            ex, ey = bx - ax, by - ay
            L2 = ex * ex + ey * ey
            if abs(area) > 1e-9:
                inside &= (sgn * (ex * (cy - ay) - ey * (cx - ax)) >= 0)
            if L2 < 1e-12:
                d = np.hypot(cx - ax, cy - ay)
            else:
                t = np.clip(((cx - ax) * ex + (cy - ay) * ey) / L2, 0, 1)
                d = np.hypot(cx - (ax + t * ex), cy - (ay + t * ey))
            near |= d <= h
        if abs(area) <= 1e-9:
            inside[:] = False
        self.occ[i0:i1 + 1, j0:j1 + 1] |= (inside | near) if dilate else inside

    def circle(self, x, y, r):
        n = 16
        self.poly2d([(x + r * math.cos(2 * math.pi * k / n), y + r * math.sin(2 * math.pi * k / n)) for k in range(n)])


def add_mb(rast, mb, zf_func, xf=None):
    """All faces of an MB (optionally transformed by xf(v) -> local (x, y, z)) that reach into the capsule band."""
    V = mb.V if xf is None else [xf(v) for v in mb.V]
    for f in mb.F:
        pts = [V[i] for i in f]
        cx = sum(p[0] for p in pts) / len(pts); cy = sum(p[1] for p in pts) / len(pts)
        zf = zf_func(cx, cy)
        zs = [p[2] for p in pts]
        if max(zs) - min(zs) < 1e-4 and abs(zs[0] - zf) < 0.02:
            continue                    # a floor
        q = clip_z(pts, zf + BAND[0], zf + BAND[1])
        if len(q) >= 2:
            rast.poly2d([(p[0], p[1]) for p in q])


def ldir(bearing):
    a = math.radians(bearing - 235.0)
    return (math.cos(a), math.sin(a))


def kit_xf(pos_local, facing, roll=0.0):
    """Kit frame -> café local: kit +X = bearing facing + 270, kit +Y = facing + 180 (front -Y faces `facing`)."""
    ex, ey = ldir(facing + 270.0)
    fx, fy = ldir(facing + 180.0)
    px, py, pz = pos_local
    flip = abs((roll % 360.0) - 180.0) < 1.0
    def f(v):
        x, y, z = v
        if flip:                        # roll 180 about the forward axis (kit Y): X and Z change sign
            x, z = -x, -z
        return (px + x * ex + y * fx, py + x * ey + y * fy, pz + z)
    return f


def w2l_vec(v):
    e, n = v[0], v[2]
    return (e * C.SW[0] + n * C.SW[1], e * C.BACK[0] + n * C.BACK[1])


def kit_box(mb_list):
    """Axis box (kit frame) around every vertex of a kit's objects (GameAssembler.Cafe's CafeBox uses the mesh bounds)."""
    pts = []
    for (mb, loc) in mb_list:
        pts += [(v[0] + loc[0], v[1] + loc[1], v[2] + loc[2]) for v in mb.V]
    a = np.array(pts)
    return a.min(axis=0), a.max(axis=0)


def add_kit_box(rast, lo, hi, xf, zf):
    zlo, zhi = lo[2], hi[2]
    w0 = xf((0, 0, zlo))[2]; w1 = xf((0, 0, zhi))[2]
    z0, z1 = min(w0, w1), max(w0, w1)
    if z1 < zf + BAND[0] or z0 > zf + BAND[1]:
        return
    corners = [xf((x, y, zlo)) for (x, y) in ((lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1]))]
    rast.poly2d([(p[0], p[1]) for p in corners])


# ------------------------------------------------------------------------------------------------ scene raster
def build_raster(chunks, kits, content, scene, doors_open, level_z=None, skip_ids=()):
    """chunks: {chunk: {obj: MB}}; kits: {kit: {obj: (MB, loc)}}; level_z: a fixed floor (the stair landing) instead of floor_at."""
    zf_func = (lambda x, y: level_z) if level_z is not None else floor_at
    r = Raster()
    for objs in chunks.values():
        for name, mb in objs.items():
            if name.startswith("Small_"):
                continue
            add_mb(r, mb, zf_func)
    def kit_place(d, kit, local, facing, roll=0.0, open_off=None):
        if kit not in kits:
            return
        lo, hi = kit_box(list(kits[kit].values()))
        pos = list(local)
        if open_off is not None:
            dx, dy = w2l_vec(open_off)
            pos = [pos[0] + dx, pos[1] + dy, pos[2]]
        xf = kit_xf(pos, facing, roll)
        zf = zf_func(pos[0], pos[1])
        add_kit_box(r, lo, hi, xf, zf)
    for d in content["interactables"]:
        if scene not in d.get("scenes", []) or d["id"] in skip_ids:
            continue
        t = d["type"]
        do_open = doors_open and d["id"] in ROOM_DOORS        # fridge / locker doors and drawers stay shut on a walk
        if t == "AutoDoor":
            for lf in d["leaves"]:
                kit_place(d, lf["kit"], lf["local"], lf["facing"], open_off=lf["openOffset"] if do_open else None)
            continue
        if t not in SOLID_INTERACT:
            continue
        if t == "DoorHinged":
            f = d["facing"] + (d["openAngle"] if do_open and not d.get("locked") else 0.0)
            if do_open and d["id"] == "cafe_door_back":
                f = d["facing"] + d["openAngle"]          # the player unlocks it with the key on the night route
            kit_place(d, d["kit"], d["local"], f)
        elif t == "DoorSliding":
            kit_place(d, d["kit"], d["local"], d["facing"], open_off=d["openOffset"] if do_open and not d.get("locked") else None)
        else:
            kit_place(d, d["kit"], d["local"], d["facing"])
    for d in content["props"]:
        if scene not in d.get("scenes", []):
            continue
        if d["kit"].startswith(SOLID_PROP_PREFIX):
            kit_place(d, d["kit"], d["local"], d["facing"], d.get("roll", 0.0))
    # layout items by the café (olives: pots with a 0.35 m canopy radius; the gate post)
    if level_z is None:
        for (x, y) in (C.OLIVE_1, C.OLIVE_2):
            r.circle(x, y, 0.30)
        r.circle(13.42, 0.25, 0.08)
    return r


def clearance(r):
    free = ~r.occ
    return ndimage.distance_transform_edt(free) * RES - RES / 2


def cell(x, y):
    return int((y - Y_MIN) / RES), int((x - X_MIN) / RES)


def widest(cl, a, b):
    """Max over paths a -> b of the min clearance (as a width, 2 x clearance), by thresholding + connectivity. Also returns the
    bottleneck point (a cell at the threshold on the connecting component, nearest the straight line a-b)."""
    def best(p, rad=0.5):
        """The route point is a place, not a cell: start from the clearest cell within `rad` of it."""
        i, j = cell(*p)
        k = int(rad / RES)
        win = cl[max(0, i - k):i + k + 1, max(0, j - k):j + k + 1]
        di, dj = np.unravel_index(int(np.argmax(win)), win.shape)
        return (max(0, i - k) + di, max(0, j - k) + dj)
    ia, ib = best(a), best(b)
    lo, hi = 0.0, float(min(cl[ia], cl[ib]))
    if hi <= 0:
        return 0.0, a
    for _ in range(22):
        mid = (lo + hi) / 2
        lab, _n = ndimage.label(cl >= mid)
        if lab[ia] != 0 and lab[ia] == lab[ib]:
            lo = mid
        else:
            hi = mid
    lab, _n = ndimage.label(cl >= lo)
    comp = lab == lab[ia]
    near = comp & (cl < lo + 2 * RES)
    ii, jj = np.nonzero(near)
    if len(ii):
        px = X_MIN + (jj + 0.5) * RES; py = Y_MIN + (ii + 0.5) * RES
        ax, ay = a; bx, by = b
        ex, ey = bx - ax, by - ay; L2 = ex * ex + ey * ey + 1e-9
        t = np.clip(((px - ax) * ex + (py - ay) * ey) / L2, 0, 1)
        d = np.hypot(px - (ax + t * ex), py - (ay + t * ey))
        k = int(np.argmin(d))
        at = (round(float(px[k]), 2), round(float(py[k]), 2))
    else:
        at = a
    return 2 * lo, at


# ------------------------------------------------------------------------------------------------ the checks
ROUTE = [("staff door, guest side", (4.15, 9.95)), ("corridor, by the switches", (4.15, 11.0)), ("corridor, at the back door", (4.15, 13.35)),
         ("yard, outside the back door", (4.3, 14.45)), ("yard, mid", (8.0, 14.5)), ("side passage, back", (12.72, 14.6)),
         ("side passage, by the gas meter", (12.72, 12.9)), ("side passage, inside the gate", (12.72, 0.8)), ("street", (12.72, -0.6))]
DOORWAY_LEGS = {(0, 1), (2, 3)}        # legs that pass through a 0.9 m door opening

# (name, centre on the wall line, normal (into side +1), opening width, sides, level, wall thickness, own interactable id: its leaf is not
#  an obstacle in front of itself)
DOORS = [("staff door", ((C.STAFF_DOOR_X0 + C.STAFF_DOOR_X1) / 2, C.Y_SERVICE), (0, 1), 0.98, (-1, 1), None, C.PART_T, 'cafe_door_staff'),
         ("kitchen door", (C.X_KITCHEN_E, 11.975), (1, 0), 0.85, (-1, 1), None, C.PART_T, 'cafe_door_kitchen'),
         ("staff-room door", (C.X_CORR_E, 11.975), (1, 0), 0.85, (-1, 1), None, C.PART_T, 'cafe_door_staffroom'),
         ("back door", ((C.BACK_DOOR_X0 + C.BACK_DOOR_X1) / 2, C.DEPTH - C.WALL_T / 2), (0, 1), C.BACK_DOOR_X1 - C.BACK_DOOR_X0, (-1, 1), None, C.WALL_T, 'cafe_door_back'),
         ("WC door", (8.65, C.Y_TOILET_LOBBY), (0, 1), 0.7, (-1, 1), None, C.PART_T, 'cafe_door_wc'),
         ("accessible WC door", (10.65, C.Y_TOILET_LOBBY), (0, 1), 0.9, (-1, 1), None, C.PART_T, 'cafe_door_wc_acc'),
         ("toilet lobby doorway", (10.1, C.Y_SERVICE), (0, 1), 0.8, (-1, 1), None, C.PART_T, None),
         ("pantry doorway", (0.75, C.PANTRY_Y), (0, 1), 0.8, (-1,), None, 0.08, None),
         ("inner auto door", (10.85, 1.8), (0, 1), 1.0, (-1, 1), None, 0.06, 'cafe_door_inner'),
         ("outer auto door", (11.0, 0.06), (0, 1), 1.0, (-1, 1), None, 0.12, 'cafe_door_outer'),
         ("side gate", (12.72, 0.25), (0, 1), 1.36, (-1, 1), None, 0.04, 'cafe_gate_side'),
         ("upper-floor door (landing)", ((C.UPPER_DOOR_X0 + C.UPPER_DOOR_X1) / 2, C.DEPTH), (0, 1), 0.86, (1,), C.FLOOR2, 0.0, 'cafe_door_upstairs')]

ROOM_DOORS = {d[7] for d in DOORS if d[7]}

# the shop front is shuttered at night (the auto doors are behind the shutter): their fronts are checked in the evening dressing
DOOR_SCENE = {"inner auto door": "evening", "outer auto door": "evening"}

GUEST = [("entrance -> order point", [(11.0, -0.6), (10.85, 0.9), (10.85, 2.4), (3.2, 2.1)]),
         ("order point -> pick-up -> back half", [(3.2, 2.1), (3.0, 6.1), (4.4, 7.4), (7.15, 7.9)]),
         ("main floor -> toilets", [(9.0, 7.6), (10.1, 10.2), (10.1, 11.2)]),
         ("bar aisle -> staff door (staff)", [(1.1, 1.6), (1.1, 9.4), (2.0, 10.15), (4.15, 10.15)])]


def door_zone_ok(r, door):
    name, (cx, cy), (nx, ny), w, sides, level, t, _own = door
    res = []
    for s in sides:
        d0 = max(t / 2, 0.1)                 # the leaf's own lever / pull (0.1 from its centre) is part of the door
        d1 = d0 + 0.9
        tx, ty = -ny, nx
        hw = w / 2 - JAMB                    # a 5 cm strip by each jamb is wall-face territory (keypads, plates); the zone stays >= 0.9 m wide on a 1.0 m door
        pts = [(cx + tx * a + nx * s * d, cy + ty * a + ny * s * d) for (a, d) in ((-hw, d0 + 0.01), (hw, d0 + 0.01), (hw, d1), (-hw, d1))]
        sub = Raster()
        sub.poly2d(pts, dilate=False)
        hit = sub.occ & r.occ
        n = int(sub.occ.sum()); k = int(hit.sum())
        where = None
        if k:
            ii, jj = np.nonzero(hit)
            where = (round(float(X_MIN + (jj.mean() + 0.5) * RES), 2), round(float(Y_MIN + (ii.mean() + 0.5) * RES), 2))
        res.append((s, k, n, where))
    return res


def wall_items(chunks_record, kit_boxes):
    """Wall-hung items per wall face: [(face key, kind, name, along0, along1, z0, z1, d0, d1)] (d = distance out from the face)."""
    faces_x = {}; faces_y = {}
    # wall faces (café interior): x faces and y faces with their outward sign into the room
    FX = [(C.WALL_T, 1), (C.WIDTH - C.WALL_T, -1), (C.X_KITCHEN_E - C.PART_T / 2, -1), (C.X_KITCHEN_E + C.PART_T / 2, 1),
          (C.X_CORR_E - C.PART_T / 2, -1), (C.X_CORR_E + C.PART_T / 2, 1), (C.X_STAFF_E - C.PART_T / 2, -1), (C.X_STAFF_E + C.PART_T / 2, 1)]
    FY = [(C.DEPTH - C.WALL_T, -1), (C.Y_SERVICE - C.PART_T / 2, -1), (C.Y_SERVICE + C.PART_T / 2, 1), (C.Y_TOILET_LOBBY - C.PART_T / 2, -1)]
    items = []
    def classify(kind, name, x0, x1, y0, y1, z0, z1):
        if z1 < 0.5:
            return
        for (fx, s) in FX:
            back = x0 if s > 0 else x1
            depth = x1 - x0
            if abs(back - fx) <= 0.01 and depth <= 0.35 and (x1 - x0) < (y1 - y0) + 0.3:
                items.append((("x", round(fx, 3), s), kind, name, y0, y1, z0, z1, 0.0 if kind == "quad" else 0.0, depth))
                return
        for (fy, s) in FY:
            back = y0 if s > 0 else y1
            depth = y1 - y0
            if abs(back - fy) <= 0.01 and depth <= 0.35:
                items.append((("y", round(fy, 3), s), kind, name, x0, x1, z0, z1, 0.0, depth))
                return
    for (kind, name, bounds) in chunks_record:
        classify(kind, name, *bounds)
    for (name, bounds) in kit_boxes:
        classify("kit", name, *bounds)
    return items


def wall_clashes(items):
    out = []
    by = {}
    for it in items:
        by.setdefault(it[0], []).append(it)
    for face, lst in by.items():
        for i in range(len(lst)):
            for j in range(i + 1, len(lst)):
                a, b = lst[i], lst[j]
                ox = min(a[4], b[4]) - max(a[3], b[3])
                oz = min(a[6], b[6]) - max(a[5], b[5])
                if ox <= 0.01 or oz <= 0.01 or ox * oz < 4e-4:
                    continue
                # depth: both start at the wall (d 0); a thin thing mounted on the front of a thicker one is fine only if it is a
                # quad / plate lying on that front. Two solid boxes from the same wall that overlap in (along, z) interpenetrate.
                if a[1] == "quad" or b[1] == "quad":
                    continue
                if a[8] < 0.004 or b[8] < 0.004:
                    continue                # a decal-thin plate on the wall behind / under something
                out.append((face, a[2], b[2], round(ox, 3), round(oz, 3)))
    return out


def run(chunks, kits, content, record=None, png=None, log=print):
    fails = 0
    night = build_raster(chunks, kits, content, "night", doors_open=True)
    cl = clearance(night)
    log("[clearance] night route (doors open; capsule r 0.30 h 1.80; required width %.2f m, %.2f m in a 0.9 m door opening)" % (REQ, REQ_DOORWAY))
    for k in range(len(ROUTE) - 1):
        (na, a), (nb, b) = ROUTE[k], ROUTE[k + 1]
        w, at = widest(cl, a, b)
        need = REQ_DOORWAY if (k, k + 1) in DOORWAY_LEGS else REQ
        ok = w >= need - 1e-3
        fails += 0 if ok else 1
        log("  %s  %-30s -> %-32s widest %.2f m (need %.2f), narrowest at %s" % ("PASS" if ok else "FAIL", na, nb, w, need, at))
    closed = build_raster(chunks, kits, content, "night", doors_open=False)
    landing = build_raster(chunks, kits, content, "night", doors_open=False, level_z=C.FLOOR2)
    log("[clearance] door fronts: 0.9 m deep x (opening - 2 x %.2f m), every side a player stands, doors closed (night dressing; auto doors: evening)" % JAMB)
    for door in DOORS:
        scene = DOOR_SCENE.get(door[0], "night")
        rr = build_raster(chunks, kits, content, scene, doors_open=False, level_z=door[5], skip_ids=(door[7],)) if door[7] or scene != "night" \
            else (landing if door[5] is not None else closed)
        for (s, k, n, where) in door_zone_ok(rr, door):
            ok = k == 0
            fails += 0 if ok else 1
            log("  %s  %-28s side %+d  %s" % ("PASS" if ok else "FAIL", door[0], s, "clear" if ok else "%d/%d cells blocked around %s" % (k, n, where)))
    ev = build_raster(chunks, kits, content, "evening", doors_open=True)
    cle = clearance(ev)
    log("[clearance] guest / staff routes, evening (chairs out): reported, not enforced (RC§2.5 asks 1.2 m for the main aisle)")
    for (name, pts) in GUEST:
        ws = [widest(cle, pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
        w = min(x[0] for x in ws); at = min(ws, key=lambda x: x[0])[1]
        log("  INFO  %-40s widest %.2f m, narrowest at %s" % (name, w, at))
    if record is not None:
        items = wall_items(record["chunks"], record["kits"])
        clashes = wall_clashes(items)
        log("[clearance] wall-hung items: %d on %d wall faces, %d interpenetrations" % (len(items), len({i[0] for i in items}), len(clashes)))
        for (face, a, b, ox, oz) in clashes:
            fails += 1
            log("  FAIL  wall %s: %s x %s overlap %.2f x %.2f m" % (face, a, b, ox, oz))
    if png:
        try:
            from PIL import Image
            img = np.zeros((NY, NX, 3), dtype=np.uint8)
            img[...] = (40, 40, 40)
            c = np.clip(cl, 0, 1.0)
            ok = cl >= REQ / 2
            img[~night.occ] = np.stack([(60 + 120 * c[~night.occ]).astype(np.uint8)] * 3, axis=-1)
            img[ok & ~night.occ] = (70, 150, 80)
            img[night.occ] = (180, 40, 40)
            for (_n, (x, y)) in ROUTE:
                i, j = cell(x, y)
                img[max(0, i - 3):i + 4, max(0, j - 3):j + 4] = (250, 220, 40)
            # café frame: x right... flip so y (back) is up in the picture
            Image.fromarray(img[::-1]).resize((NX, NY)).save(png)
            log("[clearance] map %s (green: >= %.2f m wide path possible, red: obstacles, yellow: route points)" % (png, REQ))
        except Exception as e:      # noqa: BLE001
            log("[clearance] map not written: %s" % e)
    log("[clearance] %s (%d failing checks)" % ("OK" if fails == 0 else "FAILED", fails))
    return fails


def collect(atlas_index):
    """Build the café meshes in memory (no Blender objects) with the box / quad recorder on."""
    import json
    import cafe_geo as G
    import cafe_kits as K
    import cafe_lib as Lb
    import cafe_place as P
    with open(atlas_index, encoding="utf-8") as f:
        G.ATLAS.update(json.load(f))
    Lb.RECORD = []
    chunks = {"Cafe_Shell": G.shell()}
    chunks.update(G.props())
    chunks.update(G.outside())
    rec = Lb.RECORD
    Lb.RECORD = None
    names = {}
    for objs in chunks.values():
        for name, mb in objs.items():
            names[id(mb)] = name
    kits = K.all_kits()
    content = P.content()
    return chunks, kits, content, rec, names


def record_for(chunks, kits, content, rec, names):
    """Wall-hung candidates: boxes / quads of the props chunks, plus every wall kit placement as its axis box in the café frame."""
    out = []
    for (kind, mbid, data, mat) in rec:
        name = names.get(mbid, "?")
        if not name.startswith(("Int_BackProps", "Int_FloorProps", "Int_BarProps", "Small_")):
            continue
        if kind == "box":
            out.append(("box", "%s %s @(%.2f,%.2f,%.2f)" % (name, mat[8:], data[0], data[2], data[4]), data))
        else:
            (cx, cy, cz), ax, w, h = data
            if ax in ("+x", "-x"):
                b = (cx, cx, cy - w / 2, cy + w / 2, cz - h / 2, cz + h / 2)
            elif ax in ("+y", "-y"):
                b = (cx - w / 2, cx + w / 2, cy, cy, cz - h / 2, cz + h / 2)
            else:
                continue
            out.append(("quad", "%s quad %s @(%.2f,%.2f,%.2f)" % (name, mat[8:], cx, cy, cz), b))
    kb = []
    for d in content["interactables"] + content["props"]:
        kit = d.get("kit")
        if not kit or kit not in kits or "evening" not in d.get("scenes", []) and "night" not in d.get("scenes", []):
            continue
        if not kit.startswith(("Cafe_Board", "Cafe_Clipboard", "Cafe_Switch", "Cafe_Paper_Notice")):
            continue
        lo, hi = kit_box(list(kits[kit].values()))
        xf = kit_xf(d["local"], d["facing"])
        pts = [xf((x, y, z)) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
        a = np.array(pts)
        kb.append(("kit " + d["id"], (a[:, 0].min(), a[:, 0].max(), a[:, 1].min(), a[:, 1].max(), a[:, 2].min(), a[:, 2].max())))
    return {"chunks": out, "kits": kb}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--png", action="store_true", help="write Captures/world/cafe_clearance.png")
    a = ap.parse_args([x for x in sys.argv[1:] if x != "--"])
    repo = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
    idx = os.path.join(repo, "Assets", "Iwatsuki", "Art", "Textures", "Cafe_Signs", "Cafe_Atlas_index.json")
    chunks, kits, content, rec, names = collect(idx)
    png = os.path.join(repo, "Captures", "world", "cafe_clearance.png") if a.png else None
    fails = run(chunks, kits, content, record_for(chunks, kits, content, rec, names), png=png)
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
