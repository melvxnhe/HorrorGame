"""streets_vending.py - the drinks machine and its bins (graphics loop round 2, P4; DECISIONS FR-320). Hooked into streets_kit.kit_defs / plan_instances.

Same place, size and collider as before (1.0 x 0.74 x 1.83 m, front to Blender -Y). A rounded cabinet with a door slab; behind the clear panel a lit
milk plate and thirty real bottles and cans on three shelves with sloped price strips and push buttons, so the goods move against each other when one
walks past; coin panel with note and coin slot, card reader and return lever, advert, product flap, lock, stickers, louvres, dead insects on the floor
of the case. Everything printed is one picture (Tools/world/textures/street_things_textures.py) in one material, IW_Vend_Kit.
IW_Vend_Front_* is only what lights the street: milk plate and header band (IwWorldBuilder.LightSources.cs reads their glow).
layout 0 red, 1 blue, 2 white: other header, other order of the goods, other advert.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "textures"))
import street_things_textures as TT  # noqa: E402
import streets_fill as F  # noqa: E402
from streets_fill import ft, lod, obox  # noqa: E402
from streets_lib import MB  # noqa: E402

KIT, DARK, GLASS = "IW_Vend_Kit", "IW_Vend_Dark", "IW_Vend_Glass"
COLOURS = ("Red", "BlueWhite", "White")
W, D, H = 1.0, 0.74, 1.83
Y0, YD = -D / 2, -D / 2 + 0.1                       # door front, cabinet front
COLLIDER = {0: {"center": [0.0, 0.935, 0.0], "size": [1.028, 1.87, 0.82]}, 1: {"center": [0.408, 0.935, 0.0], "size": [1.844, 1.87, 0.82]},
            -1: {"center": [-0.408, 0.935, 0.0], "size": [1.844, 1.87, 0.82]}}          # by bins; as before round 2 (Unity axes)

# goods per layout: three shelves of ten (index into TT.GOODS)
SHELVES = (
    ((0, 0, 1, 2, 3, 4, 5, 6, 7, 9), (4, 4, 8, 16, 17, 6, 5, 13, 14, 15), (10, 10, 11, 12, 11, 13, 14, 15, 18, 19)),
    ((4, 4, 5, 8, 8, 6, 7, 16, 17, 9), (0, 1, 2, 2, 3, 13, 13, 14, 15, 5), (11, 10, 12, 12, 10, 18, 19, 14, 15, 11)),
    ((2, 2, 0, 1, 3, 9, 4, 5, 8, 6), (13, 14, 15, 15, 7, 17, 16, 0, 4, 4), (10, 11, 12, 10, 19, 19, 18, 12, 11, 10)),
)
STRIP = ((0, 1, 1), (0, 0, 1), (1, 0, 0))
SOLD = {0: {7}, 1: {2, 9}}


def uvc(cell, inset=1.5):
    x0, y0, x1, y1 = TT.CELLS[cell]
    return ((x0 + inset) / 1024.0, 1 - (y1 - inset) / 1024.0, (x1 - inset) / 1024.0, 1 - (y0 + inset) / 1024.0)


def part(uv, a0, b0, a1, b1):
    """Part of a cell, in shares of its width and height (from the lower left)."""
    u0, v0, u1, v1 = uv
    return (u0 + (u1 - u0) * a0, v0 + (v1 - v0) * b0, u0 + (u1 - u0) * a1, v0 + (v1 - v0) * b1)


def front(m, x0, x1, z0, z1, y, mat, uv=None, y1=None):
    """Quad facing the street; y at the lower edge, y1 at the upper edge."""
    y1 = y if y1 is None else y1
    m.face([(x0, y, z0), (x1, y, z0), (x1, y1, z1), (x0, y1, z1)], mat,
           [(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])] if uv else None)


def raised(m, x0, x1, z0, z1, y, h, mat, uv=None, edge=DARK, bev=0.006):
    """Panel standing h off the door with sloped edges."""
    a = [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
    b = [(x0 + bev, y - h, z0 + bev), (x1 - bev, y - h, z0 + bev), (x1 - bev, y - h, z1 - bev), (x0 + bev, y - h, z1 - bev)]
    m.face(b, mat, [(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])] if uv else None)
    for i in range(4):
        j = (i + 1) % 4
        m.face([a[i], a[j], b[j], b[i]], edge, None)


def frame(m, x0, x1, z0, z1, X0, X1, Z0, Z1, y, mat, yi=None):
    """Four quads between an opening (x, z) and the outer rectangle (X, Z); yi = y of the inner edge."""
    yi = y if yi is None else yi
    o = [(X0, y, Z0), (X1, y, Z0), (X1, y, Z1), (X0, y, Z1)]
    n = [(x0, yi, z0), (x1, yi, z0), (x1, yi, z1), (x0, yi, z1)]
    for i in range(4):
        j = (i + 1) % 4
        ft(m, [o[i], o[j], n[j], n[i]], mat, (0, -1, 0))


def arc_profile(hx, r, y_front, seg):
    """Rounded front corner, left to right, as (x, y)."""
    L = [(-hx + r - r * math.cos(t * math.pi / 2 / seg), y_front + r - r * math.sin(t * math.pi / 2 / seg)) for t in range(seg + 1)]
    return L, [(-x, y) for x, y in L[::-1]]


def bottle(m, i, cx, cy, z):
    """Front half of one drink: rings of 4 faces, u runs with the angle (the shading is in the picture)."""
    name, kind = TT.GOODS[i][:2]
    h, R = TT.KIND_H[kind], 0.026 if kind == "slim" else 0.033
    if kind == "pet":
        prof = [(0.0, 0.93), (0.05, 1.0), (0.64, 1.0), (0.87, 0.44), (1.0, 0.43)] if lod() == 0 else [(0.0, 1.0), (0.64, 1.0), (1.0, 0.4)]
    else:
        prof = [(0.0, 0.86), (0.05, 1.0), (0.93, 1.0), (1.0, 0.85)] if lod() == 0 else [(0.0, 0.97), (1.0, 0.97)]
    n = 4 if lod() == 0 else 2
    u0, v0, u1, v1 = uvc("good%d" % i)
    ang = [math.pi * k / n for k in range(n + 1)]
    rings = [[(cx - R * q * math.cos(a), cy - R * q * math.sin(a), z + h * t) for a in ang] for t, q in prof]
    for k in range(len(prof) - 1):
        va, vb = v0 + (v1 - v0) * prof[k][0], v0 + (v1 - v0) * prof[k + 1][0]
        for j in range(n):
            ua, ub = u0 + (u1 - u0) * j / n, u0 + (u1 - u0) * (j + 1) / n
            m.face([rings[k][j], rings[k][j + 1], rings[k + 1][j + 1], rings[k + 1][j]], KIT, [(ua, va), (ub, va), (ub, vb), (ua, vb)])
    if lod() == 0 and z + h < 1.62:                                          # lid, seen from above
        m.face(rings[-1], KIT, [(u0 + (u1 - u0) * (0.3 + 0.4 * j / n), v1) for j in range(n + 1)])


def case(m, layout, FR):
    """The lit case: milk plate, floors, goods, strips, buttons, clear panel."""
    x, z0, z1, pitch = 0.43, 0.86, 1.70, 0.28
    yb = Y0 + 0.112
    bk = uvc("back")
    front(m, -x, x, z0, z1, yb, FR, bk)
    for sg in (-1, 1):
        ft(m, [(sg * x, Y0, z0), (sg * x, yb, z0), (sg * x, yb, z1), (sg * x, Y0, z1)], KIT, (-sg, 0, 0),
           [(part(bk, 0, 0, .1, 1)[0], bk[1]), (part(bk, 0, 0, .1, 1)[2], bk[1]), (part(bk, 0, 0, .1, 1)[2], bk[3]), (part(bk, 0, 0, .1, 1)[0], bk[3])])
    tr = uvc("tray")
    for r in range(3):
        zb = z1 - pitch * (r + 1)
        st = "strip%d" % STRIP[layout][r]
        zs = zb + 0.056
        front(m, -x, x, zb, zs, Y0 + 0.02, KIT, uvc(st), y1=Y0 + 0.044)
        # floor behind the strip and the underside of the shelf
        t = part(tr, 0, 0.0, 1, 1) if r == 2 else part(tr, 0, 0.55, 1, 1)
        m.face([(-x, Y0 + 0.044, zs), (x, Y0 + 0.044, zs), (x, yb, zs), (-x, yb, zs)], KIT, [(t[0], t[1]), (t[2], t[1]), (t[2], t[3]), (t[0], t[3])])
        if r < 2:
            m.face([(-x, yb, zb), (x, yb, zb), (x, Y0 + 0.02, zb), (-x, Y0 + 0.02, zb)], DARK, None)
        w = 2 * x / 10
        for k in range(10):
            cx = -x + w * (k + 0.5)
            bottle(m, SHELVES[layout][r][k], cx, Y0 + 0.098, zs + 0.001)
            if lod() == 0:                                                  # push button, 5 mm proud of the strip
                b = uvc("btnsold" if k in SOLD[STRIP[layout][r]] else "btn", 3)
                za, zc, ya, yc = zb + 0.003, zb + 0.017, Y0 + 0.021, Y0 + 0.027
                P = [(cx - 0.019, ya - 0.006, za), (cx + 0.019, ya - 0.006, za), (cx + 0.019, yc - 0.006, zc), (cx - 0.019, yc - 0.006, zc)]
                m.face(P, KIT, [(b[0], b[1]), (b[2], b[1]), (b[2], b[3]), (b[0], b[3])])
                m.face([P[3], P[2], (cx + 0.019, yc, zc), (cx - 0.019, yc, zc)], KIT, [(b[0], b[3])] * 4)
    front(m, -x, x, z0, z1, Y0 + 0.006, GLASS)


def sticker(m, cell, x0, z0, w, y, turn=0.0):
    c = TT.CELLS[cell]
    h = w * (c[3] - c[1]) / (c[2] - c[0])
    u = uvc(cell)
    cs, sn = math.cos(turn), math.sin(turn)
    P = [(x0 + a * cs - b * sn, y, z0 + a * sn + b * cs) for a, b in ((0, 0), (w, 0), (w, h), (0, h))]
    m.face(P, KIT, [(u[0], u[1]), (u[2], u[1]), (u[2], u[3]), (u[0], u[3])])


def slab(m):
    """The concrete slab a machine stands on, 5 cm high, 4 cm in front of the door; in a row the slabs close to one strip. Without it the feet stood in the
    shadow behind the kerb and the row seemed to hover (li_vending, FR-715). Drawn with the free grey of the picture, so no draw more."""
    x, y0, y1, z = W / 2 + 0.015, -D / 2 - 0.04, D / 2, 0.05
    u0, v0, u1, v1 = 820 / 1024.0, 1 - 1008 / 1024.0, 1008 / 1024.0, 1 - 952 / 1024.0
    uv = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    m.face([(-x, y0, z), (x, y0, z), (x, y1, z), (-x, y1, z)], KIT, uv)
    m.face([(-x, y0, -0.03), (x, y0, -0.03), (x, y0, z), (-x, y0, z)], KIT, uv)
    ft(m, [(-x, y1, -0.03), (-x, y0, -0.03), (-x, y0, z), (-x, y1, z)], KIT, (-1, 0, 0), uv)
    ft(m, [(x, y0, -0.03), (x, y1, -0.03), (x, y1, z), (x, y0, z)], KIT, (1, 0, 0), uv)
    F.contact_shadow(m, -x, x, y0, y1 - 0.01)


def machine(layout=0, bins=0):
    m = MB()
    FR, BD = "IW_Vend_Front_" + COLOURS[layout], "IW_Vend_Body_" + COLOURS[layout]
    near = lod() == 0
    seg = 3 if near else 1
    # ---- cabinet: rounded back corners, flat lid with a soft edge, plinth set back on four feet
    r = 0.022
    hx = W / 2
    pts = [(-hx, YD), (hx, YD), (hx, D / 2 - r), (hx - r, D / 2), (-hx + r, D / 2), (-hx, D / 2 - r)]
    ring = lambda z, i: [(x - math.copysign(i, x), y + (i if y < 0 else -i), z) for x, y in pts]  # noqa: E731
    F.loft_auto(m, [ring(0.07, 0), ring(H + 0.018, 0), ring(H + 0.036, 0.018)], BD, cap0=False, smooth=False)
    # behind it is raw grey sheet, not the printed colour: a white back lit from the pavement read as a screen that is on (C5C-2, FR-614)
    kb, back = (816 / 1024.0, 1 - 1012 / 1024.0, 1012 / 1024.0, 1 - 948 / 1024.0), m.mi(KIT)     # the free grey of the picture, no light in it; its cell "back" is the lit plate behind the bottles (C7A-1)
    for f in m.bm.faces:
        f.normal_update()
        if f.normal.y > 0.99:
            f.material_index = back
            for l in f.loops:
                l[m.uv].uv = (kb[0] + (kb[2] - kb[0]) * (l.vert.co.x / W + 0.5), kb[1] + (kb[3] - kb[1]) * l.vert.co.z / (H + 0.04))
    m.box((0, 0.02, 0.035), (W - 0.09, D - 0.12, 0.07), DARK)
    if near:
        for sx in (-1, 1):
            m.cyl((sx * 0.44, Y0 + 0.13, 0), (sx * 0.44, Y0 + 0.13, 0.075), 0.024, 8, DARK)
    # ---- door slab with round front corners, 10 mm narrower than the cabinet; dark gap behind it
    xo, rr, zb, zt = hx - 0.008, 0.03, 0.085, H + 0.006
    L, Rr = arc_profile(xo, rr, Y0, seg)
    L, Rr = [(-xo, YD - 0.006)] + L, Rr + [(xo, YD - 0.006)]
    for side in (L, Rr):
        for (xa, ya), (xb, yb) in zip(side[:-1], side[1:]):
            m.face([(xa, ya, zb), (xb, yb, zb), (xb, yb, zt - 0.014), (xa, ya, zt - 0.014)], BD, None, smooth=near)
    outer = L + Rr
    inset = [(x * 0.982, y + 0.012 if y < YD - 0.02 else y) for x, y in outer]
    for i in range(len(outer) - 1):                                             # soft top edge
        m.face([(*outer[i], zt - 0.014), (*outer[i + 1], zt - 0.014), (*inset[i + 1], zt), (*inset[i], zt)], BD, None)
    ft(m, [(x, y, zt) for x, y in inset], BD, (0, 0, 1))
    ft(m, [(x, y, zb) for x, y in outer], DARK, (0, 0, -1))
    X = xo - rr
    m.face([(-hx + 0.004, YD - 0.0055, 0.075), (hx - 0.004, YD - 0.0055, 0.075), (hx - 0.004, YD - 0.0055, H), (-hx + 0.004, YD - 0.0055, H)], DARK, None)
    # ---- front: header band, case, lower door with the flap opening
    front(m, -X, X, 1.79, zt - 0.014, Y0, BD)
    front(m, -X, X, 1.715, 1.79, Y0 - 0.002, FR, uvc("head%d" % layout, 3))
    frame(m, -0.43, 0.43, 0.86, 1.70, -X, X, 0.84, 1.715, Y0, BD)
    if near:
        frame(m, -0.43, 0.43, 0.86, 1.70, -0.445, 0.445, 0.845, 1.712, Y0 - 0.006, DARK, yi=Y0 - 0.001)      # dark rubber round the clear panel
    case(m, layout, FR)
    ox, oz0, oz1 = 0.30, 0.17, 0.37
    front(m, -X, X, oz1, 0.84, Y0, BD)
    front(m, -X, -ox, oz0, oz1, Y0, BD)
    front(m, ox, X, oz0, oz1, Y0, BD)
    front(m, -X, X, zb, oz0, Y0, BD)
    ad = "ad%d" % (layout % 2)
    if not near:
        front(m, -0.44, 0.06, 0.48, 0.808, Y0 - 0.004, KIT, uvc(ad))
        front(m, 0.14, 0.42, 0.51, 0.804, Y0 - 0.004, KIT, uvc("coin"))
        front(m, -ox, ox, oz0, oz1, Y0 + 0.02, DARK)
        slab(m)
        finish(m, bins)
        return m
    raised(m, -0.452, 0.072, 0.468, 0.82, Y0, 0.007, KIT, uvc(ad), bev=0.012)
    raised(m, 0.13, 0.43, 0.495, 0.815, Y0, 0.02, KIT, uvc("coin"), bev=0.01)
    yc = Y0 - 0.02
    # on the coin panel (x 0.14-0.42, z 0.505-0.805): lip of the note slot, boss of the coin slot, card reader, lever
    px = lambda a: 0.14 + 0.28 * a / 960.0  # noqa: E731
    pz = lambda b: 0.805 - 0.30 * b / 1008.0  # noqa: E731
    obox(m, (px(310), yc - 0.004, pz(400)), (1, 0, 0), (0, 1, 0), (0.125, 0.012, 0.008), DARK, bev=0.002)
    cu = uvc("coin")
    raised(m, px(60), px(420), pz(900), pz(540), yc, 0.012, KIT, part(cu, 60 / 960, 1 - 900 / 1008, 420 / 960, 1 - 540 / 1008), bev=0.004)
    m.cyl((px(800), yc, pz(630)), (px(800), yc - 0.016, pz(630)), 0.014, 10, DARK)
    # coin return: a cup in the door
    raised(m, 0.27, 0.40, 0.40, 0.47, Y0, 0.012, DARK, None, bev=0.008)
    front(m, 0.285, 0.385, 0.412, 0.455, Y0 - 0.0125, "IW_Pit_Dark")
    # flap: a pocket with a smoked lid that hangs a little open, steel lip
    yk = Y0 + 0.13
    for pa, pb, nrm in (((-ox, Y0), (-ox, yk), (1, 0, 0)), ((ox, yk), (ox, Y0), (-1, 0, 0))):
        ft(m, [(*pa, oz0), (*pb, oz0), (*pb, oz1), (*pa, oz1)], DARK, nrm)
    ft(m, [(-ox, Y0, oz0), (ox, Y0, oz0), (ox, yk, oz0), (-ox, yk, oz0)], DARK, (0, 0, 1))
    ft(m, [(-ox, yk, oz0), (ox, yk, oz0), (ox, yk, oz1), (-ox, yk, oz1)], "IW_Pit_Dark", (0, -1, 0))
    frame(m, -ox, ox, oz0, oz1, -ox - 0.022, ox + 0.022, oz0 - 0.022, oz1 + 0.022, Y0 - 0.007, DARK, yi=Y0)
    front(m, -ox + 0.006, ox - 0.006, oz0 + 0.03, oz1 - 0.004, Y0 + 0.05, DARK, y1=Y0 + 0.006)
    obox(m, (0, Y0 + 0.047, oz0 + 0.034), (1, 0, 0), (0, 1, 0), (0.42, 0.012, 0.012), DARK, bev=0.003)
    # lock on the right edge, stickers (never quite straight)
    raised(m, 0.4385, 0.4595, 1.02, 1.075, Y0 - 0.0005, 0.006, KIT, uvc("lock", 8), bev=0.002)
    s = 1 if layout != 1 else -1
    sticker(m, "addr", -0.44, 0.385, 0.115, Y0 - 0.0015, 0.0)
    sticker(m, "kuzu", 0.33 if s > 0 else -0.445, 0.195, 0.11, Y0 - 0.0015, 0.03 * s)
    sticker(m, "cam", -0.445 if s > 0 else 0.33, 0.215, 0.105, Y0 - 0.0015, -0.02)
    sticker(m, "warn", 0.08, 0.395, 0.095, Y0 - 0.0015, -0.012)
    # ---- sides: faded print, louvres at the back, one sticker
    su = uvc("side")
    for sg in (-1, 1):
        xs = sg * (hx + 0.0015)
        P = [(xs, YD + 0.03, 1.22), (xs, D / 2 - 0.05, 1.22), (xs, D / 2 - 0.05, 1.48), (xs, YD + 0.03, 1.48)]
        U = [(su[0], su[1]), (su[2], su[1]), (su[2], su[3]), (su[0], su[3])]
        if sg < 0:                                                              # text runs left to right on both sides
            U = [(su[2], su[1]), (su[0], su[1]), (su[0], su[3]), (su[2], su[3])]
        ft(m, P, KIT, (sg, 0, 0), U)
        ft(m, [(xs, 0.10, 0.12), (xs, 0.32, 0.12), (xs, 0.32, 0.46), (xs, 0.10, 0.46)], "IW_Pit_Dark", (sg, 0, 0))
        for k in range(8):
            z = 0.135 + k * 0.043
            ft(m, [(xs, 0.095, z + 0.026), (xs, 0.325, z + 0.026), (sg * (hx + 0.014), 0.325, z), (sg * (hx + 0.014), 0.095, z)], BD, (sg, 0, 1))
    # fixing irons to the wall
    for sx in (-0.3, 0.3):
        obox(m, (sx, D / 2 + 0.018, H - 0.06), (1, 0, 0), (0, 1, 0), (0.05, 0.04, 0.05), DARK)
    slab(m)
    finish(m, bins)
    return m


def finish(m, bins):
    if bins:
        for k in range(2):
            recycle_bin(m, bins * (W / 2 + 0.24 + 0.4 * k), -D / 2 + 0.22, k)


def recycle_bin(m, x, y, k=0):
    """Bin beside the machines, 0.36 x 0.36 x 0.88: body narrower at the foot, white lid with a slope and two holes, label; the first one is full: a can
    and a bottle stand on it."""
    near = lod() == 0
    w, f = 0.18, 0.165
    B, WH = "IW_Vend_BinBlue", "IW_Prop_PlasticWhite"
    ring = lambda h, z, sg: F.rr_ring(h, h, 0.03, sg, z, x, y)  # noqa: E731
    sg = 2 if near else 1
    r0, fl = ring(f, 0.0, sg)
    F.loft_auto(m, [r0, ring(w - 0.004, 0.70, sg)[0]], B, cap0=False, cap1=False, flags=fl)
    zf, zb, e = 0.785, 0.88, w + 0.008
    lid = lambda h, i: [(px, py, h if h < 0.75 else zf + (zb - zf) * (py - (y - e)) / (2 * e) - i) for px, py, _ in F.rr_ring(e - i, e - i, 0.035, sg, 0, x, y)[0]]  # noqa: E731
    F.loft_auto(m, [lid(0.69, 0.0), lid(1.0, 0.010), ] + ([[(a * 1.0, b, c + 0.010) for a, b, c in lid(1.0, 0.012)]] if near else []), WH, cap0=False, cap1=True, flags=fl)
    n = (0, -(zb - zf), 2 * e)
    zm = (zf + zb) / 2
    for s in (-1, 1):
        c = (x + s * 0.083, y, zm + 0.003)
        m.disc(c, n, 0.056, 12 if near else 6, "IW_Pit_Dark", up=(0, 1, 0))
        if near:                                                                # collar of the hole
            ax = F.Vector(n).normalized()
            m.lathe(F.Vector(c) - ax * 0.004, [(0.068, 0.0), (0.064, 0.012), (0.056, 0.012), (0.055, 0.0)], 12, WH, axis=tuple(ax), cap_top=False)
    if near:
        lab = uvc("bin%d" % k)
        zq = 0.45
        yq = y - (f + (w - 0.004 - f) * zq / 0.70) - 0.0025
        P = [(x - 0.12, yq, zq), (x + 0.12, yq, zq), (x + 0.12, yq - 0.003, zq + 0.15), (x - 0.12, yq - 0.003, zq + 0.15)]
        m.face(P, KIT, [(lab[0], lab[1]), (lab[2], lab[1]), (lab[2], lab[3]), (lab[0], lab[3])])
        if k == 0:                                                              # left behind
            for i, dx, dy in ((13, 0.0, 0.14), (0, 0.13, 0.125)):
                full_bottle(m, i, x + dx, y + dy, zf + (zb - zf) * (dy + e) / (2 * e) + 0.002)
    F.contact_shadow(m, x - w + 0.01, x + w - 0.01, y - w + 0.01, y + w - 0.01, reach=0.15)


def full_bottle(m, i, cx, cy, z):
    """A drink seen from all sides (the picture twice round), standing."""
    kind = TT.GOODS[i][1]
    h, R = TT.KIND_H[kind], 0.033
    prof = [(0.0, 0.9), (0.05, 1.0), (0.64, 1.0), (0.87, 0.44), (1.0, 0.43)] if kind == "pet" else [(0.0, 0.86), (0.05, 1.0), (0.93, 1.0), (1.0, 0.85)]
    u0, v0, u1, v1 = uvc("good%d" % i)
    n = 8
    for a, b in zip(prof[:-1], prof[1:]):
        for j in range(n):
            t0, t1 = 2 * math.pi * j / n, 2 * math.pi * (j + 1) / n
            P = [(cx - R * q * math.cos(t), cy - R * q * math.sin(t), z + h * s) for (s, q), t in ((a, t0), (a, t1), (b, t1), (b, t0))]
            ua, ub = (j % 4) / 4, (j % 4 + 1) / 4
            m.face(P, "IW_Vend_Goods", [(u0 + (u1 - u0) * ua, v0 + (v1 - v0) * a[0]), (u0 + (u1 - u0) * ub, v0 + (v1 - v0) * a[0]),
                                        (u0 + (u1 - u0) * ub, v0 + (v1 - v0) * b[0]), (u0 + (u1 - u0) * ua, v0 + (v1 - v0) * b[0])], smooth=True)
    s, q = prof[-1]
    m.face([(cx - R * q * math.cos(2 * math.pi * j / n), cy - R * q * math.sin(2 * math.pi * j / n), z + h) for j in range(n)], "IW_Vend_Goods", [(u0 + 0.05, v1)] * n)


class VendKit(F.FillKit):
    """FillKit with the collider the machine always had."""

    def __init__(self, layout, bins):
        F.FillKit.__init__(self, lambda: machine(layout, bins))
        self.collider = COLLIDER[bins]


def fbx_name(layout, bins):
    return "Prop_VendingMachine" + ("", "_B", "_C")[layout] + ({0: "", 1: "_BinsR", -1: "_BinsL"}[bins])
