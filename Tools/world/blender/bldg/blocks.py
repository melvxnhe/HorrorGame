"""blocks.py - flats (type E) and office blocks (type F, also the clinic on pilotis). Contracts: Design/AssetQuality/buildings/MODULES.md.

Flats (research F6 sections 1 and 2): one storey = closed parapet, dark slot, slab edge; the slot is a real room of 1.0 to 1.3 m with a floor, a ceiling and what people keep there. A block
is put together from a gallery (doors in mirrored pairs, meter closets, kitchen windows behind bars, a row of lamps), a veranda side, an outside stair one can walk up, an entrance with
letter boxes, side walls and a roof edge. _FLATS says for every block what it is made of: no two have the same plan, front, tile and age."""
import math
import random

import window_rims
from window_rims import rim_look

from .core import (CTX, FILL, M, MB as MB_, STATS, T, Z, Fa, add, bevel_slab, box, dmb, dot, fbox, frect, mul, newell, obox, own_rng, pipe4, pole_pieces, rect, rect_facades, rect_uv, slots, sub, tube)
from .walls import cut, flush_walls, holes_on, wall_mat_of, walls
from .windows import BARE, OFFICE, STAIR, VENETIAN, VENETIAN_UP, VERTICAL, Home, Recipe, _count, lamp_light, pane_uv, window
from .roofs import roof_flat, roof_pitched
from .fittings import acunit, bs_dish, faces_sw, hang_laundry, pot_plant
from .signs import SIGNS, board_face, sign_band, sign_blade, sign_quad, text_board
from .roofs import flat_rainpipe
from .house import back_fill, side_fill, side_windows, storey_plan
from .shops import room_cut, shopfront, shutter
from .scaffold import scaffolding

# ----------------------------------------------------------------------------------------------- what the blocks are made of
M("IW_Bldg_PilotisFloor", (1, 1, 1), T("PilotisFloor"), None, 0.1, note="clinic pilotis floor, bay numbers (W§3.3)")


# plain paints of the small parts
M("IW_Bldg_JointSeal", (0.52, 0.51, 0.48), None, None, 0.15, finish="rubber", note="sealed joints of a tiled wall: every floor, every 3 m")
M("IW_Bldg_JointDark", (0.17, 0.165, 0.16), None, None, 0.15, finish="rubber")
M("IW_Bldg_MilkGlass", (0.66, 0.71, 0.71), None, None, 0.75, note="milk glass in the gaps of a parapet")
M("IW_Bldg_SmokeGlass", (0.20, 0.215, 0.22), None, None, 0.85, note="smoked glass in the gaps of a parapet")
M("IW_Bldg_PartitionBoard", (0.83, 0.83, 0.80), None, None, 0.15, finish="render", note="board between two verandas, to be kicked in when it burns")
M("IW_Bldg_HatchSteel", (0.72, 0.74, 0.74), None, None, 0.4, 0.4, finish="alu", note="escape hatch in the floor of a veranda")
M("IW_Bldg_DoorSteelBrown", (0.33, 0.235, 0.18), None, None, 0.35, finish="steel_paint", note="steel doors of flats: one colour per block")
M("IW_Bldg_DoorSteelBeige", (0.72, 0.65, 0.52), None, None, 0.35, finish="steel_paint")
M("IW_Bldg_DoorSteelGreen", (0.16, 0.28, 0.24), None, None, 0.35, finish="steel_paint")
M("IW_Bldg_DoorSteelNavy", (0.15, 0.19, 0.28), None, None, 0.35, finish="steel_paint")
M("IW_Bldg_DoorSteelGrey", (0.50, 0.51, 0.51), None, None, 0.35, finish="steel_paint")
M("IW_Bldg_DoorWoodSkin", (0.45, 0.30, 0.18), None, None, 0.3, finish="wood", note="veneered door of a wooden flat")
M("IW_Bldg_GutterDark", (0.27, 0.27, 0.26), None, None, 0.2, finish="concrete", note="wet channel in the floor of a gallery")
M("IW_Bldg_RailCream", (0.82, 0.77, 0.62), None, None, 0.3, finish="steel_paint")
M("IW_Bldg_RailRust", (0.44, 0.25, 0.17), None, None, 0.12, finish="rust", note="red lead and rust of an old outside stair")
M("IW_Bldg_ExtinguisherRed", (0.72, 0.11, 0.08), None, None, 0.4, finish="steel_paint")
M("IW_Bldg_LetterBox", (0.68, 0.69, 0.69), None, None, 0.45, 0.5, finish="alu")
M("IW_Light_FlatLamp", (0.90, 0.91, 0.88), None, None, 0.4, emission=(0.92, 0.95, 0.86), note="ceiling lamps of galleries, stairs and entrances of flats: all alike, from dusk to dawn")
M("IW_Light_FlatLamp_Night", (0.90, 0.91, 0.88), None, None, 0.4, emission=(0.62, 0.64, 0.58), note="night gain is x2.0 instead of x1.3")

# looks of the walls (wall_looks.TONES): one finish costs a block one material, whatever its tones; so the parapets, bands and piers of a block share one or two finishes
_WALL = {"brown": "Tile45_Brown", "beige": "Tile45_Beige", "grey": "Tile45_Grey", "blue": "Tile45_Blue", "white": "Tile45_White", "dark": "Nicho_Dark", "tan": "Nicho_Tan", "umber_brick": "Nicho_Brown",
         "cream": "Lysin_Cream", "ivory": "Lysin_Ivory", "ochre": "Lysin_Ochre", "umber": "Lysin_Mocha", "sage": "Lysin_Sage", "greige": "Lysin_Greige", "paint_white": "Roller_White", "paint_ivory": "Roller_Ivory",
         "paint_grey": "Roller_Grey", "paint_mocha": "Roller_Mocha", "paint_mist": "Roller_Mist", "siding": "Groove_Grey", "siding_white": "Groove_White", "siding_navy": "Groove_Navy", "concrete": "Concrete_Painted"}
_TILED = ("brown", "beige", "grey", "blue", "white", "dark", "tan", "umber_brick")
FLOOR, UNDER = "IW_Bldg_Concrete", "IW_Bldg_Soffit"


def _wall(kind):
    return "IW_Bldg_W" + _WALL[kind]


# ----------------------------------------------------------------------------------------------- light: lit flats, lamps in a row
class _Home:
    """One flat: the household of windows.py, asked from both long sides of the block, so that the kitchen on the gallery and the living room on the veranda belong to the same people."""

    def __init__(self, k, i):
        self.h = CTX.notes.setdefault("homes", {}).setdefault(("flat", k, i), Home(("flat", k, i), "flat"))

    def pane(self, F, a, z, w, h, kind):
        """(material, recipe) for window(glass=...)."""
        STATS["windows"] += 1; lit, q = self.h.window(F, a, z, w, h, kind, False)
        return _count(lit, F, a, z), q


def _win(mb, F, a, z, w, h, r, home, kind="sash", **kw):
    """Window of a flat: what is behind it comes from its household. Returns (material, recipe) of the pane."""
    g = home.pane(F, a, z, w, h, kind); window(mb, F, a, z, w, h, r, small=kind in ("small", "frosted", "louver"), glass=g, kind=kind, **kw); return g


def _lay(P, uv, wuv_, light, when, n, m, wall):
    """A piece of light for the rims of this house (window_rims.py): corners in the order that looks at the light, uv 0 where it is brightest, 1 where it ends."""
    R = CTX.rims; picture, colour = rim_look(wall); b = len(R.V)
    R.V += [tuple(p) for p in P]; R.F.append(tuple(range(b, b + 4))); R.UV += uv; R.W += wuv_
    R.C += [tuple(min(1.0, v * c) for v, c in zip(light, colour)) + (when,)] * 4; R.N.append((n[0], n[1])); R.M.append(tuple(round(v, 3) for v in m)); R.mat.append(picture)


def _layer(what):
    """Distance of a piece of light from its wall: neighbours overlap, so they take turns (the kit's windows use 5.0 mm, stains 4.0 and 9.0 upwards)."""
    CTX.notes[what] = k = CTX.notes.get(what, 0) + 1; return 0.0063 if k % 2 else 0.0076


def _pool(mb, F, wall, a, z, rx, up, dn, light, when=0.5, lim=(0.0, 1e9), zlim=(0.0, 1e9)):
    """Light of a lamp on the wall behind it, round the openings."""
    if CTX.rims is None:
        return
    e = _layer("wall light")
    holes = holes_on(mb, F); m = F.P(a, z, 0.0)
    for x0, x1 in ((a - rx, a), (a, a + rx)):
        for z0, z1, h in ((z - dn, z, dn), (z, z + up, up)):
            q = (max(x0, lim[0]), min(x1, lim[1]), max(z0, zlim[0]), min(z1, zlim[1]))
            if h < 0.02 or q[1] - q[0] < 0.02 or q[3] - q[2] < 0.02:
                continue
            for p in window_rims.without(q, holes):
                c = ((p[0], p[2]), (p[1], p[2]), (p[1], p[3]), (p[0], p[3]))
                _lay([F.P(u, v, e) for u, v in c], [(abs(u - a) / rx, abs(v - z) / h) for u, v in c], [(F.o[0] * F.r[0] + F.o[1] * F.r[1] + u, v) for u, v in c], light, when, F.n, m, wall)


def _overhead(F, wall, a, d, z, ra, d0, d1, light, when=0.5, lim=(0.0, 1e9), rd=None):
    """Light under a slab at height z: round a lamp at (a, d), or (d = the wall) in front of a lit window."""
    if CTX.rims is None:
        return
    m = F.P(a, z - 0.4, 0.0); rd = rd or max(d1 - d, d - d0); ze = z - _layer("ceiling light")
    for x0, x1 in ((a - ra, a), (a, a + ra)):
        for e0, e1 in ((d0, d), (d, d1)):
            x0_, x1_ = max(x0, lim[0]), min(x1, lim[1])
            if e1 - e0 < 0.02 or x1_ - x0_ < 0.02:
                continue
            c = ((x0_, e0), (x1_, e0), (x1_, e1), (x0_, e1)); P = [F.P(u, ze, e) for u, e in c]
            uv = [(abs(u - a) / ra, abs(e - d) / rd) for u, e in c]; w = [(p[0], p[1]) for p in P]
            if newell(P)[2] > 0:
                P, uv, w = P[::-1], uv[::-1], w[::-1]
            _lay(P, uv, w, light, when, F.n, m, wall)


_LAMP = {"tube": (0.86, 0.95, 0.88), "warm": (1.0, 0.86, 0.62), "led": (0.95, 0.96, 0.98)}


def _lamp(dm, F, a, d, z, round_=True):
    """Lamp under a ceiling: a round glass of 28 cm, or the enamel strip with a tube."""
    if round_:
        n = 8; c = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n)]; lo, hi = 0.115, 0.145
        for i in range(n):
            j = (i + 1) % n
            q = [F.P(a + c[i][0] * hi, z, d + c[i][1] * hi), F.P(a + c[j][0] * hi, z, d + c[j][1] * hi), F.P(a + c[j][0] * lo, z - 0.075, d + c[j][1] * lo), F.P(a + c[i][0] * lo, z - 0.075, d + c[i][1] * lo)]
            dm.poly_n(q, add(mul(F.r, c[i][0] + c[j][0]), add(mul(F.n, c[i][1] + c[j][1]), (0, 0, -0.4))), "IW_Light_FlatLamp")
        dm.poly_n([F.P(a + x * lo, z - 0.075, d + y * lo) for x, y in c], (0, 0, -1), "IW_Light_FlatLamp")
    else:
        fbox(dm, F, a - 0.33, a + 0.33, z - 0.05, z, d - 0.045, d + 0.045, "IW_Bldg_SiteBoard", skip_back=False, extra_skip=[Z])
        fbox(dm, F, a - 0.29, a + 0.29, z - 0.085, z - 0.05, d - 0.02, d + 0.02, "IW_Light_FlatLamp", skip_back=False, extra_skip=[Z])


# ----------------------------------------------------------------------------------------------- slabs, parapets, rails
def _plate(mb, F, a0, a1, z, d0, d1, edge, th=0.20, floor=FLOOR, under=UNDER, ends=(True, True), front=True, groove=True):
    """Slab with its floor at z: floor, ceiling below, edges; a drip groove 50 mm behind the edge."""
    mb.poly_n([F.P(a0, z, d0), F.P(a1, z, d0), F.P(a1, z, d1), F.P(a0, z, d1)], Z, floor)
    mb.poly_n([F.P(a0, z - th, d0), F.P(a1, z - th, d0), F.P(a1, z - th, d1), F.P(a0, z - th, d1)], (0, 0, -1), under)
    if front:
        frect(mb, F, a0, a1, z - th, z, d1, edge)
    for a, s, on in ((a0, -1, ends[0]), (a1, 1, ends[1])):
        if on:
            mb.poly_n([F.P(a, z - th, d0), F.P(a, z - th, d1), F.P(a, z, d1), F.P(a, z, d0)], mul(F.r, s), edge)
    if groove:
        dmb(mb).poly_n([F.P(a0 + 0.02, z - th - 0.004, d1 - 0.075), F.P(a1 - 0.02, z - th - 0.004, d1 - 0.075), F.P(a1 - 0.02, z - th - 0.004, d1 - 0.05), F.P(a0 + 0.02, z - th - 0.004, d1 - 0.05)],
                       (0, 0, -1), "IW_Bldg_JointDark")


def _bars(mb, F, a0, a1, z0, z1, d, mat, pitch=0.125, w=0.014, solid=True, far=False):
    """Railing of upright bars: rails and posts belong to the house when somebody could fall (solid), the bars to the small parts. Nobody comes nearer than about 5 m to most of them:
    a bar has three sides, its flat one outwards; far (upper floors) = a flat steel of 22 mm, only its front and its back."""
    dm = dmb(mb); hm = mb if solid else dm; far = far or CTX.notes.get("far_rails", False)
    fbox(hm, F, a0, a1, z1 - 0.045, z1, d - 0.028, d + 0.028, mat, skip_back=False)
    fbox(hm, F, a0, a1, z0, z0 + 0.03, d - 0.015, d + 0.015, mat, skip_back=False)
    w = 0.022 if far else w; n = max(1, int(math.ceil((a1 - a0) / 1.7)))
    for i in range(n + 1):
        x = min(max(a0 + (a1 - a0) * i / n, a0 + 0.02), a1 - 0.02)
        fbox(hm, F, x - 0.02, x + 0.02, z0 - 0.09, z1 - 0.045, d - 0.02, d + 0.02, mat, skip_back=False, extra_skip=[Z])
    for q in slots(a1 - a0, 0.05, pitch):
        x, y0, y1 = a0 + q, z0 + 0.03, z1 - 0.045
        c = ((x - w / 2, d + w / 2), (x + w / 2, d + w / 2)) + (() if far else ((x, d - w * 0.6),))
        for i in range(len(c)):
            (u0, e0), (u1, e1) = c[i], c[(i + 1) % len(c)]
            dm.poly_n([F.P(u0, y0, e0), F.P(u1, y0, e1), F.P(u1, y1, e1), F.P(u0, y1, e0)], F.n if i == 0 else mul(F.n, -1) if far else add(mul(F.n, -0.3), mul(F.r, u0 + u1 - 2 * x)), mat)


def _parapet(mb, F, a0, a1, z, d, tile, band, gaps=(), top=1.14, low=-0.20, t=0.14, joints=True, coping="IW_Bldg_AluFrame", ends=(True, True)):
    """Closed parapet with its outer face at d: the plain band covers the slab edge, tiles stand on it, a metal coping. gaps = [(from, to, "milk" | "smoke" | "bars" | a rail paint)]."""
    dm = dmb(mb); zb = z + 0.09
    ex = [mul(F.r, s) for s, on in zip((-1, 1), ends) if not on]
    fbox(mb, F, a0, a1, z + low, zb, d - t, d + 0.018, band, skip_back=False, extra_skip=ex)
    x = a0; parts = []
    for g in sorted(gaps):
        parts.append((x, g[0])); x = g[1]
    parts.append((x, a1))
    for i, (p0, p1) in enumerate(parts):
        if p1 - p0 < 0.03:
            continue
        fbox(mb, F, p0, p1, zb, z + top, d - t, d, tile, skip_back=False, extra_skip=[(0, 0, -1), Z] + (ex if i in (0, len(parts) - 1) else []))
        bevel_slab(dm, F, p0 - (0.0 if i == 0 else 0.012), p1 + (0.0 if i == len(parts) - 1 else 0.012), z + top, z + top + 0.05, d - t - 0.02, d + 0.028, coping, bev=0.012)
        if joints:
            n = max(1, int(round((p1 - p0) / 2.1)))
            for k in range(1, n):
                q = p0 + (p1 - p0) * k / n
                frect(dm, F, q - 0.010, q + 0.010, zb + 0.002, z + top - 0.002, d + 0.004, "IW_Bldg_JointSeal")
    for g0, g1, kind in gaps:
        if kind in ("milk", "smoke"):
            fr = "IW_Bldg_AluFrame" if kind == "milk" else "IW_Bldg_SteelDark"; e = d - t / 2
            fbox(mb, F, g0, g1, z + 0.13, z + top - 0.06, e - 0.006, e + 0.006, "IW_Bldg_MilkGlass" if kind == "milk" else "IW_Bldg_SmokeGlass", skip_back=False)
            for q0, q1, c0, c1 in ((g0, g1, z + top - 0.06, z + top - 0.005), (g0, g1, zb, z + 0.13), (g0, g0 + 0.035, z + 0.13, z + top - 0.06), (g1 - 0.035, g1, z + 0.13, z + top - 0.06)):
                fbox(dm, F, q0, q1, c0, c1, e - 0.025, e + 0.025, fr, skip_back=False)
        else:
            _bars(mb, F, g0, g1, zb + 0.07, z + top - 0.01, d - t / 2, "IW_Bldg_AluFrame" if kind == "bars" else kind)


def _joints(mb, F, a0, a1, z0, z1, levels, every=3.2, dark=False):
    """Net of sealed joints on a tiled wall: level at every floor, upright every 3 to 4 m, interrupted by the openings. 24 mm wide (15 in truth): the picture filter eats less."""
    dm = dmb(mb); hs = holes_on(mb, F); mat = "IW_Bldg_JointDark" if dark else "IW_Bldg_JointSeal"

    def line(lo, hi, cuts):
        x = lo; out = []
        for c0, c1 in sorted(cuts) + [(hi, hi)]:
            if c0 - x > 0.04:
                out.append((x, c0))
            x = max(x, c1)
        return out
    n = max(1, int(round((a1 - a0) / every)))
    for i in range(1, n):
        a = a0 + (a1 - a0) * i / n
        for h in hs:                                                        # beside an opening, not through it
            if h[0] - 0.05 < a < h[1] + 0.05 and h[3] - h[2] > 0.3:
                a = h[0] - 0.06 if a - h[0] < h[1] - a else h[1] + 0.06
                break
        for q0, q1 in line(z0, z1, [(h[2], h[3]) for h in hs if h[0] - 0.02 < a < h[1] + 0.02]):
            frect(dm, F, a - 0.012, a + 0.012, q0, q1, 0.009, mat)
    for z in levels:
        if z0 + 0.1 < z < z1 - 0.1:
            for q0, q1 in line(a0, a1, [(h[0], h[1]) for h in hs if h[2] - 0.02 < z < h[3] + 0.02]):
                frect(dm, F, q0, q1, z - 0.012, z + 0.012, 0.012, mat)


def _downpipe(dm, F, a, z0, z1, d, mat="IW_Bldg_PipeGrey", r=0.040, hopper=True):
    tube(dm, [F.P(a, z1, d), F.P(a, z0 + 0.10, d)] + ([F.P(a, z0 + 0.02, d + 0.10)] if z0 < 0.2 else []), r, mat, sides=7)
    z = z0 + 0.7
    while z < z1 - 0.3:
        fbox(dm, F, a - r - 0.012, a + r + 0.012, z, z + 0.028, 0.0 if d < 0.2 else d - r - 0.012, d + r + 0.012, mat, skip_back=d < 0.2); z += 1.45
    if hopper:
        fbox(dm, F, a - 0.10, a + 0.10, z1 - 0.02, z1 + 0.20, 0.0 if d < 0.2 else d - 0.08, d + 0.08, mat, skip_back=False)
    FILL["rainpipes"] += 1


# ----------------------------------------------------------------------------------------------- doors and what hangs beside them
def _flat_door(mb, F, a, z, mat, side, r, w=0.85, h=2.0, wood=False, near=True):
    """Steel door of a flat, 60 mm back in its frame: slot for letters, lever, spy hole, closer, the plate with the number (blank), bell. side = +1 when the hinges are on the right.
    near = False on the upper floors: without spy hole, closer arm and the depth of the small plates."""
    dm = dmb(mb); a0, a1 = a - w / 2, a + w / 2; f = 0.045
    ofs = 0.0 if cut(mb, F, a0 - f, a1 + f, z, z + h + f) else 0.085
    frame = "IW_Bldg_AluFrame" if wood else mat
    for q0, q1, c0, c1 in ((a0 - f, a1 + f, z + h, z + h + f), (a0 - f, a0, z, z + h), (a1, a1 + f, z, z + h)):
        fbox(dm, F, q0, q1, c0, c1, ofs - 0.10, ofs + 0.022, frame)
    frect(mb, F, a0, a1, z + 0.012, z + h, ofs - 0.055, mat)
    fbox(dm, F, a0, a1, z, z + 0.018, ofs - 0.10, ofs + 0.03, "IW_Bldg_SteelGrey")
    e = ofs - 0.055; lk = a - side * (w / 2 - 0.085)
    if wood:                                                                  # two raised fields and a small pane
        for c0, c1 in ((0.16, 0.92), (1.08, 1.55)):
            fbox(dm, F, a0 + 0.10, a1 - 0.10, z + c0, z + c1, e, e + 0.010, mat, extra_skip=() if near else [Z, (0, 0, -1)])
        frect(dm, F, a0 + 0.20, a1 - 0.20, z + 1.66, z + 1.86, e + 0.004, "IW_Bldg_MilkGlass")
    bx = a - side * (w / 2 + 0.17)
    if not near:
        for q0, q1, c0, c1, ee in ((a - 0.15, a + 0.15, 0.93, 0.99, e + 0.005), (lk - 0.025, lk + 0.025, 0.88, 1.10, e + 0.009), (bx - 0.045, bx + 0.045, 1.27, 1.40, 0.010), (bx - 0.055, bx + 0.055, 1.55, 1.62, 0.008)):
            frect(dm, F, q0, q1, z + c0, z + c1, ee, "IW_Bldg_AluFrame" if ee < 0.009 or ee > 0.0101 else "IW_Bldg_SiteBoard")
        fbox(dm, F, min(lk, lk + side * 0.12), max(lk, lk + side * 0.12), z + 1.003, z + 1.027, e + 0.040, e + 0.060, "IW_Bldg_AluFrame", skip_back=False)
        if not wood:
            hx = a + side * (w / 2 - 0.22)
            fbox(dm, F, hx - 0.11, hx + 0.11, z + h - 0.10, z + h - 0.045, e, e + 0.05, "IW_Bldg_AluFrame")
        return
    fbox(dm, F, a - 0.15, a + 0.15, z + 0.93, z + 0.99, e, e + 0.012, "IW_Bldg_AluFrame")                       # letters
    fbox(dm, F, lk - 0.025, lk + 0.025, z + 0.88, z + 1.10, e, e + 0.012, "IW_Bldg_AluFrame")
    fbox(dm, F, min(lk, lk + side * 0.12), max(lk, lk + side * 0.12), z + 1.005, z + 1.025, e + 0.045, e + 0.060, "IW_Bldg_AluFrame", skip_back=False)
    fbox(dm, F, lk - 0.012, lk + 0.012, z + 1.00, z + 1.03, e + 0.012, e + 0.050, "IW_Bldg_AluFrame")
    if not wood:
        fbox(dm, F, a - 0.012, a + 0.012, z + 1.49, z + 1.514, e, e + 0.008, "IW_Bldg_SteelDark")               # spy hole
        hx = a + side * (w / 2 - 0.22)
        fbox(dm, F, hx - 0.11, hx + 0.11, z + h - 0.10, z + h - 0.045, e, e + 0.05, "IW_Bldg_AluFrame")          # closer with its arm
        pipe4(dm, F.P(hx, z + h - 0.03, e + 0.03), F.P(hx - side * 0.24, z + h + 0.01, ofs + 0.015), 0.016, "IW_Bldg_AluFrame")
    fbox(dm, F, bx - 0.045, bx + 0.045, z + 1.27, z + 1.40, 0.0, 0.022, "IW_Bldg_SiteBoard")                    # bell
    fbox(dm, F, bx - 0.055, bx + 0.055, z + 1.55, z + 1.62, 0.0, 0.010, "IW_Bldg_Nameplate")


def _closet(mb, F, a, z, mat, w=0.60, h=1.96):
    """Door of the pipe shaft beside every flat: meters behind it, air slots above and below, a small pane before the water meter."""
    dm = dmb(mb); a0, a1 = a - w / 2, a + w / 2
    for q0, q1, c0, c1 in ((a0, a1, z + h - 0.03, z + h), (a0, a1, z + 0.02, z + 0.05), (a0, a0 + 0.03, z + 0.05, z + h - 0.03), (a1 - 0.03, a1, z + 0.05, z + h - 0.03)):
        fbox(dm, F, q0, q1, c0, c1, 0.0, 0.022, mat)
    frect(dm, F, a0 + 0.03, a1 - 0.03, z + 0.05, z + h - 0.03, 0.0125, mat)
    for c in (0.14, 0.18, 0.22, h - 0.22, h - 0.18, h - 0.14):
        frect(dm, F, a0 + 0.10, a1 - 0.10, z + c, z + c + 0.018, 0.016, "IW_Bldg_SteelDark")
    fbox(dm, F, a1 - 0.10, a1 - 0.06, z + 0.95, z + 1.02, 0.0125, 0.026, "IW_Bldg_AluFrame")
    frect(dm, F, a0 + 0.12, a0 + 0.30, z + 1.18, z + 1.34, 0.016, "IW_Bldg_SteelDark")


def _heater(mb, F, a, z, meter=1, near=True):
    """Gas water heater on the wall of the gallery, its pipe cover, the gas meter beside it."""
    dm = dmb(mb)
    if near:
        bevel_slab(dm, F, a - 0.17, a + 0.17, z + 1.12, z + 1.66, 0.0, 0.17, "IW_Bldg_ACBody", bev=0.012)
    else:
        fbox(dm, F, a - 0.17, a + 0.17, z + 1.12, z + 1.66, 0.0, 0.17, "IW_Bldg_ACBody")
    frect(dm, F, a - 0.12, a + 0.12, z + 1.57, z + 1.61, 0.174, "IW_Bldg_SteelDark")
    fbox(dm, F, a - 0.14, a + 0.14, z + 0.72, z + 1.12, 0.0, 0.11, "IW_Bldg_ACBody")
    for dx, m in ((-0.08, "IW_Bldg_PipeGrey"), (0.0, "IW_Bldg_SteelBrown"), (0.08, "IW_Bldg_PipeGrey"))[:3 if near else 2]:
        tube(dm, [F.P(a + dx, z + 0.72, 0.05), F.P(a + dx, z, 0.05)], 0.012, m, sides=4)
    am = a + 0.40 * meter
    fbox(dm, F, am - 0.10, am + 0.10, z + 0.55, z + 0.80, 0.03, 0.16, "IW_Bldg_SteelGrey", skip_back=False)
    frect(dm, F, am - 0.055, am + 0.055, z + 0.69, z + 0.745, 0.164, "IW_Bldg_SteelDark")
    tube(dm, [F.P(am - 0.05, z + 0.80, 0.09), F.P(am - 0.05, z + 0.98, 0.09), F.P(a + 0.12 * meter, z + 0.98, 0.06)], 0.013, "IW_Bldg_SteelGrey", sides=4)
    tube(dm, [F.P(am + 0.05, z + 0.55, 0.09), F.P(am + 0.05, z, 0.09)], 0.013, "IW_Bldg_SteelGrey", sides=4)


def _cooler(mb, F, a, z, d0=0.10, top=None):
    """Outdoor unit on an upper floor, seen from the street through bars: the box of fittings.acunit in 60 instead of 340 triangles, with its line in a duct up the wall."""
    dm = dmb(mb); b = "IW_Bldg_ACBody"; k = "IW_Bldg_SteelDark"; fd = d0 + 0.26; cx, cz, r = a - 0.07, z + 0.29, 0.20
    fbox(dm, F, a - 0.36, a + 0.36, z + 0.03, z + 0.58, d0, fd, b, skip_back=d0 < 0.05)
    dm.poly_n([F.P(cx + r * math.cos(math.pi * i / 6), cz + r * math.sin(math.pi * i / 6), fd + 0.004) for i in range(12)], F.n, k)
    for q in (-0.12, -0.06, 0.0, 0.06, 0.12):
        w = math.sqrt(r * r - q * q); frect(dm, F, cx - w, cx + w, cz + q - 0.005, cz + q + 0.005, fd + 0.009, "IW_Bldg_PipeGrey")
    for q in (0.12, 0.19, 0.26, 0.33):
        frect(dm, F, a + 0.18, a + 0.33, z + q, z + q + 0.014, fd + 0.004, k)
    for q in (-0.27, 0.20):
        fbox(dm, F, a + q, a + q + 0.09, z, z + 0.03, d0 + 0.02, fd - 0.02, k, skip_back=False, extra_skip=[Z])
    if top:
        fbox(dm, F, a + 0.40, a + 0.46, z + 0.12, top, 0.0, 0.055, "IW_Bldg_PipeIvory"); fbox(dm, F, a + 0.36, a + 0.40, z + 0.12, z + 0.17, 0.0 + d0 + 0.04, d0 + 0.10, "IW_Bldg_PipeIvory", skip_back=False)
    FILL["ac_units"] = FILL.get("ac_units", 0) + 1


def _become(m, to):
    """Faces of a mesh change their material, {old: new}; the old one goes from its list (and from its index, so that what is built later still finds its own)."""
    for a, b in to.items():
        if a in m.mats and b in m.mats:
            i, j = m.mats.index(a), m.mats.index(b); m.MI[:] = [(k if k < i else k - 1) for k in (j if k == i else k for k in m.MI)]; m.mats.pop(i)
    m._mi = {n: i for i, n in enumerate(m.mats)}


def _few_cloths(mb, day=2, always=1):
    """Every colour of washing is a material of its own (it swings): a block of flats keeps `day` + `always` of them."""
    dm = dmb(mb); days = sorted((m for m in dm.mats if m.startswith("IW_Bldg_ClothDay")), key=lambda m: not m.endswith("White")); rest = [m for m in dm.mats if m.startswith("IW_Bldg_Cloth") and m not in days]
    for ms, n in ((days, day), (rest, always)):
        _become(dm, {m: ms[j % n] for j, m in enumerate(ms[n:], n)})


def _bedding(mb, F, a, z_top, d0, d1, r):
    """Quilt aired over a parapet or a rail (d0 = its inner, d1 = its outer face): it hangs 0.7 to 0.95 m outside, a hand's breadth inside, thick over the edge, its lower hem not
    straight, its middle fuller than its sides. White, and by day only, like the washing."""
    dm = dmb(mb); w = r.choice((0.95, 1.0, 1.35)) / 2; m = "IW_Bldg_ClothDayWhite"; lo, li, lean = r.uniform(0.70, 0.92), r.uniform(0.25, 0.4), r.uniform(-0.05, 0.05); e = 0.055
    at = ((-1.0, 0.0, 0.018), (-0.35, 0.018, -0.006), (0.40, 0.010, 0.012), (1.0, -0.004, -0.02))      # column: place, how full, how much longer
    def ring(k):
        u, full, more = k; q = lean * u; x = a + w * u
        P = [(d1 + 0.012, z_top - lo - more + q), (d1 + e * 0.8 + full, z_top - lo - more + q + 0.02), (d1 + e + full, z_top - lo * 0.45), (d1 + e * 0.9, z_top - 0.01), (d1 + 0.01, z_top + e), (d0 - 0.01, z_top + e),
             (d0 - e, z_top - 0.02), (d0 - e, z_top - li), (d0 - 0.012, z_top - li)]
        return [F.P(x + 0.012 * u * (i in (0, 1)), v, d) for i, (d, v) in enumerate(P)], P
    R = [ring(k) for k in at]
    for (A, P), (B, _) in zip(R, R[1:]):
        for i in range(len(P) - 1):
            (u0, v0), (u1, v1) = P[i], P[i + 1]
            dm.poly_n([A[i], B[i], B[i + 1], A[i + 1]], add(mul(F.n, v1 - v0), (0, 0, u0 - u1)), m)
    for (A, P), s in ((R[0], -1), (R[-1], 1)):
        x = a + w * s; c1, c0 = F.P(x, z_top + 0.008, d1 + 0.012), F.P(x, z_top + 0.008, d0 - 0.012)
        for q in ([A[0], A[1], A[2], c1], [A[2], A[3], A[4], c1], [c1, A[4], A[5], c0], [c0, A[5], A[6], A[7]], [c0, A[7], A[8]]):
            dm.poly_n(q, mul(F.r, s), m)
    FILL["bedding"] = FILL.get("bedding", 0) + 1


def _washer(mb, F, a, z, d0=0.06):
    """Washing machine on the gallery of an old block, its hose on the tap."""
    dm = dmb(mb)
    fbox(dm, F, a - 0.28, a + 0.28, z + 0.06, z + 0.86, d0, d0 + 0.54, "IW_Bldg_SiteBoard", skip_back=False)
    fbox(dm, F, a - 0.24, a + 0.24, z, z + 0.06, d0 + 0.03, d0 + 0.51, "IW_Bldg_SteelDark", skip_back=False)
    fbox(dm, F, a - 0.28, a + 0.28, z + 0.86, z + 0.96, d0, d0 + 0.14, "IW_Bldg_SiteBoardGrey", skip_back=False)
    fbox(dm, F, a - 0.25, a + 0.25, z + 0.86, z + 0.875, d0 + 0.15, d0 + 0.52, "IW_Bldg_SiteBoardGrey", skip_back=False)
    tube(dm, [F.P(a - 0.2, z + 0.9, d0), F.P(a - 0.2, z + 1.2, 0.03)], 0.014, "IW_Bldg_SteelGrey", sides=4)


def _bicycle(dm, F, a, d, z, r, along=1):
    """City bicycle on its stand, wheels in the plane along the facade: rims and tyres, frame, basket, saddle, mudguards."""
    pm = r.choice(("IW_Bldg_ExtinguisherRed", "IW_Bldg_SteelGrey", "IW_Bldg_DoorSteelNavy", "IW_Bldg_SiteBoard", "IW_Bldg_DoorSteelGreen")); s = along; lean = r.uniform(0.03, 0.09)

    def P(x, y):
        return F.P(a + s * x, z + y, d + lean * y)
    for cx in (-0.52, 0.52):
        ring = [P(cx + 0.31 * math.cos(2 * math.pi * i / 10), 0.325 + 0.31 * math.sin(2 * math.pi * i / 10)) for i in range(11)]
        for p, q in zip(ring, ring[1:]):
            pipe4(dm, p, q, 0.032, "IW_Bldg_SteelDark")
        for i in (1, 5):
            pipe4(dm, P(cx, 0.325), ring[i], 0.006, "IW_Bldg_AluFrame")
    for p, q, w, m in ((P(-0.52, 0.325), P(-0.10, 0.27), 0.022, pm), (P(-0.10, 0.27), P(0.36, 0.62), 0.032, pm), (P(-0.10, 0.27), P(-0.22, 0.80), 0.028, pm), (P(-0.52, 0.325), P(-0.19, 0.68), 0.018, pm),
                       (P(0.52, 0.325), P(0.34, 0.95), 0.026, pm), (P(0.34, 0.97), P(0.18, 1.03), 0.02, "IW_Bldg_AluFrame"), (P(-0.30, 0.83), P(-0.10, 0.86), 0.10, "IW_Bldg_SteelDark"),
                       (P(-0.68, 0.64), P(-0.30, 0.66), 0.05, "IW_Bldg_AluFrame")):
        pipe4(dm, p, q, w, m)
    b = P(0.55, 0.0)
    dm_o = F.P(a + s * 0.42, z + 0.72, d - 0.13 + lean * 0.8)
    obox(dm, dm_o, mul(F.r, s * 0.32), mul(F.n, 0.28), (0, 0, 0.22), "IW_Bldg_SteelGrey", skip=[Z])
    return b


# ----------------------------------------------------------------------------------------------- outside stairs
class _Bay:
    """Stair bay: s from the outer side of the house inwards, t from the outer edge of the gallery inwards."""

    def __init__(self, o, es, et, w=2.6, g=1.3, depth=4.4):
        self.o, self.es, self.et, self.w, self.g, self.depth = o, es, et, w, g, depth

    def P(self, s, t, z):
        return (self.o[0] + self.es[0] * s + self.et[0] * t, self.o[1] + self.es[1] * s + self.et[1] * t, z)

    def V(self, s, t, z):
        return (self.es[0] * s + self.et[0] * t, self.es[1] * s + self.et[1] * t, z)

    def quad(self, mb, pts, n, mat):
        mb.poly_n([self.P(*p) for p in pts], self.V(*n), mat)

    def box(self, mb, s0, s1, t0, t1, z0, z1, mat, skip=""):
        for k, pts, n in (("s", ((s0, t0, z0), (s0, t1, z0), (s0, t1, z1), (s0, t0, z1)), (-1, 0, 0)), ("S", ((s1, t0, z0), (s1, t1, z0), (s1, t1, z1), (s1, t0, z1)), (1, 0, 0)),
                          ("t", ((s0, t0, z0), (s1, t0, z0), (s1, t0, z1), (s0, t0, z1)), (0, -1, 0)), ("T", ((s0, t1, z0), (s1, t1, z0), (s1, t1, z1), (s0, t1, z1)), (0, 1, 0)),
                          ("z", ((s0, t0, z0), (s1, t0, z0), (s1, t1, z0), (s0, t1, z0)), (0, 0, -1)), ("Z", ((s0, t0, z1), (s1, t0, z1), (s1, t1, z1), (s0, t1, z1)), (0, 0, 1))):
            if k not in skip:
                self.quad(mb, pts, n, mat)

    def prism(self, mb, s0, s1, tz, mat, skip=""):
        """Convex outline in (t, z), thick from s0 to s1."""
        n = len(tz); ct, cz = sum(p[0] for p in tz) / n, sum(p[1] for p in tz) / n
        for s, k, q in ((s0, -1, "s"), (s1, 1, "S")):
            if q not in skip:
                self.quad(mb, [(s, t, z) for t, z in tz], (k, 0, 0), mat)
        for i in range(n):
            (t0, z0), (t1, z1) = tz[i], tz[(i + 1) % n]; nt, nz = z1 - z0, -(t1 - t0)
            if nt * ((t0 + t1) / 2 - ct) + nz * ((z0 + z1) / 2 - cz) < 0:
                nt, nz = -nt, -nz
            self.quad(mb, [(s0, t0, z0), (s1, t0, z0), (s1, t1, z1), (s0, t1, z1)], (0, nt, nz), mat)

    def face(self, out="s"):
        """Facade of the outer side (s = 0) as one sees it from outside."""
        a = self.P(0, 0, 0); b = self.P(0, self.depth, 0); n = self.V(-1, 0, 0)
        r = (-n[1], n[0], 0.0)
        o = a if dot(sub(b, a), r) > 0 else b
        return Fa(o, r, n, self.depth), dot(sub(b, a), r) > 0


def _flight(S, mb, s0, s1, t0, t1, z0, z1, n, kind, rail, edge):
    """n risers from (t0, z0) to the edge of the next landing at (t1, z1): in concrete with a sawtooth underside line, in steel with open treads between two stringers."""
    dm = dmb(mb); g = 1 if t1 > t0 else -1; dt, r = (t1 - t0) / (n - 1), (z1 - z0) / n; k = r / dt
    zs = lambda t: z0 + r + k * (t - t0)                                      # line over the noses
    if kind == "rc":
        for i in range(n):
            t, z = t0 + dt * i, z0 + r * i
            S.quad(mb, [(s0, t, z), (s1, t, z), (s1, t, z + r), (s0, t, z + r)], (0, -g, 0), FLOOR)
            if i < n - 1:
                S.quad(mb, [(s0, t, z + r), (s1, t, z + r), (s1, t + dt, z + r), (s0, t + dt, z + r)], (0, 0, 1), FLOOR)
                S.quad(dm, [(s0 + 0.03, t + 0.03 * g, z + r + 0.004), (s1 - 0.03, t + 0.03 * g, z + r + 0.004), (s1 - 0.03, t + 0.065 * g, z + r + 0.004), (s0 + 0.03, t + 0.065 * g, z + r + 0.004)], (0, 0, 1), "IW_Bldg_SteelDark")
                for s, q in ((s0, -1), (s1, 1)):
                    S.quad(mb, [(s, t, zs(t) - 0.26), (s, t + dt, zs(t + dt) - 0.26), (s, t + dt, z + r), (s, t, z + r)], (q, 0, 0), UNDER)
        S.quad(mb, [(s0, t0, zs(t0) - 0.26), (s1, t0, zs(t0) - 0.26), (s1, t1, zs(t1) - 0.26), (s0, t1, zs(t1) - 0.26)], (0, 0, -1), UNDER)
    else:
        for s in (s0, s1 - 0.04):
            S.prism(mb if s == s0 else dm, s, s + 0.04, [(t0 - 0.05 * g, zs(t0) - r - 0.16), (t1, zs(t1) - 0.24), (t1, zs(t1) + 0.02), (t0 - 0.05 * g, zs(t0) - r + 0.06)], rail)
        for i in range(n - 1):
            t, z = t0 + dt * i, z0 + r * (i + 1)
            S.box(mb, s0 + 0.04, s1 - 0.04, min(t - 0.02 * g, t + dt), max(t - 0.02 * g, t + dt), z - 0.045, z, edge)
        S.quad(mb, [(s0 + 0.04, t1, z1 - r - 0.02), (s1 - 0.04, t1, z1 - r - 0.02), (s1 - 0.04, t1, z1), (s0 + 0.04, t1, z1)], (0, -g, 0), edge)
    return zs


def _slope_rail(S, mb, s, t0, t1, zs, mat, bars=True, h=0.95, far=False):
    """Hand rail along a flight at s: tubes and posts of the house, upright bars of the small parts."""
    dm = dmb(mb)
    for q, w in ((h, 0.040), (0.50, 0.026), (0.10, 0.026)) if not far else ((h, 0.040), (0.10, 0.026)):
        pipe4(mb if q > 0.3 else dm, S.P(s, t0, zs(t0) + q), S.P(s, t1, zs(t1) + q), w, mat)
    for t in (t0, t1):
        S.box(mb, s - 0.02, s + 0.02, t - 0.02, t + 0.02, zs(t) - 0.12, zs(t) + h, mat, "zZ")
    if bars:
        n = int(abs(t1 - t0) / 0.125)
        for i in range(1, n):
            t = t0 + (t1 - t0) * i / n
            if far:
                S.box(dm, s - 0.004, s + 0.004, t - 0.011, t + 0.011, zs(t) + 0.10, zs(t) + h - 0.02, mat, "zZtT")
            else:
                S.box(dm, s - 0.007, s + 0.007, t - 0.007, t + 0.007, zs(t) + 0.10, zs(t) + h - 0.02, mat, "zZ")


def _stair(mb, S, fl, sh, top, sp, straight, homes_light):
    """Outside stair of a block from the ground to its last gallery. RC: closed parapets that follow the steps, a slab at every half storey, corner piers. Steel: stringers, treads, tubes and bars,
    posts, a plastic roof. straight = the first storey is one long flight on the outer side (the entrance passage runs beside it from the street to the gallery behind)."""
    dm = dmb(mb); rc = sp["stair"] == "rc"; tile, band = _wall(sp["tile"]), _wall(sp["band"]); rail = sp.get("rail", "IW_Bldg_SteelGrey"); st = len(fl)
    g, d, w = S.g, S.depth, S.w; tl = d - 1.1; lanes = [(0.14, 1.22), (1.38, w - 0.06)]; edge = "IW_Bldg_SteelGrey" if not rc else FLOOR
    kind = "rc" if rc else "steel"
    for k in range(st - 1):
        za, zb = fl[k], fl[k] + sh; zm = za + sh / 2
        if k == 0 and straight:
            t0 = g + 0.25 * 16
            zs = _flight(S, mb, *lanes[0], t0, g, za, zb, 17, kind, rail, edge)
            if rc:
                S.prism(mb, 0.0, 0.14, [(t0 + 0.02, 0.0), (g, 0.0), (g, zb + 1.14), (t0 + 0.02, za + 1.10)], tile)
            else:
                _slope_rail(S, mb, 0.10, t0, g, zs, rail)
            _slope_rail(S, mb, lanes[0][1] + 0.05, t0, g, zs, rail if not rc else "IW_Bldg_AluFrame", far=True)
            continue
        a, b = (lanes if not straight else lanes[::-1])
        za_ = _flight(S, mb, *a, g, tl, za, zm, 9, kind, rail, edge)
        zb_ = _flight(S, mb, *b, tl, g, zm, zb, 9, kind, rail, edge)
        # landing half a storey up
        if rc:
            S.box(mb, 0.02, w, tl, d - 0.12, zm - 0.18, zm, FLOOR, "z")
            S.quad(mb, [(0.0, tl, zm - 0.18), (w, tl, zm - 0.18), (w, d - 0.12, zm - 0.18), (0.0, d - 0.12, zm - 0.18)], (0, 0, -1), UNDER)
            S.box(mb, 0.0, w, d - 0.12, d, zm - 0.24, zm + 1.10, tile, "")
            S.box(dm, -0.02, w, d - 0.14, d + 0.02, zm + 1.10, zm + 1.15, "IW_Bldg_AluFrame", "")
            S.box(mb, 0.0, 0.12, tl, d - 0.12, zm - 0.24, zm + 1.10, tile, "T")
            S.box(dm, -0.02, 0.14, tl, d - 0.14, zm + 1.10, zm + 1.15, "IW_Bldg_AluFrame", "T")
            zs, (l0, l1) = (za_, (g, tl)) if not straight else (zb_, (tl, g))   # the flight on the outer side carries the sloping parapet
            lo0, lo1 = zs(l0) - 0.34, zs(l1) - 0.34; foot = [(l0, lo0)] if lo0 >= za else [(l0, za), (l0 + (l1 - l0) * (za - lo0) / (lo1 - lo0), za)]      # it stands on the floor, not in it
            S.prism(mb, 0.0, 0.12, foot + [(l1, lo1), (l1, zs(l1) + 0.94), (l0, zs(l0) + 0.94)], tile)
            S.prism(dm, -0.02, 0.14, [(l0, zs(l0) + 0.94), (l1, zs(l1) + 0.94), (l1, zs(l1) + 0.99), (l0, zs(l0) + 0.99)], "IW_Bldg_AluFrame")
            for zq, lane, (l0, l1) in ((za_, a, (g, tl)), (zb_, b, (tl, g))):
                s = lane[1] + 0.05 if lane[0] < 1 else lane[0] - 0.05
                _slope_rail(S, mb, s, l0, l1, zq, "IW_Bldg_AluFrame", bars=False)
        else:
            S.box(mb, 0.02, w - 0.02, tl, d - 0.02, zm - 0.05, zm, edge)
            for q in ((0.02, w - 0.02, tl + 0.006, tl + 0.06), (0.02, w - 0.02, d - 0.08, d - 0.02), (0.02, 0.08, tl + 0.06, d - 0.08)):
                S.box(dm, *q, zm - 0.22, zm - 0.05, rail)
            for zq, lane, (l0, l1) in ((za_, a, (g, tl)), (zb_, b, (tl, g))):
                out = lane[0] < 1
                _slope_rail(S, mb, lane[0] if out else lane[1] - 0.02, l0, l1, zq, rail, bars=out, far=k > 0)
                _slope_rail(S, mb, lane[1] + 0.02 if out else lane[0] - 0.02, l0, l1, zq, rail, bars=False)
            Fo, fwd = S.face(); x0, x1 = (tl, d - 0.04) if fwd else (0.04, d - tl)
            _bars(mb, Fo, x0, x1, zm + 0.10, zm + 1.05, -0.05, rail, far=k > 0)
            Fb = Fa(S.P(0.0 if not fwd else w, d, 0), S.V(1 if not fwd else -1, 0, 0), S.V(0, 1, 0), w)
            _bars(mb, Fb, 0.05, w - 0.05, zm + 0.10, zm + 1.05, -0.05, rail, far=True)
    # piers or posts at the outer corners
    if rc:
        S.box(mb, -0.012, 0.30, d - 0.30, d + 0.012, 0.0, top, tile, "zZ")
    else:
        for s, t in ((0.06, d - 0.06), (w - 0.08, d - 0.06), (0.06, 0.06), (0.06, g + 0.02)):
            S.box(mb, s - 0.05, s + 0.05, t - 0.05, t + 0.05, 0.0, top, rail, "zZ")
            S.box(dm, s - 0.12, s + 0.12, t - 0.12, t + 0.12, 0.0, 0.02, rail, "z")


# ----------------------------------------------------------------------------------------------- the two long sides
def _gallery(mb, F, W, core, bay, fl, sh, sp, units, homes, r, near, g=1.3):
    """Gallery side. F = plane of the door wall over the whole length of the block (d = g is the outer edge), core = part of it with flats, bay = part with the stair, units = [(from, to)]."""
    dm = dmb(mb); st = len(fl); tile, band, inner = _wall(sp["tile2"]), _wall(sp["band"]), _wall(sp["inner"]); lamp = _LAMP[sp["lamp"]]
    bars = sp["gallery"] == "bars"; rail = sp.get("rail", "IW_Bldg_AluFrame")
    out0, out1 = min(core[0], bay[0]), max(core[1], bay[1])
    s0, s1, sd = sp.get("stand", (core[0], core[0], g))                        # where the layout's bicycle shelter stands the floor is not so deep
    for q0, q1, d in ((core[0] + 0.012, s0, g), (max(s0, core[0] + 0.012), s1, sd), (max(s1, core[0] + 0.012), core[1] - 0.012, g)):
        if q1 - q0 > 0.02:
            fbox(mb, F, q0, q1, 0.0, fl[0], 0.0, d, FLOOR, extra_skip=[(0, 0, -1)])
    for k, z in enumerate(fl):
        zt = z + sh - 0.20
        for i, (u0, u1) in enumerate(units):
            h = homes[k][i]; uw = u1 - u0; odd = i % 2; f = (lambda q: u1 - q) if odd else (lambda q: u0 + q); side = 1 if odd else -1      # noqa: B023
            da, wa = f(sp.get("door_at", 0.28) * uw), f(sp.get("kitchen_at", 0.72) * uw)
            _flat_door(mb, F, da, z, sp["door"], -side, r, near=k == 0)
            _win(mb, F, wa, z + 1.1, 0.9, 0.85, r, h, "small", grille=True)
            lo, hi = sorted((da + side * -0.50, wa + side * 0.55)); mid, free = (lo + hi) / 2, hi - lo      # between door and window
            if sp["service"] == "closet" and free > 0.7:
                _closet(mb, F, mid, z, sp["door"], w=min(0.62, free - 0.12))
            elif sp["service"] == "heater" and free > 0.65:
                q = f(uw - 0.55) if (k == 0 and i == sp.get("clear_unit", -1)) else mid - side * 0.10
                _heater(mb, F, q, z, meter=-side if abs(q - mid) < 0.2 else side, near=k == 0)
            _lamp(dm, F, da, 0.72, zt, round_=sp["lamp"] != "tube")
            if near:
                _pool(mb, F, inner, da, z + 1.95, min(1.7, uw * 0.45), sh - 2.16, 1.9, [0.62 * v for v in lamp], lim=(core[0], core[1]), zlim=(z, zt))
                _overhead(F, UNDER, da, 0.72, zt, 1.5, 0.0, g - 0.15, [0.95 * v for v in lamp], lim=(out0, out1))
            if r.random() < (0.30 if k == 0 else 0.10) and (k == 0 or not bars) and not sp.get("cover"):                       # what stands beside a door
                q = da + side * 0.72
                if core[0] + 0.3 < q < core[1] - 0.3:
                    pot_plant(dm, F, q, z + 0.003, 0.22, r)
            elif r.random() < 0.3:
                q = da + side * 0.62                                          # umbrella on the bars of the window, a delivery box
                fbox(dm, F, q - 0.16, q + 0.16, z, z + 0.22, 0.05, 0.31, "IW_Bldg_SiteBoardGrey" if r.random() < 0.5 else "IW_Bldg_Plywood", skip_back=False)
        if k:
            _plate(mb, F, out0, out1, z, 0.0, g if bars else g - 0.14, band if bars else FLOOR, front=bars, groove=bars, ends=(True, True) if bars else (False, False))
            fbox(dm, F, core[0], core[1], z + 0.002, z + 0.005, g - 0.30, g - 0.20, "IW_Bldg_GutterDark")
            if bars:
                fbox(mb, F, out0, out1, z, z + 0.09, g - 0.10, g - 0.002, band, skip_back=False, extra_skip=[(0, 0, -1)])
                _bars(mb, F, out0 + 0.02, out1 - 0.02, z + 0.17, z + 1.13, g - 0.05, rail, far=True)
                for a in (out0 + 0.05, out1 - 0.05):
                    Fe = Fa(F.P(a, 0.0, 0.0), F.n, mul(F.r, -1 if a < (out0 + out1) / 2 else 1), g)
                    _bars(mb, Fe, 0.02, g - 0.08, z + 0.17, z + 1.13, 0.0, rail, far=True)
            else:
                _parapet(mb, F, out0, out1, z, g, tile, band, sp.get("gallery_gaps", lambda *_: ())(core, units, k))
                for a0, a1, s in ((out0, out0 + 0.14, -1), (out1 - 0.14, out1, 1)):      # returns to the wall
                    fbox(mb, F, a0, a1, z - 0.203, z + 1.14, 0.0, g - 0.14, tile, skip_back=False, extra_skip=[F.n])
                    fbox(dm, F, a0 - 0.02, a1 + 0.02, z + 1.14, z + 1.19, 0.0, g - 0.16, "IW_Bldg_AluFrame", skip_back=False)
    e1 = core[1] if core[1] == out1 else core[0]                              # rain water of the galleries: down the far end
    q = e1 - 0.30 if e1 == out1 else e1 + 0.30
    _downpipe(dm, F, q, fl[0], fl[-1] + sh - 0.3, g - 0.25 if not bars else g + 0.07, hopper=False, mat=sp.get("pipe", "IW_Bldg_PipeGrey"))


def _veranda(mb, F, span, fl, sh, sp, units, homes, r, near, bd, ground0=(0.0, 0.0), skip0=False):
    """Veranda side. F = plane of the window wall over the whole length, d = bd is the front; units = [(from, to)] of the upper floors; ground0 = part that is no flat on the ground
    floor (entrance passage), skip0 = no flats there at all (shop)."""
    dm = dmb(mb); a0, a1 = span; tile, band, inner = _wall(sp["tile"]), _wall(sp["band"]), _wall(sp["inner"]); st = len(fl); n = len(units)
    style = sp["veranda"]; fin = sp.get("fins", 0); fin_mat = _wall(sp.get("fin", sp["tile"])); rail = sp.get("vrail", "IW_Bldg_AluFrame"); zr = fl[-1] + sh
    ends = sp.get("ends", True); cover = sp.get("cover", False)      # cover = behind the net of the painters: verandas cleared, windows flat
    for k, z in enumerate(fl):
        zt = z + sh - 0.20
        if k == 0 and skip0:
            continue
        for i, (u0, u1) in enumerate(units):
            h = homes[k][i]; v0, v1 = u0, u1
            if k == 0 and ground0[1] > ground0[0]:                             # the passage takes a part of the unit
                v0, v1 = (max(u0, ground0[1]), u1) if ground0[0] <= u0 + 0.1 else (u0, min(u1, ground0[0]))
            uw = v1 - v0
            if uw < 1.2:
                continue
            odd = i % 2; f = (lambda q: v1 - q) if odd else (lambda q: v0 + q)      # noqa: B023
            big = (f(0.36 * uw) if uw > 4.4 else f(0.44 * uw)) if uw > 3.4 else (v0 + v1) / 2
            ww = sp.get("sash", 1.75) if uw > 2.4 else min(1.2, uw - 0.6)
            pane = _win(mb, F, big, z + 0.06, ww, 1.93, r, h, "floor", cheap=cover)
            lit = [(big, ww, pane)]
            if uw > 4.4:                                                      # second room
                q = f(0.80 * uw); w2 = min(1.65, 0.36 * uw)
                if sp.get("room2", "sill") == "floor":
                    p2 = _win(mb, F, q, z + 0.06, w2, 1.93, r, h, "floor", cheap=cover)
                else:
                    p2 = _win(mb, F, q, z + 0.86, min(1.5, w2), 1.13, r, h, cheap=cover)
                lit.append((q, w2, p2))
            if near:                                                          # the bright line under the slab over a lit room
                for q, w_, (m, cell) in lit:
                    for when, share in window_rims.WHEN.get(m, ()):
                        c = lamp_light(m, cell)
                        _overhead(F, UNDER, q, 0.0, zt, w_ / 2 + 0.7, 0.0, bd - 0.15, [min(1.0, 2.6 * share * x) for x in c], when, lim=(v0 + 0.05, v1 - 0.05), rd=bd * 1.5)
            # what people keep there
            s0, s1 = v0 + 0.25, v1 - 0.25; closed = style != "bars"
            if k or bd > 0.9:
                zl = z + (1.74 if closed else 1.62); dd = bd * 0.52
                for q in (s0 + 0.15, s1 - 0.15):                              # arms under the ceiling, the poles in them
                    pipe4(dm, F.P(q, zt, dd), F.P(q, zl - 0.05, dd), 0.022, "IW_Bldg_AluFrame")
                    fbox(dm, F, q - 0.012, q + 0.012, zl - 0.06, zl - 0.035, dd - 0.10, dd + 0.06, "IW_Bldg_AluFrame", skip_back=False)
                if r.random() < 0.75:
                    tube(dm, [F.P(s0, zl, dd), F.P(s1, zl, dd)], 0.016, "IW_Bldg_AluFrame", sides=5)
                    if r.random() < sp.get("laundry", 0.4) and near:
                        m = s0 + (s1 - s0) * r.uniform(0.0, 0.4)
                        hang_laundry(dm, F, m, min(s1 - 0.1, m + r.uniform(1.0, 2.0)), zl, dd, r)
            if closed and uw < 3.9 and near and r.random() < 0.8:              # one-room flats: the air conditioner hangs under the ceiling
                _cooler(mb, F, v0 + 0.62 if odd else v1 - 0.72, zt - 0.66, d0=0.12)
            elif not closed or k == 0:
                if k or not near:
                    _cooler(mb, F, f(uw - 0.62), z, top=z + 2.1)
                else:
                    acunit(mb, F, f(uw - 0.62), z, d0=0.10)
                for _ in range((r.choice((0, 0, 1) if k else (0, 1, 1)) if not cover else 0) if near or not k else 0):
                    q = r.uniform(s0, s1)
                    if abs(q - f(uw - 0.62)) > 0.6:
                        pot_plant(dm, F, q, z + 0.003, max(0.25, bd - 0.32), r)
            elif r.random() < 0.2 and not cover:                              # a few leaves over the parapet
                pot_plant(dm, F, r.uniform(s0, s1), z + 0.75, bd - 0.33, r)
            q = own_rng("bedding", k, i)
            if k and near and q.random() < sp.get("bedding", 0.30):
                m = f((0.24 if q.random() < 0.5 else 0.80) * uw); free = not any(g0 - 0.7 < m < g1 + 0.7 for g0, g1, _ in _gaps(sp, units, k, r)) if closed else True
                if free:
                    _bedding(mb, F, m, z + (1.19 if closed else 1.13), bd - (0.16 if closed else 0.08), bd + (0.03 if closed else -0.02), q)
            if k and r.random() < 0.8 and near:                                # escape hatch, seen from below
                q = f(uw * 0.55); e0 = 0.22
                fbox(dm, F, q - 0.31, q + 0.31, z - 0.218, z - 0.200, e0, e0 + 0.60, "IW_Bldg_HatchSteel", skip_back=False, extra_skip=[Z])
                frect_down(dm, F, q - 0.26, q + 0.26, e0 + 0.05, e0 + 0.55, z - 0.2215, "IW_Bldg_SteelDark")
            if not closed and k and faces_sw(F) and r.random() < 0.3:
                bs_dish(dm, F, v1 - 0.4, z + 1.12, bd - 0.05, r)
        # boards between the flats
        for i in range(1, n):
            x = units[i][0]
            if k == 0 and (ground0[0] - 0.1 < x < ground0[1] + 0.1) and ground0[1] > ground0[0]:
                continue
            if not (fin and i % fin == 0):
                fbox(dm, F, x - 0.018, x + 0.018, z + 0.12, z + 1.92, 0.03, bd - 0.18, "IW_Bldg_PartitionBoard", skip_back=False)
                for e in (0.03, bd - 0.21):
                    fbox(dm, F, x - 0.026, x + 0.026, z, z + 1.95, e, e + 0.03, "IW_Bldg_AluFrame", skip_back=e > 0.1, extra_skip=[Z])
        if k == 0:
            continue
        closed = style != "bars"
        _plate(mb, F, a0, a1, z, 0.0, bd - 0.14 if closed else bd, band, front=not closed, groove=not closed, ends=(not ends, not ends))
        if closed:
            _parapet(mb, F, a0 + 0.004, a1 - 0.004, z, bd, tile, band, _gaps(sp, units, k, r), ends=(not ends, not ends), t=0.14)
        else:
            fbox(mb, F, a0 + 0.01, a1 - 0.01, z, z + 0.09, bd - 0.10, bd - 0.002, band, skip_back=False, extra_skip=[(0, 0, -1)])
            _bars(mb, F, a0 + 0.03, a1 - 0.03, z + 0.17, z + 1.13, bd - 0.05, rail, pitch=sp.get("pitch", 0.125), solid=True, far=True)
        if not ends:
            for a, s in ((a0, -1), (a1, 1)):
                if closed:
                    lo, hi = (a, a + 0.14) if s < 0 else (a - 0.14, a)
                    fbox(mb, F, lo, hi, z - 0.203, z + 1.14, 0.0, bd - 0.14, tile, skip_back=False, extra_skip=[F.n])
                    fbox(dm, F, lo - 0.02, hi + 0.02, z + 1.14, z + 1.19, 0.0, bd - 0.16, "IW_Bldg_AluFrame", skip_back=False)
                else:
                    Fe = Fa(F.P(a - s * 0.05, 0.0, 0.0), F.n, mul(F.r, s), bd)
                    _bars(mb, Fe, 0.02, bd - 0.08, z + 0.17, z + 1.13, 0.0, rail, far=True)
    z0 = fl[1] - 0.212 if skip0 else 0.0                                      # 12 mm under the slab: not in one plane with its ceiling
    for i in range(1, n):                                                     # upright walls of the frame, floor to roof
        if fin and i % fin == 0:
            x = units[i][0]
            fbox(mb, F, x - 0.09, x + 0.09, z0 if not (ground0[0] < x < ground0[1]) else fl[1] - 0.2, zr - 0.20, 0.0, bd + sp.get("proud", 0.05), fin_mat, skip_back=False, extra_skip=[Z, mul(F.n, -1)])
    if ends:
        for lo, hi in ((a0, a0 + 0.18), (a1 - 0.18, a1)):
            fbox(mb, F, lo, hi, z0, zr - 0.20, 0.0, bd + 0.05, _wall(sp.get("end", sp["tile"])), extra_skip=[Z])
    for i in range(1, n, 2):                                                  # one downpipe for two flats, through the slabs, beside the board
        x = units[i][0] + 0.17
        if not (ground0[0] - 0.1 < x < ground0[1] + 0.3):
            tube(dm, [F.P(x, zr - 0.2, bd - 0.26), F.P(x, 0.02 if not skip0 else fl[1] - 0.2, bd - 0.26)], 0.040, sp.get("pipe", "IW_Bldg_PipeGrey"), sides=6)


def frect_down(mb, F, a0, a1, d0, d1, z, mat):
    mb.poly_n([F.P(a0, z, d0), F.P(a1, z, d0), F.P(a1, z, d1), F.P(a0, z, d1)], (0, 0, -1), mat)


def _gaps(sp, units, k, r):
    """Openings of the parapet: one per flat, always at the same place of the plan, mirrored like the flats."""
    kind = sp.get("gap")
    if not kind:
        return ()
    w = sp.get("gap_w", 0.8); at = sp.get("gap_at", 0.5); out = []
    for i, (u0, u1) in enumerate(units):
        a = u1 - at * (u1 - u0) if i % 2 else u0 + at * (u1 - u0)
        out.append((max(u0 + 0.25, a - w / 2), min(u1 - 0.25, a + w / 2), kind))
    if sp.get("gap_pair"):                                                    # two neighbours share one long opening at the board between them
        out = [(units[i][0] - w, units[i][0] + w, kind) for i in range(1, len(units), 2)]
    return out


# ----------------------------------------------------------------------------------------------- entrance, side walls, roof
def _letters(dm, F, a, z, cols, rows, mat="IW_Bldg_LetterBox"):
    """Bank of letter boxes: one per flat, flap, small lock, blank name plate."""
    w, h = 0.255, 0.135 if rows > 3 else 0.16; x0 = a - cols * w / 2
    fbox(dm, F, x0 - 0.02, x0 + cols * w + 0.02, z - 0.02, z + rows * h + 0.02, 0.0, 0.17, mat, skip_back=False)
    for i in range(cols):
        for j in range(rows):
            p, q = x0 + i * w, z + j * h
            fbox(dm, F, p + 0.008, p + w - 0.008, q + 0.008, q + h - 0.008, 0.17, 0.178, mat)
            frect(dm, F, p + 0.03, p + w - 0.03, q + h - 0.042, q + h - 0.028, 0.1815, "IW_Bldg_SteelDark")
            frect(dm, F, p + 0.03, p + 0.13, q + 0.025, q + 0.055, 0.1815, "IW_Bldg_SiteBoard")
            fbox(dm, F, p + w - 0.055, p + w - 0.030, q + 0.028, q + 0.053, 0.178, 0.190, "IW_Bldg_SteelDark")


def _notice(dm, F, a, z, r, w=0.9, h=0.6):
    """Notice board of the house: green cloth behind the frame, some sheets with grey lines."""
    fbox(dm, F, a - w / 2, a + w / 2, z, z + h, 0.0, 0.03, "IW_Bldg_AluFrame")
    frect(dm, F, a - w / 2 + 0.03, a + w / 2 - 0.03, z + 0.03, z + h - 0.03, 0.0335, "IW_Bldg_DoorSteelGreen")
    x = a - w / 2 + 0.07
    while x < a + w / 2 - 0.25:
        sw, sh_ = r.choice(((0.19, 0.27), (0.21, 0.30), (0.15, 0.21))); q = z + h - 0.07 - sh_ - r.uniform(0.0, 0.08)
        frect(dm, F, x, x + sw, q, q + sh_, 0.037, "IW_Bldg_SiteBoard")
        for k in range(4):
            frect(dm, F, x + 0.02, x + sw - 0.02 - 0.03 * (k % 2), q + sh_ - 0.06 - 0.045 * k, q + sh_ - 0.045 - 0.045 * k, 0.040, "IW_Bldg_SiteBoardGrey")
        x += sw + r.uniform(0.03, 0.09)


def _extinguisher(dm, F, a, z):
    fbox(dm, F, a - 0.13, a + 0.13, z, z + 0.62, 0.0, 0.19, "IW_Bldg_ExtinguisherRed")
    frect(dm, F, a - 0.08, a + 0.08, z + 0.22, z + 0.50, 0.194, "IW_Bldg_SmokeGlass")


def _name_plate(mb, F, a, z, d, key, w=1.5, plate="IW_Bldg_AluFrame"):
    h = w * 0.247
    fbox(dmb(mb), F, a - w / 2 - 0.03, a + w / 2 + 0.03, z - h / 2 - 0.03, z + h / 2 + 0.03, d, d + 0.022, plate)
    sign_quad(mb, F.P(a, z, d + 0.026), F.n, w, h, "IW_Bldg_SignBand", SIGNS["band"][key])


def _gate(mb, F, a0, a1, z, d, mat, h=1.25, swing=None):
    """Gate of upright bars; swing = (hinge, direction): the leaf stands open at right angles."""
    if swing is None:
        m = (a0 + a1) / 2
        for q0, q1 in ((a0 + 0.02, m - 0.01), (m + 0.01, a1 - 0.02)):
            _bars(mb, F, q0, q1, z + 0.10, z + h, d, mat, pitch=0.11, w=0.012)
        fbox(dmb(mb), F, m - 0.08, m + 0.08, z + 0.86, z + 1.02, d + 0.02, d + 0.05, "IW_Bldg_SteelDark", skip_back=False)
    else:
        a, s = swing; Fg = Fa(F.P(a, 0.0, d), mul(F.n, s), mul(F.r, 1), a1 - a0)
        _bars(mb, Fg, 0.03, a1 - a0, z + 0.10, z + h, 0.0, mat, pitch=0.11, w=0.012)


def _gable(mb, F, fl, sh, sp, homes, r, columns, zr, near):
    """Blank side wall of a block with the small windows of bathrooms and stairs over each other, a vent beside each of them, joints and a downpipe."""
    dm = dmb(mb)
    for a, w, h, up, floors in columns:
        for k in floors:
            hm = homes[k][-1 if F.r[1] * F.n[0] > 0 else 0]
            _win(mb, F, a, fl[k] + up, w, h, r, hm, "frosted" if w < 0.8 else "sash", grille=k == 0)
            if w < 0.8:
                _cap(dm, F, a + 0.62, fl[k] + up + h - 0.05)
    if sp["tile"] in _TILED or sp.get("end") in _TILED:
        _joints(mb, F, 0.0, F.L, 0.0, zr - 0.2, [z - 0.10 for z in fl[1:]])


def _cap(dm, F, a, z, r=0.075):
    """Round vent cap of light metal."""
    n = 8; c = [(math.cos(2 * math.pi * i / n) * r, math.sin(2 * math.pi * i / n) * r) for i in range(n)]
    for i in range(n):
        p, q = c[i], c[(i + 1) % n]
        dm.poly_n([F.P(a + p[0], z + p[1], 0), F.P(a + q[0], z + q[1], 0), F.P(a + q[0] * 0.8, z + q[1] * 0.8, 0.07), F.P(a + p[0] * 0.8, z + p[1] * 0.8, 0.07)],
                  add(mul(F.r, p[0] + q[0]), add(mul(F.n, 0.05), (0, 0, p[1] + q[1]))), "IW_Bldg_LetterBox")
    dm.poly_n([F.P(a + p[0] * 0.8, z + p[1] * 0.8, 0.07) for p in c], F.n, "IW_Bldg_LetterBox")
    for q in (-0.022, 0.002, 0.026):
        frect(dm, F, a - 0.042, a + 0.042, z + q - 0.006, z + q + 0.006, 0.0735, "IW_Bldg_SteelDark")


def _roof(mb, W, D, H, zr, par, sp, core, r, st):
    """Roof slab over galleries and verandas. "flush": the parapet stands on its edge; "set": a thin slab casts its shadow, the parapet stands back on the walls."""
    dm = dmb(mb); mat = _wall(sp.get("crown", sp["band"])); full = rect(W, D); x0, x1, y0, y1 = core
    for q0, q1, s0, s1 in ((-W / 2, W / 2, -D / 2, y0), (-W / 2, W / 2, y1, D / 2), (-W / 2, x0, y0, y1), (x1, W / 2, y0, y1)):
        if q1 - q0 > 0.05 and s1 - s0 > 0.05:
            mb.poly_n([(q0, s0, zr - 0.2), (q1, s0, zr - 0.2), (q1, s1, zr - 0.2), (q0, s1, zr - 0.2)], (0, 0, -1), UNDER)
    cap = sp.get("cap", "IW_Bldg_SteelGrey"); q = own_rng("waterproofing").random(); wp = "IW_Roof_Flat" if q < 0.5 else "IW_Roof_FlatGreen" if q < 0.8 else "IW_Roof_FlatSilver"      # as roof_flat
    if sp.get("roof", "flush") == "flush":
        walls(mb, full, zr - 0.2, H, mat)
        roof_flat(mb, full, H, par, coping=cap)
        for F in rect_facades(-W / 2, W / 2, -D / 2, D / 2):
            fbox(dm, F, -0.02, F.L + 0.02, zr - 0.205, zr - 0.155, 0.0, 0.022, mat, skip_back=True)      # drip nose
    else:
        t = 0.10
        for F in rect_facades(-W / 2, W / 2, -D / 2, D / 2):
            frect(mb, F, 0.0, F.L, zr - 0.2, zr + t, 0.0, mat)
            fbox(dm, F, -0.03, F.L + 0.03, zr + t - 0.05, zr + t + 0.02, 0.0, 0.03, cap, skip_back=False)
        for q0, q1, s0, s1 in ((-W / 2, W / 2, -D / 2, y0), (-W / 2, W / 2, y1, D / 2), (-W / 2, x0, y0, y1), (x1, W / 2, y0, y1)):
            if q1 - q0 > 0.05 and s1 - s0 > 0.05:
                mb.poly_n([(q0, s0, zr + t), (q1, s0, zr + t), (q1, s1, zr + t), (q0, s1, zr + t)], Z, wp)
        cr = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        walls(mb, cr, zr + t, H, mat)
        roof_flat(mb, cr, H, par, coping=cap)


def _pier_plate(mb, W, D, ax, key, w=1.6, d=0.42, mat="IW_Bldg_Concrete"):
    """Low wall in the front yard with the name of the house."""
    F = Fa((-W / 2, -D / 2 - d, 0), (1, 0, 0), (0, -1, 0), W); a = ax + W / 2
    fbox(mb, F, a - w / 2, a + w / 2, 0.0, 1.05, -0.18, 0.0, mat, skip_back=False, extra_skip=[(0, 0, -1)])
    bevel_slab(dmb(mb), F, a - w / 2 - 0.03, a + w / 2 + 0.03, 1.05, 1.10, -0.21, 0.03, "IW_Bldg_Stone", bev=0.012)
    _name_plate(mb, F, a, 0.70, 0.0, key, w=min(1.35, w - 0.2))


# ----------------------------------------------------------------------------------------------- the nine blocks
# front: which long side looks at the street. units = flats side by side. tile = parapets of the verandas (and side walls), tile2 = parapets of the gallery, band = slab edges, inner = walls
# in the slot, fin = upright walls of the frame (every `fins`-th boundary), gap = what fills the openings of the parapet, roof, stair, door (one colour per block), service = what is
# between door and window
_FLATS = {
    # four storeys of about 2000 with the gallery to the main road: tea brown and beige tiles, concrete stair at the corner
    "b_west_brown4": dict(front="gallery", units=3, stair="rc", gallery="closed", veranda="closed", tile="brown", tile2="beige", band="paint_white", inner="cream", fin="beige", crown="brown",
                          door="IW_Bldg_DoorSteelBrown", service="closet", lamp="led", gap="milk", roof="flush", end="brown", stand=(2.10, 5.95, 0.70)),
    # 1980s painted block in the lane: gallery with bars, steel stair, everything a little rusty
    "b_mlse_03": dict(front="gallery", units=4, stair="steel", gallery="bars", veranda="bars", tile="cream", tile2="cream", band="umber", inner="cream", crown="umber", door="IW_Bldg_DoorSteelGreen",
                      service="heater", lamp="tube", roof="set", end="cream", rail="IW_Bldg_SteelBrown", vrail="IW_Bldg_SteelBrown", door_at=0.253, kitchen_at=0.80, clear_unit=0, pipe="IW_Bldg_PipeBrown"),
    # about 1990, before the plaza: white tiles, blue frame, milk glass
    "b_pref2_brick4": dict(front="veranda", units=3, stair="rc", gallery="closed", veranda="closed", tile="white", tile2="white", band="paint_white", inner="paint_white", fin="paint_white", fins=1, crown="white",
                           door="IW_Bldg_DoorSteelNavy", service="closet", lamp="led", gap="milk", gap_w=0.95, gap_at=0.62, roof="flush", end="white", room2="floor", bd=1.1, laundry=0.7),
    # late seventies, stucco: thick ochre parapets on dark bands, no glass
    "b_r122s_03": dict(front="veranda", units=4, stair="steel", gallery="bars", veranda="closed", tile="ochre", tile2="ochre", band="umber", inner="cream", crown="ochre", door="IW_Bldg_DoorSteelBeige",
                       service="heater", lamp="tube", roof="set", end="ochre", rail="IW_Bldg_RailRust", fins=2, fin="umber", gap="IW_Bldg_SteelBrown", gap_w=0.55, gap_at=0.5, pipe="IW_Bldg_PipeBrown"),
    # one-room flats of about 1990 in dark tiles, smoked glass, slab edge at the top
    "b_p2nw_03": dict(front="veranda", units=5, stair="rc", gallery="closed", veranda="closed", tile="dark", tile2="tan", band="paint_white", inner="paint_white", fin="tan", fins=5, crown="dark",
                      door="IW_Bldg_DoorSteelGrey", service="closet", lamp="led", gap="smoke", gap_pair=True, gap_w=0.62, roof="set", end="tan", sash=1.6, laundry=0.3, bedding=0.12, cloths=1),
    # pale green paint and beige tiles, light metal rails
    "b_r122wl_01": dict(front="veranda", units=3, stair="rc", gallery="closed", veranda="bars", tile="beige", tile2="beige", band="sage", inner="sage", crown="beige", door="IW_Bldg_DoorSteelBrown",
                        service="closet", lamp="warm", roof="set", end="beige", vrail="IW_Bldg_AluFrame", room2="floor", fins=3, bd=1.05, laundry=0.65),
    # steel frame of the nineties in grey siding with a white middle, stair on the left
    "b_lbr_00": dict(front="veranda", units=4, stair="steel", gallery="bars", veranda="bars", tile="siding", tile2="siding", band="siding_white", inner="siding_white", crown="siding", door="IW_Bldg_DoorSteelNavy",
                     service="heater", lamp="led", roof="set", end="siding", rail="IW_Bldg_SteelGrey", vrail="IW_Bldg_SteelGrey", left=True, fins=2, fin="siding", proud=0.032),
    # the painted concrete block over the café, being repainted behind the net
    "b_mound_apartment80s": dict(front="veranda", units=3, stair="steel", gallery="closed", veranda="closed", tile="paint_white", tile2="paint_white", band="concrete", inner="paint_white", crown="paint_white",
                                 door="IW_Bldg_DoorSteelBeige", service="heater", lamp="tube", roof="flush", end="paint_white", void=True, rail="IW_Bldg_RailRust", laundry=0.0, bedding=0.0, cover=True),
}


def _units(a0, a1, n):
    return [(a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n) for i in range(n)]


def build_apartment(mb, b, rng):
    """Block of flats; the café block (b_mound_apartment80s) has a shop on the ground floor and stands in scaffolding (W§3.5)."""
    if b["id"] == "b_mlse_07":
        return _wood_flats(mb, b, rng)
    sp = _FLATS.get(b["id"]) or _FLATS["b_r122wl_01"]
    W, D = b["size"]; H = float(b["height"]); st = int(b["storeys"]); base, par = 0.1, 0.6
    sh = (H - par - base) / st; fl = [base + i * sh for i in range(st)]; zr = H - par; r = own_rng("flats"); dm = dmb(mb)
    CTX.notes["own_roof"] = True
    g, bw, bd = 1.3, 2.6, sp.get("bd", 1.0)
    street_gallery = sp["front"] == "gallery"; left = sp.get("left", street_gallery); cafe = b.get("ground") == "shop_glass"
    homes = [[_Home(k, i) for i in range(sp["units"])] for k in range(st)]
    tile, inner, endm = _wall(sp["tile"]), _wall(sp["inner"]), _wall(sp.get("end", sp["tile"]))
    zu = fl[1] - 0.2; zt = zr - 0.2; void = sp.get("void", False); key = SIGNS["by_building"].get(b["id"], {}).get("apt")
    bx0, bx1 = (-W / 2, -W / 2 + bw) if left else (W / 2 - bw, W / 2)              # stair bay
    cx0, cx1 = (bx1, W / 2) if left else (-W / 2, bx0)                               # flats beside it
    lin = lambda x: x + W / 2                                                        # x -> along the front

    def wq(p, q, z0, z1, m):
        from .walls import wallq
        wallq(mb, p, q, z0, z1, m)
    if street_gallery:
        ya, yb = -D / 2 + g, D / 2 - bd
        wq((cx0, ya), (cx1, ya), 0, zt, inner); wq((cx1, ya), (cx1, yb), 0, zt, endm); wq((cx1, yb), (cx0, yb), 0, zt, inner); wq((cx0, yb), (cx0, ya), 0, zt, endm)
        core = (cx0, cx1, ya, yb)
        S = _Bay((bx0, -D / 2) if left else (bx1, -D / 2), (1, 0) if left else (-1, 0), (0, 1))
        s0, _, sd = sp.get("stand", (bw, 0.0, g)); S.box(mb, 0.0, min(bw, s0), 0.0, S.depth, 0.0, base, FLOOR, "z")
        if s0 < bw:
            S.box(mb, s0, bw, g - sd, S.depth, 0.0, base, FLOOR, "zs")
        Fg = Fa((-W / 2, ya, 0), (1, 0, 0), (0, -1, 0), W); units = _units(lin(cx0), lin(cx1), sp["units"])
        _gallery(mb, Fg, W, (lin(cx0), lin(cx1)), (lin(bx0), lin(bx1)), fl, sh, sp, units, homes, r, True)
        _stair(mb, S, fl, sh, zt, sp, False, homes)
        Fv = Fa((cx1, yb, 0), (-1, 0, 0), (0, 1, 0), cx1 - cx0)
        hv = [h[::-1] for h in homes]
        _veranda(mb, Fv, (0.0, Fv.L), fl, sh, sp, _units(0.0, Fv.L, sp["units"]), hv, r, False, bd)
        Fr = Fa((cx1, ya, 0), (0, 1, 0), (1, 0, 0), yb - ya)
        _gable(mb, Fr, fl, sh, sp, homes, r, [(Fr.L * 0.30, 0.6, 0.75, 1.2, range(st)), (Fr.L * 0.72, 1.2, 1.05, 0.95, range(st))], zr, True)
        _downpipe(dm, Fr, Fr.L - 0.25, 0.0, zt - 0.3, 0.06)
        _street_entrance(mb, b, W, D, S, Fg, fl, sh, zt, sp, key, r, units)
    else:
        ya, yb = -D / 2 + bd, D / 2 - g; ys = D / 2 - 4.4                            # ys = back of the stair bay
        gx0, gx1 = cx0, cx1
        # ground floor beside the passage, upper floors over it
        wq((gx0, ya), (gx1, ya), 0, zu, inner); wq((gx1, yb), (gx0, yb), 0, zu, inner)
        if left:
            wq((gx1, ya), (gx1, yb), 0, zu, endm); wq((gx0, yb), (gx0, ya), 0, zu, inner)
        else:
            wq((gx1, ya), (gx1, yb), 0, zu, inner); wq((gx0, yb), (gx0, ya), 0, zu, endm)
        if void:
            pts, ms = [(gx0, ya), (gx1, ya), (gx1, yb), (gx0, yb)], [inner, endm, inner, endm]
        elif left:
            pts, ms = [(bx0, ya), (gx1, ya), (gx1, yb), (bx1, yb), (bx1, ys), (bx0, ys)], [inner, endm, inner, inner, inner, endm]
        else:
            pts, ms = [(gx0, ya), (bx1, ya), (bx1, ys), (bx0, ys), (bx0, yb), (gx0, yb)], [inner, endm, inner, inner, inner, endm]
        for i, (p, q) in enumerate(zip(pts, pts[1:] + pts[:1])):
            wq(p, q, zu, zt, ms[i])
        core = (gx0 if void or not left else bx0, gx1 if void or left else bx1, ya, yb if void else ys if False else yb)
        if not void:
            mb.poly_n([(bx0, ya, zu), (bx1, ya, zu), (bx1, ys, zu), (bx0, ys, zu)], (0, 0, -1), UNDER)      # ceiling of the passage
        S = _Bay((bx0, D / 2) if left else (bx1, D / 2), (1, 0) if left else (-1, 0), (0, -1)); S.closed = not void
        Fg = Fa((W / 2, yb, 0), (-1, 0, 0), (0, 1, 0), W); back = lambda x: W / 2 - x
        ug = _units(back(gx1), back(gx0), sp["units"])
        _gallery(mb, Fg, W, (back(gx1), back(gx0)), (back(bx1), back(bx0)), fl, sh, sp, ug, [h[::-1] for h in homes], r, False)
        _stair(mb, S, fl, sh, zt, sp, True, homes)
        Fv = Fa((-W / 2, ya, 0), (1, 0, 0), (0, -1, 0), W); span = (lin(gx0), lin(gx1)) if void else (0.0, W)
        uv = _units(*span, sp["units"])
        _veranda(mb, Fv, span, fl, sh, sp, uv, homes, r, True, bd, ground0=(lin(bx0), lin(bx1)) if not void else (0.0, 0.0), skip0=cafe)
        for sx in (-1, 1):
            x = sx * W / 2 if not void or sx < 0 else gx1
            y0, y1 = ya, ys if (sx > 0) != left and not void else yb
            Fs = Fa((x, y0, 0), (0, 1, 0), (1, 0, 0), y1 - y0) if sx > 0 else Fa((x, y1, 0), (0, -1, 0), (-1, 0, 0), y1 - y0)
            low = (sx > 0) != left and not void                                       # over the passage: no wall on the ground floor there
            cols = [(Fs.L * 0.34, 0.6, 0.75, 1.2, range(1 if low or cafe else 0, st))] + ([(Fs.L * 0.75, 1.2, 1.05, 0.95, range(1 if low or cafe else 0, st))] if Fs.L > 5 else [])
            if void and sx > 0:
                cols = [(Fs.L * 0.80, 0.6, 0.75, 1.2, range(1, st))]                 # the lamp of the passage hangs on this wall
            _gable(mb, Fs, fl, sh, sp, homes, r, cols, zr, True)
            _downpipe(dm, Fs, 0.25 if sx < 0 else Fs.L - 0.25, 0.0 if not low else zu, zt - 0.3, 0.06, mat=sp.get("pipe", "IW_Bldg_PipeGrey"))
        _passage(mb, b, W, D, (bx0, bx1), left, ya, ys, bd, fl, zu, sp, key, r, void, cafe)
    _roof(mb, W, D, H, zr, par, sp, core, r, st)
    opened = False
    if cafe:                                                                  # ST-9: the café front lies in the window wall under the first veranda
        Ff = Fa((-W / 2, -D / 2 + 1.0, 0), (1, 0, 0), (0, -1, 0), W); ca0, ca1, ch = 0.2, W - 2.8, fl[1] - 0.6
        cn = max(1, int(math.ceil((ca1 - ca0) / 2.0)))
        opened = room_cut(mb, Ff, ca0, ca1, ch, (ca0 + (ca1 - ca0) / cn, ca0 + 2 * (ca1 - ca0) / cn))
    _few_cloths(mb, day=sp.get("cloths", 2)); _roof_things(mb, b, W, D, H, zr, core, r, st)
    flush_walls()
    if cafe:
        shopfront(mb, Ff, ca0, ca1, ch, lit=True, rng=rng, door_at=1, floor=base, opened=opened)
        _cafe_sign(mb, b, Ff, W, ca0, ca1, fl)
    if b.get("scaffolding"):
        scaffolding(mb, W, D, H, rng)


def _street_entrance(mb, b, W, D, S, F, fl, sh, zt, sp, key, r, units, g=1.3):
    """Entrance of a block whose stair stands at the street: piers, an open gate, letter boxes, notice board, lamps on every landing, the name on the first parapet."""
    dm = dmb(mb); rc = sp["stair"] == "rc"; lin = W / 2; base = fl[0]; st = len(fl); lamp = _LAMP[sp["lamp"]]
    a0, a1 = 0.0, S.w; mid = (a0 + a1) / 2; tile = _wall(sp["tile"])
    if rc:
        fbox(mb, F, a0 - 0.012, a0 + 0.30, 0.0, zt, g - 0.30, g + 0.035, tile, skip_back=False, extra_skip=[Z])      # corner pier through all floors
        if "stand" in sp:                                                     # the pier beside the bicycle shelter, not in it
            a1 = sp["stand"][0] - 0.27
        fbox(mb, F, a1 - 0.02, a1 + 0.24, 0.0, fl[1] - 0.2, g - 0.30, g + 0.035, tile, skip_back=False, extra_skip=[Z])
        fbox(mb, F, a0 + 0.30, a1 - 0.02, fl[1] - 0.46, fl[1] - 0.2, g - 0.20, g - 0.02, _wall(sp["band"]), skip_back=False, extra_skip=[Z])
        gm, x0, x1 = "IW_Bldg_AluFrame", a0 + 0.32, a1 - 0.04; a1 = S.w
    else:
        gm, x0, x1 = sp.get("rail", "IW_Bldg_SteelBrown"), a0 + 0.14, a1 - 0.06
    m = x0 + 1.05
    _bars(mb, F, m, x1, base + 0.10, base + 1.25, g - 0.12, gm, pitch=0.11, w=0.012)
    _gate(mb, F, x0, m - 0.06, base, g - 0.12, gm, swing=(x0 + 0.03, -1))
    if key:
        if rc:
            _name_plate(mb, F, mid + 0.14, fl[1] + 0.62, g, key, w=1.75)
        else:
            _pier_plate(mb, W, D, -W / 2 + S.w + 1.15, key, mat=_wall("cream"))
    n = len(units) * st
    _letters(dm, F, a1 + 0.30, base + 0.60, 2 if units[0][0] + 0 < 99 and rc else 1, 6 if rc else 6)
    if not rc:
        _letters(dm, F, a1 + 0.30, base + 0.60 - 0.001, 1, 1) if n < 0 else None
    side = Fa((-W / 2 + S.w, -D / 2 + S.depth, 0), (0, -1, 0), (-1, 0, 0), S.depth - g)
    _notice(dm, side, side.L - 0.62, base + 1.12, r)
    _extinguisher(dm, side, side.L - 1.45, base + 0.35)
    for k, z in enumerate(fl):                                                # lamps of the stair
        _lamp(dm, F, mid, 0.72, z + sh - 0.20, round_=sp["lamp"] != "tube")
        _overhead(F, UNDER, mid, 0.72, z + sh - 0.20, 1.4, 0.05, g - 0.15, [0.95 * v for v in lamp], lim=(0.0, a1 + 1.0))
        if k < st - 1:
            _lamp(dm, F, mid, -(S.depth - g - 0.55), z + sh / 2 - 0.18 - (0.04 if not rc else 0.0), round_=sp["lamp"] != "tube")
        if k:
            _extinguisher(dm, F, W - 0.32, z + 0.30)
    if not rc:                                                                # two bicycles nobody has moved for years
        for i in range(2):
            Fs = Fa((-W / 2 + 0.2, -D / 2 + S.depth, 0), (0, -1, 0), (-1, 0, 0), S.depth)
            _bicycle(dm, Fs, 1.1 + 0.12 * i, -2.05 + 0.55 * i, base, r, along=1 if i else -1)


def _passage(mb, b, W, D, bay, left, ya, ys, bd, fl, zu, sp, key, r, void, cafe):
    """Entrance of a block with its verandas to the street: a passage beside the flats of the ground floor leads to the stair and to the gallery behind the house."""
    dm = dmb(mb); base = fl[0]; bx0, bx1 = bay; F = Fa((-W / 2, ya, 0), (1, 0, 0), (0, -1, 0), W); a0, a1 = bx0 + W / 2, bx1 + W / 2; lamp = _LAMP[sp["lamp"]]
    inner, endm, pier = _wall(sp["inner"]), _wall(sp.get("end", sp["tile"])), _wall(sp.get("fin", sp.get("end", sp["tile"])))
    x_in = bx1 if left else bx0                                               # wall of the flats beside the passage
    Fi = Fa((x_in, D / 2 - 1.3, 0), (0, -1, 0), (-1, 0, 0), D / 2 - 1.3 - ya) if left else Fa((x_in, ya, 0), (0, 1, 0), (1, 0, 0), D / 2 - 1.3 - ya)
    at = (lambda q: Fi.L - q) if left else (lambda q: q)                      # metres from the front
    box(mb, bx0 + 0.004, bx1 - 0.004, -D / 2 + (0.02 if not void else 0.6), D / 2 - 0.004, 0.0, base, FLOOR)
    box(dm, bx0 + 0.16, bx1 - 0.14, -D / 2 + (0.05 if not void else 0.65), ya + 1.6, base, base + 0.006, "IW_Bldg_PorchTileGrey")
    rows = 4; n = sp["units"] * len(fl) - (sp["units"] if cafe else 0); cols = int(math.ceil(n / rows))
    lx = 0.55 + cols * 0.13
    _letters(dm, Fi, at(lx), base + 0.78, cols, rows)
    _notice(dm, Fi, at(lx + cols * 0.13 + 0.75), base + 1.12, r)
    _extinguisher(dm, Fi, at(lx + cols * 0.13 + 1.45), base + 0.35)
    if void:
        if key:                                                               # low wall with the name beside the way in
            Fp = Fa((-W / 2, -D / 2 + 0.62, 0), (1, 0, 0), (0, -1, 0), W)
            fbox(mb, Fp, a0 + 0.02, a0 + 0.98, 0.0, 1.22, -0.16, 0.0, _wall("cream"), skip_back=False, extra_skip=[(0, 0, -1)])
            bevel_slab(dm, Fp, a0 + 0.02, a0 + 1.01, 1.22, 1.27, -0.19, 0.03, "IW_Bldg_Stone", bev=0.012)
            _name_plate(mb, Fp, a0 + 0.50, 0.92, 0.0, key, w=0.86)
        _gate(mb, Fa((-W / 2, D / 2 - 1.3 - 4.2, 0), (1, 0, 0), (0, -1, 0), W), a0 + 0.06, a1 - 0.10, base, 0.0, "IW_Bldg_RailRust")
        return
    xo = bx0 if left else bx1; s = 1 if not left else -1                       # outer wall of the passage, under the gable
    w0, w1 = sorted((xo, xo - s * 0.15))
    mb.poly_n([(xo, ya, 0.0), (xo, ys, 0.0), (xo, ys, zu), (xo, ya, zu)], (s, 0, 0), endm)
    mb.poly_n([(xo - s * 0.15, ya, 0.0), (xo - s * 0.15, ys, 0.0), (xo - s * 0.15, ys, zu), (xo - s * 0.15, ya, zu)], (-s, 0, 0), inner)
    for y, q in ((ya, -1), (ys, 1)):
        mb.poly_n([(w0, y, 0.0), (w1, y, 0.0), (w1, y, zu), (w0, y, zu)], (0, q, 0), endm)
    e = a1 if left else a0                                                    # inner pier and beam of the porch, before the verandas
    fbox(mb, F, e - 0.13, e + 0.13, 0.0, zu, bd - 0.34, bd + sp.get("proud", 0.05) + 0.015, pier, skip_back=False, extra_skip=[Z])
    p0, p1 = (a0 + 0.18, e - 0.13) if left else (e + 0.13, a1 - 0.18)
    fbox(mb, F, p0, p1, zu - 0.42, zu, bd - 0.16, bd + 0.035, pier, skip_back=False, extra_skip=[Z])
    if key:
        _name_plate(mb, F, (p0 + p1) / 2, zu - 0.21, bd + 0.035, key, w=1.42)
    _gate(mb, F, p0 - 0.16 if left else p0 - 0.10, p1 + 0.10 if left else p1 + 0.16, base, -0.35, "IW_Bldg_AluFrame", h=1.35)
    for q in (0.55, -1.9):
        if q > 0 or ya + 1.9 < ys - 0.4:
            _lamp(dm, F, (p0 + p1) / 2, q, zu, round_=sp["lamp"] != "tube")
            _overhead(F, UNDER, (p0 + p1) / 2, q, zu, 1.15, q - 1.2, min(bd - 0.17, q + 1.2), lamp, lim=(p0, p1), rd=1.3)
    if CTX.rims is not None:                                                  # the lamps on the walls beside them (seen from the front, whoever stands there)
        for Fw, on in ((Fi, at),):
            m = at(0.6); o = Fa(Fw.o, Fw.r, Fw.n, Fw.L); k0 = len(CTX.rims.N)
            _pool(mb, o, inner, m, zu - 0.45, 1.7, 0.42, 2.1, [0.8 * v for v in lamp], lim=(0.0, Fw.L))
            CTX.rims.N[k0:] = [(0.0, -1.0)] * (len(CTX.rims.N) - k0)


def _roof_things(mb, b, W, D, H, zr, core, r, st):
    """Tank and its ladder on four storeys (three get their pressure from the main), aerial, vent pipes, the hatch the roofer climbs out of."""
    import backdrop_kit as kit_
    kit = CTX.kit
    if kit is None:
        return
    x0, x1, y0, y1 = core; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if st >= 4:
        kit_.water_tank(mb, kit, cx + r.uniform(-1.5, 1.5), cy + 0.4, zr, r)
    kit_.aerial(kit, r.choice((x0 + 1.2, x1 - 1.2)), y1 - 1.0, zr, CTX.xf[0] if CTX.xf else 0.0, r, 0.025, guys=True, tall=1.2)
    hx = x0 + (x1 - x0) * r.uniform(0.25, 0.4)
    box(mb, hx - 0.4, hx + 0.4, cy - 0.4, cy + 0.4, zr, zr + 0.5, "IW_Bldg_Concrete"); box(mb, hx - 0.46, hx + 0.46, cy - 0.46, cy + 0.46, zr + 0.5, zr + 0.56, "IW_Bldg_SteelGrey", skip=())
    for i in range(3):
        kit_.rod(kit, (x0 + (x1 - x0) * (0.2 + 0.3 * i), y0 + 1.1, zr), (x0 + (x1 - x0) * (0.2 + 0.3 * i), y0 + 1.1, zr + r.uniform(0.7, 1.0)), 0.10, "IW_Bldg_PipeGrey")


def _cafe_sign(mb, b, F, W, a0, a1, fl):
    from .signs import sign_band
    sb = SIGNS["by_building"].get(b["id"], {})
    if "band" in sb:
        sign_band(mb, F, a0 + 0.5, a1 - 0.5, fl[1] - 0.72, fl[1] - 0.18, sb["band"], True, d_out=0.12, d0=0.9, rim="IW_Bldg_FasciaBrown", sheets=False)      # one long board, one name
        # FR-716: the shop front goes on over the slab edge as brown sheet metal: the bare pale edge under the LED lamp was a blue band over the warm sign
        fbox(mb, F, 0.0, W - 2.6, fl[1] - 0.176, fl[1] + 0.095, 1.018, 1.032, "IW_Bldg_FasciaBrown", skip_back=False)


# ----------------------------------------------------------------------------------------------- the wooden block of two storeys (木造アパート)
def _wood_flats(mb, b, rng):
    """Eight one-room flats in two storeys of timber frame: steel gallery before the doors, one straight steel stair at the gable, a low metal roof that covers the gallery, washing
    machines, gas bottles. The floors keep the levels of the block that stood here in the layout, the roof ends lower (two storeys, not three)."""
    W, D = b["size"]; H = float(b["height"]); st = int(b["storeys"]); base = 0.1; sh = (H - 0.7) / st; fl = [base, base + sh]; r = own_rng("flats"); dm = dmb(mb)
    CTX.notes["own_roof"] = True
    g, bw = 1.0, 1.06; x0, x1 = -W / 2 + bw, W / 2; ya, yb = -D / 2 + g, D / 2 - 0.75; ze = fl[1] + sh - 0.09
    wall, rail, edge = _wall("paint_ivory"), "IW_Bldg_SteelBrown", "IW_Bldg_RailRust"
    walls(mb, [(x0, ya), (x1, ya), (x1, yb), (x0, yb)], 0.30, ze, wall)
    for F in rect_facades(x0, x1, ya, yb):                                    # foundation, drip strip
        o = 0.012 if F.n[1] else 0.0; fbox(mb, F, -o, F.L + o, 0.0, 0.30, 0.0, 0.012, "IW_Bldg_Base", extra_skip=[(0, 0, -1)])
        fbox(dm, F, -0.025, F.L + 0.025, 0.295, 0.315, 0.0, 0.025, rail)
        fbox(dm, F, -0.016, F.L + 0.016, fl[1] - 0.26, fl[1] - 0.06, 0.0, 0.016 + 0.001 * abs(F.r[1]), rail) if F.n[1] >= 0 else None      # belt board
    Fw = Fa((x0, ya, 0), (1, 0, 0), (0, -1, 0), x1 - x0); n = 4; uw = Fw.L / n; homes = [[_Home(k, i) for i in range(n)] for k in range(st if st < 3 else 2)]; lamp = _LAMP["tube"]
    fbox(mb, Fw, -bw, Fw.L, 0.0, base, 0.0, g, FLOOR, extra_skip=[(0, 0, -1)])
    # ---- the doors
    soffit = ze - 0.38
    for k, z in enumerate(fl):
        zt = fl[1] - 0.17 if k == 0 else soffit
        for i in range(n):
            h = homes[k][i]; da, wa = uw * i + 0.22 * uw, uw * i + 0.72 * uw
            _flat_door(mb, Fw, da, z, "IW_Bldg_DoorWoodSkin", -1, r, w=0.80, h=1.92, wood=True, near=k == 0)
            _win(mb, Fw, wa, z + 1.05, 0.90, 0.80, r, h, "small", grille=True)
            _cap(dm, Fw, wa + 0.62, z + 2.05) if k == 0 or i % 2 else None
            if (k, i) in ((0, 0), (0, 3), (1, 1), (1, 2)):
                _washer(mb, Fw, wa, z)
            else:
                pot_plant(dm, Fw, wa + r.uniform(-0.3, 0.3), z + 0.003, 0.2, r) if (k, i) in ((0, 1), (1, 3)) else None
            fbox(dm, Fw, da + 0.62 if i != 2 else da - 0.62, da + 0.80 if i != 2 else da - 0.44, z + 1.45, z + 1.80, 0.0, 0.12, "IW_Bldg_SteelGrey")      # meter; the wall lamp keeps its place beside the third door
            _lamp(dm, Fw, da, 0.52, zt, round_=False)
            _pool(mb, Fw, wall, da, z + 1.9, 1.25, 0.6, 1.8, [0.55 * v for v in lamp], zlim=(max(z, 0.31), zt))
            _overhead(Fw, UNDER, da, 0.52, zt, 1.3, 0.0, g - 0.06, [0.8 * v for v in lamp], lim=(-bw, Fw.L))
    # ---- gallery: steel frame on slim posts, deck of ribbed sheet
    z = fl[1]; a0, a1 = -bw, Fw.L
    _plate(mb, Fw, a0, a1, z, 0.0, g - 0.02, rail, th=0.05, under=UNDER, groove=False)
    for d0, d1 in ((0.0, 0.05), (g - 0.07, g - 0.02)):
        fbox(mb, Fw, a0, a1, z - 0.20, z - 0.05, d0, d1, rail, skip_back=False)
    for q in slots(a1 - a0, 0.4, 0.95):
        fbox(dm, Fw, a0 + q - 0.025, a0 + q + 0.025, z - 0.17, z - 0.05, 0.05, g - 0.07, edge, extra_skip=[Z, Fw.n])
    _bars(mb, Fw, a0 + 0.02, a1 - 0.02, z + 0.09, z + 1.10, g - 0.045, rail, pitch=0.135, far=True)
    _bars(mb, Fa(Fw.P(a1 - 0.045, 0, 0), Fw.n, Fw.r, g), 0.02, g - 0.08, z + 0.09, z + 1.10, 0.0, rail, pitch=0.135, far=True)
    _bars(mb, Fa(Fw.P(a0 + 0.045, 0, 0), Fw.n, mul(Fw.r, -1), g), 0.02, g - 0.08, z + 0.09, z + 1.10, 0.0, rail, pitch=0.135, far=True)
    for q in [a0 + 0.05] + [uw * i for i in range(n)] + [a1 - 0.05]:
        pa = q if q not in (0.0,) else 0.03
        fbox(mb, Fw, pa - 0.032, pa + 0.032, 0.0, z - 0.20, g - 0.075, g - 0.011, rail, skip_back=False, extra_skip=[Z])
        fbox(dm, Fw, pa - 0.024, pa + 0.024, z + 1.10, soffit, g - 0.069, g - 0.021, rail, skip_back=False, extra_skip=[Z, (0, 0, -1)]) if pa > 0 else None
        fbox(dm, Fw, pa - 0.08, pa + 0.08, base, base + 0.015, g - 0.12, g + 0.03, rail, skip_back=False)
    # ---- stair along the gable, from the back up to the front
    S = _Bay((-W / 2, -D / 2), (1, 0), (0, 1), w=bw, g=g, depth=4.4); t0 = g + 0.232 * 13
    zs = _flight(S, mb, 0.05, bw - 0.06, t0, g, base, z, 14, "steel", rail, edge)
    _slope_rail(S, mb, 0.05, t0, g, zs, rail); _slope_rail(S, mb, bw - 0.05, t0, g, zs, rail, bars=False)
    fbox(mb, Fa((-W / 2, D / 2, 0), (0, -1, 0), (-1, 0, 0), D), 0.4, D - g, 0.0, base, -bw, 0.0, FLOOR, extra_skip=[(0, 0, -1)])
    Fl = Fa((x0, yb, 0), (0, -1, 0), (-1, 0, 0), yb - ya); Fr = Fa((x1, ya, 0), (0, 1, 0), (1, 0, 0), yb - ya)
    _win(mb, Fl, 1.0, fl[1] + 1.2, 0.6, 0.6, r, homes[1][0], "frosted")
    for q, up, k in ((1.2, 1.2, 0), (1.2, 1.2, 1), (4.6, 0.95, 1)):
        _win(mb, Fr, q, fl[k] + up, 0.6 if q < 2 else 1.2, 0.6 if q < 2 else 1.0, r, homes[k][3], "frosted" if q < 2 else "sash")
    _letters(dm, Fl, Fl.L - 0.55, base + 0.62, 2, 4)
    _notice(dm, Fl, Fl.L - 1.45, base + 1.15, r, w=0.6, h=0.45)
    for i in range(2):                                                        # gas bottles on their chain, under the stair
        c = Fl.P(1.9 + 0.42 * i, 0.0, 0.24)
        tube(dm, [(c[0], c[1], base), (c[0], c[1], base + 1.02)], 0.182, "IW_Bldg_SteelGrey", sides=8)
        tube(dm, [(c[0], c[1], base + 1.02), (c[0], c[1], base + 1.10)], 0.150, "IW_Bldg_SteelGrey", sides=8, caps=True)
        tube(dm, [(c[0], c[1], base + 1.10), (c[0], c[1], base + 1.26)], 0.075, "IW_Bldg_SteelDark", sides=6, caps=True)
    fbox(dm, Fl, 1.65, 2.60, base + 0.72, base + 0.735, 0.43, 0.445, "IW_Bldg_AluFrame", skip_back=False)
    if "apt" in SIGNS["by_building"].get(b["id"], {}):
        _name_plate(mb, Fw, 1.15, z + 0.64, g - 0.015, SIGNS["by_building"][b["id"]]["apt"], w=1.7)
    # ---- back: sliding windows with a rail and poles for the washing
    Fb = Fa((x1, yb, 0), (-1, 0, 0), (0, 1, 0), x1 - x0)
    for k, zf in enumerate(fl):
        for i in range(n):
            a = uw * (i + 0.5); h = homes[k][n - 1 - i]
            _win(mb, Fb, a, zf + 0.35, 1.65, 1.65, r, h, amado=None)
            if k:
                _bars(mb, Fb, a - 1.0, a + 1.0, zf + 0.35, zf + 1.05, 0.42, rail, pitch=0.13, solid=False, far=True)
                for q in (a - 1.0, a + 1.0):
                    for zz in (0.36, 1.03):
                        fbox(dm, Fb, q - 0.015, q + 0.015, zf + zz - 0.015, zf + zz + 0.015, 0.0, 0.42, rail, extra_skip=[Fb.n])
                tube(dm, [Fb.P(a - 1.05, zf + 1.70, 0.40), Fb.P(a + 1.05, zf + 1.70, 0.40)], 0.016, "IW_Bldg_AluFrame", sides=5)
                if i % 2:                                          # on two arms at the wall
                    _cooler(mb, Fb, a + 1.10, zf - 0.10, d0=0.05, top=zf + 2.0)
                    for q in (a + 0.85, a + 1.32):
                        fbox(dm, Fb, q, q + 0.03, zf - 0.14, zf - 0.10, 0.0, 0.34, "IW_Bldg_SteelGrey"); pipe4(dm, Fb.P(q + 0.015, zf - 0.42, 0.0), Fb.P(q + 0.015, zf - 0.13, 0.30), 0.022, "IW_Bldg_SteelGrey")
                if i == 1:
                    hang_laundry(dm, Fb, a - 0.9, a + 0.8, zf + 1.70, 0.40, r)
                elif i == 2:
                    _bedding(mb, Fb, a - 0.30, zf + 1.05, 0.395, 0.445, r)
            else:
                _cooler(mb, Fb, a + 1.20, 0.1, d0=0.08, top=2.2)
    _few_cloths(mb); flush_walls()
    # ---- roof: one low gable of ribbed metal over body and gallery
    det, CTX.det = CTX.det, MB_() if CTX.det is not None else None; tmp = MB_()
    roof_pitched(tmp, x1 - x0, yb - ya, ze, ze + 0.30 * (yb - ya) / 2, "gable", "IW_Roof_MetalBlue", wall, overhang=g + 0.22, verge=0.30, t=0.06, fascia_mat="IW_Bldg_FasciaBrown", pipe_mat="IW_Bldg_PipeBrown")
    off = ((x0 + x1) / 2, (ya + yb) / 2, 0.0)
    mb.append(tmp, off=off)
    if CTX.det is not None:
        det.append(CTX.det, off=off)
    CTX.det = det


# ----------------------------------------------------------------------------------------------- offices, workshops, the clinic (research F6 section 2)
# front: "ribbon" = windows post to post between pilasters, "frame" = single windows in proud concrete frames, "fins" = a ribbon behind upright fins. stair = side of the front with the stair
# bay: blank wall and landing windows half a storey up. win = width of a window unit, pier / panel = tones of the wall's own finish (no new material), band = slab edges, right = what the
# ground floor has beside its glass front (no pilotis), sign = (from, to) as shares of the width, lit = (shop, sign) as the town's light was set with.
_OFFICES = {
    "b_origin_white_office": dict(front="frame", stair=None, win=1.65, band="IW_Bldg_Concrete", canopy=0.42, right="door", sign=(0.04, 0.96), lit=(True, True), frame="IW_Bldg_AluFrame",
                                  fewer={"IW_Window_LitNight": "IW_Window_Dark"}, shop_end=0.40),      # clear of the bicycles before it
    "b_builder_office": dict(front="ribbon", stair=None, win=1.75, pier="Tile45_Grey", right="shutter", lit=(True, False), frame="IW_Bldg_SashBronze", pier_top=1.75),
    "b_r122n_12": dict(front="ribbon", stair="right", win=1.50, pier="Tile45_White", panel="Tile45_Blue", sign=(0.05, 0.50), lit=(False, False), frame="IW_Bldg_AluFrame"),
    "b_r122s_09": dict(front="frame", stair="left", win=2.10, pier="Nicho_Tan", band="IW_Bldg_Concrete", sign=(0.02, 0.98), lit=(False, True), frame="IW_Bldg_SashBronze", hall="IW_Window_LitCool",
                       clear=0.35),                                          # a service cable is hooked to the wall right of the last window
    "b_r122s_10": dict(front="fins", stair="left", win=1.45, pier="Tile45_Grey", band="IW_Bldg_Concrete", sign=(0.02, 0.98), lit=(True, True), frame="IW_Bldg_AluFrame"),
    "b_rrw_00": dict(front="ribbon", stair="right", win=1.85, pier="Tile45_Beige", panel="Tile45_Beige", sign=(0.30, 0.72), lit=(False, True), frame="IW_Bldg_SashBlack"),
    "b_u2_f_001": dict(front="frame", stair="right", win=1.65, band="IW_Bldg_Concrete", right="door", sign=(0.03, 0.46), lit=(True, True), frame="IW_Bldg_AluFrame", fewer={"IW_Window_LitCool": "IW_Window_LitCoolEve"}),
}


def _ribbon(mb, F, a0, a1, z, h, unit, rng, frame, posts=True, fins=0.0, fin_z=None):
    """Band of windows from post to post: the strips of wall between the openings disappear behind upright profiles, a sill and a head run through."""
    dm = dmb(mb); n = max(1, int(round((a1 - a0) / unit))); bw = (a1 - a0) / n; post = 0.10
    for i in range(n):
        window(mb, F, a0 + bw * (i + 0.5), z, bw - 0.12 - post, h, rng, office=True, frame=frame)
    for i in range(n + 1):
        x = a0 + bw * i
        if fins:
            fbox(mb, F, x - 0.055, x + 0.055, fin_z[0], fin_z[1], 0.0, fins, "IW_Bldg_Concrete")
        elif posts:
            fbox(dm, F, max(a0, x - 0.062), min(a1, x + 0.062), z - 0.052, z + h + 0.052, 0.0, 0.034, frame, extra_skip=[Z, (0, 0, -1)])
    fbox(dm, F, a0, a1, z - 0.115, z - 0.052, 0.0, 0.062, frame)
    fbox(dm, F, a0, a1, z + h + 0.052, z + h + 0.098, 0.0, 0.042, frame)
    return n


def _framed(mb, F, a0, a1, z, h, unit, rng, frame, mat="IW_Bldg_Concrete"):
    """Single windows in proud frames of concrete: the frame throws a shadow, its lower side is the sill."""
    dm = dmb(mb); n = max(1, int((a1 - a0) / (unit + 0.42))); bw = (a1 - a0) / n
    for i in range(n):
        a = a0 + bw * (i + 0.5); w = min(unit, bw - 0.40); window(mb, F, a, z, w, h, rng, office=True, frame=frame)
        x0, x1, z0, z1 = a - w / 2 - 0.052, a + w / 2 + 0.052, z - 0.052, z + h + 0.052
        for q0, q1, c0, c1, d in ((x0 - 0.10, x1 + 0.10, z1, z1 + 0.10, 0.13), (x0 - 0.10, x1 + 0.10, z0 - 0.10, z0, 0.13), (x0 - 0.10, x0, z0, z1, 0.125), (x1, x1 + 0.10, z0, z1, 0.125)):
            fbox(mb, F, q0, q1, c0, c1, 0.0, d, mat, extra_skip=[] if c1 - c0 < 0.2 else [Z, (0, 0, -1)])


def _glass(mb, F, a0, a1, z0, z1, d, room, cloth, mat="IW_Window_Dark", hue=0, thing=0, u0=0, u1=1):
    mb.poly_n([F.P(a0, z0, d), F.P(a1, z0, d), F.P(a1, z1, d), F.P(a0, z1, d)], F.n, mat, pane_uv(Recipe(room, hue, 0, cloth, thing), u0, u1, 0, 1))


def _hall_door(mb, F, a, z, mat="IW_Window_Dark", w=0.95, h=2.1, side=0.55):
    """Glazed door of a stair hall: aluminium leaf with a pull bar and a kick plate, a fixed pane beside it, the closer above."""
    dm = dmb(mb); f = "IW_Bldg_AluFrame"; a0, a1 = a - w / 2, a + w / 2; b1 = a1 + side
    ok = cut(mb, F, a0 - 0.05, b1 + 0.05, z, z + h + 0.05); e = -0.06 if ok else 0.02
    for q0, q1, c0, c1 in ((a0 - 0.05, a0, z, z + h), (a1 - 0.025, a1 + 0.025, z, z + h), (b1, b1 + 0.05, z, z + h), (a0 - 0.05, b1 + 0.05, z + h, z + h + 0.05)):
        fbox(dm, F, q0, q1, c0, c1, e - 0.04, e + 0.05, f, skip_back=False)
    for q0, q1, c0, c1 in ((a0, a1 - 0.025, z + 0.01, z + 0.22), (a0, a1 - 0.025, z + h - 0.09, z + h), (a0, a0 + 0.075, z + 0.22, z + h - 0.09), (a1 - 0.10, a1 - 0.025, z + 0.22, z + h - 0.09), (a1 + 0.025, b1, z, z + 0.12)):
        fbox(dm, F, q0, q1, c0, c1, e - 0.02, e + 0.022, f)
    _glass(mb, F, a0 + 0.075, a1 - 0.10, z + 0.22, z + h - 0.09, e, STAIR, BARE, mat, u1=7 / 12); _glass(mb, F, a1 + 0.025, b1, z + 0.12, z + h, e, STAIR, BARE, mat, u0=8 / 12)      # one stair hall behind both panes
    fbox(dm, F, a0 + 0.10, a0 + 0.125, z + 0.85, z + 1.35, e + 0.055, e + 0.080, "IW_Bldg_SteelGrey", skip_back=False)
    for c in (0.90, 1.28):
        fbox(dm, F, a0 + 0.105, a0 + 0.12, z + c, z + c + 0.02, e + 0.02, e + 0.055, "IW_Bldg_SteelGrey")
    fbox(mb, F, a0 - 0.075, b1 + 0.075, z - 0.015, z + 0.012, min(e - 0.04, 0.0), 0.10, "IW_Bldg_Stone", skip_back=False)


def _dark_front(mb, F, a0, a1, h, base, door_at=0):
    """Glass front of an office after hours: rooms with their blinds behind the glass (the picture of a dark shop was a black hole)."""
    dm = dmb(mb); f = "IW_Bldg_AluFrame"; n = max(2, int(round((a1 - a0) / 1.25))); w = (a1 - a0) / n; d = 0.03; r = own_rng("dark front"); cl = r.choice((VENETIAN, VERTICAL, VENETIAN_UP))
    for i in range(n + 1):
        fbox(mb, F, a0 + w * i - 0.035, a0 + w * i + 0.035, 0.0, h - 0.08, 0.0, 0.09, f, extra_skip=[Z, (0, 0, -1)])
    fbox(mb, F, a0 - 0.035, a1 + 0.035, h - 0.08, h, 0.0, 0.09, f); fbox(dm, F, a0, a1, 2.12, 2.17, 0.0, 0.08, f)
    for i in range(n):
        x0, x1 = a0 + w * i + 0.035, a0 + w * (i + 1) - 0.035; c = cl if r.random() < 0.8 else BARE
        _glass(mb, F, x0, x1, 2.17, h - 0.08, d, OFFICE, BARE)
        if i == door_at:
            _glass(mb, F, x0 + 0.06, x1 - 0.06, 0.20, 2.04, d + 0.012, OFFICE, BARE)
            for q0, q1, c0, c1 in ((x0, x0 + 0.06, base, 2.12), (x1 - 0.06, x1, base, 2.12), (x0 + 0.06, x1 - 0.06, base, 0.20), (x0 + 0.06, x1 - 0.06, 2.04, 2.12)):
                fbox(dm, F, q0, q1, c0, c1, 0.0, 0.065, f)
            fbox(dm, F, x1 - 0.13, x1 - 0.105, 0.85, 1.30, 0.10, 0.125, "IW_Bldg_SteelGrey", skip_back=False)
            fbox(mb, F, x0, x1, 0.0, base, 0.0, 0.07, "IW_Bldg_Stone", extra_skip=[(0, 0, -1)])
        else:
            _glass(mb, F, x0, x1, 0.32, 2.12, d, OFFICE, c)
            fbox(mb, F, x0, x1, 0.0, 0.32, 0.0, 0.06, "IW_Bldg_SteelDark", extra_skip=[(0, 0, -1)])


def _guard(dm, x, y, s, faces):
    """Yellow and black corner guard on a pillar of 50 cm: strips of rubber on its two outer edges, 0.25 to 1.05 m high, scraped."""
    for nx, ny in faces:
        F = Fa((x + (nx * s if nx else -s if ny < 0 else s), y + (ny * s if ny else -s if nx > 0 else s), 0), (-ny, nx, 0), (nx, ny, 0), 2 * s)
        for q0, q1 in ((0.0, 0.055), (2 * s - 0.055, 2 * s)):
            for k in range(4):
                frect(dm, F, q0, q1, 0.25 + 0.2 * k, 0.45 + 0.2 * k, 0.012, "IW_Bldg_SafetyYellow" if k % 2 == 0 else "IW_Bldg_SteelDark")


def _pilotis(mb, x0, x1, y0, y1, zg, cols, col_mat, F, lamps, lit=True, floor=0.02, bays=True, doors=()):
    """Parking under a building: beams between the pillars, a ceiling of boards, tubes, rain pipes at the pillars, wheel stops, white lines. (x0, y0) front left; doors = parts of the back wall nobody may park before."""
    dm = dmb(mb); C = "IW_Bldg_Concrete"; s = 0.25
    fr = lambda y: Fa((x0, y, 0), (1, 0, 0), (0, -1, 0), x1 - x0)
    box(mb, x0 + 0.03, x1 - 0.03, y0 + 0.03, y0 + 0.38, zg - 0.40, zg - 0.001, C, skip=(Z,))
    for x in (x1 - 0.38,) + ((x0 + 0.03,) if x0 < -abs(x1) + 0.1 else ()):
        box(mb, x, x + 0.35, y0 + 0.38, y1, zg - 0.40, zg - 0.001, C, skip=(Z, (0, -1, 0), (0, 1, 0)))
    for px, py in cols:
        box(mb, px - s, px + s, py - s, py + s, 0, zg, col_mat, skip=(Z, (0, 0, -1)))
        _guard(dm, px, py, s, ((0, -1), (1 if px < (x0 + x1) / 2 else -1, 0)))
        if x0 + 0.6 < px < x1 - 0.6 and py < y0 + 0.6:
            box(mb, px - 0.15, px + 0.15, y0 + 0.38, y1, zg - 0.36, zg - 0.001, C, skip=(Z, (0, -1, 0), (0, 1, 0)))
            _downpipe(dm, fr(py + s), px - x0 + 0.12, 0.03, zg - 0.36, -0.07, hopper=False, mat="IW_Bldg_PipeGrey")
    y = y0 + 1.75
    while y < y1 - 0.5:                                                       # joints of the ceiling boards
        mb_ = [(x0 + 0.4, y - 0.008, zg - 0.009), (x1 - 0.4, y - 0.008, zg - 0.009), (x1 - 0.4, y + 0.008, zg - 0.009), (x0 + 0.4, y + 0.008, zg - 0.009)]
        dm.poly_n(mb_, (0, 0, -1), "IW_Bldg_JointDark"); y += 0.91
    G = fr(y0)
    for a, d in lamps:
        _lamp(dm, G, a - x0, d, zg, round_=False)
        if lit:
            _overhead(G, UNDER, a - x0, d, zg, 1.7, d - 1.5, min(-0.42, d + 1.5), [0.9 * v for v in _LAMP["tube"]], lim=(0.4, x1 - x0 - 0.4), rd=1.6)
    if bays:
        n = max(1, int((x1 - x0 - 0.6) // 2.45)); w = (x1 - x0 - 0.5) / n
        for i in range(n + 1):
            a = x0 + 0.25 + w * i
            if 0 < i < n:
                dm.poly_n([(a - 0.05, y0 + 0.75, floor + 0.004), (a + 0.05, y0 + 0.75, floor + 0.004), (a + 0.05, y1 - 0.25, floor + 0.004), (a - 0.05, y1 - 0.25, floor + 0.004)], Z, "IW_Bldg_SiteBoard")
            if i < n:
                for q in (0.28, 0.72) if not any(d0 < a - x0 + w and d1 > a - x0 for d0, d1 in doors) else ():
                    fbox(dm, fr(y1 - 0.62), a - x0 + w * q - 0.30, a - x0 + w * q + 0.30, floor, floor + 0.10, 0.0, 0.13, C, skip_back=False, extra_skip=[(0, 0, -1)])


def _office_side(mb, F, fl, sh, z0, H, wm, front_right, stair_side, rng):
    """Side wall of an office: toilets over each other with their vents, one office window near the street, joints, a rain pipe. front_right: the street is at the right end of this wall."""
    dm = dmb(mb); L = F.L; at = (lambda q: L - q) if front_right else (lambda q: q)
    for k, zf in enumerate(fl):
        if k == 0:
            continue
        window(mb, F, at(L * 0.66), zf + 1.35, 0.6, 0.65, rng, small=True, office=True, kind="frosted")
        _cap(dm, F, at(L * 0.66 + 0.62), zf + 1.95)
        if not stair_side:
            window(mb, F, at(2.35), zf + 0.95, 1.5, 1.2, rng, office=True)
        elif k < len(fl) - 1:
            window(mb, F, at(L * 0.86), zf + sh - 0.35, 0.6, 1.0, rng, office=True, kind="fix")
    if any(t in wm for t in ("Tile45", "Nicho")):
        _joints(mb, F, 0.0, L, z0, H - 0.05, [z - 0.12 for z in fl[1:]], every=3.6)
    _downpipe(dm, F, at(0.20), 0.0, H - 0.75, 0.06, mat="IW_Bldg_PipeIvory")


def build_office(mb, b, rng):
    """W§4 F: offices, a builder, a cram school, the clinic on pilotis (b_p2_clinic, W§3.3)."""
    if b["id"] == "b_p2_clinic":
        return _clinic(mb, b, rng)
    sp = _OFFICES.get(b["id"]) or dict(front="ribbon", stair="left", win=1.7, sign=(0.05, 0.5), lit=(False, False), frame="IW_Bldg_AluFrame")
    W, D = b["size"]; wm = wall_mat_of(b); H = float(b["height"]); st = int(b["storeys"]); pil = b.get("ground") == "pilotis"; gh, base, par = 3.0, 0.1, 0.6
    fl, sh, _ = storey_plan(b, base, ground_h=gh, parapet=par); sb = SIGNS["by_building"].get(b["id"], {}); zg = base + gh; dm = dmb(mb); up = rect(W, D); r = own_rng("office"); STONE = "IW_Bldg_Concrete"
    pier = "IW_Bldg_W" + sp["pier"] if "pier" in sp else wm; band = sp.get("band", pier); shop_lit, sign_lit = sp["lit"]
    Fs = rect_facades(-W / 2, W / 2, -D / 2, D / 2); F = Fs[0]
    cols_a = [0.25, W - 0.25] + ([W / 2] if W > 9 else [])
    if pil:
        walls(mb, up, zg, H, wm); walls(mb, rect(W, D / 2, -W / 2, 0.0), 0, zg, wm)
        mb.poly([(p[0], p[1], zg) for p in up][::-1], UNDER)
        box(mb, -W / 2 + 0.005, W / 2 - 0.005, -D / 2 + 0.005, 0.0, 0, 0.02, "IW_Bldg_ConcretePad", skip=((0, 0, -1),))
        Fe = Fa((-W / 2, 0.0, 0), (1, 0, 0), (0, -1, 0), W); lamps = [(-W / 4, -D / 4), (W / 4, -D / 4)] if b["id"] != "b_r122s_10" else [(-W / 4, -1.2)]      # the lamp over the right bay there is the layout's (lights_r2.HALL)
        if shop_lit:
            shopfront(mb, Fe, W * 0.55, W - 0.6, 2.6, lit=True, rng=rng, door_at=0, floor=0.05, office=True)
        else:
            _dark_front(mb, Fe, W * 0.55, W - 0.6, 2.6, 0.05)
        _pilotis(mb, -W / 2, W / 2, -D / 2, 0.0, zg, [(a - W / 2, -D / 2 + 0.25) for a in cols_a], STONE, F, lamps, doors=((0.6, 2.2), (W * 0.55, W * 0.55 + 1.2)))
        # the stair hall behind the parking places: glazed door, letter boxes, the board of the firms, meters, a hose box
        _hall_door(mb, Fe, 1.15, 0.05, mat=sp.get("hall", "IW_Window_LitCoolEve")); _letters(dm, Fe, 2.55, 0.95, 2, st); _notice(dm, Fe, 3.55, 1.15, r, w=0.8, h=0.75); _extinguisher(dm, Fe, 4.35, 0.32)
        fbox(dm, Fe, W * 0.55 - 0.95, W * 0.55 - 0.30, 1.05, 1.95, 0.0, 0.16, "IW_Bldg_SteelGrey"); tube(dm, [Fe.P(W * 0.55 - 0.62, 1.95, 0.05), Fe.P(W * 0.55 - 0.62, zg - 0.01, 0.05)], 0.022, "IW_Bldg_PipeGrey", sides=5)
        _pool(mb, Fe, wm, 1.4, 2.75, 1.4, 0.3, 2.3, [0.6 * v for v in _LAMP["tube"]], lim=(0.0, W * 0.5), zlim=(0.02, zg - 0.01)); _lamp(dm, Fe, 1.4, 0.45, zg, round_=False)
        z_low = zg
    else:
        walls(mb, up, 0, H, wm); box(mb, -W / 2 - 0.01, W / 2 + 0.01, -D / 2 - 0.01, D / 2 + 0.01, 0, base, "IW_Bldg_Base"); z_low = base
        shopfront(mb, F, 0.55, W * 0.5 - sp.get("shop_end", 0.25), 2.7, lit=shop_lit, rng=rng, door_at=0, floor=base, office=True)
        q0, q1 = W * 0.5 + 0.30, W - 0.55
        if sp.get("right") == "shutter":                                      # store of the builder: a roller shutter one drives a small van behind
            shutter(mb, F, q0, q1 - 0.15, 2.6, own_rng("shutter"))
        else:
            _hall_door(mb, F, q0 + 0.62, base); _letters(dm, F, q0 + 2.05, base + 0.90, 1, 3)
            if q1 - q0 > 4.2:
                window(mb, F, q1 - 1.15, base + 0.85, 1.5, 1.2, rng, office=True, grille=True); _lamp(dm, F, q0 + 0.62, 0.30, 2.62, round_=False)
    roof_flat(mb, up, H, par)
    # ---- the frame of the front: pilasters over the pillars, slab edges, a stair bay
    z_top = H - sp.get("pier_top", 0.17); stair = sp["stair"]; sw = 2.35; lines = sorted(set(cols_a)); lo, hi = 0.5, W - 0.5
    if stair == "left":
        lines = [a for a in lines if a < 0.5 or a > sw + 2.0] + [sw + 0.2]
    elif stair == "right":
        lines = [a for a in lines if a > W - 0.5 or a < W - sw - 2.0] + [W - sw - 0.2]
    lines.sort()
    if sp["front"] != "frame" or stair:
        for a in lines:
            half = 0.25 if a in (0.25, W - 0.25) else 0.20
            zt = H - 0.17 if a in (0.25, W - 0.25) else z_top
            for q0, q1, d in pole_pieces(F, a - half, a + half, H * 0.6, 0.07):
                fbox(mb, F, q0, q1, z_low, zt, 0.0, d, pier, extra_skip=[(0, 0, -1)])
    for (l0, l1) in zip(lines, lines[1:]):
        a0 = l0 + (0.25 if l0 == 0.25 else 0.20) + 0.02; a1 = l1 - (0.25 if l1 == W - 0.25 else 0.20) - 0.02
        is_stair = stair == "left" and l0 == lines[0] or stair == "right" and l1 == lines[-1]
        for k in range(1, st):
            zf = fl[k]
            if is_stair:
                if k < st - 1 or st == 2:                                     # landing: half a storey up
                    window(mb, F, (a0 + a1) / 2, zf + sh * 0.5 + 0.75, 1.15, 1.15, rng, office=True, kind="fix", frame=sp["frame"], glass=(sp.get("hall", "IW_Window_LitCoolEve"), Recipe(STAIR, 0, 0, BARE, 0)))
            elif sp["front"] == "frame":
                _framed(mb, F, a0, a1 - (sp.get("clear", 0.0) if l1 == lines[-1] else 0.0), zf + 0.85, 1.35, sp["win"], rng, sp["frame"])
            else:
                if "panel" in sp:                                             # spandrel in the second tone of the tile
                    fbox(mb, F, a0, a1, zf + (0.72 if k == 1 else 0.02), zf + 0.73 - (0.0 if k > 1 else -0.004), 0.0, 0.022, "IW_Bldg_W" + sp["panel"]) if k > 1 else None
                _ribbon(mb, F, a0, a1, zf + 0.85, 1.35, sp["win"], rng, sp["frame"], fins=0.26 if sp["front"] == "fins" else 0.0, fin_z=(zf + 0.62 if k == 1 else zf - 0.02, zf + sh - 0.30))
        for k in range(2, st) if not is_stair else ():                        # slab edges; none in the stair bay, whose windows sit there
            fbox(mb, F, a0 - 0.02, a1 + 0.02, fl[k] - 0.30, fl[k] - 0.02, 0.0, 0.055, band); frect_down(dm, F, a0, a1, 0.012, 0.030, fl[k] - 0.303, "IW_Bldg_JointDark")
            CTX.notes.setdefault("stains", []).append((F, a0 + 0.1 + r.random() * (a1 - a0 - 0.2), fl[k] - 0.30, 0.18, "water"))
        if sp["front"] != "frame" and "raised" not in sb:                     # crown
            fbox(mb, F, a0 - 0.02, a1 + 0.02, H - 0.62, H - 0.17, 0.0, 0.055, band)
    if sp.get("canopy"):                                                      # thin slabs over the windows and over the door, as in the seventies
        for z in [zf + 2.52 for zf in fl[1:]] + [2.84]:
            for q0, q1, d in pole_pieces(F, 0.12, W - 0.12, z, sp["canopy"]):
                fbox(mb, F, q0, q1, z, z + 0.10, 0.0, d, STONE); frect_down(dm, F, q0 + 0.03, q1 - 0.03, d - 0.075, d - 0.05, z - 0.004, "IW_Bldg_JointDark")
            CTX.notes.setdefault("stains", []).append((F, W * (0.2 + 0.6 * r.random()), z, 0.3, "water"))
    if "band" in sb:
        s0, s1 = sp["sign"]; sign_band(mb, F, W * s0, W * s1, zg + 0.05, zg + 0.62, sb["band"], sign_lit, sheets=s1 - s0 > 0.6)
    if "raised" in sb:                                                        # the builder's old raised characters on the tiles (W§3.4)
        text_board(mb, F, W * 0.15, W * 0.85, H - 1.55, H - 0.75, 0.03, sb["raised"], "IW_Bldg_SignBand")
    # ---- sides and back
    if b["id"] in _BARE:                                                      # its left wall carries the painted sign of the car park (marks.WALL_MARKS)
        side_windows(mb, Fs[1], fl[1:], sh, rng, density=0.5, office=True); _downpipe(dm, Fs[1], 0.20, 0.0, H - 0.75, 0.06, mat="IW_Bldg_PipeIvory")
    else:
        _office_side(mb, Fs[1], fl, sh, zg if pil else base, H, wm, False, stair == "right", rng); _office_side(mb, Fs[3], fl, sh, zg if pil else base, H, wm, True, stair == "left", rng)
    back_fill(mb, b, Fs[2], base, fl, "office", door_p=0.9)
    for F2 in (Fs[1], Fs[3]):
        side_fill(mb, F2, base, "office")
    flat_rainpipe(mb, Fs[2], H)
    for m in (mb, dm):                                                        # a rare small pane takes the look of a common one: no more materials than the house had
        _become(m, sp.get("fewer", {}))


_BARE = ("b_origin_white_office",)


def _strip(mb, pts, z0, z1, d0, d1, mat, faces="ftb"):
    """Profile that follows an open line of the plan (outside on the right), mitred at its corners: front, top, bottom."""
    n = []
    for i in range(len(pts) - 1):
        dx, dy = pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]; k = math.hypot(dx, dy); n.append((dy / k, -dx / k))
    off = []
    for i, p in enumerate(pts):
        a, c = n[max(0, i - 1)], n[min(len(n) - 1, i)]; m = (a[0] + c[0], a[1] + c[1]); k = 2.0 / (m[0] ** 2 + m[1] ** 2)
        off.append(lambda d, p=p, m=m, k=k: (p[0] + m[0] * k * d, p[1] + m[1] * k * d))
    for i in range(len(pts) - 1):
        a, c = off[i], off[i + 1]; nn = (n[i][0], n[i][1], 0.0)
        if "f" in faces:
            mb.poly_n([a(d1) + (z0,), c(d1) + (z0,), c(d1) + (z1,), a(d1) + (z1,)], nn, mat)
        for q, z, u in (("t", z1, 1), ("b", z0, -1)):
            if q in faces:
                mb.poly_n([a(d0) + (z,), c(d0) + (z,), c(d1) + (z,), a(d1) + (z,)], (0, 0, u), mat)


def _clinic(mb, b, rng):
    """b_p2_clinic (W§3.3): red-brown tiles below, a white tiled volume with a round corner and one dark band of windows above, a parking place under it. Its name stands on a red board without the
    cross that clinics may not use; a screen of slats hides the machines on the roof."""
    W, D = b["size"]; H = float(b["height"]); gh, base, par = 3.0, 0.1, 0.6; fl, sh, _ = storey_plan(b, base, ground_h=gh, parapet=par); zg = base + gh; dm = dmb(mb)
    CTX.notes["wall_age"] = 0.12                                              # a practice washes its front
    white, red, dark = "IW_Bldg_WTile45_White", "IW_Bldg_BrickRed", "IW_Bldg_SashBlack"; R, N = 3.2, 18; cx, cy = W / 2 - R, -D / 2 + R
    arc = [(cx + R * math.sin(math.pi / 2 * i / N), cy - R * math.cos(math.pi / 2 * i / N)) for i in range(N + 1)]
    up = [(-W / 2, -D / 2)] + arc + [(W / 2, D / 2), (-W / 2, D / 2)]
    walls(mb, up, zg, H, white); mb.poly([(p[0], p[1], zg) for p in up][::-1], UNDER)
    encl, back = rect(W / 2 + 0.5, D, -W / 2, -D / 2), rect(W / 2 - 0.5, 4.0, 0.5, D / 2 - 4.0)
    for e in (encl, back):
        walls(mb, e, 0, zg, red)
    box(mb, 0.5, W / 2 - 0.005, -D / 2 + 0.005, D / 2 - 4.0, 0, 0.02, "IW_Bldg_PilotisFloor", skip=((0, 0, -1),))
    for fi in range(len(mb.F) - 1, -1, -1):                                   # floor picture: 5 m to a repeat
        if mb.mats[mb.MI[fi]] == "IW_Bldg_PilotisFloor":
            mb.UV[fi] = [((mb.V[v][0] - 0.5) / (W / 2 - 0.5), (mb.V[v][1] + D / 2) / 5.0) for v in mb.F[fi]]
    Fs = rect_facades(-W / 2, W / 2, -D / 2, D / 2); F = Fs[0]
    Fe = Fa((-W / 2, -D / 2, 0), (1, 0, 0), (0, -1, 0), W / 2 + 0.5); shopfront(mb, Fe, 1.0, W / 2 - 0.8, 2.6, lit=True, rng=rng, door_at=1, floor=0.05)
    cols = [(W / 2 - 0.25, 0.0), (W / 2 - 0.25, D / 2 - 4.25), (0.75, -D / 2 + 0.25), (W / 2 - 0.25, -D / 2 + 0.25)]
    # beams follow the volume above: straight ones between the pillars, set back from the round corner
    C = "IW_Bldg_Concrete"; y1 = D / 2 - 4.0
    box(mb, 1.0, W / 2 - 0.5, -D / 2 + R - 0.15, -D / 2 + R + 0.15, zg - 0.38, zg - 0.001, C, skip=(Z,)); box(mb, W / 2 - 0.42, W / 2 - 0.08, -D / 2 + R, y1, zg - 0.38, zg - 0.001, C, skip=(Z, (0, 1, 0)))
    box(mb, 0.5, W / 2 - 0.42, 1.0, 1.3, zg - 0.38, zg - 0.001, C, skip=(Z, (-1, 0, 0), (1, 0, 0)))
    for px, py in cols:
        box(mb, px - 0.25, px + 0.25, py - 0.25, py + 0.25, 0, zg, red, skip=(Z, (0, 0, -1))); _guard(dm, px, py, 0.25, ((0, -1), (-1, 0) if px > 2 else (1, 0)))
    G = Fa((0.5, -D / 2, 0), (1, 0, 0), (0, -1, 0), W / 2 - 0.5)
    for a, d in ((2.4, -1.6), (6.6, -1.9), (2.4, -5.9), (6.8, -5.9), (4.6, -9.6)):
        _lamp(dm, G, a, d, zg, round_=False); _overhead(G, UNDER, a, d, zg, 1.5, d - 1.2, min(-0.1, d + 1.2), [0.85 * v for v in _LAMP["tube"]], lim=(0.05, G.L - 0.5), rd=1.5)
    Fb = Fa((0.5, y1, 0), (1, 0, 0), (0, -1, 0), W / 2 - 0.5)                  # back wall of the parking place: staff door, hose, wheel stops, a rubber strip where bumpers touch
    _flat_door(mb, Fb, 1.0, 0.02, "IW_Bldg_DoorSteelGrey", 1, own_rng("clinic")); _extinguisher(dm, Fb, 1.95, 0.32); _lamp(dm, Fb, 1.0, 0.25, 2.45, round_=False)
    fbox(dm, Fb, 2.4, Fb.L - 0.7, 0.42, 0.56, 0.0, 0.03, "IW_Bldg_SteelDark")
    for a in (3.4, 5.0, 6.2, 7.8):
        fbox(dm, Fb, a - 0.3, a + 0.3, 0.02, 0.12, 0.55, 0.68, C, skip_back=False, extra_skip=[(0, 0, -1)])
    Fw = Fa((0.5, y1, 0), (0, -1, 0), (1, 0, 0), y1 + D / 2)                   # wall of the practice beside it: a stack and the gas pipe to the kitchen upstairs
    _downpipe(dm, Fw, 1.2, 0.03, zg, 0.06, hopper=False); tube(dm, [Fw.P(1.5, 0.6, 0.04), Fw.P(1.5, zg, 0.04)], 0.018, "IW_Bldg_PipeIvory", sides=5)
    # ---- one band of windows from the left end round the corner
    zw, hw = fl[1] + 0.85, 1.35; flat = W - R
    _ribbon(mb, F, 0.75, flat - 0.02, zw, hw, 1.98, rng, dark)
    Fr = Fa((W / 2, cy, 0), (0, 1, 0), (1, 0, 0), D - R); rr = 5.9
    _ribbon(mb, Fr, 0.02, rr, zw, hw, 1.98, rng, dark)
    home = CTX.notes["homes"].get(("office", 1)) if "homes" in CTX.notes else None; M5 = 5
    for i in range(M5):                                                       # five flat panes round the corner
        t0, t1 = math.pi / 2 * i / M5, math.pi / 2 * (i + 1) / M5; q = R + 0.016 + R * (1 - math.cos((t1 - t0) / 2)); p0, p1 = [(cx + q * math.sin(t), cy - q * math.cos(t)) for t in (t0, t1)]
        k = math.hypot(p1[0] - p0[0], p1[1] - p0[1]); rx = ((p1[0] - p0[0]) / k, (p1[1] - p0[1]) / k, 0.0); Fc = Fa((p0[0], p0[1], 0), rx, (rx[1], -rx[0], 0.0), k)
        g = home.window(Fc, k / 2, zw, k, hw, "office", True) if home else (None, Recipe(OFFICE, 0, 0, VENETIAN, 0)); m = _count(g[0], Fc, k / 2, zw); mb.poly_n([Fc.P(0.03, zw - 0.02, 0), Fc.P(k - 0.03, zw - 0.02, 0), Fc.P(k - 0.03, zw + hw + 0.02, 0), Fc.P(0.03, zw + hw + 0.02, 0)], Fc.n, m, pane_uv(g[1], 0, 1, 0, 1))
        for q0, q1 in ((-0.02, 0.035), (k - 0.035, k + 0.02)):
            fbox(dm, Fc, q0, q1, zw - 0.05, zw + hw + 0.05, -0.05, 0.022 + 0.001 * i, dark, skip_back=False, extra_skip=[Z, (0, 0, -1)])
    line = [(-W / 2 + 0.75, -D / 2)] + arc + [(W / 2, cy + rr)]
    _strip(dm, line, zw - 0.17, zw - 0.045, 0.0, 0.075, "IW_Bldg_AluFrame"); _strip(dm, line, zw + hw + 0.045, zw + hw + 0.14, 0.0, 0.065, dark)
    _strip(mb, [(-W / 2, -D / 2)] + arc + [(W / 2, D / 2)], zg - 0.001, zg + 0.16, 0.0, 0.05, "IW_Bldg_Concrete"); _strip(dm, [(-W / 2, -D / 2)] + arc + [(W / 2, D / 2)], H - 1.62, H - 1.605, 0.0, 0.004, "IW_Bldg_JointSeal", "f")
    _joints(mb, Fs[1], R + 0.02, D, zg + 0.2, zw - 0.2, []); _joints(mb, F, 0.0, flat, zg + 0.2, zw - 0.2, [])
    # ---- signs: the cell of the atlas has a white cross at its left end; the board shows only the name
    r0 = SIGNS["band"].get("clinic")
    if r0:
        u0, v0, u1, v1 = r0; name = (u0 + (u1 - u0) * 0.262, v0, u1, v1)
        fbox(mb, F, 0.8, 7.8, H - 1.45, H - 0.3, 0.0, 0.16, "IW_Bldg_SteelGrey"); board_face(mb, F, 0.83, 7.77, H - 1.42, H - 0.33, 0.165, "IW_Bldg_SignBandLit", name, aspect=3.05)
    sign_blade(mb, F, 0.15, zg + 0.2, zg + 3.0, "clinic_v", True)
    roof_flat(mb, up, H, par)
    kit = CTX.kit
    if kit is not None:                                                       # slats before the machines on the roof
        Fk = Fa((-W / 2, -D / 2 + 1.2, 0), (1, 0, 0), (0, -1, 0), W)
        for k in range(7):
            fbox(kit, Fk, 8.6, 15.4, H + 0.02 + 0.17 * k, H + 0.12 + 0.17 * k, 0.0, 0.03, "IW_Bldg_SashWhite", skip_back=False, extra_skip=[Fk.r, mul(Fk.r, -1)])
        for a in (8.7, 10.9, 13.1, 15.3):
            fbox(kit, Fk, a - 0.03, a + 0.03, H - 0.55, H + 1.2, -0.06, 0.0, "IW_Bldg_SteelGrey", skip_back=False)
        for a in (9.4, 11.6, 13.8):
            fbox(kit, Fk, a - 0.45, a + 0.45, H - 0.5, H + 0.85, -1.0, -0.65, "IW_Bldg_ACBody", skip_back=False)
    Fl = Fs[3]
    for a in slots(Fl.L, 1.5, 3.0):
        window(mb, Fl, a, fl[1] + 0.85, 1.6, 1.3, rng, office=True, cheap=True)
    back_fill(mb, b, Fs[2], base, fl, "office", door_p=0.9)
    for F2 in (Fs[1], Fs[3]):
        side_fill(mb, F2, base, "office")
    flat_rainpipe(mb, Fs[2], H)
