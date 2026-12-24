"""streets_poles.py - what hangs on a utility pole and between two of them (graphics loop round 2, P4; DECISIONS FR-321). Called by build_poles and
build_wires of streets_world.py, which own the shafts, arms, routing and the layout.

Against the evening sky a pole is read by its outline: transformer drums on a frame with bushings and hanging leads, a switch box, cut-outs, loops of
slack cable, a thick telephone bundle with its joint boxes, sleeve adverts across the line of the road. Near the eye it is read by what is on the
shaft: a sheet against posters, remains of paper, a wrap advert, riser pipes with straps, the earth lead.
Printed parts: PCELLS of Tools/world/textures/street_things_textures.py (material IW_Pole_Things). All choices by a hash of the pole's id.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "textures"))
import street_things_textures as TT  # noqa: E402
from mathutils import Vector  # noqa: E402

THINGS, STEEL, GALV, WIRE, TEL, PORC, TANK, GREY = ("IW_Pole_Things", "IW_Pole_Steel", "IW_Steel_Galv", "IW_Wire", "IW_Wire", "IW_Pole_Porcelain",
                                                   "IW_Pole_Transformer", "IW_Pole_Steel")      # few materials: every one more is a draw in each of 18 cells


# wrap adverts with a ground darker than the concrete: they cut the pole in two at dusk (FR-565); on sleeve signs, which hang free, they stay
DARK_ADS = {i for i, a in enumerate(TT.ADS) if 0.3 * a[3][0] + 0.55 * a[3][1] + 0.15 * a[3][2] < 80}


def uvc(cell, inset=1.5):
    x0, y0, x1, y1 = TT.PCELLS[cell]
    return ((x0 + inset) / 1024.0, 1 - (y1 - inset) / 1024.0, (x1 - inset) / 1024.0, 1 - (y0 + inset) / 1024.0)


class Pole:
    """Frame of one pole: at(a, b, z) = a metres towards the road, b metres along it."""

    def __init__(self, SW, p):
        self.SW, self.p, self.h = SW, p, p["height"]
        self.pos, self.f, self.r = SW.pole_frame(p)
        self.hs = SW.pole_hash(p, "p4")
        self.rz = math.atan2(self.f.y, self.f.x)

    def R(self, z):
        return self.SW.pole_r(self.p, z)

    def at(self, a, b, z):
        q = self.pos + self.f * a + self.r * b
        return Vector((q.x, q.y, z))

    def pick(self, tag, n):
        return self.SW.pole_hash(self.p, tag) % n

    def free(self, pts, pad=0.08):
        o = self.SW.OBST
        return o is None or not any(o.inside_any(tuple(q), pad) for q in pts)


def curve(pts, n=3):
    """Catmull-Rom through the points, n pieces each."""
    P = [Vector(q) for q in pts]
    P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    out = []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i - 1:i + 3]
        for k in range(n):
            t = k / n
            out.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [P[-2]]


def hang(a, b, sag, n=5):
    a, b = Vector(a), Vector(b)
    return [a.lerp(b, i / n) - Vector((0, 0, 4 * sag * (i / n) * (1 - i / n))) for i in range(n + 1)]


def arc(m, P, mid, half, z0, z1, cell, lift, seg, mat=THINGS):
    """Printed sheet round the shaft: from angle mid - half to mid + half (radians, 0 = towards the road)."""
    u0, v0, u1, v1 = uvc(cell)
    ang = [mid + half - 2 * half * i / seg for i in range(seg + 1)]
    pt = lambda t, z: P.at(math.cos(t) * (P.R(z) + lift), math.sin(t) * (P.R(z) + lift), z)  # noqa: E731
    for i in range(seg):                                                    # r lies to the right of f, so from outside the picture runs from +t to -t
        ua, ub = u0 + (u1 - u0) * i / seg, u0 + (u1 - u0) * (i + 1) / seg
        ta, tb = ang[i], ang[i + 1]
        m.face([pt(ta, z0), pt(tb, z0), pt(tb, z1), pt(ta, z1)], mat, [(ua, v0), (ub, v0), (ub, v1), (ua, v1)], smooth=True)


SHAFT = 14                  # sides of the shaft. A strap round it has the same corners (rot = Pole.rz): with fewer the middle of each side lay inside the concrete and the strap was a dashed line (FR-610)


def band(m, P, z, h=0.05, lift=0.008, mat=STEEL, sides=SHAFT):
    m.lathe((P.pos.x, P.pos.y, z - h / 2), [(P.R(z) + lift, 0.0), (P.R(z) + lift, h)], sides, mat, cap_top=False, rot=P.rz)


def bushing(m, base, axis=(0, 0, 1), h=0.2, r=0.045):
    m.lathe(base, [(r * 0.8, 0.0), (r, h * 0.2), (r * 0.48, h * 0.4), (r * 0.8, h * 0.6), (0.007, h)], 6, PORC, axis=axis, cap_top=False)


# ------------------------------------------------------------------------------------------------ transformer
def transformer(SW, p, m, two=False, fins=False):
    """Pole transformer (柱上変圧器): drums of 0.58 x 1.0 m on a steel frame, rated number, lid with lugs, two high bushings, three low ones with thick
    leads that hang in a loop round the pole to the low-voltage rack, cut-outs above with drooping leads."""
    P = Pole(SW, p)
    zt1 = SW.arm_z(p, p["crossarms"] - 1) - 1.05                      # top of the tank, as before
    H = 1.0 if not two else 0.86
    r0 = 0.29 if not two else 0.245
    zt0 = zt1 - H
    offs = (-0.29, 0.29) if two else (0.0,)
    out = P.R(zt0) + 0.09 + r0                                        # centre of the drum behind the pole (house side)
    # frame: two channels under the drums, one above them on the pole, diagonal struts
    span = 0.34 if two else 0.2
    for sg in (-1, 1):
        a, b = P.at(-(P.R(zt0) - 0.02), sg * span, zt0 - 0.045), P.at(-(out + r0 * 0.8), sg * span, zt0 - 0.045)
        c = (a + b) / 2
        m.box((c.x, c.y, c.z), ((b - a).length + 0.02, 0.05, 0.075), STEEL, rot_z=P.rz, bottom=True)
        m.tube([P.at(-(P.R(zt0 - 0.6) + 0.005), sg * 0.05, zt0 - 0.62), P.at(-(out + r0 * 0.4), sg * span, zt0 - 0.08)], 0.018, 4, STEEL)
    for a in (P.R(zt0) + 0.045, out + r0 * 0.7):
        q = P.at(-a, 0, zt0 - 0.045)
        m.box((q.x, q.y, q.z + 0.012), (0.05, 2 * span + 0.16, 0.05), STEEL, rot_z=P.rz, bottom=True)
    for z in (zt0 - 0.05, zt0 - 0.62, zt1 - 0.18):
        band(m, P, z, 0.07, 0.01)
    for o in offs:
        c = P.at(-out, o, zt0)
        m.lathe(c, [(r0 * 0.86, -0.012), (r0 * 0.95, 0.0), (r0, 0.03), (r0, H - 0.09), (r0 + 0.016, H - 0.08), (r0 + 0.016, H - 0.045), (r0 * 0.8, H), (0.001, H + 0.035)], 14, TANK,
                cap_top=False, cap_bottom=True)
        band_z = P.at(-out + r0 + 0.03, o, zt1 - 0.18)
        m.box((band_z.x, band_z.y, band_z.z), (0.1, 0.12, 0.05), STEEL, rot_z=P.rz, bottom=True)
        if fins:
            a0 = math.atan2(-P.f.y, -P.f.x)
            for i in range(-4, 5):
                a = a0 + i * 0.3
                d = Vector((math.cos(a), math.sin(a), 0))
                q = c + d * (r0 + 0.03) + Vector((0, 0, H * 0.46))
                m.box(q, (0.07, 0.01, H * 0.66), TANK, rot_z=a, bottom=True)
        for sg in (-1, 1):                                             # lifting lugs
            q = c + Vector((P.r.x, P.r.y, 0)) * (sg * (r0 + 0.015)) + Vector((0, 0, H - 0.17))
            m.box(q, (0.05, 0.05, 0.09), TANK, rot_z=P.rz, bottom=True)
        # number plate on the side away from the pole and on one flank
        ku = uvc("kva%d" % P.pick("kva", 2))
        for d, up in ((-P.f, H * 0.62), (P.r * (1 if o >= 0 else -1), H * 0.62)):
            if fins and d == -P.f:
                continue
            R_ = Vector((-d.y, d.x, 0))
            q = c + Vector((d.x, d.y, 0)) * (r0 + 0.006) + Vector((0, 0, up))
            m.panel(q, R_, (0, 0, 1), 0.2, 0.135, THINGS, uv=ku)
        for sg in (-1, 1):
            bushing(m, c + Vector((P.r.x, P.r.y, 0)) * (0.12 * sg) + Vector((0, 0, H - 0.02)), h=0.24, r=0.05)
    # low-voltage leads: from the flank of the drum, down in a loop round the pole, up to the spools of the rack
    side = 1 if P.pick("lead", 2) else -1
    o = offs[-1] if side > 0 else offs[0]
    for j in range(3):
        b0 = P.at(-out + 0.09 * (j - 1), o + side * (r0 - 0.005), zt0 + H * 0.74)
        ax = Vector((P.r.x, P.r.y, 0)) * side
        m.cyl(b0, b0 + ax * 0.07, 0.022, 6, PORC)
        zs = SW.lv_z(p) - 0.25 * j
        end = P.at(P.R(zs) + 0.2, side * 0.05, zs + 0.03)
        low = min(zt0 + 0.1, zs) - 0.32 - 0.09 * j
        w = P.R(low) + 0.12 + 0.05 * j
        pts = curve([b0 + ax * 0.06, b0 + ax * 0.16 - Vector((0, 0, 0.12)), P.at(-out * 0.55, side * (w + 0.16), low + 0.12), P.at(0.0, side * (w + 0.02), low), P.at(w * 0.75, side * w * 0.7, (low + zs) / 2), end], 2)
        m.tube(pts, 0.0125, 3, WIRE)
    # cut-outs on a bracket above, leads down from the arm and on to the bushings
    zc = zt1 + 0.42
    cb = P.at(-(P.R(zc) + 0.12), 0, zc - 0.2)
    m.box(cb, (0.05, 1.0, 0.05), STEEL, rot_z=P.rz, bottom=True)
    q = P.at(-(P.R(zc) + 0.05), 0, zc - 0.2)
    m.box(q, (0.16, 0.05, 0.05), STEEL, rot_z=P.rz, bottom=True)
    band(m, P, zc - 0.2, 0.06, 0.01)
    k = p["crossarms"] - 1
    for i, b in enumerate((-0.38, 0.0, 0.38)):
        c = P.at(-(P.R(zc) + 0.19), b, zc - 0.17)
        m.lathe(c, [(0.036, -0.04), (0.056, 0.06), (0.034, 0.12), (0.056, 0.17), (0.032, 0.24), (0.012, 0.31)], 6, PORC, cap_top=False, cap_bottom=True)
        top = Vector(SW.pole_slot(p, "hv", 3 * k + i))
        a = c + Vector((0, 0, 0.31))
        m.tube(curve([a, a + Vector((-P.f.x * 0.08, -P.f.y * 0.08, 0.16)), a.lerp(top, 0.6) - Vector((0, 0, 0.06)), top], 2), 0.0075, 3, WIRE)
        if i < 2 or two:
            d = P.at(-out, (offs[0] if i < 2 else offs[-1]) + (0.12 if i else -0.12), zt1 + 0.21)
            a = c - Vector((0, 0, 0.04))
            m.tube(curve([a, a + Vector((-P.f.x * 0.03, -P.f.y * 0.03, -0.13)), d + Vector((0, 0, 0.13)), d], 2), 0.0075, 3, WIRE)


def switch(SW, p, m):
    """Line switch (柱上開閉器): grey box with six bushings under the lowest arm, two cords hanging down for the hook."""
    P = Pole(SW, p)
    z = SW.arm_z(p, p["crossarms"] - 1) - 0.62
    a = -(P.R(z) + 0.3)
    c = P.at(a, 0.0, z)
    rr = math.atan2(P.r.y, P.r.x)
    from streets_lib import bev_box
    bev_box(m, c, (0.72, 0.36, 0.3), TANK, bev=0.03, rot_z=rr, top=True, bottom=True, bev_bottom=True)
    for sg in (-1, 1):
        q = P.at(a, sg * 0.25, z + 0.19)
        m.box(q, (abs(a) * 2 + 0.1, 0.05, 0.05), STEEL, rot_z=P.rz, bottom=True)
    band(m, P, z + 0.19, 0.07, 0.01)
    for sg in (-1, 1):
        for j in range(3):
            b0 = P.at(a + 0.11 * (j - 1), sg * 0.36, z + 0.04)
            ax = Vector((P.r.x, P.r.y, 0)) * sg + Vector((0, 0, 0.35))
            bushing(m, b0, axis=tuple(ax.normalized()), h=0.2, r=0.036)
            tip = b0 + ax.normalized() * 0.2
            top = Vector(SW.pole_slot(p, "hv", 3 * (p["crossarms"] - 1) + j)) + Vector((P.r.x, P.r.y, 0)) * (sg * 0.12)
            m.tube(curve([tip, tip + Vector((P.r.x * sg * 0.12, P.r.y * sg * 0.12, 0.05)), tip.lerp(top, 0.55) + Vector((P.r.x * sg * 0.1, P.r.y * sg * 0.1, -0.05)), top], 2), 0.0085, 3, WIRE)
    for sg in (-1, 1):
        q = P.at(a - 0.2, sg * 0.1, z - 0.13)
        m.tube([q, q - Vector((0, 0, 1.1)) + Vector((P.r.x * 0.03, P.r.y * 0.03, 0)), q - Vector((0, 0, 2.3 + 0.2 * sg))], 0.005, 3, TEL)
    nu = uvc("plate")
    m.panel(P.at(a - 0.187, 0, z), Vector((P.r.x, P.r.y, 0)), (0, 0, 1), 0.22, 0.15, THINGS, uv=nu)


# ------------------------------------------------------------------------------------------------ the rest of a pole
def sleeve_sign(m, P, k, z0, a0):
    """袖看板: a sheet of 0.45 x 1.2 m in a steel frame, standing off the shaft across the line of the road; both faces the same."""
    w, h = 0.45, 1.2
    u = uvc("ad%d" % k)
    c = lambda a, z, t: P.at(a0 + a, t, z)  # noqa: E731
    pts = [c(0, z0, 0), c(w, z0, 0), c(w, z0 + h, 0), c(0, z0 + h, 0)]
    if not P.free(pts):
        return False
    T_ = 0.011
    for sg in (-1, 1):
        a, b = (0.0, w) if sg > 0 else (w, 0.0)                              # left edge first, seen from this side
        q = [c(a, z0, sg * T_), c(b, z0, sg * T_), c(b, z0 + h, sg * T_), c(a, z0 + h, sg * T_)]
        m.face(q, THINGS, [(u[0], u[1]), (u[2], u[1]), (u[2], u[3]), (u[0], u[3])])
    rim = [c(0, z0, 0), c(w, z0, 0), c(w, z0 + h, 0), c(0, z0 + h, 0), c(0, z0, 0)]
    for a, b in zip(rim[:-1], rim[1:]):
        m.tube([a, b], 0.017, 4, GALV)
    for z in (z0 + 0.16, z0 + h - 0.16):
        m.tube([P.at(P.R(z) - 0.02, 0, z), c(0.01, z, 0)], 0.016, 4, GALV)
        band(m, P, z, 0.04, 0.006, GALV)
    return True


def riser(m, P, t, r, z1, mat=GREY):
    """Pipe up the shaft at the angle t, with straps, a mouth at the top and the cable that comes out of it."""
    pt = lambda z, d=0.0: P.at(math.cos(t) * (P.R(z) + r + 0.004 + d), math.sin(t) * (P.R(z) + r + 0.004 + d), z)  # noqa: E731
    m.tube([pt(-0.02), pt(z1 * 0.5), pt(z1)], r, 7, mat)
    m.lathe(pt(z1), [(r, 0.0), (r * 1.3, 0.02), (r * 1.3, 0.05), (r * 0.6, 0.07)], 7, mat, cap_top=True)
    return pt(z1 + 0.06)


def has_sign(P, p):
    """A sleeve sign stands out over the road from this pole."""
    return P.pick("sign", 5) < (3 if p["road"] in ("r122", "pref2") else 2) and not (p.get("lamp") or "").startswith("lamp_sec")


def shaft(SW, p, m, near):
    """The shaft: a 14-sided taper with a domed plug. The sheet against posters and a wrap advert are bands of the shaft itself, not foils in front of it
    (FR-565): so they share its piece of the baked light. As foils among the small parts they had half a texel of their own and half the light of the
    concrete above and below: a dark band that cut the pole in two."""
    P, n = Pole(SW, p), SHAFT
    r0, r1, h = P.R(0), P.R(P.h), P.h
    R = lambda z: r0 + (r1 - r0) * (z + 0.1) / (h + 0.1)                      # noqa: E731
    bands = []                                                                 # from, to, cell, first corner of the picture
    if near < 14 and not p.get("guard_sleeve"):                                # where there is no striped sleeve; seams along the road
        bands.append((0.42, 1.92, "sheet", 0))
    if P.pick("wrap", 5) < (3 if p["road"] in ("r122", "pref2") else 2) and near < 40:
        k = (P.pick("ad", 16) + 5) % 16
        while k in DARK_ADS:
            k = (k + 1) % 16
        bands.append((2.8, 4.15, "ad%d" % k, 3))                               # the names look along the road
    zs = [(-0.1, None, 0)] + [q for z0, z1, c, i in bands for q in ((z0, c, i), (z1, None, 0))] + [(h, None, 0)]
    prof = [(R(z), z) for z, _, _ in zs] + [(r1 * 0.85, h + 0.03), (0.045, h + 0.06)]
    rings = []
    for r, z in prof:
        t = [math.pi / 2 - 2 * math.pi * i / n for i in range(n)]              # from outside the picture runs from +t to -t
        rings.append([m.v(P.at(math.cos(a) * r, math.sin(a) * r, z)) for a in t])
    for k in range(len(prof) - 1):
        z0, z1 = prof[k][1], prof[k + 1][1]
        cell, first = (zs[k][1], zs[k][2]) if k < len(zs) else (None, 0)
        for i in range(n):
            if cell:
                q = ((i - first) % n) % (n // 2)
                u0, v0, u1, v1 = uvc(cell)
                ua, ub = u0 + (u1 - u0) * q / (n // 2), u0 + (u1 - u0) * (q + 1) / (n // 2)
            else:
                ua, ub, v0, v1 = 2 * math.pi * r0 * i / n, 2 * math.pi * r0 * (i + 1) / n, z0 + 0.1, z1 + 0.1
            m.face(None, THINGS if cell else "IW_Pole_Concrete", [(ua, v0), (ub, v0), (ub, v1), (ua, v1)], smooth=True,
                   verts=[rings[k][i], rings[k][(i + 1) % n], rings[k + 1][(i + 1) % n], rings[k + 1][i]])
    m.face(None, "IW_Pole_Concrete", None, verts=rings[-1])


def dress(SW, p, m, near, guest=None, on=None):
    """Everything on the shaft that is not an arm. near = metres from the pole to the walk routes (fine things only where one walks past);
    guest = the way to a thing of the layout that stands against the pole: the pipes go up on the other side; on = the mesh of the shafts, for the paper
    that sticks to one (it takes the light of what it lies on)."""
    P = Pole(SW, p)
    main = p["road"] in ("r122", "pref2")
    sleeve = bool(p.get("guard_sleeve"))
    # ---- shaft: paper that stayed (sheet and wrap advert: shaft())
    if near < 14:
        n = P.pick("paper", 5)
        if n < 4:
            t = (0.9, -1.2, 2.2, -2.4)[n]
            w = 0.21
            z = 1.98 if sleeve else 1.12
            arc(on or m, P, t, w / 2 / P.R(z), z, z + 0.29, "paper%d" % n, 0.0055, 3)
        if P.pick("climb", 3) == 0:
            arc(on or m, P, -0.05 + math.pi, 0.2 / 2 / P.R(2.1), 2.03, 2.17, "climb", 0.0095, 3)
    ad = P.pick("ad", 16)
    # ---- sleeve sign over the edge of the road
    if has_sign(P, p):
        z0 = 4.62
        if sleeve_sign(m, P, ad, z0, P.R(z0 + 0.6) + 0.1) and main and P.pick("sign2", 3) == 0:      # two of them, one over the other
            sleeve_sign(m, P, (ad + 7) % 16, z0 + 1.26, P.R(z0 + 1.9) + 0.1)
    # ---- telephone side: joint box beside the bracket with drooping tails, riser pipe, loops of slack
    tout = SW.TEL_OUT.get(p["id"], -0.16)
    ts = 1 if tout > 0 else -1
    zt = SW.TEL_Z[1] + SW.TEL_UP.get(p["id"], 0.0)
    a = ts * (P.R(zt) + abs(tout))
    s = 1 if P.pick("boxside", 2) else -1
    if abs(tout) < 0.5 and P.pick("box", 3) < 2:
        c = P.at(a, s * 0.62, zt - 0.17)
        if P.free([c, c + Vector((P.r.x, P.r.y, 0)) * (s * 0.35)], 0.1):
            from streets_lib import bev_box
            bev_box(m, c, (0.56, 0.17, 0.2), GREY, bev=0.03, rot_z=math.atan2(P.r.y, P.r.x), top=True, bottom=True, bev_bottom=True)
            for o in (-0.2, 0.2):
                q = P.at(a, s * 0.62 + o, zt - 0.03)
                m.box(q, (0.02, 0.02, 0.1), STEEL, rot_z=P.rz)
            for j in range(3):                                                # tails back to the bracket and round the pole
                e0 = P.at(a + 0.03 * (j - 1), s * 0.35, zt - 0.17)
                e1 = P.at(ts * (P.R(zt) + 0.05 + 0.03 * j), -s * (0.1 + 0.04 * j), zt - 0.02)
                m.tube(hang(e0, e1, 0.2 + 0.11 * j, 4), 0.0085, 3, TEL)
    if near < 40 and P.pick("riser", 5) < 3:
        t = math.pi / 2 * (1 if P.pick("riserside", 2) else -1) + 0.5
        if guest is not None:
            g = math.atan2(guest.dot(P.r), guest.dot(P.f))
            t = max((math.pi / 2 + 0.5, 0.5 - math.pi / 2), key=lambda q: 1 - math.cos(q + 0.18 - g))
        top = riser(m, P, t, 0.027, zt - 0.75)
        end = P.at(ts * (P.R(zt) + 0.06), 0.0, zt - 0.06)
        m.tube(curve([top - Vector((0, 0, 0.03)), top + Vector((0, 0, 0.16)), P.at(ts * (P.R(zt) + 0.16), 0.13 * math.copysign(1, t), zt - 0.42), end], 2), 0.0125, 4, TEL)
        if P.pick("riser2", 2):
            riser(m, P, t + 0.36, 0.016, 3.1 + 0.4 * P.pick("rz", 3), GALV)
        for z in (0.5, 1.7, 2.9, 4.1, 5.3):
            if z < zt - 0.9:
                m.lathe((P.pos.x, P.pos.y, z), [(P.R(z) + 0.0085, 0.0), (P.R(z) + 0.0085, 0.022)], SHAFT, GALV, cap_top=False, rot=P.rz)
                q = P.at(math.cos(t) * (P.R(z) + 0.031), math.sin(t) * (P.R(z) + 0.031), z + 0.011)
                m.box(q, (0.066, 0.066, 0.022), GALV, rot_z=P.rz - t, bottom=True)
    # earth lead: thin moulding on the shaft down into the ground
    t = 2.5 if P.pick("earth", 2) else -2.5
    m.tube([P.at(math.cos(t) * (P.R(z) + 0.006), math.sin(t) * (P.R(z) + 0.006), z) for z in (-0.02, 2.4, SW.lv_z(p) - 0.7)], 0.009, 4, GREY)
    # loops of slack between the low-voltage rack and the telephone bracket
    zl = SW.lv_z(p) - 0.5
    for j in range(1 + P.pick("slack", 3)):
        sg = 1 if (P.hs >> j) & 1 else -1
        z0, z1 = zl - 0.12 * j, zt + 0.35 + 0.1 * j
        if z0 - z1 < 0.4:
            break
        A, B = P.at(P.R(z0) + 0.2, sg * 0.04, z0), P.at(ts * (P.R(z1) + 0.03), sg * 0.05, z1)
        q = P.at((0.18 + 0.05 * j) * (1 if ts > 0 else 0.6), sg * (P.R(z0) + 0.2 + 0.07 * j), (z0 + z1) / 2 - 0.25)
        m.tube(curve([A, A + Vector((P.f.x * 0.05, P.f.y * 0.05, -0.22)), q, B], 2), 0.0095, 3, WIRE)


def slack_coil(SW, p, m, ts):
    """余長: three uneven turns tied under the lower bracket."""
    P = Pole(SW, p)
    if ts > 0 and has_sign(P, p):                                            # both would hang at the same height over the road
        return
    zc = 5.72
    a = ts * (P.R(zc) + 0.13)
    r = P.r
    turns = []
    n = 9
    for i in range(3 * n + 1):
        t = 2 * math.pi * i / n + 0.6
        k = i / n
        q = 0.33 + 0.035 * math.sin(k * 5.1 + P.hs % 7)
        turns.append(P.at(a + ts * 0.022 * k, q * 0.92 * math.cos(t) + 0.02 * k, zc + q * 1.12 * math.sin(t) - 0.02 * k))
    if not P.free(turns[:n], 0.06):
        return
    m.tube(turns, 0.0125, 3, TEL)
    top = P.at(ts * (P.R(6.3) + 0.1), 0, 6.33)
    m.tube(curve([turns[0], turns[0] + Vector((r.x * 0.05, r.y * 0.05, 0.12)), top], 2), 0.0125, 4, TEL)
    band(m, P, zc + 0.34, 0.04, 0.007)
    q = P.at(a, 0, zc + 0.34)
    m.box((q + P.at(0, 0, zc + 0.34)) / 2, (abs(a) + 0.05, 0.03, 0.03), STEEL, rot_z=P.rz, bottom=True)


# ------------------------------------------------------------------------------------------------ between two poles
def bundle(SW, W, obst, w, pa, pb, m, md):
    """The thick telephone cable of a span, a hand under the thin ones: black, sagging more, tied to a straight messenger wire, joint sleeves at the ends.
    Left out where it would touch a house or hang under 5 m over a lane."""
    a, b = Vector(SW.pole_slot(pa, "tel", 5)), Vector(SW.pole_slot(pb, "tel", 6))
    a.z -= 0.2
    b.z -= 0.2
    L = (a - b).length
    if L < 8:
        return False
    sag = min(0.55, 0.012 * L + 0.12)
    n = max(5, min(12, int(L / 3.2)))
    pts = hang(a, b, sag, n)
    if obst is not None and obst.hit([tuple(q) for q in pts], clr=0.16) or SW.carriageway_low(W, pts, 5.0):
        return False
    m.tube(pts, 0.03, 6, TEL)
    m.tube(hang(a + Vector((0, 0, 0.06)), b + Vector((0, 0, 0.06)), sag * 0.82, max(4, n // 2)), 0.006, 3, WIRE)
    h = SW.wlib_hash(w["id"] + "sleeve")
    for k, t in enumerate((2.1 / L, 1 - 1.7 / L)):
        if (h >> k) & 1:
            c = a.lerp(b, t) - Vector((0, 0, 4 * sag * t * (1 - t)))
            e = a.lerp(b, t + 0.02) - Vector((0, 0, 4 * sag * (t + 0.02) * (0.98 - t)))
            md.lathe(c - (e - c).normalized() * 0.33, [(0.032, 0.0), (0.075, 0.06), (0.075, 0.6), (0.032, 0.66)], 8, GREY, axis=tuple((e - c).normalized()), cap_top=False)
    return True
