"""nature_shrine_textures.py - Nature_ShrineAtlas (graphics loop r2, P6): the old surfaces of the little shrine on the mound.

  python3 Tools/world/textures/nature_shrine_textures.py     -> Assets/Iwatsuki/Art/Textures/Nature_ShrineAtlas/ (colour 2048, normal 1024)

A trim sheet, 512 px per metre: rows that tile along U (4 m), and a row of single cells. nature_shrine.py lays its faces on the rows by the
names in ROWS / CELLS (read from here, so picture and mesh cannot drift apart). Own drawing with numpy and Pillow, deterministic, no photo.
The inscriptions are the ones such places carry everywhere: 愛宕神社 (the name of this shrine on every map), 奉納, 御神燈, 庚申塔.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = os.path.join(REPO, "Assets", "Iwatsuki", "Art", "Textures", "Nature_ShrineAtlas")
N = 2048
PPM = 512.0
SERIF = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"
KLEE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "KleeOne-Regular.ttf")

# name: (first row from the top, height) in pixels
ROWS = {"wood": (0, 256), "beam": (256, 128), "paint": (384, 192), "stone": (576, 512), "tread": (1088, 256), "riser": (1344, 128),
        "copper": (1472, 192), "rope": (1664, 64)}
CELL_Y, CELL_H = 1728, 320
# name: (x, y inside the cell row, width, height) in pixels
CELLS = {"paper": (0, 0, 128, 320), "chochin": (128, 0, 384, 320), "gaku": (512, 0, 192, 320), "koshin": (704, 0, 160, 320), "hono": (864, 0, 256, 160),
         "bib": (864, 160, 256, 160), "metal": (1120, 0, 128, 160), "brass": (1120, 160, 128, 160), "face": (1248, 0, 256, 160), "glow": (1248, 160, 256, 160),
         "bellrope": (1504, 0, 128, 320), "straw": (1632, 0, 128, 320), "chochin_old": (1760, 0, 288, 320)}


def row_uv(name, u_m, v):
    """UV of a point u_m metres along a row, v 0 (bottom) .. 1 (top) across it. 2 px stay free at both borders."""
    y, h = ROWS[name]
    return (u_m * PPM / N, 1.0 - (y + 2 + (h - 4) * (1.0 - v)) / N)


def cell_uv(name, a, b):
    """UV inside a cell: a, b 0..1 from its lower left corner."""
    x, y, w, h = CELLS[name]
    return ((x + 2 + (w - 4) * a) / N, 1.0 - (CELL_Y + y + 2 + (h - 4) * (1.0 - b)) / N)


# ---------------------------------------------------------------- noise and drawing helpers

rng = np.random.default_rng(20261223)


def noise(h, w, size, stretch=(1.0, 1.0), beta=2.2):
    """Tileable cloud noise 0..1 (flat histogram): features of about `size` px; a stretch of 0.05 in x makes them 20 times as long along x."""
    fy = np.fft.fftfreq(h)[:, None] / stretch[1]
    fx = np.fft.rfftfreq(w)[None] / stretch[0]
    f = np.sqrt(fx * fx + fy * fy)
    amp = 1.0 / (1.0 + (f * size) ** 2) ** (beta / 2)
    amp[0, 0] = 0
    s = np.fft.rfft2(rng.standard_normal((h, w))) * amp
    a = np.fft.irfft2(s, s=(h, w))
    q = np.sort(a.ravel()[::7])
    return np.interp(a, q, np.linspace(0, 1, len(q)))


def mixc(a, b, t):
    t = np.clip(t, 0, 1)[..., None]
    return np.asarray(a) * (1 - t) + np.asarray(b) * t


def ss(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


MOSS_D, MOSS_L = (0.098, 0.112, 0.052), (0.285, 0.305, 0.140)


def mossy(col, hgt, cover, seed_size=9):
    """Moss cushions where cover (0..1) is high: round pads with a dark gap between them, higher than the ground they sit on."""
    h, w = cover.shape
    a, b = noise(h, w, seed_size), noise(h, w, 3)
    m = ss(cover + 0.42 * (a - 0.5) + 0.16 * (b - 0.5), 0.46, 0.62)
    c = mixc(MOSS_D, MOSS_L, 0.25 + 0.55 * a * b + 0.35 * noise(h, w, 60) * a)
    c = mixc(c, (0.30, 0.27, 0.12), 0.30 * (noise(h, w, 40) > 0.80))
    return mixc(col, c, m), hgt + m * (0.35 + 0.5 * a)


def text_mask(w, h, lines, font, size, x, y, gap=1.06, vertical=True, blur=0.6):
    im = Image.new("L", (w * 2, h * 2), 0)
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(font, size * 2, index=0)
    for i, s in enumerate(lines):
        for k, ch in enumerate(s):
            px, py = (x * 2, (y + k * size * gap) * 2) if vertical else ((x + k * size * gap) * 2, y * 2)
            d.text((px + i * 0, py), ch, font=f, fill=255, anchor="mt" if vertical else "lt")
    return np.asarray(im.resize((w, h), Image.LANCZOS).filter(ImageFilter.GaussianBlur(blur)), float) / 255.0


# ---------------------------------------------------------------- rows

def wood(h, w):
    """Weathered boards, grain along U: silver on the raised grain, brown in the grooves, a joint in the middle, nail heads with rust runs."""
    y = np.arange(h)[:, None] / h
    grain = 0.55 * noise(h, w, 5, (0.045, 1.0)) + 0.45 * noise(h, w, 14, (0.03, 1.0))
    big = noise(h, w, 160, (0.35, 1.0))
    c = mixc((0.155, 0.115, 0.080), (0.355, 0.310, 0.255), 0.15 + 0.85 * grain * (0.55 + 0.6 * big))
    hg = grain * 0.8
    for y0 in (0.0, 0.5, 1.0):
        j = np.abs(y - y0) * h
        c = mixc(c, (0.035, 0.028, 0.022), np.broadcast_to(1 - ss(j, 1.2, 4.5), (h, w)))
        hg = hg - 1.6 * (1 - ss(j, 1.0, 4.0))
    c = mixc(c, (0.13, 0.13, 0.075), 0.35 * ss(noise(h, w, 120), 0.62, 0.95))
    X, Y = np.meshgrid(np.arange(w), np.arange(h))
    for i in range(8):
        for yy in (0.13, 0.37, 0.63, 0.87):
            x0, y0 = 90 + i * 256, yy * h
            r = np.hypot(X - x0, Y - y0)
            c = mixc(c, (0.09, 0.055, 0.035), 1 - ss(r, 2.4, 4.2))
    return c, hg


def beam(h, w):
    """Posts and beams: darker, one piece, checks (long drying cracks), worn arrises at both borders of the row."""
    y = np.arange(h)[:, None] / h
    grain = noise(h, w, 6, (0.03, 1.0))
    c = mixc((0.105, 0.078, 0.055), (0.285, 0.235, 0.180), 0.1 + 0.75 * grain * (0.6 + 0.6 * noise(h, w, 200, (0.4, 1.0))))
    crack = ss(noise(h, w, 26, (0.02, 1.0)), 0.955, 0.985)
    c = mixc(c, (0.025, 0.020, 0.016), crack)
    edge = np.broadcast_to(1 - ss(np.minimum(y, 1 - y) * h, 1, 9), (h, w)) * (0.4 + 0.6 * noise(h, w, 30))
    c = mixc(c, (0.42, 0.37, 0.30), 0.55 * edge)
    return c, grain * 0.7 - 1.6 * crack


def paint(h, w):
    """Vermilion on wood, forty summers old. U = 0 is the foot of a post: there the paint is off, black and mossy; higher up it only cracks."""
    x = np.arange(w)[None] / PPM
    grain = noise(h, w, 5, (0.03, 1.0))
    base = mixc((0.285, 0.085, 0.058), (0.530, 0.225, 0.150), 0.15 + 0.5 * noise(h, w, 220, (0.5, 1.0)) + 0.35 * noise(h, w, 24, (0.10, 1.0)))
    base = mixc(base, (0.58, 0.36, 0.27), 0.35 * ss(noise(h, w, 80, (0.3, 1.0)), 0.55, 1.0))                                  # chalked by the sun
    under = mixc((0.165, 0.130, 0.100), (0.375, 0.330, 0.275), grain)
    foot = np.broadcast_to(np.exp(-x / 0.55) + np.exp(-(4.0 - x) / 0.10), (h, w))
    off = ss(0.62 * noise(h, w, 34, (0.16, 1.0)) + 0.38 * noise(h, w, 7, (0.10, 1.0)) + 0.55 * foot, 0.70, 0.76)
    c = mixc(base, under, off)
    lip = ss(off, 0.05, 0.4) * (1 - ss(off, 0.6, 0.95))
    c = mixc(c, (0.12, 0.04, 0.03), 0.8 * lip)
    crack = ss(noise(h, w, 12, (0.02, 1.0)), 0.94, 0.98) * (1 - off)
    c = mixc(c, (0.10, 0.035, 0.028), crack)
    c = mixc(c, (0.045, 0.040, 0.032), 0.75 * ss(foot, 0.55, 0.95))
    hg = 0.25 * grain + 0.6 * (1 - off) - 0.7 * crack
    return mossy(c, hg, np.clip(foot * 0.72 - 0.12, 0, 0.62))


def granite(h, w, lo=(0.235, 0.232, 0.220), hi=(0.520, 0.512, 0.480)):
    g = 0.5 * noise(h, w, 3, beta=1.6) + 0.5 * noise(h, w, 140)
    c = mixc(lo, hi, 0.12 + 0.80 * g)
    sp = noise(h, w, 2, beta=1.2)
    c = mixc(c, (0.11, 0.11, 0.105), 0.55 * (sp > 0.93))
    c = mixc(c, (0.62, 0.61, 0.58), 0.45 * (sp < 0.05))
    return c, 0.35 * noise(h, w, 6) + 0.25 * sp


def lichen(c, hg, amount, n, rmin, rmax, y0=0.0, y1=1.0):
    """Round crusts, pale grey-green and a few yellow ones, each with an eaten edge."""
    h, w = hg.shape
    X, Y = np.meshgrid(np.arange(w), np.arange(h))
    wob = noise(h, w, 9)
    for _ in range(n):
        x, y, r = rng.uniform(0, w), rng.uniform(y0, y1) * h, rng.uniform(rmin, rmax)
        dx = (X - x + w / 2) % w - w / 2
        d = np.hypot(dx, (Y - y) * rng.uniform(0.9, 1.3)) / r + (wob - 0.5) * 0.9
        m = (1 - ss(d, 0.82, 0.98)) * (0.55 + 0.45 * ss(d, 0.2, 0.8))
        col = (0.60, 0.62, 0.55) if rng.random() < 0.88 else (0.44, 0.40, 0.24)
        c = mixc(c, col, amount * m)
        hg = hg + 0.25 * m
    return c, hg


def stone(h, w):
    """Upright stone, 1 m high: damp and mossy at the foot, rain tracks, dry and grown over with lichen at the top."""
    y = 1 - np.arange(h)[:, None] / h                       # metres over the foot
    c, hg = granite(h, w)
    run = noise(h, w, 40, (1.0, 0.05))
    c = mixc(c, (0.100, 0.100, 0.088), 0.46 * ss(run, 0.52, 0.92) * np.clip(1.15 - 0.5 * y, 0, 1))
    c = mixc(c, (0.085, 0.085, 0.070), 0.72 * np.exp(-y / 0.22) * (0.5 + 0.5 * noise(h, w, 60)))
    c, hg = lichen(c, hg, 0.72, 95, 7, 34, 0.0, 0.8)
    cover = np.clip(0.78 * np.exp(-y / 0.17) + 0.18 * ss(noise(h, w, 90), 0.6, 1.0) + 0.05, 0, 1)
    return mossy(c, hg, np.broadcast_to(cover, (h, w)))


def tread(h, w):
    """Four treads of 1.5 m (two columns x two rows, 0.25 m deep; the nose of the step is at the bottom of each), and mossy tops from 3 m on."""
    c, hg = granite(h, w, (0.225, 0.220, 0.205), (0.560, 0.550, 0.512))
    x = np.arange(w)[None] / PPM
    cover = np.zeros((h, w))
    half = h // 2
    for i in range(2):
        for j in range(2):
            u = (x - 1.5 * i) / 1.5
            ins = (u >= 0) & (u < 1)
            v = 1 - (np.arange(h)[:, None] - half * j) / half
            row = (v > 0) & (v <= 1)
            worn = np.exp(-((u - 0.5 - rng.uniform(-0.04, 0.04)) / 0.21) ** 2)
            k = np.clip(np.abs(u - 0.5) * 2, 0, 1) ** 2.0 * 0.80 + 0.40 * v * (1 - worn) - 0.32 * worn - 0.30 * (1 - v) * (1 - ss(np.abs(u - 0.5), 0.40, 0.5))
            cover = np.where(ins & row, k, cover)
            c = np.where((ins & row)[..., None], mixc(c, (0.60, 0.585, 0.545), 0.42 * np.broadcast_to(worn, (h, w))), c)
            c = np.where((ins & row)[..., None], mixc(c, (0.10, 0.095, 0.080), 0.55 * np.broadcast_to(ss(v, 0.72, 1.0), (h, w)) * (0.4 + 0.6 * noise(h, w, 30))), c)
            nose = np.broadcast_to(1 - ss(v * half, 2, 12), (h, w)) * np.broadcast_to(worn, (h, w))
            c = np.where((ins & row)[..., None], mixc(c, (0.70, 0.69, 0.65), 0.5 * nose), c)
    top = np.broadcast_to(x >= 3.0, (h, w))
    cover = np.where(top, 0.30 + 0.48 * noise(h, w, 46), cover)
    c, hg = lichen(c, hg, 0.55, 46, 5, 18)
    return mossy(c, hg, np.clip(cover, 0, 1))


def riser(h, w):
    """Fronts of the steps, 0.25 m high: dark run-off under the nose, moss along the foot and at both ends of the 1.5 m, pale only where feet scrape."""
    c, hg = granite(h, w, (0.150, 0.148, 0.135), (0.400, 0.392, 0.362))
    x = np.arange(w)[None] / PPM
    y = 1 - np.arange(h)[:, None] / h
    u = np.where(x < 3.0, (x % 1.5) / 1.5, 0.5)
    run = noise(h, w, 30, (1.0, 0.08))
    c = mixc(c, (0.075, 0.073, 0.062), 0.42 * ss(run, 0.35, 1.0))
    c = mixc(c, (0.055, 0.052, 0.042), 0.55 * np.broadcast_to(1 - ss(y, 0.0, 0.35), (h, w)))
    cover = 0.66 * np.exp(-y / 0.20) + 0.62 * np.clip(np.abs(u - 0.5) * 2, 0, 1) ** 2.2 + 0.26 * noise(h, w, 70) - 0.05
    return mossy(c, hg, np.broadcast_to(cover, (h, w)))


def copper(h, w):
    """Sheet copper roof: brown where it is wet, verdigris on the edges; the laps run along U, the rain down V."""
    y = np.arange(h)[:, None]
    run = noise(h, w, 34, (1.0, 0.06))
    c = mixc((0.115, 0.105, 0.080), (0.235, 0.300, 0.245), 0.10 + 0.55 * run + 0.35 * noise(h, w, 120))
    lap = (y % 48)
    c = mixc(c, (0.030, 0.032, 0.026), np.broadcast_to(1 - ss(lap, 0.5, 3.5), (h, w)))
    c = mixc(c, (0.34, 0.42, 0.34), 0.40 * np.broadcast_to((1 - ss(np.abs(lap - 7), 1, 5)), (h, w)) * noise(h, w, 26))
    x = np.arange(w)[None]
    for k in range(3):
        sh = (x + 64 * k) % 192
        c = mixc(c, (0.040, 0.042, 0.034), (1 - ss(sh, 0.5, 2.5)) * ((y // 48) % 3 == k))
    hg = 0.25 * run - 1.4 * np.broadcast_to(1 - ss(lap, 0.5, 4.0), (h, w))
    return mossy(c, hg, 0.12 + 0.36 * ss(noise(h, w, 110), 0.55, 1.0))


def rope(h, w):
    """Three-strand straw rope: slanting strands, one lay every 256 px."""
    X, Y = np.meshgrid(np.arange(w), np.arange(h))
    ph = ((X + Y * 1.25) / (w / 24.0)) % 1.0
    body = np.sin(np.pi * ph) ** 0.55
    fib = noise(h, w, 4, (0.25, 1.0))
    c = mixc((0.110, 0.085, 0.050), (0.560, 0.480, 0.320), body * (0.45 + 0.55 * fib))
    return mixc(c, (0.30, 0.29, 0.25), 0.4 * noise(h, w, 90)), body * 1.4 + 0.3 * fib


# ---------------------------------------------------------------- cells

def cells(col, hgt):
    def put(name, c, hg):
        x, y, w, h = CELLS[name]
        col[CELL_Y + y:CELL_Y + y + h, x:x + w] = c
        hgt[CELL_Y + y:CELL_Y + y + h, x:x + w] = hg

    def size(name):
        return CELLS[name][3], CELLS[name][2]
    h, w = size("paper")                                                     # washi: white, creased, rain-stained at the lower edge
    y = np.arange(h)[:, None] / h
    c = mixc((0.70, 0.69, 0.64), (0.93, 0.92, 0.88), 0.45 + 0.55 * noise(h, w, 50))
    c = mixc(c, (0.55, 0.50, 0.40), 0.35 * ss(noise(h, w, 70), 0.66, 1.0) + 0.25 * np.broadcast_to(ss(y, 0.8, 1.0), (h, w)))
    put("paper", c, 0.2 * noise(h, w, 14))
    for name, lit in (("chochin", True), ("chochin_old", False)):              # paper lantern, unrolled: ribs, a black band at both ends, the text on the front
        h, w = size(name)
        y = np.arange(h)[:, None] / h
        rib = (np.arange(h)[:, None] % 16) / 16.0
        c = mixc((0.80, 0.74, 0.62), (0.95, 0.90, 0.78), noise(h, w, 60))
        c = mixc(c, (0.42, 0.34, 0.24), np.broadcast_to(1 - ss(np.minimum(rib, 1 - rib), 0.02, 0.16), (h, w)) * 0.8)
        t = text_mask(w, h, ["御神燈"], KLEE, 74, w * 0.5, 36, gap=1.12, blur=0.8)
        c = mixc(c, (0.045, 0.035, 0.030), 0.95 * t)
        c = mixc(c, (0.030, 0.026, 0.024), np.broadcast_to(((y < 0.075) | (y > 0.925)) * 1.0, (h, w)))
        if not lit:                                                          # the other one: grey, stained, torn open on one side
            c = mixc(c * 0.62, (0.26, 0.22, 0.16), 0.55 * ss(noise(h, w, 60), 0.45, 0.95))
            X, Y = np.meshgrid(np.arange(w), np.arange(h))
            d = np.hypot((X - 0.80 * w) / 34.0, (Y - 0.52 * h) / 62.0) + 0.7 * (noise(h, w, 16) - 0.5)
            c = mixc(c, (0.030, 0.025, 0.020), 1 - ss(d, 0.90, 1.0))
        put(name, c, 0.5 * np.broadcast_to(np.sin(np.pi * rib), (h, w)))
    h, w = size("gaku")                                                      # the name board between the beams: black lacquer gone dull, gold letters
    c = mixc((0.050, 0.044, 0.038), (0.110, 0.092, 0.074), noise(h, w, 10, (1.0, 0.08)))
    X, Y = np.meshgrid(np.arange(w), np.arange(h))
    e = np.minimum(np.minimum(X, w - 1 - X), np.minimum(Y, h - 1 - Y))
    c = mixc(c, (0.46, 0.35, 0.16), 0.85 * ((e < 15) & (e > 2)))
    t = text_mask(w, h, ["愛宕神社"], SERIF, 62, w * 0.5, 24, gap=1.08)
    wear = 0.55 + 0.45 * ss(noise(h, w, 9), 0.18, 0.5)
    c = mixc(c, (0.66, 0.52, 0.25), 0.95 * t * wear)
    put("gaku", c, 0.8 * t + 0.9 * (e < 15))
    h, w = size("koshin")                                                    # front of the wayside stone: letters cut deep, dark in the cuts
    c, hg = granite(h, w, (0.215, 0.212, 0.195), (0.470, 0.462, 0.430))
    y = 1 - np.arange(h)[:, None] / h
    t = text_mask(w, h, ["庚申塔"], SERIF, 84, w * 0.5, 26, gap=1.10, blur=1.0)
    c = mixc(c, (0.060, 0.058, 0.048), 0.82 * t)
    c, hg = lichen(c, hg - 1.8 * t, 0.62, 9, 9, 26)
    c, hg = mossy(c, hg, np.broadcast_to(0.70 * np.exp(-y / 0.16), (h, w)) + 0.12 * noise(h, w, 50) + 0.16 * t)
    put("koshin", c, hg)
    h, w = size("hono")                                                      # front board of the offertory box
    c, hg = wood(256, 2048)
    c, hg = c[0:128, 300:300 + w].repeat(2, 0)[:h] * 0.86, hg[0:128, 300:300 + w].repeat(2, 0)[:h]
    t = text_mask(w, h, ["納奉"[::-1]], SERIF, 104, 18, 22, gap=1.10, vertical=False)
    put("hono", mixc(c, (0.040, 0.032, 0.026), 0.85 * t), hg - 1.2 * t)
    h, w = size("bib")                                                       # red cotton bleached to pink on the folds
    f = noise(h, w, 26, (1.0, 0.18))
    c = mixc((0.330, 0.045, 0.040), (0.640, 0.250, 0.215), f)
    put("bib", mixc(c, (0.20, 0.10, 0.07), 0.45 * ss(noise(h, w, 40), 0.6, 1.0)), f)
    h, w = size("metal")                                                     # galvanised pipe with rust at the joints
    r = ss(noise(h, w, 24), 0.62, 0.86)
    put("metal", mixc(mixc((0.40, 0.41, 0.41), (0.62, 0.63, 0.62), noise(h, w, 30)), (0.26, 0.13, 0.070), r), 0.3 * r)
    h, w = size("brass")
    put("brass", mixc((0.130, 0.105, 0.055), (0.420, 0.330, 0.150), noise(h, w, 22)), 0.2 * noise(h, w, 8))
    h, w = size("face")                                                      # worn stone face: lids, nose and mouth are only shadows by now
    c, hg = granite(h, w, (0.260, 0.255, 0.238), (0.500, 0.492, 0.460))
    X, Y = np.meshgrid((np.arange(w) - w / 2) / 100.0, (np.arange(h) - h / 2) / 80.0)
    dark = np.zeros((h, w))
    for s in (-1, 1):
        ex = (X - s * 0.30) / 0.185
        dark += np.exp(-((Y + 0.10 - 0.07 * ex ** 2) / 0.045) ** 2) * (np.abs(ex) < 1)
        dark += 0.6 * np.exp(-((Y + 0.36 + 0.06 * ex ** 2 * 1.4) / 0.05) ** 2) * (np.abs(ex) < 1.15)
    dark += 0.5 * np.exp(-((np.abs(X) - 0.085) / 0.035) ** 2) * ((Y > -0.15) & (Y < 0.24))
    dark += 0.95 * np.exp(-((Y - 0.47 + 0.10 * (X / 0.2) ** 2) / 0.040) ** 2) * (np.abs(X) < 0.17)
    dark = np.clip(dark, 0, 1) * (0.6 + 0.4 * noise(h, w, 14))
    c = mixc(c, (0.090, 0.088, 0.075), 0.74 * dark)
    c, hg = lichen(c, hg - 1.4 * dark, 0.5, 7, 8, 22)
    put("face", c, hg)
    h, w = size("glow")                                                      # paper behind the lattice doors, a weak bulb low in the middle of the room
    X, Y = np.meshgrid((np.arange(w) - w * 0.46) / (w * 0.42), (np.arange(h) - h * 0.60) / (h * 0.55))
    g = np.exp(-(X ** 2 + Y ** 2) * 0.9) * (0.85 + 0.30 * (noise(h, w, 40) - 0.5))
    put("glow", mixc((0.070, 0.040, 0.020), (0.80, 0.52, 0.26), g), 0.0 * g)
    h, w = size("bellrope")                                                  # the rope to ring with: red, white and a grey that was gold once, twisted
    X, Y = np.meshgrid(np.arange(w), np.arange(h))
    ph = ((Y + X * 0.9) / 107.0) % 1.0
    c = np.where((ph < 0.36)[..., None], (0.44, 0.075, 0.060), np.where((ph < 0.70)[..., None], (0.66, 0.63, 0.56), (0.42, 0.34, 0.19)))
    s3 = (ph * 3) % 1.0
    c = mixc(c * (0.55 + 0.55 * noise(h, w, 18)[..., None]), (0.05, 0.04, 0.035), 0.7 * (1 - ss(np.minimum(s3, 1 - s3), 0.02, 0.18)))
    c = mixc(c, (0.16, 0.13, 0.10), 0.7 * np.broadcast_to(ss(np.arange(h)[:, None] / h, 0.70, 0.95), (h, w)) * 0.7)      # hands
    put("bellrope", c, np.sin(np.pi * s3))
    h, w = size("straw")                                                     # hanging straw ends
    f = noise(h, w, 4, (1.0, 0.03))
    put("straw", mixc((0.150, 0.115, 0.060), (0.600, 0.515, 0.340), f), 1.2 * f)


def main():
    col, hgt = np.zeros((N, N, 3)), np.zeros((N, N))
    for name, fn in (("wood", wood), ("beam", beam), ("paint", paint), ("stone", stone), ("tread", tread), ("riser", riser), ("copper", copper), ("rope", rope)):
        y, h = ROWS[name]
        col[y:y + h], hgt[y:y + h] = fn(h, N)
    cells(col, hgt)
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray((np.clip(col, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, "Nature_ShrineAtlas_Color.png"), optimize=True)
    hs = np.asarray(Image.fromarray(hgt.astype(np.float32)).resize((N // 2, N // 2), Image.BOX))
    dy, dx = np.gradient(hs)
    n = np.stack([-dx * 1.15, dy * 1.15, np.ones_like(hs)], -1)
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    Image.fromarray(((n * 0.5 + 0.5) * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, "Nature_ShrineAtlas_Normal.png"), optimize=True)
    for name, (y, h) in ROWS.items():
        print("%-8s mean %.3f" % (name, col[y:y + h].mean()))
    print("nature_shrine_textures: written", OUT)


if __name__ == "__main__":
    main()
