"""finish.py - what the small parts of the houses are made of: relief, gloss, tone and the order in which a surface wears, one square per finish (owner: buildings, P0).

Bldg_Finish_Relief and Bldg_Finish_Tone are sheets of 4 x 4 squares, in the order of core.FINISHES from the top left. Unity cuts them into a texture array (IwImportRules), so every
square tiles by itself and has its own small versions. The shader Iwatsuki/House Part reads them by the metres of a face: u along its longest side (grain, draw lines, brush), v across.
  Relief: R, G = slope along u and v (0.5 = flat), B = height (dirt stays in what is low), A = gloss (0.5 = the gloss of the paint)
  Tone:   RGB = tone (0.5 = the colour of the paint), A = order of wear: evenly spread from 0 to 1, the places with the lowest numbers go first
Drawn for what a screen shows at 1 to 4 m: marks of 4 to 60 mm carry the picture, finer ones only the gloss. The mean tone of every square is 1, so that from far away only the paint is left.
"""
import os

import numpy as np
from PIL import Image

from bldg_tex.common import TEX, log

N, GRID = 512, 4
# finish: metres of one square. The shader gets these through Bldg_Parts_Table (core.write_parts)
SIZE = {"alu": 0.5, "alu_bronze": 0.5, "steel_paint": 1.0, "galvanised": 0.5, "rust": 0.5, "plastic": 1.0, "rubber": 0.5, "wood": 1.0, "wood_paint": 1.0, "concrete": 1.0,
        "render": 1.0, "ceramic": 0.5, "cloth": 0.5, "paper": 0.5, "earth": 0.25, "leaf": 0.25}


# ------------------------------------------------------------------------------------------------ periodic noise
KY, KX = np.meshgrid(np.fft.fftfreq(N) * N, np.fft.fftfreq(N) * N, indexing="ij")


def grain(r, wu, wv=None, size=1.0, low=0.0):
    """Soft periodic noise, mean 0, deviation 1. wu, wv: size of its marks along u and v in millimetres; low > 0 takes out waves longer than low x the marks."""
    wv = wv or wu; cu, cv = size * 1000 / wu / 2.2, size * 1000 / wv / 2.2; q = (KX / cu) ** 2 + (KY / cv) ** 2; s = np.exp(-q)
    if low:
        s *= 1 - np.exp(-q * low * low)
    s[0, 0] = 0; a = np.fft.ifft2(np.fft.fft2(r.standard_normal((N, N))) * s).real; return a / max(a.std(), 1e-9)


def layers(r, wu, wv=None, size=1.0, n=4, gain=0.55):
    """Several sizes of grain on each other, each half as large."""
    a = sum(gain ** i * grain(r, wu / 2 ** i, (wv or wu) / 2 ** i, size) for i in range(n)); return (a - a.mean()) / a.std()


def rank(a):
    """The same picture with its values spread evenly from 0 to 1."""
    o = np.empty(a.size); o[np.argsort(a, axis=None, kind="stable")] = (np.arange(a.size) + 0.5) / a.size; return o.reshape(a.shape)


def cells(r, count, stretch=1.0):
    """Nearest and second nearest of `count` points on the periodic square: (number of the cell, distance to its border in shares of the square)."""
    p = r.random((count, 2)); u, v = np.meshgrid((np.arange(N) + 0.5) / N, (np.arange(N) + 0.5) / N); best = np.full((N, N), 9.0); second = best.copy(); who = np.zeros((N, N), int)
    for k in range(count):
        du = np.abs(u - p[k, 0]); dv = np.abs(v - p[k, 1]); d = np.hypot(np.minimum(du, 1 - du) / stretch, np.minimum(dv, 1 - dv)); m = d < best; second = np.where(m, best, np.minimum(second, d)); best = np.where(m, d, best); who[m] = k
    return who, (second - best) / 2


def spots(r, count, lo, hi, size, stretch=1.0, power=2.0):
    """Round marks of lo to hi millimetres, 0 outside, 1 in the middle."""
    a = np.zeros((N, N)); c = np.arange(N) + 0.5
    for _ in range(count):
        d = (lo + (hi - lo) * r.random() ** power) / 2 / 1000 / size * N; x, y = r.random(2) * N; w = int(d * stretch) + 2
        iu, iv = np.arange(int(x) - w, int(x) + w + 1), np.arange(int(y) - w, int(y) + w + 1); q = 1 - ((iu + 0.5 - x) / (d * stretch))[None, :] ** 2 - ((iv + 0.5 - y) / d)[:, None] ** 2
        s = np.ix_(iv % N, iu % N); a[s] = np.maximum(a[s], np.clip(q, 0, 1))
    return a


def soft(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


# ------------------------------------------------------------------------------------------------ one square
def pack(name, h, gloss, tone, order, strength=1.0):
    """h: height in millimetres, gloss: 1 = as the paint, tone: 1 = as the paint (grey or RGB), order: any field, low goes first."""
    size = SIZE[name]; step = size * 1000 / N; sl = [(np.roll(h, -1, k) - np.roll(h, 1, k)) / (2 * step) * strength for k in (1, 0)]
    # picture rows run down, v runs up. The sheet stores the slope of the surface normal: minus the slope of the height
    nx, ny = -sl[0], sl[1]; l = np.sqrt(nx * nx + ny * ny + 1); nx, ny = nx / l, ny / l; hh = (h - h.mean()) / max(h.std(), 1e-6)
    tone = np.repeat(tone[..., None], 3, -1) if tone.ndim == 2 else tone; tone = tone / tone.mean((0, 1)); gloss = np.clip(gloss, 0, 2)
    return np.stack([nx * 0.5 + 0.5, ny * 0.5 + 0.5, np.clip(0.5 + hh / 6, 0, 1), gloss * 0.5], -1), np.concatenate([np.clip(tone * 0.5, 0, 1), rank(order)[..., None]], -1)


def alu(r, name="alu", lines=1.0, clouds=0.05):
    s = SIZE[name]; draw = 0.7 * grain(r, 900, 0.9, s) + 0.7 * grain(r, 700, 4, s) + 0.5 * grain(r, 900, 12, s); oxide = layers(r, 60, 26, s, 4); pits = spots(r, 260, 0.8, 3.0, s)
    fog = soft(oxide, -0.8, 2.6); h = 0.012 * draw * lines - 0.05 * pits; gloss = 1.06 + 0.07 * draw - 0.26 * fog - 0.5 * pits
    return pack(name, h, gloss, 1 + 0.014 * draw * lines + clouds * fog - 0.16 * pits, -oxide - 0.9 * pits - 0.25 * draw)


def alu_bronze(r):
    return alu(r, "alu_bronze", 0.8, 0.10)


def steel_paint(r):
    s = SIZE["steel_paint"]; peel = grain(r, 7, 7, s, 0.5); wave = layers(r, 90, 60, s, 3); cl = layers(r, 130, 80, s, 3); fine = layers(r, 16, 11, s, 4, 0.6); chips = spots(r, 420, 2.5, 14, s, 1.25, 3)
    # paint lets go in flakes that gather in families: large clouds decide where, a sharp fine field decides the outline
    order = -(0.9 * cl + 1.0 * fine + 1.6 * chips * soft(cl, -0.6, 1.2)); o = rank(order); blister = soft(o, 0.10, 0.03) - 1.4 * soft(o, 0.035, 0.028); runs = grain(r, 500, 9, s)
    h = 0.03 * peel + 0.05 * wave + 0.20 * blister + 0.012 * runs; return pack("steel_paint", h, 1.0 + 0.07 * wave - 0.05 * runs - 0.25 * soft(o, 0.16, 0.05), 1 + 0.016 * wave + 0.010 * runs - 0.05 * soft(o, 0.12, 0.04), order)


def galvanised(r):
    s = SIZE["galvanised"]; who, _ = cells(r, 900, 1.3); t = r.standard_normal(900)[who]; who2, _ = cells(r, 2600, 1.5); t2 = r.standard_normal(2600)[who2]; tilt = r.standard_normal((2, 900))
    v, u = np.mgrid[0:N, 0:N] * (s * 1000 / N); h = 0.0022 * (tilt[0][who] * ((u * 3) % 9 - 4.5) + tilt[1][who] * ((v * 3) % 9 - 4.5)) * 0 + 0.02 * grain(r, 22, 22, s); fog = layers(r, 45, 32, s, 4)
    f = soft(fog, 0.1, 1.7); return pack("galvanised", h, 1 + 0.20 * t + 0.10 * t2 - 0.5 * f, 1 + 0.055 * t * (1 - 0.6 * f) + 0.02 * t2 + 0.07 * f, -fog - 0.25 * t2)


def rust(r):
    s = SIZE["rust"]; a = layers(r, 38, 30, s, 5, 0.62); b = layers(r, 12, 12, s, 3); c = layers(r, 90, 60, s, 3); flake = soft(a, 0.4, 0.7); h = 0.18 * a + 0.12 * b + 0.25 * flake; k = 0.5 + 0.5 * np.tanh(0.8 * c + 0.5 * b)
    dark, light = np.array([0.30, 0.17, 0.12]), np.array([0.66, 0.36, 0.17]); tone = (dark + (light - dark) * k[..., None]) * (1 + 0.10 * b + 0.10 * a)[..., None]; g = tone / tone.mean((0, 1)); return pack("rust", h, 1 + 0.2 * a - 0.3 * flake, g, -a)


def plastic(r):
    s = SIZE["plastic"]; sink = layers(r, 140, 60, s, 2); chalk = layers(r, 260, 90, s, 3, 0.4); scr = np.zeros((N, N))
    for _ in range(26):
        x, y, a, l = r.random() * N, r.random() * N, r.normal(0, 0.5), r.uniform(20, 110); t = np.linspace(0, 1, int(l * 2)); iu = (x + np.cos(a) * l * t).astype(int) % N; iv = (y + np.sin(a) * l * t + 3 * np.sin(t * 3)).astype(int) % N; scr[iv, iu] = np.maximum(scr[iv, iu], np.sin(np.pi * t) * r.uniform(0.3, 1))
    scr = np.fft.ifft2(np.fft.fft2(scr) * np.exp(-(KX ** 2 + KY ** 2) / 150 ** 2)).real; f = soft(chalk, -0.6, 2.6)
    return pack("plastic", 0.05 * sink - 0.03 * scr, 1.06 - 0.35 * f - 0.35 * scr, 1 + 0.028 * f + 0.010 * sink + 0.05 * scr, -chalk - 0.4 * scr)


def rubber(r):
    s = SIZE["rubber"]; a = layers(r, 30, 24, s, 3); f = grain(r, 2.2, 2.2, s); return pack("rubber", 0.02 * f + 0.03 * a, 1 + 0.12 * a, 1 + 0.05 * a + 0.03 * f, -a - 0.3 * f)


def _wood(r, s, bands=1.0, knots=2):
    """Year rings cut lengthwise: (dark late wood 0..1, fibres, long cracks). Straight grain with a slow drift; the rings stand close at one side of a board and wide at the other."""
    v, u = np.mgrid[0:N, 0:N] / N; drift = 0.020 * grain(r, 700, 200, s) + 0.0045 * grain(r, 420, 40, s) + 0.0012 * grain(r, 160, 14, s); pull = np.zeros((N, N)); eye = np.zeros((N, N))
    for _ in range(knots):
        x, y, w = r.random(), r.random(), r.uniform(0.006, 0.010); du = (u - x + 0.5) % 1 - 0.5; dv = (v - y + 0.5) % 1 - 0.5; q = np.hypot(du / 1.5, dv) / w; pull += np.exp(-(du / (w * 4.5)) ** 2) * np.tanh(dv / w) * w * 1.1 * np.exp(-(dv / (w * 5)) ** 2); eye = np.maximum(eye, soft(q, 1.15, 0.75))
    f = round(34 * bands); wide = 0.45 * np.sin(2 * np.pi * (v * 2 + r.random())) + 0.35 * np.sin(2 * np.pi * (v * 5 + r.random())); phase = f * (v - pull + drift) + wide * 2.2; ring = phase - np.floor(phase); late = soft(ring, 0.15, 0.95) ** 2 * (1 - soft(ring, 0.95, 1.0))
    weight = 0.55 + 0.45 * np.random.default_rng(int(r.integers(1 << 30))).random(4 * f + 40)[np.clip(np.floor(phase).astype(int) + 20, 0, 4 * f + 39)]; fibre = 0.7 * grain(r, 260, 1.8, s) + 0.7 * grain(r, 150, 4, s)
    crack = grain(r, 340, 2.6, s) + 0.6 * grain(r, 600, 60, s); crack = soft(crack, 2.35, 3.0); return np.maximum(late * weight, eye * 1.5), fibre, crack


def wood(r):
    s = SIZE["wood"]; late, fib, crack = _wood(r, s); board = layers(r, 420, 70, s, 3); h = 0.20 * late + 0.05 * fib - 0.9 * crack
    v = 1 - 0.27 * late + 0.055 * fib + 0.05 * board - 0.42 * crack; tone = np.stack([v * (1 + 0.03 * late), v, v * (1 - 0.06 * late)], -1); return pack("wood", h, 1 + 0.12 * late - 0.5 * crack, tone, -0.9 * board - 0.5 * fib + 0.7 * late - 1.0 * crack)


def wood_paint(r):
    s = SIZE["wood_paint"]; late, fib, crack = _wood(r, s, 0.8, 1); brush = 0.6 * grain(r, 420, 3.4, s) + 0.6 * grain(r, 300, 9, s); cl = layers(r, 260, 90, s, 3); shape = layers(r, 95, 7, s, 4, 0.65)
    order = -(0.8 * cl + 1.15 * shape + 2.2 * crack + 0.25 * fib); o = rank(order); lift = soft(o, 0.13, 0.05) - 1.3 * soft(o, 0.05, 0.04); h = 0.035 * brush + 0.05 * late + 0.30 * lift - 0.5 * crack
    return pack("wood_paint", h, 1 + 0.10 * brush - 0.3 * soft(o, 0.2, 0.06) - 0.4 * crack, 1 + 0.022 * brush + 0.02 * cl - 0.30 * crack, order)


def concrete(r):
    s = SIZE["concrete"]; sand = grain(r, 2.6, 2.6, s, 0.4); lump = layers(r, 26, 26, s, 3); cloud = layers(r, 260, 200, s, 4, 0.6); pores = spots(r, 300, 2.0, 9.0, s, 1.0, 3.5); h = 0.10 * sand + 0.10 * lump - 1.5 * pores
    return pack("concrete", h, 1 + 0.12 * cloud - 0.5 * pores, 1 + 0.035 * sand + 0.045 * cloud + 0.020 * lump - 0.38 * pores, -cloud - 0.35 * lump - 0.3 * sand)


def render(r):
    s = SIZE["render"]; g = grain(r, 4.0, 4.0, s, 0.45); g2 = grain(r, 9, 9, s, 0.5); cloud = layers(r, 300, 260, s, 3); return pack("render", 0.28 * g + 0.22 * g2, 1 + 0.05 * g, 1 + 0.035 * g + 0.03 * g2 + 0.03 * cloud, -cloud - 0.3 * g2)


def ceramic(r):
    s = SIZE["ceramic"]; wave = layers(r, 70, 50, s, 2); who, edge = cells(r, 260); craze = soft(edge, 0.0022, 0.0006); freck = spots(r, 160, 0.7, 2.4, s); return pack("ceramic", 0.05 * wave - 0.006 * craze, 1.03 - 0.03 * craze - 0.15 * freck, 1 + 0.025 * wave - 0.016 * craze - 0.22 * freck, -wave - craze)


def cloth(r):
    s = SIZE["cloth"]; v, u = np.mgrid[0:N, 0:N] / N; fold = layers(r, 60, 150, s, 3, 0.45); small = layers(r, 26, 22, s, 3); w = np.sin(2 * np.pi * u * 128) * np.sin(2 * np.pi * v * 128)
    return pack("cloth", 1.0 * fold + 0.14 * small + 0.04 * w, 1 + 0.05 * w, 1 + 0.035 * fold + 0.015 * small + 0.02 * w, -fold)


def paper(r):
    s = SIZE["paper"]; f = 0.6 * grain(r, 9, 1.2, s) + 0.6 * grain(r, 1.2, 9, s); c = layers(r, 120, 90, s, 4); return pack("paper", 0.02 * f + 0.25 * c, 1 + 0.05 * f, 1 + 0.012 * f + 0.025 * c, -c)


def earth(r):
    s = SIZE["earth"]; who, e = cells(r, 900); t = r.standard_normal(900)[who]; lump = np.sqrt(np.clip(e * 60, 0, 1)); a = layers(r, 30, 30, s, 4); bits = spots(r, 90, 1.5, 5, s); v = 1 + 0.16 * t * lump - 0.42 * (1 - lump) + 0.08 * a + 0.55 * bits
    return pack("earth", 1.6 * lump + 0.5 * a, 1 + 0.1 * a, np.stack([v * 1.0, v * 0.985, v * (0.96 - 0.05 * bits)], -1), a)


def leaf(r):
    """Small leaves lying over each other, from the lowest to the top one."""
    s = SIZE["leaf"]; v, u = np.mgrid[0:N, 0:N] + 0.5; tone = np.full((N, N, 3), 0.30); h = np.zeros((N, N)); gl = np.full((N, N), 0.4); k = N / (s * 1000)
    n = 1300
    for i in range(n):
        x, y, a, l = r.random() * N, r.random() * N, r.random() * 2 * np.pi, r.uniform(15, 27) * k; w = l * r.uniform(0.40, 0.55); w2 = int(l * 0.62); iu, iv = np.arange(int(x) - w2, int(x) + w2 + 1), np.arange(int(y) - w2, int(y) + w2 + 1); du, dv = np.meshgrid(iu + 0.5 - x, iv + 0.5 - y)
        p, q = (du * np.cos(a) + dv * np.sin(a)) / l + 0.5, (-du * np.sin(a) + dv * np.cos(a)) / w; edge = np.sin(np.pi * np.clip(p, 0, 1)) ** 0.75 * (1.1 - 0.35 * p) * 0.55; m = (p > 0) & (p < 1) & (np.abs(q) < edge); up = i / n
        mid = np.exp(-(np.abs(q) * w / k / 0.55) ** 2); vein = np.exp(-(((p * 7 + np.abs(q) * 2.2) % 1 - 0.5) / 0.10) ** 2) * 0.35; g = (0.50 + 0.62 * soft(up, 0.45, 1.0)) * (1 + r.normal(0, 0.09)); hue = r.normal(0, 0.05); body = g * (1 + 0.20 * mid + 0.10 * vein - 0.35 * soft(np.abs(q) / np.maximum(edge, 1e-3), 0.8, 1.0))
        S = np.ix_(iv % N, iu % N); T = tone[S]; T[m] = np.stack([body * (1.02 + hue), body, body * (0.90 - hue)], -1)[m]; tone[S] = T; H = h[S]; H[m] = (6 * up + 1.7 * (1 - (q / 0.55) ** 2) - 0.6 * mid - 1.6 * (p - 0.4) ** 2 * 4)[m]; h[S] = H; G = gl[S]; G[m] = (0.95 + 0.25 * up); gl[S] = G
    return pack("leaf", h, gl, tone, -h + 2 * grain(r, 30, 30, s), 0.55)


def tex_finish():
    from importlib import import_module
    import re
    core = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "blender", "bldg", "core.py"), encoding="utf-8").read()      # its order is the order of the squares (core itself needs Blender)
    names = re.findall(r'"(\w+)"', re.search(r"^FINISHES = \(([^)]*)\)", core, re.M).group(1)); assert len(names) == GRID * GRID and set(names) == set(SIZE), names
    me = import_module("bldg_tex.finish"); sheet = np.zeros((2, GRID * N, GRID * N, 4))
    for k, n in enumerate(names):
        a = getattr(me, n)(np.random.default_rng(9000 + k)); y, x = k // GRID * N, k % GRID * N
        for i in (0, 1):
            sheet[i, y:y + N, x:x + N] = a[i]
        log("finish %-12s slope %.3f, gloss %.2f..%.2f, tone %.2f..%.2f" % (n, np.hypot(a[0][..., 0] * 2 - 1, a[0][..., 1] * 2 - 1).mean(), *np.percentile(a[0][..., 3] * 2, (2, 98)), *np.percentile(a[1][..., 1] * 2, (2, 98))))
    d = os.path.join(TEX, "Bldg_Finish"); os.makedirs(d, exist_ok=True)
    for i, kind in enumerate(("Relief", "Tone")):
        Image.fromarray(np.clip(sheet[i] * 255 + 0.5, 0, 255).astype(np.uint8), "RGBA").save(os.path.join(d, "Bldg_Finish_%s.png" % kind), optimize=True)


ALL = [tex_finish]
