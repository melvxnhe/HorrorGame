"""buildings.py - procedural buildings of the Iwatsuki world (owner: buildings; WORLD.md, brief W§3, W§4, W§5a, W§8).

One command rebuilds everything the buildings owner writes:
    /home/user/bpyvenv/bin/python Tools/world/blender/buildings.py            # textures + chunks + materials json
    /home/user/bpyvenv/bin/python Tools/world/blender/buildings.py --no-tex   # skip the texture script
    /home/user/bpyvenv/bin/python Tools/world/blender/buildings.py --preview [--view=origin ...] [--no-others]
                                                                    # also render Cycles previews to /tmp (no export needed: --no-export)

Reads every building of Assets/Iwatsuki/Layout/iwatsuki_layout.json and builds it at its true world position
(Blender X east, Y north = layout z, Z up). Core buildings get catalogue detail (W§4 A-G), backdrop buildings are
cheap boxes with roof shapes and a window atlas, landmarks (condo tower, station, bell tower) are modelled.
Writes Assets/Iwatsuki/Art/World/Bldg_*.fbx (via wlib.export_fbx) and Tools/world/materials/buildings.json.
Deterministic: every random choice comes from random.Random(md5(building id + variant)).
"""
import hashlib
import json
import math
import os
import random
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wlib  # noqa: E402
import bpy  # noqa: E402

REPO = wlib.REPO
TEXREL = "Assets/Iwatsuki/Art/Textures"
SIGN_INDEX = os.path.join(REPO, TEXREL, "Bldg_SignBand", "Bldg_Signs_index.json")
MAT_JSON = os.path.join(REPO, "Tools", "world", "materials", "buildings.json")
Z = (0.0, 0.0, 1.0)


# =============================================================================================== materials
def T(name, kind="Color"):
    return f"{TEXREL}/Bldg_{name}/Bldg_{name}_{kind}.png"


MATERIALS = {}


def M(name, color, albedo=None, normal=None, smooth=0.1, metal=0.0, emission=None, emissionTex=None, tiling=(1, 1),
      cutout=False, night=False, note=""):
    MATERIALS[name] = {"color": [round(c, 4) for c in color], "albedo": albedo, "normal": normal, "smoothness": smooth,
                       "metallic": metal, "emission": list(emission) if emission else None, "emissionTex": emissionTex,
                       "tiling": [round(t, 6) for t in tiling], "cutout": cutout, "night_only_emission": night,
                       "note": note}


# walls (W§4: mortar beige/grey, ribbed siding, galvalume, brick tile, mosaic, white panel, dark timber)
M("IW_Bldg_MortarBeige", (0.90, 0.82, 0.68), T("Mortar"), T("Mortar", "Normal"), 0.08, tiling=(0.25, 0.25))
M("IW_Bldg_MortarGrey", (0.74, 0.74, 0.72), T("Mortar"), T("Mortar", "Normal"), 0.08, tiling=(0.25, 0.25))
M("IW_Bldg_PlasterWhite", (0.95, 0.94, 0.91), T("Mortar"), T("Mortar", "Normal"), 0.1, tiling=(0.25, 0.25))
M("IW_Bldg_ConcreteWhite", (0.88, 0.88, 0.86), T("Mortar"), T("Mortar", "Normal"), 0.08, tiling=(0.25, 0.25))
M("IW_Bldg_WhitePanel", (0.95, 0.95, 0.94), T("Panel"), T("Panel", "Normal"), 0.2, tiling=(0.25, 0.25))
M("IW_Bldg_SidingMetal", (0.84, 0.85, 0.86), T("Siding"), T("Siding", "Normal"), 0.35, 0.2, tiling=(0.5, 0.5))
M("IW_Bldg_Galvalume", (0.30, 0.31, 0.33), T("Siding"), T("Siding", "Normal"), 0.4, 0.4, tiling=(0.5, 0.5))
M("IW_Bldg_BrickTile", (0.82, 0.70, 0.64), T("BrickTile"), T("BrickTile", "Normal"), 0.15, tiling=(0.5, 0.5),
  note="brown brick tile (W§3.2, W§3.6)")
M("IW_Bldg_BrickRed", (1.0, 0.86, 0.82), T("BrickTile"), T("BrickTile", "Normal"), 0.15, tiling=(0.5, 0.5),
  note="red-brick tile ground floor of the P2 clinic (W§3.3)")
M("IW_Bldg_MosaicWhite", (0.95, 0.94, 0.92), T("Mosaic"), T("Mosaic", "Normal"), 0.3, tiling=(1, 1))
M("IW_Bldg_TimberDark", (1, 1, 1), T("Timber"), T("Timber", "Normal"), 0.15, tiling=(0.5, 0.5))
M("IW_Bldg_Louvre", (1, 1, 1), T("Louvre"), T("Louvre", "Normal"), 0.15, tiling=(0.5, 0.5),
  note="dark timber-look louvres of museum and hall (W§3.6)")
M("IW_Bldg_Concrete", (0.92, 0.92, 0.90), T("Concrete"), None, 0.05, tiling=(0.25, 0.25))
M("IW_Bldg_Base", (0.62, 0.62, 0.61), T("Concrete"), None, 0.05, tiling=(0.25, 0.25), note="foundation band")
M("IW_Bldg_ConcretePad", (0.80, 0.80, 0.78), T("Concrete"), None, 0.05, tiling=(0.25, 0.25), note="parking pads")
M("IW_Bldg_Stone", (0.66, 0.64, 0.60), T("Concrete"), None, 0.1, tiling=(0.25, 0.25))
M("IW_Bldg_BlockWall", (1, 1, 1), T("Block"), T("Block", "Normal"), 0.05, tiling=(0.5, 0.5),
  note="concrete-block front walls 390 x 190 mm (W§5)")
M("IW_Bldg_WhiteMetal", (0.97, 0.97, 0.97), T("WhiteMetal"), T("WhiteMetal", "Normal"), 0.35, 0.1, tiling=(0.25, 0.25))
M("IW_Bldg_Earth", (1, 1, 1), T("Earth"), None, 0.02, tiling=(0.25, 0.25), note="bell tower earth platform (W§3.7)")
# roofs (W§4 A/B, W§3.6 G, W§3.7)
M("IW_Roof_TileGrey", (0.66, 0.67, 0.68), T("RoofTile"), T("RoofTile", "Normal"), 0.25, tiling=(0.5, 0.5))
M("IW_Roof_TileDark", (0.40, 0.41, 0.43), T("RoofTile"), T("RoofTile", "Normal"), 0.25, tiling=(0.5, 0.5))
M("IW_Roof_TileBlue", (0.32, 0.44, 0.66), T("RoofTile"), T("RoofTile", "Normal"), 0.6, tiling=(0.5, 0.5),
  note="blue glazed tile (W§3.5)")
M("IW_Roof_MetalDark", (0.26, 0.27, 0.28), T("RoofSeam"), T("RoofSeam", "Normal"), 0.45, 0.5, tiling=(0.5, 0.5))
M("IW_Roof_Galvalume", (0.40, 0.41, 0.43), T("RoofSeam"), T("RoofSeam", "Normal"), 0.45, 0.5, tiling=(0.5, 0.5))
M("IW_Roof_Flat", (0.85, 0.85, 0.84), T("FlatRoof"), None, 0.05, tiling=(0.125, 0.125))
# details
M("IW_Bldg_AluFrame", (0.74, 0.75, 0.74), None, None, 0.45, 0.6)
M("IW_Bldg_SteelDark", (0.07, 0.07, 0.075), None, None, 0.3, 0.3)
M("IW_Bldg_SteelGrey", (0.58, 0.59, 0.59), None, None, 0.3, 0.3)
M("IW_Bldg_SteelBrown", (0.36, 0.29, 0.23), None, None, 0.3, 0.3)
M("IW_Bldg_PipeGrey", (0.70, 0.69, 0.65), None, None, 0.25)
M("IW_Bldg_Amado", (0.82, 0.82, 0.80), T("Amado"), T("Amado", "Normal"), 0.3, 0.3, note="closed rain shutters")
M("IW_Bldg_AmadoBrown", (0.60, 0.50, 0.42), T("Amado"), T("Amado", "Normal"), 0.3, 0.3)
M("IW_Bldg_Shutter", (0.80, 0.81, 0.82), T("Shutter"), T("Shutter", "Normal"), 0.35, 0.35, note="roll-up steel shutters (W§4 C)")
M("IW_Bldg_Rail", (0.85, 0.85, 0.85), T("Rail"), None, 0.4, 0.5, cutout=True)
M("IW_Bldg_Fence", (1, 1, 1), T("Fence"), None, 0.3, 0.3, cutout=True)
M("IW_Bldg_Grille", (0.9, 0.9, 0.9), T("Grille"), None, 0.4, 0.5, cutout=True)
M("IW_Bldg_Lattice", (1, 1, 1), T("Lattice"), None, 0.1, cutout=True, note="machiya lattice (W§4 D)")
M("IW_Bldg_ScaffoldNet", (1, 1, 1), T("ScaffoldNet"), None, 0.05, cutout=True, tiling=(0.5, 0.5))
M("IW_Bldg_Door", (1, 1, 1), T("Door"), None, 0.3)
M("IW_Bldg_ACBody", (0.85, 0.84, 0.80), None, None, 0.3)
M("IW_Bldg_ACFront", (1, 1, 1), T("ACUnit"), None, 0.3)
M("IW_Bldg_Solar", (1, 1, 1), T("Solar"), None, 0.75, 0.2, tiling=(1.0, 1 / 1.65), note="museum roof solar panels (W§2.1 P10)")
M("IW_Bldg_Bronze", (0.30, 0.24, 0.17), None, None, 0.45, 0.8, note="bell (W§3.7)")
M("IW_Bldg_PilotisFloor", (1, 1, 1), T("PilotisFloor"), None, 0.1, note="clinic pilotis floor, bay numbers (W§3.3)")
# windows (W§8 evening = many lit windows, night = "a few lit windows"; review 2026-12-09): of the core windows ~15 % are lit in
# both scenes (LitWarm / LitCool), ~13 % only in the evening (LitWarmEve / LitCoolEve, whose registry entries <name>_Night are dark
# glass: IwNightEmissives swaps <name> -> <name>_Night in the night scene) and ~6 % only at night (LitNight, night_only_emission):
# evening ~28 %, night ~22 %.
M("IW_Window_Dark", (1, 1, 1), T("WinDark"), None, 0.88, note="unlit aluminium sash glass, 2x2 variant atlas")
M("IW_Window_LitWarm", (1, 1, 1), T("WinLit"), None, 0.7, emission=(0.95, 0.74, 0.48), emissionTex=T("WinLit", "Emission"),
  note="warm lit window, evening and night (W§8)")
M("IW_Window_LitCool", (0.86, 0.92, 1.0), T("WinLit"), None, 0.7, emission=(0.72, 0.80, 0.88), emissionTex=T("WinLit", "Emission"),
  note="fluorescent-lit office / stair window, evening and night")
M("IW_Window_LitNight", (1, 1, 1), T("WinLit"), None, 0.7, emission=(0.92, 0.68, 0.42), emissionTex=T("WinLit", "Emission"),
  night=True, note="windows that light only in the night scene")
M("IW_Window_LitWarmEve", (1, 1, 1), T("WinLit"), None, 0.7, emission=(0.95, 0.74, 0.48), emissionTex=T("WinLit", "Emission"),
  note="warm lit window in the evening only; its _Night entry is dark glass (people go to bed)")
M("IW_Window_LitWarmEve_Night", (1, 1, 1), T("WinDark"), None, 0.88, note="night state of IW_Window_LitWarmEve: unlit (same UVs)")
M("IW_Window_LitCoolEve", (0.86, 0.92, 1.0), T("WinLit"), None, 0.7, emission=(0.72, 0.80, 0.88), emissionTex=T("WinLit", "Emission"),
  note="fluorescent-lit window in the evening only (offices close)")
M("IW_Window_LitCoolEve_Night", (1, 1, 1), T("WinDark"), None, 0.88, note="night state of IW_Window_LitCoolEve: unlit")
M("IW_Bldg_ShopGlass", (0.55, 0.55, 0.56), T("ShopFront"), None, 0.85, note="closed shop, interior dim")
M("IW_Bldg_ShopGlassLit", (1, 1, 1), T("ShopFront"), None, 0.8, emission=(0.85, 0.80, 0.68),
  emissionTex=T("ShopFront", "Emission"), note="open shop, lit interior")
M("IW_Bldg_ShopGlassLit_Night", (0.55, 0.55, 0.56), T("ShopFront"), None, 0.85,
  note="night state of IW_Bldg_ShopGlassLit: closed, unlit like IW_Bldg_ShopGlass (lighting tuner 2026-12-09: small shops close in the "
       "evening; W§9 the convenience store is the only bright place at night; the lit shop fronts alone put 20-30 of 255 on Pref Rd 2 night frames)")
M("IW_Bldg_StoreGlass", (1, 1, 1), T("StoreFront"), None, 0.85, emission=(1.0, 1.0, 0.97), emissionTex=T("StoreFront", "Emission"),
  note="convenience store, the brightest place at night (W§8)")
M("IW_Bldg_CivicGlass", (0.9, 0.9, 0.95), T("CurtainWall"), None, 0.9, tiling=(1 / 3, 1 / 3))
M("IW_Bldg_CivicGlassLit", (0.9, 0.9, 0.95), T("CurtainWall"), None, 0.9, emission=(0.95, 0.86, 0.70),
  emissionTex=T("CurtainWall", "Emission"), tiling=(1 / 3, 1 / 3), note="lit lobby / café / station concourse")
# signs (W§5a: invented names, Noto CJK baked into the atlas)
M("IW_Bldg_SignBand", (1, 1, 1), T("SignBand"), None, 0.3)
M("IW_Bldg_SignBandLit", (1, 1, 1), T("SignBand"), None, 0.3, emission=(0.80, 0.80, 0.78), emissionTex=T("SignBand", "Emission"),
  note="internally lit sign bands")
M("IW_Bldg_SignVert", (1, 1, 1), T("SignVert"), None, 0.3)
M("IW_Bldg_SignVertLit", (1, 1, 1), T("SignVert"), None, 0.3, emission=(0.85, 0.85, 0.82), emissionTex=T("SignVert", "Emission"))
# backdrop facades (window atlas 4 x 4 bays of 4.0 x 2.9 m, ~28 % lit windows)
FACADE_TINTS = {"Beige": (0.92, 0.84, 0.70), "Grey": (0.76, 0.76, 0.74), "White": (0.96, 0.96, 0.94), "Brick": (0.64, 0.44, 0.35),
                "Siding": (0.80, 0.81, 0.82), "Dark": (0.36, 0.37, 0.39), "Timber": (0.40, 0.31, 0.24)}
for _t, _c in FACADE_TINTS.items():
    M(f"IW_Bldg_Facade{_t}", _c, T("Facade"), None, 0.15, emission=(0.85, 0.72, 0.52), emissionTex=T("Facade", "Emission"),
      tiling=(1 / 16, 1 / 11.6), note="backdrop facade with baked windows, lit ones in emission (evening: ~28 % of the bays)")
    M(f"IW_Bldg_Facade{_t}_Night", _c, T("Facade"), None, 0.15, emission=(0.85, 0.72, 0.52), emissionTex=T("Facade", "EmissionNight"),
      tiling=(1 / 16, 1 / 11.6), note="night state (IwNightEmissives): ~10 % of the bays lit, W§8 'a few lit windows'")

WALL_MAT = {"mortar_beige": "IW_Bldg_MortarBeige", "mortar_grey": "IW_Bldg_MortarGrey", "siding_metal": "IW_Bldg_SidingMetal",
            "galvalume_dark": "IW_Bldg_Galvalume", "white_panel": "IW_Bldg_WhitePanel", "brick_tile": "IW_Bldg_BrickTile",
            "mosaic_white": "IW_Bldg_MosaicWhite", "timber_dark": "IW_Bldg_TimberDark", "concrete_white": "IW_Bldg_ConcreteWhite",
            "plaster_white": "IW_Bldg_PlasterWhite", "none": "IW_Bldg_MortarGrey"}
WALL_FACADE = {"mortar_beige": "Beige", "mortar_grey": "Grey", "siding_metal": "Siding", "galvalume_dark": "Dark",
               "white_panel": "White", "brick_tile": "Brick", "mosaic_white": "White", "timber_dark": "Timber",
               "concrete_white": "White", "plaster_white": "White", "none": "Grey"}
ROOF_MAT = {"grey": "IW_Roof_TileGrey", "dark_grey": "IW_Roof_TileDark", "blue_glazed": "IW_Roof_TileBlue",
            "dark_metal": "IW_Roof_MetalDark"}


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


# =============================================================================================== mesh builder
class MB:
    """Polygon soup with per-face material and UVs; vertices not shared (flat shading)."""

    def __init__(self):
        self.V, self.F, self.UV, self.MI, self.mats, self._mi = [], [], [], [], [], {}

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
        self.V.extend(pts); self.F.append(tuple(range(b, b + len(pts)))); self.UV.append(list(uv)); self.MI.append(self._m(mat))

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
        for (x, y, zz) in other.V:
            self.V.append((x * c - y * s + off[0], x * s + y * c + off[1], zz + off[2]))
        for f, uv, mi in zip(other.F, other.UV, other.MI):
            self.F.append(tuple(i + b for i in f)); self.UV.append(uv); self.MI.append(self._m(other.mats[mi]))

    def to_object(self, name, location=(0, 0, 0), collection=None):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.V, [], self.F)
        uvl = me.uv_layers.new(name="UVMap")
        k = 0
        for poly_uv in self.UV:
            for (u, v) in poly_uv:
                uvl.data[k].uv = (u, v); k += 1
        for mn in self.mats:
            me.materials.append(get_bmat(mn))
        me.polygons.foreach_set("material_index", self.MI)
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


def sign_quad(mb, center, n, w, h, mat, uvr):
    """Text-bearing quad facing n (reads correctly from the front)."""
    right = norm(cross(Z, n))
    bl = add(add(center, mul(right, -w / 2)), (0, 0, -h / 2))
    pts = [bl, add(bl, mul(right, w)), add(add(bl, mul(right, w)), (0, 0, h)), add(bl, (0, 0, h))]
    mb.poly(pts, mat, rect_uv(uvr))


def bg_uv(r):
    """A tiny UV patch inside the left margin of an atlas cell = the sign's background colour."""
    u0, v0, u1, v1 = r
    vm = (v0 + v1) / 2
    return (u0 + 0.0015, vm - 0.0015, u0 + 0.004, vm + 0.0015)


def text_board(mb, F, a0, a1, z0, z1, d, key, mat, aspect=4.0, atlas="band"):
    """Sign face: plain board in the sign's background colour over [a0, a1], the text cell centred on it at its own
    aspect (no stretched characters)."""
    r = SIGNS[atlas][key]
    frect(mb, F, a0, a1, z0, z1, d, mat, rect_uv(bg_uv(r)))
    h = z1 - z0
    w = min(a1 - a0, aspect * h)
    ac = (a0 + a1) / 2
    frect(mb, F, ac - w / 2, ac + w / 2, z0, z1, d + 0.004, mat, rect_uv(r))


def text_board_n(mb, center, n, W, h, key, mat, aspect=4.0):
    r = SIGNS["band"][key]
    sign_quad(mb, center, n, W, h, mat, bg_uv(r))
    w = min(W, aspect * h)
    sign_quad(mb, add(center, mul(n, 0.004)), n, w, h, mat, r)


# =============================================================================================== global stats
STATS = {"windows": 0, "lit": 0, "lit_evening_only": 0, "lit_night": 0, "amado_closed": 0}


def glass_for(rng, small=False, office=False):
    STATS["windows"] += 1
    r = rng.random()
    if r < 0.15:              # lit evening and night
        STATS["lit"] += 1
        return ("IW_Window_LitCool" if office else "IW_Window_LitWarm"), quv(3 if small else rng.randrange(3))
    if r < 0.29:              # lit in the evening only (night: dark glass via <name>_Night)
        STATS["lit_evening_only"] += 1
        return ("IW_Window_LitCoolEve" if office else "IW_Window_LitWarmEve"), quv(3 if small else rng.randrange(3))
    if r < 0.35:              # lit at night only
        STATS["lit_night"] += 1
        return "IW_Window_LitNight", quv(3 if small else rng.randrange(3))
    return "IW_Window_Dark", quv(3 if small else rng.randrange(3))


# =============================================================================================== facade elements
def window(mb, F, a, z, w, h, rng, small=False, office=False, amado=None, grille=False, frame="IW_Bldg_AluFrame",
           cheap=False, glass=None, closed_p=0.3):
    """Aluminium sash window proud of the wall (frame 5 cm), glass recessed in the frame, optional amado box/grille."""
    fw, fo = 0.05, 0.05
    a0, a1, z0, z1 = a - w / 2 - fw, a + w / 2 + fw, z - fw, z + h + fw
    ia0, ia1, iz0, iz1 = a - w / 2, a + w / 2, z, z + h
    if glass is None:
        g, q = glass_for(rng, small, office)
        if amado and g == "IW_Window_Dark" and rng.random() < closed_p:
            g, q = amado, (0, 0, 1, 1); STATS["amado_closed"] += 1
    else:
        g, q = glass
    if cheap:
        frect(mb, F, a0, a1, z0, iz0, 0.02, frame); frect(mb, F, a0, a1, iz1, z1, 0.02, frame)
        frect(mb, F, a0, ia0, iz0, iz1, 0.02, frame); frect(mb, F, ia1, a1, iz0, iz1, 0.02, frame)
        frect(mb, F, ia0, ia1, iz0, iz1, 0.012, g, rect_uv(q))
    else:
        frect(mb, F, a0, a1, z0, iz0, fo, frame); frect(mb, F, a0, a1, iz1, z1, fo, frame)
        frect(mb, F, a0, ia0, iz0, iz1, fo, frame); frect(mb, F, ia1, a1, iz0, iz1, fo, frame)
        # outer sides
        mb.poly_n([F.P(a0, z1, 0), F.P(a1, z1, 0), F.P(a1, z1, fo), F.P(a0, z1, fo)], Z, frame)
        mb.poly_n([F.P(a0, z0, 0), F.P(a1, z0, 0), F.P(a1, z0, fo), F.P(a0, z0, fo)], (0, 0, -1), frame)
        mb.poly_n([F.P(a0, z0, 0), F.P(a0, z1, 0), F.P(a0, z1, fo), F.P(a0, z0, fo)], mul(F.r, -1), frame)
        mb.poly_n([F.P(a1, z0, 0), F.P(a1, z1, 0), F.P(a1, z1, fo), F.P(a1, z0, fo)], F.r, frame)
        # reveals
        gd = 0.012
        mb.poly_n([F.P(ia0, iz1, gd), F.P(ia1, iz1, gd), F.P(ia1, iz1, fo), F.P(ia0, iz1, fo)], (0, 0, -1), frame)
        mb.poly_n([F.P(ia0, iz0, gd), F.P(ia1, iz0, gd), F.P(ia1, iz0, fo), F.P(ia0, iz0, fo)], Z, frame)
        mb.poly_n([F.P(ia0, iz0, gd), F.P(ia0, iz1, gd), F.P(ia0, iz1, fo), F.P(ia0, iz0, fo)], F.r, frame)
        mb.poly_n([F.P(ia1, iz0, gd), F.P(ia1, iz1, gd), F.P(ia1, iz1, fo), F.P(ia1, iz0, fo)], mul(F.r, -1), frame)
        frect(mb, F, ia0, ia1, iz0, iz1, gd, g, rect_uv(q))
    if amado:
        boxmat = "IW_Bldg_SteelBrown" if amado == "IW_Bldg_AmadoBrown" else "IW_Bldg_SteelGrey"
        side = 0.12 if rng.random() < 0.5 else -0.12
        fbox(mb, F, a0 - 0.05 + (w * 0.5 if side > 0 else 0) * 0, a1 + 0.05, z1, z1 + 0.2, 0, 0.18, boxmat)
    if grille:
        frect(mb, F, a0, a1, z0, z1, 0.10, "IW_Bldg_Grille", [(0, 0), (1, 0), (1, 1), (0, 1)])
    return g


def door(mb, F, a, w, h, k, z=0.0, canopy=True, steps=0.0, frame="IW_Bldg_AluFrame"):
    frect(mb, F, a - w / 2 - 0.06, a + w / 2 + 0.06, z + h, z + h + 0.06, 0.04, frame)
    frect(mb, F, a - w / 2 - 0.06, a - w / 2, z, z + h, 0.04, frame)
    frect(mb, F, a + w / 2, a + w / 2 + 0.06, z, z + h, 0.04, frame)
    frect(mb, F, a - w / 2, a + w / 2, z, z + h, 0.02, "IW_Bldg_Door", rect_uv(quv(k)))
    if canopy:
        fbox(mb, F, a - w / 2 - 0.35, a + w / 2 + 0.35, z + h + 0.18, z + h + 0.28, 0, 0.75, "IW_Bldg_SteelGrey")
    if steps > 0.05:
        fbox(mb, F, a - w / 2 - 0.3, a + w / 2 + 0.3, 0, steps, 0, 0.9, "IW_Bldg_Concrete")


def shutter(mb, F, a0, a1, h):
    fbox(mb, F, a0 - 0.1, a1 + 0.1, h, h + 0.42, 0, 0.36, "IW_Bldg_SteelGrey")
    frect(mb, F, a0, a1, 0.0, h, 0.16, "IW_Bldg_Shutter", [(a0, 0), (a1, 0), (a1, h), (a0, h)])
    fbox(mb, F, a0 - 0.09, a0, 0, h, 0, 0.2, "IW_Bldg_SteelGrey", extra_skip=[Z, (0, 0, -1)])
    fbox(mb, F, a1, a1 + 0.09, 0, h, 0, 0.2, "IW_Bldg_SteelGrey", extra_skip=[Z, (0, 0, -1)])


def shopfront(mb, F, a0, a1, h, lit, rng, store=False, frame="IW_Bldg_AluFrame", door_at=None):
    n = max(1, int(math.ceil((a1 - a0) / 2.0)))
    pw = (a1 - a0) / n
    gm = "IW_Bldg_StoreGlass" if store else ("IW_Bldg_ShopGlassLit" if lit else "IW_Bldg_ShopGlass")
    for i in range(n):
        p0, p1 = a0 + i * pw, a0 + (i + 1) * pw
        if door_at is not None and i == door_at:
            frect(mb, F, p0 + 0.04, p1 - 0.04, 0.0, min(2.1, h - 0.3), 0.03, "IW_Bldg_Door", rect_uv(quv(2)))
            frect(mb, F, p0 + 0.04, p1 - 0.04, min(2.1, h - 0.3), h - 0.08, 0.03, gm,
                  rect_uv((0.05, 0.75, 0.45, 0.95)) if not store else None)
        else:
            uv = [(0, 0), (1, 0), (1, 1), (0, 1)] if store else rect_uv(quv(rng.randrange(4)))
            frect(mb, F, p0, p1, 0.25, h - 0.08, 0.03, gm, uv)
        fbox(mb, F, p0 - 0.04, p0 + 0.04, 0.0, h, 0, 0.09, frame)
    fbox(mb, F, a1 - 0.04, a1 + 0.04, 0.0, h, 0, 0.09, frame)
    fbox(mb, F, a0, a1, h - 0.08, h, 0, 0.09, frame)
    fbox(mb, F, a0, a1, 0.0, 0.25, 0, 0.06, "IW_Bldg_SteelDark" if not store else "IW_Bldg_AluFrame")


SIGNS = {}


def sign_band(mb, F, a0, a1, z0, z1, key, lit, d_out=0.16, d0=0.0):
    r = SIGNS["band"].get(key)
    if r is None:
        return
    fbox(mb, F, a0, a1, z0, z1, d0, d0 + d_out, "IW_Bldg_SteelGrey")
    text_board(mb, F, a0 + 0.03, a1 - 0.03, z0 + 0.03, z1 - 0.03, d0 + d_out + 0.005, key,
               "IW_Bldg_SignBandLit" if lit else "IW_Bldg_SignBand")


def sign_blade(mb, F, a, z0, z1, key, lit, out=0.95, t=0.22):
    r = SIGNS["vert"].get(key)
    if r is None:
        return
    fbox(mb, F, a - t / 2, a + t / 2, z0, z1, 0.12, 0.12 + out, "IW_Bldg_SteelGrey", skip_back=False)
    mat = "IW_Bldg_SignVertLit" if lit else "IW_Bldg_SignVert"
    zc = (z0 + z1) / 2
    for s in (-1, 1):
        c = F.P(a + s * (t / 2 + 0.004), zc, 0.12 + out / 2)
        sign_quad(mb, c, mul(F.r, s), out - 0.06, z1 - z0 - 0.06, mat, r)


def balcony(mb, F, a0, a1, zf, rng, depth=0.9, solid=False, wall_mat=None, laundry=True, ac=False):
    fbox(mb, F, a0, a1, zf - 0.16, zf, 0, depth, "IW_Bldg_Concrete")
    rh = 1.0
    if solid:
        fbox(mb, F, a0, a1, zf, zf + rh, depth - 0.12, depth, wall_mat, extra_skip=[(0, 0, -1)])
        for aa in (a0, a1 - 0.12):
            fbox(mb, F, aa, aa + 0.12, zf, zf + rh, 0, depth - 0.12, wall_mat, extra_skip=[(0, 0, -1)])
    else:
        L = a1 - a0
        frect(mb, F, a0, a1, zf, zf + rh - 0.05, depth, "IW_Bldg_Rail", [(0, 0), (L, 0), (L, 1), (0, 1)])
        for aa, nn in ((a0, mul(F.r, -1)), (a1, F.r)):
            pts = [F.P(aa, zf, 0.02), F.P(aa, zf, depth), F.P(aa, zf + rh - 0.05, depth), F.P(aa, zf + rh - 0.05, 0.02)]
            mb.poly_n(pts, nn, "IW_Bldg_Rail", [(0, 0), (depth, 0), (depth, 1), (0, 1)])
        fbox(mb, F, a0, a1, zf + rh - 0.05, zf + rh, depth - 0.05, depth + 0.02, "IW_Bldg_AluFrame")
    if laundry:
        zl = zf + 1.75
        fbox(mb, F, a0 + 0.25, a1 - 0.25, zl, zl + 0.035, depth * 0.55, depth * 0.55 + 0.035, "IW_Bldg_AluFrame",
             skip_back=False)
        for aa in (a0 + 0.3, a1 - 0.33):
            fbox(mb, F, aa, aa + 0.03, zl + 0.035, zl + 0.08, 0, depth * 0.6, "IW_Bldg_AluFrame")
    if ac:
        aa = a0 + 0.6 if rng.random() < 0.5 else a1 - 0.6
        acunit(mb, F, aa, zf + 0.02, d0=0.12)


def acunit(mb, F, a, z, d0=0.0, bracket=False):
    fbox(mb, F, a - 0.4, a + 0.4, z, z + 0.6, d0, d0 + 0.28, "IW_Bldg_ACBody")
    frect(mb, F, a - 0.39, a + 0.39, z + 0.01, z + 0.59, d0 + 0.285, "IW_Bldg_ACFront", [(0, 0), (1, 0), (1, 1), (0, 1)])
    if bracket:
        for aa in (a - 0.3, a + 0.27):
            fbox(mb, F, aa, aa + 0.03, z - 0.05, z, 0, d0 + 0.3, "IW_Bldg_SteelGrey")


def gas_meter(mb, F, a):
    fbox(mb, F, a - 0.16, a + 0.16, 1.2, 1.62, 0, 0.16, "IW_Bldg_SteelGrey")
    fbox(mb, F, a - 0.02, a + 0.02, 0.0, 1.2, 0.05, 0.09, "IW_Bldg_SteelDark", extra_skip=[Z, (0, 0, -1)])


def rainpipe(mb, F, a, ztop):
    fbox(mb, F, a - 0.04, a + 0.04, 0.0, ztop, 0.03, 0.11, "IW_Bldg_PipeGrey", extra_skip=[(0, 0, -1)])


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


# =============================================================================================== roofs
def extrude_down(mb, top, t, mat, basis, keep_edge):
    """Slab from a top polygon (CCW from above), thickness t straight down; side faces only where keep_edge(i)."""
    bot = [(p[0], p[1], p[2] - t) for p in top]
    mb.poly(top, mat, basis=basis)
    mb.poly(bot[::-1], mat)
    for i in range(len(top)):
        if not keep_edge(i):
            continue
        a, b = top[i], top[(i + 1) % len(top)]
        mb.poly([bot[i], bot[(i + 1) % len(top)], b, a], mat)


def slope_basis(pts):
    e = norm(sub(pts[1], pts[0]))
    n = newell(pts)
    return (e, norm(cross(n, e)))


def roof_pitched(mb, W, D, z_eave, z_ridge, kind, mat, wall_mat, overhang=0.6, verge=0.35, t=0.14, caps=False,
                 gutter=True, cap_mat=None):
    """Hip or gable roof over the box [-W/2, W/2] x [-D/2, D/2]; ridge along the longer side.
    Built in a frame with the long axis = X, rotated by 90 deg when D > W."""
    swap = D > W
    Lx, Ly = (D / 2, W / 2) if swap else (W / 2, D / 2)

    def R(p):
        return (-p[1], p[0], p[2]) if swap else p

    o = overhang
    s = (z_ridge - z_eave) / Ly
    ze = z_eave - s * o
    zr = z_ridge
    out = MB()
    if kind == "gable":
        R0, R1 = (-Lx - verge, 0, zr), (Lx + verge, 0, zr)
        front = [(-Lx - verge, -Ly - o, ze), (Lx + verge, -Ly - o, ze), R1, R0]
        back = [(Lx + verge, Ly + o, ze), (-Lx - verge, Ly + o, ze), R0, R1]
        for poly in (front, back):
            pr = [R(p) for p in poly]
            extrude_down(out, pr, t, mat, slope_basis(pr), lambda i: i != 2)
        for sx in (-1, 1):
            tri = [(sx * Lx, -Ly * sx, z_eave), (sx * Lx, Ly * sx, z_eave), (sx * Lx, 0, zr - 0.02)]
            out.poly([R(p) for p in tri], wall_mat)
    else:
        rl = max(0.0, Lx - Ly)
        R0, R1 = (-rl, 0, zr), (rl, 0, zr)
        x0, x1, y0, y1 = -Lx - o, Lx + o, -Ly - o, Ly + o
        polys = [[(x0, y0, ze), (x1, y0, ze), R1, R0], [(x1, y1, ze), (x0, y1, ze), R0, R1],
                 [(x1, y0, ze), (x1, y1, ze), R1], [(x0, y1, ze), (x0, y0, ze), R0]]
        for poly in polys:
            if len(poly) == 4 and rl < 1e-3:
                poly = poly[:3]
            pr = [R(p) for p in poly]
            extrude_down(out, pr, t, mat, slope_basis(pr), lambda i: i == 0)
    if caps:
        cm = cap_mat or mat
        if kind == "gable":
            a, b = (-Lx - verge, 0, zr), (Lx + verge, 0, zr)
        else:
            a, b = (-max(0.0, Lx - Ly), 0, zr), (max(0.0, Lx - Ly), 0, zr)
        if b[0] - a[0] > 0.05:
            obox(out, R((a[0], -0.15, zr - 0.08)), R((b[0] - a[0], 0, 0)), R((0, 0.30, 0)), (0, 0, 0.26), cm)
        for ex in (a, b):  # onigawara ends
            obox(out, R((ex[0] - 0.12, -0.2, zr - 0.05)), R((0.24, 0, 0)), R((0, 0.4, 0)), (0, 0, 0.42), cm)
        if kind != "gable":
            rl = max(0.0, Lx - Ly)
            for (cx, cy), rx in (((x0, y0), -rl), ((x1, y0), rl), ((x1, y1), rl), ((x0, y1), -rl)):
                pipe4(out, R((cx, cy, ze + 0.05)), R((rx, 0, zr + 0.05)), 0.24, cm)
    if gutter:
        for sy in (-1, 1):
            yy = sy * (Ly + o)
            p0 = R((-Lx - (verge if kind == "gable" else o), yy, ze - 0.1))
            p1 = R((Lx + (verge if kind == "gable" else o), yy, ze - 0.1))
            pipe4(out, p0, p1, 0.12, "IW_Bldg_PipeGrey")
    mb.append(out)
    return ze


def roof_flat(mb, pts, z_top, parapet, coping="IW_Bldg_SteelGrey", inset=0.15):
    """Flat roof with parapet over a convex footprint polygon pts (CCW, 2D)."""
    inner = offset_convex(pts, inset)
    zr = z_top - parapet
    mb.poly([(p[0], p[1], zr) for p in inner], "IW_Roof_Flat")
    n = len(pts)
    for i in range(n):
        a, b = inner[i], inner[(i + 1) % n]
        A, B = pts[i], pts[(i + 1) % n]
        # inner parapet face (normal inward)
        mb.poly([(b[0], b[1], zr), (a[0], a[1], zr), (a[0], a[1], z_top), (b[0], b[1], z_top)], "IW_Bldg_Concrete")
        mb.poly([(A[0], A[1], z_top), (B[0], B[1], z_top), (b[0], b[1], z_top), (a[0], a[1], z_top)], coping)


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


def walls(mb, pts, z0, z1, mat):
    n = len(pts)
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        mb.poly([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], mat)


def rect(W, D, x0=None, y0=None):
    x0 = -W / 2 if x0 is None else x0
    y0 = -D / 2 if y0 is None else y0
    return [(x0, y0), (x0 + W, y0), (x0 + W, y0 + D), (x0, y0 + D)]


# =============================================================================================== front yard (W§4 A)
LAYOUT_WALLS = []


def front_yard(mb, b, rng, W, D, a_door):
    fr = b.get("front") or {}
    yd = float(b.get("yard_depth", 0.0) or 0.0)
    if yd < 1.0 or b.get("_skip_front"):
        return
    yw = -D / 2 - yd + 0.25
    park = bool(fr.get("parking_pad")) and yd >= 2.0
    ps = 1 if rng.random() < 0.5 else -1
    openings = []
    if park:
        c = ps * (W / 2 - 1.55)
        openings.append((c - 1.4, c + 1.4))
        box(mb, c - 1.4, c + 1.4, yw, -D / 2, 0.0, 0.03, "IW_Bldg_ConcretePad", skip=((0, 0, -1),))
    xd = a_door - W / 2
    if not any(o0 - 0.5 <= xd <= o1 + 0.5 for o0, o1 in openings):
        openings.append((xd - 0.55, xd + 0.55))
    wk = fr.get("wall", "none")
    if wk in ("block", "block_fence"):
        hb = 1.25 if wk == "block" else 1.0
        segs = [(-W / 2, W / 2)]
        for o0, o1 in sorted(openings):
            ns = []
            for s0, s1 in segs:
                if o1 <= s0 or o0 >= s1:
                    ns.append((s0, s1))
                else:
                    if o0 > s0:
                        ns.append((s0, o0))
                    if o1 < s1:
                        ns.append((o1, s1))
            segs = ns
        Ff = Fa((-W / 2, yw - 0.06, 0), (1, 0, 0), (0, -1, 0), W)
        Fb = Fa((W / 2, yw + 0.06, 0), (-1, 0, 0), (0, 1, 0), W)
        for s0, s1 in segs:
            if s1 - s0 < 0.2:
                continue
            box(mb, s0, s1, yw - 0.06, yw + 0.06, 0, hb, "IW_Bldg_BlockWall")
            if wk == "block_fence":
                L = s1 - s0
                frect(mb, Ff, s0 + W / 2, s1 + W / 2, hb, hb + 0.6, 0, "IW_Bldg_Fence", [(0, 0), (L, 0), (L, 1), (0, 1)])
                frect(mb, Fb, W / 2 - s1, W / 2 - s0, hb, hb + 0.6, 0, "IW_Bldg_Fence", [(0, 0), (L, 0), (L, 1), (0, 1)])
        for o0, o1 in openings:  # gate posts
            for xx in (o0, o1):
                if -W / 2 < xx < W / 2:
                    box(mb, xx - 0.13, xx + 0.13, yw - 0.13, yw + 0.13, 0, hb + 0.2, "IW_Bldg_Concrete")
        # side returns (yard sides), block only
        for sx in (-1, 1):
            if park and sx == ps:
                continue
            x = sx * (W / 2 - 0.06)
            box(mb, x - 0.06, x + 0.06, yw + 0.06, -D / 2, 0, min(hb, 1.0), "IW_Bldg_BlockWall")
        if fr.get("gate") == "slide":
            o0, o1 = openings[0]
            L = (o1 - o0) * 0.65
            g0 = o0 + 0.1
            for F_, aa in ((Ff, g0 + W / 2), (Fb, W / 2 - g0 - L)):
                frect(mb, F_, aa, aa + L, 0.05, 1.25, -0.08, "IW_Bldg_Fence", [(0, 0), (L, 0), (L, 1), (0, 1)])
            box(mb, g0, g0 + L, yw - 0.16, yw - 0.12, 1.2, 1.26, "IW_Bldg_SteelDark")


# =============================================================================================== catalogue builders
def wall_mat_of(b):
    return WALL_MAT.get(b.get("wall", "mortar_grey"), "IW_Bldg_MortarGrey")


def roof_mat_of(b):
    return ROOF_MAT.get(b.get("roof_color", "grey"), "IW_Roof_TileGrey")


def storey_plan(b, base, ground_h=None, parapet=0.5):
    """Returns (floor z list, storey height, z_eave or wall top, ridge or None)."""
    H = float(b["height"]); st = int(b["storeys"])
    roof = b["roof"]
    if roof in ("hip", "hip_tile", "gable"):
        span = min(b["size"]) / 2
        rise = max(1.1, min(3.0, H - (base + st * 2.75)))
        rise = min(rise, span * 0.6)
        z_eave = H - rise
        top = z_eave
    elif roof == "shed":
        top = H - 0.9
        z_eave = top
    else:
        top = H - parapet
        z_eave = H
    if ground_h is not None and st > 1:
        sh = (top - base - ground_h) / (st - 1)
        fl = [base] + [base + ground_h + i * sh for i in range(st - 1)]
    else:
        sh = (top - base) / st
        fl = [base + i * sh for i in range(st)]
    return fl, sh, z_eave


def add_roof(mb, b, W, D, z_eave, wall_mat, rng, overhang=0.6, caps=None, t=0.14, gutter=True, shed_mat=None):
    H = float(b["height"]); roof = b["roof"]
    rm = roof_mat_of(b)
    if roof in ("hip", "hip_tile", "gable"):
        kind = "gable" if roof == "gable" else "hip"
        roof_pitched(mb, W, D, z_eave, H, kind, rm, wall_mat, overhang=overhang, caps=(roof == "hip_tile") if caps is None else caps,
                     t=t, gutter=gutter)
    elif roof == "shed":
        lo, hi = H - 0.9, H
        sm = shed_mat or ("IW_Roof_Galvalume" if b["type"] == "B" else rm)
        # sloped wall tops: front low, back high
        for sx in (-1, 1):
            x = sx * W / 2
            pts = [(x, -D / 2, lo), (x, D / 2, hi), (x, D / 2, lo)]
            mb.poly_n(pts, (sx, 0, 0), wall_mat)
        box(mb, -W / 2, W / 2, D / 2 - 0.001, D / 2, lo, hi, wall_mat, skip=((0, 0, -1), (0, -1, 0), (1, 0, 0), (-1, 0, 0), Z))
        o = 0.35
        s = (hi - lo) / D
        top = [(-W / 2 - 0.2, -D / 2 - o, lo - s * o), (W / 2 + 0.2, -D / 2 - o, lo - s * o),
               (W / 2 + 0.2, D / 2 + 0.2, hi + s * 0.2), (-W / 2 - 0.2, D / 2 + 0.2, hi + s * 0.2)]
        top = [(p[0], p[1], p[2] + 0.12) for p in top]
        extrude_down(mb, top, 0.12, sm, slope_basis(top), lambda i: True)
    else:
        roof_flat(mb, rect(W, D), H, H - z_eave if z_eave < H else 0.5)


def side_windows(mb, F, fl, sh, rng, density=0.6, amado=None, office=False, z_limit=None, cheap=True, small_p=0.4):
    for k, zf in enumerate(fl):
        for a in slots(F.L, 1.2, 2.6):
            if rng.random() > density:
                continue
            small = rng.random() < small_p
            if small:
                window(mb, F, a, zf + 1.2, 0.6, 0.75, rng, small=True, grille=(k == 0 and rng.random() < 0.6), cheap=cheap)
            else:
                w = 1.65 if not office else 1.8
                window(mb, F, a, zf + 0.9, w, 1.1 if not office else 1.35, rng, office=office, amado=amado, cheap=cheap)


def tv_antenna(mb, x, y, z0, rng):
    """Old-style rooftop UHF (Yagi) antenna on a mast: a typical skyline detail of 1970s-90s houses."""
    h = 2.2 + rng.random() * 1.0
    pipe4(mb, (x, y, z0), (x, y, z0 + h), 0.04, "IW_Bldg_AluFrame")
    ang = rng.random() * math.pi
    dx, dy = math.cos(ang), math.sin(ang)
    for k, zz in enumerate((h - 0.1, h - 0.55)):
        L = 1.6 - 0.3 * k
        pipe4(mb, (x - dx * L / 2, y - dy * L / 2, z0 + zz), (x + dx * L / 2, y + dy * L / 2, z0 + zz), 0.025, "IW_Bldg_AluFrame")
        for t in range(5):
            u = -L / 2 + L * t / 4
            px, py = x + dx * u, y + dy * u
            pipe4(mb, (px + dy * 0.22, py - dx * 0.22, z0 + zz), (px - dy * 0.22, py + dx * 0.22, z0 + zz), 0.015, "IW_Bldg_AluFrame")
    for sx in (-1, 1):   # guy wires as thin struts
        pipe4(mb, (x, y, z0 + h * 0.7), (x + sx * 0.9, y + 0.5, z0 - 0.3), 0.012, "IW_Bldg_SteelDark")


def build_house(mb, b, rng):
    """W§4 A: two-storey detached house (also the fallback for 1-storey and odd types)."""
    W, D = b["size"]; wm = wall_mat_of(b)
    base = 0.45
    fl, sh, z_eave = storey_plan(b, base)
    top = z_eave if b["roof"] not in ("flat", "shed") else (float(b["height"]) if b["roof"] == "flat" else float(b["height"]) - 0.9)
    box(mb, -W / 2, W / 2, -D / 2, D / 2, 0, base, "IW_Bldg_Base")
    walls(mb, rect(W, D), base, top, wm)
    add_roof(mb, b, W, D, z_eave, wm, rng)
    amado = "IW_Bldg_AmadoBrown" if rng.random() < 0.35 else "IW_Bldg_Amado"
    Fs = rect_facades(-W / 2, W / 2, -D / 2, D / 2)
    F = Fs[0]
    dl = rng.random() < 0.5
    a_door = 1.1 if dl else W - 1.1
    door(mb, F, a_door, 0.9, 2.05, 0, z=base, steps=base)
    # ground floor front windows
    for a in slots(W, 1.3, 2.6):
        if abs(a - a_door) < 1.5:
            continue
        window(mb, F, a, fl[0] + 0.9, 1.65, 1.1, rng, amado=amado, grille=rng.random() < 0.3)
    # upper floors front: balcony + tall sash, other windows
    for k in range(1, len(fl)):
        zf = fl[k]
        bd = min(0.9, float(b.get("yard_depth", 1.0) or 0.0) + 0.3)   # keep balconies off the pavement
        has_bal = k == len(fl) - 1 and rng.random() < 0.8 and W > 6 and bd >= 0.55
        used = []
        if has_bal:
            bw = min(W - 1.2, 3.6 + rng.random() * 1.2)
            b0 = (W - bw) / 2 + (rng.random() - 0.5) * (W - bw - 0.6)
            b0 = max(0.4, min(W - bw - 0.4, b0))
            window(mb, F, b0 + bw / 2, zf + 0.05, 1.7, 1.9, rng, amado=amado)
            balcony(mb, F, b0, b0 + bw, zf, rng, depth=bd, laundry=True, ac=rng.random() < 0.5)
            used.append((b0 - 0.6, b0 + bw + 0.6))
        for a in slots(W, 1.3, 2.6):
            if any(u0 <= a <= u1 for u0, u1 in used):
                continue
            if rng.random() < 0.75:
                window(mb, F, a, zf + 0.9, 1.65 if rng.random() < 0.7 else 0.9, 1.1, rng, amado=amado)
    for F2 in Fs[1:]:
        side_windows(mb, F2, fl, sh, rng, density=0.55, amado=amado)
    # services: AC unit and gas meter on a side, rain pipes on the front corners
    Fside = Fs[1] if rng.random() < 0.5 else Fs[3]
    acunit(mb, Fside, Fside.L * 0.35, 0.1)
    gas_meter(mb, Fside, 1.0)
    if b["roof"] in ("hip", "hip_tile", "gable"):
        rainpipe(mb, F, 0.12, z_eave); rainpipe(mb, F, W - 0.12, z_eave)
        if rng.random() < 0.45:
            tv_antenna(mb, (rng.random() - 0.5) * W * 0.4, D * 0.12, float(b["height"]) - 0.25, rng)
    # electricity meter beside the gas meter
    fbox(mb, Fside, 1.45, 1.7, 1.5, 1.85, 0, 0.13, "IW_Bldg_SteelGrey")
    front_yard(mb, b, rng, W, D, a_door)


def build_box_house(mb, b, rng):
    """W§4 B: 2010s box house, dark galvalume mixed with white panels, small high windows, car park in front."""
    W, D = b["size"]; wm = wall_mat_of(b)
    other = "IW_Bldg_WhitePanel" if wm != "IW_Bldg_WhitePanel" else "IW_Bldg_Galvalume"
    base = 0.15
    H = float(b["height"])
    fl, sh, z_eave = storey_plan(b, base, parapet=0.25)
    top = H if b["roof"] == "flat" else (H - 0.9 if b["roof"] == "shed" else z_eave)
    box(mb, -W / 2, W / 2, -D / 2, D / 2, 0, base, "IW_Bldg_Base")
    split = W * (0.35 + 0.25 * rng.random())
    pts = rect(W, D)
    # front split in two materials, other walls in the main one
    mb.poly([(-W / 2, -D / 2, base), (-W / 2 + split, -D / 2, base), (-W / 2 + split, -D / 2, top), (-W / 2, -D / 2, top)], other)
    mb.poly([(-W / 2 + split, -D / 2, base), (W / 2, -D / 2, base), (W / 2, -D / 2, top), (-W / 2 + split, -D / 2, top)], wm)
    for i in range(1, 4):
        a, c = pts[i], pts[(i + 1) % 4]
        mb.poly([(a[0], a[1], base), (c[0], c[1], base), (c[0], c[1], top), (a[0], a[1], top)], wm if i != 3 else other)
    if b["roof"] == "flat":
        roof_flat(mb, pts, H, 0.25, coping="IW_Bldg_SteelDark", inset=0.08)
    else:
        add_roof(mb, b, W, D, z_eave, wm, rng, overhang=0.25, gutter=False)
    Fs = rect_facades(-W / 2, W / 2, -D / 2, D / 2)
    F = Fs[0]
    a_door = split * 0.5
    door(mb, F, a_door, 0.9, 2.1, 0, z=base, canopy=False, frame="IW_Bldg_SteelDark")
    fbox(mb, F, a_door - 0.9, a_door + 0.9, base + 2.3, base + 2.42, 0, 1.0, "IW_Bldg_SteelDark")
    for k, zf in enumerate(fl):
        n = 1 + (rng.random() < 0.6)
        for i in range(n):
            a = split + (W - split) * (i + 1) / (n + 1)
            if rng.random() < 0.5:
                window(mb, F, a, zf + 1.65, 1.2, 0.45, rng, frame="IW_Bldg_SteelDark")
            else:
                window(mb, F, a, zf + 0.35, 0.4, 1.8, rng, frame="IW_Bldg_SteelDark")
    for F2 in Fs[1:]:
        for k, zf in enumerate(fl):
            for a in slots(F2.L, 1.0, 3.0):
                if rng.random() < 0.45:
                    window(mb, F2, a, zf + 1.5, 1.2 if rng.random() < 0.6 else 0.6, 0.6, rng, frame="IW_Bldg_SteelDark", cheap=True)
    Fside = Fs[1] if rng.random() < 0.5 else Fs[3]
    acunit(mb, Fside, 1.2, 0.1); gas_meter(mb, Fside, 2.2)
    front_yard(mb, b, rng, W, D, a_door)


def build_shop_house(mb, b, rng):
    """W§4 C: shop or garage on the ground floor behind grey roll-up shutters, sign band, living space above."""
    W, D = b["size"]; wm = wall_mat_of(b)
    H = float(b["height"]); st = int(b["storeys"])
    base = 0.1
    gh = 3.2
    fl, sh, z_eave = storey_plan(b, base, ground_h=gh)
    top = z_eave if b["roof"] not in ("flat", "shed") else (H if b["roof"] == "flat" else H - 0.9)
    box(mb, -W / 2, W / 2, -D / 2, D / 2, 0, base, "IW_Bldg_Base")
    walls(mb, rect(W, D), base, top, wm)
    add_roof(mb, b, W, D, z_eave, wm, rng)
    Fs = rect_facades(-W / 2, W / 2, -D / 2, D / 2)
    F = Fs[0]
    shop = b.get("shop") or {}
    sb = SIGNS["by_building"].get(b["id"], {})
    ground = b.get("ground", "shop_shutter")
    lit_sign = rng.random() < 0.55 or bool(shop.get("lit"))
    store = b["id"] == "b_p3_store"
    zt = base + gh - 0.05 if st > 1 else (3.0 if store else top - 0.9)
    if ground == "garage_shutter":
        sw = float(b.get("shutter_width") or min(3.5, W - 2.0))
        left = rng.random() < 0.5 if b["id"] != "b_origin_garage" else False   # W§3.1: shutter towards the origin view
        s0 = 0.4 if left else W - 0.4 - sw
        shutter(mb, F, s0, s0 + sw, 2.5)
        ad = s0 + sw + 0.9 if left else s0 - 0.9
        door(mb, F, ad, 0.85, 2.0, 0, z=base, canopy=True)
        if W - sw > 3.6:
            window(mb, F, (ad + (W - 0.3 if left else 0.3)) / 2, 1.0, 0.6, 0.75, rng, small=True, grille=True)
    elif ground == "shop_glass":
        door_i = int(rng.random() * max(1, int(math.ceil((W - 0.6) / 2.0))))
        shopfront(mb, F, 0.3, W - 0.3, zt - 0.1, lit=store or rng.random() < 0.55, rng=rng, store=store, door_at=None if store else door_i)
        if store:  # automatic door
            frect(mb, F, W / 2 - 1.0, W / 2 + 1.0, 0.0, 2.3, 0.05, "IW_Bldg_Door", rect_uv(quv(2)))
    else:  # shop_shutter
        shutter(mb, F, 0.35, W - 1.45, zt - 0.5)
        door(mb, F, W - 0.85, 0.8, 2.0, 3, z=base, canopy=False)
    if store:   # convenience store fascia, lit (W§3.3, W§8)
        fbox(mb, F, -0.2, W + 0.2, zt, top - 0.15, 0, 0.3, "IW_Bldg_WhitePanel", extra_skip=[(0, 0, -1)])
        r = SIGNS["band"]["store"]
        hh = (r[3] - r[1])
        z0f, z1f = zt + 0.12, top - 0.27
        frect(mb, F, -0.2, W + 0.2, z0f, z1f, 0.305, "IW_Bldg_SignBandLit", rect_uv(bg_uv(r)))
        # brand stripes (yellow over purple, review 2026-12-09) along the whole fascia, sampled from the stripe rows of the cell
        purple = (r[0] + 0.001, r[1] + hh * 0.03, r[0] + 0.003, r[1] + hh * 0.06)
        yellow = (r[0] + 0.001, r[1] + hh * 0.12, r[0] + 0.003, r[1] + hh * 0.15)
        frect(mb, F, -0.2, W + 0.2, z0f, z0f + 0.14, 0.309, "IW_Bldg_SignBandLit", rect_uv(purple))
        frect(mb, F, -0.2, W + 0.2, z0f + 0.14, z0f + 0.28, 0.309, "IW_Bldg_SignBandLit", rect_uv(yellow))
        th = z1f - z0f - 0.3
        frect(mb, F, W / 2 - 2 * th, W / 2 + 2 * th, z0f + 0.3, z1f, 0.311, "IW_Bldg_SignBandLit",
              rect_uv((r[0], r[1] + hh * 0.2, r[2], r[3])))
        fbox(mb, F, -0.2, W + 0.2, 2.6, 2.75, 0, 1.2, "IW_Bldg_WhitePanel")   # flat canopy over the glass front
    elif "band" in sb:
        sign_band(mb, F, 0.25, W - 0.25, zt + 0.05, zt + 0.75, sb["band"], lit_sign)
    if "vert" in sb:
        sign_blade(mb, F, W - 0.35, max(zt + 0.9, 3.4), min(top - 0.3, max(zt + 0.9, 3.4) + 3.2), sb["vert"], True)
    if "roof" in sb:  # roof-edge sign (pharmacy, W§3.2)
        sw = min(W * 0.8, 8.0)
        zr0 = top if b["roof"] == "flat" else z_eave
        fbox(mb, F, (W - sw) / 2, (W + sw) / 2, zr0, zr0 + 1.3, 0.1, 0.35, "IW_Bldg_SteelGrey", skip_back=False)
        text_board(mb, F, (W - sw) / 2 + 0.05, (W + sw) / 2 - 0.05, zr0 + 0.05, zr0 + 1.25, 0.355, sb["roof"],
                   "IW_Bldg_SignBandLit")
    amado = "IW_Bldg_Amado" if rng.random() < 0.6 else None
    for k in range(1, len(fl)):
        zf = fl[k]
        bd = min(0.9, float(b.get("yard_depth", 1.0) or 0.0) + 0.3)
        has_bal = k == len(fl) - 1 and rng.random() < 0.4 and W > 6 and bd >= 0.55
        used = []
        if has_bal:
            bw = min(W - 1.0, 3.6)
            b0 = (W - bw) / 2
            window(mb, F, W / 2, zf + 0.05, 1.7, 1.9, rng, amado=amado)
            balcony(mb, F, b0, b0 + bw, zf, rng, depth=bd)
            used.append((b0 - 0.6, b0 + bw + 0.6))
        for a in slots(W, 1.2, 2.5):
            if any(u0 <= a <= u1 for u0, u1 in used) or ("vert" in sb and a > W - 1.3):
                continue
            window(mb, F, a, zf + 0.9, 1.65, 1.1, rng, amado=amado)
    if store:
        return
    for F2 in Fs[1:]:
        side_windows(mb, F2, fl[1:], sh, rng, density=0.5, amado=amado)
    Fside = Fs[1] if rng.random() < 0.5 else Fs[3]
    if len(fl) > 1:
        acunit(mb, Fside, Fside.L * 0.5, fl[1] + 0.2, bracket=True)
    gas_meter(mb, Fside, 1.0)
    rainpipe(mb, F, 0.1, top)


def build_machiya(mb, b, rng):
    """W§4 D / W§3.6: traditional two-storey wooden shop house: heavy clay-tile roof, deep ground-floor eave,
    dark timber, wide glass shop windows, wooden roof signboard (kanban)."""
    W, D = b["size"]
    H = float(b["height"])
    base = 0.15; gh = 3.3
    fl, sh, z_eave = storey_plan(b, base, ground_h=gh)
    box(mb, -W / 2, W / 2, -D / 2, D / 2, 0, base, "IW_Bldg_Stone")
    walls(mb, rect(W, D), base, gh + base, "IW_Bldg_TimberDark")
    walls(mb, rect(W, D), gh + base, z_eave, "IW_Bldg_PlasterWhite" if rng.random() < 0.4 else "IW_Bldg_TimberDark")
    roof_pitched(mb, W, D, z_eave, H, "hip", "IW_Roof_TileDark", "IW_Bldg_TimberDark", overhang=0.95, t=0.24, caps=True,
                 gutter=False)
    Fs = rect_facades(-W / 2, W / 2, -D / 2, D / 2)
    F = Fs[0]
    shopfront(mb, F, 0.25, W - 0.25, gh - 0.15, lit=rng.random() < 0.7, rng=rng, frame="IW_Bldg_TimberDark",
              door_at=int(rng.random() * 3))
    # deep ground-floor eave (hisashi), tiled lean-to
    zh = gh + base + 0.25
    dep = 1.35
    top = [(-W / 2 - 0.25, -D / 2 - dep, zh - 0.55), (W / 2 + 0.25, -D / 2 - dep, zh - 0.55),
           (W / 2 + 0.25, -D / 2, zh), (-W / 2 - 0.25, -D / 2, zh)]
    extrude_down(mb, top, 0.18, "IW_Roof_TileDark", slope_basis(top), lambda i: True)
    for a in (0.2, W - 0.2):  # timber posts / brackets
        fbox(mb, F, a - 0.09, a + 0.09, 0.0, gh, 0, 0.18, "IW_Bldg_TimberDark")
    sb = SIGNS["by_building"].get(b["id"], {})
    if "roof" in sb:   # kanban on the hisashi
        sw = min(W * 0.62, 6.0)
        fbox(mb, F, (W - sw) / 2, (W + sw) / 2, zh - 0.1, zh + 0.95, 0.35, 0.5, "IW_Bldg_TimberDark", skip_back=False)
        text_board(mb, F, (W - sw) / 2 + 0.06, (W + sw) / 2 - 0.06, zh - 0.04, zh + 0.89, 0.505, sb["roof"], "IW_Bldg_SignBand")
    # upper floor: lattice windows
    zf = fl[1] if len(fl) > 1 else gh + base
    for a in slots(W, 1.4, 2.6):
        g = window(mb, F, a, zf + 0.75, 1.8, 1.15, rng, frame="IW_Bldg_TimberDark")
        frect(mb, F, a - 0.95, a + 0.95, zf + 0.7, zf + 1.95, 0.08, "IW_Bldg_Lattice", [(0, 0), (1.9, 0), (1.9, 1), (0, 1)])
    for F2 in Fs[1:]:
        side_windows(mb, F2, fl[1:], sh, rng, density=0.4, cheap=True)
    gas_meter(mb, Fs[1], 1.2)


def build_apartment(mb, b, rng):
    """W§4 E: small apartment block: external corridor with rows of identical doors and meter cabinets, external
    steel stair, balconies on the other side. Built with the corridor at -y, turned 180 deg when the balconies face the
    street. b_mound_apartment80s: café on the ground floor, wrapped in scaffolding (W§3.5)."""
    W, D = b["size"]; wm = wall_mat_of(b)
    H = float(b["height"]); st = int(b["storeys"])
    corridor_front = b["id"] == "b_west_brown4" or (rng.random() < 0.35 and b["id"] not in ("b_mound_apartment80s", "b_pref2_brick4"))
    cafe = b.get("ground") == "shop_glass"
    base = 0.1
    par = 0.6
    sh = (H - par - base) / st
    fl = [base + i * sh for i in range(st)]
    body = MB()
    xs0, xs1 = -W / 2, -W / 2 + 2.6
    yc = -D / 2 + 1.3
    yb = D / 2 - 1.0
    core = rect(W / 2 - xs1, yb - yc, xs1, yc)
    walls(body, core, 0, H, wm)
    roof_flat(body, core, H, par)
    Fc = Fa((xs1, yc, 0), (1, 0, 0), (0, -1, 0), W / 2 - xs1)
    Fb = Fa((W / 2, yb, 0), (-1, 0, 0), (0, 1, 0), W / 2 - xs1)
    Fr = Fa((W / 2, yc, 0), (0, 1, 0), (1, 0, 0), yb - yc)
    nu = max(2, int(round((W - 2.6) / 4.3)))
    uw = (W - 2.6) / nu
    solid = rng.random() < 0.5
    for k, zf in enumerate(fl):
        for i in range(nu):
            a = uw * i
            door(body, Fc, a + uw * 0.28, 0.85, 2.0, 1, z=zf, canopy=False)
            fbox(body, Fc, a + uw * 0.28 + 0.6, a + uw * 0.28 + 1.1, zf + 0.9, zf + 1.75, 0, 0.24, "IW_Bldg_SteelGrey")
            window(body, Fc, a + uw * 0.72, zf + 1.1, 0.9, 0.85, rng, small=True, grille=True, cheap=True)
            # balcony side
            if not (k == 0 and cafe):
                window(body, Fb, a + uw * 0.38, zf + 0.05, 1.7, 1.95, rng, cheap=True)
                window(body, Fb, a + uw * 0.78, zf + 0.9, 0.9, 1.1, rng, cheap=True)
        if k >= 1 or not cafe:
            if k >= 1:
                balcony(body, Fb, 0.0, Fb.L, zf, rng, depth=1.0, solid=solid, wall_mat=wm, laundry=True, ac=False)
                for i in range(1, nu):   # partitions
                    fbox(body, Fb, uw * i - 0.03, uw * i + 0.03, zf, zf + sh - 0.2, 0, 0.95, "IW_Bldg_WhitePanel")
                for i in range(nu):
                    if rng.random() < 0.7:
                        acunit(body, Fb, uw * i + uw * 0.8, zf + 0.02, d0=0.3)
    # corridor slabs and parapets (floors 2..n), roof over the top corridor
    for k in range(1, st + 1):
        zf = base + k * sh
        box(body, xs0, W / 2, -D / 2, yc, zf - 0.22, zf, "IW_Bldg_Concrete", skip=())
        if k < st:
            box(body, xs1, W / 2, -D / 2, -D / 2 + 0.12, zf, zf + 1.1, wm, skip=((0, 0, -1),))
            box(body, W / 2 - 0.12, W / 2, -D / 2 + 0.12, yc, zf, zf + 1.1, wm, skip=((0, 0, -1),))
        else:
            box(body, xs0, W / 2, -D / 2, -D / 2 + 0.12, zf, zf + 0.5, wm, skip=((0, 0, -1),))
    # steel stair (W§4 E), two flights per storey with a landing
    sd = 4.4
    for k in range(st - 1):
        za = base + k * sh; zm = za + sh / 2; zb = za + sh
        ya, yl = -D / 2 + 1.3, -D / 2 + sd - 1.0
        obox(body, (xs0 + 0.1, ya, za - 0.15), (1.15, 0, 0), (0, yl - ya, zm - za), (0, 0, 0.15), "IW_Bldg_SteelDark")
        obox(body, (xs0 + 1.35, yl, zm - 0.15), (1.15, 0, 0), (0, ya - yl, zb - zm), (0, 0, 0.15), "IW_Bldg_SteelDark")
        box(body, xs0, xs1, yl, -D / 2 + sd, zm - 0.15, zm, "IW_Bldg_SteelDark", skip=())
        pts = [(xs0, ya, za), (xs0, yl, zm), (xs0, yl, zm + 1.0), (xs0, ya, za + 1.0)]
        L = yl - ya
        body.poly_n(pts, (-1, 0, 0), "IW_Bldg_Rail", [(0, 0), (L, 0), (L, 1), (0, 1)])
        box(body, xs0, xs1, -D / 2 + sd - 0.06, -D / 2 + sd, zm, zm + 1.0, "IW_Bldg_SteelDark", skip=((0, 0, -1),))
    for (px, py) in ((xs0, -D / 2), (xs0, -D / 2 + sd - 0.12), (xs1 - 0.12, -D / 2 + sd - 0.12)):
        box(body, px, px + 0.12, py, py + 0.12, 0, H - par + 0.3, "IW_Bldg_SteelDark")
    side_windows(body, Fr, fl, sh, rng, density=0.4, cheap=True)
    rot = 0.0 if corridor_front else math.pi
    mb.append(body, rot=rot)
    # street-side extras in the final frame
    Ffront = Fa((-W / 2, -D / 2 + (0 if corridor_front else 1.0), 0), (1, 0, 0), (0, -1, 0), W)
    sb = SIGNS["by_building"].get(b["id"], {})
    if cafe and not corridor_front:
        x0 = -W / 2 + 2.6 if corridor_front else -W / 2
        a0 = x0 + W / 2 + 0.2; a1 = a0 + (W - 2.6) - 0.4
        shopfront(mb, Ffront, a0, a1, fl[1] - 0.6 if st > 1 else 3.0, lit=True, rng=rng, door_at=1)
        if "band" in sb:
            sign_band(mb, Ffront, a0 + 0.5, a1 - 0.5, fl[1] - 0.72, fl[1] - 0.18, sb["band"], True, d_out=0.12, d0=0.9)
    if "apt" in sb:
        yd = float(b.get("yard_depth", 0) or 0)
        ax = -W / 2 + (1.3 if corridor_front else W - 1.3)
        if yd >= 0.6:
            box(mb, ax - 0.9, ax + 0.9, -D / 2 - 0.42, -D / 2 - 0.22, 0, 1.3, "IW_Bldg_Concrete")
            sign_quad(mb, (ax, -D / 2 - 0.425, 0.95), (0, -1, 0), 1.5, 0.37, "IW_Bldg_SignBand", SIGNS["band"][sb["apt"]])
        else:
            sign_quad(mb, (ax, -D / 2 - 0.02, 2.5), (0, -1, 0), 1.5, 0.37, "IW_Bldg_SignBand", SIGNS["band"][sb["apt"]])
    if b.get("scaffolding"):
        scaffolding(mb, W, D, H, rng)


def scaffolding(mb, W, D, H, rng):
    """Steel tube scaffolding around the front and both sides (W§3.5), plank decks per lift, mesh sheets on top lifts."""
    lift = 1.85
    nl = int(H // lift) + 1
    rows = (0.3, 1.0)
    runs = []   # (start xy, direction, length, outward normal)
    runs.append(((-W / 2 - 1.0, -D / 2), (1, 0), W + 2.0, (0, -1)))
    runs.append(((W / 2, -D / 2 + 1.0), (0, 1), D - 1.0, (1, 0)))
    runs.append(((-W / 2, D / 2), (0, -1), D - 1.0, (-1, 0)))
    for (sx, sy), (dx, dy), L, (nx, ny) in runs:
        npost = int(L // 1.8) + 1
        for ri, rd in enumerate(rows):
            ox, oy = sx + nx * rd, sy + ny * rd
            for i in range(npost + 1):
                t = min(L, i * 1.8)
                p = (ox + dx * t, oy + dy * t)
                pipe4(mb, (p[0], p[1], 0.0), (p[0], p[1], H + 1.2), 0.05, "IW_Bldg_SteelGrey")
            for j in range(1, nl + 1):
                z = j * lift
                pipe4(mb, (ox, oy, z), (ox + dx * L, oy + dy * L, z), 0.05, "IW_Bldg_SteelGrey")
                if ri == 1:
                    pipe4(mb, (ox, oy, z + 0.9), (ox + dx * L, oy + dy * L, z + 0.9), 0.04, "IW_Bldg_SteelGrey")
        # plank decks
        for j in range(1, nl + 1):
            z = j * lift
            o = (sx + nx * rows[0], sy + ny * rows[0], z)
            obox(mb, o, (dx * L, dy * L, 0), (nx * (rows[1] - rows[0]), ny * (rows[1] - rows[0]), 0), (0, 0, 0.05),
                 "IW_Bldg_SteelGrey")
        # mesh sheets on some bays of the outer face (upper lifts), both sides so they read from the street and the house
        ox, oy = sx + nx * (rows[1] + 0.06), sy + ny * (rows[1] + 0.06)
        nb = int(L // 1.8) + 1
        for j in range(2, nl):
            for i in range(nb):
                if rng.random() > 0.45:
                    continue
                t0, t1 = i * 1.8, min(L, (i + 1) * 1.8)
                z0, z1 = j * lift, min(H + 1.2, (j + 1) * lift)
                pts = [(ox + dx * t0, oy + dy * t0, z0), (ox + dx * t1, oy + dy * t1, z0), (ox + dx * t1, oy + dy * t1, z1),
                       (ox + dx * t0, oy + dy * t0, z1)]
                uv = [(t0, z0), (t1, z0), (t1, z1), (t0, z1)]
                mb.poly_n(pts, (nx, ny, 0), "IW_Bldg_ScaffoldNet", uv)
                mb.poly_n([(p[0] - nx * 0.01, p[1] - ny * 0.01, p[2]) for p in pts], (-nx, -ny, 0), "IW_Bldg_ScaffoldNet", uv)


def build_office(mb, b, rng):
    """W§4 F: small office / clinic / builder: mosaic or brick-tile cladding, ribbon windows, pilotis parking.
    b_p2_clinic (W§3.3): red-brick-tile ground floor, white curved upper floor, red medical sign with a white cross."""
    W, D = b["size"]; wm = wall_mat_of(b)
    H = float(b["height"]); st = int(b["storeys"])
    clinic = b["id"] == "b_p2_clinic"
    pil = b.get("ground") == "pilotis"
    gh = 3.0
    base = 0.1
    par = 0.6
    fl, sh, z_top = storey_plan(b, base, ground_h=gh, parapet=par)
    up_mat = "IW_Bldg_WhitePanel" if clinic else wm
    gmat = "IW_Bldg_BrickRed" if clinic else wm
    sb = SIGNS["by_building"].get(b["id"], {})
    # upper volume footprint (clinic: rounded front corner at +x, -y, toward the origin)
    if clinic:
        r = 3.2
        cx, cy = W / 2 - r, -D / 2 + r
        up = [(-W / 2, -D / 2), (cx, -D / 2)]
        for i in range(1, 8):
            ang = -math.pi / 2 + i * (math.pi / 2) / 8
            up.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
        up += [(W / 2, cy), (W / 2, D / 2), (-W / 2, D / 2)]
    else:
        up = rect(W, D)
    zg = base + gh
    if pil:
        walls(mb, up, zg, H, up_mat)
        mb.poly([(p[0], p[1], zg) for p in up][::-1], "IW_Bldg_Concrete")
        # enclosed ground part
        if clinic:
            encl = rect(W / 2 + 0.5, D, -W / 2, -D / 2)
            back = rect(W / 2 - 0.5, 4.0, 0.5, D / 2 - 4.0)
            for e in (encl, back):
                walls(mb, e, 0, zg, gmat)
            box(mb, 0.5, W / 2, -D / 2, D / 2 - 4.0, 0, 0.02, "IW_Bldg_PilotisFloor", skip=((0, 0, -1),))
            Fe = Fa((-W / 2, -D / 2, 0), (1, 0, 0), (0, -1, 0), W / 2 + 0.5)
            shopfront(mb, Fe, 1.0, W / 2 - 0.8, 2.6, lit=True, rng=rng, door_at=1)
            cols = [(W / 2 - 0.25, -D / 2 + 0.25), (W / 2 - 0.25, 0.0), (W / 2 - 0.25, D / 2 - 4.2), (0.75, -D / 2 + 0.25)]
        else:
            encl = rect(W, D / 2, -W / 2, 0.0)
            walls(mb, encl, 0, zg, gmat)
            box(mb, -W / 2, W / 2, -D / 2, 0.0, 0, 0.02, "IW_Bldg_ConcretePad", skip=((0, 0, -1),))
            Fe = Fa((-W / 2, 0.0, 0), (1, 0, 0), (0, -1, 0), W)
            shopfront(mb, Fe, W * 0.55, W - 0.6, 2.6, lit=rng.random() < 0.6, rng=rng, door_at=0)
            cols = [(-W / 2 + 0.25, -D / 2 + 0.25), (W / 2 - 0.25, -D / 2 + 0.25)]
            if W > 9:
                cols.append((0.0, -D / 2 + 0.25))
        for (px, py) in cols:
            box(mb, px - 0.25, px + 0.25, py - 0.25, py + 0.25, 0, zg, "IW_Bldg_Concrete" if not clinic else "IW_Bldg_BrickRed")
    else:
        walls(mb, up, 0, H, wm)
        box(mb, -W / 2, W / 2, -D / 2, D / 2, 0, base, "IW_Bldg_Base")
    if clinic:
        # floor plate UVs: map the PilotisFloor face to 5 m per texture
        for fi in range(len(mb.F) - 1, -1, -1):
            if mb.mats[mb.MI[fi]] == "IW_Bldg_PilotisFloor":
                mb.UV[fi] = [((mb.V[v][0] - 0.5) / (W / 2 - 0.5), (mb.V[v][1] + D / 2) / 5.0) for v in mb.F[fi]]
    roof_flat(mb, up, H, par)
    if rng.random() < 0.6:  # rooftop water tank / plant box
        box(mb, -W / 4, -W / 4 + 1.6, D / 4, D / 4 + 1.2, H - par, H + 0.8, "IW_Bldg_SteelGrey")
    Fs = rect_facades(-W / 2, W / 2, -D / 2, D / 2)
    F = Fs[0]
    # ribbon windows on upper floors
    r_end = W - (3.4 if clinic else 0.0)
    for k in range(1, len(fl)):
        zf = fl[k]
        for a in slots(r_end, 0.9, 2.2):
            window(mb, F, a, zf + 0.85, 1.8, 1.35, rng, office=True)
    if clinic:
        Fr = Fa((W / 2, -D / 2 + 3.2, 0), (0, 1, 0), (1, 0, 0), D - 3.2)
        for k in range(1, len(fl)):
            for a in slots(Fr.L, 0.9, 2.2):
                window(mb, Fr, a, fl[k] + 0.85, 1.8, 1.35, rng, office=True)
        sign_band(mb, F, 0.8, 7.8, H - 1.45, H - 0.3, "clinic", True)
        # red cross box on the rounded corner roof edge
        fbox(mb, Fs[3], 0.6, 2.4, H - 0.2, H + 1.6, 0.0, 0.3, "IW_Bldg_SteelGrey", skip_back=False)
        sign_blade(mb, F, 0.15, zg + 0.2, zg + 3.0, "clinic_v", True)
        Fl = Fs[3]
        for k in range(1, len(fl)):
            for a in slots(Fl.L, 1.5, 3.0):
                window(mb, Fl, a, fl[k] + 0.85, 1.6, 1.3, rng, office=True, cheap=True)
    else:
        if not pil:
            Fg = F
            ad = W * 0.25
            shopfront(mb, Fg, 0.4, W * 0.5, 2.7, lit=rng.random() < 0.5, rng=rng, door_at=0)
            for a in slots(W, W * 0.5 + 0.8, 2.2):
                if a > W * 0.55:
                    window(mb, Fg, a, 0.95, 1.6, 1.2, rng, office=True)
        if "band" in sb:
            sign_band(mb, F, 0.3, W - 0.3, zg + 0.05, zg + 0.7, sb["band"], rng.random() < 0.6)
        if "raised" in sb:   # builder's old raised characters on the mosaic facade (W§3.4)
            text_board(mb, F, W * 0.15, W * 0.85, H - 1.55, H - 0.75, 0.03, sb["raised"], "IW_Bldg_SignBand")
        for F2 in Fs[1:]:
            side_windows(mb, F2, fl[1:], sh, rng, density=0.5, office=True)
    rainpipe(mb, F, 0.1, H)


def build_civic(mb, b, rng):
    """W§4 G / W§3.6: museum and community hall: long and low, dark timber-look louvres, big glass,
    shallow dark-metal Japanese-style roof."""
    W, D = b["size"]
    H = float(b["height"])
    museum = b.get("civic") == "museum"
    sb = SIGNS["by_building"].get(b["id"], {})
    Fs = rect_facades(-W / 2, W / 2, -D / 2, D / 2)
    if museum:
        z_eave = 4.6
        walls(mb, rect(W, D), 0, z_eave, "IW_Bldg_Louvre")
        # glazed entrance front (plaza side) with lit lobby
        F = Fs[0]
        frect(mb, F, W * 0.25, W * 0.75, 0.0, 3.8, 0.05, "IW_Bldg_CivicGlassLit")
        frect(mb, F, W * 0.25, W * 0.75, 3.8, z_eave, 0.05, "IW_Bldg_Louvre")
        for a in slots(W * 0.5, 0.0, 3.0):
            fbox(mb, F, W * 0.25 + a - 0.06, W * 0.25 + a + 0.06, 0, z_eave, 0.05, 0.2, "IW_Bldg_SteelDark")
        for F2 in Fs[1:]:
            frect(mb, F2, F2.L * 0.15, F2.L * 0.45, 0.0, 3.2, 0.04, "IW_Bldg_CivicGlass")
        # perimeter hip ring + flat centre with solar panels (W§2.1 P10)
        o = 2.0; ins = 7.0; zc = 6.2
        ze = z_eave - (zc - z_eave) / ins * o
        X0, X1, Y0, Y1 = -W / 2 - o, W / 2 + o, -D / 2 - o, D / 2 + o
        x0, x1, y0, y1 = -W / 2 + ins, W / 2 - ins, -D / 2 + ins, D / 2 - ins
        polys = [[(X0, Y0, ze), (X1, Y0, ze), (x1, y0, zc), (x0, y0, zc)], [(X1, Y0, ze), (X1, Y1, ze), (x1, y1, zc), (x1, y0, zc)],
                 [(X1, Y1, ze), (X0, Y1, ze), (x0, y1, zc), (x1, y1, zc)], [(X0, Y1, ze), (X0, Y0, ze), (x0, y0, zc), (x0, y1, zc)]]
        for p in polys:
            extrude_down(mb, p, 0.15, "IW_Roof_MetalDark", slope_basis(p), lambda i: i == 0)
        mb.poly([(x0, y0, zc), (x1, y0, zc), (x1, y1, zc), (x0, y1, zc)], "IW_Roof_Flat")
        walls(mb, rect(W, D), z_eave, zc - 0.1, "IW_Bldg_Louvre")
        nrow = int((y1 - y0 - 2) // 3.2)
        for i in range(nrow):
            yy = y0 + 1.5 + i * 3.2
            top = [(x0 + 1.5, yy, zc + 0.35), (x1 - 1.5, yy, zc + 0.35), (x1 - 1.5, yy + 1.65 * 0.98, zc + 0.35 + 0.29),
                   (x0 + 1.5, yy + 1.65 * 0.98, zc + 0.35 + 0.29)]
            mb.poly(top, "IW_Bldg_Solar", uv=[(0, 0), (x1 - x0 - 3, 0), (x1 - x0 - 3, 1.65), (0, 1.65)])
            obox(mb, (x0 + 1.5, yy, zc), (x1 - x0 - 3, 0, 0), (0, 0.08, 0), (0, 0, 0.35), "IW_Bldg_SteelGrey", skip=[(0, 0, -1)])
        if "plate" in sb:
            text_board_n(mb, F.P(W / 2, 3.1, 0.25), (0, -1, 0), 6.0, 0.75, sb["plate"], "IW_Bldg_SignBand")
            fbox(mb, F, W / 2 - 3.1, W / 2 + 3.1, 2.7, 3.5, 0.05, 0.24, "IW_Bldg_SteelDark")
    else:
        z_eave = H - 1.4
        walls(mb, rect(W, D), 0, 0.15, "IW_Bldg_Stone")
        walls(mb, rect(W, D), 4.2, z_eave, "IW_Bldg_Louvre")
        F = Fs[0]
        for F2 in Fs:
            cafe_end = F2 is F
            lo = F2.L * (0.62 if cafe_end else 0.0)
            frect(mb, F2, 0.0, lo, 0.15, 4.2, 0.0, "IW_Bldg_CivicGlass") if lo > 0 else None
            frect(mb, F2, lo, F2.L, 0.15, 4.2, 0.0, "IW_Bldg_CivicGlassLit" if (cafe_end or F2 is Fs[2]) else "IW_Bldg_CivicGlass")
            for a in slots(F2.L, 0.0, 5.0):
                fbox(mb, F2, a - 0.1, a + 0.1, 0.0, 4.2, 0.0, 0.25, "IW_Bldg_SteelDark")
            fbox(mb, F2, 0.0, F2.L, 4.0, 4.3, 0.0, 0.35, "IW_Bldg_SteelDark")
        roof_pitched(mb, W, D, z_eave, H, "hip", "IW_Roof_MetalDark", "IW_Bldg_Louvre", overhang=1.8, t=0.15, gutter=False)
        if "band" in sb:
            sign_band(mb, F, W * 0.66, W * 0.66 + 5.0, 3.35, 3.95, sb["band"], True, d_out=0.4)


def build_canopy(mb, b, rng):
    """W§3.6: long flat steel canopy on thin black posts from the road to the museum entrance (~3 m high)."""
    W, D = b["size"]
    H = float(b["height"])
    sp = float(b.get("post_spacing", 4.0))
    box(mb, -W / 2 - 0.2, W / 2 + 0.2, -D / 2, D / 2, H - 0.22, H, "IW_Roof_MetalDark", skip=())
    n = int(D // sp)
    for i in range(n + 1):
        y = -D / 2 + 0.3 + i * (D - 0.6) / n
        for x in (-W / 2 + 0.15, W / 2 - 0.15):
            pipe4(mb, (x, y, 0.0), (x, y, H - 0.22), 0.11, "IW_Bldg_SteelDark")
    for x in (-W / 2 + 0.15, W / 2 - 0.15):
        box(mb, x - 0.06, x + 0.06, -D / 2, D / 2, H - 0.42, H - 0.22, "IW_Bldg_SteelDark")


def build_bell_tower(mb, b, rng):
    """W§3.7 Toki no Kane: two-storey timber bell tower, hipped clay-tile roof, open frame on four ~25 cm posts on
    stone footings, earth platform ~2.1 m, total ~10.5 m, bell inside."""
    ph = float(b.get("platform_height", 2.1))
    H = float(b["height"])
    ps = (b.get("posts") or [0.25, 0.25])[0]
    tm = "IW_Bldg_TimberDark"
    # earth platform (truncated pyramid) with a stone kerb and steps on the front
    B0, T0 = 5.2, 3.6
    bot = [(-B0, -B0), (B0, -B0), (B0, B0), (-B0, B0)]
    top = [(-T0, -T0), (T0, -T0), (T0, T0), (-T0, T0)]
    for i in range(4):
        a, c = bot[i], bot[(i + 1) % 4]
        d_, e = top[i], top[(i + 1) % 4]
        mb.poly([(a[0], a[1], 0.3), (c[0], c[1], 0.3), (e[0], e[1], ph), (d_[0], d_[1], ph)], "IW_Bldg_Earth")
    walls(mb, [(x * 1.0, y * 1.0) for x, y in bot], 0.0, 0.3, "IW_Bldg_Stone")
    mb.poly([(x, y, ph) for x, y in top], "IW_Bldg_Earth")
    F = Fa((-0.8, -B0, 0), (1, 0, 0), (0, -1, 0), 1.6)
    for i in range(7):   # stone steps up the front slope
        zz = 0.3 * (i + 1)
        yy = -B0 + (B0 - T0) * (i / 7.0)
        box(mb, -0.8, 0.8, yy - 0.05, yy + (B0 - T0) / 7.0 + 0.05, zz - 0.3, min(zz, ph), "IW_Bldg_Stone")
    # four posts on stone footings
    hs = 1.25
    zt = H - 2.45         # eave line (bracket layer on top)
    zf2 = ph + 3.0        # upper storey floor
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * hs, sy * hs
            box(mb, x - 0.3, x + 0.3, y - 0.3, y + 0.3, ph, ph + 0.35, "IW_Bldg_Stone")
            # slight inward lean (uchikorobi) like a shōrō
            pipe4(mb, (x * 1.12, y * 1.12, ph + 0.35), (x, y, zt), ps, tm)
    # tie beams (nuki) and the upper floor with a railing
    for z in (ph + 1.6, ph + 3.2, zt - 0.2):
        for (p0, p1) in (((-hs, -hs), (hs, -hs)), ((hs, -hs), (hs, hs)), ((hs, hs), (-hs, hs)), ((-hs, hs), (-hs, -hs))):
            pipe4(mb, (p0[0] * 1.2, p0[1] * 1.2, z), (p1[0] * 1.2, p1[1] * 1.2, z), 0.16, tm)
    box(mb, -hs - 0.55, hs + 0.55, -hs - 0.55, hs + 0.55, zf2 - 0.18, zf2, tm, skip=())
    for (p0, p1) in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
        q0 = (p0[0] * (hs + 0.5), p0[1] * (hs + 0.5)); q1 = (p1[0] * (hs + 0.5), p1[1] * (hs + 0.5))
        pipe4(mb, (q0[0], q0[1], zf2 + 0.75), (q1[0], q1[1], zf2 + 0.75), 0.08, tm)
        for t in range(5):
            u = t / 4.0
            pq = (q0[0] + (q1[0] - q0[0]) * u, q0[1] + (q1[1] - q0[1]) * u)
            pipe4(mb, (pq[0], pq[1], zf2), (pq[0], pq[1], zf2 + 0.75), 0.07, tm)
    # bracket layer under the eaves
    box(mb, -hs - 0.35, hs + 0.35, -hs - 0.35, hs + 0.35, zt - 0.05, zt + 0.35, tm, skip=())
    # bell (octagonal, flared) hanging in the upper storey
    zb1, zb0 = zt - 0.35, zt - 1.85
    nseg = 10
    for i in range(nseg):
        a0 = 2 * math.pi * i / nseg; a1 = 2 * math.pi * (i + 1) / nseg
        r0, r1 = 0.55, 0.40
        mb.poly([(r0 * math.cos(a0), r0 * math.sin(a0), zb0), (r0 * math.cos(a1), r0 * math.sin(a1), zb0),
                 (r1 * math.cos(a1), r1 * math.sin(a1), zb1), (r1 * math.cos(a0), r1 * math.sin(a0), zb1)], "IW_Bldg_Bronze")
    mb.poly([(0.40 * math.cos(2 * math.pi * i / nseg), 0.40 * math.sin(2 * math.pi * i / nseg), zb1) for i in range(nseg)],
            "IW_Bldg_Bronze")
    mb.poly([(0.55 * math.cos(-2 * math.pi * i / nseg), 0.55 * math.sin(-2 * math.pi * i / nseg), zb0) for i in range(nseg)],
            "IW_Bldg_Bronze")
    pipe4(mb, (0, 0, zb1), (0, 0, zt), 0.12, tm)
    # hipped clay-tile roof, deep eaves
    roof_pitched(mb, 2 * hs + 1.2, 2 * hs + 0.5, zt + 0.35, H, "hip", "IW_Roof_TileDark", tm, overhang=1.3, t=0.25,
                 caps=True, gutter=False)


def build_station(mb, b, rng):
    """W§5: steel-frame bridge-type station (~17 m), glass east-west free passage over the tracks,
    station name 岩槻駅 / Iwatsuki on white panels, no operator logo (W§5a). Local x = across the tracks."""
    W, D = b["size"]
    H = float(b["height"])
    zp0, zp1 = 7.2, 12.6
    # columns between the tracks and at the ends
    for x in (-11.0, -3.5, 3.5, 11.0):
        for y in (-D / 2 + 1.0, D / 2 - 1.0):
            box(mb, x - 0.35, x + 0.35, y - 0.35, y + 0.35, 0, zp0, "IW_Bldg_SteelGrey")
    # passage deck and glass walls
    box(mb, -W / 2, W / 2, -D / 2, D / 2, zp0 - 0.9, zp0, "IW_Bldg_WhiteMetal", skip=())
    Fs = rect_facades(-W / 2, W / 2, -D / 2, D / 2)
    for F in (Fs[0], Fs[2]):
        frect(mb, F, 0, F.L, zp0, zp1, 0.0, "IW_Bldg_CivicGlassLit")
        for a in slots(F.L, 0.0, 3.0):
            fbox(mb, F, a - 0.08, a + 0.08, zp0, zp1, 0.0, 0.25, "IW_Bldg_SteelGrey")
    box(mb, -W / 2 - 0.4, W / 2 + 0.4, -D / 2 - 0.4, D / 2 + 0.4, zp1, zp1 + 0.6, "IW_Bldg_WhiteMetal", skip=())
    # central station hall (ticket gates) rising to ~17 m
    hw = 9.0
    walls(mb, rect(2 * hw, D + 1.0), zp1 + 0.6, H - 0.5, "IW_Bldg_WhiteMetal")
    roof_flat(mb, rect(2 * hw, D + 1.0), H, 0.5)
    Fh = rect_facades(-hw, hw, -D / 2 - 0.5, D / 2 + 0.5)
    for F in (Fh[0], Fh[2]):
        frect(mb, F, 1.5, F.L - 1.5, zp1 + 1.2, H - 1.4, 0.02, "IW_Bldg_CivicGlass")
    # end stair / escalator towers down to street level, both ends
    for sx in (-1, 1):
        xa = W / 2 - 8.0 if sx > 0 else -W / 2   # inside the layout footprint (45 m)
        tw = rect(8.0, D, xa, -D / 2)
        walls(mb, tw, 0, zp1 + 0.6, "IW_Bldg_WhiteMetal")
        roof_flat(mb, tw, zp1 + 0.6, 0.4)
        Ft = rect_facades(xa, xa + 8.0, -D / 2, D / 2)
        outer = Ft[1] if sx > 0 else Ft[3]
        frect(mb, outer, 1.0, D - 1.0, 0.0, 5.5, 0.02, "IW_Bldg_CivicGlassLit")
        for F in (Ft[0], Ft[2]):
            frect(mb, F, 0.8, 7.2, 2.5, zp1 - 0.5, 0.02, "IW_Bldg_CivicGlass")
        # street-level canopy at the exit
        oc = Fa(outer.o, outer.r, outer.n, outer.L)
        fbox(mb, oc, 0.0, D, 3.4, 3.65, 0.0, 3.5, "IW_Bldg_WhiteMetal")
        for a in (0.5, D - 0.5):
            pipe4(mb, oc.P(a, 0.0, 3.3), oc.P(a, 3.4, 3.3), 0.15, "IW_Bldg_SteelGrey")
        # station name boards (east exit = local -x end, and both ends' long faces)
        r = SIGNS["band"]["station"]
        sign_quad(mb, oc.P(D / 2, zp1 - 1.2, 0.05), oc.n, 8.0, 2.0, "IW_Bldg_SignBandLit", r)
    r = SIGNS["band"]["station"]
    for F in (Fh[0], Fh[2]):
        sign_quad(mb, F.P(F.L / 2, H - 0.95, 0.06), F.n, 6.4, 1.6, "IW_Bldg_SignBandLit", r)


def build_tower(mb, b, rng):
    """W§4 H / W§3.5: 14-storey beige condominium with horizontal balcony bands (backdrop)."""
    W, D = b["size"]
    H = float(b["height"]); st = int(b["storeys"])
    sh = (H - 1.2) / st
    fm = "IW_Bldg_FacadeBeige"
    pts = rect(W, D)
    for i in range(4):
        a, c = pts[i], pts[(i + 1) % 4]
        L = math.hypot(c[0] - a[0], c[1] - a[1])
        mb.poly([(a[0], a[1], 0), (c[0], c[1], 0), (c[0], c[1], H), (a[0], a[1], H)], fm,
                uv=[(0, 0), (L, 0), (L, H * 2.9 / sh), (0, H * 2.9 / sh)])
    roof_flat(mb, pts, H, 1.0)
    box(mb, -4, 4, -2, 3, H - 1.0, H + 3.0, "IW_Bldg_MortarBeige")
    Fs = rect_facades(-W / 2, W / 2, -D / 2, D / 2)
    for F, dep in ((Fs[0], 1.6), (Fs[2], 1.3)):
        for k in range(1, st):
            zf = k * sh
            fbox(mb, F, -0.3, F.L + 0.3, zf - 0.2, zf, 0, dep, "IW_Bldg_ConcreteWhite")
            fbox(mb, F, -0.3, F.L + 0.3, zf, zf + 1.05, dep - 0.12, dep, "IW_Bldg_MortarBeige", extra_skip=[(0, 0, -1)])
        for a in slots(F.L, 0.0, 6.0):
            fbox(mb, F, a - 0.1, a + 0.1, sh, H - 1.2, 0, dep, "IW_Bldg_ConcreteWhite")
    F = Fs[0]
    frect(mb, F, W / 2 - 4, W / 2 + 4, 0, 3.0, 0.03, "IW_Bldg_CivicGlassLit")
    fbox(mb, F, W / 2 - 5, W / 2 + 5, 3.0, 3.3, 0, 2.5, "IW_Bldg_ConcreteWhite")
    sb = SIGNS["by_building"].get(b["id"], {})
    if "apt" in sb:
        sign_quad(mb, F.P(W / 2, 3.65, 0.04), (0, -1, 0), 3.2, 0.8, "IW_Bldg_SignBand", SIGNS["band"][sb["apt"]])


def build_backdrop(mb, b, rng):
    """Cheap backdrop building: box with roof shape and the window atlas (low poly)."""
    W, D = b["size"]
    H = float(b["height"])
    roof = b["roof"]
    wall = b.get("wall", "mortar_grey")
    fm = "IW_Bldg_Facade" + WALL_FACADE.get(wall, "Grey")
    sm = WALL_MAT.get(wall, "IW_Bldg_MortarGrey")
    if roof in ("hip", "hip_tile", "gable"):
        rise = min(2.2, 0.32 * min(W, D))
        top = H - rise
    elif roof == "shed":
        top = H - 0.9
    else:
        top = H
    pts = rect(W, D)
    u_off = 4.0 * rng.randrange(4)
    v_off = 2.9 * (rng.randrange(2) * 2) if b["storeys"] <= 2 else 0.0
    for i in range(4):
        a, c = pts[i], pts[(i + 1) % 4]
        L = math.hypot(c[0] - a[0], c[1] - a[1])
        uo = u_off + 4.0 * i
        mb.poly([(a[0], a[1], 0), (c[0], c[1], 0), (c[0], c[1], top), (a[0], a[1], top)], fm,
                uv=[(uo, v_off), (uo + L, v_off), (uo + L, v_off + top), (uo, v_off + top)])
    rm = roof_mat_of(b)
    if roof in ("hip", "hip_tile", "gable"):
        o = 0.45
        swap = D > W
        Lx, Ly = (D / 2, W / 2) if swap else (W / 2, D / 2)

        def R(p):
            return (-p[1], p[0], p[2]) if swap else p
        s = rise / Ly
        ze = top - s * o
        if roof == "gable":
            R0, R1 = (-Lx - 0.3, 0, H), (Lx + 0.3, 0, H)
            polys = [[(-Lx - 0.3, -Ly - o, ze), (Lx + 0.3, -Ly - o, ze), R1, R0], [(Lx + 0.3, Ly + o, ze), (-Lx - 0.3, Ly + o, ze), R0, R1]]
            for sx in (-1, 1):
                mb.poly([R(p) for p in [(sx * Lx, -Ly * sx, top), (sx * Lx, Ly * sx, top), (sx * Lx, 0, H)]], sm)
        else:
            rl = max(0.0, Lx - Ly)
            R0, R1 = (-rl, 0, H), (rl, 0, H)
            x0, x1, y0, y1 = -Lx - o, Lx + o, -Ly - o, Ly + o
            polys = [[(x0, y0, ze), (x1, y0, ze), R1, R0], [(x1, y1, ze), (x0, y1, ze), R0, R1],
                     [(x1, y0, ze), (x1, y1, ze), R1], [(x0, y1, ze), (x0, y0, ze), R0]]
        for p in polys:
            if len(p) == 4 and abs(p[2][0] - p[3][0]) < 1e-3 and abs(p[2][1] - p[3][1]) < 1e-3:
                p = p[:3]
            pr = [R(q) for q in p]
            mb.poly(pr, rm, basis=slope_basis(pr))
        # soffit ring under the eaves (seen from the street)
        ex = Lx + (0.3 if roof == "gable" else o)
        outer = [R(q) for q in [(-ex, -Ly - o, ze), (ex, -Ly - o, ze), (ex, Ly + o, ze), (-ex, Ly + o, ze)]]
        inner = [R(q) for q in [(-Lx, -Ly, ze), (Lx, -Ly, ze), (Lx, Ly, ze), (-Lx, Ly, ze)]]
        for i in range(4):
            mb.poly([outer[i], inner[i], inner[(i + 1) % 4], outer[(i + 1) % 4]], sm)
    elif roof == "shed":
        lo, hi = top, H
        for sx in (-1, 1):
            mb.poly_n([(sx * W / 2, -D / 2, lo), (sx * W / 2, D / 2, hi), (sx * W / 2, D / 2, lo)], (sx, 0, 0), sm)
        mb.poly([(W / 2, D / 2, lo), (-W / 2, D / 2, lo), (-W / 2, D / 2, hi), (W / 2, D / 2, hi)], sm)
        tp = [(-W / 2 - 0.2, -D / 2 - 0.3, lo - 0.03), (W / 2 + 0.2, -D / 2 - 0.3, lo - 0.03), (W / 2 + 0.2, D / 2 + 0.2, hi + 0.02),
              (-W / 2 - 0.2, D / 2 + 0.2, hi + 0.02)]
        mb.poly(tp, "IW_Roof_Galvalume", basis=slope_basis(tp))
        mb.poly(tp[::-1], sm)
    else:
        mb.poly([(-W / 2, -D / 2, top), (W / 2, -D / 2, top), (W / 2, D / 2, top), (-W / 2, D / 2, top)], "IW_Roof_Flat")
    sb = SIGNS["by_building"].get(b["id"], {})
    key = sb.get("band") or sb.get("roof")
    if key:
        text_board_n(mb, (0, -D / 2 - 0.05, 3.2), (0, -1, 0), min(W * 0.85, 7.0), 0.6, key,
                     "IW_Bldg_SignBandLit" if rng.random() < 0.5 else "IW_Bldg_SignBand")
    if "vert" in sb:
        sign_quad(mb, (W / 2 - 0.6, -D / 2 - 0.05, 5.0), (0, -1, 0), 0.6, 2.4, "IW_Bldg_SignVertLit", SIGNS["vert"][sb["vert"]])


BUILDERS = {"A": build_house, "B": build_box_house, "C": build_shop_house, "D": build_machiya, "E": build_apartment,
            "F": build_office, "G": build_civic, "canopy": build_canopy, "bell_tower": build_bell_tower,
            "I_station": build_station, "H": build_tower}
LANDMARKS = {"H", "I_station", "bell_tower"}


# =============================================================================================== chunks
def chunk_of(b):
    t = b["type"]
    if t in LANDMARKS:
        return "Bldg_Landmarks"
    if t in ("G", "canopy"):
        return "Bldg_Civic"
    if b["zone"] == "core":
        fr = b.get("frontage")
        if b["id"].startswith(("b_origin", "b_west_pharmacy", "b_builder")) or (fr == "r122" and b.get("side") == "L") or fr == "r122_w":
            return "Bldg_R122_North"
        if fr in ("r122", "p1_south") or b["id"] in ("b_p2_clinic", "b_west_brown4"):
            return "Bldg_R122_South"
        if fr in ("rail_road", "p6_cross"):
            return "Bldg_RailRoad"
        if fr == "lane_mound" or b["id"].startswith("b_mound"):
            return "Bldg_MoundLane"
        if fr == "pref2" or b["id"].startswith("b_pref2"):
            return "Bldg_Pref2"
        return "Bldg_BackLanes"
    x, z = b["center"]
    if x < -60:
        return "Bldg_Backdrop_West"
    if x > 230:
        return "Bldg_Backdrop_East"
    if z > 20:
        return "Bldg_Backdrop_North"
    return "Bldg_Backdrop_South"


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


def layout_front_has_wall(b, W, D):
    """True when a layout `walls` item already runs along this building's front yard (e.g. the origin block fence)."""
    yd = float(b.get("yard_depth", 0) or 0)
    th = math.radians(180 - b["facing"])
    c, s = math.cos(th), math.sin(th)
    lx, ly = 0.0, -D / 2 - yd + 0.25
    wx, wy = b["center"][0] + lx * c - ly * s, b["center"][1] + lx * s + ly * c
    for w in LAYOUT_WALLS:
        pl = w["polyline"]
        for (x0, y0), (x1, y1) in zip(pl[:-1], pl[1:]):
            dx, dy = x1 - x0, y1 - y0
            L2 = dx * dx + dy * dy
            t = max(0, min(1, ((wx - x0) * dx + (wy - y0) * dy) / L2)) if L2 > 0 else 0
            if math.hypot(x0 + t * dx - wx, y0 + t * dy - wy) < 2.0:
                return True
    return False


def main():
    t0 = time.time()
    args = sys.argv[1:]
    if "--no-tex" not in args:
        subprocess.run([sys.executable, os.path.join(REPO, "Tools", "world", "textures", "buildings_textures.py")], check=True)
    with open(SIGN_INDEX, encoding="utf-8") as f:
        SIGNS.update(json.load(f))
    PREVIEW.update(material_preview_colors())
    wlib.reset_scene()
    L = wlib.load_layout()
    LAYOUT_WALLS.extend(L.get("walls", []))
    chunks = {}
    core_tris = 0
    for b in L["buildings"]:
        rng = random.Random(seed_of(b["id"], b["variant"]))
        W, D = b["size"]
        if b.get("front") and b["front"].get("wall") in ("block", "block_fence") and layout_front_has_wall(b, W, D):
            b["_skip_front"] = True
        mb = MB()
        core = b["zone"] == "core" or b["type"] in BUILDERS and b["type"] in LANDMARKS | {"G", "canopy"}
        if core:
            fn = BUILDERS.get(b["type"], build_house)
            fn(mb, b, rng)
        else:
            build_backdrop(mb, b, rng)
        ch = chunk_of(b)
        chunks.setdefault(ch, []).append((b, mb, core))
    os.makedirs(wlib.WORLD_DIR, exist_ok=True)
    col = bpy.context.scene.collection
    report = {}
    all_objs = {}
    for ch in sorted(chunks):
        objs = []
        merged = MB()
        for b, mb, core in chunks[ch]:
            rot = math.radians(180 - b["facing"])
            x, z = b["center"]
            if core:
                part = MB()
                part.append(mb, rot=rot)
                objs.append(part.to_object(b["id"], location=(x, z, 0.0), collection=col))
            else:
                merged.append(mb, rot=rot, off=(x, z, 0.0))
        if merged.F:
            objs.append(merged.to_object(ch + "_Merged", collection=col))
        tris = wlib.tri_count(objs)
        report[ch] = {"objects": len(objs), "buildings": len(chunks[ch]), "tris": tris}
        all_objs[ch] = objs
        assert tris < 150000, (ch, tris)
        if "--no-export" not in args:
            wlib.export_fbx(os.path.join(wlib.WORLD_DIR, ch + ".fbx"), objs)
        wlib.log(f"{ch}: {len(chunks[ch])} buildings, {len(objs)} objects, {tris} tris")
    total = sum(r["tris"] for r in report.values())
    used = sorted({m.name for o in bpy.data.objects if o.type == "MESH" for m in o.data.materials})
    # a used material's <name>_Night state (IwNightEmissives swap, 2026-12-09) is listed too, though no mesh carries it
    keep = set(used) | {k for k in MATERIALS if k.endswith("_Night") and k[:-len("_Night")] in used}
    out = {k: {kk: vv for kk, vv in v.items() if kk != "note" or vv} for k, v in MATERIALS.items() if k in keep}
    os.makedirs(os.path.dirname(MAT_JSON), exist_ok=True)
    with open(MAT_JSON, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, sort_keys=True, ensure_ascii=False)
        f.write("\n")
    with open("/tmp/buildings_report.json", "w") as f:
        json.dump({"chunks": report, "total_tris": total, "materials": len(out), "windows": STATS}, f, indent=1, sort_keys=True)
    wlib.log(f"total {total} tris in {len(report)} chunks, {len(out)} materials, windows {STATS}, {time.time() - t0:.1f} s")
    if "--preview" in args:
        import buildings_preview
        buildings_preview.render_all(L, only=[a.split("=", 1)[1] for a in args if a.startswith("--view=")], materials=MATERIALS)


if __name__ == "__main__":
    main()
