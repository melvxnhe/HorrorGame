"""nature_fill_textures.py - fill pass U2 textures of the nature owner (Tools/world/fill/PLAN.md "nature"). Procedural, own,
deterministic (string seeds). Called by nature_textures.main(); run alone for a quick rebuild of only these:

  /home/user/bpyvenv/bin/python Tools/world/textures/nature_fill_textures.py

Nature_GardenAtlas (2048 x 2048, 4 x 4 cells of 512, drawn at 1024; UV rects nature_lib.GARDEN; cell i: column i % 4, row i // 4,
row 0 = top of the image):
  0 marigold clump       1 salvia clump          2 petunia mound          3 flower bed, top view
  4 sunflower head       5 sunflower leaf        6 eggplant plant         7 tomato plant
  8 cucumber on a net    9 taro clump           10 tall weeds (horseweed) 11 tall grass
 12 ivy patch (front)   13 morning-glory curtain 14 goya curtain         15 garden net (10 cm mesh, cords only)
Side-view plant cells stand on the bottom edge of the cell (card anchor 0). Leaves mid green, flowers bright (U2 brightness rule:
each cell calibrated to GARDEN_TARGET, Rec.709 luma of the opaque texels).
Tileable surfaces: Nature_Yard (packed earth + fine gravel, 2 m), Nature_ConcretePad (2 m), Nature_SoilDry (hoed ridge tops,
u along the row, 2 m), Nature_TreeGrate (cast-iron tree grate, 1.2 m, 0-1 UV).
"""
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nature_textures as NT  # noqa: E402
from nature_textures import leaf_poly, jitter_col, _blade, _twig, fbm, tile_noise, lerp3, save_rgb  # noqa: E402

QW = 1024

# mean luma of the opaque texels per cell (leaves mid green 0.30-0.36, flowers bright; U1 weeds are 0.25-0.38)
GARDEN_TARGET = [0.40, 0.33, 0.40, 0.40,
                 0.50, 0.33, 0.30, 0.32,
                 0.32, 0.36, 0.33, 0.35,
                 0.30, 0.33, 0.32, 0.36]


def _im():
    im = Image.new("RGBA", (QW, QW), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def _c(rng, base, var=0.04, lo=0.75, hi=1.08):
    return jitter_col(rng, base, var, rng.uniform(lo, hi)) + (255,)


def heart(x, y, R, a, n=24):
    """Heart-shaped leaf, tip along angle a (image coords), base notch at (x, y) side."""
    ca, sa = math.cos(a + math.pi / 2), math.sin(a + math.pi / 2)
    out = []
    for j in range(n):
        s = 2 * math.pi * j / n
        hx = 16 * math.sin(s) ** 3
        hy = 13 * math.cos(s) - 5 * math.cos(2 * s) - 2 * math.cos(3 * s) - math.cos(4 * s)
        hx, hy = hx * R / 17, -hy * R / 17
        out.append((x + hx * ca - hy * sa, y + hx * sa + hy * ca))
    return out


def lobed(x, y, R, a, lobes=5, depth=0.55, n=60, spread=2.6):
    """Palmate leaf (goya / cucumber / ivy): `lobes` lobes over `spread` radians, base at (x, y), pointing along a."""
    pts = []
    for j in range(n + 1):
        t = j / n
        th = a - spread / 2 + spread * t
        k = (math.cos(math.pi * lobes * t) + 1) / 2          # 1 at lobe tips
        r = R * (1 - depth + depth * k ** 0.7)
        pts.append((x + math.cos(th) * r, y + math.sin(th) * r))
    pts.append((x, y))
    return pts


def _stem(d, rng, x0, y0, h, lean, col, w0=10, w1=5, n=10):
    pts = [(x0 + lean * (j / n) ** 1.5, y0 - h * j / n) for j in range(n + 1)]
    _twig(d, pts, col, w0, w1)
    return pts


def _leafy_mound(d, rng, base, cx, w, top, n, L, narrow=0.45, tip=0.8):
    """Mound of leaves standing on the bottom edge: leaves sorted back (dark, high) to front (lit, low)."""
    leaves = []
    for k in range(n):
        x = cx + rng.gauss(0, 0.32) * w
        hh = top * (1 - ((x - cx) / (w * 1.1)) ** 2)
        y = QW - rng.uniform(0.0, max(0.05, hh)) * QW
        leaves.append((y, x))
    leaves.sort()
    for y, x in leaves:
        ll = L * rng.uniform(0.7, 1.2)
        a = -math.pi / 2 + rng.uniform(-1.3, 1.3)
        lit = 0.72 + 0.4 * (1 - y / QW) + rng.uniform(-0.1, 0.1)
        d.polygon(leaf_poly(x, y, ll, ll * narrow, a, tip=tip), fill=jitter_col(rng, base, 0.04, lit) + (255,))


# ---------------------------------------------------------------- flowers (bed / pots / garden mix)

def g_marigold(rng):
    im, d = _im()
    # finely divided foliage: many narrow small leaflets
    _leafy_mound(d, rng, (0.20, 0.33, 0.12), QW * 0.5, QW * 0.40, 0.66, 900, 0.06 * QW, narrow=0.42)
    for k in range(40):   # pompom flowers, orange and yellow
        x = QW * rng.uniform(0.14, 0.86)
        if not 70 < x < QW - 70:
            continue
        y = QW * (1 - rng.uniform(0.42, 0.72) * (1 - ((x - QW / 2) / (QW * 0.5)) ** 2))
        R = rng.uniform(34, 52)
        col = (0.97, 0.52, 0.08) if rng.random() < 0.55 else (0.99, 0.76, 0.12)
        d.line([(x, y), (x + rng.uniform(-10, 10), y + R * 1.6)], fill=(70, 96, 40, 255), width=5)
        for ring, f in ((1.0, 0.82), (0.72, 0.95), (0.42, 1.05)):
            for p in range(int(18 * ring) + 4):
                b = 2 * math.pi * p / (int(18 * ring) + 4) + rng.uniform(0, 0.3)
                r = R * ring
                cc = tuple(int(255 * min(1, c * f * rng.uniform(0.9, 1.05))) for c in col) + (255,)
                d.ellipse([x + math.cos(b) * r * 0.6 - r * 0.42, y + math.sin(b) * r * 0.5 - r * 0.36,
                           x + math.cos(b) * r * 0.6 + r * 0.42, y + math.sin(b) * r * 0.5 + r * 0.36], fill=cc)
    return im


def g_salvia(rng):
    im, d = _im()
    _leafy_mound(d, rng, (0.20, 0.33, 0.12), QW * 0.5, QW * 0.4, 0.42, 150, 0.09 * QW, narrow=0.55, tip=0.9)
    for k in range(13):     # scarlet spikes
        x = QW * 0.5 + rng.gauss(0, 0.17) * QW
        h0 = rng.uniform(0.30, 0.42) * QW
        h1 = rng.uniform(0.70, 0.94) * QW
        lean = rng.uniform(-0.05, 0.05) * QW
        pts = [(x + lean * t / 10, QW - h0 - (h1 - h0) * t / 10) for t in range(11)]
        _twig(d, [(x, QW - 1)] + pts, (90, 40, 30, 255), 7, 5)
        for j, (px, py) in enumerate(pts):
            for s in (-1, 1):
                L = 34 * (1 - j / 14)
                col = _c(rng, (0.86, 0.12, 0.08), 0.03, 0.9, 1.08)
                d.polygon(leaf_poly(px, py, L, L * 0.5, -math.pi / 2 + s * 0.9, tip=0.7), fill=col)
            d.ellipse([px - 13, py - 15, px + 13, py + 15], fill=_c(rng, (0.80, 0.10, 0.08), 0.03, 0.9, 1.05))
    return im


def _trumpet(d, rng, x, y, R, col):
    pts = []
    for j in range(40):
        t = 2 * math.pi * j / 40
        r = R * (0.82 + 0.18 * abs(math.cos(2.5 * t)))
        pts.append((x + math.cos(t) * r, y + math.sin(t) * r * 0.85))
    d.polygon(pts, fill=col)
    dark = tuple(int(c * 0.7) for c in col[:3]) + (255,)
    for p in range(5):
        b = 2 * math.pi * p / 5 + 0.3
        d.line([(x, y), (x + math.cos(b) * R * 0.75, y + math.sin(b) * R * 0.65)], fill=dark, width=3)
    d.ellipse([x - R * 0.18, y - R * 0.16, x + R * 0.18, y + R * 0.16], fill=(240, 230, 150, 255))


def g_petunia(rng):
    im, d = _im()
    _leafy_mound(d, rng, (0.27, 0.40, 0.16), QW * 0.5, QW * 0.46, 0.55, 220, 0.075 * QW, narrow=0.6, tip=0.9)
    pal = [(0.92, 0.42, 0.70), (0.70, 0.30, 0.75), (0.96, 0.94, 0.94), (0.88, 0.25, 0.45), (0.55, 0.35, 0.85)]
    main = rng.sample(pal, 2)
    for k in range(42):
        x = QW * 0.5 + rng.gauss(0, 0.24) * QW
        if not 60 < x < QW - 60:
            continue
        top = 0.6 * (1 - ((x - QW / 2) / (QW * 0.52)) ** 2)
        y = QW * (1 - rng.uniform(0.08, max(0.1, top)))
        col = rng.choice(main)
        _trumpet(d, rng, x, y, rng.uniform(34, 48), jitter_col(rng, col, 0.03, rng.uniform(0.9, 1.05)) + (255,))
    return im


def g_bedtop(rng):
    """Flower bed seen from above: leaves to the edges (ragged), mixed blooms."""
    im, d = _im()
    for k in range(900):
        x, y = QW * rng.uniform(0.04, 0.96), QW * rng.uniform(0.04, 0.96)
        if math.hypot(x / QW - 0.5, (y / QW - 0.5) * 1.1) > 0.47 + rng.uniform(-0.05, 0.03):
            continue
        L = rng.uniform(0.04, 0.075) * QW
        d.polygon(leaf_poly(x, y, L, L * 0.5, rng.uniform(0, 6.3)), fill=_c(rng, (0.24, 0.37, 0.14), 0.04, 0.7, 1.12))
    pal = [(0.97, 0.52, 0.08), (0.99, 0.78, 0.12), (0.86, 0.12, 0.08), (0.92, 0.42, 0.70), (0.96, 0.94, 0.94), (0.62, 0.32, 0.80)]
    for k in range(70):
        x, y = QW * rng.uniform(0.1, 0.9), QW * rng.uniform(0.1, 0.9)
        if math.hypot(x / QW - 0.5, (y / QW - 0.5) * 1.1) > 0.42:
            continue
        col = rng.choice(pal)
        R = rng.uniform(26, 42)
        for p in range(10):
            b = 2 * math.pi * p / 10 + rng.uniform(0, 0.3)
            d.ellipse([x + math.cos(b) * R * 0.55 - R * 0.38, y + math.sin(b) * R * 0.55 - R * 0.38,
                       x + math.cos(b) * R * 0.55 + R * 0.38, y + math.sin(b) * R * 0.55 + R * 0.38],
                      fill=jitter_col(rng, col, 0.03, rng.uniform(0.88, 1.04)) + (255,))
        d.ellipse([x - R * 0.25, y - R * 0.25, x + R * 0.25, y + R * 0.25], fill=(230, 190, 60, 255))
    return im


# ---------------------------------------------------------------- sunflower

def g_sun_head(rng):
    im, d = _im()
    c = QW / 2
    R = QW * 0.47
    for layer, (rr, n, col) in enumerate(((1.0, 26, (0.96, 0.70, 0.06)), (0.92, 24, (0.99, 0.80, 0.12)))):
        for p in range(n):
            b = 2 * math.pi * (p + 0.5 * layer) / n + rng.uniform(-0.05, 0.05)
            L = R * rr * rng.uniform(0.88, 1.0)
            d.polygon(leaf_poly(c + math.cos(b) * R * 0.3, c + math.sin(b) * R * 0.3, L * 0.72, L * 0.24, b, tip=0.8),
                      fill=jitter_col(rng, col, 0.03, rng.uniform(0.88, 1.05)) + (255,))
    rd = R * 0.40
    d.ellipse([c - rd, c - rd, c + rd, c + rd], fill=(84, 52, 20, 255))
    gold = math.pi * (3 - math.sqrt(5))
    for k in range(700):    # seed florets on the golden spiral
        r = rd * 0.97 * math.sqrt(k / 700)
        th = k * gold
        x, y = c + math.cos(th) * r, c + math.sin(th) * r
        t = r / rd
        col = (int(60 + 50 * t), int(36 + 30 * t), 14, 255) if t < 0.8 else (150, 112, 40, 255)
        d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=col)
    return im


def g_sun_leaf(rng):
    im, d = _im()
    x, y = QW * 0.5, QW * 0.97
    d.line([(x, y), (x, y - QW * 0.18)], fill=(90, 120, 50, 255), width=16)
    cy = y - QW * 0.16
    R = QW * 0.42
    pts = heart(x, cy - R * 0.95, R, -math.pi / 2, n=60)
    pts = [(px + rng.uniform(-6, 6), py + rng.uniform(-6, 6)) for px, py in pts]   # serrated edge
    d.polygon(pts, fill=(64, 104, 36, 255))
    for k in range(260):   # light / shade mottling inside the blade
        px, py = x + rng.uniform(-R, R), cy - rng.uniform(0, 1.9 * R)
        d.ellipse([px - 30, py - 30, px + 30, py + 30], fill=_c(rng, (0.27, 0.42, 0.15), 0.03, 0.85, 1.12))
    # keep the outline: re-cut by masking outside the heart
    mask = Image.new("L", (QW, QW), 0)
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    im.putalpha(Image.fromarray(np.minimum(np.asarray(im)[..., 3], np.asarray(mask))))
    d = ImageDraw.Draw(im)
    tip = (x, cy - 1.9 * R)
    d.line([(x, cy), tip], fill=(150, 170, 100, 255), width=8)
    for j in range(1, 7):
        t = j / 7
        px, py = x, cy - 1.9 * R * t
        for s in (-1, 1):
            d.line([(px, py), (px + s * R * 0.75 * (1 - t * 0.6), py - R * 0.35)], fill=(130, 155, 85, 255), width=5)
    return im


# ---------------------------------------------------------------- vegetables

def g_eggplant(rng):
    im, d = _im()
    stems = []
    for k in range(3):
        x0 = QW * (0.5 + (k - 1) * 0.08)
        pts = _stem(d, rng, x0, QW - 1, QW * rng.uniform(0.7, 0.9), rng.uniform(-0.15, 0.15) * QW, (80, 50, 75, 255), 14, 7)
        stems.append(pts)
    leaves = []
    for pts in stems:
        for j in range(2, 11):
            px, py = pts[j]
            for s in (-1, 1):
                for rep in range(2):
                    leaves.append((py + rng.uniform(-40, 40), px + rng.uniform(-30, 30), s))
    for py, px, s in sorted(leaves):
        L = rng.uniform(0.14, 0.20) * QW
        a = -math.pi / 2 + s * rng.uniform(0.6, 1.4)
        d.polygon(leaf_poly(px, py, L, L * 0.62, a, pts=9, tip=0.9), fill=_c(rng, (0.30, 0.40, 0.22), 0.03, 0.8, 1.1))
        poly = leaf_poly(px, py, L, L * 0.62, a, pts=9)
        d.line([poly[0], poly[9]], fill=(110, 95, 110, 255), width=4)
    for k in range(6):   # glossy dark-purple fruits hanging, green-purple calyx
        pts = rng.choice(stems)
        px, py = pts[rng.randint(3, 8)]
        px += rng.uniform(-60, 60)
        L, W = rng.uniform(0.13, 0.18) * QW, rng.uniform(0.045, 0.06) * QW
        d.polygon(leaf_poly(px, py, L, W, math.pi / 2 + rng.uniform(-0.25, 0.25), pts=10, tip=0.5), fill=(58, 26, 66, 255))
        d.line([(px - W * 0.15, py + L * 0.3), (px - W * 0.1, py + L * 0.75)], fill=(140, 110, 160, 255), width=5)   # highlight
        d.polygon([(px - 26, py), (px + 26, py), (px, py + 44)], fill=(70, 80, 50, 255))
    for k in range(5):
        pts = rng.choice(stems)
        px, py = pts[rng.randint(5, 10)]
        for p in range(5):
            b = 2 * math.pi * p / 5
            d.ellipse([px + math.cos(b) * 12 - 11, py + math.sin(b) * 12 - 11, px + math.cos(b) * 12 + 11, py + math.sin(b) * 12 + 11],
                      fill=(170, 130, 200, 255))
        d.ellipse([px - 6, py - 6, px + 6, py + 6], fill=(230, 210, 60, 255))
    return im


def g_tomato(rng):
    im, d = _im()
    pts = _stem(d, rng, QW * 0.5, QW - 1, QW * 0.95, rng.uniform(-0.05, 0.05) * QW, (80, 110, 50, 255), 14, 8, n=12)
    for j in range(1, 13):
        px, py = pts[j]
        for s in (-1, 1):   # pinnate leaf: rachis with 5-7 leaflets
            a = -math.pi / 2 + s * rng.uniform(0.8, 1.4)
            L = rng.uniform(0.16, 0.24) * QW * (1 - j / 30)
            ex, ey = px + math.cos(a) * L, py + math.sin(a) * L + L * 0.25
            d.line([(px, py), (ex, ey)], fill=(80, 110, 50, 255), width=5)
            for f in range(6):
                t = (f + 1) / 6.5
                qx, qy = px + (ex - px) * t, py + (ey - py) * t
                for s2 in (-1, 1):
                    ll = rng.uniform(0.035, 0.055) * QW
                    d.polygon(leaf_poly(qx, qy, ll, ll * 0.55, a + s2 * 1.0 + rng.uniform(-0.3, 0.3), tip=0.8),
                              fill=_c(rng, (0.26, 0.40, 0.15), 0.04, 0.8, 1.12))
    for k in range(5):     # trusses of round fruits, ripening red / orange / green
        px, py = pts[rng.randint(2, 9)]
        px += rng.uniform(-90, 90)
        for f in range(rng.randint(3, 5)):
            r = rng.uniform(28, 40)
            qx, qy = px + rng.uniform(-50, 50), py + rng.uniform(10, 80)
            g = rng.random()
            col = (0.88, 0.16, 0.08) if g < 0.5 else ((0.95, 0.45, 0.10) if g < 0.7 else (0.45, 0.62, 0.25))
            d.ellipse([qx - r, qy - r * 0.9, qx + r, qy + r * 0.9], fill=jitter_col(rng, col, 0.03, rng.uniform(0.9, 1.05)) + (255,))
            d.ellipse([qx - r * 0.45, qy - r * 0.6, qx - r * 0.05, qy - r * 0.25], fill=(250, 200, 170, 255))
    for k in range(6):
        px, py = pts[rng.randint(4, 12)]
        px += rng.uniform(-70, 70)
        for p in range(5):
            b = 2 * math.pi * p / 5
            d.polygon(leaf_poly(px, py, 16, 8, b), fill=(240, 210, 50, 255))
    return im


def _climber_patch(d, rng, leaf_fn, n, base):
    for k in range(10):   # vines and tendrils behind
        x0, y0 = QW * rng.uniform(0.1, 0.9), QW
        pts = [(x0 + math.sin(j * 0.7 + k) * 40, y0 - QW * j / 12) for j in range(13)]
        _twig(d, pts, (78, 104, 46, 255), 6, 4)
    items = sorted((QW * rng.uniform(0.0, 1.0), QW * rng.uniform(0.05, 0.95)) for _ in range(n))
    for y, x in items:
        leaf_fn(x, y)


def g_cucumber(rng):
    im, d = _im()

    def leaf(x, y):
        R = rng.uniform(0.07, 0.11) * QW
        d.polygon(lobed(x, y, R, -math.pi / 2 + rng.uniform(-0.8, 0.8), lobes=5, depth=0.25, spread=4.4),
                  fill=_c(rng, (0.25, 0.40, 0.15), 0.04, 0.78, 1.12))
    _climber_patch(d, rng, leaf, 120, None)
    for k in range(7):    # hanging cucumbers
        x, y = QW * rng.uniform(0.15, 0.85), QW * rng.uniform(0.25, 0.8)
        L = rng.uniform(0.16, 0.22) * QW
        d.polygon(leaf_poly(x, y, L, 0.045 * QW, math.pi / 2 + rng.uniform(-0.2, 0.2), pts=10, tip=0.4), fill=_c(rng, (0.24, 0.40, 0.14), 0.02, 0.85, 1.0))
        for j in range(8):
            ox = rng.uniform(-14, 14)
            d.ellipse([x - 3 + ox, y + L * j / 8 - 3, x + 3 + ox, y + L * j / 8 + 3], fill=(190, 205, 150, 255))
    for k in range(12):
        x, y = QW * rng.uniform(0.1, 0.9), QW * rng.uniform(0.1, 0.9)
        for p in range(5):
            b = 2 * math.pi * p / 5
            d.polygon(leaf_poly(x, y, 24, 18, b, tip=0.6), fill=(245, 210, 40, 255))
    return im


def g_taro(rng):
    im, d = _im()
    leaves = []
    for k in range(6):
        a = -math.pi / 2 + (k - 2.5) * 0.26 + rng.uniform(-0.1, 0.1)
        L = rng.uniform(0.45, 0.72) * QW
        x0 = QW * 0.5 + rng.uniform(-30, 30)
        ex, ey = x0 + math.cos(a) * L, QW - 1 + math.sin(a) * L
        leaves.append((L, x0, ex, ey, a))
    leaves.sort(reverse=True)
    for L, x0, ex, ey, a in leaves:
        d.line([(x0, QW - 1), ((x0 + ex) / 2 + 15, (QW + ey) / 2), (ex, ey)], fill=(120, 150, 90, 255), width=16)
        R = rng.uniform(0.17, 0.23) * QW
        tilt = a + rng.choice((-1, 1)) * rng.uniform(1.3, 1.9)     # big shield leaf hangs off the petiole tip
        pts = heart(ex, ey, R, tilt + math.pi, n=40)
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        pts = [(ex + (px - cx), ey + (py - cy) + R * 0.25) for px, py in pts]
        d.polygon(pts, fill=_c(rng, (0.33, 0.47, 0.26), 0.03, 0.85, 1.08))
        cc = (ex, ey + R * 0.25)
        for j in range(7):
            b = tilt + math.pi + (j - 3) * 0.45
            d.line([cc, (cc[0] + math.cos(b) * R * 0.9, cc[1] + math.sin(b) * R * 0.9)], fill=(150, 175, 120, 255), width=4)
    return im


# ---------------------------------------------------------------- tall weeds (empty lots, August)

def g_tallweed(rng):
    im, d = _im()
    for k in range(60):   # grass at the base
        bx = QW * 0.5 + rng.gauss(0, 0.13) * QW
        h = rng.uniform(0.15, 0.45) * QW
        _blade(d, bx, QW - 1, h, rng.uniform(-0.5, 0.5) * h, 14, _c(rng, (0.28, 0.38, 0.15), 0.05, 0.7, 1.05))
    for k in range(9):    # horseweed / goldenrod stalks: dense narrow leaves all the way up, pale panicle on top
        x0 = QW * rng.uniform(0.22, 0.78)
        h = rng.uniform(0.70, 0.97) * QW
        pts = _stem(d, rng, x0, QW - 1, h, rng.uniform(-0.08, 0.08) * QW, (92, 108, 58, 255), 9, 5, n=14)
        for j in range(1, 13):
            px, py = pts[j]
            for s in (-1, 1):
                L = rng.uniform(0.05, 0.085) * QW * (1 - j / 18)
                d.polygon(leaf_poly(px, py, L, L * 0.22, -math.pi / 2 + s * rng.uniform(0.5, 1.1), tip=0.7),
                          fill=_c(rng, (0.30, 0.40, 0.17), 0.04, 0.78, 1.1))
        tx, ty = pts[-1]
        for f in range(16):
            a = -math.pi / 2 + rng.uniform(-0.9, 0.9)
            L = rng.uniform(0.03, 0.09) * QW
            ex, ey = tx + math.cos(a) * L, ty + 30 + math.sin(a) * L * 0.8
            d.line([(tx, ty + 40), (ex, ey)], fill=(120, 130, 80, 255), width=3)
            d.ellipse([ex - 9, ey - 9, ex + 9, ey + 9], fill=_c(rng, (0.43, 0.49, 0.36), 0.04, 0.85, 1.05))         # August: heads still green (FR-734)
    return _recolour(im, (0.92, 1.0, 1.08))


def g_tallgrass(rng):
    im, d = _im()
    blades = []
    for k in range(170):
        bx = QW * 0.5 + rng.gauss(0, 0.11) * QW
        h = rng.uniform(0.35, 0.97) * QW
        lean = (bx - QW * 0.5) * rng.uniform(0.3, 1.0) + rng.uniform(-0.2, 0.2) * h
        blades.append((h, bx, lean))
    blades.sort(reverse=True)
    for h, bx, lean in blades:
        g = rng.random()
        base = (0.44, 0.42, 0.25) if g < 0.12 else ((0.27, 0.38, 0.14) if g < 0.55 else (0.33, 0.44, 0.18))
        _blade(d, bx, QW - 1, h, lean, rng.uniform(12, 20), jitter_col(rng, base, 0.05, rng.uniform(0.75, 1.1)) + (255,),
               curl=rng.uniform(0, 0.35) if h > 0.6 * QW else 0.0)
    global_q = NT.Q
    NT.Q = QW
    NT._foxtails(d, rng, 10, (0.3, 0.7), (0.75, 0.97), droop=0.8)
    NT.Q = global_q
    return _recolour(im, (0.92, 1.0, 1.08))


# ---------------------------------------------------------------- walls and curtains

def g_ivy(rng):
    """Boston-ivy / ivy patch, front view: three-lobed leaves, young lighter ones at the edges, ragged outline."""
    im, d = _im()
    for k in range(14):
        x0, y0 = QW * rng.uniform(0.1, 0.9), QW * rng.uniform(0.5, 1.0)
        pts = [(x0, y0)]
        for j in range(8):
            a = -math.pi / 2 + rng.uniform(-1.2, 1.2)
            pts.append((pts[-1][0] + math.cos(a) * 70, pts[-1][1] + math.sin(a) * 70))
        _twig(d, pts, (96, 80, 58, 255), 6, 4)
    items = []
    for k in range(520):
        x, y = QW * rng.uniform(0.04, 0.96), QW * rng.uniform(0.04, 0.96)
        r = math.hypot(x / QW - 0.5, y / QW - 0.5)
        if r > 0.47 + rng.uniform(-0.08, 0.02):
            continue
        items.append((rng.random(), x, y, r))
    items.sort()
    for _, x, y, r in items:
        R = rng.uniform(0.045, 0.075) * QW * (1.1 - 0.5 * r)
        young = r > 0.36 and rng.random() < 0.5
        col = (0.38, 0.50, 0.20) if young else (0.22, 0.36, 0.13)
        d.polygon(lobed(x, y, R, -math.pi / 2 + rng.uniform(-0.6, 0.6), lobes=3, depth=0.45, spread=3.2), fill=_c(rng, col, 0.04, 0.8, 1.15))
    return im


def g_mg_curtain(rng):
    im, d = _im()

    def leaf(x, y):
        R = rng.uniform(0.045, 0.07) * QW
        d.polygon(heart(x, y, R, rng.uniform(0, 6.28)), fill=_c(rng, (0.24, 0.335, 0.14), 0.04, 0.8, 1.15))
    _climber_patch(d, rng, leaf, 260, None)
    for k in range(24):    # funnel flowers, blue-violet and pink, white throat
        x, y = QW * rng.uniform(0.08, 0.92), QW * rng.uniform(0.08, 0.92)
        R = rng.uniform(34, 46)
        col = (0.36, 0.34, 0.82) if rng.random() < 0.55 else ((0.80, 0.36, 0.66) if rng.random() < 0.6 else (0.55, 0.30, 0.78))
        d.ellipse([x - R, y - R, x + R, y + R], fill=jitter_col(rng, col, 0.03, rng.uniform(0.9, 1.05)) + (255,))
        d.ellipse([x - R * 0.32, y - R * 0.32, x + R * 0.32, y + R * 0.32], fill=(240, 236, 240, 255))
    return im


def g_goya_curtain(rng):
    im, d = _im()

    def leaf(x, y):
        R = rng.uniform(0.05, 0.08) * QW
        d.polygon(lobed(x, y, R, -math.pi / 2 + rng.uniform(-1, 1), lobes=5, depth=0.7, spread=4.6, n=80),
                  fill=_c(rng, (0.26, 0.36, 0.15), 0.04, 0.8, 1.12))         # C7K-3: the leaf green of the other plants
    _climber_patch(d, rng, leaf, 230, None)
    for k in range(4):   # warty bitter gourds
        x, y = QW * rng.uniform(0.2, 0.8), QW * rng.uniform(0.2, 0.7)
        L = rng.uniform(0.18, 0.26) * QW
        d.polygon(leaf_poly(x, y, L, 0.07 * QW, math.pi / 2 + rng.uniform(-0.15, 0.15), pts=10, tip=0.6), fill=_c(rng, (0.40, 0.58, 0.26), 0.02, 0.9, 1.05))
        for j in range(30):
            px, py = x + rng.uniform(-0.025, 0.025) * QW, y + L * rng.uniform(0.1, 0.85)
            d.ellipse([px - 5, py - 5, px + 5, py + 5], fill=(150, 190, 110, 255))
    for k in range(16):
        x, y = QW * rng.uniform(0.1, 0.9), QW * rng.uniform(0.1, 0.9)
        for p in range(5):
            d.polygon(leaf_poly(x, y, 20, 15, 2 * math.pi * p / 5, tip=0.6), fill=(248, 220, 60, 255))
    return im


def g_net(rng):
    """Garden net (green curtain net), 10 cm mesh; the cell spans 0.5 m (5 meshes). Cords only, the rest transparent."""
    im, d = _im()
    step = QW / 5
    col = (70, 150, 90, 255)
    for i in range(6):
        o = i * step
        o = min(max(o, 4), QW - 5)
        d.line([(o, 0), (o + rng.uniform(-4, 4), QW)], fill=col, width=7)
        d.line([(0, o), (QW, o + rng.uniform(-4, 4))], fill=col, width=7)
    for i in range(6):
        for j in range(6):
            x, y = min(max(i * step, 6), QW - 6), min(max(j * step, 6), QW - 6)
            d.ellipse([x - 8, y - 8, x + 8, y + 8], fill=(60, 130, 80, 255))
    return im


GARDEN_CELLS = [g_marigold, g_salvia, g_petunia, g_bedtop,
                g_sun_head, g_sun_leaf, g_eggplant, g_tomato,
                g_cucumber, g_taro, g_tallweed, g_tallgrass,
                g_ivy, g_mg_curtain, g_goya_curtain, g_net]


# ---------------------------------------------------------------- ground surfaces (tileable)

def yard():
    """Back-yard ground (U2 lot use "yard"): packed light grey-beige earth with worn fine gravel, tileable 2 m (1024 px)."""
    rng = random.Random("nature:yard")
    nrng = np.random.default_rng(201)
    S = 1024
    n = fbm(nrng, S, 4, 6)
    fine = tile_noise(nrng, S, 256)
    earth = lerp3((0.36, 0.33, 0.28), (0.52, 0.48, 0.41), np.clip(0.55 * n + 0.45 * fine, 0, 1))
    im = Image.fromarray(np.clip(earth * 255, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    dens = fbm(np.random.default_rng(202), S, 4, 4)
    for k in range(26000):
        x, y = rng.random() * S, rng.random() * S
        if dens[int(y) % S, int(x) % S] < rng.uniform(0.35, 0.75):
            continue
        r = rng.uniform(1.5, 5.0)
        g = rng.uniform(0.42, 0.68)
        col = jitter_col(rng, (g, g * 0.98, g * 0.93), 0.03)
        for ox in (-S, 0, S):
            for oy in (-S, 0, S):
                if -8 < x + ox < S + 8 and -8 < y + oy < S + 8:
                    d.ellipse([x + ox - r, y + oy - r * 0.8, x + ox + r, y + oy + r * 0.8], fill=col)
    a = np.asarray(im).astype(np.float32) / 255
    save_rgb(a, "Yard")


def concrete_pad():
    """Poured concrete pad (shed / bike / tap spot in a yard), broom finish, tileable 2 m."""
    nrng = np.random.default_rng(203)
    S = 1024
    n = fbm(nrng, S, 4, 6)
    sp = tile_noise(nrng, S, 512)
    v = 0.60 + 0.07 * (n - 0.5) + 0.05 * (sp - 0.5)
    rows = np.sin(np.arange(S) * 2 * math.pi * 128 / S + 3 * tile_noise(nrng, S, 16)[:, :1].ravel())[:, None]   # broom lines
    v = v + 0.012 * rows
    stain = np.clip((fbm(nrng, S, 8, 4) - 0.62) * 3, 0, 1)
    v = v - 0.10 * stain
    save_rgb(np.stack([v * 0.99, v * 0.985, v * 0.95], -1), "ConcretePad")


def soil_dry():
    """Hoed ridge tops of a vegetable plot: lighter dry crumbs, hoe marks across the row (u = along the row), tileable 2 m."""
    nrng = np.random.default_rng(204)
    S = 1024
    n = fbm(nrng, S, 8, 6)
    clods = tile_noise(nrng, S, 128)
    v = 0.45 * n + 0.55 * clods
    col = lerp3((0.16, 0.12, 0.08), (0.40, 0.32, 0.23), np.clip(v, 0, 1))
    x = np.arange(S)[None, :]
    marks = 0.5 + 0.5 * np.sin(x * 2 * math.pi * 16 / S + 2.0 * tile_noise(nrng, S, 8))   # hoe strokes every 12.5 cm
    col = col * (0.92 + 0.10 * marks[..., None])
    spots = tile_noise(nrng, S, 256) > 0.93
    col[spots] = col[spots] * 0.65
    save_rgb(np.clip(col, 0, 1), "SoilDry")


def tree_grate():
    """Cast-iron tree grate, 1.2 m square seen from above (0-1 UV over the plate): concentric square bars with radial ribs,
    weathered grey iron (lighter rust-grey than new iron so it does not read as a black hole), soil in the slots."""
    S = 512
    yy, xx = np.mgrid[0:S, 0:S] / (S - 1) - 0.5
    cheb = np.maximum(np.abs(xx), np.abs(yy))
    nrng = np.random.default_rng(205)
    n = fbm(nrng, S, 8, 4)
    iron = np.stack([0.40 + 0.08 * n, 0.38 + 0.07 * n, 0.35 + 0.06 * n], -1)
    soil = np.stack([0.20 + 0.06 * n, 0.16 + 0.05 * n, 0.12 + 0.04 * n], -1)
    ring = (np.mod(cheb * 1.2 / 0.05, 1.0) < 0.45)                       # 5 cm pitch, slots 2.75 cm
    ang = np.arctan2(yy, xx)
    rib = np.abs(np.mod(ang * 16 / (2 * math.pi), 1.0) - 0.5) > 0.42
    frame = (cheb > 0.46) | (cheb < 0.215)
    solid = ring | rib | frame
    out = np.where(solid[..., None], iron, soil)
    save_rgb(np.clip(out, 0, 1), "TreeGrate")


# ---------------------------------------------------------------- U2 round 2: street-tree leaf atlas (review nature S1)
# Nature_StreetLeafAtlas, 2 x 2 like Nature_LeafAtlas (same QUAD rects): q0 summer zelkova (fresh yellow-green), q1 crape myrtle
# (サルスベリ) leaves with pink panicles in bloom (August), q2 dogwood (ハナミズキ, a bit bluer), q3 = a loose twig for the rim of the crowns (graphics loop).
# The U1 LeafAtlas (luma 0.20) is unchanged; only the street trees use this one (luma 0.30-0.36, like the garden atlas).
STREET_LEAF_TARGET = [0.32, 0.36, 0.31, 0.32]


def _recolour(im, mul):
    a = np.asarray(im).astype(np.float32)
    a[..., :3] = np.clip(a[..., :3] * np.array(mul, np.float32), 0, 255)
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def sl_zelkova(rng):
    return _recolour(NT.q_broadleaf(rng), (1.05, 1.0, 0.86))


def sl_dogwood(rng):
    return _recolour(NT.q_broadleaf(rng), (0.95, 1.0, 1.06))


def sl_crape(rng):
    """Crape myrtle spray: the broadleaf spray (smaller, glossier) with conical pink panicles on the twig tips in the upper half."""
    im = _recolour(NT.q_broadleaf(rng), (1.0, 1.0, 0.9))
    Q = im.size[0]
    al = np.asarray(im)[..., 3]
    d = ImageDraw.Draw(im)
    for k in range(rng.randint(9, 12)):
        for _ in range(40):
            x, y = rng.uniform(0.12, 0.88) * Q, rng.uniform(0.06, 0.55) * Q
            if al[int(y), int(x)] > 128:
                break
        h = rng.uniform(0.09, 0.15) * Q
        w = h * rng.uniform(0.45, 0.6)
        base = (0.86, rng.uniform(0.38, 0.48), rng.uniform(0.58, 0.68))
        for j in range(int(h * w / 260)):
            t = rng.random()
            yy = y - t * h
            xx = x + rng.uniform(-0.5, 0.5) * w * (1 - t * 0.8)
            r = rng.uniform(0.006, 0.011) * Q
            c = jitter_col(rng, base, 0.05, rng.uniform(0.8, 1.12))
            d.ellipse((xx - r, yy - r, xx + r, yy + r), fill=c + (255,))
    return im


def sl_twig(rng):
    """q3 (graphics loop GR-5, was a second zelkova cell): one long loose twig with single leaves and bare ends, for the rim of the crowns: the
    outline against the evening sky is made of leaves with sky between them."""
    Q = NT.Q
    im = Image.new("RGBA", (Q, Q), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    base = (0.23, 0.31, 0.105)

    def leaf(x, y, a):
        if 60 < x < Q - 60 and 60 < y < Q - 60:
            L = rng.uniform(0.050, 0.072) * Q
            poly = NT.leaf_poly(x, y, L, L * rng.uniform(0.40, 0.50), a, pts=7, tip=0.8)
            col = NT._shade(rng, base, y, x)
            d.polygon(poly, fill=col + (255,))
            d.line([poly[0], poly[7]], fill=tuple(int(c * 0.78) for c in col) + (255,), width=4)

    def twig(x, y, a, L, w, depth):
        pts = NT._branch_pts(rng, x, y, a, L, segs=9, wobble=0.13)
        NT._twig(d, pts, (66, 54, 38), w, max(3, w * 0.4))
        for i in range(1, len(pts)):
            f = i / (len(pts) - 1)
            if depth and i in (2, 4, 5, 7):
                s = 1 if i % 2 else -1
                twig(pts[i][0], pts[i][1], a + s * rng.uniform(0.5, 0.95), L * rng.uniform(0.32, 0.5) * (1.15 - 0.5 * f), w * 0.55, 0)
            if f > 0.2:
                for s in (-1, 1):
                    if rng.random() < (0.72 if f < 0.9 else 0.45):
                        leaf(pts[i][0], pts[i][1], a + s * rng.uniform(0.45, 1.1))
    for a in (-1.57, -2.15, -1.0):
        twig(Q * 0.5, Q * 0.965, a + rng.uniform(-0.1, 0.1), Q * (0.88 if a == -1.57 else 0.62), 16 if a == -1.57 else 11, 1)
    return _recolour(im, (1.05, 1.0, 0.86))


def street_leaf_atlas():
    NT.atlas("StreetLeafAtlas", [sl_zelkova, sl_crape, sl_dogwood, sl_twig], "nature:streetleaf", STREET_LEAF_TARGET)


def main():
    street_leaf_atlas()
    NT.atlas("GardenAtlas", GARDEN_CELLS, "nature:gardenatlas", GARDEN_TARGET, cols=4, rows=4, cell=QW, out_cell=512)
    yard()
    concrete_pad()
    soil_dry()
    tree_grate()


if __name__ == "__main__":
    main()
