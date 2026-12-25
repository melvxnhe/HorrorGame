"""tex_trees.py - the pictures of the trees: Plant_TreeBark (_Color, _Normal; Standard shader) and Plant_TreeLeaf (_Color, _Surf; shader IW/Foliage).

  PY=/home/user/bpyvenv/bin/python
  $PY Tools/world/plants/tex_trees.py                      both
  $PY Tools/world/plants/tex_trees.py --bark               the barks only (layout: tree_grow.BARK)
  $PY Tools/world/plants/tex_trees.py --leaf [cell ...]    the leaves, or only these cells of them
  $PY Tools/world/plants/tex_trees.py --src FOLDER         makes src/bark_*.jpg again out of the 4K downloads (see SOURCES; needs the network files in FOLDER)

Barks: strips of CC0 scans (Poly Haven, ambientCG; CREDITS_PLANTS.md), cut to a column that repeats sideways and upwards (seam of least difference), toned to the light / middle / dark measured in
photographs of the species (research/trees_shrubs.md section 7), plus what the species needs: lenticels, lichen, scars. Dogwood, crape myrtle and the smooth bark of young wood are made here.
"""
import math
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tree_grow as G  # noqa: E402

Image.MAX_IMAGE_PIXELS = None
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
SRC = os.path.join(HERE, "src")
OUT = os.path.join(REPO, "Assets", "Iwatsuki", "Art", "Textures", "Plant_TreeBark")
PPM, GUT, SIZE = G.PPM, G.GUT, G.SIZE

# name: folder and files of the 4K download, width of the scan in metres, box of the strip (x0, y0, x1, y1 as shares), size of the strip
SOURCES = {
    "zelkova": ("japanese_zelkova_bark/diff.jpg", "japanese_zelkova_bark/nor_gl.jpg", 1.8, (0.335, 0.05, 0.655, 0.86)),      # Poly Haven
    "cherry": ("sakura_bark/diff.jpg", "sakura_bark/nor_gl.jpg", 1.6, (0.36, 0.05, 0.66, 0.95)),                              # Poly Haven
    "willow": ("bark_willow_02/diff.jpg", "bark_willow_02/nor_gl.jpg", 2.15, (0.70, 0.02, 0.965, 0.70)),                      # Poly Haven
    "camphor": ("japanese_camphor_bark/diff.jpg", "japanese_camphor_bark/nor_gl.jpg", 1.8, (0.27, 0.05, 0.57, 0.86)),         # Poly Haven
    "ginkgo": ("z001/Bark001_4K-JPG_Color.jpg", "z001/Bark001_4K-JPG_NormalGL.jpg", None, (0.32, 0.0, 1.0, 1.0)),             # ambientCG Bark001
}


def make_src(folder):
    for n, (c, nn, m, (x0, y0, x1, y1)) in SOURCES.items():
        for part, f in (("color", c), ("normal", nn)):
            im = Image.open(os.path.join(folder, f)).convert("RGB")
            w, h = im.size
            im = im.crop((int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h)))
            size = (int((x1 - x0) * m * PPM), int((y1 - y0) * m * PPM)) if m else (420, 2360)         # ginkgo: ridges of 2 to 4 cm, drawn out along the trunk
            im.resize(size, Image.LANCZOS).save(os.path.join(SRC, "bark_%s_%s.jpg" % (n, part)), quality=93)
            print(n, part, size)


# ---------------------------------------------------------------- noise that repeats

def tnoise(r, h, w, ch, cw):
    """Smooth noise -1..1 that repeats at the edges; ch, cw = size of a grain in pixels."""
    gh, gw = max(1, int(round(h / ch))), max(1, int(round(w / cw)))
    g = r.random((gh, gw)) * 2 - 1
    y, x = (np.arange(h) + 0.5) / h * gh - 0.5, (np.arange(w) + 0.5) / w * gw - 0.5
    y0, x0 = np.floor(y).astype(int), np.floor(x).astype(int)
    fy, fx = y - y0, x - x0
    fy, fx = (fy * fy * (3 - 2 * fy))[:, None], (fx * fx * (3 - 2 * fx))[None]
    a, b = g[np.ix_(y0 % gh, x0 % gw)], g[np.ix_(y0 % gh, (x0 + 1) % gw)]
    c, d = g[np.ix_((y0 + 1) % gh, x0 % gw)], g[np.ix_((y0 + 1) % gh, (x0 + 1) % gw)]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def tfbm(r, h, w, ch, cw, n=4, fall=0.55):
    s, a, t = np.zeros((h, w)), 1.0, 0.0
    for k in range(n):
        s += a * tnoise(r, h, w, max(2, ch / 2 ** k), max(2, cw / 2 ** k))
        t += a
        a *= fall
    return s / t


def sm(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def normal_of(h, strength):
    """Height in pixels -> normal (x right, y up)."""
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5 * strength
    dy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) * 0.5 * strength                  # rows go down, y goes up
    n = np.dstack([-dx, -dy, np.ones_like(h)])
    return n / np.linalg.norm(n, axis=2, keepdims=True)


# ---------------------------------------------------------------- a strip that repeats

def _seam(e):
    """Path of least cost from top to bottom of the cost picture e: column per row."""
    c = e.copy()
    for i in range(1, len(c)):
        p = c[i - 1]
        c[i] += np.minimum(np.minimum(np.r_[1e9, p[:-1]], p), np.r_[p[1:], 1e9])
    j = int(c[-1].argmin())
    out = [j]
    for i in range(len(c) - 2, -1, -1):
        a, b = max(0, j - 1), min(c.shape[1], j + 2)
        j = a + int(c[i, a:b].argmin())
        out.append(j)
    return np.array(out[::-1])


def repeat_x(a, w, ov, soft=3.0):
    """a (h, >= w + ov, c) -> (h, w, c) that repeats sideways: the first ov columns are joined with what follows the last one along the seam of least difference."""
    L, R = a[:, :ov], a[:, w:w + ov]
    e = np.abs(L[..., :3] - R[..., :3]).sum(2) + 0.02 * np.abs(np.linspace(-1, 1, ov))[None] ** 4 * 10
    s = _seam(ndi.gaussian_filter(e, 1.0))
    k = np.clip((np.arange(ov)[None] - s[:, None]) / soft + 0.5, 0, 1)[..., None]
    out = a[:, :w].copy()
    out[:, :ov] = R * (1 - k) + L * k
    return out


def repeating(a, h, w, ovx, ovy):
    a = repeat_x(a[:h + ovy], w, ovx)
    return repeat_x(a.transpose(1, 0, 2), h, ovy).transpose(1, 0, 2)


def tone(c, light, middle, dark, q=(8, 50, 93), keep=0.0):
    """Every channel bent so that its percentiles q become dark, middle, light (0-255); keep = share of the scan's own colour differences around the grey line that stays."""
    g = c @ np.array((0.3, 0.59, 0.11))
    P = np.percentile(g, q)
    T = np.array((dark, middle, light), float) / 255
    g2 = np.interp(g, np.r_[P[0] - (P[1] - P[0]), P, P[2] + (P[2] - P[1])], np.r_[0, 1, 2, 3, 4])
    V = np.vstack([T[0] * 0.55, T, np.minimum(1, T[2] * 1.15)])
    out = np.stack([np.interp(g2, np.arange(5), V[:, k]) for k in range(3)], -1)
    if keep:
        own = c / np.maximum(g, 0.02)[..., None]
        own = own / np.median(own.reshape(-1, 3), axis=0)
        out = out * own ** keep
    return np.clip(out, 0, 1)


def scan(name, w, r):
    c = np.asarray(Image.open(os.path.join(SRC, "bark_%s_color.jpg" % name)), np.float32) / 255
    n = np.asarray(Image.open(os.path.join(SRC, "bark_%s_normal.jpg" % name)), np.float32) / 255 * 2 - 1
    a = np.dstack([c, n[..., :2]])
    ovx = min(a.shape[1] - w, 130)
    a = repeating(a, SIZE, w, ovx, min(a.shape[0] - SIZE, 180))
    c, n = a[..., :3], a[..., 3:]
    # take the slow change of light out of the scan (it would show as stripes)
    g = c.mean(2)
    lo = ndi.gaussian_filter(g, (90, 60), mode="wrap")
    c = c * (g.mean() / lo)[..., None] ** 0.6
    n = np.dstack([n, np.sqrt(np.clip(1 - (n ** 2).sum(2), 0.05, 1))])
    return c, n


def add_height(n, h, strength):
    m = normal_of(h, strength)
    o = np.dstack([n[..., :2] / n[..., 2:] + m[..., :2] / m[..., 2:], np.ones(n.shape[:2])])
    return o / np.linalg.norm(o, axis=2, keepdims=True)


def rosettes(r, h, w, n, rad, squash=1.0):
    """Lichen: crusts with lobed edges; returns coverage 0-1, relief."""
    a, z = np.zeros((h, w)), np.zeros((h, w))
    yy, xx = np.mgrid[0:h, 0:w]
    wob = tfbm(r, h, w, 26, 26, 3)
    fine = tfbm(r, h, w, 7, 7, 2)
    for _ in range(n):
        cy, cx, R = r.random() * h, r.random() * w, r.uniform(*rad)
        dy, dx = (yy - cy + h / 2) % h - h / 2, (xx - cx + w / 2) % w - w / 2
        d = np.hypot(dx, dy * squash) / R + wob * 0.45 + fine * 0.18
        k = 1 - sm(0.86, 1.0, d)
        a = np.maximum(a, k * (0.75 + 0.25 * sm(0.15, 0.8, d)))
        z = np.maximum(z, k)
    return a, z


# ---------------------------------------------------------------- the species

def zelkova(w, r):
    c, n = scan("zelkova", w, r)
    c = tone(c, (134, 132, 121), (92, 89, 78), (58, 54, 45), keep=0.85)
    a, z = rosettes(r, SIZE, w, 16, (10, 34))
    a *= 0.62
    c = c * (1 - a[..., None]) + np.array((132, 141, 128)) / 255 * (0.85 + 0.15 * tfbm(r, SIZE, w, 9, 9, 2))[..., None] * a[..., None]
    # rows of lenticels
    h = np.zeros((SIZE, w))
    for _ in range(170):
        y, x, L = r.integers(SIZE), r.integers(w), r.uniform(3, 8)
        yy, xx = (np.arange(-5, 6) + y) % SIZE, (np.arange(-14, 15) + x) % w
        e = np.clip(1.3 - np.hypot(np.arange(-14, 15)[None] / L, np.arange(-5, 6)[:, None] / 2.0), 0, 1)
        h[np.ix_(yy, xx)] = np.maximum(h[np.ix_(yy, xx)], e)
    c = c * (1 - 0.55 * h[..., None]) + np.array((128, 92, 62)) / 255 * (0.55 * h[..., None])
    return c, add_height(n, h + z * 0.6, 1.2)


def cherry(w, r):
    c, n = scan("cherry", w, r)
    c = tone(c, (146, 141, 134), (92, 86, 82), (52, 47, 45), keep=0.6)
    h = np.zeros((SIZE, w))
    for _ in range(330):                                                          # lenticels: rough brown lines across
        y, x, L, t = r.integers(SIZE), r.integers(w), min(w * 0.45, r.uniform(8, 60) * r.uniform(0.6, 1.4)), r.uniform(1.6, 4.0)
        X = np.arange(-int(L) - 2, int(L) + 3)
        Y = np.arange(-7, 8)
        if len(X) >= w:
            continue
        bend = 2.0 * np.sin(X * 0.05 + x)
        e = np.clip(1.25 - np.hypot(X[None] / L, (Y[:, None] - bend[None]) / t) ** 1.5 + 0.35 * (r.random((len(Y), len(X))) - 0.5), 0, 1)
        yy, xx = (Y + y) % SIZE, (X + x) % w
        h[np.ix_(yy, xx)] = np.maximum(h[np.ix_(yy, xx)], e)
    k = (0.72 * h)[..., None]
    c = c * (1 - k) + (np.array((122, 90, 68)) / 255 * (0.8 + 0.35 * r.random((SIZE, w)))[..., None]) * k
    a, z = rosettes(r, SIZE, w, 20, (8, 44))
    a = (a * 0.85)[..., None]
    c = c * (1 - a) + np.array((158, 166, 146)) / 255 * (0.82 + 0.24 * tfbm(r, SIZE, w, 6, 6, 2))[..., None] * a
    return c, add_height(n, h * 2.2 + z * 1.0, 1.0)


def willow(w, r):
    c, n = scan("willow", w, r)
    c = tone(c, (140, 129, 119), (88, 79, 71), (36, 32, 29), keep=0.3)
    a, _ = rosettes(r, SIZE, w, 22, (8, 26))
    g = c.mean(2)
    a = (a * 0.55 * sm(0.26, 0.42, g))[..., None]                                 # lichen on the crests only
    return c * (1 - a) + np.array((128, 138, 112)) / 255 * a, n


def camphor(w, r):
    c, n = scan("camphor", w, r)
    c = tone(c, (150, 134, 121), (110, 95, 82), (62, 52, 43), keep=0.35)
    m = (sm(0.05, 0.45, tfbm(r, SIZE, w, 260, 90, 4)) * 0.42)[..., None]          # grey-green film
    return c * (1 - m) + c.mean(2, keepdims=True) * np.array((0.93, 1.05, 0.82)) * m, n


def ginkgo(w, r):
    c, n = scan("ginkgo", w, r)
    g = c.mean(2)
    c = tone(c, (150, 143, 134), (102, 95, 87), (36, 32, 29), keep=0.15)
    k = (sm(0.28, 0.40, g) * (1 - sm(0.42, 0.55, g)) * 0.45)[..., None]
    c = c * (1 - k) + np.array((94, 80, 68)) / 255 * k                            # warm brown on the sides of the ridges
    n = n * np.array((2.0, 1.0, 1.0))
    return c, n / np.linalg.norm(n, axis=2, keepdims=True)


def dogwood(w, r):
    """The crocodile: blocks of 6 to 15 mm in rows, deep cracks between them."""
    H = SIZE
    nx, ny = max(2, int(round(w / 15.5))), int(round(H / 19.0))
    yy, xx = np.mgrid[0:H, 0:w].astype(float)
    wx, wy = tfbm(r, H, w, 40, 40, 3) * 7, tfbm(r, H, w, 40, 40, 3) * 7
    gx, gy = (xx + wx) / w * nx, (yy + wy) / H * ny
    jit = r.random((ny, nx, 2)) * 0.62 + 0.19
    tint, high = r.random((ny, nx)), r.random((ny, nx))
    shift = r.random(nx) * 1.0
    d1, d2, own = np.full((H, w), 9.0), np.full((H, w), 9.0), np.zeros((H, w))
    top = np.zeros((H, w))
    ix = np.floor(gx).astype(int)
    for ox in (-1, 0, 1):
        cx = ix + ox
        sh = shift[cx % nx]
        iy = np.floor(gy - sh).astype(int)
        for oy in (-1, 0, 1):
            cy = iy + oy
            j = jit[cy % ny, cx % nx]
            q = np.maximum(np.abs(gx - cx - j[..., 0]) * 1.05, np.abs(gy - sh - cy - j[..., 1])) * 0.55 + np.hypot(gx - cx - j[..., 0], gy - sh - cy - j[..., 1]) * 0.45
            m = q < d1
            d2 = np.where(m, d1, np.minimum(d2, q))
            own = np.where(m, tint[cy % ny, cx % nx], own)
            top = np.where(m, high[cy % ny, cx % nx], top)
            d1 = np.where(m, q, d1)
    e = d2 - d1
    fine, mid = tfbm(r, H, w, 5, 5, 3), tfbm(r, H, w, 90, 60, 3)
    scale_ = tfbm(r, H, w, 3, 9, 3)                                              # each block is flaky and cracked a second time, finer
    h = sm(0.0, 0.17, e + fine * 0.035) * (0.70 + 0.30 * top) + fine * 0.07 + scale_ * 0.07 - 0.16 * sm(0.55, 0.9, np.abs(tfbm(r, H, w, 9, 14, 2))) * (e > 0.12)
    t = np.clip(h, 0, 1)
    crack, side_, face = np.array((38, 31, 25)), np.array((92, 77, 61)), np.array((152, 134, 114))
    c = np.where((t < 0.45)[..., None], crack + (side_ - crack) * (t / 0.45)[..., None], side_ + (face - side_) * ((t - 0.45) / 0.55)[..., None]) / 255
    c = c * (0.80 + 0.30 * own + 0.12 * fine + 0.14 * scale_ + 0.10 * mid)[..., None] * np.where((own > 0.78)[..., None], np.array((1.05, 0.97, 0.93)), 1.0)
    a, _ = rosettes(r, H, w, 14, (5, 16))
    a = (a * 0.5 * sm(0.5, 0.8, t))[..., None]
    c = c * (1 - a) + np.array((128, 142, 120)) / 255 * a
    return np.clip(c, 0, 1), normal_of(ndi.gaussian_filter(h, 0.8, mode="wrap") * 7.0, 1.0)


def crape(w, r):
    """Smooth like skin: thin sheets come off in long patches, under them pale cream and pinkish grey; old skin grey-brown; soft lengthwise ripples."""
    H = SIZE
    wy, wx = tfbm(r, H, w, 150, 50, 3), tfbm(r, H, w, 160, 40, 3)

    def patch(ch, cw, k):
        f = tfbm(r, H, w, ch, cw, 4, 0.5)
        f = f[(np.arange(H)[:, None] + (wy * 26).astype(int)) % H, (np.arange(w)[None] + (wx * 9).astype(int)) % w]
        return f - np.quantile(f, k)
    tones = [np.array(v) / 255 for v in ((128, 116, 106), (165, 149, 133), (198, 184, 163), (112, 92, 76), (181, 158, 137))]
    c = np.repeat(np.repeat(tones[0][None, None], H, 0), w, 1).astype(float)
    h = np.zeros((H, w))
    for (ch, cw, k, i, lift) in ((330, 60, 0.45, 1, -0.35), (210, 42, 0.66, 2, -0.4), (260, 36, 0.80, 4, -0.3), (240, 26, 0.90, 3, 0.35)):
        f = patch(ch, cw, k)
        soft = 0.012 + 0.05 * sm(-0.2, 0.5, tfbm(r, H, w, 70, 40, 2))             # in places the sheet has long gone and the border has faded
        m = sm(-soft, soft, f)[..., None]
        edge = np.exp(-(f / 0.016) ** 2)[..., None] * (0.014 / soft)[..., None]    # the rim of the sheet curls up and throws a thin shade
        c = c * (1 - m) + tones[i] * m
        c = c * (1 - 0.26 * edge)
        h += lift * m[..., 0]
    grain = tfbm(r, H, w, 60, 4, 3)
    rip = tfbm(r, H, w, 420, 34, 2)
    c = c * (1 + 0.055 * grain + 0.09 * rip + 0.03 * tfbm(r, H, w, 5, 5, 2))[..., None]
    streak = sm(0.42, 0.75, tfbm(r, H, w, 500, 16, 3))[..., None]                 # dark run-off lines
    c = c * (1 - 0.38 * streak) + np.array((70, 52, 38)) / 255 * 0.38 * streak
    return np.clip(c, 0, 1), normal_of(ndi.gaussian_filter(h, 1.3, mode="wrap") * 1.5 + rip * 7 + grain * 0.6, 1.0)


def smooth(w, r):
    """Young wood of every species, and smooth-barked garden trees: grey-brown skin, dots of lenticels in lines, faint streaks, a film of green."""
    H = SIZE
    base = np.array((104, 93, 80)) / 255
    c = base[None, None] * (1 + 0.16 * tfbm(r, H, w, 180, 30, 4) + 0.10 * tfbm(r, H, w, 40, 6, 3))[..., None]
    k = (sm(0.1, 0.6, tfbm(r, H, w, 300, 60, 3)) * 0.30)[..., None]
    c = c * (1 - k) + np.array((92, 98, 72)) / 255 * k
    h = np.zeros((H, w))
    for _ in range(520):
        y, x, a, b = r.integers(H), r.integers(w), r.uniform(1.0, 2.4), r.uniform(1.0, 2.0)
        Y, X = np.arange(-5, 6), np.arange(-5, 6)
        e = np.clip(1.4 - np.hypot(X[None] / a, Y[:, None] / b), 0, 1)
        i = np.ix_((Y + y) % H, (X + x) % w)
        h[i] = np.maximum(h[i], e)
    c = c * (1 - 0.35 * h[..., None]) + np.array((150, 132, 110)) / 255 * 0.35 * h[..., None]
    return np.clip(c, 0, 1), normal_of(h * 1.2 + tfbm(r, H, w, 120, 8, 3) * 1.4, 1.0)


def misc(w, r):
    """End grain of an old cut, black hollow, dead grey wood, palm rope, the grey round post of a support. Rows from the bottom: tree_grow.MISC."""
    H = SIZE
    c, h = np.full((H, w, 3), 0.3), np.zeros((H, w))

    def put(name, col, hh=None):
        y0, n = G.MISC[name]
        c[H - y0 - n:H - y0] = np.clip(col, 0, 1)
        if hh is not None:
            h[H - y0 - n:H - y0] = hh
    y, x = np.mgrid[0:64, 0:w] - 31.5
    d = np.hypot(x, y) / 31.5
    a = np.arctan2(y, x)
    ring = np.sin(d * 46 + 1.2 * np.sin(a * 3)) * 0.5 + 0.5
    crack = np.maximum.reduce([np.exp(-((np.angle(np.exp(1j * (a - q)))) / (0.05 + 0.02 * k)) ** 2) * sm(0.1, 0.3, d) for k, q in enumerate((0.4, 1.9, 2.8, -1.1, -2.2))])
    g = 0.42 + 0.07 * ring + 0.05 * r.standard_normal((64, w)) - 0.26 * crack - 0.14 * sm(0.3, 0.0, d)
    put("cut", g[..., None] * np.array((1.0, 0.93, 0.83)), ring * 0.6 - crack * 2)
    put("hollow", np.full((48, w, 3), 0.035))
    n = 1024
    f = tfbm(r, n, w, 200, 4, 4)
    ck = sm(0.35, 0.6, tfbm(r, n, w, 260, 6, 3))
    put("dead", (0.42 + 0.13 * f - 0.24 * ck)[..., None] * np.array((1.0, 0.95, 0.88)), f * 1.5 - ck * 3)
    n = 256
    yy, xx = np.mgrid[0:n, 0:w]
    t = (yy + xx * 0.35) % 16 / 16
    s = np.sin(t * math.pi) ** 0.6
    put("rope", (0.05 + 0.13 * s + 0.05 * tfbm(r, n, w, 3, 9, 2))[..., None] * np.array((1.0, 0.82, 0.62)), s * 4)
    n = 616
    f = tfbm(r, n, w, 160, 5, 4)
    put("post", (0.40 + 0.11 * f - 0.18 * sm(0.45, 0.7, tfbm(r, n, w, 200, 5, 3)))[..., None] * np.array((1.0, 0.96, 0.90)), f * 1.5)
    return c, normal_of(h, 0.8)


MAKERS = {"zelkova": zelkova, "cherry": cherry, "willow": willow, "ginkgo": ginkgo, "camphor": camphor, "dogwood": dogwood, "crape": crape, "smooth": smooth, "misc": misc}


def bark(sheet="/home/user/pw/work/trees/bark_sheet.png"):
    C, N = np.zeros((SIZE, SIZE, 3)), np.zeros((SIZE, SIZE, 3))
    for k, (name, (x0, w)) in enumerate(G.BARK.items()):
        r = np.random.default_rng(7100 + k)
        c, n = MAKERS[name](w - 2 * GUT, r)
        i = (np.arange(w) - GUT) % (w - 2 * GUT)
        C[:, x0:x0 + w], N[:, x0:x0 + w] = c[:, i], n[:, i]
        print("bark %-8s %4d px  %.3f m  mean %.3f %.3f %.3f" % (name, w, (w - 2 * GUT) / PPM, *c.mean((0, 1))), flush=True)
    os.makedirs(OUT, exist_ok=True)
    # half the width, full height (2.7 MB instead of 5.3): the filter smears 22 pixels to the side and leaves rows sharp, so across the trunk half the pixels are lost anyway
    Image.fromarray((C.reshape(SIZE, SIZE // 2, 2, 3).mean(2).clip(0, 1) * 255 + 0.5).astype(np.uint8), "RGB").save(os.path.join(OUT, "Plant_TreeBark_Color.png"), compress_level=6)
    half = N.reshape(SIZE // 2, 2, SIZE // 2, 2, 3).mean((1, 3))                  # relief at half size: BC7 1.3 MB instead of 5.3; the colour carries the form (results/bench.md)
    half /= np.linalg.norm(half, axis=2, keepdims=True)
    Image.fromarray(((half * 0.5 + 0.5) * 255 + 0.5).astype(np.uint8), "RGB").save(os.path.join(OUT, "Plant_TreeBark_Normal.png"), compress_level=6)
    if sheet:
        l = np.array((-0.55, 0.35, 0.75))
        s = np.clip((N @ (l / np.linalg.norm(l))), 0, 1)[..., None] * 1.15 + 0.12
        im = np.concatenate([C, C * s], 0)
        Image.fromarray((np.clip(im, 0, 1) * 255).astype(np.uint8)).save(sheet)


def main():
    a = sys.argv[1:]
    if "--src" in a:
        return make_src(a[a.index("--src") + 1])
    if "--leaf" not in a:
        bark()
    if "--bark" not in a:
        import tex_trees_leaf as T
        T.main(a[a.index("--leaf") + 1:] if "--leaf" in a else [])


if __name__ == "__main__":
    main()
