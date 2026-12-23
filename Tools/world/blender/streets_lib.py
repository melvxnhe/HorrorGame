"""streets_lib.py - shared code of the streets owner: material registry + mesh builder + polyline maths.

Imported by streets_kit.py, streets_world.py, streets_preview.py. Uses wlib (lead) for scene, materials, export.
Blender frame: X = east, Y = north, Z = up (WORLD.md). Layout 2D points [x, z] map to Blender (x, z).
"""
import json
import math
import os
import sys

import bpy  # noqa: F401  (must come before bmesh)
import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wlib  # noqa: E402

REPO = wlib.REPO
TEX = "Assets/Iwatsuki/Art/Textures/Streets_%s/Streets_%s_%s.png"
LL = "Assets/LookLab/Art/Textures/"


def tex(name, kind="Color"):
    return TEX % (name, name, kind)


# ------------------------------------------------------------------------------------------------ material registry
# Every IW_ material the streets owner uses (WORLD.md "Materials"). Colours sRGB 0-1. With an albedo texture `color`
# is the tint (white = texture as is). `tiling` = UV repeats per UV unit; our UVs are in metres, so tiling = 1 / tile size.
# `_pv` (preview colour, stripped from the JSON) is only for the Blender Workbench previews.
REG = {}


def reg(name, color, albedo=None, normal=None, smooth=0.1, metal=0.0, emission=None, emissionTex=None, tile=None,
        cutout=False, night=False, pv=None, surface=None):
    t = [1.0, 1.0] if tile is None else ([1.0 / tile, 1.0 / tile] if isinstance(tile, (int, float)) else list(tile))
    REG[name] = {"color": [round(c, 4) for c in color], "albedo": albedo, "normal": normal, "smoothness": smooth,
                 "metallic": metal, "emission": emission, "emissionTex": emissionTex, "tiling": [round(v, 5) for v in t],
                 "cutout": cutout, "night_only_emission": night, "_pv": pv or color}
    if surface:   # optional footstep surface read by the unity builder (Wood | Carpet | Grass | Paving)
        REG[name]["surface"] = surface


W = (1.0, 1.0, 1.0)
# ground and roads (W§2.2, W§5)
reg("IW_Road_Asphalt", W, tex("Asphalt"), tex("Asphalt", "Normal"), 0.12, tile=8.0, pv=(0.3, 0.3, 0.305))
reg("IW_Road_AsphaltLane", W, tex("AsphaltLane"), tex("AsphaltLane", "Normal"), 0.1, tile=8.0, pv=(0.33, 0.33, 0.335))
reg("IW_Road_Patch", W, tex("AsphaltPatch"), tex("AsphaltPatch", "Normal"), 0.15, tile=8.0, pv=(0.22, 0.22, 0.23))
reg("IW_Road_CrackSeal", (0.07, 0.07, 0.075), smooth=0.45)
# U1 (asset upgrade, RESEARCH 3.4): a second main-road asphalt (worn, more aggregate) and the utility-trench reinstatement strips
reg("IW_Road_Asphalt2", W, tex("Asphalt2"), tex("Asphalt2", "Normal"), 0.12, tile=8.0, pv=(0.31, 0.31, 0.31))
reg("IW_Road_Trench", (0.9, 0.9, 0.9), tex("AsphaltPatch"), tex("AsphaltPatch", "Normal"), 0.14, tile=8.0, pv=(0.25, 0.25, 0.26))
reg("IW_Pave_Concrete", W, tex("PaveConcrete"), tex("PaveConcrete", "Normal"), 0.1, tile=2.4, pv=(0.53, 0.52, 0.5))
reg("IW_Pave_RedGrey", W, tex("PaveRedGrey"), tex("PaveRedGrey", "Normal"), 0.1, tile=2.0, pv=(0.6, 0.52, 0.47))
reg("IW_Pave_RedBrown", W, tex("PaveRedBrown"), tex("PaveRedBrown", "Normal"), 0.1, tile=2.0, pv=(0.4, 0.23, 0.18))
reg("IW_Pave_PlazaStone", W, tex("PlazaStone"), tex("PlazaStone", "Normal"), 0.15, tile=3.6, pv=(0.47, 0.47, 0.47))
reg("IW_Pave_PlazaBand", (0.62, 0.62, 0.64), tex("PlazaStone"), tex("PlazaStone", "Normal"), 0.25, tile=3.6, pv=(0.3, 0.3, 0.31))      # graphics loop r1: dark granite bands
reg("IW_Ground_Edges", W, "Assets/Iwatsuki/Art/Textures/TownGround/TownGround_EdgeAtlas_Color.png", smooth=0.05, cutout=True, pv=(0.3, 0.27, 0.2), surface="Grass")  # drift over borders (streets_edges.py)
reg("IW_Kerb_Concrete", W, tex("Concrete"), tex("Concrete", "Normal"), 0.08, tile=2.0, pv=(0.6, 0.6, 0.58))
reg("IW_Gutter_Cover", W, tex("GutterCover"), None, 0.08, pv=(0.52, 0.52, 0.5))           # UV: u = s / 2 m, v = across / 0.4 m
reg("IW_Gutter_Water", (0.05, 0.055, 0.05), None, None, 0.85)
# U1 (RESEARCH 3.1, 3.2): L-gutter apron, kerb / lid joints, U-gutter lids with two slots, steel gratings and frames, dark pits
reg("IW_Gutter_Apron", (0.9, 0.9, 0.88), tex("Concrete"), tex("Concrete", "Normal"), 0.08, tile=2.0, pv=(0.55, 0.55, 0.53))
reg("IW_Kerb_Joint", (0.13, 0.13, 0.125), smooth=0.05)
reg("IW_Gutter_Lid", W, tex("GutterLid"), tex("GutterLid", "Normal"), 0.08, pv=(0.52, 0.52, 0.5))   # UV 0-1 per 0.6 m lid
reg("IW_Grate_Steel", (0.2, 0.2, 0.2), smooth=0.35, metal=0.5)
reg("IW_Pit_Dark", (0.03, 0.03, 0.03), smooth=0.2)
reg("IW_Road_Manhole", W, tex("Manhole"), None, 0.35, 0.3, pv=(0.24, 0.235, 0.23))        # UV 0-1 over the disc
reg("IW_Ground_Base", (0.82, 0.82, 0.82), tex("Dirt"), tex("Dirt", "Normal"), 0.05, tile=4.0, pv=(0.33, 0.3, 0.25), surface="Grass")
reg("IW_Lot_Dirt", W, tex("Dirt"), tex("Dirt", "Normal"), 0.05, tile=4.0, pv=(0.4, 0.35, 0.28), surface="Grass")
reg("IW_Lot_Soil", W, tex("Soil"), tex("Soil", "Normal"), 0.05, tile=3.0, pv=(0.27, 0.21, 0.16))
reg("IW_Lot_Concrete", W, tex("Concrete"), tex("Concrete", "Normal"), 0.08, tile=3.0, pv=(0.58, 0.58, 0.56))
reg("IW_Rail_Ballast", W, tex("Ballast"), tex("Ballast", "Normal"), 0.05, tile=2.0, pv=(0.36, 0.34, 0.31), surface="Grass")
# road markings (W§5): paint a few mm above the road
# U1 round 2 (review Streets 3): lines tint a greyscale wear texture (mean 0.896, 2 m tile; u across, v along), so the mean colour
# stays the round-1 flat colour: tint = colour / 0.896
PW = 0.896
reg("IW_Mark_White", tuple(min(1.0, c / PW) for c in (0.88, 0.88, 0.85)), tex("PaintWear"), smooth=0.25, tile=2.0, pv=(0.88, 0.88, 0.85))
reg("IW_Mark_Orange", tuple(min(1.0, c / PW) for c in (0.86, 0.5, 0.12)), tex("PaintWear"), smooth=0.25, tile=2.0, pv=(0.86, 0.5, 0.12))
# FR-232: faded green. At (0.27, 0.48, 0.32) the strip was twice as bright as the road beside it and seemed to glow in the shade
reg("IW_Mark_Green", tuple(min(1.0, c / PW) for c in (0.22, 0.36, 0.265)), tex("PaintWear"), smooth=0.2, tile=2.0, pv=(0.22, 0.36, 0.265))
reg("IW_Mark_Ochre", tuple(min(1.0, c / PW) for c in (0.62, 0.5, 0.26)), tex("PaintWear"), smooth=0.2, tile=2.0, pv=(0.62, 0.5, 0.26))
reg("IW_Mark_Tomare", W, tex("Mark_Tomare"), smooth=0.25, cutout=True, pv=(0.88, 0.88, 0.85))
reg("IW_Mark_Pref2", W, tex("Mark_Pref2"), smooth=0.25, cutout=True, pv=(0.88, 0.88, 0.85))
reg("IW_Mark_122", W, tex("Mark_122"), smooth=0.25, cutout=True, pv=(0.88, 0.88, 0.85))
reg("IW_Mark_BikeArrow", W, tex("Mark_BikeArrow"), smooth=0.25, cutout=True, pv=(0.16, 0.37, 0.75))
# U1 round 2: the "_Side" layer 2.5 mm under each road text (same cut-out, darker): reads as the paint edge
for _n, _pv in (("Tomare", (0.88, 0.88, 0.85)), ("Pref2", (0.88, 0.88, 0.85)), ("122", (0.88, 0.88, 0.85)), ("BikeArrow", (0.16, 0.37, 0.75))):
    reg("IW_Mark_%s_Side" % _n, (0.6, 0.6, 0.59), tex("Mark_" + _n), smooth=0.2, cutout=True, pv=tuple(c * 0.6 for c in _pv))
# walls and fences (W§3.1, W§3.2, W§3.5, W§3.6, W§5)
reg("IW_Wall_Block", W, tex("BlockWall"), tex("BlockWall", "Normal"), 0.08, tile=1.6, pv=(0.56, 0.56, 0.53))
reg("IW_Wall_BlockRusty", W, tex("BlockWallRusty"), tex("BlockWallRusty", "Normal"), 0.08, tile=1.6, pv=(0.5, 0.43, 0.38))
reg("IW_Wall_Mortar", (0.34, 0.34, 0.32), smooth=0.05)            # U1: recessed joint backs, wall tops under the capping
reg("IW_Wall_BlockPierced", W, tex("BlockPierced"), smooth=0.08, cutout=True, pv=(0.58, 0.58, 0.56))  # UV u = s/1.6, v = row
reg("IW_Fence_Board", W, tex("BoardFence"), tex("BoardFence", "Normal"), 0.05, pv=(0.36, 0.32, 0.28), surface="Wood")  # u = s/1.2, v = z/h
reg("IW_Fence_ChainLink", W, tex("ChainLink"), smooth=0.3, metal=0.3, tile=0.5, cutout=True, pv=(0.62, 0.63, 0.62))
reg("IW_Fence_SteelBars", W, tex("SteelBars"), smooth=0.3, cutout=True, pv=(0.09, 0.09, 0.1))        # u = s/1.2, v = z/h
reg("IW_Steel_Black", (0.08, 0.08, 0.085), smooth=0.35, metal=0.2)
reg("IW_Steel_Galv", (0.6, 0.61, 0.6), smooth=0.35, metal=0.4)
reg("IW_Stone_DarkGrey", (0.42, 0.41, 0.4), tex("Concrete"), tex("Concrete", "Normal"), 0.15, tile=2.0, pv=(0.25, 0.25, 0.24))
reg("IW_Stripe_YB", W, tex("StripeYB"), smooth=0.3, tile=0.5, pv=(0.6, 0.5, 0.1))
reg("IW_Stripe_RW", W, tex("StripeRW"), smooth=0.3, tile=0.5, pv=(0.82, 0.5, 0.5))
reg("IW_Hoarding", W, tex("Sign_Hoarding"), smooth=0.2, pv=(0.88, 0.89, 0.88))                       # UV 0-1 per 3 m panel
reg("IW_Sign_RoadClosed", W, tex("Sign_RoadClosed"), smooth=0.3, pv=(0.9, 0.6, 0.6))
reg("IW_Sign_MuseumPlate", W, tex("Sign_MuseumPlate"), smooth=0.4, metal=0.3, pv=(0.55, 0.53, 0.5))
# railway (W§5 'Railway')
reg("IW_Rail_Steel", W, tex("Rust"), smooth=0.2, metal=0.5, tile=1.0, pv=(0.38, 0.22, 0.15))
reg("IW_Rail_Head", (0.62, 0.6, 0.58), smooth=0.6, metal=0.9)
reg("IW_Rail_Sleeper", (0.78, 0.78, 0.76), tex("Concrete"), smooth=0.05, tile=2.0, pv=(0.6, 0.6, 0.58))
reg("IW_Rail_Mast", (0.55, 0.57, 0.56), smooth=0.3, metal=0.4)
reg("IW_Rail_Wire", (0.12, 0.1, 0.08), smooth=0.4, metal=0.6)
reg("IW_Rail_CrossingPanel", (0.2, 0.2, 0.2), tex("Concrete"), smooth=0.1, tile=2.0, pv=(0.15, 0.15, 0.15))
# utility poles and wires (W§5)
reg("IW_Pole_Concrete", (0.92, 0.92, 0.9), tex("Concrete"), tex("Concrete", "Normal"), 0.1, tile=2.0, pv=(0.6, 0.6, 0.58))
reg("IW_Pole_Steel", (0.5, 0.51, 0.5), smooth=0.3, metal=0.4)
reg("IW_Pole_Insulator", (0.82, 0.82, 0.8), smooth=0.6)
reg("IW_Pole_Transformer", (0.55, 0.57, 0.57), smooth=0.3, metal=0.3)
reg("IW_Pole_Things", W, tex("PoleThings"), smooth=0.25, pv=(0.7, 0.7, 0.66))      # adverts, sheets, notices, plates on poles and walls (P4)
reg("IW_Pole_Plates", W, tex("PolePlates"), smooth=0.3, pv=(0.7, 0.7, 0.7))
reg("IW_Wire", (0.03, 0.03, 0.03), smooth=0.3)
# U1 (RESEARCH 2.8): telecom cables (grey-black, thicker), closures, guy wire with its yellow guard, porcelain insulators
reg("IW_Wire_Telecom", (0.08, 0.08, 0.085), smooth=0.25)
reg("IW_Pole_Closure", (0.3, 0.31, 0.31), smooth=0.3)
reg("IW_Pole_GuyGuard", (0.93, 0.76, 0.08), smooth=0.45)
reg("IW_Pole_Porcelain", (0.9, 0.9, 0.88), smooth=0.75)
# street lamps (W§5, W§8: pole lamps cool white, lantern posts warm; emission above 0.5 blooms)
reg("IW_Lamp_Housing", (0.45, 0.46, 0.46), smooth=0.4, metal=0.4)
# lamp heads glow in evening and night: the unity builder has the street lamps on at dusk 18:40 (IwWorldConfig.Evening.lampsOn = true)
reg("IW_Lamp_LED_Cool", (0.85, 0.9, 1.0), smooth=0.6, emission=[0.88, 0.94, 1.0], night=False)
reg("IW_Lamp_LED_Green", (0.8, 0.9, 0.82), smooth=0.6, emission=[0.52, 0.68, 0.52], night=False)        # LI-11: one tired, greenish security lamp
reg("IW_Lamp_Post_Green", (0.1, 0.19, 0.15), smooth=0.35, metal=0.2)
reg("IW_Lamp_Lantern_Warm", (1.0, 0.85, 0.6), smooth=0.5, emission=[1.0, 0.72, 0.42], night=False)
# kit: generic
reg("IW_Prop_SteelGrey", (0.55, 0.56, 0.56), smooth=0.35, metal=0.4)
reg("IW_Prop_SteelDark", (0.18, 0.18, 0.19), smooth=0.35, metal=0.3)
reg("IW_Prop_Chrome", (0.75, 0.75, 0.76), smooth=0.75, metal=0.9)
reg("IW_Prop_Rubber", (0.04, 0.04, 0.04), smooth=0.15)
reg("IW_Prop_PlasticBlack", (0.07, 0.07, 0.075), smooth=0.3)
reg("IW_Prop_PlasticWhite", (0.86, 0.86, 0.84), smooth=0.35)
reg("IW_Prop_Beige", (0.8, 0.77, 0.7), smooth=0.3)
reg("IW_Prop_Orange", (0.93, 0.45, 0.08), smooth=0.35)
reg("IW_Prop_ConeRed", (0.9, 0.22, 0.1), smooth=0.3)
reg("IW_Prop_Yellow", (0.9, 0.72, 0.1), smooth=0.35)
reg("IW_Prop_Mirror", (0.8, 0.82, 0.85), smooth=0.95, metal=1.0)
reg("IW_Prop_Granite", (0.6, 0.59, 0.57), tex("Concrete"), smooth=0.2, tile=1.0, pv=(0.55, 0.55, 0.53))
reg("IW_Prop_Foliage", (0.2, 0.33, 0.16), smooth=0.1)
reg("IW_Prop_Flowers", (0.85, 0.35, 0.45), smooth=0.1)
reg("IW_Prop_Roof", (0.62, 0.68, 0.66), smooth=0.5)         # bicycle-shelter polycarbonate, opaque
reg("IW_Prop_Basket", W, tex("ChainLink"), smooth=0.5, metal=0.6, tile=0.25, cutout=True, pv=(0.7, 0.7, 0.7))
reg("IW_Prop_NetGreen", (0.15, 0.45, 0.25), smooth=0.1)
reg("IW_Prop_NetBlue", (0.15, 0.3, 0.6), smooth=0.1)
reg("IW_Prop_PostRed", (0.78, 0.1, 0.1), smooth=0.45)
reg("IW_Sign_Back", (0.6, 0.61, 0.6), smooth=0.3, metal=0.4)
# kit: signs (W§5, W§5a)
for nm in ("P", "ParkingWhite", "PayMachine", "RoundPedBike", "Round40", "Round30", "Dir0", "Dir1", "Dir2", "Vertical",
           "Address2", "Address3", "Address6", "Info0", "Info1", "Info2", "Notice", "Garbage", "PostBox", "CrossingWarn", "Detour"):
    reg("IW_Sign_" + nm, W, tex("Sign_" + nm), smooth=0.35, pv=(0.6, 0.6, 0.65))
# 止まれ sign (review 2026-12-09): red inverted triangle on its own UVs, cut out of the square texture by alpha
reg("IW_Sign_Stop", W, tex("Sign_Stop"), smooth=0.35, cutout=True, pv=(0.75, 0.15, 0.15))
# road works (W§2.3 closed main-road ends): amber flasher lens, lit in both scenes (static; a script may blink it by swapping)
reg("IW_Roadworks_Lamp", W, tex("Roadworks_Lamp"), smooth=0.7, emission=[1.0, 0.62, 0.12], emissionTex=tex("Roadworks_Lamp", "Emission"),
    pv=(1.0, 0.6, 0.15))
reg("IW_Sign_Store", W, tex("Sign_Store"), smooth=0.4, emission=[1.0, 1.0, 1.0], emissionTex=tex("Sign_Store", "Emission"),
    pv=(0.8, 0.85, 0.8))
# kit: vending machines (W§5: lit inside)
for nm, body in (("Red", (0.75, 0.12, 0.14)), ("BlueWhite", (0.16, 0.35, 0.7)), ("White", (0.88, 0.88, 0.86))):
    # what lights the street (IwWorldBuilder.LightSources.cs): the milk plate behind the goods and the header band; nearly no albedo, so the light thrown
    # back on the machine's face does not bleach it (graphics loop r2, FR-320; same mean glow as the old front)
    reg("IW_Vend_Front_" + nm, (0.6, 0.6, 0.6), tex("Vend_Kit"), smooth=0.6, emission=[0.59, 0.63, 0.68], emissionTex=tex("Vend_Kit", "Emission"), pv=(0.85, 0.85, 0.85))
    reg("IW_Vend_Body_" + nm, body, smooth=0.45)
# U1 (RESEARCH 3.5): clear front panel over the recessed display, dark outlet flap, louvres, recycle bins
reg("IW_Vend_Kit", W, tex("Vend_Kit"), smooth=0.45, emission=[0.56, 0.58, 0.6], emissionTex=tex("Vend_Kit", "Emission"), pv=(0.6, 0.6, 0.6))      # everything printed on a machine
reg("IW_Vend_Goods", (2.6, 2.6, 2.6), tex("Vend_Kit"), smooth=0.6, pv=(0.4, 0.5, 0.3))      # bottles and cans outside the machine (the picture holds them at 0.3)
reg("IW_Vend_Glass", (0.75, 0.8, 0.82), smooth=0.92, metal=0.1)
REG["IW_Vend_Glass"]["transparent"] = 0.12
reg("IW_Vend_Dark", (0.04, 0.04, 0.045), smooth=0.5)
reg("IW_Vend_BinBlue", (0.16, 0.33, 0.62), smooth=0.4)
reg("IW_Contact_Shadow", (0.0, 0.0, 0.0), tex("ContactShadow"), smooth=0.0, pv=(0.1, 0.1, 0.1))
REG["IW_Contact_Shadow"]["transparent"] = 1.0
# kit: traffic signals (W§5): one material per lens colour and state, so a script can swap _Off <-> _On
for nm, on, off in (("Green", (0.2, 0.95, 0.75), (0.05, 0.16, 0.13)), ("Amber", (1.0, 0.65, 0.1), (0.18, 0.12, 0.04)),
                    ("Red", (1.0, 0.12, 0.08), (0.2, 0.04, 0.03))):
    reg("IW_Signal_%s_On" % nm, on, smooth=0.8, emission=list(on))
    reg("IW_Signal_%s_Off" % nm, off, smooth=0.8)
reg("IW_Signal_Housing", (0.42, 0.43, 0.43), smooth=0.35, metal=0.3)
for nm in ("Red", "Green"):
    reg("IW_PedSignal_%s_On" % nm, W, tex("PedSig_" + nm), smooth=0.7, emission=[1.0, 1.0, 1.0],
        emissionTex=tex("PedSig_" + nm, "Emission"), pv=(0.6, 0.2, 0.2) if nm == "Red" else (0.2, 0.6, 0.5))
    reg("IW_PedSignal_%s_Off" % nm, (0.35, 0.35, 0.35), tex("PedSig_" + nm), smooth=0.7, pv=(0.1, 0.1, 0.1))
# kit: level crossing (W§3.5): two lamps per head flash alternately, so each has its own material
for side in ("L", "R"):
    reg("IW_Crossing_Lamp%s_On" % side, (1.0, 0.15, 0.08), smooth=0.8, emission=[1.0, 0.12, 0.06])
    reg("IW_Crossing_Lamp%s_Off" % side, (0.22, 0.04, 0.03), smooth=0.8)
# kit: cars (W§5: kei cars and minivans, made-up make, no badges). Body colour = material swap (Prop_Instances.json)
CAR_COLOURS = {"white": (0.88, 0.88, 0.86), "silver": (0.66, 0.67, 0.68), "black": (0.06, 0.06, 0.07),
               "pale_green": (0.66, 0.78, 0.66), "cream": (0.9, 0.85, 0.7), "pale_blue": (0.62, 0.74, 0.84),
               "dark_blue": (0.1, 0.14, 0.3), "pink_beige": (0.86, 0.72, 0.68), "red": (0.6, 0.1, 0.1),
               "grey": (0.4, 0.41, 0.42)}
reg("IW_Car_Body", CAR_COLOURS["white"], smooth=0.7, metal=0.2)
for k, c in CAR_COLOURS.items():
    reg("IW_Car_Body_" + "".join(p.capitalize() for p in k.split("_")), c, smooth=0.7, metal=0.2)
reg("IW_Car_Glass", (0.08, 0.1, 0.11), smooth=0.92, metal=0.3)
reg("IW_Car_Trim", (0.1, 0.1, 0.1), smooth=0.3)
reg("IW_Car_Parts", W, tex("CarParts"), smooth=0.6, pv=(0.6, 0.5, 0.4))
reg("IW_Car_Wheel", (0.6, 0.6, 0.62), smooth=0.6, metal=0.7)
BIKE_COLOURS = [(0.75, 0.75, 0.76), (0.1, 0.1, 0.1), (0.85, 0.85, 0.83), (0.55, 0.1, 0.12), (0.2, 0.3, 0.5), (0.6, 0.55, 0.4)]
reg("IW_Bike_Frame", BIKE_COLOURS[0], smooth=0.6, metal=0.4)
for i, c in enumerate(BIKE_COLOURS):
    reg("IW_Bike_Frame_%d" % i, c, smooth=0.6, metal=0.4)


def car_body_mat(colour):
    return "IW_Car_Body_" + "".join(p.capitalize() for p in colour.split("_")) if colour in CAR_COLOURS else "IW_Car_Body"


def write_registry(used):
    """Write Tools/world/materials/streets.json with the used materials (sorted, `_pv` stripped)."""
    out = {}
    for n in sorted(set(used) | set(REG)):
        if n not in REG:
            raise KeyError("material %s used but not in the streets registry" % n)
        out[n] = {k: v for k, v in REG[n].items() if not k.startswith("_")}
    p = os.path.join(wlib.MAT_DIR, "streets.json")
    os.makedirs(wlib.MAT_DIR, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, sort_keys=True, ensure_ascii=False)
        f.write("\n")
    return p, len(out)


def bl_mat(name):
    """Blender material for `name` with the registry preview colour (Workbench MATERIAL mode)."""
    r = REG[name]
    return wlib.mat(name, tuple(r["_pv"]), tuple(r["emission"]) if r["emission"] else None)


# ------------------------------------------------------------------------------------------------ mesh builder
class MB:
    """Thin bmesh wrapper: faces get a material by name and UVs (explicit, or metric planar by face normal)."""

    def __init__(self):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.verify()
        self.mats = []

    def mi(self, name):
        if name not in self.mats:
            self.mats.append(name)
        return self.mats.index(name)

    def v(self, p):
        return self.bm.verts.new(p)

    def face(self, pts, mat, uvs=None, smooth=False, verts=None):
        vs = verts if verts is not None else [self.bm.verts.new(p) for p in pts]
        try:
            f = self.bm.faces.new(vs)
        except ValueError:
            return None
        f.material_index = self.mi(mat)
        f.smooth = smooth
        if uvs is None:
            f.normal_update()
            n = f.normal
            ax = max(range(3), key=lambda i: abs(n[i]))
            for l in f.loops:
                co = l.vert.co
                if ax == 2:
                    u, w = co.x, co.y
                elif ax == 0:
                    u, w = co.y * (1 if n.x > 0 else -1), co.z
                else:
                    u, w = co.x * (-1 if n.y > 0 else 1), co.z
                l[self.uv].uv = (u, w)
        else:
            for l, uv in zip(f.loops, uvs):
                l[self.uv].uv = uv
        return f

    def quad2(self, p0, p1, p2, p3, mat, uvs=None, two_sided=False):
        """Quad p0-p1-p2-p3 (counter-clockwise seen from the front). two_sided adds the reversed face."""
        f = self.face([p0, p1, p2, p3], mat, uvs)
        if two_sided:
            self.face([p3, p2, p1, p0], mat, list(reversed(uvs)) if uvs else None)
        return f

    def box(self, center, size, mat, rot_z=0.0, top=True, bottom=False, mats=None):
        """Box at center (x, y, z of the centre), size (sx, sy, sz), rotated about Z. mats: dict face->mat
        ('top','bottom','front'(-Y),'back'(+Y),'left'(-X),'right'(+X))."""
        cx, cy, cz = center
        sx, sy, sz = size[0] / 2, size[1] / 2, size[2] / 2
        c, s = math.cos(rot_z), math.sin(rot_z)

        def P(x, y, z):
            return (cx + x * c - y * s, cy + x * s + y * c, cz + z)
        V = {k: P(*k) for k in [(a, b, d) for a in (-sx, sx) for b in (-sy, sy) for d in (-sz, sz)]}
        mats = mats or {}
        fs = {
            "front": [(-sx, -sy, -sz), (sx, -sy, -sz), (sx, -sy, sz), (-sx, -sy, sz)],
            "back": [(sx, sy, -sz), (-sx, sy, -sz), (-sx, sy, sz), (sx, sy, sz)],
            "left": [(-sx, sy, -sz), (-sx, -sy, -sz), (-sx, -sy, sz), (-sx, sy, sz)],
            "right": [(sx, -sy, -sz), (sx, sy, -sz), (sx, sy, sz), (sx, -sy, sz)],
            "top": [(-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)],
            "bottom": [(-sx, sy, -sz), (sx, sy, -sz), (sx, -sy, -sz), (-sx, -sy, -sz)],
        }
        out = []
        for k, corners in fs.items():
            if k == "top" and not top or k == "bottom" and not bottom:
                continue
            m = mats.get(k, mat)
            if m is None:
                continue
            uvs = None
            if isinstance(m, tuple):  # (material, explicit uv list)
                m, uvs = m
            out.append(self.face([V[q] for q in corners], m, uvs))
        return out

    def cyl(self, p0, p1, r0, sides, mat, r1=None, cap0=False, cap1=True, smooth=True, cap_mat=None, rot=0.0):
        """Cylinder / frustum from p0 to p1 (any direction). UV: u = arc length (m), v = distance along the axis."""
        r1 = r0 if r1 is None else r1
        a, b = Vector(p0), Vector(p1)
        ax = b - a
        L = ax.length
        if L < 1e-6:
            return
        ax.normalize()
        ref = Vector((0, 0, 1)) if abs(ax.z) < 0.9 else Vector((1, 0, 0))
        u = ax.cross(ref).normalized()
        w = ax.cross(u).normalized()
        ring0, ring1 = [], []
        for i in range(sides + 1):
            t = 2 * math.pi * i / sides + rot
            d = u * math.cos(t) + w * math.sin(t)
            ring0.append(self.v(a + d * r0) if i < sides else ring0[0])
            ring1.append(self.v(b + d * r1) if i < sides else ring1[0])
        circ = 2 * math.pi * max(r0, r1)
        for i in range(sides):
            f = self.face(None, mat, [(circ * i / sides, 0), (circ * (i + 1) / sides, 0), (circ * (i + 1) / sides, L),
                                      (circ * i / sides, L)], smooth=smooth,
                          verts=[ring0[i], ring0[i + 1], ring1[i + 1], ring1[i]])
        if cap1 and r1 > 0:
            self.face(None, cap_mat or mat, [(0.5 + 0.5 * math.cos(2 * math.pi * i / sides), 0.5 + 0.5 * math.sin(2 * math.pi * i / sides))
                                            for i in range(sides)], verts=ring1[:sides])
        if cap0 and r0 > 0:
            self.face(None, cap_mat or mat, None, verts=list(reversed(ring0[:sides])))

    def tube(self, pts, r, sides, mat, smooth=True, closed_ends=False):
        """Tube along a 3D polyline (parallel-transport frames). UV: u around (m), v along (m)."""
        pts = [Vector(p) for p in pts]
        if len(pts) < 2:
            return
        tang = []
        for i in range(len(pts)):
            a = pts[max(0, i - 1)]
            b = pts[min(len(pts) - 1, i + 1)]
            tang.append((b - a).normalized())
        ref = Vector((0, 0, 1)) if abs(tang[0].z) < 0.9 else Vector((1, 0, 0))
        n = tang[0].cross(ref).normalized()
        rings = []
        s = 0.0
        vs_along = []
        for i, p in enumerate(pts):
            if i > 0:
                s += (pts[i] - pts[i - 1]).length
                # parallel transport
                n = (n - tang[i] * n.dot(tang[i])).normalized()
            b = tang[i].cross(n).normalized()
            ring = [self.v(p + (n * math.cos(2 * math.pi * k / sides) + b * math.sin(2 * math.pi * k / sides)) * r)
                    for k in range(sides)]
            rings.append(ring)
            vs_along.append(s)
        circ = 2 * math.pi * r
        for i in range(len(pts) - 1):
            for k in range(sides):
                k2 = (k + 1) % sides
                self.face(None, mat, [(circ * k / sides, vs_along[i]), (circ * (k + 1) / sides, vs_along[i]),
                                      (circ * (k + 1) / sides, vs_along[i + 1]), (circ * k / sides, vs_along[i + 1])],
                          smooth=smooth, verts=[rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]])
        if closed_ends:
            self.face(None, mat, None, verts=list(reversed(rings[0])))
            self.face(None, mat, None, verts=rings[-1])

    def disc(self, center, normal, r, sides, mat, up=(0, 0, 1), uv_full=True, depth=0.0, rim_mat=None, rot=0.0, cell=(0, 0, 1, 1)):
        """Flat disc facing `normal`; UV `cell` (u0, v0, u1, v1) across the disc (texture upright along `up`). depth>0 adds a rim behind."""
        c, nrm = Vector(center), Vector(normal).normalized()
        upv = Vector(up)
        x = upv.cross(nrm)
        if x.length < 1e-6:
            x = Vector((1, 0, 0))
        x.normalize()
        y = nrm.cross(x).normalized()
        # x = texture right, y = texture up (seen from the front)
        x = -x if (x.cross(y)).dot(nrm) < 0 else x
        ring = []
        uvs = []
        for i in range(sides):
            t = 2 * math.pi * i / sides + rot
            ring.append(c + (x * math.cos(t) + y * math.sin(t)) * r)
            uvs.append((cell[0] + (cell[2] - cell[0]) * (0.5 + 0.495 * math.cos(t)), cell[1] + (cell[3] - cell[1]) * (0.5 + 0.495 * math.sin(t))) if cell != (0, 0, 1, 1)
                       else (0.5 + 0.5 * math.cos(t), 0.5 + 0.5 * math.sin(t)))
        self.face(ring, mat, uvs)
        if depth > 0:
            back = [p - nrm * depth for p in ring]
            self.face(list(reversed(back)), rim_mat or mat, None)
            for i in range(sides):
                j = (i + 1) % sides
                self.face([back[i], back[j], ring[j], ring[i]], rim_mat or mat, None)

    def panel(self, center, right, up, w, h, mat, depth=0.0, back_mat=None, edge_mat=None, uv=(0, 0, 1, 1)):
        """Rectangular sign panel centred at `center`, front facing right x up, UV rect uv=(u0,v0,u1,v1)."""
        c, R, U = Vector(center), Vector(right).normalized(), Vector(up).normalized()
        n = R.cross(U).normalized()
        hw, hh = w / 2, h / 2
        p = [c - R * hw - U * hh, c + R * hw - U * hh, c + R * hw + U * hh, c - R * hw + U * hh]
        u0, v0, u1, v1 = uv
        self.face(p, mat, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
        if depth > 0:
            b = [q - n * depth for q in p]
            self.face([b[1], b[0], b[3], b[2]], back_mat or "IW_Sign_Back", None)
            em = edge_mat or back_mat or "IW_Sign_Back"
            for i in range(4):
                j = (i + 1) % 4
                self.face([b[i], b[j], p[j], p[i]], em, None)
        elif back_mat:
            self.face([p[1], p[0], p[3], p[2]], back_mat, None)

    def lathe(self, base, prof, sides, mat, axis=(0, 0, 1), smooth=True, cap_top=True, cap_bottom=False, rot=0.0, mats=None):
        """U1: surface of revolution around `axis` from `base`; prof = [(radius, height), ...] bottom to top (insulators,
        transformer lids, bushings, closures). mats[i] = material of the band between prof[i] and prof[i+1]."""
        a = Vector(base)
        ax = Vector(axis).normalized()
        ref = Vector((0, 0, 1)) if abs(ax.z) < 0.9 else Vector((1, 0, 0))
        u = ax.cross(ref).normalized()
        w = ax.cross(u).normalized()
        rings = []
        for r, h in prof:
            c = a + ax * h
            rings.append([self.v(c + (u * math.cos(2 * math.pi * i / sides + rot) + w * math.sin(2 * math.pi * i / sides + rot)) * max(r, 1e-4))
                          for i in range(sides)])
        circ = 2 * math.pi * max(r for r, h in prof)
        for k in range(len(prof) - 1):
            mt = mats[k] if mats else mat
            if mt is None:
                continue
            h0, h1 = prof[k][1], prof[k + 1][1]
            for i in range(sides):
                j = (i + 1) % sides
                u0, u1 = circ * i / sides, circ * (i + 1) / sides
                self.face(None, mt, [(u0, h0), (u1, h0), (u1, h1), (u0, h1)], smooth=smooth,
                          verts=[rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]])
        if cap_top and prof[-1][0] > 1e-3:
            self.face(None, mat, None, verts=rings[-1])
        if cap_bottom and prof[0][0] > 1e-3:
            self.face(None, mat, None, verts=list(reversed(rings[0])))

    def sweep(self, fa, fb, prof, mats, caps=(True, True), cap_mat=None, smooth=False):
        """U1: extrude a closed profile prof = [(o, z), ...] (o along the frame's left normal, z up, relative to the frame origin)
        from frame fa to frame fb; frame = (origin (x, y, z), left normal (x, y)). Orientation is fixed automatically (outward faces).
        mats[i] = material of the side between prof[i] and prof[i+1] (None = no face); caps = end faces (cap_mat or mats[0])."""
        n = len(prof)
        area = sum(prof[i][0] * prof[(i + 1) % n][1] - prof[(i + 1) % n][0] * prof[i][1] for i in range(n))
        if area < 0:
            prof = prof[::-1]
            mats = [mats[(n - 2 - j) % n] for j in range(n)]

        def ring(fr):
            o, nl = Vector(fr[0]), fr[1]
            return [self.v((o.x + nl[0] * q, o.y + nl[1] * q, o.z + z)) for q, z in prof]
        A, B = ring(fa), ring(fb)
        for i in range(n):
            j = (i + 1) % n
            if mats[i] is None:
                continue
            self.face(None, mats[i], None, smooth=smooth, verts=[A[i], A[j], B[j], B[i]])
        if caps[0]:
            self.face(None, cap_mat or mats[0], None, verts=list(reversed(A)))
        if caps[1]:
            self.face(None, cap_mat or mats[0], None, verts=B)

    def faces_up(self):
        """Flip every face whose normal points down (integration fix 2026-12-08): flat ground chunks (roads, markings, lots) are seen
        from above only; a polygon given clockwise (e.g. a clockwise lot outline, a polyline drawn backwards) faced down and was
        culled by Unity's Standard shader. Returns the number flipped."""
        n = 0
        for f in self.bm.faces:
            f.normal_update()
            if f.normal.z < -0.5:
                f.normal_flip()
                n += 1
        return n

    def to_object(self, name, collection=None, triangulate=True):
        if triangulate:
            bmesh.ops.triangulate(self.bm, faces=self.bm.faces[:], quad_method="BEAUTY", ngon_method="BEAUTY")
        for n in self.mats:
            bl_mat(n)
        ob = wlib.new_object(name, self.bm, self.mats, collection)
        self.bm = None
        return ob


# ------------------------------------------------------------------------------------------------ U1 round 2: bevelled solids for kit
def loft_rings(m, rings, mat, cap0=True, cap1=True, smooth=False, mats=None, cap_mat=None):
    """Skin consecutive closed rings (lists of 3D points of equal length, counter-clockwise seen from the cap1 side); end caps optional."""
    vs = [[m.v(Vector(q)) for q in r] for r in rings]
    n = len(rings[0])
    for k in range(len(vs) - 1):
        mt = mats[k] if mats else mat
        if mt is None:
            continue
        for i in range(n):
            j = (i + 1) % n
            m.face(None, mt, None, smooth=smooth, verts=[vs[k][i], vs[k][j], vs[k + 1][j], vs[k + 1][i]])
    if cap0:
        m.face(None, cap_mat or mat, None, verts=list(reversed(vs[0])))
    if cap1:
        m.face(None, cap_mat or mat, None, verts=vs[-1])


def bev_box(m, center, size, mat, bev=0.01, rot_z=0.0, top=True, bottom=False, bev_bottom=False, mats=None):
    """Box with chamfered vertical edges and a chamfered top edge (and bottom edge if bev_bottom): 16 sides + caps. center = (x, y, z of
    the middle). mats = per-band materials (bottom bevel, sides, top bevel)."""
    cx, cy, cz = center
    hx, hy, hz = size[0] / 2, size[1] / 2, size[2] / 2
    c, s = math.cos(rot_z), math.sin(rot_z)

    def ring(ins, z):
        x0, x1, y0, y1 = -hx + ins, hx - ins, -hy + ins, hy - ins
        b = bev
        pts = [(x0 + b, y0), (x1 - b, y0), (x1, y0 + b), (x1, y1 - b), (x1 - b, y1), (x0 + b, y1), (x0, y1 - b), (x0, y0 + b)]
        return [(cx + x * c - y * s, cy + x * s + y * c, cz + z) for x, y in pts]
    rings, bands = [], []
    if bev_bottom:
        rings += [ring(bev, -hz), ring(0, -hz + bev)]
        bands.append("bb")
    else:
        rings.append(ring(0, -hz))
    rings += [ring(0, hz - bev), ring(bev, hz)]
    bands += ["side", "tb"]
    mm = None
    if mats:
        mm = [mats.get(b, mat) for b in bands]
    loft_rings(m, rings, mat, cap0=bottom, cap1=top, mats=mm, cap_mat=None)
    return rings


# ------------------------------------------------------------------------------------------------ 2D polyline maths
def v2(a):
    return Vector((a[0], a[1]))


def seg_len(pts):
    return sum((v2(pts[i + 1]) - v2(pts[i])).length for i in range(len(pts) - 1))


def sample_polyline(pts, step):
    """Samples along a 2D polyline keeping every vertex: list of (pos Vector2, left normal Vector2 mitred, s)."""
    P = [v2(p) for p in pts]
    out = []
    s0 = 0.0
    for i in range(len(P) - 1):
        a, b = P[i], P[i + 1]
        L = (b - a).length
        if L < 1e-6:
            continue
        n = max(1, int(math.ceil(L / step)))
        for k in range(n):
            out.append([a + (b - a) * (k / n), None, s0 + L * k / n, i])
        s0 += L
    out.append([P[-1], None, s0, len(P) - 2])
    # normals: mitred at vertices
    segs = []
    for i in range(len(P) - 1):
        d = (P[i + 1] - P[i])
        segs.append(d.normalized() if d.length > 1e-6 else Vector((1, 0)))
    for smp in out:
        pos, _, s, i = smp
        i = max(0, min(len(segs) - 1, i))
        d = segs[i]
        nl = Vector((-d.y, d.x))
        # at an interior vertex: mitre
        if (pos - P[i]).length < 1e-6 and i > 0:
            d0 = segs[i - 1]
            n0 = Vector((-d0.y, d0.x))
            m = (n0 + nl)
            if m.length > 1e-6:
                m.normalize()
                cosh = max(0.5, m.dot(nl))
                nl = m / cosh
        elif (pos - P[i + 1]).length < 1e-6 and i + 1 < len(segs):
            d1 = segs[i + 1]
            n1 = Vector((-d1.y, d1.x))
            m = (n1 + nl)
            if m.length > 1e-6:
                m.normalize()
                cosh = max(0.5, m.dot(nl))
                nl = m / cosh
        smp[1] = nl
    # drop duplicates
    res = []
    for smp in out:
        if res and (smp[0] - res[-1][0]).length < 1e-4:
            res[-1][1] = smp[1]
            continue
        res.append(smp)
    return [(p, n, s) for p, n, s, _ in res]


class PathS:
    """U1: arc-length lookup on sample_polyline() samples: frame(s, off) -> (point2, left normal2) by linear interpolation."""

    def __init__(self, smps):
        self.smps = smps
        self.ss = [q[2] for q in smps]
        self.L = self.ss[-1]

    def frame(self, s):
        import bisect
        s = max(0.0, min(self.L, s))
        i = max(1, min(len(self.ss) - 1, bisect.bisect_left(self.ss, s)))
        a, b = self.smps[i - 1], self.smps[i]
        t = 0.0 if b[2] - a[2] < 1e-9 else (s - a[2]) / (b[2] - a[2])
        p = a[0].lerp(b[0], t)
        nl = a[1].lerp(b[1], t)
        return p, nl

    def at(self, s, off):
        p, nl = self.frame(s)
        return p + nl * off

    def tangent(self, s):
        a, b = self.at(max(0.0, s - 0.05), 0.0), self.at(min(self.L, s + 0.05), 0.0)
        d = b - a
        return d.normalized() if d.length > 1e-9 else Vector((1, 0))


def dist_to_polyline(p, pts):
    p = v2(p)
    best = 1e18
    for i in range(len(pts) - 1):
        a, b = v2(pts[i]), v2(pts[i + 1])
        ab = b - a
        L2 = ab.length_squared
        t = 0.0 if L2 < 1e-12 else max(0.0, min(1.0, (p - a).dot(ab) / L2))
        d = (p - (a + ab * t)).length
        if d < best:
            best = d
    return best


def heading_dir(facing):
    """Compass bearing -> unit 2D direction in the (east, north) plane."""
    f = math.radians(facing)
    return Vector((math.sin(f), math.cos(f)))


def runs(flags):
    """Indices of consecutive True runs: [(i0, i1)], inclusive, length >= 2."""
    out, start = [], None
    for i, f in enumerate(flags + [False]):
        if f and start is None:
            start = i
        elif not f and start is not None:
            if i - 1 > start:
                out.append((start, i - 1))
            start = None
    return out


def export(objs, path):
    wlib.export_fbx(path, objs)
    return wlib.tri_count(objs)


def clear_objects():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.meshes):
        bpy.data.meshes.remove(m)
