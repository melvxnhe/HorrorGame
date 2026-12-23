"""door_textures.py - doors that can be looked at from one metre (graphics loop r2, package P3; called by buildings_textures.tex_doors).

Bldg_Door: 2048 x 2048, 4 x 2 cells of 512 x 1024 px = one leaf of about 0.9 x 2.05 m (DOOR_CELLS, row 0 = upper row of the picture).
Bldg_Door_Emission: the same cells, only what shines when the light behind the door is on (frosted glass, slits); the frame is black.
Relief (frames, grooves, panels) is painted with a light from the upper left and is weak: the real relief (handle, rails, flap) is geometry
(buildings.door_leaf). All lettering is ordinary (shut, staff only); no names, no numbers.
"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import buildings_textures as bt

DOOR_CELLS = ["modern", "carved", "slide", "flat", "back", "steel", "shop", "timber"]
W, H = 512, 1024
# The wood and bronze leaves stand in the shade of a porch: drawn in their true tone they were black by day and at dusk (Unity pictures, r2).
LIFT = {"modern": 1.42, "carved": 1.25, "slide": 1.42, "shop": 1.20, "timber": 1.42}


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


def _modern():
    """2010s: dark wood film with grooves, a slit of glass on the hinge side."""
    L = Leaf(_wood(W, H, (92, 66, 47), 11) * 1.0, 11)
    for gx in (0.36, 0.52, 0.68, 0.84):
        x = int(gx * W); L.a[8:H - 8, x:x + 3] *= 0.45; L.a[8:H - 8, x + 3:x + 5] *= 1.18
    L.bar((0.135 * W, 0.045 * H, 0.27 * W, 0.955 * H), (58, 54, 50)); L.glass((0.155 * W, 0.055 * H, 0.25 * W, 0.945 * H), power=0.85, things=False)
    for yk in (0.40, 0.60):                                        # two keyholes
        d = Image.new("L", (W, H), 0); q = ImageDraw.Draw(d); q.ellipse([0.895 * W - 12, yk * H - 12, 0.895 * W + 12, yk * H + 12], fill=255); m = np.asarray(d) > 128
        L.a[m] = (142, 140, 134); q.rectangle([0.895 * W - 1, yk * H - 6, 0.895 * W + 1, yk * H + 6], fill=60); L.a[np.asarray(d) == 60] = (30, 30, 30)
    L.dirt(); return L


def _carved():
    """1980s aluminium door: bronze, pressed panels, a tall frosted pane with an arched head and thin bars."""
    L = Leaf(_metal(W, H, (104, 82, 62), 21), 21)
    _bevel(L.a, (0.05 * W, 0.03 * H, 0.95 * W, 0.97 * H), 4, sunk=False)
    x0, x1 = 0.30 * W, 0.70 * W
    L.bar((x0 - 14, 0.075 * H, x1 + 14, 0.70 * H), (70, 54, 40)); L.glass((x0, 0.09 * H, x1, 0.69 * H), pat="star", power=0.72)
    y, x = np.mgrid[0:H, 0:W]                                       # arched head
    arch = (y >= 0.09 * H - 1) & (y < 0.09 * H + 0.5 * (x1 - x0) * 0.62) & (((x - (x0 + x1) / 2) / ((x1 - x0) / 2)) ** 2 + ((y - (0.09 * H + 0.31 * (x1 - x0))) / (0.31 * (x1 - x0))) ** 2 > 1) & (x >= x0) & (x < x1)
    L.a[arch] = np.array([74, 57, 42]); L.e[arch] = 0
    for k in range(1, 4):
        xx = x0 + (x1 - x0) * k / 4; L.bar((xx - 3, 0.12 * H, xx + 3, 0.69 * H), (62, 48, 36))
    for yy in (0.27, 0.50):
        L.bar((x0, yy * H - 3, x1, yy * H + 3), (62, 48, 36))
    for bx in ((0.08, 0.10, 0.23, 0.46), (0.77, 0.10, 0.92, 0.42), (0.08, 0.52, 0.23, 0.92), (0.77, 0.60, 0.92, 0.92), (0.29, 0.75, 0.71, 0.92)):
        q = (bx[0] * W, bx[1] * H, bx[2] * W, bx[3] * H); _bevel(L.a, q, 5); _bevel(L.a, (q[0] + 13, q[1] + 13, q[2] - 13, q[3] - 13), 4, sunk=False)
    L.dirt(foot=0.45); return L


def _slide():
    """Sliding entrance door of an older house (hikido): bronze aluminium, frosted panes behind upright bars, low panel. One leaf."""
    L = Leaf(_metal(W, H, (78, 62, 48), 31), 31)
    L.glass((0.09 * W, 0.045 * H, 0.91 * W, 0.80 * H), pat="grain", power=0.70)
    for k in range(1, 8):
        xx = (0.09 + 0.82 * k / 8) * W; L.bar((xx - 5, 0.045 * H, xx + 5, 0.80 * H), (84, 66, 50))
    for yy in (0.30, 0.56):
        L.bar((0.09 * W, yy * H - 6, 0.91 * W, yy * H + 6), (84, 66, 50))
    _bevel(L.a, (0.09 * W, 0.83 * H, 0.91 * W, 0.96 * H), 5)
    for k in range(1, 12):
        xx = int((0.09 + 0.82 * k / 12) * W); L.a[int(0.835 * H):int(0.955 * H), xx:xx + 2] *= 0.6
    d = Image.new("L", (W, H), 0); q = ImageDraw.Draw(d); q.rounded_rectangle([0.025 * W, 0.47 * H, 0.068 * W, 0.56 * H], 8, fill=255); L.a[np.asarray(d) > 128] = (36, 30, 26)
    L.dirt(foot=0.5, hand=(0.06, 0.51), k=0.2); return L


def _flat():
    """Apartment steel door: pale green enamel, seam frame, spy hole, letter slot with flap, dents and rust at the foot."""
    L = Leaf(_metal(W, H, (146, 154, 142), 41, 0.035), 41)
    _bevel(L.a, (0.03 * W, 0.015 * H, 0.97 * W, 0.985 * H), 3, sunk=False)
    im = Image.fromarray(np.clip(L.a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    d.ellipse([W * 0.5 - 9, H * 0.265 - 9, W * 0.5 + 9, H * 0.265 + 9], fill=(150, 148, 140)); d.ellipse([W * 0.5 - 4, H * 0.265 - 4, W * 0.5 + 4, H * 0.265 + 4], fill=(18, 18, 20))
    d.rectangle([W * 0.30, H * 0.575, W * 0.70, H * 0.625], fill=(164, 164, 158), outline=(84, 86, 80), width=3); d.line([W * 0.31, H * 0.602, W * 0.69, H * 0.602], fill=(96, 98, 92), width=3)
    d.rectangle([W * 0.855, H * 0.455, W * 0.935, H * 0.555], fill=(170, 168, 160), outline=(92, 92, 88), width=2); d.ellipse([W * 0.878, H * 0.475, W * 0.912, H * 0.492], fill=(60, 58, 54))
    d.rectangle([W * 0.36, H * 0.13, W * 0.64, H * 0.165], fill=(186, 184, 172), outline=(120, 120, 112), width=2)                       # blank plate
    L.a = np.asarray(im, float).copy()
    r = _n(W, H, 40, 30, 42); y = np.arange(H)[:, None] / H
    m = np.clip((r - 0.60 + 0.42 * np.clip((y - 0.90) / 0.10, 0, 1) ** 2) * 6, 0, 1) * np.clip((y - 0.86) * 12, 0, 1)
    L.a = L.a * (1 - 0.75 * m[..., None]) + np.array([108, 64, 38.0]) * 0.75 * m[..., None]
    L.dirt(foot=0.35, hand=(0.90, 0.50), k=0.16); return L


def _back():
    """Kitchen door: white aluminium, louvre glass above, a ribbed panel below."""
    L = Leaf(_metal(W, H, (176, 175, 168), 51, 0.03), 51)
    x0, x1, y0, y1 = 0.15 * W, 0.85 * W, 0.07 * H, 0.56 * H
    L.bar((x0 - 10, y0 - 10, x1 + 10, y1 + 10), (128, 128, 122)); L.glass((x0, y0, x1, y1), pat="grain", power=0.66, lit=(1.0, 0.84, 0.60), things=True)
    n = 11
    for k in range(1, n):
        yy = y0 + (y1 - y0) * k / n; L.a[int(yy) - 3:int(yy) + 4, int(x0):int(x1)] *= np.array([0.45, 0.45, 0.45]); L.e[int(yy) - 3:int(yy) + 4, int(x0):int(x1)] *= 0.40; L.a[int(yy) + 4:int(yy) + 8, int(x0):int(x1)] *= 1.2
    _bevel(L.a, (0.13 * W, 0.62 * H, 0.87 * W, 0.94 * H), 5)
    for k in range(1, 14):
        xx = int((0.13 + 0.74 * k / 14) * W); L.a[int(0.628 * H):int(0.932 * H), xx:xx + 2] *= 0.72
    L.dirt(foot=0.55, k=0.22); return L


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
    """Porch tile, 4 x 4 tiles of 300 mm on 1.2 m, light grey (the colour comes from the material): slip ribs, small shade differences, dirt in the joints."""
    n = 512; r = np.random.default_rng(4711); y, x = np.mgrid[0:n, 0:n]; c = n // 4
    a = np.zeros((n, n))
    tone = 0.80 + 0.13 * r.random((4, 4))
    a[:] = tone[y // c, x // c] * (0.93 + 0.14 * _n(n, n, 32, 32, 7))
    fx, fy = x % c, y % c
    a *= np.where((fx > 14) & (fx < c - 14) & (fy > 14) & (fy < c - 14) & ((fx + 0) % 14 < 3), 0.90, 1.0)      # ribs
    e = np.minimum(np.minimum(fx, c - 1 - fx), np.minimum(fy, c - 1 - fy))
    a = np.where(e < 3, 0.40 + 0.16 * _n(n, n, 40, 40, 9), a * np.where(e < 6, 0.90, 1.0))
    a *= 0.86 + 0.20 * _n(n, n, 5, 5, 12)
    d = os.path.join(bt.TEX, "Bldg_PorchTile"); os.makedirs(d, exist_ok=True)
    Image.fromarray(np.clip(np.stack([a * 255, a * 252, a * 246], -1), 0, 255).astype(np.uint8)).save(os.path.join(d, "Bldg_PorchTile_Color.png"), optimize=True)
