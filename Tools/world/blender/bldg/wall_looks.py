"""wall_looks.py - what the walls of the town are made of and painted in: plain data, no bpy (owner: buildings F2). Read by walls.py, which dresses the houses, and by
textures/bldg_tex/wall_relief.py, which draws the relief pictures and the picture of the tones. Shader: Assets/Iwatsuki/Shaders/IwHouseWall.shader.

A look is a FINISH (relief, gloss, size of the pieces: one material for the whole town) and a TONE (a column of the palette: two colours, joints, sealant). Its name in the
generator is IW_Bldg_W<Finish>_<Tone>; walls.py turns that into the material IW_Bldg_W<Finish> with the number of the tone in the vertex colour.
Sizes and colours: Design/AssetQuality/buildings/research/F2_F3_walls_roofs.md, section 2. Colours are sRGB 0-255 of a new wall in the shade, taken down to the level the
light of the town was set with (a white house 222, not 242)."""

# ------------------------------------------------------------------------------------------------ finishes
# pic, size (m of the picture), smooth, and the numbers of the shader that differ from its defaults. cell = (width, height, shift per row, jump of the picture),
# line = panel joints. trim: how corners and joints are made: None (render: rounded edge), "board" (ceramic siding), "metal", "alc", "tile", "wood", "concrete".
FINISH = {
    "Lysin": dict(pic="Lysin", size=(1.28, 1.28), smooth=0.05, trim=None, props=dict(_GrainScale=0.5, _GrainTone=0.14, _WaveScale=0.55, _Cloud=0.10, _Pit=0.60, _PitShade=0.35, _Cracks=0.8)),
    "Stucco": dict(pic="Stucco", size=(1.28, 1.28), smooth=0.06, trim=None, props=dict(_GrainScale=0.5, _GrainTone=0.10, _WaveScale=0.55, _Cloud=0.10, _Pit=0.36, _PitShade=0.50, _Cracks=0.7)),
    "Blob": dict(pic="Blob", size=(1.28, 1.28), smooth=0.28, trim=None, props=dict(_GrainScale=0.12, _GrainTone=0.05, _WaveScale=0.45, _Cloud=0.08, _Pit=0.35, _PitShade=0.30, _Cracks=0.7)),
    "Roller": dict(pic="Roller", size=(0.8192, 0.8192), smooth=0.22, trim=None, props=dict(_GrainScale=0.10, _GrainTone=0.05, _WaveScale=0.45, _Cloud=0.07, _Pit=0.30, _PitShade=0.20, _Cracks=0.6)),
    "Plaster": dict(pic="Roller", size=(1.31, 1.31), smooth=0.14, trim=None, props=dict(_BumpScale=0.22, _GrainScale=0.16, _GrainTone=0.07, _WaveScale=0.9, _Cloud=0.10, _Pit=0.2, _PitShade=0.1, _Cracks=1.0)),
    "Alc": dict(pic="Roller", size=(0.8192, 0.8192), smooth=0.18, trim="alc", props=dict(_BumpScale=0.8, _GrainScale=0.25, _GrainTone=0.07, _WaveScale=0.2, _Cloud=0.07, _Pit=0.55, _PitShade=0.45, _Cracks=0.15),
                cell=(0.6, 100, 0, 0), line=(0.6, 0, 0.0045, 0.9), tone=0.035),
    "Ledge": dict(pic="Ledge", size=(1.82, 1.82), smooth=0.20, trim="board", props=dict(_GrainScale=0.35, _GrainTone=0.10, _WaveScale=0.25, _Cloud=0.05, _Pit=0.85, _PitShade=0.55), cell=(9.1, 0.455, 0.37, 0.173), tone=0.05),
    "SmallTile": dict(pic="SmallTile", size=(1.82, 1.82), smooth=0.20, trim="board", props=dict(_GrainScale=0.30, _GrainTone=0.10, _WaveScale=0.25, _Cloud=0.05, _Pit=0.9, _PitShade=0.45), cell=(9.1, 0.455, 0.37, 0.151667), tone=0.04),
    "BrickBoard": dict(pic="BrickBoard", size=(1.82, 1.82), smooth=0.14, trim="board", props=dict(_GrainScale=0.40, _GrainTone=0.14, _WaveScale=0.25, _Cloud=0.05, _Pit=0.9, _PitShade=0.45), cell=(9.1, 0.455, 0.37, 0.2275), tone=0.04),
    "Groove": dict(pic="Groove", size=(1.82, 1.82), smooth=0.22, trim="board", props=dict(_GrainScale=0.30, _GrainTone=0.07, _WaveScale=0.35, _Cloud=0.08, _Pit=0.8, _PitShade=0.6), cell=(9.1, 0.455, 0.37, 0.173), tone=0.025),
    "Corrugated": dict(pic="Corrugated", size=(0.912, 0.912), smooth=0.36, trim="metal", props=dict(_GrainScale=0.08, _GrainTone=0.08, _WaveScale=0.55, _Cloud=0.16, _Pit=0.45, _PitShade=0.30, _Metallic=0.12, _Runs=1.4), cell=(0.608, 1.824, 0, 0), tone=0.07),
    "Kakunami": dict(pic="Kakunami", size=(1.04, 1.04), smooth=0.46, trim="metal", props=dict(_GrainScale=0.05, _GrainTone=0.05, _WaveScale=0.5, _Cloud=0.06, _Pit=0.35, _PitShade=0.40, _Metallic=0.15), cell=(0.78, 100, 0, 0), tone=0.04),
    "Spandrel": dict(pic="Spandrel", size=(0.912, 0.912), smooth=0.44, trim="metal", props=dict(_GrainScale=0.05, _GrainTone=0.05, _WaveScale=0.45, _Cloud=0.05, _Pit=0.8, _PitShade=0.6, _Metallic=0.12), cell=(0.228, 100, 0, 0), tone=0.03),
    "Tile45": dict(pic="Tile45", size=(0.6, 0.6), smooth=0.62, trim="tile", props=dict(_GrainScale=0.05, _GrainTone=0.05, _WaveScale=0.5, _Cloud=0.05, _Pit=0.95, _PitShade=0.35, _Soil=0.7), cell=(0.1, 0.05, 0, 0), tone=0.10, tilt=0.022),
    "Nicho": dict(pic="Nicho", size=(0.94, 0.98), smooth=0.18, trim="tile", props=dict(_GrainScale=0.40, _GrainTone=0.16, _WaveScale=0.4, _Cloud=0.08, _Pit=0.95, _PitShade=0.45, _Soil=0.7), cell=(0.235, 0.07, 0.5, 0), tone=0.24, tilt=0.03),
    "Boards": dict(pic="Boards", size=(1.82, 1.82), smooth=0.09, trim="wood", props=dict(_GrainScale=0.25, _GrainTone=0.12, _WaveScale=0.3, _Cloud=0.14, _Pit=0.95, _PitShade=0.7, _ToneGain=1.1, _Soil=0.5, _Runs=0.4), cell=(3.64, 0.202222, 0.37, 0.313), tone=0.14),
    "Yakisugi": dict(pic="Yakisugi", size=(0.91, 0.91, 0.137), smooth=0.12, trim="wood", props=dict(_GrainScale=0.35, _GrainTone=0.20, _WaveScale=0.3, _Cloud=0.10, _Pit=0.9, _PitShade=0.6, _Soil=0.4, _Runs=0.3), cell=(0.151667, 100, 0, 0.151667), tone=0.16),
    "Concrete": dict(pic="Concrete", size=(1.8, 1.8), smooth=0.10, trim="concrete", props=dict(_GrainScale=0.55, _GrainTone=0.16, _WaveScale=0.4, _Cloud=0.22, _Pit=0.8, _PitShade=0.6, _Cracks=0.6), cell=(1.8, 0.9, 0, 0), tone=0.05),
    "Trim": dict(pic="Roller", size=(0.8192, 0.8192), smooth=0.40, trim=None, props=dict(_BumpScale=0.12, _GrainScale=0.05, _GrainTone=0.05, _WaveScale=0.4, _Cloud=0.06, _Pit=0.1, _PitShade=0.1, _Metallic=0.12)),      # bent sheet: corner pieces, cover strips
    "Base": dict(pic="Base", size=(0.8192, 0.8192), smooth=0.06, trim=None, props=dict(_GrainScale=0.55, _GrainTone=0.16, _WaveScale=0.4, _Cloud=0.20, _Pit=0.7, _PitShade=0.4, _Cracks=0.9, _Algae=1.3)),
}
RENDER = ("Lysin", "Stucco", "Blob", "Roller", "Plaster", "Alc")

# ------------------------------------------------------------------------------------------------ tones
# (finishes, name, colour, second colour, joints, sealant or None = from the colour, gloss x (1 = the finish's), chalking 0..1, difference from piece to piece x)
_T = []


def _t(finishes, name, a, b=None, j=None, s=None, gloss=1.0, chalk=0.5, piece=1.0):
    if finishes and finishes[0] in ("Corrugated", "Kakunami", "Spandrel"):          # no sealant in metal: its flat strips are the bent corner sheets
        s = s or tuple(round(q * 0.95) for q in a)
    b = b or tuple(round(q * f) for q, f in zip(a, (0.93, 0.92, 0.90))); j = j or tuple(round(q * 0.66) for q in a)
    lum = 0.3 * a[0] + 0.59 * a[1] + 0.11 * a[2]; s = s or tuple(round((0.6 * lum + 0.4 * q) * (0.66 if lum > 60 else 0.8)) for q in a); _T.append((finishes, name, a, b, j, s, gloss, chalk, piece))


# painted render: most houses are off-white, greige or warm grey; few are truly yellow
_t(RENDER + ("Trim",), "White", (221, 220, 214)); _t(RENDER, "Ivory", (217, 210, 195)); _t(RENDER, "Cream", (210, 198, 172)); _t(RENDER, "Beige", (194, 180, 157)); _t(RENDER, "Greige", (183, 175, 162)); _t(RENDER, "Sand", (178, 163, 138))
_t(RENDER, "WarmGrey", (172, 167, 158)); _t(RENDER, "Grey", (162, 163, 160)); _t(RENDER, "Rose", (199, 180, 168)); _t(RENDER, "Ochre", (188, 161, 118)); _t(RENDER, "Sage", (173, 177, 162)); _t(RENDER, "Mist", (166, 175, 181))
_t(RENDER, "Mocha", (138, 117, 98), chalk=0.8); _t(RENDER, "Cement", (155, 151, 141)); _t(RENDER, "Charcoal", (88, 87, 87), chalk=0.9); _t(RENDER, "Terracotta", (178, 134, 109), chalk=0.8)
# ceramic siding: print of two colours
_t(("Ledge",), "Light", (214, 207, 193), (182, 173, 156), (128, 121, 108)); _t(("Ledge",), "Stone", (194, 183, 164), (150, 137, 118), (98, 89, 77)); _t(("Ledge",), "Grey", (183, 182, 177), (143, 142, 138), (92, 91, 88))
_t(("Ledge",), "Umber", (162, 139, 116), (114, 94, 78), (72, 60, 51), chalk=0.8); _t(("Ledge",), "Slate", (108, 105, 103), (72, 70, 70), (44, 43, 43), chalk=0.8)
_t(("SmallTile",), "White", (218, 215, 206), (200, 196, 186), (172, 168, 158)); _t(("SmallTile",), "Cream", (209, 197, 174), (181, 166, 141), (190, 182, 166)); _t(("SmallTile",), "Sand", (189, 171, 145), (152, 133, 109), (168, 159, 144))
_t(("SmallTile",), "Grey", (172, 173, 170), (140, 141, 139), (158, 158, 155)); _t(("SmallTile",), "Brown", (150, 120, 98), (110, 85, 69), (150, 141, 128), chalk=0.8); _t(("SmallTile",), "Clay", (178, 135, 111), (136, 97, 79), (166, 155, 140), chalk=0.8)
_t(("BrickBoard",), "Red", (163, 109, 87), (119, 75, 59), (170, 161, 148), chalk=0.8); _t(("BrickBoard",), "Cream", (206, 190, 162), (178, 158, 128), (192, 184, 168)); _t(("BrickBoard",), "Brown", (134, 101, 81), (96, 70, 56), (148, 139, 126), chalk=0.8)
_t(("BrickBoard",), "Pale", (205, 200, 190), (181, 174, 162), (186, 181, 171)); _t(("BrickBoard",), "Ash", (150, 147, 142), (114, 111, 107), (164, 160, 152))
_t(("Groove",), "Ivory", (214, 210, 194), None, (112, 108, 97)); _t(("Groove",), "White", (221, 221, 216), None, (118, 117, 113)); _t(("Groove",), "Beige", (195, 184, 165), None, (100, 93, 82)); _t(("Groove",), "Grey", (172, 173, 171), None, (88, 88, 87))
_t(("Groove",), "Sage", (173, 179, 165), None, (88, 92, 83)); _t(("Groove",), "Blue", (156, 166, 174), None, (78, 84, 90), chalk=0.8); _t(("Groove",), "Brown", (138, 116, 98), None, (68, 57, 48), chalk=0.9); _t(("Groove",), "Navy", (76, 84, 98), None, (38, 42, 50), chalk=0.8)
# metal
_t(("Corrugated",), "Steel", (178, 184, 188), (158, 162, 163), (112, 104, 96)); _t(("Corrugated",), "Cream", (199, 189, 162), (176, 160, 132), (122, 104, 82)); _t(("Corrugated",), "Blue", (128, 150, 170), (116, 132, 147), (88, 82, 78), chalk=1.0)
_t(("Corrugated",), "Green", (126, 144, 124), (112, 124, 106), (84, 78, 66), chalk=1.0); _t(("Corrugated",), "Rust", (134, 104, 84), (104, 74, 56), (70, 48, 36), gloss=0.5, chalk=0.2); _t(("Corrugated",), "Zinc", (184, 188, 189), (163, 165, 163), (116, 110, 102), gloss=1.15, chalk=0.2)
_t(("Corrugated",), "White", (208, 209, 204), (188, 184, 172), (124, 114, 100))
_t(("Kakunami",), "Black", (66, 67, 70), (60, 61, 64), (38, 38, 40), chalk=0.8); _t(("Kakunami",), "Brown", (78, 66, 57), (70, 59, 51), (42, 36, 31), chalk=0.8); _t(("Kakunami",), "Navy", (58, 66, 82), (52, 59, 74), (32, 36, 45), chalk=0.8)
_t(("Kakunami",), "White", (214, 215, 211), (204, 204, 199), (132, 132, 128)); _t(("Kakunami",), "Silver", (176, 180, 182), (164, 167, 168), (104, 105, 105), gloss=1.15, chalk=0.2); _t(("Kakunami",), "Moss", (96, 102, 88), (86, 92, 79), (52, 55, 48), chalk=0.8)
_t(("Kakunami",), "Grey", (134, 134, 130), (124, 124, 120), (76, 76, 74), chalk=0.5)
_t(("Spandrel",), "White", (214, 215, 210), (206, 206, 200), (104, 104, 101)); _t(("Spandrel",), "Grey", (138, 134, 126), (130, 126, 118), (62, 60, 57)); _t(("Spandrel",), "Black", (62, 62, 65), (57, 57, 60), (28, 28, 29), chalk=0.7)
_t(("Spandrel",), "Wood", (146, 106, 74), (118, 82, 56), (52, 38, 28), gloss=0.7, chalk=0.6)
# tiles
_t(("Tile45",), "White", (212, 208, 199), (203, 199, 189), (158, 154, 146), chalk=0.0, piece=0.4); _t(("Tile45",), "Beige", (190, 174, 150), (176, 159, 134), (148, 140, 127), chalk=0.0, piece=0.8); _t(("Tile45",), "Brown", (128, 97, 78), (106, 78, 62), (138, 131, 120), chalk=0.0, piece=1.5)
_t(("Tile45",), "Grey", (150, 151, 149), (138, 139, 137), (126, 124, 119), chalk=0.0, piece=0.7); _t(("Tile45",), "Blue", (118, 134, 146), (100, 116, 130), (140, 139, 134), chalk=0.0, piece=1.2)
_t(("Nicho",), "Red", (147, 94, 73), (114, 70, 54), (150, 144, 133), chalk=0.1); _t(("Nicho",), "Brown", (123, 91, 73), (94, 67, 54), (144, 137, 126), chalk=0.1); _t(("Nicho",), "Tan", (184, 157, 126), (155, 128, 99), (156, 148, 135), chalk=0.1)
_t(("Nicho",), "Dark", (88, 74, 66), (68, 56, 50), (122, 117, 109), chalk=0.1)
# timber
_t(("Boards",), "Weathered", (124, 117, 108), (86, 79, 72), (30, 27, 25), chalk=0.7); _t(("Boards",), "Dark", (88, 71, 59), (58, 46, 38), (22, 18, 16), chalk=0.7); _t(("Boards",), "Black", (72, 67, 65), (47, 43, 42), (18, 16, 16), chalk=0.6)
_t(("Yakisugi",), "Black", (58, 55, 54), (36, 34, 34), (14, 13, 13), chalk=0.5); _t(("Yakisugi",), "Stain", (118, 86, 62), (84, 59, 42), (30, 22, 17), chalk=0.7); _t(("Yakisugi",), "Grey", (112, 104, 96), (82, 75, 69), (30, 27, 25), chalk=0.4)
# concrete and foundations
_t(("Concrete",), "Fair", (166, 164, 157), (140, 138, 132), (66, 64, 60), chalk=0.1); _t(("Concrete",), "Old", (144, 141, 133), (112, 109, 102), (52, 50, 46), chalk=0.1); _t(("Concrete",), "Painted", (208, 205, 196), (196, 191, 180), (120, 117, 110), gloss=1.5)
_t(("Concrete",), "Stone", (112, 108, 101), (90, 86, 80), (44, 42, 39), chalk=0.1)
_t(("Base",), "Grey", (150, 148, 142), (128, 126, 120), (70, 68, 64), chalk=0.0); _t(("Base",), "Light", (174, 172, 165), (156, 153, 146), (86, 84, 79), chalk=0.0); _t(("Base",), "Dark", (124, 122, 116), (104, 102, 96), (56, 55, 51), chalk=0.0)

_t((), "Gap", (22, 20, 18), (22, 20, 18), (14, 13, 12), (22, 20, 18), gloss=0.2, chalk=0.0)          # the dark gap under the first board: a tone of every finish

TONES = {}              # look "Lysin_White" -> (number of the tone, entry)
for _k, _e in enumerate(_T):
    for _f in _e[0]:
        TONES["%s_%s" % (_f, _e[1])] = (_k, _e)
    TONES.setdefault(_e[1], (_k, _e))
assert len(_T) <= 125, len(_T)

# ------------------------------------------------------------------------------------------------ the names of phase W: other parts of the generator, and other packages, ask for them
OLD = {"MortarBeige": "Lysin_Cream", "MortarGrey": "Lysin_WarmGrey", "PlasterWhite": "Plaster_White", "ConcreteWhite": "Blob_White", "WhitePanel": "Trim_White", "SidingMetal": "Corrugated_Steel", "Galvalume": "Kakunami_Black", "SidingCream": "Corrugated_Cream",
       "SidingBlue": "Corrugated_Blue", "SidingGreen": "Corrugated_Green", "BrickTile": "Nicho_Brown", "BrickRed": "Nicho_Red", "MosaicWhite": "Tile45_White", "TimberDark": "Yakisugi_Stain", "Concrete": "Concrete_Old", "Base": "Base_Grey",
       "SidingBrickCream": "SmallTile_Cream", "SidingBrickGrey": "Ledge_Grey", "SidingBrickBrown": "BrickBoard_Brown", "Stone": "Concrete_Stone"}


# ------------------------------------------------------------------------------------------------ stains: cells of Bldg_WStain (1024 x 1024 px), place and size in pixels, size on the wall in metres
# Drawn by textures/bldg_tex/wall_relief.py (tex_stain): white shapes, their cover in the alpha; colour and strength come from the corners of the decal (wall_stains.py).
STAIN = {**{"run%d" % i: (4 + 100 * i, 4, 92, 504, 0.20, 1.10) for i in range(5)}, "veil0": (506, 4, 252, 504, 1.0, 1.0), "veil1": (766, 4, 252, 504, 1.0, 1.0), **{"crack%d" % i: (4 + 172 * i, 516, 164, 300, 0.46, 0.84) for i in range(3)},
         "fill0": (520, 516, 164, 300, 0.46, 0.84), "patch0": (692, 516, 160, 160, 1.0, 1.0), "patch1": (860, 516, 160, 160, 1.0, 1.0), "foot0": (4, 824, 504, 92, 1.60, 0.29), "foot1": (4, 924, 504, 92, 1.60, 0.29)}


def props_of(finish):
    """The shader's numbers of a finish."""
    f = FINISH[finish]; c = f.get("cell", (100, 100, 0, 0)); s = f["size"]
    return {"_Size": [s[0], s[1], s[2] if len(s) > 2 else 0, 0], "_Cell": list(c), "_CellTone": f.get("tone", 0.0), "_CellTilt": f.get("tilt", 0.0), "_Line": list(f.get("line", (0, 0, 0, 0))), **f["props"]}


def palette():
    """The picture of the tones as an array 64 x 1024 x 4 (8 pixels a cell, 128 columns; rows from the top: colour, second colour, joints, sealant, numbers)."""
    import numpy as np
    a = np.zeros((8, 128, 4), np.uint8) + 128
    for k, (_, _, c, b, j, s, gloss, chalk, piece) in enumerate(_T):
        for r, q in enumerate((c, b, j, s)):
            a[r, k] = (*q, 255)
        a[4, k] = (round(gloss * 127.5), round(chalk * 255), round(piece * 127.5), 255)
    return a.repeat(8, 0).repeat(8, 1)
