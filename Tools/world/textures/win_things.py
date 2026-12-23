"""win_things.py - what stands on window sills and hangs in windows, as soft silhouettes (graphics loop r2, package P3; used by buildings_textures.tex_windows).

things(n): n x n array, 4 x 4 pictures of one window each, 1 = free, 0 = something stands there. Rows 0-2: windows with a sill (about 1.6 x 1.1 m), row 3:
tall sashes down to the floor. It is the alpha channel of Bldg_WinLit_Color; the shader Iwatsuki/Window puts it 6 cm behind the glass of a lit room.
No people, nothing that tells a story.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

K = 1000.0      # drawing units: 0..1600 wide, 0..1100 high for a low window, y up from the sill


class P:
    def __init__(self, px, w_mm, h_mm):
        self.s = 4; self.n = px * self.s; self.w, self.h = w_mm, h_mm
        self.im = Image.new("L", (self.n, self.n), 0); self.d = ImageDraw.Draw(self.im)

    def xy(self, x, y): return (x / self.w * self.n, self.n - y / self.h * self.n)

    def poly(self, pts, v=235): self.d.polygon([self.xy(*p) for p in pts], fill=v)

    def line(self, pts, w, v=235): self.d.line([self.xy(*p) for p in pts], fill=v, width=max(1, int(w / self.w * self.n)), joint="curve")

    def ell(self, x, y, rx, ry, v=235):
        a, b = self.xy(x - rx, y + ry), self.xy(x + rx, y - ry); self.d.ellipse([a[0], a[1], b[0], b[1]], fill=v)

    def rect(self, x0, y0, x1, y1, v=235, r=0):
        a, b = self.xy(x0, y1), self.xy(x1, y0); self.d.rounded_rectangle([a[0], a[1], b[0], b[1]], r / self.w * self.n, fill=v)

    def leaf(self, x, y, ang, L, w, v=200):
        c, s = math.cos(ang), math.sin(ang)
        q = [(0, 0), (0.3, 0.5), (0.65, 0.42), (1.0, 0.0), (0.65, -0.42), (0.3, -0.5)]
        self.poly([(x + (u * L) * c - (t * w) * s, y + (u * L) * s + (t * w) * c) for u, t in q], v)

    def done(self, px): return self.im.resize((px, px), Image.LANCZOS)


def pot(p, x, w, h, v=240): p.poly([(x - w * 0.38, 0), (x + w * 0.38, 0), (x + w * 0.5, h), (x - w * 0.5, h)], v); p.rect(x - w * 0.55, h - h * 0.16, x + w * 0.55, h, v)


def bush(p, x, y, r, rng, n=26, L=95, w=44):
    for i in range(n):
        a = rng.uniform(0.05, math.pi - 0.05); q = rng.uniform(0.15, 1.0) * r
        p.leaf(x + math.cos(a) * q * 0.7, y + math.sin(a) * q * 0.8, a + rng.uniform(-0.5, 0.5), L * rng.uniform(0.7, 1.2), w, int(rng.integers(165, 235)))
        p.line([(x, y), (x + math.cos(a) * q * 0.7, y + math.sin(a) * q * 0.8)], 6, 200)


def bottle(p, x, w, h, neck=0.3): p.rect(x - w / 2, 0, x + w / 2, h * 0.62, 215, w * 0.2); p.poly([(x - w / 2, h * 0.58), (x + w / 2, h * 0.58), (x + w * neck / 2, h * 0.76), (x - w * neck / 2, h * 0.76)], 215); p.rect(x - w * neck / 2, h * 0.72, x + w * neck / 2, h, 225)


def shirt(p, x, top, s, v, trousers=False):
    p.line([(x, top), (x, top - 40 * s)], 9); p.line([(x - 170 * s, top - 110 * s), (x, top - 40 * s), (x + 170 * s, top - 110 * s)], 12)
    if trousers:
        p.poly([(x - 120 * s, top - 90 * s), (x + 120 * s, top - 90 * s), (x + 135 * s, top - 900 * s), (x + 25 * s, top - 900 * s), (x, top - 330 * s), (x - 25 * s, top - 900 * s), (x - 135 * s, top - 900 * s)], v); return
    p.poly([(x - 60 * s, top - 62 * s), (x + 60 * s, top - 62 * s), (x + 190 * s, top - 120 * s), (x + 290 * s, top - 330 * s), (x + 215 * s, top - 370 * s), (x + 180 * s, top - 300 * s), (x + 185 * s, top - 700 * s),
            (x - 185 * s, top - 700 * s), (x - 180 * s, top - 300 * s), (x - 215 * s, top - 370 * s), (x - 290 * s, top - 330 * s), (x - 190 * s, top - 120 * s)], v)


def towel(p, x, top, w, h, v): p.poly([(x - w / 2, top), (x + w / 2, top), (x + w / 2 + 6, top - h), (x - w / 2 - 4, top - h)], v); p.rect(x - w / 2, top - h * 0.86, x + w / 2, top - h * 0.82, min(255, v + 30))


def things(n=1024):
    c = n // 4; out = Image.new("L", (n, n), 0); rng = np.random.default_rng(2026)
    pics = []
    def low(): return P(c, 1600, 1100)
    def tall(): return P(c, 1700, 1900)
    p = low(); pics.append(p)                                                                                    # 0 nothing
    p = low(); pot(p, 330, 190, 170); bush(p, 330, 165, 270, rng); pot(p, 640, 90, 90); p.ell(640, 150, 38, 66); p.ell(606, 150, 16, 32); pics.append(p)
    p = low(); bottle(p, 1220, 80, 300); bottle(p, 1310, 70, 240, 0.4); p.ell(1060, 110, 62, 110); p.rect(1040, 190, 1080, 250)                       # bottles, a vase with dry stalks
    for a in np.linspace(1.1, 2.05, 9): L = rng.uniform(280, 430); p.line([(1060, 240), (1060 + math.cos(a) * L, 240 + math.sin(a) * L)], 6, 205); p.ell(1060 + math.cos(a) * L, 240 + math.sin(a) * L, 15, 26, 205)
    pics.append(p)
    p = low(); p.ell(300, 105, 92, 118); p.ell(300, 270, 76, 68); p.poly([(236, 300), (246, 382), (292, 328)]); p.poly([(364, 300), (354, 382), (308, 328)]); p.ell(392, 250, 26, 52); p.rect(376, 150, 408, 250, r=14)     # beckoning cat, books
    x = 560
    for i in range(6): w = int(rng.integers(26, 50)); h = int(rng.integers(190, 262)); p.rect(x, 0, x + w - 4, h, int(rng.integers(205, 245))); x += w
    p.poly([(x, 0), (x + 40, 0), (x + 130, 205), (x + 92, 214)], 225); pics.append(p)
    p = low()
    for i, x in enumerate((210, 430, 640, 1130, 1350)):                                                              # small pots along the sill
        pot(p, x, 110, 100)
        if i % 2: bush(p, x, 100, 120, rng, 12, 60, 30)
        else:
            for a in np.linspace(0.7, 2.4, 7): p.leaf(x, 100, a, rng.uniform(120, 190), 26, 215)
    pics.append(p)
    p = low(); p.ell(1180, 100, 96, 104); p.ell(1180, 262, 78, 72); p.ell(1118, 324, 29, 29); p.ell(1242, 324, 29, 29); p.ell(1078, 130, 32, 62); p.ell(1282, 130, 32, 62); p.ell(1120, 34, 44, 34); p.ell(1244, 34, 44, 34)      # bear, rabbit
    p.ell(930, 80, 66, 84); p.ell(930, 205, 52, 50); p.ell(906, 300, 15, 66); p.ell(956, 296, 15, 66); pics.append(p)
    p = low(); p.rect(250, 0, 560, 170, 240, 16); p.line([(530, 170), (650, 420)], 7); p.line([(330, 170), (350, 205), (460, 205), (480, 170)], 12); p.ell(760, 82, 74, 74); p.line([(716, 10), (700, 0)], 14); p.line([(804, 10), (820, 0)], 14); pics.append(p)     # radio, clock
    p = low(); p.line([(0, 1010), (1600, 1010)], 10, 225); shirt(p, 380, 1010, 0.86, 170); shirt(p, 900, 1010, 0.80, 200); towel(p, 1290, 1004, 260, 520, 150); pics.append(p)                                      # washing on the curtain rail
    p = low(); pics.append(p)                                                                                    # 8 nothing
    p = low(); bottle(p, 260, 96, 250, 0.35); bottle(p, 380, 80, 210, 0.3); p.rect(470, 0, 690, 70); p.rect(500, 70, 660, 108, 200, 12); p.line([(120, 980), (1480, 980)], 10, 225)                              # kitchen: soap, sponge, ladle and pans
    for x, L, r in ((760, 330, 58), (900, 290, 0), (1040, 340, 44), (1250, 150, 120)):
        p.line([(x, 980), (x, 980 - L)], 13)
        if r: p.ell(x, 980 - L - r * 0.7, r, r * (0.8 if r < 100 else 1.0))
        else: p.poly([(x - 34, 980 - L), (x + 34, 980 - L), (x + 40, 980 - L - 130), (x - 40, 980 - L - 130)])
    pics.append(p)
    p = low(); p.rect(980, 0, 1070, 46); p.rect(1008, 46, 1042, 120); p.poly([(950, 270), (1100, 270), (1064, 130), (986, 130)]); p.line([(940, 250), (900, 230), (930, 170), (985, 160)], 12); p.line([(1110, 250), (1150, 230), (1120, 170), (1065, 160)], 12)   # cup, frame
    p.poly([(1230, 0), (1440, 0), (1424, 250), (1246, 250)], 240); p.line([(600, 0), (600, 250)], 18); p.poly([(500, 250), (700, 250), (650, 400), (550, 400)], 190); p.ell(600, 14, 66, 18); pics.append(p)
    p = low(); p.line([(1180, 1100), (1180, 830)], 6); pot(p, 1180, 0, 0) if False else p.poly([(1090, 830), (1270, 830), (1240, 700), (1120, 700)], 240)                                                        # hanging plant
    for i in range(9):
        x = 1100 + i * 20; y = 820; L = rng.uniform(180, 520); s = rng.uniform(-0.5, 0.5); q = [(x, y)]
        for k in range(1, 6): q.append((x + (i - 4) * 20 * min(1, k / 2) + s * 30 * k / 5, y + (30 if k == 1 else 0) - L * k / 5))
        p.line(q, 6, 200)
        for k in range(1, 6): p.leaf(q[k][0], q[k][1], rng.uniform(-2.4, -0.7), 70, 52, int(rng.integers(175, 235)))
    pics.append(p)
    p = tall(); pics.append(p)                                                                                   # 12 nothing
    p = tall(); p.line([(0, 1790), (1700, 1790)], 12, 225); shirt(p, 330, 1790, 1.0, 185); shirt(p, 800, 1790, 0.95, 150, True); shirt(p, 1240, 1790, 1.0, 205); pics.append(p)
    p = tall(); pot(p, 1330, 300, 300)                                                                              # palm on the floor
    for a in np.linspace(0.45, 2.7, 11):
        L = rng.uniform(620, 980); q = [(1330 + math.cos(a) * L * t * (0.55 + 0.45 * t), 300 + math.sin(a) * L * t * (1.15 - 0.35 * t * t)) for t in np.linspace(0, 1, 9)]
        p.line(q, 9, 210)
        for k in range(3, 9):
            for s in (-1, 1): p.leaf(q[k][0], q[k][1], a + s * 0.95, 190 * (1.1 - 0.09 * k), 26, 205)
    pics.append(p)
    p = tall(); p.line([(260, 0), (520, 1050)], 16); p.line([(520, 0), (260, 1050)], 16); p.line([(180, 1050), (900, 1050)], 16); p.line([(640, 0), (900, 1050)], 16); p.line([(900, 0), (640, 1050)], 16)             # clothes horse, towels
    towel(p, 330, 1052, 250, 520, 175); towel(p, 620, 1052, 230, 400, 215); towel(p, 830, 1052, 130, 600, 160); pics.append(p)
    for i, p in enumerate(pics): out.paste(p.done(c), ((i % 4) * c, (i // 4) * c))
    a = np.asarray(out.filter(ImageFilter.GaussianBlur(1.1)), float) / 255
    m = np.ones((c, c)); k = 4; m[:k] = 0; m[-k:] = 1; m[:, :k] = 0; m[:, -k:] = 0          # nothing bleeds over the cell borders (the sill row may)
    return 1.0 - a * np.tile(m, (4, 4))
