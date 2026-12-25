#!/usr/bin/env python3
"""shell_higashi.py - the building of Higashi-Iwatsuki station: bridge house, glazed gallery, the gables that step down over both street stairs, stairs' enclosures,
the lift shafts, the old platform roof (package P11, family F11).

    slot.sh /home/user/bpyvenv/bin/python Tools/world/station/shell_higashi.py [--check]      writes Assets/Iwatsuki/Station/Shell/Shell_Higashi.fbx and shell_materials.json

After the real building (Design/AssetQuality/buildings/research/F6_F9_F11_blocks_stations_far.md 4.3): white level panels, a tall parapet with ONE gold line in its upper third, that
folds up into a low gable over the ends; over the stairs smaller gables step down one before the other to an open porch; black tile base; a wall of glass blocks opposite the gates;
the platform is the old one: cream steel with rust at every joint, columns with a rubbed blue foot. Everything the walk touches stays where RailLayout.Higashi and
StationBuilder.Higashi.*.cs have it; the numbers of the contract are the constants below.

    halls       paid x -2..23.8, z -3..10; passage x 23.8..32, z -10.6..27.8; east wing x 32..58, z -10.6..-1; south deck x 49..58, z -20..-10.6; floor 7.5, ceiling 10.7
    openings    paid west z -1.72..1.92 (escalator stair); passage north x 24..32; south deck x 50..56; well over stairs B x 10..17, z -1.2..1.2 in the paid floor
    kept free   gates x 22..23.8, z -1.595..3.62; booth z 3.8..6.4 (window z 4.05..6.15, y 8.5..9.7); office x 23.8..28.6, z 10.95..14.35, its machines on z 10.95; toilet doors
                at z 10, x 0..5.4; lockers x 11..14 at z 10; lift x 2..4, z -1.2..1.2 (upper doors at x 4, lower at x 2)
    stairs      north z 27.8..42 (x 24..30.2, escalator to 32), south z -20..-36 (x 50..54.2, escalator to 56); platform: x -2..-17 (z -1.72..1.92) and B x 10..23 (z -1.2..1.2)
    lamps       entrance lamp y 2.96..3.14 at 0.18..0.42 m before the mouth, on rods up to y 3.32; stair lamps 2.4 m over the steps
"""
import argparse
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shell_kit as K  # noqa: E402
from shell_kit import CANOPY, CEIL, DECK, GROUND, PLAZA, PTOP, SLAB, UP, WALL_T, Batch, Face, V, letters, lit_uv, pane, picture, reveal, sash, sill, unit, wall, window  # noqa: E402
from shell_parts import Hall, Slope, block, column, corner_guard, downpipe, hall_wall, platform_roof, platform_stair, row, slope_dado, wall_between  # noqa: E402

PAID, PASS, WING, DECKS = (-2.0, 23.8, -3.0, 10.0), (23.8, 32.0, -10.6, 27.8), (32.0, 58.0, -10.6, -1.0), (49.0, 58.0, -20.0, -10.6)      # x0 x1 z0 z1
GX0, GX1, CAB0, CAB1, BOOTH0, BOOTH1 = 22.0, 23.8, -1.595, 3.62, 3.8, 6.4
OFFICE = (23.8, 28.6, 10.95, 14.35)
WELL = (10.0, 17.0, -1.2, 1.2)
ESC, ESC_X, ESC_RUN, STAIR_T = (-1.72, 1.92), -2.0, 15.0, 0.12
SB, SB_X, SB_RUN = (-1.2, 1.2), 10.0, 13.0
LIFT = (2.0, 4.0, -1.2, 1.2)
NORTH, SOUTH = dict(zt=27.8, zb=42.0, s0=24.0, s1=30.2, e1=32.0), dict(zt=-20.0, zb=-36.0, s0=50.0, s1=54.2, e1=56.0)
TOWERS = ((21.4, 23.75, 28.05, 30.45, 1), (56.25, 58.25, -22.45, -20.25, -1))             # the lifts of the two exits: x0 x1 z0 z1, side of the doors
BACK_X0, GF_Z0, TOILET_Z1 = 2.0, 10.6, -13.0
CANOPY_X, CANOPY_Z = (-60.0, 68.0), (-4.75, 4.75)
COLUMNS = (-55, -45, -35, -25, 35, 45, 55, 65)                       # HColumnX() of StationBuilder.Higashi.Platform.cs
DECK_COLUMNS = ((0.0, 0.0), (7.0, 0.0), (26.5, 0.0), (30.0, 0.0), (38.0, -1.9), (48.0, -1.9), (57.0, -1.9))
PILLARS = ((49.4, -11.0), (57.8, -11.0), (25.5, -10.55), (31.0, -10.55), (38.0, -10.55), (44.0, -10.55))
W = WALL_T
PANEL, DARK, LINE = "ShellLevel", "ShellBaseBlack", "t.gold"
EAVE, BAND, OUT = 10.72, 0.95, 0.35                                  # the big parapet: lower edge, height, how far before the wall
HEAD0 = 10.2                                                         # ceiling of the street stairs at their top (a beam of half a metre at the stair head)
YA, YB, PORCH = 9.55, 6.35, 3.36                                     # lower edges of the stepping bands
PITCH = math.tan(math.radians(14.0))
H1 = Hall(PANEL, PANEL, y1=EAVE + 0.06, reveal="t.black", skirt="t.dado", skirt_h=0.12, depth=0.15)


# ------------------------------------------------------------------------------------------------ the parapet with the gold line
def band(b, A, B, n, y, h=BAND, out=OUT, e0=None, e1=None, prof=(), soffit=True, cap=0.16, mat=PANEL):
    """A piece of parapet before the wall from A to B (plan points x, z), n = outward. y: lower edge; e0, e1: how far it runs past A and B (default `out`, a convex corner; a
    concave one takes -out). prof: [(metres from A, rise)] where it folds up. Upright joints only: v of the picture stays inside one panel."""
    A, B, n = V(A[0], 0, A[1]), V(B[0], 0, B[1]), V(n[0], 0, n[1]); d = unit(B - A); L = float(np.linalg.norm(B - A)); e0 = out if e0 is None else e0; e1 = out if e1 is None else e1
    pts = [(-e0, 0.0)] + [tuple(q) for q in prof] + [(L + e1, 0.0)]; g0, g1 = y + h * 0.62, y + h * 0.62 + min(0.10, h * 0.13); P = lambda a, v, o: A + d * a + n * o + UP * v; s = 1.0 if np.cross(n, UP) @ d > 0 else -1.0
    for (a0, r0), (a1, r1) in zip(pts, pts[1:]):
        for v0, v1, m in ((y, g0, mat), (g0, g1, LINE), (g1, y + h - 0.045, mat)):
            uv = None if m != mat else [(s * a0, 0.08 + (v0 - y) / h * 0.44), (s * a0, 0.08 + (v1 - y) / h * 0.44), (s * a1, 0.08 + (v1 - y) / h * 0.44), (s * a1, 0.08 + (v0 - y) / h * 0.44)]
            b.quad(P(a0, v0 + r0, out), P(a0, v1 + r0, out), P(a1, v1 + r1, out), P(a1, v0 + r1, out), n, m, uv=uv)
        t = y + h; b.quad(P(a0, t - 0.045 + r0, out + 0.012), P(a0, t + r0, out + 0.012), P(a1, t + r1, out + 0.012), P(a1, t - 0.045 + r1, out + 0.012), n, "t.cap"); b.quad(P(a0, t + r0, out + 0.012), P(a0, t + r0, out - cap), P(a1, t + r1, out - cap), P(a1, t + r1, out + 0.012), UP, "t.cap")
        b.quad(P(a0, y + r0, out), P(a0, y + r0, out - 0.05), P(a1, y + r1, out - 0.05), P(a1, y + r1, out), -UP, "t.dado")                # the drip under the front sheet
        if soffit:
            b.quad(P(a0, y + r0 + 0.02, out - 0.05), P(a0, y + r0 + 0.02, -0.02), P(a1, y + r1 + 0.02, -0.02), P(a1, y + r1 + 0.02, out - 0.05), -UP, "t.soffit")


def seams(b, P0, P1, Q0, Q1, n, step=0.45, h=0.03):
    """Standing seams of a metal roof between the eave line P0-P1 and the ridge line Q0-Q1."""
    P0, P1, Q0, Q1 = (np.asarray(q, float) for q in (P0, P1, Q0, Q1)); k = int(np.linalg.norm(P1 - P0) / step); d = unit(P1 - P0)
    for i in range(1, k):
        t = i / k; a, c = P0 + (P1 - P0) * t, Q0 + (Q1 - Q0) * t
        for s in (-1, 1):
            b.quad(a, c, c + n * h, a + n * h, d * s, "t.roofdark")


def gable_window(b, F, w, v0, v1, pitch, lit="stairroom", depth=0.10):
    """The window that fills a low gable: level sill, a head that follows the roof, a post in the middle."""
    P = lambda u, v, d: F.at(u, v, d); tip = v1 + w * pitch; O = [(-w, v0), (-w, v1), (0, tip), (w, v1), (w, v0)]; r = lit_uv(lit if lit else "glass"); U = lambda u, v: (r[0] + (u + w) / (2 * w) * (r[2] - r[0]), r[1] + (v - v0) / (tip - v0) * (r[3] - r[1]))
    for (a, c) in zip(O, O[1:] + O[:1]):
        m = F.U * (-(a[0] + c[0]) / 2) + UP * ((v0 + v1) / 2 + 0.2 - (a[1] + c[1]) / 2); b.quad(P(*a, 0), P(*c, 0), P(*c, -depth), P(*a, -depth), m, "t.black")
    for q in ([(-w, v0), (-w, v1), (0, tip), (0, v0)], [(0, v0), (0, tip), (w, v1), (w, v0)]):
        b.face([P(*c, -depth) for c in q], F.N, "ShellLit", uv=[U(*c) for c in q])
    f = 0.07; e = -depth + 0.03
    for x0, x1 in ((-w, -w + f), (-f / 2, f / 2), (w - f, w)):
        t = lambda u: v1 + (w - abs(u)) * pitch; b.quad(P(x0, v0, e), P(x0, t(x0), e), P(x1, t(x1), e), P(x1, v0, e), F.N, "t.black")
    b.quad(P(-w, v0, e), P(-w, v0 + f, e), P(w, v0 + f, e), P(w, v0, e), F.N, "t.black")
    for s in (-1, 1):
        b.quad(P(s * w, v1 - f, e), P(s * w, v1, e), P(0, tip, e), P(0, tip - f, e), F.N, "t.black")
    b.quad(P(-w - 0.04, v0 + 0.012, 0), P(w + 0.04, v0 + 0.012, 0), P(w + 0.04, v0, 0.05), P(-w - 0.04, v0, 0.05), UP, "t.gutter"); b.quad(P(-w - 0.04, v0, 0.05), P(w + 0.04, v0, 0.05), P(w + 0.04, v0 - 0.035, 0.05), P(-w - 0.04, v0 - 0.035, 0.05), F.N, "t.gutter")


def gable_step(b, x0, x1, za, zb, y, below, h=0.62, out=0.32, win=True, lit="stairroom"):
    """One of the stepping houses over a street stair: side bands with the gold line, the front gable with its window, a dark metal roof. za: where it leaves the wall behind it,
    zb: its front; y: lower edge of its band; below: height at which its front wall begins."""
    s = 1 if zb > za else -1; c, hw = (x0 + x1) / 2, (x1 - x0) / 2; o = hw + out; rise = o * PITCH; F = Face(V(c, 0, zb), V(0, 0, s)); top = y + 0.05
    if win:                                                          # front wall round the window
        w = hw * 0.70; v0, v1 = max(below + 0.75, y - 0.95), y - 0.05; line = lambda u: top + (o - abs(u)) * PITCH - out * PITCH
        for a, e in ((-hw, -w), (w, hw)):
            b.quad(F.at(a, below), F.at(a, line(a)), F.at(e, line(e)), F.at(e, below), F.N, PANEL)
        b.quad(F.at(-w, below), F.at(-w, v0), F.at(w, v0), F.at(w, below), F.N, PANEL)
        for a, e in ((-w, 0.0), (0.0, w)):
            k = lambda u: v1 + (w - abs(u)) * PITCH; b.quad(F.at(a, k(a)), F.at(a, line(a)), F.at(e, line(e)), F.at(e, k(e)), F.N, PANEL)
        gable_window(b, F, w, v0, v1, PITCH, lit)
    else:
        b.face([F.at(-hw, below), F.at(-hw, top), F.at(0, top + hw * PITCH), F.at(hw, top), F.at(hw, below)], F.N, PANEL)
    zl, zh = min(za, zb), max(za, zb)
    for x, n in ((x0, -1), (x1, 1)):
        band(b, (x, za), (x, zb), (n, 0), y, h, out, e0=0.0)
    band(b, (x0, zb), (x1, zb), (0, s), y, h, out, prof=[(hw, rise)])
    ze = zb + s * (out - 0.02); yt = y + h - 0.03                     # the roof: from the band's cap up to the ridge
    for k in (-1, 1):
        q = [V(c + k * (o - 0.14), yt, za), V(c + k * (o - 0.14), yt, ze), V(c, yt + (o - 0.14) * PITCH, ze), V(c, yt + (o - 0.14) * PITCH, za)]; n = unit(V(k * PITCH, 1, 0)); b.quad(*q, n, "t.roofdark"); seams(b, q[0], q[1], q[3], q[2], n)


# ------------------------------------------------------------------------------------------------ street stairs
def tube(b, c, along, n, l=1.2):
    """Bare fluorescent fitting under a ceiling: a white body, the tube as one glowing strip. n = the way it looks."""
    c, d, n = np.asarray(c, float), unit(along), unit(n); s = np.cross(d, n); g = lit_uv("letters"); m = ((g[0] + g[2]) / 2, (g[1] + g[3]) / 2)
    b.quad(c - d * l / 2 - s * 0.03 + n * 0.075, c - d * l / 2 + s * 0.03 + n * 0.075, c + d * l / 2 + s * 0.03 + n * 0.075, c + d * l / 2 - s * 0.03 + n * 0.075, n, "ShellLit", uv=[m] * 4)
    for k in (-1, 1):
        b.quad(c - d * l / 2 + s * 0.03 * k + n * 0.075, c + d * l / 2 + s * 0.03 * k + n * 0.075, c + d * l / 2 + s * 0.075 * k, c - d * l / 2 + s * 0.075 * k, s * k + n * 0.5, "t.ivory"); b.quad(c + d * l / 2 * k - s * 0.075, c + d * l / 2 * k + s * 0.075, c + d * l / 2 * k + s * 0.03 + n * 0.075, c + d * l / 2 * k - s * 0.03 + n * 0.075, d * k, "t.ivory")


def street(b, S, tower):
    """All of an exit stair but its steps, rails and the escalator: inner walls, dado, sloped ceiling with tubes, outer walls, two stepping gables, the porch."""
    zt, zb, s0, s1, e1 = S["zt"], S["zb"], S["s0"], S["s1"], S["e1"]; d = 1 if zb > zt else -1; run = abs(zb - zt); xc = (s0 + s1) / 2; sl = Slope(V(xc, DECK, zt), V(0, 0, d), run, DECK - PLAZA, 1.8); lo = PLAZA + 3.4; ceil = lambda a: HEAD0 + (lo - HEAD0) * a / run; T = 0.2
    # ---- inside: the two walls, the dado, windows as the outside has them
    zm = zt + d * run * 0.49; wins = [(3.9, 7.35), (5.9, 6.55), (9.2, 4.65)]; g0 = lit_uv("glass")
    for x, n in ((s0, 1), (e1, -1)):
        F = Face(V(x, 0, 0), V(n, 0, 0)); u = lambda z: z * F.U[2]; ln = [(u(zt + d * a), y - 0.5) for a, y in sl.line()]; wall_between(b, F, sorted(ln), sorted([(u(zt), HEAD0), (u(zb), lo)]), PANEL)
        side = np.cross(UP, sl.d)[0]; slope_dado(b, sl, (x - xc) * side, 1 if side * n > 0 else -1, h=1.0 if x == s0 else 1.15, d=0.012)
        for a, y in wins:
            h = tuple(sorted((u(zt + d * (a - 0.45)), u(zt + d * (a + 0.45))))) + (y, y + 1.05); b.quad(F.at(h[0], h[2], 0.006), F.at(h[0], h[3], 0.006), F.at(h[1], h[3], 0.006), F.at(h[1], h[2], 0.006), F.N, "ShellLit", uv=[(g0[0], g0[1]), (g0[0], g0[3]), (g0[2], g0[3]), (g0[2], g0[1])]); sash(b, F, h, 0.022, 1, 2, 0.05, "t.black"); reveal(b, F, h, 0.022, 0.0, "t.black")
    # parapet between the steps and the escalator, a steel cap on it
    for x, n in ((s1, -1), (s1 + 0.2, 1)):
        F = Face(V(x, 0, 0), V(n, 0, 0)); u = lambda z: z * F.U[2]; ln = [(u(zt + d * a), y) for a, y in sl.line()]; wall_between(b, F, sorted((p, y - 0.5) for p, y in ln), sorted((p, y + 0.9) for p, y in ln), "t.ivory")
    L = sl.line()
    for (a0, y0), (a1, y1) in zip(L, L[1:]):
        P = lambda a, y, x: V(x, y, zt + d * a); b.quad(P(a0, y0 + 0.9, s1 - 0.02), P(a0, y0 + 0.9, s1 + 0.22), P(a1, y1 + 0.9, s1 + 0.22), P(a1, y1 + 0.9, s1 - 0.02), UP, "t.steel")
        for x, n in ((s1 - 0.02, -1), (s1 + 0.22, 1)):
            b.quad(P(a0, y0 + 0.86, x), P(a0, y0 + 0.9, x), P(a1, y1 + 0.9, x), P(a1, y1 + 0.86, x), V(n, 0, 0), "t.steel")
    b.quad(V(s1, PLAZA, zb), V(s1, PLAZA + 0.9, zb), V(s1 + 0.2, PLAZA + 0.9, zb), V(s1 + 0.2, PLAZA, zb), V(0, 0, d), "t.ivory")
    # ceiling, the beam at its head, one line of tubes
    n = unit(V(0, -1, -d * (HEAD0 - lo) / run)); q = math.hypot(run, HEAD0 - lo); b.quad(V(s0, HEAD0, zt), V(e1, HEAD0, zt), V(e1, lo, zb), V(s0, lo, zb), n, PANEL, uv=[(s0, 0), (e1, 0), (e1, q), (s0, q)])
    b.quad(V(s0, HEAD0, zt), V(s0, CEIL, zt), V(e1, CEIL, zt), V(e1, HEAD0, zt), V(0, 0, -d), PANEL); m = (s0 + e1) / 2
    for a in np.arange(1.3, run - 0.8, 2.35):
        tube(b, V(m, ceil(a), zt + d * a), V(0, (lo - HEAD0) / run, d), n)
    b.box(V(s0, GROUND, min(zt, zt - d * 0.2)), V(s1, SLAB, max(zt, zt - d * 0.2)), "t.concrete", "z" if d > 0 else "Z")
    # ---- outside: the side walls with their base, ledge and windows; between them the houses step down
    x0, x1 = s0 - T, e1 + T; z0 = zt + d * W; zf = zb
    for x, n in ((x0, -1), (x1, 1)):
        G = Face(V(x, 0, 0), V(n, 0, 0)); u = lambda z: z * G.U[2]; near = tower[3] if d > 0 else tower[2]; tw = (tower[0] < x < tower[1] + 0.1) if x == x1 else (tower[0] < x and abs(tower[1] - x) < 0.1); za = near if tw else z0
        hs = [tuple(sorted((u(zt + d * (a - 0.45)), u(zt + d * (a + 0.45))))) + (y, y + 1.05) for a, y in wins]
        for za_, zb_, ya, top, hh in ((z0, zm, PLAZA, YA + 0.05, hs[:2]), (zm, zf, PLAZA, YB + 0.05, hs[2:])):
            r = sorted((u(za_), u(zb_))); wall(b, G, r[0], r[1], 1.0, top, hh, PANEL)
        for h in hs:
            window(b, None, G, h, 0.10, lit="office", pic=True)
        r = sorted((u(z0), u(zf))); b.quad(G.at(r[0], GROUND, 0.012), G.at(r[0], 1.0, 0.012), G.at(r[1], 1.0, 0.012), G.at(r[1], GROUND, 0.012), G.N, DARK); b.quad(G.at(r[0], 1.0, 0.012), G.at(r[1], 1.0, 0.012), G.at(r[1], 1.0, 0), G.at(r[0], 1.0, 0), UP, "t.cap")
        b.quad(V(x, GROUND, zf), V(x, PORCH, zf), V(x - n * T, PORCH, zf), V(x - n * T, GROUND, zf), V(0, 0, d), PANEL)
        band(b, (x, za), (x, zf), (n, 0), PORCH, 0.72, 0.45, e0=0.0, e1=0.0)      # the ledge of the ground floor runs along the wall into the porch
        b.quad(V(x, PORCH + 0.76, za), V(x + n * 0.30, PORCH + 0.72, za), V(x + n * 0.30, PORCH + 0.72, zf), V(x, PORCH + 0.76, zf), UP, "t.roofdark")
        for z in (zm - d * 0.35, zf - d * 0.6):                       # rain pipes from the bands
            y = (YA if z == zm - d * 0.35 else YB); px = x + n * 0.055; downpipe(b, [V(px, y + 0.02, z), V(px, PORCH + 0.74, z)], 0.045); downpipe(b, [V(px, PORCH + 0.02, z), V(px, 0.1, z)], 0.045)
    gable_step(b, x0, x1, z0, zm, YA, YB + 0.5); gable_step(b, x0, x1, zm, zf, YB, PORCH + 0.3)
    # ---- the porch: a flat ceiling, its band folds up in the middle over a recessed white field with a truss
    P0 = zf; P1 = zf + d * 1.9; out = 0.45; xa, xb = x0 - out, x1 + out; hw = (xb - xa) / 2; c = (xa + xb) / 2; rise = 1.05; F = Face(V(c, 0, P1), V(0, 0, d))
    for x, n in ((x0, -1), (x1, 1)):
        band(b, (x, P0), (x, P1), (n, 0), PORCH, 0.72, out, e0=0.0, e1=0.0, soffit=False)
    f0 = 0.9; band(b, (xa, P1), (xb, P1), (0, d), PORCH, 0.72, 0.0, e0=0.0, e1=0.0, prof=[(f0, 0.0), (hw, rise), (2 * hw - f0, 0.0)], soffit=False)
    b.quad(V(xa, PORCH - 0.02, P0), V(xb, PORCH - 0.02, P0), V(xb, PORCH - 0.02, P1 - d * 0.28), V(xa, PORCH - 0.02, P1 - d * 0.28), -UP, "t.soffit")
    k = hw - f0; back = -0.28; b.face([F.at(-k, PORCH - 0.02, back), F.at(0, PORCH + rise, back), F.at(k, PORCH - 0.02, back)], F.N, PANEL)
    for s in (-1, 1):                                                # underside of the fold, level pieces at the corners
        b.quad(F.at(s * k, PORCH, 0), F.at(0, PORCH + rise, 0), F.at(0, PORCH + rise, back), F.at(s * k, PORCH, back), -UP, "t.soffit"); b.quad(F.at(s * k, PORCH, 0), F.at(s * hw, PORCH, 0), F.at(s * hw, PORCH, back), F.at(s * k, PORCH, back), -UP, "t.soffit")
        b.beam(F.at(s * k * 0.5, PORCH + 0.04, -0.10), F.at(s * k * 0.14, PORCH + rise * 0.80, -0.10), 0.07, 0.07, "t.white", up=V(0, 0, 1), faces="lrtb")
        b.quad(F.at(s * hw, PORCH + 0.70, 0), F.at(0, PORCH + 0.70, 0), F.at(0, PORCH + 0.70, -1.9), F.at(s * hw, PORCH + 0.70, -1.9), UP, "t.roofdark"); r = [F.at(s * k, PORCH + 0.71, -0.02), F.at(0, PORCH + 0.71 + rise, -0.02), F.at(0, PORCH + 0.71 + rise, -1.9), F.at(s * k, PORCH + 0.71, -1.9)]; nn = unit(F.U * s * rise + UP * k); b.quad(*r, nn, "t.roofdark"); seams(b, r[0], r[3], r[1], r[2], nn)
    b.beam(F.at(-k, PORCH + 0.05, -0.10), F.at(k, PORCH + 0.05, -0.10), 0.07, 0.07, "t.white", up=UP, faces="lrtb"); b.beam(F.at(0, PORCH + 0.08, -0.10), F.at(0, PORCH + rise, -0.10), 0.07, 0.07, "t.white", up=V(0, 0, 1), faces="lrtb")
    # front of the stair's lintel, seen under the porch ceiling
    b.quad(V(s0, PORCH - 0.06, zb), V(s0, PORCH - 0.02, zb), V(e1, PORCH - 0.02, zb), V(e1, PORCH - 0.06, zb), V(0, 0, d), "t.dado"); b.quad(V(s0, PORCH - 0.06, zb), V(e1, PORCH - 0.06, zb), V(e1, PORCH - 0.06, zb - d * 0.12), V(s0, PORCH - 0.06, zb - d * 0.12), -UP, "t.dado")
    for x, n in ((s0, 1), (e1, -1)):                                 # steel edges of the mouth
        b.box(V(x, PLAZA, zb), V(x - n * T, PORCH - 0.02, zb + d * 0.012), "t.steel", "xXzZ")
    return sl


def lift_tower(b, t, y1=8.75):
    """The lift of an exit: a panelled shaft with a small band, its door in a steel frame."""
    x0, x1, z0, z1, s = t; b.box(V(x0, 1.0, z0), V(x1, y1 + 0.05, z1), PANEL, "xX" + ("Z" if s > 0 else "z")); b.box(V(x0 - 0.012, GROUND, z0), V(x1 + 0.012, 1.0, z1 + 0.012 if s > 0 else z1), DARK, "xXY" + ("Z" if s > 0 else "z")) if s > 0 else b.box(V(x0 - 0.012, GROUND, z0 - 0.012), V(x1 + 0.012, 1.0, z1), DARK, "xXYz")
    zf = z1 if s > 0 else z0; zb = z0 if s > 0 else z1; c = (x0 + x1) / 2; F = Face(V(c, 0, zf), V(0, 0, s))
    band(b, (x0, zb), (x0, zf), (-1, 0), y1, 0.5, 0.2, e0=0.0); band(b, (x1, zb), (x1, zf), (1, 0), y1, 0.5, 0.2, e0=0.0); band(b, (x0, zf), (x1, zf), (0, s), y1, 0.5, 0.2); b.box(V(x0 - 0.2, y1 + 0.4, min(zb, zf + s * 0.2)), V(x1 + 0.2, y1 + 0.46, max(zb, zf + s * 0.2)), "t.roofdark", "Y")
    lift_door(b, F, PLAZA)
    b.box(F.at(-0.95, 2.62, 0), F.at(0.95, 2.70, 0.75), "t.white", "xXyYzZ")


def lift_door(b, F, y):
    """Two steel leaves of 0.55 x 2.1 m in a frame, a lit call plate beside them."""
    for h in ((-0.65, -0.55, 0, 2.2), (0.55, 0.65, 0, 2.2), (-0.55, 0.55, 2.1, 2.2)):
        b.box(F.at(h[0], y + h[2], 0), F.at(h[1], y + h[3], 0.045), "t.dado", "xXyYzZ")
    for a, c in ((-0.55, -0.004), (0.004, 0.55)):
        b.quad(F.at(a, y, 0.02), F.at(a, y + 2.1, 0.02), F.at(c, y + 2.1, 0.02), F.at(c, y, 0.02), F.N, "t.steel")
    b.quad(F.at(-0.004, y, 0.018), F.at(-0.004, y + 2.1, 0.018), F.at(0.004, y + 2.1, 0.018), F.at(0.004, y, 0.018), F.N, "t.rubber"); b.box(F.at(0.78, y + 0.92, 0), F.at(0.90, y + 1.22, 0.02), "t.steel", "xXyYzZ"); g = lit_uv("letters"); m = ((g[0] + g[2]) / 2, (g[1] + g[3]) / 2); b.quad(F.at(0.82, y + 1.06, 0.022), F.at(0.82, y + 1.10, 0.022), F.at(0.86, y + 1.10, 0.022), F.at(0.86, y + 1.06, 0.022), F.N, "ShellLit", uv=[m] * 4)


# ------------------------------------------------------------------------------------------------ the bridge house
def bridge(shell, inner, glass, floors):
    si, hd = DECK + 0.9, DECK + 2.35; sq = lambda a0, a1, skip=(), pitch=3.0, w=1.7: row(a0, a1, pitch, w, si, hd, skip); H = H1

    def bays(a0, a1, n):
        """Glazed gallery: n bays between white posts of 0.3 m, glass from the floor's kerb to the ceiling's edge."""
        p = (a1 - a0) / n; return [(a0 + i * p + 0.15, a0 + (i + 1) * p - 0.15, DECK + 0.30, CEIL - 0.22) for i in range(n)]
    gal = bays(24.1, 31.9, 2) + bays(32.3, 48.7, 5); C = lambda n: dict(bars=(3, 3), frame=0.055) if n else dict(bars=(2, 1), frame=0.05)
    P, S, E, D = PAID, PASS, WING, DECKS
    hall_wall(shell, glass, H, "z", P[0], P[2], P[3], 1, holes=sq(P[2], P[3], ((ESC[0] - 0.3, ESC[1] + 0.3),), 2.6), doors=[(ESC[0], ESC[1], SLAB, CEIL)], outside=(P[2] - W, P[3] + W), **C(0))
    hall_wall(shell, glass, H, "x", P[2], P[0], P[1], 1, holes=sq(P[0], 21.0), inside=(P[0], GX0), outside=(P[0] - W, S[0]), **C(0))
    hall_wall(shell, glass, H, "x", P[3], P[0], P[1], -1, inside=(P[0], GX0), outside=(P[0] - W, BACK_X0), **C(0))
    hall_wall(shell, glass, H, "z", S[0], S[2], P[2], 1, holes=sq(S[2], P[2] - W, (), 2.4), outside=(S[2] - W, P[2] - W), **C(0)); hall_wall(shell, glass, H, "z", S[0], P[3], S[3], 1, inside=(OFFICE[3], S[3]), outside=(0, 0)); hall_wall(shell, glass, H, "z", S[0], P[3], OFFICE[2], 1, outside=(0, 0))
    blk = (-0.55, 4.45); hall_wall(shell, glass, H, "z", S[1], E[3], S[3], -1, holes=sq(5.6, S[3]), doors=[blk + (DECK, CEIL - 0.25)], outside=(E[3] + W, S[3] + W), **C(0)); glass_blocks(shell, *blk)
    hall_wall(shell, glass, H, "x", S[3], S[0], S[1], -1, doors=[(NORTH["s0"], NORTH["e1"], SLAB, CEIL)], outside=(S[0] - W, S[1] + W))
    hall_wall(shell, glass, H, "x", S[2], S[0], D[0], 1, holes=gal, outside=(S[0] - W, D[0] - W), **C(1)); hall_wall(shell, glass, H, "x", E[3], S[1], E[1], -1, holes=sq(S[1] + 0.4, E[1]), outside=(S[1] + W, E[1] + W), **C(0))
    hall_wall(shell, glass, H, "z", E[1], D[2], E[3], -1, holes=sq(D[2], E[3]), outside=(D[2] - W, E[3] + W), **C(0)); hall_wall(shell, glass, H, "z", D[0], D[2], S[2], 1, holes=[(-19.2, -18.1, si, hd + 0.2), (-13.4, -12.3, si, hd + 0.2)], outside=(D[2] - W, S[2] - W), **C(0))
    hall_wall(shell, glass, H, "x", D[2], D[0], D[1], 1, doors=[(SOUTH["s0"], SOUTH["e1"], SLAB, CEIL)], outside=(D[0] - W, D[1] + W))
    for (x0, x1, z) in ((NORTH["s0"], NORTH["e1"], S[3]), (SOUTH["s0"], SOUTH["e1"], D[2] - W)):     # cheeks and underside of the openings to the street stairs
        for x, n in ((x0, 1), (x1, -1)):
            shell.quad(V(x, DECK - 0.5, z), V(x, CEIL, z), V(x, CEIL, z + W), V(x, DECK - 0.5, z + W), V(n, 0, 0), PANEL)
        shell.quad(V(x0, HEAD0, z), V(x1, HEAD0, z), V(x1, HEAD0, z + W), V(x0, HEAD0, z + W), -UP, PANEL)
    for z, n in ((ESC[0], 1), (ESC[1], -1)):
        shell.quad(V(P[0], DECK - 0.5, z), V(P[0], CEIL, z), V(P[0] - W, CEIL, z), V(P[0] - W, DECK - 0.5, z), V(0, 0, n), PANEL)
    # ---- slab from below: painted steel girders on the columns, secondary beams between them
    for r in ((P[0] - W, S[0], P[2] - W, GF_Z0), (S[0] - W, S[1] + W, S[2] - W, GF_Z0), (S[1] + W, E[1] + W, E[2] - W, E[3] + W), (D[0] - W, D[1] + W, TOILET_Z1, D[3] - W)):
        x0, x1, z0, z1 = r
        if r[0] == P[0] - W:                                         # the hole over stairs B and the lift
            for q in ((x0, WELL[0], z0, z1), (WELL[0], 23.0, z0, SB[0]), (WELL[0], 23.0, SB[1], z1), (23.0, x1, z0, z1)):
                shell.quad(V(q[0], SLAB, q[2]), V(q[1], SLAB, q[2]), V(q[1], SLAB, q[3]), V(q[0], SLAB, q[3]), -UP, "DeckUnder")
        else:
            shell.quad(V(x0, SLAB, z0), V(x1, SLAB, z0), V(x1, SLAB, z1), V(x0, SLAB, z1), -UP, "DeckUnder")
    for x, z0, z1 in ((0.0, -3.2, 10.5), (7.0, -3.2, 10.5), (26.5, -10.8, 10.5), (30.0, -10.8, 10.5), (38.0, -10.8, -0.8), (48.0, -10.8, -0.8), (57.0, -10.8, -0.8), (18.4, 1.35, 10.5), (18.4, -3.2, -1.35), (12.0, 1.35, 10.5)):
        for w, h, y in ((0.30, 0.04, SLAB - 0.40), (0.03, 0.38, SLAB - 0.19)):
            shell.beam(V(x, y, z0), V(x, y, z1), w, h, "t.creamrust", faces="lrb" if h > 0.1 else "lrtb", ends="ab")
    for z, x0, x1 in ((-3.1, -2.2, 23.5), (4.6, -2.2, 32.2), (9.9, -2.2, 32.2), (-10.7, 23.6, 58.2), (-5.8, 23.6, 58.2), (-0.9, 32.3, 58.2)):
        shell.beam(V(x0, SLAB - 0.15, z), V(x1, SLAB - 0.15, z), 0.15, 0.30, "t.cream", faces="lrb")
    # ---- parapet round the roof; it folds up over the north end and over the west end of the gallery
    o = OUT; R = (S[1] - S[0] + 2 * W) / 2; xn = S[0] - W
    band(shell, (BACK_X0, 28.05), (xn, 28.05), (0, 1), EAVE, e1=0.0); band(shell, (xn, 28.05), (S[1] + W, 28.05), (0, 1), EAVE, e0=0.0, prof=[(R, (R + o) * PITCH)])
    band(shell, (S[1] + W, 28.05), (S[1] + W, E[3] + W), (1, 0), EAVE, e1=-o); band(shell, (S[1] + W, E[3] + W), (E[1] + W, E[3] + W), (0, 1), EAVE, e0=-o); band(shell, (E[1] + W, E[3] + W), (E[1] + W, D[2] - W), (1, 0), EAVE); band(shell, (E[1] + W, D[2] - W), (D[0] - W, D[2] - W), (0, -1), EAVE)
    band(shell, (D[0] - W, D[2] - W), (D[0] - W, S[2] - W), (-1, 0), EAVE, e1=-o); band(shell, (D[0] - W, S[2] - W), (S[1] + W, S[2] - W), (0, -1), EAVE, e0=-o, e1=0.0); band(shell, (S[1] + W, S[2] - W), (xn, S[2] - W), (0, -1), EAVE, e0=0.0, prof=[(R, (R + o) * PITCH)])
    band(shell, (xn, S[2] - W), (xn, P[2] - W), (-1, 0), EAVE, e1=-o); band(shell, (xn, P[2] - W), (P[0] - W, P[2] - W), (0, -1), EAVE, e0=-o); band(shell, (P[0] - W, P[2] - W), (P[0] - W, P[3] + W), (-1, 0), EAVE); band(shell, (P[0] - W, P[3] + W), (BACK_X0, P[3] + W), (0, 1), EAVE, e1=-o); band(shell, (BACK_X0, P[3] + W), (BACK_X0, 28.05), (-1, 0), EAVE, e0=-o)
    for z, s in ((28.05, 1), (S[2] - W, -1)):                         # white field under each fold and the roof behind it
        F = Face(V((xn + S[1] + W) / 2, 0, z), V(0, 0, s)); shell.face([F.at(-R, EAVE, 0), F.at(0, EAVE + (R + o) * PITCH + 0.03, 0), F.at(R, EAVE, 0)], F.N, PANEL)
        for k in (-1, 1):
            q = [F.at(k * (R + o - 0.1), EAVE + BAND - 0.04, o), F.at(k * (R + o - 0.1), EAVE + BAND - 0.04, -8), F.at(0, EAVE + BAND - 0.04 + (R + o) * PITCH, -8), F.at(0, EAVE + BAND - 0.04 + (R + o) * PITCH, o)]; n = unit(F.U * k * PITCH + UP); shell.quad(*q, n, "t.roofdark"); seams(shell, q[0], q[1], q[3], q[2], n)
        shell.face([F.at(-R - o, EAVE + BAND - 0.04, -8), F.at(0, EAVE + BAND - 0.04 + (R + o) * PITCH, -8), F.at(R + o, EAVE + BAND - 0.04, -8)], -F.N, "t.roofdark")
    for x0, x1, z0, z1 in ((P[0] - W, xn, P[2] - W, P[3] + W), (BACK_X0, xn, P[3] + W, 28.05), (xn, S[1] + W, S[2] - W, 28.05), (S[1] + W, E[1] + W, E[2] - W, E[3] + W), (D[0] - W, D[1] + W, D[2] - W, D[3] - W)):
        shell.quad(V(x0 - 0.2, EAVE + 0.78, z0 - 0.2), V(x1 + 0.2, EAVE + 0.78, z0 - 0.2), V(x1 + 0.2, EAVE + 0.78, z1 + 0.2), V(x0 - 0.2, EAVE + 0.78, z1 + 0.2), UP, "t.zinc")
    # ---- floors: beige-brown tiles, a dark field under the gates, metal joints where halls meet
    fp, fs, fw, fd = floors; q = lambda b, x0, x1, z0, z1, m: b.quad(V(x0, DECK, z0), V(x0, DECK, z1), V(x1, DECK, z1), V(x1, DECK, z0), UP, m); j = 0.012
    for r in ((P[0], WELL[0], P[2], P[3]), (WELL[0], WELL[1], P[2], WELL[2]), (WELL[0], WELL[1], WELL[3], P[3]), (WELL[1], GX0 - 0.35, P[2], P[3])):
        q(fp, *r, "ShellFloorC")
    q(fp, GX0 - 0.35, GX1, P[2], P[3], "ShellFloorB"); q(fs, S[0], S[0] + 0.35, S[2], S[3], "ShellFloorB"); zj = [S[2], -1.0, 8.6, 18.2, S[3]]
    for a, c in zip(zj, zj[1:]):
        q(fs, S[0] + 0.35, S[1], a + (j if a > S[2] else 0), c - (j if c < S[3] else 0), "ShellFloorC")
        if c < S[3]:
            q(inner, S[0] + 0.35, S[1], c - j, c + j, "t.joint")
    q(inner, E[0], E[0] + 2 * j, E[2], E[3], "t.joint"); q(fw, E[0] + 2 * j, 45.0, E[2], E[3], "ShellFloorC"); q(inner, 45.0, 45.0 + 2 * j, E[2], E[3], "t.joint"); q(fw, 45.0 + 2 * j, E[1], E[2], E[3], "ShellFloorC"); q(fd, D[0], D[1], D[2], D[3] - 2 * j, "ShellFloorC"); q(inner, D[0], D[1], D[3] - 2 * j, D[3], "t.joint")
    # ---- ceilings: white boards with a shadow gap along the walls
    b = inner
    for x0, x1, z0, z1 in (P, S, E, D):
        g = 0.05; b.quad(V(x0 + g, CEIL, z0 + g), V(x0 + g, CEIL, z1 - g), V(x1 - g, CEIL, z1 - g), V(x1 - g, CEIL, z0 + g), -UP, PANEL); Q = [(x0, z0), (x0, z1), (x1, z1), (x1, z0)]; O = [(x0 + g, z0 + g), (x0 + g, z1 - g), (x1 - g, z1 - g), (x1 - g, z0 + g)]; ym = CEIL - 0.015
        for i in range(4):                                           # a flat dark trim 15 mm below the boards, closed to them
            a, c, e, f = Q[i], Q[(i + 1) % 4], O[(i + 1) % 4], O[i]; b.quad(V(a[0], ym, a[1]), V(c[0], ym, c[1]), V(e[0], ym, e[1]), V(f[0], ym, f[1]), -UP, "t.dado"); m = V((x0 + x1) / 2 - (f[0] + e[0]) / 2, 0, (z0 + z1) / 2 - (f[1] + e[1]) / 2); n = V(-(e[1] - f[1]), 0, e[0] - f[0]); b.quad(V(f[0], ym, f[1]), V(e[0], ym, e[1]), V(e[0], CEIL, e[1]), V(f[0], CEIL, f[1]), n * np.sign(n @ m), "t.dado")
    # ---- edges of the well and its kerb, the stairs' wall below it
    for z, n in ((SB[0], -1), (SB[1], 1)):
        b.box(V(WELL[0], DECK, z + n * 0.03 - 0.04), V(WELL[1], DECK + 0.1, z + n * 0.03 + 0.04), "t.dado", "xXzZY")
        for k in (1, -1):                                            # the glass of the balustrade (its rails and posts are the C# code's)
            glass.quad(V(WELL[0], DECK + 0.1, z + n * 0.03), V(WELL[0], DECK + 1.1, z + n * 0.03), V(WELL[1], DECK + 1.1, z + n * 0.03), V(WELL[1], DECK + 0.1, z + n * 0.03), V(0, 0, n * k), "Glass")
    for k in (1, -1):
        glass.quad(V(WELL[1] + 0.03, DECK, SB[0]), V(WELL[1] + 0.03, DECK + 1.1, SB[0]), V(WELL[1] + 0.03, DECK + 1.1, SB[1]), V(WELL[1] + 0.03, DECK, SB[1]), V(k, 0, 0), "Glass")
    b.quad(V(WELL[1], SLAB, SB[0]), V(WELL[1], DECK, SB[0]), V(WELL[1], DECK, SB[1]), V(WELL[1], SLAB, SB[1]), V(-1, 0, 0), "t.concrete")
    # ---- gate line: partitions, booth, the lane beam that carries the boards; office; lift; frames of the doors
    K_ = dict(skirt="t.dado"); block(b, (GX0, P[2]), (GX1, CAB0), PANEL, "xXZ", guards=[(GX0, CAB0, -1, 1), (GX1, CAB0, 1, 1)], **K_); block(b, (GX0, CAB1), (GX1, BOOTH0), PANEL, "xXz", guards=[(GX0, CAB1, -1, -1), (GX1, CAB1, 1, -1)], **K_); block(b, (GX0, BOOTH1), (GX1, P[3]), PANEL, "xX", **K_)
    t = 0.12; hole = (BOOTH0 + 0.25, BOOTH1 - 0.25, DECK + 1.0, DECK + 2.2)
    for x, n in ((GX0, -1), (GX1, 1)):
        O, I = Face(V(x, 0, 0), V(n, 0, 0)), Face(V(x - n * t, 0, 0), V(-n, 0, 0)); c = lambda F, a, e: tuple(sorted((a * F.U[2], e * F.U[2]))); ho, hi = c(O, *hole[:2]) + hole[2:], c(I, *hole[:2]) + hole[2:]
        wall(b, O, *c(O, BOOTH0, BOOTH1), DECK, CEIL, [ho], PANEL); wall(b, I, *c(I, BOOTH0, BOOTH1), DECK, CEIL, [hi], PANEL); reveal(b, O, ho, 0, -t, "t.steel"); sash(b, O, ho, -0.05, 3, 1, 0.04, "t.steel"); pane(glass, O, ho, -0.06, "Glass", both=True); e = c(O, BOOTH0, BOOTH1); b.quad(O.at(e[0], DECK, 0.012), O.at(e[0], DECK + 0.15, 0.012), O.at(e[1], DECK + 0.15, 0.012), O.at(e[1], DECK, 0.012), O.N, "t.dado")
    b.box(V(GX0 + t, DECK, BOOTH0), V(GX1 - t, CEIL, BOOTH0 + 0.02), PANEL, "Z"); b.box(V(GX0 + t, DECK, BOOTH1 - 0.02), V(GX1 - t, CEIL, BOOTH1), PANEL, "z"); b.quad(V(GX0 + t, DECK + 2.6, BOOTH0), V(GX0 + t, DECK + 2.6, BOOTH1), V(GX1 - t, DECK + 2.6, BOOTH1), V(GX1 - t, DECK + 2.6, BOOTH0), -UP, "t.soffit")
    x0, x1, z0, z1 = OFFICE; block(b, (x0, z0), (x1, z1), PANEL, "zXZ", guards=[(x1, z0, 1, -1), (x1, z1, 1, 1)], **K_); F = Face(V(x1, 0, 0), V(1, 0, 0)); u = sorted((F.U[2] * (z0 + 0.5), F.U[2] * (z1 - 0.5))); h = (u[0], u[1], DECK + 1.0, DECK + 2.2); sash(b, F, h, 0.032, 3, 1, 0.05, "t.black"); reveal(b, F, (h[0], h[1], h[2], h[3]), 0.032, 0.0, "t.black", "lrtb"); G = Face(V(0, 0, z1), V(0, 0, 1)); door_frame(b, G, sorted((G.U[0] * (x0 + 1.0), G.U[0] * (x0 + 2.0))))
    x0, x1, z0, z1 = LIFT; b.box(V(x0, DECK, z0), V(x1, CEIL, z1), PANEL, "xXzZ"); b.box(V(x0 - 0.012, DECK, z0 - 0.012), V(x1 + 0.012, DECK + 0.12, z1 + 0.012), "t.dado", "xzZY"); F = Face(V(x1, 0, 0), V(1, 0, 0)); lift_frame(b, F, DECK)
    N = Face(V(0, 0, P[3]), V(0, 0, -1))
    for x in (0.0, 2.2, 4.4):
        door_frame(b, N, sorted((N.U[0] * x, N.U[0] * (x + 1.0))))
    under(shell)


def door_frame(b, F, u, y=DECK, h=2.1, w=0.05):
    """Steel frame round a door leaf that the C# code hangs."""
    for q in ((u[0] - w, u[0], 0, h + w), (u[1], u[1] + w, 0, h + w), (u[0], u[1], h, h + w)):
        b.box(F.at(q[0], y + q[2], 0), F.at(q[1], y + q[3], 0.055), "t.dado", "xXyYzZ")


def lift_frame(b, F, y):
    """Frame round the lift doors of the C# code (two leaves of 0.55 m, 40 mm proud)."""
    for q in ((-0.65, -0.55, 0, 2.2), (0.55, 0.65, 0, 2.2), (-0.55, 0.55, 2.1, 2.2)):
        b.box(F.at(q[0], y + q[2], 0), F.at(q[1], y + q[3], 0.055), "t.dado", "xXyYzZ")


def glass_blocks(b, z0, z1):
    """The wall of glass blocks opposite the gates: it bulges 0.55 m out of the passage's east wall between two white posts, on a floor of its own."""
    y0, y1, x = DECK + 0.14, CEIL - 0.25, PASS[1]; n = 8; m = (z0 + z1) / 2; hw = (z1 - z0) / 2 - 0.10; deep = 0.55; P = [(x + 0.10 + deep * (1 - ((q / n) * 2 - 1) ** 2), m - hw + 2 * hw * q / n) for q in range(n + 1)]; L = 0.0
    for (xa, za), (xb, zb) in zip(P, P[1:]):
        l = math.hypot(xb - xa, zb - za); N = unit(V(-(zb - za), 0, xb - xa))
        b.quad(V(xa, y0, za), V(xa, y1, za), V(xb, y1, zb), V(xb, y0, zb), N, "ShellBlock", uv=[(L, 0), (L, y1 - y0), (L + l, y1 - y0), (L + l, 0)]); o = -N * 0.10; b.quad(V(xa, SLAB, za) + o, V(xa, y1 + 0.25, za) + o, V(xb, y1 + 0.25, zb) + o, V(xb, SLAB, zb) + o, -N, "ShellBlock", uv=[(L, y - DECK) for y in (SLAB, y1 + 0.25)] + [(L + l, y - DECK) for y in (y1 + 0.25, SLAB)])
        b.quad(V(x, DECK, za), V(x, DECK, zb), V(xb, DECK, zb), V(xa, DECK, za), UP, "ShellFloorB"); b.quad(V(x, y1, za), V(x, y1, zb), V(xb, y1, zb), V(xa, y1, za), -UP, "t.soffit"); b.quad(V(xa, DECK, za), V(xa, y0, za), V(xb, y0, zb), V(xb, DECK, zb), N, "t.dado")
        b.quad(V(x, SLAB, za), V(x, SLAB, zb), V(xb + 0.1, SLAB, zb), V(xa + 0.1, SLAB, za), -UP, "t.soffit"); b.quad(V(x, y1 + 0.25, za), V(x, y1 + 0.25, zb), V(xb + 0.12, y1 + 0.25, zb), V(xa + 0.12, y1 + 0.25, za), UP, "t.roofdark"); L += l
    for z, s in ((z0, 1), (z1, -1)):                                 # the posts at both ends
        b.quad(V(x, DECK, z), V(x, y1, z), V(x + W, y1, z), V(x + W, DECK, z), V(0, 0, s), PANEL); b.quad(V(x + 0.10, DECK, z), V(x + 0.10, y1, z), V(x + 0.10, y1, z + s * 0.10), V(x + 0.10, DECK, z + s * 0.10), V(-1, 0, 0), "t.white")
    for y in (DECK + 0.45, DECK + 0.95):                             # two rails before the glass, in the plane of the wall
        b.tube([V(x + 0.05, y, z0 + 0.02), V(x + 0.05, y, z1 - 0.02)], 0.022, "t.steel", 6)
    for z in np.linspace(z0 + 0.55, z1 - 0.55, 4):
        b.tube([V(x + 0.05, DECK, z), V(x + 0.05, DECK + 0.97, z)], 0.02, "t.steel", 6)


def under(b):
    """Everything between the ground and the slab: the ground-floor blocks, the pillars, the walls of the back rooms above them."""
    Z = 28.05; F = Face(V(0, 0, Z), V(0, 0, 1)); s = F.U[0]; X = lambda x0, x1: tuple(sorted((s * x0, s * x1))); up = [X(x, x + 0.95) + (8.55, 9.80) for x in (3.2, 5.2)] + [X(x, x + 0.75) + (8.75, 9.45) for x in (14.6, 19.4)] + [X(7.4, 9.0) + (8.5, 10.0)]; lo = [X(x, x + 1.1) + (4.6, 5.7) for x in (3.4, 8.6, 16.2, 19.6)] + [X(x, x + 1.6) + (1.35, 2.45) for x in (3.2, 8.2, 14.6)]
    hs = up + lo; wall(b, F, *X(BACK_X0, PASS[1] + W), 1.0, EAVE + 0.06, hs + [X(NORTH["s0"] - 0.1, NORTH["e1"] + 0.1) + (1.0, EAVE + 0.06)], PANEL); base(b, F, *X(BACK_X0, NORTH["s0"] - 0.2))
    for i, h in enumerate(hs):
        window(b, None, F, h, 0.12, lit="office" if i in (1, 5, 10) else None, pic=True)
    G = Face(V(BACK_X0, 0, 0), V(-1, 0, 0)); u = lambda z: z * G.U[2]; r = sorted((u(GF_Z0), u(Z))); hw = [tuple(sorted((u(z - 0.5), u(z + 0.5)))) + (y, y + 1.15) for z in (15.4, 18.9, 23.2) for y in (4.5, 8.5)]; wall(b, G, r[0], r[1], 1.0, EAVE + 0.06, hw, PANEL); base(b, G, *r)
    for i, h in enumerate(hw):
        window(b, None, G, h, 0.12, lit="office" if i == 3 else None, pic=True)
    q = sorted((u(PAID[3] + W), u(GF_Z0))); b.quad(G.at(q[0], SLAB, 0), G.at(q[0], EAVE + 0.06, 0), G.at(q[1], EAVE + 0.06, 0), G.at(q[1], SLAB, 0), G.N, PANEL); S = Face(V(0, 0, GF_Z0), V(0, 0, -1)); hs = [(x, x + 1.2, 2.2, 3.2) for x in (5.0, 10.0, 15.0, 20.0, 27.0)]; wall(b, S, BACK_X0, PASS[1] + W, 1.0, SLAB, hs, PANEL); base(b, S, BACK_X0, PASS[1] + W)
    for i, h in enumerate(hs):
        window(b, None, S, h, 0.12, lit="office" if i in (1, 4) else None, pic=True)
    E = Face(V(PASS[1] + W, 0, 0), V(1, 0, 0)); r = sorted((E.U[2] * GF_Z0, E.U[2] * Z)); wall(b, E, r[0], r[1], 1.0, SLAB, [], PANEL); base(b, E, *r)
    # toilets under the south deck: doors to the west, high slits, a vent
    x0, x1, z0, z1 = DECKS[0], DECKS[1] + W, DECKS[2] - W, TOILET_Z1
    for n, a, c, at in ((V(-1, 0, 0), z0, z1, x0), (V(1, 0, 0), z0, z1, x1), (V(0, 0, 1), x0, x1, z1), (V(0, 0, -1), x0, x1, z0)):
        F = Face(V(at, 0, 0) if n[0] else V(0, 0, at), n); k = 2 if n[0] else 0; r = sorted((F.U[k] * a, F.U[k] * c)); hs = []
        if n[0] < 0:
            hs = [tuple(sorted((F.U[2] * (z0 + d), F.U[2] * (z0 + d + 1.0)))) + (PLAZA, 2.1) for d in (1.5, 3.4)] + [tuple(sorted((F.U[2] * z, F.U[2] * (z + 1.2)))) + (2.3, 2.75) for z in (z0 + 4.9,)]
        wall(b, F, r[0], r[1], 1.0, SLAB, hs, PANEL); at_ = r[0]
        for h in sorted(h for h in hs if h[2] < 1.0) + [(r[1], r[1])]:
            base(b, F, at_, h[0]); at_ = h[1]
        for h in hs[:2]:
            reveal(b, F, h, 0, -0.10, "t.dado", "lrt"); pane(b, F, h, -0.10, "t.steel"); b.box(F.at(h[1] - 0.16, 0.95, -0.10), F.at(h[1] - 0.12, 1.20, -0.05), "t.black", "xXyYz")
        for h in hs[2:]:
            window(b, None, F, h, 0.10, lit="office", pic=True)
    for x, z in PILLARS:
        b.box(V(x - 0.35, GROUND, z - 0.35), V(x + 0.35, SLAB, z + 0.35), "t.white", "xXzZ"); b.box(V(x - 0.36, GROUND, z - 0.36), V(x + 0.36, 0.9, z + 0.36), DARK, "xXzZY")
    b.box(V(-1.8, GROUND, 10.1), V(-1.1, SLAB, 10.8), "t.concrete", "xXzZ")
    for x, z, n in ((32.33, 27.2, 0), (32.33, 12.0, 0), (58.33, -2.0, 0), (58.33, -19.4, 0), (24.4, -10.85, -1), (31.9, -10.85, -1)):     # rain pipes
        dz = 0.06 * n; g = V(x, 0, z + dz); downpipe(b, [g + UP * (EAVE + 0.02), g + UP * 0.1] if z > 8 else [g + UP * (EAVE + 0.02), g + UP * 2.6, V(x - 0.16, 2.44, z)] if z < -12 else [g + UP * (EAVE + 0.02), g + UP * (SLAB - 0.4)], 0.05)


def base(b, F, u0, u1, h=1.0):
    if u1 - u0 > 0.02:
        b.quad(F.at(u0, GROUND, 0.012), F.at(u0, h, 0.012), F.at(u1, h, 0.012), F.at(u1, GROUND, 0.012), F.N, DARK); b.quad(F.at(u0, h, 0.012), F.at(u1, h, 0.012), F.at(u1, h, 0), F.at(u0, h, 0), UP, "t.cap")


# ------------------------------------------------------------------------------------------------ names, platform
def names(b):
    """The name in blue cut letters on both plain walls, the exit smaller behind it, a grey strip below."""
    for at, n, sub in ((V(16.2, 0, 28.05), V(0, 0, 1), "北口"), (V(11.0, 0, -3.25), V(0, 0, -1), "南口"), (V(48.75, 0, -15.8), V(-1, 0, 0), "南口")):
        F = Face(at, n); y = 9.62 if n[2] < 0 else 9.70; k = 0.74 if n[2] else 0.62; y = y if n[2] else 9.72; w = letters(b, "東岩槻駅", F, -0.7 * k / 0.74, y, k, 0.05, "t.letterblue", "t.letterblue", gap=0.05, tol=0.034); letters(b, sub, F, w / 2 + 0.55 * k / 0.74 - 0.05, y + 0.02, k * 0.58, 0.04, "t.letterblue", "t.letterblue", gap=0.05, tol=0.04); b.box(F.at(-w / 2 - 0.7 * k / 0.74, y - 0.22, 0), F.at(w / 2 + 0.95 * k / 0.74, y - 0.10, 0.03), "t.steel", "xXyYz")


def platform(canopy, stair, stairb, lift, deckc):
    holes = [(ESC_X - ESC_RUN - 0.25, ESC_X + 0.25, ESC[0] - 0.25, ESC[1] + 0.25), (LIFT[0] - 0.25, LIFT[1] + 0.25, LIFT[2] - 0.25, LIFT[3] + 0.25), (SB_X - 0.25, SB_X + SB_RUN + 0.25, SB[0] - 0.25, SB[1] + 0.25)]
    blocked = lambda x, m: any(h[0] + 0.25 - m < x < h[1] - 0.25 + m for h in holes)
    beams = [x for x in np.arange(CANOPY_X[0] + 2.5, CANOPY_X[1], 5.0) if not blocked(x, 0.4)]
    platform_roof(canopy, *CANOPY_X, *CANOPY_Z, 0.0, holes, list(COLUMNS), beams, 0.55, "columnH", pipes=(0, 2, 4, 6))
    # the escalator stair: enclosure, parapet between steps and escalator
    platform_stair(stair, ESC_X, ESC_RUN, *ESC, STAIR_T, DECK - PTOP, 1.6, PANEL, PANEL, DARK, ceiling=PANEL, flip=-1.0, lights=False)
    sl = Slope(V(ESC_X, DECK, 0.8), V(-1, 0, 0), ESC_RUN, DECK - PTOP, 1.6); L = sl.line()
    for z, n in ((-0.4, -1), (-0.2, 1)):
        F = Face(V(0, 0, z), V(0, 0, n)); ln = [(F.U[0] * (ESC_X - a), y) for a, y in L]; wall_between(stair, F, sorted((p, y - 0.5) for p, y in ln), sorted((p, y + 0.9) for p, y in ln), "t.ivory")
    for (a0, y0), (a1, y1) in zip(L, L[1:]):
        stair.quad(V(ESC_X - a0, y0 + 0.9, -0.42), V(ESC_X - a0, y0 + 0.9, -0.18), V(ESC_X - a1, y1 + 0.9, -0.18), V(ESC_X - a1, y1 + 0.9, -0.42), UP, "t.steel")
    stair.quad(V(ESC_X - ESC_RUN, PTOP, -0.4), V(ESC_X - ESC_RUN, PTOP + 0.9, -0.4), V(ESC_X - ESC_RUN, PTOP + 0.9, -0.2), V(ESC_X - ESC_RUN, PTOP, -0.2), V(-1, 0, 0), "t.ivory")
    yr = lambda a: CEIL + (CANOPY - CEIL) * a / ESC_RUN; nn = unit(V((CEIL - CANOPY) / ESC_RUN, -1, 0)); d = unit(V(-1, (CANOPY - CEIL) / ESC_RUN, 0))
    for a in np.arange(1.3, ESC_RUN - 0.8, 2.45):
        tube(stair, V(ESC_X - a, yr(a) - 0.005, 0.1), d, nn)
    # stairs B: two walls under the slab, beside the well up to the floor; the closed back
    b = stairb; x0, x1 = SB_X, SB_X + SB_RUN; sl = Slope(V(SB_X, DECK, 0.0), V(1, 0, 0), SB_RUN, DECK - PTOP, 1.6)
    for s, zo in ((-1, SB[0]), (1, SB[1])):
        O, I = Face(V(0, 0, zo), V(0, 0, s)), Face(V(0, 0, zo - s * STAIR_T), V(0, 0, -s)); r = sorted((O.U[0] * x0, O.U[0] * x1)); wall(b, O, *r, PTOP + 1.0, SLAB, [], PANEL); base_on(b, O, *r); ln = [(I.U[0] * (x0 + a), y - 0.45) for a, y in sl.line()]; hi = sorted([(I.U[0] * x0, DECK), (I.U[0] * WELL[1], DECK), (I.U[0] * (WELL[1] + 0.001), SLAB), (I.U[0] * x1, SLAB)])
        wall_between(b, I, sorted(ln), hi, PANEL); b.quad(V(x0, DECK - 0.001, zo), V(WELL[1], DECK - 0.001, zo), V(WELL[1], DECK - 0.001, zo - s * STAIR_T), V(x0, DECK - 0.001, zo - s * STAIR_T), UP, "t.steel"); b.quad(V(x1, PTOP, zo), V(x1, SLAB, zo), V(x1, SLAB, zo - s * STAIR_T), V(x1, PTOP, zo - s * STAIR_T), V(1, 0, 0), "t.cap")
        side = np.cross(UP, sl.d)[2]; dado_b(b, sl, (zo - s * STAIR_T) * side, 1 if side * -s > 0 else -1)
    b.box(V(x0 - 0.2, PTOP, SB[0]), V(x0, SLAB, SB[1]), PANEL, "xzZ"); b.quad(V(WELL[1], SLAB - 0.001, SB[0]), V(x1, SLAB - 0.001, SB[0]), V(x1, SLAB - 0.001, SB[1]), V(WELL[1], SLAB - 0.001, SB[1]), -UP, "t.soffit")
    for x in (18.4, 21.2):
        tube(b, V(x, SLAB - 0.002, 0.0), V(1, 0, 0), -UP)
    # lift on the platform
    lx0, lx1, lz0, lz1 = LIFT; lift.box(V(lx0, PTOP + 1.0, lz0), V(lx1, SLAB, lz1), PANEL, "xXzZ"); lift.box(V(lx0 - 0.012, PTOP, lz0 - 0.012), V(lx1 + 0.012, PTOP + 1.0, lz1 + 0.012), DARK, "xXzZY"); lift_frame(lift, Face(V(lx0, 0, 0), V(-1, 0, 0)), PTOP)
    for k, (x, z) in enumerate(DECK_COLUMNS):
        column(deckc, x, z, PTOP, SLAB - 0.42, "columnH2" if k % 2 else "columnH", 0.3, block=False, head=False)


def base_on(b, F, u0, u1):
    """Black foot of a wall that stands on the platform."""
    b.quad(F.at(u0, PTOP, 0.012), F.at(u0, PTOP + 1.0, 0.012), F.at(u1, PTOP + 1.0, 0.012), F.at(u1, PTOP, 0.012), F.N, DARK); b.quad(F.at(u0, PTOP + 1.0, 0.012), F.at(u1, PTOP + 1.0, 0.012), F.at(u1, PTOP + 1.0, 0), F.at(u0, PTOP + 1.0, 0), UP, "t.cap")


def dado_b(b, S, s, n):
    """The dado of stairs B ends under the floor of the hall: beside the well the walls stop there."""
    L = S.line(); side = np.cross(UP, S.d) * n; o = side * 0.012; top = DECK - 0.02; f = lambda a: float(np.interp(a, [q[0] for q in L], [q[1] for q in L])); k = next(a for a in np.arange(0, S.run, 0.01) if f(a) + 1.0 <= top); cuts = sorted({q[0] for q in L} | {k})
    for a0, a1 in zip(cuts, cuts[1:]):
        t0, t1 = min(top, f(a0) + 1.0), min(top, f(a1) + 1.0); b.quad(S.at(a0, f(a0) - 0.4, s) + o, S.at(a0, t0, s) + o, S.at(a1, t1, s) + o, S.at(a1, f(a1) - 0.4, s) + o, side, "t.dado"); b.quad(S.at(a0, t0, s) + o, S.at(a1, t1, s) + o, S.at(a1, t1, s), S.at(a0, t0, s), UP, "t.steel")


# ------------------------------------------------------------------------------------------------ all of it
def build():
    B = {n: Batch("Hi_" + n) for n in ("DeckShell", "DeckInterior", "DeckGlass", "Floor_Paid", "Floor_Passage", "Floor_EastWing", "Floor_SouthDeck", "Sign_front_higashi", "Stair_North", "Stair_South", "Stair_Esc", "Stair_B", "Elevator", "Canopy", "DeckColumns")}
    bridge(B["DeckShell"], B["DeckInterior"], B["DeckGlass"], [B["Floor_" + q] for q in ("Paid", "Passage", "EastWing", "SouthDeck")]); names(B["Sign_front_higashi"])
    street(B["Stair_North"], NORTH, TOWERS[0]); street(B["Stair_South"], SOUTH, TOWERS[1]); lift_tower(B["DeckShell"], TOWERS[0]); lift_tower(B["DeckShell"], TOWERS[1])
    platform(B["Canopy"], B["Stair_Esc"], B["Stair_B"], B["Elevator"], B["DeckColumns"])
    K.settle(list(B.values()))                                      # no two faces in one plane
    return list(B.values())


def main():
    P = argparse.ArgumentParser(description=__doc__.split("\n")[0]); P.add_argument("--check", action="store_true", help="numbers only, no file"); A = P.parse_args(); B = build(); K.report(B)
    if not A.check:
        print(K.export(os.path.join(K.REPO, K.FBX_DIR, "Shell_Higashi.fbx"), B)); print(K.write_materials())


if __name__ == "__main__":
    main()
