"""roofs.py - pictures of the roofs (owner: buildings; materials in blender/bldg/roofs.py)."""
import math
import os

import numpy as np
from PIL import Image

from .common import TEX, fbm, grey3, half, normal_from_height, save, streaks


def tex_rooftile():
    """Japanese J-tile (sangawara) roof: rolls running down the slope every 0.3 m, rows 0.235 m.
    UV u = along the eave, v = up the slope (metres); covers 2 x 2 m (tiling 0.5). Greyscale, tinted per material."""
    rng = np.random.default_rng(110); n = 1024
    m = 2.0 / n
    xs = np.arange(n) * m; ys = np.arange(n) * m
    pitch = 2.0 / 7          # 0.286 m
    rowh = 2.0 / 9           # 0.222 m
    fx = (xs % pitch) / pitch
    wave = np.sin(fx * 2 * math.pi) * 0.5 + 0.5
    fy = (ys % rowh) / rowh
    lap = np.clip(fy * 6, 0, 1)                    # shadow just above each row edge (the lower tile's overlap)
    h = wave[None, :] * 0.6 + lap[:, None] * 0.4
    row = np.floor(ys / rowh).astype(int); col = np.floor(xs / pitch).astype(int)
    lut = rng.random(512)
    var = lut[(row[:, None] * 17 + col[None, :] * 5) % 512]
    v = 0.38 + 0.42 * wave[None, :] ** 0.7 + 0.06 * (var - 0.5)
    v *= 0.72 + 0.28 * lap[:, None]
    v *= 1 - 0.1 * fbm(n, 3, rng, 4)
    save("RoofTile", grey3(np.clip(v, 0, 1)), normal_from_height(h, 7.0))


def tex_roofseam():
    """Standing-seam metal roof, seams every 0.4 m along the slope (u along eave). Covers 2 x 2 m."""
    rng = np.random.default_rng(111); n = 1024
    xs = np.arange(n) / n * 2.0
    f = (xs % 0.4) / 0.4
    seam = np.exp(-((f - 0.5) / 0.025) ** 2)
    v = 0.78 + 0.2 * seam[None, :] + 0.05 * (fbm(n, 4, rng, 4, aniso=(1, 6)) - 0.5)
    v = v * (1 - 0.1 * streaks(n, rng).T[::-1])
    save("RoofSeam", half(grey3(np.clip(v, 0, 1))), half(normal_from_height(np.tile(seam[None, :], (n, 1)), 6.0)))


def tex_roofslate():
    """U1 (R§2.2, R§5 item 14): slate / colonial (karabesuto) roof, pieces 0.91 m wide, exposure 0.182 m (2 m / 11 rows),
    staggered joints, a dark overlap band at the top of each course (UV v = metres up the slope, as the course geometry
    of buildings.py). Greyscale, tinted per material; normalised to the RoofTile mean so slate roofs keep the tile roofs'
    brightness (PLAN.md: roofs within +-8 % of today's albedo)."""
    rng = np.random.default_rng(118); n = 1024
    m = 2.0 / n
    xs = np.arange(n) * m; ys = np.arange(n) * m
    rowh = 2.0 / 11
    row = np.floor(ys / rowh).astype(int)
    fy = (ys % rowh) / rowh
    shift = (row % 2) * 0.455
    xx = (xs[None, :] + shift[:, None]) % 0.91
    piece = np.floor((xs[None, :] + shift[:, None]) / 0.91).astype(int)
    lut = rng.random(512)
    var = lut[(row[:, None] * 13 + piece * 7) % 512]
    joint = (xx < 0.008) | (xx > 0.91 - 0.004)
    v = 0.62 + 0.10 * (var - 0.5) + 0.05 * (fbm(n, 8, rng, 4, aniso=(3, 1)) - 0.5)
    v = v * (0.68 + 0.32 * np.clip(fy * 7, 0, 1))[:, None]
    v = np.where(joint, v * 0.45, v)
    v *= 1 - 0.08 * fbm(n, 3, rng, 4)
    tile = np.asarray(Image.open(os.path.join(TEX, "Bldg_RoofTile", "Bldg_RoofTile_Color.png")).convert("L"), dtype=float) / 255.0
    v = np.clip(v * (tile.mean() / v.mean()), 0, 1)
    h = np.clip(fy * 1.15, 0, 1)[:, None] * np.ones((1, n))
    h = np.where(joint, h - 0.4, h)
    save("RoofSlate", grey3(v), normal_from_height(h, 5.0))


def tex_flatroof():
    """Flat roof membrane / concrete with ponding stains; covers 8 x 8 m (tiling 0.125)."""
    rng = np.random.default_rng(112); n = 1024
    v = 0.55 + 0.1 * (fbm(n, 3, rng, 6) - 0.5)
    pond = np.clip((fbm(n, 2, rng, 4) - 0.55) * 3, 0, 1)
    v *= 1 - 0.3 * pond
    save("FlatRoof", half(grey3(v)))


ALL = [tex_rooftile, tex_roofseam, tex_roofslate, tex_flatroof]
