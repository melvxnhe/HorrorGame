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
import winding  # noqa: E402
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


def _leaf(name, trans=0.7, sway=0.04, var=0.5, inside=0.35, color=(1, 1, 1)):
    """Leaf / blade / vine cards: own shader IW/Foliage (graphics loop GR-4): light through the leaf, one card = both sides, wind."""
    d = _m(color, tex(name), cutout=True, smooth=0.0)
    d["shader"] = "IW/Foliage"
    d["props"] = {"_Trans": trans, "_Sway": sway, "_Variation": var, "_Inside": inside, "_TransTint": [0.95, 1.0, 0.60, 1.0]}
    return d


# Colours are sRGB 0-1 and multiply the albedo texture (Standard shader), so textured materials use near-white tints.
MATERIALS = {
    # foliage (cutout = alpha-tested cards; shader IW/Foliage, cutoff 0.5)
    "IW_Tree_LeafAtlas": _leaf("LeafAtlas"),
    "IW_Tree_PlantAtlas": _leaf("PlantAtlas", sway=0.03),
    "IW_Tree_MorningGlory": _leaf("MorningGlory", sway=0.0),
    # U1: August road-edge weeds by species + moss / rosette ground cards (4 x 2 cells, WEED rects)
    "IW_Nature_WeedAtlas": _leaf("WeedAtlas", sway=0.05),
    "IW_Tree_FoliageCore": _m((0.85, 0.85, 0.85), tex("FoliageDense"), tiling=(0.5, 0.5), smooth=0.05),
    "IW_Tree_Bark": _m((0.72, 0.70, 0.68), tex("Bark"), tex("Bark").replace("_Color", "_Normal"), smooth=0.05),
    "IW_Tree_BambooCulm": _m((1, 1, 1), tex("BambooCulm"), tiling=(2.0, 2.86), smooth=0.35),
    # potted plants (W§6 [I])
    "IW_Tree_PotTerracotta": _m((0.55, 0.30, 0.20), smooth=0.15),
    "IW_Tree_PotPlastic": _m((0.20, 0.27, 0.22), smooth=0.35),
    "IW_Tree_String": _m((0.80, 0.80, 0.74), smooth=0.1),
    "IW_Tree_Stick": _m((0.55, 0.48, 0.32), smooth=0.2),
    # ground (soft ground only; asphalt and paving are the streets owner's)
    "IW_Nature_LeafLitter": dict(_m((1, 1, 1), tex("LeafLitter"), tiling=(0.5, 0.5), smooth=0.05), surface="Grass"),       # surface: footsteps (R5A-1)
    "IW_Nature_Soil": _m((1, 1, 1), tex("Soil"), tiling=(0.5, 0.5), smooth=0.05),
    "IW_Nature_DirtGrass": _m((1, 1, 1), tex("DirtGrass"), tiling=(0.25, 0.25), smooth=0.05),
    "IW_Nature_Gravel": _m((0.8, 0.8, 0.78), tex("Gravel"), tiling=(1, 1), smooth=0.12),
    "IW_Nature_MossGround": _m((1, 1, 1), tex("MossGround"), tiling=(0.5, 0.5), smooth=0.05),
    "IW_Nature_Grass": _m((0.80, 0.82, 0.72), GRASS004 + "/Grass004_1K-JPG_Color.jpg",
                          GRASS004 + "/Grass004_1K-JPG_NormalGL.jpg", tiling=(0.5, 0.5), smooth=0.05),
    # mound structures (W§3.5)
    "IW_Nature_RetainingWall": _m((1, 1, 1), tex("RetainingWall"), tiling=(0.125, 0.25), smooth=0.1),
    "IW_Nature_Plaque": _m((1, 1, 1), tex("Plaque"), smooth=0.45, metal=0.6),
    # a bill that has hung there since last summer: a sheet of the notice board's picture, yellowed (nature_mound.wall_things, FR-453; no new texture)
    "IW_Nature_Bill": _m((0.60, 0.555, 0.46), TEX + "/Streets_Sign_Notice/Streets_Sign_Notice_Color.png", smooth=0.05),
    "IW_Nature_Stone": _m((1, 1, 1), tex("Stone"), smooth=0.15),
    # fill pass U2 (Tools/world/fill/PLAN.md nature): garden plants, crops, curtains, ivy (GARDEN cells), yard ground, pots
    "IW_Nature_GardenAtlas": _leaf("GardenAtlas", sway=0.02),
    "IW_Nature_Yard": dict(_m((1, 1, 1), tex("Yard"), tiling=(0.5, 0.5), smooth=0.08), surface="Grass"),
    "IW_Nature_ConcretePad": _m((1, 1, 1), tex("ConcretePad"), tiling=(0.5, 0.5), smooth=0.12),
    "IW_Nature_SoilDry": _m((1, 1, 1), tex("SoilDry"), tiling=(0.5, 0.5), smooth=0.05),
    "IW_Nature_TreeGrate": _m((1, 1, 1), tex("TreeGrate"), smooth=0.25, metal=0.3),
    "IW_Nature_Styrofoam": _m((0.76, 0.76, 0.72), smooth=0.1),
    "IW_Nature_PotOrange": _m((0.66, 0.40, 0.24), smooth=0.35),
    "IW_Nature_PotGreen": _m((0.38, 0.48, 0.34), smooth=0.35),
    "IW_Nature_PotCream": _m((0.80, 0.78, 0.72), smooth=0.35),     # RESEARCH_U2 1: white / cream plastic #DCD8CC, dirtied
    "IW_Nature_PotGrey": _m((0.54, 0.54, 0.52), smooth=0.3),       # grey #8A8A84
    "IW_Nature_PlantGreen": _m((0.32, 0.44, 0.20), smooth=0.1),
    "IW_Nature_GardenPole": _m((0.32, 0.50, 0.32), smooth=0.4),
    "IW_Nature_Brick": _m((0.58, 0.38, 0.28), smooth=0.1),
    # U2 round 2 (review nature S1): street / plaza trees get their own lighter leaves (U1 trees keep IW_Tree_LeafAtlas, 0.20)
    # inside 0.2 (others 0.35): a street tree has one light probe for the whole crown; a darker core keeps its volume beside a lamp (C4B-3, FR-560)
    "IW_Tree_StreetLeafAtlas": _leaf("StreetLeafAtlas", inside=0.20),
    # graphics loop: the leaves of the grown trees on the mound and in the gardens (same atlas as the street trees, darker: old evergreen wood)
    "IW_Tree_WoodLeafAtlas": _leaf("StreetLeafAtlas", color=(0.82, 0.76, 0.66)),
    # kudzu, goldenrod / horseweed, susuki, sasa, fern, aoki, yatsude, palm fan (4 x 2 cells, WILD rects)
    "IW_Nature_WildAtlas": _leaf("WildAtlas", sway=0.05),
    # graphics loop r2: the shrine (trim sheet, nature_shrine.py); paper, cloth and bell rope move in the wind; the burning paper lantern and the
    # paper behind the lattice doors (name prefix IW_Lamp_Lantern: IwWorldConfig.DayNoEmissionPrefixes switches it off by day)
    "IW_Nature_Shrine": dict(_m((1, 1, 1), tex("ShrineAtlas"), tex("ShrineAtlas").replace("_Color", "_Normal"), smooth=0.12), surface="Paving"),
    "IW_Nature_ShrineCloth": dict(_leaf("ShrineAtlas", trans=0.55, sway=0.05, var=0.0, inside=0.5), props={"_Trans": 0.55, "_Sway": 0.05, "_Variation": 0.0, "_Inside": 0.5, "_TransTint": [1.0, 0.95, 0.85, 1.0]}),
    "IW_Lamp_LanternShrine": dict(_m((0.55, 0.50, 0.42), tex("ShrineAtlas"), smooth=0.05, emission=[0.80, 0.55, 0.32]), emissionTex=tex("ShrineAtlas")),
    "IW_Tree_StreetFoliageCore": _m((1.0, 1.0, 1.0), tex("FoliageDense"), tiling=(0.5, 0.5), smooth=0.05),
}

# Materials of the plant families (Tools/world/plants/pl_common.py): known to the mesh builder here, written to files of their own, not to nature.json
EXTRA = {}

# Preview-only colour when a texture is absent / for wlib.mat viewport colour
PREVIEW_COLOR = {
    "IW_Tree_LeafAtlas": (0.22, 0.30, 0.13), "IW_Tree_PlantAtlas": (0.30, 0.38, 0.16), "IW_Nature_WeedAtlas": (0.28, 0.35, 0.15), "IW_Tree_MorningGlory": (0.25, 0.36, 0.15),
    "IW_Tree_FoliageCore": (0.12, 0.17, 0.08), "IW_Tree_Bark": (0.27, 0.24, 0.21), "IW_Tree_BambooCulm": (0.35, 0.42, 0.18),
    "IW_Nature_LeafLitter": (0.22, 0.17, 0.11), "IW_Nature_Soil": (0.24, 0.19, 0.13), "IW_Nature_DirtGrass": (0.28, 0.27, 0.19),
    "IW_Nature_Grass": (0.25, 0.32, 0.14), "IW_Nature_RetainingWall": (0.62, 0.62, 0.60), "IW_Nature_Plaque": (0.30, 0.24, 0.15),
    "IW_Nature_Stone": (0.50, 0.50, 0.48),
    "IW_Nature_GardenAtlas": (0.30, 0.40, 0.18), "IW_Nature_Yard": (0.47, 0.44, 0.39), "IW_Nature_ConcretePad": (0.59, 0.59, 0.57),
    "IW_Nature_SoilDry": (0.27, 0.21, 0.15), "IW_Nature_TreeGrate": (0.37, 0.34, 0.30),
    "IW_Tree_StreetLeafAtlas": (0.30, 0.37, 0.12), "IW_Tree_WoodLeafAtlas": (0.22, 0.28, 0.10), "IW_Nature_WildAtlas": (0.26, 0.34, 0.13), "IW_Tree_StreetFoliageCore": (0.15, 0.20, 0.10),
    "IW_Nature_Shrine": (0.4, 0.38, 0.35), "IW_Nature_ShrineCloth": (0.8, 0.8, 0.75), "IW_Lamp_LanternShrine": (0.9, 0.7, 0.4),
}


def write_registry():
    path = os.path.join(wlib.MAT_DIR, "nature.json")
    os.makedirs(wlib.MAT_DIR, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(MATERIALS, f, indent=1, ensure_ascii=False, sort_keys=True)
        f.write("\n")
    return path


# materials of the other registries (buildings.json, streets.json) that nature meshes use too, with their colour for the preview
BORROWED = {"IW_Bldg_WallMarks": (0.45, 0.44, 0.42), "IW_Bldg_PipeGrey": (0.55, 0.54, 0.51), "IW_Pole_Plates": (0.85, 0.85, 0.85), "IW_Grate_Steel": (0.2, 0.2, 0.2),
            "IW_Pit_Dark": (0.01, 0.01, 0.01), "IW_Rail_Wire": (0.12, 0.1, 0.08)}


def material(name):
    if name in BORROWED:
        return wlib.mat(name, BORROWED[name])
    assert name in MATERIALS or name in EXTRA, name
    col = PREVIEW_COLOR.get(name) or tuple((MATERIALS.get(name) or EXTRA[name])["color"])
    return wlib.mat(name, col)


# ---------------------------------------------------------------- mesh builder

class MB:
    """Collects polygons with per-loop UVs, a material name per face, optional per-loop custom normals and optional per-loop vertex
    colours (IW/Foliage: R = openness, G = 1 - wind, B = 1 - yellowing, optional A = phase of the branch; None = white)."""

    def __init__(self):
        self.co, self.faces, self.uvs, self.mats, self.lnor, self.cols = [], [], [], [], [], []

    def v(self, p):
        self.co.append((float(p[0]), float(p[1]), float(p[2])))
        return len(self.co) - 1

    def face(self, idx, uv, mat, ln=None, col=None):
        assert len(idx) == len(uv) >= 3
        self.faces.append(list(idx))
        self.uvs.append(list(uv))
        self.mats.append(mat)
        self.lnor.append(ln)
        self.cols.append(col)

    def tris(self):
        return sum(len(f) - 2 for f in self.faces)

    def extend(self, other):
        off = len(self.co)
        self.co += other.co
        for f, u, m, n, c in zip(other.faces, other.uvs, other.mats, other.lnor, other.cols):
            self.face([i + off for i in f], u, m, n, c)

    def to_object(self, name, collection=None):
        winding.check(name, self.co, self.faces, self.mats, self.lnor, one_sheet, winding.ground)          # R4V-6: no part of a chunk or kit piece looks inwards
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
        if any(c is not None for c in self.cols):      # raw bytes 0-255 (the FBX exporter writes color_srgb unchanged)
            flat = []
            for f, c in zip(self.faces, self.cols):
                if c is None:
                    flat += [1.0, 1.0, 1.0, 1.0] * len(f)
                elif isinstance(c[0], (int, float)):
                    flat += [c[0], c[1], c[2], c[3] if len(c) > 3 else 1.0] * len(f)
                else:
                    for x in c:
                        flat += [x[0], x[1], x[2], x[3] if len(x) > 3 else 1.0]
            me.color_attributes.new("Col", "BYTE_COLOR", "CORNER").data.foreach_set("color_srgb", flat)
        me.update()
        for m in names:
            me.materials.append(material(m))
        ob = bpy.data.objects.new(name, me)
        (collection or bpy.context.scene.collection).objects.link(ob)
        return ob


_split_cells = wlib.split_cells


def _split_cells_with_colours(ob, *a, **kw):
    """wlib.split_cells keeps UV layers but not vertex colours: carry them through as two UV layers (wlib is shared, so it is wrapped here,
    for the nature scripts only)."""
    col = ob.data.color_attributes.get("Col")
    if col is None:
        return _split_cells(ob, *a, **kw)
    import numpy as np
    c = np.empty(len(ob.data.loops) * 4, np.float32)
    col.data.foreach_get("color_srgb", c)
    c = c.reshape(-1, 4)
    for name, k in (("ColRG", (0, 1)), ("ColB", (2, 3))):
        ob.data.uv_layers.new(name=name).data.foreach_set("uv", c[:, k].ravel())
    parts = _split_cells(ob, *a, **kw)
    for o in parts:
        uv = o.data.uv_layers
        q = np.empty((2, len(o.data.loops) * 2), np.float32)
        for i, name in enumerate(("ColRG", "ColB")):
            uv[name].data.foreach_get("uv", q[i])
        c = np.concatenate([q[0].reshape(-1, 2), q[1].reshape(-1, 2)], 1)
        for name in ("ColB", "ColRG"):
            uv.remove(uv[name])
        o.data.color_attributes.new("Col", "BYTE_COLOR", "CORNER").data.foreach_set("color_srgb", c.ravel())
    return parts


wlib.split_cells = _split_cells_with_colours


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
# U2 Nature_GardenAtlas (2048 x 2048, 4 x 4 cells of 512; nature_fill_textures.py): cell i column i % 4, row i // 4 (row 0 = top)
GARDEN = {i: ((i % 4) * 0.25 + 4.0 / 2048, 0.75 - (i // 4) * 0.25 + 4.0 / 2048, (i % 4) * 0.25 + 0.25 - 4.0 / 2048, 1.0 - (i // 4) * 0.25 - 4.0 / 2048)
          for i in range(16)}
(G_MARIGOLD, G_SALVIA, G_PETUNIA, G_BEDTOP, G_SUNHEAD, G_SUNLEAF, G_EGGPLANT, G_TOMATO, G_CUCUMBER, G_TARO, G_TALLWEED, G_TALLGRASS,
 G_IVY, G_MGCURTAIN, G_GOYACURTAIN, G_NET) = range(16)
# graphics loop Nature_WildAtlas (2048 x 1024, 4 x 2 cells; nature_wild_textures.py); cell 1 holds two tall plants in half-width columns
WILD = dict(WEED)
W_KUDZU, W_TALL, W_SUSUKI, W_SASA, W_FERN, W_AOKI, W_YATSUDE, W_PALM = range(8)
_t = WILD[W_TALL]
WILD_GOLD, WILD_HORSE = (_t[0], _t[1], (_t[0] + _t[2]) / 2, _t[3]), ((_t[0] + _t[2]) / 2, _t[1], _t[2], _t[3])
# U1 round 2: the juniper quadrant holds two flame tufts in half-width cells (nature_textures.q_juniper)
JUNIPER_TUFT = ((QUAD[LEAF_JUNIPER][0], QUAD[LEAF_JUNIPER][1], 0.75 - INSET, QUAD[LEAF_JUNIPER][3]),
                (0.75 + INSET, QUAD[LEAF_JUNIPER][1], QUAD[LEAF_JUNIPER][2], QUAD[LEAF_JUNIPER][3]))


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


def one_sheet(mat):
    """True for the materials of the IW/Foliage shader: Cull Off, so a card is emitted once (GR-4)."""
    return (MATERIALS.get(mat) or EXTRA.get(mat) or {}).get("shader") == "IW/Foliage"


# default vertex colours of a card that stands on the ground (anchor 0, weeds, grass, flowers): the base sits in the shade of its
# neighbours and does not move, the tips are free and take the wind
STAND_BASE, STAND_TIP = (0.25, 1.0, 1.0), (1.0, 0.15, 1.0)


def card(mb, c, n, w, h, rect, mat, roll=0.0, ln=None, anchor=0.5, up_hint=None, double=True, col=None):
    """Alpha card centred at c (anchor 0.5) or hanging/standing from its edge, facing n. One quad for IW/Foliage materials (both sides
    from one sheet), a second sheet behind for Standard materials. col: one colour or 4 (bottom 2, top 2), see MB."""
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
    if col is None and anchor < 0.05 and up.z > 0.3 and one_sheet(mat):
        col = [STAND_BASE, STAND_BASE, STAND_TIP, STAND_TIP]
    mb.face([mb.v(q) for q in p], uv, mat, lnv, col)
    if double and not one_sheet(mat):  # back face: own verts, 1 mm behind (Unity culls it from the front; keeps ray tracers unambiguous)
        nb = right.cross(up).normalized() * -0.001
        mb.face([mb.v(q + nb) for q in reversed(p)], list(reversed(uv)), mat, lnv if ln is not None else tuple(-n))


def quad_pts(mb, pts, uv, mat, ln, double=True):
    pts = [Vector(q) for q in pts]
    mb.face([mb.v(q) for q in pts], uv, mat, ln)
    if double and not one_sheet(mat):
        nb = poly_normal(pts) * -0.001
        mb.face([mb.v(q + nb) for q in reversed(pts)], list(reversed(uv)), mat, (-ln[0], -ln[1], ln[2]) if isinstance(ln[0], (int, float)) else ln)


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


# U1 round 3: willow strand cards use the to-scale columns of the PlantAtlas willow cell (nature_textures.q_willow): column k of the
# q3 quadrant holds hanging branchlets up to WILLOW_COLS[k] x WILLOW_LC metres long, WILLOW_WC metres wide, hanging from the top.
WILLOW_LC = 3.2
WILLOW_WC = 0.30
WILLOW_COLS = (1.0, 0.8, 0.55, 0.32)


def _willow_rect(rng, L):
    """UV rect of the willow column whose longest strand best fits a card of length L (stretch 0.8-1.25), randomly mirrored;
    v covers only the drawn length of that column, so short cards keep the leaf shape."""
    fr = max(L, 0.05) / WILLOW_LC
    k = min(range(4), key=lambda i: abs(math.log(fr / WILLOW_COLS[i])))
    u0 = 0.5 + 0.125 * k + 3.0 / 2048
    u1 = 0.5 + 0.125 * (k + 1) - 3.0 / 2048
    v1 = 0.5 - INSET
    v0 = v1 - (0.5 - 2 * INSET) * WILLOW_COLS[k]
    if rng.random() < 0.5:
        u0, u1 = u1, u0
    return (u0, v0, u1, v1)


def _bez(p0, p1, p2, p3, n):
    return [p0 * (1 - t) ** 3 + p1 * 3 * (1 - t) ** 2 * t + p2 * 3 * (1 - t) * t * t + p3 * t ** 3
            for t in (i / n for i in range(n + 1))]


def _gnarl(rng, pts, amp):
    """Smooth lateral wander along a polyline (two harmonics, zero at the start): old wood is never straight, never kinked."""
    n = len(pts) - 1
    a1 = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.5, 0.5)))
    a2 = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.5, 0.5)))
    ph = rng.uniform(0, 6.28)
    out = []
    for i, p in enumerate(pts):
        t = i / max(n, 1)
        out.append(p + (a1 * math.sin(math.pi * t) + a2 * math.sin(2 * math.pi * t + ph) * t * 0.6) * amp)
    return out


def _along(pts, f):
    """Point and unit tangent at fraction f (0-1) of a polyline's length."""
    seg = [(pts[i + 1] - pts[i]).length for i in range(len(pts) - 1)]
    x = f * sum(seg)
    for i, sl in enumerate(seg):
        if x <= sl or i == len(seg) - 1:
            t = min(1.0, x / max(sl, 1e-6))
            return pts[i].lerp(pts[i + 1], t), (pts[i + 1] - pts[i]).normalized()
        x -= sl


def _flat(v):
    v = Vector((v.x, v.y, 0.0))
    return v.normalized() if v.length > 1e-4 else Vector((1, 0, 0))


def tree_willow(mb, rng, base, H, R, detail=1.0):
    """Old weeping willow, shidare-yanagi (museum forecourt, W§3.6 [V]; Salix babylonica).
    U1 round 3 (REVIEW_U1_2 Nature 1: round 2 read as tents / curtains hung on thin straight rails): a thick leaning gnarled bole
    (about 0.5 m across at 1 m, flared foot with root buttresses, twisted fissures, burls) swells into a knuckle at about 2.2 m;
    3-4 heavy scaffold limbs arch up and out on smooth bezier curves (wandering, no polyline kinks); each throws 3-4 secondary
    limbs that rise and arch over, and those carry short tertiary hangers. The foliage is many thin pendulous branchlets: streams of
    2-4 bent strand cards (a strand card = one to-scale column of the willow cell: 4-5 shoots with gaps, ragged ends) hang from
    the outer parts of the hangers and secondaries, so strands start at many heights; each stream has its own length (ragged
    hem, from 0.3 m above the ground to short tufts high up) and its own sway (most lean with one breeze, about a third swing
    their own way); cards in a stream fan out and twist. Short arching shoots over the limb tops give the rounded dome, and a few
    epicormic sprouts hang from the knuckle. No opaque core (sky and the trunk show through the gaps between streams)."""
    b = Vector(base)
    full = detail >= 1
    s_ = H / 6.0
    Z = Vector((0, 0, 1))
    # ---- bole: leaning, S-curved, flared and fissured
    la = rng.uniform(0, 2 * math.pi)
    ld = Vector((math.cos(la), math.sin(la), 0))
    sd = Vector((-ld.y, ld.x, 0))
    fz = 0.36 * H
    knuckle = b + ld * 0.5 * s_ + Z * fz
    ctrl = [b - Z * 0.12, b + Z * 0.35 * s_ + ld * 0.03 * s_, b + ld * 0.15 * s_ + sd * 0.06 * s_ + Z * 0.95 * s_,
            b + ld * 0.34 * s_ - sd * 0.05 * s_ + Z * 1.6 * s_, knuckle, knuckle + ld * 0.04 * s_ + Z * 0.32 * s_]
    pts = []
    for i in range(len(ctrl) - 1):      # Catmull-Rom through the control points, about 0.2 m rings
        p0, p1, p2, p3 = ctrl[max(i - 1, 0)], ctrl[i], ctrl[i + 1], ctrl[min(i + 2, len(ctrl) - 1)]
        n = max(2, int((p2 - p1).length / 0.2))
        for k in range(n):
            t = k / n
            pts.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    pts.append(ctrl[-1])
    rt = 0.245 * s_
    rad = []
    for p in pts:
        z = p.z - b.z
        r = rt * (1.0 + 0.32 * math.exp(-max(z, 0.0) / 0.4)) + rt * 0.28 * math.exp(-((z - fz + 0.1) / 0.32) ** 2)
        if z > fz + 0.05:
            r *= max(0.25, 1 - (z - fz - 0.05) / 0.3)       # the knuckle closes under the scaffold roots
        rad.append(r)
    bumps = [(rng.uniform(0, 6.28), rng.uniform(0.3, fz), rng.uniform(0.08, 0.2), rng.uniform(0.18, 0.4)) for _ in range(9)]
    butt = [la + math.pi + rng.uniform(-0.4, 0.4)] + [rng.uniform(0, 6.28) for _ in range(3)]

    def mod_z(z, th):
        m = 1.0 + 0.055 * math.sin(11 * th + z * 2.4) + 0.03 * math.sin(5 * th - z * 1.4)      # twisted fissures
        for t0, z0, a, w in bumps:
            dth = math.atan2(math.sin(th - t0), math.cos(th - t0))
            m += a * math.exp(-(dth / 0.5) ** 2 - ((z - z0) / w) ** 2)
        if z < 0.8:
            k = max(0.0, 1 - max(z, 0.0) / 0.8) ** 1.6
            m += 0.34 * k * sum(max(0.0, math.cos(th - t0)) ** 6 for t0 in butt)
        return m
    tube_mod(mb, pts, rad, 14 if full else 10, "IW_Tree_Bark", lambda i, th: mod_z(pts[i].z - b.z, th))
    axis = Vector((knuckle.x, knuckle.y, 0))

    def radial(p):
        return _flat(Vector((p.x, p.y, 0)) - axis)

    def hdist(p):
        return (Vector((p.x, p.y, 0)) - axis).length
    # ---- scaffold limbs: heavy, arching up and out
    hangers = []          # (polyline, f_lo, f_hi, weight): where strand streams hang from
    tops = []             # (polyline, f_lo, f_hi): where the arching dome shoots stand
    secs = []
    nsc = 4 if full else 3
    a0 = la + rng.uniform(-0.3, 0.3)
    for i in range(nsc + 1):       # nsc spreading scaffolds and one near-upright leader that fills the top of the dome
        lead = i == nsc
        az = a0 + 2 * math.pi * i / nsc + rng.uniform(-0.35, 0.35)
        dh = Vector((math.cos(az), math.sin(az), 0))
        el = math.radians(rng.uniform(74, 82) if lead else rng.uniform(48, 66))
        S0 = knuckle + dh * 0.06 * s_ - Z * rng.uniform(0.0, 0.2) * s_
        E = Vector((axis.x, axis.y, b.z)) + dh * (rng.uniform(0.3, 0.6) if lead else rng.uniform(1.0, 1.6)) * s_ \
            + Z * rng.uniform(0.86, 0.93) * H
        Ls = (E - S0).length
        t0 = dh * math.cos(el) + Z * math.sin(el)
        tE = (dh * 0.85 + Z * 0.25).normalized()
        sc = _gnarl(rng, _bez(S0, S0 + t0 * Ls * 0.42, E - tE * Ls * 0.38, E, 9 if full else 6), 0.09 * s_)
        r0 = rng.uniform(0.13, 0.16) * s_ * (0.75 if lead else 1.0)
        tube(mb, sc, [r0 * (1.25 - 0.25 * min(1, k / 2)) * (1 - 0.62 * k / (len(sc) - 1)) for k in range(len(sc))],
             7 if full else 6, "IW_Tree_Bark")
        tops.append((sc, 0.62, 1.0))
        hangers.append((sc, 0.6, 1.0, 0.7))
        # secondary limbs: rise, arch over and droop outwards; the last one continues the scaffold tip
        ns = (2 if lead else 3) if full else 2
        fs = sorted(rng.uniform(0.38, 0.92) for _ in range(ns)) + [1.0]
        sgn = rng.choice((-1, 1))
        for j, f in enumerate(fs):
            q0, tg = _along(sc, f)
            if f < 1.0:
                sgn = -sgn
                az2 = math.atan2(dh.y, dh.x) + sgn * rng.uniform(0.35, 1.1)
                el2 = math.radians(rng.uniform(22, 50))
                L2 = rng.uniform(1.2, 2.0) * s_
            else:
                az2 = math.atan2(dh.y, dh.x) + rng.uniform(-0.25, 0.25)
                el2 = math.radians(rng.uniform(5, 25))
                L2 = rng.uniform(1.4, 2.1) * s_
            d2 = Vector((math.cos(az2), math.sin(az2), 0))
            Q3 = q0 + d2 * L2 * 0.82 + Z * rng.uniform(-0.25, 0.12) * L2
            reach = hdist(Q3)
            if reach > 0.86 * R:                               # stay inside the crown radius
                Q3 = Q3 - radial(Q3) * (reach - 0.86 * R)
            t0 = (d2 * math.cos(el2) + Z * math.sin(el2)).normalized()
            tE = (d2 * 0.55 - Z * 0.8).normalized()
            L2 = (Q3 - q0).length
            sp = _gnarl(rng, _bez(q0, q0 + t0 * L2 * 0.45, Q3 - tE * L2 * 0.3, Q3, 6 if full else 4), 0.05 * s_)
            rr = r0 * (0.5 if f < 1 else 0.42) * (1 - 0.55 * f)
            tube(mb, sp, [max(0.011, rr * (1 - 0.75 * k / (len(sp) - 1))) for k in range(len(sp))], 4,
                 "IW_Tree_Bark")
            secs.append(sp)
            hangers.append((sp, 0.35, 1.0, 1.0))
            tops.append((sp, 0.0, 0.55))
    # tertiary hangers: short arcs off the secondaries, rising a little, then over and down
    for sp in secs:
        for k in range(rng.randint(2, 3) if full else 1):
            q0, tg = _along(sp, rng.uniform(0.2, 0.85))
            d3 = _flat(_rot(_flat(tg), Z, rng.choice((-1, 1)) * rng.uniform(0.4, 1.2)) + radial(q0) * 0.6)
            el3 = math.radians(rng.uniform(5, 30))
            L3 = rng.uniform(0.5, 1.1) * s_
            Q3 = q0 + d3 * L3 * 0.85 - Z * rng.uniform(0.0, 0.3) * L3
            if hdist(Q3) > 0.92 * R:
                Q3 = Q3 - radial(Q3) * (hdist(Q3) - 0.92 * R)
            t0 = (d3 * math.cos(el3) + Z * math.sin(el3)).normalized()
            tw = _bez(q0, q0 + t0 * L3 * 0.45, Q3 + Z * L3 * 0.15, Q3, 3)
            tube(mb, tw, [0.012 * s_, 0.009 * s_, 0.006 * s_, 0.004 * s_], 3, "IW_Tree_Bark")
            hangers.append((tw, 0.25, 1.0, 0.8))
    # ---- strand streams
    gw = _flat(Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0)))       # the breeze most streams lean with
    lens = [sum((h[0][i + 1] - h[0][i]).length for i in range(len(h[0]) - 1)) * (h[2] - h[1]) * h[3] for h in hangers]
    tot = sum(lens)

    def pick(rng):
        x = rng.uniform(0, tot)
        for h, l in zip(hangers, lens):
            if x <= l:
                return h
            x -= l
        return hangers[-1]

    def strand_card(q, out, L, sway, side, w, ln, arch=0.1):
        """One hanging strand card from twig point q: out of the twig, then nearly plumb, swaying more towards the end."""
        fs = (1.0, 0.5, 0.1) if L > 1.3 else (1.0, 0.3)         # 12 / 8 triangles (double-sided)
        rows = [q + out * (arch + 0.06 * f) + sway * f * f - Z * (L * f) for f in fs] + [q + Z * 0.02]
        tw = rng.uniform(-0.45, 0.45)
        sides = [_rot(side, Z, tw * f) for f in fs] + [side]
        ws = [w * 0.8] + [w * 0.97] * (len(fs) - 1) + [w * 0.6]
        bent_card(mb, rows, sides, ws, _willow_rect(rng, L), "IW_Tree_PlantAtlas", ln)

    n_streams = int(150 * detail)
    for k in range(n_streams):
        pl, f0, f1, _ = pick(rng)
        p0, tg = _along(pl, f0 + (f1 - f0) * math.sqrt(rng.random()))
        rd = radial(p0)
        outer = min(1.0, hdist(p0) / (0.62 * R))
        drop = p0.z - b.z
        u = rng.random()
        if u < 0.16:                                   # short tuft high up (gaps in the curtain, ragged hem)
            L = rng.uniform(0.5, 1.1) * s_
        else:
            hem = (0.3 + 1.7 * rng.random() ** 1.6) * s_ if outer > 0.8 else rng.uniform(1.3, 2.8) * s_
            L = min(max(0.6 * s_, drop - hem), 3.7 * s_)
        if rng.random() < 0.34:                        # streams that swing their own way
            sw = _flat(Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0))) * rng.uniform(0.15, 0.4) * s_
        else:
            sw = gw * rng.uniform(0.06, 0.18) * s_ + rd * rng.uniform(0.0, 0.08) * s_
        base_side = _rot(Vector((-rd.y, rd.x, 0)), Z, rng.uniform(-0.8, 0.8))
        ln = tuple((rd * 0.8 + Z * 0.45).normalized())
        nc = rng.choice((2, 3, 3, 4)) if full else 2
        for c in range(nc):
            q = p0 + tg * rng.uniform(-0.18, 0.18) * s_ + Vector((rng.uniform(-0.04, 0.04), rng.uniform(-0.04, 0.04), 0))
            Lc = min(L * rng.uniform(0.7, 1.08), q.z - b.z - 0.25)
            out = _flat(rd * 0.75 + _flat(tg) * 0.25 * rng.uniform(-1, 1))
            side = _rot(base_side, Z, rng.uniform(-0.7, 0.7))
            strand_card(q, out, Lc, sw * rng.uniform(0.8, 1.2), side, WILLOW_WC * rng.uniform(0.85, 1.1) * s_ ** 0.5, ln,
                        arch=rng.uniform(0.05, 0.16))
    # ---- dome: short shoots arching up and over the limb tops (rounded crown silhouette)
    def dome_shoot(q, tg):
        rd = radial(q)
        out = _flat(rd * 0.7 + _flat(tg) * rng.uniform(-0.5, 0.5))
        h = rng.uniform(0.95, 1.5) * s_
        rows = [q + out * 0.58 * h - Z * 0.5 * h, q + out * 0.3 * h + Z * 0.1 * h, q - Z * 0.02]
        side = _rot(Vector((-out.y, out.x, 0)), Z, rng.uniform(-1.1, 1.1))
        w = WILLOW_WC * rng.uniform(0.8, 1.0) * s_ ** 0.5
        bent_card(mb, rows, [side] * 3, [w * 0.8, w, w * 0.5], _willow_rect(rng, h), "IW_Tree_PlantAtlas",
                  tuple((rd * 0.5 + Z * 0.8).normalized()))
    for sc in [t[0] for t in tops if t[1] > 0.5]:          # every scaffold tip is covered (no bare spikes over the dome)
        for f in (0.93, 1.0):
            dome_shoot(*_along(sc, f))
    tl = [sum((t[0][i + 1] - t[0][i]).length for i in range(len(t[0]) - 1)) * (t[2] - t[1]) for t in tops]
    ttot = sum(tl)
    for k in range(int(190 * detail)):
        for tries in range(8):                       # anchors in the upper crown only (the dome over the limb tops)
            x = rng.uniform(0, ttot)
            for t, l in zip(tops, tl):
                if x <= l:
                    break
                x -= l
            q, tg = _along(t[0], t[1] + (t[2] - t[1]) * rng.random())
            if q.z - b.z > 0.68 * H:
                break
        dome_shoot(q, tg)
    # ---- epicormic sprouts hanging from the knuckle and the upper bole
    for k in range(4 if full else 2):
        th = rng.uniform(0, 2 * math.pi)
        z = rng.uniform(1.3, 0.97 * fz / s_) * s_
        c = min(pts, key=lambda p: abs(p.z - b.z - z))
        d = Vector((math.cos(th), math.sin(th), 0))
        q = c + d * rt * 1.05
        strand_card(q, d, rng.uniform(0.5, 0.9) * s_, d * 0.05, Vector((-d.y, d.x, 0)), WILLOW_WC * 0.8, tuple((d + Z * 0.3).normalized()),
                    arch=0.08)


def tree_bamboo(mb, rng, base, H, R, detail=1.0):
    """Bamboo clump (W§3.5 [V] bamboo on the mound; Phyllostachys).
    U1 round 2 (brought up to the other trees): culms of mixed age and height rise almost straight from a tight clump and arch
    out under the weight of the top; from 45 % of the height a pair of branches leaves every node, alternating side, rising
    then drooping, each ending in hanging leaf sprays (atlas spray hangs from its twig at the card top) - the foliage sits in
    tiers along the culms instead of a cloud of random cards; a whip-thin tip with sprays; a few short dead culms / stubs at
    the foot, which is bare (shaded, leaf litter of the ground shows)."""
    b = Vector(base)
    full = detail >= 1
    n = 14 if full else 9
    sides = 6 if full else 4
    segs = 8 if full else 6
    rect = QUAD[PLANT_BAMBOO]
    s_ = H / 8.0
    for i in range(n):
        a = rng.uniform(0, 2 * math.pi)
        rr = R * 0.22 * math.sqrt(rng.random())
        p0 = b + Vector((math.cos(a) * rr, math.sin(a) * rr, -0.1))
        out = Vector((math.cos(a), math.sin(a), 0))
        if rr < 0.05:
            out = Vector((math.cos(a + 1), math.sin(a + 1), 0))
        h = H * rng.uniform(0.7, 1.0)
        lean = rng.uniform(0.06, 0.2)
        arch = R * rng.uniform(0.45, 0.9) * h / H
        pts, radii = [], []
        r0 = rng.uniform(0.035, 0.055) * s_
        for k in range(segs + 1):
            t = k / segs
            pts.append(p0 + out * (lean * h * t + arch * t ** 3) + Vector((0, 0, h * t - arch * 0.45 * t ** 4)))
            radii.append(r0 * (1 - 0.75 * t ** 1.5) + 0.004)
        tube(mb, pts, radii, sides, "IW_Tree_BambooCulm")

        def at(t):
            f = t * segs
            k = min(int(f), segs - 1)
            return pts[k].lerp(pts[k + 1], f - k), (pts[k + 1] - pts[k]).normalized()
        # branch pairs at the nodes from 45 % of the height up (node spacing about 0.35 m on an 8 m culm, every 2nd-3rd here)
        t = rng.uniform(0.42, 0.5)
        side = rng.choice((-1, 1))
        while t < 0.93:
            q, tg = at(t)
            side = -side
            perp = Vector((-out.y, out.x, 0)) * side
            for kk in range(2 if full else 1):
                az = perp * math.cos(0.5 * kk) + out * (0.3 + 0.5 * kk)
                L = rng.uniform(0.35, 0.8) * s_ * (1.15 - 0.5 * t)
                d1 = (az.normalized() * 0.7 + Vector((0, 0, 0.55))).normalized()
                e = q + d1 * L
                e2 = e + (az.normalized() * 0.6 + Vector((0, 0, -0.35))).normalized() * L * 0.45
                tube(mb, [q, e, e2], [0.011 * s_, 0.007 * s_, 0.003], 3, "IW_Tree_BambooCulm")
                for c_, f in ((e, 0.8), (e2, 1.0)):            # hanging sprays at the bend and at the tip
                    if not full and f < 1.0:
                        continue
                    sz = rng.uniform(0.55, 0.8) * s_ ** 0.6 * f
                    nn = Vector((-(e2 - q).y, (e2 - q).x, 0))
                    nn = (nn.normalized() if nn.length > 1e-4 else perp) + rand_dir(rng) * 0.35
                    card(mb, c_ + Vector((0, 0, 0.04)), nn, sz * 0.95, sz, rect, "IW_Tree_PlantAtlas", anchor=1.0,
                         roll=rng.uniform(-0.25, 0.25), ln=(out + Vector((0, 0, 0.7))))
            t += rng.uniform(0.055, 0.085) * (1.0 if full else 1.4)
        # whip tip with sprays hanging from it
        q, tg = at(0.97)
        for k in range(3 if full else 2):
            sz = rng.uniform(0.55, 0.75) * s_ ** 0.6
            card(mb, pts[-1] - tg * (0.15 * k), rand_dir(rng, -0.2, 0.2), sz * 0.9, sz, rect, "IW_Tree_PlantAtlas", anchor=1.0,
                 roll=rng.uniform(-0.3, 0.3), ln=(out + Vector((0, 0, 0.8))))
    # dead culms / stubs at the foot
    for k in range(3 if full else 1):
        a = rng.uniform(0, 6.28)
        p0 = b + Vector((math.cos(a), math.sin(a), 0)) * R * rng.uniform(0.05, 0.25)
        hh = rng.uniform(0.4, 1.6) * s_
        tube(mb, [p0 - Vector((0, 0, 0.1)), p0 + Vector((rng.uniform(-0.1, 0.1), rng.uniform(-0.1, 0.1), hh))],
             [0.04 * s_, 0.035 * s_], 4, "IW_Tree_Bark")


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

def branch(mb, rng, a, b, r0, r1, sides=4, segs=3, bend=0.10, sag=0.0, mat="IW_Tree_Bark", t0=None, extra=3):
    """Bent tube from a to b (one smooth random bow of `bend` x length, optional sag (+ up / - down) at the middle).
    U1 round 3 (REVIEW_U1_1 N4, limb kinks): the per-vertex random jitter became two smooth harmonics (the same random draws, so
    every tree keeps its layout), long branches get more rings (about one per 0.5 m, up to segs + extra), and t0 (unit start
    tangent, e.g. the parent limb's direction) bends the start of the branch out of its parent instead of a hard corner."""
    a, b = Vector(a), Vector(b)
    L = (b - a).length
    if L < 1e-3:
        return
    d = (b - a) / L
    p1 = Vector((-d.y, d.x, 0)).normalized() if abs(d.z) < 0.95 else Vector((1, 0, 0))
    p2 = d.cross(p1)
    phi = rng.uniform(0, 2 * math.pi)
    bow = p1 * math.cos(phi) + p2 * math.sin(phi)
    w = [(rng.uniform(-1, 1), rng.uniform(-1, 1)) for _ in range(1, segs)]
    zero = Vector((0, 0, 0))
    wob = (p1 * w[0][0] + p2 * w[0][1]) * 0.3 if w else zero
    wob2 = (p1 * w[-1][0] + p2 * w[-1][1]) * 0.12 if len(w) > 1 else zero
    n = max(segs, min(segs + extra, int(math.ceil(L / 0.5))))
    ctrl = a + (Vector(t0).normalized() * 0.55 + d * 0.45).normalized() * L * 0.4 if t0 is not None else None
    pts, radii = [], []
    for i in range(n + 1):
        t = i / n
        if ctrl is not None:                 # quadratic bezier a -> ctrl -> b (tangent-continuous with the parent)
            base = a * (1 - t) ** 2 + ctrl * 2 * (1 - t) * t + b * t * t
        else:
            base = a.lerp(b, t)
        s1 = math.sin(math.pi * t)
        off = ((bow + wob) * s1 + wob2 * math.sin(2 * math.pi * t)) * bend * L + Vector((0, 0, sag * L * s1))
        pts.append(base + off)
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
    if core and not one_sheet(mat):         # GR-5: no black octahedron in the clump; the shade comes from nature_trees.soften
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
        for i, q in enumerate(pts[1:], 1):
            dd = (q - p).length
            if best is None or dd < best[0]:
                best = (dd, q, (pts[i] - pts[i - 1]).normalized())
    if best is None:
        return
    a, tg = best[1], best[2]
    e = p - (p - a).normalized() * rc * 0.25
    L = (e - a).length
    if L > 0.15:
        r0 = max(0.012, min(r_br, 0.012 + 0.012 * L))
        # U1 round 3: leaves its limb along the limb's direction (no polyline corner where twig meets limb), bends less
        branch(mb, rng, a, e, r0, r0 * 0.4, sides=sides, segs=max(segs, 3), bend=0.10, sag=0.04, t0=tg)


def tree_broadleaf(mb, rng, base, H, R, style="zelkova", detail=1.0, low=False, trunk_r=None):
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
    if trunk_r is not None:          # U2 street tree: young planted trunk (fits the tree-grate opening); same random sequence
        r_trunk = float(trunk_r)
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
        pts = branch(mb, rng, z0, end, r_trunk * 0.62, r_trunk * (0.12 if style == "cherry" else 0.22), sides=6 if full else 4, segs=5 if full else 3,
                     bend=0.13 if style == "cherry" else 0.07, sag=0.05 if style == "cherry" else 0.0)
        limbs_pts.append(pts)
        # a second-order fork half way: more visible structure under the crown
        if full or i % 2 == 0:
            m = pts[len(pts) // 2]
            az2 = az + rng.choice((-1, 1)) * rng.uniform(0.5, 0.9)
            # U1 r3: cherry forks rise into the crown (round 2 left them ending as bare stubs under it)
            d2 = Vector((math.cos(az2), math.sin(az2), math.tan(min(el + 0.45, 1.15)) if style == "cherry" else math.tan(el) * 0.8)).normalized()
            pts2 = branch(mb, rng, m, m + d2 * reach * 0.55, r_trunk * 0.3, r_trunk * 0.12, sides=4, segs=3, bend=0.1,
                          t0=pts[len(pts) // 2 + 1] - m)
            limbs_pts.append(pts2)
    rc = R * rcf
    cl = _sample_clumps(rng, ncl, c, rx, ry, rz, rc, zmin=zmin, vase=vase, spacing=1.15)
    n_cards = 22 if full else 15
    for p, rk in cl:
        if style == "cherry" and (p - c).length > 0.7 * R:
            p = p - Vector((0, 0, rk * 0.35))   # drooping outer clumps (U1 r3: before the attach, so no twig ends in the air)
        _attach(rng, mb, limbs_pts, p, rk, r_trunk * 0.16, 4 if full else 3, segs=3 if full else 2)
        leaf_clump(mb, rng, p, rk, n_cards, rk * 1.25, QUAD[LEAF_BROAD], c, crown_r, flat=flat)
    if full:     # U1 round 3 (REVIEW_U1_1 N4): a limb or fork end that no clump covers gets its own small clump (no bare stubs)
        for pts in limbs_pts:
            tip = pts[-1]
            if all((tip - p).length > rk * 0.9 for p, rk in cl):
                leaf_clump(mb, rng, tip + (tip - pts[-2]).normalized() * rc * 0.2, rc * 0.48, 10, rc * 0.7, QUAD[LEAF_BROAD], c,
                           crown_r, flat=flat)
    # inner shade clumps along the scaffolds (no sky through the very centre at dusk)
    for k in range(4 if full else 2):
        pts = limbs_pts[k % len(limbs_pts)]
        p = pts[-1].lerp(c, 0.35)
        leaf_clump(mb, rng, p, rc * 0.9, 10 if full else 6, rc * 1.1, QUAD[LEAF_BROAD], c, crown_r, flat=flat, shade=0.5)


def tube_mod(mb, pts, radii, sides, mat, mod, uv_len=1.0):
    """tube() with a radius multiplier mod(i, th) per ring i and angle th (burls, buttresses, fluting). Same parallel-transport
    frame; normals are the unmodulated ring directions tilted by the local slope of the modulation (smooth, no facets)."""
    pts = [Vector(p) for p in pts]
    n = len(pts)
    tang = [(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized() for i in range(n)]
    ref = Vector((1, 0, 0)) if abs(tang[0].z) > 0.9 else Vector((0, 0, 1))
    if abs(tang[0].z) > 0.9:
        nrm = (ref - tang[0] * ref.dot(tang[0])).normalized()
    else:
        nrm = (ref - tang[0] * ref.dot(tang[0])).normalized()
    rings, vacc = [], 0.0
    rmean = sum(radii) / len(radii)
    for i in range(n):
        if i > 0:
            nrm = (nrm - tang[i] * nrm.dot(tang[i])).normalized()
            vacc += (pts[i] - pts[i - 1]).length
        bin_ = tang[i].cross(nrm)
        ring = []
        for j in range(sides + 1):
            th = 2 * math.pi * j / sides
            d = nrm * math.cos(th) + bin_ * math.sin(th)
            m = mod(i, th)
            dm = (mod(i, th + 0.05) - mod(i, th - 0.05)) / 0.1          # tangential slope of the bumps
            dd = (d - (bin_ * math.cos(th) - nrm * math.sin(th)) * dm * 0.8).normalized()
            ring.append((mb.v(pts[i] + d * radii[i] * m), dd, (2 * math.pi * rmean * j / sides, vacc / uv_len)))
        rings.append(ring)
    for i in range(n - 1):
        for j in range(sides):
            a, b, c, d = rings[i][j], rings[i][j + 1], rings[i + 1][j + 1], rings[i + 1][j]
            mb.face([a[0], b[0], c[0], d[0]], [a[2], b[2], c[2], d[2]], mat, [tuple(a[1]), tuple(b[1]), tuple(c[1]), tuple(d[1])])
    return rings


def chichi(mb, rng, top, L, r0):
    """Ginkgo 'chichi' (乳): a stalactite-like woody growth hanging from the underside of an old limb or the trunk."""
    top = Vector(top)
    sway = Vector((rng.uniform(-0.08, 0.08), rng.uniform(-0.08, 0.08), 0)) * L
    pts = [top + Vector((0, 0, 0.05)), top - Vector((0, 0, L * 0.3)) + sway * 0.3, top - Vector((0, 0, L * 0.7)) + sway * 0.8,
           top - Vector((0, 0, L)) + sway]
    tube(mb, pts, [r0, r0 * 1.15, r0 * 0.8, r0 * 0.35], 6, "IW_Tree_Bark")


def tree_ginkgo(mb, rng, base, H, R, detail=1.0):
    """Large old ginkgo (W§3.7, planted 1896): thick straight trunk with a central leader, short ascending laterals in
    golden-angle order, clustered spur foliage, broad-columnar crown narrowing to the top. Green in August.
    U1 round 2 (REVIEW_U1_1 Nature 2, 'reads as a young tree'): a 1.7 m trunk with root buttresses, burls and fluting, hanging
    chichi under the old limbs and on the trunk, three heavy low limbs at 3-5 m, about twice as many laterals, dense spur clumps
    all along every limb (not only at its ends) plus inner shade clumps, crown width about 0.58 x height."""
    b = Vector(base)
    full = detail >= 1
    rt = 0.045 * H + 0.05
    lead = [b + Vector((0, 0, -0.25)), b + Vector((0.02, 0, 0.35)), b + Vector((0.05, 0.02, 1.2)), b + Vector((0.1, 0.04, 0.16 * H)),
            b + Vector((0.16, 0.07, 0.32 * H)), b + Vector((0.22, 0.1, 0.5 * H)), b + Vector((0.26, 0.1, 0.7 * H)),
            b + Vector((0.28, 0.12, 0.94 * H))]
    lr = [rt * 1.75, rt * 1.28, rt * 1.08, rt * 0.98, rt * 0.80, rt * 0.6, rt * 0.4, rt * 0.08]
    bumps = [(rng.uniform(0, 6.28), rng.uniform(0.8, 6.5), rng.uniform(0.14, 0.32), rng.uniform(0.3, 0.7)) for _ in range(14)]
    buttress = [rng.uniform(0, 6.28) for _ in range(5)]

    def mod_z(z, th):
        m = 1.0 + 0.035 * math.sin(7 * th + z * 0.9)                      # bark fluting
        for t0, z0, a, w in bumps:                                          # burls
            dth = math.atan2(math.sin(th - t0), math.cos(th - t0))
            m += a * math.exp(-(dth / 0.45) ** 2 - ((z - z0) / w) ** 2)
        if z < 1.4:                                                         # root buttresses at the foot
            k = max(0.0, 1 - max(z, 0.0) / 1.4) ** 1.5
            m += 0.28 * k * sum(max(0.0, math.cos(th - t0)) ** 6 for t0 in buttress)
        return m
    # resample the leader: rings every 0.3 m up to 7 m (burl resolution), coarser above
    pts, rad = [], []
    zs = [lead[0].z + k * 0.35 for k in range(int((7.0 - lead[0].z) / 0.35) + 1)] + [p.z for p in lead if p.z > 7.0]
    for z in zs:
        for i in range(len(lead) - 1):
            if lead[i].z <= z <= lead[i + 1].z:
                t = (z - lead[i].z) / (lead[i + 1].z - lead[i].z)
                pts.append(lead[i].lerp(lead[i + 1], t))
                rad.append(lr[i] + (lr[i + 1] - lr[i]) * t)
                break
    lead_r = pts
    tube_mod(mb, pts, rad, 18 if full else 10, "IW_Tree_Bark", lambda i, th: mod_z(lead_r[i].z - b.z, th))

    def lead_at(z):
        for i in range(len(lead) - 1):
            if lead[i].z <= z <= lead[i + 1].z:
                t = (z - lead[i].z) / (lead[i + 1].z - lead[i].z)
                return lead[i].lerp(lead[i + 1], t), lr[i] + (lr[i + 1] - lr[i]) * t
        return lead[-1], lr[-1]
    crown_c = b + Vector((0.15, 0.08, 0.56 * H))
    crown_r = Vector((R, R, 0.44 * H))
    clumps = []                    # (centre, radius, shade)
    nc = 11 if full else 8

    def spurs(pts, rk, f0=0.35, step=1.0):
        """Spur-shoot clumps all along a limb from f0 of its length to the tip (ginkgo foliage sits on short spurs along the
        whole branch, not in end tufts)."""
        L = sum((pts[i + 1] - pts[i]).length for i in range(len(pts) - 1))
        n = max(2, int(L * (1 - f0) / step))
        for k in range(n):
            f = f0 + (1 - f0) * (k + rng.uniform(0.2, 0.8)) / n
            idx = min(int(f * (len(pts) - 1)), len(pts) - 2)
            q = pts[idx].lerp(pts[idx + 1], f * (len(pts) - 1) - idx)
            off = rand_dir(rng, -0.2, 0.8) * rk * 0.45
            clumps.append((q + off + Vector((0, 0, rk * 0.25)), rk * rng.uniform(0.85, 1.15), 0.0))
    # heavy low limbs at 3-5 m: out nearly level, then rising; chichi hang under them
    az = rng.uniform(0, 6.28)
    for k in range(3):
        z = rng.uniform(3.0, 5.0) * H / 18.0
        a, ra = lead_at(z)
        az += 2.1 + rng.uniform(-0.3, 0.3)
        dh = Vector((math.cos(az), math.sin(az), 0))
        L = R * rng.uniform(0.75, 0.9)
        e1 = a + dh * L * 0.55 + Vector((0, 0, L * 0.12))
        e2 = a + dh * L + Vector((0, 0, L * 0.42))
        p1 = branch(mb, rng, a, e1, ra * 0.42, ra * 0.30, sides=8 if full else 5, segs=4, bend=0.05, sag=-0.04, extra=0)
        p2 = branch(mb, rng, e1, e2, ra * 0.30, ra * 0.12, sides=6 if full else 4, segs=4, bend=0.08, sag=0.03, extra=0)
        for f in (0.3, 0.55, 0.8):
            q = p1[0].lerp(p1[-1], f)
            chichi(mb, rng, q - Vector((0, 0, ra * 0.3)), rng.uniform(0.25, 0.8), ra * rng.uniform(0.07, 0.11))
        spurs(p1 + p2[1:], R * 0.2, f0=0.25, step=1.1)
        for s_ in range(2):        # a forking sub-limb from the middle, also leafy
            m = p2[len(p2) // 2]
            az2 = az + (1 if s_ else -1) * rng.uniform(0.6, 1.0)
            d2 = Vector((math.cos(az2), math.sin(az2), rng.uniform(0.3, 0.7))).normalized()
            q2 = branch(mb, rng, m, m + d2 * L * 0.38, ra * 0.12, ra * 0.05, sides=4, segs=3, bend=0.1, extra=0)
            spurs(q2, R * 0.19, f0=0.15, step=1.1)
    # chichi on the trunk itself (an old tree's mark)
    for k in range(4):
        z = rng.uniform(2.2, 5.5) * H / 18.0
        a, ra = lead_at(z)
        th = rng.uniform(0, 6.28)
        chichi(mb, rng, a + Vector((math.cos(th), math.sin(th), 0)) * ra * 0.92, rng.uniform(0.3, 0.9), ra * 0.1)
    # ascending laterals in golden-angle order (about twice as many as round 1)
    z0 = 0.30 * H
    z = z0
    while z < 0.9 * H:
        t = (z - z0) / (H - z0)
        envr = R * 0.92 * math.sin(math.pi * min(1.0, 0.22 + t * 0.85)) ** 0.55 * (1 - 0.35 * t * t)
        az += 2.39996
        el = rng.uniform(0.45, 0.85)
        a, ra = lead_at(z)
        L = envr * rng.uniform(0.8, 1.0)
        d = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
        e = a + d * (L / max(0.4, math.cos(el)))
        e = a + (e - a) * (L / max(1e-3, Vector((e.x - a.x, e.y - a.y, 0)).length))
        pts = branch(mb, rng, a, e, max(0.05, ra * 0.32), 0.04, sides=5 if full else 4, segs=4, bend=0.06, extra=0)
        rk = R * 0.19 * (1.1 - 0.35 * t)
        spurs(pts, rk, f0=0.18 if t < 0.66 else 0.35, step=1.15 if t < 0.66 else 1.5)
        z += rng.uniform(0.6, 0.95) * H / 28.0
    clumps.append((lead[-1] + Vector((0, 0, 0.2)), R * 0.17, 0.0))
    # inner shade clumps along the leader (no sky through the crown centre)
    for k in range(8):
        zz = (0.32 + 0.065 * k) * H
        a, ra = lead_at(zz)
        th = rng.uniform(0, 6.28)
        clumps.append((a + Vector((math.cos(th), math.sin(th), 0)) * R * 0.3, R * 0.26, 0.5))
    for p, rk, sh in clumps:
        leaf_clump(mb, rng, p, rk, nc if sh == 0 else 9, rk * 1.35, QUAD[LEAF_GINKGO], crown_c, crown_r, flat=0.75, core=0.36,
                   shade=sh)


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


def bent_card(mb, rows, sides, w, rect, mat, ln, double=True, cols=None):
    """Card bent along its height: row centres `rows` (bottom to top) with a side (width) direction per row, so it can curl and
    twist. UV v runs with the arc length. One sheet or two like card(). cols: one vertex colour per row, see MB."""
    double = double and not one_sheet(mat)
    rows = [Vector(r) for r in rows]
    L = [0.0]
    for i in range(1, len(rows)):
        L.append(L[-1] + (rows[i] - rows[i - 1]).length)
    u0, v0, u1, v1 = rect
    vs = [v0 + (v1 - v0) * l / max(L[-1], 1e-6) for l in L]
    ws = w if isinstance(w, (list, tuple)) else [w] * len(rows)
    n = len(rows)
    L_ = [rows[i] - Vector(sides[i]) * (ws[i] / 2) for i in range(n)]
    R_ = [rows[i] + Vector(sides[i]) * (ws[i] / 2) for i in range(n)]
    ln = tuple(Vector(ln).normalized())
    seg_n = [poly_normal([L_[i], R_[i], R_[i + 1], L_[i + 1]]) for i in range(n - 1)]
    row_n = [(seg_n[max(i - 1, 0)] + seg_n[min(i, n - 2)]).normalized() for i in range(n)]
    fl = [mb.v(q) for q in L_]
    fr = [mb.v(q) for q in R_]
    if double:   # one back sheet 1 mm behind along the row normals (shared rows: no wedge gaps at the bends)
        bl = [mb.v(L_[i] - row_n[i] * 0.001) for i in range(n)]
        br = [mb.v(R_[i] - row_n[i] * 0.001) for i in range(n)]
    # explicit triangles with the same diagonal on both sheets: a twisted quad is not planar, and if the two sheets were split
    # along different diagonals (Unity / Blender pick their own) they would cross each other by centimetres (z-fight, self-shadow)
    for i in range(n - 1):
        a, b_, c, d = (u0, vs[i]), (u1, vs[i]), (u1, vs[i + 1]), (u0, vs[i + 1])
        c0, c1 = (cols[i], cols[i + 1]) if cols else (None, None)
        mb.face([fl[i], fr[i], fr[i + 1]], [a, b_, c], mat, ln, cols and [c0, c0, c1])
        mb.face([fl[i], fr[i + 1], fl[i + 1]], [a, c, d], mat, ln, cols and [c0, c1, c1])
        if double:
            mb.face([bl[i], br[i + 1], br[i]], [a, c, b_], mat, ln)
            mb.face([bl[i], bl[i + 1], br[i + 1]], [a, d, c], mat, ln)


def _rot(v, axis, ang):
    """Rotate vector v about unit axis by ang (Rodrigues)."""
    v, k = Vector(v), Vector(axis).normalized()
    return v * math.cos(ang) + k.cross(v) * math.sin(ang) + k * k.dot(v) * (1 - math.cos(ang))


JUNIPER_INNER = True


def tree_juniper(mb, rng, base, H, R):
    """Clipped columnar Kaizuka juniper (W§3.1 [V]): twisted flame column, clipped almost to the ground.
    U1 round 2 (REVIEW_U1_1 Nature 1: the tufts read as flat cardboard triangles at 2-4 m): a dark lobed core (5 twisting lobes)
    carries about 150 volumetric flame tufts on 9 spirals that follow the twist. A tuft = 3 bent cards crossed about the tuft axis
    (30-50 degrees apart, the upper half of each card curls further round the twist), cut from two different flame tongues of the
    atlas, plus a dark inner card behind it (shaded from below) so the gaps between tufts read dark, not sky."""
    b = Vector(base)
    sides, rings = 15, 16
    ph = rng.uniform(0, 6.28)
    tw = rng.uniform(6, 8)
    Z = Vector((0, 0, 1))

    def rad(t, th):
        r = R * (0.70 + 0.30 * math.sin(math.pi / 2 * min(t / 0.25, 1.0))) * max(0.0, 1 - t ** 2.2) ** 0.7
        return r * (0.80 + 0.20 * math.sin(5 * th + tw * t + ph) + 0.05 * math.sin(11 * th - 6 * t))
    grid = []
    for i in range(rings):
        t = 0.02 + 0.98 * i / (rings - 1)
        row = []
        for j in range(sides + 1):
            th = 2 * math.pi * j / sides
            r = rad(t, th) * 0.78 if i < rings - 1 else 0.0
            p = b + Vector((math.cos(th) * r, math.sin(th) * r, t * H))
            row.append((mb.v(p), (math.cos(th), math.sin(th), 0.3), (R * th, t * H)))
        grid.append(row)
    for i in range(rings - 1):
        for j in range(sides):
            a, bb, c, d = grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]
            mb.face([a[0], bb[0], c[0], d[0]], [a[2], bb[2], c[2], d[2]], "IW_Tree_FoliageCore", [a[1], bb[1], c[1], d[1]])
    sz = (H / 2.8) ** 0.5

    def tuft(p, out, tang, t, hscale=1.0):
        """Volumetric flame tuft at p (on the core), leaning out and up and curling along the twist (tang)."""
        ht = rng.uniform(0.40, 0.58) * (1 - 0.45 * t) * sz * hscale
        wt = ht * rng.uniform(0.58, 0.72)
        lean_out = 0.10 + 0.22 * (1 - t)
        up1 = (out * lean_out + Z + tang * 0.30).normalized()
        up2 = (out * lean_out * 0.3 + Z + tang * 0.55).normalized()       # the tip curls round the twist
        # dark inner card behind the tuft (gaps read as dense dark foliage, W§8)
        n_in = (out - up1 * out.dot(up1)).normalized()
        side_in = up1.cross(n_in).normalized()
        q = p - out * 0.05
        rin = JUNIPER_TUFT[rng.randrange(2)]
        if JUNIPER_INNER:
            bent_card(mb, [q, q + up1 * ht * 0.8], [side_in, side_in], wt * 0.95, rin, "IW_Tree_LeafAtlas",
                      (out * 0.3 + Vector((0, 0, -0.5))))
        a0 = rng.uniform(-0.35, 0.35)
        angs = (a0, a0 + rng.uniform(0.52, 0.87), a0 - rng.uniform(0.52, 0.87))     # 30-50 degrees apart
        for k, ang in enumerate(angs):
            n_ = _rot(n_in, up1, ang)
            s1 = up1.cross(n_).normalized()
            tilt = rand_dir(rng) * 0.12
            u1 = (up1 + tilt).normalized()
            u2 = (up2 + tilt * 0.5).normalized()
            s1 = (s1 - u1 * s1.dot(u1)).normalized()
            s2 = _rot(s1, u2, rng.uniform(0.2, 0.45) * (1 if tang.dot(s1) > 0 else -1))   # twist between the rows
            s2 = (s2 - u2 * s2.dot(u2)).normalized()          # keep every row square to its axis (no slivers)
            h1 = ht * rng.uniform(0.48, 0.56)
            r1 = p + u1 * h1
            r2 = r1 + u2 * (ht - h1)
            ln = (out * 0.8 + n_ * 0.25 * (1 if n_.dot(out) > 0 else -1) + Vector((0, 0, 0.35 + 0.4 * t))).normalized()
            rect = JUNIPER_TUFT[(k + rng.randrange(2)) % 2]
            if rng.random() < 0.5:                                    # mirrored tongue: 4 different shapes
                rect = (rect[2], rect[1], rect[0], rect[3])
            bent_card(mb, [p - u1 * 0.03, r1, r2], [s1, s1.lerp(s2, 0.5).normalized(), s2], [wt, wt * 0.92, wt * 0.8], rect,
                      "IW_Tree_LeafAtlas", ln)
    nspi = 9
    for s_ in range(nspi):
        th0 = 2 * math.pi * s_ / nspi + ph
        t = 0.02 + rng.uniform(0, 0.05)
        while t < 0.9:
            th = th0 + tw * t * 0.9 + rng.uniform(-0.15, 0.15)
            r = rad(t, th) * 0.80
            p = b + Vector((math.cos(th) * r, math.sin(th) * r, t * H))
            out = Vector((math.cos(th), math.sin(th), 0))
            tang = Vector((-math.sin(th), math.cos(th), 0))
            tuft(p, out, tang, t)
            t += rng.uniform(0.045, 0.065)
    # tip: 4 tufts standing up and twisting round the top
    for k in range(4):
        a = 2 * math.pi * k / 4 + ph
        out = Vector((math.cos(a), math.sin(a), 0))
        tuft(b + Vector((0, 0, H * 0.86)) + out * R * 0.06, out * 0.35, Vector((-math.sin(a), math.cos(a), 0)), 0.75, hscale=1.25)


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
        return max(0.0, h + self.relief(p))

    def path_dist(self, p):
        """Distance to the line stairs foot -> shrine front (the way people walk)."""
        return seg_dist(p, tuple(self.stairs_from - self.stair_dir * 1.0), tuple(self.stair_top + self.stair_dir * 2.0))

    def relief(self, p):
        """GR-12: hummocks and hollows of +-12 cm (1-3 m wide) on the slope; nothing on the way, the platforms and the edges (walkable ground
        does not change there)."""
        k = smooth((self.path_dist(p) - 1.3) / 1.2) * smooth((min(self.d_edge(p), self.d_wall(p)) - 0.5) / 1.5)
        q = Vector(p)
        k *= smooth(((q - self.shrine).length - 3.3) / 1.0) * smooth(((q - self.memorial).length - 2.3) / 1.0)
        if k <= 0:
            return 0.0
        x, y = p
        n = (math.sin(2.1 * x + 1.3 * math.sin(1.1 * y)) * math.cos(1.7 * y + 0.9 * math.sin(1.4 * x + 1.0))
             + 0.6 * math.sin(3.9 * x + 2.2 * y + 0.7) * math.sin(3.3 * y - 1.9 * x))
        return 0.085 * n * k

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
    "juniper_column": {"pieces": ["Tree_JuniperColumn", "Tree_JuniperColumn_B", "Tree_JuniperColumn_C", "Tree_JuniperColumn_D", "Tree_JuniperColumn_E"],
                       "scale_clamp": [0.98, 1.02], "note": "five plants of their own height (2.25-3.15 m) and width: the row in the forecourt is not five copies (GR-15)"},
    "pine_niwaki": {"pieces": ["Tree_PineNiwaki"]},
    "weeping_willow": {"pieces": ["Tree_WeepingWillow"]},
    "ginkgo": {"pieces": ["Tree_Ginkgo"]},
    "cherry": {"pieces": ["Tree_Cherry"]},
    "broadleaf": {"pieces": ["Tree_Broadleaf_0", "Tree_Broadleaf_1"]},
    "bamboo": {"pieces": ["Tree_Bamboo"]},
    "shrub": {"pieces": ["Tree_Shrub", "Tree_Shrub_B"]},
    "hedge": {"pieces": ["Tree_Hedge", "Tree_Hedge_B", "Tree_Hedge_C"], "note": "1.35 m piece along local X for a pitch of 1.2 m (0.15 m overlap, no joints); scale = height / model_height"},
    "weeds": {"pieces": ["Tree_Weeds"]},
    "grass_patch": {"pieces": ["Tree_GrassPatch"]},
    "potted": {"pieces": ["Tree_Potted_0", "Tree_Potted_1", "Tree_Potted_2", "Tree_Potted_3"], "scale_clamp": [0.75, 1.3]},
    # fill pass U2 (nature_fill.py, nature_U2.md "How to place"). Extra keys are notes for the layout owner (the Unity builder
    # reads pieces + scale_clamp only): segment = tile length along local X at scale 1 (tile pitch = segment x scale),
    # model heights per piece in `kit`; collider = what the lead should give the kind (IwWorldConfig NoColliderKinds / TrunkKinds).
    "flower_bed": {"pieces": ["Tree_FlowerBed", "Tree_FlowerBed_B"], "scale_clamp": [0.85, 1.2], "segment": 1.0,
                   "collider": "box", "note": "1 m bed along local X, 0.6 m deep, front -Y; tile like hedge; height 0.5-0.65"},
    "green_curtain": {"pieces": ["Tree_GreenCurtain", "Tree_GreenCurtain_B"], "scale_clamp": [0.9, 1.12], "collider": "box",
                      "note": "1.8 m wide net plane at local y = 0, front -Y; back (+Y) 0.15-0.3 m from the house wall, facing = wall's outward bearing; height 2.2-2.5"},
    "crop_row": {"pieces": ["Tree_CropRow", "Tree_CropRow_B", "Tree_CropRow_C", "Tree_CropRow_Taro"], "scale_clamp": [0.85, 1.15],
                 "segment": 3.0, "collider": "box",
                 "note": "3 m row along local X on a ridge line (nature_baked_ids.json vegetable_ridges, planted: false); facing = ridge direction + 90"},
    "sunflower": {"pieces": ["Tree_Sunflower"], "scale_clamp": [0.8, 1.15], "collider": "none",
                  "note": "clump radius 0.4 m; heads nod to the front (-Y): facing about 90 (east, as real August heads) or towards the walk route; height 1.6-2.2"},
    "tall_weeds": {"pieces": ["Tree_TallWeeds", "Tree_TallWeeds_B"], "scale_clamp": [0.6, 1.3], "collider": "none",
                   "note": "A: patch radius 1 m, B (U2 round 2): dense foxtail / mugwort mat radius 1.5 m, taller rim; radius = scale x (1.0 | 1.5); 1.2-1.5 m apart for 70-90 % cover; height 0.6-1.25"},
    "street_tree": {"pieces": ["Tree_StreetTree", "Tree_StreetTree_B", "Tree_StreetTree_E", "Tree_StreetTree_D"], "scale_clamp": [0.8, 1.2], "collider": "trunk",
                    "note": "1.2 m tree grate at the origin (flush with the pavement); keep the grate clear of kerbs and benches; zelkova, dogwood, cherry, young ginkgo by variant (GR-5)"},
    # U2 round 2 (review nature S1): crape myrtle in pink August bloom, its own kind so the street_tree variants keep their pieces
    "crape_myrtle": {"pieces": ["Tree_StreetTree_C"], "scale_clamp": [0.8, 1.2], "collider": "trunk",
                     "note": "サルスベリ in bloom, 4.2 m, multi-stem round crown r 2.0 m, same 1.2 m tree grate; plaza accent (1-3), height 3.8-4.8"},
    "garden_tree": {"pieces": ["Tree_GardenTree", "Tree_GardenTree_B"], "scale_clamp": [0.85, 1.15], "collider": "trunk",
                    "note": "yard tree beside a street lamp (Tools/world/layout/plants_r2.py): 0 round evergreen 4.4 m, 1 crape myrtle in bloom 4.1 m; crown r 1.7-1.9 m, trunk 0.7 m clear of walls"},
    "vine_wall": {"pieces": ["Tree_VineWall"], "scale_clamp": [0.7, 1.3], "collider": "none",
                  "note": "origin on the wall foot line (wall face = local y 0), facing = the wall face's outward bearing; 2 m wide at scale 1; height 1.6-2.6"},
    "garden_mix": {"pieces": ["Tree_GardenMix", "Tree_GardenMix_B"], "scale_clamp": [0.8, 1.25], "collider": "box",
                   "note": "front-garden corner, radius 0.75 m; height 0.9-1.4"},
    "potted_cluster": {"pieces": ["Tree_PottedCluster", "Tree_PottedCluster_B", "Tree_PottedCluster_C"], "scale_clamp": [0.85, 1.15],
                       "collider": "box", "note": "1.3 x 0.5 m along local X, back edge (+Y, y = 0.25) against the house wall, front -Y; height = model height"},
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
