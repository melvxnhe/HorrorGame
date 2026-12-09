"""nature_lib.py - shared code of the nature owner (WORLD.md): mesh builder, material registry, plant generators,
mound height field. Imported by nature_kit.py, nature_mound.py, nature_ground.py, nature_preview.py, nature_build.py.

Blender frame: X east, Y north, Z up, metres (wlib). Every generator takes a random.Random and an absolute base point, so
the same code builds a kit piece at the origin and a baked tree inside a world chunk. Deterministic: seeds are strings.
"""
import json
import math
import os
import random
import sys

import bpy
import bmesh
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wlib  # noqa: E402

REPO = wlib.REPO
TEX = "Assets/Iwatsuki/Art/Textures"
GRASS004 = "Assets/LookLab/Art/Textures/Grass004"  # ambientCG CC0, already in CREDITS.md (Look Lab)


def tex(name):
    return "%s/Nature_%s/Nature_%s_Color.png" % (TEX, name, name)


# ---------------------------------------------------------------- material registry (Tools/world/materials/nature.json)

def _m(color, albedo=None, normal=None, smooth=0.1, metal=0.0, tiling=(1, 1), cutout=False, emission=None):
    return {"color": [round(c, 3) for c in color], "albedo": albedo, "normal": normal, "smoothness": smooth,
            "metallic": metal, "emission": emission, "emissionTex": None, "tiling": list(tiling), "cutout": cutout,
            "night_only_emission": False}


# Colours are sRGB 0-1 and multiply the albedo texture (Standard shader), so textured materials use near-white tints.
MATERIALS = {
    # foliage (cutout = alpha-tested cards; the Unity builder sets Standard rendering mode Cutout, cutoff 0.5)
    "IW_Tree_LeafAtlas": _m((1, 1, 1), tex("LeafAtlas"), cutout=True, smooth=0.15),
    "IW_Tree_PlantAtlas": _m((1, 1, 1), tex("PlantAtlas"), cutout=True, smooth=0.1),
    "IW_Tree_MorningGlory": _m((1, 1, 1), tex("MorningGlory"), cutout=True, smooth=0.1),
    # U1: August road-edge weeds by species + moss / rosette ground cards (4 x 2 cells, WEED rects)
    "IW_Nature_WeedAtlas": _m((1, 1, 1), tex("WeedAtlas"), cutout=True, smooth=0.08),
    "IW_Tree_FoliageCore": _m((0.85, 0.85, 0.85), tex("FoliageDense"), tiling=(0.5, 0.5), smooth=0.05),
    "IW_Tree_Bark": _m((0.72, 0.70, 0.68), tex("Bark"), smooth=0.05),
    "IW_Tree_BambooCulm": _m((1, 1, 1), tex("BambooCulm"), tiling=(2.0, 2.86), smooth=0.35),
    # potted plants (W§6 [I])
    "IW_Tree_PotTerracotta": _m((0.55, 0.30, 0.20), smooth=0.15),
    "IW_Tree_PotPlastic": _m((0.20, 0.27, 0.22), smooth=0.35),
    "IW_Tree_String": _m((0.80, 0.80, 0.74), smooth=0.1),
    "IW_Tree_Stick": _m((0.55, 0.48, 0.32), smooth=0.2),
    # ground (soft ground only; asphalt and paving are the streets owner's)
    "IW_Nature_LeafLitter": _m((1, 1, 1), tex("LeafLitter"), tiling=(0.5, 0.5), smooth=0.05),
    "IW_Nature_Soil": _m((1, 1, 1), tex("Soil"), tiling=(0.5, 0.5), smooth=0.05),
    "IW_Nature_DirtGrass": _m((1, 1, 1), tex("DirtGrass"), tiling=(0.25, 0.25), smooth=0.05),
    "IW_Nature_Gravel": _m((0.8, 0.8, 0.78), tex("Gravel"), tiling=(1, 1), smooth=0.12),
    "IW_Nature_MossGround": _m((1, 1, 1), tex("MossGround"), tiling=(0.5, 0.5), smooth=0.05),
    "IW_Nature_Grass": _m((0.80, 0.82, 0.72), GRASS004 + "/Grass004_1K-JPG_Color.jpg",
                          GRASS004 + "/Grass004_1K-JPG_NormalGL.jpg", tiling=(0.5, 0.5), smooth=0.05),
    # mound structures (W§3.5)
    "IW_Nature_RetainingWall": _m((1, 1, 1), tex("RetainingWall"), tiling=(0.25, 0.25), smooth=0.1),
    "IW_Nature_Plaque": _m((1, 1, 1), tex("Plaque"), smooth=0.45, metal=0.6),
    "IW_Nature_Stone": _m((1, 1, 1), tex("Stone"), smooth=0.15),
    "IW_Nature_ShrineWood": _m((0.30, 0.22, 0.16), tex("Bark"), tiling=(1, 1), smooth=0.1),
    "IW_Nature_ShrineRoof": _m((0.22, 0.25, 0.24), smooth=0.25, metal=0.3),
    "IW_Nature_ToriiRed": _m((0.58, 0.20, 0.13), smooth=0.2),
    "IW_Nature_ShrineDark": _m((0.06, 0.05, 0.04), smooth=0.05),
}

# Preview-only colour when a texture is absent / for wlib.mat viewport colour
PREVIEW_COLOR = {
    "IW_Tree_LeafAtlas": (0.22, 0.30, 0.13), "IW_Tree_PlantAtlas": (0.30, 0.38, 0.16), "IW_Nature_WeedAtlas": (0.28, 0.35, 0.15), "IW_Tree_MorningGlory": (0.25, 0.36, 0.15),
    "IW_Tree_FoliageCore": (0.12, 0.17, 0.08), "IW_Tree_Bark": (0.27, 0.24, 0.21), "IW_Tree_BambooCulm": (0.35, 0.42, 0.18),
    "IW_Nature_LeafLitter": (0.22, 0.17, 0.11), "IW_Nature_Soil": (0.24, 0.19, 0.13), "IW_Nature_DirtGrass": (0.28, 0.27, 0.19),
    "IW_Nature_Grass": (0.25, 0.32, 0.14), "IW_Nature_RetainingWall": (0.62, 0.62, 0.60), "IW_Nature_Plaque": (0.30, 0.24, 0.15),
    "IW_Nature_Stone": (0.50, 0.50, 0.48), "IW_Nature_ShrineWood": (0.30, 0.22, 0.16),
}


def write_registry():
    path = os.path.join(wlib.MAT_DIR, "nature.json")
    os.makedirs(wlib.MAT_DIR, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(MATERIALS, f, indent=1, ensure_ascii=False, sort_keys=True)
        f.write("\n")
    return path


def material(name):
    assert name in MATERIALS, name
    col = PREVIEW_COLOR.get(name, tuple(MATERIALS[name]["color"]))
    return wlib.mat(name, col)


# ---------------------------------------------------------------- mesh builder

class MB:
    """Collects polygons with per-loop UVs, a material name per face and optional per-loop custom normals."""

    def __init__(self):
        self.co, self.faces, self.uvs, self.mats, self.lnor = [], [], [], [], []

    def v(self, p):
        self.co.append((float(p[0]), float(p[1]), float(p[2])))
        return len(self.co) - 1

    def face(self, idx, uv, mat, ln=None):
        assert len(idx) == len(uv) >= 3
        self.faces.append(list(idx))
        self.uvs.append(list(uv))
        self.mats.append(mat)
        self.lnor.append(ln)

    def tris(self):
        return sum(len(f) - 2 for f in self.faces)

    def extend(self, other):
        off = len(self.co)
        self.co += other.co
        for f, u, m, n in zip(other.faces, other.uvs, other.mats, other.lnor):
            self.face([i + off for i in f], u, m, n)

    def to_object(self, name, collection=None):
        names = []
        for m in self.mats:
            if m not in names:
                names.append(m)
        mi = {m: i for i, m in enumerate(names)}
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.co, [], self.faces)
        uvl = me.uv_layers.new(name="UVMap")
        flat = []
        for u in self.uvs:
            for p in u:
                flat += [p[0], p[1]]
        uvl.data.foreach_set("uv", flat)
        me.polygons.foreach_set("material_index", [mi[m] for m in self.mats])
        # faces with explicit normals are smooth (foliage, trunks, terrain); the rest are flat hard surfaces
        me.polygons.foreach_set("use_smooth", [n is not None for n in self.lnor])
        if any(n is not None for n in self.lnor):
            loops = []
            for f, n in zip(self.faces, self.lnor):
                if n is None:
                    loops += [(0.0, 0.0, 0.0)] * len(f)
                elif isinstance(n[0], (int, float)):
                    loops += [tuple(n)] * len(f)
                else:
                    loops += [tuple(x) for x in n]
            me.normals_split_custom_set(loops)
        me.update()
        for m in names:
            me.materials.append(material(m))
        ob = bpy.data.objects.new(name, me)
        (collection or bpy.context.scene.collection).objects.link(ob)
        return ob


def V(*a):
    return Vector(a if len(a) == 3 else a[0])


# ---------------------------------------------------------------- UV helpers

INSET = 6.0 / 1024.0
# Atlas quadrant UV rects (u0, v0, u1, v1): q0 top-left, q1 top-right, q2 bottom-left, q3 bottom-right of the image
QUAD = {q: ((q % 2) * 0.5 + INSET, (0.5 if q < 2 else 0.0) + INSET, (q % 2) * 0.5 + 0.5 - INSET, (1.0 if q < 2 else 0.5) - INSET)
        for q in range(4)}
FULL = (0.004, 0.002, 0.996, 0.998)
LEAF_BROAD, LEAF_JUNIPER, LEAF_PINE, LEAF_GINKGO = 0, 1, 2, 3
# Nature_WeedAtlas (2048 x 1024, 4 x 2 cells of 512): 0 crabgrass, 1 foxtail, 2 fleabane, 3 mugwort, 4 dokudami, 5 rosette (top
# view), 6 moss (top view), 7 dry grass. Cell i: column i % 4, row i // 4 (row 0 = top of the image = v 0.5 .. 1).
WEED = {i: ((i % 4) * 0.25 + 4.0 / 2048, (0.5 if i < 4 else 0.0) + 4.0 / 1024, (i % 4) * 0.25 + 0.25 - 4.0 / 2048, (1.0 if i < 4 else 0.5) - 4.0 / 1024)
        for i in range(8)}
W_CRAB, W_FOXTAIL, W_FLEABANE, W_MUGWORT, W_DOKUDAMI, W_ROSETTE, W_MOSS, W_DRY = range(8)
PLANT_GRASS, PLANT_WEEDS, PLANT_BAMBOO, PLANT_WILLOW = 0, 1, 2, 3


def uv_box(p, n, scale=1.0):
    ax = max(range(3), key=lambda i: abs(n[i]))
    if ax == 2:
        return (p[0] / scale, p[1] / scale)
    if ax == 0:
        return ((p[1] if n[0] > 0 else -p[1]) / scale, p[2] / scale)
    return ((-p[0] if n[1] > 0 else p[0]) / scale, p[2] / scale)


def poly_normal(pts):
    n = Vector((0, 0, 0))
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        n.x += (a.y - b.y) * (a.z + b.z)
        n.y += (a.z - b.z) * (a.x + b.x)
        n.z += (a.x - b.x) * (a.y + b.y)
    return n.normalized() if n.length > 1e-9 else Vector((0, 0, 1))


def add_poly(mb, pts, mat, scale=1.0, uv=None, ln=None):
    """Planar polygon with box-projected metric UVs (or explicit uv list)."""
    pts = [Vector(p) for p in pts]
    n = poly_normal(pts)
    idx = [mb.v(p) for p in pts]
    mb.face(idx, uv or [uv_box(p, n, scale) for p in pts], mat, ln)


def add_box(mb, center, size, mat, rot=0.0, scale=1.0, skip_bottom=True, xf=None):
    """Box (rotated about Z) with metric box UVs. xf: optional function local Vector -> world Vector."""
    cx, cy, cz = center
    sx, sy, sz = size[0] / 2, size[1] / 2, size[2] / 2
    c, s = math.cos(rot), math.sin(rot)

    def P(x, y, z):
        p = Vector((cx + x * c - y * s, cy + x * s + y * c, cz + z))
        return xf(p) if xf else p
    corners = {}
    for ix in (-1, 1):
        for iy in (-1, 1):
            for iz in (-1, 1):
                corners[(ix, iy, iz)] = P(ix * sx, iy * sy, iz * sz)
    quads = [
        [(-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)],     # top
        [(-1, -1, -1), (-1, 1, -1), (1, 1, -1), (1, -1, -1)],  # bottom
        [(-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)],  # -y
        [(1, 1, -1), (-1, 1, -1), (-1, 1, 1), (1, 1, 1)],      # +y
        [(1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)],      # +x
        [(-1, 1, -1), (-1, -1, -1), (-1, -1, 1), (-1, 1, 1)],  # -x
    ]
    for qi, q in enumerate(quads):
        if skip_bottom and qi == 1:
            continue
        add_poly(mb, [corners[k] for k in q], mat, scale)


def add_prism(mb, outline, z0, z1, mat, scale=1.0, top=True, bottom=False):
    """Vertical extrusion of a CCW 2D outline [(x,y),...] from z0 to z1."""
    n = len(outline)
    for i in range(n):
        a, b = outline[i], outline[(i + 1) % n]
        add_poly(mb, [(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], mat, scale)
    if top:
        add_poly(mb, [(p[0], p[1], z1) for p in outline], mat, scale)
    if bottom:
        add_poly(mb, [(p[0], p[1], z0) for p in reversed(outline)], mat, scale)


# ---------------------------------------------------------------- primitives

def tube(mb, pts, radii, sides, mat, uv_len=1.0, ln_smooth=True):
    """Tube along a polyline; rings use parallel transport. UV: u around (metres), v along (metres / uv_len)."""
    pts = [Vector(p) for p in pts]
    n = len(pts)
    tang = []
    for i in range(n):
        a = pts[max(i - 1, 0)]
        b = pts[min(i + 1, n - 1)]
        tang.append((b - a).normalized())
    ref = Vector((0, 0, 1)) if abs(tang[0].z) < 0.9 else Vector((1, 0, 0))
    nrm = (ref - tang[0] * ref.dot(tang[0])).normalized()
    rings = []
    vacc = 0.0
    rmean = sum(radii) / len(radii)
    for i in range(n):
        if i > 0:
            nrm = (nrm - tang[i] * nrm.dot(tang[i]))
            nrm = nrm.normalized() if nrm.length > 1e-6 else nrm
            vacc += (pts[i] - pts[i - 1]).length
        bin_ = tang[i].cross(nrm)
        ring = []
        for j in range(sides + 1):
            th = 2 * math.pi * j / sides
            d = nrm * math.cos(th) + bin_ * math.sin(th)
            ring.append((mb.v(pts[i] + d * radii[i]), d, (2 * math.pi * rmean * j / sides, vacc / uv_len)))
        rings.append(ring)
    for i in range(n - 1):
        if radii[i] <= 0 and radii[i + 1] <= 0:
            continue
        for j in range(sides):
            a, b, c, d = rings[i][j], rings[i][j + 1], rings[i + 1][j + 1], rings[i + 1][j]
            mb.face([a[0], b[0], c[0], d[0]], [a[2], b[2], c[2], d[2]], mat,
                    [tuple(a[1]), tuple(b[1]), tuple(c[1]), tuple(d[1])] if ln_smooth else None)


_ICO = {}


def ico(sub):
    if sub not in _ICO:
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
        verts = [v.co.copy() for v in bm.verts]
        faces = [[v.index for v in f.verts] for f in bm.faces]
        bm.free()
        _ICO[sub] = (verts, faces)
    return _ICO[sub]


def lump_fn(rng, amp=0.18, k=5):
    """Smooth random function on directions -> 1 + amp * lump (crown silhouettes, cores)."""
    terms = []
    for _ in range(k):
        d = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized()
        terms.append((d, rng.uniform(1.5, 3.5), rng.uniform(0, 6.28)))

    def f(dirv):
        s = sum(math.sin(dirv.dot(d) * fr + ph) for d, fr, ph in terms) / k
        return 1.0 + amp * s * 1.6
    return f


def blob(mb, center, rx, ry, rz, mat, sub=1, lump=None, zmin=None, uv_scale=1.0):
    """Lumpy ellipsoid (icosphere), smooth custom normals, box UVs in metres."""
    verts, faces = ico(sub)
    c = Vector(center)
    out = []
    for d in verts:
        f = lump(d) if lump else 1.0
        p = c + Vector((d.x * rx * f, d.y * ry * f, d.z * rz * f))
        if zmin is not None and p.z < zmin:
            p.z = zmin
        out.append((p, Vector((d.x / rx, d.y / ry, d.z / rz)).normalized()))
    idx = [mb.v(p) for p, _ in out]
    for f in faces:
        pts = [out[i][0] for i in f]
        n = poly_normal(pts)
        mb.face([idx[i] for i in f], [uv_box(p, n, uv_scale) for p in pts], mat, [tuple(out[i][1]) for i in f])


def card(mb, c, n, w, h, rect, mat, roll=0.0, ln=None, anchor=0.5, up_hint=None, double=True):
    """Alpha card centred at c (anchor 0.5) or hanging/standing from its edge, facing n. Double-sided (separate verts)."""
    c = Vector(c)
    n = Vector(n).normalized()
    uh = Vector(up_hint) if up_hint is not None else Vector((0, 0, 1))
    if abs(n.dot(uh)) > 0.95:
        uh = Vector((math.cos(roll * 3.1 + 1), math.sin(roll * 3.1 + 1), 0))
    right = uh.cross(n).normalized()
    up = n.cross(right).normalized()
    cr, sr = math.cos(roll), math.sin(roll)
    right, up = right * cr + up * sr, up * cr - right * sr
    u0, v0, u1, v1 = rect
    b = c - up * (h * anchor)
    p = [b - right * (w / 2), b + right * (w / 2), b + right * (w / 2) + up * h, b - right * (w / 2) + up * h]
    uv = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    lnv = tuple(Vector(ln).normalized()) if ln is not None else tuple(n)
    mb.face([mb.v(q) for q in p], uv, mat, lnv)
    if double:  # back face: own verts, 1 mm behind (Unity culls it from the front; keeps ray tracers unambiguous)
        nb = right.cross(up).normalized() * -0.001
        mb.face([mb.v(q + nb) for q in reversed(p)], list(reversed(uv)), mat, lnv if ln is not None else tuple(-n))


def quad_pts(mb, pts, uv, mat, ln, double=True):
    pts = [Vector(q) for q in pts]
    mb.face([mb.v(q) for q in pts], uv, mat, ln)
    if double:
        nb = poly_normal(pts) * -0.001
        mb.face([mb.v(q + nb) for q in reversed(pts)], list(reversed(uv)), mat, ln)


def rand_dir(rng, zmin=-1.0, zmax=1.0):
    z = rng.uniform(zmin, zmax)
    t = rng.uniform(0, 2 * math.pi)
    r = math.sqrt(max(0.0, 1 - z * z))
    return Vector((r * math.cos(t), r * math.sin(t), z))


# ---------------------------------------------------------------- crowns

def crown(mb, rng, centre, rx, ry, rz, n_cards, size, rect, mat=None, rmin=0.78, rmax=1.04, zbias=-0.55, lump=None,
          vase=0.0, core=True, core_sub=1, core_scale=0.8, flat_bottom=0.35):
    """Cloud of cards on a lumpy ellipsoid shell plus an opaque dark core (reads as dense mass at night, W§8)."""
    mat = mat or "IW_Tree_LeafAtlas"
    c = Vector(centre)
    lump = lump or lump_fn(rng)

    def shape(d):
        f = lump(d)
        hx = rx * (1 + vase * d.z) if vase else rx
        hy = ry * (1 + vase * d.z) if vase else ry
        dz = d.z if d.z > -flat_bottom else -flat_bottom + (d.z + flat_bottom) * 0.35
        return Vector((d.x * hx * f, d.y * hy * f, dz * rz * f))
    if core:
        verts, faces = ico(core_sub)
        pts = [c + shape(d) * core_scale for d in verts]
        idx = [mb.v(p) for p in pts]
        for f in faces:
            pp = [pts[i] for i in f]
            n = poly_normal(pp)
            mb.face([idx[i] for i in f], [uv_box(p, n, 1.0) for p in pp], "IW_Tree_FoliageCore",
                    [tuple(verts[i]) for i in f])
    for k in range(n_cards):
        d = rand_dir(rng, zbias, 1.0)
        r = rng.uniform(rmin, rmax)
        p = c + shape(d) * r
        out = (p - c)
        out = Vector((out.x / rx, out.y / ry, out.z / rz))
        n = (out.normalized() + rand_dir(rng) * 0.55).normalized()
        s = size * rng.uniform(0.75, 1.2)
        card(mb, p, n, s, s, rect, mat, roll=rng.uniform(-0.6, 0.6), ln=(out.normalized() + Vector((0, 0, 0.35))))
    return shape


# ---------------------------------------------------------------- plant generators (absolute base point)

def limbs(mb, rng, start, ends, r0, sides=4, segs=3):
    for e in ends:
        s = Vector(start)
        e = Vector(e)
        mid = s.lerp(e, 0.5) + Vector((rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), rng.uniform(0, 0.4)))
        pts = [s.lerp(mid, t / segs * 2) if t <= segs / 2 else mid.lerp(e, (t - segs / 2) / (segs / 2)) for t in range(segs + 1)]
        radii = [r0 * (1 - 0.75 * t / segs) for t in range(segs + 1)]
        tube(mb, pts, radii, sides, "IW_Tree_Bark")


def tree_willow(mb, rng, base, H, R, detail=1.0):
    """Young weeping willow (museum forecourt, W§3.6 [V]): short trunk, ascending limbs, hanging strands."""
    b = Vector(base)
    rt = 0.13 * H / 6.0
    top = b + Vector((0.1, 0.05, 0.38 * H))
    tube(mb, [b + Vector((0, 0, -0.1)), b + Vector((0.05, 0, 0.2 * H)), top], [rt * 1.2, rt, rt * 0.8], 6, "IW_Tree_Bark")
    c = b + Vector((0, 0, 0.72 * H))
    ends = []
    for i in range(5):
        a = 2 * math.pi * i / 5 + rng.uniform(-0.3, 0.3)
        ends.append(c + Vector((math.cos(a) * R * 0.45, math.sin(a) * R * 0.45, rng.uniform(0.0, 0.25) * H)))
    limbs(mb, rng, top, ends, rt * 0.55, sides=4, segs=3)
    crown(mb, rng, c + Vector((0, 0, 0.05 * H)), R * 0.55, R * 0.55, 0.2 * H, 50, R * 0.45, QUAD[PLANT_WILLOW],
          mat="IW_Tree_PlantAtlas", zbias=-0.1, core_scale=0.7)
    u0, v0, u1, v1 = QUAD[PLANT_WILLOW]
    vm = (v0 + v1) / 2
    for k in range(int(150 * detail)):
        d = rand_dir(rng, 0.0, 0.9)
        rr = rng.uniform(0.55, 1.0)
        p0 = c + Vector((d.x * R * 0.62 * rr, d.y * R * 0.62 * rr, d.z * 0.22 * H + 0.05 * H))
        radial = Vector((d.x, d.y, 0)).normalized() if Vector((d.x, d.y, 0)).length > 1e-3 else Vector((1, 0, 0))
        tang = Vector((-radial.y, radial.x, 0))
        w = rng.uniform(0.55, 0.85)
        L = min(rng.uniform(0.35, 0.6) * H, p0.z - b.z - 0.7)
        p1 = p0 + radial * (R * 0.32 * (1 - rr * 0.5)) + Vector((0, 0, -L * 0.4))
        p2 = p1 + radial * 0.08 + Vector((0, 0, -L * 0.6))
        ln = tuple((radial + Vector((0, 0, 0.3))).normalized())
        h = tang * (w / 2)
        quad_pts(mb, [p1 - h, p1 + h, p0 + h, p0 - h], [(u0, vm), (u1, vm), (u1, v1), (u0, v1)], "IW_Tree_PlantAtlas", ln)
        quad_pts(mb, [p2 - h, p2 + h, p1 + h, p1 - h], [(u0, v0), (u1, v0), (u1, vm), (u0, vm)], "IW_Tree_PlantAtlas", ln)


def tree_bamboo(mb, rng, base, H, R, detail=1.0):
    """Bamboo clump (W§3.5 [V] bamboo on the mound): culms leaning out and arching, leaf sprays on the upper half."""
    b = Vector(base)
    n = 14 if detail >= 1 else 9
    sides = 4 if detail >= 1 else 3
    segs = 6 if detail >= 1 else 4
    per = 26 if detail >= 1 else 13
    for i in range(n):
        a = rng.uniform(0, 2 * math.pi)
        rr = R * 0.25 * math.sqrt(rng.random())
        p0 = b + Vector((math.cos(a) * rr, math.sin(a) * rr, -0.1))
        out = Vector((math.cos(a), math.sin(a), 0))
        if rr < 0.05:
            out = Vector((math.cos(a + 1), math.sin(a + 1), 0))
        h = H * rng.uniform(0.72, 1.0)
        lean = rng.uniform(0.08, 0.25)
        arch = R * rng.uniform(0.35, 0.7)
        pts, radii = [], []
        r0 = rng.uniform(0.03, 0.05) * H / 8.0
        for s in range(segs + 1):
            t = s / segs
            pts.append(p0 + out * (lean * h * t + arch * t ** 3) + Vector((0, 0, h * t - arch * 0.35 * t ** 4)))
            radii.append(r0 * (1 - 0.7 * t) + 0.004)
        tube(mb, pts, radii, sides, "IW_Tree_BambooCulm")
        for k in range(per):
            t = rng.uniform(0.3, 1.0) ** 0.7
            si = min(int(t * segs), segs - 1)
            f = t * segs - si
            p = pts[si].lerp(pts[si + 1], f)
            side = rand_dir(rng, -0.3, 0.4)
            p = p + side * rng.uniform(0.1, 0.35) * R / 2.0
            n_ = (side + out * 0.6).normalized()
            s_ = rng.uniform(1.0, 1.5) * (R / 2.0) ** 0.5
            card(mb, p, n_, s_, s_, QUAD[PLANT_BAMBOO], "IW_Tree_PlantAtlas", roll=rng.uniform(-0.5, 0.5), ln=(out + Vector((0, 0, 0.6))))


def tuft(mb, rng, pos, h, w, rect, n=2, mat="IW_Tree_PlantAtlas", lean=0.15):
    """Crossed vertical cards standing on pos (grass / weeds clump). Normals point up so they light like the ground."""
    p = Vector(pos)
    a0 = rng.uniform(0, math.pi)
    for i in range(n):
        a = a0 + math.pi * i / n
        nrm = Vector((math.cos(a), math.sin(a), rng.uniform(-lean, lean)))
        card(mb, p + Vector((0, 0, -0.03)), nrm, w, h, rect, mat, roll=rng.uniform(-0.12, 0.12), anchor=0.0,
             ln=(0.25 * math.cos(a), 0.25 * math.sin(a), 1.0))


def weeds_patch(mb, rng, base, H, R, grass=False, clumps=14):
    """Layout weeds / grass_patch kit (U1): weeds = species clumps of the WeedAtlas (nature_ground.weed_clump) with a few grass
    tufts, taller in the middle; grass = 3-card grass tufts with rosettes between."""
    import nature_ground as NG   # lazy: nature_ground imports this module
    b = Vector(base)
    for k in range(clumps):
        a = rng.uniform(0, 2 * math.pi)
        r = R * 0.8 * math.sqrt(rng.random())
        p = b + Vector((math.cos(a) * r, math.sin(a) * r, 0))
        h = H * rng.uniform(0.5, 1.0) * (1.0 - 0.35 * r / R)
        if grass or rng.random() < 0.25:
            tuft(mb, rng, p, h, h * rng.uniform(0.8, 1.2), QUAD[PLANT_GRASS if grass or rng.random() < 0.5 else PLANT_WEEDS], n=3)
            if grass and rng.random() < 0.3:
                NG.ground_card(mb, rng, (p.x + 0.1, p.y), b.z, 0.3, 0.3, W_ROSETTE)
        else:
            NG.weed_clump(mb, rng, (p.x, p.y), h, z=b.z, away=(math.cos(a), math.sin(a)), flat=0.3)


# ---------------------------------------------------------------- U1 (2026-12-09): branch skeletons + leaf-cluster clumps
# Crowns are no longer a lumpy shell of cards around one opaque blob: a trunk forks into scaffold limbs, each leaf clump hangs on
# its own branch, and clumps keep a minimum spacing, so the silhouette is scalloped with sky gaps and branches show under the crown.
# Cards inside a clump radiate out from the clump centre (twig base inwards, the spray of the atlas outwards). Custom normals blend
# the crown's and the clump's outward direction (clumps shade as volumes inside a crown volume).

def branch(mb, rng, a, b, r0, r1, sides=4, segs=3, bend=0.10, sag=0.0, mat="IW_Tree_Bark"):
    """Bent tube from a to b (random lateral bends of `bend` x length, optional sag (+ up / - down) at the middle)."""
    a, b = Vector(a), Vector(b)
    L = (b - a).length
    if L < 1e-3:
        return
    d = (b - a) / L
    p1 = Vector((-d.y, d.x, 0)).normalized() if abs(d.z) < 0.95 else Vector((1, 0, 0))
    p2 = d.cross(p1)
    pts, radii = [], []
    phi = rng.uniform(0, 2 * math.pi)
    bow = p1 * math.cos(phi) + p2 * math.sin(phi)          # one smooth bow per branch plus a small wiggle (no zigzag)
    for i in range(segs + 1):
        t = i / segs
        off = Vector((0, 0, 0))
        if 0 < i < segs:
            off = (bow + (p1 * rng.uniform(-1, 1) + p2 * rng.uniform(-1, 1)) * 0.3) * bend * L * math.sin(math.pi * t) \
                + Vector((0, 0, sag * L * math.sin(math.pi * t)))
        pts.append(a.lerp(b, t) + off)
        radii.append(r0 + (r1 - r0) * t)
    tube(mb, pts, radii, sides, mat)
    return pts


def octa(mb, c, rx, ry, rz, mat="IW_Tree_FoliageCore"):
    """8-triangle dark core inside a clump (keeps a clump opaque without a blob silhouette)."""
    c = Vector(c)
    P = [c + Vector((rx, 0, 0)), c + Vector((0, ry, 0)), c + Vector((-rx, 0, 0)), c + Vector((0, -ry, 0)), c + Vector((0, 0, rz)), c + Vector((0, 0, -rz))]
    N = [(1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
    idx = [mb.v(p) for p in P]
    for i in range(4):
        j = (i + 1) % 4
        for tip, f in ((4, (i, j, 4)), (5, (j, i, 5))):
            pts = [P[k] for k in f]
            nn = poly_normal(pts)
            mb.face([idx[k] for k in f], [uv_box(p, nn, 1.0) for p in pts], mat, [N[k] for k in f])


def leaf_clump(mb, rng, c, rc, n, size, rect, crown_c, crown_r, mat="IW_Tree_LeafAtlas", flat=0.8, core=0.42, zmin=-0.55,
               aspect=1.0, shade=0.0):
    """One leaf cluster: n spray cards radiating from centre c (radius rc), optional dark octahedron core.
    crown_c / crown_r (Vector radii) give the crown-scale outward normal. shade > 0 tilts normals down (inner, shaded clumps)."""
    c = Vector(c)
    if core:
        octa(mb, c, rc * core, rc * core, rc * core * flat)
    for k in range(n):
        d = rand_dir(rng, zmin, 1.0)
        r = rc * rng.uniform(0.15, 0.62)
        p = c + Vector((d.x * r, d.y * r, d.z * r * flat))
        # spray plane contains d (twig base inwards); its normal is perpendicular to d, biased towards the sky
        nr = rand_dir(rng)
        nr = nr - d * nr.dot(d)
        up = Vector((0, 0, 1)) - d * d.z
        n_ = (nr.normalized() * 0.8 + (up.normalized() if up.length > 1e-3 else Vector((0, 0, 1))) * 0.6)
        if n_.length < 1e-4:
            n_ = Vector((0, 0, 1))
        s = size * rng.uniform(0.8, 1.2)
        co = c - Vector(crown_c)
        co = Vector((co.x / crown_r[0], co.y / crown_r[1], co.z / crown_r[2]))
        ln = (co.normalized() * 0.55 + d * 0.45 + Vector((0, 0, 0.25 - shade))).normalized()
        card(mb, p, n_, s, s * aspect, rect, mat, roll=0.0, ln=tuple(ln), anchor=0.12, up_hint=tuple(d))


def _sample_clumps(rng, n, centre, rx, ry, rz, rc, zmin=-0.5, vase=0.0, rr=(0.62, 1.0), spacing=1.0, env=None, tries=40):
    """Clump centres inside an ellipsoid envelope (or env(u) -> point), at least spacing * rc apart (gaps between clumps)."""
    c = Vector(centre)
    out = []
    for k in range(n):
        for t in range(tries):
            u = rand_dir(rng, zmin, 1.0)
            f = rng.uniform(*rr)
            if env:
                p = env(u, f)
            else:
                h = 1 + vase * u.z
                p = c + Vector((u.x * rx * f * h, u.y * ry * f * h, u.z * rz * f))
            rk = rc * rng.uniform(0.8, 1.2)
            if all((p - q).length > spacing * (rk + rq) * 0.5 for q, rq in out):
                out.append((p, rk))
                break
    return out


def _attach(rng, mb, limbs_pts, p, rc, r_br, sides, segs=3):
    """Branch from the nearest limb point (any order) into clump p, ending inside the clump; thickness grows with length."""
    best = None
    for pts in limbs_pts:
        for q in pts[1:]:
            dd = (q - p).length - 0.15 * q.z * 0
            if best is None or dd < best[0]:
                best = (dd, q)
    if best is None:
        return
    a = best[1]
    e = p - (p - a).normalized() * rc * 0.25
    L = (e - a).length
    if L > 0.15:
        r0 = max(0.012, min(r_br, 0.012 + 0.012 * L))
        branch(mb, rng, a, e, r0, r0 * 0.4, sides=sides, segs=max(segs, 3), bend=0.16, sag=0.06)


def tree_broadleaf(mb, rng, base, H, R, style="zelkova", detail=1.0, low=False):
    """Zelkova (vase: many steep scaffolds fanning into a broom), round (camphor / oak: spreading dome) or cherry (low fork,
    few thick gnarled limbs spreading wide, flat umbrella crown, drooping outer clumps). W§3.4 / W§3.5 [V] species, form [I].
    low=True: crown starts lower (dense wood edge on the mound, reads as one dark mass, W§8)."""
    b = Vector(base)
    full = detail >= 1
    if style == "cherry":
        fork, cz, rz, vase, nsc, elev, zmin = 0.22 * H, 0.70 * H, 0.27 * H, 0.0, rng.randint(4, 5), (0.30, 0.62), -0.35
        r_trunk = 0.03 * H + 0.06
        ncl, rcf, flat = 30, 0.27, 0.62
    elif style == "round":
        fork, cz, rz, vase, nsc, elev, zmin = 0.24 * H, 0.58 * H, 0.42 * H, 0.0, 5, (0.62, 0.95), -0.55
        r_trunk = 0.022 * H + 0.08
        ncl, rcf, flat = 38, 0.25, 0.8
    else:
        fork, cz, rz, vase, nsc, elev, zmin = 0.27 * H, 0.63 * H, 0.38 * H, 0.30, rng.randint(6, 7), (0.95, 1.25), -0.45
        r_trunk = 0.022 * H + 0.08
        ncl, rcf, flat = 36, 0.23, 0.8
    if low and style != "cherry":
        fork, cz, rz = 0.16 * H, 0.56 * H, 0.44 * H
    if not full:
        ncl = int(ncl * 0.8)        # mound wood (detail 0.5): still a dense dark mass over the pale wall at night (W§8)
    lean = Vector((rng.uniform(-0.04, 0.04), rng.uniform(-0.04, 0.04), 0)) * H
    top = b + Vector((0, 0, fork)) + lean * 0.4
    tube(mb, [b + Vector((0, 0, -0.15)), b + Vector((0, 0, 0.25)), b + Vector((0, 0, fork * 0.5)) + lean * 0.15, top],
         [r_trunk * 1.55, r_trunk * 1.12, r_trunk, r_trunk * 0.85], 8 if full else 6, "IW_Tree_Bark")
    c = b + Vector((0, 0, cz)) + lean
    rx, ry = R, R * rng.uniform(0.88, 1.0)
    crown_r = Vector((rx, ry, rz))
    # scaffold limbs
    limbs_pts = []
    a0 = rng.uniform(0, 2 * math.pi)
    for i in range(nsc):
        az = a0 + 2 * math.pi * i / nsc + rng.uniform(-0.25, 0.25)
        el = rng.uniform(*elev)
        dirv = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
        reach = R * (0.72 if style != "zelkova" else 0.66) * rng.uniform(0.85, 1.1)
        end = top + dirv * (reach / max(0.3, math.cos(el)) * (0.62 if style == "zelkova" else 0.85))
        if style == "cherry":
            end.z = min(end.z, c.z + rz * 0.1)
        z0 = top - Vector((0, 0, rng.uniform(0, 0.12) * fork))
        pts = branch(mb, rng, z0, end, r_trunk * 0.62, r_trunk * 0.22, sides=6 if full else 4, segs=5 if full else 3,
                     bend=0.13 if style == "cherry" else 0.07, sag=0.05 if style == "cherry" else 0.0)
        limbs_pts.append(pts)
        # a second-order fork half way: more visible structure under the crown
        if full or i % 2 == 0:
            m = pts[len(pts) // 2]
            az2 = az + rng.choice((-1, 1)) * rng.uniform(0.5, 0.9)
            d2 = Vector((math.cos(az2), math.sin(az2), math.tan(el) * 0.8)).normalized()
            pts2 = branch(mb, rng, m, m + d2 * reach * 0.55, r_trunk * 0.3, r_trunk * 0.12, sides=4, segs=3, bend=0.1)
            limbs_pts.append(pts2)
    rc = R * rcf
    cl = _sample_clumps(rng, ncl, c, rx, ry, rz, rc, zmin=zmin, vase=vase, spacing=1.15)
    n_cards = 22 if full else 15
    for p, rk in cl:
        _attach(rng, mb, limbs_pts, p, rk, r_trunk * 0.16, 4 if full else 3, segs=3 if full else 2)
        if style == "cherry" and (p - c).length > 0.7 * R:
            p = p - Vector((0, 0, rk * 0.35))   # drooping outer clumps
        leaf_clump(mb, rng, p, rk, n_cards, rk * 1.25, QUAD[LEAF_BROAD], c, crown_r, flat=flat)
    # inner shade clumps along the scaffolds (no sky through the very centre at dusk)
    for k in range(4 if full else 2):
        pts = limbs_pts[k % len(limbs_pts)]
        p = pts[-1].lerp(c, 0.35)
        leaf_clump(mb, rng, p, rc * 0.9, 10 if full else 6, rc * 1.1, QUAD[LEAF_BROAD], c, crown_r, flat=flat, shade=0.5)


def tree_ginkgo(mb, rng, base, H, R, detail=1.0):
    """Large old ginkgo (W§3.7, planted 1896): thick straight trunk with a central leader, short ascending laterals in
    golden-angle order, clustered spur foliage, broad-columnar crown narrowing to the top. Green in August."""
    b = Vector(base)
    rt = 0.032 * H + 0.03
    lead = [b + Vector((0, 0, -0.2)), b + Vector((0.05, 0, 0.6)), b + Vector((0.12, 0.05, 0.3 * H)), b + Vector((0.2, 0.1, 0.6 * H)),
            b + Vector((0.25, 0.1, 0.94 * H))]
    tube(mb, lead, [rt * 1.6, rt * 1.1, rt * 0.85, rt * 0.55, rt * 0.12], 10, "IW_Tree_Bark")

    def lead_at(z):
        for i in range(len(lead) - 1):
            if lead[i].z <= z <= lead[i + 1].z:
                t = (z - lead[i].z) / (lead[i + 1].z - lead[i].z)
                return lead[i].lerp(lead[i + 1], t)
        return lead[-1]
    z0 = 0.16 * H
    limbs_pts = []
    z = z0
    az = rng.uniform(0, 6.28)
    crown_c = b + Vector((0.15, 0.08, 0.56 * H))
    crown_r = Vector((R, R, 0.42 * H))
    clumps = []
    while z < 0.9 * H:
        t = (z - z0) / (H - z0)
        envr = R * (0.45 + 0.55 * math.sin(math.pi * min(1.0, 0.25 + t * 0.9)) ** 0.8) * (1 - 0.55 * t * t)
        az += 2.39996
        el = rng.uniform(0.55, 0.9)
        a = lead_at(z)
        L = envr * rng.uniform(0.75, 1.0)
        d = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
        e = a + d * (L / max(0.4, math.cos(el)))
        e = a + (e - a) * (L / max(1e-3, Vector((e.x - a.x, e.y - a.y, 0)).length))
        pts = branch(mb, rng, a, e, rt * 0.30 * (1 - 0.5 * t), rt * 0.08, sides=5 if detail >= 1 else 4, segs=4, bend=0.06)
        limbs_pts.append(pts)
        for f in (0.55, 1.0):
            p = pts[0].lerp(pts[-1], f) + Vector((0, 0, rng.uniform(0.1, 0.5)))
            clumps.append((p, R * 0.17 * rng.uniform(0.85, 1.2) * (1.15 - 0.4 * t)))
        z += rng.uniform(0.55, 0.9) * H / 18.0
    clumps.append((lead[-1] + Vector((0, 0, 0.2)), R * 0.2))
    nc = 18 if detail >= 1 else 11
    for p, rk in clumps:
        leaf_clump(mb, rng, p, rk, nc, rk * 1.3, QUAD[LEAF_GINKGO], crown_c, crown_r, flat=0.75, core=0.38)


def tree_shrub(mb, rng, base, H, R, detail=1.0, rect=None):
    """Rounded evergreen shrub (azalea / camellia clipped loosely): short stems, 7-11 clumps on a dome."""
    b = Vector(base)
    c = b + Vector((0, 0, H * 0.5))
    crown_r = Vector((R * 0.92, R * 0.85, H * 0.5))
    for k in range(3):
        a = rng.uniform(0, 6.28)
        branch(mb, rng, b + Vector((math.cos(a) * 0.05, math.sin(a) * 0.05, -0.05)), c + Vector((math.cos(a) * R * 0.3, math.sin(a) * R * 0.3, -H * 0.1)),
               0.025, 0.012, sides=3, segs=2)
    rc = max(0.22, min(R, H) * 0.38)
    n = int(9 * min(1.0, detail + 0.2)) + 2
    cl = _sample_clumps(rng, n, c, R * 0.92, R * 0.85, H * 0.5, rc, zmin=-0.6, rr=(0.5, 0.82), spacing=0.85)
    for p, rk in cl:
        leaf_clump(mb, rng, p, rk, 14 if detail >= 1 else 9, rk * 1.15, rect or QUAD[LEAF_BROAD], c, crown_r, flat=0.8, core=0.55)


def tree_juniper(mb, rng, base, H, R):
    """Clipped columnar Kaizuka juniper (W§3.1 [V]): twisted flame column, clipped almost to the ground. Opaque lobed core
    (5 twisting lobes) plus flame-tuft cards along 7 spirals, leaning up and out and following the twist."""
    b = Vector(base)
    sides, rings = 15, 16
    ph = rng.uniform(0, 6.28)
    tw = rng.uniform(6, 8)

    def rad(t, th):
        r = R * (0.70 + 0.30 * math.sin(math.pi / 2 * min(t / 0.25, 1.0))) * max(0.0, 1 - t ** 2.2) ** 0.7
        return r * (0.80 + 0.20 * math.sin(5 * th + tw * t + ph) + 0.05 * math.sin(11 * th - 6 * t))
    grid = []
    for i in range(rings):
        t = 0.02 + 0.98 * i / (rings - 1)
        row = []
        for j in range(sides + 1):
            th = 2 * math.pi * j / sides
            r = rad(t, th) * 0.86 if i < rings - 1 else 0.0
            p = b + Vector((math.cos(th) * r, math.sin(th) * r, t * H))
            row.append((mb.v(p), (math.cos(th), math.sin(th), 0.3), (R * th, t * H)))
        grid.append(row)
    for i in range(rings - 1):
        for j in range(sides):
            a, bb, c, d = grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]
            mb.face([a[0], bb[0], c[0], d[0]], [a[2], bb[2], c[2], d[2]], "IW_Tree_FoliageCore", [a[1], bb[1], c[1], d[1]])
    for s in range(7):
        th0 = 2 * math.pi * s / 7 + ph
        t = 0.03 + rng.uniform(0, 0.05)
        while t < 0.95:
            th = th0 + tw * t * 0.9 + rng.uniform(-0.15, 0.15)
            r = rad(t, th) * 0.92
            p = b + Vector((math.cos(th) * r, math.sin(th) * r, t * H))
            out = Vector((math.cos(th), math.sin(th), 0))
            tang = Vector((-math.sin(th), math.cos(th), 0))
            up = (out * (0.22 + 0.25 * (1 - t)) + Vector((0, 0, 1)) + tang * 0.45).normalized()
            for k, nn in enumerate((out, tang)):
                n_ = (nn + rand_dir(rng) * 0.25).normalized()
                n_ = n_ - up * n_.dot(up)
                if n_.length < 1e-3:
                    continue
                h = rng.uniform(0.36, 0.50) * (1 - 0.4 * t) * (H / 2.8) ** 0.5
                card(mb, p, n_, h * 0.85, h, QUAD[LEAF_JUNIPER], "IW_Tree_LeafAtlas", anchor=0.32, up_hint=tuple(up),
                     ln=tuple((out + Vector((0, 0, 0.35 + 0.4 * t))).normalized()))
            t += rng.uniform(0.055, 0.085)
    # tip flame
    for k in range(3):
        a = 2 * math.pi * k / 3 + ph
        card(mb, b + Vector((0, 0, H * 0.9)), (math.cos(a), math.sin(a), 0), 0.25, 0.4, QUAD[LEAF_JUNIPER], "IW_Tree_LeafAtlas",
             anchor=0.1, ln=(0, 0, 1))


def tree_pine(mb, rng, base, H, R):
    """Cloud-pruned black pine (niwaki, W§3.6 [V]): leaning S-trunk, near-horizontal limbs that fork under flat foliage
    pads (dark flat underside, needle brushes on top, brushy rim), a domed head pad; sky between the pads."""
    b = Vector(base)
    sway = rng.uniform(0, 6.28)
    lean = Vector((math.cos(sway), math.sin(sway), 0)) * 0.22
    tp = [b + Vector((0, 0, -0.1))]
    for t in (0.2, 0.42, 0.62, 0.82, 1.0):
        tp.append(b + lean * t * 2.2 * math.sin(t * 2.6) + Vector((0.12 * math.sin(sway + t * 5.0), 0.10 * math.cos(sway + t * 4.0), t * (H - 0.4))))
    tube(mb, tp, [0.17, 0.135, 0.11, 0.09, 0.07, 0.05], 8, "IW_Tree_Bark")

    def trunk_at(z):
        z = max(tp[0].z, min(tp[-1].z, z))
        for i in range(len(tp) - 1):
            if tp[i].z <= z <= tp[i + 1].z:
                t = (z - tp[i].z) / (tp[i + 1].z - tp[i].z)
                return tp[i].lerp(tp[i + 1], t)
        return tp[-1]
    pads = []
    a = rng.uniform(0, 6.28)
    npad = 7
    for i in range(npad):
        t = i / (npad - 1)
        z = (0.30 + 0.52 * t) * H + rng.uniform(-0.04, 0.04) * H
        a += 2.3 + rng.uniform(-0.35, 0.35)
        reach = (R - 0.3) * rng.uniform(0.6, 1.0) * (1 - 0.45 * t)
        st = trunk_at(z - 0.15)
        pc = st + Vector((math.cos(a) * reach, math.sin(a) * reach, rng.uniform(0.0, 0.15)))
        pads.append((st, pc, rng.uniform(0.42, 0.62) * (1 - 0.3 * t)))
    pads.append((None, tp[-1] + Vector((0, 0, 0.1)), 0.55))
    crown_c = b + Vector((0, 0, H * 0.6))
    crown_r = Vector((R, R, H * 0.5))
    rp = QUAD[LEAF_PINE]
    for st, pc, pr in pads:
        th = pr * 0.42
        if st is not None:  # limb out and slightly up, then down into the pad; 2-3 forks under the pad
            mid = st.lerp(pc, 0.55) + Vector((0, 0, rng.uniform(0.05, 0.18)))
            tube(mb, [st, mid, pc - Vector((0, 0, th * 0.55))], [0.06, 0.045, 0.03], 5, "IW_Tree_Bark")
            for k in range(rng.randint(2, 3)):
                ang = rng.uniform(0, 6.28)
                e = pc + Vector((math.cos(ang) * pr * 0.55, math.sin(ang) * pr * 0.55, -th * 0.3))
                branch(mb, rng, pc - Vector((0, 0, th * 0.55)), e, 0.025, 0.012, sides=3, segs=2, bend=0.15)
        # flat dark underside (half-flattened core) - hidden from above by the needle cards
        blob(mb, pc, pr * 0.84, pr * 0.78, th * 0.55, "IW_Tree_FoliageCore", sub=1, lump=lump_fn(rng, 0.10), zmin=pc.z - th * 0.22)
        # top: needle brushes, near-horizontal, sprays radiating from the pad centre
        ntop = 26 if st is not None else 32
        for k in range(ntop):
            ang = rng.uniform(0, 6.28)
            rr = pr * math.sqrt(rng.uniform(0.0, 0.75))
            p = pc + Vector((math.cos(ang) * rr, math.sin(ang) * rr, th * (0.25 + 0.2 * (1 - rr / pr)) + rng.uniform(-0.03, 0.03)))
            radial = Vector((math.cos(ang), math.sin(ang), 0))
            n_ = (Vector((0, 0, 1)) + rand_dir(rng) * 0.35 - radial * 0.2).normalized()
            s = pr * rng.uniform(0.75, 1.0)
            card(mb, p, n_, s, s * 0.7, rp, "IW_Tree_LeafAtlas", anchor=0.2, up_hint=tuple(radial),
                 ln=tuple((Vector((0, 0, 1)) + radial * 0.4).normalized()))
        # rim: brushes standing up and out all around (the cloud outline seen from eye level)
        nrim = 16 if st is not None else 20
        for k in range(nrim):
            ang = 2 * math.pi * k / nrim + rng.uniform(-0.2, 0.2)
            radial = Vector((math.cos(ang), math.sin(ang), 0))
            p = pc + radial * pr * rng.uniform(0.70, 0.88) + Vector((0, 0, rng.uniform(-0.05, 0.2) * th))
            up = (Vector((0, 0, 0.7)) + radial).normalized()
            n_ = (radial + rand_dir(rng) * 0.25)
            n_ = (n_ - up * n_.dot(up)).normalized()
            s = pr * rng.uniform(0.65, 0.9)
            card(mb, p, n_, s, s * 0.7, rp, "IW_Tree_LeafAtlas", anchor=0.4, up_hint=tuple(up),
                 ln=tuple((radial + Vector((0, 0, 0.6))).normalized()))


def hedge(mb, rng, L=1.0, H=1.0, D=0.6):
    """1 m clipped hedge segment along X (front faces -Y), tiles end to end (W§6 [I] privet / photinia). Dark inner mass
    set back 0.1 m, the clipped faces built of overlapping small leaf-spray cards at jittered depth (leafy surface with
    holes into the dark interior), an uneven top with a few August shoots, bare stems in a dark gap at the foot."""
    hx, hy = L / 2, D / 2
    zb = 0.10
    add_box(mb, (0, 0, (H + zb) / 2 - 0.06), (L, D - 0.22, H - zb - 0.12), "IW_Tree_FoliageCore", scale=2.0)
    for k in range(4):  # bare stems at the foot
        x = -hx + (k + 0.5) * L / 4 + rng.uniform(-0.08, 0.08)
        y = rng.uniform(-0.12, 0.12)
        tube(mb, [(x, y, -0.02), (x + rng.uniform(-0.05, 0.05), y + rng.uniform(-0.05, 0.05), zb + 0.1)], [0.018, 0.014], 3, "IW_Tree_Bark")
    rect = QUAD[LEAF_BROAD]
    s0 = 0.30
    nz = 7
    nx = 7
    for side in (-1, 1):  # clipped faces
        for iz in range(nz):
            for ix in range(nx):
                x = -hx + (ix + rng.uniform(0.1, 0.9)) * L / nx
                z = zb + (iz + rng.uniform(0.1, 0.9)) * (H - zb - 0.06) / nz
                bulge = 0.025 * math.sin(math.pi * (z - zb) / (H - zb))      # faces belly out a little
                y = side * (hy - 0.05 + bulge + rng.uniform(-0.05, 0.03))
                n_ = Vector((rng.uniform(-0.45, 0.45), side, rng.uniform(-0.2, 0.55))).normalized()
                up = Vector((rng.uniform(-0.6, 0.6), 0, 1)) + Vector((0, side, 0)) * 0.3
                card(mb, (x, y, z), n_, s0 * rng.uniform(0.85, 1.15), s0 * rng.uniform(0.85, 1.15), rect, "IW_Tree_LeafAtlas",
                     anchor=0.4, up_hint=tuple(up), ln=(0, side, 0.45))
    for ix in range(nx):  # uneven top
        for iy in range(4):
            x = -hx + (ix + rng.uniform(0.1, 0.9)) * L / nx
            y = -hy + 0.05 + (iy + rng.uniform(0.1, 0.9)) * (D - 0.1) / 4
            z = H - 0.06 + rng.uniform(-0.05, 0.04) + 0.03 * math.sin(x * 4.1 + 1.3)
            n_ = Vector((rng.uniform(-0.4, 0.4), rng.uniform(-0.4, 0.4), 1)).normalized()
            card(mb, (x, y, z), n_, s0, s0, rect, "IW_Tree_LeafAtlas", roll=rng.uniform(-3, 3), ln=(0, 0, 1), up_hint=(1, 0, 0))
    for k in range(5):  # August shoots above the clipped line
        x, y = rng.uniform(-hx, hx), rng.uniform(-hy + 0.1, hy - 0.1)
        a = rng.uniform(0, 3.14)
        h = rng.uniform(0.12, 0.28)
        for aa in (a, a + math.pi / 2):
            card(mb, (x, y, H - 0.08), (math.cos(aa), math.sin(aa), 0), h * 0.8, h, rect, "IW_Tree_LeafAtlas", anchor=0.0,
                 ln=(0, 0, 1))


# ---------------------------------------------------------------- potted plants (W§6 [I]: pots, planters, morning glory)

def pot(mb, c, r0, r1, h, mat, sides=10):
    c = Vector(c)
    tube(mb, [c + Vector((0, 0, 0)), c + Vector((0, 0, h - 0.025)), c + Vector((0, 0, h - 0.025)), c + Vector((0, 0, h))],
         [r0, r1, r1 + 0.012, r1 + 0.012], sides, mat)
    # soil disc
    ring = [c + Vector((math.cos(2 * math.pi * j / sides) * r1, math.sin(2 * math.pi * j / sides) * r1, h - 0.03)) for j in range(sides)]
    add_poly(mb, ring, "IW_Nature_Soil")


def planter(mb, c, L, W, H, mat):
    add_box(mb, (c[0], c[1], c[2] + H / 2), (L, W, H), mat)
    add_poly(mb, [(c[0] - L / 2 + 0.015, c[1] - W / 2 + 0.015, c[2] + H - 0.02), (c[0] + L / 2 - 0.015, c[1] - W / 2 + 0.015, c[2] + H - 0.02),
                  (c[0] + L / 2 - 0.015, c[1] + W / 2 - 0.015, c[2] + H - 0.02), (c[0] - L / 2 + 0.015, c[1] + W / 2 - 0.015, c[2] + H - 0.02)],
             "IW_Nature_Soil")


def potted(mb, rng, variant):
    if variant == 0:  # three terracotta pots with small leafy plants
        for (x, y, r0, r1, h) in ((0, 0, 0.13, 0.17, 0.28), (0.34, 0.06, 0.09, 0.12, 0.2), (-0.31, 0.1, 0.1, 0.13, 0.22)):
            pot(mb, (x, y, 0), r0, r1, h, "IW_Tree_PotTerracotta")
            for k in range(3):
                a = rng.uniform(0, 6.28)
                s = r1 * 2.0
                card(mb, (x + math.cos(a) * 0.04, y + math.sin(a) * 0.04, h - 0.05), (math.cos(a), math.sin(a), 0.3), s, s,
                     QUAD[LEAF_BROAD], "IW_Tree_LeafAtlas", anchor=0.0, ln=(0, 0, 1))
    elif variant == 1:  # long plastic planter with flowering weeds / annuals
        planter(mb, (0, 0, 0), 0.66, 0.22, 0.18, "IW_Tree_PotPlastic")
        for k in range(4):
            tuft(mb, rng, (-0.24 + 0.16 * k, 0, 0.16), 0.3, 0.26, QUAD[PLANT_WEEDS])
    elif variant == 2:  # andon-style morning glory: pot, three sticks, rings, vine cards around
        pot(mb, (0, 0, 0), 0.11, 0.14, 0.2, "IW_Tree_PotPlastic")
        for j in range(3):
            a = 2 * math.pi * j / 3
            tube(mb, [(math.cos(a) * 0.13, math.sin(a) * 0.13, 0.1), (math.cos(a) * 0.15, math.sin(a) * 0.15, 0.9)], [0.006, 0.005], 3, "IW_Tree_Stick")
        for z in (0.45, 0.67, 0.89):
            pts = [(math.cos(2 * math.pi * j / 12) * 0.15, math.sin(2 * math.pi * j / 12) * 0.15, z) for j in range(13)]
            tube(mb, pts, [0.004] * 13, 3, "IW_Tree_Stick")
        for j in range(6):
            a = 2 * math.pi * j / 6 + 0.3
            p = Vector((math.cos(a) * 0.15, math.sin(a) * 0.15, 0.18))
            card(mb, p, (math.cos(a), math.sin(a), 0), 0.17, 0.72, FULL, "IW_Tree_MorningGlory", anchor=0.0,
                 roll=rng.uniform(-0.15, 0.15), ln=(math.cos(a), math.sin(a), 0.5))
    else:  # planter with strings up to a bar, morning glory climbing (green-curtain start)
        planter(mb, (0, 0, 0), 0.62, 0.24, 0.2, "IW_Tree_PotTerracotta")
        for x in (-0.3, 0.3):
            tube(mb, [(x, 0.0, 0.05), (x, 0.0, 1.0)], [0.012, 0.01], 4, "IW_Tree_Stick")
        tube(mb, [(-0.31, 0, 0.98), (0.31, 0, 0.98)], [0.01, 0.01], 4, "IW_Tree_Stick")
        for k in range(5):
            x = -0.2 + 0.1 * k
            quad_pts(mb, [Vector((x - 0.003, 0, 0.18)), Vector((x + 0.003, 0, 0.18)), Vector((x + 0.003, 0, 0.98)), Vector((x - 0.003, 0, 0.98))],
                     [(0, 0), (1, 0), (1, 1), (0, 1)], "IW_Tree_String", (0, -1, 0.3))
        for k in range(4):
            x = -0.2 + 0.133 * k
            h = rng.uniform(0.55, 0.78)
            for a in (0.0, math.pi / 2):
                card(mb, (x, 0, 0.17), (math.sin(a) * 0.2, -math.cos(a), 0), 0.16, h, FULL, "IW_Tree_MorningGlory", anchor=0.0,
                     ln=(0, -1, 0.5))


# ---------------------------------------------------------------- 2D geometry

def signed_area(poly):
    return 0.5 * sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))


def inside(p, poly):
    x, y = p
    c = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def seg_dist(p, a, b):
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / L2))
    return math.hypot(p[0] - ax - t * dx, p[1] - ay - t * dy)


def poly_dist(p, pl):
    return min(seg_dist(p, pl[i], pl[i + 1]) for i in range(len(pl) - 1))


def resample(poly, step, closed=True):
    out = []
    n = len(poly)
    for i in range(n if closed else n - 1):
        a, b = poly[i], poly[(i + 1) % n]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        k = max(1, int(math.ceil(L / step)))
        for j in range(k):
            t = j / k
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    if not closed:
        out.append(tuple(poly[-1]))
    return out


def triangulate(outline, interior_step=None, boundary_step=None):
    """CDT of a polygon (+ optional interior grid). Returns (points2d, triangles) with CCW triangles."""
    poly = [tuple(p) for p in outline]
    if signed_area(poly) < 0:
        poly = poly[::-1]
    bnd = resample(poly, boundary_step) if boundary_step else poly
    pts = [Vector(p) for p in bnd]
    if interior_step:
        xs = [p[0] for p in poly]
        ys = [p[1] for p in poly]
        x = min(xs) + interior_step / 2
        while x < max(xs):
            y = min(ys) + interior_step / 2
            while y < max(ys):
                if inside((x, y), poly) and min(seg_dist((x, y), poly[i], poly[(i + 1) % len(poly)]) for i in range(len(poly))) > interior_step * 0.4:
                    pts.append(Vector((x, y)))
                y += interior_step
            x += interior_step
    res = delaunay_2d_cdt(pts, [], [list(range(len(bnd)))], 1, 1e-6)
    verts, _, faces = res[0], res[1], res[2]
    out = []
    for f in faces:
        a, b, c = verts[f[0]], verts[f[1]], verts[f[2]]
        if (b - a).cross(c - a) < 0:
            f = [f[0], f[2], f[1]]
        out.append(f)
    return [tuple(v) for v in verts], out


# ---------------------------------------------------------------- the mound height field (W§3.5, layout.mound)

def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


class Mound:
    """Height field of the mound: 0 on the outline, rising over SLOPE m to top_height; along the retaining-wall edge the
    earth starts at the wall height and rises to the top in 2.5 m. Stair corridor and shrine / memorial platforms are
    carved. Noise is small and fades to 0 at the edges."""
    SLOPE = 6.0

    def __init__(self, lay):
        m = lay["mound"]
        self.m = m
        self.outline = [tuple(p) for p in m["outline"]]
        self.top = m["top_height"]
        rw = m["retaining_wall"]
        self.wall = [tuple(p) for p in rw["polyline"]]
        self.wall_h = rw["height"]
        n = len(self.outline)
        self.edges = []
        self.wall_edges = []
        for i in range(n):
            a, b = self.outline[i], self.outline[(i + 1) % n]
            is_wall = any(max(seg_dist(a, self.wall[k], self.wall[k + 1]), seg_dist(b, self.wall[k], self.wall[k + 1])) < 0.05
                          for k in range(len(self.wall) - 1))
            (self.wall_edges if is_wall else self.edges).append((a, b))
        sh = m["shrine"]
        self.shrine = Vector(sh["pos"])
        self.facing = sh["facing"]
        self.stairs_from = Vector(sh["stairs_from"])
        d = self.shrine - self.stairs_from
        self.stair_dir = d.normalized()
        self.stair_run = max(3.0, d.length - 3.6)
        self.stair_top = self.stairs_from + self.stair_dir * self.stair_run
        self.memorial = Vector(m["memorial"]["pos"])
        rng = random.Random("nature:mound:noise")
        self.noise = [(rng.uniform(0.15, 0.4), rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0.1, 0.25)) for _ in range(4)]
        self.h_shrine = self.base(tuple(self.shrine))
        self.h_top_stairs = self.h_shrine  # the steps climb all the way to the shrine platform
        self.h_memorial = self.base(tuple(self.memorial))

    def d_edge(self, p):
        return min(seg_dist(p, a, b) for a, b in self.edges)

    def d_wall(self, p):
        return min(seg_dist(p, a, b) for a, b in self.wall_edges)

    def base(self, p):
        de = self.d_edge(p)
        dw = self.d_wall(p)
        h = self.top * smooth(de / self.SLOPE)
        h = min(h, self.wall_h + (self.top - self.wall_h) * smooth(dw / 2.5))
        nz = sum(a * math.sin(p[0] * f + ph) * math.cos(p[1] * f * 1.3 + ph2) for f, ph, ph2, a in self.noise)
        return max(0.0, h + nz * smooth(min(de, dw) / 4.0))

    def height(self, p):
        if not inside(p, self.outline):
            return 0.0
        h = self.base(p)
        q = Vector(p)
        # flat platform around the shrine and the memorial
        ds = (q - self.shrine).length
        h = h + (self.h_shrine - h) * (1 - smooth((ds - 3.0) / 2.0))
        dm = (q - self.memorial).length
        h = h + (self.h_memorial - h) * (1 - smooth((dm - 1.6) / 1.5))
        # stair corridor: linear ramp from street level to the stair top
        rel = q - self.stairs_from
        t = rel.dot(self.stair_dir)
        lat = abs(rel.x * self.stair_dir.y - rel.y * self.stair_dir.x)
        if -1.0 < t < self.stair_run + 2.0 and lat < 3.0:
            prof = self.h_top_stairs * max(0.0, min(1.0, t / self.stair_run))
            w = (1 - smooth((lat - 1.0) / 2.0)) * (1 - smooth((t - self.stair_run) / 2.0) if t > self.stair_run else 1.0)
            h = h + (prof - 0.05 - h) * w
        return max(0.0, h)

    def clear_spot(self, p):
        """Move a baked tree off the steps, the shrine platform and the memorial (returns the new (x, y))."""
        q = Vector(p)
        rel = q - self.stairs_from
        t = rel.dot(self.stair_dir)
        side = rel.x * self.stair_dir.y - rel.y * self.stair_dir.x
        if -1.0 < t < self.stair_run + 3.0 and abs(side) < 2.6:
            perp = Vector((self.stair_dir.y, -self.stair_dir.x))
            q = q + perp * ((2.6 if side >= 0 else -2.6) - side)
        for c, r in ((self.shrine, 3.4), (self.memorial, 2.4)):
            d = q - c
            if d.length < r:
                q = c + (d.normalized() if d.length > 1e-3 else Vector((1, 0))) * r
        return (round(q.x, 2), round(q.y, 2))

    def wall_top(self, p):
        """Top of the retaining wall at wall point p: the earth height just behind it + 0.12 m coping, at least 0.6 m."""
        return max(0.6, min(self.wall_h, self.top * smooth(self.d_edge(p) / self.SLOPE)) + 0.12)


# ---------------------------------------------------------------- kit mapping + baked ids (Tools/world/materials/nature_baked_ids.json)

BAKED_PATH = os.path.join(wlib.MAT_DIR, "nature_baked_ids.json")

# layout.vegetation kind -> kit pieces; piece = pieces[variant % len(pieces)]; uniform scale = height / model_height,
# clamped to scale_clamp when given (pots and planters should not grow or shrink much).
KIND_TO_KIT = {
    "juniper_column": {"pieces": ["Tree_JuniperColumn"]},
    "pine_niwaki": {"pieces": ["Tree_PineNiwaki"]},
    "weeping_willow": {"pieces": ["Tree_WeepingWillow"]},
    "ginkgo": {"pieces": ["Tree_Ginkgo"]},
    "cherry": {"pieces": ["Tree_Cherry"]},
    "broadleaf": {"pieces": ["Tree_Broadleaf_0", "Tree_Broadleaf_1"]},
    "bamboo": {"pieces": ["Tree_Bamboo"]},
    "shrub": {"pieces": ["Tree_Shrub"]},
    "hedge": {"pieces": ["Tree_Hedge"], "note": "1 m segment along local X; tile along the hedge line, scale = height / model_height"},
    "weeds": {"pieces": ["Tree_Weeds"]},
    "grass_patch": {"pieces": ["Tree_GrassPatch"]},
    "potted": {"pieces": ["Tree_Potted_0", "Tree_Potted_1", "Tree_Potted_2", "Tree_Potted_3"], "scale_clamp": [0.75, 1.3]},
}


def kit_piece_for(item):
    e = KIND_TO_KIT[item["kind"]]
    return e["pieces"][int(item.get("variant", 0)) % len(e["pieces"])]


def kit_scale(item, piece_meta):
    s = item["height"] / piece_meta["model_height"]
    cl = KIND_TO_KIT[item["kind"]].get("scale_clamp")
    if cl:
        s = max(cl[0], min(cl[1], s))
    return s


def _load_baked():
    with open(BAKED_PATH, encoding="utf-8") as f:
        return json.load(f)


def load_baked_ids():
    return _load_baked()["baked_ids"]


def load_kit_meta():
    return _load_baked()["kit"]


# ---------------------------------------------------------------- front-yard walls of the buildings owner (read-only mirror, U1)

def building_frame(b):
    """Local (x, y) of a layout building (front faces local -Y, buildings.py) -> world (x, y)."""
    th = math.radians(180 - b["facing"])
    c, s = math.cos(th), math.sin(th)
    cx, cy = b["center"]
    return lambda lx, ly: (cx + lx * c - ly * s, cy + lx * s + ly * c)


def front_wall_lines(lay):
    """Street-side foot lines of the front-yard block walls that buildings.py builds (front_yard: wall centre at
    local y = -D/2 - yard_depth + 0.25, 0.12 m thick, from -W/2 to W/2; side returns at x = +-(W/2 - 0.06)). Openings
    (gate, parking pad) are not mirrored: tufts there are fine (weeds grow at gate posts too). Returns a list of
    (a, b, outward_normal, kind) with a, b world 2D points on the wall face. Walls that a layout `walls` item replaces
    (buildings.layout_front_has_wall) are still listed: that layout wall stands at the same line."""
    out = []
    for b in lay["buildings"]:
        fr = b.get("front") or {}
        yd = float(b.get("yard_depth", 0.0) or 0.0)
        if fr.get("wall") not in ("block", "block_fence") or yd < 1.0 or b.get("zone") != "core":
            continue
        W, D = b["size"]
        P = building_frame(b)
        yw = -D / 2 - yd + 0.25
        th = math.radians(180 - b["facing"])
        fwd = (math.sin(th), -math.cos(th))  # local -Y (the street side) in world
        out.append((P(-W / 2, yw - 0.06), P(W / 2, yw - 0.06), fwd, fr["wall"]))
        for sx in (-1, 1):  # yard side returns, outer face
            x = sx * (W / 2 - 0.06) + sx * 0.06
            side_n = (math.cos(th) * sx, math.sin(th) * sx)
            out.append((P(x, yw + 0.06), P(x, -D / 2), side_n, "return"))
    return out
