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
from cafe_shell import PLAIN, cell, rgb, sweep

ALU, WHITE, GREY, BLACK, BLIND = "IW_Cafe_AluFrame", "IW_Cafe_PlasticWhite", "IW_Cafe_SteelGrey", "IW_Cafe_SteelBlack", "IW_Cafe_Blind"
CABLE = (5.5065, 5.42)                 # where the layout ends the service drop (wire_drop_pref2_dollshop): (x, z) on the front
AC_X, AC_Z = 6.55, 4.22                # outdoor unit on the front, between the two windows (left edge of its middle, underside)
WIN1 = (1.6, 3.4, 4.9, 6.2)            # the owner's office: sash window with a rail, a concrete slab over it
WIN2 = (7.9, 9.1, 5.16, 6.2)           # the store room: smaller and higher, a tin canopy (P10: two equal windows with equal stains looked like a print)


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
        mb.poly_n(q, self.n(), mat, uv=uv, col=[col] * 4 if isinstance(col, tuple) else col)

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
    mb.tint = (0.92, 0.91, 0.87); tube(mb, path, 0.0375, GREY, n=6, caps=False); mb.tint = None
    z = z1 - 0.6
    while z > z0 + 0.3:
        W.box(mb, a - 0.05, a + 0.05, 0.0, 0.108, z, z + 0.03, GREY, col=(0.55, 0.54, 0.52)); z -= 1.25


def outdoor_unit(mb, x, z):
    """0.80 x 0.29 x 0.60 m on two brackets; fan behind a guard; duct cover up to the hole in the wall; drain hose down onto the shop sign."""
    W = FRONT
    W.box(mb, x - 0.40, x + 0.40, 0.09, 0.38, z, z + 0.60, WHITE, hide=False, col=(0.93, 0.92, 0.88))
    W.box(mb, x - 0.41, x + 0.41, 0.08, 0.39, z + 0.60, z + 0.615, WHITE, hide=False, col=(0.80, 0.79, 0.76))
    fx, fz = x + 0.10, z + 0.31
    mb.tint = (0.75, 0.74, 0.71); cyl(mb, fx, fz, -0.384, -0.38, 0.245, WHITE, n=14, axis="y", caps=(True, False)); mb.tint = None
    mb.poly_n([(fx + 0.225 * math.cos(math.pi * i / 7), -0.386, fz + 0.225 * math.sin(math.pi * i / 7)) for i in range(14)], (0, -1, 0), "IW_Cafe_PlasticBlack")
    for k in range(3):                                                   # guard: a hub and bars
        c, s = math.cos(math.pi * k / 3 + 0.3) * 0.225, math.sin(math.pi * k / 3 + 0.3) * 0.225
        rod(mb, (fx - c, -0.390, fz - s), (fx + c, -0.390, fz + s), 0.0045, ALU, n=4)
    r = 0.13
    tube(mb, [(fx + r * math.cos(2 * math.pi * i / 10), -0.391, fz + r * math.sin(2 * math.pi * i / 10)) for i in range(10)], 0.005, ALU, n=3, closed=True)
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
    tube(mb, [(x + 0.18, -0.24, z), (x + 0.20, -0.22, z - 0.10), (x + 0.10, -0.12, z - 0.24), (x + 0.13, -0.05, C.FASCIA1 + 0.03), (x + 0.20, -0.17, C.FASCIA1 + 0.012)], 0.010, WHITE, n=3)
    mb.tint = None


def cable_bracket(mb):
    """Where the service drop from the pole arrives: a steel arm with two porcelain knobs, the cable in clips down into the sign box."""
    x, z = CABLE
    FRONT.box(mb, x - 0.03, x + 0.03, 0.0, 0.012, z - 0.16, z + 0.14, GREY, col=(0.6, 0.59, 0.56))
    FRONT.box(mb, x - 0.018, x + 0.018, 0.012, 0.13, z - 0.02, z + 0.015, GREY, col=(0.6, 0.59, 0.56))
    for d, dz in ((0.05, 0.015), (0.11, 0.015)):
        cyl(mb, x, -d, z + dz, z + dz + 0.055, 0.021, WHITE, n=6, r1=0.016)
    y = -0.022
    for k, dx in enumerate((-0.012, 0.012)):
        tube(mb, [(x + dx, -0.05 - 0.06 * k, z + 0.03), (x + dx * 3, -0.07, z - 0.10), (x + dx * 2, y, z - 0.30), (x + dx * 2, y, z - 0.95), (x + 0.36 + dx * 2, y, z - 1.0), (x + 0.36 + dx * 2, y, C.FASCIA1)],
             0.0085, "IW_Cafe_PlasticBlack", n=3, caps=False)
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
    a0, a1 = WIN2[0] + 0.05, WIN2[1] - 0.05; z0 = WIN2[2] + 0.05
    FRONT.quad(mb, a0, a1, -0.150, z0, z1, BLIND, col=[(0.055, 0.05, 0.05)] * 4)
    n = 17
    for i in range(n):
        za = z1 - 0.035 - i * 0.043; low = 0.10 * i / n
        t = 0.10 if i in (11, 12) else 0.0
        q = [FRONT.P(a0, -0.135, za - 0.036 - low), FRONT.P(a1, -0.135, za - 0.036), FRONT.P(a1, -0.135, za), FRONT.P(a0, -0.135, za - low)]
        if t:                                                            # a finger has been here
            q = [add(p, (0, 0, -0.02 if j in (0, 3) else 0.012)) for j, p in enumerate(q)]
        c = 0.86 - 0.10 * ((i * 7) % 5) / 5
        mb.poly_n(q, FRONT.n(), BLIND, col=[(c * 0.55, c * 0.54, c * 0.50)] * 2 + [(c, c * 0.985, c * 0.94)] * 2)
    FRONT.box(mb, 7.98, 8.34, -0.143, -0.139, z0, z0 + 0.26, BLIND, col=(0.24, 0.18, 0.12))                    # a carton pressed against the pane
    z0 = 4.95
    # the side window: faded green curtains, not quite closed
    _strips(mb, SW, 3.05, 3.86, -0.135, z0 + 0.02, z1, BLIND, folds(11, (0.42, 0.52, 0.43), 0.50, 0.5))
    _strips(mb, SW, 3.95, 4.55, -0.135, z0 + 0.02, z1, BLIND, folds(8, (0.42, 0.52, 0.43), 0.50, 3.0))
    SW.quad(mb, 3.05, 4.55, -0.150, z0, z1, BLIND, col=[(0.05, 0.05, 0.05)] * 4)
    # the back: paper behind the panes, one sheet has come down
    BACK.quad(mb, 8.05, 9.15, -0.150, 4.95, 5.95, BLIND, col=[(0.06, 0.055, 0.05)] * 4)
    for (a, b, c0, c1, k) in ((8.05, 8.58, 4.95, 5.95, 0.62), (8.60, 9.15, 5.30, 5.95, 0.55)):
        BACK.quad(mb, a, b, -0.138, c0, c1, BLIND, col=[(k * 0.9, k * 0.84, k * 0.68), (k, k * 0.94, k * 0.78), (k * 1.1, k * 1.04, k * 0.88), (k, k * 0.95, k * 0.8)])


# ------------------------------------------------------------------------------------------------ the wall itself (asset quality, package P10)
def room_mark(dec, W, a, z, w, h, name, flip=False, d=0.013):
    u0, v0, u1, v1 = cell(name); u0, u1 = (u1, u0) if flip else (u0, u1)
    W.quad(dec, a - w / 2, a + w / 2, d, z - h / 2, z + h / 2, "IW_Cafe_Room_WallMarks", uv=[(u0, v0), (u1, v0), (u1, v1), (u0, v1)])


def slab(mb, W, a0, a1, z, depth):
    """庇: a concrete slab over a window, its edge with a drip groove, weathered on top."""
    W.box(mb, a0, a1, 0.0, depth, z, z + 0.075, PLAIN, col=rgb(0.50, 0.485, 0.45))
    W.box(mb, a0 + 0.02, a1 - 0.02, depth - 0.045, depth - 0.030, z - 0.004, z, PLAIN, hide=False, col=rgb(0.12, 0.115, 0.105))


def canopy(mb, W, a0, a1, z, depth):
    """A tin canopy on two consoles, faded brown."""
    c, e = rgb(0.34, 0.255, 0.20), rgb(0.22, 0.165, 0.13); q = lambda pts, n, col: mb.poly_n([W.P(*p) for p in pts], n, PLAIN, col=[col] * len(pts))
    out = W.n(); up = add(out, (0, 0, 2.2)); z1 = z - 0.16
    q([(a0, 0.0, z), (a1, 0.0, z), (a1, depth, z1), (a0, depth, z1)], up, c); q([(a0, 0.0, z - 0.012), (a1, 0.0, z - 0.012), (a1, depth, z1 - 0.012), (a0, depth, z1 - 0.012)], mul(up, -1), e)
    q([(a0, depth, z1 - 0.045), (a1, depth, z1 - 0.045), (a1, depth, z1), (a0, depth, z1)], out, c)
    for a, s in ((a0, -1), (a1, 1)):
        q([(a, 0.0, z - 0.05), (a, depth, z1 - 0.045), (a, depth, z1), (a, 0.0, z)], (s, 0, 0) if W.side != "sw" else (0, s, 0), c)


def joints(ext):
    """Sealed movement joints of a tiled concrete wall: upright every 3 to 4 m and along the floor slabs, the sealant grey and shrunk; a patch of newer tiles."""
    g = rgb(0.36, 0.345, 0.32); z0, z1 = C.FLOOR2 + 0.02, C.PARAPET - 0.02
    for W, a in ((FRONT, 3.86), (FRONT, 7.30), (FRONT, 10.02), (SW, 2.2), (SW, 5.6), (SW, 9.6), (BACK, 3.9), (BACK, 7.4), (BACK, 10.2)):
        W.quad(ext, a - 0.007, a + 0.007, 0.004, z0, z1, GREY, col=(0.62, 0.60, 0.56))
    for W, a0, a1 in ((FRONT, 0.0, C.WIDTH), (SW, 0.0, C.DEPTH), (BACK, 0.0, C.WIDTH)):
        W.quad(ext, a0, a1, 0.0045, 6.68, 6.694, GREY, col=(0.62, 0.60, 0.56))


def old_sign(ext, dec):
    """Where the board of the first shop hung until 2019: the tiles under it stayed clean, two of its angle irons are still there."""
    a, z, w, h = 10.98, 4.62, 1.80, 0.56
    room_mark(dec, FRONT, a, z, w, h, "oldsign", d=0.012)
    for x in (a - 0.70, a + 0.62):
        FRONT.box(ext, x - 0.02, x + 0.02, 0.0, 0.006, z + h / 2 - 0.02, z + h / 2 + 0.16, GREY, col=(0.55, 0.40, 0.30))
        FRONT.box(ext, x - 0.02, x + 0.02, 0.0, 0.11, z + h / 2 + 0.09, z + h / 2 + 0.096, GREY, hide=False, col=(0.50, 0.36, 0.27))


def back_wall(ext, dec):
    """The service side: hoods of kitchen and toilets, a downpipe, the pipe run to the water heater, conduit with a junction box."""
    downpipe(ext, BACK, 11.55, C.YARD_Z, 6.86, foot=True)
    for a, z, s in ((8.75, 2.16, (0.24, 0.50)), (10.75, 2.16, (0.26, 0.62))):
        vent(ext, dec, BACK, a, z, s)
    P = lambda a, d, z: BACK.P(a, d, z)
    ext.tint = (0.80, 0.78, 0.72)
    tube(ext, [P(6.15, 0.035, C.YARD_Z + 0.25), P(6.15, 0.035, 2.72), P(9.7, 0.035, 2.72), P(9.7, 0.035, 3.50)], 0.016, GREY, n=4, caps=False)
    ext.tint = (0.50, 0.49, 0.46)
    tube(ext, [P(6.30, 0.022, 0.55), P(6.30, 0.022, 2.88), P(11.30, 0.022, 2.88)], 0.011, GREY, n=3, caps=False)
    ext.tint = None
    BACK.box(ext, 6.21, 6.39, 0.0, 0.075, 1.38, 1.62, GREY, col=(0.88, 0.87, 0.82))
    for a in (6.9, 7.9, 8.9):
        BACK.box(ext, a - 0.02, a + 0.02, 0.0, 0.055, 2.68, 2.76, GREY, col=(0.45, 0.44, 0.42))


# ------------------------------------------------------------------------------------------------ the shop front: board, awning, base, piers
def fascia(ext):
    """The board over the shop (CD§4), 12 m of painted steel sheet: five trays with joints between them (the name fills one), a cap that overhangs, a drip angle, an access lid; sun and
    dust on its upper edge. Its box holds the shutters by night. Sign and size as before."""
    z0, z1, d = C.FASCIA0, C.FASCIA1, 0.312; dark = rgb(0.050, 0.049, 0.048)
    ext.tint = dark; box(ext, 0.0, C.WIDTH, -d, 0.0, z0, z1, PLAIN, skip="YZ")
    ext.tint = rgb(0.150, 0.147, 0.143); box(ext, C.WIDTH, C.WIDTH + 0.06, -0.32, 2.6, z0, z1, PLAIN, skip="xZ"); ext.tint = None
    xs = (0.0, 2.05, 5.75, 7.86, 9.95, C.WIDTH)
    for i, (a, b) in enumerate(zip(xs, xs[1:])):
        t = (1.0, 0.94, 1.10, 1.03, 0.97)[i]; e = 0.005; lo, hi = rgb(0.128 * t, 0.124 * t, 0.119 * t), rgb(0.196 * t, 0.190 * t, 0.181 * t)
        q = [(a + e, 0, z0 + 0.012), (b - e, 0, z0 + 0.012), (b - e, 0, z1 - 0.012), (a + e, 0, z1 - 0.012)][::-1]
        sweep(ext, q, [(0.0, d), (0.0, 0.3185), (0.004, 0.320)], (0, -1, 0), PLAIN, closed=True, col=lambda k, p, lo=lo: tuple(v * (0.5, 1.2, 1.7)[k] for v in lo))
        ext.poly_n([(a + e + 0.004, -0.320, z0 + 0.016), (b - e - 0.004, -0.320, z0 + 0.016), (b - e - 0.004, -0.320, z1 - 0.016), (a + e + 0.004, -0.320, z1 - 0.016)], (0, -1, 0), PLAIN, col=[lo, lo, hi, hi])
    x = 8.35                                                              # lid before the shutter motor
    sweep(ext, [(x, 0, z0 + 0.08), (x + 0.46, 0, z0 + 0.08), (x + 0.46, 0, z0 + 0.40), (x, 0, z0 + 0.40)][::-1], [(-0.003, 0.3202), (0.0, 0.3225), (0.004, 0.3230)], (0, -1, 0), PLAIN, closed=True, col=lambda k, p: (rgb(0.05, 0.05, 0.05), rgb(0.24, 0.23, 0.22), rgb(0.17, 0.165, 0.16))[k])
    ext.poly_n([(x + 0.004, -0.3230, z0 + 0.084), (x + 0.456, -0.3230, z0 + 0.084), (x + 0.456, -0.3230, z0 + 0.396), (x + 0.004, -0.3230, z0 + 0.396)], (0, -1, 0), PLAIN, col=[rgb(0.150, 0.146, 0.140)] * 4)
    path = [(C.WIDTH + 0.06, 2.6), (C.WIDTH + 0.06, -0.32), (0.0, -0.32), (0.0, 0.0)]
    sweep(ext, [(x, y, z1) for x, y in path], [(-0.33, 0.040), (0.018, 0.026), (0.018, -0.016), (0.0, -0.016)], (0, 0, 1), PLAIN, caps=(True, True), col=lambda k, p: (rgb(0.30, 0.29, 0.27), rgb(0.34, 0.33, 0.31), rgb(0.22, 0.215, 0.205), rgb(0.06, 0.06, 0.06))[k])
    sweep(ext, [(x, y, z0) for x, y in path], [(0.0, 0.030), (0.007, 0.028), (0.007, -0.010), (-0.020, -0.010)], (0, 0, 1), PLAIN, col=lambda k, p: rgb(*((0.17, 0.165, 0.16), (0.21, 0.205, 0.195), (0.13, 0.127, 0.122), (0.05, 0.05, 0.05))[k]))


AW0, AW1, AWZ, AWE, AWD = 0.3, 7.8, 3.0, 2.62, 1.0                        # awning: along the front, its line on the wall, its lower edge, how far out
CLOTH = "IW_Cafe_Awning"
SUN = (1.42, 1.34, 1.24)                                                   # the valance faces the street: bleached more than the slope, its print still readable in the evening


def awning(ext):
    """Canvas awning over the window (CD§4) on a frame of five bays: the cloth sags between the ribs and falls in a loose valance, closed cheeks at both ends, seams and sun in the picture."""
    bays, sub = 5, 3; w = (AW1 - AW0) / bays; f = lambda i: AW0 + w * i / sub; n = bays * sub
    sag = lambda i, t: -0.030 * math.sin(math.pi * (i % sub) / sub) * math.sin(math.pi * min(1.0, 0.18 + 0.82 * t))          # t: 0 at the wall, 1 at the edge
    loose = lambda i: 0.010 * math.sin(i * 2.4) + 0.006 * math.sin(i * 5.1 + 1.0)
    z = lambda i, t: AWZ + (AWE - AWZ) * t + sag(i, t)
    rows = (0.0, 0.5, 1.0); from_ = lambda i, t: (f(i), -AWD * t, z(i, t))
    from cafe_lib import lm_key, norm, sub as minus, cross
    k1, k2, k3 = lm_key(), lm_key(), lm_key(); L = math.hypot(AWD, AWZ - AWE)
    def nr(i, t):                                                          # smooth over the bays, a crease on every rib comes from the sag itself
        a, b = max(0, i - 1), min(n, i + 1); u = minus(from_(b, t), from_(a, t)); v = minus(from_(i, max(0.0, t - 0.25)), from_(i, min(1.0, t + 0.25))); m = norm(cross(u, v)); return m if m[2] > 0 else mul(m, -1)
    for i in range(n):
        for t0, t1 in zip(rows, rows[1:]):
            c = ((i, t1), (i + 1, t1), (i + 1, t0), (i, t0)); q = [from_(*p) for p in c]; uv = [(f(p[0]), 1.0 - 0.96 * p[1]) for p in c]; N = [nr(*p) for p in c]; lm = [(f(p[0]), (1 - p[1]) * L) for p in c]
            ext.poly_n(q, (0, -0.36, 0.93), CLOTH, uv=uv, nrm=N, lm=(k1, lm)); ext.poly_n(q, (0, 0.36, -0.93), CLOTH, uv=uv, nrm=[mul(m, -1) for m in N], lm=(k2, lm))
        x0, x1 = f(i), f(i + 1); y0, y1 = -AWD - 0.004 - loose(i), -AWD - 0.004 - loose(i + 1); q = [(x0, y0, 2.40), (x1, y1, 2.40), (x1, -AWD, z(i + 1, 1.0)), (x0, -AWD, z(i, 1.0))]; uv = [(x0, 0.02), (x1, 0.02), (x1, 0.12), (x0, 0.12)]
        lm = [(x0, 0.0), (x1, 0.0), (x1, 0.22), (x0, 0.22)]
        ext.poly_n(q, (0, -1, 0), CLOTH, uv=uv, lm=(k3, lm), col=[SUN] * 4); ext.poly_n([add(p, (0, 0.0015, 0)) for p in q], (0, 1, 0), CLOTH, uv=uv)
    for x, s in ((AW0, -1), (AW1, 1)):                                     # cheeks, seen from both sides
        q = [(x, 0.0, 2.62), (x, -AWD, 2.40), (x, -AWD, AWE), (x, 0.0, AWZ)]; uv = [(p[1], 0.25 + p[2] - 2.6) for p in q]
        ext.poly_n(q, (s, 0, 0), CLOTH, uv=uv); ext.poly_n([add(p, (-s * 0.002, 0, 0)) for p in q], (-s, 0, 0), CLOTH, uv=uv)
    # printed valance (review G1, extra atlas): follows the loose hem, 3 mm before it
    import cafe_geo as G
    u0, v0, u1, v1 = G.cellr("extra", "valance")
    for xc in (2.175, 5.925):
        a, b = xc - 1.75, xc + 1.75; cuts = [a] + [f(i) for i in range(n + 1) if a + 0.02 < f(i) < b - 0.02] + [b]
        yv = lambda x, z_: -AWD - 0.0045 - (loose(int((x - AW0) / (w / sub))) * (1 - ((x - AW0) / (w / sub)) % 1) + loose(int((x - AW0) / (w / sub)) + 1) * (((x - AW0) / (w / sub)) % 1) + 0.004) * (2.62 - z_) / 0.22 - 0.003
        U = lambda x: u1 + (u0 - u1) * (x - a) / (b - a)                   # the frame is mirrored in the world: the text runs from +x to -x (cafe_geo.sign_quad)
        for p, q in zip(cuts, cuts[1:]):
            ext.poly_n([(p, yv(p, 2.41), 2.41), (q, yv(q, 2.41), 2.41), (q, yv(q, 2.61), 2.61), (p, yv(p, 2.61), 2.61)], (0, -1, 0), "IW_Cafe_Extra", uv=[(U(p), v0), (U(q), v0), (U(q), v1), (U(p), v1)], col=[SUN] * 4)
    for i in range(bays + 1):                                              # ribs and the bar along the edge
        x = min(AW1 - 0.02, max(AW0 + 0.02, AW0 + w * i)); ext.poly_n([(x - 0.011, 0.0, AWZ - 0.030), (x + 0.011, 0.0, AWZ - 0.030), (x + 0.011, -AWD + 0.01, AWE - 0.030), (x - 0.011, -AWD + 0.01, AWE - 0.030)], (0, 0.36, -0.93), BLACK)
        for s in (-1, 1):
            ext.poly_n([(x + s * 0.011, 0.0, AWZ - 0.030), (x + s * 0.011, -AWD + 0.01, AWE - 0.030), (x + s * 0.011, -AWD + 0.01, AWE - 0.003), (x + s * 0.011, 0.0, AWZ - 0.003)], (s, 0, 0), BLACK)
    box(ext, AW0 + 0.01, AW1 - 0.01, -AWD + 0.004, -AWD + 0.026, AWE - 0.032, AWE - 0.008, BLACK, skip="xXy")


BASE_Z, PIER = 0.36, 0.42                                                 # top of the tiled base under the window; width of the brick pier at the NE end


def base(ext):
    """Under the glass: brick tiles like the old shop's foot on the side, a sloped sill of terrazzo, a dark plinth; the pier of the same tiles at the NE end, and one at the corner beside
    the door. All in the plane of the frame: the night shutter comes down 2 cm before it."""
    B = "IW_Cafe_BrickTile"; H = C.FASCIA0; white = rgb(0.66, 0.63, 0.57)
    ext.poly_n([(PIER, 0.010, 0.045), (7.87, 0.010, 0.045), (7.87, 0.010, BASE_Z), (PIER, 0.010, BASE_Z)], (0, -1, 0), B)
    ext.tint = rgb(0.16, 0.155, 0.145); box(ext, PIER, 7.87, 0.0, 0.02, -0.02, 0.045, PLAIN, skip="xXzY")
    ext.tint = white; box(ext, PIER, 7.87, 0.02, 0.12, 0.0, BASE_Z + 0.022, PLAIN, skip="yzxX"); ext.tint = None
    sweep(ext, [(7.87, 0.0, BASE_Z), (PIER, 0.0, BASE_Z)], [(-0.055, 0.024), (0.014, 0.012), (0.016, 0.008), (0.016, -0.012), (-0.010, -0.018)], (0, 0, 1), PLAIN, col=lambda k, p: (rgb(0.36, 0.35, 0.33), rgb(0.47, 0.455, 0.425), rgb(0.50, 0.485, 0.45), rgb(0.36, 0.35, 0.33), rgb(0.08, 0.08, 0.075))[k])
    ext.tint = white
    for a, b, inner in ((0.0, PIER, "X"), (C.WIDTH - C.WALL_T, C.WIDTH, "x")):
        box(ext, a, b, 0.0, C.WALL_T, 0.0, H, B, skip="zZY" + inner)
        ext.tint = white; box(ext, a, b, 0.0, C.WALL_T, 0.0, H, PLAIN, skip="zZy" + ("x" if inner == "X" else "X"))
    ext.tint = None


# ------------------------------------------------------------------------------------------------ all of it
def upper_floor(ext, dec):
    downpipe(ext, FRONT, 0.30, C.FASCIA1 - 0.01, 6.86)                   # front NE corner; goes into the sign box
    downpipe(ext, SW, 8.02, C.YARD_Z, 6.86, foot=True)                   # side passage, between the side window's shutter box and the old units
    outdoor_unit(ext, AC_X, AC_Z)
    cable_bracket(ext)
    window_rail(ext, FRONT, 1.6, 3.4, 4.9)
    slab(ext, FRONT, 1.42, 3.58, 6.30, 0.30); slab(ext, SW, 2.85, 4.75, 6.30, 0.26)
    canopy(ext, FRONT, WIN2[0] - 0.14, WIN2[1] + 0.10, 6.42, 0.34)
    joints(ext); old_sign(ext, dec); back_wall(ext, dec)
    vent(ext, dec, FRONT, 4.45, 6.25)
    vent(ext, dec, SW, 6.2, 5.75, (0.42, 0.95))
    # rain runs: from both ends of every sill, from the coping, rust under the brackets
    for (W, a0, a1, z) in ((FRONT, 1.55, 3.45, 4.86), (SW, 2.95, 4.65, 4.86)):
        W.mark(dec, "soot_drip", a0 + 0.10, z, 0.36, 0.92)
        W.mark(dec, "soot_drip", a1 - 0.12, z, 0.42, 0.78, flip=True)
        W.mark(dec, "soot_drip", (a0 + a1) / 2 + 0.17, z, 0.62, 0.46, d=0.0125, flip=True)
    FRONT.mark(dec, "soot_drip", WIN2[1] - 0.02, WIN2[2] - 0.04, 0.30, 1.05); FRONT.mark(dec, "soot_drip", WIN2[0] + 0.32, WIN2[2] - 0.04, 0.50, 0.34, flip=True)
    room_mark(dec, FRONT, 8.45, C.PARAPET - 0.30, 2.1, 0.60, "runs"); room_mark(dec, FRONT, 2.4, 6.235 - 0.16, 1.9, 0.30, "drip"); room_mark(dec, SW, 9.2, C.PARAPET - 0.34, 2.3, 0.68, "runs", flip=True)
    for (W, a, w, h, f) in ((FRONT, 0.92, 0.55, 1.15, False), (FRONT, 3.95, 0.80, 1.45, True), (FRONT, 5.95, 0.50, 0.95, False), (FRONT, 10.35, 0.90, 1.70, True), (FRONT, 11.35, 0.50, 1.10, False),
                            (SW, 1.3, 0.75, 1.5, False), (SW, 7.1, 0.6, 1.2, True), (SW, 10.4, 0.8, 1.6, False), (SW, 12.9, 0.6, 1.2, True)):
        W.mark(dec, "soot_drip", a, C.PARAPET - 0.01, w, h, flip=f)
    for a in (AC_X - 0.30, AC_X + 0.30):
        FRONT.mark(dec, "rust_drip", a, AC_Z - 0.34, 0.09, 0.13, d=0.014)
    FRONT.mark(dec, "rust_drip", CABLE[0], CABLE[1] - 0.15, 0.16, 0.55, d=0.014)
    FRONT.mark(dec, "lime_drip", AC_X - 0.52, AC_Z + 1.36 - 0.02 + 0.30, 0.10, 0.12, d=0.014)
