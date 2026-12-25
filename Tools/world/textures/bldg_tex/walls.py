"""walls.py - pictures of garden walls, louvres, ground decals and wall marks (owner: buildings; materials in blender/bldg/yard.py, landmarks.py, marks.py). The walls of the houses: wall_relief.py.
BrickTile and Mosaic are the cafe's (Tools/world/cafe/cafe_materials.py)."""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .common import fbm, grey3, normal_from_height, save, streaks, tnoise, to_img


def tex_brick():
    """Brick tiles 227 x 60 mm, 8 mm joints, brown-red variance; covers 2 x 2 m (tiling 0.5). Tint white = brown."""
    rng = np.random.default_rng(104); n = 1024
    m_per_px = 2.0 / n
    ys = np.arange(n) * m_per_px; xs = np.arange(n) * m_per_px
    rowh = 2.0 / 30  # 66.7 mm rows
    row = np.floor(ys / rowh).astype(int)
    colw = 2.0 / 8   # 250 mm
    off = (row % 2) * colw / 2
    X = (xs[None, :] + off[:, None]) % 2.0
    col = np.floor(X / colw).astype(int)
    jx = (X % colw) < 0.009
    jy = ((ys % rowh) < 0.007)[:, None]
    joint = jx | jy
    cid = (row[:, None] * 97 + col * 31) % 1024
    lut = rng.random(1024)
    lut2 = rng.random(1024)
    t = lut[cid]
    r = 0.46 + 0.10 * t; g = 0.30 + 0.07 * t; b = 0.22 + 0.05 * t
    dark = lut2[cid] < 0.12
    r = np.where(dark, r * 0.72, r); g = np.where(dark, g * 0.72, g); b = np.where(dark, b * 0.75, b)
    nz = 0.06 * (fbm(n, 24, rng, 3) - 0.5)
    rgb = np.stack([r + nz, g + nz, b + nz], -1)
    rgb[joint] = [0.55, 0.53, 0.49]
    rgb *= (1 - 0.18 * streaks(n, rng, strength=0.8))[..., None]
    h = np.where(joint, 0.0, 1.0) + 0.1 * fbm(n, 64, rng, 2)
    save("BrickTile", rgb, normal_from_height(h, 3.0))


def tex_mosaic():
    """White mosaic tiles 25 mm, covers 1 x 1 m (tiling 1)."""
    rng = np.random.default_rng(105); n = 1024
    px = np.arange(n)
    cell = n / 40
    joint = ((px % cell) < 3)
    j = joint[None, :] | joint[:, None]
    lut = rng.random((41, 41))
    t = lut[np.ix_((px // cell).astype(int), (px // cell).astype(int))]
    v = 0.86 + 0.08 * t
    rgb = np.stack([v, v * 0.985, v * 0.95], -1)
    rgb[j] = [0.58, 0.57, 0.54]
    rgb *= (1 - 0.25 * streaks(n, rng, strength=0.9))[..., None]
    save("Mosaic", rgb, normal_from_height(np.where(j, 0.0, 1.0), 2.0))


def tex_louvre():
    """Dark timber-look vertical louvres (civic buildings, W§3.6), fins 150 mm pitch with shadow gaps; covers 2 x 2 m."""
    rng = np.random.default_rng(107); n = 1024
    xs = np.arange(n) / n * 2.0
    p = 0.15 * (2.0 / 0.15 / round(2.0 / 0.15))
    f = (xs % p) / p
    fin = f < 0.45
    grain = fbm(n, 4, rng, 4, aniso=(10, 0.4))
    v = np.where(fin[None, :], 0.24 + 0.06 * grain, 0.04 + 0.03 * f[None, :])
    rgb = np.stack([v * 1.18, v * 0.95, v * 0.72], -1)
    h = np.tile(np.where(fin, 1.0, 0.0)[None, :], (n, 1))
    save("Louvre", rgb, normal_from_height(h, 3.0))


def tex_block():
    """Concrete block wall, 390 x 190 mm blocks with 10 mm joints; covers 2 x 2 m (tiling 0.5)."""
    rng = np.random.default_rng(108); n = 1024
    m = 2.0 / n
    ys = np.arange(n) * m; xs = np.arange(n) * m
    row = np.floor(ys / 0.2).astype(int)
    off = (row % 2) * 0.2
    X = (xs[None, :] + off[:, None]) % 2.0
    joint = ((X % 0.4) < 0.01) | ((ys % 0.2) < 0.01)[:, None]
    lut = rng.random(256)
    cid = (row[:, None] * 13 + np.floor(X / 0.4).astype(int) * 7) % 256
    v = 0.58 + 0.06 * lut[cid] + 0.07 * (fbm(n, 16, rng, 4) - 0.5)
    v = np.where(joint, v * 0.8, v)
    v *= 1 - 0.25 * streaks(n, rng, strength=1.0)
    moss = np.clip((fbm(n, 3, rng, 4) - 0.55) * 3, 0, 1) * np.linspace(0.2, 1, n)[:, None]
    rgb = grey3(v)
    rgb[..., 0] *= 1 - 0.1 * moss; rgb[..., 2] *= 1 - 0.18 * moss
    save("Block", rgb, normal_from_height(np.where(joint, 0.0, 1.0), 2.0))


def tex_concrete():
    """Plain cast concrete, grey, with formwork tie holes; covers 4 x 4 m (tiling 0.25)."""
    rng = np.random.default_rng(109); n = 1024
    v = 0.62 + 0.08 * (fbm(n, 5, rng, 6) - 0.5) + 0.03 * (rng.random((n, n)) - 0.5)
    v *= 1 - 0.3 * streaks(n, rng, strength=1.0)
    img = to_img(grey3(v)); d = ImageDraw.Draw(img)
    for y in range(0, n, 154):
        for x in range(0, n, 230):
            d.ellipse([x + 100, y + 70, x + 106, y + 76], fill=(110, 110, 108))
    save("Concrete", img)


def tex_yard():
    """U1 round 2 (R§2.3, R§2.5): pierced decorative block row (化粧ブロック), contact-shadow decal, oil stain decal.
    BlockPierced: 1024 x 128 px = 1.6 x 0.2 m (four 390 x 190 blocks on the 400 x 200 module, square pixels so the round
    openings stay round; alpha 0 in the openings). ContactShadow: black, alpha 0.62 at v = 0 fading to 0 at v = 1 (same curve
    as the streets owner's wall-foot decal, own noise). OilStain: black soft blob, alpha up to 0.42."""
    rng = np.random.default_rng(131)
    W_, H_ = 1024, 128
    px = W_ / 1.6
    yy, xx = np.mgrid[0:H_, 0:W_]
    xm, ym = xx / px, yy / px                       # metres, y from the top of the row
    bx = xm % 0.4
    joint = (bx < 0.005) | (bx > 0.395) | (ym < 0.005) | (ym > 0.195)
    a = np.ones((H_, W_))
    for cx in (0.1, 0.3):                           # two round openings per block, 0.13 m across
        r = np.hypot(bx - cx, ym - 0.1)
        a[r < 0.065] = 0.0
    lut = rng.random(64)
    v = 0.58 + 0.05 * lut[(np.floor(xm / 0.4).astype(int) * 7) % 64] + 0.05 * (rng.random((H_, W_)) - 0.5)
    v = np.where(joint, 0.40, v)
    save("BlockPierced", grey3(v), alpha=a)
    n = 256
    vv = np.linspace(1, 0, n)[:, None] * np.ones((1, n))     # image row 0 = v 1
    noise = tnoise(n, 24, 1, rng)[0][None, :]
    save("ContactShadow", np.zeros((n, n, 3)), alpha=np.clip(0.62 * (1 - vv) ** 1.7 * (0.85 + 0.15 * noise), 0, 1))
    yy, xx = np.mgrid[0:n, 0:n] / (n - 1) * 2 - 1
    r = np.hypot(xx * 1.0, yy * 1.35)
    blob = np.clip(1.0 - r, 0, 1) ** 1.4
    mott = 0.55 + 0.45 * fbm(n, 6, rng, 4)
    save("OilStain", np.zeros((n, n, 3)), alpha=np.clip(0.42 * blob * mott * 1.6, 0, 0.42))


def tex_wall_marks():
    import shop_textures
    shop_textures.tex_wall_marks()


ALL = [tex_brick, tex_mosaic, tex_louvre, tex_block, tex_concrete, tex_yard,
       tex_wall_marks]
