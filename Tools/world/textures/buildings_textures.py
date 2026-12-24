"""buildings_textures.py - procedural textures for the Iwatsuki buildings (owner: buildings; WORLD.md, W§4, W§5a, W§8).

Run:  /home/user/bpyvenv/bin/python Tools/world/textures/buildings_textures.py
(buildings.py runs it first, so one command rebuilds everything.)

Everything is own work: numpy noise and Pillow drawing, fixed seeds, no external images. Japanese text on signs is
rendered with Noto Sans / Serif CJK JP (SIL OFL 1.1, /usr/share/fonts/opentype/noto/). Every sign text is an invented
shop name from the layout (Tools/world/layout/NAMES.md) or an allowed public name (岩槻駅, 岩槻人形博物館, 時の鐘).

Outputs: Assets/Iwatsuki/Art/Textures/Bldg_<Name>/Bldg_<Name>_Color.png (+ _Normal, _Emission) and
Assets/Iwatsuki/Art/Textures/Bldg_Signs/Bldg_Signs_index.json (atlas rectangles, read by buildings.py).
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
TEX = os.path.join(REPO, "Assets", "Iwatsuki", "Art", "Textures")
LAYOUT = os.path.join(REPO, "Assets", "Iwatsuki", "Layout", "iwatsuki_layout.json")
FONT_DIR = "/usr/share/fonts/opentype/noto"
SANS_B = os.path.join(FONT_DIR, "NotoSansCJK-Bold.ttc")
SANS_R = os.path.join(FONT_DIR, "NotoSansCJK-Regular.ttc")
SERIF_B = os.path.join(FONT_DIR, "NotoSerifCJK-Bold.ttc")
JP = 0  # face index of the JP face in the Noto CJK collections


def log(*a):
    print("[bldg-tex]", *a)
    sys.stdout.flush()


# ----------------------------------------------------------------------------------------------- noise helpers
def tnoise(n, cx, cy, rng, smooth=True):
    """Tileable value noise, n x n pixels, cx x cy cells, values 0..1."""
    g = rng.random((cy, cx))
    ys = np.arange(n) * cy / n
    xs = np.arange(n) * cx / n
    y0 = np.floor(ys).astype(int); x0 = np.floor(xs).astype(int)
    fy = ys - y0; fx = xs - x0
    if smooth:
        fy = fy * fy * (3 - 2 * fy); fx = fx * fx * (3 - 2 * fx)
    y1 = (y0 + 1) % cy; x1 = (x0 + 1) % cx
    a = g[np.ix_(y0, x0)]; b = g[np.ix_(y0, x1)]; c = g[np.ix_(y1, x0)]; d = g[np.ix_(y1, x1)]
    fx = fx[None, :]; fy = fy[:, None]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def fbm(n, base, rng, octaves=5, aniso=(1, 1)):
    out = np.zeros((n, n)); amp = 1.0; tot = 0
    for o in range(octaves):
        c = base * (2 ** o)
        out += amp * tnoise(n, max(1, int(c * aniso[0])), max(1, int(c * aniso[1])), rng)
        tot += amp; amp *= 0.5
    return out / tot


def streaks(n, rng, count=60, strength=1.0):
    """Vertical rain streaks (0 = none, 1 = dark), tileable horizontally, fading downwards."""
    col = tnoise(n, 96, 1, rng)[0]
    col = np.clip((col - 0.55) * 3, 0, 1)
    ys = np.linspace(0, 1, n)[:, None]
    fade = np.clip(1.0 - ys * 0.6, 0, 1)
    s = col[None, :] * fade
    s *= 0.6 + 0.4 * fbm(n, 4, rng, 3, aniso=(4, 1))
    return np.clip(s * strength, 0, 1)


def to_img(rgb):
    return Image.fromarray(np.clip(rgb * 255 + 0.5, 0, 255).astype(np.uint8))


def normal_from_height(h, strength=4.0):
    """Tileable normal map (OpenGL convention, +Y up, as Unity expects)."""
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5 * strength
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5 * strength
    nx = -dx; ny = dy; nz = np.ones_like(h)
    l = np.sqrt(nx * nx + ny * ny + nz * nz)
    return np.stack([nx / l * 0.5 + 0.5, ny / l * 0.5 + 0.5, nz / l * 0.5 + 0.5], -1)


def half(a):
    """Mean of 2 x 2 pixels: soft surfaces that are never seen from near are stored at half size (P3: pays for doors, siding and porch tiles)."""
    return (a[0::2, 0::2] + a[1::2, 0::2] + a[0::2, 1::2] + a[1::2, 1::2]) / 4


def save(name, color, normal=None, emission=None, alpha=None):
    d = os.path.join(TEX, "Bldg_" + name)
    os.makedirs(d, exist_ok=True)
    if isinstance(color, np.ndarray):
        img = to_img(color)
    else:
        img = color
    if alpha is not None:
        img = img.convert("RGB")
        a = Image.fromarray(np.clip(alpha * 255 + 0.5, 0, 255).astype(np.uint8))
        img.putalpha(a)
    img.save(os.path.join(d, f"Bldg_{name}_Color.png"), optimize=True)
    if normal is not None:
        to_img(normal).save(os.path.join(d, f"Bldg_{name}_Normal.png"), optimize=True)
    if emission is not None:
        (to_img(emission) if isinstance(emission, np.ndarray) else emission).save(
            os.path.join(d, f"Bldg_{name}_Emission.png"), optimize=True)


def grey3(v):
    return np.repeat(v[..., None], 3, -1)


# ----------------------------------------------------------------------------------------------- wall surfaces
def tex_mortar():
    """Near-white mortar / stucco; tinted per material (beige, grey, white). Covers 4 x 4 m (tiling 0.25)."""
    rng = np.random.default_rng(101); n = 1024
    base = 0.86 + 0.08 * (fbm(n, 4, rng, 6) - 0.5) + 0.05 * (rng.random((n, n)) - 0.5)
    s = streaks(n, rng, strength=0.6)
    s = np.asarray(Image.fromarray((s * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3))) / 255.0
    base = base * (1 - 0.16 * s)
    blot = np.clip((fbm(n, 3, rng, 4) - 0.6) * 2.5, 0, 1)
    base *= 1 - 0.08 * blot
    h = fbm(n, 32, rng, 3)
    save("Mortar", grey3(base), normal_from_height(h, 1.5))


def tex_siding():
    """Corrugated metal siding, vertical ribs 76 mm pitch, covers 2 x 2 m (tiling 0.5). Tinted (grey-white / galvalume)."""
    rng = np.random.default_rng(102); n = 1024
    x = np.arange(n) / n * 2.0  # metres
    rib = 0.5 + 0.5 * np.cos(2 * math.pi * x / (2.0 / 26))
    h = np.tile(rib[None, :], (n, 1))
    shade = 0.80 + 0.14 * rib[None, :] + 0.04 * (fbm(n, 6, rng, 4) - 0.5)
    shade = shade * (1 - 0.18 * streaks(n, rng, strength=0.8))
    # horizontal panel lap every 1 m
    y = np.arange(n)
    lap = (np.abs((y % 512) - 0) < 3)[:, None]
    shade = np.where(lap, shade * 0.75, shade)
    save("Siding", grey3(shade), normal_from_height(h, 6.0))


def tex_panel():
    """White wall panels 0.91 x 3 m with sealed joints, covers 4 x 4 m (tiling 0.25)."""
    rng = np.random.default_rng(103); n = 1024
    v = 0.90 + 0.04 * (fbm(n, 6, rng, 4) - 0.5)
    v *= 1 - 0.15 * streaks(n, rng, strength=0.7)
    xs = np.arange(n) / n * 4.0
    joint_x = (np.abs((xs + 0.455) % 0.91 - 0.455) < 0.008)
    ys = np.arange(n) / n * 4.0
    joint_y = (np.abs((ys + 1.5) % 3.0 - 1.5) < 0.008)
    j = joint_x[None, :] | joint_y[:, None]
    v = np.where(j, v * 0.62, v)
    h = np.where(j, 0.0, 1.0)
    save("Panel", grey3(v), normal_from_height(h.astype(float), 2.0))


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


def tex_siding_brick():
    """Ceramic siding of the last thirty years (yogyo-kei): boards of 455 mm with a pressed brick bond, 24 x 8 bricks on 1.82 x 1.82 m, off-white; the
    materials tint it. Shade from brick to brick, thin shadow in the joints, a lap line per board. (P3, graphics loop r2)"""
    rng = np.random.default_rng(1310); n = 1024
    y, x = np.mgrid[0:n, 0:n] / n
    row = np.floor(y * 24).astype(int); fy = (y * 24) % 1
    X = (x * 8 + 0.5 * (row % 2)) % 8; col = np.floor(X).astype(int); fx = X % 1
    ex = np.minimum(fx, 1 - fx) * 227.5; ey = np.minimum(fy, 1 - fy) * 75.8                 # mm to the edge of the brick
    e = np.minimum(ex, ey)
    lut = rng.random((24, 8)); lut2 = rng.random((24, 8))
    t = lut[row, col]
    v = 0.885 + 0.10 * (t - 0.5) - np.where(lut2[row, col] < 0.10, 0.085, 0.0)
    grain = fbm(n, 40, rng, 4)
    v = v * (0.96 + 0.08 * grain) + 0.03 * (rng.random((n, n)) - 0.5)
    v = v * np.where(e < 3.2, 0.74 + 0.05 * e, 1.0) * np.where((ey < 7) & (fy > 0.5), 0.93, 1.0)          # joint, shadow under each course
    lap = (row % 6 == 5) & (fy > 0.93)
    v = np.where(lap, v * 0.70, v)
    v *= 1 - 0.12 * streaks(n, rng, strength=0.6)
    warm = 0.02 * (lut2[row, col] - 0.5)
    h = np.clip(e / 6.0, 0, 1) * (0.80 + 0.20 * t) + 0.16 * grain - 0.25 * lap
    save("SidingBrick", np.clip(np.stack([v + warm, v, v - warm], -1), 0, 1), normal_from_height(h, 3.2))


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


def tex_timber():
    """Dark vertical timber boards 180 mm, covers 2 x 2 m (tiling 0.5)."""
    rng = np.random.default_rng(106); n = 1024
    xs = np.arange(n) / n * 2.0
    bw = 2.0 / 11
    bid = np.floor(xs / bw).astype(int)
    lut = rng.random(64)
    grain = fbm(n, 4, rng, 5, aniso=(8, 0.5))
    v = 0.17 + 0.05 * lut[bid][None, :] + 0.05 * (grain - 0.5)
    gap = ((xs % bw) < 0.006)[None, :].repeat(n, 0)
    v = np.where(gap, 0.05, v)
    rgb = np.stack([v * 1.15, v * 0.92, v * 0.72], -1)
    h = np.where(gap, 0.0, 1.0) + 0.2 * grain
    save("Timber", rgb, normal_from_height(h, 3.0))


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


# ----------------------------------------------------------------------------------------------- roofs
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


# ----------------------------------------------------------------------------------------------- openings
def tex_shutter():
    """Grey steel roll-up shutter slats, 75 mm pitch, horizontal; covers 1 x 1 m (tiling 1)."""
    rng = np.random.default_rng(113); n = 512
    ys = np.arange(n) / n
    f = (ys % (1 / 13)) * 13
    prof = np.sin(f * math.pi) ** 0.6
    v = 0.52 + 0.18 * prof[:, None] + 0.04 * (fbm(n, 4, rng, 4, aniso=(0.3, 3)) - 0.5)
    v *= 1 - 0.12 * streaks(n, rng, strength=0.7)
    save("Shutter", grey3(v), normal_from_height(np.tile(prof[:, None], (1, n)), 5.0))


def tex_amado():
    """Closed amado rain-shutter panels (UV 0..1 per window): two panels, embossed horizontal ribs, frame."""
    rng = np.random.default_rng(114); n = 512
    ys = np.arange(n) / n
    rib = (np.sin(ys * 2 * math.pi * 14) * 0.5 + 0.5)[:, None]
    v = 0.60 + 0.08 * rib + 0.03 * (fbm(n, 4, rng, 3) - 0.5)
    v = np.tile(v, (1, 1)) * np.ones((1, n))
    img = to_img(grey3(v)); d = ImageDraw.Draw(img)
    d.rectangle([0, 0, n - 1, n - 1], outline=(120, 120, 118), width=10)
    d.line([n // 2, 0, n // 2, n], fill=(95, 95, 92), width=6)
    save("Amado", img, normal_from_height(np.tile(rib, (1, n)), 3.0))


def _sash_frame(d, n, x0, y0, x1, y1, col=(176, 178, 176)):
    """Aluminium two-pane sliding sash drawn on a cell."""
    w = x1 - x0
    d.rectangle([x0, y0, x1, y1], outline=col, width=max(3, n // 64))
    d.rectangle([x0 + w // 2 - n // 90, y0, x0 + w // 2 + n // 90, y1], fill=col)
    # sliding pane meeting rails slightly offset
    d.line([x0 + w // 2 + n // 60, y0, x0 + w // 2 + n // 60, y1], fill=tuple(int(c * 0.74) for c in col), width=2)


_THINGS = {}


def _things(i, h, blur=0.0):
    """Silhouette i of win_things.py (0..1, 1 = something stands there) at cell size h."""
    import win_things
    if h not in _THINGS:
        _THINGS[h] = 1.0 - win_things.things(h * 4)
    o = _THINGS[h][(i // 4) * h:(i // 4 + 1) * h, (i % 4) * h:(i % 4 + 1) * h]
    if blur:
        o = np.asarray(Image.fromarray((o * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(blur)), float) / 255
    return o[..., None]


def _win_cell(kind, k, h, rng):
    """One window cell (h x h, RGB 0..1). kind "dark" (unlit glass) or "lit" (lit room). U2 fill: 16 cells per atlas, rows
    0: plain glass / room, 1: lace and curtains, 2: blinds, screens, shoji, 3: small frosted (bath, toilet, stair)."""
    yy, xx = np.mgrid[0:h, 0:h] / h
    g = yy
    def cur(col, folds=9, amp=0.22):
        f = 1 - amp + amp * np.sin(xx * 2 * math.pi * folds + 0.4 * np.sin(yy * 7)) ** 2
        return np.stack([f * col[0], f * col[1], f * col[2]], -1)
    if kind == "dark":
        room = np.stack([0.10 + 0.10 * (1 - g), 0.11 + 0.10 * (1 - g), 0.13 + 0.12 * (1 - g)], -1)
        # P3 (graphics loop r2): things on the sill catch the last light of the street against the dark room (win_things.py)
        onsill = lambda a, i, c=(0.30, 0.29, 0.27): a * (1 - 0.8 * _things(i, h)) + np.array(c) * 0.8 * _things(i, h) * (1.15 - 0.5 * yy)[..., None]
        if k == 0:
            a = onsill(room, 4, (0.24, 0.30, 0.22))
        elif k == 1:     # room with a cupboard, books and a beckoning cat on the sill
            a = room.copy()
            a[(yy > 0.40) & (xx > 0.55) & (xx < 0.92)] *= 0.6
            a = onsill(a, 3, (0.36, 0.33, 0.28))
        elif k == 2:     # brighter sky reflection, diagonal sheen
            sheen = 0.10 * np.clip(1 - np.abs((xx + yy) - 0.9) * 4, 0, 1)
            a = room + (0.10 * (1 - g) + sheen)[..., None]
        elif k == 3:     # beige curtains half drawn, dark gap
            a = room.copy(); m = (xx < 0.35) | (xx > 0.75)
            a = onsill(a, 1, (0.24, 0.31, 0.22)); a[m] = cur((0.62, 0.55, 0.44))[m]
        elif k == 4:     # lace
            lace = 0.30 + 0.06 * np.sin(xx * 60 * math.pi)
            a = np.stack([lace, lace * 0.98, lace * 0.95], -1)
        elif k == 5:     # lace with side drapes
            lace = 0.32 + 0.05 * np.sin(xx * 60 * math.pi)
            a = np.stack([lace, lace * 0.98, lace * 0.95], -1); m = (xx < 0.16) | (xx > 0.84)
            a[m] = cur((0.55, 0.42, 0.32), 14)[m]
        elif k == 6:     # drawn curtain, pale green
            a = cur((0.42, 0.50, 0.40))
        elif k == 7:     # drawn curtain, pale blue with a band pattern
            a = cur((0.40, 0.46, 0.56)); a[((yy * 10) % 1) < 0.12] *= 1.25
        elif k == 8:     # venetian blinds
            bl = 0.25 + 0.08 * ((np.arange(h) // max(2, h // 56)) % 2)[:, None] * np.ones((1, h))
            a = np.stack([bl, bl, bl * 1.02], -1)
        elif k == 9:     # roll screen half down
            a = onsill(room, 2, (0.32, 0.30, 0.26)); m = yy < 0.55
            a[m] = [0.46, 0.45, 0.42]; a[(yy > 0.54) & (yy < 0.57)] = [0.3, 0.3, 0.3]
        elif k == 10:    # shoji paper behind the glass (unlit)
            a = np.stack([0.50 + 0 * xx, 0.48 + 0 * xx, 0.42 + 0 * xx], -1)
            a[((xx * 6) % 1 < 0.04) | ((yy * 8) % 1 < 0.03)] = [0.24, 0.20, 0.16]
        elif k == 11:    # vertical blinds
            vb = 0.34 + 0.06 * (((xx * 14) % 1) < 0.5)
            a = np.stack([vb, vb * 0.99, vb * 0.96], -1)
        else:            # small: frosted variants
            fr = 0.42 + 0.05 * tnoise(h, 32, 32, rng)
            a = np.stack([fr, fr * 1.01, fr * 1.03], -1)
            if k == 13:  # bottles on the bath sill
                a = a * (1 - 0.34 * _things(2, h, 6.0))
            elif k == 14:  # wired glass
                a[((xx * 16) % 1 < 0.05) | ((yy * 16) % 1 < 0.05)] *= 0.75
            elif k == 15:  # patterned glass, darker
                a = a * (0.82 + 0.1 * np.sin(xx * 90)[..., None] * np.sin(yy * 90)[..., None])
    else:
        # LI-13 (graphics loop r1): sixteen different rooms, columns from dim to bright. Colours as seen (the material colour is a warm
        # white); shader Iwatsuki/Window draws rows 0 and 1 as real rooms in the mean colour and brightness of the cell. No figures.
        def spot(cx, cy, r, q=2.0):
            return 1 / (1 + (((xx - cx) ** 2 + (yy - cy) ** 2) / r ** 2)) ** q
        def rgb(v, c):
            return np.stack([v * c[0], v * c[1], v * c[2]], -1)
        AMB, WRM, NEU, COO, TVB = (1.0, 0.66, 0.34), (1.0, 0.77, 0.50), (1.0, 0.88, 0.70), (0.82, 0.97, 1.0), (0.42, 0.66, 1.0)
        folds = 0.80 + 0.20 * np.sin(xx * 2 * math.pi * 9 + 0.5 * np.sin(yy * 7)) ** 2
        if k == 0:       # drawn curtains, a floor lamp somewhere behind them
            a = rgb(folds * (0.30 + 0.75 * spot(0.72, 0.55, 0.42)), AMB)
        elif k == 1:     # corner lamp, dark cupboard, a picture on the wall
            v = 0.16 + 0.95 * spot(0.80, 0.48, 0.24, 1.2)
            v = np.where((xx < 0.34) & (yy > 0.30), v * 0.35, v); v = np.where((np.abs(xx - 0.52) < 0.07) & (np.abs(yy - 0.28) < 0.09), v * 0.5, v)
            a = rgb(v, WRM); a[(np.abs(xx - 0.80) < 0.07) & (np.abs(yy - 0.50) < 0.08)] = (1.0, 0.84, 0.60)
        elif k == 2:     # ceiling lamp, half drawn curtain at the left
            v = 0.34 + 0.55 * spot(0.60, 0.02, 0.42, 1.0) - 0.16 * yy
            v = np.where((xx > 0.62) & (yy > 0.52), v * 0.5, v)
            a = rgb(v, NEU); m = xx < 0.34; a[m] = rgb(folds * (0.30 + 0.25 * xx / 0.34), WRM)[m]
        elif k == 3:     # television in a dark room
            v = 0.10 + 0.62 * spot(0.30, 0.66, 0.30, 1.1)
            a = rgb(v, TVB); a[(np.abs(xx - 0.30) < 0.10) & (np.abs(yy - 0.68) < 0.075)] = (0.62, 0.86, 1.0)
            m = xx > 0.80; a[m] = rgb(folds * 0.16, (0.7, 0.75, 1.0))[m]
        elif k == 4:     # lace, one lamp low behind it
            a = rgb((0.22 + 0.70 * spot(0.28, 0.72, 0.26, 1.3)) * (0.88 + 0.12 * np.sin(xx * 90)), AMB)
        elif k == 5:     # lamp behind a thin curtain
            a = rgb((0.30 + 0.75 * spot(0.66, 0.40, 0.30, 1.2)) * folds, WRM)
        elif k == 6:     # lace and ceiling light
            a = rgb((0.62 - 0.26 * yy) * (0.90 + 0.10 * np.sin(xx * 90)), NEU); m = (xx < 0.15) | (xx > 0.87); a[m] = rgb(folds * 0.42, (0.80, 0.90, 0.62))[m]
        elif k == 7:     # curtain half drawn, bright room beside it
            v = 0.42 + 0.60 * spot(0.35, 0.05, 0.45, 1.0) - 0.18 * yy
            a = rgb(v, WRM); m = xx > 0.52; a[m] = rgb(folds * 0.52, (1.0, 0.62, 0.42))[m]
        elif k == 8:     # paper screen (shoji)
            a = rgb(0.40 + 0.50 * spot(0.55, 0.45, 0.5, 1.0), (1.0, 0.80, 0.54))
            a[((xx * 6) % 1 < 0.05) | ((yy * 8) % 1 < 0.035)] *= 0.32
        elif k == 9:     # slats, light between them
            sl = 0.30 + 0.55 * ((np.arange(h) // max(2, h // 44)) % 2)[:, None] * np.ones((1, h))
            a = rgb(sl * (0.75 + 0.35 * spot(0.35, 0.35, 0.4, 1.0)), NEU)
        elif k == 10:    # roller blind two thirds down, lamp above, dim room under it
            a = rgb(0.52 + 0.45 * spot(0.5, 0.08, 0.6, 1.0), (1.0, 0.86, 0.66)); m = yy > 0.66; a[m] = rgb(0.26 + 0 * xx, WRM)[m]; a[(yy > 0.65) & (yy < 0.675)] *= 0.3
        elif k == 11:    # kitchen: cold tube, bottles and a pan on the sill
            v = 0.80 - 0.34 * yy + 0.4 * (yy < 0.07)
            a = rgb(v, COO)
            a = a * (1 - 0.80 * _things(9, h, 1.5))
        else:            # small frosted panes: bath, bottles on the sill, cold stair, patterned
            fr = 0.86 + 0.10 * tnoise(h, 32, 32, rng)
            a = rgb(fr * (0.40 + 0.75 * spot(0.5, 0.05, 0.7, 1.0)), (AMB, WRM, COO, NEU)[k - 12])
            if k == 13:
                a = a * (1 - 0.52 * _things(2, h, 6.0))
            elif k == 14:
                a[((xx * 16) % 1 < 0.05) | ((yy * 16) % 1 < 0.05)] *= 0.7
            elif k == 15:
                a = a * (0.85 + 0.12 * np.sin(xx * 90)[..., None] * np.sin(yy * 90)[..., None])
    return np.clip(a + 0.02 * (tnoise(h, 8, 8, rng)[..., None] - 0.5), 0, 1)


# mean of each row family = mean of the U1 2 x 2 cell it replaces (dark 0.252 / 0.359 / 0.356 / 0.489; lit colour 0.616 / 0.381 /
# 0.385 / 0.710, emission 0.479 / 0.256 / 0.260 / 0.569), so the walk means do not move
WIN_ROW_MEANS = {"dark": (0.252, 0.359, 0.356, 0.489), "lit": (0.616, 0.381, 0.385, 0.710), "em": (0.392, 0.270, 0.270, 0.410)}


# LI-13: brightness of the sixteen lit cells inside their row (columns: dim, curtained ... bright), times the row's mean above
WIN_LIT_CELL = ((0.65, 0.90, 1.30, 0.80), (0.60, 0.90, 1.20, 1.30), (0.70, 0.95, 1.25, 1.10), (0.75, 1.00, 0.85, 1.30))
WIN_LIT_TINT = (0.95, 0.90, 0.80)       # emission colour of the warm window materials (buildings.py); it was (0.95, 0.74, 0.48)


def tex_windows():
    """Window atlases, U2 fill: 4 x 4 variants per texture, 2048 px (512 px cells as before). Rows: 0 plain glass / room seen
    through, 1 lace and curtains, 2 blinds / roll screen / shoji / vertical blinds, 3 small frosted (bath, toilet, wired, patterned).
    buildings.py picks the row as before (rng) and the column with the U2 generator. WinDark (unlit), WinLit (+ Emission), same
    layout (the evening-only windows' _Night state shows WinDark with the same UVs). Each row, sash frames included, has the mean
    of the U1 cell it replaces (WIN_ROW_MEANS)."""
    rng = np.random.default_rng(115); n = 2048; h = n // 4
    fr_im = Image.new("RGB", (n, n)); fe_im = Image.new("RGB", (n, n))
    for dd, col in ((ImageDraw.Draw(fr_im), (176, 178, 176)), (ImageDraw.Draw(fe_im), (0, 0, 0))):
        for row in range(4):
            for c in range(4):
                _sash_frame(dd, n // 2, c * h + 4, row * h + 4, c * h + h - 5, row * h + h - 5, col=col)
    fr_rgb = np.asarray(fr_im) / 255.0
    frame = fr_rgb.max(-1) > 0
    fe_rgb = np.asarray(fe_im) / 255.0

    def fit(img, fr_src, tgt_key):
        for row in range(4):
            blk = img[row * h:(row + 1) * h]
            fm = frame[row * h:(row + 1) * h]
            blk[fm] = fr_src[row * h:(row + 1) * h][fm]
            tgt = WIN_ROW_MEANS[tgt_key][row] * blk.size
            free = ~fm
            for _ in range(4):                    # clipping takes a little off: repeat
                s_ = (tgt - blk[fm].sum()) / max(1e-6, blk[free].sum())
                blk[free] = np.clip(blk[free] * s_, 0, 1 if tgt_key != "em" else 4)
        return img
    outs = {}   # "em" row means: 0.479 / 0.256 / 0.260 / 0.569 of U1 x 0.82 (LI-13: the colour moved from the material into the cells),
    #             curtained rows a little brighter, small frosted windows a little darker
    for kind in ("dark", "lit"):
        img = np.zeros((n, n, 3))
        for row in range(4):
            for c in range(4):
                cell = _win_cell(kind, row * 4 + c if row < 3 else 12 + c, h, rng)
                if kind == "lit":
                    cell = cell / cell.mean() * WIN_LIT_CELL[row][c] * WIN_ROW_MEANS["em"][row]
                img[row * h:(row + 1) * h, c * h:(c + 1) * h] = cell
        em = img.copy() if kind == "lit" else None
        img = fit(img, fr_rgb, kind)
        if em is not None:
            # same light as before through the whiter material colour: (0.95 + 0.74 + 0.48) / (0.95 + 0.90 + 0.80) of the old row means
            em = fit(em * 0.82, fe_rgb, "em")
            top = em.max(-1, keepdims=True)       # lamps roll off below white and keep their hue
            em = em * np.where(top > 0.62, (0.62 + 0.30 * (1 - np.exp(-(top - 0.62) / 0.30))) / np.maximum(top, 1e-6), 1.0)
        outs[kind] = (img, em)
    save("WinDark", outs["dark"][0])
    # P3: the colour of a lit pane hardly shows (the room is emission): half size, and its alpha channel is the picture of the things on the sill,
    # which the shader Iwatsuki/Window hangs behind the glass of rooms (win_things.py)
    import win_things
    save("WinLit", to_img(outs["lit"][0]).resize((n // 2, n // 2), Image.LANCZOS), emission=outs["lit"][1], alpha=win_things.things(n // 2))


def tex_shopfront():
    """Picture fronts that have no room of their own (ST-9): ShopFront 2 x 2 = offices and shops with drawn blinds, a half drawn curtain, a
    counter in the dark, plants (goods in the part that shader Iwatsuki/Window repeats as shelves: glass.json _ShopPic). The convenience store has a
    real room since graphics loop r2 (tex_store_goods)."""
    import shop_textures as st
    n = 1024; h = n // 2
    img = st.closed_fronts(n)
    d = ImageDraw.Draw(img)
    for k in range(4):
        _sash_frame(d, n, (k % 2) * h + 3, (k // 2) * h + 3, (k % 2) * h + h - 4, (k // 2) * h + h - 4, col=(60, 60, 60))
    a = np.asarray(img, float) / 255
    m = Image.new("RGB", (n, n)); dm = ImageDraw.Draw(m)
    for k in range(4):
        _sash_frame(dm, n, (k % 2) * h + 3, (k // 2) * h + 3, (k % 2) * h + h - 4, (k // 2) * h + h - 4, col=(255, 255, 255))
    fr = np.asarray(m).max(-1) > 100
    save("ShopFront", img, emission=to_img(np.clip(a * 0.9, 0, 1) * (~fr)[..., None]))


def tex_doors():
    """Door atlas 4 x 2 and what shines through the doors in the evening: door_textures.py (graphics loop r2, FR-310)."""
    import door_textures
    door_textures.tex_doors(); door_textures.tex_porch_tile()


def tex_acunit():
    """Front of an AC outdoor unit: fan grille (right), louvres (left). 256 x 256, UV 0..1."""
    n = 256
    img = Image.new("RGB", (n, n), (214, 212, 204)); d = ImageDraw.Draw(img)
    cx, cy, r = 160, 128, 82
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(60, 60, 60))
    for k in range(1, 8):
        rr = r * k / 8
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=(170, 170, 165), width=2)
    for a in range(0, 360, 30):
        d.line([cx, cy, cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))], fill=(170, 170, 165), width=2)
    for y in range(40, 220, 12):
        d.line([20, y, 70, y], fill=(150, 150, 145), width=4)
    d.rectangle([0, 0, n - 1, n - 1], outline=(160, 158, 150), width=4)
    save("ACUnit", img)


def tex_cutouts():
    """Alpha-cutout textures: balcony rail (alu bars), black steel fence, window grille, scaffold net, wooden lattice."""
    # balcony rail: covers 1 m along x, full height in v (0..1); top rail drawn by geometry
    n = 512
    a = np.zeros((n, n)); rgb = np.ones((n, n, 3)) * 0.78
    for x in range(0, n, 51):
        a[:, x:x + 9] = 1
    a[:14, :] = 1; a[-14:, :] = 1
    save("Rail", rgb, alpha=a)
    # black steel bar fence: bars every 0.12 m, covers 1 m x full height
    a = np.zeros((n, n)); rgb = np.ones((n, n, 3)) * 0.06
    for x in range(0, n, 61):
        a[:, x:x + 8] = 1
    a[:18, :] = 1; a[-18:, :] = 1; a[n // 2 - 4:n // 2 + 4, :] = 1
    save("Fence", rgb, alpha=a)
    # window grille (men-goshi): vertical alu bars, frame
    a = np.zeros((n, n)); rgb = np.ones((n, n, 3)) * 0.70
    for x in range(0, n, 46):
        a[:, x:x + 8] = 1
    a[:12, :] = 1; a[-12:, :] = 1; a[:, :12] = 1; a[:, -12:] = 1
    save("Grille", rgb, alpha=a)
    # scaffold mesh sheet: dark grey-green net, 2 m x 2 m (tiling 0.5). A quarter of it is holes: with 46 % the smaller pictures of the page lay just at the cut-off
    # of the cutout, and under the street lamp (FR-713) the sheet broke into pale dots, "a tall sign nobody can read". Now they stay closed; folds and dust are drawn.
    rng = np.random.default_rng(117); n = 512
    yy, xx = np.mgrid[0:n, 0:n]
    holes = ((xx % 8) < 4) & ((yy % 8) < 4)
    a = np.where(holes, 0.0, 1.0)
    tear = np.clip((fbm(n, 4, rng, 4) - 0.7) * 6, 0, 1)
    a = np.where(tear > 0.5, 0.0, a)
    v = 0.235 + 0.05 * fbm(n, 6, rng, 3)
    sag = 0.030 * np.sin(2 * np.pi * (4 * xx / n + 0.16 * np.sin(2 * np.pi * yy / n))) + 0.016 * np.sin(2 * np.pi * (11 * xx / n + 0.2 * np.sin(4 * np.pi * yy / n)))
    v = v + sag - 0.05 * np.clip(fbm(n, 3, rng, 4) - 0.45, 0, 1)
    v = np.where((yy % 256) < 7, v * 0.72, v)                    # the rope through the eyelets, every metre
    rgb = np.stack([v * 0.88, v, v * 0.94], -1)
    save("ScaffoldNet", rgb, alpha=a)
    # machiya lattice (koshi): dense vertical dark timber bars, 1 m x full height
    n = 512
    a = np.zeros((n, n)); rgb = np.stack([np.full((n, n), 0.20), np.full((n, n), 0.15), np.full((n, n), 0.11)], -1)
    for x in range(0, n, 26):
        a[:, x:x + 14] = 1
    a[:16, :] = 1; a[-16:, :] = 1
    save("Lattice", rgb, alpha=a)


def tex_curtainwall():
    """Glazed curtain wall (station passage, civic glass), mullions every 1.5 m, covers 3 x 3 m (tiling 1/3).
    Emission = lit interior (ceiling strips) for the station concourse and the hall café."""
    rng = np.random.default_rng(118); n = 1024
    g = np.linspace(0, 1, n)[:, None] * np.ones((1, n))
    v = 0.14 + 0.10 * (1 - g) + 0.03 * (fbm(n, 3, rng, 3) - 0.5)
    rgb = np.stack([v * 0.95, v * 1.0, v * 1.08], -1)
    px = np.arange(n)
    mull = ((px % (n // 2)) < 10)
    rgb[mull[None, :].repeat(n, 0)] = [0.32, 0.33, 0.34]
    rgb[mull[:, None].repeat(n, 1)] = [0.32, 0.33, 0.34]
    em = np.zeros_like(rgb)
    band = ((px % (n // 2)) > 40) & ((px % (n // 2)) < 70)
    em[band, :] = [0.95, 0.93, 0.85]
    lower = (px > n * 0.55)
    em[lower, :] = np.maximum(em[lower, :], [0.38, 0.34, 0.28])
    em[mull[None, :].repeat(n, 0)] = 0
    em[mull[:, None].repeat(n, 1)] = 0
    save("CurtainWall", rgb, emission=em)


def tex_solar():
    """Solar panel modules (museum roof), 1 x 1.65 m per UV unit (u 0..1, v 0..1 per module)."""
    n = 512
    img = Image.new("RGB", (n, n), (18, 24, 44)); d = ImageDraw.Draw(img)
    for i in range(1, 6):
        d.line([i * n / 6, 0, i * n / 6, n], fill=(70, 78, 95), width=2)
    for j in range(1, 10):
        d.line([0, j * n / 10, n, j * n / 10], fill=(70, 78, 95), width=2)
    d.rectangle([0, 0, n - 1, n - 1], outline=(170, 172, 175), width=8)
    save("Solar", img)


def tex_pilotis_floor():
    """Clinic pilotis car-park floor (W§3.3): red pavers, white bay lines, white arrow, painted bay numbers 25/26.
    Covers 5 x 5 m per UV unit (planar, set in buildings.py)."""
    rng = np.random.default_rng(119); n = 1024
    m = 5.0 / n
    ys = np.arange(n) * m; xs = np.arange(n) * m
    row = np.floor(ys / 0.1).astype(int)
    off = (row % 2) * 0.1
    X = (xs[None, :] + off[:, None])
    joint = ((X % 0.2) < 0.008) | ((ys % 0.1) < 0.008)[:, None]
    v = 0.9 + 0.1 * fbm(n, 12, rng, 3)
    rgb = np.stack([0.48 * v, 0.22 * v, 0.18 * v], -1)
    rgb[joint] *= 0.7
    img = to_img(rgb); d = ImageDraw.Draw(img)
    W = (235, 232, 222)
    d.rectangle([0, 0, 14, n], fill=W); d.rectangle([n // 2 - 7, 0, n // 2 + 7, n], fill=W)
    f = ImageFont.truetype(SANS_B, 150, index=JP)
    for k, txt in enumerate(["25", "26"]):
        d.text((k * n // 2 + n // 4, int(n * 0.83)), txt, font=f, fill=W, anchor="mm")
    for k in range(2):
        cx = k * n // 2 + n // 4
        d.polygon([(cx, 150), (cx - 70, 290), (cx - 25, 290), (cx - 25, 480), (cx + 25, 480), (cx + 25, 290), (cx + 70, 290)], fill=W)
    save("PilotisFloor", img)


def tex_earth():
    """Earth bank with sparse grass (bell tower platform, W§3.7); covers 4 x 4 m."""
    rng = np.random.default_rng(120); n = 1024
    v = fbm(n, 6, rng, 6)
    grass = np.clip((fbm(n, 5, rng, 5) - 0.45) * 3, 0, 1)
    rgb = np.stack([0.36 + 0.1 * v, 0.30 + 0.08 * v, 0.22 + 0.06 * v], -1)
    gcol = np.stack([0.22 + 0.08 * v, 0.30 + 0.1 * v, 0.14 + 0.04 * v], -1)
    rgb = rgb * (1 - grass[..., None]) + gcol * grass[..., None]
    save("Earth", half(rgb))


FACADE_BAYS = (              # rows from the ground up, eight bays of 4.0 m each; storey 2.9 m. Lit cells: FACADE_LIT
    "EWXSWGWK", "WBSWXBLW", "LWXKGXWW", "BWTWPXBW")
#   (row, bay): (kind, brightness, burns at night too)
FACADE_LIT = {(0, 4): ("curtain", 0.42, False), (1, 3): ("lamp", 0.80, True), (1, 5): ("bright", 1.0, False), (2, 3): ("kitchen", 0.55, False),
              (3, 1): ("blind", 0.62, False), (3, 2): ("stair", 0.36, True), (3, 7): ("tv", 0.50, True)}


def tex_backdrop_facade():
    """Backdrop facade atlas, ST-10 (graphics loop r1): 8 x 4 bays of 4.0 m x 2.9 m on 2048 x 1024 px, tiling [1/32, 1/11.6] on metric UVs.
    Near-white wall (tinted per material) with sash windows in several sizes, balcony doors behind a rail, a stair slit, small frosted
    windows, a garage shutter, air conditioners and pipes; 7 of 32 bays lit, every one different and few at full brightness (it was
    28 % of equal yellow panes). EmissionNight: three of them."""
    rng = np.random.default_rng(121)
    S = 2; W, H = 2048 * S, 1024 * S; cw, ch = W // 8, H // 4
    px, pz = cw / 4.0, ch / 2.9
    nz = np.asarray(Image.fromarray((fbm(1024, 8, rng, 5) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), float) / 255
    st = np.asarray(Image.fromarray((streaks(1024, rng, strength=0.7) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), float) / 255
    img = to_img(grey3((0.83 + 0.07 * (nz - 0.5)) * (1 - 0.10 * st))); d = ImageDraw.Draw(img)
    em = Image.new("RGB", (W, H)); en = Image.new("RGB", (W, H))
    yy = np.linspace(0, 1, 240)[:, None]; xx = np.linspace(0, 1, 240)[None, :]
    fo = 0.80 + 0.20 * np.sin(xx * 2 * math.pi * 8 + np.sin(yy * 6)) ** 2

    def pic(kind):
        def sp(cx, cy, r):
            return 1 / (1 + ((xx - cx) ** 2 + (yy - cy) ** 2) / r ** 2)
        if kind == "curtain":
            v, c = fo * (0.45 + 0.55 * sp(0.3, 0.6, 0.4)), (1.0, 0.68, 0.38)
        elif kind == "lamp":
            v, c = 0.16 + 0.95 * sp(0.78, 0.55, 0.22), (1.0, 0.76, 0.46)
        elif kind == "bright":
            v, c = np.where(xx < 0.30, fo * 0.42, 0.95 - 0.40 * yy), (1.0, 0.82, 0.56)
        elif kind == "kitchen":
            v, c = 0.95 - 0.35 * yy, (0.84, 0.96, 1.0)
        elif kind == "blind":
            v, c = 0.55 + 0.45 * ((yy * 15) % 1 < 0.55), (1.0, 0.86, 0.64)
        elif kind == "stair":
            v, c = 0.95 - 0.25 * yy, (0.90, 1.0, 0.94)
        else:
            v, c = 0.16 + 0.85 * sp(0.35, 0.7, 0.28), (0.44, 0.68, 1.0)
        v = v * np.ones((240, 240))
        return np.clip(np.stack([v * q for q in c], -1), 0, 1)

    def pane(j, i, x0, z0, w, h, frame=0.045, box_=False, split=2, glass=None):
        """Window in bay i of storey j: x0 from the bay's left edge, z0 over the floor (metres)."""
        X0, X1 = i * cw + x0 * px, i * cw + (x0 + w) * px
        Y1 = (4 - j) * ch - z0 * pz; Y0 = Y1 - h * pz
        r = lambda dr, e, f: dr.rectangle([X0 - e * px, Y0 - e * pz, X1 + e * px, Y1 + e * pz], fill=f)  # noqa: E731
        if z0 > 0.5:                                                             # rain dirt under the sill
            d.rectangle([X0 - 0.05 * px, Y1 + 0.03 * pz, X1 + 0.05 * px, Y1 + 0.13 * pz], fill=(190, 189, 184))
            for q in (0.0, 0.93):
                d.rectangle([X0 + (X1 - X0) * q, Y1 + 0.1 * pz, X0 + (X1 - X0) * (q + 0.07), Y1 + rng.uniform(0.3, 0.7) * pz], fill=(198, 197, 192))
        r(d, 0.10, (148, 147, 143)); r(d, 0.06, (182, 183, 181))
        lit = FACADE_LIT.get((j, i)) if glass is None else None
        k = rng.random()
        if lit:
            r(d, 0, (52, 48, 44))
            p = to_img(pic(lit[0]) * lit[1]).resize((max(1, int(X1 - X0)), max(1, int(Y1 - Y0))), Image.BILINEAR)
            em.paste(p, (int(X0), int(Y0)))
            if lit[2]:
                en.paste(p, (int(X0), int(Y0)))
        elif glass == "shut" or (glass is None and k < 0.22):                    # rain shutter closed
            r(d, 0, (164, 163, 158))
            for q in range(1, 12):
                yq = Y0 + (Y1 - Y0) * q / 12
                d.line([X0, yq, X1, yq], fill=(136, 135, 131), width=2)
        else:
            g = np.linspace(66, 32, 64)[:, None, None] * np.array([0.88, 0.96, 1.1])
            p = Image.fromarray(np.clip(np.broadcast_to(g, (64, 64, 3)), 0, 255).astype(np.uint8)).resize((max(1, int(X1 - X0)), max(1, int(Y1 - Y0))))
            img.paste(p, (int(X0), int(Y0)))
            if k > 0.55 and glass is None:                                       # pale curtains behind the glass
                cx0, cx1 = (X0, X0 + (X1 - X0) * 0.42) if k < 0.78 else (X0, X1)
                d.rectangle([cx0, Y0, cx1, Y1], fill=(112, 108, 100) if k < 0.9 else (96, 104, 98))
                for q in range(int((cx1 - cx0) / 9)):
                    d.line([cx0 + q * 9, Y0, cx0 + q * 9, Y1], fill=(92, 89, 83), width=2)
        for dr, c in ((d, (186, 187, 185)), (ImageDraw.Draw(em), (0, 0, 0)), (ImageDraw.Draw(en), (0, 0, 0))):
            for q in range(1, split):
                xq = X0 + (X1 - X0) * q / split
                dr.rectangle([xq - 0.03 * px, Y0, xq + 0.03 * px, Y1], fill=c)
            dr.rectangle([X0 - 0.05 * px, Y0 - 0.02 * pz, X1 + 0.05 * px, Y0 + 0.02 * pz], fill=c)
        if box_:
            d.rectangle([X0 - 0.10 * px, Y0 - 0.30 * pz, X1 + 0.10 * px, Y0 - 0.06 * pz], fill=(150, 148, 142))
            d.rectangle([X0 - 0.10 * px, Y0 - 0.09 * pz, X1 + 0.10 * px, Y0 - 0.05 * pz], fill=(92, 91, 88))

    def rect_(i, j, x0, x1, z0, z1, c, dark=True):
        q = [i * cw + x0 * px, (4 - j) * ch - z1 * pz, i * cw + x1 * px, (4 - j) * ch - z0 * pz]
        d.rectangle(q, fill=c)
        if dark:
            for e in (em, en):
                ImageDraw.Draw(e).rectangle(q, fill=(0, 0, 0))

    def ac(i, j, x, z):
        rect_(i, j, x, x + 0.80, z, z + 0.56, (206, 204, 196)); q = [i * cw + (x + 0.06) * px, (4 - j) * ch - (z + 0.52) * pz, i * cw + (x + 0.50) * px, (4 - j) * ch - (z + 0.04) * pz]
        d.ellipse(q, fill=(96, 97, 98)); rect_(i, j, x + 0.84, x + 0.90, z + 0.2, 2.9, (188, 184, 172), False)

    for j in range(4):
        for i in range(8):
            t = FACADE_BAYS[j][i]
            jx = (rng.random() - 0.5) * 0.7
            if t == "W":
                pane(j, i, 1.15 + jx, 0.92, 1.70, 1.08, box_=rng.random() < 0.6)
            elif t == "L":
                pane(j, i, 0.75, 0.80, 2.50, 1.30, split=3)
            elif t == "K":
                pane(j, i, 0.60 + jx * 0.4, 1.10, 1.15, 0.72); rect_(i, j, 2.3, 2.55, 1.9, 2.15, (158, 157, 152)); rect_(i, j, 2.36, 2.44, 0.0, 1.9, (178, 176, 168))
            elif t == "S":
                pane(j, i, 1.3, 1.35, 0.60, 0.60, split=1, glass="frost"); pane(j, i, 2.45, 1.50, 0.42, 0.45, split=1, glass="frost")
            elif t == "P":
                pane(j, i, 0.75, 0.95, 0.85, 1.05, split=1); pane(j, i, 2.35, 0.95, 0.85, 1.05, split=1)
            elif t == "T":
                pane(j, i, 1.75, 0.55, 0.50, 2.05, split=1); rect_(i, j, 1.75, 2.25, 1.55, 1.60, (150, 150, 148))
            elif t == "B":
                pane(j, i, 1.05, 0.15, 1.85, 1.90)
                rect_(i, j, 0.15, 3.85, -0.0, 0.16, (170, 169, 165))
                for q in range(34):                                             # rail with bars, the room shows between them
                    rect_(i, j, 0.17 + q * 0.108, 0.17 + q * 0.108 + 0.034, 0.16, 1.08, (176, 177, 175))
                rect_(i, j, 0.15, 3.85, 1.06, 1.13, (190, 191, 189))
                rect_(i, j, 0.35, 3.65, 1.66, 1.70, (150, 151, 150))            # laundry pole
                if rng.random() < 0.7:
                    cloth = [(206, 206, 202), (150, 166, 190), (212, 196, 176), (176, 120, 116), (120, 128, 120), (226, 214, 150)]
                    x = rng.uniform(0.45, 1.0)
                    while x < 3.2 and rng.random() < 0.85:
                        w = rng.uniform(0.28, 0.62); rect_(i, j, x, x + w, 1.64 - rng.uniform(0.35, 0.6), 1.64, cloth[int(rng.integers(len(cloth)))]); x += w + rng.uniform(0.05, 0.4)
            elif t == "G":
                rect_(i, j, 0.6, 3.4, 0.0, 2.25, (152, 153, 152))
                for q in range(26):
                    rect_(i, j, 0.6, 3.4, 0.06 + q * 0.085, 0.075 + q * 0.085, (128, 129, 128), False)
                rect_(i, j, 0.55, 3.45, 2.25, 2.55, (140, 140, 138))
            elif t == "E":
                rect_(i, j, 1.45, 2.40, 0.05, 2.10, (92, 72, 58)); rect_(i, j, 1.52, 1.72, 0.3, 1.9, (120, 118, 108)); rect_(i, j, 1.1, 2.75, 2.25, 2.36, (140, 138, 132))
                pane(j, i, 2.95, 1.2, 0.5, 0.7, split=1, glass="frost")
            if t in "XPKW" and rng.random() < 0.34:
                ac(i, j, 2.95, 0.12 if j == 0 else 0.25)
        y = (4 - j) * ch                                                         # joint between two storeys, drip line under it
        d.rectangle([0, y - 5, W, y - 1], fill=(150, 149, 145)); d.rectangle([0, y - ch, W, y - ch + 10], fill=(200, 199, 195))
    size = (W // S, H // S)
    save("Facade", img.resize(size, Image.LANCZOS), emission=em.resize(size, Image.LANCZOS))
    en.resize(size, Image.LANCZOS).save(os.path.join(TEX, "Bldg_Facade", "Bldg_Facade_EmissionNight.png"), optimize=True)


def tex_station_panel():
    """White metal facade panels of the station (W§5): 1.2 x 0.6 m panels with dark joints; covers 4 x 4 m."""
    rng = np.random.default_rng(122); n = 1024
    v = 0.90 + 0.03 * (fbm(n, 6, rng, 3) - 0.5)
    v *= 1 - 0.1 * streaks(n, rng, strength=0.6)
    xs = np.arange(n) / n * 4.0
    jx = (np.abs(((xs + 0.6) % 1.2) - 0.6) < 0.006)
    jy = (np.abs(((xs + 0.3) % 0.6) - 0.3) < 0.006)
    j = jx[None, :] | jy[:, None]
    v = np.where(j, 0.55, v)
    save("WhiteMetal", grey3(v), normal_from_height(np.where(j, 0.0, 1.0), 2.0))


# ----------------------------------------------------------------------------------------------- signs (W§5a)
SIGN_STYLE = {   # colour names in the layout -> (background, text)
    "red": (158, 26, 38), "white": (236, 230, 212), "blue": (24, 60, 146), "green": (20, 94, 62), "yellow": (228, 182, 48),
    "black": (22, 20, 20), "gold": (205, 165, 70), "brown": (95, 60, 35), "cream": (235, 222, 190), "teal": (0, 140, 140),
    "orange": (235, 120, 30), "dark_grey": (50, 52, 55), "purple": (92, 40, 130),
}


def _fit_font(path, text, max_w, max_h, vertical=False):
    size = int(max_h)
    while size > 8:
        f = ImageFont.truetype(path, size, index=JP)
        if vertical:
            w = max(f.getbbox(ch)[2] - f.getbbox(ch)[0] for ch in text if ch.strip())
            h = sum(size * 1.02 if ch.strip() else size * 0.5 for ch in text)
        else:
            b = f.getbbox(text); w = b[2] - b[0]; h = b[3] - b[1]
        if w <= max_w and h <= max_h:
            return f
        size -= 2
    return ImageFont.truetype(path, 8, index=JP)


def flips(text):
    """ST-12: half of the shops with a white band get the band in their colour with white letters (fixed by the name)."""
    return bool(text) and sum(ord(c) * (i + 3) for i, c in enumerate(text)) % 2 == 0


def sign_light(img, cells, tubes=2, vertical=False, dead=()):
    """ST-12: emission of a sign box: the drawing at 45-62 % with the soft bands of its tubes and darker long edges, so that colours stay
    colours and letters stay readable (it was the drawing itself: white bands clipped). The profile runs only across the box, so the
    plain board beside the lettering continues it (buildings.text_board). dead: cells whose upper tube is burnt out."""
    a = np.asarray(img, float) / 255
    out = np.zeros_like(a)
    for i, (x0, y0, x1, y1) in enumerate(cells):
        c = a[y0:y1, x0:x1]
        n = c.shape[1] if vertical else c.shape[0]
        t = (np.arange(n) + 0.5) / n
        p = sum(np.exp(-((t - (k + 0.5) / tubes) / 0.17) ** 2) for k in range(tubes)) if i not in dead else np.exp(-((t - 0.80) / 0.20) ** 2) * 0.9
        p = 0.46 + 0.19 * p if i not in dead else 0.10 + 0.42 * p
        p = p * (0.80 + 0.20 * np.clip(np.minimum(t, 1 - t) * 9, 0, 1))
        out[y0:y1, x0:x1] = c ** 1.1 * (p[None, :, None] if vertical else p[:, None, None])
    return to_img(out)


def sign_wear(img, cells, seed):
    """Weather on the plates: faded top, streaks, darker lower edge."""
    r = np.random.default_rng(seed)
    a = np.asarray(img, float) / 255
    for x0, y0, x1, y1 in cells:
        h, w = y1 - y0, x1 - x0
        y = np.linspace(0, 1, h)[:, None]
        st = np.clip((np.asarray(Image.fromarray((r.random((1, max(4, w // 9))) * 255).astype(np.uint8)).resize((w, 1), Image.BICUBIC), float) / 255 - 0.62) * 3, 0, 1)
        k = 1 - 0.13 * st * (0.3 + 0.7 * y) - 0.10 * np.clip((y - 0.90) * 10, 0, 1) - 0.06 * np.clip((0.06 - y) * 16, 0, 1)
        a[y0:y1, x0:x1] = a[y0:y1, x0:x1] * k[..., None] * 0.97 + 0.012
    return to_img(a)


def _draw_band(img, box, text, bg, fg, font=SANS_B, sub=None, border=None, cross=False, stripe=None):
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=bg)
    if stripe:
        for k, col in enumerate(stripe):
            hh = (y1 - y0) * 0.09
            d.rectangle([x0, y1 - hh * (len(stripe) - k), x1, y1 - hh * (len(stripe) - k - 1)], fill=col)
    if border:
        d.rectangle(box, outline=border, width=6)
    tx0 = x0 + 14
    if cross:  # white cross on red, medical sign (W§3.3)
        s = (y1 - y0) * 0.72; cx = x0 + (y1 - y0) * 0.55; cy = (y0 + y1) / 2; t = s * 0.3
        d.rectangle([cx - s / 2, cy - t / 2, cx + s / 2, cy + t / 2], fill=(250, 250, 250))
        d.rectangle([cx - t / 2, cy - s / 2, cx + t / 2, cy + s / 2], fill=(250, 250, 250))
        tx0 = x0 + (y1 - y0) * 1.1
    if not text:
        d.rectangle([x0 + 10, y0 + 10, x1 - 10, y1 - 10], outline=fg, width=3)
        return
    bh = (y1 - y0) * (0.56 if sub else 0.76)
    f = _fit_font(font, text, (x1 - tx0) - 24, bh)
    cy = (y0 + y1) / 2 - ((y1 - y0) * 0.14 if sub else 0)
    d.text(((tx0 + x1) / 2, cy), text, font=f, fill=fg, anchor="mm")
    if sub:
        fs = _fit_font(SANS_R, sub, (x1 - tx0) - 40, (y1 - y0) * 0.2)
        d.text(((tx0 + x1) / 2, y1 - (y1 - y0) * 0.16), sub, font=fs, fill=fg, anchor="mm")


VERT_ROTATE = set("ー－-—―〜～…‥")   # characters turned 90 deg in vertical writing
VERT_SMALL = set("ぁぃぅぇぉっゃゅょゎァィゥェォッャュョヮヵヶ")   # small kana sit in the upper right of their square in vertical writing (FR 14-11)


def _draw_vertical(img, box, text, bg, fg, font=SANS_B):
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=bg)
    d.rectangle(box, outline=fg, width=4)
    chars = [c for c in text if c.strip()]
    step = (y1 - y0 - 20) / max(1, len(chars))
    size = int(min(step * 0.92, (x1 - x0) * 0.8))
    f = ImageFont.truetype(font, size, index=JP)
    for k, ch in enumerate(chars):
        cx, cy = (x0 + x1) / 2, y0 + 10 + step * (k + 0.5)
        if ch in VERT_ROTATE:   # long vowel / dashes stand vertical in tategaki (review 2026-12-09)
            t = Image.new("RGBA", (int(size * 1.3), int(size * 1.3)), (0, 0, 0, 0))
            ImageDraw.Draw(t).text((t.width / 2, t.height / 2), ch, font=f, fill=fg, anchor="mm")
            t = t.rotate(-90, resample=Image.BICUBIC)
            img.paste(t, (int(cx - t.width / 2), int(cy - t.height / 2)), t)
        else:
            o = size * 0.12 if ch in VERT_SMALL else 0
            d.text((cx + o, cy - o), ch, font=f, fill=fg, anchor="mm")


def _sign_cells(uses):
    """[(key before a rename or None, key, drawing args)] in layout order -> [(key, ...args)], one per atlas cell. A shop renamed by
    build_layout.fr_names keeps the cell of its old name when nobody else shows it; otherwise its new cell goes to the end. So a rename
    moves no other sign and the buildings' UVs stay (FR 14-10)."""
    cells = {}
    for was, key, args in uses:
        cells.setdefault(was or key, {}).setdefault(key, args)
    kept, new = [], []
    for old, ks in cells.items():
        ks = sorted(ks.items(), key=lambda kv: kv[0] != old)       # stable: the shop that kept the name first
        kept.append(ks[0])
        new += ks[1:]
    return [(k,) + a for k, a in kept + new]


def tex_signs():
    """Sign atlases: Bldg_SignBand (2048², cells 512 x 128, bands / roof boards / plates / station name),
    Bldg_SignVert (1024², cells 128 x 512). Index json maps sign keys -> uv rects (u0, v0, u1, v1), v from the bottom."""
    with open(LAYOUT, encoding="utf-8") as f:
        L = json.load(f)
    band_uses, vert_uses = [], []      # (key before a rename or None, key, (text, bg, fg, font, sub, cross, stripe) / (text, bg, fg))

    def addb(key, *args, was=None):
        band_uses.append((was, key, args))

    def addv(key, *args, was=None):
        vert_uses.append((was, key, args))

    by_building = {}
    for b in L["buildings"]:
        rec = {}
        s = b.get("shop")
        if s:
            cols = s.get("colors") or ["white", "blue"]
            c0 = SIGN_STYLE.get(cols[0], (240, 238, 230))
            c1 = SIGN_STYLE.get(cols[1] if len(cols) > 1 else "black", (20, 20, 20))
            name = s.get("name_ja") or ""
            was = s.get("name_was")
            old = lambda k: k.replace(name, was) if was else None  # noqa: E731
            kind = s.get("sign", "band")
            if not name:   # backdrop shop without a name: a blank coloured band (no text, W§5a)
                key = f"blank:{cols[0]}:{cols[1]}"
                addb(key, "", c0, c1, SANS_B, None, False, None); rec["band"] = key
            elif kind == "vertical":
                key = f"v:{name}:{cols[0]}:{cols[1]}"
                addv(key, name, c0, c1, was=old(key)); rec["vert"] = key
            elif b["id"] == "b_p2_clinic":
                addb("clinic", name, SIGN_STYLE["red"], SIGN_STYLE["white"], SANS_B, None, True, None)
                addv("clinic_v", name, SIGN_STYLE["white"], SIGN_STYLE["red"])
                rec["band"] = "clinic"; rec["vert"] = "clinic_v"
            elif b["id"] == "b_p3_store":
                addb("store", name, SIGN_STYLE["white"], SIGN_STYLE["purple"], SANS_B, None, False,
                     [SIGN_STYLE["yellow"], SIGN_STYLE["purple"]])     # stripe rows: yellow over purple (review 2026-12-09)
                rec["band"] = "store"
            elif kind == "roof" and b["type"] == "D":
                key = f"r:{name}"
                addb(key, name, SIGN_STYLE["black"], SIGN_STYLE["gold"], SERIF_B, None, False, None, was=old(key)); rec["roof"] = key
            elif kind == "raised_letters":
                key = f"raised:{name}"
                addb(key, name, (226, 224, 216), (120, 118, 110), SERIF_B, None, False, None); rec["raised"] = key
            elif kind == "low_wall":
                key = f"museum:{name}"
                addb(key, name, SIGN_STYLE["dark_grey"], SIGN_STYLE["white"], SERIF_B, None, False, None); rec["plate"] = key
            else:
                bg, fg = ((c1, SIGN_STYLE["white"]) if flips(name) and cols[1] != "black" else (SIGN_STYLE["white"], c1)) if cols[0] == "white" else (c0, c1)
                key = f"b:{name}:{cols[0]}:{cols[1]}"
                addb(key, name, bg, fg, SANS_B, None, False, None, was=old(key))
                rec["roof" if kind == "roof" else "band"] = key
        if b.get("apartment_name"):
            key = f"apt:{b['apartment_name']}"
            addb(key, b["apartment_name"], (226, 222, 210), (60, 55, 50), SERIF_B, None, False, None,
                 was=f"apt:{b['apartment_name_was']}" if b.get("apartment_name_was") else None)
            rec["apt"] = key
        if rec:
            by_building[b["id"]] = rec
    # station name boards (W§5, W§5a): white panel, kanji + hiragana + roman, no operator logo
    addb("station", "岩槻駅", (246, 246, 244), (20, 22, 26), SANS_B, "いわつき  Iwatsuki", False, None)
    addb("bell", "時の鐘", (60, 45, 32), (235, 225, 200), SERIF_B, None, False, None)

    band_items, vert_items = _sign_cells(band_uses), _sign_cells(vert_uses)
    N = 2048; cw, ch = 512, 128
    cols_n = N // cw
    img = Image.new("RGB", (N, N), (128, 128, 128))
    index = {"band": {}, "vert": {}, "by_building": by_building}
    for i, it in enumerate(band_items):
        key, text, bg, fg, font, sub, cross, stripe = it
        cx, cy = (i % cols_n) * cw, (i // cols_n) * ch
        assert cy + ch <= N, "band atlas full"
        _draw_band(img, (cx + 2, cy + 2, cx + cw - 3, cy + ch - 3), text, bg, fg, font, sub, None, cross, stripe)
        index["band"][key] = [(cx + 2) / N, 1 - (cy + ch - 3) / N, (cx + cw - 3) / N, 1 - (cy + 2) / N]
    boxes = [(cx * cw + 2, cy * ch + 2, cx * cw + cw - 2, cy * ch + ch - 2) for cy, cx in (divmod(i, cols_n) for i in range(len(band_items)))]
    dead = [i for i, it in enumerate(band_items) if it[1] == "喫茶 松風"]          # one old box with a burnt-out tube
    save("SignBand", sign_wear(img, boxes, 141), emission=sign_light(img, boxes, dead=dead))
    N2 = 1024; vw, vh = 128, 512
    img = Image.new("RGB", (N2, N2), (128, 128, 128))
    for i, it in enumerate(vert_items):
        key, text, bg, fg = it
        cx, cy = (i % (N2 // vw)) * vw, (i // (N2 // vw)) * vh
        assert cy + vh <= N2, "vertical atlas full"
        _draw_vertical(img, (cx + 2, cy + 2, cx + vw - 3, cy + vh - 3), text, bg, fg)
        index["vert"][key] = [(cx + 2) / N2, 1 - (cy + vh - 3) / N2, (cx + vw - 3) / N2, 1 - (cy + 2) / N2]
    boxes = [((i % (N2 // vw)) * vw + 2, (i // (N2 // vw)) * vh + 2, (i % (N2 // vw)) * vw + vw - 2, (i // (N2 // vw)) * vh + vh - 2) for i in range(len(vert_items))]
    save("SignVert", sign_wear(img, boxes, 142), emission=sign_light(img, boxes, vertical=True))
    os.makedirs(os.path.join(TEX, "Bldg_SignBand"), exist_ok=True)
    with open(os.path.join(TEX, "Bldg_SignBand", "Bldg_Signs_index.json"), "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, indent=1, sort_keys=True)
    log(f"signs: {len(band_items)} band cells, {len(vert_items)} vertical cells")


# ----------------------------------------------------------------------------------------------- U1 round 2: front yards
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


def tex_sudare():
    """U2 fill: sudare bamboo blind, 256 x 256 px = 1 x 1 m: horizontal split-bamboo slats ~4 mm with thin darker gaps,
    per-slat tone variation, four vertical binding threads (dark brown) every 0.25 m. Light-to-mid albedo (sRGB mean ~0.6)."""
    rng = np.random.default_rng(141)
    n = 256
    yy, xx = np.mgrid[0:n, 0:n]
    slat = yy // 1                                   # 1 px = 3.9 mm per slat row
    tone = 0.70 + 0.10 * rng.random(n)[slat] + 0.04 * (tnoise(n, 6, 64, rng) - 0.5)
    gap = (yy % 3) == 2
    v = np.where(gap, tone * 0.62, tone)
    rgb = np.stack([v * 1.0, v * 0.90, v * 0.66], -1)
    for c in (0.125, 0.375, 0.625, 0.875):           # binding threads
        thr = np.abs(xx / n - c) < 1.6 / n
        rgb[thr] = [0.30, 0.22, 0.15]
    save("Sudare", rgb)


def tex_shop_goods():
    import shop_textures
    shop_textures.tex_shop_goods()


def tex_store_goods():
    """Goods, fridges and posters of the convenience store (store_textures.py; graphics loop r2, FR-314)."""
    import store_textures
    store_textures.tex_store_goods()


def tex_shop_shutters():
    import shop_textures
    shop_textures.tex_shop_shutters()


def tex_wall_marks():
    import shop_textures
    shop_textures.tex_wall_marks()


ALL = [tex_mortar, tex_siding, tex_siding_brick, tex_panel, tex_brick, tex_mosaic, tex_timber, tex_louvre, tex_block, tex_concrete,
       tex_rooftile, tex_roofslate, tex_roofseam, tex_flatroof, tex_shutter, tex_amado, tex_windows, tex_shopfront, tex_doors,
       tex_acunit, tex_cutouts, tex_curtainwall, tex_solar, tex_pilotis_floor, tex_earth, tex_backdrop_facade,
       tex_station_panel, tex_signs, tex_yard, tex_sudare, tex_shop_goods, tex_store_goods, tex_shop_shutters, tex_wall_marks]

if __name__ == "__main__":
    sys.modules["buildings_textures"] = sys.modules["__main__"]     # shop_textures imports this file by its name
    only = sys.argv[1:]
    for fn in ALL:
        if only and fn.__name__ not in only:
            continue
        fn()
        log("done", fn.__name__)
