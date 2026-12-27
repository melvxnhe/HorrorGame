"""pl_flowers.py - plant family FLOWERS (asset quality update; orders/flowers.md): flower beds, sunflowers, front-garden mixes, the ring at the willow, single garden plants.

How it works. Every plant is first a skeleton (Plant: stems, leaves, heads, each with all its numbers), drawn from its own seed; then it is emitted for a level:
  level 0  stems as three-sided tubes, every leaf a folded, drooping sheet cut to its outline, petals one by one, cups, tubes, stamens
  level 1  the same plant with 55 % of the leaves (a little larger), each one kite, heads as one domed disc with the photographed head on it
  level 2  two crossed cards per plant with the photographed plant (cells im_*, made by tex_flowers.py out of the level 0 meshes of this file)
Pictures: tex_flowers.py, set Flowers; every leaf and petal lies flat in its cell, foot at x = 0, y = 0. One leaf material for everything = one draw call; soil and edging are two more.
Botany and shares of the states (bud, open, tired, brown) on the 15th of August: research/flowers_pots_crops.md chapters 2, 3, 6, 8. Imported by the pots builder: marigold(), vinca(), ... take
an Out and a place; see `Out` and `PLANT_KINDS`.
"""
import json
import math
import os
import random

import numpy as np

import pl_common as PC
import atlas as A

FAMILY = "flowers"
SET = "Flowers"
MAT = PC.leaf_material("IW_Plant_Flowers", SET, trans=0.75, gloss=0.42, bump=1.0, sway=0.022, flutter=0.006, under=0.10, dust=0.05, variation=0.30, inside=0.52, facet=0.55, give=0.05)
WARE = PC.plain_material("IW_Plant_BedWare", (1.0, 1.0, 1.0), PC.TEX + "/Plant_BedWare/Plant_BedWare_Color.png", smooth=0.07)
SOIL = "IW_Nature_Soil"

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
        "heart": ((0, 0.15, 0.36, 0.58, 0.80, 1), (5, 5, 5, 5, 5, 1)), "huge": ((0, 0.12, 0.30, 0.48, 0.66, 0.84, 1), (2, 5, 5, 5, 5, 5, 1))}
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
    def sheet(self, name, p, d, up, s=1.0, tess="leaf", droop=0.4, fold=0.25, twist=0.0, curl=0.0, ph=0.5, dry=1.0, wind=(0.7, 1.0), wide=1.0, mirror=False, start=0.0, solid=True, pivot=None, ripple=0.0):
        """One leaf or petal: from p along d, upper side to `up`; droop = total bend down along the length (rad), fold = V along the midrib (rad), curl = edges down, twist = turn of the tip, ripple = waves of the edge (metres)."""
        c = cells()[name]
        rows = outline(name, tess)
        d = unit(d)
        n = up - d * float(d @ up)
        n = unit(n) if float(n @ n) > 1e-8 else unit(np.cross(d, V(0.3, 1, 0.2)))
        x = np.cross(d, n)
        y0, y1 = rows[0][0], rows[-1][0]
        pos, prev = np.asarray(p, float) + d * ((start + min(y0, 0.0)) * s), y0                 # the lobes of a heart leaf lie behind its stalk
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
                lift = abs(q) * math.sin(fold) - curl * abs(q) * abs(f) + (ripple * f * f * math.sin(2.4 * i + 2.0 * f + 40 * ph) if ripple else 0.0)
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

    def disc(self, name, p, d, r, ph=0.5, roll=0.0, dry=1.0):
        """A head for level 1 (nine metres and more: five pixels): two triangles with the photographed head."""
        c = cells()[name]
        x0, y0, x1, y1 = c.window
        k = r / (min(x1 - x0, y1 - y0) / 2)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        d = unit(d)
        a = turned(unit(np.cross(d, V(0.2, 0.31, 1)) if abs(d[2]) < 0.95 else np.cross(d, V(1, 0.1, 0))), d, roll)
        b = np.cross(d, a)
        PC.sheet(self.mb, [[p + a * ((x - cx) * k) + b * ((y - cy) * k) for x in (x0, x1)] for y in (y0, y1)], [[c.uv(x, y) for x in (x0, x1)] for y in (y0, y1)], MAT, tuple(d), (1.0, 0.0, dry, ph))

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
        self.keep = (0.62, 1.20, "far")                            # level 1: share of the leaves, how much they grow, their outline
        self.stem_dry = 1.0

    def ph(self, n=None):
        self.n += 1
        return PC.phase(self.num, self.n if n is None else n)

    def stem(self, pts, r0, r1, strip=0, wind=(0.0, 0.6), sides=3, thin=False):
        self.stems.append((pts, r0, r1, strip, wind, sides, thin, self.ph(0)))

    def leaf(self, cell, p, d, up, s=1.0, tess="leaf", **k):
        self.leaves.append((cell, np.asarray(p, float), np.asarray(d, float), np.asarray(up, float), s, tess, self.ph(), self.rng.random(), k))

    def head(self, fn, *a, **k):
        self.heads.append((fn, a, k, self.ph(), self.rng.randrange(1 << 30)))

    def crown(self, n, h, w, z0=0.42, lo=-0.05, up=0.50, jit=0.06, wob=0.16):
        """n places for heads on the outline of a bush (h high, w wide): [(place, direction)], from the top down, evenly round it; no two at one height."""
        r, got = self.rng, []
        a0 = r.uniform(0, 6.28)
        for i in range(n):
            c = 1 - (1 - lo) * (i + 0.5) / n
            a = a0 + i * 2.399963 + r.gauss(0, 0.16)
            sn = math.sqrt(max(0.0, 1 - c * c))
            got.append((self.p + out(a) * (sn * w * 0.5 * (1 + r.gauss(0, jit * 1.6))) + UP * (h * (z0 + (1 - z0) * c) * (1 + r.gauss(0, jit))), unit(out(a) * sn + UP * (max(c, 0) + up) + V(0, -0.22, 0) + V(r.gauss(0, wob), r.gauss(0, wob), 0))))
        return got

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
            g = 1.16 if self.h < 0.6 else 1.0                      # the thin tops drop out of the small picture: a low plant is shown a little larger to cover the same,
            thin = self.far.startswith(("im_zinnia", "im_sun", "im_fuyo"))              # a tall one with few leaves broader and with more pictures
            m = 5 if thin and self.h >= 0.6 else 2 if self.h < 0.6 else 3
            wide = 1.30 if m == 5 else 1.02 * g
            for k in range(m):
                a = self.yaw + k * math.pi / m * 0.9
                side = out(a)
                self_n = unit(np.cross(side, UP) * 0.5 + UP * 0.6)
                o.card(self.far, self.p - UP * 0.006, side * (1 if self.num % 2 else -1), UP, self.h * g, w=self.w * wide if self.w else None, ph=PC.phase(self.num, 3 + k * 5), nor=self_n)
            if m == 5 and self.far.startswith("im_zinnia"):        # its thin picture melts away: the body of a leafy bush behind it, with pink flowers as well
                for k in range(2):
                    side = out(self.yaw + 0.4 + k * 1.5)
                    o.card("im_fuyo", self.p - UP * 0.006, side, UP, self.h * 0.86, w=self.w * 1.25, ph=PC.phase(self.num, 9 + k), nor=unit(np.cross(side, UP) * 0.5 + UP * 0.6))
            for fn, a, k, ph, seed in self.heads:                  # only large heads are still there one by one
                if fn in (h_zinnia, h_fuyo) and self.h >= 0.6:
                    fn(o, random.Random(seed), ph, *a, **k)
                if fn is h_sunflower:
                    o.disc("su_front" + ("" if a[2] == "open" else "_old"), a[0], a[1], 0.135 * a[3], ph)
            return
        for pts, r0, r1, strip, wind, sides, thin, ph in self.stems:
            if o.lod == 0:
                o.tube(pts, r0, r1, strip, sides, ph, wind, self.stem_dry)
            elif not thin and o.lod == 1:
                o.tube(pts if len(pts) > 5 else [pts[0], pts[-1]], max(r0, 0.0040), max(r1, 0.0032), strip, 1, ph, wind, self.stem_dry)
        keep, grow, far = (1.0, 1.0, "") if o.lod == 0 else self.keep
        for cell, p, d, up, s, tess, ph, rank, k in self.leaves:
            if rank < keep:
                o.sheet(cell, p, d, up, s * grow, tess if o.lod == 0 else "flat" if tess == "strip" else far, ph=ph, **k)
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

def h_marigold(o, r, ph, p, d, state="open", c="o", s=1.0, stalk=None, dry=1.0, lite=False):
    """lite: the photographed head on a cushion of two rings (30 triangles instead of 85): most heads of a full bed; the ones a player bends over have their petals one by one."""
    d = unit(d)
    if stalk is not None and lite:
        if o.lod == 0:
            o.tube([stalk, p - d * 0.004 * s], 0.0024, 0.0030 * s, 0, 1, ph, (0.6, 1.0))
    elif stalk is not None:
        if o.lod == 0:
            o.tube([stalk, (np.asarray(stalk) + p) / 2 + V(r.gauss(0, .003), r.gauss(0, .003), 0), p - d * 0.018 * s], 0.0011, 0.0017 * s, 0, 3, ph, (0.6, 1.0))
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
        return o.disc("mg_front_" + c, p + d * 0.004, d, 0.0245 * s, ph, r.uniform(0, 6), dry)
    if lite:
        if d[2] < 0.80:
            o.cone("mg_cup", p - d * 0.020 * s, d, 0.0024 * s, 0.0062 * s, 0.019 * s, 3, ph)
        o.dome("mg_front_" + c, p - d * 0.001 * s, d, (0.0245 if state == "open" else 0.0200) * s, 0.0125 * s, 7, ph, roll=r.uniform(0, 6), rings=2, down=r.uniform(0.08, 0.30) + (0.55 if state == "tired" else 0), wave=0.0024 * s, rng=r, dry=dry * (1.0 if state == "open" else 0.60))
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


def h_vinca(o, r, ph, p, d, state="open", c="w", s=1.0, lite=False):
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
        return o.disc("vi_front_" + c, p, d, 0.0275 * s, ph, r.uniform(0, 6))
    if lite:                                                       # flat as it is: one disc, its rim uneven, on its tube
        o.tube([foot, p], 0.0016 * s, 0.0020 * s, 0, 1, ph, (1, 1))
        return o.dome("vi_front_" + c, p, d, 0.0275 * s, -0.002 * s, 8, ph, roll=r.uniform(0, 6), cup=r.uniform(0.0, 0.22), wave=0.0034 * s, rng=r)
    o.tube([foot, p], 0.0011 * s, 0.0016 * s, 0, 3, ph, (1, 1))
    k0 = r.uniform(0, 6)
    a = unit(np.cross(d, V(0.2, 0.31, 1)) if abs(d[2]) < 0.95 else np.cross(d, V(1, 0.1, 0)))
    limp = 0.9 if state == "tired" else 0.0
    for i in range(5):                                             # propeller: every lobe tilted, one edge over the next
        e = turned(a, d, k0 + i * 2 * math.pi / 5 + r.gauss(0, 0.04))
        n = turned(d, e, 0.20)
        lift = r.gauss(0.10, 0.07) + limp * r.uniform(0.4, 1.0)
        o.sheet("vi_petal_%s%d" % (c, r.randrange(2)), p + e * 0.0006, e * math.cos(lift) + d * math.sin(lift), n, s * r.uniform(0.95, 1.05), "petal", droop=r.uniform(0.05, 0.40), fold=r.uniform(-0.10, 0.10), ph=ph, wind=(1, 1))


def h_salvia(o, r, ph, p, d, state="fresh", s=1.0, length=0.13, lite=False):
    """A spike: red cups in whorls; the lower ones fade to beige and drop. lite: three crossed pictures of the spike with single cups that stand out of them (30 triangles instead of 100)."""
    d = unit(d)
    if o.lod:
        cell = {"young": "sa_spike_fresh"}.get(state, "sa_spike_" + state)
        h = length * 1.04
        for k in range(2):
            a = k * 1.57 + 0.3
            o.card(cell, p, unit(np.cross(d, out(a))), d, h, w=0.072 * s * (0.7 if state == "young" else 1.0), ph=ph, wind=(0.8, 1), solid=True, r=(0.9, 1))
        return
    if lite:
        a0 = r.uniform(0, 1.0)
        for k in range(3):
            o.card({"young": "sa_spike_fresh"}.get(state, "sa_spike_" + state), p, unit(np.cross(d, out(a0 + k * 1.05))), d, length * 1.05, w=0.070 * s * (0.7 if state == "young" else 1.0), ph=ph, wind=(0.8, 1), solid=True, r=(0.9, 1))
        for i in range(12 if state != "young" else 6):
            t = 0.08 + 0.72 * (i + r.random()) / 12
            e = turned(unit(np.cross(d, V(0.3, 1, 0.1))), d, i * 2.399963)
            dd = unit(e * (0.95 - 0.35 * t) + d * (0.7 + 0.8 * t))
            old = state == "brown" or state == "half" and t < 0.45
            o.sheet("sa_calyx_old" if old else "sa_calyx%d" % (i % 2), p + d * length * t + e * 0.003, dd, unit(e + d * 0.15), s * r.uniform(1.35, 1.75), "flat", droop=0, fold=0, ph=ph, wind=(1, 1))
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


def h_plume(o, r, ph, p, d, c="m", s=1.0, length=0.16, foot=0.25, lite=False):
    """Feather celosia: a cone of dry, shining side spikes, pale at the foot. lite (the small ones from the axils): three crossed pictures and a few spikes that leave them."""
    d = unit(d)
    if o.lod:
        for k in range(2):
            o.card("ce_plume_" + c, p, unit(np.cross(d, out(k * 1.57 + 0.4))), d, length * 1.12, w=0.082 * s, ph=ph, wind=(0.7, 1), solid=True, r=(0.85, 1))
        return
    if lite:
        a0 = r.uniform(0, 1.0)
        for k in range(3):
            o.card("ce_plume_" + c, p, unit(np.cross(d, out(a0 + k * 1.05))), d, length * 1.12, w=0.082 * s, ph=ph, wind=(0.7, 1), solid=True, r=(0.85, 1))
        for i in range(8):
            t = 0.05 + 0.6 * (i + r.random()) / 8
            e = turned(unit(np.cross(d, V(0.3, 1, 0.1))), d, i * 2.399963)
            o.sheet("ce_spike_%s%d" % (c, i % 2), p + d * length * t, unit(e * 0.7 + d), unit(e + d * 0.1), s * r.uniform(0.7, 1.0), "flat", 0, 0, wide=1.5, ph=ph, wind=(0.9, 1))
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


def h_comb(o, r, ph, p, d, s=1.0, w=0.11, h=0.055, n=22):
    """Cockscomb: a thick cushion of velvet folded like a brain (the lips are in the picture, the waves of the crest in the mesh), as broad as a hand and as thick as two or three fingers, on a flank that widens out of the
    stalk like a fan. n = 24 the head, 6 a small one from an axil."""
    d = unit(d)
    top, side = cells()["ce_brain"], cells()["ce_crest"].rect
    big = n > 10
    M = ((24, 7), (10, 4))[not big][o.lod]
    a = unit(np.cross(d, out(r.uniform(-0.5, 0.5) + math.pi / 2)))                      # across: mostly parallel to the bed
    b = np.cross(d, a)
    A_, B_ = w * 0.5 * s, min(0.032, 0.13 * w + 0.010) * s
    k1, k2, k3 = (r.uniform(0, 6.28) for _ in range(3))
    ox, oy, fl = r.uniform(0.0, 0.05), r.uniform(0.0, 0.03), r.choice((-1, 1))
    arch, skew = r.uniform(0.9, 1.6), r.uniform(-0.14, 0.14)
    near = o.lod == 0
    turns = max(1, int(round(4 * (A_ + B_) / 0.48)))               # how often the picture of the flank goes round, there and back
    # rows from the crest to the stalk: share of the breadth, how far below the crest (in half breadths)
    prof = ((0.0, 0.0), (0.58, 0.10), (0.92, 0.46), (1.02, 0.95), (0.80, 1.45))
    R, U, side_from = [], [], len(prof) - 2
    pts = []
    for i in range(M):
        t = 2 * math.pi * i / M
        c, e = math.cos(t), math.sin(t)
        pts.append((math.copysign(abs(c) ** 0.80, c), math.copysign(abs(e) ** 0.70, e), t))
    pts.append(pts[0])

    def crest(x, y):                                               # height of the crest line: a fan, its rim in waves of 3 to 4 cm
        z = h * s * (0.64 + 0.36 * math.cos(arch * x) + skew * x)
        return z + (0.0062 * s * (1.0 if big else 0.6) * math.sin(x * A_ / (0.0056 * s) + 1.5 * y + k1) * (0.6 + 0.4 * math.sin(2.3 * x + k2)) if near else 0)
    for j, (q, down) in enumerate(prof):
        row = []
        for ex, ey, t in pts:
            sway = 0.20 * math.sin(ex * 5.2 + k3) * (1 - 0.6 * abs(ex)) * (1 if near else 0.5)                        # the whole crest runs in a slack S over the stalk
            wave = 1 + (0.09 * math.sin(5 * t + k1) + 0.10 * math.sin(9 * t + k2) * near) * min(1.0, q)
            x, y = ex * (0.80 + 0.20 * q) * (wave if q > 0.5 else 1), ey * q * wave + sway
            row.append(p + a * (x * A_) + b * (y * B_) + d * max(crest(x, y) - down * B_ * (1 + 0.25 * math.sin(3 * t + k3)), h * s * 0.16))
        R.append(row)
    for f, q, bb in ((0.42, 0.50, 0.62), (0.0, 0.0085 / A_ * s, 0.0055 / B_ * s)):
        R.append([p + a * (ex * A_ * q) + b * (ey * B_ * bb) + d * (h * s * f * (0.7 + 0.3 * math.cos(arch * ex))) for ex, ey, t in pts])
    for j in range(len(R)):
        row = []
        for i, q in enumerate(R[j]):
            if j <= side_from:                                     # the crest: seen from above, let down over the rim
                e = np.asarray(q) - p
                x, y = float(e @ a) * fl + 0.08 + ox, float(e @ b) * (1.0 + 0.5 * prof[j][1]) + 0.044 + oy
                x, y = (abs(((v + 1.0) % 2.0) - 1.0) for v in (x / top.window[2], y / top.window[3]))
                row.append(top.uv((0.01 + 0.98 * x) * top.window[2], (0.01 + 0.98 * y) * top.window[3]))
        U.append(row)
    flank = [[(side[0] + (side[2] - side[0]) * (0.01 + 0.98 * abs(((2.0 * turns * i / M) % 2.0) - 1.0)), side[1] + (side[3] - side[1]) * v) for i in range(M + 1)] for v in (0.985, 0.80, 0.42, 0.02)]
    use = ((0, 1, 2, 3), (3, 4, 5, 6)) if near else ((0, 3), (3, 5, 6)) if big else ((0, 3), (3, 6))
    ext = [[k[-2]] + list(k) + [k[1]] for k in ([R[j] for j in range(7)] if near else [R[j] for j in (0, 3, 5, 6)])]
    nor = dict(zip(range(7) if near else (0, 3, 5, 6), ([np.asarray(q) for q in k[1:-1]] for k in PC._grid_normals(ext))))
    mid = np.mean([np.asarray(q) for q in R[3][:-1]], 0)
    if sum(float(nor[3][i] @ (np.asarray(R[3][i]) - mid)) for i in range(M)) < 0:
        nor = {k: [-q for q in v] for k, v in nor.items()}
    nor[0] = [unit(q * 0.3 + d) for q in nor[0]]
    col = (1.0, 0.1, r.uniform(0.86, 1.0), ph)
    for k, part in enumerate(use):
        PC.sheet(o.mb, [R[j] for j in part], [U[j] if k == 0 else flank[j - 3] for j in part], MAT, [[tuple(q) for q in nor[j]] for j in part], col)


def h_mirabilis(o, r, ph, p, d, state="open", c="m", s=1.0, lite=False):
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
        o.disc("mi_limb_" + c, p, d, 0.0170 * s, ph, r.uniform(0, 6))
        return o.sheet("mi_tube_" + c, foot, d, unit(V(0, -1, 0.4)), s, "flat", 0, 0, ph=ph, wind=(1, 1))
    if lite:
        o.sheet("mi_tube_" + c, foot, d, unit(V(0.2, -1, 0.4)), s, "flat", 0, 0, ph=ph, wind=(1, 1))
        return o.dome("mi_limb_" + c, p - d * 0.001, d, 0.0170 * s, -0.004 * s, 7, ph, roll=r.uniform(0, 6), cup=0.12, wave=0.0018, rng=r)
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


def h_zinnia(o, r, ph, p, d, state="open", c="p", s=1.0, lite=False):
    d = unit(d)
    if state == "bud":
        o.cone("zi_cup", p - d * 0.014 * s, d, 0.002, 0.0060 * s, 0.013 * s, 5 if o.lod == 0 else 3, ph)
        return o.dome("zi_core", p - d * 0.001, d, 0.0066 * s, 0.004 * s, 5 if o.lod == 0 else 4, ph)
    rc = "f" if state == "tired" else c
    if o.lod:
        return o.disc("zi_front_" + c, p, d, 0.0290 * s, ph, r.uniform(0, 6), 0.55 if state == "tired" else 1.0)
    if lite:
        o.cone("zi_cup", p - d * 0.015 * s, d, 0.0024 * s, 0.0090 * s, 0.015 * s, 3, ph)
        o.dome("zi_front_" + c, p, d, 0.0285 * s, 0.007 * s, 8, ph, roll=r.uniform(0, 6), rings=2, down=r.uniform(0.05, 0.25) + (0.5 if state == "tired" else 0.0), wave=0.003 * s, rng=r, dry=0.5 if state == "tired" else 1.0)
        return o.dome("zi_core", p + d * 0.0058 * s, d, 0.0066 * s, 0.0042 * s, 5, ph, uv_r=0.0086)
    o.cone("zi_cup", p - d * 0.015 * s, d, 0.0022 * s, 0.0086 * s, 0.015 * s, 6, ph)
    a = unit(np.cross(d, V(0.2, 0.31, 1)) if abs(d[2]) < 0.95 else np.cross(d, V(1, 0.1, 0)))
    k0 = r.uniform(0, 6)
    sag = r.uniform(0.5, 1.0) if state == "tired" else 0.0
    for j, (n, sz, li, r0) in enumerate(((12, 1.0, 0.02, 0.0052), (9, 0.82, 0.26, 0.0042), (7, 0.62, 0.56, 0.0034))):
        for i in range(n):
            if state == "tired" and r.random() < 0.18:
                continue
            e = turned(a, d, k0 + j * 0.25 + i * 2 * math.pi / n + r.gauss(0, 0.05))
            lift = li + r.gauss(0, 0.07) - sag * 0.7
            cell = "zi_ray_f" if rc == "f" else "zi_ray_%s%d" % (rc, r.randrange(2))
            o.sheet(cell, p + e * r0 * s + d * 0.0013 * j, e * math.cos(lift) + d * math.sin(lift), d, s * sz * r.uniform(0.92, 1.08), "ray" if j == 0 else "ray2", droop=r.uniform(0.15, 0.55) + sag * 0.5, fold=r.uniform(-0.3, 0.0),
                    twist=r.gauss(0, 0.08), ph=ph, wind=(1, 1))
    o.dome("zi_core", p + d * 0.0034 * s, d, 0.0070 * s, (0.008 if state == "tired" else 0.0050) * s, 6, ph, roll=k0, uv_r=0.0086)


def h_gomphrena(o, r, ph, p, d, s=1.0):
    d = unit(d)
    f = unit(V(r.gauss(0, 0.25), -0.75, 0.66))                     # the ball looks to where the walker stands; a second picture across it for the side
    e = unit(d - f * np.dot(d, f) + V(0, 0, 0.001))
    o.sheet("go_head", p - e * 0.010 * s, e, f, s * 1.1, "flat", 0, 0, ph=ph, wind=(1, 1))
    if o.lod == 0:
        o.sheet("go_head", p - d * 0.009 * s - f * 0.0075 * s, d, unit(np.cross(d, f)), s * 0.80, "flat", 0, 0, ph=ph, wind=(1, 1))
        t = out(r.uniform(0, 6.28))                                # and a third one that lies across the stalk: from above no ball is a line
        o.sheet("go_head", p + d * 0.003 * s - t * 0.0085 * s, t, d, s * 0.90, "flat", 0, 0, ph=ph, wind=(1, 1))


# ---------------------------------------------------------------- the bed plants

def pick(r, states):
    """states: (name, share) ..."""
    x = r.random() * sum(q[1] for q in states)
    for n, w in states:
        x -= w
        if x <= 0:
            return n
    return states[-1][0]


def marigold(seed, num, p, h=0.27, w=0.26, c="o", states=(("open", 74), ("bud", 10), ("tired", 7), ("old", 9)), heads=13, full=0.22, up=0.5, odd=0.11, big=1.0):
    """French marigold in a good August: a low bush of feather leaves, closed over with heads. heads = how many, full = share of those whose petals are single, up = how much they look to the sky, odd = share of brown-red heads among the orange,
    big = size of the heads (1 = French, 4 to 7 cm; 1.2 = African, up to 9 cm)."""
    q = Plant(seed, num, p, "im_mari_" + ("y" if c == "y" else "o"), h * 1.02, w * 1.18)
    q.keep = (0.62, 1.25, "far")
    r = q.rng
    n = 5
    a0 = r.uniform(0, 6.28)
    for i in range(n):
        az = a0 + i * 2 * math.pi / n + r.gauss(0, 0.25)
        lean = 0.15 if i == 0 else r.uniform(0.55, 1.0)
        ln = h * (0.78 if i == 0 else r.uniform(0.62, 0.84)) / math.cos(lean * 0.55)
        pts = q.path(q.p + out(az) * 0.006 - UP * 0.01, unit(out(az) * math.tan(lean) * (w / h) + UP), ln, 2, 0.8)
        q.stem([pts[0], pts[-1]], 0.0032, 0.0018, 1 if r.random() < 0.6 else 0, (0.0, 0.7))
        for k in range(3):
            t = 0.36 + 0.60 * (k + r.uniform(0.2, 0.6)) / 3
            b, dd = at(pts, t)
            ax = az + (k % 2) * 1.57 + r.gauss(0, 0.3)
            for sgn in (0, math.pi):
                e = out(ax + sgn, r.uniform(0.15, 0.75))
                old = t < 0.48 and r.random() < 0.30
                q.leaf("mg_leaf3" if old else "mg_leaf%d" % r.randrange(3), b, unit(e + dd * 0.35), UP + e * 0.2, r.uniform(0.80, 1.10) * (1.05 - 0.20 * t), "strip", droop=r.uniform(0.3, 1.0) + (0.7 if old else 0), fold=0,
                       twist=r.gauss(0, 0.35), wind=(0.2 + 0.5 * t, 0.5 + 0.5 * t), dry=r.uniform(0.45, 0.75) if old else 1.0)
        for k in range(2):                                         # the inside of the bush: leafy shoots
            t = 0.12 + 0.34 * k + r.uniform(0, 0.1)
            b, dd = at(pts, t)
            e = out(az + (k * 2 - 1) * 1.1 + r.gauss(0, 0.4), r.uniform(0.25, 0.8))
            q.leaf("mg_spray%d" % (1 if k == 0 and r.random() < 0.35 else 0), b, unit(e + dd * 0.4), UP + e * 0.3, r.uniform(0.95, 1.25), "strip", droop=r.uniform(0.2, 0.7), fold=0, twist=r.gauss(0, 0.3), wind=(0.2 * t, 0.3 + 0.5 * t), dry=0.85 if k == 0 else 1.0)
    for i, (hp, f) in enumerate(q.crown(int(round(heads * r.uniform(0.9, 1.1))), h, w * 1.02, 0.44, -0.10, up)):
        st = pick(r, states)
        if st == "bud":
            hp = hp + UP * 0.012
        base = q.p + (hp - q.p) * (0.66 if w < 0.36 else 0.50) - UP * 0.010          # a stalk long enough to come out of the leaves: no head floats
        q.head(h_marigold, hp, f, st, c if r.random() > (odd if c == "o" else 0.04) else "m" if c == "o" else "o", big * r.uniform(1.04, 1.50) * (0.75 if st == "old" else 1), stalk=base, lite=st in ("open", "tired") and r.random() > full)
    return q


def vinca(seed, num, p, h=0.27, w=0.26, c="w", states=(("open", 80), ("bud", 16), ("tired", 4)), flowers=17, full=0.30, up=0.62):
    """Madagascar periwinkle: the healthiest flower of August; dense, crosswise leaves, flat propellers all over it."""
    q = Plant(seed, num, p, "im_vinca_" + c, h * 1.02, w * 1.16)
    q.keep = (0.60, 1.25, "far")
    r = q.rng
    n = 6
    a0 = r.uniform(0, 6.28)
    for i in range(n):
        az = a0 + i * 2 * math.pi / (n - 1) + r.gauss(0, 0.2)
        lean = 0.1 if i == 0 else r.uniform(0.5, 1.0)
        ln = h * (0.86 if i == 0 else r.uniform(0.66, 0.88)) / math.cos(lean * 0.5)
        pts = q.path(q.p + out(az) * 0.008 - UP * 0.01, unit(out(az) * math.tan(lean) * (w / h) + UP), ln, 2, 0.9, 0.08)
        q.stem(pts, 0.0030, 0.0016, 1 if r.random() < 0.3 else 0, (0.0, 0.6))
        for k in range(3):                                         # the inside of the bush
            t = 0.10 + 0.26 * k + r.uniform(0, 0.1)
            b, dd = at(pts, t)
            e = out(az + (k - 1) * 1.6 + r.gauss(0, 0.4), r.uniform(0.3, 0.9))
            q.leaf("vi_spray%d" % r.randrange(2), b, unit(e + dd * 0.5), UP + e * 0.3, r.uniform(0.95, 1.22), "strip", droop=r.uniform(0.1, 0.6), fold=0, twist=r.gauss(0, 0.3), wind=(0.2 * t, 0.3 + 0.5 * t))
        nodes = 3
        for k in range(nodes):
            t = 0.46 + 0.54 * (k + r.uniform(0.3, 0.6)) / nodes
            b, dd = at(pts, t)
            ax = az + (k % 2) * 1.57 + r.gauss(0, 0.2)
            for sgn in (0, math.pi):
                e = out(ax + sgn, r.uniform(0.05, 0.55))
                q.leaf("vi_leaf%d" % (3 if r.random() < 0.06 else r.randrange(3)), b, unit(e + dd * 0.25), UP + e * 0.1, r.uniform(1.0, 1.32) * (1.0 - 0.15 * t), "oval", droop=r.uniform(0.1, 0.7), fold=r.uniform(0.1, 0.4), twist=r.gauss(0, 0.25),
                       wind=(0.2 + 0.5 * t, 0.4 + 0.5 * t))
    for hp, f in q.crown(int(round(flowers * r.uniform(0.9, 1.1))), h, w, 0.46, -0.05, up):
        st = pick(r, states)
        q.head(h_vinca, hp, f if st != "bud" else unit(f + UP), st, c, 1.16 - 0.42 * r.random() ** 1.6, lite=st == "open" and r.random() > full)          # young flowers are smaller: no field of equal plates
    return q


def salvia(seed, num, p, h=0.36, w=0.26, states=(("fresh", 60), ("young", 14), ("half", 18), ("brown", 8)), spikes=9, full=0.20):
    """Scarlet sage: quilted leaves in pairs, red spikes side by side that fade from below."""
    q = Plant(seed, num, p, "im_salvia", h * 1.0, w * 1.12)
    q.keep = (0.62, 1.22, "far")
    r = q.rng
    n = 5
    a0 = r.uniform(0, 6.28)
    for i in range(n):
        az = a0 + i * 2 * math.pi / (n - 1) + r.gauss(0, 0.25)
        lean = 0.08 if i == 0 else r.uniform(0.40, 0.85)
        ln = h * 0.62 * (0.98 if i == 0 else r.uniform(0.80, 1.0)) / math.cos(lean * 0.45)
        pts = q.path(q.p + out(az) * 0.008 - UP * 0.01, unit(out(az) * math.tan(lean) * (w / h) * 1.2 + UP), ln, 2, 1.0, 0.08)
        q.stem(pts, 0.0038, 0.0022, 0, (0.0, 0.55))
        for k in range(3):
            t = 0.42 + 0.58 * (k + r.uniform(0.4, 0.7)) / 3
            b, dd = at(pts, t)
            ax = az + (k % 2) * 1.57 + r.gauss(0, 0.2)
            for sgn in (0, math.pi):
                e = out(ax + sgn, r.uniform(-0.15, 0.45))
                old = t < 0.55 and r.random() < 0.22
                q.leaf("sa_leaf2" if old else "sa_leaf%d" % r.randrange(2), b, unit(e + dd * 0.2), UP + e * 0.15, r.uniform(0.85, 1.15) * (1.08 - 0.22 * t), "leaf" if k == 2 else "kite", droop=r.uniform(0.4, 1.1), fold=r.uniform(0.15, 0.45), twist=r.gauss(0, 0.2),
                       wind=(0.15 + 0.4 * t, 0.4 + 0.5 * t), dry=0.7 if old else 1.0)
        for k in range(3):                                         # the inside of the bush
            t = 0.10 + 0.27 * k + r.uniform(0, 0.08)
            b, dd = at(pts, t)
            e = out(az + (k - 1) * 1.8 + r.gauss(0, 0.4), r.uniform(0.3, 0.8))
            q.leaf("sa_spray%d" % (1 if k == 0 and r.random() < 0.35 else 0), b, unit(e + dd * 0.4), UP + e * 0.3, r.uniform(0.88, 1.08), "strip", droop=r.uniform(0.3, 0.8), fold=0, twist=r.gauss(0, 0.3), wind=(0.1, 0.5), dry=0.85 if k == 0 else 1.0)
    for k, (hp, f) in enumerate(q.crown(int(round(spikes * r.uniform(0.9, 1.1))), h * 0.70, w * 0.90, 0.55, 0.12, 1.6, wob=0.10)):
        st = pick(r, states)
        sl = r.uniform(0.115, 0.150) * (1.12 if k == 0 else 1.0) * h / 0.36
        q.head(h_salvia, hp - UP * 0.012, unit(f + UP * 1.4), st, r.uniform(1.05, 1.22), sl * (0.65 if st == "young" else 1.0), lite=r.random() > full)
    return q


def celosia(seed, num, p, h=0.42, w=0.20, c="m", form="plume", side=4, leaves=22):
    """Celosia: one strong stem, alternate leaves, a feather (or a comb) on top and small ones from the axils."""
    q = Plant(seed, num, p, "im_celo_" + c if form == "plume" else "im_comb", h * 1.0, w * 1.3)
    q.keep = (0.55, 1.25, "far")
    r = q.rng
    top = h * (0.56 if form == "plume" else 0.80)
    lean = r.uniform(0, 0.12)
    az = r.uniform(0, 6.28)
    pts = q.path(q.p - UP * 0.01, unit(out(az) * lean + UP), top, 3, 0.2, 0.05)
    q.stem(pts, 0.0062, 0.0045, 1, (0.0, 0.4), 3)
    n = leaves
    for k in range(n):
        t = 0.08 + 0.92 * (k + 0.5) / n
        b, dd = at(pts, t)
        e = out(az + k * 2.399963 + r.gauss(0, 0.25), r.uniform(0.0, 0.65))
        old = t < 0.30 and r.random() < 0.35
        q.leaf("ce_leaf2" if old else "ce_leaf%d" % (1 if r.random() < (0.30 if c == "m" else 0.0) else 0), b + e * 0.004, unit(e + dd * 0.15), UP + e * 0.1, max(1.0, h / 0.6) * r.uniform(0.85, 1.15) * (1.15 - 0.45 * t), "leaf" if k % 3 == 0 else "kite", droop=r.uniform(0.4, 1.2), fold=r.uniform(0.2, 0.5),
               twist=r.gauss(0, 0.3), wind=(0.1 + 0.3 * t, 0.4 + 0.5 * t), dry=0.7 if old else 1.0)
    tip, dd = at(pts, 1.0)
    if form == "plume":
        ln = h - top
        fat = max(1.0, ln / 0.20) ** 0.75
        q.head(h_plume, tip - dd * 0.012, unit(dd + UP * 0.6), c, r.uniform(1.10, 1.30) * fat, ln + 0.012)
        for k in range(side):
            t = r.uniform(0.62, 0.98)
            b, dd = at(pts, t)
            e = out(az + k * 6.283 / side + r.uniform(-0.4, 0.4), 0.6)
            m = b + e * r.uniform(0.04, 0.07) * min(1.4, h / 0.42) + UP * 0.02
            q.stem([b, m], 0.0022, 0.0016, 1, (0.3, 0.6), 3, True)
            q.head(h_plume, m, unit(e * 0.40 + UP), c, r.uniform(0.62, 0.82) * fat, ln * r.uniform(0.42, 0.62), lite=True)
    else:
        big = r.uniform(0.92, 1.18)
        q.head(h_comb, tip - dd * 0.004, unit(dd + UP * 0.5 + V(0, -0.20, 0)), 1.0, 0.150 * big, (h - top) * r.uniform(1.0, 1.12), n=24)
        for k in range(side - 2):                                  # small combs from the axils
            t = r.uniform(0.70, 0.92)
            b, dd = at(pts, t)
            e = out(az + k * 2.6 + r.random(), 0.7)
            m = b + e * 0.05 + UP * 0.015
            q.stem([b, m], 0.0024, 0.0020, 1, (0.3, 0.6), 3, True)
            q.head(h_comb, m, unit(e * 0.5 + UP + V(0, -0.2, 0)), 0.72, 0.075 * big, 0.046, n=6)
    return q


def mirabilis(seed, num, p, h=0.48, w=0.55, c="m", stems=5, states=(("open", 62), ("bud", 24), ("string", 9), ("seed", 5)), dens=1.0, full=0.15):
    """Four-o'clock: a bush of forked, swollen stems, limp heart leaves in pairs, bunches at the tips. Open from the late afternoon on."""
    q = Plant(seed, num, p, "im_mira_" + c, h * 1.02, w * 1.1)
    q.keep = (0.55, 1.25, "far")
    r = q.rng
    big = min(1.45, max(1.0, h / 0.5) ** 0.75)

    def spray(b, dd, az, t, s=1.0):                                # a leafy shoot: closes the bush on few triangles
        e = out(az, r.uniform(0.1, 0.8))
        q.leaf("mi_spray", b, unit(e + dd * 0.35), UP + e * 0.5, r.uniform(0.85, 1.1) * s * big, "strip", droop=r.uniform(0.3, 0.9), fold=0, twist=r.gauss(0, 0.3), wind=(0.2 + 0.3 * t, 0.5 + 0.4 * t))
    a0 = r.uniform(0, 6.28)

    def leaves(b, dd, ax, t, s):
        for sgn in (0, math.pi):
            e = out(ax + sgn, r.uniform(-0.25, 0.45))
            old = t < 0.35 and r.random() < 0.4
            q.leaf("mi_leaf2" if old else "mi_leaf%d" % r.randrange(2), b, unit(e + dd * 0.2), UP + e * 0.25, s * big * r.uniform(0.85, 1.12), "leaf" if t > 0.7 else "kite", droop=r.uniform(0.4, 1.2), fold=r.uniform(0.1, 0.45), twist=r.gauss(0, 0.25), wind=(0.2 + 0.4 * t, 0.5 + 0.5 * t),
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
        for k in range(4 if h > 0.6 else 0):                       # a high one is closed in its middle as well
            b, dd = at(pts, 0.35 + 0.2 * k)
            spray(b, dd, az + (k * 2 - 3) * 1.1 + r.gauss(0, 0.3), 0.4, 1.05)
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
            for k in range(2 if h > 0.6 else 1):
                spray(m + (tip - m) * k * 0.7, dm, az + (1.1 if f else -1.1) + r.uniform(-1.3, 1.3), 0.6, 0.85)
            for g in range(2):
                d3 = unit(dt + out(az + r.uniform(0, 6.28)) * 0.6 + UP * 0.3)
                p3 = q.path(tip, d3, h * r.uniform(0.10, 0.20), 2, 0.3, 0.08)
                q.stem(p3, 0.0026, 0.0016, 0, (0.5, 0.9), 3, True)
                e3, de = at(p3, 1.0)
                leaves(e3 - de * 0.012, de, ax + 1.2 + g, 0.85, 0.72)
                if g == 0 or h > 0.6:
                    spray(p3[0], de, r.uniform(0, 6.28), 0.8, 0.70)
                if r.random() > dens:
                    continue
                nb = r.randint(4, 5)
                a1 = r.uniform(0, 6.28)
                for k in range(nb):                              # the bunch
                    st = pick(r, states)
                    fd = unit(out(a1 + k * 6.28 / nb) * 0.75 + UP * 0.7 + V(0, -0.25, 0))
                    col = c if r.random() < 0.88 else ("w" if c == "m" else "m")
                    q.head(h_mirabilis, e3 + fd * 0.038, fd, st, col, r.uniform(1.05, 1.30), lite=r.random() > full)
    return q


def zinnia(seed, num, p, h=0.45, w=0.26, c="p", stems=7, states=(("open", 74), ("bud", 12), ("tired", 14)), nodes=4, full=0.30):
    """Zinnia: stiff stems with clasping pairs of leaves, roofed heads on long bare stalks, uneven heights."""
    q = Plant(seed, num, p, "im_zinnia_" + c, h * 1.0, w * 1.15)
    q.keep = (0.60, 1.22, "far")
    r = q.rng
    big = min(1.5, max(1.0, h / 0.5) ** 0.7)
    a0 = r.uniform(0, 6.28)
    for i in range(stems):
        az = a0 + i * 2.399963 + r.gauss(0, 0.2)
        k = math.sqrt(i / max(1, stems - 1))
        lean = 0.05 + 0.72 * k * r.uniform(0.85, 1.1)
        ln = h * (0.97 - 0.36 * k * k * r.uniform(0.7, 1.25)) / math.cos(lean * 0.5)
        pts = q.path(q.p + out(az) * 0.010 - UP * 0.01, unit(out(az) * math.tan(lean) * (w / h) * 1.7 + UP), ln, 2, 0.7, 0.08)
        q.stem(pts, 0.0042, 0.0026, 0, (0.0, 0.8))
        for k in range(nodes):
            t = 0.16 + 0.68 * (k + r.uniform(0.3, 0.6)) / nodes
            b, dd = at(pts, t)
            ax = az + (k % 2) * 1.57 + r.gauss(0, 0.2)
            for sgn in (0, math.pi):
                e = out(ax + sgn, r.uniform(0.1, 0.6))
                old = t < 0.30 and r.random() < 0.40
                q.leaf("zi_leaf2" if old else "zi_leaf%d" % r.randrange(2), b, unit(e + dd * 0.2), UP + e * 0.1, big * r.uniform(0.90, 1.22) * (1.1 - 0.35 * t), "kite" if k < nodes - 1 else "leaf", droop=r.uniform(0.5, 1.3), fold=r.uniform(0.1, 0.4), twist=r.gauss(0, 0.2),
                       wind=(0.1 + 0.4 * t, 0.4 + 0.5 * t), dry=0.65 if old else 1.0)
        for k in range(1 if h < 0.6 else 3):
            b, dd = at(pts, 0.14 + 0.2 * r.random() + 0.2 * k)
            e = out(az + r.uniform(-1.6, 1.6), r.uniform(0.4, 0.9))
            q.leaf("zi_spray", b, unit(e + dd * 0.6), UP + e * 0.3, big * r.uniform(0.85, 1.1), "strip", droop=r.uniform(0.2, 0.7), fold=0, twist=r.gauss(0, 0.3), wind=(0.1, 0.4))
        tip, dd = at(pts, 1.0)
        st = pick(r, states)
        q.head(h_zinnia, tip + unit(dd + UP) * 0.012, unit(dd * 0.7 + face_dir(r, az, 0.30, 0.22, (0.0, -0.45 - 0.5 * min(1.0, h), 0.9))), st, c, r.uniform(1.14, 1.40) * big ** 0.5, lite=st != "bud" and r.random() > full)
    return q


def gomphrena(seed, num, p, h=0.30, w=0.26, balls=17):
    """Globe amaranth: thin forked stems, balls well over the leaves; nothing withers."""
    q = Plant(seed, num, p, "im_gomph", h, w * 1.1)
    q.keep = (0.45, 1.35, "far")
    r = q.rng
    a0 = r.uniform(0, 6.28)
    for i in range(6):
        az = a0 + i * 1.05 + r.gauss(0, 0.2)
        lean = r.uniform(0.25, 0.85)
        pts = q.path(q.p + out(az) * 0.006 - UP * 0.01, unit(out(az) * math.tan(lean) * (w / h) + UP), h * r.uniform(0.66, 0.84), 2, 0.8)
        q.stem(pts, 0.0026, 0.0014, 0, (0, 0.9))
        for k in range(4):
            t = 0.14 + 0.72 * (k + r.uniform(0.2, 0.6)) / 4
            b, dd = at(pts, t)
            for sgn in (0, math.pi):
                e = out(az + (k % 2) * 1.57 + sgn, r.uniform(0.1, 0.6))
                q.leaf("zi_leaf%d" % r.randrange(2), b, unit(e + dd * 0.3), UP + e * 0.1, r.uniform(0.65, 0.95), "kite", droop=r.uniform(0.2, 0.9), fold=0.3, wind=(0.2, 0.6))
        for k in range(2):
            b, dd = at(pts, 0.12 + 0.3 * k)
            e = out(az + (k * 2 - 1) * 1.3 + r.gauss(0, 0.4), r.uniform(0.3, 0.8))
            q.leaf("zi_spray", b, unit(e + dd * 0.4), UP + e * 0.3, r.uniform(0.66, 0.85), "strip", droop=r.uniform(0.3, 0.8), fold=0, twist=r.gauss(0, 0.3), wind=(0.1, 0.5))
    for hp, f in q.crown(balls, h, w * 1.05, 0.52, 0.0, 1.0):
        base = q.p + (hp - q.p) * 0.70
        q.stem([base, hp], 0.0016, 0.0013, 0, (0.4, 0.9), 1, True)
        q.head(h_gomphrena, hp, unit(f + UP * 0.8), r.uniform(1.25, 1.60))
    return q


def h_sunflower(o, r, ph, p, d, state="open", s=1.0):
    """Sunflower head: two rows of boat-shaped rays round a domed disc, green bracts behind; past = rays limp, crumpled, half of them gone; seed = only the heavy disc with a few dry rags."""
    d = unit(d)
    old = state == "seed"
    if o.lod:
        o.dome("su_front" + ("" if state == "open" else "_old"), p, d, (0.135 if not old else 0.105) * s, 0.012 * s, 10, ph, roll=r.uniform(0, 6), down=0.12 if state == "open" else 0.45, dry=1.0 if not old else 0.6, uv_r=None if not old else 0.088)
        return o.dome("su_back" + ("_old" if old else ""), p - d * 0.004 * s, -d, 0.074 * s, 0.030 * s, 7, ph)
    a = unit(np.cross(d, V(0.2, 0.31, 1)) if abs(d[2]) < 0.95 else np.cross(d, V(1, 0.1, 0)))
    o.dome("su_back" + ("_old" if old else ""), p - d * 0.006 * s, -d, 0.074 * s, 0.032 * s, 12, ph, roll=r.uniform(0, 6), rings=2, dry=0.6 if state == "past" else 1.0)          # the receptacle: a thick shallow bowl, straw yellow when ripe
    o.dome("su_seeds" if old else "su_disc", p - d * 0.004 * s, d, 0.066 * s, (0.024 if old else 0.016 if state == "past" else 0.011) * s, 14, ph, roll=r.uniform(0, 6), rings=2)
    if state == "open":                                           # a closed ring behind the rays: from ten metres on it keeps the head yellow
        o.dome("su_front", p - d * 0.010 * s, d, 0.122 * s, 0.004 * s, 10, ph, roll=r.uniform(0, 6), down=0.10)
    k0 = r.uniform(0, 6)
    for i in range(14):                                            # bracts, their tips bent out
        e = turned(a, d, k0 + i * 2 * math.pi / 14 + r.gauss(0, 0.08))
        dead = old or state == "past" and i % 3 == 0                # a ripe head has brown paper round it: a small dead leaf
        o.sheet("su_leaf2" if dead else "su_bract", p - d * 0.012 * s + e * 0.040 * s, unit(e * 1.0 - d * r.uniform(-0.1, 0.5)), -d, s * r.uniform(0.95, 1.3) * (0.17 if dead else 1.0), "ray2", droop=-r.uniform(0.0, 0.6) * (2 if dead else 1), fold=0.2 if not dead else 0.5, ph=ph, wind=(1, 1))
    for row, n, ln in ((0, 17, 1.0), (1, 15, 0.92)):
        for i in range(n):
            x = r.random()
            if state == "past" and x < 0.42 or old and x < 0.82:
                continue
            e = turned(a, d, k0 + (i + 0.5 * row) * 2 * math.pi / n + r.gauss(0, 0.06))
            lift = (r.gauss(0.05, 0.10) + 0.10 * row) if state == "open" else r.gauss(-0.15, 0.25)
            cell = "su_ray%d" % r.randrange(3) if state == "open" else "su_ray3"
            o.sheet(cell, p + e * 0.054 * s + d * (0.001 + 0.002 * row) * s, e * math.cos(lift) + d * math.sin(lift), d, s * ln * r.uniform(0.85, 1.12) * (1.0 if state == "open" else 0.85), "ray", droop=r.uniform(-0.15, 0.45) if state == "open" else r.uniform(0.7, 2.0),
                    fold=r.uniform(0.15, 0.45) * (1 if state == "open" else 2.2), twist=r.gauss(0, 0.25 if state == "open" else 0.9), ph=ph, wind=(1, 1), dry=1.0 if state == "open" else 0.75 if state == "past" else 0.45)


def h_hydrangea(o, r, ph, p, d, state="a", s=1.0):
    """Mophead weeks after bloom: a ball of papery sepals, green, dusky wine and brown side by side."""
    d = unit(d)
    cell = "hy_head_" + state
    o.dome(cell, p, d, 0.076 * s, 0.050 * s, 10 if o.lod == 0 else 7, ph, roll=r.uniform(0, 6), rings=2 if o.lod == 0 else 1, down=0.35, wave=0.006 * s, rng=r, dry=r.uniform(0.75, 1.0))
    if o.lod:
        return
    a = unit(np.cross(d, V(0.2, 0.31, 1)) if abs(d[2]) < 0.95 else np.cross(d, V(1, 0.1, 0)))
    n = 24
    green = r.choice((0.0, 0.25, 0.8)) if state == "a" else 0.0      # how far a head has gone from its colour to green, no two the same
    for i in range(n):
        el = 1.35 * math.sqrt((i + 0.5) / n) + 0.10
        e = turned(a, d, i * 2.399963 + r.gauss(0, 0.2))
        o_ = unit(d * math.cos(el) + e * math.sin(el))
        q = p + e * math.sin(el) * 0.074 * s + d * (math.cos(el) * 0.066 - 0.012) * s
        if i % 3 == 2:
            o.sheet("hy_sepal_%s" % r.choice("gwb"), q, unit(turned(unit(np.cross(o_, a)), o_, r.uniform(0, 6)) + o_ * 0.5), o_, s * r.uniform(1.0, 1.4), "flat", 0, 0, ph=ph, wind=(1, 1), dry=r.uniform(0.6, 1.0))
        else:
            x = turned(unit(np.cross(o_, V(0.3, 0.2, 1))), o_, r.uniform(0, 6))
            o.sheet("hy_floret_g" if r.random() < green else "hy_floret", q, x, unit(o_ + V(r.gauss(0, 0.25), r.gauss(0, 0.25), r.gauss(0, 0.25))), s * r.uniform(0.95, 1.25), "flat", droop=r.uniform(-0.2, 0.5), fold=0, ph=ph, wind=(1, 1), dry=r.uniform(0.6, 1.0))


def h_fuyo(o, r, ph, p, d, state="rolled", s=1.0):
    """Cotton rose: open for one day; in the evening most are rolled up like a wet cigar, some half open."""
    d = unit(d)
    if state == "bud":
        for k in range(2 if o.lod == 0 else 1):
            o.sheet("hi_bud", p, d, out(k * 1.57 + r.random()) if o.lod == 0 else V(0, -1, 0.3), s, "flat", 0, 0, ph=ph, wind=(1, 1))
        return
    if state == "rolled":
        for k in range(3 if o.lod == 0 else 1):
            o.sheet("hi_rolled", p, d, out(k * 1.05 + r.random()) if o.lod == 0 else V(0, -1, 0.3), s * 1.05, "strip" if o.lod == 0 else "flat", 0.35, 0, ph=ph, wind=(1, 1))
        return
    lift0 = 0.30 if state == "open" else 0.68
    a = unit(np.cross(d, V(0.2, 0.31, 1)) if abs(d[2]) < 0.95 else np.cross(d, V(1, 0.1, 0)))
    k0 = r.uniform(0, 6)
    for i in range(5):
        e = turned(a, d, k0 + i * 2 * math.pi / 5 + r.gauss(0, 0.05))
        lift = lift0 + r.gauss(0, 0.10)
        o.sheet("hi_petal%d" % r.randrange(2), p + e * 0.003 + d * 0.010, e * math.cos(lift) + d * math.sin(lift), turned(d, e, 0.22), s * r.uniform(0.92, 1.05), "petal" if o.lod == 0 else "petal1", droop=r.uniform(0.2, 0.6), fold=r.uniform(0.0, 0.3), ph=ph, wind=(1, 1))
    if o.lod == 0:
        o.tube([p, p + d * 0.045 * s], 0.0022, 0.0040, 1, 4, ph, (1, 1), 0.5)
        o.dome("mg_crest_y", p + d * 0.040 * s, d, 0.0075 * s, 0.010 * s, 5, ph)
        o.sheet("hi_bud", p - d * 0.012, d, out(k0), s * 0.9, "flat", 0, 0, ph=ph, wind=(1, 1))


def sunflower(seed, num, p, h=1.8, state="open", face=0.0, leaves=14, lean=0.05):
    """One sunflower: rough stem as thick as a thumb, heart leaves that hang from their stalks, the lower ones dead; the head looks to the front, nods, or hangs."""
    q = Plant(seed, num, p, "im_sun" if state in ("open", "past") else "im_sun_old", h, None)
    q.keep = (1.0, 1.0, "kite")
    r = q.rng
    az = r.uniform(0, 6.28)
    f = out(-math.pi / 2 + face)                                   # where the head looks
    pts = q.path(q.p - UP * 0.01, unit(out(az) * lean + UP), h * 0.88, 5, 0.12, 0.06)
    tip, dd = pts[-1], unit(pts[-1] - pts[-2])
    steps, over = {"open": (2, 0.85), "bud": (2, 0.25), "past": (5, 1.95), "seed": (7, 2.35)}[state]          # the neck: how far it has bent over under the weight of the head (rad)
    n2 = tip
    for k in range(steps):
        t = over * (k + 0.8) / steps
        n2 = n2 + unit((dd * math.cos(t) + f * math.sin(t))) * h * (0.046 if state in ("open", "bud") else 0.0204 if state == "past" else 0.0194)
        pts = pts + [n2]
    dry = {"seed": 0.35, "past": 0.85}.get(state, 1.0)
    q.stems.append((pts, 0.0145 * (h / 1.8) ** 0.5, 0.0080, 2 if state == "seed" else 0, (0.0, 0.5), 6, False, q.ph(0)))
    if dry < 1:
        q.stem_dry = dry
    for k in range(leaves):
        t = 0.10 + 0.78 * (k + r.uniform(0.2, 0.7)) / leaves
        b, d1 = at(pts, t)
        a = az + k * 2.399963 + r.gauss(0, 0.25)
        e = out(a)
        dead = t < (0.17 if state in ("open", "bud") else 0.34 if state == "past" else 2.0) and r.random() < 0.85
        ls = r.uniform(0.85, 1.15) * (0.75 + 1.05 * math.sin(min(1.0, t * 1.25 + 0.15) * math.pi)) * (0.92 if dead else 1.0) * min(1.0, h / 1.6 + 0.1)
        pl = r.uniform(0.07, 0.13) * ls
        if dead:
            m = b + e * (0.02 + pl * 0.45) + UP * 0.02
            t2 = m + e * 0.02 - UP * pl * 0.6
            dl, dr = unit(e * r.uniform(0.0, 0.35) - UP), r.uniform(-0.3, 0.5)
        else:
            m = b + unit(e + UP * 0.55) * pl * 0.6
            t2 = b + unit(e + UP * 0.30) * pl * 1.1
            dl, dr = unit(e - UP * r.uniform(0.15, 0.9)), r.uniform(0.5, 1.3)
        q.stem([b, m, t2], 0.0042, 0.0030, 2 if dead else 0, (0.2, 0.6), 3)
        q.leaf("su_leaf2" if dead else "su_leaf%d" % (0 if r.random() < 0.3 + 0.6 * (t < 0.5) else 1), t2, dl, UP + e * 0.3 if not dead else e, ls, "heart", ripple=0.007 if not dead else 0.014, droop=dr, fold=r.uniform(0.15, 0.5) * (1.8 if dead else 1), twist=r.gauss(0, 0.25 if not dead else 0.8),
               wind=(0.4, 0.9), dry=0.8 if dead else 1.0)
    hd = {"open": f + UP * r.uniform(0.0, 0.35), "past": f - UP * r.uniform(0.35, 0.8), "seed": f * 0.62 - UP * 0.78, "bud": f * 0.4 + UP}[state]
    if state == "bud":
        q.head(h_sunbud, n2, unit(hd), 1.0)
    else:
        q.head(h_sunflower, n2 + unit(hd) * 0.030, unit(hd), state, {"open": 1.16, "past": 1.10, "seed": 1.05}[state] * r.uniform(0.92, 1.10) * min(1.0, h / 1.5))
    return q


def h_sunbud(o, r, ph, p, d, s=1.0):
    d = unit(d)
    a = unit(np.cross(d, V(1, 0.1, 0)))
    o.cone("mg_cup", p - d * 0.01, d, 0.010 * s, 0.030 * s, 0.030 * s, 6, ph)
    for i in range(12 if o.lod == 0 else 4):
        e = turned(a, d, i * 2.399963)
        o.sheet("su_bract", p + e * 0.024 * s + d * 0.012 * s, unit(d + e * (0.7 - 0.07 * i)), e, s * r.uniform(1.1, 1.4) * (1 if o.lod == 0 else 1.6), "ray2" if o.lod == 0 else "flat", droop=-0.8, fold=0.2, ph=ph, wind=(1, 1))


def hydrangea(seed, num, p, h=1.0, w=1.1, stems=32, heads=0.50):
    """Hydrangea in the middle of August: a round bush of glossy leaves in pairs, some burnt, old heads nobody cut, two fresh leaves where they were cut."""
    q = Plant(seed, num, p, "im_hydr", h, w)
    q.keep = (0.80, 1.12, "kite")
    r = q.rng
    for i in range(stems):
        el = math.asin(min(1.0, 0.10 + 0.90 * (i + 0.5) / stems))                # the tips lie on a dome
        az = i * 2.399963 + r.gauss(0, 0.15)
        tip = q.p + out(az) * math.cos(el) * w * 0.40 * r.uniform(0.85, 1.05) + UP * (0.18 * h + math.sin(el) * h * 0.66 * r.uniform(0.92, 1.04))
        base = q.p + out(az) * r.uniform(0.02, 0.10)
        mid = base + (tip - base) * 0.5 + out(az) * w * 0.06 * math.cos(el) - UP * 0.02 * h
        pts = [base, mid, tip]
        q.stem(pts, 0.0055, 0.0032, 2, (0.0, 0.5), 3)
        nodes = 4
        for k in range(nodes):
            t = 0.42 + 0.58 * (k + 0.5) / nodes
            b, dd = at(pts, t)
            ax = az + 0.8 + (k % 2) * 1.57 + r.gauss(0, 0.15)
            for sgn in (0, math.pi):
                e = out(ax + sgn, r.uniform(0.0, 0.5))
                old = r.random() < (0.16 if t < 0.6 else 0.05)
                q.leaf("hy_leaf2" if old else "hy_leaf%d" % r.randrange(2), b + e * 0.008, unit(e + dd * 0.35), UP + e * 0.15 + out(az) * 0.2, r.uniform(0.85, 1.12) * (1.0 - 0.22 * (k == nodes - 1)), "leaf" if k == nodes - 1 else "kite", droop=r.uniform(0.4, 1.0), fold=r.uniform(0.15, 0.45), twist=r.gauss(0, 0.2),
                       wind=(0.2 + 0.3 * t, 0.5 + 0.4 * t), dry=0.8 if old else 1.0)
        if r.random() < heads and el > 0.15:
            dd = unit(tip - mid + UP * 0.05)
            hp = tip + dd * 0.05
            q.stem([tip, hp], 0.0030, 0.0026, 0, (0.5, 0.8), 3, True)
            q.head(h_hydrangea, hp, unit(dd + out(az) * r.uniform(0.0, 0.5) - UP * r.uniform(0, 0.25)), r.choice("aab"), r.uniform(0.95, 1.25))
    return q


def fuyo(seed, num, p, h=1.1, w=1.1, stems=9, evening=True):
    """Cotton rose (fuyo): stems from the ground, five-cornered matt leaves on long stalks, at the tips buds, rolled flowers and one or two still half open."""
    q = Plant(seed, num, p, "im_fuyo", h, w)
    q.keep = (0.85, 1.10, "kite")
    r = q.rng
    opened = 0
    for i in range(stems):
        az = i * 2.399963 + r.gauss(0, 0.2)
        lean = 0.06 if i == 0 else 0.12 + 0.55 * math.sqrt(i / stems)
        ln = h * (0.95 if i == 0 else r.uniform(0.74, 0.92)) / math.cos(lean * 0.6)
        pts = q.path(q.p + out(az) * 0.03 - UP * 0.01, unit(out(az) * math.tan(lean) * (w / h) + UP), ln, 4, 0.5, 0.07)
        q.stem(pts, 0.0080, 0.0038, 2 if i % 3 else 0, (0.0, 0.6), 4)
        n = 14
        for k in range(n):
            t = 0.16 + 0.82 * (k + r.uniform(0.2, 0.7)) / n
            b, dd = at(pts, t)
            a = az + k * 2.399963 + r.gauss(0, 0.3)
            e = out(a)
            big = r.uniform(1.20, 1.65) * (1.12 - 0.42 * t)
            pl = r.uniform(0.05, 0.10) * big
            t2 = b + unit(e + dd * 0.55) * pl
            if t < 0.75:
                q.stem([b, t2], 0.0022, 0.0018, 0, (0.2, 0.6), 3, True)
            q.leaf("hi_leaf%d" % r.randrange(2), t2, unit(e - UP * r.uniform(-0.1, 0.5)), UP + e * 0.35, big, "leaf" if k % 3 == 2 else "kite", droop=r.uniform(0.2, 0.9), fold=r.uniform(0.05, 0.35), twist=r.gauss(0, 0.2), wind=(0.3 + 0.3 * t, 0.6 + 0.4 * t), dry=0.75 if t < 0.3 and r.random() < 0.4 else 1.0)
        for t0 in (0.34, 0.56, 0.76):                              # short side shoots: they close the bush up to under the flowers
            b, dd = at(pts, t0)
            a = az + t0 * 9 + r.gauss(0, 0.5)
            sh = q.path(b, unit(out(a) + dd * 0.9), h * r.uniform(0.10, 0.17), 2, 0.4, 0.08)
            q.stem(sh, 0.0032, 0.0020, 0, (0.3, 0.8), 3, True)
            for k in range(4):
                e = out(a + (k - 1.5) * 1.1 + r.gauss(0, 0.25), r.uniform(-0.1, 0.4))
                q.leaf("hi_leaf%d" % r.randrange(2), at(sh, 0.4 + 0.2 * k)[0] + e * 0.03, e, UP + e * 0.3, r.uniform(1.0, 1.45), "kite", droop=r.uniform(0.2, 0.8), fold=r.uniform(0.05, 0.3), twist=r.gauss(0, 0.2), wind=(0.3 + 0.3 * t0, 0.9))
        tip, dd = at(pts, 1.0)
        for k in range(r.randint(3, 4)):
            a = az + k * 1.9 + r.random()
            fd = unit(out(a) * r.uniform(0.35, 0.9) + dd + V(0, -0.35, 0))
            hp = tip + fd * r.uniform(0.03, 0.06)
            q.stem([tip - dd * 0.02, hp], 0.0024, 0.0020, 0, (0.6, 0.9), 3, True)
            x = r.random()
            st = "bud" if x < 0.55 or k == 0 else "rolled"
            if k == 1 and i in (0, 1, 2, 4, 5, 7):                # the ones that are still open look to the light, in front
                st, opened = ("open" if i in (1, 4) else "half"), opened + 1
                fd = unit(fd * 0.6 + V(0, -0.9, 0.25))
                hp = tip + fd * 0.06
            q.head(h_fuyo, hp, fd, st, r.uniform(0.9, 1.1))
    return q


PLANT_KINDS = {"marigold": marigold, "vinca": vinca, "salvia": salvia, "celosia": celosia, "mirabilis": mirabilis, "zinnia": zinnia, "gomphrena": gomphrena,
               "sunflower": sunflower, "hydrangea": hydrangea, "fuyo": fuyo}


# ---------------------------------------------------------------- soil, edging, litter

def soil(mb, r, x0, x1, y0, y1, z, edge=0.0, nx=10, ny=6, rough=0.010, dip=0.02, mat=SOIL, free="", oval=0.0):
    """Uneven earth: higher in the middle, washed at the borders; edge = height at a border with an edging. free = borders without one (l, r, b, f): there the earth runs out below the ground in a crooked line.
    oval > 0: no border at all, a dug patch with a crooked round outline (2 = ellipse, 4 = nearly a rectangle)."""
    ph = [r.uniform(0, 6.28) for _ in range(6)]
    out_ = -0.022
    d = {"l": lambda x, y: x - x0, "r": lambda x, y: x1 - x, "f": lambda x, y: y - y0, "b": lambda x, y: y1 - y}

    def hh(x, y):
        fx, fy = (x - x0) / (x1 - x0), (y - y0) / (y1 - y0)
        b = min(1.0, min(fx, 1 - fx, fy, 1 - fy) * 5.0)
        b = b * b * (3 - 2 * b)
        w = rough * (math.sin(x * 21 + ph[0]) * math.cos(y * 25 + ph[1]) + 0.6 * math.sin(x * 43 + y * 37 + ph[2]) + 0.4 * math.cos(x * 71 - y * 59 + ph[3]))
        h = edge + (z + dip * math.sin(math.pi * min(max(fx, 0), 1)) - edge) * b + w * (0.3 + 0.7 * b)
        for k in free:
            f = min(1.0, max(0.0, d[k](x, y) / 0.13))
            h = out_ + (h - out_) * math.sin(f * math.pi / 2)
        return h
    cx, cy, ax, ay = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2

    def rim(a):                                                    # how far the patch reaches in this direction
        return 1 + 0.050 * math.sin(3 * a + ph[4]) + 0.035 * math.sin(5 * a + ph[5]) + 0.025 * math.sin(9 * a + ph[0])

    def patch(x, y):
        u, v = (x - cx) / ax, (y - cy) / ay
        q = 1 - (abs(u) ** oval + abs(v) ** oval) ** (1 / oval) / rim(math.atan2(v, u))
        b = min(1.0, max(0.0, q) * 2.5)
        b = b * b * (3 - 2 * b)
        w = rough * (math.sin(x * 21 + ph[0]) * math.cos(y * 25 + ph[1]) + 0.6 * math.sin(x * 43 + y * 37 + ph[2]) + 0.4 * math.cos(x * 71 - y * 59 + ph[3]))
        h = edge + (z + dip - edge) * b + w * (0.3 + 0.7 * b)
        return out_ + (h - out_) * math.sin(min(1.0, max(0.0, q) * min(ax, ay) / 0.13) * math.pi / 2)
    if oval:
        hh = patch
    ids, uvs = [], []
    for j in range(ny + 1):
        a, b = [], []
        for i in range(nx + 1):
            fx, fy = i / nx, j / ny
            if oval:                                               # squares round the middle become rings
                u, v = 2 * fx - 1, 2 * fy - 1
                m = max(abs(u), abs(v))
                if m > 0:
                    k = m ** 0.8 / (abs(u / m) ** oval + abs(v / m) ** oval) ** (1 / oval) * rim(math.atan2(v, u))
                    u, v = u / m * k, v / m * k
                x, y = cx + ax * u, cy + ay * v
                a.append(mb.v((x, y, hh(x, y))))
                b.append((x, y))
                continue
            if free and nx > 3:                                    # more rows where the earth runs out
                fx, fy = fx - 0.35 * math.sin(2 * math.pi * fx) / (2 * math.pi) * (("l" in free) + ("r" in free)) / 2, fy - 0.35 * math.sin(2 * math.pi * fy) / (2 * math.pi) * (("f" in free) + ("b" in free)) / 2
            x, y = x0 + (x1 - x0) * fx, y0 + (y1 - y0) * fy
            zz = hh(x, y)
            if nx > 2:                                             # a free border is never a straight line
                x += r.uniform(-0.03, 0.03) * ("r" in free and i == nx or "l" in free and i == 0)
                y += r.uniform(-0.03, 0.03) * ("b" in free and j == ny or "f" in free and j == 0)
            a.append(mb.v((x, y, zz)))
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
    for _ in range(30 if oval and nx > 5 else 0):                  # crumbs thrown over the rim: the edge of the patch is no line
        a, s = r.uniform(0, 2 * math.pi), r.choice((0.011, 0.014, 0.018, 0.027))
        k = min(1.12, max(0.84, r.gauss(0.95, 0.06))) * rim(a) / (abs(math.cos(a)) ** oval + abs(math.sin(a)) ** oval) ** (1 / oval)
        x, y = cx + ax * k * math.cos(a), cy + ay * k * math.sin(a)
        g, t = max(0.0, hh(x, y)) - 0.004, r.uniform(0, 6)
        P = [(x + s * r.uniform(0.7, 1.2) * math.cos(t + i * math.pi / 2), y + s * r.uniform(0.7, 1.2) * math.sin(t + i * math.pi / 2), g) for i in range(4)] + [(x + r.gauss(0, 0.2) * s, y + r.gauss(0, 0.2) * s, g + s * r.uniform(0.7, 1.1))]
        i5 = [mb.v(p) for p in P]
        nn = [tuple(unit(V(p[0] - x, p[1] - y, s * 0.9))) for p in P[:4]] + [(0, 0, 1)]
        for i in range(4):
            q = (i, (i + 1) % 4, 4)
            mb.face([i5[c] for c in q], [P[c][:2] for c in q], mat, [nn[c] for c in q])
    return hh


_ware = None


def ware(name):
    """(u0, v0, u1, v1, metres wide, metres high) of a cell of Plant_BedWare."""
    global _ware
    if _ware is None:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cells", "BedWare.json"), encoding="utf-8") as f:
            _ware = json.load(f)["cells"]
    return _ware[name]


def wuv(c, x, y):
    return (c[0] + (c[2] - c[0]) * min(max(x / c[4], 0.0), 1.0), c[1] + (c[3] - c[1]) * min(max(y / c[5], 0.0), 1.0))


def frame(yaw=0.0, lean=0.0, roll=0.0):
    """Rotation of a thing on the ground: roll about its depth axis, lean about its length axis, then yaw."""
    a, b, c = (np.array(m, float) for m in (((math.cos(yaw), -math.sin(yaw), 0), (math.sin(yaw), math.cos(yaw), 0), (0, 0, 1)), ((1, 0, 0), (0, math.cos(lean), -math.sin(lean)), (0, math.sin(lean), math.cos(lean))),
                                            ((math.cos(roll), 0, math.sin(roll)), (0, 1, 0), (-math.sin(roll), 0, math.cos(roll)))))
    return a @ b @ c


def wbox(mb, r, c, size, front, top, end=None, M=None, ch=0.004, z0=0.0, faces="fbeot", taper=0.0):
    """Box with a chamfer round its top edge (ch = 0: none) out of cells of the ware; c = middle of its foot, z0 = height in the picture where the foot lies. faces: f front, b back, e ends, t top."""
    L_, D, H = size
    M = np.eye(3) if M is None else M
    c = np.asarray(c, float)
    cf, ct, ce = ware(front), ware(top), ware(end or front)
    of, ot, oe = r.uniform(0, max(0.0, cf[4] - L_)), r.uniform(0, max(0.0, ct[4] - L_)), r.uniform(0, max(0.0, ce[4] - D))
    k = max(1.0, L_ / cf[4])

    def P(x, y, z):
        f = 1 - taper * z / H
        return mb.v(tuple(c + M @ V(x * f, y * f, z)))
    hx, hy = L_ / 2, D / 2
    for tag_, a, b, cell, o in (("f", (-hx, -hy), (hx, -hy), cf, of), ("e", (hx, -hy), (hx, hy), ce, oe), ("b", (hx, hy), (-hx, hy), cf, of), ("e", (-hx, hy), (-hx, -hy), ce, oe)):
        if tag_ not in faces:
            continue
        ln = math.hypot(b[0] - a[0], b[1] - a[1])
        kk = k if tag_ != "e" else max(1.0, D / ce[4])
        q = [P(*a, 0), P(*b, 0), P(*b, H - ch), P(*a, H - ch)]
        mb.face(q, [wuv(cell, o, z0), wuv(cell, o + ln / kk, z0), wuv(cell, o + ln / kk, z0 + H - ch), wuv(cell, o, z0 + H - ch)], WARE)
        if ch:
            s = (1 - ch / hx, 1 - ch / hy)
            mb.face([q[3], q[2], P(b[0] * s[0], b[1] * s[1], H), P(a[0] * s[0], a[1] * s[1], H)], [wuv(ct, ot, 0), wuv(ct, ot + ln / kk, 0), wuv(ct, ot + ln / kk, ch * 1.5), wuv(ct, ot, ch * 1.5)], WARE)
    if "t" in faces:
        x, y = hx - ch, hy - ch
        kt = max(1.0, L_ / ct[4])
        mb.face([P(-x, -y, H), P(x, -y, H), P(x, y, H), P(-x, y, H)], [wuv(ct, ot, 0), wuv(ct, ot + 2 * x / kt, 0), wuv(ct, ot + 2 * x / kt, 2 * y), wuv(ct, ot, 2 * y)], WARE)


def hollow_block(mb, r, c, yaw, h=0.13, length=0.39, width=0.10, holes=3, lod=0):
    """Concrete hollow block (390 x 190 x 100) on edge, half buried: the holes in its top are full of earth and moss."""
    M = frame(yaw, r.gauss(0, 0.02), r.gauss(0, 0.012))
    if lod:
        return wbox(mb, r, c, (length, width, h), "con_face", "con_top", M=M, ch=0, faces="fbet" if lod == 1 else "ft")
    wbox(mb, r, c, (length, width, h), "con_face", "con_top", M=M, ch=0.005, faces="fbe")
    ct = ware("con_top")
    c = np.asarray(c, float)
    ch = 0.005
    hx, hy = length / 2 - ch, width / 2 - ch
    fl = r.random() < 0.5

    def P(x, y, z):
        return mb.v(tuple(c + M @ V(x, y, z)))

    def quad(q, mat=WARE, dark=1.0):
        mb.face([P(*v) for v in q], [wuv(ct, (length / 2 + (-v[0] if fl else v[0])), width / 2 + v[1] * dark) for v in q] if mat == WARE else [(v[0], v[1]) for v in q], mat)
    ih = 0.024                                                     # half width of a hole
    pitch = length / holes
    xs = [(-length / 2 + pitch * (k + 0.2), -length / 2 + pitch * (k + 0.8)) for k in range(holes)]
    quad([(-hx, -hy, h), (hx, -hy, h), (hx, -ih, h), (-hx, -ih, h)])
    quad([(-hx, ih, h), (hx, ih, h), (hx, hy, h), (-hx, hy, h)])
    prev = -hx
    for a, b in xs + [(hx, None)]:
        quad([(prev, -ih, h), (a, -ih, h), (a, ih, h), (prev, ih, h)])
        prev = b
    for a, b in xs:
        dz = h - r.uniform(0.012, 0.045)
        quad([(a, ih, dz), (b, ih, dz), (b, ih, h), (a, ih, h)])
        quad([(b, -ih, dz), (a, -ih, dz), (a, -ih, h), (b, -ih, h)])
        quad([(a, -ih, dz), (a, ih, dz), (a, ih, h), (a, -ih, h)])
        quad([(b, ih, dz), (b, -ih, dz), (b, -ih, h), (b, ih, h)])
        quad([(a, -ih, dz), (b, -ih, dz), (b, ih, dz), (a, ih, dz)], SOIL)


def saw_bricks(mb, r, a, b, z, lod, lean=0.66, pitch=0.0745, ch=0.004):
    """Bricks set on edge in a saw-tooth, each leaning on the next, from a to b (x, y)."""
    a, b = V(*a, 0), V(*b, 0)
    ln = float(np.linalg.norm(b - a))
    yaw = math.atan2(b[1] - a[1], b[0] - a[0])
    if lod == 2:
        return wbox(mb, r, tuple((a + b) / 2 + V(0, 0, z - 0.05)), (ln, 0.09, 0.135), "brick_a", "brick_b", M=frame(yaw), ch=0, faces="ft")
    n = max(1, int(ln / pitch + 0.5))
    for i in range(n):
        p = a + (b - a) * ((i + 0.5) / n) + V(r.gauss(0, 0.003), r.gauss(0, 0.004), z - 0.075 + r.gauss(0, 0.004))
        cell = r.choice(("brick_a", "brick_b", "brick_a"))
        wbox(mb, r, tuple(p), (0.060, 0.098, 0.205), cell, "brick_c", end=cell, M=frame(yaw + r.gauss(0, 0.035), r.gauss(0, 0.03), lean + r.gauss(0, 0.03)), ch=ch if lod == 0 else 0, faces="fbet" if lod == 0 else "fet")


def roof_tiles(mb, r, a, b, z, lod, h=0.13):
    """Old pantiles stood on end as the border of a bed: the S of the tile looks to the front."""
    a, b = V(*a, 0), V(*b, 0)
    ln = float(np.linalg.norm(b - a))
    d = (b - a) / ln
    nrm = V(d[1], -d[0], 0)
    n = max(1, int(ln / 0.255 + 0.5))
    ce = ware("tile")
    cols = 7 if lod == 0 else 3 if lod == 1 else 1
    for i in range(n):
        w = ln / n * 1.03
        m = a + d * (ln * (i + 0.5) / n) + V(0, 0, z - 0.05 + r.gauss(0, 0.006))
        lean, tilt = r.gauss(0.05, 0.05), r.gauss(0, 0.025)
        up = unit(UP - nrm * lean + d * tilt)
        rows_, uv, back, buv, topf = [[], []], [[], []], [[], []], [[], []], []
        hh = h + 0.05
        for j in range(cols + 1):
            f = j / cols
            s = 0.020 * math.sin(f * 2 * math.pi * 0.95 + 0.3) + (0.006 if i % 2 else 0)
            e = m + d * ((f - 0.5) * w) + nrm * s
            for q in range(2):
                rows_[q].append(tuple(e + up * (hh * q)))
                uv[q].append(wuv(ce, f * 0.27, 0.15 * q))
                back[1 - q].append(tuple(e - nrm * 0.016 + up * (hh * q)))
                buv[1 - q].append(wuv(ce, f * 0.27, 0.15 * q))
        NL_grid(mb, rows_, uv)
        if lod < 2:
            NL_grid(mb, back, buv)
        NL_grid(mb, [rows_[1], back[0]], [[wuv(ce, k / cols * 0.27, 0.136) for k in range(cols + 1)], [wuv(ce, k / cols * 0.27, 0.150) for k in range(cols + 1)]])
        if lod == 0:
            for j in (0, cols):
                q = [rows_[0][j], back[1][j], back[0][j], rows_[1][j]]
                mb.face([mb.v(v) for v in (q if j else q[::-1])], [wuv(ce, 0.0 + 0.016 * (k in (1, 2)), 0.15 * (k > 1)) for k in range(4)], WARE)


def NL_grid(mb, rows, uv, mat=None):
    """Smooth sheet of the ware: rows from the foot up, points from left to right (seen from its front)."""
    nor = PC._grid_normals(rows)
    ids = [[mb.v(tuple(p)) for p in row] for row in rows]
    for j in range(len(rows) - 1):
        for i in range(len(rows[0]) - 1):
            q = ((j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i))
            mb.face([ids[a][b] for a, b in q], [uv[a][b] for a, b in q], mat or WARE, [tuple(nor[a][b]) for a, b in q])


def stone(mb, r, c, size, lod, cell=None, fine=False):
    """Field stone, sunk into the earth: a lump with its broad side down."""
    cell = ware(cell or r.choice(("stone_a", "stone_b", "stone_c")))
    sides, rings = ((10 if fine else 8, 3), (6, 2), (4, 1))[lod]
    yaw = r.uniform(-0.4, 0.4)
    k1, k2, k3 = r.uniform(0, 6), r.uniform(0, 6), r.uniform(0.10, 0.22)
    M = frame(yaw, r.gauss(0, 0.10), r.gauss(0, 0.10))
    c = np.asarray(c, float)
    P, U, N = [], [], []
    for j in range(rings + 1):
        f = j / rings
        el = -0.45 + (math.pi / 2 + 0.45) * f * 0.94
        row, ru, rn = [], [], []
        for i in range(sides + 1):
            a = 2 * math.pi * (i % sides) / sides
            k = 1 + k3 * math.sin(2 * a + k1) * math.cos(el) + 0.5 * k3 * math.sin(3 * a + k2 + 2 * f)
            box = (abs(math.cos(a)) ** 3 + abs(math.sin(a)) ** 3) ** (-1 / 3.0) * 0.93
            e = V(math.cos(a) * math.cos(el) * box * size[0] / 2, math.sin(a) * math.cos(el) * box * size[1] / 2, math.copysign(abs(math.sin(el)) ** 0.7, math.sin(el)) * size[2]) * k
            row.append(tuple(c + M @ e))
            rn.append(tuple(unit(M @ V(e[0] / size[0] ** 2 * 4, e[1] / size[1] ** 2 * 4, e[2] / size[2] ** 2 + 0.001))))
            ru.append(wuv(cell, cell[4] * abs(((2.0 * i / sides) % 2.0) - 1.0), cell[5] * f))
        P.append(row), U.append(ru), N.append(rn)
    ids = [[mb.v(p) for p in row[:-1]] for row in P]
    for j in range(rings):
        for i in range(sides):
            q = ((j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i))
            mb.face([ids[a][b % sides] for a, b in q], [U[a][b] for a, b in q], WARE, [N[a][b % sides] for a, b in q])
    m = mb.v(tuple(np.mean([P[-1][i] for i in range(sides)], 0) + M @ V(0, 0, size[2] * 0.04)))
    for i in range(sides):
        mb.face([ids[-1][i], ids[-1][(i + 1) % sides], m], [U[-1][i], U[-1][i + 1], wuv(cell, cell[4] / 2, cell[5])], WARE, [N[-1][i], N[-1][(i + 1) % sides], (0, 0, 1)])


def rod(mb, a, b, r0, cell="pole", sides=5, r1=None):
    """Pole, cane or peg between two points out of an upright cell; the picture runs up and down along it."""
    c = ware(cell)
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = unit(b - a)
    x = unit(np.cross(d, V(0.2, 1, 0.1)))
    y = np.cross(d, x)
    ln = float(np.linalg.norm(b - a))
    n = max(1, int(ln / c[5] + 0.7))
    rows_ = []
    for k in range(n + 1):
        rr = r0 + ((r1 or r0) - r0) * k / n
        rows_.append([(mb.v(tuple(a + (b - a) * (k / n) + (x * math.cos(t) + y * math.sin(t)) * rr)), tuple(x * math.cos(t) + y * math.sin(t))) for t in (2 * math.pi * i / sides for i in range(sides))])
    for k in range(n):
        v0, v1 = (0.0, min(c[5], ln / n)) if k % 2 == 0 else (min(c[5], ln / n), 0.0)
        for i in range(sides):
            j = (i + 1) % sides
            u0, u1 = c[4] * abs(2.0 * i / sides - 1), c[4] * abs(2.0 * (i + 1) / sides - 1)
            q = (rows_[k][i], rows_[k][j], rows_[k + 1][j], rows_[k + 1][i])
            mb.face([p[0] for p in q], [wuv(c, u0, v0), wuv(c, u1, v0), wuv(c, u1, v1), wuv(c, u0, v1)], WARE, [p[1] for p in q])
    q = rows_[-1]
    mb.face([p[0] for p in q], [wuv(c, c[4] * (0.5 + 0.4 * math.cos(6.28 * i / sides)), c[5] * 0.9 + 0.004 * math.sin(6.28 * i / sides)) for i in range(sides)], WARE, [tuple(d)] * sides)


def twine(mb, a, b, sag=0.02, w=0.0050, n=3, flat=UP):
    """Garden twine as a flat strip between two points, a little slack."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    c = ware("string")
    s = unit(np.cross(unit(b - a), V(0.1, -1, 0.35))) * (w / 2)
    lo, hi, ul, uh = [], [], [], []
    for i in range(n + 1):
        f = i / n
        p = a + (b - a) * f - UP * (4 * sag * f * (1 - f))
        lo.append(tuple(p - s)), hi.append(tuple(p + s))
        ul.append(wuv(c, 0, 0.1 * (i % 2))), uh.append(wuv(c, c[4], 0.1 * (i % 2)))
    NL_grid(mb, [lo, hi], [ul, uh])
    NL_grid(mb, [hi, lo], [uh, ul])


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
    c = ware("label")
    M = frame(yaw, r.gauss(0, 0.15), r.gauss(0, 0.12))
    p = np.asarray(p, float) - UP * 0.02
    lo, hi = [tuple(p + M @ V(x, 0, 0)) for x in (-0.010, 0.010)], [tuple(p + M @ V(x, 0, 0.092)) for x in (-0.010, 0.010)]
    u = [[wuv(c, 0, 0), wuv(c, c[4], 0)], [wuv(c, 0, c[5]), wuv(c, c[4], c[5])]]
    NL_grid(mb, [lo, hi], u)
    NL_grid(mb, [[tuple(np.array(q) + M @ V(0, 0.001, 0)) for q in k[::-1]] for k in (lo, hi)], [k[::-1] for k in u])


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


HEADS = ("mg_ray", "mg_front", "mg_crest", "vi_petal", "vi_front", "zi_ray", "zi_front", "mi_limb", "sa_calyx0", "sa_calyx1", "sa_spike_fresh", "sa_spike_half", "ce_plume", "ce_brain", "ce_crest", "hi_petal", "su_ray", "su_front")


def finish(o, bend=0.30):
    """Openness of everything; the heads (petals, cushions, photographed heads) stand outside the leaves and look at the sky: never darker than 0.8, or a full bed goes out at dusk."""
    mb = o.mb
    PC.openness(mb, bend=bend, reach=0.7, top=78)
    if o.lod == 2:
        return
    boxes = np.array([c.rect for n, c in cells().items() if n.startswith(HEADS)])
    for i, uv in enumerate(mb.uvs):
        if mb.mats[i] != MAT or mb.cols[i] is None:
            continue
        u, v = float(np.mean([q[0] % 1.0 for q in uv])), float(np.mean([q[1] for q in uv]))
        if ((boxes[:, 0] <= u) & (u <= boxes[:, 2]) & (boxes[:, 1] <= v) & (v <= boxes[:, 3])).any():
            mb.cols[i] = [(max(c[0], 0.8),) + tuple(c[1:]) for c in mb.cols[i]]


def ground(o, r, x=(-0.47, 0.47), y=(-0.24, 0.31), z=0.07, edge=0.05, free="b", **k):
    nx, ny = ((10, 6), (5, 3), (2, 1))[o.lod]
    return soil(o.mb, r, x[0], x[1], y[0], y[1], z, edge, nx, ny, free=free, **k)


def dead_plant(o, r, p, h=0.22, num=13):
    """What August killed: bare brown stems, a few leaves that hang on them."""
    if o.lod == 2:
        return
    p = np.asarray(p, float)
    for i in range(4 if o.lod == 0 else 2):
        a = r.uniform(0, 6.28)
        tip = p + out(a) * h * r.uniform(0.2, 0.7) + UP * h * r.uniform(0.5, 1.0)
        mid = (p + tip) / 2 + out(a + 1) * 0.02 + UP * 0.03
        o.tube([p, mid, tip], 0.0034, 0.0026, 2, 3 if o.lod == 0 else 1, PC.phase(num, i), (0.0, 0.3), 0.0)
        for k in range(3 if o.lod == 0 else 1):
            f = r.uniform(0.35, 1.0)
            q = p + (tip - p) * f + UP * 0.01
            o.sheet(r.choice(("dead0", "dead1", "su_leaf2" if h > 0.4 else "dead0")), q, out(r.uniform(0, 6.28), -0.9), out(a, 0.2), r.uniform(0.8, 1.2), "kite", droop=r.uniform(0.2, 0.9), fold=0.5, ph=PC.phase(num, 4 + k + i), wind=(0.2, 0.7), dry=0.75)


def foxtail(o, r, p, n=7, h=0.34, num=14):
    """Green foxtail between the flowers: blades, and some stalks with their nodding brushes."""
    if o.lod == 2:
        return
    grass(o, r, p, n, h * 0.62, num, 0.03)
    for i in range(3 if o.lod == 0 else 1):
        a = r.uniform(0, 6.28)
        b = np.asarray(p, float) + out(a) * 0.012
        t = b + out(a) * h * r.uniform(0.15, 0.4) + UP * h * r.uniform(0.75, 1.0)
        m = (b + t) / 2 + UP * 0.03
        o.tube([b, m, t], 0.0020, 0.0016, 0, 3 if o.lod == 0 else 1, PC.phase(num, i + 3), (0.1, 1.0), 0.9)
        d = unit(t - m)
        e = unit(np.cross(d, UP))
        for k in range(2 if o.lod == 0 else 1):
            o.sheet("ear", t, unit(d + out(a) * 0.5), turned(UP, d, k * 1.57), r.uniform(0.85, 1.15), "strip", droop=1.1 + r.uniform(0, 0.5), fold=0, ph=PC.phase(num, i + 3), wind=(0.9, 1.0), dry=0.9)
        del e


PETALS = {"marigold": [("mg_ray_o0", 0.9, 5, 0.5), ("mg_ray_y1", 0.9, 2, 0.5)], "vinca_w": [("vi_petal_w0", 0.95, 6, 0.9), ("vi_petal_w1", 0.95, 3, 0.6)], "vinca_p": [("vi_petal_p0", 0.95, 6, 0.9), ("vi_petal_p1", 0.95, 3, 0.6)],
          "salvia": [("sa_tube", 0.9, 8, 0.8), ("sa_calyx_old", 0.9, 4, 0.2)], "mirabilis": [("mi_string", 1.0, 5, 0.4), ("mi_tube_m", 0.9, 2, 0.6), ("mi_seed", 1.0, 3, 0.3)], "zinnia": [("zi_ray_f", 1.0, 4, 0.3), ("zi_ray_p1", 0.9, 1, 0.8)],
          "dead": [("dead1", 0.7, 3, 0.85), ("dead0", 0.7, 2, 0.75)]}


def bed_blocks(mb, rng, lod):
    """Tree_FlowerBed: marigolds in a border of half-buried hollow concrete blocks, one plant missing, weeds in the holes."""
    o, r = Out(mb, lod), random.Random("bed_blocks")
    hh = ground(o, r, (-0.455, 0.455), (-0.215, 0.235), 0.075, 0.055, "")
    x = -0.5
    for ln, holes in ((0.39, 3), (0.39, 3), (0.19, 1)):
        hollow_block(mb, r, (x + ln / 2, -0.25 + r.gauss(0, 0.004), -0.03 + r.gauss(0, 0.004)), r.gauss(0, 0.012), 0.135, ln, 0.10, holes, lod)
        x += ln + 0.011
    for sx in (-1, 1):
        hollow_block(mb, r, (sx * 0.452, 0.0 + 0.005, -0.03 + r.gauss(0, 0.005)), math.pi / 2 + r.gauss(0, 0.015), 0.133, 0.39, 0.10, 3, lod)
    x = 0.5
    for ln, holes in ((0.39, 3), (0.19, 1), (0.39, 3)):              # and behind: five of eight beds stand free, a walker comes round them
        hollow_block(mb, r, (x - ln / 2, 0.262 + r.gauss(0, 0.004), -0.03 + r.gauss(0, 0.004)), math.pi + r.gauss(0, 0.012), 0.130, ln, 0.10, holes, lod)
        x -= ln + 0.011
    for i, (x, y) in enumerate(rows(r, (-0.145, 0.02, 0.155), (3, 3, 2), -0.43, 0.43, 0.02, 0.014)):      # a low yellow row in front, two orange ones behind it, higher and higher
        k = min(2, i // 3)
        marigold(("blocks", i), i, (x, y, hh(x, y)), (0.225, 0.310, 0.385)[k] * r.uniform(0.94, 1.07), 0.34, "yoo"[k], heads=(15, 14, 14)[k], full=(0.20, 0.14, 0.06)[k]).emit(o)
    for x, y in ((0.13, 0.03), (-0.44, -0.24), (0.33, -0.25)):
        grass(o, r, V(x, y, 0.09), 9 if lod == 0 else 4, 0.13)
    litter(o, r, hh, 34, (-0.42, 0.42), (-0.19, 0.28), PETALS["marigold"] + [("mg_leaf3", 0.7, 4, 0.2), ("dead1", 0.7, 2, 0.8)])
    if lod < 2:
        tag(mb, r, (0.05, -0.15, hh(0.05, -0.15)), 0.4)
    finish(o)


def bed_wild(mb, rng, lod):
    """Tree_FlowerBed_B: no border at all, the strip at the wall that sows itself and is watered all the same: two four-o'clocks grown into each other, white periwinkle before them, foxtail."""
    o, r = Out(mb, lod), random.Random("bed_wild")
    hh = ground(o, r, (-0.53, 0.53), (-0.31, 0.34), 0.045, 0.03, "", rough=0.014, oval=3.6)
    mirabilis("wild0", 0, (-0.25, 0.12, hh(-0.25, 0.12)), 0.43, 0.50, "m", 4).emit(o)
    mirabilis("wild1", 5, (0.23, 0.15, hh(0.23, 0.15)), 0.37, 0.46, "m", 4).emit(o)
    for i, (x, y, h) in enumerate(((-0.40, -0.17, 0.20), (-0.12, -0.20, 0.17), (0.15, -0.17, 0.20), (0.41, -0.13, 0.23))):
        vinca(("wild", i), i + 1, (x, y, hh(x, y)), h, 0.27, "w", flowers=11, full=0.35).emit(o)
    foxtail(o, r, V(0.47, 0.20, hh(0.47, 0.20)), 8, 0.42)
    grass(o, r, V(-0.50, -0.02, hh(-0.50, -0.02)), 9, 0.14)
    litter(o, r, hh, 30, (-0.46, 0.46), (-0.28, 0.10), PETALS["mirabilis"] + PETALS["vinca_w"][:1] + PETALS["dead"])
    finish(o)


def bed_bricks(mb, rng, lod):
    """Tree_FlowerBed_C: periwinkle, white with a little pink, behind a saw-tooth of old bricks."""
    o, r = Out(mb, lod), random.Random("bed_bricks")
    hh = ground(o, r, (-0.48, 0.48), (-0.23, 0.27), 0.075, 0.045, "")
    saw_bricks(mb, r, (-0.50, -0.27), (0.50, -0.27), 0.03, lod)
    for sx in (-1, 1):
        saw_bricks(mb, r, (sx * 0.475, -0.20), (sx * 0.475, 0.22), 0.025, lod, ch=0)
    saw_bricks(mb, r, (0.50, 0.275), (-0.50, 0.275), 0.028, 2 if lod else 0, ch=0)
    for i, (x, y) in enumerate(rows(r, (-0.11, 0.06, 0.18), (3, 3, 2), -0.43, 0.43, 0.02, 0.015)):      # white in front, pink behind
        k = min(2, i // 3)
        vinca(("bricks", i), i, (x, y, hh(x, y)), (0.23, 0.33, 0.40)[k] * r.uniform(0.94, 1.06), 0.33, "wpp"[k], flowers=(16, 17, 17)[k], full=(0.35, 0.25, 0.1)[k]).emit(o)
    grass(o, r, V(-0.36, -0.20, 0.06), 8, 0.11)
    litter(o, r, hh, 24, (-0.44, 0.44), (-0.22, 0.28), PETALS["vinca_w"] + PETALS["vinca_p"][:1] + PETALS["dead"])
    finish(o)


def bed_planks(mb, rng, lod):
    """Tree_FlowerBed_D: scarlet sage behind a grey plank on pegs; the old spikes were not cut."""
    o, r = Out(mb, lod), random.Random("bed_planks")
    hh = ground(o, r, (-0.485, 0.485), (-0.25, 0.285), 0.095, 0.075, "")
    M = frame(0.012, 0.07, 0.010)
    wbox(mb, r, (-0.02, -0.268, -0.02), (0.96, 0.022, 0.138), "plank", "plank_b", "plank_end", M, 0.002 if lod == 0 else 0, faces="fbet" if lod == 0 else "ft")
    for sx in (-1, 1):
        wbox(mb, r, (sx * 0.488, 0.012, -0.02), (0.54, 0.020, 0.118), "plank_b", "plank", "plank_end", frame(math.pi / 2 * sx + r.gauss(0, 0.02), 0.04, 0.02), 0, faces="fet" if lod < 2 else "f")
    wbox(mb, r, (0.0, 0.292, -0.02), (0.96, 0.022, 0.126), "plank_b", "plank", "plank_end", frame(math.pi - 0.010, 0.05, 0.012), 0.002 if lod == 0 else 0, faces="fbet" if lod == 0 else "ft")
    if lod < 2:
        for x in (-0.30, 0.31):
            wbox(mb, r, (x, 0.318, -0.03), (0.036, 0.030, 0.17 + r.uniform(-0.02, 0.03)), "stake", "plank_end", None, frame(math.pi + r.gauss(0, 0.1), 0.05, r.gauss(0, 0.05)), 0, faces="fet")
        for x in (-0.36, 0.05, 0.40):
            wbox(mb, r, (x, -0.296, -0.03), (0.036, 0.030, 0.20 + r.uniform(-0.02, 0.03)), "stake", "plank_end", None, frame(r.gauss(0, 0.1), 0.05 + r.gauss(0, 0.03), r.gauss(0, 0.05)), 0, faces="fet")
    for i, (x, y) in enumerate(rows(r, (-0.16, 0.01, 0.17), (3, 3, 2), -0.42, 0.42, 0.02, 0.014)):
        k = min(2, i // 3)
        salvia(("planks", i), i, (x, y, hh(x, y)), (0.30, 0.37, 0.43)[k] * r.uniform(0.95, 1.05), 0.31, spikes=(9, 10, 10)[k], full=(0.25, 0.12, 0.0)[k]).emit(o)
    foxtail(o, r, V(0.02, 0.24, hh(0.02, 0.24)), 5, 0.34)
    litter(o, r, hh, 34, (-0.43, 0.43), (-0.22, 0.28), PETALS["salvia"] + PETALS["dead"])
    finish(o)


def bed_stones(mb, rng, lod):
    """Tree_FlowerBed_E: feather celosia, magenta with one gold, behind a row of field stones; marigolds at their feet."""
    o, r = Out(mb, lod), random.Random("bed_stones")
    hh = ground(o, r, (-0.49, 0.49), (-0.25, 0.28), 0.075, 0.03, "")
    x = -0.50
    while x < 0.40:
        w = r.uniform(0.13, 0.21)
        stone(mb, r, (x + w / 2, -0.265 + r.gauss(0, 0.012), 0.020), (w * 1.06, r.uniform(0.11, 0.14), r.uniform(0.075, 0.115)), lod, fine=True)
        x += w
    for sx in (-1, 1):
        for y in (-0.13, 0.03, 0.18):
            stone(mb, r, (sx * 0.475, y + r.gauss(0, 0.01), 0.02), (r.uniform(0.11, 0.13), r.uniform(0.14, 0.18), r.uniform(0.06, 0.10)), lod)
    x = 0.48
    while x > -0.42 and lod < 2:                                               # the back row, seen only by who walks round it
        w = r.uniform(0.15, 0.23)
        stone(mb, r, (x - w / 2, 0.285 + r.gauss(0, 0.012), 0.018), (w * 1.06, r.uniform(0.10, 0.13), r.uniform(0.07, 0.105)), lod)
        x -= w
    for i, (x, y, c, h) in enumerate(((-0.38, 0.13, "m", 0.41), (-0.21, 0.20, "m", 0.47), (-0.05, 0.14, "m", 0.43), (0.11, 0.20, "m", 0.49), (0.26, 0.14, "y", 0.41), (0.40, 0.18, "m", 0.45))):
        celosia(("stones", i), i, (x, y, hh(x, y)), h, 0.2, c, side=4, leaves=18).emit(o)
    for i, x in enumerate((-0.36, -0.12, 0.13, 0.37)):
        marigold(("stones", i), 6 + i, (x, -0.10 + r.gauss(0, 0.015), hh(x, -0.10)), 0.21 * r.uniform(0.92, 1.08), 0.29, "o", heads=13, full=0.24).emit(o)
    grass(o, r, V(0.44, -0.17, 0.05), 8, 0.12)
    grass(o, r, V(-0.05, -0.18, 0.06), 6, 0.10)
    litter(o, r, hh, 28, (-0.44, 0.44), (-0.18, 0.28), PETALS["marigold"] + PETALS["dead"] * 2)
    finish(o)


def bed_tiles(mb, rng, lod):
    """Tree_FlowerBed_F: cockscomb, the flower of the temple gardens, in a border of old roof tiles stood on end; globe amaranth in front."""
    o, r = Out(mb, lod), random.Random("bed_tiles")
    hh = ground(o, r, (-0.472, 0.472), (-0.242, 0.285), 0.085, 0.055, "")
    roof_tiles(mb, r, (-0.505, -0.275), (0.505, -0.275), 0.02, lod)
    for sx in (-1, 1):
        a, b = (sx * 0.488, -0.24), (sx * 0.488, 0.27)
        roof_tiles(mb, r, *((a, b) if sx > 0 else (b, a)), 0.015, lod, 0.115)
    roof_tiles(mb, r, (0.505, 0.300), (-0.505, 0.300), 0.012, max(lod, 1), 0.12)
    for i, (x, y, h) in enumerate(((-0.39, 0.13, 0.36), (-0.22, 0.06, 0.31), (-0.17, 0.21, 0.43), (0.00, 0.13, 0.37), (0.12, 0.21, 0.44), (0.22, 0.07, 0.32), (0.39, 0.16, 0.38))):
        celosia(("tiles", i), i, (x, y, hh(x, y)), h, 0.2, "m", "comb", side=3, leaves=12).emit(o)
    for i, x in enumerate((-0.35, -0.11, 0.13, 0.36)):
        gomphrena(("tiles", i), 7 + i, (x, -0.145 + r.gauss(0, 0.015), hh(x, -0.11)), 0.23 * r.uniform(0.92, 1.08), 0.28).emit(o)
    litter(o, r, hh, 22, (-0.43, 0.43), (-0.21, 0.28), PETALS["dead"] * 2 + [("ce_leaf2", 0.7, 2, 0.4)])
    finish(o)


def bed_zinnia(mb, rng, lod):
    """Tree_FlowerBed_G: zinnias of uneven height that somebody tied to poles; a concrete kerb, labels of the garden shop."""
    o, r = Out(mb, lod), random.Random("bed_zinnia")
    hh = ground(o, r, (-0.46, 0.46), (-0.25, 0.29), 0.070, 0.05, "")
    x = -0.503
    for k in range(2):
        wbox(mb, r, (x + 0.25, -0.272 + r.gauss(0, 0.003), -0.03 + r.gauss(0, 0.004)), (0.497, 0.085, 0.135), "kerb", "kerb_top", M=frame(r.gauss(0, 0.008), r.gauss(0, 0.03), r.gauss(0, 0.008)), ch=0.007 if lod == 0 else 0, faces="fbet" if lod == 0 else "ft")
        x += 0.506
    for k in (0.5, -0.5):
        wbox(mb, r, (k * 0.506, 0.298 + r.gauss(0, 0.003), -0.03 + r.gauss(0, 0.004)), (0.497, 0.085, 0.128), "kerb", "kerb_top", M=frame(r.gauss(0, 0.008), r.gauss(0, 0.03), r.gauss(0, 0.008)), ch=0.006 if lod == 0 else 0, faces="fbet" if lod == 0 else "bt")
        wbox(mb, r, (k * 0.92, 0.012, -0.03 + r.gauss(0, 0.004)), (0.482, 0.085, 0.130), "kerb", "kerb_top", M=frame(math.copysign(math.pi / 2, k) + r.gauss(0, 0.008), r.gauss(0, 0.02), 0.0), ch=0.006 if lod == 0 else 0, faces="fbet" if lod == 0 else "fbt")
    for i, (x, y) in enumerate(rows(r, (-0.10, 0.13), (3, 3), -0.40, 0.40, 0.025, 0.02)):
        zinnia(("bedz", i), i, (x, y, hh(x, y)), (0.30, 0.46)[i > 2] * r.uniform(0.93, 1.06), 0.34, "r" if i in (1,) else "p", stems=8, full=(0.32, 0.18)[i > 2], nodes=3).emit(o)
    if lod < 2:
        A_, B_ = V(-0.44, -0.01, 0.02), V(0.45, 0.01, 0.02)
        Ta, Tb = A_ + V(-0.01, 0.01, 0.44), B_ + V(0.02, -0.01, 0.41)
        rod(mb, A_, Ta, 0.0062, "pole", 5 if lod == 0 else 3)
        rod(mb, B_, Tb, 0.0058, "bamboo", 5 if lod == 0 else 3)
    if lod == 0:
        for z in (0.80, 0.52):
            twine(mb, A_ + (Ta - A_) * z, B_ + (Tb - B_) * z, 0.025)
        tag(mb, r, (0.20, -0.19, hh(0.20, -0.19)), -0.3)
        tag(mb, r, (-0.28, -0.20, hh(-0.28, -0.20)), 0.5)
    grass(o, r, V(-0.10, -0.21, 0.05), 7, 0.10)
    litter(o, r, hh, 24, (-0.44, 0.44), (-0.22, 0.28), PETALS["zinnia"] + PETALS["dead"])
    finish(o)


def bed_tired(mb, rng, lod):
    """Tree_FlowerBed_H: the bed that is left to itself: marigolds as broad as they like, falling over the blocks, foxtail among them, one plant that died, one block out of line."""
    o, r = Out(mb, lod), random.Random("bed_tired")
    hh = ground(o, r, (-0.51, 0.51), (-0.215, 0.33), 0.055, 0.035, "lrb", rough=0.013)
    for k, (x, y, yaw, ln, holes) in enumerate(((-0.305, -0.25, 0.02, 0.39, 3), (0.125, -0.268, -0.11, 0.39, 3), (0.425, -0.25, 0.03, 0.15, 1))):
        hollow_block(mb, r, (x, y, -0.035 - 0.008 * k), yaw, 0.13, ln, 0.10, holes, lod)
    st = (("open", 55), ("bud", 6), ("tired", 14), ("old", 25))
    for i, (x, y, h, w, c, n) in enumerate(((-0.33, 0.14, 0.39, 0.44, "o", 17), (0.32, 0.17, 0.42, 0.42, "o", 17), (-0.10, -0.08, 0.25, 0.34, "o", 12), (0.36, -0.10, 0.24, 0.32, "y", 11), (-0.39, -0.12, 0.22, 0.28, "y", 9), (0.02, 0.22, 0.33, 0.32, "o", 10))):
        marigold(("tired", i), i, (x, y, hh(x, y)), h, w, c, st, heads=n, full=0.20).emit(o)
    dead_plant(o, r, (0.13, 0.02, hh(0.13, 0.02)), 0.27, 7)
    for i, (x, y, h, n) in enumerate(((0.06, 0.12, 0.47, 10), (0.45, 0.05, 0.40, 8), (-0.47, 0.05, 0.36, 7))):
        foxtail(o, r, V(x, y, hh(x, y)), n, h, 8 + i)
    for x, y in ((0.12, -0.15), (-0.22, -0.25)):
        grass(o, r, V(x, y, hh(x, y) if y > -0.2 else 0.085), 8, 0.13, 7)
    litter(o, r, hh, 36, (-0.42, 0.42), (-0.19, 0.28), PETALS["marigold"] * 2 + PETALS["dead"] * 2)
    finish(o)


# ---------------------------------------------------------------- the town's own beds: the ring at the willow (20 beds on a circle of 3 m, each one 18 degrees of it) and the long beds

RING = 3.0


def ring_at(rho, a):
    """Place on the ring: rho = distance from the willow, a = angle from the middle of this piece (rad); x, y of the piece (its front looks outwards)."""
    return rho * math.sin(a), RING - rho * math.cos(a)


def town_bed(seed, plan, gap=(), weeds=(), curved=True, length=1.0, end=""):
    """A piece of the town's own planting, the same scheme from end to end: cast kerb in front and behind, three rows that rise to the back. plan: (species, s along the bed in metres, t = 0 back .. 1 kerb,
    colour, height, width, flowers, share of heads with single petals). curved: eighteen degrees of the ring at the willow; else a straight piece as long as the layout sets them apart (1.0 m on the plaza, 1.2 m along
    the streets), so that kerb meets kerb; end = "l" or "r": the last one of a row, closed by a stone across (l = -X)."""
    def build(mb, rng, lod):
        o, r = Out(mb, lod), random.Random("town" + seed)
        H = math.radians(9.0)
        nx, ny = ((8, 6), (4, 3), (2, 2))[lod]
        ph = [r.uniform(0, 6.28) for _ in range(4)]
        inner = {"l": (0.060, 0.0), "r": (0.0, 0.060)}.get(end, (0.0, 0.0))              # what the stone across takes away at each end

        def place(s, t):
            return ring_at(2.60 + 0.60 * t, s / 3.0) if curved else (s, 0.315 - 0.595 * t)
        half = 3.0 * H * 1.01 if curved else length / 2 + 0.004

        def hh(x, y):
            if curved:
                t, u = (math.hypot(x, RING - y) - 2.60) / 0.60, abs(math.atan2(x, RING - y)) / H
            else:
                t, u = (0.315 - y) / 0.595, abs(x) / (length / 2)
            e = max(0.0, 1 - u)                                   # the ends are the same on all pieces, so that the row closes
            return 0.050 + 0.035 * math.sin(min(1.0, max(0.0, t)) * math.pi) + min(1.0, e * 4) * 0.010 * (math.sin(x * 23 + ph[0]) * math.cos(y * 27 + ph[1]) + 0.5 * math.sin(x * 51 + y * 44 + ph[2]))
        P = [[place(half * (2 * i / nx - 1), j / ny) for i in range(nx, -1, -1)] for j in range(ny + 1)]
        ids = [[mb.v((x, y, hh(x, y))) for x, y in row] for row in P]
        e = 0.01
        for j in range(ny):
            for i in range(nx):
                q = ((j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i))
                nn = [tuple(unit(V(-(hh(P[a][b][0] + e, P[a][b][1]) - hh(P[a][b][0] - e, P[a][b][1])) / (2 * e), -(hh(P[a][b][0], P[a][b][1] + e) - hh(P[a][b][0], P[a][b][1] - e)) / (2 * e), 1))) for a, b in q]
                mb.face([ids[a][b] for a, b in q], [P[a][b] for a, b in q], SOIL, nn)
        n = 2
        for k in range(n):                                         # kerb stones, half a metre (0.6 m) each, straight as they are cast; the joints are 4 mm wide
            a = H * (k - 0.5)
            x, y = ring_at(3.262, a) if curved else (length / n * (k - 0.5), -0.318)
            wbox(mb, r, (x, y, -0.02), (0.507 if curved else length / n - 0.004, 0.100, 0.128 + r.gauss(0, 0.002)), "kerb", "kerb_top", M=frame(a if curved else r.gauss(0, 0.003), r.gauss(0, 0.012), 0.0), ch=0.008 if lod == 0 else 0,
                 faces="fbet" if lod == 0 else "ft")
        if curved:
            x, y = ring_at(2.565, 0.0)
            wbox(mb, r, (x, y, -0.02), (0.800, 0.080, 0.105), "kerb", "kerb_top", M=frame(0, 0, 0), ch=0.006 if lod == 0 else 0, faces="fbet" if lod == 0 else "bt")
        else:
            for k in range(n):                                     # and behind: the lower, narrower stone
                wbox(mb, r, (length / n * (k - 0.5), 0.348, -0.02), (length / n - 0.004, 0.080, 0.108 + r.gauss(0, 0.002)), "kerb", "kerb_top", M=frame(r.gauss(0, 0.003), r.gauss(0, 0.010), 0.0), ch=0.006 if lod == 0 else 0,
                     faces="fbet" if lod == 0 else "bt")
            if end:
                sx = -1 if end == "l" else 1
                wbox(mb, r, (sx * (length / 2 - 0.044), 0.020, -0.02), (0.574, 0.080, 0.118), "kerb", "kerb_top", M=frame(math.pi / 2 * sx + r.gauss(0, 0.004), r.gauss(0, 0.008), 0.0), ch=0.006 if lod == 0 else 0, faces="fbet" if lod == 0 else "fbt")
        n = 0
        k0, k1 = (1.0 - sum(inner) / length), (inner[0] - inner[1]) / 2
        for i, (kind, a, t, c, h, w, k, full) in enumerate(plan):
            x, y = place(a * k0 + k1 + r.gauss(0, 0.012), t + r.gauss(0, 0.02))
            if i in gap:
                dead_plant(o, r, (x, y, hh(x, y)), 0.16, 10)
                continue
            f = {"v": lambda *q: vinca(*q, c, flowers=k, full=full, up=1.1 if curved else 0.62), "m": lambda *q: marigold(*q, c, heads=k, full=full, up=1.2 if curved else 0.7, odd=0.05 if curved else 0.11, big=1.22 if curved else 1.0), "s": lambda *q: salvia(*q, spikes=k, full=full)}[kind]
            f(("town", seed, i), n, (x, y, hh(x, y)), h * r.uniform(0.94, 1.06), w * r.uniform(0.96, 1.05)).emit(o)
            n += 1
        for i, (a, t, h) in enumerate(weeds):
            x, y = place(a, t)
            foxtail(o, r, V(x, y, hh(x, y)), 7, h, 11 + i)
        x0, y0 = (0.40, (-0.18, 0.34)) if curved else (length / 2 - 0.07, (-0.24, 0.26))
        what = PETALS["marigold"] + (PETALS["vinca_w"][:1] if curved else PETALS["salvia"][:1]) + PETALS["dead"]
        litter(o, r, hh, 20, (-x0, x0), y0, what)
        if not curved:                                             # what the wind took over the kerb lies on the pavement
            litter(o, r, 0.001, 5, (-x0, x0), (-0.56, -0.40), what[:-2])
        finish(o)
    return build


# the ring: light orange at the kerb, yellow in the middle, white periwinkle on the side of the tree; closed over with heads that look to the sky (at dusk the light comes from there: a head
# turned to the side gets half of it), so that it is read as flowers from across the plaza
def _ring(k):
    r = random.Random("ringplan%d" % k)
    return ([("m", (-0.372 + 0.248 * i) * 1.03, 0.82, "o", 0.235, 0.30, 17, 0.03) for i in range(4)] + [("m", (-0.31 + 0.31 * i) * 0.98, 0.45, "y", 0.315, 0.35, 18, 0.02) for i in range(3)]
            + [("v", s + r.uniform(-0.02, 0.02), 0.14, "w", 0.205, 0.38, 26, 0.0) for s in (-0.20, 0.20)])


# the straight strips of the plaza and the streets: orange at the kerb, yellow in the middle, red sage behind. The long one (1.2 m) has the same number of plants, each a little broader
def _strip(k, length=1.0):
    r = random.Random("stripplan%d%s" % (k, "" if length == 1 else "long"))
    q, b = length, length ** 0.75
    return ([("m", (-0.375 + 0.25 * i) * q, 0.83, "o", 0.215, 0.29 * b, (11, 13)[q > 1], 0.10 if q == 1 else 0.05) for i in range(4)] + [("m", (-0.33 + 0.33 * i) * q, 0.53, "y", 0.300, 0.34 * b, (13, 15)[q > 1], 0.05 if q == 1 else 0.0) for i in range(3)]
            + [("s", (-0.32 + 0.32 * i) * q + r.uniform(-0.02, 0.02), 0.19, "r", 0.44, 0.31 * b, (9, 10)[q > 1], 0.0) for i in range(3)])


LETTER = ["", "_B", "_C", "_D", "_E", "_F", "_G", "_H"]
RINGS = {"Plant_RingBed" + LETTER[k]: town_bed("r%d" % k, _ring(k), gap=(2,) if k == 4 else (), weeds=((0.10, 0.62, 0.34),) if k in (1, 4) else ()) for k in range(6)}
STRIP_1 = ["Plant_StripBed" + LETTER[k] for k in range(8)]          # 1.0 m: six for the middle, G and H close the row at its ends
STRIP_2 = ["Plant_StripLong" + LETTER[k] for k in range(8)]         # 1.2 m: six for the middle (A to E, H), F and G close the row
STRIPS = {n: town_bed("s%d" % k, _strip(k), gap=(5,) if k == 5 else (), weeds=((-0.12, 0.70, 0.36),) if k in (2, 5) else (), curved=False, end={6: "l", 7: "r"}.get(k, "")) for k, n in enumerate(STRIP_1)}
STRIPS.update({n: town_bed("l%d" % k, _strip(k, 1.2), gap=(6,) if k == 3 else (), weeds=((0.18, 0.66, 0.36),) if k in (1, 3) else (), curved=False, length=1.2, end={5: "l", 6: "r"}.get(k, "")) for k, n in enumerate(STRIP_2)})


# ---------------------------------------------------------------- sunflowers and front-garden mixes

def heap(o, r, x, y, z=0.05, **k):
    """The dug earth under a group: runs out into the yard on every side."""
    n = (9, 5, 2)[o.lod]
    return soil(o.mb, r, x[0], x[1], y[0], y[1], z, z * 0.7, n, n - (n > 2), oval=2.4, **k)


def verge(o, r, rx, ry, n, h=0.11):
    """Tufts of the yard's grass at the rim of a dug patch: they cross its line."""
    for k in range(n):
        a = 2 * math.pi * (k + r.uniform(0.15, 0.85)) / n
        grass(o, r, V(rx * math.cos(a), ry * math.sin(a) - 0.02, -0.004), 6, h * r.uniform(0.7, 1.25), 3 + k % 5, 0.045)


def sun_group(name, plan, extra=None):
    """plan: (x, y, height, state, where it looks, leaves, lean). A clump of the kitchen garden, sown too close as always."""
    def build(mb, rng, lod):
        o, r = Out(mb, lod), random.Random("sun" + name)
        hh = heap(o, r, (-0.42, 0.42), (-0.36, 0.36), 0.04, rough=0.012)
        for i, (x, y, h, st, face, n, lean) in enumerate(plan):
            sunflower((name, i), i, (x, y, hh(x, y)), h, st, face, n, lean).emit(o)
        if extra:
            extra(o, r, hh)
        litter(o, r, hh, 22, (-0.36, 0.36), (-0.32, 0.30), [("su_ray3", 1.0, 5, 0.8), ("dead0", 0.9, 3, 0.8), ("dead1", 0.8, 2, 0.8)])
        for k, (x, y) in enumerate(((0.26, -0.20), (-0.28, 0.02), (0.05, 0.24))):
            grass(o, r, V(x, y, hh(x, y)), 8, 0.16, 10 + k)
        finish(o, 0.20)
    return build


def _tied(o, r, hh):                                               # a cane pushed in beside them, tied with twine
    if o.lod < 2:
        rod(o.mb, (0.09, 0.06, 0.0), (0.05, 0.03, 1.34), 0.0085, "bamboo", 5 if o.lod == 0 else 3)
    if o.lod == 0:
        for z in (0.62, 1.12):
            for k in range(2):
                twine(o.mb, (0.075 - 0.02 * k, 0.045, z + 0.01 * k), (-0.10, 0.02 + 0.03 * k, z + 0.03), 0.01, 0.005, 2)


def _weeds(o, r, hh):
    foxtail(o, r, V(0.22, -0.12, hh(0.22, -0.12)), 9, 0.42, 13)
    foxtail(o, r, V(-0.20, -0.22, hh(-0.20, -0.22)), 8, 0.34, 14)


sun_open = sun_group("open", ((-0.13, 0.08, 1.80, "open", 0.12, 16, 0.05), (0.17, 0.05, 1.60, "open", -0.30, 15, 0.07), (0.02, -0.17, 1.33, "open", 0.05, 13, 0.08), (-0.28, -0.08, 1.45, "open", 0.40, 14, 0.09), (0.27, -0.16, 1.06, "bud", 0.2, 11, 0.10)), _tied)
sun_nod = sun_group("nod", ((0.06, 0.08, 1.78, "past", -0.25, 15, 0.06), (-0.20, 0.02, 1.60, "open", 0.25, 14, 0.08), (0.25, -0.08, 1.42, "past", -0.10, 13, 0.10), (-0.03, -0.20, 1.18, "open", 0.05, 12, 0.10)), _weeds)
sun_dry = sun_group("dry", ((-0.08, 0.05, 1.74, "seed", 0.20, 12, 0.07), (0.18, 0.04, 1.52, "past", -0.35, 13, 0.10), (-0.25, -0.12, 1.30, "seed", 0.55, 10, 0.18), (0.06, -0.20, 1.22, "open", -0.05, 13, 0.10)), _weeds)


def mix_hydrangea(mb, rng, lod):
    """Tree_GardenMix: the hydrangea by the door after its time, its heads turned green, mauve and brown; field stones round it, marigolds and white periwinkle where there was light."""
    o, r = Out(mb, lod), random.Random("mix_hydrangea")
    hh = heap(o, r, (-0.80, 0.80), (-0.62, 0.62), 0.06)
    for k in range(9):
        a = -2.75 + 2.35 * k / 8
        stone(mb, r, (0.72 * math.cos(a), 0.52 * math.sin(a) - 0.02, 0.015), (r.uniform(0.15, 0.22), r.uniform(0.11, 0.15), r.uniform(0.08, 0.13)), lod, fine=True)
    hydrangea("mix", 0, (0.0, 0.16, hh(0, 0.16)), 1.06, 1.16).emit(o)
    for i, (x, y, k, c) in enumerate(((-0.46, -0.25, "m", "o"), (-0.20, -0.36, "m", "o"), (0.07, -0.34, "v", "w"), (0.32, -0.33, "m", "o"), (0.52, -0.20, "v", "w"))):
        p = (x, y, hh(x, y))
        (marigold(("mixh", i), 11 + i, p, 0.25, 0.30, c, heads=12, full=0.18) if k == "m" else vinca(("mixh", i), 11 + i, p, 0.24, 0.29, c, flowers=13, full=0.22)).emit(o)
    foxtail(o, r, V(0.68, -0.02, hh(0.68, -0.02)), 8, 0.36, 9)
    verge(o, r, 0.76, 0.58, 9)
    litter(o, r, hh, 30, (-0.62, 0.62), (-0.44, 0.2), [("hy_sepal_b", 1.2, 6, 0.7), ("hy_floret", 1.0, 2, 0.6), ("dead0", 1.0, 3, 0.8), ("hy_leaf2", 0.7, 1, 0.5)])
    finish(o, 0.35)


def mix_fuyo(mb, rng, lod):
    """Tree_GardenMix_B: a young cotton rose, the flowers of today still open in the light and rolling up in the shade, yesterday's on the ground; periwinkle, white and pink, at its foot."""
    o, r = Out(mb, lod), random.Random("mix_fuyo")
    hh = heap(o, r, (-0.74, 0.76), (-0.56, 0.50), 0.05)
    fuyo("mix", 0, (0.02, 0.14, hh(0.02, 0.14)), 1.12, 1.10, 10).emit(o)
    for i, (x, y, h, c) in enumerate(((-0.52, -0.14, 0.27, "w"), (-0.26, -0.30, 0.25, "w"), (0.02, -0.36, 0.24, "p"), (0.29, -0.31, 0.26, "w"), (0.54, -0.15, 0.28, "p"))):
        vinca(("mixf", i), 11 + i, (x, y, hh(x, y)), h, 0.31, c, flowers=14, full=0.22).emit(o)
    grass(o, r, V(-0.12, -0.44, hh(-0.12, -0.44)), 9, 0.14, 11)
    verge(o, r, 0.72, 0.52, 9)
    if lod < 2:
        for i in range(6 if lod == 0 else 3):
            a = r.uniform(0, 6.28)
            x, y = r.uniform(-0.6, 0.6), r.uniform(-0.55, 0.0)
            o.sheet("hi_rolled", V(x, y, hh(x, y) + 0.008), out(a), UP, 1.0, "strip", 0.2, 0, ph=PC.phase(9, i), wind=(0, 0), dry=0.7)
    litter(o, r, hh, 26, (-0.6, 0.6), (-0.46, 0.2), PETALS["vinca_w"][:1] + PETALS["dead"] * 2)
    finish(o, 0.35)


def mix_mirabilis(mb, rng, lod):
    """Tree_GardenMix_C: four-o'clocks that have been here longer than the people, magenta and white in one bush, open from dusk on; feather celosia behind them, a pole that held something once."""
    o, r = Out(mb, lod), random.Random("mix_mirabilis")
    hh = heap(o, r, (-0.76, 0.76), (-0.60, 0.56), 0.05)
    mirabilis("mixm0", 0, (-0.26, 0.04, hh(-0.26, 0.04)), 0.84, 0.90, "m", 6, full=0.10).emit(o)
    mirabilis("mixm1", 1, (0.36, -0.14, hh(0.36, -0.14)), 0.56, 0.66, "w", 4, full=0.15).emit(o)
    for i, (x, y, h, c) in enumerate(((0.24, 0.30, 1.00, "m"), (0.44, 0.22, 0.86, "y"), (0.08, 0.38, 0.92, "m"), (0.60, 0.30, 0.94, "m"))):
        celosia(("mixm", i), 11 + i, (x, y, hh(x, y)), h, 0.24, c, leaves=19).emit(o)
    for i, (x, y) in enumerate(((-0.46, -0.36), (-0.16, -0.40), (0.14, -0.42))):
        marigold(("mixm", i), 7 + i, (x, y, hh(x, y)), 0.21, 0.29, "o", heads=11, full=0.12).emit(o)
    if lod < 2:
        rod(mb, (0.70, 0.12, 0.0), (0.685, 0.10, 1.08), 0.0080, "pole", 6 if lod == 0 else 3)
    foxtail(o, r, V(-0.68, -0.10, hh(-0.68, -0.10)), 9, 0.40, 10)
    litter(o, r, hh, 34, (-0.64, 0.64), (-0.48, 0.2), PETALS["mirabilis"] + PETALS["dead"])
    finish(o, 0.35)


def mix_zinnia(mb, rng, lod):
    """Tree_GardenMix_D: grandmother's cutting garden: tall zinnias tied to two poles, sage, cockscomb for the family altar."""
    o, r = Out(mb, lod), random.Random("mix_zinnia")
    hh = heap(o, r, (-0.78, 0.76), (-0.53, 0.50), 0.06)
    for i, (x, y, h, c) in enumerate(((-0.45, 0.22, 0.95, "p"), (-0.15, 0.16, 0.86, "r"), (0.16, 0.24, 1.02, "p"), (0.46, 0.18, 0.88, "p"))):
        zinnia(("mixz", i), i, (x, y, hh(x, y)), h * 0.94, 0.44, c, 7, nodes=5, full=0.15).emit(o)
    for i, (x, y) in enumerate(((-0.54, -0.18), (-0.28, -0.26), (-0.02, -0.22), (0.22, -0.36))):
        salvia(("mixz", i), 8 + i, (x, y, hh(x, y)), 0.41, 0.31, spikes=9, full=0.12).emit(o)
    for i, (x, y, h) in enumerate(((0.26, -0.10, 0.44), (0.47, -0.27, 0.36), (0.58, -0.10, 0.42))):
        celosia(("mixz", i), 12 + i, (x, y, hh(x, y)), h, 0.22, "m", "comb", side=3, leaves=15).emit(o)
    if lod < 2:
        a, b = V(-0.66, 0.12, 0), V(0.66, 0.08, 0)
        ta, tb = a + V(0.02, 0, 0.92), b + V(-0.03, 0.02, 0.98)
        rod(mb, a, ta, 0.0085, "bamboo", 6 if lod == 0 else 3)
        rod(mb, b, tb, 0.0080, "pole", 6 if lod == 0 else 3)
        if lod == 0:
            for z in (0.62, 0.88):
                twine(mb, a + (ta - a) * z, b + (tb - b) * z, 0.05, 0.005, 5)
    grass(o, r, V(0.10, -0.40, hh(0.10, -0.40)), 9, 0.13, 7)
    litter(o, r, hh, 30, (-0.62, 0.62), (-0.46, 0.3), PETALS["zinnia"] + PETALS["salvia"][:1] + PETALS["dead"] * 2)
    finish(o, 0.35)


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
            "im_zinnia_r": lambda: zinnia("im11", 1, p, 0.46, 0.27, "r"), "im_gomph": lambda: gomphrena("im17", 1, p, 0.26, 0.27), "im_comb": lambda: celosia("im12", 1, p, 0.36, 0.2, "m", "comb"),
            "im_sun": lambda: sunflower("im13", 1, p, 1.7, "open"), "im_sun_old": lambda: sunflower("im14", 1, p, 1.7, "seed"), "im_hydr": lambda: hydrangea("im15", 1, p, 1.0, 1.1), "im_fuyo": lambda: fuyo("im16", 1, p, 1.1, 1.1)}[name]()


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


BED = 0.475                                                       # the layout knows beds of 0.45 and 0.50 m: scale 0.95 or 1.05, whatever the flowers in them measure
PIECES = [
    PC.Piece("Tree_FlowerBed", "flower_bed", bed_blocks, "bed", note="marigolds in half-buried hollow blocks; 1 m, tiles along X", height=BED),
    PC.Piece("Tree_FlowerBed_B", "flower_bed", bed_wild, "bed", note="no border: two four-o'clocks, white periwinkle, foxtail, sown by themselves", height=BED),
    PC.Piece("Tree_FlowerBed_C", "flower_bed", bed_bricks, "bed", note="periwinkle white and pink behind a saw-tooth of bricks", height=BED),
    PC.Piece("Tree_FlowerBed_D", "flower_bed", bed_planks, "bed", note="scarlet sage behind a plank on pegs", height=BED),
    PC.Piece("Tree_FlowerBed_E", "flower_bed", bed_stones, "bed", note="feather celosia and marigold behind field stones", height=BED),
    PC.Piece("Tree_FlowerBed_F", "flower_bed", bed_tiles, "bed", note="cockscomb and globe amaranth behind roof tiles", height=BED),
    PC.Piece("Tree_FlowerBed_G", "flower_bed", bed_zinnia, "bed", note="zinnias tied to poles, concrete kerb", height=BED),
    PC.Piece("Tree_FlowerBed_H", "flower_bed", bed_tired, "bed", note="a bed left to itself: marigolds as broad as they like, foxtail, a dead plant", height=BED),
] + [PC.Piece(k, "flower_bed", f, "bed", note="eighteen degrees of the ring at the willow (radius 3 m), kerb outside and inside", height=0.45) for k, f in RINGS.items()] + [
    PC.Piece(k, "flower_bed", f, "bed", note="a piece of the town's long beds (1.0 or 1.2 m): marigold yellow and orange, red sage, cast kerb all round", height=0.45) for k, f in STRIPS.items()] + [
    PC.Piece("Tree_Sunflower", "sunflower", sun_open, "shrub", note="five sunflowers, four open, tied to a cane", height=1.80),
    PC.Piece("Tree_Sunflower_B", "sunflower", sun_nod, "shrub", note="four sunflowers, two open, two past their time and nodding", height=1.80),
    PC.Piece("Tree_Sunflower_C", "sunflower", sun_dry, "shrub", note="dry sunflowers, seed heads hanging, one late flower", height=1.80),
    PC.Piece("Tree_GardenMix", "garden_mix", mix_hydrangea, "shrub", note="hydrangea after bloom, field stones, marigolds, white periwinkle", height=1.08),
    PC.Piece("Tree_GardenMix_B", "garden_mix", mix_fuyo, "shrub", note="cotton rose, some flowers open, some rolled up; periwinkle", height=1.08),
    PC.Piece("Tree_GardenMix_C", "garden_mix", mix_mirabilis, "shrub", note="four-o'clocks magenta and white, feather celosia, marigolds", height=1.08),
    PC.Piece("Tree_GardenMix_D", "garden_mix", mix_zinnia, "shrub", note="tall zinnias on poles, sage, cockscomb", height=1.08)]
TESTS = [PC.Piece("Plant_T%s%s" % (k, "".join(str(x) for x in a[2:3])), "x", _test(k, *a, **kw), "landmark", levels=1) for k, a, kw in (
    ("vinca", (0.27, 0.26, "w"), {}), ("vinca", (0.27, 0.26, "p"), {}), ("salvia", (), {}), ("celosia", (0.42, 0.2, "m"), {}), ("celosia", (0.42, 0.2, "y"), {}), ("mirabilis", (0.48, 0.55, "m"), {"n": (0, 1, 1)}), ("mirabilis", (0.48, 0.55, "w"), {"n": (0, 1, 1)}),
    ("zinnia", (0.45, 0.26, "p"), {"n": (3, 2, 3)}), ("gomphrena", (), {}))]
TESTS.append(PC.Piece("Plant_Tcomb", "x", _test("celosia", 0.33, 0.2, "m", "comb"), "landmark", levels=1))
if os.environ.get("FLOWER_TESTS"):
    PIECES = PIECES + TESTS

def rows_of_beds(beds):
    """The long beds as rows: beds in the order of the layout, one beside the other (at most 1.3 m), all looking the same way. [[bed, ...], ...]"""
    out_ = []
    for v in beds:
        q = out_[-1][-1] if out_ else None
        if q and abs(q["facing"] - v["facing"]) < 1 and math.dist(q["pos"][:2], v["pos"][:2]) < 1.3:
            out_[-1].append(v)
        else:
            out_.append([v])
    return out_


def sun_bearings(lay):
    """{id: degrees to add} for the sunflowers. The layout lets all of them look north, the one side without sun. Ripe heads stay turned to the morning sun: due east, give or take 15 degrees by the plant; where a house or a
    fence stands less than 3 m before them, as far round to the south (at most 170) as it takes until they look into the open."""
    seg = []
    for b in lay["buildings"]:
        (cx, cz), (w, d), f = b["center"][:2], b["size"][:2], math.radians(b["facing"])
        c = [(cx + math.cos(f) * i * w / 2 + math.sin(f) * j * d / 2, cz - math.sin(f) * i * w / 2 + math.cos(f) * j * d / 2) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        seg += list(zip(c, c[1:] + c[:1]))
    for w in lay["walls"]:
        seg += [(a[:2], b[:2]) for a, b in zip(w["polyline"], w["polyline"][1:])]

    def free(x, z, brg):
        dx, dz, best = math.sin(math.radians(brg)), math.cos(math.radians(brg)), 9.0
        for (ax, az), (bx, bz) in seg:
            ex, ez = bx - ax, bz - az
            den = dx * ez - dz * ex
            if abs(den) > 1e-9:
                t, u = ((ax - x) * ez - (az - z) * ex) / den, ((ax - x) * dz - (az - z) * dx) / den
                if t > 0 and 0 <= u <= 1:
                    best = min(best, t)
        return best
    got = {}
    for v in lay["vegetation"]:
        if v["kind"] == "sunflower":
            want = random.Random("sunflower:" + v["id"]).uniform(76, 106)
            b = min(range(75, 171, 5), key=lambda q: (max(0.0, 3.0 - min(free(v["pos"][0], v["pos"][1], q + k) for k in (-12, 0, 12))) * 40 + abs(q - want), q))
            got[v["id"]] = round((b - v["facing"]) % 360)
    return got


def layout_kinds():
    """Which piece may stand where: the ring at the willow and the long beds of the town (0.45 m high, one beside the other) have their own planting, all single beds before houses the eight others."""
    with open(os.path.join(PC.REPO, "Assets", "Iwatsuki", "Layout", "iwatsuki_layout.json"), encoding="utf-8") as f:
        lay = json.load(f)
    beds = [v for v in lay["vegetation"] if v["kind"] == "flower_bed"]
    home = [p.name for p in PIECES if p.name.startswith("Tree_FlowerBed")]
    ids = {v["id"]: sorted(RINGS) if v.get("ring") else home for v in beds}
    turn = {}
    for row in rows_of_beds([v for v in beds if not v.get("ring") and not v.get("lot") and v["height"] < 0.48]):
        step = math.dist(row[0]["pos"][:2], row[-1]["pos"][:2]) / max(1, len(row) - 1)
        names, ends = (STRIP_1[:6], STRIP_1[6:]) if step < 1.1 else (STRIP_2[:5] + STRIP_2[7:], STRIP_2[5:7])
        for v in row:                                              # one after the other, so that the same piece comes again only after 6 m
            n = turn[names[0]] = turn.get(names[0], -1) + 1
            ids[v["id"]] = [names[n % len(names)]]
        f = math.radians(row[0]["facing"])                         # +X of a piece lies on the left of its own front
        left = (row[-1]["pos"][0] - row[0]["pos"][0]) * -math.cos(f) + (row[-1]["pos"][1] - row[0]["pos"][1]) * math.sin(f) > 0
        ids[row[0]["id"]], ids[row[-1]["id"]] = ([ends[0]], [ends[1]]) if left else ([ends[1]], [ends[0]])
    ids["v_flower_bed_210"] = ["Tree_FlowerBed"]                   # at the foot of the mound, seen from the road at 7 m and at dusk: the yellow and orange one
    return {"flower_bed": {"pieces": [p.name for p in PIECES if p.kind == "flower_bed"], "by": {"id": ids}, "wish_cost": 9},
            "sunflower": {"pieces": ["Tree_Sunflower", "Tree_Sunflower_B", "Tree_Sunflower_C"], "weights": {"Tree_Sunflower": 2.0, "Tree_Sunflower_C": 0.6}, "turn_by": {"id": sun_bearings(lay)}},
            "garden_mix": {"pieces": ["Tree_GardenMix", "Tree_GardenMix_B", "Tree_GardenMix_C", "Tree_GardenMix_D"]}}


KINDS = layout_kinds()
