#!/usr/bin/env python3
"""shell_surfaces.py - the pictures of the two station shells (shell_kit.MATS names them), own drawing with fixed seeds, no photo:

    /home/user/bpyvenv/bin/python Tools/world/station/shell_surfaces.py [--only hall,deck] [--sheet /tmp/sheet.png]

Writes to Assets/Iwatsuki/Station/Art; colours measured on photographs (research/F6_F9_F11 4.3, 4.6), drawn a little lighter than measured because light and the look darken them:
    T_ShellUp     3.6 m, four upright metal panels of 0.9 m, one level joint         T_ShellLevel  3.6 m, 2 x 6 level panels of 1.8 x 0.6 m
    T_ShellHall   3.6 m from the floor up: steel skirting, dark dado to 1.0 m, cream panels 1.8 x 1.1 m; alpha = smoothness
    T_ShellStrip  1.2 m, eight ceiling strips of 0.15 m                              T_ShellBlock  1 m, 5 x 5 glass blocks
    T_ShellRoof   2 m, metal roof in the form of tiles, u along the eaves            T_ShellTrim   4 m of every plain paint, one row each (shell_kit.TRIMS), and below
    them 4 m of painted steel in eight bands: lower half clean, upper half rusty      T_ShellLit    downlights, windows from outside and inside, rooms, with T_ShellLit_Emission
"""
import argparse
import os
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, gaussian_filter1d

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import shell_kit as K  # noqa: E402

OUT = os.path.join(K.REPO, K.ART)


def rng(s):
    return np.random.default_rng(s)


def field(h, w, ch, cw, seed, octaves=4, gain=0.5):
    """Tiling noise, about -1..1; ch x cw cells over the picture."""
    r = rng(seed); acc = np.zeros((h, w)); amp, tot = 1.0, 0.0
    for _ in range(octaves):
        ch, cw = min(ch, h // 2), min(cw, w // 2); g = r.random((ch, cw)) * 2 - 1; y = np.arange(h) * ch / h; x = np.arange(w) * cw / w; i, j = y.astype(int), x.astype(int); f, e = y - i, x - j; f = (f * f * (3 - 2 * f))[:, None]; e = (e * e * (3 - 2 * e))[None]
        a = g[np.ix_(i, j)] * (1 - e) + g[np.ix_(i, (j + 1) % cw)] * e; b = g[np.ix_((i + 1) % ch, j)] * (1 - e) + g[np.ix_((i + 1) % ch, (j + 1) % cw)] * e; acc += amp * (a * (1 - f) + b * f); tot += amp; amp *= gain; ch *= 2; cw *= 2
    return np.clip(acc / tot * 1.9, -1, 1)


def clip(a, lo=0.0, hi=1.0):
    return np.clip(a, lo, hi)


def blur(a, s):
    return gaussian_filter(a, s, mode="wrap")


HALF = {"T_ShellHall_Normal", "T_ShellLevel_Normal", "T_ShellUp_Normal", "T_ShellLit_Color"}      # half as fine as drawn: 7 mm per pixel carries a joint of 10 mm, and a station stays within 4 MB


def save(name, rgb, alpha=None):
    a = clip(rgb if rgb.ndim == 3 else np.dstack([rgb] * 3)); a = np.dstack([a, clip(alpha)]) if alpha is not None else a
    if name in HALF:
        h, w, c = a.shape; a = a.reshape(h // 2, 2, w // 2, 2, c).mean((1, 3))
        if name.endswith("_Normal"):
            n = a * 2 - 1; a = n / np.linalg.norm(n, axis=2, keepdims=True) * 0.5 + 0.5
    Image.fromarray((a * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, name + ".png"), optimize=True)


def normal(name, h, k=1.0, tx=0.0, ty=0.0):
    """h: height in px, picture's top row first; green = up."""
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5 * k + tx; dy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) * 0.5 * k + ty; n = np.dstack([-dx, -dy, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True); save(name, n * 0.5 + 0.5)


def col(c, k):
    return np.dstack([k * q / 255.0 for q in c])


def streaks(h, w, seed, cells, soft=1.0, long=0.5):
    """Runs of dirty water: columns of random strength that start at random heights and fade downwards (tiling)."""
    r = rng(seed); out = np.zeros((h, w)); y = np.arange(h)
    for _ in range(cells):
        x, y0, L, s, b = r.integers(w), r.integers(h), r.uniform(0.3, 1) * long * h, r.uniform(0.6, 2.2) * soft, r.uniform(0.35, 1); d = (y - y0) % h; f = clip(1 - d / L) ** 1.3 * np.clip(d / (0.02 * h), 0, 1); e = np.arange(w) - x; e = (e + w // 2) % w - w // 2; out = np.maximum(out, b * f[:, None] * np.exp(-(e / s) ** 2)[None])
    return out


def up():
    n = 1024; m = 3.6; yy, xx = np.mgrid[0:n, 0:n]; x = (xx + 0.5) / n * m; v = m - (yy + 0.5) / n * m; r = rng(5); p = (x / 0.9).astype(int); fx = x % 0.9; edge = np.minimum(fx, 0.9 - fx); jv = 1.2; row = (v > jv).astype(int); ej = np.minimum(np.abs(v - jv), 1)
    tone = r.uniform(-1, 1, (2, 4))[row, p]; big = field(n, n, 3, 3, 6); fine = field(n, n, 90, 90, 7, 2); cloud = field(n, n, 6, 22, 8)
    a = 0.985 + 0.010 * tone + 0.010 * big + 0.005 * fine - 0.020 * clip(cloud); run = blur(streaks(n, n, 9, 60, 2.0, 0.55), 0.8); a -= 0.055 * run
    groove = clip(1 - edge / 0.0065); lap = clip(1 - ej / 0.005); a *= 1 - 0.60 * clip(groove * 1.6); a *= 1 - 0.40 * lap; near = np.exp(-(edge / 0.03) ** 2); a -= 0.030 * near * (0.6 + 0.4 * field(n, n, 14, 4, 10)); below = clip(1 - (jv - v) / 0.22) * (v < jv); a -= 0.030 * below * clip(field(n, n, 2, 60, 11) + 0.3)
    rgb = col((0xe2, 0xe2, 0xe1), a); rgb = rgb * (1 - 0.35 * run[..., None] * (1 - np.array([0.97, 0.93, 0.86]))); save("T_ShellUp_Color", rgb)
    h = -2.2 * clip(1 - edge / 0.008) - 1.2 * clip(1 - ej / 0.006) + 0.9 * np.exp(-((edge - 0.02) / 0.012) ** 2); wav = blur(field(n, n, 4, 8, 12, 2), 6) * 1.6; tilt = r.uniform(-1, 1, (2, 2, 4)) * 0.010; normal("T_ShellUp_Normal", blur(h, 0.6) + wav, 1.0, tilt[0][row, p], tilt[1][row, p])


def level():
    n = 1024; m = 3.6; yy, xx = np.mgrid[0:n, 0:n]; x = (xx + 0.5) / n * m; v = m - (yy + 0.5) / n * m; r = rng(15); p = (x / 1.8).astype(int); q = (v / 0.6).astype(int); fx, fv = x % 1.8, v % 0.6; eu, ev = np.minimum(fx, 1.8 - fx), np.minimum(fv, 0.6 - fv); e = np.minimum(eu, ev)
    tone = r.uniform(-1, 1, (6, 2))[q, p]; big = field(n, n, 3, 3, 16); fine = field(n, n, 90, 90, 17, 2); run = blur(streaks(n, n, 18, 90, 1.8, 0.35), 0.8)
    a = 0.985 + 0.014 * tone + 0.012 * big + 0.005 * fine - 0.075 * run; joint = clip(1.7 * (1 - e / 0.0062)); a *= 1 - 0.62 * joint; top = clip(1 - (0.6 - fv) / 0.10); a -= 0.045 * top * clip(field(n, n, 6, 70, 19) + 0.25); a -= 0.02 * clip(1 - e / 0.05)
    rgb = col((0xe6, 0xe3, 0xd9), a) * (1 - 0.5 * run[..., None] * (1 - np.array([0.96, 0.90, 0.80]))); save("T_ShellLevel_Color", rgb); h = -2.4 * clip(1 - e / 0.0075) + 0.8 * np.exp(-((e - 0.018) / 0.01) ** 2); tilt = r.uniform(-1, 1, (2, 6, 2)) * 0.012; normal("T_ShellLevel_Normal", blur(h, 0.6) + blur(field(n, n, 5, 5, 20, 2), 8) * 1.8, 1.0, tilt[0][q, p], tilt[1][q, p])


def hall():
    n = 1024; m = 3.6; yy, xx = np.mgrid[0:n, 0:n]; x = (xx + 0.5) / n * m; v = m - (yy + 0.5) / n * m; r = rng(25); P = m / 2; p = (x / P).astype(int); fx = x % P; eu = np.minimum(fx, P - fx); d0, d1 = 0.15, 1.0; hh = 1.1; q = clip((v - d1) / hh, 0, 2.999).astype(int); fv = (v - d1) % hh; e = np.minimum(eu, np.minimum(fv, hh - fv))
    big = field(n, n, 3, 3, 26); mid = field(n, n, 24, 24, 27); fine = field(n, n, 120, 120, 28, 2); tone = r.uniform(-1, 1, (4, 2))[q, p]
    # cream panels: enamelled boards with a dark open joint; hands just above the dado, a shade of dust under the ceiling
    a = 0.985 + 0.012 * tone + 0.012 * big + 0.006 * mid; hands = np.exp(-((v - 1.20) / 0.20) ** 2) * clip(field(n, n, 10, 14, 29) + 0.15); a -= 0.060 * hands; a -= 0.03 * clip((v - 2.7) / 0.5) * clip(field(n, n, 2, 40, 30) + 0.4); j = clip(1.7 * (1 - e / 0.0060)); a *= 1 - 0.42 * j
    cream = col((0xf0, 0xe6, 0xd3), a); sm = 0.60 + 0.05 * tone - 0.16 * hands - 0.35 * j; h = -2.0 * clip(1 - e / 0.007) + 0.7 * np.exp(-((e - 0.016) / 0.009) ** 2)
    # dado: dark boards in the same grid, scuffs of bags and shoes, a steel bead on top
    dt = r.uniform(-1, 1, 2)[p]; k = 0.97 + 0.035 * dt + 0.05 * big + 0.03 * mid; sc = np.zeros((n, n))
    for _ in range(90):
        y0 = int(n * (1 - r.triangular(0.18, 0.32, 0.95) / m)); x0 = r.integers(n); L = int(r.uniform(8, 90)); s = r.uniform(-0.25, 0.25); t = np.arange(L); sc[np.clip((y0 + t * s).astype(int), 0, n - 1), (x0 + t) % n] = np.maximum(sc[np.clip((y0 + t * s).astype(int), 0, n - 1), (x0 + t) % n], r.uniform(0.2, 0.9))
    sc = blur(sc, 0.7) * 1.7; dust = clip((0.50 - v) / 0.40) * clip(0.55 + 0.6 * field(n, n, 5, 12, 31)); jd = clip(1.8 * (1 - eu / 0.0055)); da = k * (1 - 0.55 * jd); dado = col((0x63, 0x65, 0x6a), da); dado = dado * (1 - 0.30 * dust[..., None]) + np.array([0.30, 0.285, 0.26]) * 0.30 * dust[..., None] * 1.15; dado = dado + 0.16 * sc[..., None]; bump = field(n, n, 70, 160, 32, 2); dado *= (1 + 0.035 * bump)[..., None]
    isd = (v >= d0) & (v < d1 - 0.028); bead = (v >= d1 - 0.028) & (v < d1); b = (v - d1 + 0.028) / 0.028; ba = 0.40 + 0.42 * np.exp(-((b - 0.62) / 0.20) ** 2) + 0.03 * fine; sk = v < d0; s = v / d0; hair = blur(field(n, n, 200, 4, 33, 2), 0.3); sa = 0.56 + 0.05 * hair + 0.16 * np.exp(-((s - 0.80) / 0.16) ** 2) - 0.20 * clip(1 - s / 0.35) * clip(0.7 + 0.7 * field(n, n, 3, 20, 34)); kick = clip(field(n, n, 90, 26, 35, 3) - 0.35) * 0.35; sa = sa * (1 - kick)
    rgb = np.where(isd[..., None], dado, cream); rgb = np.where(bead[..., None], col((250, 252, 255), ba), rgb); rgb = np.where(sk[..., None], col((245, 248, 252), sa), rgb); sm = np.where(isd, 0.44 - 0.10 * dust + 0.05 * dt - 0.2 * jd, sm); sm = np.where(bead, 0.62, sm); sm = np.where(sk, 0.60 - 0.3 * kick, sm)
    line = clip(1.6 * (1 - np.abs(v - d0) / 0.006)); rgb *= (1 - 0.7 * line)[..., None]; rgb *= (1 - 0.65 * clip(1 - v / 0.010))[..., None]; save("T_ShellHall_Color", rgb, sm)
    h = np.where(v < d1 - 0.028, np.where(sk, 0.02 * hair, -1.6 * clip(1 - eu / 0.0065) + 0.12 * bump), h); tilt = r.uniform(-1, 1, (2, 4, 2)); ty = np.where(bead, (0.5 - b) * 1.0, np.where(sk, (0.55 - s) * 0.16, 0.012 * tilt[1][q, p])); normal("T_ShellHall_Normal", blur(h, 0.6), 1.0, np.where(sk | bead, 0, 0.012 * tilt[0][q, p]), ty)


def strip():
    n = 512; m = 1.2; yy, xx = np.mgrid[0:n, 0:n]; v = (yy + 0.5) / n * m; r = rng(45); w = 0.15; k = (v / w).astype(int); f = v % w; e = np.minimum(f, w - f); tone = r.uniform(-1, 1, 8)[k]; hair = blur(field(n, n, 120, 3, 46, 2), 0.3); big = field(n, n, 3, 3, 47)
    gap = clip(1.9 * (1 - e / 0.0095)); a = 0.98 + 0.045 * tone + 0.02 * hair + 0.03 * big; rgb = col((0x94, 0x90, 0x8A), a) * (1 - 0.88 * gap)[..., None]; rgb += 0.09 * np.exp(-((e - 0.014) / 0.004) ** 2)[..., None]; save("T_ShellStrip_Color", rgb); normal("T_ShellStrip_Normal", blur(-2.5 * clip(1 - e / 0.012), 0.6) - 1.0 * (np.abs(f - w / 2) / (w / 2)) ** 3, 1.0)


def blockwall():
    n = 512; m = 1.0; yy, xx = np.mgrid[0:n, 0:n]; x = (xx + 0.5) / n * m; v = m - (yy + 0.5) / n * m; r = rng(55); c = 0.2; p, q = (x / c).astype(int), (v / c).astype(int); fx, fv = x % c - c / 2, v % c - c / 2; e = c / 2 - np.maximum(np.abs(fx), np.abs(fv)); tone = r.uniform(-1, 1, (5, 5))[q, p]
    mortar = clip(1.8 * (1 - e / 0.0075)); u2, v2 = fx / 0.09, fv / 0.09; rd = np.sqrt(u2 ** 2 + v2 ** 2); wave = np.sin(fx * 95 + 1.7 * np.sin(fv * 60 + p)) * np.sin(fv * 85 + 1.5 * np.sin(fx * 50 + q)); rim = np.exp(-((e - 0.022) / 0.008) ** 2)
    a = 0.60 + 0.05 * tone + 0.10 * wave + 0.16 * clip(1 - rd) - 0.20 * rim + 0.12 * np.exp(-((e - 0.012) / 0.004) ** 2) * clip(0.5 + 2.0 * v2); rgb = np.dstack([a * 0.91, a * 0.985, a * 0.99]); mo = 0.72 + 0.05 * field(n, n, 30, 30, 56); rgb = rgb * (1 - mortar[..., None]) + np.dstack([mo, mo * 0.985, mo * 0.95]) * mortar[..., None]; save("T_ShellBlock_Color", rgb)
    normal("T_ShellBlock_Normal", blur(-4.0 * mortar + 3.0 * clip(e / 0.02) + 1.4 * wave * clip((e - 0.02) / 0.02), 0.8), 0.8)


def roof():
    n = 512; m = 2.0; yy, xx = np.mgrid[0:n, 0:n]; x = (xx + 0.5) / n * m; v = m - (yy + 0.5) / n * m; r = rng(65); cw, ch = 0.25, 0.25; p, q = (x / cw).astype(int), (v / ch).astype(int); fx, fv = (x % cw) / cw, (v % ch) / ch; tone = r.uniform(-1, 1, (8, 8))[q, p]
    prof = np.where(fx < 0.34, np.sin(fx / 0.34 * np.pi), -0.35 * np.sin((fx - 0.34) / 0.66 * np.pi)); ht = 9 * prof + 5.0 * (1 - fv); step = clip(1 - fv / 0.055) * 1.0; under = clip(1 - (1 - fv) / 0.10)
    a = 0.95 + 0.035 * tone + 0.06 * field(n, n, 4, 4, 66) + 0.05 * field(n, n, 40, 40, 67, 2) + 0.10 * prof; a *= 1 - 0.50 * under; a += 0.10 * step; a -= 0.10 * np.exp(-((fx - 0.36) / 0.035) ** 2); save("T_ShellRoof_Color", col((0x56, 0x55, 0x54), a)); normal("T_ShellRoof_Normal", blur(ht, 0.7), 0.42)


def rusty(h, w, rgb, amount, seed, spots=(), scale=1.0):
    """Rust that eats paint: a few cores that grow from edges and bolts, brown with an orange rim, a stain round them and runs below. amount: 0..1 or an array."""
    f = 0.68 * field(h, w, max(2, int(6 * scale)), max(2, int(w / h * 6 * scale)), seed, 5, 0.55) + 0.20 * field(h, w, max(4, int(44 * scale)), max(4, int(w / h * 44 * scale)), seed + 1, 3); lvl = f - (1.0 - 1.45 * amount); core = clip(lvl * 9); rim = clip(lvl * 9 + 1.0) - core; stain = np.maximum(blur(clip(lvl * 4 + 1.0), 3.0) * 0.6, clip(blur(core, h * 0.045) * 2.2)); run = clip(gaussian_filter1d(core, h * 0.075, axis=0, mode="wrap") * 1.8)
    run = np.roll(run, int(h * 0.075), 0); n = field(h, w, 60, int(60 * w / h), seed + 3, 3); br = np.dstack([0.36 + 0.10 * n, 0.215 + 0.075 * n, 0.135 + 0.05 * n]); og = np.dstack([0.60 + 0.06 * n, 0.37 + 0.05 * n, 0.19 + 0.03 * n]); s = clip(0.55 * stain + 0.55 * run)[..., None]; rgb = rgb * (1 - s * (1 - np.array([0.86, 0.70, 0.50]))); rgb = rgb * (1 - 0.75 * rim[..., None]) + og * 0.75 * rim[..., None]; return rgb * (1 - core[..., None]) + br * core[..., None], core


def deck():
    """Eight bands of 0.5 m x 4 m (shell_parts.BAND, from below): clean and rusty steel; the folded roof, one rib across the band, clean and rusty; columns (u = height over the
    platform) of Iwatsuki and two of Higashi; the plates of the joints."""
    w, H = 1024, 1024; h = H // 8; yy, xx = np.mgrid[0:h, 0:w]; x = (xx + 0.5) / w * 4.0; v = 1 - (yy + 0.5) / h; base = (0xdc, 0xd5, 0xc5); out = np.zeros((H, w, 3)); d2 = np.minimum(x % 2.0, 2.0 - x % 2.0)

    def paint(seed, dirt=0.06, runs=20, c=base):
        a = 0.97 + 0.030 * field(h, w, 2, 8, seed) + 0.018 * field(h, w, 16, 130, seed + 1, 2) - dirt * clip(field(h, w, 2, 26, seed + 2) + 0.1); return col(c, a) * (1 - 0.30 * blur(streaks(h, w, seed + 3, runs, 2.0, 0.9), 0.8)[..., None] * (1 - np.array([0.86, 0.72, 0.52])))

    def bolts(rgb, xs, vs, r=4.5):
        for q in xs:
            for z in vs:
                d = np.hypot((x - q) * w / 4.0, (v - z) * h); rgb = rgb * (1 - 0.55 * np.exp(-((d - r - 1) / 1.6) ** 2))[..., None] * (1 - 0.20 * (d < r))[..., None]
        return rgb
    for k in range(8):
        s = 700 + 20 * k
        if k < 2:
            rgb = paint(s, 0.10 if k else 0.055, 40 if k else 20); rgb, _ = rusty(h, w, rgb, (0.52 if k else 0.05) * (0.40 + 0.75 * np.exp(-(d2 / 0.16) ** 2) + 0.38 * clip(1 - np.minimum(v, 1 - v) / 0.10)), s + 7, scale=0.8); rgb = bolts(rgb, (0.5, 1.5, 2.5, 3.5), (0.28, 0.72))
        elif k < 4:                                                  # one rib: lower flat, web, upper flat (dark: soot and the shadow of the web), web; the laps every 2 m
            r = np.abs(v - 0.5) * 2; rgb = paint(s, 0.09, 8); up_ = clip((0.34 - r) / 0.05); lowf = clip((r - 0.70) / 0.04); shade = 0.86 - 0.24 * up_ + 0.12 * lowf - 0.16 * np.exp(-((r - 0.70) / 0.022) ** 2) - 0.12 * np.exp(-((r - 0.32) / 0.03) ** 2) + 0.03 * field(h, w, 2, 60, s + 5, 2) * up_; rgb = rgb * shade[..., None]
            am = (0.50 if k == 3 else 0.02) * (0.45 + 0.75 * np.exp(-(d2 / 0.18) ** 2) + 0.35 * lowf); rgb, _ = rusty(h, w, rgb, am, s + 7, scale=0.8); lap = np.abs(x % 2.0 - 1.0) < 0.004; rgb = np.where(lap[..., None], rgb * 0.45, rgb); rgb = bolts(rgb, (0.96, 2.96), (0.04, 0.96), 3.5)
        elif k < 7:                                                  # columns: foot up to 0.9 m, ring, joint plates; u = height
            f, r0, r1, foot, ring = (0.90, 2.35, 2.50, (0x1c, 0x37, 0x6e), (0x5d, 0x7e, 0x24)) if k == 4 else (1.02, 2.32, 2.52, (0x5c, 0x87, 0xb0), (0x66, 0x99, 0xa5)); rgb = paint(s, 0.08 if k > 4 else 0.05, 0); am = (0.05 if k == 4 else 0.30 if k == 5 else 0.42) * (0.35 + 0.9 * np.exp(-((x - 3.1) / 0.22) ** 2) + 0.5 * np.exp(-((x - f) / 0.10) ** 2) + 0.35 * clip(1 - np.minimum(v % 0.5, 0.5 - v % 0.5) / 0.05))
            rgb, _ = rusty(h, w, rgb, am, s + 7, scale=0.8); hand = np.exp(-((x - 1.25) / 0.25) ** 2) * clip(field(h, w, 4, 30, s + 9) + 0.2); rgb = rgb * (1 - 0.14 * hand[..., None]); edge = f + 0.004 * field(h, w, 6, 6, s + 10); wear = clip(2.6 * (field(h, w, 5, 46, s + 11) + (0.30 if k > 4 else -0.12) - 0.75 + 0.55 * np.exp(-(x / 0.22) ** 2) + 0.35 * clip(1 - np.minimum(v % 0.5, 0.5 - v % 0.5) / 0.06)))
            fa = 0.95 + 0.06 * field(h, w, 3, 20, s + 12) - 0.10 * clip(1 - x / 0.30); fc = col(foot, fa); under_ = np.dstack([0.60 + 0 * x, 0.59 + 0 * x, 0.56 + 0 * x]); fc = fc * (1 - 0.75 * wear[..., None]) + under_ * 0.75 * wear[..., None]; fc, _ = rusty(h, w, fc, (0.10 if k == 4 else 0.34) * np.exp(-(x / 0.16) ** 2), s + 13); rgb = np.where((x < edge)[..., None], fc, rgb); rgb = np.where(((x > r0) & (x < r1))[..., None], col(ring, 0.96 + 0.05 * field(h, w, 3, 20, s + 14)), rgb)
            for q in (f, r0, r1):
                rgb = rgb * (1 - 0.22 * np.exp(-((x - q) / 0.005) ** 2))[..., None]
        else:
            rgb = paint(s, 0.06, 0); rgb, _ = rusty(h, w, rgb, 0.45 * np.ones((h, w)), s + 7)
        out[H - (k + 1) * h:H - k * h] = rgb
    return out


def trim():
    """Rows of plain paint. A row is written with a bleed of 14 % at both edges (shell_kit.Batch.project keeps away from them)."""
    n = len(K.ROWS); w = 1024; H = 1024; out = np.zeros((H, w, 3))
    for i, k in enumerate(K.ROWS):
        c, wear, rust = K.TRIMS[k]; y0, y1 = round(i * H / n), round((i + 1) * H / n); h = y1 - y0; s = 100 + i * 9; a = 0.97 + 0.030 * wear * field(h, w, 2, 10, s) + 0.030 * wear * field(h, w, 8, 130, s + 1, 2); mark = clip(field(h, w, 4, 60, s + 2) - 0.30) * wear; dark = np.mean(c) < 90; a = a + 0.16 * mark if dark else a - 0.13 * mark; rgb = col(c, a)
        if rust:
            rgb, _ = rusty(h, w, rgb, np.full((h, w), rust * 0.62) * (0.55 + 0.6 * np.exp(-(np.minimum((np.arange(w) / w * 4.0) % 1.0, 1 - (np.arange(w) / w * 4.0) % 1.0) / 0.15) ** 2))[None], s + 3, scale=0.7)
        if k == "footblue":                                          # rubbed to the primer
            e = clip(field(h, w, 6, 70, s + 5) * 3 - 1.0); rgb = rgb * (1 - 0.6 * e[..., None]) + np.array([0.62, 0.62, 0.60]) * 0.6 * e[..., None]
        out[y0:y1] = rgb
    save("T_ShellTrim_Color", np.concatenate([out, deck()]))


# ------------------------------------------------------------------------------------------------ lights and rooms
def lit():
    n = K.LIT_SIZE; C = np.zeros((n, n, 3)); E = np.zeros((n, n, 3))

    def cell(key):
        x, y, w, h = K.LIT[key]; yy, xx = np.mgrid[0:h, 0:w]; return slice(y, y + h), slice(x, x + w), (xx + 0.5) / w, 1 - (yy + 0.5) / h, h, w
    for key, on in (("down", 1), ("downoff", 0)):                     # recessed LED light: white ring, bright cone, two chips
        a, b, u, v, h, w = cell(key); d = np.hypot(u - 0.5, v - 0.5) * 2; ring = clip((d - 0.80) * 30) * clip((1.0 - d) * 30 + 0.5); cone = 0.55 + 0.25 * d; c = np.where(d < 0.80, cone * (1.0 if on else 0.40), 0.86 - 0.25 * clip((d - 0.93) * 12)); c = np.where(d < 1.0, c, 0.40 if on or key == "downoff" else c); C[a, b] = c[..., None] * np.array([0.98, 0.98, 0.98])
        if on:
            e = np.where(d < 0.80, 0.62 + 0.55 * np.exp(-(d / 0.34) ** 2) + 0.25 * np.exp(-((d - 0.70) / 0.07) ** 2), 0.16 * clip(1 - (d - 0.80) / 0.2)); E[a, b] = clip(e)[..., None] * np.array([1.0, 0.965, 0.90])
    for key, c, e in (("letters", (0.93, 0.93, 0.92), (0.93, 0.95, 1.0)), ("lettersblue", (0.13, 0.32, 0.60), (0.0, 0.0, 0.0))):
        a, b, u, v, h, w = cell(key); C[a, b] = c; E[a, b] = e

    def room(key, wall, floor, ceil, glow, dots, seed, furn=()):
        """What one sees through a pane at an angle: ceiling with its lamps, back wall, floor, dark things before them; soft, because it is behind glass."""
        a, b, u, v, h, w = cell(key); r = rng(seed); c = np.where(v[..., None] > 0.74, np.array(ceil), np.where(v[..., None] > 0.22, np.array(wall), np.array(floor))).astype(float); shade = 0.72 + 0.28 * np.sin(np.pi * clip((v - 0.1) / 0.9)); m = np.ones((h, w))
        for x0, x1, y0, y1, k in furn:
            q = (u > x0) & (u < x1) & (v > y0) & (v < y1); c[q] = k
        c = c * (shade * m)[..., None]; g = np.zeros((h, w))
        for x in dots:
            g += np.exp(-((u - x) * w / (0.030 * w)) ** 2 - ((v - 0.88) * h / (0.035 * h)) ** 2)
        c = gaussian_filter(c, (2.2, 2.2, 0)); e = clip(c * glow + g[..., None] * np.array([1.0, 0.98, 0.93]) * 0.9); C[a, b] = c * 0.25; E[a, b] = e; r
    room("hall", (0.80, 0.74, 0.64), (0.40, 0.40, 0.42), (0.32, 0.32, 0.33), 0.62, np.arange(0.06, 1, 0.125), 1, [(0.02 + i * 0.19, 0.05 + i * 0.19, 0.22, 0.98, (0.10, 0.10, 0.11)) for i in range(5)] + [(0, 1, 0.22, 0.42, (0.30, 0.30, 0.32))])
    room("office", (0.72, 0.72, 0.68), (0.30, 0.30, 0.30), (0.74, 0.74, 0.70), 0.42, (0.3, 0.7), 2, [(0.05, 0.28, 0.10, 0.66, (0.42, 0.43, 0.44)), (0.34, 0.75, 0.10, 0.36, (0.25, 0.24, 0.22)), (0.40, 0.52, 0.36, 0.56, (0.08, 0.09, 0.10)), (0.80, 0.95, 0.10, 0.74, (0.55, 0.50, 0.42))])
    room("stairroom", (0.80, 0.75, 0.66), (0.36, 0.36, 0.37), (0.34, 0.34, 0.35), 0.52, (0.2, 0.5, 0.8), 3, [(0, 1, 0.20, 0.34, (0.32, 0.32, 0.34))])
    room("shopA", (0.78, 0.66, 0.48), (0.30, 0.25, 0.20), (0.70, 0.62, 0.50), 0.50, (0.2, 0.5, 0.8), 4, [(0.04 + i * 0.16, 0.16 + i * 0.16, 0.30, 0.62, k) for i, k in enumerate([(0.42, 0.24, 0.16), (0.28, 0.34, 0.24), (0.55, 0.45, 0.30), (0.33, 0.22, 0.17), (0.50, 0.32, 0.22), (0.25, 0.26, 0.30)])] + [(0.0, 1.0, 0.10, 0.27, (0.30, 0.20, 0.13))])
    room("shopB", (0.74, 0.76, 0.74), (0.42, 0.42, 0.40), (0.80, 0.80, 0.77), 0.55, (0.17, 0.5, 0.83), 5, [(0.05, 0.30, 0.10, 0.70, (0.50, 0.55, 0.58)), (0.36, 0.62, 0.10, 0.42, (0.62, 0.58, 0.50)), (0.68, 0.96, 0.10, 0.74, (0.45, 0.50, 0.46))])
    # window leaves on their side (u = up): black frame, dark glass; "leaf" as the hall sees it at dusk, "leafin" as the street sees it: the lit hall behind the glass
    for key, inside in (("leaf", False), ("leafin", True)):
        a, b, u, v, h, w = cell(key); H, W = 2.60, 0.80; eh, ew = np.minimum(u, 1 - u) * H, np.minimum(v, 1 - v) * W; fr = np.minimum(eh, ew) < 0.050; bead = (np.abs(np.minimum(eh, ew) - 0.050) < 0.006); mid = np.abs(u - 0.30) * H < 0.024; fr |= mid; c = np.zeros((h, w, 3)); e = np.zeros((h, w, 3))
        if inside:
            q = np.where(u[..., None] > 0.80, np.array([0.33, 0.33, 0.34]), np.where(u[..., None] > 0.34, np.array([0.80, 0.74, 0.64]), np.array([0.32, 0.32, 0.34]))) * (0.80 + 0.25 * v[..., None]); g = np.exp(-((u - 0.90) / 0.022) ** 2) * (np.exp(-((v - 0.28) / 0.09) ** 2) + np.exp(-((v - 0.74) / 0.09) ** 2)); q = gaussian_filter(q, (2, 2, 0)); c[:] = q * 0.22; e[:] = q * 0.60 + g[..., None] * np.array([1, 0.98, 0.93]) * 0.8
        else:
            q = 0.035 + 0.05 * clip(u - 0.3) + 0.03 * np.exp(-((v - u * 0.35 - 0.30) / 0.10) ** 2); c[:] = np.dstack([q * 0.92, q, q * 1.14])
        c[fr] = np.array([0.105, 0.108, 0.11]); e[fr] = 0; c[bead & ~mid] = 0.05; C[a, b] = c; E[a, b] = e
    # small and far windows: two sliding leaves (the right one stands behind), and the tall ones of 2 x 2 panes on their side; dark ones with a pale curtain, burning ones with a room
    for key, W, H in (("slide", 1.4, 1.0), ("slidelit", 1.4, 1.0), ("tall", 2.6, 1.3), ("talllit", 2.6, 1.3)):
        a, b, u, v, h, w = cell(key); tl = key.startswith("tall"); on = key.endswith("lit"); up_, ac = (u, v) if tl else (v, u); eu, ev = np.minimum(u, 1 - u) * W, np.minimum(v, 1 - v) * H; fr = np.minimum(eu, ev) < 0.055; fr |= np.abs(ac - 0.5) * (H if tl else W) < 0.028
        if tl:
            fr |= np.abs(up_ - 0.42) * W < 0.025
        r = rng(7 + on); cur = 0.5 + 0.5 * np.sin(ac * 70 + 3 * np.sin(ac * 9)); q = np.dstack([0.030 + 0.03 * up_, 0.034 + 0.032 * up_, 0.040 + 0.036 * up_]); q = np.where(((ac < 0.17) | (ac > 0.86))[..., None], 0.10 + 0.035 * cur[..., None], q); c = q.copy(); e = np.zeros((h, w, 3))
        if on:
            g = np.dstack([0.66 + 0 * u, 0.62 + 0 * u, 0.54 + 0 * u]) * (0.62 + 0.45 * up_)[..., None]; g = np.where((up_ > 0.86)[..., None], np.array([0.60, 0.59, 0.56]), g); g = np.where(((up_ < 0.30) & (ac > 0.28))[..., None], g * 0.35, g); g = np.where(((ac < 0.17) | (ac > 0.86))[..., None], np.array([0.62, 0.56, 0.45]) * (0.55 + 0.3 * cur)[..., None], g); g += np.exp(-((up_ - 0.90) / 0.03) ** 2 - ((ac - 0.62) / 0.16) ** 2)[..., None] * 0.5; e = gaussian_filter(g, (1, 1, 0)) * 0.72; c = q * 0.6
        c[fr] = np.array([0.105, 0.108, 0.11]); e[fr] = 0; C[a, b] = c; E[a, b] = clip(e)
    save("T_ShellLit_Color", C); save("T_ShellLit_Emission", E)


ALL = dict(up=up, level=level, hall=hall, strip=strip, block=blockwall, roof=roof, trim=trim, lit=lit)


def build():
    """All pictures (station_surfaces.main calls it, so station_art.py makes them, too)."""
    os.makedirs(OUT, exist_ok=True)
    for f in ALL.values():
        f()


def main():
    P = argparse.ArgumentParser(); P.add_argument("--only", default=""); P.add_argument("--sheet", default=""); a = P.parse_args(); os.makedirs(OUT, exist_ok=True)
    for k in a.only.split(",") if a.only else ALL:
        ALL[k]()
    if a.sheet:
        F = ["Up", "Level", "Hall", "Strip", "Block", "Roof", "Trim", "Lit"]; S = Image.new("RGB", (512 * 5, 1024 + 512)); at = 0
        for k in F + [f + "|" for f in F[:6]] + ["Lit^"]:
            f = os.path.join(OUT, "T_Shell%s_%s.png" % (k.strip("|^"), "Normal" if k[-1] == "|" else "Emission" if k[-1] == "^" else "Color"))
            if at < 15 and os.path.exists(f):
                im = Image.open(f).convert("RGB"); S.paste(im.resize((512, 512 * im.height // im.width)), (at % 5 * 512, at // 5 * 512))
            at += 1
        S.save(a.sheet)


if __name__ == "__main__":
    main()
