#!/usr/bin/env python3
"""town_road.py - the hard ground of the town seen from 0.5 to 3 m (graphics loop round 2, package P2; DECISIONS FR-300 ..). The tiles of round 1
had 8 mm per texel: a stone of the asphalt is 5 to 13 mm, so the road read as cloth. Here one texel is 2 mm.

  TownRoad_Asphalt      dense asphalt of an old road: light crushed stone worn free in grey bitumen, 2 m tile. A = polished stone faces (+ normal)
  TownRoad_AsphaltNew   patches and trenches: young, dark, few stones free, 2 m tile (uses the normal of the old one)
  TownRoad_Concrete     cast concrete of kerbs, gutters and pads, 2 m tile (+ normal)
  TownRoad_Slabs        pavement flags 0.3 x 0.3 m, 2.4 m tile (+ normal)
  TownRoad_Blocks       interlocking pavers 0.2 x 0.1 m, terracotta and grey, 2 m tile (+ normal)
  TownRoad_Lids         gutter lids and cast-iron covers, atlas (LID_CELLS) (+ normal)
  TownRoad_Paint        road paint: brightness of the coat; A = how long the coat holds at this point (first gone: on stone tops, at cracks and chips)
Deterministic. Run: nice /home/user/bpyvenv/bin/python Tools/world/textures/town_road.py [name ...]   (numpy, scipy, PIL); --check looks at the finished pictures"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

from town_wear import tile_band, rank01, smooth
from town_ground import cells

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = os.path.join(ROOT, "Assets/Iwatsuki/Art/Textures/TownRoad")
N = 1024


def save(a, name):
    """(h, w, 3 or 4) in 0..1, row 0 = top"""
    os.makedirs(OUT, exist_ok=True)
    g = np.random.default_rng(3)
    a = np.clip(np.floor(np.clip(a, 0, 1) * 255 + g.random(a.shape[:2])[..., None]), 0, 255).astype(np.uint8)
    Image.fromarray(a, "RGBA" if a.shape[2] == 4 else "RGB").save(os.path.join(OUT, name + ".png"), compress_level=6)
    print("wrote", name, a.shape, "mean", (a.mean((0, 1)) / 255).round(3))


def stones(seed, layers, m=2.0, n=N, uneven=0.15):
    """crushed stone in bitumen: layers = (size m, share of the cells that are free, gap m), large ones on top.
    -> cover 0..1 (soft edge), random values per stone (4), height (m), slope of the stone's face"""
    cov = np.zeros((n, n))
    rnd = np.zeros((n, n, 4))
    h = np.zeros((n, n))
    face = np.zeros((n, n, 2))                                                   # every face leans its own way: that is what glitters under a lamp
    g = np.random.default_rng(seed)
    clump = tile_band(n, 6, 40, seed + 1, 1.0)
    for size, share, gap in layers:
        i, d1, d2, k = cells(n, m, size, seed + int(size * 1e5))
        free = g.random(k)
        r = g.random((k, 4))
        lean = g.normal(0, 0.13, (k, 2))
        e = (d2 - d1) * 0.5 - gap * (0.6 + 0.8 * r[:, 3])[i]                    # distance to the stone's own edge: angular pieces
        on = np.clip(e / 0.0012 + 0.5, 0, 1) * (free[i] < share * (1 + uneven * clump))
        on = on * (1 - cov)
        h = np.where(on > 0.5, np.clip(e / 0.0016, 0, 1) * size * 0.10 + 0.0009, h)            # flat worn tops with a small bevel
        face = np.where((on > 0.5)[..., None], lean[i], face)
        rnd = np.where((on > 0.5)[..., None], r[i], rnd)
        cov = np.maximum(cov, on)
    return cov, rnd, h, face


def asphalt():
    m = 2.0
    fine, mid = tile_band(N, 170, 500, 101, 0.2), tile_band(N, 14, 90, 102, 1.0)
    cov, r, h, face = stones(110, ((0.0135, 0.42, 0.0013), (0.0092, 0.55, 0.0010), (0.0062, 0.62, 0.0008)))
    tone = 0.395 + 0.075 * (r[..., 0] - 0.5) * 2
    tone = np.where(r[..., 1] > 0.95, 0.60, tone)                               # a few white quartz grains
    tone = np.where(r[..., 1] < 0.08, 0.25, tone)
    warm = np.where(r[..., 2] > 0.86, 0.10, np.where(r[..., 2] < 0.18, -0.06, 0.0)) + 0.01
    stone = np.stack([tone * (1 + warm), tone, tone * (1 - warm * 1.1)], -1) * (1 + 0.05 * fine)[..., None]
    bitumen = np.array([0.196, 0.196, 0.202]) * (1 + 0.10 * fine + 0.07 * mid)[..., None]
    c = bitumen + (stone - bitumen) * cov[..., None]
    c *= 0.315 / c.mean()
    a = cov * (0.55 + 0.45 * r[..., 3])
    save(np.dstack([c, a]), "TownRoad_Asphalt_Color")
    bump(h + 0.00016 * fine, face * cov[..., None], m, "TownRoad_Asphalt", 0.7, 0.8)

    # young asphalt: the same mix, still black and closed, a third of the stones shows as grey under the film
    cov, r, h, face = stones(150, ((0.0092, 0.16, 0.0014), (0.0062, 0.30, 0.0010)))
    tone = 0.265 + 0.05 * (r[..., 0] - 0.5) * 2
    c = np.array([0.182, 0.183, 0.190]) * (1 + 0.13 * fine + 0.06 * mid)[..., None]
    c = c + (np.stack([tone * 1.01, tone, tone * 0.99], -1) - c) * (cov * 0.75)[..., None]
    c *= 0.215 / c.mean()
    save(c, "TownRoad_AsphaltNew_Color")


def bump(h, face, metres, name, soft=0.7, steep=1.0):
    """relief from a height field (m) and, on top, the slopes of the single stones / blocks"""
    h = ndi.gaussian_filter(h, soft, mode="wrap")
    px = metres / h.shape[1]
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * px) * steep
    gy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) / (2 * px) * steep
    n = np.stack([-gx, -gy, np.ones_like(h)], -1)
    n[..., :2] += 0 if face is None else face
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    save(n * 0.5 + 0.5, name + "_Normal")


def pores(seed, m, count, r0, r1):
    """small round holes: depth 0..1"""
    g = np.random.default_rng(seed)
    a = np.zeros((N, N))
    for _ in range(count):
        x, y, r = g.uniform(0, N), g.uniform(0, N), g.uniform(r0, r1) / m * N
        k = int(r + 2)
        ix, iy = np.arange(int(x) - k, int(x) + k + 1), np.arange(int(y) - k, int(y) + k + 1)
        d = np.hypot(ix[None, :] - x, (iy[:, None] - y) * g.uniform(0.9, 1.5))
        j = np.ix_(iy % N, ix % N)
        a[j] = np.maximum(a[j], np.clip(r - d + 0.5, 0, 1))
    return a


def concrete():
    """cast concrete that lay in the weather: the cement skin is worn off in patches, sand and small stones show; 2 m tile"""
    m = 2.0
    fine, mid, big = tile_band(N, 150, 500, 301, 0.2), tile_band(N, 14, 90, 302, 1.0), tile_band(N, 2, 9, 303, 1.0)
    worn = smooth(-0.3, 1.3, 0.8 * mid + 0.7 * big)
    cov, r, h, face = stones(310, ((0.0095, 0.45, 0.0016), (0.0058, 0.55, 0.0010)), m)
    cov = cov * worn
    skin = 0.615 * (1 + 0.030 * fine + 0.030 * mid + 0.022 * big)
    tone = 0.52 + 0.16 * (r[..., 0] - 0.5) * 2
    warm = 0.03 + 0.07 * (r[..., 2] - 0.4)
    c = np.stack([skin * 1.008, skin, skin * 0.968], -1) * (1 - 0.10 * worn)[..., None]
    c = c + (np.stack([tone * (1 + warm), tone, tone * (1 - warm)], -1) - c) * (cov * 0.8)[..., None]
    p = pores(311, m, 900, 0.0012, 0.0034)
    c *= (1 - 0.62 * p)[..., None]
    c *= np.array([0.606, 0.603, 0.586]) / c.mean((0, 1))
    save(c, "TownRoad_Concrete_Color")
    bump(0.0007 * mid + 0.00022 * fine + h * cov * 0.8 - 0.0022 * p, face * cov[..., None] * 0.6, m, "TownRoad_Concrete", 0.7, 0.9)


def slabs():
    """pavement flags 0.3 x 0.3 m (2.4 m tile): washed concrete with small stones, some plain ones, worn arrises, sand and moss in the joints"""
    m, k = 2.4, 8
    g = np.random.default_rng(320)
    fine, mid = tile_band(N, 150, 500, 321, 0.2), tile_band(N, 10, 70, 322, 1.0)
    x = (np.arange(N) + 0.5) * m / N
    X, Y = np.meshgrid(x, x)
    i, j = (X / 0.3).astype(int) % k, (Y / 0.3).astype(int) % k
    r1, r2, r3 = g.random((k, k)), g.random((k, k)), g.random((k, k))
    ex, ey = 0.15 - np.abs(X % 0.3 - 0.15), 0.15 - np.abs(Y % 0.3 - 0.15)
    e = np.minimum(ex, ey) + 0.0016 * tile_band(N, 12, 60, 323, 0.9)
    corner = np.hypot(np.clip(0.020 - ex, 0, 1), np.clip(0.020 - ey, 0, 1))
    e = np.where(corner > 0.020, np.minimum(e, 0.026 - corner), e)                 # rounded corners
    joint = 1 - smooth(0.0022, 0.0050, e)
    arris = 1 - smooth(0.004, 0.016, e)
    washed = (r2[j, i] < 0.72)
    cov, r, h, face = stones(330, ((0.0100, 0.55, 0.0014), (0.0066, 0.62, 0.0011)), m)
    cov = cov * np.where(washed, 1.0, 0.25 * smooth(0.2, 1.4, mid))
    base = 0.560 * (1 + 0.13 * (r1[j, i] - 0.5) * 2) * (1 + 0.035 * fine + 0.040 * mid)
    tone = base * (0.93 + 0.42 * (r[..., 0] - 0.45))
    warm = 0.10 * (r[..., 2] - 0.42)
    t = 0.02 * (r3[j, i] - 0.5)
    c = np.stack([base * (1.0 + t), base * 0.992, base * (0.965 - t)], -1) * np.where(washed, 0.90, 1.0)[..., None]
    c = c + (np.stack([tone * (1 + warm), tone, tone * (1 - warm)], -1) - c) * (cov * 0.9)[..., None]
    c *= (1 - 0.20 * arris * (0.6 + 0.4 * np.tanh(mid)))[..., None]
    fill = np.stack([0.245 * (1 + 0.2 * fine), 0.235 * (1 + 0.2 * fine), 0.195 * (1 + 0.2 * fine)], -1)
    green = smooth(0.4, 1.5, tile_band(N, 3, 20, 324, 1.0))[..., None]
    fill = fill * (1 - green) + np.array([0.17, 0.19, 0.095]) * green
    c = c * (1 - joint[..., None]) + fill * joint[..., None]
    gum = pores(325, m, 26, 0.009, 0.016)
    c *= (1 - 0.30 * gum)[..., None]
    c *= np.array([0.527, 0.522, 0.505]) / c.mean((0, 1))
    save(c, "TownRoad_Slabs_Color")
    lean = g.normal(0, 0.020, (k, k, 2))[j, i] * (1 - joint)[..., None]             # none of them lies quite level
    bump(h * cov * 0.9 - 0.0035 * joint - 0.0016 * arris + 0.0002 * fine, face * cov[..., None] * 0.7 + lean, m, "TownRoad_Slabs", 0.7, 0.9)


def spread(crowd, k, width, m, taken=None):
    """k stones of a running bond of 20 x 10, evenly spread but without a figure: a regular one shows as a 2 m repeat from standing height"""
    gy, gx = np.mgrid[0:20, 0:10]
    px, py = (gx * 0.2 - 0.1 * (gy % 2)) % m, gy * 0.1
    on = np.zeros((20, 10), bool)
    for _ in range(k):
        a, b = np.unravel_index(np.argmin(crowd + 9 * on + (0 if taken is None else 9 * taken)), on.shape)
        on[a, b] = True
        dx, dy = np.abs(px - px[a, b]), np.abs(py - py[a, b])
        d2 = np.minimum(dx, m - dx) ** 2 + np.minimum(dy, m - dy) ** 2
        crowd = crowd + np.exp(-d2 / (2 * width ** 2))
    return on


def blocks():
    """interlocking pavers 0.2 x 0.1 m of the prefectural road (2 m tile, the pattern of the old tile): faded terracotta among grey-beige, bevelled,
    worn to the stones, sand and dirt in the joints.
    What makes them blocks under a warm lamp (FR-570): the line round each stone, 5 mm of dirt and the shaded bevel beside it. A difference in hue alone
    (FR-496) disappears there. The lines are finer than a pixel from 9 m on, and IwImportRules.CalmMips takes contrast out of the small mip levels, so
    that rows of 1 to 2 pixels do not flicker under the grain (critic r3 20)."""
    m = 2.0
    g = np.random.default_rng(340)
    fine, mid = tile_band(N, 150, 500, 341, 0.2), tile_band(N, 10, 70, 342, 1.0)
    x = (np.arange(N) + 0.5) * m / N
    X, Y = np.meshgrid(x, x)
    j = (Y / 0.1).astype(int) % 20
    xs = (X + 0.1 * (j % 2)) % m
    i = (xs / 0.2).astype(int) % 10
    ex, ey = 0.1 - np.abs(xs % 0.2 - 0.1), 0.05 - np.abs(Y % 0.1 - 0.05)
    e = np.minimum(ex, ey) + 0.0009 * tile_band(N, 14, 70, 343, 0.9)
    joint, bevel = 1 - smooth(0.0026, 0.0049, e), 1 - smooth(0.0049, 0.0122, e)
    red = spread(np.random.default_rng(351).random((20, 10)) * 0.30, 50, 0.17, m)              # a quarter of the stones
    pick = np.random.default_rng(352)
    dark = spread(pick.random((20, 10)) * 0.3, 34, 0.20, m, red)                               # and the grey ones are not all of one batch
    light = spread(pick.random((20, 10)) * 0.3, 26, 0.22, m, red | dark)
    r1, r2 = g.normal(0, 1, (20, 10)), g.random((20, 10))
    stone = np.where(red[..., None], np.array([0.555, 0.345, 0.275]), np.array([0.583, 0.556, 0.508]))
    stone = stone * (1 + 0.035 * np.clip(r1, -2, 2) - 0.09 * dark + 0.05 * light)[..., None]
    fade = (0.03 + 0.12 * r2)[..., None]
    stone = stone * (1 - fade) + np.array([0.525, 0.50, 0.46]) * fade                          # the colour coat is worn off, more on some
    col = stone[j, i] * (1 + 0.040 * fine + 0.045 * mid)[..., None]
    cov, r, h, face = stones(350, ((0.0060, 0.50, 0.0011),), m)
    cov = cov * smooth(-0.4, 1.2, mid + 1.2 * (r2[j, i] - 0.5))
    tone = 0.47 + 0.24 * (r[..., 0] - 0.5)
    col = col + (np.stack([tone * 1.03, tone, tone * 0.95], -1) - col) * (cov * 0.55)[..., None]
    col *= (1 - 0.28 * bevel)[..., None]
    fill = np.array([0.150, 0.135, 0.112]) * (1 + 0.22 * fine)[..., None]
    col = col * (1 - joint[..., None]) + fill * joint[..., None]
    col *= (1 - 0.28 * pores(345, m, 30, 0.008, 0.015))[..., None]
    old = np.asarray(Image.open(os.path.join(ROOT, "Assets/Iwatsuki/Art/Textures/Streets_PaveRedGrey/Streets_PaveRedGrey_Color.png")).convert("RGB"), np.float32).mean((0, 1)) / 255
    save(col * old / col.mean((0, 1)), "TownRoad_Blocks_Color")
    lean = g.normal(0, 0.022, (20, 10, 2))[j, i] * (1 - joint)[..., None]
    bump(h * cov * 0.5 - 0.0045 * joint - 0.0027 * bevel + 0.0002 * fine, face * cov[..., None] * 0.4 + lean, m, "TownRoad_Blocks", 0.7, 0.8)


FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
# cells of the lid atlas in UV (u0, v0, u1, v1; v up): four gutter lids 0.6 x 0.28 m, sewer lid, sluice valve, stop valve, hydrant, water meter
LID_CELLS = {"gutter0": (0, .75, .5, 1), "gutter1": (.5, .75, 1, 1), "gutter2": (0, .5, .5, .75), "gutter3": (.5, .5, 1, .75), "sewer": (0, 0, .5, .5),
             "valve": (.5, .25, .75, .5), "stop": (.75, .25, 1, .5), "hydrant": (.5, 0, .75, .25), "meter": (.75, 0, 1, .25)}


def lids():
    """everything that covers a hole in the street, one atlas: concrete lids of the side gutter and cast iron. Generic words only (what the lid is)."""
    fine, mid = tile_band(N, 150, 500, 401, 0.2), tile_band(N, 12, 80, 402, 1.0)
    col, h, face = np.zeros((N, N, 3)), np.zeros((N, N)), np.zeros((N, N, 2))
    g = np.random.default_rng(403)
    cov, r, sh, sf = stones(410, ((0.0095, 0.45, 0.0016), (0.0058, 0.55, 0.0010)), 1.2)       # 1.17 mm per texel
    warm = 0.03 + 0.07 * (r[..., 2] - 0.4)
    tone = 0.50 + 0.16 * (r[..., 0] - 0.5) * 2
    pebble = np.stack([tone * (1 + warm), tone, tone * (1 - warm)], -1)

    # ---- gutter lids: an old one, a mossy one, one cast later (lighter, sharp), one with a broken corner
    for q, (light, worn, green, chip) in enumerate(((0.545, 0.6, 0.25, 0.010), (0.500, 0.9, 1.0, 0.014), (0.640, 0.15, 0.05, 0.005), (0.560, 0.7, 0.35, 0.020))):
        w = (slice(q // 2 * 256, q // 2 * 256 + 256), slice(q % 2 * 512, q % 2 * 512 + 512))
        y, x = np.mgrid[0:256, 0:512]
        f, md, cv = fine[w], mid[w], cov[w]
        X, Y = (x + 0.5) / 512 * 0.6, (y + 0.5) / 256 * 0.28
        e = np.minimum(np.minimum(X, 0.6 - X), np.minimum(Y, 0.28 - Y)) - chip * smooth(1.0, 2.3, md + 0.12 * f) - 0.0009
        if q == 3:                                                                          # the corner that a wheel broke off
            e = np.minimum(e, (X * 0.75 + (0.28 - Y) * 0.66) - 0.052 - 0.006 * md)
        c = np.stack([light * 1.008 * np.ones_like(f), light * np.ones_like(f), light * 0.965 * np.ones_like(f)], -1) * (1 + 0.035 * f + 0.05 * md)[..., None]
        rub = smooth(-0.6, 1.0, md + 1.6 * (worn - 0.5)) * worn
        c = c + (pebble[w] - c) * (cv * rub)[..., None]
        edge = 1 - smooth(0.004, 0.032, e)
        c *= (1 - 0.26 * edge)[..., None]
        moss = np.clip((1 - smooth(0.0, 0.055, e)) * 1.4 * green + 0.5 * md * green - 0.55, 0, 1) * smooth(-0.8, 0.8, f)
        c = c + (np.array([0.20, 0.225, 0.105]) * (1 + 0.2 * f)[..., None] - c) * (0.85 * moss)[..., None]
        hole = np.zeros_like(f)
        for cx in (0.055, 0.545):                                                           # hand holes
            d = np.hypot((X - cx) / 0.016, np.clip(np.abs(Y - 0.14) - 0.026, 0, 1) / 0.016)
            hole = np.maximum(hole, 1 - smooth(0.85, 1.05, d))
            c *= (1 - 0.35 * (1 - smooth(1.0, 1.9, d)))[..., None]
        gone = np.maximum(hole, 1 - smooth(0.0, 0.0022, e))
        c = c * (1 - gone[..., None]) + np.array([0.075, 0.072, 0.062]) * gone[..., None]
        col[w] = c
        h[w] = -0.005 * gone - 0.0012 * edge + 0.0004 * md + 0.0002 * f + sh[w] * cv * rub * 0.8
        face[w] = sf[w] * (cv * rub * 0.6)[..., None]

    # ---- cast iron: a height picture (white = raised), rust and sand in the hollows, bright where shoes and tyres rub
    S = 2

    def cast(cell, draw, paint_=None, coat=0.85, bare=(0.40, 0.385, 0.365)):
        """bare: what stands up and is rubbed: bright on a lid that people walk over, dark rust under the worn paint of a hydrant lid (FR-572)"""
        u0, v0, u1, v1 = LID_CELLS[cell]
        a, b, sz = int((1 - v1) * N), int(u0 * N), int((u1 - u0) * N)
        im = Image.new("L", (sz * S, sz * S), 0)
        draw(ImageDraw.Draw(im), sz * S)
        k = np.asarray(im.resize((sz, sz), Image.BOX), np.float32) / 255
        w = (slice(a, a + sz), slice(b, b + sz))
        f, md = fine[w], mid[w]
        up = smooth(0.3, 0.8, k)
        rub = np.clip(up * (0.65 + 0.22 * md), 0, 1)
        iron = np.array([0.185, 0.170, 0.155]) * (1 + 0.14 * f + 0.10 * md)[..., None]
        iron = iron + (np.array(bare) * (1 + 0.06 * f)[..., None] - iron) * rub[..., None]
        sand = (1 - up) * smooth(-0.2, 1.4, md + 0.3 * f) * 0.6
        iron = iron + (np.array([0.36, 0.325, 0.265]) * (1 + 0.15 * f)[..., None] - iron) * sand[..., None]
        if paint_ is not None:
            keep = smooth(1.0, 0.3, 0.35 * md + 0.2 * f + 1.05 * up) 
            iron = iron + (np.array(paint_) * (1 + 0.05 * f)[..., None] - iron) * (coat * keep)[..., None]
        col[w] = iron
        h[w] = 0.0030 * ndi.gaussian_filter(k, 1.0) + 0.00025 * f + 0.0002 * md

    def text(d, t, cx, cy, size, fill):
        d.text((cx, cy), t, font=ImageFont.truetype(FONT, int(size), index=0), fill=fill, anchor="mm")

    def ring(d, z, r0, r1, n, gap, turn=0.0):
        """n arc blocks between the radii (shares of the half size)"""
        c = z / 2
        for q in range(n):
            a0, a1 = 360 * (q + gap / 2) / n + turn, 360 * (q + 1 - gap / 2) / n + turn
            p = [(c + c * rr * np.cos(np.radians(t)), c + c * rr * np.sin(np.radians(t))) for rr, ts in ((r0, np.linspace(a0, a1, 7)), (r1, np.linspace(a1, a0, 7))) for t in ts]
            d.polygon(p, fill=255)

    def sewer(d, z):
        c = z / 2
        d.ellipse((2, 2, z - 2, z - 2), fill=255)
        d.ellipse((c * 0.055, c * 0.055, z - c * 0.055, z - c * 0.055), fill=0)
        for r0, r1, n, t in ((0.80, 0.915, 24, 0), (0.655, 0.765, 24, 7.5), (0.515, 0.620, 16, 0), (0.375, 0.480, 16, 11.2)):
            ring(d, z, r0, r1, n, 0.22, t)
        d.ellipse((c * 0.68, c * 0.68, c * 1.32, c * 1.32), fill=255)
        d.ellipse((c * 0.71, c * 0.71, c * 1.29, c * 1.29), fill=0)
        text(d, "おすい", c, c * 0.985, z * 0.088, 255)
        for t in (0, 180):                                                                  # key holes
            x, y = c + c * 0.86 * np.cos(np.radians(t)), c + c * 0.86 * np.sin(np.radians(t))
            d.rounded_rectangle((x - z * 0.020, y - z * 0.036, x + z * 0.020, y + z * 0.036), radius=z * 0.015, fill=0, outline=255, width=max(2, z // 200))

    def round_lid(word, size):
        def f(d, z):
            c = z / 2
            d.ellipse((2, 2, z - 2, z - 2), fill=255)
            d.ellipse((z * 0.07, z * 0.07, z * 0.93, z * 0.93), fill=0)
            ring(d, z, 0.66, 0.80, 18, 0.30)
            text(d, word, c, c, z * size, 255)
        return f

    def plate(word, size, rows):
        def f(d, z):
            d.rectangle((2, 2, z - 2, z - 2), fill=255)
            d.rectangle((z * 0.045, z * 0.045, z * 0.955, z * 0.955), fill=0)
            for a in range(rows):
                for b in range(rows):
                    x, y = z * (0.09 + 0.82 * (a + 0.5) / rows), z * (0.09 + 0.82 * (b + 0.5) / rows)
                    if abs(y - z / 2) < z * size * 0.8:
                        continue
                    k = z * 0.27 / rows
                    d.polygon([(x - k, y), (x, y - k), (x + k, y), (x, y + k)], fill=255)
            text(d, word, z / 2, z / 2, z * size, 255)
        return f
    cast("sewer", sewer)
    cast("valve", round_lid("仕切弁", 0.17))
    cast("stop", round_lid("止水栓", 0.19), (0.20, 0.265, 0.36))
    # the paint is off where the lid stands up: dark letters on yellow. In the paint's own brightness (0.37 against 0.38) nobody could read them from 6 m
    cast("hydrant", plate("消火栓", 0.285, 9), (0.63, 0.465, 0.13), 0.82, (0.150, 0.130, 0.112))
    cast("meter", plate("量水器", 0.20, 7), (0.30, 0.33, 0.36))
    save(col, "TownRoad_Lids_Color")
    bump(h, face, 1.2, "TownRoad_Lids", 0.6, 0.9)


def paint():
    """2 m tile. The coat goes first where stones stand up under it, then along fine cracks across the line, last in the hollows. A is flattened: a
    share of x lost means every point with A < x."""
    m = 2.0
    fine, mid, big = tile_band(N, 170, 500, 201, 0.2), tile_band(N, 18, 120, 202, 1.0), tile_band(N, 3, 16, 203, 1.0)
    cov, r, _, _ = stones(210, ((0.0135, 0.45, 0.0016), (0.0092, 0.55, 0.0012), (0.0062, 0.5, 0.0010)))
    hold = 1.0 + 0.10 * fine + 0.16 * mid + 0.10 * big - cov * (0.25 + 1.0 * r[..., 0] ** 2)
    # shrinkage cracks across the line (u), 0.15 to 0.8 m apart, few of them whole; the coat curls and chips beside them
    g = np.random.default_rng(204)
    x = np.arange(N)
    v = 0.0
    crack = np.zeros((N, N))
    while v < m - 0.08:
        v += g.uniform(0.15, 0.80)
        for a in range(2):                                             # two half lines that do not quite meet
            w = ndi.gaussian_filter1d(g.standard_normal(N), 40, mode="wrap") * 60 * g.uniform(0.6, 1.4) + ndi.gaussian_filter1d(g.standard_normal(N), 5, mode="wrap") * 3
            y0 = v / m * N + w + a * g.uniform(-14, 14)
            open_ = np.clip(g.uniform(-0.3, 0.55) + ndi.gaussian_filter1d(g.standard_normal(N), 30, mode="wrap") * 5, 0, 1)
            d = np.abs((np.arange(N)[:, None] - y0[None, :] + N / 2) % N - N / 2)
            crack = np.maximum(crack, np.exp(-(d / 1.3) ** 2) * open_[None, :] + 0.28 * np.exp(-(d / (6 + 5 * open_)[None, :]) ** 2) * open_[None, :])
    hold = ndi.gaussian_filter(hold - 0.8 * crack, 0.6, mode="wrap")
    c = 0.945 * (1 + 0.022 * fine + 0.020 * mid + 0.015 * big) * (1 - 0.35 * np.clip(crack, 0, 1))
    c = c * (1 - 0.10 * cov * r[..., 1])                                # grey rubber on what stands up
    c = np.stack([c, c * 0.995, c * 0.975], -1)
    save(np.dstack([c * 0.90 / c.mean(), rank01(hold)]), "TownRoad_Paint_Color")


def seal():
    """1 m tile, 512 px. Old bitumen on saw cuts, seams and cracks: a skin with sand in it that has crumbled; A = where it still sticks (cut-out)."""
    n, m = 512, 1.0
    fine, mid, big = tile_band(n, 60, 250, 501, 0.2), tile_band(n, 14, 60, 502, 0.8), tile_band(n, 3, 14, 503, 1.0)
    cov, r, _, _ = stones(510, ((0.0075, 0.18, 0.0012), (0.005, 0.25, 0.0010)), m, n)
    c = 0.62 * (1 + 0.12 * fine + 0.14 * mid + 0.10 * big)
    c = c + (1.0 - 0.35 * r[..., 0] - c) * cov * 0.55
    c = np.stack([c, c * 0.99, c * 0.97], -1)
    stick = rank01(mid + 0.8 * big + 0.35 * fine - 0.5 * cov)
    save(np.dstack([c, np.clip((stick - 0.24) * 9 + 0.5, 0, 1)]), "TownRoad_Seal_Color")


def rubble(seed, layers, m, n=N, tilt=0.45, rough=0.0):
    """Broken stone thrown on a heap: every piece is a tilted flat face with worn edges, the highest one shows. layers = (size m, lift m).
    -> height (m), id-random values (4), 0..1 depth between the pieces"""
    H = np.full((n, n), -1.0)
    R = np.zeros((n, n, 4))
    g = np.random.default_rng(seed)
    x = (np.arange(n) + 0.5) * m / n
    X, Y = np.meshgrid(x, x)
    for q, (size, lift) in enumerate(layers):
        i, d1, d2, k = cells(n, m, size, seed + 17 * q + 1)
        cx, cy = (np.arctan2(ndi.mean(np.sin(A * 2 * np.pi / m), i, np.arange(k)), ndi.mean(np.cos(A * 2 * np.pi / m), i, np.arange(k))) * m / (2 * np.pi) for A in (X, Y))
        dx, dy = ((X - cx[i] + m / 2) % m - m / 2), ((Y - cy[i] + m / 2) % m - m / 2)
        a, b = g.normal(0, tilt, (k, 2)), g.normal(0, tilt, (k, 2))              # two faces per piece, the lower of them is the surface: a ridge
        top = g.uniform(0, lift, k)[i]
        f = np.minimum(dx * a[i, 0] + dy * a[i, 1], dx * b[i, 0] + dy * b[i, 1] + size * 0.05)
        e = np.clip((d2 - d1) / (size * 0.34), 0, 1)
        h = top + f - (1 - e) ** 2.2 * size * 0.55
        r = g.random((k, 4))
        R = np.where((h > H)[..., None], r[i], R)
        H = np.maximum(H, h)
    low = ndi.gaussian_filter(H, 0.011 / m * n, mode="wrap") - H
    return H, R, np.clip(low / 0.010 + 0.25, 0, 1)


def ballast():
    """2 m tile: crushed stone 30 to 60 mm between and beside the sleepers, dark at the bottom, brown from the brakes and rails"""
    m = 2.0
    fine, big = tile_band(N, 170, 500, 601, 0.2), tile_band(N, 2, 10, 602, 1.0)
    H, r, deep = rubble(610, ((0.060, 0.012), (0.052, 0.022), (0.046, 0.030), (0.040, 0.034)), m)
    t = 0.40 + 0.17 * (r[..., 0] - 0.5) * 2
    warm = 0.045 + 0.13 * r[..., 1] ** 2 + 0.03 * big
    c = np.stack([t * (1 + warm), t * (1 + 0.15 * warm), t * (1 - warm)], -1) * (1 + 0.07 * fine)[..., None]
    c *= (1 - 0.80 * smooth(0.25, 1.0, deep))[..., None]
    save(c * 0.315 / c.mean(), "TownRoad_Ballast_Color")
    bump(H + 0.0002 * fine, None, m, "TownRoad_Ballast", 0.8, 0.7)


def gravel():
    """2 m tile: grey yard gravel (砂利) 10 to 25 mm on soil"""
    m = 1.5
    fine, mid, big = tile_band(N, 170, 500, 701, 0.2), tile_band(N, 14, 80, 702, 1.0), tile_band(N, 2, 9, 703, 1.0)
    H, r, deep = rubble(710, ((0.026, 0.004), (0.021, 0.008), (0.017, 0.012), (0.014, 0.014)), m, tilt=0.38)
    t = 0.47 + 0.15 * (r[..., 0] - 0.5) * 2
    warm = 0.02 + 0.09 * (r[..., 1] - 0.3)
    c = np.stack([t * (1 + warm), t, t * (1 - warm)], -1) * (1 + 0.05 * fine)[..., None]
    c *= (1 - 0.72 * smooth(0.25, 1.0, deep * 1.25))[..., None]
    bare = smooth(0.55, 1.15, big + 0.7 * mid + 0.15 * fine)                       # where feet have pushed it aside the soil shows
    soil_ = np.array([0.335, 0.295, 0.235]) * (1 + 0.10 * fine + 0.10 * mid)[..., None]
    c = c + (soil_ - c) * (0.85 * bare)[..., None]
    save(c * 0.385 / c.mean(), "TownRoad_Gravel_Color")
    bump(H * (1 - 0.8 * bare) + 0.0003 * fine, None, m, "TownRoad_Gravel", 0.6, 0.8)


def plaza():
    """3.6 m tile: sawn granite setts 0.6 x 0.3 m in running bond, four stones of different colour, joints of sand, a few sunk or chipped. Every sett lies
    a little out of level: under one lamp some shine and their neighbours do not."""
    m, n = 3.6, N
    fine, mid, big = tile_band(n, 170, 500, 801, 0.2), tile_band(n, 14, 90, 802, 1.0), tile_band(n, 3, 16, 803, 1.0)
    speck = tile_band(n, 90, 260, 804, 0.0)
    g = np.random.default_rng(805)
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n * m
    row = (y / 0.3).astype(int) % 12
    xs = x + 0.3 * (row % 2) + 0.0
    colm = (xs / 0.6).astype(int) % 6
    k = row * 6 + colm
    wob = 0.0012 * mid + 0.0004 * fine
    fx, fy = (xs % 0.6), (y % 0.3)
    e = np.minimum(np.minimum(fx, 0.6 - fx), np.minimum(fy, 0.3 - fy)) - 0.0035 + wob
    kind = g.permutation(np.repeat([0, 1, 2, 3], (28, 20, 14, 10)))[k]
    base = np.array([[0.505, 0.499, 0.485], [0.442, 0.438, 0.430], [0.530, 0.504, 0.470], [0.382, 0.381, 0.382]])[kind]
    tone = g.normal(1, 0.045, 72)[k]
    cov, r, _, _ = stones(810, ((0.011, 0.30, 0.0004), (0.0075, 0.35, 0.0004)), m, n)
    c = base * (tone * (1 + 0.05 * fine + 0.045 * mid + 0.05 * big))[..., None]
    c *= (1 + 0.060 * np.clip(speck, -2, 2))[..., None]
    c *= np.where(r[..., 0] > 0.55, 1 + 0.16 * cov, 1 - 0.30 * cov)[..., None]                # feldspar and mica
    dirt = 1 - smooth(0.0, 0.030, e)
    c *= (1 - 0.20 * dirt * (0.7 + 0.3 * mid))[..., None]
    joint = 1 - smooth(-0.0012, 0.0016, e)
    c = c + (np.array([0.225, 0.205, 0.165]) * (1 + 0.2 * fine)[..., None] - c) * joint[..., None]
    lean = g.normal(0, 0.020, (72, 2))
    save(c * 0.44 / c.mean(), "TownRoad_Plaza_Color")
    h = -0.0055 * joint - 0.0018 * (1 - smooth(0.0, 0.009, e)) + 0.00022 * fine + 0.00035 * mid
    bump(h, lean[k] * (1 - joint)[..., None], m, "TownRoad_Plaza", 0.6, 1.0)


MAKE = {"asphalt": asphalt, "concrete": concrete, "slabs": slabs, "blocks": blocks, "lids": lids, "paint": paint, "seal": seal, "ballast": ballast, "gravel": gravel, "plaza": plaza}

def check():
    """The two faults of the critics' round 4 that a picture of the texture shows (FR-570, FR-572): pavers without joints, lids without letters."""
    def lum(name):
        return np.asarray(Image.open(os.path.join(OUT, name + ".png")).convert("RGB"), np.float64) @ (0.299, 0.587, 0.114) / 255
    a, bad = lum("TownRoad_Blocks_Color"), []
    y = np.arange(N) * 2.0 / N % 0.1                                      # across the rows of 0.1 m
    line, middle = a[(y < 0.006) | (y > 0.094)].mean(), a[(y > 0.03) & (y < 0.07)].mean()
    print("[town_road] pavers: line between the rows %.2f of the stone (at most 0.60)" % (line / middle))
    if line > 0.60 * middle:
        bad.append("pavers")
    u0, v0, u1, v1 = LID_CELLS["hydrant"]
    c = lum("TownRoad_Lids_Color")[int((1 - v1) * N):int((1 - v0) * N), int(u0 * N):int(u1 * N)]
    c = c[int(0.36 * len(c)):int(0.64 * len(c)), int(0.10 * len(c)):int(0.90 * len(c))].reshape(-1)          # the word
    lo, hi = np.percentile(c, (12, 75))
    print("[town_road] hydrant lid: letters %.2f, ground %.2f (at least 0.18 apart)" % (lo, hi))
    if hi - lo < 0.18:
        bad.append("hydrant lid")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--check"]:
        sys.exit(check())
    for k in sys.argv[1:] or MAKE:
        MAKE[k]()
