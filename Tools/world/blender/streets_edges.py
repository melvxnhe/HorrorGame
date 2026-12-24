"""streets_edges.py - Streets_Edges.fbx: soil, gravel, moss, grass, leaves and petals that lie over the borders of the ground (graphics loop r1,
GR-9 / GR-11; DECISIONS FR-185), so that asphalt, paving and yards do not meet in ruler lines. Flat cut-out pieces of the atlas
TownGround_EdgeAtlas (Tools/world/textures/town_edges.py), draped 5 mm over the highest surface under them. One material, one mesh per 60 m cell,
no collider, no shadow (object name "..._decal").
  1 borders  80 % of the borders of soft with hard ground
  2 feet     what collects at the foot of block walls on the road side
  3 leaves   drifts in the gutter beside trees, single leaves under them, petals round the crape myrtles
  P2 (graphics round 2): the pieces are low heaps now, not decals: up to 35 mm high near the border, falling to the ground on both sides, and the
             grassy ones carry upright tufts of 6 to 16 cm. From eye height nothing changes but the light; along the street they stand up.
  4 strips   (graphics loop r1, integration; FR-230) where the base plate shows between pavement and house, beside a car park or behind a kerb:
             tiles of its own material 4 mm above it, so that the shop light has texels to fall on. The plate itself has one texel per 7 m.

Where: the borders come from Tools/world/textures/town_ground_mask.png (town_wear.py), i.e. the same plan the painted wear map is drawn from.
Never on road paint, never through a block wall, not under a building. Heights come from the finished chunks, so run it after
streets_build.py, nature_build.py and buildings.py:
    nice /home/user/bpyvenv/bin/python Tools/world/blender/streets_edges.py          (about a minute)
    ... streets_edges.py --check          no hole in the finished ground, no piece in a wrong light (half a minute)"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import streets_lib as S  # noqa: E402
import winding  # noqa: E402
import wlib  # noqa: E402
import ground_uv2  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402
from scipy import ndimage as ndi  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402

MAT = "IW_Ground_Edges"
X0, Z0, RES = -90.0, -95.0, 0.125                    # as town_wear.py
MASK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "textures", "town_ground_mask.png")
SOIL, ROAD, PAVE, LOT, HOUSE = range(5)
# atlas cells: (column, row from the top)
GRAVEL, FAN, TUFTS, DRIFT, SCATTER, MOSS, GRASS, PETALS = [(k % 2, k // 2) for k in range(8)]
LIFT = 0.005
BY_USE = {"yard": (GRAVEL, GRAVEL, FAN, MOSS, GRASS), "garden": (GRASS, GRASS, FAN, MOSS), "vegetable_plot": (FAN, FAN, FAN, GRASS),
          "empty_lot": (GRASS, FAN, FAN, GRAVEL), None: (GRAVEL, FAN, MOSS, FAN, GRASS)}
# height of the heap (m); the profile across it: share of the depth, share of the height. `back` = how far it runs over the border
HEAP = {GRAVEL: 0.030, FAN: 0.035, DRIFT: 0.028, MOSS: 0.014, GRASS: 0.012}
PROFILE = ((0.0, 0.62), (0.22, 1.0), (0.58, 0.42), (1.0, 0.0))
GROUND = ("Streets_Roads_", "Streets_GroundBase", "Streets_Ground_Lots", "Streets_Markings", "Nature_Ground")
PAGE_GAP = 1.3                                       # m between two pieces or strips on the light page: three texels at 2.4 per metre. At 0.6 m a lit piece shone into its neighbour from another street
TREES = ("street_tree", "crape_myrtle", "cherry", "ginkgo", "broadleaf", "weeping_willow")


class Ground:
    """highest upward surface of the ground chunks under a point"""

    def __init__(self):
        wlib.reset_scene()
        self.parts, self.faces = [], []                    # faces: per object, (mean z, plan polygon) of what looks up
        for fn in sorted(os.listdir(wlib.WORLD_DIR)):
            if fn.endswith(".fbx") and fn.startswith(GROUND):
                before = set(bpy.data.objects)
                bpy.ops.import_scene.fbx(filepath=os.path.join(wlib.WORLD_DIR, fn))
                for o in set(bpy.data.objects) - before:
                    if o.type != "MESH":
                        continue
                    co = np.array([o.matrix_world @ v.co for v in o.data.vertices])
                    self.faces.append([(float(co[list(p.vertices), 2].mean()), co[list(p.vertices), :2].tolist()) for p in o.data.polygons if (o.matrix_world.to_3x3() @ p.normal).z > 0.3])
                    names = [q.name if q else "" for q in o.data.materials] or [""]
                    lid = [names[p.material_index].startswith(("IW_Gutter_Lid", "IW_Kerb_Joint")) for p in o.data.polygons]
                    self.parts.append((co[:, 0].min(), co[:, 1].min(), co[:, 0].max(), co[:, 1].max(), "arking" in o.name,
                                       BVHTree.FromPolygons([Vector(c) for c in co], [list(p.vertices) for p in o.data.polygons]), lid))
        wlib.reset_scene()

    def top(self, x, y):
        """(z, on paint, on a gutter lid) or None"""
        best = None
        for x0, y0, x1, y1, paint, t, lid in self.parts:
            if not (x0 <= x <= x1 and y0 <= y <= y1):
                continue
            z = 0.24
            while True:
                loc, nor, at, _ = t.ray_cast(Vector((x, y, z)), Vector((0, 0, -1)), z + 0.12)
                if loc is None or nor.z > 0.3:
                    break
                z = loc.z - 1e-4
            if loc is not None and (best is None or loc.z > best[0]):
                best = (loc.z, paint, lid[at])
        return best


STRIP_TILE, STRIP_REACH, BASE_Z = 0.5, 7.0, -0.08         # m
SLIT_BACK, SLIT_DEEP = 0.27, 1.0                          # a piece over a crack: begins so far behind its middle, is so deep (x width)
FINE = 2                                                  # the strips look for open base plate in cells of RES / 2 (6 cm)


def house_feet():
    """Where the walls of the buildings stand: plan lines (x0, y0, x1, y1) of every face that crosses 0.12 m or 0.6 m above the ground."""
    wlib.reset_scene()
    out = []
    for fn in sorted(os.listdir(wlib.WORLD_DIR)):
        if not fn.endswith(".fbx") or not fn.startswith(("Bldg_", "Cafe_Shell")) or "Backdrop" in fn:
            continue
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=os.path.join(wlib.WORLD_DIR, fn))
        new = list(set(bpy.data.objects) - before)
        for o in new:
            if o.type != "MESH":
                continue
            co = np.array([o.matrix_world @ v.co for v in o.data.vertices])
            for p in o.data.polygons:
                v = co[list(p.vertices)]
                lo, hi = v[:, 2].min(), v[:, 2].max()
                if (lo < 0.10 and hi > 0.14) or (lo < 0.55 and hi > 0.65):
                    i, j = divmod(int(((v[:, None, :2] - v[None, :, :2]) ** 2).sum(-1).argmax()), len(v))
                    out.append((v[i, 0], v[i, 1], v[j, 0], v[j, 1]))
        for o in new:
            bpy.data.objects.remove(o)
    wlib.reset_scene()
    return out


def open_plate(g, cls, core, lay, feet):
    """Where the base plate is the highest ground and can be seen, within STRIP_REACH of a street or a paved lot of the core: cells of RES / FINE.
    Inside the plan of a house that is every place one can look into from outside: under a balcony, before a door that stands back, between the
    columns of a ground floor (C4D-9, FR-574). -> (cells, those of them inside a plan)"""
    nz, nx = cls.shape
    fz, fx, res = nz * FINE, nx * FINE, RES / FINE

    def grid(mode, draw):
        im = Image.new(mode, (fx, fz), 0)
        d = ImageDraw.Draw(im)
        draw(d, lambda x, y: ((x - X0) / res - 0.5, (y - Z0) / res - 0.5))
        return np.asarray(im)

    def big(a):
        return a.repeat(FINE, 0).repeat(FINE, 1)
    faces = []
    for o in g.faces:
        faces += o
    faces.sort(key=lambda f: f[0])

    def draw_top(d, at):                                 # 1 + (z + 1) in 0.1 mm of the highest upward face
        for z, pts in faces:
            d.polygon([at(x, y) for x, y in pts], fill=int(round((z + 1.0) * 10000)) + 1)
    base = np.abs(grid("I", draw_top).astype(np.int32) - 1 - int(round((1.0 + BASE_Z) * 10000))) < 30
    mound = grid("L", lambda d, at: d.polygon([at(x, y) for x, y in lay["mound"]["outline"]], fill=1)) > 0
    walls = grid("L", lambda d, at: [d.line([at(a, b), at(c, e)], fill=1) for a, b, c, e in feet]) > 0
    house = big(cls == HOUSE)
    street_d = ndi.distance_transform_edt((cls != ROAD) & (cls != PAVE) & (cls != LOT)) * RES
    near = big(core & (street_d < STRIP_REACH)) & ~mound
    # what can be seen of the ground inside a plan: walk in from outside through every gap wider than 0.5 m
    shut = int(round(0.25 / res))                       # cells
    ways, _ = ndi.label(big(core) & (~house | ~ndi.binary_dilation(walls, iterations=shut)))
    out = np.unique(ways[~house])
    into = ndi.binary_dilation(np.isin(ways, out[out > 0]), iterations=shut, mask=~walls) & house
    return base & near & (into | ~big((cls == HOUSE) | (cls == ROAD))), into


def strips(g, cls, core, lay, feet):
    """Mesh of tiles over the open base plate. The tiles reach under the neighbours, which all lie higher, so their outline is never seen. A tile lies
    wherever the plate shows in as much as one cell of 6 cm: where tiles with little open ground were left out, black teeth and wedges of the plate
    stood along walls and pavements (C4D-9, C4G-6)."""
    open_, into = open_plate(g, cls, core, lay, feet)
    (fz, fx), res = open_.shape, RES / FINE
    seen = ndi.binary_dilation(open_, np.ones((3, 3), bool))       # one cell under the neighbours: a wall or a kerb is a cell wide in this raster
    k = int(STRIP_TILE / res)

    def count(a):
        return a[:fz // k * k, :fx // k * k].reshape(fz // k, k, fx // k, k).sum((1, 3))
    want = count(seen) > 0
    m, tiles, left = S.MB(), int(want.sum()), want.copy()
    for j in range(want.shape[0]):                       # greedy rectangles, at most one 60 m cell wide or deep
        for i in range(want.shape[1]):
            if not left[j, i]:
                continue
            w = 1
            while i + w < want.shape[1] and left[j, i + w] and w < 16:
                w += 1
            h = 1
            while j + h < want.shape[0] and left[j + h, i:i + w].all() and h < 16:
                h += 1
            left[j:j + h, i:i + w] = False
            x, y, z = X0 + i * STRIP_TILE, Z0 + j * STRIP_TILE, BASE_Z + 0.004
            x1, y1 = x + w * STRIP_TILE, y + h * STRIP_TILE
            m.face([(x, y, z), (x1, y, z), (x1, y1, z), (x, y1, z)], "IW_Ground_Base", None)
    wlib.log("strips:", int(open_.sum() * res * res), "m2 of base plate in sight,", int((open_ & into).sum() * res * res), "of them inside the plan of a house,", tiles, "tiles,",
             len(m.bm.faces), "faces")
    return m


def slits(m, g, cls, core, lay, feet, route_d, free, stats):
    """Cracks a hand wide between two grounds (yard and gravel strip, kerb and plot) show the base plate 10 cm further down. The strip that closes them
    (FR-230) lies mostly under its neighbours, so its light texel, 0.4 m wide, is black: a black wedge on lit ground (C5A-2, FR-616). Near the walk
    routes washed-in soil fills them."""
    open_, into = open_plate(g, cls, core, lay, feet)
    res = RES / FINE
    y, x = np.mgrid[-3:4, -3:4]
    thin = open_ & ~into & ~ndi.binary_opening(open_, x * x + y * y <= 9.5) & (route_d < 12).repeat(FINE, 0).repeat(FINE, 1)
    lab, _ = ndi.label(thin, np.ones((3, 3)))
    size = np.bincount(lab.ravel())
    for k, box in enumerate(ndi.find_objects(lab), 1):
        if size[k] * res * res < 0.1:
            continue
        js, is_ = np.nonzero(lab[box] == k)
        q = np.column_stack([X0 + (is_ + box[1].start + 0.5) * res, Z0 + (js + box[0].start + 0.5) * res])
        left = np.ones(len(q), bool)
        while left.any():                                # a stretch at a time, along the crack
            at = q[np.argmax(left)]
            near = left & (np.hypot(*(q - at).T) < 0.8)
            left &= ~near
            part = q[near]
            if len(part) < 12:                           # under 5 dm2
                continue
            c = part.mean(0)
            t = np.linalg.svd(part - c, full_matrices=False)[2][0]
            s, w = (part - c) @ t, (part - c) @ np.array((-t[1], t[0]))
            c, long, wide = c + t * (s.max() + s.min()) / 2 + np.array((-t[1], t[0])) * (w.max() + w.min()) / 2, np.ptp(s), np.ptp(w) + 0.34
            if wide > 0.9 or not free(Vector(c), 0.3):    # a corner: its other arm gets a piece of its own
                continue
            for turn in (1, -1):                         # two pieces, their thick edges meet over the crack: further out the pictures are full of holes
                side = Vector((-t[1], t[0])) * turn
                if any(drape(m, g, Vector(c) - side * wide * SLIT_BACK, Vector(t), side, n, wide * SLIT_DEEP, FAN, turn > 0, stats, back=True)
                       for n in (long * 1.35 + 0.15, long + 0.2)):      # the ends of the picture are empty; the short one where the long one meets a kerb
                    stats["slits"] = stats.get("slits", 0) + 1


def drape(m, g, c, along, away, length, depth, cell, flip, stats, back=False):
    """one piece: `c` middle of its thick edge, `along` the border, `away` from where the stuff comes. Shallower where it would lie on paint or
    over a kerb. back: nothing stands behind it (no wall, no kerb), so the heap falls off on that side as well."""
    for k in (1.0, 0.6, 0.36):
        why = _drape(m, g, c, along, away, length, depth * k, cell, flip, stats, back)
        if why is None:
            return True
    stats[why] = stats.get(why, 0) + 1
    return False


def _drape(m, g, c, along, away, length, depth, cell, flip, stats, back):
    nu, nv = 3, 3
    ku, kv = 9, 6
    dense = {}
    paint = 0
    for i in range(ku + 1):
        for j in range(kv + 1):
            p = c + along * (i / ku - 0.5) * length + away * (j / kv) * depth
            h = g.top(p.x, p.y)
            if h is None:
                return "no ground"
            dense[i / ku, j / kv] = h[0]
            paint += h[1]
    if paint > 0.15 * len(dense):
        return "on paint"
    cu, cv = [a / nu for a in range(nu + 1)], [q[0] for q in PROFILE]

    def at(u, v):                                      # weights of the four grid points round (u, v)
        a = min(int(u * nu + 1e-6), nu - 1)
        b = max(k for k in range(nv) if cv[k] <= v + 1e-6)
        fu, fv = u * nu - a, (v - cv[b]) / (cv[b + 1] - cv[b])
        return {(a, b): (1 - fu) * (1 - fv), (a + 1, b): fu * (1 - fv), (a, b + 1): (1 - fu) * fv, (a + 1, b + 1): fu * fv}

    def near(u, v):
        return dense[round(u * ku) / ku, round(v * kv) / kv]
    z = {(a, b): near(cu[a], cv[b]) for a in range(nu + 1) for b in range(nv + 1)}
    for _ in range(3):                                 # lift the grid where a lid or a kerb would stand through
        for (u, v), h in dense.items():
            w = at(u, v)
            lack = h - sum(z[k] * q for k, q in w.items())
            if lack > 0.0015:
                t = sum(q * q for q in w.values())
                for k, q in w.items():
                    z[k] += lack * q / t
    if max(z.values()) - min(z.values()) > 0.11:       # over a whole kerb: it would hang in the air
        return "step"
    r = random.Random("heap:%.2f:%.2f" % (c.x, c.y))
    top = HEAP.get(cell, 0.0) * r.uniform(0.7, 1.15) * min(1.0, depth / 0.30)
    hill = [0.12, r.uniform(0.75, 1.1), r.uniform(0.75, 1.1), 0.12]

    def P(a, b):
        p = c + along * (cu[a] - 0.5) * length + away * cv[b] * depth
        return (p.x, p.y, z[a, b] + LIFT + top * hill[a] * PROFILE[b][1])

    def UV(a, b):
        u = cu[a]
        return ((cell[0] + (1 - u if flip else u)) / 2, 1 - (cell[1] + 1 - cv[b]) / 4)

    grid = {}                                          # one vertex per place: the light runs over the heap without facets

    def face(pts, uv):
        e = Vector(pts[1]) - Vector(pts[0])
        f = Vector(pts[3]) - Vector(pts[0])
        if e.cross(f).z < 0:
            pts, uv = pts[::-1], uv[::-1]
        for q in pts:
            if q not in grid:
                grid[q] = m.bm.verts.new(q)
        m.face(None, MAT, uv, smooth=True, verts=[grid[q] for q in pts])
    for a in range(nu):
        for b in range(nv):
            q = [(a, b), (a + 1, b), (a + 1, b + 1), (a, b + 1)]
            face([P(*k) for k in q], [UV(*k) for k in q])
    if back and top > 0.006:                           # the side towards the soft ground, down to the surface under it
        for a in range(nu):
            q0, q1 = P(a, 0), P(a + 1, 0)
            lo = []
            for q in (q0, q1):
                p = Vector((q[0], q[1])) - away * 0.09
                h = g.top(p.x, p.y)
                lo.append((p.x, p.y, min(q[2], (h[0] if h else q[2] - top) + 0.001)))
            (ua, va), (ub, _) = UV(a, 0), UV(a + 1, 0)
            va += 0.012
            face([q0, q1, lo[1], lo[0]], [(ua, va), (ub, va), (ub, va + 0.03), (ua, va + 0.03)])
    if cell == GRASS or (cell in (MOSS, FAN) and r.random() < 0.35):
        for _ in range(r.randint(2, 5) if cell == GRASS else 1):
            tuft(m, g, c + along * r.uniform(-0.36, 0.36) * length + away * (0.03 + 0.45 * r.random() ** 2 * depth), r)
            stats["tufts"] = stats.get("tufts", 0) + 1
    stats["pieces"] = stats.get("pieces", 0) + 1
    return None


def tuft(m, g, p, r):
    """two crossed cards, seen from both sides (8 triangles)"""
    h = g.top(p.x, p.y)
    if h is None or h[1] or h[2]:                                      # not on paint, not on a gutter lid (FR-452)
        return
    hgt, k, t0 = r.uniform(0.06, 0.16), r.randrange(4), r.uniform(0, math.pi)
    w = hgt * 1.25
    for t in (t0, t0 + r.uniform(1.2, 1.9)):
        d, lean = Vector((math.cos(t), math.sin(t))) * (w / 2), Vector((r.uniform(-0.25, 0.25), r.uniform(-0.25, 0.25))) * hgt
        a, b = p - d, p + d
        q = [(a.x, a.y, h[0]), (b.x, b.y, h[0]), (b.x + lean.x, b.y + lean.y, h[0] + hgt), (a.x + lean.x, a.y + lean.y, h[0] + hgt)]
        u0, v0 = (TUFTS[0] + k / 4) / 2, 1 - (TUFTS[1] + 1) / 4
        uv = [(u0 + 0.002, v0 + 0.001), (u0 + 0.123, v0 + 0.001), (u0 + 0.123, v0 + 0.245), (u0 + 0.002, v0 + 0.245)]
        m.face(q, MAT, uv)
        m.face(q[::-1], MAT, uv[::-1])


def is_tuft(uv):
    """Corner rows of the first UV layer (n x 2) that lie in the cell of the upright tufts."""
    return (uv[:, 0] < 0.5) & (uv[:, 1] > 1 - (TUFTS[1] + 1) / 4) & (uv[:, 1] < 1 - TUFTS[1] / 4)


def light_from_ground(ob):
    """The tufts take the light of the ground they stand on (C5B-2, FR-637): shading normal straight up on every corner of theirs. With the normal of the
    card the side that looks away from the lamp got a quarter of the light beside it and stood as a black scrap on lit pavement."""
    me = ob.data
    n = len(me.loops)
    uv, nor = np.empty(n * 2, np.float32), np.empty(n * 3, np.float32)
    me.uv_layers[0].data.foreach_get("uv", uv)
    me.corner_normals.foreach_get("vector", nor)
    nor = nor.reshape(-1, 3)
    nor[is_tuft(uv.reshape(-1, 2))] = (0.0, 0.0, 1.0)
    at = me.attributes.get("custom_normal") or me.attributes.new("custom_normal", "FLOAT_VECTOR", "CORNER")
    at.data.foreach_set("vector", nor.ravel())


# The station plaza (critic of round 3, point 7; FR-455): what lies there lies in three places, against something, and the slabs between them stay bare.
# (foot of the thing, direction the wind has pushed the leaves in (heading), half width of the drift, how far single ones are scattered back up the wind)
PLAZA = (((352.75, 18.25), 325.0, 0.8, 2.6), ((354.0, 16.75), 145.0, 0.8, 2.2),        # the two benches back to back under the park lamp
         ((368.2, 18.4), 55.0, 0.9, 3.4),                                              # bench before the trees at the museum side
         ((341.15, 6.75), 322.0, 1.3, 3.2))                                            # the flower ring of the willow, side of the way
GUM = ((352.2, 19.6, 1.3, 22), (354.6, 15.4, 1.2, 16), (366.9, 17.4, 1.0, 14), (343.2, 6.2, 1.2, 12))      # x, y, spread, number: trodden gum before the benches and beside the way


def plaza(m, g, free, stats):
    r = random.Random("edges:plaza")
    for (x, y), wind, half, back in PLAZA:
        w = Vector((math.sin(math.radians(wind)), math.cos(math.radians(wind))))
        t = Vector((-w.y, w.x))
        c = Vector((x, y))
        for k in (-0.55, 0.5):
            stats["plaza"] = stats.get("plaza", 0) + drape(m, g, c + t * half * k, t, -w, r.uniform(0.9, 1.2) * half, r.uniform(0.34, 0.5), DRIFT, r.random() < 0.5, stats)
        for k in range(5):
            f = (k + r.random()) / 5
            p = c - w * (0.7 + back * f) + t * half * r.uniform(-1.1, 1.1) * (1 + 0.6 * f)
            if free(p, 0.55):
                a = r.uniform(0, 6.28)
                u = Vector((math.cos(a), math.sin(a)))
                stats["plaza"] = stats.get("plaza", 0) + drape(m, g, p, u, Vector((-u.y, u.x)), r.uniform(0.8, 1.1), r.uniform(0.40, 0.56), SCATTER, r.random() < 0.5, stats)
    for x, y, spread, n in GUM:
        for _ in range(n):
            p = Vector((x + r.gauss(0, spread * 0.55), y + r.gauss(0, spread * 0.55)))
            h = g.top(p.x, p.y)
            if h is None or h[1] or h[2]:
                continue
            q, a, e = r.uniform(0.008, 0.018), r.uniform(0, 6.28), r.uniform(0.7, 1.0)
            m.face([(p.x + math.cos(a + 1.2566 * k) * q, p.y + math.sin(a + 1.2566 * k) * q * e, h[0] + LIFT) for k in range(5)], "IW_Road_CrackSeal", None)
            stats["gum"] = stats.get("gum", 0) + 1


# FR-561 (C4C, C4A, C4F "better"): from the eye the first 8 m of the plaza were bare slabs. The leaves of the zelkovas lie where water and wind leave them:
# along the slot drain down the middle and along the western border, at the edge of a crown, and in one blown crescent before the benches on the museum side.
# Two layers deep, and wider than the dark granite beside the slot: on the granite alone nobody sees them.
# (foot, heading of the line they lie along, heading they were blown from, lengths of the line in m, single ones up the wind)
FRONT = (((338.5, 3.13), 55.0, 145.0, 3.4, 3), ((341.9, 5.51), 55.0, 325.0, 0.9, 1), ((350.2, 11.33), 55.0, 145.0, 2.6, 3), ((353.9, 13.92), 55.0, 325.0, 0.9, 1),
         ((357.5, 16.44), 55.0, 145.0, 3.4, 3), ((362.6, 20.02), 55.0, 325.0, 1.7, 2),                      # the slot drain
         ((325.9, 7.10), 145.0, 55.0, 2.5, 2), ((328.0, 4.10), 145.0, 55.0, 0.9, 1),                        # western border, before the hall
         ((337.2, -1.70), 100.0, 190.0, 2.5, 3),                                                            # edge of the crown of v_street_tree_001
         ((359.95, 12.35), 55.0, 325.0, 1.7, 2))                                                            # foot of the notice board
CRESCENT = ((362.5, 15.5), 100.0, 0.95)                # middle, heading of the wind, radius


def plaza_front(m, g, free, stats):
    r = random.Random("edges:plaza front")
    way = lambda deg: Vector((math.sin(math.radians(deg)), math.cos(math.radians(deg))))
    n0 = stats.get("pieces", 0)

    def lay_down(p, u, away, length, depth, cell, layer=0):
        m.bm.verts.ensure_lookup_table()
        v0 = len(m.bm.verts)
        drape(m, g, p, u, away, length, depth, cell, r.random() < 0.5, stats)
        m.bm.verts.ensure_lookup_table()
        for k in range(v0, len(m.bm.verts)):           # the second layer 5 mm over the first: no two sheets in one plane
            m.bm.verts[k].co.z += 0.005 * layer

    def single(p, gap):
        if free(p, gap):
            u = way(r.uniform(0, 360))
            lay_down(p, u, Vector((-u.y, u.x)), r.uniform(0.8, 1.1), r.uniform(0.40, 0.56), SCATTER)
    for (x, y), line, wind, run, loose in FRONT:
        c, t, w = Vector((x, y)), way(line), way(wind)
        n = max(1, round(run / 0.85))
        for k in range(n):
            u = (k + 0.5) / n - 0.5
            lay_down(c + t * u * run + w * r.uniform(0.0, 0.05), t, w, r.uniform(1.0, 1.2), r.uniform(0.42, 0.62), DRIFT)
            if n > 1 and abs(u) < 0.45:                # deeper in the middle, thin towards the ends
                lay_down(c + t * (u * 0.8 * run + r.uniform(-0.15, 0.15)) + w * r.uniform(0.10, 0.24), t, w, r.uniform(0.9, 1.15), r.uniform(0.40, 0.56), DRIFT, 1)
        for k in range(loose):
            single(c + t * r.uniform(-0.6, 0.6) * (run + 0.8) + w * r.uniform(0.75, 1.9), 0.5)
    (x, y), wind, rad = CRESCENT
    c, w = Vector((x, y)), way(wind)
    for a, q, run in ((-64.0, 0.85, 0.80), (-14.0, 1.05, 1.10), (30.0, 0.80, 0.90)):          # open to the wind, thicker on one side
        d = way(wind + a)
        lay_down(c + d * rad * q, Vector((-d.y, d.x)), -d, run, r.uniform(0.40, 0.55), DRIFT)
        if a != 30.0:
            lay_down(c + d * rad * (q - 0.12), Vector((-d.y, d.x)), -d, 0.85 * run, r.uniform(0.36, 0.5), DRIFT, 1)
    for k in range(4):
        single(c - w * r.uniform(-0.2, 1.7) + Vector((-w.y, w.x)) * r.uniform(-0.9, 0.9), 0.45)
    stats["plaza front"] = stats.get("pieces", 0) - n0


def plan():
    """layout, kind of ground per cell, cells inside the walkable town"""
    lay = wlib.load_layout()
    cls = np.round(np.asarray(Image.open(MASK).convert("L"))[::-1] / 60.0).astype(np.uint8)
    im = Image.new("L", (cls.shape[1], cls.shape[0]), 0)
    ImageDraw.Draw(im).polygon([((q[0] - X0) / RES - 0.5, (q[1] - Z0) / RES - 0.5) for q in lay["boundaries"][0]["polyline"]], fill=1)
    return lay, cls, np.asarray(im, bool)


def check_light(objs):
    """Faults of the light on the pieces and strips: corners of tufts whose shading normal is not up (C5B-2), and pieces of different places that lie so close on the
    light page that one shines into the other (C5A-3, C6A-1): two points on outlines less than 1.2 m apart on the page must be neighbours in the town as well."""
    dark, near = 0, []
    for ob in objs:
        me = ob.data
        n, nf = len(me.loops), len(me.polygons)
        uv, page, nor = np.empty(n * 2, np.float32), np.empty(n * 2, np.float32), np.empty(n * 3, np.float32)
        me.uv_layers[ground_uv2.LAYER].data.foreach_get("uv", page)
        if ob.name.startswith("Streets_Edges"):
            me.uv_layers[0].data.foreach_get("uv", uv)
            me.corner_normals.foreach_get("vector", nor)
            up = nor.reshape(-1, 3) @ np.array(ob.matrix_world.to_3x3().normalized())[2]
            dark += int((up[is_tuft(uv.reshape(-1, 2))] < 0.99).sum())
        page, edge, scale = page.reshape(-1, 2), [], []
        for p in me.polygons:                                          # its sides: page and town at both ends
            k = list(p.loop_indices)
            q = np.column_stack([page[k], [(ob.matrix_world @ me.vertices[v].co)[:2] for v in p.vertices]])
            e = np.roll(q, -1, 0) - q
            edge.append(np.column_stack([q, e]))
            on_page = np.abs(e[0, 0] * e[1, 1] - e[0, 1] * e[1, 0])
            if on_page > 2e-9:
                scale.append(np.abs(e[0, 2] * e[1, 3] - e[0, 3] * e[1, 2]) / on_page)
        if not scale:
            continue
        metre = math.sqrt(np.median(scale))                            # of one page
        edge = np.concatenate(edge)
        edge[:, [0, 1, 4, 5]] *= metre
        k = np.maximum(1, np.ceil(np.hypot(edge[:, 4], edge[:, 5]) / 0.4).astype(int))      # a point every 0.4 m
        at = np.repeat(np.arange(len(edge)), k)
        t = (np.arange(len(at)) - np.repeat(np.cumsum(k) - k, k)) / k[at]
        pts = edge[at, :4] + edge[at, 4:] * t[:, None]
        _, one = np.unique(np.round(pts, 2), axis=0, return_index=True)
        pts = pts[one]
        ij = cKDTree(pts[:, :2]).query_pairs(1.2, output_type="ndarray")
        far = np.hypot(*(pts[ij[:, 0], 2:] - pts[ij[:, 1], 2:]).T) > 2.5
        near += [(ob.name, *pts[i, 2:]) for i in np.unique(ij[far])]
    places = sorted({(a, round(x), round(y)) for a, x, y in near})
    wlib.log("light of the pieces and strips: %d corners of tufts turned away from the sky; %d places too close to another one on the light page (strips %d)" % (
        dark, len(places), sum("strip" in q[0] for q in places)), places[:4])
    return dark > 0 or len(places) > 0


def check():
    """The finished chunk leaves no base plate in sight (its light has one texel per 7 m: it shows as a black hole), and the pieces take the light of the
    ground they lie on. Exit code 1 with the places."""
    lay, cls, core = plan()
    open_, _ = open_plate(Ground(), cls, core, lay, house_feet())
    wlib.reset_scene()
    bpy.ops.import_scene.fbx(filepath=os.path.join(wlib.WORLD_DIR, "Streets_Edges.fbx"))
    res = RES / FINE
    im = Image.new("L", (open_.shape[1], open_.shape[0]), 0)
    d = ImageDraw.Draw(im)
    for o in bpy.data.objects:
        if o.type == "MESH" and o.name.startswith("Streets_Ground_Lots_strip"):
            co = [o.matrix_world @ v.co for v in o.data.vertices]
            for p in o.data.polygons:
                d.polygon([((co[k].x - X0) / res - 0.5, (co[k].y - Z0) / res - 0.5) for k in p.vertices], fill=1)
    lab, n = ndi.label(open_ & (np.asarray(im) == 0))
    size = np.bincount(lab.ravel())[1:] * res * res
    worst = [(X0 + c[1] * res, Z0 + c[0] * res, size[k]) for k in np.argsort(-size)[:5] for c in [ndi.center_of_mass(lab == k + 1)]]
    wlib.log("ground closed: %.2f m2 of base plate in sight without a tile, %d places" % (size.sum(), n), "".join("; %.1f, %.1f: %.2f m2" % w for w in worst))
    bad = check_light([o for o in bpy.data.objects if o.type == "MESH"])
    return 1 if size.sum() > 0.05 or bad else 0


def build(out_dir=None):
    lay, cls, core = plan()
    nz, nx = cls.shape
    rng = random.Random("streets:edges")

    def px(p):
        return (p[0] - X0) / RES - 0.5, (p[1] - Z0) / RES - 0.5

    def raster(draw):
        im = Image.new("L", (nx, nz), 0)
        draw(ImageDraw.Draw(im))
        return np.asarray(im, bool)
    walls = raster(lambda d: [d.line([px(q) for q in w["polyline"]], fill=1, width=2) for w in lay["walls"] if w["kind"] not in ("chainlink", "guardrail")])
    wall_d = ndi.distance_transform_edt(~walls) * RES
    route = raster(lambda d: [d.line([px(q) for q in lay[k]], fill=1, width=2) for k in ("walk_route", "walk_route_2")])
    route_d = ndi.distance_transform_edt(~route) * RES
    use = np.zeros(cls.shape, np.uint8)
    names = [None, "yard", "garden", "vegetable_plot", "empty_lot"]
    im = Image.new("L", (nx, nz), 0)
    d = ImageDraw.Draw(im)
    for lot in lay["lots"]:
        if lot["use"] in names:
            d.polygon([px(q) for q in lot["outline"]], fill=names.index(lot["use"]))
    use = np.asarray(im)

    g, feet = Ground(), house_feet()                      # both clear the scene: before the first piece is made
    m = S.MB()
    stats = {}
    taken = {}

    def free(p, gap):
        i, j = int(p.x // 1.5), int(p.y // 1.5)
        if any((p - q).length < gap for a in (-1, 0, 1) for b in (-1, 0, 1) for q in taken.get((i + a, j + b), ())):
            return False
        taken.setdefault((i, j), []).append(p)
        return True

    def pts_of(mask):
        js, is_ = np.nonzero(mask)
        k = np.random.default_rng(len(js)).permutation(len(js))
        return [(int(js[q]), int(is_[q])) for q in k]

    # ---- 1. borders of soft with hard ground
    soft, hard = cls == SOIL, (cls == ROAD) | (cls == PAVE) | (cls == LOT)
    slope = ndi.gaussian_filter(soft.astype(np.float32), 3.0)
    gz, gx = np.gradient(slope)
    border = hard & ndi.binary_dilation(soft) & core & (wall_d > 0.30) & (route_d < 60) & (ndi.distance_transform_edt(cls != HOUSE) * RES > 0.35)
    stats["border m"] = int(border.sum() * RES)
    for j, i in pts_of(border):
        v = Vector((-gx[j, i], -gz[j, i]))
        if v.length < 1e-3:
            continue
        away = v.normalized()
        p = Vector((X0 + (i + 0.5) * RES, Z0 + (j + 0.5) * RES))
        if not free(p, 1.05):
            continue
        if rng.random() > 0.80:
            continue
        q = p - away * 0.4
        jj, ii = int((q.y - Z0) / RES), int((q.x - X0) / RES)
        cell = rng.choice(BY_USE[names[use[jj, ii]] if 0 <= jj < nz and 0 <= ii < nx else None])
        length, depth = rng.uniform(0.85, 1.35), rng.uniform(0.28, 0.62)
        if cell in (MOSS,):
            depth *= 0.6
        t = Vector((-away.y, away.x))
        drape(m, g, p - away * rng.uniform(0.03, 0.10), t, away, length, depth, cell, rng.random() < 0.5, stats, back=True)
    n1 = stats.get("pieces", 0)

    # ---- 2. the feet of the block walls
    firm = hard | ndi.binary_dilation(hard, iterations=3)
    for w in lay["walls"]:
        if w["kind"] in ("chainlink", "guardrail"):
            continue
        for a, b in zip(w["polyline"][:-1], w["polyline"][1:]):
            a, b = Vector(a[:2]), Vector(b[:2])
            L = (b - a).length
            if L < 1.2:
                continue
            t = (b - a) / L
            half = float(w.get("thickness", 0.12)) / 2
            r = random.Random("feet:%.2f:%.2f" % (a.x, a.y))
            s = r.uniform(0.5, 1.4)
            while s < L - 0.5:
                p = a + t * s
                s += r.uniform(0.95, 2.6)
                for sd in (1, -1):
                    n = Vector((-t.y, t.x)) * sd
                    q = p + n * 0.40
                    i, j = int((q.x - X0) / RES), int((q.y - Z0) / RES)
                    if not (0 <= i < nx and 0 <= j < nz and firm[j, i] and core[j, i]) or route_d[j, i] > 14:
                        continue
                    if not free(p + n * 0.1, 0.9):
                        stats["feet full"] = stats.get("feet full", 0) + 1
                        continue
                    cell = r.choice((MOSS, GRAVEL, GRASS, FAN, MOSS, FAN))
                    if drape(m, g, p + n * (half - 0.01), t, n, r.uniform(0.8, 1.3), r.uniform(0.16, 0.34), cell, r.random() < 0.5, stats):
                        stats["feet"] = stats.get("feet", 0) + 1
    n1 = stats.get("pieces", 0)

    # ---- 3. leaves: a drift in the gutter beside a tree, single ones under it; petals round the crape myrtles
    road = cls == ROAD
    rs = ndi.gaussian_filter((~road).astype(np.float32), 3.0)
    ez, ex = np.gradient(rs)
    kerb = pts_of(road & ndi.binary_dilation(~road) & core)
    kerb_xy = np.array([(X0 + (i + 0.5) * RES, Z0 + (j + 0.5) * RES) for j, i in kerb])
    for v in lay["vegetation"]:
        if v["kind"] not in TREES:
            continue
        c = Vector(v["pos"][:2])
        ci, cj = int((c.x - X0) / RES), int((c.y - Z0) / RES)
        if not (0 <= ci < nx and 0 <= cj < nz and core[cj, ci]) or route_d[cj, ci] > 45:
            continue
        r = random.Random("edges:" + v["id"])
        rad = max(1.0, float(v.get("radius", 1.4)))
        if v["kind"] != "crape_myrtle":
            near = np.nonzero(np.hypot(kerb_xy[:, 0] - c.x, kerb_xy[:, 1] - c.y) < rad + 2.6)[0]
            got = 0
            for k in near:
                j, i = kerb[k]
                w = Vector((-ex[j, i], -ez[j, i]))
                p = Vector(kerb_xy[k])
                if w.length < 1e-3 or got >= 4 or not free(p, 1.0):
                    continue
                away = w.normalized()
                got += drape(m, g, p + away * 0.02, Vector((-away.y, away.x)), away, r.uniform(0.95, 1.3), r.uniform(0.28, 0.45), DRIFT, r.random() < 0.5, stats)
        for k in range(9 if v["kind"] == "crape_myrtle" else 4):
            a, q = r.uniform(0, 2 * math.pi), math.sqrt(r.uniform(0.05, 1.0)) * (2.0 if v["kind"] == "crape_myrtle" else rad + 0.8)
            p = c + Vector((math.cos(a), math.sin(a))) * q
            i, j = int((p.x - X0) / RES), int((p.y - Z0) / RES)
            if cls[j, i] == HOUSE or not free(p, 0.62):
                continue
            t = Vector((math.cos(a + 1.3), math.sin(a + 1.3)))
            drape(m, g, p, t, Vector((-t.y, t.x)), 1.1, 0.56, PETALS if v["kind"] == "crape_myrtle" else SCATTER, r.random() < 0.5, stats)
    plaza(m, g, free, stats)
    plaza_front(m, g, free, stats)
    slits(m, g, cls, core, lay, feet, route_d, free, stats)
    wlib.log("edges:", n1, "pieces on borders and wall feet,", stats.get("pieces", 0) - n1, "leaves and petals;", stats)

    S.clear_objects()
    winding.check_bm("Streets_Edges", m.bm, m.mats)
    ob = m.to_object("Streets_Edges_decal")
    cells = wlib.split_cells(ob)
    for o in cells:
        light_from_ground(o)
    objs = ground_uv2.add(cells, gap=PAGE_GAP) + ground_uv2.add(wlib.split_cells(strips(g, cls, core, lay, feet).to_object("Streets_Ground_Lots_strip_decal")), 8.0, gap=PAGE_GAP)
    path = os.path.join(out_dir or wlib.WORLD_DIR, "Streets_Edges.fbx")
    tris = S.export(objs, path)
    wlib.log("chunk Streets_Edges", tris, "tris,", len(objs), "objects")
    return tris


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(check())
    build()
