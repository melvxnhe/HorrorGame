"""nature_ground.py - soft ground and loose weeds as world chunks at true position (W§3.2, W§3.5, W§6).

  Nature_Ground  grass / dirt surfaces of layout.lots with use garden, empty_lot and vegetable_plot, 2 cm above street level;
                 vegetable plots get soil with ridged furrows and rows of leafy crops (the reserved player-house lot
                 lot_hiraya_reserved stays flat weedy ground, W§9). Asphalt and paving are the streets owner's.
  Nature_Weeds   grass and weed cards that are not layout items: the railway edge and both sides of the board fence, the
                 empty-lot margins and floors, and tufts in the gutters / wall feet along the core roads (W§6 [V]).
                 The layout's own weeds / grass_patch items stay kit instances (Tree_Weeds, Tree_GrassPatch).
                 U1 round 2: placed against the real world chunks (Site: ground snap, no weeds inside walls / poles /
                 buildings or in parked-car and solid-prop footprints, read from the layout props at build time).

Run alone:  /home/user/bpyvenv/bin/python Tools/world/blender/nature_ground.py   (normally via nature_build.py)
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wlib  # noqa: E402
import nature_lib as NL  # noqa: E402
import ground_uv2  # noqa: E402
from mathutils import Vector  # noqa: E402

Z_GROUND = 0.02
SOFT = {"garden": "IW_Nature_Grass", "empty_lot": "IW_Nature_DirtGrass", "vegetable_plot": "IW_Nature_Soil",
        "yard": "IW_Nature_Yard"}     # U2: back-yard ground (packed earth + fine gravel)
# U2 ground decals (object Nature_Ground_decal: no collider; heights >= 4 mm apart and >= 6 mm over the soft ground, no z-fight)
Z_DECAL_LOW = Z_GROUND + 0.006      # gravel bands, concrete pads (never overlap each other: different lots / sides)
Z_DECAL_STONE = Z_GROUND + 0.012    # stepping-stone tops (6 mm over the low decals where they cross a gravel band)
VEG_RIDGES = {}                     # lot id -> ridge lines, written into nature_baked_ids.json (vegetable_ridges) by nature_build
RESERVED = {"lot_hiraya_reserved"}


# ---------------------------------------------------------------- U1 round 2: weeds placed against the real world chunks

PROP_COLLIDERS = os.path.join(wlib.KIT_DIR, "Prop_Colliders.json")
PROP_INSTANCES = os.path.join(wlib.KIT_DIR, "Prop_Instances.json")
CAR_KITS = ("Prop_KeiCar", "Prop_Minivan", "Prop_Car")          # REVIEW_U1_1 Nature 3: no weeds through parked cars
CAR_MARGIN = 0.20                                                # + clump reach 0.5 x height
SOLID_PROPS = ("Prop_VendingMachine", "Prop_PayMachine", "Prop_GasCylinder", "Prop_WaterHeater", "Prop_ACUnit", "Prop_Planter",
               "Prop_PostBox", "Prop_GarbageNet")                # box-like props: weeds may touch them, never grow through
SOLID_MARGIN = 0.04
# chunks the weeds stand on / must not grow through (ground snap + inside test); not wires, lamps, paint, detail parts
GROUND_CHUNKS = ("Streets_Roads_", "Streets_GroundBase", "Streets_Ground_Lots", "Streets_Walls", "Streets_Railway", "Streets_Poles",
                 "Bldg_", "Nature_Ground", "Nature_Mound.")
LIDS = ("IW_Gutter_Lid", "IW_Kerb_Joint")
# what a plant never stands on: bars, posts, nets, signs. Site.ground() starts its ray 0.45 m over the ground, and the lower bar of the guard rail along
# the mound is 0.42 m high: 74 cards stood on it (C4F-1, FR-555)
BARS = ("IW_Steel", "IW_Pole", "IW_Fence", "IW_Fill_Alu", "IW_Rail_Mast", "IW_Rail_Wire", "IW_Bldg_Rail", "IW_Bldg_Fence", "IW_Sign")
GROUND_SKIP = ("detail", "decal", "wire", "cable", "marking", "lamp", "backdrop")


def car_footprints(lay):
    """Parked-car and solid-prop footprints from the layout props (positions and facing as the layout creator leaves them, read at
    build time), the FBX per prop id from Prop_Instances.json and its box from Prop_Colliders.json (kit-root frame, Unity axes:
    x across, z along the facing). Returns [(centre 2D, along, across, half_len, half_wid, kind)]."""
    import json
    if not os.path.exists(PROP_COLLIDERS):
        return []
    cols = json.load(open(PROP_COLLIDERS, encoding="utf-8")).get("colliders", {})
    inst = json.load(open(PROP_INSTANCES, encoding="utf-8")).get("instances", {}) if os.path.exists(PROP_INSTANCES) else {}
    out = []
    for p in lay["props"]:
        kit = p["kit"]
        car = kit.startswith(CAR_KITS)
        if not car and kit not in SOLID_PROPS:
            continue
        ov = inst.get(p["id"]) or {}
        piece = os.path.splitext(os.path.basename(ov["fbx"]))[0] if ov.get("fbx") else kit
        c = cols.get(piece) or cols.get(kit)
        if not c:
            continue
        x, _, z = ov.get("pos", p["pos"])
        if ov.get("offset"):                       # optional per-instance offset (Unity axes), if the layout owner adds one
            x, z = x + ov["offset"][0], z + ov["offset"][2]
        f = math.radians(float(ov.get("facing", p.get("facing", 0.0))))
        along = Vector((math.sin(f), math.cos(f)))   # compass bearing: kit +Z (Unity) points along the facing
        across = Vector((along.y, -along.x))
        cx, _, cz = c["center"]
        ctr = Vector((x, z)) + along * cz + across * cx
        out.append((ctr, along, across, c["size"][2] / 2, c["size"][0] / 2, "car" if car else "solid"))
    return out


class Site:
    """Places a weed at the real ground of the world chunks (streets, buildings, nature) instead of the layout's flat 0 / kerb
    guess, and refuses weeds inside parked-car footprints, solid props, walls, poles and building masses.
    fix(p, z, h, away) -> (p, z) or None. Without the streets FBX (LFS pointers) it only does the footprint test."""

    def __init__(self, lay):
        from mathutils.bvhtree import BVHTree
        import bpy
        self.foot = car_footprints(lay)
        self.trees = []
        self.mats = []          # per ground mesh: the material name of every face (what a plant stands on, FR-451)
        self.boxes = []
        self.cells = {}
        self.stats = {}
        wlib.reset_scene()
        objs = []
        for fn in sorted(os.listdir(wlib.WORLD_DIR)):
            path = os.path.join(wlib.WORLD_DIR, fn)
            if not fn.endswith(".fbx") or not fn.startswith(GROUND_CHUNKS) or os.path.getsize(path) < 1000:
                continue
            if any(t in fn.lower() for t in ("wires", "lamps", "markings", "backdrop")):
                continue
            before = set(bpy.data.objects)
            bpy.ops.import_scene.fbx(filepath=path)
            objs += [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
        dg = bpy.context.evaluated_depsgraph_get()

        def bvh(o):
            # U1 r3: world space. BVHTree.FromObject builds in object space, and the buildings owner's b_* objects carry their
            # building position in the object transform, so round 2 tested weeds against those meshes at the wrong place.
            M = o.matrix_world
            me = o.evaluated_get(dg).to_mesh()
            T = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [list(f.vertices) for f in me.polygons])
            names = [m.name.split(".")[0] if m else "" for m in o.data.materials] or [""]
            self.last = [names[f.material_index] for f in me.polygons]
            c = [(M @ Vector(v)) for v in o.bound_box]
            self.boxes.append((min(q.x for q in c), min(q.y for q in c), max(q.x for q in c), max(q.y for q in c)))
            o.evaluated_get(dg).to_mesh_clear()
            return T
        self.where = []         # plan box of every ground mesh
        self.caps = []          # U1 r3: lids, grates, decals (not ground, but flat cards must lie above them, REVIEW_U1_2 N3)
        for o in objs:
            nm = o.name.lower()
            if any(t in nm for t in GROUND_SKIP):
                if ("detail" in nm or "decal" in nm) and not any(t in nm for t in ("wire", "cable", "lamp", "backdrop")):
                    self.caps.append(bvh(o))
                continue
            self.trees.append(bvh(o))
            self.mats.append(self.last)
            self.where.append(self.boxes[-1])
        wlib.log("weeds site: %d ground meshes from the world chunks, %d car / prop footprints" % (len(self.trees), len(self.foot)))
        wlib.reset_scene()

    def over(self, p, far=0.0):
        """The ground meshes (tree, materials) that can lie over or under p, or within `far` of it (kept per 4 m cell)."""
        key = (int(p[0] // 4), int(p[1] // 4), far)
        if key not in self.cells:
            x, y = key[0] * 4.0 - far - 0.01, key[1] * 4.0 - far - 0.01
            e = 4.02 + 2 * far
            self.cells[key] = [(T, n) for T, n, b in zip(self.trees, self.mats, self.where) if b[0] <= x + e and b[2] >= x and b[1] <= y + e and b[3] >= y]
        return self.cells[key]

    def count(self, k):
        self.stats[k] = self.stats.get(k, 0) + 1

    def in_footprint(self, p, h):
        q = Vector((p[0], p[1]))
        for c, al, ac, hl, hw, kind in self.foot:
            m = (CAR_MARGIN + 0.5 * h) if kind == "car" else (SOLID_MARGIN + 0.3 * h)
            r = q - c
            if abs(r.dot(al)) < hl + m and abs(r.dot(ac)) < hw + m:
                return kind
        return None

    def top(self, p, z):
        """Highest upward-facing surface of any chunk mesh (ground, kerb, lid, grate, decal) within z - 0.05 .. z + 0.12 under
        p, or None: flat ground cards lie on top of it (no coplanar faces, REVIEW_U1_2 Nature 3)."""
        down = Vector((0, 0, -1))
        best = None
        o = Vector((p[0], p[1], z + 0.12))
        for T in self.trees + self.caps:
            loc, nor, idx, d = T.ray_cast(o, down, 0.17)
            while loc is not None and nor.z <= 0.3:
                loc, nor, idx, d = T.ray_cast(loc + down * 1e-4, down, 0.17 - (o.z - loc.z))
            if loc is not None and (best is None or loc.z > best):
                best = loc.z
        return best

    def under(self, p, top=0.9):
        """(height, material) of the highest upward surface under p, looked at from `top` metres, or (None, "")."""
        best = (None, "")
        for T, names in self.over(p):
            o = Vector((p[0], p[1], top))
            loc, nor, idx, d = T.ray_cast(o, Vector((0, 0, -1)), top + 0.3)
            while loc is not None and nor.z <= 0.3:
                loc, nor, idx, d = T.ray_cast(loc + Vector((0, 0, -1e-4)), Vector((0, 0, -1)), loc.z + 0.3)
            if loc is not None and (best[0] is None or loc.z > best[0]):
                best = (loc.z, names[idx])
        return best

    def face(self, p, side, z, reach=0.45, slack=0.20):
        """True if somebody who looks at the wall line at p from the side `side` (unit vector) sees a wall there at height z."""
        o = Vector((p[0] + side[0] * reach, p[1] + side[1] * reach, z))
        d = Vector((-side[0], -side[1], 0.0))
        for T, _ in self.over(p, 1.0):
            loc, nor, idx, t = T.ray_cast(o, d, reach + slack)
            if loc is not None and t > reach - slack and abs(nor.z) < 0.5:
                return True
        return False

    def reach(self, o, d, far):
        """Way (m) from o in the plan direction d to the first surface, or None."""
        return self._first(o, d, far)[0]

    def sees(self, o, d, far):
        """Material of the first surface from o in the plan direction d, "" if there is none within `far`."""
        return self._first(o, d, far)[1]

    def _first(self, o, d, far):
        best = (None, "")
        for T, names in self.over(o, far):
            loc, nor, idx, t = T.ray_cast(Vector(o), Vector((d[0], d[1], 0.0)), far)
            if loc is not None and (best[0] is None or t < best[0]):
                best = (t, names[idx])
        return best

    def ground(self, p, zg):
        """Highest upward surface under p within [zg - 0.6, zg + 0.45] that is not one of BARS (None if no chunk below), and whether p is
        inside a solid there (an upward ray from just above that ground hits the back of a face: wall, pole, building)."""
        down = Vector((0, 0, -1))
        best = None
        for T, names in self.over(p):
            o = Vector((p[0], p[1], zg + 0.45))
            loc, nor, idx, d = T.ray_cast(o, down, 1.05)
            while loc is not None and (nor.z <= 0.3 or names[idx].startswith(BARS)):
                loc, nor, idx, d = T.ray_cast(loc + down * 1e-4, down, 1.05 - (o.z - loc.z))
            if loc is not None and (best is None or loc.z > best):
                best = loc.z
        if best is None:
            return None, False
        o = Vector((p[0], p[1], best + 0.03))
        up = Vector((0, 0, 1))
        first = None
        for T, names in self.over(p):
            loc, nor, idx, d = T.ray_cast(o, up, 12.0)
            if loc is not None and (first is None or d < first[0]):
                first = (d, nor.z)
        return best, (first is not None and first[1] > 0.0)

    AROUND = ((0, 0), (0.07, 0), (-0.07, 0), (0, 0.07), (0, -0.07))

    def carried(self, p, z):
        """How many of five places 13 cm apart round p have a surface at height z."""
        hs = [self.under((p[0] + 1.9 * a, p[1] + 1.9 * b), z + 0.10)[0] for a, b in self.AROUND]
        return sum(1 for h in hs if h is not None and h > z - 0.05)

    def floating(self, mb, gap=0.12):
        """Upright plant cards of `mb` whose foot is more than `gap` over what is under it (C4F-1). Asks nothing of the material: what carries a
        plant is wider than a hand, a bar is not, so the ground is the second highest of five places 7 cm apart."""
        out, seen = [], set()
        for f, m in zip(mb.faces, mb.mats):
            co = [mb.co[i] for i in f]
            zs = sorted(c[2] for c in co)
            if zs[-1] - zs[0] < 0.10 or not m.endswith(("WeedAtlas", "PlantAtlas")):
                continue
            foot = [c for c in co if c[2] < zs[0] + 0.03]
            x, y = sum(c[0] for c in foot) / len(foot), sum(c[1] for c in foot) / len(foot)
            key = (round(x / 0.1), round(y / 0.1), round(zs[0] / 0.05))
            if key in seen:
                continue
            seen.add(key)
            hs = sorted(h for h in (self.under((x + a, y + b), zs[0] + 0.10)[0] for a, b in self.AROUND) if h is not None)
            if hs and zs[0] - (hs[-2] if len(hs) > 1 else hs[-1]) > gap:
                out.append((round(x, 2), round(y, 2), round(zs[0], 2)))
        return out

    def fix(self, p, z, h=0.3, away=None):
        kind = self.in_footprint(p, h)
        if kind:
            self.count("skip_" + kind)
            return None
        if not self.trees:
            return p, z
        tries = [Vector((0, 0))]
        if away is not None:      # wall-foot weeds: step out from the wall until clear
            a = Vector((away[0], away[1])).normalized()
            tries += [a * s for s in (0.05, 0.1, 0.16, 0.24, 0.32)]
        for k, off in enumerate(tries):
            q = (p[0] + off.x, p[1] + off.y)
            gz, inside = self.ground(q, z)
            if gz is None:
                self.count("no_ground")
                return q, z
            if inside:
                continue
            if gz < z - 0.2:          # open pit under a grating (gratings are detail parts, not ground)
                self.count("skip_pit")
                return None
            if k:
                self.count("moved_out")
                if self.in_footprint(q, h):
                    break
            if self.under(q, gz + 0.1)[1] in LIDS:            # nothing grows on a gutter lid: at a distance it is a black tooth on the brightest strip (FR-452)
                self.count("skip_lid")
                return None
            if gz > z + 0.12 and self.carried(q, gz) < 5:     # on the rim of a plinth: half of the clump would hang beside it
                self.count("skip_rim")
                return None
            if abs(gz - z) > 0.01:
                self.count("snapped")
            return q, gz
        self.count("skip_inside")
        return None


_SITE = None     # set by build_weeds only (the kit patches build in local coordinates and never use it)
_SINK = None


def _placed(mb, p, z, h, away=None):
    """Route a weed through the active Site: returns (target mesh builder, p, z). A refused weed is still built into a scratch
    builder so the random sequence (and every other weed) stays the same when cars move."""
    global _SINK
    if _SITE is None:
        return mb, p, z
    r = _SITE.fix(p, z, h, away)
    if r is None:
        _SINK = _SINK or NL.MB()
        return _SINK, p, z
    return mb, r[0], r[1]


def flat_poly(mb, outline, z, mat):
    pts, tris = NL.triangulate(outline, interior_step=2.0, boundary_step=2.0)
    idx = [mb.v((p[0], p[1], z)) for p in pts]
    for t in tris:
        mb.face([idx[i] for i in t], [(pts[i][0], pts[i][1]) for i in t], mat, (0.0, 0.0, 1.0))


def rim(mb, poly, mat, rng, core, routes, others):
    """The earth edge of a soft lot (graphics loop r1, GR-9). A lot is a sheet 10 cm over the base plate and ends 5-15 cm before the gutter; without
    a side one looked under it, a black ruler line along every lane. The edge falls 11 cm on 6-13 cm: ragged near the walk routes, one plain
    quad elsewhere inside the core, none outside it and where the neighbour's ground goes on."""
    if NL.signed_area(poly) < 0:
        poly = poly[::-1]
    n = len(poly)
    m = 0
    corners = {}

    def out_of(i):
        e = [(Vector(poly[(k + 1) % n]) - Vector(poly[k])).normalized() for k in (i - 1, i)]
        o = Vector((e[0].y + e[1].y, -e[0].x - e[1].x))
        return o.normalized() if o.length > 1e-3 else Vector((e[1].y, -e[1].x))
    for i in range(n):
        a, b = Vector(poly[i]), Vector(poly[(i + 1) % n])
        L = (b - a).length
        if L < 0.05 or not (NL.inside(tuple(a), core) or NL.inside(tuple(b), core)):
            continue
        d = min(NL.seg_dist(tuple(a.lerp(b, k / 4)), p0, p1) for k in range(5) for p0, p1 in routes)
        k = max(1, int(round(L / 2.4))) if d < 12.0 else 1
        o = Vector(((b - a).y, -(b - a).x)) / L
        probe = [a.lerp(b, q) + o * 0.05 for q in (0.02, 0.35, 0.65, 0.98)]
        if any(all(x0 <= q.x <= x1 and y0 <= q.y <= y1 and NL.inside((q.x, q.y), pl) for q in probe) for x0, y0, x1, y1, pl in others):
            continue                                   # the next lot goes on at the same height
        ring = []
        for j in range(k + 1):
            if j in (0, k):
                c = (i + (j == k)) % n
                if c not in corners:
                    corners[c] = out_of(c) * rng.uniform(0.09, 0.13)
                w = corners[c]
            else:
                w = o * rng.uniform(0.06, 0.135)
            p = a.lerp(b, j / k)
            ring.append(((p.x, p.y, Z_GROUND), (p.x + w.x, p.y + w.y, Z_GROUND - 0.108)))
        for (p0, q0), (p1, q1) in zip(ring[:-1], ring[1:]):
            NL.add_poly(mb, [p1, p0, q0, q1], mat, uv=[(q[0], q[1]) for q in (p1, p0, q0, q1)], ln=(o.x * 0.6, o.y * 0.6, 0.8))
            m += 2
    return m


def inset_poly(poly, d):
    """Inset a convex-ish CCW polygon by d (edge offset, vertex = intersection of neighbouring offset edges)."""
    if NL.signed_area(poly) < 0:
        poly = poly[::-1]
    n = len(poly)
    lines = []
    for i in range(n):
        a, b = Vector(poly[i]), Vector(poly[(i + 1) % n])
        e = (b - a).normalized()
        nn = Vector((-e.y, e.x))  # inward for CCW
        lines.append((a + nn * d, e))
    out = []
    for i in range(n):
        p1, d1 = lines[i - 1]
        p2, d2 = lines[i]
        den = d1.x * d2.y - d1.y * d2.x
        if abs(den) < 1e-9:
            out.append(tuple(p2))
            continue
        t = ((p2.x - p1.x) * d2.y - (p2.y - p1.y) * d2.x) / den
        q = p1 + d1 * t
        out.append((q.x, q.y))
    return out


def clip_line(poly, o, d):
    """Interval [t0, t1] of the line o + t d inside a convex polygon, or None."""
    ts = []
    n = len(poly)
    for i in range(n):
        a, b = Vector(poly[i]), Vector(poly[(i + 1) % n])
        e = b - a
        den = d.x * e.y - d.y * e.x
        if abs(den) < 1e-9:
            continue
        t = ((a.x - o.x) * e.y - (a.y - o.y) * e.x) / den
        u = ((a.x - o.x) * d.y - (a.y - o.y) * d.x) / den
        if -1e-6 <= u <= 1 + 1e-6:
            ts.append(t)
    if len(ts) < 2:
        return None
    return min(ts), max(ts)


def furrows(mb, rng, poly, lot_id=None):
    """Ridges (畝) along the lot's longest edge, 0.9 m pitch: trapezoid 0.6 m at the foot, 0.24 m flat hoed top (Nature_SoilDry,
    u along the row: hoe marks across), 0.18 m high, worn soil sides and furrow floors (Nature_Soil). U2: every third ridge is
    planted with low leafy greens (as U1); the other ridges are tilled and free for the layout's crop_row items (ridge lines in
    VEG_RIDGES -> nature_baked_ids.json vegetable_ridges)."""
    n = len(poly)
    best = max(range(n), key=lambda i: (Vector(poly[(i + 1) % n]) - Vector(poly[i])).length)
    d = (Vector(poly[(best + 1) % n]) - Vector(poly[best])).normalized()
    nrm = Vector((-d.y, d.x))
    inner = inset_poly(poly, 0.6)
    proj = [Vector(p).dot(nrm) for p in inner]
    o0 = Vector(inner[0])
    pitch, hw, tw, hh = 0.9, 0.3, 0.12, 0.18
    off = min(proj) + pitch / 2
    row = 0
    ridges = []
    while off < max(proj) - hw:
        o = o0 + nrm * (off - o0.dot(nrm))
        iv = clip_line(inner, o, d)
        off += pitch
        row += 1
        if not iv or iv[1] - iv[0] < 1.0:
            continue
        a = o + d * iv[0]
        b = o + d * iv[1]
        L = iv[1] - iv[0]
        z0 = Z_GROUND
        prof = [(-hw, z0), (-tw, z0 + hh), (tw, z0 + hh), (hw, z0)]
        A = [(*(a + nrm * y), z) for y, z in prof]
        B = [(*(b + nrm * y), z) for y, z in prof]
        for i in range(3):
            quad = [A[i], B[i], B[i + 1], A[i + 1]]
            if i == 1:    # hoed top: UV u along the row, v across (metres)
                ua, ub = a.dot(d), b.dot(d)
                va, vb = (a + nrm * -tw).dot(nrm), (a + nrm * tw).dot(nrm)
                NL.add_poly(mb, quad, "IW_Nature_SoilDry", uv=[(ua, va), (ub, va), (ub, vb), (ua, vb)], ln=(0, 0, 1))
            else:
                side = -1 if i == 0 else 1
                NL.add_poly(mb, quad, "IW_Nature_Soil", ln=(side * nrm.x * 0.5, side * nrm.y * 0.5, 1.0))
        NL.add_poly(mb, A, "IW_Nature_Soil")
        NL.add_poly(mb, B[::-1], "IW_Nature_Soil")
        planted = row % 3 == 1
        ridges.append({"a": [round(a.x, 3), round(a.y, 3)], "b": [round(b.x, 3), round(b.y, 3)], "top": round(z0 + hh, 3),
                       "planted": planted})
        if planted:
            s = 0.3
            while s < L - 0.2:
                p = a + d * s
                h = rng.uniform(0.3, 0.55)
                NL.tuft(mb, rng, (p.x, p.y, z0 + hh - 0.03), h, h * 1.1, NL.QUAD[NL.LEAF_BROAD], n=2, mat="IW_Tree_LeafAtlas")
                s += rng.uniform(0.45, 0.6)
    if lot_id:
        VEG_RIDGES[lot_id] = ridges


def _poly_area(poly):
    return abs(NL.signed_area(poly))


def _stone(mb, rng, c, r, z):
    """Flat stepping stone: irregular 7-gon top at z, 12 mm skirt down to the soft ground (decal object, no collider)."""
    k = 7
    ph = rng.uniform(0, 6.28)
    pts = [(c[0] + math.cos(ph + 2 * math.pi * i / k) * r * rng.uniform(0.82, 1.08),
            c[1] + math.sin(ph + 2 * math.pi * i / k) * r * rng.uniform(0.72, 0.95)) for i in range(k)]
    NL.add_poly(mb, [(x, y, z) for x, y in pts], "IW_Nature_Stone", scale=1.0, ln=(0, 0, 1))
    for i in range(k):
        a, b = pts[i], pts[(i + 1) % k]
        NL.add_poly(mb, [(a[0], a[1], Z_GROUND - 0.004), (b[0], b[1], Z_GROUND - 0.004), (b[0], b[1], z), (a[0], a[1], z)], "IW_Nature_Stone")


def stepping_stones(mb, rng, poly, avoid=()):
    """A path of 5-9 stepping stones through the lot centre along its longest edge, 0.62 m pitch (飛び石)."""
    n = len(poly)
    best = max(range(n), key=lambda i: (Vector(poly[(i + 1) % n]) - Vector(poly[i])).length)
    d = (Vector(poly[(best + 1) % n]) - Vector(poly[best])).normalized()
    cx = sum(p[0] for p in poly) / n
    cy = sum(p[1] for p in poly) / n
    inner = inset_poly(poly, 0.5)
    iv = clip_line(inner, Vector((cx, cy)), d)
    if not iv:
        return 0
    side = Vector((-d.y, d.x))
    cnt = 0
    t = iv[0] + 0.3
    while t < iv[1] - 0.3 and cnt < 9:
        p = Vector((cx, cy)) + d * t + side * (0.12 * math.sin(t * 1.7) + rng.uniform(-0.05, 0.05))
        if NL.inside((p.x, p.y), inner) and not any(NL.inside((p.x, p.y), q) for q in avoid):
            _stone(mb, rng, (p.x, p.y), rng.uniform(0.19, 0.25), Z_DECAL_STONE)
            cnt += 1
        t += 0.62 * rng.uniform(0.95, 1.1)
    return cnt


def concrete_pad(mb, rng, poly):
    """Poured pad 1.8 x 2.4 m in the corner of a yard (where a shed, bikes or the tap stand), on the first edge; only if it
    fits inside the lot. Returns its outline (stones avoid it) or None."""
    n = len(poly)
    for k in range(n):
        a, b = Vector(poly[k]), Vector(poly[(k + 1) % n])
        if (b - a).length < 3.0:
            continue
        d = (b - a).normalized()
        nn = Vector((-d.y, d.x))
        if NL.signed_area(poly) < 0:
            nn = -nn
        o = a + d * 0.3 + nn * 0.3
        rect = [o, o + d * 2.4, o + d * 2.4 + nn * 1.8, o + nn * 1.8]
        if all(NL.inside((q.x, q.y), poly) for q in rect):
            pts = [(q.x, q.y, Z_DECAL_LOW) for q in rect]
            NL.add_poly(mb, pts if NL.poly_normal([Vector(p) for p in pts]).z > 0 else pts[::-1], "IW_Nature_ConcretePad", ln=(0, 0, 1))
            return [(q.x, q.y) for q in rect]
    return None


def gravel_band(mb, poly, w=0.45):
    """Gravel band (砂利) along the inside of a garden's outline (between the lawn and the plot walls)."""
    if NL.signed_area(poly) < 0:
        poly = poly[::-1]
    inner = inset_poly(poly, w)
    n = len(poly)
    for i in range(n):
        j = (i + 1) % n
        q = [(poly[i][0], poly[i][1], Z_DECAL_LOW), (poly[j][0], poly[j][1], Z_DECAL_LOW),
             (inner[j][0], inner[j][1], Z_DECAL_LOW), (inner[i][0], inner[i][1], Z_DECAL_LOW)]
        if NL.poly_normal([Vector(p) for p in q]).z < 0:
            q = q[::-1]
        NL.add_poly(mb, q, "IW_Nature_Gravel", ln=(0, 0, 1))
    return inner


def build_ground(lay, path=None):
    wlib.reset_scene()
    mb = NL.MB()
    dec = NL.MB()
    rng = random.Random("nature:ground")
    VEG_RIDGES.clear()
    core = [tuple(p[:2]) for p in lay["boundaries"][0]["polyline"]]
    routes = [(tuple(a[:2]), tuple(b[:2])) for k in ("walk_route", "walk_route_2") for a, b in zip(lay[k][:-1], lay[k][1:])]
    rims = 0
    soft = [[tuple(p[:2]) for p in lot["outline"]] for lot in lay["lots"] if lot["use"] in SOFT]
    soft = [(min(p[0] for p in o), min(p[1] for p in o), max(p[0] for p in o), max(p[1] for p in o), o) for o in soft]
    for lot in lay["lots"]:
        use = lot["use"]
        if use not in SOFT:
            continue
        mat = SOFT[use]
        if lot["id"] in RESERVED:
            mat = "IW_Nature_DirtGrass"
        flat_poly(mb, lot["outline"], Z_GROUND, mat)
        poly = [tuple(p) for p in lot["outline"]]
        rims += rim(mb, poly, mat, random.Random("nature:rim:" + lot["id"]), core, routes, soft)
        if use == "vegetable_plot" and lot["id"] not in RESERVED:
            furrows(mb, random.Random("nature:furrows:" + lot["id"]), poly, lot["id"])
        elif use == "yard":            # U2: concrete pad in a corner + stepping stones (飛び石) through the yard
            r2 = random.Random("nature:yard:" + lot["id"])
            pad = concrete_pad(dec, r2, poly) if _poly_area(poly) > 25.0 else None
            stepping_stones(dec, r2, poly, avoid=[pad] if pad else ())
        elif use == "garden" and _poly_area(poly) > 12.0:      # U2: gravel band at the edge + stepping stones over the lawn
            r2 = random.Random("nature:garden:" + lot["id"])
            gravel_band(dec, poly)
            stepping_stones(dec, r2, poly)
    _fix_winding(mb)
    wlib.log("ground rims", rims, "tris")
    obs = [mb.to_object("Nature_Ground")]
    if dec.faces:
        obs.append(dec.to_object("Nature_Ground_decal"))
    # FR-91: 60 m cells; graphics loop r1 (ST-2): lightmap UVs = the plan of the town
    wlib.export_fbx(path or os.path.join(wlib.WORLD_DIR, "Nature_Ground.fbx"), ground_uv2.add(wlib.split_wide(obs), lip=Z_GROUND - 0.1))
    return {"tris": mb.tris() + dec.tris(), "decal_tris": dec.tris()}


def _fix_winding(mb):
    """Flip any hard-surface (non-card) face whose geometric normal points down."""
    for i, f in enumerate(mb.faces):
        if mb.mats[i] in ("IW_Nature_Soil", "IW_Nature_Grass", "IW_Nature_DirtGrass", "IW_Nature_SoilDry", "IW_Nature_Yard"):
            pts = [Vector(mb.co[k]) for k in f]
            n = NL.poly_normal(pts)
            if n.z < -0.2:
                mb.faces[i] = f[::-1]
                mb.uvs[i] = mb.uvs[i][::-1]
                ln = mb.lnor[i]
                if ln is not None and not isinstance(ln[0], (int, float)):
                    mb.lnor[i] = ln[::-1]


# ---------------------------------------------------------------- weeds

def building_rects(lay):
    out = []
    for b in lay["buildings"]:
        f = math.radians(b["facing"])
        front = Vector((math.sin(f), math.cos(f)))
        along = Vector((math.cos(f), -math.sin(f)))
        out.append((Vector(b["center"]), along, front, b["size"][0] / 2, b["size"][1] / 2))
    return out


def in_building(p, rects):
    q = Vector(p)
    for c, al, fr, hw, hd in rects:
        r = q - c
        if abs(r.dot(al)) < hw - 0.05 and abs(r.dot(fr)) < hd - 0.05:
            return True
    return False


def on_road(p, roads, skip=None):
    for r in roads:
        if r is skip:
            continue
        half = r["width"] / 2 - 0.1
        if NL.poly_dist(p, r["polyline"]) < half:
            return True
    return False


def walk(polyline, step_fn, rng):
    """Yield (point, tangent, normal-left) every step_fn() metres along a polyline."""
    segs = []
    for i in range(len(polyline) - 1):
        a, b = Vector(polyline[i]), Vector(polyline[i + 1])
        if (b - a).length > 1e-6:
            segs.append((a, b))
    s = step_fn() * rng.random()
    for a, b in segs:
        L = (b - a).length
        d = (b - a) / L
        while s < L:
            yield a + d * s, d, Vector((-d.y, d.x))
            s += step_fn()
        s -= L


def weed_clump(mb, rng, p, h, z=0.0, away=None, flat=0.35, moss=False, tall_ok=True):
    """August weed clump (RESEARCH 3.4 / 5 item 13): 2 crossed upright cards of one species, 1-2 cards splayed outwards
    (fanning silhouette; `away` = 2D direction to lean to, e.g. away from a wall), sometimes a flat rosette or moss card on
    the ground. Species by height: dokudami / crabgrass low, foxtail / mugwort mid, fleabane tall. Normals point up (lit like
    the ground). Cards sink 3 cm so they never float on slopes."""
    mb, p, z = _placed(mb, p, z, h, away)
    if h < 0.22:
        cell = rng.choice((NL.W_CRAB, NL.W_CRAB, NL.W_DOKUDAMI, NL.W_DRY))
    elif h < 0.42 or not tall_ok:
        cell = rng.choice((NL.W_CRAB, NL.W_FOXTAIL, NL.W_FOXTAIL, NL.W_MUGWORT, NL.W_DOKUDAMI, NL.W_DRY))
    else:
        cell = rng.choice((NL.W_FOXTAIL, NL.W_FLEABANE, NL.W_MUGWORT, NL.W_DRY, NL.W_FLEABANE))
    mat = "IW_Nature_WeedAtlas"
    base = Vector((p[0], p[1], z - 0.03))
    a0 = rng.uniform(0, math.pi)
    for i in range(2):
        a = a0 + math.pi / 2 * i
        w = h * rng.uniform(0.9, 1.3)
        NL.card(mb, base, (math.cos(a), math.sin(a), rng.uniform(-0.12, 0.12)), w, h * rng.uniform(0.9, 1.1), NL.WEED[cell], mat,
                roll=rng.uniform(-0.12, 0.12), anchor=0.0, ln=(0.25 * math.cos(a), 0.25 * math.sin(a), 1.0))
    for k in range(rng.randint(1, 2)):
        if away is not None and k == 0:
            dirv = Vector((away[0], away[1], 0)).normalized()
            dirv = Vector((dirv.x + rng.uniform(-0.5, 0.5), dirv.y + rng.uniform(-0.5, 0.5), 0)).normalized()
        else:
            t = rng.uniform(0, 2 * math.pi)
            dirv = Vector((math.cos(t), math.sin(t), 0))
        tilt = rng.uniform(0.6, 1.0)  # 35-55 deg from vertical
        up = (Vector((0, 0, 1)) * math.cos(tilt) + dirv * math.sin(tilt)).normalized()
        side = Vector((-dirv.y, dirv.x, 0))
        n_ = up.cross(side).normalized()
        c2 = cell if rng.random() < 0.6 else rng.choice((NL.W_CRAB, NL.W_DRY, NL.W_FOXTAIL))
        hh = h * rng.uniform(0.6, 0.85)
        NL.card(mb, base + dirv * 0.03, n_, hh * rng.uniform(0.9, 1.2), hh, NL.WEED[c2], mat, anchor=0.0, up_hint=tuple(up),
                ln=(0.3 * dirv.x, 0.3 * dirv.y, 1.0))
    if rng.random() < flat:
        q = NL.W_MOSS if moss and rng.random() < 0.6 else NL.W_ROSETTE
        s_ = h * rng.uniform(0.9, 1.5) if q == NL.W_ROSETTE else rng.uniform(0.18, 0.35)
        ground_card(mb, rng, (p[0] + rng.uniform(-0.05, 0.05), p[1] + rng.uniform(-0.05, 0.05)), z, s_, s_ * rng.uniform(0.7, 1.0), q)


def ground_card(mb, rng, p, z, w, l, cell, along=None):
    """Flat cutout card on the ground (moss in joints, rosettes), 12 mm up (14 mm above the highest surface under it in the
    world build), one-sided (seen from above only)."""
    mb, p, z = _placed(mb, p, z, 0.25 * max(w, l))
    if along is None:
        t = rng.uniform(0, 2 * math.pi)
        along = (math.cos(t), math.sin(t))
    d = Vector((along[0], along[1], 0)).normalized()
    s = Vector((-d.y, d.x, 0))
    c = Vector((p[0], p[1], z + 0.012))
    pts = [c - d * l / 2 - s * w / 2, c + d * l / 2 - s * w / 2, c + d * l / 2 + s * w / 2, c - d * l / 2 + s * w / 2]
    if _SITE is not None and _SITE.trees:
        # U1 r3 (REVIEW_U1_2 Nature 3): each corner 14 mm above the highest surface under it (kerb top, apron slope, lid, grate,
        # decal; the card follows a slope instead of floating over it), so the card never lies in the plane of a kerb, lid or
        # grate face
        zs = [_SITE.top((q.x, q.y), z) for q in pts]
        zk = [(x if x is not None else z) + 0.014 for x in zs]
        _SITE.count("flat_cards")
        if max(zk) > z + 0.0155:
            _SITE.count("flat_lifted")          # a corner over a lid, grate, decal or apron slope above the snapped ground
        pts = [Vector((q.x, q.y, zz)) for q, zz in zip(pts, zk)]
    u0, v0, u1, v1 = NL.WEED[cell]
    NL.quad_pts(mb, pts, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], "IW_Nature_WeedAtlas", (0.0, 0.0, 1.0), double=False)


def weed_tuft(mb, rng, p, hmin, hmax, grass_bias=0.5, n=2):
    """Railway and empty-lot tufts: a grass card pair (PlantAtlas) or a species clump (WeedAtlas)."""
    h = rng.uniform(hmin, hmax)
    if rng.random() < grass_bias * 0.6:
        q = NL.PLANT_GRASS if rng.random() < grass_bias else NL.PLANT_WEEDS
        mb, p, z = _placed(mb, p, 0.0, h)
        NL.tuft(mb, rng, (p[0], p[1], z), h, h * rng.uniform(0.9, 1.3), NL.QUAD[q], n=n)
    else:
        weed_clump(mb, rng, p, h, flat=0.2)


def ground_z(p, roads):
    """Street-level height at p: the pavement top (kerb_height) where p lies on a raised pavement, else 0 (W§ streets)."""
    for r in roads:
        pl = r["polyline"]
        half = r["width"] / 2
        best = None
        for i in range(len(pl) - 1):
            dd = NL.seg_dist(p, pl[i], pl[i + 1])
            if best is None or dd < best[0]:
                best = (dd, i)
        dd, i = best
        if dd < half:
            return 0.0
        a, b = pl[best[1]], pl[best[1] + 1]
        side = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
        sw = r.get("sidewalk_left" if side > 0 else "sidewalk_right")
        if sw and half < dd < half + sw["width"] - 0.02:
            return float(sw.get("kerb_height", 0.15))
    return 0.0


def build_weeds(lay, M):
    """Nature_Weeds (U1): railway and empty lots as before (clumps richer), plus the RESEARCH 5 item 13 edges in the core:
    block-wall feet (layout walls and the buildings owner's front-yard walls), road edges without pavement, kerb feet in the
    gutter (small tufts + moss in the joints), the back of the pavement, and the bases of the utility poles. About one clump
    group per 1-3 m along every edge; heights 0.1-0.6 m.
    U1 round 2: every weed goes through a Site (ground height from the real street / building / nature chunks, nothing inside
    walls or poles, nothing in parked-car or solid-prop footprints + margin); the kerb tufts stand on the L-gutter apron at the
    kerb face, the kerb-less edges grow beyond the covered U-gutter."""
    global _SITE, _SINK
    _SITE, _SINK = Site(lay), None
    try:
        return _build_weeds(lay, M)
    finally:
        _SITE, _SINK = None, None


def _build_weeds(lay, M):
    mb = NL.MB()
    rng = random.Random("nature:weeds")
    rects = building_rects(lay)
    core = lay["bounds"]["core"]
    roads = [r for r in lay["roads"] if r.get("zone", "core") == "core"]
    all_roads = lay["roads"]
    stats = {}

    def count(k):
        stats[k] = stats.get(k, 0) + 1

    def in_core(p):
        return core[0] - 5 < p[0] < core[2] + 5 and core[1] - 5 < p[1] < core[3] + 5
    # 1) railway: both sides of the board fence, and the ballast shoulders / lot edges inside the core
    for f in lay["railway"]["fence"]:
        for side in (-1, 1):
            for p, d, n in walk(f["polyline"], lambda: rng.uniform(0.35, 0.7), rng):
                q = p + n * side * rng.uniform(0.15, 0.6)
                if on_road(tuple(q), all_roads):
                    continue
                # low near the fence (review 2026-12-09: tall tufts hid the fence foot and the rails in the mound view, W§3.5)
                weed_tuft(mb, rng, q, 0.15, 0.45, 0.55)
                count("railway")
    rw = lay["railway"]["polyline"]
    for off, (hmin, hmax), step in ((4.6, (0.15, 0.45), (0.6, 1.1)), (-4.6, (0.15, 0.45), (0.6, 1.1)),
                                    (3.4, (0.12, 0.35), (1.5, 3.5)), (-3.4, (0.12, 0.35), (1.5, 3.5))):
        for p, d, n in walk(rw, lambda: rng.uniform(*step), rng):
            if not (-75 < p.x < 85 and 30 < p.y < 175):
                continue
            q = p + n * (off + rng.uniform(-0.4, 0.4))
            if on_road(tuple(q), all_roads):
                continue
            weed_tuft(mb, rng, q, hmin, hmax, 0.6)
            count("railway")
    # 2) empty lots: tall margin band + scattered floor tufts (the lot floor itself is Nature_Ground). The trodden path (GR-15) stays free: a tuft
    #    on it goes to the scratch builder, so that every other weed keeps its place
    from nature_verge import lot_path
    for lot in lay["lots"]:
        if lot["use"] != "empty_lot":
            continue
        way = lot_path(lot)
        off = lambda q: mb if NL.poly_dist((q[0], q[1]), way) > 0.42 else NL.MB()
        poly = [tuple(p) for p in lot["outline"]]
        if NL.signed_area(poly) < 0:
            poly = poly[::-1]
        closed = poly + [poly[0]]
        for p, d, n in walk(closed, lambda: rng.uniform(0.3, 0.55), rng):
            q = p + n * rng.uniform(0.15, 0.9)
            weed_tuft(off(q), rng, q, 0.4, 1.05, 0.5)
            count("lots")
        xs = [p[0] for p in poly]
        ys = [p[1] for p in poly]
        area = abs(NL.signed_area(poly))
        for k in range(int(area / 1.4)):
            q = (rng.uniform(min(xs), max(xs)), rng.uniform(min(ys), max(ys)))
            if NL.inside(q, poly):
                weed_tuft(off(q), rng, q, 0.15, 0.6, 0.55)
                count("lots")

    def group(q, away, hmin, hmax, z=0.0, spread=0.35, nmin=1, nmax=3, moss=False, tall_ok=True, tag="edge"):
        tq = (q.x, q.y)
        if not in_core(tq) or in_building(tq, rects):
            return
        along = Vector((-away[1], away[0]))
        for k in range(rng.randint(nmin, nmax)):
            qq = q + along * rng.uniform(-spread, spread) + Vector(away) * rng.uniform(-0.02, 0.06)
            h = rng.uniform(hmin, hmax) * (1.0 if k == 0 else rng.uniform(0.55, 0.9))
            weed_clump(mb, rng, (qq.x, qq.y), h, z=z, away=away, moss=moss, tall_ok=tall_ok)
        count(tag)
    # 3) walls: layout walls (both faces of solid walls; under chain-link / steel fences) and the front-yard block walls
    for w in lay["walls"]:
        k = w["kind"]
        if k in ("board", "hoarding"):
            continue
        faces = (0.0,) if k in ("chainlink", "steel_fence", "guardrail") else (-0.13, 0.13)
        for p, d, n in walk(w["polyline"], lambda: rng.uniform(1.0, 2.6), rng):
            for off in faces:
                if len(faces) == 2 and rng.random() < 0.35:
                    continue
                q = p + n * off
                away = tuple(n * (1 if off >= 0 else -1)) if off else (n.x, n.y)
                if on_road((q.x, q.y), all_roads):
                    continue
                group(q, away, 0.12, 0.6 if k in ("chainlink", "steel_fence") else 0.45, z=ground_z((q.x, q.y), roads), tag="walls")
    for a, b, nrm, kind in NL.front_wall_lines(lay):
        if kind == "return":
            continue
        for p, d, n in walk([a, b], lambda: rng.uniform(1.0, 2.8), rng):
            q = p + Vector(nrm) * rng.uniform(0.03, 0.1)
            if on_road((q.x, q.y), all_roads):
                continue
            group(q, nrm, 0.10, 0.45, z=ground_z((q.x, q.y), roads), moss=True, tag="yard_walls")
    # 4) road edges: lanes without pavement (asphalt meets walls / lots), the kerb foot in the gutter (small tufts, moss in the
    #    joints) and the back of the pavement
    for r in roads:
        half = r["width"] / 2
        for side, sg in (("sidewalk_left", 1), ("sidewalk_right", -1)):
            sw = r.get(side)
            raised = sw is not None and sw.get("kerb_height", 0.15) > 0.05
            edges = []
            if sw:
                edges.append(("back", half + sw["width"] + 0.08, (1.2, 3.0), (0.12, 0.5), 0.0, False))
                if raised:   # on the L-gutter apron against the kerb face (streets U1: kerb face at the road edge)
                    edges.append(("kerb", half - 0.035, (1.2, 3.2), (0.08, 0.25), 0.0, True))
            else:            # beyond the covered U-gutter (0.36 m) where it meets the wall / lot, a few in the asphalt joint
                edges.append(("edge", half + 0.42, (1.0, 2.6), (0.10, 0.45), 0.0, True))
                edges.append(("edge_joint", half - 0.03, (3.0, 7.0), (0.06, 0.16), 0.0, True))
            for tag, off, step, hr, z, moss in edges:
                for p, d, n in walk(r["polyline"], lambda: rng.uniform(*step), rng):
                    q = p + n * sg * off
                    tq = (q.x, q.y)
                    if not in_core(tq) or on_road(tq, all_roads, skip=r) or in_building(tq, rects):
                        continue
                    if NL.inside(tq, M.outline) and M.d_wall(tq) > 0.4:
                        continue
                    away = (n.x * -sg, n.y * -sg) if tag == "kerb" else (n.x * sg, n.y * sg)
                    if tag == "kerb":
                        if rng.random() < 0.35:   # moss / algae strip along the kerb foot (joint), no tuft
                            wv, lv = rng.uniform(0.10, 0.2), rng.uniform(0.35, 0.8)
                            cq = q + n * sg * (0.035 + 0.004 - wv / 2)      # its outer edge at the kerb face
                            ground_card(mb, rng, (cq.x, cq.y), 0.0, wv, lv, NL.W_MOSS, along=(d.x, d.y))
                            count("kerb_moss")
                            continue
                        group(q, away, hr[0], hr[1], z=z, spread=0.2, nmin=1, nmax=2, moss=True, tall_ok=False, tag="kerb")
                    elif tag == "edge_joint":
                        group(q, (-away[0], -away[1]), hr[0], hr[1], z=z, spread=0.15, nmin=1, nmax=1, moss=True, tall_ok=False,
                              tag=tag)
                    else:
                        group(q, away, hr[0], hr[1], z=z, moss=moss, tag=tag)
    # 5) utility pole bases: a ring of small clumps where the pole meets the ground
    for pole in lay["poles"]:
        x, y = pole["pos"]
        if not in_core((x, y)) or rng.random() < 0.15:
            continue
        z = ground_z((x, y), roads)
        for k in range(rng.randint(2, 4)):
            a = rng.uniform(0, 2 * math.pi)
            rr = rng.uniform(0.2, 0.3)
            q = (x + math.cos(a) * rr, y + math.sin(a) * rr)
            weed_clump(mb, rng, q, rng.uniform(0.1, 0.4), z=z, away=(math.cos(a), math.sin(a)), moss=True)
        count("poles")
    air = _SITE.floating(mb)
    wlib.log("Nature_Weeds groups", stats, "| site", _SITE.stats, "| in the air", air[:20])
    assert len(air) == 0, "%d weeds stand in the air" % len(air)
    ob = mb.to_object("Nature_Weeds")
    wlib.export_fbx(os.path.join(wlib.WORLD_DIR, "Nature_Weeds.fbx"), wlib.split_wide([ob]))                # FR-91: 60 m cells
    return {"tris": mb.tris(), "groups": stats, "site": dict(sorted(_SITE.stats.items()))}


if __name__ == "__main__":
    lay = wlib.load_layout()
    wlib.log("Nature_Ground", build_ground(lay))
    wlib.log("Nature_Weeds", build_weeds(lay, NL.Mound(lay)))
