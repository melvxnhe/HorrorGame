"""cafe_materials.py - the material registry of よたか珈琲店 (WORLD.md "Materials"; CD§5, CD§6). Owner: café modeller.
Written to Tools/world/materials/cafe.json by cafe_build.py (only the names a mesh uses, plus their _Night states).

Colours are sRGB 0-1 (Gamma project). UVs are metric (1 UV = 1 m) unless the entry says otherwise, so tiling = 1 / (metres one
texture covers). Emission above about 0.5 blooms (WORLD.md). Night handling (IwNightEmissives / GameAssembler.Cafe):
  - "<Name>" lit, "<Name>_Night" listed with no emission: lit in the evening and day scenes, dark at night (signs, guest-area
    fixtures, menu boards, showcase, the lit upper window). Same mechanism as buildings' *Eve materials.
  - always lit: exit signs, fridge / standby LEDs (no _Night entry).
  - switch fixtures (bar strip, kitchen and staff panels) are lit in every scene; LightSwitch turns them off at run time.
Look Lab ambientCG textures (CC0, credited) are referenced by path: PaintedPlaster017, Metal009.
"""
TX = "Assets/Iwatsuki/Art/Textures"
LL = "Assets/LookLab/Art/Textures"


def T(name, kind="Color"):
    return "%s/Cafe_%s/Cafe_%s_%s.png" % (TX, name, name, kind)


PLASTER = LL + "/PaintedPlaster017/PaintedPlaster017_2K-JPG_Color.jpg"
PLASTER_N = LL + "/PaintedPlaster017/PaintedPlaster017_2K-JPG_NormalGL.jpg"
METAL = LL + "/Metal009/Metal009_1K-JPG_Color.jpg"
METAL_N = LL + "/Metal009/Metal009_1K-JPG_NormalGL.jpg"

MATERIALS = {}

K2700 = (1.0, 0.78, 0.55)
K2400 = (1.0, 0.66, 0.40)
K3000 = (1.0, 0.82, 0.63)
K3500 = (1.0, 0.87, 0.74)
K5000 = (1.0, 0.96, 0.92)


def M(name, color, albedo=None, normal=None, smooth=0.1, metal=0.0, emission=None, emissionTex=None, tiling=(1, 1),
      cutout=False, night=False, surface=None, night_off=False, note=""):
    d = {"color": [round(c, 4) for c in color], "albedo": albedo, "normal": normal, "smoothness": smooth, "metallic": metal,
         "emission": [round(c, 4) for c in emission] if emission else None, "emissionTex": emissionTex,
         "tiling": [round(t, 6) for t in tiling], "cutout": cutout, "night_only_emission": night}
    if surface:
        d["surface"] = surface
    if note:
        d["note"] = note
    MATERIALS[name] = d
    if night_off:      # dark state for the night scene, swapped in by IwNightEmissives (chunks) / GameAssembler.Cafe (kit)
        dn = dict(d); dn["emission"] = None; dn["emissionTex"] = None
        dn["note"] = "night state of %s (dark)" % name
        MATERIALS[name + "_Night"] = dn


# floors (surface = footsteps, S§5.2)
M("IW_Cafe_TileGrey", (1, 1, 1), T("TileGrey"), T("TileGrey", "Normal"), 0.35, tiling=(1 / 2.4, 1 / 2.4), surface="Paving", note="600 mm porcelain tile, front half (CD§5)")
M("IW_Cafe_Checker", (1, 1, 1), T("Checker"), T("Checker", "Normal"), 0.3, tiling=(1 / 1.2, 1 / 1.2), surface="Paving", note="風除室 checker")
M("IW_Cafe_AntiSlip", (1, 1, 1), T("AntiSlip"), T("AntiSlip", "Normal"), 0.15, tiling=(1 / 1.2, 1 / 1.2), surface="Paving", note="bar, kitchen, toilets")
M("IW_Cafe_PlankDark", (1, 1, 1), T("PlankDark"), T("PlankDark", "Normal"), 0.3, tiling=(0.5, 0.5), surface="Wood", note="dark oak-look plank, back half")
M("IW_Cafe_Carpet", (1, 1, 1), T("Carpet"), T("Carpet", "Normal"), 0.02, surface="Carpet", note="deep red worn carpet under the booths")
M("IW_Cafe_Coir", (1, 1, 1), T("Coir"), T("Coir", "Normal"), 0.02, surface="Carpet")
M("IW_Cafe_SlabConcrete", (0.62, 0.62, 0.60), PLASTER, PLASTER_N, 0.05, tiling=(0.5, 0.5), surface="Paving", note="side passage / yard slab")
# walls, ceilings
M("IW_Cafe_PaintWhite", (0.93, 0.91, 0.87), PLASTER, PLASTER_N, 0.08, tiling=(0.5, 0.5), note="warm white paint, front half")
M("IW_Cafe_PlasterCream", (0.90, 0.82, 0.66), PLASTER, PLASTER_N, 0.06, tiling=(0.5, 0.5), note="cream plaster, back half")
M("IW_Cafe_CeilingCharcoal", (0.17, 0.17, 0.18), PLASTER, PLASTER_N, 0.05, tiling=(0.5, 0.5), note="open ceiling painted charcoal")
M("IW_Cafe_CeilingWhite", (0.92, 0.92, 0.90), PLASTER, PLASTER_N, 0.05, tiling=(0.5, 0.5))
M("IW_Cafe_KitchenPanel", (0.94, 0.95, 0.95), None, None, 0.3, note="white panel walls, kitchen (smoothness 0.45 -> 0.3, review C2-B m1)")
M("IW_Cafe_ToiletTile", (1, 1, 1), T("TileGrey"), T("TileGrey", "Normal"), 0.5, tiling=(1 / 1.2, 1 / 1.2))
M("IW_Cafe_Walnut", (1, 1, 1), T("Walnut"), T("Walnut", "Normal"), 0.35, tiling=(1.0, 1 / 1.1), note="walnut wainscot panels")
M("IW_Cafe_WalnutPlain", (1, 1, 1), T("WalnutPlain"), None, 0.35, note="dark-stained beams, frames, booth frames")
M("IW_Cafe_OakLight", (1, 1, 1), T("OakLight"), None, 0.3, note="light oak tops")
M("IW_Cafe_Slats", (1, 1, 1), T("Slats"), T("Slats", "Normal"), 0.25, note="light-oak slat feature wall / bar front")
M("IW_Cafe_BrickTile", (1, 1, 1), T("BrickTile"), T("BrickTile", "Normal"), 0.1)
M("IW_Cafe_ExtPlaster", (0.88, 0.83, 0.72), PLASTER, PLASTER_N, 0.05, tiling=(0.5, 0.5), note="exterior cream plaster")
M("IW_Cafe_ExtMosaic", (1, 1, 1), T("Mosaic"), T("Mosaic", "Normal"), 0.45, tiling=(1 / 0.6, 1 / 0.6),
  note="upper floors: 1979 ivory 45 x 95 mm 二丁掛 tile, own texture Cafe_Mosaic (albedo mean 0.83), 0.6 m repeat (review F2)")
M("IW_Cafe_FasciaCharcoal", (0.16, 0.16, 0.17), None, None, 0.3)
M("IW_Cafe_Awning", (0.30, 0.19, 0.12), None, None, 0.05, note="deep-brown canvas")
M("IW_Cafe_RoofConcrete", (0.55, 0.55, 0.53), PLASTER, PLASTER_N, 0.05, tiling=(0.25, 0.25))
M("IW_Cafe_BlockWall", (0.70, 0.69, 0.66), PLASTER, PLASTER_N, 0.05, tiling=(0.5, 0.5), note="block wall of the side passage")
# metals
M("IW_Cafe_SteelBlack", (0.07, 0.07, 0.075), None, None, 0.4, 0.6)
M("IW_Cafe_SteelGrey", (0.62, 0.64, 0.66), None, None, 0.35, 0.2, note="lockers, shutter boxes")
M("IW_Cafe_Stainless", (0.85, 0.85, 0.85), METAL, METAL_N, 0.6, 0.85)
M("IW_Cafe_Brass", (0.80, 0.62, 0.30), METAL, METAL_N, 0.6, 0.9)
M("IW_Cafe_AluFrame", (0.72, 0.73, 0.74), None, None, 0.4, 0.6)
M("IW_Cafe_Duct", (0.22, 0.22, 0.23), METAL, METAL_N, 0.3, 0.5, note="ducts and cable trays painted charcoal")
M("IW_Cafe_Shutter", (1, 1, 1), T("Shutter"), T("Shutter", "Normal"), 0.3, 0.3)
# stones, fabrics
M("IW_Cafe_StoneBlack", (1, 1, 1), T("StoneBlack"), None, 0.7)
M("IW_Cafe_StoneGreen", (1, 1, 1), T("StoneGreen"), None, 0.7)
M("IW_Cafe_Marble", (1, 1, 1), T("Marble"), None, 0.7)
M("IW_Cafe_Velvet", (1, 1, 1), T("Velvet"), T("Velvet", "Normal"), 0.15, tiling=(1 / 0.6, 1 / 0.6))
M("IW_Cafe_Leather", (1, 1, 1), T("Leather"), T("Leather", "Normal"), 0.35)
M("IW_Cafe_FabricGreen", (0.10, 0.25, 0.16), None, None, 0.05, note="cushions, towels")
M("IW_Cafe_FabricBrown", (0.22, 0.14, 0.09), None, None, 0.05, note="staff aprons (items.json: dark brown)")
M("IW_Cafe_Cork", (0.66, 0.50, 0.33), None, None, 0.03, note="notice board")
M("IW_Cafe_Cushion", (0.65, 0.55, 0.40), None, None, 0.05)
# glass (separate materials: the lead chooses transparent or reflective, WORLD.md / brief)
M("IW_Cafe_Glass", (0.55, 0.62, 0.64), None, None, 0.92, 0.1, note="clear glass; opaque dark-reflective placeholder, lead decides transparent or reflective")
M("IW_Cafe_GlassRibbed", (1, 1, 1), T("RibbedGlass"), T("RibbedGlass", "Normal"), 0.85)
M("IW_Cafe_StainedGlass", (1, 1, 1), T("StainedGlass"), None, 0.8, note="stained-glass transom (unlit)")
M("IW_Cafe_Mirror", (0.80, 0.82, 0.83), None, None, 0.97, 1.0)
M("IW_Cafe_Blind", (0.86, 0.85, 0.80), None, None, 0.1)
# atlases
M("IW_Cafe_SignsFlat", (1, 1, 1), T("Signs"), None, 0.3, note="unlit signs (atlas)")
M("IW_Cafe_SignsLit", (1, 1, 1), T("Signs"), None, 0.3, emission=(1.0, 1.0, 1.0), emissionTex=T("Signs", "Emission"), night_off=True,
  note="fascia, projecting sign, stand sign, pick-up lamp, 使用中: lit evening / day")
M("IW_Cafe_SignsAlways", (1, 1, 1), T("Signs"), None, 0.3, emission=(1.0, 1.0, 1.0), emissionTex=T("Signs", "Emission"), note="exit signs, always on")
M("IW_Cafe_Menu", (1, 1, 1), T("Menu"), None, 0.3, emission=(0.85, 0.85, 0.85), emissionTex=T("Menu", "Emission"), night_off=True, note="lit menu boards")
M("IW_Cafe_MenuFlat", (1, 1, 1), T("Menu"), None, 0.25)
M("IW_Cafe_Paper", (1, 1, 1), T("Paper"), None, 0.1)
M("IW_Cafe_Vinyl", (1, 1, 1), "%s/Cafe_Vinyl/Cafe_Vinyl_Color.png" % TX, None, 0.4, cutout=True, note="white vinyl letters on the glass")
M("IW_Cafe_Chalk", (1, 1, 1), T("Chalk"), None, 0.05)
# lights and emissive fixtures
M("IW_Cafe_LightWarm", (1.0, 0.92, 0.80), None, None, 0.5, emission=(1.0, 0.78, 0.52), night_off=True,
  note="2700 K downlight discs, track-spot lenses, pick-up and toilet lamps (review C2-B M3: 1.25 -> 1.0, every channel clipped)")
M("IW_Cafe_LightGlobe", (0.95, 0.88, 0.75), None, None, 0.5, emission=(0.80, 0.58, 0.36), night_off=True,
  note="2700 K opal globes and shades: siphon pendants, floor lamp, banquette pendants. Brightest channel x 1.3 gain = 1.04, so the centre "
       "just blooms and the hue stays warm (review C2-B M3)")
M("IW_Cafe_LightAmber", (1, 1, 1), T("StainedGlass"), None, 0.7, emission=(1.2, 0.85, 0.55), emissionTex=T("StainedGlass", "Emission"), night_off=True,
  note="stained-glass pendant shades 2400 K")
M("IW_Cafe_LightLinear", (1.0, 0.95, 0.88), None, None, 0.5, emission=(1.1, 0.86, 0.60), night_off=True, note="window counter linear pendants")
M("IW_Cafe_LightCool", (0.95, 0.97, 1.0), None, None, 0.5, emission=(0.9, 0.87, 0.82), note="5000 K ceiling panels (switch fixtures, kit; 1.1 -> 0.9, review C2-B m8)")
M("IW_Cafe_LightStrip", (1.0, 0.95, 0.88), None, None, 0.5, emission=(1.2, 1.04, 0.88), note="3500 K bar LED strip (switch fixture, kit)")
M("IW_Cafe_Showcase", (0.95, 0.97, 1.0), None, None, 0.5, emission=(1.0, 1.0, 1.05), night_off=True, note="sample showcase cool tube")
M("IW_Cafe_PastryLight", (1.0, 0.94, 0.85), None, None, 0.5, emission=(0.9, 0.78, 0.60), night_off=True)
M("IW_Cafe_WindowLit", (0.85, 0.80, 0.68), None, None, 0.3, emission=(0.75, 0.62, 0.42), night_off=True, note="upper office window, lit in the evening")
M("IW_Cafe_LEDRed", (0.8, 0.1, 0.1), None, None, 0.5, emission=(1.5, 0.15, 0.1), note="standby / fridge LEDs, always on")
M("IW_Cafe_LEDGreen", (0.1, 0.8, 0.3), None, None, 0.5, emission=(0.1, 0.9, 0.25), note="LEDs of 2 cm or less, always on (review C2-B M4: 1.5 -> 0.9)")
M("IW_Cafe_HeaterGlow", (0.9, 0.3, 0.1), None, None, 0.5, emission=(1.4, 0.45, 0.12), night_off=True, note="halogen siphon heaters")
M("IW_Cafe_FridgeInside", (0.95, 0.97, 1.0), None, None, 0.4, emission=(0.6, 0.62, 0.66), note="fridge interiors (lit LED), seen when a door opens")
# appliances, small things
M("IW_Cafe_PlasticWhite", (0.90, 0.90, 0.88), None, None, 0.35)
M("IW_Cafe_PlasticBlack", (0.06, 0.06, 0.06), None, None, 0.35)
M("IW_Cafe_Rubber", (0.05, 0.05, 0.05), None, None, 0.2)
M("IW_Cafe_Ceramic", (0.95, 0.94, 0.91), None, None, 0.75)
M("IW_Cafe_CupPaper", (0.93, 0.90, 0.84), None, None, 0.2)
M("IW_Cafe_Cardboard", (0.62, 0.48, 0.32), None, None, 0.05)
M("IW_Cafe_Leaf", (0.20, 0.36, 0.16), None, None, 0.2)
M("IW_Cafe_Soil", (0.20, 0.14, 0.09), None, None, 0.05)
M("IW_Cafe_Coffee", (0.16, 0.08, 0.04), None, None, 0.6)
M("IW_Cafe_BeanJar", (0.30, 0.17, 0.08), None, None, 0.4)
M("IW_Cafe_FoodRed", (0.80, 0.22, 0.12), None, None, 0.6, note="food samples (Napolitan, ketchup)")
M("IW_Cafe_FoodYellow", (0.95, 0.75, 0.30), None, None, 0.6)
M("IW_Cafe_FoodCream", (0.97, 0.93, 0.82), None, None, 0.6)
M("IW_Cafe_FoodGreen", (0.30, 0.75, 0.30), None, None, 0.8, note="melon cream soda")
M("IW_Cafe_FoodBrown", (0.55, 0.32, 0.14), None, None, 0.5)
M("IW_Cafe_SafetyYellow", (0.95, 0.78, 0.10), None, None, 0.4)
M("IW_Cafe_WetFloor", (0.78, 0.78, 0.77), T("TileGrey"), None, 0.95, tiling=(1 / 2.4, 1 / 2.4), note="night: freshly mopped strips (gloss)")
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
