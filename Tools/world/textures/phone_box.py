"""phone_box.py - the one picture of the phone box (graphics loop round 3, critic point 3; DECISIONS FR-440).

Streets_Fill_PhoneHeader was a 1024 px picture of four characters; now it is an atlas: the header band above, below it everything inside the box that is
printed, painted or dirty (face of the telephone, how-to card, plates, directory spines, floor, kick panels, lamp cover with dead insects) and a row of
plain paints, so the whole inside is one material and one draw. CELLS (pixels, y down) is read by blender/streets_fill.py phone_booth().
The emission picture holds the header, the lamp cover, the small display, the lamp of the card slot and, weakly, what the lamp of the box shines on (GLOW).

Own drawing (Pillow, numpy, fixed seeds); lettering Noto Sans CJK JP. A card telephone as such, no maker, no operator, no mark, no telephone number;
of the emergency services only the two numbers 110 and 119.

Run:  /home/user/bpyvenv/bin/python Tools/world/textures/phone_box.py [preview.png]     (also run by streets_fill_textures.py)
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import streets_textures as T  # noqa: E402

N, K = 1024, 2                                   # drawn at twice the size
CELLS = {
    "header": (0, 0, 1024, 168),
    "face": (4, 176, 433, 880),                  # 195 x 320 mm at 2.2 px / mm
    "card": (444, 176, 684, 512),                # how-to card, 150 x 210 mm
    "place": (444, 520, 684, 592),               # where am I plate, 200 x 60 mm
    "nobill": (444, 600, 564, 680),              # はり紙禁止, 90 x 60 mm
    "sticker": (572, 600, 684, 680),             # 緊急 110 119
    "floor": (694, 176, 950, 432),
    "lamp": (694, 440, 950, 568),
    "kick": (694, 576, 950, 672),
    "spine0": (444, 690, 700, 746), "spine1": (444, 752, 700, 808), "spine2": (444, 814, 700, 834),
    "pages": (444, 842, 700, 890),
    "cover": (710, 690, 950, 890),
}
PAINTS = {                                       # sRGB 0-255: the box is lit by its own lamp from half a metre, so nothing here is lighter than 165
    "green": (24, 112, 62), "deep": (13, 60, 35), "black": (18, 19, 20), "hand": (74, 78, 78), "steel": (118, 122, 123), "paper": (158, 157, 146),
    "board": (66, 72, 71), "shelf": (88, 93, 92), "key": (150, 153, 147), "red": (150, 24, 20), "back": (120, 118, 108), "coin": (128, 82, 48),
}
PX, PY, PS = 4, 960, 56                          # row of plain paints: first corner, size
FACE_MM = (195.0, 320.0)
PLACE = "人形博物館前"                              # what the plate says of where the box stands; `main` holds it against the layout (R5G-2: it named the station square, 609 m away)
KEYS = [(14 + 32 * c, 106 + 26 * r, 27, 20) for r in range(4) for c in range(3)]             # x, y, w, h in mm on the face
G = PAINTS["green"]


def uv(cell, box=None):
    """(u0, v0, u1, v1) of a cell; box = part of it in 0-1 (x0, y0, x1, y1, y down)."""
    x0, y0, x1, y1 = CELLS[cell]
    if box:
        w, h = x1 - x0, y1 - y0
        x0, y0, x1, y1 = x0 + box[0] * w, y0 + box[1] * h, x0 + box[2] * w, y0 + box[3] * h
    return x0 / N, 1 - y1 / N, x1 / N, 1 - y0 / N


def paint_uv(name):
    i = list(PAINTS).index(name)
    return (PX + i * PS + PS / 2 + i * 8) / N, 1 - (PY + PS / 2) / N


class Pen:
    """Draws in the units of one cell (millimetres, or parts of it)."""

    def __init__(self, img, cell, w, h):
        self.im, self.d = img, ImageDraw.Draw(img)
        x0, y0, x1, y1 = CELLS[cell]
        self.x, self.y, self.sx, self.sy = x0 * K, y0 * K, (x1 - x0) * K / w, (y1 - y0) * K / h

    def b(self, x0, y0, x1, y1):
        return self.x + x0 * self.sx, self.y + y0 * self.sy, self.x + x1 * self.sx, self.y + y1 * self.sy

    def rect(self, x0, y0, x1, y1, c, r=0.0, line=None, lw=0.0):
        self.d.rounded_rectangle(self.b(x0, y0, x1, y1), radius=r * self.sx, fill=c, outline=line, width=int(lw * self.sx))

    def oval(self, x0, y0, x1, y1, c, line=None, lw=0.0):
        self.d.ellipse(self.b(x0, y0, x1, y1), fill=c, outline=line, width=int(lw * self.sx))

    def line(self, pts, c, w):
        self.d.line([(self.x + x * self.sx, self.y + y * self.sy) for x, y in pts], fill=c, width=max(1, int(w * self.sx)), joint="curve")

    def poly(self, pts, c):
        self.d.polygon([(self.x + x * self.sx, self.y + y * self.sy) for x, y in pts], fill=c)

    def text(self, x, y, s, size, c, bold=True, anchor="mm"):
        self.d.text((self.x + x * self.sx, self.y + y * self.sy), s, font=T.font(max(6, int(size * self.sy)), bold), fill=c, anchor=anchor)


def handset(p, x, y, s, c):
    """Small pictogram of a receiver, `s` high."""
    p.line([(x - s * .30, y - s * .34), (x - s * .02, y - s * .05), (x + s * .26, y + s * .32)], c, s * .17)
    p.oval(x - s * .52, y - s * .52, x - s * .12, y - s * .16, c)
    p.oval(x + s * .10, y + s * .16, x + s * .50, y + s * .52, c)


def face(img, em):
    p, e = Pen(img, "face", *FACE_MM), Pen(em, "face", *FACE_MM)
    W, ink = (166, 170, 160), (14, 40, 26)
    p.rect(0, 0, 195, 320, G)
    p.rect(0, 0, 195, 40, PAINTS["deep"]); handset(p, 18, 20, 21, W); p.text(110, 20, "カード公衆電話", 16.5, W)
    # display
    p.rect(10, 48, 116, 90, (16, 18, 18), r=3); p.rect(17, 54, 109, 84, (82, 100, 74), r=1.5)
    for i, s in enumerate(("カードまたは硬貨を", "お入れください")):
        p.text(20, 62.5 + 14 * i, s, 9.4, (20, 30, 22), anchor="lm"); e.rect(17, 54, 109, 84, (74, 98, 66), r=1.5) if i == 0 else None
        e.text(20, 62.5, "カードまたは硬貨を", 9.4, (8, 12, 8), anchor="lm")
    e.text(20, 76.5, "お入れください", 9.4, (8, 12, 8), anchor="lm")
    # card slot with its lamp
    p.rect(122, 48, 187, 90, (120, 124, 122), r=3); p.rect(127, 71, 182, 77, (6, 7, 7)); p.text(147, 58, "カード", 9, ink)
    p.poly([(166, 54), (176, 54), (171, 63)], ink); p.oval(178, 53, 185, 60, (170, 26, 18)); e.oval(178, 53, 185, 60, (255, 46, 30)); p.text(154, 84, "この面を上に", 6, ink, bold=False)
    # keypad: a dark tray, the keys stand on it as boxes that take their tops from here
    p.rect(8, 99, 112, 212, (18, 26, 22), r=4)
    for (x, y, w, h), s in zip(KEYS, "123456789*0#"):
        p.rect(x, y, x + w, y + h, PAINTS["key"], r=2.5); p.rect(x, y + h - 2.2, x + w, y + h, (104, 107, 102), r=1)
        p.text(x + w / 2, y + h / 2 - .6 + (3 if s == "*" else 0), "＊" if s == "*" else s, 15.5, (22, 26, 26))
    # coins, volume, emergency
    p.rect(122, 99, 187, 150, (126, 128, 126), r=3); p.rect(132, 106, 137, 142, (5, 6, 6)); p.text(164, 113, "10円", 11, ink); p.text(164, 127, "100円", 11, ink); p.text(164, 141, "硬貨", 9, ink)
    p.rect(122, 156, 187, 180, (150, 153, 147), r=3); p.text(141, 168, "音量", 9.5, ink)
    for i in range(4):
        p.rect(158 + 6 * i, 173 - 3 * i, 162 + 6 * i, 175, ink)
    p.rect(122, 186, 187, 212, (158, 26, 22), r=3); p.text(154.5, 193.5, "緊急", 9, (206, 200, 188)); p.text(154.5, 204.5, "110  119", 10.5, (206, 200, 188))
    # three steps
    p.rect(8, 220, 187, 264, (158, 158, 148), r=2)
    for i, (a, b) in enumerate((("受話器を", "とる"), ("カード・硬貨", "を入れる"), ("ダイヤル", "する"))):
        x = 9 + 60 * i; p.oval(x + 3, 223, x + 15, 235, (24, 92, 54)); p.text(x + 9, 228.6, str(i + 1), 9.5, W)
        p.text(x + 29, 245, a, 9.2, ink); p.text(x + 29, 256, b, 9.2, ink)
        if i == 0:
            handset(p, x + 38, 230, 13, ink)
        elif i == 1:
            p.rect(x + 28, 225, x + 48, 236, (178, 142, 60), r=1); p.line([(x + 28, 228), (x + 48, 228)], ink, 1.4)
        else:
            for k in range(6):
                p.rect(x + 30 + 6 * (k % 3), 225 + 6 * (k // 3), x + 34.5 + 6 * (k % 3), 229.5 + 6 * (k // 3), ink)
    # what comes back
    p.rect(8, 272, 112, 296, (12, 40, 25), r=3); p.rect(16, 281, 104, 287, (4, 5, 5)); p.text(60, 304, "カード返却口", 8.6, W)
    p.rect(124, 272, 185, 300, (6, 9, 8), r=3); p.text(154, 308, "硬貨返却口", 8.6, W)


def how_to(img):
    p = Pen(img, "card", 150, 210)
    pap, ink, grn = (160, 158, 146), (34, 38, 38), (22, 96, 58)
    p.rect(0, 0, 150, 210, pap); p.rect(0, 0, 150, 30, grn); p.text(75, 15.5, "公衆電話のつかいかた", 12.5, (176, 178, 166))
    for i, (a, b) in enumerate((("受話器をとります", "ツーという音をたしかめます"), ("カードか硬貨を入れます", "10円・100円硬貨が使えます"), ("ダイヤルします", "市外局番からおかけください"), ("受話器をもどします", "カードのお忘れにご注意"))):
        y = 40 + 34 * i
        p.oval(7, y + 2, 29, y + 24, grn); p.text(18, y + 12.4, str(i + 1), 15, (176, 178, 166)); p.text(36, y + 7, a, 9.6, ink, anchor="lm"); p.text(36, y + 20.5, b, 7.4, ink, bold=False, anchor="lm")
        p.line([(7, y + 30), (143, y + 30)], (120, 120, 110), .5)
    p.text(75, 189, "落書き・はり紙はおやめください", 8.2, (128, 28, 24)); p.text(75, 201, "おつりは出ません", 7.2, ink, bold=False)
    # paper that has hung in the sun: paler at the top, a yellow strip of tape on two corners
    for x in (0, 128):
        p.poly([(x + 2, -4), (x + 20, -4), (x + 20, 9), (x + 2, 8)], (150, 138, 96))


def plates(img):
    p = Pen(img, "place", 200, 60)
    p.rect(0, 0, 200, 60, (152, 154, 146)); p.rect(2, 2, 198, 58, None, line=(28, 76, 52), lw=1.6); p.text(8, 16, "この電話の場所", 11, (28, 76, 52), anchor="lm")
    p.text(100, 39, PLACE + "  第 4 号", 18, (26, 30, 30))
    p = Pen(img, "nobill", 90, 60)
    p.rect(0, 0, 90, 60, (150, 146, 128)); p.rect(3, 3, 87, 57, None, line=(140, 30, 24), lw=2.4); p.text(45, 22, "はり紙", 20, (140, 30, 24)); p.text(45, 43, "禁止", 20, (140, 30, 24))
    p = Pen(img, "sticker", 90, 64)
    p.rect(0, 0, 90, 64, (150, 26, 22), r=4); p.text(45, 14, "緊急", 15, (196, 188, 172)); p.text(45, 41, "110 119", 20, (196, 188, 172))


def books(img, r):
    for cell, c, a, b in (("spine0", (150, 124, 44), "電話帳", "あ－そ"), ("spine1", (52, 92, 116), "電話帳", "た－ん")):
        p = Pen(img, cell, 210, 46)
        p.rect(0, 0, 210, 46, c); p.rect(0, 0, 210, 4, tuple(int(v * .7) for v in c)); p.rect(0, 41, 210, 46, tuple(int(v * .6) for v in c)); p.text(68, 23, a, 25, (22, 24, 24)); p.text(158, 23, b, 20, (22, 24, 24))
        for _ in range(9):                                                                                   # creases of a spine that was opened too often
            x = r.uniform(4, 206); p.line([(x, 4), (x + r.uniform(-3, 3), 24), (x + r.uniform(-2, 2), 41)], tuple(int(v * r.uniform(.62, 1.2)) for v in c), .7)
    p = Pen(img, "spine2", 210, 16)
    p.rect(0, 0, 210, 16, (142, 140, 126)); p.text(60, 8, "町の案内", 9.5, (40, 60, 90))
    x0, y0, x1, y1 = (v * K for v in CELLS["pages"])
    y, x = np.mgrid[0:y1 - y0, 0:x1 - x0]
    v = 118 + 22 * np.sin(y * 1.9 + np.sin(x * .013) * 2.2) + 16 * np.repeat(r.random((y1 - y0, 1)), x1 - x0, 1) - 26 * np.exp(-((x - 300) / 60.) ** 2)
    img.paste(Image.fromarray(np.clip(np.stack([v, v * .97, v * .86], -1), 0, 255).astype(np.uint8)), (x0, y0))
    p = Pen(img, "cover", 210, 175)
    p.rect(0, 0, 210, 175, (152, 126, 46)); p.rect(12, 14, 198, 62, (30, 34, 32)); p.text(105, 38, "電 話 帳", 30, (168, 148, 80)); p.text(105, 86, "あ － そ", 24, (30, 34, 32))
    p.line([(196, 172), (208, 158)], (100, 84, 34), 1.5)
    for _ in range(5):
        a = r.uniform(20, 180, 2) * (1, .8); p.line([tuple(a), tuple(a + r.uniform(-30, 30, 2))], (134, 112, 44), .8)


def insect(d, x, y, s, a, c):
    """A dead midge or moth on the lamp cover: a body and two wings, `s` pixels."""
    ca, sa = np.cos(a), np.sin(a)
    at = lambda u, v: (x + (u * ca - v * sa) * s, y + (u * sa + v * ca) * s)  # noqa: E731
    d.line([at(-.5, 0), at(.5, 0)], fill=c, width=max(2, int(s * .26)))
    for sg in (-1, 1):
        d.polygon([at(.15, 0), at(-.55, sg * .62), at(-.75, sg * .2)], fill=tuple(min(255, int(v * 1.7 + 24)) for v in c))


def dirt(img, em, r):
    """Floor, kick panels, lamp cover: grey surfaces with years of dust in the corners."""
    n = 256 * K
    y, x = np.mgrid[0:n, 0:n] / n
    f = T.fbm("phonefloor", (70, 22, 7), (1, .6, .4))[:n, :n]
    edge = np.minimum(np.minimum(x, 1 - x), np.minimum(y, 1 - y))
    v = 66 + 9 * f - 34 * np.exp(-edge / .055) - 16 * np.exp(-(((x - .55) / .22) ** 2 + ((y - .42) / .2) ** 2)) * (f > -.2)
    fl = np.stack([v, v * .97, v * .90], -1)
    im = Image.fromarray(np.clip(fl, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    for k in range(5):                                                                                        # joints of the plates
        q = int(k * n / 4); d.line([(q, 0), (q, n)], fill=(34, 33, 30), width=3); d.line([(0, q), (n, q)], fill=(34, 33, 30), width=3)
    for _ in range(34):                                                                                       # dry leaves and insects along the edges
        t, u = r.random(), abs(r.normal(0, .045)) + .02; sx, sy = [(t, u), (t, 1 - u), (u, t), (1 - u, t)][int(r.integers(4))]
        insect(d, sx * n, sy * n, r.uniform(4, 11), r.uniform(0, 6.3), [(52, 38, 22), (26, 24, 20), (66, 52, 30)][int(r.integers(3))])
    d.ellipse((.62 * n, .30 * n, .655 * n, .335 * n), fill=(96, 92, 84)); d.line([(.3 * n, .7 * n), (.335 * n, .715 * n)], fill=(120, 112, 92), width=9)
    img.paste(im, (CELLS["floor"][0] * K, CELLS["floor"][1] * K))
    h = 96 * K
    f = T.fbm("phonekick", (60, 16, 5), (1, .5, .4))[:h, :n]
    y, x = np.mgrid[0:h, 0:n] / float(h)
    v = 86 + 7 * f - 46 * np.clip(y - .35, 0, 1) ** 1.3 - 10 * (T.pnoise("phonescuff", 6)[:h, :n] > 1.35) * (y > .3)
    kick = Image.fromarray(np.clip(np.stack([v, v * 1.02, v * .98], -1), 0, 255).astype(np.uint8)); d = ImageDraw.Draw(kick)
    for _ in range(13):                                                                                       # what shoes leave
        a, b, c = r.uniform(0, n), r.uniform(.45, .95) * h, r.uniform(20, 70); d.line([(a, b), (a + c, b + r.uniform(-9, 9))], fill=(36, 36, 35), width=int(r.integers(2, 6)))
    img.paste(kick, (CELLS["kick"][0] * K, CELLS["kick"][1] * K))
    # lamp cover: a pale prism plate, darker at its ends, grey dust and insects lying in it
    h = 128 * K
    y, x = np.mgrid[0:h, 0:n]; u, w = x / n - .5, y / h - .5
    g = (0.62 + 0.38 * np.exp(-(w / .24) ** 2)) * (1 - .35 * smooth(np.abs(u), .36, .5)) - .05 * ((x // 7 + y // 7) % 2)
    g -= .22 * np.exp(-(((u - .33) / .10) ** 2 + ((w - .20) / .16) ** 2)) + .16 * np.exp(-(((u + .36) / .09) ** 2 + ((w + .3) / .2) ** 2))
    lamp = Image.fromarray(np.clip(np.stack([g * 238, g * 246, g * 236], -1), 0, 255).astype(np.uint8)); d = ImageDraw.Draw(lamp)
    for _ in range(70):
        cx, cy = (.33, .2) if r.random() < .6 else (-.3, .1)
        insect(d, (np.clip(cx + r.normal(0, .10), -.46, .46) + .5) * n, (np.clip(cy + r.normal(0, .14), -.42, .44) + .5) * h, r.uniform(3, 10), r.uniform(0, 6.3), (34, 29, 22))
    q = (CELLS["lamp"][0] * K, CELLS["lamp"][1] * K); img.paste(lamp.point(lambda v: int(v * .8)), q); em.paste(lamp, q)


def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# What stands inside is lit by the lamp under the roof, which the light probe of the box knows only as a grey mean: at night the telephone stood in the dark
# below a white ceiling. Share of its own colour that a thing sends out at the top and at the bottom of its cell.
GLOW = {"face": (.42, .26), "card": (.40, .32), "place": (.40, .40), "sticker": (.30, .30), "floor": (.20, .20), "kick": (.14, .08), "spine0": (.26, .22), "spine1": (.24, .20), "spine2": (.24, .24), "pages": (.24, .20), "cover": (.30, .30)}
GLOW_PAINT = {"black": .10, "hand": .30, "coin": .30}         # the other paints .36


def glow(img, em):
    a, e = np.asarray(img).astype(np.float32), np.asarray(em).astype(np.float32).copy()
    for n, (t, b) in GLOW.items():
        x0, y0, x1, y1 = (v * K for v in CELLS[n]); e[y0:y1, x0:x1] += a[y0:y1, x0:x1] * np.linspace(t, b, y1 - y0, dtype=np.float32)[:, None, None]
    for i, n in enumerate(PAINTS):
        x = (PX + i * (PS + 8)) * K; q = np.s_[(PY - 4) * K:(PY + PS + 4) * K, x - 4 * K:x + (PS + 4) * K]; e[q] += a[q] * GLOW_PAINT.get(n, .36)
    return Image.fromarray(np.clip(e, 0, 255).astype(np.uint8))


def paint():
    """-> (colour, emission), both 1024 px."""
    r = np.random.default_rng(440)
    img, em = Image.new("RGB", (N * K, N * K), PAINTS["board"]), Image.new("RGB", (N * K, N * K), (0, 0, 0))
    p = Pen(img, "header", 800, 130)                                                                          # 公衆電話 on light grey-green, one band for all four sides
    p.rect(0, 0, 800, 130, (120, 135, 128)); p.rect(7, 7, 793, 123, (215, 222, 218)); handset(p, 132, 65, 76, (40, 105, 75))
    for i, ch in enumerate("公衆電話"):
        p.text(262 + 126 * i, 64, ch, 92, (40, 105, 75))
    face(img, em); how_to(img); plates(img); books(img, r); dirt(img, em, r)
    for i, c in enumerate(PAINTS.values()):
        x = (PX + i * (PS + 8)) * K; ImageDraw.Draw(img).rectangle((x - 4 * K, (PY - 4) * K, x + (PS + 4) * K, (PY + PS + 4) * K), fill=c)
    b = tuple(v * K for v in CELLS["header"]); em.paste(img.crop(b).point(lambda v: int(v * .75)), b[:2])
    # wear on everything that is handled: dust from above, scratches down to the primer; not on the lamp and the paints
    a = np.asarray(img).astype(np.float32); n = T.fbm("phonewear", (60, 14, 4), (1, .6, .5)); n = np.asarray(Image.fromarray(n.astype(np.float32)).resize((N * K, N * K), Image.BILINEAR))
    m = np.zeros((N * K, N * K), np.float32); m[CELLS["face"][1] * K:900 * K, :690 * K] = 1
    a *= (1 - .055 * np.clip(n, -1.5, 2.5) * m)[..., None]
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = (v * K for v in CELLS["face"])
    for _ in range(26):
        x, y, l, t = r.uniform(x0 + 8, x1 - 60), r.uniform(y0 + 90, y1 - 12), r.uniform(8, 46), r.uniform(-.5, .5)
        d.line([(x, y), (x + l * np.cos(t), y + l * np.sin(t))], fill=(74, 134, 98) if r.random() < .6 else (12, 62, 36), width=int(r.integers(1, 3)))
    return tuple(i.resize((N, N), Image.LANCZOS) for i in (img, glow(img, em)))


def stands_at():
    """The named place next to the box: (name, metres from the box to where the way to it ends)."""
    a = os.path.join(T.REPO, "Assets")
    x, _, z = next(p["pos"] for p in json.load(open(os.path.join(a, "Iwatsuki/Layout/iwatsuki_layout.json"), encoding="utf-8"))["props"] if p["kit"] == "Prop_PhoneBooth")
    return min(((p["name_ja"], np.hypot(p["routeX"] - x, p["routeZ"] - z)) for p in json.load(open(os.path.join(a, "Game/Content/places.json"), encoding="utf-8"))["places"] if p["name_ja"]), key=lambda t: t[1])


def main(preview=None):
    name, far = stands_at()
    if PLACE.rstrip("前") not in name or far > 40:
        sys.exit("phone_box: the plate says %s, the box stands %.0f m from %s" % (PLACE, far, name))
    img, em = paint()
    T.save("Fill_PhoneHeader", img); T.save("Fill_PhoneHeader", em, "Emission")
    if preview:
        s = Image.new("RGB", (2 * N, N)); s.paste(img, (0, 0)); s.paste(em, (N, 0)); s.save(preview)


if __name__ == "__main__":
    main(*sys.argv[1:2])
