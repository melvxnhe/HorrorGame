"""pl_shrubs.py - family S: clipped hedges, garden shrubs, junipers, the cloud-pruned pine (Design/AssetQuality/plants/BRIEF.md, orders/shrubs.md).

A plant here is a list of SHOOTS (templates of tex_shrubs.SHOOTS: a twig with leaves in its own frame). The list is drawn from the seed once and is the same in every level:
  level 0   the outer shoots leaf by leaf: a bent strip as wide as the picture of the leaf, so that teeth, wedge foot and tip come from the picture (never from the edge of a triangle); the leaves nearest to a player
            get eight triangles (arched and folded), the next ones four (arched), the rest two (Body.flush spends what the limit leaves); deeper shoots as pictures; twigs, stems, litter
  level 1   every outer shoot as the photograph of the same template, in the same place and direction
  level 2   one picture for a handful of shoots, larger
Shears are a function clip(point) -> point: whatever stands out of the cut face is pushed back into it or ends in a cut leaf. One material per plant (stems use bark strips of the same set).

Build: /home/user/bpyvenv/bin/python Tools/world/plants/build.py --family shrubs [--only Tree_Hedge,...]      pictures: tex_shrubs.py
"""
import json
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

SOIL = "IW_Nature_Soil"                                                                              # the strip under a hedge
KERB = PC.plain_material("IW_Plant_HedgeKerb", (0.56, 0.54, 0.50), albedo="Assets/Iwatsuki/Art/Textures/Nature_ConcretePad/Nature_ConcretePad_Color.png", smooth=0.06, tiling=(0.8, 0.8))      # old edging blocks, grey with algae
LEAF = PC.leaf_material("IW_Plant_ShrubLeaf", SET, trans=0.62, gloss=0.30, bump=1.0, sway=0.018, flutter=0.006, under=0.40, under_tint=(0.44, 0.60, 0.36), dust=0.05, variation=0.30, inside=0.30, facet=0.50)
CONIFER = PC.leaf_material("IW_Plant_Conifer", SET, trans=0.50, gloss=0.26, bump=1.0, sway=0.020, flutter=0.004, under=0.0, dust=0.06, variation=0.45, inside=0.36, facet=0.5)
PC._mine[LEAF]["props"]["_Wrap"], PC._mine[CONIFER]["props"]["_Wrap"] = 0.55, 0.60       # only the sun knows it (a dusk without a lamp in the scene has none): the day was 0.9 of main's brightness, the lamps 1.2 to 1.4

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
        for k in np.linspace(0.36, 0.84 if name.startswith("juniper") else 0.64, 21):                                                    # the narrowest kite that leaves 2 % of the leaf outside (its blunt shoulders)
            ym = y0 + (y1 - y0) * k
            whole = 0.995 if name.startswith("juniper") else 0.98
            f = np.where(y < ym, (y - y0) / (ym - y0), (y1 - y) / (y1 - ym)).clip(0, 1)
            lo, hi = 0.5 * w.max(), 0.98 * c.size[0] / 2
            for _ in range(18):
                m = (lo + hi) / 2
                lo, hi = (m, hi) if np.minimum(m * f, w).sum() < whole * all_ else (lo, m)
            if best is None or hi < best[2]:
                best = (y0, ym, hi, y1)
        _kite[name] = best
    return _kite[name]


class Body:
    """The mesh that is being built, with the few emitters all plants share."""

    def __init__(self, mb, lod, mat):
        self.mb, self.lod, self.mat, self.clip, self.n, self.todo = mb, lod, mat, None, 0, []

    def leaf(self, name, p, R, s, fold=0.25, droop=0.3, col=(1, 1, 1, 1), mirror=False, rank=0.0):
        """A leaf cell as geometry: foot at p, columns of R = across, along, upper side. It waits in a list until flush() knows how many triangles each may have. rank: the higher, the nearer to a player."""
        self.todo.append((rank, len(self.todo), name, p, R, s, fold, droop, col, mirror, self.clip))

    def flush(self, limit, best=0.18):
        """Builds the leaves: two triangles each, and what is left up to the limit goes to those with the highest rank: eight for the first (share `best` of the spare triangles), four for the next."""
        spare = limit - self.mb.tris() - 2 * len(self.todo)
        if spare < 0:
            raise SystemExit("leaves: %d triangles too many" % -spare)
        todo = sorted(self.todo, key=lambda q: (-q[0], q[1]))
        n8 = min(len(todo), int(spare * best / 6))
        n4 = min(len(todo) - n8, (spare - 6 * n8) // 2)
        for i, q in enumerate(todo):
            self._leaf(8 if i < n8 else 4 if i < n8 + n4 else 2, *q[2:])
        self.todo = []
        return n8, n4, len(todo)

    def _leaf(self, n, name, p, R, s, fold, droop, col, mirror, clip):
        c = cells()[name]
        x0, y0, x1, y1 = c.window
        X, Y, N = R[:, 0], R[:, 1], R[:, 2]
        ys = (y0, y1) if n == 2 else (y0, y0 + 0.52 * (y1 - y0), y1)
        xs = (x0, 0.0, x1) if n == 8 else (x0, x1)
        w, cf, sf = max(-x0, x1), math.cos(fold), math.sin(fold)
        mid, turn = [], []
        q, a = p + Y * (y0 * s), -0.15 * droop
        for i, y in enumerate(ys):                                                               # the midrib: an arc that begins along Y and hangs at its end
            if i:
                a += droop * (0.45 if n == 2 else 0.62)
                q = q + (Y * math.cos(a) - N * math.sin(a)) * ((y - ys[i - 1]) * s)
            m = clip(q) if clip is not None else q
            mid.append(m); turn.append(a + droop * (0.0 if n == 2 else 0.30 * (i > 0)))
        mb = self.mb
        rows = []
        for m, a, y in zip(mid, turn, ys):
            n_ = N * math.cos(a) + Y * math.sin(a)
            row = []
            for x in xs:
                k = x / w
                e = abs(k)
                pt = m + X * (x * s * (cf if n == 8 else 1.0)) + n_ * ((e * w * s * sf) if n == 8 else 0.0)
                row.append((mb.v(pt), (c.uv(-x if mirror else x, y)[0] + 1.0, c.uv(x, y)[1]), tuple(unit(n_ - X * (k * (sf if n == 8 else 0.75 * sf))))))      # the halves look to different sides, whatever the triangles do
            rows.append(row)
        for r0, r1 in zip(rows, rows[1:]):
            for j in range(len(xs) - 1):
                for f in (((r0[j], r0[j + 1], r1[j + 1]), (r0[j], r1[j + 1], r1[j])) if j % 2 == 0 else ((r0[j], r0[j + 1], r1[j]), (r0[j + 1], r1[j + 1], r1[j]))):
                    mb.face([q[0] for q in f], [q[1] for q in f], self.mat, [q[2] for q in f], [col] * 3)

    def fan(self, name, p, d, n, s, col, open_=0.62, flip=False):
        """A spray as an open book: two triangles that meet in a ridge along its middle, the ridge towards the eye. From no side is it a sheet on edge. Normals as on a tuft."""
        c = cells()[name]
        y0, ym, w, y1 = kite_of(name)
        y0 = c.window[1]
        F = frame_of(d, n)
        X, Y, N = F[:, 0], F[:, 1], F[:, 2]
        cs, sn = math.cos(open_), math.sin(open_)
        pts = [p + Y * (y0 * s), p + (Y * ym + X * (cs * w) - N * (sn * w)) * s, p + (Y * y1 - N * (0.10 * y1)) * s, p + (Y * ym - X * (cs * w) - N * (sn * w)) * s]
        g = -1.0 if flip else 1.0
        uv = [c.uv(0, y0), c.uv(g * w, ym), c.uv(0, y1), c.uv(-g * w, ym)]
        nr = [tuple(unit(N * 1.0 - Y * 0.15)), tuple(unit(N * 0.45 + X * 0.95 + Y * 0.25)), tuple(unit(N * 0.75 + Y * 0.75)), tuple(unit(N * 0.45 - X * 0.95 + Y * 0.25))]
        mb = self.mb
        i = [mb.v(q) for q in pts]
        for f in ((0, 1, 2), (0, 2, 3)):
            mb.face([i[k] for k in f], [uv[k] for k in f], self.mat, [nr[k] for k in f], [col] * 3)

    def card(self, name, p, R, s, col=(1, 1, 1, 1), warp=0.0, grow=0.0, flip=False, y=None, sx=1.0):
        """The picture of a cell in the plane of R (across, up, to the eye), scene point 0, 0 at p. warp = the corners bend back (> 0) in shares of the width: two triangles that do not lie in one plane."""
        c = cells()[name]
        x0, y0, x1, y1 = c.window
        if y:
            y0, y1 = y
        X, Y, N = R[:, 0] * (-sx if flip else sx), R[:, 1], R[:, 2]
        w = (x1 - x0) * s * sx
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
    __slots__ = ("name", "p", "R", "s", "wind", "dry", "ph", "layer", "roll", "u", "deep")

    def __init__(self, name, p, axis, out, s=1.0, wind=0.4, dry=1.0, ph=(0, 0), layer=0, roll=0.0, u=0.0):
        self.name, self.p, self.s, self.wind, self.dry, self.ph, self.layer, self.roll, self.u = name, np.asarray(p, float), s, wind, dry, ph, layer, roll, u
        self.R = frame_of(axis, out)
        self.deep = layer == 1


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


def emit_leaves(b, sh, rng, keep=1.0, twig=0.06, cut=None, rank=0.0):
    """Level 0: the template leaf by leaf. cut(leaf tip) -> True: the leaf is replaced by a cut one. The sky lies in the leaves that look up and outwards, whatever way the shoot was turned."""
    t = TX.SHOOTS[sh.name]
    R = rot_y(sh.R, sh.roll)
    waxy = t.sp in TX.GLEAM
    share = 2.1 * TX.GLEAM[t.sp][1] if waxy else 0.0
    for i, (k, Rl, p, s, fold, droop, mir) in enumerate(t.leaves):
        if keep < 1 and rng.random() > keep:
            continue
        F = R @ Rl
        F = frame_of(F[:, 1] + np.array((rng.gauss(0, 0.20), rng.gauss(0, 0.20), rng.gauss(-0.06, 0.20))), F[:, 2] + np.array((rng.gauss(0, 0.22), rng.gauss(0, 0.22), rng.gauss(0, 0.22))))
        q = sh.p + R @ p * sh.s
        z = s * sh.s
        out = float(np.dot(F[:, 2], sh.R[:, 2]))
        u = rng.random()
        if waxy and k in "abg":
            k = "g" if u < share * smooth(0.05, 0.75, 0.55 * F[2, 2] + 0.60 * out) else "a" if k == "g" else k
            mir = F[2, 0] > 0
        else:
            mir = u < 0.5
        name = "%s_%s" % (t.sp, k)
        if cut is not None and t.sp in TX.CUT:
            tip = q + F[:, 1] * (cells()[name].window[3] * z)
            if cut(tip):
                name = t.sp + "_c"
        dry = sh.dry * (1.0 if rng.random() > 0.06 else rng.uniform(0.0, 0.6)) * rng.uniform(0.84, 1.0)
        b.leaf(name, q, F, z, fold, droop, (1, 1 - sh.wind * rng.uniform(0.8, 1.0), dry, PC.phase(sh.ph[0], sh.ph[1] * 5 + i)), mir, rank + 0.35 * out + 1.2 * z * cells()[name].size[1] + (0.25 if k == "g" else 0.0))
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


def near_(p):
    """Rank of a place on a plant: a player looks at what lies between the knee and a little over his eyes."""
    return 0.45 * smooth(0.25, 0.95, float(p[2])) * smooth(2.5, 1.7, float(p[2]))


def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- hedges
# H = cut height, D = depth, sink = how deep the foot of an outer shoot lies behind the cut, dens = outer shoots per m2, deep = pictures per m2 behind them, regrow = shoots standing out per metre

HEDGE = {
    "photinia": dict(H=1.17, D=0.62, foot=0.11, f=("photinia_f0", "photinia_f1"), t=("photinia_t0",), sink=0.085, dens=70, deep=38, regrow=18, re=(0.62, 1.05), s=(0.82, 1.04), layer=0.15, r=0.09, stems=4, bark="bark_twig", web=0.0, leaf_dead="photinia_s"),
    "camellia": dict(H=1.24, D=0.60, foot=0.12, f=("camellia_f0", "camellia_f1"), t=("camellia_t0",), sink=0.080, dens=62, deep=90, regrow=13, re=(0.60, 1.1), s=(1.18, 1.54), layer=0.13, r=0.08, stems=4, bark="bark_grey", web=0.0, leaf_dead="camellia_s"),
    "privet": dict(H=1.22, D=0.58, foot=0.12, f=("privet_f0",), t=("privet_t0",), sink=0.055, dens=36, deep=300, regrow=18, re=(0.50, 1.0), s=(1.18, 1.55), layer=0.055, r=0.07, stems=5, bark="bark_twig", web=0.0, leaf_dead="osmanthus_s"),
    "box": dict(H=1.31, D=0.60, foot=0.10, f=("box_f0", "box_f1", "box_f2", "box_f3"), t=("box_f1", "box_f3"), sink=0.045, dens=0, deep=760, regrow=40, re=(0.6, 0.9), s=(0.80, 1.10), layer=0.07, r=0.06, stems=4, bark="bark_grey", web=0.0, leaf_dead="box_a"),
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


def bed(b, rng, x0, x1, D, close=()):
    """The strip that a hedge stands in: a little earth heaped up between two rows of concrete edging blocks (0.6 m long, sunk, none quite level). Blocks and earth end at the pitch, so that neighbours join.
    close: ends (-1, 1) that get a block across."""
    mb, lod = b.mb, b.lod
    hw, th = D / 2 + 0.035, 0.075

    def box(xa, xb, ya, yb, z, faces):
        c = [(xa, ya), (xb, ya), (xb, yb), (xa, yb)]
        ch = 0.010 if lod == 0 else 0.0
        top = [(xa + ch, ya + ch), (xb - ch, ya + ch), (xb - ch, yb - ch), (xa + ch, yb - ch)]
        lo = [mb.v((x, y, -0.10)) for x, y in c]
        hi = [mb.v((x, y, z - ch)) for x, y in c]
        tp = [mb.v((x, y, z)) for x, y in top] if ch else hi
        o = xa * 0.37 + 0.2
        mb.face(tp, [(x + o, y) for x, y in top], KERB)
        for k in range(4):
            if k not in faces:
                continue
            j = (k + 1) % 4
            u0, u1 = (c[k][0] + c[k][1], c[j][0] + c[j][1])
            mb.face([lo[k], lo[j], hi[j], hi[k]], [(u0 + o, -0.10), (u1 + o, -0.10), (u1 + o, z), (u0 + o, z)], KERB)
            if ch:
                mb.face([hi[k], hi[j], tp[j], tp[k]], [(u0 + o, z), (u1 + o, z), (u1 + o, z + ch), (u0 + o, z + ch)], KERB)
    n = max(1, round((x1 - x0) / 0.6)) if lod < 2 else 1
    for side in (-1, 1):
        for i in range(n):
            xa, xb = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
            g = 0.003 if lod < 2 else 0.0
            dy, z = (rng.uniform(-0.007, 0.007), 0.052 + rng.uniform(-0.010, 0.010)) if lod < 2 else (0.0, 0.052)
            ya, yb = sorted((side * (hw - th) + dy, side * hw + dy))
            box(xa + g, xb - g, ya, yb, z, (0, 1, 2, 3) if lod == 0 else (0, 2))
    for e in close:
        x = x0 if e < 0 else x1
        box(min(x, x - e * th), max(x, x - e * th), -hw + th + 0.004, hw - th - 0.004, 0.050, (0, 1, 2, 3) if lod == 0 else (1, 3))
    nx, ny = ((max(2, round((x1 - x0) / 0.15)), 5) if lod == 0 else (3, 2) if lod == 1 else (1, 1))
    ph = [rng.uniform(0, 6.28) for _ in range(4)]
    r = []
    for i in range(nx + 1):
        for j in range(ny + 1):
            x, v = x0 + (x1 - x0) * i / nx, 2 * j / ny - 1
            y = v * (hw - th + 0.012)
            z = 0.018 + 0.036 * (1 - v * v) + 0.008 * math.sin(9 * x + 5 * v + ph[0]) + 0.006 * math.sin(17 * x - 8 * v + ph[1])
            if lod < 2 and i in (0, nx) and (-1 if i == 0 else 1) not in close:                  # at an open end the earth runs out under the ground of the yard, or meets the next piece
                z = 0.022 + 0.010 * (1 - v * v)
            r.append(mb.v((x, y, z)))
    for i in range(nx):
        for j in range(ny):
            f = [i * (ny + 1) + j, (i + 1) * (ny + 1) + j, (i + 1) * (ny + 1) + j + 1, i * (ny + 1) + j + 1]
            q = [mb.co[r[k]] for k in f]
            mb.face([r[k] for k in f], [(a[0], a[1]) for a in q], SOIL, (0.0, 0.0, 1.0))


def hedge(species, face="full", seed=0, span=None):
    """face: full | thin (a thin place one can look through) | dead (one plant died: brown twigs and leaves) | loose (missed twice: more regrowth, a hollow) | web. span: a shorter piece from x0 to x1."""
    d = HEDGE[species]
    X0, X1 = span or (-LONG / 2, LONG / 2)
    LEN = X1 - X0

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
            q = math.hypot((p[0] - hole[0]) * (1.0 if face == "thin" else 1.25), (p[2] - hole[1]) * (1.0 if face == "thin" else 0.55 if p[2] < hole[1] else 0.12))      # a dead plant is dead to its top: no green lid over the gap
            return smooth(hole[2] * 0.45, hole[2] * 1.15, q + 0.04 * math.sin(9 * p[2] + 7 * p[0]))
        # outer shoots and the pictures behind them, stratified over the unrolled faces
        for layer, dens in ((0, d["dens"]), (1, d["deep"])):
            area = LEN * sec.long
            n = int(area * dens)
            if not n:
                continue
            ns = max(1, round(math.sqrt(n * sec.long / LEN)))
            nx = max(1, round(n / ns))
            for i in range(ns):
                for j in range(nx):
                    x = X0 + 0.01 + (j + (0.5 * (i % 2) + rng.uniform(0.05, 0.75)) % 1.0) * (LEN - 0.02) / nx
                    s = (i + rng.uniform(0.05, 0.95)) * sec.long / ns
                    p, N = sec.at(x, s)
                    skirt = d["foot"] + 0.10 * max(0.0, math.sin(5.1 * x + 1.7 * (p[1] > 0) + seed + 0.8 * math.sin(11 * x))) ** 2          # leafy down to a hand's width over the earth, with holes where the shade killed it
                    low = smooth(0.34, 0.0, p[2] - skirt)
                    u1, u2, u3, u4, u5 = (rng.random() for _ in range(5))
                    g = (rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))
                    if p[2] < skirt - 0.02 or u1 < 0.42 * low * low + 0.04 * low:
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
                    sh_ = S(name, q, axis, unit(N + np.array(g[::-1]) * 0.30), sc, wind=0.22 + 0.25 * p[2] / d["H"], dry=(0.90 + 0.10 * u4) if not dead else 0.05,
                                    ph=(len(shoots) // 7, len(shoots)), layer=layer, roll=(u1 * 6.283 if layer == 0 else (u1 - 0.5) * 1.2), u=u5)
                    sh_.deep = layer == 1 if species != "box" else u2 > 0.45
                    shoots.append(sh_)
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
                p = np.array(((X0 if e < 0 else X1) - e * 0.015, y, z)) - N * d["sink"] * (0.7 + 0.8 * u) - axis * ln
                shoots.append(S(name, p, axis, N, sc, wind=0.25, ph=(len(shoots) // 7, len(shoots)), layer=1, roll=(u - 0.5) * 1.2, u=u))
        # regrowth: single shoots over the cut, most on top and on the sunny side (the front), in twos and threes
        n = int(d["regrow"] * LEN * (1.7 if face == "loose" else 1.0))
        k = 0
        while k < n:
            x0, s0 = rng.uniform(X0 + 0.05, X1 - 0.05), rng.random()
            for _ in range(rng.choice((1, 1, 2, 3))):
                x = min(max(x0 + rng.gauss(0, 0.05), X0 + 0.02), X1 - 0.02)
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
        second = []
        if lod == 0:
            for sh in shoots:
                b.clip = free if sh.layer == 2 else sheared
                f0 = len(mb.faces)
                if species != "box" and sh.layer in (0, 2):
                    emit_leaves(b, sh, r2, cut=None if sh.layer == 2 else cut, twig=0.05 if r2.random() < 0.55 or sh.layer == 2 else None, rank=near_(sh.p) + (0.35 if sh.layer == 2 else 0.0))
                else:
                    emit_card(b, sh, warp=r2.uniform(-0.08, 0.30))
                if sh.deep:
                    second += range(f0, len(mb.faces))
        elif lod == 1:
            left = 2000 - 460
            pool = [q for q in shoots if q.layer != 1] + ([q for q in shoots if q.layer == 1] if d["deep"] < 90 else [q for i, q in enumerate(z for z in shoots if z.layer == 1) if i % (5 if species == "box" else 2) == 0])
            f = {"box": 1.75, "privet": 1.16}.get(species, 1.0)
            r2.shuffle(pool)
            pool = pool[:left // 2]
            for sh in pool:
                b.clip = free if sh.layer == 2 else sec.shears(0.02, r2)
                f0 = len(mb.faces)
                emit_card(b, sh, s=(f if sh.layer != 2 else f ** 0.5) * (1.12 if sh.layer != 2 else 1.0), warp=0.12, shift=0.0 if species != "box" else -0.005)
                if sh.deep:
                    second += range(f0, len(mb.faces))
        else:
            pool = [q for q in shoots if q.layer != 2]
            r2.shuffle(pool)
            pool = pool[:102]
            f = math.sqrt(LEN * sec.long * 2.6 / (len(pool) * 0.62 * (cells()[d["f"][0]].size[0] ** 2)))
            for sh in pool:
                b.clip = sec.shears(0.02, r2)
                f0 = len(mb.faces)
                emit_card(b, sh, s=f, warp=0.10, shift=-0.02)
                if sh.deep:
                    second += range(f0, len(mb.faces))
            b.clip = None
            for sh in [q for q in shoots if q.layer == 2][:18]:
                emit_card(b, sh, s=1.25)
        b.clip = None
        # the brown inside: two or three sheets of twigs and dead leaves, open near the foot
        in_ = d["layer"] + (0.055 if species not in ("box", "privet") else 0.075 if species == "box" else 0.115)
        f_in = len(mb.faces)
        tiles = [] if lod == 2 else [(side, ix, iz) for side in (-1, 1) for ix in range(4) for iz in range(3)]
        for side, ix, iz in tiles:
            x, z = (X0 + X1) / 2 + (ix - 1.5) * max(0.0, LEN - 0.62) / 3, d["foot"] + 0.06 + (iz + 0.5) * (d["H"] - d["foot"] - 0.20) / 3
            w = weight((x, 0, z))
            if face == "thin" and w < 0.5:
                continue
            h = (d["H"] - d["foot"] - 0.16) / 3 * 1.06
            y = side * (sec.half(x, z, side) - in_)
            R = np.stack([np.array((-side, 0, 0.0)), Z, np.array((0, side, 0.0))], 1)
            R = rot_z(R, 0.0 if r2.random() < 0.5 else math.pi)
            sc = h / 0.36
            if face == "thin" and w < 0.97:                                                       # beside the thin place: turned, else the hole has the straight edges of the sheets
                R = rot_z(R, 0.5 + 0.6 * math.sin(3 * ix + 5 * iz + side))
                sc *= 0.90
            if LEN < 1.0:
                sc = min(sc, (LEN - 0.20) / 0.36)
            p = np.array((x, y, z)) - (R[:, 0] + R[:, 1]) * 0.18 * sc
            b.card("inside", p, R, sc, (1, 1, 0.9 if face != "dead" or w > 0.6 else 0.45, PC.phase(ix, iz)), warp=0.03 * side)
        if lod == 2:
            for side in (-1, 1):
                R = np.stack([np.array((-side, 0, 0.0)), Z, np.array((0, side, 0.0))], 1)
                for ix in range(3):
                    sc = (d["H"] - d["foot"] - 0.08) / 0.36
                    sx = 0.42 * LEN / LONG / (0.36 * sc)                                                   # three narrow sheets: a square one would stand out of the ends
                    b.card("inside", np.array(((X0 + X1) / 2 + (ix - 1) * 0.41 * LEN / LONG, side * (sec.hy - in_), d["foot"] + 0.02)) - R[:, 0] * 0.18 * sc * sx, R, sc, (1, 1, 1, PC.phase(ix, 1)), sx=sx)
        f_in = (f_in, len(mb.faces))
        # stems: single plants a foot and a half apart, each with several stems of different thickness out of one foot, forked again before they go into the leaves
        r3 = random.Random("%s:%s:%d:stems" % (species, face, seed))
        n = d["stems"]
        for i in range(n):
            x = -PITCH / 2 + (i + 0.5) * PITCH / n + r3.uniform(-0.08, 0.08)
            y = r3.uniform(-0.05, 0.05)
            m = r3.choice((3, 4, 4, 5))
            g0 = r3.uniform(0, 6.28)
            for k in range(m):
                r = r3.uniform(0.0065, 0.0105) if k else r3.uniform(0.0125, 0.0175)
                a = g0 + k * 2.399963
                ln = r3.uniform(0.10, 0.20) * (1.0 if k else 0.45)
                top = d["H"] * r3.uniform(0.52, 0.74)
                foot = (x + 0.022 * math.cos(a), y + 0.022 * math.sin(a), -0.03)
                q1 = (x + ln * 0.42 * math.cos(a), y + ln * 0.34 * math.sin(a), r3.uniform(0.09, 0.17))
                q2 = (x + ln * math.cos(a) + r3.uniform(-0.03, 0.03), y + ln * 0.75 * math.sin(a), r3.uniform(0.32, 0.46))
                q3 = (q2[0] + r3.uniform(-0.09, 0.09), q2[1] + r3.uniform(-0.05, 0.05), top)
                fork = [(r3.uniform(0, 6.28), r3.uniform(0.18, 0.34)) for _ in range(2)]
                if not X0 + 0.06 < q2[0] < X1 - 0.06:
                    continue
                if lod == 2:
                    if k == 0:
                        b.ribbon(np.array(foot), np.array(q2), r * 3.4, r * 2.4, np.array((0, -1.0, 0)), bark=d["bark"])
                    continue
                if lod == 1:
                    if k < 3:
                        b.tube([foot, q2], [r * 1.35, r * 0.85], 3, d["bark"], wrap=0.4)
                    continue
                b.tube([foot, q1, q2, q3], [r * 1.45, r * 1.10, r * 0.85, r * 0.40], 5 if k == 0 else 4, d["bark"], wrap=0.5)
                for a2, l2 in fork[:2 if k == 0 else 1]:
                    e = np.array(q2) + np.array((math.cos(a2) * 0.55 * l2, math.sin(a2) * 0.42 * l2, l2 * 0.8))
                    b.ribbon(np.array(q1) * 0.35 + np.array(q2) * 0.65, e, r * 1.3, r * 0.5, np.array((math.sin(g0), -1.0, 0)), bark=d["bark"])
        if lod < 2 and face in ("dead", "thin"):                                                 # what a dead plant leaves: grey forked twigs up to the old cut, not a black hole
            for i in range(300):
                x, z, y = r3.uniform(X0 + 0.1, X1 - 0.1), r3.uniform(d["foot"] + 0.12, d["H"] - 0.10), r3.uniform(-1, 1)
                g = (r3.gauss(0, 1), r3.gauss(0, 1), r3.gauss(0, 1), r3.uniform(0.0, 1.0))
                if weight((x, y, z)) > 0.42 or lod == 1 and i % 3 or face == "thin" and i % 3 == 0:
                    continue
                e = np.array((x, y * (sec.hy - 0.05), z))
                a_ = np.array((x * 0.86 + 0.02 * g[0], y * 0.05, max(0.12, z - 0.26 - 0.10 * g[3])))
                m_ = a_ * 0.45 + e * 0.55 + np.array((0.022 * g[0], 0.022 * g[1], -0.018))
                w_ = 0.0052 + 0.0030 * g[3]
                to = np.array((0.3 * g[2], 1.0 if y > 0 else -1.0, 0.2))
                b.ribbon(a_, m_, w_, w_ * 0.72, to, bark="bark_grey", col=(1, 1, 0.8, 0))
                b.ribbon(m_, e, w_ * 0.72, w_ * 0.30, to, bark="bark_grey", col=(1, 1, 0.8, 0))
                if lod == 0:
                    for q_ in (-1, 1):
                        f_ = m_ + (e - m_) * (0.25 + 0.3 * g[3]) + np.array((q_ * 0.055, 0.015 * g[1], 0.045 + 0.012 * g[2]))
                        b.ribbon(m_ + (e - m_) * (0.12 + 0.15 * q_ * g[3]), f_, w_ * 0.5, w_ * 0.22, to, bark="bark_grey", col=(1, 1, 0.8, 0))
        bed(b, r3, max(X0, -PITCH / 2), min(X1, PITCH / 2), d["D"], () if span is None else tuple(e for e in (-1, 1) if abs((X0, X1)[e > 0]) < PITCH / 2 - 0.01))
        if lod == 0:
            foot_litter(b, r3, LEN - 0.10, d["D"] - 0.10, d["leaf_dead"], 44 if species != "box" else 50, 0.9 if species != "box" else 1.0, x=(X0 + X1) / 2, z=0.040, more=("photinia_n", "photinia_m") if species == "photinia" else ())
            if r3.random() < d["web"] or face in ("web",):
                webs(b, r3, sec, 2)
        if lod == 0:
            b.flush(7990)
        PC.openness(mb, bend=0.45, reach=0.55, rays=36 if lod == 0 else 30, top=86)
        lift(mb, 0.80)
        tilt(mb, 0.35)
        shade(mb, second, {"box": (0.46, 0.46, 0.25), "privet": (0.34, 0.34, 0.18), "camellia": (0.52, 0.52, 0.36), "photinia": (0.52, 0.52, 0.72)}[species][lod])      # the far level: fitted to the middle one by day and in the evening
        dark(mb, *f_in, (lambda q: weight(q) > 0.55) if face == "dead" else None)
    return build


def way_through(mb, rng, lod):
    """Where a hedge was cut out before a door: three concrete slabs in trodden earth, the stumps of two plants with a few shoots, and the blocks of the bed end."""
    b = Body(mb, lod, LEAF)
    x0 = -0.30                                                                                  # the door stands that much to one side of the piece
    for i, y in enumerate((-0.36, 0.0, 0.36)):
        g, z = rng.uniform(-0.03, 0.03), 0.030 + rng.uniform(-0.006, 0.006)
        c, sn = math.cos(g), math.sin(g)
        cx = x0 + rng.uniform(-0.03, 0.03)
        P = [(cx + u * c - v * sn, y + u * sn + v * c) for u, v in ((-0.30, -0.15), (0.30, -0.15), (0.30, 0.15), (-0.30, 0.15))]
        lo, hi = [mb.v((px, py, -0.05)) for px, py in P], [mb.v((px, py, z)) for px, py in P]
        mb.face(hi, [(q[0] + i, q[1]) for q in P], KERB)
        for k in range(4 if lod < 2 else 1):
            j = (k + 1) % 4
            mb.face([lo[k], lo[j], hi[j], hi[k]], [(0.6 * k + i, 0.0), (0.6 * k + 0.6 + i, 0.0), (0.6 * k + 0.6 + i, 0.08), (0.6 * k + i, 0.08)], KERB)
    r2 = random.Random("way:%d" % 1)
    for i, (x, y) in enumerate(((0.36, 0.03), (0.50, -0.04))):
        b.tube([(x, y, -0.04), (x + 0.004, y, 0.03), (x + 0.010, y, 0.075 + 0.02 * i)], [0.026, 0.020, 0.019], {0: 7, 1: 4, 2: 3}[lod], "bark_twig", wrap=0.8)
        for k in range(4):
            a = k * 1.7 + i
            axis = unit((math.cos(a) * 0.5, math.sin(a) * 0.5, 1.0))
            sh = S("photinia_t0" if k % 2 else "photinia_f1", np.array((x, y, 0.045)) + axis * 0.01, axis, unit((math.cos(a), math.sin(a), 0.2)), 0.62 + 0.10 * k, wind=0.2, ph=(i, k), layer=0, roll=k * 1.1, u=r2.random())
            if lod == 0:
                emit_leaves(b, sh, r2, twig=0.02)
            else:
                emit_card(b, sh, warp=0.1)
    if lod == 0:
        foot_litter(b, r2, 1.0, 0.5, "photinia_s", 12, 0.9, more=("photinia_n", "photinia_m"))
        b.flush(1500, 0.5)
    PC.openness(mb, bend=0.2, reach=0.4, rays=30, top=86)


def foot_litter(b, rng, L, D, dead, n, s=1.0, x=0.0, z=0.0, more=()):
    """Cut and fallen leaves under the plant, thickest at the foot line; they lie, curl up at the edges, and stand clear of the ground. more: a third of them are these (the red leaves a red robin drops)."""
    for i in range(n):
        px, y = x + rng.uniform(-L / 2, L / 2), rng.choice((-1, -1, 1)) * abs(rng.gauss(D * 0.36, 0.10))
        a, k = rng.uniform(0, 6.28), rng.uniform(-0.28, 0.28)
        Y = np.array((math.cos(a), math.sin(a), k * 0.5))
        R = frame_of(Y, (rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35), 1.0))
        name = more[i % len(more)] if more and i % 3 == 0 else dead
        b.leaf(name, np.array((px, y, z * (1 - min(1.0, abs(y) / max(D, 0.1)) ** 2) + 0.008 + 0.010 * rng.random())), R, s * rng.uniform(0.7, 1.05), rng.uniform(0.2, 0.8), rng.uniform(-0.6, 0.4), (1, 1, rng.uniform(0.0, 0.35) if name == dead else 0.8, PC.phase(i, i * 3)), i % 2 == 0, -1.0)


def webs(b, rng, sec, n):
    """Dusty sheet webs of funnel spiders: they lie nearly flat in a hollow of the cut face, leaves stand over their rim; from the eye a grey streak in the shadow."""
    for i in range(n):
        x, z = rng.uniform(-0.42, 0.42), rng.uniform(0.62, 0.86) * sec.H
        side = -1 if i == 0 or rng.random() < 0.6 else 1
        N = unit((rng.uniform(-0.10, 0.10), side * 0.22, 1.0))
        R = frame_of(unit(np.cross(N, (0.95, 0.1, rng.uniform(-0.2, 0.2)))), N)
        s = rng.uniform(0.62, 0.90)
        p = np.array((x, side * (sec.half(x, z, side) - 0.050), z)) - (R[:, 0] + R[:, 1]) * 0.12 * s
        b.card("web", p, R, s, (1, 0.90, 1, PC.phase(i, 3)), warp=-0.12)


def lift(mb, g, f0=0):
    """Openness to the power g: the half light in the outer hand's width of a dense plant (openness() counts a dense crown as shut a finger's length below its skin)."""
    for i in range(f0, len(mb.faces)):
        c = mb.cols[i]
        if c is not None and not isinstance(c[0], (int, float)):
            mb.cols[i] = [(q[0] ** g, *q[1:]) for q in c]


def tilt(mb, k):
    """Normals towards the sky: leaves of a clipped face look up at the light. A lamp in front of the face lights them less, the sky more."""
    for i, f in enumerate(mb.faces):
        n = mb.lnor[i]
        if n is None or mb.mats[i] in (SOIL, KERB):
            continue
        n = [n] * len(f) if isinstance(n[0], (int, float)) else list(n)
        mb.lnor[i] = [tuple(unit(np.asarray(q, float) * (1 - k) + np.array((0, 0, k)))) for q in n]


def shade(mb, faces, k):
    """Second row of leaves: k = how much of their light the row before them takes (openness less, normal turned down). Without it a lamp lights both rows alike and a clipped face is one flat bright green."""
    for i in faces:
        f = mb.faces[i]
        n = mb.lnor[i]
        n = [n] * len(f) if isinstance(n[0], (int, float)) else list(n)
        mb.lnor[i] = [tuple(unit(np.asarray(q, float) * (1 - k) + np.array((0, 0, -k)))) for q in n]
        c = mb.cols[i]
        c = [c] * len(f) if isinstance(c[0], (int, float)) else list(c)
        mb.cols[i] = [(q[0] * (1 - k), *q[1:]) for q in c]


def deepen(mb, k):
    """Leaves deep in a loose plant (canes, nandina) turn away from the light, the deeper the more: under a lamp it has a dark inside and a lit outside and not one flat green."""
    o = [c[0] if isinstance(c[0], (int, float)) else sum(q[0] for q in c) / len(c) for c in mb.cols]
    lo, hi = np.percentile(o, (8, 80))
    for i, r in enumerate(o):
        t = min(1.0, max(0.0, (hi - r) / max(hi - lo, 1e-3)))
        if t > 0.02:
            shade(mb, (i,), k * t)


def dark(mb, f0, f1, when=None):
    """The inside of a plant stays black in every light: openness 0 and a normal that looks down (the shader lights the inside that faces a lamp as brightly as the outside: trunk and twigs shone through the
    leaves beside a lantern). Call it after openness(). when(point) -> True: only corners there."""
    for i in range(f0, f1):
        f = mb.faces[i]
        n = mb.lnor[i]
        n = [(0, 0, 1.0)] * len(f) if n is None else [n] * len(f) if isinstance(n[0], (int, float)) else list(n)
        c = mb.cols[i]
        c = [(1, 1, 1, 1)] * len(f) if c is None else [c] * len(f) if isinstance(c[0], (int, float)) else list(c)
        for j, v in enumerate(f):
            if when is None or when(mb.co[v]):
                n[j], c[j] = (0.0, 0.0, -1.0), (0.0, *c[j][1:])
        mb.lnor[i], mb.cols[i] = n, c


# ---------------------------------------------------------------- junipers

def spray(b, name, p, d, n, s, col, flip=False, open_=0.62):
    b.fan(name, p, d, n, s, col, open_=open_, flip=flip)


def juniper(H, R, foot=0.12, lean=(0.0, 0.0), style="flame", dead=None, needle=0.06, waist=0.0, twist=2.1, seed=0):
    """Kaizuka column: tongues of cords that rise from the limbs and all lean the same way round the trunk, tips as spikes beyond the outline (style flame) or shorn to cushions (style cushion);
    black gaps between them, brown and bare inside. dead = (bearing in radians, half width, height up to which that side died)."""
    def build(mb, rng, lod):
        b = Body(mb, lod, CONIFER)
        ph = rng.uniform(0, 6.283)

        def axis(z):
            t = z / H
            return np.array((lean[0] * z + 0.035 * math.sin(5 * t + ph), lean[1] * z + 0.030 * math.cos(4 * t + ph), z))

        def rad(t, a):
            r = R * (0.62 + 0.38 * smooth(0.0, 0.22, t)) * max(0.0, 1 - max(0.0, t) ** 2.4) ** 0.62
            return r * (1 + 0.07 * math.sin(3 * a + 5 * t + ph) + 0.05 * math.sin(7 * a - 4 * t) + waist * math.sin(3.2 * t + 1.0))

        def is_dead(a, z, u):
            if dead is None:
                return 0.0
            d = abs((a - dead[0] + math.pi) % (2 * math.pi) - math.pi)
            e = smooth(dead[1] * 1.15, dead[1] * 0.75, d + 0.22 * math.sin(4.1 * z + 2 * a) + 0.12 * math.sin(11 * z))
            return e * smooth(dead[2] + 0.14, dead[2] - 0.10, z + 0.16 * math.sin(3 * a + 1.3))
        cush = style == "cushion"
        tongues = []
        n = min(205, int(205 * (H * R) / (2.7 * 0.62))) if cush else min(140, int(136 * (H * R) / (2.7 * 0.62)))
        for i in range(n):
            t = (i + 0.5 + rng.uniform(-0.4, 0.4)) / n
            t = 1 - (1 - t) ** 0.90 if t < 1 else 1
            z = foot + (H * 0.955 - foot) * t
            a = i * 2.399963 + twist * t + rng.uniform(-0.25, 0.25)
            out, tang = np.array((math.cos(a), math.sin(a), 0.0)), np.array((-math.sin(a), math.cos(a), 0.0))
            r = rad(z / H, a)
            ln = (rng.uniform(0.19, 0.28) if cush else rng.uniform(0.36, 0.60)) * (1 - 0.34 * t)
            w = (rng.uniform(0.085, 0.120) if cush else rng.uniform(0.072, 0.105)) * (1 - 0.25 * t)
            d = unit(out * (0.75 if cush else 0.42) * (1 - 0.6 * t) + Z * 1.0 + tang * (0.16 if cush else 0.50) + np.array((rng.gauss(0, 0.10), rng.gauss(0, 0.10), 0)))
            tip = axis(z) + out * max(0.0, r * 0.95 - 0.05 + (0.0 if cush else rng.uniform(-0.07, 0.09)))
            if t > 0.90:
                d = unit(d + Z * 1.2)
            tongues.append((tip - d * ln * 0.62, d, ln, w, out, a, z, i, is_dead(a, z, 0), rng.random()))
        # every tongue: pictures of a whole tongue as its body (all there is of it further away), near the eye sprays on its skin
        m = {0: 15 if cush else 21, 1: 1 if cush else 2, 2: 0}[lod]
        r2 = random.Random("juniper:%s:%d" % (H, lod))
        F0 = cells()["flame_0"].window
        for (p0, d, ln, w, out, a, z, i, dd, u0) in tongues:
            side = unit(np.cross(d, out)); front = np.cross(side, d)
            died = dd > 0.5
            tang = np.array((-math.sin(a), math.cos(a), 0.0))
            green = not died or (u0 > 0.93 and lod < 2)                                         # one green tuft in the dead face
            old = 0.45 if (green and i % 37 == 5) else 1.0                                      # a rusty tongue on every third plant
            wd = 0.6 if cush else 1.0
            if green:                                                                           # the body: one picture that looks out, behind the sprays; level 1 a second one across
                for q in range({0: 1 if cush else 2, 1: 2, 2: 1}[lod]):
                    if lod == 2 and i % (2 if cush else 4) == 1:
                        continue
                    n_ = unit(out + tang * -0.15) if q == 0 else unit(tang * 0.8 + out * 0.55)
                    sy = ln * {0: 0.98 if cush else 1.12, 1: 1.18, 2: (2.2 if cush else 1.8) * (1 - 0.40 * smooth(0.55, 1.0, z / H))}[lod] / (F0[3] - F0[1])
                    F = frame_of(unit(d + out * 0.10), n_)
                    p_ = p0 - out * ((w * 0.30 if cush else 0.0) if lod == 0 else 0.0) - d * (0.02 if lod == 0 else 0.05)
                    b.card("flame_%d" % ((i + q) % 2), p_, F, sy, (1, 1 - 0.22 * wd, old, PC.phase(i, 13 + q)), warp=0.10, flip=(i // 2 + q) % 2 == 0)
            k_all = m if green else max(2, int(m * 0.70)) if lod == 0 else 2 - lod // 2
            for k in range(k_all):
                u = ((k + 0.5) / k_all) ** (1.0 if cush else 0.80) if lod < 2 else 0.35
                fi = k * 2.399963 + i
                ro = front * math.cos(fi) + side * math.sin(fi)
                if float(np.dot(ro, out)) < -0.25 and z < H * 0.86:                             # nobody sees the side that looks at the trunk
                    ro = ro - out * 2 * float(np.dot(ro, out))
                prof = math.sin(math.pi * min(1.0, 0.12 + 0.80 * u) ** 0.8) if not cush else math.sqrt(max(0.0, 1 - (1.25 * u - 0.45) ** 2))
                bend = unit(d + tang * (0.35 if not cush else 0.05) * u)
                q = p0 + bend * ln * (0.04 + 0.72 * u) + ro * w * 0.62 * prof
                g = np.array((r2.gauss(0, 1), r2.gauss(0, 1), r2.gauss(0, 1)))
                v = unit(bend * ((1.5 if cush else 2.1) + 1.3 * u) + ro * 0.50 + g * 0.12)
                nn = unit(ro + out * 0.45 + g[::-1] * 0.30)
                needle_ = r2.random() < needle * (1.8 if z < 0.45 * H else 0.5)
                if died and not green:
                    name = "juniper_d%d" % (0 if (k + i) % 5 < (1 + 2 * (z < 0.3 * H)) else 1)           # grey stubble, rust where it died last
                elif needle_:
                    name = "juniper_n"
                else:
                    name = "juniper_%d" % ((i + k) % 4)
                sc = {0: r2.uniform(1.12, 1.52), 1: r2.uniform(2.1, 2.6), 2: r2.uniform(3.0, 3.7)}[lod]
                if lod == 0:
                    sc *= 0.92 if cush else 1.28 - 0.45 * u
                if died:
                    q = q - out * 0.045
                    sc *= 0.90
                col = (1, 1 - (0.12 + 0.40 * u) * wd, old * (0.92 + 0.08 * r2.random()), PC.phase(i, k))
                spray(b, name, q - v * (0.045 * sc if lod else 0.035), v, nn, sc, col, flip=r2.random() < 0.5, open_=r2.uniform(0.50, 0.85))
        # behind the green: a black second skin that closes the gaps between the tongues (dark()), twigs and dead sprays in it only on the dead side and at the open foot
        r3 = random.Random("juniper:in:%s" % H)
        f_dark = len(mb.faces)
        ni = {0: 130, 1: 50, 2: 12}[lod]
        for i in range(ni):
            z = foot + 0.10 + (H * 0.93 - foot - 0.10) * (i + r3.random()) / ni
            a = i * 2.399963
            out = np.array((math.cos(a), math.sin(a), 0.0))
            q = axis(z) + out * max(0.02, rad(z / H, a) * 0.86 - 0.075 - r3.uniform(0.0, 0.04))
            v = unit(out * 0.12 + Z + np.array((r3.gauss(0, 0.30), r3.gauss(0, 0.30), 0)))
            sc = {0: r3.uniform(0.95, 1.25), 1: r3.uniform(1.4, 1.8), 2: r3.uniform(2.0, 2.5)}[lod] * (1 - 0.40 * z / H)
            b.card("flame_%d" % (i % 2), q - v * 0.15 * sc, frame_of(v, unit(out + np.array((r3.gauss(0, 0.2), r3.gauss(0, 0.2), 0)))), sc, (1, 1, 1, PC.phase(i, i)), warp=0.10, flip=i % 3 == 0)
        nc = {0: 9, 1: 5, 2: 2}[lod]
        zc = [foot + 0.16 + (H * 0.88 - foot - 0.16) * k / nc for k in range(nc + 1)]
        b.tube([axis(z) for z in zc], [max(0.015, rad(z / H, 0.7) * (0.60 if dead is None else 0.42) - 0.05) * (0.45 if k in (0, nc) else 1.0) for k, z in enumerate(zc)], {0: 9, 1: 6, 2: 4}[lod], "bark_twig", wrap=4.0)      # no sky and no ground through the plant
        f_dark = (f_dark, len(mb.faces))
        for i in range({0: 70 if dead else 26, 1: 20 if dead else 0, 2: 0}[lod]):               # brown sprays that never fell
            z = foot + 0.02 + (H * 0.80 - foot) * r3.random() ** (1.0 if dead else 2.4)
            a = i * 2.399963
            out = np.array((math.cos(a), math.sin(a), 0.0))
            q = axis(z) + out * max(0.03, rad(z / H, a) - 0.05 - r3.uniform(0.07, 0.14))
            v = unit(out * 0.35 + Z * r3.uniform(0.5, 1.1) + np.array((r3.gauss(0, 0.35), r3.gauss(0, 0.35), 0)))
            sc = r3.uniform(1.3, 1.9) * (1 - 0.35 * z / H)
            spray(b, "juniper_d%d" % (i % 2), q - v * 0.07 * sc, v, unit(out + np.array((r3.gauss(0, 0.35), r3.gauss(0, 0.35), 0.2))), sc, (1, 1, 1, PC.phase(i, i)))
        f_wood = len(mb.faces)
        # trunk, limbs
        nz = {0: 9, 1: 5, 2: 3}[lod]
        zs = [-0.06 + (H * 0.80 + 0.06) * k / nz for k in range(nz + 1)]
        r0 = 0.052 + 0.030 * (R / 0.62) * (H / 2.7)
        b.tube([axis(z) for z in zs], [r0 * (1.25 if k == 0 else 1.0) * (1 - 0.80 * k / nz) + 0.006 for k in range(nz + 1)], {0: 9, 1: 6, 2: 4}[lod], "bark_juniper", wrap=2.0,
               flute=(lambda i, a: 1 + 0.12 * math.sin(3 * a + i * 0.9)) if lod < 2 else None)
        for i, (p0, d, ln, w, out, a, z, k, dd, u0) in enumerate(tongues):
            if lod == 2 or i % (4 if lod == 0 else 9) or (dd < 0.5 and z > foot + 0.55 and i % 8):
                continue
            zb = max(0.10, z - rad(z / H, a) * r3.uniform(0.35, 0.8))
            q0, e = axis(zb), p0 + d * ln * 0.25
            if lod == 0 and i % 6 == 0:
                mid = (q0 + e) / 2 + np.array((0, 0, -0.05)) + out * 0.03
                b.tube([q0, mid, e], [0.017, 0.012, 0.006], 4, "bark_juniper", wrap=0.4)
            else:
                b.ribbon(q0, e, 0.020, 0.008, np.array((-out[1], out[0], 0.0)) + out * 0.2, bark="bark_juniper")
        if lod == 0:
            conifer_litter(b, r3, 16, 0.28, R * 0.95, "juniper_d0", "juniper_d1")
        PC.openness(mb, bend=0.62, reach=0.70, rays=36 if lod == 0 else 30, top=90)
        lift(mb, 0.60 if lod < 2 else 1.20)
        dark(mb, *f_dark)
        for i in range(*f_dark):                                                                # not black: the shade between the tongues is a deep green
            mb.cols[i] = [(0.10, *q[1:]) for q in mb.cols[i]]
            mb.lnor[i] = [tuple(unit((mb.co[v][0], mb.co[v][1], -0.9))) for v in mb.faces[i]]
        dark(mb, f_wood, len(mb.faces), lambda q: q[2] > foot + 0.10 and is_dead(math.atan2(q[1], q[0]), q[2], 0) < 0.5)
    return build


def conifer_litter(b, rng, n, r0, r1, *names):
    """Dead sprays (or needles) lying round the foot."""
    for i in range(n):
        a, r = rng.uniform(0, 6.283), rng.uniform(r0, r1)
        g = rng.uniform(0, 6.283)
        Y = np.array((math.cos(g), math.sin(g), rng.uniform(0.0, 0.10)))
        b.card(names[i % len(names)], np.array((math.cos(a) * r, math.sin(a) * r, 0.008 + 0.0012 * i)), frame_of(Y, (rng.uniform(-0.1, 0.1), rng.uniform(-0.1, 0.1), 1)), rng.uniform(0.7, 1.0),
               (1, 1, rng.uniform(0.7, 1.0), PC.phase(i, i)), warp=-0.05)


# ---------------------------------------------------------------- the cloud-pruned pine

def pine(H, R, trunk, limbs, head, seed=0, prop=False):
    """Kuromatsu niwaki: S-shaped trunk with plates, limbs from the outside of each bend, one pad each: tufts of needles on top, flat and bare below, black forks like antlers, air between the pads.
    trunk = [(x, y, z, radius)], limbs = [(height on the trunk, bearing, reach, rise, pad radius)], head = radius of the top pad."""
    T = [np.array(q[:3], float) for q in trunk]
    size = random.Random("pine:%d:size" % seed)
    k_ = [1.22, 0.70, 1.02, 0.84, 1.30, 0.62, 0.92, 1.10]
    size.shuffle(k_)
    limbs = [(z, a, reach * (0.66 + 0.18 * k), rise, pr * 1.42 * k) for (z, a, reach, rise, pr), k in zip(limbs, k_)]          # what one sees of a niwaki from the street are its clouds: large ones, small ones, none like the next
    trunk = [(x, y, z, r * 1.22) for x, y, z, r in trunk]
    head *= 1.48

    def on_trunk(z):
        for (a, b_) in zip(range(len(T) - 1), range(1, len(T))):
            if T[a][2] <= z <= T[b_][2]:
                k = (z - T[a][2]) / (T[b_][2] - T[a][2])
                return T[a] * (1 - k) + T[b_] * k, trunk[a][3] * (1 - k) + trunk[b_][3] * k
        return T[-1], trunk[-1][3]

    def spline(P, n):
        P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]
        out = []
        for i in range(1, len(P) - 2):
            for k in range(n):
                t = k / n
                a, b_, c, d = P[i - 1], P[i], P[i + 1], P[i + 2]
                out.append(0.5 * (2 * b_ + (c - a) * t + (2 * a - 5 * b_ + 4 * c - d) * t * t + (3 * b_ - a - 3 * c + d) * t ** 3))
        return out + [P[-2]]

    def build(mb, rng, lod):
        b = Body(mb, lod, CONIFER)
        k = {0: 4, 1: 3, 2: 1}[lod]
        q4 = spline([np.append(t, r[3] * 0.84) for t, r in zip(T, trunk)], k)
        rr = random.Random("pine:%d:flute" % seed)
        f1, f2 = rr.uniform(0, 6), rr.uniform(0, 6)
        b.tube([q[:3] for q in q4], [q[3] * (1 + 0.45 * smooth(0.28, -0.05, q[2])) for q in q4], {0: 11, 1: 7, 2: 4}[lod], "bark_pine", wrap=2.0,
               flute=(lambda i, a: 1 + 0.07 * math.sin(2 * a + i * 0.7 + f1) + 0.05 * math.sin(3 * a - i * 0.5 + f2)) if lod < 2 else None)
        pads = []
        for i, (z, a, reach, rise, pr) in enumerate(limbs):
            q, r = on_trunk(z)
            d = np.array((math.cos(a), math.sin(a), 0.0))
            sidew = np.array((-d[1], d[0], 0.0)) * rng.uniform(-0.14, 0.14)
            P = [q + d * r * 0.3, q + d * reach * 0.34 + sidew + Z * (rise * 0.5 - 0.05), q + d * reach * 0.68 + Z * (rise * 0.45 - 0.07) - sidew * 0.6, q + d * reach + Z * rise]
            r0 = min(r * 0.60, 0.020 + 0.045 * reach)
            L_ = spline(P, {0: 3, 1: 2, 2: 1}[lod])
            if lod == 2:
                L_ = [L_[0], L_[-1]]
            b.tube(L_, [r0 * (1.25 - 0.8 * j / (len(L_) - 1)) if j else r0 * 1.7 for j in range(len(L_))], {0: 7, 1: 5, 2: 3}[lod], "bark_pine", wrap=0.7)
            pads.append((L_, P[-1], pr, d, i))
            if reach > 0.40:                                                                    # a side arm with a small cloud of its own: no pad is a clean oval
                sg = 1 if i % 2 else -1
                e_ = np.array((-d[1], d[0], 0.0)) * sg
                q0 = P[1] * 0.4 + P[2] * 0.6
                q1 = q0 + unit(d * 0.35 + e_) * (0.24 + 0.26 * reach) + Z * rng.uniform(0.05, 0.13)
                M = [q0, (q0 + q1) / 2 - Z * 0.03, q1] if lod < 2 else [q0, q1]
                b.tube(M, [r0 * 0.62, r0 * 0.45, r0 * 0.30][:len(M)], {0: 5, 1: 4, 2: 3}[lod], "bark_pine", wrap=0.5)
                pads.append((M, q1, pr * rng.uniform(0.52, 0.66), unit(d * 0.35 + e_), 20 + i))
        q = T[-1]
        pads.append(([q - Z * 0.15, q], q + Z * 0.02, head, np.array((1.0, 0, 0)), len(limbs)))
        for L_, c, pr, d, i in pads:
            pr2 = random.Random("pine:%d:pad:%d" % (seed, i))
            el = pr2.uniform(0.76, 0.92)                                                        # pads are longer along the limb
            e = np.array((-d[1], d[0], 0.0))
            ph = [pr2.uniform(0, 6.28) for _ in range(3)]
            dome = pr * (pr2.uniform(0.34, 0.52) if i != len(limbs) else 0.62)
            heads = [(pr2.uniform(0, 6.28), pr2.uniform(0.35, 0.62), pr2.uniform(0.42, 0.60), pr2.uniform(0.05, 0.13) * min(1.0, pr / 0.45)) for _ in range(2 if pr < 0.40 else 3)]      # smaller heads that rise out of the cloud
            lean = pr2.uniform(-0.16, 0.10)                                                     # the outer edge hangs or rises

            def edge(a):
                return pr * (1 + 0.10 * math.sin(2 * a + ph[0]) + 0.09 * math.sin(3 * a + ph[1]) + 0.05 * math.sin(5 * a + ph[2]))
            # antlers: forks under the pad that carry the tufts
            n_t = max(8, int(math.pi * pr * pr * el * 62))
            tufts = []
            for j in range(n_t):
                u = math.sqrt((j + 0.5) / n_t)
                a = j * 2.399963 + ph[0]
                rr_ = edge(a) * u * (1 + pr2.gauss(0, 0.035))
                x, y = math.cos(a) * rr_, math.sin(a) * rr_ * el
                z = dome * (1 - u ** 2.6) * 0.95 + pr2.uniform(-0.022, 0.030) + lean * x
                for ha, hr, hw, hh in heads:
                    z += hh * max(0.0, 1 - ((x - math.cos(ha) * hr * pr) ** 2 + (y - math.sin(ha) * hr * pr) ** 2) / (hw * pr) ** 2) - 0.25 * hh
                p = c + d * (x + 0.10 * pr) + e * y + Z * (z - 0.05)
                rad_ = d * math.cos(a) + e * math.sin(a)
                ax = unit(Z * 1.0 + rad_ * (0.18 + 0.95 * u ** 2.2) + np.array((pr2.gauss(0, 0.10), pr2.gauss(0, 0.10), 0)))
                tufts.append((p, ax, rad_, u, a, j, pr2.random()))
            n_b = {0: max(9, int(n_t * 0.17)), 1: max(4, int(n_t * 0.06)), 2: 0}[lod]
            hub = [c - Z * 0.055 + d * pr * x_ for x_ in (-0.42, 0.0, 0.30)]
            if lod < 2:
                b.tube([L_[-1]] + [hub[2]], [0.013, 0.008], 4, "bark_pine", wrap=0.4)
            for j in range(n_b):
                t = tufts[(j * 7 + 3) % n_t if j % 2 else n_t - 1 - (j * 5) % max(1, n_t // 2)]
                h0 = min(hub, key=lambda h: np.linalg.norm(h[:2] - t[0][:2]))
                end = t[0] + t[1] * 0.01
                mid = h0 * 0.45 + end * 0.55 - Z * (0.018 + 0.02 * t[3]) + np.array((pr2.gauss(0, 0.012), pr2.gauss(0, 0.012), 0))
                if lod == 0:
                    b.tube([h0, mid, end], [0.0085, 0.0060, 0.0034], 3, "bark_pine", wrap=0.3)
                else:
                    b.ribbon(h0, end, 0.018 if lod == 1 else 0.03, 0.009, np.array((0, -1.0, 0.2)), bark="bark_pine")
            for j in range({0: max(5, int(pr * 17)), 1: max(2, int(pr * 6)), 2: 0}[lod]):                              # the fan of grey twigs that one sees from below and from the side
                a = j * 2.399963 + ph[1]
                o = d * math.cos(a) + e * math.sin(a) * el
                lie = np.array((-o[1], o[0], 0.0))
                flat = j % 3 != 0
                s_ = min(2.4, edge(a) * (0.95 if flat else 0.80) / 0.27)
                b.card("pine_twigs", c + o * pr * 0.05 - Z * (0.060 + 0.02 * pr2.random()), frame_of(unit(o + Z * (0.10 if flat else 0.24)), unit(Z + lie * pr2.uniform(-0.7, 0.7)) if flat else unit(lie + Z * pr2.uniform(-0.3, 0.3))), s_, (1, 0.9, 1, PC.phase(i, j)), warp=0.0,
                       flip=j % 2 == 0)
            step = {0: 1.0 if seed != 0 else 1.12, 1: 3.8 if seed == 0 else 3.6, 2: max(1, n_t / (7.0 if i < 20 else 3.0))}[lod]
            grow = {0: 1.24, 1: 1.92, 2: 3.70}[lod]
            r2 = random.Random("pine:%d:%d:%d" % (seed, i, lod))
            for t in [tufts[min(n_t - 1, int(q * step))] for q in range(int(math.ceil(n_t / step)))]:
                p, ax, rad_, u, a, j, w = t
                s = grow * (0.80 + 0.22 * w) * (1 + 0.22 * u ** 3)                                     # the outermost candles are the longest
                S1 = unit(np.cross(ax, (math.cos(a * 3.1 + j), math.sin(a * 3.1 + j), 0.1)))
                col = lambda kk: (1, 1 - 0.55 * (0.4 + 0.6 * u), 1.0 if (j * 7 + kk) % 11 else 0.72, PC.phase(i, j * 3 + kk))      # noqa: E731
                nf = {0: 3 if u > 0.62 else 2, 1: 2 if u > 0.55 else 1, 2: 1}[lod]
                if lod == 2 and u < 0.62:
                    nf = 0
                for kk in range(nf):
                    an = kk * math.pi / nf + w
                    X = S1 * math.cos(an) + np.cross(ax, S1) * math.sin(an)
                    F = np.stack([X, ax, np.cross(X, ax)], 1)
                    if lod == 2 or (lod == 1 and nf == 1):
                        F = frame_of(ax, np.cross(ax, np.array((-rad_[1], rad_[0], 0))) + rad_)
                    b.card("pine_%d" % ((j + kk) % 2), p - ax * 0.055 * s, F, s, col(kk), warp=0.0, flip=(j + kk) % 3 == 0)
                    mb.lnor[-1] = mb.lnor[-2] = tuple(unit(ax * 0.8 + rad_ * 0.5 * u))
                if lod == 2 and nf:
                    continue
                st = cells()["pine_star"]
                cx, cy = (st.window[0] + st.window[2]) / 2, (st.window[1] + st.window[3]) / 2
                F = rot_z(frame_of(unit(np.cross(ax, (0.3, 1.0, 0.1))), ax), w * 6.28)
                sc = s * (0.92 if lod == 0 else 0.74)                                      # from the side one sees brushes, not round knobs
                b.card("pine_star", p + ax * 0.035 * grow - (F[:, 0] * cx + F[:, 1] * cy) * sc, F, sc, col(7), warp=0.16)
                if lod == 0 and j % 4 == 1:                                                     # last year's needles, brown, below the green
                    F = frame_of(unit(rad_ - Z * 0.5 + 0.001), unit(np.cross(rad_, Z) + rad_ * 0.4 * (w - 0.5)))
                    b.card("pine_old", p - ax * 0.055, F, 0.62, (1, 0.8, 1, PC.phase(i, j)), warp=0.05)
        if prop:                                                                                # the long limb rests on a cedar pole, tied with palm rope
            L_, c, pr, d, i = pads[0]
            m = L_[len(L_) * 2 // 3]
            b.tube([(m[0] + 0.03, m[1], -0.05), (m[0], m[1], m[2] - 0.02)], [0.024, 0.021], {0: 7, 1: 5, 2: 3}[lod], "bark_grey", wrap=1.0)
        if lod == 0:
            conifer_litter(b, random.Random("pine:%d:litter" % seed), 20, 0.16, R * 0.75, "pine_old")
        PC.openness(mb, bend=0.60, reach=0.55, rays=36 if lod == 0 else 30, top=88)
    return build


# ---------------------------------------------------------------- free shrubs: a shell of shoots round a few lobes on real stems

def bush(species, H, lobes, dens, deep, f, t=(), regrow=0, sink=0.06, s=(0.9, 1.1), rough=0.05, stems=4, stem_r=0.022, bark="bark_grey", spread=0.10, clip=False, zmin=0.12, core=0.0, core_s=1.0, litter=None,
         dead=0.03, gap=0.25, up=0.45, wind=0.5, top=88, fork=0.55, seed=0, flowers=0):
    """lobes: [(x, y, z, rx, ry, rz)]. dens / deep: shoots per m2 leaf by leaf / as pictures behind them. rough = how far shoots stand in and out of the lobe (m); clip = shorn with shears;
    gap = share of the shell that stays open (noise of a hand's width); core = pictures of the brown inside per m2 at 60 % of the radius."""
    def build(mb, rng, lod):
        b = Body(mb, lod, LEAF)
        L_ = [np.array(q, float) for q in lobes]
        ph = [rng.uniform(0, 6.28) for _ in range(6)]

        def inside(p, but, k=1.0):
            for i, q in enumerate(L_):
                if i != but and (((p - q[:3]) / (q[3:] * k)) ** 2).sum() < 1:
                    return True
            return False

        def noise(p):
            return (math.sin(p[0] * 11 + ph[0]) * math.sin(p[1] * 10 + ph[1]) + math.sin(p[2] * 12 + ph[2] + p[0] * 5) * math.sin(p[1] * 7 + ph[3] - p[2] * 4)) * 0.5
        shoots = []
        for i, q in enumerate(L_):
            r = q[3:]
            area = 4 * math.pi * (((r[0] * r[1]) ** 1.6 + (r[0] * r[2]) ** 1.6 + (r[1] * r[2]) ** 1.6) / 3) ** (1 / 1.6)
            for layer, de in ((0, dens), (1, deep), (3, core)):
                n = int(area * de)
                for k in range(n):
                    zz = 1 - 2 * (k + 0.5) / n
                    a = k * 2.399963 + i + layer
                    u = [rng.random() for _ in range(6)]
                    g = np.array((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1)))
                    dv = np.array((math.sqrt(max(0, 1 - zz * zz)) * math.cos(a), math.sqrt(max(0, 1 - zz * zz)) * math.sin(a), zz)) + g * 0.03
                    p = q[:3] + dv * r
                    if p[2] < zmin or inside(p, i, 0.88):
                        continue
                    N = unit(dv / r)
                    if layer == 3:
                        p = q[:3] + dv * r * 0.52
                        if p[2] < zmin + 0.30 or N[2] < -0.25:
                            continue
                        shoots.append((3, p, N, u, g, len(shoots)))
                        continue
                    if noise(p) > 1 - 1.7 * gap and u[5] < 0.85 and layer == 0:
                        continue
                    if N[2] < -0.45 and u[5] < 0.6 and not inside(p, i, 1.45):                       # bare below, but not in the notch over another head: one would see the black inside
                        continue
                    ax = unit(N * 0.8 + Z * up + g * 0.22)
                    sc = s[0] + (s[1] - s[0]) * u[0]
                    name = f[int(u[1] * 0.999 * len(f))]
                    ln = 0.0 if name.startswith("box") else TX.SHOOTS[name].twig[-1][1] * sc
                    sk = sink * (0.7 + 0.6 * u[2]) - rough * (u[3] * 2 - 1) + (0.05 + 0.10 * u[4] if layer else 0.0)
                    shoots.append(S(name, p - N * sk - ax * ln, ax, unit(N + g[::-1] * 0.30), sc, wind=wind * smooth(-0.2, 0.9, p[2] / H), dry=0.06 if u[5] < dead else 0.9 + 0.1 * u[3], ph=(len(shoots) // 6, len(shoots)),
                                    layer=layer, roll=u[4] * 6.283 if layer == 0 else (u[4] - 0.5), u=u[2]))
        tops = []
        for k in range(regrow):
            q = L_[rng.randrange(len(L_))]
            a, zz = rng.uniform(0, 6.283), rng.uniform(0.15, 1.0)
            dv = np.array((math.sqrt(1 - zz * zz) * math.cos(a), math.sqrt(1 - zz * zz) * math.sin(a), zz))
            p = q[:3] + dv * q[3:]
            sc = rng.uniform(0.7, 1.1)
            ro = rng.uniform(-3.1, 3.1)
            if inside(p, -1, 0.90):
                continue
            N = unit(dv / q[3:])
            ax = unit(N * 0.5 + Z * 0.9 + np.array((rng.gauss(0, 0.2), rng.gauss(0, 0.2), 0)))
            sh = S(t[k % len(t)], p - ax * 0.05, ax, unit(N + 0.001), sc, wind=wind * 1.3 if wind < 0.7 else 0.9, ph=(k, k * 3), layer=2, roll=ro, u=rng.random())
            shoots.append(sh); tops.append(sh)
        r2 = random.Random("%s:%s:%d" % (species, H, seed))

        def shears(tol):
            def c(p):
                best = None
                for q in L_:
                    v = (p - q[:3]) / (q[3:] + tol)
                    m = float(np.linalg.norm(v))
                    if best is None or m < best[0]:
                        best = (m, q[:3] + (p - q[:3]) / max(m, 1.0))
                return best[1]
            return c
        shear = shears(0.008)
        real = [q for q in shoots if isinstance(q, S)]
        if lod == 0:
            for sh in real:
                b.clip = shear if clip and sh.layer != 2 else None
                if sh.layer in (0, 2) and not sh.name.startswith("box"):
                    far_ = min(float(np.linalg.norm((sh.p - q[:3]) / q[3:])) for q in L_) - 0.80                                # a shoot whose foot stands out of the crown needs a twig that reaches back into it
                    tw = 0.07 if r2.random() < 0.6 or sh.layer == 2 else None
                    if far_ > 0:
                        tw = 0.07 + 1.1 * far_ * float(min(q[3:].min() for q in L_)) / sh.s
                    emit_leaves(b, sh, r2, twig=tw, rank=near_(sh.p) + 0.3 * float(np.linalg.norm(sh.p[:2])))
                else:
                    emit_card(b, sh, warp=r2.uniform(-0.05, 0.28))
        elif lod == 1:
            pool = [q for q in real if q.layer != 1] + [q for i, q in enumerate(q for q in real if q.layer == 1) if i % 2 == 0]
            r2.shuffle(pool)
            f_ = max(1.12, 1.12 * math.sqrt(len(pool) / 780.0))
            for sh in pool[:780]:
                b.clip = shears(0.02) if clip and sh.layer != 2 else None
                emit_card(b, sh, s=f_, warp=0.12)
        else:
            pool = [q for q in real if q.layer != 2]
            r2.shuffle(pool)
            for sh in pool[:104]:
                b.clip = shears(0.02) if clip else None
                f_ = {"oleander": 0.79, "osmanthus": 0.89, "camellia": 0.96}.get(species, 1.04) * min(2.6, math.sqrt(len(pool) / 104.0))
                emit_card(b, sh, s=f_, warp=0.10, shift=0.055 * (f_ - 1))
            for sh in tops[:10]:
                emit_card(b, sh, s=1.2)
        b.clip = None
        f_core = len(mb.faces)
        for q in shoots:
            if not isinstance(q, S) and (lod == 0 or q[5] % (2 if lod == 1 else 6) == 0):
                _, p, N, u, g, i = q
                F = rot_z(frame_of(unit(Z + g * 0.3), N), u[0] * 6.28)
                sc = core_s * (1.0 if lod == 0 else 1.20 if lod == 1 else 1.55)
                b.card("inside", p - (F[:, 0] + F[:, 1]) * 0.18 * sc, F, sc, (1, 1, 0.95, PC.phase(i, i)), warp=0.10)
        f_wood = len(mb.faces)
        stems_(b, lod, L_, stems, stem_r, bark, spread, fork, H, real, seed)
        f_end = len(mb.faces)
        if flowers and lod < 2 or flowers and lod == 2:
            fl = sorted((q for q in real if q.layer == 0 and q.R[2, 1] > 0.3), key=lambda q: -q.p[2] - q.u)[: flowers if lod < 2 else flowers // 3]
            for k, sh in enumerate(fl):
                flower_head(b, sh, k, lod)
        if lod == 0 and litter:
            foot_litter(b, r2, 1.5 * max(q[3] for q in L_), 1.3 * max(q[4] for q in L_), litter, 22, 1.0)
        if lod == 0:
            b.flush(7990)
        PC.openness(mb, bend=0.55, reach=0.60, rays=36 if lod == 0 else 30, top=top)
        lift(mb, 0.62 if lod < 2 or species in ("oleander", "azalea") else 0.42)
        dark(mb, f_core, f_wood)
        dark(mb, f_wood, f_end, lambda q: inside(np.asarray(q, float), -1, 0.82))
    return build


def stems_(b, lod, L_, n, r, bark, spread, fork, H, shoots, seed):
    """Stems from the ground into the lobes, forks towards the shoots: thickness is lost at the forks (pipe rule)."""
    rng = random.Random("stems:%s:%d" % (H, seed))
    big = sorted(range(len(L_)), key=lambda i: -L_[i][3] * L_[i][4] * L_[i][5])
    for i in range(n):
        q = L_[big[i % len(big)]]
        a = i * 2.399963 + seed
        base = np.array((math.cos(a) * spread * rng.uniform(0.3, 1.0), math.sin(a) * spread * rng.uniform(0.3, 1.0), -0.05))
        goal = q[:3] + np.array((math.cos(a) * q[3] * 0.38, math.sin(a) * q[4] * 0.38, q[5] * rng.uniform(0.15, 0.45)))
        rr = r * rng.uniform(0.7, 1.15)
        P = [base, base * 0.75 + goal * 0.25 + np.array((rng.uniform(-0.04, 0.04), rng.uniform(-0.04, 0.04), 0.06)), base * 0.42 + goal * 0.58 + np.array((rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05), 0.0)), goal]
        rad = [rr * 1.35, rr * 1.02, rr * 0.8, rr * 0.35]
        kids = sorted((sh for sh in shoots if sh.layer < 2), key=lambda sh: float(np.linalg.norm(sh.p - goal)))[4:40]
        picks = [kids[rng.randrange(len(kids))] for _ in range(6)] if kids else []
        if lod == 2:
            if i < 3:
                b.tube([P[0], P[2]], [rad[0], rad[2]], 3, bark)
            continue
        b.tube(P, rad, 7 if lod == 0 else 4, bark, wrap=1.0 if rr > 0.018 else 0.6)
        for k, sh in enumerate(picks[: 6 if lod == 0 else 2]):
            s0 = P[2] * (1 - fork * k / 6) + P[3] * (fork * k / 6)
            e = sh.p
            m = (s0 + e) / 2 + np.array((rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03), -0.04))
            if lod == 0:
                b.tube([s0, m, e], [rr * 0.50, rr * 0.36, 0.0032], 4, bark, wrap=0.4)
            else:
                b.ribbon(s0, e, rr * 0.9, 0.006, np.array((0, -1.0, 0)), bark=bark)


def flower_head(b, sh, k, lod):
    """Cluster of oleander flowers on the end of a shoot: two bent pictures that cross, so that it is round from every side."""
    c = cells()["oleander_fl"]
    ax = unit(sh.R[:, 1] + Z * 0.3)
    p = sh.p + sh.R[:, 1] * 0.19 * sh.s
    cx, cy = (c.window[0] + c.window[2]) / 2, (c.window[1] + c.window[3]) / 2
    out = unit(np.array((sh.p[0], sh.p[1], 0.25)))
    lie = np.array((-out[1], out[0], 0.0))
    for j, n in enumerate((unit(out * 0.95 + lie * 0.55 + Z * 0.35), unit(out * 0.55 - lie * 0.9 + Z * 0.30), unit(Z * 1.0 + out * 0.45))[: 3 if lod == 0 else 1]):
        F = rot_z(frame_of(unit(np.cross(n, (0.2, 0.1, 1))), n), k * 1.7 + j)
        s = (0.98, 0.90, 0.80)[j] * (1.0 if lod < 2 else 1.4)
        b.card("oleander_fl", p + n * 0.034 - (F[:, 0] * cx + F[:, 1] * cy) * s, F, s, (1, 0.55, 1, PC.phase(k, j)), warp=0.16, flip=j == 1)


# ---------------------------------------------------------------- shrubs on canes: aoki, yatsude, nandina

def palm(b, name, p, R, s, droop, col, lod):
    """A lobed leaf as an umbrella round the end of its stalk: eight triangles, the rim hangs."""
    c = cells()[name]
    x0, y0, x1, y1 = c.window
    if lod:
        b.card(name, p, R, s, col, warp=droop * 0.30)
        return
    rim = [(x0, 0.35 * y1), (x0, y0), (0.0, y0), (x1, y0), (x1, 0.35 * y1), (x1 * 0.62, y1), (0.0, y1), (x0 * 0.62, y1)]
    P = [p]
    UV = [c.uv(0, 0)]
    for x, y in rim:
        r = math.hypot(x, y) * (1.0 if y > 0 else -0.45)                                        # the front lobes hang, the ones beside the stalk stand up a little: a full hand from every side
        P.append(p + (R[:, 0] * x + R[:, 1] * y) * (s * math.cos(droop * 0.6)) - R[:, 2] * (r * s * math.sin(droop) * (0.8 + 0.4 * (x * 31 % 1))))
        UV.append(c.uv(x, y))
    i = [b.mb.v(q) for q in P]
    UV = [(u + 1, v) for u, v in UV]
    M = [tuple(R[:, 2])] + [tuple(unit(R[:, 2] + (R[:, 0] * x + R[:, 1] * y) * (0.55 / max(x1, y1)) * (0.4 + droop))) for x, y in rim]                # a shallow dish turned over: every lobe looks its own way
    for k in range(8):
        j = 1 + k, 1 + (k + 1) % 8
        b.mb.face([i[0], i[j[0]], i[j[1]]], [UV[0], UV[j[0]], UV[j[1]]], b.mat, [M[0], M[j[0]], M[j[1]]], [col] * 3)


def press(mb, H, near=0.31, over=0.46):
    """The plant leans on the garden face of a wall in front of it (-y): below the coping nothing goes further than near, above it the leaves hang out over the coping."""
    for i, (x, y, z) in enumerate(mb.co):
        lim = near + (over - near) * smooth(H - 0.30, H - 0.18, z)
        if y < -lim:
            mb.co[i] = (x, -lim + 0.12 * (y + lim), z)


def canes(species, H, R, n, forks=2, shoot=("aoki_f0",), s=(0.85, 1.1), low=0.35, depth=1.0, seed=0, lean=0.0, r=0.010, wall=False):
    """Aoki and yatsude: green canes from one foot, forked near the top, a whorl of leaves on every end, older leaves further down, bare below. depth = squeeze across the wall."""
    def build(mb, rng, lod):
        b = Body(mb, lod, LEAF)
        ends = []
        for i in range(n):
            a = i * 2.399963 + seed
            u = math.sqrt((i + 0.5) / n)
            foot = np.array((math.cos(a) * 0.10 * R, math.sin(a) * 0.10 * R * depth, -0.04))
            h = H * (1 - (0.09 if wall else 0.42) * u * u) * rng.uniform(0.88 if wall else 0.86, 1.0) - 0.10      # behind a wall only the uppermost hand or two are seen: all canes reach up there, side by side
            tip = np.array((math.cos(a) * R * (0.98 if wall else 0.74) * u + lean * h, math.sin(a) * R * 0.74 * u * depth, h))
            mid = foot * 0.45 + tip * 0.55 + np.array((0, 0, -0.10 * h)) - np.array((math.cos(a), math.sin(a) * depth, 0)) * 0.05 * R
            k0 = foot * 0.75 + tip * 0.25 - np.array((math.cos(a), math.sin(a) * depth, 0)) * 0.06 * R
            o_ = random.Random("bend:%s:%d:%d" % (species, seed, i))                             # no cane is a straight spoke
            k0 = k0 + np.array((o_.uniform(-0.045, 0.045), o_.uniform(-0.035, 0.035) * depth, 0.0))
            mid = mid + np.array((o_.uniform(-0.040, 0.040), o_.uniform(-0.030, 0.030) * depth, 0.0))
            rr = r * rng.uniform(0.8, 1.2) * (H / 1.7)
            sides = {0: 6, 1: 4, 2: 3}[lod]
            pts, rad = [foot, k0, mid, tip], [rr * 1.3, rr * 1.1, rr, rr * 0.7]
            if lod == 2:
                if i % 2 == 0:
                    b.ribbon(foot, tip, rr * 4, rr * 2.5, np.array((0, -1.0, 0)), bark="bark_cane" if species != "yatsude" else "bark_grey", half=0 if species != "yatsude" else None)
            else:
                b.tube(pts, rad, sides, "bark_cane" if species != "yatsude" else "bark_grey", wrap=0.9, half=0 if species != "yatsude" else None)
            d0 = unit(tip - mid)
            ends.append((tip, d0, 1.0, i, 0))
            m = forks
            for k in range(m):
                f = rng.uniform(0.30, 0.85)
                g = rng.uniform(0, 6.283)
                p0 = mid * (1 - f) + tip * f
                d = unit(np.array((math.cos(g), math.sin(g) * depth, 0)) * 0.75 + Z * rng.uniform(0.6, 1.1))
                ln = rng.uniform(0.12, 0.30) * H / 1.7
                e = p0 + d * ln
                if lod < 2:
                    if lod == 0:
                        b.tube([p0, e], [rr * 0.7, rr * 0.55], 5, "bark_cane" if species != "yatsude" else "bark_grey", wrap=0.7, half=0 if species != "yatsude" else None)
                    else:
                        b.ribbon(p0, e, rr * 1.5, rr * 1.1, np.array((0, -1.0, 0)), bark="bark_cane", half=0)
                ends.append((e, unit(d + Z * 0.5), rng.uniform(0.80, 1.0), i, k + 1))
            for q_ in range(2):                                                                 # last year's leaves lower on the shoot
                f = 0.62 - 0.30 * q_ + rng.uniform(-0.08, 0.08)
                g = rng.uniform(0, 6.283)
                if species != "yatsude":
                    ends.append((mid * (1 - f) + tip * f, unit(np.array((math.cos(g), math.sin(g) * depth, 0.9)) * 0.5 + (tip - mid) / np.linalg.norm(tip - mid)), 0.92, i, 7 + q_))
            if rng.random() < low:                                                              # one older whorl on the bare part
                f = rng.uniform(0.0, 0.3)
                g = rng.uniform(0, 6.283)
                ends.append((mid * (1 - f) + tip * f, unit(np.array((math.cos(g), math.sin(g) * depth, 0.35))), 0.8, i, 9))
        r2 = random.Random("%s:%s:%d:%d" % (species, H, seed, 0))
        for j, (e, d, sz, i, k) in enumerate(ends):
            sc = sz * r2.uniform(*s)
            if lod == 2 and species == "aoki" and j % 5 in (1, 3):
                continue
            if lod == 2 and species == "yatsude" and (k in (2, 9) or j % 4 == 1):
                continue
            if species == "yatsude":
                nl = 10 if k == 0 else 7
                for m in range(nl):
                    t = m / max(1, nl - 1)
                    a = m * 2.399963 + j
                    sd = unit(np.cross(d, (0.2, 0.3, 1.0))); fr = np.cross(sd, d)
                    ro = sd * math.cos(a) + fr * math.sin(a)
                    el = 1.52 - 0.95 * t
                    v = unit(d * math.cos(el) + ro * math.sin(el) + Z * 0.10)
                    ln = (0.36 - 0.20 * t) * sc * r2.uniform(0.80, 1.15)
                    p0 = e - d * (0.10 * (1 - t))
                    q = p0 + v * ln - Z * 0.05 * ln
                    up = unit(Z * 1.0 + np.array((ro[0], ro[1], 0.0)) * (0.55 if wall else 0.42) + np.array((r2.gauss(0, 0.14), r2.gauss(0, 0.14), 0)))
                    old = r2.random() < 0.05 and t < 0.4
                    F = frame_of(unit(np.array((v[0], v[1], 0.0)) + np.array((ro[0], ro[1], 0.0)) * 0.2 - Z * 0.10), up)
                    ph = PC.phase(j, m)
                    wd = 0.45 * smooth(0.2, 1.0, e[2] / H)
                    if lod == 1 and m % 4 == 3:
                        continue
                    if lod == 0 or lod == 1 and m % 2 == 0:
                        b.ribbon(p0, q, 0.0092 * sc, 0.0062 * sc, unit(np.cross(v, sd) + Z * 0.3), bark="bark_cane", half=0, col=(1, 1 - 0.6 * wd, 1, ph))
                    if lod == 2 and m % 3 == 1:
                        continue
                    palm(b, ("yatsude_g", "yatsude_a", "yatsude_b", "yatsude_g", "yatsude_a")[(m + 2 * j) % 5], q, F, sc * (1.46 - 0.62 * t) * (1.0, 1.20 if wall else 1.26, 1.86 if wall else 2.02)[lod], r2.uniform(0.06, 0.34), (1, 1 - wd, 0.25 if old else r2.uniform(0.88, 1.0), ph), lod)
                continue
            name = shoot[(i * 5 + k) % len(shoot)]
            t = TX.SHOOTS[name]
            N = unit(np.array((e[0], e[1], 0.0)) + np.array((0.001, -0.02, 0.25)))
            ax = unit(d + np.array((r2.gauss(0, 0.12), r2.gauss(0, 0.12), 0)))
            sh = S(name, e - ax * t.twig[-1][1] * sc * 0.8, ax, N, sc, wind=0.45 * smooth(0.2, 1.0, e[2] / H), dry=1.0, ph=(j, j * 3), roll=r2.uniform(0, 6.28), u=r2.random())
            if lod == 0:
                emit_leaves(b, sh, r2, twig=0.04, rank=near_(e) + 0.35 * float(np.linalg.norm(e[:2])) / R)
            else:
                if lod == 2:
                    sh.p = sh.p - ax * 0.45 * t.twig[-1][1] * sc                                  # larger pictures, same outline
                emit_card(b, sh, s=(1.0 if wall else 1.03) if lod == 1 else 1.58, warp=0.16)
                if lod == 1:
                    R0 = sh.R
                    sh.R = frame_of(ax, np.cross(ax, R0[:, 2]))
                    emit_card(b, sh, s=0.70 if wall else 0.84, warp=0.16)
        if lod == 0:
            foot_litter(b, r2, 1.3 * R, 1.3 * R * depth, "aoki_s", 9, 0.9)
        if lod == 0:
            b.flush(7950, 0.55)
        if wall:
            press(mb, H)
        PC.openness(mb, bend=0.35, reach=0.60, rays=36 if lod == 0 else 30, top=88)
        if wall:
            lift(mb, 0.75)
        deepen(mb, 0.30 if wall else 0.50)
    return build


def nandina(H, R, n, fruit=3, seed=0, depth=1.0, wall=False):
    """Unbranched brown canes, bare below; a tuft of compound leaves on each: flat plates of small leaflets one over the other; green panicles in August."""
    def build(mb, rng, lod):
        b = Body(mb, lod, LEAF)
        r2 = random.Random("nandina:%d:%d" % (seed, 1))
        for i in range(n):
            a, u = i * 2.399963 + seed, math.sqrt((i + 0.5) / n)
            h = H * (1 - (0.12 if wall else 0.45) * u) * rng.uniform(0.86 if wall else 0.82, 1.0) - 0.12
            foot = np.array((math.cos(a) * 0.14 * u, math.sin(a) * 0.12 * u * depth, -0.04))
            tip = np.array((math.cos(a) * R * (0.66 if wall else 0.45) * u, math.sin(a) * R * 0.45 * u * depth, h))
            mid = (foot + tip) / 2 + np.array((rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03), 0))
            lean_, kink = r2.uniform(0, 6.283), r2.uniform(0.025, 0.060)                          # canes lean, straighten up again and kink where a leaf fell: no spokes of an umbrella
            low_ = foot * 0.74 + tip * 0.26 + np.array((math.cos(lean_), math.sin(lean_) * depth, 0.0)) * kink
            mid = mid - np.array((math.cos(lean_), math.sin(lean_) * depth, 0.0)) * kink * 0.45
            rr = rng.uniform(0.0055, 0.0075)
            if lod < 2:
                b.tube([foot, low_, mid, tip] if lod == 0 else [foot, low_, tip], [rr * 1.25, rr * 1.05, rr, rr * 0.8] if lod == 0 else [rr * 1.2, rr, rr * 0.8], {0: 6, 1: 4}[lod], "bark_cane", wrap=1.0, half=1)
                if lod == 0:                                                                       # the brown sheaths of fallen leaves stand off the cane
                    for q_ in range(3):
                        f_ = r2.uniform(0.25, 0.95)
                        c_ = low_ * (1 - f_) + mid * f_ if q_ else foot * (1 - f_) + low_ * f_
                        o_ = r2.uniform(0, 6.283)
                        ov = np.array((math.cos(o_), math.sin(o_), 0.0))
                        b.ribbon(c_ + ov * rr * 0.7, c_ + ov * (rr + 0.012) + Z * 0.032, 0.0080, 0.0022, ov, bark="bark_cane", half=1)
            elif i % 2 == 0:
                b.ribbon(foot, tip, rr * 4, rr * 3, np.array((0, -1.0, 0)), bark="bark_cane", half=1)
            nl = rng.randint(10, 12)
            for k in range(nl):
                t = k / (nl - 1)
                g = k * 2.399963 + i * 1.3
                out = np.array((math.cos(g), math.sin(g) * (0.55 + 0.45 * depth), 0.0))
                p0 = tip - Z * (0.40 * (1 - t) * (H / 1.9))
                rise = 0.25 + 0.75 * t
                ln = R * rng.uniform(0.46, 0.66) * (1 - 0.30 * t)
                v = unit(out + Z * rise)
                e = p0 + v * ln - Z * 0.05
                m = (p0 + e) / 2 + Z * 0.03
                red = r2.random() < 0.10
                if lod == 2 and k % 7 == 2:
                    continue
                young = t > 0.8
                wd = 0.25 + 0.35 * t
                sidew = unit(np.cross(Z, out))
                if lod < 2:
                    for (q0, q1, w0, w1) in ((p0, m, 0.0052, 0.0040), (m, e, 0.0040, 0.0026)):
                        b.ribbon(q0, q1, w0, w1, unit(np.cross(q1 - q0, sidew) + sidew * 0.4), bark="bark_cane", half=1, col=(1, 1 - 0.4 * wd, 1, PC.phase(i, k)))
                parts = [(0.34, 1), (0.36, -1), (0.55, 1), (0.57, -1), (0.76, 1), (0.78, -1), (0.92, 0), (1.12, 0)] if lod == 0 else [(0.46, 1), (0.62, -1), (0.94, 0)] if lod == 1 else [(0.62, 0)]
                for j, (f, sd) in enumerate(parts):
                    q = p0 * (1 - f) ** 2 + 2 * f * (1 - f) * (2 * m - (p0 + e) / 2) + e * f * f
                    vv = unit(out * (1.0 if sd == 0 else 0.42) + sidew * sd * 0.95 + Z * (0.10 - 0.25 * f) + np.array((r2.gauss(0, 0.08), r2.gauss(0, 0.08), r2.gauss(0, 0.08))))
                    up = unit(Z + np.array((r2.gauss(0, 0.20), r2.gauss(0, 0.20), 0)))
                    sc = (1.22 if sd == 0 else 1.05) * (1.18 - 0.28 * f) * r2.uniform(0.85, 1.12) * (1.30, 1.70, 3.30)[lod] * (H / 1.6) ** 0.5
                    F = frame_of(vv, up)
                    col = (1, 1 - wd, 0.35 if red else (1.0 if not young else 0.90), PC.phase(i * 3 + k, k * 5 + j))
                    c = cells()["nandina_p%d" % (j % 2)]
                    x0, y0, x1, y1 = c.window
                    # bent over the middle: the outer half hangs, both halves tilt
                    mb_ = b.mb
                    dr = r2.uniform(0.15, 0.45)
                    rows = [(y0, 0.0), ((y0 + y1) / 2, 0.0), (y1, dr)]
                    P, UV = [], []
                    for y, dd in rows:
                        for x in (x0, x1):
                            P.append(q + (F[:, 0] * x + F[:, 1] * y) * sc - F[:, 2] * sc * (dd * 0.09 + abs(x) * 0.18))
                            UV.append(c.uv(x, y))
                    ii = [mb_.v(z_) for z_ in P]
                    nn = tuple(F[:, 2])
                    fs = ((0, 1, 3), (0, 3, 2), (2, 3, 5), (2, 5, 4)) if lod == 0 else ((0, 1, 5), (0, 5, 4))
                    for ff in fs:
                        mb_.face([ii[z_] for z_ in ff], [UV[z_] for z_ in ff], b.mat, nn, [col] * 3)
            if i % max(1, n // max(1, fruit)) == 1 and fruit:
                ax = unit(np.array((math.cos(a), math.sin(a) * depth, 0)) * 0.55 + Z)
                for j in range(2 if lod < 2 else 1):
                    X = unit(np.cross(ax, (math.cos(j * 1.57), math.sin(j * 1.57), 0.1)))
                    b.card("berries", tip, np.stack([X, ax, np.cross(X, ax)], 1), 1.15 if lod < 2 else 1.3, (1, 0.6, 1, PC.phase(i, 14)))
        if lod == 0:
            foot_litter(b, r2, R, R, "nandina_s", 16, 1.0)
        if lod == 0:
            b.flush(7950)
        if wall:
            press(mb, H)
        PC.openness(mb, bend=0.30, reach=0.50, rays=36 if lod == 0 else 30, top=86)
        deepen(mb, 0.55 if lod < 2 else 0.80)
    return build


# ---------------------------------------------------------------- the list

PIECES = [
    PC.Piece("Tree_Hedge", "hedge", hedge("photinia", "full", 0), "shrub", note="photinia (red robin), 1.35 m along X for a pitch of 1.2 m; red regrowth seven weeks after the June cut"),
    PC.Piece("Tree_Hedge_B", "hedge", hedge("photinia", "thin", 0), "shrub", note="photinia with a place one can look through"),
    PC.Piece("Tree_Hedge_C", "hedge", hedge("photinia", "dead", 0), "shrub", note="photinia, one plant died"),
    PC.Piece("Tree_Hedge_D", "hedge", hedge("photinia", "loose", 0), "shrub", note="photinia, cut once less: long red shoots"),
    PC.Piece("Tree_Hedge_E", "hedge", hedge("box", "full", 0), "shrub", note="inutsuge (Japanese holly), clean cut"),
    PC.Piece("Tree_Hedge_F", "hedge", hedge("box", "thin", 0), "shrub", note="inutsuge with a thin place"),
    PC.Piece("Tree_Hedge_G", "hedge", hedge("box", "loose", 0), "shrub", note="inutsuge, regrown"),
    PC.Piece("Tree_Hedge_H", "hedge", hedge("camellia", "full", 0), "shrub", note="sasanqua hedge"),
    PC.Piece("Tree_Hedge_I", "hedge", hedge("camellia", "dead", 0), "shrub", note="sasanqua, one plant died"),
    PC.Piece("Tree_Hedge_J", "hedge", hedge("camellia", "loose", 0), "shrub", note="sasanqua with a fringe of uncut shoots"),
    PC.Piece("Tree_Hedge_K", "hedge", hedge("privet", "full", 0), "shrub", note="privet"),
    PC.Piece("Tree_Hedge_L", "hedge", hedge("privet", "loose", 0), "shrub", note="privet, shaggy"),
    PC.Piece("Tree_Hedge_M", "hedge", hedge("photinia", "full", 5, span=(-LONG / 2, 0.11)), "shrub", note="photinia, 0.8 m: the end of a hedge beside a door (v_hedge_010)"),
    PC.Piece("Tree_Hedge_N", "hedge", way_through, "shrub", height=1.36, note="no hedge: three slabs to a door and two stumps (v_hedge_011)"),
]

P_ = PC.Piece
PIECES += [
    P_("Tree_JuniperColumn", "juniper_column", juniper(2.70, 0.62, 0.12, style="cushion", seed=0), "shrub", note="Kaizuka, shorn in June: cushions with black gaps"),
    P_("Tree_JuniperColumn_B", "juniper_column", juniper(3.00, 0.48, 0.42, seed=1, twist=2.6), "shrub", note="narrow, open foot with the twisted stem, long flames"),
    P_("Tree_JuniperColumn_C", "juniper_column", juniper(2.45, 0.56, 0.16, dead=(-1.35, 1.35, 1.95), waist=0.08, seed=2), "shrub", note="the half dead one: grey stubble on the side that was cut back, green cap"),
    P_("Tree_JuniperColumn_D", "juniper_column", juniper(3.15, 0.54, 0.18, lean=(0.045, 0.0), seed=3, twist=1.7), "shrub", note="tall, leans to the light"),
    P_("Tree_JuniperColumn_E", "juniper_column", juniper(2.25, 0.55, 0.10, style="cushion", needle=0.16, seed=4), "shrub", note="the replanted one: small, prickly shoots after a hard cut"),
    P_("Tree_PineNiwaki", "pine_niwaki", pine(3.2, 1.3, [(0, 0, -0.08, 0.115), (0.07, 0.02, 0.30, 0.100), (0.24, 0.05, 0.85, 0.088), (0.10, 0.02, 1.45, 0.074), (-0.12, -0.04, 1.95, 0.060), (-0.02, 0.0, 2.45, 0.046), (0.05, 0.02, 2.88, 0.030)],
                                              [(0.95, 0.15, 0.72, 0.10, 0.44), (1.30, 2.55, 0.86, 0.02, 0.46), (1.42, 4.45, 0.62, 0.05, 0.36), (1.86, 3.35, 0.60, 0.08, 0.38), (1.98, 0.55, 0.66, 0.05, 0.37), (2.32, 5.30, 0.46, 0.06, 0.31), (2.42, 1.90, 0.48, 0.05, 0.31)],
                                              0.40, seed=0), "shrub", note="black pine in clouds, S-shaped trunk"),
    P_("Tree_PineNiwaki_B", "pine_niwaki", pine(2.75, 1.3, [(0, 0, -0.08, 0.105), (-0.10, 0.0, 0.25, 0.094), (-0.27, 0.03, 0.70, 0.082), (-0.18, 0.05, 1.15, 0.070), (0.06, 0.0, 1.55, 0.057), (0.15, -0.03, 2.00, 0.043), (0.06, 0.0, 2.42, 0.028)],
                                                [(0.80, 3.05, 0.78, -0.12, 0.45), (1.22, 0.70, 0.90, -0.05, 0.46), (1.18, 4.75, 0.60, 0.04, 0.35), (1.62, 5.80, 0.66, 0.06, 0.38), (1.72, 2.70, 0.62, 0.05, 0.36), (2.05, 1.20, 0.46, 0.05, 0.30)],
                                                0.38, seed=1, prop=True), "shrub", note="low, a long arm on a pole"),
    P_("Tree_PineNiwaki_C", "pine_niwaki", pine(3.0, 1.3, [(0, 0, -0.08, 0.125), (0.02, 0.05, 0.28, 0.105), (-0.06, 0.16, 0.80, 0.090), (-0.20, 0.10, 1.30, 0.076), (-0.10, -0.08, 1.80, 0.060), (0.08, -0.06, 2.25, 0.045), (0.10, 0.0, 2.68, 0.030)],
                                                [(0.70, 5.20, 0.70, 0.12, 0.40), (1.05, 3.60, 0.80, -0.02, 0.44), (1.35, 0.90, 0.82, 0.02, 0.46), (1.70, 4.60, 0.60, 0.06, 0.36), (1.95, 2.70, 0.56, 0.06, 0.34), (2.20, 0.10, 0.50, 0.06, 0.33), (2.35, 4.0, 0.40, 0.08, 0.27)],
                                                0.36, seed=2), "shrub", note="seven clouds, old thick foot"),
    P_("Tree_Shrub", "shrub", bush("osmanthus", 2.35, [(0, 0, 1.36, 0.92, 0.88, 0.92), (0.18, -0.12, 0.80, 0.78, 0.74, 0.58), (-0.20, 0.10, 1.70, 0.60, 0.62, 0.55)], 10.6, 72, ("osmanthus_f0",), ("osmanthus_t0",), regrow=34, sink=0.10, s=(1.00, 1.28), rough=0.05,
                                   stems=3, stem_r=0.030, core=12, core_s=1.0, litter="osmanthus_s", zmin=0.20, gap=0.06, spread=0.16, seed=0), "shrub", note="kinmokusei, once shorn to an egg, shaggy again"),
    P_("Tree_Shrub_B", "shrub", bush("camellia", 2.30, [(0.12, 0, 1.40, 0.80, 0.76, 0.82), (-0.32, 0.10, 0.92, 0.64, 0.62, 0.60), (0.40, -0.14, 0.82, 0.58, 0.58, 0.52)], 17.0, 88, ("camellia_f0", "camellia_f1"), ("camellia_t0",), regrow=46, sink=0.08, s=(1.12, 1.52),
                                     rough=0.09, stems=5, stem_r=0.026, core=11, core_s=0.90, litter="camellia_s", zmin=0.20, gap=0.12, seed=1), "shrub", note="sasanqua, loose, thin on one side"),
    P_("Tree_Shrub_C", "shrub", bush("camellia", 2.40, [(0, 0.05, 1.56, 0.86, 0.84, 0.80), (0.26, -0.22, 1.08, 0.70, 0.62, 0.50), (-0.30, 0.10, 1.05, 0.60, 0.58, 0.46)], 20, 58, ("camellia_f0", "camellia_f1"), ("camellia_t0",), regrow=24, sink=0.09, s=(1.5, 1.9), rough=0.09,
                                     stems=3, stem_r=0.040, core=10, core_s=1.0, litter="camellia_s", zmin=0.52, gap=0.12, spread=0.07, seed=2), "shrub", note="tsubaki: small tree with pale stems, bare to the knee"),
    P_("Tree_Shrub_D", "shrub", bush("privet", 2.30, [(0, 0, 1.36, 0.82, 0.80, 0.82), (-0.30, 0.12, 0.92, 0.66, 0.62, 0.62), (0.40, 0.0, 0.78, 0.60, 0.60, 0.55)], 6.4, 160, ("privet_f0",), ("privet_t0",), regrow=60, sink=0.06, s=(1.15, 1.55), rough=0.12,
                                     stems=6, stem_r=0.020, bark="bark_twig", core=11, core_s=0.90, litter="privet_a", zmin=0.16, gap=0.12, wind=0.65, seed=3), "shrub", note="privet run wild"),
    P_("Tree_Shrub_E", "shrub", canes("yatsude", 2.05, 1.15, 13, forks=2, seed=0, r=0.013, low=1.0), "shrub", note="yatsude (fatsia): umbrellas of lobed leaves"),
    P_("Tree_Shrub_F", "shrub", canes("aoki", 1.95, 1.15, 24, forks=3, shoot=("aoki_f0",), seed=1, s=(1.25, 1.65), low=0.9), "shrub", note="aoki of the wood's edge, black tips"),
    P_("Tree_Shrub_G", "shrub", bush("oleander", 2.60, [(0, 0, 1.70, 0.76, 0.72, 0.80), (0.36, -0.16, 1.05, 0.62, 0.60, 0.72), (-0.38, 0.12, 1.08, 0.62, 0.58, 0.74)], 8.6, 108, ("oleander_f0",), ("oleander_f0",), regrow=20, sink=0.14, s=(0.95, 1.3), rough=0.12,
                                     stems=9, stem_r=0.016, core=9, core_s=0.85, litter="oleander_s", zmin=0.24, gap=0.12, up=0.9, wind=0.7, spread=0.22, seed=4, flowers=34), "shrub", note="oleander in flower"),
    P_("Tree_Shrub_H", "shrub", nandina(2.10, 0.95, 15, fruit=4, seed=0), "shrub", note="nandina with green panicles"),
    P_("Tree_Shrub_I", "shrub", bush("azalea", 1.60, [(0, 0, 0.74, 1.02, 0.96, 0.78), (0.42, 0.22, 0.86, 0.66, 0.62, 0.62), (-0.46, -0.12, 0.70, 0.66, 0.70, 0.62)], 6.2, 130, ("azalea_f0", "azalea_f0", "azalea_f1"), ("azalea_t0",), regrow=52, sink=0.035, s=(1.45, 1.95), rough=0.05,
                                     stems=9, stem_r=0.013, bark="bark_twig", core=11, core_s=0.85, litter="azalea_s", zmin=0.12, gap=0.10, up=0.7, spread=0.30, seed=5), "shrub", note="oomurasaki azalea, wide and round, seven weeks after the cut: for the low places of the layout"),
]
# behind walls (places below): round and narrow, 0.45 m of free earth, dense at the top because 0.1 to 0.4 m of them show over the wall
PIECES += [
    P_("Plant_Aoki", None, canes("aoki", 1.80, 0.58, 17, forks=3, shoot=("aoki_f0",), seed=2, s=(0.95, 1.25), low=0.3, wall=True), "shrub", note="aoki behind a wall; its front leans on the wall"),
    P_("Plant_Aoki_B", None, canes("aoki", 1.80, 0.58, 17, forks=3, shoot=("aoki_v0", "aoki_v0", "aoki_f0"), seed=3, s=(0.95, 1.25), low=0.3, wall=True), "shrub", note="the same with gold dust"),
    P_("Plant_Aoki_C", None, canes("aoki", 1.75, 0.60, 14, forks=4, shoot=("aoki_f0",), seed=5, s=(1.0, 1.3), low=0.6, wall=True), "shrub"),
    P_("Plant_Yatsude", None, canes("yatsude", 1.85, 0.56, 9, forks=2, seed=4, r=0.012, low=0.5, s=(0.75, 1.0), wall=True), "shrub", note="fatsia behind a wall"),
    P_("Plant_Yatsude_B", None, canes("yatsude", 1.80, 0.58, 11, forks=1, seed=6, r=0.012, low=0.7, s=(0.80, 1.05), wall=True), "shrub"),
    P_("Plant_Yatsude_C", None, canes("yatsude", 1.85, 0.56, 7, forks=3, seed=9, r=0.013, low=0.6, s=(0.75, 1.05), wall=True), "shrub"),
    P_("Plant_Nandina", None, nandina(1.95, 0.68, 13, fruit=3, seed=2, wall=True), "shrub", note="nandina at a corner of a wall"),
]
HEDGES = [p.name for p in PIECES if p.kind == "hedge"]
SHRUBS = [p.name for p in PIECES if p.kind == "shrub"]

_PH, _BX, _CA, _PR = HEDGES[0:4], HEDGES[4:7], HEDGES[7:10], HEDGES[10:12]
_WHOLE = HEDGES[0:12]
KINDS = {
    "hedge": {"pieces": HEDGES, "symmetric": _WHOLE, "weights": {"Tree_Hedge_M": 0.02, "Tree_Hedge_N": 0.02}, "turn_by": {"id": {"v_hedge_%03d" % i: 90 for i in range(1, 13)}},          # fill_u2.py gives a hedge the bearing ALONG its boundary, the piece is long across its front
              "by": {"id": {**{"v_hedge_%03d" % i: _BX for i in (2, 3, 4)}, **{"v_hedge_%03d" % i: _PH for i in (5, 6, 9, 12)}, "v_hedge_010": ["Tree_Hedge_M"], "v_hedge_011": ["Tree_Hedge_N"], **{"v_hedge_%03d" % i: _CA for i in (7, 8)}, "v_hedge_001": _PR}}, "note": "1.35 m piece along local X for a pitch of 1.2 m (0.15 m overlap, no joints between pieces of one species); variants 0-3 photinia, 4-6 inutsuge, 7-9 sasanqua, 10-11 privet; M and N only for the back door at (-9, -74.2)"},
    # one species for each of the eight places that are objects (001-014 are drawn by the mound); needs the turn_by / wish lines of variants.py, see results/shrubs.md. Without them the order of the list decides
    "shrub": {"pieces": SHRUBS, "by": {"id": {"v_shrub_015": ["Tree_Shrub_B"], "v_shrub_016": ["Tree_Shrub_H"], "v_shrub_017": ["Tree_Shrub_G"], "v_shrub_018": ["Tree_Shrub"], "v_shrub_019": ["Tree_Shrub_D"],
                                              "v_shrub_020": ["Tree_Shrub_E", "Tree_Shrub_F"], "v_shrub_021": ["Tree_Shrub_C"], "v_shrub_022": ["Tree_Shrub_G"]}}, "note": "kinmokusei, sasanqua, tsubaki, privet, yatsude, aoki, oleander in flower, nandina; scale = height / model_height"},
    "juniper_column": {"pieces": [p.name for p in PIECES if p.kind == "juniper_column"], "scale_clamp": [0.98, 1.02], "note": "five plants of their own height (2.25-3.15 m) and width; the third one is half dead"},
    "pine_niwaki": {"pieces": ["Tree_PineNiwaki", "Tree_PineNiwaki_B", "Tree_PineNiwaki_C"]},
}


# ---------------------------------------------------------------- places outside the layout

def places(lay):
    """The shrubs that nature_border.py put behind walls, on their spots and at their heights (pl_spots.shrub_spots): one tenth to four tenths of a metre over the wall. Every fifth aoki is a nandina."""
    import pl_spots as SP
    pool = {"aoki": ("Plant_Aoki", "Plant_Aoki_B", "Plant_Aoki_C", "Plant_Nandina"), "yatsude": ("Plant_Yatsude", "Plant_Yatsude_B", "Plant_Yatsude_C")}
    with open(os.path.join(HERE, "kit", FAMILY + ".json"), encoding="utf-8") as f:
        kit = json.load(f)["kit"]
    done, rows = [], []
    for s in SP.shrub_spots(lay):
        rng = s.rng("shrub")
        w = np.array(s.away)
        need = 0.37 - SP.reach(s, math.atan2(-w[1], -w[0]))                                     # to the wall; the old cards were cut there, a kit piece moves into the garden
        room = SP.reach(s, math.atan2(w[1], w[0])) - 0.25
        q = np.array((s.x, s.y)) + w * min(max(0.0, need), max(0.0, room))
        yaw = math.degrees(math.atan2(-w[0], -w[1])) + rng.uniform(-9, 9)                       # its front (the pressed side) to the wall
        best = None
        for piece in pool[s.kind]:
            c = 0.25 * rng.random() + (0.45 if piece == "Plant_Nandina" else 0.0)
            for p2, q2 in done:
                d = math.hypot(*(q - q2))
                if d < 8.0 and p2 == piece:
                    c += 2.0 * (1.0 - d / 8.0) + 1.0
            if best is None or c < best[0]:
                best = (c, piece)
        piece = best[1]
        done.append((piece, q))
        rows.append((piece, float(q[0]), float(s.z), float(q[1]), yaw, min(1.16, s.h / kit.get(piece, {"model_height": 1.75})["model_height"])))
    return rows
