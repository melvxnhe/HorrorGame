"""cafe_materials.py - the material registry of よたか珈琲店 (WORLD.md "Materials"; CD§5, CD§6). Owner: café modeller.
Written to Tools/world/materials/cafe.json by cafe_build.py (only the names a mesh uses, plus their _Night states).

Colours are sRGB 0-1 (Gamma project). UVs are metric (1 UV = 1 m) unless the entry says otherwise, so tiling = 1 / (metres one
texture covers). Emission above about 0.5 blooms (WORLD.md). Night handling (IwNightEmissives / GameAssembler.Cafe):
  - "<Name>" lit, "<Name>_Night" listed with no emission: lit in the evening and day scenes, dark at night (signs, guest-area
    fixtures, menu boards, showcase, the lit upper window). Same mechanism as buildings' *Eve materials.
  - always lit: fridge / standby LEDs (no _Night entry); exit signs, at night weaker, because the night look turns everything up by 2.0 instead of 1.3 (FR-643);
  - "<Name>_Late": the lit state with a weaker emission for the night scene while the shop is open (Game.CafeHours, FR-260).
  - switch fixtures (bar strip, kitchen and staff panels) are lit in every scene; LightSwitch turns them off at run time.
Look Lab ambientCG textures (CC0, credited) are referenced by path: PaintedPlaster017, Metal009.
"""
import math
import cafe_common as C
from cafe_place import LATE

TX = "Assets/Iwatsuki/Art/Textures"
LL = "Assets/LookLab/Art/Textures"


def T(name, kind="Color"):
    return "%s/Cafe_%s/Cafe_%s_%s.png" % (TX, name, name, kind)


PLASTER = LL + "/PaintedPlaster017/PaintedPlaster017_2K-JPG_Color.jpg"
PLASTER_N = LL + "/PaintedPlaster017/PaintedPlaster017_2K-JPG_NormalGL.jpg"
METAL = LL + "/Metal009/Metal009_1K-JPG_Color.jpg"
METAL_N = LL + "/Metal009/Metal009_1K-JPG_NormalGL.jpg"
PAINT, PAINT_N, BRUSH, BRUSH_N = T("WallPaint"), T("WallPaint", "Normal"), T("Brushed"), T("Brushed", "Normal")
P25 = (1 / 1.84, 1 / 1.84)                                              # Cafe_WallPaint: two widths of wallcloth, 1.84 m
MARKS_TX = TX + "/Bldg_WallMarks/Bldg_WallMarks_Color.png"          # made by textures/shop_textures.py

MATERIALS = {}

K2700 = (1.0, 0.78, 0.55)
K2400 = (1.0, 0.66, 0.40)
K3000 = (1.0, 0.82, 0.63)
K3500 = (1.0, 0.87, 0.74)
K5000 = (1.0, 0.96, 0.92)


# The guest room as a box in the world, for the mirrored room in the shader IW/Interior (cafe_common frame: x 0.2-11.8, y 0.12-10.54, z 0-3.3).
_CX, _CZ = C.to_world(6.0, 5.33)
ROOM = {"_RoomCentre": [round(_CX, 3), round(C.FFL + 1.65, 3), round(_CZ, 3)], "_RoomHalf": [5.8, 1.65, 5.21],
        "_RoomAxis": [round(math.cos(math.radians(C.FACING)), 6), round(math.sin(math.radians(C.FACING)), 6)]}


# The wear of all floors is one picture over the plan of the ground floor (Cafe_FloorWear, 12 x 14 m; textures/cafe_shell.py): the lanes from the door to the
# till, the tables and the toilets, and the trodden places behind the bar. [corner in the world x, z, 1 / width, 1 / depth]
WEAR = {"_WearMap": T("FloorWear"), "_WearRect": [round(C.FRONT_NE[0], 4), round(C.FRONT_NE[1], 4), round(1 / C.WIDTH, 6), round(1 / C.DEPTH, 6)]}


def M(name, color, albedo=None, normal=None, smooth=0.1, metal=0.0, emission=None, emissionTex=None, tiling=(1, 1),
      cutout=False, night=False, surface=None, night_off=False, note="", own=True, bump=1.0, spec=1.0, mirror=1.0, full=0.25, sheen=0.0,
      sheen_col=None, transparent=None, night_em=None, night_col=None, late=False, lamps=None, gloss=None, wear=None):
    """own: the shader IW/Interior (highlights of baked lamps, the room mirrored, velvet, vertex colours; graphics loop r1, FR-211); outside faces,
    clear glass and cutouts stay on Standard. lamps: how strongly the lamps of the room stand in it (IwRoomLamps.cginc, FR-350; polished things from
    smoothness 0.45 on unless told otherwise). gloss: (how much, middle): the smoothness follows the brightness of the albedo texture, so joints and
    scratches are dull and a wiped tile shines more than its neighbour. wear: (dirt, dull, paler) how strongly the wear map of the floors shows. night_em: a weaker emission for the night state instead of none."""
    d = {"color": [round(c, 4) for c in color], "albedo": albedo, "normal": normal, "smoothness": smooth, "metallic": metal,
         "emission": [round(c, 4) for c in emission] if emission else None, "emissionTex": emissionTex,
         "tiling": [round(t, 6) for t in tiling], "cutout": cutout, "night_only_emission": night}
    if surface:
        d["surface"] = surface
    if note:
        d["note"] = note
    if bump != 1.0:
        d["bumpScale"] = bump
    if transparent is not None:
        d["transparent"] = transparent
    elif own and not cutout:
        d["shader"] = "IW/Interior"
        d["props"] = {"_BakedSpec": spec, "_Mirror": mirror, "_MirrorFullAt": full, **ROOM}
        if lamps is None:
            lamps = 1.0 if smooth >= 0.45 and not emission else 0.0
        if lamps:
            d["props"]["_Lamps"] = lamps; d["props"]["_BakedSpec"] = round(spec * 0.6, 3); d["keywords"] = ["_LAMPS"]      # the soft highlight stays for what the table leaves out
        if gloss:
            d["props"]["_GlossVary"], d["props"]["_GlossMiddle"] = gloss
        if sheen:
            d["props"]["_Sheen"] = sheen; d["props"]["_SheenColor"] = list(sheen_col or (1, 1, 1))
            d["keywords"] = ["_SHEEN"]
        if wear:
            d["props"].update(WEAR); d["props"]["_WearHow"] = [*wear, 0.0]; d["keywords"] = d.get("keywords", []) + ["_WEAR"]
    MATERIALS[name] = d
    if night_off:      # dark state for the night scene, swapped in by IwNightEmissives (chunks) / GameAssembler.Cafe (kit)
        dn = dict(d); dn["emission"] = [round(c, 4) for c in night_em] if night_em else None; dn["emissionTex"] = None
        if night_col:
            dn["color"] = list(night_col)
        dn["note"] = "night state of %s (%s)" % (name, "standby" if night_em else "dark")
        MATERIALS[name + "_Night"] = dn
    if emission and (night_off or late):      # lit in the night scene as well while the shop is open (FR-260): weaker, the night look has more gain
        dl = dict(d); dl["emission"] = [round(c * LATE, 4) for c in emission]
        dl["note"] = "%s in the night scene, shop open until 22:00" % name
        MATERIALS[name + "_Late"] = dl


# floors (surface = footsteps, S§5.2)
M("IW_Cafe_TileGrey", (1, 1, 1), T("TileGrey"), T("TileGrey", "Normal"), 0.78, tiling=(1 / 2.4, 1 / 2.4), surface="Paving", mirror=1.1, gloss=(0.8, 0.73), lamps=0.7, wear=(0.75, 0.55, 0.0),
  note="600 mm porcelain tile, front half (CD§5); half gloss, lamps stand in it (IN-2), a third weaker and with half the difference from tile to tile since FR-722")
M("IW_Cafe_Checker", (1, 1, 1), T("Checker"), T("Checker", "Normal"), 0.42, tiling=(1 / 1.2, 1 / 1.2), surface="Paving", wear=(0.85, 0.7, 0.06), note="風除室 checker")
M("IW_Cafe_AntiSlip", (1, 1, 1), T("AntiSlip"), T("AntiSlip", "Normal"), 0.3, tiling=(1 / 1.2, 1 / 1.2), surface="Paving", mirror=0.5, bump=0.8, wear=(0.8, 0.4, 0.10), note="bar, kitchen, toilets")
M("IW_Cafe_PlankDark", (1.40, 1.45, 1.45), T("PlankDark"), T("PlankDark", "Normal"), 0.68, tiling=(0.5, 0.5), surface="Wood", mirror=1.1, gloss=(1.0, 0.143), wear=(0.55, 0.85, 0.55),
  note="dark stained oak boards, waxed, back half; the lanes are dull and the stain is walked off them")
M("IW_Cafe_Carpet", (1, 1, 1), T("Carpet"), T("Carpet", "Normal"), 0.02, surface="Carpet", wear=(0.7, 0.0, 0.12), note="deep red worn carpet under the booths")
M("IW_Cafe_Coir", (1, 1, 1), T("Coir"), T("Coir", "Normal"), 0.02, surface="Carpet")
M("IW_Cafe_SlabConcrete", (0.62, 0.62, 0.60), PLASTER, PLASTER_N, 0.05, tiling=(0.5, 0.5), surface="Paving", own=False, bump=0.4, note="side passage / yard slab")
# walls, ceilings
M("IW_Cafe_PaintWhite", (0.93, 0.91, 0.87), PAINT, PAINT_N, 0.12, tiling=P25, bump=0.5, mirror=0.3, note="warm white emulsion, front half (IN-9)")
M("IW_Cafe_PlasterCream", (0.90, 0.80, 0.62), T("Plaster"), T("Plaster", "Normal"), 0.12, tiling=(1 / 1.6, 1 / 1.6), bump=0.65, mirror=0.3, note="cream plaster drawn with the trowel, 45 years of smoke and lamp light, back half")
M("IW_Cafe_CeilingSpray", (0.94, 0.83, 0.64), T("Spray"), T("Spray", "Normal"), 0.02, tiling=(1 / 0.64, 1 / 0.64), bump=0.9, mirror=0.1, note="sprayed grain between the beams of the back half, browned by smoke")
M("IW_Cafe_CeilingCharcoal", (0.27, 0.255, 0.24), PAINT, PAINT_N, 0.12, tiling=P25, bump=0.35, mirror=0.2, note="steel deck of the front half, sprayed charcoal; bright edges and the dust on its flanges are vertex colours")
M("IW_Cafe_CeilingWhite", (0.90, 0.90, 0.87), T("CeilBoard"), T("CeilBoard", "Normal"), 0.05, tiling=(1 / 1.82, 1 / 1.82), bump=0.8, mirror=0.2, note="gypsum boards with worm tracks, 455 x 910 mm, service rooms")
M("IW_Cafe_KitchenPanel", (0.90, 0.91, 0.90), PAINT, PAINT_N, 0.45, tiling=P25, bump=0.12, mirror=0.5, note="white panel walls, kitchen")
M("IW_Cafe_WhiteTile", (0.96, 0.96, 0.95), T("WhiteTile"), T("WhiteTile", "Normal"), 0.84, tiling=(2.0, 2.0), mirror=0.9, gloss=(1.4, 0.93), note="100 mm wall tiles of the kitchen (FR-352)")
M("IW_Cafe_Dado", (1, 1, 1), T("Dado"), T("Dado", "Normal"), 0.42, tiling=(0.5, 1 / 1.1), bump=0.7, mirror=0.4, note="washable grey-green paint up to 1.1 m in the rooms the guests do not see (IN-9)")
M("IW_Cafe_ToiletTile", (1, 1, 1), T("TileGrey"), T("TileGrey", "Normal"), 0.5, tiling=(1 / 1.2, 1 / 1.2))
M("IW_Cafe_Walnut", (1.25, 1.2, 1.15), T("Walnut"), T("Walnut", "Normal"), 0.5, tiling=(1.0, 1 / 1.1), spec=1.3, gloss=(0.8, 0.154), note="walnut wainscot, polished: the veneer; its rails and mouldings are geometry (cafe_shell.wainscot)")
M("IW_Cafe_WalnutPlain", (1.36, 1.32, 1.27), T("WalnutPlain"), None, 0.5, spec=1.3, note="dark-stained beams, frames, booth frames")
M("IW_Cafe_OakLight", (1, 1, 1), T("OakLight"), None, 0.42, note="light oak tops")
M("IW_Cafe_Slats", (1, 1, 1), T("Slats"), T("Slats", "Normal"), 0.35, note="light-oak slat feature wall / bar front")
M("IW_Cafe_BrickTile", (1.36, 1.30, 1.24), T("BrickTile"), T("BrickTile", "Normal"), 0.55, gloss=(1.1, 0.309), lamps=0.6, note="glazed brick tiles behind the siphons")
M("IW_Cafe_ExtPlaster", (0.88, 0.83, 0.72), PLASTER, PLASTER_N, 0.05, tiling=(0.5, 0.5), own=False, bump=0.35, note="exterior cream plaster")
M("IW_Cafe_ExtMosaic", (1, 1, 1), T("Mosaic"), T("Mosaic", "Normal"), 0.45, tiling=(1 / 0.6, 1 / 0.6),
  own=False, note="upper floors: 1979 ivory 45 x 95 mm 二丁掛 tile, own texture Cafe_Mosaic (albedo mean 0.83), 0.6 m repeat (review F2)")
M("IW_Cafe_FasciaCharcoal", (0.16, 0.16, 0.17), None, None, 0.3, own=False)
M("IW_Cafe_Awning", (1, 1, 1), T("Awning"), None, 0.05, own=False, tiling=(1 / 1.2, 1.0), note="deep-brown canvas, its slope sun-bleached; u in metres, v 0 at the edge to 1 at the wall")
M("IW_Cafe_RoofConcrete", (0.55, 0.55, 0.53), PLASTER, PLASTER_N, 0.05, tiling=(0.25, 0.25), own=False, bump=0.4)
M("IW_Cafe_BlockWall", (0.70, 0.69, 0.66), PLASTER, PLASTER_N, 0.05, tiling=(0.5, 0.5), own=False, bump=0.4, note="block wall of the side passage")
# metals
M("IW_Cafe_SteelBlack", (0.10, 0.10, 0.105), None, None, 0.45, spec=1.2, mirror=0.8, note="black powder coat: a dielectric, so its edges catch light (IN-3; metallic 0.6 made it a hole)")
M("IW_Cafe_SteelGrey", (0.52, 0.55, 0.57), None, None, 0.4, note="lockers, shutter boxes")
M("IW_Cafe_Stainless", (0.80, 0.81, 0.82), T("WorkSteel"), T("WorkSteel", "Normal"), 0.68, 0.3, bump=0.35, spec=1.4, gloss=(0.9, 0.78), note="brushed: with nothing sharp to mirror, metal keeps most of its light as a diffuse part (IN-3)")
M("IW_Cafe_Brass", (0.80, 0.56, 0.26), BRUSH, None, 0.68, 0.35, tiling=(3.0, 3.0), spec=1.8, note="old brass, polished where hands go")
M("IW_Cafe_AluFrame", (0.66, 0.67, 0.68), None, None, 0.45, 0.3)
M("IW_Cafe_Duct", (0.17, 0.17, 0.18), BRUSH, None, 0.3, tiling=(0.7, 0.7), mirror=0.5, note="ducts and cable trays painted charcoal")
M("IW_Cafe_Shutter", (1, 1, 1), T("Shutter"), T("Shutter", "Normal"), 0.42, 0.3, tiling=(1, 1 / 1.2), spec=1.8, mirror=0.0, lamps=0.0,
  note="slats of 75 mm; IW/Interior for the dirt in the vertex colours and so that a baked street lamp draws a line of light on every slat (FR-493)")
M("IW_Cafe_ShutterPaint", (0.20, 0.13, 0.09), "%s/Cafe_Vinyl/Cafe_Vinyl_Color.png" % TX, None, 0.1, cutout=True, note="the shop name painted on the shutter")
M("IW_Cafe_Notice", (0.94, 0.93, 0.90), MARKS_TX, None, 0.05, own=False, note="closing notice on the shutter: a cell of the wall marks atlas, opaque")
M("IW_Cafe_WallMarks", (1, 1, 1), MARKS_TX, None, 0.05, own=False, transparent=1.0, note="rust, soot and lime runs on the upper floor (critic r3 4, FR-494); 12 mm off the wall as in buildings.py")
M("IW_Cafe_Room_WallMarks", (1, 1, 1), T("Marks"), None, 0.05, own=False, transparent=1.0, note="what happened once on a wall or ceiling of the rooms: rubs of chair backs, hands, pale squares of old pictures, smoke, a water stain (cafe_shell.marks)")
for n in ("IW_Cafe_WallMarks", "IW_Cafe_Room_WallMarks"):
    MATERIALS[n]["shader"] = "Iwatsuki/WallMark"      # lies in the shade like the wall (FR-755)
M("IW_Cafe_Grille", (1, 1, 1), T("Grille"), None, 0.35, 0.3, tiling=(2, 2), cutout=True, note="pipe grille of the side window by night (IN-5)")
# stones, fabrics
M("IW_Cafe_StoneBlack", (1, 1, 1), T("StoneBlack"), None, 0.88, tiling=(0.5, 0.5), spec=1.0, mirror=1.7)
M("IW_Cafe_StoneGreen", (1.0, 1.0, 1.0), T("StoneGreen"), None, 0.9, tiling=(0.5, 0.5), spec=1.0, mirror=1.8, note="polished: the pendants and burners stand in it")
M("IW_Cafe_Marble", (0.92, 0.90, 0.86), T("Marble"), None, 0.8, tiling=(0.5, 0.5), mirror=1.4)
M("IW_Cafe_Velvet", (1, 1, 1), T("Velvet"), T("Velvet", "Normal"), 0.12, tiling=(1 / 0.6, 1 / 0.6), bump=0.6, spec=0.5, mirror=0.0, sheen=0.9, sheen_col=(0.75, 1.0, 0.85))
M("IW_Cafe_Leather", (1.15, 1.1, 1.05), T("Leather"), T("Leather", "Normal"), 0.5, bump=0.6, spec=1.2, note="worn cowhide look, brown")
M("IW_Cafe_FabricGreen", (0.10, 0.25, 0.16), None, None, 0.05, mirror=0.0, note="cushions, towels")
M("IW_Cafe_FabricBrown", (0.22, 0.14, 0.09), None, None, 0.05, mirror=0.0, note="staff aprons (items.json: dark brown)")
M("IW_Cafe_Cork", (0.66, 0.50, 0.33), None, None, 0.03, mirror=0.0, note="notice board")
M("IW_Cafe_Cushion", (0.65, 0.55, 0.40), None, None, 0.05, mirror=0.0)
# glass (separate materials: the lead chooses transparent or reflective, WORLD.md / brief)
M("IW_Cafe_Glass", (0.55, 0.62, 0.64), None, None, 0.92, 0.1, own=False, note="clear glass; opaque dark-reflective placeholder, lead decides transparent or reflective")
M("IW_Cafe_GlassRibbed", (0.45, 0.50, 0.50), T("RibbedGlass"), T("RibbedGlass", "Normal"), 0.85, lamps=0.0,
  note="opaque: what shows is mostly the darker room behind it, not a white sheet; IW/Interior, so it mirrors no more than its own light allows (C4E-7, FR-587: on Standard it "
       "showed 22 % of the lit kitchen's probe and was the brightest thing of the closed café)")
M("IW_Cafe_StainedGlass", (1, 1, 1), T("StainedGlass"), None, 0.8, note="stained-glass transom (unlit)")
M("IW_Cafe_Mirror", (0.80, 0.82, 0.83), None, None, 0.97, 1.0, own=False)
M("IW_Cafe_Blind", (0.86, 0.85, 0.80), None, None, 0.1)
# atlases
M("IW_Cafe_SignsFlat", (1, 1, 1), T("Signs"), None, 0.3, own=False, note="unlit signs (atlas)")
M("IW_Cafe_SignsLit", (1, 1, 1), T("Signs"), None, 0.3, own=False, emission=(1.0, 1.0, 1.0), emissionTex=T("Signs", "Emission"), night_off=True,
  note="fascia, projecting sign, stand sign, pick-up lamp, 使用中: lit evening / day")
M("IW_Cafe_SignsAlways", (1, 1, 1), T("Signs"), None, 0.3, own=False, emission=(1.0, 1.0, 1.0), emissionTex=T("Signs", "Emission"), note="exit signs, always on")
M("IW_Cafe_SignsAlways_Night", (1, 1, 1), T("Signs"), None, 0.3, own=False, emission=(0.55, 0.55, 0.55), emissionTex=T("Signs", "Emission"),
  note="exit signs in the night scene, café open or closed: at 1.0 x the night's gain the running man and the doorway were one white blob with a halo (C6B-3, FR-643). "
       "An entry of its own and not night_off: that takes the picture away")
M("IW_Cafe_Menu", (1, 1, 1), T("Menu"), None, 0.3, emission=(0.85, 0.85, 0.85), emissionTex=T("Menu", "Emission"), night_off=True, note="lit menu boards")
M("IW_Cafe_MenuFlat", (1, 1, 1), T("Menu"), None, 0.25)
M("IW_Cafe_Paper", (1, 1, 1), T("Paper"), None, 0.1)
M("IW_Cafe_Vinyl", (1, 1, 1), "%s/Cafe_Vinyl/Cafe_Vinyl_Color.png" % TX, None, 0.4, cutout=True, note="white vinyl letters on the glass")
M("IW_Cafe_Chalk", (1, 1, 1), T("Chalk"), None, 0.05)
# lights and emissive fixtures
M("IW_Cafe_LightWarm", (1.0, 0.92, 0.80), None, None, 0.5, emission=(1.0, 0.78, 0.52), night_off=True,
  note="2700 K downlight discs, track-spot lenses, pick-up and toilet lamps (review C2-B M3: 1.25 -> 1.0, every channel clipped)")
M("IW_Cafe_LightBack", (1.0, 0.92, 0.80), None, None, 0.5, emission=(1.0, 0.78, 0.52), night_off=True, night_em=(0.36, 0.25, 0.145), night_col=(0.60, 0.50, 0.38),
  note="the bulkhead lamp over the back door: as LightWarm, but it burns on, weakly, when the café is closed (FR-492)")
M("IW_Cafe_LightGlobe", (0.95, 0.88, 0.75), None, None, 0.5, emission=(0.80, 0.58, 0.36), night_off=True,
  note="2700 K opal globes and shades: siphon pendants, floor lamp, banquette pendants. Brightest channel x 1.3 gain = 1.04, so the centre "
       "just blooms and the hue stays warm (review C2-B M3)")
M("IW_Cafe_LightAmber", (1, 1, 1), T("StainedGlass"), None, 0.7, emission=(1.2, 0.85, 0.55), emissionTex=T("StainedGlass", "Emission"), night_off=True,
  note="stained-glass pendant shades 2400 K")
M("IW_Cafe_LightLinear", (1.0, 0.95, 0.88), None, None, 0.5, emission=(1.1, 0.86, 0.60), night_off=True, note="window counter linear pendants")
M("IW_Cafe_LightCool", (0.95, 0.97, 1.0), None, None, 0.5, emission=(0.9, 0.87, 0.82), late=True, note="5000 K ceiling panels (switch fixtures, kit; 1.1 -> 0.9, review C2-B m8)")
M("IW_Cafe_LightStrip", (1.0, 0.95, 0.88), None, None, 0.5, emission=(1.2, 1.04, 0.88), late=True, note="3500 K bar LED strip (switch fixture, kit)")
M("IW_Cafe_Showcase", (0.95, 0.97, 1.0), None, None, 0.5, emission=(1.0, 1.0, 1.05), night_off=True, note="sample showcase cool tube")
M("IW_Cafe_PastryLight", (1.0, 0.94, 0.85), None, None, 0.5, emission=(0.9, 0.78, 0.60), night_off=True, night_em=(0.20, 0.23, 0.27), note="pastry case light; at night the standby tube of the cooling (IN-5)")
M("IW_Cafe_WindowLit", (0.85, 0.80, 0.68), None, None, 0.3, emission=(0.75, 0.62, 0.42), night_off=True, note="upper office window, lit in the evening")
M("IW_Cafe_LEDRed", (0.8, 0.1, 0.1), None, None, 0.5, emission=(1.5, 0.15, 0.1), note="standby / fridge LEDs, always on")
M("IW_Cafe_LEDGreen", (0.1, 0.8, 0.3), None, None, 0.5, emission=(0.1, 0.9, 0.25), note="LEDs of 2 cm or less, always on (review C2-B M4: 1.5 -> 0.9)")
M("IW_Cafe_HeaterGlow", (0.9, 0.3, 0.1), None, None, 0.5, emission=(1.4, 0.45, 0.12), night_off=True, night_col=(0.09, 0.06, 0.05), note="halogen siphon heaters, the oven window; cold and dark at night")
M("IW_Cafe_FridgeInside", (0.95, 0.97, 1.0), None, None, 0.4, emission=(0.6, 0.62, 0.66), note="fridge interiors (lit LED), seen when a door opens")
# appliances, small things
M("IW_Cafe_PlasticWhite", (0.90, 0.90, 0.88), None, None, 0.35)
M("IW_Cafe_PlasticBlack", (0.06, 0.06, 0.06), None, None, 0.35)
M("IW_Cafe_Rubber", (0.05, 0.05, 0.05), None, None, 0.2)
M("IW_Cafe_Ceramic", (0.92, 0.90, 0.85), None, None, 0.8, spec=1.3)
M("IW_Cafe_GlassSmall", (0.80, 0.88, 0.90), None, None, 0.9, own=False, transparent=0.13, note="drinking glasses, siphon funnels, jars: thin clear glass; its rims are IW_Cafe_GlassRim")
M("IW_Cafe_GlassRim", (0.80, 0.87, 0.88), None, None, 0.9, spec=2.0, note="the bright rim and foot of a glass, opaque")
M("IW_Cafe_GlassDark", (0.20, 0.19, 0.17), None, None, 0.92, spec=2.0, mirror=1.6, note="the empty upper half of a siphon bulb, bean hoppers: smoked, opaque")
M("IW_Cafe_SiphonCoffee", (0.34, 0.13, 0.04), None, None, 0.9, emission=(0.30, 0.10, 0.025), night_off=True, spec=2.0, note="coffee in the lit siphon bulb: dark amber with the burner behind it (IN-10)")
M("IW_Cafe_Water", (0.55, 0.62, 0.64), None, None, 0.9, note="water in a glass, read as the light in it")
M("IW_Cafe_IcedCoffee", (0.20, 0.09, 0.04), None, None, 0.9, spec=1.5)
M("IW_Cafe_CurtainLit", (0.86, 0.79, 0.66), None, None, 0.1, emission=(0.40, 0.285, 0.16), night_off=True, bump=0.0, note="half curtain of the shop window, seen from the street: the room shines through the linen (FR-357)")
M("IW_Cafe_LedLine", (1.0, 0.9, 0.75), None, None, 0.5, emission=(0.95, 0.66, 0.38), night_off=True, note="LED line under the counter ledge, 2400 K (IN-2)")
M("IW_Cafe_InsectLamp", (0.5, 0.45, 0.8), None, None, 0.5, emission=(0.35, 0.28, 0.95), note="insect lamp of the kitchen, on all night (IN-5)")
M("IW_Cafe_FabricNavy", (0.11, 0.13, 0.20), None, None, 0.05, mirror=0.0, note="a guest's jacket")
M("IW_Cafe_Crust", (0.62, 0.36, 0.15), None, None, 0.35, note="croissants, loaf, toast rims")
M("IW_Cafe_Small", (1, 1, 1), T("Small"), None, 0.2, note="small printed things: newspaper, order slips, price tags, booth numbers")
M("IW_Cafe_CupPaper", (0.93, 0.90, 0.84), None, None, 0.2)
M("IW_Cafe_Cardboard", (0.62, 0.48, 0.32), None, None, 0.05, mirror=0.0)
M("IW_Cafe_Leaf", (0.20, 0.36, 0.16), None, None, 0.2)
M("IW_Cafe_Soil", (0.20, 0.14, 0.09), None, None, 0.05, mirror=0.0)
M("IW_Cafe_Coffee", (0.16, 0.08, 0.04), None, None, 0.6)
M("IW_Cafe_BeanJar", (0.23, 0.12, 0.06), None, None, 0.6, note="roasted beans")
M("IW_Cafe_FoodRed", (0.80, 0.22, 0.12), None, None, 0.6, note="food samples (Napolitan, ketchup)")
M("IW_Cafe_FoodYellow", (0.95, 0.75, 0.30), None, None, 0.6)
M("IW_Cafe_FoodCream", (0.97, 0.93, 0.82), None, None, 0.6)
M("IW_Cafe_FoodGreen", (0.30, 0.75, 0.30), None, None, 0.8, note="melon cream soda")
M("IW_Cafe_FoodBrown", (0.55, 0.32, 0.14), None, None, 0.5)
M("IW_Cafe_SafetyYellow", (0.95, 0.78, 0.10), None, None, 0.4)
M("IW_Cafe_WetFloor", (0.70, 0.70, 0.71), T("TileGrey"), None, 0.93, tiling=(1 / 2.4, 1 / 2.4), spec=2.5, mirror=1.5, full=0.08, note="night: freshly mopped strips: the tile, darker and glossy")
M("IW_Cafe_ExitGreen", (0.10, 0.55, 0.30), None, None, 0.4)
# review C1-B additions
M("IW_Cafe_Extra", (1, 1, 1), T("Extra"), None, 0.25, note="extra atlas, unlit: valance, prints, posters, calendar, allergen chart, QR, umbrella bags")
M("IW_Cafe_ExtraLit", (1, 1, 1), T("Extra"), None, 0.3, emission=(0.9, 0.9, 0.9), emissionTex=T("Extra", "Emission"), night_off=True,
  note="extra atlas, lit in the open scenes (nobori and 氷 flag are unlit cloth: IW_Cafe_Extra)")
M("IW_Cafe_TV", (1, 1, 1), T("Extra"), None, 0.6, emission=(0.75, 0.75, 0.75), emissionTex=T("Extra", "Emission"), night_off=True,
  note="sofa-corner TV, a static baseball frame (review B7); dark at night (a hook for a later 'TV left on' beat)")
M("IW_Cafe_Monitor", (1, 1, 1), T("Extra"), None, 0.6, emission=(0.6, 0.62, 0.66), emissionTex=T("Extra", "Emission"),
  note="staff-room CCTV monitor, 4-split, always on (review D6)")
M("IW_Cafe_LightSensor", (0.95, 0.97, 1.0), None, None, 0.5, emission=(1.1, 1.06, 1.0), night_off=True,
  note="corridor motion-sensor bulkhead (Realtime light cafe_corr_sensor): lit in the open scenes, dark at night until the game switches it")
M("IW_Cafe_CeramicCream", (0.93, 0.86, 0.70), None, None, 0.75, note="cup wall: cream glaze")
M("IW_Cafe_CeramicCobalt", (0.20, 0.30, 0.62), None, None, 0.8, note="cup wall: cobalt")
M("IW_Cafe_CeramicGreen", (0.38, 0.52, 0.40), None, None, 0.75, note="cup wall: celadon green")
M("IW_Cafe_CeramicBrown", (0.42, 0.26, 0.15), None, None, 0.75, note="cup wall: tenmoku brown")
M("IW_Cafe_FoodBlue", (0.25, 0.55, 0.90), None, None, 0.8, note="blue cream soda sample")
# review C2-B M2 / M4: screens and displays at the register (extra atlas cells 'pos', 'card_screen', 'vfd_customer', 'vfd_change'),
# dim and dark at night (the closed till shows nothing)
M("IW_Cafe_ScreenPOS", (0.05, 0.05, 0.06), T("Extra"), None, 0.7, emission=(0.30, 0.34, 0.38), emissionTex=T("Extra", "Emission"), night_off=True,
  note="staff POS touch screen and card-terminal screen: an order grid (review C2-B M2; was the showcase tube)")
M("IW_Cafe_DisplayVFD", (0.03, 0.06, 0.05), T("Extra"), None, 0.7, emission=(0.10, 0.42, 0.36), emissionTex=T("Extra", "Emission"), night_off=True,
  note="customer pole display and change-machine display: blue-green VFD digits (review C2-B M4; was LEDGreen 1.5, also at night)")
M("IW_Cafe_PhonePink", (0.88, 0.52, 0.60), None, None, 0.55, note="generic pink rotary phone (no logo, review B7)")


# Colours that share one material in the café's chunks (MB.recolour; graphics loop r1): glazes, food, cloth. The kit pieces keep their own.
M("IW_Cafe_Glaze", (0.93, 0.90, 0.85), None, None, 0.8, spec=1.3, note="cups, plates, pots: the glaze colour is the vertex colour")
M("IW_Cafe_Food", (0.97, 0.93, 0.82), None, None, 0.55, note="pastry and food samples: the colour is the vertex colour")
M("IW_Cafe_Cloth", (0.92, 0.92, 0.92), None, None, 0.05, mirror=0.0, note="towels, cushions, a jacket, cardboard, cork, soil: the colour is the vertex colour")
M("IW_Cafe_Plain", (0.92, 0.92, 0.92), None, None, 0.38, lamps=0.7, note="plastic, enamel, paint, rubber: the colour is the vertex colour (FR-352: one draw call for what were eight)")


def shared():
    t = {}
    for to, names in (("IW_Cafe_Glaze", ("Ceramic", "CeramicCream", "CeramicCobalt", "CeramicGreen", "CeramicBrown")),
                      ("IW_Cafe_Food", ("FoodRed", "FoodYellow", "FoodCream", "FoodGreen", "FoodBrown", "Crust")),
                      ("IW_Cafe_Cloth", ("FabricGreen", "FabricBrown", "FabricNavy", "Cardboard", "Cork", "Cushion", "Soil")),
                      ("IW_Cafe_Plain", ("PlasticWhite", "PlasticBlack", "Rubber", "CupPaper", "SteelGrey", "Leaf", "SafetyYellow", "ExitGreen", "Blind"))):
        base = MATERIALS[to]["color"]
        for n in names:
            t["IW_Cafe_" + n] = (to, tuple(min(1.0, c / b) for c, b in zip(MATERIALS["IW_Cafe_" + n]["color"], base)))
    return t
