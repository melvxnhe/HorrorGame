"""pl_flowers.py - plant family FLOWERS (asset quality update; orders/flowers.md): flower beds, sunflowers, front-garden mixes, the ring at the willow, single garden plants.

How it works. Every plant is first a skeleton (Plant: stems, leaves, heads, each with all its numbers), drawn from its own seed; then it is emitted for a level:
  level 0  stems as three-sided tubes, every leaf a folded, drooping sheet cut to its outline, petals one by one, cups, tubes, stamens
  level 1  the same plant with 55 % of the leaves (a little larger), each one kite, heads as one domed disc with the photographed head on it
  level 2  two crossed cards per plant with the photographed plant (cells im_*, made by tex_flowers.py out of the level 0 meshes of this file)
Pictures: tex_flowers.py, set Flowers; every leaf and petal lies flat in its cell, foot at x = 0, y = 0. One leaf material for everything = one draw call; soil and edging are two more.
Botany and shares of the states (bud, open, tired, brown) on the 15th of August: research/flowers_pots_crops.md chapters 2, 3, 6, 8. Imported by the pots builder: marigold(), vinca(), ... take
an Out and a place; see `Out` and `PLANT_KINDS`.
"""
import math
import os
import random

import numpy as np

import pl_common as PC
import atlas as A

FAMILY = "flowers"
SET = "Flowers"
MAT = PC.leaf_material("IW_Plant_Flowers", SET, trans=0.75, gloss=0.42, bump=1.0, sway=0.022, flutter=0.006, under=0.35, dust=0.10, variation=0.35, inside=0.34, facet=0.55, give=0.05)
CONCRETE = PC.plain_material("IW_Plant_BedConcrete", (0.80, 0.79, 0.74), PC.TEX + "/Streets_Concrete/Streets_Concrete_Color.png", smooth=0.05, tiling=(1.0, 1.0))
BRICK = PC.plain_material("IW_Plant_BedBrick", (0.74, 0.44, 0.34), PC.TEX + "/Streets_Concrete/Streets_Concrete_Color.png", smooth=0.05, tiling=(1.4, 1.4))
WOOD = PC.plain_material("IW_Plant_BedWood", (0.62, 0.56, 0.48), PC.TEX + "/Streets_Fill_Wood/Streets_Fill_Wood_Color.png", smooth=0.08)
PLASTIC = PC.plain_material("IW_Plant_BedPlastic", (0.72, 0.72, 0.67), smooth=0.25)
SOIL, STONE, POLE = "IW_Nature_Soil", "IW_Nature_Stone", "IW_Nature_GardenPole"

_cells = None


def cells():
    global _cells
    if _cells is None:
        _cells = A.load_cells(SET)
    return _cells


# ---------------------------------------------------------------- small vector helpers

def V(*a):
    return np.array(a, float)


def unit(v):
    v = np.asarray(v, float)
    n = math.sqrt(float(v @ v))
    return v / n if n > 1e-9 else V(0, 0, 1)


def out(az, el=0.0):
    c = math.cos(el)
    return V(math.cos(az) * c, math.sin(az) * c, math.sin(el))


def turned(v, axis, a):
    axis = unit(axis)
    return v * math.cos(a) + np.cross(axis, v) * math.sin(a) + axis * float(axis @ v) * (1 - math.cos(a))


UP = V(0, 0, 1)


# ---------------------------------------------------------------- outlines of the cells, as few points as will hold them

# name -> (heights as shares of the length, points per row)
TESS = {"far": ((0, 0.44, 1), (1, 2, 1)), "kite": ((0, 0.44, 1), (1, 3, 1)), "leaf": ((0, 0.30, 0.64, 1), (1, 3, 3, 1)), "big": ((0, 0.16, 0.38, 0.60, 0.82, 1), (1, 3, 3, 3, 3, 1)), "oval": ((0, 0.42, 0.86), (1, 3, 2)), "strip": ((0, 0.52, 1), (2, 2, 2)), "flat": ((0, 1), (2, 2)),
        "petal": ((0, 0.42, 0.76, 1), (1, 3, 3, 3)), "petal2": ((0, 0.60, 1), (1, 3, 3)), "petal1": ((0, 1), (1, 3)), "ray": ((0, 0.35, 0.70, 1), (1, 3, 3, 1)), "ray2": ((0, 0.5, 1), (1, 3, 1)), "cup": ((0, 1), (2, 2)),
        "huge": ((0, 0.12, 0.30, 0.48, 0.66, 0.84, 1), (2, 5, 5, 5, 5, 5, 1))}
_outline = {}


def outline(name, tess):
    """[(y, left, right, number of points)] in metres that hold the leaf of the cell; foot at y0 = 0 (or where the picture begins)."""
    k = (name, tess)
    if k not in _outline:
        c = cells()[name]
        n = len(c.rows)
        st = c.size[1] / n
        ys = np.array([c.window[1] + (i + 0.5) * st for i in range(n)])
        r = np.array(c.rows)
        used = np.flatnonzero(r[:, 1] > r[:, 0])
        y0, y1 = ys[used[0]] - st * 0.5, ys[used[-1]] + st * 0.5
        lo, hi = r[used, 0], r[used, 1]
        yy = ys[used]
        ts, ps = TESS[tess]
        yr = np.array([y0 + (y1 - y0) * t for t in ts])
        if ps[-1] == 1:
            yr[-1] += (y1 - y0) * 0.035
        L_, R_ = np.zeros(len(ts)), np.zeros(len(ts))
        for i, p in enumerate(ps):
            if p == 1:
                m = np.abs(yy - yr[i]) <= (y1 - y0) * 0.05
                L_[i] = R_[i] = float((lo[m] + hi[m]).mean() / 2) if m.any() else 0.0
            else:
                L_[i], R_[i] = np.interp(yr[i], yy, lo), np.interp(yr[i], yy, hi)
        for _ in range(12):                                         # widen the rows until the leaf lies inside
            a, b = np.interp(yy, yr, L_), np.interp(yy, yr, R_)
            for i, p in enumerate(ps):
                if p == 1:
                    continue
                near = np.abs(yy - yr[i]) <= max(yr[min(i + 1, len(yr) - 1)] - yr[i], yr[i] - yr[max(i - 1, 0)]) * 0.62
                if near.any():
                    L_[i] -= max(0.0, float((a - lo)[near].max())) * 0.5
                    R_[i] += max(0.0, float((hi - b)[near].max())) * 0.5
        L_ = np.maximum(L_ - c.size[0] * 0.01, c.window[0])
        R_ = np.minimum(R_ + c.size[0] * 0.01, c.window[2])
        _outline[k] = [(float(y), float(a), float(b), p) for y, a, b, p in zip(yr, L_, R_, ps)]
    return _outline[k]


def length_of(name):
    c = cells()[name]
    return c.window[3]


# ---------------------------------------------------------------- output of one level

class Out:
    """Collects the faces of one level. mb = nature_lib.MB. num(branch) gives running leaf numbers."""

    def __init__(self, mb, lod):
        self.mb, self.lod = mb, lod

    # -- sheets
    def sheet(self, name, p, d, up, s=1.0, tess="leaf", droop=0.4, fold=0.25, twist=0.0, curl=0.0, ph=0.5, dry=1.0, wind=(0.7, 1.0), wide=1.0, mirror=False, start=0.0, solid=True, pivot=None):
        """One leaf or petal: from p along d, upper side to `up`; droop = total bend down along the length (rad), fold = V along the midrib (rad), curl = edges down, twist = turn of the tip."""
        c = cells()[name]
        rows = outline(name, tess)
        d = unit(d)
        n = up - d * float(d @ up)
        n = unit(n) if float(n @ n) > 1e-8 else unit(np.cross(d, V(0.3, 1, 0.2)))
        x = np.cross(d, n)
        y0, y1 = rows[0][0], rows[-1][0]
        pos, prev = np.asarray(p, float) + d * (start * s), y0
        P, U, N, C = [], [], [], []
        lm = y1 - y0
        w0, w1 = wind
        for i, (y, a, b, k) in enumerate(rows):
            t = (y - y0) / lm
            if i:
                tm = ((prev + y) / 2 - y0) / lm
                ang = droop * tm ** 1.2
                pos = pos + (d * math.cos(ang) - n * math.sin(ang)) * ((y - prev) * s)
                prev = y
            ang = droop * t ** 1.2
            nn = n * math.cos(ang) + d * math.sin(ang)
            xx = x
            if twist:
                xx, nn = x * math.cos(twist * t) + nn * math.sin(twist * t), nn * math.cos(twist * t) - x * math.sin(twist * t)
            col = (1.0, 1.0 - (w0 + (w1 - w0) * t), dry, ph)
            rp, ru, rn = [], [], []
            for j in range(k):
                if k == 1:
                    f = 0.0
                    q = (a + b) / 2
                else:
                    f = 2 * j / (k - 1) - 1
                    q = 0.0 if abs(f) < 1e-6 else (-a * f if f < 0 else b * f)
                if k == 2 and fold == 0:
                    q = a if j == 0 else b
                lift = abs(q) * math.sin(fold) - curl * abs(q) * abs(f)
                rp.append(pos + xx * (q * s * wide * math.cos(fold)) + nn * (lift * s))
                uq = c.uv(-q if mirror and -q >= c.window[0] and -q <= c.window[2] else q, y)
                ru.append((min(max(uq[0], c.rect[0]), c.rect[2]), min(max(uq[1], c.rect[1]), c.rect[3])))
                e = math.copysign(math.sin(fold), -f) if abs(f) > 1e-6 else 0.0
                rn.append(tuple(unit(nn + xx * e)))
            P.append(rp), U.append(ru), N.append(rn), C.append([col] * k)
        PC.sheet(self.mb, P, U, MAT, N, C, solid=solid)

    def tube(self, pts, r0, r1, strip=0, sides=3, ph=0.5, wind=(0.0, 0.5), dry=1.0, scale_v=1.0):
        """Stem of a few sides out of the solid strip `stems` (0 green, 1 reddish, 2 bark, 3 red)."""
        box = cells()["stems"].boxes[str(strip)]
        u0, v0, u1, v1 = box[0] + 0.004, box[1] + 0.01, box[2] - 0.004, box[3] - 0.01
        pts = [np.asarray(q, float) for q in pts]
        n = len(pts)
        if sides == 1:                                             # a ribbon that looks to the front: stems of level 1
            P, U, N, C = [], [], [], []
            for i in range(n):
                t = unit(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)])
                x = unit(np.cross(t, V(0.25, -1, 0.15)))
                r, f = r0 + (r1 - r0) * i / (n - 1), i / (n - 1)
                P.append([pts[i] - x * r, pts[i] + x * r])
                U.append([(u0, v0 + (v1 - v0) * f), (u1, v0 + (v1 - v0) * f)])
                N.append([tuple(unit(V(0.1, -0.6, 0.7)))] * 2)
                C.append([(0.6, 1.0 - (wind[0] + (wind[1] - wind[0]) * f), dry, ph)] * 2)
            return PC.sheet(self.mb, P, U, MAT, N, C)
        ref = V(1, 0.2, 0.1)
        rings = []
        ln = 0.0
        for i in range(n):
            t = unit(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)])
            a = unit(ref - t * float(ref @ t))
            ref = a
            b = np.cross(t, a)
            if i:
                ln += float(np.linalg.norm(pts[i] - pts[i - 1]))
            f = i / (n - 1)
            r = r0 + (r1 - r0) * f
            v = v0 + (v1 - v0) * abs(((ln * 4.0 * scale_v) % 2.0) - 1.0)
            ring = []
            for j in range(sides + 1):
                th = 2 * math.pi * j / sides
                e = a * math.cos(th) + b * math.sin(th)
                ring.append((self.mb.v(pts[i] + e * r) if j < sides else ring[0][0], tuple(e), (u0 + (u1 - u0) * j / sides + 1.0, v), (0.6, 1.0 - (wind[0] + (wind[1] - wind[0]) * f), dry, ph)))
            rings.append(ring)
        for i in range(n - 1):
            for j in range(sides):
                q = (rings[i][j], rings[i][j + 1], rings[i + 1][j + 1], rings[i + 1][j])
                self.mb.face([k[0] for k in q], [k[2] for k in q], MAT, [k[1] for k in q], [k[3] for k in q])

    def cone(self, name, p, d, r0, r1, h, sides=5, ph=0.5, wind=1.0, dry=1.0, u=(0.02, 0.98)):
        """Cup, tube or bud: a cone from p (radius r0) along d to radius r1 with the side view of the cell wrapped round it (the picture is laid twice, forth and back)."""
        c = cells()[name].rect
        d = unit(d)
        a = unit(np.cross(d, V(0.31, 0.9, 0.2)))
        b = np.cross(d, a)
        lo, hi = [], []
        for j in range(sides + 1):
            th = 2 * math.pi * j / sides
            e = a * math.cos(th) + b * math.sin(th)
            f = abs(((2.0 * j / sides) % 2.0) - 1.0)
            uu = c[0] + (c[2] - c[0]) * (u[0] + (u[1] - u[0]) * f) + 1.0
            n = tuple(unit(e + d * (r0 - r1) / max(h, 1e-4) * 0.7))
            lo.append((self.mb.v(p + e * r0), (uu, c[1] + (c[3] - c[1]) * 0.02), n) if j < sides else (lo[0][0], (uu, c[1] + (c[3] - c[1]) * 0.02), n))
            hi.append((self.mb.v(p + d * h + e * r1), (uu, c[1] + (c[3] - c[1]) * 0.98), n) if j < sides else (hi[0][0], (uu, c[1] + (c[3] - c[1]) * 0.98), n))
        col = (0.8, 1.0 - wind, dry, ph)
        for j in range(sides):
            q = (lo[j], lo[j + 1], hi[j + 1], hi[j])
            self.mb.face([k[0] for k in q], [k[1] for k in q], MAT, [k[2] for k in q], [col] * 4)

    def dome(self, name, p, d, r, h, sides=6, ph=0.5, wind=1.0, dry=1.0, roll=0.0, uv_r=None, down=0.0, rings=1, cup=0.0, wave=0.0, rng=None):
        """A head or a cushion: disc of radius r with its middle raised by h; the picture of the cell (seen from the front) lies on it. down = the rim hangs back; wave = uneven rim."""
        c = cells()[name]
        x0, y0, x1, y1 = c.window
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        R = uv_r or min(x1 - x0, y1 - y0) / 2
        d = unit(d)
        a = unit(np.cross(d, V(0.2, 0.31, 1)) if abs(d[2]) < 0.95 else np.cross(d, V(1, 0.1, 0)))
        a = turned(a, d, roll)
        b = np.cross(d, a)
        ids, uvs, nors = [], [], []
        mid = self.mb.v(p + d * h)
        for k in range(1, rings + 1):
            f = k / rings
            row = []
            for j in range(sides):
                th = 2 * math.pi * j / sides + (0.5 * (k % 2)) * 2 * math.pi / sides
                e = a * math.cos(th) + b * math.sin(th)
                w = (rng.uniform(-wave, wave) if rng else 0.0) * f
                z = h * (1 - f ** 1.7) - down * f ** 2 * r + w + cup * r * f * f
                row.append((self.mb.v(p + e * r * f + d * z), (c.uv(cx + R * f * math.cos(th), cy + R * f * math.sin(th))), tuple(unit(d * (1.0 - 0.45 * f * (h > 0)) + e * (0.55 * f * (1 if h > 0 else -0.4))))))
            ids.append(row)
        col = (1.0, 1.0 - wind, dry, ph)
        m = c.uv(cx, cy)
        for j in range(sides):
            q = (ids[0][j], ids[0][(j + 1) % sides])
            self.mb.face([mid, q[0][0], q[1][0]], [(m[0] + 1, m[1])] + [(k[1][0] + 1, k[1][1]) for k in q], MAT, [tuple(d), q[0][2], q[1][2]], [col] * 3)
        for k in range(1, rings):
            for j in range(sides):
                o = j if k % 2 == 0 else j                              # the outer ring is turned by half a step
                x, y, z, w = ids[k - 1][j], ids[k - 1][(j + 1) % sides], ids[k][(j + (1 if k % 2 else 0)) % sides], ids[k][(o + (1 if k % 2 else 0) + 1) % sides]
                for t in ((x, z, y), (y, z, w)):
                    self.mb.face([i[0] for i in t], [(i[1][0] + 1, i[1][1]) for i in t], MAT, [i[2] for i in t], [col] * 3)

    def card(self, name, p, side, up, h, w=None, ph=0.5, wind=(0.0, 1.0), dry=1.0, nor=None, solid=False, r=(0.5, 1.0), rows=1):
        """Upright picture of a whole plant (or spike): foot at p, `side` = its x axis, `up` = its y axis, h = height of the picture's plant."""
        c = cells()[name]
        x0, y0, x1, y1 = c.window
        s = h / y1
        w = s if w is None else w / (x1 - x0)
        n = unit(np.cross(side, up)) if nor is None else nor
        P, U, C = [], [], []
        for k in range(rows + 1):
            y = max(y0, -0.004) + (y1 - max(y0, -0.004)) * k / rows
            q = p + up * (y * s)
            P.append([q + side * (x0 * w), q + side * (x1 * w)])
            U.append([c.uv(x0, y), c.uv(x1, y)])
            f = k / rows
            C.append([(r[0] + (r[1] - r[0]) * f, 1.0 - (wind[0] + (wind[1] - wind[0]) * f), dry, ph)] * 2)
        PC.sheet(self.mb, P, U, MAT, [[tuple(n)] * 2] * (rows + 1), C, solid=solid)


# ---------------------------------------------------------------- skeleton of a plant

class Plant:
    """Everything a plant consists of, the same for every level. num = number of the plant in its bed (branch number of the wind)."""

    def __init__(self, seed, num, p, far=None, h=0.3, w=0.3):
        self.rng = random.Random("flowers:%s" % (seed,))
        self.num, self.p = num, np.asarray(p, float)
        self.stems, self.leaves, self.heads = [], [], []
        self.far, self.h, self.w = far, h, w                      # cell, height and width of the far picture
        self.n = 0
        self.yaw = self.rng.uniform(0, math.pi)

    def ph(self, n=None):
        self.n += 1
        return PC.phase(self.num, self.n if n is None else n)

    def stem(self, pts, r0, r1, strip=0, wind=(0.0, 0.6), sides=3, thin=False):
        self.stems.append((pts, r0, r1, strip, wind, sides, thin, self.ph(0)))

    def leaf(self, cell, p, d, up, s=1.0, tess="leaf", **k):
        self.leaves.append((cell, np.asarray(p, float), np.asarray(d, float), np.asarray(up, float), s, tess, self.ph(), self.rng.random(), k))

    def head(self, fn, *a, **k):
        self.heads.append((fn, a, k, self.ph(), self.rng.randrange(1 << 30)))

    def path(self, p, d, length, n=4, up=0.6, wob=0.12):
        """A stem that leaves p along d and turns up; returns its points."""
        r = self.rng
        pts, q, d = [np.asarray(p, float)], np.asarray(p, float), unit(d)
        for i in range(n):
            q = q + d * (length / n)
            pts.append(q)
            d = unit(d + UP * (up / n) + V(r.gauss(0, wob), r.gauss(0, wob), 0) / math.sqrt(n))
        return pts

    def emit(self, o):
        if o.lod == 2 and self.far:
            c = cells()[self.far]
            for k in range(2):
                a = self.yaw + k * math.pi / 2 * 0.9
                side = out(a)
                self_n = unit(np.cross(side, UP) * 0.5 + UP * 0.6)
                o.card(self.far, self.p - UP * 0.006, side * (1 if self.num % 2 else -1), UP, self.h, w=self.w * 1.02 if self.w else None, ph=PC.phase(self.num, 3 + k * 5), nor=self_n)
            return
        for pts, r0, r1, strip, wind, sides, thin, ph in self.stems:
            if o.lod == 0:
                o.tube(pts, r0, r1, strip, sides, ph, wind)
            elif not thin and o.lod == 1:
                o.tube([pts[0], pts[-1]], max(r0, 0.0040), max(r1, 0.0032), strip, 1, ph, wind)
        keep = 1.0 if o.lod == 0 else 0.62
        grow = 1.0 if o.lod == 0 else 1.20
        for cell, p, d, up, s, tess, ph, rank, k in self.leaves:
            if rank < keep:
                o.sheet(cell, p, d, up, s * grow, tess if o.lod == 0 else "flat" if tess == "strip" else "far", ph=ph, **k)
        for fn, a, k, ph, seed in self.heads:
            fn(o, random.Random(seed), ph, *a, **k)


def at(pts, t):
    """Point and direction on a polyline at the share t of its length."""
    L_ = [float(np.linalg.norm(pts[i + 1] - pts[i])) for i in range(len(pts) - 1)]
    s = t * sum(L_)
    for i, l in enumerate(L_):
        if s <= l or i == len(L_) - 1:
            return pts[i] + (pts[i + 1] - pts[i]) * (s / max(l, 1e-9)), unit(pts[i + 1] - pts[i])
        s -= l


def face_dir(r, az, tilt, spread=0.35, sun=(0.0, -0.35, 1.0)):
    """Where a head looks: up, a little outwards and to the light (front of the bed), no two alike."""
    return unit(V(*sun) + out(az) * tilt + V(r.gauss(0, spread), r.gauss(0, spread), 0))


# ---------------------------------------------------------------- heads (called for level 0 and 1)

def h_marigold(o, r, ph, p, d, state="open", c="o", s=1.0, stalk=None, dry=1.0):
    d = unit(d)
    if stalk is not None:
        if o.lod == 0:
            o.tube([stalk, (np.asarray(stalk) + p) / 2 + V(r.gauss(0, .003), r.gauss(0, .003), 0), p - d * 0.018 * s], 0.0011, 0.0017 * s, 0, 3, ph, (0.6, 1.0))
        else:
            o.tube([stalk, p], 0.0030, 0.0040, 0, 1, ph, (0.6, 1.0))
    if state == "bud":
        if o.lod:
            return o.sheet("mg_bud", p - d * 0.018 * s, d, V(0, -1, 0.3), s, "flat", 0, 0, ph=ph, wind=(1, 1))
        for k in range(2):
            o.sheet("mg_bud", p - d * 0.018 * s, d, out(k * 1.57 + r.random()), s, "flat", 0, 0, ph=ph, wind=(1, 1))
        return
    if state == "old":
        if o.lod:
            return o.sheet("mg_old", p - d * 0.018 * s, d, V(0, -1, 0.3), s, "flat", 0, 0, ph=ph, wind=(1, 1))
        o.cone("mg_cup", p - d * 0.022 * s, d, 0.0022 * s, 0.0056 * s, 0.021 * s, 5, ph)
        for k in range(3):
            o.sheet("mg_old", p - d * 0.020 * s, d, out(k * 1.05 + r.random()), s * 1.05, "flat", 0, 0, ph=ph, wind=(1, 1))
        return
    if o.lod:
        o.dome("mg_front_" + c, p - d * 0.001, d, 0.0235 * s, 0.009 * s, 6, ph, roll=r.uniform(0, 6), dry=dry)
        return
    o.cone("mg_cup", p - d * 0.022 * s, d, 0.0021 * s, 0.0056 * s, 0.021 * s, 4, ph)
    n, k0 = 8, r.uniform(0, 6)
    a = unit(np.cross(d, V(0.2, 0.31, 1)) if abs(d[2]) < 0.95 else np.cross(d, V(1, 0.1, 0)))
    tired = 0.55 if state == "tired" else 0.0
    for i in range(n):                                             # the outer florets hang back a little, each in its own way
        if tired and r.random() < 0.25:
            continue
        e = turned(a, d, k0 + i * 2 * math.pi / n + r.gauss(0, 0.09))
        lift = r.gauss(0.06, 0.13) - tired * r.uniform(0.3, 1.3)
        o.sheet("mg_ray_%s%d" % (c, r.randrange(2)), p + e * 0.0030 * s, e * math.cos(lift) + d * math.sin(lift), d, s * r.uniform(0.92, 1.12) * (1 - 0.3 * tired), "petal2", droop=r.uniform(0.15, 0.65) + tired,
                fold=r.uniform(-0.25, 0.2), twist=r.gauss(0, 0.12), ph=ph, wind=(1, 1), dry=dry * (1 - 0.45 * tired))
    for i in range(5):                                             # some of the second row stand up between them and the cushion
        e = turned(a, d, k0 + 0.4 + i * 2 * math.pi / 5 + r.gauss(0, 0.2))
        lift = r.uniform(0.35, 0.75)
        o.sheet("mg_ray_%s%d" % (c, r.randrange(2)), p + e * 0.0022 * s + d * 0.002 * s, e * math.cos(lift) + d * math.sin(lift), d, s * r.uniform(0.66, 0.82), "petal1", droop=0, fold=r.uniform(-0.1, 0.35), ph=ph, wind=(1, 1),
                dry=dry * (1 - 0.35 * tired))
    o.dome("mg_crest_" + ("o" if c == "m" else c), p + d * 0.002 * s, d, 0.0125 * s, 0.0085 * s, 6, ph, roll=r.uniform(0, 6), wave=0.0022, rng=r, dry=dry * (1 - 0.6 * tired))


def h_vinca(o, r, ph, p, d, state="open", c="w", s=1.0):
    d = unit(d)
    foot = p - d * 0.024 * s
    if state == "bud":
        if o.lod == 0:
            for k in range(2):
                o.sheet("vi_bud_" + c, foot, d, out(k * 1.57), s, "flat", 0, 0, ph=ph, wind=(1, 1))
        else:
            o.sheet("vi_bud_" + c, foot, d, V(0, -1, 0.3), s * 1.1, "flat", 0, 0, ph=ph, wind=(1, 1))
        return
    if o.lod:
        return o.dome("vi_front_" + c, p, d, 0.0275 * s, 0.0, 5, ph, roll=r.uniform(0, 6), cup=0.10)
    o.tube([foot, p], 0.0011 * s, 0.0016 * s, 0, 3, ph, (1, 1))
    k0 = r.uniform(0, 6)
    a = unit(np.cross(d, V(0.2, 0.31, 1)) if abs(d[2]) < 0.95 else np.cross(d, V(1, 0.1, 0)))
    limp = 0.9 if state == "tired" else 0.0
    for i in range(5):                                             # propeller: every lobe tilted, one edge over the next
        e = turned(a, d, k0 + i * 2 * math.pi / 5 + r.gauss(0, 0.04))
        n = turned(d, e, 0.20)
        lift = r.gauss(0.10, 0.07) + limp * r.uniform(0.4, 1.0)
        o.sheet("vi_petal_%s%d" % (c, r.randrange(2)), p + e * 0.0006, e * math.cos(lift) + d * math.sin(lift), n, s * r.uniform(0.95, 1.05), "petal", droop=r.uniform(0.05, 0.40), fold=r.uniform(-0.10, 0.10), ph=ph, wind=(1, 1))


def h_salvia(o, r, ph, p, d, state="fresh", s=1.0, length=0.13):
    """A spike: red cups in whorls; the lower ones fade to beige and drop."""
    d = unit(d)
    if o.lod:
        cell = {"young": "sa_spike_fresh"}.get(state, "sa_spike_" + state)
        h = length * 1.04
        for k in range(2):
            a = k * 1.57 + 0.3
            o.card(cell, p, unit(np.cross(d, out(a))), d, h, w=0.062 * s * (0.7 if state == "young" else 1.0), ph=ph, wind=(0.8, 1), solid=True, r=(0.9, 1))
        return
    tip = p + d * length + V(r.gauss(0, 0.006), r.gauss(0, 0.006), 0)
    mid = (p + tip) / 2 + V(r.gauss(0, 0.004), r.gauss(0, 0.004), 0)
    o.tube([p, mid, tip], 0.0022, 0.0007, 3 if state != "brown" else 1, 3, ph, (0.8, 1.0))
    wh = 7 if state == "young" else 11
    dead = {"young": -1, "fresh": -0.05, "half": 0.52, "brown": 1.3}[state]
    for i in range(wh):
        t = (i + 0.15) / wh
        q = p + (mid - p) * (t * 2) if t < 0.5 else mid + (tip - mid) * (t * 2 - 1)
        k0 = i * 0.785 + r.gauss(0, 0.1)
        size = s * (1.12 - 0.55 * max(0.0, (t - 0.45) / 0.55)) * (0.8 if state == "young" else 1.0)
        for k in range(4 if t < 0.8 else 3):
            if state in ("half", "brown") and t < 0.35 and r.random() < 0.45:
                continue
            az = k0 + k * 2 * math.pi / 4 + r.gauss(0, 0.12)
            e = turned(unit(np.cross(d, V(0.3, 1, 0.1))), d, az)
            dd = unit(e * (0.95 - 0.35 * t) + d * (0.75 + 0.9 * t) + V(0, 0, r.gauss(0, 0.12)))
            old = t < dead + r.gauss(0, 0.07)
            cell = "sa_calyx_old" if old else "sa_calyx%d" % r.randrange(2)
            o.sheet(cell, q + e * 0.001, dd, unit(e + d * 0.15), size * r.uniform(1.15, 1.42), "flat", droop=-0.25, wide=1.12, fold=0, ph=ph, wind=(1, 1))
            if not old and state != "young" and t < 0.85 and r.random() < 0.30:
                o.sheet("sa_tube", q + dd * 0.006 * size, unit(dd + e * 0.2), unit(np.cross(dd, d) + e * 0.4), size * 1.05, "flat", 0, 0, ph=ph, wind=(1, 1))


def h_plume(o, r, ph, p, d, c="m", s=1.0, length=0.16, foot=0.25):
    """Feather celosia: a cone of dry, shining side spikes, pale at the foot."""
    d = unit(d)
    if o.lod:
        for k in range(2):
            o.card("ce_plume_" + c, p, unit(np.cross(d, out(k * 1.57 + 0.4))), d, length * 1.12, w=0.082 * s, ph=ph, wind=(0.7, 1), solid=True, r=(0.85, 1))
        return
    lean = V(r.gauss(0, 0.012), r.gauss(0, 0.012), 0)
    tip = p + d * length + lean
    o.tube([p, (p + tip) / 2 - lean * 0.3, tip - d * 0.03], 0.0042 * s, 0.0014, 3 if c == "m" else 0, 3, ph, (0.6, 1.0))
    n = 24
    for i in range(n):
        t = 0.02 + 0.80 * (i + 0.5) / n
        q = p + (tip - p) * t
        e = turned(unit(np.cross(d, V(0.3, 1, 0.1))), d, i * 2.399963 + r.gauss(0, 0.2))
        sp = s * (1.22 - 0.50 * t) * r.uniform(0.75, 1.15)
        dd = unit(e * (0.72 - 0.34 * t) + d)
        nn = unit(e + d * 0.1)
        o.sheet("ce_spike_%s%d" % (c, r.randrange(2)), q, dd, nn, sp * 1.05, "kite", droop=-0.35, fold=-0.55, wide=2.0, ph=ph, wind=(0.9, 1))
        if i % 2 == 0:
            o.sheet("ce_spike_%s%d" % (c, r.randrange(2)), q, dd, unit(np.cross(dd, nn)), sp, "flat", 0, 0, wide=1.6, ph=ph, wind=(0.9, 1))
    for k in range(2):
        o.sheet("ce_spike_%s%d" % (c, k), tip - d * 0.052 * s, d, out(k * 1.57), s * 1.08, "flat", 0, 0, wide=1.7, ph=ph, wind=(1, 1))


def h_comb(o, r, ph, p, d, s=1.0, w=0.11, h=0.055):
    """Cockscomb: a thick velvet ribbon that runs to and fro like a brain, on a neck that widens like a fan; pale seed scales below."""
    d = unit(d)
    c = cells()["ce_crest"].rect
    n = 19 if o.lod == 0 else 6
    a = unit(np.cross(d, out(r.uniform(-0.5, 0.5) + math.pi / 2)))                      # across: mostly parallel to the bed
    b = np.cross(d, a)
    k1, k2 = r.uniform(0, 6), r.uniform(0, 6)
    waves = r.uniform(8.5, 11.0)
    amp = 0.021 * s * (1 if o.lod == 0 else 0.35)

    def spine(f):
        env = 1 - 0.55 * f * f
        return a * (f * w * 0.5 * s + 0.004 * s * math.sin(f * 14 + k2)) + b * (amp * env * math.sin(f * waves + k1)), h * s * (0.60 + 0.42 * math.cos(f * 1.35)) * (1 + 0.07 * math.sin(f * 11 + k2))
    rows, uv, nor = [[] for _ in range(7)], [[] for _ in range(7)], [[] for _ in range(7)]
    for i in range(n + 1):
        f = i / n * 2 - 1
        q, z = spine(f)
        q1, _ = spine(min(1, f + 0.04))
        q0, _ = spine(max(-1, f - 0.04))
        wid = unit(np.cross(d, unit(q1 - q0)))
        th = 0.0125 * s * (1 - 0.35 * f * f) * (1 + 0.18 * math.sin(f * 23 + k2)) * (1 if o.lod == 0 else 1.7)
        neck = p + a * (f * 0.014 * s) + d * 0.001
        bulge = p + q * 0.80 + d * z * 0.52
        top = p + q + d * z
        crimp = d * (0.0022 * s * math.sin(i * 2.4 + k1))
        uu = c[0] + (c[2] - c[0]) * (0.02 + 0.96 * i / n)
        for j, (v, vv, nn) in enumerate(((neck - wid * 0.004 * s, 0.03, -wid - d * 0.2), (bulge - wid * th * 0.75, 0.50, -wid - d * 0.15), (top - wid * th - d * 0.006 * s + crimp, 0.80, -wid + d * 0.35), (top + crimp, 0.97, d),
                                         (top + wid * th - d * 0.006 * s + crimp, 0.80, wid + d * 0.35), (bulge + wid * th * 0.75, 0.50, wid - d * 0.15), (neck + wid * 0.004 * s, 0.03, wid - d * 0.2))):
            rows[j].append(v)
            uv[j].append((uu, c[1] + (c[3] - c[1]) * vv))
            nor[j].append(tuple(unit(nn)))
    PC.sheet(o.mb, rows, uv, MAT, nor, (1.0, 0.1, 1.0, ph))


def h_mirabilis(o, r, ph, p, d, state="open", c="m", s=1.0):
    d = unit(d)
    foot = p - d * 0.030 * s
    if state in ("bud", "string", "seed"):
        cell = {"bud": "mi_bud_" + c, "string": "mi_string", "seed": "mi_seed"}[state]
        if state == "seed":
            return o.sheet(cell, p - d * 0.03 * s, d, UP, s, "flat", 0, 0, ph=ph, wind=(1, 1))
        o.sheet(cell, foot, d, unit(V(0, -1, 0.4)), s * (1.1 if o.lod else 1), "flat", 0, 0, ph=ph, wind=(1, 1))
        if o.lod == 0:
            o.sheet(cell, foot, d, unit(np.cross(d, unit(V(0, -1, 0.4)))), s, "flat", 0, 0, ph=ph, wind=(1, 1))
        return
    if o.lod:
        o.dome("mi_limb_" + c, p, d, 0.0170 * s, 0.0, 6, ph, roll=r.uniform(0, 6), cup=0.15)
        return o.sheet("mi_tube_" + c, foot, d, unit(V(0, -1, 0.4)), s, "flat", 0, 0, ph=ph, wind=(1, 1))
    for k in range(2):
        o.sheet("mi_tube_" + c, foot, d, turned(unit(np.cross(d, V(0.3, 1, 0.1))), d, k * 1.57), s, "flat", 0, 0, ph=ph, wind=(1, 1))
    o.dome("mi_limb_" + c, p - d * 0.001, d, 0.0170 * s, -0.004 * s, 10, ph, roll=r.uniform(0, 6), cup=0.10, wave=0.0014, rng=r)
    a = unit(np.cross(d, V(0.2, 0.31, 1)) if abs(d[2]) < 0.95 else np.cross(d, V(1, 0.1, 0)))
    q = p - d * 0.003
    for k in range(3):                                             # stamens far out of the mouth, bent
        e = turned(a, d, k * 2.1 + r.random())
        tipp = q + d * 0.015 * s + e * 0.005 * s
        o.tube([q, tipp], 0.00055, 0.00045, 3 if c == "m" else 0, 3, ph, (1, 1))
    o.dome("mg_crest_y", q + d * 0.0150 * s, d, 0.0026 * s, 0.0010, 3, ph)


def h_zinnia(o, r, ph, p, d, state="open", c="p", s=1.0):
    d = unit(d)
    if state == "bud":
        o.cone("zi_cup", p - d * 0.014 * s, d, 0.002, 0.0060 * s, 0.013 * s, 5 if o.lod == 0 else 3, ph)
        return o.dome("zi_core", p - d * 0.001, d, 0.0066 * s, 0.004 * s, 5 if o.lod == 0 else 4, ph)
    rc = "f" if state == "tired" else c
    if o.lod:
        o.dome("zi_front_" + c, p, d, 0.0285 * s, 0.006 * s, 6, ph, roll=r.uniform(0, 6), down=0.15, dry=0.55 if state == "tired" else 1.0)
        return o.cone("zi_cup", p - d * 0.015 * s, d, 0.002, 0.0080 * s, 0.014 * s, 3, ph)
    o.cone("zi_cup", p - d * 0.015 * s, d, 0.0022 * s, 0.0086 * s, 0.015 * s, 6, ph)
    a = unit(np.cross(d, V(0.2, 0.31, 1)) if abs(d[2]) < 0.95 else np.cross(d, V(1, 0.1, 0)))
    k0 = r.uniform(0, 6)
    sag = r.uniform(0.5, 1.0) if state == "tired" else 0.0
    for j, (n, sz, li, r0) in enumerate(((11, 1.0, 0.02, 0.0052), (8, 0.80, 0.34, 0.0040))):
        for i in range(n):
            if state == "tired" and r.random() < 0.18:
                continue
            e = turned(a, d, k0 + j * 0.25 + i * 2 * math.pi / n + r.gauss(0, 0.05))
            lift = li + r.gauss(0, 0.07) - sag * 0.7
            cell = "zi_ray_f" if rc == "f" else "zi_ray_%s%d" % (rc, r.randrange(2))
            o.sheet(cell, p + e * r0 * s + d * 0.0013 * j, e * math.cos(lift) + d * math.sin(lift), d, s * sz * r.uniform(0.92, 1.08), "ray" if j == 0 else "ray2", droop=r.uniform(0.15, 0.55) + sag * 0.5, fold=r.uniform(-0.3, 0.0),
                    twist=r.gauss(0, 0.08), ph=ph, wind=(1, 1))
    o.dome("zi_core", p + d * 0.002 * s, d, 0.0092 * s, (0.008 if state == "tired" else 0.0055) * s, 6, ph, roll=k0, uv_r=0.0086)


def h_gomphrena(o, r, ph, p, d, s=1.0):
    d = unit(d)
    for k in range(3 if o.lod == 0 else 1):
        o.sheet("go_head", p - d * 0.010 * s, d, unit(out(k * 1.05 + r.random()) if o.lod == 0 else V(0, -1, 0.3)), s, "flat", 0, 0, ph=ph, wind=(1, 1))


# ---------------------------------------------------------------- the bed plants

def pick(r, states):
    """states: (name, share) ..."""
    x = r.random() * sum(q[1] for q in states)
    for n, w in states:
        x -= w
        if x <= 0:
            return n
    return states[-1][0]


def marigold(seed, num, p, h=0.27, w=0.26, c="o", states=(("open", 55), ("bud", 18), ("tired", 10), ("old", 17)), heads=1.0):
    """French marigold: low bush of feather leaves, heads on swollen stalks over it."""
    q = Plant(seed, num, p, "im_mari_" + ("y" if c == "y" else "o"), h * 1.02, w * 1.25)
    r = q.rng
    n = 5
    a0 = r.uniform(0, 6.28)
    for i in range(n):
        az = a0 + i * 2 * math.pi / n + r.gauss(0, 0.25)
        lean = 0.15 if i == 0 else r.uniform(0.5, 1.15)
        ln = h * (0.80 if i == 0 else r.uniform(0.62, 0.86)) / math.cos(lean * 0.55)
        pts = q.path(q.p + out(az) * 0.006 - UP * 0.01, unit(out(az) * math.tan(lean) + UP), ln, 3, 0.8)
        q.stem(pts, 0.0032, 0.0014, 1 if r.random() < 0.6 else 0, (0.0, 0.7))
        nodes = 4
        for k in range(nodes):
            t = 0.26 + 0.74 * (k + r.uniform(0.2, 0.6)) / nodes
            b, dd = at(pts, t)
            ax = az + (k % 2) * 1.57 + r.gauss(0, 0.3)
            for sgn in (0, math.pi):
                e = out(ax + sgn, r.uniform(0.15, 0.75))
                old = t < 0.42 and r.random() < 0.5
                q.leaf("mg_leaf3" if old else "mg_leaf%d" % r.randrange(3), b, unit(e + dd * 0.35), UP + e * 0.2, r.uniform(0.72, 1.05) * (1.0 - 0.25 * t), "strip", droop=r.uniform(0.3, 1.0) + (0.7 if old else 0), fold=0,
                       twist=r.gauss(0, 0.35), wind=(0.2 + 0.5 * t, 0.5 + 0.5 * t), dry=r.uniform(0.35, 0.7) if old else 1.0)
        for k in range(3):                                         # the inside of the bush: leafy shoots
            t = 0.12 + 0.24 * k + r.uniform(0, 0.1)
            b, dd = at(pts, t)
            e = out(az + (k - 1) * 1.5 + r.gauss(0, 0.4), r.uniform(0.25, 0.8))
            q.leaf("mg_spray%d" % (1 if k == 0 and r.random() < 0.7 else 0), b, unit(e + dd * 0.4), UP + e * 0.3, r.uniform(0.85, 1.12), "strip", droop=r.uniform(0.2, 0.7), fold=0, twist=r.gauss(0, 0.3), wind=(0.2 * t, 0.3 + 0.5 * t), dry=0.75 if k == 0 else 1.0)
        tip, dd = at(pts, 1.0)
        for k in range(1 if i else 2):
            if r.random() > heads:
                continue
            st = pick(r, states)
            f = face_dir(r, az, 0.25 + 0.5 * lean, 0.22)
            ln2 = r.uniform(0.035, 0.065) * (0.6 if st == "bud" else 1.0)
            hp = tip + unit(dd * 0.6 + UP * 0.6 + V(r.gauss(0, 0.25), r.gauss(0, 0.25), 0)) * ln2 + (out(az + k * 2.4) * 0.03 if k else 0)
            q.head(h_marigold, hp, f, st, c if r.random() > 0.04 else "o", r.uniform(0.88, 1.08) * (0.9 if st == "old" else 1), stalk=tip)
    return q


def vinca(seed, num, p, h=0.27, w=0.26, c="w", states=(("open", 74), ("bud", 21), ("tired", 5)), per=1.0):
    """Madagascar periwinkle: the healthiest flower of August; dense, crosswise leaves, flat propellers."""
    q = Plant(seed, num, p, "im_vinca_" + c, h * 1.02, w * 1.2)
    r = q.rng
    n = 7
    a0 = r.uniform(0, 6.28)
    for i in range(n):
        az = a0 + i * 2 * math.pi / (n - 1) + r.gauss(0, 0.2)
        lean = 0.1 if i == 0 else r.uniform(0.45, 1.0)
        ln = h * (0.88 if i == 0 else r.uniform(0.66, 0.90)) / math.cos(lean * 0.5)
        pts = q.path(q.p + out(az) * 0.008 - UP * 0.01, unit(out(az) * math.tan(lean) + UP), ln, 3, 0.9, 0.08)
        q.stem(pts, 0.0030, 0.0016, 1 if r.random() < 0.3 else 0, (0.0, 0.6))
        for k in range(3):                                         # the inside of the bush
            t = 0.10 + 0.26 * k + r.uniform(0, 0.1)
            b, dd = at(pts, t)
            e = out(az + (k - 1) * 1.6 + r.gauss(0, 0.4), r.uniform(0.3, 0.9))
            q.leaf("vi_spray%d" % r.randrange(2), b, unit(e + dd * 0.5), UP + e * 0.3, r.uniform(0.85, 1.1), "strip", droop=r.uniform(0.1, 0.6), fold=0, twist=r.gauss(0, 0.3), wind=(0.2 * t, 0.3 + 0.5 * t))
        nodes = 4
        for k in range(nodes):
            t = 0.40 + 0.60 * (k + r.uniform(0.2, 0.5)) / nodes
            b, dd = at(pts, t)
            ax = az + (k % 2) * 1.57 + r.gauss(0, 0.2)
            for sgn in (0, math.pi):
                e = out(ax + sgn, r.uniform(0.05, 0.55))
                old = t < 0.38 and r.random() < 0.35
                q.leaf("vi_leaf3" if old else "vi_leaf%d" % r.randrange(3), b, unit(e + dd * 0.25), UP + e * 0.1, r.uniform(0.95, 1.28) * (1.0 - 0.18 * t), "oval", droop=r.uniform(0.1, 0.7), fold=r.uniform(0.1, 0.4), twist=r.gauss(0, 0.25),
                       wind=(0.2 + 0.5 * t, 0.4 + 0.5 * t))
        tip, dd = at(pts, 1.0)
        for k in range(2 if r.random() < 0.55 * per else 1):
            if r.random() > 0.82 * per:
                continue
            st = pick(r, states)
            f = face_dir(r, az, 0.35 + 0.5 * lean, 0.24)
            hp = tip + UP * (0.028 if st != "bud" else 0.012) + out(az + 2.6 * k + r.random()) * (0.010 + 0.022 * k) + V(0, 0, -0.008 * k)
            q.head(h_vinca, hp, f if st != "bud" else unit(dd + UP * 0.5), st, c, r.uniform(0.90, 1.08))
    return q


def salvia(seed, num, p, h=0.36, w=0.26, states=(("fresh", 46), ("young", 16), ("half", 23), ("brown", 15))):
    """Scarlet sage: quilted leaves in pairs, spikes that fade from below."""
    q = Plant(seed, num, p, "im_salvia", h * 1.0, w * 1.15)
    r = q.rng
    n = 5
    a0 = r.uniform(0, 6.28)
    for i in range(n):
        az = a0 + i * 2 * math.pi / (n - 1) + r.gauss(0, 0.25)
        lean = 0.08 if i == 0 else r.uniform(0.35, 0.8)
        spike = i < 4 and r.random() < 0.92
        sl = r.uniform(0.085, 0.150) if i else 0.15
        ln = (h - (sl if spike else 0)) * (0.98 if i == 0 else r.uniform(0.66, 0.92)) / math.cos(lean * 0.45)
        pts = q.path(q.p + out(az) * 0.008 - UP * 0.01, unit(out(az) * math.tan(lean) + UP), ln, 3, 1.0, 0.08)
        q.stem(pts, 0.0038, 0.0020, 0, (0.0, 0.55))
        nodes = 4
        for k in range(nodes):
            t = 0.25 + 0.75 * (k + r.uniform(0.3, 0.6)) / nodes
            b, dd = at(pts, t)
            ax = az + (k % 2) * 1.57 + r.gauss(0, 0.2)
            for sgn in (0, math.pi):
                e = out(ax + sgn, r.uniform(-0.15, 0.45))
                old = t < 0.45 and r.random() < 0.35
                q.leaf("sa_leaf2" if old else "sa_leaf%d" % r.randrange(2), b, unit(e + dd * 0.2), UP + e * 0.15, r.uniform(0.80, 1.12) * (1.05 - 0.25 * t), "leaf", droop=r.uniform(0.4, 1.1), fold=r.uniform(0.15, 0.45), twist=r.gauss(0, 0.2),
                       wind=(0.15 + 0.4 * t, 0.4 + 0.5 * t), dry=0.6 if old else 1.0)
        tip, dd = at(pts, 1.0)
        if spike:
            st = pick(r, states)
            q.head(h_salvia, tip, unit(dd + UP * 0.8), st, r.uniform(0.92, 1.05), sl * (0.6 if st == "young" else 1.0))
    return q


def celosia(seed, num, p, h=0.42, w=0.20, c="m", form="plume"):
    """Celosia: one strong stem, alternate leaves, a feather (or a comb) on top and small ones from the axils."""
    q = Plant(seed, num, p, "im_celo_" + c if form == "plume" else "im_comb", h * 1.0, w * 1.3)
    r = q.rng
    top = h * (0.60 if form == "plume" else 0.80)
    lean = r.uniform(0, 0.12)
    az = r.uniform(0, 6.28)
    pts = q.path(q.p - UP * 0.01, unit(out(az) * lean + UP), top, 4, 0.2, 0.05)
    q.stem(pts, 0.0062, 0.0045, 1, (0.0, 0.4), 4)
    n = 24
    for k in range(n):
        t = 0.08 + 0.92 * (k + 0.5) / n
        b, dd = at(pts, t)
        e = out(az + k * 2.399963 + r.gauss(0, 0.25), r.uniform(0.0, 0.65))
        old = t < 0.35 and r.random() < 0.45
        q.leaf("ce_leaf2" if old else "ce_leaf%d" % (1 if r.random() < (0.40 if c == "m" else 0.0) else 0), b + e * 0.004, unit(e + dd * 0.15), UP + e * 0.1, r.uniform(0.75, 1.05) * (1.12 - 0.45 * t), "leaf", droop=r.uniform(0.4, 1.2), fold=r.uniform(0.2, 0.5),
               twist=r.gauss(0, 0.3), wind=(0.1 + 0.3 * t, 0.4 + 0.5 * t), dry=0.55 if old else 1.0)
    tip, dd = at(pts, 1.0)
    if form == "plume":
        ln = h - top
        q.head(h_plume, tip - dd * 0.012, unit(dd + UP * 0.6), c, r.uniform(0.9, 1.1), ln + 0.012)
        for k in range(3):
            t = r.uniform(0.62, 0.9)
            b, dd = at(pts, t)
            e = out(az + k * 2.2 + r.random(), 0.6)
            m = b + e * r.uniform(0.045, 0.075) + UP * 0.02
            q.stem([b, m], 0.0022, 0.0016, 1, (0.3, 0.6), 3, True)
            q.head(h_plume, m, unit(e * 0.45 + UP), c, r.uniform(0.42, 0.55), r.uniform(0.045, 0.075))
    else:
        big = r.uniform(0.85, 1.15)
        q.head(h_comb, tip - dd * 0.004, unit(dd + UP * 0.5 + V(0, -0.15, 0)), 1.0, 0.125 * big, (h - top) * r.uniform(0.95, 1.05))
    return q


def mirabilis(seed, num, p, h=0.48, w=0.55, c="m", stems=5, states=(("open", 45), ("bud", 35), ("string", 14), ("seed", 6)), dens=1.0):
    """Four-o'clock: a bush of forked, swollen stems, limp heart leaves in pairs, bunches at the tips. Open from the late afternoon on."""
    q = Plant(seed, num, p, "im_mira_" + c, h * 1.02, w * 1.1)
    r = q.rng
    a0 = r.uniform(0, 6.28)

    def leaves(b, dd, ax, t, s):
        for sgn in (0, math.pi):
            e = out(ax + sgn, r.uniform(-0.25, 0.45))
            old = t < 0.35 and r.random() < 0.4
            q.leaf("mi_leaf2" if old else "mi_leaf%d" % r.randrange(2), b, unit(e + dd * 0.2), UP + e * 0.25, s * r.uniform(0.8, 1.1), "leaf", droop=r.uniform(0.4, 1.2), fold=r.uniform(0.1, 0.45), twist=r.gauss(0, 0.25), wind=(0.2 + 0.4 * t, 0.5 + 0.5 * t),
                   dry=0.6 if old else 1.0)
    for i in range(stems):
        az = a0 + i * 2 * math.pi / stems + r.gauss(0, 0.25)
        lean = r.uniform(0.35, 0.95)
        l0 = h * r.uniform(0.42, 0.52)
        pts = q.path(q.p + out(az) * 0.012 - UP * 0.012, unit(out(az) * math.tan(lean) * (w / h) * 0.8 + UP), l0, 3, 0.3, 0.10)
        q.stem(pts, 0.0070, 0.0050, 1 if r.random() < 0.5 else 0, (0.0, 0.3), 4)
        for k in range(3):
            b, dd = at(pts, 0.25 + 0.3 * k)
            e = out(az + (k - 1) * 1.7 + r.gauss(0, 0.4), r.uniform(0.3, 0.8))
            q.leaf("mi_spray", b, unit(e + dd * 0.5), UP + e * 0.4, r.uniform(0.75, 1.0) * min(1.0, h / 0.5), "strip", droop=r.uniform(0.3, 0.9), fold=0, twist=r.gauss(0, 0.3), wind=(0.1, 0.4), dry=0.7 if k == 0 else 1.0)
        b, dd = at(pts, 0.55)
        leaves(b, dd, az + 1.57, 0.25, 1.15)
        b, dd = at(pts, 1.0)
        leaves(b, dd, az, 0.4, 1.15)
        for f in range(2):                                        # forks at the swollen node
            d2 = unit(dd + out(az + (1.1 if f else -1.1) + r.gauss(0, 0.3)) * 0.65 + UP * 0.25)
            p2 = q.path(b, d2, h * r.uniform(0.26, 0.38), 3, 0.3, 0.10)
            q.stem(p2, 0.0042, 0.0028, 0, (0.3, 0.6), 3)
            m, dm = at(p2, 0.55)
            ax = r.uniform(0, 3.14)
            leaves(m, dm, ax, 0.6, 1.0)
            tip, dt = at(p2, 1.0)
            for g in range(2):
                d3 = unit(dt + out(az + r.uniform(0, 6.28)) * 0.6 + UP * 0.3)
                p3 = q.path(tip, d3, h * r.uniform(0.10, 0.20), 2, 0.3, 0.08)
                q.stem(p3, 0.0026, 0.0016, 0, (0.5, 0.9), 3, True)
                e3, de = at(p3, 1.0)
                leaves(e3 - de * 0.012, de, ax + 1.2 + g, 0.85, 0.72)
                if r.random() > dens:
                    continue
                nb = r.randint(3, 4)
                a1 = r.uniform(0, 6.28)
                for k in range(nb):                              # the bunch
                    st = pick(r, states)
                    fd = unit(out(a1 + k * 6.28 / nb) * 0.75 + UP * 0.7 + V(0, -0.25, 0))
                    col = c if r.random() < 0.88 else ("w" if c == "m" else "m")
                    q.head(h_mirabilis, e3 + fd * 0.036, fd, st, col, r.uniform(0.92, 1.10))
    return q


def zinnia(seed, num, p, h=0.45, w=0.26, c="p", stems=4, states=(("open", 58), ("bud", 20), ("tired", 22))):
    """Zinnia: stiff stems with clasping pairs of leaves, roofed heads on long bare stalks, uneven heights."""
    q = Plant(seed, num, p, "im_zinnia_" + c, h * 1.0, w * 1.15)
    r = q.rng
    a0 = r.uniform(0, 6.28)
    for i in range(stems):
        az = a0 + i * 2 * math.pi / max(1, stems - 1) + r.gauss(0, 0.3)
        lean = 0.06 if i == 0 else r.uniform(0.25, 0.65)
        ln = h * (0.97 if i == 0 else r.uniform(0.55, 0.90)) / math.cos(lean * 0.5)
        pts = q.path(q.p + out(az) * 0.008 - UP * 0.01, unit(out(az) * math.tan(lean) + UP), ln, 3, 0.7, 0.08)
        q.stem(pts, 0.0042, 0.0024, 0, (0.0, 0.8))
        nodes = 5
        for k in range(nodes):
            t = 0.10 + 0.70 * (k + r.uniform(0.3, 0.6)) / nodes
            b, dd = at(pts, t)
            ax = az + (k % 2) * 1.57 + r.gauss(0, 0.2)
            for sgn in (0, math.pi):
                e = out(ax + sgn, r.uniform(0.1, 0.6))
                old = t < 0.35 and r.random() < 0.55
                q.leaf("zi_leaf2" if old else "zi_leaf%d" % r.randrange(2), b, unit(e + dd * 0.2), UP + e * 0.1, r.uniform(0.85, 1.15) * (1.1 - 0.35 * t), "leaf", droop=r.uniform(0.5, 1.3), fold=r.uniform(0.1, 0.4), twist=r.gauss(0, 0.2),
                       wind=(0.1 + 0.4 * t, 0.4 + 0.5 * t), dry=0.5 if old else 1.0)
        for k in range(2):
            b, dd = at(pts, 0.10 + 0.22 * k)
            e = out(az + (k * 2 - 1) * 1.4 + r.gauss(0, 0.4), r.uniform(0.4, 0.9))
            q.leaf("zi_spray", b, unit(e + dd * 0.6), UP + e * 0.3, r.uniform(0.75, 1.0), "strip", droop=r.uniform(0.2, 0.7), fold=0, twist=r.gauss(0, 0.3), wind=(0.1, 0.4), dry=0.7 if k == 0 else 1.0)
        tip, dd = at(pts, 1.0)
        st = pick(r, states)
        q.head(h_zinnia, tip + unit(dd + UP) * 0.012, unit(dd * 0.8 + face_dir(r, az, 0.25, 0.22)), st, c, r.uniform(0.92, 1.12))
    return q


def gomphrena(seed, num, p, h=0.30, w=0.26):
    """Globe amaranth: thin forked stems, balls well over the leaves; nothing withers."""
    q = Plant(seed, num, p, "im_mari_o", h, w)
    r = q.rng
    a0 = r.uniform(0, 6.28)
    for i in range(6):
        az = a0 + i * 1.05 + r.gauss(0, 0.2)
        lean = r.uniform(0.25, 0.85)
        pts = q.path(q.p + out(az) * 0.006 - UP * 0.01, unit(out(az) * math.tan(lean) + UP), h * r.uniform(0.75, 0.98), 4, 0.8)
        q.stem(pts, 0.0026, 0.0012, 0, (0, 0.9))
        for k in range(4):
            t = 0.12 + 0.55 * (k + r.uniform(0.2, 0.6)) / 4
            b, dd = at(pts, t)
            for sgn in (0, math.pi):
                e = out(az + (k % 2) * 1.57 + sgn, r.uniform(0.1, 0.6))
                q.leaf("zi_leaf%d" % r.randrange(2), b, unit(e + dd * 0.3), UP + e * 0.1, r.uniform(0.6, 0.9), "kite", droop=r.uniform(0.2, 0.9), fold=0.3, wind=(0.2, 0.6))
        tip, dd = at(pts, 1.0)
        q.head(h_gomphrena, tip, unit(dd + UP * 0.6), r.uniform(0.85, 1.1))
    return q


PLANT_KINDS = {"marigold": marigold, "vinca": vinca, "salvia": salvia, "celosia": celosia, "mirabilis": mirabilis, "zinnia": zinnia, "gomphrena": gomphrena}


# ---------------------------------------------------------------- soil, edging, litter

def soil(mb, r, x0, x1, y0, y1, z, edge=0.0, nx=10, ny=6, rough=0.010, dip=0.02, mat=SOIL):
    """Uneven earth: higher in the middle, washed at the borders; edge = height at the border (under the edging or sunk into the ground)."""
    ph = [r.uniform(0, 6.28) for _ in range(6)]
    P, N = [], []

    def hh(x, y):
        fx, fy = (x - x0) / (x1 - x0), (y - y0) / (y1 - y0)
        b = min(1.0, min(fx, 1 - fx, fy, 1 - fy) * 5.0)
        b = b * b * (3 - 2 * b)
        w = rough * (math.sin(x * 21 + ph[0]) * math.cos(y * 25 + ph[1]) + 0.6 * math.sin(x * 43 + y * 37 + ph[2]) + 0.4 * math.cos(x * 71 - y * 59 + ph[3]))
        return edge + (z + dip * math.sin(math.pi * fx) - edge) * b + w * (0.3 + 0.7 * b)
    ids, uvs = [], []
    for j in range(ny + 1):
        a, b = [], []
        for i in range(nx + 1):
            x, y = x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny
            if edge < 0 and (i in (0, nx) or j in (0, ny)):       # a free border is never a straight line
                x += r.uniform(-0.02, 0.035) * (1 if i == nx else -1 if i == 0 else 0)
                y += r.uniform(-0.02, 0.03) * (1 if j == ny else -1 if j == 0 else 0)
            a.append(mb.v((x, y, hh(min(max(x, x0), x1), min(max(y, y0), y1)))))
            b.append((x, y))
        ids.append(a), uvs.append(b)
    for j in range(ny):
        for i in range(nx):
            q = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]
            ln = []
            for a, b in q:
                x, y = uvs[a][b]
                e = 0.01
                ln.append(tuple(unit(V(-(hh(x + e, y) - hh(x - e, y)) / (2 * e), -(hh(x, y + e) - hh(x, y - e)) / (2 * e), 1.0))))
            mb.face([ids[a][b] for a, b in q], [uvs[a][b] for a, b in q], mat, ln)
    return hh


def block(mb, c, size, mat, yaw=0.0, tilt=(0.0, 0.0), ch=0.004, uv0=(0, 0), top=None, keep_bottom=False):
    """Box with a chamfer round its top edge, metric UVs; c = middle of the bottom face."""
    sx, sy, sz = (v / 2 for v in size)
    sz *= 2
    cy, sy_ = math.cos(yaw), math.sin(yaw)

    def P(x, y, z):
        z2 = z + x * tilt[0] + y * tilt[1]
        return mb.v((c[0] + x * cy - y * sy_, c[1] + x * sy_ + y * cy, c[2] + z2))
    lo = [P(a * sx, b * sy, 0) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    mi = [P(a * sx, b * sy, sz - ch) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    hi = [P(a * (sx - ch), b * (sy - ch), sz) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    w = (2 * sx, 2 * sy, 2 * sx, 2 * sy)
    u = uv0[0]
    for i in range(4):
        j = (i + 1) % 4
        mb.face([lo[i], lo[j], mi[j], mi[i]], [(u, uv0[1]), (u + w[i], uv0[1]), (u + w[i], uv0[1] + sz - ch), (u, uv0[1] + sz - ch)], mat)
        mb.face([mi[i], mi[j], hi[j], hi[i]], [(u, uv0[1] + sz - ch), (u + w[i], uv0[1] + sz - ch), (u + w[i], uv0[1] + sz), (u, uv0[1] + sz)], mat)
        u += w[i]
    if top is None:
        mb.face(hi, [(uv0[0], uv0[1] + sz), (uv0[0] + 2 * sx, uv0[1] + sz), (uv0[0] + 2 * sx, uv0[1] + sz + 2 * sy), (uv0[0], uv0[1] + sz + 2 * sy)], mat)
    if keep_bottom:
        mb.face(lo[::-1], [(0, 0), (2 * sx, 0), (2 * sx, 2 * sy), (0, 2 * sy)], mat)


def hollow_block(mb, r, c, yaw, h=0.13, length=0.39, width=0.10, holes=3, lod=0):
    """Concrete hollow block (390 x 190 x 100) on edge, half buried: the holes in its top are full of earth and moss."""
    tilt = (r.gauss(0, 0.012), r.gauss(0, 0.02))
    uv0 = (r.uniform(0, 1), r.uniform(0, 1))
    if lod:
        return block(mb, c, (length, width, h), CONCRETE, yaw, tilt, uv0=uv0)
    block(mb, c, (length, width, h), CONCRETE, yaw, tilt, uv0=uv0, top=False)
    cy, sy = math.cos(yaw), math.sin(yaw)
    ch = 0.004
    hx, hy = length / 2 - ch, width / 2 - ch

    def P(x, y, z):
        z2 = z + x * tilt[0] + y * tilt[1]
        return mb.v((c[0] + x * cy - y * sy, c[1] + x * sy + y * cy, c[2] + z2))

    def quad(q, mat=CONCRETE):
        mb.face([P(*v) for v in q], [(uv0[0] + v[0], uv0[1] + v[1] + v[2]) for v in q], mat)
    ih = 0.024                                                     # half width of a hole
    pitch = length / holes
    xs = []
    for k in range(holes):
        m = -length / 2 + pitch * (k + 0.5)
        xs.append((m - pitch * 0.30, m + pitch * 0.30))
    quad([(-hx, -hy, h), (hx, -hy, h), (hx, -ih, h), (-hx, -ih, h)])
    quad([(-hx, ih, h), (hx, ih, h), (hx, hy, h), (-hx, hy, h)])
    prev = -hx
    for a, b in xs + [(hx, None)]:
        quad([(prev, -ih, h), (a, -ih, h), (a, ih, h), (prev, ih, h)])
        prev = b
    for a, b in xs:
        dz = h - r.uniform(0.018, 0.045)
        quad([(a, ih, dz), (b, ih, dz), (b, ih, h), (a, ih, h)])
        quad([(b, -ih, dz), (a, -ih, dz), (a, -ih, h), (b, -ih, h)])
        quad([(a, -ih, dz), (a, ih, dz), (a, ih, h), (a, -ih, h)])
        quad([(b, ih, dz), (b, -ih, dz), (b, -ih, h), (b, ih, h)])
        q = [(a, -ih, dz), (b, -ih, dz), (b, ih, dz), (a, ih, dz)]
        mb.face([P(*v) for v in q], [(v[0], v[1]) for v in q], SOIL, [(0, 0, 1.0)] * 4)


def litter(o, r, hh, n, xr, yr, what, num=15):
    """Fallen petals and dead leaves on the soil and over its border: what = [(cell, size, share, dryness)]."""
    if o.lod == 2:
        return
    for i in range(n if o.lod == 0 else n // 3):
        cell, s, _, dry = r.choices(what, [w[2] for w in what])[0]
        x, y = r.uniform(*xr), r.uniform(*yr)
        a = r.uniform(0, 6.28)
        d = out(a, r.uniform(-0.05, 0.25))
        z = hh(x, y) if callable(hh) else hh
        o.sheet(cell, V(x, y, z + 0.004), d, UP + V(r.gauss(0, 0.2), r.gauss(0, 0.2), 0), s * r.uniform(0.8, 1.1) * (1 if o.lod == 0 else 1.4), "kite" if s > 0.6 and cell.startswith(("dead", "mi_l", "sa_l", "zi_l")) and o.lod == 0 else "flat", droop=r.uniform(-0.6, 0.6),
                fold=0, ph=PC.phase(num, i), wind=(0, 0), dry=dry)


def grass(o, r, p, n, h=0.12, num=14, spread=0.03):
    """Weeds between the flowers: a few blades from the solid strip."""
    if o.lod == 2:
        return
    b = cells()["blades"].boxes
    for i in range(n if o.lod == 0 else max(1, n // 3)):
        q = b[str(r.randrange(3))]
        a = r.uniform(0, 6.28)
        PC.blade(o.mb, p + out(a) * spread * r.random() - UP * 0.005, a, h * r.uniform(0.5, 1.15), 0.0065 * (1 if o.lod == 0 else 2.2), r.uniform(0.1, 0.6), r.uniform(0.4, 1.6), (q[0] + 0.001, q[1], q[2] - 0.001, q[3]), MAT, segs=3 if o.lod == 0 else 2,
                 dry=r.choice((1, 1, 1, 0.5, 0.15)), phase=PC.phase(num, i), twist=r.gauss(0, 0.5))


def tag(mb, r, p, yaw):
    """White plastic label of the garden shop, faded, nothing written on it."""
    block(mb, (p[0], p[1], p[2] - 0.03), (0.020, 0.0016, 0.105), PLASTIC, yaw, (r.gauss(0, 0.15), 0), ch=0.0007)


# ---------------------------------------------------------------- beds (1 m along X, 0.6 m deep, front -Y)

def spots(r, n, xr, yr, dist, tries=400):
    """n places at least dist apart (gardeners plant in loose rows)."""
    got = []
    for _ in range(tries):
        p = (r.uniform(*xr), r.uniform(*yr))
        if all(math.hypot(p[0] - q[0], p[1] - q[1]) >= dist for q in got):
            got.append(p)
            if len(got) == n:
                break
    return got


def rows(r, ys, n, x0=-0.42, x1=0.42, jx=0.03, jy=0.025, gap=None):
    """Loose rows: ys = one y per row, n = plants per row; the rows stand in gaps of each other. gap = number of the plant that died."""
    got = []
    for j, (y, k) in enumerate(zip(ys, n)):
        for i in range(k):
            f = (i + 0.5 + (0.22 if j % 2 else -0.22) * (k > 1)) / k
            got.append((x0 + (x1 - x0) * f + r.gauss(0, jx), y + r.gauss(0, jy)))
    if gap is not None:
        got.pop(gap % len(got))
    return got


def finish(o, bend=0.30):
    PC.openness(o.mb, bend=bend, reach=0.7)


def bed_blocks(mb, rng, lod):
    """Tree_FlowerBed: marigolds in a border of half-buried hollow concrete blocks, one plant missing, weeds in the holes."""
    o, r = Out(mb, lod), random.Random("bed_blocks")
    hh = soil(mb, r, -0.455, 0.455, -0.215, 0.30, 0.075, 0.055, 10 if lod == 0 else 5 if lod == 1 else 2, 6 if lod == 0 else 3 if lod == 1 else 1)
    x = -0.5
    for ln, holes in ((0.39, 3), (0.39, 3), (0.19, 1)):
        hollow_block(mb, r, (x + ln / 2, -0.25 + r.gauss(0, 0.004), -0.03 + r.gauss(0, 0.004)), r.gauss(0, 0.012), 0.135, ln, 0.10, holes, lod)
        x += ln + 0.011
    for sx in (-1, 1):
        hollow_block(mb, r, (sx * 0.452, 0.0 + 0.005, -0.03 + r.gauss(0, 0.005)), math.pi / 2 + r.gauss(0, 0.015), 0.133, 0.39, 0.10, 3, lod)
    P = rows(r, (-0.11, 0.04, 0.20), (3, 3, 3), -0.38, 0.38, gap=4)
    for i, (x, y) in enumerate(P):
        k = r.random()
        q = marigold(("blocks", i), i, (x, y, hh(x, y)), h=(0.25, 0.31, 0.36)[min(2, int((y + 0.2) / 0.14))] * r.uniform(0.92, 1.1), w=0.25, c="y" if (i * 7) % 10 < 3 else "o")
        q.emit(o)
    for x, y in ((0.13, 0.03), (-0.44, -0.24), (0.33, -0.25)):
        grass(o, r, V(x, y, 0.09), 9 if lod == 0 else 4, 0.13)
    litter(o, r, hh, 34, (-0.42, 0.42), (-0.19, 0.28), [("mg_ray_o0", 0.9, 5, 0.5), ("mg_ray_y1", 0.9, 2, 0.5), ("mg_leaf3", 0.7, 4, 0.2), ("dead1", 0.7, 2, 0.6)])
    if lod < 2:
        tag(mb, r, (0.05, -0.15, hh(0.05, -0.15)), 0.4)
    finish(o)


def _test(species, *args, n=(3, 3, 3), **kw):
    def f(mb, rng, lod):
        o, r = Out(mb, lod), random.Random("test" + species)
        hh = soil(mb, r, -0.5, 0.5, -0.3, 0.3, 0.04, -0.02, 10 if lod == 0 else 5 if lod == 1 else 2, 6 if lod == 0 else 3 if lod == 1 else 1)
        for i, (x, y) in enumerate(rows(r, (-0.16, 0.0, 0.17), n)):
            PLANT_KINDS[species]((species, i), i, (x, y, hh(x, y)), *args, **kw).emit(o)
        finish(o)
    return f


# ---------------------------------------------------------------- pictures of whole plants for level 2

def standalone(name):
    p = (0, 0, 0)
    return {"im_mari_o": lambda: marigold("im1", 1, p, 0.30, 0.26, "o"), "im_mari_y": lambda: marigold("im2", 1, p, 0.30, 0.26, "y"), "im_vinca_w": lambda: vinca("im3", 1, p, 0.28, 0.27, "w"),
            "im_vinca_p": lambda: vinca("im4", 1, p, 0.28, 0.27, "p"), "im_salvia": lambda: salvia("im5", 1, p, 0.38, 0.27), "im_celo_m": lambda: celosia("im6", 1, p, 0.44, 0.2, "m"), "im_celo_y": lambda: celosia("im7", 1, p, 0.44, 0.2, "y"),
            "im_mira_m": lambda: mirabilis("im8", 1, p, 0.48, 0.52, "m"), "im_mira_w": lambda: mirabilis("im9", 1, p, 0.48, 0.52, "w"), "im_zinnia_p": lambda: zinnia("im10", 1, p, 0.46, 0.27, "p"),
            "im_zinnia_r": lambda: zinnia("im11", 1, p, 0.46, 0.27, "r"), "im_comb": lambda: celosia("im12", 1, p, 0.36, 0.2, "m", "comb")}[name]()


def as_scene(mb):
    """The faces of a mesh builder as a scene of atlas.py, seen from the front (-Y): x right, y up, z to the eye."""
    from PIL import Image
    at_ = os.path.join(PC.REPO, PC.tex_path(SET))
    col = np.asarray(Image.open(at_).convert("RGBA"))
    srf = np.asarray(Image.open(at_.replace("_Color", "_Surf")).convert("RGBA"))
    m = A.Mat(col, None, srf[..., :2].astype(np.uint8), srf[..., 2] / 255.0, srf[..., 3] / 255.0, name="own")
    v, f, uv, c = [], [], [], []
    for face, u, mat, cc in zip(mb.faces, mb.uvs, mb.mats, mb.cols):
        if mat != MAT:
            continue
        k = len(v)
        cc = [cc] * len(face) if isinstance(cc[0], (int, float)) else cc
        for i, q, e in zip(face, u, cc):
            p = mb.co[i]
            v.append((p[0], p[2], -p[1])), uv.append((q[0] - 1.0 if q[0] >= 1.0 else q[0], q[1]))
            d = e[2]                                               # dryness as the shader paints it: towards straw
            c.append((1 + (1 - d) * 0.35, 1.0 - (1 - d) * 0.02, 1 - (1 - d) * 0.35, 1.0))
        f += [(k, k + i, k + i + 1) for i in range(1, len(face) - 1)]
    return [A.Mesh(v, f, uv, m, c)]


def photograph_plants(at_):
    """Cells im_*: called by tex_flowers.py after the parts are there."""
    import nature_lib as NL
    import tex_flowers as T
    for n in T.PLANTS:
        mb = NL.MB()
        standalone(n).emit(Out(mb, 0))
        at_.cell(n, as_scene(mb), pad=3, foot=True, thin=0.25, depth=0.55)
        print(n, mb.tris(), "triangles")


PIECES = [
    PC.Piece("Tree_FlowerBed", "flower_bed", bed_blocks, "bed", note="1 m bed: marigolds in half-buried hollow blocks; tiles along X"),
]
TESTS = [PC.Piece("Plant_T%s%s" % (k, "".join(str(x) for x in a[2:3])), "x", _test(k, *a, **kw), "landmark", levels=1) for k, a, kw in (
    ("vinca", (0.27, 0.26, "w"), {}), ("vinca", (0.27, 0.26, "p"), {}), ("salvia", (), {}), ("celosia", (0.42, 0.2, "m"), {}), ("celosia", (0.42, 0.2, "y"), {}), ("mirabilis", (0.48, 0.55, "m"), {"n": (0, 1, 1)}), ("mirabilis", (0.48, 0.55, "w"), {"n": (0, 1, 1)}),
    ("zinnia", (0.45, 0.26, "p"), {"n": (3, 2, 3)}), ("gomphrena", (), {}))]
TESTS.append(PC.Piece("Plant_Tcomb", "x", _test("celosia", 0.33, 0.2, "m", "comb"), "landmark", levels=1))
if os.environ.get("FLOWER_TESTS"):
    PIECES = PIECES + TESTS
KINDS = {}
