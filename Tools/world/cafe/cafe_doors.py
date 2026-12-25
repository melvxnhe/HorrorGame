"""cafe_doors.py - the leaves of the café's doors (kit pieces; asset quality, buildings, package P10). Name, pivot, outer size, hinge side, lever and signs are those
that GameAssembler.Cafe, cafe_place.py and the clearance check know from cafe_kits.py; what changed is how a leaf is made: rails and stiles round sunk panels, beads
round the glass, kick plates, hinges, closers, paint that is dark where hands and shoes come. Kit frame: X right seen from the front, front -Y, Z up (cafe_kits.py).
"""
import math

import cafe_geo as G
from cafe_lib import MB, box, cross, cyl, sub
from cafe_shell import PLAIN, STEEL, WALNUT, rgb, sweep

BLACK, GREY, BRASS, RIBBED, GLASS, ALU = "IW_Cafe_SteelBlack", "IW_Cafe_SteelGrey", "IW_Cafe_Brass", "IW_Cafe_GlassRibbed", "IW_Cafe_Glass", "IW_Cafe_AluFrame"
UP = (0.0, 0.0, 1.0)


def _sign(mb, center, axis, w, h, mat, atlas, cell):
    G.sign_quad(mb, center, axis, w, h, mat, G.cellr(atlas, cell), flip=True)    # kit frame is not mirrored


def _rect(s, x0, x1, z0, z1):
    """Corners of a rectangle on the face s (-1 front, +1 back) in the order in which `sweep` offsets inwards."""
    q = [(x0, 0.0, z0), (x1, 0.0, z0), (x1, 0.0, z1), (x0, 0.0, z1)]
    return q if sum(a * b for a, b in zip(cross((0.0, float(s), 0.0), sub(q[1], q[0])), UP)) > 0 else q[::-1]


def quad(m, s, y, x0, x1, z0, z1, mat, tone=None):
    q = [(x0, s * y, z0), (x1, s * y, z0), (x1, s * y, z1), (x0, s * y, z1)]
    m.poly_n(q, (0, s, 0), mat, uv=[(x0, z0), (x1, z0), (x1, z1), (x0, z1)], col=[tone(p) for p in q] if tone else None)


def ring(m, s, x0, x1, z0, z1, prof, mat, col=None, tex="z"):
    sweep(m, _rect(s, x0, x1, z0, z1), prof, (0.0, float(s), 0.0), mat, closed=True, col=col, tex=tex)


def used(base, w, lever=True, k=1.0, x0=0.0):
    """Tone of a painted leaf: greasy round the lever, dark at the foot, the edge that shuts rubbed pale. base: rgb factors."""
    def f(p):
        d = math.hypot(p[0] - (x0 + w - 0.09), (p[2] - 1.0) * 0.75) if lever else 9.0
        v = 1.0 - 0.26 * k * math.exp(-(d / 0.15) ** 2) - 0.30 * k * max(0.0, 1.0 - p[2] / 0.45) ** 1.5
        return tuple(b * (v ** e) for b, e in zip(base, (0.92, 1.0, 1.18)))
    return f


def face(m, s, t, x0, x1, h, mat, tone, holes=(), cuts=(0.62, 0.86, 1.04, 1.26)):
    """The front (s = -1) or back of a leaf round its panels and glass: rails run through, stiles stand between them; the outer stile is cut near the lever, so that
    the hand's dirt has corners to sit on. holes: (x0, x1, z0, z1)."""
    zs = sorted({0.0, h} | {v for q in holes for v in q[2:]})
    for a, b in zip(zs, zs[1:]):
        mid = (a + b) / 2; row = sorted(q for q in holes if q[2] < mid < q[3]); xs = [x0] + [v for q in row for v in q[:2]] + [x1]
        for i in range(0, len(xs), 2):
            c = [a] + ([v for v in cuts if a + 0.02 < v < b - 0.02] if i == len(xs) - 2 and row else []) + [b]
            for u, v in zip(c, c[1:]):
                quad(m, s, t / 2, xs[i], xs[i + 1], u, v, mat, tone)


def rim(m, x0, x1, t, h, mat, col=None, y0=None, y1=None):
    """The narrow sides of a leaf."""
    t0, m.tint = m.tint, col
    box(m, x0, x1, -t / 2 if y0 is None else y0, t / 2 if y1 is None else y1, 0, h, mat, skip="yY"); m.tint = t0


def panel(m, s, t, x0, x1, z0, z1, mat, tone, depth=0.006, lift=0.004):
    """A sunk panel with a raised field."""
    y = t / 2; k = (1.10, 0.62, 0.86, 1.05)
    ring(m, s, x0, x1, z0, z1, [(0.0, y), (0.011, y - depth), (0.030, y - depth), (0.042, y - depth + lift)], mat, lambda i, p: tuple(v * k[i] for v in tone(p)))
    e = 0.042; quad(m, s, y - depth + lift, x0 + e, x1 - e, z0 + e, z1 - e, mat, tone)


def kick(m, s, t, x0, x1, z0, z1):
    """Stainless plate screwed on, dented and dull along its lower edge."""
    y = t / 2 + 0.0015; d = lambda p: (0.70, 0.69, 0.66) if p[2] < 0.1 else (1.0, 1.0, 0.98)
    quad(m, s, y, x0, x1, z0, z1, STEEL, d)
    q = [(x0, s * t / 2, z1), (x1, s * t / 2, z1), (x1, s * y, z1), (x0, s * y, z1)]; m.poly_n(q, UP, STEEL)


def lever(mb, x, z, t, both=True, mat=STEEL, sides=None):
    """Lever handle at (x, z) on a leaf of thickness t, the lever pointing back towards the hinge (-X); a cylinder rose under it."""
    for s in sides or ((-1, 1) if both else (-1,)):
        y0 = s * t / 2; y1 = y0 + s * 0.06
        cyl(mb, x, z, min(y0, y0 + s * 0.008), max(y0, y0 + s * 0.008), 0.026, mat, n=10, axis="y", caps=(s < 0, s > 0))
        cyl(mb, x, z, min(y0, y1), max(y0, y1), 0.009, mat, n=6, axis="y", caps=(False, False))
        box(mb, x - 0.12, x + 0.010, min(y1, y1 - s * 0.016), max(y1, y1 - s * 0.016), z - 0.010, z + 0.010, mat)


def hinges(m, s, t, h, mat=STEEL, zs=None):
    for z in zs or (0.22, h / 2, h - 0.25):
        cyl(m, -0.002, s * (t / 2 + 0.003), z, z + 0.10, 0.0075, mat, n=6, caps=(False, False))


def closer(m, s, t, h, mat=GREY, x=0.05):
    """ドアクローザー: the body under the head of the leaf, two arms folded along it."""
    y = lambda a, b: sorted((s * (t / 2 + a), s * (t / 2 + b)))
    t0, m.tint = m.tint, (0.90, 0.88, 0.82)
    box(m, x, x + 0.215, *y(0.0, 0.034), h - 0.105, h - 0.050, mat, skip="Y" if s < 0 else "y")
    m.tint = (0.62, 0.60, 0.56)
    box(m, x + 0.13, x + 0.38, *y(0.016, 0.030), h - 0.048, h - 0.040, mat); box(m, x - 0.02, x + 0.38, *y(0.002, 0.014), h - 0.038, h - 0.031, mat)
    m.tint = t0


# ================================================================================================ hinged leaves
def door_staff():
    """Staff door (CD§7: ribbed glass panel): walnut frame and panel leaf 0.96 x 2.03 of the old shop, ribbed glass, kick plates, STAFF ONLY plate on the guest side (+Y:
    the door faces the corridor, its back faces the floor). It swings both ways, so it turns on a floor spring (cafe_shell.strips) and has neither hinge nor closer."""
    m = MB(); w, h, t = 0.96, 2.03, 0.042
    gx0, gx1, gz0, gz1 = 0.24, 0.70, 1.05, 1.85; P = ((0.125, 0.435, 0.31, 0.88), (0.525, 0.835, 0.31, 0.88)); tone = used((1.0, 0.98, 0.95), w)
    rim(m, 0, w, t, h, WALNUT, (0.80, 0.78, 0.75))
    box(m, gx0, gx1, -0.004, 0.004, gz0, gz1, RIBBED, skip="xXzZ")
    for s in (-1, 1):
        face(m, s, t, 0, w, h, WALNUT, tone, [(gx0, gx1, gz0, gz1), *P])
        for q in P:
            panel(m, s, t, *q, WALNUT, tone, depth=0.010, lift=0.006)
        ring(m, s, gx0 - 0.016, gx1 + 0.016, gz0 - 0.016, gz1 + 0.016, [(0.0, t / 2), (0.004, t / 2 + 0.007), (0.015, t / 2 + 0.006), (0.022, 0.004)], BLACK)      # beads that hold the glass
        kick(m, s, t, 0.03, w - 0.03, 0.02, 0.25)
    lever(m, w - 0.07, 1.0, t)
    _sign(m, (w / 2, t / 2 + 0.003, 1.54), "+y", 0.24, 0.06, "IW_Cafe_SignsFlat", "signs", "staff_only")
    box(m, w / 2 - 0.13, w / 2 + 0.13, t / 2, t / 2 + 0.002, 1.505, 1.575, BLACK)
    return {"Cafe_Door_Staff": (m, (0, 0, 0))}


def door_plain(w=0.83, h=2.03, name="Cafe_Door_Plain", base=(0.70, 0.675, 0.61), sign=None, indicator=False, halves=False, hinge=1):
    """Painted leaf with two sunk panels. halves: the +Y half with its lever is an object of its own, Side_In, a child of the other half, so the leaf turns as one while
    each face takes the light of its own room (C6B-1, FR-641). hinge: the side on which the pins stand (the leaf opens that way)."""
    m = MB(); t = 0.04; side = {-1: m, 1: MB() if halves else m}; tone = used(rgb(*base), w); P = ((0.11, w - 0.11, 0.27, 0.93), (0.11, w - 0.11, 1.13, 1.87))
    if halves:
        rim(m, 0, w, t, h, PLAIN, rgb(*base), y1=0.0); rim(side[1], 0, w, t, h, PLAIN, rgb(*base), y0=0.0)
    else:
        rim(m, 0, w, t, h, PLAIN, rgb(*base))
    for s in (-1, 1):
        face(side[s], s, t, 0, w, h, PLAIN, tone, P)
        for q in P:
            panel(side[s], s, t, *q, PLAIN, tone)
        kick(side[s], s, t, 0.02, w - 0.02, 0.012, 0.19)
        lever(side[s], w - 0.07, 1.0, t, sides=(s,))
    hinges(side[hinge], hinge, t, h); closer(side[hinge], hinge, t, h, PLAIN)
    if sign:
        _sign(m, (w / 2, -t / 2 - 0.007, 1.55), "-y", 0.16, 0.16, "IW_Cafe_SignsFlat", "signs", sign)
        box(m, w / 2 - 0.085, w / 2 + 0.085, -t / 2 - 0.0066, -t / 2, 1.465, 1.635, STEEL, skip="Y")
    if indicator:                                      # 使用中 / 空き indicator above the lever (outer side)
        _sign(m, (w - 0.07, -t / 2 - 0.007, 1.13), "-y", 0.07, 0.035, "IW_Cafe_SignsFlat", "signs", "vacant")
        box(m, w - 0.108, w - 0.032, -t / 2 - 0.0066, -t / 2, 1.109, 1.151, STEEL, skip="Y")
    return {name: (m, (0, 0, 0)), **({"Side_In": (side[1], (0, 0, 0))} if halves else {})}


def door_back(inside=-1, name="Cafe_Door_Back", sign="back_door", w=0.86, halves=False):
    """Steel door: pressed leaf, repainted grey-green, keyhole outside, thumb-turn, closer and sign inside. inside = -1: the inside is the kit front (-Y); +1: the inside is +Y
    (the back door since review D1 hangs on its NE jamb, so its front faces the yard). halves: the +Y half is an object of its own, Side_In (FR-585)."""
    m = MB(); h, t = 2.03, 0.05; s_in = inside; side = {-1: m, 1: MB() if halves else m}; base = (0.86, 0.88, 0.82)
    if halves:
        rim(m, 0, w, t, h, GREY, base, y1=0.0); rim(side[1], 0, w, t, h, GREY, base, y0=0.0)
    else:
        rim(m, 0, w, t, h, GREY, base)
    P = ((0.10, w - 0.10, 0.29, 0.86), (0.10, w - 0.10, 1.20, 1.72))
    for s in (-1, 1):
        tone = used(base if s == s_in else (0.84, 0.84, 0.78), w, k=1.0 if s == s_in else 1.45)                        # weather outside
        face(side[s], s, t, 0, w, h, GREY, tone, P)
        for (a, b, c, d) in P:                                                                          # two shallow pressed fields stiffen the sheet
            k = (1.06, 0.80); y = t / 2; o = 1 if (c > 1.0 and s == s_in and sign) else 0
            ring(side[s], s, a, b, c, d, [(0.0, y), (0.012, y - 0.004)], GREY, lambda i, p, f=tone: tuple(v * k[i] for v in f(p)))
            quad(side[s], s, y - 0.004, a + 0.012, b - 0.012, c + 0.012, d - 0.012, GREY, tone)
        kick(side[s], s, t, 0.03, w - 0.03, 0.02, 0.23)
        lever(side[s], w - 0.07, 1.0, t, sides=(s,), mat=BLACK)
    mi, mo = side[s_in], side[-s_in]
    Y = lambda a, b: (min(s_in * a, s_in * b), max(s_in * a, s_in * b))                                  # a y-range on the inside, measured outwards from the middle
    cyl(mi, w - 0.07, 1.15, *Y(t / 2, t / 2 + 0.012), 0.018, BRASS, n=8, axis="y")                      # thumb-turn rose (inside)
    box(mi, w - 0.075, w - 0.065, *Y(t / 2 + 0.012, t / 2 + 0.028), 1.13, 1.17, BRASS)
    cyl(mo, w - 0.07, 1.15, *Y(-t / 2, -t / 2 - 0.006), 0.016, BRASS, n=8, axis="y")                    # cylinder (outside)
    closer(mi, s_in, t, h, GREY, x=0.03); hinges(mo, -s_in, t, h, GREY)
    if sign:
        _sign(mi, (w / 2, s_in * (t / 2 + 0.002), 1.5), "-y" if s_in < 0 else "+y", 0.3, 0.075, "IW_Cafe_SignsFlat", "signs", sign)
        mi.poly_n([(w / 2 + a, s_in * (t / 2 + 0.0008), 1.5 + b) for a, b in ((-0.156, -0.043), (0.156, -0.043), (0.156, 0.043), (-0.156, 0.043))], (0, s_in, 0), GREY, col=[(1.3, 1.25, 1.15)] * 4)
    return {name: (m, (0, 0, 0)), **({"Side_In": (side[1], (0, 0, 0))} if halves else {})}


# ================================================================================================ sliding leaves
def pull(m, s, t, x, z0, z1, w=0.019):
    """引手: a stainless shell let into the leaf."""
    y = t / 2
    ring(m, s, x - w, x + w, z0, z1, [(0.0, y), (0.001, y + 0.002), (0.005, y + 0.002), (0.009, y - 0.011)], STEEL, lambda i, p: ((0.9,) * 3, (1.1,) * 3, (1.1,) * 3, (0.42, 0.41, 0.40))[i])
    quad(m, s, y - 0.011, x - w + 0.009, x + w - 0.009, z0 + 0.009, z1 - 0.009, STEEL, lambda p: (0.45, 0.44, 0.42))


def door_slide_kitchen():
    """Kitchen door (review D1): a painted sliding leaf 0.9 x 2.03 on a top track on the corridor side; let-in pulls, a small window, 厨房 plate. Origin bottom centre."""
    m = MB(); w, h, t = 0.9, 2.03, 0.04; a = -w / 2; base = rgb(0.72, 0.70, 0.64); tone = used(base, w, x0=a, k=1.1); W_ = (-0.15, 0.15, 1.35, 1.75)
    rim(m, a, -a, t, h, PLAIN, base)
    box(m, W_[0], W_[1], -0.003, 0.003, W_[2], W_[3], GLASS, skip="xXzZ")
    for s in (-1, 1):
        cells = [W_, (a + 0.041, a + 0.079, 0.85, 1.15), (-a - 0.079, -a - 0.041, 0.85, 1.15)]
        face(m, s, t, a, -a, h, PLAIN, tone, cells)
        ring(m, s, *W_, [(-0.012, t / 2), (-0.010, t / 2 + 0.004), (0.004, t / 2 + 0.004), (0.008, 0.003)], STEEL)
        for x in (a + 0.06, -a - 0.06):
            pull(m, s, t, x, 0.85, 1.15)
        kick(m, s, t, a + 0.02, -a - 0.02, 0.012, 0.24)
    _sign(m, (0, -t / 2 - 0.005, 1.9), "-y", 0.2, 0.05, "IW_Cafe_SignsFlat", "signs", "kitchen")
    box(m, -0.104, 0.104, -t / 2 - 0.0046, -t / 2, 1.871, 1.929, STEEL, skip="Y")
    for x in (a + 0.1, -a - 0.1):                                                                       # hanger wheels on the track
        cyl(m, 0.0, h + 0.04, x - 0.01, x + 0.01, 0.025, STEEL, n=8, axis="x")
        box(m, x - 0.01, x + 0.01, -0.005, 0.005, h, h + 0.04, STEEL)
    return {"Cafe_Door_Slide": (m, (0, 0, 0))}


def wc_slide():
    """Accessible WC sliding leaf 0.94 x 2.03: painted, bar handle, accessible-toilet sign and 使用中 indicator on the lobby side (-Y)."""
    m = MB(); w, h, t = 0.94, 2.03, 0.04; a = -w / 2; base = rgb(0.72, 0.695, 0.63); f = used(base, w, x0=a, k=0.9)
    tone = lambda p: f((-p[0], p[1], p[2]))                                                             # the handle is on the left
    rim(m, a, -a, t, h, PLAIN, base)
    for s in (-1, 1):
        q = (a + 0.16, -a - 0.10, 0.27, 1.87); face(m, s, t, a, -a, h, PLAIN, tone, [q])
        ring(m, s, *q, [(0.0, t / 2), (0.009, t / 2 - 0.004)], PLAIN, lambda i, p: tuple(v * (1.06, 0.76)[i] for v in tone(p))); quad(m, s, t / 2 - 0.004, q[0] + 0.009, q[1] - 0.009, q[2] + 0.009, q[3] - 0.009, PLAIN, tone)
        kick(m, s, t, a + 0.02, -a - 0.02, 0.012, 0.22)
        y0, y1 = sorted((s * (t / 2 + 0.022), s * (t / 2 + 0.030))); cyl(m, a + 0.065, (y0 + y1) / 2, 0.70, 1.30, 0.009, STEEL, n=8)
        for z in (0.75, 1.25):
            box(m, a + 0.060, a + 0.070, min(s * t / 2, (y0 + y1) / 2), max(s * t / 2, (y0 + y1) / 2), z - 0.005, z + 0.005, STEEL, skip="yY")
    _sign(m, (0, -t / 2 - 0.002, 1.55), "-y", 0.2, 0.2, "IW_Cafe_SignsFlat", "signs", "toilet_acc")
    _sign(m, (-w / 2 + 0.065, -t / 2 - 0.032, 1.38), "-y", 0.07, 0.035, "IW_Cafe_SignsFlat", "signs", "vacant")
    box(m, a + 0.028, a + 0.102, -t / 2 - 0.0316, -t / 2, 1.360, 1.400, STEEL, skip="Y")
    return {"Cafe_Door_WCSlide": (m, (0, 0, 0))}


def _glazed(m, w, h, t, f, foot, mat, tint=None):
    """Frame of an automatic leaf: hollow profiles with a bead and a rubber joint round the pane, a seam where stile and rail meet."""
    x0, x1 = -w / 2, w / 2; m.tint = tint
    rim(m, x0, x1, t, h, mat, tint); c = tint or (1.0, 1.0, 1.0); low = lambda p: tuple(v * (0.62 if p[2] < 0.03 else 1.0) for v in c)
    for s in (-1, 1):
        face(m, s, t, x0, x1, h, mat, low, [(x0 + f, x1 - f, foot, h - f)], cuts=())
        ring(m, s, x0 + f, x1 - f, foot, h - f, [(0.0, t / 2), (0.003, t / 2 - 0.004), (0.010, t / 2 - 0.004), (0.012, 0.003)], mat, lambda i, p: tuple(v * (1.1, 0.35, 0.95, 0.18)[i] for v in c))
        quad(m, s, t / 2 + 0.0006, x0 + 0.004, x1 - 0.004, foot - 0.006, foot - 0.004, mat, lambda p: tuple(v * 0.25 for v in c))
    m.tint = None
    box(m, x0 + f, x1 - f, -0.003, 0.003, foot, h - f, GLASS, skip="xXzZ")


def auto_leaf():
    """Outer automatic door leaf 0.98 x 2.28: aluminium frame, clear glass, a white safety band."""
    m = MB(); w, h, t, f = 0.98, 2.28, 0.04, 0.05
    _glazed(m, w, h, t, f, 0.1, ALU, (0.80, 0.79, 0.77))
    for s in (-1, 1):
        box(m, -w / 2 + f, w / 2 - f, min(s * 0.0035, s * 0.004), max(s * 0.0035, s * 0.004), 1.0, 1.04, "IW_Cafe_PlasticWhite", skip="xXzZ" + ("Y" if s < 0 else "y"))
    return {"Cafe_AutoDoor_Leaf": (m, (0, 0, 0))}


def inner_leaf():
    """Inner (風除室) automatic leaf 0.98 x 2.05: black steel frame, glass, brass pull bar."""
    m = MB(); w, h, t, f = 0.98, 2.05, 0.04, 0.045; x0, x1 = -w / 2, w / 2
    _glazed(m, w, h, t, f, 0.12, BLACK)
    G.sign_quad(m, (x0 + 0.2, -0.0035, 1.3), "-y", 0.14, 0.07, "IW_Cafe_Extra", G.cellr("extra", "qr"), flip=True)       # shop QR / payment sticker on the street face (review A3)
    for s in (-1, 1):
        cyl(m, x1 - 0.1, (s * (t / 2 + 0.035)), 0.75, 1.35, 0.012, BRASS, n=8)
        for z in (0.8, 1.3):
            box(m, x1 - 0.105, x1 - 0.095, min(s * t / 2, s * (t / 2 + 0.035)), max(s * t / 2, s * (t / 2 + 0.035)), z - 0.005, z + 0.005, BRASS)
    return {"Cafe_Door_Inner": (m, (0, 0, 0))}
