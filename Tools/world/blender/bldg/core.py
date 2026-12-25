"""core.py - what every part of the building generator shares (owner: buildings). Contracts: Design/AssetQuality/buildings/MODULES.md.

Paths, the material registry (M), vector helpers, the mesh builder MB, facades (Fa, frect, fbox), small solids (tube, bevel_slab, pipe4 ...), the state of
the building that is being built (CTX) with its random generators, the counters of the report, and the materials that belong to no single module.
Imports none of the other modules. The dictionaries and CTX are the only shared state: every module changes them in place and never binds them anew.
"""
import hashlib
import json
import math
import os
import random
import re

import bpy
import wlib

from bldg import shade

REPO = wlib.REPO
TEXREL = "Assets/Iwatsuki/Art/Textures"
SIGN_INDEX = os.path.join(REPO, TEXREL, "Bldg_SignBand", "Bldg_Signs_index.json")
GOODS_INDEX = os.path.join(REPO, TEXREL, "Bldg_ShopGoods", "Bldg_ShopGoods_index.json")
STORE_INDEX = os.path.join(REPO, TEXREL, "Bldg_StoreGoods", "Bldg_StoreGoods_index.json")
MARKS_INDEX = os.path.join(REPO, TEXREL, "Bldg_WallMarks", "Bldg_WallMarks_index.json")
MAT_JSON = os.path.join(REPO, "Tools", "world", "materials", "buildings.json")
Z = (0.0, 0.0, 1.0)


# =============================================================================================== materials
def T(name, kind="Color"):
    return f"{TEXREL}/Bldg_{name}/Bldg_{name}_{kind}.png"


MATERIALS = {}


FINISHES = ("alu", "alu_bronze", "steel_paint", "galvanised", "rust", "plastic", "rubber", "wood", "wood_paint", "concrete", "render", "ceramic", "cloth", "paper", "earth", "leaf")
FINISHES_MORE = {"alu_paint": "steel_paint", "stainless": "alu", "wood_grey": "wood"}      # more finishes that borrow the picture of another one
FINISH = {}             # paint -> finish, None = not said (then paint_finish() goes by its name)
SOFT = set()            # materials with a picture whose neighbouring faces shade as one round surface (paints always do)


def M(name, color, albedo=None, normal=None, smooth=0.1, metal=0.0, emission=None, emissionTex=None, tiling=(1, 1),
      cutout=False, night=False, note="", transparent=None, extra=None, finish=None, soft=False):
    """Registers one material. Every module registers its own at its top; a name belongs to one module. finish (plain paints only) = what the
    thing is made of, one of FINISHES: it chooses relief, gloss and wear of the shared material of all small parts. soft (materials with a picture): faces that meet
    flatter than 72 degrees shade as one round surface, as those of all paints do."""
    assert name not in MATERIALS, (name, "registered twice")
    assert finish is None or finish in FINISHES or finish in FINISHES_MORE, (name, finish)
    FINISH[name] = finish
    if soft:
        SOFT.add(name)
    MATERIALS[name] = {"color": [round(c, 4) for c in color], "albedo": albedo, "normal": normal, "smoothness": smooth,
                       "metallic": metal, "emission": list(emission) if emission else None, "emissionTex": emissionTex,
                       "tiling": [round(t, 6) for t in tiling], "cutout": cutout, "night_only_emission": night,
                       "note": note}
    if transparent is not None:   # U1: Standard Transparent mode (CREATOR_RULES), alpha = texture alpha x transparent
        MATERIALS[name]["transparent"] = transparent
    if extra:   # own shader and its values (IwMaterialBuilder: shader, props, keywords)
        MATERIALS[name].update(extra)


# metals and pipes that every module uses, and the atlas of all plain paints
M("IW_Bldg_AluFrame", (0.74, 0.75, 0.74), None, None, 0.45, 0.6)
M("IW_Bldg_SteelDark", (0.07, 0.07, 0.075), None, None, 0.3, 0.3)
M("IW_Bldg_SteelGrey", (0.58, 0.59, 0.59), None, None, 0.3, 0.3)
M("IW_Bldg_SteelBrown", (0.36, 0.29, 0.23), None, None, 0.3, 0.3)
M("IW_Bldg_PipeGrey", (0.70, 0.69, 0.65), None, None, 0.25)
M("IW_Bldg_Parts", (1.0, 1.0, 1.0), T("Parts"), None, 1.0, 1.0,
  extra={"shader": "Iwatsuki/House Part", "props": {"_PartsTable": T("Parts", "Table"), "_FinishRelief": T("Finish", "Relief"), "_FinishTone": T("Finish", "Tone"),
                                                    "_TownNoise": TEXREL + "/Town/Town_Noise.png"}},
  note="all small parts (frames, pipes, pots, cloth): one paint per cell of two small pictures, written by write_parts() from the entries of this registry; relief and wear by finish (shade.py)")


# =============================================================================================== vector helpers
def add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def mul(a, s): return (a[0] * s, a[1] * s, a[2] * s)


def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def norm(a):
    l = math.sqrt(dot(a, a))
    return (a[0] / l, a[1] / l, a[2] / l) if l > 1e-12 else (0.0, 0.0, 1.0)


def newell(pts):
    n = [0.0, 0.0, 0.0]
    for i in range(len(pts)):
        a = pts[i]; b = pts[(i + 1) % len(pts)]
        n[0] += (a[1] - b[1]) * (a[2] + b[2]); n[1] += (a[2] - b[2]) * (a[0] + b[0]); n[2] += (a[0] - b[0]) * (a[1] + b[1])
    return norm(n)


def seed_of(*parts):
    return int(hashlib.md5(":".join(str(p) for p in parts).encode()).hexdigest()[:8], 16)


def own_rng(*what):
    """A random row of its own for one thing of the current building, e.g. own_rng("vent", round(a, 2)): the way to a new choice that moves no other (P3)."""
    return random.Random(seed_of(CTX.bid, "p3", *what))


# =============================================================================================== age and compass of a building
PERIODS = {"s40": 1970, "s50": 1980, "h1": 1990, "h10": 2002, "r1": 2017}     # 1965-75, 1975-85, 1985-95, 1996-2008, 2010-25 (research/F1_house_forms.md)
_AGES = {"A_old": (("s40", 0.40), ("s50", 0.45), ("h1", 0.15)), "A": (("s50", 0.30), ("h1", 0.35), ("h10", 0.30), ("r1", 0.05)), "B": (("h10", 0.40), ("r1", 0.60)),
         "C": (("s40", 0.30), ("s50", 0.50), ("h1", 0.20)), "D": (("s40", 1.0),), "E": (("s50", 0.20), ("h1", 0.50), ("h10", 0.30)), "F": (("s50", 0.35), ("h1", 0.40), ("h10", 0.25)),
         "J": (("s40", 0.35), ("s50", 0.45), ("h1", 0.20))}


def era_of(b):
    """Building period of a house, a key of PERIODS: every part of it (windows, doors, meters, roof, wall) is of that time or was put on later."""
    if b.get("era"):
        return b["era"]
    if b["type"] == "A" and b.get("zone") == "core" and b.get("id"):            # the form of a detached house and its period go together
        from . import form_choice
        return form_choice.of(b)["era"]
    r, table = random.Random(seed_of(b["id"], "era")).random(), _AGES.get("A_old" if b["type"] == "A" and b.get("roof") == "hip_tile" else b["type"], _AGES["A"])
    for k, share in table:
        r -= share
        if r < 0:
            return k
    return table[-1][0]


def compass(F):
    """Bearing a facade of the current building looks to: 0 = north, 90 = east (algae and driving rain: north; large windows, laundry: south)."""
    rot = CTX.xf[0] if CTX.xf else 0.0
    c, s_ = math.cos(rot), math.sin(rot)
    return math.degrees(math.atan2(F.n[0] * c - F.n[1] * s_, F.n[0] * s_ + F.n[1] * c)) % 360.0


# =============================================================================================== mesh builder
KEEP = ("IW_Bldg_ACBody", "IW_Bldg_PipeGrey", "IW_Bldg_SteelDark",       # in no building mesh any more (FR-316), but C# asks the registry for them (hose, kitchen fan, curtain rod)
        "IW_Bldg_Galvalume", "IW_Bldg_SidingMetal", "IW_Bldg_WhitePanel", "IW_Bldg_TimberDark", "IW_Bldg_Concrete", "IW_Bldg_Base")      # and meshes of other packages use them (station scenery, nature_border)
PARTS_GRID = 16         # cells per side of Bldg_Parts (8 px each): 256 paints, the number of a paint travels in the alpha of the vertex colour
# The cell of a paint is its place in this row, so it does not move when modules are added or imported in another order. A new paint needs no entry
# here: new ones follow in the order of their names.
PARTS_ORDER = tuple("IW_Bldg_" + n for n in (
    "Plywood BlockMortar Mailbox Nameplate LampFrost PotTerracotta PotWhite PlantLeaf PlantLeafDark FabricWhite FabricBlue FabricPink FabricYellow FabricGrey "
    "DishWhite SolarCollector DrumBlue Crate Pallet Fascia FasciaBrown Soffit PipeIvory PipeBrown AluFrame SteelDark SteelGrey SteelBrown PipeGrey ACBody Bronze").split())
# What a finish does (shader Iwatsuki/House Part; pictures: Tools/world/textures/bldg_tex/finish.py, one square per finish, its size in metres is the first number here).
#   size    metres of one square of the picture             bevel    mm, radius of the edges in the light
#   relief  strength of the normals                         sharp    0 = worn places fade in, 1 = chips with an outline
#   gloss   (lowest, highest): the smooth of M() is kept    metal    None = as in M()
#   under   what shows where it is worn, from its colour    gloss2   gloss of that                 wear   how readily it goes (0 = never)
#   spread  difference in tone between pieces               dust     what lies on level faces      bleed  how far what is under it runs down with the rain
_F = dict(size=1.0, bevel=2.0, relief=1.0, sharp=0.5, gloss=(0.0, 1.0), metal=None, under=lambda c: _mix(c, (0.5, 0.48, 0.44), 0.3), gloss2=0.1, wear=0.5, spread=0.03, dust=0.7, bleed=0.0)
FINISH_LOOK = {k: {**_F, **v} for k, v in {
    "alu": dict(size=0.5, bevel=1.2, relief=1.0, sharp=0.0, gloss=(0.46, 0.62), metal=0.62, under=lambda c: _mix(c, (0.66, 0.66, 0.64), 0.7), gloss2=0.30, wear=0.40, spread=0.02, dust=0.55),
    "alu_bronze": dict(size=0.5, bevel=1.2, relief=1.0, sharp=0.0, gloss=(0.44, 0.60), metal=0.50, under=lambda c: _mix(c, (0.52, 0.47, 0.42), 0.45), gloss2=0.28, wear=0.50, spread=0.03, dust=0.7),
    "steel_paint": dict(size=1.0, bevel=2.0, relief=1.0, sharp=0.92, gloss=(0.30, 0.52), metal=0.0, under=lambda c: (0.27, 0.155, 0.10), gloss2=0.12, wear=0.75, spread=0.03, dust=0.6, bleed=0.8),
    "galvanised": dict(size=0.5, bevel=1.5, relief=1.0, sharp=0.2, gloss=(0.36, 0.52), metal=0.60, under=lambda c: _mix(c, (0.40, 0.31, 0.24), 0.75), gloss2=0.12, wear=0.42, spread=0.05, dust=0.6, bleed=0.35),
    "alu_paint": dict(size=1.0, bevel=1.5, relief=0.6, sharp=0.0, gloss=(0.28, 0.55), metal=0.0, under=lambda c: _mix(c, (0.62, 0.61, 0.58), 0.35), gloss2=0.14, wear=0.55, spread=0.02, dust=0.7),
    "stainless": dict(size=0.5, bevel=1.5, relief=0.8, sharp=0.0, gloss=(0.52, 0.74), metal=0.78, under=lambda c: _mix(c, (0.50, 0.49, 0.46), 0.5), gloss2=0.40, wear=0.22, spread=0.02, dust=0.4),
    "rust": dict(size=0.5, bevel=2.5, relief=1.0, sharp=0.4, gloss=(0.08, 0.18), metal=0.0, under=lambda c: _mix(c, (0.17, 0.10, 0.07), 0.6), gloss2=0.08, wear=0.8, spread=0.08, dust=0.4, bleed=0.6),
    "plastic": dict(size=1.0, bevel=2.2, relief=1.0, sharp=0.0, gloss=(0.26, 0.60), metal=0.0, under=lambda c: _yellow(c), gloss2=0.16, wear=0.95, spread=0.035, dust=0.8),
    "rubber": dict(size=0.5, bevel=2.5, relief=1.0, sharp=0.0, gloss=(0.10, 0.25), metal=0.0, under=lambda c: _mix(c, (0.40, 0.39, 0.37), 0.35), gloss2=0.06, wear=0.7, spread=0.04, dust=1.0),
    "wood": dict(size=1.0, bevel=3.0, relief=1.0, sharp=0.1, gloss=(0.04, 0.20), metal=0.0, under=lambda c: _mix(_grey(c, 1.02), (0.50, 0.48, 0.45), 0.35), gloss2=0.05, wear=0.95, spread=0.09, dust=0.6),
    "wood_grey": dict(size=1.0, bevel=4.0, relief=1.5, sharp=0.1, gloss=(0.0, 0.10), metal=0.0, under=lambda c: _mix(_grey(c, 0.80), (0.33, 0.33, 0.30), 0.3), gloss2=0.02, wear=0.8, spread=0.14, dust=0.4),
    "wood_paint": dict(size=1.0, bevel=3.0, relief=1.0, sharp=0.85, gloss=(0.16, 0.36), metal=0.0, under=lambda c: (0.43, 0.37, 0.31), gloss2=0.06, wear=0.60, spread=0.04, dust=0.7),
    "concrete": dict(size=1.0, bevel=6.0, relief=1.0, sharp=0.1, gloss=(0.02, 0.14), metal=0.0, under=lambda c: tuple(q * f for q, f in zip(c, (0.62, 0.63, 0.57))), gloss2=0.04, wear=0.9, spread=0.05, dust=0.5),
    "render": dict(size=1.0, bevel=5.0, relief=0.34, sharp=0.1, gloss=(0.02, 0.10), metal=0.0, under=lambda c: tuple(q * f for q, f in zip(c, (0.74, 0.72, 0.68))), gloss2=0.04, wear=0.6, spread=0.03, dust=0.5),
    "ceramic": dict(size=0.5, bevel=4.0, relief=1.0, sharp=0.2, gloss=(0.18, 0.86), metal=0.0, under=lambda c: _mix(c, (0.44, 0.40, 0.34), 0.35), gloss2=0.45, wear=0.25, spread=0.03, dust=0.7),
    "cloth": dict(size=0.5, bevel=0.0, relief=1.0, sharp=0.0, gloss=(0.0, 0.05), metal=0.0, under=lambda c: _mix(c, (0.70, 0.67, 0.60), 0.25), gloss2=0.0, wear=0.5, spread=0.04, dust=0.2),
    "paper": dict(size=0.5, bevel=0.0, relief=1.0, sharp=0.0, gloss=(0.02, 0.12), metal=0.0, under=lambda c: _mix(c, (0.68, 0.60, 0.44), 0.4), gloss2=0.02, wear=0.9, spread=0.04, dust=0.3),
    "earth": dict(size=0.25, bevel=0.0, relief=1.0, sharp=0.2, gloss=(0.0, 0.06), metal=0.0, under=lambda c: _mix(c, (0.16, 0.18, 0.09), 0.5), gloss2=0.02, wear=0.5, spread=0.06, dust=0.0),
    "leaf": dict(size=0.25, bevel=0.0, relief=1.0, sharp=0.3, gloss=(0.18, 0.34), metal=0.0, under=lambda c: _mix(c, (0.52, 0.44, 0.17), 0.55), gloss2=0.12, wear=0.28, spread=0.10, dust=0.1)}.items()}
# paints without a finish of their own: the first word that their name contains
FINISH_OF = [(re.compile(w), f) for w, f in (
    ("Mailbox|Drum|Dish|ACBody|Hopper|Bracket", "steel_paint"), ("Stainless", "stainless"), ("AluPaint|SashWhite|SashCream", "alu_paint"), ("BronzeAlu|AluBronze|SashBronze|SashBlack|SashBrown", "alu_bronze"), ("Alu|Sash", "alu"), ("Bronze|Brass|Copper", "alu_bronze"), ("Rust", "rust"), ("Galv|Zinc", "galvanised"),
    ("Rubber|Gasket|Seal|Hose|Cable|Wire|Tyre", "rubber"), ("Leaf|Plant|Moss|Hedge", "leaf"), ("Soil|Earth", "earth"), ("Fabric|Cloth|Curtain|Awning|Noren|Towel|Rope", "cloth"), ("Paper|Shoji|Poster|Card", "paper"),
    ("SolarCollector|Glass|Tile|Ceramic|Porcelain|Glaze|Nameplate|Insulator", "ceramic"), ("Terracotta|Mortar|Concrete|Kerb|Stone|Block|Slab|Cement", "concrete"), ("Soffit|Plaster|Render|Stucco", "render"),
    ("WoodGrey|WoodOld|OldWood|Driftwood", "wood_grey"), ("Pallet|Plywood|Ladder|Bamboo|Timber|Log|WoodRaw", "wood"), ("Fascia|Barge|WoodPaint|Painted", "wood_paint"), ("Wood|Board|Plank|Beam|Lattice", "wood"), ("Pipe|Gutter|Duct|Pot|Crate|Plastic|Resin|Pvc|PVC|Lamp|Acryl", "plastic"),
    ("Steel|Iron|Metal|Rail", "steel_paint"))]


def _mix(a, b, t):
    return tuple(p + (q - p) * t for p, q in zip(a, b))


def _grey(c, k=1.0):
    g = 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]; return (g * k,) * 3


def _yellow(c):
    """Old plastic: light ones turn ivory, dark ones chalk."""
    g = _grey(c)[0]; return _mix(c, (min(1.0, g * 1.02 + 0.05), min(1.0, g * 0.96 + 0.03), g * 0.80), 0.6) if g > 0.45 else _mix(c, (0.55, 0.53, 0.50), 0.30)


def paint_finish(name):
    """The finish of a paint: what M() was told, else by its name, else by its gloss and metal."""
    m = MATERIALS[name]
    if FINISH.get(name) == "steel_paint" and re.search("Sash|Alu", name):          # painted aluminium does not rust
        return "alu_paint"
    return FINISH.get(name) or next((f for w, f in FINISH_OF if w.search(name[len("IW_Bldg_"):])), "steel_paint" if m["metallic"] > 0.25 else "plastic" if m["smoothness"] >= 0.2 else "render")


def parts_row():
    """Names in the order of their cells: every material that is only a paint: no picture, no light, no own shader, not see-through. Not the
    laundry (IW_Bldg_Cloth*): the small life code (IwWorldBuilder.SmallLife.cs) finds it by its material and lets it swing."""
    paint = [n for n, m in MATERIALS.items() if n != "IW_Bldg_Parts" and not n.startswith("IW_Bldg_Cloth") and not (
        m["albedo"] or m["normal"] or m["emission"] or m["emissionTex"] or m["cutout"] or "transparent" in m or "shader" in m or "props" in m)]
    row = [n if n in paint else None for n in PARTS_ORDER] + sorted(n for n in paint if n not in PARTS_ORDER)
    assert len(row) < PARTS_GRID ** 2, len(row)
    return row


def parts_cells():
    """name -> number of its cell in Bldg_Parts, row by row from the top left. Read once all modules have registered their materials."""
    if not PARTS:
        PARTS.update({n: k for k, n in enumerate(parts_row()) if n})
    return PARTS


def write_parts():
    """Bldg_Parts_Color = the paints. Bldg_Parts_Table = four fields of the same cells, read by the vertex shader (values 0..1):
      top left      metal, (number of the finish + 0.5) / 16, gloss of what is under the paint, gloss          bottom left   colour under the paint, readiness to wear
      top right     size / 2 m, bevel / 16 mm, relief / 2, sharpness                                           bottom right  spread / 0.25, dust, bleed, -"""
    from PIL import Image
    w = PARTS_GRID * 8; c = Image.new("RGB", (w, w), (128, 128, 128)); t = Image.new("RGBA", (2 * w, 2 * w), (0, 0, 0, 255))
    row = parts_row()
    for x, y, v in ((0, 0, (0, 8 + 16 * FINISHES.index("render"), 0, 25)), (w, 0, (128, 80, 0, 0)), (0, w, (128, 128, 128, 0)), (w, w, (0, 0, 0, 255))):         # empty cells, so also 255 = a mesh without vertex colours: plain grey
        t.paste(v, (x, y, x + w, y + w))
    for k, n in enumerate(row):
        if n:
            m = MATERIALS[n]; f = paint_finish(n); q = FINISH_LOOK[f]; x, y = k % PARTS_GRID * 8, k // PARTS_GRID * 8; b = lambda *v: tuple(max(0, min(255, round(255 * i))) for i in v)
            c.paste(b(*m["color"][:3]), (x, y, x + 8, y + 8))
            for dx, dy, v in ((0, 0, (m["metallic"] if q["metal"] is None else q["metal"], (FINISHES.index(FINISHES_MORE.get(f, f)) + 0.5) / 16, q["gloss2"], max(q["gloss"][0], min(q["gloss"][1], m["smoothness"])))),
                              (w, 0, (q["size"] / 2, q["bevel"] / 16, q["relief"] / 2, q["sharp"])), (0, w, (*q["under"](m["color"][:3]), q["wear"])), (w, w, (q["spread"] / 0.25, q["dust"], q["bleed"], 1.0))):
                t.paste(b(*v), (x + dx, y + dy, x + dx + 8, y + dy + 8))
    for im, kind in ((c, "Color"), (t, "Table")):
        p = os.path.join(REPO, T("Parts", kind)); os.makedirs(os.path.dirname(p), exist_ok=True); im.save(p)


PARTS = {}


DRESS = []              # called by MB.to_object for every mesh: f(mb) before the Blender mesh is made, f(mb, me) once it is there (walls.share_walls)


class Corner(tuple):
    """(u, v) of a polygon corner that also carries a vertex colour: c = (r, g, b, a), 0..1 as the shader reads it."""
    def __new__(cls, uv, c):
        o = tuple.__new__(cls, uv); o.c = c; return o


class MB:
    """Polygon soup with per-face material and UVs; vertices not shared (flat shading). C: colours (r, g, b, a) per corner of the faces that have some, by their number."""

    def __init__(self):
        self.C = {}
        self.V, self.F, self.UV, self.MI, self.mats, self._mi = [], [], [], [], [], {}
        self.X = []         # one entry per face: what shade.house() found out about it, or None
        self.gone = None    # bool per face: nobody sees it (far.unseen)

    def _m(self, name):
        assert name in MATERIALS, name
        if name not in self._mi:
            self._mi[name] = len(self.mats); self.mats.append(name)
        return self._mi[name]

    def poly(self, pts, mat, uv=None, basis=None):
        pts = [(float(p[0]), float(p[1]), float(p[2])) for p in pts]
        if uv is None:
            if basis is not None:
                e, s = basis
                uv = [(dot(p, e), dot(p, s)) for p in pts]
            else:
                n = newell(pts)
                if abs(n[2]) > 0.7:
                    uv = [(p[0], p[1]) for p in pts]
                else:
                    t = norm((-n[1], n[0], 0.0))
                    uv = [(p[0] * t[0] + p[1] * t[1], p[2]) for p in pts]
        b = len(self.V)
        self.V.extend(pts); self.F.append(tuple(range(b, b + len(pts)))); self.UV.append(list(uv)); self.MI.append(self._m(mat)); self.X.append(None)

    def poly_n(self, pts, n, mat, uv=None, basis=None):
        """Polygon whose winding is fixed so its normal points along n."""
        if dot(newell(pts), n) < 0:
            pts = pts[::-1]
            if uv is not None:
                uv = uv[::-1]
        self.poly(pts, mat, uv, basis)

    def tris(self):
        return sum(len(f) - 2 for f in self.F)

    def append(self, other, rot=0.0, off=(0, 0, 0)):
        c, s = math.cos(rot), math.sin(rot)
        b = len(self.V)
        self.C.update({len(self.F) + k: v for k, v in other.C.items()})
        for (x, y, zz) in other.V:
            self.V.append((x * c - y * s + off[0], x * s + y * c + off[1], zz + off[2]))
        for f, uv, mi, x in zip(other.F, other.UV, other.MI, other.X):
            self.F.append(tuple(i + b for i in f)); self.UV.append(uv); self.MI.append(self._m(other.mats[mi])); self.X.append(x)

    def share_parts(self):
        """FR-316: plain painted parts (frames, pipes, pots, cloth ...) draw together: one material, the number of the paint goes into the vertex colour (shade.dress)."""
        cells = parts_cells(); mats, mi, index = [], [], {}
        for i in self.MI:
            n = "IW_Bldg_Parts" if self.mats[i] in cells else self.mats[i]
            if n not in index:
                index[n] = len(mats); mats.append(n)
            mi.append(index[n])
        return mats, mi

    def to_object(self, name, location=(0, 0, 0), collection=None):
        """The Blender mesh. One with small parts in it also carries vertex colours, a third UV layer (the second belongs to the lightmap) and round normals: shade.dress()."""
        for f in DRESS:
            f(self)
        uv, sides, colours, normals, places = shade.dress(self, parts_cells(), SOFT)
        mats, mi = self.share_parts()
        parts, soft = "IW_Bldg_Parts" in mats, bool(SOFT.intersection(mats))
        me = bpy.data.meshes.new(name)
        V = self.V
        if parts:                               # every face has its own corners (poly), so a face can go back alone
            V = list(self.V)
            for i, p in zip((i for f in self.F for i in f), places.tolist()):
                V[i] = p
        me.from_pydata(V, [], self.F)
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.astype("f").ravel())
        if parts:
            me.uv_layers.new(name="Light")          # empty: IwLightmapUv writes the second layer at import
            me.uv_layers.new(name="Sides").data.foreach_set("uv", sides.astype("f").ravel())
            me.color_attributes.new("Col", "BYTE_COLOR", "CORNER").data.foreach_set("color_srgb", colours.astype("f").ravel())
        if any(type(p[0]) is Corner for p in self.UV):                       # vertex colours that a module gave itself (backdrop.py)
            at = me.color_attributes.get("Col") or me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
            at.data.foreach_set("color_srgb", [x for p, w in zip((q for f in self.UV for q in f), colours.tolist()) for x in getattr(p, "c", w)])
        if parts or soft:
            me.attributes.new("custom_normal", "FLOAT_VECTOR", "CORNER").data.foreach_set("vector", normals.astype("f").ravel())
        for mn in mats:
            me.materials.append(get_bmat(mn))
        me.polygons.foreach_set("material_index", mi)
        for f in DRESS:
            f(self, me)
        me.validate(clean_customdata=False)
        me.update()
        ob = bpy.data.objects.new(name, me)
        ob.location = location
        (collection or bpy.context.scene.collection).objects.link(ob)
        return ob


def obox(mb, o, A, B, C, mat, skip=(), uv_fn=None):
    """Parallelepiped from corner o with edge vectors A, B, C. `skip`: list of outward directions whose faces are left out."""
    if dot(cross(A, B), C) < 0:
        A, B = B, A
    c = {}
    for i in (0, 1):
        for j in (0, 1):
            for k in (0, 1):
                c[i, j, k] = add(add(add(o, mul(A, i)), mul(B, j)), mul(C, k))
    faces = [[c[0, 0, 0], c[0, 1, 0], c[1, 1, 0], c[1, 0, 0]], [c[0, 0, 1], c[1, 0, 1], c[1, 1, 1], c[0, 1, 1]],
             [c[0, 0, 0], c[1, 0, 0], c[1, 0, 1], c[0, 0, 1]], [c[1, 1, 0], c[0, 1, 0], c[0, 1, 1], c[1, 1, 1]],
             [c[0, 1, 0], c[0, 0, 0], c[0, 0, 1], c[0, 1, 1]], [c[1, 0, 0], c[1, 1, 0], c[1, 1, 1], c[1, 0, 1]]]
    for f in faces:
        n = newell(f)
        if any(dot(n, norm(s)) > 0.9 for s in skip):
            continue
        mb.poly(f, mat)


def box(mb, x0, x1, y0, y1, z0, z1, mat, skip=((0, 0, -1),)):
    obox(mb, (x0, y0, z0), (x1 - x0, 0, 0), (0, y1 - y0, 0), (0, 0, z1 - z0), mat, skip)


class Fa:
    """A facade: origin o (left end at z = 0 seen from outside), right vector r, outward normal n, length L."""

    def __init__(self, o, r, n, L):
        self.o, self.r, self.n, self.L = o, r, n, L

    def P(self, a, z, d=0.0):
        return (self.o[0] + self.r[0] * a + self.n[0] * d, self.o[1] + self.r[1] * a + self.n[1] * d, z + self.n[2] * d)


def rect_facades(x0, x1, y0, y1):
    """Facades of an axis box: front (-y), right (+x), back (+y), left (-x)."""
    return [Fa((x0, y0, 0), (1, 0, 0), (0, -1, 0), x1 - x0), Fa((x1, y0, 0), (0, 1, 0), (1, 0, 0), y1 - y0),
            Fa((x1, y1, 0), (-1, 0, 0), (0, 1, 0), x1 - x0), Fa((x0, y1, 0), (0, -1, 0), (-1, 0, 0), y1 - y0)]


def frect(mb, F, a0, a1, z0, z1, d, mat, uv=None):
    pts = [F.P(a0, z0, d), F.P(a1, z0, d), F.P(a1, z1, d), F.P(a0, z1, d)]
    mb.poly_n(pts, F.n, mat, uv)


def fbox(mb, F, a0, a1, z0, z1, d0, d1, mat, skip_back=True, extra_skip=()):
    o = F.P(a0, z0, d0)
    skip = [mul(F.n, -1)] if skip_back else []
    obox(mb, o, mul(F.r, a1 - a0), mul(F.n, d1 - d0), (0, 0, z1 - z0), mat, skip + list(extra_skip))


def quv(k):
    """UV rect of quadrant k (0..3, reading order from the top-left) of a 2 x 2 atlas."""
    u0 = (k % 2) * 0.5
    v1 = 1.0 - (k // 2) * 0.5
    return (u0 + 0.004, v1 - 0.5 + 0.004, u0 + 0.496, v1 - 0.004)


def rect_uv(r):
    u0, v0, u1, v1 = r
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


# =============================================================================================== counters of the report
STATS = {"windows": 0, "lit": 0, "lit_evening_only": 0, "lit_night": 0, "amado_closed": 0}
YARD = {"wall_m": 0.0, "pierced_m": 0.0, "piers": 0, "kits": 0, "post_kits": 0, "pads": 0, "pads_fit_car": 0, "carports": 0,
        "side_steps": 0, "buttresses": 0}   # U1 round 2 counts (report only)


# =============================================================================================== the building in work (asset upgrade U1, 2026-12-09)
# Tools/world/upgrade/PLAN.md, RESEARCH.md section 2 (R§2.x below). Small parts the player never walks on go into a separate
# per-building mesh named "<id>_detail" (no MeshCollider in Unity, IwWorldConfig.NoColliderTokens). New random choices use
# CTX.urng, a second generator per building, so the old rng sequence (lit windows, amado, balconies ...) stays identical.
class _Ctx:
    det = None      # detail MB of the current core building (None: write into the caller's mesh)
    urng = None     # U1 random generator of the current building
    walls = None    # pending wall quads that windows and doors cut openings into (None: walls are emitted at once)
    dec = None      # U1 round 2: transparent decals of the current core building (merged into "<chunk>_decal", no collider)
    xf = None       # U1 round 2: (rot, x, y) of the current building, local -> world
    poles = []      # U1 round 2: layout poles as (x, y, height) in Blender world coordinates
    cars = []       # U1 round 2: layout car props as (id, kit, x, y, facing)
    lanes = []      # R4S-6: lanes without a kerb as (polyline, half width)
    home = None     # centre of the current building
    props = []      # P3: all other layout props with a collider as (x, y, facing, half width, half length)
    vrng = None     # U2 fill: third random generator per building (U1 / old sequences stay identical)
    fill = None     # U2 fill: per-building fill settings while a core building is built (None: no fill)
    rims = None         # r3: light of the lit windows on the wall round them (window_rims.Rims)
    roof_style = None   # U2: roofing style the last add_roof chose ("jtile", "slate", "metal")
    bid = None          # id of the current building
    win_z = None        # LI-13: sill height of the window that is being glazed
    kit = None          # ST-11: thin roof parts of the current building (merged into "<chunk>_roofkit_detail": no collider, no shadow)
    rooms = None        # ST-9: rooms behind the shop windows of the current building [(facade, a0, shop_rooms.Room)]
    panes = None        # ST-9: glass panes before those rooms [MB]
    shop_floor = 0.1    # ST-9: floor level of the shop whose front is being built
    antenna = None      # U2: (x, y) of the TV antenna mast of the current building
    roof_overhang = None
    era = "s50"         # building period of the current building, a key of PERIODS (era_of)
    notes = {}          # what a module wants to remember of the current building (emptied for every building): CTX.notes["yard_gate"] = ...


CTX = _Ctx()
CAR_DIMS = {"Prop_KeiCar": (1.48, 3.40), "Prop_Minivan": (1.80, 4.70)}   # kit footprint (width, length), RESEARCH 1.1


def pole_r(h, z):
    """Concrete pole radius at height z (streets_world.pole_r, U1: taper 1/75, top diameter 0.19 m)."""
    rg, rt = (0.19 + h / 75.0) / 2, 0.095
    return rg + (rt - rg) * max(0.0, min(h, z)) / h


def to_local(wx, wy):
    rot, cx, cy = CTX.xf
    c, s_ = math.cos(rot), math.sin(rot)
    dx, dy = wx - cx, wy - cy
    return (dx * c + dy * s_, -dx * s_ + dy * c)


def load_props(L):
    with open(os.path.join(REPO, "Assets", "Iwatsuki", "Art", "Kit", "Prop_Colliders.json"), encoding="utf-8") as f:
        box_of = json.load(f)["colliders"]
    CTX.props = [(p["pos"][0], p["pos"][2], float(p.get("facing", 0.0)), box_of[p["kit"]]["size"][0] / 2, box_of[p["kit"]]["size"][2] / 2)
                 for p in L.get("props", []) if box_of.get(p["kit"]) and p["kit"] not in CAR_DIMS]          # null: a kit without a collider (P4)


def props_on(F, a0, a1, reach):
    """P3: layout props that stand in front of the facade: their (a from, a to, d from) on it, nearer than reach."""
    out = []
    if CTX.xf is None:
        return out
    for x, y, fc, hw, hl in CTX.props:
        if abs(x - CTX.xf[1]) + abs(y - CTX.xf[2]) > 45:
            continue
        q = to_local(x, y); v = (q[0] - F.o[0], q[1] - F.o[1])
        a, d = v[0] * F.r[0] + v[1] * F.r[1], v[0] * F.n[0] + v[1] * F.n[1]
        t = math.radians(fc); o = to_local(CTX.xf[1] + math.sin(t), CTX.xf[2] + math.cos(t))        # forward of the prop, local
        fa, fd = abs(o[0] * F.r[0] + o[1] * F.r[1]), abs(o[0] * F.n[0] + o[1] * F.n[1])
        ha, hd = fa * hl + fd * hw, fd * hl + fa * hw
        if d > -0.2 and d - hd < reach and a + ha > a0 and a - ha < a1:
            out.append((a - ha, a + ha, d - hd))
    return out


def poles_on(F, a0, a1, z, reach):
    """Layout poles near facade F (review U1-1 Buildings 3): [(a, d, r)] in F's coordinates (a along, d out of the wall, r the
    pole radius at height z) for poles within [a0 - reach, a1 + reach] and less than `reach` in front of the wall."""
    out = []
    if CTX.xf is None:
        return out
    for (px, py, h) in CTX.poles:
        lx, ly = to_local(px, py)
        if abs(lx - F.o[0]) > 40 or abs(ly - F.o[1]) > 40:
            continue
        v = (lx - F.o[0], ly - F.o[1], 0.0)
        fa, fd = dot(v, F.r), dot(v, F.n)
        r = pole_r(h, z)
        if a0 - reach - r < fa < a1 + reach + r and -r < fd - r < reach:
            out.append((fa, fd, r))
    return out


def pole_pieces(F, a0, a1, z, d, gap=0.03):
    """Split [a0, a1] of a part that sticks d out of the wall (at height z) around layout poles: [(b0, b1, depth)], depth
    reduced so the part clears the pole by `gap`; pieces that would be thinner than 3 cm are dropped."""
    cuts = sorted((fa - r - gap, fa + r + gap, fd - r - gap) for fa, fd, r in poles_on(F, a0, a1, z, d + gap))
    out, cur = [], a0
    for c0, c1, dd in cuts:
        if c1 <= cur or c0 >= a1:
            continue
        if c0 > cur:
            out.append((cur, c0, d))
        if dd >= 0.03:
            out.append((max(cur, c0), min(a1, c1), min(d, dd)))
        cur = max(cur, c1)
    if cur < a1:
        out.append((cur, a1, d))
    return [p for p in out if p[1] - p[0] > 0.02]


def dmb(mb):
    """The mesh that takes detail parts (no collider) for a part that would otherwise go into mb."""
    return CTX.det if CTX.det is not None else mb


def U():
    return CTX.urng if CTX.urng is not None else random.Random(1)


# =============================================================================================== small solids
def tube(mb, pts, r, mat, sides=6, caps=False, half=False, up=None):
    """Round pipe along a polyline (each segment a prism, ends overlap by r at the bends). half: open half-round (gutter),
    bottom half around `up`."""
    for p0, p1 in zip(pts[:-1], pts[1:]):
        dvec = sub(p1, p0)
        L = math.sqrt(dot(dvec, dvec))
        if L < 1e-6:
            continue
        dn = mul(dvec, 1.0 / L)
        uu = up or (Z if abs(dn[2]) < 0.9 else (1.0, 0.0, 0.0))
        e1 = norm(cross(dn, uu))
        e2 = norm(cross(e1, dn))
        q0 = sub(p0, mul(dn, r * 0.6)) if len(pts) > 2 and p0 is not pts[0] else p0
        q1 = add(p1, mul(dn, r * 0.6)) if len(pts) > 2 and p1 is not pts[-1] else p1
        if half:
            angs = [math.pi + math.pi * i / sides for i in range(sides + 1)]
        else:
            angs = [2 * math.pi * i / sides for i in range(sides + 1)]
        ring = [add(mul(e1, math.cos(t) * r), mul(e2, math.sin(t) * r)) for t in angs]
        for i in range(len(ring) - 1):
            c0, c1 = ring[i], ring[i + 1]
            quad = [add(q0, c0), add(q0, c1), add(q1, c1), add(q1, c0)]
            mid = norm(add(c0, c1))
            mb.poly_n(quad, mid, mat, uv=[(0, 0), (0.1, 0), (0.1, L), (0, L)])
            if half:   # inside of the gutter
                mb.poly_n(quad[::-1], mul(mid, -1), mat, uv=[(0, 0), (0.1, 0), (0.1, L), (0, L)])
        if caps and not half:
            for q, s in ((q0, -1), (q1, 1)):
                mb.poly_n([add(q, c) for c in ring[:-1]], mul(dn, s), mat)


def fprofile(mb, F, a0, a1, prof, mat, caps=True):
    """Extrude a convex 2D profile [(d, z), ...] (d out of the wall) along facade F from a0 to a1."""
    cx = sum(p[0] for p in prof) / len(prof); cz = sum(p[1] for p in prof) / len(prof)
    n = len(prof)
    for i in range(n):
        (d0, z0), (d1, z1) = prof[i], prof[(i + 1) % n]
        nd, nz = (z1 - z0), -(d1 - d0)
        mx, mz = (d0 + d1) / 2 - cx, (z0 + z1) / 2 - cz
        if nd * mx + nz * mz < 0:
            nd, nz = -nd, -nz
        nn = add(mul(F.n, nd), (0, 0, nz))
        if abs(nn[0]) + abs(nn[1]) + abs(nn[2]) < 1e-9:
            continue
        mb.poly_n([F.P(a0, z0, d0), F.P(a1, z0, d0), F.P(a1, z1, d1), F.P(a0, z1, d1)], norm(nn), mat)
    if caps:
        mb.poly_n([F.P(a0, z, d) for d, z in prof], mul(F.r, -1), mat)
        mb.poly_n([F.P(a1, z, d) for d, z in prof], F.r, mat)


def bevel_slab(mb, F, a0, a1, z0, z1, d0, d1, mat, bev=0.015, caps=True):
    """Slab / sill / cap with a bevel on its two outer horizontal edges (R§0: 5-20 mm bevels catch the low sun)."""
    b = min(bev, (z1 - z0) / 3, (d1 - d0) / 3)
    fprofile(mb, F, a0, a1, [(d0, z0), (d1 - b, z0), (d1, z0 + b), (d1, z1 - b), (d1 - b, z1), (d0, z1)], mat, caps)


def strap(mb, F, a, z, d0, d1, mat, w=0.03, t=0.006):
    fbox(mb, F, a - w / 2, a + w / 2, z - t, z, d0, d1, mat, skip_back=False)


def pipe4(mb, p0, p1, w, mat):
    """Square pipe from p0 to p1 (4 sides only)."""
    A = sub(p1, p0)
    d = norm(A)
    up = Z if abs(d[2]) < 0.9 else (1, 0, 0)
    B = mul(norm(cross(d, up)), w)
    C = mul(norm(cross(B, d)), w)
    o = sub(sub(p0, mul(B, 0.5)), mul(C, 0.5))
    obox(mb, o, A, B, C, mat, skip=[d, mul(d, -1)])


def slots(L, margin, pitch):
    n = max(0, int((L - 2 * margin) // pitch) + 1) if L > 2 * margin else 0
    if n <= 0:
        return []
    span = (n - 1) * pitch
    s0 = (L - span) / 2
    return [s0 + i * pitch for i in range(n)]


def _clip(pts, f):
    out = []
    n = len(pts)
    for i in range(n):
        A, B = pts[i], pts[(i + 1) % n]
        fa, fb = f(A), f(B)
        if fa >= 0:
            out.append(A)
        if (fa >= 0) != (fb >= 0):
            t = fa / (fa - fb)
            out.append(add(A, mul(sub(B, A), t)))
    return out


def offset_convex(pts, d):
    """Inward offset of a convex CCW polygon by d."""
    n = len(pts)
    lines = []
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        dx, dy = b[0] - a[0], b[1] - a[1]
        l = math.hypot(dx, dy)
        nx, ny = -dy / l, dx / l  # inward (left) normal for CCW
        lines.append(((a[0] + nx * d, a[1] + ny * d), (dx, dy)))
    out = []
    for i in range(n):
        (p, r), (q, s) = lines[i - 1], lines[i]
        den = r[0] * s[1] - r[1] * s[0]
        if abs(den) < 1e-9:
            out.append(q)
            continue
        t = ((q[0] - p[0]) * s[1] - (q[1] - p[1]) * s[0]) / den
        out.append((p[0] + r[0] * t, p[1] + r[1] * t))
    return out


def rect(W, D, x0=None, y0=None):
    x0 = -W / 2 if x0 is None else x0
    y0 = -D / 2 if y0 is None else y0
    return [(x0, y0), (x0 + W, y0), (x0 + W, y0 + D), (x0, y0 + D)]


# =============================================================================================== U2 fill (fill pass U2, 2026-12-10)
# Tools/world/fill/PLAN.md "buildings": backs and sides look finished (back door with canopy, bath / toilet / kitchen windows, vent
# hoods, AC units, water heaters, drain pipes), summer facade fill (sudare blinds, balcony pots / laundry / AC / BS dishes, solar
# water heaters on old tile roofs), porch lamps lit only at night, and the back-land workshop type J. Every U2 choice uses CTX.vrng
# (Random(md5(id:variant:u2))), so the old rng and the U1 urng sequences, and with them every U1 / U0 choice, stay identical.
FILL = {"back_doors": 0, "back_windows": 0, "side_windows": 0, "vent_hoods": 0, "ac_units": 0, "water_heaters": 0, "drain_pipes": 0,
        "porch_lamps": 0, "porch_lamps_lit": 0, "gate_lamps_lit": 0, "sudare": 0, "pots": 0, "laundry_items": 0, "dishes": 0,
        "solar_heaters": 0, "workshops": 0, "clutter": 0, "rainpipes": 0}
SUDARE_P = {"A": 0.16, "B": 0.04, "C": 0.12, "D": 0.30, "E": 0.10, "F": 0.0, "J": 0.0}


def V():
    return CTX.vrng if CTX.vrng is not None else random.Random(2)


def begin_fill(b):
    """Start the U2 fill of one core building (called by buildings.build_mesh())."""
    CTX.vrng = random.Random(seed_of(b["id"], b["variant"], "u2"))
    CTX.fill = {"sudare_p": SUDARE_P.get(b["type"], 0.1), "extra_rot": 0.0}
    # U2 round 2 (review buildings S2): back land = core buildings with no street frontage or tagged by the layout as back land:
    # 60 % of back-door / workshop lamps lit at night (else 30 % / 40 %), +30 % of the dark windows lit at night only
    if is_backland(b):
        CTX.fill.update({"back_lit": 0.6, "shop_lit": 0.65, "night_extra": 0.3})
    CTX.roof_style = CTX.roof_overhang = CTX.antenna = None


def is_backland(b):
    return b.get("zone") == "core" and (not b.get("frontage") or b.get("u2") == "backland" or b.get("type") == "J")


def end_fill():
    CTX.vrng = CTX.fill = CTX.roof_style = CTX.roof_overhang = CTX.antenna = None


def fill_on():
    return CTX.fill is not None


def world_to_local_dir(dx, dy):
    """A horizontal world direction (Blender x east, y north) in the current building's local frame."""
    rot = CTX.xf[0] if CTX.xf is not None else 0.0
    rot += (CTX.fill or {}).get("extra_rot", 0.0)
    c, s_ = math.cos(rot), math.sin(rot)
    return (dx * c + dy * s_, -dx * s_ + dy * c, 0.0)


# =============================================================================================== Blender materials
def material_preview_colors():
    """Workbench colour per material: mean albedo texture x colour (sRGB), lit materials brightened."""
    from PIL import Image
    out = {}
    cache = {}
    for name, m in MATERIALS.items():
        c = m["color"]
        if m["albedo"]:
            p = os.path.join(REPO, m["albedo"])
            if p not in cache:
                im = Image.open(p).convert("RGBA").resize((64, 64))
                data = list(im.get_flattened_data()) if hasattr(im, "get_flattened_data") else list(im.getdata())
                px = [q for q in data if q[3] > 127] or data
                cache[p] = [sum(q[i] for q in px) / len(px) / 255 for i in range(3)]
            a = cache[p]
            c = [a[i] * c[i] for i in range(3)]
        if m["emission"]:
            c = [min(1.0, 0.25 + 0.9 * c[i] * 1.2) for i in range(3)]
        out[name] = tuple(c)
    return out


PREVIEW = {}


def get_bmat(name):
    m = bpy.data.materials.get(name)
    if m is None:
        m = wlib.mat(name, PREVIEW.get(name, (0.5, 0.5, 0.5)),
                     emission=MATERIALS[name]["emission"] if MATERIALS[name]["emission"] else None)
    return m
