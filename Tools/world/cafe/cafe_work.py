"""cafe_work.py - the rooms guests never see, as they are used (graphics loop r2, FR-352..FR-354): the kitchen with its tiles, machines, hoses, tubs, cloths and
lists, the staff room, the yard. Same frame, chunks and helpers as cafe_geo.py / cafe_dress.py, which call these functions. What the player walks
against keeps its outline: machines stand in the old boxes, everything new is in Small_* (no collider) and stands where nobody can walk.
Colours of plastic, paint and cloth are vertex colours on two shared materials (paint(), CM.shared()), so all this costs few draw calls."""
import contextlib
import math
import random

import cafe_common as C
from cafe_dress import BLACK, BRASS, CER, PAPER, SMALL, STEEL, WOOD, Y1, YS, quad
from cafe_lib import MB, add, box, cyl, rod, sphere
from cafe_shapes import arc, cup, disc, lathe, rbox, sweep, tube

K0 = YS + C.PART_T / 2                                       # kitchen face of the wall to the guest room
X0 = C.WALL_T
XE = C.X_KITCHEN_E - C.PART_T / 2                            # kitchen face of the corridor wall
PLAIN, CLOTH, TILE, DUCT, DARK = "IW_Cafe_Plain", "IW_Cafe_Cloth", "IW_Cafe_WhiteTile", "IW_Cafe_Duct", "IW_Cafe_GlassDark"
WHITE, CREAMY, GREY, INK = (0.88, 0.88, 0.85), (0.86, 0.82, 0.70), (0.52, 0.54, 0.55), (0.07, 0.07, 0.075)
BLUE, GREEN, RED, ORANGE, YELLOW, PINK = (0.20, 0.36, 0.60), (0.16, 0.42, 0.30), (0.66, 0.14, 0.11), (0.85, 0.36, 0.08), (0.88, 0.70, 0.18), (0.86, 0.50, 0.56)


@contextlib.contextmanager
def paint(*args):
    """paint(mb, colour): the faces made inside get this colour on PLAIN or CLOTH."""
    import cafe_materials as CM
    *mbs, rgb = args
    old = [m.tint for m in mbs]
    base = CM.MATERIALS[PLAIN]["color"][0]
    for m in mbs:
        m.tint = tuple(c / base for c in rgb)
    yield
    for m, t in zip(mbs, old):
        m.tint = t


def wrap(mb, x, y, z0, z1, r, name, n=12, turns=1.0, a0=0.0):
    """A printed band round a tin or a cup: the atlas cell `turns` times round it, its middle at the angle a0 + 180 degrees (kept on the corners of the lathe under it)."""
    from cafe_geo import cellr
    u1, v0, u0, v1 = cellr("small", name)                                                   # the café's axes are left-handed: the print runs against the angle
    a0 = round(a0 / (2 * math.pi / n)) * 2 * math.pi / n
    for i in range(n):
        a, b = a0 + 2 * math.pi * i / n, a0 + 2 * math.pi * (i + 1) / n
        f, g = (i * turns / n) % 1.0, ((i + 1) * turns / n) % 1.0 or 1.0
        pa, pb = (x + r * math.cos(a), y + r * math.sin(a)), (x + r * math.cos(b), y + r * math.sin(b))
        m = (a + b) / 2
        mb.poly_n([(*pa, z0), (*pb, z0), (*pb, z1), (*pa, z1)], (math.cos(m), math.sin(m), 0), SMALL,
                  uv=[(u0 + (u1 - u0) * f, v0), (u0 + (u1 - u0) * g, v0), (u0 + (u1 - u0) * g, v1), (u0 + (u1 - u0) * f, v1)],
                  nrm=[(math.cos(a), math.sin(a), 0), (math.cos(b), math.sin(b), 0), (math.cos(b), math.sin(b), 0), (math.cos(a), math.sin(a), 0)])


def cloth(mb, x, y, z, w, drop, back, rgb, axis="x", out=1, wave=40.0):
    """A cloth over a rail along `axis` at (x, y, z), hanging `drop` in front (side `out`) and `back` behind."""
    prof = [(0.007, -drop), (0.015, -0.02), (0.008, 0.012), (-0.008, 0.012), (-0.014, -0.02), (-0.006, -back)]
    def frame(u, d, h):
        d = out * (d + (0.006 * math.sin(u * wave) * min(1.0, -h / 0.1) if h < 0 else 0.0))
        return (u, y + d, z + h) if axis == "x" else (x + d, u, z + h)
    c = x if axis == "x" else y
    with paint(mb, rgb):
        sweep(mb, prof, c - w / 2, c + w / 2, frame, CLOTH, ends=False, nu=4)


def field(mb, axis, c, a0, a1, z0, z1, side, mat, step, holes=(), shade=None, uv=True):
    """A wall sheet with holes (a0, a1, z0, z1), cut into cells of about `step`, each corner coloured by shade(a, z)."""
    def cuts(lo, hi, extra):
        s = sorted({lo, hi} | {e for e in extra if lo < e < hi}); out = [s[0]]
        for p, q in zip(s, s[1:]):
            n = max(1, round((q - p) / step)); out += [p + (q - p) * k / n for k in range(1, n + 1)]
        return out
    A, Z = cuts(a0, a1, [e for h in holes for e in h[:2]]), cuts(z0, z1, [e for h in holes for e in h[2:]])
    n = (0, side, 0) if axis == "x" else (side, 0, 0)
    for i in range(len(A) - 1):
        for k in range(len(Z) - 1):
            m, q = (A[i] + A[i + 1]) / 2, (Z[k] + Z[k + 1]) / 2
            if any(h[0] < m < h[1] and h[2] < q < h[3] for h in holes):
                continue
            pts = [(A[i], Z[k]), (A[i + 1], Z[k]), (A[i + 1], Z[k + 1]), (A[i], Z[k + 1])]
            mb.poly_n([(a, c, z) if axis == "x" else (c, a, z) for a, z in pts], n, mat, uv=[(a, z) for a, z in pts], col=[shade(a, z) for a, z in pts] if shade else None)


# ================================================================================================ kitchen
def kitchen_tiles(cl):
    """White tiles to 1.9 m on the four walls, 3 mm in front of them: yellowed over the range, dull along the floor (FR-352)."""
    top, t = 1.9, 0.003
    def shade(fat, cx):
        def f(a, z):
            low = max(0.0, 1.0 - z / 0.35) ** 1.5 * 0.34
            g = fat * math.exp(-((a - cx) / 0.75) ** 2) * min(1.0, max(0.0, (z - 0.7) / 0.9))
            v = 1.0 - low - 0.05 * math.sin(a * 5.1 + z * 3.3) ** 2
            return (v * (1 - 0.05 * g), v * (1 - 0.14 * g), v * (1 - 0.42 * g))
        return f
    field(cl, "x", K0 + t, X0, XE, 0.0, top, 1, TILE, 0.55, [(0.9, 1.8, 1.05, 1.55)], shade(1.0, 2.95))
    field(cl, "x", Y1 - t, 1.46, XE, 0.0, top, -1, TILE, 0.55, [(1.8, 2.6, 1.5, 2.1)], shade(0.25, 2.3))
    field(cl, "y", XE - t, K0, Y1, 0.0, top, -1, TILE, 0.55, [(C.Y_SIDE_DOOR0 - 0.05, C.Y_SIDE_DOOR1 + 0.05, 0.0, 2.1)], shade(0.8, K0 + 0.2))
    field(cl, "y", X0 + t, 12.0, 13.0, 0.0, top, 1, TILE, 0.55, (), shade(0.0, 0.0))
    for (axis, c, a0, a1, s) in (("x", K0, X0, XE, 1), ("x", Y1, 1.46, 1.8, -1), ("x", Y1, 2.6, XE, -1), ("y", XE, K0, C.Y_SIDE_DOOR0 - 0.05, -1), ("y", XE, C.Y_SIDE_DOOR1 + 0.05, Y1, -1), ("y", X0, 12.0, 13.0, 1)):
        e = c + s * 0.006                                                                 # the last row ends in a rounded trim
        p = [(a0, c, top), (a1, c, top), (a1, e, top - 0.012), (a0, e, top - 0.012)] if axis == "x" else [(c, a0, top), (c, a1, top), (e, a1, top - 0.012), (e, a0, top - 0.012)]
        cl.poly_n(p, (0, s, 1) if axis == "x" else (s, 0, 1), TILE, uv=[(a0, 0.02), (a1, 0.02), (a1, 0.03), (a0, 0.03)], col=[(0.8, 0.8, 0.77)] * 4)


def kitchen_furniture(j):
    """Cold table, range, hood, sink and dishwasher in the outlines the clearance check knows, with doors, legs, bowls and a grease filter."""
    # cold table: three doors, recessed grips, a kick space
    box(j, 1.05, 2.55, K0, K0 + 0.6, 0.12, 0.85, STEEL, skip="zZ"); box(j, 1.07, 2.53, K0, K0 + 0.54, 0.0, 0.12, BLACK, skip="zZy")
    for k in range(3):
        x = 1.07 + k * 0.49
        rbox(j, x, x + 0.48, K0 + 0.6, K0 + 0.614, 0.15, 0.755, STEEL, b=0.005, skip="y"); box(j, x + 0.06, x + 0.42, K0 + 0.614, K0 + 0.6145, 0.715, 0.74, DUCT, skip="y")
    box(j, 1.09, 1.2, K0 + 0.6, K0 + 0.603, 0.775, 0.825, "IW_Cafe_PlasticBlack", skip="y"); box(j, 1.17, 1.178, K0 + 0.603, K0 + 0.604, 0.80, 0.808, "IW_Cafe_LEDGreen", skip="y")
    for k in range(9):                                                                    # the condenser's louvres
        box(j, 2.2 + k * 0.034, 2.216 + k * 0.034, K0 + 0.6, K0 + 0.601, 0.775, 0.825, DUCT, skip="y")
    rbox(j, 1.04, 2.56, K0, K0 + 0.62, 0.85, 0.88, STEEL, b=0.006, skip="y")
    # two-burner range: oven door with a window, backguard, iron grates
    box(j, 2.6, 3.2, K0, K0 + 0.6, 0.1, 0.85, STEEL, skip="zZ"); rbox(j, 2.6, 3.2, K0, K0 + 0.6, 0.85, 0.868, STEEL, b=0.005, skip="yz")
    for (x, y) in ((2.63, K0 + 0.05), (3.17, K0 + 0.05), (2.63, K0 + 0.55), (3.17, K0 + 0.55)):
        cyl(j, x, y, 0.0, 0.1, 0.022, BLACK, n=6, caps=(False, False))
    rbox(j, 2.63, 3.17, K0 + 0.6, K0 + 0.625, 0.16, 0.70, STEEL, b=0.007, skip="y"); box(j, 2.74, 3.06, K0 + 0.625, K0 + 0.6255, 0.32, 0.56, DARK, skip="y")
    for x in (2.75, 3.05):
        lathe(j, (x, K0 + 0.3, 0.868), [(0.115, 0.0), (0.112, 0.004), (0.05, 0.002), (0.045, 0.012), (0.03, 0.014), (0, 0.014)], BLACK, n=14, creases=(1,))
        for q in range(4):
            a = math.pi / 4 + q * math.pi / 2
            rod(j, (x + 0.035 * math.cos(a), K0 + 0.3 + 0.035 * math.sin(a), 0.888), (x + 0.125 * math.cos(a), K0 + 0.3 + 0.125 * math.sin(a), 0.888), 0.005, BLACK, n=4)
        lathe(j, (x, K0 + 0.3, 0.884), [(0.118, 0), (0.118, 0.008), (0.108, 0.008)], BLACK, n=14, creases=(1,))
    # hood: open below, a frame, the leaning filters with their slats, a drip cup
    box(j, 2.5, 3.3, K0, K0 + 0.6, 1.8, 2.2, STEEL, skip="z"); box(j, 2.8, 3.0, K0, K0 + 0.3, 2.2, C.CEIL_LOW, STEEL, skip="Zz")
    for (a, b, c0, c1) in ((2.5, 3.3, K0 + 0.57, K0 + 0.6), (2.5, 2.53, K0, K0 + 0.57), (3.27, 3.3, K0, K0 + 0.57), (2.53, 3.27, K0, K0 + 0.04)):
        box(j, a, b, c0, c1, 1.8, 1.805, STEEL)
    j.poly_n([(2.53, K0 + 0.04, 1.83), (3.27, K0 + 0.04, 1.83), (3.27, K0 + 0.57, 2.02), (2.53, K0 + 0.57, 2.02)], (0, 0.3, -1), DUCT)
    for k in range(13):
        x = 2.56 + k * 0.057
        j.poly_n([(x, K0 + 0.045, 1.826), (x + 0.03, K0 + 0.045, 1.826), (x + 0.03, K0 + 0.565, 2.012), (x, K0 + 0.565, 2.012)], (0, 0.3, -1), STEEL)
    for (x, n) in ((2.53, 1), (3.27, -1)):
        j.poly_n([(x, K0, 1.8), (x, K0 + 0.57, 1.8), (x, K0 + 0.57, 2.03), (x, K0, 2.03)], (n, 0, 0), STEEL)
    j.poly_n([(2.53, K0 + 0.57, 1.8), (3.27, K0 + 0.57, 1.8), (3.27, K0 + 0.57, 2.03), (2.53, K0 + 0.57, 2.03)], (0, -1, 0), STEEL)
    # sink with three real bowls
    a0, a1, b0, b1, zt, zb = 2.05, 3.45, Y1 - 0.6, Y1, 0.85, 0.58
    box(j, a0, a1, b0, b1, 0.5, zt, STEEL, skip="zZY"); box(j, a0 + 0.01, a1 - 0.01, b0 + 0.02, b0 + 0.035, 0.06, 0.5, STEEL, skip="z")          # apron, lower panel
    box(j, a0 + 0.01, a0 + 0.02, b0 + 0.035, b1, 0.0, 0.5, STEEL, skip="zZY")
    xs = [a0] + [v for k in range(3) for v in (2.15 + k * 0.45, 2.55 + k * 0.45)] + [a1]
    for k in range(4):                                                                    # what is left of the top between the bowls
        j.poly_n([(xs[2 * k], b0, zt), (xs[2 * k + 1], b0, zt), (xs[2 * k + 1], b1, zt), (xs[2 * k], b1, zt)], (0, 0, 1), STEEL)
    for k in range(3):
        x, X, y, Y = 2.15 + k * 0.45, 2.55 + k * 0.45, Y1 - 0.5, Y1 - 0.12
        for (p, q) in ((b0, y), (Y, b1)):
            j.poly_n([(x, p, zt), (X, p, zt), (X, q, zt), (x, q, zt)], (0, 0, 1), STEEL)
        i = 0.025                                                                         # the walls lean in a little
        lo = [(x + i, y + i, zb), (X - i, y + i, zb), (X - i, Y - i, zb), (x + i, Y - i, zb)]; hi = [(x, y, zt), (X, y, zt), (X, Y, zt), (x, Y, zt)]
        for q, n in enumerate(((0, 1, 0.1), (-1, 0, 0.1), (0, -1, 0.1), (1, 0, 0.1))):
            r = (q + 1) % 4
            j.poly_n([lo[q], lo[r], hi[r], hi[q]], n, STEEL, col=[(0.62, 0.62, 0.62)] * 2 + [(1, 1, 1)] * 2)
        j.poly_n(lo, (0, 0, 1), STEEL, col=[(0.66, 0.66, 0.66)] * 4)
        disc(j, ((x + X) / 2, (y + Y) / 2, zb + 0.001), 0.045, BLACK, n=10); lathe(j, ((x + X) / 2, (y + Y) / 2, zb + 0.001), [(0.058, 0.0005), (0.045, 0.003)], STEEL, n=10)
    # dishwasher: hood and base, the lift bar round it, its panel, legs
    box(j, 1.45, 2.05, Y1 - 0.6, Y1, 0.1, 1.4, STEEL, skip="zZ"); rbox(j, 1.45, 2.05, Y1 - 0.6, Y1, 1.385, 1.4, STEEL, b=0.006, skip="zY"); box(j, 1.47, 2.03, Y1 - 0.55, Y1, 0.0, 0.1, BLACK, skip="zZY")
    for (z0, z1) in ((0.80, 0.812), (0.30, 0.306)):
        box(j, 1.45, 2.05, Y1 - 0.6015, Y1 - 0.6, z0, z1, DUCT, skip="Y")
    tube(j, [(1.44, Y1 - 0.3, 1.05), (1.44, Y1 - 0.62, 0.99), (1.47, Y1 - 0.645, 0.985), (2.03, Y1 - 0.645, 0.985), (2.055, Y1 - 0.62, 0.99)], 0.012, STEEL, n=6)
    box(j, 1.52, 1.98, Y1 - 0.604, Y1 - 0.6, 0.69, 0.775, "IW_Cafe_PlasticBlack", skip="Y")
    for k in range(3):
        box(j, 1.80 + k * 0.05, 1.83 + k * 0.05, Y1 - 0.606, Y1 - 0.604, 0.715, 0.745, ("IW_Cafe_FoodGreen", "IW_Cafe_PlasticWhite", "IW_Cafe_FoodRed")[k], skip="Y")
    box(j, 1.56, 1.57, Y1 - 0.605, Y1 - 0.604, 0.727, 0.735, "IW_Cafe_LEDRed", skip="Y")


def toaster(bk, s):
    """Toaster oven beside the pass window: an open mouth with two glowing rods and two slices on the grid."""
    x0, x1, y0, y1, z0, z1 = 1.9, 2.35, K0 + 0.1, K0 + 0.45, 0.88, 1.18
    m0, m1, q0, q1 = x0 + 0.03, x1 - 0.1, z0 + 0.05, z1 - 0.035                            # the mouth
    box(bk, x0, x1, y0, y1, z0 + 0.012, z1, STEEL, skip="zY")
    for (a, b, c0, c1) in ((x0, x1, z0 + 0.012, q0), (x0, x1, q1, z1), (x0, m0, q0, q1), (m1, x1, q0, q1)):
        bk.poly_n([(a, y1, c0), (b, y1, c0), (b, y1, c1), (a, y1, c1)], (0, 1, 0), STEEL)
    d = y0 + 0.06
    for pts, n in (([(m0, d, q0), (m1, d, q0), (m1, d, q1), (m0, d, q1)], (0, 1, 0)), ([(m0, d, q0), (m1, d, q0), (m1, y1, q0), (m0, y1, q0)], (0, 0, 1)), ([(m0, d, q1), (m1, d, q1), (m1, y1, q1), (m0, y1, q1)], (0, 0, -1)),
                   ([(m0, d, q0), (m0, y1, q0), (m0, y1, q1), (m0, d, q1)], (1, 0, 0)), ([(m1, d, q0), (m1, y1, q0), (m1, y1, q1), (m1, d, q1)], (-1, 0, 0))):
        bk.poly_n(pts, n, STEEL, col=[(0.42, 0.33, 0.27)] * 4)
    for (y, z) in ((y0 + 0.14, q1 - 0.018), (y0 + 0.27, q1 - 0.018), (y0 + 0.2, q0 + 0.014)):
        rod(bk, (m0, y, z), (m1, y, z), 0.0065, "IW_Cafe_HeaterGlow", n=6)
    for k in range(8):
        x = m0 + 0.02 + k * 0.0415
        rod(s, (x, d, q0 + 0.075), (x, y1 - 0.01, q0 + 0.075), 0.0018, STEEL, n=3)
    for k in range(2):
        rbox(s, m0 + 0.025 + k * 0.145, m0 + 0.145 + k * 0.145, y0 + 0.12, y0 + 0.24, q0 + 0.078, q0 + 0.102, "IW_Cafe_Crust", b=0.008, mats={"Z": "IW_Cafe_FoodYellow"})
    # the glass door folded down, its bar; knobs, feet
    rbox(bk, m0 - 0.008, m1 + 0.008, y1 + 0.004, y1 + 0.016, z0 + 0.01, q0 - 0.002, STEEL, b=0.003); tube(bk, [(m0 + 0.04, y1 + 0.016, q0 - 0.018), (m0 + 0.04, y1 + 0.035, q0 - 0.018), (m1 - 0.04, y1 + 0.035, q0 - 0.018), (m1 - 0.04, y1 + 0.016, q0 - 0.018)], 0.005, BLACK, n=5)
    for z in (z1 - 0.075, z1 - 0.155):
        lathe(bk, (x1 - 0.05, y1, z), [(0.024, 0), (0.021, 0.02), (0, 0.022)], BLACK, n=10, axis="y", creases=(1,)); box(bk, x1 - 0.0515, x1 - 0.0485, y1 + 0.0215, y1 + 0.023, z, z + 0.019, PAPER, skip="y")
    box(bk, x1 - 0.055, x1 - 0.045, y1, y1 + 0.002, z0 + 0.05, z0 + 0.06, "IW_Cafe_LEDRed", skip="y")


def microwave(bk, s):
    """On its shelf: a door with a dark window and a bar, the printed panel, the cable to the wall."""
    x0, x1, y0, y1, z0, z1 = 2.0, 2.48, K0 + 0.02, K0 + 0.35, 1.64, 1.92
    with paint(bk, s, CREAMY):
        rbox(bk, x0, x1, y0, y1, z0, z1, PLAIN, b=0.008, skip="y"); rbox(bk, x0 + 0.004, x1 - 0.105, y1, y1 + 0.016, z0 + 0.006, z1 - 0.006, PLAIN, b=0.005, skip="y")
    box(bk, x0 + 0.035, x1 - 0.15, y1 + 0.016, y1 + 0.0165, z0 + 0.045, z1 - 0.045, DARK, skip="y")
    tube(bk, [(x1 - 0.127, y1 + 0.014, z0 + 0.04), (x1 - 0.127, y1 + 0.034, z0 + 0.05), (x1 - 0.127, y1 + 0.034, z1 - 0.05), (x1 - 0.127, y1 + 0.014, z1 - 0.04)], 0.0055, STEEL, n=5)
    quad(bk, (x1 - 0.052, y1 + 0.001, (z0 + z1) / 2), "+y", 0.09, 0.22, "microwave")
    # on top: a roll of film and folded cloths
    with paint(s, (0.72, 0.60, 0.22)):
        rbox(s, 2.05, 2.36, y0 + 0.06, y0 + 0.11, z1, z1 + 0.05, PLAIN, b=0.003, skip="z")
    with paint(s, (0.80, 0.80, 0.77)):
        for k in range(3):
            rbox(s, 2.1 + k * 0.004, 2.32 - k * 0.006, y0 + 0.15, y0 + 0.3, z1 + k * 0.016, z1 + 0.016 + k * 0.016, CLOTH, b=0.006, skip="z")


def water_heater(bk, s):
    """瞬間湯沸器 over the sink: enamel box, sooty slots, the big push button, a swivel spout, its orange hose and the cock."""
    x0, x1, y0, z0, z1 = 2.68, 2.98, Y1 - 0.17, 1.38, 1.84; xm = (x0 + x1) / 2
    with paint(bk, (0.87, 0.87, 0.82)):
        rbox(bk, x0, x1, y0, Y1, z0, z1, PLAIN, b=0.014, skip="Y")
    for k in range(5):
        box(bk, x0 + 0.05, x1 - 0.05, y0 - 0.0008, y0, z1 - 0.045 - k * 0.013, z1 - 0.039 - k * 0.013, DUCT, skip="Y")
    box(bk, x0 + 0.03, x0 + 0.09, y0 - 0.001, y0, z1 - 0.2, z1 - 0.16, DARK, skip="Y")                                                        # the little window of the flame
    quad(bk, (x1 - 0.075, y0 - 0.001, z1 - 0.2), "-y", 0.105, 0.128, "heater")
    lathe(bk, (xm, y0 + 0.001, z0 + 0.09), [(0.045, -0.002), (0.045, -0.012), (0.038, -0.02), (0, -0.02)], STEEL, n=14, axis="y", creases=(1, 2))
    with paint(bk, RED):
        lathe(bk, (xm, y0 + 0.001, z0 + 0.09), [(0.026, -0.02), (0.022, -0.03), (0, -0.031)], PLAIN, n=12, axis="y", creases=(1,))
    tube(bk, [(xm, y0 + 0.07, z0), (xm, y0 + 0.07, z0 - 0.05), (xm, y0 + 0.03, z0 - 0.08), (xm - 0.05, y0 - 0.14, z0 - 0.05), (xm - 0.062, y0 - 0.17, z0 - 0.06), (xm - 0.066, y0 - 0.18, z0 - 0.1)], 0.008, STEEL, n=7)
    gas_hose(bk, [(x1 - 0.05, Y1 - 0.08, z0), (x1 - 0.05, Y1 - 0.08, z0 - 0.09), (x1 + 0.03, Y1 - 0.05, z0 - 0.16), (3.12, Y1 - 0.04, z0 - 0.2), (3.2, Y1 - 0.035, z0 - 0.2)])
    gas_cock(bk, (3.2, Y1, z0 - 0.2), (0, -1, 0))
    tube(bk, [(x0 + 0.05, Y1 - 0.06, z0), (x0 + 0.05, Y1 - 0.06, 0.92), (x0 + 0.05, Y1 - 0.02, 0.89)], 0.007, STEEL, n=6)                       # cold water


def gas_hose(mb, path):
    with paint(mb, ORANGE):
        tube(mb, path, 0.0085, PLAIN, n=6, caps=False)


def gas_cock(mb, p, out):
    ax = "y" if out[1] else "x"; s = out[0] + out[1]
    lathe(mb, p, [(0.03, 0.0), (0.028, s * 0.008), (0.012, s * 0.01), (0.011, s * 0.045), (0, s * 0.045)], BRASS, n=8, axis=ax, creases=(1,))
    with paint(mb, RED):
        q = add(p, tuple(c * 0.028 for c in out))
        box(mb, q[0] - 0.007, q[0] + 0.007, q[1] - 0.007, q[1] + 0.007, q[2] + 0.008, q[2] + 0.05, PLAIN)


def kitchen(bk, s):
    """The things on, over and under the machines (FR-352)."""
    toaster(bk, s); microwave(bk, s); water_heater(bk, s)
    # order slips on a rail over the pass window, the lamp cord of the warmer next to it
    rbox(bk, 1.0, 1.72, K0, K0 + 0.022, 1.66, 1.69, STEEL, b=0.004, skip="y")
    for k, (x, n) in enumerate(((1.12, 2), (1.22, 4), (1.4, 1))):
        quad(s, (x, K0 + 0.026, 1.608), "+y", 0.075, 0.112, "slip_%d" % n)
    # gastronorm pans with their tape on the cold table, a stack of steel bowls
    for k, (x, t) in enumerate(((1.5, 1), (1.69, 2))):
        rbox(s, x - 0.082, x + 0.082, K0 + 0.03, K0 + 0.24, 0.88, 0.975, STEEL, b=0.012, skip="z"); rbox(s, x - 0.092, x + 0.092, K0 + 0.022, K0 + 0.248, 0.975, 0.985, STEEL, b=0.004)
        tube(s, [(x - 0.03, K0 + 0.135, 0.985), (x - 0.03, K0 + 0.135, 1.0), (x + 0.03, K0 + 0.135, 1.0), (x + 0.03, K0 + 0.135, 0.985)], 0.004, STEEL, n=4, caps=False)
        quad(s, (x, K0 + 0.2405, 0.925), "+y", 0.1, 0.034, "tape_%d" % t)
    for k in range(3):
        lathe(s, (2.45, K0 + 0.16, 0.88 + k * 0.018), [(0.045, 0), (0.07, 0.02), (0.088, 0.07), (0.093, 0.072)], STEEL, n=14)
    lathe(s, (2.45, K0 + 0.16, 0.88 + 0.036), [(0.092, 0.072), (0.068, 0.024), (0, 0.022)], STEEL, n=14)
    # range: a black frying pan, oil and salt on the hood's side, the hose to the cock in the corner
    lathe(s, (2.75, K0 + 0.3, 0.892), [(0.09, 0), (0.116, 0.04), (0.119, 0.04)], BLACK, n=16); lathe(s, (2.75, K0 + 0.3, 0.892), [(0.119, 0.04), (0.088, 0.006), (0, 0.006)], BLACK, n=16)
    tube(s, [(2.72, K0 + 0.41, 0.925), (2.70, K0 + 0.47, 0.945), (2.665, K0 + 0.58, 0.965)], 0.010, BLACK, n=5)
    gas_hose(bk, [(3.2, K0 + 0.12, 0.3), (3.26, K0 + 0.12, 0.27), (3.33, K0 + 0.16, 0.20), (3.38, K0 + 0.2, 0.24), (3.44, K0 + 0.22, 0.32)])
    gas_cock(bk, (XE - 0.003, K0 + 0.22, 0.32), (-1, 0, 0))
    quad(s, (2.9, K0 + 0.6015, 2.09), "+y", 0.2, 0.08, "note_fan")
    # wall cabling: a trunk along the tiles' edge, two sockets, the plugs of the toaster and the microwave
    with paint(bk, s, WHITE):
        box(bk, X0, 2.5, K0, K0 + 0.018, 1.945, 1.965, PLAIN, skip="yx"); box(bk, 1.86, 1.88, K0 + 0.003, K0 + 0.018, 1.33, 1.945, PLAIN, skip="yzZ")
        rbox(bk, 1.83, 1.91, K0 + 0.003, K0 + 0.03, 1.2, 1.33, PLAIN, b=0.005, skip="y")
    with paint(s, INK):
        for z, q in ((1.29, [(1.95, K0 + 0.06, 1.4), (2.02, K0 + 0.03, 1.58)]), (1.24, [(1.89, K0 + 0.075, 1.16), (1.95, K0 + 0.07, 1.08), (2.0, K0 + 0.1, 1.05)])):
            rbox(s, 1.86, 1.885, K0 + 0.03, K0 + 0.055, z - 0.012, z + 0.012, PLAIN, b=0.004, skip="y"); tube(s, [(1.872, K0 + 0.055, z)] + q, 0.0035, PLAIN, n=4)
    # sink side: a steel rack over the third bowl with washing-up bottles, below it a rail with spray bottles; plates in a wire stand
    ya, yb = Y1 - 0.26, Y1 - 0.02
    for x in (3.06, 3.44):
        tube(bk, [(x, Y1 - 0.003, 1.62), (x, ya, 1.5), (x, ya, 1.485), (x, Y1 - 0.003, 1.485)], 0.006, STEEL, n=5, caps=False)
    for k in range(6):
        rod(bk, (3.04, ya + k * 0.045, 1.49), (3.46, ya + k * 0.045, 1.49), 0.004, STEEL, n=4)
    for (x, y, h, r, c, cap) in ((3.1, Y1 - 0.12, 0.19, 0.034, GREEN, WHITE), (3.18, Y1 - 0.1, 0.17, 0.03, YELLOW, RED), (3.27, Y1 - 0.13, 0.22, 0.04, (0.74, 0.80, 0.86), BLUE)):
        with paint(s, c):
            lathe(s, (x, y, 1.494), [(r, 0), (r, h * 0.7), (r * 0.42, h * 0.86), (r * 0.42, h * 0.9)], PLAIN, n=10, creases=(1,))
        with paint(s, cap):
            lathe(s, (x, y, 1.494 + h * 0.9), [(r * 0.5, 0), (r * 0.46, h * 0.12), (0, h * 0.12)], PLAIN, n=8, creases=(1,))
    for q in range(3):
        with paint(s, (0.74, 0.77, 0.72)):
            rbox(s, 3.335 + q * 0.002, 3.445 - q * 0.002, Y1 - 0.23, Y1 - 0.05, 1.494 + q * 0.032, 1.522 + q * 0.032, PLAIN, b=0.006, skip="z")
    for (x, c, trig) in ((3.13, (0.45, 0.66, 0.84), BLUE), (3.26, PINK, RED)):                                                                     # they hang by their triggers
        with paint(s, c):
            lathe(s, (x, ya - 0.012, 1.24), [(0.034, 0), (0.036, 0.09), (0.034, 0.13), (0.013, 0.175), (0.013, 0.19)], PLAIN, n=10)
        with paint(s, trig):
            rbox(s, x - 0.012, x + 0.012, ya - 0.065, ya + 0.018, 1.43, 1.468, PLAIN, b=0.005); rod(s, (x, ya - 0.04, 1.43), (x, ya - 0.05, 1.385), 0.004, PLAIN, n=4)
    for x in (3.08, 3.4):
        tube(bk, [(x, Y1 - 0.45, 0.855), (x, Y1 - 0.45, 0.95), (x, Y1 - 0.15, 0.95), (x, Y1 - 0.15, 0.855)], 0.004, STEEL, n=4, caps=False)
    for y in (Y1 - 0.45, Y1 - 0.15):
        rod(bk, (3.08, y, 0.875), (3.4, y, 0.875), 0.004, STEEL, n=4)
    for k, r in enumerate((0.115, 0.115, 0.105, 0.115, 0.085, 0.085)):
        lathe(s, (3.115 + k * 0.045, Y1 - 0.3, 0.865 + r), [(0, 0.004), (r * 0.56, 0.004), (r * 0.6, 0.0), (r, 0.014), (r, 0.018)], CER, n=16, axis="x"); lathe(s, (3.115 + k * 0.045, Y1 - 0.3, 0.865 + r), [(r, 0.018), (r * 0.58, 0.007), (0, 0.007)], CER, n=16, axis="x")
    # a rack of cups on the dishwasher
    with paint(s, (0.22, 0.34, 0.52)):
        for (a, b, c0, c1) in ((1.5, 2.0, Y1 - 0.53, Y1 - 0.515), (1.5, 2.0, Y1 - 0.075, Y1 - 0.06), (1.5, 1.515, Y1 - 0.515, Y1 - 0.075), (1.985, 2.0, Y1 - 0.515, Y1 - 0.075)):
            box(s, a, b, c0, c1, 1.4, 1.44, PLAIN, skip="z"); box(s, a, b, c0, c1, 1.465, 1.48, PLAIN)
        for x in (1.507, 1.75, 1.993):
            for y in (Y1 - 0.522, Y1 - 0.068):
                box(s, x - 0.008, x + 0.008, y - 0.007, y + 0.007, 1.44, 1.465, PLAIN, skip="zZ")
        box(s, 1.515, 1.985, Y1 - 0.515, Y1 - 0.075, 1.404, 1.408, PLAIN, skip="z")
    for i in range(4):
        for k in range(3):
            if (i, k) != (2, 0):
                lathe(s, (1.575 + i * 0.117, Y1 - 0.44 + k * 0.145, 1.41), [(0.041, 0), (0.04, 0.03), (0.026, 0.062), (0.022, 0.062), (0.022, 0.068), (0, 0.066)], ("IW_Cafe_Ceramic", "IW_Cafe_CeramicCream")[(i + k) % 2], n=10, creases=(3,))
    # cloths: over the bowls' edge, on two hooks by the door; what each colour is for
    cloth(s, 2.6, Y1 - 0.6, 0.852, 0.2, 0.17, 0.0, (0.80, 0.78, 0.72), out=-1)
    rod(bk, (XE - 0.05, 12.72, 1.3), (XE - 0.05, 13.12, 1.3), 0.006, STEEL, n=6)
    for y in (12.74, 13.1):
        rod(bk, (XE - 0.05, y, 1.3), (XE - 0.004, y, 1.3), 0.005, STEEL, n=4)
    cloth(s, XE - 0.05, 12.82, 1.3, 0.16, 0.3, 0.24, (0.83, 0.82, 0.78), axis="y", out=-1); cloth(s, XE - 0.05, 13.01, 1.3, 0.16, 0.27, 0.27, (0.30, 0.44, 0.62), axis="y", out=-1)
    quad(s, (XE - 0.005, 12.97, 1.42), "-x", 0.17, 0.068, "note_cloth")
    # paper on the walls
    quad(s, (1.63, Y1 - 0.006, 1.74), "-y", 0.2, 0.282, "prep_sheet"); quad(s, (XE - 0.005, 13.35, 1.62), "-x", 0.2, 0.282, "clean_sheet"); quad(s, (XE - 0.005, 12.97, 1.72), "-x", 0.2, 0.2, "sorting")
    quad(s, (1.032, 11.12, 1.42), "+x", 0.17, 0.068, "note_fridge"); quad(s, (1.032, 11.28, 1.63), "+x", 0.09, 0.09, "dial")
    # shelf on the outer wall: tins, jars, a pack of filters; below it the oil can, a sack of rice, onions in a crate
    rng = random.Random(77)
    for z, row in ((1.53, (("tape_7", 0.045, 0.12, STEEL), ("tape_8", 0.05, 0.14, STEEL), (None, 0.036, 0.15, "IW_Cafe_GlassDark"), (None, 0.036, 0.13, "IW_Cafe_GlassDark"))), (1.93, ((None, 0.05, 0.16, STEEL), (None, 0.05, 0.16, STEEL), ("tape_7", 0.06, 0.13, STEEL)))):
        y = 12.55 if z < 1.6 else 12.2
        for (t, r, h, m) in row:
            y += r
            lathe(s, (0.29, y, z), [(r, 0), (r, h), (r * 0.96, h + 0.004), (r * 0.96, h + 0.012), (0, h + 0.012)], m, n=12, creases=(1, 2, 3))
            if t:
                quad(s, (0.29 + r + 0.001, y, z + h * 0.55), "+x", min(0.085, r * 1.7), 0.03, t)
            y += r + 0.012 + 0.01 * rng.random()
    with paint(s, (0.62, 0.50, 0.36)):
        for k in range(3):
            rbox(s, 0.215, 0.36, 12.62 + k * 0.1, 12.71 + k * 0.1, 1.93, 2.11 - 0.02 * (k % 2), CLOTH, b=0.012, skip="z")
    x0, y0, w, h = 0.215, 12.08, 0.236, 0.35
    rbox(s, x0, x0 + w, y0, y0 + w, 0.0, h, STEEL, b=0.008, skip="z"); quad(s, (x0 + w + 0.001, y0 + w / 2, h * 0.52), "+x", 0.2, 0.2, "oil"); quad(s, (x0 + w / 2, y0 + w + 0.001, h * 0.52), "+y", 0.2, 0.2, "oil")
    tube(s, [(x0 + 0.07, y0 + w / 2, h), (x0 + 0.08, y0 + w / 2, h + 0.03), (x0 + 0.16, y0 + w / 2, h + 0.03), (x0 + 0.17, y0 + w / 2, h)], 0.003, STEEL, n=4, caps=False)
    sack(s, 0.33, 12.56, 0.0, 0.17, 0.34, 0.5, "sack_rice", lean=-0.05)
    # floor: the grate of the drain, rubber mats where one stands for hours, the lid of the grease trap
    quad(bk, (2.35, 12.45, 0.0035), "+z", 0.32, 0.32, "drain")
    for (x, y, n) in ((2.05, 12.63, 2), (1.35, 11.32, 3)):
        with paint(bk, INK):
            box(bk, x - 0.008, x + n * 0.5 + 0.008, y - 0.008, y + 0.508, 0.0, 0.009, PLAIN, skip="z")
        for k in range(n):
            quad(bk, (x + 0.25 + k * 0.5, y + 0.25, 0.0095), "+z", 0.5, 0.5, "mat")
    for (a, b, c0, c1) in ((1.6, 2.0, 12.6, 12.606), (1.6, 2.0, 12.944, 12.95), (1.6, 1.606, 12.606, 12.944), (1.994, 2.0, 12.606, 12.944)):
        box(bk, a, b, c0, c1, 0.002, 0.0035, DUCT, skip="zxXyY")
    # the bag shows under the lid of the bin
    with paint(s, (0.80, 0.81, 0.80)):
        lathe(s, (3.2, 12.92, 0.6), [(0.206, -0.05), (0.212, -0.01), (0.208, 0.05)], CLOTH, n=14)


def sack(s, x, y, z, d, w, h, name, lean=0.0):
    """A paper sack standing against a wall (front +x): slumped, folded at the top, its print on the front."""
    from cafe_geo import cellr
    n, m = 5, 6; u0, v0, u1, v1 = cellr("small", name)
    def p(i, k, side):
        a, b = -1 + 2 * i / n, k / m
        bulge = (1 - abs(a) ** 3) * (0.55 + 0.45 * math.sin(math.pi * min(1.0, b * 1.15))) * (1.0 if b < 0.86 else (1.0 - b) / 0.14 * 0.8 + 0.2)
        return (x + side * d / 2 * (0.25 + 0.75 * bulge) + lean * b, y + a * w / 2 * (1.0 - 0.06 * math.sin(b * 6.0)), z + h * b * (1 - 0.03 * a * a))
    for side in (1, -1):
        for i in range(n):
            for k in range(m):
                q = [p(i, k, side), p(i + 1, k, side), p(i + 1, k + 1, side), p(i, k + 1, side)]
                f = [(i / n, k / m), ((i + 1) / n, k / m), ((i + 1) / n, (k + 1) / m), (i / n, (k + 1) / m)]
                sh = [0.8 + 0.2 * min(1.0, b * 4) - 0.06 * ((ii + kk) % 2) for (a, b), (ii, kk) in zip(f, ((i, k), (i + 1, k), (i + 1, k + 1), (i, k + 1)))]
                s.poly_n(q, (side, 0, 0.1), SMALL, uv=[(u0 + (u1 - u0) * (0.04 + 0.92 * (1 - a if side > 0 else a)), v0 + (v1 - v0) * (0.02 + 0.96 * b)) for a, b in f], col=[(c, c, c) for c in sh])


# ================================================================================================ the till's place
def till(s):
    """What lies round a till after a long day (FR-355): slips on their spike, stamp cards with stamp and pad, a worn notebook, pens, spare rolls; for the guests a coin tray,
    a bottle of hand cleaner and the bell of the pick-up end."""
    z, g = 0.92, 1.07
    lathe(s, (1.72, 2.2, z), [(0.045, 0), (0.045, 0.006), (0.003, 0.009), (0.0022, 0.15), (0, 0.158)], STEEL, n=12, creases=(1,))
    for k in range(5):
        a = 0.35 * math.sin(k * 2.1); ca, sa = math.cos(a), math.sin(a); zz = z + 0.02 + k * 0.012
        q = [(1.72 + dx * ca - dy * sa, 2.2 + dx * sa + dy * ca, zz + 0.006 * (abs(dx) + abs(dy)) * 6 * (k % 2)) for dx, dy in ((-0.055, -0.037), (0.055, -0.037), (0.055, 0.037), (-0.055, 0.037))]
        from cafe_geo import cellr
        u0, v0, u1, v1 = cellr("small", "slip_%d" % (1 + k % 4))
        s.poly_n(q, (0, 0, 1), SMALL, uv=[(u0, v1), (u0, v0), (u1, v0), (u1, v1)] if k % 2 else [(u1, v0), (u1, v1), (u0, v1), (u0, v0)]); s.poly_n(q, (0, 0, -1), PAPER)
    with paint(s, (0.17, 0.22, 0.34)):                                                                      # notebook with a rubber band, turned a little
        t = MB(); t.tint = s.tint
        rbox(t, -0.075, 0.075, -0.053, 0.053, 0.0, 0.014, CLOTH, b=0.003, skip="z")
        s.extend(t, lambda p: (1.74 + p[0] * 0.978 - p[1] * 0.208, 3.12 + p[0] * 0.208 + p[1] * 0.978, z + p[2]))
    with paint(s, RED):
        rbox(s, 1.9, 1.96, 3.08, 3.13, z, z + 0.012, PLAIN, b=0.003, skip="z"); lathe(s, (1.985, 3.17, z), [(0.013, 0), (0.013, 0.02), (0.008, 0.03), (0.012, 0.05), (0, 0.056)], PLAIN, n=8, creases=(1,))
    with paint(s, (0.78, 0.74, 0.64)):
        rbox(s, 1.89, 1.98, 2.96, 3.02, z, z + 0.028, CLOTH, b=0.002, skip="z"); rbox(s, 1.90, 1.99, 2.89, 2.945, z, z + 0.016, CLOTH, b=0.002, skip="z")
    for (x, y) in ((2.0, 2.79), (2.03, 2.71)):
        lathe(s, (x, y, z), [(0.027, 0), (0.027, 0.058), (0.007, 0.058), (0.007, 0.04)], PAPER, n=12, creases=(1, 2))
    with paint(s, INK):
        lathe(s, (2.03, 2.4, z), [(0.03, 0), (0.033, 0.085), (0.029, 0.085), (0.027, 0.03), (0, 0.03)], PLAIN, n=10, creases=(1, 2))
    for k, c in enumerate((BLUE, RED, (0.10, 0.10, 0.11), (0.85, 0.72, 0.25))):
        with paint(s, c):
            a = k * 1.7 + 0.4; rod(s, (2.03 - 0.012 * math.cos(a), 2.4 - 0.012 * math.sin(a), z + 0.03), (2.03 + 0.027 * math.cos(a), 2.4 + 0.027 * math.sin(a), z + 0.155 + 0.008 * (k % 3)), 0.004, PLAIN, n=5)
    # guest side
    with paint(s, (0.16, 0.24, 0.34)):
        rbox(s, 2.28, 2.42, 2.76, 2.90, g, g + 0.006, PLAIN, b=0.002, skip="z")
        for (a, b, c0, c1) in ((2.28, 2.42, 2.76, 2.768), (2.28, 2.42, 2.892, 2.90), (2.28, 2.288, 2.768, 2.892), (2.412, 2.42, 2.768, 2.892)):
            box(s, a, b, c0, c1, g + 0.006, g + 0.016, PLAIN, skip="z")
    with paint(s, (0.70, 0.78, 0.80)):
        lathe(s, (2.3, 5.98, g), [(0.032, 0), (0.034, 0.01), (0.034, 0.11), (0.014, 0.13), (0.014, 0.14)], PLAIN, n=12, creases=(1,))
    with paint(s, WHITE):
        lathe(s, (2.3, 5.98, g + 0.14), [(0.017, 0), (0.017, 0.018), (0.005, 0.02), (0.005, 0.045), (0.014, 0.047), (0.014, 0.055), (0, 0.056)], PLAIN, n=8, creases=(1, 2, 3, 4, 5)); rod(s, (2.3, 5.98, g + 0.19), (2.345, 5.98, g + 0.186), 0.005, PLAIN, n=5)
    quad(s, (2.3345, 5.98, g + 0.06), "+x", 0.034, 0.034, "sorting")
    lathe(s, (2.3, 6.35, g), [(0.042, 0), (0.042, 0.008), (0.034, 0.01)], BLACK, n=14, creases=(1,)); lathe(s, (2.3, 6.35, g + 0.01), [(0.037, 0), (0.034, 0.014), (0.02, 0.03), (0.005, 0.034), (0.005, 0.042), (0, 0.044)], BRASS, n=14)


# ================================================================================================ shop window
def half_curtain(fl):
    """The half curtain of a kissaten on a brass rod in each bay of the big window (FR-357), top at 1.17 m: from the street a warm band where the dark backs
    of bench and counter were, from inside the linen behind the bench. A standing guest looks over it."""
    LIN = (0.80, 0.75, 0.64); xs = [X0 + k * (7.9 - X0) / 6 for k in range(7)]; z0, z1, y = 0.17, 1.15, 0.092
    rng = random.Random(357)
    for a, b in zip(xs, xs[1:]):
        a, b = a + 0.034, b - 0.034
        rod(fl, (a, y, z1 + 0.012), (b, y, z1 + 0.012), 0.007, BRASS, n=5)
        n = 20; w = (b - a) / n
        pts = [(a + k * w, 0.0085 * (1 if k % 2 else -1) * (0.75 + 0.5 * rng.random())) for k in range(n + 1)]
        for k in range(n):
            (xa, da), (xb, db) = pts[k], pts[k + 1]
            for (side, mat) in ((-1, "IW_Cafe_CurtainLit"), (1, CLOTH)):
                f = lambda d: (0.62 if d * side < 0 else 1.0)                                  # the valley of a fold is darker: two layers of cloth
                t = y + (0.0015 if side > 0 else 0.0); q = [(xa, t + da * 0.6, z1 + 0.03), (xb, t + db * 0.6, z1 + 0.03), (xb, t + db * 1.3, z0), (xa, t + da * 1.3, z0)]
                ca, cb = f(da), f(db); top, low = 1.0, 0.50                                     # the lamps hang over the tables: the hem gets less
                col = [(ca * top,) * 3, (cb * top,) * 3, (cb * low,) * 3, (ca * low,) * 3]
                with paint(fl, LIN) if side > 0 else contextlib.nullcontext():
                    for t3 in ((0, 1, 2), (0, 2, 3)):                                       # the same diagonal on both sides: a fold is not flat
                        fl.poly_n([q[i] for i in t3], (0, side, 0), mat, col=[col[i] for i in t3])


# ================================================================================================ staff room
def staff_room(bk, s):
    """A room of eight square metres that everybody only passes through (FR-353): the wall fan, tea things on the small fridge, cables, a folded chair."""
    xe = C.X_STAFF_E - C.PART_T / 2; xw = C.X_CORR_E + C.PART_T / 2
    # wall fan
    x, y, z = xe, 11.05, 1.93
    with paint(bk, s, (0.80, 0.80, 0.74)):
        rbox(bk, x - 0.035, x, y - 0.045, y + 0.045, z - 0.12, z + 0.06, PLAIN, b=0.006, skip="X"); rod(bk, (x - 0.03, y, z), (x - 0.13, y, z + 0.05), 0.014, PLAIN, n=6)
        c = (x - 0.2, y, z + 0.05); lathe(bk, c, [(0.0, 0.085), (0.045, 0.08), (0.052, 0.02), (0.03, 0.0)], PLAIN, n=12, axis="x")
        for r, dx in ((0.055, -0.075), (0.115, -0.068), (0.17, -0.03), (0.17, -0.012)):
            tube(s, [add(c, (dx, r * math.cos(a * math.pi / 8), r * math.sin(a * math.pi / 8))) for a in range(16)], 0.0022, PLAIN, n=3, closed=True)
        for k in range(16):
            a = k * math.pi / 8; ca, sa = math.cos(a), math.sin(a)
            tube(s, [add(c, (-0.076, 0.03 * ca, 0.03 * sa)), add(c, (-0.068, 0.115 * ca, 0.115 * sa)), add(c, (-0.03, 0.17 * ca, 0.17 * sa)), add(c, (0.0, 0.10 * ca, 0.10 * sa))], 0.0012, PLAIN, n=3, caps=False)
        for q in (-0.02, 0.02):
            rod(s, (x - 0.02, y + q, z - 0.12), (x - 0.02, y + q, z - 0.34), 0.0012, PLAIN, n=3); sphere(s, x - 0.02, y + q, z - 0.345, 0.007, PLAIN, n=6, m=4)
    with paint(s, (0.28, 0.46, 0.60)):
        for k in range(3):
            a = 0.4 + k * 2.094
            f = lambda r, t, dx: add(c, (dx, r * math.cos(a + t), r * math.sin(a + t)))
            q = [f(0.03, -0.35, -0.03), f(0.145, -0.33, -0.015), f(0.15, 0.30, -0.045), f(0.03, 0.4, -0.045)]
            s.poly_n(q, (-1, 0, 0), PLAIN); s.poly_n(q, (1, 0, 0), PLAIN)
        lathe(s, c, [(0.028, -0.03), (0.024, -0.055), (0, -0.058)], PLAIN, n=8, axis="x")
    # the small fridge: door, grip, magnets; kettle, noodles, tea, a mug on top
    fy = Y1 - 0.5
    with paint(bk, s, (0.80, 0.80, 0.76)):
        rbox(bk, 4.905, 5.395, fy - 0.018, fy, 0.03, 0.835, PLAIN, b=0.01, skip="Y")
    box(bk, 5.33, 5.345, fy - 0.034, fy - 0.018, 0.5, 0.7, STEEL)
    quad(s, (5.1, fy - 0.019, 0.62), "-y", 0.12, 0.048, "note_fridge", ); quad(s, (5.13, fy - 0.019, 0.46), "-y", 0.09, 0.09, "sorting")
    with paint(s, RED):
        lathe(s, (5.13, fy - 0.018, 0.495), [(0.009, 0), (0.008, -0.006), (0, -0.006)], PLAIN, n=8, axis="y")
    kx, ky = 5.03, Y1 - 0.2
    lathe(s, (kx, ky, 0.85), [(0.075, 0), (0.075, 0.015), (0.07, 0.02)], BLACK, n=14, creases=(1,)); lathe(s, (kx, ky, 0.87), [(0.068, 0), (0.064, 0.1), (0.05, 0.15), (0.048, 0.155)], STEEL, n=16); lathe(s, (kx, ky, 1.025), [(0.05, 0), (0.04, 0.012), (0.012, 0.016), (0.012, 0.03), (0, 0.032)], BLACK, n=12, creases=(0,))
    tube(s, [(kx + 0.05, ky - 0.03, 1.01), (kx + 0.1, ky - 0.055, 1.0), (kx + 0.11, ky - 0.06, 0.94), (kx + 0.062, ky - 0.036, 0.9)], 0.009, BLACK, n=6); rod(s, (kx - 0.055, ky + 0.03, 0.97), (kx - 0.085, ky + 0.045, 1.0), 0.012, STEEL, n=6)
    for (x, y, z) in ((5.2, Y1 - 0.13, 0.85), (5.31, Y1 - 0.15, 0.85), (5.25, Y1 - 0.14, 0.955)):
        lathe(s, (x, y, z), [(0.034, 0), (0.0475, 0.1), (0.05, 0.102), (0.05, 0.105), (0, 0.105)], PAPER, n=12, creases=(1, 3)); wrap(s, x, y, z + 0.012, z + 0.09, 0.0468, "noodle", n=12, a0=x * 40.0 % 1.2 - 0.5)
    cup(s, 5.2, Y1 - 0.33, 0.85, "IW_Cafe_CeramicCobalt", r=0.038, h=0.085, saucer=False, fill="IW_Cafe_Coffee", level=0.3, handle=2.2)
    with paint(s, (0.35, 0.50, 0.32)):
        rbox(s, 5.29, 5.37, Y1 - 0.36, Y1 - 0.25, 0.85, 0.96, PLAIN, b=0.004, skip="z")
    # router with its cables, notes on the monitor's rim, a strip of sockets on the floor
    with paint(bk, s, WHITE):
        rbox(bk, 6.35, 6.53, K0, K0 + 0.035, 1.5, 1.62, PLAIN, b=0.006, skip="y")
        rbox(s, 6.42, 6.46, K0 + 0.02, K0 + 0.3, 0.0, 0.03, PLAIN, b=0.005, skip="z")
    for k in range(3):
        box(bk, 6.38 + k * 0.018, 6.386 + k * 0.018, K0 + 0.035, K0 + 0.0355, 1.595, 1.601, "IW_Cafe_LEDGreen", skip="y")
    with paint(s, INK):
        tube(s, [(6.44, K0 + 0.02, 1.5), (6.45, K0 + 0.012, 1.3), (6.5, K0 + 0.02, 1.0), (6.62, K0 + 0.03, 0.86), (6.8, K0 + 0.06, 0.78)], 0.0035, PLAIN, n=4)
        tube(s, [(6.5, K0 + 0.02, 1.5), (6.52, K0 + 0.012, 1.2), (6.55, K0 + 0.015, 0.6), (6.5, K0 + 0.05, 0.12), (6.44, K0 + 0.06, 0.035)], 0.003, PLAIN, n=4)
        tube(s, [(6.44, K0 + 0.12, 0.035), (6.55, K0 + 0.2, 0.012), (6.6, K0 + 0.5, 0.012), (6.58, K0 + 0.3, 0.3), (6.61, K0 + 0.12, 0.7)], 0.0035, PLAIN, n=4)
    for (x, z, c, t) in ((7.47, 1.0, (0.88, 0.80, 0.30), 0.0), (7.47, 0.93, (0.86, 0.50, 0.56), 0.0)):
        with paint(s, c):
            box(s, x - 0.028, x + 0.028, K0 + 0.099, K0 + 0.1005, z - 0.028, z + 0.028, CLOTH, skip="y")
    # folded steel chair in the gap beside the desk
    ya, yb = 10.76, 11.16
    for (x, dx) in ((7.70, 0.05), (7.75, 0.05)):
        tube(s, [(x, ya, 0.0), (x + dx, ya, 0.83), (x + dx, ya + 0.03, 0.86), (x + dx, yb - 0.03, 0.86), (x + dx, yb, 0.83), (x, yb, 0.0)] if x < 7.72 else [(x, ya + 0.02, 0.0), (x + dx, ya + 0.02, 0.6), (x + dx, yb - 0.02, 0.6), (x, yb - 0.02, 0.0)], 0.011, STEEL, n=6)
    with paint(s, (0.18, 0.26, 0.40)):
        rbox(s, 7.685, 7.715, ya + 0.03, yb - 0.03, 0.30, 0.66, CLOTH, b=0.012); rbox(s, 7.71, 7.735, ya + 0.03, yb - 0.03, 0.68, 0.82, CLOTH, b=0.01)
    # over the lockers and on the cartons: prints; a clock that is as plain as the room
    quad(s, (6.3, Y1 - 0.451, 1.95), "-y", 0.42, 0.267, "carton_up"); quad(s, (7.1, Y1 - 0.451, 2.02), "-y", 0.6, 0.38, "carton_milk"); quad(s, (5.67, Y1 - 0.421, 0.2), "-y", 0.36, 0.23, "carton_up")
    with paint(bk, WHITE):
        lathe(bk, (5.9, K0, 1.98), [(0.15, 0), (0.15, 0.025), (0.138, 0.032), (0.138, 0.02)], PLAIN, n=20, axis="y", creases=(1, 2))
    from cafe_geo import cellr, sign_quad
    u0, v0, u1, v1 = cellr("paper", "clock")
    pts = [(0.137 * math.cos(a * math.pi / 10), 0.137 * math.sin(a * math.pi / 10)) for a in range(20)]
    bk.poly_n([(5.9 + p, K0 + 0.021, 1.98 + q) for p, q in pts], (0, 1, 0), "IW_Cafe_Paper", uv=[((u0 + u1) / 2 - p / 0.28 * (u1 - u0), (v0 + v1) / 2 + q / 0.28 * (v1 - v0)) for p, q in pts])


def corridor(bk, s):
    """The way to the back door (FR-353): the pipes that serve both rooms run under its ceiling; the list of the day and the long tools hang on its walls, none deeper than 6 cm."""
    a, b, y0, y1 = C.X_CORR0, C.X_CORR1, K0, Y1
    with paint(bk, (0.70, 0.70, 0.66)):
        for (dx, z, r) in ((0.05, 2.43, 0.024), (0.105, 2.445, 0.014)):
            rod(bk, (a + dx, y0, z), (a + dx, y1, z), r, PLAIN, n=6)
        for y in (10.95, 12.0, 13.1):
            box(bk, a, a + 0.135, y, y + 0.02, 2.398, 2.404, PLAIN); box(bk, a + 0.128, a + 0.135, y, y + 0.02, 2.404, C.CEIL_LOW, PLAIN, skip="zZ")
    with paint(s, (0.45, 0.36, 0.25)):                                                                      # clipboard with the list of the day, a pen on its string
        box(s, b - 0.008, b - 0.002, 12.62, 12.85, 1.28, 1.62, PLAIN, skip="X")
    quad(s, (b - 0.0095, 12.735, 1.44), "-x", 0.195, 0.275, "clean_sheet"); rbox(s, b - 0.02, b - 0.008, 12.69, 12.78, 1.585, 1.615, STEEL, b=0.003, skip="X")
    with paint(s, INK):
        tube(s, [(b - 0.012, 12.84, 1.6), (b - 0.014, 12.875, 1.45), (b - 0.012, 12.865, 1.3)], 0.0012, PLAIN, n=3); rod(s, (b - 0.012, 12.865, 1.3), (b - 0.012, 12.868, 1.17), 0.0045, PLAIN, n=5)
    # squeegee and deck brush head up in two clips, by the back door
    for (y, c, w, top) in ((13.2, (0.20, 0.36, 0.58), 0.30, 1.62), (13.45, (0.62, 0.20, 0.16), 0.20, 1.55)):
        with paint(s, (0.76, 0.76, 0.72)):
            rod(s, (b - 0.03, y, 0.28), (b - 0.03, y, top), 0.011, PLAIN, n=6)
        with paint(s, c):
            rbox(s, b - 0.05, b - 0.012, y - w / 2, y + w / 2, top, top + 0.045, PLAIN, b=0.006)
        with paint(s, INK):
            box(s, b - 0.036, b - 0.026, y - w / 2 + 0.01, y + w / 2 - 0.01, top + 0.045, top + 0.075, CLOTH, skip="z"); rbox(s, b - 0.045, b, y - 0.02, y + 0.02, 1.3, 1.33, PLAIN, b=0.004, skip="X")


# ================================================================================================ yard
def yard(o, s, zg):
    """Where the crew stands for the length of a cigarette (FR-354): two meters and their pipes, a hose on the wall, cloths on a pole, water bottles
    against cats, pots nobody waters, a crate to sit on. o: Ext_Outside (collider), s: Small_Yard (none, ends at 13 m)."""
    Y, W = C.DEPTH, 15.54
    # damp: the feet of both walls (in the chunk with the walls' texel density: on the small things' page a strip got a dark hem)
    def damp(seed, h, low, hue):
        def f(a, z):
            t = min(1.0, (z - zg) / h); k = 0.5 + 0.5 * math.sin(a * 2.3 + seed) * math.sin(a * 5.9 + seed * 2)
            v = 1.0 - (1.0 - low) * (1.0 - t) ** 1.6 * (0.55 + 0.45 * k)
            g = (1.0 - v) * 0.5
            return tuple(c * v * (1.0 + (0.12 * g if i == 1 else -0.05 * g)) for i, c in enumerate(hue))
        return f
    field(o, "x", Y + 0.002, 4.75, 9.3, zg, zg + 0.62, 1, "IW_Cafe_ExtStain", 0.31, (), damp(1.0, 0.62, 0.62, (1.0, 1.0, 1.0)))
    field(o, "x", Y + 0.002, 10.2, C.WIDTH, zg, zg + 0.62, 1, "IW_Cafe_ExtStain", 0.31, (), damp(3.0, 0.62, 0.64, (1.0, 1.0, 1.0)))
    field(o, "x", W - 0.002, -0.3, 13.4, zg, zg + 0.9, -1, "IW_Cafe_ExtStain", 0.45, (), damp(5.0, 0.9, 0.52, (0.795, 0.83, 0.917)))
    # meters, breaker box and conduits on the café wall
    with paint(o, s, GREY):
        for (x, z0, z1) in ((7.36, zg, 1.35), (7.36, 1.62, 3.86), (7.62, 1.7, 3.86)):
            rod(s, (x, Y + 0.025, z0), (x, Y + 0.025, z1), 0.016, PLAIN, n=6)
        for z in (0.5, 1.95, 2.9):
            box(s, 7.33, 7.65 if z > 1 else 7.39, Y, Y + 0.044, z, z + 0.02, PLAIN, skip="y")
    with paint(s, (0.62, 0.62, 0.58)):
        rbox(s, 7.27, 7.45, Y, Y + 0.1, 1.35, 1.62, PLAIN, b=0.008, skip="y"); rbox(s, 7.52, 7.78, Y, Y + 0.09, 1.3, 1.7, PLAIN, b=0.008, skip="y")
    quad(s, (7.36, Y + 0.101, 1.485), "+y", 0.15, 0.22, "meter_power"); box(s, 7.74, 7.755, Y + 0.09, Y + 0.096, 1.46, 1.54, BLACK, skip="y")
    # beside the back door: the cover over the pipes of the air conditioner, its drain hose, the vent of the staff room and what has run down under it
    dx, vx = 5.42, 5.86
    with paint(s, (0.70, 0.64, 0.53)):
        rbox(s, dx - 0.036, dx + 0.036, Y, Y + 0.058, 0.46, 2.44, PLAIN, b=0.012, skip="yzZ")
        for z0, z1, g in ((2.42, 2.58, 0.012), (1.46, 1.54, 0.004), (0.42, 0.48, 0.004)):
            rbox(s, dx - 0.036 - g, dx + 0.036 + g, Y, Y + 0.058 + g, z0, z1, PLAIN, b=0.012, skip="y")
    with paint(s, (0.62, 0.62, 0.58)):
        tube(s, [(dx, Y + 0.03, 0.44), (dx + 0.01, Y + 0.035, 0.2), (dx + 0.05, Y + 0.07, zg + 0.03), (dx + 0.2, Y + 0.2, zg + 0.014)], 0.011, PLAIN, n=6)
        lathe(s, (vx, Y, 1.98), [(0.088, 0), (0.088, 0.022), (0.074, 0.05), (0.03, 0.078), (0, 0.08)], PLAIN, n=12, axis="y", creases=(1,))
    box(s, vx - 0.05, vx + 0.05, Y + 0.02, Y + 0.052, 1.893, 1.9, BLACK, skip="y")

    def run(a, z):
        t = max(0.0, min(1.0, (z - 1.12) / 0.78)); side = max(0.0, 1.0 - abs(a - vx) / 0.085)
        v = 1.0 - 0.42 * side * t ** 1.3
        return (v, v * 0.995, v * 0.97)
    for a0 in (vx - 0.085, vx):
        field(o, "x", Y + 0.002, a0, a0 + 0.085, 1.12, 1.9, 1, "IW_Cafe_ExtStain", 0.13, (), run)
    # tap with a hose rolled up on its hook
    hx, hz = 6.45, 0.86
    lathe(s, (hx + 0.3, Y, zg + 0.62), [(0.022, 0), (0.02, 0.006), (0.009, 0.008), (0.009, 0.07)], BRASS, n=8, axis="y"); tube(s, [(hx + 0.3, Y + 0.06, zg + 0.62), (hx + 0.3, Y + 0.1, zg + 0.615), (hx + 0.3, Y + 0.105, zg + 0.57)], 0.009, BRASS, n=6)
    rod(s, (hx + 0.275, Y + 0.065, zg + 0.655), (hx + 0.325, Y + 0.065, zg + 0.655), 0.005, BRASS, n=5)
    box(s, hx - 0.03, hx + 0.03, Y, Y + 0.09, hz + 0.13, hz + 0.145, STEEL)
    with paint(s, (0.16, 0.40, 0.46)):
        for k in range(4):
            r, dy = 0.165 + 0.012 * (k % 2), 0.02 + k * 0.021
            tube(s, [(hx + r * math.sin(a * math.pi / 8) * (0.95 if k % 2 else 1.0), Y + dy, hz - 0.03 + (r + 0.01 * k) * math.cos(a * math.pi / 8) - (0.012 * k if 5 < a < 11 else 0)) for a in range(16)], 0.0095, PLAIN, n=6, closed=True)
        tube(s, [(hx + 0.3, Y + 0.105, zg + 0.575), (hx + 0.29, Y + 0.1, zg + 0.3), (hx + 0.2, Y + 0.08, zg + 0.18), (hx + 0.08, Y + 0.07, zg + 0.36), (hx + 0.02, Y + 0.06, hz - 0.19)], 0.0095, PLAIN, n=6)
        tube(s, [(hx - 0.12, Y + 0.085, hz - 0.14), (hx - 0.15, Y + 0.07, zg + 0.2), (hx - 0.12, Y + 0.09, zg + 0.012), (hx + 0.05, Y + 0.16, zg + 0.012)], 0.0095, PLAIN, n=6)
    # cloths of the day on a pole under the eave of the wall
    px0, px1, pz = 8.05, 9.35, 1.92
    for x in (px0 + 0.06, px1 - 0.06):
        tube(s, [(x, Y, pz + 0.1), (x, Y + 0.16, pz), (x, Y + 0.175, pz + 0.03)], 0.007, STEEL, n=5)
    with paint(s, (0.42, 0.58, 0.60)):
        rod(s, (px0, Y + 0.16, pz + 0.012), (px1, Y + 0.16, pz + 0.012), 0.012, PLAIN, n=7)
    for (x, w, d, c) in ((8.26, 0.24, 0.40, (0.80, 0.79, 0.75)), (8.53, 0.22, 0.34, (0.80, 0.79, 0.75)), (8.78, 0.2, 0.42, (0.30, 0.43, 0.60)), (9.07, 0.26, 0.55, (0.16, 0.11, 0.08))):
        cloth(s, x, Y + 0.16, pz + 0.014, w, d, d * 0.7, c, wave=26.0)
    # a crate to sit on with a cushion gone flat, the ash can, one coffee can on the coping; the crew's corner behind the stocker
    from cafe_dress import crate
    cx, cy = 9.0, 15.28
    crate(s, cx, cy, zg, "IW_Cafe_FoodYellow", top=False)
    s.poly_n([(cx - 0.22, cy - 0.17, zg + 0.3), (cx + 0.22, cy - 0.17, zg + 0.3), (cx + 0.22, cy + 0.17, zg + 0.3), (cx - 0.22, cy + 0.17, zg + 0.3)], (0, 0, 1), DUCT)
    with paint(s, (0.36, 0.30, 0.22)):
        rbox(s, cx - 0.19, cx + 0.18, cy - 0.16, cy + 0.15, zg + 0.3, zg + 0.335, CLOTH, b=0.014, skip="z")
    with paint(s, RED):
        lathe(s, (9.42, 15.36, zg), [(0.075, 0), (0.08, 0.004), (0.08, 0.2), (0.084, 0.205), (0.078, 0.205)], PLAIN, n=14, creases=(1, 3))
    lathe(s, (9.42, 15.36, zg), [(0.078, 0.205), (0.076, 0.17), (0, 0.168)], DUCT, n=14)
    lathe(s, (8.62, 15.6, 1.2 + zg + 0.04), [(0.024, 0), (0.026, 0.006), (0.026, 0.098), (0.023, 0.104), (0, 0.102)], STEEL, n=10, creases=(1, 2, 3))
    # flattened cartons tied into a bundle, leaning on the stocker's end
    for k in range(6):
        x = 8.47 + k * 0.022
        with paint(s, (0.60 - 0.02 * (k % 3), 0.46, 0.31)):
            y0, y1, h = 15.14 + 0.012 * (k % 2), 15.5 - 0.02 * (k % 3), 0.62 - 0.03 * (k % 2)
            q = [(x, y0, zg), (x, y1, zg), (x - 0.05, y1, zg + h), (x - 0.05, y0, zg + h)]; t = [(p[0] + 0.017, *p[1:]) for p in q]
            s.poly_n(t, (1, 0, 0.1), CLOTH); s.poly_n([q[0], q[3], t[3], t[0]], (0, -1, 0), CLOTH, col=None); s.poly_n([q[2], q[3], t[3], t[2]], (0, 0, 1), CLOTH)
    # bottles of water along the wall: they keep the cats away, people say
    for k, x in enumerate((10.35, 10.55, 10.8, 11.55, 12.2)):
        y = 15.42 + 0.03 * (k % 2)
        lathe(s, (x, y, zg), [(0.045, 0), (0.047, 0.02), (0.047, 0.19), (0.015, 0.27), (0.015, 0.285)], "IW_Cafe_Water", n=8)
        with paint(s, (WHITE, BLUE)[k % 2]):
            lathe(s, (x, y, zg + 0.285), [(0.017, 0), (0.017, 0.018), (0, 0.018)], PLAIN, n=8, creases=(1,))
    # pots
    import cafe_dress as D
    for (x, y, r, h, c, n, ph) in ((9.8, 15.36, 0.12, 0.2, (0.60, 0.33, 0.20), 9, 0.42), (10.08, 15.4, 0.09, 0.15, (0.58, 0.31, 0.19), 0, 0), (13.18, 12.6, 0.14, 0.24, (0.62, 0.62, 0.58), 12, 0.6)):
        with paint(s, c):
            lathe(s, (x, y, zg), [(r * 0.72, 0), (r * 0.94, h * 0.82), (r, h * 0.82), (r, h), (r * 0.88, h), (r * 0.84, h * 0.86)], CLOTH, n=12, creases=(1, 2, 3, 4))
        with paint(s, (0.17, 0.12, 0.08)):
            disc(s, (x, y, zg + h * 0.87), r * 0.85, CLOTH, n=12)
        if n:
            D.plant(s, x, y, zg + h * 0.87, ph, n, r * 1.1)
        else:
            for a in range(3):
                rod(s, (x, y, zg + h * 0.8), (x + 0.05 * math.cos(a * 2.2), y + 0.05 * math.sin(a * 2.2), zg + h + 0.1 + 0.03 * a), 0.003, "IW_Cafe_OakLight", n=3)
    # broom and dustpan beside the back door, under the lamp
    bx = 5.02
    rod(s, (bx, Y + 0.09, zg + 0.16), (bx + 0.03, Y + 0.03, zg + 1.3), 0.011, "IW_Cafe_OakLight", n=6)
    with paint(s, (0.58, 0.46, 0.25)):
        sweep(s, [(-0.02, 0.17), (-0.045, 0.0), (0.045, 0.0), (0.02, 0.17)], bx - 0.13, bx + 0.13, lambda u, d, h: (bx + (u - bx) * (1.0 if h < 0.1 else 0.45), Y + 0.1 + d, zg + h), CLOTH, nu=2)
    with paint(s, (0.20, 0.42, 0.36)):
        s.poly_n([(bx + 0.2, Y + 0.03, zg + 0.02), (bx + 0.46, Y + 0.03, zg + 0.02), (bx + 0.44, Y + 0.012, zg + 0.27), (bx + 0.22, Y + 0.012, zg + 0.27)], (0, 1, 0.05), PLAIN)
        for q in ((bx + 0.2, bx + 0.21), (bx + 0.45, bx + 0.46)):
            box(s, q[0], q[1], Y + 0.005, Y + 0.075, zg + 0.02, zg + 0.24, PLAIN)
        box(s, bx + 0.21, bx + 0.45, Y + 0.005, Y + 0.06, zg + 0.24, zg + 0.25, PLAIN); rod(s, (bx + 0.33, Y + 0.02, zg + 0.25), (bx + 0.33, Y + 0.02, zg + 0.62), 0.009, PLAIN, n=5)
    # the mop sink: a real basin with its brass tap, and the drain it runs into
    quad(s, (4.95, 14.62, zg + 0.003), "+z", 0.3, 0.3, "drain")


def mop_sink(o, zg):
    x0, x1, y0, y1, zt = 2.9, 3.5, 14.04, 14.5, zg + 0.5
    box(o, x0, x1, y0, y1, zg, zt, STEEL, skip="zZ")
    i, zb = 0.045, zg + 0.24
    for (a, b, c0, c1) in ((x0, x1, y0, y0 + i), (x0, x1, y1 - i, y1), (x0, x0 + i, y0 + i, y1 - i), (x1 - i, x1, y0 + i, y1 - i)):
        o.poly_n([(a, c0, zt), (b, c0, zt), (b, c1, zt), (a, c1, zt)], (0, 0, 1), STEEL)
    q = [(x0 + i, y0 + i), (x1 - i, y0 + i), (x1 - i, y1 - i), (x0 + i, y1 - i)]
    for k, n in enumerate(((0, 1, 0), (-1, 0, 0), (0, -1, 0), (1, 0, 0))):
        a, b = q[k], q[(k + 1) % 4]
        o.poly_n([(*a, zb), (*b, zb), (*b, zt), (*a, zt)], n, STEEL, col=[(0.45, 0.44, 0.42)] * 2 + [(0.9, 0.9, 0.9)] * 2)
    o.poly_n([(*p, zb) for p in q], (0, 0, 1), STEEL, col=[(0.42, 0.41, 0.38)] * 4)
