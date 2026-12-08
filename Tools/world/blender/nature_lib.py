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
    "IW_Tree_LeafAtlas": (0.22, 0.30, 0.13), "IW_Tree_PlantAtlas": (0.30, 0.38, 0.16), "IW_Tree_MorningGlory": (0.25, 0.36, 0.15),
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


def tree_broadleaf(mb, rng, base, H, R, style="zelkova", detail=1.0, low=False):
    """Zelkova (vase), round (camphor / oak) or cherry (low umbrella). W§3.5 [V] large broadleaf trees on the mound.
    low=True: crown starts lower (dense wood edge on the mound, reads as one dark mass, W§8)."""
    b = Vector(base)
    if low and style != "cherry":
        zb, zc, rz, vase = 0.16 * H, 0.56 * H, 0.44 * H, 0.15 if style == "zelkova" else 0.0
        r_trunk = 0.022 * H + 0.08
    elif style == "cherry":
        zb, zc, rz, vase = 0.26 * H, H - 0.24 * H, 0.24 * H, 0.0
        r_trunk = 0.03 * H + 0.06
    elif style == "round":
        zb, zc, rz, vase = 0.22 * H, 0.58 * H, 0.42 * H, 0.0
        r_trunk = 0.022 * H + 0.08
    else:
        zb, zc, rz, vase = 0.30 * H, 0.62 * H, 0.38 * H, 0.28
        r_trunk = 0.022 * H + 0.08
    lean = Vector((rng.uniform(-0.04, 0.04), rng.uniform(-0.04, 0.04), 0)) * H
    trunk_top = b + Vector((0, 0, zb)) + lean * 0.5
    tube(mb, [b + Vector((0, 0, -0.15)), b + Vector((0, 0, zb * 0.5)) + lean * 0.2, trunk_top],
         [r_trunk * 1.25, r_trunk, r_trunk * 0.8], 6 if detail >= 1 else 5, "IW_Tree_Bark")
    c = b + Vector((0, 0, zc)) + lean
    nl = 5 if detail >= 1 else 4
    ends = []
    for i in range(nl):
        a = 2 * math.pi * i / nl + rng.uniform(-0.3, 0.3)
        spread = 0.55 if style != "cherry" else 0.75
        ends.append(c + Vector((math.cos(a) * R * spread, math.sin(a) * R * spread, rz * (0.25 if style != "cherry" else -0.1))))
    limbs(mb, rng, trunk_top, ends, r_trunk * 0.6, sides=4 if detail >= 1 else 3, segs=3 if detail >= 1 else 2)
    n_cards = int((520 if detail >= 1 else 300) * (1.0 if style != "cherry" else 0.85))
    size = R * (0.42 if detail >= 1 else 0.52)
    crown(mb, rng, c, R, R * rng.uniform(0.88, 1.0), rz, n_cards, size, QUAD[LEAF_BROAD], vase=vase,
          core_sub=2 if detail >= 1 else 1, flat_bottom=0.45 if style == "cherry" else 0.35)


def tree_ginkgo(mb, rng, base, H, R, detail=1.0):
    """Large old ginkgo (W§3.7, planted 1896): thick trunk, ascending limbs, broad-columnar crown. Green in August."""
    b = Vector(base)
    rt = 0.032 * H + 0.03
    pts = [b + Vector((0, 0, -0.2)), b + Vector((0.05, 0, 0.5)), b + Vector((0.1, 0.05, 0.25 * H)), b + Vector((0.2, 0.1, 0.55 * H)),
           b + Vector((0.25, 0.1, 0.82 * H))]
    tube(mb, pts, [rt * 1.4, rt * 1.05, rt * 0.85, rt * 0.55, rt * 0.25], 8, "IW_Tree_Bark")
    z0 = 0.2 * H
    blobs = [(0.30, 0.78), (0.50, 1.0), (0.70, 0.85), (0.88, 0.5)]
    lump = lump_fn(rng, 0.22)
    for i, (t, rf) in enumerate(blobs):
        zc = z0 + t * (H - z0) * 0.98
        ends = []
        for j in range(2):
            a = rng.uniform(0, 2 * math.pi)
            ends.append(b + Vector((math.cos(a) * R * rf * 0.6, math.sin(a) * R * rf * 0.6, zc + rng.uniform(0, 1.5))))
        limbs(mb, rng, b + Vector((0.15, 0.05, max(zc - 3.0, 2.5))), ends, rt * 0.4, sides=4, segs=3)
        rz = (H - z0) * 0.22
        crown(mb, rng, b + Vector((0.15, 0.08, zc)), R * rf, R * rf * 0.92, rz * (1.25 if i == len(blobs) - 1 else 1.0),
              int(140 * (rf + 0.2) * (1 if detail >= 1 else 0.6)), R * 0.36, QUAD[LEAF_GINKGO], lump=lump, core_sub=1)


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


def tree_shrub(mb, rng, base, H, R, detail=1.0, rect=None):
    b = Vector(base)
    crown(mb, rng, b + Vector((0, 0, H * 0.5)), R * 0.92, R * 0.85, H * 0.5, int(70 * detail) + 10, max(0.45, R * 0.5),
          rect or QUAD[LEAF_BROAD], zbias=-0.4, core_scale=0.82, flat_bottom=0.6)


def tree_juniper(mb, rng, base, H, R):
    """Clipped columnar Kaizuka juniper (W§3.1 [V]): flame-shaped twisted column, dense, clipped almost to the ground."""
    b = Vector(base)
    sides, rings = 10, 12
    ph = rng.uniform(0, 6.28)
    tw = rng.uniform(7, 10)

    def rad(t, th):
        r = R * (0.72 + 0.28 * math.sin(math.pi / 2 * min(t / 0.3, 1.0))) * max(0.0, 1 - t ** 2.4) ** 0.75
        return r * (1 + 0.17 * math.sin(3 * th + tw * t + ph) + 0.06 * math.sin(7 * th - 5 * t))
    grid = []
    for i in range(rings):
        t = 0.02 + 0.98 * i / (rings - 1)
        row = []
        for j in range(sides + 1):
            th = 2 * math.pi * j / sides
            r = rad(t, th) if i < rings - 1 else 0.0
            p = b + Vector((math.cos(th) * r, math.sin(th) * r, t * H))
            row.append((mb.v(p), (math.cos(th), math.sin(th), 0.25), (R * th, t * H)))
        grid.append(row)
    for i in range(rings - 1):
        for j in range(sides):
            a, bb, c, d = grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]
            mb.face([a[0], bb[0], c[0], d[0]], [a[2], bb[2], c[2], d[2]], "IW_Tree_FoliageCore", [a[1], bb[1], c[1], d[1]])
    for k in range(150):
        t = rng.uniform(0.04, 0.93) ** 0.9
        th = rng.uniform(0, 2 * math.pi)
        r = rad(t, th) + rng.uniform(0.02, 0.1)
        p = b + Vector((math.cos(th) * r, math.sin(th) * r, t * H))
        out = Vector((math.cos(th), math.sin(th), 0.35 * t))
        n = (out + rand_dir(rng) * 0.4).normalized()
        s = rng.uniform(0.38, 0.55) * (1 - 0.4 * t)
        card(mb, p, n, s, s * 1.25, QUAD[LEAF_JUNIPER], "IW_Tree_LeafAtlas", roll=rng.uniform(-0.35, 0.35) + 0.3 * math.sin(tw * t), ln=out)


def tree_pine(mb, rng, base, H, R):
    """Clipped cloud-pruned pine (niwaki, W§3.6 [V]): S-curved trunk, horizontal limbs ending in flat foliage pads."""
    b = Vector(base)
    sway = rng.uniform(0, 6.28)
    tp = [b + Vector((0.18 * math.sin(sway + t * 3.2) * (t > 0), 0.12 * math.cos(sway + t * 2.5) * (t > 0), t * (H - 0.35)))
          for t in (0, 0.25, 0.5, 0.75, 1.0)]
    tp[0] = b + Vector((0, 0, -0.1))
    tube(mb, tp, [0.12, 0.10, 0.08, 0.06, 0.04], 6, "IW_Tree_Bark")

    def trunk_at(z):
        t = max(0.0, min(1.0, z / (H - 0.35)))
        i = min(int(t * 4), 3)
        return tp[i].lerp(tp[i + 1], t * 4 - i)
    pads = []
    a = rng.uniform(0, 6.28)
    for i in range(5):
        z = 0.32 * H + i * 0.11 * H + rng.uniform(-0.05, 0.05) * H
        a += 2.4 + rng.uniform(-0.3, 0.3)
        reach = (R - 0.35) * rng.uniform(0.55, 1.0) * (1 - 0.35 * i / 4)
        pads.append((trunk_at(z - 0.12), Vector((math.cos(a) * reach, math.sin(a) * reach, 0.12)) + trunk_at(z - 0.12),
                     rng.uniform(0.38, 0.55) * (1 - 0.25 * i / 4)))
    pads.append((None, tp[-1] + Vector((0, 0, 0.12)), 0.5))
    for st, pc, pr in pads:
        if st is not None:
            mid = st.lerp(pc, 0.5) + Vector((0, 0, rng.uniform(-0.12, 0.05)))
            tube(mb, [st, mid, pc - Vector((0, 0, 0.08))], [0.05, 0.04, 0.03], 4, "IW_Tree_Bark")
        lump = lump_fn(rng, 0.12)
        th = pr * 0.42
        blob(mb, pc, pr, pr * 0.9, th, "IW_Tree_FoliageCore", sub=1, lump=lump)
        for k in range(16):
            d = rand_dir(rng, -0.1, 1.0)
            p = pc + Vector((d.x * pr * 0.95, d.y * pr * 0.85, d.z * th * 1.05))
            n = (Vector((d.x * 0.6, d.y * 0.6, 1.2)) + rand_dir(rng) * 0.3).normalized()
            s = pr * rng.uniform(0.75, 1.0)
            card(mb, p, n, s, s * 0.8, QUAD[LEAF_PINE], "IW_Tree_LeafAtlas", roll=rng.uniform(-0.5, 0.5), ln=(0, 0, 1))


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
    b = Vector(base)
    for k in range(clumps):
        a = rng.uniform(0, 2 * math.pi)
        r = R * 0.8 * math.sqrt(rng.random())
        p = b + Vector((math.cos(a) * r, math.sin(a) * r, 0))
        h = H * rng.uniform(0.5, 1.0)
        q = PLANT_GRASS if grass or rng.random() < 0.3 else PLANT_WEEDS
        tuft(mb, rng, p, h, h * rng.uniform(0.8, 1.2), QUAD[q])


def hedge(mb, rng, L=1.0, H=1.0, D=0.6):
    """1 m clipped hedge segment along X (front faces -Y), tiles end to end."""
    hx, hy = L / 2, D / 2 - 0.06
    add_box(mb, (0, 0, (H - 0.05) / 2), (L, D - 0.12, H - 0.05), "IW_Tree_FoliageCore", scale=2.0)
    rect = QUAD[LEAF_BROAD]
    for k in range(14):
        p = Vector((rng.uniform(-hx, hx), rng.uniform(-hy, hy), H - 0.08))
        card(mb, p, (rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), 1), 0.42, 0.42, rect, "IW_Tree_LeafAtlas",
             roll=rng.uniform(-3, 3), ln=(0, 0, 1), up_hint=(1, 0, 0))
    for side in (-1, 1):
        for k in range(12):
            p = Vector((rng.uniform(-hx, hx), side * (hy + 0.02), rng.uniform(0.12, H - 0.15)))
            card(mb, p, (rng.uniform(-0.3, 0.3), side, rng.uniform(-0.2, 0.3)), 0.42, 0.42, rect, "IW_Tree_LeafAtlas",
                 roll=rng.uniform(-3, 3), ln=(0, side, 0.4))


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
