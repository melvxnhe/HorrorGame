"""street_things_textures.py - printed parts of the street things (graphics loop round 2, P4; DECISIONS FR-320, FR-321).

One picture for everything printed on a drinks machine (goods, price strips, buttons, header bands, coin panel, adverts, stickers) and one for its
glow; they replace the three pairs of machine fronts Streets_Vend_Red, _BlueWhite, _White. One more picture for what hangs on poles (adverts, plates).
Own work: Pillow drawing + numpy noise, fixed seeds, deterministic, drawn four times as large and scaled down. Japanese text: Noto Sans / Serif CJK JP
(SIL OFL 1.1). All names of drinks are plain words (緑茶, 麦茶, ブラック); shop names come from Tools/world/layout/NAMES.md. No maker, no phone number.

CELLS / PCELLS (pixels of the 1024 px picture, y down) are read by Tools/world/blender/streets_vending.py and streets_poles.py.
Run:  /home/user/bpyvenv/bin/python Tools/world/textures/street_things_textures.py
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import streets_textures as T  # noqa: E402
from streets_textures import N, save, text_fit, to_img  # noqa: E402

K = 4                                                   # drawn at K x the size
GW, GH = 100, 160                                       # one drink, unrolled over the front half (100 px round, 160 px high)

CELLS = {"good%d" % i: (GW * (i % 10), GH * (i // 10), GW * (i % 10) + GW, GH * (i // 10) + GH) for i in range(20)}
CELLS.update({"strip0": (0, 320, 1000, 384), "strip1": (0, 384, 1000, 448)})
CELLS.update({"head%d" % i: (0, 448 + 48 * i, 680, 496 + 48 * i) for i in range(3)})
CELLS.update({"back": (684, 448, 848, 592), "tray": (852, 448, 1016, 592)})
CELLS.update({"coin": (0, 596, 240, 848), "ad0": (244, 596, 628, 848), "ad1": (632, 596, 1016, 848)})
CELLS.update({"addr": (0, 852, 130, 932), "kuzu": (0, 936, 130, 1020), "bin0": (134, 852, 264, 932), "bin1": (134, 936, 264, 1020), "side": (268, 852, 668, 1020),
              "warn": (672, 852, 800, 932), "cam": (672, 936, 800, 1020), "lock": (804, 852, 884, 932), "btn": (888, 852, 968, 892), "btnsold": (888, 896, 968, 936)})


def big(c):
    return tuple(v * K for v in c)


def grad(w, h, top, bottom):
    t = np.linspace(0, 1, h)[:, None, None]
    a = np.array(top)[None, None, :] * (1 - t) + np.array(bottom)[None, None, :] * t
    return to_img(np.repeat(a, w, axis=1))


# name, kind (pet / can / slim), liquid or metal colour, cap colour, label colour, text colour, second colour
GOODS = [
    ("緑茶", "pet", (96, 128, 38), (240, 240, 236), (20, 92, 44), (250, 250, 240), (196, 214, 90)),
    ("濃茶", "pet", (72, 98, 26), (22, 70, 36), (14, 52, 30), (236, 214, 120), (120, 150, 40)),
    ("麦茶", "pet", (132, 74, 22), (240, 240, 236), (236, 176, 44), (110, 30, 16), (252, 232, 160)),
    ("ほうじ茶", "pet", (118, 58, 18), (150, 60, 24), (150, 60, 26), (252, 240, 214), (220, 150, 80)),
    ("天然水", "pet", (186, 214, 226), (60, 130, 200), (70, 150, 214), (255, 255, 255), (206, 234, 250)),
    ("炭酸水", "pet", (190, 212, 222), (200, 40, 40), (232, 238, 242), (20, 60, 130), (60, 130, 200)),
    ("サイダー", "pet", (196, 218, 226), (40, 150, 80), (50, 170, 90), (255, 255, 255), (250, 236, 90)),
    ("レモン水", "pet", (228, 222, 130), (250, 214, 40), (252, 220, 50), (40, 100, 50), (255, 250, 200)),
    ("水分補給", "pet", (214, 222, 226), (40, 90, 190), (36, 92, 196), (255, 255, 255), (150, 200, 250)),
    ("ミルクティー", "pet", (206, 164, 116), (250, 246, 236), (246, 236, 214), (120, 60, 30), (200, 140, 90)),
    ("ブラック", "can", (30, 28, 28), None, (26, 24, 26), (226, 190, 100), (150, 110, 50)),
    ("微糖", "can", (150, 110, 56), None, (172, 128, 62), (40, 20, 10), (240, 214, 150)),
    ("カフェオレ", "can", (226, 206, 170), None, (230, 210, 176), (110, 54, 24), (150, 90, 50)),
    ("コーラ", "tall", (150, 24, 24), None, (166, 26, 26), (250, 250, 250), (70, 10, 14)),
    ("メロンソーダ", "tall", (80, 190, 90), None, (70, 184, 84), (255, 255, 255), (210, 246, 150)),
    ("みかん", "tall", (244, 140, 30), None, (246, 146, 34), (255, 255, 255), (255, 214, 90)),
    ("ぶどう", "pet", (92, 40, 116), (90, 40, 120), (112, 52, 146), (255, 255, 255), (206, 160, 230)),
    ("りんご", "pet", (222, 180, 70), (200, 40, 40), (206, 44, 44), (255, 255, 255), (250, 220, 120)),
    ("トマト", "slim", (196, 46, 30), None, (206, 50, 34), (255, 255, 255), (70, 150, 60)),
    ("元気の素", "slim", (30, 40, 90), None, (34, 44, 104), (250, 214, 60), (220, 40, 50)),
]
KIND_H = {"pet": 0.205, "tall": 0.167, "can": 0.122, "slim": 0.133}      # real heights (m): the picture always fills the cell


def one_good(i):
    name, kind, liq, cap, lab, ink, second = GOODS[i]
    w, h = GW * K, GH * K
    img = Image.new("RGB", (w, h), liq)
    d = ImageDraw.Draw(img)
    r = T.rng("good%d" % i)
    if kind == "pet":
        d.rectangle((0, 0, w, h * 0.075), fill=cap)                                     # cap with ribs
        for x in range(0, w, 14):
            d.line((x, 0, x, h * 0.07), fill=tuple(int(v * 0.8) for v in cap), width=3)
        d.rectangle((0, h * 0.075, w, h * 0.12), fill=tuple(int(v * 0.6 + 90) for v in liq))
        y0, y1 = int(h * 0.36), int(h * 0.8)
        for yy in (h * 0.84, h * 0.88, h * 0.92):
            d.line((0, yy, w, yy), fill=tuple(int(v * 0.72) for v in liq), width=8)
    else:
        rim = (196, 198, 202)
        d.rectangle((0, 0, w, h * 0.05), fill=rim)
        d.rectangle((0, h * 0.95, w, h), fill=rim)
        y0, y1 = int(h * 0.05), int(h * 0.95)
    d.rectangle((0, y0, w, y1), fill=lab)
    # a shape in the second colour: hill, wave, bar or sun
    k = i % 5
    if k == 0:
        d.polygon([(0, y1), (0, y1 - (y1 - y0) * 0.22), (w * 0.35, y1 - (y1 - y0) * 0.36), (w * 0.7, y1 - (y1 - y0) * 0.18), (w, y1 - (y1 - y0) * 0.3), (w, y1)], fill=second)
    elif k == 1:
        d.rectangle((0, y0, w, y0 + (y1 - y0) * 0.14), fill=second)
        d.rectangle((0, y1 - (y1 - y0) * 0.1, w, y1), fill=second)
    elif k == 2:
        q = (y1 - y0) * 0.3
        d.ellipse((w * 0.5 - q, (y0 + y1) / 2 - q, w * 0.5 + q, (y0 + y1) / 2 + q), fill=second)
    elif k == 3:
        d.polygon([(0, y1), (w, y0 + (y1 - y0) * 0.5), (w, y1)], fill=second)
    else:
        for _ in range(16):
            x, y, q = r.uniform(0, w), r.uniform(y0, y1), r.uniform(6, 26)
            d.ellipse((x - q, y - q, x + q, y + q), outline=second, width=5)
    vertical = kind == "pet" and len(name) <= 3 or name in ("緑茶", "濃茶", "麦茶", "ほうじ茶", "ブラック")
    if vertical:
        text_fit(d, (w * 0.3, y0 + 8, w * 0.7, y1 - 8), name, ink, 150, vertical=True, serif=i in (0, 1, 2, 3))
    else:
        text_fit(d, (w * 0.17, y0 + (y1 - y0) * 0.22, w * 0.83, y0 + (y1 - y0) * 0.62), name, ink, 120)
        d.line((w * 0.25, y0 + (y1 - y0) * 0.68, w * 0.75, y0 + (y1 - y0) * 0.68), fill=ink, width=5)
    d.line((0, y0, w, y0), fill=tuple(int(v * 0.8) for v in lab), width=4)
    # roundness: u runs with the angle over the front half; the lamps stand behind and above, a bright line where they mirror
    a = np.asarray(img).astype(np.float64) / 255.0
    th = (np.arange(w) + 0.5) / w * np.pi
    sh = 0.42 + 0.58 * np.sin(th) ** 0.8
    if kind == "pet":
        sh = sh + 0.28 * np.exp(-((th - 0.35) / 0.12) ** 2) * 0.6
    spec = 0.22 * np.exp(-((th - 1.05) / 0.09) ** 2) + 0.1 * np.exp(-((th - 2.2) / 0.06) ** 2)
    v = np.linspace(1.06, 0.8, h)[:, None]
    return to_img(np.clip(a * (sh[None, :] * v)[..., None] + spec[None, :, None] * v[..., None], 0, 1))


def strip(seed, prices, sold):
    """Ten units: the blue つめた～い band, the price, the button window."""
    w, h = 1000 * K, 64 * K
    img = Image.new("RGB", (w, h), (236, 238, 240))
    d = ImageDraw.Draw(img)
    for k in range(10):
        x0, x1 = k * 100 * K, (k + 1) * 100 * K
        d.rectangle((x0 + 10, 6, x1 - 10, h * 0.4), fill=(28, 96, 196))
        text_fit(d, (x0 + 18, 8, x1 - 18, h * 0.38), "つめた～い", (255, 255, 255), 66)
        text_fit(d, (x0 + 30, h * 0.42, x1 - 30, h * 0.7), "%d円" % prices[k], (30, 30, 34), 66)
        c = (60, 20, 20) if k in sold else (210, 226, 236)
        d.rounded_rectangle((x0 + 60, h * 0.74, x1 - 60, h * 0.95), radius=16, fill=c)
        if k in sold:
            text_fit(d, (x0 + 70, h * 0.74, x1 - 70, h * 0.95), "売切", (255, 70, 50), 44)
        d.line((x0, 0, x0, h), fill=(170, 174, 178), width=4)
    return img


def header(i):
    w, h = 680 * K, 48 * K
    base, ink, text = (((206, 34, 36), (255, 255, 255), "冷たい飲みもの"), ((34, 96, 190), (255, 255, 255), "ひとやすみ  冷たい飲みもの"),
                       ((236, 240, 242), (28, 96, 186), "お茶  水  珈琲  冷たい飲みもの"))[i]
    img = grad(w, h, tuple(min(1, v / 255 * 1.06) for v in base), tuple(v / 255 * 0.9 for v in base))
    d = ImageDraw.Draw(img)
    text_fit(d, (w * 0.05, h * 0.1, w * 0.95, h * 0.9), text, ink, 170)
    if i == 0:
        for x in (w * 0.08, w * 0.92):
            for a in range(6):                                             # ice star
                t = a * np.pi / 3
                d.line((x, h / 2, x + np.cos(t) * 62, h / 2 + np.sin(t) * 62), fill=ink, width=9)
    return img


def coin():
    w, h = 240 * K, 252 * K
    img = Image.new("RGB", (w, h), (64, 66, 70))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((20, 20, w - 20, h - 20), radius=24, outline=(96, 98, 102), width=8)
    d.rounded_rectangle((60, 60, 560, 210), radius=14, fill=(14, 16, 16))                       # amount
    for k in range(3):
        text_fit(d, (90 + k * 150, 70, 220 + k * 150, 200), "0" if k == 2 else "-", (255, 66, 30) if k == 2 else (60, 20, 14), 130)
    d.rounded_rectangle((600, 60, 900, 210), radius=14, fill=(210, 212, 214))
    text_fit(d, (610, 64, 890, 130), "おつり", (30, 30, 34), 56)
    d.rounded_rectangle((720, 140, 780, 200), radius=20, fill=(120, 30, 24))
    d.rounded_rectangle((60, 260, 560, 470), radius=14, fill=(176, 178, 182))                   # bank notes
    d.rectangle((100, 350, 520, 384), fill=(10, 10, 12))
    text_fit(d, (80, 270, 540, 340), "千円札", (20, 60, 130), 60)
    d.polygon([(310 - 40, 400), (310 + 40, 400), (310, 450)], fill=(20, 60, 130))
    d.rounded_rectangle((640, 270, 860, 480), radius=110, fill=(150, 152, 156))                 # coins
    d.rounded_rectangle((738, 300, 762, 440), radius=10, fill=(8, 8, 10))
    d.rounded_rectangle((60, 540, 420, 900), radius=30, fill=(24, 26, 30))                      # card reader
    d.ellipse((130, 610, 350, 830), outline=(70, 150, 220), width=18)
    text_fit(d, (110, 840, 370, 892), "カード", (200, 206, 212), 46)
    d.rounded_rectangle((500, 560, 880, 700), radius=20, fill=(196, 198, 202))                  # return lever
    text_fit(d, (520, 580, 720, 680), "返却", (170, 30, 30), 80)
    d.ellipse((750, 580, 850, 680), fill=(110, 112, 116))
    d.rectangle((500, 750, 880, 900), fill=(238, 238, 234))
    text_fit(d, (510, 760, 870, 822), "新しい五百円玉は", (30, 30, 30), 44)
    text_fit(d, (510, 828, 870, 890), "使えません", (190, 30, 30), 56)
    return img


def advert(i):
    w, h = 384 * K, 252 * K
    r = T.rng("ad%d" % i)
    if i == 0:                                                              # summer: bubbles, a wave
        img = grad(w, h, (0.36, 0.68, 0.9), (0.9, 0.96, 0.98))
        d = ImageDraw.Draw(img)
        x = np.linspace(0, w, 60)
        for q, c in ((0.62, (120, 196, 232)), (0.72, (60, 150, 214)), (0.84, (26, 106, 186))):
            y = h * q + np.sin(x / w * 7 + q * 9) * 44
            d.polygon([(0, h)] + list(zip(x, y)) + [(w, h)], fill=c)
        for _ in range(70):
            a, b, q = r.uniform(0, w), r.uniform(h * 0.1, h), r.uniform(6, 34)
            d.ellipse((a - q, b - q, a + q, b + q), outline=(250, 253, 255), width=5)
        text_fit(d, (w * 0.06, h * 0.08, w * 0.94, h * 0.44), "のどに、夏。", (255, 255, 255), 230)
        text_fit(d, (w * 0.3, h * 0.46, w * 0.94, h * 0.6), "炭酸水  よく冷えてます", (16, 70, 140), 100)
    else:                                                                   # tea: hills and a leaf
        img = grad(w, h, (0.95, 0.94, 0.84), (0.84, 0.88, 0.62))
        d = ImageDraw.Draw(img)
        x = np.linspace(0, w, 60)
        for q, c in ((0.6, (150, 180, 90)), (0.72, (96, 142, 60)), (0.85, (40, 96, 44))):
            y = h * q + np.sin(x / w * 5 + q * 11) * 60
            d.polygon([(0, h)] + list(zip(x, y)) + [(w, h)], fill=c)
        text_fit(d, (w * 0.05, h * 0.1, w * 0.5, h * 0.5), "緑茶", (24, 76, 36), 330, serif=True)
        text_fit(d, (w * 0.52, h * 0.14, w * 0.96, h * 0.3), "すっきり、にがい。", (60, 70, 40), 110, serif=True)
        d.ellipse((w * 0.78, h * 0.34, w * 0.9, h * 0.53), fill=(196, 48, 36))
        text_fit(d, (w * 0.79, h * 0.36, w * 0.89, h * 0.51), "冷", (255, 255, 255), 140, serif=True)
    a = np.asarray(img).astype(np.float64) / 255.0                           # years in the sun: paler, a little blue
    a = a * 0.8 + np.array([0.13, 0.15, 0.16])
    return to_img(np.clip(a, 0, 1))


def sticker(cell, base, lines, ink, border=None, sizes=None):
    x0, y0, x1, y1 = CELLS[cell]
    w, h = (x1 - x0) * K, (y1 - y0) * K
    img = Image.new("RGB", (w, h), base)
    d = ImageDraw.Draw(img)
    if border:
        d.rectangle((10, 10, w - 11, h - 11), outline=border, width=10)
    n = len(lines)
    ys = np.cumsum([0.0] + list(sizes or [1.0 / n] * n))
    for k, t in enumerate(lines):
        text_fit(d, (30, h * (0.07 + 0.86 * ys[k]), w - 30, h * (0.07 + 0.86 * ys[k + 1])), t, ink[k] if isinstance(ink, list) else ink, 150)
    return img


def vending_atlas():
    col = Image.new("RGB", (N * K, N * K), (120, 120, 120))
    glow = Image.new("RGB", (N * K, N * K), (0, 0, 0))

    def put(cell, img, albedo=1.0, light=0.0):
        x0, y0, x1, y1 = big(CELLS[cell])
        img = img.convert("RGB").resize((x1 - x0, y1 - y0), Image.LANCZOS)
        a = np.asarray(img).astype(np.float64)
        col.paste(Image.fromarray(np.clip(a * albedo + 0.5, 0, 255).astype(np.uint8)), (x0, y0))
        if light > 0:
            glow.paste(Image.fromarray(np.clip(a * light + 0.5, 0, 255).astype(np.uint8)), (x0, y0))
    for i in range(20):
        put("good%d" % i, one_good(i), 0.3, 1.0)
    put("strip0", strip("a", [160, 160, 140, 140, 120, 130, 160, 150, 160, 160], {7}), 0.4, 0.8)
    put("strip1", strip("b", [130, 130, 130, 140, 140, 140, 160, 150, 120, 200], {2, 9}), 0.4, 0.8)
    for i in range(3):
        put("head%d" % i, header(i), 0.5, 0.82)
    # back plate: milk plate with three tubes behind it, dust on the lower edge; and the floor of the case with what flew in at night
    w, h = 164 * K, 144 * K
    y = np.linspace(0, 1, h)[:, None]
    lum = 0.7 + 0.16 * sum(np.exp(-((y - c) / 0.1) ** 2) for c in (0.12, 0.46, 0.8)) - 0.12 * np.clip((y - 0.9) / 0.1, 0, 1)
    x = np.abs(np.linspace(-1, 1, w))[None, :]
    lum = lum * (1 - 0.16 * x ** 4)
    a = np.repeat(np.repeat(lum, 1, axis=1)[..., None], 3, axis=2) * np.array([0.95, 1.0, 1.03])
    put("back", to_img(np.clip(a, 0, 1)), 0.4, 1.0)
    tray = to_img(np.clip(np.ones((h, w, 3)) * np.array([0.6, 0.62, 0.62]) * (1 + 0.05 * np.asarray(Image.fromarray(T.pnoise("tray", 20)).resize((w, h))))[..., None], 0, 1))
    d = ImageDraw.Draw(tray)
    r = T.rng("flies")
    for _ in range(46):
        px, py, q, t = r.uniform(0, w), h * (1 - r.uniform(0.0, 1.0) ** 2 * 0.95), r.uniform(5, 14), r.uniform(0, np.pi)
        dx, dy = np.cos(t) * q * 1.4, np.sin(t) * q * 1.4
        d.line((px - dx, py - dy, px + dx, py + dy), fill=(44, 34, 26), width=int(q * 0.8))
        d.ellipse((px - q * 1.3, py - q * 0.6, px + q * 1.3, py + q * 0.6), fill=(96, 84, 68))
        d.line((px - dx * 0.8, py - dy * 0.8, px + dx * 0.8, py + dy * 0.8), fill=(40, 30, 24), width=int(q * 0.6))
    put("tray", tray, 0.5, 0.55)
    put("coin", coin())
    x0, y0, _, _ = big(CELLS["coin"])                                          # what glows on the coin panel: the digit, the ring of the reader
    c = coin()
    g = Image.new("RGB", c.size, (0, 0, 0))
    for box in ((60, 60, 560, 210), (120, 600, 360, 840)):
        g.paste(c.crop(box), box[:2])
    ga = np.asarray(g).astype(np.float64)
    glow.paste(Image.fromarray((ga * (ga.max(axis=2, keepdims=True) > 90)).astype(np.uint8)), (x0, y0))
    put("ad0", advert(0)), put("ad1", advert(1))
    put("addr", sticker("addr", (240, 240, 236), ["この自動販売機の住所", "岩槻区本町", "緊急のときにお使いください"], [(30, 30, 30), (20, 60, 140), (180, 30, 30)], (20, 60, 140), (0.28, 0.44, 0.28)))
    put("kuzu", sticker("kuzu", (244, 232, 120), ["あきかん・ペットボトルは", "リサイクルボックスへ"], (30, 80, 40), (30, 80, 40)))
    put("bin0", sticker("bin0", (238, 240, 240), ["かん・びん", "ペットボトル"], (24, 80, 160)))
    put("bin1", sticker("bin1", (238, 240, 240), ["一般ごみは", "入れないで下さい"], (190, 30, 30)))
    put("warn", sticker("warn", (246, 206, 40), ["転倒注意", "押さないで下さい"], (30, 26, 20), (30, 26, 20), (0.6, 0.4)))
    put("cam", sticker("cam", (236, 238, 238), ["お問い合わせは", "近くの販売店まで"], (40, 44, 50), (150, 154, 160)))
    w, h = 400 * K, 168 * K                                                     # side of the cabinet: one big faded word
    side = Image.new("RGB", (w, h), (214, 216, 214))
    d = ImageDraw.Draw(side)
    d.polygon([(0, h), (0, h * 0.72), (w * 0.4, h * 0.56), (w, h * 0.8), (w, h)], fill=(150, 178, 196))
    text_fit(d, (w * 0.06, h * 0.08, w * 0.94, h * 0.55), "冷たい飲みもの", (110, 140, 166), 250)
    put("side", side)
    lock = Image.new("RGB", (320, 320), (150, 152, 156))
    d = ImageDraw.Draw(lock)
    d.ellipse((60, 60, 260, 260), fill=(110, 112, 116))
    d.ellipse((110, 110, 210, 210), fill=(190, 192, 196))
    d.rectangle((152, 120, 168, 200), fill=(20, 20, 22))
    put("lock", lock)
    for cell, base, on in (("btn", (206, 224, 236), 0.85), ("btnsold", (70, 22, 20), 1.0)):
        b = Image.new("RGB", (320, 160), base)
        d = ImageDraw.Draw(b)
        d.rounded_rectangle((8, 8, 311, 151), radius=20, outline=(120, 128, 136), width=8)
        if cell == "btnsold":
            text_fit(d, (30, 20, 290, 140), "売切", (255, 70, 50), 110)
        put(cell, b, 0.5, on)
    save("Vend_Kit", col)
    save("Vend_Kit", glow, "Emission")


# ------------------------------------------------------------------------------------------------ what hangs on poles
AW, AH = 126, 336                                       # one advert: 0.45 x 1.2 m as a sleeve sign, half the pole round x 1.4 m as a wrap
PCELLS = {"ad%d" % i: (128 * (i % 8), 340 * (i // 8), 128 * (i % 8) + AW, 340 * (i // 8) + AH) for i in range(16)}
PCELLS.update({"sheet": (0, 684, 168, 1020), "paper0": (172, 684, 292, 852), "paper1": (296, 684, 416, 852), "paper2": (420, 684, 540, 852), "paper3": (544, 684, 664, 852),
               "kva0": (172, 856, 292, 936), "kva1": (296, 856, 416, 936), "high": (420, 856, 540, 936), "climb": (544, 856, 664, 936),
               "rules": (668, 684, 908, 852), "mirror": (912, 684, 1020, 768), "noparking": (912, 772, 1020, 936), "wood": (668, 856, 908, 936),
               "box": (172, 940, 292, 1020), "plate": (296, 940, 416, 1020), "rust": (420, 940, 664, 1020), "tape": (668, 940, 908, 1020)})

# name, line above, line below, base, ink, stripe
ADS = [
    ("芦田内科", "内科・小児科", "この先", (246, 246, 240), (190, 30, 34), (190, 30, 34)),
    ("ひばり堂薬局", "処方せん", "すぐそこ", (250, 250, 246), (20, 110, 70), (236, 190, 50)),
    ("鍵の岡本", "合かぎ・錠前", "この先", (248, 214, 60), (30, 30, 34), (190, 36, 30)),
    ("荒井畳店", "畳・ふすま", "本町", (244, 240, 226), (34, 70, 40), (120, 150, 80)),
    ("かやの木", "学習塾", "小・中学生", (28, 74, 150), (255, 255, 255), (246, 200, 50)),
    ("黄梅堂", "菓子処", "本町通り", (250, 236, 196), (120, 40, 30), (214, 150, 40)),
    ("白鷺", "クリーニング", "この先", (226, 240, 250), (30, 90, 170), (30, 90, 170)),
    ("丸三", "米穀", "配達します", (196, 40, 36), (255, 250, 230), (250, 220, 120)),
    ("久寿堂", "雛人形", "本町通り", (150, 26, 40), (252, 232, 180), (230, 180, 80)),
    ("かねこ", "麺処", "この先", (34, 34, 40), (250, 250, 244), (200, 50, 40)),
    ("大島自動車", "車検・整備", "すぐそこ", (248, 248, 246), (20, 60, 140), (220, 40, 40)),
    ("ウドノ", "理容", "この先", (240, 246, 250), (190, 34, 50), (40, 80, 170)),
    ("花の木村", "生花・鉢植", "本町", (252, 244, 246), (170, 40, 90), (70, 140, 70)),
    ("楠田工務店", "新築・修繕", "本町", (232, 226, 210), (60, 44, 34), (150, 110, 70)),
    ("田端酒店", "地酒・米", "配達します", (24, 60, 44), (250, 246, 230), (210, 180, 90)),
    ("電器の三浦", "取付・修理", "すぐそこ", (250, 226, 70), (24, 60, 140), (24, 60, 140)),
]


def pole_ad(i):
    name, over, under, base, ink, stripe = ADS[i]
    w, h = AW * K, AH * K
    img = Image.new("RGB", (w, h), base)
    d = ImageDraw.Draw(img)
    if i % 3 == 0:
        d.rectangle((0, 0, w, h * 0.17), fill=stripe)
        text_fit(d, (20, h * 0.02, w - 20, h * 0.15), over, base, 120)
    elif i % 3 == 1:
        d.rectangle((0, h * 0.165, w, h * 0.18), fill=stripe)
        text_fit(d, (20, h * 0.02, w - 20, h * 0.15), over, ink, 120)
    else:
        d.rectangle((18, 18, w - 19, h - 19), outline=stripe, width=14)
        text_fit(d, (44, h * 0.035, w - 44, h * 0.15), over, ink, 110)
    text_fit(d, (w * 0.12, h * 0.2, w * 0.88, h * 0.82), name, ink, 380, vertical=True, serif=i in (3, 5, 8, 14))
    if i % 2 == 0:
        d.rectangle((0, h * 0.85, w, h), fill=stripe)
        text_fit(d, (30, h * 0.86, w - 30, h * 0.985), under, base if sum(stripe) < 480 else ink, 110)
    else:
        text_fit(d, (40, h * 0.85, w - 40, h * 0.96), under, ink, 100)
    return weather(img, "ad%d" % i, fade=[0.12, 0.3, 0.2][i % 3], streak=0.3)


def weather(img, seed, fade=0.15, streak=0.25, spots=0.0):
    """Bleached by the sun, dust that ran down, a darker lower edge."""
    a = np.asarray(img.convert("RGB")).astype(np.float64) / 255.0
    h, w = a.shape[:2]
    n = np.asarray(Image.fromarray(T.pnoise("wa" + seed, 40)).resize((w, h), Image.BICUBIC))
    run = np.asarray(Image.fromarray(T.pnoise("wb" + seed, 5)[:8]).resize((w, h), Image.BICUBIC))
    y = np.linspace(0, 1, h)[:, None]
    k = 1 - streak * np.clip(run - 0.5, 0, 2) * (0.35 + 0.65 * y) * 0.5 - 0.05 * np.clip(n, -1, 2) - 0.16 * np.clip((y - 0.9) / 0.1, 0, 1)
    g = a.mean(axis=2, keepdims=True)
    a = a * (1 - fade) + (g * 0.5 + 0.42) * fade
    a = a * k[..., None] * np.array([1.0, 0.985, 0.95])
    return to_img(np.clip(a * 0.94, 0, 1))


def paper(i):
    """Notices that stayed: paper with a torn corner on the grey of the pole."""
    w, h = 120 * K, 168 * K
    r = T.rng("paper%d" % i)
    base = ((250, 246, 230), (244, 232, 120), (240, 244, 248), (250, 226, 222))[i]
    img = Image.new("RGB", (w, h), base)
    d = ImageDraw.Draw(img)
    t = (("ピアノ教室", "生徒募集", "見学できます"), ("古紙回収", "お知らせ", "朝八時まで"), ("防犯", "見回り中", "本町自治会"), ("夏まつり", "お手伝い募集", "本町自治会"))[i]
    ink = ((40, 60, 120), (120, 30, 20), (180, 30, 36), (190, 60, 40))[i]
    text_fit(d, (30, h * 0.07, w - 30, h * 0.36), t[0], ink, 150)
    text_fit(d, (30, h * 0.4, w - 30, h * 0.62), t[1], (40, 40, 44), 110)
    text_fit(d, (60, h * 0.74, w - 60, h * 0.9), t[2], (60, 60, 64), 80)
    pole = (134, 132, 126)
    c = [(0, 0), (w, 0), (w, h), (0, h)][i]
    sx, sy = (1 if c[0] == 0 else -1), (1 if c[1] == 0 else -1)
    pts = [(c[0], c[1])] + [(c[0] + sx * q * w * 0.55, c[1] + sy * (1 - q) * h * 0.4 * r.uniform(0.7, 1.15)) for q in np.linspace(0, 1, 9)]
    d.polygon(pts, fill=pole)
    return weather(img, "paper%d" % i, 0.3, 0.6)


def pole_atlas():
    col = Image.new("RGB", (N * K, N * K), (128, 126, 120))

    def put(cell, img):
        x0, y0, x1, y1 = big(PCELLS[cell])
        col.paste(img.convert("RGB").resize((x1 - x0, y1 - y0), Image.LANCZOS), (x0, y0))
    for i in range(16):
        put("ad%d" % i, pole_ad(i))
    for i in range(4):
        put("paper%d" % i, paper(i))
    # sheet against posters: grey-green plastic with rows of studs, remains of glue. As light as the concrete round it (0.55): a darker one cuts the pole in two at dusk (FR-565)
    w, h = 168 * K, 336 * K
    y, x = np.mgrid[0:h, 0:w].astype(np.float64)
    q = 7 * K
    gx, gy = (x + (np.floor(y / q) % 2) * q / 2) % q - q / 2, y % q - q / 2
    stud = np.exp(-((gx ** 2 + gy ** 2) / (q * 0.24) ** 2))
    lit = np.clip((gx * 0.3 - gy) / q, -1, 1) * np.exp(-((np.hypot(gx, gy) - q * 0.26) / (q * 0.12)) ** 2)
    a = np.array([0.58, 0.62, 0.57])[None, None, :] * (1 + 0.10 * stud + 0.22 * lit)[..., None]
    img = weather(to_img(np.clip(a, 0, 1)), "sheet", 0.05, 0.5)
    d = ImageDraw.Draw(img)
    r = T.rng("glue")
    for _ in range(5):
        px, py = r.uniform(0.05, 0.75) * w, r.uniform(0.1, 0.75) * h
        for _k in range(12):
            a0, b0 = px + r.uniform(0, 90), py + r.uniform(0, 60)
            d.polygon([(a0, b0), (a0 + r.uniform(10, 60), b0 + r.uniform(-8, 8)), (a0 + r.uniform(5, 50), b0 + r.uniform(8, 40))], fill=(196, 192, 178))
    put("sheet", img)

    def plate(cell, base, lines, ink, border=None, sizes=None, fade=0.12):
        x0, y0, x1, y1 = PCELLS[cell]
        w, h = (x1 - x0) * K, (y1 - y0) * K
        im = Image.new("RGB", (w, h), base)
        d = ImageDraw.Draw(im)
        if border:
            d.rectangle((8, 8, w - 9, h - 9), outline=border, width=12)
        ys = np.cumsum([0.0] + list(sizes or [1.0 / max(1, len(lines))] * len(lines)))
        for k, t in enumerate(lines):
            text_fit(d, (26, h * (0.07 + 0.86 * ys[k]), w - 26, h * (0.07 + 0.86 * ys[k + 1])), t, ink[k] if isinstance(ink, list) else ink, 330)
        put(cell, weather(im, cell, fade, 0.35))
    plate("kva0", (226, 228, 226), ["30"], (30, 34, 40), (90, 92, 94))
    plate("kva1", (226, 228, 226), ["50"], (30, 34, 40), (90, 92, 94))
    plate("high", (246, 208, 40), ["高圧危険"], (190, 24, 24), (30, 26, 20))
    plate("climb", (244, 244, 240), ["のぼるな", "あぶない"], [(196, 30, 30), (30, 34, 40)], (196, 30, 30))
    plate("rules", (238, 244, 238), ["ごみ集積所", "燃えるごみ  月・木", "資源・びん・かん  水", "朝八時までに出しましょう"], [(20, 100, 60), (40, 40, 44), (40, 40, 44), (180, 40, 30)], (20, 100, 60), (0.34, 0.22, 0.22, 0.22))
    plate("mirror", (246, 206, 40), ["注意"], (30, 26, 22), (30, 26, 22))
    plate("noparking", (244, 244, 240), ["この前", "駐車", "ご遠慮", "下さい"], [(40, 40, 46), (190, 30, 34), (40, 40, 46), (40, 40, 46)], (190, 30, 34))
    plate("box", (150, 152, 150), ["端子函"], (60, 62, 64), None, None, 0.05)
    plate("plate", (232, 234, 232), ["本町支", "21  B"], (24, 70, 50), (24, 70, 50))
    for cell, base, seed in (("rust", (120, 74, 46), "r"), ("tape", (184, 168, 130), "t"), ("wood", (138, 112, 82), "w")):
        x0, y0, x1, y1 = PCELLS[cell]
        w, h = (x1 - x0) * K, (y1 - y0) * K
        n = np.asarray(Image.fromarray(T.fbm("p4" + seed)).resize((w, h), Image.BICUBIC))
        if cell == "wood":
            n = np.asarray(Image.fromarray(T.fbm("p4" + seed)[:60]).resize((w, h), Image.BICUBIC))
        put(cell, to_img(np.clip(np.array(base)[None, None, :] / 255.0 * (1 + 0.22 * n)[..., None], 0, 1)))
    save("PoleThings", col)


def main():
    vending_atlas()
    pole_atlas()


if __name__ == "__main__":
    main()
    for p in T.WRITTEN:
        print("[street things]", p)
