#!/usr/bin/env python3
"""town_ground.py - close-up ground textures of the graphics loop round 1 (GR-10, GR-11), used by the looks in Tools/world/materials/looks/town.json.
Large-scale life comes from the painted map (town_wear.py); these tiles therefore stay even: no blotch that would show the repeat.

  TownGround_Yard           packed earth with trodden-in gravel, 3 m tile (+ normal); replaces Nature_Yard, whose blotch repeated every 2 m
  TownGround_Plaza          granite setts 0.6 x 0.3 m in four tones, 7.2 m tile (+ normal)
  TownGround_Soil, _SoilDry crumbly soil, 2 m tile (+ one normal); the old noise was made of visible squares
  TownGround_<X>_Normal     relief for ground textures that had none: LeafLitter, MossGround, Gravel, DirtGrass
Deterministic. Run: nice /home/user/bpyvenv/bin/python Tools/world/textures/town_ground.py   (20 s; numpy, scipy, PIL)"""
import os

import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

from town_wear import tile_band

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
TEX = os.path.join(ROOT, "Assets/Iwatsuki/Art/Textures")
OUT = os.path.join(TEX, "TownGround")


def save(a, name):
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(np.clip(np.round(a), 0, 255).astype(np.uint8), "RGB").save(os.path.join(OUT, name + ".png"))
    print("wrote", name, a.shape[:2], "mean", a.mean((0, 1)).round(1))


def normal(h, metres, name):
    """height field (m) of a tile of `metres` -> tangent normal map (y up = image up)"""
    px = metres / h.shape[1]
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * px)
    gy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) / (2 * px)          # row 0 is the top
    n = np.stack([-gx, -gy, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    save(n * 127.5 + 127.5, name + "_Normal")


def cells(n, metres, size, seed):
    """jittered periodic cells of about `size` metres: (nearest id, distance to it, distance to the second) in metres"""
    k = int(round(metres / size))
    g = np.random.default_rng(seed)
    p = (np.stack(np.meshgrid(np.arange(k), np.arange(k)), -1).reshape(-1, 2) + g.uniform(-0.05, 1.05, (k * k, 2))) / k * metres
    t = cKDTree(p % metres, boxsize=metres)
    x = (np.arange(n) + 0.5) * metres / n
    d, i = t.query(np.stack(np.meshgrid(x, x), -1).reshape(-1, 2), k=2)
    return i[:, 0].reshape(n, n), d[:, 0].reshape(n, n), d[:, 1].reshape(n, n), k * k


def yard():
    n, m = 1024, 3.0
    fine, mid = tile_band(n, 60, 300, 3, 0.6), tile_band(n, 7, 60, 4, 1.1)
    col = np.array([112, 102, 86], np.float32) * (1 + 0.035 * fine + 0.045 * mid)[..., None]
    h = 0.0012 * mid + 0.0004 * fine
    g = np.random.default_rng(9)
    for size, share, seed in ((0.013, 0.22, 21), (0.021, 0.16, 22), (0.034, 0.05, 23)):
        i, d1, d2, k = cells(n, m, size, seed)
        r = size * g.uniform(0.32, 0.52, k)[i]
        on = (g.random(k)[i] < share * (1 + 0.45 * mid)) & (d1 < r) & (d2 - d1 > 0.0016)
        tone = np.stack([g.normal(1, 0.10, k)] * 3, -1) * np.array([138, 134, 126]) * (1 + g.normal(0, 0.025, (k, 3)))
        dome = np.sqrt(np.clip(1 - (d1 / r) ** 2, 0, 1))
        a = on[..., None] * 0.85
        col = col * (1 - a) + tone[i] * (0.80 + 0.24 * dome)[..., None] * a
        h = np.where(on, h + 0.30 * size * dome, h)
    col *= np.array([120, 113, 100]) / col.mean((0, 1))
    save(col, "TownGround_Yard_Color")
    normal(ndi.gaussian_filter(h, 0.8, mode="wrap"), m, "TownGround_Yard")


def soil():
    """crumbly garden soil: clods of 1-5 cm in a finer matrix; one height field, two colours (moist, hoed and dried)"""
    n, m = 1024, 2.0
    fine, mid = tile_band(n, 50, 260, 41, 0.7), tile_band(n, 5, 50, 42, 1.2)
    h = 0.0035 * mid + 0.0006 * fine
    g = np.random.default_rng(44)
    lift = np.zeros((n, n))
    for size, share, seed in ((0.016, 0.45, 45), (0.030, 0.30, 46), (0.052, 0.14, 47)):
        i, d1, d2, k = cells(n, m, size, seed)
        r = size * g.uniform(0.35, 0.6, k)[i] * (1 + 0.12 * fine)
        dome = np.sqrt(np.clip(1 - (d1 / r) ** 2, 0, 1)) * (g.random(k)[i] < share)
        lift = np.maximum(lift, size * 0.35 * dome * g.uniform(0.6, 1.2, k)[i])
    h = ndi.gaussian_filter(h + lift, 1.0, mode="wrap")
    v = 1 + 0.16 * np.tanh((h - h.mean()) / h.std()) + 0.035 * fine
    for name, mean in (("Soil", (60, 47, 33)), ("SoilDry", None)):
        if mean is None:
            mean = np.asarray(Image.open(os.path.join(TEX, "Nature_SoilDry/Nature_SoilDry_Color.png")).convert("RGB"), np.float32).mean((0, 1))
        col = np.array(mean) * v[..., None] * (1 + 0.03 * mid[..., None] * np.array([1.0, 0.4, -0.4]))
        save(col * np.array(mean) / col.mean((0, 1)), "TownGround_%s_Color" % name)
    normal(h, m, "TownGround_Soil")


def plaza():
    n, m = 2048, 7.2
    g = np.random.default_rng(12)
    y, x = np.meshgrid((np.arange(n) + 0.5) * m / n, (np.arange(n) + 0.5) * m / n, indexing="ij")
    row = np.floor(y / 0.3).astype(int)
    xs = (x + 0.3 * (row % 2)) % m
    c = np.floor(xs / 0.6).astype(int)
    # four tones, no two alike side by side
    t = np.zeros((24, 12), int)
    for r in range(24):
        for k in range(12):
            free = [v for v in range(4) if v != t[r, k - 1] and not (r and v == t[r - 1, k] and g.random() < 0.7)]
            t[r, k] = g.choice(free)
    tone = np.array([0.91, 0.97, 1.03, 1.09])[t] * g.normal(1, 0.012, t.shape)
    warm = g.normal(0, 0.012, t.shape)
    fx, fy = xs % 0.6, y % 0.3
    e = np.minimum(np.minimum(fx, 0.6 - fx), np.minimum(fy, 0.3 - fy)) + 0.0012 * tile_band(n, 40, 300, 13, 0.7)
    joint = np.clip(1 - (e - 0.0032) / 0.0050, 0, 1)
    speck = tile_band(n, 250, 900, 14, 0.2)
    cloud = tile_band(n, 6, 60, 15, 1.2)
    v = tone[row, c] * (1 + 0.05 * speck + 0.022 * cloud)
    w = warm[row, c]
    col = np.stack([v * (1 + w), v, v * (1 - w)], -1) * 124
    col = col * (1 - joint[..., None]) + np.array([72, 68, 60]) * joint[..., None]
    col *= np.array([123, 123, 122]) / col.mean((0, 1))
    half = lambda a: a.reshape(n // 2, 2, n // 2, 2, -1).mean((1, 3)).squeeze()      # drawn at 2048, kept at 1024: the picture shows no more
    save(half(col), "TownGround_Plaza_Color")
    lean = g.normal(0, 0.0016, t.shape + (2,))              # setts that settled a little
    h = -0.004 * joint + lean[row, c, 0] * (fx - 0.3) * 3 + lean[row, c, 1] * (fy - 0.15) * 3 + 0.0002 * speck
    normal(half(ndi.gaussian_filter(h, 0.7, mode="wrap")), m, "TownGround_Plaza")


def relief(name, metres, coarse, fine, smooth=1.2, invert=False):
    """height from the picture itself: its own light and dark at two scales"""
    im = np.asarray(Image.open(os.path.join(TEX, "Nature_" + name, "Nature_%s_Color.png" % name)).convert("L"), np.float32)
    a = ndi.gaussian_filter(im, smooth, mode="wrap")
    b = ndi.gaussian_filter(im, 9, mode="wrap")
    s = -1.0 if invert else 1.0
    normal(s * ((a - b) / max((a - b).std(), 1e-3) * fine + (b - b.mean()) / max(b.std(), 1e-3) * coarse), metres, "TownGround_" + name)


if __name__ == "__main__":
    yard()
    plaza()
    soil()
    relief("LeafLitter", 2.0, 0.004, 0.0026)
    relief("MossGround", 2.0, 0.006, 0.0020)
    relief("DirtGrass", 4.0, 0.010, 0.0022)
    relief("Gravel", 1.0, 0.002, 0.0026)
