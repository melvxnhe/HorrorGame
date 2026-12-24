"""nature_wild_textures.py - Nature_WildAtlas (graphics loop GR-8 / GR-12): the plants of a railway verge and of a temple mound in August.

  python3 Tools/world/textures/nature_wild_textures.py            -> Assets/Iwatsuki/Art/Textures/Nature_WildAtlas/

2048 x 1024, 4 x 2 cells of 512 (nature_lib.WILD rects). Own drawing (Pillow), deterministic; no photo, no external source.
0 kudzu (a hanging sheet of trifoliate leaves), 1 goldenrod (left half) and horseweed (right half), 2 susuki grass (no plumes before September),
3 sasa bamboo grass, 4 fern, 5 aoki (spotted laurel), 6 yatsude (fatsia), 7 windmill palm: one fan leaf on its stalk.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw  # noqa: E402

import nature_textures as NT  # noqa: E402

S = 1024
TARGET = [0.30, 0.33, 0.35, 0.33, 0.29, 0.29, 0.27, 0.29]


def _new():
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def _in(x, y, m=14):
    return m < x < S - m and m < y < S - m


def _leaf(d, x, y, L, w, a, col, rib=0.8, tip=0.8, pts=8):
    poly = NT.leaf_poly(x, y, L, w, a, pts=pts, tip=tip)
    if not all(_in(px, py, 4) for px, py in poly):
        return
    d.polygon(poly, fill=col + (255,))
    if rib:
        d.line([poly[0], poly[pts]], fill=tuple(int(min(255, c * rib)) for c in col) + (255,), width=3)


def _heart(cx, cy, L, W, a):
    """Broad ovate leaflet with a pointed tip."""
    pts = []
    for k in range(17):
        t = k / 16
        w = W * (math.sin(math.pi * t ** 0.62)) ** 0.9
        pts.append((t * L, w / 2))
    pts += [(x, -y) for x, y in reversed(pts)]
    c, s = math.cos(a), math.sin(a)
    return [(cx + x * c - y * s, cy + x * s + y * c) for x, y in pts]


# aoki and yatsude: leathery leaves, a grey olive green. (0.18, 0.34, 0.10) was the most saturated colour of the atlas (green 1.77 x red): over a garden
# wall in lamp light it read as a green lamp (C4A-6, C4D-2; FR-558). Now 1.35 x red and 2.3 x blue, like susuki and sasa.
SHADE_GREEN = (0.232, 0.338, 0.138)
# kudzu and fern followed (FR-639): green 1.45 and 1.58 x red, 3.0 x blue. The ivy over the mound wall was the most saturated thing in the evening pictures
# of the railway road; ferns in lantern light turned mustard, because next to no blue was left in them.
LEAF_GREEN = (0.258, 0.338, 0.146)


def _aged(rng, col):
    """Every fifth leaf is an old one: darker, half of them brownish. Without them the plant is one even tone."""
    if rng.random() > 0.2:
        return col
    k = rng.uniform(0.50, 0.72)
    r, g, b = (0.92, 0.70, 0.72) if rng.random() < 0.5 else (0.85, 0.90, 0.95)
    return tuple(int(c * q * k * 1.15) for c, q in zip(col, (r * 1.25, g, b)))


def kudzu(rng):
    im, d = _new()
    base, old = LEAF_GREEN, random.Random("nature:wildatlas:kudzu:old")
    vines = [(rng.uniform(0.12, 0.88) * S, rng.uniform(0.5, 0.97) * S) for _ in range(8)]
    for x, y1 in vines:
        pts = [(x + 26 * math.sin(k * 0.9 + x), y1 * k / 14) for k in range(15)]
        d.line(pts, fill=(70, 62, 38, 255), width=6)
    n = 170
    for k in range(n):
        back = k < n * 0.45
        v = vines[rng.randrange(len(vines))]
        x, y = v[0] + rng.gauss(0, 0.085) * S, rng.uniform(0.05, v[1] / S) * S
        r = rng.uniform(0.066, 0.095) * S
        if not _in(x, y, r * 1.35):
            continue
        a0 = math.pi / 2 + rng.uniform(-0.6, 0.6)
        lit = (0.58 if back else 0.95) + rng.uniform(-0.14, 0.16)
        for da, f in ((-1.75, 0.92), (1.75, 0.92), (0.0, 1.08)):
            col = _aged(old, NT.jitter_col(rng, base, 0.025, lit * rng.uniform(0.9, 1.1)))
            p = _heart(x, y, r * f, r * 0.86 * f, a0 + da)
            d.polygon(p, fill=col + (255,))
            d.line([p[0], p[16]], fill=tuple(int(min(255, c * 1.25)) for c in col) + (255,), width=2)
    return im


def tall(rng):
    im, d = _new()
    for half, kind in ((0, "gold"), (1, "horse")):
        x0 = S * (0.25 + 0.5 * half)
        for s in range(5 if kind == "gold" else 4):
            bx = x0 + rng.uniform(-0.10, 0.10) * S
            h = rng.uniform(0.66, 0.97) * S * (1.0 if s else 1.0)
            lean = (bx - x0) * rng.uniform(0.2, 0.9) + rng.uniform(-0.03, 0.03) * S
            stem = (88, 92, 48) if kind == "gold" else (104, 116, 62)

            def at(t):
                return bx + lean * t * t, S - 2 - h * t
            d.line([at(k / 12) for k in range(13)], fill=stem + (255,), width=8)
            n = 46 if kind == "gold" else 58
            for k in range(n):
                t = 0.10 + 0.90 * k / n
                x, y = at(t)
                L = (0.105 if kind == "gold" else 0.085) * S * (1.0 - 0.55 * t) * rng.uniform(0.8, 1.2)
                side = 1 if k % 2 else -1
                a = -math.pi / 2 + side * rng.uniform(0.75, 1.25)
                b = (0.24, 0.34, 0.13) if kind == "gold" else (0.30, 0.38, 0.19)
                if t < 0.22 and rng.random() < 0.6:
                    b = (0.36, 0.30, 0.15)                                     # the lowest leaves are dry in August
                lit = 0.62 + 0.55 * t + rng.uniform(-0.1, 0.1)
                x = min(max(x, half * S / 2 + L), (half + 1) * S / 2 - L)
                _leaf(d, x, y, L, L * (0.24 if kind == "gold" else 0.13), a, NT.jitter_col(rng, b, 0.03, lit), rib=0.85, tip=0.7)
            if kind == "horse":                                                   # loose panicle with tiny pale heads
                for k in range(34):
                    t = rng.uniform(0.74, 1.0)
                    x, y = at(t)
                    a = -math.pi / 2 + rng.choice((-1, 1)) * rng.uniform(0.35, 0.9)
                    L = (1.06 - t) * 0.42 * S * rng.uniform(0.5, 1.0)
                    e = (x + math.cos(a) * L, y + math.sin(a) * L)
                    if S / 2 + 8 < e[0] < S - 8 and e[1] > 8:
                        d.line([(x, y), e], fill=stem + (255,), width=4)
                        for _ in range(2):
                            f = rng.uniform(0.5, 1.0)
                            q = (x + math.cos(a) * L * f + rng.uniform(-5, 5), y + math.sin(a) * L * f + rng.uniform(-5, 5))
                            d.ellipse((q[0] - 4, q[1] - 5, q[0] + 4, q[1] + 5), fill=rng.choice(((112, 118, 72, 255), (128, 128, 88, 255), (98, 108, 62, 255))))
    return im


def susuki(rng):
    im, d = _new()
    bl = []
    for k in range(120):
        h = rng.uniform(0.45, 0.98) * S
        lean = rng.gauss(0, 0.24) * S
        bl.append((h, lean, rng.random()))
    bl.sort(key=lambda b: -b[0])
    for h, lean, g in bl:
        bx = S * 0.5 + rng.gauss(0, 0.05) * S
        w = rng.uniform(9, 15)
        base = (0.42, 0.39, 0.22) if g < 0.10 else (0.27, 0.37, 0.16)
        lit = rng.uniform(0.6, 1.1)
        curl = min(0.42, abs(lean) / S * 0.9)                                    # long blades bow over
        L, R = [], []
        for j in range(15):
            t = j / 14
            x = bx + lean * t ** 1.8
            y = S - 2 - h * t + curl * h * t ** 3.2
            ww = w * (1 - t ** 2.2) * 0.5 + 0.8
            L.append((x - ww, y))
            R.append((x + ww, y))
        if min(p[0] for p in L) < 6 or max(p[0] for p in R) > S - 6:
            continue
        col = NT.jitter_col(rng, base, 0.03, lit)
        d.polygon(L + R[::-1], fill=col + (255,))
        d.line([((a[0] + b[0]) / 2, a[1]) for a, b in zip(L, R)], fill=tuple(int(min(255, c * 1.35)) for c in col) + (255,), width=2)
    return im


def sasa(rng):
    im, d = _new()
    base = (0.26, 0.36, 0.14)
    stems = sorted(((rng.uniform(0.12, 0.88), rng.uniform(0.45, 0.93)) for _ in range(15)), key=lambda s: -s[1])
    for x0, h in stems:
        bx = S * (0.5 + (x0 - 0.5) * 0.7)
        x1, y1 = S * x0, S * (1 - h)
        d.line([(bx, S - 2), (bx * 0.4 + x1 * 0.6, S - (S - y1) * 0.6), (x1, y1)], fill=(112, 110, 62, 255), width=6)
        lit = 0.62 + 0.42 * h
        n = rng.randint(5, 7)
        for k in range(n):
            a = -math.pi / 2 + (k - (n - 1) / 2) / n * 4.1 + rng.uniform(-0.15, 0.15)
            L = rng.uniform(0.15, 0.22) * S
            col = NT.jitter_col(rng, base, 0.03, lit * rng.uniform(0.85, 1.15))
            pale = tuple(int(min(255, c * 1.22 + 10)) for c in col)
            ox = x1 + (S * 0.5 - x1) * 0.02
            _leaf(d, ox, y1, L, L * 0.25, a, pale, rib=0, tip=0.7)
            _leaf(d, ox, y1, L * 0.94, L * 0.19, a, col, rib=1.25, tip=0.7)
    return im


def fern(rng):
    im, d = _new()
    base = LEAF_GREEN
    n = 11
    order = sorted(range(n), key=lambda k: -abs(k - (n - 1) / 2))
    for k in order:
        a0 = -math.pi / 2 + (k - (n - 1) / 2) / n * 2.7 + rng.uniform(-0.08, 0.08)
        L = rng.uniform(0.50, 0.70) * S * (1 - 0.18 * abs(k - (n - 1) / 2) / n)
        bow = (1 if a0 > -math.pi / 2 else -1) * rng.uniform(0.35, 0.75)
        x, y, a = S * 0.5 + rng.uniform(-20, 20), S * 0.985, a0
        lit = rng.uniform(0.7, 1.1)
        dry = k == 9                                                              # one low frond of last year
        m = 30
        pts = []
        for j in range(m):
            t = j / m
            x += math.cos(a) * L / m
            y += math.sin(a) * L / m
            a += bow / m * (0.4 + 1.6 * t)
            pts.append((x, y, a, t))
        d.line([(p[0], p[1]) for p in pts], fill=(92, 84, 44, 255), width=5)
        for x, y, a, t in pts[3:]:
            w = 0.105 * S * math.sin(math.pi * min(1.0, 0.16 + t * 0.84)) ** 0.8
            for side in (-1, 1):
                col = NT.jitter_col(rng, base, 0.03, lit * (0.85 + 0.25 * t))
                _leaf(d, x, y, w, 0.026 * S, a + side * 1.15, tuple(int(c * q) for c, q in zip(col, (1.12, 0.72, 0.62))) if dry else col, rib=0, tip=0.6, pts=5)
    return im


def aoki(rng):
    im, d = _new()
    base, old = SHADE_GREEN, random.Random("nature:wildatlas:aoki:old")
    heads = sorted(((rng.uniform(0.16, 0.84), rng.uniform(0.32, 0.84)) for _ in range(11)), key=lambda s: -s[1])
    for x0, h in heads:
        x1, y1 = S * x0, S * (1 - h)
        d.line([(S * (0.5 + (x0 - 0.5) * 0.25), S - 2), (S * (0.5 + (x0 - 0.5) * 0.8), S - (S - y1) * 0.55), (x1, y1)], fill=(66, 78, 38, 255), width=9)
        lit = 0.6 + 0.5 * h
        n = rng.randint(8, 10)
        for k in range(n):
            a = -math.pi / 2 + (k - (n - 1) / 2) / n * 5.4 + rng.uniform(-0.2, 0.2)
            L = rng.uniform(0.13, 0.19) * S
            col = _aged(old, NT.jitter_col(rng, base, 0.03, lit * rng.uniform(0.8, 1.2)))
            poly = NT.leaf_poly(x1, y1, L, L * 0.40, a, pts=8, tip=0.7)
            if not all(_in(px, py, 4) for px, py in poly):
                continue
            d.polygon(poly, fill=col + (255,))
            for _ in range(4):                                                    # gold-dust spots
                t, u = rng.uniform(0.2, 0.85), rng.uniform(-0.12, 0.12)
                qx = x1 + math.cos(a) * L * t - math.sin(a) * L * u
                qy = y1 + math.sin(a) * L * t + math.cos(a) * L * u
                r = rng.uniform(1.6, 3.6)
                d.ellipse((qx - r, qy - r, qx + r, qy + r), fill=(124, 128, 66, 255))
    return im


def yatsude(rng):
    im, d = _new()
    base, old = SHADE_GREEN, random.Random("nature:wildatlas:yatsude:old")
    heads = sorted(((rng.uniform(0.2, 0.8), rng.uniform(0.28, 0.80)) for _ in range(9)), key=lambda s: -s[1])
    for x0, h in heads:
        x1, y1 = S * x0, S * (1 - h)
        d.line([(S * (0.5 + (x0 - 0.5) * 0.2), S - 2), (x1, y1)], fill=(92, 104, 52, 255), width=8)
        lit = 0.65 + 0.45 * h
        n = 8
        R = rng.uniform(0.145, 0.185) * S
        for k in range(n):
            a = -math.pi / 2 + (k - (n - 1) / 2) / n * 5.3 + rng.uniform(-0.05, 0.05)
            L = R * (1.0 - 0.28 * abs(k - (n - 1) / 2) / (n / 2))
            col = _aged(old, NT.jitter_col(rng, base, 0.02, lit * rng.uniform(0.88, 1.15)))
            _leaf(d, x1, y1, L, L * 0.44, a, col, rib=1.35, tip=0.75)
        d.ellipse((x1 - R * 0.13, y1 - R * 0.13, x1 + R * 0.13, y1 + R * 0.13), fill=NT.jitter_col(rng, base, 0.02, lit) + (255,))
    return im


def palm(rng):
    im, d = _new()
    base = (0.21, 0.33, 0.14)
    cx, cy = S * 0.5, S * 0.52
    d.line([(cx, S - 2), (cx, cy)], fill=(96, 100, 52, 255), width=14)
    n = 38
    for k in range(n):
        u = (k - (n - 1) / 2) / ((n - 1) / 2)
        a = -math.pi / 2 + u * 2.45
        L = 0.45 * S * (1 - 0.16 * u * u) * rng.uniform(0.9, 1.0)
        dry = rng.random() < 0.1
        col = NT.jitter_col(rng, (0.38, 0.33, 0.18) if dry else base, 0.025, rng.uniform(0.75, 1.15) * (1.1 if k % 2 else 0.82))
        x1, y1 = cx + math.cos(a) * L * 0.72, cy + math.sin(a) * L * 0.72
        a2 = a + (0.35 if u > 0 else -0.35) * rng.uniform(0.2, 1.0) * abs(u) + (0.0 if rng.random() < 0.6 else rng.uniform(-0.3, 0.3))
        e = (x1 + math.cos(a2) * L * 0.28, y1 + math.sin(a2) * L * 0.28 + 0.03 * S * rng.random())
        w = 0.030 * S
        px, py = -math.sin(a), math.cos(a)
        poly = [(cx, cy), (x1 + px * w * 0.5, y1 + py * w * 0.5), e, (x1 - px * w * 0.5, y1 - py * w * 0.5)]
        poly = [(min(max(x, 6), S - 6), min(max(y, 6), S - 6)) for x, y in poly]
        d.polygon(poly, fill=col + (255,))
    return im


CELLS = [kudzu, tall, susuki, sasa, fern, aoki, yatsude, palm]


def main():
    NT.atlas("WildAtlas", CELLS, "nature:wildatlas", TARGET, cols=4, rows=2, cell=S, out_cell=512)


if __name__ == "__main__":
    main()
