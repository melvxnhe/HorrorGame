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
import shop_rooms  # noqa: E402
import backdrop_kit  # noqa: E402
import entrances  # noqa: E402
import window_rims  # noqa: E402
import bpy  # noqa: E402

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
STORE_LIGHT = (0.77, 0.76, 0.71)     # mean of the old emission picture of the store front


def M(name, color, albedo=None, normal=None, smooth=0.1, metal=0.0, emission=None, emissionTex=None, tiling=(1, 1),
      cutout=False, night=False, note="", transparent=None, extra=None):
    MATERIALS[name] = {"color": [round(c, 4) for c in color], "albedo": albedo, "normal": normal, "smoothness": smooth,
                       "metallic": metal, "emission": list(emission) if emission else None, "emissionTex": emissionTex,
                       "tiling": [round(t, 6) for t in tiling], "cutout": cutout, "night_only_emission": night,
                       "note": note}
    if transparent is not None:   # U1: Standard Transparent mode (CREATOR_RULES), alpha = texture alpha x transparent
        MATERIALS[name]["transparent"] = transparent
    if extra:   # own shader and its values (IwMaterialBuilder: shader, props, keywords)
        MATERIALS[name].update(extra)


# walls (W§4: mortar beige/grey, ribbed siding, galvalume, brick tile, mosaic, white panel, dark timber)
M("IW_Bldg_MortarBeige", (0.90, 0.82, 0.68), T("Mortar"), T("Mortar", "Normal"), 0.08, tiling=(0.25, 0.25))
M("IW_Bldg_MortarGrey", (0.74, 0.74, 0.72), T("Mortar"), T("Mortar", "Normal"), 0.08, tiling=(0.25, 0.25))
M("IW_Bldg_PlasterWhite", (0.95, 0.94, 0.91), T("Mortar"), T("Mortar", "Normal"), 0.1, tiling=(0.25, 0.25))
M("IW_Bldg_ConcreteWhite", (0.88, 0.88, 0.86), T("Mortar"), T("Mortar", "Normal"), 0.08, tiling=(0.25, 0.25))
M("IW_Bldg_WhitePanel", (0.95, 0.95, 0.94), T("Panel"), T("Panel", "Normal"), 0.2, tiling=(0.25, 0.25))
M("IW_Bldg_SidingMetal", (0.84, 0.85, 0.86), T("Siding"), T("Siding", "Normal"), 0.35, 0.2, tiling=(0.5, 0.5))
# U2 round 2 (review buildings S2): dark coated galvalume less near-black: tint 0.30-0.33 -> 0.33-0.36 (albedo 0.267 -> 0.294,
# +10 %; small share of the walls: back-land B / J only) and metallic 0.4 -> 0.15 (the Standard shader took 40 % off its diffuse)
M("IW_Bldg_Galvalume", (0.33, 0.34, 0.36), T("Siding"), T("Siding", "Normal"), 0.4, 0.15, tiling=(0.5, 0.5))
# U2 round 2 (review buildings S1, J variety): tinted corrugated siding of back-land workshops / stores (light to mid)
M("IW_Bldg_SidingCream", (0.86, 0.80, 0.66), T("Siding"), T("Siding", "Normal"), 0.35, 0.15, tiling=(0.5, 0.5))
M("IW_Bldg_SidingBlue", (0.62, 0.69, 0.75), T("Siding"), T("Siding", "Normal"), 0.35, 0.15, tiling=(0.5, 0.5))
M("IW_Bldg_SidingGreen", (0.64, 0.71, 0.63), T("Siding"), T("Siding", "Normal"), 0.35, 0.15, tiling=(0.5, 0.5))
M("IW_Bldg_Plywood", (0.66, 0.55, 0.40), None, None, 0.15, 0.0, note="U2 r2: open-front workshop inside walls")
M("IW_Bldg_BrickTile", (0.82, 0.70, 0.64), T("BrickTile"), T("BrickTile", "Normal"), 0.15, tiling=(0.5, 0.5),
  note="brown brick tile (W§3.2, W§3.6)")
M("IW_Bldg_BrickRed", (1.0, 0.86, 0.82), T("BrickTile"), T("BrickTile", "Normal"), 0.15, tiling=(0.5, 0.5),
  note="red-brick tile ground floor of the P2 clinic (W§3.3)")
M("IW_Bldg_MosaicWhite", (0.95, 0.94, 0.92), T("Mosaic"), T("Mosaic", "Normal"), 0.3, tiling=(1, 1))
M("IW_Bldg_TimberDark", (1, 1, 1), T("Timber"), T("Timber", "Normal"), 0.15, tiling=(0.5, 0.5))
M("IW_Bldg_Louvre", (1, 1, 1), T("Louvre"), T("Louvre", "Normal"), 0.15, tiling=(0.5, 0.5),
  note="dark timber-look louvres of museum and hall (W§3.6)")
M("IW_Bldg_Concrete", (0.92, 0.92, 0.90), T("Concrete"), None, 0.05, tiling=(0.25, 0.25))
M("IW_Bldg_Base", (0.62, 0.62, 0.60), T("Mortar"), T("Mortar", "Normal"), 0.05, tiling=(0.25, 0.25),
  note="foundation band; P3: smooth cement mortar (the rough concrete picture was a speckled dark band at the feet of the houses)")
# P3: ceramic siding (yogyo-kei) of the ground floors, three colours of one off-white brick bond, about as bright as the mortar it replaces
M("IW_Bldg_SidingBrickCream", (0.93, 0.84, 0.70), T("SidingBrick"), T("SidingBrick", "Normal"), 0.18, tiling=(1 / 1.82, 1 / 1.82))
M("IW_Bldg_SidingBrickGrey", (0.72, 0.73, 0.73), T("SidingBrick"), T("SidingBrick", "Normal"), 0.18, tiling=(1 / 1.82, 1 / 1.82))
M("IW_Bldg_SidingBrickBrown", (0.66, 0.50, 0.40), T("SidingBrick"), T("SidingBrick", "Normal"), 0.18, tiling=(1 / 1.82, 1 / 1.82))
M("IW_Bldg_ConcretePad", (0.80, 0.80, 0.78), T("Concrete"), None, 0.05, tiling=(0.25, 0.25), note="parking pads")
M("IW_Bldg_Stone", (0.66, 0.64, 0.60), T("Concrete"), None, 0.1, tiling=(0.25, 0.25))
M("IW_Bldg_BlockWall", (1, 1, 1), T("Block"), T("Block", "Normal"), 0.05, tiling=(0.5, 0.5),
  note="concrete-block front walls 390 x 190 mm (W§5)")
# U1 round 2 (R§2.3, R§2.5): front-yard block walls at the streets owner's numbers, gate piers, entrance items, carports, pads
M("IW_Bldg_BlockMortar", (0.34, 0.34, 0.32), None, None, 0.05, note="recessed mortar joints (block walls, pad cut joints)")
M("IW_Bldg_WallCap", (0.84, 0.84, 0.82), T("Concrete"), None, 0.08, tiling=(0.25, 0.25),
  note="block wall footing, capping (kasagi) and pier caps")
M("IW_Bldg_BlockPierced", (1, 1, 1), T("BlockPierced"), None, 0.05, cutout=True,
  note="decorative pierced block row, UV u = s / 1.6 m, v = 0..1 over the 0.2 m course")
M("IW_Bldg_ContactShadow", (0, 0, 0), T("ContactShadow"), None, 0.0, transparent=1.0,
  note="wall-foot contact shadow decal (chunk object *_decal: no collider)")
M("IW_Bldg_OilStain", (0, 0, 0), T("OilStain"), None, 0.2, transparent=1.0, note="oil stain on parking pads (decal)")
M("IW_Bldg_Mailbox", (0.24, 0.22, 0.20), None, None, 0.45, 0.5, note="post / pier mailbox, dark bronze")
M("IW_Bldg_Nameplate", (0.80, 0.78, 0.72), None, None, 0.35, note="BLANK nameplate (no 表札 text, W§5a)")
M("IW_Bldg_Polycarbonate", (0.50, 0.42, 0.30), None, None, 0.8, transparent=0.45, note="carport roof, bronze polycarbonate")
M("IW_Bldg_LampFrost", (0.90, 0.89, 0.84), None, None, 0.5, note="gate lamp globe (unlit)")
# U2 fill pass (Tools/world/fill/PLAN.md "buildings"): backs, balconies, summer facade fill, porch lamps, type J; mid-to-light albedo
M("IW_Bldg_PorchLamp", (0.92, 0.90, 0.84), None, None, 0.5, emission=(0.95, 0.72, 0.42), night=True,
  note="entrance / porch / gate / back-door lamp (門灯), lit only in the night scene (night_only_emission)")
M("IW_Bldg_Sudare", (1, 1, 1), T("Sudare"), None, 0.1, tiling=(1, 1), note="sudare bamboo blind, UV in metres (1 m per tile)")
M("IW_Bldg_PotTerracotta", (0.66, 0.43, 0.30), None, None, 0.2, note="plant pot, terracotta")
M("IW_Bldg_PotWhite", (0.80, 0.79, 0.76), None, None, 0.3, note="plant pot / planter, white plastic")
M("IW_Bldg_PlantLeaf", (0.40, 0.55, 0.28), None, None, 0.15, note="potted plant foliage (low-poly blob)")
M("IW_Bldg_PlantLeafDark", (0.30, 0.44, 0.24), None, None, 0.15)
M("IW_Bldg_ClothWhite", (0.82, 0.82, 0.80), None, None, 0.05, note="laundry: towels, shirts (light colours)")
M("IW_Bldg_ClothBlue", (0.62, 0.72, 0.84), None, None, 0.05)
M("IW_Bldg_ClothPink", (0.86, 0.70, 0.72), None, None, 0.05)
M("IW_Bldg_ClothYellow", (0.92, 0.86, 0.60), None, None, 0.05)
M("IW_Bldg_ClothGrey", (0.66, 0.67, 0.68), None, None, 0.05)
for q in ("White", "Blue", "Pink", "Yellow", "Grey"):     # the same colours for cloth that does not hang on a line (umbrellas, petals, the far backdrop): part of IW_Bldg_Parts
    M("IW_Bldg_Fabric" + q, MATERIALS["IW_Bldg_Cloth" + q]["color"][:3], None, None, 0.05)
M("IW_Bldg_DishWhite", (0.80, 0.80, 0.78), None, None, 0.4, note="BS satellite dish")
M("IW_Bldg_SolarCollector", (0.30, 0.34, 0.40), None, None, 0.75, 0.2, note="solar water heater collector glazing (太陽熱温水器)")
M("IW_Bldg_DrumBlue", (0.36, 0.48, 0.62), None, None, 0.35, 0.3, note="steel drum / clutter of the back-land workshops")
M("IW_Bldg_Crate", (0.80, 0.62, 0.30), None, None, 0.2, note="plastic crates (yellow-orange)")
M("IW_Bldg_Pallet", (0.66, 0.56, 0.42), None, None, 0.05, note="wooden pallets, ladders")
M("IW_Bldg_WhiteMetal", (0.97, 0.97, 0.97), T("WhiteMetal"), T("WhiteMetal", "Normal"), 0.35, 0.1, tiling=(0.25, 0.25))
M("IW_Bldg_Earth", (1, 1, 1), T("Earth"), None, 0.02, tiling=(0.25, 0.25), note="bell tower earth platform (W§3.7)")
# roofs (W§4 A/B, W§3.6 G, W§3.7)
M("IW_Roof_TileGrey", (0.66, 0.67, 0.68), T("RoofTile"), T("RoofTile", "Normal"), 0.25, tiling=(0.5, 0.5))
M("IW_Roof_TileDark", (0.40, 0.41, 0.43), T("RoofTile"), T("RoofTile", "Normal"), 0.25, tiling=(0.5, 0.5))
M("IW_Roof_TileBlue", (0.32, 0.44, 0.66), T("RoofTile"), T("RoofTile", "Normal"), 0.6, tiling=(0.5, 0.5),
  note="blue glazed tile (W§3.5)")
M("IW_Roof_MetalDark", (0.26, 0.27, 0.28), T("RoofSeam"), T("RoofSeam", "Normal"), 0.45, 0.5, tiling=(0.5, 0.5))
M("IW_Roof_Galvalume", (0.40, 0.41, 0.43), T("RoofSeam"), T("RoofSeam", "Normal"), 0.45, 0.5, tiling=(0.5, 0.5))
M("IW_Roof_MetalRed", (0.52, 0.30, 0.24), T("RoofSeam"), T("RoofSeam", "Normal"), 0.4, 0.35, tiling=(0.5, 0.5))   # U2 r2: J roofs
M("IW_Roof_MetalBlue", (0.34, 0.44, 0.54), T("RoofSeam"), T("RoofSeam", "Normal"), 0.4, 0.35, tiling=(0.5, 0.5))
M("IW_Roof_Flat", (0.85, 0.85, 0.84), T("FlatRoof"), None, 0.05, tiling=(0.125, 0.125))
# U1 (R§2.2): slate / colonial roofs (same tint and texture mean as the tile roofs they replace), eave box and rainwater parts
M("IW_Roof_SlateGrey", (0.66, 0.67, 0.68), T("RoofSlate"), T("RoofSlate", "Normal"), 0.3, tiling=(0.5, 0.5),
  note="slate (colonial) roof, 182 mm courses; U1 roofing by era")
M("IW_Roof_SlateDark", (0.40, 0.41, 0.43), T("RoofSlate"), T("RoofSlate", "Normal"), 0.3, tiling=(0.5, 0.5))
M("IW_Bldg_Fascia", (0.86, 0.85, 0.82), None, None, 0.3, note="painted fascia / barge boards (hana-kakushi, hafu)")
M("IW_Bldg_FasciaBrown", (0.36, 0.29, 0.23), None, None, 0.3)
M("IW_Bldg_Soffit", (0.78, 0.78, 0.76), None, None, 0.1, note="eave soffit board (noki-ten)")
M("IW_Bldg_PipeIvory", (0.86, 0.83, 0.74), None, None, 0.3, note="gutters / downpipes / AC pipe ducts, ivory")
M("IW_Bldg_PipeBrown", (0.36, 0.29, 0.23), None, None, 0.3, note="gutters / downpipes, brown")
# details
M("IW_Bldg_AluFrame", (0.74, 0.75, 0.74), None, None, 0.45, 0.6)
M("IW_Bldg_SteelDark", (0.07, 0.07, 0.075), None, None, 0.3, 0.3)
M("IW_Bldg_SteelGrey", (0.58, 0.59, 0.59), None, None, 0.3, 0.3)
M("IW_Bldg_SteelBrown", (0.36, 0.29, 0.23), None, None, 0.3, 0.3)
M("IW_Bldg_PipeGrey", (0.70, 0.69, 0.65), None, None, 0.25)
M("IW_Bldg_Amado", (0.82, 0.82, 0.80), T("Amado"), T("Amado", "Normal"), 0.3, 0.3, note="closed rain shutters")
M("IW_Bldg_AmadoBrown", (0.60, 0.50, 0.42), T("Amado"), T("Amado", "Normal"), 0.3, 0.3)
M("IW_Bldg_Shutter", (0.80, 0.81, 0.82), T("Shutter"), T("Shutter", "Normal"), 0.35, 0.35, note="roll-up steel shutters (W§4 C)")
M("IW_Bldg_ShutterPaint", (0.96, 0.96, 0.96), T("ShopShutters"), T("ShopShutters", "Normal"), 0.28, 0.0,
  note="closed shops: grey, rusty, cream, green and dented roller shutters (cells of textures/shop_textures.py)")
M("IW_Bldg_WallMarks", (1, 1, 1), T("WallMarks"), None, 0.08, transparent=1.0, extra={"shader": "Iwatsuki/WallMark"},
  note="ST-13: worn painted signs, repairs, rust and soot runs, ivy on blank side walls (decals 10 mm off the wall); own shader so that they lie in the shade (FR-755)")
M("IW_Bldg_Rail", (0.85, 0.85, 0.85), T("Rail"), None, 0.4, 0.5, cutout=True)
M("IW_Bldg_Fence", (1, 1, 1), T("Fence"), None, 0.3, 0.3, cutout=True)
M("IW_Bldg_Grille", (0.9, 0.9, 0.9), T("Grille"), None, 0.4, 0.5, cutout=True)
M("IW_Bldg_Lattice", (1, 1, 1), T("Lattice"), None, 0.1, cutout=True, note="machiya lattice (W§4 D)")
M("IW_Bldg_ScaffoldNet", (1, 1, 1), T("ScaffoldNet"), None, 0.05, cutout=True, tiling=(0.5, 0.5))
M("IW_Bldg_Door", (1, 1, 1), T("Door"), None, 0.3, note="4 x 2 door leaves (textures/door_textures.py)")
M("IW_Window_LitDoor", (1, 1, 1), T("Door"), None, 0.3, emission=(0.52, 0.49, 0.44), emissionTex=T("Door", "Emission"),
  note="P3: the hall light is on behind the frosted glass, evening only")
M("IW_Window_LitDoor_Night", (1, 1, 1), T("Door"), None, 0.3, note="night state of IW_Window_LitDoor: the hall is dark")
M("IW_Window_LitDoorAll", (1, 1, 1), T("Door"), None, 0.3, emission=(0.52, 0.49, 0.44), emissionTex=T("Door", "Emission"), note="hall light on all night (the name begins like the lit windows, so the day scene puts it out)")
M("IW_Window_LitDoorAll_Night", (1, 1, 1), T("Door"), None, 0.3, emission=(0.27, 0.25, 0.23), emissionTex=T("Door", "Emission"),
  note="night gain is x2.0 instead of x1.3 (rule of FR-20); one lamp instead of two")
M("IW_Bldg_PorchTile", (0.74, 0.54, 0.44), T("PorchTile"), None, 0.25, tiling=(1 / 1.2, 1 / 1.2), note="P3: porch floor and steps, terracotta tile 300 mm")
M("IW_Bldg_PorchTileGrey", (0.76, 0.75, 0.72), T("PorchTile"), None, 0.25, tiling=(1 / 1.2, 1 / 1.2), note="the same tile, stone grey")
M("IW_Bldg_ACBody", (0.85, 0.84, 0.80), None, None, 0.3)
M("IW_Bldg_ACFront", (1, 1, 1), T("ACUnit"), None, 0.3)
M("IW_Bldg_Solar", (1, 1, 1), T("Solar"), None, 0.75, 0.2, tiling=(1.0, 1 / 1.65), note="museum roof solar panels (W§2.1 P10)")
M("IW_Bldg_Parts", (1.0, 1.0, 1.0), T("Parts"), None, 1.0, 1.0, extra={"keywords": ["_METALLICGLOSSMAP"], "props": {"_MetallicGlossMap": T("Parts", "Metal")}},
  note="all plain painted parts (frames, pipes, pots, cloth): one paint per cell, written by write_parts() from the entries of this registry (FR-316)")
M("IW_Bldg_Bronze", (0.30, 0.24, 0.17), None, None, 0.45, 0.8, note="bell (W§3.7)")
M("IW_Bldg_PilotisFloor", (1, 1, 1), T("PilotisFloor"), None, 0.1, note="clinic pilotis floor, bay numbers (W§3.3)")
# windows (W§8 evening = many lit windows, night = "a few lit windows"; review 2026-12-09): of the core windows ~15 % are lit in
# both scenes (LitWarm / LitCool), ~13 % only in the evening (LitWarmEve / LitCoolEve, whose registry entries <name>_Night are dark
# glass: IwNightEmissives swaps <name> -> <name>_Night in the night scene) and ~6 % only at night (LitNight, night_only_emission):
# evening ~28 %, night ~22 %. LI-13 (graphics loop r1): 9 % in both, 20 % only in the evening, 5 % only at night: evening ~29 %, night ~14 %.
M("IW_Window_Dark", (1, 1, 1), T("WinDark"), None, 0.88, note="unlit aluminium sash glass, 2x2 variant atlas")
WARM_WHITE = (0.95, 0.90, 0.80)      # LI-13: colour and brightness of each room are in the emission atlas (textures: WIN_LIT_TINT)
M("IW_Window_LitWarm", (1, 1, 1), T("WinLit"), None, 0.7, emission=WARM_WHITE, emissionTex=T("WinLit", "Emission"),
  note="warm lit window, evening and night (W§8)")
M("IW_Window_LitCool", (0.86, 0.92, 1.0), T("WinLit"), None, 0.7, emission=(0.72, 0.80, 0.88), emissionTex=T("WinLit", "Emission"),
  note="fluorescent-lit office / stair window, evening and night")
M("IW_Window_LitNight", (1, 1, 1), T("WinLit"), None, 0.7, emission=(0.92, 0.85, 0.72), emissionTex=T("WinLit", "Emission"),
  night=True, note="windows that light only in the night scene")
M("IW_Window_LitWarmEve", (1, 1, 1), T("WinLit"), None, 0.7, emission=WARM_WHITE, emissionTex=T("WinLit", "Emission"),
  note="warm lit window in the evening only; its _Night entry is dark glass (people go to bed)")
M("IW_Window_LitWarmEve_Night", (1, 1, 1), T("WinDark"), None, 0.88, note="night state of IW_Window_LitWarmEve: unlit (same UVs)")
M("IW_Window_LitCoolEve", (0.86, 0.92, 1.0), T("WinLit"), None, 0.7, emission=(0.72, 0.80, 0.88), emissionTex=T("WinLit", "Emission"),
  note="fluorescent-lit window in the evening only (offices close)")
M("IW_Window_LitCoolEve_Night", (1, 1, 1), T("WinDark"), None, 0.88, note="night state of IW_Window_LitCoolEve: unlit")
RIM = 0.32      # light of a full-size window on the wall under its frame, as a share of the window's own (window_rims.py, FR-562; 0.55 all round until C5E-4, FR-619)


def rim_look(wall):
    """Wall material -> (name of its picture, colour) for the light of the windows on it; makes the rim's material. Walls with the same picture share one: the
    wall's colour goes into the vertex colours. The name begins like the lit windows, so the day scene puts it out."""
    m = MATERIALS[wall]; picture = os.path.basename(m["albedo"]).replace("Bldg_", "").replace("_Color.png", "") if m["albedo"] else "Plain"
    for night in (0.0, 1.0):
        n = window_rims.MATERIAL + picture + ("_Night" if night else "")
        if n not in MATERIALS:
            M(n, (1, 1, 1), m["albedo"], tiling=m["tiling"], emission=(1, 1, 1), extra={"shader": "Iwatsuki/Window Rim", "props": {"_Strength": RIM, "_Night": night}})
        assert MATERIALS[n]["tiling"] == m["tiling"], (wall, "one rim material per picture and tiling")
    return picture, m["color"]


M("IW_Bldg_ShopGlass", (0.55, 0.55, 0.56), T("ShopFront"), None, 0.85, note="closed shop, interior dim")
M("IW_Bldg_ShopGlassLit", (1, 1, 1), T("ShopFront"), None, 0.8, emission=(0.85, 0.80, 0.68),
  emissionTex=T("ShopFront", "Emission"), note="open shop, lit interior")
M("IW_Bldg_ShopGlassLit_Night", (0.55, 0.55, 0.56), T("ShopFront"), None, 0.85,
  note="night state of IW_Bldg_ShopGlassLit: closed, unlit like IW_Bldg_ShopGlass (lighting tuner 2026-12-09: small shops close in the "
       "evening; W§9 the convenience store is the only bright place at night; the lit shop fronts alone put 20-30 of 255 on Pref Rd 2 night frames)")
# ST-9 (graphics loop r1): fronts with a real room. The pane is clear glass in the evening and a closed shutter at night (<name>_Night); its
# emission is not drawn, it is the light on the pavement (IwWorldBuilder.LightSources finds the names IW_Bldg_ShopGlassLit*).
M("IW_Bldg_ShopRoom", (1, 1, 1), T("ShopGoods"), None, 0.22, note="rooms and goods behind the shop windows, light in the vertex colours",
  extra={"shader": "Iwatsuki/Shop Room", "props": {"_Light": 2.0, "_LampLeft": [0, 0, 0, 1]}})
M("IW_Bldg_ShopRoom_Night", (1, 1, 1), T("ShopGoods"), None, 0.22, note="night: only the lamp that a shop left on",
  extra={"shader": "Iwatsuki/Shop Room", "props": {"_Light": 0.0, "_LampLeft": [0.95, 0.62, 0.34, 1]}})
for _n, _e in {"Doll": (0.52, 0.43, 0.32), "Sweet": (0.50, 0.42, 0.31), "Cool": (0.47, 0.50, 0.49), "Cafe": (0.36, 0.24, 0.13)}.items():
    M(f"IW_Bldg_ShopGlassLit_{_n}", (0.05, 0.055, 0.055), None, None, 0.96, emission=_e, transparent=0.06, note="clear pane before a shop room",
      extra={"shader": "Iwatsuki/Shop Pane"})
    M(f"IW_Bldg_ShopGlassLit_{_n}_Night", (1, 1, 1), T("ShopShutters"), T("ShopShutters", "Normal"), 0.28, 0.0, note="closed: painted roller shutter, blind or curtain")
M("IW_Bldg_ShopGlassLit_Keep", (0.05, 0.055, 0.055), None, None, 0.96, emission=(0.52, 0.43, 0.32), transparent=0.06, extra={"shader": "Iwatsuki/Shop Pane"},
  note="pane of the one shop that leaves a lamp on at night")
M("IW_Bldg_ShopGlassLit_Keep_Night", (0.05, 0.055, 0.055), None, None, 0.96, emission=(0.07, 0.045, 0.024), transparent=0.06, extra={"shader": "Iwatsuki/Shop Pane"})
# P3 (graphics loop r2): the convenience store has a real room too, open and bright in the evening and at night (the brightest place at night, W§8). Its
# pane is clear glass; the emission is not drawn, it is the light on the car park and stays what the mean of the old shelf picture was.
M("IW_Bldg_StoreGlass", (0.05, 0.055, 0.055), None, None, 0.96, emission=STORE_LIGHT, transparent=0.06, extra={"shader": "Iwatsuki/Shop Pane"},
  note="clear pane of the convenience store")
M("IW_Bldg_StoreRoom", (1, 1, 1), T("StoreGoods"), None, 0.30, note="room of the convenience store, light in the vertex colours",
  extra={"shader": "Iwatsuki/Shop Room", "props": {"_Light": 2.0, "_LampLeft": [0, 0, 0, 1]}})
M("IW_Bldg_StoreRoom_Night", (1, 1, 1), T("StoreGoods"), None, 0.30, note="the same light at night (night gain x2.0 instead of x1.3, rule of FR-20)",
  extra={"shader": "Iwatsuki/Shop Room", "props": {"_Light": 1.3, "_LampLeft": [0, 0, 0, 1]}})
M("IW_Bldg_CivicGlass", (0.9, 0.9, 0.95), T("CurtainWall"), None, 0.9, tiling=(1 / 3, 1 / 3))
M("IW_Bldg_CivicGlassLit", (0.9, 0.9, 0.95), T("CurtainWall"), None, 0.9, emission=(0.95, 0.86, 0.70),
  emissionTex=T("CurtainWall", "Emission"), tiling=(1 / 3, 1 / 3), note="lit lobby / café / station concourse")
# signs (W§5a: invented names, Noto CJK baked into the atlas)
M("IW_Bldg_SignBand", (1, 1, 1), T("SignBand"), None, 0.3)
M("IW_Bldg_SignBandLit", (1, 1, 1), T("SignBand"), None, 0.3, emission=(0.80, 0.80, 0.78), emissionTex=T("SignBand", "Emission"),
  note="internally lit sign bands")
M("IW_Bldg_SignBandLit_Night", (1, 1, 1), T("SignBand"), None, 0.3, emission=(0.52, 0.52, 0.507), emissionTex=T("SignBand", "Emission"),
  note="night gain is x2.0 instead of x1.3: same picture on the screen, white grounds do not clip (ST-12, rule of FR-20)")
M("IW_Bldg_SignSpot", (1, 1, 1), T("SignBand"), None, 0.25, emission=(0.50, 0.40, 0.26), emissionTex=T("SignBand"),
  note="ST-12: wooden shop board under two small lamps, evening only (the light is painted: emission = its own picture)")
M("IW_Bldg_SignSpot_Night", (1, 1, 1), T("SignBand"), None, 0.25, note="night: the lamps over the board are off")
M("IW_Bldg_SignVert", (1, 1, 1), T("SignVert"), None, 0.3)
M("IW_Bldg_SignVertLit", (1, 1, 1), T("SignVert"), None, 0.3, emission=(0.85, 0.85, 0.82), emissionTex=T("SignVert", "Emission"))
M("IW_Bldg_SignVertLit_Night", (1, 1, 1), T("SignVert"), None, 0.3, emission=(0.553, 0.553, 0.533), emissionTex=T("SignVert", "Emission"))
# backdrop facades (ST-10: window atlas of 8 x 4 bays of 4.0 x 2.9 m, 7 of 32 bays lit in the evening, 3 at night, all different)
FACADE_TINTS = {"Beige": (0.92, 0.84, 0.70), "Grey": (0.76, 0.76, 0.74), "White": (0.96, 0.96, 0.94), "Brick": (0.64, 0.44, 0.35),
                "Siding": (0.80, 0.81, 0.82), "Dark": (0.36, 0.37, 0.39), "Timber": (0.40, 0.31, 0.24)}
for _t, _c in FACADE_TINTS.items():
    M(f"IW_Bldg_Facade{_t}", _c, T("Facade"), None, 0.15, emission=(0.90, 0.86, 0.78), emissionTex=T("Facade", "Emission"),
      tiling=(1 / 32, 1 / 11.6), note="backdrop facade with baked windows, lit ones in emission (evening: 7 of 32 bays, most of them dim)")
    M(f"IW_Bldg_Facade{_t}_Night", _c, T("Facade"), None, 0.15, emission=(0.90, 0.86, 0.78), emissionTex=T("Facade", "EmissionNight"),
      tiling=(1 / 32, 1 / 11.6), note="night state (IwNightEmissives): 3 of 32 bays lit, W§8 'a few lit windows'")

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
KEEP = ("IW_Bldg_ACBody", "IW_Bldg_PipeGrey", "IW_Bldg_SteelDark")      # in no building mesh any more (FR-316), but C# asks the registry for them (hose, kitchen fan, curtain rod)
PARTS_GRID = 8          # cells per side of Bldg_Parts (8 px each)


def parts_cells():
    """name -> uv of its cell, for every material that is only a paint: no picture, no light, no own shader, not see-through. Not the laundry
    (IW_Bldg_Cloth*): the small life code (IwWorldBuilder.SmallLife.cs) finds it by its material and lets it swing."""
    if not PARTS:
        k = 0
        for n, m in MATERIALS.items():
            if n != "IW_Bldg_Parts" and not n.startswith("IW_Bldg_Cloth") and not (m["albedo"] or m["normal"] or m["emission"] or m["emissionTex"] or m["cutout"] or "transparent" in m or "shader" in m or "props" in m):
                PARTS[n] = ((k % PARTS_GRID + 0.5) / PARTS_GRID, 1 - (k // PARTS_GRID + 0.5) / PARTS_GRID); k += 1
        assert k <= PARTS_GRID ** 2, k
    return PARTS


def write_parts():
    """Bldg_Parts_Color = the paints, Bldg_Parts_Metal = metallic (red) and smoothness (alpha) as the Standard shader reads them."""
    from PIL import Image
    c = Image.new("RGB", (PARTS_GRID * 8,) * 2, (128, 128, 128)); g = Image.new("RGBA", c.size, (0, 0, 0, 40))
    for n, (u, v) in parts_cells().items():
        m = MATERIALS[n]; x, y = int(u * PARTS_GRID) * 8, int((1 - v) * PARTS_GRID) * 8
        c.paste(tuple(round(255 * q) for q in m["color"][:3]), (x, y, x + 8, y + 8))
        g.paste((round(255 * m["metallic"]),) * 3 + (round(255 * m["smoothness"]),), (x, y, x + 8, y + 8))
    for im, kind in ((c, "Color"), (g, "Metal")):
        p = os.path.join(REPO, T("Parts", kind)); os.makedirs(os.path.dirname(p), exist_ok=True); im.save(p)


PARTS = {}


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

    def share_parts(self):
        """FR-316: plain painted parts (frames, pipes, pots, cloth ...) draw together: one material, the paint is one cell of a small picture."""
        cells = parts_cells(); mats, mi, index = [], [], {}
        for k, i in enumerate(self.MI):
            n = self.mats[i]
            if n in cells:
                self.UV[k] = [cells[n]] * len(self.F[k]); n = "IW_Bldg_Parts"
            if n not in index:
                index[n] = len(mats); mats.append(n)
            mi.append(index[n])
        self.mats, self._mi, self.MI = mats, index, mi

    def to_object(self, name, location=(0, 0, 0), collection=None):
        self.share_parts()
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


def room_object(name, rooms, rot, loc, collection):
    """ST-9: the rooms of one building as one mesh object with vertex colours (rgb evening light, alpha night lamp)."""
    V_, F_, UV_, C_ = [], [], [], []
    c, s_ = math.cos(rot), math.sin(rot)
    for F, a0, R in rooms:
        b = len(V_)
        for x, y, z in R.V:
            p = F.P(a0 + x, z, -y)
            V_.append((p[0] * c - p[1] * s_, p[0] * s_ + p[1] * c, p[2]))
        F_ += [tuple(i + b for i in f) for f in R.F]
        UV_ += R.UV; C_ += R.col
    me = bpy.data.meshes.new(name)
    me.from_pydata(V_, [], F_)
    li = [i for f in F_ for i in f]
    uvl = me.uv_layers.new(name="UVMap")
    uvl.data.foreach_set("uv", [q for i in li for q in UV_[i]])
    col = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
    col.data.foreach_set("color_srgb", [q for i in li for q in C_[i]])
    me.materials.append(get_bmat("IW_Bldg_StoreRoom" if rooms[0][2].c is STORE_GOODS else "IW_Bldg_ShopRoom"))
    me.update()
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    collection.objects.link(ob)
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
    """A thin upright strip in the left margin of an atlas cell = the sign's background colour with its tube light over the height (ST-12)."""
    u0, v0, u1, v1 = r
    return (u0 + 0.0015, v0, u0 + 0.004, v1)


def bg_uv_mid(r):
    """A tiny UV patch at half height of the left margin (store fascia: the cell has stripe rows)."""
    u0, v0, u1, v1 = r
    vm = (v0 + v1) / 2
    return (u0 + 0.0015, vm - 0.0015, u0 + 0.004, vm + 0.0015)


def board_face(mb, F, a0, a1, z0, z1, d, mat, r, aspect=4.0, twice=False):
    """Face of a sign: the text cell r in the middle at its own aspect (no stretched characters), plain board in its background colour left and right of it, all in ONE plane
    (C6B-4, FR-656): a text 4 mm before the board got a piece of the light map of its own and stood on the sign as a darker or brighter rectangle.
    `twice`: a board more than 3.6 times as long as its text carries it at a quarter and at three quarters (FR-714: an 11 m band with one name of 2.5 m in the
    middle was an empty white bar for whoever stands at its end). Returns the plain parts (from, to)."""
    w = min(a1 - a0, aspect * (z1 - z0)); L = a1 - a0; plain, x = [], a0
    for m in ((a0 + L / 4, a1 - L / 4) if twice and L > 3.6 * w else ((a0 + a1) / 2,)):
        if m - w / 2 - x > 0.002:
            plain.append((x, m - w / 2))
        frect(mb, F, m - w / 2, m + w / 2, z0, z1, d, mat, rect_uv(r)); x = m + w / 2
    if a1 - x > 0.002:
        plain.append((x, a1))
    for q0, q1 in plain:
        frect(mb, F, q0, q1, z0, z1, d, mat, rect_uv(bg_uv(r)))
    return plain


def text_board(mb, F, a0, a1, z0, z1, d, key, mat, aspect=4.0, atlas="band", twice=False):
    return board_face(mb, F, a0, a1, z0, z1, d, mat, SIGNS[atlas][key], aspect, twice)


# =============================================================================================== global stats
STATS = {"windows": 0, "lit": 0, "lit_evening_only": 0, "lit_night": 0, "amado_closed": 0}
YARD = {"wall_m": 0.0, "pierced_m": 0.0, "piers": 0, "kits": 0, "post_kits": 0, "pads": 0, "pads_fit_car": 0, "carports": 0,
        "side_steps": 0, "buttresses": 0}   # U1 round 2 counts (report only)


def wuv(row, col):
    """U2: UV rect of cell (row, col) of the 4 x 4 window atlases (WinDark / WinLit, 512 px cells): row 0 plain glass / room,
    1 lace and curtains, 2 blinds / screens / shoji, 3 small frosted. The row is the U1 2 x 2 variant (same rng draw)."""
    u0, v1 = col * 0.25, 1.0 - row * 0.25
    return (u0 + 0.002, v1 - 0.25 + 0.002, u0 + 0.248, v1 - 0.002)


def glass_for(rng, small=False, office=False):
    STATS["windows"] += 1
    r = rng.random()
    k = 3 if small else None

    lit = r < 0.34

    def cell():   # row from rng as before U2 (keeps the sequence), column from the U2 generator
        row = k if k is not None else rng.randrange(3)
        col = V().randrange(4) if CTX.fill is not None else 0
        if row < 2 and lit and CTX.win_z is not None and CTX.win_z < 2.6:
            col //= 2             # LI-13: on the ground floor the two dim cells of the row (curtains, one lamp)
        return wuv(row, col)
    if r < 0.09:              # lit evening and night (LI-13: it was 0.15)
        STATS["lit"] += 1
        return ("IW_Window_LitCool" if office else "IW_Window_LitWarm"), cell()
    if r < 0.29:              # lit in the evening only (night: dark glass via <name>_Night)
        STATS["lit_evening_only"] += 1
        return ("IW_Window_LitCoolEve" if office else "IW_Window_LitWarmEve"), cell()
    if r < 0.34:              # lit at night only
        STATS["lit_night"] += 1
        return "IW_Window_LitNight", cell()
    # U2 round 2 (review buildings S2): back-land houses keep more rooms lit at night (the back yards were pitch black); drawn
    # from the U2 generator, so the rng sequence and every non-back-land building stay as they were
    if CTX.fill is not None and CTX.fill.get("night_extra", 0.0) > 0.0 and V().random() < CTX.fill["night_extra"]:
        STATS["lit_night"] += 1
        STATS["lit_night_backland"] = STATS.get("lit_night_backland", 0) + 1
        return "IW_Window_LitNight", cell()
    return "IW_Window_Dark", cell()


# =============================================================================================== U1 helpers (asset upgrade U1, 2026-12-09)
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
    antenna = None      # U2: (x, y) of the TV antenna mast of the current building
    roof_overhang = None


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


class _Wall:
    def __init__(self, mb, a, b, z0, z1, mat):
        self.mb, self.a, self.b, self.z0, self.z1, self.mat = mb, a, b, z0, z1, mat
        dx, dy = b[0] - a[0], b[1] - a[1]
        self.L = math.hypot(dx, dy)
        self.d = (dx / self.L, dy / self.L, 0.0) if self.L > 1e-9 else (1.0, 0.0, 0.0)
        self.holes = []

    def emit(self):
        a, d, mb = self.a, self.d, self.mb

        def P(u, z):
            return (a[0] + d[0] * u, a[1] + d[1] * u, z)
        holes = [h for h in self.holes]
        zs = sorted({self.z0, self.z1} | {h[2] for h in holes} | {h[3] for h in holes})
        zs = [z for z in zs if self.z0 - 1e-6 <= z <= self.z1 + 1e-6]
        for zb0, zb1 in zip(zs[:-1], zs[1:]):
            if zb1 - zb0 < 1e-5:
                continue
            cov = sorted((h[0], h[1]) for h in holes if h[2] <= zb0 + 1e-6 and h[3] >= zb1 - 1e-6)
            u = 0.0
            for u0, u1 in cov + [(self.L, self.L)]:
                if u0 - u > 1e-5:
                    mb.poly([P(u, zb0), P(u0, zb0), P(u0, zb1), P(u, zb1)], self.mat)
                u = max(u, u1)


def wallq(mb, a, b, z0, z1, mat):
    """One wall quad from 2D point a to b (outward normal on the right of a->b for a CCW footprint)."""
    w = _Wall(mb, a, b, z0, z1, mat)
    if CTX.walls is not None:
        CTX.walls.append(w)
    else:
        w.emit()


def flush_walls():
    if CTX.rims is not None:
        CTX.rims.flush(CTX.walls or [], rim_look)
    if CTX.walls:
        for w in CTX.walls:
            w.emit()
    CTX.walls = [] if CTX.walls is not None else None


def cut(mb, F, a0, a1, z0, z1):
    """Cut an opening [a0, a1] x [z0, z1] of facade F into a pending wall of mb. False when no wall matches (the caller then
    builds its part proud of the wall, as before U1)."""
    if not CTX.walls:
        return False
    for w in CTX.walls:
        if w.mb is not mb or dot(w.d, F.r) < 0.999:
            continue
        off = sub(F.o, (w.a[0], w.a[1], 0.0))
        if abs(off[0] * w.d[1] - off[1] * w.d[0]) > 1e-3:
            continue
        u0 = dot(off, w.d) + a0
        u1 = dot(off, w.d) + a1
        if u0 < 0.02 or u1 > w.L - 0.02 or z0 < w.z0 - 1e-6 or z1 > w.z1 + 1e-6:
            continue
        if any(not (u1 <= h[0] + 0.01 or u0 >= h[1] - 0.01 or z1 <= h[2] + 0.01 or z0 >= h[3] - 0.01) for h in w.holes):
            return False
        w.holes.append((u0, u1, z0, z1))
        return True
    return False


def holes_on(mb, F):
    """Openings already cut into the pending walls of mb along facade F, in F's coordinates (a0, a1, z0, z1)."""
    out = []
    for w in (CTX.walls or []):
        if w.mb is not mb or dot(w.d, F.r) < 0.999:
            continue
        off = sub(F.o, (w.a[0], w.a[1], 0.0))
        if abs(off[0] * w.d[1] - off[1] * w.d[0]) > 1e-3:
            continue
        base = dot(off, w.d)
        out += [(h[0] - base, h[1] - base, h[2], h[3]) for h in w.holes]
    return out


def free_spot(mb, F, cands, w, z0, z1):
    """First a of cands where [a - w/2, a + w/2] x [z0, z1] is clear of openings and inside the facade, else None."""
    hs = holes_on(mb, F)
    for a in cands:
        if a - w / 2 < 0.05 or a + w / 2 > F.L - 0.05:
            continue
        if not any(h[0] < a + w / 2 + 0.05 and h[1] > a - w / 2 - 0.05 and h[2] < z1 and h[3] > z0 for h in hs):
            return a
    return None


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


# =============================================================================================== facade elements
def in_sash(q):
    """The two panes of a window picture without the sash drawn round them. That sash is pale aluminium: right in a pale frame, but in a dark steel
    frame it stood as a second, bright frame inside the black one (gr_shrine_steps, FR-712)."""
    u, v = (q[2] - q[0]) / 512.0, (q[3] - q[1]) / 512.0          # pixels of a cell: sash 4..19, 244..273, 492..507
    v0, v1 = q[1] + 23 * v, q[3] - 23 * v
    return (q[0] + 23 * u, v0, q[0] + 240 * u, v1), (q[0] + 277 * u, v0, q[0] + 489 * u, v1)


def window(mb, F, a, z, w, h, rng, small=False, office=False, amado=None, grille=False, frame="IW_Bldg_AluFrame",
           cheap=False, glass=None, closed_p=0.3):
    """Aluminium sash window (R§2.1). U1: set in an opening cut into the wall; frame face 20 mm proud, frame depth 90 mm, two
    sliding panes stepped back 45 / 75 mm behind the frame face with a meeting-stile pair, sill flashing 25 mm proud;
    roll-shutter box 0.22 x 0.22 with guide rails; grille as real bars 85 mm off the wall. `cheap` keeps the old flat build."""
    fw, fo = 0.05, 0.05
    a0, a1, z0, z1 = a - w / 2 - fw, a + w / 2 + fw, z - fw, z + h + fw
    ia0, ia1, iz0, iz1 = a - w / 2, a + w / 2, z, z + h
    if glass is None:
        CTX.win_z = z
        g, q = glass_for(rng, small, office)
        CTX.win_z = None
        if amado and g == "IW_Window_Dark" and rng.random() < closed_p:
            g, q = amado, (0, 0, 1, 1); STATS["amado_closed"] += 1
    else:
        g, q = glass
    dm = dmb(mb); zt = z1
    if cheap:
        frect(mb, F, a0, a1, z0, iz0, 0.02, frame); frect(mb, F, a0, a1, iz1, z1, 0.02, frame)
        frect(mb, F, a0, ia0, iz0, iz1, 0.02, frame); frect(mb, F, ia1, a1, iz0, iz1, 0.02, frame)
        frect(mb, F, ia0, ia1, iz0, iz1, 0.012, g, rect_uv(q))
    else:
        fwj, fws = 0.035, 0.045            # jamb / head and sill face widths (R§2.1: 25-35, 40 mm)
        ia0, ia1, iz0, iz1 = a0 + fwj, a1 - fwj, z0 + fws, z1 - fwj
        ofs = 0.0 if cut(mb, F, a0, a1, z0, z1) else 0.075
        pr = 0.02 + ofs                    # frame face
        bk = -0.09 + ofs                   # frame back (inside the wall opening)
        for (b0, b1, c0, c1) in ((a0, a1, z0, iz0), (a0, a1, iz1, z1), (a0, ia0, iz0, iz1), (ia1, a1, iz0, iz1)):
            fbox(dm, F, b0, b1, c0, c1, bk, pr, frame)
        p_out, p_in = pr - 0.045, pr - 0.075
        full = q                           # what the light on the wall round the window is measured from
        if frame == "IW_Bldg_SteelDark" and g.startswith("IW_Window") and (ia1 - ia0) < 0.7:
            q = in_sash(q)[0]
        if g in ("IW_Bldg_Amado", "IW_Bldg_AmadoBrown") or (ia1 - ia0) < 0.7:
            frect(mb, F, ia0, ia1, iz0, iz1, p_out if g.startswith("IW_Window") else pr - 0.03, g, rect_uv(q))
        else:
            mid = (ia0 + ia1) / 2
            um = (q[0] + q[2]) / 2
            uo = (q[2] - q[0]) * 0.02
            left, right = in_sash(q) if frame == "IW_Bldg_SteelDark" and g.startswith("IW_Window") else ((q[0], q[1], um + uo, q[3]), (um - uo, q[1], q[2], q[3]))
            frect(mb, F, ia0, mid + 0.02, iz0, iz1, p_out, g, rect_uv(left))
            frect(mb, F, mid - 0.02, ia1, iz0, iz1, p_in, g, rect_uv(right))
            fbox(dm, F, mid - 0.004, mid + 0.03, iz0, iz1, p_out - 0.012, p_out + 0.012, frame, skip_back=False)
            fbox(dm, F, mid - 0.03, mid + 0.004, iz0, iz1, p_in - 0.012, p_in + 0.012, frame, skip_back=False)
            for zz in (iz0, iz1 - 0.03):   # sash rails of the two panes (r3: ends 4 mm inside the meeting stiles)
                fbox(dm, F, ia0, mid + 0.026, zz, zz + 0.03, p_out - 0.012, p_out + 0.006, frame, skip_back=False)
                fbox(dm, F, mid - 0.026, ia1, zz, zz + 0.03, p_in - 0.012, p_in + 0.006, frame, skip_back=False)
        # sill flashing (mizukiri) 25 mm beyond the frame face, bevelled front edge
        bevel_slab(dm, F, a0 - 0.02, a1 + 0.02, z0 - 0.018, z0 + 0.004, 0.0, pr + 0.025, frame, bev=0.006)
    if amado:
        boxmat = "IW_Bldg_SteelBrown" if amado == "IW_Bldg_AmadoBrown" else "IW_Bldg_SteelGrey"
        side = 0.12 if rng.random() < 0.5 else -0.12   # noqa: F841  (kept: the rng sequence of the layout choices)
        if cheap:
            fbox(mb, F, a0 - 0.05, a1 + 0.05, z1, z1 + 0.2, 0, 0.18, boxmat)
        else:   # roll-shutter box (R§2.1: 0.20-0.26 high x 0.20-0.25 deep, frame + 50 mm) and guide rails on both jambs
            # U1 round 2 (review U1-1 Buildings 3): box and rails are cut back around a layout pole standing in front of the wall
            for b0, b1, dd in pole_pieces(F, a0 - 0.03, a1 + 0.03, z1 + 0.12, 0.22):
                bevel_slab(dm, F, b0, b1, z1 + 0.005, z1 + 0.235, 0.0, dd, boxmat, bev=min(0.02, dd / 3))
                fbox(dm, F, b0 + 0.003, b1 - 0.003, z1 - 0.004, z1 + 0.006, 0.02, max(0.025, dd - 0.015), "IW_Bldg_SteelDark",
                     skip_back=False)   # r3: ends 3 mm inside the box caps
            for r0 in (a0 - 0.045, a1):
                if pole_pieces(F, r0, r0 + 0.045, (z0 + z1) / 2, 0.075) == [(r0, r0 + 0.045, 0.075)]:
                    fbox(dm, F, r0, r0 + 0.045, z0 - 0.024, z1 + 0.005, 0.0, 0.075, boxmat, extra_skip=[Z])   # r3: below the sill
    if grille:
        if cheap:
            frect(mb, F, a0, a1, z0, z1, 0.10, "IW_Bldg_Grille", [(0, 0), (1, 0), (1, 1), (0, 1)])
        else:
            grille_bars(dm, F, a0 - 0.02, a1 + 0.02, z0 - 0.01, z1 + 0.02, 0.085)
    if fill_on() and not cheap and not small and not office and not g.startswith("IW_Bldg_Amado"):   # U2: summer sudare
        zt = min(zt, window_sudare(dm, F, a0, a1, z0, z1, bool(amado), h) or zt)
    rim(mb, F, (a0, a1, z0, zt), g, q if cheap else full, frame=None if cheap else (ia0, ia1, iz0, min(iz1, zt), p_out + 0.006, pr, MATERIALS[frame]["color"][:3]))
    return g


def rim(mb, F, rect, g, q, picture="WinLit", frame=None):
    """Light of a lit opening on the wall round it (window_rims.py); rect = the part that is not behind a blind, q = its cell in the emission atlas."""
    if CTX.rims is not None and g in window_rims.WHEN:
        CTX.rims.note(mb, F, rect, g, *window_rims.cell_light(os.path.join(REPO, T(picture, "Emission")), q, MATERIALS[g]["emission"]), frame=frame)


def grille_bars(mb, F, a0, a1, z0, z1, d, mat="IW_Bldg_AluFrame"):
    """Window grille (men-goshi, R§2.1): frame 30 mm, vertical bars 16 mm at 105 mm pitch, 75-100 mm off the wall on brackets."""
    t = 0.03
    fbox(mb, F, a0, a1, z0, z0 + t, d - 0.02, d, mat, skip_back=False)
    fbox(mb, F, a0, a1, z1 - t, z1, d - 0.02, d, mat, skip_back=False)
    fbox(mb, F, a0, a0 + t, z0 + t, z1 - t, d - 0.02, d, mat, skip_back=False, extra_skip=[Z, (0, 0, -1)])
    fbox(mb, F, a1 - t, a1, z0 + t, z1 - t, d - 0.02, d, mat, skip_back=False, extra_skip=[Z, (0, 0, -1)])
    for aa in slots(a1 - a0 - 2 * t, 0.02, 0.105):
        x = a0 + t + aa
        fbox(mb, F, x - 0.008, x + 0.008, z0 + t, z1 - t, d - 0.017, d - 0.003, mat, skip_back=False, extra_skip=[Z, (0, 0, -1)])
    for aa in (a0 + 0.01, a1 - 0.03):
        for zz in (z0 + 0.06, z1 - 0.09):
            fbox(mb, F, aa, aa + 0.02, zz, zz + 0.03, 0.0, d - 0.02, mat)


def door(mb, F, a, w, h, kind, z=0.0, canopy=True, steps=0.0, frame="IW_Bldg_AluFrame", side_steps=0, landing=0.35):
    """Entrance door (R§2.5). U1: leaf set 70 mm back in an opening, frame 30 mm proud with reveals, dark threshold gap;
    canopy 0.85 deep slab with drip edge and two brackets at 2.3-2.4 m; porch steps of 0.15-0.18 rise, tread 0.30.
    U1 round 2: side_steps = +1 / -1 turns the porch steps along the wall (a `landing` deep landing at the door, the risers
    stepping down towards +F.r / -F.r) where a parked car stands in front of the door; the canopy is cut back around a pole.
    P3 (graphics loop r2): kind = a cell of the door atlas (entrances.DOOR_CELLS) or a tuple to choose from; the leaf with its
    handle comes from entrances.doorset."""
    dm = dmb(mb)
    r = entrances.rng("door", round(a, 2), round(F.n[0], 1), round(F.n[1], 1), round(z, 1))
    entrances.doorset(mb, F, a, w, h, z, kind if isinstance(kind, str) else r.choice(kind), r, frame)
    if canopy:
        cd = 0.85
        zc = z + h + 0.22
        c0, c1 = a - w / 2 - 0.4, a + w / 2 + 0.4
        for fa, fd, r in poles_on(F, c0, c1, zc, cd + 0.05):   # keep the canopy off a pole in front of the door
            if fa < a:
                c0 = max(c0, fa + r + 0.05)
            else:
                c1 = min(c1, fa - r - 0.05)
        bevel_slab(dm, F, c0, c1, zc, zc + 0.07, 0.0, cd, "IW_Bldg_SteelGrey", bev=0.012)
        fbox(dm, F, c0, c1, zc - 0.03, zc, cd - 0.02, cd, "IW_Bldg_SteelGrey", skip_back=False)
        for aa in (max(c0 + 0.08, a - w / 2 - 0.3), min(c1 - 0.08, a + w / 2 + 0.3)):   # diagonal brackets
            pipe4(dm, F.P(aa, zc - 0.45, 0.0), F.P(aa, zc, cd * 0.8), 0.03, "IW_Bldg_SteelGrey")
    if steps > 0.05 and side_steps:
        YARD["side_steps"] += 1
        n = max(1, int(round(steps / 0.16)))
        rise = steps / n
        l0, l1 = a - w / 2 - 0.15, a + w / 2 + 0.15
        bevel_slab(mb, F, l0, l1, 0.0, steps, 0.0, landing, "IW_Bldg_Stone", bev=0.01)
        for i in range(1, n):
            e = l1 + 0.30 * (i - 1) if side_steps > 0 else l0 - 0.30 * i
            bevel_slab(mb, F, e, e + 0.30, 0.0, steps - i * rise, 0.0, landing, "IW_Bldg_Stone", bev=0.01)
    elif steps > 0.05:
        n = max(1, int(round(steps / 0.16)))
        rise = steps / n
        for i in range(n):
            nw = 0.003 * i   # r3: each higher step 3 mm narrower each side, so the stacked end caps are not coplanar
            bevel_slab(mb, F, a - w / 2 - 0.3 + nw, a + w / 2 + 0.3 - nw, 0.0, (i + 1) * rise, 0.0, (n - i) * 0.30, "IW_Bldg_Stone",
                       bev=0.01)


def shutter(mb, F, a0, a1, h, paint=None):
    """Roll-up steel shutter (R§2.7): box 0.40 high x 0.40 deep, guide rails, bottom rail and a dark gap under the curtain."""
    dm = dmb(mb)
    for b0, b1, dd in pole_pieces(F, a0 - 0.1, a1 + 0.1, h + 0.2, 0.40):   # U1 round 2: cut back around a layout pole
        bevel_slab(mb, F, b0, b1, h, h + 0.40, 0.0, dd, "IW_Bldg_SteelGrey", bev=min(0.02, dd / 3))
    if paint is None:
        frect(mb, F, a0, a1, 0.015, h, 0.16, "IW_Bldg_Shutter", [(a0, 0.015), (a1, 0.015), (a1, h), (a0, h)])
    else:   # ST-9: painted, rusty, dented curtains of 2-2.8 m between posts, no two shops alike
        n = max(1, int(round((a1 - a0) / 2.5)))
        pick = paint.sample(("grey", "grey_rust", "cream", "green", "blue_dent"), 5)
        base_ = pick[0]
        for i in range(n):
            p0, p1 = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
            c = SHUT_CELLS.index(base_ if paint.random() < 0.7 else pick[1])
            u0, v1 = (c % 4) * 0.25 + 0.002, 1.0 - (c // 4) * 0.25 - 0.002
            q = (u0, v1 - 0.246, u0 + 0.246, v1)
            if (i + paint.randrange(2)) % 2:
                q = (q[2], q[1], q[0], q[3])
            frect(mb, F, p0, p1, 0.015, h, 0.16, "IW_Bldg_ShutterPaint", rect_uv(q))
            if i:
                fbox(dm, F, p0 - 0.035, p0 + 0.035, 0.0, h, 0.10, 0.196, "IW_Bldg_SteelGrey", extra_skip=[Z, (0, 0, -1)])
    shutter_things(F, dm, a0, a1, h, n if paint is not None else 1, paint is not None)
    fbox(dm, F, a0, a1, 0.015, 0.07, 0.15, 0.19, "IW_Bldg_SteelDark", skip_back=False)        # bottom rail
    frect(mb, F, a0, a1, 0.0, 0.09, 0.145, "IW_Bldg_SteelDark")                               # dark backing in the gap
    fbox(mb, F, a0 - 0.09, a0, 0, h, 0, 0.2, "IW_Bldg_SteelGrey", extra_skip=[Z, (0, 0, -1)])
    fbox(mb, F, a1, a1 + 0.09, 0, h, 0, 0.2, "IW_Bldg_SteelGrey", extra_skip=[Z, (0, 0, -1)])


def shutter_things(F, dm, a0, a1, h, n, shop):
    """P3: what a closed shutter carries: lock with its two bolts, grips on the bottom rail, a letter slot, one or two notices (own random numbers)."""
    r = entrances.rng("shutter", round(a0, 2), round(a1, 2)); w = (a1 - a0) / n
    slot = r.randrange(n); used = []
    for i in range(n):
        m = a0 + w * (i + 0.5)
        bevel_slab(dm, F, m - 0.06, m + 0.06, 0.42, 0.50, 0.16, 0.176, "IW_Bldg_SteelGrey", bev=0.004)
        for s in (-1, 1):
            fbox(dm, F, m + s * 0.27 - 0.05, m + s * 0.27 + 0.05, 0.075, 0.095, 0.188, 0.215, "IW_Bldg_SteelGrey", skip_back=False)
        if shop and i == slot and w > 1.2:
            bevel_slab(dm, F, m + 0.30, m + 0.62, 0.96, 1.05, 0.16, 0.178, "IW_Bldg_AluFrame", bev=0.005)
            fbox(dm, F, m + 0.33, m + 0.59, 0.985, 1.025, 0.178, 0.181, "IW_Bldg_SteelDark")
    if CTX.dec is None:
        return
    kinds = [("n_closed", 0.42, 0.295), ("n_holiday", 0.36, 0.24), ("n_obon", 0.30, 0.43), ("n_parking", 0.46, 0.294)] if shop else [("n_parking", 0.52, 0.332)]
    r.shuffle(kinds)
    for k in range(2 if shop and n > 1 and r.random() < 0.45 else (1 if r.random() < (0.85 if shop else 0.6) else 0)):
        name, nw, nh = kinds[k]; i = r.choice([j for j in range(n) if j not in used]); used.append(i)
        x = a0 + w * (i + 0.5) + r.uniform(-0.22, 0.12) * w; z = r.uniform(1.28, 1.45) - nh / 2 + 0.1
        mark(F, name, x, z, nw, nh, d=0.176)
        FILL["notices"] = FILL.get("notices", 0) + 1


SHUT_CELLS = ["suika", "kyujudo", "hinatado", "chihagi", "obaido", "hibari", "tsukishiro", "arai",
              "kaneko", "grey", "grey_rust", "cream", "green", "blue_dent", "blind", "curtain"]     # textures/shop_textures.py
# ST-9: building -> theme, variant, pane material, painted shutter, the plain shutters beside it, curtain over the door
SHOP_ROOMS = {
    "b_pref2_dollshop2": ("doll", "a", "Doll", "suika", ("cream", "cream"), "noren_navy"),
    "b_p2se_08": ("doll", "b", "Keep", "kyujudo", ("grey",), "noren_plain"),
    "b_pref2_dollshop3": ("doll", "c", "Doll", "hinatado", ("cream",), "noren_navy"),
    "b_p2nw_11": ("doll", "w", "Doll", "chihagi", ("grey_rust", "grey"), None),
    "b_pref2_yellowsign": ("sweets", "", "Sweet", "obaido", ("cream",), "noren_kobai"),
    "b_west_pharmacy3": ("pharmacy", "", "Cool", "hibari", ("green",), None),
    "b_mound_apartment80s": ("cafe", "", "Cafe", "curtain", ("curtain",), None),
    "b_r122n_06": ("estate", "", "Cool", "tsukishiro", ("blue_dent",), None),
    "b_r122s_02": ("tatami", "", "Cool", "arai", ("grey_rust",), None),
    "b_p2nw_02": ("noodle", "", "Sweet", "kaneko", ("grey_rust",), None),              # its curtain hangs outside and moves (iwatsuki_smalllife.json, FR-381)
    "b_p2_clinic": ("clinic", "", "Cool", "blind", ("blind",), None),
}
GOODS = {}
STORE_GOODS = {}


def store_room(mb, F, a0, a1, h, bays, door_at, floor):
    """P3: opening, clear panes (own object with the collider in the old glass plane) and the room of the convenience store."""
    CTX.shop_floor = floor
    if not room_cut(mb, F, a0, a1, h, bays[door_at]):
        wlib.log("store room without an opening", CTX.bid)
        return False
    R = shop_rooms.build(STORE_GOODS, "store", "", [(p0 - a0, p1 - a0) for p0, p1 in bays], door_at, floor + 0.006, h - 0.08, h + 0.02, seed_of(CTX.bid, "room"),
                         sash=False, fittings=False)
    CTX.rooms.append((F, a0, R))
    pm = MB()
    for i, (p0, p1) in enumerate(bays):
        frect(pm, F, p0, p1, floor if i == door_at else 0.25, h - 0.08, 0.03, "IW_Bldg_StoreGlass", rect_uv((0, 0, 1, 1)))
    CTX.panes.append(pm)
    return True


def room_cut(mb, F, a0, a1, h, door_bay=None):
    """Opening of a shop front with a room: from the plinth to the head, at the door down to the floor."""
    ok = cut(mb, F, a0, a1, 0.25, h - 0.08)
    if ok and door_bay:
        cut(mb, F, door_bay[0] + 0.04, door_bay[1] - 0.04, max(0.1, getattr(CTX, "shop_floor", 0.1)), 0.25)
    return ok


def shop_room(mb, F, a0, a1, h, bays, door_at, spec, floor, frame, opened=False):
    """ST-9: opening, pane (own object, keeps the collider in the old glass plane) and room mesh of one front."""
    theme, kind, pane, painted, plain, noren = spec
    CTX.shop_floor = floor
    if not opened and not room_cut(mb, F, a0, a1, h, bays[door_at] if door_at is not None else None):
        wlib.log("shop room without an opening", CTX.bid)
        return False
    rel = [(p0 - a0, p1 - a0) for p0, p1 in bays]
    wood = {"IW_Bldg_TimberDark": "wood_dark", "IW_Bldg_SteelBrown": "brown"}.get(frame, "metal")
    R = shop_rooms.build(GOODS, theme, kind, rel, door_at, floor + 0.006, h - 0.08, h + 0.02, seed_of(CTX.bid, "room"), noren=noren, wood=wood,
                         night_lamp=pane == "Keep")
    CTX.rooms.append((F, a0, R))
    pm = MB()
    mid = [i for i in range(len(bays)) if i != door_at]
    named = mid[len(mid) // 2] if mid else -1
    k = 0
    for i, (p0, p1) in enumerate(bays):
        name = painted if i == named else plain[k % len(plain)]
        k += i != named
        c = SHUT_CELLS.index(name)
        u0, v1 = (c % 4) * 0.25 + 0.002, 1.0 - (c // 4) * 0.25 - 0.002
        z0 = floor if i == door_at else 0.25
        v0 = v1 - 0.246 + 0.246 * (0.0 if i == door_at else 0.03)
        ue0, ue1 = (u0, u0 + 0.246) if i == named or i % 2 == 0 else (u0 + 0.246, u0)      # plain neighbours mirrored: no repeated stain
        frect(pm, F, p0, p1, z0, h - 0.08, 0.03, f"IW_Bldg_ShopGlassLit_{pane}", rect_uv((ue0, v0, ue1, v1)))
    CTX.panes.append(pm)
    return True


def shop_door(mb, F, q0, q1, h, gm, frame, lit):
    """P3: door bay of a closed shop: one leaf of 0.92 m with its card and a fixed pane beside it; a wooden house has a sliding pair."""
    r = entrances.rng("shop door", round(q0, 2))
    dm, d = dmb(mb), 0.03
    if frame == "IW_Bldg_TimberDark":
        mid = (q0 + q1) / 2
        m = entrances.leaf_material("timber", r, 0.75 if lit else 0.25)
        frect(mb, F, q0, mid + 0.04, 0.02, h, d + 0.024, m, entrances.door_uv("timber"))
        frect(mb, F, mid - 0.04, q1, 0.02, h, d, m, entrances.door_uv("timber", True))
        fbox(dm, F, mid + 0.034, mid + 0.042, 0.02, h, d, d + 0.028, frame, extra_skip=[Z])
        fbox(mb, F, q0, q1, 0.0, 0.03, 0.0, 0.08, "IW_Bldg_Stone")
        return
    w = min(0.92, q1 - q0)
    left = r.random() < 0.5
    a0, a1 = (q0, q0 + w) if left else (q1 - w, q1)
    frect(mb, F, a0, a1, 0.03, h, d, "IW_Bldg_Door", entrances.door_uv("shop"))
    entrances.hardware(dm, F, a0, a1, 0.03, h, d, "shop", False)
    fbox(mb, F, q0, q1, 0.0, 0.03, 0.0, 0.07, "IW_Bldg_Stone")
    g0, g1 = (a1, q1) if left else (q0, a0)
    if g1 - g0 > 0.12:
        x = g0 if left else g1
        fbox(dm, F, x - 0.02, x + 0.02, 0.03, h, 0.0, 0.075, frame, extra_skip=[Z])
        frect(mb, F, g0, g1, 0.25, h, d, gm, rect_uv((0.06, 0.55, 0.06 + 0.40 * min(1.0, (g1 - g0) / 1.6), 0.90)))
        fbox(mb, F, g0, g1, 0.03, 0.25, 0.0, 0.06, "IW_Bldg_SteelDark")


def shopfront(mb, F, a0, a1, h, lit, rng, store=False, frame="IW_Bldg_AluFrame", door_at=None, floor=0.1, opened=False, office=False):
    n = max(1, int(math.ceil((a1 - a0) / 2.0)))
    pw = (a1 - a0) / n
    spec = SHOP_ROOMS.get(CTX.bid)
    if spec is None and office and lit:
        spec = ("office", str(seed_of(CTX.bid, "office")), "Cool", "blind", ("blind",), None)
    if spec is not None and CTX.rooms is not None and not store:
        bays = [(a0 + i * pw, a0 + (i + 1) * pw) for i in range(n)]
        if door_at is not None and door_at >= n:
            door_at = None
        for i in range(n):
            if i != door_at:
                rng.randrange(4)          # the random row of the old picture fronts stays in step
        if shop_room(mb, F, a0, a1, h, bays, door_at, spec, floor, frame, opened):
            for i in range(n + 1):
                x = a0 + i * pw
                fbox(mb, F, x - 0.04, x + 0.04, 0.0, h - 0.08, 0, 0.09, frame)
            fbox(mb, F, a0, a1, h - 0.08, h, 0, 0.09, frame)
            for i, (p0, p1) in enumerate(bays):
                if i != door_at:
                    fbox(mb, F, p0, p1, 0.0, 0.25, 0, 0.06, "IW_Bldg_SteelDark")
                else:
                    fbox(mb, F, p0, p1, 0.0, floor, 0, 0.06, "IW_Bldg_Concrete")
            return
    gm = "IW_Bldg_StoreGlass" if store else ("IW_Bldg_ShopGlassLit" if lit else "IW_Bldg_ShopGlass")
    room = store and CTX.rooms is not None and store_room(mb, F, a0, a1, h, [(a0 + i * pw, a0 + (i + 1) * pw) for i in range(n)], n // 2, floor)
    for i in range(n):
        p0, p1 = a0 + i * pw, a0 + (i + 1) * pw
        if door_at is not None and i == door_at:
            shop_door(mb, F, p0 + 0.04, p1 - 0.04, min(2.1, h - 0.3), gm, frame, lit)
            frect(mb, F, p0 + 0.04, p1 - 0.04, min(2.1, h - 0.3), h - 0.08, 0.03, gm,
                  rect_uv((0.05, 0.75, 0.45, 0.95)) if not store else None)
        else:
            uv = [(0, 0), (1, 0), (1, 1), (0, 1)] if store else rect_uv(quv(rng.randrange(4)))
            if not room:
                frect(mb, F, p0, p1, 0.25, h - 0.08, 0.03, gm, uv)
            if store and i == n // 2:      # ST-9: the automatic door is glass down to the floor, two leaves in slim frames
                if not room:
                    frect(mb, F, p0, p1, 0.03, 0.25, 0.03, gm, rect_uv((0, 0, 1, 0.03)))
                dm = dmb(mb); mid = (p0 + p1) / 2
                for q0, q1 in ((p0 + 0.04, p0 + 0.09), (mid - 0.055, mid - 0.005), (mid + 0.005, mid + 0.055), (p1 - 0.09, p1 - 0.04)):
                    fbox(dm, F, q0, q1, 0.03, 2.2, 0.03, 0.07, frame)
                for q0, q1 in ((p0 + 0.09, mid - 0.055), (mid + 0.055, p1 - 0.09)):
                    fbox(dm, F, q0, q1, 0.03, 0.13, 0.03, 0.065, frame)
                    fbox(dm, F, q0, q1, 0.98, 1.03, 0.03, 0.06, frame)
                fbox(dm, F, p0 + 0.04, p1 - 0.04, 2.2, 2.34, 0.03, 0.14, frame)
                fbox(dm, F, mid - 0.11, mid + 0.11, 2.36, 2.42, 0.03, 0.11, "IW_Bldg_SteelDark")      # sensor
        fbox(mb, F, p0 - 0.04, p0 + 0.04, 0.0, h - 0.08, 0, 0.09, frame)   # r3: mullions stop under the head (no shared top face)
    fbox(mb, F, a1 - 0.04, a1 + 0.04, 0.0, h - 0.08, 0, 0.09, frame)
    fbox(mb, F, a0, a1, h - 0.08, h, 0, 0.09, frame)
    if store:
        d0, d1 = a0 + (n // 2) * pw + 0.04, a0 + (n // 2 + 1) * pw - 0.04
        fbox(mb, F, a0, d0, 0.0, 0.25, 0, 0.06, "IW_Bldg_AluFrame")
        fbox(mb, F, d1, a1, 0.0, 0.25, 0, 0.06, "IW_Bldg_AluFrame")
        fbox(mb, F, d0, d1, 0.0, 0.03, 0, 0.06, "IW_Bldg_SteelGrey")
    else:
        fbox(mb, F, a0, a1, 0.0, 0.25, 0, 0.06, "IW_Bldg_SteelDark")


SIGNS = {}


def sign_band(mb, F, a0, a1, z0, z1, key, lit, d_out=0.16, d0=0.0, rim="IW_Bldg_SteelGrey", sheets=True):
    r = SIGNS["band"].get(key)
    if r is None:
        return
    fbox(mb, F, a0, a1, z0, z1, d0, d0 + d_out, rim)
    d = d0 + d_out + 0.005
    plain = text_board(mb, F, a0 + 0.03, a1 - 0.03, z0 + 0.03, z1 - 0.03, d, key, "IW_Bldg_SignBandLit" if lit else "IW_Bldg_SignBand", twice=sheets)
    for q0, q1 in (plain if sheets else ()):           # FR-714: such a box is made of sheets of 1.8 m, held by a metal strip at every joint
        n = max(1, int(round((q1 - q0) / 1.8)))
        for i in range(n + 1):
            x = q0 + (q1 - q0) * i / n
            if a0 + 0.1 < x < a1 - 0.1:
                fbox(dmb(mb), F, x - 0.014, x + 0.014, z0 + 0.03, z1 - 0.03, d, d + 0.010, rim)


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


def balcony(mb, F, a0, a1, zf, rng, depth=0.9, solid=False, wall_mat=None, laundry=True, ac=False, units=1, unit_ac=False):
    """Balcony (R§2.4). U1: 0.20 slab with bevelled edges and a drip groove, FRP upstand, real bar railing at 1.1 m
    (posts every ~1.6 m, bars 18 mm at 0.11 m), laundry poles 32 mm on wall brackets at 1.55 m."""
    dm = dmb(mb)
    bevel_slab(mb, F, a0, a1, zf - 0.20, zf, 0.0, depth, "IW_Bldg_Concrete", bev=0.018)
    zg = zf - 0.203   # r3: drip groove strip 3 mm under the slab soffit (was 1 mm: z-fight)
    mb.poly_n([F.P(a0 + 0.03, zg, depth - 0.07), F.P(a1 - 0.03, zg, depth - 0.07),
               F.P(a1 - 0.03, zg, depth - 0.055), F.P(a0 + 0.03, zg, depth - 0.055)], (0, 0, -1), "IW_Bldg_SteelDark")
    rh = 1.1
    if solid:
        fbox(mb, F, a0, a1, zf, zf + rh - 0.06, depth - 0.12, depth, wall_mat, extra_skip=[(0, 0, -1)])
        for aa in (a0, a1 - 0.12):
            fbox(mb, F, aa, aa + 0.12, zf, zf + rh - 0.06, 0, depth - 0.12, wall_mat, extra_skip=[(0, 0, -1)])
        bevel_slab(dm, F, a0 - 0.02, a1 + 0.02, zf + rh - 0.06, zf + rh, depth - 0.15, depth + 0.02, "IW_Bldg_AluFrame", bev=0.01)
    else:
        rm = "IW_Bldg_SteelBrown" if U().random() < 0.35 else "IW_Bldg_AluFrame"
        fbox(mb, F, a0, a1, zf, zf + 0.06, depth - 0.08, depth, "IW_Bldg_Concrete", extra_skip=[(0, 0, -1)])   # FRP upstand
        railing(dm, F, a0 + 0.025, a1 - 0.025, zf + 0.06, zf + rh, depth - 0.03, rm)   # r3: end posts 5 mm inside the upstand ends
        for aa, sgn in ((a0 + 0.025, 1), (a1 - 0.025, -1)):   # side returns back to the wall
            Fs_ = Fa(F.P(aa, 0.0, depth - 0.03), mul(F.n, -1), mul(F.r, -sgn), depth)
            railing(dm, Fs_, 0.0, depth - 0.05, zf + 0.057, zf + rh - 0.003, 0.0, rm, posts=False)   # r3: 3 mm lower than the front
    if laundry:
        zl = zf + 1.55
        for aa in (a0 + 0.3, a1 - 0.33):   # wall brackets (monohoshi kanagu)
            fbox(dm, F, aa, aa + 0.03, zl + 0.2, zl + 0.24, 0, depth * 0.7, "IW_Bldg_AluFrame")
            pipe4(dm, F.P(aa + 0.015, zl + 0.2, depth * 0.7), F.P(aa + 0.015, zl - 0.02, depth * 0.7), 0.02, "IW_Bldg_AluFrame")
        for dd in ((depth * 0.62,) if depth < 0.95 else (depth * 0.45, depth * 0.7)):
            tube(dm, [F.P(a0 + 0.22, zl, dd), F.P(a1 - 0.22, zl, dd)], 0.016, "IW_Bldg_AluFrame", sides=6, caps=True)
    if ac:
        aa = a0 + 0.6 if rng.random() < 0.5 else a1 - 0.6
        acunit(mb, F, aa, zf + 0.02, d0=0.12)
    if laundry:
        balcony_fill(mb, F, a0, a1, zf, depth, "both" if ac else ("right" if unit_ac else False), units=units)   # U2 fill


def railing(mb, F, a0, a1, z0, z1, d, mat, posts=True, pitch=0.11):
    """Bar railing on facade F at distance d: top rail 50 x 40, bottom rail, posts every ~1.6 m, bars 18 mm (R§2.4)."""
    fbox(mb, F, a0, a1, z1 - 0.04, z1, d - 0.025, d + 0.025, mat, skip_back=False)
    fbox(mb, F, a0, a1, z0, z0 + 0.03, d - 0.015, d + 0.015, mat, skip_back=False)
    L = a1 - a0
    if posts:
        npst = max(1, int(math.ceil(L / 1.6)))
        for i in range(npst + 1):
            x = a0 + L * i / npst
            fbox(mb, F, x - 0.02, x + 0.02, z0 - 0.06, z1 - 0.04, d - 0.02, d + 0.02, mat, skip_back=False, extra_skip=[Z])
    for aa in slots(L, 0.04, pitch):
        x = a0 + aa
        fbox(mb, F, x - 0.009, x + 0.009, z0 + 0.03, z1 - 0.04, d - 0.009, d + 0.009, mat, skip_back=False,
             extra_skip=[Z, (0, 0, -1)])


def acunit(mb, F, a, z, d0=0.0, bracket=False):
    """AC outdoor unit 0.675 x 0.539 x 0.240 (R§2.6): fan opening as a real cavity (d 0.40) with grille bars on the left 2/3,
    valve cover on the right side, insulated pipe duct up the wall to a wall cap, feet or wall brackets."""
    dm = dmb(mb)
    hw, H, D = 0.3375, 0.539, 0.24
    body = "IW_Bldg_ACBody"
    x0, x1 = a - hw, a + hw
    fd = d0 + D
    # body without its front
    fbox(dm, F, x0, x1, z, z + H, d0, fd, body, skip_back=(d0 == 0.0), extra_skip=[F.n])
    # front with a round fan opening: square ring around a 16-gon, then the rest of the front
    cx, cz, r, s = a - 0.07, z + H / 2, 0.20, 0.235
    nseg = 16   # vertices at every 45 deg reach the square's corners
    for i in range(nseg):
        t0, t1 = 2 * math.pi * i / nseg, 2 * math.pi * (i + 1) / nseg

        def sq(t):
            c, sn = math.cos(t), math.sin(t)
            k = s / max(abs(c), abs(sn))
            return (cx + c * k, cz + sn * k)
        c0 = (cx + r * math.cos(t0), cz + r * math.sin(t0)); c1 = (cx + r * math.cos(t1), cz + r * math.sin(t1))
        s0, s1 = sq(t0), sq(t1)
        dm.poly_n([F.P(c0[0], c0[1], fd), F.P(c1[0], c1[1], fd), F.P(s1[0], s1[1], fd), F.P(s0[0], s0[1], fd)], F.n, body)
        # cavity wall (dark) 0.04 deep
        dm.poly_n([F.P(c0[0], c0[1], fd), F.P(c1[0], c1[1], fd), F.P(c1[0], c1[1], fd - 0.045), F.P(c0[0], c0[1], fd - 0.045)],
                  norm(add(mul(F.r, -(math.cos(t0) + math.cos(t1))), (0, 0, -(math.sin(t0) + math.sin(t1))))),
                  "IW_Bldg_SteelDark")
    dm.poly_n([F.P(cx + r * math.cos(2 * math.pi * i / nseg), cz + r * math.sin(2 * math.pi * i / nseg), fd - 0.045) for i in range(nseg)],
              F.n, "IW_Bldg_SteelDark")
    for (b0, b1, c0, c1) in ((x0, cx - s, z, z + H), (cx + s, x1, z, z + H), (cx - s, cx + s, z, cz - s), (cx - s, cx + s, cz + s, z + H)):
        if b1 - b0 > 1e-4 and c1 - c0 > 1e-4:
            frect(dm, F, b0, b1, c0, c1, fd, body)
    for k in range(-3, 4):   # grille bars across the opening
        zz = cz + k * 0.055
        fbox(dm, F, cx - s + 0.02, cx + s - 0.02, zz - 0.004, zz + 0.004, fd, fd + 0.008, "IW_Bldg_PipeGrey", skip_back=False)
    fbox(dm, F, cx - 0.004, cx + 0.004, cz - s + 0.02, cz + s - 0.02, fd + 0.008, fd + 0.014, "IW_Bldg_PipeGrey", skip_back=False)
    for k in range(6):   # louvre slots on the right third
        zz = z + 0.12 + k * 0.05
        frect(dm, F, cx + s + 0.03, x1 - 0.03, zz, zz + 0.012, fd + 0.002, "IW_Bldg_SteelDark")
    # valve cover on the right side, pipe duct up the wall (R§2.6: 60-80 mm, ivory)
    fbox(dm, F, x1, x1 + 0.06, z + 0.04, z + 0.22, d0 + 0.05, d0 + 0.2, body, skip_back=False)
    zc = max(z + H + 0.35, 2.15 if z < 1.0 else z + H + 0.6)
    ad = free_spot(mb, F, [x1 + 0.1, x0 - 0.1], 0.1, z, zc + 0.1)
    if ad is None:
        ad, zc = x1 + 0.1, z + H + 0.2
    xs = x1 + 0.06 if ad > a else x0
    pipe4(dm, F.P(xs, z + 0.13, d0 + 0.12), F.P(ad, z + 0.13, 0.045), 0.07, "IW_Bldg_PipeIvory")
    pipe4(dm, F.P(ad, z + 0.09, 0.045), F.P(ad, zc, 0.045), 0.07, "IW_Bldg_PipeIvory")
    fbox(dm, F, ad - 0.06, ad + 0.06, zc - 0.03, zc + 0.09, 0.0, 0.06, "IW_Bldg_PipeIvory")      # wall cap
    tube(dm, [F.P(x0 + 0.05, z + 0.01, d0 + 0.1), F.P(x0 + 0.05, max(0.0, z - 0.4), d0 + 0.1)], 0.008, "IW_Bldg_SteelDark", sides=4)
    if bracket:
        for aa in (a - 0.25, a + 0.22):
            fbox(dm, F, aa, aa + 0.03, z - 0.05, z, 0, d0 + D + 0.04, "IW_Bldg_SteelGrey")
            pipe4(dm, F.P(aa + 0.015, z - 0.45, 0.0), F.P(aa + 0.015, z - 0.03, d0 + D), 0.025, "IW_Bldg_SteelGrey")
    elif z < 0.3:
        for aa in (a - 0.26, a + 0.2):   # plastic feet blocks
            fbox(dm, F, aa, aa + 0.08, 0.0, z, d0 + 0.01, fd - 0.01, "IW_Bldg_SteelDark")


def gas_meter(mb, F, a):
    """Gas water heater 24-go 0.35 x 0.53 x 0.17 at 1.0-1.53 m with pipes and pipe cover, gas meter 0.22 x 0.25 x 0.15 at
    0.75 m beside it (R§2.6)."""
    dm = dmb(mb)
    hz0, hz1 = 0.62, 1.15
    bevel_slab(dm, F, a - 0.175, a + 0.175, hz0, hz1, 0.0, 0.17, "IW_Bldg_ACBody", bev=0.012)
    frect(dm, F, a - 0.12, a + 0.12, hz1 - 0.08, hz1 - 0.04, 0.174, "IW_Bldg_SteelDark")          # exhaust grille (r3: 4 mm proud)
    frect(dm, F, a - 0.05, a + 0.05, hz0 + 0.16, hz0 + 0.22, 0.174, "IW_Bldg_SteelGrey")           # badge-less panel
    fbox(dm, F, a - 0.15, a + 0.15, 0.22, hz0, 0.0, 0.11, "IW_Bldg_ACBody")                        # pipe cover
    for k, dx in enumerate((-0.11, -0.04, 0.03, 0.1)):
        tube(dm, [F.P(a + dx, 0.22, 0.06), F.P(a + dx, 0.0, 0.06)], 0.012, "IW_Bldg_PipeGrey" if k % 2 else "IW_Bldg_SteelBrown", sides=5)
    am = a + 0.48
    fbox(dm, F, am - 0.11, am + 0.11, 0.62, 0.87, 0.0, 0.15, "IW_Bldg_SteelGrey")
    frect(dm, F, am - 0.06, am + 0.06, 0.76, 0.81, 0.154, "IW_Bldg_SteelDark")
    tube(dm, [F.P(am - 0.05, 0.62, 0.07), F.P(am - 0.05, 0.0, 0.07)], 0.014, "IW_Bldg_SteelDark", sides=5)
    tube(dm, [F.P(am + 0.05, 0.62, 0.07), F.P(am + 0.05, 0.45, 0.07), F.P(a + 0.1, 0.45, 0.07)], 0.012, "IW_Bldg_SteelDark", sides=5)


def elec_meter(mb, F, a, z=1.55):
    """Smart electricity meter in a grey box 0.22 x 0.30 x 0.12 at 1.55-1.85 m with a conduit up to the eave (R§2.6)."""
    dm = dmb(mb)
    bevel_slab(dm, F, a - 0.11, a + 0.11, z, z + 0.30, 0.0, 0.12, "IW_Bldg_SteelGrey", bev=0.01)
    frect(dm, F, a - 0.07, a + 0.07, z + 0.14, z + 0.24, 0.124, "IW_Bldg_SteelDark")   # r3: 4 mm proud of the box face
    tube(dm, [F.P(a, z + 0.30, 0.03), F.P(a, z + 0.75, 0.03)], 0.012, "IW_Bldg_PipeGrey", sides=5)


def vent_hood(mb, F, a, z):
    """Kitchen / bath vent hood 0.18 cube, hooded, at 1.8-2.2 m (R§2.6)."""
    dm = dmb(mb)
    fbox(dm, F, a - 0.09, a + 0.09, z, z + 0.18, 0.0, 0.16, "IW_Bldg_ACBody")
    fbox(dm, F, a - 0.1, a + 0.1, z + 0.18, z + 0.2, 0.0, 0.19, "IW_Bldg_ACBody", skip_back=False)
    dm.poly_n([F.P(a - 0.075, z - 0.003, 0.02), F.P(a + 0.075, z - 0.003, 0.02), F.P(a + 0.075, z - 0.003, 0.14),
                F.P(a - 0.075, z - 0.003, 0.14)], (0, 0, -1), "IW_Bldg_SteelDark")   # r3: 3 mm under the hood


def rainpipe(mb, F, a, ztop):
    """Downpipe of a flat roof: 60 mm round pipe from a scupper box at the parapet, brackets every 1 m, shoe (R§2.2)."""
    dm = dmb(mb)
    d = 0.065
    fbox(dm, F, a - 0.09, a + 0.09, ztop - 0.55, ztop - 0.3, 0.0, 0.14, "IW_Bldg_PipeGrey")
    tube(dm, [F.P(a, ztop - 0.55, d), F.P(a, 0.12, d), F.P(a, 0.03, d + 0.09)], 0.03, "IW_Bldg_PipeGrey", sides=8)
    zz = 1.0
    while zz < ztop - 0.7:
        fbox(dm, F, a - 0.035, a + 0.035, zz, zz + 0.03, 0.0, d + 0.035, "IW_Bldg_PipeGrey")
        zz += 1.0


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


# U1 roofing by era (R§2.2, R§5 items 2 and 14): J-tile courses with an eave row of round lips, noshi ridge stacks and oni
# end tiles; slate (colonial) courses with folded steel caps; metal plain. Course pitch matches the RoofTile texture rows.
ROOF_STYLE = {"IW_Roof_TileGrey": "jtile", "IW_Roof_TileDark": "jtile", "IW_Roof_TileBlue": "jtile",
              "IW_Roof_SlateGrey": "slate", "IW_Roof_SlateDark": "slate"}
COURSE = {"jtile": (2.0 / 9, 0.028), "slate": (2.0 / 11, 0.012)}   # (course pitch along the slope, step height), metres
TILE_PITCH = 2.0 / 7          # J-tile roll pitch across the slope (RoofTile texture columns)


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


def plane_frame(poly):
    """(eave origin, eave direction e, up-slope direction s, upward normal n, slope length) of a roof plane whose first edge is
    the eave."""
    P0 = poly[0]
    e = norm(sub(poly[1], P0))
    n = newell(poly)
    if n[2] < 0:
        n = mul(n, -1)
    s = norm(cross(n, e))
    if dot(s, sub(poly[2], P0)) < 0:
        s = mul(s, -1)
    return P0, e, s, n, max(dot(sub(p, P0), s) for p in poly)


def roof_plane(mb, poly, mat, t, keep_edge, style):
    """One roof plane (top outline poly, first edge = eave): stepped courses for tile / slate (each course tilted so its lower
    edge stands `h` proud, the riser faces down the slope), slab underside and the chosen edge faces."""
    if style not in COURSE:
        extrude_down(mb, poly, t, mat, slope_basis(poly), keep_edge)
        return
    c, h = COURSE[style]
    P0, e, s, n, vmax = plane_frame(poly)
    k = 0
    while k * c < vmax - 1e-4:
        v0 = k * c
        v1 = min(vmax, v0 + c)
        cp = _clip(poly, lambda p: dot(sub(p, P0), s) - v0)
        cp = _clip(cp, lambda p: v1 - dot(sub(p, P0), s)) if len(cp) >= 3 else []
        if len(cp) >= 3:
            ds = [dot(sub(p, P0), s) for p in cp]
            top = [add(p, mul(n, h * (1 - (d - v0) / c))) for p, d in zip(cp, ds)]
            mb.poly_n(top, n, mat, [(dot(p, e), d) for p, d in zip(cp, ds)])
            lo = [p for p, d in zip(cp, ds) if abs(d - v0) < 1e-5]
            if len(lo) >= 2 and dot(sub(lo[-1], lo[0]), sub(lo[-1], lo[0])) > 1e-6:
                q0, q1 = lo[0], lo[-1]
                mb.poly_n([q0, q1, add(q1, mul(n, h)), add(q0, mul(n, h))], mul(s, -1), mat,
                          [(dot(q0, e), v0 - 0.03), (dot(q1, e), v0 - 0.03), (dot(q1, e), v0), (dot(q0, e), v0)])
        k += 1
    bot = [(p[0], p[1], p[2] - t) for p in poly]
    mb.poly(bot[::-1], mat)
    for i in range(len(poly)):
        if keep_edge(i):
            a, b = poly[i], poly[(i + 1) % len(poly)]
            mb.poly([bot[i], bot[(i + 1) % len(poly)], b, a], mat)


def roll(mb, p0, p1, r, up, mat, segs=4, cap0=True, cap1=False):
    """Upper half-cylinder from p0 to p1 around `up` (J-tile roll, ridge cap), optional half-disc end caps."""
    dn = norm(sub(p1, p0))
    side = norm(cross(dn, up))
    u2 = norm(cross(side, dn))
    ring = [add(mul(side, math.cos(math.pi * i / segs) * r), mul(u2, math.sin(math.pi * i / segs) * r)) for i in range(segs + 1)]
    L = math.sqrt(dot(sub(p1, p0), sub(p1, p0)))
    for i in range(segs):
        c0, c1 = ring[i], ring[i + 1]
        mb.poly_n([add(p0, c0), add(p0, c1), add(p1, c1), add(p1, c0)], norm(add(c0, c1)), mat,
                  [(i * 0.05, 0), ((i + 1) * 0.05, 0), ((i + 1) * 0.05, L), (i * 0.05, L)])
    if cap0:
        mb.poly_n([add(p0, c) for c in ring], mul(dn, -1), mat)
    if cap1:
        mb.poly_n([add(p1, c) for c in ring], dn, mat)


def oni(mb, p, out, sc, mat):
    """Oni-gawara end tile: a horned plaque 0.58 x 0.46 (x sc) facing `out` (horizontal), base at p (R§2.2: 0.35-0.60 tall)."""
    o = norm((out[0], out[1], 0.0))
    side = norm(cross(Z, o))
    outline = [(-0.27, 0.0), (0.27, 0.0), (0.29, 0.28), (0.21, 0.42), (0.12, 0.33), (0.0, 0.46), (-0.12, 0.33), (-0.21, 0.42),
               (-0.29, 0.28)]
    th = 0.09 * max(sc, 0.7)

    def P(u, w, d):
        return add(add(add(p, mul(side, u * sc)), (0.0, 0.0, w * sc)), mul(o, d))
    cu, cw = 0.0, 0.2
    for d, nn in ((0.06, o), (0.06 - th, mul(o, -1))):
        for i in range(len(outline)):
            a, b = outline[i], outline[(i + 1) % len(outline)]
            mb.poly_n([P(cu, cw, d), P(a[0], a[1], d), P(b[0], b[1], d)], nn, mat)
    for i in range(len(outline)):
        a, b = outline[i], outline[(i + 1) % len(outline)]
        en = norm(add(mul(side, b[1] - a[1]), (0, 0, -(b[0] - a[0]))))
        if dot(en, add(mul(side, (a[0] + b[0]) / 2 - cu), (0, 0, (a[1] + b[1]) / 2 - cw))) < 0:
            en = mul(en, -1)
        mb.poly_n([P(a[0], a[1], 0.06), P(b[0], b[1], 0.06), P(b[0], b[1], 0.06 - th), P(a[0], a[1], 0.06 - th)], en, mat)


def line_up(dn):
    """Unit vector perpendicular to the line direction dn in its vertical plane, pointing up."""
    hz = cross(dn, Z)
    if dot(hz, hz) < 1e-9:
        return (1.0, 0.0, 0.0)
    up = norm(cross(hz, dn))
    return up if up[2] > 0 else mul(up, -1)


def ridge_stack(mb, a, b, mat, style, layers=2, w0=0.26, oni_a=0.0, oni_b=0.0, sink=0.03):
    """Ridge along a -> b. J-tile: `layers` noshi courses (35 mm, each 20 mm narrower) under a round kanmuri cap, oni plaques
    of size oni_a / oni_b at the ends (0 = none). Slate / metal: folded steel cap 0.18 wide, 50 mm tall."""
    dn = norm(sub(b, a))
    up = line_up(dn)
    side = norm(cross(dn, up))
    a2, b2 = sub(a, mul(dn, 0.03)), add(b, mul(dn, 0.03))
    A = sub(b2, a2)
    if style == "jtile":
        z = -sink
        for j in range(layers):
            w = w0 - 0.02 * j
            o = add(add(a2, mul(side, -w / 2)), mul(up, z))
            obox(mb, o, A, mul(side, w), mul(up, 0.035), mat, skip=[mul(up, -1)])
            z += 0.035
        roll(mb, add(a2, mul(up, z)), add(b2, mul(up, z)), 0.085, up, mat, segs=5, cap0=True, cap1=True)
        if oni_a > 0:
            oni(mb, add(a2, mul(up, -sink - 0.04)), mul(dn, -1), oni_a, mat)
        if oni_b > 0:
            oni(mb, add(b2, mul(up, -sink - 0.04)), dn, oni_b, mat)
    else:
        top = mul(up, 0.05)
        for sgn in (-1, 1):
            edge = add(mul(side, 0.09 * sgn), mul(up, 0.0))
            pts = [add(a2, top), add(b2, top), add(b2, edge), add(a2, edge)]
            mb.poly_n(pts, norm(add(mul(side, 0.6 * sgn), up)), mat)
            mb.poly_n(pts[::-1], norm(add(mul(side, -0.6 * sgn), mul(up, -1))), mat)


def eave_lips(mb, poly, mat, r=0.072, L=0.30):
    """J-tile eave row (noki-gawara): a round lip on every roll of the first course, so the eave edge reads scalloped against
    the sky (R§2.2: rounded front lip 50-60 mm)."""
    c, h = COURSE["jtile"]
    P0, e, s, n, vmax = plane_frame(poly)
    ua = dot(P0, e)
    Le = math.sqrt(dot(sub(poly[1], P0), sub(poly[1], P0)))
    k0 = math.ceil((ua - TILE_PITCH * 0.25) / TILE_PITCH)
    k = k0
    while True:
        u = TILE_PITCH * (k + 0.25)
        x = u - ua
        k += 1
        if x > Le - 0.12:
            break
        if x < 0.12:
            continue
        base = add(add(add(P0, mul(e, x)), mul(n, h * 0.5)), mul(s, -0.004))   # U1 r3: lip face 4 mm proud of the riser (no z-fight)
        roll(mb, base, add(base, mul(s, L)), r, n, mat, segs=4, cap0=True)


def _pipe_path_down(mb, pts, mat, r=0.03):
    tube(mb, pts, r, mat, sides=8)


def roof_pitched(mb, W, D, z_eave, z_ridge, kind, mat, wall_mat, overhang=0.6, verge=0.35, t=0.14, caps=False,
                 gutter=True, cap_mat=None, style=None, fascia_mat=None, pipe_mat=None, pipes=True):
    """Hip or gable roof over the box [-W/2, W/2] x [-D/2, D/2]; ridge along the longer side.
    Built in a frame with the long axis = X, rotated by 90 deg when D > W.
    U1 (R§2.2): courses per roofing era, eave box (fascia 0.19, horizontal soffit with a vent strip), half-round 120 mm gutters
    on brackets every 0.55 m, 60 mm downpipes with swan-necks, J-tile eave lips / verge rolls / noshi ridges with oni tiles."""
    swap = D > W
    Lx, Ly = (D / 2, W / 2) if swap else (W / 2, D / 2)
    style = style or ROOF_STYLE.get(mat, "metal")
    urng = U()
    fascia_mat = fascia_mat or ("IW_Bldg_Fascia", "IW_Bldg_FasciaBrown", "IW_Bldg_SteelGrey")[
        0 if urng.random() < 0.45 else (1 if urng.random() < 0.55 else 2)]
    pipe_mat = pipe_mat or ("IW_Bldg_PipeGrey" if urng.random() < 0.5 else ("IW_Bldg_PipeBrown" if urng.random() < 0.5 else "IW_Bldg_PipeIvory"))

    def R(p):
        return (-p[1], p[0], p[2]) if swap else p

    o = overhang
    s = (z_ridge - z_eave) / Ly
    ze = z_eave - s * o
    zr = z_ridge
    out = MB()
    det = dmb(mb) if CTX.det is not None else out
    cm = cap_mat or mat
    h = COURSE.get(style, (0, 0.0))[1]
    if kind == "gable":
        R0, R1 = (-Lx - verge, 0, zr), (Lx + verge, 0, zr)
        front = [(-Lx - verge, -Ly - o, ze), (Lx + verge, -Ly - o, ze), R1, R0]
        back = [(Lx + verge, Ly + o, ze), (-Lx - verge, Ly + o, ze), R0, R1]
        planes = [[R(p) for p in poly] for poly in (front, back)]
        for pr in planes:
            roof_plane(out, pr, mat, t, lambda i: i != 2, style)
        for sx in (-1, 1):
            tri = [(sx * Lx, -Ly * sx, z_eave), (sx * Lx, Ly * sx, z_eave), (sx * Lx, 0, zr - 0.02)]
            out.poly([R(p) for p in tri], wall_mat)
        x0, x1, y0, y1 = -Lx - verge, Lx + verge, -Ly - o, Ly + o
        runs = [((x0, y0), (x1, y0), (0, -1)), ((x1, y1), (x0, y1), (0, 1))]
    else:
        rl = max(0.0, Lx - Ly)
        R0, R1 = (-rl, 0, zr), (rl, 0, zr)
        x0, x1, y0, y1 = -Lx - o, Lx + o, -Ly - o, Ly + o
        polys = [[(x0, y0, ze), (x1, y0, ze), R1, R0], [(x1, y1, ze), (x0, y1, ze), R0, R1],
                 [(x1, y0, ze), (x1, y1, ze), R1], [(x0, y1, ze), (x0, y0, ze), R0]]
        planes = []
        for poly in polys:
            if len(poly) == 4 and rl < 1e-3:
                poly = poly[:3]
            pr = [R(p) for p in poly]
            planes.append(pr)
            roof_plane(out, pr, mat, t, lambda i: i == 0, style)
        runs = [((x0, y0), (x1, y0), (0, -1)), ((x1, y0), (x1, y1), (1, 0)), ((x1, y1), (x0, y1), (0, 1)), ((x0, y1), (x0, y0), (-1, 0))]
    # ---- eave box: fascia (behind the tile drip edge), horizontal soffit with a vent strip
    fi = 0.05 if style == "jtile" else 0.012
    fh = max(0.19, t + 0.07)
    zs = ze - fh
    zt = ze - min(t, 0.1) * 0.5
    for ri, ((ax, ay), (bx, by), (nx, ny)) in enumerate(runs):
        dx, dy = bx - ax, by - ay
        Lr = math.hypot(dx, dy)
        ex, ey = dx / Lr, dy / Lr
        hip_run = kind != "gable"
        ins = fi if hip_run else 0.0      # fascia ends meet at the hip corners; gable fascia runs under the barge boards

        def RP(u, d, z):   # point u along the run, d inward from the eave line
            return R((ax + ex * u - nx * d, ay + ey * u - ny * d, z))
        a_f0, a_f1 = ins, Lr - ins
        fq = [RP(a_f0, fi, zs), RP(a_f1, fi, zs), RP(a_f1, fi, zt), RP(a_f0, fi, zt)]
        nrm = R((nx, ny, 0.0))
        out.poly_n(fq, nrm, fascia_mat)
        mi = 0.025 if hip_run else 0.0   # r3: bottom strips mitred at the hip corners (were overlapping squares)
        out.poly_n([RP(a_f0, fi, zs), RP(a_f1, fi, zs), RP(a_f1 - mi, fi + 0.025, zs), RP(a_f0 + mi, fi + 0.025, zs)], (0, 0, -1),
                   fascia_mat)
        # soffit: from behind the fascia to the wall line (inset o), trapezoid on hip runs
        wi = o if hip_run else o
        if hip_run:
            sq = [RP(fi + 0.025, fi + 0.025, zs), RP(Lr - fi - 0.025, fi + 0.025, zs), RP(Lr - wi, wi, zs), RP(wi, wi, zs)]
        else:
            sq = [RP(0.03, fi + 0.025, zs), RP(Lr - 0.03, fi + 0.025, zs), RP(Lr - 0.03, wi, zs), RP(0.03, wi, zs)]
        out.poly_n(sq, (0, 0, -1), "IW_Bldg_Soffit", uv=[(0, 0), (Lr, 0), (Lr, wi), (0, wi)])
        if wi > 0.25:
            v0, v1 = (wi, wi) if hip_run else (0.3, 0.3)
            out.poly_n([RP(v0, wi - 0.09, zs - 0.002), RP(Lr - v1, wi - 0.09, zs - 0.002), RP(Lr - v1, wi - 0.06, zs - 0.002),
                        RP(v0, wi - 0.06, zs - 0.002)], (0, 0, -1), "IW_Bldg_SteelDark")
        if not gutter:
            continue
        # ---- half-round gutter 120 mm, hung just under the drip edge, bead on the outer lip, brackets every 0.55 m
        gr = 0.06
        gd = fi - 0.075                     # centre line, measured inward from the eave line (negative: outside)
        gz = ze - min(t, 0.1) - 0.035 - 0.003 * (ri % 2)   # U1 r3: crossing hip-corner runs 3 mm apart (no coplanar faces)
        ext = (0.075 - fi + gr) if hip_run else 0.0
        g0, g1 = -ext, Lr + ext
        tube(det, [RP(g0, gd, gz), RP(g1, gd, gz)], gr, pipe_mat, sides=5, half=True)
        pipe4(det, RP(g0, gd - gr - 0.006, gz + 0.004), RP(g1, gd - gr - 0.006, gz + 0.004), 0.014, pipe_mat)
        if not hip_run:
            for uu, sg in ((g0, -1), (g1, 1)):
                det.poly_n([RP(uu, gd - gr * math.cos(math.pi * i / 4), gz - gr * math.sin(math.pi * i / 4)) for i in range(5)],
                           R((ex * sg, ey * sg, 0.0)), pipe_mat)
        for uu in slots(Lr, 0.25, 0.55):
            p_in, p_out = RP(uu, fi, gz + 0.001), RP(uu, gd - gr - 0.02, gz + 0.001)   # r3: 3 mm under the bead's faces
            pipe4(det, p_in, p_out, 0.012, "IW_Bldg_SteelGrey" if pipe_mat == "IW_Bldg_PipeGrey" else pipe_mat)
        # ---- downpipes with swan-necks (1 per run, near a wall corner; R§2.2 one per 8-10 m of gutter, at the corners)
        if not pipes:
            continue
        nb = R((nx, ny, 0.0))
        wall_half = (Lr - 2 * o) / 2 if hip_run else Lx
        if nb[1] < -0.7 or nb[1] > 0.7:
            ends = [0] if urng.random() < 0.5 else [1]
        elif swap and abs(nb[0]) > 0.7 and kind == "gable":
            ends = [None]
        else:
            continue
        for end in ends:
            cands = [Lr / 2 - wall_half + 0.3, Lr / 2 + wall_half - 0.3]
            if end is None:   # the end nearer the street (building -y)
                end = 0 if RP(cands[0], 0, 0)[1] < RP(cands[1], 0, 0)[1] else 1
            uu = cands[end]
            zp1 = zs - 0.10
            dz = (o - 0.09 - gd) * 0.9
            pts = [RP(uu, gd, gz - gr + 0.01), RP(uu, gd, zp1), RP(uu, o - 0.065, zp1 - dz), RP(uu, o - 0.065, 0.16),
                   RP(uu, o - 0.17, 0.04)]
            tube(det, pts, 0.03, pipe_mat, sides=8)
            zz = 1.0
            while zz < zp1 - dz - 0.4:
                pipe4(det, RP(uu, o, zz), RP(uu, o - 0.07, zz), 0.035, pipe_mat)
                zz += 1.0
    # ---- verges (gable): barge boards, J-tile verge rolls
    if kind == "gable":
        for sx in (-1, 1):
            xv = sx * (Lx + verge)
            for ye in (-Ly - o, Ly + o):
                # U1 r3: the barge board stands 4 mm proud of the verge (slab edge) and 5 mm past the eave line, so its faces
                # never lie in the plane of the slab edge faces or the gutter end caps (review U1-2 Buildings 1)
                xb = xv + sx * 0.004
                A0, A1 = (xb, ye, ze - t * 0.3), (xb, 0.0, zr - t * 0.3)
                A0 = add(A0, mul(norm(sub(A0, A1)), 0.005))
                obox(out, R(A0), R(sub(A1, A0)), R((-sx * 0.034, 0, 0)), (0, 0, -0.2), fascia_mat)
                if style == "jtile":
                    B0 = (xv - sx * 0.07, ye, ze + h)
                    B1 = (xv - sx * 0.07, 0.0, zr + h * 0.5)
                    pl = planes[0] if ye < 0 else planes[1]
                    roll(det if CTX.det is not None else out, R(B0), R(B1), 0.07, plane_frame(pl)[3], cm, segs=4, cap0=True)
    # ---- J-tile eave lips, ridges
    if style == "jtile":
        for pr in planes:
            eave_lips(det if CTX.det is not None else out, pr, mat)
        heavy = caps
        if kind == "gable":
            ridge_stack(out, R((-Lx - verge, 0, zr + h)), R((Lx + verge, 0, zr + h)), cm, "jtile", layers=5 if heavy else 3,
                        oni_a=1.0 if heavy else 0.7, oni_b=1.0 if heavy else 0.7)
        else:
            rl = max(0.0, Lx - Ly)
            if rl > 0.05:
                ridge_stack(out, R((-rl, 0, zr + h)), R((rl, 0, zr + h)), cm, "jtile", layers=5 if heavy else 2,
                            oni_a=1.0 if heavy else 0.0, oni_b=1.0 if heavy else 0.0)
            for (cx, cy), rx in (((x0, y0), -rl), ((x1, y0), rl), ((x1, y1), rl), ((x0, y1), -rl)):
                ridge_stack(out, R((cx, cy, ze + h)), R((rx, 0, zr + h)), cm, "jtile", layers=3 if heavy else 2, w0=0.24,
                            oni_a=0.55 if heavy else 0.0, sink=0.04)
    else:
        if kind == "gable":
            ridge_stack(out, R((-Lx - verge, 0, zr + h)), R((Lx + verge, 0, zr + h)), cm, style)
        else:
            rl = max(0.0, Lx - Ly)
            if rl > 0.05:
                ridge_stack(out, R((-rl, 0, zr + h)), R((rl, 0, zr + h)), cm, style)
            for (cx, cy), rx in (((x0, y0), -rl), ((x1, y0), rl), ((x1, y1), rl), ((x0, y1), -rl)):
                ridge_stack(out, R((cx, cy, ze + h)), R((rx, 0, zr + h)), cm, style)
    mb.append(out)
    return ze


def roof_flat(mb, pts, z_top, parapet, coping="IW_Bldg_SteelGrey", inset=0.15):
    """Flat roof with parapet over a convex footprint polygon pts (CCW, 2D)."""
    inner = offset_convex(pts, inset)
    zr = z_top - parapet
    mb.poly([(p[0], p[1], zr) for p in inner], "IW_Roof_Flat")
    n = len(pts)
    oo = offset_convex(pts, -0.03)          # U1: coping cap (kasagi) 30 mm over both faces, 40 mm drip lip outside (R§0 bevel/
    ii = offset_convex(pts, inset + 0.03)   # shadow line at every parapet top)
    zc = z_top + 0.04
    for i in range(n):
        j = (i + 1) % n
        a, b = inner[i], inner[j]
        A, B = pts[i], pts[j]
        # inner parapet face (normal inward)
        mb.poly([(b[0], b[1], zr), (a[0], a[1], zr), (a[0], a[1], z_top), (b[0], b[1], z_top)], "IW_Bldg_Concrete")
        mb.poly([(oo[i][0], oo[i][1], zc), (oo[j][0], oo[j][1], zc), (ii[j][0], ii[j][1], zc), (ii[i][0], ii[i][1], zc)], coping)
        mb.poly([(oo[i][0], oo[i][1], z_top - 0.04), (oo[j][0], oo[j][1], z_top - 0.04), (oo[j][0], oo[j][1], zc), (oo[i][0], oo[i][1], zc)], coping)
        mb.poly([(A[0], A[1], z_top - 0.04), (oo[i][0], oo[i][1], z_top - 0.04), (oo[j][0], oo[j][1], z_top - 0.04), (B[0], B[1], z_top - 0.04)], coping)
        mb.poly([(ii[j][0], ii[j][1], z_top - 0.02), (ii[i][0], ii[i][1], z_top - 0.02), (ii[i][0], ii[i][1], zc), (ii[j][0], ii[j][1], zc)], coping)
        mb.poly([(b[0], b[1], z_top - 0.02), (ii[j][0], ii[j][1], z_top - 0.02), (ii[i][0], ii[i][1], z_top - 0.02), (a[0], a[1], z_top - 0.02)], coping)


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


def walls(mb, pts, z0, z1, mat, bevel=0.0):
    """Wall ring; U1: registered as pending quads so windows and doors can cut openings (flushed after the building).
    U1 round 2 (review U1-1 Buildings 5): bevel > 0 cuts every corner with a 45 degree chamfer of that leg (mortar corner bead),
    so the low sun draws the corner line."""
    n = len(pts)
    if bevel <= 0:
        for i in range(n):
            wallq(mb, pts[i], pts[(i + 1) % n], z0, z1, mat)
        return
    def d(i):
        a, b = pts[i], pts[(i + 1) % n]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        return ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
    for i in range(n):
        a, b, e = pts[i], pts[(i + 1) % n], d(i)
        wallq(mb, (a[0] + e[0] * bevel, a[1] + e[1] * bevel), (b[0] - e[0] * bevel, b[1] - e[1] * bevel), z0, z1, mat)
        en = d((i + 1) % n)
        mb.poly([(b[0] - e[0] * bevel, b[1] - e[1] * bevel, z0), (b[0] + en[0] * bevel, b[1] + en[1] * bevel, z0),
                 (b[0] + en[0] * bevel, b[1] + en[1] * bevel, z1), (b[0] - e[0] * bevel, b[1] - e[1] * bevel, z1)], mat)


TRIM_WALLS = {"IW_Bldg_SidingMetal", "IW_Bldg_Galvalume", "IW_Bldg_WhitePanel"}


def corner_finish(mb, W, D, z0, z1, wm, trim_only=False):
    """U1 round 2 (review U1-1 Buildings 5, R§2.3): siding / panel houses get 70 mm L-shaped corner trims 10 mm proud (both legs,
    in the wall's own material); mortar corners are chamfered by walls(bevel=...)."""
    if wm not in TRIM_WALLS and not trim_only:
        return
    dm = dmb(mb)
    for F_ in rect_facades(-W / 2, W / 2, -D / 2, D / 2):
        for a0, a1, t, zt in ((-0.01, 0.07, 0.01, z1), (F_.L - 0.07, F_.L + 0.012, 0.012, z1 - 0.003)):   # r3: legs 10 / 12 mm
            fbox(dm, F_, a0, a1, z0 + 0.012, zt, 0.0, t, wm, extra_skip=[(0, 0, -1)])   # proud; U2: tops 3 mm apart (corner cap)


def rect(W, D, x0=None, y0=None):
    x0 = -W / 2 if x0 is None else x0
    y0 = -D / 2 if y0 is None else y0
    return [(x0, y0), (x0 + W, y0), (x0 + W, y0 + D), (x0, y0 + D)]


# =============================================================================================== front yard (W§4 A)
LAYOUT_WALLS = []


# U1 round 2 (review U1-1 Buildings 1, 2, 4; R§2.3, R§2.5): the front-yard block walls use the visual language of the streets
# owner's layout walls (streets_world.block_wall: footing 50 mm proud, 400 x 200 module with 4 mm recessed bed joints as geometry,
# pierced decorative row with real webs, capping 25 mm wider each side, buttresses over 1.2 m, contact shadow at the foot), gate
# piers with a cap carry the intercom, mailbox and a BLANK nameplate (no 表札), parking pads fit the layout car on them (cut joints,
# oil stain), a few get an aluminium carport.
YARD_Z0 = 0.06          # top of the concrete footing; block courses of 0.2 m start here (streets_world.WALL_Z0)


def seg_frame(a, b):
    """Facade frame of a wall run from 2D point a to b (r along the run, n on its right)."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    r = (dx / L, dy / L, 0.0)
    return Fa((a[0], a[1], 0.0), r, (r[1], -r[0], 0.0), L)


def block_run(mb, dm, dec, F, s0, s1, bh, pierced=False, ends=(True, True), us=0.0, buttress=0, cap_from=0.0,
              wall="IW_Bldg_BlockWall", foot_dz=0.0):
    """One straight block wall run along F from s0 to s1 (R§2.3). Returns the built height (footing + whole courses).
    foot_dz raises the footing top (r3: side returns +3 mm, so their footing does not share the front footing's top plane)."""
    t = 0.15 if bh > 1.0 + 1e-6 else 0.12
    zc = YARD_Z0
    nc = max(1, int(round((bh - zc) / 0.2)))
    bh = zc + 0.2 * nc
    L = s1 - s0
    YARD["wall_m"] += L
    YARD["pierced_m"] += L if pierced and nc >= 3 else 0.0
    hb = t / 2 + 0.05
    fprofile(mb, F, s0 - (0.055 if ends[0] else 0.0), s1 + (0.055 if ends[1] else 0.0),   # r3: 5 mm past a side-return footing
             [(-hb, -0.08), (hb, -0.08), (hb, zc - 0.012 + foot_dz), (hb - 0.012, zc + foot_dz), (-hb + 0.012, zc + foot_dz),
              (-hb, zc - 0.012 + foot_dz)], "IW_Bldg_WallCap")
    pk = nc - 2 if pierced and nc >= 3 else -9
    for sg in (1, -1):
        nrm = mul(F.n, sg)
        df, dg = sg * t / 2, sg * (t / 2 - 0.004)

        def U_(ss):
            return sg * (us + ss - s0)
        for k in range(nc):
            z0, z1 = zc + 0.2 * k, zc + 0.2 * (k + 1)
            if k == pk:
                continue
            zf0 = z0 + (0.005 if k > 0 and k - 1 != pk else 0.0)
            zf1 = z1 - (0.005 if k < nc - 1 and k + 1 != pk else 0.0)
            mb.poly_n([F.P(s0, zf0, df), F.P(s1, zf0, df), F.P(s1, zf1, df), F.P(s0, zf1, df)], nrm, wall,
                      [(U_(s0), zf0 - zc - 0.005), (U_(s1), zf0 - zc - 0.005), (U_(s1), zf1 - zc - 0.005), (U_(s0), zf1 - zc - 0.005)])
            if k < nc - 1 and k + 1 != pk and k != pk:   # recessed bed joint, 10 mm high, 4 mm deep
                zj0, zj1 = z1 - 0.005, z1 + 0.005
                mb.poly_n([F.P(s0, zj0, dg), F.P(s1, zj0, dg), F.P(s1, zj1, dg), F.P(s0, zj1, dg)], nrm, "IW_Bldg_BlockMortar")
                mb.poly_n([F.P(s0, zj0, dg), F.P(s1, zj0, dg), F.P(s1, zj0, df), F.P(s0, zj0, df)], Z, wall)
                mb.poly_n([F.P(s0, zj1, dg), F.P(s1, zj1, dg), F.P(s1, zj1, df), F.P(s0, zj1, df)], (0, 0, -1), wall)
        if pk >= 0:   # decorative pierced row: cutout card on both faces, two-sided (the far card is seen through the holes)
            zp0, zp1 = zc + 0.2 * pk, zc + 0.2 * (pk + 1)
            q = [F.P(s0, zp0, df), F.P(s1, zp0, df), F.P(s1, zp1, df), F.P(s0, zp1, df)]
            uv = [(U_(s0) / 1.6, 0), (U_(s1) / 1.6, 0), (U_(s1) / 1.6, 1), (U_(s0) / 1.6, 1)]
            mb.poly_n(q, nrm, "IW_Bldg_BlockPierced", uv)
            mb.poly_n(q, mul(nrm, -1), "IW_Bldg_BlockPierced", uv)
        # contact shadow at the foot: sloped decal from the footing edge 0.35 m out, alpha fades outwards
        o0, o1 = sg * (hb + 0.002), sg * (hb + 0.35)
        dec.poly_n([F.P(s0, 0.025, o0), F.P(s1, 0.025, o0), F.P(s1, -0.045, o1), F.P(s0, -0.045, o1)], Z, "IW_Bldg_ContactShadow",
                   [((us) / 2, 0), ((us + L) / 2, 0), ((us + L) / 2, 1), (us / 2, 1)])
    if pk >= 0:   # bed faces and the webs between the openings (one every 0.4 m, on the block joints)
        zp0, zp1 = zc + 0.2 * pk, zc + 0.2 * (pk + 1)
        mb.poly_n([F.P(s0, zp0, -t / 2), F.P(s1, zp0, -t / 2), F.P(s1, zp0, t / 2), F.P(s0, zp0, t / 2)], Z, wall)
        mb.poly_n([F.P(s0, zp1, -t / 2), F.P(s1, zp1, -t / 2), F.P(s1, zp1, t / 2), F.P(s0, zp1, t / 2)], (0, 0, -1), wall)
        sx = s0 + (math.ceil(us / 0.4 - 1e-6) * 0.4 - us)
        while sx <= s1 + 1e-6:
            if min(s1 - 0.002, sx + 0.01) - max(s0 + 0.002, sx - 0.01) > 0.004:   # r3: 2 mm inside the run ends
                fbox(mb, F, max(s0 + 0.002, sx - 0.01), min(s1 - 0.002, sx + 0.01), zp0, zp1, -t / 2 + 0.002, t / 2 - 0.002, wall,
                     skip_back=False, extra_skip=[Z, (0, 0, -1)])
            sx += 0.4
    for e, want in ((0, -1), (1, 1)):
        if ends[e]:
            ss = s1 if e else s0
            mb.poly_n([F.P(ss, zc, -t / 2), F.P(ss, zc, t / 2), F.P(ss, bh, t / 2), F.P(ss, bh, -t / 2)], mul(F.r, want), wall)
    # capping (笠木): 0.6 m pieces, 6 mm joints over a mortar bed, 25 mm wider each side, 60 mm tall, chamfered top
    hc = t / 2 + 0.025
    cap = [(-hc, bh), (hc, bh), (hc, bh + 0.042), (hc - 0.014, bh + 0.06), (-hc + 0.014, bh + 0.06), (-hc, bh + 0.042)]
    c0 = s0 + cap_from
    mb.poly_n([F.P(c0, bh, -t / 2), F.P(s1, bh, -t / 2), F.P(s1, bh, t / 2), F.P(c0, bh, t / 2)], Z, "IW_Bldg_BlockMortar")
    n = max(1, int(round((s1 - c0) / 0.6)))
    for i in range(n):
        ga = c0 + (s1 - c0) * i / n + (0.003 if i > 0 else 0.0)
        gb = c0 + (s1 - c0) * (i + 1) / n - (0.003 if i < n - 1 else 0.0)
        fprofile(mb, F, ga, gb, cap, "IW_Bldg_WallCap")
    # buttresses (控壁) 0.19 x 0.4 m every 3.4 m on the `buttress` side when the wall is over 1.2 m (R§2.3)
    if bh > 1.2 and buttress:
        nb = int(L // 3.4)
        for k in range(1, nb + 1):
            sb = s0 + (L * k / (nb + 1) if L / (nb + 1) <= 3.4 else 3.4 * k)
            YARD["buttresses"] += 1
            d0, d1 = (t / 2, t / 2 + 0.4) if buttress > 0 else (-t / 2 - 0.4, -t / 2)
            fbox(mb, F, sb - 0.095, sb + 0.095, 0.0, bh - 0.2, d0, d1, wall, skip_back=False,
                 extra_skip=[(0, 0, -1), Z, mul(F.n, -buttress)])
            bevel_slab(mb, Fa(F.P(sb + 0.11, 0, d0 - 0.01 if buttress > 0 else d1 + 0.01), mul(F.r, -1), mul(F.n, buttress), 0.22),
                       0.0, 0.22, bh - 0.2, bh - 0.17, 0.0, 0.42, "IW_Bldg_WallCap", bev=0.008)
    return bh


def fence_top(dm, F, s0, s1, z0, fh, us=0.0):
    """Black steel bar fence on a block wall (block_fence, W§4 A): bar card, top and bottom rails, posts every ~2 m."""
    L = s1 - s0
    q = [F.P(s0, z0, 0), F.P(s1, z0, 0), F.P(s1, z0 + fh, 0), F.P(s0, z0 + fh, 0)]
    uv = [(us, 0), (us + L, 0), (us + L, 1), (us, 1)]
    dm.poly_n(q, F.n, "IW_Bldg_Fence", uv)
    dm.poly_n(q, mul(F.n, -1), "IW_Bldg_Fence", uv)
    fbox(dm, F, s0 + 0.003, s1 - 0.003, z0 + fh - 0.035, z0 + fh, -0.02, 0.02, "IW_Bldg_SteelDark", skip_back=False)   # r3: rails
    fbox(dm, F, s0 + 0.003, s1 - 0.003, z0, z0 + 0.03, -0.015, 0.015, "IW_Bldg_SteelDark", skip_back=False,       # end inside
         extra_skip=[(0, 0, -1)])                                                                                 # the end posts
    npst = max(1, int(math.ceil(L / 2.0)))
    for i in range(npst + 1):
        x = min(s1 - 0.025, max(s0 + 0.025, s0 + L * i / npst))
        fbox(dm, F, x - 0.025, x + 0.025, z0, z0 + fh + 0.01, -0.025, 0.025, "IW_Bldg_SteelDark", skip_back=False,
             extra_skip=[(0, 0, -1)])


def gate_pier(mb, dm, x, y, top, mat, lamp=False):
    """Gate pier (門柱, R§2.5) 0.36 m square with a chamfered 0.42 m cap."""
    YARD["piers"] += 1
    box(mb, x - 0.18, x + 0.18, y - 0.18, y + 0.18, 0.0, top - 0.07, mat)
    Fc = Fa((x - 0.21, y, 0.0), (1, 0, 0), (0, -1, 0), 0.42)
    fprofile(mb, Fc, 0.0, 0.42, [(-0.21, top - 0.07), (0.21, top - 0.07), (0.21, top - 0.03), (0.17, top), (-0.17, top),
                                 (-0.21, top - 0.03)], "IW_Bldg_WallCap")
    if lamp:   # small gate lamp on the cap (unlit globe)
        box(dm, x - 0.08, x + 0.08, y - 0.08, y + 0.08, top, top + 0.03, "IW_Bldg_SteelDark")
        lit = fill_on() and V().random() < 0.7   # U2: most gate lamps are lit at night (night_only_emission)
        FILL["gate_lamps_lit"] += int(lit)
        box(dm, x - 0.065, x + 0.065, y - 0.065, y + 0.065, top + 0.03, top + 0.21, "IW_Bldg_PorchLamp" if lit else "IW_Bldg_LampFrost")
        box(dm, x - 0.075, x + 0.075, y - 0.075, y + 0.075, top + 0.21, top + 0.235, "IW_Bldg_SteelDark", skip=())


def entrance_kit(dm, Fp, ac, z_mail=0.72):
    """Intercom (0.10 x 0.15, centre 1.375), BLANK nameplate and mailbox (0.30 x 0.35 x 0.12) on face Fp around a = ac (R§2.5).
    The nameplate stays blank on purpose: no 表札, no names (W§5a)."""
    YARD["kits"] += 1
    fbox(dm, Fp, ac - 0.15, ac + 0.15, z_mail, z_mail + 0.35, 0.0, 0.12, "IW_Bldg_Mailbox")
    fbox(dm, Fp, ac - 0.11, ac + 0.11, z_mail + 0.28, z_mail + 0.295, 0.12, 0.123, "IW_Bldg_SteelDark", skip_back=False)   # slot
    fbox(dm, Fp, ac - 0.12, ac + 0.12, z_mail + 0.295, z_mail + 0.32, 0.12, 0.128, "IW_Bldg_Mailbox", skip_back=False)    # flap
    fbox(dm, Fp, ac - 0.10, ac + 0.10, z_mail + 0.42, z_mail + 0.52, 0.0, 0.015, "IW_Bldg_Nameplate")
    fbox(dm, Fp, ac - 0.05, ac + 0.05, 1.30, 1.45, 0.0, 0.03, "IW_Bldg_AluFrame")
    fbox(dm, Fp, ac - 0.016, ac + 0.016, 1.395, 1.427, 0.03, 0.036, "IW_Bldg_SteelDark", skip_back=False)    # camera lens
    fbox(dm, Fp, ac - 0.022, ac + 0.022, 1.32, 1.36, 0.03, 0.038, "IW_Bldg_LampFrost", skip_back=False)      # call button
    for zz in (1.37, 1.38):                                                                               # speaker slots
        fbox(dm, Fp, ac - 0.025, ac + 0.025, zz, zz + 0.004, 0.03, 0.032, "IW_Bldg_SteelDark", skip_back=False)


def yard_cars(b, W, D):
    """Layout car props standing on this building's front yard, as local rectangles (x0, x1, y0, y1, id, kit)."""
    yd = float(b.get("yard_depth", 0.0) or 0.0)
    out = []
    if CTX.xf is None:
        return out
    rot = CTX.xf[0]
    c, s_ = math.cos(rot), math.sin(rot)
    for cid, kit, cx, cy, facing in CTX.cars:
        lx, ly = to_local(cx, cy)
        if abs(lx) > W / 2 + 0.5 or not (-D / 2 - yd - 1.0 < ly < -D / 2 + 0.3):
            continue
        cw, cl = CAR_DIMS.get(kit, (1.7, 4.4))
        f = math.radians(facing)
        dx, dy = math.sin(f), math.cos(f)
        ax = (dx * c + dy * s_, -dx * s_ + dy * c)
        ex = abs(ax[0]) * cl / 2 + abs(ax[1]) * cw / 2
        ey = abs(ax[1]) * cl / 2 + abs(ax[0]) * cw / 2
        out.append((lx - ex, lx + ex, ly - ey, ly + ey, cid, kit))
    return out


def porch_steps_side(b, W, D, a_door, w, depth, cars):
    """+1 / -1 when a car on the pad stands in front of the door porch (the steps then run along the wall), else 0; and the
    landing depth that keeps 5 cm off the car."""
    xd = a_door - W / 2
    for x0, x1, y0, y1, _, _ in cars:
        if x0 < xd + w / 2 + 0.35 and x1 > xd - w / 2 - 0.35 and y1 > -D / 2 - depth - 0.05:
            gap = -D / 2 - y1
            side = -1 if (x0 + x1) / 2 > xd else 1
            return side, max(0.25, min(0.35, gap - 0.05))
    return 0, 0.35


LANE_GUTTER = 0.36       # covered U-gutter beside a lane without a kerb (streets_world.GUTTER_W)


def road_cuts(x0, x1, y0, y1):
    """R4S-6: half planes (point, normal) in the yard's coordinates that keep a pad off the lanes: the edge of every lane segment plus its gutter that the
    pad crosses (b_lal_00 stands at a bend: the far end of its pad lay on the asphalt)."""
    out = []
    if CTX.xf is None:
        return out
    c = to_local(*CTX.home)
    for pts, half in CTX.lanes:
        for p, q in zip(pts[:-1], pts[1:]):
            A, B = to_local(*p), to_local(*q)
            L = math.hypot(B[0] - A[0], B[1] - A[1])
            t = ((B[0] - A[0]) / L, (B[1] - A[1]) / L)
            n = (-t[1], t[0])
            if (c[0] - A[0]) * n[0] + (c[1] - A[1]) * n[1] < 0:
                n = (n[0] * -1, n[1] * -1)
            r = half + LANE_GUTTER
            inside = 0                                       # does the strip of this segment hold a piece of the pad?
            for i in range(9):
                for j in range(9):
                    x, y = x0 + (x1 - x0) * i / 8 - A[0], y0 + (y1 - y0) * j / 8 - A[1]
                    inside += -0.3 < x * t[0] + y * t[1] < L + 0.3 and abs(x * n[0] + y * n[1]) < r - 0.05
            if inside:
                out.append(((A[0] + n[0] * r, A[1] + n[1] * r), n))
    return out


def clipped(pts, cuts):
    for (px, py), (nx, ny) in cuts:
        pts = _clip(pts, lambda p: (p[0] - px) * nx + (p[1] - py) * ny) if len(pts) > 2 else []
    return pts


def poly_area(q):
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(q, q[1:] + q[:1]))) / 2


def parking_pad(mb, dec, x0, x1, y0, y1, cars, u):
    """Concrete parking pad (R§2.5): 30 mm slabs with 15 mm cut joints every ~2.2 m (and one along the middle of a double
    pad), a dark oil stain under the middle of each car."""
    g = 0.015
    YARD["pads"] += 1
    YARD["pads_fit_car"] += 1 if cars else 0
    cuts = road_cuts(x0, x1, y0, y1)
    if cuts:
        YARD["pads_cut"] = YARD.get("pads_cut", 0) + 1
    ny = max(1, int(round((y1 - y0) / 2.2)))
    nx = 2 if x1 - x0 > 3.8 else 1
    for i in range(ny):
        for j in range(nx):
            sx0 = x0 + (x1 - x0) * j / nx + (g / 2 if j > 0 else 0.0)
            sx1 = x0 + (x1 - x0) * (j + 1) / nx - (g / 2 if j < nx - 1 else 0.0)
            sy0 = y0 + (y1 - y0) * i / ny + (g / 2 if i > 0 else 0.0)
            sy1 = y0 + (y1 - y0) * (i + 1) / ny - (g / 2 if i < ny - 1 else 0.0)
            if not cuts:
                box(mb, sx0, sx1, sy0, sy1, 0.0, 0.03, "IW_Bldg_ConcretePad", skip=((0, 0, -1), (0, 1, 0)))
                continue
            top = clipped([(sx0, sy0, 0.03), (sx1, sy0, 0.03), (sx1, sy1, 0.03), (sx0, sy1, 0.03)], cuts)
            if len(top) < 3 or poly_area(top) < 0.05:
                continue
            mb.poly_n(top, Z, "IW_Bldg_ConcretePad")
            for a, c in zip(top, top[1:] + top[:1]):
                if a[1] < sy1 - 1e-6 or c[1] < sy1 - 1e-6:
                    mb.poly_n([(a[0], a[1], 0.0), (c[0], c[1], 0.0), c, a], (c[1] - a[1], a[0] - c[0], 0.0), "IW_Bldg_ConcretePad")
    for i in range(1, ny):
        yy = y0 + (y1 - y0) * i / ny
        q = clipped([(x0, yy - g / 2, 0.012), (x1, yy - g / 2, 0.012), (x1, yy + g / 2, 0.012), (x0, yy + g / 2, 0.012)], cuts)
        if len(q) > 2:
            mb.poly_n(q, Z, "IW_Bldg_BlockMortar")
    if nx == 2:
        xx = (x0 + x1) / 2
        q = clipped([(xx - g / 2, y0, 0.014), (xx + g / 2, y0, 0.014), (xx + g / 2, y1, 0.014), (xx - g / 2, y1, 0.014)], cuts)
        if len(q) > 2:
            mb.poly_n(q, Z, "IW_Bldg_BlockMortar")
    spots = [((c[0] + c[1]) / 2, (c[2] + c[3]) / 2 + (u.random() - 0.5) * 0.6) for c in cars] or [((x0 + x1) / 2, (y0 + y1) / 2)]
    for cx, cy in spots:
        sw, sl = 0.7 + 0.4 * u.random(), 0.9 + 0.6 * u.random()
        if any((cx + sx * sl - px) * nx_ + (cy + sy * sl - py) * ny_ < 0 for (px, py), (nx_, ny_) in cuts for sx in (-1, 1) for sy in (-1, 1)):
            continue                                            # no stain over the cut edge (R4S-6)
        dec.poly_n([(cx - sw / 2, cy - sl / 2, 0.0335), (cx + sw / 2, cy - sl / 2, 0.0335), (cx + sw / 2, cy + sl / 2, 0.0335),
                    (cx - sw / 2, cy + sl / 2, 0.0335)], Z, "IW_Bldg_OilStain", [(0, 0), (1, 0), (1, 1), (0, 1)])


def carport(mb, dm, x0, x1, y0, y1, side, u):
    """Aluminium carport (R§2.5): two 70 mm posts on the outer side of the pad, a beam on them, a frame with rafters and a bronze
    polycarbonate roof falling from 2.42 m (house side) to 2.30 m (street side)."""
    mat = "IW_Bldg_SteelBrown" if u.random() < 0.6 else "IW_Bldg_AluFrame"
    YARD["carports"] += 1
    xp = x0 + 0.06 if side < 0 else x1 - 0.06
    ya, yb = y0 + 0.45, y1 - 0.55
    zf, zb = 2.30, 2.42

    def zr(y):
        return zf + (zb - zf) * (y - y0) / (y1 - y0)
    for yy in (ya, yb):
        box(mb, xp - 0.035, xp + 0.035, yy - 0.035, yy + 0.035, 0.0, zr(yy) - 0.12, mat)
        box(dm, xp - 0.055, xp + 0.055, yy - 0.055, yy + 0.055, 0.03, 0.036, mat)    # base plate on the pad (r3: was in its edge)
    rx0, rx1 = x0 - 0.05, x1 + 0.05
    F = Fa((xp, y0, 0.0), (0, 1, 0), (1, 0, 0), y1 - y0)
    for xx, hh in ((xp, 0.15), (rx0 if side > 0 else rx1, 0.10)):     # main beam on the posts, front-edge beam opposite
        Fb = Fa((xx, y0, 0.0), (0, 1, 0), (1, 0, 0), y1 - y0)
        pts = [Fb.P(0, zf - hh, -0.035), Fb.P(Fb.L, zb - hh, -0.035), Fb.P(Fb.L, zb, -0.035), Fb.P(0, zf, -0.035)]
        for dd, sg in ((-0.037, -1), (0.037, 1)):   # r3: beam faces 2 mm proud of the 70 mm posts
            q = [Fb.P(0, zf - hh, dd), Fb.P(Fb.L, zb - hh, dd), Fb.P(Fb.L, zb, dd), Fb.P(0, zf, dd)]
            dm.poly_n(q, mul(Fb.n, sg), mat)
        dm.poly_n([Fb.P(0, zf - hh, -0.037), Fb.P(Fb.L, zb - hh, -0.037), Fb.P(Fb.L, zb - hh, 0.037), Fb.P(0, zf - hh, 0.037)], (0, 0, -1), mat)
        del pts
    for yy in (y0 + 0.03, y1 - 0.03):                                     # end frames
        box(dm, rx0, rx1, yy - 0.03, yy + 0.03, zr(yy) - 0.10, zr(yy), mat, skip=())
    k = max(2, int(round((y1 - y0) / 0.9)))
    for i in range(1, k):                                                 # rafters
        yy = y0 + (y1 - y0) * i / k
        box(dm, rx0, rx1, yy - 0.02, yy + 0.02, zr(yy) - 0.06, zr(yy), mat, skip=())
    q = [(rx0, y0, zf + 0.005), (rx1, y0, zf + 0.005), (rx1, y1, zb + 0.005), (rx0, y1, zb + 0.005)]
    dm.poly_n(q, Z, "IW_Bldg_Polycarbonate", [(0, 0), (rx1 - rx0, 0), (rx1 - rx0, y1 - y0), (0, y1 - y0)])
    dm.poly_n(q, (0, 0, -1), "IW_Bldg_Polycarbonate", [(0, 0), (rx1 - rx0, 0), (rx1 - rx0, y1 - y0), (0, y1 - y0)])
    del F


def front_yard(mb, b, rng, W, D, a_door, cars=None):
    fr = b.get("front") or {}
    yd = float(b.get("yard_depth", 0.0) or 0.0)
    if yd < 1.0 or b.get("_skip_front"):
        return
    dm, u = dmb(mb), U()
    dec = CTX.dec if CTX.dec is not None else MB()
    cars = cars or []
    yl = -D / 2 - yd                  # lot front (lane edge)
    yw = yl + 0.25                    # wall line
    park = bool(fr.get("parking_pad")) and yd >= 2.0
    ps = 1 if rng.random() < 0.5 else -1
    if park and cars:                 # review U1-1 Buildings 2: the pad is where the layout car stands, and long enough for it
        ps = -1 if sum((c[0] + c[1]) / 2 for c in cars) < 0 else 1
    openings, pad = [], None
    if park:
        c = ps * (W / 2 - 1.55)
        px0, px1 = c - 1.4, c + 1.4
        for cr in cars:
            px0, px1 = min(px0, cr[0] - 0.35), max(px1, cr[1] + 0.35)
        px0, px1 = max(px0, -W / 2), min(px1, W / 2)
        if px0 < -W / 2 + 0.6:
            px0 = -W / 2
        if px1 > W / 2 - 0.6:
            px1 = W / 2
        pad = (px0, px1)
        openings.append((px0, px1))
        parking_pad(mb, dec, px0, px1, yl, -D / 2, cars, u)
    xd = a_door - W / 2
    walk = None
    if not any(o0 - 0.5 <= xd <= o1 + 0.5 for o0, o1 in openings):
        walk = (xd - 0.55, xd + 0.55)
        openings.append(walk)
    wk = fr.get("wall", "none")
    if wk not in ("block", "block_fence"):
        if wk == "none" and b["type"] == "B" and park:   # 機能門柱: aluminium entrance post beside the pad (R§2.5)
            xp = pad[1] + 0.45 if ps < 0 else pad[0] - 0.45
            if -W / 2 + 0.15 < xp < W / 2 - 0.15:
                pm = "IW_Bldg_SteelDark" if u.random() < 0.5 else "IW_Bldg_AluFrame"
                yp = yw + 0.1
                for px, py, fc, hw, hl in (CTX.props if CTX.xf is not None else []):   # FR-718: a drinks machine beside it: the post stands behind the row, not before its side
                    lx, ly = to_local(px, py)
                    if abs(lx - xp) < hw + 0.6 and abs(ly - yp) < hl + 0.6 and abs(math.cos(math.radians(fc - b["facing"]))) > 0.99:
                        yp = max(yp, min(ly + hl + 0.55, -D / 2 - 1.5))
                        print("[world] entrance post of %s steps back from a prop: %.2f m from the street" % (b["id"], yp - yw))
                box(mb, xp - 0.11, xp + 0.11, yp - 0.05, yp + 0.05, 0.0, 1.30, pm)
                box(dm, xp - 0.13, xp + 0.13, yp - 0.07, yp + 0.07, 0.0, 0.02, pm)
                box(dm, xp - 0.12, xp + 0.12, yp - 0.06, yp + 0.06, 1.30, 1.33, pm, skip=())
                entrance_kit(dm, Fa((xp - 0.11, yp - 0.05, 0.0), (1, 0, 0), (0, -1, 0), 0.22), 0.11, z_mail=0.70)
                YARD["post_kits"] += 1
        return
    hb = 1.25 if wk == "block" else 1.0
    pierced = wk == "block" and u.random() < 0.6
    lpoles = []           # layout poles standing in the wall line: the wall stops 5 cm short of them (no pier there)
    for (px, py, h) in (CTX.poles if CTX.xf is not None else []):
        lx, ly = to_local(px, py)
        r = pole_r(h, 0.0)
        if -W / 2 - r < lx < W / 2 + r and abs(ly - yw) < 0.6 + r:
            lpoles.append((lx, ly, r))
    segs = [(-W / 2, W / 2)]
    for o0, o1 in sorted(openings + [(lx - r - 0.05, lx + r + 0.05) for lx, ly, r in lpoles if abs(ly - yw) < 0.15 + r]):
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
    # gate piers: both sides of the walkway opening; without one, a single pier at the inner edge of the pad (none across the drive)
    piers = []
    if walk:
        piers = [walk[0] - 0.18, walk[1] + 0.18]
    elif pad:
        piers = [pad[0] - 0.18] if ps > 0 else [pad[1] + 0.18]
    piers = [x for x in piers if -W / 2 + 0.18 <= x <= W / 2 - 0.18 and
             not any(math.hypot(x - lx, yw - ly) < r + 0.33 for lx, ly, r in lpoles)]
    F = seg_frame((-W / 2, yw), (W / 2, yw))
    bh = hb
    for s0, s1 in segs:
        if s1 - s0 < 0.3:
            continue
        ends = tuple(not any(abs(px - e) < 0.2 for px in piers) for e in (s0, s1))   # a wall end inside a pier has no face
        # U1 r3 (review U1-2 Buildings 1): a run that ends at a pier stops 4 cm inside it, so its footing / capping end caps
        # and the fence's end post do not lie in the pier face (z-fight)
        r0, r1 = s0 - (0.0 if ends[0] else -0.04), s1 - (0.0 if ends[1] else 0.04)
        bh = block_run(mb, dm, dec, F, r0 + W / 2, r1 + W / 2, hb, pierced=pierced, ends=ends, us=r0 + W / 2,
                       buttress=-1 if yd >= 1.8 else 0)
        if wk == "block_fence":
            fence_top(dm, F, r0 + W / 2, r1 + W / 2, bh + 0.06, 0.6, us=r0 + W / 2)
    ptop = max(1.6, bh + 0.3) if wk == "block" else 1.6
    pmat = ("IW_Bldg_BrickTile", "IW_Bldg_BlockWall", "IW_Bldg_PlasterWhite", "IW_Bldg_MortarBeige")[int(u.random() * 4)]
    kit_x = None
    if piers:
        kit_x = piers[0] if len(piers) == 1 else (piers[1] if (pad is None or ps < 0) else piers[0])
    lamp = u.random() < 0.4
    for x in piers:
        gate_pier(mb, dm, x, yw, ptop, pmat, lamp=lamp and x == kit_x)
    if kit_x is not None:
        entrance_kit(dm, Fa((kit_x - 0.18, yw - 0.18, 0.0), (1, 0, 0), (0, -1, 0), 0.36), 0.18)
    # side returns (yard sides), block only, up to the house front
    for sx in (-1, 1):
        if park and sx == ps:
            continue
        x = sx * (W / 2 - 0.06)
        y0r = yw + (0.075 if hb > 1.0 else 0.06)
        Fr = seg_frame((x, y0r), (x, -D / 2))
        if Fr.L > 0.3:
            block_run(mb, dm, dec, Fr, 0.0, Fr.L, min(hb, 1.0), ends=(False, False), us=0.0, cap_from=0.03, foot_dz=0.003)
    if fr.get("gate") == "slide" and walk:   # closed sliding gate leaf (aluminium frame + bars) in the walkway opening
        g0, g1 = walk[0] + 0.03, walk[1] - 0.03
        Fg = Fa((-W / 2, yw, 0.0), (1, 0, 0), (0, -1, 0), W)
        L = g1 - g0
        q = [Fg.P(g0 + W / 2, 0.06, 0), Fg.P(g1 + W / 2, 0.06, 0), Fg.P(g1 + W / 2, 1.2, 0), Fg.P(g0 + W / 2, 1.2, 0)]
        mb.poly_n(q, Fg.n, "IW_Bldg_Fence", [(0, 0), (L, 0), (L, 1), (0, 1)])
        mb.poly_n(q, mul(Fg.n, -1), "IW_Bldg_Fence", [(0, 0), (L, 0), (L, 1), (0, 1)])
        for z0, z1 in ((0.04, 0.08), (1.18, 1.23)):
            fbox(dm, Fg, g0 + W / 2, g1 + W / 2, z0, z1, -0.02, 0.02, "IW_Bldg_SteelDark", skip_back=False)
        for aa in (g0, g1 - 0.04):   # r3: stiles 2 mm proud of the rails and 5 mm over the top rail (no shared faces)
            fbox(dm, Fg, aa + W / 2, aa + W / 2 + 0.04, 0.035, 1.235, -0.022, 0.022, "IW_Bldg_SteelDark", skip_back=False)
        fbox(dm, Fg, g0 + W / 2, g1 + W / 2, 0.0, 0.012, -0.03, 0.03, "IW_Bldg_SteelGrey", skip_back=False)   # floor rail
    elif fr.get("gate") == "slide" and pad:   # folded accordion gate (伸縮門扉) at the inner edge of the pad
        xg = pad[0] + 0.12 if ps > 0 else pad[1] - 0.12
        box(dm, xg - 0.09, xg + 0.09, yw - 0.12, yw + 0.12, 0.02, 1.15, "IW_Bldg_AluFrame")
        box(dm, xg - 0.1, xg + 0.1, yw - 0.13, yw + 0.13, 1.15, 1.2, "IW_Bldg_SteelDark", skip=())
    if park and cars and pad and walk and u.random() < 0.45:   # carport on a few pads whose door is not on the pad
        carport(mb, dm, pad[0], pad[1], yl + 0.1, -D / 2 - 0.3, ps, u)


# =============================================================================================== U2 fill (fill pass U2, 2026-12-10)
# Tools/world/fill/PLAN.md "buildings": backs and sides look finished (back door with canopy, bath / toilet / kitchen windows, vent
# hoods, AC units, water heaters, drain pipes), summer facade fill (sudare blinds, balcony pots / laundry / AC / BS dishes, solar
# water heaters on old tile roofs), porch lamps lit only at night, and the back-land workshop type J. Every U2 choice uses CTX.vrng
# (Random(md5(id:variant:u2))), so the old rng and the U1 urng sequences, and with them every U1 / U0 choice, stay identical.
FILL = {"back_doors": 0, "back_windows": 0, "side_windows": 0, "vent_hoods": 0, "ac_units": 0, "water_heaters": 0, "drain_pipes": 0,
        "porch_lamps": 0, "porch_lamps_lit": 0, "gate_lamps_lit": 0, "sudare": 0, "pots": 0, "laundry_items": 0, "dishes": 0,
        "solar_heaters": 0, "workshops": 0, "clutter": 0, "rainpipes": 0}
CHUNK_SPLIT = 270000   # U2: core chunks over this many tris are split (budget 300 k per chunk FBX)
BS_AZIMUTH = 225.0      # BS / CS dishes all point south-west (110 deg E satellites seen from Saitama), elevation ~38 deg
SUDARE_P = {"A": 0.16, "B": 0.04, "C": 0.12, "D": 0.30, "E": 0.10, "F": 0.0, "J": 0.0}


def V():
    return CTX.vrng if CTX.vrng is not None else random.Random(2)


def begin_fill(b):
    """Start the U2 fill of one core building (called by main() and buildings_gallery.py)."""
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


def faces_sw(F, min_dot=0.25):
    az = math.radians(BS_AZIMUTH)
    d = world_to_local_dir(math.sin(az), math.cos(az))
    return dot(F.n, d) > min_dot


def wall_covers(mb, F, a0, a1, z):
    """True when a pending wall of mb along facade F covers [a0, a1] at height z (no opening or part on thin air, e.g. at the
    open pilotis or where two wall pieces meet)."""
    for w in (CTX.walls or []):
        if w.mb is not mb or dot(w.d, F.r) < 0.999:
            continue
        off = sub(F.o, (w.a[0], w.a[1], 0.0))
        if abs(off[0] * w.d[1] - off[1] * w.d[0]) > 1e-3:
            continue
        u0 = dot(off, w.d) + a0
        u1 = dot(off, w.d) + a1
        if u0 >= 0.02 and u1 <= w.L - 0.02 and w.z0 - 1e-6 <= z <= w.z1 + 1e-6:
            return True
    return False


def spot(mb, F, occ, cands, w, z0, z1, margin=0.5, gap=0.08):
    """free_spot() that also keeps clear of the parts already hung on this facade (occ: [(a0, a1, z0, z1)]) and of the corners,
    on a stretch of real wall."""
    hs = holes_on(mb, F) + list(occ)
    for a in cands:
        if a is None or a - w / 2 < margin or a + w / 2 > F.L - margin:
            continue
        if not wall_covers(mb, F, a - w / 2, a + w / 2, max(z0, 1.0) if z1 > 1.0 else z1):
            continue
        if not any(h[0] < a + w / 2 + gap and h[1] > a - w / 2 - gap and h[2] < z1 and h[3] > z0 for h in hs):
            return a
    return None


def lamp_box(dm, F, a, z, lit_p=0.7, down=False):
    """Small wall lamp (門灯 / porch bracket lamp): steel back plate, frosted box 0.12 x 0.18 x 0.10; lit at night only
    (IW_Bldg_PorchLamp, night_only_emission) with probability lit_p, else the unlit frosted globe. down: ceiling downlight."""
    lit = V().random() < lit_p
    gm = "IW_Bldg_PorchLamp" if lit else "IW_Bldg_LampFrost"
    FILL["porch_lamps"] += 1
    FILL["porch_lamps_lit"] += int(lit)
    if down:   # downlight under a canopy: z is the canopy underside
        fbox(dm, F, a - 0.07, a + 0.07, z - 0.05, z - 0.004, 0.25, 0.39, gm, skip_back=False)
        return
    fbox(dm, F, a - 0.05, a + 0.05, z - 0.02, z + 0.22, 0.0, 0.025, "IW_Bldg_SteelDark")
    bevel_slab(dm, F, a - 0.06, a + 0.06, z, z + 0.18, 0.025, 0.125, gm, bev=0.01)
    fbox(dm, F, a - 0.065, a + 0.065, z + 0.18, z + 0.205, 0.02, 0.135, "IW_Bldg_SteelDark", skip_back=False)


def porch_lamp(mb, F, a_door, w, z_floor, z_canopy=None):
    """Entrance lamp beside the front door (left or right of the frame, clear of windows), else a downlight under the canopy."""
    if not fill_on():
        return
    dm = dmb(mb)
    v = V()
    sides = (1, -1) if v.random() < 0.5 else (-1, 1)
    zl = z_floor + 1.55
    for sg in sides:
        a = a_door + sg * (w / 2 + 0.24)
        if 0.15 < a < F.L - 0.15 and free_spot(mb, F, [a], 0.12, zl - 0.05, zl + 0.3) is not None:
            lamp_box(dm, F, a, zl)
            return
    if z_canopy is not None:
        lamp_box(dm, F, a_door, z_canopy, down=True)


def sudare(dm, F, a0, a1, ztop, zbot, d):
    """Sudare bamboo blind hung outside a window: blind 8 mm thick (both faces), top and bottom battens, two hanging cords, hooks."""
    FILL["sudare"] += 1
    uv = [(a0, zbot), (a1, zbot), (a1, ztop), (a0, ztop)]
    q = [F.P(a0, zbot, d), F.P(a1, zbot, d), F.P(a1, ztop, d), F.P(a0, ztop, d)]
    dm.poly_n(q, F.n, "IW_Bldg_Sudare", uv)
    dm.poly_n([F.P(a0, zbot, d - 0.008), F.P(a1, zbot, d - 0.008), F.P(a1, ztop, d - 0.008), F.P(a0, ztop, d - 0.008)],
              mul(F.n, -1), "IW_Bldg_Sudare", [(1 - u, vv) for u, vv in uv])
    fbox(dm, F, a0 - 0.015, a1 + 0.015, ztop - 0.03, ztop + 0.004, d - 0.022, d + 0.012, "IW_Bldg_Pallet", skip_back=False)
    fbox(dm, F, a0 - 0.01, a1 + 0.01, zbot - 0.012, zbot + 0.012, d - 0.02, d + 0.01, "IW_Bldg_Pallet", skip_back=False)
    for aa in (a0 + 0.12, a1 - 0.12):
        fbox(dm, F, aa - 0.006, aa + 0.006, ztop + 0.004, ztop + 0.10, d - 0.009, d + 0.003, "IW_Bldg_SteelDark", skip_back=False)
        fbox(dm, F, aa - 0.01, aa + 0.01, ztop + 0.10, ztop + 0.12, 0.0, d + 0.003, "IW_Bldg_SteelDark")   # hook in the wall


def window_sudare(dm, F, a0, a1, z0, z1, has_box, h):
    """Maybe hang a sudare over a just-built window (frame a0..a1, z0..z1), per the builder's SUDARE_P (mid-August). Returns the height of its lower
    edge."""
    p = (CTX.fill or {}).get("sudare_p", 0.0)
    if p <= 0 or a1 - a0 < 0.8:
        return None
    v = V()
    if v.random() >= p:
        return None
    d = 0.27 if has_box else 0.13
    ztop = z1 + (0.30 if has_box else 0.10)
    drop = (z1 - z0) * (0.55 + 0.4 * v.random()) + (0.30 if has_box else 0.10)
    zb = max(z0 + 0.15, ztop - drop)
    sudare(dm, F, a0 - 0.06, a1 + 0.06, ztop, zb, d)
    return zb


def pot_plant(dm, F, a, z, d, v):
    """Plant pot (8-gon frustum, r 0.10-0.16) with a low-poly foliage blob or a tall plant."""
    FILL["pots"] += 1
    r = 0.10 + 0.06 * v.random()
    h = 0.16 + 0.14 * v.random()
    c = F.P(a, z, d)
    pm = "IW_Bldg_PotTerracotta" if v.random() < 0.55 else "IW_Bldg_PotWhite"
    n = 8
    ring = lambda rr, zz: [(c[0] + rr * math.cos(2 * math.pi * i / n), c[1] + rr * math.sin(2 * math.pi * i / n), zz) for i in range(n)]
    lo, hi = ring(r * 0.78, z), ring(r, z + h)
    for i in range(n):
        j = (i + 1) % n
        dm.poly_n([lo[i], lo[j], hi[j], hi[i]], norm((math.cos(2 * math.pi * (i + 0.5) / n), math.sin(2 * math.pi * (i + 0.5) / n), 0.0)), pm)
    soil = ring(r * 0.94, z + h - 0.025)
    dm.poly_n(soil, Z, "IW_Bldg_SteelBrown")
    lm = "IW_Bldg_PlantLeaf" if v.random() < 0.6 else "IW_Bldg_PlantLeafDark"
    # P3: single leaves instead of a green diamond (the draws of the U2 row stay the same: 2 for a bush, 4 for a tall plant)
    bush = v.random() < 0.7
    if bush:
        br = min(0.22, r * (1.2 + 0.8 * v.random()))
    else:
        th = 0.45 + 0.45 * v.random()
        for _ in range(3):
            v.random()
    q = random.Random(int((r * 7919 + h * 104729) * 1e6))
    zt = z + h - 0.02

    def leaf(base, tip, side, fold):
        """One leaf: two triangles over a mid rib, seen from both sides."""
        m_ = add(mul(add(base, tip), 0.5), (0, 0, fold))
        a_, b_ = add(m_, side), sub(m_, side)
        for t in ((base, a_, tip), (tip, b_, base)):
            dm.poly(list(t), lm); dm.poly(list(t)[::-1], lm)
    if bush:               # leaves all over a ball of shoots
        n_ = 17
        for i in range(n_):
            t = i * 2.39996; el = 0.12 + 1.30 * ((i + 0.5) / n_)          # golden angle, from the rim up to the crown
            rr = br * q.uniform(0.75, 1.10)
            o = (math.cos(t) * math.cos(el), math.sin(t) * math.cos(el), math.sin(el))
            b0 = (c[0] + o[0] * rr * 0.25, c[1] + o[1] * rr * 0.25, zt + o[2] * rr * 0.55)
            tip = (c[0] + o[0] * rr, c[1] + o[1] * rr, zt + 0.02 + o[2] * rr * 1.45 - 0.03 * math.cos(el))
            w_ = br * q.uniform(0.26, 0.36)
            leaf(b0, tip, (-math.sin(t) * w_, math.cos(t) * w_, q.uniform(-0.3, 0.3) * w_), 0.012)
        if q.random() < 0.45:          # a few blossoms
            fm = q.choice(("IW_Bldg_FabricPink", "IW_Bldg_FabricWhite", "IW_Bldg_FabricYellow"))
            for i in range(5):
                t, rr = q.uniform(0, 6.28), br * q.uniform(0.2, 0.95)
                p_ = (c[0] + math.cos(t) * rr, c[1] + math.sin(t) * rr, zt + br * 1.5 * math.sqrt(max(0.1, 1 - (rr / br) ** 2)) + 0.012)
                k = 0.020
                nn = norm((math.cos(t) * rr, math.sin(t) * rr, br * 0.8)); e1 = norm(cross(nn, Z)) if abs(nn[2]) < 0.99 else (1.0, 0.0, 0.0); e2 = cross(nn, e1)
                dm.poly_n([add(p_, mul(e1, k)), add(p_, mul(e2, k)), sub(p_, mul(e1, k)), sub(p_, mul(e2, k))], nn, fm)
    else:                  # tall blades that bend over (aspidistra, agapanthus)
        for i in range(9):
            t = i * 2.39996 + q.uniform(-0.2, 0.2); L_ = th * q.uniform(0.62, 1.0); lean = q.uniform(0.16, 0.55)
            o = (math.cos(t), math.sin(t)); s_ = (-o[1] * 0.026, o[0] * 0.026, 0.0)
            p0 = (c[0] + o[0] * 0.03, c[1] + o[1] * 0.03, zt)
            p1 = (c[0] + o[0] * (0.03 + lean * L_ * 0.45), c[1] + o[1] * (0.03 + lean * L_ * 0.45), zt + L_ * 0.66)
            p2 = (c[0] + o[0] * (0.03 + lean * L_ * 1.05), c[1] + o[1] * (0.03 + lean * L_ * 1.05), zt + L_ * 0.86)
            for f in ([sub(p0, mul(s_, 0.5)), add(p0, mul(s_, 0.5)), add(p1, s_), sub(p1, s_)], [sub(p1, s_), add(p1, s_), p2]):
                dm.poly(f, lm); dm.poly(f[::-1], lm)


CLOTH = ("IW_Bldg_ClothWhite", "IW_Bldg_ClothWhite", "IW_Bldg_ClothBlue", "IW_Bldg_ClothPink", "IW_Bldg_ClothYellow", "IW_Bldg_ClothGrey")


def hang_laundry(dm, F, a0, a1, zl, d, v):
    """Laundry on a pole at height zl, distance d: towels folded over the pole, shirts on hangers, a square pinch hanger."""
    a = a0 + 0.1
    while a < a1 - 0.3:
        k = v.random()
        cm = CLOTH[int(v.random() * len(CLOTH))]
        if k < 0.4:     # towel over the pole: thin slab both sides of the pole
            w = 0.30 + 0.15 * v.random(); L = 0.30 + 0.25 * v.random()
            for sg in (-1, 1):
                fbox(dm, F, a, a + w, zl - L, zl + 0.012, d + sg * 0.018 - 0.004, d + sg * 0.018 + 0.004, cm, skip_back=False)
            fbox(dm, F, a, a + w, zl + 0.012, zl + 0.02, d - 0.022, d + 0.022, cm, skip_back=False)
            a += w + 0.08 + 0.1 * v.random()
        elif k < 0.8:   # shirt on a hanger: hook, shoulders, body (both faces)
            w = 0.46
            ac = a + w / 2
            fbox(dm, F, ac - 0.004, ac + 0.004, zl - 0.06, zl + 0.03, d - 0.004, d + 0.004, "IW_Bldg_SteelGrey", skip_back=False)
            zt = zl - 0.06
            pts = [(ac - 0.07, zt), (ac + 0.07, zt), (ac + w / 2, zt - 0.06), (ac + w / 2, zt - 0.22), (ac + 0.17, zt - 0.22),
                   (ac + 0.17, zt - 0.66), (ac - 0.17, zt - 0.66), (ac - 0.17, zt - 0.22), (ac - w / 2, zt - 0.22), (ac - w / 2, zt - 0.06)]
            for dd, nn in ((d + 0.004, F.n), (d - 0.004, mul(F.n, -1))):   # shoulders 0-1-2-3-8-9, body 7-4-5-6 (no overlap)
                for tri in ((0, 1, 2), (0, 2, 9), (9, 2, 3), (9, 3, 8), (7, 4, 5), (7, 5, 6)):
                    dm.poly_n([F.P(pts[i][0], pts[i][1], dd) for i in tri], nn, cm)
            a += w + 0.06 + 0.1 * v.random()
        else:           # square pinch hanger with small items
            w = 0.42
            fbox(dm, F, a, a + w, zl - 0.14, zl - 0.12, d - 0.2, d + 0.2, "IW_Bldg_PotWhite", skip_back=False)
            fbox(dm, F, a + w / 2 - 0.005, a + w / 2 + 0.005, zl - 0.12, zl + 0.02, d - 0.005, d + 0.005, "IW_Bldg_PotWhite", skip_back=False)
            for i in range(4):
                aa = a + 0.04 + i * 0.1
                for dd in (d - 0.12, d + 0.1):
                    if v.random() < 0.75:
                        fbox(dm, F, aa, aa + 0.08, zl - 0.36, zl - 0.14, dd - 0.003, dd + 0.003, CLOTH[int(v.random() * len(CLOTH))],
                             skip_back=False)
            a += w + 0.1
        FILL["laundry_items"] += 1


def bs_dish(dm, F, a, z, d, v):
    """BS satellite dish 0.45 m (offset reflector as a shallow 8-gon cone), LNB arm, clamp post; reflector aimed SW / up."""
    FILL["dishes"] += 1
    az = math.radians(BS_AZIMUTH)
    dl = world_to_local_dir(math.sin(az), math.cos(az))
    el = math.radians(38.0)
    ax = norm((dl[0] * math.cos(el), dl[1] * math.cos(el), math.sin(el)))     # dish axis (towards the satellite)
    base = F.P(a, z, d)
    fbox(dm, F, a - 0.02, a + 0.02, z, z + 0.32, d - 0.02, d + 0.02, "IW_Bldg_SteelGrey", skip_back=False)   # clamp post
    c = add(base, (0, 0, 0.42))
    e1 = norm(cross(ax, Z)); e2 = norm(cross(e1, ax))
    rim = [add(c, add(mul(e1, 0.225 * math.cos(2 * math.pi * i / 10)), mul(e2, 0.25 * math.sin(2 * math.pi * i / 10)))) for i in range(10)]
    apex = sub(c, mul(ax, 0.06))
    for i in range(10):
        j = (i + 1) % 10
        mid = norm(add(sub(rim[i], c), sub(rim[j], c)))
        dm.poly_n([rim[i], rim[j], apex], norm(add(mul(mid, -0.3), ax)), "IW_Bldg_DishWhite")         # face
        dm.poly_n([rim[j], rim[i], apex], norm(add(mul(mid, 0.3), mul(ax, -1))), "IW_Bldg_DishWhite")  # back
    pipe4(dm, sub(c, mul(e2, 0.24)), add(add(c, mul(ax, 0.36)), mul(e2, -0.08)), 0.018, "IW_Bldg_SteelGrey")   # LNB arm
    lnb = add(add(c, mul(ax, 0.36)), mul(e2, -0.08))
    pipe4(dm, lnb, add(lnb, mul(ax, -0.09)), 0.05, "IW_Bldg_DishWhite")
    pipe4(dm, add(base, (0, 0, 0.30)), sub(c, mul(ax, 0.03)), 0.03, "IW_Bldg_SteelGrey")


def balcony_fill(mb, F, a0, a1, zf, depth, has_ac, units=1, rail=True):
    """Mid-August balcony: potted plants along the railing, laundry on the poles (some units), an AC unit where none stands yet,
    a sudare hung in front of a unit now and then, a BS dish clamped on the railing of a few south-west facing balconies."""
    if not fill_on():
        return
    dm, v = dmb(mb), V()
    uw = (a1 - a0) / units
    zl = zf + 1.55
    poles = (depth * 0.62,) if depth < 0.95 else (depth * 0.45, depth * 0.7)
    for i in range(units):
        s0, s1 = a0 + i * uw + 0.15, a0 + (i + 1) * uw - 0.15
        used = []
        if has_ac == "both":
            used += [(s0, s0 + 1.0), (s1 - 1.0, s1)]
        elif has_ac == "right":   # apartment units: the builder's AC stands at 0.8 of the unit (some units)
            used.append((s1 - 1.0, s1))
        elif v.random() < 0.45 and s1 - s0 > 1.6:
            aa = s0 + 0.55 if v.random() < 0.5 else s1 - 0.6
            acunit(mb, F, aa, zf + 0.02, d0=min(0.12, max(0.0, depth - 0.5)))
            FILL["ac_units"] += 1
            used.append((aa - 0.45, aa + 0.5))
        for _ in range(v.randrange(0, 4)):
            ap = s0 + 0.2 + v.random() * max(0.0, s1 - s0 - 0.4)
            if any(u0 - 0.2 < ap < u1 + 0.2 for u0, u1 in used):
                continue
            used.append((ap - 0.17, ap + 0.17))
            pot_plant(dm, F, ap, zf + 0.003, max(0.2, depth - 0.3), v)
        if v.random() < 0.4:
            hang_laundry(dm, F, s0 + 0.25, s1 - 0.3, zl, poles[int(v.random() * len(poles))], v)
        if rail and depth >= 0.8 and faces_sw(F) and v.random() < 0.22 and (CTX.fill or {}).get("dishes", True):
            bs_dish(dm, F, s1 - 0.35, zf + 1.10, depth - 0.03, v)


def solar_heater(mb, W, D, z_eave, H, overhang):
    """太陽熱温水器 on an old tile roof: flat collector 2.0 x 1.4 m on a low frame and a horizontal tank (d 0.40) along its top, on the
    long slope that faces most to the south; kept on the other half of the roof from the TV antenna."""
    dm = dmb(mb)
    swap = D > W
    Lx, Ly = (D / 2, W / 2) if swap else (W / 2, D / 2)

    def R(p):
        return (-p[1], p[0], p[2]) if swap else p
    s = (H - z_eave) / Ly
    best = None
    for sg in (-1, 1):
        n = R((0.0, sg, 0.0))
        wd = world_to_local_dir(0.0, -1.0)       # south in local coordinates
        k = n[0] * wd[0] + n[1] * wd[1]
        if best is None or k > best[0]:
            best = (k, sg)
    if best[0] < -0.2:
        return
    sg = best[1]
    y_lo, y_hi = 0.30 * Ly, min(0.30 * Ly + 1.4, 0.92 * Ly)
    if y_hi - y_lo < 1.0:
        return
    rl = max(0.0, Lx - Ly)
    half = min(1.0, rl + (Lx + overhang - rl) * y_lo / (Ly + overhang) - 0.35)   # hip roofs narrow towards the ridge
    if half < 0.7:
        return
    xc = 0.0
    if CTX.antenna is not None:
        ax, ay = CTX.antenna
        fx = ay if swap else ax                   # antenna x in the roof frame
        xc = -math.copysign(min(Lx - half - 0.3, 0.9), fx) if abs(fx) > 0.05 else min(Lx - half - 0.3, 0.9)
        xc = max(-(Lx - half - 0.2), min(Lx - half - 0.2, xc))
    FILL["solar_heaters"] += 1

    def zs(y):
        return H - s * abs(y)
    lift = 0.17
    corners = [(xc - half, sg * y_lo), (xc + half, sg * y_lo), (xc + half, sg * y_hi), (xc - half, sg * y_hi)]
    top = [R((x, y, zs(y) + lift + 0.06)) for x, y in corners]
    bot = [R((x, y, zs(y) + lift)) for x, y in corners]
    out = norm(cross(sub(top[1], top[0]), sub(top[3], top[0])))
    if out[2] < 0:
        out = mul(out, -1)
    dm.poly_n(top, out, "IW_Bldg_SolarCollector")
    dm.poly_n(bot, mul(out, -1), "IW_Bldg_AluFrame")
    for i in range(4):
        j = (i + 1) % 4
        q = [bot[i], bot[j], top[j], top[i]]
        nn = norm(sub(mul(add(bot[i], bot[j]), 0.5), mul(add(add(bot[0], bot[2]), (0, 0, 0)), 0.5)))
        dm.poly_n(q, nn, "IW_Bldg_AluFrame")
    for k in range(1, 4):   # glazing bars
        x = xc - half + 2 * half * k / 4
        p0, p1 = R((x, sg * y_lo, zs(y_lo) + lift + 0.063)), R((x, sg * y_hi, zs(y_hi) + lift + 0.063))
        pipe4(dm, p0, p1, 0.02, "IW_Bldg_AluFrame")
    for x in (xc - half + 0.15, xc + half - 0.15):   # frame legs
        for y in (y_lo + 0.1, y_hi - 0.1):
            pipe4(dm, R((x, sg * y, zs(y) - 0.02)), R((x, sg * y, zs(y) + lift)), 0.04, "IW_Bldg_SteelGrey")
    yt = y_lo - 0.22
    zt = zs(yt) + 0.30
    tube(dm, [R((xc - half - 0.05, sg * yt, zt)), R((xc + half + 0.05, sg * yt, zt))], 0.20, "IW_Bldg_ACBody", sides=8, caps=True)
    for x in (xc - half + 0.3, xc + half - 0.3):   # saddles
        pipe4(dm, R((x, sg * yt, zs(yt) - 0.02)), R((x, sg * yt, zt - 0.17)), 0.06, "IW_Bldg_SteelGrey")


def drain_pipe(dm, F, a, z_top):
    """Grey 50 mm drain from a kitchen / bath outlet down into the ground (R§2.6 back-wall plumbing)."""
    FILL["drain_pipes"] += 1
    tube(dm, [F.P(a, z_top, 0.0), F.P(a, z_top, 0.07), F.P(a, -0.05, 0.07)], 0.025, "IW_Bldg_PipeGrey", sides=6)
    for zz in (0.5, z_top - 0.3):
        if zz > 0.3:
            fbox(dm, F, a - 0.03, a + 0.03, zz, zz + 0.025, 0.0, 0.045, "IW_Bldg_PipeGrey")


def water_heater_tank(mb, F, a):
    """Slim heat-pump water heater (エコキュート 薄型): tank 0.65 x 0.45 x 1.85 on feet, heat-pump unit beside it, pipes."""
    dm = dmb(mb)
    FILL["water_heaters"] += 1
    fbox(dm, F, a - 0.30, a + 0.30, 0.0, 0.08, 0.04, 0.42, "IW_Bldg_SteelGrey", skip_back=False)
    bevel_slab(dm, F, a - 0.325, a + 0.325, 0.08, 1.93, 0.02, 0.47, "IW_Bldg_ACBody", bev=0.02)
    frect(dm, F, a - 0.12, a + 0.12, 1.35, 1.55, 0.474, "IW_Bldg_SteelGrey")
    for dx in (-0.18, -0.06):
        tube(dm, [F.P(a + dx, 0.30, 0.47), F.P(a + dx, 0.30, 0.52), F.P(a + dx, 0.0, 0.52)], 0.014, "IW_Bldg_PipeGrey", sides=5)


def back_door(mb, F, a, base, occ):
    """勝手口: back door 0.78 x 1.85 in an opening, small steel canopy (霧除け) 0.45 deep, one or two block steps, a lamp."""
    dm, v = dmb(mb), V()
    FILL["back_doors"] += 1
    v.random()      # (the old choice of the leaf: the U2 row stays in step)
    door(mb, F, a, 0.78, 1.85, ("back", "back", "back", "back", "steel", "flat"), z=base, canopy=False,
         frame="IW_Bldg_AluFrame" if v.random() < 0.7 else "IW_Bldg_SteelDark")
    zc = base + 1.85 + 0.16
    cm = ("IW_Bldg_SteelGrey", "IW_Bldg_Fascia", "IW_Bldg_FasciaBrown")[int(v.random() * 3)]
    bevel_slab(dm, F, a - 0.62, a + 0.62, zc, zc + 0.05, 0.0, 0.45, cm, bev=0.01)
    fbox(dm, F, a - 0.62, a + 0.62, zc - 0.035, zc, 0.43, 0.45, cm, skip_back=False)
    if base > 0.1:
        n = 1 if base < 0.3 else 2
        for i in range(n):
            bevel_slab(mb, F, a - 0.45 + 0.003 * i, a + 0.45 - 0.003 * i, 0.0, base * (i + 1) / n - 0.01, 0.0, 0.32 * (n - i),
                       "IW_Bldg_Concrete", bev=0.01)
    lamp_box(dm, F, a + (0.62 if v.random() < 0.5 else -0.62), zc - 0.30, lit_p=CTX.fill.get("back_lit", 0.3) if CTX.fill else 0.3)
    occ.append((a - 0.75, a + 0.75, 0.0, zc + 0.1))


def back_fill(mb, b, F, base, fl, kind, door_p=0.85, services=True):
    """Back wall of a catalogue building (U2): what real houses / shops / offices have there, placed clear of the openings and
    of each other: back door, bath (frosted, grille) and toilet windows, kitchen window with range-hood vent and drain, vent
    hoods, AC units or a heat-pump water heater on the ground, one window per upper floor where the floor is still blank,
    a downpipe for flat roofs."""
    if not fill_on() or F.L < 3.0:
        return
    v = V()
    occ = []
    L = F.L
    cands = [L * f for f in (0.72, 0.28, 0.5, 0.85, 0.15)]
    v.shuffle(cands)
    if v.random() < door_p:
        a = spot(mb, F, occ, cands, 1.5, 0.0, base + 2.4)
        if a is not None:
            back_door(mb, F, a, base, occ)
    if kind in ("house", "box", "shop", "machiya"):
        a = spot(mb, F, occ, cands, 0.9, base + 1.2, base + 2.2)        # bath: frosted, high, often a grille
        if a is not None:
            window(mb, F, a, base + 1.35, 0.6, 0.55, v, small=True, grille=v.random() < 0.5)
            FILL["back_windows"] += 1
            occ.append((a - 0.4, a + 0.4, base + 1.2, base + 2.0))
            av = spot(mb, F, occ, [a + 0.65, a - 0.65], 0.24, base + 1.85, base + 2.15, gap=0.04)
            if av is not None:
                vent_hood(mb, F, av, base + 1.9); FILL["vent_hoods"] += 1
                occ.append((av - 0.12, av + 0.12, base + 1.85, base + 2.15))
        a = spot(mb, F, occ, cands, 1.5, base + 0.95, base + 2.2)        # kitchen window over the sink, range-hood vent, drain
        if a is not None:
            window(mb, F, a, base + 1.1, 1.2, 0.7, v, grille=v.random() < 0.3)
            FILL["back_windows"] += 1
            occ.append((a - 0.7, a + 0.7, base + 0.95, base + 1.9))
            av = spot(mb, F, occ, [a + 0.95, a - 0.95], 0.24, base + 1.95, base + 2.25, gap=0.04)
            if av is not None:
                vent_hood(mb, F, av, base + 2.0); FILL["vent_hoods"] += 1
                occ.append((av - 0.12, av + 0.12, base + 1.95, base + 2.25))
            ad = spot(mb, F, occ, [a - 0.45, a + 0.45], 0.08, 0.0, base + 0.9, gap=0.03)
            if ad is not None:
                drain_pipe(dmb(mb), F, ad, base + 0.55)
                occ.append((ad - 0.05, ad + 0.05, 0.0, base + 0.6))
        if kind != "machiya":
            a = spot(mb, F, occ, cands, 0.55, base + 1.3, base + 2.1)    # toilet: narrow frosted
            if a is not None and v.random() < 0.6:
                window(mb, F, a, base + 1.45, 0.35, 0.5, v, small=True)
                FILL["back_windows"] += 1
                occ.append((a - 0.25, a + 0.25, base + 1.3, base + 2.05))
    else:   # office: two small windows (toilet / tea kitchen)
        for _ in range(2):
            a = spot(mb, F, occ, cands, 0.9, base + 1.2, base + 2.2)
            if a is not None:
                window(mb, F, a, base + 1.35, 0.6, 0.6, v, small=True, grille=v.random() < 0.4)
                FILL["back_windows"] += 1
                occ.append((a - 0.4, a + 0.4, base + 1.2, base + 2.05))
    # upper floors: one window where a floor band is still blank (not on machiya: their cheap side windows cut no openings)
    for zf in (fl[1:] if kind != "machiya" else []):
        if not any(h[2] < zf + 2.2 and h[3] > zf + 0.6 for h in holes_on(mb, F)):
            a = spot(mb, F, occ, [L * 0.5, L * 0.3, L * 0.7], 1.9, zf + 0.6, zf + 2.2)
            if a is not None:
                if kind == "office":
                    window(mb, F, a, zf + 0.9, 1.6, 1.2, v, office=True)
                elif v.random() < 0.5:
                    window(mb, F, a, zf + 0.9, 1.65, 1.1, v)
                else:
                    window(mb, F, a, zf + 1.3, 0.6, 0.6, v, small=True)
                FILL["back_windows"] += 1
    if not services:
        return
    # ground services: AC bank for offices; AC unit and / or heat-pump water heater for homes and shops
    nac = 2 + int(v.random() * 2) if kind == "office" else (1 if v.random() < 0.65 else 0)
    for _ in range(nac):
        a = spot(mb, F, occ, cands + [L * 0.4, L * 0.6], 1.0, 0.0, 2.3)
        if a is None:
            break
        acunit(mb, F, a, 0.1)
        FILL["ac_units"] += 1
        occ.append((a - 0.5, a + 0.55, 0.0, 2.3))
    if kind in ("house", "box") and v.random() < 0.35:
        a = spot(mb, F, occ, cands, 0.75, 0.0, 2.0)
        if a is not None:
            water_heater_tank(mb, F, a)
            occ.append((a - 0.38, a + 0.38, 0.0, 2.0))


def side_fill(mb, F, base, kind):
    """A side wall whose ground floor is blank gets a small window (and a vent hood on houses)."""
    if not fill_on() or F.L < 3.5:
        return
    v = V()
    if any(h[2] < base + 2.2 and h[3] > base + 0.4 for h in holes_on(mb, F)) or v.random() > 0.75:
        return
    a = spot(mb, F, [], [F.L * 0.5, F.L * 0.3, F.L * 0.7], 1.3, base + 0.8, base + 2.3)
    if a is None:
        return
    if kind == "office" or v.random() < 0.5:
        window(mb, F, a, base + 1.3, 0.6, 0.6, v, small=True, grille=v.random() < 0.5, office=kind == "office")
    else:
        window(mb, F, a, base + 0.9, 1.2, 1.0, v)
    FILL["side_windows"] += 1


def flat_rainpipe(mb, F, top):
    """Back downpipe of a flat roof (scupper + 60 mm pipe), at the corner farther from the existing parts."""
    if not fill_on():
        return
    a = free_spot(mb, F, [0.15, F.L - 0.15], 0.2, 0.0, top) or (0.15 if V().random() < 0.5 else F.L - 0.15)
    rainpipe(mb, F, a, top)
    FILL["rainpipes"] += 1


def clutter(dm, F, a, v):
    """Back-land workshop clutter along a wall: steel drum, crate stack, pallets leaning on the wall, a ladder, gas bottle."""
    k = v.random()
    FILL["clutter"] += 1
    if k < 0.25:     # 200 l steel drum (d 0.58, h 0.88)
        c = F.P(a, 0.0, 0.34)
        ring = [(c[0] + 0.29 * math.cos(2 * math.pi * i / 10), c[1] + 0.29 * math.sin(2 * math.pi * i / 10)) for i in range(10)]
        for i in range(10):
            j = (i + 1) % 10
            dm.poly_n([(ring[i][0], ring[i][1], 0.0), (ring[j][0], ring[j][1], 0.0), (ring[j][0], ring[j][1], 0.88), (ring[i][0], ring[i][1], 0.88)],
                      norm((math.cos(2 * math.pi * (i + 0.5) / 10), math.sin(2 * math.pi * (i + 0.5) / 10), 0.0)), "IW_Bldg_DrumBlue")
        dm.poly_n([(p[0], p[1], 0.88) for p in ring], Z, "IW_Bldg_DrumBlue")
        return 0.7
    if k < 0.5:      # crate stack 0.45 x 0.35 x 0.3 each
        n = 2 + int(v.random() * 3)
        for i in range(n):
            o = 0.02 * (i % 2)
            fbox(dm, F, a - 0.225 + o, a + 0.225 + o, i * 0.3 + 0.002 * i, (i + 1) * 0.3, 0.03, 0.38, "IW_Bldg_Crate")
        return 0.6
    if k < 0.7:      # pallets leaning on the wall (1.1 x 1.1, 0.14 thick), slightly tilted
        for i in range(2 + int(v.random() * 2)):
            d0 = 0.05 + i * 0.15
            obox(dm, F.P(a - 0.55, 0.0, d0 + 0.28), mul(F.r, 1.1), sub(F.P(0, 1.08, d0), F.P(0, 0.0, d0 + 0.28)), mul(F.n, 0.12), "IW_Bldg_Pallet")
        return 1.3
    if k < 0.85:     # aluminium ladder leaning on the wall
        h = 2.6
        for x in (a - 0.21, a + 0.21):
            pipe4(dm, F.P(x, 0.0, 0.55), F.P(x, h, 0.05), 0.04, "IW_Bldg_AluFrame")
        for i in range(1, 8):
            t = i / 8.5
            pipe4(dm, F.P(a - 0.2, h * t, 0.55 - 0.5 * t), F.P(a + 0.2, h * t, 0.55 - 0.5 * t), 0.025, "IW_Bldg_AluFrame")
        return 0.6
    # gas bottles (LPG 50 kg: d 0.37, h 1.3) chained to the wall
    for dx in (-0.22, 0.22):
        c = F.P(a + dx, 0.0, 0.24)
        tube(dm, [c, add(c, (0, 0, 1.2))], 0.185, "IW_Bldg_PotWhite", sides=8, caps=True)
        tube(dm, [add(c, (0, 0, 1.2)), add(c, (0, 0, 1.32))], 0.06, "IW_Bldg_SteelGrey", sides=6, caps=True)
    fbox(dm, F, a - 0.45, a + 0.45, 0.9, 0.92, 0.0, 0.44, "IW_Bldg_SteelDark", skip_back=False)
    return 0.9


def slide_door(mb, F, a0, a1, h, mat):
    """Steel sliding door (引き戸) of a storage shed: two leaves on a top rail box, closed, slightly staggered, handles, floor rail."""
    dm = dmb(mb)
    cut(mb, F, a0, a1, 0.0, h)
    am = (a0 + a1) / 2
    frect(mb, F, a0, a1, 0.0, h, -0.06, "IW_Bldg_SteelDark")                       # dark gap seen past the leaves' edges
    fbox(mb, F, a0 - 0.02, am + 0.03, 0.01, h - 0.02, 0.02, 0.06, mat, skip_back=False)
    fbox(mb, F, am - 0.03, a1 + 0.02, 0.01, h - 0.02, 0.075, 0.115, mat, skip_back=False)
    fbox(dm, F, a0 - 0.1, a1 + 0.1, h - 0.02, h + 0.16, 0.0, 0.14, "IW_Bldg_SteelGrey")   # rail box
    fbox(dm, F, a0 - 0.1, a1 + 0.1, 0.0, 0.015, 0.0, 0.13, "IW_Bldg_SteelGrey", skip_back=False)
    for aa, dd in ((am - 0.12, 0.06), (am + 0.12, 0.115)):
        fbox(dm, F, aa - 0.015, aa + 0.015, 0.9, 1.2, dd, dd + 0.03, "IW_Bldg_SteelGrey", skip_back=False)


J_WALLS = [("IW_Bldg_SidingMetal", 0.26), ("IW_Bldg_SidingCream", 0.16), ("IW_Bldg_SidingBlue", 0.11), ("IW_Bldg_SidingGreen", 0.09),
           ("IW_Bldg_MortarBeige", 0.10), ("IW_Bldg_MortarGrey", 0.10), ("IW_Bldg_WhitePanel", 0.10), (None, 0.08)]   # None: layout wall
J_ROOFS = [("IW_Roof_Galvalume", 0.5), ("IW_Roof_MetalRed", 0.2), ("IW_Roof_MetalBlue", 0.15), ("IW_Roof_MetalDark", 0.15)]
# U2 round 2 (review buildings S1): four J forms, picked by the U2 generator (id:variant), so the layout does not change:
# store = shed roof + shutter / sliding door; open = open-front 作業場 (gable or shed) with a lean-to canopy, timber rack, bench and
# stuff inside; prefab = プレハブ store, flat roof, aluminium door and sash windows on the front; garage = low gable, wide shutter.
J_FORMS = [("store", 0.30), ("open", 0.28), ("prefab", 0.20), ("garage", 0.22)]


def _pick(v, table):
    r = v.random() * sum(w for _, w in table)
    for k, w in table:
        r -= w
        if r <= 0:
            return k
    return table[-1][0]


def front_canopy(mb, F, a0, a1, z, depth, mat):
    """Lean-to canopy (庇 / 下屋) over a J front opening: galvalume slab sloping out 6 %, fascia, two steel brackets back to the wall."""
    dm = dmb(mb)
    fbox(mb, F, a0, a1, z, z + 0.07, 0.0, depth, mat)
    fbox(dm, F, a0, a1, z - 0.12, z - 0.002, depth - 0.04, depth, "IW_Bldg_SteelGrey", skip_back=False)
    for a in (a0 + 0.15, a1 - 0.15):
        pipe4(dm, F.P(a, z - 0.75, 0.02), F.P(a, z - 0.03, depth - 0.1), 0.045, "IW_Bldg_SteelGrey")
        fbox(dm, F, a - 0.03, a + 0.03, z - 0.04, z - 0.002, 0.0, depth - 0.06, "IW_Bldg_SteelGrey")


def open_bay(mb, F, a0, a1, base, h, dd, v):
    """Open front of a 作業場: the wall cut from base to h; inside a closed alcove dd deep (plywood back and sides, ceiling, the
    concrete floor of the base), a timber rack on the back wall, a workbench, a drum or crates; a ceiling tube lamp (night)."""
    if not cut(mb, F, a0, a1, base, h):
        return False
    dm = dmb(mb)
    frect(mb, F, a0, a1, base, h, -dd, "IW_Bldg_Plywood")                                       # back wall (faces out)
    for a, sg in ((a0, 1), (a1, -1)):
        mb.poly_n([F.P(a, base, 0.0), F.P(a, base, -dd), F.P(a, h, -dd), F.P(a, h, 0.0)], mul(F.r, sg), "IW_Bldg_Plywood")
    mb.poly_n([F.P(a0, h, 0.0), F.P(a1, h, 0.0), F.P(a1, h, -dd), F.P(a0, h, -dd)], (0, 0, -1), "IW_Bldg_Soffit")
    fbox(dm, F, a0, a1, h - 0.12, h, -0.05, 0.0, "IW_Bldg_SteelGrey", skip_back=False)             # header beam
    Fi = Fa(F.P(a0, 0.0, -dd), F.r, F.n, a1 - a0)                                              # the back wall as a facade
    L = a1 - a0
    # timber rack: 3 uprights, 3 arms, planks on the arms
    xr0, xr1 = 0.25, min(L - 0.3, 0.25 + 2.4)
    for x in (xr0, (xr0 + xr1) / 2, xr1):
        fbox(dm, Fi, x - 0.04, x + 0.04, base, base + 2.0, 0.0, 0.08, "IW_Bldg_SteelGrey", skip_back=False)
        for z in (0.55, 1.05, 1.55):
            fbox(dm, Fi, x - 0.03, x + 0.03, base + z, base + z + 0.05, 0.08, 0.5, "IW_Bldg_SteelGrey", skip_back=False)
    for z in (0.6, 1.1, 1.6):
        for k in range(1 + int(v.random() * 3)):
            d0 = 0.1 + k * 0.12
            fbox(dm, Fi, xr0 - 0.2 + 0.1 * v.random(), xr1 + 0.2 - 0.1 * v.random(), base + z + k * 0.03, base + z + 0.03 + k * 0.03,
                 d0, d0 + 0.1, "IW_Bldg_Pallet", skip_back=False)
    # workbench at the side, with a vice block
    wb = 1.6
    if L > 2.6 and dd > 1.4:
        Fs = Fa(F.P(a1, 0.0, -dd + 0.2), mul(F.n, 1.0), mul(F.r, -1.0), dd - 0.3)                   # inner side wall at a1
        fbox(dm, Fs, 0.05, min(wb, Fs.L - 0.1), base + 0.82, base + 0.87, 0.0, 0.6, "IW_Bldg_Plywood", skip_back=False)
        for x in (0.1, min(wb, Fs.L - 0.1) - 0.1):
            fbox(dm, Fs, x - 0.03, x + 0.03, base, base + 0.82, 0.05, 0.55, "IW_Bldg_SteelGrey", skip_back=False)
        fbox(dm, Fs, 0.3, 0.5, base + 0.87, base + 1.0, 0.4, 0.55, "IW_Bldg_SteelGrey", skip_back=False)
    a = min(L - 0.5, xr1 + 0.6)
    if a < L - 0.45:
        clutter(dm, Fi, a, v)
    # ceiling tube lamp: lit at night on half of the open workshops (night_only_emission)
    gm = "IW_Bldg_PorchLamp" if v.random() < (CTX.fill or {}).get("shop_lit", 0.4) else "IW_Bldg_LampFrost"
    fbox(dm, Fi, L / 2 - 0.6, L / 2 + 0.6, h - 0.06, h - 0.02, dd * 0.45, dd * 0.45 + 0.05, gm, skip_back=False)
    return True


def build_workshop(mb, b, rng):
    """U2 type J: one-storey back-land workshop / storage building / garage (作業所・倉庫・車庫), 4-8 m x 5-10 m, 3.2-4.8 m.
    U2 round 2 (review buildings S1): one of four forms (J_FORMS), wall from J_WALLS (light / mid siding and mortar; the layout's
    wall only 8 %), roof colour from J_ROOFS, door / window / lamp / canopy / clutter positions by the U2 generator; so two J
    facing each other differ. Every choice comes from V() (seed id:variant:u2): deterministic, layout unchanged."""
    FILL["workshops"] += 1
    W, D = b["size"]
    H = float(b["height"])
    v = V()
    form = _pick(v, J_FORMS)
    FILL["j_" + form] = FILL.get("j_" + form, 0) + 1
    wm = _pick(v, J_WALLS) or wall_mat_of(b)
    if wm == "IW_Bldg_Galvalume" and v.random() < 0.5:
        wm = "IW_Bldg_SidingMetal"
    if form == "prefab":
        wm = "IW_Bldg_WhitePanel" if v.random() < 0.55 else "IW_Bldg_SidingCream"
    rmat = _pick(v, J_ROOFS)
    base = 0.08
    roof = {"store": "shed", "garage": "gable", "prefab": "flat"}.get(form) or ("gable" if v.random() < 0.5 else "shed")
    if form == "store" and v.random() < 0.25:
        roof = b.get("roof", "shed") if b.get("roof") in ("shed", "gable") else "shed"
    box(mb, -W / 2, W / 2, -D / 2, D / 2, 0, base, "IW_Bldg_Base")
    if roof == "gable":
        rise = max(0.45, min(0.95, 0.12 * min(W, D)))
        z_eave = H - rise
        top = z_eave
        walls(mb, rect(W, D), base, top, wm)
        roof_pitched(mb, W, D, z_eave, H, "gable", rmat, wm, overhang=0.30, verge=0.22, t=0.08, gutter=v.random() < 0.5,
                     style="metal")
    elif roof == "flat":
        top = H - (0.15 if form == "prefab" else 0.0)
        walls(mb, rect(W, D), base, top, wm)
        roof_flat(mb, rect(W, D), H, 0.15 if form == "prefab" else 0.3)
    else:
        top = H - 0.9
        walls(mb, rect(W, D), base, top, wm)
        add_roof(mb, dict(b, roof="shed"), W, D, top, wm, v, shed_mat=rmat)
    corner_finish(mb, W, D, base, top, wm, trim_only=True)
    Fs = rect_facades(-W / 2, W / 2, -D / 2, D / 2)
    F = Fs[0]
    zt = top - 0.45
    left = v.random() < 0.5
    lamp_p = CTX.fill.get("shop_lit", 0.4) if CTX.fill else 0.4
    s0 = sw = canopy_z = None
    if form == "open":
        sw = min(W - 0.9, max(2.4, W * (0.55 + 0.3 * v.random())))
        s0 = 0.45 if left else W - 0.45 - sw
        hb = min(2.6, zt)
        if open_bay(mb, F, s0, s0 + sw, base, hb, min(D - 0.6, 2.2 + 1.2 * v.random()), v):
            if hb + 0.35 < top:
                front_canopy(mb, F, s0 - 0.2, s0 + sw + 0.2, hb + 0.18, 0.9 + 0.4 * v.random(),
                             "IW_Roof_Galvalume" if rmat == "IW_Roof_MetalDark" else rmat)
        else:
            form = "store"
    if form == "prefab":
        dw = 0.8
        ad = 0.75 if left else W - 0.75
        v.random()
        door(mb, F, ad, dw, 1.95, ("steel", "back", "flat"), z=base, canopy=False, frame="IW_Bldg_AluFrame")
        lamp_box(dmb(mb), F, ad + (0.62 if left else -0.62), min(top - 0.3, base + 2.1), lit_p=lamp_p)
        nwin = 1 if W < 4.6 else 2
        for k in range(nwin):
            aw = (ad + dw / 2 + 0.6 + 0.85 + k * 1.9) if left else (ad - dw / 2 - 0.6 - 0.85 - k * 1.9)
            if 0.9 < aw < W - 0.9:
                window(mb, F, aw, base + 0.95, 1.6, 1.0, v)
        s0, sw = (ad - 0.5, 1.0)
    elif form in ("store", "garage"):
        if form == "garage" or (b.get("ground", "garage_shutter") == "garage_shutter" and v.random() < 0.6):
            sw = (min(W - 1.0, 2.8 + 0.8 * v.random()) if form == "garage" else min(W - 1.4, 2.6 + 1.0 * v.random())) if W >= 4.2 else W - 1.0
            s0 = 0.5 if left else W - 0.5 - sw
            shutter(mb, F, s0, s0 + sw, min(2.5, zt))
        else:
            sw = min(W - 1.4, 1.8 + 0.8 * v.random())
            s0 = 0.5 if left else W - 0.5 - sw
            slide_door(mb, F, s0, s0 + sw, min(2.2, zt), wm if v.random() < 0.5 else "IW_Bldg_SteelGrey")
        if v.random() < 0.4 and min(2.5, zt) + 0.5 < top:      # lean-to canopy over the door
            canopy_z = min(2.5, zt) + 0.42
            front_canopy(mb, F, s0 - 0.35, s0 + sw + 0.35, min(2.5, zt) + 0.42, 0.7 + 0.3 * v.random(),
                         "IW_Roof_Galvalume" if rmat == "IW_Roof_MetalDark" else rmat)
    if form != "prefab":
        rest = (s0 + sw + 0.25, W - 0.2) if s0 < 1.0 else (0.2, s0 - 0.25)
        if rest[1] - rest[0] > 1.15:   # side door (or a front window) beside the opening
            ad = (rest[0] + rest[1]) / 2
            if form == "open" or v.random() < 0.7:
                v.random()
                door(mb, F, ad, 0.78, 1.9, ("steel", "steel", "back"), z=base, canopy=False, frame="IW_Bldg_SteelDark")
                lamp_box(dmb(mb), F, ad, min(top - 0.35, base + 2.05), lit_p=lamp_p)
            else:
                window(mb, F, ad, base + 1.1, min(1.2, rest[1] - rest[0] - 0.3), 0.8, v, small=True, grille=v.random() < 0.5)
                lamp_box(dmb(mb), F, ad, min(top - 0.3, base + 2.15), lit_p=lamp_p)
        elif form != "open" and canopy_z is not None:          # no side door: a downlight under the canopy
            lamp_box(dmb(mb), F, s0 + sw / 2, canopy_z, lit_p=lamp_p, down=True)
        elif form != "open" and min(2.5, zt) + 0.75 < top:   # or a lamp over the opening (clear of the shutter box)
            lamp_box(dmb(mb), F, s0 + sw / 2, min(2.5, zt) + 0.47, lit_p=lamp_p)
    # windows on the sides / back: 0-2, at varied positions
    sides = [Fs[1], Fs[3], Fs[2]]
    v.shuffle(sides)
    nw = 1 + int(v.random() * 2) if form != "open" else int(v.random() * 2)
    for Fw in sides[:nw]:
        aw = free_spot(mb, Fw, [Fw.L * f for f in (0.25 + 0.5 * v.random(), 0.5, 0.3, 0.7)], 1.1, 1.0, 2.1)
        if aw is not None:
            big = form == "prefab" or v.random() < 0.3
            window(mb, Fw, aw, 1.25 if not big else base + 0.95, (1.6 if big else (0.9 if v.random() < 0.6 else 1.2)),
                   1.0 if big else 0.6, v, small=not big, grille=(not big) and v.random() < 0.5)
    Fv = sides[1]
    av = free_spot(mb, Fv, [Fv.L * 0.7, Fv.L * 0.3], 0.3, top - 0.9, top - 0.4)
    if av is not None and form != "prefab":
        vent_hood(mb, Fv, av, top - 0.85)
    # exterior clutter along a side / the back (0.3-0.6 m deep), and on 40 % beside the front opening
    dm = dmb(mb)
    for Fc, n_max in ((sides[2], 3), (sides[0], 1 if v.random() < 0.5 else 0)):
        a = 0.6 + 0.6 * v.random()
        for _ in range(1 + int(v.random() * n_max) if n_max else 0):
            if a > Fc.L - 0.8:
                break
            hs = holes_on(mb, Fc)
            if any(h[0] < a + 0.7 and h[1] > a - 0.7 and h[2] < 2.6 for h in hs):
                a += 0.8
                continue
            a += clutter(dm, Fc, a, v) + 0.25 + 0.4 * v.random()
    if form != "prefab" and v.random() < 0.4:
        a = (s0 + sw + 0.55) if s0 + sw + 1.2 < W else (s0 - 0.55)
        if 0.45 < a < W - 0.45 and not any(h[0] < a + 0.6 and h[1] > a - 0.6 and h[2] < 2.2 for h in holes_on(mb, F)):
            clutter(dm, F, a, v)
    if roof != "shed" and v.random() < 0.5:   # (the shed roof brings its own front downpipe)
        rainpipe(mb, Fs[2] if roof == "flat" else Fs[1], 0.15, top)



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
        u = U()
        # U1 roofing by era (R§2.2, R§5 item 14): hip_tile = old J-tile house; plain hip / gable houses and shops: half of the grey
        # ones get 1980s-2010s slate; eaves 0.6-0.9 m on houses (R§2.2 [V]), 0.45-0.6 on shop houses
        if roof != "hip_tile" and b["type"] in ("A", "C") and rm in ("IW_Roof_TileGrey", "IW_Roof_TileDark") and u.random() < 0.5:
            rm = rm.replace("Tile", "Slate")
        if b["type"] == "A" and abs(overhang - 0.6) < 1e-9:
            overhang = (0.65 + 0.15 * u.random()) if roof == "hip_tile" else (0.6 + 0.3 * u.random())
        elif b["type"] == "C" and abs(overhang - 0.6) < 1e-9:
            overhang = 0.45 + 0.15 * u.random()
        st = ROOF_STYLE.get(rm, "metal")
        CTX.roof_style, CTX.roof_overhang = st, overhang   # U2: solar water heaters go on J-tile roofs only
        if abs(t - 0.14) < 1e-9:
            t = 0.08 if st == "jtile" else (0.05 if st == "slate" else t)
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
        # U1 (R§2.2): 2010s box house, zero eave (nokizero) galvalume shed with 25 mm standing seams every 0.455 m and a deep
        # 0.22 m fascia all round, a 60 mm downpipe at a front corner
        o, sv = 0.06, 0.04
        s = (hi - lo) / D
        top = [(-W / 2 - sv, -D / 2 - o, lo - s * o), (W / 2 + sv, -D / 2 - o, lo - s * o),
               (W / 2 + sv, D / 2 + o, hi + s * o), (-W / 2 - sv, D / 2 + o, hi + s * o)]
        top = [(p[0], p[1], p[2] + 0.06) for p in top]
        extrude_down(mb, top, 0.06, sm, slope_basis(top), lambda i: True)
        dm = dmb(mb)
        for x in slots(W + 2 * sv, 0.1, 0.455):
            xx = -W / 2 - sv + x
            p0 = (xx, -D / 2 - o, lo - s * o + 0.06)
            p1 = (xx, D / 2 + o, hi + s * o + 0.06)
            for sg in (-1, 1):
                q = [(xx + sg * 0.015, p0[1], p0[2]), (xx + sg * 0.015, p1[1], p1[2]), (xx, p1[1], p1[2] + 0.025), (xx, p0[1], p0[2] + 0.025)]
                dm.poly_n(q, norm((sg * 0.025, 0.0, 0.015)), sm)
        fm = "IW_Bldg_SteelDark" if U().random() < 0.6 else sm
        ft = 0.22
        for (ax, ay, az), (bx, by, bz), nn in ((top[0], top[1], (0, -1, 0)), (top[1], top[2], (1, 0, 0)), (top[2], top[3], (0, 1, 0)),
                                               (top[3], top[0], (-1, 0, 0))):
            off = (nn[0] * 0.02, nn[1] * 0.02)
            q = [(ax + off[0], ay + off[1], az - ft), (bx + off[0], by + off[1], bz - ft), (bx + off[0], by + off[1], bz + 0.02),
                 (ax + off[0], ay + off[1], az + 0.02)]
            mb.poly_n(q, nn, fm)
            mb.poly_n([(ax, ay, az - ft), (bx, by, bz - ft), q[1], q[0]], (0, 0, -1), fm)
        rainpipe(mb, rect_facades(-W / 2, W / 2, -D / 2, D / 2)[0], 0.15 if U().random() < 0.5 else W - 0.15, lo + 0.05)
    else:
        roof_flat(mb, rect(W, D), H, H - z_eave if z_eave < H else 0.5)


def side_windows(mb, F, fl, sh, rng, density=0.6, amado=None, office=False, z_limit=None, cheap=False, small_p=0.4):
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
    CTX.antenna = (x, y)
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


def siding_below(b, wm):
    """P3: material of the ground floor of a younger pitched-roof house (about half of the mortar and panel houses), else None. One seed per house."""
    if b["type"] != "A" or b["roof"] == "hip_tile" or wm not in ("IW_Bldg_MortarBeige", "IW_Bldg_MortarGrey", "IW_Bldg_WhitePanel", "IW_Bldg_PlasterWhite",
                                                                   "IW_Bldg_ConcreteWhite", "IW_Bldg_SidingMetal"):
        return None
    r = entrances.rng("siding").random()
    if r >= 0.56:
        return None
    if wm == "IW_Bldg_MortarBeige":
        return "IW_Bldg_SidingBrickBrown" if r < 0.19 else "IW_Bldg_SidingBrickCream"
    return "IW_Bldg_SidingBrickBrown" if r < 0.13 else ("IW_Bldg_SidingBrickCream" if r < 0.24 else "IW_Bldg_SidingBrickGrey")


def base_vents(mb, Fs, base, skip):
    """P3: openings of the crawl space (yukashita kanki-ko) in the foundation of a wooden house, 400 x 150 mm with bars, every 2.6 m on three sides."""
    dm = dmb(mb)
    for i, F in enumerate((Fs[0], Fs[1], Fs[3])):
        for a in slots(F.L, 1.0, 3.4):
            if i == 0 and skip[0] - 0.3 < a < skip[1] + 0.3:
                continue
            z0, z1 = base * 0.42, base * 0.42 + 0.15
            frect(dm, F, a - 0.20, a + 0.20, z0, z1, 0.004, "IW_Bldg_SteelDark")
            fbox(dm, F, a - 0.215, a + 0.215, z1, z1 + 0.015, 0.0, 0.014, "IW_Bldg_SteelGrey")
            for k in range(4):
                x = a - 0.12 + 0.08 * k
                frect(dm, F, x - 0.007, x + 0.007, z0, z1, 0.008, "IW_Bldg_SteelGrey")


def build_house(mb, b, rng):
    """W§4 A: two-storey detached house (also the fallback for 1-storey and odd types)."""
    W, D = b["size"]; wm = wall_mat_of(b)
    base = 0.45
    fl, sh, z_eave = storey_plan(b, base)
    top = z_eave if b["roof"] not in ("flat", "shed") else (float(b["height"]) if b["roof"] == "flat" else float(b["height"]) - 0.9)
    box(mb, -W / 2, W / 2, -D / 2, D / 2, 0, base, "IW_Bldg_Base")
    low, bev = siding_below(b, wm) if len(fl) > 1 else None, 0.0 if wm in TRIM_WALLS else 0.012
    if low:      # P3: ceramic siding up to the belt board under the first floor
        zb = fl[1] - 0.16
        walls(mb, rect(W, D), base, zb, low, bevel=bev)
        walls(mb, rect(W, D), zb, top, wm, bevel=bev)
        belt = "IW_Bldg_FasciaBrown" if entrances.rng("belt").random() < 0.35 else "IW_Bldg_Fascia"
        for i, F_ in enumerate(rect_facades(-W / 2, W / 2, -D / 2, D / 2)):
            bevel_slab(dmb(mb), F_, -0.020 - 0.002 * (i % 2), F_.L + 0.020 + 0.002 * (i % 2), zb - 0.075, zb + 0.075, 0.0, 0.020, belt, bev=0.006)
    else:
        walls(mb, rect(W, D), base, top, wm, bevel=bev)
    add_roof(mb, b, W, D, z_eave, wm, rng)
    amado = "IW_Bldg_AmadoBrown" if rng.random() < 0.35 else "IW_Bldg_Amado"
    Fs = rect_facades(-W / 2, W / 2, -D / 2, D / 2)
    for F_ in Fs:   # U1: steel drip strip (mizukiri) 22 mm proud on top of the foundation (R§2.3)
        fprofile(dmb(mb), F_, -0.020, F_.L + 0.024, [(0.0, base - 0.012), (0.022, base - 0.006), (0.022, base + 0.004),   # r3: ends
                                                                                                         # off the neighbour's face
                                                     (0.0, base + 0.012)], "IW_Bldg_SteelGrey")
    F = Fs[0]
    dl = rng.random() < 0.5
    a_door = 1.1 if dl else W - 1.1
    cars = yard_cars(b, W, D) if (b.get("front") or {}).get("parking_pad") else []
    sside, land = porch_steps_side(b, W, D, a_door, 0.9, 0.3 * max(1, int(round(base / 0.16))), cars)
    yd = float(b.get("yard_depth", 1.0) or 0.0)
    if fill_on() and not sside and yd < 0.95:   # U2: front on a narrow passage: the porch steps run along the wall
        sside, land = (1 if a_door < W / 2 else -1), max(0.25, min(0.35, yd - 0.05))
    # P3: recessed porch; older roofs get a sliding pair, the others a panelled or a plain modern leaf
    near = [a for a in slots(W, 1.3, 2.6) if abs(a - a_door) >= 1.5]
    lim = (max([0.24] + [a + 1.02 for a in near if a < a_door]), min([W - 0.24] + [a - 1.02 for a in near if a > a_door]))
    style = "slide" if b["roof"] == "hip_tile" or CTX.roof_style == "jtile" and entrances.rng("style").random() < 0.35 else (
        "carved" if entrances.rng("style2").random() < 0.55 else "modern")
    if not (b["type"] == "A" and entrances.entrance(mb, F, a_door, base, style, low or wm, lim, roof_mat_of(b), sside, land, base)):
        door(mb, F, a_door, 0.9, 2.05, "carved" if style == "slide" else style, z=base, steps=base, side_steps=sside, landing=land)
        porch_lamp(mb, F, a_door, 0.9, base, z_canopy=base + 2.05 + 0.22)
    if b["type"] == "A" and entrances.rng("vents").random() < 0.75:
        base_vents(mb, Fs, base, (min(lim[0], a_door - 1.0), a_door + 1.0) if a_door < W / 2 else (a_door - 1.0, max(lim[1], a_door + 1.0)))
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
    # services: AC unit and gas water heater + meter on a side (R§2.6); downpipes come with the roof's gutters (U1)
    Fside = Fs[1] if rng.random() < 0.5 else Fs[3]
    acunit(mb, Fside, Fside.L * 0.35, 0.1)
    gas_meter(mb, Fside, 1.0)
    if b["roof"] in ("hip", "hip_tile", "gable"):
        if rng.random() < 0.45:
            tv_antenna(mb, (rng.random() - 0.5) * W * 0.4, D * 0.12, float(b["height"]) - 0.25, rng)
    # electricity meter (clear of the window openings), kitchen vent hood on the other side
    ae = free_spot(mb, Fside, [0.6, 2.0, Fside.L - 0.55, Fside.L * 0.5], 0.3, 1.45, 2.0)
    if ae is not None:
        elec_meter(mb, Fside, ae)
    Fv = Fs[3] if Fside is Fs[1] else Fs[1]
    av = free_spot(mb, Fv, [Fv.L - 0.7, Fv.L * 0.5, 1.2], 0.3, base + 1.6, base + 2.0)
    if av is not None:
        vent_hood(mb, Fv, av, base + 1.65)
    back_fill(mb, b, Fs[2], base, fl, "house")   # U2: back door, wet-room / kitchen windows, vents, AC / water heater
    if b["roof"] == "flat":
        flat_rainpipe(mb, Fs[2], top)
    if fill_on() and CTX.roof_style == "jtile" and V().random() < (0.4 if b["roof"] == "hip_tile" else 0.15):
        solar_heater(mb, W, D, z_eave, float(b["height"]), CTX.roof_overhang)
    corner_finish(mb, W, D, base, top, wm)
    front_yard(mb, b, rng, W, D, a_door, cars)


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
    wallq(mb, (-W / 2, -D / 2), (-W / 2 + split, -D / 2), base, top, other)
    wallq(mb, (-W / 2 + split, -D / 2), (W / 2, -D / 2), base, top, wm)
    for i in range(1, 4):
        wallq(mb, pts[i], pts[(i + 1) % 4], base, top, wm if i != 3 else other)
    if b["roof"] == "flat":
        roof_flat(mb, pts, H, 0.25, coping="IW_Bldg_SteelDark", inset=0.08)
    else:
        add_roof(mb, b, W, D, z_eave, wm, rng, overhang=0.25, gutter=False)
    Fs = rect_facades(-W / 2, W / 2, -D / 2, D / 2)
    F = Fs[0]
    a_door = split * 0.5
    r_ = entrances.rng("inner").random()      # P3: recessed porch, half of them lined with wood
    if not entrances.entrance(mb, F, a_door, base, "modern", other, (0.24, split - 0.16), slab=True,
                              inner="IW_Bldg_TimberDark" if r_ < 0.5 else wm):
        door(mb, F, a_door, 0.9, 2.1, "modern", z=base, canopy=False, frame="IW_Bldg_SteelDark")
        porch_lamp(mb, F, a_door, 0.9, base, z_canopy=base + 2.3)
    fbox(mb, F, a_door - 0.9, a_door + 0.9, base + 2.3 + 0.02, base + 2.42, 0, 1.0, "IW_Bldg_SteelDark")
    for k, zf in enumerate(fl):
        n = 1 + (rng.random() < 0.6)
        for i in range(n):
            a = split + (W - split) * (i + 1) / (n + 1)
            if rng.random() < 0.5:   # r3: narrower when the slots are closer than the window (frames overlapped)
                window(mb, F, a, zf + 1.65, min(1.2, (W - split) / (n + 1) - 0.25), 0.45, rng, frame="IW_Bldg_SteelDark")
            else:
                window(mb, F, a, zf + 0.35, 0.4, 1.8, rng, frame="IW_Bldg_SteelDark")
    for F2 in Fs[1:]:
        for k, zf in enumerate(fl):
            for a in slots(F2.L, 1.0, 3.0):
                if rng.random() < 0.45:
                    window(mb, F2, a, zf + 1.5, 1.2 if rng.random() < 0.6 else 0.6, 0.6, rng, frame="IW_Bldg_SteelDark")
    Fside = Fs[1] if rng.random() < 0.5 else Fs[3]
    acunit(mb, Fside, 1.2, 0.1); gas_meter(mb, Fside, 2.2)
    back_fill(mb, b, Fs[2], base, fl, "box", door_p=0.6)   # U2
    if b["roof"] == "flat":
        flat_rainpipe(mb, Fs[2], H)
    if fill_on() and b["roof"] == "flat" and V().random() < 0.15:   # BS dish on a short mast at the back parapet
        Fb_ = Fs[2] if faces_sw(Fs[2]) else (Fs[1] if faces_sw(Fs[1]) else (Fs[3] if faces_sw(Fs[3]) else None))
        if Fb_ is not None:
            bs_dish(dmb(mb), Fb_, Fb_.L * 0.3, H - 0.35, 0.12, V())
    corner_finish(mb, W, D, base, top, wm, trim_only=True)
    front_yard(mb, b, rng, W, D, a_door, yard_cars(b, W, D) if (b.get("front") or {}).get("parking_pad") else [])


def build_shop_house(mb, b, rng):
    """W§4 C: shop or garage on the ground floor behind grey roll-up shutters, sign band, living space above."""
    W, D = b["size"]; wm = wall_mat_of(b)
    H = float(b["height"]); st = int(b["storeys"])
    base = 0.1
    gh = 3.2
    fl, sh, z_eave = storey_plan(b, base, ground_h=gh)
    top = z_eave if b["roof"] not in ("flat", "shed") else (H if b["roof"] == "flat" else H - 0.9)
    box(mb, -W / 2, W / 2, -D / 2, D / 2, 0, base, "IW_Bldg_Base")
    walls(mb, rect(W, D), base, top, wm, bevel=0.0 if wm in TRIM_WALLS else 0.012)
    corner_finish(mb, W, D, base, top, wm)
    add_roof(mb, b, W, D, z_eave, wm, rng)
    Fs = rect_facades(-W / 2, W / 2, -D / 2, D / 2)
    F = Fs[0]
    shop = b.get("shop") or {}
    sb = SIGNS["by_building"].get(b["id"], {})
    ground = b.get("ground", "shop_shutter")
    lit_sign = rng.random() < 0.55 or bool(shop.get("lit"))
    r5 = random.Random(seed_of(b["id"], b["variant"], "v5 sign")).random()      # ST-12: two of three closed shops keep their sign off
    if ground != "shop_glass" and r5 >= 0.34:
        lit_sign = False
    store = b["id"] == "b_p3_store"
    zt = base + gh - 0.05 if st > 1 else (3.0 if store else top - 0.9)
    if ground == "garage_shutter":
        sw = float(b.get("shutter_width") or min(3.5, W - 2.0))
        left = rng.random() < 0.5 if b["id"] != "b_origin_garage" else False   # W§3.1: shutter towards the origin view
        s0 = 0.4 if left else W - 0.4 - sw
        shutter(mb, F, s0, s0 + sw, 2.5)
        ad = s0 + sw + 0.9 if left else s0 - 0.9
        door(mb, F, ad, 0.85, 2.0, ("carved", "carved", "modern"), z=base, canopy=True)
        porch_lamp(mb, F, ad, 0.85, base, z_canopy=base + 2.0 + 0.22)
        if W - sw > 3.6:
            window(mb, F, (ad + (W - 0.3 if left else 0.3)) / 2, 1.0, 0.6, 0.75, rng, small=True, grille=True)
    elif ground == "shop_glass":
        door_i = int(rng.random() * max(1, int(math.ceil((W - 0.6) / 2.0))))
        lit_front = store or rng.random() < 0.55
        shopfront(mb, F, 0.3, W - 0.3, zt - 0.1, lit=lit_front, rng=rng, store=store, door_at=None if store else door_i, floor=base)
        lit_sign = b["id"] in SHOP_ROOMS or lit_sign and (lit_front or r5 < 0.34)
    else:  # shop_shutter
        shutter(mb, F, 0.35, W - 1.45, zt - 0.5, paint=random.Random(seed_of(b["id"], b["variant"], "v5 shutter")))
        door(mb, F, W - 0.85, 0.8, 2.0, ("carved", "back", "steel"), z=base, canopy=False)
    if store:   # convenience store fascia, lit (W§3.3, W§8)
        fbox(mb, F, -0.2, W + 0.2, zt, top - 0.15, 0, 0.3, "IW_Bldg_WhitePanel", extra_skip=[(0, 0, -1)])
        r = SIGNS["band"]["store"]
        hh = (r[3] - r[1])
        z0f, z1f = zt + 0.12, top - 0.27
        frect(mb, F, -0.2, W + 0.2, z0f + 0.28, z0f + 0.3, 0.305, "IW_Bldg_SignBandLit", rect_uv(bg_uv_mid(r)))      # all of the fascia in one plane (FR-656)
        board_face(mb, F, -0.2, W + 0.2, z0f + 0.3, z1f, 0.305, "IW_Bldg_SignBandLit", (r[0], r[1] + hh * 0.2, r[2], r[3]))
        # brand stripes (yellow over purple, review 2026-12-09) along the whole fascia, sampled from the stripe rows of the cell
        purple = (r[0] + 0.001, r[1] + hh * 0.03, r[0] + 0.003, r[1] + hh * 0.06)
        yellow = (r[0] + 0.001, r[1] + hh * 0.12, r[0] + 0.003, r[1] + hh * 0.15)
        frect(mb, F, -0.2, W + 0.2, z0f, z0f + 0.14, 0.305, "IW_Bldg_SignBandLit", rect_uv(purple))
        frect(mb, F, -0.2, W + 0.2, z0f + 0.14, z0f + 0.28, 0.305, "IW_Bldg_SignBandLit", rect_uv(yellow))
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
    if b["roof"] == "flat":
        rainpipe(mb, F, 0.1, top)
    back_fill(mb, b, Fs[2], base, fl, "shop")   # U2
    for F2 in (Fs[1], Fs[3]):
        side_fill(mb, F2, base, "shop")
    if b["roof"] == "flat":
        flat_rainpipe(mb, Fs[2], top)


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
              door_at=int(rng.random() * 3), floor=base)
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
        text_board(mb, F, (W - sw) / 2 + 0.06, (W + sw) / 2 - 0.06, zh - 0.04, zh + 0.89, 0.505, sb["roof"],
                   "IW_Bldg_SignSpot" if b["id"] in SHOP_ROOMS else "IW_Bldg_SignBand")
        if b["id"] in SHOP_ROOMS:      # ST-12: two gooseneck lamps over the board of an open shop
            dm = dmb(mb)
            for a in (W / 2 - sw * 0.26, W / 2 + sw * 0.26):
                tube(dm, [F.P(a, zh + 0.93, 0.42), F.P(a, zh + 1.10, 0.44), F.P(a, zh + 1.17, 0.62), F.P(a, zh + 1.12, 0.84)], 0.011, "IW_Bldg_SteelDark", sides=5)
                fbox(dm, F, a - 0.075, a + 0.075, zh + 1.03, zh + 1.12, 0.76, 0.92, "IW_Bldg_SteelDark", skip_back=False)
    # upper floor: lattice windows
    zf = fl[1] if len(fl) > 1 else gh + base
    for a in slots(W, 1.4, 2.6):
        g = window(mb, F, a, zf + 0.75, 1.8, 1.15, rng, frame="IW_Bldg_TimberDark")
        frect(mb, F, a - 0.95, a + 0.95, zf + 0.7, zf + 1.95, 0.08, "IW_Bldg_Lattice", [(0, 0), (1.9, 0), (1.9, 1), (0, 1)])
    for F2 in Fs[1:]:
        side_windows(mb, F2, fl[1:], sh, rng, density=0.4, cheap=True)
    gas_meter(mb, Fs[1], 1.2)
    back_fill(mb, b, Fs[2], base, fl, "machiya")   # U2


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
    det_saved = CTX.det
    if CTX.fill is not None:   # U2: the body is turned by 180 deg when the balconies face the street (BS dish direction)
        CTX.fill["extra_rot"] = 0.0 if corridor_front else math.pi
    if det_saved is not None:
        CTX.det = MB()     # body-frame detail mesh, turned with the body below
    rims_saved = CTX.rims
    CTX.rims = window_rims.Rims() if rims_saved is not None else None
    nu = max(2, int(round((W - 2.6) / 4.3)))
    uw = (W - 2.6) / nu
    solid = rng.random() < 0.5
    for k, zf in enumerate(fl):
        for i in range(nu):
            a = uw * i
            door(body, Fc, a + uw * 0.28, 0.85, 2.0, "flat", z=zf, canopy=False)
            fbox(body, Fc, a + uw * 0.28 + 0.6, a + uw * 0.28 + 1.1, zf + 0.9, zf + 1.75, 0, 0.24, "IW_Bldg_SteelGrey")
            window(body, Fc, a + uw * 0.72, zf + 1.1, 0.9, 0.85, rng, small=True, grille=True)
            # balcony side
            if not (k == 0 and cafe):
                window(body, Fb, a + uw * 0.38, zf + 0.05, 1.7, 1.95, rng)
                window(body, Fb, a + uw * 0.78, zf + 0.9, 0.9, 1.1, rng)
        if k >= 1 or not cafe:
            if k >= 1:
                balcony(body, Fb, 0.0, Fb.L, zf, rng, depth=1.0, solid=solid, wall_mat=wm, laundry=True, ac=False, units=nu,
                        unit_ac=True)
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
            # R4F-1: the stair bay had no parapet: from the top corridor one walked over the neighbours' roofs into closed yards
            box(body, xs0, xs1, -D / 2, -D / 2 + 0.12, zf, zf + 1.1, wm, skip=((0, 0, -1), (1, 0, 0)))
            box(body, xs0, xs0 + 0.12, -D / 2 + 0.12, yc - 0.12, zf, zf + 1.1, wm, skip=((0, 0, -1), (0, -1, 0)))
            if k == st - 1:                                       # nothing goes up from here: a rail where the next flight would begin
                box(body, xs0 + 0.12, xs0 + 1.29, yc - 0.06, yc, zf, zf + 1.05, "IW_Bldg_SteelDark", skip=((0, 0, -1),))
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
        body.poly_n(pts, (1, 0, 0), "IW_Bldg_Rail", [(0, 0), (L, 0), (L, 1), (0, 1)])                                   # the rail as one sees it from the stairs
        box(body, xs0, xs0 + 0.04, yl, -D / 2 + sd - 0.06, zm, zm + 1.0, "IW_Bldg_SteelDark", skip=((0, 0, -1), (0, 1, 0)))   # the landing's open side
    for (px, py) in ((xs0, -D / 2), (xs0, -D / 2 + sd - 0.12), (xs1 - 0.12, -D / 2 + sd - 0.12)):   # r3: 5 mm proud of the slab edges
        box(body, px - 0.005, px + 0.125, py - 0.005, py + 0.125, 0, H - par + 0.3, "IW_Bldg_SteelDark")
    side_windows(body, Fr, fl, sh, rng, density=0.4)
    rot = 0.0 if corridor_front else math.pi
    opened = False
    if cafe and not corridor_front and st > 1:   # ST-9: the café front lies in the turned body's balcony wall (same a, same plane)
        ca0, ca1, ch = 0.2, 0.2 + (W - 2.6) - 0.4, fl[1] - 0.6
        cn = max(1, int(math.ceil((ca1 - ca0) / 2.0)))
        opened = room_cut(body, Fb, ca0, ca1, ch, (ca0 + (ca1 - ca0) / cn, ca0 + 2 * (ca1 - ca0) / cn))
    flush_walls()
    if det_saved is not None:
        det_saved.append(CTX.det, rot=rot)
        CTX.det = det_saved
    if rims_saved is not None:
        rims_saved.take(CTX.rims, rot)
        CTX.rims = rims_saved
    mb.append(body, rot=rot)
    if CTX.fill is not None:
        CTX.fill["extra_rot"] = 0.0
    # street-side extras in the final frame
    Ffront = Fa((-W / 2, -D / 2 + (0 if corridor_front else 1.0), 0), (1, 0, 0), (0, -1, 0), W)
    sb = SIGNS["by_building"].get(b["id"], {})
    if cafe and not corridor_front:
        x0 = -W / 2 + 2.6 if corridor_front else -W / 2
        a0 = x0 + W / 2 + 0.2; a1 = a0 + (W - 2.6) - 0.4
        shopfront(mb, Ffront, a0, a1, fl[1] - 0.6 if st > 1 else 3.0, lit=True, rng=rng, door_at=1, floor=base,
                  opened=opened)
        if "band" in sb:
            sign_band(mb, Ffront, a0 + 0.5, a1 - 0.5, fl[1] - 0.72, fl[1] - 0.18, sb["band"], True, d_out=0.12, d0=0.9, rim="IW_Bldg_FasciaBrown", sheets=False)      # one long board, one name
            # FR-716: the shop front goes on over the slab edge as brown sheet metal: the bare pale edge under the LED lamp was a blue band over the warm sign
            fbox(mb, Ffront, 0.0, W - 2.6, fl[1] - 0.215, fl[1] + 0.066, 1.0, 1.012, "IW_Bldg_FasciaBrown", skip_back=False)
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
                pipe4(mb, (ox, oy, z), (ox + dx * L, oy + dy * L, z), 0.046, "IW_Bldg_SteelGrey")   # r3: ledgers 4 mm thinner
                                                                                                      # than the standards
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
            box(mb, 0.5, W / 2 - 0.005, -D / 2 + 0.005, D / 2 - 4.0, 0, 0.02, "IW_Bldg_PilotisFloor", skip=((0, 0, -1),))   # r3: 5 mm
                                                                                               # inside the column faces
            Fe = Fa((-W / 2, -D / 2, 0), (1, 0, 0), (0, -1, 0), W / 2 + 0.5)
            shopfront(mb, Fe, 1.0, W / 2 - 0.8, 2.6, lit=True, rng=rng, door_at=1, floor=0.05)
            cols = [(W / 2 - 0.25, -D / 2 + 0.25), (W / 2 - 0.25, 0.0), (W / 2 - 0.25, D / 2 - 4.25), (0.75, -D / 2 + 0.25)]   # r3:
            # the back column ends at the back block instead of standing 5 cm into its wall face
        else:
            encl = rect(W, D / 2, -W / 2, 0.0)
            walls(mb, encl, 0, zg, gmat)
            box(mb, -W / 2 + 0.005, W / 2 - 0.005, -D / 2 + 0.005, 0.0, 0, 0.02, "IW_Bldg_ConcretePad", skip=((0, 0, -1),))   # r3
            Fe = Fa((-W / 2, 0.0, 0), (1, 0, 0), (0, -1, 0), W)
            shopfront(mb, Fe, W * 0.55, W - 0.6, 2.6, lit=rng.random() < 0.6, rng=rng, door_at=0, floor=0.05, office=True)
            cols = [(-W / 2 + 0.25, -D / 2 + 0.25), (W / 2 - 0.25, -D / 2 + 0.25)]
            if W > 9:
                cols.append((0.0, -D / 2 + 0.25))
        for (px, py) in cols:
            box(mb, px - 0.25, px + 0.25, py - 0.25, py + 0.25, 0, zg, "IW_Bldg_Concrete" if not clinic else "IW_Bldg_BrickRed")
    else:
        walls(mb, up, 0, H, wm)
        box(mb, -W / 2 - 0.01, W / 2 + 0.01, -D / 2 - 0.01, D / 2 + 0.01, 0, base, "IW_Bldg_Base")   # r3: plinth 10 mm proud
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
            shopfront(mb, Fg, 0.4, W * 0.5, 2.7, lit=rng.random() < 0.5, rng=rng, door_at=0, floor=base, office=True)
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
    back_fill(mb, b, Fs[2], base, fl, "office", door_p=0.9)   # U2: back door, small windows, AC bank
    for F2 in (Fs[1], Fs[3]):
        side_fill(mb, F2, base, "office")
    flat_rainpipe(mb, Fs[2], H)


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
            text_board(mb, F, W / 2 - 3.0, W / 2 + 3.0, 3.1 - 0.375, 3.1 + 0.375, 0.25, sb["plate"], "IW_Bldg_SignBand")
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
        box(mb, -0.8, 0.8, yy - 0.05, yy + (B0 - T0) / 7.0 + 0.05, zz - 0.3, min(zz, ph) + (0.004 if zz >= ph - 1e-6 else 0.0),
            "IW_Bldg_Stone")   # r3: the top step stands 4 mm over the platform top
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
        for k, (p0, p1) in enumerate((((-hs, -hs), (hs, -hs)), ((hs, -hs), (hs, hs)), ((hs, hs), (-hs, hs)), ((-hs, hs), (-hs, -hs)))):
            zk = z + (0.003 if k % 2 else 0.0)   # r3: crossing beams 3 mm apart
            pipe4(mb, (p0[0] * 1.2, p0[1] * 1.2, zk), (p1[0] * 1.2, p1[1] * 1.2, zk), 0.16, tm)
    box(mb, -hs - 0.55, hs + 0.55, -hs - 0.55, hs + 0.55, zf2 - 0.18, zf2, tm, skip=())
    for (p0, p1) in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
        q0 = (p0[0] * (hs + 0.5), p0[1] * (hs + 0.5)); q1 = (p1[0] * (hs + 0.5), p1[1] * (hs + 0.5))
        pipe4(mb, (q0[0], q0[1], zf2 + 0.75), (q1[0], q1[1], zf2 + 0.75), 0.08, tm)
        for t in range(4):   # r3: the corner post comes once (was built by both sides: duplicate faces)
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
            box(mb, x - 0.35, x + 0.35, y - 0.35, y + 0.35, 0, zp0 - 0.05, "IW_Bldg_SteelGrey")   # r3: top inside the deck
    # passage deck and glass walls
    box(mb, -W / 2 + 0.005, W / 2 - 0.005, -D / 2, D / 2, zp0 - 0.9, zp0, "IW_Bldg_WhiteMetal", skip=())   # r3: ends inside the towers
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
        walls(mb, rect(8.0, D - 0.01, xa, -D / 2 + 0.005), 0, zp1 + 0.6, "IW_Bldg_WhiteMetal")   # r3: 5 mm behind the deck faces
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
            fbox(mb, F, a - 0.1, a + 0.1, sh, H - 1.2, 0, dep + 0.004, "IW_Bldg_ConcreteWhite")   # r3: 4 mm proud of the parapets
    F = Fs[0]
    frect(mb, F, W / 2 - 4, W / 2 + 4, 0, 3.0, 0.03, "IW_Bldg_CivicGlassLit")
    fbox(mb, F, W / 2 - 5, W / 2 + 5, 3.0, 3.3, 0, 2.5, "IW_Bldg_ConcreteWhite")
    sb = SIGNS["by_building"].get(b["id"], {})
    if "apt" in sb:
        sign_quad(mb, F.P(W / 2, 3.65, 0.04), (0, -1, 0), 3.2, 0.8, "IW_Bldg_SignBand", SIGNS["band"][sb["apt"]])


PLAN = {}       # ST-10: backdrop_kit.plan(): distances, viewed side and storeys per backdrop building
KITS = {}       # ST-10 / ST-11: building id -> thin parts (MB)
BAY, STOREY = 4.0, 2.9      # one cell of the facade atlas


def build_backdrop(mb, b, rng):
    """Backdrop building: box with roof shape and the facade atlas (8 x 4 bays), low poly. ST-10 / ST-11 (graphics loop r1): every side
    starts at its own bay, some houses of the second row are 4-6 storey blocks, balconies on the side that is looked at, roof parts."""
    W, D = b["size"]
    H = float(b["height"])
    roof = b["roof"]
    wall = b.get("wall", "mortar_grey")
    fm = "IW_Bldg_Facade" + WALL_FACADE.get(wall, "Grey")
    sm = WALL_MAT.get(wall, "IW_Bldg_MortarGrey")
    e = PLAN.get(b["id"], {"route": 999.0, "rail": 999.0, "side": 0, "storeys": int(b["storeys"]), "rot": 0.0, "tall": False, "mast": False})
    r5 = random.Random(seed_of(b["id"], b["variant"], "v5"))
    near = min(e["route"], e["rail"])
    st = e["storeys"]
    if e["tall"]:
        roof, H = "flat", st * STOREY + 0.55
        if fm in ("IW_Bldg_FacadeTimber", "IW_Bldg_FacadeDark"):
            fm, sm = r5.choice((("IW_Bldg_FacadeWhite", "IW_Bldg_ConcreteWhite"), ("IW_Bldg_FacadeBrick", "IW_Bldg_BrickTile"), ("IW_Bldg_FacadeBeige", "IW_Bldg_MortarBeige")))
        backdrop_kit.count("tall blocks")
    if roof in ("hip", "hip_tile", "gable"):
        rise = min(2.2, 0.32 * min(W, D))
        top = H - rise
    elif roof == "shed":
        top = H - 0.9
    else:
        top = H
    pts = rect(W, D)
    rng.randrange(4)                                 # the sequence of the old random offsets stays
    if b["storeys"] <= 2:
        rng.randrange(2)
    v_off = 2 * STOREY if st <= 2 and r5.random() < 0.5 else 0.0      # rows 0-1 or 2-3 of the atlas: both start with a ground floor
    offs = r5.sample(range(8), 4)
    for i in range(4):
        a, c = pts[i], pts[(i + 1) % 4]
        L = math.hypot(c[0] - a[0], c[1] - a[1])
        if not e["tall"]:
            uo = BAY * offs[i]
            mb.poly([(a[0], a[1], 0), (c[0], c[1], 0), (c[0], c[1], top), (a[0], a[1], top)], fm,
                    uv=[(uo, v_off), (uo + L, v_off), (uo + L, v_off + top), (uo, v_off + top)])
            continue
        for k in range(st):                          # blocks: storey by storey, upper rows 1 and 3, each with its own shift of bays
            z0, z1 = k * STOREY, (k + 1) * STOREY if k < st - 1 else top
            row = 0 if k == 0 else (1, 3)[(k + offs[0]) % 2]
            uo = BAY * ((offs[i] + 3 * k + (r5.randrange(8) if k else 0)) % 8)
            v0 = row * STOREY
            mb.poly([(a[0], a[1], z0), (c[0], c[1], z0), (c[0], c[1], z1), (a[0], a[1], z1)], fm,
                    uv=[(uo, v0), (uo + L, v0), (uo + L, v0 + min(z1 - z0, STOREY)), (uo, v0 + min(z1 - z0, STOREY))])
    rm = roof_mat_of(b)
    ridges = []
    if roof in ("hip", "hip_tile", "gable"):
        o = 0.60                                     # ST-10: it was 0.45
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
        ridges = [R(R0), R(R1)]
        for p in polys:
            if len(p) == 4 and abs(p[2][0] - p[3][0]) < 1e-3 and abs(p[2][1] - p[3][1]) < 1e-3:
                p = p[:3]
            pr = [R(q) for q in p]
            mb.poly(pr, rm, basis=slope_basis(pr))
        # soffit ring under the eaves (seen from the street)
        ex = Lx + (0.3 if roof == "gable" else o)
        outer = [R(q) for q in [(-ex, -Ly - o, ze), (ex, -Ly - o, ze), (ex, Ly + o, ze), (-ex, Ly + o, ze)]]
        inner = [R(q) for q in [(-Lx, -Ly, ze), (Lx, -Ly, ze), (Lx, Ly, ze), (-Lx, Ly, ze)]]
        fz = 0.18   # U1: fascia board under the eave edge, soffit at its foot (R§2.2)
        for i in range(4):
            o0, o1 = outer[i], outer[(i + 1) % 4]
            mb.poly([(o0[0], o0[1], o0[2] - fz), (o1[0], o1[1], o1[2] - fz), o1, o0], "IW_Bldg_SteelGrey")
            mb.poly([(o0[0], o0[1], o0[2] - fz), inner[i][:2] + (inner[i][2] - fz,), inner[(i + 1) % 4][:2] + (inner[(i + 1) % 4][2] - fz,),
                     (o1[0], o1[1], o1[2] - fz)], sm)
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
        dz = 0.45 if near < 105.0 else 0.0
        mb.poly([(-W / 2, -D / 2, top - dz), (W / 2, -D / 2, top - dz), (W / 2, D / 2, top - dz), (-W / 2, D / 2, top - dz)], "IW_Roof_Flat")
        if dz:
            backdrop_kit.parapet(mb, W, D, top, dz, far=near > 40.0)
    backdrop_parts(mb, b, e, r5, roof, W, D, H, top, sm, rm, ridges, near, st)
    sb = SIGNS["by_building"].get(b["id"], {})
    key = sb.get("band") or sb.get("roof")
    if key:
        half = min(W * 0.85, 7.0) / 2
        text_board(mb, Fa((0, -D / 2, 0), (1, 0, 0), (0, -1, 0), W / 2), -half, half, 2.9, 3.5, 0.05, key, "IW_Bldg_SignBandLit" if rng.random() < 0.5 else "IW_Bldg_SignBand")
    if "vert" in sb:
        sign_quad(mb, (W / 2 - 0.6, -D / 2 - 0.05, 5.0), (0, -1, 0), 0.6, 2.4, "IW_Bldg_SignVertLit", SIGNS["vert"][sb["vert"]])


def backdrop_parts(mb, b, e, r, roof, W, D, H, top, sm, rm, ridges, near, st):
    """Balconies, air conditioners, ridge, aerial, tank, lift hut, railing (backdrop_kit.py) of one backdrop building."""
    if near > 105.0:
        return
    k = backdrop_kit; kit = CTX.kit
    if kit is None:
        return
    thick = 0.025 if near < 40.0 else 0.04
    # the side that looks at the track or the route
    s = k.Side(e["side"], W, D)
    bays = int(s.L // BAY)
    if near < 65.0 and st >= 2 and s.L > 5.5 and (e["tall"] or r.random() < 0.5):
        wide = s.L - 0.8 if e["tall"] else min(s.L - 1.0, r.choice((3.6, 5.4, 7.0)))
        a0 = 0.4 if e["tall"] else (r.uniform(0.4, s.L - wide - 0.4) if s.L - wide > 0.9 else (s.L - wide) / 2)
        for q in range(1, st):
            if q * STOREY + 1.6 < top:
                k.balcony(mb, kit, s, a0, a0 + wide, q * STOREY + 0.02, r, sm, laundry=0.4 if not e["tall"] else 0.5, far=near > 40.0)
    if near < 70.0:
        for i in (e["side"], (e["side"] + 1) % 4):
            w = k.Side(i, W, D)
            if r.random() < 0.5 and w.L > 4.0:
                z = STOREY * r.randrange(1, st) + 0.35 if st > 1 else 0.3
                if z + 0.8 < top:
                    k.wall_ac(mb, kit, w, r.choice((0.75, w.L - 1.25)), z, pipe_to=min(top - 0.1, z + 1.5), far=near > 40.0)
    if ridges and rm.startswith("IW_Roof_Tile") and near < 80.0 and math.dist(*ridges) > 1.6:
        k.ridge(mb, ridges[0], ridges[1], rm)
    if roof in ("hip", "hip_tile", "gable"):
        if r.random() < 0.42:
            q = r.uniform(0.15, 0.85)
            x, y, z = [ridges[0][i] + (ridges[1][i] - ridges[0][i]) * q for i in range(3)]
            k.aerial(kit, x, y, z, e["rot"], r, thick, guys=near < 60.0)
        return
    if roof == "shed":
        if r.random() < 0.3:
            k.aerial(kit, W * 0.3, D / 2 - 0.4, H, e["rot"], r, thick, guys=False, tall=0.8)
        return
    zr = top - 0.45
    if st >= 4:
        hx = r.choice((-1, 1)) * (W / 2 - 1.9)
        k.lift_hut(mb, hx, D / 2 - 2.0, zr, sm, r)
        k.water_tank(mb, kit, -hx * 0.55, r.uniform(-0.1, 0.2) * D, zr, r, far=near > 40.0)
        k.aerial(kit, hx + 0.7, D / 2 - 1.0, zr + 2.7, e["rot"], r, thick, guys=near < 60.0)
    elif st == 3 and r.random() < 0.5:
        k.water_tank(mb, kit, r.uniform(-0.2, 0.2) * W, r.uniform(0.0, 0.2) * D, zr, r, far=near > 40.0)
    elif r.random() < 0.35:
        k.aerial(kit, r.uniform(-0.35, 0.35) * W, r.uniform(-0.2, 0.35) * D, zr, e["rot"], r, thick, guys=near < 40.0)
    if (st >= 3 and r.random() < 0.5) or r.random() < 0.10:
        k.railing(kit, W, D, top + 0.05, thick=thick * 1.3, pitch=2.2 if near < 40.0 else 4.6)
    if r.random() < 0.55:
        for q in range(r.choice((1, 2, 3))):
            k.ac_box(mb, -W * 0.3 + q * 1.1, -D / 2 + 0.75, zr + 0.35)
    if e["mast"]:
        k.phone_mast(kit, mb, -W * 0.22, -D * 0.2, zr)


def roof_kit(mb, b):
    """ST-11 on the core buildings: tank, lift hut, railing and aerial on flat roofs of offices, flats and shops of 3 and more storeys."""
    if b.get("roof") != "flat" or b["type"] not in ("C", "E", "F") or CTX.kit is None or b["id"] in ("b_p2_clinic", "b_p3_store") or b.get("scaffolding"):
        return
    k = backdrop_kit; kit = CTX.kit
    r = random.Random(seed_of(b["id"], b["variant"], "v5 roof"))
    W, D = b["size"]; H = float(b["height"]); st = int(b["storeys"])
    zr = H - 0.55
    x0, x1, y0, y1 = -W / 2 + 0.9, W / 2 - 0.9, -D / 2 + (2.2 if b["type"] == "E" else 0.9), D / 2 - (2.2 if b["type"] == "E" else 0.9)
    if b["type"] == "E":
        x0, x1 = x0 + 2.6, x1 - 2.6
    rot = CTX.xf[0]
    if st >= 4 and x1 - x0 > 5.0:
        hx = r.choice((x0 + 1.3, x1 - 1.3))
        k.lift_hut(mb, hx, (y0 + y1) / 2 + 0.3, zr, wall_mat_of(b), r)
        k.water_tank(mb, kit, x0 + x1 - hx, (y0 + y1) / 2, zr, r)
    elif st >= 3 and r.random() < 0.7 and x1 - x0 > 2.0 and y1 - y0 > 2.0:
        k.water_tank(mb, kit, r.uniform(x0 + 0.9, x1 - 0.9), max(y0 + 0.9, min(y1 - 0.9, 0.3)), zr, r)
    if r.random() < 0.65:
        k.aerial(kit, r.choice((x0, x1)), y1 - 0.3, zr, rot, r, 0.025, guys=True, tall=1.25)
    if b["type"] != "E" and st >= 2 and r.random() < (0.7 if st >= 3 else 0.3) and "roof" not in SIGNS["by_building"].get(b["id"], {}):
        k.railing(kit, W, D, H + 0.04, inset=0.5, thick=0.035, pitch=1.6)
    if r.random() < 0.6:
        for q in range(r.choice((1, 2))):
            k.ac_box(mb, x0 + 0.3 + q * 1.1, y0 + 0.2, zr)


MARKS = {}
# ST-13: blank side walls that the walk routes, the scooter ports and the crossings look at (found by free sight, scratch list in V5_result.md):
# building -> (side: 1 right, 2 back, 3 left; large mark, small parts)
WALL_MARKS = {
    "b_origin_white_office": (3, "sign_parking", ("downpipe", "vents", "cable")),
    "b_r122s_14": (1, "sign_daily", ("downpipe", "meter")),
    "b_rrd_03": (1, "patch_long", ("downpipe", "vents", "crack")),
    "b_west_pharmacy3": (1, "sign_rent", ("downpipe", "vents", "cable", "joints")),
    "b_u2_c_034": (2, "patch_pale", ("vents", "cable", "streaks")),
    "b_mound_boxhouse": (1, None, ("downpipe", "vents", "cable", "streaks", "ivy_low")),      # 1.5 m beside the way up to the shrine: 8.5 m of plain ribbed steel (FR-712)
    "b_rrd_00": (3, "ivy", ("downpipe", "vents", "joints")),
    "b_p2nw_06": (3, "sign_miso", ("downpipe", "crack")),
    "b_rrd_02": (3, None, ("vents", "cable", "downpipe")),
    "b_p2nw_02": (2, None, ("cable", "rust", "vents")),
    "b_r122s_12": (3, "patch_grey", ("crack", "vents")),
    "b_mlse_00": (2, None, ("cable", "downpipe")),
    "b_origin_cream3": (1, "patch_long", ("downpipe", "vents", "joints", "crack")),
    "b_origin_garage": (3, None, ("downpipe", "cable")),
    "b_p2se2_00": (1, None, ("vents", "cable")),
}
MARK_SIZE = {"sign_parking": (3.0, 2.0), "sign_daily": (3.0, 2.0), "sign_rent": (3.0, 2.0), "sign_miso": (3.0, 2.0), "patch_grey": (2.0, 2.0), "patch_pale": (2.0, 2.0),
             "patch_long": (3.2, 1.05), "ivy": (4.2, 4.2), "crack": (1.0, 2.0), "rust_drip": (0.5, 1.25), "soot_drip": (0.42, 0.85), "lime_drip": (0.5, 1.0)}


def mark(F, name, a, z0, w, h, d=0.010, flip=False):
    u0, v0, u1, v1 = MARKS[name]
    if flip:
        u0, u1 = u1, u0
    frect(CTX.dec, F, a - w / 2, a + w / 2, z0, z0 + h, d, "IW_Bldg_WallMarks", rect_uv((u0, v0, u1, v1)))


def hung_on(F):
    """Boxes (a0, a1, z0, z1) of the small parts already fixed to facade F."""
    out = []
    m = CTX.det
    for f in (m.F if m else ()):
        q = [sub(m.V[i], F.o) for i in f]
        d = [dot(p, F.n) for p in q]
        if min(d) > -0.02 and max(d) < 0.7:
            a = [dot(p, F.r) for p in q]; z = [p[2] for p in q]
            if max(a) > 0 and min(a) < F.L:
                out.append((min(a), max(a), min(z), max(z)))
    return out


def side_wall_marks(mb, b):
    """ST-13 (graphics loop r1): one large thing and some small ones on a blank side wall. Decals lie 10 mm off the wall, solid parts stand
    out 0.15 m at most below 2.2 m (check_clearance) and carry no collider."""
    if b["id"] not in WALL_MARKS or CTX.dec is None or CTX.det is None:
        return
    side, large, small = WALL_MARKS[b["id"]]
    W, D = b["size"]
    F = rect_facades(-W / 2, W / 2, -D / 2, D / 2)[side]
    r = random.Random(seed_of(b["id"], b["variant"], "v5 wall"))
    dm = CTX.det
    fl_top = float(b["height"]) - (0.7 if b["roof"] in ("flat", "shed") else 2.4)
    hs = holes_on(mb, F)
    occ = hung_on(F)

    def clear(a0, a1, z0, z1, solid):
        lst = hs + (occ if solid else [])
        return a0 > 0.12 and a1 < F.L - 0.12 and not any(h[0] < a1 + 0.05 and h[1] > a0 - 0.05 and h[2] < z1 + 0.03 and h[3] > z0 - 0.03 for h in lst)

    def place(w, h, zs, solid=False, near=None):
        """Free place nearest to `near` (share of the wall length), else None."""
        cand = sorted((abs(F.L * (i + 0.5) / 40 - F.L * (0.5 if near is None else near)), F.L * (i + 0.5) / 40) for i in range(40))
        for z in zs:
            for _, a in cand:
                if clear(a - w / 2, a + w / 2, z, z + h, solid):
                    return a, z
        return None
    done = []
    if large:
        w, h = MARK_SIZE[large]
        for f in (1.0, 0.85, 0.7, 0.55, 0.45):
            zs = [0.0] if large == "ivy" else [z for z in (1.6, 1.9, 2.2, 1.3, 2.6, 3.0, 3.6, 4.2, 5.0, 6.0) if z + h * f < fl_top]
            hit = place(w * f, h * f, zs, near=r.uniform(0.35, 0.6))
            if hit is None and large == "ivy":
                hit = (F.L * 0.72, 0.0)                # ivy may grow over an opening's edge only beside it: take the back third
            if hit:
                mark(F, large, hit[0], hit[1], w * f, h * f, flip=(large in ("ivy", "patch_long") and r.random() < 0.5))
                done.append(f"{large} x{f}")
                if large.startswith("sign"):
                    occ.append((hit[0] - w * f / 2, hit[0] + w * f / 2, hit[1], hit[1] + h * f))      # no pipe or cable across the lettering
                backdrop_kit.count("wall marks")
                break
    for part in small:
        if part == "downpipe":
            for a in ((0.2, F.L - 0.2) if r.random() < 0.5 else (F.L - 0.2, 0.2)):
                if clear(a - 0.06, a + 0.06, 0.1, fl_top - 0.2, True):
                    drain_pipe(dm, F, a, fl_top)
                    for zz in (1.7, 3.0, 4.3, 5.6, 6.9):
                        if zz < fl_top - 0.5:
                            fbox(dm, F, a - 0.035, a + 0.035, zz, zz + 0.03, 0.0, 0.10, "IW_Bldg_PipeGrey")
                    mark(F, "rust_drip", a, 0.05, 0.5, 1.2, d=0.017)
                    done.append(part)
                    break
        elif part == "vents":
            n = 0
            for t, z in ((0.22, 2.35), (0.30, 2.35), (0.8, 5.05)):
                z = min(z, fl_top - 0.5)
                hit = place(0.3, 0.3, [z, z + 0.3, z - 0.15], solid=True, near=t)
                if hit and n < 3:
                    vent_hood(mb, F, hit[0], hit[1])
                    mark(F, "soot_drip", hit[0] + 0.01, hit[1] - 0.80, 0.36, 0.82, d=0.019 + 0.002 * n)
                    occ.append((hit[0] - 0.2, hit[0] + 0.2, hit[1] - 0.1, hit[1] + 0.3)); n += 1
            done.append(f"vents {n}")
        elif part == "meter":
            hit = place(0.35, 1.2, [1.5], solid=True, near=0.12)
            if hit:
                elec_meter(mb, F, hit[0], 1.55); occ.append((hit[0] - 0.2, hit[0] + 0.2, 1.5, 2.7)); done.append(part)
        elif part == "cable":
            z = min(2.75, fl_top - 0.6)
            for zz in (z, z + 0.18, z + 0.4, z + 0.8, z + 1.2, z + 1.6, z + 2.0, z + 2.4, z + 2.8, z + 3.4):
                a0, a1 = 0.35, F.L - 0.35
                if zz < fl_top - 0.2 and clear(a0, a1, zz - 0.03, zz + 0.03, True):
                    tube(dm, [F.P(a0, fl_top - 0.1, 0.03), F.P(a0, zz, 0.03), F.P(a1, zz, 0.03)], 0.014, "IW_Bldg_PipeGrey", sides=5)
                    tube(dm, [F.P(a0, zz - 0.05, 0.03), F.P(a1 - 0.6, zz - 0.05, 0.03), F.P(a1 - 0.6, max(zz - 1.1, 0.9), 0.03)], 0.010, "IW_Bldg_SteelDark", sides=4)
                    q = 0.8
                    while q < a1:
                        fbox(dm, F, q - 0.012, q + 0.012, zz - 0.075, zz + 0.03, 0.0, 0.05, "IW_Bldg_SteelGrey"); q += 1.0
                    fbox(dm, F, a1 - 0.7, a1 - 0.5, max(zz - 1.4, 0.6), max(zz - 1.1, 0.9), 0.0, 0.09, "IW_Bldg_SteelGrey")
                    occ.append((a0, a1, zz - 0.1, zz + 0.05)); done.append(part)
                    break
        elif part == "joints":
            n = max(1, int(F.L // 3.0))
            for i in range(1, n + 1):
                a = F.L * i / (n + 1)
                zs = sorted([(h[2], h[3]) for h in hs if h[0] < a + 0.03 and h[1] > a - 0.03])
                z = 0.12
                for h0, h1 in zs + [(fl_top + 0.1, 0)]:
                    if h0 - z > 0.3:
                        frect(dm, F, a - 0.006, a + 0.006, z, h0 - 0.02, 0.004, "IW_Bldg_BlockMortar")
                    z = max(z, h1 + 0.02)
            done.append(part)
        elif part == "crack":
            hit = place(0.8, 1.6, [2.4, 3.2, 1.0, 0.4], near=r.choice((0.15, 0.85)))
            if hit:
                mark(F, "crack", hit[0], hit[1], 0.8, 1.6, d=0.0145, flip=r.random() < 0.5); done.append(part)
        elif part == "streaks":                                   # what rain washes off the edge of a flat roof, and rust under the window sills
            n = int(F.L / 1.1)
            dark = wall_mat_of(b) == "IW_Bldg_Galvalume"               # lime shows on dark steel, soot on a pale wall
            for i in range(n):
                w, h = r.uniform(0.35, 0.9), r.uniform(0.9, 2.6) * (1.6 if dark else 1.0)
                a = F.L * (i + r.uniform(0.2, 0.8)) / n
                z = fl_top + 0.65 - h                                 # up to the lip of the coping
                if clear(a - w / 2, a + w / 2, z, z + h, False):
                    mark(F, r.choice(("lime_drip", "lime_drip", "soot_drip") if dark else ("soot_drip", "soot_drip", "lime_drip")), a, z, w, h, d=0.027 + 0.001 * (i % 2), flip=r.random() < 0.5)
            for h in hs[:4]:
                if h[2] > 1.2:
                    mark(F, "rust_drip", h[r.randrange(2)] + 0.02, h[2] - 0.92, 0.3, 0.9, d=0.0295)
            done.append(part)
        elif part == "ivy_low":                                   # young ivy at the foot of the wall, as high as the window sills
            for t in (0.12, 0.42, 0.58, 0.88):
                f = r.uniform(0.27, 0.36)
                hit = place(4.2 * f, 4.2 * f, [-0.04], near=t)
                if hit and abs(hit[0] - F.L * t) < 0.8:
                    mark(F, "ivy", hit[0], hit[1], 4.2 * f, 4.2 * f, d=0.010 + 0.003 * (t in (0.42, 0.88)), flip=r.random() < 0.5)
            done.append(part)
        elif part == "rust":
            for h in hs[:3]:
                if h[2] > 1.4:
                    mark(F, "rust_drip", h[0] + 0.15, h[2] - 1.0, 0.4, 0.98, d=0.026)
            done.append(part)
    backdrop_kit.count("side walls")
    wlib.log("side wall", b["id"], ", ".join(done))


ROOMS = {}      # ST-9: building id -> (rooms, panes)
RIMS = {}       # r3: building id -> window rims near the walk routes
BUILDERS = {"A": build_house, "B": build_box_house, "C": build_shop_house, "D": build_machiya, "E": build_apartment,
            "F": build_office, "G": build_civic, "canopy": build_canopy, "bell_tower": build_bell_tower,
            "I_station": build_station, "H": build_tower, "J": build_workshop}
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


entrances.bind(globals())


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
    with open(GOODS_INDEX, encoding="utf-8") as f:
        GOODS.update(json.load(f))
    with open(STORE_INDEX, encoding="utf-8") as f:
        STORE_GOODS.update(json.load(f))
    with open(MARKS_INDEX, encoding="utf-8") as f:
        MARKS.update(json.load(f))
    write_parts()
    PREVIEW.update(material_preview_colors())
    wlib.reset_scene()
    L = wlib.load_layout()
    LAYOUT_WALLS.extend(L.get("walls", []))
    CTX.poles = [(p["pos"][0], p["pos"][1], float(p.get("height", 12.0))) for p in L.get("poles", [])]
    CTX.cars = [(p["id"], p["kit"], p["pos"][0], p["pos"][2], float(p.get("facing", 0.0))) for p in L.get("props", [])
                if p["kit"] in CAR_DIMS]
    CTX.lanes = [([tuple(p[:2]) for p in r["polyline"]], r["width"] / 2) for r in L["roads"] if r["kind"] == "lane" and r.get("zone") == "core"]
    load_props(L)
    window_rims.set_routes(L["walk_route"], L["walk_route_2"])
    PLAN.update(backdrop_kit.plan(L))
    chunks = {}
    core_tris = 0
    for b in L["buildings"]:
        if b["type"] == "cafe":
            continue                      # Phase C café (b_cafe_yotaka): built by Tools/world/cafe/cafe_build.py (Cafe_* chunks)
        rng = random.Random(seed_of(b["id"], b["variant"]))
        W, D = b["size"]
        if b.get("front") and b["front"].get("wall") in ("block", "block_fence") and layout_front_has_wall(b, W, D):
            b["_skip_front"] = True
        mb = MB()
        core = b["zone"] == "core" or b["type"] in BUILDERS and b["type"] in LANDMARKS | {"G", "canopy"}
        CTX.urng = random.Random(seed_of(b["id"], b["variant"], "u1"))
        det = MB() if core else None
        dec = MB() if core else None
        CTX.det, CTX.walls, CTX.dec = det, ([] if core else None), dec
        CTX.xf = (math.radians(180 - b["facing"]), b["center"][0], b["center"][1])
        CTX.home = tuple(b["center"])
        CTX.bid, CTX.rooms, CTX.panes = b["id"], ([] if core else None), ([] if core else None)
        CTX.kit = MB()
        CTX.rims = window_rims.Rims() if core else None
        if core:
            begin_fill(b)
            fn = BUILDERS.get(b["type"], build_house)
            fn(mb, b, rng)
            side_wall_marks(mb, b)
            roof_kit(mb, b)
            flush_walls()
            end_fill()
        else:
            build_backdrop(mb, b, rng)
        if CTX.rims is not None:
            RIMS[b["id"]] = CTX.rims.seen(*CTX.xf)
        CTX.rims = None
        CTX.det, CTX.walls, CTX.dec, CTX.xf = None, None, None, None
        if CTX.rooms:
            ROOMS[b["id"]] = (CTX.rooms, CTX.panes)
        CTX.rooms = CTX.panes = None
        ch = chunk_of(b)
        if CTX.kit.F:
            KITS[b["id"]] = CTX.kit
        CTX.kit = None
        chunks.setdefault(ch, []).append((b, mb, core, det, dec))
    os.makedirs(wlib.WORLD_DIR, exist_ok=True)
    # U2: the back-land infill makes core chunks grow; a chunk over CHUNK_SPLIT tris is split west -> east into <chunk>,
    # <chunk>_2, ... (Unity loads every FBX of Art/World; split parts no longer written are deleted below)
    for ch in sorted(list(chunks)):
        est = sum(m.tris() + (d.tris() if d else 0) + (e.tris() if e else 0) for _, m, _, d, e in chunks[ch])
        if est > CHUNK_SPLIT:
            k = int(math.ceil(est / (CHUNK_SPLIT * 0.9)))
            items = sorted(chunks.pop(ch), key=lambda it: it[0]["center"][0])
            acc, part, groups = 0, [], []
            for it in items:
                t_ = it[1].tris() + (it[3].tris() if it[3] else 0) + (it[4].tris() if it[4] else 0)
                if part and acc + t_ > est / k * 1.02 and len(groups) < k - 1:
                    groups.append(part); part, acc = [], 0
                part.append(it); acc += t_
            groups.append(part)
            for i, g in enumerate(groups):
                chunks[ch if i == 0 else f"{ch}_{i + 1}"] = g
            wlib.log(f"{ch}: ~{est} tris, split into {len(groups)} chunks")
    import re
    for fn_ in os.listdir(wlib.WORLD_DIR):   # stale split parts of an earlier run
        m_ = re.match(r"(Bldg_[A-Za-z0-9]+(?:_[A-Za-z0-9]+)*)_(\d+)\.fbx(\.meta)?$", fn_)
        if m_ and "--no-export" not in args and f"{m_.group(1)}_{m_.group(2)}" not in chunks:
            os.remove(os.path.join(wlib.WORLD_DIR, fn_))
            wlib.log("removed stale split chunk", fn_)
    col = bpy.context.scene.collection
    report = {}
    all_objs = {}
    for ch in sorted(chunks):
        objs = []
        merged = MB()
        decals = MB()
        kits = MB()
        for b, mb, core, det, dec in chunks[ch]:
            rot = math.radians(180 - b["facing"])
            x, z = b["center"]
            if b["id"] in KITS:
                kits.append(KITS[b["id"]], rot=rot, off=(x, z, 0.0))
            if core:
                part = MB()
                part.append(mb, rot=rot)
                objs.append(part.to_object(b["id"], location=(x, z, 0.0), collection=col))
                if det is not None and det.F:   # U1: small parts without collider (IwWorldConfig.NoColliderTokens "detail")
                    dpart = MB()
                    dpart.append(det, rot=rot)
                    objs.append(dpart.to_object(b["id"] + "_detail", location=(x, z, 0.0), collection=col))
                if b["id"] in ROOMS:   # ST-9: "_pane" (collider in the glass plane, never an occluder) and "_shop_detail" (no collider)
                    rooms, panes = ROOMS[b["id"]]
                    pp = MB()
                    for q in panes:
                        pp.append(q, rot=rot)
                    objs.append(pp.to_object(b["id"] + "_pane", location=(x, z, 0.0), collection=col))
                    objs.append(room_object(b["id"] + "_shop_detail", rooms, rot, (x, z, 0.0), col))
                    wlib.log("shop room", b["id"], sum(r.tris() for _, _, r in rooms), "tris")
                if dec is not None and dec.F:
                    decals.append(dec, rot=rot, off=(x, z, 0.0))
            else:
                merged.append(mb, rot=rot, off=(x, z, 0.0))
        if merged.F:
            objs.append(merged.to_object(ch + "_Merged", collection=col))
        if kits.F:     # ST-10 / ST-11: thin roof and balcony parts, one object per chunk (no collider "detail", no shadow: IwWorldBuilder.Fronts.cs)
            objs.append(kits.to_object(ch + "_roofkit_detail", collection=col))
            wlib.log(f"{ch}: roof kit {kits.tris()} tris")
        if decals.F:   # U1 round 2: transparent contact shadows / oil stains, one object per chunk (no collider, "decal")
            objs.append(decals.to_object(ch + "_decal", collection=col))
        rims = [p for b, *_ in chunks[ch] for p in RIMS.get(b["id"], [])]
        if rims:       # r3: light of the lit windows on the wall round them ("_decal": no collider, no shadow; IwWorldBuilder.Fronts.cs: no lightmap)
            objs.append(window_rims.to_object(bpy, ch + "_glow_decal", rims, get_bmat, col))
            wlib.log(f"{ch}: window rims {2 * len(rims)} tris")
        tris = wlib.tri_count(objs)
        report[ch] = {"objects": len(objs), "buildings": len(chunks[ch]), "tris": tris}
        all_objs[ch] = objs
        assert tris < 300000, (ch, tris)   # U1 budget (PLAN.md, DECISIONS U1-1)
        if "--no-export" not in args:
            wlib.export_fbx(os.path.join(wlib.WORLD_DIR, ch + ".fbx"), objs)
        wlib.log(f"{ch}: {len(chunks[ch])} buildings, {len(objs)} objects, {tris} tris")
    total = sum(r["tris"] for r in report.values())
    used = sorted({m.name for o in bpy.data.objects if o.type == "MESH" for m in o.data.materials})
    # a used material's <name>_Night state (IwNightEmissives swap, 2026-12-09) is listed too, though no mesh carries it
    keep = set(used) | set(KEEP) | {k for k in MATERIALS if k.endswith("_Night") and k[:-len("_Night")] in used}
    out = {k: {kk: vv for kk, vv in v.items() if kk != "note" or vv} for k, v in MATERIALS.items() if k in keep}
    os.makedirs(os.path.dirname(MAT_JSON), exist_ok=True)
    with open(MAT_JSON, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, sort_keys=True, ensure_ascii=False)
        f.write("\n")
    with open("/tmp/buildings_report.json", "w") as f:
        json.dump({"chunks": report, "total_tris": total, "materials": len(out), "windows": STATS, "yard": YARD, "fill": FILL}, f, indent=1,
                  sort_keys=True)
    wlib.log(f"total {total} tris in {len(report)} chunks, {len(out)} materials, windows {STATS}, {time.time() - t0:.1f} s")
    wlib.log("front yards (U1 round 2): " + ", ".join(f"{k} {round(v, 1)}" for k, v in YARD.items()))
    wlib.log("outline (ST-10, ST-11, ST-13): " + ", ".join(f"{k} {v}" for k, v in sorted(backdrop_kit.STATS.items())))
    wlib.log("entrances (P3): " + ", ".join(f"{k} {v}" for k, v in entrances.STAT.items()))
    wlib.log("window rims (r3): " + ", ".join(f"{k} {v}" for k, v in window_rims.STATS.items()) + f", {sum(len(v) for v in RIMS.values()) * 2} tris near the walk routes")
    wlib.log("fill (U2): " + ", ".join(f"{k} {v}" for k, v in FILL.items()))
    if "--preview" in args:
        import buildings_preview
        buildings_preview.render_all(L, only=[a.split("=", 1)[1] for a in args if a.startswith("--view=")], materials=MATERIALS)


if __name__ == "__main__":
    main()
