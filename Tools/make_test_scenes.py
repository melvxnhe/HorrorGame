#!/usr/bin/env python3
"""make_test_scenes.py - synthetic pre-filter "scenes" and UI compositing for testing look_check.py.

Every scene function returns a float32 (H, W, 3) gamma-encoded RGB image at any resolution, meant
to be fed to ftf_reference.render(). Values > 1 are HDR (clipped by pass A). Layouts are defined in
fractions of the frame, but every feature that look_check measures is kept large enough in
PIXELS (edges get >= 160 px of flat surround) because the bleed is defined in screen pixels (§10.7).

Scenes
  dark_flat        uniform dark field (grain only)
  room             dark room: walls/floor, cold window, warm lamp shade + glowing lamp blobs,
                   a light door panel, shelves (horizontal edges), a dark corner going to true black,
                   a fine-detail poster. Variants 'evening' (exposure tuned so that WalkingLit x1.3
                   gives ~23.5 mean luma) and 'night' (lamps off, tuned for WalkingDark x2.0 ~12.5).
  menu             dark menu backdrop (tuned for Menu x1.36 ~23); put menu text on it with draw_text
  vbars / hbars    bright vertical / horizontal bars on dark
  dark_corner      gradient to true black in one corner
  fine_detail      1-px lines and checkerboards
  flat_field       uniformly lit card (vignette test)

UI
  draw_text(img, text, xy, size, color) -> (img, roi): draws with Pillow's default font (FreeType
  Aileron when Pillow >= 10.1). Works on float (pre-filter, "menu UI") or uint8 (post-filter,
  "overlay UI") images. roi = [x, y, w, h] around the text with a margin for look_check.

CLI:  python3 Tools/make_test_scenes.py outdir --size 1920x1080   (writes 8-bit previews of the
      clean scenes, scaled for viewing only; HDR values are clipped in the preview)
"""
from __future__ import annotations

import argparse
import os
import sys

import numpy as np

# exposure multipliers calibrated with ftf_reference (see test_look_check.py, luma controls)
ROOM_EXPOSURE = {"evening": 0.547, "night": 0.207}
MENU_EXPOSURE = 0.493


def _grid(H, W):
    y = (np.arange(H, dtype=np.float32) + 0.5) / H
    x = (np.arange(W, dtype=np.float32) + 0.5) / W
    return np.meshgrid(x, y)


def _rect(img, x0, y0, x1, y1, color):
    """Fill a rectangle given in fractions of the frame."""
    H, W = img.shape[:2]
    img[int(round(y0 * H)):int(round(y1 * H)), int(round(x0 * W)):int(round(x1 * W))] = color


def dark_flat(H, W, level=0.035):
    return np.full((H, W, 3), [level, level * 0.95, level * 0.85], dtype=np.float32)


def room(H, W, variant="evening"):
    """Dark room-like test image (see module docstring)."""
    exp = ROOM_EXPOSURE[variant]
    lit = variant == "evening"
    X, Y = _grid(H, W)
    img = np.zeros((H, W, 3), np.float32)
    # walls: warm dark grey with a gentle vertical gradient (brighter towards the ceiling lamp)
    wall = 0.085 + 0.025 * (1.0 - Y)
    img[...] = np.stack([wall, wall * 0.93, wall * 0.82], -1)
    # floor: bottom 22 % (horizontal edge at 0.78 H)
    floor = Y >= 0.78
    img[floor] = [0.05, 0.04, 0.03]
    # dark corner: top right goes to true black
    r = np.sqrt(((X - 1.0) / 0.30) ** 2 + (Y / 0.40) ** 2)
    k = np.clip((r - 0.45) / 0.55, 0.0, 1.0)[..., None]
    img[:] = img * k
    # window (cold dusk / night sky), vertical edges at 0.08 W and 0.22 W
    _rect(img, 0.08, 0.14, 0.22, 0.52, [0.30, 0.36, 0.52] if lit else [0.10, 0.14, 0.24])
    # light door panel, vertical edges at 0.36 and 0.47 W
    _rect(img, 0.36, 0.20, 0.47, 0.78, [0.42, 0.37, 0.30])
    # warm lamp shade (orange), edges at 0.62 and 0.70 W
    shade = [0.95, 0.55, 0.22] if lit else [0.30, 0.17, 0.07]
    _rect(img, 0.62, 0.34, 0.70, 0.46, shade)
    # glowing lamp blobs (HDR cores) - lights on only in the evening
    if lit:
        for cx, cy, rad in ((0.66, 0.30, 0.025), (0.88, 0.62, 0.02)):
            g = np.exp(-(((X - cx) * W / H) ** 2 + (Y - cy) ** 2) / (2 * rad ** 2))[..., None]
            img += g * np.array([1.8, 1.1, 0.5], np.float32)
    # cabinet block: horizontal edges (top/bottom) with >= 70 px of flat surround above/below
    _rect(img, 0.52, 0.56, 0.60, 0.68, [0.40, 0.33, 0.25])
    # fine detail poster: 1-px vertical lines + 2-px checker
    y0, y1, x0, x1 = int(0.60 * H), int(0.72 * H), int(0.25 * W), int(0.31 * W)
    patch = np.zeros((y1 - y0, x1 - x0), np.float32)
    patch[:, ::2] = 1.0
    cy0 = (y1 - y0) // 2
    yy, xx = np.mgrid[0:y1 - y0 - cy0, 0:x1 - x0]
    patch[cy0:] = ((yy // 2 + xx // 2) % 2).astype(np.float32)
    img[y0:y1, x0:x1] = (0.06 + 0.25 * patch)[..., None] * np.array([1.0, 0.9, 0.8], np.float32)
    return (img * exp).astype(np.float32)


def menu(H, W):
    X, Y = _grid(H, W)
    base = 0.11 + 0.04 * np.exp(-((X - 0.7) ** 2 + (Y - 0.4) ** 2) / 0.08)
    img = np.stack([base * 0.9, base * 0.95, base * 1.1], -1).astype(np.float32)
    # a moonlit window as a picture element with vertical/horizontal edges
    _rect(img, 0.62, 0.15, 0.78, 0.55, [0.35, 0.40, 0.55])
    _rect(img, 0.62, 0.34, 0.78, 0.36, [0.08, 0.08, 0.10])    # window cross bar (horizontal)
    _rect(img, 0.0, 0.78, 0.45, 1.0, [0.0, 0.0, 0.0])         # black foreground (true blacks)
    return (img * MENU_EXPOSURE).astype(np.float32)


def vbars(H, W, n=4, level=0.04, bright=(0.9, 0.7, 0.4)):
    img = dark_flat(H, W, level)
    for i in range(n):
        x0 = (i + 0.3) / n
        _rect(img, x0, 0.1, x0 + 0.4 / n, 0.9, bright)
    return img


def hbars(H, W, level=0.04, bright=(0.8, 0.8, 0.8)):
    img = dark_flat(H, W, level)
    for y0, y1 in ((0.13, 0.17), (0.31, 0.38), (0.55, 0.57), (0.74, 0.83)):
        _rect(img, 0.1, y0, 0.9, y1, bright)
    return img


def dark_corner(H, W):
    X, Y = _grid(H, W)
    v = 0.12 * np.clip(np.sqrt(X ** 2 + Y ** 2) / 1.2, 0, 1)
    return np.stack([v, v * 0.95, v * 0.85], -1).astype(np.float32)


def fine_detail(H, W):
    img = dark_flat(H, W, 0.05)
    a = img[int(0.2 * H):int(0.8 * H), int(0.2 * W):int(0.8 * W)]
    a[:, ::2] = 0.5
    return img


def flat_field(H, W, level=0.4):
    return np.full((H, W, 3), level, dtype=np.float32)


SCENES = {"dark_flat": dark_flat, "room": room, "menu": menu, "vbars": vbars, "hbars": hbars,
          "dark_corner": dark_corner, "fine_detail": fine_detail, "flat_field": flat_field}


# ----------------------------------------------------------------------------------------------
# UI compositing
# ----------------------------------------------------------------------------------------------
def _font(size):
    from PIL import ImageFont
    try:
        return ImageFont.load_default(size=size)      # Pillow >= 10.1 (FreeType)
    except TypeError:                                  # very old Pillow: bitmap font
        return ImageFont.load_default()


def draw_text(img: np.ndarray, text: str, xy, size: int = 40, color=(244, 227, 82), margin: int = 40):
    """Draw text onto img. color is 8-bit RGB. If img is float (pre-filter scene), the text is
    composited with color/255 (alpha from the glyph coverage); if uint8, directly.
    Returns (new_img, roi[x, y, w, h]) with roi = text bbox + margin, clipped to the frame."""
    from PIL import Image, ImageDraw
    H, W = img.shape[:2]
    mask = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(mask)
    f = _font(size)
    d.text(tuple(xy), text, fill=255, font=f)
    bbox = d.textbbox(tuple(xy), text, font=f)
    a = (np.asarray(mask, dtype=np.float32) / 255.0)[..., None]
    col = np.asarray(color, dtype=np.float32)
    if img.dtype == np.uint8:
        out = img.astype(np.float32) * (1 - a) + col * a
        out = np.clip(np.floor(out + 0.5), 0, 255).astype(np.uint8)
    else:
        out = (img * (1 - a) + (col / 255.0) * a).astype(np.float32)
    x0 = max(bbox[0] - margin, 0)
    y0 = max(bbox[1] - margin, 0)
    x1 = min(bbox[2] + margin, W)
    y1 = min(bbox[3] + margin, H)
    return out, [int(x0), int(y0), int(x1 - x0), int(y1 - y0)]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("outdir")
    ap.add_argument("--size", default="1920x1080")
    a = ap.parse_args(argv)
    W, H = (int(v) for v in a.size.lower().split("x"))
    os.makedirs(a.outdir, exist_ok=True)
    from PIL import Image
    for name, fn in SCENES.items():
        img = fn(H, W)
        Image.fromarray(np.clip(img * 255 + 0.5, 0, 255).astype(np.uint8)).save(
            os.path.join(a.outdir, f"{name}_{W}x{H}.png"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
