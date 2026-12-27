"""earth_town.py - the plan of the town as pictures, for everything that lies on its ground (family EARTH; pl_earth.py, streets_edges.py). Read from the finished chunks, no bpy.

  t = town()      a Town; cells of RES metres, row 0 in the south, column 0 in the west
    t.h           height of the highest ground (m), NaN where there is none
    t.kind        what it is: SOFT soil and lawn, ROAD, PAVE (pavement, kerb, lot), LID (gutter lids and gratings), PLATE (the plate under everything), STONE (stepping stones)
    t.paint       True on road paint
    t.shut        True where something stands: walls, houses, poles, posts, cars, solid props (cut 12 to 45 cm over the ground)
    t.prop        True where a thing stands that somebody can move (planter, machine, bench): part of t.shut; leaves gather there, soil and moss do not
    t.use         which soft lot: 0 none, 1 yard, 2 garden, 3 vegetable_plot, 4 empty_lot
    t.mark        True on white, orange and ochre marks (edge lines, tactile paving): nothing lies on them for long;  t.kerb  True on a kerb
    t.h0, t.kind0  the same as h, kind without the lots (Nature_Ground): what lies beside and under them
    t.swept       2 before a shop, the café, a lobby (a yard somebody sweeps every morning), 1 round the step of a house door, 0 elsewhere
"""
import hashlib
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bench_gl as B  # noqa: E402

X0, Z0, RES = -90.0, -95.0, 0.0625
NX, NZ = 8192, 4096
NONE, SOFT, ROAD, PAVE, LID, PLATE, STONE = range(7)
KERB = 7                                                      # only while the plan is drawn: t.kind says PAVE there
USES = [None, "yard", "garden", "vegetable_plot", "empty_lot"]
GROUND = ("Streets_Roads_", "Streets_GroundBase", "Streets_Ground_Lots", "Streets_Markings", "Nature_Ground")
THINGS = ("Bldg_", "Cafe_Shell", "Cafe_Outside", "Streets_Walls", "Streets_Poles", "Streets_Lamps", "Streets_Railway.", "Nature_Shrine", "Nature_Mound.")
PADS = ("IW_Bldg_ConcretePad", "IW_Bldg_Stone", "IW_Bldg_PorchTile", "IW_Bldg_PilotisFloor", "IW_Bldg_Concrete", "IW_Cafe_Tile", "IW_Cafe_Slab", "IW_Cafe_AntiSlip", "IW_Cafe_Plank")     # ground that belongs to a house: drives, steps
DOOR = ("IW_Bldg_PorchTile", "IW_Bldg_Stone", "IW_Cafe_")
CARS = ("Prop_KeiCar", "Prop_Minivan", "Prop_Car", "Prop_Van", "Prop_Truck")
CACHE = os.environ.get("EARTH_CACHE", "/home/user/pw/work/earth/cache")
VERT = """#version 430
in vec3 aPos; uniform vec4 uBox; uniform vec2 uSlab; out float vY;
void main() { vY = aPos.y; gl_Position = vec4((aPos.xz - uBox.xy) / uBox.zw * 2.0 - 1.0, 1.0 - 2.0 * (aPos.y - uSlab.x) / (uSlab.y - uSlab.x), 1.0); }"""
FRAG = """#version 430
in float vY; uniform float uKind; out vec2 oOut; void main() { oOut = vec2(vY, uKind); }"""


def kind_of(mat, obj):
    if "arking" in obj:
        return -1
    if mat.startswith(("IW_Gutter_Lid", "IW_Gutter_Cover", "IW_Gutter_Grate", "IW_Kerb_Joint")):
        return LID
    if mat.startswith("IW_Nature_Stone"):
        return STONE
    if mat.startswith("IW_Nature_ConcretePad"):
        return PAVE
    if mat.startswith("IW_Kerb_"):
        return KERB
    if mat.startswith(("IW_Nature_", "IW_Lot_Dirt", "IW_Lot_Soil", "IW_Plant_Edge", "IW_Ground_Edges")):
        return SOFT
    if mat.startswith("IW_Ground_Base"):
        return PLATE
    if mat.startswith(("IW_Road", "IW_Gutter")):
        return ROAD
    return PAVE


class Town:
    pass


def _raster(ctx, prog, meshes, kinds, slab, lines=False):
    """meshes: [Mesh]; kinds: function(material, object) -> number or None (left out). -> (height, kind) over the whole town, in four tiles by two"""
    tile = 2048
    tex, dep = ctx.texture((tile, tile), 2, dtype="f4"), ctx.depth_renderbuffer((tile, tile))
    fbo = ctx.framebuffer([tex], dep)
    out = np.zeros((NZ, NX, 2), np.float32)
    ctx.enable(ctx.DEPTH_TEST)
    ctx.disable(ctx.CULL_FACE)
    jobs = []
    for m in meshes:
        if m.hi[0] < X0 or m.lo[0] > X0 + NX * RES or m.hi[2] < Z0 or m.lo[2] > Z0 + NZ * RES or m.lo[1] > slab[1] or m.hi[1] < slab[0]:
            continue
        vb = ctx.buffer(np.ascontiguousarray(m.v["pos"].astype("f4")).tobytes())
        ib = ctx.buffer(m.i.astype("u4").tobytes())
        va = ctx.vertex_array(prog, [(vb, "3f", "aPos")], ib, index_element_size=4)
        for mat, first, n in m.parts:
            k = kinds(mat, m.name)
            if k is not None:
                jobs.append((va, first, n, k, m))
    prog["uSlab"].value = slab
    ctx.wireframe = lines
    for ty in range(NZ // tile):
        for tx in range(NX // tile):
            x, z, w = X0 + tx * tile * RES, Z0 + ty * tile * RES, tile * RES
            fbo.use()
            fbo.clear(-9.0, 0.0, 0.0, 0.0, depth=1.0)
            prog["uBox"].value = (x, z, w, w)
            for va, first, n, k, m in jobs:
                if m.hi[0] < x or m.lo[0] > x + w or m.hi[2] < z or m.lo[2] > z + w:
                    continue
                prog["uKind"].value = float(k)
                va.render(ctx.TRIANGLES, vertices=n, first=first)
            out[ty * tile:(ty + 1) * tile, tx * tile:(tx + 1) * tile] = np.frombuffer(tex.read(), "f4").reshape(tile, tile, 2)
    ctx.wireframe = False
    return out


def _cut(mask, m, y, h):
    """cells where the faces of a mesh pass the height y, 3 to 14 cm over the ground h"""
    if m.lo[1] > y or m.hi[1] < y:
        return
    q = m.v["pos"][m.i].reshape(-1, 3, 3).astype(float)
    q = q[(q[..., 1].min(1) < y) & (q[..., 1].max(1) > y)]
    if not len(q):
        return
    e = np.roll(q, -1, 1)
    d = e[..., 1] - q[..., 1]
    hit = (q[..., 1] - y) * (e[..., 1] - y) < 0                                      # two sides of three
    ok = hit.sum(1) == 2
    q, e, d, hit = q[ok], e[ok], d[ok], hit[ok]
    p = (q + (e - q) * ((y - q[..., 1]) / np.where(hit, d, 1))[..., None])[hit][:, [0, 2]].reshape(-1, 2, 2)
    k = np.maximum(2, np.ceil(np.hypot(*(p[:, 1] - p[:, 0]).T) / (0.6 * RES)).astype(int) + 1)
    r = np.repeat(np.arange(len(p)), k)
    t = (np.arange(len(r)) - np.repeat(np.cumsum(k) - k, k)) / (k[r] - 1)
    x, z = (p[r, 0] + (p[r, 1] - p[r, 0]) * t[:, None]).T
    i, j = ((x - X0) / RES).astype(int), ((z - Z0) / RES).astype(int)
    ok = (x > X0) & (z > Z0) & (i < NX) & (j < NZ)
    i, j = i[ok], j[ok]
    over = y - np.nan_to_num(h[j, i], nan=-0.08)
    ok = (over > 0.03) & (over < 0.14)
    mask[j[ok], i[ok]] = True


def _props(lay):
    """plan boxes of cars, machines, planters: (cx, cz, sin, cos, half length, half width)"""
    kit = os.path.join(B.REPO, B.KIT_DIR)
    with open(os.path.join(kit, "Prop_Colliders.json"), encoding="utf-8") as f:
        cols = json.load(f).get("colliders", {})
    with open(os.path.join(kit, "Prop_Instances.json"), encoding="utf-8") as f:
        inst = json.load(f).get("instances", {})
    out = []
    for p in lay["props"]:
        ov = inst.get(p["id"]) or {}
        piece = os.path.splitext(os.path.basename(ov["fbx"]))[0] if ov.get("fbx") else p["kit"]
        c = cols.get(piece) or cols.get(p["kit"])
        if not c or c["center"][1] - c["size"][1] / 2 > 0.5 or p["kit"].startswith(CARS):          # a car drives off: litter lies under it as beside it
            continue
        x, y, z = ov.get("pos", p["pos"])
        if y > 0.6:
            continue
        o = ov.get("offset") or (0, 0, 0)
        f = math.radians(float(ov.get("facing", p.get("facing", 0.0))))
        s, k = math.sin(f), math.cos(f)
        cx, _, cz = c["center"]
        out.append((x + o[0] + s * cz + k * cx, z + o[2] + k * cz - s * cx, s, k, c["size"][2] / 2, c["size"][0] / 2))
    return out


def polygon(lists, value=1):
    im = Image.new("L", (NX, NZ), 0)
    d = ImageDraw.Draw(im)
    for q in lists:
        d.polygon([((p[0] - X0) / RES - 0.5, (p[1] - Z0) / RES - 0.5) for p in q], fill=value)
    return np.asarray(im)


def line(lists, width=1):
    im = Image.new("L", (NX, NZ), 0)
    d = ImageDraw.Draw(im)
    for q in lists:
        d.line([((p[0] - X0) / RES - 0.5, (p[1] - Z0) / RES - 0.5) for p in q], fill=1, width=width)
    return np.asarray(im) > 0


def layout():
    import glob
    with open(glob.glob(os.path.join(B.REPO, "Assets", "Iwatsuki", "**", "iwatsuki_layout.json"), recursive=True)[0], encoding="utf-8") as f:
        return json.load(f)


def town(lay=None, world=None, cache=True):
    """world: folder of the chunks (default: the game's)"""
    lay = lay or layout()
    d = world or os.path.join(B.REPO, B.WORLD_DIR)
    ground = [f for f in sorted(os.listdir(d)) if f.endswith(".fbx") and f.startswith(GROUND)]
    things = [f for f in sorted(os.listdir(d)) if f.endswith(".fbx") and f.startswith(THINGS) and "Backdrop" not in f]
    key = hashlib.md5()
    for f in ground + things:
        key.update((f + B.file_hash(os.path.join(d, f))).encode())
    key.update(open(__file__, "rb").read())
    path = os.path.join(CACHE, "town_%s.npz" % key.hexdigest()[:12])
    t = Town()
    t.lay = lay
    if cache and os.path.exists(path):
        with np.load(path) as z:
            for k in z.files:
                setattr(t, k, z[k])
    else:
        import moderngl
        ctx = moderngl.create_standalone_context(backend="egl")
        prog = ctx.program(vertex_shader=VERT, fragment_shader=FRAG)
        s = B.Source()

        def load(names):
            return [m for f in names for m in B.load_fbx(s, os.path.relpath(os.path.join(d, f), B.REPO) if world is None else os.path.join(d, f))]
        g = load(ground)
        flat = [m for m in g if "arking" not in m.name]
        a = _raster(ctx, prog, flat, kind_of, (-0.25, 0.34))
        t.h, t.kind = np.where(a[..., 0] > -1, a[..., 0], np.nan).astype(np.float32), a[..., 1].round().astype(np.uint8)
        a = _raster(ctx, prog, [m for f in ground if not f.startswith("Nature_Ground") for m in load([f]) if "arking" not in m.name], kind_of, (-0.25, 0.34))
        t.h0, t.kind0 = np.where(a[..., 0] > -1, a[..., 0], np.nan).astype(np.float32), a[..., 1].round().astype(np.uint8)
        a = _raster(ctx, prog, [m for m in g if "arking" in m.name], lambda mat, obj: 2 if mat.startswith("IW_Mark") else 1, (-0.25, 0.34))
        t.paint, t.mark = a[..., 1] > 0, a[..., 1] > 1.5
        th = load(things)
        a = _raster(ctx, prog, th, lambda mat, obj: (2 if mat.startswith(DOOR) else 1) if mat.startswith(PADS) else None, (-0.25, 0.34))       # drives and steps lie on the plate and on the lots
        on = (a[..., 1] > 0) & (a[..., 0] > np.nan_to_num(t.h, nan=-9.0) - 0.004)
        t.h, t.kind = np.where(on, a[..., 0], t.h).astype(np.float32), np.where(on, PAVE, t.kind).astype(np.uint8)
        t.h0, t.kind0 = np.where(on, a[..., 0], t.h0).astype(np.float32), np.where(on, PAVE, t.kind0).astype(np.uint8)
        t.door = on & (a[..., 1] > 1.5)
        shut = ndi.binary_opening(_raster(ctx, prog, th, lambda *k: 1, (0.12, 0.45))[..., 1] > 0, np.ones((3, 3), bool))        # what is broad; the pipes of a railing a hand over the pavement hold no leaf
        for m in th:                                                                 # a wall straight up has no width from above: where its faces cut the air 3 to 14 cm over the ground
            for y in np.arange(-0.04, 0.36, 0.055):
                _cut(shut, m, float(y), t.h)
        im = Image.new("L", (NX, NZ), 0)
        dr = ImageDraw.Draw(im)
        for cx, cz, sn, cs, hl, hw in _props(lay):
            q = [(cx + sn * u * hl + cs * v * hw, cz + cs * u * hl - sn * v * hw) for u, v in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
            dr.polygon([((x - X0) / RES - 0.5, (z - Z0) / RES - 0.5) for x, z in q], fill=1)
        house = polygon([[p[:2] for p in _outline(b)] for b in lay["buildings"] if b.get("wall") != "none"]) > 0          # the roof on posts in the plaza is no house
        t.prop = (np.asarray(im) > 0) & ~shut
        t.shut = shut | t.prop
        t.kerb = (t.kind == KERB) & ~t.door
        t.kind[t.kind == KERB] = PAVE
        t.kind0[t.kind0 == KERB] = PAVE
        t.house = house
        use = np.zeros((NZ, NX), np.uint8)
        for k, u in enumerate(USES):
            if u:
                use = np.maximum(use, polygon([lot["outline"] for lot in lay["lots"] if lot["use"] == u], k))
        t.use = use
        if cache:
            os.makedirs(CACHE, exist_ok=True)
            for f in os.listdir(CACHE):
                if f.startswith("town_"):
                    os.remove(os.path.join(CACHE, f))
            np.savez_compressed(path + ".tmp.npz", h=t.h, kind=t.kind, paint=t.paint, shut=t.shut, prop=t.prop, use=t.use, house=t.house, mark=t.mark, kerb=t.kerb, door=t.door, h0=t.h0, kind0=t.kind0)
            os.replace(path + ".tmp.npz", path)
    t.core = polygon([lay["boundaries"][0]["polyline"]]) > 0
    t.route = line([lay["walk_route"], lay["walk_route_2"]], 2)
    near = far(half(t.door), 2) < 0.9
    t.swept = np.maximum((near.repeat(2, 0).repeat(2, 1) & ~t.house).astype(np.uint8), polygon([_before(b) for b in lay["buildings"] if b.get("ground") in SHOPS], 2))
    return t


SHOPS = {"shop_glass": 3.4, "lobby": 2.6, "shop_shutter": 1.6}          # how far from the front somebody sweeps


def _before(b):
    """the ground before the front of a shop, half a metre into the house and to both sides"""
    f = math.radians(b.get("facing", 0.0))
    s, k, (w, d) = math.sin(f), math.cos(f), b["size"][:2]
    x, z = b["center"][:2]
    out = d / 2 + SHOPS[b["ground"]]
    return [(x + k * u * (w / 2 + 0.5) + s * v, z - s * u * (w / 2 + 0.5) + k * v) for u, v in ((1, out), (1, d / 2 - 0.5), (-1, d / 2 - 0.5), (-1, out))]


def _outline(b):
    if b.get("outline"):
        return b["outline"]
    f = math.radians(b.get("facing", 0.0))
    s, k, (w, l) = math.sin(f), math.cos(f), b["size"][:2]
    x, z = b["center"][:2]
    return [(x + k * u * w / 2 + s * v * l / 2, z - s * u * w / 2 + k * v * l / 2) for u, v in ((1, 1), (1, -1), (-1, -1), (-1, 1))]


def far(mask, k=1):
    """metres to the nearest True cell; k: the picture holds every k-th cell"""
    if not mask.any():
        return np.full(mask.shape, 99.0, np.float32)
    return ndi.distance_transform_edt(~mask).astype(np.float32) * (RES * k)


def shaded(house, solid):
    """0..1 on a grid of 0.25 m: share of the summer sun (five hours from east over south to west) that houses (6 m) and walls (1.2 m) keep from the ground: there moss lives"""
    a, b = (m[:m.shape[0] // 4 * 4, :m.shape[1] // 4 * 4].reshape(m.shape[0] // 4, 4, m.shape[1] // 4, 4).any((1, 3)) for m in (house, solid))
    out = np.zeros(a.shape, np.float32)
    for az, height, part in ((95, 30, 0.7), (125, 55, 1.0), (180, 74, 1.3), (235, 55, 1.0), (265, 30, 0.7)):
        dx, dz = math.sin(math.radians(az)), math.cos(math.radians(az))
        dark = np.zeros(a.shape, bool)
        for m, h in ((a, 6.0), (b, 1.2)):
            for q in range(1, int(h / math.tan(math.radians(height)) / 0.25) + 1):
                i, j = round(dx * q), round(dz * q)                               # the cell that stands between this one and the sun
                v = np.zeros(a.shape, bool)
                v[max(-j, 0):a.shape[0] - max(j, 0), max(-i, 0):a.shape[1] - max(i, 0)] = m[max(j, 0):a.shape[0] + min(j, 0), max(i, 0):a.shape[1] + min(i, 0)]
                dark |= v
        out += part * dark
    return out / 4.7


def half(mask):
    """the same in cells twice as wide: True where one of the four was"""
    return mask[::2, ::2] | mask[1::2, ::2] | mask[::2, 1::2] | mask[1::2, 1::2]


def at(x, y):
    """cell of a place (arrays or numbers); clipped to the picture"""
    return np.clip(((np.asarray(y) - Z0) / RES).astype(int), 0, NZ - 1), np.clip(((np.asarray(x) - X0) / RES).astype(int), 0, NX - 1)


if __name__ == "__main__":
    t = town()
    pal = np.array([(0, 0, 0), (120, 90, 50), (90, 90, 95), (160, 160, 160), (60, 140, 200), (200, 60, 200), (220, 220, 120)], np.uint8)
    p = pal[t.kind]
    p[t.paint] = (255, 255, 255)
    p[t.house] = p[t.house] // 2
    p[t.shut] = (255, 40, 0)
    Image.fromarray(p[::-1]).save("/home/user/pw/work/earth/town.png")
    for k, n in enumerate(("none", "soft", "road", "pave", "lid", "plate", "stone")):
        print(n, int((t.kind == k).sum() * RES * RES), "m2")
