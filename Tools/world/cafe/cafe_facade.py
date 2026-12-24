"""cafe_facade.py - the upper floor of the café seen from the street (critic r3 4, FR-494). Owner: café modeller. It was one even tiled plane with
two windows, and since the title camera moved (FR-370) it is the largest light surface of the title picture. What 45 years put on such a wall:
rain-water head and downpipe, an air-conditioner on brackets with its duct and drain hose, the bracket of the service cable, window rails, a
kitchen vent, curtains and blinds of people, runs of rain, rust and soot. Local café frame (cafe_common), everything outside the walls of
cafe_geo.shell(), so nothing here changes an opening. Marks (transparent) go into their own object: no collider ("Decals"), 12 mm off the wall as
in buildings.py; closer sheets blacked out the bake behind them (P7)."""
import math

import cafe_common as C
from cafe_lib import add, box, cyl, mul, rod
from cafe_shapes import tube

ALU, WHITE, GREY, BLACK, BLIND = "IW_Cafe_AluFrame", "IW_Cafe_PlasticWhite", "IW_Cafe_SteelGrey", "IW_Cafe_SteelBlack", "IW_Cafe_Blind"
CABLE = (5.5065, 5.42)                 # where the layout ends the service drop (wire_drop_pref2_dollshop): (x, z) on the front
AC_X, AC_Z = 6.55, 4.22                # outdoor unit on the front, between the two windows (left edge of its middle, underside)


class Wall:
    """A wall face: P(a, d, z) with a along the wall (local x or y), d out of the wall."""
    def __init__(self, side):
        self.side = side

    def P(self, a, d, z):
        return {"front": (a, -d, z), "sw": (C.WIDTH + d, a, z), "back": (a, C.DEPTH + d, z)}[self.side]

    def n(self):
        return {"front": (0, -1, 0), "sw": (1, 0, 0), "back": (0, 1, 0)}[self.side]

    def box(self, mb, a0, a1, d0, d1, z0, z1, mat, hide=True, col=None):
        """hide: the face against the wall stays out."""
        p, q = self.P(a0, d0, z0), self.P(a1, d1, z1)
        t0, mb.tint = mb.tint, col
        box(mb, p[0], q[0], p[1], q[1], z0, z1, mat, skip={"front": "Y", "sw": "x", "back": "y"}[self.side] if hide else "")
        mb.tint = t0

    def quad(self, mb, a0, a1, d, z0, z1, mat, uv=None, col=None):
        q = [self.P(a0, d, z0), self.P(a1, d, z0), self.P(a1, d, z1), self.P(a0, d, z1)]
        mb.poly_n(q, self.n(), mat, uv=uv, col=col)

    def mark(self, dec, name, a, z1, w, h, d=0.012, flip=False):
        """A run of the wall marks atlas, its upper edge at z1."""
        import cafe_kits as K
        u0, v0, u1, v1 = K.marks(name)
        if flip:
            u0, u1 = u1, u0
        self.quad(dec, a - w / 2, a + w / 2, d, z1 - h, z1, "IW_Cafe_WallMarks", uv=[(u0, v0), (u1, v0), (u1, v1), (u0, v1)])


FRONT, SW, BACK = Wall("front"), Wall("sw"), Wall("back")


def downpipe(mb, W, a, z0, z1, foot=False):
    """Rain-water head under the parapet, a 75 mm pipe with clips; foot: an elbow over the ground, else it goes into what is below."""
    W.box(mb, a - 0.13, a + 0.13, 0.0, 0.17, z1 - 0.02, z1 + 0.16, GREY, col=(0.95, 0.94, 0.90))
    W.box(mb, a - 0.09, a + 0.09, 0.0, 0.13, z1 - 0.11, z1 - 0.02, GREY, col=(0.80, 0.79, 0.76))
    d = 0.062
    path = [W.P(a, d, z1 - 0.10), W.P(a, d, z0 + (0.14 if foot else 0.0))]
    if foot:
        path += [W.P(a, d + 0.02, z0 + 0.09), W.P(a, d + 0.10, z0 + 0.05)]
    mb.tint = (0.92, 0.91, 0.87); tube(mb, path, 0.0375, GREY, n=8, caps=False); mb.tint = None
    z = z1 - 0.6
    while z > z0 + 0.3:
        W.box(mb, a - 0.05, a + 0.05, 0.0, 0.108, z, z + 0.03, GREY, col=(0.55, 0.54, 0.52)); z -= 1.25


def outdoor_unit(mb, x, z):
    """0.80 x 0.29 x 0.60 m on two brackets; fan behind a guard; duct cover up to the hole in the wall; drain hose down onto the shop sign."""
    W = FRONT
    W.box(mb, x - 0.40, x + 0.40, 0.09, 0.38, z, z + 0.60, WHITE, hide=False, col=(0.93, 0.92, 0.88))
    W.box(mb, x - 0.41, x + 0.41, 0.08, 0.39, z + 0.60, z + 0.615, WHITE, hide=False, col=(0.80, 0.79, 0.76))
    fx, fz = x + 0.10, z + 0.31
    mb.tint = (0.75, 0.74, 0.71); cyl(mb, fx, fz, -0.384, -0.38, 0.245, WHITE, n=20, axis="y", caps=(True, False)); mb.tint = None
    cyl(mb, fx, fz, -0.386, -0.384, 0.225, "IW_Cafe_PlasticBlack", n=20, axis="y", caps=(True, False))
    for k in range(3):                                                   # guard: a hub and bars
        c, s = math.cos(math.pi * k / 3 + 0.3) * 0.225, math.sin(math.pi * k / 3 + 0.3) * 0.225
        rod(mb, (fx - c, -0.390, fz - s), (fx + c, -0.390, fz + s), 0.0045, ALU, n=4)
    for r in (0.09, 0.165):
        tube(mb, [(fx + r * math.cos(2 * math.pi * i / 12), -0.391, fz + r * math.sin(2 * math.pi * i / 12)) for i in range(12)], 0.004, ALU, n=3, closed=True)
    for a in (x - 0.30, x + 0.30):                                       # brackets: arm, strut
        W.box(mb, a - 0.02, a + 0.02, 0.0, 0.40, z - 0.04, z, GREY, col=(0.62, 0.61, 0.58))
        W.box(mb, a - 0.02, a + 0.02, 0.0, 0.012, z - 0.36, z, GREY, col=(0.62, 0.61, 0.58))
        rod(mb, (a, -0.012, z - 0.33), (a, -0.34, z - 0.04), 0.012, GREY, n=4)
    # duct cover from the valves up along the wall to the hole, drain hose with a bow
    e = x - 0.52
    W.box(mb, x - 0.46, x - 0.40, 0.16, 0.24, z + 0.10, z + 0.24, WHITE, hide=False, col=(0.70, 0.69, 0.66))
    tube(mb, [(x - 0.43, -0.20, z + 0.17), (e, -0.16, z + 0.16), (e, -0.05, z + 0.28)], 0.022, WHITE, n=6)
    W.box(mb, e - 0.04, e + 0.04, 0.0, 0.065, z + 0.26, z + 1.36, WHITE, col=(0.90, 0.88, 0.82))
    W.box(mb, e - 0.06, e + 0.06, 0.0, 0.08, z + 1.36, z + 1.50, WHITE, col=(0.90, 0.88, 0.82))
    mb.tint = (0.62, 0.61, 0.58)
    tube(mb, [(x + 0.18, -0.24, z), (x + 0.20, -0.22, z - 0.10), (x + 0.10, -0.12, z - 0.24), (x + 0.13, -0.05, C.FASCIA1 + 0.03), (x + 0.20, -0.17, C.FASCIA1 + 0.012)], 0.009, WHITE, n=5)
    mb.tint = None


def cable_bracket(mb):
    """Where the service drop from the pole arrives: a steel arm with two porcelain knobs, the cable in clips down into the sign box."""
    x, z = CABLE
    FRONT.box(mb, x - 0.03, x + 0.03, 0.0, 0.012, z - 0.16, z + 0.14, GREY, col=(0.6, 0.59, 0.56))
    FRONT.box(mb, x - 0.018, x + 0.018, 0.012, 0.13, z - 0.02, z + 0.015, GREY, col=(0.6, 0.59, 0.56))
    for d, dz in ((0.05, 0.015), (0.11, 0.015)):
        cyl(mb, x, -d, z + dz, z + dz + 0.055, 0.021, WHITE, n=8, r1=0.016)
    y = -0.022
    for k, dx in enumerate((-0.012, 0.012)):
        tube(mb, [(x + dx, -0.05 - 0.06 * k, z + 0.03), (x + dx * 3, -0.07, z - 0.10), (x + dx * 2, y, z - 0.30), (x + dx * 2, y, z - 0.95), (x + 0.36 + dx * 2, y, z - 1.0), (x + 0.36 + dx * 2, y, C.FASCIA1)],
             0.0085, "IW_Cafe_PlasticBlack", n=5, caps=False)
    for zz in (z - 0.42, z - 0.80):
        FRONT.box(mb, x - 0.045, x + 0.045, 0.0, 0.035, zz, zz + 0.02, GREY)


def window_rail(mb, W, a0, a1, z0):
    """Low aluminium rail in front of a sash window (手すり)."""
    for a in (a0 + 0.02, a1 - 0.02):
        W.box(mb, a - 0.015, a + 0.015, 0.0, 0.13, z0 + 0.03, z0 + 0.06, ALU)
        W.box(mb, a - 0.015, a + 0.015, 0.0, 0.13, z0 + 0.40, z0 + 0.43, ALU)
        W.box(mb, a - 0.015, a + 0.015, 0.10, 0.13, z0 + 0.03, z0 + 0.43, ALU, hide=False)
    for z in (z0 + 0.05, z0 + 0.17, z0 + 0.29, z0 + 0.41):
        rod(mb, W.P(a0, 0.115, z), W.P(a1, 0.115, z), 0.011, ALU, n=4)


def vent(mb, dec, W, a, z, soot=(0.40, 0.80)):
    """Stainless hood of an extractor fan, and what it blew on the wall."""
    W.box(mb, a - 0.12, a + 0.12, 0.0, 0.03, z, z + 0.24, GREY, col=(0.95, 0.95, 0.93))
    W.box(mb, a - 0.10, a + 0.10, 0.03, 0.13, z + 0.04, z + 0.22, GREY, col=(0.85, 0.85, 0.83))
    W.box(mb, a - 0.085, a + 0.085, 0.04, 0.125, z + 0.034, z + 0.04, "IW_Cafe_PlasticBlack", hide=False)
    W.mark(dec, "soot_drip", a + 0.01, z + 0.04, soot[0], soot[1])


# ------------------------------------------------------------------------------------------------ behind the glass
def _strips(mb, W, a0, a1, d, z0, z1, mat, cols, slack=0.0):
    """Cloth in folds: one strip per colour, light on the crest, dark in the fold (corner colours between neighbours); slack: the hem hangs lower in the middle."""
    n = len(cols)
    for i in range(n):
        u0, u1 = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
        c0, c1 = cols[i], cols[(i + 1) % n] if i < n - 1 else cols[i]
        dip = [slack * math.sin(math.pi * j / n) for j in (i, i + 1)]
        q = [W.P(u0, d, z0 - dip[0]), W.P(u1, d, z0 - dip[1]), W.P(u1, d, z1), W.P(u0, d, z1)]
        k = 0.86                                                         # a little darker at the hem
        mb.poly_n(q, W.n(), mat, col=[tuple(x * k for x in c0), tuple(x * k for x in c1), c1, c0])


def folds(n, col, lo=0.58, seed=0):
    out = []
    for i in range(n):
        t = 0.5 + 0.5 * math.cos(i * 2.1 + seed + 0.6 * math.sin(i * 1.3))
        k = lo + (1.0 - lo) * t
        out.append(tuple(c * k for c in col))
    return out


def window_life(mb):
    """What hangs and stands behind the panes, 13 cm in: `upper_window` leaves the plane at 0.14 m behind the wall face free for it."""
    # the office of the owner (lit in the evening): one curtain drawn to the middle, the other side a bare lit wall, a shelf and boxes against the light
    z0, z1 = 4.95, 6.15
    LIT = "IW_Cafe_WindowLit"
    FRONT.quad(mb, 1.65, 3.35, -0.150, z0, z1, LIT, col=[(0.40, 0.37, 0.31), (0.46, 0.42, 0.34), (0.80, 0.77, 0.68), (0.66, 0.62, 0.52)])
    FRONT.quad(mb, 1.72, 2.30, -0.147, 5.62, 5.645, LIT, col=[(0.12, 0.10, 0.08)] * 4)                       # shelf
    for (a, w, h, k) in ((1.76, 0.06, 0.22, 0.20), (1.83, 0.05, 0.25, 0.30), (1.89, 0.07, 0.20, 0.16), (1.98, 0.05, 0.24, 0.26), (2.10, 0.16, 0.15, 0.22)):
        FRONT.quad(mb, a, a + w, -0.146, 5.645, 5.645 + h, LIT, col=[(k, k * 0.85, k * 0.68)] * 4)            # files
    for (a, w, h, k) in ((1.65, 0.42, 0.34, 0.17), (2.02, 0.30, 0.20, 0.24)):
        FRONT.quad(mb, a, a + w, -0.144, z0, z0 + h, LIT, col=[(k, k * 0.8, k * 0.6)] * 4)                    # cartons on the sill
    _strips(mb, FRONT, 2.42, 3.35, -0.132, z0 + 0.03, z1, LIT, folds(13, (1.0, 0.93, 0.80), 0.55, 1.0))
    _strips(mb, FRONT, 1.65, 1.78, -0.132, z0 + 0.03, z1, LIT, folds(3, (0.85, 0.78, 0.66), 0.55, 2.0))
    # the store room: a venetian blind let down askew, two slats bent, dark below it
    a0, a1 = 7.65, 9.35
    FRONT.quad(mb, a0, a1, -0.150, z0, z1, BLIND, col=[(0.055, 0.05, 0.05)] * 4)
    n = 20
    for i in range(n):
        za = z1 - 0.035 - i * 0.043; low = 0.10 * i / n
        t = 0.10 if i in (11, 12) else 0.0
        q = [FRONT.P(a0, -0.135, za - 0.036 - low), FRONT.P(a1, -0.135, za - 0.036), FRONT.P(a1, -0.135, za), FRONT.P(a0, -0.135, za - low)]
        if t:                                                            # a finger has been here
            q = [add(p, (0, 0, -0.02 if j in (0, 3) else 0.012)) for j, p in enumerate(q)]
        c = 0.86 - 0.10 * ((i * 7) % 5) / 5
        mb.poly_n(q, FRONT.n(), BLIND, col=[(c * 0.55, c * 0.54, c * 0.50)] * 2 + [(c, c * 0.985, c * 0.94)] * 2)
    FRONT.box(mb, 7.72, 8.16, -0.143, -0.139, z0, z0 + 0.30, BLIND, col=(0.24, 0.18, 0.12))                    # a carton pressed against the pane
    # the side window: faded green curtains, not quite closed
    _strips(mb, SW, 3.05, 3.86, -0.135, z0 + 0.02, z1, BLIND, folds(11, (0.42, 0.52, 0.43), 0.50, 0.5))
    _strips(mb, SW, 3.95, 4.55, -0.135, z0 + 0.02, z1, BLIND, folds(8, (0.42, 0.52, 0.43), 0.50, 3.0))
    SW.quad(mb, 3.05, 4.55, -0.150, z0, z1, BLIND, col=[(0.05, 0.05, 0.05)] * 4)
    # the back: paper behind the panes, one sheet has come down
    BACK.quad(mb, 8.05, 9.15, -0.150, 4.95, 5.95, BLIND, col=[(0.06, 0.055, 0.05)] * 4)
    for (a, b, c0, c1, k) in ((8.05, 8.58, 4.95, 5.95, 0.62), (8.60, 9.15, 5.30, 5.95, 0.55)):
        BACK.quad(mb, a, b, -0.138, c0, c1, BLIND, col=[(k * 0.9, k * 0.84, k * 0.68), (k, k * 0.94, k * 0.78), (k * 1.1, k * 1.04, k * 0.88), (k, k * 0.95, k * 0.8)])


# ------------------------------------------------------------------------------------------------ all of it
def upper_floor(ext, dec):
    downpipe(ext, FRONT, 0.30, C.FASCIA1 - 0.01, 6.86)                   # front NE corner; goes into the sign box
    downpipe(ext, SW, 8.02, C.YARD_Z, 6.86, foot=True)                   # side passage, between the side window's shutter box and the old units
    outdoor_unit(ext, AC_X, AC_Z)
    cable_bracket(ext)
    window_rail(ext, FRONT, 1.6, 3.4, 4.9)
    window_rail(ext, FRONT, 7.6, 9.4, 4.9)
    vent(ext, dec, FRONT, 4.45, 6.25)
    vent(ext, dec, SW, 6.2, 5.75, (0.42, 0.95))
    # rain runs: from both ends of every sill, from the coping, rust under the brackets
    for (W, a0, a1, z) in ((FRONT, 1.55, 3.45, 4.86), (FRONT, 7.55, 9.45, 4.86), (SW, 2.95, 4.65, 4.86)):
        W.mark(dec, "soot_drip", a0 + 0.10, z, 0.36, 0.92)
        W.mark(dec, "soot_drip", a1 - 0.12, z, 0.42, 0.78, flip=True)
        W.mark(dec, "soot_drip", (a0 + a1) / 2 + 0.17, z, 0.62, 0.46, d=0.0125, flip=True)
    for (W, a, w, h, f) in ((FRONT, 0.92, 0.55, 1.15, False), (FRONT, 3.95, 0.80, 1.45, True), (FRONT, 5.95, 0.50, 0.95, False), (FRONT, 10.35, 0.90, 1.70, True), (FRONT, 11.35, 0.50, 1.10, False),
                            (SW, 1.3, 0.75, 1.5, False), (SW, 7.1, 0.6, 1.2, True), (SW, 10.4, 0.8, 1.6, False), (SW, 12.9, 0.6, 1.2, True)):
        W.mark(dec, "soot_drip", a, C.PARAPET - 0.01, w, h, flip=f)
    for a in (AC_X - 0.30, AC_X + 0.30):
        FRONT.mark(dec, "rust_drip", a, AC_Z - 0.34, 0.09, 0.13, d=0.014)
    FRONT.mark(dec, "rust_drip", CABLE[0], CABLE[1] - 0.15, 0.16, 0.55, d=0.014)
    FRONT.mark(dec, "lime_drip", AC_X - 0.52, AC_Z + 1.36 - 0.02 + 0.30, 0.10, 0.12, d=0.014)
