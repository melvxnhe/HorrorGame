"""win_cloth.py - what hangs in the windows of the town and what their frosted panes look like: Bldg_WinCloth_Color.png, 4 x 2 cells of 512 pixels (used by IwWindowRooms.cginc).

    /home/user/bpyvenv/bin/python Tools/world/textures/win_cloth.py [--out=<folder>]          (or through bldg_tex/windows.py)

Not colours but four measures: r = how bright the cloth is in the light of the street, g = how much of the light of the room comes through, b = its print, a = how much it covers.
A fold seen from its flank is several layers of cloth on one line of sight: by day it is in its own shade, at night it is a dark line in the lit curtain. That, and nothing else, makes cloth look like cloth.
Cells, left to right: lace with a woven stripe | lace with leaves and a scalloped hem | plain voile, older | lined drape in pleats || drape in loose folds | drape drawn aside, pressed together | frosted glass (r fine,
g the old cloudy pattern; 0.5 m) | bamboo blind (0.5 m; b its threads). All cells go on at their sides. All own work."""
import os
import sys

import numpy as np

N = 512; S = 2; n = N * S
X, Y = np.meshgrid((np.arange(n) + 0.5) / n, 1 - (np.arange(n) + 0.5) / n)      # x to the right, y up
T = 2 * np.pi


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def noise(rng, cx, cy, nx=n, ny=n, wrapy=True):
    g = rng.random((cy, cx)); xs, ys = np.arange(nx) * cx / nx, np.arange(ny) * cy / ny; x0, y0 = xs.astype(int), ys.astype(int); fx, fy = xs - x0, (ys - y0)[:, None]; fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy); x1 = (x0 + 1) % cx; y1 = (y0 + 1) % cy if wrapy else np.minimum(y0 + 1, cy - 1)
    return (g[np.ix_(y0, x0)] * (1 - fx) + g[np.ix_(y0, x1)] * fx) * (1 - fy) + (g[np.ix_(y1, x0)] * (1 - fx) + g[np.ix_(y1, x1)] * fx) * fy


def folds(rng, count, depth, wander, jitter=0.5, sharp=1.0, width=1.0):
    """Height of a hanging cloth (metres) over a cell `width` metres wide, `count` folds side by side. -> h, slope"""
    ph = X * count + wander * (np.sin(T * (X + 0.7 * Y)) * 0.6 + np.sin(T * (2 * X - 1.1 * Y) + 1.7) * 0.4) * (1.15 - Y); k = np.floor(ph).astype(int) % count; f = ph - np.floor(ph)
    amp = 1 - jitter * rng.random(count); mid = 0.5 + 0.22 * jitter * (rng.random(count) - 0.5); m = mid[k]; u = np.where(f < m, f / m * 0.5, 0.5 + (f - m) / (1 - m) * 0.5); h = np.power(0.5 - 0.5 * np.cos(T * u), sharp) * amp[k] * depth
    h = h + depth * 0.12 * np.sin(T * (3 * count // 2) * X + 5 * Y) * noise(rng, count, 3); g = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * n / (2 * width); return h, g


def light(h, g, depth, thick, deep=0.5):
    """(front, through): light from the street a little from one side, dark valleys; light of the room through `thick` layers along the flank."""
    c = 1 / np.sqrt(1 + g * g); lam = np.clip((c + 0.28 * g * c) / 1.04, 0, 1.05); ao = 1 - deep * (1 - smooth(0.0, 0.85, h / depth)); return lam * ao, np.exp(-thick * (np.sqrt(1 + g * g) - 1)) * (1 - 0.18 * (1 - smooth(0, 0.5, h / depth)))


def weave(px, py, k=0.03):
    return 1 + k * np.sin(T * px * X) * np.sin(T * py * Y)


def leaves(rng, cols, rows):
    """A small woven branch, repeated in half drop. 0-1"""
    out = np.zeros((n, n)); a = X * cols; r = Y * rows
    for dx, dy in ((0, 0), (0.5, 0.5)):
        turn = np.where((np.floor(a + dx) + np.floor(r + dy)) % 2 < 1, 1.0, -1.0) * (1 if dx else -1); u, v = ((a + dx) % 1 - 0.5) * turn, (r + dy) % 1 - 0.5; stem = smooth(0.022, 0.0, np.abs(u - 0.10 * np.sin(v * 6))) * (np.abs(v) < 0.36); out = np.maximum(out, stem)
        for i in range(6):
            s = 1 if i % 2 else -1; cy = -0.28 + i * 0.11; cx = 0.10 * np.sin(cy * 6) + s * 0.11; ang = s * 0.75; p, q = (u - cx) * np.cos(ang) + (v - cy) * np.sin(ang), -(u - cx) * np.sin(ang) + (v - cy) * np.cos(ang); out = np.maximum(out, smooth(1.0, 0.72, (p / 0.125) ** 2 + (q / 0.048) ** 2))
        for i in range(5):
            t = i * T / 5 + 0.3; p, q = u - 0.10 * np.sin(0.36 * 6) - 0.05 * np.cos(t), v - 0.38 - 0.05 * np.sin(t); out = np.maximum(out, smooth(1.0, 0.6, (p * p + q * q) / 0.034 ** 2))
    return out


def lace(rng, kind):
    c = {0: 15, 1: 13, 2: 10}[kind]; d = 0.045; h, g = folds(rng, c, d, 0.28, 0.55, 1.0, 1.55); g = g * 0.8; f, t = light(h, g, d, 0.75, 0.42); lay = np.sqrt(1 + g * g * 1.8); p = np.zeros((n, n))
    if kind == 0:
        p = smooth(0.55, 0.75, np.sin(T * 30 * X + 0.8 * np.sin(T * 2 * X))) * 0.55; base = 0.60
    elif kind == 1:
        p = leaves(rng, 6, 6); hem = 0.055 + 0.012 * np.abs(np.sin(T * 10 * X)); p = np.maximum(p, smooth(hem + 0.006, hem, Y) * (0.6 + 0.4 * np.sin(T * 60 * X) * np.sin(T * 50 * Y))); base = 0.56
    else:
        base = 0.66; p = smooth(0.09, 0.085, Y) * smooth(0.075, 0.08, Y) * 0.9
    cover = 1 - np.power(1 - np.clip(base + 0.26 * p, 0, 0.95), lay); cover = np.maximum(cover, 0.9 * smooth(0.030, 0.024, Y)); cover = np.maximum(cover, 0.97 * smooth(0.972, 0.980, Y))      # hem and the gathered head
    head = 1 - 0.25 * smooth(0.965, 0.972, Y) * (0.5 + 0.5 * np.sin(T * 62 * X)); r = (0.66 + 0.36 * f) * head * weave(256, 256, 0.02); s = (0.62 + 0.40 * t) * (1 - 0.18 * p) * (1 - 0.35 * smooth(0.030, 0.024, Y)); return r, s, p, cover


def drape(rng, kind):
    c, w, d, wa, sh = {3: (8, 0.95, 0.075, 0.10, 0.75), 4: (6, 0.95, 0.065, 0.20, 1.0), 5: (7, 0.42, 0.055, 0.16, 0.9)}[kind]; h, g = folds(rng, c, d, wa, 0.35 if kind == 3 else 0.6, sh, w); g = g * 0.62; f, t = light(h, g, d, 0.75, 0.52); top = smooth(0.93, 0.985, Y); pinch = 0.5 + 0.5 * np.cos(T * c * X)
    r = f * (1 - 0.30 * top * (1 - pinch)) * (1 - 0.10 * smooth(0.045, 0.040, Y)) * weave(180, 200, 0.03) * (0.95 + 0.10 * noise(rng, 8, 8)); r *= 1 - 0.22 * smooth(0.043, 0.040, Y) * smooth(0.034, 0.037, Y); s = (0.30 + 0.72 * t) * (1 - 0.45 * smooth(0.040, 0.034, Y)) * (1 - 0.35 * top)
    ck = np.abs(((X * 12 * c / 6) % 1) - 0.5) * 2; cy = np.abs(((Y * 9) % 1) - 0.5) * 2; p = leaves(rng, 6, 5) if kind == 3 else np.maximum(smooth(0.86, 0.9, ck), smooth(0.88, 0.92, cy)) * 0.8 if kind == 4 else leaves(rng, 4, 5); return 0.34 + 0.66 * r, s, p, np.ones((n, n))


def frosted(rng):
    a = sum(noise(rng, 2 ** k, 2 ** k) * w for k, w in ((5, 0.35), (6, 0.5), (7, 0.6), (8, 0.7))) / 2.15; fine = np.clip(0.5 + (a - a.mean()) / a.std() * 0.13, 0, 1)
    q = rng.random((900, 2)); q3 = np.concatenate([q + (i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)])                            # the old pattern: rounded drops side by side, each a little lens
    from scipy.spatial import cKDTree
    e, _ = cKDTree(q3).query(np.stack([X.ravel(), Y.ravel()], 1), k=2); e = e.reshape(n, n, 2); b = (e[..., 1] - e[..., 0]) * 30; lens = smooth(0.0, 0.5, b); gy = (np.roll(e[..., 0], -1, 0) - np.roll(e[..., 0], 1, 0)) * n / 2
    return fine, np.clip(0.30 + 0.42 * lens + 0.30 * gy * lens + 0.10 * (a - 0.5), 0, 1), np.zeros((n, n)), np.ones((n, n))


def sudare(rng):
    c = 100; k = np.floor(Y * c).astype(int) % c; sag = 0.10 * np.sin(T * (X * 2 + rng.random(c)[k])); f = np.clip(Y * c - np.floor(Y * c) + sag * 0.5, 0, 1); u = (f - 0.5) * 2 / 0.80; reed = smooth(1.02, 0.90, np.abs(u)); shade = np.sqrt(np.clip(1 - u * u, 0, 1)) * 0.6 + 0.4 + 0.16 * np.clip(u, -1, 1)
    tone = (0.72 + 0.36 * rng.random(c))[k] * (0.92 + 0.16 * noise(rng, 6, c)); knot = smooth(0.985, 0.995, np.sin(T * (3 * X + rng.random(c)[k] * 1.0))); r = shade * tone * (1 - 0.35 * knot); th = np.abs(((X * 5) % 1) - 0.5) * 0.1; b = smooth(0.0022, 0.0012, np.abs(th + 0.0008 * np.sin(T * c / 2 * Y))) * 0.9; return np.clip(r, 0, 1), 0.7 + 0.5 * (1 - reed), b, np.maximum(0.10 + 0.86 * reed, b)


def cloth():
    out = np.zeros((2 * N, 4 * N, 4), np.float32); cells = [lambda r: lace(r, 0), lambda r: lace(r, 1), lambda r: lace(r, 2), lambda r: drape(r, 3), lambda r: drape(r, 4), lambda r: drape(r, 5), frosted, sudare]
    for i, f in enumerate(cells):
        q = np.stack([np.clip(c, 0, 1) for c in f(np.random.default_rng(40 + i))], -1); q = q.reshape(N, S, N, S, 4).mean((1, 3)); out[(i // 4) * N:(i // 4 + 1) * N, (i % 4) * N:(i % 4 + 1) * N] = q
    return out


if __name__ == "__main__":
    from PIL import Image
    arg = dict((q[2:].split("=", 1) + [""])[:2] for q in sys.argv[1:]); a = cloth(); d = arg.get("out") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../Assets/Iwatsuki/Art/Textures/Bldg_WinCloth"); os.makedirs(d, exist_ok=True); Image.fromarray((a * 255 + 0.5).astype(np.uint8), "RGBA").save(os.path.join(d, "Bldg_WinCloth_Color.png"), optimize=True)
    print("means r g b a of the cells:"); [print(i, np.round(a[(i // 4) * N:(i // 4 + 1) * N, (i % 4) * N:(i % 4 + 1) * N].mean((0, 1)), 3)) for i in range(8)]
