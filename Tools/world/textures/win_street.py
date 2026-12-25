"""win_street.py - what the windows of the town mirror: the other side of a street, 40 m of it, built from simple solids and rendered with Blender's Cycles. Bldg_WinStreet_Color.png, 2048 x 1024:
upper half by day (alpha: 0 = sky), lower half only the light of its windows and porch lamps, for dusk and night. IwWindowRooms.cginc (FacingRow) looks it up where the mirrored ray meets it.

    /home/user/bpyvenv/bin/python Tools/world/textures/win_street.py [--draft] [--out=<folder>]            (needs the python that has bpy, three to nine minutes, --draft: one)

40 m wide and 10 m high (the street lies 0.4 m over the lower edge), both ends fit together. Ordinary houses of 1975 to 2015, a parking place, a pole: no signs, no writing, nobody. All own work."""
import math
import os
import sys

import numpy as np

from win_rooms import Stage

W, H, FOOT, PX, PY = 40.0, 10.0, 0.4, 2048, 512
SILVER, BRONZE, BLACK, WHITE = (0.66, 0.67, 0.65), (0.28, 0.24, 0.19), (0.12, 0.12, 0.13), (0.86, 0.86, 0.84)
LIT = []                                                       # (material, light) of what burns at night


def poly(s, v, f, m):
    me = s.bpy.data.meshes.new("p"); me.from_pydata([(x, z, y) for x, y, z in v], [], f); me.update(); o = s.bpy.data.objects.new("p", me); s.scene.collection.objects.link(o); o.data.materials.append(m); return o


def pane(s, x0, x1, y0, y1, z, cloth, light):
    """Glass with a curtain behind it: one material per pane, so that its lamp can be lit in the second picture."""
    s.panes = getattr(s, "panes", 0) + 1; m = s.mat(tuple(q + 0.0001 * s.panes for q in cloth), 0.35); s.box(x0, x1, y0, y1, z, z + 0.01, m, 0)
    if light:
        LIT.append((m, light))


def win(s, x, y, w, h, z, frame=BRONZE, cloth=((0.60, 0.58, 0.54), (0.16, 0.18, 0.21)), light=None, sill=True, box=False, grille=False):
    """Two sashes, middle at x, lower edge y, in a wall whose face is at z."""
    f = s.mat(frame, 0.4); s.box(x - w / 2 - 0.05, x + w / 2 + 0.05, y - 0.05, y + h + 0.05, z - 0.04, z + 0.02, f, 0.004); s.box(x - w / 2, x + w / 2, y, y + h, z - 0.045, z - 0.038, s.mat((0.06, 0.06, 0.07), 0.3), 0); n = 1 if w < 0.7 else 2
    for i in range(n):
        a, b = x - w / 2 + w * i / n + 0.02, x - w / 2 + w * (i + 1) / n - 0.02; pane(s, a, b, y + 0.03, y + h - 0.03, z - 0.056, cloth[i % 2], light)
    if n == 2:
        s.box(x - 0.025, x + 0.025, y, y + h, z - 0.07, z - 0.04, f, 0)
    if sill:
        s.box(x - w / 2 - 0.08, x + w / 2 + 0.08, y - 0.09, y - 0.05, z - 0.09, z, f, 0.003)
    if box:
        s.box(x - w / 2 - 0.10, x + w / 2 + 0.10, y + h + 0.05, y + h + 0.29, z - 0.15, z, s.mat(tuple(min(1, q * 1.1) for q in frame), 0.4), 0.02)
    if grille:
        [s.box(x - w / 2 + 0.05 + i * 0.1, x - w / 2 + 0.068 + i * 0.1, y - 0.03, y + h + 0.03, z - 0.12, z - 0.10, f, 0) for i in range(int(w / 0.1))]


def slab(s, x0, x1, y0, y1, z, c, k="spots", g=0.10):
    s.box(x0, x1, y0, y1, z, z + 6.0, s.mat(c, 0.85, k, g, scale=0.35), 0.0)


def siding(s, x0, x1, y0, y1, z, c, step=0.23):
    slab(s, x0, x1, y0, y1, z, c); m = s.mat([q * 0.72 for q in c], 0.8)
    for i in range(1, int((y1 - y0) / step)):
        s.box(x0, x1, y0 + i * step - 0.008, y0 + i * step + 0.008, z - 0.004, z, m, 0)


def eaves(s, x0, x1, y, rise, z, c, over=0.65, hip=2.2, rows=True):
    """Roof whose eave runs along the street: slope, ridge, gutter, white-grey soffit."""
    a, b, d = x0 - over, x1 + over, 4.0; m = s.mat(c, 0.5, "spots", 0.10, scale=0.5); poly(s, [(a, y, z - over), (b, y, z - over), (b - hip, y + rise, z + d), (a + hip, y + rise, z + d)], [(0, 1, 2, 3)], m); poly(s, [(a, y, z - over), (a + hip, y + rise, z + d), (a, y, z + 2 * d)], [(0, 1, 2)], m); poly(s, [(b, y, z - over), (b, y, z + 2 * d), (b - hip, y + rise, z + d)], [(0, 1, 2)], m)
    s.box(a, b, y - 0.10, y - 0.06, z - over + 0.02, z + 0.2, s.mat((0.74, 0.72, 0.68), 0.8), 0); s.box(a, b, y - 0.16, y + 0.02, z - over - 0.10, z - over + 0.02, s.mat([q * 0.8 for q in c], 0.4), 0.02); s.box(a + hip - 0.1, b - hip + 0.1, y + rise - 0.05, y + rise + 0.16, z + d - 0.12, z + d + 0.12, m, 0.04)
    if rows:
        k = s.mat([q * 0.62 for q in c], 0.6); n = 9; [poly(s, [(a + hip * t, y + rise * t + 0.012, z - over + (over + d) * t - 0.01), (b - hip * t, y + rise * t + 0.012, z - over + (over + d) * t - 0.01), (b - hip * t, y + rise * t + 0.055, z - over + (over + d) * t - 0.01), (a + hip * t, y + rise * t + 0.055, z - over + (over + d) * t - 0.01)], [(0, 1, 2, 3)], k) for t in [(i + 1) / (n + 1) for i in range(n)]]


def gable(s, x0, x1, y, rise, z, wall, c, over=0.45):
    m = (x0 + x1) / 2; poly(s, [(x0, y, z), (x1, y, z), (m, y + rise, z)], [(0, 1, 2)], s.mat(wall, 0.85)); t = 0.17; k = rise / ((x1 - x0) / 2); r = s.mat(c, 0.5)
    for q in (-1, 1):
        e = m + q * ((x1 - x0) / 2 + over); ye = y - over * k; v = [(m, y + rise, z - over), (e, ye, z - over), (e, ye + t, z - over), (m, y + rise + t, z - over), (m, y + rise, z + 7), (e, ye, z + 7), (e, ye + t, z + 7), (m, y + rise + t, z + 7)]; poly(s, v, [(0, 1, 2, 3), (0, 4, 5, 1), (3, 2, 6, 7), (1, 5, 6, 2)], r)


def balcony(s, x0, x1, y, z, c, bars=True):
    m = s.mat(c, 0.4); s.box(x0, x1, y - 0.14, y, z - 0.95, z, s.mat((0.72, 0.70, 0.66), 0.8), 0.01); s.box(x0, x1, y + 1.02, y + 1.08, z - 0.95, z - 0.89, m, 0.005); s.box(x0, x1, y + 0.08, y + 0.12, z - 0.94, z - 0.90, m, 0.005)
    if bars:
        [s.box(x0 + i * 0.11, x0 + i * 0.11 + 0.022, y + 0.1, y + 1.04, z - 0.935, z - 0.91, m, 0) for i in range(int((x1 - x0) / 0.11) + 1)]
    else:
        s.box(x0, x1, y + 0.1, y + 0.95, z - 0.95, z - 0.91, m, 0.005)
    r = s.rng
    if bars:                                                   # washing
        x = x0 + 0.4
        while x < x1 - 0.7:
            w = r.uniform(0.35, 0.65); s.box(x, x + w, y + 1.85 - r.uniform(0.6, 0.95), y + 1.85, z - 0.60, z - 0.58, s.mat([(0.86, 0.86, 0.85), (0.66, 0.74, 0.80), (0.80, 0.70, 0.66), (0.80, 0.80, 0.72)][r.integers(4)], 0.9), 0.004); x += w + r.uniform(0.06, 0.3)
        s.box(x0 + 0.2, x1 - 0.2, y + 1.86, y + 1.89, z - 0.61, z - 0.58, s.mat((0.75, 0.75, 0.74), 0.3), 0)


def wall(s, x0, x1, h, z, c=(0.63, 0.62, 0.59), block=True):
    s.box(x0, x1, 0, h, z, z + 0.12, s.mat(c, 0.9, "spots", 0.12, scale=0.6), 0.004); s.box(x0, x1, h, h + 0.05, z - 0.02, z + 0.14, s.mat([q * 1.1 for q in c], 0.9), 0.006)
    if block:
        j = s.mat([q * 0.75 for q in c], 0.9); [s.box(x0, x1, y - 0.005, y + 0.005, z - 0.003, z, j, 0) for y in np.arange(0.2, h, 0.2)]; [s.box(x - 0.005, x + 0.005, 0, h, z - 0.003, z, j, 0) for x in np.arange(x0 + 0.4, x1, 0.4)]


def green(s, x, y, z, rx, ry, c=(0.20, 0.32, 0.13), n=70):
    """A bush or the crown of a tree: a heap of small balls, lighter above."""
    r = s.rng; m = [s.mat([q * k for q in c], 0.8) for k in (0.65, 0.85, 1.0, 1.25)]
    for _ in range(n):
        a, b, q = r.normal(0, 0.42), r.normal(0, 0.42), r.normal(0, 0.4); g = r.uniform(0.12, 0.26) * rx; s.ball(x + a * rx, max(y - ry * 0.8, y + b * ry), z + q * rx, g, m[int(np.clip(1.6 + b * 2.4 + r.uniform(-1, 1), 0, 3))], g * 0.8, seg=8)


def door(s, x, z, c=(0.36, 0.24, 0.16), light=None):
    s.box(x - 0.5, x + 0.5, 0.2, 2.35, z - 0.03, z + 0.02, s.mat((0.20, 0.20, 0.20), 0.4), 0); s.box(x - 0.43, x + 0.43, 0.22, 2.28, z - 0.04, z - 0.02, s.mat(c, 0.5, "y", 0.12), 0.004); s.box(x - 0.8, x + 0.8, 2.55, 2.65, z - 0.9, z, s.mat((0.45, 0.44, 0.43), 0.5), 0.01); s.box(x - 0.7, x + 0.7, 0, 0.2, z - 0.9, z, s.mat((0.62, 0.60, 0.57), 0.9), 0.01)
    if light:
        pane(s, x + 0.62, x + 0.74, 1.85, 2.05, z - 0.06, (0.85, 0.84, 0.80), [q * 5 for q in light]); LIT.append((None, (x + 0.68, 1.95, z - 0.35, light)))


def street():
    s = Stage(W, H, 8.0, 77); LIT.clear(); WARM, PALE, COOL = (1.0, 0.62, 0.30), (0.95, 0.90, 0.72), (0.78, 0.92, 1.0); gr = lambda x0, x1, c: s.box(x0, x1, -0.5, 0, -8, 20, s.mat(c, 0.95, "spots", 0.10), 0); gr(-3, 43, (0.36, 0.36, 0.36)); s.box(-3, 43, 0, 0.06, -3.4, -3.0, s.mat((0.60, 0.60, 0.58), 0.9), 0.01)
    # 1  mortar house of 1980: hip roof with tiles, balcony with washing over the garden door
    slab(s, 0.9, 7.6, 0, 5.75, 0, (0.76, 0.70, 0.58)); slab(s, 0.88, 7.62, 0, 0.38, -0.02, (0.52, 0.51, 0.49)); eaves(s, 0.9, 7.6, 5.75, 1.9, 0, (0.30, 0.32, 0.35)); win(s, 2.4, 3.55, 1.65, 1.1, 0, SILVER, light=None, box=True); balcony(s, 3.9, 7.5, 2.95, 0, (0.70, 0.71, 0.70)); win(s, 5.7, 3.1, 1.65, 1.8, 0, SILVER, light=PALE, sill=False)
    win(s, 2.3, 0.95, 1.65, 1.1, 0, SILVER, light=WARM, box=True); win(s, 5.0, 0.45, 1.65, 1.85, 0, SILVER, ((0.52, 0.50, 0.46), (0.62, 0.60, 0.55)), sill=False); door(s, 6.9, -0.02, light=WARM); wall(s, 0.4, 5.9, 1.2, -2.7); green(s, 1.6, 1.5, -1.9, 0.8, 0.6); green(s, 3.2, 1.35, -2.0, 0.7, 0.45, (0.24, 0.34, 0.16)); s.cyl(0.95, 0, 5.6, -0.08, 0.04, s.mat((0.62, 0.60, 0.56), 0.5))
    # 2  house of 1998: siding in two colours, gable to the street, white frames
    siding(s, 8.9, 14.6, 2.9, 5.6, 0, (0.80, 0.77, 0.70)); slab(s, 8.9, 14.6, 0, 2.9, 0, (0.55, 0.42, 0.34)); s.box(8.88, 14.62, 2.84, 2.98, -0.03, 0, s.mat((0.88, 0.86, 0.80), 0.6), 0.005); gable(s, 8.9, 14.6, 5.6, 1.65, 0, (0.80, 0.77, 0.70), (0.34, 0.30, 0.28)); win(s, 10.2, 3.6, 1.65, 1.1, 0, WHITE, light=COOL); win(s, 13.1, 3.6, 1.2, 1.1, 0, WHITE, ((0.70, 0.62, 0.58), (0.66, 0.60, 0.56)))
    win(s, 11.75, 6.0, 0.6, 0.5, 0, WHITE); win(s, 10.3, 0.9, 1.65, 1.1, 0, WHITE, light=PALE); door(s, 13.4, 0, (0.30, 0.20, 0.15), light=PALE); wall(s, 8.4, 12.3, 0.8, -2.7, (0.70, 0.66, 0.58), False); green(s, 9.4, 1.0, -2.3, 0.7, 0.4); green(s, 11.2, 1.0, -2.3, 0.7, 0.4); s.box(11.7, 12.5, 0.35, 0.95, -0.35, -0.02, s.mat((0.80, 0.80, 0.77), 0.4), 0.02)
    # 3  parking place with a car, a tree and the pole
    c = s.mat((0.72, 0.73, 0.75), 0.25); s.box(15.6, 19.2, 0.32, 0.92, -2.2, -0.5, c, 0.12); s.box(16.3, 18.6, 0.88, 1.46, -2.05, -0.65, s.mat((0.10, 0.11, 0.13), 0.15), 0.18); s.box(16.55, 18.35, 1.40, 1.50, -1.95, -0.75, c, 0.05); [s.cyl(x, -2.25, -2.0, 0.32, 0.31, s.mat((0.06, 0.06, 0.06), 0.8), axis="z") for x in (16.35, 18.45)]; wall(s, 15.0, 19.6, 1.6, 3.0)
    s.cyl(19.3, 0, 2.6, 1.6, 0.11, s.mat((0.34, 0.27, 0.20), 0.9), 0.08); green(s, 19.0, 3.5, 1.4, 1.35, 1.15, n=150); s.cyl(15.1, 0, 10.2, -2.9, 0.15, s.mat((0.60, 0.59, 0.57), 0.9), 0.11); s.cyl(15.35, 7.6, 8.4, -2.9, 0.22, s.mat((0.62, 0.63, 0.63), 0.5)); [s.box(14.2, 16.0, y, y + 0.08, -2.98, -2.9, s.mat((0.55, 0.55, 0.54), 0.5), 0) for y in (8.9, 9.4)]
    # 4  old house, one and a half storeys: dark boards, plaster, wide tiled roofs
    slab(s, 20.6, 27.4, 0, 4.9, 0, (0.70, 0.67, 0.59)); s.box(20.58, 27.42, 0.3, 2.0, -0.02, 0, s.mat((0.27, 0.21, 0.17), 0.8, "y", 0.2), 0); eaves(s, 20.6, 27.4, 4.9, 2.1, 0, (0.27, 0.28, 0.30), 0.8); eaves(s, 20.6, 27.4, 2.65, 0.55, -1.0, (0.27, 0.28, 0.30), 0.35, 0.4, False); win(s, 22.4, 3.55, 1.65, 0.9, 0, (0.36, 0.27, 0.20), light=WARM); win(s, 25.4, 3.55, 1.65, 0.9, 0, (0.36, 0.27, 0.20), ((0.80, 0.77, 0.68), (0.80, 0.77, 0.68)))
    win(s, 22.6, 0.5, 2.5, 1.8, 0, SILVER, ((0.80, 0.77, 0.68), (0.20, 0.21, 0.22)), light=WARM, sill=False); door(s, 25.6, -0.02, (0.44, 0.31, 0.21)); green(s, 24.3, 1.15, -2.0, 0.9, 0.9, (0.17, 0.27, 0.12)); wall(s, 20.0, 24.6, 1.0, -2.7, (0.58, 0.57, 0.54)); wall(s, 26.6, 28.2, 1.0, -2.7, (0.58, 0.57, 0.54))
    # 5  narrow house of 2015, three storeys, white and black
    slab(s, 28.9, 33.6, 0, 8.7, 0, (0.84, 0.84, 0.82)); s.box(28.9, 30.5, 0, 8.7, -0.03, 0, s.mat((0.20, 0.21, 0.22), 0.6), 0); s.box(28.84, 33.66, 8.66, 8.80, -0.06, 0.4, s.mat((0.25, 0.25, 0.26), 0.4), 0.01); [win(s, 29.7, y, 0.42, 1.2, -0.03, BLACK, light=l) for y, l in ((3.4, PALE), (6.2, None))]; win(s, 32.2, 6.1, 1.65, 1.1, 0, BLACK, light=COOL); balcony(s, 31.0, 33.5, 2.95, 0, (0.16, 0.16, 0.17), False); win(s, 32.2, 3.1, 1.65, 1.9, 0, BLACK, light=PALE, sill=False)
    s.box(30.9, 33.5, 0.1, 2.5, -0.01, 0.3, s.mat((0.09, 0.09, 0.10), 0.7), 0); door(s, 29.7, -0.03, (0.40, 0.29, 0.20), light=PALE); k = s.mat((0.24, 0.31, 0.44), 0.25); s.box(31.2, 33.0, 0.3, 1.0, -2.4, 0.2, k, 0.12); s.box(31.3, 32.9, 0.95, 1.75, -1.6, 0.2, s.mat((0.09, 0.10, 0.12), 0.15), 0.15)
    # 6  house of 1988: brick tiles below, brown frames, slate roof
    slab(s, 34.6, 39.6, 2.85, 5.6, 0, (0.72, 0.68, 0.62)); slab(s, 34.6, 39.6, 0, 2.85, 0, (0.60, 0.44, 0.34)); [s.box(34.6, 39.6, y - 0.006, y + 0.006, -0.003, 0, s.mat((0.44, 0.34, 0.27), 0.9), 0) for y in np.arange(0.4, 2.8, 0.12)]; eaves(s, 34.6, 39.6, 5.6, 1.6, 0, (0.40, 0.33, 0.30), 0.55, 1.6, True); win(s, 36.0, 3.55, 1.65, 1.1, 0, BRONZE, light=PALE, box=True); win(s, 38.5, 3.55, 1.2, 1.1, 0, BRONZE, ((0.46, 0.52, 0.42), (0.48, 0.54, 0.44)), box=True)
    win(s, 36.0, 0.95, 1.65, 1.1, 0, BRONZE, light=None, box=True, grille=True); win(s, 38.4, 1.4, 0.75, 0.7, 0, BRONZE, ((0.66, 0.70, 0.66),) * 2, light=PALE, grille=True); wall(s, 33.9, 40.4, 1.4, -2.7, (0.66, 0.60, 0.52)); green(s, 35.2, 1.6, -2.1, 0.8, 0.5); green(s, 37.3, 1.7, -2.1, 0.9, 0.6, (0.22, 0.33, 0.12)); s.box(37.0, 37.8, 0.05, 0.65, -0.35, -0.02, s.mat((0.80, 0.80, 0.77), 0.4), 0.02)
    # behind them: a paler row of roofs and a block of flats, so that the gaps are not all sky
    for x, w, h, c in ((-1, 5, 6.6, (0.60, 0.58, 0.55)), (7.0, 3.2, 5.6, (0.66, 0.62, 0.56)), (14.2, 3.6, 6.0, (0.62, 0.60, 0.58)), (17.8, 4.0, 4.9, (0.58, 0.55, 0.52)), (26.6, 3.4, 6.4, (0.64, 0.62, 0.58)), (39, 5, 6.6, (0.60, 0.58, 0.55))):
        s.box(x, x + w, 0, h, 11, 16, s.mat(c, 0.9), 0); eaves(s, x, x + w, h, 1.2, 11, (0.40, 0.39, 0.40), 0.4, 1.4, False)
    s.box(-3, 43, 0, 2.2, 10.5, 10.9, s.mat((0.58, 0.57, 0.55), 0.9), 0); return s


def shots(draft=False):
    """(day RGBA, lights RGB), Gamma, 0-1"""
    from PIL import Image
    s = street(); lights = list(LIT); L = s.bpy.data.lights.new("sun", "SUN"); L.energy = 3.4; L.angle = 0.05; k = s.bpy.data.objects.new("sun", L); s.scene.collection.objects.link(k); k.rotation_euler = (math.radians(46), 0, math.radians(-34)); w = s.bpy.data.worlds.new("w"); s.scene.world = w

    def cam(c, o, r):
        c.type = "ORTHO"; c.sensor_fit = "HORIZONTAL"; c.ortho_scale = W; c.clip_end = 200; o.location = (W / 2, -40, H / 2 - FOOT); r.resolution_x, r.resolution_y = PX, PY; b = w.node_tree.nodes.get("Background") or w.node_tree.nodes.new("ShaderNodeBackground"); b.inputs[0].default_value = (0.62, 0.76, 1.0, 1); b.inputs[1].default_value = cam.sky
    cam.sky = 0.9; a = s.shoot(samples=16 if draft else 48, cam=cam, alpha=True); al = a[..., 3:4].clip(0, 1); day = np.power(np.clip(a[..., :3] / np.maximum(al, 1e-4) / np.percentile(a[..., :3], 97) * 0.72, 0, 1), 1 / 2.2)
    near = day * al; m = al.copy()                             # colour runs on over the edge
    for _ in range(12):
        near = sum(np.roll(near, d, x) for d in (-1, 1) for x in (0, 1)) / 4 + near; m = sum(np.roll(m, d, x) for d in (-1, 1) for x in (0, 1)) / 4 + m; q = max(1e-6, m.max()); near /= q; m /= q
    day = np.where(al > 0.5, day, near / np.maximum(m, 1e-9)); k.hide_render = True; cam.sky = 0.0
    for m_, light in lights:
        if m_ is None:
            x, y, z, c = light; s.point(x, y, z, 14.0, 0.06); q = s.scene.collection.objects[-1]; q.data.color = c; continue
        b = m_.node_tree.nodes["Principled BSDF"]; base = b.inputs["Base Color"].default_value; b.inputs["Emission Color"].default_value = [light[i] * (0.35 + 0.65 * base[i]) for i in range(3)] + [1]; b.inputs["Emission Strength"].default_value = 1.0
    n = s.shoot(samples=32 if draft else 96, cam=cam, alpha=True)[..., :3]; return np.concatenate([day, al], 2).clip(0, 1), np.power(np.clip(n, 0, 1), 1 / 2.2)


def strip(draft=False):
    d, n = shots(draft); return np.concatenate([d, np.concatenate([n, np.ones_like(n[..., :1])], 2)], 0)


if __name__ == "__main__":
    from PIL import Image
    arg = dict((q[2:].split("=", 1) + [""])[:2] for q in sys.argv[1:]); a = strip("draft" in arg); d = arg.get("out") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../Assets/Iwatsuki/Art/Textures/Bldg_WinStreet"); os.makedirs(d, exist_ok=True); Image.fromarray((a * 255 + 0.5).astype(np.uint8), "RGBA").save(os.path.join(d, "Bldg_WinStreet_Color.png"), optimize=True)
