"""cafe.py - procedural textures, sign and paper atlases of よたか珈琲店 (owner: café modeller; Design/PhaseC/CAFE_DESIGN.md §5, §9;
RESEARCH_CAFE.md §6.2-6.3, §7.3; WORLD.md "Materials").

Run:  /home/user/bpyvenv/bin/python Tools/world/textures/cafe.py        (cafe_build.py runs it first)

Own work only: numpy noise and Pillow drawing with fixed seeds, no external images. Japanese text is rendered with Noto Sans /
Serif CJK JP (SIL OFL 1.1, /usr/share/fonts/opentype/noto/, already in CREDITS.md). Every name is invented (NAMES.md), every
text is our own wording; staff names on the shift board are invented placeholders. The nightjar mark is our own drawing.
Look Lab ambientCG textures (CC0, already credited) are reused by reference in the materials registry, not copied.

Outputs: Assets/Iwatsuki/Art/Textures/Cafe_<Name>/Cafe_<Name>_Color.png (+ _Normal, _Emission), 1024² (2048² for floors, walls
and the atlases), and Assets/Iwatsuki/Art/Textures/Cafe_Signs/Cafe_Atlas_index.json (cell rectangles in UV space, v up).
Deterministic: two runs write byte-identical files.
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
TEX = os.path.join(REPO, "Assets", "Iwatsuki", "Art", "Textures")
FONT_DIR = "/usr/share/fonts/opentype/noto"
SANS_B = os.path.join(FONT_DIR, "NotoSansCJK-Bold.ttc")
SANS_R = os.path.join(FONT_DIR, "NotoSansCJK-Regular.ttc")
SERIF_B = os.path.join(FONT_DIR, "NotoSerifCJK-Bold.ttc")
SERIF_R = os.path.join(FONT_DIR, "NotoSerifCJK-Regular.ttc")
JP = 0
INDEX = {}          # atlas name -> cell -> [u0, v0, u1, v1]


def log(*a):
    print("[cafe-tex]", *a)
    sys.stdout.flush()


# ----------------------------------------------------------------------------------------------- helpers
def tnoise(n, cx, cy, rng):
    g = rng.random((cy, cx))
    ys = np.arange(n) * cy / n; xs = np.arange(n) * cx / n
    y0 = np.floor(ys).astype(int); x0 = np.floor(xs).astype(int)
    fy = ys - y0; fx = xs - x0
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


def normal_from_height(h, strength=4.0):
    gy, gx = np.gradient(h.astype(np.float64))
    nx, ny, nz = -gx * strength, gy * strength, np.ones_like(h)       # OpenGL convention (green up), Unity normal map
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    rgb = np.stack([nx / ln, ny / ln, nz / ln], -1) * 0.5 + 0.5
    return Image.fromarray((rgb * 255 + 0.5).clip(0, 255).astype(np.uint8), "RGB")


def to_img(a):
    return Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB")


def tint(gray, c0, c1):
    g = gray[..., None]
    return np.array(c0)[None, None, :] * (1 - g) + np.array(c1)[None, None, :] * g


def save(name, color, normal=None, emission=None):
    d = os.path.join(TEX, "Cafe_" + name)
    os.makedirs(d, exist_ok=True)
    color.save(os.path.join(d, "Cafe_%s_Color.png" % name), optimize=False)
    if normal is not None:
        normal.save(os.path.join(d, "Cafe_%s_Normal.png" % name), optimize=False)
    if emission is not None:
        emission.save(os.path.join(d, "Cafe_%s_Emission.png" % name), optimize=False)
    log("Cafe_%s %dx%d%s%s" % (name, color.size[0], color.size[1], " +normal" if normal is not None else "", " +emission" if emission is not None else ""))


def font(path, size):
    return ImageFont.truetype(path, size, index=JP)


def fit_font(draw, text, path, box_w, box_h, start=400, vertical=False, spacing=1.0):
    s = start
    while s > 8:
        f = font(path, s)
        if vertical:
            w = max(draw.textlength(ch, font=f) for ch in text if ch.strip()) if text.strip() else 0
            h = s * spacing * len(text)
        else:
            l, t, r, b = draw.textbbox((0, 0), text, font=f)
            w, h = r - l, b - t
        if w <= box_w and h <= box_h:
            return f
        s = int(s * 0.93)
    return font(path, 8)


def text_center(draw, box, text, path, fill, start=400, vertical=False, spacing=1.05, anchor_y=0.5):
    x0, y0, x1, y1 = box
    f = fit_font(draw, text, path, x1 - x0, y1 - y0, start, vertical, spacing)
    if vertical:
        n = len(text); s = f.size * spacing
        top = y0 + (y1 - y0 - s * n) * anchor_y
        for i, ch in enumerate(text):
            if ch == " ":
                continue
            draw.text(((x0 + x1) / 2, top + s * (i + 0.5)), ch, font=f, fill=fill, anchor="mm")
    else:
        draw.text(((x0 + x1) / 2, y0 + (y1 - y0) * anchor_y), text, font=f, fill=fill, anchor="mm")
    return f


def text_lines(draw, x, y, lines, path, size, fill, lead=1.45, w=None):
    f = font(path, size)
    for ln in lines:
        if isinstance(ln, tuple):
            left, right = ln
            draw.text((x, y), left, font=f, fill=fill)
            if right and w:
                draw.text((x + w, y), right, font=f, fill=fill, anchor="ra")
        else:
            draw.text((x, y), ln, font=f, fill=fill)
        y += size * lead
    return y


def cell(atlas, name, rect, size):
    """Register an atlas cell (px rect x, y, w, h from the top-left) in UV space (v up)."""
    x, y, w, h = rect
    W, H = size
    INDEX.setdefault(atlas, {})[name] = [round(x / W, 6), round(1 - (y + h) / H, 6), round((x + w) / W, 6), round(1 - y / H, 6)]


# ----------------------------------------------------------------------------------------------- the mark (our own nightjar)
def nightjar(draw, cx, cy, r, ring, bird, bg=None, ring_w=None):
    """Nightjar in a circle: a ring and a gliding bird silhouette (long pointed wings, small head, long tail). Own design."""
    if bg is not None:
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=bg)
    rw = ring_w or max(2, int(r * 0.09))
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=ring, width=rw)
    s = r * 0.78
    def P(x, y):
        return (cx + x * s, cy + y * s)
    body = [P(-0.10, -0.02), P(0.05, -0.10), P(0.20, -0.08), P(0.28, -0.02), P(0.20, 0.04), P(0.0, 0.08), P(-0.20, 0.10),
            P(-0.62, 0.20), P(-0.70, 0.13), P(-0.40, 0.04)]
    draw.polygon(body, fill=bird)
    wing_l = [P(0.02, -0.06), P(-0.20, -0.38), P(-0.55, -0.62), P(-0.48, -0.50), P(-0.30, -0.20), P(-0.10, 0.02)]
    wing_r = [P(0.10, -0.04), P(0.35, -0.30), P(0.78, -0.42), P(0.70, -0.32), P(0.40, -0.12), P(0.12, 0.05)]
    draw.polygon(wing_l, fill=bird)
    draw.polygon(wing_r, fill=bird)
    draw.ellipse((cx + 0.24 * s, cy - 0.10 * s, cx + 0.36 * s, cy + 0.02 * s), fill=bird)
    # a crescent moon above the right wing
    mx, my, mr = cx + 0.42 * s, cy - 0.70 * s, 0.13 * s
    draw.ellipse((mx - mr, my - mr, mx + mr, my + mr), fill=bird)
    if bg is not None:
        draw.ellipse((mx - mr + 0.07 * s, my - mr - 0.03 * s, mx + mr + 0.07 * s, my + mr - 0.03 * s), fill=bg)


# ----------------------------------------------------------------------------------------------- surfaces
def tile_grey():
    """Light-grey 600 x 600 porcelain tile, 2048 px = 2.4 m (4 x 4 tiles), 3 mm grout (CD§5 front floor)."""
    n = 2048; rng = np.random.default_rng(101)
    base = 0.80 + 0.05 * (fbm(n, 6, rng) - 0.5) + 0.03 * (fbm(n, 48, rng) - 0.5)
    speck = (rng.random((n, n)) > 0.997) * -0.15
    img = base + speck
    h = np.ones((n, n))
    px = n / 4
    for k in range(5):
        for a in (int(k * px) - 3, int(k * px) + 2):
            a = a % n
            img[:, a:a + 2] = 0.55; img[a:a + 2, :] = 0.55; h[:, a:a + 2] = 0; h[a:a + 2, :] = 0
    # per-tile tone
    for i in range(4):
        for j in range(4):
            img[int(i * px) + 3:int((i + 1) * px) - 3, int(j * px) + 3:int((j + 1) * px) - 3] += rng.uniform(-0.02, 0.02)
    col = tint(img, (0.0, 0.0, 0.0), (0.93, 0.93, 0.92))
    save("TileGrey", to_img(col), normal_from_height(h, 2.0))


def anti_slip():
    """Grey anti-slip tile, 1024 = 1.2 m (4 x 4 tiles of 300 mm), raised dots (CD§5 bar / kitchen floor)."""
    n = 1024; rng = np.random.default_rng(102)
    img = 0.55 + 0.06 * (fbm(n, 8, rng) - 0.5)
    h = np.zeros((n, n))
    yy, xx = np.mgrid[0:n, 0:n]
    dots = (((xx % 32) - 16) ** 2 + ((yy % 32) - 16) ** 2) < 25
    h[dots] = 1; img = img + dots * 0.05
    px = n // 4
    for k in range(5):
        a = (k * px) % n
        img[:, max(0, a - 2):a + 2] = 0.35; img[max(0, a - 2):a + 2, :] = 0.35; h[:, max(0, a - 2):a + 2] = -1; h[max(0, a - 2):a + 2, :] = -1
    save("AntiSlip", to_img(tint(img, (0, 0, 0), (0.85, 0.85, 0.83))), normal_from_height(h, 1.5))


def checker():
    """Black-and-cream 300 mm checker, 1024 = 1.2 m (CD§5 風除室 strip)."""
    n = 1024; rng = np.random.default_rng(103)
    yy, xx = np.mgrid[0:n, 0:n]
    c = ((xx // 256 + yy // 256) % 2).astype(float)
    noise = 0.04 * (fbm(n, 10, rng) - 0.5)
    col = np.where(c[..., None] > 0.5, np.array([0.90, 0.86, 0.76]), np.array([0.09, 0.09, 0.10])) + noise[..., None]
    h = np.ones((n, n))
    for k in range(5):
        a = (k * 256) % n
        col[:, max(0, a - 2):a + 2] = 0.45; col[max(0, a - 2):a + 2, :] = 0.45; h[:, max(0, a - 2):a + 2] = 0; h[max(0, a - 2):a + 2, :] = 0
    save("Checker", to_img(col), normal_from_height(h, 1.5))


def wood_grain(n, rng, boards, along_x=True, c0=(0.3, 0.2, 0.1), c1=(0.6, 0.45, 0.3), gaps=True, stagger=True):
    """Planks running along x (u); `boards` boards across the texture. Streaky grain from anisotropic noise plus soft growth
    rings warped by low-frequency noise. Returns colour array and height."""
    img = np.zeros((n, n)); h = np.ones((n, n))
    bw = n / boards
    yy = np.mgrid[0:n, 0:n][0].astype(float)
    for b in range(boards):
        y0, y1 = int(b * bw), int((b + 1) * bw)
        r2 = np.random.default_rng(int(rng.integers(1 << 30)))
        streak = tnoise(n, 3, 90, r2) * 0.6 + tnoise(n, 6, 220, r2) * 0.4
        warp = tnoise(n, 2, 3, r2)
        rings = 0.5 + 0.5 * np.sin((yy + warp * 160) * r2.uniform(0.10, 0.16) + r2.uniform(0, 6))
        tone = r2.uniform(-0.10, 0.10)
        img[y0:y1] = (0.50 + 0.28 * (streak[y0:y1] - 0.5) + 0.14 * rings[y0:y1] ** 4 + tone)
        if gaps:
            h[y0:y0 + 2] = 0; img[y0:y0 + 2] *= 0.4
            if stagger:
                for cx in (int(r2.uniform(0.1, 0.5) * n), int(r2.uniform(0.55, 0.95) * n)):
                    h[y0:y1, cx:cx + 2] = 0; img[y0:y1, cx:cx + 2] *= 0.45
    col = tint(np.clip(img, 0, 1), c0, c1)
    if not along_x:
        col = np.transpose(col, (1, 0, 2)); h = h.T
    return col, h


def woods():
    n = 2048; rng = np.random.default_rng(104)
    col, h = wood_grain(n, rng, 14, c0=(0.13, 0.08, 0.05), c1=(0.42, 0.28, 0.17))          # 2048 = 2.0 m, 140 mm boards
    save("PlankDark", to_img(col), normal_from_height(h, 2.0))
    n = 1024; rng = np.random.default_rng(105)
    col, h = wood_grain(n, rng, 6, c0=(0.55, 0.42, 0.28), c1=(0.86, 0.74, 0.56), gaps=False)  # light oak, 1024 = 1 m
    save("OakLight", to_img(col))
    # light-oak slats: 1024 = 1 m, 16 slats 45 mm with 17 mm black gaps, vertical (CD§5 feature wall, bar front)
    rng = np.random.default_rng(106)
    col, _ = wood_grain(n, rng, 16, c0=(0.55, 0.42, 0.28), c1=(0.88, 0.76, 0.58), gaps=False, along_x=False)
    h = np.ones((n, n))
    for k in range(16):
        a = int(k * n / 16)
        col[:, a:a + 17] = (0.05, 0.05, 0.05); h[:, a:a + 17] = 0
    save("Slats", to_img(col), normal_from_height(h, 3.0))
    # walnut wainscot: 1024 = 1.1 m tall panel band, raised panels 0.5 m wide (u 1024 = 1 m)
    rng = np.random.default_rng(107)
    col, _ = wood_grain(n, rng, 8, c0=(0.10, 0.06, 0.035), c1=(0.33, 0.20, 0.12), gaps=False, along_x=False)
    h = np.full((n, n), 0.6)
    yy, xx = np.mgrid[0:n, 0:n]
    for px0 in (0, 512):
        inner = (xx >= px0 + 60) & (xx < px0 + 452) & (yy >= 140) & (yy < 900)
        bevel = (xx >= px0 + 50) & (xx < px0 + 462) & (yy >= 130) & (yy < 910)
        h[bevel] = 0.3; h[inner] = 1.0
    h[:70] = 1.2; col[:70] *= 1.15                                                     # top rail
    col[(h == 0.3)] *= 0.7
    save("Walnut", to_img(col), normal_from_height(h * 3, 3.0))
    # dark-stained beam / plain walnut (no panels), 1024 = 1 m
    rng = np.random.default_rng(108)
    col, _ = wood_grain(n, rng, 5, c0=(0.07, 0.045, 0.03), c1=(0.26, 0.16, 0.10), gaps=False)
    save("WalnutPlain", to_img(col))


def brick_tile():
    """Old shop's brick tiles: 227 x 60 mm, 10 mm joints, 1024 = 1.0 m (CD§5 siphon wall, SW base)."""
    n = 1024; rng = np.random.default_rng(109)
    col = np.zeros((n, n, 3)); h = np.zeros((n, n))
    bh, bw, j = 70 / 1000 * n, 237 / 1000 * n, 10 / 1000 * n
    mortar = np.array([0.62, 0.58, 0.52])
    col[:] = mortar
    noise = fbm(n, 16, rng)
    rows = int(math.ceil(n / bh))
    for r in range(rows):
        off = (bw / 2) * (r % 2)
        y0 = int(r * bh); y1 = min(n, int((r + 1) * bh - j))
        k = -1
        while True:
            x0 = int(off + k * bw); x1 = int(off + (k + 1) * bw - j)
            if x0 >= n:
                break
            c = np.array([rng.uniform(0.45, 0.60), rng.uniform(0.24, 0.32), rng.uniform(0.17, 0.22)])
            xa, xb = max(0, x0), min(n, x1)
            if xb > xa and y1 > y0:
                col[y0:y1, xa:xb] = c * (0.85 + 0.3 * noise[y0:y1, xa:xb, None])
                h[y0:y1, xa:xb] = 1
            k += 1
    save("BrickTile", to_img(col), normal_from_height(h, 2.5))


def stones():
    """Stone-look tops: black (chain bar ledge), green (kissaten counter), white marble-look (kissaten tables). 1024 = 1 m."""
    for name, base, vein, seed in (("StoneBlack", (0.06, 0.06, 0.065), (0.32, 0.32, 0.33), 110),
                                   ("StoneGreen", (0.07, 0.20, 0.15), (0.55, 0.65, 0.58), 111),
                                   ("Marble", (0.86, 0.85, 0.82), (0.42, 0.42, 0.42), 112)):
        n = 1024; rng = np.random.default_rng(seed)
        f = fbm(n, 3, rng, 6)
        v = np.abs(np.sin((f * 9 + np.linspace(0, 6, n)[None, :]) * math.pi))
        veins = np.clip(1 - v * 7, 0, 1) ** 2
        sp = fbm(n, 40, rng, 3)
        col = np.array(base)[None, None, :] * (0.9 + 0.2 * sp[..., None]) * (1 - veins[..., None]) + np.array(vein)[None, None, :] * veins[..., None]
        save(name, to_img(col))


def fabrics():
    """Bottle-green velvet with button tufting (normal), brown leather-look, deep red carpet. 1024 px."""
    n = 1024; rng = np.random.default_rng(113)
    f = fbm(n, 30, rng, 4)
    yy, xx = np.mgrid[0:n, 0:n].astype(float)
    # diamond tufting: 4 x 4 diamonds per texture (1024 = 0.6 m -> 150 mm diamonds), buttons at the vertices
    p = n / 4
    u = (xx % p) / p; v = (yy % p) / p
    d = np.abs(u - 0.5) + np.abs(v - 0.5)                      # 0 centre .. 1 corners
    pillow = np.cos(np.clip(d, 0, 1) * math.pi / 2) ** 0.7
    cu = np.minimum(u, 1 - u); cv = np.minimum(v, 1 - v)
    button = (np.minimum(np.hypot(cu, cv), np.hypot(np.abs(u - 0.5), np.abs(v - 0.5))) < 0.045)
    h = pillow - button * 0.6
    shade = 0.7 + 0.3 * pillow
    col = np.array([0.06, 0.22, 0.13])[None, None, :] * (shade * (0.85 + 0.3 * f))[..., None]
    col[button] = (0.04, 0.10, 0.06)
    save("Velvet", to_img(col), normal_from_height(h * 30, 1.0))
    rng = np.random.default_rng(114)
    f = fbm(n, 60, rng, 4); cr = fbm(n, 8, rng, 3)
    col = np.array([0.30, 0.17, 0.10])[None, None, :] * (0.8 + 0.35 * f + 0.2 * cr)[..., None]
    save("Leather", to_img(col), normal_from_height(f * 6, 1.5))
    rng = np.random.default_rng(115)
    f = fbm(n, 90, rng, 3); worn = fbm(n, 3, rng, 3)
    yy, xx = np.mgrid[0:n, 0:n]
    pattern = (((xx // 64) + (yy // 64)) % 2) * 0.05 + (((xx % 64) < 3) | ((yy % 64) < 3)) * -0.06    # faint woven grid
    val = 0.75 + 0.35 * f + pattern + 0.25 * (worn - 0.5)
    col = np.array([0.36, 0.05, 0.06])[None, None, :] * val[..., None]
    save("Carpet", to_img(col), normal_from_height(f * 8, 1.0))


def stained_glass():
    """Our own geometric pattern: amber squares, green diamonds, cream field, dark lead lines. 1024 px = 0.5 m. + emission."""
    n = 1024
    im = Image.new("RGB", (n, n), (225, 205, 150)); d = ImageDraw.Draw(im)
    s = n // 4
    for i in range(4):
        for j in range(4):
            x0, y0 = i * s, j * s
            d.rectangle((x0, y0, x0 + s, y0 + s), fill=(214, 140, 40) if (i + j) % 2 == 0 else (232, 212, 160))
            d.polygon([(x0 + s / 2, y0 + 14), (x0 + s - 14, y0 + s / 2), (x0 + s / 2, y0 + s - 14), (x0 + 14, y0 + s / 2)],
                      fill=(40, 120, 70) if (i + j) % 2 == 0 else (190, 110, 30))
            d.ellipse((x0 + s / 2 - 22, y0 + s / 2 - 22, x0 + s / 2 + 22, y0 + s / 2 + 22), fill=(170, 40, 30) if (i * 3 + j) % 4 == 0 else (60, 140, 90))
    lead = (25, 22, 18)
    for k in range(5):
        d.line((k * s, 0, k * s, n), fill=lead, width=10); d.line((0, k * s, n, k * s), fill=lead, width=10)
    for i in range(4):
        for j in range(4):
            x0, y0 = i * s, j * s
            d.polygon([(x0 + s / 2, y0 + 14), (x0 + s - 14, y0 + s / 2), (x0 + s / 2, y0 + s - 14), (x0 + 14, y0 + s / 2)], outline=lead, width=7)
            d.ellipse((x0 + s / 2 - 22, y0 + s / 2 - 22, x0 + s / 2 + 22, y0 + s / 2 + 22), outline=lead, width=6)
    rng = np.random.default_rng(116)
    a = np.asarray(im).astype(float) / 255 * (0.9 + 0.2 * fbm(n, 20, rng, 3))[..., None]
    col = to_img(a)
    em = to_img(np.clip(a * 1.0, 0, 1) * (a.sum(-1, keepdims=True) > 0.3))
    save("StainedGlass", col, emission=em)


def misc_surfaces():
    """Ribbed glass (staff door), shutter slats, coir mat, chalkboard, kitchen white panel."""
    n = 1024; rng = np.random.default_rng(117)
    yy, xx = np.mgrid[0:n, 0:n].astype(float)
    rib = 0.5 + 0.5 * np.sin(xx / n * 2 * math.pi * 64)
    save("RibbedGlass", to_img(tint(rib, (0.70, 0.74, 0.74), (0.90, 0.93, 0.93))), normal_from_height(rib * 4, 2.0))
    sl = (yy % 64) / 64                                                                              # roll shutter: 1024 = 1.0 m, 64 slats
    h = np.sin(sl * math.pi)
    col = tint(0.6 + 0.4 * h, (0.25, 0.26, 0.27), (0.72, 0.73, 0.74))
    save("Shutter", to_img(col), normal_from_height(h * 8, 2.0))
    f = fbm(n, 120, rng, 3)
    col = np.array([0.42, 0.30, 0.17])[None, None, :] * (0.7 + 0.6 * f)[..., None]
    save("Coir", to_img(col), normal_from_height(f * 5, 1.0))
    f = fbm(n, 6, rng, 4)
    col = np.array([0.10, 0.12, 0.11])[None, None, :] * (0.85 + 0.35 * f)[..., None]
    save("Chalk", to_img(col))


# ----------------------------------------------------------------------------------------------- atlases
CHARCOAL = (38, 38, 40)
CREAM = (238, 228, 205)
BROWN = (72, 44, 26)
WHITE = (246, 246, 242)


def signs_atlas():
    """Cafe_Signs (2048², emission = the same image for lit cells; unlit cells are black in the emission map)."""
    W = H = 2048
    im = Image.new("RGB", (W, H), (30, 30, 30)); d = ImageDraw.Draw(im)
    em = Image.new("RGB", (W, H), (0, 0, 0)); de = ImageDraw.Draw(em)
    # fascia: charcoal band, cut white letters, the mark at the left (lit from behind)
    d.rectangle((0, 0, 2048, 384), fill=CHARCOAL)
    nightjar(d, 230, 192, 150, WHITE, WHITE, bg=CHARCOAL)
    text_center(d, (420, 40, 2000, 344), "よたか珈琲店", SERIF_B, WHITE, 300)
    de.rectangle((0, 0, 2048, 384), fill=(0, 0, 0))
    nightjar(de, 230, 192, 150, WHITE, WHITE, bg=(0, 0, 0))
    text_center(de, (420, 40, 2000, 344), "よたか珈琲店", SERIF_B, WHITE, 300)
    cell("signs", "fascia", (0, 0, 2048, 384), (W, H))
    # projecting sign face: cream disc on charcoal, the mark, small name below
    for dd, lit in ((d, False), (de, True)):
        dd.rectangle((0, 384, 512, 896), fill=CHARCOAL if not lit else (25, 25, 25))
        dd.ellipse((40, 404, 472, 836), fill=CREAM)
        nightjar(dd, 256, 600, 170, BROWN, BROWN, bg=CREAM, ring_w=12)
        text_center(dd, (60, 836, 452, 890), "よたか珈琲店", SANS_B, CREAM, 50)
    cell("signs", "blade", (0, 384, 512, 512), (W, H))
    # plaques (wood, both sides): 営業中 / 準備中
    for i, (txt, sub) in enumerate((("営業中", "OPEN"), ("準備中", "CLOSED"))):
        y0 = 896 + i * 128
        d.rectangle((0, y0, 512, y0 + 128), fill=(110, 72, 40)); d.rectangle((8, y0 + 8, 504, y0 + 120), outline=(60, 36, 18), width=4)
        text_center(d, (20, y0 + 10, 380, y0 + 118), txt, SERIF_B, CREAM, 90)
        text_center(d, (380, y0 + 30, 500, y0 + 100), sub, SANS_B, CREAM, 30)
        cell("signs", "plaque_open" if i == 0 else "plaque_closed", (0, y0, 512, 128), (W, H))
    # stand sign 「喫茶 よたか」: lit cream box, brown vertical letters (384 x 768 = 1:2)
    for dd, bgc in ((d, CREAM), (de, (225, 205, 160))):
        dd.rectangle((512, 384, 896, 1152), fill=bgc)
        dd.rectangle((530, 402, 878, 1134), outline=BROWN, width=8)
        text_center(dd, (600, 430, 808, 640), "喫茶", SERIF_B, BROWN, 110, vertical=True)
        text_center(dd, (580, 650, 828, 1010), "よたか", SERIF_B, BROWN, 140, vertical=True)
        nightjar(dd, 704, 1068, 48, BROWN, BROWN, bg=bgc, ring_w=5)
    cell("signs", "stand", (512, 384, 384, 768), (W, H))
    # A-board (chalk), 512 x 768
    d.rectangle((896, 384, 1408, 1152), fill=(28, 34, 31))
    chalk = (226, 226, 214)
    text_center(d, (930, 400, 1374, 500), "本日のおすすめ", SANS_B, chalk, 70)
    text_lines(d, 940, 530, ["夏のクリームソーダ", "  メロン / いちご / ブルー", "", "サイフォン珈琲", "  〜マスターの一杯〜", "",
                             "自家製プリン（固め）"], SANS_R, 32, chalk, 1.35)
    fp = font(SANS_R, 32)
    for i, pr in ((1, "650円"), (4, "580円"), (6, "450円")):
        d.text((1385, 530 + i * 32 * 1.35), pr, font=fp, fill=chalk, anchor="ra")
    text_center(d, (930, 1010, 1374, 1060), "モーニング 7:00〜11:00", SANS_R, chalk, 40)
    text_center(d, (930, 1070, 1374, 1130), "よたか珈琲店", SERIF_B, chalk, 44)
    cell("signs", "aboard", (896, 384, 512, 768), (W, H))
    # exit sign (green box, white running figure of our own drawing + 非常口), lit
    for dd in (d, de):
        dd.rectangle((1408, 384, 2048, 624), fill=(20, 150, 80))
        dd.rectangle((1420, 396, 1640, 612), fill=WHITE)
        fx, fy = 1530, 504
        g = (20, 150, 80)
        dd.ellipse((fx - 2, fy - 80, fx + 36, fy - 42), fill=g)
        dd.line((fx + 10, fy - 40, fx - 20, fy + 20), fill=g, width=26)
        dd.line((fx - 20, fy + 20, fx + 30, fy + 50), fill=g, width=20); dd.line((fx + 30, fy + 50, fx + 20, fy + 95), fill=g, width=20)
        dd.line((fx - 20, fy + 20, fx - 60, fy + 60), fill=g, width=20); dd.line((fx - 60, fy + 60, fx - 85, fy + 50), fill=g, width=18)
        dd.line((fx + 5, fy - 25, fx + 55, fy - 5), fill=g, width=18); dd.line((fx + 5, fy - 25, fx - 45, fy - 10), fill=g, width=18)
        text_center(dd, (1650, 400, 2040, 610), "非常口", SANS_B, WHITE, 140)
    cell("signs", "exit", (1408, 384, 640, 240), (W, H))
    # menu-board light strip / pick-up lamp label
    d.rectangle((1408, 624, 2048, 784), fill=(245, 236, 210)); de.rectangle((1408, 624, 2048, 784), fill=(245, 236, 210))
    text_center(d, (1420, 630, 2036, 778), "受け取り口", SANS_B, BROWN, 110); text_center(de, (1420, 630, 2036, 778), "受け取り口", SANS_B, BROWN, 110)
    cell("signs", "pickup_lamp", (1408, 624, 640, 160), (W, H))
    # 防火管理者 notice, permit plate (small framed print), 2 cells
    d.rectangle((1408, 784, 1728, 1152), fill=(250, 250, 246)); d.rectangle((1418, 794, 1718, 1142), outline=(30, 30, 30), width=4)
    text_center(d, (1430, 810, 1706, 880), "防火管理者", SANS_B, (20, 20, 20), 54)
    text_lines(d, 1440, 900, ["氏名　佐伯 恭子", "（店長）", "", "消防計画に基づき", "防火管理を行います"], SANS_R, 28, (20, 20, 20), 1.4)
    cell("signs", "fire_manager", (1408, 784, 320, 368), (W, H))
    d.rectangle((1728, 784, 2048, 1152), fill=(246, 244, 236)); d.rectangle((1738, 794, 2038, 1142), outline=(150, 120, 60), width=8)
    text_center(d, (1750, 810, 2026, 870), "営業許可証", SERIF_B, (20, 20, 20), 50)
    text_lines(d, 1758, 890, ["業種　飲食店営業", "営業者　よたか珈琲店", "店舗　岩槻区本町", "許可番号　（見本）", "有効期限　（見本）"], SANS_R, 24, (20, 20, 20), 1.55)
    cell("signs", "permit", (1728, 784, 320, 368), (W, H))
    # small signs 512 x 128, 4 columns from y 1152
    small = [
        ("order_here", "ご注文はこちら", WHITE, CHARCOAL, True), ("pickup", "お受け取り口", WHITE, CHARCOAL, True),
        ("return", "返却口　ありがとうございました", WHITE, CHARCOAL, False), ("toilet", "お手洗い　→", WHITE, CHARCOAL, False),
        ("staff_only", "関係者以外立入禁止", WHITE, (150, 30, 30), False), ("staff_only_en", "STAFF ONLY　従業員専用", WHITE, (60, 60, 64), False),
        ("caution_floor", "足元注意", (20, 20, 20), (250, 210, 30), False), ("fridge_temp", "冷蔵庫 10℃以下", (20, 20, 20), (240, 240, 236), False),
        ("handwash", "手洗い励行", (255, 255, 255), (30, 110, 170), False), ("no_smoking", "店内全席禁煙", WHITE, (60, 60, 64), False),
        ("in_use", "使用中", WHITE, (180, 30, 30), True), ("vacant", "空き", WHITE, (30, 120, 60), True),
        ("toilet_acc", "多目的トイレ", WHITE, (30, 80, 150), False), ("toilet_wc", "トイレ", WHITE, (30, 80, 150), False),
        ("self_water", "お水・おしぼりはセルフサービスです", (30, 30, 30), CREAM, False), ("newspaper", "新聞・雑誌はご自由にどうぞ", (30, 30, 30), CREAM, False),
        ("kitchen", "厨房", WHITE, (60, 60, 64), False), ("staff_room", "休憩室", WHITE, (60, 60, 64), False),
        ("upstairs", "事務所（2階）関係者以外立入禁止", WHITE, (60, 60, 64), False), ("back_door", "裏口　施錠確認", WHITE, (150, 30, 30), False),
        ("garbage", "燃えるゴミ／プラ／缶・びん", WHITE, (40, 90, 50), False), ("ice", "氷・飲み残しはこちら", WHITE, (40, 70, 120), False),
        ("office_sign", "よたか珈琲店 事務所", (30, 30, 30), (230, 230, 226), False), ("wet_floor", "清掃中　足元注意", (20, 20, 20), (250, 210, 30), False),
        ("gas_check", "火の元確認", WHITE, (180, 60, 30), False), ("cashless", "各種キャッシュレス決済 ご利用いただけます", (30, 30, 30), WHITE, False),
        ("wifi", "Wi-Fi・電源 ご自由にどうぞ", (30, 30, 30), WHITE, False), ("hours_short", "営業時間 7:00〜21:00（L.O. 20:30）", WHITE, CHARCOAL, False),
    ]
    for k, (name, txt, fg, bg, lit) in enumerate(small):
        cx, cy = (k % 4) * 512, 1152 + (k // 4) * 128
        d.rectangle((cx, cy, cx + 512, cy + 128), fill=bg); d.rectangle((cx + 4, cy + 4, cx + 508, cy + 124), outline=fg, width=3)
        text_center(d, (cx + 18, cy + 14, cx + 494, cy + 114), txt, SANS_B, fg, 80)
        if lit:
            de.rectangle((cx, cy, cx + 512, cy + 128), fill=bg)
            text_center(de, (cx + 18, cy + 14, cx + 494, cy + 114), txt, SANS_B, fg, 80)
        cell("signs", name, (cx, cy, 512, 128), (W, H))
    save("Signs", im, emission=em)


def vinyl_atlas():
    """Cafe_Vinyl (1024², RGBA): white vinyl letters on the glass, cutout. One 1024 x 256 cell per row."""
    W = H = 1024
    im = Image.new("RGBA", (W, H), (255, 255, 255, 0)); d = ImageDraw.Draw(im)
    rows = [("glass_name", None), ("door_hours", ["営業時間　7:00〜21:00", "（L.O. 20:30）　モーニング 7:00〜11:00"]),
            ("door_rules", ["店内全席禁煙", "Wi-Fi・電源 ご自由にどうぞ"]), ("door_auto", ["自動ドア", "AUTOMATIC DOOR"])]
    for i, (name, lines) in enumerate(rows):
        y0 = i * 256
        if lines is None:
            nightjar(d, 128, y0 + 128, 100, (250, 250, 250, 255), (250, 250, 250, 255))
            text_center(d, (260, y0 + 30, 1000, y0 + 160), "よたか珈琲店", SERIF_B, (250, 250, 250, 255), 140)
            text_center(d, (260, y0 + 165, 1000, y0 + 235), "COFFEE & KISSA  since 1979", SANS_R, (250, 250, 250, 255), 50)
        else:
            text_center(d, (30, y0 + 20, 994, y0 + 128), lines[0], SANS_B, (250, 250, 250, 255), 90)
            text_center(d, (30, y0 + 135, 994, y0 + 236), lines[1], SANS_R, (250, 250, 250, 255), 60)
        cell("vinyl", name, (0, y0, 1024, 256), (W, H))
    d2 = os.path.join(TEX, "Cafe_Vinyl"); os.makedirs(d2, exist_ok=True)
    im.save(os.path.join(d2, "Cafe_Vinyl_Color.png"), optimize=False)
    log("Cafe_Vinyl 1024x1024 RGBA (cutout)")


MENU_COFFEE = [("ブレンドコーヒー（S/M/L）", "380 / 430 / 480"), ("サイフォン珈琲　〜マスターの一杯〜", "580"), ("ネルドリップ　深煎り", "620"),
               ("アイスコーヒー（S/M/L）", "400 / 450 / 500"), ("カフェ・ラテ（ホット/アイス）", "450"), ("カフェ・モカ", "500"),
               ("ウインナーコーヒー", "550"), ("カフェ・オ・レ", "450")]
MENU_OTHER = [("紅茶（レモン/ミルク）", "420"), ("ロイヤルミルクティー", "520"), ("ミックスジュース", "550"), ("コーヒーフロート", "620"),
              ("クリームソーダ（メロン/いちご/ブルー）", "650"), ("レモンスカッシュ", "500")]
MENU_FOOD = [("ナポリタン（サラダ付き）", "980"), ("ピザトースト", "680"), ("ミックスサンド", "650"), ("たまごサンド", "620"),
             ("厚切りバタートースト", "380"), ("小倉トースト", "450")]
MENU_SWEET = [("自家製プリン（固め）", "450"), ("プリン・ア・ラ・モード", "850"), ("ベイクドチーズケーキ", "480"), ("ホットケーキ（2枚）", "600"),
              ("チョコレートパフェ", "780")]
MENU_MORNING = [("Aセット　トースト・ゆで卵", "ドリンク代のみ"), ("Bセット　＋サラダ", "＋150"), ("Cセット　たまごサンド・サラダ", "＋250")]


def menu_board(d, x0, y0, w, h, title, items, extra=None, dark=True):
    bg, fg, acc = ((34, 32, 30), (240, 234, 220), (226, 160, 60)) if dark else ((240, 232, 214), (40, 30, 22), (150, 70, 30))
    d.rectangle((x0, y0, x0 + w, y0 + h), fill=bg)
    d.rectangle((x0 + 10, y0 + 10, x0 + w - 10, y0 + h - 10), outline=acc, width=4)
    text_center(d, (x0 + 30, y0 + 20, x0 + w - 30, y0 + 100), title, SERIF_B, acc, 70)
    size = min(40, int((h - 150) / (len(items) + (len(extra) + 1 if extra else 0)) / 1.45))
    y = y0 + 120
    f = font(SANS_R, size)
    for name, price in items:
        d.text((x0 + 50, y), name, font=f, fill=fg)
        d.text((x0 + w - 50, y), price + ("円" if price[-1].isdigit() else ""), font=f, fill=fg, anchor="ra")
        y += size * 1.45
    if extra:
        y += size * 0.5
        for ln in extra:
            d.text((x0 + 50, y), ln, font=font(SANS_R, int(size * 0.8)), fill=acc); y += size * 1.2


def menu_atlas():
    """Cafe_Menu (2048²): 4 lit boards 1024 x 512 (above the bar), the photo-menu stand pages, sample price cards, booklet."""
    W = H = 2048
    im = Image.new("RGB", (W, H), (20, 20, 20)); d = ImageDraw.Draw(im)
    menu_board(d, 0, 0, 1024, 512, "珈琲", MENU_COFFEE, ["表示価格は税込です（店内10%・お持ち帰り8%）"])
    menu_board(d, 1024, 0, 1024, 512, "紅茶・その他", MENU_OTHER, ["期間限定　夏のクリームソーダ"])
    menu_board(d, 0, 512, 1024, 512, "軽食", MENU_FOOD + [("ケーキセット（ケーキ＋ドリンク）", "＋350")])
    menu_board(d, 1024, 512, 1024, 512, "モーニング 7:00〜11:00", MENU_MORNING, ["甘味：プリン 450円・チーズケーキ 480円・パフェ 780円",
                                                                         "テイクアウトは税率が異なります（8%）"])
    for k, nm in enumerate(("board_coffee", "board_other", "board_food", "board_morning")):
        cell("menu", nm, ((k % 2) * 1024, (k // 2) * 512, 1024, 512), (W, H))
    # photo menu (the stand on the counter and the booklet): 2 pages 512 x 768 with "photos" (colour blocks of our own)
    for p, (title, items) in enumerate((("甘味", MENU_SWEET), ("喫茶の定番", MENU_OTHER[3:5] + MENU_FOOD[:2]))):
        x0, y0 = p * 512, 1024
        d.rectangle((x0, y0, x0 + 512, y0 + 768), fill=(246, 240, 226))
        text_center(d, (x0 + 20, y0 + 10, x0 + 492, y0 + 80), title, SERIF_B, (90, 40, 20), 56)
        for i, (nm, pr) in enumerate(items[:4]):
            yy = y0 + 95 + i * 165
            col = [(200, 160, 80), (90, 170, 90), (190, 60, 50), (220, 190, 120)][i % 4]
            d.rounded_rectangle((x0 + 20, yy, x0 + 200, yy + 150), 12, fill=col)
            d.ellipse((x0 + 60, yy + 30, x0 + 160, yy + 120), fill=(250, 246, 236))
            d.text((x0 + 215, yy + 30), nm, font=font(SANS_B, 26), fill=(40, 30, 22))
            d.text((x0 + 490, yy + 100), pr + "円", font=font(SANS_B, 34), fill=(150, 40, 20), anchor="ra")
        cell("menu", "photo_%d" % (p + 1), (x0, y0, 512, 768), (W, H))
    # booklet cover
    d.rectangle((1024, 1024, 1536, 1792), fill=(28, 56, 40)); d.rectangle((1044, 1044, 1516, 1772), outline=(200, 170, 90), width=6)
    nightjar(d, 1280, 1300, 140, (200, 170, 90), (200, 170, 90), bg=(28, 56, 40))
    text_center(d, (1060, 1480, 1500, 1580), "よたか珈琲店", SERIF_B, (220, 200, 140), 70)
    text_center(d, (1060, 1590, 1500, 1660), "MENU", SERIF_B, (220, 200, 140), 50)
    cell("menu", "booklet", (1024, 1024, 512, 768), (W, H))
    # sample price cards 256 x 128 (white cards, red price)
    cards = [("ナポリタン", "980円"), ("プリン・ア・ラ・モード", "850円"), ("クリームソーダ", "650円"), ("ピザトースト", "680円"),
             ("モーニングBセット", "+150円"), ("ホットケーキ", "600円")]
    for k, (nm, pr) in enumerate(cards):
        x0, y0 = 1536 + (k % 2) * 256, 1024 + (k // 2) * 128
        d.rectangle((x0, y0, x0 + 256, y0 + 128), fill=(252, 252, 248)); d.rectangle((x0 + 3, y0 + 3, x0 + 253, y0 + 125), outline=(180, 40, 30), width=3)
        text_center(d, (x0 + 10, y0 + 8, x0 + 246, y0 + 64), nm, SANS_B, (30, 30, 30), 40)
        text_center(d, (x0 + 10, y0 + 66, x0 + 246, y0 + 120), pr, SANS_B, (190, 30, 20), 46)
        cell("menu", "card_%d" % (k + 1), (x0, y0, 256, 128), (W, H))
    em = im.copy()
    ImageDraw.Draw(em).rectangle((0, 1024, 2048, 2048), fill=(0, 0, 0))            # only the boards glow
    save("Menu", im, emission=em)


PAPER = (248, 246, 238)
INK = (30, 30, 36)


def paper_atlas():
    """Cafe_Paper (2048²): staff readables and posters. Every text is our own placeholder wording (story not confirmed)."""
    W = H = 2048
    im = Image.new("RGB", (W, H), (200, 190, 170)); d = ImageDraw.Draw(im)
    # shift board (1024 x 768): シフト表 8月 (one week shown), invented names, the player's row marked
    x0, y0 = 0, 0
    d.rectangle((x0, y0, x0 + 1024, y0 + 768), fill=PAPER)
    text_center(d, (x0 + 20, y0 + 10, x0 + 1004, y0 + 80), "シフト表　8月（第3週）", SANS_B, INK, 54)
    days = ["10(月)", "11(火)", "12(水)", "13(木)", "14(金)", "15(土)", "16(日)"]
    names = ["佐伯（店長）", "宮下", "東", "小野寺", "堀", "　　　　（新人）"]
    shifts = [["早", "早", "休", "早", "早", "中", "休"], ["中", "休", "中", "中", "遅", "早", "早"], ["遅", "遅", "遅", "休", "休", "遅", "遅"],
              ["休", "中", "早", "遅", "中", "休", "中"], ["早", "早", "中", "早", "休", "早", "遅"], ["遅", "遅", "休", "遅", "遅", "休", "遅"]]
    cw, rh = 100, 82; tx0 = x0 + 290; ty0 = y0 + 110
    fh = font(SANS_B, 26); fb = font(SANS_R, 34)
    for j, dd in enumerate(days):
        d.text((tx0 + j * cw + cw / 2, ty0 + 20), dd, font=fh, fill=INK, anchor="mm")
    for i, nm in enumerate(names):
        yy = ty0 + 45 + i * rh
        if i == len(names) - 1:
            d.rectangle((x0 + 20, yy, tx0 + 7 * cw, yy + rh), fill=(255, 238, 150))
        d.text((x0 + 40, yy + rh / 2), nm, font=fb, fill=INK, anchor="lm")
        for j, s in enumerate(shifts[i]):
            d.text((tx0 + j * cw + cw / 2, yy + rh / 2), s, font=fb, fill=(170, 30, 30) if s == "遅" else INK, anchor="mm")
        d.line((x0 + 20, yy, tx0 + 7 * cw, yy), fill=(120, 120, 120), width=2)
    for j in range(8):
        d.line((tx0 + j * cw, ty0 + 45, tx0 + j * cw, ty0 + 45 + rh * len(names)), fill=(120, 120, 120), width=2)
    text_lines(d, x0 + 40, y0 + 650, ["早 6:30-15:00　中 10:00-19:00　遅 14:00-21:45　休", "お盆（13〜16日）は 10:00〜19:00 短縮営業　※変更は店長まで"],
               SANS_R, 28, INK, 1.4)
    cell("paper", "shift_board", (0, 0, 1024, 768), (W, H))
    # notice board (1024 x 768): cork with pinned notes
    x0, y0 = 1024, 0
    d.rectangle((x0, y0, x0 + 1024, y0 + 768), fill=(170, 125, 80))
    rng = np.random.default_rng(118)
    for _ in range(1400):
        px, py = int(rng.integers(x0, x0 + 1024)), int(rng.integers(y0, y0 + 768))
        d.point((px, py), fill=(140, 100, 60))
    notes = [((x0 + 30, y0 + 30, x0 + 500, y0 + 360), "今月の売上目標", ["目標　620万円", "前月比 +4%", "夏のクリームソーダ 1日30杯！"]),
             ((x0 + 530, y0 + 30, x0 + 994, y0 + 360), "衛生チェック", ["・手洗い 1時間ごと", "・冷蔵庫温度は朝夕に記録", "・体調不良は出勤前に連絡"]),
             ((x0 + 30, y0 + 390, x0 + 500, y0 + 740), "忘れ物リスト", ["8/9　黒い傘（長）", "8/11　ハンカチ（青）", "8/12　文庫本", "→ 休憩室の箱に保管"]),
             ((x0 + 530, y0 + 390, x0 + 994, y0 + 740), "ゴミ収集日", ["燃えるゴミ　月・木", "資源　水", "びん・缶　金", "段ボールは裏に束ねる"])]
    for (bx0, by0, bx1, by1), title, lines in notes:
        d.rectangle((bx0, by0, bx1, by1), fill=PAPER)
        d.ellipse(((bx0 + bx1) / 2 - 10, by0 + 6, (bx0 + bx1) / 2 + 10, by0 + 26), fill=(200, 40, 40))
        text_center(d, (bx0 + 10, by0 + 30, bx1 - 10, by0 + 90), title, SANS_B, INK, 44)
        text_lines(d, bx0 + 24, by0 + 110, lines, SANS_R, 32, INK, 1.5)
    cell("paper", "notice_board", (1024, 0, 1024, 768), (W, H))
    # closing checklist (512 x 768, A4 portrait), RESEARCH_CAFE §7.3 steps in our own wording
    x0, y0 = 0, 768
    d.rectangle((x0, y0, x0 + 512, y0 + 768), fill=PAPER)
    text_center(d, (x0 + 10, y0 + 10, x0 + 502, y0 + 70), "閉店作業チェックリスト", SANS_B, INK, 40)
    steps = ["A看板を店内へ・札を「準備中」に", "ショーケースを冷蔵庫へ", "エスプレッソ逆洗・ポルタ浸け置き", "グラインダー清掃",
             "サイフォンのろ布を水に浸け冷蔵", "食洗機の排水・フィルター清掃", "テーブル拭き・椅子上げ・床清掃", "トイレ確認・紙補充",
             "ゴミ分別して裏へ", "レジ締め・日報・金庫へ", "ガス元栓・冷蔵庫・裏口施錠", "消灯・警備セット・シャッター"]
    f = font(SANS_R, 23)
    for i, s in enumerate(steps):
        yy = y0 + 92 + i * 54
        d.rectangle((x0 + 22, yy + 4, x0 + 48, yy + 30), outline=INK, width=3)
        d.text((x0 + 60, yy + 4), "%d. %s" % (i + 1, s), font=f, fill=INK)
    cell("paper", "closing_list", (0, 768, 512, 768), (W, H))
    # hand-wash poster (512 x 768): 6 steps as simple pictograms of our own
    x0, y0 = 512, 768
    d.rectangle((x0, y0, x0 + 512, y0 + 768), fill=(232, 244, 252))
    text_center(d, (x0 + 10, y0 + 10, x0 + 502, y0 + 80), "正しい手洗い", SANS_B, (20, 70, 140), 52)
    labels = ["手のひら", "手の甲", "指の間", "親指", "指先", "手首"]
    for i, lb in enumerate(labels):
        cx, cy = x0 + 128 + (i % 2) * 256, y0 + 190 + (i // 2) * 200
        d.ellipse((cx - 60, cy - 60, cx + 60, cy + 60), fill=(255, 255, 255), outline=(20, 70, 140), width=5)
        d.rounded_rectangle((cx - 30, cy - 40, cx + 30, cy + 30), 18, fill=(250, 210, 180))
        d.text((cx, cy + 82), "%d %s" % (i + 1, lb), font=font(SANS_B, 28), fill=(20, 70, 140), anchor="mm")
    text_center(d, (x0 + 10, y0 + 700, x0 + 502, y0 + 760), "30秒以上・流水で", SANS_R, (20, 70, 140), 36)
    cell("paper", "handwash_poster", (512, 768, 512, 768), (W, H))
    # お盆 notice (512 x 768), taped on the door glass
    x0, y0 = 1024, 768
    d.rectangle((x0, y0, x0 + 512, y0 + 768), fill=PAPER)
    text_center(d, (x0 + 20, y0 + 40, x0 + 492, y0 + 140), "お盆期間中の", SANS_B, INK, 60)
    text_center(d, (x0 + 20, y0 + 140, x0 + 492, y0 + 240), "営業時間のお知らせ", SANS_B, INK, 60)
    text_lines(d, x0 + 40, y0 + 300, ["8月13日〜16日は", "10:00〜19:00 の", "短縮営業となります。", "", "ご不便をおかけしますが", "よろしくお願いいたします。",
                                      "", "よたか珈琲店"], SANS_R, 34, INK, 1.4)
    cell("paper", "obon_notice", (1024, 768, 512, 768), (W, H))
    # fridge temperature log (512 x 768)
    x0, y0 = 1536, 768
    d.rectangle((x0, y0, x0 + 512, y0 + 768), fill=PAPER)
    text_center(d, (x0 + 10, y0 + 10, x0 + 502, y0 + 70), "冷蔵庫温度記録表　8月", SANS_B, INK, 36)
    f = font(SANS_R, 24)
    for i in range(16):
        yy = y0 + 90 + i * 40
        d.line((x0 + 20, yy, x0 + 492, yy), fill=(130, 130, 130), width=1)
        if i < 12:
            d.text((x0 + 30, yy + 6), "%d日" % (i + 1), font=f, fill=INK)
            d.text((x0 + 160, yy + 6), "朝 %.0f℃" % (3 + (i * 7) % 4), font=f, fill=(20, 40, 140))
            d.text((x0 + 320, yy + 6), "夕 %.0f℃" % (4 + (i * 5) % 3), font=f, fill=(20, 40, 140))
    cell("paper", "fridge_log", (1536, 768, 512, 768), (W, H))
    # framed prints (our own generic images): 3 x 512 x 512 from y 1536
    for k in range(3):
        x0, y0 = k * 512, 1536
        r2 = np.random.default_rng(130 + k)
        sky = [(214, 196, 160), (150, 170, 160), (190, 150, 120)][k]
        d.rectangle((x0, y0, x0 + 512, y0 + 512), fill=sky)
        for j in range(5):
            hh = int(r2.uniform(120, 320)); col = tuple(int(c * r2.uniform(0.5, 0.8)) for c in sky)
            d.polygon([(x0 + int(r2.uniform(-100, 400)), y0 + 512), (x0 + int(r2.uniform(100, 400)), y0 + 512 - hh), (x0 + int(r2.uniform(250, 600)), y0 + 512)], fill=col)
        d.ellipse((x0 + 330, y0 + 70, x0 + 420, y0 + 160), fill=(245, 232, 200))
        cell("paper", "print_%d" % (k + 1), (x0, y0, 512, 512), (W, H))
    # clock face (256), newspaper (256 x 512), order slip (256 x 256) in the last column
    x0, y0 = 1536, 1536
    d.rectangle((x0, y0, x0 + 256, y0 + 256), fill=(240, 236, 226))
    d.ellipse((x0 + 8, y0 + 8, x0 + 248, y0 + 248), outline=(30, 30, 30), width=8)
    for i in range(12):
        a = i / 12 * 2 * math.pi
        d.line((x0 + 128 + 100 * math.sin(a), y0 + 128 - 100 * math.cos(a), x0 + 128 + 112 * math.sin(a), y0 + 128 - 112 * math.cos(a)), fill=(30, 30, 30), width=6)
    d.line((x0 + 128, y0 + 128, x0 + 128 + 55, y0 + 128 + 30), fill=(30, 30, 30), width=8)
    d.line((x0 + 128, y0 + 128, x0 + 128 - 20, y0 + 128 - 90), fill=(30, 30, 30), width=5)
    cell("paper", "clock", (x0, y0, 256, 256), (W, H))
    x0, y0 = 1792, 1536
    d.rectangle((x0, y0, x0 + 256, y0 + 512), fill=(226, 222, 210))
    text_center(d, (x0 + 10, y0 + 10, x0 + 246, y0 + 60), "埼玉地域新報", SERIF_B, INK, 34)
    for c in range(4):
        for r in range(22):
            yy = y0 + 80 + r * 19
            d.line((x0 + 16 + c * 60, yy, x0 + 16 + c * 60 + 50 - (r * 7 % 13), yy), fill=(90, 90, 90), width=5)
    text_center(d, (x0 + 10, y0 + 470, x0 + 246, y0 + 506), "（見本・架空の紙面）", SANS_R, INK, 18)
    cell("paper", "newspaper", (x0, y0, 256, 512), (W, H))
    x0, y0 = 1536, 1792
    d.rectangle((x0, y0, x0 + 256, y0 + 256), fill=(250, 250, 246))
    text_lines(d, x0 + 16, y0 + 14, ["伝票　5番", "2名様", "ブレンド（H）×1", "アイスラテ ×1", "ピザトースト ×1", "20:12"], SANS_R, 24, (40, 40, 140), 1.45)
    cell("paper", "order_slip", (x0, y0, 256, 256), (W, H))
    save("Paper", im)


def main():
    tile_grey(); anti_slip(); checker(); woods(); brick_tile(); stones(); fabrics(); stained_glass(); misc_surfaces()
    signs_atlas(); vinyl_atlas(); menu_atlas(); paper_atlas()
    p = os.path.join(TEX, "Cafe_Signs", "Cafe_Atlas_index.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(INDEX, f, indent=1, sort_keys=True, ensure_ascii=False)
        f.write("\n")
    log("index", os.path.relpath(p, REPO), sum(len(v) for v in INDEX.values()), "cells")


if __name__ == "__main__":
    main()
