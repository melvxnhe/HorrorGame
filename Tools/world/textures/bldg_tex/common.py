"""common.py - paths, noise and saving for the pictures of the buildings (owner: buildings). Used by the modules of bldg_tex/ and by door_textures.py,
shop_textures.py, store_textures.py and small_life.py.

save(name, ...) writes Assets/Iwatsuki/Art/Textures/Bldg_<name>/Bldg_<name>_Color.png (+ _Normal, _Emission).
"""
import os
import sys

import numpy as np
from PIL import Image, ImageFont

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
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


def _sash_frame(d, n, x0, y0, x1, y1, col=(176, 178, 176)):
    """Aluminium two-pane sliding sash drawn on a cell."""
    w = x1 - x0
    d.rectangle([x0, y0, x1, y1], outline=col, width=max(3, n // 64))
    d.rectangle([x0 + w // 2 - n // 90, y0, x0 + w // 2 + n // 90, y1], fill=col)
    # sliding pane meeting rails slightly offset
    d.line([x0 + w // 2 + n // 60, y0, x0 + w // 2 + n // 60, y1], fill=tuple(int(c * 0.74) for c in col), width=2)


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
