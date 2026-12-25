"""landmarks.py - the single buildings of the town: hall and museum (type G), the covered way between them, the bell tower, the station as seen from the town, the condominium tower (type H).
Sizes and forms: Design/AssetQuality/buildings/research/F6_F9_F11_blocks_stations_far.md, 4.1 and 6. Contracts: Design/AssetQuality/buildings/MODULES.md.
What a player can walk into stays in `mb`; what is small goes to dmb(mb): no collider, gone at a distance."""
import math
import random

import backdrop_cells as cells

from .backdrop import TOWN
from .core import Corner, M, T, box, dmb, Fa, fbox, fprofile, frect, pipe4, rect, rect_facades, seed_of, tube
from .walls import walls
from .signs import SIGNS, sign_band, sign_quad, text_board

M("IW_Bldg_Louvre", (1, 1, 1), T("Louvre"), T("Louvre", "Normal"), 0.15, tiling=(0.5, 0.5),
  note="dark timber-look louvres of museum and hall (W§3.6)")
M("IW_Bldg_WhiteMetal", (0.97, 0.97, 0.97), T("WhiteMetal"), T("WhiteMetal", "Normal"), 0.35, 0.1, tiling=(0.25, 0.25))
M("IW_Bldg_Earth", (1, 1, 1), T("Earth"), None, 0.02, tiling=(0.25, 0.25), note="bell tower earth platform (W§3.7)")
M("IW_Bldg_Solar", (1, 1, 1), T("Solar"), None, 0.75, 0.2, tiling=(1.0, 1 / 1.65), note="museum roof solar panels (W§2.1 P10)")
M("IW_Bldg_Bronze", (0.25, 0.27, 0.20), None, None, 0.45, 0.6, note="bell (W§3.7)")
M("IW_Bldg_SoffitCedar", (0.80, 0.63, 0.44), None, None, 0.2, note="cedar boards under the eaves of hall, museum and covered way")
M("IW_Bldg_StrikerRed", (0.42, 0.12, 0.09), None, None, 0.1, note="painted end of the bell's striking beam")
M("IW_Bldg_CivicGlass", (0.9, 0.9, 0.95), T("CurtainWall"), None, 0.9, tiling=(1 / 3, 1 / 3))
M("IW_Bldg_CivicGlassLit", (0.9, 0.9, 0.95), T("CurtainWall"), None, 0.9, emission=(0.95, 0.86, 0.70),
  emissionTex=T("CurtainWall", "Emission"), tiling=(1 / 3, 1 / 3), note="lit lobby / café / station concourse")
DARK, GREY, WOOD, METAL, GLASS, LIT = "IW_Bldg_SteelDark", "IW_Bldg_SteelGrey", "IW_Bldg_SoffitCedar", "IW_Roof_MetalDark", "IW_Bldg_CivicGlass", "IW_Bldg_CivicGlassLit"


def _roof_gable(mb, x0, x1, y0, y1, zt, slope, along, ov, t, mat, edge, soffit, gable=None, ridge=0.16, small=None):
    """Two-plane roof on the walls x0..x1, y0..y1 (top zt). ov = (eave, verge). The underside follows the slope, as with open rafters or a sloped ceiling. gable: material of the end walls.
    Returns (height of the ridge, function that gives a place on the front plane: along, up the slope from the wall line)."""
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; lx, ly = ((x1 - x0) / 2, (y1 - y0) / 2) if along == "x" else ((y1 - y0) / 2, (x1 - x0) / 2); oe, og = ov; zr, ze = zt + slope * ly, zt - slope * oe
    R = (lambda x, y, z: (cx + x, cy + y, z)) if along == "x" else (lambda x, y, z: (cx - y, cy + x, z)); n = math.hypot(1, slope)
    for k in (1, -1):                                                # k = 1: the plane towards -y
        P = lambda x, y, z: R(x * k, y * k, z); a, b = -lx - og, lx + og; e = R(k, 0, 0); e = (e[0] - cx, e[1] - cy, 0.0); u = R(0, k / n, 0); u = (u[0] - cx, u[1] - cy, slope / n)
        mb.poly([P(a, -ly - oe, ze), P(b, -ly - oe, ze), P(b, 0, zr), P(a, 0, zr)], mat, basis=(e, u))
        mb.poly([P(b, -ly - oe, ze - t), P(a, -ly - oe, ze - t), P(a, 0, zr - t), P(b, 0, zr - t)], soffit)
        mb.poly([P(a, -ly - oe, ze - t), P(b, -ly - oe, ze - t), P(b, -ly - oe, ze), P(a, -ly - oe, ze)], edge)
        mb.poly([P(b, -ly - oe, ze - t), P(b, 0, zr - t), P(b, 0, zr), P(b, -ly - oe, ze)], edge); mb.poly([P(a, 0, zr - t), P(a, -ly - oe, ze - t), P(a, -ly - oe, ze), P(a, 0, zr)], edge)
        if gable:
            mb.poly([P(lx, -ly, zt), P(lx, ly, zt), P(lx, 0, zr)], gable)
        if ridge:
            w = ridge * 1.3; mb.poly([P(a, -w, zr - w * slope + 0.02), P(b, -w, zr - w * slope + 0.02), P(b, -w * 0.5, zr + ridge * 0.6), P(a, -w * 0.5, zr + ridge * 0.6)], edge)
    if ridge:
        w = ridge * 0.65; mb.poly([R(-lx - og, -w, zr + ridge * 0.6), R(lx + og, -w, zr + ridge * 0.6), R(lx + og, w, zr + ridge * 0.6), R(-lx - og, w, zr + ridge * 0.6)], edge)
    return zr, lambda x, y, d=0.0: R(x, -y, zr - slope * y + d)


def _pent(mb, F, a0, a1, zw, d0, d1, fall, t, mat, edge, soffit, cut=(0, 0), gutter=None):
    """Lean-to roof along facade F from depth d0 (top, height zw) out to d1, falling by `fall`; cut: how the ends run at the two corners (+1 = mitred outwards, 0 = straight)."""
    L = d1 - d0; P = F.P; A, B, C, D = P(a0 - cut[0] * L, zw - fall, d1), P(a1 + cut[1] * L, zw - fall, d1), P(a1, zw, d0), P(a0, zw, d0); s = lambda p: (p[0], p[1], p[2] - t); n = math.hypot(L, fall)
    mb.poly([A, B, C, D], mat, basis=(F.r, (-F.n[0] * L / n, -F.n[1] * L / n, fall / n))); mb.poly([s(B), s(A), s(D), s(C)], soffit); mb.poly([s(A), s(B), B, A], edge)
    if not cut[0]: mb.poly([s(D), s(A), A, D], edge)
    if not cut[1]: mb.poly([s(B), s(C), C, B], edge)
    if gutter:
        fprofile(dmb(mb), F, a0 - cut[0] * L, a1 + cut[1] * L, [(d1 + 0.005, zw - fall - 0.13), (d1 + 0.10, zw - fall - 0.13), (d1 + 0.13, zw - fall - 0.02), (d1 + 0.005, zw - fall - 0.02)], gutter)


def _lathe(mb, x, y, prof, mat, n=10):
    """Turned body from [(radius, height), ...] bottom to top."""
    p = lambda r, z, i: (x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n), z)
    for (r0, z0), (r1, z1) in zip(prof[:-1], prof[1:]):
        for i in range(n):
            q = [p(r0, z0, i)] + ([p(r0, z0, i + 1)] if r0 > 1e-4 else []) + ([p(r1, z1, i + 1)] if r1 > 1e-4 else []) + [p(r1, z1, i)]; mb.poly(q, mat)


def build_civic(mb, b, rng):
    (_museum if b.get("civic") == "museum" else _hall)(mb, b)


def _hall(mb, b):
    """Community hall: one long gable of dark sheet with open wooden eaves, a low roof all round it, posts every five metres, glass, pale walls and louvres between them."""
    W, D = b["size"]; H = float(b["height"]); sb = SIGNS["by_building"].get(b["id"], {}); Fs = rect_facades(-W / 2, W / 2, -D / 2, D / 2); d = dmb(mb); ze, zp, sl = 5.55, 3.05, 0.0; sl = (H - ze - 0.10) / (D / 2)
    ring = rect(W, D); wall, slat = "IW_Bldg_ConcreteWhite", "IW_Bldg_Louvre"; walls(mb, ring, 0.0, 0.30, "IW_Bldg_Stone", bevel=0.0)
    # bays of the ground floor from the left end of each side: g glass, l glass before a lit room, w wall, v wall with a high window, s louvres, d door
    plan = {0: "wvsdggll", 1: "vgw", 2: "vggllwsv", 3: "wsv"}
    for i, F in enumerate(Fs):
        n = len(plan[i]); w = F.L / n; x0 = 0
        while x0 < n:
            k = plan[i][x0]; x1 = x0 + 1
            while x1 < n and plan[i][x1] == k and k in "gl": x1 += 1                      # one pane over joined bays: one lamp each for the bake
            a0, a1 = x0 * w, x1 * w
            if k in "gld":
                frect(mb, F, a0, a1, 0.30 if k != "d" else 0.02, 2.92, -0.10, LIT if k == "l" else GLASS)
                for q in ([a0 + (a1 - a0) * j / round((a1 - a0) / 1.25) for j in range(1, round((a1 - a0) / 1.25))] if k != "d" else [a0 + 0.9, a0 + w / 2, a1 - 0.9]):
                    fbox(d, F, q - 0.025, q + 0.025, 0.05 if k == "d" else 0.34, 2.92, -0.10, -0.04, DARK)
                fbox(d, F, a0, a1, 2.30, 2.36, -0.10, -0.035, DARK); fbox(mb, F, a0, a1, 0.30, 0.36, -0.12, 0.03, GREY) if k != "d" else None
                for j in range(int((a1 - a0) / 0.625)):              # the marks that keep people from walking into the glass
                    q = a0 + 0.28 + j * 0.625; frect(d, F, q, q + 0.07, 1.26, 1.33, -0.092, "IW_Bldg_WhitePanel")
                if k == "d":
                    fbox(d, F, a0 + 0.9, a1 - 0.9, 2.36, 2.62, -0.10, 0.02, GREY); fbox(mb, F, a0 + 0.7, a1 - 0.7, 0.0, 0.025, 0.0, 1.5, "IW_Bldg_Concrete"); frect(d, F, a0 + 1.1, a1 - 1.1, 2.42, 2.56, 0.025, DARK)
                    for q in (-0.12, 0.09):
                        fbox(d, F, (a0 + a1) / 2 + q, (a0 + a1) / 2 + q + 0.03, 0.75, 1.45, -0.05, -0.01, "IW_Bldg_AluFrame")
            else:
                frect(mb, F, a0, a1, 0.30, 2.92, -0.06, slat if k == "s" else wall)
                if k == "v":
                    m = (a0 + a1) / 2; frect(d, F, m - 1.3, m + 1.3, 2.02, 2.62, -0.052, GLASS)
                    for q0, q1, z0, z1 in ((m - 1.34, m + 1.34, 2.60, 2.66), (m - 1.34, m + 1.34, 1.97, 2.04), (m - 1.34, m - 1.28, 2.04, 2.60), (m + 1.28, m + 1.34, 2.04, 2.60), (m - 0.03, m + 0.03, 2.04, 2.60)): fbox(d, F, q0, q1, z0, z1, -0.06, -0.01, DARK)
                if k == "w" and i:                                   # a grille and a tap box on the plain walls
                    fbox(d, F, a0 + 0.8, a0 + 1.5, 0.55, 0.95, -0.06, 0.02, GREY); frect(d, F, a0 + 3.2, a0 + 3.75, 2.2, 2.6, -0.05, DARK)
            x0 = x1
        for j in range(n + 1):                                       # posts from the ground to the roof
            a = min(max(j * w, 0.09), F.L - 0.09); fbox(mb, F, a - 0.09, a + 0.09, 0.0, 2.95, -0.12, 0.12, DARK, extra_skip=[(0, 0, 1), (0, 0, -1)]); fbox(d, F, a - 0.07, a + 0.07, zp + 0.45, ze, 0.0, 0.10, DARK, extra_skip=[(0, 0, 1), (0, 0, -1)])
        # above the low roof: a band of windows, louvres at the ends
        frect(mb, F, 0, F.L, 2.92, 4.10, 0.0, wall); q0, q1 = (F.L * 0.125, F.L * 0.875) if i in (0, 2) else (F.L / 3, F.L * 2 / 3)
        frect(mb, F, q0, q1, 4.10, 5.05, -0.02, GLASS); frect(mb, F, 0, q0, 4.10, 5.05, 0.0, slat); frect(mb, F, q1, F.L, 4.10, 5.05, 0.0, slat); frect(mb, F, 0, F.L, 5.05, ze, 0.0, wall)
        fbox(d, F, q0, q1, 4.05, 4.11, -0.02, 0.06, GREY); fbox(d, F, q0, q1, 5.04, 5.10, -0.02, 0.05, DARK)
        for j in range(1, round((q1 - q0) / 1.25)):
            q = q0 + (q1 - q0) * j / round((q1 - q0) / 1.25); fbox(d, F, q - 0.02, q + 0.02, 4.11, 5.04, -0.02, 0.03, DARK, extra_skip=[(0, 0, 1), (0, 0, -1)])
        _pent(mb, F, 0.0, F.L, zp + 0.45, 0.0, 1.55, 0.42, 0.10, METAL, GREY, WOOD, (1, 1), DARK)
        for a in (0.35, F.L - 0.45) if i in (0, 2) else ():                                # downpipes
            fbox(d, F, a, a + 0.08, 0.1, 2.95, 0.0, 0.08, DARK, extra_skip=[(0, 0, 1), (0, 0, -1)]); fbox(d, F, a, a + 0.08, 3.5, ze - 0.3, 0.0, 0.08, DARK, extra_skip=[(0, 0, 1), (0, 0, -1)])
    zr, on = _roof_gable(mb, -W / 2, W / 2, -D / 2, D / 2, ze, sl, "x", (1.45, 1.6), 0.16, METAL, DARK, WOOD, slat)
    for F, s in ((Fs[0], 1), (Fs[2], -1)):                          # gutter, rafters that carry the eave
        z = ze - sl * 1.45; fprofile(d, F, -1.6, F.L + 1.6, [(1.455, z - 0.17), (1.57, z - 0.17), (1.61, z - 0.03), (1.455, z - 0.03)], DARK); n = 20
        for j in range(n + 1):
            a = -0.9 + (F.L + 1.8) * j / n; P = [F.P(a - 0.05, ze - 0.16, 0), F.P(a - 0.05, z - 0.16, 1.4), F.P(a - 0.05, z - 0.30, 1.4), F.P(a - 0.05, ze - 0.36, 0)]; Q = [(p[0] + F.r[0] * 0.1, p[1] + F.r[1] * 0.1, p[2]) for p in P]
            d.poly(P[::-1], WOOD); d.poly(Q, WOOD); d.poly([P[3], P[2], Q[2], Q[3]][::-1], WOOD); d.poly([P[2], P[1], Q[1], Q[2]][::-1], WOOD)
    for F in (Fs[1], Fs[3]):                                         # purlins under the verge
        for q in (-1.0, -0.5, 0.0, 0.5, 1.0):
            a = F.L / 2 + q * D / 2; z = zr - sl * abs(q) * D / 2 - 0.17; fbox(d, F, a - 0.07, a + 0.07, z - 0.24, z - 0.02 * abs(q) - 0.02, 0.0, 1.5, WOOD)
    for k in (1, -1):                                                # strip of skylights along the ridge
        P = lambda x, y, h: (x, -k * y, zr - sl * y + h); mb.poly([P(-9 * k, 1.15, 0.12), P(9 * k, 1.15, 0.12), P(9 * k, 0.25, 0.12), P(-9 * k, 0.25, 0.12)], GLASS); mb.poly([P(-9 * k, 1.15, -0.02), P(9 * k, 1.15, -0.02), P(9 * k, 1.15, 0.12), P(-9 * k, 1.15, 0.12)], DARK)
        for x in (-9, 9):
            q = [P(x, 1.15, -0.02), P(x, 0.25, -0.02), P(x, 0.25, 0.12), P(x, 1.15, 0.12)]; mb.poly_n(q, (1 if x > 0 else -1, 0, 0), DARK)
    if "band" in sb:
        sign_band(mb, Fs[0], W * 0.76, W * 0.76 + 5.0, 3.60, 4.20, sb["band"], True, d_out=0.14)


def _museum(mb, b):
    """The doll museum: two offset gables of dark tiles over board-marked concrete, near-black metal in the gables, a deep low roof before a front of glass."""
    W, D = b["size"]; sb = SIGNS["by_building"].get(b["id"], {}); d = dmb(mb); h = W / 2; con, tile = "IW_Bldg_Concrete", "IW_Roof_TileDark"; yf = -h + 7.5
    A = (-7.0, h - 1.6, yf, h - 1.6); B = (-h + 1.6, -7.0, yf + 1.8, h - 9.0)                                            # large and small gable: walls x0 x1 y0 y1
    for (x0, x1, y0, y1), ze, sl in ((A, 8.35, 0.335), (B, 6.9, 0.335)):
        walls(mb, rect(x1 - x0, y1 - y0, x0, y0), 0.0, ze, con); zr, on = _roof_gable(mb, x0, x1, y0, y1, ze, sl, "y", (1.1, 1.5), 0.20, tile, GREY, "IW_Bldg_Soffit", METAL, 0.22)
        F = Fa((x0, y0, 0), (1, 0, 0), (0, -1, 0), x1 - x0); fbox(mb, F, 0, F.L, ze - 0.10, ze + 0.14, 0.0, 0.07, DARK)
        for a, w, z0, z1 in ((0.16, 0.5, 6.95, ze - 0.35), (0.40, 0.45, 6.95, ze - 0.35), (0.72, 0.5, 6.95, ze - 0.35)):
            if z1 > z0 + 0.4: fbox(d, F, F.L * a, F.L * a + w, z0, z1, 0.0, 0.03, DARK)
        n = int(F.L / 0.91)
        for j in range(1, n):                                        # upright joints of the metal in the gable
            a = F.L * j / n; z = zr - sl * abs(a - F.L / 2) - 0.22
            if z > ze + 0.4: fbox(d, F, a - 0.015, a + 0.015, ze + 0.14, z, 0.0, 0.035, DARK, extra_skip=[(0, 0, 1), (0, 0, -1)])
        for s_, Fg in ((0, Fa((x0, y1, 0), (0, -1, 0), (-1, 0, 0), y1 - y0)), (1, Fa((x1, y0, 0), (0, 1, 0), (1, 0, 0), y1 - y0))):
            z = ze - sl * 1.1; fprofile(d, Fg, -1.5, Fg.L + 1.5, [(1.105, z - 0.2), (1.22, z - 0.2), (1.26, z - 0.04), (1.105, z - 0.04)], DARK)
        if x0 == A[0]:                                               # solar panels in the middle of the slope that faces the sun
            n = math.hypot(1, sl)
            for r_ in range(3):
                y0_, y1_ = 2.6 + r_ * 1.75, 2.6 + r_ * 1.75 + 1.62; L2 = 18.0; P = [on(k * L2 / 2, y, 0.10) for k, y in ((1, y1_), (-1, y1_), (-1, y0_), (1, y0_))]
                mb.poly_n(P, (0.0, 0.0, 1.0), "IW_Bldg_Solar", [(0, 0), (L2, 0), (L2, 1.65), (0, 1.65)])
    # the low roof round the front and the sides
    F = rect_facades(-h, h, -h, h); zl, zh = 3.62, 6.35; x1 = h - 1.6
    P = lambda x, y, z: (x, y, z); top = -h + 7.5; mb.poly([P(-h - 0.9, -h - 0.9, zl), P(h + 0.9, -h - 0.9, zl), P(h - 1.6, top, zh), P(-h + 1.6, top, zh)], METAL, basis=((1, 0, 0), (0, 0.95, 0.31)))
    mb.poly([P(h + 0.9, -h - 0.9, zl), P(h + 0.9, h - 1.6, zl), P(h - 1.6, h - 1.6, zl + 0.85), P(h - 1.6, top, zh)][:3] + [P(h - 1.6, top + 1.0, zl + 0.85)], METAL, basis=((0, 1, 0), (-0.95, 0, 0.31)))
    mb.poly([P(h + 0.9, -h - 0.9, zl), P(h - 1.6, top + 1.0, zl + 0.85), P(h - 1.6, top, zh)], METAL)
    mb.poly([P(-h - 0.9, h - 9.0, zl), P(-h - 0.9, -h - 0.9, zl), P(-h + 1.6, top + 1.0, zl + 0.85), P(-h + 1.6, h - 9.0, zl + 0.85)], METAL, basis=((0, -1, 0), (0.95, 0, 0.31)))
    mb.poly([P(-h - 0.9, -h - 0.9, zl), P(-h + 1.6, top, zh), P(-h + 1.6, top + 1.0, zl + 0.85)], METAL)
    t = 0.14; mb.poly([P(-h - 0.9, -h - 0.9, zl - t), P(-h - 0.9, top, zl - t), P(h + 0.9, top, zl - t), P(h + 0.9, -h - 0.9, zl - t)], WOOD)
    for x in (-1, 1): q = sorted((x * (h + 0.9), x * (h - 1.7))); mb.poly([P(q[0], top, zl - t), P(q[0], h - 1.6 if x > 0 else h - 9.0, zl - t), P(q[1], h - 1.6 if x > 0 else h - 9.0, zl - t), P(q[1], top, zl - t)], WOOD)
    for G in (Fa((-h - 0.9, -h - 0.9, 0), (1, 0, 0), (0, -1, 0), W + 1.8), Fa((h + 0.9, -h - 0.9, 0), (0, 1, 0), (1, 0, 0), W - 0.7), Fa((-h - 0.9, h - 9.0, 0), (0, -1, 0), (-1, 0, 0), W - 8.1)):
        frect(mb, G, 0, G.L, zl - t, zl, 0.0, GREY); fprofile(d, G, 0, G.L, [(0.005, zl - 0.15), (0.12, zl - 0.15), (0.15, zl - 0.03), (0.005, zl - 0.03)], DARK)
    # glass 3.4 m behind thin posts, the wide door where the covered way ends
    G = Fa((-h + 1.6, -h + 3.4, 0), (1, 0, 0), (0, -1, 0), W - 3.2); m = 3.7 + h - 1.6; q0, q1 = m - 11.25, m + 11.25; frect(mb, G, 0, q0, 0.05, 3.48, 0.0, GLASS); frect(mb, G, q0, q1, 0.05, 3.48, 0.0, LIT); frect(mb, G, q1, G.L, 0.05, 3.48, 0.0, GLASS)
    n = round(G.L / 1.5)
    for j in range(n + 1):
        a = min(max(G.L * j / n, 0.03), G.L - 0.03); fbox(d, G, a - 0.03, a + 0.03, 0.05, 3.48, 0.0, 0.06, DARK, extra_skip=[(0, 0, 1), (0, 0, -1)])
    fbox(d, G, 0, G.L, 2.42, 2.50, 0.0, 0.05, DARK); fbox(d, G, m - 1.6, m + 1.6, 2.50, 2.78, 0.0, 0.16, GREY); fbox(mb, G, 0, G.L, 0.0, 0.05, 0.0, 3.6, "IW_Bldg_Stone")
    for s_ in (-0.14, 0.10): fbox(d, G, m + s_, m + s_ + 0.04, 0.7, 1.5, 0.06, 0.10, "IW_Bldg_AluFrame")
    for x in (-1, 1): q = [P(x * (h - 1.6), -h + 3.4, 0), P(x * (h - 1.6), top + 2.0, 0), P(x * (h - 1.6), top + 2.0, 3.48), P(x * (h - 1.6), -h + 3.4, 3.48)]; mb.poly_n(q, (x, 0, 0), con)
    F0 = Fa((-h, -h, 0), (1, 0, 0), (0, -1, 0), W)
    for j in range(16):
        a = 0.3 + (W - 0.6) * j / 15
        if abs(a - (3.7 + h)) > 1.75: pipe4(mb, F0.P(a, 0.0, 0.3), F0.P(a, 3.52, 0.3), 0.11, DARK)
    for j in range(1, 9): pipe4(mb, (h + 0.3, -h + j * 4.6, 0.0), (h + 0.3, -h + j * 4.6, 3.5), 0.11, DARK)
    if "plate" in sb:
        text_board(mb, F0, W / 2 - 10.0, W / 2 - 4.0, 2.72, 3.47, 0.32, sb["plate"], "IW_Bldg_SignBand"); fbox(mb, F0, W / 2 - 10.1, W / 2 - 3.9, 2.66, 3.5, 0.24, 0.31, DARK, skip_back=False)


def build_canopy(mb, b, rng):
    """Covered way from the road to the museum: folded sheet that falls to one side, a wooden ceiling, a tapered beam at every pair of posts, gutter, pipes, a lamp in every second bay.
    The posts stand where they stood; the ceiling is 2.78 m over the middle, where layout/lights_r2.py hangs the lamps."""
    W, D = b["size"]; H = float(b["height"]); d = dmb(mb); n = int(D // float(b.get("post_spacing", 4.0))); xp = W / 2 - 0.15; o = 0.32; fall = 0.10; zc = H - 0.22; z = lambda x, k=0.0: zc + fall * x + k; x0, x1 = -W / 2 - o, W / 2 + o; y0, y1 = -D / 2 - 0.25, D / 2
    F = {-1: Fa((x0, y1, 0), (0, -1, 0), (-1, 0, 0), y1 - y0), 1: Fa((x1, y0, 0), (0, 1, 0), (1, 0, 0), y1 - y0)}
    mb.poly([(x0, y0, z(x0, 0.17)), (x1, y0, z(x1, 0.17)), (x1, y1, z(x1, 0.17)), (x0, y1, z(x0, 0.17))], METAL, basis=((0, 1, 0), (1, 0, 0))); mb.poly([(x0, y1, z(x0)), (x1, y1, z(x1)), (x1, y0, z(x1)), (x0, y0, z(x0))], WOOD)
    for s, G in F.items():                                           # light edge, gutter on the low side
        x = x0 if s < 0 else x1; frect(mb, G, 0, G.L, z(x), z(x, 0.17), 0.0, GREY)
    fprofile(mb, F[-1], 0, D + 0.25, [(0.005, z(x0, -0.03)), (0.11, z(x0, -0.03)), (0.14, z(x0, 0.10)), (0.005, z(x0, 0.10))], DARK)
    for y, s in ((y0, -1), (y1, 1)): mb.poly_n([(x0, y, z(x0)), (x1, y, z(x1)), (x1, y, z(x1, 0.17)), (x0, y, z(x0, 0.17))], (0, s, 0), GREY)
    for j in range(1, 12):                                           # joints of the ceiling boards
        x = x0 + (x1 - x0) * j / 12; d.poly([(x - 0.007, y1, z(x, -0.004)), (x + 0.007, y1, z(x, -0.004)), (x + 0.007, y0, z(x, -0.004)), (x - 0.007, y0, z(x, -0.004))], DARK)
    for i in range(n + 1):
        y = -D / 2 + 0.3 + i * (D - 0.6) / n
        for s in (-1, 1):
            x = s * xp; pipe4(mb, (x, y, 0.0), (x, y, z(x, -0.10)), 0.11, DARK); box(d, x - 0.12, x + 0.12, y - 0.12, y + 0.12, 0.0, 0.018, GREY)
            for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)): d.poly([(x + u * 0.09 + p * 0.015, y + v * 0.09 + q * 0.015, 0.026) for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))], DARK)
        # beam: deep at the posts, thin at the edges
        for s in (-1, 1):
            Y = y + s * 0.045; q = [(x0 + 0.06, Y, z(x0, -0.05)), (-xp, Y, z(-xp, -0.17)), (0, Y, z(0, -0.11)), (xp, Y, z(xp, -0.17)), (x1 - 0.06, Y, z(x1, -0.05)), (x1 - 0.06, Y, z(x1, 0.02)), (x0 + 0.06, Y, z(x0, 0.02))]
            for tri in ((0, 1, 6), (1, 2, 6), (2, 5, 6), (2, 3, 5), (3, 4, 5)): d.poly_n([q[k] for k in tri], (0, s, 0), DARK)
        for a, c in (((x0 + 0.06, -0.05), (-xp, -0.17)), ((-xp, -0.17), (0, -0.11)), ((0, -0.11), (xp, -0.17)), ((xp, -0.17), (x1 - 0.06, -0.05))):
            d.poly_n([(a[0], y - 0.045, z(a[0], a[1])), (c[0], y - 0.045, z(c[0], c[1])), (c[0], y + 0.045, z(c[0], c[1])), (a[0], y + 0.045, z(a[0], a[1]))], (0, 0, -1), DARK)
        if i % 4 == 1:                                               # downpipe with its bend, on the post of the low side
            tube(d, [(x0 - 0.07, y + 0.10, z(x0, -0.02)), (x0 - 0.07, y + 0.10, z(x0, -0.16)), (-xp - 0.10, y + 0.10, z(-xp, -0.42)), (-xp - 0.10, y + 0.10, 0.03)], 0.035, DARK, 6)
        if i < n:                                                    # purlins
            y2 = y + (D - 0.6) / n
            for x in (-xp, xp): box(d, x - 0.03, x + 0.03, y + 0.045, y2 - 0.045, z(x, -0.12), z(x) + 0.01, DARK, skip=[(0, 0, 1), (0, 1, 0), (0, -1, 0)])


def build_bell_tower(mb, b, rng):
    """時の鐘: a belfry on a skirt of weathered boards (袴腰), square tiled roof with turned-up corners and a jewel on its top (宝形造), on an earth platform with a foot of rough stones.
    The bell hangs over the centre of the footprint, where the layout's em_bell sounds."""
    ph = float(b.get("platform_height", 2.1)); H = float(b["height"]); ps = (b.get("posts") or [0.25, 0.25])[0]; tm, st, gr = "IW_Bldg_TimberDark", "IW_Bldg_Stone", "IW_Bldg_Earth"; r = random.Random(seed_of(b["id"], "stones")); d = dmb(mb); S = lambda k: rect_facades(-k, k, -k, k)
    # platform: two courses of rough stones, planted slope, steps between granite edges
    B0, B1, T0, zs, sw = 6.55, 6.35, 3.75, 0.9, 0.87
    for i, F in enumerate(S(B1)):
        m = F.L / 2; parts = [(0.0, F.L)] if i else [(0.0, m - sw), (m + sw, F.L)]                  # the steps cut through the front
        for a0, a1 in parts: frect(mb, F, a0, a1, 0.0, zs - 0.03, 0.0, st)
        for c in range(2):
            a = 0.0
            while a < F.L - 0.2:
                w = min(r.uniform(0.6, 1.1), F.L - a)
                if not (i == 0 and a < m + sw + 0.02 and a + w > m - sw - 0.02):
                    z0, z1, q = c * 0.45, (c + 1) * 0.45, r.uniform(0.10, 0.2); P = F.P; f = [P(a + 0.06, z0 + 0.05, q), P(a + w - 0.06, z0 + 0.05, q), P(a + w - 0.06, z1 - 0.05, q * 0.9), P(a + 0.06, z1 - 0.05, q * 0.9)]; k = [P(a + 0.01, z0, 0), P(a + w - 0.01, z0, 0), P(a + w - 0.01, z1 - 0.01, 0), P(a + 0.01, z1 - 0.01, 0)]
                    d.poly(f, st); d.poly([f[3], f[2], k[2], k[3]], st)
                a += w
        for a0, a1 in parts:
            t = B1 - T0; mb.poly([F.P(a0 - 0.05 * (a0 == 0), zs - 0.03, 0.05), F.P(a1 + 0.05 * (a1 == F.L), zs - 0.03, 0.05), F.P(min(a1, F.L - t), ph, -t), F.P(max(a0, t), ph, -t)], gr)
    mb.poly([(-T0, -T0, ph), (T0, -T0, ph), (T0, T0, ph), (-T0, T0, ph)], gr); n = 11
    ys = -T0 - 0.29 * n
    for i in range(n): y = ys + 0.29 * i; box(mb, -0.75, 0.75, y, y + 0.31 if i < n - 1 else -T0 + 0.4, 0.0 if i < 2 else ph * (i - 1) / n, ph * (i + 1) / n + (0.004 if i == n - 1 else 0.0), st)
    for x in (-sw, 0.75):                                            # granite edges
        P = [(x, ys - 0.3, 0.0), (x, -T0 + 0.1, 0.0), (x, -T0 + 0.1, ph + 0.14), (x, -T0, ph + 0.14), (x, ys - 0.1, 0.26), (x, ys - 0.3, 0.26)]; Q = [(p[0] + 0.12, p[1], p[2]) for p in P]; con = "IW_Bldg_Concrete"
        mb.poly_n(P, (-1, 0, 0), con); mb.poly_n(Q, (1, 0, 0), con); mb.poly_n([P[5], Q[5], Q[4], P[4]], (0, 0, 1), con); mb.poly_n([P[4], Q[4], Q[3], P[3]], (0, -0.5, 1), con); mb.poly_n([P[0], Q[0], Q[5], P[5]], (0, -1, 0), con)
    # skirt: level boards, upright battens, heavier corner boards
    z0, z1, k0, k1 = ph + 0.10, ph + 3.2, 3.3, 1.8; km = (k0 + k1) / 2; zm = (z0 + z1) / 2; walls(mb, rect(2 * k0 + 0.16, 2 * k0 + 0.16), ph, z0, st); prof = [(k0, z0), (k1, z1)]
    for i, F in enumerate(S(0.0)):
        P = lambda a, z, k: (F.r[0] * a + F.n[0] * k, F.r[1] * a + F.n[1] * k, z)
        for (ka, za), (kb, zb) in zip(prof[:-1], prof[1:]):
            l = math.hypot(ka - kb, zb - za); v = za / 1.0; mb.poly([P(-ka, za, ka), P(ka, za, ka), P(kb, zb, kb), P(-kb, zb, kb)], tm, [(v, -ka), (v, ka), (v + l, kb), (v + l, -kb)])      # the picture turned: boards lie level
            nb = 10
            for j in range(nb + 1):
                u = -1 + 2 * j / nb; w, t = (0.045, 0.045) if 0 < j < nb else (0.09, 0.06); a, c = u * (ka - w * (j in (0, nb))), u * (kb - w * (j in (0, nb)))
                q = [P(a - w, za, ka + t), P(a + w, za, ka + t), P(c + w, zb, kb + t), P(c - w, zb, kb + t)]; d.poly(q, tm); d.poly([P(a - w, za, ka), q[0], q[3], P(c - w, zb, kb)], tm); d.poly([q[1], P(a + w, za, ka), P(c + w, zb, kb), q[2]], tm)
        if i == 3:                                                   # the low door in the skirt
            a0, a1 = -0.45, 0.45; q = lambda z: k0 + (km - k0) * (z - z0) / (zm - z0) + 0.055; d.poly([P(a0, z0 + 0.05, q(z0)), P(a1, z0 + 0.05, q(z0)), P(a1, zm, q(zm)), P(a0, zm, q(zm))], "IW_Bldg_SteelBrown")
    F4 = S(k1 + 0.09)
    for F in F4: fbox(mb, F, -0.03, F.L + 0.03, z1 - 0.02, z1 + 0.13, -0.18, 0.0, tm, skip_back=False)
    mb.poly([(-k1, -k1, z1), (k1, -k1, z1), (k1, k1, z1), (-k1, k1, z1)], tm)
    # belfry
    zt = z1 + 2.05; hs = 1.50
    for sx in (-1, 1):
        for sy in (-1, 1): pipe4(mb, (sx * hs, sy * hs, z1), (sx * hs, sy * hs, zt + 0.25), ps, tm)
    for z, w in ((zt - 0.42, 0.16), (zt + 0.05, 0.24)):
        for k, (p, q) in enumerate((((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1)))): e = 1.18 if w < 0.2 else 1.3; zz = z + 0.004 * (k % 2); mx = (1 if p[0] != q[0] else 0, 1 if p[1] != q[1] else 0); pipe4(mb, (p[0] * hs * (e if mx[0] else 1), p[1] * hs * (e if mx[1] else 1), zz), (q[0] * hs * (e if mx[0] else 1), q[1] * hs * (e if mx[1] else 1), zz), w, tm)
    pipe4(mb, (-hs, 0, zt + 0.10), (hs, 0, zt + 0.10), 0.22, tm); mb.poly([(-hs, hs, zt + 0.42), (hs, hs, zt + 0.42), (hs, -hs, zt + 0.42), (-hs, -hs, zt + 0.42)], "IW_Bldg_FasciaBrown")
    zb = z1 + 0.55; _lathe(mb, 0, 0, [(0.0, zb + 0.10), (0.33, zb + 0.02), (0.36, zb), (0.355, zb + 0.10), (0.335, zb + 0.14), (0.315, zb + 0.55), (0.30, zb + 0.95), (0.24, zb + 1.08), (0.0, zb + 1.15)], "IW_Bldg_Bronze", 12); pipe4(d, (0, 0, zb + 1.1), (0, 0, zt + 0.02), 0.07, "IW_Bldg_Bronze")
    for q in range(8):                                               # bands of the bell
        t = math.pi * q / 4; d.poly_n([(0.322 * math.cos(t + s * 0.05), 0.322 * math.sin(t + s * 0.05), zb + z) for s, z in ((-1, 0.2), (1, 0.2), (1, 0.9), (-1, 0.9))], (math.cos(t), math.sin(t), 0), "IW_Bldg_Bronze")
    tube(d, [(-1.95, 0, zb + 0.34), (-0.48, 0, zb + 0.34)], 0.065, "IW_Bldg_SteelBrown", 8, caps=True); tube(d, [(-0.52, 0, zb + 0.34), (-0.40, 0, zb + 0.34)], 0.072, "IW_Bldg_StrikerRed", 8, caps=True)
    for x in (-1.7, -0.75): pipe4(d, (x, 0, zb + 0.4), (x, 0, zt), 0.018, "IW_Bldg_SteelGrey")
    # roof: rings from the eave to the top, hollow, the corners lifted
    e0, za = 3.6, H - 1.05; ze = zt + 0.20; rings = [(1.0, 0.0), (0.74, 0.20), (0.48, 0.46), (0.24, 0.74), (0.075, 1.0)]; m = 6

    def at(i, u, k, dz=0.0):
        """Place on the roof: side i, u -1..1 along it, ring k."""
        q, t = rings[k]; F = S(0.0)[i]; lift = 0.24 * abs(u) ** 3 * (1 - t) ** 2; a = u * q * e0; n_ = q * e0; return (F.r[0] * a + F.n[0] * n_, F.r[1] * a + F.n[1] * n_, ze + (za - ze) * t + lift + dz)
    run = 0.0
    for k in range(len(rings) - 1):
        l = math.dist(at(0, 0, k), at(0, 0, k + 1))
        for i in range(4):
            for j in range(m):
                u0, u1 = -1 + 2 * j / m, -1 + 2 * (j + 1) / m; q0, q1 = rings[k][0] * e0, rings[k + 1][0] * e0; mb.poly([at(i, u0, k), at(i, u1, k), at(i, u1, k + 1), at(i, u0, k + 1)], "IW_Roof_TileDark", [(u0 * q0, run), (u1 * q0, run), (u1 * q1, run + l), (u0 * q1, run + l)])
                if k == 0:                                           # edge of the eave and the rafters' ceiling
                    s = [at(i, u0, 0, -0.14), at(i, u1, 0, -0.14)]; mb.poly([s[0], s[1], at(i, u1, 0), at(i, u0, 0)], "IW_Roof_TileDark"); w = [(S(0.0)[i].r[0] * u * hs + S(0.0)[i].n[0] * hs, S(0.0)[i].r[1] * u * hs + S(0.0)[i].n[1] * hs, zt + 0.42) for u in (u0, u1)]; mb.poly([s[1], s[0], w[0], w[1]], "IW_Bldg_FasciaBrown")
        run += l
    for i in range(4):
        F = S(0.0)[i]
        for j in range(12):                                          # rafters
            u = -0.93 + 1.86 * j / 11; o = at(i, u, 0, -0.15); q = (F.r[0] * u * hs * 1.02 + F.n[0] * hs, F.r[1] * u * hs * 1.02 + F.n[1] * hs, zt + 0.40); o = (o[0] - F.n[0] * 0.12, o[1] - F.n[1] * 0.12, o[2] + 0.02); pipe4(d, o, q, 0.075, tm)
        for j in range(20):                                          # round end tiles along the eave
            u = -0.97 + 1.94 * j / 19; p = at(i, u, 0, -0.05); t = [2 * math.pi * k / 6 for k in range(6)]; d.poly([(p[0] + F.r[0] * 0.09 * math.cos(x) + F.n[0] * 0.03, p[1] + F.r[1] * 0.09 * math.cos(x) + F.n[1] * 0.03, p[2] + 0.09 * math.sin(x)) for x in t], "IW_Bldg_SteelGrey")
        for k in range(len(rings) - 1):                              # ridges on the four hips, two round tiles at their ends
            p, q = at(i, 1.0, k), at(i, 1.0, k + 1); c = (-(p[1]), p[0], 0.0); l = math.hypot(*c[:2]); c = (c[0] / l * 0.11, c[1] / l * 0.11, 0.0); A = [(p[0] - c[0], p[1] - c[1], p[2] - 0.03), (p[0] - c[0] * 0.6, p[1] - c[1] * 0.6, p[2] + 0.2), (p[0] + c[0] * 0.6, p[1] + c[1] * 0.6, p[2] + 0.2), (p[0] + c[0], p[1] + c[1], p[2] - 0.03)]; B_ = [(x[0] + q[0] - p[0], x[1] + q[1] - p[1], x[2] + q[2] - p[2]) for x in A]
            for j in range(3): mb.poly_n([A[j], A[j + 1], B_[j + 1], B_[j]], ((-c[0], -c[1], 0.0), (0, 0, 1), (c[0], c[1], 0.0))[j], "IW_Roof_TileDark")
            if k == 0: mb.poly_n(A, (p[0], p[1], 0), "IW_Bldg_SteelGrey")
    zf = za - 0.10; box(mb, -0.36, 0.36, -0.36, 0.36, zf, zf + 0.28, "IW_Bldg_SteelGrey"); box(mb, -0.42, 0.42, -0.42, 0.42, zf + 0.28, zf + 0.34, "IW_Bldg_SteelGrey", skip=())
    _lathe(mb, 0, 0, [(0.20, zf + 0.34), (0.24, zf + 0.42), (0.14, zf + 0.50), (0.22, zf + 0.62), (0.27, zf + 0.76), (0.22, zf + 0.92), (0.10, zf + 1.04), (0.0, H)], "IW_Bldg_SteelGrey", 10)


def build_station(mb, b, rng):
    """Iwatsuki station from the town, 170 m away and more: the glazed bridge over the tracks between two houses with steep gables of dark sheet and white upright panels, three roof bands that step
    up to the gable. Local x = across the tracks, the east exit at -x. Public name of the place, no sign of the operator (W§5a)."""
    W, D = b["size"]; H = float(b["height"]); zp0, zp1 = 7.2, 12.0; white = "IW_Bldg_WhiteMetal"; d = dmb(mb); g = 8.2; Fs = rect_facades(-W / 2 + g, W / 2 - g, -D / 2, D / 2)
    for x in (-11.0, -3.5, 3.5, 11.0):
        for y in (-D / 2 + 1.0, D / 2 - 1.0): box(mb, x - 0.35, x + 0.35, y - 0.35, y + 0.35, 0, zp0 - 0.05, GREY)
    # bridge: white band, long window, white band, low roof
    box(mb, -W / 2 + g, W / 2 - g, -D / 2, D / 2, zp0 - 0.9, zp0, white, skip=((1, 0, 0), (-1, 0, 0)))
    for F in (Fs[0], Fs[2]):
        frect(mb, F, 0, F.L, zp0, zp0 + 1.0, 0.0, white); frect(mb, F, 0, F.L, zp0 + 3.6, zp1, 0.0, white); frect(mb, F, 0, F.L, zp0 + 1.0, zp0 + 3.6, -0.06, LIT); n = 20
        for j in range(n + 1): a = min(max(F.L * j / n, 0.05), F.L - 0.05); fbox(mb, F, a - 0.05, a + 0.05, zp0 + 1.0, zp0 + 3.6, -0.06, 0.04, DARK, extra_skip=[(0, 0, 1), (0, 0, -1)])
        fbox(mb, F, 0, F.L, zp0 + 2.75, zp0 + 2.83, -0.06, 0.03, DARK); fbox(mb, F, 0, F.L, zp1 - 0.22, zp1 + 0.12, 0.0, 0.7, DARK); fbox(mb, F, 0, F.L, zp0 - 0.95, zp0 - 0.75, 0.0, 0.12, GREY)
        sign_quad(mb, F.P(F.L / 2, zp0 + 4.25, 0.05), F.n, 4.0, 1.0, "IW_Bldg_SignBandLit", SIGNS["band"]["station"])
    mb.poly([(-W / 2 + g, -D / 2 - 0.7, zp1 + 0.14), (W / 2 - g, -D / 2 - 0.7, zp1 + 0.14), (W / 2 - g, D / 2 + 0.7, zp1 + 0.14), (-W / 2 + g, D / 2 + 0.7, zp1 + 0.14)], "IW_Roof_Flat")
    for sx in (-1, 1):                                               # the two houses, gable towards the street
        x0, x1 = (-W / 2, -W / 2 + g) if sx < 0 else (W / 2 - g, W / 2); ze = 13.5; sl = (H - 0.35 - ze) / (D / 2); walls(mb, rect(g, D, x0, -D / 2), 0.0, ze, white); _roof_gable(mb, x0, x1, -D / 2, D / 2, ze, sl, "x", (0.75, 0.75), 0.30, METAL, DARK, "IW_Bldg_Soffit", white, 0.2)
        Q = rect_facades(x0, x1, -D / 2, D / 2); G = Q[1] if sx > 0 else Q[3]
        for F in (Q[0], Q[2]): fbox(mb, F, -0.7, F.L + 0.7, ze - sl * 0.75 - 0.32, ze - sl * 0.75 - 0.10, 0.76, 0.95, DARK, skip_back=False)
        for a, w in ((2.6, 1.5), (D / 2, 1.0), (D - 2.6, 1.5)):      # three tall windows, a small one over them
            frect(mb, G, a - w / 2, a + w / 2, 6.3, 12.4, 0.03, LIT)
            for z in (6.3, 8.3, 10.3, 12.4): fbox(d, G, a - w / 2 - 0.06, a + w / 2 + 0.06, z - 0.05, z + 0.05, 0.0, 0.08, DARK)
            for k in (-1, 0, 1): fbox(d, G, a + k * w / 2 - 0.05, a + k * w / 2 + 0.05, 6.3, 12.4, 0.0, 0.08, DARK, extra_skip=[(0, 0, 1), (0, 0, -1)])
        fbox(mb, G, D / 2 - 0.45, D / 2 + 0.45, 13.6, 14.5, 0.0, 0.05, DARK); _pent(mb, G, 0, D, 5.3, 0.0, 3.4, 1.15, 0.2, METAL, DARK, "IW_Bldg_Soffit")
        for a in (0.4, D * 0.33, D * 0.67, D - 0.4): pipe4(mb, G.P(a, 0.0, 3.0), G.P(a, 4.1, 3.0), 0.16, GREY)
        frect(mb, G, 1.0, D - 1.0, 0.0, 3.9, 0.03, LIT); sign_quad(mb, G.P(D / 2, 5.75, 0.05), G.n, 4.0, 1.0, "IW_Bldg_SignBandLit", SIGNS["band"]["station"])
        for F in (Q[0], Q[2]):                                       # small windows of the rooms on the long sides, the slanted one of the stairs
            for a, z in ((1.7, 1.6), (4.1, 1.6), (6.5, 1.6), (2.0, 10.3), (6.2, 10.3)): fbox(mb, F, a - 0.6, a + 0.6, z, z + (0.9 if z < 3 else 1.8), 0.0, 0.05, DARK)
            P = [F.P(1.2, 4.6, 0.04), F.P(6.8, 7.6, 0.04), F.P(6.8, 8.8, 0.04), F.P(1.2, 5.8, 0.04)]; mb.poly_n(P, F.n, GLASS)


def build_tower(mb, b, rng):
    """Condominium tower near the station, seen from 150 m and more. Broad side: nine flats a floor behind closed balconies, upright dark strips with a thin red line. Narrow side: a white wall
    without windows over two thirds of the height, the outside stairs, one small window a floor. Walls and windows from the picture of the far town (lamps in the vertex colour)."""
    W, D = b["size"]; H = float(b["height"]); st = int(b["storeys"]); r = random.Random(seed_of(b["id"], "flats")); ze = H - 0.9; g0 = 3.6; sh = (ze - g0) / (st - 1); Fs = rect_facades(-W / 2, W / 2, -D / 2, D / 2)
    beige, white, dark, red, shade = (0.78, 0.70, 0.58), (0.90, 0.89, 0.86), (0.24, 0.22, 0.21), (0.52, 0.14, 0.11), (0.60, 0.54, 0.46); u = cells.uv(cells.PLAIN, 8); mid = ((u[0] + u[2]) / 2, (u[1] + u[3]) / 2)

    def plain(pts, c): mb.poly(pts, TOWN, [Corner(mid, (*c, 0.0))] * len(pts))

    def flat(F, a0, a1, z0, z1, dd, c): plain([F.P(a0, z0, dd), F.P(a1, z0, dd), F.P(a1, z1, dd), F.P(a0, z1, dd)], c)

    def slab(F, a0, a1, z0, z1, d0, d1, c, faces="flrtb"):
        P = F.P; q = {"f": [P(a0, z0, d1), P(a1, z0, d1), P(a1, z1, d1), P(a0, z1, d1)], "l": [P(a0, z0, d0), P(a0, z0, d1), P(a0, z1, d1), P(a0, z1, d0)], "r": [P(a1, z0, d1), P(a1, z0, d0), P(a1, z1, d0), P(a1, z1, d1)], "t": [P(a0, z1, d1), P(a1, z1, d1), P(a1, z1, d0), P(a0, z1, d0)], "b": [P(a0, z0, d0), P(a1, z0, d0), P(a1, z0, d1), P(a0, z0, d1)]}
        for f in faces: plain(q[f], c)

    def window(F, name, a0, a1, z0, z1, ev, nt, hue):
        x0, y0, x1, y1 = cells.uv(name); on, late = r.random() < ev, r.random() < nt; code = (128 + 32 * (on + 2 * late) + (hue if on or late else r.randrange(32))) / 255.0; c = (*dark, code)
        mb.poly([F.P(a0, z0, 0.02), F.P(a1, z0, 0.02), F.P(a1, z1, 0.02), F.P(a0, z1, 0.02)], TOWN, [Corner(q, c) for q in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))])
    fl = [g0 + k * sh for k in range(st - 1)] + [ze]; nb = 9; w = W / nb
    for i, F in enumerate(Fs):                                       # body: ground floor, storeys, the last one set off in dark
        flat(F, 0, F.L, 0.0, g0, 0, shade); flat(F, 0, F.L, g0, fl[-2], 0, beige); flat(F, 0, F.L, fl[-2], H, 0, dark); slab(F, -0.12, F.L + 0.12, H - 0.10, H + 0.22, -0.3, 0.12, white, "f")
    mb.poly([(-W / 2, -D / 2, ze), (W / 2, -D / 2, ze), (W / 2, D / 2, ze), (-W / 2, D / 2, ze)], TOWN, [Corner(mid, (0.62, 0.64, 0.64, 0.0))] * 4)
    for F, dep, front in ((Fs[0], 1.7, True), (Fs[2], 1.5, False)):
        for k in range(st - 1):
            z = fl[k]
            slab(F, 0.0, F.L, z - 0.22, z + 1.10, 0.0, dep, beige if k % 5 else white, "flrb" if front else "flr")
            for q in range(nb if front else 0):
                a = q * w; hue = r.choice((0, 0, 1, 8, 8, 9, 11, 16, 16, 17, 19, 12)); m = q % 2; x = a + (0.35 if m else w - 0.35 - 2.4); window(F, "floor4%d" % r.randrange(6), x, x + 2.4, z + 0.05, z + 2.12, 0.46, 0.18, hue); x = a + (w - 0.3 - 0.95 if m else 0.3); window(F, "small%d" % r.randrange(9), x, x + 0.95, z + 0.9, z + 2.0, 0.20, 0.08, hue)
            if not front:                                            # corridor lamps: one band of light a floor
                x0, y0, x1, y1 = cells.uv("bath0"); [mb.poly([F.P(a, z + 2.2, 0.1), F.P(a + 0.5, z + 2.2, 0.1), F.P(a + 0.5, z + 2.35, 0.1), F.P(a, z + 2.35, 0.1)], TOWN, [Corner(q, (*white, (128 + 96 + 11) / 255)) for q in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]) for a in (4, 12, 20, 28)]
        for q in range(1, nb):                                       # walls between the flats, every third as a strip over all floors
            a = q * w; big = q % 3 == 0; slab(F, a - (0.55 if big else 0.08), a + (0.55 if big else 0.08), g0, fl[-2] + 1.2, 0.0, dep + (0.10 if big else -0.12), dark if big else shade, "flr")
            if big: slab(F, a + 0.60, a + 0.72, g0, fl[-2] + 1.2, dep, dep + 0.06, red, "f")
    for i, F in ((1, Fs[1]), (3, Fs[3])):
        a0, a1 = (5.2, D - 0.6) if i == 1 else (0.6, D - 5.2); s0, s1 = (1.9, 4.6) if i == 1 else (D - 4.6, D - 1.9); zt = g0 + (ze - g0) * 0.70; slab(F, a0, a1, 1.2, zt, 0.0, 0.32, white, "flrt")
        for z in [g0 + (zt - g0) * q / 5 for q in range(1, 5)]: flat(F, a0, a1, z, z + 0.05, 0.335, (0.70, 0.69, 0.66))
        for k in range(st - 1):                                      # outside stairs: fronts with dark gaps between them
            z = fl[k]; x0, y0, x1, y1 = cells.uv("bath0"); c = (*dark, (128 + 96 + (11 if k % 3 == 1 else 3)) / 255)      # lit all night: the one light of such a tower that never goes out
            mb.poly([F.P(s0, z + 1.05, 0.03), F.P(s1, z + 1.05, 0.03), F.P(s1, z + sh - 0.15, 0.03), F.P(s0, z + sh - 0.15, 0.03)], TOWN, [Corner(q, c) for q in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))])
            slab(F, s0, s1, z - 0.15, z + 1.05, 0.0, 1.0, shade, "flrb")
            if z > zt: x = a0 + 2.0 if i == 1 else a1 - 2.8; window(F, "small%d" % r.randrange(9), x, x + 0.8, z + 1.0, z + 1.95, 0.25, 0.1, 8); window(F, "sash%d" % r.randrange(18), x + 3.6, x + 5.3, z + 0.9, z + 2.05, 0.3, 0.12, r.choice((8, 9, 16)))
    for q in _tower_top(ze, H): plain(*q)
    F = Fs[0]; frect(mb, F, W / 2 - 4, W / 2 + 4, 0, 3.0, 0.03, LIT); slab(F, W / 2 - 5, W / 2 + 5, 3.0, 3.35, 0, 2.6, white, "flrtb"); sb = SIGNS["by_building"].get(b["id"], {})
    if "apt" in sb: sign_quad(mb, F.P(W / 2, 3.72, 2.62), (0, -1, 0), 3.2, 0.8, "IW_Bldg_SignBand", SIGNS["band"][sb["apt"]])
    pipe4(mb, (7.0, 1.0, H + 3.4), (7.0, 1.0, H + 9.0), 0.16, "IW_Bldg_SteelGrey"); [pipe4(mb, (6.4, 1.0, H + z), (7.6, 1.0, H + z), 0.10, "IW_Bldg_SteelGrey") for z in (6.8, 8.0)]


def _tower_top(ze, H):
    """Lift house, machines and the frame round them on the roof: [(corners, colour)]."""
    out = []
    for x0, x1, y0, y1, z0, z1, c in ((3.5, 9.5, -2.6, 3.4, ze, H + 3.4, (0.70, 0.64, 0.54)), (3.2, 9.8, -2.9, 3.7, H + 3.4, H + 3.65, (0.84, 0.82, 0.78)), (-11.0, -5.0, -2.0, 2.5, ze, H + 1.7, (0.55, 0.55, 0.54)), (-1.5, 1.5, 0.5, 3.0, ze, H + 1.2, (0.72, 0.72, 0.70))):
        for F in rect_facades(x0, x1, y0, y1): out.append(([F.P(0, z0), F.P(F.L, z0), F.P(F.L, z1), F.P(0, z1)], c))
        out.append(([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], c))
    return out
