"""shopboards.py - the name boards, blades, awnings and plates of the shops, each drawn for its own shop at the true proportions of the board (owner: buildings, shops;
used by blender/bldg/shopkit.py and shops.py). research/F5_F10_shops_cafe.md section 2.3: the name takes 50 to 64 % of the height of a board and about half of its width,
a second line says the trade, 30 to 45 % stays empty, no telephone numbers, no brands. Names only from Tools/world/layout/NAMES.md.

Two atlases: Bldg_ShopLit (boxes with tubes: colour + emission) and Bldg_ShopBoards (painted boards, blades, awnings, plates: colour only). The index
Bldg_ShopBoards_index.json gives uv and size in metres of every board, the generator takes both from there."""
import json
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .common import JP, SANS_B, SERIF_B, TEX, log, save, to_img

FONTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fonts")
FACE = {"goth": SANS_B, "min": SERIF_B, "maru": "MPLUSRounded1c-ExtraBold.ttf", "dela": "DelaGothicOne-Regular.ttf", "rock": "RocknRollOne-Regular.ttf", "brush": "YujiBoku-Regular.ttf",
        "antique": "ZenAntique-Regular.ttf", "deco": "KaiseiDecol-Bold.ttf", "hand": "YuseiMagic-Regular.ttf", "script": "Pacifico-Regular.ttf"}
SS = 2                      # drawn at twice the size of the atlas
TURN = set("ー－-—―〜～…‥・")     # turned 90 degrees in vertical writing (the dot only moves to the middle)


def _face(name, size):
    p = FACE[name]
    return ImageFont.truetype(p if os.path.isabs(p) else os.path.join(FONTS, p), max(6, int(size)), index=JP if p.endswith(".ttc") else 0)


def _noise(h, w, cell, seed, octaves=4):
    """Smooth noise 0..1, cells of `cell` pixels."""
    r = np.random.default_rng(seed); out = np.zeros((h, w)); amp, tot = 1.0, 0.0
    for o in range(octaves):
        c = max(1.0, cell / 2 ** o); g = r.random((int(h / c) + 3, int(w / c) + 3)).astype(np.float32)
        im = Image.fromarray(g).resize((int(g.shape[1] * c), int(g.shape[0] * c)), Image.BICUBIC); out += amp * np.asarray(im)[:h, :w]; tot += amp; amp *= 0.5
    return np.clip(out / tot, 0, 1)


class Board:
    """One board of w x h metres, drawn in metres from its upper left corner."""

    def __init__(self, key, w, h, bg, ppm=200, lit=False, seed=1):
        self.key, self.w, self.h, self.lit, self.seed = key, w, h, lit, seed
        self.out = (int(round(w * ppm)), int(round(h * ppm))); self.k = ppm * SS
        self.im = Image.new("RGB", (self.out[0] * SS, self.out[1] * SS), bg); self.d = ImageDraw.Draw(self.im); self.bg = bg
        self.lines = []
        self.tubes = dict(rows=1 if h < 0.75 else 2, dead=(), upright=False, level=1.0)

    # ------------------------------------------------------------------ drawing
    def px(self, *q):
        return [v * self.k for v in q]

    def rect(self, x0, y0, x1, y1, c):
        self.d.rectangle(self.px(x0, y0, x1, y1), fill=c); return self

    def frame(self, m, t, c):
        self.d.rectangle(self.px(m, m, self.w - m, self.h - m), outline=c, width=max(1, int(t * self.k))); return self

    def disc(self, x, y, r, c, ring=None, t=0.02):
        self.d.ellipse(self.px(x - r, y - r, x + r, y + r), fill=c, outline=ring, width=max(1, int(t * self.k))); return self

    def poly(self, pts, c):
        self.d.polygon([v * self.k for p in pts for v in p], fill=c); return self

    def line(self, pts, c, t):
        self.d.line([v * self.k for p in pts for v in p], fill=c, width=max(1, int(t * self.k)), joint="curve"); return self

    def _mask(self, s, size, font, sx, track):
        f = _face(font, size * self.k); xs, x = [], 0.0
        for ch in s:
            xs.append(x); x += f.getlength(ch) + track * size * self.k
        w = int(x - track * size * self.k) + 4; h = int(size * self.k * 1.5)
        m = Image.new("L", (max(w, 4), h), 0); d = ImageDraw.Draw(m)
        for ch, x in zip(s, xs):
            d.text((x + 2, h / 2), ch, font=f, fill=255, anchor="lm")
        b = m.getbbox() or (0, 0, 4, 4)
        m = m.crop((0, b[1], w, b[3]))
        return m.resize((max(2, int(m.width * sx)), m.height), Image.LANCZOS) if sx != 1 else m

    def _peel(self, m, amount, seed):
        """Vinyl letters that flake off: whole flakes, more of them at the edges."""
        a = np.asarray(m, np.float32) / 255; n = _noise(*a.shape, 0.10 * self.k, seed, 3) * 0.75 + _noise(*a.shape, 0.02 * self.k, seed + 1, 2) * 0.25
        q = np.quantile(n[a > 0.5], amount) if (a > 0.5).any() else 0
        return Image.fromarray((a * np.clip((n - q) * 40 + 0.5, 0, 1) * 255).astype(np.uint8))

    def text(self, s, x, y, size, c, font="goth", sx=1.0, track=0.0, anchor="m", peel=0.0, shadow=None, ghost=None, edge=None):
        """A line of `size` metres (height of the square of a character), centre (anchor m), left end (l) or right end (r) at x, middle at y. shadow: (dx, dy, colour); ghost: the
        colour that shows where flakes are gone; edge: (width, colour) of an outline."""
        m = self._mask(s, size, font, sx, track); X = x * self.k - (m.width / 2 if anchor == "m" else (m.width if anchor == "r" else 0)); Y = y * self.k - m.height / 2; at = (int(X), int(Y))
        if shadow:
            self.im.paste(shadow[2], (at[0] + int(shadow[0] * self.k), at[1] + int(shadow[1] * self.k)), m)
        if edge:
            from PIL import ImageFilter
            p = max(1, int(edge[0] * self.k)); q = Image.new("L", (m.width + 4 * p, m.height + 4 * p), 0); q.paste(m, (2 * p, 2 * p)); q = q.filter(ImageFilter.MaxFilter(2 * p + 1))
            self.im.paste(edge[1], (at[0] - 2 * p, at[1] - 2 * p), q)
        if peel:
            if ghost:
                self.im.paste(ghost, at, m)
            m = self._peel(m, peel, self.seed * 31 + len(s))
        self.im.paste(c, at, m); self.lines.append((s, at[0] / self.k, at[1] / self.k, (at[0] + m.width) / self.k, (at[1] + m.height) / self.k)); return m.width / self.k

    def column(self, s, x, y0, y1, c, font="goth", size=None, **kw):
        """Vertical writing between y0 and y1."""
        n = len(s); step = (y1 - y0) / n; size = size or step * 0.94
        for i, ch in enumerate(s):
            y = y0 + step * (i + 0.5)
            if ch == " ":
                continue
            if ch in TURN and ch != "・":
                t = self._mask(ch, size, font, 1.0, 0.0); q = Image.new("L", (int(size * self.k * 1.2),) * 2, 0); q.paste(t, ((q.width - t.width) // 2, (q.height - t.height) // 2)); q = q.rotate(-90)
                self.im.paste(c, (int(x * self.k - q.width / 2), int(y * self.k - q.height / 2)), q)
            else:
                self.text(ch, x + (size * 0.10 if ch in "ゃゅょっャュョッ" else 0), y, size, c, font, **kw)
        return self

    # ------------------------------------------------------------------ age
    def done(self, fade=0.0, dirt=0.4, seams=0.0, rust=0.0, screws=False, cracked=(), scuff=0.0):
        """Weather, then down to the size of the atlas. fade: reds go to pink and everything loses colour; seams: distance of the joints between acrylic sheets;
        rust: from the edges and bolts of painted steel."""
        for i, (s, x0, y0, x1, y1) in enumerate(self.lines):
            assert x0 > 0.01 and x1 < self.w - 0.01, ("line runs off the board", self.key, s, round(x0, 2), round(x1, 2))
            for t, X0, Y0, X1, Y1 in self.lines[:i]:
                assert x0 >= X1 + 0.03 or X0 >= x1 + 0.03 or y0 >= Y1 or Y0 >= y1, ("lines touch", self.key, t, round(X1, 2), s, round(x0, 2))
        a = np.asarray(self.im, np.float32) / 255; h, w = a.shape[:2]; r = np.random.default_rng(self.seed); K = self.k; y = np.linspace(0, 1, h)[:, None]; m = a.mean(-1)
        if fade:
            red = np.clip((a[..., 0] - np.maximum(a[..., 1], a[..., 2])) * 2.2, 0, 1); yel = np.clip((np.minimum(a[..., 0], a[..., 1]) - a[..., 2]) * 1.6, 0, 1)
            k = fade * (0.30 + 0.62 * red + 0.25 * yel) * (0.80 + 0.45 * _noise(h, w, 0.7 * K, self.seed + 5, 3)); k = np.clip(k * (1.08 - 0.16 * y), 0, 0.92)[..., None]
            pale = 0.42 + 0.50 * a + np.array([0.09, 0.055, 0.03]) * red[..., None]; a = a * (1 - k) + np.clip(pale, 0, 1) * k
        n = _noise(h, w, 0.5 * K, self.seed + 1); fine = _noise(h, w, 0.05 * K, self.seed + 2, 3)
        col = np.asarray(Image.fromarray(r.random((1, max(4, int(w / (0.035 * K))))).astype(np.float32)).resize((w, 1), Image.BICUBIC)); run = np.clip((col - 0.60) * 3.2, 0, 1)
        lo = np.asarray(Image.fromarray(r.random((1, max(3, int(w / (0.35 * K))))).astype(np.float32)).resize((w, 1), Image.BICUBIC))
        d = dirt * (0.30 * run * (0.25 + 0.75 * np.clip(1.1 - y * (0.7 + lo), 0, 1)) + 0.22 * np.clip((y - 0.86) * 7, 0, 1) * (0.5 + n) + 0.16 * np.clip((0.07 - y) * 14, 0, 1) + 0.30 * np.clip(n - 0.52, 0, 1) + 0.10 * (fine - 0.5))
        a = a * (1 - np.clip(d, -0.05, 0.75)[..., None] * np.array([0.92, 1.0, 1.12]))
        if scuff:
            f = np.clip((fine * 0.55 + n * 0.45 - (0.66 - 0.16 * scuff)) * 22, 0, 1)[..., None] * 0.8; a = a * (1 - f) + (np.array([0.44, 0.40, 0.35]) * (0.7 + 0.6 * fine[..., None])) * f
        if seams:
            for x in np.arange(seams, self.w - 0.2, seams):
                i = int((x + r.uniform(-0.01, 0.01)) * K); t = max(1, int(0.004 * K)); a[:, i - t:i + t] *= 0.45; a[:, i + t:i + t + 2 * t] = a[:, i + t:i + t + 2 * t] * 0.88 + 0.05
        if rust:
            e = np.minimum(np.minimum(np.arange(w)[None, :], w - 1 - np.arange(w)[None, :]) / K, np.minimum(np.arange(h)[:, None], (h - 1 - np.arange(h)[:, None]) * 0.6) / K)
            bed = np.clip(1 - e / 0.10, 0, 1) * np.clip((_noise(h, w, 0.45 * K, self.seed + 7, 2) - 0.50 + 0.10 * rust) * 5, 0, 1)
            for _ in range(int(rust * self.w * 3)):
                x0, y0 = r.random() * self.w, r.random() ** 1.5 * self.h; rr = r.uniform(0.01, 0.05); X, Y = np.arange(w)[None, :] / K - x0, np.arange(h)[:, None] / K - y0
                bed = np.maximum(bed, np.clip(1.25 - np.sqrt(X * X + Y * Y) / rr, 0, 1) * 0.9); bed = np.maximum(bed, np.clip(1 - np.abs(X) / (rr * 0.45), 0, 1) * np.clip(1 - Y / (rr * 9), 0, 1) * (Y > 0) * 0.62)
            s = np.clip((bed * 1.15 + (fine - 0.5) * 0.9 + (n - 0.5) * 0.5 - (0.98 - 0.42 * rust)) * 6, 0, 1)[..., None]
            tone = np.array([0.37, 0.22, 0.13]) * (0.55 + 0.9 * _noise(h, w, 0.03 * K, self.seed + 9, 3)[..., None]); a = a * (1 - s * 0.88) + tone * s * 0.88
        if screws:
            im = to_img(a); q = ImageDraw.Draw(im); nx = max(2, int(self.w / 0.9) + 1)
            for i in range(nx):
                for yy in (0.035, self.h - 0.035):
                    x = 0.05 + (self.w - 0.1) * i / (nx - 1); q.ellipse(self.px(x - 0.012, yy - 0.012, x + 0.012, yy + 0.012), fill=(118, 112, 104)); q.line(self.px(x, yy + 0.012, x, min(self.h, yy + 0.10)), fill=(120, 96, 78), width=max(1, int(0.004 * K)))
            a = np.asarray(im, np.float32) / 255
        self.hole = np.zeros((h, w), bool)
        if cracked:                                                                 # a corner of the acrylic sheet is broken out: the dark box shows
            im = to_img(a); q = ImageDraw.Draw(im); mk = Image.new("L", im.size, 0); mq = ImageDraw.Draw(mk)
            for x, yy, rr in cracked:
                pts = [((x + math.cos(t) * rr * r.uniform(0.55, 1.1)) * K, (yy + math.sin(t) * rr * r.uniform(0.5, 1.0)) * K) for t in np.linspace(0, 2 * math.pi, 9)[:-1]]
                q.polygon(pts, fill=(34, 32, 30)); mq.polygon(pts, fill=255)
                for _ in range(3):
                    t = r.uniform(0, 6.28); q.line([x * K, yy * K, (x + math.cos(t) * rr * 2.6) * K, (yy + math.sin(t) * rr * 2.2) * K], fill=(96, 92, 86), width=max(1, int(0.003 * K)))
            a = np.asarray(im, np.float32) / 255; self.hole = np.asarray(mk) > 0
        self.pix = np.asarray(to_img(np.clip(a, 0, 1)).resize(self.out, Image.LANCZOS)); self.glow = self._light(a) if self.lit else None
        return self

    def _light(self, a):
        """Emission of a sign box: its drawing with the light of the tubes behind it: 1.2 m tubes in one or two rows, a dark gap between their ends, a tube that is dead."""
        h, w = a.shape[:2]; t = self.tubes; X, Y = (np.arange(w) + 0.5) / self.k, (np.arange(h) + 0.5) / self.k
        L, B = (self.h, self.w) if t["upright"] else (self.w, self.h); U, V_ = (Y, X) if t["upright"] else (X, Y)
        n = max(1, int(round(L / 1.24))); p = np.zeros((len(V_), len(U)))
        for row in range(t["rows"]):
            v = np.exp(-((V_ - B * (row + 0.5) / t["rows"]) / (0.20 * B / t["rows"] + 0.055)) ** 2)
            for i in range(n):
                if (row, i) in t["dead"]:
                    continue
                c, half = L * (i + 0.5) / n, L / n / 2 - 0.05
                p += v[:, None] * (1 / (1 + np.exp((np.abs(U - c) - half) / 0.035)))[None, :]
        p = 0.17 + 0.42 * np.clip(p, 0, 1.25); p *= (0.82 + 0.18 * np.clip(np.minimum(V_, B - V_) / 0.05, 0, 1))[:, None]
        if t["upright"]:
            p = p.T
        e = np.clip(a, 0, 1) ** 1.12 * (p * t["level"])[..., None]; e[self.hole] = 0.55 if len(t["dead"]) == 0 else 0.1
        return np.asarray(to_img(e).resize(self.out, Image.LANCZOS))


WHITE, CREAM, IVORY = (238, 234, 222), (232, 220, 190), (226, 214, 184)
RED, WINE, GREEN, BLUE, NAVY, BLACK, GOLD, YELLOW, TEAL = (186, 36, 40), (110, 28, 40), (22, 98, 66), (28, 70, 150), (24, 38, 84), (26, 24, 24), (206, 168, 84), (238, 192, 46), (30, 120, 122)


# =============================================================================================== boxes with tubes (evening; the snack bar and the store also at night)
def _lit():
    out = []

    b = Board("yugiri_v", 0.80, 2.30, (240, 234, 226), 210, True, 11)            # snack bar, about 1984: wine cap, brush letters, a glass
    b.rect(0, 0, 0.80, 0.46, (92, 22, 46)); b.text("スナック", 0.40, 0.23, 0.185, (244, 226, 214), "maru", sx=0.92)
    b.column("夕霧", 0.40, 0.58, 1.72, (112, 26, 66), "brush", 0.56)
    b.line([(0.30, 1.86), (0.50, 1.86), (0.40, 1.98), (0.30, 1.86)], (112, 26, 66), 0.014); b.line([(0.40, 1.98), (0.40, 2.12)], (112, 26, 66), 0.014); b.line([(0.33, 2.125), (0.47, 2.125)], (112, 26, 66), 0.014); b.disc(0.455, 1.835, 0.028, (196, 60, 70))
    b.rect(0, 2.22, 0.80, 2.30, (92, 22, 46)); b.tubes.update(upright=True, rows=1); out.append(b.done(fade=0.25, dirt=0.4))

    b = Board("hibari_roof", 8.0, 1.15, (188, 32, 38), 150, True, 12)            # chemist: letters of 0.66 m on a red box, the bird of its name (own drawing)
    b.rect(0, 1.02, 8.0, 1.15, WHITE); b.disc(0.80, 0.52, 0.37, WHITE)
    b.poly([(0.50, 0.55), (0.66, 0.42), (0.82, 0.40), (0.95, 0.26), (1.06, 0.33), (0.99, 0.44), (0.98, 0.58), (0.86, 0.71), (0.70, 0.72), (0.56, 0.80), (0.62, 0.66)], (188, 32, 38)); b.poly([(0.64, 0.56), (0.80, 0.50), (0.86, 0.58), (0.74, 0.66)], WHITE); b.disc(0.985, 0.345, 0.014, WHITE)
    b.text("ひばり堂薬局", 3.42, 0.51, 0.62, WHITE, "maru", sx=0.98, track=0.03); b.text("処方せん・漢方", 7.70, 0.36, 0.20, WHITE, "goth", anchor="r"); b.text("介護用品", 7.70, 0.68, 0.20, WHITE, "goth", anchor="r")
    b.tubes.update(dead=((1, 4),)); out.append(b.done(fade=0.22, dirt=0.5, seams=1.62))

    b = Board("hibari_band", 5.6, 0.46, (236, 238, 232), 180, True, 13)
    b.rect(0, 0.37, 5.6, 0.41, (52, 150, 104)); b.rect(0, 0, 1.55, 0.46, (24, 124, 84)); b.text("処方せん受付", 0.775, 0.22, 0.205, (244, 246, 240), "goth", sx=0.98)
    b.text("くすり　化粧品　赤ちゃん用品", 3.5, 0.185, 0.19, (34, 96, 72), "maru"); out.append(b.done(fade=0.15, dirt=0.45, seams=1.86))

    b = Board("obaido", 4.7, 0.86, (232, 186, 52), 190, True, 14)                 # sweets, about 1988: brush name, small trade line, plum blossom
    for x, y, r in ((0.52, 0.42, 0.25),):
        for i in range(5):
            t = -math.pi / 2 + i * 2 * math.pi / 5; b.disc(x + math.cos(t) * r * 0.56, y + math.sin(t) * r * 0.56, r * 0.44, (170, 34, 48))
        b.disc(x, y, r * 0.26, (238, 208, 110))
    b.text("菓子処", 1.17, 0.46, 0.20, (52, 32, 20), "antique"); b.text("黄梅堂", 2.50, 0.42, 0.56, (40, 26, 18), "brush", track=0.06); b.text("赤飯・上生菓子", 4.50, 0.62, 0.135, (70, 42, 24), "min", anchor="r")
    b.rect(0, 0.80, 4.7, 0.83, (120, 70, 30)); out.append(b.done(fade=0.30, dirt=0.5, seams=1.57))

    b = Board("tsukishiro", 6.9, 0.80, (24, 128, 82), 170, True, 15)              # estate agent, 1992: green, white gothic, a moon
    b.rect(0, 0.70, 6.9, 0.80, (236, 236, 226)); b.disc(0.56, 0.35, 0.225, (244, 232, 164)); b.disc(0.655, 0.30, 0.19, (24, 128, 82))
    b.text("つきしろ不動産", 2.70, 0.35, 0.43, (246, 246, 240), "goth", sx=1.0, track=0.02); b.text("アパート・貸家", 6.62, 0.24, 0.165, (246, 246, 240), "goth", anchor="r"); b.text("駐車場・土地", 6.62, 0.48, 0.165, (246, 246, 240), "goth", anchor="r")
    b.tubes.update(dead=((0, 3),)); out.append(b.done(fade=0.15, dirt=0.4, seams=1.73))

    b = Board("arai", 4.9, 0.74, (178, 44, 44), 180, True, 16)                    # tatami, 1974: red gone pink, white painted gothic
    b.text("荒井畳店", 2.05, 0.37, 0.46, (240, 232, 216), "goth", sx=1.10, track=0.06); b.text("畳 ふすま", 4.62, 0.25, 0.165, (240, 232, 216), "goth", anchor="r"); b.text("障子 網戸", 4.62, 0.49, 0.165, (240, 232, 216), "goth", anchor="r")
    b.tubes.update(rows=1, dead=((0, 0),)); out.append(b.done(fade=0.62, dirt=0.6, seams=1.64, cracked=((4.82, 0.70, 0.10),)))

    b = Board("kaneko_v", 0.60, 2.70, (242, 238, 228), 200, True, 17)              # noodles, about 2005: black brush on white
    b.rect(0, 0, 0.60, 0.10, BLACK); b.rect(0, 2.60, 0.60, 2.70, BLACK); b.text("麺処", 0.30, 0.36, 0.215, (160, 30, 28), "antique"); b.column("かねこ", 0.30, 0.62, 2.42, (26, 24, 24), "brush", 0.50); b.tubes.update(upright=True, rows=1); out.append(b.done(dirt=0.35))

    b = Board("ramen", 3.7, 0.50, (30, 26, 24), 180, True, 18)
    b.text("中華そば", 1.02, 0.25, 0.30, (240, 226, 196), "brush"); b.text("つけめん", 2.20, 0.25, 0.23, (240, 226, 196), "brush"); b.text("餃子", 3.12, 0.25, 0.26, (222, 70, 44), "brush"); b.tubes.update(level=0.85); out.append(b.done(dirt=0.4))

    b = Board("store_name", 4.6, 0.82, (242, 240, 234), 170, True, 19)             # convenience store: letters of its own, a lamp
    b.text("ともしびマート", 2.45, 0.41, 0.56, (92, 40, 130), "rock", sx=0.98); b.disc(0.34, 0.42, 0.20, (244, 190, 44)); b.poly([(0.34, 0.20), (0.44, 0.40), (0.40, 0.55), (0.28, 0.55), (0.24, 0.40)], (252, 240, 190)); b.rect(0.27, 0.57, 0.41, 0.61, (92, 40, 130)); out.append(b.done(dirt=0.12))

    b = Board("store_mark", 1.5, 1.05, (92, 40, 130), 170, True, 20)
    b.disc(0.75, 0.52, 0.41, (246, 194, 48)); b.poly([(0.75, 0.20), (0.92, 0.47), (0.87, 0.68), (0.63, 0.68), (0.58, 0.47)], (253, 244, 208)); b.rect(0.63, 0.72, 0.87, 0.765, (92, 40, 130)); b.rect(0.68, 0.79, 0.82, 0.82, (92, 40, 130)); out.append(b.done(dirt=0.08))

    b = Board("store_plain", 1.24, 1.05, (242, 240, 234), 150, True, 21)           # one sheet of the fascia: white, yellow over purple
    b.rect(0, 0.72, 1.24, 0.80, (246, 194, 48)); b.rect(0, 0.80, 1.24, 0.98, (92, 40, 130)); out.append(b.done(dirt=0.18))

    b = Board("barber", 0.60, 0.84, WHITE, 256, True, 22)                          # wrap of a barber's pole: 0.60 round, 0.84 high (blue, white, red)
    for i in range(-3, 6):
        for k, c in enumerate(((190, 34, 38), WHITE, (30, 72, 160), WHITE)):
            y = i * 0.30 + k * 0.075; b.poly([(0, y + 0.30), (0.60, y), (0.60, y + 0.075), (0, y + 0.375)], c)
    b.tubes.update(upright=True, rows=1); out.append(b.done(dirt=0.10, fade=0.1))
    return out


# =============================================================================================== painted boards, blades, plates
def _wood(b, base, seed, grain=0.10):
    h, w = b.im.height, b.im.width; r = np.random.default_rng(seed); K = b.k; X, Y = np.arange(w)[None, :] / K, np.arange(h)[:, None] / K
    n = _noise(h, w, 0.9 * K, seed, 2); y0 = b.h * r.uniform(0.3, 0.7); u = (np.abs(Y - y0) * 9 + (n - 0.5) * 5.0 + 0.35 * np.sin(X * 1.7 + r.random() * 6)) * 2 * math.pi      # year rings, cut lengthwise
    ring = 0.5 + 0.5 * np.sin(u + 0.6 * np.sin(u)); fib = np.asarray(Image.fromarray(r.random((h // 2 + 1, max(8, w // 90))).astype(np.float32)).resize((w, h), Image.BICUBIC))
    a = np.array(base, float)[None, None] / 255 * (1 + (ring - 0.5) * grain * 2.4 + (fib - 0.5) * grain * 1.5 + (n - 0.5) * grain * 2.0)[..., None]
    b.im = to_img(np.clip(a, 0, 1)); b.d = ImageDraw.Draw(b.im); return b


def _boards():
    out = []

    b = Board("gone_a", 3.8, 0.62, (196, 186, 160), 130, seed=31)                  # letters taken off years ago: only their clean shadow
    b.text("洋品店", 1.65, 0.31, 0.40, (216, 208, 188), "goth", track=0.4); out.append(b.done(fade=0.3, dirt=1.0, rust=0.75, screws=True))
    b = Board("gone_b", 4.4, 0.72, (92, 118, 128), 120, seed=32)
    b.text("商会", 2.9, 0.36, 0.42, (112, 138, 146), "goth", track=0.3); out.append(b.done(fade=0.55, dirt=1.0, rust=0.95, seams=1.45))

    b = Board("nobe", 8.8, 0.92, (190, 38, 36), 135, seed=33)                       # motorcycles, 1979: steel sheet, painted letters
    b.rect(0, 0.80, 8.8, 0.92, WHITE); b.text("野辺モータース", 3.05, 0.40, 0.54, WHITE, "goth", sx=1.06, track=0.02); b.text("オートバイ・自転車", 8.45, 0.26, 0.20, WHITE, "goth", anchor="r"); b.text("修理と車検", 8.45, 0.55, 0.20, WHITE, "goth", anchor="r")
    out.append(b.done(fade=0.55, dirt=0.8, seams=1.47, rust=0.35))

    b = Board("marusan", 5.6, 0.84, (234, 230, 216), 150, seed=34)                   # rice, 1976: white, blue painted, the sign of the house
    b.disc(0.62, 0.42, 0.27, (234, 230, 216), (30, 66, 140), 0.042); b.text("三", 0.62, 0.42, 0.33, (30, 66, 140), "goth"); b.text("米穀", 1.42, 0.45, 0.25, (180, 48, 44), "goth"); b.text("丸三", 2.55, 0.42, 0.53, (30, 66, 140), "goth", sx=1.18, track=0.12)
    b.text("精米・灯油・雑穀", 5.36, 0.58, 0.17, (30, 66, 140), "goth", anchor="r"); b.rect(0, 0.77, 5.6, 0.81, (30, 66, 140)); out.append(b.done(fade=0.40, dirt=0.9, screws=True, rust=0.45))

    b = Board("kobato", 4.2, 0.76, (44, 92, 156), 160, seed=35)                      # wool and buttons, 1983: round letters, two peeled
    b.text("手芸の", 0.92, 0.42, 0.27, (240, 236, 224), "maru", peel=0.14, ghost=(66, 110, 168)); b.text("小鳩", 2.02, 0.38, 0.47, (240, 236, 224), "maru", track=0.10, peel=0.10, ghost=(66, 110, 168))
    b.poly([(3.42, 0.42), (3.52, 0.27), (3.62, 0.25), (3.70, 0.31), (3.66, 0.38), (3.86, 0.44), (3.70, 0.55), (3.50, 0.54)], (240, 236, 224)); b.poly([(3.55, 0.40), (3.72, 0.44), (3.62, 0.50)], (44, 92, 156)); out.append(b.done(fade=0.45, dirt=0.8))

    b = Board("kureda_v", 0.52, 2.50, (28, 104, 74), 160, seed=36)                    # seals, 1970: serif letters on green enamel
    b.column("久禮田印房", 0.26, 0.10, 2.40, (236, 230, 210), "min", 0.40); b.frame(0.025, 0.010, (236, 230, 210)); out.append(b.done(fade=0.45, dirt=0.7, rust=0.7))
    b = Board("kureda", 3.4, 0.52, (222, 212, 184), 150, seed=37)
    b.text("印章", 0.62, 0.26, 0.33, (40, 34, 30), "min", track=0.15); b.text("ゴム印・名刺", 2.05, 0.27, 0.185, (40, 34, 30), "goth"); b.rect(3.12, 0.12, 3.30, 0.40, (178, 40, 36)); b.text("印", 3.21, 0.26, 0.15, (240, 230, 210), "min"); out.append(b.done(fade=0.45, dirt=1.0, rust=0.55, screws=True))

    b = Board("matsukaze", 1.10, 1.10, (62, 40, 28), 190, seed=38)                    # coffee, 1977: round wooden plaque (its corners are cut by the mesh)
    _wood(b, (92, 60, 40), 138, 0.12); b.disc(0.55, 0.55, 0.50, None, (206, 176, 120), 0.018); b.text("喫茶", 0.55, 0.26, 0.145, (226, 204, 156), "deco", track=0.2); b.text("松風", 0.55, 0.57, 0.36, (232, 212, 168), "deco"); b.text("coffee", 0.55, 0.85, 0.115, (226, 204, 156), "script"); out.append(b.done(dirt=0.6))

    b = Board("miura", 7.2, 0.90, (234, 230, 218), 140, seed=39)                      # electrical goods, 1981: red name, two stripes, one letter group gone pale
    b.rect(0, 0, 7.2, 0.13, (196, 38, 38)); b.rect(0, 0.15, 7.2, 0.20, (32, 74, 152)); b.text("電器の", 1.05, 0.58, 0.30, (32, 74, 152), "goth", sx=1.05); b.text("三浦", 2.45, 0.54, 0.53, (196, 38, 38), "goth", sx=1.25, track=0.08)
    b.text("家電・エアコン・アンテナ工事", 6.92, 0.44, 0.185, (60, 58, 56), "goth", anchor="r"); b.text("電球一個から配達します", 6.92, 0.70, 0.155, (32, 74, 152), "goth", anchor="r"); out.append(b.done(fade=0.60, dirt=0.75, seams=1.8, cracked=((5.36, 0.86, 0.09),)))

    b = Board("yukishita", 5.4, 0.80, (236, 232, 222), 150, seed=40)                  # butcher, 1978: red gothic on white, cow and pig heads
    b.text("雪下精肉店", 2.35, 0.40, 0.47, (184, 34, 38), "goth", sx=1.10, track=0.03); b.text("自家製コロッケ", 5.14, 0.30, 0.17, (184, 34, 38), "maru", anchor="r"); b.text("牛・豚・とり", 5.14, 0.54, 0.17, (60, 52, 48), "maru", anchor="r"); b.rect(0, 0.735, 5.4, 0.765, (184, 34, 38)); out.append(b.done(fade=0.42, dirt=0.65, seams=1.8))

    b = Board("tabata", 5.2, 0.78, (30, 104, 66), 150, seed=41)                        # liquor, 1980
    b.text("田端酒店", 2.02, 0.39, 0.47, (238, 232, 214), "goth", sx=1.08, track=0.08); b.text("和洋酒・みそ・塩", 4.94, 0.40, 0.175, (238, 232, 214), "goth", anchor="r", peel=0.25, ghost=(48, 118, 82)); out.append(b.done(fade=0.55, dirt=0.9, seams=1.73, rust=0.3))
    b = Board("sake", 0.46, 0.46, (236, 230, 214), 170, seed=42); b.disc(0.23, 0.23, 0.205, (178, 40, 36)); b.text("酒", 0.23, 0.23, 0.27, (240, 234, 220), "brush"); out.append(b.done(fade=0.4, dirt=0.8, rust=0.8))
    b = Board("tabako", 0.30, 0.86, (28, 70, 140), 170, seed=43); b.column("たばこ", 0.15, 0.07, 0.79, (238, 234, 222), "maru", 0.215); out.append(b.done(fade=0.35, dirt=0.7, rust=0.8))
    b = Board("shio", 0.34, 0.34, (32, 74, 146), 170, seed=44); b.text("塩", 0.17, 0.17, 0.23, (238, 234, 222), "goth"); out.append(b.done(fade=0.3, dirt=0.7, rust=0.9))

    b = Board("aoyagi_v", 0.50, 2.30, (30, 62, 122), 160, seed=45)                     # mounting of scrolls, 1968
    b.column("青柳表具店", 0.25, 0.08, 2.22, (236, 230, 214), "min", 0.38, ); out.append(b.done(fade=0.50, dirt=0.7, rust=0.65))
    b = Board("aoyagi", 3.2, 0.50, (150, 116, 78), 160, seed=46)
    _wood(b, (142, 108, 72), 146, 0.16); b.text("ふすま　障子　掛軸　屏風", 1.6, 0.25, 0.215, (38, 28, 22), "brush"); out.append(b.done(dirt=0.9))

    b = Board("shigisawa", 4.9, 0.90, (238, 236, 228), 150, seed=47)                   # painter: his own colours along the foot of the board
    b.text("鴫沢塗装", 1.86, 0.36, 0.46, (30, 30, 32), "goth", sx=1.10, track=0.06); b.text("外壁・屋根・防水", 4.66, 0.27, 0.175, (30, 30, 32), "goth", anchor="r"); b.text("塗り替え相談", 4.66, 0.52, 0.175, (30, 30, 32), "goth", anchor="r")
    for i, c in enumerate(((186, 44, 40), (222, 122, 40), (236, 194, 58), (92, 146, 70), (44, 128, 140), (40, 78, 150), (110, 74, 130), (126, 92, 66), (196, 186, 164), (90, 92, 96))):
        b.rect(i * 0.49, 0.74, (i + 1) * 0.49, 0.90, c)
    out.append(b.done(fade=0.18, dirt=0.45, screws=True))

    b = Board("ayukai_v", 0.62, 2.40, (236, 234, 222), 160, seed=48)                   # florist
    b.column("鮎貝生花店", 0.31, 0.34, 2.32, (34, 60, 44), "maru", 0.355)
    for i in range(6):
        t = i * math.pi / 3; b.disc(0.31 + math.cos(t) * 0.062, 0.18 + math.sin(t) * 0.062, 0.040, (206, 84, 116))
    b.disc(0.31, 0.18, 0.034, (240, 206, 90)); out.append(b.done(fade=0.35, dirt=0.7, rust=0.35))

    b = Board("udono", 4.0, 0.66, (32, 72, 142), 160, seed=49)                          # barber, 1975
    b.text("理容", 0.62, 0.35, 0.26, (238, 234, 222), "goth"); b.text("ウドノ", 1.95, 0.33, 0.42, (238, 234, 222), "goth", sx=1.16, track=0.10); b.text("BARBER", 3.74, 0.35, 0.17, (238, 234, 222), "goth", anchor="r", track=0.12); b.rect(0, 0.60, 4.0, 0.625, (238, 234, 222)); out.append(b.done(fade=0.35, dirt=0.6, seams=1.33))

    b = Board("shirasagi", 6.0, 0.86, (240, 238, 232), 145, seed=50)                    # dry cleaner, 1991: heron, blue, a yellow line
    b.poly([(0.30, 0.66), (0.44, 0.36), (0.62, 0.30), (0.70, 0.18), (0.94, 0.15), (0.74, 0.24), (0.72, 0.36), (0.66, 0.52), (0.48, 0.66)], (36, 92, 168)); b.line([(0.52, 0.64), (0.52, 0.76)], (36, 92, 168), 0.018)
    b.text("クリーニング", 1.95, 0.44, 0.29, (36, 92, 168), "goth", sx=0.92); b.text("白鷺", 3.55, 0.41, 0.50, (36, 92, 168), "maru", track=0.08); b.text("布団・しみぬき", 5.74, 0.44, 0.16, (60, 60, 64), "maru", anchor="r"); b.rect(0, 0.76, 6.0, 0.80, (236, 184, 44)); out.append(b.done(fade=0.25, dirt=0.55, seams=2.0))

    # ---------- the doll town: wood, lacquer and gold leaf (the letters are what people come for)
    b = Board("suika", 4.8, 0.98, (28, 22, 20), 185, seed=51)
    _wood(b, (38, 29, 25), 151, 0.10); b.text("人形の", 0.98, 0.55, 0.33, (206, 162, 78), "min", shadow=(0.010, 0.012, (12, 9, 8))); b.text("翠華", 2.86, 0.49, 0.70, (218, 176, 92), "min", track=0.12, shadow=(0.014, 0.018, (12, 9, 8))); b.text("雛人形　五月人形", 4.62, 0.79, 0.12, (206, 162, 78), "min", anchor="r"); out.append(b.done(dirt=0.25))
    b = Board("hinatado", 4.3, 0.90, (150, 108, 64), 185, seed=52)
    _wood(b, (150, 106, 62), 152, 0.20); b.text("ひなた堂", 2.40, 0.45, 0.56, (34, 25, 20), "brush", track=0.03, shadow=(-0.007, -0.008, (188, 146, 96))); b.text("人形の", 0.62, 0.45, 0.225, (34, 25, 20), "brush"); b.rect(3.96, 0.24, 4.12, 0.40, (170, 44, 36)); out.append(b.done(dirt=0.5))
    b = Board("chihagi", 2.7, 0.76, (120, 92, 66), 200, seed=53)
    _wood(b, (128, 100, 74), 153, 0.24); b.text("千萩", 1.62, 0.39, 0.52, (240, 234, 218), "brush", track=0.10); b.text("人形工房", 0.36, 0.22, 0.135, (240, 234, 218), "antique"); out.append(b.done(dirt=0.6))
    b = Board("kyujudo", 5.1, 1.00, (30, 20, 16), 185, seed=54)
    _wood(b, (52, 26, 20), 154, 0.08); b.frame(0.045, 0.016, (196, 152, 72)); b.text("雛人形", 0.98, 0.53, 0.32, (212, 168, 82), "antique", shadow=(0.010, 0.012, (14, 8, 7))); b.text("久寿堂", 3.05, 0.50, 0.69, (222, 180, 96), "antique", track=0.10, shadow=(0.014, 0.018, (14, 8, 7))); out.append(b.done(dirt=0.2))
    b = Board("hina_v", 0.44, 2.10, (60, 42, 32), 170, seed=55)
    _wood(b, (70, 48, 36), 155, 0.16); b.column("御雛人形", 0.22, 0.14, 1.96, (214, 172, 90), "min", 0.35); out.append(b.done(dirt=0.5))
    b = Board("sun_cloth", 1.35, 2.60, (32, 48, 92), 130, seed=56)                       # slanted sun cloth of the workshop
    b.column("御雛人形", 0.86, 0.30, 2.20, (236, 230, 214), "brush", 0.44); b.column("木目込　衣裳着", 0.28, 0.40, 1.95, (236, 230, 214), "brush", 0.19); b.rect(0, 2.42, 1.35, 2.46, (236, 230, 214)); out.append(b.done(fade=0.45, dirt=0.3))

    # ---------- plates and paper that hang about
    b = Board("p_wool", 0.52, 0.74, (240, 226, 206), 150, seed=61); b.text("毛糸", 0.26, 0.20, 0.17, (188, 70, 92), "maru"); b.disc(0.18, 0.46, 0.11, (206, 104, 120)); b.disc(0.36, 0.50, 0.09, (112, 150, 176)); b.text("あみもの教室", 0.26, 0.67, 0.072, (80, 60, 52), "maru"); out.append(b.done(fade=0.75, dirt=0.4))
    b = Board("p_aircon", 0.52, 0.74, (214, 232, 240), 150, seed=62); b.rect(0, 0, 0.52, 0.24, (36, 96, 170)); b.text("エアコン", 0.26, 0.12, 0.115, WHITE, "goth"); b.rect(0.08, 0.32, 0.44, 0.44, WHITE); b.rect(0.10, 0.41, 0.42, 0.425, (120, 124, 128)); b.text("工事費込み", 0.26, 0.56, 0.085, (190, 40, 40), "goth"); b.text("ご相談ください", 0.26, 0.67, 0.055, (50, 50, 54), "goth"); out.append(b.done(fade=0.85, dirt=0.4))
    b = Board("p_croquette", 0.36, 0.52, (246, 222, 130), 170, seed=63); b.text("コロッケ", 0.18, 0.12, 0.078, (178, 40, 34), "maru"); b.poly([(0.07, 0.30), (0.17, 0.22), (0.30, 0.26), (0.30, 0.34), (0.18, 0.39), (0.08, 0.37)], (176, 110, 48)); b.text("揚げたて", 0.18, 0.46, 0.066, (90, 50, 30), "hand"); out.append(b.done(fade=0.5, dirt=0.4))
    b = Board("p_seal", 0.40, 0.56, (238, 232, 214), 150, seed=64); b.text("実印", 0.20, 0.13, 0.12, (30, 28, 28), "min"); b.text("銀行印", 0.20, 0.28, 0.10, (30, 28, 28), "min"); b.disc(0.20, 0.44, 0.075, None, (184, 44, 40), 0.010); b.text("印", 0.20, 0.44, 0.075, (184, 44, 40), "min"); out.append(b.done(fade=0.7, dirt=0.5))
    b = Board("p_price", 0.60, 0.44, (244, 242, 236), 170, seed=65)
    for i, (s, p) in enumerate((("Yシャツ", "160"), ("ズボン", "450"), ("背広上下", "980"), ("セーター", "420"))):
        b.text(s, 0.05, 0.12 + i * 0.085, 0.056, (40, 60, 110), "maru", anchor="l"); b.text(p + "円", 0.55, 0.12 + i * 0.085, 0.056, (186, 44, 40), "maru", anchor="r")
    b.rect(0, 0, 0.60, 0.06, (36, 92, 168)); out.append(b.done(fade=0.45, dirt=0.3))
    b = Board("p_paint", 0.60, 0.42, (240, 238, 230), 150, seed=66)
    cs = [(196, 72, 60), (224, 148, 74), (240, 208, 110), (150, 180, 110), (92, 158, 160), (90, 122, 176), (142, 114, 158), (164, 134, 106), (214, 204, 184), (176, 178, 180), (122, 126, 130), (84, 70, 62)]
    for i, c in enumerate(cs):
        b.rect(0.04 + (i % 6) * 0.088, 0.10 + (i // 6) * 0.14, 0.115 + (i % 6) * 0.088, 0.22 + (i // 6) * 0.14, c)
    b.text("色見本", 0.30, 0.055, 0.05, (40, 40, 42), "goth"); out.append(b.done(fade=0.35, dirt=0.3))
    b = Board("p_flower", 0.44, 0.60, (232, 240, 226), 150, seed=67); b.text("お盆の花", 0.22, 0.12, 0.085, (120, 48, 104), "maru"); b.text("ご予約", 0.22, 0.22, 0.072, (40, 88, 58), "maru")
    for i, c in enumerate(((228, 190, 70), (214, 110, 140), (240, 236, 224), (150, 96, 160), (228, 190, 70))):
        b.line([(0.22, 0.56), (0.09 + i * 0.065, 0.36 + 0.03 * (i % 2))], (70, 120, 70), 0.010); b.disc(0.09 + i * 0.065, 0.35 + 0.03 * (i % 2), 0.034, c)
    out.append(b.done(fade=0.35, dirt=0.3))
    b = Board("sack", 0.46, 0.76, (186, 152, 108), 170, seed=68); b.rect(0.05, 0.14, 0.41, 0.17, (60, 92, 140)); b.rect(0.05, 0.60, 0.41, 0.63, (60, 92, 140)); b.text("玄米", 0.23, 0.32, 0.155, (60, 92, 140), "goth"); b.text("30kg", 0.23, 0.49, 0.10, (60, 92, 140), "goth"); out.append(b.done(dirt=0.5))
    b = Board("tatami", 0.90, 1.80, (176, 172, 116), 128, seed=69); h, w = b.im.height, b.im.width
    y = np.arange(h)[:, None] / b.k; n = _noise(h, w, 0.25 * b.k, 169, 3); q = np.array((168, 162, 106.0))[None, None] / 255 * (0.90 + 0.12 * (np.sin(y * 2 * math.pi / 0.018) > -0.2) + 0.30 * (n - 0.5))[..., None]
    b.im = to_img(q); b.d = ImageDraw.Draw(b.im); b.rect(0, 0, 0.035, 1.8, (40, 56, 44)); b.rect(0.865, 0, 0.90, 1.8, (40, 56, 44)); out.append(b.done(fade=0.2, dirt=0.4))
    return out


# =============================================================================================== awnings: slope and face unfolded into one picture (slope above, face below)
AWNING = {}                # key -> length of the slope in metres


def _awning(key, w, slope, face, bg, seed, ppm=110, stripes=None):
    b = Board(key, w, slope + face, bg, ppm, seed=seed); AWNING[key] = slope; b.fy = slope
    if stripes:                                                                       # (width, colour): stripes run down the slope and over the face
        t, c = stripes; x = t
        while x < w:
            b.rect(x, 0, min(w, x + t), slope + face, c); x += 2 * t
    return b


def _sunned(b, amount, ribs, seed, algae=0.3):
    """Cloth: the slope is bleached, dirt lies in the sag between the ribs and along the front edge, water marks run down the face, green in the shade."""
    b.done(fade=amount * 0.55, dirt=0.55, scuff=0.0); a = b.pix.astype(np.float32) / 255; h, w = a.shape[:2]; ppm = b.out[0] / b.w; ys = int(b.fy * ppm)
    r = np.random.default_rng(seed); g = a[:ys].mean(-1, keepdims=True); k = amount * 0.42; a[:ys] = a[:ys] * (1 - k) + (g * 0.45 + 0.42) * k                  # slope paler than the face
    x = (np.arange(w) + 0.5) / w * ribs; sag = 0.5 - 0.5 * np.cos(2 * math.pi * x); n = _noise(h, w, 0.35 * ppm, seed + 3); y = np.arange(h) / ppm
    pool = np.clip((y - b.fy + 0.42) / 0.42, 0, 1) * (y < b.fy); a *= 1 - (0.34 * pool[:, None] * sag[None, :] * (0.4 + 1.1 * n))[..., None]
    rib = np.exp(-((x - np.round(x)) / 0.018) ** 2); a *= 1 - (0.22 * rib)[None, :, None]; crest = np.exp(-((y - b.fy) / 0.02) ** 2); a = a * (1 - 0.35 * crest[:, None, None]) + 0.35 * crest[:, None, None] * (a * 0.4 + 0.34)
    al = np.clip((n - 0.52) * 4, 0, 1) * algae * np.clip((y - b.fy + 0.35) / 0.35, 0, 1)[:, None]; a = a * (1 - 0.5 * al[..., None]) + np.array([0.20, 0.23, 0.14]) * 0.5 * al[..., None]
    b.pix = np.asarray(to_img(np.clip(a, 0, 1))); return b


def _awnings():
    out = []
    b = _awning("a_marusan", 5.7, 1.15, 0.52, (196, 190, 168), 71, stripes=(0.38, (72, 112, 160))); b.rect(0, 1.15, 5.7, 1.67, (228, 222, 204)); b.text("おいしいお米", 2.85, 1.42, 0.27, (44, 84, 144), "maru", track=0.16, peel=0.10); out.append(_sunned(b, 0.7, 6, 171))
    b = _awning("a_kobato", 6.6, 1.05, 0.55, (206, 128, 136), 72); b.text("毛糸　ボタン　手芸用品", 3.3, 1.34, 0.25, (244, 236, 222), "maru", track=0.05, peel=0.22, ghost=(212, 142, 148)); out.append(_sunned(b, 0.95, 7, 172, 0.5))
    b = _awning("a_matsukaze", 4.2, 0.95, 0.42, (104, 34, 40), 73); b.text("coffee & lunch", 2.1, 1.15, 0.22, (232, 214, 176), "script", peel=0.12, ghost=(116, 48, 52)); out.append(_sunned(b, 0.85, 4, 173, 0.6))
    b = _awning("a_yukishita", 5.6, 1.20, 0.46, (226, 218, 204), 74, stripes=(0.28, (176, 44, 46))); out.append(_sunned(b, 0.75, 6, 174))
    b = _awning("a_tabata", 4.7, 1.25, 0.50, (34, 112, 78), 75); b.text("酒　米　調味料", 2.35, 1.51, 0.26, (232, 226, 206), "goth", track=0.12, peel=0.30, ghost=(60, 128, 96)); out.append(_sunned(b, 0.9, 5, 175, 0.7))
    b = _awning("a_ayukai", 4.2, 1.10, 0.42, (232, 230, 216), 76, stripes=(0.21, (70, 128, 84))); b.rect(0, 1.10, 4.2, 1.52, (232, 230, 216)); b.text("切花・鉢物・お供え", 2.1, 1.32, 0.215, (44, 104, 62), "maru", track=0.06); out.append(_sunned(b, 0.6, 4, 176))
    b = _awning("a_shirasagi", 6.4, 1.10, 0.60, (48, 104, 170), 77); b.rect(0, 1.62, 6.4, 1.66, (236, 190, 60)); b.text("午前中のお預かりは 夕方お渡し", 3.2, 1.35, 0.235, (240, 238, 228), "maru", track=0.02, peel=0.06, ghost=(80, 126, 178)); out.append(_sunned(b, 0.65, 7, 177))
    b = _awning("a_yugiri", 1.5, 0.80, 0.30, (96, 26, 46), 78); out.append(_sunned(b, 0.6, 2, 178))
    b = _awning("a_moto", 3.6, 1.00, 0.42, (214, 132, 48), 79); out.append(_sunned(b, 0.95, 4, 179, 0.5))
    b = _awning("a_obaido", 5.0, 0.90, 0.34, (120, 40, 44), 80); b.text("和菓子", 2.5, 1.07, 0.20, (236, 220, 184), "min", track=0.5); out.append(_sunned(b, 0.45, 5, 180, 0.2))
    return out


# =============================================================================================== atlases
def _pack(items, W, H, pad=4):
    """Shelves, tallest first; every picture keeps a border of its own edge so that small mip levels stay clean."""
    items = sorted(items, key=lambda b: (-b.out[1], b.key)); at, x, y, row = {}, 0, 0, 0; shelves = []
    for b in items:
        w, h = b.out[0] + 2 * pad, b.out[1] + 2 * pad
        for s in shelves:
            if s[1] + w <= W and h <= s[2]:
                at[b.key] = (s[1] + pad, s[0] + pad); s[1] += w; break
        else:
            assert y + h <= H and w <= W, ("atlas full", b.key, y, h, H); at[b.key] = (pad, y + pad); shelves.append([y, w, h]); y += h
    return at, y


def _paint(items, W, H, pick, fill, pad=4):
    at, used = _pack(items, W, H, pad); A = np.full((H, W, 3), fill, np.uint8)
    for b in items:
        x, y = at[b.key]; p = pick(b); A[y - pad:y + b.out[1] + pad, x - pad:x + b.out[0] + pad] = np.pad(p, ((pad, pad), (pad, pad), (0, 0)), mode="edge")
    return A, at, used


def tex_shop_boards():
    """Bldg_ShopLit (2048 x 1024, colour and emission), Bldg_ShopBoards (2048 x 2048) and the index of both."""
    index = {}
    for name, items, W, H in (("ShopLit", _lit(), 2048, 1024), ("ShopBoards", _boards() + _awnings(), 2048, 2048)):
        A, at, used = _paint(items, W, H, lambda b: b.pix, 120)
        E = _paint(items, W, H, lambda b: b.glow, 0)[0] if name == "ShopLit" else None
        save(name, Image.fromarray(A), emission=Image.fromarray(E) if E is not None else None)
        for b in items:
            x, y = at[b.key]
            index[b.key] = {"uv": [x / W, 1 - (y + b.out[1]) / H, (x + b.out[0]) / W, 1 - y / H], "w": b.w, "h": round(b.h, 4), "atlas": name, **({"slope": AWNING[b.key]} if b.key in AWNING else {})}
        log(f"{name}: {len(items)} boards, {used} of {H} rows used")
    with open(os.path.join(TEX, "Bldg_ShopBoards", "Bldg_ShopBoards_index.json"), "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, indent=1, sort_keys=True)


def tex_shop_tile():
    """The tiles round a shop front, light grey: the colour comes from the material. ShopTile 512 px = 0.908 x 0.90 m: slips of 60 x 227 mm in running bond, glazed unevenly;
    ShopTileSq 256 px = 0.60 x 0.60 m: 100 mm squares."""
    from .common import fbm, grey3, normal_from_height
    for name, n, nx, ny, bond, seed in (("ShopTile", 512, 4, 15, 0.5, 81), ("ShopTileSq", 256, 6, 6, 0.0, 82)):
        r = np.random.default_rng(seed); W = 0.908 if nx == 4 else 0.60; H = 0.90 if ny == 15 else 0.60; x, y = (np.arange(n) + 0.5) / n * nx, (np.arange(n) + 0.5) / n * ny
        row = y.astype(int); X = (x[None, :] + bond * (row % 2)[:, None]) % nx; col = X.astype(int); fx = np.minimum(X % 1, 1 - X % 1) * W / nx; fy = (np.minimum(y % 1, 1 - y % 1) * H / ny)[:, None] * np.ones((1, n)); e = np.minimum(fx, fy)
        inside = np.clip((e - 0.0032) / 0.0022, 0, 1); tone = r.normal(0, 1, (ny, nx)); t = tone[row[:, None] * np.ones((1, n), int), col]; g = fbm(n, 6, r, 4)
        v = ((0.66 if bond else 0.74) + (0.055 if bond else 0.02) * t + 0.10 * (g - 0.5)) * (1 - 0.10 * np.clip(1 - (e - 0.003) / 0.008, 0, 1)); joint = (0.72 if bond else 0.46) + 0.16 * (g - 0.5)       # slips: grey mortar, lighter than dark tiles; squares: a dark line
        v = joint * (1 - inside) + v * inside; v *= 1 - 0.18 * np.clip(fbm(n, 3, r, 3) - 0.55, 0, 1) * 2
        tilt = r.normal(0, 1, (ny, nx)); hgt = inside * (0.8 + 0.12 * np.clip((e - 0.003) / 0.010, 0, 1)) + inside * tilt[row[:, None] * np.ones((1, n), int), col] * (X % 1 - 0.5) * 0.18 + 0.05 * (g - 0.5)
        save(name, grey3(np.clip(v, 0, 1)), normal_from_height(hgt, 1.4 if bond else 1.5))


ALL = [tex_shop_boards, tex_shop_tile]
