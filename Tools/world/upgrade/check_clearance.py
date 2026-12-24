"""check_clearance.py - clearance check of every layout prop for the Iwatsuki world (owner: layout; U1 round 2 cars, REVIEW_U1_1
Integration 1-3; U1 round 3 all other kit props and the street lamps, REVIEW_U1_2 Layout 1-2).

Every other kit prop (all but LockPlate / AddressPlate, which lie in the ground / sit on a wall on purpose), placed like the cars
(Prop_Instances.json fbx else <kit>.fbx, layout pos + facing, ground snap), gets two tests against the building meshes b_* (walls,
eaves, door canopies, porch steps, yard walls, *_detail), Streets_Walls and Streets_Poles; anything from 0.06 m above its base up
(standing on the ground / a yard pad is not a hit):
  mesh   its LOD0 mesh (triangle-triangle overlap, BVH). depth = the smallest move (0.02 / 0.05 / 0.1 / 0.2 / 0.35 / 0.5 m, in 8 plan
         directions or up) after which it is clear; <= 0.02 m is a touch (a leaning bicycle's tyre on a wall), deeper a hit,
         9.99 = not clear within 0.5 m. Thin / overhead props (curve mirrors, signal arms, signs) are tested with their full mesh,
         so a mirror head in a door canopy or an arm in an eave counts.
  box    its Prop_Colliders.json box (the Unity collider) clipped against the same triangles, depth as for cars.
Street lamps (Streets_Lamps, grouped per layout lamp) get the mesh test against the buildings only (their pole is their mount),
the small lamps (Light_Fittings) against buildings, walls and poles.
Prop against prop (FR-542): the LOD0 meshes of every two props whose boxes touch, and of every prop and small lamp, contact
shadows left out, same depth steps. PAIR_WANTED lists the kits that touch on purpose and how deep they may, PAIR_KNOWN the pairs further than 40 m from both walk routes that were left as they are; everything else deeper than 2 cm is a hit. Plants are not
tested against props (leaves brush things), only as trunks and pots against cars. The repair is a
line in PROP_NUDGE_PAIRS of build_layout.py. --pairs-only runs this test alone (half a minute).
--suggest also searches, per prop with a hit, the smallest nudge (front / left in the prop's frame, 5 cm grid, plus yaw steps)
that clears the mesh with >= 2 cm to spare and the box, on the same ground, out of other props / cars / plants, a yard bicycle
without crossing a wall and a yard prop not into the carriageway; it prints PROP_NUDGE lines for build_layout.py.
  /home/user/bpyvenv/bin/python Tools/world/upgrade/check_clearance.py --props-only --suggest [--prop-reach 2.5 --prop-side 2.0]
  /home/user/bpyvenv/bin/python Tools/world/upgrade/check_clearance.py --cars-only        # the round-2 car check alone

Cars:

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
U2 (fill pass): a kit with no exported collider yet (the new U2 kits while the streets owner builds them) gets its box from
Tools/world/layout/kit_sizes.KIT_SIZE (PLAN.md sizes), so its box test runs before the FBX exists; the mesh test needs the FBX.
Wheel stops are skipped like lock plates; tall weeds and wall vines like weeds.
Runs in one to two minutes for every car, prop and lamp (imports the Bldg_*, Streets_* and Nature_Ground chunks; no render); exit 1 on
any car, prop or lamp hit.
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
sys.path.insert(0, os.path.join(REPO, "Tools", "world", "layout"))
import kit_sizes as KS  # noqa: E402  (U2: footprint table shared with check_walkable.py; boxes for kits without an exported collider)
import bpy  # noqa: E402
import mathutils  # noqa: E402

KIT_DIR = wlib.KIT_DIR
WORLD_DIR = wlib.WORLD_DIR
CAR_KITS = ("Prop_KeiCar", "Prop_Minivan", "Prop_Car_")   # U2: "Prop_Car_" so Prop_Carport is not a car
BODY_Z = (0.3, 1.2)                 # body band above the car base (REVIEW_U1_1 Integration 1)
WIDTH_BAND = (0.3, 0.9)             # vertices used for the body width: below the door mirrors
VEG_PAD = 0.3                       # vegetation trunk / pot within the car rectangle + 0.3 m (REVIEW_U1_1 Integration 2)
VEG_SKIP = ("weeds", "grass_patch", "tall_weeds", "vine_wall")   # walk-through plants (kit_sizes.VEG_BLOCK None)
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
    before = {o.as_pointer() for o in bpy.data.objects}              # a set of the objects themselves took 0.35 s a file
    bpy.ops.import_scene.fbx(filepath=path)
    return [o for o in bpy.data.objects if o.as_pointer() not in before]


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


# ---------------------------------------------------------------- other kit props and lamps (U1 round 3, REVIEW_U1_2 Layout 1-2)

PROP_SKIP = ("Prop_LockPlate", "Prop_AddressPlate", "Prop_WheelStop")   # flat in the ground / a plate fixed to a wall on purpose
PEN_TOL = 0.02          # m: a prop mesh may touch an obstacle (a leaning bicycle's tyre) by up to this, never pass through it
PROP_FLOOR = 0.06       # m above the prop base where the tests start: standing on the ground / a yard pad is not a hit
GAP_MIN = 0.02          # --suggest: a nudged prop stays at least this far off the face it was in (2-5 cm with the 5 cm grid)
BASE_TOL = 0.06         # --suggest: the nudged prop stays on the same ground (yard, pavement) within this height
VEG_PROP_PAD = 0.15     # --suggest: no pot / trunk within the prop's collider rectangle + this
# yaw candidates (deg, extra cost in m) for --suggest; the bicycle may also turn 90 deg to lean along a side wall
YAWS = [(0, 0.0), (8, 0.12), (-8, 0.12), (15, 0.25), (-15, 0.25), (25, 0.4), (-25, 0.4), (90, 0.6), (-90, 0.6), (180, 0.6)]
# props whose orientation does not matter to the street (they may turn 90 / 180 deg to stand along the wall they are at)
TURNABLE = ("Prop_Bicycle", "Prop_GasCylinder", "Prop_WaterHeater", "Prop_ACUnit", "Prop_GarbageNet", "Prop_Planter", "Prop_Cone",
            "Prop_OrangePost", "Prop_StoneBollard")
# props that stand square to the wall / street they belong to (no yaw step)
SQUARE = ("Prop_BicycleShelter", "Prop_VendingMachine", "Prop_NoticeBoard", "Prop_InfoBoard", "Prop_PayMachine", "Prop_PostBox")
IN_CEILING, CEILING_TOL = ("Light_Fittings_Canopy", "Light_Fittings_Eave", "Light_Fittings_StoreCanopy", "Light_Fittings_Pilotis"), 0.2      # small lamps let into a ceiling / hanging from an eave: their mount is in it
ON_WALL = ("Prop_WaterHeater", "Prop_GasCylinder", "Prop_ACUnit")      # square to the wall, or turned 90 / 180 deg to another
PATH_Z = 0.7            # --suggest: height of the old -> new straight line that must not cross a wall
VOX = 0.025             # --suggest: voxel size of the surface prefilter (exact triangle test after it)
_LOD_RE = __import__("re").compile(r"_LOD(\d+)")


def prop_rot(facing):
    rz = math.radians(180.0 - facing)
    c, s = math.cos(rz), math.sin(rz)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def bdir(b):
    r = math.radians(b)
    return np.array([math.sin(r), math.cos(r)])


class KitMesh:
    """LOD0 triangles of one kit FBX in its kit frame (Unity shows one LOD at a time; REVIEW_U1_2 Lead 1)."""

    def __init__(self, path):
        objs = import_fbx(path)
        tris, solid = [], []
        for o in objs:
            if o.type != "MESH":
                continue
            m = _LOD_RE.search(o.name)
            if m and m.group(1) != "0":
                continue
            t = mesh_tris(o)
            tris.append(t)
            flat = [k for k, mt in enumerate(o.data.materials) if mt and "Contact_Shadow" in mt.name]
            mi = np.empty(len(t), dtype=np.int32)
            o.data.loop_triangles.foreach_get("material_index", mi)
            solid.append(t[~np.isin(mi, flat)])
        for o in objs:
            bpy.data.objects.remove(o)
        self.tris = np.concatenate(tris) if tris else np.zeros((0, 3, 3))
        self.solid = np.concatenate(solid) if solid else np.zeros((0, 3, 3))      # without the painted contact shadow (run_pairs)


_kitmesh = {}


def kit_mesh(path):
    if path not in _kitmesh:
        _kitmesh[path] = KitMesh(path)
    return _kitmesh[path]


def bvh_of(T):
    from mathutils.bvhtree import BVHTree
    n = len(T)
    return BVHTree.FromPolygons(T.reshape(-1, 3).tolist(), np.arange(n * 3).reshape(-1, 3).tolist(), all_triangles=True)


def tri_normals(T):
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    ln = np.linalg.norm(n, axis=1)
    return n / np.maximum(ln, 1e-12)[:, None]


class Obstacles:
    """The world obstacle triangles (b_*, Streets_Walls, Streets_Poles) near one place, minus the ground under a prop."""

    def __init__(self, W, lo, hi, base, classes=None):
        m = np.all(W.hi >= lo, axis=1) & np.all(W.lo <= hi, axis=1)
        idx = np.nonzero(m)[0]
        if classes is not None and len(idx):
            idx = idx[np.isin(W.owner[idx], [k for k, (c, n) in enumerate(W.names) if c in classes])]
        T = W.tris[idx]
        if len(T):
            nz = tri_normals(T)[:, 2]
            keep = ~((np.abs(nz) > 0.7) & (T[:, :, 2].max(axis=1) < base + PROP_FLOOR))
            idx, T = idx[keep], T[keep]
        self.idx, self.T = idx, T
        self.tree = bvh_of(T) if len(T) else None


SEP_DIRS = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0.7071, 0.7071, 0), (0.7071, -0.7071, 0), (-0.7071, 0.7071, 0),
            (-0.7071, -0.7071, 0), (0, 0, 1)]
SEP_STEPS = (PEN_TOL, 0.05, 0.1, 0.2, 0.35, 0.5)


def mesh_clash(W, PT, base, obst=None, classes=None):
    """Prop mesh (world triangles PT) against the obstacles (triangle-triangle overlap). Returns None when clear, else
    (depth, {obstacle name: face pairs}): depth = the smallest move (SEP_STEPS, in 8 plan directions or up) after which the
    prop mesh is clear of every obstacle, 9.99 when none up to 0.5 m does. depth <= PEN_TOL is a touch (a leaning bicycle's
    tyre on a wall), deeper is a pass-through, also for thin obstacles (a gate leaf, a fence) where a depth along the
    face normal would stay small."""
    lo, hi = PT.reshape(-1, 3).min(axis=0) - 0.6, PT.reshape(-1, 3).max(axis=0) + 0.6
    O = obst or Obstacles(W, lo, hi, base, classes)
    if O.tree is None:
        return None
    pairs = bvh_of(PT).overlap(O.tree)
    if not pairs:
        return None
    names = {}
    for a, b in pairs:
        k = W.names[W.owner[O.idx[b]]][1]
        names[k] = names.get(k, 0) + 1
    for st in SEP_STEPS:
        for d in SEP_DIRS:
            if not bvh_of(PT + np.array(d) * st).overlap(O.tree):
                return st, names
    return 9.99, names


class ColBox(Box):
    """A prop's Prop_Colliders.json box as a Box (local u = kit x about the collider centre, v = kit y), from PROP_FLOOR up."""

    def __init__(self, coll, x, y, base, facing):
        cx, cy, cz = coll["center"]
        sx, sy, sz = coll["size"]
        rz = math.radians(180.0 - facing)
        c, s = math.cos(rz), math.sin(rz)
        self.R = np.array([[c, -s], [s, c]])
        self.pos = np.array([x, y]) + self.R @ np.array([cx, 0.0])
        self.base = base
        self.hw = sx / 2
        self.v0, self.v1 = cz - sz / 2, cz + sz / 2
        self.z0, self.z1 = base + max(PROP_FLOOR, cy - sy / 2), base + cy + sy / 2


class PropItem:
    def __init__(self, p, fbx, coll, km, base):
        self.p, self.fbx, self.coll, self.km, self.base = p, fbx, coll, km, base
        self.id, self.kit = p["id"], p["kit"]
        self.facing = float(p.get("facing", 0.0))
        self.xy = np.array([p["pos"][0], p["pos"][2]], float)
        self.street = not (self.kit in ("Prop_Bicycle", "Prop_GasCylinder", "Prop_WaterHeater", "Prop_ACUnit")
                           and not p.get("in_rack"))

    def world_tris(self, xy=None, facing=None, base=None):
        xy = self.xy if xy is None else xy
        R = prop_rot(self.facing if facing is None else facing)
        return self.km.tris @ R.T + np.array([xy[0], xy[1], self.base if base is None else base])

    def colbox(self, xy=None, facing=None, base=None):
        xy = self.xy if xy is None else xy
        return ColBox(self.coll, xy[0], xy[1], self.base if base is None else base, self.facing if facing is None else facing)


def prop_checks(W, it):
    """All hits of one prop: [(kind, what, depth, extra)]."""
    hits = []
    if it.km is not None and len(it.km.tris):
        r = mesh_clash(W, it.world_tris(), it.base)
        if r and r[0] > PEN_TOL:
            top = sorted(r[1].items(), key=lambda kv: -kv[1])
            hits.append(("mesh", "%s (%d pairs)" % (top[0][0], top[0][1]) + (" +%d obj" % (len(top) - 1) if len(top) > 1 else ""),
                         r[0], None))
    if it.coll is not None:
        for cls, name, depth, push in mesh_hits(W, it.colbox()):
            hits.append(("box", "%s %s" % (cls, name), depth, push))
    return hits


def lamp_items(W, L):
    """Streets_Lamps triangles grouped per layout lamp (nearest pole -> head segment in plan, within 1.5 m)."""
    objs = [o for o in bpy.data.objects if o.type == "MESH" and o.name.lower().startswith("streets_lamps")]
    if not objs:
        return []
    T = np.concatenate([mesh_tris(o) for o in objs])
    C = T.mean(axis=1)[:, :2]
    poles = {p["id"]: np.array(p["pos"], float) for p in L.get("poles", [])}
    segs = []
    for lp in L.get("lamps", []):
        h = np.array([lp["pos"][0], lp["pos"][2]], float)
        a = poles.get(lp.get("pole"), h)
        segs.append((lp, a, h))
    D = np.full((len(C), len(segs)), 9e9)
    for j, (lp, a, h) in enumerate(segs):
        ab = h - a
        t = np.clip(((C - a) @ ab) / max(ab @ ab, 1e-9), 0.0, 1.0)
        D[:, j] = np.linalg.norm(C - (a + np.outer(t, ab)), axis=1)
    j = D.argmin(axis=1)
    out = []
    for k, (lp, a, h) in enumerate(segs):
        m = (j == k) & (D[np.arange(len(C)), j] < 1.5)
        if m.any():
            out.append((lp, T[m]))
    return out


def clip_tris(T, lo, hi, big=0.5):
    """Triangles longer than `big` clipped to the AABB lo..hi (fan-triangulated), the small ones as they are."""
    e = np.linalg.norm(T - np.roll(T, 1, axis=1), axis=2).max(axis=1)
    out = [T[e <= big]]
    for tri in T[e > big]:
        poly = [tri[0], tri[1], tri[2]]
        for axis in range(3):
            poly = clip_poly(poly, axis, lo[axis], True)
            if len(poly) < 3:
                break
            poly = clip_poly(poly, axis, hi[axis], False)
            if len(poly) < 3:
                break
        if len(poly) >= 3:
            out.append(np.array([[poly[0], poly[i], poly[i + 1]] for i in range(1, len(poly) - 1)]))
    return np.concatenate(out) if out else np.zeros((0, 3, 3))


def surface_points(T, step):
    """Vertices and a grid of points about `step` apart on every triangle (numpy, vectorised per triangle size class)."""
    pts = [T.reshape(-1, 3)]
    e = np.maximum(np.linalg.norm(T[:, 1] - T[:, 0], axis=1), np.linalg.norm(T[:, 2] - T[:, 0], axis=1))
    e = np.maximum(e, np.linalg.norm(T[:, 2] - T[:, 1], axis=1))
    n = np.clip(np.ceil(e / step), 1, 400).astype(int)
    for k in np.unique(n):
        if k < 2:
            continue
        sel = T[n == k]
        ii, jj = np.meshgrid(np.arange(k + 1), np.arange(k + 1), indexing="ij")
        m = ii + jj <= k
        a, b = (ii[m] / k)[None, :, None], (jj[m] / k)[None, :, None]
        p0 = sel[:, None, 0]
        pts.append((p0 + a * (sel[:, None, 1] - p0) + b * (sel[:, None, 2] - p0)).reshape(-1, 3))
    return np.concatenate(pts)


class PropSuggest:
    """Smallest nudge (towards the prop's front / left, plus a few yaw steps) that clears its mesh (with GAP_MIN to spare)
    and collider box of every obstacle, keeps it on the same ground (BASE_TOL), out of other props' / cars' boxes, plants
    and (for yard props) the carriageway. Cost |front| + 1.0-1.5 |left| + the yaw cost."""
    G = 0.05

    def __init__(self, W, it, others, cars, veg, segs, reach=1.0, side=0.8):
        self.W, self.it, self.segs = W, it, segs
        self.reach, self.side = reach, side
        r = float(np.abs(it.km.tris[:, :, :2]).max()) + max(reach, side) + 0.1
        z0, z1 = it.base - 0.2, it.base + float(it.km.tris[:, :, 2].max()) + 0.3
        self.O = Obstacles(W, np.array([it.xy[0] - r, it.xy[1] - r, z0]), np.array([it.xy[0] + r, it.xy[1] + r, z1]), it.base)
        cb = it.colbox()
        self.blocks = []       # other props' / cars' boxes near by that do not overlap this prop now
        for q, corners, pz0, pz1 in others:
            if q["id"] == it.id or np.abs(corners.mean(axis=0) - it.xy).max() > r + 3:
                continue
            if rect_hit(cb, corners, pz0, pz1) is None:
                self.blocks.append((corners, pz0, pz1))
        for q, qb in cars:
            if np.abs(qb.pos - it.xy).max() > r + 3:
                continue
            if rect_hit(cb, qb.corners(), qb.z0, qb.z1) is None:
                self.blocks.append((qb.corners(), qb.z0, qb.z1))
        self.veg = [np.array(v["pos"], float) for v in veg if np.abs(np.array(v["pos"]) - it.xy).max() < r + 1]
        self.segs = [sg for sg in segs if road_penetration([(sg[0], sg[1], sg[2] + r + 3.0)], it.xy[None, :]) > 0]
        self.road0 = road_penetration(self.segs, cb.corners()) if not it.street else 0.0
        # surface voxels of the obstacles (prefilter; the exact triangle overlap test runs only on candidates that pass it)
        self.v0 = np.array([it.xy[0] - r, it.xy[1] - r, z0])
        self.vn = np.ceil((np.array([it.xy[0] + r, it.xy[1] + r, z1]) - self.v0) / VOX).astype(int) + 1
        self.vox = np.zeros(self.vn, bool)
        if len(self.O.T):
            P = surface_points(clip_tris(self.O.T, self.v0, self.v0 + self.vn * VOX), VOX * 0.8)
            ijk = np.floor((P - self.v0) / VOX).astype(int)
            ok = np.all((ijk >= 0) & (ijk < self.vn), axis=1)
            self.vox[tuple(ijk[ok].T)] = True
        lp = surface_points(it.km.tris, VOX * 0.8)                      # prop surface samples, kit frame, one per 1 cm cell
        self.local_pts = np.unique(np.round(lp / 0.01), axis=0) * 0.01
        self.why = {}
        self.bases = {}
        self.paths = {}
        # the ground the prop belongs on: the lowest snapped ground over its footprint + 0.3 m (a bicycle standing on a
        # porch step belongs on the yard beside it)
        cbig = it.colbox()
        g = [self.W.snap(float(q[0]), float(q[1]), it.p["pos"][1]) for q in rect_samples(cbig, 0.3)]
        g += [self.W.snap(float(q[0]), float(q[1]), it.p["pos"][1]) for q in cbig.corners(0.3)]
        self.ref = min(g + [it.base])

    def vox_clear(self, xy, facing, base):
        P = self.local_pts @ prop_rot(facing).T + np.array([xy[0], xy[1], base])
        ijk = np.floor((P - self.v0) / VOX).astype(int)
        ok = np.all((ijk >= 0) & (ijk < self.vn), axis=1)
        return not self.vox[tuple(ijk[ok].T)].any()

    def pose(self, da, ds, dyaw):
        it = self.it
        xy = it.xy + bdir(it.facing) * da + bdir(it.facing - 90.0) * ds
        return xy, it.facing + dyaw

    def clear_mesh(self, xy, facing, base):
        PT = self.it.world_tris(xy, facing, base)
        return not bvh_of(PT).overlap(self.O.tree) if self.O.tree is not None else True

    def test(self, da, ds, dyaw):
        it = self.it
        xy, facing = self.pose(da, ds, dyaw)
        key = (da, ds)
        if key not in self.bases:
            self.bases[key] = self.W.snap(float(xy[0]), float(xy[1]), it.p["pos"][1])
        base = self.bases[key]
        if abs(base - self.ref) > (BASE_TOL if not it.street else SNAP_UP):
            return False, "ground"
        if it.kit != "Prop_Bicycle":
            pass
        elif key not in self.paths:        # no wall between the old and the new place (a yard prop stays in its yard)
            d = np.array([xy[0] - it.xy[0], xy[1] - it.xy[1], 0.0])
            n = float(np.linalg.norm(d))
            hit = None
            if n > 1e-6 and self.O.tree is not None:
                hit = self.O.tree.ray_cast(mathutils.Vector((it.xy[0], it.xy[1], self.ref + PATH_Z)), mathutils.Vector(d / n), n)[0]
            self.paths[key] = hit is None
        if it.kit == "Prop_Bicycle" and not self.paths[key]:
            return False, "path"
        cb = it.colbox(xy, facing, base)
        for corners, pz0, pz1 in self.blocks:
            if rect_hit(cb, corners, pz0, pz1) is not None:
                return False, "prop"
        for pv in self.veg:
            if cb.inside(cb.to_local(pv), VEG_PROP_PAD)[0]:
                return False, "veg"
        if not it.street and road_penetration(self.segs, cb.corners()) > max(0.0, self.road0) + 0.02:
            return False, "road"
        if not self.vox_clear(xy, facing, base) or not self.clear_mesh(xy, facing, base):
            return False, "mesh"
        n = math.hypot(da, ds)
        if n > 1e-6:                     # GAP_MIN to spare towards where it came from
            k = max(0.0, 1.0 - GAP_MIN / n)
            xy2, f2 = self.pose(da * k, ds * k, dyaw)
            if not self.clear_mesh(xy2, f2, base):
                return False, "gap"
        if [h for h in mesh_hits(self.W, cb)]:
            return False, "box"
        return True, "ok"

    def search(self):
        sw = 2.0 if self.it.kit == "Prop_Bicycle" else 1.0      # a bicycle rather slides along the wall it leans on
        cands = []
        for dyaw, yc in YAWS:
            if abs(dyaw) >= 90 and self.it.kit not in TURNABLE:
                continue
            if dyaw and self.it.kit.startswith(SQUARE):
                continue
            if abs(dyaw) not in (0, 90, 180) and self.it.kit.startswith(ON_WALL):
                continue
            for da in np.arange(-self.reach, self.reach + 1e-6, self.G):
                for ds in np.arange(-self.side, self.side + 1e-6, self.G):
                    cands.append((abs(da) + sw * abs(ds) + yc, round(float(da), 2), round(float(ds), 2), dyaw))
        cands.sort()
        for cost, da, ds, dyaw in cands:
            ok, why = self.test(da, ds, dyaw)
            self.why[why] = self.why.get(why, 0) + 1
            if ok:
                return da, ds, dyaw
        return None


# kits that stand in or on each other on purpose, and how deep (SEP_STEPS)
PAIR_WANTED = {
    ("Prop_Bicycle", "Prop_BicycleRack"): 0.35,          # the front wheel stands between the hoops, over the rail
    ("Prop_RopeFence", "Prop_RopeFence"): 0.05,          # two panels share a post
    ("Prop_GatePost", "Prop_SlidingGate"): 0.1,          # the leaf runs into the slot of its post
    ("Prop_InfoBoard", "lamp fitting"): 0.2,             # the lamp over the town map is screwed to the board's little roof (FR-579)
}
# more than 40 m from both walk routes, found by the first run (R5S-2) and left; a new pair is a hit wherever it stands
PAIR_KNOWN = {
    ("pr_mailbox_036", "pr_mailbox_037"),                # 120 m: two letter boxes 0.14 m apart
    ("pr_crates_006", "pr_nobori_010"),                  # 95 m: banner in the crates
    ("pr_bicycle_033", "pr_hosereel_020"),               # 92 m: tyre at the hose reel
    ("pr_vendingmachine_001", "pr_vendingmachine_002"),  # 57 m: side walls 0.08 m in each other
    ("pr_nobori_004", "pr_orangepost_002"),              # 45 m: banner foot at a post
}


def pair_depth(A, B):
    """Smallest move (SEP_STEPS, SEP_DIRS) that clears mesh A of mesh B, 0.0 when they do not cross, 9.99 when none does."""
    tb = bvh_of(B)
    if not bvh_of(A).overlap(tb):
        return 0.0
    for st in SEP_STEPS:
        for d in SEP_DIRS:
            if not bvh_of(A + np.array(d) * st).overlap(tb):
                return st
    return 9.99


def run_pairs(W, L, instances, only):
    """Props against props and against the small lamps (Light_Fittings): the same rows as run_props."""
    t0 = time.time()
    P = []                                               # (id, kit, triangles)
    for p in L["props"]:
        fbx = None if p["kit"] in PROP_SKIP else resolve_fbx(p, instances)
        if fbx and len(kit_mesh(fbx).solid):
            x, y, z = p["pos"]
            P.append((p["id"], p["kit"], kit_mesh(fbx).solid @ prop_rot(float(p.get("facing", 0.0))).T + np.array([x, z, W.snap(x, z, y)])))
    np_ = len(P)
    P += [(o.name, "lamp fitting", mesh_tris(o)) for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("Light_Fittings")]
    lo = np.array([t.min(axis=(0, 1)) for _, _, t in P])
    hi = np.array([t.max(axis=(0, 1)) for _, _, t in P])
    rows, wanted, known, ntest = [], 0, 0, 0
    for i in range(np_):
        for j in np.nonzero(np.all(lo[i + 1:] <= hi[i], axis=1) & np.all(hi[i + 1:] >= lo[i], axis=1))[0] + i + 1:
            a, b = sorted((P[i], P[j]), key=lambda q: (q[1], q[0]))
            if only and a[0] not in only and b[0] not in only:
                continue
            ntest += 1
            d = pair_depth(a[2], b[2])
            if d <= PEN_TOL:
                continue
            if d <= PAIR_WANTED.get((a[1], b[1]), 0.0):
                wanted += 1
            elif tuple(sorted((a[0], b[0]))) in PAIR_KNOWN:
                known += 1
            else:
                rows.append((a[0], a[1], "pair", "%s (%s)" % (b[0], b[1]), d, ""))
    print()
    for r in rows:
        print("%-24s %-26s %-5s %-62s %6.2f" % (r[0], r[1][:26], r[2], r[3][:62], r[4]))
    print("[clearance] props against props: %d props, %d lamp fittings, %d pairs near each other, %d wanted, %d known, %d hits (%.0f s)"
          % (np_, len(P) - np_, ntest, wanted, known, len(rows), time.time() - t0))
    return rows


def run_props(args, W, L, instances, colliders, cars, others, segs, only):
    """Every non-car kit prop: LOD0 mesh and collider box against buildings (incl. eaves, canopies, *_detail), yard and street
    walls, poles; and every street lamp's mesh against the buildings. Returns the hit rows."""
    t0 = time.time()
    veg = [v for v in L["vegetation"] if v["kind"] not in VEG_SKIP]
    items = []
    for p in L["props"]:
        if p["kit"].startswith(CAR_KITS) or p["kit"] in PROP_SKIP:
            continue
        if only and p["id"] not in only:
            continue
        fbx = resolve_fbx(p, instances)
        name = os.path.splitext(os.path.basename(fbx))[0] if fbx else p["kit"]
        coll = colliders.get(name) or colliders.get(p["kit"]) or KS.table_collider(p["kit"])
        km = kit_mesh(fbx) if fbx else None
        x, y, z = p["pos"]
        items.append(PropItem(p, fbx, coll, km, W.snap(x, z, y)))
    rows, sugg = [], {}
    for it in items:
        hits = prop_checks(W, it)
        for h in hits:
            rows.append((it.id, it.kit, h[0], h[1], h[2], fmt_push(h[3]) if h[3] else ""))
        if args.suggest and hits and it.km is not None:
            ps = PropSuggest(W, it, others, cars, veg, segs, args.prop_reach, args.prop_side)
            s = ps.search()
            sugg[it.id] = s
            if s is None:
                print("    candidates rejected by:", ", ".join("%s %d" % kv for kv in sorted(ps.why.items())))
            print("  suggest %-24s %s" % (it.id, ("front %+.2f left %+.2f yaw %+d" % s) if s else "none within the search range"))
    nl = 0
    if not only:
        for lp, T in lamp_items(W, L):
            nl += 1
            r = mesh_clash(W, T, -99.0, classes=("bldg",))          # its own pole / arm mount is not a hit
            if r and r[0] > PEN_TOL:
                top = sorted(r[1].items(), key=lambda kv: -kv[1])
                rows.append((lp["id"], "lamp " + lp.get("kind", ""), "mesh", "%s (%d pairs)" % top[0], r[0], ""))
        for o in [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("Light_Fittings")]:
            nl += 1
            r = mesh_clash(W, mesh_tris(o), -99.0)
            if r and r[0] > (CEILING_TOL if o.name.startswith(IN_CEILING) else PEN_TOL):
                top = sorted(r[1].items(), key=lambda kv: -kv[1])
                rows.append((o.name, "lamp fitting", "mesh", "%s (%d pairs)" % top[0], r[0], ""))
    print()
    print("%-24s %-26s %-5s %-62s %6s  %s" % ("prop", "kit", "kind", "obstacle", "depth", "box: nudge to clear (F/R/L/Rt, m)"))
    print("-" * 150)
    for r in rows:
        print("%-24s %-26s %-5s %-62s %6.2f  %s" % (r[0], r[1][:26], r[2], r[3][:62], r[4], r[5]))
    print("-" * 150)
    if sugg:
        print("  PROP_NUDGE lines for build_layout.py (front, left, yaw; m, deg):")
        for k, s in sorted(sugg.items()):
            if s:
                print('    "%s": (%.2f, %.2f, %d),' % (k, s[0], s[1], s[2]))
    print("[clearance] %d props + %d lamps checked, %d hits on %d props (%.0f s)"
          % (len(items), nl, len(rows), len({r[0] for r in rows}), time.time() - t0))
    return rows


# ---------------------------------------------------------------- main

def run(args):
    t0 = time.time()
    L = json.load(open(args.layout, encoding="utf-8"))
    colliders = json.load(open(os.path.join(KIT_DIR, "Prop_Colliders.json"), encoding="utf-8"))["colliders"]
    inst_path = os.path.join(KIT_DIR, "Prop_Instances.json")
    instances = json.load(open(inst_path, encoding="utf-8")).get("instances", {}) if os.path.exists(inst_path) else {}
    W = World()
    only = set(s for s in args.ids.split(",") if s)
    if args.pairs_only:
        rows = run_pairs(W, L, instances, only)
        print("[clearance]", "FAIL" if rows else "PASS")
        return 1 if rows else 0

    def coll_for(p):
        fbx = resolve_fbx(p, instances)
        name = os.path.splitext(os.path.basename(fbx))[0] if fbx else p["kit"]
        return colliders.get(name) or colliders.get(p["kit"]) or KS.table_collider(p["kit"])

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
        if (only and p["id"] not in only) or args.props_only:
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
    prows = [] if args.cars_only else run_props(args, W, L, instances, colliders, cars, others, segs, only) + run_pairs(W, L, instances, only)
    if args.json:
        results["_props"] = [{"id": r[0], "kit": r[1], "kind": r[2], "what": r[3], "depth": round(r[4], 3)} for r in prows]
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=1)
        log("wrote", args.json)
    print("[clearance] total: %d car hits, %d prop / lamp hits (%.0f s)" % (len(rows), len(prows), time.time() - t0))
    print("[clearance]", "PASS" if not rows and not prows else "FAIL")
    return 1 if rows or prows else 0


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--layout", default=wlib.LAYOUT_PATH)
    ap.add_argument("--ids", default="", help="comma list of prop ids, cars or others (default: all)")
    ap.add_argument("--json", default="", help="write per-car results to this JSON file")
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--grid", action="store_true", help="print the ground probe grid (object, height) per car")
    ap.add_argument("--suggest", action="store_true", help="for every car with a hit, search the smallest nudge that clears it")
    ap.add_argument("--reach", type=float, default=1.2, help="--suggest: max move along the car axis (m)")
    ap.add_argument("--side", type=float, default=1.0, help="--suggest: max sideways move (m)")
    ap.add_argument("--prop-reach", type=float, default=1.0, help="--suggest: max prop move towards its front / rear (m)")
    ap.add_argument("--prop-side", type=float, default=1.0, help="--suggest: max prop move towards its left / right (m)")
    ap.add_argument("--cars-only", action="store_true", help="only the parked cars (round-2 check)")
    ap.add_argument("--props-only", action="store_true", help="only the other kit props and the lamps")
    ap.add_argument("--pairs-only", action="store_true", help="only props against props and small lamps")
    ap.add_argument("--as-piece", default="", help="comma list id=Piece (e.g. pr_minivan_007=Prop_Car_Hatch): check a car as that piece")
    args = ap.parse_args(argv)
    for kv in (s for s in args.as_piece.split(",") if s):
        k, v = kv.split("=")
        PIECE_OVERRIDE[k.strip()] = v.strip()
    sys.exit(run(args))


if __name__ == "__main__":
    main()
