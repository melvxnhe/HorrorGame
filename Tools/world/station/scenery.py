#!/usr/bin/env python3
"""scenery.py - window scenery strips for the train ride cruise scene (Design/Train/CONTRACT.md, "Helper 2").

    python3 -I Tools/world/station/scenery.py [--out Assets/Iwatsuki/Station/Scenery] [--preview DIR] [--only near_l,mid]

Writes long horizontally tileable PNG strips of a Saitama suburb seen from a Tobu Urban Park Line train, in an evening (dusk,
18:40 in August, a few lit windows) and a night version, plus scenery.json (the geometry CarriageBuilder needs to put each
strip on a quad: metres per tile, height in metres, bottom y, ground row, markers).

Layers (all tile seamlessly left-right; u runs along the track):
    far         4096 x 512  opaque   sky gradient + distant skyline (low-rise, a few towers, pylons, tree lines)   320 m per tile
    mid     3 x 4096 x 512  alpha    houses with tiled roofs, apartment blocks, warehouses, trees, bamboo, poles   204.8 m per tile, loop 614.4 m
    near_l  6 x 4096 x 512  alpha    trackside on the double-track side: railway fence, poles + wires, one signal  128 m per tile, loop 768 m
    near_r  6 x 4096 x 512  alpha    trackside on the other side: fence, block walls, poles, one level crossing    128 m per tile, loop 768 m
    ground  1024 x 512  opaque   4 bands seen from above: near/far for each side (ballast, the other track's   32 m per tile
                                 sleepers, cable trough, weeds; fields and lanes further out)

mid and near are one long layout each, cut into tiles (Painter draws the window of one tile; the last tile meets the first): the ride to the
next station is 2.4 km, and with one 128 m tile the same level crossing came back every 6 seconds (finding 06-3). The layout has zones
(houses, fields, a grove, yards), the crossing is closed (arms down, a car waits) and its tile exists twice, once per lamp of the flash.

Deterministic: fixed seeds (random.Random), no timestamps; the same Pillow version gives the same bytes.
Own drawing only: every shape is drawn here; no photos, no downloaded art, no logos or business names (W5a).
Drawn at 2x and reduced with a Lanczos filter in premultiplied alpha; transparent pixels get the colour of their nearest
opaque neighbours (no dark fringes under bilinear filtering and alpha test).
The colours are painted "as lit" (the strips are emissive in Unity, CarriageBuilder), dim like the town's dusk sky.
"""
import argparse
import json
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
DEFAULT_OUT = os.path.join(ROOT, "Assets", "Iwatsuki", "Station", "Scenery")

SS = 2              # supersampling factor
GROUND_Y = -0.20    # world y of the ground / ballast top beside the line (rail top = 0, RailLayout.RailTopY)

# Layer geometry (CarriageBuilder reads these from scenery.json; change them here only). tiles = pictures of w px that make up the loop.
LAYERS = {
    "far":    dict(w=4096, h=512, tile=320.0, height=40.0, y0=-8.0, alpha=False),
    "mid":    dict(w=4096, h=512, tile=204.8, height=25.6, y0=-1.0, alpha=True, tiles=3),
    "near_l": dict(w=4096, h=512, tile=128.0, height=16.0, y0=-0.5, alpha=True, tiles=6),
    "near_r": dict(w=4096, h=512, tile=128.0, height=16.0, y0=-0.5, alpha=True, tiles=6),
}
CROSSING_X = 320.0       # near_r: the level crossing, middle of tile 2
SIGNAL_X = 576.0         # near_l: the block signal, middle of tile 4
MARGIN = 128             # px drawn beyond a tile and cut off: glow blur and colour dilation meet across the cut
# zones along the loops: (to metre, kind); the kinds are weights in build_near / build_mid
NEAR_ZONES = {"l": ((150, "houses"), (250, "grove"), (380, "fields"), (520, "houses"), (650, "yards"), (768, "fields")),
              "r": ((110, "houses"), (230, "fields"), (420, "houses"), (540, "yards"), (660, "grove"), (768, "houses"))}
MID_ZONES = ((170, "houses"), (265, "blocks"), (355, "fields"), (450, "yards"), (614.4, "houses"))
GROUND = dict(w=1024, h=512, tile=32.0)
# ground bands: (first row, rows, z from, z to) for the rows of the ground texture (row 0 = top = v 1)
GROUND_BANDS = {"near_l": (0, 128, 1.6, 12.0), "far_l": (128, 128, 12.0, 80.0),
                "near_r": (256, 128, 1.6, 12.0), "far_r": (384, 128, 12.0, 80.0)}
OTHER_TRACK_Z = 3.8      # the other track of the double line, on the +z (L) side (track centres 3.8 m apart)
GAUGE_HALF = 0.5335      # 1067 mm gauge

EVENING, NIGHT = "evening", "night"


# ----------------------------------------------------------------------------------------------------- colour helpers

def clamp8(v):
    return int(max(0, min(255, round(v))))


def mix(a, b, t):
    return tuple(clamp8(a[i] + (b[i] - a[i]) * t) for i in range(3))


def shade(rgb, tod, k=1.0):
    """Daylight colour -> colour as lit at the time of day (the strips are emissive, so the lighting is painted in)."""
    if tod == EVENING:
        m = (0.50, 0.44, 0.48)       # dusk: dim, a little mauve (sun 2-3 deg below the horizon, sky light only)
    else:
        m = (0.075, 0.085, 0.12)     # night: very dark, blue
    return tuple(clamp8(rgb[i] * m[i] * k) for i in range(3))


def jitter(rgb, rng, amt=10):
    return tuple(clamp8(c + rng.uniform(-amt, amt)) for c in rgb)


def rgba(rgb, a=255):
    return (rgb[0], rgb[1], rgb[2], a)


LIT_WARM = [(255, 214, 150), (250, 200, 130), (255, 226, 170)]
LIT_COOL = [(225, 238, 255), (210, 228, 250)]


def lit_colour(rng, tod):
    c = rng.choice(LIT_WARM) if rng.random() < 0.62 else rng.choice(LIT_COOL)
    k = 0.78 if tod == EVENING else 0.92
    return tuple(clamp8(x * k) for x in c)


# ----------------------------------------------------------------------------------------------------- the painter

class Painter:
    """Draws in metres onto one tile: x = metres along the loop (wraps), h = metres above the ground line. A loop longer than one tile
    (tiles > 1) is drawn once per tile with the same random numbers; the painter keeps what falls into the window of tile `tile`."""

    def __init__(self, w, h, ppm, top_world, bg=(0, 0, 0, 0), tiles=1, tile=0):
        self.margin = MARGIN if tiles > 1 else 0
        self.W, self.H = w + 2 * self.margin, h
        self.w, self.h = self.W * SS, h * SS
        self.ppm = ppm * SS
        self.top = top_world
        self.tile_m = w / ppm * tiles                       # length of the loop
        self.x0 = w / ppm * tile - self.margin / ppm        # metre at the left edge of the picture
        self.wrap = w * SS * tiles
        self.img = Image.new("RGBA", (self.w, self.h), bg)
        self.d = ImageDraw.Draw(self.img)
        self.glow = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        self.gd = ImageDraw.Draw(self.glow)

    def px(self, x):
        return (x - self.x0) * self.ppm

    def py(self, hh):
        return (self.top - (GROUND_Y + hh)) * self.ppm

    def _offsets(self, x0, x1):
        a, b = self.px(x0), self.px(x1)
        return [o for o in (-self.wrap, 0, self.wrap) if b + o >= -2 and a + o <= self.w + 2]

    def rect(self, x0, x1, h0, h1, col, layer=None):
        d = layer or self.d
        if x1 < x0:
            x0, x1 = x1, x0
        for o in self._offsets(x0, x1):
            d.rectangle([self.px(x0) + o, self.py(h1), self.px(x1) + o - 1, self.py(h0) - 1], fill=col)

    def poly(self, pts, col, layer=None):
        d = layer or self.d
        xs = [p[0] for p in pts]
        for o in self._offsets(min(xs), max(xs)):
            d.polygon([(self.px(x) + o, self.py(hh)) for x, hh in pts], fill=col)

    def line(self, pts, col, width_m, layer=None):
        d = layer or self.d
        wpx = max(1, int(round(width_m * self.ppm)))
        xs = [p[0] for p in pts]
        for o in self._offsets(min(xs), max(xs)):
            d.line([(self.px(x) + o, self.py(hh)) for x, hh in pts], fill=col, width=wpx)

    def ellipse(self, cx, ch, rx, rh, col, layer=None):
        d = layer or self.d
        for o in self._offsets(cx - rx, cx + rx):
            d.ellipse([self.px(cx - rx) + o, self.py(ch + rh), self.px(cx + rx) + o, self.py(ch - rh)], fill=col)

    def glow_dot(self, x, hh, r_m, rgb, strength=1.0):
        """A soft light halo (lamps, lit signals) on the glow layer; blurred and added in finish()."""
        for i in range(6, 0, -1):
            r = r_m * i / 6.0
            a = clamp8(255 * strength * (1.0 - i / 7.0) ** 1.6)
            self.ellipse(x, hh, r, r, (rgb[0], rgb[1], rgb[2], a), layer=self.gd)

    def finish(self, opaque):
        g = self.glow.filter(ImageFilter.GaussianBlur(radius=max(2, int(self.ppm * 0.25))))
        img = Image.alpha_composite(self.img, g) if opaque else _add_glow_alpha(self.img, g)
        small = img.convert("RGBa").resize((self.W, self.H), Image.LANCZOS).convert("RGBA")
        if opaque:
            return small.convert("RGB")
        return dilate_colour(small).crop((self.margin, 0, self.W - self.margin, self.H))


def _add_glow_alpha(img, g):
    """Glow over a strip with alpha: adds light where there is geometry; in the air only the bright core (the strips are alpha-tested, a halo became a grey disc)."""
    a = np.asarray(img).astype(np.float32) / 255.0
    b = np.asarray(g).astype(np.float32) / 255.0
    ga = b[..., 3:4]
    rgb = a[..., :3] + b[..., :3] * ga * 0.85
    alpha = np.maximum(a[..., 3:4], (ga > 0.62).astype(np.float32)); rgb = np.where((ga > 0.62) & (a[..., 3:4] < 0.5), b[..., :3], rgb)
    out = np.concatenate([np.clip(rgb, 0, 1), alpha], axis=-1)
    return Image.fromarray((out * 255 + 0.5).astype(np.uint8), "RGBA")


def dilate_colour(img):
    """Transparent pixels take the colour of the nearest opaque ones (blur of premultiplied colour / blur of alpha)."""
    arr = np.asarray(img).astype(np.float32)
    a = arr[..., 3] / 255.0
    out = arr.copy()
    need = a < 0.999
    pre = Image.fromarray(np.dstack([arr[..., :3] * a[..., None], a[..., None] * 255]).clip(0, 255).astype(np.uint8), "RGBA")
    filled = np.zeros(a.shape, bool)
    for r in (1, 3, 8, 20, 48):
        bl = np.asarray(pre.filter(ImageFilter.BoxBlur(r))).astype(np.float32)
        ba = bl[..., 3] / 255.0
        ok = (ba > 1e-3) & need & ~filled
        out[..., :3][ok] = (bl[..., :3][ok] / ba[ok][:, None]).clip(0, 255)
        filled |= ok
    keep = a >= 0.999
    out[..., :3][keep] = arr[..., :3][keep]
    return Image.fromarray(out.round().astype(np.uint8), "RGBA")


# ----------------------------------------------------------------------------------------------------- building blocks

WALLS = [(222, 210, 188), (232, 226, 210), (205, 200, 192), (198, 182, 160), (236, 232, 222), (180, 172, 160), (214, 196, 170), (190, 196, 198)]
ROOFS = [(58, 64, 78), (70, 72, 76), (88, 62, 50), (44, 48, 56), (96, 98, 100), (62, 74, 92)]
TREE_G = [(46, 70, 40), (38, 60, 36), (56, 80, 44), (42, 66, 48)]


def local_rng(x, h, salt=0):
    """Per-object generator keyed on its position: lighting choices never shift the layout generator, so the evening and the
    night strip show the same buildings (and the night's lit windows include the evening's)."""
    return random.Random(int(round(x * 1000)) * 7919 + int(round(h * 1000)) * 104729 + salt)


def window(p, x, h, w, hh, tod, rng, lit_p, frame=(150, 150, 150), curtain=True):
    """A sliding window: frame, glass (sky reflection or lit), sometimes a curtain."""
    p.rect(x - 0.06, x + w + 0.06, h - 0.06, h + hh + 0.06, rgba(shade(frame, tod)))
    rng = local_rng(x, h)
    lit = rng.random() < lit_p
    if lit:
        c = lit_colour(rng, tod)
        p.rect(x, x + w, h, h + hh, rgba(c))
        if curtain and rng.random() < 0.6:
            cc = tuple(clamp8(v * rng.uniform(0.55, 0.8)) for v in c)
            side = rng.random() < 0.5
            cw = w * rng.uniform(0.25, 0.5)
            p.rect(x if side else x + w - cw, x + cw if side else x + w, h, h + hh, rgba(cc))
        if tod == NIGHT:
            p.glow_dot(x + w / 2, h + hh / 2, max(w, hh) * 0.9, c, 0.22)
    else:
        top = (92, 104, 132) if tod == EVENING else (14, 16, 24)
        bot = (60, 66, 84) if tod == EVENING else (8, 9, 14)
        p.rect(x, x + w, h, h + hh * 0.5, rgba(bot))
        p.rect(x, x + w, h + hh * 0.5, h + hh, rgba(top))
    p.rect(x + w / 2 - 0.03, x + w / 2 + 0.03, h, h + hh, rgba(shade(frame, tod)))
    return lit


def hip_roof(p, x0, x1, h_eave, rise, col, tod, ov=0.45, tile_rows=True):
    inset = min(rise * 1.1, (x1 - x0) * 0.35)
    pts = [(x0 - ov, h_eave), (x1 + ov, h_eave), (x1 - inset, h_eave + rise), (x0 + inset, h_eave + rise)]
    p.poly(pts, rgba(shade(col, tod)))
    if tile_rows:
        dark = rgba(shade(col, tod, 0.72))
        n = int(rise / 0.28)
        for i in range(1, n):
            t = i / n
            hh = h_eave + rise * t
            xl = (x0 - ov) + (x0 + inset - (x0 - ov)) * t
            xr = (x1 + ov) + (x1 - inset - (x1 + ov)) * t
            p.line([(xl, hh), (xr, hh)], dark, 0.035)
    p.rect(x0 - ov, x1 + ov, h_eave - 0.12, h_eave, rgba(shade(col, tod, 0.6)))     # eave shadow line
    p.line([(x0 + inset, h_eave + rise), (x1 - inset, h_eave + rise)], rgba(shade(col, tod, 1.25)), 0.08)   # ridge


def gable_roof(p, x0, x1, h_eave, rise, col, tod, ov=0.35):
    cx = (x0 + x1) / 2
    p.poly([(x0 - ov, h_eave - 0.1), (x1 + ov, h_eave - 0.1), (cx, h_eave + rise)], rgba(shade(col, tod)))
    p.poly([(x0 + 0.1, h_eave), (x1 - 0.1, h_eave), (cx, h_eave + rise - 0.25)], rgba(shade(col, tod, 0.7)))


def house(p, x, w, tod, rng, lit_p, front=True):
    """Two-storey detached house (戸建て) seen from the side: siding walls, hip or gable roof with tiles, windows, balcony."""
    wall = jitter(rng.choice(WALLS), rng, 8)
    roof = jitter(rng.choice(ROOFS), rng, 6)
    floors = 2 if rng.random() < 0.85 else 1
    fh = 2.85
    top = floors * fh + 0.3
    p.rect(x, x + w, 0, top, rgba(shade(wall, tod)))
    # siding lines
    sl = rgba(shade(wall, tod, 0.9))
    hh = 0.3
    while hh < top:
        p.line([(x, hh), (x + w, hh)], sl, 0.02)
        hh += 0.42
    p.rect(x, x + w, 0, 0.4, rgba(shade((120, 118, 114), tod)))       # foundation
    lits = 0
    for f in range(floors):
        nwin = max(1, int(w / 2.6))
        slots = sorted(rng.sample(range(nwin), max(1, nwin - rng.randint(0, 1))))
        for s in slots:
            ww = rng.choice([0.8, 1.2, 1.65])
            wx = x + (s + 0.5) * w / nwin - ww / 2
            wh = 1.1 if ww > 1 else 0.9
            if f == 0 and rng.random() < 0.3:
                wh = 1.8
            lits += window(p, wx, f * fh + (0.5 if wh > 1.5 else 1.0), ww, wh, tod, rng, lit_p)
        if f == 1 and rng.random() < 0.55:      # balcony with railing and sometimes laundry
            bx0 = x + rng.uniform(0.3, w * 0.3)
            bx1 = min(x + w - 0.3, bx0 + rng.uniform(2.5, 4.5))
            p.rect(bx0, bx1, fh + 0.05, fh + 1.1, rgba(shade((205, 205, 200), tod, 0.95)))
            for i in range(int((bx1 - bx0) / 0.12)):
                p.line([(bx0 + i * 0.12, fh + 0.1), (bx0 + i * 0.12, fh + 1.05)], rgba(shade((150, 150, 150), tod)), 0.02)
            if rng.random() < 0.5:
                lx = bx0 + 0.3
                while lx < bx1 - 0.4:
                    c = jitter(rng.choice([(230, 230, 225), (120, 150, 190), (200, 120, 120), (220, 210, 150)]), rng, 20)
                    p.rect(lx, lx + rng.uniform(0.3, 0.55), fh + 1.0, fh + 1.65, rgba(shade(c, tod)))
                    lx += rng.uniform(0.45, 0.8)
    if rng.random() < 0.6:      # outdoor AC unit
        ax = x + rng.uniform(0.3, w - 1.0)
        p.rect(ax, ax + 0.8, 0.4, 1.0, rgba(shade((200, 200, 196), tod)))
        p.ellipse(ax + 0.45, 0.7, 0.22, 0.22, rgba(shade((90, 90, 90), tod)))
    if rng.random() < 0.6:
        hip_roof(p, x, x + w, top, rng.uniform(1.4, 2.2), roof, tod)
    else:
        gable_roof(p, x, x + w, top, rng.uniform(1.6, 2.4), roof, tod)
    return top


def apartment(p, x, w, tod, rng, lit_p):
    """Apartment block (マンション): balcony side with railings, unit windows, flat roof with parapet and a tank house."""
    floors = rng.randint(3, 6)
    fh = 2.9
    top = floors * fh + 0.6
    wall = jitter(rng.choice([(226, 222, 212), (210, 200, 186), (196, 190, 180), (232, 228, 220), (180, 150, 128)]), rng, 6)
    p.rect(x, x + w, 0, top, rgba(shade(wall, tod)))
    unit = rng.uniform(3.4, 4.2)
    n = max(2, int(w / unit))
    unit = w / n
    rail = shade((236, 236, 232), tod, 0.95)
    for f in range(floors):
        y = f * fh + 0.5
        for u in range(n):
            ux = x + u * unit
            window(p, ux + 0.45, y + 0.15, unit - 0.9, 1.9, tod, rng, lit_p * (0.8 if f == 0 else 1.0), frame=(170, 170, 170))
        if f > 0 or rng.random() < 0.5:
            p.rect(x, x + w, y, y + 1.05, rgba(rail))                      # balcony slab front / railing panel
            p.line([(x, y + 1.05), (x + w, y + 1.05)], rgba(shade(wall, tod, 0.7)), 0.05)
            for u in range(1, n):
                p.rect(x + u * unit - 0.08, x + u * unit + 0.08, y, y + 2.4, rgba(shade(wall, tod, 0.85)))
    p.rect(x - 0.1, x + w + 0.1, top - 0.1, top + 0.9, rgba(shade(wall, tod, 0.92)))    # parapet
    tx = x + rng.uniform(1, max(1.5, w - 5))
    p.rect(tx, tx + 3.5, top + 0.9, top + 3.0, rgba(shade(wall, tod, 0.88)))           # stair / tank house
    if rng.random() < 0.6:
        p.rect(tx + 0.4, tx + 2.6, top + 3.0, top + 4.2, rgba(shade((170, 176, 186), tod)))   # water tank
    # stair core at one end with corridor lights
    sx = x + w if rng.random() < 0.5 else x - 2.4
    p.rect(sx, sx + 2.4, 0, top + 0.6, rgba(shade(wall, tod, 0.8)))
    for f in range(floors):
        lamp = (255, 236, 190)
        on = tod == NIGHT or local_rng(sx, f).random() < 0.7
        if on:
            p.rect(sx + 0.9, sx + 1.5, f * fh + 2.1, f * fh + 2.3, rgba(tuple(clamp8(v * (0.9 if tod == NIGHT else 0.7)) for v in lamp)))
            if tod == NIGHT:
                p.glow_dot(sx + 1.2, f * fh + 2.2, 1.6, lamp, 0.25)
    return top


def warehouse(p, x, w, tod, rng, lit_p):
    hgt = rng.uniform(6, 9)
    col = jitter(rng.choice([(170, 176, 180), (150, 160, 168), (190, 186, 176), (120, 140, 150)]), rng, 8)
    p.rect(x, x + w, 0, hgt, rgba(shade(col, tod)))
    dark = rgba(shade(col, tod, 0.82))
    xx = x
    while xx < x + w:
        p.line([(xx, 0.3), (xx, hgt)], dark, 0.04)
        xx += 0.35
    p.poly([(x - 0.3, hgt), (x + w + 0.3, hgt), (x + w, hgt + 1.0), (x, hgt + 1.0)], rgba(shade((110, 116, 120), tod)))
    for i in range(rng.randint(1, 3)):
        sx = x + rng.uniform(0.5, w - 4.5)
        p.rect(sx, sx + 4, 0, 4.2, rgba(shade((140, 144, 146), tod)))
        for j in range(14):
            p.line([(sx, j * 0.3), (sx + 4, j * 0.3)], rgba(shade((110, 112, 114), tod)), 0.03)
    for i in range(int(w / 6)):
        window(p, x + 1 + i * 6, hgt - 2.0, 2.0, 0.8, tod, rng, lit_p * 0.5, curtain=False)
    return hgt


_LEAF = {}


def leaf_noise(oct0=3):
    """Tileable noise 0..1 for leaf masses, 512 x 512: soft lumps with a fine, sharp grain (made once)."""
    if oct0 not in _LEAF:
        r = np.random.RandomState(7300 + oct0)
        f = np.hypot(*np.meshgrid(np.fft.fftfreq(512) * 512, np.fft.fftfreq(512) * 512)) + 1e-6
        def band(lo, hi):
            q = np.fft.ifft2(np.fft.fft2(r.randn(512, 512)) * ((f >= lo) & (f < hi))).real
            return q / q.std()
        _LEAF[oct0] = 0.55 * band(oct0, 14) + 0.60 * band(20, 60) + 0.55 * band(60, 170)
    return _LEAF[oct0]


def foliage(p, clumps, col, tod, r, grain=1.0, thin=0.0):
    """Leaf masses of (x, h, radius, flatness, light): one ragged crown with holes where the sky comes through, lit from above, dark inside and below."""
    x0 = min(c[0] - c[2] * 1.35 for c in clumps); x1 = max(c[0] + c[2] * 1.35 for c in clumps); h0 = max(0.05, min(c[1] - c[2] * 1.3 for c in clumps)); h1 = max(c[1] + c[2] * 1.3 for c in clumps)
    W, H = max(2, int((x1 - x0) * p.ppm)), max(2, int((h1 - h0) * p.ppm)); yy, xx = np.mgrid[0:H, 0:W]; mx = x0 + (xx + 0.5) / p.ppm; mh = h1 - (yy + 0.5) / p.ppm
    nz = leaf_noise(); k = 512 / (4.2 * grain) / p.ppm; ox, oy = r.randint(0, 511), r.randint(0, 511); n = nz[((yy * k).astype(int) + oy) % 512, ((xx * k).astype(int) + ox) % 512]; n2 = nz[((yy * k * 0.37).astype(int) + oy) % 512, ((xx * k * 0.37).astype(int) + 77) % 512]
    dens = np.full((H, W), -9.0); light = np.zeros((H, W))
    for cx, ch, rad, flat, lt in clumps:
        dx, dh = (mx - cx) / rad, (mh - ch) / (rad * flat); q = 1.0 - np.sqrt(dx * dx + dh * dh); m = q > dens; dens = np.where(m, q, dens); light = np.where(m, lt * (0.62 + 0.62 * np.clip(0.5 + 0.5 * dh + 0.12 * n2, 0, 1)), light)
    d = dens + 0.17 * n + 0.08 * n2 - thin; on = d > 0.10; deep = np.clip((d - 0.10) / 0.55, 0, 1); lum = light * (0.62 + 0.20 * np.clip(n, -1.6, 2.2)) * (1.12 - 0.32 * deep) * (0.80 + 0.25 * np.clip((mh - h0) / max(0.1, h1 - h0), 0, 1))
    base = np.array(shade(col, tod), dtype=np.float64); sky = np.array((9, 5, 9) if tod == EVENING else (1, 1.5, 3), dtype=np.float64)                 # the pale sky on the upper leaves
    rgb = base[None, None] * lum[..., None] * 1.55 + sky * (np.clip(n, 0, 2) * np.clip(light - 0.8, 0, 1) * 2.2)[..., None]
    im = Image.fromarray(np.dstack([rgb.clip(0, 255), on * 255.0]).astype(np.uint8), "RGBA")
    for o in p._offsets(x0, x1):
        p.img.paste(im, (int(round(p.px(x0) + o)), int(round(p.py(h1)))), im)


def tree(p, x, hgt, tod, rng, width=None):
    """Broad-leaved tree: a forked trunk that shows through, a crown of leaf masses with holes and a ragged edge, never a ball (R2 P8: with single
    round leaves it stood beside the window like a lollipop). `rng` gives the shape as before, the leaves have their own random numbers."""
    w = width or hgt * rng.uniform(0.5, 0.8)
    trunk = shade((70, 56, 44), tod)
    g = jitter(rng.choice(TREE_G), rng, 8)
    clumps = [(x + rng.uniform(-w / 2, w / 2) * 0.8, hgt * rng.uniform(0.45, 0.85), w * rng.uniform(0.22, 0.38), rng.uniform(0.8, 1.1), rng.uniform(0.75, 1.1)) for _ in range(14)]
    clumps += [(x + rng.uniform(-w / 3, w / 3), hgt * rng.uniform(0.7, 0.92), w * rng.uniform(0.12, 0.22), 0.8, 1.25) for _ in range(6)]
    r = local_rng(x, hgt, 5); lean = r.uniform(-0.10, 0.10) * hgt; kind = r.random()
    if kind < 0.4:          # wide and open: masses on boughs
        clumps = [(x + lean + (c[0] - x) * 1.35, c[1] * r.uniform(0.74, 1.06), c[2] * r.uniform(0.62, 1.05), 0.66, c[4]) for c in clumps]
    elif kind < 0.7:        # tall
        clumps = [(x + lean + (c[0] - x) * 0.70, hgt * r.uniform(0.28, 0.97), c[2] * r.uniform(0.60, 1.0), 0.95, c[4]) for c in clumps]
    else:                   # several stems, down to the fence
        clumps = [(x + lean + (c[0] - x) * 1.15, c[1] * r.uniform(0.40, 1.05), c[2] * r.uniform(0.6, 1.0), 0.8, c[4]) for c in clumps]
    clumps.sort(key=lambda c: c[4]); half = len(clumps) // 2
    foliage(p, clumps[:half], tuple(clamp8(v * 0.72) for v in g), tod, r)      # the far side of the crown, dark
    for q in range(1 if kind < 0.7 else 3):
        bx = x + (q - 1) * 0.35 * (kind >= 0.7); top = (x + lean + (bx - x) * 2.5, hgt * 0.62)
        p.poly([(bx - 0.13, 0), (bx + 0.13, 0), (top[0] + 0.04, top[1]), (top[0] - 0.04, top[1])], rgba(trunk))
        for cx, ch, rad, _, _ in clumps[q::4]:
            t = r.uniform(0.35, 0.85); p.line([(bx + (top[0] - bx) * t, top[1] * t), ((bx + cx) / 2 + r.uniform(-0.2, 0.2), (top[1] * t + ch) / 2 - 0.15), (cx, ch)], rgba(trunk), 0.05)
    foliage(p, clumps[half:], g, tod, r, thin=0.10)


def bamboo(p, x, w, hgt, tod, rng):
    """Bamboo grove (竹林): pale stalks, a dense feathery mass that droops at the edges."""
    g = (78, 104, 52)
    for i in range(int(w * 4)):
        bx = x + rng.uniform(0, w)
        bh = hgt * rng.uniform(0.75, 1.0)
        p.line([(bx, 0), (bx + rng.uniform(-0.3, 0.3), bh)], rgba(shade((120, 136, 84), tod)), 0.06)
    for i in range(int(w * 45)):
        t = rng.random()
        cx = x + rng.uniform(-0.8, w + 0.8)
        edge = min(cx - x, x + w - cx) / max(1.0, w * 0.5)
        ch = hgt * (0.25 + 0.73 * rng.random() ** 0.6) * (0.6 + 0.4 * min(1.0, max(0.0, edge + 0.4)))
        rx, rh, col = rng.uniform(0.5, 1.2), rng.uniform(0.3, 0.75), jitter(g, rng, 12); r = local_rng(cx, ch, 6)
        p.ellipse(cx, ch, rx * 0.55, rh * 0.5, rgba(shade(col, tod, 0.6 + 0.4 * t)))
        for k in range(9):                                          # sprays that hang down, not balls
            sx, sh, ln = cx + r.uniform(-1, 1) * rx, ch + r.uniform(-1, 1) * rh, r.uniform(0.25, 0.6)
            p.poly([(sx - 0.06, sh), (sx + 0.07, sh + 0.05), (sx + r.uniform(-0.5, 0.5) * ln, sh - ln)], rgba(shade(col, tod, (0.6 + 0.6 * t) * r.uniform(0.8, 1.2))))


def hedge(p, x0, x1, hgt, tod, rng):
    g = rng.choice(TREE_G); r = local_rng(x0, hgt, 8); clumps = []
    xx = x0
    while xx < x1:
        q = rng.uniform(0.3, 0.6); clumps.append((xx, hgt * 0.55 * r.uniform(0.8, 1.15), max(0.35, hgt * 0.55), 1.0, rng.uniform(0.8, 1.1)))
        xx += q
    if clumps:
        foliage(p, clumps, g, tod, r, grain=0.7)
    return hgt


def block_wall(p, x0, x1, hgt, tod):
    col = (168, 166, 160)
    p.rect(x0, x1, 0, hgt, rgba(shade(col, tod)))
    dark = rgba(shade(col, tod, 0.82))
    hh = 0.2
    while hh < hgt:
        p.line([(x0, hh), (x1, hh)], dark, 0.015)
        hh += 0.2
    xx = x0
    while xx < x1:
        p.line([(xx, 0), (xx, hgt)], dark, 0.012)
        xx += 0.4
    p.rect(x0, x1, hgt - 0.06, hgt, rgba(shade((140, 140, 136), tod)))


def mesh_fence(p, x0, x1, tod, hgt=1.5, green=True):
    """Railway boundary fence: posts every 2 m, wire mesh (drawn as a light grid)."""
    post = rgba(shade((88, 110, 84) if green else (130, 130, 130), tod))
    mesh = rgba(shade((110, 136, 104) if green else (150, 150, 150), tod), 150)
    xx = x0
    while xx <= x1:
        p.rect(xx - 0.04, xx + 0.04, 0, hgt, post)
        xx += 2.0
    p.rect(x1 - 0.04, x1 + 0.04, 0, hgt, post)
    p.line([(x0, hgt), (x1, hgt)], post, 0.04)
    p.line([(x0, 0.1), (x1, 0.1)], post, 0.03)
    step = 0.15
    xx = x0
    while xx < x1 - hgt * 0.5 + 0.01:                       # the wires lean over by half the height: none past the last post
        p.line([(xx, 0.1), (xx + hgt * 0.5, hgt)], mesh, 0.012)
        p.line([(xx + hgt * 0.5, 0.1), (xx, hgt)], mesh, 0.012)
        xx += step


def weeds(p, x0, x1, hgt, tod, rng, density=14, road=None):
    g = [(70, 96, 50), (88, 110, 58), (60, 84, 48), (104, 118, 70)]
    for i in range(int((x1 - x0) * density)):
        bx = rng.uniform(x0, x1)
        bh = hgt * rng.uniform(0.3, 1.0)
        if road and road[0] < bx < road[1]:
            continue
        c = rgba(shade(rng.choice(g), tod, rng.uniform(0.8, 1.15)))
        p.line([(bx, 0), (bx + rng.uniform(-0.15, 0.15), bh)], c, 0.03)


def utility_pole(p, x, hgt, tod, rng, lamp=False, transformer=None):
    """Concrete utility pole (電柱): tapering shaft, crossarms with insulators, optional transformer can and street lamp.
    Returns the wire attachment heights."""
    col = shade((150, 150, 146), tod)
    p.poly([(x - 0.17, 0), (x + 0.17, 0), (x + 0.10, hgt), (x - 0.10, hgt)], rgba(col))
    p.line([(x + 0.09, 0), (x + 0.06, hgt)], rgba(shade((175, 175, 170), tod)), 0.03)
    arms = []
    for k, (ah, aw) in enumerate([(hgt - 0.5, 1.9), (hgt - 1.4, 1.5)]):
        p.rect(x - aw / 2, x + aw / 2, ah - 0.06, ah + 0.06, rgba(shade((110, 110, 108), tod)))
        for ix in (-aw / 2 + 0.15, -aw / 4, aw / 4, aw / 2 - 0.15):
            p.rect(x + ix - 0.04, x + ix + 0.04, ah + 0.06, ah + 0.22, rgba(shade((200, 196, 186), tod)))
        arms.append(ah + 0.2)
    low = hgt - 3.6
    p.rect(x - 0.3, x + 0.3, low - 0.05, low + 0.05, rgba(shade((90, 90, 90), tod)))
    arms.append(low)
    arms.append(low - 0.9)          # telecom cable
    if transformer if transformer is not None else rng.random() < 0.35:
        p.rect(x + 0.18, x + 0.68, hgt - 3.0, hgt - 2.1, rgba(shade((140, 146, 150), tod)))
        p.rect(x + 0.18, x + 0.68, hgt - 2.15, hgt - 2.05, rgba(shade((100, 104, 108), tod)))
    if lamp:
        lh = 6.2
        p.line([(x, lh), (x + 1.1, lh + 0.25)], rgba(shade((120, 120, 120), tod)), 0.05)
        p.rect(x + 0.9, x + 1.4, lh + 0.08, lh + 0.25, rgba(shade((90, 90, 90), tod)))
        on = (240, 246, 255)
        p.rect(x + 0.95, x + 1.35, lh + 0.02, lh + 0.08, rgba(on if tod == NIGHT else mix(shade((200, 200, 200), tod), on, 0.6)))
        p.glow_dot(x + 1.15, lh - 0.2, 2.6, on, 0.55 if tod == NIGHT else 0.25)
    return arms


def wires(p, x0, x1, heights0, heights1, tod, sag=0.55):
    col = rgba(shade((40, 40, 42), tod, 1.0 if tod == NIGHT else 0.8))
    for h0, h1 in zip(heights0, heights1):
        pts = []
        n = 24
        for i in range(n + 1):
            t = i / n
            pts.append((x0 + (x1 - x0) * t, h0 + (h1 - h0) * t - sag * 4 * t * (1 - t)))
        p.line(pts, col, 0.025)


def pole_run(p, rng, tod, spacing, hgt, start=None, lamp_p=0.3, road=None):
    """Utility poles along the loop with wires between them (wrapping round its end); none in the road (x0, x1) of a crossing."""
    T = p.tile_m
    n = max(2, int(round(T / spacing)))
    base = start if start is not None else rng.uniform(0, T / n)
    xs = [base + i * T / n + rng.uniform(-2.0, 2.0) for i in range(n)]
    if road:
        xs = [(road[0] if x < (road[0] + road[1]) / 2 else road[1]) if road[0] < x < road[1] else x for x in xs]
    tops = []
    for x in xs:
        tops.append(utility_pole(p, x, hgt + rng.uniform(-0.6, 0.6), tod, rng, lamp=rng.random() < lamp_p))
    for i in range(n):
        x0, x1 = xs[i], xs[(i + 1) % n] + (T if i == n - 1 else 0)
        wires(p, x0, x1, tops[i], tops[(i + 1) % n], tod)
    return xs


def vending_machine(p, x, tod, rng):
    body = jitter(rng.choice([(200, 40, 40), (40, 90, 170), (230, 230, 230), (60, 140, 80)]), rng, 10)
    p.rect(x, x + 1.0, 0, 1.83, rgba(shade(body, tod)))
    glow = (235, 240, 250)
    k = 0.85 if tod == NIGHT else 0.6
    p.rect(x + 0.08, x + 0.92, 1.05, 1.7, rgba(tuple(clamp8(v * k) for v in glow)))
    for r in range(3):
        for c in range(6):
            cc = jitter(rng.choice([(200, 60, 50), (60, 120, 200), (230, 200, 80), (90, 170, 90), (240, 240, 240)]), rng, 20)
            p.rect(x + 0.12 + c * 0.13, x + 0.2 + c * 0.13, 1.12 + r * 0.19, 1.26 + r * 0.19, rgba(tuple(clamp8(v * k) for v in cc)))
    p.rect(x + 0.08, x + 0.92, 0.2, 0.45, rgba(shade((30, 30, 30), tod)))
    p.glow_dot(x + 0.5, 1.3, 1.6, glow, 0.5 if tod == NIGHT else 0.2)


def curve_mirror(p, x, tod):
    p.line([(x, 0), (x, 2.8)], rgba(shade((230, 120, 40), tod)), 0.07)
    p.ellipse(x, 3.1, 0.35, 0.35, rgba(shade((230, 120, 40), tod)))
    p.ellipse(x, 3.1, 0.28, 0.28, rgba(shade((120, 130, 150), tod, 1.2)))


def waiting_car(p, x, tod, k=0.85):
    """A small car seen from the front, lights on, behind the lowered arm (k = scale: it stands further back)."""
    def r(x0, x1, h0, h1, col):
        p.rect(x + x0 * k, x + x1 * k, 0.12 + h0 * k, 0.12 + h1 * k, rgba(col))
    body = shade((196, 200, 206), tod)
    r(-0.72, -0.48, 0.0, 0.3, shade((18, 18, 20), tod))                    # tyres
    r(0.48, 0.72, 0.0, 0.3, shade((18, 18, 20), tod))
    r(-0.74, 0.74, 0.18, 0.92, body)
    p.poly([(x - 0.70 * k, 0.12 + 0.92 * k), (x + 0.70 * k, 0.12 + 0.92 * k), (x + 0.58 * k, 0.12 + 1.52 * k), (x - 0.58 * k, 0.12 + 1.52 * k)], rgba(body))
    p.poly([(x - 0.62 * k, 0.12 + 0.95 * k), (x + 0.62 * k, 0.12 + 0.95 * k), (x + 0.52 * k, 0.12 + 1.43 * k), (x - 0.52 * k, 0.12 + 1.43 * k)],
           rgba(shade((70, 82, 98), tod)))                                # windscreen
    r(-0.36, 0.36, 0.3, 0.52, shade((34, 34, 38), tod))                    # grille
    r(-0.17, 0.17, 0.33, 0.49, shade((235, 235, 225), tod))                # plate, blank
    lamp = (255, 246, 222)
    for s in (-1, 1):
        p.ellipse(x + s * 0.55 * k, 0.12 + 0.68 * k, 0.11, 0.08, rgba(lamp))
        p.glow_dot(x + s * 0.55 * k, 0.12 + 0.68 * k, 1.1 if tod == NIGHT else 0.8, lamp, 0.6 if tod == NIGHT else 0.3)


def level_crossing(p, x, tod, phase):
    """A road crossing the line (seen side-on), closed for the train: asphalt gap in the fence, posts with crossbuck and two red lamps
    that flash in turn (phase 0 / 1 = the lamp that is lit), lowered arms from both sides, a car waiting behind them."""
    road_w = 6.0
    p.rect(x - road_w / 2, x + road_w / 2, 0, 0.12, rgba(shade((70, 70, 72), tod)))     # road surface edge
    p.rect(x - road_w / 2, x + road_w / 2, 0.0, 0.05, rgba(shade((210, 210, 205), tod)))  # white stop line
    waiting_car(p, x + 1.45, tod)                                         # left-hand traffic: it comes towards us on our right
    yellow, black = rgba(shade((240, 200, 20), tod)), rgba(shade((20, 20, 20), tod))
    red = (255, 50, 30)
    for side in (-1, 1):
        px_ = x + side * (road_w / 2 + 0.4)
        p.rect(px_ - 0.07, px_ + 0.07, 0, 3.6, rgba(shade((230, 230, 225), tod)))
        for i in range(6):                                                # black / yellow foot
            p.rect(px_ - 0.08, px_ + 0.08, i * 0.25, (i + 1) * 0.25, black if i % 2 == 0 else yellow)
        cy = 3.35
        for s in (-1, 1):                                                 # crossbuck (X)
            p.line([(px_ - 0.55, cy - 0.4 * s), (px_ + 0.55, cy + 0.4 * s)], black, 0.16)
            p.line([(px_ - 0.5, cy - 0.37 * s), (px_ + 0.5, cy + 0.37 * s)], yellow, 0.09)
        p.rect(px_ - 0.55, px_ + 0.55, 2.45, 2.95, rgba(shade((20, 20, 22), tod)))          # lamp board
        for k, lx in enumerate((px_ - 0.3, px_ + 0.3)):
            if k == phase:
                p.ellipse(lx, 2.7, 0.17, 0.17, rgba((255, 70, 50)))
                p.glow_dot(lx, 2.7, 1.2, red, 0.6 if tod == NIGHT else 0.35)
            else:
                p.ellipse(lx, 2.7, 0.17, 0.17, rgba(shade((90, 20, 18), tod, 1.6)))
        p.rect(px_ - 0.25, px_ + 0.25, 3.75, 4.05, rgba(shade((20, 20, 20), tod)))          # direction box
        mx = px_ - side * 0.42                                            # barrier machine beside the road, arm down to the middle
        p.rect(mx - 0.2, mx + 0.2, 0, 1.2, rgba(shade((230, 200, 30), tod)))
        n, step = 7, 0.38
        for i in range(n):
            a = mx - side * i * step
            p.rect(a, a - side * step, 0.92, 1.03, yellow if i % 2 == 0 else black)
        tip = mx - side * n * step
        p.ellipse(tip, 0.975, 0.06, 0.06, rgba(red))                      # lamp at the end of the arm
        p.glow_dot(tip, 0.975, 0.45, red, 0.5 if tod == NIGHT else 0.25)


def railway_signal(p, x, tod):
    """Automatic block signal on a mast: black head with lamps, the green one lit."""
    p.rect(x - 0.08, x + 0.08, 0, 5.0, rgba(shade((140, 140, 140), tod)))
    p.rect(x - 0.35, x + 0.35, 4.0, 5.6, rgba(shade((22, 22, 22), tod)))
    for k, (hh, c) in enumerate([(5.25, (60, 230, 120)), (4.8, (255, 180, 40)), (4.35, (255, 50, 40))]):
        on = k == 0
        p.ellipse(x, hh, 0.17, 0.17, rgba(c if on else shade(c, tod, 0.6)))
        if on:
            p.glow_dot(x, hh, 1.0, c, 0.6 if tod == NIGHT else 0.3)
    p.rect(x - 0.5, x + 0.5, 5.6, 5.7, rgba(shade((22, 22, 22), tod)))


# ----------------------------------------------------------------------------------------------------- layers

def layer_painter(spec, tile=0):
    ppm = spec["w"] / spec["tile"]
    top = spec["y0"] + spec["height"]
    return Painter(spec["w"], spec["h"], ppm, top, tiles=spec.get("tiles", 1), tile=tile)


def zone_kind(zones, x):
    for to, kind in zones:
        if x < to:
            return kind
    return zones[-1][1]


def pick(rng, weights):
    """One name out of ((name, weight), ...)."""
    u = rng.random() * sum(w for _, w in weights)
    for name, w in weights:
        u -= w
        if u < 0:
            return name
    return weights[-1][0]


MID_KINDS = {
    "houses": (("house", 74), ("apartment", 4), ("bamboo", 4), ("gap", 6), ("trees", 12)),
    "blocks": (("house", 25), ("apartment", 55), ("gap", 8), ("trees", 12)),
    "fields": (("house", 10), ("bamboo", 14), ("gap", 52), ("trees", 24)),
    "yards": (("house", 12), ("warehouse", 55), ("gap", 13), ("trees", 20)),
}
NEAR_KINDS = {
    "houses": (("house", 48), ("tree", 14), ("wall", 16), ("open", 22)),
    "fields": (("house", 5), ("tree", 15), ("hedge", 15), ("open", 65)),
    "grove": (("tree", 50), ("bamboo", 25), ("open", 25)),
    "yards": (("house", 8), ("warehouse", 30), ("tree", 7), ("wall", 20), ("open", 35)),
}


def sky(p, tod, horizon_h, rng):
    """Vertical gradient over the whole far tile; clouds; stars at night."""
    hz = p.py(horizon_h)
    if tod == EVENING:
        stops = [(0.0, (26, 32, 66)), (0.45, (62, 58, 98)), (0.75, (128, 88, 104)), (0.92, (176, 112, 92)), (1.0, (196, 130, 96))]
    else:
        stops = [(0.0, (3, 4, 10)), (0.6, (8, 10, 20)), (0.9, (20, 20, 30)), (1.0, (34, 28, 32))]
    arr = np.zeros((p.h, p.w, 4), np.uint8)
    for yy in range(p.h):
        t = min(1.0, max(0.0, yy / max(1.0, hz)))
        for i in range(len(stops) - 1):
            if stops[i][0] <= t <= stops[i + 1][0]:
                tt = (t - stops[i][0]) / (stops[i + 1][0] - stops[i][0])
                c = mix(stops[i][1], stops[i + 1][1], tt)
                break
        arr[yy, :, :3] = c
        arr[yy, :, 3] = 255
    p.img.paste(Image.fromarray(arr, "RGBA"))
    p.d = ImageDraw.Draw(p.img)
    # long thin clouds lit from below (evening) / barely visible (night)
    for i in range(26):
        cx = rng.uniform(0, p.tile_m)
        ch = rng.uniform(horizon_h + 4, horizon_h + 26)
        w = rng.uniform(15, 60)
        hgt = rng.uniform(0.5, 1.6)
        if tod == EVENING:
            base = (150, 100, 110) if ch < horizon_h + 14 else (82, 70, 104)
            under = (200, 128, 104)
        else:
            base, under = (14, 15, 24), (22, 20, 26)
        p.ellipse(cx, ch, w / 2, hgt, rgba(base, 200))
        p.ellipse(cx + w * 0.05, ch - hgt * 0.4, w * 0.4, hgt * 0.45, rgba(under, 180))
    if tod == NIGHT:
        for i in range(220):
            x = rng.uniform(0, p.tile_m)
            hh = rng.uniform(horizon_h + 8, 32)
            b = rng.randint(60, 150)
            r = rng.uniform(0.05, 0.09)
            p.ellipse(x, hh, r, r, (b, b, clamp8(b * 1.1), 255))


def pylon(p, x, hgt, tod):
    """Steel lattice transmission tower (far away: thin lines)."""
    col = rgba(shade((90, 94, 100), tod, 1.3 if tod == EVENING else 1.0))
    bw = hgt * 0.16
    p.line([(x - bw, 0), (x - bw * 0.15, hgt)], col, 0.18)
    p.line([(x + bw, 0), (x + bw * 0.15, hgt)], col, 0.18)
    n = 7
    for i in range(n):
        h0, h1 = hgt * i / n, hgt * (i + 1) / n
        w0, w1 = bw * (1 - 0.85 * i / n), bw * (1 - 0.85 * (i + 1) / n)
        p.line([(x - w0, h0), (x + w1, h1)], col, 0.08)
        p.line([(x + w0, h0), (x - w1, h1)], col, 0.08)
    for ah, aw in ((hgt * 0.72, bw * 1.6), (hgt * 0.86, bw * 1.3), (hgt * 0.98, bw * 1.0)):
        p.line([(x - aw, ah), (x + aw, ah)], col, 0.14)
    if tod == NIGHT:
        p.ellipse(x, hgt + 0.3, 0.25, 0.25, (230, 40, 30, 255))
        p.glow_dot(x, hgt + 0.3, 1.4, (255, 40, 30), 0.5)
    return [hgt * 0.72, hgt * 0.86, hgt * 0.98]


def build_far(tod, seed=6106):
    spec = LAYERS["far"]
    p = layer_painter(spec)
    rng = random.Random(seed)
    base_h = 1.4                       # where distant ground meets the skyline (just below eye height, see CarriageBuilder)
    sky(p, tod, base_h, random.Random(seed + 1))
    T = p.tile_m
    haze = (112, 104, 128) if tod == EVENING else (16, 17, 24)

    def far_col(rgb, depth):        # atmospheric perspective: further = closer to the haze colour
        c = shade(rgb, tod, 1.0)
        return mix(c, haze, depth)

    # distant hills of trees (lowest, haziest)
    x = 0.0
    while x < T:
        w = rng.uniform(20, 60)
        hgt = rng.uniform(3, 7)
        for k in range(int(w / 2)):
            cx = x + rng.uniform(0, w)
            p.ellipse(cx, base_h + hgt * 0.5, rng.uniform(2, 5), hgt * rng.uniform(0.5, 0.9), rgba(far_col((60, 80, 56), 0.65)))
        x += w + rng.uniform(5, 30)
    # skyline: two rows of low-rise blocks (back row hazier) with a few taller buildings
    for row, (depth0, gap_p) in enumerate(((0.55, 0.75), (0.35, 0.55))):
        x = rng.uniform(0, 6)
        while x < T:
            w = rng.uniform(5, 18)
            if x + w > T:
                break
            tall = rng.random() < (0.10 if row == 0 else 0.06)
            hgt = rng.uniform(14, 28) if tall else (rng.uniform(5, 12) if row == 0 else rng.uniform(3, 8))
            depth = depth0 + rng.uniform(-0.05, 0.08)
            col = far_col(jitter((170, 168, 164), rng, 18), depth)
            p.rect(x, x + w, 0, base_h + hgt, rgba(col))
            if rng.random() < 0.4:
                p.rect(x + w * 0.3, x + w * 0.5, base_h + hgt, base_h + hgt + 1.5, rgba(col))
            if row == 1 and rng.random() < 0.5:      # pitched roofs on the nearer low row
                p.poly([(x - 0.3, base_h + hgt), (x + w + 0.3, base_h + hgt), (x + w * 0.5, base_h + hgt + w * 0.18)], rgba(far_col((70, 72, 80), depth)))
            rows = int(hgt / 3)
            for r in range(rows):
                for c in range(int(w / 2.2)):
                    wx = x + 0.8 + c * 2.2
                    wh = base_h + 1.2 + r * 3
                    if wh + 0.8 > base_h + hgt:
                        continue
                    lr = local_rng(wx, wh, 3 + row)
                    u = lr.random()
                    if u < (0.12 if tod == EVENING else 0.3):
                        lc = mix(lit_colour(lr, tod), haze, 0.25 if row == 1 else 0.4)
                        p.rect(wx, wx + 0.9, wh, wh + 0.7, rgba(lc))
                    elif tod == EVENING and u < 0.6:
                        p.rect(wx, wx + 0.9, wh, wh + 0.7, rgba(mix(col, (90, 96, 124), 0.5)))
            if tall and tod == NIGHT:
                p.ellipse(x + w / 2, base_h + hgt + 0.4, 0.3, 0.3, (240, 50, 40, 255))
                p.glow_dot(x + w / 2, base_h + hgt + 0.4, 1.5, (255, 50, 40), 0.5)
            x += w + (rng.uniform(0, 3) if rng.random() < gap_p else rng.uniform(8, 30))
    wt = rng.uniform(0, T)
    p.rect(wt - 0.6, wt + 0.6, 0, base_h + 18, rgba(far_col((160, 160, 156), 0.45)))
    p.ellipse(wt, base_h + 20, 4.0, 2.6, rgba(far_col((176, 176, 170), 0.45)))
    # transmission line across the tile: 3 pylons, wires wrap
    xs = [rng.uniform(0, T / 3) + i * T / 3 for i in range(3)]
    tops = [pylon(p, x, base_h + 26 + rng.uniform(-2, 2), tod) for x in xs]
    for i in range(3):
        x0, x1 = xs[i], xs[(i + 1) % 3] + (T if i == 2 else 0)
        wires(p, x0, x1, [t + base_h * 0 for t in tops[i]], tops[(i + 1) % 3], tod, sag=3.0)
    # nearer tree line and roofs at the bottom (dark band that meets the mid layer)
    x = 0.0
    while x < T:
        if rng.random() < 0.45:
            for k in range(rng.randint(2, 6)):
                cx = x + rng.uniform(0, 8)
                p.ellipse(cx, base_h + rng.uniform(0.5, 2.0), rng.uniform(1.5, 4), rng.uniform(1.2, 3.0), rgba(far_col(jitter((50, 70, 46), rng, 8), 0.3)))
        x += rng.uniform(8, 20)
    p.rect(0, T, -12, base_h + 0.4, rgba(far_col((60, 72, 52), 0.35)))
    if tod == NIGHT:     # far street lamps along roads
        for i in range(90):
            x = rng.uniform(0, T)
            p.ellipse(x, base_h + rng.uniform(0.3, 1.5), 0.12, 0.12, (220, 200, 160, 255))
            p.glow_dot(x, base_h + 1.0, 0.7, (240, 210, 160), 0.3)
    return p.finish(opaque=True)


def build_mid(tod, tile, seed=6206):
    p = layer_painter(LAYERS["mid"], tile)
    rng = random.Random(seed)
    T = p.tile_m
    lit_p = 0.32 if tod == EVENING else 0.52
    # background trees first, then buildings, then foreground hedges / poles
    x = 0.0
    while x < T:
        if rng.random() < 0.35:
            tree(p, x, rng.uniform(7, 12), tod, rng)
        x += rng.uniform(4, 14)
    x = 2.0
    while x < T - 4:
        what = pick(rng, MID_KINDS[zone_kind(MID_ZONES, x)])
        room = T - 1 - x                            # nothing solid across the end of the loop
        if what == "house":
            w = rng.uniform(7, 10.5)
            if w > room:
                break
            house(p, x, w, tod, rng, lit_p)
            x += w + rng.uniform(0.8, 2.5)
        elif what == "apartment":
            w = rng.uniform(16, 30)
            if w + 2.5 > room:
                x += 3
                continue
            apartment(p, x, w, tod, rng, lit_p)
            x += w + rng.uniform(4, 8)
        elif what == "warehouse":
            w = rng.uniform(14, 26)
            if w > room:
                x += 3
                continue
            warehouse(p, x, w, tod, rng, lit_p)
            x += w + rng.uniform(2, 6)
        elif what == "bamboo":
            w = rng.uniform(8, 18)
            bamboo(p, x, w, rng.uniform(8, 12), tod, rng)
            x += w + rng.uniform(1, 4)
        elif what == "gap":
            gap = rng.uniform(10, 24)               # field gap: a few low things only
            if rng.random() < 0.5:
                tree(p, x + gap * 0.5, rng.uniform(5, 9), tod, rng)
            x += gap
        else:
            for k in range(rng.randint(2, 4)):
                tree(p, x + k * 3.5, rng.uniform(6, 10), tod, rng)
            x += 14
    # foreground: hedges, block walls, small sheds, vending machine, lamps
    x = 0.0
    while x < T:
        r = rng.random()
        w = rng.uniform(4, 12)
        if r < 0.3:
            hedge(p, x, x + w, rng.uniform(1.0, 1.6), tod, rng)
        elif r < 0.5:
            block_wall(p, x, x + w, 1.2, tod)
        elif r < 0.53:
            vending_machine(p, x + 0.5, tod, rng)
        x += w + rng.uniform(2, 10)
    pole_run(p, rng, tod, 34.0, 10.5, lamp_p=0.45)
    return p.finish(opaque=False)


def build_near(tod, side, tile, seed, phase=0):
    """One tile of the trackside strip. phase: the lit lamp of the level crossing (near_r)."""
    p = layer_painter(LAYERS["near_" + side], tile)
    rng = random.Random(seed)
    T = p.tile_m
    lit_p = 0.32 if tod == EVENING else 0.52
    crossing_x = CROSSING_X if side == "r" else None
    # a few close house backs, sheds and trees behind the fence
    x = 1.0
    while x < T - 3:
        if crossing_x is not None and abs(x - crossing_x) < 9:
            x = crossing_x + 9
            continue
        what = pick(rng, NEAR_KINDS[zone_kind(NEAR_ZONES[side], x)])
        room = T - 1 - x
        if crossing_x is not None and x < crossing_x:
            room = min(room, crossing_x - 8 - x)
        if what in ("house", "warehouse"):
            w = rng.uniform(7, 10) if what == "house" else rng.uniform(12, 20)
            if w > room:
                x += 4
                continue
            (house if what == "house" else warehouse)(p, x, w, tod, rng, lit_p)
            x += w + rng.uniform(3, 8)
        elif what == "tree":
            tree(p, x + 2, rng.uniform(5, 8), tod, rng)
            x += rng.uniform(5, 9)
        elif what == "bamboo":
            w = rng.uniform(6, 11)
            bamboo(p, x, w, rng.uniform(8, 10), tod, rng)
            x += w + 2
        elif what in ("wall", "hedge"):
            w = rng.uniform(4, 9)
            if w <= room:
                if what == "wall":
                    block_wall(p, x, x + w, 1.3, tod)
                else:
                    hedge(p, x, x + w, rng.uniform(1.0, 1.5), tod, rng)
            x += w + 2
        else:
            x += rng.uniform(6, 16)                     # open: you see the mid layer through it
    # trackside: weeds, the railway fence, poles and wires; the crossing keeps its road free of them
    road = (crossing_x - 5.2, crossing_x + 5.2) if crossing_x is not None else None
    bush = local_rng(seed, T, 9); bx = 3.0                                # what grows behind a railway fence when nobody cuts it
    while bx < T - 4:
        ln = bush.uniform(1.0, 5.0); hh = bush.uniform(0.7, 2.3)
        if road is None or bx + ln < road[0] - 1 or bx > road[1] + 1:
            foliage(p, [(bx + bush.uniform(0, ln), hh * bush.uniform(0.25, 0.7), hh * bush.uniform(0.35, 0.55), bush.uniform(0.7, 1.1), bush.uniform(0.7, 1.15)) for _ in range(int(3 + ln * 2))], bush.choice(TREE_G), tod, bush, grain=0.7)
        bx += ln + bush.uniform(2, 16)
    weeds(p, 0, T, 0.6, tod, rng, road=road)
    xx = 0.0
    while xx < T:
        seg = rng.uniform(14, 40)
        x1 = min(T, xx + seg)
        if crossing_x is not None and xx < crossing_x + 4.5 and x1 > crossing_x - 4.5:
            if xx < crossing_x - 4.5:
                mesh_fence(p, xx, crossing_x - 4.5, tod)
            xx = crossing_x + 4.5
            continue
        if rng.random() < 0.25:
            # concrete panel fence section
            col = (176, 174, 168)
            p.rect(xx, x1, 0, 1.5, rgba(shade(col, tod)))
            s = xx
            while s < x1:
                p.line([(s, 0), (s, 1.5)], rgba(shade(col, tod, 0.8)), 0.03)
                s += 2.0
        else:
            mesh_fence(p, xx, x1, tod)
        xx = x1
    if crossing_x is not None:
        level_crossing(p, crossing_x, tod, phase)
    else:
        railway_signal(p, SIGNAL_X, tod)
    for to, kind in NEAR_ZONES[side]:                       # by a road or a yard behind the fence
        if kind in ("houses", "yards"):
            vending_machine(p, to - rng.uniform(20, 60), tod, rng)
            curve_mirror(p, to - rng.uniform(8, 18), tod)
    pole_run(p, rng, tod, 32.0, 11.5, lamp_p=0.35, road=road)
    weeds(p, 0, T, 0.35, tod, rng, density=6, road=road)
    return p.finish(opaque=False)


def build_ground(tod, seed=6406):
    """Ground seen from the window: 4 bands (see GROUND_BANDS), x along the track (32 px per m), rows across."""
    W, H = GROUND["w"], GROUND["h"]
    ppm_x = W / GROUND["tile"]
    rng = np.random.default_rng(seed)
    prng = random.Random(seed)
    img = np.zeros((H, W, 3), np.float32)
    xs = np.arange(W) / ppm_x                       # metres along the tile

    def noise(shape, scale_px, amp):
        """Value noise, seamless along x (the grid wraps), bilinear between grid points."""
        n, w = shape
        gh, gw = max(2, n // scale_px + 2), max(2, w // scale_px)
        g = rng.random((gh, gw)).astype(np.float32)
        fx = np.arange(w) / float(scale_px) % gw
        i0 = np.floor(fx).astype(int) % gw
        i1 = (i0 + 1) % gw
        tx = (fx - np.floor(fx))[None, :]
        fy = np.arange(n) / float(scale_px)
        j0 = np.minimum(np.floor(fy).astype(int), gh - 2)
        ty = (fy - j0)[:, None]
        top = g[j0][:, i0] * (1 - tx) + g[j0][:, i1] * tx
        bot = g[j0 + 1][:, i0] * (1 - tx) + g[j0 + 1][:, i1] * tx
        return ((top * (1 - ty) + bot * ty) - 0.5) * 2 * amp

    def band(name):
        r0, n, z0, z1 = GROUND_BANDS[name]
        zs = z0 + (np.arange(n) + 0.5) / n * (z1 - z0)
        return r0, n, zs

    ballast = np.array((118, 112, 104), np.float32)
    weeds_c = np.array((70, 92, 52), np.float32)
    trough = np.array((168, 166, 160), np.float32)
    soil = np.array((92, 80, 64), np.float32)
    paddy = np.array((76, 110, 58), np.float32)
    lane = np.array((80, 80, 82), np.float32)

    def fill_near(name, other_track):
        r0, n, zs = band(name)
        fine = noise((n, W), 2, 22) + noise((n, W), 7, 12)
        for i, z in enumerate(zs):
            if z < 2.45:
                c = ballast
            elif z < 2.7:
                c = ballast * 0.9 + weeds_c * 0.1
            elif other_track and z < 5.2:
                c = ballast * 0.95
            elif other_track and z < 5.75:
                c = trough
            elif (not other_track) and 2.8 < z < 3.3:
                c = trough
            else:
                c = weeds_c * (0.9 + 0.2 * math.sin(z * 1.7))
            img[r0 + i] = c[None, :] + fine[i][:, None]
        # the other track's concrete sleepers, 2.1 m long, every ~0.6 m along x (53 per 32 m tile so they tile)
        if other_track:
            per = GROUND["tile"] / 53.0
            on_x = (np.mod(xs, per) < 0.24)
            for i, z in enumerate(zs):
                if abs(z - OTHER_TRACK_Z) < 1.05:
                    img[r0 + i][on_x] = np.array((150, 148, 142), np.float32) + fine[i][on_x][:, None] * 0.5
            for i, z in enumerate(zs):            # trough joints every 2 m
                if 5.2 <= z < 5.75:
                    img[r0 + i][np.mod(xs, 2.0) < 0.04] *= 0.7
        else:
            for i, z in enumerate(zs):
                if 2.8 < z < 3.3:
                    img[r0 + i][np.mod(xs, 2.0) < 0.04] *= 0.7

    def fill_far(name, s):
        r0, n, zs = band(name)
        fine = noise((n, W), 3, 18) + noise((n, W), 16, 10)
        # field patches along x: boundaries every 6-20 m, kinds alternate (paddy, soil, weeds, lane)
        kinds = []
        x = 0.0
        while x < GROUND["tile"]:
            w = prng.uniform(6, 20)
            kinds.append((x, x + w, prng.choice([paddy, paddy, weeds_c, soil])))
            x += w
        kinds[-1] = (kinds[-1][0], GROUND["tile"], kinds[-1][2])
        lane_z = prng.uniform(18, 30) if s == "l" else prng.uniform(14, 22)
        for i, z in enumerate(zs):
            row = np.zeros((W, 3), np.float32)
            for a, b, c in kinds:
                m = (xs >= a) & (xs < b)
                row[m] = c
            if abs(z - lane_z) < 1.8:
                row[:] = lane
            img[r0 + i] = row + fine[i][:, None]
            img[r0 + i] *= 0.94 + 0.06 * math.sin(z * 9.0)     # paddy rows: stripes along x, a faint modulation across z

    fill_near("near_l", True)
    fill_far("far_l", "l")
    fill_near("near_r", False)
    fill_far("far_r", "r")
    out = img.copy()
    m = (0.50, 0.44, 0.48) if tod == EVENING else (0.075, 0.085, 0.12)
    out *= np.array(m, np.float32)[None, None, :]
    return Image.fromarray(np.clip(out, 0, 255).round().astype(np.uint8), "RGB")


# ----------------------------------------------------------------------------------------------------- main

SEEDS = {"mid": 6206, "near_l": 6306, "near_r": 6307}


def tile_name(layer, k, tod, phase=0):
    return "scenery_%s_%d%s_%s.png" % (layer, k, "b" if phase else "", tod)


def crossing_tile():
    return int(CROSSING_X // LAYERS["near_r"]["tile"])


def jobs():
    """(layer, file name, function that draws it) of every picture."""
    for tod in (EVENING, NIGHT):
        yield "far", "scenery_far_%s.png" % tod, lambda tod=tod: build_far(tod)
        yield "ground", "scenery_ground_%s.png" % tod, lambda tod=tod: build_ground(tod)
        for k in range(LAYERS["mid"]["tiles"]):
            yield "mid", tile_name("mid", k, tod), lambda tod=tod, k=k: build_mid(tod, k, SEEDS["mid"])
        for side in ("l", "r"):
            lay = "near_" + side
            for k in range(LAYERS[lay]["tiles"]):
                for phase in ((0, 1) if side == "r" and k == crossing_tile() else (0,)):
                    yield lay, tile_name(lay, k, tod, phase), lambda tod=tod, side=side, k=k, phase=phase: build_near(tod, side, k, SEEDS["near_" + side], phase)


def write_json(out):
    meta = {"note": "written by Tools/world/station/scenery.py; read by CarriageBuilder (Assets/Game/Editor/Rail)", "groundY": GROUND_Y,
            "layers": []}
    marks = {"near_l": ("signal", SIGNAL_X), "near_r": ("crossing", CROSSING_X)}
    for k, s in LAYERS.items():
        ppm = s["w"] / s["tile"]
        d = {"id": k, "widthPx": s["w"], "heightPx": s["h"], "metresPerTile": s["tile"], "heightM": s["height"], "y0": s["y0"],
             "alpha": s["alpha"], "groundRow": round((s["y0"] + s["height"] - GROUND_Y) * ppm, 2), "markers": []}
        if "tiles" in s:
            d["tiles"] = [{"evening": tile_name(k, i, EVENING), "night": tile_name(k, i, NIGHT)} for i in range(s["tiles"])]
        else:
            d["evening"], d["night"] = "scenery_%s_evening.png" % k, "scenery_%s_night.png" % k
        if k in marks:
            name, x = marks[k]
            d["markers"].append({"name": name, "tile": int(x // s["tile"]), "u": round(x % s["tile"] / s["tile"], 6)})
        if k == "near_r":                                   # the second picture of the flashing lamps
            t = d["tiles"][crossing_tile()]
            t["eveningB"], t["nightB"] = tile_name(k, crossing_tile(), EVENING, 1), tile_name(k, crossing_tile(), NIGHT, 1)
        meta["layers"].append(d)
    meta["ground"] = {"id": "ground", "evening": "scenery_ground_evening.png", "night": "scenery_ground_night.png",
                      "widthPx": GROUND["w"], "heightPx": GROUND["h"], "metresPerTile": GROUND["tile"],
                      "bands": [{"name": n, "row0": b[0], "rows": b[1], "z0": b[2], "z1": b[3]} for n, b in sorted(GROUND_BANDS.items())],
                      "otherTrackZ": OTHER_TRACK_Z}
    with open(os.path.join(out, "scenery.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, sort_keys=True)
        f.write("\n")
    print("wrote scenery.json")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--preview", default=None, help="also write half-size previews here")
    ap.add_argument("--only", default=None, help="comma-separated layers (far, ground, mid, near_l, near_r); scenery.json is always written")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    only = a.only.split(",") if a.only else None
    for layer, fn, draw in jobs():
        if only and layer not in only:
            continue
        im = draw()
        im.save(os.path.join(a.out, fn), optimize=True)
        if a.preview:
            os.makedirs(a.preview, exist_ok=True)
            im.resize((im.width // 2, im.height // 2), Image.LANCZOS).save(os.path.join(a.preview, fn))
        print("wrote", fn, im.size, im.mode, flush=True)
    write_json(a.out)


if __name__ == "__main__":
    main()
