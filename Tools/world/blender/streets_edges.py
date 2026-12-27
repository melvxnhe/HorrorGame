"""streets_edges.py - Streets_Edges.fbx: what lies over the borders of the ground, so that asphalt, paving and yards do not meet in ruler lines (graphics loop r1,
GR-9 / GR-11; DECISIONS FR-185). No collider, no shadow (object name "..._decal"), one mesh per 60 m cell.
  1 films    soil, moss, gravel and leaves in thin layers that end at their own crumbs (shader IW/Earth): at the borders of soft with hard ground, at the foot of walls,
             poles and kerbs, where the wind has left leaves. Made by Tools/world/plants/pl_earth.py (films) since the asset quality update; before, pieces of an atlas
  1b feet    a fillet of soil from the ground up the foot of every wall, house and pole (Tools/world/plants/earth_foot.py)
  2 cracks   a hand wide between two grounds: washed-in soil closes them (C5A-2, FR-616)
  3 gum      trodden gum on the station plaza
  4 strips   (graphics loop r1, integration; FR-230) where the base plate shows between pavement and house, beside a car park or behind a kerb:
             tiles of its own material 4 mm above it, so that the shop light has texels to fall on. The plate itself has one texel per 7 m.

Heights come from the finished chunks, so run it after streets_build.py, nature_build.py and buildings.py:
    nice /home/user/bpyvenv/bin/python Tools/world/blender/streets_edges.py          (about a minute)
    ... streets_edges.py --check          no hole in the finished ground, no piece in a wrong light (half a minute)"""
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
from scipy.spatial import cKDTree  # noqa: E402

X0, Z0, RES = -90.0, -95.0, 0.125                    # as town_wear.py
MASK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "textures", "town_ground_mask.png")
SOIL, ROAD, PAVE, LOT, HOUSE = range(5)
LIFT = 0.005
GROUND = ("Streets_Roads_", "Streets_GroundBase", "Streets_Ground_Lots", "Streets_Markings", "Nature_Ground")
PAGE_GAP = 1.3                                       # m between two pieces or strips on the light page: three texels at 2.4 per metre. At 0.6 m a lit piece shone into its neighbour from another street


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


def cracks(open_, into, route_d):
    """Cells (RES / FINE) of the cracks a hand wide between two grounds (yard and gravel strip, kerb and plot) that show the base plate 10 cm further down. The strip that
    closes them (FR-230) lies mostly under its neighbours, so its light texel, 0.4 m wide, is black: a black wedge on lit ground (C5A-2, FR-616). Near the walk routes
    washed-in soil fills them."""
    res = RES / FINE
    y, x = np.mgrid[-3:4, -3:4]
    thin = open_ & ~into & ~ndi.binary_opening(open_, x * x + y * y <= 9.5) & (route_d < 12).repeat(FINE, 0).repeat(FINE, 1)
    lab, _ = ndi.label(thin, np.ones((3, 3)))
    return (np.bincount(lab.ravel()) * res * res >= 0.1)[lab] & thin


GUM = ((352.2, 19.6, 1.3, 22), (354.6, 15.4, 1.2, 16), (366.9, 17.4, 1.0, 14), (343.2, 6.2, 1.2, 12))      # x, y, spread, number: trodden gum before the benches and beside the way


def gum(mb, g):
    r = random.Random("edges:plaza gum")
    n = 0
    for x, y, spread, many in GUM:
        for _ in range(many):
            p = Vector((x + r.gauss(0, spread * 0.55), y + r.gauss(0, spread * 0.55)))
            h = g.top(p.x, p.y)
            q, a, e = r.uniform(0.008, 0.018), r.uniform(0, 6.28), r.uniform(0.7, 1.0)
            if h is None or h[1] or h[2]:
                continue
            pts = [(p.x + math.cos(a + 1.2566 * k) * q, p.y + math.sin(a + 1.2566 * k) * q * e, h[0] + LIFT) for k in range(5)]
            mb.face([mb.v(c) for c in pts], [c[:2] for c in pts], "IW_Road_CrackSeal", (0, 0, 1))
            n += 1
    return n


def plan():
    """layout, kind of ground per cell, cells inside the walkable town"""
    lay = wlib.load_layout()
    cls = np.round(np.asarray(Image.open(MASK).convert("L"))[::-1] / 60.0).astype(np.uint8)
    im = Image.new("L", (cls.shape[1], cls.shape[0]), 0)
    ImageDraw.Draw(im).polygon([((q[0] - X0) / RES - 0.5, (q[1] - Z0) / RES - 0.5) for q in lay["boundaries"][0]["polyline"]], fill=1)
    return lay, cls, np.asarray(im, bool)


def check_light(objs):
    """Pieces of different places that lie so close on the light page that one shines into the other (C5A-3, C6A-1): two points on outlines less than 1.2 m apart on
    the page must be neighbours in the town as well."""
    near = []
    for ob in objs:
        me = ob.data
        n = len(me.loops)
        page = np.empty(n * 2, np.float32)
        me.uv_layers[ground_uv2.LAYER].data.foreach_get("uv", page)
        page, edge, scale = page.reshape(-1, 2), [], []
        for p in me.polygons:                                          # its sides: page and town at both ends
            k = list(p.loop_indices)
            q = np.column_stack([page[k], [(ob.matrix_world @ me.vertices[v].co)[:2] for v in p.vertices]])
            if np.ptp(page[k], 0).max() < 1e-7:                         # a sliver (ground_uv2: tiny) reads the light of one point: that of its middle
                q[:, 2:] = q[:, 2:].mean(0)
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
    wlib.log("light of the films and strips: %d places too close to another one on the light page (strips %d)" % (len(places), sum("strip" in q[0] for q in places)), places[:4])
    return len(places) > 0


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
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "plants"))
    import pl_earth
    import nature_lib as NL
    lay, cls, core = plan()
    im = Image.new("L", (cls.shape[1], cls.shape[0]), 0)
    d = ImageDraw.Draw(im)
    for k in ("walk_route", "walk_route_2"):
        d.line([((p[0] - X0) / RES - 0.5, (p[1] - Z0) / RES - 0.5) for p in lay[k]], fill=1, width=2)
    route_d = ndi.distance_transform_edt(np.asarray(im) == 0) * RES
    g, feet = Ground(), house_feet()                      # both clear the scene: before the first piece is made
    sheets = pl_earth.films(lay, cracks(*open_plate(g, cls, core, lay, feet), route_d))
    NL.EXTRA.setdefault("IW_Road_CrackSeal", {"color": [0.1, 0.1, 0.1]})
    mb = NL.MB()
    wlib.log("edges:", sheets.n, "gum:", gum(mb, g))

    S.clear_objects()
    objs = ground_uv2.add(sheets.objects("Streets_Edges") + sheets.foot.objects("Streets_Edges_foot") + wlib.split_cells(mb.to_object("Streets_Edges_gum_decal")), gap=PAGE_GAP)
    objs += ground_uv2.add(wlib.split_cells(strips(g, cls, core, lay, feet).to_object("Streets_Ground_Lots_strip_decal")), 8.0, gap=PAGE_GAP)
    path = os.path.join(out_dir or wlib.WORLD_DIR, "Streets_Edges.fbx")
    tris = S.export(objs, path)
    wlib.log("chunk Streets_Edges", tris, "tris,", len(objs), "objects")
    return tris


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(check())
    build()
