"""roof_edge.py - what a walker sees of a roof from below: fascia, soffit, rafters, barge boards, gutters with their brackets, hoppers and downpipes, flashing on walls.
Used by roofs.py. A roof plane is a roof_cover.Slope: u along the eave, w up the slope in the plan, h off the plane; the eave line is w = 0, the wall line w = over.
Contracts: Design/AssetQuality/buildings/MODULES.md. Numbers with [n.m]: research/F2_F3_walls_roofs.md."""
import math

from .core import M, T, Z, add, cross, dot, fbox, mul, norm, obox, pipe4, sub
from .roof_cover import Slope, cross_u  # noqa: F401  (Slope: the type the functions here work on)

M("IW_Bldg_Fascia", (0.86, 0.85, 0.82), None, None, 0.3, finish="wood_paint", note="painted fascia / barge boards (hana-kakushi, hafu)")
M("IW_Bldg_FasciaBrown", (0.36, 0.29, 0.23), None, None, 0.3, finish="wood_paint")
M("IW_Bldg_FasciaBlack", (0.13, 0.13, 0.135), None, None, 0.35, finish="steel_paint", note="fascia and barge boards of houses after 2005")
M("IW_Bldg_RafterWood", (0.33, 0.265, 0.21), None, None, 0.08, finish="wood", note="rafters, purlin ends, brackets of old eaves")
M("IW_Bldg_Soffit", (0.78, 0.78, 0.76), None, None, 0.1, finish="render", note="plain board seen from below (porches, sheds)")
M("IW_Bldg_PipeIvory", (0.86, 0.83, 0.74), None, None, 0.3, finish="plastic", note="gutters / downpipes / AC pipe ducts, ivory")
M("IW_Bldg_PipeBrown", (0.36, 0.29, 0.23), None, None, 0.3, finish="plastic", note="gutters / downpipes, brown")
M("IW_Bldg_PipeBlack", (0.12, 0.12, 0.125), None, None, 0.35, finish="plastic", note="gutters / downpipes after 2000")
M("IW_Bldg_PipeWhite", (0.88, 0.88, 0.86), None, None, 0.35, finish="plastic")
_E = dict(albedo=T("Eaves"), normal=T("Eaves", "Normal"), smooth=0.12)
M("IW_Bldg_SoffitWhite", (0.88, 0.87, 0.84), note="eave soffit in painted boards with joints and air holes (軒天)", **_E)
M("IW_Bldg_SoffitCream", (0.80, 0.74, 0.62), **_E)
M("IW_Bldg_SoffitWood", (0.62, 0.50, 0.40), note="open eaves: roof boards seen from below (野地板)", **_E)

BANDS = {"holes": 0, "boards": 1, "wood": 2, "narrow": 3}       # the four strips of the picture, 0.91 m deep each, 3.64 m long


def suv(band, u, d):
    """uv in the picture of the soffits: u metres along the eave, d metres from the wall (0 to 0.91)."""
    return (u / 3.64, 1.0 - (BANDS[band] + 0.01 + 0.98 * min(0.91, max(0.0, d)) / 0.91) / 4.0)


def edge_u(run, w):
    """[u0, u1] of an eave run at depth w: run = (ua, ub, ma, mb): each end moves in by m times w (1 = hip corner, -1 = inner corner, 0 = straight)."""
    ua, ub, ma, mb_ = run[:4]
    return ua + ma * w, ub - mb_ * w


def level_quad(mb, S, run, w0, w1, z, up, mat, uv=None):
    """Level strip under the eave between the depths w0 and w1 at height z, mitred at the ends of the run."""
    a0, b0 = edge_u(run, w0); a1, b1 = edge_u(run, w1)
    pts = [(a0, w0), (b0, w0), (b1, w1), (a1, w1)]
    q = [S.P(u, w) for u, w in pts]
    mb.poly_n([(p[0], p[1], z) for p in q], (0, 0, 1 if up else -1), mat, [uv(u, w) for u, w in pts] if uv else None)


def slope_quad(mb, S, run, w0, w1, h, mat, uv=None):
    """The same strip in the plane of the roof, h off it, seen from below."""
    a0, b0 = edge_u(run, w0); a1, b1 = edge_u(run, w1)
    pts = [(a0, w0), (b0, w0), (b1, w1), (a1, w1)]
    mb.poly_n([S.P(u, w, h) for u, w in pts], mul(S.n, -1), mat, [uv(u, w) for u, w in pts] if uv else None)


def upright_quad(mb, S, u0, u1, w, z0, z1, sign, mat, uv=None):
    """Upright face along the eave at depth w, sign = -1: looks out, 1: looks to the wall."""
    a, b = S.P(u0, w), S.P(u1, w)
    mb.poly_n([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], (S.g[0] * sign, S.g[1] * sign, 0.0), mat, uv)


def plane_z(S, w, h=0.0):
    return S.P(0.0, w, h)[2]


def board_in(look, over):
    """How far the cover stands out before the board behind the gutter."""
    return 0.012 if over < 0.12 else {"jtile": 0.050, "ftile": 0.045}.get(look.style, 0.028)


def eave_box(mb, det, S, run, over, look, verge=(0.0, 0.0)):
    """Everything under one eave: the board behind the tile edge (鼻隠し), the soffit back to the wall or the bare boards with their rafters. run: see edge_u.
    verge = how far the roof runs past the gable wall at each end. Returns the height of the lower edge of the fascia."""
    ze = S.o[2]
    wf = board_in(look, over)
    wood, soff = "IW_Bldg_RafterWood", look.soffit
    kind = look.eave if over >= 0.16 else "slope"
    t = 0.022
    if kind == "plate":                                                         # folded plate on steel: nothing under it but a filler above the wall
        return ze
    slope_quad(mb, S, run, -0.002 if look.style in ("jtile", "ftile") else 0.0, wf, -0.012, wood)          # under the edge of the cover
    if kind == "box":
        zs = ze - look.fascia_h
        a, b = edge_u(run, wf); upright_quad(mb, S, a, b, wf, zs, plane_z(S, wf, -0.010), -1, look.fascia)
        level_quad(mb, S, run, wf, wf + t, zs, False, look.fascia)
        a, b = edge_u(run, wf + t); upright_quad(mb, S, a, b, wf + t, zs, zs + 0.014, 1, look.fascia)       # the soffit lies 14 mm higher: a line of shadow
        level_quad(mb, S, run, wf + t, over, zs + 0.014, False, soff, lambda u, w: suv(look.band, u, over - w))
        for k, sg in ((0, -1), (1, 1)):                                         # the box of a half hip ends on the wall: closed along the mitre
            if run[4 + k] == "crown":
                m = run[2 + k]
                p, q = S.P(run[k] - sg * m * (wf + t), wf + t), S.P(run[k] - sg * m * over, over)
                p1, q1 = S.P(run[k] - sg * m * (wf + t), wf + t, -0.02), S.P(run[k] - sg * m * over, over, -0.02)
                f = [(p[0], p[1], zs), (q[0], q[1], zs), (q[0], q[1], q1[2]), (p[0], p[1], p1[2])]
                mb.poly_n(f, add(mul(S.e3, sg), mul((S.g[0], S.g[1], 0.0), m)), look.barge)
        for k, sg in ((0, 1), (1, -1)):                                         # the box closed towards the gable
            if verge[k] > 0.02 and run[2 + k] == 0:
                u = run[k] + sg * 0.032                                         # (behind the barge board)
                upright_quad(mb, S, min(u, run[k] + sg * verge[k]), max(u, run[k] + sg * verge[k]), over, zs + 0.014, plane_z(S, over, -0.03), 1, soff,
                             [suv("boards", 0, 0.1), suv("boards", verge[k], 0.1), suv("boards", verge[k], 0.4), suv("boards", 0, 0.4)])
        return zs
    fh = look.fascia_h if kind == "slope" else min(look.fascia_h, 0.125)
    zf = plane_z(S, wf, -0.010)
    bare = kind == "open" and look.bare
    if not bare:
        a, b = edge_u(run, wf); upright_quad(mb, S, a, b, wf, zf - fh, zf, -1, look.fascia)
        level_quad(mb, S, run, wf, wf + t, zf - fh, False, look.fascia)
        a, b = edge_u(run, wf + t); upright_quad(mb, S, a, b, wf + t, zf - fh, plane_z(S, wf + t, -0.012), 1, look.fascia)
    if kind == "slope":
        slope_quad(mb, S, run, wf + t, over, -0.030, soff, lambda u, w: suv(look.band, u, over - w))
        return zf - fh
    slope_quad(mb, S, run, wf, over, -0.012, "IW_Bldg_SoffitWood", lambda u, w: suv("wood", u, over - w))
    # rafters 垂木 40 x 60, square to the eave, cut where they meet the hip
    ua, ub = run[0], run[1]
    n = max(1, int(round((ub - ua) / look.rafter)))
    for i in range(n + 1):
        u = ua + 0.03 + (ub - ua - 0.06) * i / n
        w1 = over + 0.02
        for m, d in ((run[2], u - ua), (run[3], ub - u)):
            if m > 0:
                w1 = min(w1, (d - 0.02) / m)
        w0 = wf + t if not bare else 0.035
        if w1 - w0 < 0.08:
            continue
        for sg in (-1, 1):
            q = [S.P(u + sg * 0.02, w0, -0.012), S.P(u + sg * 0.02, w1, -0.012), S.P(u + sg * 0.02, w1, -0.075), S.P(u + sg * 0.02, w0, -0.075)]
            det.poly_n(q, mul(S.e3, sg), wood)
        det.poly_n([S.P(u - 0.02, w0, -0.075), S.P(u + 0.02, w0, -0.075), S.P(u + 0.02, w1, -0.075), S.P(u - 0.02, w1, -0.075)], mul(S.n, -1), wood)
        if bare:
            det.poly_n([S.P(u - 0.02, w0, -0.075), S.P(u + 0.02, w0, -0.075), S.P(u + 0.02, w0, -0.012), S.P(u - 0.02, w0, -0.012)], mul(S.s, -1), wood)
    return zf - (0.075 if bare else fh)


def hip_rafter(det, S, u, m, over):
    """The heavy rafter (隅木) under a hip corner of an open eave: along the mitre from the corner u at the eave to the wall."""
    a, b = S.P(u + m * 0.05, 0.05), S.P(u + m * (over + 0.02), over + 0.02)
    d = (b[0] - a[0], b[1] - a[1], S.tan * (over - 0.03))
    s = norm(cross(d, Z))
    obox(det, add(add(a, mul(s, -0.045)), (0, 0, -0.13)), d, mul(s, 0.09), (0, 0, 0.115), "IW_Bldg_RafterWood", skip=[Z])


# ------------------------------------------------------------------------------------------------ verge
def barge(mb, det, S, u, side, w0, w1, look, gap, over, boxed, purlins=(), lean=0.0):
    """Verge of a gable: barge board (破風板) under the edge of the cover, the soffit between it and the gable wall (gap wide), the ends of the purlins on old roofs.
    side = +1: right end of the eave. boxed: the board closes the side of the eave box. lean: under a half hip the soffit goes on so much higher along the wall."""
    th, bh = 0.028, look.barge_h
    out = mul(S.e3, side)
    uo, ui = u - side * 0.004, u - side * (0.004 + th)                          # its outer and inner face
    top, low = -0.004, -bh
    wa = w0 + (0.0 if w0 > 0.01 else 0.012 if over >= 0.12 else 0.006)             # (just before the board of the eave)

    def Q(uu, w, h):                                                            # board edges are cut plumb: h is measured upright
        p = S.P(uu, w); return (p[0], p[1], p[2] + h * S.k)
    mb.poly_n([Q(uo, wa, low), Q(uo, w1, low), Q(uo, w1, top), Q(uo, wa, top)], out, look.barge)
    mb.poly_n([Q(uo, wa, low), Q(uo, w1, low), Q(ui, w1, low), Q(ui, wa, low)], mul(S.n, -1), look.barge)
    mb.poly_n([Q(ui, wa, low), Q(ui, w1, low), Q(ui, w1, top), Q(ui, wa, top)], mul(out, -1), look.barge)
    mb.poly_n([Q(uo, wa, low), Q(uo, wa, top), Q(ui, wa, top), Q(ui, wa, low)], (-S.g[0], -S.g[1], 0.0), look.barge)
    if boxed is not None and w0 < 0.01:                                         # end plate of the eave box: from the fascia back to the wall line
        z = boxed
        pts = [Q(uo, wa, 0.0), Q(uo, over, 0.0)]
        zb = [Q(uo, wa, low)[2], Q(uo, over, low)[2]]
        for (a, b, za, zb_) in ((pts[0], pts[1], zb[0], zb[1]),):
            if zb_ > z + 0.005:
                t = min(1.0, max(0.0, (z - za) / (zb_ - za))) if za < z else 0.0
                c = add(a, mul(sub(b, a), t))
                f = [(c[0], c[1], z), (b[0], b[1], z), (b[0], b[1], zb_)] + ([(a[0], a[1], za)] if t == 0.0 else [])
                mb.poly_n(f, out, look.barge)
                back = [add(p, mul(out, -th)) for p in f]
                mb.poly_n(back, mul(out, -1), look.barge)
                mb.poly_n([f[0], f[1], back[1], back[0]], (0, 0, -1), look.barge)
                mb.poly_n([f[1], f[2], back[2], back[1]], (S.g[0], S.g[1], 0.0), look.barge)
    if gap > 0.04:
        w_ = max(w0, 0.03) if not ((boxed is not None or look.eave == "slope" or 0.0 < over < 0.16) and w0 < 0.01) else over        # (the soffit of the eave reaches as far as the barge board)
        uw_ = u - side * gap
        mb.poly_n([S.P(ui, w_, -0.030), S.P(ui, w1, -0.030), S.P(uw_, w1 + lean, -0.030), S.P(uw_, w_, -0.030)], mul(S.n, -1), "IW_Bldg_SoffitWood" if look.eave == "open" else look.soffit,
                  [suv("wood" if look.eave == "open" else "boards", w * S.k, abs(uu - uw_)) for uu, w in ((ui, w_), (ui, w1), (uw_, w1 + lean), (uw_, w_))])
        for w, big in purlins:                                                  # 母屋 / 桁: beam ends that carry the overhang
            if w < w0 + 0.05 or w > w1 + 0.01:
                continue
            c = S.P(uw_, w, -0.030); h, b = (0.15, 0.06) if big else (0.105, 0.05)
            o = (c[0] - S.g[0] * b, c[1] - S.g[1] * b, c[2] - h - b * S.tan)
            obox(det, o, mul(out, gap - th - 0.004 if look.style != "metal" else gap - th - 0.004), (S.g[0] * 2 * b, S.g[1] * 2 * b, 0.0), (0, 0, h), look.timber, skip=[Z, mul(out, -1)])


def verge_trim(mb, S, u, side, w0, w1, mat, h=0.050, top=0.045, rise=0.030):
    """Folded metal along the verge of slate and sheet metal roofs (ケラバ水切り). rise = how high it stands over the plane: over the folds of a high sheet."""
    out = mul(S.e3, side)
    uo, ui = u + side * 0.010, u - side * top
    w0 = w0 - 0.007                                                             # its end stands before the drip edge and the seams: not in one plane with them
    mb.poly_n([S.P(uo, w0, -h), S.P(uo, w1, -h), S.P(uo, w1, rise), S.P(uo, w0, rise)], out, mat)
    mb.poly_n([S.P(uo, w0, rise), S.P(uo, w1, rise), S.P(ui, w1, rise - 0.008), S.P(ui, w0, rise - 0.008)], S.n, mat)
    mb.poly_n([S.P(ui, w0, 0.0), S.P(ui, w1, 0.0), S.P(ui, w1, rise - 0.008), S.P(ui, w0, rise - 0.008)], mul(out, -1), mat)
    mb.poly_n([S.P(uo, w0, -h), S.P(uo, w1, -h), S.P(u - side * 0.004, w1, -h), S.P(u - side * 0.004, w0, -h)], mul(S.n, -1), mat)
    mb.poly_n([S.P(uo, w0, -h), S.P(uo, w0, rise), S.P(ui, w0, rise - 0.008), S.P(ui, w0, 0.0), S.P(u - side * 0.004, w0, -h)], mul(S.s, -1), mat)


def drip_edge(mb, S, run, mat, h=0.028):
    """Metal drip at the eave of slate and sheet metal roofs (軒先水切り)."""
    ua, ub = run[0], run[1]
    mb.poly_n([S.P(ua, -0.004, -h), S.P(ub, -0.004, -h), S.P(ub, -0.004, 0.013), S.P(ua, -0.004, 0.013)], (-S.g[0], -S.g[1], 0.0), mat)
    mb.poly_n([S.P(ua, -0.004, -h), S.P(ub, -0.004, -h), S.P(ub, 0.030, -h + 0.006), S.P(ua, 0.030, -h + 0.006)], mul(S.n, -1), mat)
    mb.poly_n([S.P(ua, -0.004, 0.013), S.P(ub, -0.004, 0.013), S.P(ub, 0.05, 0.0135), S.P(ua, 0.05, 0.0135)], S.n, mat)


# ------------------------------------------------------------------------------------------------ rainwater
def gutter(det, S, run, ends, look, r, top=None, drops=(), over=1.0):
    """Gutter along an eave run: half round 105 (or square 110 x 90), front lip well before the roof edge, brackets every 0.6 m, sleeves every 3.6 m, end caps; one in five
    old ones hangs out of true. ends = kinds of the two ends ("hip", "valley" run through the corner, "verge" and "wall" are closed). [3.5]"""
    ze = S.o[2]; square = look.gutter == "square"
    R = 0.0525 if not square else 0.055
    wf = board_in(look, over) if look.eave != "plate" else 0.012                 # it hangs on the board, the cover reaches over its back half and stays in sight from the street
    wg = wf - R - 0.006                                                         # its middle, before the eave line
    zt = (ze - {"jtile": 0.058, "ftile": 0.050}.get(look.style, 0.042)) if top is None else top
    a, b = edge_u(run, wg)
    for k, e in enumerate(ends):
        d = {"verge": 0.012, "wall": -0.015}.get(e, 0.0)
        if k:
            b += d
        else:
            a -= d
    m = pipe = look.pipe
    sag = 0.0
    if look.age > 0.55 and r.random() < 0.30:
        sag = r.uniform(0.012, 0.030)
    f0, f1 = r.uniform(-1, 1) * 0.004 * look.age, r.uniform(-1, 1) * 0.004 * look.age
    at = a + (b - a) * r.uniform(0.35, 0.65)

    def dz(u):
        t = (u - a) / max(0.1, b - a)
        return f0 + (f1 - f0) * t - sag * max(0.0, 1 - abs(u - at) / 1.3) ** 1.5

    def P(u, x, z):                                                             # x out from the middle of the gutter, z from its upper edge
        p = S.P(u, wg - x); return (p[0], p[1], zt + z + dz(u))
    if square:
        sec = [(-R, 0.0), (-R, -0.080), (R - 0.014, -0.088), (R, -0.012), (R, 0.0)]
        inn = [(-R + 0.004, 0.0), (-R + 0.004, -0.075), (R - 0.018, -0.083), (R - 0.005, -0.012), (R - 0.005, 0.0)]
    else:
        n = 8
        sec = [(-R * math.cos(math.pi * i / n), -R * math.sin(math.pi * i / n)) for i in range(n + 1)]
        inn = [((R - 0.004) * -math.cos(math.pi * i / 5), -(R - 0.004) * math.sin(math.pi * i / 5)) for i in range(6)]
    if zt > 3.2:                                                                # its inside is out of sight from the street: one plane a little under the rim
        inn = [(inn[0][0], 0.0), (-0.036, -0.030), (0.036, -0.030), (inn[-1][0], 0.0)]              # (inside the shell, also at its corners)
    stops = [a, b] if not sag else sorted({a, b} | {min(b, max(a, at + k * 0.433)) for k in range(-3, 4)})
    out3 = (-S.g[0], -S.g[1], 0.0)
    for s0, s1 in zip(stops[:-1], stops[1:]):
        if s1 - s0 < 0.02:
            continue
        for (x0, z0), (x1, z1) in zip(sec[:-1], sec[1:]):
            nn = norm(add(mul(out3, (x0 + x1) / 2), (0, 0, (z0 + z1) / 2 + (0.02 if square else 0.0))))
            det.poly_n([P(s0, x0, z0), P(s1, x0, z0), P(s1, x1, z1), P(s0, x1, z1)], nn, m)
        for (x0, z0), (x1, z1) in zip(inn[:-1], inn[1:]):
            nn = norm(add(mul(out3, -(x0 + x1) / 2), (0, 0, -(z0 + z1) / 2 + 0.001)))
            det.poly_n([P(s0, x0, z0), P(s1, x0, z0), P(s1, x1, z1), P(s0, x1, z1)], nn, m)
        for x0, x1 in ((sec[0][0], inn[0][0]), (inn[-1][0], sec[-1][0] + (0.005 if not square else 0.0))):          # its two lips; the front one is rolled
            det.poly_n([P(s0, x0, 0.0), P(s1, x0, 0.0), P(s1, x1, 0.0), P(s0, x1, 0.0)], Z, m)
        if not square:
            q = [(R + 0.005, 0.0), (R + 0.005, -0.010), (R - 0.002, -0.014)]
            for (x0, z0), (x1, z1), nn in ((q[0], q[1], out3), (q[1], q[2], norm(add(out3, (0, 0, -1))))):
                det.poly_n([P(s0, x0, z0), P(s1, x0, z0), P(s1, x1, z1), P(s0, x1, z1)], nn, m)
    for u, e, sg in ((a, ends[0], -1), (b, ends[1], 1)):                        # end caps
        if e in ("verge", "wall", "open"):
            for d, nn in ((0.0, sg), (-0.003 * sg, -sg)):
                det.poly_n([P(u + d, x, z) for x, z in sec], mul(S.e3, nn), m)
    L = b - a
    k = 1
    big = [(x * 1.07, z * 1.07 - 0.0005) for x, z in sec]
    while k * 3.6 < L - 0.5:                                                    # sleeves
        u = a + k * 3.6 - 0.9 * (r.random() < 0.5)
        for (x0, z0), (x1, z1) in zip(big[:-1], big[1:]):
            nn = norm(add(mul(out3, (x0 + x1) / 2), (0, 0, (z0 + z1) / 2)))
            det.poly_n([P(u, x0, z0), P(u + 0.07, x0, z0), P(u + 0.07, x1, z1), P(u, x1, z1)], nn, m)
        for uu, sg in ((u, -1), (u + 0.07, 1)) if zt < 2.6 else ():             # P12: a step of 4 mm: under a pixel where it hangs higher
            for (p, q, p2, q2) in zip(sec[:-1], sec[1:], big[:-1], big[1:]):
                det.poly_n([P(uu, *p), P(uu, *q), P(uu, *q2), P(uu, *p2)], mul(S.e3, sg), m)
        k += 1
    nb = max(1, int(math.ceil(L / 0.6)))
    if not square:                                                              # brackets: a strap from the fascia under the gutter to the front lip
        for i in range(nb + 1):
            u = a + 0.08 + (L - 0.16) * i / nb
            w = 0.009
            pts = [(-R - 0.012, 0.030), (-R - 0.004, 0.004)] + [(x * 1.115, z * 1.115) for x, z in sec[2::2]] + [(R + 0.008, 0.006)]
            for (x0, z0), (x1, z1) in zip(pts[:-1], pts[1:]):
                nn = norm(add(mul(out3, z1 - z0 if x0 < -R else (x0 + x1) / 2), (0, 0, x0 - x1 if x0 < -R else (z0 + z1) / 2 - 0.001)))
                det.poly_n([P(u - w, x0, z0), P(u + w, x0, z0), P(u + w, x1, z1), P(u - w, x1, z1)], nn, look.bracket)
    return [(u, P(u, 0.0, -R if not square else -0.086)) for u in drops]


def ring(det, c, d, r0, r1, h, mat, sides=8):
    """Short wide sleeve round a pipe: middle c, direction d, inner radius r0, outer r1, length h. Its ends are left out where nobody can look at them: where they are thinner than 6 mm
    (the pipe goes on behind them), and the upper one above the eye."""
    d = norm(d); e1 = norm(cross(d, Z if abs(d[2]) < 0.9 else (1.0, 0.0, 0.0))); e2 = cross(d, e1)
    dirs = [add(mul(e1, math.cos(2 * math.pi * i / sides)), mul(e2, math.sin(2 * math.pi * i / sides))) for i in range(sides + 1)]
    a, b = add(c, mul(d, -h / 2)), add(c, mul(d, h / 2))
    ends = [q for q in ((a, -1), (b, 1)) if r1 - r0 > 0.007 and not (c[2] > 1.9 and d[2] * q[1] > 0.7) and not (c[2] < 1.0 and d[2] * q[1] < -0.7)]
    for p, q in zip(dirs[:-1], dirs[1:]):
        nn = norm(add(p, q))
        det.poly_n([add(a, mul(p, r1)), add(a, mul(q, r1)), add(b, mul(q, r1)), add(b, mul(p, r1))], nn, mat)
        for o, s in ends:
            det.poly_n([add(o, mul(p, r0)), add(o, mul(q, r0)), add(o, mul(q, r1)), add(o, mul(p, r1))], mul(d, s), mat)


def pipe_run(det, pts, r, mat, sides=8):
    """Pipe along points, mitred at the bends (rings turn with the path), with a sleeve at every bend."""
    ds = [norm(sub(q, p)) for p, q in zip(pts[:-1], pts[1:])]
    rings, ref = [], None
    for i, p in enumerate(pts):
        d = ds[0] if i == 0 else ds[-1] if i == len(ds) else norm(add(ds[i - 1], ds[i]))
        if ref is None:
            ref = norm(cross(d, Z if abs(d[2]) < 0.9 else (1.0, 0.0, 0.0)))
        base = ds[max(0, i - 1)]
        e1 = norm(sub(ref, mul(base, dot(ref, base)))); e2 = cross(base, e1); ref = e1
        out = []
        for k in range(sides):
            t = 2 * math.pi * k / sides
            v = add(mul(e1, math.cos(t) * r), mul(e2, math.sin(t) * r))
            out.append(add(p, add(v, mul(base, -dot(v, d) / max(0.2, dot(base, d))))))      # on to the plane of the mitre
        rings.append(out)
    for i, d in enumerate(ds):
        for k in range(sides):
            j = (k + 1) % sides
            q = [rings[i][k], rings[i][j], rings[i + 1][j], rings[i + 1][k]]
            c = mul(add(add(q[0], q[1]), add(q[2], q[3])), 0.25)
            ax = add(pts[i], mul(d, dot(sub(c, pts[i]), d)))
            det.poly_n(q, norm(sub(c, ax)), mat)


def downpipe(det, S, u, top, over, z_foot, look, r, wall_gap=0.055):
    """From the gutter's outlet to the ground: funnel (集水器), slanted link to the wall (呼び樋), pipe along the wall with a clamp every 0.9 m, and at the foot a shoe or
    a collar where it goes into the drain. top = the lowest point of the gutter there."""
    m, R = look.pipe, 0.030
    p = top
    zt = p[2]
    # funnel: a tapered cup under the gutter
    n = 8
    for (r0, z0), (r1, z1) in (((0.056, 0.012), (0.056, -0.045)), ((0.056, -0.045), (0.036, -0.085)), ((0.036, -0.085), (0.036, -0.12))):
        for k in range(n):
            t0, t1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
            c0, c1 = (math.cos(t0), math.sin(t0)), (math.cos(t1), math.sin(t1))
            q = [(p[0] + c0[0] * r0, p[1] + c0[1] * r0, zt + z0), (p[0] + c1[0] * r0, p[1] + c1[1] * r0, zt + z0),
                 (p[0] + c1[0] * r1, p[1] + c1[1] * r1, zt + z1), (p[0] + c0[0] * r1, p[1] + c0[1] * r1, zt + z1)]
            det.poly_n(q, norm(((c0[0] + c1[0]), (c0[1] + c1[1]), -(r0 - r1) * 20)), m)
    w = S.P(u, over - wall_gap)
    reach = math.hypot(w[0] - p[0], w[1] - p[1])
    z1 = zt - 0.15
    z2 = z1 - max(0.10, reach * 0.62)
    a = (p[0], p[1], zt - 0.10)
    pts = [a, (p[0], p[1], z1), (w[0], w[1], z2)]
    shoe = z_foot < 0.02 and r.random() < 0.55
    out = (-S.g[0], -S.g[1], 0.0)
    end = z_foot + (0.10 if shoe else 0.0)
    pts.append((w[0], w[1], end))
    if shoe:
        pts.append((w[0] + out[0] * 0.09, w[1] + out[1] * 0.09, z_foot + 0.025))
    if z2 - end < 0.15:
        return
    pipe_run(det, pts, R, m)
    for q, d in (((p[0], p[1], z1 + 0.012), Z), (add(pts[1], mul(norm(sub(pts[2], pts[1])), 0.05)), sub(pts[2], pts[1])),
                 (add(pts[2], mul(norm(sub(pts[1], pts[2])), 0.05)), sub(pts[2], pts[1])), ((w[0], w[1], z2 - 0.05), Z)):
        ring(det, q, d, R, R + 0.005, 0.045, m)
    if not shoe and z_foot < 0.02:
        ring(det, (w[0], w[1], 0.035), Z, R, R + 0.014, 0.07, "IW_Bldg_PipeGrey")
    z = z2 - 0.35
    inw = (S.g[0], S.g[1], 0.0)
    while z > end + 0.25:                                                       # clamps (でんでん)
        ring(det, (w[0], w[1], z), Z, R, R + 0.004, 0.022, look.bracket, sides=8)
        c = (w[0], w[1], z)
        pipe4(det, add(c, mul(inw, R)), add(c, mul(inw, wall_gap + 0.002)), 0.012, look.bracket)
        z -= 0.9 if z - 0.9 > end + 0.25 else 0.7
    L = z2 - end                                                                # one joint sleeve where two lengths meet
    if L > 3.2:
        ring(det, (w[0], w[1], end + L * r.uniform(0.35, 0.6)), Z, R, R + 0.008, 0.06, m)


# ------------------------------------------------------------------------------------------------ against a wall
def flashing(mb, p, q, n, mat, up=0.10, apron=0.11, lift=0.05, run=None):
    """Metal flashing (雨押え) where a roof meets a wall: p to q on the wall (points of the roof plane), n = level direction out of the wall; run = direction down the roof away
    from the wall (None: level). An upright leaf with a turned top edge and an apron that lies on the cover."""
    n = norm((n[0], n[1], 0.0)); run = norm(run or n)
    a, b = [add(x, mul(n, 0.012)) for x in (p, q)]

    def P(x, d, z):
        return add(add(x, mul(run, d)), (0, 0, z))
    f = norm(cross(sub(b, a), run)); f = f if f[2] > 0 else mul(f, -1)
    mb.poly_n([P(a, 0, lift), P(b, 0, lift), P(b, 0, lift + up), P(a, 0, lift + up)], n, mat)
    mb.poly_n([P(a, 0, lift + up), P(b, 0, lift + up), add(P(b, 0, lift + up), mul(n, -0.013)), add(P(a, 0, lift + up), mul(n, -0.013))], Z, mat)
    mb.poly_n([P(a, 0, lift), P(b, 0, lift), P(b, apron, lift - 0.002), P(a, apron, lift - 0.002)], f, mat)
    mb.poly_n([P(a, apron, lift - 0.002), P(b, apron, lift - 0.002), P(b, apron, lift - 0.045), P(a, apron, lift - 0.045)], run, mat)
    d = norm(sub(b, a))
    for x, s in ((a, -1), (b, 1)):
        mb.poly_n([P(x, 0, lift - 0.045), P(x, 0, lift), P(x, apron, lift - 0.002), P(x, apron, lift - 0.045)], mul(d, s), mat)
        mb.poly_n([P(x, 0, lift), P(x, 0, lift + up), add(P(x, 0, lift + up), mul(n, -0.013)), add(P(x, 0, lift), mul(n, -0.013))], mul(d, s), mat)


def snow_guards(det, S, polys, over, style, mat, r):
    """雪止め: small brackets in two staggered rows above the wall line (slate), or a hoop on every second tile of one course."""
    lo, hi = min(p[1] for q in polys for p in q), max(p[1] for q in polys for p in q)
    rows = [(over + 0.10, 0.0)] if style != "slate" else [(over + 0.12, 0.0), (over + 0.12 + 0.364 / S.k, 0.455)]
    step, h0 = (0.91, 0.012) if style == "slate" else (0.53, 0.045)
    for w, off in rows:
        if w > hi - 0.4 or w < lo:
            continue
        for q in polys:
            c = cross_u(q, w)
            if not c:
                continue
            u = c[0] + 0.25 + off
            while u < c[1] - 0.2:
                a, b, h = u - 0.018, u + 0.018, h0 + 0.042
                det.poly_n([S.P(a, w, h0 - 0.01), S.P(b, w, h0 - 0.01), S.P(b, w, h), S.P(a, w, h)], mul(S.s, 1), mat)
                det.poly_n([S.P(a, w - 0.006, h0 - 0.01), S.P(b, w - 0.006, h0 - 0.01), S.P(b, w - 0.006, h), S.P(a, w - 0.006, h)], mul(S.s, -1), mat)
                det.poly_n([S.P(a, w - 0.006, h), S.P(b, w - 0.006, h), S.P(b, w, h), S.P(a, w, h)], S.n, mat)
                det.poly_n([S.P(a, w - 0.05, h0 + 0.002), S.P(b, w - 0.05, h0 + 0.002), S.P(b, w - 0.006, h0 + 0.004), S.P(a, w - 0.006, h0 + 0.004)], S.n, mat)
                u += step


def wall_pipe(det, F, a, ztop, look, r, foot=0.0, R=0.038, gap=0.032):
    """Downpipe of a flat roof on facade F at a: outlet through the parapet, hopper (集水器), pipe with clamps every 1.2 m, joints, shoe or collar at the foot."""
    m, d = look.pipe, gap + R
    z1, z0 = ztop - 0.30, ztop - 0.50

    def ringq(sec0, sec1, mat):                                                 # sides of a tapered box between two levels (half width, depth, z)
        (w0, d0, za), (w1, d1, zb) = sec0, sec1
        A = [(a - w0, 0.004), (a - w0, d0), (a + w0, d0), (a + w0, 0.004)]
        B = [(a - w1, 0.004), (a - w1, d1), (a + w1, d1), (a + w1, 0.004)]
        for i, nn in ((0, mul(F.r, -1)), (1, F.n), (2, F.r)):
            det.poly_n([F.P(A[i][0], za, A[i][1]), F.P(A[i + 1][0], za, A[i + 1][1]), F.P(B[i + 1][0], zb, B[i + 1][1]), F.P(B[i][0], zb, B[i][1])], nn, mat)
    ringq((0.105, 0.155, z1 - 0.10), (0.105, 0.155, z1), m)
    ringq((0.115, 0.165, z1), (0.115, 0.165, z1 + 0.022), m)                    # its rim
    ringq((0.045, d + 0.045, z0), (0.105, 0.155, z1 - 0.10), m)
    det.poly_n([F.P(a - 0.115, z1 + 0.022, 0.004), F.P(a + 0.115, z1 + 0.022, 0.004), F.P(a + 0.115, z1 + 0.022, 0.165), F.P(a - 0.115, z1 + 0.022, 0.165)], Z, "IW_Bldg_SteelDark")
    det.poly_n([F.P(a - 0.115, z1, 0.155), F.P(a + 0.115, z1, 0.155), F.P(a + 0.115, z1, 0.165), F.P(a - 0.115, z1, 0.165)], (0, 0, -1), m)
    det.poly_n([F.P(a - 0.045, z0, 0.004), F.P(a + 0.045, z0, 0.004), F.P(a + 0.045, z0, d + 0.045), F.P(a - 0.045, z0, d + 0.045)], (0, 0, -1), m)
    fbox(det, F, a - 0.06, a + 0.06, z1 + 0.022, z1 + 0.115, 0.0, 0.075, m, extra_skip=((0, 0, -1),))        # the outlet
    shoe = foot < 0.02 and r.random() < 0.5
    end = foot + (0.11 if shoe else 0.0)
    pts = [F.P(a, z0 + 0.01, d), F.P(a, end, d)] + ([F.P(a, foot + 0.03, d + 0.10)] if shoe else [])
    pipe_run(det, pts, R, m)
    if not shoe and foot < 0.02:
        ring(det, F.P(a, 0.04, d), Z, R, R + 0.014, 0.08, "IW_Bldg_PipeGrey")
    z = z0 - 0.35
    inw = mul(F.n, -1)
    while z > end + 0.3:
        ring(det, F.P(a, z, d), Z, R, R + 0.005, 0.026, look.bracket, sides=8)
        pipe4(det, add(F.P(a, z, d), mul(inw, R)), F.P(a, z, -0.002), 0.014, look.bracket)
        z -= 1.2 if z - 1.2 > end + 0.3 else 0.8
    z = z0 - 0.02
    while z - 3.6 > end + 0.5:                                                  # sleeves where two lengths meet
        z -= 3.6
        ring(det, F.P(a, z, d), Z, R, R + 0.005, 0.075, m)
