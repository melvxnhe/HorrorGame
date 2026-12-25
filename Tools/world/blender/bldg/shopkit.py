"""shopkit.py - the parts of a small Japanese shop house of 1955 to 1990 (type C): the flat front that ends as a mask before a low roof, tile frames, sheet cladding and
louvres, roller shutters between posts, awnings with folds, sign boxes, blades, and the things by which one knows a trade from the other side of the street.
shops.py puts them together, one function per shop. Pictures: textures/bldg_tex/shopboards.py; research/F5_F10_shops_cafe.md sections 2.1 to 2.4, 6.
Contracts: Design/AssetQuality/buildings/MODULES.md."""
import json
import math
import os

from .core import (CTX, M, REPO, T, Z, add, bevel_slab, box, cross, dmb, dot, fbox, fprofile, frect, mul, norm, own_rng, pipe4, pole_pieces, rect, rect_facades, rect_uv, sub, tube)
from .walls import TRIM_WALLS, corner_finish, cut, walls, wallq
from .windows import window
from .roofs import ROOF_STYLE, ridge_stack, roof_flat, roof_plane
from .balcony import balcony
from .marks import mark

BOARD_INDEX = os.path.join(REPO, "Assets/Iwatsuki/Art/Textures/Bldg_ShopBoards/Bldg_ShopBoards_index.json")

# sign boxes: the same two pictures, lit by the hour. "...LitShop" is out at night (shops close at seven), "...LitAll" is the snack bar and the store
_LIT, _EM = T("ShopLit"), T("ShopLit", "Emission")
M("IW_Bldg_SignBandLitShop", (1, 1, 1), _LIT, None, 0.35, emission=(0.95, 0.94, 0.90), emissionTex=_EM, note="sign box of an open shop, light of its tubes in the picture")
M("IW_Bldg_SignBandLitShop_Night", (1, 1, 1), _LIT, None, 0.35, note="the shop is closed, its sign is out")
M("IW_Bldg_SignBandLitAll", (1, 1, 1), _LIT, None, 0.35, emission=(0.95, 0.94, 0.90), emissionTex=_EM, note="convenience store: lit all night")
M("IW_Bldg_SignBandLitAll_Night", (1, 1, 1), _LIT, None, 0.35, emission=(0.62, 0.61, 0.585), emissionTex=_EM, note="night gain x2.0 instead of x1.3 (rule of FR-20)")
M("IW_Bldg_SignVertLitShop", (1, 1, 1), _LIT, None, 0.35, emission=(0.95, 0.94, 0.90), emissionTex=_EM, note="blades and the barber's pole: they throw no light of their own")
M("IW_Bldg_SignVertLitShop_Night", (1, 1, 1), _LIT, None, 0.35, note="out at night")
M("IW_Bldg_SignVertLitAll", (1, 1, 1), _LIT, None, 0.35, emission=(0.95, 0.94, 0.90), emissionTex=_EM, note="blade of the snack bar, on until late")
M("IW_Bldg_SignVertLitAll_Night", (1, 1, 1), _LIT, None, 0.35, emission=(0.62, 0.61, 0.585), emissionTex=_EM)
M("IW_Bldg_ShopBoards", (1, 1, 1), T("ShopBoards"), None, 0.18, note="painted boards, unlit blades, awnings, plates and paper")
M("IW_Bldg_SignSpotShop", (1, 1, 1), T("ShopBoards"), None, 0.25, emission=(0.62, 0.50, 0.33), emissionTex=T("ShopBoards"), note="wooden board under two small lamps, evening only")
M("IW_Bldg_SignSpotShop_Night", (1, 1, 1), T("ShopBoards"), None, 0.25, note="night: the lamps over the board are off")
# tiles (one grey picture, colour by material), sheet metal
for _n, _c in {"Brown": (0.50, 0.33, 0.25), "Navy": (0.25, 0.31, 0.42), "Cream": (0.98, 0.90, 0.74), "Moss": (0.40, 0.46, 0.36), "Slate": (0.46, 0.46, 0.47), "Wine": (0.50, 0.25, 0.23)}.items():
    M(f"IW_Bldg_ShopTile{_n}", _c, T("ShopTile"), T("ShopTile", "Normal"), 0.40, tiling=(1 / 0.908, 1 / 0.90), note="tile slips round a shop front")
for _n, _c in {"White": (1.0, 1.0, 0.97), "Aqua": (0.66, 0.86, 0.88), "Green": (0.42, 0.62, 0.50)}.items():
    M(f"IW_Bldg_ShopSq{_n}", _c, T("ShopTileSq"), T("ShopTileSq", "Normal"), 0.60, tiling=(1 / 0.60, 1 / 0.60), note="100 mm square tiles, glazed")
M("IW_Bldg_SidingBrown", (0.52, 0.42, 0.34), T("Siding"), T("Siding", "Normal"), 0.35, 0.15, tiling=(0.5, 0.5))
M("IW_Bldg_SidingIvory", (0.93, 0.90, 0.80), T("Siding"), T("Siding", "Normal"), 0.35, 0.15, tiling=(0.5, 0.5))
for _n, _c in {"Brown": (0.58, 0.46, 0.38), "Green": (0.56, 0.68, 0.60), "Cream": (0.92, 0.85, 0.70), "Blue": (0.56, 0.66, 0.78)}.items():
    M(f"IW_Bldg_Shutter{_n}", _c, T("Shutter"), T("Shutter", "Normal"), 0.30, 0.15, note="painted roller shutter")
# plain paints
M("IW_Bldg_ShopDim", (0.30, 0.28, 0.25), None, None, 0.1, note="inside of a dark shop", finish="render")
M("IW_Bldg_ShopDimFloor", (0.26, 0.25, 0.24), None, None, 0.15, finish="concrete")
M("IW_Bldg_CaseGlass", (0.10, 0.12, 0.13), None, None, 0.92, note="glass of an empty show case")
M("IW_Bldg_CaseSteel", (0.72, 0.73, 0.73), None, None, 0.5, 0.5, finish="alu")
M("IW_Bldg_BucketGreen", (0.18, 0.36, 0.26), None, None, 0.3, finish="plastic")
M("IW_Bldg_Tyre", (0.075, 0.075, 0.08), None, None, 0.25, finish="rubber")
M("IW_Bldg_TinCan", (0.60, 0.61, 0.60), None, None, 0.45, 0.5, finish="galvanised")
M("IW_Bldg_ShopRed", (0.52, 0.14, 0.13), None, None, 0.3, finish="steel_paint")
M("IW_Bldg_ShopCream", (0.80, 0.74, 0.60), None, None, 0.3, finish="steel_paint")
M("IW_Bldg_ShopGreen", (0.22, 0.38, 0.30), None, None, 0.3, finish="steel_paint")
M("IW_Bldg_Enamel", (0.84, 0.84, 0.82), None, None, 0.6, note="washing machines, coolers", finish="steel_paint")
M("IW_Bldg_RustBrown", (0.34, 0.22, 0.16), None, None, 0.12, finish="rust")

_BOARDS = {}


def board_of(key):
    """Entry of a board: uv (left, bottom, right, top), w, h in metres, atlas, slope (awnings)."""
    if not _BOARDS:
        with open(BOARD_INDEX, encoding="utf-8") as f:
            _BOARDS.update(json.load(f))
    return _BOARDS[key]


def _sub(q, u0, v0, u1, v1):
    """Part of a uv rectangle, u from the left and v from the bottom, 0..1."""
    return (q[0] + (q[2] - q[0]) * u0, q[1] + (q[3] - q[1]) * v0, q[0] + (q[2] - q[0]) * u1, q[1] + (q[3] - q[1]) * v1)


# =============================================================================================== roofs (stand-ins until P3)
def _low_gable(mb, x0, x1, y0, y1, z_eave, pitch, axis, mat, wall_mat, over=(0.28, 0.30), hidden=(), gutter=True, t=0.06, oni=0.0, layers=2):
    """Gable roof over a rectangle with the triangles of wall under it. axis "y": the ridge runs from the street to the back, "x": along the street. pitch = rise / run.
    over = (eaves, verges); hidden: ends ("y0", "x1" ...) that stand against a wall and get neither overhang nor triangle. Returns the height of the ridge.
    # stand-in until P3 (gable_roof_on)"""
    st = ROOF_STYLE.get(mat, "metal"); swap = axis == "x"
    u0, u1, v0, v1 = (y0, y1, x0, x1) if swap else (x0, x1, y0, y1)                    # u across the ridge, v along it
    n0, n1 = ("x0", "x1") if swap else ("y0", "y1"); half = (u1 - u0) / 2; zr = z_eave + half * pitch; um = (u0 + u1) / 2
    P = (lambda u, v, z: (v, u, z)) if swap else (lambda u, v, z: (u, v, z)); a, b = v0 - (0 if n0 in hidden else over[1]), v1 + (0 if n1 in hidden else over[1]); e = over[0]; lift = t + 0.01
    for s in (-1, 1):
        q = [P(um + s * (half + e), a, z_eave - e * pitch + lift), P(um + s * (half + e), b, z_eave - e * pitch + lift), P(um, b, zr + lift), P(um, a, zr + lift)]
        nn = cross(sub(q[1], q[0]), sub(q[2], q[0]))
        if nn[2] < 0:
            q = [q[1], q[0], q[3], q[2]]
        def keep(i, q=q):
            k0, k1 = q[i], q[(i + 1) % 4]; va, vb = (k0[0], k1[0]) if swap else (k0[1], k1[1])
            return i == 0 or i != 2 and not (abs(va - a) < 1e-6 and n0 in hidden or abs(va - b) < 1e-6 and n1 in hidden)
        roof_plane(mb, q, mat, t, keep, st)
        if gutter:
            dm = dmb(mb); d = um + s * (half + e + 0.06); z = z_eave - e * pitch + lift - 0.03
            tube(dm, [P(d, a + 0.02, z + 0.012), P(d, b - 0.02, z - 0.012)], 0.055, "IW_Bldg_PipeBrown", sides=5, half=True, up=(0, 0, 1))
            w = um + s * (half + 0.05); vb = b - 0.45 if n1 not in hidden else b - 0.2
            tube(dm, [P(d, vb, z - 0.05), P(w, vb, z - 0.34), P(w, vb, 0.05)], 0.028, "IW_Bldg_PipeBrown", sides=6)
    ridge_stack(mb, P(um, a, zr + lift), P(um, b, zr + lift), mat, st, layers=layers, oni_a=0 if n0 in hidden else oni, oni_b=0 if n1 in hidden else oni)
    for v, nm, s in ((v0, n0, -1), (v1, n1, 1)):
        if nm in hidden:
            continue
        nrm = (s, 0, 0) if swap else (0, s, 0); mb.poly_n([P(u0, v, z_eave), P(u1, v, z_eave), P(um, v, zr)], nrm, wall_mat)
        for q in (-1, 1):                                                              # barge boards
            o = v + s * over[1]; p0, p1 = P(um + q * (half + e), o - s * 0.01, z_eave - e * pitch - 0.06), P(um, o - s * 0.01, zr - 0.06)
            r = [p0, p1, add(p1, (0, 0, 0.12)), add(p0, (0, 0, 0.12))]; off = mul(nrm, 0.012); mb.poly_n([add(k, off) for k in r], nrm, "IW_Bldg_FasciaBrown")
    return zr


class Shop:
    """One shop house while it is being built: its frame (a = metres from the left end of the front seen from the street, z, d out of the wall) and the parts."""

    def __init__(s, mb, b, base, fl, rng):
        s.mb, s.b, s.rng = mb, b, rng; s.dm = dmb(mb); s.W, s.D = b["size"]; s.H = float(b["height"]); s.base, s.fl = base, fl
        s.Fs = rect_facades(-s.W / 2, s.W / 2, -s.D / 2, s.D / 2); s.F = s.Fs[0]; s.R, s.B, s.L = s.Fs[1], s.Fs[2], s.Fs[3]; s.r = own_rng("shop"); s.reach = max(0.25, float(b.get("yard_depth") or 0.5))

    # ------------------------------------------------------------------------------------------- the house
    def shell(s, front, side, kind="mask", low=None, z_low=3.2, z_side=None, roof="IW_Roof_Galvalume", pitch=0.22, coping="IW_Bldg_SteelGrey", tm=0.16):
        """Walls and roof. "mask": the front goes up as a flat board to the height of the house and hides a low gable; "lean": it hides a roof that falls to the back;
        "flat": concrete or steel frame with a parapet. low = other material of the front up to z_low."""
        mb, W, D, H, x, y = s.mb, s.W, s.D, s.H, s.W / 2, s.D / 2
        box(mb, -x, x, -y, y, 0, s.base, "IW_Bldg_Base"); s.kind, s.front, s.side = kind, front, side
        def face(z0, z1, m):
            wallq(mb, (-x, -y), (x, -y), z0, z1, m)
        if kind == "flat":
            s.top = H
        elif kind == "gable":
            s.top = z_side or H - 0.12 - W / 2 * pitch
        elif kind == "lean":
            s.top = z_side or H - 1.4
        else:
            s.top = z_side or H - 0.25 - W / 2 * pitch
        if low:
            face(s.base, z_low, low); face(z_low, H if kind != "gable" else s.top, front)
        else:
            face(s.base, H if kind != "gable" else s.top, front)
        for p, q in (((x, -y), (x, y)), ((x, y), (-x, y)), ((-x, y), (-x, -y))):
            wallq(mb, p, q, s.base, s.top, side)
        if side in TRIM_WALLS:
            for F, ends in ((s.R, (1,)), (s.L, (0,))):                                 # the two back corners; the front corners belong to the front
                for k in ends:
                    a0, a1 = (-0.01, 0.07) if k == 0 else (F.L - 0.07, F.L + 0.012)
                    fbox(s.dm, F, a0, a1, s.base + 0.012, s.top - 0.004, 0.0, 0.011, side, extra_skip=[(0, 0, -1)])
        if kind == "flat":
            roof_flat(mb, rect(W, D), H, 0.5, coping)
            return
        if kind == "gable":                                                            # an ordinary house: the gable looks at the street
            _low_gable(mb, -x, x, -y, y, s.top, pitch, "y", roof, front, over=(0.45, 0.40), oni=0.30 if ROOF_STYLE.get(roof) == "jtile" else 0.0, layers=3); return
        zs = s.top; yb = -y + tm                                                        # the board: its back, its two ends, its cap
        ends = [(x, 1), (-x, -1)]
        for X, sg in ends:
            mb.poly_n([(X, -y, zs), (X, yb, zs), (X, yb, H), (X, -y, H)], (sg, 0, 0), front)
        mb.poly_n([(-x, yb, zs - 0.3 if kind == "lean" else zs), (x, yb, zs - 0.3 if kind == "lean" else zs), (x, yb, H), (-x, yb, H)], (0, 1, 0), "IW_Bldg_SidingIvory" if kind == "mask" else side)
        box(mb, -x - 0.03, x + 0.03, -y - 0.035, yb + 0.03, H, H + 0.045, coping, skip=())
        for X, sg in ends:
            F = s.R if sg > 0 else s.L; a = 0.0 if sg > 0 else s.D - 0.09
            fbox(mb, F, a, a + 0.09, s.base, zs, 0.0, 0.010, front, extra_skip=[Z, (0, 0, -1)])            # the material of the front goes 90 mm round the corner
        if kind == "mask":
            _low_gable(mb, -x, x, yb, y, zs, pitch, "y", roof, side, hidden=("y0",))
        else:                                                                            # lean-to: high behind the board, low at the back
            zf = H - 0.42; e = 0.35; k = (zf - zs) / (y - yb); t = 0.05
            q = [(x + 0.2, y + e, zs - e * k + t), (-x - 0.2, y + e, zs - e * k + t), (-x - 0.2, yb, zf + t), (x + 0.2, yb, zf + t)]
            roof_plane(mb, q, roof, t, lambda i: i != 2, ROOF_STYLE.get(roof, "metal"))
            for X, sg in ends:
                mb.poly_n([(X, yb, zs), (X, y, zs), (X, yb, zf)], (sg, 0, 0), side)
            tube(s.dm, [(-x - 0.18, y + e + 0.06, zs - e * k + 0.02), (x + 0.18, y + e + 0.06, zs - e * k)], 0.055, "IW_Bldg_PipeGrey", sides=5, half=True, up=(0, 0, 1))
            tube(s.dm, [(x - 0.2, y + e + 0.06, zs - e * k - 0.05), (x - 0.2, y + 0.05, zs - 0.42), (x - 0.2, y + 0.05, 0.05)], 0.028, "IW_Bldg_PipeGrey", sides=6)

    def frame(s, mat, left=0.5, right=0.5, top=0.42, z0=0.1, z1=None, d=0.055, sill=None):
        """Tile frame round the front (research 2.1: piers 0.45 to 0.60 m, beam 0.4 m; the field stands 50 mm behind) with returns of 0.10 m on the sides."""
        F, W, z1 = s.F, s.W, z1 or s.H - 0.002; e = 0.012
        for a0, a1, S, end in ((-e, left, s.L, True), (W - right, W + e, s.R, False)):
            if a1 - a0 < 0.05:
                continue
            fbox(s.mb, F, a0, a1, z0, z1, 0.0, d, mat, extra_skip=[(0, 0, -1)]); z = min(z1, s.top - 0.002) if s.kind != "flat" else z1
            b0, b1 = (s.D - 0.12, s.D) if end else (0.0, 0.12); fbox(s.mb, S, b0, b1, z0, z, 0.0, e, mat, extra_skip=[(0, 0, -1)])
        if top:
            fbox(s.mb, F, left, W - right, z1 - top, z1, 0.0, d - 0.004, mat, extra_skip=[mul(F.r, -1), F.r])
        if sill:
            fbox(s.mb, F, left, W - right, sill[0], sill[1], 0.0, d - 0.004, mat, extra_skip=[mul(F.r, -1), F.r])

    def clad(s, a0, a1, z0, z1, mat, d=0.045, F=None):
        fbox(s.mb, F or s.F, a0, a1, z0, z1, 0.0, d, mat, extra_skip=[(0, 0, -1)] if z0 < 0.2 else ())

    def skin(s, a0, a1, z0, z1, mat, holes=(), d=0.05, F=None):
        """Layer of tiles or boards before the wall with openings [(a0, a1, z0, z1)] for doors and windows and their reveals."""
        F, mb = F or s.F, s.mb; hs = [(max(a0, h[0]), min(a1, h[1]), max(z0, h[2]), min(z1, h[3])) for h in holes]; zs = sorted({z0, z1} | {h[2] for h in hs} | {h[3] for h in hs})
        for y0, y1 in zip(zs[:-1], zs[1:]):
            x = a0
            for u0, u1 in sorted((h[0], h[1]) for h in hs if h[2] <= y0 + 1e-6 and h[3] >= y1 - 1e-6) + [(a1, a1)]:
                if u0 - x > 1e-4:
                    frect(mb, F, x, u0, y0, y1, d, mat)
                x = max(x, u1)
        P = F.P
        for x, sg in ((a0, -1), (a1, 1)):
            mb.poly_n([P(x, z0, 0), P(x, z0, d), P(x, z1, d), P(x, z1, 0)], mul(F.r, sg), mat)
        mb.poly_n([P(a0, z1, 0), P(a1, z1, 0), P(a1, z1, d), P(a0, z1, d)], Z, mat)
        for u0, u1, y0, y1 in hs:
            for x, sg in ((u0, 1), (u1, -1)):
                mb.poly_n([P(x, y0, 0), P(x, y0, d), P(x, y1, d), P(x, y1, 0)], mul(F.r, sg), mat)
            if y1 < z1 - 1e-4:
                mb.poly_n([P(u0, y1, 0), P(u1, y1, 0), P(u1, y1, d), P(u0, y1, d)], (0, 0, -1), mat)
            if y0 > z0 + 1e-4:
                mb.poly_n([P(u0, y0, 0), P(u1, y0, 0), P(u1, y0, d), P(u0, y0, d)], Z, mat)

    def case(s, a0, a1, z0, z1, mat, d=0.16, cap="IW_Bldg_SteelGrey"):
        """Box of ribbed sheet before the upper floor (the front of the seventies: no window looks out of it any more)."""
        F = s.F
        for b0, b1, dd in pole_pieces(F, a0, a1, z1, d):
            fbox(s.mb, F, b0, b1, z0, z1, 0.0, dd, mat)
        fbox(s.mb, F, a0 - 0.012, a1 + 0.012, z1, z1 + 0.05, 0.0, d + 0.015, cap); fbox(s.dm, F, a0 - 0.012, a1 + 0.012, z0 - 0.035, z0 + 0.02, d + 0.001, d + 0.014, cap, skip_back=False)
        for a in (a0 - 0.012, a1 - 0.05):
            fbox(s.dm, F, a, a + 0.062, z0 + 0.021, z1 - 0.001, d, d + 0.012, cap, extra_skip=[Z, (0, 0, -1)])

    def louvres(s, a0, a1, z0, z1, mat, d=0.14, pitch=0.14, upright=False):
        """Screen of thin slats before the upper floor on two or three posts."""
        F, dm = s.F, s.dm; n = max(2, int((a1 - a0) / 1.4) + 1)
        if upright:
            m = max(3, int(round((a1 - a0) / pitch)))
            for z in (z0 + 0.12, (z0 + z1) / 2, z1 - 0.17):
                fbox(dm, F, a0, a1, z, z + 0.05, 0.02, d - 0.055, "IW_Bldg_SteelGrey", skip_back=False)
            for i in range(m):
                a = a0 + (a1 - a0) * (i + 0.5) / m; fbox(s.mb if i % 2 else dm, F, a - 0.030, a + 0.030, z0, z1, d - 0.055, d, mat, skip_back=False)
            return
        for i in range(n):
            a = a0 + 0.03 + (a1 - a0 - 0.06) * i / (n - 1); fbox(dm, F, a - 0.025, a + 0.025, z0, z1, 0.0, d - 0.045, "IW_Bldg_SteelGrey")
        m = int((z1 - z0) / pitch)
        for i in range(m):
            z = z0 + pitch * (i + 0.2); fprofile(dm, F, a0, a1, [(d - 0.045, z + 0.055), (d - 0.042, z + 0.07), (d + 0.01, z + 0.012), (d + 0.005, z)], mat)

    # ------------------------------------------------------------------------------------------- ground floor
    def niche(s, a0, a1, z0, z1, depth, wall="IW_Bldg_ShopDim", floor="IW_Bldg_ShopDimFloor", back=True):
        """Opening in the front with its reveals; back = closed by a wall. False when it could not be cut."""
        F, mb = s.F, s.mb
        if not cut(mb, F, a0, a1, z0, z1):
            print("[shopkit] no opening", CTX.bid, round(a0, 2), round(a1, 2)); return False
        P = F.P; mb.poly_n([P(a0, z0, 0), P(a0, z0, -depth), P(a0, z1, -depth), P(a0, z1, 0)], F.r, wall); mb.poly_n([P(a1, z0, 0), P(a1, z0, -depth), P(a1, z1, -depth), P(a1, z1, 0)], mul(F.r, -1), wall)
        mb.poly_n([P(a0, z1, 0), P(a1, z1, 0), P(a1, z1, -depth), P(a0, z1, -depth)], (0, 0, -1), wall); mb.poly_n([P(a0, z0, 0), P(a1, z0, 0), P(a1, z0, -depth), P(a0, z0, -depth)], (0, 0, 1), floor)
        if back:
            mb.poly_n([P(a0, z0, -depth), P(a1, z0, -depth), P(a1, z1, -depth), P(a0, z1, -depth)], F.n, wall)
        return True

    def shutters(s, a0, a1, leaves, h=2.42, hood=None, post="IW_Bldg_SteelGrey", rail="IW_Bldg_SteelGrey", floor="IW_Bldg_Concrete", inside=None, notices=(), back=0.085):
        """Roller shutters in an opening. leaves: [(share of the width, paint, height of the lower edge)]; paint = a cell of ShopShutters or a colour of the plain steel curtain
        ("steel", "brown", "green", "cream", "blue"). A leaf that hangs open shows the dark shop (inside(shop, a0, a1, depth) puts things there)."""
        F, mb, dm, z0 = s.F, s.mb, s.dm, s.base; tot = sum(l[0] for l in leaves); opened = any(l[2] > 0.3 for l in leaves); deep = 2.2 if opened else back + 0.02; r = own_rng("shutters", round(a0, 2))
        if not s.niche(a0, a1, z0, h, deep, floor=floor, wall="IW_Bldg_ShopDim" if opened else "IW_Bldg_SteelGrey"):
            return
        if opened and inside:
            inside(s, a0, a1, deep)
        a = a0
        for i, (share, paint, lift) in enumerate(leaves):
            p0, p1 = a, a + (a1 - a0) * share / tot; a = p1; zb = z0 + 0.012 + lift
            if i:
                fbox(dm, F, p0 - 0.05, p0 + 0.05, z0, h, -back + 0.004, 0.012 - (0.004 * (i % 2)), post, extra_skip=[Z, (0, 0, -1)]); fbox(dm, F, p0 - 0.07, p0 + 0.07, z0, z0 + 0.012, -back + 0.004, 0.03, post, extra_skip=[(0, 0, -1)])
            q0, q1 = p0 + (0.05 if i else 0.0), p1 - (0.05 if i < len(leaves) - 1 else 0.0); f0 = (zb - z0) / (h - z0)
            if paint in _CELLS:
                k = _CELLS.index(paint); u, v = (k % 4) * 0.25 + 0.002, 1.0 - (k // 4) * 0.25 - 0.002; uv = (u, v - 0.246, u + 0.246, v - 0.246 * f0); uv = (uv[2], uv[1], uv[0], uv[3]) if r.random() < 0.5 and paint not in _NAMED else uv; m = "IW_Bldg_ShutterPaint"
            else:
                u = r.random(); uv = (u, 0.0, u + (q1 - q0) / 2.0, 1.0 - f0); m = "IW_Bldg_Shutter" + ("" if paint == "steel" else paint.capitalize())
            frect(mb, F, q0, q1, zb, h, -back, m, rect_uv(uv))                                             # the picture hangs from its lower edge: a raised leaf shows its lower part
            if lift > 0.3:
                mb.poly_n([F.P(q0, zb, -back - 0.004), F.P(q1, zb, -back - 0.004), F.P(q1, h, -back - 0.004), F.P(q0, h, -back - 0.004)], mul(F.n, -1), "IW_Bldg_SteelGrey")
            fbox(dm, F, q0, q1, zb - 0.006, zb + 0.062, -back - 0.02, -back + 0.022, rail, skip_back=lift < 0.3)      # bottom rail with its two pulls
            c = (q0 + q1) / 2
            for k in (-1, 1):
                x = c + k * (q1 - q0) * 0.26; fbox(dm, F, x - 0.055, x + 0.055, zb + 0.022, zb + 0.040, -back + 0.022, -back + 0.050, "IW_Bldg_SteelDark", skip_back=False)
            z = zb + 0.66; fbox(dm, F, c - 0.055, c + 0.055, z, z + 0.075, -back, -back + 0.016, "IW_Bldg_SteelGrey"); fbox(dm, F, c - 0.012, c + 0.012, z + 0.02, z + 0.055, -back + 0.016, -back + 0.021, "IW_Bldg_SteelDark")
            for x in (q0, q1 - 0.028):                                                                        # guide rails
                fbox(dm, F, x, x + 0.028, z0, h, -back + 0.003, -back + 0.045, "IW_Bldg_SteelGrey", extra_skip=[Z, (0, 0, -1)])
            for nm, w_, h_, k in [n for n in notices if n[3] == i]:
                mark(F, nm, c + r.uniform(-0.2, 0.2) * (q1 - q0), z0 + 1.28 + r.uniform(-0.05, 0.06), w_, h_, d=-back + 0.010)
        if hood:
            for b0, b1, dd in pole_pieces(F, a0 - 0.08, a1 + 0.08, h + 0.2, 0.30):
                bevel_slab(mb, F, b0, b1, h - 0.01, h + 0.34, 0.0, dd, hood, bev=min(0.02, dd / 3)); fbox(dm, F, b0 + 0.004, b1 - 0.004, h - 0.016, h - 0.008, 0.02, max(0.03, dd - 0.02), "IW_Bldg_SteelDark", skip_back=False)

    def front_glass(s, a0, a1, bays, z0=0.45, z1=2.38, transom=2.0, frame="IW_Bldg_AluFrame", base_mat="IW_Bldg_ShopTileBrown", kinds=None, d=-0.07):
        """Aluminium shop front of a shop that is dark: bays [(share, "win" | "door" | "blind" | "paper")], base with a sill, transom over the doors."""
        F, mb, dm = s.F, s.mb, s.dm; tot = sum(q[0] for q in bays)
        if not s.niche(a0, a1, s.base, z1, -d + 0.02, wall=base_mat, floor="IW_Bldg_Stone", back=False):
            return
        a = a0; edges = [a0]
        for i, (share, k) in enumerate(bays):
            p0, p1 = a, a + (a1 - a0) * share / tot; a = p1; edges.append(p1)
            if k == "door":
                mid = (p0 + p1) / 2
                for j, (q0, q1, dd) in enumerate(((p0 + 0.02, mid + 0.025, d + 0.028), (mid - 0.025, p1 - 0.02, d))):
                    frect(mb, F, q0, q1, s.base + 0.02, transom, dd, "IW_Window_Dark", rect_uv(_win_cell(1, (i + j) % 4, half=j)))
                    for x0, x1, y0, y1 in ((q0, q0 + 0.04, s.base + 0.02, transom), (q1 - 0.04, q1, s.base + 0.02, transom), (q0 + 0.04, q1 - 0.04, s.base + 0.02, s.base + 0.24), (q0 + 0.04, q1 - 0.04, transom - 0.05, transom), (q0 + 0.04, q1 - 0.04, 0.98, 1.03)):
                        fbox(dm, F, x0, x1, y0, y1, dd, dd + 0.018, frame)
                fbox(mb, F, p0, p1, s.base, s.base + 0.02, d - 0.01, d + 0.06, "IW_Bldg_AluFrame")
            else:
                fbox(mb, F, p0, p1, s.base, z0, d, -0.004, base_mat, extra_skip=[(0, 0, -1)]); bevel_slab(dm, F, p0, p1, z0, z0 + 0.035, d, 0.03, frame, bev=0.008)
                frect(mb, F, p0, p1, z0 + 0.035, transom, d, "IW_Window_Dark", rect_uv(_win_cell(1 if k == "win" else 2, (i * 2 + s.r.randrange(2)) % 4)))
            frect(mb, F, p0, p1, transom, z1, d, "IW_Window_Dark", rect_uv(_sub(_win_cell(0, i % 4), 0.05, 0.55, 0.45, 0.9)))
        for x in edges:
            fbox(dm, F, max(a0, x - 0.03), min(a1, x + 0.03), s.base, z1, d, d + 0.06, frame, extra_skip=[Z, (0, 0, -1)])
        for z, t in ((transom - 0.025, 0.05), (z1 - 0.045, 0.045)):
            fbox(dm, F, a0, a1, z, z + t, d, d + 0.052, frame)

    # ------------------------------------------------------------------------------------------- signs
    def face(s, key, a, z, d, mat, F=None, w=None, h=None, part=(0, 0, 1, 1), flip=False, to=None):
        """Picture of a board on a plane; a = middle, z = lower edge."""
        q = board_of(key); w, h = w or q["w"], h or q["h"]; frect(to or s.mb, F or s.F, a - w / 2, a + w / 2, z, z + h, d, mat, rect_uv(_sub(q["uv"], *part)))

    def board(s, key, a, z, lit=None, depth=0.14, d0=0.0, rim="IW_Bldg_SteelGrey", lip=0.022, spot=False, full=None):
        """Sign box or painted board: a = middle, z = lower edge. lit: None = painted, "shop" = tubes until closing time, "all" = all night. full = (from, to): the box goes on
        beyond the picture in the colour of its edge."""
        F, q = s.F, board_of(key); a0, a1, z1 = a - q["w"] / 2, a + q["w"] / 2, z + q["h"]; b0, b1 = full or (a0, a1); d = d0 + depth
        m = {"shop": "IW_Bldg_SignBandLitShop", "all": "IW_Bldg_SignBandLitAll"}.get(lit, "IW_Bldg_SignSpotShop" if spot else "IW_Bldg_ShopBoards")
        fbox(s.mb, F, b0 - lip, b1 + lip, z - lip, z1 + lip, d0, d - 0.003, rim, skip_back=d0 < 0.01, extra_skip=[F.n]); s.face(key, a, z, d - 0.003, m)
        for x0, x1, u in ((b0, a0, 0.0), (a1, b1, 1.0)):
            if x1 - x0 > 0.01:
                frect(s.mb, F, x0, x1, z, z1, d - 0.003, m, rect_uv(_sub(q["uv"], 0.004 if u == 0 else 0.985, 0, 0.012 if u == 0 else 0.996, 1)))
        for x0, x1, y0, y1 in ((b0 - lip, b1 + lip, z - lip, z), (b0 - lip, b1 + lip, z1, z1 + lip), (b0 - lip, b0, z, z1), (b1, b1 + lip, z, z1)):
            fbox(s.mb, F, x0, x1, y0, y1, d - 0.003, d + 0.010, rim)

    def blade(s, key, a, z, lit=None, d0=0.16, t=0.20, rim="IW_Bldg_SteelGrey", rod=True):
        """Blade: a box square to the front on two arms, with a rod that steadies it, and rust where the arms meet it."""
        F, q, dm = s.F, board_of(key), s.dm; w, h = q["w"], q["h"]; m = {"shop": "IW_Bldg_SignVertLitShop", "all": "IW_Bldg_SignVertLitAll"}.get(lit, "IW_Bldg_ShopBoards"); e = 0.02
        for z0, z1, y0, y1 in ((z - e, z, d0 - e, d0 + w + e), (z + h, z + h + e, d0 - e, d0 + w + e), (z, z + h, d0 - e, d0), (z, z + h, d0 + w, d0 + w + e)):
            fbox(s.mb, F, a - t / 2, a + t / 2, z0, z1, y0, y1, rim, skip_back=False)
        for sg in (-1, 1):
            x = a + sg * (t / 2 - 0.004); P = [F.P(x, z, d0 + (w if sg > 0 else 0)), F.P(x, z, d0 + (0 if sg > 0 else w)), F.P(x, z + h, d0 + (0 if sg > 0 else w)), F.P(x, z + h, d0 + (w if sg > 0 else 0))]
            n = mul(F.r, sg); to_right = cross(Z, n); k = [dot(sub(p, P[0]), to_right) for p in P]; lo, hi = min(k), max(k)         # as somebody sees it who stands before this face
            uv = [(q["uv"][0] + (q["uv"][2] - q["uv"][0]) * (x_ - lo) / (hi - lo), q["uv"][1] if i < 2 else q["uv"][3]) for i, x_ in enumerate(k)]
            s.mb.poly_n(P, mul(F.r, sg), m, uv)
        for zz in (z + h * 0.16, z + h * 0.84):
            for x in (a - 0.05, a + 0.05):
                pipe4(dm, F.P(x, zz, 0.0), F.P(x, zz, d0 - e), 0.035, "IW_Bldg_RustBrown")
            fbox(dm, F, a - 0.10, a + 0.10, zz - 0.09, zz + 0.09, 0.0, 0.012, "IW_Bldg_RustBrown")
        if rod:
            sd = 1 if a < s.W / 2 else -1; tube(dm, [F.P(a, z + h + e, d0 + w * 0.75), F.P(a + sd * 0.75, z + h + 0.35, 0.02)], 0.008, "IW_Bldg_SteelDark", sides=4); tube(dm, [F.P(a + sd * t / 2, z + h * 0.5, d0 + w * 0.8), F.P(a + sd * 0.85, z + h * 0.5, 0.02)], 0.008, "IW_Bldg_SteelDark", sides=4)

    def awning(s, key, a, z, drop=0.42, ribs=6, sag=0.028, cheeks=True, torn=(), pipe="IW_Bldg_PipeGrey", w=None):
        """Cloth awning: slope and face of one picture over a frame of pipes, the cloth hangs between the ribs. a = middle, z = height of the back edge, drop = fall of the slope.
        torn: [(from, to, depth)] along the front, share of the width: the face hangs in rags there."""
        F, mb, dm, q = s.F, s.mb, s.dm, board_of(key); w = w or q["w"]; L, h = q["slope"], q["h"]; fh = h - L; out = math.sqrt(L * L - drop * drop); a0 = a - w / 2; r = own_rng("awning", key); m = "IW_Bldg_ShopBoards"
        nx, ny = ribs * 4, 4; vs = 1 - L / h                                             # v of the front edge
        def hang(i):
            return 0.5 - 0.5 * math.cos(2 * math.pi * i / 4)
        belly = [r.uniform(0.6, 1.35) for _ in range(ribs + 1)]
        def pt(i, j):
            f = j / ny; y = -sag * hang(i) * belly[min(ribs, i // 4)] * math.sin(math.pi * min(1, f * 0.92 + 0.04)); return F.P(a0 + w * i / nx, z - drop * f + y - (0.012 * hang(i) if j == ny else 0), 0.012 + out * f)
        def uv(i, j):
            return (q["uv"][0] + (q["uv"][2] - q["uv"][0]) * i / nx, q["uv"][3] - (q["uv"][3] - q["uv"][1]) * (1 - vs) * j / ny)
        back = 0.008                                                                      # the lower side of the cloth
        for i in range(nx):
            for j in range(ny):
                P = [pt(i, j), pt(i, j + 1), pt(i + 1, j + 1), pt(i + 1, j)]; U = [uv(i, j), uv(i, j + 1), uv(i + 1, j + 1), uv(i + 1, j)]
                mb.poly_n(P, add(F.n, (0, 0, 2)), m, U); mb.poly_n([add(p, (0, 0, -back)) for p in P], sub(mul(F.n, -1), (0, 0, 2)), m, U)
        def edge(i):                                                                       # lower end of the face at column i: (height above the regular edge, how far it swings in)
            x = i / nx; lift = 0.010 * r.random() + 0.012 * hang(i)
            for t0, t1, deep in torn:
                if t0 <= x <= t1:
                    lift = deep * fh * (0.55 + 0.45 * r.random())
            return lift
        low = [edge(i) for i in range(nx + 1)]; nk = 3
        def fp(i, k):
            f = k / nk; drop_ = (fh - low[i]) * f; p = pt(i, ny); return add(p, add((0, 0, -drop_), mul(F.n, -0.022 * hang(i) * f + 0.012 * math.sin(math.pi * f))))
        def fuv(i, k):
            return (q["uv"][0] + (q["uv"][2] - q["uv"][0]) * i / nx, q["uv"][1] + (q["uv"][3] - q["uv"][1]) * (vs - vs * (fh - low[i]) / fh * k / nk))
        for i in range(nx):
            for k in range(nk):
                P = [fp(i, k), fp(i + 1, k), fp(i + 1, k + 1), fp(i, k + 1)]; U = [fuv(i, k), fuv(i + 1, k), fuv(i + 1, k + 1), fuv(i, k + 1)]
                mb.poly_n(P, F.n, m, U); mb.poly_n([add(p, mul(F.n, -back)) for p in P], mul(F.n, -1), m, U)
        for t0, t1, deep in torn:                                                          # strips that still hang by a thread
            for _ in range(2):
                x = a0 + w * r.uniform(t0, t1); zt = z - drop - fh * (1 - deep) + 0.05; c = _sub(q["uv"], 0.02, 0.02, 0.03, vs * 0.6); g = r.uniform(0.03, 0.07); b_ = r.uniform(0.16, 0.34)
                P = [F.P(x, zt, 0.012 + out - 0.02), F.P(x + g, zt, 0.012 + out - 0.02), F.P(x + g * 1.3, zt - b_, 0.012 + out - 0.05), F.P(x + g * 0.5, zt - b_ * 1.1, 0.012 + out - 0.06)]; mb.poly_n(P, F.n, m, rect_uv(c)); mb.poly_n([add(p, mul(F.n, -0.004)) for p in P], mul(F.n, -1), m, rect_uv(c))
        if cheeks:
            for i, sg in ((0, -1), (nx, 1)):
                P = [pt(i, j) for j in range(ny + 1)] + [F.P(a0 + w * i / nx, z - drop - fh * 0.92, 0.012 + out), F.P(a0 + w * i / nx, z - drop - fh * 0.92, 0.012)]; c = _sub(q["uv"], 0.01 if i == 0 else 0.93, vs + 0.05, 0.06 if i == 0 else 0.99, 0.97)
                U = [(c[0] + (c[2] - c[0]) * dot(sub(p, P[0]), F.n) / out, c[3] + (c[3] - c[1]) * (p[2] - z) / (drop + fh)) for p in P]
                mb.poly_n(P, mul(F.r, sg), m, U); mb.poly_n([add(p, mul(F.r, -sg * back)) for p in P], mul(F.r, -sg), m, U)
        d1 = 0.012 + out - 0.035; zf = z - drop
        for zz, dd in ((zf - 0.045, d1), (zf - fh + 0.07, d1)):
            tube(dm, [F.P(a0 + 0.02, zz, dd), F.P(a0 + w - 0.02, zz, dd)], 0.0135, pipe, sides=5)
        for i in range(ribs + 1):
            x = min(max(a0 + w * i / ribs, a0 + 0.025), a0 + w - 0.025); tube(dm, [F.P(x, z - 0.075, 0.0), F.P(x, zf - 0.062, d1)], 0.0135, pipe, sides=5)
            tube(dm, [F.P(x, zf - 0.045, d1), F.P(x, zf - fh + 0.07, d1)], 0.0135, pipe, sides=5)
            if i in (0, ribs) or i % 3 == 0:
                tube(dm, [F.P(x, zf - fh + 0.07, d1), F.P(x, zf - fh + 0.07, 0.0)], 0.0135, pipe, sides=5)
        fbox(dm, F, a0, a0 + w, z - 0.01, z + 0.05, 0.0, 0.022, "IW_Bldg_SteelGrey")

    def frame_only(s, a, w, z, out=0.95, drop=0.40, fh=0.45, ribs=4):
        """The frame of an awning whose cloth is gone."""
        F, dm = s.F, s.dm; a0 = a - w / 2; m = "IW_Bldg_RustBrown"
        for zz, dd in ((z, 0.03), (z - drop, out), (z - drop - fh, out)):
            tube(dm, [F.P(a0, zz, dd), F.P(a0 + w, zz, dd)], 0.0135, m, sides=5)
        for i in range(ribs + 1):
            x = a0 + w * i / ribs; tube(dm, [F.P(x, z, 0.0), F.P(x, z - drop, out), F.P(x, z - drop - fh, out)], 0.0135, m, sides=5)
            if i in (0, ribs):
                tube(dm, [F.P(x, z - drop - fh, out), F.P(x, z - drop - fh, 0.0)], 0.0135, m, sides=5)

    # ------------------------------------------------------------------------------------------- upper floor
    def win(s, a, z, w=1.65, h=1.15, cover=None, rail=False, F=None, **kw):
        """Window of the flat over the shop; cover = a slab (concrete), "tin" (folded sheet on brackets) over it; rail = the low bars before the sill."""
        F = F or s.F; g = window(s.mb, F, a, z, w, h, s.rng, hisashi=0, **kw); z1 = z + h + (0.30 if kw.get("amado") else 0.16)
        if cover == "slab":
            bevel_slab(s.mb, F, a - w / 2 - 0.16, a + w / 2 + 0.16, z1, z1 + 0.08, 0.0, 0.30, "IW_Bldg_Concrete", bev=0.012)
        elif cover == "tin":
            a0, a1 = a - w / 2 - 0.14, a + w / 2 + 0.14; m = "IW_Bldg_SteelBrown"; P = F.P
            s.mb.poly_n([P(a0, z1 + 0.13, 0), P(a1, z1 + 0.13, 0), P(a1, z1 + 0.02, 0.36), P(a0, z1 + 0.02, 0.36)], add(F.n, (0, 0, 2)), m); s.mb.poly_n([P(a0, z1 + 0.10, 0), P(a1, z1 + 0.10, 0), P(a1, z1 - 0.01, 0.36), P(a0, z1 - 0.01, 0.36)], sub(mul(F.n, -1), (0, 0, 2)), m)
            frect(s.mb, F, a0, a1, z1 - 0.01, z1 + 0.02, 0.36, m)
            for x, sg in ((a0, -1), (a1, 1)):
                s.mb.poly_n([P(x, z1 + 0.13, 0), P(x, z1 + 0.10, 0), P(x, z1 - 0.01, 0.36), P(x, z1 + 0.02, 0.36)], mul(F.r, sg), m)
        if rail:
            dm, d, z0, zr, m = s.dm, 0.20, z - 0.06, z + 0.36, "IW_Bldg_SteelDark"; a0, a1 = a - w / 2 - 0.10, a + w / 2 + 0.10
            for zz in (z0, zr - 0.02):
                fbox(dm, F, a0, a1, zz, zz + 0.02, d - 0.02, d, m, skip_back=False)
                for x in (a0, a1 - 0.02):
                    fbox(dm, F, x, x + 0.02, zz, zz + 0.02, 0.0, d - 0.02, m)
            n = int((a1 - a0) / 0.115)
            for i in range(n + 1):
                x = a0 + (a1 - a0 - 0.014) * i / n; fbox(dm, F, x, x + 0.014, z0 + 0.02, zr - 0.02, d - 0.017, d - 0.003, m, skip_back=False, extra_skip=[Z, (0, 0, -1)])
        return g

    def bal(s, a, w, z, depth=0.85, kind="steel", F=None, door=1.7, **kw):
        """Window to the floor with its balcony."""
        F = F or s.F; depth = max(0.55, min(depth, s.reach + 0.35)) if F is s.F else depth; window(s.mb, F, a, z + 0.05, door, 1.88, s.rng, amado=kw.pop("amado", None)); balcony(s.mb, F, a - w / 2, a + w / 2, z, s.rng, depth=depth, kind=kind, **kw)

    # ------------------------------------------------------------------------------------------- things
    def paper(s, key, a, z, d=0.004, F=None, tilt=0.0):
        """Poster or plate on the wall."""
        q = board_of(key); F = F or s.F; w, h = q["w"] / 2, q["h"] / 2; c, t = math.cos(tilt), math.sin(tilt)
        s.dm.poly_n([F.P(a + x * c - y * t, z + x * t + y * c, d) for x, y in ((-w, -h), (w, -h), (w, h), (-w, h))], F.n, "IW_Bldg_ShopBoards", rect_uv(q["uv"]))

    def plate(s, key, a, z, d0=0.0, t=0.025, F=None):
        """Enamelled plate on a thin steel back."""
        q = board_of(key); F = F or s.F; fbox(s.dm, F, a - q["w"] / 2 - 0.006, a + q["w"] / 2 + 0.006, z - q["h"] / 2 - 0.006, z + q["h"] / 2 + 0.006, d0, d0 + t, "IW_Bldg_SteelGrey", extra_skip=[F.n]); s.paper(key, a, z, d0 + t, F)

    def drum(s, a, z, d, r, h, mat, sides=10, mb=None, top=True, r1=None):
        """Upright cylinder or cone."""
        F, mb = s.F, mb or s.dm; r1 = r if r1 is None else r1; c = [(math.cos(2 * math.pi * i / sides), math.sin(2 * math.pi * i / sides)) for i in range(sides)]
        for i in range(sides):
            p, q = c[i], c[(i + 1) % sides]; mb.poly_n([F.P(a + p[0] * r, z, d + p[1] * r), F.P(a + q[0] * r, z, d + q[1] * r), F.P(a + q[0] * r1, z + h, d + q[1] * r1), F.P(a + p[0] * r1, z + h, d + p[1] * r1)], add(mul(F.r, p[0] + q[0]), mul(F.n, p[1] + q[1])), mat)
        if top:
            mb.poly_n([F.P(a + p[0] * r1, z + h, d + p[1] * r1) for p in c], Z, mat)

    def barber_pole(s, a, z=1.15, d=0.24):
        """Barber's pole: turning stripes in a glass tube, domes above and below, on two arms."""
        F, mb = s.F, s.mb; q = board_of("barber")["uv"]; n, r, h = 14, 0.095, 0.84
        for i in range(n):
            p0, p1 = (2 * math.pi * k / n for k in (i, i + 1)); u0, u1 = q[0] + (q[2] - q[0]) * i / n, q[0] + (q[2] - q[0]) * (i + 1) / n
            P = [F.P(a + math.cos(t) * r, zz, d + math.sin(t) * r) for t, zz in ((p0, z), (p1, z), (p1, z + h), (p0, z + h))]
            mb.poly_n(P, add(mul(F.r, math.cos((p0 + p1) / 2)), mul(F.n, math.sin((p0 + p1) / 2))), "IW_Bldg_SignVertLitShop", [(u0, q[1]), (u1, q[1]), (u1, q[3]), (u0, q[3])])
        for zz, hh, r0, r1 in ((z - 0.14, 0.14, 0.125, 0.115), (z + h, 0.10, 0.125, 0.12), (z + h + 0.10, 0.09, 0.12, 0.055), (z - 0.20, 0.06, 0.06, 0.12)):
            s.drum(a, zz, d, r0, hh, "IW_Bldg_CaseSteel", 12, r1=r1)
        for zz in (z - 0.09, z + h + 0.04):
            fbox(s.dm, F, a - 0.03, a + 0.03, zz, zz + 0.04, 0.0, d - 0.10, "IW_Bldg_CaseSteel")

    def sacks(s, a, d, n=3, z=None, pallet=True):
        """Paper sacks of rice, 30 kg, lying on a pallet."""
        F, dm = s.F, s.dm; z = s.base if z is None else z; r = own_rng("sacks", round(a, 2)); q = board_of("sack")["uv"]; W_, D_, h = 0.76, 0.44, 0.145
        if pallet:
            for i in range(4):
                fbox(dm, F, a - 0.42, a + 0.42, z + 0.09, z + 0.11, d + i * 0.125, d + i * 0.125 + 0.09, "IW_Bldg_Pallet", skip_back=False)
            for x in (-0.38, 0.0, 0.32):
                fbox(dm, F, a + x, a + x + 0.07, z, z + 0.09, d + 0.01, d + 0.46, "IW_Bldg_Pallet", skip_back=False, extra_skip=[(0, 0, -1)])
            z += 0.11
        for i in range(n):
            x, y = a + r.uniform(-0.03, 0.03), d + r.uniform(0, 0.03); c = [(-W_ / 2, 0.02), (W_ / 2, 0.02), (W_ / 2, D_), (-W_ / 2, D_)]; e = 0.05
            lo, mid, hi = ([F.P(x + p * k, z + zz, y + (v - D_ / 2) * k + D_ / 2) for p, v in c] for zz, k in ((0.0, 0.93), (h * 0.5, 1.0), (h, 0.90)))
            for j in range(4):
                k = (j + 1) % 4; nn = add(mul(F.r, (c[j][0] + c[k][0])), mul(F.n, (c[j][1] + c[k][1]) - D_))
                for A, B in ((lo, mid), (mid, hi)):
                    dm.poly_n([A[j], A[k], B[k], B[j]], nn, "IW_Bldg_ShopBoards", rect_uv(_sub(q, 0.03, 0.03, 0.10, 0.12)))
            dm.poly_n(hi, Z, "IW_Bldg_ShopBoards", [(q[0], q[1]), (q[0], q[3]), (q[2], q[3]), (q[2], q[1])]); z += h - 0.005

    def tyres(s, a, d, n=4, r=0.30, z=None, w=0.16):
        F, dm = s.F, s.dm; z = s.base if z is None else z; k = 12; rr = own_rng("tyres", round(a, 2)); prof = [(0.60, 0.12), (0.90, 0.0), (1.0, 0.22), (1.0, 0.78), (0.90, 1.0), (0.60, 0.88)]
        for i in range(n):
            x, y = a + rr.uniform(-0.03, 0.03), d + rr.uniform(-0.03, 0.03)
            for j in range(k):
                t0, t1 = 2 * math.pi * j / k, 2 * math.pi * (j + 1) / k; m = (math.cos((t0 + t1) / 2), math.sin((t0 + t1) / 2))
                for (r0, h0), (r1, h1) in zip(prof, prof[1:] + prof[:1]):
                    nd, nz = (h1 - h0) * w, -(r1 - r0) * r
                    if r0 == r1 == 0.60:
                        nd, nz = -1, 0
                    dm.poly_n([F.P(x + math.cos(t0) * r0 * r, z + h0 * w, y + math.sin(t0) * r0 * r), F.P(x + math.cos(t1) * r0 * r, z + h0 * w, y + math.sin(t1) * r0 * r), F.P(x + math.cos(t1) * r1 * r, z + h1 * w, y + math.sin(t1) * r1 * r), F.P(x + math.cos(t0) * r1 * r, z + h1 * w, y + math.sin(t0) * r1 * r)],
                              add(add(mul(F.r, m[0] * nd), mul(F.n, m[1] * nd)), (0, 0, nz)), "IW_Bldg_Tyre")
            z += w

    def buckets(s, a, d, steps=2, wide=1.5, full=0.6):
        """Stand with zinc and green buckets of the florist; some hold cut flowers."""
        F, dm = s.F, s.dm; r = own_rng("buckets", round(a, 2)); n = int(wide / 0.30)
        for k in range(steps):
            z, y = s.base + 0.16 + 0.26 * (steps - 1 - k), d + 0.17 + 0.29 * k
            fbox(dm, F, a - wide / 2, a + wide / 2, z - 0.025, z, y - 0.14, y + 0.14, "IW_Bldg_SteelGrey", skip_back=False)
            for x in (a - wide / 2 + 0.03, a + wide / 2 - 0.06):
                fbox(dm, F, x, x + 0.03, s.base, z - 0.025, y - 0.12, y - 0.09, "IW_Bldg_SteelGrey", skip_back=False); fbox(dm, F, x, x + 0.03, s.base, z - 0.025, y + 0.09, y + 0.12, "IW_Bldg_SteelGrey", skip_back=False)
            for i in range(n):
                x = a - wide / 2 + wide * (i + 0.5) / n; h = r.uniform(0.24, 0.30); m = "IW_Bldg_BucketGreen" if r.random() < 0.6 else "IW_Bldg_TinCan"; s.drum(x, z, y, 0.075, h, m, 8, top=False, r1=0.115)
                dm.poly_n([F.P(x + math.cos(t) * 0.112, z + h - 0.02, y + math.sin(t) * 0.112) for t in [2 * math.pi * q / 8 for q in range(8)]], Z, "IW_Bldg_SteelDark")
                if r.random() < full:
                    c = r.choice(("IW_Bldg_FabricPink", "IW_Bldg_FabricYellow", "IW_Bldg_FabricWhite", "IW_Bldg_ShopRed")); s.drum(x, z + h - 0.03, y, 0.045, 0.24, "IW_Bldg_PlantLeafDark", 6, r1=0.115, top=False)
                    for _ in range(6):
                        t, q = r.random() * 6.28, r.uniform(0.02, 0.11); s.bud(x + math.cos(t) * q, z + h + 0.20 + r.uniform(-0.03, 0.06), y + math.sin(t) * q, r.uniform(0.028, 0.042), c)

    def bud(s, a, z, d, r, mat):
        F = s.F; c = [(r, 0), (0, r), (-r, 0), (0, -r)]
        for i in range(4):
            p, q = c[i], c[(i + 1) % 4]
            for sg in (-1, 1):
                s.dm.poly_n([F.P(a + p[0], z, d + p[1]), F.P(a + q[0], z, d + q[1]), F.P(a, z + sg * r * 0.8, d)], add(add(mul(F.r, p[0] + q[0]), mul(F.n, p[1] + q[1])), (0, 0, sg * r)), mat)

    def tin(s, a, d, n=1, z=None, mat="IW_Bldg_TinCan", w=0.24, h=0.35):
        """Square 18-litre cans."""
        z = s.base if z is None else z
        for _ in range(n):
            fbox(s.dm, s.F, a - w / 2, a + w / 2, z, z + h, d, d + w, mat, skip_back=False, extra_skip=[(0, 0, -1)]); fbox(s.dm, s.F, a - w / 2 + 0.015, a + w / 2 - 0.015, z + h, z + h + 0.012, d + 0.015, d + w - 0.015, mat, skip_back=False); z += h + 0.012

    def ladder(s, a, d, n=9, z=None, mat="IW_Bldg_AluFrame", L=2.5):
        """Ladder hung flat on the wall."""
        F, dm, z = s.F, s.dm, z or 1.0
        for y in (0.0, 0.34):
            fbox(dm, F, a, a + L, z + y, z + y + 0.045, d, d + 0.06, mat, skip_back=False)
        for i in range(n):
            x = a + 0.1 + (L - 0.2) * i / (n - 1); fbox(dm, F, x - 0.014, x + 0.014, z + 0.045, z + 0.34, d + 0.015, d + 0.045, mat, skip_back=False)
        for x in (a + 0.3, a + L - 0.34):
            fbox(dm, F, x, x + 0.04, z - 0.03, z + 0.0, 0.0, d + 0.09, "IW_Bldg_SteelDark")

    def showcase(s, a, w=1.5, d0=0.02, depth=0.62, h=1.18):
        """Cooled counter of a butcher, empty and dark: tiled foot, slanted glass, steel top."""
        F, mb, dm, z = s.F, s.mb, s.dm, s.base; a0, a1 = a - w / 2, a + w / 2; fbox(mb, F, a0, a1, z, z + 0.46, d0, d0 + depth, "IW_Bldg_Enamel", extra_skip=[(0, 0, -1)]); fbox(dm, F, a0, a1, z + 0.40, z + 0.46, d0 + depth, d0 + depth + 0.012, "IW_Bldg_ShopRed")
        fprofile(mb, F, a0 + 0.02, a1 - 0.02, [(d0, z + 0.462), (d0 + depth - 0.01, z + 0.462), (d0 + depth - 0.20, z + h - 0.05), (d0, z + h - 0.05)], "IW_Bldg_CaseGlass"); fbox(mb, F, a0, a1, z + h - 0.05, z + h, d0, d0 + depth - 0.16, "IW_Bldg_CaseSteel")
        for x in (a0, a1 - 0.02):
            fprofile(dm, F, x, x + 0.02, [(d0, z + 0.461), (d0 + depth, z + 0.461), (d0 + depth - 0.185, z + h - 0.051), (d0, z + h - 0.051)], "IW_Bldg_CaseSteel")

    def lean(s, key, a, d=0.42, h=None, z=None, t=0.05, tilt=0.0):
        """A tall flat thing that leans against the wall, its foot d before it (tatami)."""
        q = board_of(key); F, mb, z = s.F, s.dm, s.base if z is None else z; w, h = q["w"], h or q["h"]; c = math.sqrt(h * h - d * d); up = norm(add(mul(F.n, -d), (0, 0, c))); out = norm(add(mul(F.n, c), (0, 0, d))); o = F.P(a - w / 2, z, d); r = mul(F.r, w)
        A, B = add(o, mul(up, h)), add(o, r); P = [o, B, add(B, mul(up, h)), A]; f = [add(p, mul(out, t)) for p in P]; mb.poly_n(f, out, "IW_Bldg_ShopBoards", rect_uv(q["uv"]))
        for i, j, n in ((0, 1, mul(up, -1)), (1, 2, F.r), (2, 3, up), (3, 0, mul(F.r, -1))):
            mb.poly_n([P[i], P[j], f[j], f[i]], n, "IW_Bldg_Pallet")

    def washer(s, a, d=0.04, w=0.62, h=0.86, mat="IW_Bldg_Enamel"):
        """Old washing machine or cooler left beside the door."""
        F, dm, z = s.F, s.dm, s.base; fbox(dm, F, a - w / 2, a + w / 2, z + 0.03, z + h, d, d + 0.52, mat, skip_back=False, extra_skip=[(0, 0, -1)]); fbox(dm, F, a - w / 2 + 0.03, a + w / 2 - 0.03, z + h, z + h + 0.02, d + 0.03, d + 0.36, "IW_Bldg_SteelGrey", skip_back=False)
        fbox(dm, F, a - w / 2, a + w / 2, z + h, z + h + 0.09, d, d + 0.03, mat, skip_back=False); fbox(dm, F, a - w / 2 + 0.02, a + w / 2 - 0.02, z, z + 0.03, d + 0.03, d + 0.49, "IW_Bldg_SteelDark", skip_back=False, extra_skip=[(0, 0, -1), Z]); fbox(dm, F, a - 0.02, a + 0.02, z + 0.10, z + h - 0.06, d + 0.52, d + 0.524, "IW_Bldg_SteelGrey")

    def flue(s, F, a, z0, z1, r=0.10):
        """Sheet pipe up the wall with a cap (boiler of the cleaner, kitchen)."""
        d = r + 0.06; tube(s.dm, [F.P(a, z0, 0.0), F.P(a, z0, d), F.P(a, z1, d)], r, "IW_Bldg_TinCan", sides=8); tube(s.dm, [F.P(a, z1, d), F.P(a, z1 + 0.10, d)], r * 1.35, "IW_Bldg_TinCan", sides=8, caps=True)
        for i in range(int((z1 - z0) / 1.6) + 1):
            fbox(s.dm, F, a - r - 0.02, a + r + 0.02, z0 + 0.5 + i * 1.6, z0 + 0.53 + i * 1.6, 0.0, d * 0.5, "IW_Bldg_SteelDark")


_CELLS = ["suika", "kyujudo", "hinatado", "chihagi", "obaido", "hibari", "tsukishiro", "arai", "kaneko", "grey", "grey_rust", "cream", "green", "blue_dent", "blind", "curtain"]
_NAMED = set(_CELLS[:9])


def _win_cell(row, col, half=None):
    """Cell of the window atlas (rows: plain glass, curtains, blinds, frosted) without the sash that is drawn in it; half 0 / 1 = its left / right pane."""
    u0, v1 = col * 0.25, 1.0 - row * 0.25; q = (u0 + 0.012, v1 - 0.238, u0 + 0.238, v1 - 0.012)
    return q if half is None else (_sub(q, 0.0, 0.0, 0.47, 1.0) if half == 0 else _sub(q, 0.53, 0.0, 1.0, 1.0))
