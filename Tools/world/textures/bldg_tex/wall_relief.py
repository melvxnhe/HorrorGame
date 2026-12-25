"""wall_relief.py - the surfaces of the house walls for the shader Iwatsuki/House Wall (owner: buildings F2; materials in blender/bldg/wall_looks.py).

One picture per finish, Bldg_W<Name>/Bldg_W<Name>_Relief.png, four channels that have nothing to do with each other (BC7 in Unity, IwImportRules):
  R, G   normal x and y, from a height field in real millimetres: what stands 3 mm proud in life stands 3 mm proud here
  B      joints and pits, 0 face ... 1 bottom of the joint: takes the joint's colour and the dirt
  A      tone, 0.5 the middle: of the grain, the stone, the board; the shader mixes the two colours of the wall by it
There is no colour in it: the colour of a wall is a row of the palette (Bldg_WTones), so one picture serves a whole series of colours.
Nothing here is wider than about 0.4 m without a reason (all noise is band limited), so a tile of 1.3 to 1.9 m shows no repeat at 10 to 30 m: the large scale comes from the shader.
Sizes: Design/AssetQuality/buildings/research/F2_F3_walls_roofs.md, section 2 ("F2 2.x")."""
import os

import numpy as np
from PIL import Image

from .common import TEX


# ------------------------------------------------------------------------------------------------ tools
def band(n, lo, hi, rng, ax=1.0, ay=1.0, m=None):
    """Tileable noise with wavelengths of lo to hi pixels only, mean 0, deviation 1. ax, ay < 1 draw it out along x, y (0.1 = ten times as long)."""
    m = m or n; f = np.fft.rfft2(rng.standard_normal((m, n))); fx = np.fft.rfftfreq(n)[None, :] / ax; fy = np.fft.fftfreq(m)[:, None] / ay; r = np.hypot(fx, fy)
    w = np.exp(-(np.maximum(r * lo - 1, 0) * 2.5) ** 2) * np.exp(-(np.maximum(1 / np.maximum(r * hi, 1e-9) - 1, 0) * 2.5) ** 2); w[0, 0] = 0; a = np.fft.irfft2(f * w, s=(m, n)); return a / a.std()


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def points(n, count, rng, m=None):
    return np.column_stack([rng.uniform(0, m or n, count), rng.uniform(0, n, count)])


def cells(n, p, k=2, warp=None):
    """Distances (n, n, k) to the k nearest of the points p (y, x) on a picture that repeats, and the number of the nearest."""
    from scipy.spatial import cKDTree
    q = np.concatenate([p + [i * n, j * n] for i in (-1, 0, 1) for j in (-1, 0, 1)]); idx = np.tile(np.arange(len(p)), 9); keep = ((q > -0.2 * n) & (q < 1.2 * n)).all(1); q, idx = q[keep], idx[keep]
    yy, xx = np.mgrid[0:n, 0:n].astype(float)
    if warp is not None:
        yy, xx = yy + warp[0], xx + warp[1]
    d, i = cKDTree(q).query(np.column_stack([yy.ravel(), xx.ravel()]), k=k); return d.reshape(n, n, k), idx[i.reshape(n, n, k)[..., 0]]


def blur(a, s):
    from scipy.ndimage import gaussian_filter
    return gaussian_filter(a, s, mode="wrap")


def save_relief(name, h, px, joint=None, tone=None, extra=None):
    """h = height in mm, px = (mm per pixel across, down). extra = (nx, ny) added to the slopes. Returns the tilt in degrees rms."""
    px = (px, px) if np.isscalar(px) else px
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * px[0]); gy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) / (2 * px[1])      # row 0 is the top: up = towards row 0
    if extra is not None:
        gx, gy = gx - extra[0], gy - extra[1]
    l = np.sqrt(gx * gx + gy * gy + 1); z = np.zeros_like(h); a = np.stack([-gx / l * 0.5 + 0.5, -gy / l * 0.5 + 0.5, z if joint is None else np.clip(joint, 0, 1), z + 0.5 if tone is None else np.clip(tone, 0, 1)], -1)
    d = os.path.join(TEX, "Bldg_W" + name); os.makedirs(d, exist_ok=True); Image.fromarray(np.round(a * 255).astype(np.uint8), "RGBA").save(os.path.join(d, "Bldg_W%s_Relief.png" % name), optimize=True)
    t = np.degrees(np.sqrt(np.mean(np.arctan(np.hypot(gx, gy)) ** 2))); print("[wall-relief] %-10s %4d x %-4d tilt %4.1f deg rms, joints %.2f, tone %.2f +- %.2f" % (name, h.shape[1], h.shape[0], t, 0 if joint is None else joint.mean(), a[..., 3].mean(), a[..., 3].std()))
    return t


def rects(n, xs, ys, m=None):
    """For a wall of rectangles: xs = per row a sorted list of upright joints (pixels, the row repeats), ys = rows [(y0, y1)]. -> row number, piece number, distances in
    pixels to the left, right, upper, lower side."""
    m = m or n; row = np.zeros(m, int); up = np.zeros(m); dn = np.zeros(m)
    for k, (a, b) in enumerate(ys):
        y = np.arange(m); q = (y + 0.5 >= a) & (y + 0.5 < b); row[q] = k; up[q] = y[q] + 0.5 - a; dn[q] = b - y[q] - 0.5
    piece = np.zeros((m, n), int); le = np.zeros((m, n)); ri = np.zeros((m, n)); x = np.arange(n) + 0.5; at = 0
    for k in range(len(ys)):
        j = np.sort(np.asarray(xs[k]) % n); e = np.concatenate([[j[-1] - n], j, [j[0] + n]]); i = np.searchsorted(e, x, side="right") - 1; q = row == k
        piece[q] = at + (i - 1) % len(j); le[q] = x - e[i]; ri[q] = e[i + 1] - x; at += len(j)
    return row, piece, le, ri, np.repeat(up[:, None], n, 1), np.repeat(dn[:, None], n, 1), at


# ------------------------------------------------------------------------------------------------ render (F2 2.2)
def relief_lysin():
    """Lysin: sand sprayed on in one thin coat. Grains of 2 to 5 mm, close together, sharp, with pin holes between them."""
    n, px = 1024, 1.25; rng = np.random.default_rng(2101)
    d, i = cells(n, points(n, 60000, rng), 1, warp=(0.8 * band(n, 6, 16, rng), 0.8 * band(n, 6, 16, rng))); size = rng.uniform(1.5, 3.1, 60000)[i]; tall = rng.uniform(0.35, 1.25, 60000)[i] * (rng.random(60000) > 0.18)[i]
    h = tall * np.sqrt(np.clip(1 - (d[..., 0] / size) ** 2, 0, 1)); thin = band(n, 14, 60, rng); h = h * (1 + 0.28 * np.clip(thin, -1.6, 1.6)) + 0.22 * thin; h = blur(h, 0.45)
    low = step(0.18, -0.25, h - blur(h, 6)); return save_relief("Lysin", h, px, 0.75 * low, 0.5 + 0.10 * band(n, 3, 12, rng) + 0.03 * band(n, 60, 260, rng))


def relief_stucco():
    """Stucco: thick lumps of 10 to 30 mm thrown on, their tops pressed a little here and there, craggy between."""
    n, px = 1024, 1.6; rng = np.random.default_rng(2102); h = np.zeros((n, n))
    for count, r0, r1, t0, t1 in ((5200, 5.0, 10.0, 0.8, 2.3), (14000, 2.2, 4.6, 0.3, 1.1)):
        w = (2.2 * band(n, 10, 30, rng), 2.2 * band(n, 10, 30, rng)); d, i = cells(n, points(n, count, rng), 1, warp=w); r = rng.uniform(r0, r1, count)[i]; t = rng.uniform(t0, t1, count)[i] * (rng.random(count) > 0.22)[i]
        h = h + t * np.clip(1 - (d[..., 0] / r) ** 2, 0, 1) ** 0.75
    h = h + 0.16 * band(n, 3, 9, rng) + 0.25 * band(n, 30, 110, rng); h = np.minimum(h, 2.5 + 0.18 * (h - 2.5)); h = blur(h, 0.7)
    return save_relief("Stucco", h, px, step(0.35, -0.9, h - blur(h, 9)), 0.5 + 0.09 * band(n, 4, 20, rng) + 0.03 * band(n, 60, 260, rng))


def relief_blob():
    """Fukitsuke tile: drops of 5 to 15 mm sprayed on, flattened with a roller while soft, then two coats of glossy paint: flat islands with round shoulders."""
    n, px = 1024, 1.25; rng = np.random.default_rng(2103); f = band(n, 11, 30, rng) + 0.35 * band(n, 7, 14, rng); isl = step(-0.05, 0.85, f)
    h = 1.75 * isl ** 0.8 + 0.12 * band(n, 6, 18, rng) * (1 - isl) + 0.10 * band(n, 30, 90, rng); h = blur(h, 0.9)
    return save_relief("Blob", h, px, 0.8 * (1 - step(0.0, 0.55, isl)), 0.5 + 0.05 * band(n, 6, 20, rng) + 0.02 * band(n, 60, 260, rng))


def relief_roller():
    """Yuzu-hada: a wall painted again with the coarse roller: soft skin of 4 to 10 mm that has closed the old grain; also the paint on ALC and the quiet print of plain boards."""
    n, px = 512, 1.6; rng = np.random.default_rng(2104); h = 0.17 * band(n, 4, 9, rng, ay=0.85) + 0.05 * band(n, 3, 4, rng) + 0.16 * band(n, 24, 90, rng)
    return save_relief("Roller", h, px, 0.35 * step(-0.6, -1.8, band(n, 4, 9, rng)), 0.5 + 0.03 * band(n, 6, 20, rng) + 0.02 * band(n, 60, 200, rng))


# ------------------------------------------------------------------------------------------------ ceramic siding (F2 2.3): boards of 455 mm, 4 on the picture of 1.82 m
SID = 1820.0


def board_lap(n, px, h, joint):
    """Ship lap every 455 mm: 4 mm of dark, the lower edge of the upper board stands over it, the upper edge of the lower board falls back."""
    y = (np.arange(n) + 0.5) * px; e = np.minimum(y % 455, 455 - y % 455)[:, None]; up = 455 - (y % 455)[:, None]         # e = mm to the next lap, up = mm above the lower edge of a board
    g = step(3.0, 1.4, e); h = h * (1 - g) - 5.0 * g - 1.1 * step(9, 0, up) * (1 - g); return h, np.maximum(joint, g)


def relief_ledge():
    """Ledge stone (border): strips about 25 mm high and 6 to 12 times as long, each proud by its own amount, faces a little cleft (photograph pk_05)."""
    n = 1024; px = SID / n; rng = np.random.default_rng(2105); rows = 72; H = n / rows; ys = [(k * H, (k + 1) * H) for k in range(rows)]; xs = []
    for k in range(rows):
        for _ in range(60):
            c = [rng.uniform(0, n)]
            while c[-1] - c[0] < n:
                c.append(c[-1] + rng.uniform(150, 330) / px)
            c = c[:-1]; j = np.sort(np.array(c) % n); gap = np.diff(np.append(j, j[0] + n))
            if gap.min() * px > 110 and (not xs or np.abs((j[:, None] - xs[-1][None, :] + n / 2) % n - n / 2).min() * px > 28):
                break
        xs.append(j)
    row, piece, le, ri, up, dn, m = rects(n, xs, ys); e = np.minimum(np.minimum(le, ri), np.minimum(up, dn)) * px; pr = rng.choice([0.0, 1.0, 2.1, 3.2], m, p=[0.2, 0.3, 0.3, 0.2]) + rng.uniform(0, 0.5, m); lean = rng.normal(0, 0.010, m); tn = rng.random(m)
    cleft = band(n, 5, 40, rng, ax=0.25, ay=1.2); face = 2.2 + pr[piece] + lean[piece] * (up - dn) * px / 2 * 0.9 + 0.17 * cleft + 0.10 * band(n, 3, 7, rng)
    h = face * step(0.0, 2.6, e); joint = 1 - step(0.6, 2.6, e); h, joint = board_lap(n, px, h, joint); patch = step(-0.1, 0.8, band(n, 26, 120, rng, ax=0.45)) * (tn[piece] > 0.52)
    return save_relief("Ledge", blur(h, 0.45), px, joint, 0.24 + 0.30 * tn[piece] + 0.40 * patch * (0.6 + 0.4 * tn[piece]) + 0.035 * band(n, 3, 12, rng))


def relief_smalltile():
    """Small tiles pressed into the board, 151.7 x 50.6 mm in half bond, joint 6 mm; the usual board of 1995 to 2010."""
    n = 1024; px = SID / n; rng = np.random.default_rng(2106); rows = 36; H = n / rows; ys = [(k * H, (k + 1) * H) for k in range(rows)]; xs = [np.arange(12) * n / 12 + (n / 24 if k % 2 else 0) + 0.25 for k in range(rows)]
    row, piece, le, ri, up, dn, m = rects(n, xs, ys); e = np.minimum(np.minimum(le, ri), np.minimum(up, dn)) * px - 2.4; tn = rng.random(m); t2 = rng.normal(0, 0.006, (m, 2)); rough = rng.uniform(0.5, 1.4, m)
    h = (3.4 + 0.5 * tn[piece] + t2[piece, 0] * (le - ri) * px / 2 + t2[piece, 1] * (up - dn) * px / 2 + 0.15 * rough[piece] * band(n, 4, 26, rng) + 0.07 * band(n, 3, 5, rng)) * step(0, 2.4, e) + 0.12 * band(n, 3, 8, rng) * (e < 0)
    h, joint = board_lap(n, px, h, 1 - step(-0.4, 1.4, e)); return save_relief("SmallTile", blur(h, 0.45), px, joint, 0.5 + 0.55 * (tn[piece] - 0.5) + 0.22 * (rng.random(m)[piece] < 0.09) + 0.04 * band(n, 3, 14, rng) * rough[piece])


def relief_brickboard():
    """Pressed brick 227.5 x 75.8 mm, half bond, worn edges, joint 9 mm: 1990 to 2000."""
    n = 1024; px = SID / n; rng = np.random.default_rng(2107); rows = 24; H = n / rows; ys = [(k * H, (k + 1) * H) for k in range(rows)]; xs = [np.arange(8) * n / 8 + (n / 16 if k % 2 else 0) + 0.25 for k in range(rows)]
    row, piece, le, ri, up, dn, m = rects(n, xs, ys); e = np.minimum(np.minimum(le, ri), np.minimum(up, dn)) * px - 4.2 + 1.1 * band(n, 9, 40, rng); tn = rng.random(m)
    face = 4.6 + 0.9 * (tn[piece] - 0.5) + 0.34 * band(n, 5, 34, rng) + 0.14 * band(n, 3, 5, rng) - 1.1 * step(1.35, 2.1, band(n, 6, 16, rng)); h = face * step(-0.5, 4.2, e) + 0.22 * band(n, 3, 8, rng) * (e < 0)
    h, joint = board_lap(n, px, h, 1 - step(-1.0, 1.6, e)); return save_relief("BrickBoard", blur(h, 0.5), px, joint, 0.5 + 0.62 * (tn[piece] - 0.5) - 0.20 * (rng.random(m)[piece] < 0.10) + 0.055 * band(n, 4, 30, rng))


def relief_groove():
    """Level grooves 7 mm wide every 151.7 mm (three to a board), the face combed a little along the board: 1980 to 2000 (photograph fk_06)."""
    n = 1024; px = SID / n; rng = np.random.default_rng(2108); y = (np.arange(n) + 0.5) * px; q = y % (455 / 3); e = np.minimum(q, 455 / 3 - q)[:, None]; g = step(4.6, 2.4, e)
    h = np.zeros((n, n)) + 0.16 * band(n, 4, 40, rng, ax=0.16) + 0.10 * band(n, 3, 6, rng); board = np.floor(y / (455 / 3)).astype(int); h = h * (1 - g) - 5.5 * g - 0.8 * step(12, 4, e) * (1 - g)
    return save_relief("Groove", blur(h, 0.45), px, np.repeat(g, n, 1), 0.5 + 0.05 * (rng.random(12)[board % 12] - 0.5)[:, None] + 0.05 * band(n, 4, 60, rng, ax=0.12))


# ------------------------------------------------------------------------------------------------ metal (F2 2.4)
def relief_corrugated():
    """Large corrugated sheet, 76 x 18 mm, 12 waves on 0.912 m: here and there a dent, a screw with its washer on the crest every 0.456 m."""
    n = 512; w = 912.0; px = w / n; rng = np.random.default_rng(2109); x = (np.arange(n) + 0.5) * px; y = x[:, None]; crest = 0.5 + 0.5 * np.cos(2 * np.pi * x / 76.0)[None, :]
    h = 17.0 * crest + 0.28 * band(n, 60, 240, rng) + 0.05 * band(n, 4, 12, rng); s = np.zeros((n, n))
    for k in range(0, 12, 3):
        for v in (114.0, 570.0):
            dx = (x[None, :] - 76.0 * k + w / 2) % w - w / 2; r = np.hypot(dx, (y - v)); h = h + 2.6 * np.sqrt(np.clip(1 - (r / 7.5) ** 2, 0, 1)); s = np.maximum(s, step(11, 7.5, r) - 0.6 * step(6.5, 4.5, r))
    return save_relief("Corrugated", h, px, np.clip(0.55 * step(0.30, 0.0, crest) + s, 0, 1), 0.5 + 0.03 * band(n, 6, 40, rng, ay=0.3))


def relief_kakunami():
    """Kaku-nami, 130 mm: flat 95, valley 35 wide at the top and 20 at the bottom, 14.5 deep; 8 ribs on 1.04 m, the sheets lap every 0.78 m (the shader's _Cell)."""
    n = 512; w = 1040.0; px = w / n; rng = np.random.default_rng(2110); x = (np.arange(n) + 0.5) * px; q = np.abs((x % 130) - 65); prof = 14.5 * step(8.5, 19.0, q); prof = prof - 0.7 * step(4, 0, np.abs(q - 42)) * 0.6
    y = x[:, None]; h = np.tile(prof[None, :], (n, 1)) + 0.30 * band(n, 60, 260, rng) * (q > 19)[None, :] + 0.04 * band(n, 4, 12, rng); s = np.zeros((n, n))
    for k in range(8):
        for v in (130.0, 650.0):
            r = np.hypot((x[None, :] - (k * 130 + 65) + w / 2) % w - w / 2, y - v); h = h + 2.0 * np.sqrt(np.clip(1 - (r / 6.0) ** 2, 0, 1)); s = np.maximum(s, step(8, 5.5, r))
    return save_relief("Kakunami", h, px, np.clip(np.tile(0.62 * step(14, 8, q)[None, :], (n, 1)) + 0.5 * s, 0, 1), 0.5 + 0.03 * band(n, 6, 40, rng, ay=0.3))


def relief_spandrel():
    """Flat metal boards, 228 mm wide with a groove of 10 mm, 4 on 0.912 m, faintly wavy (oil canning)."""
    n = 512; w = 912.0; px = w / n; rng = np.random.default_rng(2111); x = (np.arange(n) + 0.5) * px; q = np.minimum(x % 228, 228 - x % 228)[None, :]; g = step(6.4, 4.0, q); b = np.floor(x / 228).astype(int) % 4
    h = -8.0 * g - 0.9 * step(16, 6, q) * (1 - g) + 0.42 * band(n, 90, 400, rng, ay=0.5) + 0.025 * band(n, 4, 10, rng); return save_relief("Spandrel", h, px, np.repeat(g, n, 0), 0.5 + 0.05 * (rng.random(4)[b] - 0.5)[None, :] + 0.02 * band(n, 6, 60, rng, ay=0.25))


# ------------------------------------------------------------------------------------------------ tiles, concrete, timber (F2 2.5)
def relief_tile45():
    """45-nicho, 95 x 45 mm on a net of 100 x 50, joint 5, glazed: 6 x 12 tiles on 0.6 m. Tone and tilt of each tile come from the shader's _Cell, so no picture repeats."""
    n = 512; px = 600.0 / n; rng = np.random.default_rng(2112); y, x = np.mgrid[0:n, 0:n]; X, Y = (x + 0.5) * px, (y + 0.5) * px; ex, ey = np.minimum(X % 100, 100 - X % 100) - 2.5, np.minimum(Y % 50, 50 - Y % 50) - 2.5; e = np.minimum(ex, ey)
    bow = 0.16 * (1 - ((X % 100 - 50) / 47.5) ** 2) + 0.10 * (1 - ((Y % 50 - 25) / 22.5) ** 2); h = np.where(e > 0, (1.7 + bow) * np.sqrt(step(-0.2, 2.6, e)), 0.10 * band(n, 3, 8, rng)); h = h + 0.018 * band(n, 6, 30, rng) * (e > 1)
    return save_relief("Tile45", blur(h, 0.4), px, 1 - step(-0.9, 0.9, e), 0.5 + 0.02 * band(n, 4, 24, rng))


def relief_nicho():
    """Nicho-gake, 227 x 60 mm on a net of 235 x 70, half bond: 4 x 14 tiles on 0.94 x 0.98 m; drawn clay with sand and long scratches, no two alike (tone: _Cell)."""
    n = 1024; px, py = 940.0 / n, 980.0 / n; rng = np.random.default_rng(2113); y, x = np.mgrid[0:n, 0:n]; X, Y = (x + 0.5) * px, (y + 0.5) * py; r = np.floor(Y / 70).astype(int); X = (X + 117.5 * (r % 2)) % 940
    e = np.minimum(np.minimum(X % 235, 235 - X % 235) - 4.0, np.minimum(Y % 70, 70 - Y % 70) - 5.0); drag = band(n, 4, 52, rng, ax=0.12); h = np.where(e > 0, (6.0 + 0.30 * drag + 0.16 * band(n, 3, 8, rng)) * step(-0.5, 2.8, e), 0.25 * band(n, 3, 8, rng))
    return save_relief("Nicho", blur(h, 0.4), (px, py), 1 - step(-1.2, 1.4, e), 0.5 + 0.09 * drag + 0.05 * band(n, 8, 80, rng))


def relief_boards():
    """Shitami-ita: boards lying one over the other, 202 mm to the weather, lap 20: 9 on 1.82 m, grain, knots, the lower edge lifted here and there; joints every 1.8 to 3.6 m."""
    n = 1024; px = SID / n; rng = np.random.default_rng(2114); y = (np.arange(n) + 0.5) * px; P = SID / 9; k = np.floor(y / P).astype(int) % 9; q = P - (y % P)[:, None]          # q = mm above the lower edge of a board
    long = band(n, 3, 22, rng, ax=0.045); wide = band(n, 14, 90, rng, ax=0.07); knot = np.zeros((n, n)); yy, xx = np.mgrid[0:n, 0:n]
    for _ in range(26):
        cy, cx, r = rng.uniform(0, n), rng.uniform(0, n), rng.uniform(3, 8); d = np.hypot(((xx - cx + n / 2) % n - n / 2) * 0.55, (yy - cy + n / 2) % n - n / 2); knot = np.maximum(knot, step(1.4 * r, 0.6 * r, d))
    bend = band(n, 120, 500, rng, ax=0.5); sh = rng.uniform(0, n, 9); tn = rng.random(9);
    but = np.zeros((n, n))
    for i in range(9):
        d = np.abs((np.arange(n) - sh[i] + n / 2) % n - n / 2) * px; but[k == i] = step(2.6, 1.0, d)
    lift = 1.0 + 0.45 * np.clip(bend, -1, 2); h = -q * 0.055 * lift + 11.0 + 0.55 * long * (0.6 + 0.4 * tn[k][:, None]) + 0.35 * wide - 1.2 * knot; g = step(4.2, 0.8, q); h = h - 7.0 * step(P - 5.0, P - 1.0, q) - 5.0 * but
    under = step(P - 16, P - 2, q)          # in the shadow of the board above: the old colour stays there
    return save_relief("Boards", blur(h, 0.45), px, np.clip(np.maximum(step(P - 7, P - 3, q), but) + 0.25 * g, 0, 1), np.clip(0.50 + 0.30 * (tn[k][:, None] - 0.5) + 0.13 * long + 0.08 * wide - 0.35 * knot - 0.22 * under + 0.10 * step(30, 0, q), 0, 1))


def relief_yakisugi():
    """Upright boards of 150 mm with a V joint: charred cedar (cracked skin of small scales) or, with another pair of colours, plain stained boards: 6 on 0.91 m."""
    n = 1024; w = 910.0; px = w / n; rng = np.random.default_rng(2115); x = (np.arange(n) + 0.5) * px; P = w / 6; k = np.floor(x / P).astype(int) % 6; q = np.minimum(x % P, P - x % P)[None, :]; tn = rng.random(6)
    long = band(n, 4, 26, rng, ay=0.05); d, i = cells(n, points(n, 5200, rng) * [1, 1], 2, warp=(5 * band(n, 30, 90, rng, ay=0.5), 3 * band(n, 14, 40, rng))); crack = step(2.6, 0.6, d[..., 1] - d[..., 0])
    h = 0.42 * long + 0.55 * np.sqrt(np.clip((d[..., 1] - d[..., 0]) / 9, 0, 1)) - 4.0 * step(5.0, 0.6, q) + 0.06 * band(n, 3, 5, rng)
    return save_relief("Yakisugi", blur(h, 0.45), px, np.clip(step(3.0, 1.0, q) + 0.55 * crack, 0, 1), np.clip(0.5 + 0.24 * (tn[k][None, :] - 0.5) + 0.15 * long - 0.10 * crack, 0, 1))


def relief_concrete():
    """Fair faced concrete: form boards of 0.9 x 1.8 m lying (their fine ridge), cone holes 28 mm wide at 450 and 600, clouds of cement, air holes, grain of the plywood."""
    n = 1024; w = 1800.0; px = w / n; rng = np.random.default_rng(2116); x = (np.arange(n) + 0.5) * px; X, Y = np.meshgrid(x, x); jy = np.minimum(Y % 900, 900 - Y % 900); jx = np.minimum(X % 1800, 1800 - X % 1800); j = np.minimum(jy, jx)
    h = 0.10 * band(n, 4, 24, rng, ax=0.3) + 0.05 * band(n, 3, 5, rng) + 0.35 * band(n, 60, 240, rng) + 0.9 * step(2.6, 0.4, j); pit = step(2.25, 2.7, band(n, 4, 9, rng)); hole = np.zeros((n, n))
    for cx in (300, 900, 1500):
        for cy in (225, 675, 1125, 1575):
            r = np.hypot(X - cx, Y - cy); hole = np.maximum(hole, step(15.0, 12.5, r)); h = h - 9.0 * step(15.5, 11.0, r)
    h = h - 1.1 * pit; pan = (np.floor(Y / 900) % 2).astype(int); return save_relief("Concrete", blur(h, 0.45), px, np.clip(0.85 * hole + 0.7 * pit + 0.45 * step(2.0, 0.5, j), 0, 1), 0.5 + 0.09 * band(n, 40, 260, rng) + 0.05 * band(n, 6, 40, rng, ax=0.35) + 0.06 * (pan - 0.5))


def relief_base():
    """Foundation: cement mortar brushed level with a wet brush; fine scratches, a few hairlines, the lower edge washed out by splashes (shader)."""
    n, px = 512, 1.6; rng = np.random.default_rng(2117); h = 0.14 * band(n, 3, 9, rng, ax=0.10) + 0.10 * band(n, 6, 30, rng, ax=0.25) + 0.05 * band(n, 3, 5, rng) + 0.30 * band(n, 40, 160, rng); pit = step(2.3, 2.8, band(n, 4, 8, rng))
    return save_relief("Base", h - 0.7 * pit, px, 0.7 * pit, 0.5 + 0.07 * band(n, 4, 40, rng, ax=0.15) + 0.06 * band(n, 40, 200, rng))


# ------------------------------------------------------------------------------------------------ what all walls share
def relief_grain():
    """The finest layer of every wall, 0.32 m: 0.6 mm per pixel, holds down to 0.6 m from the eye."""
    n, px = 512, 0.625; rng = np.random.default_rng(2118); h = 0.055 * band(n, 3, 9, rng) + 0.05 * band(n, 9, 26, rng); return save_relief("Grain", h, px, step(1.5, 2.4, band(n, 4, 10, rng)), 0.5 + 0.14 * band(n, 3, 14, rng))


def relief_wave():
    """What a long lath leaves on a wall, 5.3 m: waves of 0.25 to 1.2 m and a millimetre or two high (seen in grazing light); B patches, A slow clouds."""
    n = 512; px = 5300.0 / n; rng = np.random.default_rng(2119); h = 0.75 * band(n, 24, 60, rng) + 1.5 * band(n, 60, 130, rng)
    return save_relief("Wave", h * 1.0, px, 0.5 + 0.2 * band(n, 20, 80, rng), 0.5 + 0.2 * band(n, 60, 260, rng))


def tex_wear():
    """Bldg_WWear, 1024 pixels on 4.2 m, no normals. R clouds 0.4 to 2 m, G blotches with ragged edges 20 to 200 mm, B runs of rain dirt: narrow, uneven, each with a beginning and an end,
    A net of hair cracks (0 none, 1 crack)."""
    n = 1024; px = 4200.0 / n; rng = np.random.default_rng(2120); g01 = lambda a: np.clip(0.5 + a / 4.2, 0, 1)      # noqa: E731
    cloud = g01(band(n, 100, 480, rng) + 0.45 * band(n, 30, 100, rng)); blot = g01(0.8 * band(n, 16, 60, rng) + 0.7 * band(n, 4, 16, rng)); run = np.zeros((n, n)); y = np.arange(n)[:, None]; x = np.arange(n)[None, :]
    for _ in range(150):
        cx, y0, w, ln, s = rng.uniform(0, n), rng.uniform(0, n), rng.uniform(10, 30) / px, rng.uniform(350, 1400) / px, rng.uniform(0.25, 1.0); t = ((y - y0) % n) / ln; wob = w * 0.5 * np.sin(y / n * 2 * np.pi * rng.integers(2, 7) + rng.uniform(0, 6))
        d = (x - cx - wob + n / 2) % n - n / 2; run = np.maximum(run, s * np.exp(-(d / (w * (0.8 + 0.5 * np.clip(t, 0, 1)))) ** 2) * np.where(t < 1, step(0, 0.04, t) * np.clip(1 - t, 0, 1) ** 0.8, 0))
    run = run * (0.55 + 0.45 * blot); d, i = cells(n, points(n, 46, rng), 2, warp=(16 * band(n, 40, 160, rng) + 3 * band(n, 6, 20, rng), 16 * band(n, 40, 160, rng) + 3 * band(n, 6, 20, rng))); crack = step(1.7, 0.4, (d[..., 1] - d[..., 0])) * step(-0.3, 0.7, band(n, 90, 300, rng))
    a = np.stack([cloud, blot, np.clip(run, 0, 1), crack], -1); f = os.path.join(TEX, "Bldg_WWear"); os.makedirs(f, exist_ok=True); Image.fromarray(np.round(np.clip(a, 0, 1) * 255).astype(np.uint8), "RGBA").save(os.path.join(f, "Bldg_WWear_Relief.png"), optimize=True)


def looks():
    """bldg/wall_looks.py: plain data, read without the package around it (which needs Blender)."""
    import importlib.util
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "blender", "bldg", "wall_looks.py"); q = importlib.util.spec_from_file_location("wall_looks", f); m = importlib.util.module_from_spec(q); q.loader.exec_module(m); return m


def tex_tones():
    """Bldg_WTones: the palette of all walls, one column per tone (bldg/wall_looks.py)."""
    m = looks()
    d = os.path.join(TEX, "Bldg_WTones"); os.makedirs(d, exist_ok=True); Image.fromarray(m.palette(), "RGBA").save(os.path.join(d, "Bldg_WTones_Relief.png"), optimize=True)


def tex_stain():
    """Bldg_WStain: what water, steel and a painter's roller leave on a wall in one place (F2 4.2): runs, veils, cracks from the corner of a window, a crack that was filled, patches, the rusty
    foot of a sheet. White shapes; the cover is in the alpha. No straight, even stripe among them: every run has a head, a wavering path, dry edges and an end of its own."""
    STAIN = looks().STAIN
    N = 1024; S = 2; out = np.zeros((N, N, 4)); out[..., :3] = 235; rng = np.random.default_rng(2122)

    def noise(w, h, lo, hi, ax=1.0, ay=1.0):
        n = max(w, h); return band(n, lo, hi, rng, ax=ax, ay=ay)[:h, :w]

    def put(name, a, shade=None):
        x, y, w, h = STAIN[name][:4]; q = lambda c: np.asarray(Image.fromarray(np.clip(c * 255, 0, 255).astype(np.uint8)).resize((w, h), Image.LANCZOS), float)          # noqa: E731
        out[y:y + h, x:x + w, 3] = q(a); out[y:y + h, x:x + w, :3] = (q(shade) if shade is not None else 235 * np.ones((h, w)))[..., None]

    def tongues(w, h, n, spread, wide, lens, strong):
        y = (np.arange(h) / h)[:, None]; x = np.arange(w)[None, :]; free = np.ones((h, w))
        for i in range(n):
            x0 = w / 2 + (rng.normal(0, spread) if i else 0) * w; ww = rng.uniform(*wide) * w; ln = 0.97 if i == 0 and n < 9 else rng.uniform(*lens); st = rng.uniform(*strong)
            path = np.interp(np.arange(h), np.linspace(0, h, 9), np.cumsum(rng.normal(0, 0.012, 9)) * w)[:, None] + np.interp(np.arange(h), np.linspace(0, h, 34), rng.normal(0, 0.006, 34) * w)[:, None]
            t = np.clip(y / ln, 0, 1); wd = ww * (1.35 - 0.75 * np.sqrt(t)) * (0.85 + 0.3 * np.interp(np.arange(h), np.linspace(0, h, 14), rng.random(14))[:, None]); d = np.abs(x - x0 - path) / wd
            p = np.exp(-d ** 2.6) * (0.72 + 0.42 * np.exp(-((d - 0.82) / 0.24) ** 2)) * (1 - t) ** 0.75 * step(0.0, 0.012, y) * st; free *= 1 - np.clip(p, 0, 1)
        return 1 - free

    for i in range(5):
        _, _, w, h = STAIN["run%d" % i][:4]; w *= S; h *= S; a = tongues(w, h, 3 + i % 3, 0.13, (0.045, 0.12), (0.25, 0.8), (0.45, 0.95))
        x = np.abs(np.arange(w) / w - 0.5)[None, :]; g = 0.62 + 0.20 * noise(w, h, 30, 160, ay=0.35) + 0.14 * noise(w, h, 4, 14); put("run%d" % i, np.clip(a * g, 0, 1) * step(0.5, 0.40, x))
    for i in range(2):
        _, _, w, h = STAIN["veil%d" % i][:4]; w *= S; h *= S; a = tongues(w, h, 30, 0.25, (0.008, 0.035), (0.12, 0.85), (0.15, 0.6)); y = (np.arange(h) / h)[:, None]; x = np.abs(np.arange(w) / w - 0.5)[None, :]
        base = (1 - y) ** 1.8 * (0.42 + 0.16 * noise(w, h, 60, 300)); g = 0.75 + 0.16 * noise(w, h, 30, 160, ay=0.4) + 0.12 * noise(w, h, 4, 14); put("veil%d" % i, np.clip((1 - (1 - a) * (1 - np.clip(base, 0, 1))) * g, 0, 1) * step(0.5, 0.36, x) * step(0, 0.01, y))
    for name in ("crack0", "crack1", "crack2", "fill0"):                 # from the upper left corner of the cell down to the right
        _, _, w, h = STAIN[name][:4]; w *= S; h *= S; lines = []

        def walk(p, ang, n, stp, wob):
            q = [p]
            for _ in range(n):
                ang += rng.normal(0, wob); ang = np.clip(ang, 0.55, 1.62); p = (p[0] + np.cos(ang) * stp + rng.normal(0, 0.8), p[1] + np.sin(ang) * stp); q.append(p)
            return q
        main = walk((3, 2), rng.uniform(0.75, 1.0), 60, h / 70, 0.16); lines.append((main, 1.0))
        if name != "fill0":
            for k in rng.choice(np.arange(12, 48), 2, replace=False):
                lines.append((walk(main[k], rng.uniform(0.6, 1.5), int(rng.integers(8, 20)), h / 75, 0.25), 0.6))
        yy, xx = np.mgrid[0:h, 0:w]; best = np.full((h, w), 1e9); along = np.zeros((h, w))
        for q, st in lines:
            for k in range(len(q) - 1):
                (x0, y0), (x1, y1) = q[k], q[k + 1]; dx, dy = x1 - x0, y1 - y0; t = np.clip(((xx - x0) * dx + (yy - y0) * dy) / (dx * dx + dy * dy + 1e-9), 0, 1); d = np.hypot(xx - x0 - t * dx, yy - y0 - t * dy) / (st * (1.0 - 0.6 * (k + t) / len(q)) + 0.05); m = d < best; best = np.where(m, d, best); along = np.where(m, k / len(q), along)
        if name == "fill0":
            a = step(1.0, 0.82, best / (8.5 + 2.2 * noise(w, h, 8, 40))) * (0.80 + 0.08 * noise(w, h, 6, 30))
        else:
            a = 0.85 * np.exp(-(best / 1.15) ** 2) + 0.10 * np.exp(-(best / 9) ** 2)
        put(name, np.clip(a, 0, 1) * (xx < w - 3) * (yy < h - 3))
    for i in range(2):                                                   # paint put on with a roller: overlapping strokes, uneven rim
        _, _, w, h = STAIN["patch%d" % i][:4]; w *= S; h *= S; y, x = np.mgrid[0:h, 0:w]; a = np.zeros((h, w)); n = 5; e = noise(w, h, 6, 40)
        for k in range(n):
            c = w * (0.16 + 0.68 * k / (n - 1)); top, bot = rng.uniform(0.04, 0.13) * h, h - rng.uniform(0.04, 0.13) * h; a = np.maximum(a, step(1.5, -1.5, np.maximum(np.abs(x - c) - 0.115 * w, np.maximum(top - y, y - bot)) + 2.2 * e) * rng.uniform(0.86, 1.0))
        put("patch%d" % i, a, 0.90 + 0.02 * noise(w, h, 40, 200) + 0.015 * noise(w, h, 4, 12))
    for i in range(2):                                                   # rust that creeps up from the cut edge of a sheet
        _, _, w, h = STAIN["foot%d" % i][:4]; w *= S; h *= S; y = 1 - (np.arange(h) / h)[:, None]; f = 0.30 + 0.13 * noise(w, h, 50, 240) + 0.09 * noise(w, h, 10, 40) + 0.05 * noise(w, h, 3, 9)
        a = step(0.16, -0.10, y - f) * (0.72 + 0.12 * noise(w, h, 4, 20)); spots = step(1.9, 2.4, noise(w, h, 5, 14)) * step(0.95, 0.3, y) * 0.7; x = np.abs(np.arange(w) / w - 0.5)[None, :]; put("foot%d" % i, np.clip(np.maximum(a, spots), 0, 1) * step(0.5, 0.44, x))
    d = os.path.join(TEX, "Bldg_WStain"); os.makedirs(d, exist_ok=True); Image.fromarray(np.round(np.clip(out, 0, 255)).astype(np.uint8), "RGBA").save(os.path.join(d, "Bldg_WStain_Color.png"), optimize=True)


ALL = [relief_lysin, relief_stucco, relief_blob, relief_roller, relief_ledge, relief_smalltile, relief_brickboard, relief_groove, relief_corrugated, relief_kakunami, relief_spandrel, relief_tile45, relief_nicho,
       relief_boards, relief_yakisugi, relief_concrete, relief_base, relief_grain, relief_wave, tex_wear, tex_tones, tex_stain]
