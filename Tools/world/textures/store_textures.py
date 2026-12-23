"""store_textures.py - goods, fridges and posters of the convenience store (graphics loop r2, package P3; called by buildings_textures.tex_store_goods).

Bldg_StoreGoods  1024 px, packed cells (index Bldg_StoreGoods_index.json: name -> u0, v0, u1, v1), read by blender/buildings.py for the room behind the
store's glass (blender/shop_rooms.py, theme "store"). Invented goods without names: kinds of food and prices only.
"""
import json
import math
import os

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

import buildings_textures as bt
import shop_textures as st

N, PAD = 1024, 4
CELLS = {}
PAL = [(196, 52, 44), (226, 120, 40), (238, 196, 62), (92, 150, 70), (52, 112, 168), (120, 74, 150), (222, 96, 128), (238, 236, 226), (70, 58, 50), (110, 176, 190)]


def cell(name, w, h):
    def deco(fn): CELLS[name] = (w, h, fn); return fn
    return deco


def mix(a, b, t): return tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3))


def lip(d, w, y, h, r, blocks):
    """Shelf edge: one white price strip, a tag at the start and in the middle of every block, one offer per shelf."""
    d.rectangle([0, y, w, y + h], fill=(236, 238, 238)); d.rectangle([0, y + h, w, y + h * 1.5], fill=(120, 122, 124)); offer = int(r.integers(len(blocks)))
    for k, (x0, x1, pw) in enumerate(blocks):
        for t in (x0 + pw * 0.15, (x0 + x1) / 2):
            q = min(pw * 0.8, h * 2.6); d.rectangle([t, y + h * 0.10, t + q, y + h * 0.90], fill=(250, 250, 246), outline=(196, 198, 198))
            d.line([t + q * 0.12, y + h * 0.34, t + q * 0.6, y + h * 0.34], fill=(120, 120, 120), width=2); d.rectangle([t + q * 0.45, y + h * 0.52, t + q * 0.88, y + h * 0.80], fill=(70, 70, 74))
        if k == offer: d.rectangle([x0 + pw * 1.3, y + h * 0.04, x0 + pw * 2.5, y + h * 0.96], fill=(246, 214, 66)); d.rectangle([x0 + pw * 1.6, y + h * 0.34, x0 + pw * 2.2, y + h * 0.72], fill=(196, 40, 40))


def shelves(w, h, rows, draw, seed, goods, back=(206, 208, 206), step=0.075, blocks=2, shade=0.42):
    """Goods as a shop fills its shelves (critic R3 point 17, FR-444): every board carries `blocks` blocks of 6 to 12 EQUAL packs, block above block in a
    related colour (goods: one list of (colour, second colour) per column, one entry per board); on every board one pack is taken (the next one stands in
    the shade behind it) and one place is sold out. One pack drawn by one seed, so a block really is ten times the same bottle."""
    r = np.random.default_rng(seed); im = Image.new("RGB", (w, h), back); d = ImageDraw.Draw(im); q = h / rows; e = q * 0.11
    cut = [0.0] + [i / blocks for i in range(1, blocks)] + [1.0]
    for k in range(rows):
        y0, y1 = k * q, (k + 1) * q - e
        for i in range(int(y1 - y0)):                       # shade under the board above
            t = i / (y1 - y0); d.line([0, y0 + i, w, y0 + i], fill=tuple(int(c * (shade + (0.92 - shade) * min(1, t * 2.2))) for c in back))
        places, spans = [], []
        for b in range(blocks):
            bx0, bx1 = w * cut[b], w * cut[b + 1]; n = max(6, min(12, int(round((bx1 - bx0) / (w * step * r.uniform(0.86, 1.14)))))); pw = (bx1 - bx0 - w * 0.008) / n
            c, c2 = goods[b % len(goods)][k % len(goods[b % len(goods)])]; hh = (y1 - y0) * r.uniform(0.70, 0.90); s = int(r.integers(1 << 30)); spans.append((bx0, bx1, pw))
            places += [(bx0 + w * 0.004 + i * pw, pw, hh, c, c2, s) for i in range(n)]
        gone, empty = r.choice(len(places), 2, replace=False)
        for i, (x, pw, hh, c, c2, s) in enumerate(places):
            if i == empty: continue
            if i == gone:                                       # the second row, a hand's width further back in the shade
                at = (int(x), int(y0), int(x + pw), int(y1)); old = im.crop(at); draw(d, x + pw * 0.06, y1 - e * 0.35, pw * 0.84, hh * 0.92, c, c2, np.random.default_rng(s)); new = im.crop(at)
                im.paste(new.point(lambda v: int(v * 0.58)), at[:2], ImageChops.difference(old, new).convert("L").point(lambda v: 255 if v else 0)); continue
            draw(d, x, y1, pw * 0.95, hh, c, c2, np.random.default_rng(s))
        lip(d, w, y1, e * 0.72, r, spans)
    return im


def bag(d, x, y, w, h, c, c2, r):
    d.polygon([(x, y - h), (x + w, y - h), (x + w * 0.96, y - h * 0.5), (x + w, y), (x, y), (x + w * 0.04, y - h * 0.5)], fill=c)
    d.rectangle([x, y - h, x + w, y - h * 0.93], fill=mix(c, (0, 0, 0), 0.25)); d.ellipse([x + w * 0.14, y - h * 0.80, x + w * 0.86, y - h * 0.42], fill=mix(c2, (255, 255, 255), 0.25))
    d.rectangle([x + w * 0.2, y - h * 0.68, x + w * 0.8, y - h * 0.58], fill=(250, 248, 240)); d.ellipse([x + w * 0.2, y - h * 0.36, x + w * 0.55, y - h * 0.12], fill=(222, 168, 82)); d.ellipse([x + w * 0.45, y - h * 0.30, x + w * 0.82, y - h * 0.08], fill=(206, 146, 66))
    d.line([x + w * 0.10, y - h * 0.9, x + w * 0.08, y - h * 0.1], fill=mix(c, (255, 255, 255), 0.45), width=3)


def cup(d, x, y, w, h, c, c2, r):
    h *= 0.72
    yy = y
    d.polygon([(x + w * 0.04, yy - h), (x + w * 0.96, yy - h), (x + w * 0.86, yy), (x + w * 0.14, yy)], fill=(244, 242, 234)); d.polygon([(x + w * 0.06, yy - h * 0.78), (x + w * 0.94, yy - h * 0.78), (x + w * 0.90, yy - h * 0.26), (x + w * 0.10, yy - h * 0.26)], fill=c)
    d.ellipse([x + w * 0.28, yy - h * 0.72, x + w * 0.72, yy - h * 0.34], fill=mix(c2, (255, 240, 200), 0.4)); d.rectangle([x, yy - h * 1.06, x + w, yy - h * 0.98], fill=(214, 214, 208))


def box(d, x, y, w, h, c, c2, r):
    k = r.random()
    if k < 0.5:
        d.rectangle([x, y - h, x + w * 0.96, y], fill=c); d.rectangle([x, y - h * 0.72, x + w * 0.96, y - h * 0.44], fill=mix(c2, (255, 255, 255), 0.55)); d.rectangle([x + w * 0.15, y - h * 0.63, x + w * 0.8, y - h * 0.54], fill=mix(c, (0, 0, 0), 0.4)); d.line([x + 1, y - h, x + 1, y], fill=mix(c, (255, 255, 255), 0.4), width=2)
    else:                                                       # bottle of detergent, shampoo
        d.rounded_rectangle([x + w * 0.12, y - h * 0.74, x + w * 0.88, y], w * 0.18, fill=mix(c, (255, 255, 255), 0.2)); d.rectangle([x + w * 0.36, y - h * 0.92, x + w * 0.64, y - h * 0.70], fill=(240, 240, 236)); d.rectangle([x + w * 0.2, y - h * 0.52, x + w * 0.8, y - h * 0.18], fill=mix(c2, (255, 255, 255), 0.4))


def drink(d, x, y, w, h, c, c2, r):
    if r.random() < 0.7:                                        # PET bottle
        d.rounded_rectangle([x + w * 0.14, y - h * 0.76, x + w * 0.86, y], w * 0.16, fill=mix(c, (190, 226, 226), 0.35)); d.polygon([(x + w * 0.16, y - h * 0.72), (x + w * 0.84, y - h * 0.72), (x + w * 0.63, y - h * 0.92), (x + w * 0.37, y - h * 0.92)], fill=mix(c, (200, 232, 232), 0.5))
        d.rectangle([x + w * 0.34, y - h, x + w * 0.66, y - h * 0.90], fill=(244, 244, 240)); d.rectangle([x + w * 0.12, y - h * 0.62, x + w * 0.88, y - h * 0.30], fill=c); d.rectangle([x + w * 0.24, y - h * 0.54, x + w * 0.76, y - h * 0.46], fill=(250, 250, 246)); d.line([x + w * 0.24, y - h * 0.7, x + w * 0.24, y - h * 0.05], fill=(248, 252, 252), width=2)
    else:
        h *= 0.62; d.rounded_rectangle([x + w * 0.10, y - h, x + w * 0.90, y], w * 0.12, fill=c); d.rectangle([x + w * 0.14, y - h, x + w * 0.86, y - h * 0.93], fill=(206, 208, 210)); d.ellipse([x + w * 0.26, y - h * 0.72, x + w * 0.74, y - h * 0.34], fill=mix(c2, (255, 255, 255), 0.4)); d.line([x + w * 0.24, y - h * 0.9, x + w * 0.24, y - h * 0.05], fill=mix(c, (255, 255, 255), 0.5), width=2)


def fresh(d, x, y, w, h, c, c2, r):
    k = r.random()
    if k < 0.40:                                                # rice ball
        d.polygon([(x + w * 0.5, y - h * 0.80), (x + w * 0.97, y - h * 0.05), (x + w * 0.90, y), (x + w * 0.10, y), (x + w * 0.03, y - h * 0.05)], fill=(244, 244, 238)); d.polygon([(x + w * 0.30, y - h * 0.44), (x + w * 0.70, y - h * 0.44), (x + w * 0.78, y), (x + w * 0.22, y)], fill=(30, 40, 32)); d.rectangle([x + w * 0.30, y - h * 0.40, x + w * 0.70, y - h * 0.24], fill=mix(c, (255, 255, 255), 0.25))
    elif k < 0.65:                                              # sandwich
        d.polygon([(x, y), (x + w * 0.96, y), (x + w * 0.96, y - h * 0.78)], fill=(246, 236, 210)); d.line([x + w * 0.06, y - h * 0.05, x + w * 0.93, y - h * 0.70], fill=(108, 160, 74), width=6); d.line([x + w * 0.16, y - h * 0.05, x + w * 0.94, y - h * 0.60], fill=(224, 120, 100), width=5); d.rectangle([x + w * 0.55, y - h * 0.30, x + w * 0.94, y - h * 0.10], fill=(250, 250, 246))
    else:                                                       # lunch box seen from the front and above
        d.rectangle([x, y - h * 0.62, x + w * 0.97, y], fill=(40, 34, 32)); d.rectangle([x + w * 0.05, y - h * 0.58, x + w * 0.52, y - h * 0.12], fill=(244, 242, 234)); d.ellipse([x + w * 0.24, y - h * 0.40, x + w * 0.34, y - h * 0.28], fill=(190, 40, 44)); d.rectangle([x + w * 0.56, y - h * 0.58, x + w * 0.92, y - h * 0.36], fill=(200, 130, 60)); d.rectangle([x + w * 0.56, y - h * 0.33, x + w * 0.92, y - h * 0.12], fill=(110, 156, 72)); d.rectangle([x, y - h * 0.62, x + w * 0.97, y - h * 0.55], fill=mix(c, (255, 255, 255), 0.1))


RED, ORANGE, YELLOW, GREEN, BLUE, VIOLET, PINK, CREAM, BROWN, AQUA = PAL
GOODS = {                                                       # block columns, board by board from the top: neighbours above each other are related
    "snack": [[(YELLOW, RED), (YELLOW, GREEN), (ORANGE, YELLOW), (ORANGE, CREAM)], [(GREEN, YELLOW), (GREEN, CREAM), (BLUE, YELLOW), (BLUE, CREAM)]],
    "cups": [[(RED, YELLOW), (RED, CREAM), (ORANGE, YELLOW), (ORANGE, GREEN), (BROWN, ORANGE)], [(BLUE, CREAM), (AQUA, CREAM), (GREEN, YELLOW), (GREEN, CREAM), (YELLOW, RED)]],
    "daily": [[(CREAM, BLUE), (AQUA, CREAM), (BLUE, CREAM), (BLUE, AQUA)], [(CREAM, GREEN), (GREEN, CREAM), (GREEN, YELLOW), (CREAM, AQUA)], [(PINK, CREAM), (PINK, VIOLET), (VIOLET, CREAM), (CREAM, PINK)]],
    "cooler": [[(YELLOW, GREEN), (GREEN, ORANGE), (RED, GREEN), (ORANGE, RED), (BLUE, CREAM)], [(BLUE, YELLOW), (RED, YELLOW), (GREEN, RED), (BROWN, GREEN), (RED, GREEN)]],
    "fridge": [[(GREEN, CREAM), (GREEN, YELLOW), ((150, 176, 90), CREAM), (BROWN, ORANGE), (BROWN, YELLOW)], [((150, 204, 226), BLUE), (AQUA, CREAM), (BLUE, CREAM), (BLUE, YELLOW), ((60, 74, 120), CREAM)],
               [(ORANGE, YELLOW), (YELLOW, ORANGE), (RED, CREAM), (RED, YELLOW), ((150, 50, 60), CREAM)]],
}
CELLS["snack"] = (320, 192, lambda w, h: shelves(w, h, 4, bag, 201, GOODS["snack"], step=0.085))
CELLS["cups"] = (320, 192, lambda w, h: shelves(w, h, 5, cup, 202, GOODS["cups"], step=0.068))
CELLS["daily"] = (320, 192, lambda w, h: shelves(w, h, 4, box, 203, GOODS["daily"], step=0.052, blocks=3))


@cell("cooler", 384, 224)
def _cooler(w, h):
    im = shelves(w, h, 5, fresh, 204, GOODS["cooler"], back=(226, 232, 234), step=0.062); a = np.asarray(im, float); y = np.linspace(0, 1, h)[:, None, None]
    return Image.fromarray(np.clip(a * (1.10 - 0.18 * y) + np.array([4, 6, 8.0]), 0, 255).astype(np.uint8))


FRIDGE = 1.04                                                   # luma of the cell 147 before, 180 now (x1.2)


@cell("fridge", 384, 320)
def _fridge(w, h):
    """Three glass doors of the drinks fridge, light tubes behind the door posts: colder and a fifth brighter than the room (critic R3 point 17)."""
    im = shelves(w, h, 5, drink, 205, GOODS["fridge"], back=(214, 230, 240), step=0.045, blocks=3, shade=0.62); a = np.asarray(im, float); x = np.arange(w) / w
    t = np.abs(((x * 3) % 1) - 0.5) * 2; a = (a * (0.96 + 0.30 * t ** 3)[None, :, None] + 14) * np.array([FRIDGE * 0.95, FRIDGE * 1.0, FRIDGE * 1.06]); im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    for k in range(4):
        X = w * k / 3; d.rectangle([X - w * 0.012, 0, X + w * 0.012, h], fill=(92, 96, 100))
        if k < 3: d.rectangle([X + w * 0.022, h * 0.36, X + w * 0.030, h * 0.66], fill=(210, 214, 216)); d.line([X + w * 0.08, h * 0.02, X + w * 0.20, h * 0.98], fill=(236, 242, 244), width=2)
    d.rectangle([0, 0, w, h * 0.022], fill=(92, 96, 100)); d.rectangle([0, h * 0.965, w, h], fill=(70, 74, 78)); return im


@cell("mags", 528, 88)
def _mags(w, h):
    """Two hands' width of magazines: every cover its own colour, picture and layout; only words like "summer issue" on them."""
    r = np.random.default_rng(206); im = Image.new("RGB", (w, h), (70, 74, 78)); d = ImageDraw.Draw(im); n = 12
    bg = [(120, 176, 206), (238, 232, 214), (214, 92, 70), (244, 206, 96), (72, 96, 74), (236, 178, 186), (40, 52, 84), (150, 186, 120), (226, 226, 228), (232, 146, 74), (112, 84, 128), (206, 214, 188)]
    for i in range(n):
        x0, x1, y0 = w * (i + 0.04) / n, w * (i + 0.96) / n, h * float(r.uniform(0.04, 0.12)); q = x1 - x0; c = bg[i]; dark = sum(c) < 330; ink = (250, 246, 232) if dark or i in (2, 9) else (44, 40, 52)
        X = lambda t, x0=x0, q=q: x0 + q * t
        Y = lambda t, y0=y0: y0 + (h - y0) * t
        d.rectangle([x0, y0, x1, h], fill=c); k = i % 6
        if k == 0:                                                                                       # sea, sky and a hill
            d.rectangle([x0, Y(0.62), x1, Y(0.80)], fill=(48, 110, 150)); d.polygon([(x0, Y(0.62)), (X(0.35), Y(0.40)), (X(0.8), Y(0.62))], fill=(78, 122, 92)); d.rectangle([x0, Y(0.80), x1, h], fill=(222, 204, 158))
        elif k == 1:                                                                                     # a dish from above
            d.ellipse([X(0.10), Y(0.40), X(0.90), Y(0.82)], fill=(250, 250, 248)); d.ellipse([X(0.20), Y(0.45), X(0.80), Y(0.77)], fill=(204, 132, 66)); d.pieslice([X(0.22), Y(0.46), X(0.78), Y(0.76)], 200, 310, fill=(98, 152, 72)); d.ellipse([X(0.44), Y(0.54), X(0.62), Y(0.66)], fill=(246, 206, 84))
        elif k == 2:                                                                                     # car on a road
            d.rectangle([x0, Y(0.70), x1, h], fill=(96, 98, 104)); d.rounded_rectangle([X(0.12), Y(0.56), X(0.90), Y(0.72)], q * 0.08, fill=(238, 238, 236)); d.polygon([(X(0.26), Y(0.57)), (X(0.38), Y(0.45)), (X(0.70), Y(0.45)), (X(0.80), Y(0.57))], fill=(150, 184, 200))
            for t in (0.28, 0.72): d.ellipse([X(t - 0.09), Y(0.66), X(t + 0.09), Y(0.78)], fill=(28, 28, 30))
        elif k == 3:                                                                                     # flowers
            for t, u, v in ((0.28, 0.56, (214, 70, 92)), (0.66, 0.50, (236, 120, 60)), (0.46, 0.72, (250, 244, 236)), (0.80, 0.74, (188, 70, 130))):
                for a in range(6): d.ellipse([X(t + 0.10 * math.cos(a * 1.047)) - q * 0.08, Y(u + 0.055 * math.sin(a * 1.047)) - q * 0.08, X(t + 0.10 * math.cos(a * 1.047)) + q * 0.08, Y(u + 0.055 * math.sin(a * 1.047)) + q * 0.08], fill=v)
                d.ellipse([X(t) - q * 0.05, Y(u) - q * 0.05, X(t) + q * 0.05, Y(u) + q * 0.05], fill=(240, 200, 80))
        elif k == 4:                                                                                     # number puzzle
            d.rectangle([X(0.14), Y(0.40), X(0.86), Y(0.84)], fill=(250, 250, 246))
            for t in range(7): d.line([X(0.14 + 0.12 * t), Y(0.40), X(0.14 + 0.12 * t), Y(0.84)], fill=(60, 60, 70), width=1); d.line([X(0.14), Y(0.40 + 0.0733 * t), X(0.86), Y(0.40 + 0.0733 * t)], fill=(60, 60, 70), width=1)
            for t in range(9): u, v = r.integers(0, 6, 2); d.rectangle([X(0.165 + 0.12 * u), Y(0.415 + 0.0733 * v), X(0.235 + 0.12 * u), Y(0.46 + 0.0733 * v)], fill=(60, 60, 70))
        else:                                                                                            # railway line towards the hills
            d.rectangle([x0, Y(0.42), x1, Y(0.60)], fill=(110, 140, 120)); d.rectangle([x0, Y(0.60), x1, h], fill=(150, 134, 112)); d.line([(X(0.20), h), (X(0.47), Y(0.60))], fill=(70, 66, 66), width=3); d.line([(X(0.90), h), (X(0.55), Y(0.60))], fill=(70, 66, 66), width=3)
        st.center_text(d, (X(0.04), Y(0.02), X(0.96), Y(0.26)), ("夏号", "特集", "八月号", "保存版")[i % 4], bt.SANS_B, h * 0.23, ink)
        d.rectangle([X(0.10), Y(0.29), X(0.90), Y(0.325)], fill=ink); d.rectangle([X(0.10), Y(0.35), X(float(r.uniform(0.45, 0.8))), Y(0.375)], fill=ink)
        for t in range(3): d.rectangle([X(0.08), Y(0.865 + 0.042 * t), X(float(r.uniform(0.4, 0.9))), Y(0.885 + 0.042 * t)], fill=(250, 248, 240) if t % 2 else (232, 60, 52))
        d.line([x1 - 1, y0, x1 - 1, h], fill=mix(c, (0, 0, 0), 0.45), width=2)
    return im


def _header(bg, ink, text):
    """Card on top of a shelf: what stands in it."""
    def paint(w, h):
        im = Image.new("RGB", (w, h), bg); d = ImageDraw.Draw(im); d.rectangle([w * 0.012, h * 0.06, w * 0.988, h * 0.94], outline=ink, width=max(2, int(h * 0.04))); st.center_text(d, (w * 0.05, h * 0.10, w * 0.95, h * 0.90), text, bt.SANS_B, h * 0.62, ink); return im
    return paint


CELLS["h_snack"] = (168, 44, _header((190, 44, 40), (252, 246, 226), "お菓子"))
CELLS["h_cups"] = (168, 44, _header((238, 196, 62), (120, 34, 30), "カップ麺"))
CELLS["h_daily"] = (168, 44, _header((60, 110, 170), (248, 248, 240), "日用品"))


@cell("packets", 256, 128)
def _packets(w, h):
    r = np.random.default_rng(207); im = Image.new("RGB", (w, h), (92, 94, 96)); d = ImageDraw.Draw(im)
    for j in range(6):
        for i in range(24):
            if i % 4 == 0: c = PAL[(2 * j + 3 * (i // 4) + int(r.integers(2))) % len(PAL)]       # four equal packets side by side
            x, y = w * i / 24, h * j / 6
            d.rectangle([x + 2, y + h * 0.018, x + w / 24 - 2, y + h * 0.135], fill=mix(c, (240, 240, 236), 0.35)); d.rectangle([x + 2, y + h * 0.018, x + w / 24 - 2, y + h * 0.055], fill=c)
        d.rectangle([0, h * (j + 0.84) / 6, w, h * (j + 0.98) / 6], fill=(214, 216, 214))
    return im


@cell("hotcase", 128, 96)
def _hot(w, h):
    im = Image.new("RGB", (w, h), (252, 214, 142)); d = ImageDraw.Draw(im); r = np.random.default_rng(208)
    for j in range(3):
        y = h * (j + 0.92) / 3; d.rectangle([0, y, w, y + h * 0.03], fill=(150, 120, 80))
        for i in range(8):
            x = w * (i + 0.5) / 8; q = h * 0.085
            if j == 0: d.ellipse([x - q, y - q * 1.7, x + q, y], fill=(248, 244, 232))
            else: d.ellipse([x - q * r.uniform(0.8, 1.1), y - q * 1.6, x + q, y], fill=(int(r.uniform(170, 206)), 112, 48))
    d.rectangle([0, 0, w - 1, h - 1], outline=(180, 40, 40), width=8); return im


@cell("counter", 192, 96)
def _counter(w, h):
    im = Image.new("RGB", (w, h), (238, 238, 232)); d = ImageDraw.Draw(im); d.rectangle([0, h * 0.30, w, h * 0.42], fill=(238, 196, 62)); d.rectangle([0, h * 0.42, w, h * 0.62], fill=(92, 60, 136)); d.rectangle([0, h * 0.93, w, h], fill=(64, 64, 66))
    return st.shade(im, 0.03, 4, 209)


@cell("floor", 128, 128)
def _floor(w, h):
    im = st.shade(Image.new("RGB", (w, h), (206, 206, 200)), 0.05, 6, 210); d = ImageDraw.Draw(im)
    for k in range(3): d.line([w * k / 2, 0, w * k / 2, h], fill=(176, 176, 170), width=2); d.line([0, h * k / 2, w, h * k / 2], fill=(176, 176, 170), width=2)
    return im


@cell("ceiling", 128, 128)
def _ceil(w, h):
    im = st.shade(Image.new("RGB", (w, h), (228, 228, 222)), 0.03, 20, 211); d = ImageDraw.Draw(im)
    for k in range(3): d.line([w * k / 2, 0, w * k / 2, h], fill=(190, 190, 186), width=2); d.line([0, h * k / 2, w, h * k / 2], fill=(190, 190, 186), width=2)
    return im


@cell("coffee", 64, 96)
def _coffee(w, h):
    im = Image.new("RGB", (w, h), (44, 42, 44)); d = ImageDraw.Draw(im); d.rectangle([w * 0.12, h * 0.08, w * 0.88, h * 0.36], fill=(196, 226, 232)); d.rectangle([w * 0.2, h * 0.14, w * 0.8, h * 0.22], fill=(110, 70, 44)); d.rectangle([w * 0.2, h * 0.52, w * 0.8, h * 0.88], fill=(18, 18, 20)); d.polygon([(w * 0.38, h * 0.66), (w * 0.62, h * 0.66), (w * 0.58, h * 0.86), (w * 0.42, h * 0.86)], fill=(240, 238, 230)); return im


@cell("atm", 80, 144)
def _atm(w, h):
    im = Image.new("RGB", (w, h), (226, 230, 232)); d = ImageDraw.Draw(im); d.rectangle([0, 0, w, h * 0.17], fill=(48, 110, 160)); st.center_text(d, (4, 2, w - 4, h * 0.17), "ATM", bt.SANS_B, h * 0.12, (246, 246, 240)); d.rectangle([w * 0.16, h * 0.28, w * 0.84, h * 0.50], fill=(120, 190, 214)); d.rectangle([w * 0.24, h * 0.33, w * 0.76, h * 0.38], fill=(240, 246, 248)); d.rectangle([w * 0.10, h * 0.53, w * 0.90, h * 0.60], fill=(120, 124, 128)); d.rectangle([w * 0.28, h * 0.63, w * 0.72, h * 0.655], fill=(30, 30, 34)); return im


@cell("copier", 112, 112)
def _copier(w, h):
    im = Image.new("RGB", (w, h), (214, 214, 206)); d = ImageDraw.Draw(im); d.rectangle([0, 0, w, h * 0.10], fill=(70, 72, 76)); d.rectangle([w * 0.58, h * 0.02, w * 0.95, h * 0.24], fill=(130, 196, 214)); d.rectangle([w * 0.06, h * 0.28, w * 0.94, h * 0.36], fill=(52, 54, 58))
    for k in range(3): d.rectangle([w * 0.05, h * (0.44 + 0.17 * k), w * 0.95, h * (0.58 + 0.17 * k)], outline=(150, 150, 144), width=3); d.rectangle([w * 0.38, h * (0.48 + 0.17 * k), w * 0.62, h * (0.51 + 0.17 * k)], fill=(120, 120, 116))
    return im


def poster(bg, ink, big, small, art, price=None):
    def paint(w, h):
        im = Image.new("RGB", (w, h), bg); d = ImageDraw.Draw(im); art(d, w, h)
        st.center_text(d, (w * 0.06, h * 0.04, w * 0.94, h * 0.24), big, bt.SANS_B, h * 0.16, ink); st.center_text(d, (w * 0.06, h * 0.25, w * 0.94, h * 0.34), small, bt.SANS_B, h * 0.07, ink)
        if price: d.ellipse([w * 0.52, h * 0.72, w * 0.98, h * 0.98], fill=(210, 40, 38)); st.center_text(d, (w * 0.55, h * 0.78, w * 0.95, h * 0.92), price, bt.SANS_B, h * 0.10, (252, 250, 240))
        return im
    return paint


def _noodles(d, w, h):
    d.ellipse([w * 0.08, h * 0.44, w * 0.92, h * 0.90], fill=(236, 240, 244)); d.ellipse([w * 0.15, h * 0.48, w * 0.85, h * 0.84], fill=(238, 206, 110))
    for k, c in enumerate(((226, 90, 74), (96, 160, 80), (246, 226, 120), (232, 170, 150))): d.pieslice([w * 0.18, h * 0.50, w * 0.82, h * 0.82], 40 + k * 80, 100 + k * 80, fill=c)


def _cream(d, w, h):
    d.polygon([(w * 0.36, h * 0.70), (w * 0.64, h * 0.70), (w * 0.50, h * 0.97)], fill=(214, 156, 84))
    for k, (r_, y) in enumerate(((0.24, 0.66), (0.19, 0.57), (0.13, 0.49), (0.06, 0.42))): d.ellipse([w * (0.5 - r_), h * (y - 0.055), w * (0.5 + r_), h * (y + 0.055)], fill=(252 - 4 * k, 248 - 3 * k, 236))


def _rice(d, w, h):
    for cx, cy in ((0.32, 0.66), (0.68, 0.60)):
        d.polygon([(w * cx, h * (cy - 0.17)), (w * (cx + 0.26), h * (cy + 0.16)), (w * (cx - 0.26), h * (cy + 0.16))], fill=(250, 250, 244)); d.rectangle([w * (cx - 0.10), h * (cy), w * (cx + 0.10), h * (cy + 0.16)], fill=(30, 42, 34))


CELLS["p_noodle"] = (112, 160, poster((206, 232, 240), (24, 70, 130), "冷し中華", "はじめました", _noodles, "498円"))
CELLS["p_cream"] = (112, 160, poster((250, 214, 220), (170, 40, 70), "濃厚ミルク", "ソフトクリーム", _cream, "230円"))
CELLS["p_rice"] = (112, 160, poster((250, 226, 110), (190, 40, 34), "おにぎり", "全品 三十円引き", _rice))
def _copy(d, w, h):
    for k in range(3): x, y = w * (0.20 + 0.08 * k), h * (0.42 + 0.06 * k); d.rectangle([x, y, x + w * 0.42, y + h * 0.36], fill=(252, 252, 250), outline=(120, 124, 130), width=3); [d.line([x + w * 0.05, y + h * (0.06 + 0.05 * q), x + w * 0.36, y + h * (0.06 + 0.05 * q)], fill=(150, 154, 160), width=4) for q in range(5)]


CELLS["p_copy"] = (112, 160, poster((236, 240, 232), (30, 96, 84), "コピー", "白黒・カラー・写真", _copy, "10円"))


@cell("auto", 48, 48)
def _auto(w, h):
    im = Image.new("RGB", (w, h), (236, 240, 242)); d = ImageDraw.Draw(im); d.rectangle([0, 0, w, h], outline=(30, 96, 160), width=6); st.center_text(d, (6, 4, w - 6, h * 0.55), "自動", bt.SANS_B, h * 0.4, (30, 96, 160)); st.center_text(d, (6, h * 0.5, w - 6, h - 4), "ドア", bt.SANS_B, h * 0.36, (30, 96, 160)); return im


for _n, _c in {"white": (234, 234, 230), "grey": (150, 152, 152), "metal": (120, 124, 128), "dark": (40, 42, 46), "lamp": (255, 255, 252), "purple": (92, 60, 136), "yellow": (238, 196, 62), "red": (190, 44, 40), "blue": (60, 110, 170),
               "wood_dark": (96, 98, 100)}.items():
    CELLS[_n] = (24, 24, lambda w, h, c=_c: Image.new("RGB", (w, h), c))


def tex_store_goods():
    items = sorted(CELLS.items(), key=lambda kv: (-kv[1][1], -kv[1][0], kv[0])); x = y = rowh = 0; atlas = np.full((N, N, 3), 128, np.uint8); index = {}
    for name, (w, h, fn) in items:
        if x + w + 2 * PAD > N: x, y, rowh = 0, y + rowh, 0
        assert y + h + 2 * PAD <= N, ("store atlas full", name)
        im = fn(w * 2, h * 2).convert("RGB").resize((w, h), Image.LANCZOS)
        atlas[y:y + h + 2 * PAD, x:x + w + 2 * PAD] = np.pad(np.asarray(im), ((PAD, PAD), (PAD, PAD), (0, 0)), mode="edge")
        index[name] = [round((x + PAD + 0.7) / N, 6), round(1 - (y + PAD + h - 0.7) / N, 6), round((x + PAD + w - 0.7) / N, 6), round(1 - (y + PAD + 0.7) / N, 6)]
        x += w + 2 * PAD; rowh = max(rowh, h + 2 * PAD)
    bt.log("StoreGoods: atlas used to row", y + rowh, "of", N)
    d = os.path.join(bt.TEX, "Bldg_StoreGoods"); os.makedirs(d, exist_ok=True)
    Image.fromarray(atlas).save(os.path.join(d, "Bldg_StoreGoods_Color.png"), optimize=True)
    with open(os.path.join(d, "Bldg_StoreGoods_index.json"), "w", encoding="utf-8") as f: json.dump(index, f, indent=0, sort_keys=True); f.write("\n")
