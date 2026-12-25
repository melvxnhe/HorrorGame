"""cafe_shell.py - what is built into the rooms of the café beside the bare walls: skirtings, door casings and linings, the wainscot with rails, stiles and
mouldings, ceilings (steel deck and beams in front, chamfered timbers behind), floor strips, socket plates, and the marks of 45 years on walls and ceilings
(asset quality, buildings, package P10). Research: Design/AssetQuality/buildings/research/F5_F10_shops_cafe.md, sections 5.2 and 6.2.

Local café frame (cafe_common.py). All of it is a few triangles of profile swept along a line (`sweep`): a profile is a list of (s, d), s metres to the left
of the way the line runs (seen from the side the plane's normal points to), d metres out along that normal; the visible side is on the left of the profile.
Nothing here narrows an opening by more than 3 mm or stands more than 35 mm out of a wall (cafe_clearance.py checks the walk paths); the sliding doors run
5 mm before their walls, so those walls stay bare where a leaf parks. Colours: vertex colours on shared materials, no material of its own but the marks.
"""
import json
import math
import os

import cafe_common as C
from cafe_lib import add, box, cross, lm_key, mul, norm, sub

WT, PT = C.WALL_T, C.PART_T
X0, X1 = WT, C.WIDTH - WT
Y0, Y1 = 0.12, C.DEPTH - WT
YG, YK = C.Y_SERVICE - PT / 2, C.Y_SERVICE + PT / 2                     # guest and service face of the wall at y 10.6
PLAIN, WOOD, WALNUT, STEEL = "IW_Cafe_Plain", "IW_Cafe_WalnutPlain", "IW_Cafe_Walnut", "IW_Cafe_Stainless"
SPRAY, CHAR, DUCT, WHITE = "IW_Cafe_CeilingSpray", "IW_Cafe_CeilingCharcoal", "IW_Cafe_Duct", "IW_Cafe_CeilingWhite"
D0, D1 = C.Y_SIDE_DOOR0, C.Y_SIDE_DOOR1
UP = (0.0, 0.0, 1.0)
CW, CP = 0.045, 0.012                                                   # steel casings: how wide, how far out of the wall
WW, WP = 0.075, 0.034                                                   # wooden casings of the guest rooms


def rgb(r, g, b):
    """A colour as vertex colour on IW_Cafe_Plain (its albedo is 0.92)."""
    return (r / 0.92, g / 0.92, b / 0.92)


# ------------------------------------------------------------------------------------------------ the sweep
def sweep(mb, path, prof, n, mat, closed=False, caps=(False, False), col=None, tex="u"):
    """Pulls `prof` along `path` in the plane with normal n; corners are mitred. col(k, p) -> colour of profile point k at place p.
    tex: "u" = the picture's u runs along the line (timber, strips), "z" = the picture stays upright in the wall (wainscot: v = height)."""
    m = len(path); segs = m if closed else m - 1
    t = [norm(sub(path[(i + 1) % m], path[i])) for i in range(segs)]
    side = [cross(n, q) for q in t]
    def shift(i):
        a, b = (side[i - 1] if closed or i > 0 else side[0]), (side[i % segs] if closed or i < segs else side[-1])
        w = add(a, b); k = sum(p * q for p, q in zip(w, a))
        return mul(w, 1.0 / max(0.25, k))                                # so far that the offset from both sides is s
    W = [shift(i) for i in range(m)]
    P = [[add(add(path[i], mul(W[i], s)), mul(n, d)) for s, d in prof] for i in range(m)]
    run = [0.0]
    for (s0, d0), (s1, d1) in zip(prof, prof[1:]):
        run.append(run[-1] + math.hypot(s1 - s0, d1 - d0))
    u0 = 0.0
    for i in range(segs):
        j = (i + 1) % m; L = math.dist(path[i], path[j]); key = lm_key()
        for k in range(len(prof) - 1):
            ds, dd = prof[k + 1][0] - prof[k][0], prof[k + 1][1] - prof[k][1]
            out = add(mul(side[i], -dd), mul(n, ds))
            q = [P[i][k], P[j][k], P[j][k + 1], P[i][k + 1]]
            along = [u0 + sum((a - b) * c for a, b, c in zip(p, path[i], t[i])) for p in q]
            r = [run[k], run[k], run[k + 1], run[k + 1]]
            uv = list(zip(along, r)) if tex == "u" else [((p[0] if abs(n[1]) > 0.5 else p[1]), p[2]) for p in q]
            c = [col(kk, p) for kk, p in zip((k, k, k + 1, k + 1), q)] if col else None
            mb.poly_n(q, out, mat, uv=uv, col=c, lm=(key, list(zip([a - u0 for a in along], r))))
        u0 += L
    for on, i, s in ((caps[0], 0, -1), (caps[1], m - 1, 1)):
        if on and not closed:
            mb.poly_n(P[i], mul(t[0] if i == 0 else t[-1], s), mat, col=[col(k, p) for k, p in enumerate(P[i])] if col else None)


def shades(*cs):
    """One colour per profile point."""
    return lambda k, p: cs[min(k, len(cs) - 1)]


def wall(axis, c, side):
    """(a, z) on a wall -> point, and its normal: axis "x" = the wall runs along x at y = c."""
    if axis == "x":
        return (lambda a, z, d=0.0: (a, c + side * d, z)), (0.0, float(side), 0.0)
    return (lambda a, z, d=0.0: (c + side * d, a, z)), (float(side), 0.0, 0.0)


def sheet(mb, axis, c, side, a0, a1, z0, z1, mat, col=None):
    P, n = wall(axis, c, side)
    q = [P(a0, z0), P(a1, z0), P(a1, z1), P(a0, z1)]
    mb.poly_n(q, n, mat, uv=[(a0, z0), (a1, z0), (a1, z1), (a0, z1)], col=[col(p) for p in q] if col else None)


# ------------------------------------------------------------------------------------------------ skirtings
VINYL = [(0.0, 0.060), (0.0045, 0.057), (0.005, 0.0)]                    # ソフト巾木 60 mm: glued on, its upper lip a little off the wall
TIMBER = [(0.0, 0.098), (0.008, 0.094), (0.014, 0.080), (0.014, 0.0)]
COVE = [(0.0, 0.085), (0.007, 0.081), (0.009, 0.040), (0.034, 0.0)]      # coved foot of the wet rooms, a line of sealant above it


def _v(path):
    return [(x, y, 0.0) for x, y in path]


def skirtings(mb):
    dark, foot, lip = rgb(0.115, 0.100, 0.088), rgb(0.075, 0.066, 0.058), rgb(0.30, 0.275, 0.25)          # shoes and the mop greyed the lip
    k = CW
    for path in ([(X0, 0.50), (X0, 0.21)], [(X1, 0.21), (X1, 1.77)], [(X1, 1.83), (X1, 2.0)], [(2.38, YG), (0.67, YG)],                  # front, behind the bar
                 [(C.STAFF_DOOR_X1 + k, YK), (C.X_CORR1, YK), (C.X_CORR1, D0 - k)], [(C.X_CORR1, D1 + k), (C.X_CORR1, Y1), (C.BACK_DOOR_X1 + k, Y1)],
                 [(C.X_CORR0, Y1), (C.X_CORR0, 13.38)], [(C.X_CORR0, D0 - k), (C.X_CORR0, YK)],                                       # corridor; bare where the kitchen door parks
                 [(4.82, D0 - k), (4.82, YK), (7.84, YK), (7.84, Y1), (7.71, Y1)], [(5.89, Y1), (4.82, Y1), (4.82, D1 + k)]):              # staff room
        sweep(mb, _v(path), VINYL, UP, PLAIN, col=shades(lip, dark, foot), caps=(True, True))
    w, w2 = (0.95, 0.93, 0.90), (0.62, 0.60, 0.58)
    y, x = YG - 0.020, X1 - 0.020                                       # the face of the wainscot
    for path in ([(x, 7.0), (x, y), (10.5 + WW, y)], [(9.7 - WW, y), (C.STAFF_DOOR_X1 + WW, y)], [(C.STAFF_DOOR_X0 - WW, y), (2.4, y)]):
        sweep(mb, _v(path), TIMBER, UP, WOOD, col=shades(w, (1.1, 1.08, 1.05), w, w2), caps=(True, True))
    t0, t1, t2, t3 = rgb(0.16, 0.15, 0.14), rgb(0.50, 0.50, 0.485), rgb(0.44, 0.44, 0.425), rgb(0.25, 0.245, 0.235)
    p0, p1 = C.PANTRY_Y - 0.04, C.PANTRY_Y + 0.04
    a, b = C.Y_TOILET_LOBBY - PT / 2, C.Y_TOILET_LOBBY + PT / 2
    kx = C.X_KITCHEN_E - PT / 2
    for path in ([(3.38, YK), (kx, YK), (kx, D0 - 0.05)], [(kx, D1 + 0.05), (kx, Y1), (1.44, Y1), (1.44, p1), (1.40, p1), (1.40, p0), (1.15 + k, p0)], [(0.35 - k, p0), (X0, p0), (X0, 12.0)],
                 [(7.96, YK), (9.7 - k, YK)], [(10.5 + k, YK), (X1, YK), (X1, a), (11.1 + k, a)], [(9.5, a), (9.0 + k, a)], [(8.3 - k, a), (7.96, a), (7.96, YK)],
                 [(9.0 + k, b), (9.57, b), (9.57, Y1), (7.96, Y1), (7.96, b), (8.3 - k, b)], [(11.1 + k, b), (X1, b), (X1, Y1), (9.69, Y1), (9.69, b), (10.2 - k, b)]):
        sweep(mb, _v(path), COVE, UP, PLAIN, col=shades(t0, t1, t2, t3), caps=(True, True))


# ------------------------------------------------------------------------------------------------ doors: casings on the wall and the lining of the opening
def casing(mb, axis, c, side, a0, a1, z1, wood=False, legs="lr", deep=0.06, flat=False, z0=0.0, col=None):
    """The frame of an opening a0..a1 up to z1 on one face of a wall. legs: which jambs get a casing on the wall (l = a0). flat: the lining only
    (a sliding leaf runs along this face). deep: how far the lining goes into the opening (half the wall)."""
    P, n = wall(axis, c, side); w, p = (WW, WP) if wood else (CW, CP); e = 0.003
    prof = [(-e, -deep), (-e, p), (w - 0.012, p), (w, p - 0.010), (w, 0.0)] if wood else [(-e, -deep), (-e, p), (w, p), (w, 0.0)]
    if flat:
        prof = [(-e, -deep), (-e, 0.002), (0.004, 0.002)]
    path = [P(a0, z0), P(a0, z1), P(a1, z1), P(a1, z0)]
    if sum(q * (r - s) for q, r, s in zip(cross(n, UP), P(a1, 0), P(a0, 0))) > 0:       # the offset has to point away from the opening
        path = path[::-1]; legs = legs.translate(str.maketrans("lr", "rl"))
    if not flat and legs != "lr":
        path = path[:3] if "l" in legs else path[1:]
    if wood:
        c1, c2 = (1.0, 0.97, 0.94), (0.66, 0.64, 0.61)
        f = lambda k, q: tuple(v * (0.72 + 0.28 * min(1.0, q[2] / 0.35)) for v in ((c2, c1, c1, c1, c2)[k]))
    else:
        base = col or (0.37, 0.355, 0.32)                                 # beige steel, painted twice; darker where hands and trolleys pass
        def f(k, q):
            d = 1.0 - 0.30 * max(0.0, 1.0 - q[2] / 0.5) - (0.18 if k in (0, 3) else 0.0)
            return rgb(*(v * d for v in base))
    sweep(mb, path, prof, n, WOOD if wood else PLAIN, col=f, caps=(legs != "lr" and not flat and "l" not in legs, legs != "lr" and not flat and "l" in legs))


def casings(ip):
    kx, wy0, wy1 = C.X_KITCHEN_E - PT / 2, C.Y_TOILET_LOBBY - PT / 2, C.Y_TOILET_LOBBY + PT / 2
    s0, s1 = C.STAFF_DOOR_X0, C.STAFF_DOOR_X1
    casing(ip, "x", YG, -1, s0, s1, 2.05, wood=True); casing(ip, "x", YK, 1, s0, s1, 2.05, legs="r")         # staff door: 2 cm beside it the corridor's wall begins
    casing(ip, "x", YG, -1, 9.7, 10.5, 2.1, wood=True); casing(ip, "x", YK, 1, 9.7, 10.5, 2.1)              # way to the toilets
    casing(ip, "y", kx, -1, D0, D1, 2.05); casing(ip, "y", C.X_CORR0, 1, D0, D1, 2.05, flat=True)           # kitchen, sliding on the corridor side
    casing(ip, "y", C.X_CORR1, -1, D0, D1, 2.05, deep=0.003); casing(ip, "y", C.X_CORR_E + PT / 2, 1, D0, D1, 2.05)     # staff room (stops on the corridor side: cafe_geo)
    casing(ip, "x", Y1, -1, C.BACK_DOOR_X0, C.BACK_DOOR_X1, 2.05, legs="r", deep=0.003)                      # back door
    casing(ip, "x", wy0, -1, 8.3, 9.0, 2.05); casing(ip, "x", wy1, 1, 8.3, 9.0, 2.05)
    casing(ip, "x", wy0, -1, 10.2, 11.1, 2.05, flat=True); casing(ip, "x", wy1, 1, 10.2, 11.1, 2.05)         # sliding, on the lobby side
    casing(ip, "x", C.PANTRY_Y - 0.04, -1, 0.35, 1.15, 2.05, deep=0.08)
    # pass window: a closed frame, a deeper sill on the guests' side
    for y, s, m in ((YG, -1, WOOD), (YK, 1, PLAIN)):
        P, n = wall("x", y, s); q = [P(0.9, 1.05), P(0.9, 1.55), P(1.8, 1.55), P(1.8, 1.05)]; q = q if s < 0 else q[::-1]
        sweep(ip, q, [(-0.003, -0.06), (-0.003, 0.016), (0.042, 0.016), (0.042, 0.0)], n, m, closed=True, col=shades((0.8, 0.78, 0.75), (1.05, 1.0, 0.95), (0.95, 0.92, 0.9), (0.6, 0.58, 0.55)) if s < 0 else shades(rgb(0.6, 0.6, 0.6)))


# ------------------------------------------------------------------------------------------------ wainscot
def wainscot(cl, axis, c, side, a0, a1, n, cut=(False, False), seed=0):
    """Frame and panel to 1.10 m: bottom rail, stiles, top rail 20 mm before the wall, fielded panels sunk between them, a rounded cap to 1.14 m."""
    P, nn = wall(axis, c, side); F = 0.020; st, z0, z1 = 0.088, 0.205, 0.995
    low = lambda p: 0.66 + 0.34 * min(1.0, p[2] / 0.45)
    tone = lambda k: (lambda p: tuple(v * k * low(p) for v in (1.0, 0.98, 0.96)))
    w = (a1 - a0) / n
    sheet(cl, axis, c + side * F, side, a0, a1, 0.0, z0, WALNUT, tone(0.93)); sheet(cl, axis, c + side * F, side, a0, a1, z1, 1.10, WALNUT, tone(1.02))
    for i in range(n + 1):
        b0, b1 = max(a0, a0 + i * w - st / 2), min(a1, a0 + i * w + st / 2)
        if i == 0:
            b1 = a0 + st * 0.75
        if i == n:
            b0 = a1 - st * 0.75
        sheet(cl, axis, c + side * F, side, b0, b1, z0, z1, WALNUT, tone(0.98 + 0.05 * ((i * 7 + seed) % 3 - 1)))
    for i in range(n):
        b0 = a0 + i * w + (st / 2 if i else st * 0.75); b1 = a0 + (i + 1) * w - (st / 2 if i < n - 1 else st * 0.75); t = 0.92 + 0.09 * ((i * 5 + seed) % 4) / 3
        q = [P(b0, z0), P(b1, z0), P(b1, z1), P(b0, z1)]
        q = q if sum(u * v for u, v in zip(cross(nn, sub(q[1], q[0])), UP)) > 0 else q[::-1]                       # inwards = left
        f = lambda k, p, t=t: tuple(v * (1.16, 0.40, 0.72, 1.06)[k] * t * low(p) for v in (1.0, 0.98, 0.95))
        sweep(cl, q, [(0.0, F), (0.017, 0.006), (0.047, 0.006), (0.062, 0.012)], nn, WALNUT, closed=True, col=f, tex="z")
        e = 0.062; sheet(cl, axis, c + side * 0.012, side, b0 + e, b1 - e, z0 + e, z1 - e, WALNUT, tone(1.02 * t))
    path = [P(a0, 1.10), P(a1, 1.10)]
    path = path if sum(u * v for u, v in zip(cross(UP, sub(path[1], path[0])), nn)) > 0 else path[::-1]              # cap: s = out of the wall, d = up
    sweep(cl, path, [(0.0, 0.041), (0.027, 0.040), (0.0345, 0.031), (0.0345, 0.012), (0.020, -0.003)], UP, WOOD, caps=cut, col=shades((0.75, 0.73, 0.70), (1.25, 1.2, 1.12), (1.3, 1.25, 1.16), (0.9, 0.87, 0.84), (0.45, 0.44, 0.42)))
    for on, a, s in ((cut[0], a0, -1), (cut[1], a1, 1)):
        if on:
            cl.poly_n([P(a, 0), P(a, 0, F), P(a, 1.1, F), P(a, 1.1)], (s, 0, 0) if axis == "x" else (0, s, 0), WALNUT)


def socket(mb, axis, c, side, a, z=0.30):
    """Ivory double socket plate, a little yellow, one screw."""
    P, n = wall(axis, c, side); w, h, d = 0.037, 0.060, 0.007
    ivory = shades(rgb(0.52, 0.47, 0.36), rgb(0.76, 0.70, 0.55))
    q = [P(a - w, z - h), P(a + w, z - h), P(a + w, z + h), P(a - w, z + h)]; q = q if sum(u * v for u, v in zip(cross(n, sub(q[1], q[0])), UP)) > 0 else q[::-1]
    sweep(mb, q, [(0.0, 0.0), (0.004, d)], n, PLAIN, closed=True, col=ivory)
    P2 = lambda b, t: P(b, t, d)
    mb.poly_n([P2(a - w + 0.004, z - h + 0.004), P2(a + w - 0.004, z - h + 0.004), P2(a + w - 0.004, z + h - 0.004), P2(a - w + 0.004, z + h - 0.004)], n, PLAIN, col=[rgb(0.74, 0.68, 0.53)] * 4)
    for dz in (-0.021, 0.021):
        for da in (-0.0065, 0.0065):
            mb.poly_n([P(a + da - 0.0013, z + dz - 0.0045, d + 0.0008), P(a + da + 0.0013, z + dz - 0.0045, d + 0.0008), P(a + da + 0.0013, z + dz + 0.0045, d + 0.0008), P(a + da - 0.0013, z + dz + 0.0045, d + 0.0008)], n, PLAIN, col=[(0.05, 0.05, 0.05)] * 4)


def walls(cl):
    """Wainscot, plaster over it, skirtings, sockets, the strips where two floors meet."""
    # sides of the café that had it before: SW wall from y 7.0, the wall at y 10.6 round its two openings
    sheet(cl, "y", X1 - 0.01, -1, 7.0, YG, 1.10, C.CEIL_LOW, "IW_Cafe_PlasterCream")
    cl.poly_n([(X1, 7.0, 0.0), (X1 - 0.02, 7.0, 0.0), (X1 - 0.02, 7.0, 1.1), (X1, 7.0, 1.1)], (0, -1, 0), WALNUT)
    cl.poly_n([(X1, 7.0, 1.1), (X1 - 0.01, 7.0, 1.1), (X1 - 0.01, 7.0, C.CEIL_LOW), (X1, 7.0, C.CEIL_LOW)], (0, -1, 0), "IW_Cafe_PlasterCream")
    wainscot(cl, "y", X1, -1, 7.0, YG, 6, cut=(True, False), seed=1)
    s0, s1 = C.STAFF_DOOR_X0 - WW, C.STAFF_DOOR_X1 + WW
    wainscot(cl, "x", YG, -1, 2.4, s0, 2, cut=(True, False), seed=2)
    wainscot(cl, "x", YG, -1, s1, 9.7 - WW, 9, seed=3)
    wainscot(cl, "x", YG, -1, 10.5 + WW, X1, 2, seed=5)
    skirtings(cl)
    f = 0.020
    for x in (5.55, 7.15, 8.75):                                          # one plate for each booth, under its table
        socket(cl, "x", YG - f, -1, x)
    socket(cl, "x", YG - f, -1, 11.17); socket(cl, "y", X1 - f, -1, 8.05); socket(cl, "y", X1 - f, -1, 10.05)
    socket(cl, "x", YK, 1, 5.35); socket(cl, "y", 7.84, -1, 11.9); socket(cl, "y", C.X_CORR1, -1, 13.3); socket(cl, "x", YK, 1, 9.45, z=1.18)
    strips(cl)
    dado(cl)


def strips(cl):
    """Brass where tile, planks and carpet meet, worn bright in the lanes; aluminium with a groove in the doors."""
    brass, alu = (0.86, 0.62, 0.28), (0.78, 0.78, 0.77)
    def strip(a, b, w, c, mat=STEEL, h=0.0035):
        n = norm(sub((*b, 0.0), (*a, 0.0)))
        sweep(cl, [(*a, 0.0), (*b, 0.0)], [(w / 2, 0.0), (w / 2 - 0.005, h), (-w / 2 + 0.005, h), (-w / 2, 0.0)][::-1], UP, mat, col=shades(tuple(v * 0.5 for v in c), c, c, tuple(v * 0.5 for v in c)))
    strip((2.5, 7.2), (X1 - 0.02, 7.2), 0.032, brass)
    strip((4.75, 8.3), (4.75, YG - 0.02), 0.026, brass); strip((9.55, 8.3), (9.55, YG - 0.02), 0.026, brass); strip((4.737, 8.3), (9.563, 8.3), 0.026, brass)
    strip((C.STAFF_DOOR_X0 + 0.003, YG + 0.012), (C.STAFF_DOOR_X1 - 0.003, YG + 0.012), 0.036, brass); strip((9.703, YG + 0.012), (10.497, YG + 0.012), 0.036, brass)
    x = C.STAFF_DOOR_X0                                                     # cover of the floor spring the staff door turns on (フロアヒンジ)
    box_tint(cl, x + 0.006, x + 0.25, C.Y_SERVICE - 0.028, C.Y_SERVICE + 0.036, 0.0, 0.003, STEEL, "z", (0.8, 0.79, 0.77))
    strip((C.X_CORR1 + 0.012, D0 + 0.024), (C.X_CORR1 + 0.012, D1 - 0.024), 0.034, alu)
    for y, a, b in ((1.80, 9.33, 11.35),):                                 # floor rail of the inner automatic door
        strip((a, y + 0.06), (b, y + 0.06), 0.060, alu); strip((a, y + 0.06), (b, y + 0.06), 0.014, (0.10, 0.10, 0.10), h=0.0042)


def dado(cl):
    """Washable grey-green paint to 1.1 m in the corridor and the staff room, 3 mm in front of the wall, with holes for the doors; a thin batten covers its edge."""
    t = 0.003
    def field(axis, c, a0, a1, side, holes=()):
        xs = sorted({a0, a1} | {h for q in holes for h in q})
        for a, b in zip(xs, xs[1:]):
            if any(q[0] - 1e-6 <= a and b <= q[1] + 1e-6 for q in holes):
                continue
            P, n = wall(axis, c, side); nn = max(1, round((b - a) / 1.0)); shade = lambda k: (lambda p: tuple(v * (0.80 + 0.20 * min(1.0, p[2] / 0.5)) for v in (1.0, 0.985, 0.96)))
            sheet(cl, axis, c + side * t, side, a, b, 0.0, 1.1, "IW_Cafe_Dado", shade(0))
            q = [P(a, 1.1), P(b, 1.1)]; q = q if sum(u * v for u, v in zip(cross(UP, sub(q[1], q[0])), n)) > 0 else q[::-1]
            sweep(cl, q, [(0.0, 0.024), (0.008, 0.021), (0.0095, 0.006), (0.0, 0.0)], UP, PLAIN, col=shades(rgb(0.17, 0.21, 0.185), rgb(0.23, 0.28, 0.25), rgb(0.19, 0.235, 0.21), rgb(0.08, 0.10, 0.09)), caps=(True, True))
    door = (D0 - CW, D1 + CW); park = (D0, D1)
    field("y", C.X_CORR0, YK, D0 - CW, 1); field("y", C.X_CORR0, 13.38, Y1, 1)                              # the kitchen's leaf slides along the rest
    sheet(cl, "y", C.X_CORR0 + t * 0.6, 1, D1 + 0.003, 13.38, 0.0, 1.1, "IW_Cafe_Dado")
    field("y", C.X_CORR1, YK, Y1, -1, [door])
    xw, xe = C.X_CORR_E + PT / 2, C.X_STAFF_E - PT / 2
    field("y", xw, YK, Y1, 1, [door]); field("y", xe, YK, Y1, -1)
    field("x", YK, xw, xe, 1); field("x", Y1, xw, 5.89, -1); field("x", Y1, 7.71, xe, -1)


# ------------------------------------------------------------------------------------------------ ceilings
def timber(ce, y, w, h, straps, cut=None):
    """A stained beam across the back half: chamfered lower edges, iron straps over its joints."""
    zt, z = C.CEIL_LOW - 0.001, C.CEIL_LOW - h; b = 0.016; k = lm_key()
    prof = [(-w / 2, zt), (-w / 2, z + b), (-w / 2 + b, z), (w / 2 - b, z), (w / 2, z + b), (w / 2, zt)]
    nr = [(0, -1, 0), (0, -1, -1), (0, 0, -1), (0, 1, -1), (0, 1, 0)]                                       # flat faces, hard edges: hewn, not turned
    shade = ((0.70, 0.68, 0.65), (1.05, 1.03, 1.0), (1.45, 1.40, 1.32), (1.45, 1.40, 1.32), (1.05, 1.03, 1.0), (0.70, 0.68, 0.65))        # the knocked edge is paler
    r = [0.0]
    for p, q in zip(prof, prof[1:]):
        r.append(r[-1] + math.dist(p, q))
    xs = [X0, *sorted(straps), X1]
    for n, (x0, x1) in enumerate(zip(xs, xs[1:])):
        t = (1.0, 0.86, 1.10)[(n + int(y * 10)) % 3]                                                       # another tree
        for i in range(5):
            (ya, za), (yb, zb) = prof[i], prof[i + 1]
            c = [tuple(v * t for v in shade[i])] * 2 + [tuple(v * t for v in shade[i + 1])] * 2
            ce.poly_n([(x0, y + ya, za), (x1, y + ya, za), (x1, y + yb, zb), (x0, y + yb, zb)], nr[i], WOOD,
                      uv=[(x0 + y, r[i] + y), (x1 + y, r[i] + y), (x1 + y, r[i + 1] + y), (x0 + y, r[i + 1] + y)], col=c, lm=(k, [(x0, r[i]), (x1, r[i]), (x1, r[i + 1]), (x0, r[i + 1])]))
    for x in straps:                                                                                         # 帯金物: 70 mm flat iron round three sides, four bolt heads
        o = 0.005; y0, y1 = y - w / 2 - o, y + w / 2 + o; z0 = z - o; ce.tint = (0.62, 0.60, 0.58)
        box(ce, x - 0.035, x + 0.035, y0, y1, z0, zt, CHAR, skip="Z")
        for s, yy in ((-1, y0), (1, y1)):
            for zz in (z0 + 0.045, zt - 0.045):
                yb = yy + s * 0.005; ce.poly_n([(x - 0.011, yb, zz - 0.011), (x + 0.011, yb, zz - 0.011), (x + 0.011, yb, zz + 0.011), (x - 0.011, yb, zz + 0.011)], (0, s, 0), CHAR, col=[(1.15, 1.10, 1.02)] * 4)
        ce.tint = None


def ceilings(ce):
    ZF, ZL = C.CEIL_FRONT, C.CEIL_LOW; yf = 0.20
    # ---- front half: steel deck, sprayed charcoal. Everything that hangs there ends at 3.30, the lower flange
    n = 25; p = (7.2 - yf) / n; top, web, dz = 0.080, 0.034, 0.052; k = lm_key(); y, r = yf, 0.0
    low, edge, deep = (1.10, 1.06, 1.02), (1.32, 1.27, 1.20), (0.50, 0.49, 0.48)                              # dust and wear on the edges, dark in the grooves
    pts = [(yf, ZF, low)]
    for i in range(n):
        a = yf + i * p + (p - top - 2 * web) / 2
        pts += [(a, ZF, edge), (a + web, ZF + dz, deep), (a + web + top, ZF + dz, deep), (a + 2 * web + top, ZF, edge)]
    pts.append((7.2, ZF, low))
    for (ya, za, ca), (yb, zb, cb) in zip(pts, pts[1:]):
        L = math.hypot(yb - ya, zb - za)
        if L < 1e-6:
            continue
        ce.poly_n([(X0, ya, za), (X1, ya, za), (X1, yb, zb), (X0, yb, zb)], (0, zb - za, -(yb - ya)), CHAR, uv=[(0, r), (11.6, r), (11.6, r + L), (0, r + L)], col=[ca, ca, cb, cb], lm=(k, [(0, r), (11.6, r), (11.6, r + L), (0, r + L)]))
        r += L
    for x, s in ((X0, 1), (X1, -1)):                                                                          # the angle at the wall closes the ends of the grooves
        for q, m in (([(x + s * 0.004, yf, ZF - 0.04), (x + s * 0.004, 7.2, ZF - 0.04), (x + s * 0.004, 7.2, ZF + dz), (x + s * 0.004, yf, ZF + dz)], (s, 0, 0)),
                     ([(x, yf, ZF - 0.006), (x + s * 0.045, yf, ZF - 0.006), (x + s * 0.045, 7.2, ZF - 0.006), (x, 7.2, ZF - 0.006)], (0, 0, -1))):
            ce.poly_n(q, m, CHAR, col=[(1.7, 1.62, 1.5)] * 4)
    for x in (2.62, 5.36, 7.90, 10.06):                                                                       # rolled beams under it, clear of cans, cassettes and detectors
        k = lm_key(); w, h, t, z = 0.075, 0.125, 0.010, ZF - 0.125; c, d, e = (1.25, 1.2, 1.13), (0.75, 0.73, 0.70), (1.75, 1.66, 1.52)
        for q, m, cc in (([(x - w, z), (x + w, z)], (0, 0, -1), (c, c)), ([(x - w, z), (x - w, z + t)], (-1, 0, 0), (e, e)), ([(x + w, z), (x + w, z + t)], (1, 0, 0), (e, e)),
                         ([(x - 0.004, z + t), (x - 0.004, ZF)], (-1, 0, 0), (d, (0.5, 0.49, 0.47))), ([(x + 0.004, z + t), (x + 0.004, ZF)], (1, 0, 0), (d, (0.5, 0.49, 0.47)))):
            (xa, za), (xb, zb) = q
            ce.poly_n([(xa, yf, za), (xa, 7.2, za), (xb, 7.2, zb), (xb, yf, zb)], m, CHAR, col=[cc[0], cc[0], cc[1], cc[1]])
    # conduits along the beams to the cans, on saddles
    pipe = (1.9, 1.85, 1.75)
    for x, a, b in ((2.75, 0.3, 7.1), (7.74, 0.3, 7.1), (5.20, 3.0, 7.1)):
        box_tint(ce, x - 0.011, x + 0.011, a, b, ZF - 0.024, ZF - 0.002, CHAR, "yYZ", pipe)
    for y, a, b in ((3.40, 2.75, 7.74), (5.60, 2.75, 7.74), (1.62, 2.75, 7.74)):
        box_tint(ce, a, b, y + 0.075, y + 0.093, ZF - 0.020, ZF - 0.002, CHAR, "xXZ", pipe)
    # trapezes that carry the box duct, straps round the round one
    for y in (1.15, 3.15, 5.25, 6.75):
        box_tint(ce, 5.66, 6.34, y - 0.02, y + 0.02, 2.915, 2.949, DUCT, "", (1.7, 1.65, 1.6))
        for x in (5.69, 6.31):
            box_tint(ce, x - 0.005, x + 0.005, y - 0.005, y + 0.005, 2.949, ZF + 0.01, DUCT, "zZ", (2.2, 2.1, 2.0))
    # ---- the step between the two ceilings: boards with cover strips, the oldest smoke at its foot
    for i in range(6):
        a, b = X0 + 11.6 / 6 * i, X0 + 11.6 / 6 * (i + 1); t = (1.0, 1.08, 0.95)[i % 3]
        ce.poly_n([(a, 7.2, ZL), (b, 7.2, ZL), (b, 7.2, ZF), (a, 7.2, ZF)], (0, -1, 0), CHAR, col=[(0.98 * t, 0.94 * t, 0.88 * t)] * 2 + [(1.18 * t, 1.13 * t, 1.06 * t)] * 2)
        if i:
            box_tint(ce, a - 0.022, a + 0.022, 7.191, 7.2, ZL, ZF - 0.0, CHAR, "YzZ", (1.45, 1.38, 1.28))
    # ---- back half: sprayed plaster between timbers, a plate along the walls
    lum = lambda p: tuple(v * (1.0 - 0.10 * math.sin(p[0] * 0.9 + p[1]) ** 2) for v in (1.0, 0.98, 0.94))
    xs, ys = [X0, 3.0, 6.0, 9.0, X1], [7.32, 8.0, 8.9, 9.8, YG]
    for a, b in zip(xs, xs[1:]):
        for c, d in zip(ys, ys[1:]):
            q = [(a, c, ZL), (b, c, ZL), (b, d, ZL), (a, d, ZL)]; ce.poly_n(q, (0, 0, -1), SPRAY, col=[lum(v) for v in q])
    for y, st in ((7.55, (4.35, 8.55)), (8.45, (6.15,)), (9.35, (3.55, 7.95)), (10.25, (5.65,))):
        timber(ce, y, 0.15, 0.18, st)
    timber(ce, 7.26, 0.12, 0.22, (6.9,))
    sweep(ce, [(X0 + 0.015, 7.32, ZL), (X0 + 0.015, YG, ZL), (X1 - 0.01, YG, ZL), (X1 - 0.01, 7.32, ZL)], [(0.0, 0.092), (0.030, 0.088), (0.038, 0.062), (0.038, 0.0)], (0, 0, -1), WOOD,
          col=shades((0.8, 0.78, 0.75), (1.15, 1.12, 1.07), (1.05, 1.0, 0.97), (0.55, 0.54, 0.52)))
    # ---- service rooms: boards with worm tracks, a plastic angle round every room
    rooms = ((X0, C.X_KITCHEN_E - 0.06, YK, Y1, (0.97, 0.94, 0.86)), (C.X_CORR0, C.X_CORR1, YK, Y1, (0.93, 0.90, 0.83)), (4.82, 7.84, YK, Y1, (0.95, 0.90, 0.80)),
             (7.96, X1, YK, C.Y_TOILET_LOBBY - PT / 2, (0.98, 0.96, 0.91)), (7.96, C.X_WC_SPLIT - PT / 2, C.Y_TOILET_LOBBY + PT / 2, Y1, (0.98, 0.96, 0.91)), (C.X_WC_SPLIT + PT / 2, X1, C.Y_TOILET_LOBBY + PT / 2, Y1, (0.98, 0.96, 0.91)))
    ce.poly_n([(X0, YG, ZL), (X1, YG, ZL), (X1, Y1, ZL), (X0, Y1, ZL)], (0, 0, -1), WHITE, col=[(0.95, 0.92, 0.85)] * 4)
    for a, b, c, d, col in rooms:
        sweep(ce, [(a, c, ZL), (a, d, ZL), (b, d, ZL), (b, c, ZL)], [(0.0, 0.026), (0.004, 0.026), (0.006, 0.004), (0.024, 0.003)], (0, 0, -1), WHITE, closed=True, col=shades((0.55, 0.52, 0.46), (0.88, 0.85, 0.78), (0.60, 0.57, 0.5), col))


def box_tint(mb, x0, x1, y0, y1, z0, z1, mat, skip, col):
    t, mb.tint = mb.tint, col; box(mb, x0, x1, y0, y1, z0, z1, mat, skip=skip); mb.tint = t


# ------------------------------------------------------------------------------------------------ marks
_CELLS = {}


def cell(name):
    if not _CELLS:
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "Assets", "Iwatsuki", "Art", "Textures", "Cafe_Marks", "Cafe_Marks_index.json")
        with open(p, encoding="utf-8") as f:
            _CELLS.update(json.load(f))
    return _CELLS[name]


def mark(dec, axis, c, side, a, z, w, h, name, flip=False, d=0.006, k=1.0):
    """A sheet w x h of the marks picture with its middle at (a, z), d before the wall."""
    P, n = wall(axis, c, side); u0, v0, u1, v1 = cell(name)
    if flip:
        u0, u1 = u1, u0
    dec.poly_n([P(a - w / 2, z - h / 2, d), P(a + w / 2, z - h / 2, d), P(a + w / 2, z + h / 2, d), P(a - w / 2, z + h / 2, d)], n, "IW_Cafe_Room_WallMarks", uv=[(u0, v0), (u1, v0), (u1, v1), (u0, v1)])


def ceiling_mark(dec, x, y, z, w, h, name, flip=False, d=0.006):
    u0, v0, u1, v1 = cell(name); u0, u1 = (u1, u0) if flip else (u0, u1)
    dec.poly_n([(x - w / 2, y - h / 2, z - d), (x + w / 2, y - h / 2, z - d), (x + w / 2, y + h / 2, z - d), (x - w / 2, y + h / 2, z - d)], (0, 0, -1), "IW_Cafe_Room_WallMarks", uv=[(u0, v0), (u1, v0), (u1, v1), (u0, v1)])


def marks(dec):
    """What happened once: each cell of Cafe_Marks lies in one or two places, never twice in one room."""
    g, sw = ("x", YG, -1), ("y", X1 - 0.01, -1)
    mark(dec, *g, 9.12, 1.72, 0.40, 0.50, "ghost"); mark(dec, *g, 3.05, 1.86, 0.46, 0.36, "ghost", flip=True)                       # pictures that are gone
    mark(dec, *g, 6.35, 2.13, 0.55, 0.52, "smoke1"); mark(dec, *g, 7.95, 2.11, 0.50, 0.56, "smoke2")                           # over the sconces
    mark(dec, *g, C.STAFF_DOOR_X1 + WW + 0.20, 2.18, 0.42, 0.50, "crack"); mark(dec, *sw, 9.7, 1.98, 0.7, 0.55, "patch", flip=True)
    mark(dec, *g, C.STAFF_DOOR_X1 + WW + 0.07, 1.36, 0.20, 0.42, "hand1"); mark(dec, *g, 10.5 + WW + 0.06, 1.38, 0.18, 0.40, "hand2")
    w = YG - 0.020; s = X1 - 0.020
    mark(dec, "x", w, -1, 10.98 + 0.12, 0.80, 0.95, 0.16, "rub1", d=0.010); mark(dec, "y", s, -1, 8.9, 0.78, 1.5, 0.20, "rub2", d=0.010)               # sofa backs and bags
    mark(dec, "x", YK, 1, 5.55, 0.62, 0.9, 0.32, "scrape"); mark(dec, "y", C.X_CORR1, -1, 13.05, 0.78, 0.85, 0.30, "scrape", flip=True)      # crates and trolleys
    mark(dec, "y", C.X_CORR0, 1, 11.10, 0.52, 0.75, 0.26, "rub2", flip=True); mark(dec, "y", 7.84, -1, 12.75, 0.80, 1.3, 0.22, "rub1", flip=True)
    mark(dec, "y", C.X_CORR1, -1, D0 - CW - 0.09, 1.20, 0.20, 0.40, "hand2", flip=True); mark(dec, "y", 4.82, 1, D1 + CW + 0.09, 1.16, 0.20, 0.42, "hand1", flip=True)
    mark(dec, "y", 7.84, -1, 11.35, 1.72, 0.30, 0.30, "tape"); mark(dec, "x", YK, 1, 7.45, 1.86, 0.30, 0.24, "holes"); mark(dec, "x", Y1, -1, 5.2, 1.98, 0.42, 0.52, "patch")
    mark(dec, "x", YK, 1, 3.0, 2.10, 0.95, 0.42, "grease", d=0.010)                                                                    # over the range
    mark(dec, "x", C.Y_TOILET_LOBBY - PT / 2, -1, 9.12, 1.10, 0.16, 0.38, "hand1")
    ceiling_mark(dec, 7.2, 8.9, C.CEIL_LOW, 1.02, 0.66, "dust")                                                                          # round the cassette, between two timbers
    ceiling_mark(dec, 10.3, 9.79, C.CEIL_LOW, 0.95, 0.60, "water"); ceiling_mark(dec, 5.45, 13.1, C.CEIL_LOW, 0.80, 0.62, "water", flip=True)
