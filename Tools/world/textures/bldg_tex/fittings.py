"""fittings.py - pictures of doors, air conditioners, railings, fences and nets (owner: buildings; materials in blender/entrances.py, bldg/fittings.py, balcony.py, yard.py,
scaffold.py)."""
import math

import numpy as np
from PIL import Image, ImageDraw

from .common import fbm, save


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


def tex_rail():
    """Balcony rail (cut-out): alu bars, covers 1 m along x, full height in v (0..1); the top rail is geometry."""
    n = 512
    a = np.zeros((n, n)); rgb = np.ones((n, n, 3)) * 0.78
    for x in range(0, n, 51):
        a[:, x:x + 9] = 1
    a[:14, :] = 1; a[-14:, :] = 1
    save("Rail", rgb, alpha=a)


def tex_fence():
    """Black steel bar fence (cut-out): bars every 0.12 m, covers 1 m x full height."""
    n = 512
    a = np.zeros((n, n)); rgb = np.ones((n, n, 3)) * 0.06
    for x in range(0, n, 61):
        a[:, x:x + 8] = 1
    a[:18, :] = 1; a[-18:, :] = 1; a[n // 2 - 4:n // 2 + 4, :] = 1
    save("Fence", rgb, alpha=a)


def tex_scaffold_net():
    """Scaffold mesh sheet (cut-out): dark grey-green net, 2 m x 2 m (tiling 0.5). A quarter of it is holes: with 46 % the smaller pictures of the page lay just at the
    cut-off of the cutout, and under the street lamp (FR-713) the sheet broke into pale dots, "a tall sign nobody can read". Now they stay closed; folds and dust are
    drawn."""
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


ALL = [tex_doors, tex_acunit, tex_rail, tex_fence, tex_scaffold_net]
