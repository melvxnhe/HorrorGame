#!/usr/bin/env python3
"""station_art.py - pictures for the station halls, platforms and the train car (graphics loop round 1, IN-8, IN-13, IN-16).

    /home/user/h3venv/bin/python -I Tools/world/station/station_art.py [--sheet /tmp/sheet.jpg]

Writes to Assets/Iwatsuki/Station/Art:
    StationArt.png / StationArt_Emission.png   one atlas: vending machine fronts, posters, maps, ticket machine pages, gate arrows, bins ...
    CarArt.png                                 one atlas: hanging and wall adverts, stickers, screens over the doors, newspaper, and the surfaces of the car
    art.json                                   id -> pixel rectangle in its atlas and size in metres (read by StationBuilder.Art.cs)
    T_*_Color / T_*_Normal / T_*_Gloss.png     tiling surfaces: floor tiles, wall panels, platform concrete, steel
Deterministic (fixed seeds, no time stamps). Everything is our own drawing: no brand, no real business, no date, nothing about people
or events of the story. Font: BIZ UDPGothic (Assets/Game/Fonts, SIL OFL 1.1, CREDITS.md).
"""
import argparse
import colorsys
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import signs  # noqa: E402
from signs import Canvas, INK, NAVY, WHITE, arrow, number_badge  # noqa: E402

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
OUT = os.path.join(ROOT, "Assets", "Iwatsuki", "Station", "Art")
PAPER = (236, 234, 226)
items = {"station": [], "car": []}


def rng(seed):
    return np.random.RandomState(seed)


def add(atlas, sid, c, w_m, h_m, glow=0.5, mask=None, k=1.0):
    """glow: emission of the picture in the evening (0..1, StationBuilder.Art.cs: ArtLit); mask: list of (x0, y0, x1, y1, share) in px over it; k: size in the atlas."""
    img = c.img.resize((round(c.w * k), round(c.h * k)), Image.LANCZOS)
    m = Image.new("L", img.size, int(255 * glow))
    d = ImageDraw.Draw(m)
    for x0, y0, x1, y1, s in mask or []:
        d.rectangle([x0 * k, y0 * k, x1 * k - 1, y1 * k - 1], fill=int(255 * s))
    items[atlas].append(dict(id=sid, img=img.convert("RGB"), mask=m, w=w_m, h=h_m))


GOODS = [(0.02, 0.75, 0.75), (0.08, 0.70, 0.85), (0.12, 0.65, 0.90), (0.33, 0.55, 0.55), (0.58, 0.65, 0.65), (0.60, 0.30, 0.85), (0.10, 0.25, 0.90), (0.0, 0.0, 0.92), (0.07, 0.55, 0.45), (0.38, 0.35, 0.75)]


def goods(r):
    """A shelf colour: printed boxes and bottles, no violet."""
    h, s, v = GOODS[r.randint(0, len(GOODS))]
    return tuple(int(255 * x) for x in colorsys.hsv_to_rgb(h, min(1, s * r.uniform(0.8, 1.15)), min(1, v * r.uniform(0.75, 1.05))))


def tategaki(c, x, y, txt, size, fill, bold=True, step=1.12):
    for i, ch in enumerate(txt):
        c.text(x, y + i * size * step, ch, size, fill, bold=bold)


def gradient(w, h, top, bottom):
    a = np.linspace(0, 1, h)[:, None, None]
    g = np.array(top)[None, None, :] * (1 - a) + np.array(bottom)[None, None, :] * a
    return Image.fromarray(np.repeat(g, w, 1).astype(np.uint8))


def on_gradient(w, h, top, bottom):
    c = Canvas(w, h, top)
    c.img.paste(gradient(c.img.width, c.img.height, top, bottom))
    c.d = ImageDraw.Draw(c.img)
    return c


# ------------------------------------------------------------------ vending machines (1.0 x 1.83 m)
# drinks of nobody: (name on the label, colour of the drink, colour of the label, colour of the cap)
DRINKS = [("緑茶", (150, 158, 62), (38, 112, 56), (236, 238, 232)), ("麦茶", (150, 88, 34), (196, 146, 52), (120, 62, 24)), ("天然水", (206, 224, 232), (52, 128, 196), (232, 240, 246)), ("紅茶", (170, 78, 28), (158, 34, 36), (222, 196, 120)),
          ("檸檬", (236, 214, 92), (244, 202, 30), (244, 244, 236)), ("炭酸", (196, 218, 226), (34, 66, 140), (200, 40, 40)), ("蜜柑", (240, 148, 34), (232, 108, 22), (246, 236, 214)), ("葡萄", (92, 34, 62), (108, 38, 78), (232, 232, 236)),
          ("黒豆", (52, 30, 20), (34, 30, 30), (196, 160, 84)), ("乳酸", (234, 238, 240), (56, 150, 206), (246, 248, 250))]
CANS = [("珈琲", (112, 62, 30), (230, 208, 160)), ("微糖", (196, 156, 60), (52, 32, 22)), ("無糖", (30, 32, 36), (206, 208, 212)), ("汁粉", (138, 28, 34), (244, 226, 190)), ("林檎", (190, 40, 36), (248, 244, 226)), ("牛乳", (204, 172, 130), (112, 58, 30)), ("番茄", (206, 62, 36), (250, 240, 226))]
PROFILE = {"pet": ([0, .012, .066, .070, .105, .125, .22, .30, .47, .52, .57, .955, .985, 1], [.34, .40, .40, .30, .30, .33, .72, .97, 1, .93, 1, 1, .95, .80]),
           "slim": ([0, .015, .085, .09, .13, .30, .36, .94, .98, 1], [.40, .46, .46, .36, .38, .92, 1, 1, .95, .80]),
           "can": ([0, .02, .035, .07, .93, .965, 1], [.76, .84, .84, 1, 1, .86, .80])}


def drink(kind, art, w, h):
    """One dummy of the shelf, w x h px (RGBA): the outline from PROFILE, round shading, the drink above the label and the label with its name."""
    ys = (np.arange(h) + 0.5) / h; half = np.interp(ys, *PROFILE[kind]) * w * 0.5; x = np.arange(w) + 0.5 - w * 0.5
    u = x[None, :] / half[:, None]; a = np.clip((half[:, None] - np.abs(x)[None, :]) + 0.5, 0, 1)
    if kind == "can":
        name, body, text = art; img = Image.new("RGB", (w, h), body); d = ImageDraw.Draw(img); d.rectangle([0, 0, w, int(h * .055)], fill=(206, 210, 214)); d.rectangle([0, int(h * .95), w, h], fill=(190, 194, 198))
        d.rectangle([0, int(h * .76), w, int(h * .80)], fill=text); d.ellipse([w * .14, h * .16, w * .86, h * .16 + w * .72], fill=text); lab = (.16, .16 + .72 * w / h, body, text)
    else:
        name, liquid, label, cap = art; img = Image.new("RGB", (w, h), liquid); d = ImageDraw.Draw(img); top = PROFILE[kind][0][2]
        d.rectangle([0, 0, w, int(h * top)], fill=cap); d.rectangle([0, int(h * (top + .004)), w, int(h * (top + .075))], fill=tuple(int(v * .5 + 110) for v in liquid))
        l0, l1 = (.34, .80) if kind == "pet" else (.38, .86); d.rectangle([0, int(h * l0), w, int(h * l1)], fill=label); d.rectangle([0, int(h * (l0 + .02)), w, int(h * (l0 + .035))], fill=(240, 238, 226)); d.rectangle([0, int(h * (l1 - .07)), w, int(h * (l1 - .03))], fill=(240, 238, 226))
        text = (250, 248, 238) if sum(label) < 520 else (40, 40, 60); lab = (l0 + .05, l1 - .09, label, text)
    fs = min(w * .62, (lab[1] - lab[0]) * h / len(name) * .95) if kind != "can" else w * .36; f = signs.font(fs / signs.SS, True)
    for i, ch in enumerate(name): d.text((w * (.5 if kind != "can" else .32 + .36 * i), h * (lab[0] + (lab[1] - lab[0]) * ((i + .5) / len(name) if kind != "can" else .5))), ch, font=f, fill=lab[3] if kind != "can" else lab[2], anchor="mm")
    v = np.clip(np.abs(u), 0, 1); shade = 0.34 + 0.66 * np.sqrt(1 - 0.94 * v * v); gl = np.exp(-((u + .46) / .10) ** 2) * .50 + np.exp(-((u - .72) / .07) ** 2) * .20
    gl = gl * ((ys > .02) & (ys < .97))[:, None]; p = np.asarray(img, dtype=np.float32) * shade[:, :, None]; p = p + (255 - p) * gl[:, :, None]
    p *= (0.86 + 0.14 * np.clip((1 - ys) * 3, 0, 1))[:, None, None]
    return Image.fromarray(np.dstack([np.clip(p, 0, 255), a * 255]).astype(np.uint8), "RGBA")


def vending(sid, body, seed, hot):
    W, H, S = 320, 586, signs.SS; light = sum(body) > 500
    c = Canvas(W, H, body); r = rng(seed); ink = (20, 110, 90) if light else body; panel = (20, 110, 90) if light else tuple(min(255, v + 26) for v in body)
    # pressed steel door: light on its left bow, dark towards the hinges
    u = np.linspace(0, 1, W * S); g = 0.80 + 0.24 * np.exp(-((u - .06) / .05) ** 2) + 0.10 * np.exp(-((u - .5) / .4) ** 2) - 0.30 * np.exp(-((u - 1) / .03) ** 2) - 0.25 * np.exp(-(u / .012) ** 2)
    c.img = Image.fromarray(np.clip(np.asarray(c.img, dtype=np.float32) * g[None, :, None], 0, 255).astype(np.uint8)); c.d = ImageDraw.Draw(c.img)
    dark = tuple(int(v * 0.45) for v in body); c.rect(0, 0, W, 5, dark)
    x0, y0, x1, y1 = 18, 44, W - 18, 352
    c.rect(x0 - 6, 10, x1 + 6, y1 + 6, (24, 25, 28), radius=6); c.rect(x0, 14, x1, 38, (244, 244, 238)); c.text(W / 2, 26, "つめた〜い  のみもの" if not hot else "お茶・コーヒー・炭酸", 17, ink, bold=True)
    rows, cols = 3, 8; rh = (y1 - y0) / rows; cw = (x1 - x0) / cols
    for i in range(rows):
        top = y0 + i * rh; base = top + rh - 25
        # white back wall lit by the tube over the shelf, the shadow of the goods at its foot
        c.img.paste(gradient(c.s(x1) - c.s(x0), c.s(rh), (214, 224, 230), (92, 104, 118)), (c.s(x0), c.s(top))); c.rect(x0, top, x1, top + 3, (255, 255, 255)); c.rect(x0, top + 3, x1, top + 5, (150, 160, 168))
        j = 0; price = {}
        while j < cols:
            n = min(cols - j, 1 + (r.rand() < .45)); can = i == 2 or (i == 1 and r.rand() < .35)
            kind = "can" if can else ("pet" if i == 0 else "slim"); q = r.randint(len(CANS if can else DRINKS)); art = (CANS if can else DRINKS)[q]; p = 110 + 10 * (q % 3) + (30 if kind == "pet" else 0 if can else 20)
            w = cw * (.80 if kind == "pet" else .74); h = (rh - 34) * (1 if kind == "pet" else .84) if not can else min(rh - 40, w * 2.05)
            im = drink(kind, art, c.s(w), c.s(h))
            for k in range(j, j + n):
                cx = x0 + (k + .5) * cw; sh = Image.new("RGBA", (c.s(cw), c.s(7)), (20, 26, 34, 120)); c.img.paste(sh, (c.s(cx - cw / 2), c.s(base - 4)), sh); c.img.paste(im, (c.s(cx - w / 2), c.s(base - h)), im); price[k] = p
            j += n
        c.d = ImageDraw.Draw(c.img); strip = (186, 40, 36) if hot and i == 2 else (30, 84, 170)
        c.rect(x0, base, x1, base + 2, (238, 242, 244)); c.rect(x0, base + 2, x1, top + rh, (40, 42, 46))
        for k in range(cols):
            cx = x0 + (k + .5) * cw; c.rect(cx - 15, base + 4, cx + 15, base + 15, (236, 238, 234), radius=1); c.text(cx - 1, base + 9.5, "%d円" % price[k], 10, INK, bold=True); c.rect(cx - 15, base + 16, cx + 15, base + 23, strip, radius=2)
            c.ellipse(cx - 2.2, base + 17.3, cx + 2.2, base + 21.7, (170, 240, 190))
    # lower door: card reader, coins, notes, the panel with a wave, flap, address plate
    c.rect(196, 370, 300, 474, (30, 32, 36), radius=6); c.rect(199, 373, 297, 471, (178, 182, 186), radius=5)
    c.rect(206, 380, 254, 398, (14, 34, 20), radius=2); c.text(230, 389, "0", 14, (120, 240, 150), bold=True); c.rect(262, 380, 290, 398, (60, 62, 66), radius=2); c.rect(272, 383, 280, 395, (12, 12, 14))
    c.rect(206, 406, 254, 418, (22, 22, 26), radius=2); c.rect(210, 411, 250, 413, (90, 210, 130)); c.ellipse(266, 404, 286, 424, (120, 124, 128)); c.ellipse(270, 408, 282, 420, (196, 60, 50))
    c.rect(206, 430, 290, 464, (26, 62, 142), radius=5); c.text(248, 441, "ICカード", 12, WHITE, bold=True); c.text(248, 455, "タッチしてください", 8.5, (190, 214, 250), bold=True)
    c.rect(24, 370, 184, 474, panel, radius=6); wave = tuple(min(255, int(v * .55 + 105)) for v in panel); pts = [(26 + t * 156 / 40, 452 + 5 * math.sin(t * .55)) for t in range(41)]
    c.poly(pts + [(182, 470), (26, 470)], wave); c.text(104, 400, "おいしい", 23, WHITE, bold=True); c.text(104, 430, "ひとやすみ", 23, WHITE, bold=True)
    c.rect(30, 488, W - 30, 552, (14, 14, 16), radius=6); c.img.paste(gradient(c.s(W - 76), c.s(34), (92, 96, 102), (34, 36, 40)), (c.s(38), c.s(494))); c.d = ImageDraw.Draw(c.img); c.rect(38, 526, W - 38, 528, (120, 124, 128)); c.text(W / 2, 511, "取出口", 12, (206, 208, 210), bold=True)
    c.rect(W - 96, 558, W - 30, 570, (232, 230, 220)); c.rect(W - 92, 561, W - 40, 562.5, (90, 92, 96)); c.rect(W - 92, 565, W - 56, 566.5, (90, 92, 96)); c.rect(0, 574, W, H, (26, 26, 28))
    m = [(x0, 14, x1, 38, 0.55), (x0, y0, x1, y1, 0.66), (208, 382, 252, 396, 0.9), (208, 409, 252, 415, 0.9), (206, 430, 290, 464, 0.45), (24, 370, 184, 474, 0.22)]
    for i in range(rows): m += [(x0, y0 + i * rh, x1, y0 + i * rh + 3, 1.0), (x0, y0 + (i + 1) * rh - 23, x1, y0 + (i + 1) * rh, 0.42)]
    add("station", sid, c, 1.0, 1.83, 0.03, m, k=1.25)


# ------------------------------------------------------------------ posters (0.73 x 1.03 m, B1)
PW, PH = 296, 416


def printed(c, seed, amount=1.0):
    """What makes a flat drawing a sheet of paper behind glass: uneven ink, two folds, light from the frame's tube that falls off to the sides."""
    w, h = c.img.size; n = noise(256, 5, seed + 900, 4); f = np.asarray(Image.fromarray(((n * 0.5 + 0.5) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), dtype=np.float32) / 255.0 - 0.5
    x = np.linspace(-1, 1, w)[None, :]; y = np.linspace(-1, 1, h)[:, None]; m = 1.0 + 0.22 * f * amount - 0.13 * amount * np.abs(x) ** 3 - 0.10 * amount * np.abs(y) ** 4
    for at, k in ((-0.02, 0.06), (0.012, -0.05)): m = m + k * amount * np.exp(-((y - at + 0.01 * np.sin(x * 3 + seed)) / 0.012) ** 2)
    a = np.asarray(c.img, dtype=np.float32) * m[:, :, None] + 5.0 * amount
    c.img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); c.d = ImageDraw.Draw(c.img); return c


def poster(sid, c, note=None):
    add("station", sid, printed(c, sum(map(ord, sid))), 0.73, 1.03, 0.5, k=0.86)


def doll(c, cx, by, s, robe, face=(246, 236, 222), crown=True):
    """A seated court doll: robe as stacked triangles, white face, black hair."""
    dark = tuple(int(v * 0.6) for v in robe); light = tuple(min(255, int(v * 1.25) + 18) for v in robe)
    c.poly([(cx - s, by), (cx + s, by), (cx + s * 0.42, by - s * 1.05), (cx - s * 0.42, by - s * 1.05)], robe)
    c.poly([(cx - s, by), (cx - s * 0.62, by), (cx - s * 0.2, by - s * 1.0), (cx - s * 0.42, by - s * 1.05)], dark)
    c.poly([(cx + s, by), (cx + s * 0.62, by), (cx + s * 0.2, by - s * 1.0), (cx + s * 0.42, by - s * 1.05)], light)
    c.poly([(cx - s * 0.26, by - s * 1.06), (cx + s * 0.26, by - s * 1.06), (cx, by - s * 0.52)], (250, 246, 236))
    c.poly([(cx - s * 0.14, by - s * 1.06), (cx + s * 0.14, by - s * 1.06), (cx, by - s * 0.70)], (196, 40, 40))
    c.ellipse(cx - s * 0.38, by - s * 1.82, cx + s * 0.38, by - s * 1.0, (22, 20, 24))
    c.ellipse(cx - s * 0.27, by - s * 1.68, cx + s * 0.27, by - s * 1.02, face)
    c.rect(cx - s * 0.27, by - s * 1.72, cx + s * 0.27, by - s * 1.50, (22, 20, 24), radius=s * 0.1)
    if crown:
        c.poly([(cx - s * 0.2, by - s * 1.80), (cx, by - s * 2.15), (cx + s * 0.2, by - s * 1.80)], (222, 178, 60))


def posters():
    W, H = PW, PH
    # summer festival: night blue, fireworks, lantern row
    c = on_gradient(W, H, (16, 22, 66), (92, 34, 84))
    r = rng(5)
    for cx, cy, R, col in [(78, 96, 62, (255, 190, 70)), (208, 70, 50, (120, 214, 255)), (230, 172, 44, (255, 120, 150)), (120, 186, 34, (180, 255, 170))]:
        for k in range(28):
            a = k * math.tau / 28
            for q in (0.45, 0.7, 1.0):
                x, y = cx + math.cos(a) * R * q, cy + math.sin(a) * R * q; s = 1.4 + 1.6 * q
                c.ellipse(x - s, y - s, x + s, y + s, col)
        c.ellipse(cx - 4, cy - 4, cx + 4, cy + 4, WHITE)
    c.line([(0, 214), (W / 2, 236), (W, 214)], (60, 40, 40), 2)
    for k in range(7):
        x = 22 + k * 42; y = 226 + 14 * math.sin(math.pi * (k + 0.5) / 7)
        c.ellipse(x - 15, y, x + 15, y + 36, (236, 70, 50) if k % 2 == 0 else (250, 226, 170)); c.rect(x - 7, y - 3, x + 7, y + 3, (30, 24, 24)); c.rect(x - 7, y + 33, x + 7, y + 39, (30, 24, 24))
    c.text(W / 2, 312, "夏まつり", 58, (255, 236, 150), bold=True)
    c.text(W / 2, 360, "盆おどり ・ 縁日 ・ 花火", 21, WHITE, bold=True); c.text(W / 2, 391, "会場  駅前通り", 17, (230, 220, 240))
    poster("poster_festival", c)

    # town of dolls
    c = Canvas(W, H, (238, 226, 200))
    c.rect(0, 250, W, 330, (176, 34, 40)); c.rect(0, 250, W, 258, (222, 178, 60)); c.rect(0, 322, W, 330, (222, 178, 60))
    c.rect(18, 70, W - 18, 250, (206, 164, 78))
    for k in range(1, 6):
        c.rect(18 + k * (W - 36) / 6 - 1, 70, 18 + k * (W - 36) / 6 + 1, 250, (176, 134, 56))
    doll(c, 92, 250, 56, (40, 70, 130)); doll(c, 206, 250, 56, (196, 52, 78))
    c.text(W / 2, 38, "人形のまち", 44, (120, 24, 30), bold=True)
    c.text(W / 2, 290, "職人の手しごと展", 32, WHITE, bold=True); c.text(W / 2, 358, "絵付け体験もできます", 22, INK, bold=True); c.text(W / 2, 390, "入場無料", 20, (176, 34, 40), bold=True)
    poster("poster_dolls", c)

    # phone manners
    c = Canvas(W, H, (250, 208, 40))
    c.text(W / 2, 48, "歩きスマホは", 38, INK, bold=True); c.text(W / 2, 94, "危険です", 46, (200, 30, 30), bold=True)
    c.ellipse(46, 128, 250, 332, WHITE); c.ellipse(46, 128, 250, 332, None, outline=(200, 30, 30), width=15)
    c.ellipse(120, 150, 156, 186, INK); c.poly([(118, 194), (158, 194), (164, 256), (112, 256)], INK); c.poly([(112, 254), (136, 254), (112, 312), (92, 306)], INK); c.poly([(142, 254), (164, 254), (184, 306), (164, 312)], INK)
    c.poly([(152, 200), (186, 226), (178, 236), (146, 216)], INK); c.rect(180, 204, 196, 234, (40, 90, 190), radius=2)
    c.line([(80, 160), (218, 302)], (200, 30, 30), 13)
    c.text(W / 2, 366, "立ち止まって 使いましょう", 22, INK, bold=True); c.text(W / 2, 394, "ホーム・階段では とくにご注意ください", 14, INK)
    poster("poster_manners", c)

    # queue politely
    c = Canvas(W, H, (232, 240, 244))
    c.rect(0, 0, W, 96, (0, 112, 130)); c.text(W / 2, 34, "整列乗車に", 32, WHITE, bold=True); c.text(W / 2, 72, "ご協力ください", 32, WHITE, bold=True)
    for k, col in enumerate([(230, 110, 60), (70, 130, 190), (90, 160, 90), (170, 100, 160), (220, 170, 50)]):
        x = 44 + k * 52; h = [96, 112, 88, 104, 78][k]
        c.ellipse(x - 14, 300 - h - 30, x + 14, 300 - h - 2, (240, 206, 176)); c.poly([(x - 17, 300 - h), (x + 17, 300 - h), (x + 20, 300), (x - 20, 300)], col)
    c.rect(0, 300, W, 312, (250, 204, 20)); c.rect(0, 312, W, 324, (140, 144, 150))
    c.text(W / 2, 356, "降りる方が お先です", 26, (0, 90, 110), bold=True); c.text(W / 2, 392, "2列に並んで お待ちください", 18, INK)
    poster("poster_queue", c)

    # lost property
    c = Canvas(W, H, (30, 66, 120))
    c.text(W / 2, 44, "お忘れ物は", 40, WHITE, bold=True); c.text(W / 2, 92, "ありませんか？", 36, (250, 214, 60), bold=True)
    c.rect(24, 124, W - 24, 330, (222, 232, 240), radius=10)
    c.poly([(96, 150), (150, 200), (42, 200)], (220, 70, 80)); c.rect(94, 198, 98, 282, (90, 60, 40)); c.line([(96, 282), (104, 292), (112, 284)], (90, 60, 40), 5)
    c.rect(176, 160, 212, 226, (30, 32, 36), radius=6); c.rect(180, 168, 208, 214, (110, 180, 230))
    c.rect(150, 252, 246, 314, (150, 96, 50), radius=8); c.line([(176, 254), (182, 236), (214, 236), (220, 254)], (110, 66, 30), 6); c.rect(192, 268, 204, 280, (222, 178, 60))
    c.text(W / 2, 362, "お気づきの際は 駅係員まで", 20, WHITE, bold=True); c.text(W / 2, 390, "傘 ・ スマートフォン ・ かばん", 16, (200, 214, 232))
    poster("poster_lost", c)

    # castle-town walk
    c = on_gradient(W, H, (150, 206, 226), (240, 240, 214))
    c.poly([(0, 210), (60, 168), (130, 206), (210, 158), (W, 204), (W, 260), (0, 260)], (120, 170, 120))
    c.poly([(0, 252), (W, 236), (W, 330), (0, 330)], (88, 142, 84)); c.poly([(120, 330), (196, 330), (168, 240), (160, 240)], (226, 206, 160))
    for x, s in [(34, 1.0), (92, 0.8), (244, 1.05)]:
        c.rect(x - 24 * s, 262 - 30 * s, x + 24 * s, 270, (236, 230, 214)); c.poly([(x - 34 * s, 262 - 28 * s), (x + 34 * s, 262 - 28 * s), (x + 18 * s, 262 - 52 * s), (x - 18 * s, 262 - 52 * s)], (62, 66, 76)); c.rect(x - 7 * s, 262 - 14 * s, x + 7 * s, 270, (96, 66, 44))
    c.text(W / 2, 50, "城下町さんぽ", 42, (30, 60, 90), bold=True); c.text(W / 2, 96, "駅から歩いて めぐる半日", 20, (30, 60, 90), bold=True)
    c.rect(0, 330, W, H, (30, 60, 90)); c.text(W / 2, 358, "古い町なみと 水辺の公園", 21, WHITE, bold=True); c.text(W / 2, 390, "約5km  地図は駅の窓口で", 16, (200, 220, 236))
    poster("poster_walk", c)

    # heat
    c = Canvas(W, H, (242, 116, 40))
    c.ellipse(76, 112, 220, 256, (255, 214, 60))
    for k in range(12):
        a = k * math.tau / 12; x, y = 148 + math.cos(a) * 92, 184 + math.sin(a) * 92; x2, y2 = 148 + math.cos(a) * 114, 184 + math.sin(a) * 114
        c.line([(x, y), (x2, y2)], (255, 214, 60), 9)
    c.rect(126, 144, 170, 232, (120, 200, 236), radius=8); c.rect(134, 130, 162, 146, WHITE, radius=3); c.rect(126, 176, 170, 206, WHITE); c.text(148, 191, "水", 24, (30, 110, 190), bold=True)
    c.text(W / 2, 48, "熱中症に注意", 42, WHITE, bold=True); c.text(W / 2, 326, "こまめに 水分を", 32, WHITE, bold=True); c.text(W / 2, 364, "とりましょう", 32, WHITE, bold=True); c.text(W / 2, 398, "気分が悪いときは 駅係員へ", 16, (90, 30, 10), bold=True)
    poster("poster_heat", c)

    # card at the gate
    c = Canvas(W, H, (240, 244, 240))
    c.rect(0, 0, W, 108, (20, 130, 90)); c.text(W / 2, 36, "改札機には", 30, WHITE, bold=True); c.text(W / 2, 78, "しっかり 1秒", 38, (255, 236, 120), bold=True)
    c.poly([(40, 306), (256, 306), (226, 236), (70, 236)], (80, 84, 92)); c.ellipse(108, 244, 188, 292, (40, 90, 210)); c.ellipse(108, 244, 188, 292, None, outline=WHITE, width=6)
    c.poly([(88, 150), (202, 134), (214, 208), (100, 226)], (70, 170, 120)); c.poly([(96, 158), (150, 150), (153, 170), (99, 178)], (230, 240, 230))
    for k in range(3):
        c.line([(228 + k * 13, 150 - k * 6), (236 + k * 13, 178), (230 + k * 13, 206 + k * 6)], (20, 130, 90), 5)
    c.text(W / 2, 346, "タッチしてください", 28, INK, bold=True); c.text(W / 2, 384, "残高は あらかじめご確認ください", 16, INK)
    poster("poster_touch", c)


# ------------------------------------------------------------------ boards and maps
STATIONS = [("大宮", "01"), ("北大宮", "02"), ("大宮公園", "03"), ("大和田", "04"), ("七里", "05"), ("岩槻", "06"), ("東岩槻", "07"), ("豊春", "08"), ("八木崎", "09"), ("春日部", "10")]


TRAINS = os.path.join(ROOT, "Assets", "Iwatsuki", "Layout", "iwatsuki_trains.json")
sheet_times = {}                  # station -> direction -> the times on its sheet; goes into art.json, checked against the trains by --check


def departures(station, direction):
    """[(hour, minute, type, destination)] in the order of the service day, as the boards show them: RailTimetable.At and Hhmm (the second is cut off).
    direction 0 = east (Kasukabe, Kashiwa), 1 = west (Omiya)."""
    f = json.load(open(TRAINS, encoding="utf-8")); dwell = f["dwellSeconds"] / 60.0; out = []
    for t in f["trains"]:
        if t["dir"] != direction or (station == "higashi" and t["type"] != "local"): continue                     # expresses pass Higashi-Iwatsuki (RailNames.StopsAt)
        if station == "iwatsuki": dep = t["event"] + (0 if direction == 0 else dwell)
        else: dep = t["event"] + t["nextArr"] + dwell if direction == 0 else t["event"] + t["prevDep"]
        m = int(math.floor(dep + 1e-6)) % 1440; out.append((m // 60, m % 60, t["type"], t["dest"]))
    return sorted(out, key=lambda q: ((q[0] - 4) % 24, q[1]))


def timetable(sid, station, name, tracks):
    """The case 0.9 x 1.2 m: every train of the day at this station (critic: finding R4R-3)."""
    W, H = 360, 480; red, green = (200, 40, 34), (20, 120, 70)
    c = Canvas(W, H, (244, 244, 240)); c.rect(0, 0, W, 42, NAVY); c.text(12, 21, name, 25, WHITE, bold=True, anchor="lm"); c.text(W - 12, 21, "発車時刻表  平日", 16, WHITE, bold=True, anchor="rm")
    sheet_times[station] = {}
    for col, (direction, title, tint) in enumerate([(1, "%d番線  大宮方面" % tracks[0], (30, 80, 160)), (0, "%d番線  春日部・柏方面" % tracks[1], (196, 92, 20))]):
        x0 = 6 + col * 176; w = 172; rows = {}
        for h, m, kind, dest in departures(station, direction): rows.setdefault(h, []).append((m, red if kind != "local" else green if dest not in ("omiya", "kashiwa") else INK))
        sheet_times[station]["west" if direction else "east"] = ["%02d:%02d" % (h, m) for h in rows for m, _ in rows[h]]
        c.rect(x0, 48, x0 + w, 67, tint); c.text(x0 + w / 2, 57.5, title, 13, WHITE, bold=True, max_w=w - 8); lines = sum((len(v) + 7) // 8 for v in rows.values()); unit = 388.0 / (lines + 0.35 * len(rows)); y = 70.0
        for k, (h, times) in enumerate(rows.items()):
            n = (len(times) + 7) // 8; rh = unit * (n + 0.35); c.rect(x0, y, x0 + w, y + rh - 0.8, (226, 232, 240) if k % 2 else (252, 252, 250)); c.rect(x0, y, x0 + 20, y + rh - 0.8, tint); c.text(x0 + 10, y + rh / 2, str(h), 12.5, WHITE, bold=True)
            for j, (m, ink) in enumerate(times): c.text(x0 + 30.5 + (j % 8) * 18.6, y + unit * (0.175 + 0.5 + j // 8), "%02d" % m, 10.8, ink, bold=True)
            y += rh
    if station == "iwatsuki": c.text(90, 470, "赤 = 区間急行", 9.5, red, bold=True, anchor="lm")
    c.text(8, 470, "緑 = 途中どまり", 9.5, green, bold=True, anchor="lm"); c.text(W - 8, 470, "時刻は変わることがあります", 9, (110, 114, 120), anchor="rm")
    add("station", sid, c, 0.9, 1.2)


def check():
    """The times on the sheets (art.json) are those of the trains. Exit code 1 if not: run this file again."""
    d = json.load(open(os.path.join(OUT, "art.json"), encoding="utf-8")); p = next((a["printed"] for a in d if "printed" in a), {}); bad = 0
    for st, sid in (("iwatsuki", "timetable"), ("higashi", "h_timetable")):
        there = any(i["id"] == sid for a in d for i in a["items"])
        for direction, k in ((1, "west"), (0, "east")):
            want = ["%02d:%02d" % q[:2] for q in departures(st, direction)]; got = p.get(st, {}).get(k); ok = there and got == want; bad += not ok
            print("%s printed timetable %s %s: %s" % ("PASS" if ok else "FAIL", st, k, "%d trains, first %s, last %s" % (len(want), want[0], want[-1]) if ok else "not the trains of iwatsuki_trains.json"))
    return 1 if bad else 0


def boards():
    timetable("timetable", "iwatsuki", "岩槻駅", (1, 3)); timetable("h_timetable", "higashi", "東岩槻駅", (1, 2))

    # line map 2.4 x 0.6
    W, H = 768, 192
    c = Canvas(W, H, (246, 246, 242)); c.rect(0, 0, W, 34, NAVY); c.text(16, 17, "路線図", 21, WHITE, bold=True, anchor="lm"); c.text(96, 18, "Route Map", 14, (200, 208, 224), anchor="lm")
    c.line([(40, 126), (W - 40, 126)], (0, 140, 205), 12)
    for k, (n, num) in enumerate(STATIONS):
        x = 48 + k * (W - 96) / 9; here = n == "岩槻"
        c.ellipse(x - 13, 113, x + 13, 139, (220, 40, 40) if here else WHITE, outline=(0, 90, 150), width=3); c.text(x, 158, n, 17, (200, 30, 30) if here else INK, bold=True, max_w=70); c.text(x, 178, "TD-" + num, 11, (110, 114, 120))
        c.text(x, 96, "%d分" % (abs(k - 5) * 3 + 0) if not here else "当駅", 13, (200, 30, 30) if here else (70, 74, 80), bold=here)
    c.text(W / 2, 60, "所要時間はめやすです", 13, (110, 114, 120))
    add("station", "routemap", c, 2.4, 0.6)

    # area map 1.35 x 1.0
    W, H = 432, 320
    c = Canvas(W, H, (238, 236, 226)); r = rng(17)
    for k in range(46):
        x, y = r.randint(0, W), r.randint(40, H); w, h = r.randint(18, 46), r.randint(14, 34); c.rect(x, y, x + w, y + h, (222, 214, 198) if k % 5 else (190, 214, 176))
    for pts, w in [([(0, 120), (W, 96)], 11), ([(214, 40), (226, H)], 13), ([(60, 40), (84, H)], 8), ([(340, 40), (330, H)], 8), ([(0, 214), (W, 232)], 9), ([(0, 280), (226, 268), (W, 300)], 6)]:
        c.line(pts, WHITE, w)
    c.line([(0, 176), (W, 158)], (60, 64, 72), 6); c.rect(196, 154, 252, 180, (0, 120, 190), radius=3); c.text(224, 167, "岩槻駅", 15, WHITE, bold=True)
    c.poly([(224, 184), (216, 200), (232, 200)], (210, 40, 40)); c.text(224, 210, "現在地", 13, (210, 40, 40), bold=True)
    for x, y, t in [(120, 86, "市民会館"), (300, 78, "図書館"), (360, 200, "小学校"), (120, 246, "商店街"), (286, 268, "公園"), (54, 140, "郵便局")]:
        c.text(x, y, t, 13, (60, 64, 72), bold=True)
    c.rect(0, 0, W, 38, (0, 110, 84)); c.text(14, 19, "駅周辺ご案内図", 21, WHITE, bold=True, anchor="lm")
    add("station", "areamap", c, 1.35, 1.0)

    # notice board 1.8 x 0.95: green felt, pinned sheets
    W, H = 576, 304
    c = Canvas(W, H, (44, 84, 66)); r = rng(23)
    c.rect(0, 0, W, 28, (230, 230, 224)); c.text(W / 2, 14, "お 知 ら せ", 19, INK, bold=True)
    for x, y, w, h, tint, head in [(16, 44, 118, 164, WHITE, "駐輪場のご案内"), (146, 40, 104, 146, (250, 240, 180), "忘れ物について"), (262, 48, 132, 96, WHITE, "工事のお知らせ"), (406, 42, 152, 212, (222, 236, 246), "町内のもよおし"),
                                   (24, 222, 104, 72, (246, 214, 214), "献血のお願い"), (150, 200, 96, 92, WHITE, "清掃ボランティア"), (264, 160, 126, 132, (226, 244, 216), "花いっぱい運動")]:
        c.rect(x + 3, y + 3, x + w + 3, y + h + 3, (28, 56, 44)); c.rect(x, y, x + w, y + h, tint); c.text(x + w / 2, y + 16, head, 14, (180, 40, 40) if r.rand() > 0.5 else (30, 60, 130), bold=True, max_w=w - 12)
        for q in range(int((h - 40) / 10)):
            c.rect(x + 9, y + 32 + q * 10, x + 9 + (w - 18) * r.uniform(0.55, 1.0), y + 35 + q * 10, (120, 122, 126))
        c.ellipse(x + w / 2 - 3, y + 1, x + w / 2 + 3, y + 7, (210, 50, 40))
    add("station", "notice", c, 1.8, 0.95, 0.0, k=0.86)

    # leaflet rack 0.7 x 1.2
    W, H = 224, 384
    c = Canvas(W, H, (70, 72, 76)); r = rng(29)
    c.rect(0, 0, W, 34, (0, 110, 84)); c.text(W / 2, 17, "ご自由にお取りください", 16, WHITE, bold=True)
    for j in range(4):
        for i in range(4):
            x, y = 10 + i * 53, 44 + j * 84; col = goods(r)
            c.rect(x, y, x + 46, y + 66, col); c.rect(x + 5, y + 7, x + 41, y + 19, WHITE); c.rect(x + 5, y + 26, x + 41, y + 48, tuple(int(v * 0.6) for v in col)); c.rect(x - 3, y + 54, x + 50, y + 78, (96, 98, 102))
    add("station", "leaflets", c, 0.7, 1.2, 0.0)


# ------------------------------------------------------------------ gates, machines
def machines():
    W = 96
    c = Canvas(W, W, (10, 14, 12)); arrow(c, W / 2, W / 2, 70, "up", (60, 235, 120)); add("station", "gate_go", c, 0.16, 0.16, 1.0)
    c = Canvas(W, W, (14, 10, 10)); c.ellipse(12, 12, 84, 84, (235, 50, 40)); c.rect(24, 40, 72, 56, WHITE); add("station", "gate_stop", c, 0.16, 0.16, 1.0)
    c = Canvas(W, W, (26, 28, 34)); c.ellipse(6, 6, 90, 90, (235, 240, 250)); c.ellipse(15, 15, 81, 81, (30, 90, 230)); c.text(48, 40, "IC", 30, WHITE, bold=True); c.text(48, 63, "タッチ", 15, WHITE, bold=True)
    add("station", "gate_reader", c, 0.16, 0.16, 0.8)

    # touch page of the ticket machine 0.80 x 0.60, the message window of the game stands in the middle (0.45 x 0.35 at 2 cm over the centre)
    for sid, title, tint, left, right, fares in [
            ("tm_page", "きっぷ ・ チャージ", (24, 76, 160), ["きっぷ", "チャージ", "領収書"], ["おとな", "こども", "2人", "3人"], ["160", "180", "210", "250", "320", "400"]),
            ("fa_page", "のりこし精算", (206, 150, 20), ["精算", "チャージ", "履歴"], ["おとな", "こども", "係員", "取消"], ["10", "20", "30", "50", "80", "90"])]:
        W, H = 480, 360
        c = Canvas(W, H, (206, 220, 234)); c.rect(0, 0, W, 52, tint); c.text(16, 26, title, 26, WHITE, bold=True, anchor="lm"); c.text(W - 14, 27, "English", 15, WHITE, anchor="rm")
        c.rect(100, 58, 380, 280, (8, 18, 44))                                    # behind the game's own screen
        for k, t in enumerate(left):
            y = 62 + k * 73; c.rect(8, y, 94, y + 66, (40, 120, 200) if k else (226, 110, 40), radius=7); c.text(51, y + 33, t, 20, WHITE, bold=True, max_w=78)
        for k, t in enumerate(right):
            y = 62 + k * 55; c.rect(386, y, 472, y + 48, (60, 150, 100) if k < 2 else (120, 130, 150), radius=6); c.text(429, y + 24, t, 18, WHITE, bold=True, max_w=78)
        for k, t in enumerate(fares):
            x = 8 + k * 78; c.rect(x, 290, x + 72, 350, (250, 250, 250), radius=6); c.rect(x, 338, x + 72, 350, tint); c.text(x + 36, 315, t + "円", 23, (20, 40, 90), bold=True)
        add("station", sid, c, 0.80, 0.60, 0.7)

    # machines that nobody can use (critic, round 3, point 20: not three times the same page): the whole page, without the game's window (StationBuilder.Deck.cs MachineBody)
    W, H = 480, 360
    c = Canvas(W, H, (9, 11, 15))                                              # out of order: the page is off, a sheet of paper is stuck over it with tape, somebody wrote it in a hurry
    for k in range(H // 6): c.rect(0, k * 6, W, k * 6 + 1, (13, 15, 20))
    c.text(20, 22, "E-21", 14, (170, 60, 46), bold=True, anchor="lm"); m = c.img.copy(); sh = Canvas(W, H, PAPER); sh.text(W / 2, 92, "故 障 中", 72, (176, 30, 26), bold=True); sh.text(W / 2, 162, "となりの機械を", 34, INK, bold=True); sh.text(W / 2, 206, "ご利用ください", 34, INK, bold=True); sh.text(W / 2, 256, "Out of order", 24, (70, 72, 78)); sh.text(W - 52, 306, "駅係員", 20, INK, bold=True, anchor="rm")
    q = printed(sh, 31, 1.3).img.resize((sh.img.width * 74 // 100, sh.img.height * 74 // 100), Image.LANCZOS).convert("RGBA").rotate(2.6, expand=True, resample=Image.BICUBIC); x0, y0 = c.s(W * 0.13), c.s(30); sd = Image.new("RGBA", q.size, (0, 0, 0, 170)); m.paste(sd, (x0 + 14, y0 + 18), q.getchannel("A")); m.paste(q, (x0, y0), q)
    c.img = m; c.d = ImageDraw.Draw(c.img)
    for x, y, a in ((78, 56, -40), (404, 40, 48), (74, 290, 42), (424, 276, -44)):
        dx, dy = math.cos(math.radians(a)) * 24, math.sin(math.radians(a)) * 24; nx, ny = -dy * 0.36, dx * 0.36; c.poly([(x - dx - nx, y - dy - ny), (x + dx - nx, y + dy - ny), (x + dx + nx, y + dy + ny), (x - dx + nx, y - dy + ny)], (196, 186, 150))
    add("station", "tm_broken", c, 0.80, 0.60, 0.02, [(8, 14, 100, 30, 0.8)], k=0.62)

    c = Canvas(W, H, (6, 9, 15)); c.rect(0, 0, W, 3, (12, 16, 24)); c.text(W / 2, 150, "ただいま休止中です", 27, (74, 96, 132), bold=True); c.text(W / 2, 184, "Closed", 15, (54, 70, 98)); c.text(W - 14, 344, "05:00 -", 13, (54, 70, 98), anchor="rm"); add("station", "tm_sleep", c, 0.80, 0.60, 0.7, k=0.4)      # asleep: the light of the tube behind the page is off

    # money panel under the page 0.80 x 0.30; "_off": no lamp is lit
    W, H = 480, 180
    for sid, on in (("tm_money", True), ("tm_money_off", False)):
        c = Canvas(W, H, (58, 60, 66))
        for x0, y0, x1, y1, t, col in [(16, 22, 168, 96, "紙幣", (90, 210, 130)), (188, 22, 262, 96, "硬貨", (90, 210, 130)), (282, 22, 464, 96, "ICカード", (90, 150, 250))]:
            c.rect(x0, y0, x1, y1, (196, 200, 204), radius=6); c.rect(x0 + 5, y0 + 5, x1 - 5, y1 - 5, (24, 25, 28), radius=4); c.rect(x0 + 14, y0 + 34, x1 - 14, y0 + 46, col if on else (40, 44, 46)); c.text((x0 + x1) / 2, y0 + 18, t, 14, WHITE if on else (120, 122, 126), bold=True)
        c.rect(16, 118, 300, 168, (18, 18, 20), radius=6); c.text(158, 143, "取り出し口", 16, (150, 154, 160))
        for k in range(6): c.ellipse(326 + k * 23, 134, 342 + k * 23, 150, (70, 230, 120) if on else (36, 48, 40) if k else (220, 60, 40))
        add("station", sid, c, 0.80, 0.30, 0.2 if on else 0.0, [(21, 48, 163, 74, 1.0), (193, 48, 257, 74, 1.0), (287, 48, 459, 74, 1.0), (320, 128, 464, 156, 1.0)] if on else [(324, 130, 344, 154, 1.0)], k=1.0 if on else 0.42)


# ------------------------------------------------------------------ small things
def small():
    W = 256
    c = Canvas(W, W, (244, 244, 238)); c.ellipse(0, 0, W, W, (30, 32, 36)); c.ellipse(10, 10, W - 10, W - 10, (246, 246, 240))
    for k in range(60):
        a = k * math.tau / 60; r0 = 92 if k % 5 == 0 else 104; w = 7 if k % 5 == 0 else 2.5
        c.line([(128 + math.sin(a) * r0, 128 - math.cos(a) * r0), (128 + math.sin(a) * 114, 128 - math.cos(a) * 114)], INK, w)
    for h in range(1, 13):
        a = h * math.tau / 12; c.text(128 + math.sin(a) * 75, 128 - math.cos(a) * 75, str(h), 27, INK, bold=True)
    add("station", "clock", c, 0.6, 0.6)

    c = Canvas(112, 224, (196, 30, 28)); c.rect(5, 5, 107, 219, (214, 40, 36), radius=4); c.rect(28, 58, 84, 172, (240, 238, 232), radius=4); c.rect(42, 82, 70, 160, (206, 34, 30), radius=8); c.rect(50, 68, 62, 84, INK)
    tategaki(c, 18, 74, "消火器", 17, WHITE); c.text(56, 30, "消火器", 25, WHITE, bold=True); c.text(56, 196, "FIRE EXTINGUISHER", 9, WHITE, bold=True)
    add("station", "extinguisher", c, 0.35, 0.70, 0.0)

    # recycling bins 1.2 x 0.95 (three openings)
    W, H = 384, 304
    c = Canvas(W, H, (150, 154, 158))
    for k, (t, e, col) in enumerate([("かん・びん", "Cans / Bottles", (40, 110, 190)), ("ペットボトル", "PET Bottles", (50, 150, 90)), ("もえるごみ", "Burnable", (196, 70, 50))]):
        x = 4 + k * 126; c.rect(x, 4, x + 122, H - 4, (176, 180, 184)); c.rect(x, 4, x + 122, 58, col); c.text(x + 61, 25, t, 18, WHITE, bold=True, max_w=112); c.text(x + 61, 46, e, 11, WHITE)
        c.ellipse(x + 32, 74, x + 90, 132, (120, 124, 128)); c.ellipse(x + 37, 79, x + 85, 127, (14, 14, 16)); c.rect(x + 8, 150, x + 114, 152, (130, 134, 138)); c.rect(x + 50, 280, x + 72, 292, (110, 112, 116))
    add("station", "bins", c, 1.2, 0.95, 0.0)

    # closed kiosk: header (lit weakly) and shutter 2.4 x 2.1
    W, H = 512, 448
    c = Canvas(W, H, (142, 146, 150))
    for y in range(74, H, 9):
        c.rect(0, y, W, y + 4, (164, 168, 172)); c.rect(0, y + 7, W, y + 9, (104, 108, 112))
    c.rect(0, 0, W, 70, (30, 92, 72)); c.text(120, 36, "売 店", 40, WHITE, bold=True); c.text(330, 28, "お弁当 ・ お茶 ・ 新聞", 22, WHITE, bold=True); c.text(330, 53, "KIOSK", 14, (200, 226, 216))
    c.rect(176, 190, 336, 270, (240, 238, 228)); c.text(256, 218, "本日の営業は", 19, INK, bold=True); c.text(256, 245, "終了しました", 19, INK, bold=True)
    c.rect(0, H - 10, W, H, (90, 92, 96))
    add("station", "kiosk", c, 2.4, 2.1, 0.0, [(0, 0, W, 70, 0.4)], k=0.8)

    # shelves of the shop behind the glass 3.5 x 2.8 (repeats twice)
    W, H = 448, 358
    c = Canvas(W, H, (206, 208, 204)); r = rng(41)
    c.rect(0, 0, W, 52, (240, 238, 228))
    for t, x, col in [("おにぎり", 70, (40, 120, 80)), ("お弁当", 190, (200, 70, 50)), ("飲みもの", 306, (40, 90, 170)), ("雑誌", 404, (90, 60, 130))]:
        c.rect(x - 50, 9, x + 50, 43, col, radius=4); c.text(x, 26, t, 20, WHITE, bold=True)
    for j in range(5):
        y = 58 + j * 60; c.rect(0, y, W, y + 52, (166, 168, 166)); x = 4
        while x < W - 6:
            w = r.randint(9, 24); h = r.randint(26, 46); col = goods(r)
            for q in range(r.randint(1, 4)):
                if x + w > W - 4: break
                c.rect(x, y + 52 - h, x + w - 1.5, y + 52, col); c.rect(x + 2, y + 52 - h * 0.7, x + w - 4, y + 52 - h * 0.42, (240, 240, 232)); x += w
            x += r.randint(0, 5)
        c.rect(0, y + 52, W, y + 60, (238, 238, 232))
        for q in range(12):
            c.rect(10 + q * 37, y + 53, 34 + q * 37, y + 59, (250, 220, 90) if q % 4 == 0 else WHITE)
    add("station", "shop", c, 3.5, 2.8, k=0.86)

    # ceiling light 0.6 x 1.72: white frame, two bright strips behind a grid
    W, H = 96, 276
    c = Canvas(W, H, (196, 200, 204)); c.rect(7, 7, W - 7, H - 7, (150, 158, 164))
    for x in (13, 52):
        c.rect(x, 12, x + 31, H - 12, (236, 244, 250)); c.rect(x + 9, 14, x + 22, H - 14, (255, 255, 255))
    for k in range(1, 6):
        c.rect(9, 7 + k * (H - 14) / 6 - 1, W - 9, 7 + k * (H - 14) / 6 + 1, (170, 178, 184))
    add("station", "led", c, 0.6, 1.72, 0.85)
    # taxi roof style rank sign, umbrella stand label, plants
    c = Canvas(128, 96, (96, 98, 102)); c.rect(4, 4, 124, 92, (120, 122, 126)); c.text(64, 34, "かさ立て", 22, WHITE, bold=True); c.text(64, 64, "UMBRELLA", 13, WHITE)
    add("station", "umbrella", c, 0.6, 0.45, 0.0)


# ------------------------------------------------------------------ train car
def car():
    # screens over the doors, 0.62 x 0.24 (own lit panel with dark text). lcd_map: the line, for trains in the stations; lcd_run: room for the
    # words the ride writes (RideWiring), the line small below
    W, H = 512, 198
    for sid in ("lcd_map", "lcd_run"):
        c = Canvas(W, H, (206, 222, 236)); c.rect(0, 0, W, 34, (26, 62, 120)); c.text(12, 17, "停車駅のご案内" if sid == "lcd_map" else "ただいま 走行中", 19, WHITE, bold=True, anchor="lm"); c.text(W - 12, 17, "ドアにご注意ください", 16, (250, 226, 120), bold=True, anchor="rm")
        y = 92 if sid == "lcd_map" else 164; c.line([(20, y), (W - 20, y)], (0, 110, 180), 13 if sid == "lcd_map" else 9)
        for k, (n, num) in enumerate(STATIONS):
            x = 30 + k * (W - 60) / 9; r = 11 if sid == "lcd_map" else 7; c.ellipse(x - r, y - r, x + r, y + r, WHITE, outline=(0, 70, 130), width=4 if sid == "lcd_map" else 3)
            if sid == "lcd_map": c.text(x, 130, n, 17, INK, bold=True, max_w=50); c.text(x, 156, "TD" + num, 13, (70, 76, 84), bold=True)
            elif k in (0, 5, 6, 9): c.text(x, 186, n, 14, INK, bold=True)
        add("car", sid, printed(c, len(sid), 0.7), 0.62, 0.24)

    # hanging adverts (B3 landscape 0.515 x 0.364), our own
    W, H = 320, 226
    c = Canvas(W, H, (252, 244, 222)); c.rect(0, 0, W, 54, (200, 44, 40)); c.text(W / 2, 28, "夏の冷たい麺", 34, WHITE, bold=True)
    for k in range(3):
        x = 58 + k * 102; c.ellipse(x - 44, 78, x + 44, 150, (60, 96, 150)); c.ellipse(x - 36, 84, x + 36, 140, (248, 240, 214)); c.ellipse(x - 14, 96, x + 14, 122, [(90, 160, 80), (226, 120, 60), (240, 200, 70)][k])
    c.text(W / 2, 178, "家でつくる 二十の献立", 25, INK, bold=True); c.text(W / 2, 208, "今月の料理特集  書店で発売中", 15, (110, 40, 30), bold=True)
    add("car", "ad_noodles", printed(c, len("ad_noodles"), 0.7), 0.515, 0.364, k=0.9)
    c = Canvas(W, H, (28, 92, 168)); c.text(W / 2, 40, "はじめての英会話", 36, WHITE, bold=True); c.rect(18, 74, W - 18, 146, (250, 224, 70), radius=8); c.text(W / 2, 110, "体験レッスン 無料", 32, (28, 60, 130), bold=True); c.text(W / 2, 176, "駅から歩いて3分", 24, WHITE, bold=True); c.text(W / 2, 206, "お仕事帰りにも", 17, (200, 222, 246), bold=True)
    add("car", "ad_english", printed(c, len("ad_english"), 0.7), 0.515, 0.364, k=0.9)
    c = on_gradient(W, H, (120, 190, 226), (236, 244, 236)); c.poly([(0, 160), (90, 96), (160, 142), (240, 80), (W, 150), (W, 226), (0, 226)], (70, 130, 90)); c.poly([(0, 190), (W, 168), (W, 226), (0, 226)], (40, 96, 70))
    c.text(W / 2, 40, "週末は、川と山へ。", 33, (20, 50, 90), bold=True); c.text(W / 2, 206, "日帰りハイキング 参加者募集", 19, WHITE, bold=True)
    add("car", "ad_hike", printed(c, len("ad_hike"), 0.7), 0.515, 0.364, k=0.9)
    c = Canvas(W, H, (246, 246, 250)); c.rect(0, 0, 96, H, (196, 60, 110)); tategaki(c, 48, 34, "新刊文庫", 36, WHITE); c.text(208, 46, "旅さきで読む本", 27, INK, bold=True)
    for k in range(5):
        c.rect(120 + k * 37, 84, 150 + k * 37, 176, [(60, 100, 150), (220, 180, 90), (110, 150, 110), (180, 80, 70), (90, 80, 130)][k]); c.rect(125 + k * 37, 94, 145 + k * 37, 128, (244, 240, 228))
    c.text(208, 202, "夏のおすすめ 五十冊", 18, (196, 60, 110), bold=True)
    add("car", "ad_books", printed(c, len("ad_books"), 0.7), 0.515, 0.364, k=0.9)

    # frames over the windows (0.72 x 0.24)
    W, H = 384, 128
    wide = []
    c = Canvas(W, H, (240, 248, 236)); c.rect(0, 0, 118, H, (40, 140, 90)); c.text(59, 44, "利用者", 27, WHITE, bold=True); c.text(59, 82, "募集中", 27, WHITE, bold=True); c.text(250, 40, "家庭菜園 はじめませんか", 22, (30, 90, 60), bold=True); c.text(250, 76, "貸し農園  1区画から", 19, INK); c.text(250, 104, "道具はすべてお貸しします", 14, INK); wide.append(("wall_garden", c))
    c = Canvas(W, H, (250, 250, 250)); c.rect(0, 0, W, 12, (30, 120, 190)); c.rect(0, H - 12, W, H, (30, 120, 190)); c.text(W / 2, 44, "歯の定期健診 お忘れなく", 28, (20, 90, 160), bold=True); c.text(W / 2, 86, "土曜も夕方まで ・ 予約制", 19, INK); wide.append(("wall_dentist", c))
    c = Canvas(W, H, (250, 214, 60)); c.text(W / 2, 42, "ただいま 貸家・貸室 募集中", 27, INK, bold=True); c.rect(24, 66, W - 24, 112, (200, 40, 40), radius=5); c.text(W / 2, 89, "駅ちか 2LDK ・ 駐車場つき", 22, WHITE, bold=True); wide.append(("wall_rent", c))
    c = Canvas(W, H, (238, 230, 214)); c.rect(0, 0, W, H, None, outline=(140, 60, 40), width=5); c.text(W / 2, 40, "法要 ・ お食事 ・ 仕出し", 25, (110, 40, 30), bold=True); c.text(W / 2, 80, "御座敷 三十名様まで", 21, INK, bold=True); c.text(W / 2, 108, "送迎いたします", 15, INK); wide.append(("wall_dining", c))
    c = Canvas(W, H, (36, 40, 84)); c.text(W / 2, 40, "資格で 仕事が変わる", 28, WHITE, bold=True); c.text(W / 2, 80, "夜間・土日コース 開講", 21, (250, 220, 90), bold=True); c.text(W / 2, 108, "資料請求 受付中", 15, (200, 206, 230)); wide.append(("wall_school", c))
    c = Canvas(W, H, (226, 240, 250)); c.rect(0, 84, W, H, (60, 140, 200)); c.text(W / 2, 44, "お風呂とサウナで ひとやすみ", 26, (20, 70, 130), bold=True); c.text(W / 2, 106, "朝10時から 夜12時まで", 20, WHITE, bold=True); wide.append(("wall_bath", c))
    for sid, c in wide:
        add("car", sid, printed(c, len(sid), 0.7), 0.72, 0.24)

    # stickers and plates
    c = Canvas(128, 160, (250, 210, 40)); c.poly([(64, 12), (116, 100), (12, 100)], INK); c.poly([(64, 30), (102, 94), (26, 94)], (250, 210, 40)); c.text(64, 72, "手", 34, INK, bold=True); c.text(64, 120, "ドアに", 19, INK, bold=True); c.text(64, 143, "手をはさまれないよう", 12, INK, bold=True)
    add("car", "st_hand", c, 0.12, 0.15)
    c = Canvas(192, 64, (236, 238, 240)); c.text(96, 32, "3 号車", 32, (30, 60, 120), bold=True); add("car", "st_car", c, 0.18, 0.06)
    c = Canvas(256, 160, (30, 110, 190)); c.text(128, 28, "優先席", 34, WHITE, bold=True)
    for k in range(4):
        x = 34 + k * 63; c.rect(x - 26, 54, x + 26, 118, WHITE, radius=5); c.ellipse(x - 8, 60, x + 8, 76, (30, 110, 190)); c.poly([(x - 12, 79), (x + 12, 79), (x + 16, 112), (x - 16, 112)], (30, 110, 190))
        if k == 1: c.ellipse(x - 2, 84, x + 18, 106, (30, 110, 190))
        if k == 2: c.line([(x + 18, 82), (x + 22, 114)], (30, 110, 190), 4)
        if k == 3: c.ellipse(x - 14, 88, x + 2, 104, (250, 180, 60))
    c.text(128, 140, "おゆずりください", 20, WHITE, bold=True); add("car", "st_priority", c, 0.32, 0.20, k=0.8)
    c = Canvas(256, 176, (216, 212, 200)); r = rng(53); c.text(128, 22, "朝の新聞", 28, INK, bold=True)
    c.rect(12, 44, 118, 112, (120, 118, 112))
    for k in range(12):
        c.rect(128, 46 + k * 10, 128 + r.uniform(90, 118), 49 + k * 10, (110, 108, 102)); c.rect(12, 120 + k * 5, 12 + r.uniform(80, 106), 122 + k * 5, (110, 108, 102)) if k < 10 else None
    add("car", "newspaper", printed(c, 7),  0.40, 0.27, k=0.7)
    c = Canvas(128, 160, (240, 240, 236)); c.rect(0, 0, 128, 52, (200, 34, 34)); c.text(64, 27, "SOS", 34, WHITE, bold=True); c.rect(16, 62, 112, 108, (196, 198, 200), radius=6); c.ellipse(46, 66, 82, 102, (210, 40, 36), outline=(120, 20, 20), width=3); c.text(64, 126, "非常通報器", 19, INK, bold=True, max_w=118); c.text(64, 147, "車内で異常があるとき", 11, INK, bold=True, max_w=120)
    add("car", "st_sos", c, 0.16, 0.20)
    car_surfaces()


def raw(sid, a, w_m, h_m, k=1.0):
    """A surface of the car as a picture of the atlas; a: value array 0..1, first row = top; k: size in the atlas."""
    img = grey(a); img = img if k == 1.0 else img.resize((round(img.width * k), round(img.height * k)), Image.LANCZOS); items["car"].append(dict(id=sid, img=img, mask=Image.new("L", img.size, 0), w=w_m, h=h_m))


def car_surfaces():
    # room for the flat colours and the wood of CarriageBuilder.Materials.cs
    raw("cells", np.full((128, 256), 0.5), 0, 0); raw("wood", np.full((192, 192), 0.5), 0, 0)

    # one seat, 0.46 m wide; from the top: back 0.45 m, cushion 0.40 m, front 0.12 m. Moquette with small leaves, worn lighter where people sit, dark in the seams
    W, H = 230, 485; yb, yc = 225, 425; yy, xx = np.mgrid[0:H, 0:W]; u = xx / W * 2 - 1
    def seat(sid, base, leaf, leaf2, seed):
        r = rng(seed); c = Canvas(W, H, base)
        for iy in range(-1, 21):
            for ix in range(-1, 11):
                x = ix * 24 + (iy % 2) * 12 + r.uniform(-1.5, 1.5); y = iy * 24 + 10 + r.uniform(-1.5, 1.5); a = (0.6 if (ix + iy) % 2 else -0.6) + r.uniform(-0.1, 0.1); q = 8.0
                c.poly([(x + math.cos(a + d) * q * f, y + math.sin(a + d) * q * f) for d, f in ((0, 1), (1.57, 0.36), (math.pi, 1), (-1.57, 0.36))], leaf if (ix + 2 * iy) % 3 else leaf2)
        a = np.asarray(c.img.convert("RGB").resize((W, H), Image.LANCZOS), dtype=np.float64) / 255
        weave = r.uniform(-1, 1, (H, W)); shade = np.ones((H, W))
        def hollow(y0, y1, cy, deep):
            v = np.clip((yy - y0) / (y1 - y0), 0, 1); m = (yy >= y0) & (yy < y1); e = 1 - deep * np.clip((np.abs(u) - 0.62) / 0.38, 0, 1) ** 1.5; o = 0.16 * np.exp(-((u / 0.55) ** 2 + ((v - cy) / 0.30) ** 2)); shade[m] = (e * (1 + o))[m]
            shade[m] *= (1 - 0.38 * np.exp(-(1 - v) * 16) - 0.20 * np.exp(-v * 22))[m]
        hollow(0, yb, 0.62, 0.45); hollow(yb, yc, 0.52, 0.45); f = yy >= yc; shade[f] = (0.72 - 0.25 * (yy - yc) / (H - yc))[f] * (1 - 0.25 * np.clip((np.abs(u) - 0.85) / 0.15, 0, 1))[f]
        worn = 0.10 * np.exp(-((u / 0.6) ** 2 + ((yy - (yb + yc) / 2) / 90.0) ** 2)); g = a.mean(2, keepdims=True); a = a * (1 - worn[:, :, None]) + (g * 0.6 + 0.12) * worn[:, :, None]
        raw(sid, np.clip(a * (shade * (1 + 0.10 * weave))[:, :, None], 0, 1), 0.46, 0.97, 0.84)
    seat("seat_blue", (38, 74, 138), (62, 122, 150), (28, 52, 104), 111)
    seat("seat_priority", (150, 78, 34), (190, 122, 66), (112, 52, 24), 112)

    # floor, 2.6 m across x 1.2 m along: grey chips, the way in the middle worn lighter, dirt along the seats and one seam
    W, H = 512, 236; r = rng(113); yy, xx = np.mgrid[0:H, 0:W]; z = np.abs(xx / W * 2.6 - 1.3); n = noise(512, 6, 114, 5)[:H, :W]; a = np.full((H, W), 0.52) + 0.05 * n
    sp = r.rand(H, W); a += 0.13 * (sp > 0.93) - 0.12 * (sp < 0.09); sp = np.kron(r.rand(H // 2, W // 2), np.ones((2, 2))); a += 0.10 * (sp > 0.975) - 0.12 * (sp < 0.03)
    k = np.clip((0.52 - z) / 0.16, 0, 1); a *= 0.86 + 0.18 * k; a *= 1 - 0.32 * np.clip((z - 0.70) / 0.12, 0, 1); a -= 0.07 * np.clip(noise(512, 10, 115)[:H, :W] - 0.2, 0, 1); a *= 1 - 0.22 * (np.minimum(yy, H - 1 - yy) < 1)
    raw("floor", np.dstack([a * 1.0, a * 0.985, a * 0.955]), 2.6, 1.2)
    # yellow edge at the doors 1.3 x 0.14 m with raised dots
    W, H = 260, 28; yy, xx = np.mgrid[0:H, 0:W]; d = np.hypot((xx % 13) - 6, (yy % 14) - 7); a = 0.80 + 0.16 * (d < 3.2) - 0.16 * ((d >= 3.2) & (d < 4.4)) - 0.10 * np.clip(noise(260, 5, 116)[:H, :W], 0, 1)
    raw("door_edge", np.dstack([a * 0.98, a * 0.78, a * 0.16]), 1.3, 0.14)
    # wall from floor to ceiling edge (only the height counts): steel kick plate, warm grey panel with a dirty foot, trim under the window, clean white above
    H = 256; v = (1 - (np.arange(H)[:, None] + 0.5) / H) * 2.15; a = np.where(v < 0.88, 0.80, 0.93); a -= 0.16 * np.exp(-v * 5) + 0.05 * np.exp(-((v - 0.80) / 0.12) ** 2); w = np.dstack([a * 1.0, a * 0.985, a * 0.945]); w = np.where((v < 0.88)[:, :, None], w, np.dstack([a * 0.985, a, a * 0.975]))
    k = 0.52 + 0.16 * np.cos(v / 0.24 * 5) - 0.12 * np.exp(-v * 30); w = np.where((v < 0.24)[:, :, None], np.dstack([k, k, k * 1.01]), w)
    for y, t, q in ((0.243, 0.006, 0.30), (0.868, 0.013, 0.92), (0.850, 0.006, 0.34), (1.815, 0.012, 0.88), (1.798, 0.005, 0.38)): w = np.where((np.abs(v - y) < t)[:, :, None], q, w)
    raw("wall", np.repeat(np.clip(w, 0, 1), 32, 1) + 0.008 * rng(117).uniform(-1, 1, (H, 1, 1)), 0.2, 2.15)
    # partition beside the doors 0.56 x 1.74 m: rim of steel, warm white panel, a frosted field, fingers and bags have left marks
    W, H = 112, 348; yy, xx = np.mgrid[0:H, 0:W]; u = xx / W; v = 1 - yy / H; n = noise(512, 9, 121)[:H, :W]; e = np.minimum(np.minimum(u, 1 - u) * 0.56, np.minimum(v, 1 - v) * 1.74); a = 0.86 - 0.12 * np.exp(-v * 9) - 0.05 * np.clip(n, 0, 1); p = np.dstack([a, a * 0.985, a * 0.945])
    g = (v > 0.40) & (e > 0.055); q = 0.62 + 0.20 * v + 0.05 * n - 0.07 * np.clip(noise(512, 24, 122)[:H, :W] - 0.1, 0, 1); p = np.where(g[:, :, None], np.dstack([q * 0.93, q, q * 0.985]), p); p = np.where(((v > 0.40) & (np.abs(e - 0.055) < 0.0035))[:, :, None] | ((np.abs(v - 0.40) < 0.003) & (e > 0.052))[:, :, None], 0.40, p)
    s0 = 0.66 + 0.24 * np.cos((e / 0.026) * 3.1); p = np.where((e < 0.026)[:, :, None], np.dstack([s0, s0, s0 * 1.01]), p); p = np.where((np.abs(e - 0.028) < 0.003)[:, :, None], 0.36, p); raw("partition", p, 0.56, 1.74)
    # tube cover in the ceiling 1.2 x 0.12 m: brightest in the middle, a dark joint at the ends (its colour is its light)
    W, H = 160, 16; yy, xx = np.mgrid[0:H, 0:W]; z = np.abs((yy + 0.5) / H * 2 - 1); x = np.minimum(xx + 0.5, W - xx - 0.5); a = 0.52 + 0.48 * np.clip(1.25 - z ** 2 * 1.1, 0, 1); a = a * np.clip(0.62 + x / 12, 0, 1); a = np.where(x < 1.6, 0.16, a); raw("tube", np.dstack([a * 0.97, a, a * 0.98]), 1.2, 0.12)
    # ceiling grille 0.9 x 0.32 m
    W, H = 224, 80; yy, xx = np.mgrid[0:H, 0:W]; a = np.where(yy % 8 < 4, 0.72, 0.16); a = np.where((np.minimum(xx, W - 1 - xx) < 5) | (np.minimum(yy, H - 1 - yy) < 4) | (xx % 74 < 3), 0.80, a); raw("grille", a, 0.9, 0.32)
    # door leaf from inside 0.68 x 1.87 m: brushed steel, broad lights from top to bottom, shoes at the foot, hands beside the window
    W, H = 174, 478; r = rng(118); yy, xx = np.mgrid[0:H, 0:W]; v = 1 - yy / H; u = xx / W; a = 0.74 + 0.05 * np.cos(u * 2 * math.pi * 1.5 + 0.6) + 0.03 * np.cos(v * 9) + 0.025 * np.repeat(r.uniform(-1, 1, (1, W)), H, 0)
    a -= 0.16 * np.exp(-v * 12) * (0.7 + 0.6 * noise(512, 12, 119)[:H, :W]); a -= 0.05 * np.clip(noise(512, 7, 120)[:H, :W], 0, 1) * np.exp(-((v - 0.52) / 0.12) ** 2)
    raw("leaf", np.dstack([a * 0.985, a, a * 0.99]), 0.68, 1.87)
    # heater grille under the seats
    W, H = 128, 64; yy, xx = np.mgrid[0:H, 0:W]; a = np.where((yy % 10 < 5) & (yy > 14) & (yy < 52), 0.07, 0.26); raw("heater", a, 0.8, 0.31)
    outside()


def outside():
    """The body of the car from outside: side skin, cab front, destination."""
    # side skin: from the middle of a door (left) to the middle of the window beside it, 2.41 m; the mesh turns it round every second time. y: 1.0 .. 3.6 m
    W, H = 432, 432; r = rng(131); yy, xx = np.mgrid[0:H, 0:W]; x = (xx + 0.5) / W * 2.41; y = 3.6 - (yy + 0.5) / H * 2.6; n = noise(512, 6, 132)[:H, :W]
    brush = np.repeat(r.uniform(-1, 1, (H, 1)), W, 1) * 0.55 + 0.45 * np.repeat(r.uniform(-1, 1, (H, 16)), W // 16, 1); dent = noise(512, 4, 133, 2)[:1, :W]
    a = 0.70 + 0.10 * np.exp(-((y - 3.05) / 0.45) ** 2) - 0.05 * np.exp(-((y - 1.75) / 0.25) ** 2) + 0.07 * np.exp(-((y - 1.45) / 0.10) ** 2) + 0.022 * brush + 0.035 * dent + 0.02 * n; rgb = np.dstack([a * 0.975, a, a * 1.015])
    def band(y0, y1, c, k=1.0): m = (y >= y0) & (y < y1); q = (k + 0.05 * dent + 0.04 * n)[:, :, None]; rgb[:] = np.where(m[:, :, None], np.array(c) * q, rgb)
    band(1.735, 1.80, (0.47, 0.72, 0.12)); band(1.80, 1.98, (0.03, 0.34, 0.66)); band(3.34, 3.38, (0.47, 0.72, 0.12)); band(3.38, 3.48, (0.03, 0.34, 0.66))
    for yl, t, q in ((1.80, 0.004, 1.25), (1.735, 0.004, 0.6), (1.98, 0.004, 0.62), (3.33, 0.005, 0.5), (3.485, 0.005, 0.55), (1.16, 0.005, 0.55), (1.145, 0.006, 1.2), (3.545, 0.02, 0.62)): rgb *= np.where(np.abs(y - yl) < t, q, 1.0)[:, :, None]        # welds, gutter
    # door opening (its rubber stands beside it), pocket plate with screws, window rubber
    jamb = np.abs(x - 0.665) < 0.014; rgb = np.where((jamb & (y < 3.06))[:, :, None], 0.07, rgb); head = (np.abs(y - 3.05) < 0.014) & (x < 0.68); rgb = np.where(head[:, :, None], 0.07, rgb); rgb *= np.where((np.abs(x - 0.80) < 0.004) & (y < 3.1) & (y > 1.05), 0.60, 1.0)[:, :, None]
    dx = np.maximum(0.87 - x, x - 2.36); dy = np.maximum(2.03 - y, y - 2.95); d = np.maximum(dx, dy); rgb = np.where(((d > 0) & (d < 0.026))[:, :, None], 0.055, rgb); rgb = np.where(((d >= 0.026) & (d < 0.036))[:, :, None], rgb * 0.72, rgb)
    # what the weather leaves: runs from the window corners and the gutter, brake dust from below, a clean arc nobody wipes further than
    runs = np.repeat(noise(512, 80, 134, 3).mean(0, keepdims=True)[:, :W] * 3.0, H, 0); under = np.clip((2.02 - y) / 0.9, 0, 1) * (y < 2.02) * (x > 0.85); dirt = np.clip(runs, 0, 1) * np.where(y < 2.02, 0.9 * (1 - under) * (x > 0.85), 0.5 * np.clip((3.3 - y) / 0.4, 0, 1) * np.exp(-(3.3 - y) / 0.4))
    corner = np.exp(-(np.abs(x - 0.885) / 0.020)) * (y < 2.0) * np.clip(1 - (2.0 - y) / 0.75, 0, 1); dirt = np.clip(dirt * 0.45 + 0.50 * corner, 0, 1)[:, :, None]; rgb = rgb * (1 - 0.55 * dirt)
    low = np.clip((1.55 - y) / 0.55, 0, 1) ** 1.6 * (0.75 + 0.7 * n); low = np.clip(low, 0, 1)[:, :, None] * 0.80; rgb = rgb * (1 - low) + np.array([0.27, 0.225, 0.18]) * low; raw("side", np.clip(rgb, 0, 1), 2.41, 2.6)

    # cab front, unrolled: 3.54 m from side to side, y 1.0 .. 3.6 m. Black mask with the windscreen, lamps, bands of the side running round
    W, H = 480, 352; r = rng(141); K = 3; X = lambda m: (m + 1.77) / 3.54 * W * 1.0; Y = lambda m: (3.6 - m) / 2.6 * H
    c = Canvas(W, H, (184, 189, 192)); box = lambda x0, y0, x1, y1, col, rad=0, **q: c.rect(X(x0), Y(y1), X(x1), Y(y0), col, radius=rad, **q)
    box(-1.8, 1.735, 1.8, 1.80, (120, 184, 31)); box(-1.8, 1.80, 1.8, 1.98, (8, 87, 168)); box(-1.8, 3.38, 1.8, 3.48, (8, 87, 168)); box(-1.8, 3.34, 1.8, 3.38, (120, 184, 31))
    box(-1.44, 1.99, 1.44, 3.33, (9, 10, 12), 22); box(-1.40, 2.03, 1.40, 3.29, (15, 17, 20), 18)
    # three panes; behind them the dim cab: rear wall, blind, desk with a few lit instruments, back of the driver's chair
    for x0, x1 in ((-1.34, -0.36), (-0.30, 0.30), (0.36, 1.34)):
        box(x0, 2.10, x1, 3.02, (26, 31, 35), 9); box(x0 + 0.03, 2.62, x1 - 0.03, 2.98, (33, 39, 43), 7); box(x0 + 0.03, 2.12, x1 - 0.03, 2.30, (10, 11, 13), 5)
    box(-0.98, 2.30, -0.62, 2.72, (13, 14, 17), 10); box(-0.24, 2.26, 0.24, 3.0, (44, 49, 52), 4); box(-0.15, 2.52, 0.15, 2.92, (18, 20, 23), 3); box(0.42, 2.66, 1.28, 2.99, (52, 55, 54), 4)
    for k in range(5): box(0.42, 2.68 + k * 0.06, 1.28, 2.685 + k * 0.06, (40, 43, 42))
    for x0, col in ((-1.20, (70, 130, 90)), (-1.10, (70, 130, 90)), (-0.98, (150, 110, 50)), (-0.84, (80, 120, 140)), (-0.74, (80, 120, 140))): box(x0, 2.225, x0 + 0.06, 2.255, col)
    for x0, x1, q in ((-1.34, -0.36, 1), (0.36, 1.34, 1)):                                                                      # a pale sheen from corner to corner
        c.poly([(X(x0 + 0.52), Y(3.0)), (X(x0 + 0.76), Y(3.0)), (X(x0 + 0.44), Y(2.12)), (X(x0 + 0.20), Y(2.12))], (38, 45, 51))
    for x0, x1 in ((-0.85, -0.44), (0.85, 0.44)): c.line([(X(x0), Y(2.06)), (X(x1), Y(2.80))], (3, 3, 4), 3); c.line([(X(x1) - 6 * (1 if x1 > 0 else -1), Y(2.40)), (X(x1), Y(2.98))], (3, 3, 4), 2)      # wipers
    for s in (-1, 1): box(min(s * 0.33, s * 0.345), 2.05, max(s * 0.33, s * 0.345), 3.02, (4, 4, 5)); c.rect(X(min(s * 0.46, s * 1.12)), Y(1.735), X(max(s * 0.46, s * 1.12)), Y(1.505), (20, 21, 23), radius=12); box(min(s * 1.20, s * 1.235), 1.30, max(s * 1.20, s * 1.235), 1.68, (120, 124, 126)); box(min(s * 1.21, s * 1.225), 1.30, max(s * 1.21, s * 1.225), 1.68, (205, 209, 211))
    box(-0.36, 1.05, 0.36, 1.30, (96, 99, 102), 5); box(-0.34, 1.07, 0.34, 1.28, (150, 154, 157), 4); c.text(X(0.0), Y(1.60), "61203", 15, (40, 44, 48), bold=True); box(-1.8, 1.33, 1.8, 1.34, (110, 113, 116))
    a = np.asarray(c.img.convert("RGB").resize((W, H), Image.LANCZOS), dtype=np.float64) / 255; yy, xx = np.mgrid[0:H, 0:W]; y = 3.6 - (yy + 0.5) / H * 2.6; x = (xx + 0.5) / W * 3.54 - 1.77; n = noise(512, 7, 142)[:H, :W]; pale = (a.mean(2) > 0.25)[:, :, None]
    a = a * np.where(pale, (1 + 0.05 * n + 0.02 * r.uniform(-1, 1, (H, 1)))[:, :, None], 1.0); low = np.clip((1.7 - y) / 0.7, 0, 1) ** 1.5 * (0.7 + 0.8 * n); low = np.clip(low, 0, 1)[:, :, None] * 0.75; a = a * (1 - low) + np.array([0.25, 0.21, 0.17]) * low
    a -= (0.10 * np.clip(noise(512, 60, 143, 2)[:H, :W] - 0.35, 0, 1))[:, :, None] * pale; bug = r.rand(H, W) > 0.9988; a = np.where((bug & (y < 3.3))[:, :, None], a * 0.4 + 0.05, a); raw("cab_front", np.clip(a, 0, 1), 3.54, 2.6)

    # the display of the train: both ends of its run and no type of train, because one picture serves both directions, the locals and the section expresses (finding R4R-4); amber dots on black (its colour is its light)
    W, H = 168, 48; amber = (255, 150, 30); c = Canvas(W, H, (0, 0, 0)); c.text(46, H / 2, "大宮", 34, amber, bold=True); c.text(138, H / 2, "柏", 34, amber, bold=True); c.rect(91, 22, 111, 26, amber)
    for s in (-1, 1): c.poly([(101 + s * 18, 24), (101 + s * 8, 14), (101 + s * 8, 34)], amber)
    a = np.asarray(c.img.convert("RGB").resize((W, H), Image.LANCZOS), dtype=np.float64) / 255
    yy, xx = np.mgrid[0:H, 0:W]; a = a * np.where((xx % 3 < 2) & (yy % 3 < 2), 1.0, 0.45)[:, :, None]; raw("dest_led", a, 0.84, 0.24)


# ------------------------------------------------------------------ atlas
def place(sizes, W, H):
    """Free-rectangle packing, best short side first; sizes: [(w, h)] in falling order. Returns the corners."""
    free = [(0, 0, W, H)]; out = []
    for w, h in sizes:
        best = None
        for x, y, fw, fh in free:
            if fw >= w and fh >= h and (best is None or (min(fw - w, fh - h), y) < best[0]): best = ((min(fw - w, fh - h), y), x, y)
        if best is None: return None
        x, y = best[1:]; out.append((x, y)); nxt = []
        for fx, fy, fw, fh in free:
            if x >= fx + fw or x + w <= fx or y >= fy + fh or y + h <= fy: nxt.append((fx, fy, fw, fh)); continue
            if x > fx: nxt.append((fx, fy, x - fx, fh))
            if x + w < fx + fw: nxt.append((x + w, fy, fx + fw - x - w, fh))
            if y > fy: nxt.append((fx, fy, fw, y - fy))
            if y + h < fy + fh: nxt.append((fx, y + h, fw, fy + fh - y - h))
        free = [r for i, r in enumerate(nxt) if not any(i != k and q[0] <= r[0] and q[1] <= r[1] and q[0] + q[2] >= r[0] + r[2] and q[1] + q[3] >= r[1] + r[3] and (q != r or k < i) for k, q in enumerate(nxt))]
    return out


def pack(name, size, files):
    W, H = size
    pad = 6; at = None; out = []
    for key in (lambda i: max(i["img"].size), lambda i: i["img"].size[1], lambda i: i["img"].size[0], lambda i: i["img"].size[0] * i["img"].size[1], lambda i: sum(i["img"].size), lambda i: min(i["img"].size)):      # the first order of the pictures that fits
        its = sorted(items[name], key=lambda i: (-key(i), -i["img"].size[0] * i["img"].size[1], i["id"])); at = place([(i["img"].width + 2 * pad, i["img"].height + 2 * pad) for i in its], W, H)
        if at: break
    assert at, "atlas %s full: %.0f %%" % (name, 100.0 * sum((i["img"].width + 2 * pad) * (i["img"].height + 2 * pad) for i in its) / W / H)
    al = Image.new("RGB", (W, H), (90, 90, 90)); ma = Image.new("RGB", (W, H), 0)
    for it, (x, y) in zip(its, at):
        # the edge pixels run on into the gap, so mip maps do not mix neighbours
        a = np.asarray(it["img"]); e = (a * (np.asarray(it["mask"], dtype=np.float32)[:, :, None] / 255.0)).astype(np.uint8)
        for page, px in ((al, a), (ma, e)): page.paste(Image.fromarray(np.pad(px, ((pad, pad), (pad, pad), (0, 0)), mode="edge")), (x, y))
        out.append(dict(id=it["id"], x=x + pad, y=y + pad, w=it["img"].width, h=it["img"].height, wm=it["w"], hm=it["h"]))
    print(name, "%d pictures, %.0f %% of %d x %d" % (len(out), 100.0 * sum(o["w"] * o["h"] for o in out) / W / H, W, H))
    al.save(os.path.join(OUT, files[0] + ".png"))
    if files[1]: ma.save(os.path.join(OUT, files[1] + ".png"))
    return dict(atlas=files[0], size=W, w=W, h=H, items=sorted(out, key=lambda o: o["id"]))


# ------------------------------------------------------------------ tiling surfaces
def noise(n, cells, seed, octaves=4, gain=0.5):
    """Tiling value noise, mean 0, about -1..1."""
    r = rng(seed); acc = np.zeros((n, n)); amp = 1.0; tot = 0.0
    for _ in range(octaves):
        g = r.rand(cells, cells); g = np.pad(g, ((0, 1), (0, 1)), mode="wrap"); t = np.linspace(0, cells, n, endpoint=False); i = t.astype(int); f = t - i; f = f * f * (3 - 2 * f)
        a = g[np.ix_(i, i)] * (1 - f)[None, :] + g[np.ix_(i, i + 1)] * f[None, :]; b = g[np.ix_(i + 1, i)] * (1 - f)[None, :] + g[np.ix_(i + 1, i + 1)] * f[None, :]
        acc += amp * (a * (1 - f)[:, None] + b * f[:, None]) * 2 - amp; tot += amp; amp *= gain; cells = min(n // 2, cells * 2)
    return acc / tot


def normal_map(h, strength, tx=0.0, ty=0.0):
    """h: height in px; tx, ty: slope added to it."""
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength + tx; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * strength + ty
    n = np.dstack([-dx, dy, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    return Image.fromarray(((n * 0.5 + 0.5) * 255).round().astype(np.uint8))


def grey(a):
    """Value array (one or three channels, 0..1) as a picture."""
    a = np.dstack([a] * 3) if a.ndim == 2 else a
    return Image.fromarray((np.clip(a, 0, 1) * 255).round().astype(np.uint8))


def spots(n, count, seed, r0, r1):
    """Round spots with a soft edge, tiling: 0..1."""
    r = rng(seed); m = np.zeros((n, n)); yy, xx = np.mgrid[0:n, 0:n]
    for _ in range(count):
        cx, cy, R = r.randint(0, n), r.randint(0, n), r.uniform(r0, r1); dx = np.abs(xx - cx); dy = np.abs(yy - cy); dx = np.minimum(dx, n - dx); dy = np.minimum(dy, n - dy)
        m = np.maximum(m, np.clip(1.3 - np.sqrt(dx * dx + dy * dy) / R, 0, 1) * r.uniform(0.5, 1.0))
    return np.clip(m, 0, 1)


def swatches():
    """A patch of every plain painted colour of the station's material tables (StationBuilder.Kit.cs, .Higashi.cs): such parts share one material
    (StationBuilder.Art.cs FlatColours). Not: shiny or dull or metallic ones, and those with a picture."""
    import re
    d = os.path.join(ROOT, "Assets/Game/Editor/Rail"); n = 0
    for f in ("StationBuilder.Kit.cs", "StationBuilder.Higashi.cs"):
        for key, args, more in re.findall(r't\["(\w+)"\] = S\(([^)]*)\)([^;]*);', open(os.path.join(d, f), encoding="utf-8").read()):
            v = [a.strip().rstrip("f") for a in args.split(",")]
            if "Art(" in more or len(v) > 5: continue
            v = [float(a) for a in v]; smooth = v[3] if len(v) > 3 else 0.2; metal = v[4] if len(v) > 4 else 0.0
            if not 0.18 <= smooth <= 0.55 or metal > 0.21: continue
            add("station", "sw_" + key, Canvas(24, 24, tuple(min(255, round(255 * c / 0.88)) for c in v[:3])), 0.1, 0.1, 0.0); n += 1
    print("colour patches", n)


def surfaces():
    n = 1024
    # hall floor, 2.4 m: 6 x 6 polished tiles of 0.4 m, joints 12 mm, every tile its own tone; wear, scuffs and mop arcs only in the gloss
    t = 6; cs = n / t; yy, xx = np.mgrid[0:n, 0:n]; ix = (xx / cs).astype(int); iy = (yy / cs).astype(int); fx = xx - ix * cs; fy = yy - iy * cs
    r = rng(61); tone = r.uniform(-1, 1, (t, t))[iy, ix]; joint = (np.minimum(np.minimum(fx, cs - fx), np.minimum(fy, cs - fy)) < 2.6).astype(float); speck = r.rand(n, n)
    big = noise(n, 4, 62); fine = noise(n, 64, 63, 3)
    a = 0.90 + 0.035 * tone + 0.05 * big + 0.03 * fine - 0.10 * (speck > 0.985) + 0.04 * (speck < 0.02); a -= 0.10 * np.clip(noise(n, 8, 64) - 0.25, 0, 1); a = a * (1 - joint) + 0.44 * joint; a -= 0.35 * spots(n, 9, 65, 4, 7)
    rgb = np.dstack([a, a * 0.99, a * 0.965]); grey(rgb).save(os.path.join(OUT, "T_HallFloor_Color.png"))
    normal_map(-joint * 1.2 + 0.02 * fine, 0.5, *[0.006 * r.uniform(-1, 1, (t, t))[iy, ix] * (1 - joint) for _ in range(2)]).save(os.path.join(OUT, "T_HallFloor_Normal.png"))
    sm = 0.955 + 0.03 * tone - 0.16 * np.clip(big + 0.10, 0, 1) - 0.08 * np.clip(fine, 0, 1); sm = sm * (1 - joint) + 0.25 * joint; sm -= 0.3 * spots(n, 14, 66, 10, 26)
    g = np.zeros((n, n, 4), np.uint8); g[:, :, 0] = (26 * (1 - joint)).astype(np.uint8); g[:, :, 3] = (np.clip(sm, 0, 1) * 255).astype(np.uint8); Image.fromarray(g).save(os.path.join(OUT, "T_HallFloor_Gloss.png"))      # a tenth metal: the wax mirrors from above too

    # platform, 5 m: poured fields 2.5 m, gum spots, tyre and shoe marks, damp patches
    big = noise(n, 5, 81, 5); fine = noise(n, 128, 82, 2); r = rng(83); speck = r.rand(n, n); fj = np.minimum((xx % 512), 512 - (xx % 512)) < 1.5; a = 0.86 + 0.13 * big + 0.05 * fine + 0.07 * (speck > 0.97) - 0.09 * (speck < 0.03)
    a -= 0.30 * spots(n, 60, 84, 2.5, 5.5); a -= 0.16 * np.clip(noise(n, 9, 85) - 0.22, 0, 1) * 2; a = np.where(fj, 0.48, a); grey(np.dstack([a, a * 0.99, a * 0.97])).save(os.path.join(OUT, "T_Platform_Color.png"))
    normal_map(0.5 * fine + 0.25 * (speck > 0.97) - fj * 1.0, 0.7).save(os.path.join(OUT, "T_Platform_Normal.png"))
    sm = 0.30 + 0.45 * np.clip(noise(n, 9, 85) - 0.10, 0, 1) + 0.10 * big; g = np.zeros((n, n, 4), np.uint8); g[:, :, 3] = (np.clip(sm, 0, 1) * 255).astype(np.uint8); Image.fromarray(g).save(os.path.join(OUT, "T_Platform_Gloss.png"))

    # outer walls and slabs, 4 m: rain runs, repairs
    big = noise(n, 4, 91, 5); fine = noise(n, 96, 92, 2); runs = np.repeat(noise(n, 40, 93, 3).mean(0, keepdims=True) * 3, n, 0) * (0.5 + 0.5 * noise(n, 6, 94)); a = 0.88 + 0.09 * big + 0.035 * fine - 0.12 * np.clip(runs, 0, 1); grey(np.dstack([a, a * 0.99, a * 0.965])).save(os.path.join(OUT, "T_Render_Color.png"))
    normal_map(0.35 * fine + 0.2 * noise(n, 24, 95), 0.7).save(os.path.join(OUT, "T_Render_Normal.png"))

    # leaves, 0.6 m
    c = Canvas(256, 256, (16, 26, 13)); r = rng(47)
    for k in range(520):
        x, y = r.randint(0, 256), r.randint(0, 256); q = r.uniform(5, 13); g = r.uniform(0.35, 1.0) * (0.5 + 0.5 * k / 520); a = r.uniform(0, math.pi); col = (int(66 * g + 10), int(120 * g + 14), int(48 * g + 8))
        for ox in (-256, 0, 256):
            for oy in (-256, 0, 256):
                if -14 < x + ox < 270 and -14 < y + oy < 270:
                    c.poly([(x + ox + math.cos(a + d) * q * f, y + oy + math.sin(a + d) * q * f) for d, f in ((0, 1), (1.9, 0.42), (math.pi, 1), (-1.9, 0.42))], col)
    c.save(os.path.join(OUT, "T_Leaves_Color.png"))

    # steel, 1 m: broad light and dark from top to bottom (a baked lamp gives no highlight), fine horizontal brushing
    m = 256; y = np.linspace(0, 1, m)[:, None]; r = rng(102); lines = np.repeat(r.uniform(-1, 1, (m, 1)), m, 1); lines = lines * 0.5 + 0.5 * np.repeat(r.uniform(-1, 1, (m, 8)), m // 8, 1)
    a = 0.88 + 0.10 * np.cos(2 * math.pi * y) + 0.035 * lines + 0.02 * noise(m, 4, 103); grey(a).save(os.path.join(OUT, "T_Steel_Color.png"))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--sheet"); ap.add_argument("--only", default=""); ap.add_argument("--check", action="store_true", help="only compare the printed timetables with the trains"); args = ap.parse_args()
    if args.check: return check()
    os.makedirs(OUT, exist_ok=True)
    vending("vend_a", (28, 74, 150), 3, False); vending("vend_b", (168, 30, 32), 8, True); vending("vend_c", (228, 228, 224), 13, False)
    posters(); boards(); machines(); small(); swatches(); car()
    d = [pack("station", (2048, 2048), ("StationArt", "StationArt_Emission")), pack("car", (2048, 1024), ("CarArt", None))]
    d[0]["printed"] = sheet_times
    with open(os.path.join(OUT, "art.json"), "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=0)
    if args.only != "atlas":
        surfaces(); import station_surfaces; station_surfaces.main()
    if args.sheet:
        a = Image.open(os.path.join(OUT, "StationArt.png")); b = Image.open(os.path.join(OUT, "CarArt.png")); s = Image.new("RGB", (4096, 2048)); s.paste(a, (0, 0)); s.paste(b, (2048, 0)); s.save(args.sheet, quality=85)


if __name__ == "__main__":
    sys.exit(main())
