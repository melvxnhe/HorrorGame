"""pl_shrubs.py - family S: clipped hedges, garden shrubs, junipers, the cloud-pruned pine (Design/AssetQuality/plants/BRIEF.md, orders/shrubs.md).

A plant here is a list of SHOOTS (templates of tex_shrubs.SHOOTS: a twig with leaves in its own frame). The list is drawn from the seed once and is the same in every level:
  level 0   the outer shoots leaf by leaf (a folded kite of two triangles a leaf, five corners and four triangles for leaves over 10 cm), deeper ones as pictures; twigs, stems, litter
  level 1   every outer shoot as the photograph of the same template, in the same place and direction
  level 2   one picture for a handful of shoots, larger
Shears are a function clip(point) -> point: whatever stands out of the cut face is pushed back into it or ends in a cut leaf. One material per plant (stems use bark strips of the same set).

Build: /home/user/bpyvenv/bin/python Tools/world/plants/build.py --family shrubs [--only Tree_Hedge,...]      pictures: tex_shrubs.py
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np  # noqa: E402

import atlas as A  # noqa: E402
import pl_common as PC  # noqa: E402
import tex_shrubs as TX  # noqa: E402
from leaves import frame_of, unit  # noqa: E402

FAMILY = "shrubs"
SET = TX.SET
Z = np.array((0.0, 0.0, 1.0))

LEAF = PC.leaf_material("IW_Plant_ShrubLeaf", SET, trans=0.62, gloss=0.42, bump=1.0, sway=0.018, flutter=0.006, under=0.45, under_tint=(0.50, 0.56, 0.40), dust=0.16, variation=0.45, inside=0.24, facet=0.62)
CONIFER = PC.leaf_material("IW_Plant_Conifer", SET, trans=0.35, gloss=0.30, bump=1.1, sway=0.020, flutter=0.004, under=0.0, dust=0.10, variation=0.45, inside=0.20, facet=0.5)

_cells = None
_kite = {}


def cells():
    global _cells
    if _cells is None:
        _cells = A.load_cells(SET)
    return _cells


# ---------------------------------------------------------------- small geometry

def kite_of(name):
    """Best kite round the picture of a leaf: (y of the foot, y of the widest place, half width there, y of the tip) in metres."""
    if name not in _kite:
        c = cells()[name]
        n = len(c.rows)
        y = np.array([c.window[1] + (i + 0.5) / n * c.size[1] for i in range(n)])
        w = np.array([max(-a, b) if b > a else 0.0 for a, b in c.rows])
        used = np.flatnonzero(w > 0)
        y0, y1 = max(0.0, y[used[0]] - 0.5 * c.size[1] / n), y[used[-1]] + 0.5 * c.size[1] / n
        best, all_ = None, w.sum()
        for k in np.linspace(0.36, 0.64, 15):                                                    # the narrowest kite that leaves 4.5 % of the leaf outside (its blunt shoulders)
            ym = y0 + (y1 - y0) * k
            f = np.where(y < ym, (y - y0) / (ym - y0), (y1 - y) / (y1 - ym)).clip(0, 1)
            lo, hi = 0.5 * w.max(), 0.98 * c.size[0] / 2
            for _ in range(18):
                m = (lo + hi) / 2
                lo, hi = (m, hi) if np.minimum(m * f, w).sum() < 0.955 * all_ else (lo, m)
            if best is None or hi < best[2]:
                best = (y0, ym, hi, y1)
        _kite[name] = best
    return _kite[name]


class Body:
    """The mesh that is being built, with the few emitters all plants share."""

    def __init__(self, mb, lod, mat):
        self.mb, self.lod, self.mat, self.clip, self.n = mb, lod, mat, None, 0

    def tri(self, P, UV, N, C):
        mb = self.mb
        ids = [mb.v(p) for p in P]
        return ids

    def leaf(self, name, p, R, s, fold=0.25, droop=0.3, col=(1, 1, 1, 1), big=False, tip_open=None):
        """A leaf cell as geometry: foot at p, columns of R = across, along, upper side."""
        c = cells()[name]
        y0, ym, w, y1 = kite_of(name)
        X, Y, N = R[:, 0], R[:, 1], R[:, 2]
        cf, sf = math.cos(fold), math.sin(fold)
        mid = p + (Y * ym) * s
        a = droop * 0.55
        d = Y * math.cos(a) - N * math.sin(a)                                                    # the outer half hangs
        L = mid + (-X * cf + N * sf) * (w * s)
        Q = mid + (X * cf + N * sf) * (w * s)
        T = mid + d * ((y1 - ym) * s)
        B = p + Y * (y0 * s)
        pts = [B, Q, T, L] + ([mid] if big else [])
        if self.clip is not None:
            pts = [self.clip(q) for q in pts]
        uv = [c.uv(0, y0), c.uv(w, ym), c.uv(0, y1), c.uv(-w, ym)] + ([c.uv(0, ym)] if big else [])
        uv = [(u + 1.0, v) for u, v in uv]
        mb = self.mb
        i = [mb.v(q) for q in pts]
        nn = tuple(unit(N * 1.0 + d * 0.0))
        fs = ((0, 1, 2), (0, 2, 3)) if not big else ((0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4))
        for f in fs:
            mb.face([i[k] for k in f], [uv[k] for k in f], self.mat, nn, [col] * 3)

    def card(self, name, p, R, s, col=(1, 1, 1, 1), warp=0.0, grow=0.0, flip=False, y=None):
        """The picture of a cell in the plane of R (across, up, to the eye), scene point 0, 0 at p. warp = the corners bend back (> 0) in shares of the width: two triangles that do not lie in one plane."""
        c = cells()[name]
        x0, y0, x1, y1 = c.window
        if y:
            y0, y1 = y
        X, Y, N = R[:, 0] * (-1 if flip else 1), R[:, 1], R[:, 2]
        w = (x1 - x0) * s
        P, UV = [], []
        for k, (a, b) in enumerate(((x0, y0), (x1, y0), (x1, y1), (x0, y1))):
            q = p + (X * a + Y * b) * s - N * (warp * w * (1 if k % 2 == 0 else -0.35))
            P.append(self.clip(q) if self.clip is not None else q)
            UV.append(c.uv(a, b))
        mb = self.mb
        i = [mb.v(q) for q in P]
        n = tuple(N)
        mb.face([i[0], i[1], i[2]], [UV[0], UV[1], UV[2]], self.mat, n, [col] * 3)
        mb.face([i[0], i[2], i[3]], [UV[0], UV[2], UV[3]], self.mat, n, [col] * 3)

    def tube(self, pts, radii, sides, bark, col=(1, 1, 1, 1), wrap=1.0, half=None, flute=None, solid=True):
        """Round wood with a bark strip of the set; wrap = how often the strip goes round. The strip starts again at its foot when it is used up. half: 0 or 1 = left or right half of the strip.
        flute(i, angle) -> factor of the radius."""
        c = cells()[bark]
        u0, v0, u1, v1 = c.rect
        e = 0.6 / TX.SIZE[0]
        u0, u1 = u0 + e, u1 - e
        if half is not None:
            m = (u0 + u1) / 2
            u0, u1 = (u0, m - e) if half == 0 else (m + e, u1)
        v0, v1 = v0 + 0.6 / TX.SIZE[1], v1 - 0.6 / TX.SIZE[1]
        long_ = c.size[1]
        pts = [np.asarray(q, float) for q in pts]
        n = len(pts)
        ref = np.array((1.0, 0, 0))
        rings, nor = [], []
        for i in range(n):
            t = unit(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)])
            ref = unit(ref - t * float(np.dot(ref, t)))
            b = np.cross(t, ref)
            r, m = [], []
            for j in range(sides):
                a = 2 * math.pi * j / sides
                d = ref * math.cos(a) + b * math.sin(a)
                k = radii[i] * (flute(i, a) if flute else 1.0)
                r.append(self.mb.v(pts[i] + d * k)); m.append(tuple(d))
            rings.append(r); nor.append(m)
        s = 0.0
        ups = 1.0 if solid else 0.0
        for i in range(n - 1):
            ln = float(np.linalg.norm(pts[i + 1] - pts[i]))
            f0 = (s % long_) / long_
            f1 = f0 + ln / long_
            if f1 > 1.0:
                f0, f1 = (0.0, min(1.0, ln / long_)) if ln < long_ else (0.0, 1.0)
                s = 0.0
            s += ln
            va, vb = v0 + (v1 - v0) * f0, v0 + (v1 - v0) * f1
            for j in range(sides):
                g0, g1 = j / sides * wrap, (j + 1) / sides * wrap
                b0 = math.floor(g0 + 1e-6)
                ua, ub = g0 - b0, g1 - b0
                if b0 % 2 and wrap > 1:                                                          # to and fro: no seam
                    ua, ub = 1 - ua, 1 - ub
                ua, ub = u0 + (u1 - u0) * min(max(ua, 0), 1) + ups, u0 + (u1 - u0) * min(max(ub, 0), 1) + ups
                k = (j + 1) % sides
                self.mb.face([rings[i][j], rings[i][k], rings[i + 1][k], rings[i + 1][j]], [(ua, va), (ub, va), (ub, vb), (ua, vb)], self.mat,
                             [nor[i][j], nor[i][k], nor[i + 1][k], nor[i + 1][j]], [col] * 4)

    def ribbon(self, a, b, w0, w1, to, bark="bark_twig", col=(1, 1, 1, 1), half=None):
        """A twig as one narrow quad that shows its broad side to `to`."""
        c = cells()[bark]
        u0, v0, u1, v1 = c.rect
        if half is not None:
            m = (u0 + u1) / 2
            u0, u1 = (u0, m) if half == 0 else (m, u1)
        d = unit(b - a)
        x = np.cross(d, to)
        x = unit(x) if np.linalg.norm(x) > 1e-3 else unit(np.cross(d, (0.3, 1, 0.2)))
        n = np.cross(x, d)
        vv = v0 + (v1 - v0) * min(1.0, float(np.linalg.norm(b - a)) / c.size[1])
        P = [a - x * w0 / 2, a + x * w0 / 2, b + x * w1 / 2, b - x * w1 / 2]
        i = [self.mb.v(q) for q in P]
        self.mb.face(i, [(u0 + 1, v0), (u1 + 1, v0), (u1 + 1, vv), (u0 + 1, vv)], self.mat, tuple(n), [col] * 4)


class S:
    """A shoot in the plant: template, foot p, frame R (axis = R[:, 1], R[:, 2] = towards the outside), scale, colours, layer (0 outer, 1 deeper, 2 regrowth)."""
    __slots__ = ("name", "p", "R", "s", "wind", "dry", "ph", "layer", "roll", "u")

    def __init__(self, name, p, axis, out, s=1.0, wind=0.4, dry=1.0, ph=(0, 0), layer=0, roll=0.0, u=0.0):
        self.name, self.p, self.s, self.wind, self.dry, self.ph, self.layer, self.roll, self.u = name, np.asarray(p, float), s, wind, dry, ph, layer, roll, u
        self.R = frame_of(axis, out)


def rot_y(R, a):
    """Frame turned about its own axis y."""
    c, s = math.cos(a), math.sin(a)
    return np.stack([R[:, 0] * c - R[:, 2] * s, R[:, 1], R[:, 0] * s + R[:, 2] * c], 1)


def rot_z(R, a):
    c, s = math.cos(a), math.sin(a)
    return np.stack([R[:, 0] * c + R[:, 1] * s, R[:, 1] * c - R[:, 0] * s, R[:, 2]], 1)


def photo_frame(R, name):
    """Frame of the photograph of a shoot that stands in frame R."""
    t = TX.tilt_of(name)
    c, s = math.cos(t), math.sin(t)
    return np.stack([R[:, 0], R[:, 1] * c - R[:, 2] * s, R[:, 1] * s + R[:, 2] * c], 1)


def emit_leaves(b, sh, rng, keep=1.0, big=False, twig=0.06, cut=None):
    """Level 0: the template leaf by leaf. cut(leaf tip) -> True: the leaf is replaced by a cut one."""
    t = TX.SHOOTS[sh.name]
    R = rot_y(sh.R, sh.roll)
    for i, (k, Rl, p, s, fold, droop) in enumerate(t.leaves):
        if keep < 1 and rng.random() > keep:
            continue
        name = "%s_%s" % (t.sp, k)
        F = R @ Rl
        F = frame_of(F[:, 1] + np.array((rng.gauss(0, 0.20), rng.gauss(0, 0.20), rng.gauss(-0.06, 0.20))), F[:, 2] + np.array((rng.gauss(0, 0.22), rng.gauss(0, 0.22), rng.gauss(0, 0.22))))
        q = sh.p + R @ p * sh.s
        z = s * sh.s
        if cut is not None and t.sp in TX.CUT:
            tip = q + F[:, 1] * (kite_of(name)[3] * z)
            if cut(tip):
                name = t.sp + "_c"
        dry = sh.dry * (1.0 if rng.random() > 0.06 else rng.uniform(0.0, 0.6)) * rng.uniform(0.84, 1.0)
        b.leaf(name, q, F, z, fold, droop, (1, 1 - sh.wind * rng.uniform(0.8, 1.0), dry, PC.phase(sh.ph[0], sh.ph[1] * 5 + i)), big)
    if twig is not None:
        e = sh.p + R @ t.twig[-1] * sh.s
        a = sh.p - R[:, 1] * twig * sh.s
        b.ribbon(a, e, t.r0 * 3.2 * sh.s + 0.001, t.r1 * 2.6 * sh.s + 0.0006, sh.R[:, 2], half=0 if t.sp in ("aoki", "oleander") else None, bark="bark_cane" if t.sp in ("aoki", "oleander") else "bark_twig",
                 col=(1, 1 - sh.wind * 0.6, 1, PC.phase(sh.ph[0], 15)))


def emit_card(b, sh, s=1.0, warp=0.10, shift=0.0, spin=0.0):
    R = photo_frame(rot_y(sh.R, sh.roll * 0.35), sh.name)
    if spin:
        R = rot_z(R, spin)
    b.card(sh.name, sh.p - sh.R[:, 2] * shift, R, sh.s * s, (1, 1 - sh.wind, sh.dry, PC.phase(*sh.ph)), warp=warp, flip=sh.u > 0.5)


def periodic(x, seed, pitch=1.2, n=4):
    """Smooth noise -1..1 of x that is 0 with slope 0 at the joints x = +-pitch / 2, so that every piece of a species meets its neighbour."""
    r = random.Random("periodic:%s" % seed)
    t = 2 * math.pi * x / pitch
    v = sum(r.uniform(-1, 1) / (1 + 0.4 * k) * math.sin((k + 1) * t / 2 + r.uniform(0, 6.28)) for k in range(n)) / 1.6
    e = max(0.0, 1 - abs(2 * x / pitch) ** 6)
    return v * e * e


def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- hedges
# H = cut height, D = depth, sink = how deep the foot of an outer shoot lies behind the cut, dens = outer shoots per m2, deep = pictures per m2 behind them, regrow = shoots standing out per metre

HEDGE = {
    "photinia": dict(H=1.17, D=0.62, foot=0.26, f=("photinia_f0", "photinia_f1"), t=("photinia_t0",), sink=0.085, dens=88, deep=30, regrow=20, re=(0.62, 1.05), s=(0.82, 1.05), layer=0.15, r=0.09, stems=3, bark="bark_twig", web=0.5, leaf_dead="photinia_s"),
    "camellia": dict(H=1.24, D=0.60, foot=0.16, f=("camellia_f0", "camellia_f1"), t=("camellia_t0",), sink=0.075, dens=96, deep=60, regrow=14, re=(0.55, 1.0), s=(0.90, 1.15), layer=0.13, r=0.08, stems=4, bark="bark_grey", web=0.7, leaf_dead="camellia_s"),
    "privet": dict(H=1.22, D=0.58, foot=0.12, f=("privet_f0",), t=("privet_t0",), sink=0.060, dens=84, deep=150, regrow=26, re=(0.50, 1.0), s=(0.90, 1.20), layer=0.11, r=0.07, stems=5, bark="bark_twig", web=0.4, leaf_dead="osmanthus_s"),
    "box": dict(H=1.31, D=0.60, foot=0.10, f=("box_f0", "box_f1", "box_f2", "box_f3"), t=("box_f1", "box_f3"), sink=0.045, dens=0, deep=760, regrow=40, re=(0.6, 0.9), s=(0.80, 1.10), layer=0.07, r=0.06, stems=4, bark="bark_grey", web=0.9, leaf_dead="box_a"),
}
PITCH, LONG = 1.2, 1.35


class Section:
    """Cross-section of a hedge: from the foot of the front face over the top to the foot of the back face; at(x, s) -> point on the cut and its normal."""

    def __init__(self, d, seed):
        self.d, self.seed = d, seed
        self.hy, self.H, self.r, self.z0 = d["D"] / 2, d["H"], d["r"], d["foot"]
        self.face = self.H - self.r - self.z0
        self.arc = self.r * math.pi / 2
        self.top = 2 * (self.hy - self.r)
        self.long = 2 * self.face + 2 * self.arc + self.top

    def half(self, x, z, side):
        """Half depth: thinner at the foot, bellied, waves of the arm that swung the shears."""
        k = 0.80 + 0.20 * smooth(0.0, 0.55, z / self.H)
        return self.hy * k + 0.022 * periodic(x, "%s:a%d" % (self.seed, side)) * math.sin(2.2 * z / self.H + 0.5) + 0.012 * periodic(x + 0.0, "%s:b%d:%d" % (self.seed, side, int(z * 4)), n=6)

    def cut(self, x):
        return self.H + 0.022 * periodic(x, "%s:top" % self.seed, n=5)

    def at(self, x, s):
        if s < self.face or s > self.long - self.face:
            side = -1 if s < self.face else 1
            z = self.z0 + (s if side < 0 else self.long - s)
            return np.array((x, side * self.half(x, z, side), z)), np.array((0, side, 0.06))
        s -= self.face
        if s < self.arc or s > self.arc + self.top:
            side = -1 if s < self.arc else 1
            a = (s if side < 0 else 2 * self.arc + self.top - s) / self.r
            c = self.half(x, self.H - self.r, side) - self.r
            return np.array((x, side * (c + self.r * math.cos(a)), self.cut(x) - self.r + self.r * math.sin(a))), np.array((0, side * math.cos(a), math.sin(a)))
        y = -self.hy + self.r + (s - self.arc)
        return np.array((x, y, self.cut(x) + 0.012 * math.sin(7 * y + 5 * x) * max(0, 1 - abs(2 * x / PITCH) ** 6))), Z.copy()

    def shears(self, tol, rng):
        """clip(point): nothing stands further than tol out of the cut faces."""
        def clip(p):
            x, y, z = float(p[0]), float(p[1]), float(p[2])
            side = -1 if y < 0 else 1
            h = self.half(x, max(z, self.z0), side) + tol
            c = self.cut(x) + tol
            y = side * min(abs(y), h)
            z = min(z, c)
            r = self.r
            a, b = abs(y) - (h - r), z - (c - r)
            if a > 0 and b > 0 and a * a + b * b > r * r:
                k = r / math.hypot(a, b)
                y, z = side * (h - r + a * k), c - r + b * k
            return np.array((min(max(x, -LONG / 2 - 0.02), LONG / 2 + 0.02), y, max(z, 0.004)))
        return clip


def hedge(species, face="full", seed=0):
    """face: full | thin (a thin place one can look through) | dead (one plant died: brown twigs and leaves) | loose (missed twice: more regrowth, a hollow) | web"""
    d = HEDGE[species]

    def build(mb, rng, lod):
        b = Body(mb, lod, LEAF)
        sec = Section(d, "%s:%s" % (species, seed))
        shoots = []
        hole = None
        if face in ("thin", "dead"):
            hole = (rng.uniform(-0.22, 0.22), d["H"] * (0.50 if face == "thin" else 0.62), 0.24 if face == "thin" else 0.30)

        def weight(p):
            """1 = whole, 0 = in the middle of the hole or dead plant."""
            if hole is None:
                return 1.0
            q = math.hypot((p[0] - hole[0]) * (1.0 if face == "thin" else 1.25), (p[2] - hole[1]) * (1.0 if face == "thin" else 0.55))
            return smooth(hole[2] * 0.45, hole[2] * 1.15, q + 0.04 * math.sin(9 * p[2] + 7 * p[0]))
        # outer shoots and the pictures behind them, stratified over the unrolled faces
        for layer, dens in ((0, d["dens"]), (1, d["deep"])):
            area = LONG * sec.long
            n = int(area * dens)
            if not n:
                continue
            ns = max(1, round(math.sqrt(n * sec.long / LONG)))
            nx = max(1, round(n / ns))
            for i in range(ns):
                for j in range(nx):
                    x = -LONG / 2 + 0.01 + (j + (0.5 * (i % 2) + rng.uniform(0.05, 0.75)) % 1.0) * (LONG - 0.02) / nx
                    s = (i + rng.uniform(0.05, 0.95)) * sec.long / ns
                    p, N = sec.at(x, s)
                    low = smooth(0.42, 0.0, p[2] - d["foot"])                                    # open at the foot
                    u1, u2, u3, u4, u5 = (rng.random() for _ in range(5))
                    g = (rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))
                    if u1 < 0.62 * low * low + 0.06 * low:
                        continue
                    w = weight(p)
                    dead = face == "dead" and u2 > w
                    if face == "thin" and u2 > w * 1.05:
                        continue
                    if dead and u3 < 0.55:
                        continue
                    up = max(0.0, 1 - N[2])
                    axis = unit(N * 0.80 + Z * (0.62 * up) + np.array(g) * 0.24)
                    names = d["f"]
                    name = names[int(u3 * 0.999 * len(names))]
                    sc = d["s"][0] + (d["s"][1] - d["s"][0]) * u4
                    ln = 0.0 if name.startswith("box") else TX.SHOOTS[name].twig[-1][1] * sc
                    sink = d["sink"] * (0.75 + 0.5 * u5) + (d["layer"] * (0.35 + 0.65 * u2) if layer else 0.0)
                    if species == "box":
                        sink = d["sink"] * (0.6 + 0.8 * u5) + (d["layer"] * u2 if u2 > 0.45 else 0.0)
                    q = p - unit(N) * sink - axis * ln
                    shoots.append(S(name, q, axis, unit(N + np.array(g[::-1]) * 0.30), sc, wind=0.22 + 0.25 * p[2] / d["H"], dry=(0.90 + 0.10 * u4) if not dead else 0.05,
                                    ph=(len(shoots) // 7, len(shoots)), layer=layer, roll=(u1 * 6.283 if layer == 0 else (u1 - 0.5) * 1.2), u=u5))
        for e in (-1, 1):                                                                        # the two ends: closed with pictures, thinner
            n = int((d["deep"] * 0.42 + d["dens"] * 0.75) * d["D"] * d["H"])
            for i in range(n):
                y, z = rng.uniform(-1, 1), d["foot"] + 0.03 + (i + rng.random()) / n * (d["H"] - d["foot"] - 0.10)
                g = np.array((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1)))
                u = rng.random()
                y *= sec.half(e * 0.6, z, 1) - 0.06
                N = np.array((e, 0.0, 0.05))
                axis = unit(N * 0.8 + Z * 0.55 + g * 0.25)
                name = d["f"][i % len(d["f"])]
                sc = d["s"][0] + (d["s"][1] - d["s"][0]) * u
                ln = 0.0 if name.startswith("box") else TX.SHOOTS[name].twig[-1][1] * sc
                p = np.array((e * (LONG / 2 - 0.015), y, z)) - N * d["sink"] * (0.7 + 0.8 * u) - axis * ln
                shoots.append(S(name, p, axis, N, sc, wind=0.25, ph=(len(shoots) // 7, len(shoots)), layer=1, roll=(u - 0.5) * 1.2, u=u))
        # regrowth: single shoots over the cut, most on top and on the sunny side (the front), in twos and threes
        n = int(d["regrow"] * LONG * (1.7 if face == "loose" else 1.0))
        k = 0
        while k < n:
            x0, s0 = rng.uniform(-LONG / 2 + 0.05, LONG / 2 - 0.05), rng.random()
            for _ in range(rng.choice((1, 1, 2, 3))):
                x = min(max(x0 + rng.gauss(0, 0.05), -LONG / 2 + 0.02), LONG / 2 - 0.02)
                s = sec.face + (sec.arc * 2 + sec.top) * min(max(s0 * 1.0 + rng.gauss(0, 0.06), 0.03), 0.97) if rng.random() < 0.78 else sec.face * (1 - 0.55 * rng.random() ** 1.5)
                p, N = sec.at(x, s)
                sc = rng.uniform(*d["re"]) * (1.0 if N[2] > 0.5 else 0.72) * (1.12 if face == "loose" else 1.0)
                axis = unit(N * 0.35 + Z * 0.9 + np.array((rng.gauss(0, 0.16), rng.gauss(0, 0.16), 0)))
                name = d["t"][rng.randrange(len(d["t"]))]
                back = 0.035 if species != "box" else 0.055
                if weight(p) > 0.6 or face == "loose":
                    shoots.append(S(name, p - axis * back, axis, unit(N * 0.6 + np.array((rng.gauss(0, 0.5), -0.6, 0.0))), sc, wind=0.75, ph=(k, len(shoots)), layer=2, roll=rng.uniform(-3.1, 3.1), u=rng.random()))
                k += 1
        r2 = random.Random("%s:%s:emit" % (species, face))
        tol = 0.006
        sheared, free = sec.shears(tol, r2), None

        def cut(q):
            side = -1 if q[1] < 0 else 1
            return abs(q[1]) > sec.half(float(q[0]), float(q[2]), side) + 0.012 or q[2] > sec.cut(float(q[0])) + 0.012
        if lod == 0:
            for sh in shoots:
                b.clip = free if sh.layer == 2 else sheared
                if species != "box" and sh.layer in (0, 2):
                    emit_leaves(b, sh, r2, cut=None if sh.layer == 2 else cut, twig=0.05 if r2.random() < 0.55 or sh.layer == 2 else None)
                else:
                    emit_card(b, sh, warp=r2.uniform(-0.08, 0.30))
        elif lod == 1:
            left = 2000 - 330
            pool = [q for q in shoots if q.layer != 1] + ([q for q in shoots if q.layer == 1] if d["deep"] < 90 else [q for i, q in enumerate(z for z in shoots if z.layer == 1) if i % (5 if species == "box" else 2) == 0])
            f = 1.0 if species != "box" else 1.75
            r2.shuffle(pool)
            pool = pool[:left // 2]
            for sh in pool:
                b.clip = free if sh.layer == 2 else sec.shears(0.02, r2)
                emit_card(b, sh, s=(f if sh.layer != 2 else f ** 0.5) * (1.12 if sh.layer != 2 else 1.0), warp=0.12, shift=0.0 if species != "box" else -0.005)
        else:
            pool = [q for q in shoots if q.layer != 2]
            r2.shuffle(pool)
            pool = pool[:108]
            f = math.sqrt(LONG * sec.long * 2.6 / (len(pool) * 0.62 * (cells()[d["f"][0]].size[0] ** 2)))
            for sh in pool:
                b.clip = sec.shears(0.02, r2)
                emit_card(b, sh, s=f, warp=0.10, shift=-0.02)
            b.clip = None
            for sh in [q for q in shoots if q.layer == 2][:18]:
                emit_card(b, sh, s=1.25)
        b.clip = None
        # the brown inside: two or three sheets of twigs and dead leaves, open near the foot
        in_ = d["layer"] + (0.055 if species != "box" else 0.075)
        tiles = [] if lod == 2 else [(side, ix, iz) for side in (-1, 1) for ix in range(4) for iz in range(3)]
        for side, ix, iz in tiles:
            x, z = (ix - 1.5) * (LONG - 0.34) / 3, d["foot"] + 0.06 + (iz + 0.5) * (d["H"] - d["foot"] - 0.20) / 3
            w = weight((x, 0, z))
            if face == "thin" and w < 0.5:
                continue
            h = (d["H"] - d["foot"] - 0.16) / 3 * 1.06
            y = side * (sec.half(x, z, side) - in_)
            R = np.stack([np.array((-side, 0, 0.0)), Z, np.array((0, side, 0.0))], 1)
            R = rot_z(R, 0.0 if r2.random() < 0.5 else math.pi)
            sc = h / 0.36
            p = np.array((x, y, z)) - (R[:, 0] + R[:, 1]) * 0.18 * sc
            b.card("inside", p, R, sc, (1, 1, 0.9 if face != "dead" or w > 0.6 else 0.45, PC.phase(ix, iz)), warp=0.03 * side)
        if lod == 2:
            for side in (-1, 1):
                R = np.stack([np.array((-side, 0, 0.0)), Z, np.array((0, side, 0.0))], 1)
                for ix in range(3):
                    sc = (d["H"] - d["foot"] - 0.08) / 0.36
                    b.card("inside", np.array(((ix - 1) * 0.44, side * (sec.hy - in_), d["foot"] + 0.02)) - R[:, 0] * 0.18 * sc, R, sc, (1, 1, 1, PC.phase(ix, 1)))
        # stems: single plants
        r3 = random.Random("%s:%s:%d:stems" % (species, face, seed))
        n = d["stems"]
        for i in range(n):
            x = -PITCH / 2 + (i + 0.5) * PITCH / n + r3.uniform(-0.06, 0.06)
            y = r3.uniform(-0.05, 0.05)
            r = r3.uniform(0.011, 0.019)
            lean = r3.uniform(-0.10, 0.10)
            top = d["H"] * r3.uniform(0.60, 0.78)
            pts = [(x, y, -0.04), (x + lean * 0.25, y + r3.uniform(-0.02, 0.02), 0.16), (x + lean * 0.5 + r3.uniform(-0.03, 0.03), y, 0.38), (x + lean, y + r3.uniform(-0.05, 0.05), top)]
            forks = [(r3.uniform(0.12, 0.45), r3.uniform(0, 6.28), r3.uniform(0.25, 0.45)) for _ in range(4)]
            if lod == 2:
                if i % 2 == 0:
                    b.tube([pts[0], pts[2]], [r * 1.2, r], 3, d["bark"])
                continue
            b.tube(pts, [r * 1.35, r * 1.05, r, r * 0.5], 6 if lod == 0 else 4, d["bark"], wrap=0.5 if lod == 0 else 0.5)
            for h, a, ln in forks[:4 if lod == 0 else 2]:
                q = np.array(pts[1]) * (1 - h) + np.array(pts[2]) * h if h < 0.3 else np.array(pts[2])
                e = q + np.array((math.cos(a) * 0.55 * ln, math.sin(a) * 0.42 * ln, ln))
                m = (q + e) / 2 + np.array((0, 0, -0.03))
                if lod == 0:
                    b.tube([q, m, e], [r * 0.62, r * 0.5, r * 0.28], 4, d["bark"], wrap=0.35)
                else:
                    b.ribbon(q, e, r * 1.2, r * 0.5, np.array((0, -1.0, 0)), bark=d["bark"])
        if lod == 0:
            foot_litter(b, r3, LONG, d["D"], d["leaf_dead"], 26 if species != "box" else 30, 0.9 if species != "box" else 1.0)
            if r3.random() < d["web"] or face in ("web",):
                webs(b, r3, sec, 2)
        PC.openness(mb, bend=0.45, reach=0.55, rays=36 if lod == 0 else 30, top=86)
    return build


def foot_litter(b, rng, L, D, dead, n, s=1.0):
    """Cut and fallen leaves under the hedge, thickest at the foot line; they lie, curl up at the edges, and stand clear of the ground."""
    for i in range(n):
        x, y = rng.uniform(-L / 2, L / 2), rng.choice((-1, -1, 1)) * abs(rng.gauss(D * 0.36, 0.10))
        a, k = rng.uniform(0, 6.28), rng.uniform(-0.28, 0.28)
        Y = np.array((math.cos(a), math.sin(a), k * 0.5))
        R = frame_of(Y, (rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35), 1.0))
        b.leaf(dead, np.array((x, y, 0.007 + 0.010 * rng.random())), R, s * rng.uniform(0.7, 1.05), fold=rng.uniform(0.2, 0.8), droop=rng.uniform(-0.6, 0.4), col=(1, 1, rng.uniform(0.0, 0.35), PC.phase(i, i * 3)))


def webs(b, rng, sec, n):
    """Dusty sheet webs of funnel spiders: hammocks in the cut face, a little hollow."""
    for i in range(n):
        x, z = rng.uniform(-0.42, 0.42), rng.uniform(0.55, 0.92) * sec.H
        side = -1 if i == 0 or rng.random() < 0.6 else 1
        y = side * (sec.half(x, z, side) + 0.004)
        N = unit((rng.uniform(-0.2, 0.2), side * 1.0, rng.uniform(0.5, 1.1)))
        R = frame_of(unit(np.cross(N, (0.9, 0.1, rng.uniform(-0.3, 0.3)))), N)
        s = rng.uniform(0.55, 0.85)
        p = np.array((x, y, z)) - (R[:, 0] + R[:, 1]) * 0.12 * s
        b.card("web", p, R, s, (1, 0.85, 1, PC.phase(i, 3)), warp=-0.10)


# ---------------------------------------------------------------- the list

PIECES = [
    PC.Piece("Tree_Hedge", "hedge", hedge("photinia", "full", 0), "shrub", note="photinia (red robin), 1.35 m along X for a pitch of 1.2 m; red regrowth seven weeks after the June cut"),
    PC.Piece("Tree_Hedge_B", "hedge", hedge("photinia", "thin", 0), "shrub", note="photinia with a place one can look through"),
    PC.Piece("Tree_Hedge_C", "hedge", hedge("photinia", "dead", 0), "shrub", note="photinia, one plant died"),
    PC.Piece("Tree_Hedge_D", "hedge", hedge("photinia", "loose", 0), "shrub", note="photinia, cut once less: long red shoots"),
    PC.Piece("Tree_Hedge_E", "hedge", hedge("box", "full", 0), "shrub", note="inutsuge (Japanese holly), clean cut"),
    PC.Piece("Tree_Hedge_F", "hedge", hedge("box", "thin", 0), "shrub", note="inutsuge with a thin place and webs"),
    PC.Piece("Tree_Hedge_G", "hedge", hedge("box", "loose", 0), "shrub", note="inutsuge, regrown"),
    PC.Piece("Tree_Hedge_H", "hedge", hedge("camellia", "full", 0), "shrub", note="sasanqua hedge"),
    PC.Piece("Tree_Hedge_I", "hedge", hedge("camellia", "dead", 0), "shrub", note="sasanqua, one plant died"),
    PC.Piece("Tree_Hedge_J", "hedge", hedge("camellia", "loose", 0), "shrub", note="sasanqua with a fringe of uncut shoots"),
    PC.Piece("Tree_Hedge_K", "hedge", hedge("privet", "full", 0), "shrub", note="privet"),
    PC.Piece("Tree_Hedge_L", "hedge", hedge("privet", "loose", 0), "shrub", note="privet, shaggy"),
]
HEDGES = [p.name for p in PIECES if p.kind == "hedge"]

KINDS = {
    "hedge": {"pieces": HEDGES, "note": "1.35 m piece along local X for a pitch of 1.2 m (0.15 m overlap, no joints between pieces of one species); variants 0-3 photinia, 4-6 inutsuge, 7-9 sasanqua, 10-11 privet"},
}
