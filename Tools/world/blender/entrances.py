"""entrances.py - doors and house entrances of the town (graphics loop r2, package P3; doors as geometry: asset quality F8; used by the modules of bldg/ and by buildings.py).

doorset()   one door in its frame. The leaf is built, not painted: boards or a pressed skin (Bldg_Door, textures/door_textures.py), glass set back behind its beads, bars, mouldings,
            hinges, lock and handle; about half of the leaves with glass have the hall light on behind them (IW_Window_LitDoor*). Only the service door, the shop door and the
            wooden shop door ("steel", "shop", "timber") are still pictures of a whole leaf.
entrance()  a recessed porch: opening in the front wall, tiled floor and steps, side walls, soffit, the door in the back wall, a side light, and
            what stands there (mat, umbrella stand, plants, intercom, blank plate). Nothing stands further out than the old porch steps did.
door()      a door in the flat wall with canopy and steps (flats, shops, sheds); back_door() = 勝手口.
Forms, sizes and colours by period: research/F4_F8_openings_fittings.md section 2. All choices come from core.own_rng() = random.Random(md5(building id : ...)), so no other
random row of the generator moves; the draws of V() stay in number and order.
"""
import math
import os

import window_rims
from bldg.core import (CTX, FILL, M, MATERIALS, REPO, T, V, YARD, Z, Fa, add, bevel_slab, dmb, fbox, fill_on, frect, mul, norm, own_rng, pipe4, poles_on, props_on, rect_uv, sub,
                       tube)
from bldg.fittings import GALV, STEEL, collar, hung, is_free, lamp_box, lay_cable, lay_pipe, pot_plant
from bldg.roofs import extrude_down, slope_basis
from bldg.walls import cut, holes_on, wallq

M("IW_Bldg_Door", (1, 1, 1), T("Door"), None, 0.3, note="door skins and glass (textures/door_textures.py)")
M("IW_Bldg_DoorRed", (0.46, 0.27, 0.21), T("Door"), None, 0.35, note="flats: red-brown enamel")
M("IW_Bldg_DoorGreen", (0.45, 0.55, 0.50), T("Door"), None, 0.35, note="flats: grey-green enamel")
M("IW_Bldg_DoorBlue", (0.40, 0.48, 0.58), T("Door"), None, 0.35, note="flats: grey-blue enamel")
M("IW_Bldg_DoorCream", (0.84, 0.79, 0.68), T("Door"), None, 0.35, note="flats and back doors: cream enamel")
M("IW_Window_LitDoor", (1, 1, 1), T("Door"), None, 0.3, emission=(0.52, 0.49, 0.44), emissionTex=T("Door", "Emission"),
  note="P3: the hall light is on behind the frosted glass, evening only")
M("IW_Window_LitDoor_Night", (1, 1, 1), T("Door"), None, 0.3, note="night state of IW_Window_LitDoor: the hall is dark")
M("IW_Window_LitDoorAll", (1, 1, 1), T("Door"), None, 0.3, emission=(0.52, 0.49, 0.44), emissionTex=T("Door", "Emission"), note="hall light on all night (the name begins like the lit windows, so the day scene puts it out)")
M("IW_Window_LitDoorAll_Night", (1, 1, 1), T("Door"), None, 0.3, emission=(0.27, 0.25, 0.23), emissionTex=T("Door", "Emission"),
  note="night gain is x2.0 instead of x1.3 (rule of FR-20); one lamp instead of two")
M("IW_Bldg_PorchTile", (0.66, 0.45, 0.36), T("PorchTile"), None, 0.25, tiling=(1 / 1.2, 1 / 1.2), note="porch floor and steps, red-brown tile (100 mm of older houses: laid three times as close)")
M("IW_Bldg_PorchTileGrey", (0.70, 0.68, 0.63), T("PorchTile"), None, 0.25, tiling=(1 / 1.2, 1 / 1.2), note="the same tile, stone grey, 300 mm of newer houses")
M("IW_Bldg_F8Nosing", (0.40, 0.27, 0.21), None, None, 0.25, note="nosing tiles on the edge of a step, red-brown", finish="ceramic")
M("IW_Bldg_F8NosingGrey", (0.50, 0.49, 0.46), None, None, 0.25, note="the same, grey", finish="ceramic")
M("IW_Bldg_F8Silver", (0.635, 0.645, 0.635), None, None, 0.40, 0.5, note="door and railing sections, old silver aluminium", finish="alu")
M("IW_Bldg_F8Bronze", (0.27, 0.23, 0.18), None, None, 0.35, 0.4, note="the same, bronze", finish="alu_bronze")
M("IW_Bldg_F8Black", (0.10, 0.10, 0.105), None, None, 0.35, 0.4, note="the same, black", finish="alu")
M("IW_Bldg_F8Ivory", (0.80, 0.78, 0.71), None, None, 0.35, note="the same, painted white", finish="alu")
M("IW_Bldg_F8LeafBronze", (0.445, 0.365, 0.285), None, None, 0.30, note="mouldings of cast doors, the tone of their skin (Bldg_Door)", finish="alu_bronze")
M("IW_Bldg_F8LeafWalnut", (0.355, 0.270, 0.205), None, None, 0.30, note="the same, walnut print", finish="wood_paint")
M("IW_Bldg_F8LeafChar", (0.255, 0.236, 0.223), None, None, 0.30, note="the same, charcoal print", finish="wood_paint")
M("IW_Bldg_F8Timber", (0.36, 0.27, 0.20), None, None, 0.12, note="weathered timber of canopies and brackets", finish="wood")
M("IW_Bldg_F8Enamel", (0.52, 0.50, 0.46), None, None, 0.30, note="steel frames of flats' doors", finish="steel_paint")
M("IW_Bldg_F8Straw", (0.60, 0.50, 0.32), None, None, 0.08, note="broom, coir mat", finish="cloth")
SILVER, BRONZE, BLACK, IVORY = "IW_Bldg_F8Silver", "IW_Bldg_F8Bronze", "IW_Bldg_F8Black", "IW_Bldg_F8Ivory"

DOOR_CELLS = ["modern", "carved", "slide", "flat", "back", "steel", "shop", "timber"]       # textures/door_textures.py
SKINS = {"oak": (0, 0), "walnut": (0, 1), "bronze": (1, 0), "char": (1, 1), "reed": (2, 0), "figured": (2, 1), "frost": (4, 0), "wire": (4, 1)}      # cell, half
GLASS = {"modern", "carved", "slide", "back", "timber"}
STAT = {"doors": 0, "lit": 0, "lit_all": 0, "porches": 0, "pairs": 0, "side_lights": 0}
SKIN_W, SKIN_H = 0.45, 2.05       # metres that half a cell shows


def door_uv(kind, flip=False, part=(0.0, 0.0, 1.0, 1.0)):
    """UV rectangle of a door cell; part = (left, top, right, bottom) of the leaf, 0..1."""
    i = DOOR_CELLS.index(kind); e = 0.0012
    u0, v1 = (i % 4) * 0.25, 1.0 - (i // 4) * 0.5
    q = (u0 + e + (0.25 - 2 * e) * part[0], v1 - e - (0.5 - 2 * e) * part[3], u0 + e + (0.25 - 2 * e) * part[2], v1 - e - (0.5 - 2 * e) * part[1])
    return rect_uv((q[2], q[1], q[0], q[3]) if flip else q)


def leaf_material(kind, r, p=0.56):
    """Light behind the glass: most of it only in the evening, a few halls keep a lamp on (night)."""
    STAT["doors"] += 1
    x = r.random()
    if kind not in GLASS or x >= p:
        return "IW_Bldg_Door"
    STAT["lit"] += 1
    if x < 0.09:
        STAT["lit_all"] += 1
        return "IW_Window_LitDoorAll"
    return "IW_Window_LitDoor"


def hardware(dm, F, a0, a1, z0, z1, d, kind, flip):
    """Handle of a painted leaf ("shop", "steel"); u, v as in the painted cell (v from the top)."""
    def X(u): return a1 - (a1 - a0) * u if flip else a0 + (a1 - a0) * u
    def Zv(v): return z1 - (z1 - z0) * v
    if kind == "steel":
        lever(dm, F, X(0.895), Zv(0.51), d, 1 if flip else -1, STEEL)
    elif kind == "shop":
        x = X(0.945)
        tube(dm, [F.P(x, Zv(0.60), d + 0.045), F.P(x, Zv(0.40), d + 0.045)], 0.012, "IW_Bldg_AluFrame", sides=6, caps=True)
        for v in (0.585, 0.415):
            fbox(dm, F, x - 0.007, x + 0.007, Zv(v) - 0.007, Zv(v) + 0.007, d, d + 0.045, "IW_Bldg_AluFrame")


# =============================================================================================== parts of a leaf
def disc(dm, F, a, z, d0, d1, r, mat, n=8, r1=None):
    """Short round piece that stands out of the leaf: rose, key cylinder, spy hole."""
    A = [F.P(a + r * math.cos(2 * math.pi * (i + 0.5) / n), z + r * math.sin(2 * math.pi * (i + 0.5) / n), d0) for i in range(n)]; q = r if r1 is None else r1
    B = [F.P(a + q * math.cos(2 * math.pi * (i + 0.5) / n), z + q * math.sin(2 * math.pi * (i + 0.5) / n), d1) for i in range(n)]; c = F.P(a, z, (d0 + d1) / 2)
    for i in range(n):
        j = (i + 1) % n; dm.poly_n([A[i], A[j], B[j], B[i]], norm(add(sub(mul(add(A[i], B[j]), 0.5), c), mul(F.n, r - q))), mat)
    dm.poly_n(B, F.n, mat)


def lock(dm, F, a, z, d, mat=STEEL):
    """Key cylinder with its slot."""
    disc(dm, F, a, z, d, d + 0.007, 0.0145, mat, 8, 0.0125); frect(dm, F, a - 0.0016, a + 0.0016, z - 0.006, z + 0.006, d + 0.0085, "IW_Bldg_SteelDark")


def lever(dm, F, a, z, d, s, mat, plate=True):
    """Lever handle that points to side s, on a plate with a key cylinder over it."""
    if plate:
        bevel_slab(dm, F, a - 0.021, a + 0.021, z - 0.075, z + 0.105, d, d + 0.009, mat, bev=0.004); lock(dm, F, a, z + 0.065, d + 0.009, mat)
    else:
        disc(dm, F, a, z, d, d + 0.010, 0.026, mat); lock(dm, F, a, z + 0.090, d, mat)
    lay_pipe(dm, [F.P(a, z, d + 0.006), F.P(a, z, d + 0.052), F.P(a + s * 0.118, z - 0.004, d + 0.048)], 0.0095, mat, 6, bend=0.012, caps=(False, True))


def knob(dm, F, a, z, d, mat):
    disc(dm, F, a, z, d, d + 0.008, 0.034, mat, 10, 0.031); disc(dm, F, a, z, d + 0.008, d + 0.036, 0.012, mat, 6); disc(dm, F, a, z, d + 0.030, d + 0.046, 0.016, mat, 10, 0.028); disc(dm, F, a, z, d + 0.046, d + 0.066, 0.028, mat, 10, 0.017)
    lock(dm, F, a, z + 0.115, d, mat)


def bow(dm, F, a, z0, z1, d, mat, w=0.011, out=0.048):
    """Long pull handle on two stand-offs, a key cylinder over and under it."""
    fbox(dm, F, a - w, a + w, z0, z1, d + out - 0.012, d + out + 0.006, mat, skip_back=False)
    for zz in (z0 + 0.05, z1 - 0.07):
        fbox(dm, F, a - w * 0.7, a + w * 0.7, zz, zz + 0.020, d, d + out - 0.012, mat)


def push_pull(dm, F, a, z, d, s, mat):
    """Push-pull handle since about 1998: plate 60 x 380 with a broad bow over it and a cylinder at both ends."""
    bevel_slab(dm, F, a - 0.029, a + 0.029, z - 0.19, z + 0.19, d, d + 0.010, mat, bev=0.004); c = a + s * 0.004
    P = [(-0.120, 0.012), (-0.085, 0.052), (0.085, 0.052), (0.120, 0.012)]
    for (z0, d0), (z1, d1) in zip(P[:-1], P[1:]):
        for t, side in ((0.0, 1), (0.011, -1)):
            dm.poly_n([F.P(c - 0.016, z + z0, d + d0 - t), F.P(c + 0.016, z + z0, d + d0 - t), F.P(c + 0.016, z + z1, d + d1 - t), F.P(c - 0.016, z + z1, d + d1 - t)], mul(norm(add(mul(F.n, z1 - z0), (0, 0, d0 - d1))), side), mat)
        for x, side in ((c - 0.016, -1), (c + 0.016, 1)):
            dm.poly_n([F.P(x, z + z0, d + d0), F.P(x, z + z1, d + d1), F.P(x, z + z1, d + d1 - 0.011), F.P(x, z + z0, d + d0 - 0.011)], mul(F.r, side), mat)
    for zz in (-0.158, 0.158):
        lock(dm, F, a, z + zz, d + 0.010)


def thumb_latch(dm, F, a, z, d, mat):
    """Cast handle of the 1980s: long plate with waves cut into its ends, bow, thumb piece, cylinder."""
    w = 0.030; o = [(-w * 0.45, -0.185), (w * 0.45, -0.185), (w, -0.150), (w * 0.72, -0.105), (w * 0.72, 0.125), (w, 0.165), (w * 0.45, 0.205), (-w * 0.45, 0.205), (-w, 0.165), (-w * 0.72, 0.125), (-w * 0.72, -0.105), (-w, -0.150)]
    P = [F.P(a + x, z + y, d + 0.009) for x, y in o]; Q = [F.P(a + x * 1.06, z + y * 1.01, d) for x, y in o]; dm.poly_n(P, F.n, mat)
    for i in range(len(P)):
        j = (i + 1) % len(P); dm.poly_n([Q[i], Q[j], P[j], P[i]], add(mul(F.r, o[j][1] - o[i][1]), (0, 0, o[i][0] - o[j][0])), mat)
    lay_pipe(dm, [F.P(a, z - 0.130, d + 0.006), F.P(a, z - 0.105, d + 0.046), F.P(a, z + 0.030, d + 0.052), F.P(a, z + 0.055, d + 0.006)], 0.0105, mat, 6, bend=0.010)
    fbox(dm, F, a - 0.013, a + 0.013, z + 0.074, z + 0.084, d + 0.009, d + 0.044, mat); lock(dm, F, a, z + 0.140, d + 0.009)


def hinge(dm, F, a, z, d, mat, h=0.10):
    lay_pipe(dm, [F.P(a, z, d + 0.004), F.P(a, z + h, d + 0.004)], 0.0075, mat, 6, caps=(True, True))


class Leaf:
    """One leaf, w x h, seen from outside: x from the left, y from below, its face at depth d of facade F. flip = mirrored (the lock on the other side)."""

    def __init__(self, mb, F, a0, z0, w, h, d, flip, glass_mat, r):
        self.mb, self.dm, self.F, self.w, self.h, self.a0, self.z0, self.d, self.flip, self.gm, self.r = mb, dmb(mb), F, w, h, a0, z0, d, flip, glass_mat, r
        self.lit_area = 0.0; self.glass_kind = None

    def a(self, x):
        return self.a0 + (self.w - x if self.flip else x)

    def P(self, x, y, e=0.0):
        return self.F.P(self.a(x), self.z0 + y, self.d + e)

    def uv(self, skin, x, y, x0, off):
        """Place on a skin: x0 = where the board begins, off = where it begins on the skin (metres)."""
        c, half = SKINS[skin]; e = 0.0014; u = (c % 4) * 0.25 + half * 0.125 + e + (0.125 - 2 * e) * min(1.0, max(0.0, (x - x0 + off) / SKIN_W)); v = 1.0 - (c // 4) * 0.5 - e - (0.5 - 2 * e) * min(1.0, max(0.0, (self.h - y) / max(SKIN_H, self.h)))
        return (u, v)

    def quad(self, x0, x1, y0, y1, e, mat, uvs=None, mb=None):
        (mb or self.mb).poly_n([self.P(x0, y0, e), self.P(x1, y0, e), self.P(x1, y1, e), self.P(x0, y1, e)], self.F.n, mat, uvs)

    def face(self, skin, xs, ys=None, holes=(), e=0.0, gap=0.0, mat="IW_Bldg_Door", box=None):
        """The skin of the leaf in boards between the lines xs (at most SKIN_W apart where a print is used) and rows ys, without the holes (x0, x1, y0, y1). gap = groove
        between boards (a dark ground shows in it). mat other than the door picture = plain paint."""
        X0, X1, Y0, Y1 = box or (0.0, self.w, 0.0, self.h); xs = [X0, *[x for x in xs if X0 < x < X1], X1]; ys = [Y0, *[y for y in (ys or ()) if Y0 < y < Y1], Y1]; g = gap / 2; paint = mat != "IW_Bldg_Door"
        for b0, b1 in zip(xs[:-1], xs[1:]):
            l0, l1 = b0 + (g if b0 > X0 else 0), b1 - (g if b1 < X1 else 0); off = self.r.uniform(0.0, max(0.0, SKIN_W - (b1 - b0)))
            cuts = sorted({l0, l1, *[c for h in holes for c in h[:2] if l0 < c < l1]})
            for x0, x1 in zip(cuts[:-1], cuts[1:]):
                m = (x0 + x1) / 2; block = sorted((h[2], h[3]) for h in holes if h[0] < m < h[1])
                for c0, c1 in zip(ys[:-1], ys[1:]):
                    y = c0 + (g if c0 > Y0 else 0); end = c1 - (g if c1 < Y1 else 0)
                    for h0, h1 in [*block, (end, end)]:
                        t = min(max(h0, y), end)
                        if t - y > 1e-4:
                            uvs = None if paint else [self.uv(skin, xx, yy, b0, off) for xx, yy in ((x0, y), (x1, y), (x1, t), (x0, t))]
                            self.quad(x0, x1, y, t, e, mat, uvs)
                        y = max(y, min(h1, end))
        if gap:                                                              # the dark ground of the grooves, open where a window sits
            cuts = sorted({X0, X1, *[c for h in holes for c in h[:2]]})
            for x0, x1 in zip(cuts[:-1], cuts[1:]):
                y = Y0
                for h0, h1 in [*sorted((h[2], h[3]) for h in holes if h[0] < (x0 + x1) / 2 < h[1]), (Y1, Y1)]:
                    if h0 - y > 1e-4:
                        self.quad(x0, x1, y, h0, e - 0.0045, "IW_Bldg_SteelDark", mb=self.dm)
                    y = h1

    def full(self, cell, mat):
        """A leaf whose picture is a whole cell."""
        self.quad(0, self.w, 0, self.h, 0.0, mat, door_uv(cell))

    def edge(self, mat, t=0.036, foot=True):
        """The narrow sides of the leaf, as far as they stand out."""
        for x, s in ((0.0, -1), (self.w, 1)):
            self.dm.poly_n([self.P(x, 0, 0), self.P(x, self.h, 0), self.P(x, self.h, -t), self.P(x, 0, -t)], mul(self.F.r, -s if self.flip else s), mat)

    def pane(self, x0, x1, y0, y1, glass, sink=0.012, bead=BRONZE):
        """Glass behind its beads; the light behind it belongs to it. The pattern repeats after half a cell: a wider pane is laid in two pieces."""
        cuts = [x0, x1] if x1 - x0 <= SKIN_W else [x0, x0 + SKIN_W, x1]; off = 0.0 if len(cuts) == 3 else self.r.uniform(0.0, SKIN_W - (x1 - x0))
        for i, (c0, c1) in enumerate(zip(cuts[:-1], cuts[1:])):
            pts = ((c0, y0), (c1, y0), (c1, y1), (c0, y1)); uvs = [self.uv(glass, x, y, c0, off) for x, y in pts]
            self.quad(c0, c1, y0, y1, -sink, self.gm, uvs)
        self.lit_area += (x1 - x0) * (y1 - y0); self.glass_kind = glass
        if sink > 0.004:
            s = -1 if self.flip else 1
            for q, n in (([(x0, y0), (x0, y1)], mul(self.F.r, s)), ([(x1, y0), (x1, y1)], mul(self.F.r, -s)), ([(x0, y0), (x1, y0)], Z), ([(x0, y1), (x1, y1)], (0, 0, -1))):
                self.dm.poly_n([self.P(*q[0], 0.0), self.P(*q[1], 0.0), self.P(*q[1], -sink), self.P(*q[0], -sink)], n, bead)

    def box(self, x0, x1, y0, y1, e0, e1, mat, **k):
        a0, a1 = sorted((self.a(x0), self.a(x1))); fbox(self.dm, self.F, a0, a1, self.z0 + y0, self.z0 + y1, self.d + e0, self.d + e1, mat, **k)

    def mould(self, x0, x1, y0, y1, mat, w=0.022, e=0.009, inner=None):
        """Moulding round a field: a ridge of triangular section; inner = (material, height) of a raised panel in it."""
        o, m, i = [[(x0 + t, y0 + t), (x1 - t, y0 + t), (x1 - t, y1 - t), (x0 + t, y1 - t)] for t in (0.0, w * 0.45, w)]; N = ((0, -1), (1, 0), (0, 1), (-1, 0)); s = -1 if self.flip else 1; low = 0.0 if inner is None else inner[1]
        for k in range(4):
            j = (k + 1) % 4; n = add(mul(self.F.r, N[k][0] * s), (0, 0, N[k][1]))
            for A, B, ea, eb, q in ((o, m, 0.0, e, 1), (m, i, e, low, -1)):
                self.dm.poly_n([self.P(*A[k], ea), self.P(*A[j], ea), self.P(*B[j], eb), self.P(*B[k], eb)], norm(add(mul(n, q), mul(self.F.n, 1.2))), mat)
        if inner:
            self.dm.poly_n([self.P(x, y, low) for x, y in i], self.F.n, inner[0])

    def bars(self, x0, x1, y0, y1, n, mat, t=0.012, e0=-0.010, e1=0.004):
        """n upright bars before a pane."""
        for k in range(n):
            x = x0 + (x1 - x0) * (k + 1) / (n + 1); self.box(x - t / 2, x + t / 2, y0, y1, e0, e1, mat, extra_skip=[Z, (0, 0, -1)])

    def rungs(self, x0, x1, y0, y1, n, mat, t=0.012, e0=-0.010, e1=0.003):
        for k in range(n):
            y = y0 + (y1 - y0) * (k + 1) / (n + 1); self.box(x0, x1, y - t / 2, y + t / 2, e0, e1, mat, extra_skip=[self.F.r, mul(self.F.r, -1)])


def halves(w):
    return [w / 2]


# =============================================================================================== the leaves of houses
def leaf_modern(L, r, era, frame):
    """Since about 1995: printed boards or a plain metal skin, a slit or a row of small windows, long handle or push-pull handle (8 of 10 with a wood print)."""
    w, h = L.w, L.h; old = era in ("s40", "s50"); x = r.random(); skin = r.choice(("walnut", "oak", "walnut", "char")) if not old else r.choice(("walnut", "bronze")); form = r.choice(("slit", "slit", "three", "rows", "centre") if not old else ("slit", "centre", "lattice"))
    glass = r.choice(("frost", "frost", "reed")); metal = STEEL if r.random() < 0.7 else BLACK; bead = BLACK if skin == "char" else (BRONZE if skin != "oak" else SILVER); hx = w - 0.095
    if form == "slit":
        s0 = 0.115; q = (s0, s0 + 0.085, 0.16, h - 0.16); L.face(skin, [0.235, 0.40, 0.565, 0.73], holes=[q], gap=0.0045); L.pane(*q, glass, bead=bead); L.mould(q[0] - 0.014, q[1] + 0.014, q[2] - 0.014, q[3] + 0.014, bead, 0.0145, 0.005)
    elif form == "three":
        k = r.choice((3, 4)); s = 0.135; c = r.choice((0.24, w / 2)); q = [(c - s / 2, c + s / 2, h - 0.30 - i * 0.265 - s, h - 0.30 - i * 0.265) for i in range(k)]; L.face(skin, [c - s / 2 - 0.012, c + s / 2 + 0.012, (c + w) / 2 + 0.05], holes=q, gap=0.0035)
        for p in q:
            L.pane(*p, glass, bead=bead); L.mould(p[0] - 0.012, p[1] + 0.012, p[2] - 0.012, p[3] + 0.012, bead, 0.0125, 0.005)
    elif form == "rows":
        q = (w - 0.265, w - 0.205, 0.20, h - 0.20); ys = [h * k / 9 for k in range(1, 9)]; L.face(skin, [w / 2], ys, holes=[q], gap=0.004); L.pane(*q, glass, bead=bead)
    elif form == "lattice":                       # 1970s flush door with one pane behind bars
        q = (0.20, w - 0.24, h - 0.78, h - 0.20); L.face(skin, halves(w), holes=[q]); L.pane(*q, "figured", bead=bead); L.bars(q[0], q[1], q[2], q[3], 4, bead, 0.014); L.mould(q[0] - 0.022, q[1] + 0.022, q[2] - 0.022, q[3] + 0.022, bead)
        L.mould(0.09, w - 0.09, 0.10, 0.72, bead, 0.016, 0.006)
    else:
        q = (w / 2 - 0.032, w / 2 + 0.032, 0.30, h - 0.14); L.face(skin, [0.14, q[0] - 0.10, q[1] + 0.10, w - 0.14], holes=[q], gap=0.004); L.pane(*q, glass, bead=bead)
        for yy in (0.62, 1.04, 1.46):
            L.box(q[0] - 0.10, q[1] + 0.10, yy, yy + 0.010, 0.0, 0.0025, metal)
    if form != "lattice" and x < 0.55:
        push_pull(L.dm, L.F, L.a(hx), L.z0 + 1.0, L.d, 1, metal)
    elif form != "lattice":
        n = r.choice((0.55, 0.75, 1.1)); c = 1.05 if n < 1 else 1.10; bow(L.dm, L.F, L.a(hx), L.z0 + c - n / 2, L.z0 + c + n / 2, L.d, metal)
        for yy in (c - n / 2 - 0.09, c + n / 2 + 0.09):
            lock(L.dm, L.F, L.a(hx), L.z0 + yy, L.d)
    else:
        knob(L.dm, L.F, L.a(hx), L.z0 + 0.98, L.d, STEEL)
    return bead


def leaf_carved(L, r, era, frame):
    """1975 to 1995: cast or pressed aluminium in bronze with mouldings: tall pane with an arched head, six fields, or one narrow pane between two long panels; a few with wood print."""
    w, h = L.w, L.h; skin = "bronze" if era in ("s40", "s50", "h1") and r.random() < 0.75 else r.choice(("walnut", "char")); m = BRONZE if skin != "char" else BLACK; mm = {"bronze": "IW_Bldg_F8LeafBronze", "walnut": "IW_Bldg_F8LeafWalnut"}.get(skin, "IW_Bldg_F8LeafChar"); form = r.choice(("arch", "arch", "fields", "narrow")); glass = r.choice(("figured", "figured", "frost")); xs = halves(w)
    if form == "arch":
        x0, x1, y0, y1 = 0.27, w - 0.27, 0.66, h - 0.17; L.face(skin, xs, holes=[(x0, x1, y0, y1)]); L.pane(x0, x1, y0, y1, glass, bead=m); R = (x1 - x0) / 2; k = 5; rise = R * 0.72
        for s in (0, 1):                          # the two corners that make the arch
            arc = [(x0 + R - R * math.cos(math.pi / 2 * i / k), y1 - rise + rise * math.sin(math.pi / 2 * i / k)) for i in range(k + 1)]; q = [*arc, (x0, y1)]
            if s:
                q = [(x0 + x1 - x, y) for x, y in q]
            L.mb.poly_n([L.P(x, y, 0.0005) for x, y in q], L.F.n, "IW_Bldg_Door", [L.uv(skin, x, y, x0 if not s else x1 - R, 0.05) for x, y in q])
        L.bars(x0, x1, y0, y1 - 0.02, 3, m, 0.010); L.rungs(x0, x1, y0, y1 - rise, 2, m, 0.010); L.mould(x0 - 0.030, x1 + 0.030, y0 - 0.030, y1 + 0.030, m, 0.026, 0.010)
        L.mould(0.27 - 0.03, w - 0.27 + 0.03, 0.12, 0.56, mm, 0.024, 0.010)
        for a0, a1 in ((0.055, 0.185), (w - 0.185, w - 0.055)):
            L.mould(a0, a1, 1.24 if a0 > w / 2 else 1.08, h - 0.14, mm, 0.018, 0.008); L.mould(a0, a1, 0.12, 0.84 if a0 > w / 2 else 1.00, mm, 0.018, 0.008)
    elif form == "fields":
        cols = ((0.09, w / 2 - 0.035), (w / 2 + 0.035, w - 0.135)); top = (h - 0.50, h - 0.13); q = [(a, b, *top) for a, b in cols]; L.face(skin, xs, holes=q)
        for a, b in cols:
            L.pane(a, b, *top, glass, bead=m); L.bars(a, b, *top, 1, m, 0.010); L.rungs(a, b, *top, 1, m, 0.010); L.mould(a - 0.022, b + 0.022, top[0] - 0.022, top[1] + 0.022, m, 0.020, 0.009)
            L.mould(a - 0.02, b + 0.02, 0.98, h - 0.60, mm, 0.030, 0.013); L.mould(a + 0.03, b - 0.03, 1.03, h - 0.65, mm, 0.016, 0.006); L.mould(a - 0.02, b + 0.02, 0.13, 0.86, mm, 0.030, 0.013); L.mould(a + 0.03, b - 0.03, 0.18, 0.81, mm, 0.016, 0.006)
    else:
        x0, x1, y0, y1 = w / 2 - 0.085, w / 2 + 0.085, 0.32, h - 0.20; L.face(skin, xs, holes=[(x0, x1, y0, y1)]); L.pane(x0, x1, y0, y1, glass, bead=m); L.rungs(x0, x1, y0, y1, 6, m, 0.012); L.mould(x0 - 0.026, x1 + 0.026, y0 - 0.026, y1 + 0.026, m, 0.024, 0.010)
        for a0, a1, b0 in ((0.07, x0 - 0.06, 0.16), (x1 + 0.06, w - 0.07, 1.22)):
            L.mould(a0, a1, b0, h - 0.16, mm, 0.024, 0.010)
        L.mould(x1 + 0.06, w - 0.07, 0.16, 0.78, mm, 0.024, 0.010)
    (thumb_latch if form != "narrow" or r.random() < 0.6 else knob)(L.dm, L.F, L.a(w - 0.085), L.z0 + 1.00, L.d, m if r.random() < 0.4 else STEEL)
    return m


def leaf_slide(L, r, era, form, m, glass, lead):
    """One leaf of a sliding pair: "lattice" = glass down to a low rail behind upright bars, "fields" = two panes over a ribbed kick panel, "dense" = narrow wooden lattice.
    lead = the side of the meeting stile (True: right)."""
    w, h = L.w, L.h; s = 0.052; ms = 0.040; x0, x1 = (s, w - ms) if lead else (ms, w - s); top = h - 0.060
    if form == "fields":
        k = r.choice((0.56, 0.62, 0.66)); mid = r.choice((k + 0.52, k + 0.60)); holes = [(x0, x1, k, mid - 0.022), (x0, x1, mid + 0.022, top)]; L.face(None, [], holes=[*holes, (x0, x1, 0.085, k - 0.04)], mat=m)
        for q in holes:
            L.pane(*q, glass, 0.014, m)
        L.quad(x0, x1, 0.085, k - 0.04, -0.012, m, mb=L.dm); n = int((x1 - x0) / 0.075)
        for i in range(1, n):
            x = x0 + (x1 - x0) * i / n; L.box(x - 0.006, x + 0.006, 0.085, k - 0.04, -0.012, -0.006, m, extra_skip=[Z, (0, 0, -1)])
        for yy, t in ((0.085, -1), (k - 0.04, 1)):
            L.dm.poly_n([L.P(x0, yy, 0), L.P(x1, yy, 0), L.P(x1, yy, -0.012), L.P(x0, yy, -0.012)], (0, 0, -t), m)
    else:
        k = 0.12 if form == "dense" else r.choice((0.16, 0.30)); q = (x0, x1, k, top); L.face(None, [], holes=[q], mat=m); L.pane(*q, glass, 0.022, m); n = 15 if form == "dense" else r.choice((7, 9, 11)); L.bars(x0, x1, k, top, n, m, 0.018 if form == "dense" else 0.015, -0.018, 0.002)
        for yy in ((0.92,) if form == "dense" else (0.72, 1.38)):
            L.box(x0, x1, yy, yy + 0.030, -0.019, 0.003, m)
    y = 0.98; x = 0.026 if lead else w - 0.026                       # sunk pull in the outer stile
    L.box(x - 0.014, x + 0.014, y - 0.055, y + 0.055, 0.0, 0.0035, STEEL if m != BLACK else SILVER); L.box(x - 0.009, x + 0.009, y - 0.048, y + 0.048, 0.0035, 0.0062, "IW_Bldg_SteelDark")


def leaf_flat(L, r, era, frame):
    """Steel door of flats: flush enamel, letter slot with its flap at 0.95 m, spy hole at 1.5 m, plate without a number, knob or lever, one set for the whole block."""
    q = own_rng("flat doors"); m = L.tint; L.full("flat", m); w = L.w; dm, F = L.dm, L.F
    c = L.a(w / 2); z = L.z0 + 0.955
    fbox(dm, F, c - 0.145, c + 0.145, z - 0.032, z + 0.032, L.d, L.d + 0.006, STEEL); bevel_slab(dm, F, c - 0.125, c + 0.125, z - 0.020, z + 0.024, L.d + 0.006, L.d + 0.014, STEEL, bev=0.005)
    disc(dm, F, c, L.z0 + 1.50, L.d, L.d + 0.006, 0.013, STEEL); disc(dm, F, c, L.z0 + 1.50, L.d + 0.006, L.d + 0.0095, 0.007, "IW_Bldg_SteelDark", 6)
    if q.random() < 0.7:
        fbox(dm, F, c - 0.055, c + 0.055, L.z0 + 1.64, L.z0 + 1.70, L.d, L.d + 0.004, "IW_Bldg_Nameplate")                                   # blank on purpose
    kind = q.random(); x = L.a(w - 0.075); s = 1 if L.flip else -1
    if kind < 0.55: knob(dm, F, x, L.z0 + 0.97, L.d, STEEL)
    else: lever(dm, F, x, L.z0 + 0.97, L.d, s, STEEL, plate=kind < 0.8)
    if r.random() < 0.10:                                              # second lock somebody added
        lock(dm, F, x, L.z0 + 1.30, L.d); bevel_slab(dm, F, x - 0.028, x + 0.028, L.z0 + 1.255, L.z0 + 1.285, L.d, L.d + 0.012, STEEL, bev=0.004)
    if q.random() < 0.5:
        closer(L)
    return "IW_Bldg_F8Enamel"


def closer(L):
    """Door closer: body on the leaf, two links to the head of the frame."""
    y = L.h - 0.085; L.box(0.10, 0.31, y - 0.026, y + 0.026, 0.0, 0.052, "IW_Bldg_SteelGrey"); L.box(0.185, 0.215, y + 0.026, y + 0.036, 0.018, 0.046, "IW_Bldg_SteelGrey")
    lay_pipe(L.dm, [L.P(0.20, y + 0.040, 0.032), L.P(0.42, y + 0.044, 0.150), L.P(0.30, y + 0.075, 0.034)], 0.007, "IW_Bldg_SteelGrey", 4)


def leaf_back(L, r, era, frame):
    """Kitchen door (勝手口): slats of glass that tilt, a pane behind a grille, or two panes; ribbed panel below. Older ones flush, of painted plywood with a small window."""
    w, h = L.w, L.h; m = frame; x0, x1 = 0.085, w - 0.085; form = r.choice({"s40": ("flush", "bars", "slats"), "s50": ("bars", "slats", "slats", "flush")}.get(era, ("slats", "bars", "two"))); glass = r.choice(("frost", "figured", "wire") if era in ("s40", "s50") else ("frost",)); k = 0.86
    if form == "flush":
        q = (w / 2 - 0.15, w / 2 + 0.15, h - 0.62, h - 0.20); L.face("walnut", [w / 3, 2 * w / 3], holes=[q], mat="IW_Bldg_F8Timber" if r.random() < 0.4 else "IW_Bldg_Door", gap=0.004)
        L.pane(*q, "wire", 0.014, m); L.mould(q[0] - 0.026, q[1] + 0.026, q[2] - 0.026, q[3] + 0.026, m, 0.026, 0.008); L.box(0.0, w, 0.0, 0.16, 0.0, 0.0025, GALV)
        knob(L.dm, L.F, L.a(w - 0.075), L.z0 + 0.95, L.d, STEEL); return m
    top = h - 0.085; low = (x0, x1, 0.12, k - 0.075); q = (x0, x1, k, top); L.face(None, [], holes=[q, low], mat=m)
    if form == "two":
        L.pane(*low, glass, 0.014, m)
    else:
        L.quad(*low, -0.010, m, mb=L.dm); n = 9
        for i in range(1, n):
            x = x0 + (x1 - x0) * i / n; L.box(x - 0.010, x + 0.010, low[2], low[3], -0.010, -0.005, m, extra_skip=[Z, (0, 0, -1)])
    if form == "slats":                                    # ten slats, each leaning out at its foot
        n = 10; t = (top - k) / n; s = -1 if L.flip else 1; L.lit_area += (x1 - x0) * (top - k); L.glass_kind = "frost"; off = max(0.0, SKIN_W - (x1 - x0)) / 2; cuts = [x0, x1] if x1 - x0 <= SKIN_W else [x0, (x0 + x1) / 2, x1]
        for i in range(n):
            y0, y1 = k + t * i - 0.006, k + t * (i + 1)
            for j, (c0, c1) in enumerate(zip(cuts[:-1], cuts[1:])):
                P = ((c0, y0, -0.006), (c1, y0, -0.006), (c1, y1, -0.036), (c0, y1, -0.036)); L.mb.poly_n([L.P(*p) for p in P], norm(add(mul(L.F.n, 0.95), (0, 0, 0.3))), L.gm, [L.uv("frost", x if j == 0 else 2 * c0 - x, y, c0 if j == 0 else 2 * c0 - c1, off if len(cuts) == 2 else 0.0) for x, y, _ in P])
            L.dm.poly_n([L.P(x0, y0, -0.006), L.P(x1, y0, -0.006), L.P(x1, y0, -0.011), L.P(x0, y0, -0.011)], (0, 0, -1), "IW_Bldg_SteelGrey")
        L.quad(x0, x1, k - 0.02, top + 0.002, -0.040, "IW_Bldg_SteelDark", mb=L.dm)
        for x, sg in ((x0, 1), (x1, -1)):
            L.dm.poly_n([L.P(x, k, 0), L.P(x, top, 0), L.P(x, top, -0.040), L.P(x, k, -0.040)], mul(L.F.r, sg * s), m)
        for y, sg in ((k, 1), (top, -1)):
            L.dm.poly_n([L.P(x0, y, 0), L.P(x1, y, 0), L.P(x1, y, -0.040), L.P(x0, y, -0.040)], (0, 0, sg), m)
    else:
        L.pane(*q, glass, 0.014, m)
        if form == "bars":
            L.bars(x0, x1, k, top, 5, m, 0.014, 0.004, 0.020)
            for yy in (k + 0.10, top - 0.13):
                L.box(x0 - 0.012, x1 + 0.012, yy, yy + 0.022, 0.0, 0.006, m)
    lever(L.dm, L.F, L.a(w - 0.043), L.z0 + 0.95, L.d, 1 if L.flip else -1, STEEL if era not in ("s40", "s50") or r.random() < 0.5 else m, plate=True)
    return m


FLAT_TINTS = {"s40": ("IW_Bldg_DoorGreen", "IW_Bldg_DoorBlue", "IW_Bldg_DoorCream"), "s50": ("IW_Bldg_DoorRed", "IW_Bldg_DoorGreen", "IW_Bldg_DoorCream", "IW_Bldg_DoorBlue"), "h1": ("IW_Bldg_DoorRed", "IW_Bldg_DoorCream", "IW_Bldg_DoorBlue")}
SECTIONS = {"s40": (SILVER, SILVER, SILVER, BRONZE), "s50": (SILVER, BRONZE, BRONZE), "h1": (BRONZE, BRONZE, SILVER, IVORY), "h10": (BRONZE, IVORY, BLACK), "r1": (BLACK, BLACK, SILVER, IVORY)}


def section_colour(frame, key="sections"):
    """Colour of the aluminium sections: what the caller names, else one per house by its period."""
    known = {"IW_Bldg_SteelDark": BLACK, "IW_Bldg_SteelBrown": BRONZE}
    return known.get(frame) or (frame if frame != "IW_Bldg_AluFrame" else own_rng(key).choice(SECTIONS.get(CTX.era, SECTIONS["h1"])))


def glow_rim(mb, F, rect, m, L):
    """The light of the glass on the wall round the door (window_rims): colour of the glass that is in it, share = lit area of the opening."""
    if CTX.rims is None or m not in window_rims.WHEN or not L or not L[0].glass_kind:
        return
    c, half = SKINS[L[0].glass_kind]; u, v = (c % 4) * 0.25 + half * 0.125, 1.0 - (c // 4) * 0.5
    light, _ = window_rims.cell_light(os.path.join(REPO, T("Door", "Emission")), (u, v - 0.5, u + 0.125, v), MATERIALS[m]["emission"]); area = sum(q.lit_area for q in L)
    CTX.rims.note(mb, F, rect, m, light, min(1.0, area / ((rect[1] - rect[0]) * (rect[3] - rect[2]))))


def doorset(mb, F, a, w, h, z, kind, r, frame="IW_Bldg_AluFrame", pair=False, side=0.0, side_at=1, lit_p=0.44):
    """Door leaf (or sliding pair) of clear width w at a in its frame, 45 mm wide and 30 mm proud; the leaf lies 12 mm (a sliding one 30 / 62 mm) behind the frame's face; side = width
    of a side light at side_at."""
    dm = dmb(mb); era = CTX.era or "h1"
    l0, l1 = a - w / 2, a + w / 2
    o0, o1 = (l0, l1 + side + 0.05) if side_at > 0 else (l0 - side - 0.05, l1)
    if not side:
        o0, o1 = l0, l1
    ofs = 0.0 if cut(mb, F, o0 - 0.06, o1 + 0.06, z, z + h + 0.06) else 0.08
    bk, pr = -0.10 + ofs, 0.03 + ofs
    fm = section_colour(frame) if kind not in ("flat", "steel") else ("IW_Bldg_F8Enamel" if frame == "IW_Bldg_AluFrame" else section_colour(frame))
    for q in ((o0 - 0.06, o1 + 0.06, z + h, z + h + 0.06), (o0 - 0.06, o0, z, z + h), (o1, o1 + 0.06, z, z + h)):                   # frame: a broad face and a lip 14 mm deeper at the opening
        top = q[2] > z; sk = [] if top else [Z]; t = 0.016
        if top:
            fbox(dm, F, q[0], q[1], q[2] + t, q[3], bk, pr, fm); fbox(dm, F, o0 - t, o1 + t, q[2], q[2] + t, bk, pr - 0.014, fm, extra_skip=[Z])
        elif q[0] < o0 - 0.03:
            fbox(dm, F, q[0], q[1] - t, q[2], q[3] + t, bk, pr, fm, extra_skip=sk); fbox(dm, F, q[1] - t, q[1], q[2], q[3], bk, pr - 0.014, fm, extra_skip=sk + [mul(F.r, -1)])
        else:
            fbox(dm, F, q[0] + t, q[1], q[2], q[3] + t, bk, pr, fm, extra_skip=sk); fbox(dm, F, q[0], q[0] + t, q[2], q[3], bk, pr - 0.014, fm, extra_skip=sk + [F.r])
    m = leaf_material(kind, r, lit_p); leaves = []; zb, zt = z + 0.022, z + h - 0.004
    if pair:
        STAT["pairs"] += 1
        c = (l0 + l1) / 2; form = r.choice({"s40": ("fields", "fields", "lattice"), "s50": ("lattice", "lattice", "fields"), "h1": ("lattice", "lattice", "dense")}.get(era, ("dense", "dense", "lattice"))); lm = "IW_Bldg_F8Timber" if form == "dense" and r.random() < 0.6 else fm
        glass = {"s40": ("reed", "figured", "figured", "frost"), "s50": ("reed", "figured", "frost")}.get(era, ("frost", "frost", "reed")); glass = r.choice(glass); tr = 0.235 if h > 1.95 and r.random() < {"s40": 0.55, "s50": 0.35}.get(era, 0.0) else 0.0; ht = zt - zb - (tr + 0.045 if tr else 0.0); st = r.getstate()
        for k, (x0, x1, dd) in enumerate(((l0 + 0.003, c + 0.022, pr - 0.030), (c - 0.022, l1 - 0.003, pr - 0.064))):
            r.setstate(st); L = Leaf(mb, F, x0, zb, x1 - x0, ht, dd, False, m, r); leaf_slide(L, r, era, form, lm, glass, k == 0); leaves.append(L)
        fbox(dm, F, c + 0.0215, c + 0.022, zb, zb + ht, pr - 0.062, pr - 0.030, lm, extra_skip=[Z, (0, 0, -1), mul(F.r, -1)])                     # edge of the front leaf
        fbox(dm, F, c - 0.004, c + 0.014, z + 0.93, z + 1.03, pr - 0.030, pr - 0.026, STEEL); lock(dm, F, c + 0.005, z + 0.985, pr - 0.026)       # lock in the meeting stiles
        if tr:                                                                                                                            # transom of two panes
            y = zb + ht; fbox(dm, F, l0, l1, y, y + 0.045, pr - 0.070, pr - 0.010, fm); fbox(dm, F, c - 0.018, c + 0.018, y + 0.045, zt, pr - 0.070, pr - 0.024, fm, extra_skip=[Z, (0, 0, -1)])
            for x0, x1 in ((l0, c - 0.018), (c + 0.018, l1)):
                L = Leaf(mb, F, x0, y + 0.045 - (h - tr), x1 - x0, h, pr - 0.040, False, m, r); L.pane(0.0, x1 - x0, h - tr, h - tr + zt - y - 0.045, glass, 0.0, fm); leaves.append(L)
        sill = (pr - 0.060, pr - 0.030)
    else:
        flip = kind != "shop" and r.random() < 0.5
        L = Leaf(mb, F, l0 + 0.004, zb, w - 0.008, zt - zb, pr - 0.026, flip, m, r); leaves.append(L); sill = ()
        if kind == "modern": bead = leaf_modern(L, r, era, fm)
        elif kind == "carved": bead = leaf_carved(L, r, era, fm)
        elif kind == "back": bead = leaf_back(L, r, era, fm)
        elif kind == "flat": L.tint = own_rng("flat doors", "tint").choice(FLAT_TINTS.get(era, ("IW_Bldg_Door", "IW_Bldg_DoorCream", "IW_Bldg_DoorRed"))); bead = leaf_flat(L, r, era, fm)
        else:
            frect(mb, F, l0 + 0.004, l1 - 0.004, zb, zt, pr - 0.026, m, door_uv(kind, flip)); hardware(dm, F, l0, l1, zb, zt, pr - 0.026, kind, flip); bead = fm
            if kind == "steel" and r.random() < 0.5: closer(L)
        L.edge(bead if kind not in ("flat", "steel") else fm, 0.030)
        for yy in ((0.22, 1.66) if kind in ("modern", "carved") else (0.24, 0.94, 1.62)):       # pivots of the alu doors are small, steel doors turn on three knuckles
            if kind == "shop": break
            x = L.a(0.0); hinge(dm, F, x + (0.001 if flip else -0.001), zb + yy, pr - 0.026, fm if kind in ("modern", "carved", "back") else STEEL, 0.055 if kind in ("modern", "carved") else 0.10)
    if side:
        STAT["side_lights"] += 1
        s0, s1 = (l1 + 0.05, o1) if side_at > 0 else (o0, l0 - 0.05); g = leaves[0].glass_kind or "frost"
        fbox(dm, F, *((l1, s0) if side_at > 0 else (s1, l0)), z, z + h, bk, pr - 0.004, fm, extra_skip=[Z])                                             # mullion
        S = Leaf(mb, F, s0, zb, s1 - s0, zt - zb, pr - 0.034, False, m, r); q = (0.022, s1 - s0 - 0.022, 0.12, S.h - 0.022); S.face(None, [], holes=[q], mat=fm); S.pane(*q, g, 0.014, fm); leaves.append(S)
        if kind == "carved" or r.random() < 0.3:
            S.rungs(q[0], q[1], q[2], q[3], 5, fm, 0.012)
    frect(mb, F, o0, o1, z, z + h, bk + 0.012 if ofs == 0.0 else bk + 0.024, "IW_Bldg_SteelDark")                                                      # the dark behind the gaps
    fbox(dm, F, o0, o1, z - 0.01, z + 0.018, pr - 0.075, pr + 0.012, STEEL if kind in ("flat", "steel") else fm)                                       # sill
    for dd in sill:                                                                                                                               # rails of the sliding leaves
        fbox(dm, F, l0, l1, z + 0.018, z + 0.0225, dd + 0.004, dd + 0.010, STEEL)
    glow_rim(mb, F, (o0 - 0.06, o1 + 0.06, z, z + h + 0.06), m, leaves)
    return m


# =============================================================================================== what stands at a door
def umbrella_stand(dm, F, a, z, d, r):
    """Stand of sheet metal or a glazed jar with one to three umbrellas; one of them folded and buttoned, one clear plastic."""
    n = 10; m = r.choice(("IW_Bldg_SteelDark", "IW_Bldg_PotTerracotta", STEEL)); c = F.P(a, z, d); jar = m == "IW_Bldg_PotTerracotta"; prof = ((0.085, 0.0), (0.110, 0.12), (0.100, 0.34), (0.088, 0.44), (0.078, 0.44), (0.078, 0.36)) if jar else ((0.095, 0.0), (0.095, 0.42), (0.088, 0.42), (0.088, 0.33))
    R = [[(c[0] + q * math.cos(2 * math.pi * i / n), c[1] + q * math.sin(2 * math.pi * i / n), z + zz) for i in range(n)] for q, zz in prof]
    for k, (A, B) in enumerate(zip(R[:-1], R[1:])):
        for i in range(n):
            j = (i + 1) % n; o = (math.cos(2 * math.pi * (i + 0.5) / n), math.sin(2 * math.pi * (i + 0.5) / n), 0.0); dm.poly_n([A[i], A[j], B[j], B[i]], Z if prof[k][1] == prof[k + 1][1] else (mul(o, -1) if prof[k + 1][1] < prof[k][1] else o), m)
    dm.poly_n(R[-1], Z, "IW_Bldg_SteelDark")
    for i in range(r.randint(1, 3)):
        x, y = r.uniform(-0.045, 0.045), r.uniform(-0.04, 0.04); lx, ly = x * 1.5 + r.uniform(-0.03, 0.03), y * 1.2
        c = r.choice(("IW_Bldg_FabricWhite", "IW_Bldg_FabricBlue", "IW_Bldg_SteelDark", "IW_Bldg_FabricGrey", "IW_Bldg_SteelBrown", "IW_Bldg_SteelDark")); at = lambda t: F.P(a + x + (lx - x) * t, z + 0.06 + 0.80 * t, d + y + (ly - y) * t)
        for t0, t1, q0, q1 in ((0.0, 0.30, 0.012, 0.026), (0.30, 0.70, 0.026, 0.017)):                                        # the furled cloth
            A, B = [[add(at(t), add(mul(F.r, q * math.cos(k * math.pi / 3)), mul(F.n, q * math.sin(k * math.pi / 3)))) for k in range(6)] for t, q in ((t0, q0), (t1, q1))]
            for k in range(6):
                j = (k + 1) % 6; dm.poly_n([A[k], A[j], B[j], B[k]], add(mul(F.r, math.cos((k + 0.5) * math.pi / 3)), mul(F.n, math.sin((k + 0.5) * math.pi / 3))), c)
        top = at(1.0); s = r.choice((-1, 1)); lay_pipe(dm, [at(0.68), top], 0.005, STEEL, 4)
        lay_pipe(dm, [top, add(top, (0, 0, 0.050)), add(top, add(mul(F.r, 0.022 * s), (0, 0, 0.078))), add(top, add(mul(F.r, 0.052 * s), (0, 0, 0.066))), add(top, add(mul(F.r, 0.056 * s), (0, 0, 0.025)))], 0.0085, r.choice(("IW_Bldg_SteelBrown", "IW_Bldg_SteelDark", "IW_Bldg_FabricWhite")), 5, caps=(False, True))


def intercom(dm, F, a, z):
    """Door station 99 x 131 with camera, loudspeaker slits and button; on older houses only the bell push. z = lower edge."""
    old = CTX.era in ("s40",) or CTX.era == "s50" and own_rng("bell").random() < 0.35
    if old:
        bevel_slab(dm, F, a - 0.032, a + 0.032, z + 0.02, z + 0.115, 0.0, 0.018, "IW_Bldg_F8Beige", bev=0.006); disc(dm, F, a, z + 0.055, 0.018, 0.024, 0.013, "IW_Bldg_SteelDark"); return
    m = own_rng("bell", "colour").choice((STEEL, "IW_Bldg_F8Beige", BLACK if CTX.era in ("h10", "r1") else STEEL)); bevel_slab(dm, F, a - 0.048, a + 0.048, z, z + 0.132, 0.0, 0.026, m, bev=0.005)
    bevel_slab(dm, F, a - 0.036, a + 0.036, z + 0.076, z + 0.120, 0.026, 0.031, "IW_Bldg_SteelDark", bev=0.004); disc(dm, F, a - 0.012, z + 0.098, 0.031, 0.034, 0.011, "IW_Bldg_SteelGrey", 8, 0.008)
    for k in range(3):
        frect(dm, F, a - 0.030, a + 0.002, z + 0.034 + 0.009 * k, z + 0.037 + 0.009 * k, 0.0295, "IW_Bldg_SteelDark")
    fbox(dm, F, a + 0.010, a + 0.034, z + 0.020, z + 0.056, 0.026, 0.030, "IW_Bldg_LampFrost")


def sandals(dm, F, a, z, d, r, turn=None):
    """A pair of garden sandals as they were stepped out of."""
    from bldg.fittings import turned_frame
    m = r.choice(("IW_Bldg_SteelBrown", "IW_Bldg_SteelDark", "IW_Bldg_F8Blue", "IW_Bldg_PlantLeafDark")); t0 = r.uniform(-0.35, 0.35) if turn is None else turn
    for s in (-1, 1):
        G = turned_frame(F, a + s * 0.058, d + r.uniform(-0.03, 0.03), t0 + r.uniform(-0.12, 0.12)); o = [(-0.036, -0.115), (0.036, -0.115), (0.044, 0.02), (0.046, 0.085), (0.022, 0.130), (-0.022, 0.130), (-0.040, 0.085), (-0.036, 0.02)]; P = lambda x, y, h: G.P(x, z + h, y)
        dm.poly_n([P(x, y, 0.028) for x, y in o], Z, m)
        for (x0, y0), (x1, y1) in zip(o, o[1:] + o[:1]):
            dm.poly_n([P(x0, y0, 0.0), P(x1, y1, 0.0), P(x1, y1, 0.028), P(x0, y0, 0.028)], add(mul(G.r, x0 + x1), mul(G.n, y0 + y1)), "IW_Bldg_SteelDark")
        A, B = [[(-0.046, y, 0.026), (-0.030, y, 0.062), (0.030, y, 0.064), (0.048, y, 0.026)] for y in (0.012, 0.090)]
        for i in range(3):
            q = [P(*A[i]), P(*A[i + 1]), P(*B[i + 1]), P(*B[i])]; dm.poly_n(q, Z, m); dm.poly_n(q, (0, 0, -1), m)


def broom(dm, F, a, z, d, r):
    """Straw broom leaning in the corner."""
    s = r.choice((-1, 1)); lay_pipe(dm, [F.P(a, z + 0.30, d), F.P(a + s * 0.10, z + 1.22, 0.030)], 0.010, r.choice(("IW_Bldg_F8Timber", "IW_Bldg_F8Blue", "IW_Bldg_PlantLeafDark")), 5, caps=(False, True))
    rows = [((0.022, 0.012), 0.36, 0.0), ((0.060, 0.024), 0.24, 0.004), ((0.115, 0.028), 0.0, 0.012)]; R = [[F.P(a - s * 0.01 + x, z + h, d + o + y) for x, y in ((-w, -t), (w, -t), (w, t), (-w, t))] for (w, t), h, o in rows]
    for A, B in zip(R[:-1], R[1:]):
        for i, n in enumerate((mul(F.n, -1), F.r, F.n, mul(F.r, -1))):
            j = (i + 1) % 4; dm.poly_n([A[i], A[j], B[j], B[i]], n, "IW_Bldg_F8Straw")


def crate(dm, F, a, z, d, r):
    """Empty plastic bottle crate, turned over as a step or a shelf."""
    m = r.choice(("IW_Bldg_F8Blue", "IW_Bldg_SteelBrown", "IW_Bldg_F8Beige")); w, D, h, t = 0.215, 0.36, 0.30, 0.016
    for y0, y1 in ((0.0, 0.10), (0.20, h)):
        fbox(dm, F, a - w, a + w, z + y0, z + y1, d, d + D, m, skip_back=False)
    for x in (-w, w - 0.05):
        for y in (d + 0.004, d + D - 0.054):
            fbox(dm, F, a + x + 0.002, a + x + 0.048, z + 0.10, z + 0.20, y, y + 0.05, m, skip_back=False, extra_skip=[Z, (0, 0, -1)])
    if r.random() < 0.5:
        pot_plant(dm, F, a - 0.05, z + h, d + D / 2, r)


def pail(dm, F, a, z, d, r):
    """Round plastic refuse bin with its lid and handles."""
    m = r.choice(("IW_Bldg_F8Blue", "IW_Bldg_SteelGrey", "IW_Bldg_PlantLeafDark", "IW_Bldg_F8Blue")); n = 12; c = F.P(a, z, d); k = r.uniform(0.88, 1.05)
    prof = ((0.165, 0.0), (0.200, 0.40), (0.212, 0.40), (0.212, 0.425), (0.170, 0.462), (0.055, 0.470), (0.050, 0.492), (0.0, 0.492)); R = [[(c[0] + q * k * math.cos(2 * math.pi * i / n), c[1] + q * k * math.sin(2 * math.pi * i / n), z + zz * k) for i in range(n)] for q, zz in prof]
    for t, (A, B) in enumerate(zip(R[:-1], R[1:])):
        for i in range(n):
            j = (i + 1) % n; o = (math.cos(2 * math.pi * (i + 0.5) / n), math.sin(2 * math.pi * (i + 0.5) / n), 0.0); q = [A[i], A[j], B[j], B[i]] if t < len(prof) - 2 else [A[i], A[j], B[0]]
            dm.poly_n(q, (0, 0, -1) if t == 1 else (o if t in (0, 2, 5) else norm(add(o, (0, 0, 3.0)))), m)
    for s in (-1, 1):
        p = lambda q, zz: add(F.P(a, z + zz * k, d), mul(F.r, s * q * k)); lay_pipe(dm, [add(p(0.190, 0.34), mul(F.n, -0.05)), add(p(0.225, 0.33), mul(F.n, -0.045)), add(p(0.225, 0.33), mul(F.n, 0.045)), add(p(0.190, 0.34), mul(F.n, 0.05))], 0.007, m, 4)


def door_mat(dm, F, a, z, d0, d1, r):
    m = r.choice(("IW_Bldg_SteelBrown", "IW_Bldg_PlantLeafDark", "IW_Bldg_SteelDark", "IW_Bldg_F8Straw")); t = r.uniform(-0.05, 0.05)
    from bldg.fittings import turned_frame
    G = turned_frame(F, a, (d0 + d1) / 2, t); h = (d1 - d0) / 2 - 0.015; q = lambda w, y, zz: [G.P(-w, z + zz, -y), G.P(w, z + zz, -y), G.P(w, z + zz, y), G.P(-w, z + zz, y)]; A, B, C = q(0.31, h, 0.0), q(0.305, h - 0.005, 0.010), q(0.275, h - 0.032, 0.013)
    for i, n in enumerate((mul(G.n, -1), G.r, G.n, mul(G.r, -1))):
        j = (i + 1) % 4; dm.poly_n([A[i], A[j], B[j], B[i]], n, "IW_Bldg_SteelDark"); dm.poly_n([B[i], B[j], C[j], C[i]], Z, "IW_Bldg_SteelDark")
    dm.poly_n(C, Z, m)


# =============================================================================================== roofs over a door
def _off_poles(F, c0, c1, a, z, depth):
    for fa, fd, rr in poles_on(F, c0, c1, z, depth):          # keep off a pole in front of the door
        if fa < a: c0 = max(c0, fa + rr + 0.05)
        else: c1 = min(c1, fa - rr - 0.05)
    return c0, c1


def porch_roof(mb, F, a0, a1, z, depth, mat):
    """Small tiled roof over the door of an older house: slope on a purlin and rafters, barge boards, two shaped brackets."""
    dm = dmb(mb); tm = "IW_Bldg_F8Timber"
    for fa, fd, rr in poles_on(F, a0, a1, z, depth + 0.05):
        if fa < (a0 + a1) / 2: a0 = max(a0, fa + rr + 0.05)
        else: a1 = min(a1, fa - rr - 0.05)
    top = [F.P(a0, z, depth), F.P(a1, z, depth), F.P(a1, z + 0.30, 0.0), F.P(a0, z + 0.30, 0.0)]
    extrude_down(mb, top, 0.055, mat, slope_basis(top), lambda i: True); g = 0.30 / depth
    fbox(dm, F, a0 + 0.02, a1 - 0.02, z - 0.115, z - 0.045, depth - 0.16, depth - 0.10, tm, skip_back=False)
    n = max(3, int((a1 - a0) / 0.36))
    for k in range(n + 1):                                    # rafters under the slope
        x = a0 + 0.03 + (a1 - a0 - 0.10) * k / n; P = [F.P(x, z - 0.062 + g * 0.02, depth - 0.02), F.P(x, z - 0.062 + 0.30, 0.0), F.P(x, z - 0.105 + 0.30, 0.0), F.P(x, z - 0.105 + g * 0.02, depth - 0.02)]; Q = [add(p, mul(F.r, 0.040)) for p in P]
        dm.poly_n(P, mul(F.r, -1), tm); dm.poly_n(Q, F.r, tm); dm.poly_n([P[2], Q[2], Q[3], P[3]], (0, 0, -1), tm); dm.poly_n([P[0], Q[0], Q[3], P[3]], F.n, tm)
    for aa in (a0 + 0.12, a1 - 0.12):
        fbox(dm, F, aa - 0.032, aa + 0.032, z - 0.56, z + 0.10, 0.0, 0.055, tm)
        fbox(dm, F, aa - 0.030, aa + 0.030, z - 0.175, z - 0.115, 0.055, depth - 0.06, tm)
        P = [(z - 0.52, 0.055), (z - 0.40, 0.055), (z - 0.175, depth * 0.55), (z - 0.175, depth * 0.72)]; mid = [(z - 0.33, depth * 0.36), (z - 0.29, depth * 0.24)]
        for x, s in ((aa - 0.022, -1), (aa + 0.022, 1)):
            for q in ([P[0], mid[0], mid[1], P[1]], [mid[0], P[3], P[2], mid[1]]):
                dm.poly_n([F.P(x, zz, dd) for zz, dd in q], mul(F.r, s), tm)
        for u, w in ((P[0], mid[0]), (mid[0], P[3]), (P[1], mid[1]), (mid[1], P[2])):
            up = u in (P[1], mid[1]); dm.poly_n([F.P(aa - 0.022, *u), F.P(aa + 0.022, *u), F.P(aa + 0.022, *w), F.P(aa - 0.022, *w)], add(mul(F.n, -1.0 if up else 1.0), (0, 0, 0.8 if up else -0.8)), tm)


def canopy_kind(r, back=False):
    e = CTX.era
    if back:
        return r.choice({"s40": ("tin", "tin", "poly", "wave"), "s50": ("sheet", "tin", "poly", "wave"), "h1": ("sheet", "poly", "hood", "sheet")}.get(e, ("sheet", "hood", "plate", "poly")))
    return r.choice({"s40": ("tin", "tin", "wave", "slab"), "s50": ("tin", "slab", "sheet", "poly"), "h1": ("sheet", "slab", "poly")}.get(e, ("plate", "plate", "sheet", "slab")))


def canopy(mb, F, c0, c1, z, depth, kind, r, mat=None):
    """Roof over a door between c0 and c1; z = its lower edge at the front, depth = how far it stands out (never more: poles and cars are close). Kinds:
    tin     sheet metal with standing seams over a timber frame, two wooden struts, 1955 to 1985
    wave    corrugated plastic on an iron frame
    sheet   folded sheet steel hood with end plates (霧除け)
    slab    concrete slab with a drip groove and a metal edge
    poly    curved polycarbonate sheet on two or three cast brackets
    plate   thin aluminium plate, two tie rods, since 2000
    hood    short moulded hood over a back door"""
    dm = dmb(mb); w = c1 - c0; tm = "IW_Bldg_F8Timber"; T_ = lambda pts, n, m: dm.poly_n(pts, n, m)

    def shell(front, back, t, m, under):
        """Sloping sheet from (z, d) front to back with its underside and edges."""
        (zf, df), (zb, db) = front, back; n = norm(add(mul(F.n, zb - zf), (0, 0, df - db)))
        A = [F.P(c0, zf, df), F.P(c1, zf, df), F.P(c1, zb, db), F.P(c0, zb, db)]; B = [sub(p, (0, 0, t)) for p in A]; T_(A, n, m); T_(B, mul(n, -1), under); T_([A[0], A[1], B[1], B[0]], F.n, m); T_([A[1], A[2], B[2], B[1]], F.r, m); T_([A[0], A[3], B[3], B[0]], mul(F.r, -1), m)
        return n
    if kind in ("tin", "wave"):
        rise = 0.16 if kind == "tin" else 0.13; m = mat or (r.choice((GALV, "IW_Bldg_SteelBrown", "IW_Bldg_F8Rust", "IW_Bldg_PipeGrey")) if kind == "tin" else r.choice(("IW_Bldg_F8Beige", "IW_Bldg_F8White", "IW_Bldg_FabricBlue")))
        n = shell((z + 0.055, depth), (z + 0.055 + rise, 0.0), 0.006, m, tm if kind == "tin" else m); k = max(2, int(w / (0.30 if kind == "tin" else 0.078)))
        for i in range(k + 1):                                # seams, or the ribs of the wave
            x = c0 + 0.006 + (w - 0.012) * i / k; b, h = (0.006, 0.020) if kind == "tin" else (0.020, 0.011); P = [F.P(x + s * b, z + 0.055 + (rise if e else 0.0), 0.0 if e else depth) for e in (0, 1) for s in (-1, 1)]; U = [add(F.P(x, z + 0.055 + (rise if e else 0.0), 0.0 if e else depth), mul(n, h)) for e in (0, 1)]
            T_([P[0], U[0], U[1], P[2]], add(mul(F.r, -1), mul(n, 0.5)), m); T_([P[1], U[0], U[1], P[3]], add(F.r, mul(n, 0.5)), m); T_([P[0], P[1], U[0]], F.n, m)
        bm = tm if kind == "tin" else r.choice((GALV, "IW_Bldg_SteelGrey")); t = 0.045 if kind == "tin" else 0.028
        fbox(dm, F, c0 + 0.01, c1 - 0.01, z, z + 0.048, depth - 0.012 - t, depth - 0.012, bm, skip_back=False)
        for x in ((c0 + 0.05, c1 - 0.05) if w < 1.9 else (c0 + 0.05, (c0 + c1) / 2, c1 - 0.05)):
            fbox(dm, F, x - t / 2, x + t / 2, z, z + 0.048, 0.0, depth - 0.012 - t, bm)
            a, b = F.P(x, z - 0.36, 0.008), F.P(x, z + 0.004, depth * 0.72); pipe4(dm, a, b, t * 0.8, bm)
            fbox(dm, F, x - t * 0.6, x + t * 0.6, z - 0.42, z, 0.0, 0.020, bm)
    elif kind == "sheet":
        m = mat or r.choice(("IW_Bldg_SteelGrey", "IW_Bldg_Fascia", "IW_Bldg_FasciaBrown", GALV)); zt = z + 0.135; P = [(z, depth), (z + 0.030, depth), (z + 0.055, depth - 0.035), (zt, 0.0)]
        for (z0, d0), (z1, d1) in zip(P[:-1], P[1:]):
            T_([F.P(c0, z0, d0), F.P(c1, z0, d0), F.P(c1, z1, d1), F.P(c0, z1, d1)], add(mul(F.n, z1 - z0), (0, 0, d0 - d1)), m)
        for x, s in ((c0, -1), (c1, 1)):
            q = [F.P(x, z, 0.0), *[F.P(x, zz, dd) for zz, dd in P]]; T_(q, mul(F.r, s), m); T_([add(p, mul(F.r, -s * 0.004)) for p in q], mul(F.r, -s), m)
        T_([F.P(c0, z + 0.022, 0.0), F.P(c1, z + 0.022, 0.0), F.P(c1, z + 0.022, depth - 0.004), F.P(c0, z + 0.022, depth - 0.004)], (0, 0, -1), m); T_([F.P(c0, z, depth - 0.004), F.P(c1, z, depth - 0.004), F.P(c1, z + 0.022, depth - 0.004), F.P(c0, z + 0.022, depth - 0.004)], mul(F.n, -1), m)
        fbox(dm, F, c0 - 0.004, c1 + 0.004, zt - 0.004, zt + 0.035, 0.0, 0.014, m)                                                # flashing on the wall
    elif kind == "slab":
        m = "IW_Bldg_F8Concrete"; t = 0.085; fbox(dm, F, c0, c1, z, z + t, 0.0, depth, m, extra_skip=[(0, 0, -1)]); g = 0.06
        for x0, x1, d0, d1, zz in ((c0, c1, 0.0, depth - g - 0.02, z), (c0, c1, depth - g, depth, z), (c0, c1, depth - g - 0.02, depth - g, z + 0.012)):                             # soffit with its drip groove
            T_([F.P(x0, zz, d0), F.P(x1, zz, d0), F.P(x1, zz, d1), F.P(x0, zz, d1)], (0, 0, -1), "IW_Bldg_Soffit" if zz == z else "IW_Bldg_SteelDark")
        for dd, s in ((depth - g - 0.02, 1), (depth - g, -1)):
            T_([F.P(c0, z, dd), F.P(c1, z, dd), F.P(c1, z + 0.012, dd), F.P(c0, z + 0.012, dd)], mul(F.n, s), m)
        fbox(dm, F, c0 - 0.008, c1 + 0.008, z + t - 0.030, z + t + 0.014, depth - 0.02, depth + 0.004, SILVER, skip_back=False)
        x = c1 - 0.10; lay_pipe(dm, [F.P(x, z + 0.045, depth), F.P(x, z + 0.040, depth + 0.045)], 0.016, "IW_Bldg_PipeGrey", 6, caps=(False, True))                                  # water spout
    elif kind == "poly":
        arc = [(z + 0.02, depth), (z + 0.085, depth * 0.80), (z + 0.135, depth * 0.52), (z + 0.155, depth * 0.22), (z + 0.150, 0.0)]; m = "IW_Bldg_F8White" if r.random() < 0.35 else "IW_Bldg_FabricGrey"; bm = r.choice((SILVER, BRONZE, IVORY)); poly = "IW_Bldg_Polycarbonate" if "IW_Bldg_Polycarbonate" in MATERIALS else m
        for (z0, d0), (z1, d1) in zip(arc[:-1], arc[1:]):
            q = [F.P(c0, z0, d0), F.P(c1, z0, d0), F.P(c1, z1, d1), F.P(c0, z1, d1)]; n = norm(add(mul(F.n, z1 - z0), (0, 0, d0 - d1))); T_(q, n, poly); T_([sub(p, mul(n, 0.005)) for p in q], mul(n, -1), poly)
        fbox(dm, F, c0 - 0.004, c1 + 0.004, z + 0.004, z + 0.030, depth - 0.004, depth + 0.010, bm, skip_back=False); fbox(dm, F, c0 - 0.004, c1 + 0.004, z + 0.140, z + 0.182, 0.0, 0.032, bm)
        for x in ((c0 + 0.05, c1 - 0.05) if w < 1.7 else (c0 + 0.05, (c0 + c1) / 2, c1 - 0.05)):
            fbox(dm, F, x - 0.020, x + 0.020, z - 0.21, z + 0.140, 0.0, 0.030, bm)
            for (z0, d0), (z1, d1) in zip(arc[:-1], arc[1:]):
                for s in (-1, 1):
                    T_([F.P(x + s * 0.012, z0 - 0.007, d0), F.P(x + s * 0.012, z1 - 0.007, max(d1, 0.03)), F.P(x + s * 0.012, z1 - 0.045, max(d1, 0.03)), F.P(x + s * 0.012, z0 - 0.022, d0)], mul(F.r, s), bm)
                T_([F.P(x - 0.012, z0 - 0.022, d0), F.P(x + 0.012, z0 - 0.022, d0), F.P(x + 0.012, z1 - 0.045, max(d1, 0.03)), F.P(x - 0.012, z1 - 0.045, max(d1, 0.03))], (0, 0, -1), bm)
            lay_pipe(dm, [F.P(x, z - 0.17, 0.028), F.P(x, z - 0.05, depth * 0.30), F.P(x, z + 0.045, depth * 0.62)], 0.011, bm, 6)
    elif kind == "plate":
        m = mat or r.choice((BLACK, SILVER, BRONZE)); t = 0.045; bevel_slab(dm, F, c0, c1, z, z + t, 0.0, depth, m, bev=0.008); fbox(dm, F, c0 - 0.006, c1 + 0.006, z - 0.012, z + t + 0.016, 0.0, 0.030, m)
        for x in (c0 + 0.16, c1 - 0.16):
            if wall_free(mb, F, x, z + 0.50):
                lay_pipe(dm, [F.P(x, z + 0.50, 0.0), F.P(x, z + t, depth * 0.74)], 0.007, STEEL, 5); disc(dm, F, x, z + 0.50, 0.0, 0.012, 0.026, STEEL)
    else:
        m = mat or r.choice(("IW_Bldg_F8White", "IW_Bldg_F8Beige", "IW_Bldg_SteelBrown")); P = [(z, depth), (z + 0.05, depth * 0.99), (z + 0.125, depth * 0.80), (z + 0.165, depth * 0.42), (z + 0.175, 0.0)]; e = 0.05
        for (z0, d0), (z1, d1) in zip(P[:-1], P[1:]):
            T_([F.P(c0 + e, z0, d0), F.P(c1 - e, z0, d0), F.P(c1 - e, z1, d1), F.P(c0 + e, z1, d1)], add(mul(F.n, z1 - z0), (0, 0, d0 - d1)), m)
            for s, x0, x1 in ((-1, c0 + e, c0), (1, c1 - e, c1)):
                T_([F.P(x0, z0, d0), F.P(x0, z1, d1), F.P(x1, z1 - 0.045 if z1 - 0.045 > z else z, max(0.0, d1 - 0.03)), F.P(x1, z, max(0.0, d0 - 0.03))], add(mul(F.r, s), (0, 0, 0.7)), m)
        T_([F.P(c0, z + 0.002, 0.0), F.P(c1, z + 0.002, 0.0), F.P(c1 - e, z + 0.002, depth), F.P(c0 + e, z + 0.002, depth)], (0, 0, -1), m)


def wall_free(mb, F, a, z):
    return 0.1 < a < F.L - 0.1 and not any(h[0] - 0.06 < a < h[1] + 0.06 and h[2] - 0.06 < z < h[3] + 0.06 for h in holes_on(mb, F))


# =============================================================================================== steps and the porch floor
def _tiled(mb, F, pts, n, mat, k):
    """Face with tiles laid along the wall; k = how many times closer than the 300 mm tile."""
    o = F.o; uvs = []
    for p in pts:
        q = sub(p, o); a, d = q[0] * F.r[0] + q[1] * F.r[1], q[0] * F.n[0] + q[1] * F.n[1]; uvs.append((a * k, (d if abs(n[2]) > 0.5 else p[2]) * k) if abs(n[2]) > 0.5 or abs(n[0] * F.r[0] + n[1] * F.r[1]) < 0.5 else (d * k, p[2] * k))
    mb.poly_n(pts, n, mat, uvs)


def tile_block(mb, F, a0, a1, z0, z1, d1, mat, k, nose, edges=("front",), d0=0.0, worn=None):
    """Block of tiled concrete against the wall: tread, risers, sides; along `edges` (front, left, right) a course of nosing tiles 60 mm wide with a rounded, slightly
    overhanging edge."""
    w, o, c = 0.060, 0.006, 0.010; f, l, r = ("front" in edges and nose), ("left" in edges and nose), ("right" in edges and nose); P = F.P
    A0, A1, D1 = a0 + (w if l else 0), a1 - (w if r else 0), d1 - (w if f else 0)
    _tiled(mb, F, [P(A0, z1, d0), P(A1, z1, d0), P(A1, z1, D1), P(A0, z1, D1)], Z, mat, k)
    if f:                                                    # profile of the edge: tread, round, lip, back under
        q = [(D1, z1), (d1 + o - c, z1), (d1 + o, z1 - c), (d1 + o, z1 - 0.032), (d1, z1 - 0.032)]
        for (e0, y0), (e1, y1) in zip(q[:-1], q[1:]):
            mb.poly_n([P(a0, y0, e0), P(a1, y0, e0), P(a1, y1, e1), P(a0, y1, e1)], add(mul(F.n, y0 - y1), (0, 0, e1 - e0)) if e1 >= e0 else (0, 0, -1), nose)
        for x, s in ((a0, -1), (a1, 1)):
            mb.poly_n([P(x, y, e) for e, y in q] + [P(x, z1 - 0.032, D1)], mul(F.r, s), nose)
    for on, x, s in ((l, a0, -1), (r, a1, 1)):
        if on:
            q = [(x - s * w, z1), (x + s * (o - c), z1), (x + s * o, z1 - c), (x + s * o, z1 - 0.032), (x, z1 - 0.032)]; e = D1
            for (e0, y0), (e1, y1) in zip(q[:-1], q[1:]):
                mb.poly_n([P(e0, y0, d0), P(e0, y0, e), P(e1, y1, e), P(e1, y1, d0)], add(mul(F.r, s * (y0 - y1)), (0, 0, abs(e1 - e0))) if y1 < y0 or abs(e1 - x) > abs(e0 - x) - 1e-9 and s * (e1 - e0) >= 0 else (0, 0, -1), nose)
    lip = 0.032 if nose else 0.0
    _tiled(mb, F, [P(a0, z0, d1), P(a1, z0, d1), P(a1, z1 - (lip if f else 0), d1), P(a0, z1 - (lip if f else 0), d1)], F.n, mat, k)
    for on, x, s in ((l, a0, -1), (r, a1, 1)):
        t = z1 - (lip if on else 0); _tiled(mb, F, [P(x, z0, d0), P(x, z0, d1), P(x, t, d1), P(x, t, d0)] if not (f and not on) else [P(x, z0, d0), P(x, z0, d1), P(x, z1 - lip, d1), P(x, z1 - lip, D1), P(x, z1, D1), P(x, z1, d0)], mul(F.r, s), mat, k)


def entrance(mb, F, a, base, style, wm, lim, roof_mat=None, sside=0, landing=0.35, steps=0.0, inner=None, slab=False, hood=True):
    """Recessed porch around the door at a; lim = (a0, a1) free part of the front wall. Returns True when it was built (else the caller sets a plain
    door). sside / landing: as in buildings.door (steps along the wall where a car or a narrow passage is in front)."""
    r = own_rng("entrance"); era = CTX.era or "h1"
    old = style == "slide"
    aw = min(lim[1] - lim[0], 1.80 if old else r.choice((1.60, 1.75, 1.90)))
    if aw < (1.50 if old else 1.22):
        return False
    a0 = min(max(lim[0], a - aw / 2), lim[1] - aw); a1 = a0 + aw
    hs, dp = (2.16, 0.80) if old else ((2.30, 0.95) if slab else (2.24, 0.88))
    if not cut(mb, F, a0, a1, base, base + hs):
        return False
    STAT["porches"] += 1
    dm = dmb(mb)
    F2 = Fa(F.P(0.0, 0.0, -dp), F.r, F.n, F.L)
    wi = inner or wm
    p, q = F2.P(a0, 0.0), F2.P(a1, 0.0)
    wallq(mb, (p[0], p[1]), (q[0], q[1]), base, base + hs, wi)
    mb.poly_n([F.P(a0, base, 0), F.P(a0, base, -dp), F.P(a0, base + hs, -dp), F.P(a0, base + hs, 0)], F.r, wm)
    mb.poly_n([F.P(a1, base, 0), F.P(a1, base, -dp), F.P(a1, base + hs, -dp), F.P(a1, base + hs, 0)], mul(F.r, -1), wm)
    mb.poly_n([F.P(a0, base + hs, 0), F.P(a1, base + hs, 0), F.P(a1, base + hs, -dp), F.P(a0, base + hs, -dp)], (0, 0, -1), "IW_Bldg_Soffit")
    # tiles: 100 mm red-brown before 1990, 150 mm in between, 300 mm grey since 2000
    k = {"s40": 3, "s50": r.choice((3, 3, 2)), "h1": r.choice((3, 2, 1))}.get(era, 1); red = era in ("s40", "s50") and r.random() < 0.8 or era == "h1" and r.random() < 0.5
    tile, nose = ("IW_Bldg_PorchTile", "IW_Bldg_F8Nosing") if red and not slab else ("IW_Bldg_PorchTileGrey", "IW_Bldg_F8NosingGrey")
    _tiled(mb, F, [F.P(a0, base + 0.006, 0.0), F.P(a1, base + 0.006, 0.0), F.P(a1, base + 0.006, -dp), F.P(a0, base + 0.006, -dp)], Z, tile, k)
    for x0, x1, G in ((a0, a1, F2),):                                                            # a course of tiles turned up at the wall
        t = 0.10 if k > 1 else 0.075; _tiled(dm, G, [G.P(x0, base, 0.010), G.P(x1, base, 0.010), G.P(x1, base + t, 0.010), G.P(x0, base + t, 0.010)], G.n, tile, k); dm.poly_n([G.P(x0, base + t, 0.0), G.P(x1, base + t, 0.0), G.P(x1, base + t, 0.010), G.P(x0, base + t, 0.010)], Z, tile)
    # edge of the opening: a slim trim on siding and panels, a drip under the lintel
    fbox(dm, F, a0 - 0.02, a1 + 0.02, base + hs - 0.012, base + hs + 0.018, -0.02, 0.022, "IW_Bldg_SteelGrey", skip_back=False)
    # door in the back wall
    if old:
        w = min(1.66, aw - 0.14); c = (a0 + a1) / 2
        doorset(mb, F2, c, w, 2.02, base, "slide", r, pair=True)
        d0, d1 = c - w / 2 - 0.06, c + w / 2 + 0.06
    else:
        w = 0.90
        sl = 0.26 if aw >= 1.55 else 0.0
        sg = 1 if (a0 + a1) / 2 > a else -1
        need = w + 0.12 + (sl + 0.05 if sl else 0.0)
        c = min(max(a, a0 + 0.10 + w / 2 + 0.06 + (sl + 0.05 if sl and sg < 0 else 0)), a1 - 0.10 - w / 2 - 0.06 - (sl + 0.05 if sl and sg > 0 else 0))
        if need > aw - 0.2:
            sl = 0.0; c = min(max(a, a0 + 0.10 + w / 2 + 0.06), a1 - 0.10 - w / 2 - 0.06)
        doorset(mb, F2, c, w, 2.08, base, style, r, "IW_Bldg_SteelDark" if slab else ("IW_Bldg_SteelBrown" if style == "carved" else "IW_Bldg_AluFrame"),
                side=sl, side_at=sg)
        d0 = c - w / 2 - 0.06 - (sl + 0.05 if sl and sg < 0 else 0); d1 = c + w / 2 + 0.06 + (sl + 0.05 if sl and sg > 0 else 0)
    # steps: the porch floor is the landing now, so they stay nearer to the wall than before
    s0, s1 = a0 - 0.06, a1 + 0.06
    if steps > 0.05 and sside:
        n = max(1, int(round(steps / 0.16))); rise = steps / n; out = "right" if sside > 0 else "left"
        tile_block(mb, F, s0, s1, 0.0, base, landing, tile, k, nose, ("front", out) if n > 1 else ("front",))
        for i in range(1, n):
            e = s1 + 0.30 * (i - 1) if sside > 0 else s0 - 0.30 * i
            tile_block(mb, F, e, e + 0.30, 0.0, base - i * rise, landing, tile, k, nose, ("front", out))
    else:
        n = max(1, int(round(base / 0.16))); rise = base / n; tread, front = 0.30, 0.14
        for p0, p1, pd in props_on(F, s0 - 0.03, s1 + 0.03, front + tread * (n - 1) + 0.03):       # a bicycle or a hose stands there: the steps make room
            if p0 - 0.09 > c + 0.50: s1 = min(s1, p0 - 0.09)
            elif p1 + 0.09 < c - 0.50: s0 = max(s0, p1 + 0.09)
            else: front, tread = min(front, max(0.03, pd - 0.04 - tread * (n - 1))), min(tread, max(0.0, (pd - 0.07) / max(1, n - 1)))
            STAT["steps_for_props"] = STAT.get("steps_for_props", 0) + 1
        for i in range(n):
            nw = 0.003 * i; dd = front + tread * (n - 1 - i) - (0.0 if tread else 0.004 * i); back = front + tread * (n - 2 - i) - (0.0 if tread else 0.004 * (i + 1)) if i < n - 1 else 0.0
            tile_block(mb, F, s0 + nw, s1 - nw, 0.0 if i == 0 else i * rise, (i + 1) * rise, dd, tile, k, nose if dd - back > 0.08 else None, ("front",), d0=max(0.0, back - 0.002) if i < n - 1 else 0.0)
            if i < n - 1 and back > 0.004:                                                       # the sides under the upper steps
                for x, s in ((s0 + nw, -1), (s1 - nw, 1)):
                    _tiled(mb, F, [F.P(x, i * rise, 0.0), F.P(x, i * rise, back - 0.002), F.P(x, (i + 1) * rise, back - 0.002), F.P(x, (i + 1) * rise, 0.0)], mul(F.r, s), tile, k)
    if not hood:                    # a lower roof or the floor above covers the door already (forms of type A)
        pass
    elif old:
        porch_roof(mb, F, a0 - 0.28, a1 + 0.28, base + hs + 0.12, 0.72, roof_mat); hung(F).append((a0 - 0.28, a1 + 0.28, base + hs - 0.44, base + hs + 0.50))
    elif not slab and r.random() < 0.6:
        z = base + hs + 0.10
        c0, c1 = _off_poles(F, a0 - 0.12, a1 + 0.12, a, z, 0.6)
        hung(F).append((c0, c1, z - 0.42, z + 0.30)); canopy(mb, F, c0, c1, z, 0.52, {"s40": "sheet", "s50": r.choice(("sheet", "slab", "tin")), "h1": r.choice(("sheet", "slab", "plate"))}.get(era, "plate"), r)
    # lamp (same two draws of the U2 row as buildings.porch_lamp): on the back wall beside the door, else in the soffit
    if fill_on():
        V().random()
        for x in (d1 + 0.10, d0 - 0.10):
            if a0 + 0.08 < x < a1 - 0.08:
                lamp_box(dm, F2, x, base + 1.62); break
        else:
            lamp_box(dm, F2, (a0 + a1) / 2, base + hs, down=True)
    # what stands there
    door_mat(dm, F2, c + r.uniform(-0.03, 0.03), base + 0.006, 0.14, 0.55, r)
    corner = [(a0 + 0.13, 0.16), (a1 - 0.13, 0.16)] if old else [((a0 + 0.13) if c > (a0 + a1) / 2 else (a1 - 0.13), 0.20)]
    r.shuffle(corner)
    if r.random() < 0.8:
        x, dd = corner[0]
        umbrella_stand(dm, F2, x, base + 0.006, dd if dp - dd > 0.2 else 0.2, r)
    if r.random() < 0.75:
        x = (a0 + 0.15) if corner[0][0] > (a0 + a1) / 2 else (a1 - 0.15)
        pot_plant(dm, F2, x, base + 0.006, dp - 0.20, r)
        if r.random() < 0.5:
            pot_plant(dm, F2, x, base + 0.006, dp - 0.50, r)
    if r.random() < 0.40:
        x = c + r.choice((-1, 1)) * r.uniform(0.30, 0.45); x = min(max(x, a0 + 0.33), a1 - 0.33); sandals(dm, F2, x, base + 0.006, 0.66 if abs(x - c) < 0.42 else 0.36, r)
    if old and r.random() < 0.35 or era == "h1" and r.random() < 0.15:
        x = corner[0][0] + (0.17 if corner[0][0] < c else -0.17); broom(dm, F2, x, base + 0.006, 0.17, r)
    for x in (d1 + 0.09, d0 - 0.09):      # bell on the narrow wall beside the door, else on the front wall beside the porch
        if a0 + 0.06 < x < a1 - 0.06:
            intercom(dm, F2, x, base + 1.22); break
    else:
        x = a1 + 0.13 if lim[1] - a1 > 0.2 else a0 - 0.13
        if 0.08 < x < F.L - 0.08 and not any(h[0] - 0.08 < x < h[1] + 0.08 and h[2] < base + 1.4 < h[3] for h in holes_on(mb, F)):
            intercom(dm, F, x, base + 1.22); hung(F).append((x - 0.10, x + 0.10, base + 1.2, base + 1.55))
            bevel_slab(dm, F, x - 0.09, x + 0.09, base + 1.44, base + 1.53, 0.0, 0.014, "IW_Bldg_Nameplate", bev=0.004)       # blank on purpose
    return True


def door(mb, F, a, w, h, kind, z=0.0, canopy=True, steps=0.0, frame="IW_Bldg_AluFrame", side_steps=0, landing=0.35):
    """Entrance door in the flat wall (R§2.5). canopy: a roof of the period (canopy_kind) at 2.3-2.4 m, at most 0.85 deep; porch steps of 0.15-0.18 rise, tread 0.30.
    U1 round 2: side_steps = +1 / -1 turns the porch steps along the wall (a `landing` deep landing at the door, the risers
    stepping down towards +F.r / -F.r) where a parked car stands in front of the door; the canopy is cut back around a pole.
    kind = one of DOOR_CELLS or a tuple to choose from; the leaf with its handle comes from doorset."""
    r = own_rng("door", round(a, 2), round(F.n[0], 1), round(F.n[1], 1), round(z, 1))
    doorset(mb, F, a, w, h, z, kind if isinstance(kind, str) else r.choice(kind), r, frame)
    if canopy:
        zc = z + h + 0.22; c0, c1 = _off_poles(F, a - w / 2 - 0.4, a + w / 2 + 0.4, a, zc, 0.90)
        roof_over(mb, F, c0, c1, zc, 0.85, canopy_kind(r), r); hung(F).append((c0, c1, zc - 0.42, zc + 0.30))
    st, ns = "IW_Bldg_Stone", "IW_Bldg_F8Concrete"
    if steps > 0.05 and side_steps:
        YARD["side_steps"] += 1
        n = max(1, int(round(steps / 0.16))); rise = steps / n; l0, l1 = a - w / 2 - 0.15, a + w / 2 + 0.15; out = "right" if side_steps > 0 else "left"
        tile_block(mb, F, l0, l1, 0.0, steps, landing, st, 1.0, ns, ("front", out) if n > 1 else ("front",))
        for i in range(1, n):
            e = l1 + 0.30 * (i - 1) if side_steps > 0 else l0 - 0.30 * i
            tile_block(mb, F, e, e + 0.30, 0.0, steps - i * rise, landing, st, 1.0, ns, ("front", out))
    elif steps > 0.05:
        n = max(1, int(round(steps / 0.16))); rise = steps / n
        for i in range(n):
            nw = 0.003 * i; back = (n - 1 - i) * 0.30   # each higher step 3 mm narrower each side
            tile_block(mb, F, a - w / 2 - 0.3 + nw, a + w / 2 + 0.3 - nw, i * rise, (i + 1) * rise, (n - i) * 0.30, st, 1.0, ns, ("front",), d0=back)
            if back > 0:
                for x, s in ((a - w / 2 - 0.3 + nw, -1), (a + w / 2 + 0.3 - nw, 1)):
                    mb.poly_n([F.P(x, i * rise, 0.0), F.P(x, i * rise, back), F.P(x, (i + 1) * rise, back), F.P(x, (i + 1) * rise, 0.0)], mul(F.r, s), st)


roof_over = canopy      # door() has a switch of the same name


def back_door(mb, F, a, base, occ):
    """勝手口: back door 0.78 x 1.85 in an opening with a small roof of its own kind, block steps, a lamp, and what stands beside a kitchen door."""
    dm, v = dmb(mb), V()
    FILL["back_doors"] += 1
    v.random()      # (the old choice of the leaf: the U2 row stays in step)
    x = v.random(); r = own_rng("back door", round(a, 2)); old = CTX.era in ("s40", "s50")
    door(mb, F, a, 0.78, 1.85, "back" if r.random() < 0.9 else "flat", z=base, canopy=False, frame="IW_Bldg_AluFrame")
    zc = base + 1.85 + 0.16; v.random()
    roof_over(mb, F, a - 0.62, a + 0.62, zc, 0.45, canopy_kind(r, back=True), r)
    m = "IW_Bldg_F8Concrete"
    if base > 0.1:
        n = 1 if base < 0.3 else 2; form = r.random()
        if n == 1 or form < 0.45:                                 # cast steps
            for i in range(n):
                bevel_slab(mb, F, a - 0.45 + 0.003 * i, a + 0.45 - 0.003 * i, 0.0, base * (i + 1) / n - 0.01, 0.0, 0.32 * (n - i), "IW_Bldg_Concrete", bev=0.01)
        else:                                                     # a slab, and before it two concrete blocks laid flat, one a little askew
            bevel_slab(mb, F, a - 0.45, a + 0.45, 0.0, base - 0.01, 0.0, 0.32, "IW_Bldg_Concrete", bev=0.01); h = min(0.19, base / 2 - 0.01)
            for s in (-1, 1):
                x0 = a + s * 0.205 - 0.195; e = r.uniform(0.0, 0.025); bevel_slab(mb, F, x0, x0 + 0.39, 0.0, h, 0.33 + e, 0.62 + e * 0.5, m, bev=0.008)
                for q in (0.055, 0.155, 0.255):
                    frect(dm, F, x0 + q, x0 + q + 0.075, 0.035, h - 0.035, 0.624 + e * 0.5, "IW_Bldg_SteelDark")
    lamp_box(dm, F, a + (0.62 if v.random() < 0.5 else -0.62), zc - 0.30, lit_p=CTX.fill.get("back_lit", 0.3) if CTX.fill else 0.3, form="bulkhead" if old and r.random() < 0.6 else None)
    occ.append((a - 0.75, a + 0.75, 0.0, zc + 0.1)); hung(F).append((a - 0.75, a + 0.75, 0.0, zc + 0.1))
    if base > 0.1 and r.random() < 0.45:
        sandals(dm, F, a + r.uniform(-0.25, 0.25), base - 0.01, 0.17, r, turn=r.uniform(-0.2, 0.2))
    things = [(pail, 0.45, 0.24, 0.5), (crate, 0.45, 0.02, 0.35), (broom, 0.22, 0.10, 1.25), (pail, 0.45, 0.24, 0.5)]; r.shuffle(things); side = r.choice((-1, 1)); e = a + side * 0.80
    for fn, wd, dd, hh in things[:r.choice((0, 1, 1, 2, 2))]:
        c = e + side * wd / 2
        if is_free(mb, F, c - wd / 2, c + wd / 2, 0.0, hh, 0.0) and not any(True for _ in props_on(F, c - wd / 2, c + wd / 2, 0.5)) and not any(b[0] < c + wd / 2 and b[1] > c - wd / 2 and b[2] < hh for b in occ[:-1]):
            fn(dm, F, c, 0.0, dd, r); box = (c - wd / 2, c + wd / 2, 0.0, hh); hung(F).append(box); occ.append(box); e += side * (wd + 0.05)
