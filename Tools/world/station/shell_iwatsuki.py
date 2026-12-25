#!/usr/bin/env python3
"""shell_iwatsuki.py - the building of Iwatsuki station: front with its wings, bridge over the tracks, hall, stairs' enclosures, platform roofs (package P11, family F11).

    slot.sh /home/user/bpyvenv/bin/python Tools/world/station/shell_iwatsuki.py [--check]      writes Assets/Iwatsuki/Station/Shell/Shell_Iwatsuki.fbx and shell_materials.json

After the real building of 2016 (Design/AssetQuality/buildings/research/F6_F9_F11_blocks_stations_far.md 4.1, 4.2, 7): a white stepped storehouse with dark roofs, a pent roof along
the ground floor and the police box in the front; inside cream panels over a dark dado, a dark strip ceiling with small downlights, a two-tone floor; cream steel on the platforms.
Everything the walk touches stays where RailLayout.cs and StationBuilder.Deck.cs / .Track.cs have it; the numbers of the contract are the constants below.

    bridge      passage x -4.5..4.5, z -32..18; paid hall x 4.5..20, z -12.5..6.5; floor 7.5, ceiling 10.7, slab 6.6, eaves 11.3, walls 0.25 outside of that
    openings    passage south x -3..4.5 (stair and escalator), north x -3..3; paid hall east z -12.6..-9.6 and 1.5..4.5 (platform stairs)
    kept free   gates x 4.5..6.3, z -4.6..2.32; staff booth z 2.4..5.0 with its windows z 2.65..4.75, y 8.5..9.7; shop front z -23.5..-16.5; shutter z 8.2..11.8; posters z -6.4..3.6;
                machines on x 4.5 (z -11..-8) and x 6.3 (z -6); lockers x 7.8..10.8 at z 6.5; doors at z -12.5, x 8.3..9.3 and 10.3..11.3; lift doors at x 20, z -4.8..-3.3
    stairs      east z -32..-47 (x -3..3, escalator to 4.55), west z 18..33 (x -3..3), platforms x 20..33 (z -12.6..-9.6 and 1.5..4.5, walls 0.12 inside of that)
    front       ground-floor wall at z -47, the bound of the plaza; police box x -16..-11 (its red lamp at -13.6 / 3.15 / -47.32); lamp over the mouth y 3.40, z -47.18..-47.42
"""
import argparse
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shell_kit as K  # noqa: E402
from shell_kit import CEIL, DECK, GROUND, PLAZA, PTOP, SLAB, TOP, UP, WALL_T, Batch, Face, V, gable_roof, lean_roof, letters, lit_uv, pane, reveal, sash, sill, wall, window  # noqa: E402
from shell_parts import (Hall, Slope, block, bulkhead, column, corner_guard, downlight, downpipe, hall_wall, platform_roof, platform_stair, slope_dado, sloped_window, street_stair, row, wall_between)  # noqa: E402,F401

PX, PZ, QX, QZ = (-4.5, 4.5), (-32.0, 18.0), (4.5, 20.0), (-12.5, 6.5)
GX0, GX1 = 4.5, 6.3
CAB0, CAB1, BOOTH0, BOOTH1 = -4.595, 2.32, 2.4, 5.0
SHOP, TOURIST, POSTERS = (-23.5, -16.5), (8.2, 11.8), (-6.4, 3.6)
STAIR_P1, STAIR_IS, STAIR_X, STAIR_RUN, STAIR_T = (-12.6, -9.6), (1.5, 4.5), 20.0, 13.0, 0.12
EAST, WEST = (-32.0, -47.0), (18.0, 33.0)
P1, ISLAND, CANOPY_X = (-13.65, -8.25), (-1.55, 8.05), (-52.5, 52.5)
P1_MID, IS_MID = -11.05, 3.25
WHITE = "ShellUp"
FRONT = -47.0


# ------------------------------------------------------------------------------------------------ the bridge
def bridge(shell, inner, glass, floors):
    H = Hall(WHITE, "ShellHall"); sill_, head = DECK + 0.32, CEIL - 0.28; tw = lambda a0, a1, skip=(): row(a0, a1, 2.2, 0.85, sill_, head, skip); w = WALL_T
    # ---- walls
    hall_wall(shell, glass, H, "z", PX[0], PZ[0], PZ[1], 1, holes=tw(PZ[0], PZ[1], (SHOP, TOURIST, POSTERS)) + [(SHOP[0], SHOP[1], DECK, DECK + 2.6)], outside=(-32.6, PZ[1] + w), bars=(1, 1))
    hall_wall(shell, glass, H, "z", PX[1], PZ[0], QZ[0] - w, -1, holes=tw(PZ[0], QZ[0] - w), outside=(-32.6, QZ[0] - w)); hall_wall(shell, glass, H, "z", PX[1], QZ[1] + w, PZ[1], -1, holes=tw(QZ[1] + w, PZ[1]), outside=(QZ[1] + w, PZ[1] + w))
    for z, s in ((QZ[0] - w, -1), (QZ[1] + w, 1)):                    # reveal where the passage opens into the paid side: the end of the passage wall
        shell.quad(V(PX[1], DECK, z), V(PX[1], CEIL, z), V(PX[1] + w, CEIL, z), V(PX[1] + w, DECK, z), V(0, 0, -s), "ShellHall")
    hall_wall(shell, glass, H, "x", PZ[0], PX[0], PX[1], 1, doors=[(-3.0, PX[1], SLAB, CEIL)], outside=(PX[0] - w, PX[1] + w)); hall_wall(shell, glass, H, "x", PZ[1], PX[0], PX[1], -1, doors=[(-3.0, 3.0, SLAB, CEIL)], outside=(PX[0] - w, PX[1] + w))
    hall_wall(shell, glass, H, "x", QZ[0], PX[1], QX[1], 1, holes=tw(GX1 + 6.0, QX[1]), doors=[(8.25, 9.35, SLAB, DECK + 2.2), (10.25, 11.35, SLAB, DECK + 2.2)], inside=(GX1, QX[1]), outside=(PX[1] + w, QX[1] + w)); hall_wall(shell, glass, H, "x", QZ[1], PX[1], QX[1], -1, holes=tw(GX1 + 5.0, QX[1]), inside=(GX1, QX[1]), outside=(PX[1] + w, QX[1] + w))
    hall_wall(shell, glass, H, "z", QX[1], QZ[0], QZ[1], -1, doors=[(STAIR_P1[0], STAIR_P1[1], SLAB, CEIL), (STAIR_IS[0], STAIR_IS[1], SLAB, CEIL)], outside=(QZ[0] - w, QZ[1] + w))
    for x0 in (8.25, 10.25):                                         # the C# door leaves hang in these frames; behind them the wall is closed
        shell.box(V(x0, DECK, QZ[0] - 0.06), V(x0 + 1.1, DECK + 2.2, QZ[0] - 0.05), "t.dado", "Z"); reveal(shell, Face(V(0, 0, QZ[0]), V(0, 0, 1)), (-(x0 + 1.1), -x0, DECK, DECK + 2.2) if Face(V(0, 0, 0), V(0, 0, 1)).U[0] < 0 else (x0, x0 + 1.1, DECK, DECK + 2.2), 0, -0.06, "t.steel", "lrt")
    for (z0, z1), n in ((STAIR_P1, 1), (STAIR_IS, 1)):               # cheeks and lintel of the stair openings through the wall
        for z, s in ((max(z0, QZ[0]), 1), (z1, -1)):
            shell.quad(V(QX[1], DECK, z), V(QX[1], CEIL, z), V(QX[1] + w, CEIL, z), V(QX[1] + w, DECK, z), V(0, 0, s), "ShellHall")
            corner_guard(shell, QX[1], z, -1, s)
    for x, s in ((-3.0, 1), (3.0, -1)):
        shell.quad(V(x, DECK, PZ[1]), V(x, CEIL, PZ[1]), V(x, CEIL, PZ[1] + w), V(x, DECK, PZ[1] + w), V(s, 0, 0), "ShellHall"); corner_guard(shell, x, PZ[1], s, -1)
    shell.quad(V(-3.0, DECK, PZ[0]), V(-3.0, CEIL, PZ[0]), V(-3.0, CEIL, PZ[0] - w), V(-3.0, DECK, PZ[0] - w), V(1, 0, 0), "ShellHall"); corner_guard(shell, -3.0, PZ[0], 1, 1)
    # shop front: steel frame, five panes, a kick plate, a fascia board without a name
    S = Face(V(PX[0], 0, 0), V(1, 0, 0)); u = sorted((SHOP[0] * S.U[2], SHOP[1] * S.U[2])); 
    for i in range(6):
        x = u[0] + 0.03 + (u[1] - u[0] - 0.06) * i / 5; shell.box(S.at(x - 0.03, DECK, -0.12), S.at(x + 0.03, DECK + 2.6, -0.04), "t.steel", "xXzZ")
    shell.box(S.at(u[0], DECK, -0.13), S.at(u[1], DECK + 0.12, -0.05), "t.steel", "xXY"); shell.box(S.at(u[0], DECK + 2.18, -0.11), S.at(u[1], DECK + 2.6, -0.02), "t.dado", "Xy")
    # ---- slab: its sides behind a white fascia, beams under it
    for (x0, x1), (z0, z1) in (((PX[0] - w, PX[1] + w), (-32.6, PZ[1] + w)), ((PX[1] + w, QX[1] + w), (QZ[0] - w, QZ[1] + w))):
        shell.quad(V(x0, SLAB, z0), V(x1, SLAB, z0), V(x1, SLAB, z1), V(x0, SLAB, z1), -UP, "DeckUnder")
    for z in (P1_MID, IS_MID, -24.0, -30.0, 11.8, 16.5):              # girders on the columns
        shell.beam(V(PX[0] - w, SLAB - 0.35, z), V(PX[1] + w if z in (-24.0, -30.0, 11.8, 16.5) else QX[1] + w, SLAB - 0.35, z), 0.5, 0.7, "t.concrete", faces="lrb", ends="ab")
    for x in (PX[0] + 0.2, PX[1] - 0.2):
        shell.beam(V(x, SLAB - 0.25, -32.6), V(x, SLAB - 0.25, PZ[1]), 0.35, 0.5, "t.zinc", faces="lrb")
    # ---- roofs: low pitch, dark, a white parapet band on the long sides so that the front's roofs stay the high ones
    gable_roof(shell, "z", 0.0, 4.75, -32.6, PZ[1] + w, TOP, 22.0, 0.5, (-0.001, -0.001)); gable_roof(shell, "x", (QZ[0] + QZ[1]) / 2, (QZ[1] - QZ[0]) / 2 + w, 0.4, QX[1] + w, TOP, 14.0, 0.5, (-0.001, 0.5))
    E = Face(V(QX[1] + w, 0, (QZ[0] + QZ[1]) / 2), V(1, 0, 0)); h = (QZ[1] - QZ[0]) / 2 + w; wall(shell, E, -h, h, TOP, [(-h, TOP), (0, TOP + h * math.tan(math.radians(14))), (h, TOP)], [(-0.45, 0.45, 12.1, 13.0)], WHITE); window(shell, None, E, (-0.45, 0.45, 12.1, 13.0), 0.1, pic=True)
    # ---- floors: a charcoal strip along the window side (a third), light grey beside it, dark joints every 3.6 m
    fp, fq = floors; jz = [PZ[0]] + [z for z in np.arange(PZ[0] + 3.6, PZ[1] - 1, 3.6)] + [PZ[1]]; g = 0.011; xs = PX[0] + 3.0
    for i, (z0, z1) in enumerate(zip(jz, jz[1:])):
        a, c = z0 + (g if i else 0), z1 - (g if z1 < PZ[1] else 0)
        for x0, x1, m in ((PX[0], xs, "ShellFloorB"), (xs, PX[1], "ShellFloorA")):
            fp.quad(V(x0, DECK, a), V(x0, DECK, c), V(x1, DECK, c), V(x1, DECK, a), UP, m)
        if z1 < PZ[1]:
            inner.quad(V(PX[0], DECK, z1 - g), V(PX[0], DECK, z1 + g), V(PX[1], DECK, z1 + g), V(PX[1], DECK, z1 - g), UP, "t.joint")
    jx = [QX[0], GX1 + 0.4] + [x for x in np.arange(GX1 + 0.4 + 3.6, QX[1] - 1, 3.6)] + [QX[1]]
    for i, (x0, x1) in enumerate(zip(jx, jx[1:])):
        a, c = x0 + (g if i else 0), x1 - (g if x1 < QX[1] else 0); parts = [(QZ[0], QZ[1], "ShellFloorB")] if i == 0 else [(QZ[0], QZ[0] + 3.2, "ShellFloorB"), (QZ[0] + 3.2, QZ[1], "ShellFloorA")]
        for z0, z1, m in parts:
            fq.quad(V(a, DECK, z0), V(a, DECK, z1), V(c, DECK, z1), V(c, DECK, z0), UP, m)
        if x1 < QX[1]:
            inner.quad(V(x1 - g, DECK, QZ[0]), V(x1 - g, DECK, QZ[1]), V(x1 + g, DECK, QZ[1]), V(x1 + g, DECK, QZ[0]), UP, "t.joint")
    # ---- ceilings: strips along the walk, a pale shadow gap along the walls
    b = inner; e = 0.12
    for (x0, x1), (z0, z1), along in (((PX[0], PX[1]), PZ, "z"), ((GX1, QX[1]), QZ, "x")):
        uv = (lambda x, z: (x, z)) if along == "z" else (lambda x, z: (z, x)); q = [(x0 + e, z0 + e), (x0 + e, z1 - e), (x1 - e, z1 - e), (x1 - e, z0 + e)]; b.quad(*[V(x, CEIL, z) for x, z in q], -UP, "ShellStrip", uv=[uv(*p) for p in q])
        o = [(x0, z0), (x0, z1), (x1, z1), (x1, z0)]
        for i in range(4):
            p, r = o[i], o[(i + 1) % 4]; a, c = q[i], q[(i + 1) % 4]; b.quad(V(p[0], CEIL - 0.02, p[1]), V(r[0], CEIL - 0.02, r[1]), V(c[0], CEIL - 0.02, c[1]), V(a[0], CEIL - 0.02, a[1]), -UP, "t.cap"); n = V(-(c[1] - a[1]), 0, c[0] - a[0]); m = V((x0 + x1) / 2 - a[0], 0, (z0 + z1) / 2 - a[1]); b.quad(V(a[0], CEIL - 0.02, a[1]), V(c[0], CEIL - 0.02, c[1]), V(c[0], CEIL, c[1]), V(a[0], CEIL, a[1]), n * np.sign(n @ m), "t.cap")
    # ---- between the halls: office, partitions, booth, the wide cream beam over the gates
    block(b, (GX0, QZ[0]), (GX1, CAB0), "ShellHall", "xXZ", guards=[(GX0, CAB0, -1, 1), (GX1, CAB0, 1, 1)]); block(b, (GX0, CAB1), (GX1, BOOTH0), "ShellHall", "xXz", guards=[(GX0, CAB1, -1, -1), (GX1, CAB1, 1, -1)]); block(b, (GX0, BOOTH1), (GX1, QZ[1]), "ShellHall", "xX")
    bulkhead(b, (GX0 - 0.02, DECK + 2.62, CAB0), (GX1 + 0.02, CEIL, CAB1), "t.ivory")
    for s, x in ((-1, GX0 - 0.02), (1, GX1 + 0.02)):                  # a dark line along the lower edge of the beam, where the lit signs hang
        b.box(V(x, DECK + 2.62, CAB0), V(x + s * 0.012, DECK + 2.70, CAB1), "t.dado", "xXYy")
    for z in np.linspace(CAB0 + 0.6, CAB1 - 0.6, 5):
        downlight(b, (GX0 + GX1) / 2, z, DECK + 2.62)
    t = 0.12; hole = (BOOTH0 + 0.25, BOOTH1 - 0.25, DECK + 1.0, DECK + 2.2)
    for x, n in ((GX0, -1), (GX1, 1)):                               # booth: outer and inner wall faces round the window
        O, I = Face(V(x, 0, 0), V(n, 0, 0)), Face(V(x - n * t, 0, 0), V(-n, 0, 0)); c = lambda F, a, q: tuple(sorted((a * F.U[2], q * F.U[2]))); ho, hi = c(O, *hole[:2]) + hole[2:], c(I, *hole[:2]) + hole[2:]
        wall(b, O, *c(O, BOOTH0, BOOTH1), DECK, CEIL, [ho], "ShellHall"); wall(b, I, *c(I, BOOTH0, BOOTH1), DECK, CEIL, [hi], "ShellHall"); reveal(b, O, ho, 0, -t, "t.steel"); sash(b, O, ho, -0.05, 3, 1, 0.04, "t.steel"); pane(glass, O, ho, -0.06, "Glass", both=True); q = c(O, BOOTH0, BOOTH1); b.quad(O.at(q[0], DECK, 0.012), O.at(q[0], DECK + 0.15, 0.012), O.at(q[1], DECK + 0.15, 0.012), O.at(q[1], DECK, 0.012), O.N, "t.steel")
    b.box(V(GX0 + t, DECK, BOOTH0), V(GX1 - t, CEIL, BOOTH0 + 0.02), "ShellHall", "Z"); b.box(V(GX0 + t, DECK, BOOTH1 - 0.02), V(GX1 - t, CEIL, BOOTH1), "ShellHall", "z"); b.quad(V(GX0 + t, DECK + 2.6, BOOTH0), V(GX0 + t, DECK + 2.6, BOOTH1), V(GX1 - t, DECK + 2.6, BOOTH1), V(GX1 - t, DECK + 2.6, BOOTH0), -UP, "t.soffit")
    # ---- shop annex behind the glass
    ax = PX[0] - w - 3.6; ix = ax + 0.3; z0, z1 = SHOP[0] - 0.3, SHOP[1] + 0.3; x1 = PX[0] - w; shell.box(V(ax, SLAB, SHOP[0] - 0.6), V(x1, TOP - 0.3, SHOP[1] + 0.6), WHITE, "xyzZ"); shell.quad(V(ax - 0.1, TOP - 0.3, SHOP[0] - 0.7), V(x1, TOP - 0.05, SHOP[0] - 0.7), V(x1, TOP - 0.05, SHOP[1] + 0.7), V(ax - 0.1, TOP - 0.3, SHOP[1] + 0.7), UP, "t.roofdark"); shell.box(V(ax - 0.1, TOP - 0.5, SHOP[0] - 0.7), V(ax, TOP - 0.3, SHOP[1] + 0.7), "t.gutter", "xyzZ")
    floors[0].quad(V(ix, DECK, z0), V(ix, DECK, z1), V(x1, DECK, z1), V(x1, DECK, z0), UP, "ShellFloorA"); b.quad(V(ix, DECK + 2.8, z0), V(ix, DECK + 2.8, z1), V(x1, DECK + 2.8, z1), V(x1, DECK + 2.8, z0), -UP, "t.soffit")
    for z, n in ((z0, 1), (z1, -1)):
        b.quad(V(ix, DECK, z), V(ix, DECK + 2.8, z), V(x1, DECK + 2.8, z), V(x1, DECK, z), V(0, 0, n), "ShellHall")


def panels():
    """ConcoursePanels() of StationBuilder.Furniture.cs: (x, z, along x?, burns?)"""
    out = []; z = PZ[0] + 1.2; i = 0
    while z < PZ[1] - 0.8:
        out += [(x, z, False, not (i in (3, 20) if x < 0 else i in (1, 6))) for x in (-2.2, 2.2)]; z += 2.2; i += 1
    return out + [(GX1 + 1.3 + k * 2.25, QZ[0] + (QZ[1] - QZ[0]) * (row + 0.5) / 4, True, not (row == 0 and k == 1 or row == 3 and k == 4)) for row in range(4) for k in range(6)]


def downlights(b):
    """Two small round lamps for every light panel of before: four rows in the passage, eight in the paid hall. The area lights stay where they were."""
    for x, z, along, on in panels():
        for s in (-1, 1):
            downlight(b, x + (0 if along else s * 1.05), z + (s * 1.18 if along else 0), CEIL, on)


# ------------------------------------------------------------------------------------------------ the front to the plaza
MAIN = dict(x=(-7.3, 7.3), z=(-47.85, -32.6), eave=13.5, pitch=27.5)
PENT = dict(wall=5.25, eave=4.42, out=1.25)


def small_window(b, F, u, v, w=1.0, h=0.8, grille=True, lit=None):
    x = (u - w / 2, u + w / 2, v, v + h); window(b, None, F, x, 0.10, lit=lit, pic=True)
    if grille:
        for i in range(1, 8):
            q = x[0] + w * i / 8; b.quad(F.at(q - 0.009, v + 0.02, -0.03), F.at(q - 0.009, v + h - 0.02, -0.03), F.at(q + 0.009, v + h - 0.02, -0.03), F.at(q + 0.009, v + 0.02, -0.03), F.N, "t.steel")
    return x


def front(b, back, glass, sign):
    F = Face(V(0, 0, FRONT), V(0, 0, -1)); base = 1.2; ub = F.U[0]; assert ub > 0                 # u = x on the front
    L0, L1, T1, M0, M1 = -38.8, -26.8, -7.3, MAIN["x"][0], MAIN["x"][1]
    # ---- ground floor: one wall from the far left to the main gable's right corner; the base stands 15 mm proud on a pale kerb
    mouth = (-3.0, 4.55, PLAZA, 3.40); kd = (-14.45, -12.55, PLAZA, 2.12); steel_door = (-29.2, -28.3, PLAZA, 2.1); second = (-23.6, -20.8, PLAZA, 2.5)
    wins = [(-33.4, 1.75), (-31.6, 1.75), (-25.6, 1.75), (-15.45, 1.35), (-11.45, 1.35), (-9.85, 1.35)]; holes = [mouth, kd, steel_door, second] + [(u - 0.5, u + 0.5, v, v + 0.8) for u, v in wins]
    wall(b, F, L0, M1, base, PENT["wall"] + 0.1, holes, WHITE)
    opens = sorted([mouth, kd, steel_door, second]); u = L0
    for h in opens + [(M1, M1)]:
        if h[0] > u:
            b.quad(F.at(u, 0.10, 0.015), F.at(u, base, 0.015), F.at(h[0], base, 0.015), F.at(h[0], 0.10, 0.015), F.N, "ShellBase"); b.quad(F.at(u, base, 0.015), F.at(h[0], base, 0.015), F.at(h[0], base, 0), F.at(u, base, 0), UP, "t.cap"); b.quad(F.at(u, 0.0, 0.05), F.at(u, 0.10, 0.05), F.at(h[0], 0.10, 0.05), F.at(h[0], 0.0, 0.05), F.N, "t.concrete"); b.quad(F.at(u, 0.10, 0.05), F.at(h[0], 0.10, 0.05), F.at(h[0], 0.10, 0.015), F.at(u, 0.10, 0.015), UP, "t.concrete")
        u = h[1]
    for i, (x, v) in enumerate(wins):
        small_window(b, F, x, v, lit="office" if i in (2, 3) else None)
    # steel door, the open side passage (a dark lobby with a lamp), the police box
    reveal(b, F, steel_door, 0, -0.08, "t.steel", "lrt"); pane(b, F, steel_door, -0.08, "t.steel"); b.box(F.at(-28.45, 0.95, -0.08), F.at(-28.40, 1.1, -0.02), "t.black", "xXzyY")
    reveal(b, F, second, 0, -2.2, "ShellBase", "lr"); reveal(b, F, second, 0, -2.2, "t.soffit", "t"); pane(b, F, second, -2.2, "t.cap"); b.quad(F.at(second[0], 0.004, 0), F.at(second[1], 0.004, 0), F.at(second[1], 0.004, -2.2), F.at(second[0], 0.004, -2.2), UP, "t.concrete"); b.disc(F.at(-22.2, 2.49, -1.1), 0.09, -UP, lit_uv("down"))
    reveal(b, F, kd, 0, -0.14, "t.black", "lrt"); sash(b, F, kd, -0.10, 2, 1, 0.07, "t.black", 0.03); room = (kd[0] - 0.5, kd[1] + 0.5, 0.0, 2.35); pane(b, F, room, -1.8, "ShellLit", lit_uv("office")); pane(glass, F, kd, -0.13, "Glass")
    letters(b, "交番", F, -12.0, 2.55, 0.42, 0.0, "t.red", None, gap=0.03, tol=0.045)
    # ---- mouth of the stair: steel frame, the beam with the eave lamp, the sloped ceiling behind it
    reveal(b, F, mouth, 0, -0.35, "t.dado", "lrt"); fr = 0.09
    for h in ((mouth[0] - fr, mouth[0], 0, 3.40 + fr), (mouth[1], mouth[1] + fr, 0, 3.40 + fr), (mouth[0], mouth[1], 3.40, 3.40 + fr)):
        b.box(F.at(h[0], h[2], 0), F.at(h[1], h[3], 0.03), "t.dado", "xXzyY")
    b.beam(F.at(0, 3.49, 0.0), F.at(0, 3.49, 0.18), 0.05, 0.05, "t.steel")
    # ---- pent roof along the whole ground floor, its return at the right corner
    lean_roof(b, F, L0 - 0.45, M1 + 0.45, PENT["wall"], PENT["eave"], PENT["out"], ends="lr")
    for x in np.arange(L0, M1, 1.2):                                 # snow guards over the gutter
        b.quad(F.at(x - 0.05, PENT["eave"] + 0.17, PENT["out"] - 0.25), F.at(x - 0.05, PENT["eave"] + 0.26, PENT["out"] - 0.25), F.at(x + 0.05, PENT["eave"] + 0.26, PENT["out"] - 0.25), F.at(x + 0.05, PENT["eave"] + 0.17, PENT["out"] - 0.25), F.N, "t.roofdark")
    # ---- low wing (far left): three square windows under the eaves, ridge 9.1
    z0, z1 = FRONT, -37.0; d = z1 - z0; wl = [(x - 0.9, x + 0.9, 5.62, 6.92) for x in (-36.8, -32.8, -28.8)]; wall(b, F, L0, L1, PENT["wall"], 7.3, wl, WHITE)
    for i, h in enumerate(wl):
        window(b, None, F, h, 0.12, lit="office" if i == 1 else None, pic=True)
    gable_roof(b, "x", (z0 + z1) / 2, d / 2, L0, L1 + 0.3, 7.3, 20.0, 0.5, (0.6, -0.001)); G = Face(V(L0, 0, (z0 + z1) / 2), V(-1, 0, 0)); wall(back, G, -d / 2, d / 2, GROUND, [(-d / 2, 7.3), (0, 7.3 + d / 2 * math.tan(math.radians(20))), (d / 2, 7.3)], [(-0.9, 0.9, 5.2, 6.5)], WHITE); window(back, None, G, (-0.9, 0.9, 5.2, 6.5), 0.12, pic=True); back.quad(G.at(-d / 2, GROUND, 0.015), G.at(-d / 2, base, 0.015), G.at(d / 2, base, 0.015), G.at(d / 2, GROUND, 0.015), G.N, "ShellBase")
    # ---- tall wing: six upright windows, a ledge with a gutter where the low wing's eaves run on, ridge 13
    z1 = -35.6; d = z1 - z0; n = 6; step = (T1 - L1) / n; wt = [(L1 + step * (i + 0.5) - 0.65, L1 + step * (i + 0.5) + 0.65, 7.95, 10.55) for i in range(n)]; wall(b, F, L1, T1, PENT["wall"], 11.1, wt, WHITE)
    for i, h in enumerate(wt):
        window(b, None, F, h, 0.12, lit="hall" if i in (0, 4, 5) else None, pic=True)
    lean_roof(b, F, L1 + 0.02, T1, 7.55, 7.32, 0.38, thick=0.08, ends="l")
    gable_roof(b, "x", (z0 + z1) / 2, d / 2, L1, T1 + 0.2, 11.1, 18.6, 0.6, (0.75, -0.001)); G = Face(V(L1, 0, (z0 + z1) / 2), V(-1, 0, 0)); wall(b, G, -d / 2, d / 2, 7.0, [(-d / 2, 11.1), (0, 11.1 + d / 2 * math.tan(math.radians(18.6))), (d / 2, 11.1)], [], WHITE)
    # ---- main gable: stands 0.85 m out over the ground floor; three tall windows, wide / narrow / wide, and the small square one
    m0, m1 = MAIN["z"]; hw = M1; t = math.tan(math.radians(MAIN["pitch"])); A = Face(V(0, 0, m0), V(0, 0, -1)); tall = [(-4.55, -1.6, 6.75, 12.75), (-0.85, 0.85, 6.75, 12.75), (1.6, 4.55, 6.75, 12.75)]; sq = (-0.45, 0.45, 14.15, 15.05); wall(b, A, -hw, hw, PENT["wall"] + 0.02, [(-hw, MAIN["eave"]), (0, MAIN["eave"] + hw * t), (hw, MAIN["eave"])], tall + [sq], WHITE)
    b.quad(A.at(-hw, PENT["wall"] + 0.02, 0), A.at(hw, PENT["wall"] + 0.02, 0), A.at(hw, PENT["wall"] + 0.02, -0.85), A.at(-hw, PENT["wall"] + 0.02, -0.85), -UP, "t.soffit")
    for h, nx in zip(tall, (4, 2, 4)):
        window(b, glass, A, h, 0.14, nx, 3, lit="stairroom", frame=0.07, deep=0.06, bars=0.055, room=1.8)
    window(b, None, A, sq, 0.14, pic=True)
    gable_roof(b, "z", 0.0, hw, m0, m1, MAIN["eave"], MAIN["pitch"], 0.65, (0.9, 0.5))
    for x, s in ((M0, -1), (M1, 1)):
        G = Face(V(x, 0, 0), V(s, 0, 0)); u = lambda z: z * G.U[2]; r = sorted((u(m0), u(m1))); up = sorted((u(m0), u(FRONT))); (wall(b, G, *sorted((u(FRONT), u(m1))), PENT["wall"] if s > 0 else 9.5, MAIN["eave"], [], WHITE), wall(b, G, *up, PENT["wall"] + 0.02, MAIN["eave"], [], WHITE))
        if s > 0:                                                    # the open right side: down to the ground, with the slanted window that follows the stair
            w = sorted((u(FRONT), u(m1))); wall(b, G, *w, base, PENT["wall"], [], WHITE); b.quad(G.at(w[0], PLAZA, 0.015), G.at(w[0], base, 0.015), G.at(w[1], base, 0.015), G.at(w[1], PLAZA, 0.015), G.N, "ShellBase"); b.quad(G.at(w[0], base, 0.015), G.at(w[1], base, 0.015), G.at(w[1], base, 0), G.at(w[0], base, 0), UP, "t.cap")
            sloped_window(b, G, [(u(-45.6), 0.7), (u(-38.6), 4.2)], 1.25, 2.25, "ShellLit", lit_uv("stairroom"), posts=5, out=0.03)
    B = Face(V(0, 0, m1), V(0, 0, 1)); wall(back, B, -hw, hw, GROUND, [(-hw, MAIN["eave"]), (0, MAIN["eave"] + hw * t), (hw, MAIN["eave"])], [(-4.75, 4.75, SLAB, TOP + 1.9)], WHITE); back.quad(B.at(-hw, GROUND, 0.015), B.at(-hw, base, 0.015), B.at(hw, base, 0.015), B.at(hw, GROUND, 0.015), B.N, "ShellBase")
    # ---- right of the gable, behind the bicycle park: a taller part with three windows, then a low wing
    zr, zb = -37.3, -27.6; R = Face(V(0, 0, zr), V(0, 0, -1)); d = zb - zr; c = (zr + zb) / 2; X1, X2 = 18.3, 31.5; wr = [(x - 0.65, x + 0.65, 8.35, 10.0) for x in (9.6, 12.8, 16.0)]; wall(b, R, M1, X1, 7.2, 10.6, wr, WHITE)
    for i, h in enumerate(wr):
        window(b, None, R, h, 0.12, lit="office" if i == 1 else None, pic=True)
    gable_roof(b, "x", c, d / 2, M1 - 0.1, X1, 10.6, 20.0, 0.55, (-0.001, 0.65)); G = Face(V(X1, 0, c), V(1, 0, 0)); wall(b, G, -d / 2, d / 2, 6.4, [(-d / 2, 10.6), (0, 10.6 + d / 2 * math.tan(math.radians(20))), (d / 2, 10.6)], [], WHITE)
    lw = [(28.0, 29.6, 4.9, 6.1)]; wall(b, R, 26.0, X2, base, 6.6, lw, WHITE); wall(b, R, X1, 26.0, 5.6, 6.6, [], WHITE); window(b, None, R, lw[0], 0.12, pic=True); b.quad(R.at(26, GROUND, 0.015), R.at(26, base, 0.015), R.at(X2, base, 0.015), R.at(X2, GROUND, 0.015), R.N, "ShellBase"); lean_roof(b, R, 27.6, X2 + 0.4, 4.35, 3.75, 0.95, ends="lr")
    gable_roof(b, "x", c, d / 2, X1 - 0.1, X2, 6.6, 20.0, 0.5, (-0.001, 0.6)); G = Face(V(X2, 0, c), V(1, 0, 0)); wall(back, G, -d / 2, d / 2, GROUND, [(-d / 2, 6.6), (0, 6.6 + d / 2 * math.tan(math.radians(20))), (d / 2, 6.6)], [(-0.8, 0.8, 4.4, 5.7)], WHITE); window(back, None, G, (-0.8, 0.8, 4.4, 5.7), 0.12, pic=True); back.quad(G.at(-d / 2, GROUND, 0.015), G.at(-d / 2, base, 0.015), G.at(d / 2, base, 0.015), G.at(d / 2, GROUND, 0.015), G.N, "ShellBase")
    # ---- the backs, seen from the platforms and the bridge
    for (a, c1), z, top, ws in (((L0, L1), -37.0, 7.3, [(-35.6, -34.0, 4.6, 5.9), (-30.6, -29.0, 4.6, 5.9)]), ((L1, M0), -35.6, 11.1, [(x - 0.65, x + 0.65, 7.95, 10.15) for x in (-24.4, -19.5, -14.6, -9.7)]), ((M1, X1), zb, 10.6, [(9.0, 10.3, 7.9, 9.9), (15.2, 16.5, 7.9, 9.9)]), ((X1, X2), zb, 6.6, [(21.0, 22.6, 4.4, 5.7), (27.0, 28.6, 4.4, 5.7)])):
        B = Face(V(0, 0, z), V(0, 0, 1)); hs = [(-h[1], -h[0], h[2], h[3]) for h in ws]; wall(back, B, -c1, -a, base, top, hs, WHITE); back.quad(B.at(-c1, GROUND, 0.0), B.at(-c1, base, 0.0), B.at(-a, base, 0.0), B.at(-a, GROUND, 0.0), B.N, "ShellBase")
        for i, h in enumerate(hs):
            window(back, None, B, h, 0.12, lit="office" if i % 3 == 1 else None, pic=True)
    # ---- rain pipes: from the gutters, bent over the ledge and the pent roof, white, clipped
    zf = FRONT - 0.075; ze = FRONT - PENT["out"] - 0.07; g = lambda y: PENT["wall"] - (PENT["wall"] - PENT["eave"]) * y / PENT["out"]
    downpipe(b, [V(-7.62, 10.92, FRONT - 0.66), V(-7.62, 10.62, FRONT - 0.45), V(-7.62, 10.40, zf), V(-7.62, 7.75, zf), V(-7.62, 7.62, FRONT - 0.42), V(-7.62, 7.30, FRONT - 0.50), V(-7.62, 7.05, zf), V(-7.62, 5.45, zf), V(-7.62, 5.30, FRONT - 0.18)])
    downpipe(b, [V(-26.45, 10.92, FRONT - 0.66), V(-26.45, 10.62, FRONT - 0.45), V(-26.45, 10.40, zf), V(-26.45, 7.75, zf), V(-26.45, 7.58, FRONT - 0.25)])
    downpipe(b, [V(M1 + 0.075, 13.35, m0 + 1.4), V(M1 + 0.075, 5.4, m0 + 1.4), V(M1 + 0.075, 5.2, m0 + 1.55), V(M1 + 0.075, 0.1, m0 + 1.55)])
    for x in (-38.4, -26.45, -17.2, -7.62, 5.35):                     # under the pent roof: elbow from the gutter back to the wall, then down
        downpipe(b, [V(x, PENT["eave"] - 0.12, ze), V(x, PENT["eave"] - 0.28, ze + 0.12), V(x, PENT["eave"] - 0.42, FRONT - 0.30), V(x, PENT["eave"] - 0.62, zf), V(x, 0.12, zf)])
    # ---- the name: lit cut letters on stand-offs over the mouth, on a slim rail
    letters(sign, "岩槻駅", A, 0.0, 5.56, 0.74, 0.05, "ShellLit", "t.steel", gap=0.05, tol=0.034, uv=tuple((lit_uv("letters")[i] + lit_uv("letters")[i + 2]) / 2 for i in (0, 1))); b.box(A.at(-1.35, 5.50, 0.0), A.at(1.35, 5.535, 0.08), "t.steel", "xXyYz")


# ------------------------------------------------------------------------------------------------ the west side
def west(b, back):
    """Gable over the west stair, a wing and a low wing behind the tracks: seen from the platforms and from the foot of the stair."""
    z0, z1 = 18.0 + WALL_T, 33.3; hw = 5.35; eave, pitch = 13.2, 30.0; t = math.tan(math.radians(pitch)); F = Face(V(0, 0, z1), V(0, 0, 1)); mouth = (-3.0, 3.0, PLAZA - 0.02, 3.40); base = 1.2; tall = [(-3.4, -1.3, 6.6, 12.4), (-0.6, 0.6, 6.6, 12.4), (1.3, 3.4, 6.6, 12.4)]; sq = (-0.4, 0.4, 13.9, 14.7)
    wall(b, F, -hw, hw, base, [(-hw, eave), (0, eave + hw * t), (hw, eave)], [mouth, sq] + tall, WHITE)
    for h in tall:
        window(b, None, F, h, 0.14, 3 if h[1] - h[0] > 1.5 else 2, 3, lit="stairroom", frame=0.07, bars=0.055)
    window(b, None, F, sq, 0.12, pic=True)
    for a, c in ((-hw, mouth[0]), (mouth[1], hw)):
        b.quad(F.at(a, GROUND, 0.015), F.at(a, base, 0.015), F.at(c, base, 0.015), F.at(c, GROUND, 0.015), F.N, "ShellBase"); b.quad(F.at(a, base, 0.015), F.at(c, base, 0.015), F.at(c, base, 0), F.at(a, base, 0), UP, "t.cap")
    reveal(b, F, mouth, 0, -0.32, "t.dado", "lrt"); lean_roof(b, F, -hw - 0.4, hw + 0.4, 5.25, 4.45, 1.2)
    gable_roof(b, "z", 0.0, hw, z0, z1, eave, pitch, 0.6, (0.5, 0.8)); B = Face(V(0, 0, z0), V(0, 0, -1)); wall(back, B, -hw, hw, GROUND, [(-hw, eave), (0, eave + hw * t), (hw, eave)], [(-4.75, 4.75, SLAB, TOP + 1.9)], WHITE)
    for x, s in ((-hw, -1), (hw, 1)):
        G = Face(V(x, 0, 0), V(s, 0, 0)); u = lambda z: z * G.U[2]; r = sorted((u(z0), u(z1))); hs = [] if s > 0 else [tuple(sorted((u(z - 0.65), u(z + 0.65)))) + (8.0, 10.6) for z in (22.0, 26.0, 30.0)]; wall(back, G, *r, base, eave, hs, WHITE); back.quad(G.at(r[0], GROUND, 0.0), G.at(r[0], base, 0.0), G.at(r[1], base, 0.0), G.at(r[1], GROUND, 0.0), G.N, "ShellBase")
        for h in hs:
            window(back, None, G, h, 0.12, pic=True)
    # wing and low wing to the east
    za, zb = 21.5, 33.0; c, d = (za + zb) / 2, zb - za
    for x0, x1, eave, pt, ws in ((hw, 16.4, 10.6, 21.0, [(7.6, 8.9, 7.7, 10.0), (10.3, 11.6, 7.7, 10.0), (13.0, 14.3, 7.7, 10.0)]), (16.4, 34.0, 6.6, 20.0, [(18.4, 20.0, 4.4, 5.7), (22.4, 24.0, 4.4, 5.7), (26.4, 28.0, 4.4, 5.7), (30.4, 32.0, 4.4, 5.7)])):
        for z, n, m in ((za, -1, back), (zb, 1, b)):
            G = Face(V(0, 0, z), V(0, 0, n)); s = G.U[0]; hs = [tuple(sorted((s * h[0], s * h[1]))) + h[2:] for h in ws]; wall(m, G, *sorted((s * x0, s * x1)), base, eave, hs, WHITE); r = sorted((s * x0, s * x1)); m.quad(G.at(r[0], GROUND, 0), G.at(r[0], base, 0), G.at(r[1], base, 0), G.at(r[1], GROUND, 0), G.N, "ShellBase")
            for i, h in enumerate(hs):
                window(m, None, G, h, 0.12, lit="office" if i == 1 else None, pic=True)
        gable_roof(back, "x", c, d / 2, x0 - 0.1, x1, eave, pt, 0.5, (-0.001, 0.6)); G = Face(V(x1, 0, c), V(1, 0, 0)); wall(back, G, -d / 2, d / 2, GROUND if x1 > 20 else 6.0, [(-d / 2, eave), (0, eave + d / 2 * math.tan(math.radians(pt))), (d / 2, eave)], [], WHITE)


def under_bridge(b):
    """Ground floor between the front and the platform: the low block at the fence (x -12..12, z -19..-15.6) and the columns of the bridge."""
    for z, n in ((-19.0, -1), (-15.6, 1)):
        F = Face(V(0, 0, z), V(0, 0, n)); hs = [(x, x + 1.4, 2.0, 3.0) for x in (-10.2, -6.2, 4.8, 8.8)]; wall(b, F, -12, 12, 1.2, 4.6, hs, WHITE); b.quad(F.at(-12, GROUND, 0.012), F.at(-12, 1.2, 0.012), F.at(12, 1.2, 0.012), F.at(12, GROUND, 0.012), F.N, "ShellBase"); b.quad(F.at(-12, 1.2, 0.012), F.at(12, 1.2, 0.012), F.at(12, 1.2, 0), F.at(-12, 1.2, 0), UP, "t.cap")
        for i, h in enumerate(hs):
            window(b, None, F, h, 0.1, lit="office" if i == 2 and n > 0 else None, pic=True)
    for x, n in ((-12.0, -1), (12.0, 1)):
        F = Face(V(x, 0, -17.3), V(n, 0, 0)); wall(b, F, -1.7, 1.7, GROUND, 4.6, [], WHITE)
    b.quad(V(-12.4, 4.62, -19.4), V(-12.4, 4.62, -15.2), V(12.4, 4.62, -15.2), V(12.4, 4.62, -19.4), UP, "t.zinc")
    for lo, hi, f in ((V(-12.4, 4.42, -19.4), V(12.4, 4.62, -19.36), "z"), (V(-12.4, 4.42, -15.24), V(12.4, 4.62, -15.2), "Z"), (V(-12.4, 4.42, -19.4), V(-12.36, 4.62, -15.2), "x"), (V(12.36, 4.42, -19.4), V(12.4, 4.62, -15.2), "X")):
        b.box(lo, hi, "t.roofdark", f)
    b.quad(V(-12.4, 4.42, -19.4), V(-12.4, 4.42, -15.2), V(12.4, 4.42, -15.2), V(12.4, 4.42, -19.4), -UP, "t.soffit")
    for z in (-30.0, -24.0, 11.8, 16.5):
        y = PLAZA if z < -16 else (-0.40 if z < 13 else GROUND)
        for x in (-3.8, 3.8):
            b.box(V(x - 0.35, y, z - 0.35), V(x + 0.35, SLAB, z + 0.35), "t.concrete", "xXzZ")


# ------------------------------------------------------------------------------------------------ platforms
def deck_columns(b):
    """The six columns that carry the paid hall stand on the platforms: the platform columns' picture on 0.6 m."""
    for x in (-3.5, 7.5, 17.5):
        for z in (P1_MID, IS_MID):
            column(b, x, z, PTOP, SLAB - 0.7, "columnI", 0.3, block=False, head=False)


def in_stair(x, m):
    return STAIR_X - m < x < STAIR_X + STAIR_RUN + m


def canopies(p1, island):
    for b, z0, z1, mid, sz, seed in ((p1, *P1, P1_MID, STAIR_P1, 1), (island, *ISLAND, IS_MID, STAIR_IS, 2)):
        cols = [x for x in np.arange(-47.5, CANOPY_X[1] + 1e-3, 10.0) if not in_stair(x, 1.5)]; beams = [x for x in np.arange(CANOPY_X[0] + 2.5, CANOPY_X[1], 5.0) if not in_stair(x, 0.4)]
        platform_roof(b, *CANOPY_X, z0, z1, mid, [(STAIR_X, STAIR_X + STAIR_RUN, sz[0] - 0.25, sz[1] + 0.25)], cols, beams, 0.10, "columnI", pipes=(1, 3, 5, 6))


# ------------------------------------------------------------------------------------------------ all of it
def build():
    B = {n: Batch(n) for n in ("DeckShell", "DeckInterior", "DeckGlass", "Floor_Passage", "Floor_Paid", "StationFront", "Sign_front_iwatsuki", "Stair_East", "Stair_West", "Stair_P1", "Stair_Island", "Canopy_P1", "Canopy_Island", "DeckColumns")}
    bridge(B["DeckShell"], B["DeckInterior"], B["DeckGlass"], (B["Floor_Passage"], B["Floor_Paid"])); downlights(B["DeckInterior"]); under_bridge(B["DeckShell"])
    front(B["StationFront"], B["DeckShell"], B["DeckGlass"], B["Sign_front_iwatsuki"]); west(B["DeckShell"], B["DeckShell"]); B["DeckShell"].give(B["DeckInterior"], "ShellHall")      # what nobody sees from the plaza needs no renderer of its own
    B["DeckInterior"].give(B["DeckShell"], "ShellLit"); B["DeckInterior"].give(B["DeckShell"], "ShellTrim")                      # one draw call less each: the shell has them anyway
    for m in ("ShellBase", "ShellLit", "ShellRoof"):
        B["StationFront"].give(B["DeckShell"], m)                                                                               # the white walls keep an object, and lightmap, of their own
    B["Floor_Passage"].give(B["Floor_Paid"], "ShellFloorA"); B["Floor_Paid"].give(B["Floor_Passage"], "ShellFloorB")            # light grey in one object, charcoal in the other: two draw calls as before
    for nm, (zt, zb), e1 in (("Stair_East", EAST, 4.55), ("Stair_West", WEST, 3.0)):
        S = street_stair(B[nm], zt, zb, -3.0, 3.0, -3.0, e1, DECK - PLAZA, 1.8, "ShellHall", "ShellStrip", low=3.4 if nm == "Stair_East" else 3.4, glow_rows=2)
        if nm == "Stair_East":                                       # parapet between the steps and the escalator, a steel cap on it
            for x, n in ((3.0, -1), (3.2, 1)):
                F = Face(V(x, 0, 0), V(n, 0, 0)); u = lambda z: z * F.U[2]; ln = [(u(zt - a), y) for a, y in S.line()]; wall_between(B[nm], F, sorted((p, y - 0.5) for p, y in ln), sorted((p, y + 1.0) for p, y in ln), "t.ivory")
            L = S.line()
            for (a0, y0), (a1, y1) in zip(L, L[1:]):
                B[nm].quad(V(2.98, y0 + 1.0, zt - a0), V(3.22, y0 + 1.0, zt - a0), V(3.22, y1 + 1.0, zt - a1), V(2.98, y1 + 1.0, zt - a1), UP, "t.steel")
                for x, n in ((2.98, -1), (3.22, 1)):
                    B[nm].quad(V(x, y0 + 0.96, zt - a0), V(x, y0 + 1.0, zt - a0), V(x, y1 + 1.0, zt - a1), V(x, y1 + 0.96, zt - a1), V(n, 0, 0), "t.steel")
            slope_dado(B[nm], S, (3.0 - 0.0) * np.cross(UP, S.d)[0], -1 if np.cross(UP, S.d)[0] > 0 else 1, h=0.98)
        B[nm].box(V(-3.0, GROUND, zt - 0.2 if zb < zt else zt), V(3.0, SLAB, zt if zb < zt else zt + 0.2), "t.concrete", "Z" if zb < zt else "z")
    for nm, sz in (("Stair_P1", STAIR_P1), ("Stair_Island", STAIR_IS)):
        platform_stair(B[nm], STAIR_X, STAIR_RUN, *sz, STAIR_T, DECK - PTOP, 1.6, WHITE, "ShellHall", "t.dado")
    canopies(B["Canopy_P1"], B["Canopy_Island"]); deck_columns(B["DeckColumns"])
    K.settle(list(B.values()))                                      # no two faces in one plane
    return list(B.values())


def main():
    P = argparse.ArgumentParser(description=__doc__.split("\n")[0]); P.add_argument("--check", action="store_true", help="numbers only, no file"); A = P.parse_args(); B = build(); K.report(B)
    if not A.check:
        print(K.export(os.path.join(K.REPO, K.FBX_DIR, "Shell_Iwatsuki.fbx"), B)); print(K.write_materials())


if __name__ == "__main__":
    main()
