"""door_textures.py - doors that can be looked at from one metre (graphics loop r2, package P3; called by bldg_tex/fittings.py).

Bldg_Door: 2048 x 2048, 4 x 2 cells of 512 x 1024 px = one leaf of about 0.9 x 2.05 m (DOOR_CELLS, row 0 = upper row of the picture).
Bldg_Door_Emission: the same cells, only what shines when the light behind the door is on (frosted glass, slits); the frame is black.
Relief of the whole leaves (steel, shop, timber) is painted with a light from the upper left and is weak; the leaves of houses are geometry (entrances.py) and take
only their surfaces and their glass from here. All lettering is ordinary (shut, staff only); no names, no numbers.
"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from bldg_tex import common as bt

DOOR_CELLS = ["modern", "carved", "slide", "flat", "back", "steel", "shop", "timber"]
W, H = 512, 1024
# The wood and bronze leaves stand in the shade of a porch: drawn in their true tone they were black by day and at dusk (Unity pictures, r2).
LIFT = {"modern": 1.12, "carved": 1.12, "shop": 1.20, "timber": 1.42}


def _n(w, h, cx, cy, seed, octv=3):
    r = np.random.default_rng(seed); out = np.zeros((h, w)); a = 1.0; s = 0
    for o in range(octv):
        g = r.random((max(2, cy * 2 ** o), max(2, cx * 2 ** o)))
        out += a * np.asarray(Image.fromarray((g * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), float) / 255; s += a; a *= 0.5
    return out / s


def _wood(w, h, base, seed, fine=1.0):
    """Printed wood film with an upright grain."""
    x = np.arange(w)[None, :] / w
    wob = _n(w, h, 3, 2, seed) * 0.10
    g = _n(w, h, 60, 2, seed + 1, 2); big = _n(w, h, 5, 2, seed + 2)
    ring = 0.5 + 0.5 * np.sin((x + wob) * 2 * math.pi * 7 + big * 5)
    v = 0.80 + 0.22 * big + fine * (0.16 * (g - 0.5) + 0.10 * (ring - 0.5))
    return np.stack([v * c for c in base], -1)


def _metal(w, h, base, seed, k=0.05):
    v = 1 - k + 2 * k * _n(w, h, 4, 5, seed) + 0.012 * (np.random.default_rng(seed + 1).random((h, w)) - 0.5)
    return np.stack([v * c for c in base], -1)


def _bevel(a, box, depth=5, up=1.16, dn=0.62, sunk=True):
    """Edge light of a sunk (or raised) rectangle, light from the upper left."""
    x0, y0, x1, y1 = [int(v) for v in box]; d = depth
    lo, hi = (dn, up) if sunk else (up, dn)
    a[y0:y0 + d, x0:x1] *= lo; a[y0:y1, x0:x0 + d] *= lo ** 0.6; a[y1 - d:y1, x0:x1] *= hi; a[y0:y1, x1 - d:x1] *= hi ** 0.6


def _frost(w, h, seed, pat="grain"):
    """Patterned obscure glass, 0..1 around 1.0."""
    y, x = np.mgrid[0:h, 0:w]
    if pat == "grain":
        v = 0.9 + 0.2 * _n(w, h, max(4, w // 6), max(4, h // 6), seed, 2)
    elif pat == "reed":       # reeded glass
        v = 0.90 + 0.16 * np.sin(x * 2 * math.pi / 11.0) + 0.04 * _n(w, h, 8, 8, seed)
    else:                     # star pattern of the 1970s
        v = 0.93 + 0.10 * np.sin(x * 2 * math.pi / 19.0) * np.sin(y * 2 * math.pi / 19.0) + 0.08 * np.sin((x + y) * 2 * math.pi / 27.0)
    return v


CABINET_TOP = 0.537 * 1024       # px from the top of the leaf: a shoe cupboard 0.95 m high in a leaf of 2.05 m


def _behind(w, h, seed, things=True, top=0.0):
    """What stands in the hall behind frosted glass, very soft: light from above, the corner of the passage and a shoe cupboard along the wall, wider than
    the glass, with a flat bowl near its end. Nothing upright in the middle: a cupboard with a vase on it read as head and shoulders (R4S-4). 0..1.
    top = where the pane begins on the leaf (px): the cupboard has one height, whatever pane one sees it through."""
    y, x = np.mgrid[0:h, 0:w]; yy, xx = y / h, x / w
    v = 1.10 - 0.62 * yy ** 0.9
    v += 0.35 * np.exp(-((xx - 0.55) ** 2 / 0.12 + (yy - 0.02) ** 2 / 0.03))
    if things:
        im = Image.new("L", (w, h), 255); d = ImageDraw.Draw(im); r = np.random.default_rng(seed)
        s = r.random() < 0.5; t = CABINET_TOP - top; u = H * 0.0244                        # u = 5 cm
        d.rectangle([0, 0, 0.16 * w, h] if s else [0.84 * w, 0, w, h], fill=206)            # the wall beside the passage, a tone darker
        d.rectangle([-w, t, 2 * w, h * 2], fill=112); d.rectangle([-w, t, 2 * w, t + 0.45 * u], fill=88)
        c = (0.86 if s else 0.14) * w; d.ellipse([c - 2.2 * u, t - 1.0 * u, c + 2.2 * u, t + 0.8 * u], fill=126)
        im = im.filter(ImageFilter.GaussianBlur(max(5, w * 0.030)))
        v = v * (np.asarray(im, float) / 255)
    return np.clip(v, 0.05, 1.5)


class Leaf:
    def __init__(self, a, seed):
        self.a, self.seed = a, seed
        self.e = np.zeros_like(a)

    def glass(self, box, tint=(0.60, 0.62, 0.62), lit=(1.0, 0.74, 0.44), pat="grain", power=0.72, things=True, seed=0):
        """Frosted pane: grey by day, glowing (emission cell) when the hall light is on."""
        x0, y0, x1, y1 = [int(v) for v in box]; w, h = x1 - x0, y1 - y0
        fr = _frost(w, h, self.seed + 40 + seed, pat)
        self.a[y0:y1, x0:x1] = (fr * (0.72 + 0.26 * np.linspace(1, 0, h)[:, None]))[..., None] * np.array(tint) * 0.62 * 255
        self.a[y0:y0 + 5, x0:x1] *= 0.55
        glow = _behind(w, h, self.seed + seed, things, y0) * fr * power
        em = np.stack([glow * c for c in lit], -1)
        em = np.where(em > 0.72, 0.72 + 0.24 * (1 - np.exp(-(em - 0.72) / 0.24)), em)
        edge = np.ones((h, w)); k = 7
        for i in range(k):
            f = 0.35 + 0.65 * i / k
            edge[i, :] = np.minimum(edge[i, :], f); edge[h - 1 - i, :] = np.minimum(edge[h - 1 - i, :], f)
            edge[:, i] = np.minimum(edge[:, i], f); edge[:, w - 1 - i] = np.minimum(edge[:, w - 1 - i], f)
        self.e[y0:y1, x0:x1] = em * edge[..., None] * 255

    def bar(self, box, c, shade=True):
        x0, y0, x1, y1 = [int(v) for v in box]
        self.a[y0:y1, x0:x1] = np.array(c, float); self.e[y0:y1, x0:x1] = 0
        if shade:
            if x1 - x0 < y1 - y0:
                self.a[y0:y1, x0:x0 + 2] *= 1.25; self.a[y0:y1, x1 - 2:x1] *= 0.6
            else:
                self.a[y0:y0 + 2, x0:x1] *= 1.25; self.a[y1 - 2:y1, x0:x1] *= 0.6

    def dirt(self, foot=0.35, hand=(0.86, 0.50), k=0.10):
        """Splash dirt at the foot, hands around the handle, dust in the corners."""
        y, x = np.mgrid[0:H, 0:W]; yy, xx = y / H, x / W
        nz = _n(W, H, 18, 10, self.seed + 70)
        f = foot * np.clip((yy - 0.86) / 0.14, 0, 1) ** 1.5 * (0.5 + nz)
        g = k * np.exp(-(((xx - hand[0]) / 0.10) ** 2 + ((yy - hand[1]) / 0.09) ** 2)) * (0.6 + 0.8 * nz)
        c = np.minimum(np.minimum(xx, 1 - xx) * 30, np.minimum(yy, 1 - yy) * 60)
        m = (1 - f) * (1 - g) * (0.72 + 0.28 * np.clip(c, 0, 1))
        self.a *= m[..., None]
        self.a += (f * 26)[..., None] * np.array([0.9, 0.8, 0.66])


# ----------------------------------------------------------------------------------------------- skins and glass (asset quality F8)
# The leaves of houses are geometry now (entrances.py): boards, mouldings, glass set back behind its beads, bars, handles. Their cells hold only surfaces, two in
# each (256 x 1024 px = 0.45 x 1.8 m, 570 px per metre), laid on by position: "modern" = oak | walnut print, "carved" = cast bronze | charcoal print,
# "slide" = reeded | figured glass, "back" = fine frosted | wired glass, "flat" = one whole leaf of light enamel that the material tints.
HW = W // 2


def _aged(a, seed, bleach=0.0, chalk=0.0, foot=0.4):
    """What thirty years do to a leaf: the lower third fades (or turns chalky), splashes on the last 200 mm, dust in fine runs. v is the height on the leaf."""
    h, w = a.shape[:2]; y = np.linspace(0, 1, h)[:, None]; nz = _n(w, h, 6, 9, seed + 5); st = _n(w, 4, 40, 1, seed + 6)[:1]
    low = np.clip((y - 0.55) / 0.35, 0, 1) * (0.55 + 0.9 * nz)
    g = a.mean(-1, keepdims=True); k = (bleach * low)[..., None]
    a = a * (1 - k) + (0.35 * a + 0.65 * (g * 0.55 + 74) * np.array([1.05, 1.0, 0.93])) * k
    k = (chalk * low * (0.5 + st))[..., None]; a = a * (1 - k) + np.array([150, 146, 138.0]) * k
    f = foot * np.clip((y - 0.885) / 0.115, 0, 1) ** 1.4 * (0.35 + 1.1 * nz); a = a * (1 - 0.55 * f[..., None]) + np.array([112, 100, 82.0]) * 0.55 * f[..., None]
    return a * (0.97 + 0.05 * st)[..., None]


def _pair(left, right):
    L = Leaf(np.zeros((H, W, 3)), 0); L.a[:, :HW] = left; L.a[:, HW:] = right; return L


def _print(base, seed, contrast=1.0, pores=0.5):
    """Printed wood film: long cathedral figure, fine upright pores, no plank joints (the boards of the leaf bring them)."""
    w, h = HW, H; x = np.arange(w)[None, :] / w; y = np.arange(h)[:, None] / h
    wob = _n(w, h, 3, 3, seed) - 0.5; c = 0.35 + 0.3 * np.random.default_rng(seed).random(); d = (x - c) * 1.5 + wob * 0.22
    rings = np.sin(2 * math.pi * (np.sqrt((d * 3.2) ** 2 + 0.05) * 3.4 + 2.2 * (y - 0.35) ** 2 * np.exp(-(d * 2.4) ** 2) * 3.0 + wob * 0.8))
    fine = _n(w, h, 120, 5, seed + 1, 2); big = _n(w, h, 4, 2, seed + 2); r = np.random.default_rng(seed + 3)
    po = np.asarray(Image.fromarray((r.random((h // 18, w)) * 255).astype(np.uint8)).resize((w, h), Image.BILINEAR), float) / 255
    v = 0.88 + 0.16 * (big - 0.5) + contrast * (0.075 * rings + 0.17 * (fine - 0.5)) - pores * 0.22 * np.clip((po - 0.80) * 5, 0, 1)
    tint = np.stack([v, v ** 1.12, v ** 1.25], -1)
    return tint * np.array(base, float)


def _modern():
    """Printed wood of doors since 1995: oak | walnut."""
    return _pair(_aged(_print((168, 122, 80), 11), 11, bleach=0.45), _aged(_print((100, 77, 59), 14, 0.9), 14, bleach=0.35))


def _carved():
    """Cast aluminium in bronze (1975 to 1995), chalky from the foot | charcoal print."""
    w, h = HW, H; ham = _n(w, h, 74, 300, 21, 2); y, x = np.mgrid[0:h, 0:w]; lin = np.asarray(Image.fromarray((np.random.default_rng(22).random((h, w // 2)) * 255).astype(np.uint8)).resize((w, h), Image.BILINEAR), float) / 255
    v = 0.86 + 0.09 * (ham - 0.5) + 0.06 * (lin - 0.5) + 0.10 * (_n(w, h, 3, 4, 23) - 0.5); gx = np.gradient(ham, axis=1) - np.gradient(ham, axis=0); v += np.clip(gx * 0.42, -0.045, 0.045)
    bronze = np.stack([v * c for c in (122, 97, 73)], -1)
    return _pair(_aged(bronze, 21, chalk=0.55, foot=0.5), _aged(_print((70, 66, 64), 17, 0.8, 0.8), 17, bleach=0.30))


def _facets(w, h, cell, seed):
    """Figured glass of the 1960s and 70s: small facets, each with its own tilt (nearest of scattered points), with bright ridges between them."""
    r = np.random.default_rng(seed); nx, ny = max(2, w // cell), max(2, h // cell); y, x = np.mgrid[0:h, 0:w].astype(float); best = np.full((h, w), 1e9); sec = best.copy(); val = np.zeros((h, w)); sx, sy = w / nx, h / ny
    px = (np.arange(nx)[None, :] + 0.15 + 0.7 * r.random((ny, nx))) * sx; py = (np.arange(ny)[:, None] + 0.15 + 0.7 * r.random((ny, nx))) * sy; tx, ty = r.uniform(-1, 1, (ny, nx)), r.uniform(-1, 1, (ny, nx))
    gx, gy = (x // sx).astype(int), (y // sy).astype(int)
    for j in (-1, 0, 1):
        for i in (-1, 0, 1):
            a, b = (gx + i) % nx, np.clip(gy + j, 0, ny - 1); dx = x - px[b, a] - ((gx + i) // nx) * w; dy = y - py[b, a]; d = np.hypot(dx, dy); v = (tx[b, a] * dx + ty[b, a] * dy) / cell
            m = d < best; sec = np.where(m, best, np.minimum(sec, d)); val = np.where(m, v, val); best = np.where(m, d, best)
    ridge = np.clip(1 - (sec - best) / 2.2, 0, 1); return 0.94 + 0.42 * val + 0.22 * ridge


def _sheet(pat, seed):
    """(day, light) of one half cell of obscure glass over the whole height of a leaf; behind it the hall: lamp near the top, a shoe cupboard 0.95 m high, the floor."""
    w, h = HW, H; y, x = np.mgrid[0:h, 0:w]; soft = _n(w, h, 3, 5, seed)
    if pat == "reed":
        t = (x % 12.8) / 12.8; fr = 0.80 + 0.42 * np.sin(t * math.pi) ** 0.8 - 0.20 * (t > 0.86) + 0.05 * (_n(w, h, 6, 40, seed + 1) - 0.5)
    elif pat == "figured":
        fr = _facets(w, h, 19, seed + 2)
    else:
        fr = 0.90 + 0.20 * _n(w, h, 90, 360, seed + 3, 2)
        if pat == "wire":
            s = 27; q = np.minimum(np.abs((x + y) % s - s / 2), np.abs((x - y) % s - s / 2)); fr = np.where(q < 0.8, 0.50, fr)
    v = y / h; top = 0.537; hall = 0.92 - 0.42 * v; cup = 1 / (1 + np.exp(-(v - top) * 90)); hall *= 1 - 0.40 * cup; hall *= 0.90 + 0.20 * soft
    day = fr * (0.42 + 0.30 * hall) * (0.90 + 0.2 * (1 - v)); a = np.stack([day * c for c in (132, 138, 136)], -1)
    glow = (1.12 - 0.62 * v ** 0.9 + 0.34 * np.exp(-((v - 0.03) / 0.14) ** 2)) * (1 - 0.52 * cup) * (0.85 + 0.3 * soft) * fr * 0.72
    em = np.stack([glow * c for c in (1.0, 0.76, 0.47)], -1); em = np.where(em > 0.72, 0.72 + 0.24 * (1 - np.exp(-(em - 0.72) / 0.24)), em)
    f = np.clip((v - 0.93) / 0.07, 0, 1)[..., None] * (0.4 + 0.8 * _n(w, h, 14, 60, seed + 4)[..., None]); a = a * (1 - 0.35 * f) + np.array([116, 106, 90.0]) * 0.35 * f      # splashes
    return a, em * 255


def _glass_pair(p, q, seed):
    (a, e), (b, g) = _sheet(p, seed), _sheet(q, seed + 7); L = _pair(a, b); L.e = np.concatenate([e, g], 1); return L


def _slide():
    return _glass_pair("reed", "figured", 31)


def _back():
    return _glass_pair("frost", "wire", 51)


def _flat():
    """Steel door of flats, one whole leaf: light enamel (tinted by the material) with roller marks, hand grease round the lock, a few chips, blisters of rust at the foot and
    under the letter slot. Slot, eye, plate and lock are geometry."""
    a = np.stack([(0.955 + 0.05 * _n(W, H, 3, 5, 41) + 0.022 * (_n(W, H, 90, 200, 42, 2) - 0.5)) * c for c in (222, 221, 216)], -1); y, x = np.mgrid[0:H, 0:W]; yy, xx = y / H, x / W; r = np.random.default_rng(43)
    im = Image.new("L", (2 * W, 2 * H), 0); d = ImageDraw.Draw(im); br = Image.new("L", (2 * W, 2 * H), 0); e = ImageDraw.Draw(br)
    for k in range(70):                                             # chips and blisters: core and brown edge
        if k < 46: cx, cy, s = r.random() * 2 * W, 2 * H * (1 - 0.055 * r.random() ** 1.8), r.uniform(2, 9)
        elif k < 58: cx, cy, s = 2 * W * r.uniform(0.33, 0.67), 2 * H * r.uniform(0.512, 0.530), r.uniform(1.5, 4)
        else: cx, cy, s = r.random() * 2 * W, 2 * H * r.uniform(0.3, 0.95), r.uniform(1, 3)
        q = [(cx + s * r.uniform(0.6, 1.3) * math.cos(t), cy + s * r.uniform(0.5, 1.1) * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 9)[:-1]]; d.polygon(q, fill=255); e.polygon([(cx + (u - cx) * 1.9, cy + (v - cy) * 1.9 + s) for u, v in q], fill=170)
    core = np.asarray(im.resize((W, H), Image.LANCZOS), float)[..., None] / 255; halo = np.asarray(br.resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(3)), float)[..., None] / 255
    a = a * (1 - 0.55 * halo) + np.array([150, 104, 70.0]) * 0.55 * halo; a = a * (1 - core) + np.array([84, 52, 36.0]) * core
    L = Leaf(a, 41); L.dirt(foot=0.30, hand=(0.90, 0.51), k=0.14); return L


def _steel():
    """Service door: grey paint, stiffening seam, a small notice, rust along the lower edge and the hinges."""
    L = Leaf(_metal(W, H, (124, 128, 130), 61, 0.05), 61)
    _bevel(L.a, (0.03 * W, 0.015 * H, 0.97 * W, 0.985 * H), 3, sunk=False)
    im = Image.fromarray(np.clip(L.a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    d.rectangle([W * 0.26, H * 0.24, W * 0.74, H * 0.315], fill=(206, 204, 194), outline=(150, 40, 36), width=4)
    f = bt._fit_font(bt.SANS_B, "関係者以外立入禁止", W * 0.43, H * 0.032); d.text((W * 0.5, H * 0.2775), "関係者以外立入禁止", font=f, fill=(150, 34, 32), anchor="mm")
    d.rectangle([W * 0.06, H * 0.88, W * 0.94, H * 0.975], fill=(150, 150, 146), outline=(92, 92, 90), width=2)
    L.a = np.asarray(im, float).copy()
    y = np.arange(H)[:, None] / H; x = np.arange(W)[None, :] / W; r = _n(W, H, 40, 40, 62)
    st = np.clip((_n(W, 8, 40, 1, 63)[:1] - 0.55) * 4, 0, 1)
    m = np.clip((r - 0.80 + 0.36 * np.clip((y - 0.84) / 0.16, 0, 1) ** 1.6) * 6, 0, 1) + 0.5 * st * np.clip((0.09 - x) * 14, 0, 1) * np.clip((y - 0.15) * 3, 0, 1)
    m = np.clip(m, 0, 1)[..., None]
    L.a = L.a * (1 - 0.8 * m) + np.array([98, 58, 36.0]) * (0.8 + 0.4 * r[..., None]) * 0.8 * m
    L.dirt(foot=0.35, hand=(0.88, 0.50), k=0.18); return L


def _shop():
    """Glass door of a closed shop: slim frame, a curtain drawn behind the glass, hours and the word for closed on a card."""
    L = Leaf(_metal(W, H, (92, 94, 94), 71, 0.03), 71)
    x0, x1, y0, y1 = 0.085 * W, 0.915 * W, 0.04 * H, 0.90 * H
    import shop_textures as st
    w, h = int(x1 - x0), int(y1 - y0)
    c = np.asarray(st._curt(w, h).resize((w, h)), float) * 0.36 * np.linspace(0.75, 1.0, h)[:, None, None] * np.array([0.92, 0.98, 1.02])
    gap = int(w * 0.16); c[:, w - gap:] = np.linspace(26, 14, h)[:, None, None] * np.array([0.9, 1.0, 1.1])
    L.a[int(y0):int(y0) + h, int(x0):int(x0) + w] = c
    L.a[int(y0):int(y0) + 6, int(x0):int(x0) + w] *= 0.5
    im = Image.fromarray(np.clip(L.a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    d.rectangle([W * 0.30, H * 0.30, W * 0.70, H * 0.385], fill=(196, 190, 170)); f = bt._fit_font(bt.SERIF_B, "準備中", W * 0.32, H * 0.060); d.text((W * 0.5, H * 0.3425), "準備中", font=f, fill=(130, 34, 30), anchor="mm")
    d.line([W * 0.33, H * 0.30, W * 0.5, H * 0.262], fill=(150, 146, 132), width=2); d.line([W * 0.67, H * 0.30, W * 0.5, H * 0.262], fill=(150, 146, 132), width=2)
    for i, t in enumerate(("営業時間", "午前十時〜午後七時", "定休日 水曜日")):
        f = bt._fit_font(bt.SANS_B, t, W * 0.42, H * 0.020); d.text((W * 0.5, H * (0.64 + 0.030 * i)), t, font=f, fill=(166, 166, 158), anchor="mm")
    L.a = np.asarray(im, float).copy()
    L.dirt(foot=0.35, k=0.14); return L


def _timber():
    """Sliding shop door of a wooden house: dark timber frame, clear lower and frosted upper panes, one leaf."""
    L = Leaf(_wood(W, H, (74, 53, 38), 81) * 0.95, 81)
    L.glass((0.10 * W, 0.05 * H, 0.90 * W, 0.72 * H), pat="grain", power=0.52, things=True)
    for k in range(1, 4):
        xx = (0.10 + 0.80 * k / 4) * W; L.bar((xx - 6, 0.05 * H, xx + 6, 0.72 * H), (66, 46, 33))
    for yy in (0.17, 0.40, 0.56):
        L.bar((0.10 * W, yy * H - 7, 0.90 * W, yy * H + 7), (66, 46, 33))
    _bevel(L.a, (0.10 * W, 0.76 * H, 0.90 * W, 0.94 * H), 6)
    d = Image.new("L", (W, H), 0); q = ImageDraw.Draw(d); q.ellipse([0.03 * W, 0.49 * H, 0.075 * W, 0.535 * H], fill=255); L.a[np.asarray(d) > 128] = (26, 22, 20)
    L.dirt(foot=0.5, hand=(0.06, 0.51), k=0.25); return L


def tex_doors():
    col = np.zeros((2 * H, 4 * W, 3)); em = np.zeros_like(col)
    for i, name in enumerate(DOOR_CELLS):
        L = globals()["_" + name]()
        y, x = (i // 4) * H, (i % 4) * W
        col[y:y + H, x:x + W] = L.a * LIFT.get(name, 1.0); em[y:y + H, x:x + W] = L.e
    d = os.path.join(bt.TEX, "Bldg_Door"); os.makedirs(d, exist_ok=True)
    Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)).save(os.path.join(d, "Bldg_Door_Color.png"), optimize=True)
    # the glass is soft: half size is enough (FR-254)
    Image.fromarray(np.clip(em, 0, 255).astype(np.uint8)).resize((2 * W, H), Image.LANCZOS).save(os.path.join(d, "Bldg_Door_Emission.png"), optimize=True)


def tex_porch_tile():
    """Porch tile, 4 x 4 tiles, light grey (the colour comes from the material): 300 mm tiles, or 150 / 100 mm ones with the same picture laid closer. Each tile has its own
    tone, a burnt edge and fine specks; the joints are cement, darker and a little deeper, with moss and dirt in some."""
    n = 512; r = np.random.default_rng(4711); y, x = np.mgrid[0:n, 0:n]; c = n // 4; tone = 0.83 + 0.15 * r.random((4, 4)); hue = r.uniform(-1, 1, (4, 4))[y // c, x // c]
    a = tone[y // c, x // c] * (0.95 + 0.10 * _n(n, n, 32, 32, 7)); fx, fy = x % c, y % c; e = np.minimum(np.minimum(fx, c - 1 - fx), np.minimum(fy, c - 1 - fy)) + 0.8 * (_n(n, n, 64, 64, 8) - 0.5)
    a *= 0.86 + 0.14 * np.clip((e - 2) / 9, 0, 1); sp = r.random((n, n)); a *= np.where(sp > 0.985, 0.80, np.where(sp < 0.010, 1.10, 1.0)); a *= np.where((e > 2) & (e < 4) & ((fx < c / 2) | (fy < c / 2)), 1.10, 1.0)      # light on two edges
    j = 0.50 + 0.22 * _n(n, n, 40, 40, 9); a = np.where(e < 1.9, j, a); a *= 0.90 + 0.18 * _n(n, n, 5, 5, 12)
    rgb = np.stack([a * (1 + 0.012 * hue), a, a * (1 - 0.020 * hue)], -1); m = (e < 1.9) & (_n(n, n, 7, 7, 13) > 0.62); rgb[m] *= np.array([0.82, 0.90, 0.72])
    d = os.path.join(bt.TEX, "Bldg_PorchTile"); os.makedirs(d, exist_ok=True)
    Image.fromarray(np.clip(rgb * 255, 0, 255).astype(np.uint8)).save(os.path.join(d, "Bldg_PorchTile_Color.png"), optimize=True)
