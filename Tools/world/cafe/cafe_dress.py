"""cafe_dress.py - the detail pass over よたか珈琲店 (graphics loop r1: IN-2, IN-9, IN-10, IN-11, IN-12, IN-14; DECISIONS FR-210..): coffee bar, siphon
corner, upholstery, lamps, things guests and staff just put down, back rooms and yard. Same frame and chunks as cafe_geo.py, which calls these
functions; round shapes from cafe_shapes.py. Nothing here moves a wall, a door, a seat or an interactable; what the player walks against keeps
its old outline (soft parts lie inside the old boxes), and small things go to the Small_* objects, which carry no collider."""
import math

import cafe_common as C
from cafe_lib import MB, add, box, cyl, lm_key, mul, rod, sphere
from cafe_shapes import (arc, bulb, button, channel_back, cup, cup_stack, disc, lathe, paper_cup, rbox, ring_stain, roll_profile, seat_profile, sweep,
                         tube, tumbler, window_glint)

STEEL, BRASS, BLACK, WOOD = "IW_Cafe_Stainless", "IW_Cafe_Brass", "IW_Cafe_SteelBlack", "IW_Cafe_WalnutPlain"
CER, PAPER, CREAM, BROWN = "IW_Cafe_Ceramic", "IW_Cafe_CupPaper", "IW_Cafe_FoodCream", "IW_Cafe_FoodBrown"
SMALL = "IW_Cafe_Small"
YS, Y1 = C.Y_SERVICE, C.DEPTH - C.WALL_T


def quad(mb, c, ax, w, h, name, turn=0.0, atlas="small", mat=SMALL):
    """A print of an atlas on a flat quad: ax as cafe_geo.sign_quad; for '+z' the sheet may be turned (degrees)."""
    from cafe_geo import cellr, sign_quad
    if ax != "+z" or not turn:
        sign_quad(mb, c, ax, w, h, mat, cellr(atlas, name)); return
    a = math.radians(turn); ca, sa = math.cos(a), math.sin(a)
    u0, v0, u1, v1 = cellr(atlas, name)
    pts = [(c[0] + x * ca - y * sa, c[1] + x * sa + y * ca, c[2]) for x, y in ((w / 2, -h / 2), (-w / 2, -h / 2), (-w / 2, h / 2), (w / 2, h / 2))]
    uv = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    mb.poly(pts[::-1], mat, uv[::-1])


# ================================================================================================ the bar
def counter_light(j):
    """IN-2: the warm LED line under the overhang of the ledge; the baked spots under it are cafe_place 'counter_*'."""
    j.poly_n([(2.425, 1.02, 1.0295), (2.45, 1.02, 1.0295), (2.45, 7.18, 1.0295), (2.425, 7.18, 1.0295)], (0, 0, -1), "IW_Cafe_LedLine")
    j.poly_n([(2.425, 1.02, 1.012), (2.425, 7.18, 1.012), (2.425, 7.18, 1.0295), (2.425, 1.02, 1.0295)], (1, 0, 0), "IW_Cafe_LedLine")


def pastry_case(bar, s):
    """IN-12: lit case on the ledge, two decks, ten pieces and their price tags; the work top behind it stays free (order slip)."""
    x0, x1, y0, y1, z0, z1 = 1.94, 2.42, 1.1, 2.1, 1.07, 1.5
    box(bar, x0, 2.1, y0, y1, 0.92, z0, BLACK, skip="z")
    rbox(bar, x0 - 0.005, x1 + 0.005, y0 - 0.005, y1 + 0.005, z0, z0 + 0.035, BLACK, b=0.006, skip="z")
    rbox(bar, x0 - 0.005, x1 + 0.005, y0 - 0.005, y1 + 0.005, z1 - 0.02, z1, STEEL, b=0.006)
    for (x, y) in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):                                       # corner posts
        box(bar, x - 0.006, x + 0.006, y - 0.006, y + 0.006, z0 + 0.035, z1 - 0.02, STEEL, skip="zZ")
    for (a, b, n) in (((x1, y0), (x1, y1), (1, 0, 0)), ((x0, y0), (x1, y0), (0, -1, 0)), ((x0, y1), (x1, y1), (0, 1, 0)), ((x1, y0), (x1, y1), (-1, 0, 0)), ((x0, y0), (x1, y0), (0, 1, 0)), ((x0, y1), (x1, y1), (0, -1, 0))):
        bar.poly_n([(*a, z0 + 0.035), (*b, z0 + 0.035), (*b, z1 - 0.02), (*a, z1 - 0.02)], n, "IW_Cafe_Glass")
    box(bar, x1 - 0.05, x1 - 0.02, y0 + 0.03, y1 - 0.03, z1 - 0.032, z1 - 0.021, "IW_Cafe_PastryLight", skip="Z")
    zs = z0 + 0.23
    box(bar, x0 + 0.02, x1 - 0.12, y0 + 0.012, y1 - 0.012, zs, zs + 0.006, "IW_Cafe_GlassRim")     # upper deck, frosted edge
    lower, upper = z0 + 0.036, zs + 0.007
    box(s, x0 + 0.03, x1 - 0.05, y0 + 0.04, y1 - 0.04, lower - 0.001, lower + 0.004, PAPER, skip="z")
    y = y0 + 0.13
    for k in range(2):
        croissant(s, 2.24, y + k * 0.15, lower + 0.004, 0.2 + k * 0.5); croissant(s, 2.09, y + 0.03 + k * 0.15, lower + 0.004, -0.4)
    for k in range(2):
        bun(s, 2.25, y0 + 0.47 + k * 0.13, lower + 0.004, "IW_Cafe_FoodYellow"); bun(s, 2.1, y0 + 0.49 + k * 0.13, lower + 0.004, "IW_Cafe_Crust", 0.9)
    for k in range(2):
        sandwich(s, 2.2, y0 + 0.77 + k * 0.1, lower + 0.004)
    for k in range(3):
        cake(s, 2.16, y0 + 0.16 + k * 0.14, upper, k)
    for k in range(3):                                                                             # custard puddings in glasses
        yy = y0 + 0.6 + k * 0.12
        lathe(s, (2.17, yy, upper), [(0.026, 0), (0.034, 0.045)], "IW_Cafe_FoodYellow", n=10); disc(s, (2.17, yy, upper + 0.045), 0.034, BROWN, n=10)
    for (k, yy, z, x) in ((1, y0 + 0.2, lower, x1 - 0.045), (2, y0 + 0.47, lower, x1 - 0.045), (3, y0 + 0.62, lower, x1 - 0.045), (8, y0 + 0.82, lower, x1 - 0.045),
                          (6, y0 + 0.16, upper, x1 - 0.125), (7, y0 + 0.36, upper, x1 - 0.125), (5, y0 + 0.72, upper, x1 - 0.125)):
        quad(s, (x, yy, z + 0.02), "+x", 0.07, 0.035, "tag_%d" % k)


def croissant(mb, x, y, z, a):
    pts = [(x + 0.055 * math.cos(a + t) - 0.03 * math.cos(a), y + 0.055 * math.sin(a + t) - 0.03 * math.sin(a), z + 0.02) for t in (-1.3, -0.75, -0.25, 0.25, 0.75, 1.3)]
    tube(mb, pts, 0.02, "IW_Cafe_Crust", n=6, rs=[0.004, 0.017, 0.024, 0.024, 0.017, 0.004], caps=False)


def bun(mb, x, y, z, mat, k=1.0):
    lathe(mb, (x, y, z), [(0.03 * k, 0.0), (0.046 * k, 0.012), (0.042 * k, 0.03), (0.022 * k, 0.041), (0.0, 0.044)], mat, n=8)


def sandwich(mb, x, y, z):
    for k, (m, h) in enumerate((("IW_Cafe_FoodCream", 0.014), ("IW_Cafe_FoodYellow", 0.012), ("IW_Cafe_FoodCream", 0.014))):
        z1 = z + h
        a, b, c = (x - 0.05, y - 0.03), (x + 0.05, y - 0.03), (x + 0.05, y + 0.045)
        for p, q in ((a, b), (b, c), (c, a)):
            n = (q[1] - p[1], p[0] - q[0], 0)
            mb.poly_n([(*p, z), (*q, z), (*q, z1), (*p, z1)], n, m)
        if k == 2:
            mb.poly_n([(*a, z1), (*b, z1), (*c, z1)], (0, 0, 1), m)
        z = z1


def cake(mb, x, y, z, k):
    a, m = (CREAM, "IW_Cafe_FoodRed") if k < 1 else (CREAM, "IW_Cafe_FoodYellow") if k < 2 else (BROWN, BROWN)
    disc(mb, (x, y, z + 0.004), 0.055, CER, n=10)
    p = [(x + 0.05, y), (x - 0.045, y - 0.032), (x - 0.045, y + 0.032)]
    for (z0, z1, mm) in ((z + 0.005, z + 0.035, a), (z + 0.035, z + 0.045, m)):
        for i in range(3):
            q, r = p[i], p[(i + 1) % 3]
            mb.poly_n([(*q, z0), (*r, z0), (*r, z1), (*q, z1)], ((q[0] + r[0]) / 2 - x + 0.013, (q[1] + r[1]) / 2 - y, 0), mm)
    mb.poly_n([(*q, z + 0.045) for q in p], (0, 0, 1), m)


def register(bar, s):
    """IN-12: a tablet on a stem for the staff, a small customer display, a printer with its paper out. The till drawer is the kit under the counter."""
    from cafe_geo import cellr, sign_quad
    rbox(bar, 2.17, 2.37, 2.47, 2.73, 1.07, 1.085, BLACK, skip="z")
    rod(bar, (2.27, 2.6, 1.085), (2.22, 2.6, 1.26), 0.012, STEEL, n=6)
    t = MB()                                                                                       # tablet, leaning back towards the guest
    rbox(t, -0.007, 0.007, -0.15, 0.15, -0.105, 0.105, "IW_Cafe_PlasticBlack", b=0.004)
    sign_quad(t, (-0.0075, 0, 0), "-x", 0.27, 0.185, "IW_Cafe_ScreenPOS", cellr("extra", "pos"))
    ca, sa = math.cos(0.45), math.sin(0.45)
    bar.extend(t, lambda p: (2.2 + p[0] * ca + p[2] * sa, 2.6 + p[1], 1.31 - p[0] * sa + p[2] * ca))
    rod(bar, (2.32, 2.6, 1.085), (2.33, 2.6, 1.2), 0.008, BLACK, n=6)
    rbox(bar, 2.325, 2.36, 2.51, 2.69, 1.19, 1.26, "IW_Cafe_PlasticBlack", b=0.004)
    sign_quad(bar, (2.361, 2.6, 1.225), "+x", 0.16, 0.052, "IW_Cafe_DisplayVFD", cellr("extra", "vfd_customer"))
    rbox(bar, 1.66, 1.84, 2.55, 2.70, 0.92, 1.03, "IW_Cafe_PlasticWhite", b=0.012, skip="z")
    box(bar, 1.68, 1.82, 2.553, 2.57, 1.029, 1.031, BLACK, skip="z")
    u0, v0, u1, v1 = cellr("small", "slip_2"); prof = [(0.0, 0.0), (0.010, 0.035), (0.004, 0.07), (-0.022, 0.095)]     # the last slip, printed side to the staff
    for k in range(3):
        (d0, h0), (d1, h1) = prof[k], prof[k + 1]; a, b = v0 + (v1 - v0) * k / 3, v0 + (v1 - v0) * (k + 1) / 3
        q = [(1.705, 2.562 + d0, 1.03 + h0), (1.795, 2.562 + d0, 1.03 + h0), (1.795, 2.562 + d1, 1.03 + h1), (1.705, 2.562 + d1, 1.03 + h1)]
        s.poly_n(q, (0, 1, 0), SMALL, uv=[(u1, a), (u0, a), (u0, b), (u1, b)]); s.poly_n(q, (0, -1, 0), PAPER)


def change_machine(bar):
    """The coin changer (review B3): grey body with broken edges, a black face to the guest with note mouth, coin funnel, display and coin tray."""
    from cafe_geo import cellr, sign_quad
    x0, x1, y0, y1, z0, z1 = 2.1, 2.43, 2.92, 3.22, 1.07, 1.40
    bar.tint = (0.66, 0.64, 0.61)
    rbox(bar, x0, x1, y0, y1, z0, z1, "IW_Cafe_SteelGrey", b=0.014, skip="z")
    bar.tint = None
    # what the staff see of it (FR-724: a plain pale box beside the till, five judges): the joint between cabinet and front, a vent and a type plate on both sides; at the
    # back the door to the coin hoppers with its lock, and the cable. Flat things 1.5 mm before the sheet, with their edges in it
    for s, y in ((-1, y0), (1, y1)):
        box(bar, 2.355, 2.359, y - 0.0015, y + 0.0015, z0 + 0.016, z1 - 0.016, "IW_Cafe_PlasticBlack", skip="y" if s > 0 else "Y")
        for k in range(6):
            box(bar, 2.15, 2.29, y - 0.0015, y + 0.0015, 1.265 + k * 0.016, 1.272 + k * 0.016, "IW_Cafe_PlasticBlack", skip="y" if s > 0 else "Y")
        box(bar, 2.15, 2.205, y - 0.0015, y + 0.0015, 1.115, 1.145, PAPER, skip="y" if s > 0 else "Y")
    for a, b, c, d in ((y0 + 0.03, y1 - 0.03, 1.352, 1.355), (y0 + 0.03, y1 - 0.03, 1.105, 1.108), (y0 + 0.03, y0 + 0.033, 1.108, 1.352), (y1 - 0.033, y1 - 0.03, 1.108, 1.352)):
        box(bar, x0 - 0.0015, x0 + 0.0015, a, b, c, d, "IW_Cafe_PlasticBlack", skip="X")
    lathe(bar, (x0, y0 + 0.06, 1.235), [(0.011, 0.0), (0.011, -0.004), (0.0, -0.004)], STEEL, n=8, axis="x")
    tube(bar, [(x0 + 0.004, y1 - 0.05, 1.088), (x0 - 0.010, y1 - 0.05, 1.084), (x0 - 0.014, y1 - 0.035, 1.075), (x0 - 0.010, y1 + 0.10, 1.075)], 0.004, "IW_Cafe_PlasticBlack", n=5)
    rbox(bar, 2.42, 2.442, 2.945, 3.195, 1.085, 1.385, "IW_Cafe_PlasticBlack", b=0.005, skip="x")
    rbox(bar, 2.436, 2.456, 2.965, 3.095, 1.325, 1.352, "IW_Cafe_Stainless", b=0.004, skip="x")            # note mouth: steel lip, dark slot
    box(bar, 2.456, 2.4565, 2.975, 3.085, 1.335, 1.341, "IW_Cafe_PlasticBlack", skip="x")
    lathe(bar, (2.441, 3.145, 1.338), [(0.024, 0.0), (0.024, 0.008), (0.018, 0.008), (0.008, -0.001), (0.0, -0.001)], "IW_Cafe_Stainless", n=12, axis="x", creases=(1, 2))   # coin funnel
    sign_quad(bar, (2.4425, 3.07, 1.245), "+x", 0.16, 0.075, "IW_Cafe_DisplayVFD", cellr("extra", "vfd_change"))
    rbox(bar, 2.36, 2.47, 2.985, 3.155, 1.085, 1.10, "IW_Cafe_Stainless", b=0.004)                         # coin tray with a rim
    for (a0, a1, b0, b1) in ((2.462, 2.47, 2.985, 3.155), (2.442, 2.47, 2.985, 2.992), (2.442, 2.47, 3.148, 3.155)):
        box(bar, a0, a1, b0, b1, 1.10, 1.116, "IW_Cafe_Stainless", skip="z")
    box(bar, 2.2, 2.34, 2.98, 3.16, 1.4, 1.404, "IW_Cafe_PlasticBlack", skip="z")                          # rubber mat with a pen on it
    rod(bar, (2.23, 3.0, 1.408), (2.3, 3.12, 1.408), 0.004, "IW_Cafe_PlasticWhite", n=5)


def grinder(bar, s, y):
    """A conical grinder: body, dosing fork, clear hopper full of beans."""
    zt = 0.92
    rbox(bar, 1.80, 2.0, y - 0.075, y + 0.075, zt, zt + 0.03, BLACK, b=0.01, skip="z")
    rbox(bar, 1.88, 2.02, y - 0.07, y + 0.07, zt + 0.03, zt + 0.36, BLACK, b=0.018, skip="z")
    rbox(bar, 1.79, 1.9, y - 0.045, y + 0.045, zt + 0.24, zt + 0.33, BLACK, b=0.014)
    lathe(bar, (1.825, y, zt + 0.2), [(0.018, 0), (0.024, 0.04)], STEEL, n=8)
    for sy in (-1, 1):
        rod(bar, (1.88, y + sy * 0.022, zt + 0.17), (1.80, y + sy * 0.022, zt + 0.165), 0.005, STEEL, n=4)
    lathe(bar, (1.945, y, zt + 0.36), [(0.045, 0.0), (0.045, 0.02)], STEEL, n=12)
    lathe(s, (1.945, y, zt + 0.38), [(0.038, 0.0), (0.078, 0.075), (0.08, 0.19)], "IW_Cafe_GlassSmall", n=12)
    lathe(s, (1.945, y, zt + 0.38), [(0.034, 0.0), (0.072, 0.074), (0.072, 0.165)], "IW_Cafe_BeanJar", n=12)      # full: 8 cm of clear glass under the lid cannot be seen (C5D-5, FR-632)
    disc(s, (1.945, y, zt + 0.545), 0.071, "IW_Cafe_BeanJar", n=12)
    lathe(s, (1.945, y, zt + 0.565), [(0.083, 0.0), (0.083, 0.012), (0.02, 0.02), (0.018, 0.034), (0.0, 0.034)], BLACK, n=12, creases=(1,))


def espresso(bar, s):
    """IN-12: a two-group machine: rounded steel body, drip tray, group heads with black portafilters, steam wands, cup rail; its steel back with
    the shop's bird faces the guests."""
    zt = 0.92
    x0, x1, y0, y1 = 1.70, 2.10, 3.6, 4.42
    for y in (3.68, 4.34):
        for x in (1.74, 2.05):
            cyl(bar, x, y, zt, zt + 0.03, 0.018, BLACK, n=6, caps=(False, False))
    rbox(bar, x0 - 0.02, x1, y0 + 0.02, y1 - 0.02, zt + 0.03, zt + 0.1, STEEL, b=0.012)
    box(bar, x0 - 0.01, x0 + 0.17, y0 + 0.05, y1 - 0.05, zt + 0.1, zt + 0.102, "IW_Cafe_Duct", skip="z")     # drip grid
    rbox(bar, 1.90, x1 + 0.005, y0, y1, zt + 0.1, zt + 0.26, STEEL, b=0.012, skip="zZ")
    rbox(bar, x0, x1 + 0.01, y0 - 0.01, y1 + 0.01, zt + 0.25, zt + 0.44, STEEL, b=0.03)
    box(bar, x0 - 0.002, x0, y0 + 0.06, y1 - 0.06, zt + 0.30, zt + 0.39, "IW_Cafe_PlasticBlack", skip="X")
    lathe(bar, (x0 - 0.004, 4.01, zt + 0.345), [(0.034, 0.0), (0.034, -0.008), (0.0, -0.008)], CER, n=12, axis="x", inside=True)
    for (y, m) in ((3.74, "IW_Cafe_LEDRed"), (3.77, "IW_Cafe_GlassRim"), (4.25, "IW_Cafe_GlassRim"), (4.28, "IW_Cafe_GlassRim")):
        box(bar, x0 - 0.006, x0 - 0.002, y - 0.007, y + 0.007, zt + 0.335, zt + 0.35, m, skip="X")
    for y in (3.82, 4.2):
        lathe(bar, (x0 + 0.06, y, zt + 0.25), [(0.045, 0.0), (0.045, -0.035), (0.036, -0.04), (0.036, -0.062), (0.0, -0.062)], STEEL, n=12, creases=(1, 3), inside=True)
        tube(bar, [(x0 + 0.03, y, zt + 0.203), (x0 - 0.04, y, zt + 0.2), (x0 - 0.17, y, zt + 0.175)], 0.013, "IW_Cafe_PlasticBlack", n=6, rs=[0.008, 0.012, 0.015])
        for sy in (-1, 1):
            rod(bar, (x0 + 0.06, y, zt + 0.19), (x0 + 0.06, y + sy * 0.018, zt + 0.165), 0.006, STEEL, n=4)
    for (y, d) in ((y0 + 0.05, -1), (y1 - 0.05, 1)):
        tube(bar, [(x0 + 0.03, y, zt + 0.27), (x0 - 0.03, y + d * 0.01, zt + 0.25), (x0 - 0.045, y + d * 0.03, zt + 0.12)], 0.006, STEEL, n=5)
        rod(bar, (x0 + 0.02, y, zt + 0.36), (x0 - 0.04, y, zt + 0.36), 0.014, "IW_Cafe_PlasticBlack", n=6)
    zr = zt + 0.44
    tube(bar, [(x0 + 0.03, y0 + 0.03, zr + 0.045), (x1 - 0.02, y0 + 0.03, zr + 0.045), (x1 - 0.02, y1 - 0.03, zr + 0.045), (x0 + 0.03, y1 - 0.03, zr + 0.045)], 0.006, STEEL, n=5, closed=True)
    for (x, y) in ((x0 + 0.03, y0 + 0.03), (x1 - 0.02, y0 + 0.03), (x1 - 0.02, y1 - 0.03), (x0 + 0.03, y1 - 0.03), (x1 - 0.02, 4.01), (x0 + 0.03, 4.01)):
        cyl(bar, x, y, zr, zr + 0.045, 0.004, STEEL, n=4, caps=(False, False))
    for k in range(8):
        x, y = 1.80 + (k // 4) * 0.13, 3.72 + (k % 4) * 0.19 + (k // 4) * 0.03
        cup(s, x, y, zr, CER, r=0.041, h=0.058, n=12, saucer=False, fill=CER, handle=0.6 * k, inner=False, lite=True)
    quad(s, (x1 + 0.0112, 4.01, zt + 0.345), "+x", 0.11, 0.11, "bird")
    # tamper mat, tamper, cloths, knock box, milk jugs
    rbox(s, 1.70, 1.92, 4.44, 4.54, zt, zt + 0.012, "IW_Cafe_Rubber", b=0.003, skip="z")
    lathe(s, (1.8, 4.49, zt + 0.012), [(0.029, 0), (0.029, 0.018), (0.009, 0.026), (0.008, 0.05), (0.018, 0.068), (0.013, 0.09), (0, 0.092)], STEEL, n=10, creases=(1,))
    cloth(s, 1.72, 3.5, zt, 0.12, 0.09, "IW_Cafe_FabricGreen", 0.3)
    rbox(bar, 1.76, 1.94, 4.57, 4.73, zt, zt + 0.11, BLACK, b=0.01, skip="z"); rod(s, (1.77, 4.65, zt + 0.105), (1.93, 4.65, zt + 0.105), 0.013, "IW_Cafe_Rubber", n=6)
    for (x, y, k) in ((1.86, 4.88, 1.0), (1.78, 5.0, 0.8)):
        jug(s, x, y, zt, 0.042 * k, 0.11 * k)


def jug(mb, x, y, z, r, h, mat=STEEL):
    lathe(mb, (x, y, z), [(r * 0.95, 0), (r, h * 0.25), (r * 0.78, h * 0.75), (r * 0.86, h)], mat, n=12)
    disc(mb, (x, y, z + h * 0.8), r * 0.76, "IW_Cafe_Duct", n=12)
    tube(mb, [(x + r * 0.8, y, z + h * 0.85), (x + r * 1.6, y, z + h * 0.8), (x + r * 1.55, y, z + h * 0.35), (x + r * 0.95, y, z + h * 0.25)], 0.004, mat, n=4, caps=False)


def cloth(mb, x, y, z, w, d, mat, turn=0.0):
    """A folded cloth: three soft layers."""
    t = MB()
    for k in range(3):
        g = k * 0.004
        rbox(t, -w / 2 + g, w / 2 - g * 0.5, -d / 2 + g * 0.5, d / 2 - g, k * 0.008, (k + 1) * 0.008, mat, b=0.003, skip="z")
    c, s = math.cos(turn), math.sin(turn)
    mb.extend(t, lambda p: (x + p[0] * c - p[1] * s, y + p[0] * s + p[1] * c, z + p[2]))


def back_bar(bar, s):
    """Batch brewer with its glass pot, hot-water tower, syrup bottles, paper cups, lids, glasses and cups on the open shelves."""
    z = 0.86
    rbox(bar, 0.26, 0.42, 2.0, 2.5, z, z + 0.6, STEEL, b=0.015, skip="zx")
    rbox(bar, 0.26, 0.62, 2.0, 2.5, z + 0.42, z + 0.6, STEEL, b=0.015)
    rbox(bar, 0.26, 0.62, 2.0, 2.5, z, z + 0.05, STEEL, b=0.01, skip="z")
    box(bar, 0.62, 0.622, 2.06, 2.44, z + 0.47, z + 0.56, "IW_Cafe_PlasticBlack", skip="x"); box(bar, 0.622, 0.624, 2.1, 2.12, z + 0.51, z + 0.52, "IW_Cafe_LEDRed", skip="x")
    for y in (2.13, 2.37):
        lathe(s, (0.52, y, z + 0.052), [(0.066, 0), (0.078, 0.05), (0.07, 0.11), (0.045, 0.15), (0.05, 0.165)], "IW_Cafe_GlassDark", n=12)
        lathe(s, (0.52, y, z + 0.052), [(0.067, 0.0), (0.0785, 0.05), (0.0785, 0.07)], "IW_Cafe_Coffee", n=12)
        tube(s, [(0.57, y, z + 0.2), (0.64, y, z + 0.19), (0.645, y, z + 0.09), (0.6, y, z + 0.08)], 0.008, "IW_Cafe_PlasticBlack", n=5)
    rbox(bar, 0.26, 0.56, 2.7, 2.95, z, z + 0.5, STEEL, b=0.02, skip="z")
    tube(bar, [(0.55, 2.825, z + 0.36), (0.62, 2.825, z + 0.36), (0.635, 2.825, z + 0.3)], 0.01, STEEL, n=6); box(bar, 0.56, 0.563, 2.76, 2.89, z + 0.39, z + 0.45, "IW_Cafe_PlasticBlack", skip="x")
    rbox(bar, 0.28, 0.6, 1.2, 1.6, z, z + 0.05, BLACK, b=0.006, skip="z")                                 # syrup rack, two rows
    rbox(bar, 0.28, 0.44, 1.2, 1.6, z + 0.05, z + 0.14, BLACK, b=0.006, skip="z")
    for k in range(9):
        y, x, zz = 1.245 + (k % 5) * 0.077 + (k // 5) * 0.035, (0.36, 0.52)[k // 5], z + (0.14, 0.05)[k // 5]
        m = ("IW_Cafe_FoodBrown", "IW_Cafe_FoodRed", "IW_Cafe_FoodGreen", "IW_Cafe_FoodYellow", "IW_Cafe_Crust")[(k * 2) % 5]
        lathe(s, (x, y, zz), [(0.029, 0), (0.029, 0.15), (0.011, 0.19), (0.011, 0.215)], m, n=6)
        lathe(s, (x, y, zz), [(0.0295, 0.045), (0.0295, 0.12)], PAPER, n=6)
        cyl(s, x, y, zz + 0.215, zz + 0.235, 0.013, BLACK, n=5, caps=(False, True))
    # paper cups upside down: two stacks pushed together, one far off, one cup left out (critic r3 20: five stacks 28 cm apart looked like a pattern)
    for (x, y, count, r) in ((0.40, 3.22, 5, 0.043), (0.435, 3.318, 3, 0.043), (0.385, 4.27, 4, 0.036), (0.50, 3.56, 1, 0.043)):
        cup_stack(s, x, y, z, count, r=r, step=0.024, n=12)
    for k in range(3):
        cyl(s, 0.45, 4.72 + k * 0.12, z, z + 0.07 + k * 0.02, 0.046, "IW_Cafe_PlasticWhite", n=10)          # lids
        lathe(s, (0.45, 5.12 + k * 0.095, z), [(0.036, 0), (0.044, 0.09)], "IW_Cafe_Cardboard", n=8)        # sleeves
    cloth(s, 0.5, 5.75, z, 0.2, 0.14, "IW_Cafe_FabricGreen", 0.1)
    shelf_goods(s)
    # order slips on their rail over the work side of the ledge
    box(s, 2.092, 2.099, 4.85, 5.5, 0.985, 1.005, STEEL, skip="X")
    for k in range(4):
        quad(s, (2.091, 4.95 + k * 0.13, 0.945), "-x", 0.07, 0.1, "slip_%d" % (k + 1))


def shelf_goods(s):
    """The two long shelves on the slat wall (FR-355): things in groups with gaps between them, as people put them away; before, one cup every
    half metre. Cups upside down in short stacks, beans to take home, jars, tins, a crate, a plant that hangs down."""
    from cafe_geo import cellr
    from cafe_work import wrap
    lo, hi = 1.78, 2.28

    def bag(x, y, z, k, lean=0.0, w=0.085, h=0.165, d=0.055):
        u0, v0, u1, v1 = cellr("small", "bag_%d" % k); f = lambda t: (u0 + (u1 - u0) * (0.03 + 0.94 * t[0]), v0 + (v1 - v0) * (0.02 + 0.96 * t[1])); hw, zt = w / 2, z + h * 0.86
        fr = [(x + d / 2, y - hw, z), (x + d / 2, y + hw, z), (x + d / 2 - lean, y + hw, zt), (x + d / 2 - lean, y - hw, zt)]; ba = [(p[0] - d, p[1], p[2]) for p in fr]; e = [(x - lean, y - hw, z + h), (x - lean, y + hw, z + h)]
        s.poly_n(fr, (1, 0, 0), SMALL, uv=[f(t) for t in ((1, 0), (0, 0), (0, 0.86), (1, 0.86))]); s.poly_n([fr[3], fr[2], e[1], e[0]], (1, 0, 0.6), SMALL, uv=[f(t) for t in ((1, 0.86), (0, 0.86), (0, 1), (1, 1))])
        for a, b, n in ((0, 3, (0, -1, 0)), (1, 2, (0, 1, 0))):
            s.poly_n([fr[a], ba[a], ba[b], fr[b]], n, SMALL, uv=[f(t) for t in ((0.02, 0.05), (0.1, 0.05), (0.1, 0.8), (0.02, 0.8))], col=[(0.8, 0.8, 0.8)] * 4); s.poly_n([fr[b], ba[b], e[a and 1]], n, SMALL, uv=[f(t) for t in ((0.02, 0.8), (0.1, 0.8), (0.06, 0.95))], col=[(0.8, 0.8, 0.8)] * 3)

    def stack(x, y, z, n, m, r=0.042, h=0.062, step=0.028):
        prof = []
        for k in range(n):
            prof += [(r, k * step), (r * 0.96, k * step + (step if k < n - 1 else h * 0.55))]
        lathe(s, (x, y, z), prof + [(r * 0.6, (n - 1) * step + h), (0, (n - 1) * step + h)], m, n=9, creases=tuple(range(1, 2 * n - 1)))

    def jar(x, y, z, r, h):
        lathe(s, (x, y, z), [(r * 0.94, 0), (r, h * 0.72), (r * 0.75, h)], "IW_Cafe_BeanJar", n=9); lathe(s, (x, y, z + h), [(r * 0.84, 0), (r * 0.84, 0.022), (0, 0.022)], WOOD, n=9, creases=(1,))

    def tin(x, y, z, a):
        lathe(s, (x, y, z), [(0.043, 0), (0.043, 0.115), (0.0405, 0.118), (0.0405, 0.135), (0, 0.135)], STEEL, n=9, creases=(1, 2, 3)); wrap(s, x, y, z + 0.008, z + 0.108, 0.0438, "tin_label", n=9, a0=a)
    WHITE_, BROWN_ = CER, "IW_Cafe_CeramicBrown"
    # lower shelf
    for (y, x, n, m) in ((1.36, 0.36, 3, WHITE_), (1.47, 0.35, 2, WHITE_), (1.58, 0.37, 3, WHITE_), (1.42, 0.26, 3, WHITE_), (1.53, 0.26, 3, WHITE_), (3.98, 0.35, 2, BROWN_), (4.09, 0.36, 3, BROWN_), (4.20, 0.35, 1, BROWN_), (6.42, 0.36, 3, WHITE_), (6.53, 0.35, 3, WHITE_), (6.64, 0.36, 2, WHITE_), (6.86, 0.35, 1, BROWN_)):
        stack(x, y, lo, n, m)
    for (y, k, l) in ((2.12, 1, 0.0), (2.215, 1, 0.004), (2.31, 1, 0.0), (2.42, 2, 0.012), (2.515, 2, 0.0), (4.72, 3, 0.0), (4.815, 3, 0.008), (4.91, 2, 0.0)):
        bag(0.375, y, lo, k, l)
    for (y, r, h) in ((2.98, 0.06, 0.18), (3.12, 0.06, 0.18), (3.26, 0.06, 0.18), (5.55, 0.07, 0.15)):
        jar(0.35, y, lo, r, h)
    for k in range(2):                                                                                     # saucers
        lathe(s, (0.35, 5.80 + 0.17 * k, lo), [(0.045, 0), (0.074, 0.012), (0.074, 0.05 + 0.03 * k), (0.045, 0.045 + 0.03 * k), (0, 0.045 + 0.03 * k)], WHITE_, n=12, creases=(1, 2))
    # upper shelf: glasses in fives, tins, a crate with bags, the big server nobody uses
    for y0 in (1.62, 5.02):
        for k in range(5):
            tumbler(s, 0.36 - 0.075 * (k % 2), y0 + 0.055 * k, hi, r=0.034, h=0.11, n=6, lite=True)
    for (y, a) in ((2.5, 3.5), (2.6, 2.8), (2.7, 3.5), (6.2, 2.8), (6.3, 3.5)):
        tin(0.36, y, hi, a)
    jar(0.34, 4.42, hi, 0.075, 0.2)
    for (a, b, c0, c1) in ((0.24, 0.25, 3.3, 3.74), (0.43, 0.44, 3.3, 3.74), (0.25, 0.43, 3.3, 3.31), (0.25, 0.43, 3.73, 3.74)):
        box(s, a, b, c0, c1, hi, hi + 0.13, "IW_Cafe_OakLight", skip="z")
    for k in range(4):
        bag(0.34, 3.365 + k * 0.1, hi + 0.045, (1, 2, 1, 3)[k], 0.0)
    lathe(s, (0.34, 6.75, hi), [(0.055, 0), (0.07, 0.11), (0.062, 0.11)], BROWN_, n=9, creases=(1,)); plant(s, 0.35, 6.75, hi + 0.1, 0.2, 9, 0.09)


# ================================================================================================ the siphon corner (hero of the room)
def siphon(bar, s, rims, y, z, brewing=False):
    """A siphon on its burner: brass stand, dark amber coffee in the lit bulb, clear funnel with a bright rim (IN-10). rims: the object outside the bake."""
    x = 1.82
    lathe(bar, (x, y, z), [(0.062, 0), (0.062, 0.028), (0.05, 0.036), (0.05, 0.05), (0.04, 0.052)], BLACK, n=12, creases=(1, 3))
    disc(bar, (x, y, z + 0.0515), 0.041, "IW_Cafe_HeaterGlow", n=12)
    lathe(bar, (x, y, z + 0.052), [(0.043, 0), (0.036, 0.004)], STEEL, n=12)
    zb = z + 0.142                                                                                         # centre of the lower bulb
    # the bulb: coffee lit from the burner below, darker up to its level; smoked glass above it; the rim of the glass round both; a window in it
    COF, c0, lev = "IW_Cafe_SiphonCoffee", (x, y, zb), 0.12 if not brewing else -0.55
    glow = lambda h: 0.30 + 0.70 * max(0.0, 1.0 - ((h + 0.62) / 0.75) ** 2)
    bulb(s, c0, 0.0632, COF, glow, n=22, m=7 if not brewing else 4, zcut=(-1.0, lev), tint=(1.0, 0.80, 0.55))
    bulb(s, c0, 0.0632, "IW_Cafe_GlassDark", lambda h: 0.75 + 0.5 * max(0.0, h), n=22, m=6, zcut=(lev, 0.95), tint=(1.0, 1.0, 1.0))
    bulb(rims, c0, 0.0668, "IW_Cafe_GlassDark", lambda h: 0.45, n=22, m=6, zcut=(-1.0, 0.92), tint=(1.0, 0.6, 0.35), inside=True)
    rl = 0.0636 * math.sqrt(1 - lev * lev)
    lathe(s, (x, y, zb + 0.0636 * lev), [(rl, -0.0016), (rl, 0.0016)], "IW_Cafe_GlassRim", n=24)
    window_glint(rims, c0, 0.0642, (0.72, -0.50, 0.42), 0.024, 0.016, "IW_Cafe_GlassRim")
    zn = zb + 0.062
    lathe(s, (x, y, zn), [(0.021, 0), (0.021, 0.018)], "IW_Cafe_GlassRim", n=12)
    lathe(bar, (x, y, zn + 0.014), [(0.026, 0), (0.028, 0.008), (0.026, 0.016)], BRASS, n=12)              # collar
    zf = zn + 0.03
    lathe(s, (x, y, zf), [(0.013, 0), (0.022, 0.012), (0.046, 0.04), (0.053, 0.085), (0.054, 0.17)], "IW_Cafe_GlassSmall", n=20)
    lathe(s, (x, y, zf + 0.17), [(0.056, 0), (0.056, 0.004), (0.049, 0.004)], "IW_Cafe_GlassRim", n=20)
    lathe(s, (x, y, zf), [(0.0225, 0.0115), (0.0225, 0.014)], "IW_Cafe_GlassRim", n=12)
    if brewing:
        lathe(s, (x, y, zf), [(0.02, 0.013), (0.043, 0.04), (0.0505, 0.115)], "IW_Cafe_SiphonCoffee", n=20)
        disc(s, (x, y, zf + 0.115), 0.0505, "IW_Cafe_Crust", n=20)
        rod(s, (x - 0.01, y + 0.02, zf + 0.06), (x + 0.045, y - 0.03, zf + 0.27), 0.005, "IW_Cafe_OakLight", n=4)
    # stand: foot plate, upright, clamp and handle on the staff side
    rbox(bar, x - 0.13, x - 0.085, y - 0.03, y + 0.03, z, z + 0.012, BRASS, b=0.004, skip="z")
    tube(bar, [(x - 0.107, y, z + 0.012), (x - 0.107, y, zn + 0.04)], 0.006, BRASS, n=8)
    sphere(bar, x - 0.107, y, zn + 0.045, 0.01, BRASS, n=6, m=4)
    rod(bar, (x - 0.107, y, zn + 0.022), (x - 0.025, y, zn + 0.022), 0.006, BRASS, n=6)
    tube(bar, [(x - 0.107, y, zn + 0.022), (x - 0.16, y, zn + 0.03), (x - 0.225, y, zn + 0.0)], 0.012, WOOD, n=8, rs=[0.007, 0.012, 0.014])


def telephone(mb, x, y, z, turn=0.0):
    """The pink coin telephone of an old kissaten, its dial towards +x (the guests): wedge body, dial on the slope, cradle with two forks, handset, coiled
    cord at the caller's left (+y). A plain type of our own, no maker's name. About 1100 triangles (FR-588; it was three boxes with the dial on the end)."""
    PINK, WHITE = "IW_Cafe_PhonePink", "IW_Cafe_PlasticWhite"
    t = MB()
    w = lambda v, zz: v * (1.0 - 0.9 * max(zz, 0.0))                                            # narrower towards the top
    prof = [(-0.112, 0.006), (-0.115, 0.03), (-0.102, 0.098), (-0.092, 0.108), (-0.026, 0.110), (-0.012, 0.105), (0.098, 0.040), (0.110, 0.030), (0.114, 0.016), (0.113, 0.006)]
    sweep(t, prof, -0.104, 0.104, lambda v, u, zz: (u, w(v, zz), zz), PINK, creases=(1, 2, 3, 4, 5, 6, 7))
    box(t, -0.1, 0.1, -0.09, 0.09, 0.0, 0.006, "IW_Cafe_Rubber", skip="zZ")
    # dial: number plate, finger wheel with ten holes (1 at the upper right, 0 at the lower right), hub, stop. n = the slope's normal, a = the caller's right,
    # d = down the slope; a x d = n, or the dial is inside out
    n = (0.5086, 0.0, 0.8610); a, d = (0.0, -1.0, 0.0), (0.8610, 0.0, -0.5086); c = (0.043, 0.0, 0.0725)
    P = lambda r, ang, h: tuple(c[i] + r * math.cos(ang) * a[i] + r * math.sin(ang) * d[i] + h * n[i] for i in range(3))
    dial = MB()
    lathe(dial, (0, 0, 0), [(0.049, -0.004), (0.049, 0.003), (0.042, 0.005)], PINK, n=16, creases=(1,))
    lathe(dial, (0, 0, 0), [(0.042, 0.004), (0.0, 0.004)], WHITE, n=16)
    lathe(dial, (0, 0, 0), [(0.041, 0.006), (0.041, 0.008), (0.021, 0.008)], STEEL, n=16, creases=(1,))
    lathe(dial, (0, 0, 0), [(0.021, 0.008), (0.016, 0.011), (0.0, 0.0115)], WHITE, n=10, creases=(1,))
    for k in range(10):
        an = math.radians(-50.0 - 29.0 * k); disc(dial, (0.031 * math.cos(an), 0.031 * math.sin(an), 0.0085), 0.0062, BLACK, n=6)
    t.extend(dial, lambda p: tuple(c[i] + p[0] * a[i] + p[1] * d[i] + p[2] * n[i] for i in range(3)))
    tube(t, [P(0.047, 0.17, 0.004), P(0.047, 0.17, 0.012), P(0.026, 0.17, 0.012)], 0.0022, STEEL, n=4)
    # coin slot, cradle, handset across it with its two cups
    rbox(t, -0.046, -0.03, -0.028, 0.028, 0.108, 0.113, STEEL, b=0.002, skip="z"); box(t, -0.0395, -0.0365, -0.014, 0.014, 0.113, 0.1134, BLACK, skip="z")
    for s in (-1, 1):
        rbox(t, -0.085, -0.035, s * 0.056 - 0.011, s * 0.056 + 0.011, 0.108, 0.124, PINK, b=0.004, skip="z")
        for u in (-0.085, -0.035):
            tube(t, [(u, s * 0.056, 0.118), (u + (0.004 if u > -0.06 else -0.004), s * 0.056, 0.138), (u + (0.009 if u > -0.06 else -0.009), s * 0.056, 0.146)], 0.006, PINK, n=5, rs=[0.007, 0.006, 0.0035])
        lathe(t, (-0.06, s * 0.104, 0.113), [(0.0, 0.0), (0.027, 0.0), (0.029, 0.007), (0.024, 0.024), (0.012, 0.036), (0.0, 0.038)], PINK, n=12, creases=(1,))
    tube(t, [(-0.06, v, 0.138 + 0.011 * math.cos(v / 0.104 * math.pi / 2)) for v in (-0.112, -0.09, -0.055, 0.0, 0.055, 0.09, 0.112)], 0.0125, PINK, n=8, rs=[0.009, 0.0135, 0.012, 0.0115, 0.012, 0.0135, 0.009])
    # the coiled cord: a pipe that swells and narrows at every turn, from the mouthpiece round to the back
    way = [(-0.06, 0.112, 0.120), (-0.052, 0.128, 0.075), (-0.028, 0.143, 0.025), (0.010, 0.152, 0.009), (0.040, 0.146, 0.009), (0.052, 0.128, 0.009), (0.020, 0.121, 0.009), (-0.045, 0.121, 0.009), (-0.105, 0.108, 0.010), (-0.112, 0.08, 0.016)]
    path = []
    for p, q in zip(way, way[1:]):
        m = max(1, int(round(math.dist(p, q) / 0.0075)))
        path += [tuple(p[i] + (q[i] - p[i]) * k / m for i in range(3)) for k in range(m)]
    path.append(way[-1])
    tube(t, path, 0.006, PINK, n=4, rs=[0.0068 if k % 2 else 0.0042 for k in range(len(path))])
    an = math.radians(turn); ca, sa = math.cos(an), math.sin(an)
    mb.extend(t, lambda p: (x + p[0] * ca - p[1] * sa, y + p[0] * sa + p[1] * ca, z + p[2]))


def siphon_corner(bar, s, rims):
    z = 1.0
    for k, y in enumerate((7.8, 8.4, 9.0)):
        siphon(bar, s, rims, y, z, brewing=k == 1)
    # between the siphons: stirrers in a jar, a funnel in its stand, a folded cloth, a milk pot
    lathe(s, (1.8, 8.1, z), [(0.036, 0), (0.038, 0.1)], "IW_Cafe_GlassSmall", n=12); lathe(s, (1.8, 8.1, z + 0.1), [(0.0385, 0), (0.0385, 0.004), (0.034, 0.004)], "IW_Cafe_GlassRim", n=12)
    lathe(s, (1.8, 8.1, z), [(0.037, 0.002), (0.037, 0.01)], "IW_Cafe_GlassRim", n=12)
    for k in range(6):
        a = k * 1.05
        rod(s, (1.8 + 0.012 * math.cos(a), 8.1 + 0.012 * math.sin(a), z + 0.008), (1.8 + 0.042 * math.cos(a), 8.1 + 0.042 * math.sin(a), z + 0.235 + 0.01 * (k % 3)), 0.0045, "IW_Cafe_OakLight", n=4)
    cloth(s, 1.74, 8.7, z, 0.13, 0.17, "IW_Cafe_CupPaper", 0.12)
    jug(s, 1.95, 8.68, z, 0.034, 0.08, CER)
    # served and waiting cups
    cup(s, 2.02, 7.62, z, "IW_Cafe_CeramicCobalt", handle=2.2, fill="IW_Cafe_CeramicCobalt", level=0.25)
    cup(s, 2.05, 8.42, z, "IW_Cafe_CeramicCream", handle=-0.6, fill="IW_Cafe_Coffee")
    cup(s, 2.04, 9.22, z, "IW_Cafe_CeramicGreen", handle=0.9, fill="IW_Cafe_CeramicGreen", level=0.25)
    # the old scale: a brass balance instead of a block
    rbox(bar, 2.12, 2.32, 7.27, 7.43, z, z + 0.035, WOOD, b=0.008, skip="z")
    lathe(bar, (2.22, 7.35, z + 0.035), [(0.02, 0), (0.008, 0.02), (0.007, 0.15), (0.013, 0.16), (0, 0.175)], BRASS, n=10)
    tube(bar, [(2.22, 7.255, z + 0.185), (2.22, 7.35, z + 0.18), (2.22, 7.445, z + 0.172)], 0.005, BRASS, n=5)
    for (y, dz) in ((7.255, 0.185), (7.445, 0.172)):
        lathe(bar, (2.22, y, z + dz - 0.095), [(0.0, 0), (0.03, 0.004), (0.042, 0.014)], BRASS, n=12); lathe(bar, (2.22, y, z + dz - 0.095), [(0.042, 0.014), (0.03, 0.006), (0.0, 0.002)], BRASS, n=12)
        for a in (0.5, 2.6, 4.7):
            rod(bar, (2.22 + 0.04 * math.cos(a), y + 0.04 * math.sin(a), z + dz - 0.081), (2.22, y, z + dz), 0.0012, BRASS, n=3)
    # back bar: nel-drip stand, kettles, water pitchers, bean jars with lids
    zb = 0.86
    for y in (9.3, 9.9):
        rbox(bar, 0.3, 0.58, y - 0.02, y + 0.02, zb, zb + 0.34, WOOD, b=0.006, skip="z")
    rbox(bar, 0.28, 0.6, 9.26, 9.94, zb + 0.34, zb + 0.37, WOOD, b=0.006)
    for y in (9.45, 9.75):
        lathe(s, (0.45, y, zb + 0.375), [(0.058, 0), (0.058, 0.006), (0.05, 0.006)], BRASS, n=12)
        lathe(s, (0.45, y, zb + 0.23), [(0.006, 0), (0.035, 0.05), (0.052, 0.105)], "IW_Cafe_FabricBrown", n=10)
        lathe(s, (0.45, y, zb), [(0.05, 0), (0.062, 0.04), (0.05, 0.1), (0.035, 0.125), (0.04, 0.135)], "IW_Cafe_GlassDark", n=12)
        lathe(s, (0.45, y, zb), [(0.0505, 0.0), (0.0625, 0.04), (0.0605, 0.05)], "IW_Cafe_Coffee", n=12)
    for (y, m) in ((8.3, STEEL), (8.62, BRASS)):                                                            # drip kettles with a swan neck
        lathe(s, (0.45, y, zb), [(0.076, 0), (0.078, 0.02), (0.056, 0.11), (0.018, 0.125), (0.012, 0.142), (0.0, 0.145)], m, n=10)
        tube(s, [(0.52, y, zb + 0.03), (0.575, y, zb + 0.06), (0.57, y, zb + 0.12), (0.62, y, zb + 0.15)], 0.007, m, n=6, rs=[0.011, 0.008, 0.007, 0.006], caps=False)
        tube(s, [(0.4, y, zb + 0.1), (0.335, y, zb + 0.13), (0.325, y, zb + 0.06), (0.37, y, zb + 0.03)], 0.007, BLACK, n=5, caps=False)
    for y in (8.98, 9.13):
        jug(s, 0.45, y, zb, 0.055, 0.22)
    for k in range(8):
        y, h = 7.6 + k * 0.32, 0.124 + 0.012 * ((k * 5) % 3)       # nearly full, below the shoulder: a lid over 7 cm of clear glass floats (C5D-5, FR-632)
        lathe(s, (0.31, y, 1.44), [(0.059, 0), (0.06, 0.15), (0.05, 0.165)], "IW_Cafe_GlassSmall", n=8)
        lathe(s, (0.31, y, 1.44), [(0.055, 0.003), (0.055, h), (0.0, h + 0.008)], "IW_Cafe_BeanJar", n=8, creases=(1,))
        lathe(s, (0.31, y, 1.605), [(0.054, 0), (0.054, 0.02), (0.0, 0.034)], WOOD if k % 2 else BRASS, n=8, creases=(1,))
        quad(s, (0.3705, y, 1.505), "+x", 0.05, 0.035, "slip_%d" % (1 + k % 4))
    # the cup wall (review B4): cups of many services, tapered, with handles, on their saucers
    cups = ("IW_Cafe_CeramicCream", "IW_Cafe_CeramicCobalt", CER, "IW_Cafe_CeramicGreen", "IW_Cafe_CeramicBrown")
    for row, zz in enumerate((1.89, 2.19)):
        for k in range(12):
            y = 7.55 + k * 0.228 + row * 0.08
            m = cups[(k * 3 + row * 2) % len(cups)]
            cup(s, 0.33, y, zz, m, r=0.041 if (k + row) % 3 else 0.036, h=0.058 if k % 4 else 0.074, n=6, inner=None, handle=(-0.5, 0.4, 0.1, 1.1)[(k + row) % 4], lite=True)
    # LED line under the two cup shelves: the jars and the brick behind them are lit from above
    for zz in (1.85, 2.15):
        bar.poly_n([(0.42, 7.45, zz - 0.0005), (0.44, 7.45, zz - 0.0005), (0.44, 10.25, zz - 0.0005), (0.42, 10.25, zz - 0.0005)], (0, 0, -1), "IW_Cafe_LedLine")


def globe(mb, rims, x, y, z, r, zc, mat="IW_Cafe_LightGlobe"):
    """Opal globe on a rod with a brass cap (IN-10): the lamp shows in its middle, the glass is brown at the rim, a window stands in it (critic r3 11)."""
    cyl(mb, x, y, z + r + 0.03, zc, 0.005, BRASS, n=5, caps=(False, False))
    lathe(mb, (x, y, z + r * 0.86), [(r * 0.52, 0.0), (r * 0.5, 0.018), (0.008, 0.05)], BRASS, n=12)
    lathe(mb, (x, y, zc - 0.025), [(0.012, 0), (0.045, 0.025)], BRASS, n=10)
    bulb(mb, (x, y, z), r * 0.95, mat, lambda h: 1.0 - 0.58 * abs(h + 0.08) ** 2.4, zcut=(-1.0, 0.93))
    bulb(rims, (x, y, z), r, mat, lambda h: 0.34 - 0.10 * h * h, m=7, zcut=(-1.0, 0.90), tint=(1.0, 0.62, 0.30), inside=True)
    window_glint(rims, (x, y, z), r * 0.958, (0.62, -0.62, 0.42), 0.036, 0.022, "IW_Cafe_LightLinear")


def amber_shade(mb, x, y, z0, z1, r, zc, n=12, lit=True):
    """Leaded amber glass shade with a brass rim and crown. lit=False: its bulb is dead, the same glass without light behind it (FR-727)."""
    glass = "IW_Cafe_LightAmber" if lit else "IW_Cafe_StainedGlass"
    lathe(mb, (x, y, z0), [(r, 0), (r * 0.98, 0.035), (r * 0.72, (z1 - z0) * 0.55), (r * 0.32, z1 - z0)], glass, n=n)
    lathe(mb, (x, y, z0), [(r * 0.3, z1 - z0 - 0.004), (r * 0.7, (z1 - z0) * 0.54), (r * 0.96, 0.035), (r * 0.98, 0)], glass, n=n, inside=True)
    lathe(mb, (x, y, z0), [(r * 0.99, -0.006), (r * 1.02, 0.008)], BRASS, n=n)
    lathe(mb, (x, y, z1), [(r * 0.36, -0.004), (r * 0.34, 0.012), (0.006, 0.05)], BRASS, n=n)
    cyl(mb, x, y, z1 + 0.05, zc, 0.004, BRASS, n=5, caps=(False, False)); lathe(mb, (x, y, zc - 0.025), [(0.01, 0), (0.05, 0.025)], BRASS, n=10)


# ================================================================================================ upholstery (IN-11)
VELVET, LEATHER = "IW_Cafe_Velvet", "IW_Cafe_Leather"


def bench(j, x0, x1, y0, y1, back, z_seat=0.46, z_top=1.15, n=5, buttons=True):
    """Upholstered bench inside its old box: back 'x' / 'X' (against that side, seat towards the other) or 'y'. Channels, a row of buttons, a rolled
    top, a seat with a soft front edge and piping."""
    if back == "y":
        fr = lambda u, d, z: (u, y0 + d, z); u0, u1, depth = x0, x1, y1 - y0
    elif back == "x":
        fr = lambda u, d, z: (x0 + d, u, z); u0, u1, depth = y0, y1, x1 - x0
    else:
        fr = lambda u, d, z: (x1 - d, u, z); u0, u1, depth = y0, y1, x1 - x0
    t = 0.12 if back != "y" else 0.09
    zr = z_top - 0.10
    channel_back(j, u0, u1, z_seat - 0.02, zr + 0.015, fr, VELVET, n=n, depth=0.032, thick=t, nz=2, buttons=z_seat + (zr - z_seat) * 0.7 if buttons else None)
    sweep(j, roll_profile(0.0, t + 0.012, zr, z_top, n=8), u0, u1, fr, VELVET, tint=lambda a: (0.8 + 0.5 * math.sin(math.pi * a),) * 3)
    sweep(j, seat_profile(t - 0.03, depth, z_seat - 0.09, z_seat + 0.012), u0, u1, fr, VELVET, tint=lambda a: (0.62 + 0.55 * min(1.0, a * 2.2) if a < 0.75 else 1.17 - 0.9 * (a - 0.75) * 4 * 0.5,) * 3)
    rear = [fr(u0, 0.0, 0.38), fr(u1, 0.0, 0.38), fr(u1, 0.0, zr), fr(u0, 0.0, zr)]        # its back: a walnut board
    o = fr(0, 0, 0); q = fr(0, -1, 0)
    j.poly_n(rear, (q[0] - o[0], q[1] - o[1], 0), WOOD)
    path = [fr(u0, depth - 0.012, z_seat + 0.004), fr(u1, depth - 0.012, z_seat + 0.004)]
    tube(j, path, 0.006, VELVET, n=5, caps=False)


def end_panel(j, s, x0, x1, y, z, back, number=None):
    """Walnut end of a bench: tall at the back, swept down to the seat front, a brass number plate towards the aisle."""
    pts = [(0.0, 0.0), (1.0, 0.0)] + [(0.62 + 0.38 * math.cos(math.radians(11.25 * i)), 0.50 + 0.50 * math.sin(math.radians(11.25 * i))) for i in range(9)]
    pts.append((0.0, 1.0))
    P = [((x0 + (x1 - x0) * u) if back == "x" else (x1 - (x1 - x0) * u), v * z) for u, v in pts]
    t = 0.04
    j.poly_n([(x, y, zz) for x, zz in P], (0, -1, 0), WOOD, uv=[(zz, x) for x, zz in P])
    j.poly_n([(x, y + t, zz) for x, zz in P], (0, 1, 0), WOOD, uv=[(zz, x) for x, zz in P])
    cx, cz = sum(p[0] for p in P) / len(P), z * 0.45
    for i in range(1, len(P)):
        a, b = P[i], P[(i + 1) % len(P)]
        if a[1] <= 1e-6 and b[1] <= 1e-6:
            continue
        j.poly_n([(a[0], y, a[1]), (b[0], y, b[1]), (b[0], y + t, b[1]), (a[0], y + t, a[1])], ((a[0] + b[0]) / 2 - cx, 0, (a[1] + b[1]) / 2 - cz), WOOD)
    if number:
        xm = x0 + 0.14 if back == "x" else x1 - 0.14
        rbox(s, xm - 0.04, xm + 0.04, y - 0.006, y, z - 0.22, z - 0.14, BRASS, b=0.002, skip="Y"); quad(s, (xm, y - 0.0065, z - 0.18), "-y", 0.068, 0.068, "booth_%d" % number)


def sofa(mb, x, y, length, back):
    """Brown leather sofa / armchair with real cushions, inside the box of the old one."""
    d = 0.75
    t = MB()                                                       # modelled with the back at y = 0, seat towards +y, x along the length
    L = length
    rbox(t, 0.02, L - 0.02, 0.02, d - 0.03, 0.08, 0.28, LEATHER, b=0.015, skip="z")
    for a in (0.0, L - 0.13):
        rbox(t, a, a + 0.13, 0.0, d, 0.08, 0.60, LEATHER, b=0.045, skip="z")
    rbox(t, 0.02, L - 0.02, 0.0, 0.15, 0.28, 0.82, LEATHER, b=0.05, skip="z")
    n = 2 if L > 1.0 else 1
    w = (L - 0.26) / n
    for k in range(n):
        a = 0.13 + k * w
        t.tint = lambda p, a=a, w=w: (0.82 + 0.42 * math.sin(math.pi * min(1, max(0, (p[0] - a) / w))),) * 3
        rbox(t, a + 0.004, a + w - 0.004, 0.13, d - 0.005, 0.27, 0.435, LEATHER, b=0.035)
        rbox(t, a + 0.008, a + w - 0.008, 0.10, 0.24, 0.42, 0.80, LEATHER, b=0.045)
        t.tint = None
    for (a, b) in ((0.06, 0.06), (L - 0.06, 0.06), (L - 0.06, d - 0.06), (0.06, d - 0.06)):
        cyl(t, a, b, 0, 0.08, 0.02, WOOD, n=6, r1=0.026, caps=(False, False))
    f = {"y": lambda p: (x - L / 2 + p[0], y - d / 2 + p[1], p[2]), "Y": lambda p: (x + L / 2 - p[0], y + d / 2 - p[1], p[2]),
         "x": lambda p: (x - d / 2 + p[1], y + L / 2 - p[0], p[2]), "X": lambda p: (x + d / 2 - p[1], y - L / 2 + p[0], p[2])}[back]
    mb.extend(t, f)


def stool(fl, x, y, leather):
    """High stool: domed seat with a brass band, slim column, foot ring, disc foot."""
    m = LEATHER if leather else BLACK; n = 14
    lathe(fl, (x, y, 0.66), [(0.165, 0), (0.18, 0.012), (0.174, 0.045), (0.11, 0.06), (0.0, 0.065)], m, n=n)
    if leather:
        lathe(fl, (x, y, 0.66), [(0.181, 0.008), (0.1815, 0.022)], BRASS, n=n)
    cyl(fl, x, y, 0.03, 0.66, 0.022, STEEL if leather else BLACK, n=6, caps=(False, False))
    lathe(fl, (x, y, 0), [(0.2, 0), (0.2, 0.01), (0.03, 0.035)], BLACK, n=10, creases=(1,))
    m2 = BRASS if leather else BLACK
    tube(fl, arc((x, y, 0.3), 0.16, 0, 330, 11, plane="xy"), 0.009, m2, n=3, closed=True)
    rod(fl, (x - 0.16, y, 0.3), (x + 0.16, y, 0.3), 0.006, m2, n=3)


def plant(mb, x, y, z, h, n, size):
    """Rubber plant: stems and leaves (both sides), each leaf a bent blade; the leaves near the pot are darker."""
    stems = 3 if h > 0.5 else 1
    for q in range(stems):
        a = q * 2.1 + 0.4
        tip = (x + 0.10 * h * math.cos(a) * (stems > 1), y + 0.10 * h * math.sin(a) * (stems > 1), z + h * (1.0 - 0.12 * q))
        mb.tint = (0.75, 0.55, 0.5)                                                                       # the stem: a dull brown-green
        rod(mb, (x + 0.02 * math.cos(a), y + 0.02 * math.sin(a), z), tip, 0.006 if h > 0.5 else 0.003, "IW_Cafe_Leaf", n=4)
        mb.tint = None
        m = n // stems
        for k in range(m):
            t = 0.28 + 0.72 * (k + 0.5) / m
            b = a + k * 2.4
            c = add((x, y, z), mul((tip[0] - x, tip[1] - y, tip[2] - z), t))
            up = 0.25 + 0.9 * t * t; l = size * 1.75 * (1.1 - 0.45 * t); w = l * 0.29
            d, e = (math.cos(b), math.sin(b)), (-math.sin(b), math.cos(b))
            p0 = c; p1 = (c[0] + d[0] * l * 0.5, c[1] + d[1] * l * 0.5, c[2] + l * 0.5 * up); p2 = (c[0] + d[0] * l, c[1] + d[1] * l, c[2] + l * (0.5 * up + 0.1 * (up - 0.6)))
            s1, s2 = (p1[0] + e[0] * w, p1[1] + e[1] * w, p1[2] + 0.18 * w), (p1[0] - e[0] * w, p1[1] - e[1] * w, p1[2] + 0.18 * w)
            g = 0.55 + 0.6 * t
            for f in ((p0, s1, p2, p1), (p0, p1, p2, s2)):
                up_n = (0.0, 0.0, 1.0)
                for sgn, br in ((1, 1.0), (-1, 0.75)):
                    mb.poly_n(list(f), mul(up_n, sgn), "IW_Cafe_Leaf", col=[(g * br * 0.8,) * 3, (g * br,) * 3, (g * br * 1.15,) * 3, (g * br * 0.9,) * 3])


def two_top(fl, x, y, w, d, h, top):
    """Table with a chamfered top on four slim legs and a rail under the top."""
    rbox(fl, x - w / 2, x + w / 2, y - d / 2, y + d / 2, h - 0.03, h, top, b=0.005)
    for (dx, dy) in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        box(fl, x + dx * (w / 2 - 0.05) - 0.015, x + dx * (w / 2 - 0.05) + 0.015, y + dy * (d / 2 - 0.05) - 0.015, y + dy * (d / 2 - 0.05) + 0.015, 0, h - 0.03, BLACK, skip="zZ")
    for dy in (-1, 1):
        yy = y + dy * (d / 2 - 0.05)
        box(fl, x - w / 2 + 0.05, x + w / 2 - 0.05, yy - 0.008, yy + 0.008, h - 0.07, h - 0.03, BLACK, skip="Z")


def booth_table(fl, x, y, h):
    """Marble top with a brass edge on two turned pedestals."""
    d = C.BOOTH_D
    rbox(fl, x - 0.3, x + 0.3, y - d / 2, y + d / 2, h - 0.028, h, "IW_Cafe_Marble", b=0.004)
    for (a0, a1, b0, b1, sk) in ((x - 0.302, x - 0.3, y - d / 2, y + d / 2, "X"), (x + 0.3, x + 0.302, y - d / 2, y + d / 2, "x"), (x - 0.302, x + 0.302, y - d / 2 - 0.002, y - d / 2, "Y")):
        box(fl, a0, a1, b0, b1, h - 0.022, h - 0.006, BRASS, skip=sk)
    for dy in (-0.4, 0.4):
        lathe(fl, (x, y + dy, 0), [(0.24, 0), (0.24, 0.012), (0.045, 0.06), (0.03, h - 0.1), (0.1, h - 0.028)], BLACK, n=10, creases=(1,))


# ================================================================================================ people were just here (IN-14)
def in_use():
    """`Small_Open`: what guests and staff put down while the café is open. GameAssembler shows it in the evening and by day only (cafe.json
    chunkObjectScenes); by night everything is cleared. No name, no hint, nothing broken."""
    s = MB()
    zt = 0.72
    # two-top 1 (4.9, 3.4): two coffees half drunk, a glass, oshibori, the plate of a toast
    x, y = C.TWO_TOPS[0]
    cup(s, x - 0.12, y - 0.12, zt, CER, handle=0.4, level=0.45); cup(s, x + 0.02, y + 0.16, zt, "IW_Cafe_CeramicCream", handle=2.6, fill="IW_Cafe_CeramicCream", level=0.2)
    ring_stain(s, x - 0.02, y - 0.02, zt, 0.031, "IW_Cafe_CeramicBrown")
    tumbler(s, x - 0.21, y + 0.03, zt, water="IW_Cafe_Water", level=0.5); oshibori_used(s, x - 0.17, y + 0.2, zt, 0.6)
    # two-top 4 (6.9, 5.6): iced coffee with a straw, plate with crumbs and a fork
    x, y = C.TWO_TOPS[3]
    iced(s, x - 0.02, y - 0.13, zt); plate(s, x - 0.14, y + 0.12, zt, 0.085)
    crumbs(s, x - 0.14, y + 0.12, zt + 0.011, 7); fork(s, x - 0.1, y + 0.13, zt + 0.016, 0.7)
    oshibori_used(s, x + 0.05, y + 0.2, zt, -0.3)
    # booth 2: cream soda glass, cup, creased menu, plate
    x, y = C.BOOTH_X[1], C.BOOTH_Y
    cup(s, x - 0.17, y - 0.1, zt, "IW_Cafe_CeramicCobalt", handle=-2.2, level=0.3); iced(s, x + 0.16, y - 0.3, zt, "IW_Cafe_FoodGreen", cream=True)
    plate(s, x + 0.13, y + 0.02, zt, 0.095); crumbs(s, x + 0.13, y + 0.02, zt + 0.011, 6); fork(s, x + 0.12, y + 0.04, zt + 0.016, 1.2)
    menu_open(s, x - 0.08, y + 0.24, zt, 14)
    tumbler(s, x - 0.2, y + 0.06, zt, water="IW_Cafe_Water", level=0.75); tumbler(s, x + 0.21, y - 0.14, zt, water="IW_Cafe_Water", level=0.3)
    # booth 1: one cup left
    cup(s, C.BOOTH_X[0] + 0.12, C.BOOTH_Y - 0.28, zt, "IW_Cafe_CeramicBrown", handle=0.3, fill="IW_Cafe_CeramicBrown", level=0.2); oshibori_used(s, C.BOOTH_X[0] - 0.02, C.BOOTH_Y - 0.2, zt, 0.2)
    # siphon counter, second stool: newspaper folded, a cup, glasses of water
    quad_sheet(s, 2.32, 8.62, 1.0, 0.27, 0.2, "newspaper", 97)
    cup(s, 2.33, 8.3, 1.0, "IW_Cafe_CeramicCream", handle=0.2, level=0.55); tumbler(s, 2.18, 8.16, 1.0, water="IW_Cafe_Water", level=0.7)
    ring_stain(s, 2.37, 8.14, 1.0, 0.03, "IW_Cafe_CeramicBrown")
    # return shelf: a tray with dishes (on top of the stacked trays)
    z = 0.968
    rbox(s, 2.61, 2.93, 6.88, 7.1, z, z + 0.012, WOOD, b=0.004, skip="z")
    cup(s, 2.70, 6.95, z + 0.012, CER, handle=1.0, level=0.2, fill=CER, n=12); cup(s, 2.84, 7.03, z + 0.012, CER, handle=-0.8, level=0.35, saucer=False, n=12); tumbler(s, 2.86, 6.93, z + 0.012, water="IW_Cafe_IcedCoffee", level=0.15)
    # window counter: paper cup with lid beside a phone-size notebook
    paper_cup(s, 11.55, 4.0, 1.0, lid=True, sleeve=True); rbox(s, 11.47, 11.57, 4.14, 4.29, 1.0, 1.012, "IW_Cafe_FabricNavy", b=0.003, skip="z"); rod(s, (11.5, 4.31, 1.004), (11.56, 4.18, 1.0165), 0.004, BRASS, n=5)
    paper_cup(s, 11.6, 5.9, 1.0, lid=False)
    # low table of the sofas: cup beside the reading newspaper (interactable, stays); a jacket over the sofa's arm
    cup(s, 10.66, 9.2, 0.42, "IW_Cafe_CeramicGreen", handle=2.9, level=0.5)
    jacket(s)
    # banquette: umbrella leaning at the seat end, a paper bag on the seat
    paper_bag(s, 6.02, 0.42, 0.472, 0.25)
    tube(s, [(7.76, 0.60, 0.5), (7.74, 0.62, 0.72), (7.71, 0.65, 1.0)], 0.02, "IW_Cafe_FabricNavy", n=8, rs=[0.012, 0.03, 0.012]); rod(s, (7.785, 0.575, 0.475), (7.76, 0.60, 0.5), 0.005, STEEL, n=4)
    tube(s, [(7.71, 0.65, 1.0), (7.705, 0.655, 1.06), (7.70, 0.68, 1.085), (7.695, 0.705, 1.06)], 0.009, WOOD, n=6)
    return s


def oshibori_used(mb, x, y, z, a):
    t = MB()
    rbox(t, -0.055, 0.055, -0.04, 0.04, 0, 0.012, PAPER, b=0.005, skip="z"); tube(t, [(-0.05, 0.0, 0.02), (0.0, 0.008, 0.022), (0.052, -0.004, 0.018)], 0.013, PAPER, n=6)
    c, s = math.cos(a), math.sin(a)
    mb.extend(t, lambda p: (x + p[0] * c - p[1] * s, y + p[0] * s + p[1] * c, z + p[2]))


def plate(mb, x, y, z, r):
    lathe(mb, (x, y, z), [(r * 0.6, 0.0), (r, 0.014), (r * 0.97, 0.016), (r * 0.62, 0.009), (0, 0.009)], CER, n=16)


def crumbs(mb, x, y, z, n):
    for k in range(n):
        a, r = k * 2.4, 0.012 + 0.006 * (k % 5) * 1.6
        px, py, q = x + r * math.cos(a), y + r * math.sin(a), 0.003 + 0.002 * (k % 3)
        mb.poly_n([(px - q, py - q, z), (px + q, py - q * 0.4, z), (px, py + q, z)], (0, 0, 1), "IW_Cafe_Crust")
        for a0, a1 in (((px - q, py - q), (px + q, py - q * 0.4)), ((px + q, py - q * 0.4), (px, py + q)), ((px, py + q), (px - q, py - q))):
            mb.poly_n([(*a0, z), (*a1, z), (px, py, z + q)], (a0[0] + a1[0] - 2 * px, a0[1] + a1[1] - 2 * py, q), "IW_Cafe_Crust")


def fork(mb, x, y, z, a):
    c, s = math.cos(a), math.sin(a)
    tube(mb, [(x - 0.09 * c, y - 0.09 * s, z), (x + 0.02 * c, y + 0.02 * s, z + 0.004), (x + 0.045 * c, y + 0.045 * s, z)], 0.004, STEEL, n=4, rs=[0.005, 0.003, 0.009])
    for k in (-1, 0, 1):
        rod(mb, (x + 0.045 * c - k * 0.005 * s, y + 0.045 * s + k * 0.005 * c, z), (x + 0.085 * c - k * 0.005 * s, y + 0.085 * s + k * 0.005 * c, z + 0.002), 0.0016, STEEL, n=3)


def iced(mb, x, y, z, drink="IW_Cafe_IcedCoffee", cream=False):
    tumbler(mb, x, y, z, r=0.036, h=0.13, water=drink, level=0.72 if not cream else 0.5, n=18)
    if cream:
        sphere(mb, x, y, z + 0.066, 0.026, CREAM, n=10, m=6, zcut=(0.0, 1.0))
    else:
        for (dx, dy) in ((-0.012, 0.006), (0.013, -0.004)):
            box(mb, x + dx - 0.009, x + dx + 0.009, y + dy - 0.009, y + dy + 0.009, z + 0.09, z + 0.1, "IW_Cafe_GlassRim", skip="z")
    rod(mb, (x - 0.02, y + 0.01, z + 0.03), (x + 0.035, y - 0.02, z + 0.195), 0.0035, "IW_Cafe_PlasticWhite" if not cream else "IW_Cafe_FoodRed", n=6)
    lathe(mb, (x, y, z), [(0.048, 0.001), (0.046, 0.003), (0, 0.003)], PAPER, n=12)


def quad_sheet(mb, x, y, z, w, h, name, turn, layers=3):
    """A folded newspaper: a few loose layers under the front page."""
    a = math.radians(turn); c, s = math.cos(a), math.sin(a)
    t = MB()
    for k in range(layers):
        rbox(t, -w / 2 - 0.004 * (k % 2), w / 2 + 0.003 * k, -h / 2, h / 2 - 0.004 * k, k * 0.004, k * 0.004 + 0.004, PAPER, b=0.0015, skip="zZ" if k == layers - 1 else "z")
    mb.extend(t, lambda p: (x + p[0] * c - p[1] * s, y + p[0] * s + p[1] * c, z + p[2]))
    quad(mb, (x, y, z + layers * 0.004 + 0.0004), "+z", w, h, name, turn=turn)


def menu_open(mb, x, y, z, turn):
    a = math.radians(turn); c, s = math.cos(a), math.sin(a)
    fn = lambda p: (x + p[0] * c - p[1] * s, y + p[0] * s + p[1] * c, z + p[2])
    from cafe_geo import cellr
    u0, v0, u1, v1 = cellr("small", "menu_card")
    t = MB()
    for sx in (-1, 1):                                             # two leaves, one a little open
        h = 0.02 if sx > 0 else 0.006
        p = [(0, -0.1, 0.004), (sx * 0.13, -0.1, h), (sx * 0.13, 0.1, h), (0, 0.1, 0.004)]
        uv = [(u1 if sx > 0 else u0, v0), (u0 if sx > 0 else u1, v0), (u0 if sx > 0 else u1, v1), (u1 if sx > 0 else u0, v1)]
        t.poly_n(p, (0, 0, 1), SMALL, uv=uv); t.poly_n([(q[0], q[1], max(0.001, q[2] - 0.003)) for q in p], (0, 0, -1), "IW_Cafe_FabricBrown")
    mb.extend(t, fn)


def paper_bag(mb, x, y, z, a):
    t = MB()
    w, d, h = 0.13, 0.055, 0.27
    b = [(-w, -d), (w, -d), (w, d), (-w, d)]; tp = [(-w * 0.98, -d * 0.55), (w * 1.0, -d * 0.7), (w * 0.97, d * 0.75), (-w * 0.98, d * 0.6)]
    for i in range(4):
        j = (i + 1) % 4
        n = ((b[i][0] + b[j][0]) / 2, (b[i][1] + b[j][1]) / 2, 0)
        t.poly_n([(*b[i], 0), (*b[j], 0), (*tp[j], h), (*tp[i], h)], n, "IW_Cafe_Cardboard", uvscale=0.5); t.poly_n([(*b[i], 0), (*b[j], 0), (*tp[j], h), (*tp[i], h)], mul(n, -1), "IW_Cafe_Cardboard", uvscale=0.5)
    for yy in (-0.7 * d, 0.7 * d):
        tube(t, [(-0.05, yy, h - 0.02), (-0.045, yy, h + 0.07), (0.045, yy, h + 0.075), (0.05, yy, h - 0.02)], 0.003, PAPER, n=4, caps=False)
    c, s = math.cos(a), math.sin(a)
    mb.extend(t, lambda p: (x + p[0] * c - p[1] * s, y + p[0] * s + p[1] * c, z + p[2]))


def jacket(mb):
    """A jacket laid over the arm of the sofa (x 11.4, y 8.9; arm at its +y end, top z 0.60)."""
    y0 = 9.47; n = 8
    prof = [(-0.05, 0.36), (-0.02, 0.50), (-0.012, 0.60), (0.03, 0.622), (0.09, 0.625), (0.138, 0.612), (0.148, 0.48), (0.152, 0.30)]
    key, t = lm_key(), [0.0]
    for p, q in zip(prof, prof[1:]):
        t.append(t[-1] + math.dist(p, q))
    for k in range(n):
        a, b = 11.12 + k * 0.045, 11.12 + (k + 1) * 0.045
        w = lambda x: 0.006 * math.sin((x - 11.12) * 60.0)
        dr = lambda x: 0.05 * math.sin((x - 11.12) * 9.0)
        for i in range(len(prof) - 1):
            p, q = prof[i], prof[i + 1]
            f = lambda x, r: (x, y0 + r[0] + w(x) * (1 if r[0] > 0.1 else -1 if r[0] < 0 else 0), r[1] + (dr(x) if r in (prof[0], prof[-1]) else 0) + (0.004 * math.sin(x * 90) if r[1] > 0.61 else 0))
            pts = [f(a, p), f(b, p), f(b, q), f(a, q)]
            out = (0, (p[0] + q[0]) / 2 - 0.05, (p[1] + q[1]) / 2 - 0.45)
            mb.poly_n(pts, out, "IW_Cafe_FabricNavy", lm=(key, [(a, t[i]), (b, t[i]), (b, t[i + 1]), (a, t[i + 1])]))
    tube(mb, [(11.18, y0 - 0.03, 0.44), (11.2, y0 - 0.055, 0.34), (11.19, y0 - 0.06, 0.23)], 0.035, "IW_Cafe_FabricNavy", n=8, rs=[0.03, 0.036, 0.03])


# ================================================================================================ back rooms and yard (IN-9, IN-14)
def dado(cl):
    """Washable grey-green paint to 1.1 m in the corridor and the staff room, 3 mm in front of the wall, with holes for doors; steel guards on the
    corners trolleys hit."""
    t = 0.003
    def sheet(axis, c, a0, a1, side, holes=()):
        xs = sorted({a0, a1} | {h for q in holes for h in q[:2]})
        for i in range(len(xs) - 1):
            a, b = xs[i], xs[i + 1]
            if any(q[0] - 1e-6 <= a and b <= q[1] + 1e-6 for q in holes):
                continue
            d = c + side * t
            pts = [(a, d, 0.0), (b, d, 0.0), (b, d, 1.1), (a, d, 1.1)] if axis == "x" else [(d, a, 0.0), (d, b, 0.0), (d, b, 1.1), (d, a, 1.1)]
            n = (0, side, 0) if axis == "x" else (side, 0, 0)
            cl.poly_n(pts, n, "IW_Cafe_Dado", uv=[(a, 0), (b, 0), (b, 1.1), (a, 1.1)])
            e = [(q[0], q[1], 1.1) for q in pts[:2]] + [((q[0], q[1] - side * t, 1.1) if axis == "x" else (q[0] - side * t, q[1], 1.1)) for q in (pts[1], pts[0])]
            cl.poly_n(e, (0, 0, 1), "IW_Cafe_Dado", uv=[(a, 1.09), (b, 1.09), (b, 1.1), (a, 1.1)])
    door = (C.Y_SIDE_DOOR0, C.Y_SIDE_DOOR1)
    k0 = YS + C.PART_T / 2
    sheet("y", C.X_CORR0, k0, Y1, 1, [door]); sheet("y", C.X_CORR1, k0, Y1, -1, [door])
    xw, xe = C.X_CORR_E + C.PART_T / 2, C.X_STAFF_E - C.PART_T / 2
    sheet("y", xw, k0, Y1, 1, [door]); sheet("y", xe, k0, Y1, -1)
    sheet("x", k0, xw, xe, 1); sheet("x", Y1, xw, 5.89, -1); sheet("x", Y1, 7.71, xe, -1)
    for (x, sx) in ((C.X_CORR0, 1), (C.X_CORR1, -1)):                                                      # edge guards at the two side doors
        for y, sy in ((C.Y_SIDE_DOOR0, -1), (C.Y_SIDE_DOOR1, 1)):
            box(cl, x, x + sx * 0.005, y, y + sy * 0.035, 0.0, 1.25, STEEL, skip="z")


def egg_trays(s, x, y, z):
    """Three pulp trays in a stack, eggs in the top one, four of them used: a row of cups with peaks between them."""
    from cafe_work import CLOTH, paint
    nx, ny, st = 5, 4, 0.052; w, d, z1 = nx * st + 0.012, ny * st + 0.012, z + 0.036
    with paint(s, (0.60, 0.55, 0.47)):
        for q in range(3):
            z0 = z + 0.012 * q
            rbox(s, x + 0.004 * q, x + w, y, y + d - 0.003 * q, z0 + 0.003, z0 + 0.012, CLOTH, b=0.003, skip="z")
        for i in range(nx - 1):
            for j in range(ny - 1):
                lathe(s, (x + 0.006 + (i + 1) * st, y + 0.006 + (j + 1) * st, z1), [(0.013, 0), (0, 0.025)], CLOTH, n=4)
    for i in range(nx):
        for j in range(ny):
            if (i, j) not in ((4, 3), (3, 3), (4, 2), (2, 3)):
                lathe(s, (x + 0.006 + (i + 0.5) * st, y + 0.006 + (j + 0.5) * st, z1 + 0.002), [(0.0225, 0.010), (0.019, 0.032), (0, 0.046)], "IW_Cafe_CeramicCream", n=7)


def kitchen(bk, s):
    """A working kitchen: pans on hooks, plates, a board with bread, eggs, a pot on the range, cloths on its rail, the insect lamp."""
    k0 = YS + C.PART_T / 2
    # rail and pans on the hood's front edge
    rod(bk, (2.52, k0 + 0.62, 1.78), (3.28, k0 + 0.62, 1.78), 0.008, STEEL, n=6)
    for k, (x, r) in enumerate(((2.62, 0.10), (2.84, 0.085), (3.03, 0.075))):
        yy = k0 + 0.635
        rod(s, (x, yy, 1.785), (x, yy, 1.58), 0.007, BLACK, n=5)
        lathe(s, (x, yy, 1.58 - r), [(0, -0.02), (r * 0.8, -0.02), (r, 0.02)], BLACK, n=14, axis="y", creases=(1,))
        s.tint = (0.62, 0.58, 0.54)                                 # iron that has been fried in for years: bright steel burnt out under the ceiling panel (FR-728)
        lathe(s, (x, yy, 1.58 - r), [(r, 0.02), (r * 0.8, -0.016), (0, -0.016)], "IW_Cafe_SteelGrey", n=14, axis="y"); s.tint = None
    for k, x in enumerate((3.14, 3.2)):
        rod(s, (x, k0 + 0.63, 1.785), (x, k0 + 0.63, 1.55), 0.004, STEEL, n=4)
        if k:
            sphere(s, x, k0 + 0.63, 1.53, 0.032, STEEL, n=8, m=5)
        else:
            box(s, x - 0.03, x + 0.03, k0 + 0.627, k0 + 0.632, 1.47, 1.56, STEEL)
    lathe(s, (3.05, k0 + 0.3, 0.885), [(0.1, 0), (0.105, 0.01), (0.105, 0.14), (0.109, 0.145), (0.1, 0.145)], STEEL, n=16); disc(s, (3.05, k0 + 0.3, 1.02), 0.102, "IW_Cafe_Coffee", n=16)
    for sx in (-1, 1):
        tube(s, [(3.05 + sx * 0.105, k0 + 0.27, 0.98), (3.05 + sx * 0.14, k0 + 0.27, 0.985), (3.05 + sx * 0.14, k0 + 0.33, 0.985), (3.05 + sx * 0.105, k0 + 0.33, 0.98)], 0.005, STEEL, n=4, caps=False)
    rod(bk, (2.62, k0 + 0.64, 0.72), (3.18, k0 + 0.64, 0.72), 0.009, STEEL, n=6)                             # oven rail with cloths
    for (x, m) in ((2.72, PAPER), (2.98, "IW_Cafe_FabricGreen")):
        sweep(s, [(-0.004, -0.24), (-0.013, -0.02), (-0.009, 0.012), (0.009, 0.012), (0.013, -0.02), (0.006, -0.3)], x, x + 0.16, lambda u, d, z: (u, k0 + 0.64 + d, 0.72 + z), m, ends=False)
    for x in (2.7, 2.8, 2.98, 3.08):
        lathe(bk, (x, k0 + 0.605, 0.79), [(0.018, 0), (0.016, 0.022), (0, 0.022)], BLACK, n=8, axis="y")
    # cold table by the pass: plates, board with a loaf, eggs
    lathe(s, (1.18, k0 + 0.2, 0.88), [(0.07, 0)] + [p for k in range(5) for p in ((0.115, 0.014 + k * 0.013), (0.095, 0.011 + k * 0.013))] + [(0.115, 0.014 + 5 * 0.013)], CER, n=14, creases=tuple(range(1, 11)))
    lathe(s, (1.18, k0 + 0.2, 0.88 + 5 * 0.013), [(0.115, 0.014), (0.07, 0.006), (0, 0.006)], CER, n=14)
    for k in range(4):
        lathe(s, (1.38, k0 + 0.17, 0.88 + k * 0.017), [(0.03, 0), (0.06, 0.03)], CER, n=10)
    lathe(s, (1.38, k0 + 0.17, 0.931), [(0.06, 0.03), (0.03, 0.006), (0, 0.006)], CER, n=10)
    rbox(s, 1.42, 1.78, k0 + 0.3, k0 + 0.54, 0.88, 0.9, "IW_Cafe_OakLight", b=0.005, skip="z")
    for k in range(2):
        rbox(s, 1.48 + k * 0.02 + (0.17 if k else 0), 1.63 + (0.05 if k else 0), k0 + 0.35, k0 + 0.45, 0.9, 1.0 if not k else 0.996, "IW_Cafe_Crust", b=0.02, skip="z")
    rbox(s, 1.7, 1.712, k0 + 0.34, k0 + 0.45, 0.9, 0.99, CREAM, b=0.004, skip="z"); box(s, 1.46, 1.68, k0 + 0.50, k0 + 0.52, 0.9, 0.904, STEEL, skip="z"); rbox(s, 1.68, 1.78, k0 + 0.498, k0 + 0.522, 0.9, 0.915, BLACK, b=0.004, skip="z")
    egg_trays(s, 1.09, k0 + 0.35, 0.88)
    # one cup in the sink (it stays by night), sponge and detergent
    cup(s, 2.36, Y1 - 0.3, 0.583, CER, saucer=False, fill=CER, level=0.2, handle=0.8)
    lathe(s, (2.1, Y1 - 0.07, 0.86), [(0.03, 0), (0.03, 0.12), (0.012, 0.15), (0.012, 0.17), (0, 0.17)], "IW_Cafe_FoodYellow", n=8, creases=(1,)); rbox(s, 2.2, 2.29, Y1 - 0.1, Y1 - 0.04, 0.86, 0.885, "IW_Cafe_FoodGreen", b=0.005, skip="z")
    tube(bk, [(2.35, Y1 - 0.06, 0.85), (2.35, Y1 - 0.06, 1.15), (2.35, Y1 - 0.12, 1.2), (2.35, Y1 - 0.22, 1.19), (2.35, Y1 - 0.25, 1.13)], 0.012, STEEL, n=8)
    # insect lamp on the kitchen wall above the sink's side (IN-5): two violet tubes behind bars, on all night
    x, z = 3.0, 2.2
    rbox(bk, x - 0.17, x + 0.17, Y1 - 0.07, Y1, z - 0.09, z + 0.09, BLACK, b=0.008, skip="Y")
    for dz in (-0.035, 0.035):
        rod(bk, (x - 0.15, Y1 - 0.082, z + dz), (x + 0.15, Y1 - 0.082, z + dz), 0.011, "IW_Cafe_InsectLamp", n=8)
    for k in range(7):
        rod(bk, (x - 0.15 + k * 0.05, Y1 - 0.1, z - 0.085), (x - 0.15 + k * 0.05, Y1 - 0.1, z + 0.085), 0.0025, STEEL, n=4)


def staff_room(bk, s):
    """Signs of a shift: an apron and a tote on the rack, a bottle and a charger on the desk, slippers under the bench."""
    k0 = YS + C.PART_T / 2
    x, y = 5.75, 11.0
    sweep(s, [(0.0, 0.0), (0.012, -0.05), (0.03, -0.25), (0.02, -0.56)], x - 0.11, x + 0.13, lambda u, d, z: (u, y - 0.13 - d - 0.012 * math.sin((u - x) * 55), 1.68 + z), "IW_Cafe_FabricBrown", ends=False, nu=5)
    sweep(s, [(0.0, 0.0), (0.012, -0.05), (0.03, -0.25), (0.02, -0.56)], x - 0.11, x + 0.13, lambda u, d, z: (u, y - 0.129 - d - 0.012 * math.sin((u - x) * 55), 1.68 + z), "IW_Cafe_FabricBrown", ends=False, nu=5, flip=True)
    tube(s, [(x - 0.09, y - 0.13, 1.67), (x - 0.02, y - 0.10, 1.74), (x + 0.1, y - 0.13, 1.67)], 0.006, "IW_Cafe_FabricBrown", n=4, caps=False)
    # tote bag on another hook
    rbox(s, x + 0.07, x + 0.13, y - 0.1, y + 0.2, 1.08, 1.4, "IW_Cafe_Cushion", b=0.02); tube(s, [(x + 0.1, y - 0.02, 1.39), (x + 0.12, y + 0.03, 1.72), (x + 0.1, y + 0.11, 1.39)], 0.007, "IW_Cafe_Cushion", n=4, caps=False)
    # desk: PET bottle of tea, charger with its cable, pen cup
    lathe(s, (6.98, k0 + 0.42, 0.73), [(0.029, 0), (0.031, 0.02), (0.031, 0.13), (0.012, 0.18), (0.012, 0.195)], "IW_Cafe_Crust", n=10); lathe(s, (6.98, k0 + 0.42, 0.925), [(0.0145, 0), (0.0145, 0.016), (0, 0.016)], "IW_Cafe_FoodGreen", n=8, creases=(1,)); lathe(s, (6.98, k0 + 0.42, 0.73), [(0.0315, 0.04), (0.0315, 0.11)], PAPER, n=10)
    rbox(s, 7.38, 7.43, k0 + 0.24, k0 + 0.29, 0.73, 0.758, "IW_Cafe_PlasticWhite", b=0.005, skip="z")
    tube(s, [(7.4, k0 + 0.29, 0.742), (7.42, k0 + 0.38, 0.734), (7.34, k0 + 0.46, 0.734), (7.4, k0 + 0.54, 0.734), (7.5, k0 + 0.5, 0.734), (7.53, k0 + 0.36, 0.734)], 0.0025, "IW_Cafe_PlasticWhite", n=4)
    cyl(s, 7.52, k0 + 0.14, 0.73, 0.82, 0.032, BLACK, n=8)
    for k in range(4):
        rod(s, (7.52 + 0.01 * (k - 1), k0 + 0.14, 0.74), (7.5 + 0.018 * k, k0 + 0.13 + 0.01 * k, 0.88), 0.0035, ("IW_Cafe_FoodRed", "IW_Cafe_PlasticBlack", "IW_Cafe_FoodYellow", "IW_Cafe_CeramicCobalt")[k], n=4)
    # slippers under the bench (bench kit 7.56, 12.15)
    for k in range(2):
        yy = 12.42 + k * 0.12
        rbox(s, 7.36, 7.62, yy - 0.045, yy + 0.045, 0.0, 0.018, "IW_Cafe_Rubber", b=0.006, skip="z")
        sweep(s, [(-0.045, 0.0), (-0.035, 0.04), (0.0, 0.055), (0.035, 0.04), (0.045, 0.0)], 7.48, 7.61, lambda u, d, z: (u, yy + d, 0.016 + z), "IW_Cafe_FabricBrown", ends=False)


def yard(o, zg):
    """Behind the café: a bulkhead lamp over the back door, a rain pipe with its stain, beer crates beside the stocker, mop and bucket under the stair."""
    Y = C.DEPTH
    z = 2.32
    for x in (4.12, 7.95):                                                                                  # over the door; over the meters (FR-354)
        # a glass globe on a short neck: half a bowl on a black plate looked from the side like a lamp of which one half burns (FR-726). It ends 7 cm before the baked
        # light, so its shadow on the wall is no wider than the plate
        o.tint = (0.9, 0.88, 0.82)
        lathe(o, (x, Y, z), [(0.062, 0), (0.062, 0.010), (0.055, 0.014), (0.034, 0.016), (0.034, 0.034)], "IW_Cafe_SteelGrey", n=12, axis="y", creases=(1, 3))
        o.tint = None
        lathe(o, (x, Y + 0.076, z), [(0.0555 * math.cos(a), 0.0555 * math.sin(a)) for a in (math.radians(-49 + k * 139 / 7) for k in range(7))] + [(0.0, 0.0555)],
              "IW_Cafe_LightBack" if x < 5.0 else "IW_Cafe_LightWarm", n=12, axis="y")
    # rain pipe, brackets, shoe (its stain was a sheet 2 mm in front of the plaster: the bake left it black, FR-354)
    px = 9.75
    tube(o, [(px, Y + 0.05, 6.9), (px, Y + 0.05, zg + 0.25), (px, Y + 0.09, zg + 0.12), (px, Y + 0.17, zg + 0.07)], 0.038, "IW_Cafe_AluFrame", n=8)
    for zz in (0.8, 2.4, 4.3, 6.0):
        box(o, px - 0.055, px + 0.055, Y, Y + 0.095, zz, zz + 0.03, "IW_Cafe_SteelGrey", skip="y")
    # beer crates (own colours, no brand), two stacks between the stocker and the stair
    for (cx, cy, cnt) in ((5.95, 15.3, 3), (5.45, 15.29, 2)):
        for k in range(cnt):
            z0 = zg + k * 0.305
            crate(o, cx + 0.012 * (k % 2), cy, z0, "IW_Cafe_FoodYellow" if cx > 5.7 else "IW_Cafe_FoodRed", top=k == cnt - 1)
    # bucket with a wringer and the mop leaning on the wall, under the stair
    lathe(o, (2.6, 14.3, zg), [(0.12, 0), (0.15, 0.27), (0.158, 0.275), (0.158, 0.29), (0.14, 0.285), (0.125, 0.1), (0, 0.1)], "IW_Cafe_SafetyYellow", n=10, creases=(1, 3))
    rod(o, (2.5, 14.28, zg + 0.14), (2.32, 14.03, zg + 1.32), 0.012, "IW_Cafe_OakLight", n=6)
    lathe(o, (2.51, 14.29, zg + 0.1), [(0.08, 0), (0.05, 0.07), (0.015, 0.11)], PAPER, n=8)


def crate(o, x, y, z, mat, top):
    """Bottle crate 0.44 x 0.36 x 0.3: frame with slots (dark bands), handles; bottles' necks show in the top one."""
    w, d, h = 0.22, 0.17, 0.3
    rbox(o, x - w, x + w, y - d, y + d, z, z + h, mat, b=0.008, skip="zZ")
    for (za, zb) in ((0.07, 0.11), (0.15, 0.19)):
        for s in (-1, 1):
            box(o, x - w + 0.04, x + w - 0.04, y + s * d, y + s * (d + 0.0015), z + za, z + zb, "IW_Cafe_Duct", skip="Y" if s < 0 else "y")
    if top:
        for s in (-1, 1):
            box(o, x + min(s * w - s * 0.016, s * w), x + max(s * w - s * 0.016, s * w), y - d, y + d, z + h - 0.02, z + h, mat)
        box(o, x - w, x + w, y - d, y + d, z + h - 0.09, z + h - 0.085, "IW_Cafe_Duct", skip="z")
        for i in range(5):
            for k in range(3):
                if (i * 3 + k) % 5:
                    cyl(o, x - 0.17 + i * 0.085, y - 0.11 + k * 0.11, z + h - 0.085, z + h - 0.005, 0.018, "IW_Cafe_FoodBrown", n=4, r1=0.014, caps=(False, True))
