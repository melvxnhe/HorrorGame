"""roofs.py - pictures of the roofs (owner: buildings; materials in blender/bldg/roof_cover.py, roof_edge.py, roofs.py). Sizes and tones: Design/AssetQuality/buildings/
research/F2_F3_walls_roofs.md part 3. No light is painted into any of them: relief is in the normal maps, the colour maps hold tone, dirt and the shade of narrow gaps.
v runs up the slope: water runs from the top of a picture to its bottom."""
import math

import numpy as np

from .common import fbm, grey3, normal_from_height, save, tnoise

# the pantile (JIS 53A): height over the trough in mm, every 15 mm across a tile, and the flats the geometry uses: keep like blender/bldg/roof_cover.py (JX, JH)
_PX = np.array([0, 15, 30, 45, 60, 75, 90, 105, 120, 135, 150, 165, 180, 195, 210, 225, 240, 255, 265], float)
_PH = 40.0 - np.array([12, 7, 1.5, 0, 5, 15, 24, 32, 37, 39, 40, 40, 38, 36, 32, 28, 23, 18, 14], float)
_JX = np.array([0.0, 35, 57, 100, 150, 205, 265]); _JH = np.array([27, 39.5, 37, 10, 0, 6, 27.0])


def _profile(x):
    """Smooth height (mm) of the tile at x = 0..1 and its slope."""
    d = np.linspace(-1, 2, 3001)
    h = np.interp((d % 1.0) * 265, _PX, np.where(_PX == 265, 28.0, _PH))
    k = np.exp(-0.5 * (np.arange(-60, 61) / 18.0) ** 2); k /= k.sum()
    h = np.convolve(h, k, "same")
    g = np.gradient(h, d * 265)
    return np.interp(x, d, h), np.interp(x, d, g)


def _normal(tx, ty):
    """Normal map from the slopes (rise per run) along +u and +v."""
    l = np.sqrt(tx * tx + ty * ty + 1)
    return np.stack([-tx / l * 0.5 + 0.5, -ty / l * 0.5 + 0.5, 1 / l * 0.5 + 0.5], -1)


def _grid(w, h, cols, rows):
    """Column, place in it, row and place in it (from the lower edge) of every pixel."""
    u = (np.arange(w) + 0.5) / w * cols; v = (1 - (np.arange(h) + 0.5) / h) * rows
    U, V_ = np.meshgrid(u, v)
    return np.floor(U).astype(int), U % 1.0, np.floor(V_).astype(int), V_ % 1.0


def _noise(w, h, cx, cy, rng):
    n = max(w, h)
    return tnoise(n, cx, cy, rng)[:h, :w] if w == h else np.asarray(tnoise(n, cx, cy, rng))[::n // h, ::n // w]


def _spots(w, h, rng, count, r0, r1, where=None):
    """Soft round spots (0..1), wrapping at the borders."""
    out = np.zeros((h, w))
    for _ in range(count):
        x, y = rng.integers(0, w), rng.integers(0, h)
        r = rng.uniform(r0, r1)
        if where is not None and not where(x, y):
            continue
        k = int(math.ceil(r * 1.6)); yy, xx = np.mgrid[-k:k + 1, -k:k + 1]
        a = rng.uniform(0, math.pi); q = rng.uniform(0.6, 1.0)
        d = np.hypot(xx * math.cos(a) + yy * math.sin(a), (-xx * math.sin(a) + yy * math.cos(a)) / q)
        s = np.clip((r - d) / max(1.0, r * 0.35), 0, 1)
        iy, ix = (y + yy) % h, (x + xx) % w
        out[iy, ix] = np.maximum(out[iy, ix], s)
    return out


def _half_xy(a):
    return (a[0::2, 0::2] + a[1::2, 0::2] + a[0::2, 1::2] + a[1::2, 1::2]) / 4


def tex_roofj():
    """Pantiles of the near roofs: an atlas of 16 columns (265 mm) by 8 courses (235 mm), repeating up the slope only. Columns 0-3 new, 4-8 worn, 9-11 old with moss,
    12 front faces of the eave row, 13 flat ridge tiles, 14 round ridge caps (one per course, its collar at the upper end), 15 dark. The rolls are geometry: the normal map
    holds only the difference between the six flats and the true curve, the lap of the courses and the grain."""
    rng = np.random.default_rng(140); w, h = 2048, 1024
    c, x, j, y = _grid(w, h, 16, 8)
    tone = rng.normal(0, 1, (8, 16))[j, c]
    top = c <= 11; worn = (c >= 4) & top; moss = (c >= 9) & top
    fine = fbm(w, 96, rng, 3)[:h] - 0.5; mid = fbm(w, 24, rng, 4)[:h] - 0.5
    sd = np.where(moss, 0.12, np.where(worn, 0.13, 0.028))
    v = np.where(worn, 0.74, 0.86) * (1 + np.clip(tone, -1.9, 1.9) * sd)
    hgt, slope = _profile(x)
    v *= 1 - np.where(worn, 0.20, 0.09) * np.clip(1 - hgt / 14, 0, 1)                    # dust and water in the trough
    v *= 1 + np.where(worn, 0.30, 0.10) * mid + np.where(worn, 0.22, 0.08) * fine
    rows = np.clip((y - 0.55) / 0.4, 0, 1) ** 2                                         # dirt gathers under the lap of the next course
    v *= 1 - np.where(worn, 0.20, 0.06) * rows
    rgb = grey3(v)
    flake = _spots(w, h, rng, 70, 3, 9, lambda px, py: 4 <= px * 16 // w <= 11)
    rgb = rgb * (1 - 0.18 * flake[..., None]) + 0.18 * flake[..., None] * np.array([0.80, 0.70, 0.58])
    lich = _spots(w, h, rng, 520, 2, 8, lambda px, py: 5 <= px * 16 // w <= 11) * np.clip(0.5 + 2 * mid, 0, 1)
    rgb = rgb * (1 - 0.45 * lich[..., None]) + 0.45 * lich[..., None] * np.array([0.80, 0.80, 0.70])
    m = np.where(moss, np.clip(1.5 * np.clip((y - 0.60) / 0.36, 0, 1) + 0.9 * np.clip(1 - hgt / 10, 0, 1) + 3.2 * mid - 0.75, 0, 1), 0)
    m = np.maximum(m, np.where(worn & ~moss, np.clip(1.4 * np.clip((y - 0.82) / 0.16, 0, 1) + 3.0 * mid - 0.95, 0, 1), 0))
    rgb = rgb * (1 - 0.8 * m[..., None]) + 0.8 * m[..., None] * (np.array([0.40, 0.46, 0.26]) * (1 + 0.9 * fine[..., None]))
    # gaps: the side lap and the shade under the front edge of the next course
    side = np.clip(1 - np.minimum(x, 1 - x) / 0.012, 0, 1) * 0.55
    lap = np.clip((y - 0.945) / 0.02, 0, 1) * 0.62
    edge = np.clip(1 - y / 0.022, 0, 1) * 0.10
    dark = np.where(top, 1 - np.maximum(side, lap) + edge, 1.0)
    rgb *= dark[..., None]
    # 12: front faces
    f = c == 12
    vf = 0.70 * (1 + 0.10 * tone) * (1 + 0.25 * mid + 0.12 * fine)
    vf *= 1 - 0.75 * np.clip(1 - np.minimum(x, 1 - x) / 0.014, 0, 1)
    run = np.exp(-((x - 0.55 - 0.05 * tone) / (0.05 + 0.02 * np.abs(tone))) ** 2) * np.clip(1.25 - y * 1.3, 0, 1)
    vf *= 1 - 0.38 * run
    rgb = np.where(f[..., None], grey3(vf), rgb)
    # 13: flat tiles of the ridge, a joint per piece; 14: caps; 15: dark
    g = c == 13
    vn = 0.72 * (1 + 0.11 * tone) * (1 + 0.25 * mid + 0.12 * fine) * (1 - 0.7 * np.clip(1 - y / 0.02, 0, 1))
    rgb = np.where(g[..., None], grey3(vn), rgb)
    k = c == 14
    col = np.clip((y - 0.80) / 0.012, 0, 1)
    vc = 0.76 * (1 + 0.10 * tone) * (1 + 0.28 * mid + 0.12 * fine) * (1 - 0.55 * np.exp(-((y - 0.795) / 0.012) ** 2)) * (1 - 0.5 * np.clip((y - 0.975) / 0.02, 0, 1)) * (1 + 0.06 * col)
    vc *= 1 - 0.25 * np.clip(1 - np.minimum(x, 1 - x) / 0.12, 0, 1)
    rgb = np.where(k[..., None], grey3(vc), rgb)
    rgb = np.where((c == 15)[..., None], grey3(0.13 + 0.10 * (mid + 0.2)), rgb)
    # relief
    flat = np.interp(x * 265, _JX, _JH); i = np.clip(np.searchsorted(_JX, x * 265, "right") - 1, 0, 5)
    sf = (_JH[i + 1] - _JH[i]) / (_JX[i + 1] - _JX[i])
    dx = np.tan(np.arctan(slope) - np.arctan(sf)) * top
    dy = np.where(top, -0.055 + np.clip(1 - y / 0.026, 0, 1) * 1.1 - 0.3 * np.clip((y - 0.965) / 0.03, 0, 1), 0.0)
    dy = dy + np.where(k, np.exp(-((y - 0.80) / 0.010) ** 2) * 1.0 - np.exp(-((y - 0.99) / 0.010) ** 2) * 1.0, 0.0)
    gr = fbm(w, 128, rng, 2)[:h]; amp = np.where(worn | f, 0.9, 0.35)
    dx = dx + (np.roll(gr, -1, 1) - np.roll(gr, 1, 1)) * amp; dy = dy - (np.roll(gr, -1, 0) - np.roll(gr, 1, 0)) * amp
    nm = _normal(dx, dy)
    save("RoofJ", np.clip(rgb, 0, 1), np.stack([_half_xy(nm[..., q]) for q in range(3)], -1))


def tex_rooftile():
    """Pantiles for flat planes (far houses): 8 x 9 tiles = 2.12 x 2.115 m, the true profile in the normal map, tile by tile another tone."""
    rng = np.random.default_rng(110); n = 512
    c, x, j, y = _grid(n, n, 8, 9)
    tone = np.clip(rng.normal(0, 1, (9, 8)), -1.8, 1.8)[j, c]
    hgt, slope = _profile(x)
    v = 0.66 * (1 + 0.085 * tone) * (1 - 0.16 * np.clip(1 - hgt / 14, 0, 1)) * (1 + 0.2 * (fbm(n, 24, rng, 4) - 0.5))
    v *= 1 - np.maximum(0.55 * np.clip((y - 0.93) / 0.03, 0, 1), 0.4 * np.clip(1 - np.minimum(x, 1 - x) / 0.02, 0, 1))
    save("RoofTile", grey3(np.clip(v, 0, 1)), _normal(slope, -0.055 + np.clip(1 - y / 0.03, 0, 1) * 1.0))


def tex_roofseam():
    """Seamed sheet metal for flat planes (far houses, sheds along the railway): five pans of 418 mm, dirt and rust run down the slope."""
    rng = np.random.default_rng(111); n = 512
    c, x, j, y = _grid(n, n, 5, 1)
    seam = np.exp(-(np.minimum(x, 1 - x) / 0.035) ** 2)
    tone = rng.normal(0, 1, 5)[c]
    v = 0.80 * (1 + 0.035 * tone) + 0.10 * seam + 0.10 * (fbm(n, 4, rng, 4, aniso=(6, 1)) - 0.5) + 0.05 * (fbm(n, 6, rng, 4) - 0.5)
    v *= 1 - 0.28 * np.clip(1 - np.abs(np.minimum(x, 1 - x) - 0.055) / 0.025, 0, 1)
    save("RoofSeam", grey3(np.clip(v, 0, 1)), normal_from_height(seam, 5.0))


def tex_roofsheet():
    """Sheet metal of the near roofs, without seams (they are geometry): six pans side by side, 4 m of slope. Pans 0-2 clean, 3-4 weathered, 5 rusting: rust starts at the
    lap and at nails and runs down from there."""
    rng = np.random.default_rng(141); n = 1024
    c, x, j, y = _grid(n, n, 6, 1)
    old = np.array([0, 0, 0, 1, 1, 1.0])[c]; rusty = c == 5
    runs = fbm(n, 5, rng, 4, aniso=(16, 1)) - 0.5; soft = fbm(n, 5, rng, 4) - 0.5; fine = fbm(n, 80, rng, 2) - 0.5
    v = 0.84 * (1 + 0.03 * np.clip(rng.normal(0, 1, 6), -1.5, 1.5)[c]) * (1 + (0.05 + 0.16 * old) * runs * 2 + (0.05 + 0.12 * old) * soft + 0.04 * fine)
    v *= 1 - (0.10 + 0.18 * old) * np.clip(1 - np.minimum(x, 1 - x) / 0.07, 0, 1)
    rgb = grey3(v) * np.where(old[..., None] > 0, np.array([1.0, 0.985, 0.955]), 1.0)
    lap = np.zeros((n, n)); yy = 1 - (np.arange(n) + 0.5) / n
    for k, at in ((3, 0.31), (4, 0.72), (5, 0.55)):                                 # one lap in the old pans: a dark line, dust above it
        d = yy - at
        lap += (c == k) * (np.clip(1 - np.abs(d) / 0.0018, 0, 1) * 0.6 + 0.12 * np.clip(1 - np.clip(d, 0, 1) / 0.03, 0, 1) * (d > 0))[:, None]
    rgb *= (1 - np.clip(lap, 0, 0.7))[..., None]
    rust = np.zeros((n, n))
    pw = n / 6
    for k, at, cnt, ln in ((5, 0.55, 16, 0.42), (5, 0.96, 12, 0.30), (4, 0.72, 4, 0.16), (3, 0.31, 3, 0.10)):
        for _ in range(cnt):
            px = (k + rng.uniform(0.04, 0.96)) * pw; wd = rng.uniform(1.2, 6.0) * (1.4 if k == 5 else 0.8); l = rng.uniform(0.15, 1.0) * ln
            d = (at + rng.uniform(-0.004, 0.004)) - yy
            f = np.where(d >= 0, np.clip(1 - d / l, 0, 1) ** 1.3, 0)[:, None]
            xs = (np.arange(n) + 0.5)[None, :] + 1.2 * np.sin(yy * 40 + px)[:, None]
            rust = np.maximum(rust, f * np.exp(-((xs - px) / wd) ** 2) * rng.uniform(0.45, 1.0))
    rust += rusty * np.clip(4.5 * (soft + 0.35 * fine) - 0.55, 0, 1) * 0.9
    rust *= (c == np.floor(np.clip(x, 0, 0.999) + c)) * 1.0
    rust = np.clip(rust * (1 + 1.5 * fine), 0, 1)
    tint = np.array([0.52, 0.33, 0.21]) * (1 + 0.8 * fine[..., None])
    rgb = rgb * (1 - 0.9 * rust[..., None]) + 0.9 * rust[..., None] * tint
    wave = fbm(n, 4, rng, 2, aniso=(3, 1))                                           # oil canning: the sheet is never quite flat
    nm = normal_from_height(wave * 5.0 + rust * 0.12 + np.clip(lap, 0, 1) * 0.6, 1.6)
    save("RoofSheet", np.clip(rgb, 0, 1), np.stack([_half_xy(nm[..., q]) for q in range(3)], -1))


def tex_slate():
    """Cement slates (コロニアル), 182 mm showing: 20 courses by 4 pieces of 910 mm = 3.64 m square, every second course shifted by half. The lower edge jumps in blocks and has
    upright slits, as the cut-outs of the real sheets make it. Courses 0-13 faded, 14-19 with moss in laps and slits (blender: north slopes of old roofs)."""
    rng = np.random.default_rng(142); n = 1024
    c, x, j, y = _grid(n, n, 1, 20)
    X = x * 3.64
    v = np.zeros((n, n)); gap = np.zeros((n, n)); lift = np.zeros((n, n)); edge = np.zeros((n, n))
    for r in range(20):
        cuts = [0.0]
        base = (r % 2) * 0.455
        for piece in range(4):                                                      # every piece: 5 to 8 blocks between its two joints
            w = rng.uniform(0.7, 1.5, rng.integers(5, 8)); w = np.cumsum(w / w.sum()) * 0.91
            cuts += [piece * 0.91 + q for q in w]
        cuts = np.array(cuts); m = j == r
        xs = (X[m] - base) % 3.64
        b = np.clip(np.searchsorted(cuts, xs, "right") - 1, 0, len(cuts) - 2)
        off = rng.choice((0.0, 0.0, 0.004, 0.008, 0.012, 0.015), len(cuts))[b] / 0.182
        tone = (rng.normal(0, 0.022, len(cuts))[b] + rng.normal(0, 0.035, 5)[np.minimum(4, (xs / 0.91).astype(int))])
        d = np.minimum(xs - cuts[b], cuts[b + 1] - xs); full = np.isin(np.round(cuts[b] / 0.91, 4) % 1, [0.0]) & (xs - cuts[b] < 0.1)
        yy = y[m]
        v[m] = 0.66 * (1 + tone)
        slit = np.clip(1 - d / 0.0028, 0, 1) * ((yy < 0.50) | full)
        below = yy < off                                                             # there the course underneath shows
        gap[m] = np.maximum(slit * 0.75, np.clip(1 - np.abs(yy - off - 0.004) / 0.016, 0, 1) * 0.55)
        v[m] *= np.where(below, 0.86, 1.0)
        lift[m] = np.where(below, 0.0, 1.0) - slit
    grain = fbm(n, 128, rng, 2) - 0.5; soft = fbm(n, 5, rng, 4) - 0.5; runs = fbm(n, 6, rng, 4, aniso=(8, 1)) - 0.5
    v *= (1 + 0.14 * grain + 0.12 * soft + 0.10 * runs) * (1 - 0.10 * np.clip((y - 0.75) / 0.25, 0, 1))
    rgb = grey3(v)
    dots = _spots(n, n, rng, 420, 1.5, 6) * (j >= 9) * np.clip(0.6 + 2 * soft, 0, 1)
    rgb = rgb * (1 - 0.5 * dots[..., None]) + 0.5 * dots[..., None] * np.array([0.80, 0.78, 0.62])
    green = (j >= 14) * np.clip(1.5 * np.clip((y - 0.70) / 0.28, 0, 1) + 1.0 * np.clip(1 - y / 0.12, 0, 1) + 3.4 * soft + 1.5 * grain - 0.75, 0, 1)
    rgb = rgb * (1 - gap[..., None])
    rgb = rgb * (1 - 0.85 * green[..., None]) + 0.85 * green[..., None] * (np.array([0.42, 0.48, 0.27]) * (1 + 1.2 * grain[..., None]))
    h = lift * 1.0 + np.clip(1 - y, 0, 1) * 1.2 + 0.25 * grain + 0.8 * green
    nm = normal_from_height(h, 1.5)
    save("Slate", np.clip(rgb, 0, 1), np.stack([_half_xy(nm[..., q]) for q in range(3)], -1))


def tex_roofftile():
    """Flat interlocking tiles (平板瓦): 306 x 280 mm, half bond, 10 x 10 = 3.06 x 2.80 m; a narrow raised rib beside each joint, a thick front edge."""
    rng = np.random.default_rng(143); n = 1024
    c, x, j, y = _grid(n, n, 10, 10)
    xs = (x + c - 0.5 * (j % 2)) % 10; c = np.floor(xs).astype(int); x = xs % 1.0
    tone = np.clip(rng.normal(0, 1, (10, 10)), -1.8, 1.8)[j, c]
    fine = fbm(n, 96, rng, 3) - 0.5; mid = fbm(n, 14, rng, 4) - 0.5
    v = 0.76 * (1 + 0.05 * tone) * (1 + 0.16 * mid + 0.10 * fine) * (1 - 0.14 * np.clip((y - 0.6) / 0.4, 0, 1))
    joint = np.clip(1 - np.minimum(x, 1 - x) / 0.011, 0, 1)
    lap = np.clip((y - 0.955) / 0.02, 0, 1)
    v *= 1 - np.maximum(0.62 * joint, 0.60 * lap)
    d = lambda at, w: np.exp(-((x - at) / w) ** 2)                                   # noqa: E731
    h = 9.0 * d(0.075, 0.035) + 6.0 * d(0.53, 0.05) - 6.0 * joint                    # mm
    gx = np.gradient(h, 306.0 / (n / 10), axis=1)
    gy = -0.075 + np.clip(1 - y / 0.035, 0, 1) * 0.9 - 0.3 * lap
    nm = _normal(np.clip(gx, -0.7, 0.7) + 0.5 * (np.roll(fine, -1, 1) - fine), gy)
    save("RoofFTile", np.clip(grey3(v), 0, 1), np.stack([_half_xy(nm[..., q]) for q in range(3)], -1))


def tex_eaves():
    """Eaves seen from below: four strips of 3.64 m along the eave by 0.91 m from the wall (top of a strip) to the fascia. 0 boards with an air strip of small holes, 1 plain boards,
    2 roof boards of old open eaves, 3 narrow grooved boards."""
    rng = np.random.default_rng(144); n = 1024; s = n // 4
    u = (np.arange(n) + 0.5) / n * 3.64; d = (np.arange(s) + 0.5) / s * 0.91
    U_, D = np.meshgrid(u, d)
    fine = fbm(n, 96, rng, 3) - 0.5; soft = fbm(n, 6, rng, 4) - 0.5
    rgb = np.zeros((n, n, 3)); h = np.zeros((n, n))
    for k in range(4):
        q = slice(k * s, (k + 1) * s); f, m = fine[q], soft[q]
        dust = 0.10 * np.clip(1 - D / 0.05, 0, 1) + 0.16 * np.clip((D - 0.35) / 0.5, 0, 1) * np.clip(0.5 + 2.2 * m, 0, 1)
        if k == 2:                                                                   # boards of 180 mm along the eave, butted at different places
            b = np.floor(D / 0.182).astype(int); y = (D % 0.182) / 0.182
            cut = rng.uniform(0, 3.64, 5)[b]; piece = ((U_ - cut) % 3.64 > 1.9).astype(int)
            tone = rng.normal(0, 0.10, (5, 2))[b, piece]
            grain = np.concatenate([tnoise(n, 7, 170, np.random.default_rng(150 + i))[i * s // 5: (i + 1) * s // 5 + 1] for i in range(5)])[:s] - 0.5
            v = 0.66 * (1 + tone) * (1 + 0.36 * grain + 0.2 * m)
            seam = np.maximum(np.clip(1 - np.minimum(y, 1 - y) / 0.016, 0, 1), np.clip(1 - np.abs(((U_ - cut) % 3.64) - 1.9) / 0.003, 0, 1))
            wet = np.clip((D - 0.45) / 0.4, 0, 1) * np.clip(0.55 + 3 * m, 0, 1)
            rgb[q] = (v * (1 - 0.8 * seam) * (1 - 0.35 * wet))[..., None] * np.array([1.0, 0.93, 0.84])
            h[q] = -seam * 1.5 + grain * 0.4
            continue
        if k == 3:
            y = (D % 0.0910) / 0.0910; seam = np.clip(1 - np.minimum(y, 1 - y) / 0.05, 0, 1)
            v = 0.90 * (1 + 0.03 * rng.normal(0, 1, 11)[np.floor(D / 0.0910).astype(int)]) * (1 + 0.05 * f + 0.05 * m) * (1 - 0.5 * seam)
            h[q] = -seam * 1.6
        else:
            x = (U_ % 0.91); seam = np.clip(1 - np.minimum(x, 0.91 - x) / 0.0030, 0, 1)
            v = 0.92 * (1 + 0.018 * rng.normal(0, 1, 4)[np.floor(U_ / 0.91).astype(int)]) * (1 + 0.05 * f + 0.05 * m) * (1 - 0.55 * seam)
            h[q] = -seam * 1.5
            if k == 0:                                                               # holes of 6 mm, 25 apart, in a strip of 150 near the wall
                hx, hy = (U_ + 0.0125) % 0.025 - 0.0125, (D - 0.0725) % 0.025 - 0.0125
                hole = np.clip((0.0040 - np.hypot(hx, hy)) / 0.0016, 0, 1) * ((D > 0.060) & (D < 0.210) & (x > 0.03) & (x < 0.88))
                v *= 1 - 0.85 * hole; h[q] -= hole * 1.2
        rgb[q] = (v * (1 - dust))[..., None] * (1 - np.clip(dust * 1.2, 0, 1)[..., None] * np.array([0.0, 0.05, 0.14]))
    nm = normal_from_height(h, 1.1)
    save("Eaves", np.clip(rgb, 0, 1), np.stack([_half_xy(nm[..., q]) for q in range(3)], -1))


def tex_flatroof():
    """Sheet waterproofing of flat roofs, 8 x 8 m: strips of 1 m with their laps, rings where puddles dry, dust, moss along the laps."""
    rng = np.random.default_rng(112); n = 1024
    c, x, j, y = _grid(n, n, 8, 1)
    soft = fbm(n, 3, rng, 6) - 0.5; fine = fbm(n, 90, rng, 2) - 0.5
    pond = fbm(n, 2, rng, 4)
    v = 0.56 * (1 + 0.05 * rng.normal(0, 1, 8)[c]) * (1 + 0.30 * soft + 0.10 * fine)
    ring = np.exp(-((pond - 0.62) / 0.012) ** 2) * 0.22 + np.exp(-((pond - 0.66) / 0.010) ** 2) * 0.14
    v *= 1 - 0.18 * np.clip((pond - 0.60) * 8, 0, 1) - ring
    v *= 1 - 0.45 * np.clip(1 - np.abs(x - 0.5) / 0.010, 0, 1) - 0.10 * ((x > 0.44) & (x < 0.5))
    rgb = grey3(v)
    m = np.clip(1 - np.abs(x - 0.52) / 0.05, 0, 1) * np.clip(4 * soft, 0, 1) * 0.6
    rgb = rgb * (1 - m[..., None]) + m[..., None] * np.array([0.34, 0.36, 0.22])
    save("FlatRoof", np.clip(rgb, 0, 1))


ALL = [tex_roofj, tex_rooftile, tex_roofseam, tex_roofsheet, tex_slate, tex_roofftile, tex_eaves, tex_flatroof]
