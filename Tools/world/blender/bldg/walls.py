"""walls.py - the outer walls: which house wears what, the queue of pending wall quads into which windows and doors cut their openings, free places on a facade,
corner pieces, the foundation and its vents, and the marks that weather leaves at every opening. Used by buildings.py; contracts: Design/AssetQuality/buildings/MODULES.md.

A wall look is a name IW_Bldg_W<Finish>_<Tone> (wall_looks.py: finishes and tones). flush_walls() gives every face its weather and the number of its tone as vertex colour,
and when a mesh goes to Blender all looks of one finish become one material, IW_Bldg_W<Finish> (share_walls). The names of phase W (IW_Bldg_MortarBeige ...) stay: other
packages use them on meshes without vertex colours; on a house they are looks like the others (wall_looks.OLD).
The mesh of a wall and the weather on it: wall_build.py."""
import math
import random

from .core import CTX, DRESS, Fa, M, T, dmb, dot, fbox, frect, newell, own_rng, rect_facades, seed_of, slots, sub
from .wall_looks import FINISH, OLD, RENDER, TONES, props_of
from . import wall_build, wall_stains
from window_rims import rim_look

SHADER = "Iwatsuki/House Wall"
M("IW_Bldg_VentCast", (0.50, 0.495, 0.47), None, None, 0.06, note="cast cement: bars and frames of the crawl space vents of old houses (one cell of the paints)")
SHARED = {"_Grain": T("WGrain", "Relief"), "_Wave": T("WWave", "Relief"), "_Wear": T("WWear", "Relief"), "_Tones": T("WTones", "Relief")}
LOOK = {}               # name of a material -> (finish, number of the tone)


def _register():
    """One material per finish, and a name for every look: the names never reach a mesh of a house, but others ask them for their colour (window_rims) and for being there."""
    def look(name, finish, tone, note=""):
        f = FINISH[finish]; k, (_, _, c, c2, j, _, gloss, _, _) = TONES[tone]; g = lambda q: [round(v / 255.0, 4) for v in q]        # noqa: E731
        M(name, g(c), None, None, round(f["smooth"] * gloss, 4), f["props"].get("_Metallic", 0.0), note=note,
          extra={"shader": SHADER, "keywords": ["_NORMALMAP"], "props": {**{a: b for a, b in props_of(finish).items() if a != "_Metallic"}, "_Relief": T("W" + f["pic"], "Relief"), **SHARED, "_Color2": g(c2) + [1.0], "_Joint": g(j) + [1.0]}})
        LOOK[name] = (finish, k)
    first = {}
    for t in TONES:
        if "_" in t:
            first.setdefault(t.split("_")[0], t)
    for f in FINISH:
        look("IW_Bldg_W" + f, f, first.get(f, "Lysin_WarmGrey"), "walls: every house whose walls are of this finish; the tone is in the vertex colour (bldg/wall_looks.py)")
    for t in TONES:
        if "_" in t:
            look("IW_Bldg_W" + t, t.split("_")[0], t)
    for old, t in OLD.items():
        look("IW_Bldg_" + old, t.split("_")[0], t, "name of phase W; look " + t)


_register()

# An old name given for a WHOLE wall: every house takes one of these, by its own row, and keeps it for its gables, parapets and jambs. (On a small part the old name stays one
# fixed look: wall_looks.OLD.)
WHOLE = {"MortarBeige": {"Lysin_Cream": 1.0, "Lysin_Beige": 0.8, "Stucco_Sand": 0.6, "Lysin_Greige": 0.6, "Roller_Ivory": 0.5}, "MortarGrey": {"Lysin_WarmGrey": 1.0, "Lysin_Cement": 1.0, "Stucco_Grey": 0.6, "Concrete_Old": 0.4},
         "PlasterWhite": {"Plaster_White": 1.0}, "ConcreteWhite": {"Blob_White": 1.0}, "WhitePanel": {"Alc_White": 1.0}, "TimberDark": {"Boards_Dark": 1.0, "Boards_Black": 0.6, "Boards_Weathered": 0.5, "Yakisugi_Stain": 0.3},
         "SidingMetal": {"Corrugated_Steel": 1.0, "Corrugated_White": 0.7, "Corrugated_Zinc": 0.6, "Corrugated_Rust": 0.25, "Kakunami_Silver": 0.5}, "Galvalume": {"Kakunami_Black": 1.0, "Kakunami_Brown": 0.6, "Kakunami_Moss": 0.5, "Kakunami_Navy": 0.4},
         "SidingCream": {"Corrugated_Cream": 1.0, "Kakunami_White": 0.4}, "SidingBlue": {"Corrugated_Blue": 1.0}, "SidingGreen": {"Corrugated_Green": 1.0}}
WALL_MAT = {"mortar_beige": "IW_Bldg_MortarBeige", "mortar_grey": "IW_Bldg_MortarGrey", "siding_metal": "IW_Bldg_SidingMetal", "galvalume_dark": "IW_Bldg_Galvalume", "white_panel": "IW_Bldg_WAlc_White", "brick_tile": "IW_Bldg_BrickTile",
            "mosaic_white": "IW_Bldg_MosaicWhite", "timber_dark": "IW_Bldg_WBoards_Dark", "concrete_white": "IW_Bldg_ConcreteWhite", "plaster_white": "IW_Bldg_PlasterWhite", "none": "IW_Bldg_MortarGrey"}
# walls whose corners are pieces of their own instead of a rounded edge: builders pass bevel = 0 for them
TRIM_WALLS = {n for n, (f, _) in LOOK.items() if FINISH[f]["trim"]}


# =============================================================================================== which house wears what
# (layout wall, period) -> finishes with their weight; then the tone by the family of the layout wall. Shares: F2 0.6, 2.2, 2.3, 2.4; colours 2.6.
_WARM = {"Cream": 1.0, "Ivory": 1.25, "Beige": 0.9, "Greige": 0.95, "Sand": 0.45, "Rose": 0.45, "White": 0.6, "Ochre": 0.10, "Terracotta": 0.05, "WarmGrey": 0.4, "Mocha": 0.12}
_GREY = {"WarmGrey": 1.0, "Grey": 0.8, "White": 1.0, "Cement": 0.6, "Greige": 0.5, "Mist": 0.35, "Sage": 0.35, "Ivory": 0.4, "Mocha": 0.18, "Charcoal": 0.10}
_WHITE = {"White": 1.0, "Ivory": 0.6, "Mist": 0.2, "Greige": 0.25, "Grey": 0.2}
_BOARD = {"Ledge": {"warm": {"Light": 1.0, "Stone": 0.8, "Umber": 0.2}, "grey": {"Grey": 1.0, "Light": 0.5, "Slate": 0.25}}, "SmallTile": {"warm": {"Cream": 1.0, "Sand": 0.7, "White": 0.6, "Clay": 0.12}, "grey": {"White": 1.0, "Grey": 1.0}},
          "BrickBoard": {"warm": {"Cream": 1.0, "Pale": 0.7, "Red": 0.12}, "grey": {"Pale": 1.0, "Ash": 0.7}}, "Groove": {"warm": {"Ivory": 1.0, "Beige": 0.9, "White": 0.5, "Brown": 0.15}, "grey": {"Grey": 1.0, "White": 0.9, "Sage": 0.5, "Blue": 0.4, "Navy": 0.15}}}
_KINDS = {
    "mortar": {"s40": {"Lysin": 0.55, "Stucco": 0.12, "Roller": 0.18, "Blob": 0.05, "Plaster": 0.05}, "s50": {"Lysin": 0.44, "Stucco": 0.20, "Blob": 0.16, "Roller": 0.20}, "h1": {"Blob": 0.24, "Lysin": 0.17, "Stucco": 0.12, "Roller": 0.10, "Groove": 0.22, "SmallTile": 0.10, "BrickBoard": 0.05},
               "h10": {"SmallTile": 0.20, "Ledge": 0.24, "Groove": 0.22, "BrickBoard": 0.10, "Roller": 0.10, "Blob": 0.14}, "r1": {"Ledge": 0.32, "Groove": 0.26, "SmallTile": 0.10, "Roller": 0.32}},
    "siding_metal": {"s40": {"Corrugated": 1.0}, "s50": {"Corrugated": 0.75, "Kakunami": 0.25}, "h1": {"Corrugated": 0.3, "Kakunami": 0.4, "Spandrel": 0.3}, "h10": {"Kakunami": 0.45, "Spandrel": 0.55}, "r1": {"Kakunami": 0.6, "Spandrel": 0.4}},
    "galvalume_dark": {None: {"Kakunami": 0.8, "Spandrel": 0.2}}, "white_panel": {"r1": {"Alc": 0.2, "Spandrel": 0.35, "Groove": 0.25, "Roller": 0.2}, "h10": {"Alc": 0.4, "Spandrel": 0.25, "Groove": 0.25, "Roller": 0.1}, None: {"Alc": 0.45, "Spandrel": 0.30, "Blob": 0.25}},
    "concrete_white": {None: {"Blob": 0.7, "Concrete": 0.3}}, "plaster_white": {None: {"Plaster": 0.5, "Blob": 0.5}}, "brick_tile": {None: {"Nicho": 0.75, "Tile45": 0.25}}, "mosaic_white": {None: {"Tile45": 1.0}}, "timber_dark": {None: {"Boards": 1.0}}}
_METAL = {"Corrugated": {"Steel": 1.0, "White": 0.9, "Zinc": 0.6, "Cream": 0.6, "Blue": 0.25, "Green": 0.2}, "Kakunami": {"White": 0.8, "Silver": 0.8, "Grey": 0.5, "Brown": 0.25, "Moss": 0.2}, "Spandrel": {"White": 1.0, "Grey": 0.5, "Wood": 0.12}}
_TONES = {("galvalume_dark", "Kakunami"): {"Black": 1.0, "Brown": 0.45, "Navy": 0.45, "Moss": 0.25, "Grey": 0.35}, ("galvalume_dark", "Spandrel"): {"Black": 1.0, "Grey": 0.3}, ("white_panel", "Spandrel"): {"White": 1.0}, ("white_panel", "Groove"): {"White": 1.0, "Ivory": 0.4},
          ("concrete_white", "Concrete"): {"Painted": 1.0}, ("concrete_white", "Blob"): {"White": 1.0, "Ivory": 0.4}, ("plaster_white", "Plaster"): {"White": 1.0}, ("plaster_white", "Blob"): {"White": 1.0}, ("brick_tile", "Nicho"): {"Brown": 0.9, "Red": 0.7, "Tan": 0.6, "Dark": 0.3},
          ("brick_tile", "Tile45"): {"Brown": 1.0, "Beige": 0.4}, ("mosaic_white", "Tile45"): {"White": 1.0, "Beige": 0.5, "Grey": 0.35, "Blue": 0.3}, ("timber_dark", "Boards"): {"Dark": 1.0, "Weathered": 0.45, "Black": 0.45}}
# houses the layout describes by their colour (its notes, W 3.1-3.6)
FIXED = {"b_origin_garage": "Corrugated_White", "b_origin_white_office": "Blob_White", "b_origin_cream3": "Blob_Cream", "b_west_brown4": "Nicho_Brown", "b_west_pharmacy3": "Alc_White", "b_p2_clinic": "Nicho_Red", "b_p3_store": "Alc_White", "b_builder_office": "Tile45_White",
         "b_mound_apartment80s": "Blob_White", "b_mound_boxhouse": "Kakunami_Black", "b_pref2_brick4": "Nicho_Brown", "b_hall_p9": "Boards_Dark"}
PLANNED = {}            # building id -> look, for all core houses at once: neighbours within sight of each other do not wear the same
# mean luma (sRGB) of the walls the light of the town was set with: a house may differ from its neighbours, but the street keeps its brightness (evening and night most of all)
_LEVEL = {"mortar_beige": 180, "mortar_grey": 162, "white_panel": 212, "siding_metal": 180, "concrete_white": 200, "plaster_white": 205, "mosaic_white": 195}


def _level(look):
    c, d = TONES[look][1][2:4]; return sum(w * (u + v) * 0.5 for w, u, v in zip((0.299, 0.587, 0.114), c, d))


def _pick(r, table):
    x = r.random() * sum(table.values())
    for k, v in table.items():
        x -= v
        if x < 0:
            return k
    return k


def _options(b, era):
    """{look: weight} for a house."""
    wall = b.get("wall", "mortar_grey"); fam = "mortar" if wall.startswith("mortar") or wall == "none" else wall; kinds = _KINDS.get(fam, _KINDS["mortar"]); out = {}
    for f, p in (kinds.get(era) or kinds.get(None) or kinds["s50"]).items():
        if b["type"] == "J" and f in ("Ledge", "SmallTile", "BrickBoard", "Plaster"):
            continue
        if fam == "mortar":
            tones = _BOARD[f]["warm" if wall == "mortar_beige" else "grey"] if f in _BOARD else _WARM if wall == "mortar_beige" else _GREY
        else:
            tones = _TONES.get((fam, f)) or _METAL.get(f) or _WHITE
        s = sum(tones.values())
        for t, q in tones.items():
            if "%s_%s" % (f, t) in TONES:
                out["%s_%s" % (f, t)] = p * q / s
    return out


def plan():
    """Dresses all core houses of the layout, one after the other from west to east; what a neighbour within 32 m wears already is all but ruled out."""
    from .core import era_of
    todo = sorted((b for b in wall_build.layout()["buildings"] if b.get("zone") == "core" and b["type"] != "canopy"), key=lambda b: (b["center"][0], b["id"])); done, used = [], {}
    for b in todo:
        if b["id"] in FIXED:
            done.append((b["center"], FIXED[b["id"]]))
    for b in todo:
        opt = _options(b, era_of(b)); r = random.Random(seed_of(b["id"], "wall look")); x, y = b["center"]
        for k in opt:
            f, t = k.split("_"); c = TONES[k][1][2]; opt[k] *= 0.82 ** used.get(k, 0)
            if b.get("wall") in _LEVEL:
                opt[k] /= 1.0 + ((_level(k) - _LEVEL[b["wall"]]) / 26.0) ** 2
            for (px, py), o in done:
                d = math.hypot(px - x, py - y)
                if d < 32:
                    q = TONES[o][1][2]; far = sum(abs(u - v) for u, v in zip(c, q)); opt[k] *= 0.02 if o == k else 0.12 if far < 24 else 0.45 if far < 48 else 1.0; opt[k] *= 0.75 if o.split("_")[0] == f else 1.0
        look = FIXED.get(b["id"]) or _pick(r, opt); PLANNED[b["id"]] = "IW_Bldg_W" + look; used[look] = used.get(look, 0) + 1
        if b["id"] not in FIXED:
            done.append((b["center"], look))


def wall_mat_of(b):
    """The look of a house's walls, by layout wall, period and its neighbours. Buildings that are not in the layout: by layout wall alone. Sheds (J) get the old names, of
    which each shed makes its own look (whole_wall)."""
    if not PLANNED:
        plan()
    if b["type"] == "J":
        return {"white_panel": "IW_Bldg_WhitePanel"}.get(b.get("wall"), WALL_MAT.get(b.get("wall"), "IW_Bldg_MortarGrey"))
    return PLANNED.get(b.get("id")) or WALL_MAT.get(b.get("wall", "mortar_grey"), "IW_Bldg_MortarGrey")


def siding_below(b, wm):
    """Look of the ground floor where it differs from the floor above, else None: two looks of siding on houses from about 1990 (F2 2.3), render under metal on older ones,
    boards at the foot of old tiled houses."""
    f, tone = LOOK.get(wm, ("", 0)); era, r = CTX.era, own_rng("siding"); x = r.random()
    if b["type"] != "A" or not f:
        return None
    if FINISH[f]["trim"] == "board":
        if x > {"h1": 0.45, "h10": 0.62, "r1": 0.45}.get(era, 0.3):
            return None
        opt = {"BrickBoard_Brown": 0.8, "BrickBoard_Red": 0.4, "BrickBoard_Ash": 0.5, "SmallTile_Brown": 0.8, "SmallTile_Sand": 0.4, "SmallTile_Clay": 0.4, "Ledge_Umber": 0.6, "Ledge_Stone": 0.6, "Ledge_Slate": 0.5, "Groove_Brown": 0.5, "Groove_Beige": 0.3, "Groove_Navy": 0.2}
    elif FINISH[f]["trim"] == "metal":
        if x > 0.55:
            return None
        opt = {"Lysin_WarmGrey": 1.0, "Lysin_Ivory": 0.8, "Blob_Greige": 0.6, "Stucco_Beige": 0.5, "Roller_White": 0.4} if era in ("s40", "s50") else {"Blob_White": 0.6, "Groove_Beige": 0.6, "SmallTile_Brown": 0.6, "BrickBoard_Ash": 0.5, "Ledge_Stone": 0.6, "Ledge_Grey": 0.5}
    elif b["roof"] == "hip_tile":
        if x > 0.32:
            return None
        opt = {"Boards_Dark": 1.0, "Boards_Weathered": 0.8, "Boards_Black": 0.6, "Yakisugi_Black": 0.4, "Yakisugi_Stain": 0.4}
    elif f in RENDER:
        if x > {"s40": 0.10, "s50": 0.16, "h1": 0.42, "h10": 0.55, "r1": 0.35}.get(era, 0.2):
            return None
        opt = {"BrickBoard_Brown": 0.7, "BrickBoard_Cream": 0.5, "SmallTile_Brown": 0.7, "SmallTile_Sand": 0.6, "Ledge_Stone": 0.5, "Ledge_Umber": 0.4} if era in ("h1", "h10", "r1") else {"Stucco_Mocha": 0.7, "Stucco_Sand": 0.6, "Lysin_Mocha": 0.5, "BrickBoard_Brown": 0.6, "Lysin_Cement": 0.5}
    else:
        return None
    c = TONES[OLD.get(wm[len("IW_Bldg_"):], wm[len("IW_Bldg_W"):])][1][2] if tone is not None else (0, 0, 0)
    for k in opt:                                       # a difference that is meant: at least 14 % darker
        q = TONES[k][1][2]; opt[k] *= 1.0 if sum(q) < 0.86 * sum(c) or f == "Kakunami" else 0.05
    return "IW_Bldg_W" + _pick(r, opt)


# =============================================================================================== pending walls
class _Wall:
    def __init__(self, mb, a, b, z0, z1, mat):
        self.mb, self.a, self.b, self.z0, self.z1, self.mat = mb, a, b, z0, z1, mat
        dx, dy = b[0] - a[0], b[1] - a[1]
        self.L = math.hypot(dx, dy)
        self.d = (dx / self.L, dy / self.L, 0.0) if self.L > 1e-9 else (1.0, 0.0, 0.0)
        self.holes = []; self.lay = None

    def emit(self):
        """Without weather and joints: the walls of the cheap houses far away, which have no openings."""
        a, b = self.a, self.b; self.mb.poly([(a[0], a[1], self.z0), (b[0], b[1], self.z0), (b[0], b[1], self.z1), (a[0], a[1], self.z1)], self.mat)

    def on(self, p, slack=1e-3):
        """(u, z) of a point in the plane of this wall, else None."""
        x, y = p[0] - self.a[0], p[1] - self.a[1]
        return (x * self.d[0] + y * self.d[1], p[2]) if abs(x * self.d[1] - y * self.d[0]) < slack else None


def whole_wall(mat):
    """The look that an old name means on the walls of the building in work."""
    k = WHOLE.get(mat[len("IW_Bldg_"):])
    if k is None or CTX.walls is None:
        return mat
    alias = CTX.notes.setdefault("wall_alias", {})
    if mat not in alias:
        alias[mat] = "IW_Bldg_W" + _pick(own_rng("whole wall", mat), k)
    return alias[mat]


def wallq(mb, a, b, z0, z1, mat):
    """One wall quad from 2D point a to b (outward normal on the right of a->b for a CCW footprint)."""
    w = _Wall(mb, a, b, z0, z1, whole_wall(mat))
    if CTX.walls is not None:
        CTX.walls.append(w)
    else:
        w.emit()


def flush_walls():
    """Writes the pending walls into their meshes, takes in the gables above them, sets the foundation back, and gives every face with a wall look its weather."""
    todo = CTX.walls or []
    if CTX.rims is not None:
        CTX.rims.flush(todo, rim_look)
    if CTX.walls is None:
        return
    mbs = list({id(m): m for m in [w.mb for w in todo] + [CTX.det, CTX.kit] if m is not None}.values())
    if todo or any(LOOK.keys() & set(m.mats) for m in mbs):
        weather = wall_build.Climate(mbs); age = wall_build.house_age(); ends = {}; base = min([w.z0 for w in todo], default=0.0); gables = _gables(todo)
        for w in todo:
            f, k = LOOK.get(w.mat, (None, 0)); e = wall_build.emit(w, f, k, weather, age, gables.get(id(w)), foot=w.z0 == base and 0.05 < base < 1.0)
            for p, z in ((w.a, e[0]), (w.b, e[1])):
                ends.setdefault((round(p[0], 3), round(p[1], 3)), {})[(w.z0, w.z1)] = z
        for q in CTX.notes.pop("chamfers", []):
            _chamfer(q, ends, weather, age)
        if 0.05 < base < 1.0:
            _foundation(mbs, [w for w in todo if w.z0 == base], base)
        tones = {(id(m), k): t for m, k, t in CTX.notes.pop("tone_of", [])}
        for m in mbs:
            _dress(m, todo, weather, age, tones)
        wall_stains.hang(todo, LOOK, weather, age)
    CTX.walls = []


def _gables(todo):
    """{id(wall): (index of the face, its corners on the wall)}: triangles in the wall's look that stand on its upper edge."""
    out = {}
    for mb in {id(w.mb): w.mb for w in todo}.values():
        mine = [w for w in todo if w.mb is mb and w.L > 1.0]; alias = CTX.notes.get("wall_alias", {})
        for k, f in enumerate(mb.F):
            if len(f) != 3 or k in mb.C:
                continue
            m = mb.mats[mb.MI[k]]; p = [mb.V[i] for i in f]
            for w in mine:
                if alias.get(m, m) == w.mat and id(w) not in out and abs(min(q[2] for q in p) - w.z1) < 2e-3:
                    t = [w.on(q) for q in p]
                    if all(t) and max(q[0] for q in t) - min(q[0] for q in t) > 0.8 * w.L and dot(newell(p), (w.d[1], -w.d[0], 0)) > 0.9:
                        out[id(w)] = (k, t); break
    return out


def _chamfer(q, ends, weather, age):
    """The rounded edge of a rendered corner: 12 mm at 45 degrees, with the heights of the corners of the walls beside it."""
    mb, a, b, z0, z1, mat = q; f, k = LOOK[mat]; zs = {z0, z1}
    for p in (a, b):
        zs |= {z for z in ends.get((round(p[0], 3), round(p[1], 3)), {}).get((z0, z1), []) if z0 < z < z1}
    w = _Wall(mb, a, b, z0, z1, mat); F = wall_build.face_of(w); side = weather.side(F.n, a); cov = weather.covers(F); lay = wall_build.Lay(f, 1.0, z0, z1, round(a[0], 2), round(a[1], 2)); zs = sorted(zs)
    for i, (za, zb) in enumerate(zip(zs[:-1], zs[1:])):
        c = [weather.at(F, cov, w.L / 2, z, side) + (age, k / 255.0) for z in (za, zb)]
        mb.poly([F.P(0, za), F.P(w.L, za), F.P(w.L, zb), F.P(0, zb)], mat, [lay.uv(u, z) for u, z in ((0, za), (w.L, za), (w.L, zb), (0, zb))]); mb.C[len(mb.F) - 1] = [c[0], c[0], c[1], c[1]]


SET_BACK = 0.018


def _foundation(mbs, low, base):
    """The foundation stands 18 mm behind the wall, as on every house with a drip strip (F2 2.1): the faces of IW_Bldg_Base in the planes of the walls move back; what was
    the bottom of the wall gets a face, so that nobody looks in from below."""
    for mb in {id(w.mb): w.mb for w in low}.values():
        faces = [f for f, i in zip(mb.F, mb.MI) if mb.mats[i] == "IW_Bldg_Base" and max(mb.V[j][2] for j in f) < base + 2e-3]
        for i in {i for f in faces for i in f}:
            p = mb.V[i]; x, y = p[0], p[1]
            for w in low:
                q = w.on(p)
                if q is not None and -0.02 < q[0] < w.L + 0.02:
                    x -= w.d[1] * SET_BACK; y += w.d[0] * SET_BACK
            mb.V[i] = (x, y, p[2])
    for w in low:
        F = wall_build.face_of(w); e = SET_BACK + 0.002; w.mb.poly_n([F.P(-0.012, base - 0.007, 0.001), F.P(w.L + 0.012, base - 0.007, 0.001), F.P(w.L + 0.012, base - 0.007, -e), F.P(-0.012, base - 0.007, -e)], (0, 0, -1), "IW_Bldg_WBase")
        w.mb.C[len(w.mb.F) - 1] = [(0.0, 0.2, 0.5, wall_build.GAP / 255.0)] * 4


def base_look():
    """Tone of the foundation of the building in work."""
    r = own_rng("base tone").random(); return "Base_Light" if r < (0.45 if CTX.era in ("h10", "r1") else 0.15) else "Base_Dark" if r > 0.80 else "Base_Grey"


def _dress(mb, todo, weather, age, tones):
    """Weather and tone for all faces with a wall look that are no walls of their own: foundations, parapets, jambs, corner pieces, gables that stand alone."""
    alias = CTX.notes.get("wall_alias", {}); seen = {}
    for k, f in enumerate(mb.F):
        name = mb.mats[mb.MI[k]]
        if k in mb.C or name not in LOOK:
            continue
        name = alias.get(name, name); fin, tone = LOOK["IW_Bldg_W" + base_look()] if name == "IW_Bldg_Base" else LOOK[name]; tone = tones.get((id(mb), k), tone); mb.MI[k] = mb._m("IW_Bldg_W" + fin)
        p = [mb.V[i] for i in f]; n = newell(p); flat = math.hypot(n[0], n[1])
        if flat < 0.3:
            mb.C[k] = [(0.75 if n[2] > 0 else 0.0, 0.25 * weather.green, age, tone / 255.0)] * len(f); continue
        n = (n[0] / flat, n[1] / flat, 0.0); d = round(p[0][0] * n[0] + p[0][1] * n[1], 2); key = (round(n[0], 2), round(n[1], 2), d)
        if key not in seen:
            F = Fa((n[0] * d + n[1] * 60, n[1] * d - n[0] * 60, 0.0), (-n[1], n[0], 0.0), n, 120.0); seen[key] = (F, weather.covers(F), weather.side(n, (n[0] * d, n[1] * d)))
        F, cov, side = seen[key]; mb.C[k] = []
        for q in p:
            a = (q[0] - F.o[0]) * F.r[0] + (q[1] - F.o[1]) * F.r[1]; mb.C[k].append(weather.at(F, cov, a, q[2], side) + (age, tone / 255.0))
        w = next((w for w in todo if w.lay is not None and LOOK.get(w.mat, (0,))[0] == fin and all(w.on(q) is not None for q in p) and dot(n, (w.d[1], -w.d[0], 0.0)) > 0.9), None)
        if w is not None:                                  # goes on from a wall in its plane: so does its picture
            mb.UV[k] = [w.lay.uv(*w.on(q)) for q in p]


def share_walls(mb, me=None):
    """Hook of MB.to_object. Before the mesh is made: every look becomes the material of its finish, its tone goes into the vertex colour. After: writes the colours."""
    if me is None:
        for k, i in enumerate(mb.MI):
            n = mb.mats[i]
            if n in LOOK:
                f, tone = LOOK[n]
                if k not in mb.C:
                    mb.C[k] = [(0.35, 0.12, 0.35, tone / 255.0)] * len(mb.F[k])
                mb.MI[k] = mb._m("IW_Bldg_W" + f)
        if mb.C:
            used = sorted(set(mb.MI)); new = {i: j for j, i in enumerate(used)}; mb.mats = [mb.mats[i] for i in used]; mb._mi = {m: j for j, m in enumerate(mb.mats)}; mb.MI = [new[i] for i in mb.MI]
        return
    if not mb.C:
        return
    import numpy as np
    at = me.color_attributes.get("Col"); n = len(me.loops); a = np.ones(4 * n, np.float32)
    if at is None:
        at = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
    else:
        at.data.foreach_get("color_srgb", a)
    a = a.reshape(-1, 4); b = 0
    for k, f in enumerate(mb.F):
        if k in mb.C:
            a[b:b + len(f)] = mb.C[k]
        b += len(f)
    at.data.foreach_set("color_srgb", a.ravel())


DRESS.append(share_walls)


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


def walls(mb, pts, z0, z1, mat, bevel=0.0):
    """Wall ring; U1: registered as pending quads so windows and doors can cut openings (flushed after the building). bevel > 0: the corners of rendered walls are cut
    at 45 degrees with that leg (corner bead), so the low sun draws the corner line; finishes with corner pieces of their own (TRIM_WALLS) are never cut."""
    n = len(pts); mat = whole_wall(mat)
    if bevel <= 0 or mat in TRIM_WALLS:
        for i in range(n):
            wallq(mb, pts[i], pts[(i + 1) % n], z0, z1, mat)
        return

    def d(i):
        a, b = pts[i], pts[(i + 1) % n]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        return ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
    for i in range(n):
        a, b, e, en = pts[i], pts[(i + 1) % n], d(i), d((i + 1) % n)
        wallq(mb, (a[0] + e[0] * bevel, a[1] + e[1] * bevel), (b[0] - e[0] * bevel, b[1] - e[1] * bevel), z0, z1, mat)
        q = ((b[0] - e[0] * bevel, b[1] - e[1] * bevel), (b[0] + en[0] * bevel, b[1] + en[1] * bevel))
        if CTX.walls is not None:
            CTX.notes.setdefault("chamfers", []).append((mb, *q, z0, z1, mat))
        else:
            mb.poly([(*q[0], z0), (*q[1], z0), (*q[1], z1), (*q[0], z1)], mat)


def corner_finish(mb, W, D, z0, z1, wm, trim_only=False):
    """Corner pieces of the walls that stand at the four corners now, each storey in its own look (F2 2.3, 2.4): metal walls a bent sheet of 60 mm, 10 mm proud; ceramic
    siding its corner board, legs 75 mm, 5 mm proud, with a line where it meets the boards. Rendered corners are rounded by walls(bevel=...). In the mesh and the material of
    the wall itself, so they cost no draw: the bent sheet and the line are flat strips (tone + SEAL)."""
    for F_ in rect_facades(-W / 2, W / 2, -D / 2, D / 2):
        for w in [w for w in (CTX.walls or []) if w.mb is mb and dot(w.d, F_.r) > 0.999 and w.on((F_.o[0], F_.o[1], 0.0)) is not None]:
            fin, tone = LOOK.get(w.mat, (None, 0)); kind = FINISH[fin]["trim"] if fin else None; u = w.on((F_.o[0], F_.o[1], 0.0))[0]
            if kind not in ("metal", "board"):
                continue
            leg, t = (0.06, 0.010) if kind == "metal" else (0.075, 0.005); lo, hi = max(w.z0 + (0.012 if w.z0 < 1.0 else 0.0), z0), min(w.z1, z1)
            for right in (False, True):
                if abs((u + F_.L - w.L) if right else u) > 0.02 or hi - lo < 0.2:
                    continue                               # this wall ends before the corner
                e = t + 0.002 * right; a0, a1 = (F_.L - leg, F_.L + e) if right else (-t, leg); b = len(mb.F)
                fbox(mb, F_, a0, a1, lo, hi - 0.003 * right, 0.0, e, w.mat, extra_skip=[(0, 0, -1)] if lo < 1.0 else [])
                if kind == "board":
                    x = a0 if right else a1; b = len(mb.F); frect(mb, F_, x - 0.0035 * right, x + 0.0035 * (not right), lo, hi, 0.0022, w.mat)
                for k in range(b, len(mb.F)):
                    CTX.notes.setdefault("tone_of", []).append((mb, k, tone + wall_build.SEAL))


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


def base_vents(mb, Fs, base, skip):
    """P3: openings of the crawl space (yukashita kanki-ko) in the foundation of a wooden house, 400 x 150 mm with bars, every 2.6 m on three sides. From about 2000 on a
    house stands on packers instead: the air goes in through the dark gap under the drip strip, and there are none."""
    if CTX.era in ("h10", "r1"):
        return
    dm = dmb(mb); new = CTX.era == "h1" or own_rng("vent kind").random() < 0.5
    for i, F in enumerate((Fs[0], Fs[1], Fs[3])):
        for a in slots(F.L, 1.0, 3.4):
            if i == 0 and skip[0] - 0.3 < a < skip[1] + 0.3:
                continue
            z0, z1, o = base * 0.42, base * 0.42 + 0.15, -SET_BACK
            frect(dm, F, a - 0.20, a + 0.20, z0, z1, o + 0.003, "IW_Bldg_SteelDark")
            for q in ((a - 0.215, a - 0.20, z0 - 0.015, z1 + 0.015), (a + 0.20, a + 0.215, z0 - 0.015, z1 + 0.015), (a - 0.20, a + 0.20, z1, z1 + 0.015), (a - 0.20, a + 0.20, z0 - 0.015, z0)):
                fbox(dm, F, *q, o, o + 0.010, "IW_Bldg_SteelGrey" if new else "IW_Bldg_VentCast")
            n = 9 if new else 4
            for k in range(n):
                x = a - 0.20 + 0.40 * (k + 1) / (n + 1); h = 0.004 if new else 0.011; frect(dm, F, x - h, x + h, z0, z1, o + 0.007, "IW_Bldg_SteelGrey" if new else "IW_Bldg_VentCast")
