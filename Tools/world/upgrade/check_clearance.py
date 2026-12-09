"""check_clearance.py - parked-car clearance check for the Iwatsuki world (owner: layout, U1 round 2; REVIEW_U1_1 Integration 1-3).

Assembles the parked cars the way IwWorldBuilder.Kit / Tools/world/blender/preview.py place kit props, from the EXPORTED FBX:
  - car piece = Prop_Instances.json `fbx` for the prop id, else <kit>.fbx; position = layout pos, total yaw = facing
    (Blender rot z = 180 - facing, kit front = Blender -Y), base height = ground snap at the footprint centre (IwWorldBuilder.SnapY:
    highest upward collider surface within [y - 0.15, y + 0.25]).
  - body box per car piece: length = the piece's length (also = Prop_Colliders.json size z), width = the body without the door
    mirrors (vertices 0.3-0.9 m high; the Prop_Colliders box includes the unfolded mirrors, REVIEW NIT 8), height 0.3-1.2 m above
    the car's base.

and reports every car whose body box
  mesh   intersects a building mesh (b_*, incl. *_detail), Streets_Walls or Streets_Poles (triangles clipped to the box);
  prop   overlaps another kit prop's collider box (Prop_Colliders.json; LockPlates etc. under 0.3 m never count) or another car body;
  veg    has a vegetation trunk / pot (layout vegetation except weeds / grass_patch) inside the car rectangle + 0.3 m;
  kerb   straddles a level change: the ground under its four tyre contact patches (and its snapped base) differs by more than
         KERB_TOL (a kerb or pad edge under some wheels, not all: wheels sink into the pavement or float);
  step   has ground higher than base + STEP_TOL anywhere under the body (porch steps, a plinth, a raised pavement under the car);
--suggest searches, per car with a hit, the smallest nudge (front/left in the car's frame, cost |front| + 1.5 |left|, within
--reach / --side) that clears all of the above except vegetation (the layout moves the plant instead), against the other cars
where they are now, without pushing a house-yard / car-park car more than ROAD_TOL (or more than it already does) into a road
carriageway (layout polyline +- width / 2).

For mesh / prop hits: `depth` = how far the box must shrink per side to clear (REVIEW_U1_1 convention), and the smallest single
nudge that clears that obstacle, as `front/rear/left/right` = moving the car towards its own front / rear / left / right side.
The per-car line `fix` is the smallest single nudge that clears ALL its mesh / prop hits (it does not check new hits there).

  /home/user/bpyvenv/bin/python Tools/world/upgrade/check_clearance.py                  # all cars; exit 1 on any hit
  /home/user/bpyvenv/bin/python Tools/world/upgrade/check_clearance.py --ids pr_minivan_012,pr_keicar_019 --verbose
  /home/user/bpyvenv/bin/python Tools/world/upgrade/check_clearance.py --json /tmp/clearance.json
  /home/user/bpyvenv/bin/python Tools/world/upgrade/check_clearance.py --as-piece pr_minivan_007=Prop_Car_Hatch    # what-if
  /home/user/bpyvenv/bin/python Tools/world/upgrade/check_clearance.py --suggest      # + smallest clearing nudge per failing car
Runs in about 10 s (imports the Bldg_*, Streets_* and Nature_Ground chunks; no render).
"""
import argparse
import json
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "Tools", "world", "blender"))
import wlib  # noqa: E402
import bpy  # noqa: E402
import mathutils  # noqa: E402

KIT_DIR = wlib.KIT_DIR
WORLD_DIR = wlib.WORLD_DIR
CAR_KITS = ("Prop_KeiCar", "Prop_Minivan", "Prop_Car")
BODY_Z = (0.3, 1.2)                 # body band above the car base (REVIEW_U1_1 Integration 1)
WIDTH_BAND = (0.3, 0.9)             # vertices used for the body width: below the door mirrors
VEG_PAD = 0.3                       # vegetation trunk / pot within the car rectangle + 0.3 m (REVIEW_U1_1 Integration 2)
VEG_SKIP = ("weeds", "grass_patch")
KERB_TOL = 0.05                     # m: tyre contact patches (and the base) more than this apart in height = straddling a kerb / pad edge
STEP_TOL = 0.22                     # m: ground (steps, plinths, kerbs) under the body higher than base + this hits the underbody / bumpers
ROAD_TOL = 0.5                      # --suggest: m a nudged house-yard / car-park car may reach into a carriageway; street cars exempt
MESH_TOL = 0.01                     # m of depth below which a contact is ignored (touching)
SAMPLE = 0.03                       # m spacing of the surface samples inside the box
# IwWorldConfig.NoColliderTokens (+ "detail", U1 creator rules): objects without a MeshCollider are not ground
NO_COLLIDER_TOKENS = ("wire", "cable", "leaves", "leaf", "foliage", "canopy", "decal", "marking", "weed", "trees", "detail")
SNAP_UP, SNAP_DOWN, SNAP_MAX_LAYOUT_Y = 0.25, 0.15, 0.5
SKIP_CHUNKS = ("Nature_MoundTrees", "Nature_Weeds", "Streets_Wires", "Streets_Markings", "Streets_Backdrop", "Bldg_Backdrop")


def log(*a):
    print("[clearance]", *a)
    sys.stdout.flush()


def import_fbx(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path)
    return [o for o in bpy.data.objects if o not in before]


def obstacle_class(name):
    n = name.lower()
    if "decal" in n:
        return None
    if name.startswith("b_"):
        return "bldg"
    if n.startswith("streets_walls"):
        return "wall"
    if n.startswith("streets_poles"):
        return "pole"
    return None


def mesh_tris(o):
    """World-space triangles (N, 3, 3) of a mesh object."""
    me = o.data
    me.calc_loop_triangles()
    nv, nt = len(me.vertices), len(me.loop_triangles)
    if nt == 0:
        return np.zeros((0, 3, 3))
    co = np.empty(nv * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    mw = np.array(o.matrix_world)
    co = co @ mw[:3, :3].T + mw[:3, 3]
    ix = np.empty(nt * 3, dtype=np.int64)
    me.loop_triangles.foreach_get("vertices", ix)
    return co[ix.reshape(-1, 3)]


# ---------------------------------------------------------------- scene

class World:
    def __init__(self):
        wlib.reset_scene()
        t0 = time.time()
        tris, owner, names = [], [], []
        nchunks = 0
        for fn in sorted(os.listdir(WORLD_DIR)):
            if not fn.endswith(".fbx") or fn.startswith(SKIP_CHUNKS):
                continue
            objs = import_fbx(os.path.join(WORLD_DIR, fn))
            nchunks += 1
            for o in objs:
                if o.type != "MESH":
                    continue
                cls = obstacle_class(o.name)
                if cls is None:
                    continue
                t = mesh_tris(o)
                if len(t):
                    tris.append(t)
                    owner.append(np.full(len(t), len(names)))
                    names.append((cls, o.name))
        self.tris = np.concatenate(tris)
        self.owner = np.concatenate(owner)
        self.names = names
        self.lo = self.tris.min(axis=1)
        self.hi = self.tris.max(axis=1)
        self.dg = bpy.context.evaluated_depsgraph_get()
        self.sc = bpy.context.scene
        log("world: %d chunks, %d obstacle objects, %d obstacle triangles (%.0f s)" % (nchunks, len(names), len(self.tris), time.time() - t0))

    def ground(self, x, y, top, bottom, names=None):
        """Highest upward collider surface under (x, y) between top and bottom (Blender frame), or None."""
        o = mathutils.Vector((x, y, top))
        down = mathutils.Vector((0.0, 0.0, -1.0))
        while o.z > bottom:
            hit, loc, nor, idx, ob, mx = self.sc.ray_cast(self.dg, o, down, distance=o.z - bottom)
            if not hit:
                if names is not None:
                    names.append("%-24s" % "-")
                return None
            if nor.z > 0.5 and not any(t in ob.name.lower() for t in NO_COLLIDER_TOKENS):
                if names is not None:
                    names.append("%-17s %+.2f" % (ob.name[:17], loc.z))
                return loc.z
            o = loc + down * 1e-4
        return None

    def snap(self, x, z, y):
        """IwWorldBuilder.SnapY (layout x, z, y)."""
        if y > SNAP_MAX_LAYOUT_Y:
            return y
        g = self.ground(x, z, y + SNAP_UP + 0.01, y - SNAP_DOWN)
        return y if g is None else g


# ---------------------------------------------------------------- car pieces

class CarPiece:
    """Body box of one car FBX in its kit frame (Blender: x right-left, y length, front at -y)."""

    def __init__(self, path):
        self.path = path
        self.name = os.path.splitext(os.path.basename(path))[0]
        objs = import_fbx(path)
        pts = []
        for o in objs:
            if o.type == "MESH":
                mw = o.matrix_world
                pts += [tuple(mw @ v.co) for v in o.data.vertices]
        for o in objs:
            bpy.data.objects.remove(o)
        a = np.array(pts)
        band = a[(a[:, 2] >= WIDTH_BAND[0]) & (a[:, 2] <= WIDTH_BAND[1])]
        body = a[(a[:, 2] >= BODY_Z[0]) & (a[:, 2] <= BODY_Z[1])]
        self.hw = float(np.abs(band[:, 0]).max())
        self.v0, self.v1 = float(body[:, 1].min()), float(body[:, 1].max())
        self.length = self.v1 - self.v0
        # tyre contact patches: the lowest vertices (z < 0.04), one cluster per corner
        low = a[a[:, 2] < 0.04]
        self.wheels = []
        for sx, sy in ((1, -1), (-1, -1), (1, 1), (-1, 1)):          # FL FR RL RR (front = -y, left = +x)
            q = low[(np.sign(low[:, 0]) == sx) & (np.sign(low[:, 1]) == sy)]
            if len(q):
                self.wheels.append((float(q[:, 0].mean()), float(q[:, 1].mean())))
        if len(self.wheels) != 4:          # fallback: track 0.85 x body width, axles at 0.3 x length from the centre
            vc = (self.v0 + self.v1) / 2
            self.wheels = [(sx * self.hw * 0.85, vc + sy * self.length * 0.3) for sx, sy in ((1, -1), (-1, -1), (1, 1), (-1, 1))]


_pieces = {}


def car_piece(path):
    if path not in _pieces:
        _pieces[path] = CarPiece(path)
    return _pieces[path]


PIECE_OVERRIDE = {}                 # --as-piece id=Piece: test a car as another kit piece (e.g. the vehicles owner's planned swap)


def resolve_fbx(prop, instances):
    if prop["id"] in PIECE_OVERRIDE:
        return os.path.join(KIT_DIR, PIECE_OVERRIDE[prop["id"]] + ".fbx")
    ov = instances.get(prop["id"]) or {}
    if ov.get("fbx"):
        p = os.path.join(REPO, ov["fbx"])
        if os.path.exists(p):
            return p
    p = os.path.join(KIT_DIR, prop["kit"] + ".fbx")
    if os.path.exists(p):
        return p
    vs = sorted(f for f in os.listdir(KIT_DIR) if f.startswith(prop["kit"] + "_") and f.endswith(".fbx"))
    return os.path.join(KIT_DIR, vs[abs(int(prop.get("variant", 0))) % len(vs)]) if vs else None


# ---------------------------------------------------------------- geometry

class Box:
    """Car body box: kit frame placed at (x, y) Blender, rotation rz, base z."""

    def __init__(self, piece, x, y, base, facing):
        self.piece = piece
        self.pos = np.array([x, y])
        self.base = base
        rz = math.radians(180.0 - facing)
        c, s = math.cos(rz), math.sin(rz)
        self.R = np.array([[c, -s], [s, c]])          # local (u, v) -> world (x, y)
        self.hw = piece.hw
        self.v0, self.v1 = piece.v0, piece.v1
        self.z0, self.z1 = base + BODY_Z[0], base + BODY_Z[1]

    def to_local(self, xy):
        return (np.asarray(xy) - self.pos) @ self.R          # = R^T (p - pos)

    def to_world(self, uv):
        return np.asarray(uv) @ self.R.T + self.pos

    def corners(self, pad=0.0):
        u, v0, v1 = self.hw + pad, self.v0 - pad, self.v1 + pad
        return self.to_world(np.array([[-u, v0], [u, v0], [u, v1], [-u, v1]]))

    def aabb(self, pad=0.0):
        c = self.corners(pad)
        return np.array([c[:, 0].min(), c[:, 1].min(), self.z0 - pad]), np.array([c[:, 0].max(), c[:, 1].max(), self.z1 + pad])

    def inside(self, uv, pad=0.0):
        uv = np.atleast_2d(uv)
        return (np.abs(uv[:, 0]) <= self.hw + pad) & (uv[:, 1] >= self.v0 - pad) & (uv[:, 1] <= self.v1 + pad)

    def measure(self, uv):
        """Depth and the four clearing nudges for sample points (local u, v) inside the box. Kit front = -v, kit right = -u
        (front faces Blender -Y: looking along -Y, +X is on the left)."""
        u, v = uv[:, 0], uv[:, 1]
        vc, hl = (self.v0 + self.v1) / 2, (self.v1 - self.v0) / 2
        depth = float(np.minimum(self.hw - np.abs(u), hl - np.abs(v - vc)).max())
        push = {"front": float((self.v1 - v).max()),     # car moves towards -v: its rear edge must pass the point
                "rear": float((v - self.v0).max()),
                "left": float((u + self.hw).max()),       # left = +u
                "right": float((self.hw - u).max())}
        return depth, push


def clip_poly(poly, axis, val, keep_greater):
    """Sutherland-Hodgman clip of a 3D polygon (list of np arrays) against one axis-aligned plane."""
    out = []
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        ina = (a[axis] >= val) if keep_greater else (a[axis] <= val)
        inb = (b[axis] >= val) if keep_greater else (b[axis] <= val)
        if ina:
            out.append(a)
        if ina != inb:
            t = (val - a[axis]) / (b[axis] - a[axis])
            out.append(a + (b - a) * t)
    return out


def sample_poly(poly):
    """Points on a convex 3D polygon, about SAMPLE apart (fan triangles, barycentric grid)."""
    pts = []
    p0 = poly[0]
    for i in range(1, len(poly) - 1):
        a, b = poly[i] - p0, poly[i + 1] - p0
        n = int(min(200, max(2, math.ceil(max(np.linalg.norm(a), np.linalg.norm(b), np.linalg.norm(b - a)) / SAMPLE))))
        ii, jj = np.meshgrid(np.arange(n + 1), np.arange(n + 1), indexing="ij")
        m = ii + jj <= n
        s, t = ii[m] / n, jj[m] / n
        pts.append(p0 + np.outer(s, a) + np.outer(t, b))
    return np.concatenate(pts) if pts else np.zeros((0, 3))


def mesh_hits(W, box):
    lo, hi = box.aabb(0.02)
    m = np.all(W.hi >= lo, axis=1) & np.all(W.lo <= hi, axis=1)
    idx = np.nonzero(m)[0]
    if len(idx) == 0:
        return []
    T = W.tris[idx]
    # to the car's local frame: (u, v, z)
    uv = (T[:, :, :2] - box.pos) @ box.R
    L = np.concatenate([uv, T[:, :, 2:3]], axis=2)
    bounds = [(0, -box.hw, True), (0, box.hw, False), (1, box.v0, True), (1, box.v1, False), (2, box.z0, True), (2, box.z1, False)]
    per = {}
    for k, tri in zip(W.owner[idx], L):
        poly = [tri[0], tri[1], tri[2]]
        for axis, val, g in bounds:
            poly = clip_poly(poly, axis, val, g)
            if len(poly) < 3:
                break
        if len(poly) < 3:
            continue
        per.setdefault(int(k), []).append(sample_poly(poly)[:, :2])
    out = []
    for k, chunks in per.items():
        pts = np.concatenate(chunks)
        depth, push = box.measure(pts)
        if depth > MESH_TOL:
            cls, name = W.names[k]
            out.append((cls, name, depth, push))
    return out


def poly_clip_2d(poly, box):
    """Clip a 2D polygon (local u, v) to the car rectangle; returns the polygon as 3D points (z = 0) for sampling."""
    p = [np.array([q[0], q[1], 0.0]) for q in poly]
    for axis, val, g in [(0, -box.hw, True), (0, box.hw, False), (1, box.v0, True), (1, box.v1, False)]:
        p = clip_poly(p, axis, val, g)
        if len(p) < 3:
            return None
    return p


def rect_hit(box, corners_world, z0, z1):
    """Overlap of a vertical prism (world corners, z0..z1) with the car body box -> (depth, push) or None."""
    if z1 <= box.z0 or z0 >= box.z1:
        return None
    poly = poly_clip_2d(box.to_local(corners_world), box)
    if poly is None:
        return None
    pts = sample_poly(poly)[:, :2]
    depth, push = box.measure(pts)
    return (depth, push) if depth > MESH_TOL else None


def prop_prism(prop, coll, base):
    """World corners (Blender x, y) and z range of a prop's Prop_Colliders box."""
    cx, cy, cz = coll["center"]
    sx, sy, sz = coll["size"]
    rz = math.radians(180.0 - float(prop.get("facing", 0.0)))
    c, s = math.cos(rz), math.sin(rz)
    R = np.array([[c, -s], [s, c]])
    loc = np.array([[cx - sx / 2, cz - sz / 2], [cx + sx / 2, cz - sz / 2], [cx + sx / 2, cz + sz / 2], [cx - sx / 2, cz + sz / 2]])
    x, _, z = prop["pos"]
    return loc @ R.T + np.array([x, z]), base + cy - sy / 2, base + cy + sy / 2


def kerb_probe(W, box, grid=False):
    """Ground under the car: per tyre contact patch the highest collider surface within 0.08 m (3 x 3 probes), and the highest
    ground anywhere under the body (5 x 9 grid, 0.12 m inside the outline). Returns (wheel heights, footprint max, footprint min)."""
    wheels = []
    for (wu, wv) in box.piece.wheels:
        best = None
        for du in (-0.08, 0.0, 0.08):
            for dv in (-0.08, 0.0, 0.08):
                x, y = box.to_world(np.array([wu + du, wv + dv]))
                g = W.ground(float(x), float(y), box.base + 0.35, box.base - 0.35)
                if g is not None and (best is None or g > best):
                    best = g
        wheels.append(best)
    us = np.linspace(-box.hw + 0.12, box.hw - 0.12, 5)
    vs = np.linspace(box.v0 + 0.12, box.v1 - 0.12, 9)
    hs = []
    for v in vs:
        line = []
        for u in us:
            x, y = box.to_world(np.array([u, v]))
            g = W.ground(float(x), float(y), box.base + 0.35, box.base - 0.35, names=line if grid else None)
            if g is not None:
                hs.append(g)
        if grid:
            print("    v %+5.2f  %s" % (v, "  ".join(line)))
    return wheels, (max(hs) if hs else None), (min(hs) if hs else None)


def road_segments(L):
    """Carriageway of every layout road as segments (a, b, half width) in the Blender / layout ground plane."""
    segs = []
    for r in L["roads"]:
        pl = np.array(r["polyline"], float)
        for a, b in zip(pl[:-1], pl[1:]):
            segs.append((a, b, r["width"] / 2))
    return segs


def road_penetration(segs, pts):
    """Deepest penetration (m) of points into any carriageway (half width - distance to the centre line), <= 0 when outside."""
    best = -9.0
    for a, b, hw in segs:
        ab = b - a
        t = np.clip(((pts - a) @ ab) / max(ab @ ab, 1e-9), 0.0, 1.0)
        d = np.linalg.norm(pts - (a + np.outer(t, ab)), axis=1)
        best = max(best, float((hw - d).max()))
    return best


def rect_samples(box, step=0.1, inset=0.0):
    us = np.linspace(-box.hw + inset, box.hw - inset, max(2, int(round((2 * box.hw - 2 * inset) / step)) + 1))
    vs = np.linspace(box.v0 + inset, box.v1 - inset, max(2, int(round((box.v1 - box.v0 - 2 * inset) / step)) + 1))
    uu, vv = np.meshgrid(us, vs)
    return box.to_world(np.stack([uu.ravel(), vv.ravel()], axis=1))


class Suggest:
    """Smallest nudge (along the car's own axis and sideways) that clears every mesh / prop / kerb / step / road hit of one car:
    obstacle surfaces sampled once into a 5 cm occupancy raster, the ground into a 5 cm height raster, then a grid search over
    candidate offsets ordered by cost."""
    G = 0.05

    def __init__(self, W, box, others, cars, segs, street, reach=1.2, side=1.0):
        self.W, self.box, self.segs, self.street = W, box, segs, street
        self.reach, self.side = reach, side
        R = (box.v1 - box.v0) / 2 + max(reach, side) + 0.4
        c = box.pos
        z0, z1 = box.base + BODY_Z[0] - 0.05, box.base + BODY_Z[1] + 0.05
        lo, hi = np.array([c[0] - R, c[1] - R, z0]), np.array([c[0] + R, c[1] + R, z1])
        m = np.all(W.hi >= lo, axis=1) & np.all(W.lo <= hi, axis=1)
        pts = []
        bounds = [(0, lo[0], True), (0, hi[0], False), (1, lo[1], True), (1, hi[1], False), (2, z0, True), (2, z1, False)]
        for tri in W.tris[m]:
            poly = [tri[0], tri[1], tri[2]]
            for axis, val, g in bounds:
                poly = clip_poly(poly, axis, val, g)
                if len(poly) < 3:
                    break
            if len(poly) >= 3:
                pts.append(sample_poly(poly)[:, :2])
        for q, corners, pz0, pz1 in others:
            if pz1 <= z0 or pz0 >= z1 or np.abs(corners.mean(axis=0) - c).max() > R + 3:
                continue
            pts.append(self._fill(corners))
        for q, qb in cars:
            if qb is box or np.abs(qb.pos - c).max() > R + 3:
                continue
            pts.append(self._fill(qb.corners()))
        g = self.G
        n = int(2 * R / g) + 1
        self.n, self.x0, self.y0 = n, c[0] - R, c[1] - R
        occ = np.zeros((n, n), bool)
        if pts:
            P = np.concatenate(pts)
            ij = np.floor((P - [self.x0, self.y0]) / g).astype(int)
            ok = np.all((ij >= 0) & (ij < n), axis=1)
            occ[ij[ok, 0], ij[ok, 1]] = True
        self.occ = occ
        H = np.full((n, n), np.nan)
        for i in range(n):
            x = self.x0 + (i + 0.5) * g
            for j in range(n):
                h = W.ground(float(x), float(self.y0 + (j + 0.5) * g), box.base + 0.55, box.base - 0.4)
                if h is not None:
                    H[i, j] = h
        self.H = H
        Hm = np.where(np.isfinite(H), H, -9.0)              # wheel patch: highest ground within +-2 cells (0.1 m)
        Hw = Hm.copy()
        for di in range(-2, 3):
            for dj in range(-2, 3):
                Hw = np.maximum(Hw, np.roll(np.roll(Hm, di, 0), dj, 1))
        self.Hw = Hw
        # body samples in the car frame: the whole rectangle (obstacles) and 0.12 m inside it (steps)
        uu, vv = np.meshgrid(np.arange(-box.hw + g / 2, box.hw, g), np.arange(box.v0 + g / 2, box.v1, g))
        self.body = np.stack([uu.ravel(), vv.ravel()], axis=1)
        inner = (np.abs(self.body[:, 0]) < box.hw - 0.12) & (self.body[:, 1] > box.v0 + 0.12) & (self.body[:, 1] < box.v1 - 0.12)
        self.inner = self.body[inner]
        self.edge = rect_samples(Box(box.piece, 0, 0, 0, 180.0), 0.25)      # local samples (facing 180 -> identity rotation)
        self.road_tol = max(ROAD_TOL, road_penetration(segs, rect_samples(box, 0.25)) + 0.05)

    @staticmethod
    def _fill(corners, step=0.03):
        a, b, d = corners[0], corners[1], corners[3]
        nu = max(2, int(np.linalg.norm(b - a) / step) + 1)
        nv = max(2, int(np.linalg.norm(d - a) / step) + 1)
        s, t = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv))
        return a + np.outer(s.ravel(), b - a) + np.outer(t.ravel(), d - a)

    def idx(self, xy):
        ij = np.floor((np.atleast_2d(xy) - [self.x0, self.y0]) / self.G).astype(int)
        return np.clip(ij[:, 0], 0, self.n - 1), np.clip(ij[:, 1], 0, self.n - 1)

    def test(self, da, ds):
        box = self.box
        pos = box.pos + box.R @ np.array([ds, -da])          # front = -v, left = +u
        tw = lambda uv: uv @ box.R.T + pos                    # noqa: E731
        i, j = self.idx(pos)
        base = self.H[i[0], j[0]]
        if not np.isfinite(base):
            return False, "no ground"
        i, j = self.idx(tw(self.body))
        if self.occ[i, j].any():
            return False, "mesh/prop"
        i, j = self.idx(tw(np.array(box.piece.wheels)))
        wz = np.append(self.Hw[i, j], base)
        if wz.max() - wz.min() > KERB_TOL:
            return False, "kerb"
        i, j = self.idx(tw(self.inner))
        if np.nanmax(np.where(np.isfinite(self.H[i, j]), self.H[i, j], -9.0)) > base + STEP_TOL:
            return False, "step"
        if not self.street and road_penetration(self.segs, tw(self.edge)) > self.road_tol:
            return False, "road"
        return True, "ok"

    def search(self):
        cands = [(abs(da) + 1.5 * abs(ds), da, ds)
                 for da in np.arange(-self.reach, self.reach + 1e-6, 0.05) for ds in np.arange(-self.side, self.side + 1e-6, 0.05)]
        for cost, da, ds in sorted(cands):
            ok, why = self.test(da, ds)
            if ok:
                return round(float(da), 2), round(float(ds), 2)
        return None


def fmt_push(push):
    return " ".join("%s %.2f" % (k[0].upper(), v) for k, v in sorted(push.items(), key=lambda kv: kv[1]))


# ---------------------------------------------------------------- main

def run(args):
    t0 = time.time()
    L = json.load(open(args.layout, encoding="utf-8"))
    colliders = json.load(open(os.path.join(KIT_DIR, "Prop_Colliders.json"), encoding="utf-8"))["colliders"]
    inst_path = os.path.join(KIT_DIR, "Prop_Instances.json")
    instances = json.load(open(inst_path, encoding="utf-8")).get("instances", {}) if os.path.exists(inst_path) else {}
    W = World()
    only = set(s for s in args.ids.split(",") if s)

    def coll_for(p):
        fbx = resolve_fbx(p, instances)
        name = os.path.splitext(os.path.basename(fbx))[0] if fbx else p["kit"]
        return colliders.get(name) or colliders.get(p["kit"])

    cars, others = [], []
    for p in L["props"]:
        x, y, z = p["pos"]
        base = W.snap(x, z, y)
        if p["kit"].startswith(CAR_KITS):
            fbx = resolve_fbx(p, instances)
            if fbx is None:
                log("WARN no FBX for", p["id"])
                continue
            cars.append((p, Box(car_piece(fbx), x, z, base, float(p.get("facing", 0.0)))))
        else:
            c = coll_for(p)
            if c is not None:
                corners, z0, z1 = prop_prism(p, c, base)
                others.append((p, corners, z0, z1))
    veg = [v for v in L["vegetation"] if v["kind"] not in VEG_SKIP]
    segs = road_segments(L)
    log("cars %d, other props with a collider %d, vegetation trunks/pots %d" % (len(cars), len(others), len(veg)))

    rows, results = [], {}
    for p, box in cars:
        if only and p["id"] not in only:
            continue
        hits = []
        for cls, name, depth, push in mesh_hits(W, box):
            hits.append(("mesh", "%s %s" % (cls, name), depth, push))
        c = box.pos
        for q, corners, z0, z1 in others:
            if np.abs(corners.mean(axis=0) - c).max() > 8.0:
                continue
            r = rect_hit(box, corners, z0, z1)
            if r:
                hits.append(("prop", "%s %s" % (q["id"], q["kit"]), r[0], r[1]))
        for q, qb in cars:
            if q is p or np.abs(qb.pos - c).max() > 8.0:
                continue
            r = rect_hit(box, qb.corners(), qb.z0, qb.z1)
            if r:
                hits.append(("prop", "%s (car)" % q["id"], r[0], r[1]))
        for v in veg:
            pv = np.array(v["pos"], float)
            if np.abs(pv - c).max() > 6.0:
                continue
            uv = box.to_local(pv)
            if box.inside(uv, VEG_PAD)[0]:
                du = box.hw + VEG_PAD - abs(uv[0])
                dv = min(uv[1] - (box.v0 - VEG_PAD), (box.v1 + VEG_PAD) - uv[1])
                hits.append(("veg", "%s %s h%.1f" % (v["id"], v["kind"], v.get("height", 0)), float(min(du, dv)), None))
        if args.grid:
            print("  %s ground grid (rows: front to rear; columns: car right to left; object, height):" % p["id"])
        wheels, gmax, gmin = kerb_probe(W, box, args.grid)
        wz = [w for w in wheels if w is not None] + [box.base]
        if max(wz) - min(wz) > KERB_TOL:
            hits.append(("kerb", "wheels on %s, base %.2f (FL FR RL RR)" % (" ".join("%.2f" % w if w is not None else "-" for w in wheels),
                                                                         box.base), max(wz) - min(wz), None))
        if gmax is not None and gmax > box.base + STEP_TOL:
            hits.append(("step", "ground up to %.2f under the body, base %.2f" % (gmax, box.base), gmax - box.base, None))
        # the carriageway is not a hit (the layout polylines are chamfered at bends, the built lanes are not); --suggest only
        # keeps a nudged car from reaching further than ROAD_TOL (or than it does now) into one
        street = bool(p.get("on_road") or p.get("site"))
        sug = None
        if args.suggest and hits:
            sug = Suggest(W, box, others, cars, segs, street, args.reach, args.side).search()
            print("  suggest %-16s %s" % (p["id"], ("front %+.2f left %+.2f (m, car frame)" % sug) if sug else "none within the search range"))
        fix = None
        pushes = [h[3] for h in hits if h[3] is not None]
        if pushes:
            need = {k: max(pp[k] for pp in pushes) for k in pushes[0]}
            fix = min(need.items(), key=lambda kv: kv[1])
        results[p["id"]] = {"fbx": box.piece.name, "facing": p.get("facing"), "pos": p["pos"], "base": round(box.base, 3),
                            "body": [round(2 * box.hw, 3), round(box.piece.length, 3)],
                            "hits": [{"kind": h[0], "what": h[1], "depth": round(h[2], 3),
                                      "push": {k: round(v, 3) for k, v in h[3].items()} if h[3] else None} for h in hits],
                            "fix": [fix[0], round(fix[1], 3)] if fix else None, "suggest": sug}
        if hits:
            for h in hits:
                rows.append((p["id"], box.piece.name, h[0], h[1], h[2], fmt_push(h[3]) if h[3] else ""))
        if args.verbose:
            log("%-16s %-18s base %.3f body %.2f x %.2f  hits %d%s" % (p["id"], box.piece.name, box.base, 2 * box.hw, box.piece.length,
                                                                    len(hits), ("  fix %s %.2f" % fix) if fix else ""))
    cars_hit = sorted({r[0] for r in rows})
    print()
    print("%-16s %-18s %-5s %-58s %6s  %s" % ("car", "piece", "kind", "obstacle", "depth", "nudge to clear (Front/Rear/Left/Right, m)"))
    print("-" * 140)
    for r in rows:
        print("%-16s %-18s %-5s %-58s %6.2f  %s" % (r[0], r[1], r[2], r[3][:58], r[4], r[5]))
    print("-" * 140)
    for cid in cars_hit:
        f = results[cid]["fix"]
        if f:
            print("  %-16s smallest single nudge for its mesh/prop hits: %s %.2f m" % (cid, f[0], f[1]))
    n_checked = len(results)
    print("[clearance] %d cars checked, %d hits on %d cars (%.0f s)" % (n_checked, len(rows), len(cars_hit), time.time() - t0))
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=1)
        log("wrote", args.json)
    print("[clearance]", "PASS" if not rows else "FAIL")
    return 1 if rows else 0


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--layout", default=wlib.LAYOUT_PATH)
    ap.add_argument("--ids", default="", help="comma list of car prop ids (default: all)")
    ap.add_argument("--json", default="", help="write per-car results to this JSON file")
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--grid", action="store_true", help="print the ground probe grid (object, height) per car")
    ap.add_argument("--suggest", action="store_true", help="for every car with a hit, search the smallest nudge that clears it")
    ap.add_argument("--reach", type=float, default=1.2, help="--suggest: max move along the car axis (m)")
    ap.add_argument("--side", type=float, default=1.0, help="--suggest: max sideways move (m)")
    ap.add_argument("--as-piece", default="", help="comma list id=Piece (e.g. pr_minivan_007=Prop_Car_Hatch): check a car as that piece")
    args = ap.parse_args(argv)
    for kv in (s for s in args.as_piece.split(",") if s):
        k, v = kv.split("=")
        PIECE_OVERRIDE[k.strip()] = v.strip()
    sys.exit(run(args))


if __name__ == "__main__":
    main()
