"""shop_textures.py - picture atlases of the shop rooms behind the glass and of the closed shop fronts (graphics loop r1, ST-9).

Run through buildings_textures.py (tex_shop_goods, tex_shop_shutters). Everything is own drawing (numpy noise, Pillow); all names, prices
and texts are invented, no real brand, no telephone number. Text: Noto Sans / Serif CJK JP (SIL OFL 1.1).

Bldg_ShopGoods     2048 px, packed cells (index Bldg_ShopGoods_index.json: name -> u0, v0, u1, v1), read by blender/shop_rooms.py
Bldg_WallMarks     2048 x 1024 px with alpha: old painted signs, repairs, rust and drip streaks, ivy for blank side walls (ST-13)
Bldg_ShopShutters  2048 px, 4 x 4 cells = one front bay (2.0 x 2.8 m) each: painted and rusty roller shutters, a blind, a curtain, boards
"""
import datetime
import json
import math
import os
import re

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy.spatial import cKDTree

from bldg_tex import common as bt

N = 2048
PAD = 5
CALENDAR_CS = os.path.join(bt.REPO, "Assets", "Iwatsuki", "Scripts", "Transit", "IwCalendar.cs")


def year():
    """The game's year (IwCalendar.StartYear): the wall calendars show its August, like the paper in the café (R2X-3)."""
    with open(CALENDAR_CS, encoding="utf-8") as f:
        return int(re.search(r"StartYear\s*=\s*(\d{4})", f.read()).group(1))


_noise_cache = {}


def _f(path, size):
    return ImageFont.truetype(path, max(4, int(size)), index=bt.JP)


def noise(w, h, cells, seed, octaves=4):
    """Smooth noise 0..1 of any size."""
    r = np.random.default_rng(seed)
    out = np.zeros((h, w)); amp, tot = 1.0, 0.0
    for o in range(octaves):
        c = cells * 2 ** o
        g = (r.random((max(2, int(c * h / max(w, 1)) + 2), int(c) + 2)) * 255).astype(np.uint8)
        im = Image.fromarray(g).resize((w, h), Image.BICUBIC)
        out += amp * np.asarray(im, float) / 255; tot += amp; amp *= 0.5
    return np.clip(out / tot, 0, 1)


def shade(im, amount, cells, seed):
    """Multiplies soft noise into a picture (1 +- amount)."""
    a = np.asarray(im.convert("RGB"), float)
    n = noise(im.width, im.height, cells, seed)[..., None]
    return Image.fromarray(np.clip(a * (1 + amount * (n - 0.5) * 2), 0, 255).astype(np.uint8))


def flat(w, h, c):
    return Image.new("RGB", (w, h), tuple(int(v) for v in c))


def center_text(d, box, text, font_path, size, fill, vertical=False, gap=1.05, fit=True, anchor="mm"):
    """Text centred in box (x0, y0, x1, y1); shrinks to fit; vertical: one character under the other."""
    x0, y0, x1, y1 = box
    if vertical:
        n = len(text)
        s = size
        if fit:
            s = min(size, (y1 - y0) / (n * gap), (x1 - x0) * 1.0)
        f = _f(font_path, s)
        y = (y0 + y1) / 2 - (n - 1) * s * gap / 2
        for ch in text:
            c = {"ー": "｜", "〜": "｜", "(": "︵", ")": "︶"}.get(ch, ch)
            d.text(((x0 + x1) / 2, y), c, font=f, fill=fill, anchor="mm"); y += s * gap
        return s
    s = size
    f = _f(font_path, s)
    if fit:
        w = d.textlength(text, font=f)
        s = min(size, size * (x1 - x0) / max(w, 1), (y1 - y0) * 0.95)
        f = _f(font_path, s)
    d.text(((x0 + x1) / 2, (y0 + y1) / 2), text, font=f, fill=fill, anchor=anchor)
    return s


# =============================================================================================== cells
CELLS = {}          # name -> (w, h, painter(w, h) -> Image); painters draw at 2 x size


def cell(name, w, h):
    def deco(fn):
        CELLS[name] = (w, h, fn)
        return fn
    return deco


def swatch(name, c, amount=0.05, w=32, h=32, cells=3):
    CELLS[name] = (w, h, lambda W, H, c=c, a=amount, k=cells, s=hash_(name): shade(flat(W, H, c), a, k, s))


def hash_(s):
    v = 7
    for ch in s:
        v = (v * 131 + ord(ch)) % 1000003
    return v


for _n, _c in {"white": (232, 230, 224), "offwhite": (214, 206, 188), "black": (22, 20, 20), "lacquer": (38, 20, 18), "gold": (196, 152, 62),
               "metal": (150, 153, 156), "steel": (92, 95, 98), "red": (168, 30, 28), "navy": (34, 44, 84), "green": (62, 104, 70),
               "leaf": (74, 112, 52), "pink": (226, 160, 168), "brown": (104, 70, 44), "cardboard": (176, 138, 92), "skin": (238, 226, 212),
               "orange": (222, 128, 44), "yellow": (226, 188, 74), "blue": (72, 112, 164), "teal": (70, 134, 132), "wood": (150, 108, 66),
               "wood_dark": (74, 50, 34), "grey": (128, 127, 122), "purple": (92, 56, 108), "cream": (226, 208, 168), "paper": (240, 234, 218),
               "dark": (30, 28, 27), "lamp": (255, 250, 238), "lampwarm": (255, 226, 172), "soil": (70, 54, 40)}.items():
    swatch(_n, _c)


def planks(w, h, base, n, seed, horizontal=False):
    r = np.random.default_rng(seed)
    grain = noise(w, h, 3, seed + 1, 5)
    y = np.arange(h)[:, None] / h; x = np.arange(w)[None, :] / w
    along, across = (x, y) if horizontal else (y, x)
    k = np.floor(across * n).astype(int)
    tone = r.uniform(0.86, 1.1, n + 1)[np.clip(k, 0, n)]
    fine = 0.5 + 0.5 * np.sin((across * n * 26 + 5 * grain + 2 * np.sin(along * 7 + k)) * 2.0)
    v = tone * (0.93 + 0.09 * fine) * (0.92 + 0.16 * grain)
    f = across * n - k
    v = np.where((f < 0.02) | (f > 0.985), v * 0.45, v)
    a = np.stack([v * c for c in base], -1)
    return Image.fromarray(np.clip(np.broadcast_to(a, (h, w, 3)), 0, 255).astype(np.uint8))


CELLS["planks_dark"] = (256, 256, lambda w, h: planks(w, h, (92, 62, 42), 5, 11))
CELLS["planks_light"] = (256, 256, lambda w, h: planks(w, h, (186, 146, 98), 5, 12))
CELLS["planks_floor"] = (256, 256, lambda w, h: planks(w, h, (140, 98, 62), 6, 13, True))
CELLS["counter_slats"] = (256, 128, lambda w, h: planks(w, h, (150, 104, 62), 22, 14))


@cell("felt", 256, 256)
def _felt(w, h):
    """Red felt (himosen) of a doll stand, a little darker at the lower edge, fine wool noise."""
    r = np.random.default_rng(21)
    v = 0.93 + 0.14 * (noise(w, h, 5, 22) - 0.5) + 0.05 * (r.random((h, w)) - 0.5)
    v *= np.linspace(1.04, 0.90, h)[:, None]
    return Image.fromarray(np.clip(np.stack([v * 178, v * 26, v * 30], -1), 0, 255).astype(np.uint8))


@cell("tatami", 256, 256)
def _tatami(w, h):
    r = np.random.default_rng(23)
    row = np.repeat(r.uniform(0.92, 1.06, h // 4 + 1), 4)[:h, None]
    v = row * (0.96 + 0.08 * (noise(w, h, 4, 24) - 0.5)) * (1 - 0.10 * (np.arange(w)[None, :] % 16 < 2))
    a = np.stack([v * 178, v * 170, v * 112], -1)
    a[:, :w // 14] = [40, 56, 44]; a[:, -w // 14:] = [40, 56, 44]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


@cell("lino", 256, 256)
def _lino(w, h):
    y, x = np.mgrid[0:h, 0:w]
    k = ((x // (w // 4)) + (y // (h // 4))) % 2
    v = np.where(k, 0.80, 0.70) * (0.94 + 0.12 * (noise(w, h, 6, 25) - 0.5) + 0.02 * np.random.default_rng(1).random((h, w)))
    edge = ((x % (w // 4)) < 2) | ((y % (h // 4)) < 2)
    v = np.where(edge, v * 0.8, v)
    return Image.fromarray(np.clip(np.stack([v * 236, v * 228, v * 208], -1), 0, 255).astype(np.uint8))


@cell("concrete", 128, 128)
def _conc(w, h):
    v = 0.62 + 0.18 * (noise(w, h, 4, 26) - 0.5)
    return Image.fromarray(np.clip(np.stack([v * 255, v * 252, v * 244], -1), 0, 255).astype(np.uint8))


@cell("wallpaper", 256, 256)
def _wallp(w, h):
    v = 0.90 + 0.05 * (noise(w, h, 3, 27) - 0.5)
    st = 0.985 + 0.015 * np.sin(np.arange(w) / w * math.pi * 2 * 16)[None, :]
    v = v * st * np.linspace(0.94, 1.0, h)[:, None]
    return Image.fromarray(np.clip(np.stack([v * 236, v * 222, v * 192], -1), 0, 255).astype(np.uint8))


@cell("juraku", 256, 256)
def _juraku(w, h):
    """Earth plaster of a Japanese room."""
    v = 0.86 + 0.08 * (noise(w, h, 3, 28) - 0.5) + 0.06 * (np.random.default_rng(29).random((h, w)) - 0.5)
    return Image.fromarray(np.clip(np.stack([v * 206, v * 180, v * 132], -1), 0, 255).astype(np.uint8))


@cell("whitewall", 128, 128)
def _whitew(w, h):
    v = 0.92 + 0.05 * (noise(w, h, 3, 30) - 0.5)
    return Image.fromarray(np.clip(np.stack([v * 244, v * 244, v * 238], -1), 0, 255).astype(np.uint8))


@cell("ceiling", 256, 256)
def _ceil(w, h):
    im = flat(w, h, (206, 204, 196)); d = ImageDraw.Draw(im)
    r = np.random.default_rng(31)
    for i in range(2200):
        x, y = r.random(2) * (w, h)
        d.ellipse([x - 1.6, y - 1.6, x + 1.6, y + 1.6], fill=(176, 173, 164))
    for k in range(3):
        d.line([(k * w / 2, 0), (k * w / 2, h)], fill=(150, 148, 140), width=3)
        d.line([(0, k * h / 2), (w, k * h / 2)], fill=(150, 148, 140), width=3)
    return im


@cell("curtain", 256, 256)
def _curt(w, h):
    x = np.arange(w)[None, :] / w
    f = 0.80 + 0.16 * np.sin(x * 2 * math.pi * 9 + 1.6 * np.sin(x * 11)) + 0.05 * np.sin(x * 2 * math.pi * 23)
    v = np.broadcast_to(f, (h, w)) * np.linspace(1.03, 0.92, h)[:, None]
    return Image.fromarray(np.clip(np.stack([v * 214, v * 196, v * 160], -1), 0, 255).astype(np.uint8))


@cell("shoji", 256, 256)
def _shoji(w, h):
    im = shade(flat(w, h, (242, 234, 212)), 0.03, 4, 33); d = ImageDraw.Draw(im)
    for k in range(5):
        d.rectangle([k * w / 4 - 5, 0, k * w / 4 + 5, h], fill=(120, 84, 52))
    for k in range(7):
        d.rectangle([0, k * h / 6 - 4, w, k * h / 6 + 4], fill=(120, 84, 52))
    return im


@cell("goldscreen", 512, 256)
def _gscreen(w, h):
    """Folding screen: gold leaf in squares, an old pine, clouds, small plum blossoms; six leaves."""
    r = np.random.default_rng(35)
    q = h // 5
    y, x = np.mgrid[0:h, 0:w]
    t = r.uniform(0.88, 1.06, (h // q + 2, w // q + 2))[y // q, x // q]
    v = t * (0.95 + 0.12 * (noise(w, h, 7, 36) - 0.5))
    v = np.where(((x % q) < 2) | ((y % q) < 2), v * 0.93, v)
    a = np.stack([v * 214, v * 168, v * 74], -1)
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    trunk = [(w * 0.08, h), (w * 0.14, h * 0.72), (w * 0.23, h * 0.60), (w * 0.30, h * 0.42), (w * 0.43, h * 0.34), (w * 0.58, h * 0.36)]
    for i in range(len(trunk) - 1):
        d.line([trunk[i], trunk[i + 1]], fill=(66, 44, 28), width=int(h * (0.075 - 0.011 * i)))
    for cx, cy, s in ((0.20, 0.50, 0.12), (0.31, 0.30, 0.14), (0.45, 0.24, 0.13), (0.60, 0.30, 0.12), (0.38, 0.46, 0.09), (0.12, 0.66, 0.08)):
        for k in range(5):
            px, py = cx * w + (k - 2) * s * h * 0.32, cy * h + abs(k - 2) * s * h * 0.10
            d.ellipse([px - s * h * 0.42, py - s * h * 0.26, px + s * h * 0.42, py + s * h * 0.22], fill=(44, 78 + 6 * (k % 2), 48))
    for i in range(46):
        px, py = r.uniform(0.62, 0.98) * w, h * (0.55 + 0.35 * r.random())
        s = h * 0.018 * r.uniform(0.7, 1.3)
        for k in range(5):
            aa = k * 2 * math.pi / 5
            d.ellipse([px + math.cos(aa) * s - s * 0.8, py + math.sin(aa) * s - s * 0.8, px + math.cos(aa) * s + s * 0.8, py + math.sin(aa) * s + s * 0.8],
                      fill=(226, 120, 128) if i % 3 else (244, 236, 224))
    d.line([(w * 0.66, h * 0.95), (w * 0.78, h * 0.70), (w * 0.93, h * 0.58)], fill=(74, 48, 32), width=int(h * 0.025))
    for k in range(7):
        d.rectangle([k * w / 6 - 4, 0, k * w / 6 + 4, h], fill=(48, 18, 18))
    d.rectangle([0, 0, w, 8], fill=(48, 18, 18)); d.rectangle([0, h - 8, w, h], fill=(48, 18, 18))
    return im


def kimono(base, accents, seed, motif="flower", hem=None):
    def paint(w, h):
        r = np.random.default_rng(seed)
        im = shade(flat(w, h, base), 0.08, 4, seed); d = ImageDraw.Draw(im)
        for i in range(34):
            x, y = r.random() * w, r.random() * h
            s = w * r.uniform(0.035, 0.085); c = accents[int(r.integers(len(accents)))]
            if motif == "flower":
                for k in range(5):
                    a = k * 2 * math.pi / 5 + i
                    d.ellipse([x + math.cos(a) * s * 0.7 - s * 0.55, y + math.sin(a) * s * 0.7 - s * 0.55, x + math.cos(a) * s * 0.7 + s * 0.55,
                               y + math.sin(a) * s * 0.7 + s * 0.55], fill=c)
                d.ellipse([x - s * 0.3, y - s * 0.3, x + s * 0.3, y + s * 0.3], fill=(236, 206, 110))
            elif motif == "diamond":
                gx, gy = (i % 6 + 0.5) * w / 6, (i // 6 + 0.5) * h / 6
                q = w / 14
                d.polygon([(gx, gy - q), (gx + q, gy), (gx, gy + q), (gx - q, gy)], fill=c)
                d.ellipse([gx - q * 0.4, gy - q * 0.4, gx + q * 0.4, gy + q * 0.4], fill=base)
            else:
                d.arc([x - s * 2, y - s, x + s * 2, y + s], 180, 360, fill=c, width=max(2, int(w * 0.014)))
        if hem:
            for k, c in enumerate(hem):
                y0 = h * (1 - 0.055 * (len(hem) - k))
                d.rectangle([0, y0, w, y0 + h * 0.055], fill=c)
        return im
    return paint


for _n, _p in {"kimono_emperor": kimono((40, 28, 52), [(150, 118, 60), (92, 70, 110)], 41, "diamond", [(230, 226, 214), (196, 150, 60)]),
               "kimono_empress": kimono((184, 40, 44), [(236, 206, 120), (240, 232, 214), (226, 140, 120)], 42, "flower",
                                        [(236, 220, 160), (90, 140, 96), (240, 236, 224), (214, 110, 40), (120, 30, 60)]),
               "kimono_kanjo": kimono((236, 230, 220), [(224, 214, 200), (206, 170, 120)], 43, "wave", [(188, 34, 30)] * 7),
               "kimono_bayashi": kimono((58, 92, 110), [(214, 190, 120), (196, 90, 60)], 44, "diamond", [(222, 208, 170)] * 5),
               "kimono_bayashi2": kimono((104, 116, 58), [(220, 196, 130), (70, 60, 40)], 45, "diamond", [(214, 206, 184)] * 5),
               "kimono_zuijin": kimono((190, 88, 34), [(236, 196, 110), (120, 40, 26)], 46, "diamond", [(236, 230, 214)] * 4),
               "kimono_red": kimono((196, 44, 48), [(244, 232, 214), (240, 190, 90), (232, 150, 160)], 47),
               "kimono_blue": kimono((60, 78, 146), [(238, 232, 224), (224, 150, 160), (150, 180, 220)], 48),
               "kimono_pink": kimono((226, 156, 164), [(248, 240, 232), (196, 60, 70), (240, 210, 130)], 49),
               "kimono_green": kimono((62, 112, 92), [(240, 226, 200), (226, 110, 90), (236, 196, 100)], 50),
               "kimono_purple": kimono((104, 62, 122), [(240, 226, 236), (236, 190, 100), (200, 140, 200)], 51)}.items():
    CELLS[_n] = (192, 192, _p) if _n in ("kimono_emperor", "kimono_empress", "kimono_red", "kimono_blue", "kimono_pink", "kimono_green", "kimono_purple") else (128, 128, _p)


def face(kind):
    """Painted doll face seen from the front (P3, graphics loop r2): white ground (gofun) with soft shade towards the cheeks, brows, eyes, a small red
    mouth. child = Ichimatsu doll with open glass eyes; f, m = court dolls with narrow eyes, the lady with brows high on the forehead."""
    def paint(w, h):
        k = 3; W, H = w * k, h * k
        y, x = np.mgrid[0:H, 0:W]; xx, yy = (x / W - 0.5) * 2, y / H
        v = 1.0 - 0.20 * np.clip(np.abs(xx) - 0.35, 0, 1) ** 1.3 - 0.10 * np.clip(yy - 0.80, 0, 1) * 5 * 0.6
        a = np.stack([v * 246, v * 236 - 5 * np.abs(xx), v * 224 - 12 * np.abs(xx)], -1)
        for s_ in (-1, 1):                                                           # blush
            g = np.exp(-(((xx - s_ * 0.44) / 0.24) ** 2 + ((yy - 0.645) / 0.075) ** 2))[..., None]
            a = a * (1 - 0.20 * g) + np.array([236, 158, 146.0]) * 0.20 * g
        g = np.exp(-((xx / 0.075) ** 2 + ((yy - 0.60) / 0.05) ** 2))[..., None]; a = a * (1 - 0.35 * g) + np.array([255, 250, 242.0]) * 0.35 * g      # nose
        g = np.exp(-((xx / 0.13) ** 2 + ((yy - 0.672) / 0.014) ** 2))[..., None]; a = a * (1 - 0.24 * g) + np.array([186, 140, 126.0]) * 0.24 * g
        im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
        P = lambda u, q: ((0.5 + u / 2) * W, q * H)
        ink, br = (34, 24, 24), (86, 66, 62)
        for s_ in (-1, 1):
            if kind == "child":
                ex, ey, ew, eh = 0.40 * s_, 0.535, 0.150, 0.036
                pts = [P(ex + ew * math.cos(t) * s_, ey - eh * math.sin(t) * (1.0 if math.sin(t) > 0 else 0.62)) for t in np.linspace(0, 2 * math.pi, 40)]
                d.polygon(pts, fill=(250, 248, 244))
                m = Image.new("L", im.size, 0); ImageDraw.Draw(m).polygon(pts, fill=255)
                ir = Image.new("RGB", im.size); q = ImageDraw.Draw(ir); mk = Image.new("L", im.size, 0); qm = ImageDraw.Draw(mk)
                cx, cy = P(ex - 0.012 * s_, ey - 0.004); rr = 0.040 * H
                q.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=(44, 28, 22)); q.ellipse([cx - rr * 0.5, cy - rr * 0.5, cx + rr * 0.5, cy + rr * 0.5], fill=(10, 8, 8))
                q.ellipse([cx - rr * 0.55, cy - rr * 0.75, cx - rr * 0.10, cy - rr * 0.30], fill=(238, 240, 240)); qm.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=255)
                im.paste(ir, (0, 0), Image.fromarray(np.minimum(np.asarray(m), np.asarray(mk)))); d = ImageDraw.Draw(im)
                up = [P(ex + ew * 1.08 * math.cos(t) * s_, ey - eh * 1.10 * math.sin(t)) for t in np.linspace(0.02, math.pi - 0.02, 24)]
                d.line(up, fill=ink, width=int(0.012 * H), joint="curve")
                d.line([P(ex + (t - 0.5) * 0.34 * s_, 0.425 - 0.026 * math.sin(math.pi * min(1, t * 1.1)) + 0.012 * t) for t in np.linspace(0, 1, 16)], fill=br, width=int(0.010 * H), joint="curve")
            else:
                ex, ey, ew = 0.38 * s_, 0.555, 0.165
                lid = [P(ex + (t - 0.5) * 2 * ew * s_, ey - 0.012 * math.sin(math.pi * t) + 0.006 * (1 - t)) for t in np.linspace(0, 1, 20)]
                low = [P(ex + (t - 0.5) * 1.8 * ew * s_, ey + 0.012 * math.sin(math.pi * t) + 0.006 * (1 - t)) for t in np.linspace(0, 1, 20)]
                d.polygon(lid + low[::-1], fill=(238, 232, 226)); c0 = P(ex, ey + 0.001)
                d.ellipse([c0[0] - 0.013 * H, c0[1] - 0.012 * H, c0[0] + 0.013 * H, c0[1] + 0.011 * H], fill=(30, 20, 20))
                d.line(lid, fill=ink, width=int(0.010 * H), joint="curve")
                if kind == "f":
                    g = np.exp(-(((xx - s_ * 0.33) / 0.13) ** 2 + ((yy - 0.325) / 0.022) ** 2)) * 0.62
                    b = np.asarray(im, float); b = b * (1 - g[..., None]) + np.array([92, 82, 82.0]) * g[..., None]
                    im = Image.fromarray(np.clip(b, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
                else:
                    d.line([P(ex + (t - 0.5) * 0.34 * s_, 0.455 - 0.022 * math.sin(math.pi * t) + 0.014 * t) for t in np.linspace(0, 1, 16)], fill=(70, 56, 54), width=int(0.013 * H), joint="curve")
        my, mw = 0.745, 0.115 if kind != "m" else 0.13                                                      # mouth
        red = (188, 44, 40) if kind != "m" else (170, 78, 68)
        d.polygon([P(-mw, my), P(-mw * 0.45, my - 0.017), P(0, my - 0.010), P(mw * 0.45, my - 0.017), P(mw, my), P(mw * 0.5, my + 0.020), P(0, my + 0.026), P(-mw * 0.5, my + 0.020)], fill=red)
        d.line([P(-mw * 0.95, my + 0.001), P(0, my + 0.004), P(mw * 0.95, my + 0.001)], fill=(120, 24, 24), width=max(2, int(0.005 * H)))
        return im.resize((w, h), Image.LANCZOS)
    return paint


for _n in ("child", "f", "m"):
    CELLS["face_" + _n] = (160, 192, face(_n))


@cell("hair", 96, 96)
def _hair(w, h):
    """Black doll hair: fine strands and the ring of light around the crown."""
    y, x = np.mgrid[0:h, 0:w]; yy = y / h
    st = np.asarray(Image.fromarray((np.random.default_rng(61).random((2, w)) * 255).astype(np.uint8)).resize((w, h), Image.BILINEAR), float) / 255
    v = 20 + 16 * st + 58 * np.exp(-((yy - 0.36) / 0.07) ** 2) * (0.35 + 0.9 * st) + 10 * (1 - yy)
    return Image.fromarray(np.clip(np.stack([v * 1.05, v * 0.94, v * 0.94], -1), 0, 255).astype(np.uint8))


@cell("obi", 192, 64)
def _obi(w, h):
    """Brocade sash with its red cord and a white bow in the middle."""
    r = np.random.default_rng(62); im = shade(flat(w, h, (206, 164, 74)), 0.10, 10, 62); d = ImageDraw.Draw(im)
    for i in range(17):
        for j in range(5):
            cx, cy, q = w * (i + 0.5 * (j % 2)) / 16, h * (j + 0.5) / 5, h * 0.085
            c = [(150, 40, 44), (52, 92, 84), (238, 226, 190)][int(r.integers(3))]
            d.polygon([(cx, cy - q), (cx + q, cy), (cx, cy + q), (cx - q, cy)], fill=c)
    d.rectangle([0, 0, w, h * 0.11], fill=(222, 128, 134)); d.rectangle([0, h * 0.90, w, h], fill=(140, 104, 40))
    d.rectangle([0, h * 0.46, w, h * 0.60], fill=(178, 34, 36))
    for i in range(48):
        d.line([(w * i / 48, h * 0.60), (w * (i + 0.7) / 48, h * 0.46)], fill=(222, 96, 84), width=2)
    d.ellipse([w * 0.475, h * 0.40, w * 0.525, h * 0.66], fill=(244, 236, 220)); d.ellipse([w * 0.489, h * 0.46, w * 0.511, h * 0.60], fill=(190, 40, 40))
    return im


@cell("robe_layers", 64, 64)
def _layers(w, h):
    """Edges of the robes worn over each other, from outside to inside."""
    im = flat(w, h, (240, 234, 222)); d = ImageDraw.Draw(im)
    for i, c in enumerate(((190, 40, 42), (244, 238, 226), (226, 150, 70), (244, 238, 226), (96, 146, 100), (244, 238, 226), (214, 120, 140), (244, 238, 226), (110, 74, 128))):
        d.rectangle([0, h * i / 9, w, h * (i + 0.80) / 9], fill=c); d.line([(0, h * (i + 0.80) / 9), (w, h * (i + 0.80) / 9)], fill=(120, 96, 80), width=2)
    return im


@cell("fan", 128, 64)
def _fan(w, h):
    """Open court fan, the pivot at the lower middle; outside it the colour of the robe's shade."""
    im = flat(w, h, (222, 178, 84)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w, h * 0.10], fill=(196, 40, 42))
    for i, (u, v, c) in enumerate(((0.28, 0.36, (196, 60, 60)), (0.40, 0.26, (240, 232, 214)), (0.52, 0.32, (60, 104, 72)), (0.64, 0.26, (196, 60, 60)), (0.74, 0.38, (240, 232, 214)))):
        for k in range(5):
            a = k * 1.2566 + i; q = h * 0.055
            d.ellipse([u * w + math.cos(a) * q - q, v * h + math.sin(a) * q - q, u * w + math.cos(a) * q + q, v * h + math.sin(a) * q + q], fill=c)
    for i in range(13):
        a = math.pi * (i + 0.5) / 13
        d.line([(w / 2, h), (w / 2 + math.cos(a) * w * 0.7, h - math.sin(a) * h * 1.4)], fill=(150, 108, 44), width=2)
    return im


def box_front(label, base, ink, band=None, sub=None, vertical=True):
    def paint(w, h):
        im = shade(flat(w, h, base), 0.05, 3, hash_(label)); d = ImageDraw.Draw(im)
        d.rectangle([2, 2, w - 3, h - 3], outline=tuple(int(c * 0.72) for c in base), width=4)
        if band:
            d.rectangle([w * 0.32, 0, w * 0.68, h], fill=band)
        center_text(d, (w * 0.34, h * 0.08, w * 0.66, h * 0.92) if vertical else (w * 0.1, h * 0.2, w * 0.9, h * 0.7), label, bt.SERIF_B,
                    w * 0.3 if vertical else h * 0.5, ink, vertical)
        if sub:
            center_text(d, (w * 0.1, h * 0.74, w * 0.9, h * 0.92), sub, bt.SANS_R, h * 0.14, ink)
        return im
    return paint


CELLS["box_hina"] = (128, 160, box_front("雛人形", (208, 178, 128), (40, 28, 22)))
CELLS["box_kabuto"] = (128, 160, box_front("兜飾り", (202, 170, 118), (40, 28, 22)))
CELLS["box_ichi"] = (128, 160, box_front("市松人形", (196, 160, 108), (40, 28, 22)))
CELLS["box_gift"] = (128, 96, box_front("御菓子", (238, 226, 206), (120, 30, 30), (232, 206, 176)))
CELLS["box_red"] = (128, 96, box_front("最中", (150, 34, 36), (240, 220, 170)))
CELLS["box_green"] = (128, 96, box_front("羊羹", (52, 78, 56), (236, 224, 184)))
CELLS["box_paper"] = (96, 96, lambda w, h: shade(flat(w, h, (182, 144, 98)), 0.08, 3, 91))


def tag(text, sub=None, base=(248, 244, 232), ink=(40, 34, 32), red=False):
    def paint(w, h):
        im = flat(w, h, base); d = ImageDraw.Draw(im)
        d.rectangle([0, 0, w - 1, h - 1], outline=(150, 40, 36) if red else (120, 110, 96), width=5)
        if sub:
            center_text(d, (8, h * 0.06, w - 8, h * 0.42), sub, bt.SANS_B, h * 0.32, ink)
            center_text(d, (8, h * 0.42, w - 8, h * 0.94), text, bt.SANS_B, h * 0.46, (176, 30, 28))
        else:
            center_text(d, (8, 4, w - 8, h - 4), text, bt.SANS_B, h * 0.6, (176, 30, 28) if red else ink)
        return im
    return paint


for _n, _a in {"tag1": ("¥38,000", "三段飾り"), "tag2": ("¥126,000", "七段飾り"), "tag3": ("¥24,800", "ケース入り"), "tag4": ("¥56,000", "親王飾り"),
               "tag5": ("¥180", "黄梅もなか"), "tag6": ("¥210", "水ようかん"), "tag7": ("¥160", "豆大福"), "tag8": ("¥32,000", "兜飾り")}.items():
    CELLS[_n] = (128, 64, tag(_a[0], _a[1]))
CELLS["plate_open"] = (128, 64, tag("営業中", None, (244, 240, 228), red=True))
CELLS["plate_pull"] = (64, 64, tag("引", None, (240, 238, 230)))


def poster(lines, base, ink, accent, picture=None, seed=1):
    """Shop poster: big lines (text, relative size, colour or None), a coloured field with a simple picture."""
    def paint(w, h):
        im = shade(flat(w, h, base), 0.03, 3, seed); d = ImageDraw.Draw(im)
        y = 0.06
        if picture:
            picture(d, w, h)
        for text, size, col, y in lines:
            center_text(d, (w * 0.06, h * (y - size / 2), w * 0.94, h * (y + size / 2)), text, bt.SANS_B, h * size, col or ink)
        d.rectangle([0, 0, w - 1, h - 1], outline=accent, width=int(w * 0.02))
        return im
    return paint


def _pic_dairi(d, w, h):
    d.ellipse([w * 0.12, h * 0.30, w * 0.88, h * 0.80], fill=(222, 178, 90))
    for cx, c, k in ((0.34, (52, 40, 84), 1), (0.66, (190, 46, 50), 0)):
        d.polygon([(w * (cx - 0.19), h * 0.74), (w * (cx - 0.07), h * 0.52), (w * (cx + 0.07), h * 0.52), (w * (cx + 0.19), h * 0.74)], fill=c)
        d.ellipse([w * (cx - 0.065), h * 0.43, w * (cx + 0.065), h * 0.54], fill=(250, 240, 230))
        d.pieslice([w * (cx - 0.075), h * 0.41, w * (cx + 0.075), h * 0.54], 180, 360, fill=(26, 22, 24))


def _pic_sun(d, w, h):
    d.ellipse([w * 0.58, h * 0.30, w * 0.92, h * 0.55], fill=(240, 150, 60))
    d.rounded_rectangle([w * 0.18, h * 0.38, w * 0.40, h * 0.76], 14, fill=(90, 160, 210))
    d.rectangle([w * 0.24, h * 0.32, w * 0.34, h * 0.39], fill=(236, 240, 244))


def _pic_leaf(d, w, h):
    for k in range(5):
        cx, cy = w * (0.2 + 0.15 * k), h * (0.52 + 0.08 * (k % 2))
        d.ellipse([cx - w * 0.09, cy - h * 0.10, cx + w * 0.09, cy + h * 0.10], fill=(96, 150, 84))
        d.line([(cx, cy - h * 0.09), (cx, cy + h * 0.16)], fill=(60, 100, 60), width=4)


CELLS["poster_hina"] = (192, 256, poster([("ひな人形", 0.15, None, 0.13), ("五月人形", 0.12, None, 0.86), ("ご予約承り中", 0.055, (170, 40, 40), 0.95)],
                                         (248, 236, 214), (150, 30, 34), (170, 60, 50), _pic_dairi, 61))
CELLS["poster_repair"] = (128, 192, poster([("人形修理", 0.17, None, 0.20), ("承ります", 0.14, None, 0.42), ("お顔・お着物", 0.075, (70, 60, 54), 0.64),
                                            ("髪の結い直し", 0.075, (70, 60, 54), 0.76)], (244, 240, 228), (32, 44, 92), (90, 90, 96), None, 62))
CELLS["poster_heat"] = (192, 256, poster([("熱中症に注意", 0.10, None, 0.12), ("水分・塩分を", 0.085, (40, 70, 130), 0.84), ("こまめに", 0.085, (40, 70, 130), 0.93)],
                                         (250, 246, 226), (200, 60, 30), (230, 150, 60), _pic_sun, 63))
CELLS["poster_mask"] = (128, 192, poster([("処方せん", 0.17, None, 0.18), ("受付", 0.22, None, 0.42), ("どこの病院でも", 0.075, (60, 60, 60), 0.70), ("承ります", 0.085, (60, 60, 60), 0.82)],
                                         (240, 248, 242), (24, 120, 84), (40, 140, 100), None, 64))
CELLS["poster_sweet"] = (128, 192, poster([("水ようかん", 0.12, None, 0.13), ("冷えてます", 0.11, (40, 90, 140), 0.88)], (232, 242, 240), (50, 70, 100), (120, 160, 170), _pic_leaf, 65))
CELLS["poster_shop"] = (128, 192, poster([("夏季休業", 0.15, None, 0.16), ("八月十三日〜", 0.085, (60, 56, 50), 0.42), ("十六日まで", 0.085, (60, 56, 50), 0.54), ("店主", 0.08, (60, 56, 50), 0.84)],
                                         (246, 242, 228), (40, 36, 34), (190, 180, 160), None, 66))
CELLS["poster_tatami"] = (128, 192, poster([("畳替え", 0.20, None, 0.18), ("表替え", 0.12, None, 0.44), ("裏返し", 0.12, None, 0.60), ("お見積り無料", 0.085, (150, 40, 36), 0.82)],
                                           (242, 238, 214), (42, 80, 50), (90, 120, 80), None, 67))


@cell("calendar", 128, 192)
def _cal(w, h):
    im = flat(w, h, (246, 243, 234)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w, h * 0.40], fill=(110, 156, 178)); d.polygon([(0, h * 0.4), (w * 0.35, h * 0.16), (w * 0.6, h * 0.4)], fill=(70, 100, 120))
    d.polygon([(w * 0.4, h * 0.4), (w * 0.72, h * 0.22), (w, h * 0.4)], fill=(86, 120, 110))
    center_text(d, (0, h * 0.41, w, h * 0.53), "8月", bt.SANS_B, h * 0.10, (40, 40, 44))
    f = _f(bt.SANS_R, h * 0.055)
    first = (datetime.date(year(), 8, 1).weekday() + 1) % 7         # column of the 1st, Sunday first (August 2025: Friday = 5)
    for i in range(31):
        r, c = divmod(i + first, 7)
        d.text((w * (0.11 + 0.13 * c), h * (0.60 + 0.066 * r)), str(i + 1), font=f, fill=(190, 40, 40) if c == 0 else (50, 50, 54), anchor="mm")
    return im


@cell("clock", 96, 96)
def _clock(w, h):
    im = flat(w, h, (236, 220, 180)); d = ImageDraw.Draw(im)
    d.ellipse([4, 4, w - 5, h - 5], fill=(246, 244, 236), outline=(60, 44, 34), width=10)
    for k in range(12):
        a = k * math.pi / 6
        d.line([(w / 2 + math.sin(a) * w * 0.36, h / 2 - math.cos(a) * h * 0.36), (w / 2 + math.sin(a) * w * 0.41, h / 2 - math.cos(a) * h * 0.41)], fill=(40, 36, 34), width=5)
    for a, l, t in ((6.6 / 12 * 2 * math.pi, 0.22, 8), (36 / 60 * 2 * math.pi, 0.34, 5)):
        d.line([(w / 2, h / 2), (w / 2 + math.sin(a) * w * l, h / 2 - math.cos(a) * h * l)], fill=(30, 28, 28), width=t)
    return im


@cell("certificate", 128, 96)
def _cert(w, h):
    im = flat(w, h, (92, 62, 38)); d = ImageDraw.Draw(im)
    d.rectangle([w * 0.07, h * 0.09, w * 0.93, h * 0.91], fill=(242, 236, 214)); d.rectangle([w * 0.12, h * 0.16, w * 0.88, h * 0.84], outline=(180, 150, 80), width=4)
    center_text(d, (w * 0.2, h * 0.18, w * 0.8, h * 0.42), "賞 状", bt.SERIF_B, h * 0.18, (40, 34, 30))
    for k in range(4):
        d.line([(w * 0.24, h * (0.50 + 0.07 * k)), (w * (0.76 - 0.1 * (k == 3)), h * (0.50 + 0.07 * k))], fill=(110, 100, 90), width=3)
    d.rectangle([w * 0.68, h * 0.68, w * 0.76, h * 0.79], fill=(186, 50, 44))
    return im


# ---------------------------------------------------------------------------------------------- shelves full of goods (pictures on back walls)
RUNS = {}                   # shelf cell -> [(row from the top, x0, x1, upper edge, foot)] of every run of equal packs, 0..1 of the picture: shop_rooms.py builds them as boxes


def _packs(d, x0, x1, yb, hmax, r, palette, texts, wr=(0.05, 0.10), W=1, jars=False, runs=None):
    x = x0
    while x < x1:
        w = W * r.uniform(*wr)
        n = int(r.integers(1, 5))                       # the same goods stand two to four side by side
        hh = hmax * r.uniform(0.5, 0.96); c = palette[int(r.integers(len(palette)))]
        t = texts[int(r.integers(len(texts)))] if texts else ""; xs = x
        for k in range(n):
            if x + w > x1:
                return
            if runs is not None:
                if k == 0:
                    runs.append(None)
                runs[-1] = (xs, x + w * 0.94, yb - hh, yb)
            cc = tuple(int(v * r.uniform(0.92, 1.03)) for v in c)
            if jars:
                d.rounded_rectangle([x, yb - hh * 0.86, x + w * 0.92, yb], w * 0.16, fill=cc)
                d.rectangle([x + w * 0.26, yb - hh, x + w * 0.66, yb - hh * 0.84], fill=tuple(int(v * 0.6) for v in cc))
                d.rectangle([x + w * 0.08, yb - hh * 0.56, x + w * 0.84, yb - hh * 0.22], fill=(232, 224, 200))
            else:
                d.rectangle([x, yb - hh, x + w * 0.94, yb], fill=cc)
                lc = tuple(int(255 - (255 - v) * 0.35) for v in cc) if sum(cc) < 420 else tuple(int(v * 0.55) for v in cc)
                d.rectangle([x + w * 0.08, yb - hh * 0.36, x + w * 0.86, yb - hh * 0.24], fill=lc)
                if t and w > 26:
                    center_text(d, (x + w * 0.08, yb - hh * 0.92, x + w * 0.86, yb - hh * 0.42), t, bt.SANS_B, hh * 0.34, lc, vertical=hh > w * 1.6)
            x += w
        x += W * r.uniform(0.004, 0.02)


def shelf_picture(rows, back, board, palette, texts, seed, wr=(0.05, 0.10), jars=False, tags=True, name=None):
    def paint(w, h):
        r = np.random.default_rng(seed); out = RUNS.setdefault(name, []) if name else None; del (out or [])[:]
        im = shade(flat(w, h, back), 0.06, 3, seed); d = ImageDraw.Draw(im)
        rh = h / rows
        for k in range(rows):
            yb = rh * (k + 1) - rh * 0.13
            d.rectangle([0, rh * k, w, rh * k + rh * 0.16], fill=tuple(int(v * 0.62) for v in back))    # shadow under the board above
            q = []; _packs(d, w * 0.012, w * 0.988, yb, rh * 0.76, r, palette, texts, wr, w, jars, q)
            if out is not None:
                out += [(k, x0 / w, x1 / w, y0 / h, y1 / h) for x0, x1, y0, y1 in q]
            d.rectangle([0, yb, w, yb + rh * 0.13], fill=board)
            d.rectangle([0, yb + rh * 0.105, w, yb + rh * 0.13], fill=tuple(int(v * 0.6) for v in board))
            if tags:
                x = w * 0.03
                while x < w * 0.95:
                    d.rectangle([x, yb + rh * 0.015, x + w * 0.035, yb + rh * 0.095], fill=(248, 236, 170) if r.random() < 0.4 else (244, 242, 234))
                    x += w * r.uniform(0.07, 0.13)
        return im
    return paint


MED = [(236, 236, 232), (206, 60, 52), (60, 116, 176), (238, 196, 70), (78, 150, 110), (228, 226, 214), (222, 130, 60), (170, 196, 214), (240, 238, 226)]
CELLS["shelf_medicine"] = (512, 384, shelf_picture(5, (214, 218, 214), (238, 238, 234), MED, ["かぜ", "胃腸", "目薬", "漢方", "湿布", "のど", "栄養", "消毒", "鼻炎"], 71, (0.045, 0.085), name="shelf_medicine"))
CELLS["shelf_drug2"] = (256, 384, shelf_picture(6, (208, 214, 212), (236, 236, 232), MED, ["洗顔", "絆創膏", "歯", "石けん", "綿", "日用"], 72, (0.08, 0.16), name="shelf_drug2"))
CELLS["shelf_gift"] = (512, 256, shelf_picture(3, (150, 112, 74), (112, 76, 46), [(238, 226, 206), (150, 34, 36), (52, 78, 56), (214, 188, 140), (92, 56, 84), (232, 214, 170)],
                                               ["最中", "羊羹", "煎餅", "饅頭", "落雁", "銘菓"], 73, (0.07, 0.13), name="shelf_gift"))
CELLS["shelf_bottles"] = (512, 256, shelf_picture(3, (96, 66, 46), (68, 44, 30), [(60, 90, 60), (120, 70, 36), (52, 60, 96), (176, 150, 96), (40, 40, 44), (150, 160, 150)], None, 74,
                                                  (0.022, 0.034), True, False))
CELLS["shelf_boxes"] = (512, 256, shelf_picture(2, (142, 112, 80), (104, 74, 48), [(208, 178, 128), (202, 170, 118), (196, 160, 108), (214, 188, 140), (180, 146, 98)],
                                                ["雛", "兜", "御所", "官女", "親王", "市松", "五月", "木目込"], 76, (0.08, 0.12), False, False, name="shelf_boxes"))


@cell("shelf_books", 256, 256)
def _files(w, h):
    """Office shelf (estate agent, offices, the clinic's desk): lever arch files of one height in a few sober colours, each with its label and finger ring, a
    leaning one at the end of a run, archive boxes, lying papers, gaps. The rows of bright bars that stood here made seven shops look like one (FIX4)."""
    r = np.random.default_rng(75)
    im = shade(flat(w, h, (104, 104, 100)), 0.05, 3, 75); d = ImageDraw.Draw(im); rh = h / 3
    kinds = [(196, 200, 202), (92, 112, 138), (214, 210, 198), (70, 84, 80), (150, 160, 164), (58, 66, 88)]
    for k in range(3):
        yb = rh * (k + 1) - rh * 0.09; top = yb - rh * 0.74
        d.rectangle([0, rh * k, w, rh * k + rh * 0.12], fill=(62, 62, 60))
        x = w * 0.012
        while x < w * 0.97:
            u = r.random()
            if u < 0.16:                                              # an archive box, or papers lying flat
                bw = w * r.uniform(0.13, 0.17)
                if x + bw > w * 0.985:
                    break
                if r.random() < 0.6:
                    d.rectangle([x, yb - rh * 0.50, x + bw, yb], fill=(172, 146, 108)); d.rectangle([x, yb - rh * 0.50, x + bw, yb - rh * 0.40], fill=(154, 128, 92))
                    d.rectangle([x + bw * 0.24, yb - rh * 0.30, x + bw * 0.76, yb - rh * 0.14], fill=(228, 224, 212))
                else:
                    for q in range(5):
                        o = bw * r.uniform(0, 0.06); d.rectangle([x + o, yb - rh * 0.05 * (q + 1), x + bw - o, yb - rh * 0.05 * q - 1], fill=tuple(int(v * r.uniform(0.86, 1.0)) for v in (226, 222, 210)))
                x += bw + w * r.uniform(0.01, 0.04); continue
            c = kinds[int(r.integers(len(kinds)))]; fw = w * r.uniform(0.036, 0.050)
            for q in range(int(r.integers(3, 9))):
                if x + fw > w * 0.985:
                    break
                s1 = r.uniform(0.92, 1.03); cc = tuple(int(v * s1) for v in c)
                d.rectangle([x, top, x + fw - 2, yb], fill=cc); d.line([x + fw - 2, top, x + fw - 2, yb], fill=tuple(int(v * 0.55) for v in cc), width=2)
                d.rectangle([x + fw * 0.20, top + rh * 0.09, x + fw * 0.76, top + rh * 0.36], fill=(236, 234, 226))
                for s in range(2):
                    d.line([x + fw * 0.30, top + rh * (0.16 + 0.08 * s), x + fw * 0.66, top + rh * (0.16 + 0.08 * s)], fill=(120, 120, 122), width=2)
                e = fw * 0.17; d.ellipse([x + fw * 0.48 - e, yb - rh * 0.17 - e, x + fw * 0.48 + e, yb - rh * 0.17 + e], fill=(40, 40, 42), outline=(176, 178, 180), width=2)
                x += fw
            if r.random() < 0.55 and x + fw * 1.9 < w * 0.985:        # the last one leans
                d.polygon([(x + 2, yb), (x + fw, yb), (x + fw * 1.75, top + rh * 0.05), (x + fw * 0.80, top + rh * 0.01)], fill=tuple(int(v * 0.86) for v in c)); x += fw * 1.8
            x += w * (r.uniform(0.0, 0.02) if r.random() < 0.6 else r.uniform(0.05, 0.12))
        d.rectangle([0, yb, w, yb + rh * 0.09], fill=(150, 152, 150)); d.rectangle([0, yb + rh * 0.07, w, yb + rh * 0.09], fill=(86, 88, 86))
    return im


# What hangs in the estate agent's window: kind of sheet -> prices that belong to it, as they are asked around a small town station north of Tokyo in 2025
# (rent per month, sale prices for a plot of 100-150 m2 or an older house). Invented, no agency and no address (R2X-4).
LISTINGS = [("貸家", ["6.8万円", "7.5万円", "8.2万円"]), ("売地", ["980万円", "1,280万円", "1,580万円"]), ("アパート", ["4.6万円", "5.4万円", "6.3万円"]),
            ("店舗", ["8.8万円", "11万円", "13.2万円"]), ("駐車場", ["5,500円", "6,600円", "7,000円"]), ("中古戸建", ["1,380万円", "1,780万円", "2,180万円"])]


@cell("listings", 512, 256)
def _listings(w, h):
    """Estate agent's window: rows of property sheets with a floor plan, a price, two lines."""
    r = np.random.default_rng(81)
    im = flat(w, h, (206, 212, 214)); d = ImageDraw.Draw(im)
    cols, rows = 8, 3
    for i in range(cols * rows):
        c, k = i % cols, i // cols
        if r.random() < 0.10:
            continue
        x0, y0 = (c + 0.07) * w / cols, (k + 0.06) * h / rows
        x1, y1 = (c + 0.93) * w / cols, (k + 0.94) * h / rows
        hw, hh = x1 - x0, y1 - y0
        head_c = [(34, 92, 160), (196, 50, 44), (30, 130, 90), (220, 140, 40)][int(r.integers(4))]
        d.rectangle([x0, y0, x1, y1], fill=(250, 249, 244)); d.rectangle([x0, y0, x1, y0 + hh * 0.20], fill=head_c)
        kind, prices = LISTINGS[int(r.integers(len(LISTINGS)))]
        center_text(d, (x0, y0, x1, y0 + hh * 0.2), kind, bt.SANS_B, hh * 0.15, (255, 255, 255))
        px0, py0, px1, py1 = x0 + hw * 0.10, y0 + hh * 0.25, x0 + hw * 0.62, y0 + hh * 0.66
        d.rectangle([px0, py0, px1, py1], outline=(70, 70, 74), width=3)
        mx, my = px0 + (px1 - px0) * r.uniform(0.35, 0.65), py0 + (py1 - py0) * r.uniform(0.35, 0.65)
        d.line([(mx, py0), (mx, py1)], fill=(70, 70, 74), width=3); d.line([(px0, my), (px1, my)], fill=(70, 70, 74), width=3)
        d.rectangle([mx + 3, my + 3, px1 - 3, py1 - 3], fill=(206, 222, 190))
        for q in range(3):
            d.rectangle([x0 + hw * 0.67, y0 + hh * (0.28 + 0.12 * q), x0 + hw * 0.92, y0 + hh * (0.32 + 0.12 * q)], fill=(150, 150, 150))
        center_text(d, (x0 + 4, y0 + hh * 0.70, x1 - 4, y0 + hh * 0.95), prices[int(r.integers(6)) % len(prices)], bt.SANS_B, hh * 0.18, (196, 36, 32))
    return im


@cell("menu_board", 192, 256)
def _menu(w, h):
    im = shade(flat(w, h, (52, 62, 54)), 0.10, 4, 82); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w - 1, h - 1], outline=(120, 82, 50), width=14)
    center_text(d, (0, h * 0.05, w, h * 0.17), "お品書き", bt.SERIF_B, h * 0.09, (238, 232, 214))
    for i, (a, b) in enumerate((("ブレンド", "420"), ("紅茶", "420"), ("クリームソーダ", "580"), ("ナポリタン", "780"), ("たまごサンド", "620"), ("プリン", "450"))):
        y = h * (0.25 + 0.115 * i)
        f = _f(bt.SANS_R, h * 0.062)
        d.text((w * 0.11, y), a, font=f, fill=(232, 228, 210), anchor="lm"); d.text((w * 0.89, y), b, font=f, fill=(238, 206, 130), anchor="rm")
    return im


@cell("menu_strips", 384, 96)
def _strips(w, h):
    im = shade(flat(w, h, (196, 168, 118)), 0.05, 5, 83); d = ImageDraw.Draw(im)
    items = ["もりそば", "かけそば", "たぬき", "きつね", "天ざる", "かつ丼", "親子丼", "焼魚", "冷奴", "枝豆", "瓶ビール"]
    for i, t in enumerate(items):
        x0 = w * (0.012 + i / len(items)); x1 = x0 + w / len(items) * 0.80
        d.rectangle([x0, h * 0.05, x1, h * 0.95], fill=(248, 242, 222))
        center_text(d, (x0, h * 0.10, x1, h * 0.90), t, bt.SERIF_B, w * 0.052, (176, 34, 30) if i % 4 == 3 else (36, 30, 30), True)
    return im


@cell("sweets_tray", 256, 96)
def _tray(w, h):
    """Glass case front: three trays of sweets seen from the front, price cards."""
    r = np.random.default_rng(84)
    im = flat(w, h, (212, 196, 164)); d = ImageDraw.Draw(im)
    kinds = [((236, 206, 200), 0.9), ((92, 60, 44), 0.8), ((206, 218, 170), 0.9), ((244, 236, 220), 1.0), ((196, 120, 60), 0.85), ((120, 44, 50), 0.8)]
    for k in range(2):
        yb = h * (0.46 + 0.50 * k)
        d.rectangle([0, yb, w, yb + h * 0.05], fill=(120, 84, 56))
        x = w * 0.01
        while x < w * 0.97:
            c, s = kinds[int(r.integers(len(kinds)))]
            for q in range(4):
                e = h * 0.17 * s
                d.ellipse([x, yb - e * 1.1, x + e * 1.35, yb + 2], fill=tuple(int(v * r.uniform(0.94, 1.02)) for v in c))
                d.ellipse([x + e * 0.3, yb - e * 1.0, x + e * 0.8, yb - e * 0.7], fill=tuple(min(255, int(v * 1.12) + 8) for v in c))
                x += e * 1.42
            d.rectangle([x - h * 0.30, yb - h * 0.02, x - h * 0.02, yb + h * 0.12], fill=(248, 246, 236))
            x += h * 0.06
    return im


@cell("doorway", 192, 384)
def _doorway(w, h):
    """Way to the back room: dark, a half curtain (noren), a step."""
    im = flat(w, h, (34, 28, 24)); d = ImageDraw.Draw(im)
    a = np.asarray(im, float); y = np.linspace(0, 1, h)[:, None, None]
    im = Image.fromarray(np.clip(a * (0.7 + 0.9 * y), 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    d.rectangle([w * 0.62, h * 0.30, w * 0.92, h * 0.86], fill=(74, 58, 42))
    d.rectangle([w * 0.66, h * 0.34, w * 0.88, h * 0.60], fill=(96, 78, 56))
    d.rectangle([0, h * 0.90, w, h], fill=(96, 66, 42))
    for k in range(3):
        x0, x1 = w * (0.09 + 0.277 * k), w * (0.09 + 0.277 * k + 0.262)
        d.rectangle([x0, h * 0.05, x1, h * 0.42], fill=(48, 62, 96) if k != 1 else (52, 66, 102))
        d.line([(x0, h * 0.05), (x0, h * 0.42)], fill=(30, 40, 66), width=5)
    d.ellipse([w * 0.40, h * 0.16, w * 0.60, h * 0.26], outline=(226, 224, 214), width=8)
    for r_ in ([0, 0, w * 0.07, h], [w * 0.93, 0, w, h], [0, 0, w, h * 0.04]):
        d.rectangle(r_, fill=(104, 72, 46))
    return im


def noren(text, base, ink, crest=None, panels=4):
    """Shop curtain over the door: slits, soft folds, name across the panels."""
    def paint(w, h):
        x = np.arange(w)[None, :] / w
        f = 0.94 + 0.07 * np.sin(x * 2 * math.pi * panels * 1.5 + 0.7) + 0.03 * np.sin(x * 2 * math.pi * panels * 4)
        a = np.stack([np.broadcast_to(f, (h, w)) * c for c in base], -1)
        im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
        n = len(text)
        for i, ch in enumerate(text):
            center_text(d, (w * i / n, h * 0.12, w * (i + 1) / n, h * 0.9), ch, bt.SERIF_B, min(h * 0.62, w / n * 0.82), ink)
        for k in range(1, panels):
            d.line([(w * k / panels, h * 0.16), (w * k / panels, h)], fill=tuple(int(c * 0.35) for c in base), width=7)
        d.rectangle([0, 0, w, h * 0.07], fill=tuple(int(c * 0.6) for c in base))
        return im
    return paint


CELLS["noren_navy"] = (384, 128, noren("ひな人形", (40, 52, 92), (236, 232, 220)))
CELLS["noren_kobai"] = (384, 128, noren("御菓子", (150, 44, 60), (246, 236, 214), panels=3))
CELLS["noren_soba"] = (384, 128, noren("手打そば", (44, 58, 86), (240, 236, 224)))
CELLS["noren_plain"] = (384, 128, noren("商い中", (104, 84, 60), (242, 234, 214), panels=3))


@cell("doll_kokeshi", 128, 128)
def _kok(w, h):
    im = flat(w, h, (222, 188, 130)); d = ImageDraw.Draw(im)
    for k in range(6):
        d.rectangle([0, h * (0.1 + 0.15 * k), w, h * (0.13 + 0.15 * k)], fill=(176, 40, 34) if k % 2 else (40, 34, 32))
    return im


@cell("cushion", 128, 128)
def _cush(w, h):
    im = shade(flat(w, h, (132, 46, 44)), 0.08, 3, 85); d = ImageDraw.Draw(im)
    for k in range(7):
        for j in range(7):
            d.ellipse([w * (k + 0.4) / 7, h * (j + 0.4) / 7, w * (k + 0.6) / 7, h * (j + 0.6) / 7], fill=(204, 160, 90))
    return im


@cell("tatami_edge", 256, 64)
def _tedge(w, h):
    """Stack of tatami seen from the side."""
    im = flat(w, h, (150, 138, 90)); d = ImageDraw.Draw(im)
    for k in range(6):
        y = h * k / 6
        d.rectangle([0, y, w, y + h * 0.045], fill=(60, 72, 46)); d.rectangle([0, y + h * 0.12, w, y + h * 0.16], fill=(176, 164, 116))
    return shade(im, 0.08, 8, 86)


@cell("blind", 256, 256)
def _blind(w, h):
    y = np.arange(h)[:, None]
    v = np.where(y % 16 < 3, 0.62, 0.92 - 0.012 * (y % 16)) * np.ones((1, w)) * (0.98 + 0.04 * (noise(w, h, 3, 87) - 0.5))
    a = np.stack([v * 226, v * 226, v * 214], -1); a[:, int(w * 0.24):int(w * 0.25)] *= 0.8; a[:, int(w * 0.76):int(w * 0.77)] *= 0.8
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


@cell("vending_can", 256, 64)
def _cans(w, h):
    r = np.random.default_rng(88); im = flat(w, h, (226, 230, 232)); d = ImageDraw.Draw(im)
    pal = [(180, 40, 36), (40, 90, 150), (232, 190, 60), (60, 130, 90), (90, 60, 44), (238, 238, 232)]
    n = 16
    for i in range(n):
        c = pal[int(r.integers(len(pal)))]; x0 = w * (i + 0.12) / n; x1 = w * (i + 0.88) / n
        d.rounded_rectangle([x0, h * 0.12, x1, h * 0.94], 6, fill=c); d.rectangle([x0, h * 0.12, x1, h * 0.2], fill=(196, 198, 200))
        d.rectangle([x0, h * 0.42, x1, h * 0.62], fill=tuple(int(255 - (255 - v) * 0.4) for v in c))
    return im


def pack():
    """Shelf packing, tall cells first; returns name -> (x, y, w, h) in atlas pixels."""
    items = sorted(CELLS.items(), key=lambda kv: (-kv[1][1], -kv[1][0], kv[0]))
    pos, x, y, rowh = {}, 0, 0, 0
    for name, (w, h, _) in items:
        W, H = w + 2 * PAD, h + 2 * PAD
        if x + W > N:
            x, y, rowh = 0, y + rowh, 0
        assert y + H <= N, ("atlas full", name)
        pos[name] = (x + PAD, y + PAD, w, h)
        x += W; rowh = max(rowh, H)
    bt.log("ShopGoods: atlas used to row", y + rowh, "of", N)
    return pos


def tex_shop_goods():
    pos = pack()
    atlas = np.zeros((N, N, 3), np.uint8) + 60
    index = {}
    for name, (x, y, w, h) in pos.items():
        im = CELLS[name][2](w * 2, h * 2).convert("RGB").resize((w, h), Image.LANCZOS)
        a = np.pad(np.asarray(im), ((PAD, PAD), (PAD, PAD), (0, 0)), mode="edge")
        atlas[y - PAD:y + h + PAD, x - PAD:x + w + PAD] = a
        e = 1.0
        index[name] = [round((x + e) / N, 6), round(1 - (y + h - e) / N, 6), round((x + w - e) / N, 6), round(1 - (y + e) / N, 6)]
        for i, (k, x0, x1, y0, y1) in enumerate(RUNS.get(name, ())):               # "shelf_medicine#2.03": third row from the top, fourth run
            index[f"{name}#{k}.{i:02d}"] = [round((x + x0 * w + 0.4) / N, 6), round(1 - (y + y1 * h - 0.4) / N, 6), round((x + x1 * w - 0.6) / N, 6), round(1 - (y + y0 * h + 0.4) / N, 6)]
    d = os.path.join(bt.TEX, "Bldg_ShopGoods")
    os.makedirs(d, exist_ok=True)
    Image.fromarray(atlas).save(os.path.join(d, "Bldg_ShopGoods_Color.png"), optimize=True)
    with open(os.path.join(d, "Bldg_ShopGoods_index.json"), "w", encoding="utf-8") as f:
        json.dump(index, f, indent=0, sort_keys=True); f.write("\n")


# =============================================================================================== closed fronts (night)
SHUT_CELLS = ["suika", "kyujudo", "hinatado", "chihagi",
              "obaido", "hibari", "tsukishiro", "arai",
              "kaneko", "grey", "grey_rust", "cream",
              "green", "blue_dent", "blind", "curtain"]


def _slats(w, h, base, seed, pitch=13.7, rust=0.3, dirt=0.5, fade=0.0):
    """Roller shutter 2.0 x 2.8 m: slats 75 mm, bottom rail, rust from the slat edges and the foot, faded paint, grime."""
    y, x = np.mgrid[0:h, 0:w]
    f = (y % pitch) / pitch
    prof = 0.90 + 0.13 * np.sin(f * math.pi) - 0.34 * (f > 0.90)
    big, mid, fine = noise(w, h, 3, seed), noise(w, h, 9, seed + 1), noise(w, h, 40, seed + 2, 3)
    v = prof * (0.94 + 0.10 * (big - 0.5) + 0.08 * (fine - 0.5))
    a = np.stack([v * c for c in base], -1)
    g = np.array([150, 150, 146.0])
    a = a * (1 - fade * big[..., None]) + g * prof[..., None] * fade * big[..., None]
    yy = y / h
    foot = np.clip((yy - 0.72) / 0.28, 0, 1) ** 1.6
    rm = np.clip((mid * 0.6 + fine * 0.5 + foot * 0.55 - (1.02 - rust * 0.55)) * 4.0, 0, 1) * (0.55 + 0.45 * (f > 0.6))
    a = a * (1 - rm[..., None] * 0.85) + np.array([104, 58, 32.0]) * (0.8 + 0.4 * fine[..., None]) * rm[..., None] * 0.85
    col = np.clip((noise(w, 4, 26, seed + 3, 3)[0] - 0.56) * 4, 0, 1)[None, :]
    st = col * np.clip(yy * 1.2, 0.1, 1) * (0.6 + 0.6 * mid)
    a *= (1 - 0.30 * dirt * st)[..., None]
    a *= (1 - 0.30 * dirt * foot * (0.5 + mid))[..., None]
    a *= (0.80 + 0.20 * np.clip(yy * 7, 0, 1))[..., None]                 # shadow under the head box
    k = int(h * 0.975)
    a[k:] = np.array([92, 92, 90.0]) * (0.9 + 0.2 * fine[k:, :, None])
    a[k - 3:k] *= 0.4
    return np.clip(a, 0, 255)


def _painted(w, h, base, ink, name, lines, seed, frame=True, pic=None, rust=0.25):
    a = _slats(w, h, base, seed, rust=rust)
    lay = Image.new("L", (w, h), 0); d = ImageDraw.Draw(lay)
    if frame:
        d.rounded_rectangle([w * 0.07, h * 0.18, w * 0.93, h * 0.74], 26, outline=255, width=6)
    if pic:
        pic(d, w, h)
    y0 = 0.22
    n = len(name)
    if n <= 4:
        center_text(d, (w * 0.10, h * y0, w * 0.90, h * 0.42), name, bt.SERIF_B, h * 0.17, 255)
    else:
        k = (n + 1) // 2 if " " not in name else name.index(" ")
        center_text(d, (w * 0.12, h * y0, w * 0.88, h * 0.33), name[:k].strip(), bt.SERIF_B, h * 0.12, 255)
        center_text(d, (w * 0.12, h * 0.34, w * 0.88, h * 0.46), name[k:].strip(), bt.SERIF_B, h * 0.12, 255)
    for i, t in enumerate(lines):
        center_text(d, (w * 0.13, h * (0.505 + 0.065 * i), w * 0.87, h * (0.56 + 0.065 * i)), t, bt.SANS_B, h * 0.044, 255)
    r = noise(w, h, 24, seed + 9, 4); f = (np.arange(h)[:, None] % 13.7) / 13.7
    m = np.asarray(lay, float) / 255 * np.clip((r - 0.24) * 6, 0.25, 1) * (1 - 0.35 * (f > 0.88))
    lit = a.mean(-1, keepdims=True) / (sum(base) / 3)
    return np.clip(a * (1 - m[..., None] * 0.88) + np.array(ink, float) * lit * m[..., None] * 0.88, 0, 255)


def _pic_flower(d, w, h):
    for cx, cy, s in ((0.20, 0.86, 0.09), (0.38, 0.90, 0.07), (0.80, 0.86, 0.10)):
        for k in range(5):
            a = k * 2 * math.pi / 5 - math.pi / 2
            d.ellipse([cx * w + math.cos(a) * s * w * 0.6 - s * w * 0.42, cy * h + math.sin(a) * s * w * 0.6 - s * w * 0.42,
                       cx * w + math.cos(a) * s * w * 0.6 + s * w * 0.42, cy * h + math.sin(a) * s * w * 0.6 + s * w * 0.42], fill=210)


def tex_shop_shutters():
    """Closed state of the shop panes (material IW_Bldg_ShopPane_Night and the other night entries)."""
    c = N // 4
    S = 2
    w = h = c * S
    H = {"suika": lambda: _painted(w, h, (196, 190, 172), (128, 32, 38), "人形の 翠華", ["午前十時〜午後六時", "定休日 水曜日", "人形修理 承ります"], 201, pic=_pic_flower),
         "kyujudo": lambda: _painted(w, h, (150, 158, 150), (30, 46, 40), "久寿堂", ["雛人形・五月人形", "午前十時〜午後六時半", "定休日 水曜日"], 202, rust=0.4),
         "hinatado": lambda: _painted(w, h, (206, 178, 120), (120, 40, 30), "ひなた堂", ["人形・ケース・小物", "午前十時〜午後七時", "定休日 火曜日"], 203, pic=_pic_flower, rust=0.2),
         "chihagi": lambda: _painted(w, h, (112, 104, 96), (222, 212, 190), "千 萩", ["人形工房", "見学は店主まで"], 204, frame=False, rust=0.5),
         "obaido": lambda: _painted(w, h, (212, 200, 170), (150, 90, 24), "黄梅堂", ["和菓子・お赤飯", "午前九時〜午後六時", "定休日 月曜日"], 205, pic=_pic_flower, rust=0.25),
         "hibari": lambda: _painted(w, h, (168, 196, 180), (24, 96, 70), "ひばり堂 薬局", ["処方せん受付", "午前九時〜午後七時", "日曜・祝日 休"], 206, rust=0.2),
         "tsukishiro": lambda: _painted(w, h, (186, 194, 202), (28, 62, 120), "つきしろ 不動産", ["賃貸・売買・管理", "定休日 水曜日"], 207, rust=0.15),
         "arai": lambda: _painted(w, h, (146, 146, 138), (36, 66, 42), "荒井畳店", ["畳・襖・障子", "日曜 休"], 208, rust=0.55),
         "kaneko": lambda: _painted(w, h, (122, 60, 48), (232, 214, 170), "かねこ", ["麺 処", "昼 十一時〜 夜 五時〜", "定休日 木曜日"], 209, rust=0.4),
         "grey": lambda: _slats(w, h, (176, 178, 176), 210, rust=0.1),
         "grey_rust": lambda: _slats(w, h, (150, 150, 144), 211, rust=0.75, dirt=1.0),
         "cream": lambda: _slats(w, h, (204, 192, 160), 212, rust=0.3, dirt=0.8),
         "green": lambda: _slats(w, h, (146, 178, 160), 213, rust=0.4, dirt=0.8, fade=0.5),
         "blue_dent": lambda: _slats(w, h, (104, 124, 148), 214, rust=0.35, dirt=0.7, fade=0.6)}
    atlas = np.zeros((N, N, 3), np.uint8); hgt = np.zeros((N, N))
    y = np.arange(c)
    prof = np.sin((y % (13.7 / S)) / (13.7 / S) * math.pi) ** 0.6
    for i, name in enumerate(SHUT_CELLS):
        cx, cy = (i % 4) * c, (i // 4) * c
        if name in H:
            a = H[name]()
            hgt[cy:cy + c, cx:cx + c] = prof[:, None]
        else:                                                      # behind dark glass: roller blind, drawn curtain
            src = _blind(w, h) if name == "blind" else _curt(w, h)
            a = np.asarray(src, float) * (0.46 if name == "blind" else 0.40) * np.linspace(0.75, 1.0, h)[:, None, None]
            a = a * np.array([0.90, 0.98, 1.04])
        im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize((c, c), Image.LANCZOS)
        atlas[cy:cy + c, cx:cx + c] = np.asarray(im)
    bt.save("ShopShutters", Image.fromarray(atlas), bt.normal_from_height(hgt, 1.2))
    p = os.path.join(bt.TEX, "Bldg_ShopShutters", "Bldg_ShopShutters_Normal.png")          # slats only change downwards: 256 wide loses nothing (FR-254)
    Image.open(p).resize((256, N), Image.BOX).save(p, optimize=True)


# =============================================================================================== picture fronts (no room behind them)
def closed_fronts(n):
    """2 x 2 dark fronts: blind, half curtain with a table lamp off, counter and chairs, plants against a dark room."""
    h = n // 2; S = 2; H = h * S
    im = Image.new("RGB", (n, n))

    def dark(c, k):
        return Image.fromarray(np.clip(np.asarray(c, float) * k, 0, 255).astype(np.uint8))

    def room(seed):
        y = np.linspace(0, 1, H)[:, None, None]
        a = np.array([58, 56, 52.0]) * (1.15 - 0.55 * y) * np.ones((H, H, 1))
        q = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(q)
        d.rectangle([0, int(H * 0.86), H, H], fill=(38, 34, 30))
        q.paste(dark(CELLS[("shelf_books", "shelf_gift", "shelf_books", "shelf_boxes")[seed]][2](int(H * 0.52), int(H * 0.46)), 0.30), (int(H * 0.42), int(H * 0.22)))
        q.paste(dark(CELLS["calendar"][2](int(H * 0.11), int(H * 0.17)), 0.34), (int(H * 0.22), int(H * 0.26)))
        return q
    cells = []
    q = room(0); q.paste(dark(_blind(H, int(H * 0.60)), 0.62), (0, 0)); cells.append(q)                    # blind down to the hip
    q = room(1); c = dark(_curt(int(H * 0.46), H), 0.50); q.paste(c, (0, 0)); q.paste(c.crop((0, 0, int(H * 0.16), H)), (int(H * 0.84), 0)); cells.append(q)
    q = room(2); d = ImageDraw.Draw(q)                                                                       # counter, two chairs
    d.rectangle([H * 0.08, H * 0.60, H * 0.70, H * 0.90], fill=(50, 40, 32)); d.rectangle([H * 0.06, H * 0.575, H * 0.72, H * 0.61], fill=(74, 60, 46))
    for x in (0.16, 0.44):
        d.rectangle([H * x, H * 0.66, H * (x + 0.14), H * 0.70], fill=(74, 34, 32)); d.rectangle([H * x, H * 0.46, H * (x + 0.02), H * 0.94], fill=(34, 28, 24)); d.rectangle([H * (x + 0.12), H * 0.68, H * (x + 0.14), H * 0.94], fill=(34, 28, 24))
    cells.append(q)
    q = room(3); d = ImageDraw.Draw(q); r = np.random.default_rng(301)                                       # plants on the sill
    for px in (0.14, 0.40, 0.70, 0.88):
        d.rectangle([H * (px - 0.05), H * 0.84, H * (px + 0.05), H * 0.96], fill=(96, 84, 72))
        for i in range(26):
            a = r.uniform(-1.25, 1.25); l = H * r.uniform(0.14, 0.36); x0, y0 = H * px, H * 0.85
            x1, y1 = x0 + math.sin(a) * l * 0.6, y0 - math.cos(a) * l
            g = int(r.uniform(38, 72)); w_ = H * 0.012
            d.polygon([(x0, y0), ((x0 + x1) / 2 - w_, (y0 + y1) / 2), (x1, y1), ((x0 + x1) / 2 + w_, (y0 + y1) / 2)], fill=(int(g * 0.6), g, int(g * 0.5)))
    cells.append(q)
    for k, q in enumerate(cells):
        im.paste(q.resize((h, h), Image.LANCZOS), ((k % 2) * h, (k // 2) * h))
    return im


# =============================================================================================== marks on blank walls (ST-13)
MARKS = {}          # name -> (x, y, w, h) in the 2048 x 1024 atlas; index json holds the uv rects


def _paint_sign(w, h, base, lines, seed, border=None, lo=0.30, base_a=0.94, band=None):
    """Sign painted straight on the wall long ago: rain streaks, the base coat flaking in many small scales (more towards the edges and the foot), the
    letters, a second coat of paint, nearly whole: one must be able to read it from across the street (r2 P3). RGBA."""
    im = flat(w, h, base); d = ImageDraw.Draw(im); lm = Image.new("L", (w, h)); dl = ImageDraw.Draw(lm)
    if band:
        d.rectangle([0, h * band[0], w, h * band[1]], fill=band[2])
    if border:
        d.rectangle([w * 0.02, h * 0.03, w * 0.98, h * 0.97], outline=border, width=int(h * 0.025))
    for text, y, size, col, fp in lines:
        center_text(d, (w * 0.04, h * (y - size / 2), w * 0.96, h * (y + size / 2)), text, fp, h * size, col)
        center_text(dl, (w * 0.04, h * (y - size / 2), w * 0.96, h * (y + size / 2)), text, fp, h * size, 255)
    a = np.asarray(im, float); letters = np.asarray(lm.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(3)), float) / 255
    y = np.linspace(0, 1, h)[:, None]
    st = np.clip((noise(w, 4, 30, seed + 4, 3)[0] - 0.52) * 4, 0, 1)[None, :]
    k = (0.86 + 0.16 * noise(w, h, 4, seed + 5)) * (1 - 0.28 * st * (0.2 + 0.8 * y))
    a = a * k[..., None]
    x = np.linspace(-1, 1, w)[None, :]; rim = np.clip(np.maximum(np.abs(x) - 0.62, np.abs(2 * y - 1) - 0.55) / 0.42, 0, 1) + 0.25 * y
    n = 0.35 * noise(w, h, 8, seed, 5) + 0.65 * noise(w, h, 34, seed + 9, 4)
    alpha = np.clip((n - (lo + 0.03 + 0.13 * rim - 0.16 * letters)) * 15, 0, 1) * base_a * (0.93 + 0.07 * noise(w, h, 90, seed + 11, 2))
    e = np.minimum(np.minimum(np.linspace(0, 1, w)[None, :], np.linspace(1, 0, w)[None, :]) * w, np.minimum(y, 1 - y) * h)
    alpha = alpha * np.clip((e - 6 * noise(w, h, 40, seed + 7, 2)) / 4, 0, 1)
    return np.dstack([np.clip(a, 0, 255), alpha * 255])


def tex_wall_marks():
    W, H = 2048, 1024
    S = 2
    out = np.zeros((H, W, 4)); out[..., :3] = 90
    index = {}

    def put(name, x, y, w, h, rgba):
        im = Image.fromarray(np.clip(rgba, 0, 255).astype(np.uint8), "RGBA")
        pm = np.asarray(im, float); a = pm[..., 3:] / 255                         # filter premultiplied, so no dark fringe appears
        q = np.dstack([np.asarray(Image.fromarray((pm[..., k] * a[..., 0]).astype(np.uint8)).resize((w, h), Image.LANCZOS), float) for k in range(3)])
        al = np.asarray(Image.fromarray(pm[..., 3].astype(np.uint8)).resize((w, h), Image.LANCZOS), float)
        mean = pm[..., :3][pm[..., 3] > 60].mean(0) if (pm[..., 3] > 60).any() else np.array([90, 90, 90.0])
        rgb = np.where(al[..., None] > 6, q / np.maximum(al[..., None] / 255, 0.02), mean)
        out[y:y + h, x:x + w, :3] = np.clip(rgb, 0, 255); out[y:y + h, x:x + w, 3] = al
        e = 2
        index[name] = [round((x + e) / W, 6), round(1 - (y + h - e) / H, 6), round((x + w - e) / W, 6), round(1 - (y + e) / H, 6)]
    SB, SR, SE = bt.SANS_B, bt.SANS_R, bt.SERIF_B
    put("sign_parking", 0, 0, 512, 340, _paint_sign(512 * S, 340 * S, (226, 222, 206), [("月極駐車場", 0.33, 0.46, (24, 46, 112), SB), ("空きあります", 0.72, 0.26, (176, 34, 30), SB)], 401, (24, 46, 112), 0.27))
    put("sign_daily", 512, 0, 512, 340, _paint_sign(512 * S, 340 * S, (146, 38, 32), [("日用品", 0.31, 0.50, (246, 238, 214), SB), ("金物・荒物・雑貨", 0.78, 0.24, (246, 238, 214), SB)],
                                                    402, None, 0.29, 0.95, (0.585, 0.615, (236, 204, 110))))
    put("sign_rent", 1024, 0, 512, 340, _paint_sign(512 * S, 340 * S, (238, 212, 84), [("貸店舗", 0.35, 0.54, (28, 26, 28), SB), ("二階事務所も可", 0.79, 0.22, (170, 26, 24), SB)], 403, (28, 26, 28), 0.24))
    put("sign_miso", 1536, 0, 512, 340, _paint_sign(512 * S, 340 * S, (44, 58, 88), [("味噌 醤油", 0.34, 0.44, (240, 234, 212), SE), ("量り売り", 0.77, 0.27, (240, 234, 212), SE)], 404, None, 0.29, 0.95))

    # FR-730: places where the wall is hurt, not blots of another colour. What makes one believe them: the edge breaks in facets, the coat that is still on throws
    # a shadow into the hole (the light comes from above in every bake), its lower edge catches the light, and cracks, runs and crumbs lead from the hole into the wall.
    def facets(w, h, seed, n, f):
        """The field f in pieces of stone: every piece has the value of its middle, so an outline drawn from it breaks instead of flowing."""
        r = np.random.default_rng(seed)
        p = np.column_stack([r.uniform(0, h, n), r.uniform(0, w, n)])
        yy, xx = np.mgrid[0:h, 0:w]
        warp = 0.020 * w * np.dstack([noise(w, h, 14, seed + 1, 3) - 0.5, noise(w, h, 14, seed + 2, 3) - 0.5]).reshape(-1, 2)
        k = cKDTree(p).query(np.column_stack([yy.ravel(), xx.ravel()]) + warp)[1]
        q = np.clip(p.astype(int), 0, [h - 1, w - 1])
        return f[q[:, 0], q[:, 1]][k].reshape(h, w)

    def soft(a, s):
        return np.asarray(Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(s)), float) / 255

    def over(low, col, a):
        """Colour col with cover a over the straight RGBA picture low (cover 0..1)."""
        c0, a0 = low; a1 = a + a0 * (1 - a)
        c = np.where(a1[..., None] > 1e-4, (np.asarray(col, float) * a[..., None] + c0 * (a0 * (1 - a))[..., None]) / np.maximum(a1, 1e-4)[..., None], np.asarray(col, float) if np.ndim(col) == 3 else c0)
        return c, a1

    def runs(w, h, seed, frm, n, width, length):
        """Water that has run down from the lower edge of the mask frm: cover 0..1."""
        r = np.random.default_rng(seed); out = np.zeros((h, w)); yy, xx = np.mgrid[0:h, 0:w]
        cols = np.nonzero(frm.any(0))[0]
        for x in r.choice(cols[len(cols) // 10: -len(cols) // 10], n, replace=False):
            y0 = np.nonzero(frm[:, x])[0].max(); ll = r.uniform(*length) * h; ww = r.uniform(*width) * w
            t = np.clip((yy - y0 + 4) / ll, 0, 1)
            out = np.maximum(out, r.uniform(0.5, 1) * np.exp(-((xx - x - 0.012 * w * np.sin(yy / h * 11 + x)) / (ww * (0.6 + 0.6 * t))) ** 2) * (1 - t) ** 1.2 * (yy > y0 - 3))
        return out

    def broken(seed, w, h, base, coat, reach=0.60):
        """A piece of the coat has come off: the paint first (wider, thin), then the coat down to the grey body with its grains."""
        w *= S; h *= S
        r = np.random.default_rng(seed)
        y, x = np.mgrid[-1:1:h * 1j, -1:1:w * 1j]
        d = np.hypot(x * 0.92 + 0.10 * y, (y + 0.18) * 1.36) + 0.85 * (noise(w, h, 3, seed, 3) - 0.5)
        d = d + 2.2 * np.clip(np.maximum(np.abs(x), np.abs(y)) - 0.68, 0, None)                          # the outline turns back before the border of the cell; cut off there it had a straight side of half a metre (R11L-1)
        fine = 0.05 * (noise(w, h, 40, seed + 3, 3) - 0.5)
        edge = np.clip((0.94 - np.maximum(np.abs(x), np.abs(y))) * 40, 0, 1)                            # nothing touches the border of the cell
        hole = (facets(w, h, seed + 5, 420, d) + fine < reach) * edge
        thin = (facets(w, h, seed + 6, 700, d) + fine < reach + 0.13 + 0.10 * (noise(w, h, 5, seed + 7, 2) - 0.5)) * edge
        grain = noise(w, h, 90, seed + 8, 2); big = noise(w, h, 6, seed + 9, 3)
        body = np.array(base, float) * (0.80 + 0.24 * big + 0.22 * (grain - 0.5))[..., None]
        for _ in range(520):                                                                              # grains of the mortar
            cx, cy, q, t = int(r.integers(4, w - 6)), int(r.integers(4, h - 6)), int(r.integers(1, 4)), r.uniform(0.70, 1.28)
            body[cy:cy + q, cx:cx + q + 1] *= t
        body *= (1 - 0.07 * (np.sin((y + 0.05 * big) * 95) > 0.55))[..., None]                            # the comb of the first coat
        pic = (np.ones((h, w, 3)) * np.array(coat, float), np.zeros((h, w)))
        pic = over(pic, (58, 54, 48), 0.40 * soft(runs(w, h, seed + 10, hole > 0.5, 9, (0.008, 0.030), (0.18, 0.42)), 1.5))          # dirt washed out of the hole
        pic = over(pic, np.array(coat, float) * (0.92 + 0.14 * noise(w, h, 12, seed + 11, 3))[..., None], 0.62 * soft(thin, 1.0))
        cr = Image.new("L", (w, h)); dc = ImageDraw.Draw(cr); ys, xs = np.nonzero(hole > 0.5); cx, cy = xs.mean(), ys.mean()
        for k in range(3):                                                                                 # cracks that start at the hole
            a = 0.4 + k * 2.0944 + r.uniform(-0.45, 0.45); px, py, t = cx, cy, 3.0
            while 8 < px < w - 8 and 8 < py < h - 8 and t > 1.0:
                a += r.uniform(-0.38, 0.38); qx, qy = px + math.cos(a) * 11, py + math.sin(a) * 11
                dc.line([px, py, qx, qy], fill=210, width=max(1, int(t))); px, py = qx, qy
                if hole[int(np.clip(py, 0, h - 1)), int(np.clip(px, 0, w - 1))] < 0.5:
                    t *= 0.93
        pic = over(pic, (62, 58, 52), 0.75 * soft(np.asarray(cr, float) / 255, 0.8) * (hole < 0.5))
        pic = over(pic, body, soft(hole, 0.8) * 0.97)
        m = soft(hole, 1.2); n = 9 * S // 2
        shadow = np.clip(m - np.vstack([np.zeros((n, w)), m[:-n]]), 0, 1) * m; shadow = np.maximum(shadow, 0.55 * np.clip(m - np.hstack([np.zeros((h, n // 2)), m[:, :-(n // 2)]]), 0, 1) * m)
        pic = over(pic, (52, 49, 45), 0.70 * soft(shadow, 1.4))                                            # the coat's shadow under its upper and left edge
        lip = np.clip(np.vstack([m[4:], np.zeros((4, w))]) * -1 + m, 0, 1)
        pic = over(pic, np.array(coat, float) * 1.12, 0.70 * soft(lip, 0.8))                               # its broken edge below, in the light
        for _ in range(9):                                                                                 # small chips off the paint beside it
            a, q = r.uniform(0, 6.283), r.uniform(1.04, 1.25); px, py = cx + math.cos(a) * q * (xs.max() - xs.min()) / 2, cy + math.sin(a) * q * (ys.max() - ys.min()) / 2
            s = r.uniform(3, 9)
            if 10 < px < w - 10 and 10 < py < h - 10:
                chip = Image.new("L", (w, h)); ImageDraw.Draw(chip).polygon([(px + math.cos(b) * s * r.uniform(0.6, 1.2), py + math.sin(b) * s * r.uniform(0.6, 1.1)) for b in np.linspace(0, 5.3, 6)], fill=255)
                pic = over(pic, np.array(base, float) * r.uniform(0.92, 1.08), 0.7 * np.asarray(chip, float) / 255)
        return np.dstack([np.clip(pic[0], 0, 255), pic[1] * 255])

    def repair(seed, w, h, c, wet=1.0):
        """Mortar thrown on and drawn off with the trowel: nearly the tone of the wall, thin at the sides, thick below where it throws a shadow, crazed, water has run over it."""
        w *= S; h *= S
        r = np.random.default_rng(seed); ar = w / h
        y, x = np.mgrid[-1:1:h * 1j, -1:1:w * 1j]
        d = np.maximum(np.abs(x) ** 1.0, np.abs(y) * 0.98) + 0.5 * (noise(w, h, 4 * max(1, ar * 0.8), seed, 3) - 0.5) + 0.05 * (noise(w, h, 30, seed + 1, 3) - 0.5)
        thick = np.clip((0.70 - d) / 0.16, 0, 1); thick = thick * thick * (3 - 2 * thick)
        drag = noise(w, h, 5, seed + 2, 3); sweep = np.sin((x * 0.5 * ar + y * 1.0 + 0.35 * drag) * 21)
        feather = np.clip(thick * 1.25 - 0.55 * (noise(w, h, 26, seed + 3, 2) - 0.25) * (1 - thick), 0, 1)
        tone = 0.86 + 0.20 * noise(w, h, 5, seed + 4, 4) + 0.05 * (noise(w, h, 80, seed + 5, 2) - 0.5) + 0.018 * sweep
        pic = (np.ones((h, w, 3)) * np.array(c, float), np.zeros((h, w)))
        body = soft((d < 0.70) * 1.0, 1.0)
        n = 5 * S // 2
        shadow = np.clip(np.vstack([np.zeros((n, w)), body[:-n]]) - body, 0, 1)
        pic = over(pic, (40, 39, 37), 0.50 * soft(shadow, 1.6) * np.clip((y - 0.1) * 5, 0, 1))                                             # under its lower edge
        pic = over(pic, np.array(c, float) * tone[..., None], 0.80 * feather)
        lit = np.clip(body - np.vstack([np.zeros((3, w)), body[:-3]]), 0, 1)
        pic = over(pic, np.array(c, float) * 1.18, 0.34 * soft(lit, 1.0))                                   # its upper edge
        cr = Image.new("L", (w, h)); dc = ImageDraw.Draw(cr)
        for _ in range(int(9 * max(1, ar))):                                                                 # crazing
            px, py, a = r.uniform(0.2, 0.8) * w, r.uniform(0.2, 0.8) * h, r.uniform(0, 6.283)
            for _ in range(int(r.uniform(5, 15))):
                a += r.uniform(-0.55, 0.55); qx, qy = px + math.cos(a) * 9, py + math.sin(a) * 9; dc.line([px, py, qx, qy], fill=200, width=1); px, py = qx, qy
        pic = over(pic, (66, 63, 58), 0.55 * soft(np.asarray(cr, float) / 255, 0.7) * thick)
        run = np.zeros((h, w))
        for _ in range(int(8 * max(1, ar * 0.8))):                                                           # the water of the wall above runs over it as over the rest
            cx, ww = r.uniform(-0.75, 0.75), r.uniform(0.02, 0.09) / ar
            run = np.maximum(run, r.uniform(0.35, 1) * np.exp(-((x - cx - 0.02 * np.sin(y * 7 + cx * 9)) / ww) ** 2) * np.clip(1.15 - (y + 1) / r.uniform(1.2, 2.6), 0, 1))
        pic = over(pic, (52, 50, 45), 0.42 * wet * run * np.clip(noise(w, h, 9, seed + 6, 3) * 1.6 - 0.2, 0, 1) * np.clip((0.94 - np.abs(y)) * 9, 0, 1) * np.clip((0.96 - np.abs(x)) * 9, 0, 1))
        return np.dstack([np.clip(pic[0], 0, 255), pic[1] * 255])
    put("patch_grey", 0, 344, 256, 256, repair(411, 256, 256, (146, 145, 139)))
    put("patch_pale", 256, 344, 256, 256, broken(412, 256, 256, (170, 165, 155), (204, 201, 193)))
    put("patch_long", 512, 344, 384, 128, repair(413, 384, 128, (150, 149, 144)))

    def streak(seed, w, h, c, n=6, a0=0.75):
        w *= S; h *= S
        r = np.random.default_rng(seed)
        y = np.linspace(0, 1, h)[:, None]; x = np.linspace(0, 1, w)[None, :]
        a = np.zeros((h, w))
        for i in range(n):
            cx, ww, ll = r.uniform(0.18, 0.82), r.uniform(0.03, 0.12), r.uniform(0.45, 1.0)
            a = np.maximum(a, r.uniform(0.4, 1.0) * np.exp(-((x - cx - 0.02 * np.sin(y * 9 + i)) / ww) ** 2) * np.clip(1 - y / ll, 0, 1) ** 0.8 * np.clip(y * 30, 0, 1))
        a = np.clip(a * (0.65 + 0.7 * noise(w, h, 5, seed + 1)), 0, 1) * a0
        return np.dstack([np.full((h, w), float(q)) for q in c] + [a * 255])
    put("rust_drip", 896, 344, 128, 320, streak(421, 128, 320, (112, 62, 34), 7, 0.8))
    put("soot_drip", 1024, 344, 160, 320, streak(422, 160, 320, (44, 42, 40), 8, 0.62))
    put("lime_drip", 1184, 344, 128, 256, streak(423, 128, 256, (214, 210, 200), 5, 0.5))

    def crack(seed, w, h):
        w *= S; h *= S
        im = Image.new("L", (w, h)); d = ImageDraw.Draw(im); r = np.random.default_rng(seed)

        def go(x, y, a, l, t):
            while l > 0 and t > 0.8:
                x2, y2 = x + math.cos(a) * 14, y + math.sin(a) * 14
                d.line([x, y, x2, y2], fill=230, width=max(1, int(t)))
                if r.random() < 0.05:
                    go(x2, y2, a + r.choice([-1, 1]) * r.uniform(0.5, 1.1), l * 0.5, t * 0.7)
                x, y, a, l, t = x2, y2, a + r.uniform(-0.45, 0.45) + (1.45 - a) * 0.08, l - 14, t * 0.994
        go(w * 0.35, 4, 1.4, h * 0.95, 4.2)
        a = np.asarray(im.filter(ImageFilter.GaussianBlur(0.9)), float)
        return np.dstack([np.full((h, w), 52.0)] * 3 + [a * 0.85])
    put("crack", 1312, 344, 160, 320, crack(431, 160, 320))

    def ivy(seed, w, h):
        """Ivy climbing from the foot of the wall: stems and three-lobed leaves, dense below, loose above."""
        w *= S; h *= S
        r = np.random.default_rng(seed)
        im = Image.new("RGBA", (w, h), (46, 60, 36, 0)); d = ImageDraw.Draw(im)
        tips = []
        for i in range(17):
            x, y, a = w * r.uniform(0.06, 0.94), h, -math.pi / 2 + r.uniform(-0.3, 0.3)
            top = h * (0.05 + 0.5 * abs(x / w - 0.42) + r.uniform(0, 0.42))
            while y > top:
                x2, y2 = x + math.cos(a) * 16, y + math.sin(a) * 16
                d.line([x, y, x2, y2], fill=(58, 46, 34, 235), width=4); tips.append((x2, y2)); x, y = x2, y2
                a += r.uniform(-0.35, 0.35) + (-math.pi / 2 - a) * 0.15
        r.shuffle(tips)
        for x, y in sorted(tips * 2, key=lambda p: r.random()):
            x += r.uniform(-26, 26); y += r.uniform(-16, 22)
            s = r.uniform(11, 21); g = r.uniform(0.55, 1.15) * (1.10 - 0.35 * y / h); t = r.uniform(0.6, 2.4)
            c = (int(62 * g), int(92 * g), int(44 * g), 255)
            pts = []
            for k, (aa, rr) in enumerate(((0, 1.0), (0.45, 0.62), (0.95, 0.92), (1.6, 0.55), (2.5, 0.62), (math.pi, 0.35), (-2.5, 0.62), (-1.6, 0.55), (-0.95, 0.92), (-0.45, 0.62))):
                pts.append((x + math.cos(t + aa) * s * rr, y + math.sin(t + aa) * s * rr))
            d.polygon(pts, fill=c); d.line([x, y, pts[0][0], pts[0][1]], fill=(int(96 * g), int(120 * g), int(70 * g), 255), width=2)
        return np.asarray(im, float)
    put("ivy", 1536, 344, 512, 512, ivy(441, 512, 512))

    # r2 P3: what hangs on closed shutters: enamel plates and paper behind tape
    def notice(seed, w, h, base, lines, paper=True, border=None, holes=False):
        w *= S; h *= S
        im = flat(w, h, base); d = ImageDraw.Draw(im); r = np.random.default_rng(seed)
        if border:
            d.rectangle([w * 0.025, w * 0.025, w * 0.975, h - w * 0.025], outline=border, width=max(3, int(w * 0.014)))
        for text, x0, y0, x1, y1, col, fp, vert in lines:
            center_text(d, (w * x0, h * y0, w * x1, h * y1), text, fp, (h * (y1 - y0)) if not vert else w * (x1 - x0), col, vertical=vert)
        if holes:
            for x in (0.06, 0.94):
                d.ellipse([w * x - 7, h * 0.09 - 7, w * x + 7, h * 0.09 + 7], fill=(70, 66, 62))
        a = np.asarray(im, float); yy, xx = np.mgrid[0:h, 0:w]
        if paper:                                                  # waves of paper that got damp, sun-bleached, tape on the corners
            a = a * (0.90 + 0.13 * noise(w, h, 5, seed + 1, 3))[..., None] * (0.97 + 0.03 * np.sin(yy / h * 23 + 4 * noise(w, h, 3, seed + 2, 2)))[..., None]
            tone = np.array((214, 204, 170.0))
            for cx, cy, s in ((0, 0, 1), (w, 0, -1), (0, h, -1), (w, h, 1)):
                m = np.clip(1 - np.abs((xx - cx) + s * (yy - cy)) / (0.085 * w) * 1.0, 0, 1)
                m = (m > 0.45) * (np.hypot(xx - cx, yy - cy) < 0.13 * w)
                a = np.where(m[..., None], a * 0.45 + tone * 0.55, a)
        else:                                                      # rust at the screws and the edge, streaks below
            e = np.minimum(np.minimum(xx, w - xx), np.minimum(yy, h - yy)) / w
            rust = np.clip((noise(w, h, 14, seed + 3) - 0.42 - 6 * e) * 6, 0, 1)[..., None] * 0.85
            a = a * (1 - rust) + np.array((112, 62, 36.0)) * rust
            a = a * (0.88 + 0.16 * noise(w, h, 5, seed + 1, 3))[..., None]
        al = np.full((h, w), 255.0)
        if paper:
            e = np.minimum(np.minimum(xx, w - xx), np.minimum(yy, h - yy)); al = np.clip((e - 5 * noise(w, h, 60, seed + 5, 2)) / 3, 0, 1) * 255
        return np.dstack([np.clip(a, 0, 255), al])
    K, R_, N = (34, 32, 34), (186, 34, 30), (24, 44, 104)
    put("n_holiday", 8, 684, 300, 200, notice(451, 300, 200, (232, 228, 216), [("定休日", 0.08, 0.10, 0.92, 0.48, R_, SB, False), ("毎週 水曜日", 0.10, 0.56, 0.90, 0.88, K, SB, False)], False, R_, True))
    put("n_parking", 320, 684, 360, 230, notice(452, 360, 230, (150, 132, 76), [("シャッター前", 0.08, 0.08, 0.92, 0.34, K, SB, False), ("駐車禁止", 0.06, 0.36, 0.94, 0.72, R_, SB, False),
                                                                              ("車が出入りします", 0.10, 0.76, 0.90, 0.92, K, SB, False)], False, K, True))
    put("n_closed", 692, 684, 330, 232, notice(453, 330, 232, (236, 233, 224), [("準備中", 0.10, 0.14, 0.90, 0.56, N, SE, False),       # true at every hour, by day too (R4S-5)
                                                                             ("またのお越しをお待ちしております", 0.08, 0.74, 0.92, 0.88, K, SR, False)]))
    put("n_obon", 1034, 684, 210, 300, notice(454, 210, 300, (240, 236, 222), [("夏季休業のお知らせ", 0.76, 0.06, 0.92, 0.94, R_, SE, True), ("八月十三日より", 0.53, 0.08, 0.66, 0.80, K, SE, True),
                                                                            ("八月十六日まで", 0.36, 0.08, 0.49, 0.80, K, SE, True), ("お休みします　店主", 0.12, 0.20, 0.25, 0.94, K, SE, True)]))
    put("n_flyer", 1256, 684, 250, 84, notice(455, 250, 84, (226, 224, 214), [("チラシ お断り", 0.12, 0.18, 0.88, 0.82, K, SB, False)], False, None, True))
    d = os.path.join(bt.TEX, "Bldg_WallMarks")
    os.makedirs(d, exist_ok=True)
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA").save(os.path.join(d, "Bldg_WallMarks_Color.png"), optimize=True)
    with open(os.path.join(d, "Bldg_WallMarks_index.json"), "w", encoding="utf-8") as f:
        json.dump(index, f, indent=0, sort_keys=True); f.write("\n")
