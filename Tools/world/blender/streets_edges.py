"""streets_edges.py - Streets_Edges.fbx: soil, gravel, moss, grass, leaves and petals that lie over the borders of the ground (graphics loop r1,
GR-9 / GR-11; DECISIONS FR-185), so that asphalt, paving and yards do not meet in ruler lines. Flat cut-out pieces of the atlas
TownGround_EdgeAtlas (Tools/world/textures/town_edges.py), draped 5 mm over the highest surface under them. One material, one mesh per 60 m cell,
no collider, no shadow (object name "..._decal").
  1 borders  60 % of the borders of soft with hard ground
  2 feet     what collects at the foot of block walls on the road side
  3 leaves   drifts in the gutter beside trees, single leaves under them, petals round the crape myrtles
  4 strips   (graphics loop r1, integration; FR-230) where the base plate shows between pavement and house, beside a car park or behind a kerb:
             tiles of its own material 4 mm above it, so that the shop light has texels to fall on. The plate itself has one texel per 7 m.

Where: the borders come from Tools/world/textures/town_ground_mask.png (town_wear.py), i.e. the same plan the painted wear map is drawn from.
Never on road paint, never through a block wall, not under a building. Heights come from the finished chunks, so run it after
streets_build.py, nature_build.py and buildings.py:
    nice /home/user/bpyvenv/bin/python Tools/world/blender/streets_edges.py          (about a minute)"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import streets_lib as S  # noqa: E402
import wlib  # noqa: E402
import ground_uv2  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402
from scipy import ndimage as ndi  # noqa: E402

MAT = "IW_Ground_Edges"
X0, Z0, RES = -90.0, -95.0, 0.125                    # as town_wear.py
MASK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "textures", "town_ground_mask.png")
SOIL, ROAD, PAVE, LOT, HOUSE = range(5)
# atlas cells: (column, row from the top)
GRAVEL, FAN, STONY, DRIFT, SCATTER, MOSS, GRASS, PETALS = [(k % 2, k // 2) for k in range(8)]
LIFT = 0.005
BY_USE = {"yard": (GRAVEL, GRAVEL, STONY, MOSS, GRASS), "garden": (GRASS, GRASS, FAN, MOSS), "vegetable_plot": (FAN, FAN, STONY, GRASS),
          "empty_lot": (GRASS, STONY, FAN, GRAVEL), None: (GRAVEL, STONY, MOSS, FAN, GRASS)}
GROUND = ("Streets_Roads_", "Streets_GroundBase", "Streets_Ground_Lots", "Streets_Markings", "Nature_Ground")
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
                    self.parts.append((co[:, 0].min(), co[:, 1].min(), co[:, 0].max(), co[:, 1].max(), "arking" in o.name,
                                       BVHTree.FromPolygons([Vector(c) for c in co], [list(p.vertices) for p in o.data.polygons])))
        wlib.reset_scene()

    def top(self, x, y):
        """(z, on paint) or None"""
        best = None
        for x0, y0, x1, y1, paint, t in self.parts:
            if not (x0 <= x <= x1 and y0 <= y <= y1):
                continue
            z = 0.24
            while True:
                loc, nor, _, _ = t.ray_cast(Vector((x, y, z)), Vector((0, 0, -1)), z + 0.12)
                if loc is None or nor.z > 0.3:
                    break
                z = loc.z - 1e-4
            if loc is not None and (best is None or loc.z > best[0]):
                best = (loc.z, paint)
        return best


STRIP_TILE, STRIP_REACH, BASE_Z = 0.5, 7.0, -0.08         # m


def strips(g, cls, core, lay):
    """Mesh of tiles over every place within STRIP_REACH of a street or a paved lot of the core where the base plate is the highest ground. The tiles
    reach under the neighbours, which all lie higher, so their outline is never seen."""
    nz, nx = cls.shape
    top = Image.new("I", (nx, nz), 0)                    # 1 + (z + 1) in 0.1 mm of the highest upward face
    d = ImageDraw.Draw(top)
    faces = []
    for o in g.faces:
        faces += o
    faces.sort(key=lambda f: f[0])
    for z, pts in faces:
        d.polygon([((x - X0) / RES - 0.5, (y - Z0) / RES - 0.5) for x, y in pts], fill=int(round((z + 1.0) * 10000)) + 1)
    base = np.abs(np.asarray(top).astype(np.float64) / 10000 - 1.0 - BASE_Z) < 0.003
    mound = Image.new("L", (nx, nz), 0)
    ImageDraw.Draw(mound).polygon([((x - X0) / RES - 0.5, (y - Z0) / RES - 0.5) for x, y in lay["mound"]["outline"]], fill=1)
    street_d = ndi.distance_transform_edt((cls != ROAD) & (cls != PAVE) & (cls != LOT)) * RES
    open_ = base & (cls != HOUSE) & (cls != ROAD) & (np.asarray(mound) == 0) & core & (street_d < STRIP_REACH)
    k = int(STRIP_TILE / RES)
    n = open_[:nz // k * k, :nx // k * k].reshape(nz // k, k, nx // k, k).sum((1, 3))
    want = n >= 2                                        # 0.03 m2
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
    wlib.log("strips:", int(open_.sum() * RES * RES), "m2 of base plate in sight,", tiles, "tiles,", len(m.bm.faces), "faces")
    return m


def drape(m, g, c, along, away, length, depth, cell, flip, stats):
    """one piece: `c` middle of its thick edge, `along` the border, `away` from where the stuff comes. Shallower where it would lie on paint or
    over a kerb."""
    for k in (1.0, 0.6, 0.36):
        why = _drape(m, g, c, along, away, length, depth * k, cell, flip, stats)
        if why is None:
            return True
    stats[why] = stats.get(why, 0) + 1
    return False


def _drape(m, g, c, along, away, length, depth, cell, flip, stats):
    nu, nv = 3, 2
    ku, kv = 9, 6
    dense = {}
    paint = 0
    for i in range(ku + 1):
        for j in range(kv + 1):
            p = c + along * (i / ku - 0.5) * length + away * (j / kv) * depth
            h = g.top(p.x, p.y)
            if h is None:
                return "no ground"
            dense[i, j] = h[0]
            paint += h[1]
    if paint > 0.15 * len(dense):
        return "on paint"
    z = {(a, b): dense[a * 3, b * 3] for a in range(nu + 1) for b in range(nv + 1)}
    for _ in range(3):                                 # lift the grid where a lid or a kerb would stand through
        for (i, j), h in dense.items():
            fa, fb = i / 3, j / 3
            a, b = min(int(fa), nu - 1), min(int(fb), nv - 1)
            u, v = fa - a, fb - b
            w = {(a, b): (1 - u) * (1 - v), (a + 1, b): u * (1 - v), (a, b + 1): (1 - u) * v, (a + 1, b + 1): u * v}
            lack = h - sum(z[k] * q for k, q in w.items())
            if lack > 0.0015:
                s = sum(q * q for q in w.values())
                for k, q in w.items():
                    z[k] += lack * q / s
    if max(z.values()) - min(z.values()) > 0.11:       # over a whole kerb: it would hang in the air
        return "step"

    def P(a, b):
        p = c + along * (a / nu - 0.5) * length + away * (b / nv) * depth
        return (p.x, p.y, z[a, b] + LIFT)

    def UV(a, b):
        u = a / nu
        return ((cell[0] + (1 - u if flip else u)) / 2, 1 - (cell[1] + 1 - b / nv) / 4)
    for a in range(nu):
        for b in range(nv):
            q = [(a, b), (a + 1, b), (a + 1, b + 1), (a, b + 1)]
            pts = [P(*k) for k in q]
            uv = [UV(*k) for k in q]
            e = Vector(pts[1]) - Vector(pts[0])
            f = Vector(pts[3]) - Vector(pts[0])
            if e.cross(f).z < 0:
                pts, uv = pts[::-1], uv[::-1]
            m.face(pts, MAT, uv)
    stats["pieces"] = stats.get("pieces", 0) + 1
    return None


def build(out_dir=None):
    lay = wlib.load_layout()
    cls = np.round(np.asarray(Image.open(MASK).convert("L"))[::-1] / 60.0).astype(np.uint8)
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
    core = raster(lambda d: d.polygon([px(q) for q in lay["boundaries"][0]["polyline"]], fill=1))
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

    g = Ground()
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
        if rng.random() > 0.62:
            continue
        q = p - away * 0.4
        jj, ii = int((q.y - Z0) / RES), int((q.x - X0) / RES)
        cell = rng.choice(BY_USE[names[use[jj, ii]] if 0 <= jj < nz and 0 <= ii < nx else None])
        length, depth = rng.uniform(0.85, 1.35), rng.uniform(0.28, 0.62)
        if cell in (MOSS,):
            depth *= 0.6
        t = Vector((-away.y, away.x))
        drape(m, g, p - away * rng.uniform(0.03, 0.10), t, away, length, depth, cell, rng.random() < 0.5, stats)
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
                    cell = r.choice((MOSS, GRAVEL, GRASS, STONY, MOSS, FAN))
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
    wlib.log("edges:", n1, "pieces on borders and wall feet,", stats.get("pieces", 0) - n1, "leaves and petals;", stats)

    S.clear_objects()
    ob = m.to_object("Streets_Edges_decal")
    objs = ground_uv2.add(wlib.split_cells(ob)) + ground_uv2.add(wlib.split_cells(strips(g, cls, core, lay).to_object("Streets_Ground_Lots_strip_decal")), 8.0)
    path = os.path.join(out_dir or wlib.WORLD_DIR, "Streets_Edges.fbx")
    tris = S.export(objs, path)
    wlib.log("chunk Streets_Edges", tris, "tris,", len(objs), "objects")
    return tris


if __name__ == "__main__":
    build()
