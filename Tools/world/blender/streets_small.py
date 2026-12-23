"""streets_small.py - small street pieces built anew, and the clutter of back lanes (graphics loop round 2, P4; DECISIONS FR-323, FR-324).

Rebuilt with the same foot print and height: stone bollard (was a box), 止まれ sign, bicycle shelter, road-works barrier,
the plants on the shop rack; guard_pipe = the pedestrian railing along the mound (streets_world.build_wall).
New (kit pieces without a collider, placed by Tools/world/layout/fill_small.py): water bottles against cats, buckets and a broom, boxes waiting to be
collected, umbrella stand. Origin = foot print centre, front to Blender -Y, back against the wall at +Y.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import streets_fill as F  # noqa: E402
import streets_lib as S  # noqa: E402
from streets_fill import FillKit, beam, ft, lod, loft_auto, obox, sd  # noqa: E402
from streets_lib import MB  # noqa: E402
from mathutils import Vector  # noqa: E402

GREY, BLACK, GALV = "IW_Prop_SteelGrey", "IW_Prop_PlasticBlack", "IW_Steel_Galv"

def _box(cx, cy, cz, sx, sy, sz):
    return {"center": [cx, cy, cz], "size": [sx, sy, sz]}


# the rebuilt pieces keep the collider of the piece they replace (Unity axes; the places and the free width beside them stay as checked)
COLLIDERS = {"Prop_StoneBollard": _box(0.0, 0.4, 0.0, 0.22, 0.8, 0.22), "Prop_SignStop": _box(0.0, 1.1, -0.01, 0.2447, 2.2, 0.09),
             "Prop_RoadworksBarrier": _box(0.0, 0.595, 0.0, 1.8, 1.19, 0.55), "Prop_ShopRack": _box(0.0, 0.7, 0.0612, 1.19, 1.4, 0.5622)}
COLLIDERS.update({"Prop_BicycleShelter" + v: _box(0.0, 1.1, -0.05, w, 2.2, 1.96) for v, w in (("", 3.6), ("_B4", 3.6), ("_B5", 3.6), ("_B6", 4.2), ("_B7", 4.8))})
F.reg("IW_Small_Pet", (0.60, 0.68, 0.70), smooth=0.9)                          # clear bottle full of water: pale, all edge light
F.reg("IW_Small_Zinc", (0.56, 0.58, 0.58), smooth=0.5, metal=0.4)
F.reg("IW_Small_Bristle", (0.62, 0.50, 0.30), smooth=0.05)
F.reg("IW_Small_Foam", (0.86, 0.87, 0.86), smooth=0.2)


def frand(tag, k):
    """0-1, always the same for a name and a number."""
    h = 2166136261
    for ch in ("%s:%d" % (tag, k)).encode():
        h = ((h ^ ch) * 16777619) & 0xFFFFFFFF
    h ^= h >> 13
    h = (h * 0x5BD1E995) & 0xFFFFFFFF
    return ((h ^ (h >> 15)) % 10007) / 10007.0


def octagon(h, c, z, cx=0.0, cy=0.0):
    return [(cx + x, cy + y, z) for x, y in ((-h + c, -h), (h - c, -h), (h, -h + c), (h, h - c), (h - c, h), (-h + c, h), (-h, h - c), (-h, -h + c))]


# ------------------------------------------------------------------------------------------------ rebuilt pieces
def stone_bollard():
    """Granite post 0.22 x 0.22 x 0.8 m: worked edges, a sunk band with a reflecting strip, a flat pyramid on top."""
    m = MB()
    G = "IW_Prop_Granite"
    h = 0.11
    loft_auto(m, [octagon(h, 0.012, 0.0), octagon(h, 0.012, 0.545), octagon(h - 0.010, 0.012, 0.553), octagon(h - 0.010, 0.012, 0.602), octagon(h, 0.012, 0.61),
                  octagon(h, 0.012, 0.70), octagon(h - 0.014, 0.018, 0.722), octagon(0.018, 0.006, 0.80)], G, cap0=False, smooth=False)
    if lod() == 0:
        q = h - 0.0085
        for sx, sy in ((0, -1), (0, 1), (1, 0), (-1, 0)):
            a, b = Vector((sx * q, sy * q, 0)), Vector((-sy, sx, 0)) * (h - 0.035)
            ft(m, [a - b + Vector((0, 0, 0.562)), a + b + Vector((0, 0, 0.562)), a + b + Vector((0, 0, 0.593)), a - b + Vector((0, 0, 0.593))], "IW_Fill_BoardWhite", (sx, sy, 0))
    return m


def stop_sign():
    """止まれ (W§5): inverted triangle of 0.8 m at 2.45 m on a 2.95 m post: rolled rim, two rails and clamps at the back, post with a cap, a collar in the
    ground and a reflecting sleeve; the lower tip has been knocked a little."""
    m = MB()
    r, H, zc, side = 0.035, 2.95, 2.45, 0.8
    m.cyl((0, 0, 0), (0, 0, H), r, sd(10), GREY, cap1=False)
    m.lathe((0, 0, H), [(r + 0.004, -0.03), (r + 0.004, 0.0), (r * 0.7, 0.018), (0.001, 0.024)], sd(10), BLACK, cap_top=False)
    if lod() == 0:
        m.lathe((0, 0, 0), [(0.085, 0.0), (0.075, 0.03), (0.045, 0.04)], 10, "IW_Kerb_Concrete", cap_top=False)
        m.lathe((0, 0, 1.0), [(r + 0.003, 0.0), (r + 0.003, 0.34)], 10, "IW_Stripe_RW", cap_top=False)
    h = side * math.sqrt(3) / 2
    y = -r - 0.02
    top = zc + h / 3
    hv = math.sqrt(3) / 2
    vt, vb = 0.5 + hv / 2, 0.5 - hv / 2
    # the plate in three rows so the tip can bend back
    def P(u, t):                                                          # u -1..1 across, t 0 at the top edge, 1 at the tip
        w = side / 2 * (1 - t)
        return Vector((u * w, y + 0.035 * max(0.0, t - 0.62) ** 1.0 * 2.2, top - h * t))
    rows = (0.0, 0.62, 0.8, 1.0)
    for a, b in zip(rows[:-1], rows[1:]):
        q = [P(-1, b), P(1, b), P(1, a), P(-1, a)]
        uv = [(0.5 + u * 0.5 * (1 - t), vt + (vb - vt) * t) for u, t in ((-1, b), (1, b), (1, a), (-1, a))]
        if b == 1.0:
            q, uv = q[1:], uv[1:]
        ft(m, q, "IW_Sign_Stop", (0, -1, 0), uv)
        ft(m, [p + Vector((0, 0.004, 0)) for p in q], "IW_Sign_Back", (0, 1, 0))
    if lod() == 0:
        rim = [P(-1, 0), P(1, 0), P(1, 0.62), P(1, 0.8), P(0, 1), P(-1, 0.8), P(-1, 0.62), P(-1, 0)]
        m.tube([p + Vector((0, 0.004, 0)) for p in rim], 0.0065, 4, GREY)
        for zz, w in ((zc + 0.13, 0.5), (zc - 0.12, 0.26)):
            m.box((0, y + 0.014, zz), (w, 0.016, 0.03), GREY, bottom=True)
            m.box((0, 0.0, zz), (0.10, 0.088, 0.028), GREY, bottom=True)
            for sx in (-1, 1):
                m.cyl((sx * 0.043, 0.04, zz), (sx * 0.043, 0.056, zz), 0.007, 5, GALV)
    return m


def bicycle_shelter(bikes, bicycle):
    """サイクルポート: posts on plates at the back, curved arms, purlins, a corrugated roof of 1.9 m that falls to the street, gutter with a down pipe."""
    m = MB()
    n = max(bikes, 5)
    L = n * 0.6 + 0.6
    k = int(L // 2.2) + 2
    zr = lambda y: 2.02 + (y + 1.0) / 1.9 * 0.22  # noqa: E731
    for i in range(k):
        x = -L / 2 + 0.1 + i * (L - 0.2) / (k - 1)
        S.bev_box(m, (x, 0.85, 1.08), (0.075, 0.075, 2.16), GREY, bev=0.008)
        m.box((x, 0.85, 0.012), (0.18, 0.14, 0.024), GREY)
        beam(m, (x, 0.85, 1.72), (x, 0.36, 2.10), 0.04, 0.04, GREY)
        pts = [(x, 0.87, zr(0.87) - 0.07), (x, 0.0, zr(0.0) - 0.06), (x, -0.95, zr(-0.95) - 0.045)]
        for a, b in zip(pts[:-1], pts[1:]):
            beam(m, a, b, 0.05, 0.07, GREY)
    for y in (-0.55, 0.0, 0.55):
        m.box((0, y, zr(y) - 0.012), (L - 0.04, 0.04, 0.03), GREY, bottom=True)
    w = max(8, int(L / 0.13)) if lod() == 0 else 2                               # corrugation: a zigzag 20 mm deep
    for i in range(w):
        xa, xb = -L / 2 + L * i / w, -L / 2 + L * (i + 1) / w
        da, db = (0.02 if i % 2 else 0.0), (0.0 if i % 2 else 0.02)
        if lod():
            da = db = 0.01
        q = [(xa, -1.0, zr(-1.0) + 0.01 + da), (xb, -1.0, zr(-1.0) + 0.01 + db), (xb, 0.9, zr(0.9) + 0.01 + db), (xa, 0.9, zr(0.9) + 0.01 + da)]
        m.quad2(*q, "IW_Prop_Roof", two_sided=True)
    prof = [(-1.05, zr(-1) + 0.005), (-1.05, zr(-1) - 0.075), (-0.965, zr(-1) - 0.075), (-0.965, zr(-1) - 0.03)]
    for (ya, za), (yb, zb) in zip(prof[:-1], prof[1:]):                          # gutter
        m.quad2((-L / 2, ya, za), (L / 2, ya, za), (L / 2, yb, zb), (-L / 2, yb, zb), GREY, two_sided=True)
    m.box((0, 0.9, zr(0.9) - 0.01), (L, 0.03, 0.09), GREY, bottom=True)
    x = L / 2 - 0.1
    m.tube([(x, -1.0, zr(-1) - 0.07), (x, -0.9, zr(-1) - 0.17), (x, 0.70, 2.0), (x, 0.79, 1.9), (x, 0.79, 0.05)], 0.022, sd(8), BLACK)
    for i in range(bikes):
        bicycle(m, at=(-L / 2 + 0.6 + i * 0.6, 0.0), rot=math.pi, lite=True)
    return m


def lump(m, c, size, mat, tag, seg=8, rows=4, sag=0.35):
    """Filled sack: an ellipsoid with a flat belly and a few dents."""
    rings = []
    for i in range(rows + 1):
        t = math.pi * (0.06 + 0.88 * i / rows)
        z = -math.cos(t)
        rr = math.sin(t)
        rings.append([(c[0] + size[0] / 2 * rr * math.cos(2 * math.pi * j / seg) * (0.9 + 0.2 * frand(tag, i * 31 + j)),
                       c[1] + size[1] / 2 * rr * math.sin(2 * math.pi * j / seg) * (0.9 + 0.2 * frand(tag, i * 17 + j + 5)),
                       c[2] + size[2] * max(0.02, (z * 0.5 + 0.5) ** (1 - sag) - 0.04)) for j in range(seg)])
    loft_auto(m, rings, mat, cap0=False, cap1=True, smooth=True)


def roadworks_barrier(width=1.8):
    """Road-works barrier: two striped boards bolted to posts in rubber feet, a sand bag over each foot, an amber flasher clamped to the post."""
    m = MB()
    near = lod() == 0
    for i, x in enumerate((-width / 2 + 0.1, width / 2 - 0.1)):
        loft_auto(m, [[(x - a, -0.275 * b, z), (x + a, -0.275 * b, z), (x + a, 0.275 * b, z), (x - a, 0.275 * b, z)] for a, b, z in ((0.075, 1.0, 0.0), (0.07, 0.98, 0.05), (0.045, 0.9, 0.08))], BLACK,
                  cap0=False, smooth=False)
        S.bev_box(m, (x, 0.0, 0.52), (0.05, 0.05, 0.96), "IW_Prop_PlasticWhite", bev=0.006)
        if near:
            lump(m, (x + 0.01, 0.13, 0.07), (0.30, 0.24, 0.14), "IW_Fill_Rope", "bag%d" % i)
            for z in (0.86, 0.46):
                m.cyl((x, -0.046, z), (x, -0.052, z), 0.013, 6, GALV)
    for z in (0.86, 0.46):
        S.bev_box(m, (0.0, -0.035, z), (width, 0.02, 0.2), "IW_Stripe_YB", bev=0.004, bottom=True)
    x = -width / 2 + 0.1
    S.bev_box(m, (x, -0.02, 1.10), (0.15, 0.09, 0.17), BLACK, bev=0.012, bottom=True)
    m.box((x, 0.0, 1.0), (0.06, 0.06, 0.04), GALV, bottom=True)
    m.disc((x, -0.072, 1.1), (0, -1, 0), 0.062, 12, "IW_Roadworks_Lamp", depth=0.0)
    if near:
        m.lathe((x, -0.064, 1.1), [(0.072, 0.0), (0.072, 0.022), (0.063, 0.022), (0.062, 0.004)], 12, BLACK, axis=(0, -1, 0), cap_top=False)
    return m


def pots(m, c, tag):
    """Three small pots with narrow leaves (instead of the green ball on the shop rack)."""
    for i, (dx, dy, s) in enumerate(((0.0, 0.0, 1.0), (-0.15, 0.015, 0.75), (0.13, -0.02, 0.7))):
        p = Vector(c) + Vector((dx, dy, 0))
        m.lathe(tuple(p), [(0.045 * s, 0.0), (0.066 * s, 0.10 * s), (0.072 * s, 0.10 * s), (0.072 * s, 0.125 * s), (0.055 * s, 0.115 * s)], 8, "IW_Fill_Pot", cap_top=True)
        for k in range(9):
            a = 2 * math.pi * (k / 9 + 0.08 * frand(tag, i * 50 + k))
            ln, out = (0.20 + 0.12 * frand(tag, i * 50 + k + 20)) * s, (0.05 + 0.12 * frand(tag, i * 50 + k + 30)) * s
            d, w = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0)) * 0.013 * s
            b0, b1, b2 = p + Vector((0, 0, 0.11 * s)) + d * 0.02 * s, p + d * out * 0.5 + Vector((0, 0, 0.11 * s + ln * 0.75)), p + d * out * 1.35 + Vector((0, 0, 0.11 * s + ln * 0.86))
            m.quad2(b0 - w * 0.5, b0 + w * 0.5, b1 + w, b1 - w, "IW_Prop_Foliage", two_sided=True)
            for q in ([b1 - w, b1 + w, b2], [b2, b1 + w, b1 - w]):
                m.face(q, "IW_Prop_Foliage")


# ------------------------------------------------------------------------------------------------ the railing along the mound
def guard_pipe(m, md, frames, posts, h, mat):
    """横断防止柵: posts with caps in concrete sockets, two rails that pass through collars, joint sleeves, a reflector on every third post. One bay has been
    hit: its upper rail dips and stands out to the mound, the post beside it leans."""
    posts = list(posts)
    hit = len(posts) * 5 // 9
    lean = lambda i: {hit: 0.13, hit + 1: 0.05}.get(i, 0.0)  # noqa: E731
    top = lambda i, z: Vector((posts[i][0].x + posts[i][2].x * lean(i) * z / h, posts[i][0].y + posts[i][2].y * lean(i) * z / h, z - lean(i) * 0.25 * z / h))  # noqa: E731
    for i, (p, t, n) in enumerate(posts):
        a, b = Vector((p.x, p.y, -0.05)), top(i, h + 0.03)
        m.cyl(a, b, 0.038, 8, mat, cap1=False)
        ax = (b - a).normalized()
        m.lathe(b, [(0.043, -0.025), (0.043, 0.0), (0.03, 0.016), (0.001, 0.022)], 8, mat, axis=tuple(ax), cap_top=False)
        md.lathe((p.x, p.y, -0.03), [(0.10, 0.0), (0.095, 0.045), (0.045, 0.06)], 8, "IW_Kerb_Concrete", cap_top=False)
        for z in (0.42, h - 0.06):
            c = top(i, z)
            s = Vector((t.x, t.y, 0))
            md.cyl(c - s * 0.055, c + s * 0.055, 0.034, 8, mat, cap0=True)
        if i % 3 == 1:
            c = top(i, h - 0.17)
            for sg in (-1, 1):
                nn = Vector((n.x, n.y, 0)) * sg
                md.cyl(c + nn * 0.036, c + nn * 0.047, 0.027, 8, "IW_Prop_Orange")
    for i in range(len(posts) - 1):
        for z in (0.42, h - 0.06):
            a, b = top(i, z), top(i + 1, z)
            if i == hit and z > 0.5:
                n = posts[i][2]
                k = [a + (b - a) * u + Vector((n.x * o, n.y * o, -d)) for u, o, d in ((0, 0, 0), (0.22, 0.02, 0.015), (0.42, 0.10, 0.10), (0.55, 0.12, 0.13), (0.7, 0.05, 0.055), (1, 0, 0))]
                m.tube(k, 0.025, 8, mat)
            else:
                m.cyl(a, b, 0.025, 8, mat, cap1=False)
            if i % 2 == 0:
                c, s = (a + b) / 2, (b - a).normalized()
                if i != hit:
                    md.cyl(c - s * 0.09, c + s * 0.09, 0.0285, 8, mat, cap0=True)


# ------------------------------------------------------------------------------------------------ clutter
def cat_bottles(k=0):
    """猫よけ: two-litre bottles full of water in a row along a wall."""
    m = MB()
    lay = (((-0.31, 0.02, 0), (-0.17, 0.0, 0), (-0.05, 0.03, 0), (0.09, 0.01, 0), (0.28, 0.02, 0)), ((-0.20, 0.02, 0), (-0.07, 0.0, 0), (0.12, 0.0, 1)))[k]
    for i, (x, y, down) in enumerate(lay):
        a = frand("pet%d" % k, i) * 1.5
        prof = ((0.0, 0.040), (0.012, 0.046), (0.075, 0.046), (0.09, 0.042), (0.105, 0.046), (0.20, 0.046), (0.255, 0.018), (0.285, 0.015)) if lod() == 0 else ((0.0, 0.044), (0.2, 0.044), (0.285, 0.015))
        n = 8 if lod() == 0 else 4
        def T(p):                                                            # noqa: E306
            if not down:
                return (x + p[0], y + p[1], p[2])
            return (x - 0.14 + p[2], y + p[1] + 0.05 * p[2], 0.046 + p[0])
        rings = [[T((rr * math.cos(a + 2 * math.pi * j / n) * (1.08 if j % 2 else 1), rr * math.sin(a + 2 * math.pi * j / n) * (1.08 if j % 2 else 1), z)) for j in range(n)] for z, rr in prof]
        loft_auto(m, rings, "IW_Small_Pet", cap0=down, cap1=False, smooth=True)
        cap = [[T((rr * math.cos(2 * math.pi * j / 6), rr * math.sin(2 * math.pi * j / 6), z)) for j in range(6)] for z, rr in ((0.283, 0.0165), (0.302, 0.0165))]
        loft_auto(m, cap, "IW_Fill_BoardWhite", cap0=False, smooth=False)
        if not down and lod() == 0:
            F.ring_shadow(m, 0.04, 0.10, 6, cx=x, cy=y)
    return m


def bucket_corner():
    """Behind a shop: blue bucket with a floor cloth, zinc watering can, broom and dust pan against the wall (+Y)."""
    m = MB()
    n = 14 if lod() == 0 else 7
    B = "IW_Fill_BinBlue"
    c = (-0.27, -0.02, 0.0)
    m.lathe(c, [(0.10, 0.0), (0.135, 0.24), (0.148, 0.245), (0.148, 0.262), (0.132, 0.262), (0.10, 0.03)], n, B, cap_top=True)
    if lod() == 0:
        m.tube([(c[0] + 0.143 * math.cos(t), c[1] - 0.05 - 0.10 * math.sin(t), 0.25 - 0.10 * math.sin(t)) for t in [math.pi * i / 8 for i in range(9)]], 0.0035, 4, GALV)
        F.sheet(m, lambda u, v: (c[0] - 0.07 + 0.13 * u + 0.01 * math.sin(9 * v), c[1] - 0.10 - 0.055 * abs(v - 0.45) * 2 * (v < 0.45) - 0.0 * v, 0.268 - 0.16 * max(0.0, 0.45 - v) * 2.1 + 0.006 * math.sin(11 * u + 5 * v)) if v < 0.45
                else (c[0] - 0.07 + 0.13 * u, c[1] - 0.10 + 0.12 * (v - 0.45), 0.268 - 0.12 * (v - 0.45)), 4, 6, "IW_Fill_TowelWhite", want=(0, -1, 0.4))
    # watering can
    w = (0.05, -0.06, 0.0)
    Z = "IW_Small_Zinc"
    m.lathe(w, [(0.095, 0.0), (0.10, 0.02), (0.092, 0.20), (0.075, 0.235), (0.05, 0.238)], n, Z, cap_top=False)
    m.tube([(w[0] + 0.085, w[1] - 0.02, 0.06), (w[0] + 0.20, w[1] - 0.05, 0.20), (w[0] + 0.27, w[1] - 0.07, 0.29)], 0.013, sd(8), Z)
    m.cyl((w[0] + 0.262, w[1] - 0.068, 0.282), (w[0] + 0.30, w[1] - 0.077, 0.315), 0.016, sd(10), Z, r1=0.038)
    if lod() == 0:
        m.tube([(w[0] - 0.085, w[1] + 0.01, 0.07), (w[0] - 0.17, w[1] + 0.03, 0.14), (w[0] - 0.14, w[1] + 0.02, 0.27), (w[0] - 0.02, w[1], 0.31), (w[0] + 0.05, w[1] - 0.01, 0.23)], 0.008, 5, Z)
    # broom upside down is for the shop floor; the yard broom stands on its bristles against the wall
    a, b = Vector((0.36, -0.01, 0.17)), Vector((0.31, 0.155, 1.22))
    m.cyl(a, b, 0.011, sd(8), "IW_Fill_WoodGrey")
    ring = lambda q, z, hx, hy: [(q.x + sx * hx, q.y + sy * hy, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]  # noqa: E731
    loft_auto(m, [ring(Vector((0.385, -0.05, 0)), 0.004, 0.125, 0.034), ring(Vector((0.365, -0.02, 0)), 0.14, 0.05, 0.022), ring(a, 0.20, 0.014, 0.014)], "IW_Small_Bristle", cap0=False, cap1=False, smooth=False)
    if lod() == 0:
        m.tube([(0.31, -0.02, 0.155), (0.42, -0.02, 0.155)], 0.004, 4, "IW_Fill_BarrelGreen")
    return m


def box_stack():
    """Behind a kitchen: foam boxes from the fish market, flattened cartons tied with string, a folded tarp."""
    m = MB()
    FO = "IW_Small_Foam"
    z = 0.0
    for i, (w, d, h, dx, rot, lid) in enumerate(((0.56, 0.34, 0.20, -0.22, 0.03, 1), (0.52, 0.32, 0.17, -0.20, -0.06, 1), (0.40, 0.28, 0.15, -0.26, 0.10, 0))):
        X = Vector((math.cos(rot), math.sin(rot), 0))
        Y = Vector((-X.y, X.x, 0))
        obox(m, (dx, 0.0, z + h / 2), X, Y, (w, d, h - 0.004), FO, bev=0.012 if lod() == 0 else 0.0, bottom=False)
        if lid:
            obox(m, (dx, 0.0, z + h - 0.016), X, Y, (w + 0.018, d + 0.018, 0.034), FO, bev=0.008 if lod() == 0 else 0.0)
        z += h + 0.002
    C = "IW_Fill_Cardboard"
    for i in range(7 if lod() == 0 else 2):                                       # cartons leaning on the wall
        y0, t = 0.02 + 0.018 * i, 0.012
        if lod():
            y0, t = 0.03 + 0.06 * i, 0.06
        hx, H = 0.21 + 0.03 * frand("ctn", i), 0.50 + 0.10 * frand("ctn", i + 9)
        x = 0.33 + 0.03 * (frand("ctn", i + 20) - 0.5)
        loft_auto(m, [[(x - hx, y0, 0.0), (x + hx, y0, 0.0), (x + hx, y0 + t, 0.0), (x - hx, y0 + t, 0.0)],
                      [(x - hx, y0 + 0.07, H), (x + hx, y0 + 0.07, H), (x + hx, y0 + t + 0.07, H), (x - hx, y0 + t + 0.07, H)]], C, cap0=False, smooth=False)
    if lod() == 0:
        for zz in (0.2, 0.36):
            m.tube([(0.10, 0.02 + zz * 0.12, zz), (0.10, 0.008 + zz * 0.12, zz), (0.56, 0.008 + zz * 0.12, zz), (0.56, 0.02 + zz * 0.12, zz)], 0.003, 3, "IW_Fill_BoardWhite")
    F.contact_shadow(m, -0.48, 0.55, -0.16, 0.15, reach=0.10)
    return m


def umbrella(m, a, b, mat, k):
    """Furled umbrella from the tip a to the crook at b."""
    a, b = Vector(a), Vector(b)
    ax = (b - a).normalized()
    L = (b - a).length
    m.lathe(a, [(0.003, 0.0), (0.004, 0.05), (0.020, 0.09), (0.030, L * 0.42), (0.026, L * 0.66), (0.010, L * 0.74), (0.005, L * 0.76)], 7 if lod() == 0 else 4, mat, axis=tuple(ax), cap_top=False)
    side = Vector((math.cos(k * 1.7), math.sin(k * 1.7), 0))
    c = a + ax * L * 0.99
    m.tube([a + ax * L * 0.74, c, c + ax * 0.045 + side * 0.012, c + ax * 0.06 + side * 0.045, c + ax * 0.035 + side * 0.075, c - ax * 0.0 + side * 0.08], 0.0065, 5 if lod() == 0 else 3, BLACK)


def umbrella_stand():
    """傘立て at a door: steel rack with drip tray and four forgotten umbrellas."""
    m = MB()
    hx, hy, H = 0.23, 0.12, 0.50
    D = "IW_Prop_SteelDark"
    for x in (-hx, hx):
        for y in (-hy, hy):
            m.cyl((x, y, 0), (x, y, H), 0.010, sd(6), D)
    for z in (0.05, H - 0.01):
        m.tube([(-hx, -hy, z), (hx, -hy, z), (hx, hy, z), (-hx, hy, z), (-hx, -hy, z)], 0.008, 4, D)
    for x in (-hx / 3, hx / 3):
        m.tube([(x, -hy, H - 0.01), (x, hy, H - 0.01)], 0.006, 4, D)
    S.bev_box(m, (0, 0, 0.022), (2 * hx - 0.02, 2 * hy - 0.02, 0.03), BLACK, bev=0.004)
    for k, (x, y, dx, dy, L, mat) in enumerate(((-0.16, 0.03, -0.05, 0.05, 0.84, "IW_Small_Pet"), (-0.02, -0.03, 0.05, 0.03, 0.86, "IW_Small_Pet"),
                                                 (0.14, 0.02, 0.04, -0.06, 0.90, BLACK), (0.05, 0.06, -0.09, 0.03, 0.80, "IW_Fill_BinBlue"))):
        umbrella(m, (x, y, 0.04), (x + dx, y + dy, 0.04 + L), mat, k)
    F.contact_shadow(m, -hx, hx, -hy, hy, reach=0.10)
    return m


class NoCollider(FillKit):
    """Things one can walk through a corner of: no box."""
    collider = None
    no_collider = True


def kit_defs():
    return {
        "Prop_StoneBollard": lambda: FillKit(stone_bollard),
        "Prop_SignStop": lambda: FillKit(stop_sign),
        "Prop_RoadworksBarrier": lambda: FillKit(roadworks_barrier),
        "Prop_CatBottles": lambda: NoCollider(lambda: cat_bottles(0)),
        "Prop_CatBottles_B": lambda: NoCollider(lambda: cat_bottles(1)),
        "Prop_BucketCorner": lambda: NoCollider(bucket_corner),
        "Prop_BoxStack": lambda: NoCollider(box_stack),
        "Prop_UmbrellaStand": lambda: NoCollider(umbrella_stand),
    }
