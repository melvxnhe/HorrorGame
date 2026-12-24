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
import datetime
import json
import math
import os
import re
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
HAND = os.path.join(REPO, "Tools", "world", "textures", "fonts", "KleeOne-Regular.ttf")   # Klee One, SIL OFL 1.1 (review C1)
JP = 0
INDEX = {}          # atlas name -> cell -> [u0, v0, u1, v1]
YEAR = 2025         # the game's calendar: day 0 = Friday 15 August 2025 (IwCalendar.cs, TX-9). Every weekday below is computed from it
CALENDAR_CS = os.path.join(REPO, "Assets", "Iwatsuki", "Scripts", "Transit", "IwCalendar.cs")


def log(*a):
    print("[cafe-tex]", *a)
    sys.stdout.flush()


# ----------------------------------------------------------------------------------------------- helpers
def aug(day):
    """'15(金)' parts for a day of August YEAR: the weekday character (FR-90: never typed by hand)."""
    return "月火水木金土日"[datetime.date(YEAR, 8, day).weekday()]


def check_year():
    """The papers and the phone must show the same weekdays: YEAR == IwCalendar.StartYear."""
    with open(CALENDAR_CS, encoding="utf-8") as f:
        m = re.search(r"StartYear\s*=\s*(\d{4})", f.read())
    if not m or int(m.group(1)) != YEAR:
        raise SystemExit("cafe.py draws August %d, IwCalendar.StartYear is %s: change YEAR and read the papers again" % (YEAR, m and m.group(1)))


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


def text_center(draw, box, text, path, fill, start=400, vertical=False, spacing=1.05, anchor_y=0.5, stroke=0):
    x0, y0, x1, y1 = box
    f = fit_font(draw, text, path, x1 - x0, y1 - y0, start, vertical, spacing)
    if vertical:
        n = len(text); s = f.size * spacing
        top = y0 + (y1 - y0 - s * n) * anchor_y
        for i, ch in enumerate(text):
            if ch == " ":
                continue
            if ch == "ー":                                                    # the long-vowel bar stands upright in vertical writing (14-11)
                t = Image.new("L", (int(f.size * 1.3),) * 2, 0)
                ImageDraw.Draw(t).text((t.width / 2, t.height / 2), ch, font=f, fill=255, anchor="mm")
                draw.bitmap((int((x0 + x1) / 2 - t.width / 2), int(top + s * (i + 0.5) - t.height / 2)), t.rotate(-90, resample=Image.BICUBIC), fill=fill)
                continue
            draw.text(((x0 + x1) / 2, top + s * (i + 0.5)), ch, font=f, fill=fill, anchor="mm", stroke_width=stroke, stroke_fill=fill)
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
# Review C1-B F1: the first mark (ring + two thin wing strokes meeting near the centre + a small crescent at 1 o'clock) read as a
# clock face (時計店). This one is a FILLED nightjar silhouette (flat head, short body, long narrow crooked wings, long fanned tail)
# flying left, its mass below-left of the centre, the upper wingtip breaking out of the ring at about 2 o'clock, a large crescent
# moon behind it, and nothing at 12, 3, 6 or 9. Our own drawing; it resembles no café brand (no siren, letter, figure or star).
NIGHTJAR = [(-0.76, 0.27), (-0.70, 0.20), (-0.58, 0.16), (-0.46, 0.17), (-0.32, 0.13), (-0.12, -0.08), (0.14, -0.31), (0.44, -0.50),
            (0.74, -0.63), (1.05, -0.74), (0.78, -0.49), (0.55, -0.31), (0.36, -0.12), (0.22, 0.05), (0.38, 0.12), (0.62, 0.17),
            (0.80, 0.20), (0.74, 0.28), (0.82, 0.36), (0.72, 0.42), (0.74, 0.50), (0.50, 0.40), (0.24, 0.36), (0.22, 0.46),
            (0.34, 0.66), (0.40, 0.86), (0.18, 0.70), (-0.04, 0.52), (-0.20, 0.38), (-0.40, 0.34), (-0.62, 0.32)]


def nightjar(draw, cx, cy, r, fg, bg, moon=None, ring=True, ring_w=None):
    """The chain's mark (own design): ring, large crescent behind, filled nightjar across it. `bg` knocks the bird out of the
    moon and the ring (pass a transparent colour on RGBA cut-vinyl). moon: crescent colour (default fg)."""
    P = lambda x, y: (cx + x * r, cy + y * r)
    if ring:
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=fg, width=ring_w or max(2, int(r * 0.075)))
    mx, my, mr = -0.10, -0.20, 0.60
    draw.ellipse((*P(mx - mr, my - mr), *P(mx + mr, my + mr)), fill=moon or fg)
    bx, by, br = 0.17, -0.37, 0.56
    draw.ellipse((*P(bx - br, by - br), *P(bx + br, by + br)), fill=bg)
    pts = [P(x, y) for x, y in NIGHTJAR]
    draw.line(pts + [pts[0]], fill=bg, width=max(2, int(r * 0.09)), joint="curve")
    draw.polygon(pts, fill=fg)


# ----------------------------------------------------------------------------------------------- surfaces
def lean(img, n, k, gap, deg, rng):
    """Every tile of a k x k field lies a little out of true: lamps jump from tile to tile in it, which is what tells a tiled face from a printed one."""
    a = np.asarray(img).astype(np.int16).copy(); px = n / k
    for i in range(k):
        for j in range(k):
            r = a[int(i * px) + gap:int((i + 1) * px) - gap, int(j * px) + gap:int((j + 1) * px) - gap]
            r[..., 0] += int(round(127 * math.sin(math.radians(rng.uniform(-deg, deg))))); r[..., 1] += int(round(127 * math.sin(math.radians(rng.uniform(-deg, deg)))))
    return Image.fromarray(a.clip(0, 255).astype(np.uint8), "RGB")


def work_steel():
    """Stainless of a kitchen that works (graphics loop r2, FR-352), 1024 px = 1 m: the brushing, dull wiped arcs, scratches from pans and knives, dried
    drops. Tiles in both directions."""
    n = 1024; r = np.random.default_rng(131)
    brush = tnoise(n, 3, 512, r) * 0.6 + tnoise(n, 11, 256, r) * 0.4
    v = 0.80 + 0.09 * (brush - 0.5) + 0.16 * (fbm(n, 3, r, 4) - 0.5) + 0.05 * np.sin(np.arange(n) / n * 2 * math.pi)[None, :]
    s = Image.new("L", (n, n), 128); d = ImageDraw.Draw(s)

    def stroke(pts, val, w):
        for ox in (-n, 0, n):
            for oy in (-n, 0, n):
                if any(-20 < x + ox < n + 20 and -20 < y + oy < n + 20 for x, y in pts):
                    d.line([(x + ox, y + oy) for x, y in pts], fill=val, width=w)
    for k in range(70):                                                                    # wiping: broad faint arcs
        cx, cy, rad, a = r.uniform(0, n), r.uniform(0, n), r.uniform(60, 220), r.uniform(0, 6.3)
        stroke([(cx + rad * math.cos(a + t * 0.12), cy + rad * math.sin(a + t * 0.12)) for t in range(int(r.integers(6, 16)))], int(128 + r.choice([-9, 9])), int(r.integers(3, 9)))
    s = s.filter(ImageFilter.GaussianBlur(1.6)); d = ImageDraw.Draw(s)
    for k in range(520):                                                                   # scratches: short, nearly straight, often a few side by side
        x, y, a, ln = r.uniform(0, n), r.uniform(0, n), r.normal(0, 0.35) if r.random() < 0.7 else r.uniform(0, 3.14), min(r.exponential(34) + 6, 190)
        b, val = r.normal(0, 0.0012), int(128 + (r.uniform(10, 42) if r.random() < 0.7 else -r.uniform(12, 40)))
        for q in range(1 if r.random() < 0.75 else 3):
            stroke([(x + q * 5 + math.cos(a + b * t * ln / 5) * ln * t / 5, y + q * 6 + math.sin(a + b * t * ln / 5) * ln * t / 5) for t in range(6)], val, 1)
    for k in range(46):                                                                    # dried drops
        x, y, q = r.uniform(12, n - 12), r.uniform(12, n - 12), r.uniform(3, 9)
        d.ellipse((x - q, y - q, x + q, y + q), outline=int(128 + r.uniform(8, 24)), width=1)
    m = (np.asarray(s).astype(np.float64) - 128) / 255
    save("WorkSteel", to_img(np.repeat(np.clip(v + m * 0.8, 0, 1)[..., None], 3, 2)), normal_from_height(brush * 0.8 - np.minimum(np.abs(m), 0.25) * 2.2, 0.55).resize((512, 512), Image.LANCZOS))


def white_tile():
    """White 100 mm wall tiles of a kitchen from 1979 (FR-352), 512 px = 0.5 m (5 x 5): crazed glaze, joints that no brush gets white again, each tile a
    little out of true."""
    n = 512; r = np.random.default_rng(132); k = 5; px = n / k
    img = 0.93 + 0.03 * (fbm(n, 5, r) - 0.5); h = np.ones((n, n))
    yy, xx = np.mgrid[0:n, 0:n]; ex = np.minimum((xx + 0.5) % px, px - (xx + 0.5) % px); ey = np.minimum((yy + 0.5) % px, px - (yy + 0.5) % px); e = np.minimum(ex, ey)
    for i in range(k):
        for j in range(k):
            img[int(i * px):int((i + 1) * px), int(j * px):int((j + 1) * px)] += r.uniform(-0.035, 0.025)
    dirt = fbm(n, 4, r)
    img = np.where(e < 1.9, 0.46 + 0.26 * dirt, img); h = np.clip((e - 1.6) / 4.0, 0, 1) ** 0.6
    img = img - 0.05 * np.clip(1 - (e - 1.9) / 7, 0, 1) * dirt * (e >= 1.9)
    col = np.stack([img, img * 0.99, img * (0.965 - 0.05 * (e < 1.9))], -1)
    save("WhiteTile", to_img(col), lean(normal_from_height(h, 2.2), n, k, 5, 1.6, r))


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
    save("TileGrey", to_img(col), lean(normal_from_height(h, 2.0), n, 4, 8, 0.9, np.random.default_rng(102)))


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


def warped(f, wx, wy, amp):
    """f read at places pushed about by two other noises (tileable)."""
    n = f.shape[0]
    yy, xx = np.mgrid[0:n, 0:n]
    return f[(yy + ((wy - 0.5) * amp)).astype(int) % n, (xx + ((wx - 0.5) * amp)).astype(int) % n]


def vein_lines(f, level, width):
    """0..1 along the iso-line f = level, `width` pixels wide (an array: thick and thin places) whatever the slope of f is there."""
    g = np.hypot(*np.gradient(f)) + 1e-6
    return np.clip(1.25 - np.abs(f - level) / g / width, 0, 1)


def stones():
    """Stone tops, 1024 px = 2 m (graphics loop r1, IN-10: the old green stone read as contour lines of a map): clouds of three near tones and
    a few soft-edged veins 1-4 cm wide that come and go. Green = the kissaten counter, white = its tables, black = the chain bar's ledge."""
    n = 1024
    specs = (("StoneBlack", 110, ((0.045, 0.045, 0.05), (0.075, 0.075, 0.08), (0.12, 0.12, 0.125)), (0.30, 0.29, 0.27), 0.30, 7),
             ("StoneGreen", 111, ((0.045, 0.14, 0.105), (0.085, 0.225, 0.165), (0.16, 0.33, 0.245)), (0.47, 0.56, 0.45), 0.62, 9),
             ("Marble", 112, ((0.74, 0.73, 0.70), (0.84, 0.83, 0.80), (0.90, 0.89, 0.86)), (0.50, 0.49, 0.48), 0.60, 6))
    for name, seed, (c0, c1, c2), vein, strength, width in specs:
        r = np.random.default_rng(seed + 200)
        w1, w2 = fbm(n, 3, r, 3), fbm(n, 3, r, 3)
        cloud = warped(fbm(n, 4, r, 5), w1, w2, 260)
        cloud = np.clip((cloud - 0.5) * 2.4 + 0.5, 0, 1)
        fine = fbm(n, 60, r, 3)
        t = cloud[..., None]
        col = np.where(t < 0.5, np.array(c0) * (1 - t * 2) + np.array(c1) * t * 2, np.array(c1) * (2 - t * 2) + np.array(c2) * (t * 2 - 1))
        slow = warped(fbm(n, 2, r, 4), w2, w1, 200)
        wide = width * (0.35 + 2.6 * np.clip(fbm(n, 3, r, 3) - 0.3, 0, 1))
        there = np.clip((fbm(n, 2, r, 3) - 0.42) * 6, 0, 1)
        v = vein_lines(slow, np.median(slow), wide) * there
        v = np.maximum(v, vein_lines(warped(fbm(n, 3, r, 4), w1, w2, 160), 0.5, 1.6) * 0.45 * np.clip((fbm(n, 3, r, 2) - 0.55) * 8, 0, 1))
        v = (v * strength * (0.75 + 0.5 * fine))[..., None]
        col = col * (0.93 + 0.14 * fine[..., None]) * (1 - v) + np.array(vein) * v
        save(name, to_img(col))


def metals():
    """Brushed steel for the machines (IN-3), 512 px = 0.5 m: fine horizontal brushing on broad soft bands of light and dark, so a large plain
    face has a gradient although the room gives it nothing to mirror. Neutral: colour comes from the material (also brass and black steel)."""
    n = 512; r = np.random.default_rng(130)
    brush = tnoise(n, 3, 256, r) * 0.55 + tnoise(n, 9, 128, r) * 0.45
    band = 0.5 + 0.5 * np.sin(np.arange(n) / n * 2 * math.pi + 0.35 * np.sin(np.arange(n) / n * 4 * math.pi))
    smear = fbm(n, 3, r, 4)
    v = 0.76 + 0.19 * band[None, :] + 0.07 * (brush - 0.5) + 0.10 * (smear - 0.5)
    save("Brushed", to_img(np.repeat(np.clip(v, 0, 1)[..., None], 3, 2)), normal_from_height(brush, 0.7))


def wall_paint():
    """Emulsion on plaster (IN-9), 1024 px = 2.5 m: roller texture so fine that lamps no longer rake craters out of it, faint clouds, a few old
    filled patches and hair cracks. Neutral white; the materials tint it. And the washable paint of the service rooms up to 1.1 m, 1024 px =
    2 m x 1.1 m (v = height): a darker line on top, scuffs of boxes and shoes between 0.15 and 0.45 m, greasy hands under the line."""
    n = 1024; r = np.random.default_rng(131)
    roll = fbm(n, 180, r, 2); cloud = fbm(n, 3, r, 4); blot = fbm(n, 11, r, 3)
    v = 0.955 + 0.05 * (roll - 0.5) + 0.10 * (cloud - 0.5) + 0.04 * (blot - 0.5)
    crack = vein_lines(warped(fbm(n, 4, r, 5), roll, blot, 40), 0.5, 0.9) * np.clip((fbm(n, 2, r, 2) - 0.62) * 9, 0, 1)
    patch = np.clip((fbm(n, 5, r, 2) - 0.70) * 14, 0, 1)
    v = v * (1 - 0.16 * crack) * (1 - 0.035 * patch)
    warm = np.array([1.0, 0.99, 0.965])[None, None, :] * (1 - 0.05 * np.clip(cloud - 0.55, 0, 1)[..., None] * np.array([0.0, 0.6, 1.6]))
    h = roll * 0.8 + cloud * 6 - crack * 0.8 + patch * 0.6
    save("WallPaint", to_img(np.repeat(v[..., None], 3, 2) * warm), normal_from_height(h, 1.1))

    r = np.random.default_rng(132)
    z = (1 - (np.arange(n) + 0.5) / n)[:, None] * 1.1                       # metres above the floor
    cloud = fbm(n, 4, r, 4); fine = fbm(n, 120, r, 2)
    col = np.array([0.42, 0.50, 0.44])[None, None, :] * (0.96 + 0.12 * (cloud - 0.5) + 0.05 * (fine - 0.5))[..., None]
    col = col * (1 - 0.16 * np.exp(-z / 0.10))[..., None]                   # mop line at the skirting
    streak = tnoise(n, 5, 200, r); there = np.clip((tnoise(n, 7, 9, r) - 0.52) * 5, 0, 1)
    band = np.exp(-((z - 0.30) / 0.13) ** 2)
    scuff = np.clip((streak - 0.60) * 7, 0, 1) * there * band
    col = col * (1 - 0.55 * scuff)[..., None] + np.array([0.70, 0.70, 0.66])[None, None, :] * (0.16 * np.clip((tnoise(n, 4, 260, r) - 0.72) * 7, 0, 1) * band)[..., None]
    grease = np.clip((fbm(n, 6, r, 3) - 0.52) * 4, 0, 1) * np.exp(-((z - 0.95) / 0.10) ** 2)
    col = col * (1 - 0.10 * grease)[..., None]
    line = (z > 1.06)
    col = np.where(line[..., None], np.array([0.17, 0.22, 0.20])[None, None, :] * (0.95 + 0.1 * fine)[..., None], col)
    save("Dado", to_img(col), normal_from_height(fbm(n, 90, r, 2) * 0.8 + cloud * 2, 0.8))


def fabrics():
    """Bottle-green velvet, brown leather-look, deep red carpet. 1024 px."""
    n = 1024; r = np.random.default_rng(133)
    # the pile of velvet (IN-11, 1024 px = 0.6 m): strokes where a hand went over it, soft hollows, fibre; the shapes (channels, buttons,
    # cushions) are geometry now, the sheen is the shader's
    stroke = warped(tnoise(n, 7, 3, r) * 0.6 + tnoise(n, 13, 5, r) * 0.4, fbm(n, 3, r, 3), fbm(n, 3, r, 3), 220)
    hollow = fbm(n, 5, r, 3); fibre = tnoise(n, 380, 120, r)
    val = 1.0 + 0.42 * (stroke - 0.5) + 0.20 * (hollow - 0.5) + 0.12 * (fibre - 0.5)
    col = np.array([0.105, 0.290, 0.178])[None, None, :] * val[..., None]
    save("Velvet", to_img(col), normal_from_height(fibre * 0.5 + stroke * 14 + hollow * 10, 0.6))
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


def grille():
    """Pipe grille, 512 px = 0.5 m: 8 pipes of 15 mm and one link bar of 38 mm, the rest open (alpha)."""
    n = 512
    yy, xx = np.mgrid[0:n, 0:n].astype(float)
    v = ((yy % 64) - 32) / 7.8; u = (xx - 256) / 19.5
    pipe, bar = np.abs(v) < 1, np.abs(u) < 1
    shade = np.where(bar, 0.62 + 0.22 * np.sqrt(np.clip(1 - u * u, 0, 1)) - 0.12 * (np.abs(v) < 1.4), 0.45 + 0.45 * np.sqrt(np.clip(1 - (v + 0.25) ** 2, 0, 1)))
    a = np.where(pipe | bar, 1.0, 0.0)
    im = np.dstack([shade * 0.96, shade * 0.98, shade, a])
    save("Grille", Image.fromarray((np.clip(im, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA"))


def misc_surfaces():
    """Ribbed glass (staff door), shutter slats, coir mat, chalkboard, kitchen white panel."""
    n = 1024; rng = np.random.default_rng(117)
    yy, xx = np.mgrid[0:n, 0:n].astype(float)
    rib = 0.5 + 0.5 * np.sin(xx / n * 2 * math.pi * 64)
    save("RibbedGlass", to_img(tint(rib, (0.70, 0.74, 0.74), (0.90, 0.93, 0.93))), normal_from_height(rib * 4, 2.0))
    # roll shutter: 16 slats per tile (75 mm each, tiling 1 / 1.2). From across the street a slat is 4 pixels high and four texels of the mip that is
    # drawn, so its shadow is a fifth of it and really dark: the old one (a sine from 0.5 to 0.72) could not be seen from the pavement (FR-493)
    sl = (yy % 64) / 64                                                                              # 0 = top of a slat, under the lip of the one above
    bulge = np.clip(np.sin(np.clip((sl - 0.10) / 0.90, 0, 1) * math.pi), 0, 1) ** 0.6
    lit = 0.60 + 0.40 * bulge - 0.26 * np.clip((sl - 0.45) / 0.55, 0, 1)                             # turned to the lamps above, turned away below
    seam = np.clip(np.minimum((sl - 0.015) / 0.13, (0.995 - sl) / 0.06), 0, 1)                       # the joint and the shadow in it
    wear = 0.94 + 0.12 * fbm(n, 5, np.random.default_rng(493), 3)       # own numbers: the coir and the board below keep theirs
    col = tint(np.clip(lit, 0, 1) * wear, (0.16, 0.165, 0.17), (0.90, 0.905, 0.90)) * (0.13 + 0.87 * seam)[..., None]
    save("Shutter", to_img(col), normal_from_height(bulge * 11 * np.clip(seam + 0.2, 0, 1), 1.6))
    grille()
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
    # fascia: charcoal band, cut white letters, the mark at the left (lit from behind); amber moon
    MOON = (226, 190, 120)
    d.rectangle((0, 0, 2048, 384), fill=CHARCOAL)
    nightjar(d, 230, 192, 150, WHITE, CHARCOAL, moon=MOON)
    text_center(d, (420, 40, 2000, 344), "よたか珈琲店", SERIF_B, WHITE, 300)
    de.rectangle((0, 0, 2048, 384), fill=(0, 0, 0))
    nightjar(de, 230, 192, 150, WHITE, (0, 0, 0), moon=MOON)
    text_center(de, (420, 40, 2000, 344), "よたか珈琲店", SERIF_B, WHITE, 300)
    cell("signs", "fascia", (0, 0, 2048, 384), (W, H))
    # projecting sign (review F1): a VERTICAL 突き出し看板 0.45 x 1.35 m, name set top to bottom, the mark small at the top
    for dd, lit in ((d, False), (de, True)):
        bgc = CHARCOAL if not lit else (18, 18, 18)
        dd.rectangle((0, 384, 256, 1152), fill=bgc)
        dd.rectangle((10, 394, 246, 1142), outline=CREAM, width=6)
        nightjar(dd, 128, 384 + 104, 72, CREAM, bgc, moon=MOON)
        text_center(dd, (24, 384 + 200, 232, 384 + 752), "よたか珈琲店", SERIF_B, WHITE, 120, vertical=True, spacing=1.0)
    cell("signs", "blade", (0, 384, 256, 768), (W, H))
    # plaques (wood): 営業中 / 準備中, 256 x 128
    for i, (txt, sub) in enumerate((("営業中", "OPEN"), ("準備中", "CLOSED"))):
        x0, y0 = 256, 384 + i * 128
        d.rectangle((x0, y0, x0 + 256, y0 + 128), fill=(110, 72, 40)); d.rectangle((x0 + 6, y0 + 6, x0 + 250, y0 + 122), outline=(60, 36, 18), width=4)
        text_center(d, (x0 + 14, y0 + 10, x0 + 242, y0 + 92), txt, SERIF_B, CREAM, 80)
        text_center(d, (x0 + 14, y0 + 90, x0 + 242, y0 + 120), sub, SANS_B, CREAM, 26)
        cell("signs", "plaque_open" if i == 0 else "plaque_closed", (x0, y0, 256, 128), (W, H))
    # new small cells in the freed column x 256-512, y 640-1152 (review B6, B8, A5)
    x0 = 256
    d.rectangle((x0, 640, x0 + 256, 768), fill=(200, 25, 25))                          # 消火器 (red plate, white letters)
    text_center(d, (x0 + 12, 650, x0 + 244, 758), "消火器", SANS_B, WHITE, 90)
    cell("signs", "fire_ext", (x0, 640, 256, 128), (W, H))
    d.rectangle((x0, 768, x0 + 256, 896), fill=(250, 250, 246)); d.rectangle((x0 + 5, 773, x0 + 251, 891), outline=(30, 30, 30), width=3)
    text_center(d, (x0 + 12, 778, x0 + 244, 828), "食品衛生責任者", SANS_B, (20, 20, 20), 34)
    text_center(d, (x0 + 12, 836, x0 + 244, 884), "佐伯 恭子", SANS_R, (20, 20, 20), 34)
    cell("signs", "hygiene_mgr", (x0, 768, 256, 128), (W, H))
    d.rectangle((x0, 896, x0 + 256, 1024), fill=(40, 40, 42))                          # 3 slot labels of the return station
    for k, (t, c) in enumerate((("燃える\nゴミ", (200, 60, 40)), ("プラ", (40, 110, 170)), ("紙\nコップ", (60, 130, 60)))):
        bx = x0 + 6 + k * 83
        d.rectangle((bx, 902, bx + 78, 1018), fill=c)
        for j, ln in enumerate(t.split("\n")):
            n = len(t.split("\n"))
            text_center(d, (bx + 4, 908 + j * (104 // n), bx + 74, 908 + (j + 1) * (104 // n)), ln, SANS_B, WHITE, 40)
    cell("signs", "trash_sort", (x0, 896, 256, 128), (W, H))
    d.rectangle((x0, 1024, x0 + 256, 1152), fill=(250, 250, 248))                      # 救急箱 label
    d.rectangle((x0 + 20, 1048, x0 + 100, 1128), fill=(30, 150, 80))
    d.rectangle((x0 + 50, 1056, x0 + 70, 1120), fill=WHITE); d.rectangle((x0 + 28, 1078, x0 + 92, 1098), fill=WHITE)
    text_center(d, (x0 + 104, 1040, x0 + 250, 1136), "救急箱", SANS_B, (20, 20, 20), 50)
    cell("signs", "first_aid", (x0, 1024, 256, 128), (W, H))
    # stand sign 「喫茶 よたか」: lit cream box, brown vertical letters (384 x 768 = 1:2)
    # its light picture: a ground that stays under white with paint, window lamps and gain on top of it, and letters that give no light (C4E-3, FR-587:
    # the box was 255 / 254 / 240 from edge to edge and nobody could read the name)
    for dd, bgc, ink in ((d, CREAM, BROWN), (de, (140, 120, 84), (0, 0, 0))):
        dd.rectangle((512, 384, 896, 1152), fill=bgc)
        dd.rectangle((530, 402, 878, 1134), outline=ink, width=10)
        text_center(dd, (590, 418, 818, 618), "喫茶", SERIF_B, ink, 110, vertical=True, spacing=1.0, stroke=1)
        text_center(dd, (560, 624, 848, 1044), "よたか", SERIF_B, ink, 140, vertical=True, spacing=1.0, stroke=2)
        nightjar(dd, 704, 1087, 36, ink, bgc, ring_w=5)
    cell("signs", "stand", (512, 384, 384, 768), (W, H))
    # A-board (review C1): hand-chalked in white, yellow and pink (Klee One), with a small drawn cream-soda glass; 512 x 768
    ab = Image.new("RGB", (512, 768), (28, 34, 31)); da = ImageDraw.Draw(ab)
    rng = np.random.default_rng(140)
    for _ in range(900):                                                               # chalk dust smudges
        px, py = int(rng.integers(0, 512)), int(rng.integers(0, 768))
        da.ellipse((px - 6, py - 3, px + 6, py + 3), fill=(40, 47, 43))
    CW, CY, CP = (232, 232, 222), (240, 214, 96), (236, 150, 168)
    def chalk(xy, t, size, fill, anchor="la"):
        da.text(xy, t, font=font(HAND, size), fill=fill, anchor=anchor, stroke_width=1, stroke_fill=fill)
    chalk((256, 58), "本日のおすすめ", 56, CY, "mm")
    da.line((70, 98, 442, 96), fill=CY, width=3)
    chalk((40, 130), "夏のクリームソーダ", 40, CW)
    chalk((60, 186), "メロン・いちご・ブルー", 25, CP)
    chalk((472, 182), "650円", 34, CW, "ra")
    # the glass: tapered tumbler, green soda, a scoop of ice cream, a cherry, a straw
    gx, gy = 420, 368
    da.polygon([(gx - 38, gy - 60), (gx + 38, gy - 60), (gx + 26, gy + 70), (gx - 26, gy + 70)], outline=CW, width=3)
    da.polygon([(gx - 34, gy - 40), (gx + 34, gy - 40), (gx + 25, gy + 66), (gx - 25, gy + 66)], fill=(110, 190, 110))
    da.ellipse((gx - 40, gy - 92, gx + 40, gy - 34), fill=(240, 236, 220))
    da.ellipse((gx + 6, gy - 112, gx + 26, gy - 92), fill=(220, 50, 60)); da.line((gx + 16, gy - 110, gx + 26, gy - 128), fill=CW, width=2)
    da.line((gx - 18, gy - 70, gx - 34, gy - 118), fill=CP, width=6)
    chalk((40, 250), "サイフォン珈琲", 40, CW)
    chalk((60, 302), "〜昔ながらの一杯〜", 30, CY)
    chalk((300, 352), "580円", 34, CW, "ra")
    chalk((40, 430), "自家製プリン", 40, CW)
    chalk((60, 482), "（固め・昔ながら）", 30, CP)
    chalk((472, 482), "450円", 34, CW, "ra")
    da.line((70, 560, 442, 562), fill=CW, width=2)
    chalk((256, 610), "モーニング 7:00〜11:00", 34, CY, "mm")
    chalk((256, 660), "ドリンク代だけでトースト・ゆで卵つき", 24, CW, "mm")
    chalk((256, 716), "よたか珈琲店", 40, CW, "mm")
    im.paste(ab, (896, 384))
    cell("signs", "aboard", (896, 384, 512, 768), (W, H))
    # exit sign (review B6): the public JIS pictogram arrangement - green field, white doorway, white running figure that is green
    # where it overlaps the doorway - plus 非常口; drawn by us, lit
    def runner(dd, fx, fy, col, w=1.0):
        dd.ellipse((fx - 2, fy - 82, fx + 38, fy - 42), fill=col)
        for (a, b, wd) in (((fx + 10, fy - 40), (fx - 22, fy + 22), 28), ((fx - 22, fy + 22), (fx + 28, fy + 52), 22), ((fx + 28, fy + 52), (fx + 16, fy + 98), 22),
                           ((fx - 22, fy + 22), (fx - 64, fy + 60), 22), ((fx - 64, fy + 60), (fx - 92, fy + 48), 20), ((fx + 6, fy - 26), (fx + 58, fy - 6), 20),
                           ((fx + 6, fy - 26), (fx - 46, fy - 12), 20)):
            dd.line((a, b), fill=col, width=int(wd * w))
    G = (20, 150, 80)
    for dd in (d, de):
        dd.rectangle((1408, 384, 2048, 624), fill=G)
        dd.rectangle((1430, 402, 1530, 606), fill=WHITE)                                # doorway
        runner(dd, 1580, 500, WHITE)
        mask = Image.new("L", (W, H), 0); runner(ImageDraw.Draw(mask), 1580, 500, 255)
        door = Image.new("L", (W, H), 0); ImageDraw.Draw(door).rectangle((1430, 402, 1530, 606), fill=255)
        both = Image.fromarray((np.asarray(mask) & np.asarray(door)))
        (im if dd is d else em).paste(G, mask=both)
        text_center(dd, (1690, 400, 2040, 610), "非常口", SANS_B, WHITE, 140)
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
    # 営業許可証 (review C2.2): real certificate fields, invented values, no 見本 stamp; address district + chōme only (WORLD.md)
    d.rectangle((1728, 784, 2048, 1152), fill=(246, 244, 236)); d.rectangle((1738, 794, 2038, 1142), outline=(150, 120, 60), width=8)
    text_center(d, (1750, 806, 2026, 858), "営業許可証", SERIF_B, (20, 20, 20), 46)
    text_lines(d, 1756, 872, ["営業所所在地", "　さいたま市岩槻区本町二丁目", "営業所名称　よたか珈琲店", "営業者　株式会社よたか", "営業の種類　飲食店営業",
                              "許可番号　第 06-2284 号", "許可の期間", "　令和6年11月20日から", "　令和12年11月30日まで"], SANS_R, 17, (20, 20, 20), 1.42)
    text_center(d, (1750, 1100, 2026, 1132), "さいたま市保健所長", SERIF_B, (20, 20, 20), 22)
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
            nightjar(d, 128, y0 + 128, 100, (250, 250, 250, 255), (255, 255, 255, 0))
            text_center(d, (260, y0 + 30, 1000, y0 + 160), "よたか珈琲店", SERIF_B, (250, 250, 250, 255), 140)
            text_center(d, (260, y0 + 165, 1000, y0 + 235), "COFFEE HOUSE  since 1979", SANS_R, (250, 250, 250, 255), 50)
        else:
            text_center(d, (30, y0 + 20, 994, y0 + 128), lines[0], SANS_B, (250, 250, 250, 255), 90)
            text_center(d, (30, y0 + 135, 994, y0 + 236), lines[1], SANS_R, (250, 250, 250, 255), 60)
        cell("vinyl", name, (0, y0, 1024, 256), (W, H))
    d2 = os.path.join(TEX, "Cafe_Vinyl"); os.makedirs(d2, exist_ok=True)
    im.save(os.path.join(d2, "Cafe_Vinyl_Color.png"), optimize=False)
    log("Cafe_Vinyl 1024x1024 RGBA (cutout)")


MENU_COFFEE = [("ブレンドコーヒー（S/M/L）", "380 / 430 / 480"), ("サイフォン珈琲　〜昔ながらの一杯〜", "580"), ("ネルドリップ　深煎り", "620"),
               ("アイスコーヒー（S/M/L）", "400 / 450 / 500"), ("カフェ・ラテ（ホット/アイス）", "450"), ("カフェ・モカ", "500"),
               ("ウインナーコーヒー", "550"), ("カフェ・オ・レ", "450")]
MENU_OTHER = [("紅茶（レモン/ミルク）", "420"), ("ロイヤルミルクティー", "520"), ("ミックスジュース", "550"), ("コーヒーフロート", "620"),
              ("クリームソーダ（メロン/いちご/ブルー）", "650"), ("レモンスカッシュ", "500")]
MENU_FOOD = [("ナポリタン（サラダ付き）", "980"), ("ピザトースト", "680"), ("ミックスサンド", "650"), ("たまごサンド", "620"),
             ("厚切りバタートースト", "380"), ("小倉トースト", "450")]
MENU_SWEET = [("自家製プリン（固め）", "450"), ("プリン・ア・ラ・モード", "850"), ("ベイクドチーズケーキ", "480"), ("ホットケーキ（2枚）", "600"),
              ("チョコレートパフェ", "780")]
MENU_MORNING = [("Aセット　トースト・ゆで卵", "ドリンク代のみ"), ("Bセット　＋サラダ", "＋150"), ("Cセット　たまごサンド・サラダ", "＋250")]


SAMPLE_CARDS = [("ナポリタン", "980円"), ("プリン・ア・ラ・モード", "850円"), ("クリームソーダ", "650円"), ("ピザトースト", "680円"),
                ("モーニングBセット", "+150円"), ("ホットケーキ", "600円"), ("ミックスサンド", "650円"), ("コーヒーフロート", "620円"),
                ("チョコレートパフェ", "780円"), ("自家製プリン", "450円"), ("チーズケーキ", "480円"), ("小倉トースト", "450円"),
                ("たまごサンド", "620円"), ("ケーキセット", "+350円"), ("モーニングAセット", "ドリンク代のみ"), ("レモンスカッシュ", "500円")]


def food_icon(d, cx, cy, name, s=1.0):
    """Top-down / side food drawing (own, simple shapes) for the photo menu and the POP."""
    def E(x0, y0, x1, y1, **kw):
        d.ellipse((cx + x0 * s, cy + y0 * s, cx + x1 * s, cy + y1 * s), **kw)
    def R(x0, y0, x1, y1, **kw):
        d.rectangle((cx + x0 * s, cy + y0 * s, cx + x1 * s, cy + y1 * s), **kw)
    if "ソーダ" in name or "フロート" in name or "スカッシュ" in name:
        col = (110, 190, 110) if "ソーダ" in name else ((90, 55, 30) if "フロート" in name else (240, 220, 110))
        d.polygon([(cx - 34 * s, cy - 40 * s), (cx + 34 * s, cy - 40 * s), (cx + 24 * s, cy + 60 * s), (cx - 24 * s, cy + 60 * s)], fill=col, outline=(250, 250, 250))
        E(-36, -70, 36, -24, fill=(248, 244, 230))
        E(4, -88, 22, -70, fill=(210, 40, 50))
        d.line((cx - 16 * s, cy - 50 * s, cx - 40 * s, cy - 110 * s), fill=(230, 70, 90), width=max(2, int(5 * s)))
    elif "プリン" in name or "パフェ" in name:
        E(-62, 20, 62, 60, fill=(250, 250, 246))
        d.polygon([(cx - 30 * s, cy + 36 * s), (cx + 30 * s, cy + 36 * s), (cx + 20 * s, cy - 20 * s), (cx - 20 * s, cy - 20 * s)], fill=(245, 200, 90))
        E(-20, -30, 20, -10, fill=(120, 60, 20))
        E(32, 8, 56, 32, fill=(210, 40, 50)); E(-58, 10, -34, 34, fill=(250, 240, 220))
    elif "ナポリタン" in name:
        E(-70, -50, 70, 50, fill=(250, 250, 246))
        for k in range(6):
            r = 12 + k * 7
            d.arc((cx - r * s, cy - r * 0.7 * s, cx + r * s, cy + r * 0.7 * s), 20 * k, 20 * k + 250, fill=(210, 80, 40), width=max(2, int(5 * s)))
        E(-12, -10, 4, 6, fill=(60, 140, 60))
    elif "トースト" in name:
        E(-70, -50, 70, 50, fill=(250, 250, 246))
        d.rounded_rectangle((cx - 42 * s, cy - 36 * s, cx + 42 * s, cy + 36 * s), int(10 * s), fill=(220, 170, 90))
        R(-34, -28, 34, 28, fill=(230, 90, 50) if "ピザ" in name else (120, 60, 40))
        for (a, b) in ((-18, -12), (10, 6), (-6, 16)):
            E(a - 6, b - 6, a + 6, b + 6, fill=(250, 220, 120))
    elif "サンド" in name:
        E(-70, -50, 70, 50, fill=(250, 250, 246))
        for k in range(3):
            x = -40 + k * 30
            d.polygon([(cx + x * s, cy + 30 * s), (cx + (x + 28) * s, cy + 30 * s), (cx + (x + 14) * s, cy - 30 * s)], fill=(245, 230, 190), outline=(200, 160, 90))
            R(x + 6, 18, x + 22, 26, fill=(250, 220, 90))
    else:                                                                              # hot cake / cheesecake / generic plate
        E(-70, -50, 70, 50, fill=(250, 250, 246))
        E(-44, -30, 44, 30, fill=(205, 140, 70)); E(-36, -36, 36, 18, fill=(225, 165, 85))
        R(-8, -18, 8, -4, fill=(250, 235, 150))


def menu_board(d, x0, y0, w, h, title, items, extra=None, dark=True):
    """Read from the queue, 3 to 4 m away (C5D-7, FR-635): a narrow title, bold rows as high as the board allows, up to the lower frame."""
    bg, fg, acc = ((34, 32, 30), (240, 234, 220), (226, 160, 60)) if dark else ((240, 232, 214), (40, 30, 22), (150, 70, 30))
    d.rectangle((x0, y0, x0 + w, y0 + h), fill=bg)
    d.rectangle((x0 + 10, y0 + 10, x0 + w - 10, y0 + h - 10), outline=acc, width=4)
    text_center(d, (x0 + 30, y0 + 16, x0 + w - 30, y0 + 84), title, SERIF_B, acc, 56)
    extra = extra or []; rows, small = len(items) + 0.76 * len(extra), 0.72
    top, room = y0 + 88, h - 88 - 24
    size = min(46, int(room / (1.2 * rows)))
    pad = 36
    wide = lambda px: max(d.textlength(a + b, font=font(SANS_B, px)) for a, b in ((n, price(p)) for n, p in items))
    while wide(size) > w - 2 * pad - size:                                                # a free em between a name and its price
        size -= 1
    step = min(1.42, room / (size * rows)); y = top + max(0.0, (room - size * step * rows) / 2)      # few rows: more air between them
    f = font(SANS_B, size)
    for name, p in items:
        d.text((x0 + pad, y + size * step / 2), name, font=f, fill=fg, anchor="lm")
        d.text((x0 + w - pad, y + size * step / 2), price(p), font=f, fill=fg, anchor="rm")
        y += size * step
    for ln in extra:
        fs = fit_font(d, ln, SANS_B, w - 2 * pad, size, start=int(size * small))
        d.text((x0 + pad, y + size * step * 0.38), ln, font=fs, fill=acc, anchor="lm"); y += size * step * 0.76


def price(p):
    return p + ("円" if p[-1].isdigit() else "")


def menu_atlas():
    """Cafe_Menu (2048²): 4 lit boards 1024 x 512 (above the bar), the photo-menu stand pages, sample price cards, booklet."""
    W = H = 2048
    im = Image.new("RGB", (W, H), (20, 20, 20)); d = ImageDraw.Draw(im)
    menu_board(d, 0, 0, 1024, 512, "珈琲", MENU_COFFEE, ["表示価格は税込です（店内10%・お持ち帰り8%）"])
    menu_board(d, 1024, 0, 1024, 512, "紅茶・その他", MENU_OTHER, ["期間限定　夏のクリームソーダ"])
    menu_board(d, 0, 512, 1024, 512, "軽食", MENU_FOOD + [("ケーキセット（ケーキ＋ドリンク）", "＋350")])
    menu_board(d, 1024, 512, 1024, 512, "モーニング 7:00〜11:00", MENU_MORNING, ["デザート：プリン 450円・チーズケーキ 480円・パフェ 780円",
                                                                         "テイクアウトは税率が異なります（8%）"])
    for k, nm in enumerate(("board_coffee", "board_other", "board_food", "board_morning")):
        cell("menu", nm, ((k % 2) * 1024, (k // 2) * 512, 1024, 512), (W, H))
    # photo menu (the stand on the counter and the booklet): 2 pages 512 x 768, simple food drawings of our own (review B2)
    for p, (title, items) in enumerate((("デザート", MENU_SWEET), ("喫茶の定番", MENU_OTHER[3:5] + MENU_FOOD[:2]))):
        x0, y0 = p * 512, 1024
        d.rectangle((x0, y0, x0 + 512, y0 + 768), fill=(246, 240, 226))
        text_center(d, (x0 + 20, y0 + 10, x0 + 492, y0 + 80), title, SERIF_B, (90, 40, 20), 56)
        for i, (nm, pr) in enumerate(items[:4]):
            yy = y0 + 95 + i * 165
            d.rounded_rectangle((x0 + 20, yy, x0 + 200, yy + 150), 12, fill=(214, 200, 176))
            food_icon(d, x0 + 110, yy + 75, nm)
            fit = fit_font(d, nm, SANS_B, 280, 40, start=28)
            d.text((x0 + 215, yy + 30), nm, font=fit, fill=(40, 30, 22))
            d.text((x0 + 490, yy + 100), pr + "円", font=font(SANS_B, 34), fill=(150, 40, 20), anchor="ra")
        cell("menu", "photo_%d" % (p + 1), (x0, y0, 512, 768), (W, H))
    # booklet cover
    d.rectangle((1024, 1024, 1536, 1792), fill=(28, 56, 40)); d.rectangle((1044, 1044, 1516, 1772), outline=(200, 170, 90), width=6)
    nightjar(d, 1280, 1300, 140, (200, 170, 90), (28, 56, 40))
    text_center(d, (1060, 1480, 1500, 1580), "よたか珈琲店", SERIF_B, (220, 200, 140), 70)
    text_center(d, (1060, 1590, 1500, 1660), "MENU", SERIF_B, (220, 200, 140), 50)
    cell("menu", "booklet", (1024, 1024, 512, 768), (W, H))
    # sample price cards 256 x 128 (white cards, red price): 6 at x 1536-2048 y 1024-1408, 10 more below to y 2048 (review B2)
    for k, (nm, pr) in enumerate(SAMPLE_CARDS):
        x0, y0 = 1536 + (k % 2) * 256, 1024 + (k // 2) * 128
        d.rectangle((x0, y0, x0 + 256, y0 + 128), fill=(252, 252, 248)); d.rectangle((x0 + 3, y0 + 3, x0 + 253, y0 + 125), outline=(180, 40, 30), width=3)
        text_center(d, (x0 + 10, y0 + 8, x0 + 246, y0 + 64), nm, SANS_B, (30, 30, 30), 40)
        text_center(d, (x0 + 10, y0 + 66, x0 + 246, y0 + 120), pr, SANS_B, (190, 30, 20), 46)
        cell("menu", "card_%d" % (k + 1), (x0, y0, 256, 128), (W, H))
    # 卓上POP (review B3), hand-written in Klee One, 256 x 320 at (0, 1792)
    x0, y0 = 0, 1792
    d.rectangle((x0, y0, x0 + 256, y0 + 256), fill=(255, 250, 225))
    d.rectangle((x0 + 6, y0 + 6, x0 + 250, y0 + 250), outline=(90, 170, 90), width=5)
    d.text((x0 + 128, y0 + 40), "夏の", font=font(HAND, 34), fill=(60, 140, 60), anchor="mm")
    d.text((x0 + 128, y0 + 88), "クリームソーダ", font=font(HAND, 29), fill=(200, 60, 80), anchor="mm")
    food_icon(d, x0 + 128, y0 + 172, "クリームソーダ", s=0.55)
    d.text((x0 + 128, y0 + 226), "650円（税込）", font=font(HAND, 28), fill=(40, 40, 40), anchor="mm")
    cell("menu", "pop_soda", (x0, y0, 256, 256), (W, H))
    em = im.copy()
    ImageDraw.Draw(em).rectangle((0, 1024, 2048, 2048), fill=(0, 0, 0))            # only the boards glow
    save("Menu", im, emission=em)


def clock_face(n, k=4):
    """Face of the wall clocks without hands (cafe_shapes.wall_clock cuts the disc out, Game.StationClock turns the hands): numerals, minute track. Drawn k times as large."""
    N = n * k; im = Image.new("RGB", (N, N), (242, 239, 230)); d = ImageDraw.Draw(im); c = N / 2; ink = (28, 28, 30)
    at = lambda deg, r: (c + r * N * math.sin(math.radians(deg)), c - r * N * math.cos(math.radians(deg)))
    for m in range(60):
        big = m % 5 == 0
        d.line((*at(m * 6, 0.418 if big else 0.436), *at(m * 6, 0.462)), fill=ink, width=round(N * (0.018 if big else 0.006)))
    f = font(SANS_B, round(N * 0.115))
    for h in range(1, 13):
        d.text(at(h * 30, 0.345), str(h), font=f, fill=ink, anchor="mm")
    return im.resize((n, n), Image.LANCZOS)


PAPER = (248, 246, 238)
CLOSING_STEPS = ["A看板を店内へ・札を「準備中」に", "ショーケースの商品を冷蔵庫へ", "エスプレッソ逆洗・ポルタ浸け置き", "グラインダー清掃",
                 "サイフォンのろ布を水に浸け冷蔵", "食洗機の排水・フィルター清掃", "テーブル拭き・椅子上げ・床清掃", "トイレ確認・紙補充",
                 "ゴミ分別して裏のストッカーへ", "レジ締め・日報・売上金を金庫へ", "ガス元栓・冷蔵庫温度の確認", "シャッター → 消灯",
                 "警備セット → 裏口施錠"]
INK = (30, 30, 36)


def paper_atlas():
    """Cafe_Paper (2048²): staff readables and posters. Every text is our own placeholder wording (story not confirmed)."""
    W = H = 2048
    im = Image.new("RGB", (W, H), (200, 190, 170)); d = ImageDraw.Draw(im)
    # shift board (1024 x 768): シフト表 8月 (one week), printed grid, names and shifts hand-filled (Klee One; review C1).
    # Review C2.4: お盆 13-16 the shop opens 10:00-19:00, so those days use the short shifts A / B instead of 早 / 遅.
    HW = (28, 36, 120)                                                     # blue ballpoint
    x0, y0 = 0, 0
    d.rectangle((x0, y0, x0 + 1024, y0 + 768), fill=PAPER)
    text_center(d, (x0 + 20, y0 + 10, x0 + 1004, y0 + 80), "シフト表　8月（第3週）", SANS_B, INK, 54)
    days = ["%d(%s)" % (k, aug(k)) for k in range(10, 17)]                  # Sunday first, like the wall calendar (row 3 = 第3週)
    names = ["佐伯（店長）", "宮下", "東", "小野寺", "堀", "（新人）"]
    shifts = [["早", "早", "休", "A", "A", "B", "休"], ["中", "休", "中", "B", "休", "A", "A"], ["遅", "遅", "遅", "休", "B", "休", "B"],
              ["休", "中", "早", "A", "B", "休", "A"], ["早", "早", "中", "休", "A", "A", "休"], ["遅", "遅", "休", "B", "B", "休", "B"]]
    cw, rh = 100, 76; tx0 = x0 + 290; ty0 = y0 + 110
    fh = font(SANS_B, 26); fb = font(HAND, 38)
    for j, dd in enumerate(days):
        d.text((tx0 + j * cw + cw / 2, ty0 + 20), dd, font=fh, fill=INK, anchor="mm")
    d.rectangle((tx0 + 3 * cw, ty0 + 45, tx0 + 7 * cw, ty0 + 45 + rh * len(names)), fill=(236, 240, 250))   # お盆 columns
    for i, nm in enumerate(names):
        yy = ty0 + 45 + i * rh
        if i == len(names) - 1:
            d.rectangle((x0 + 20, yy, tx0 + 3 * cw, yy + rh), fill=(255, 238, 150))
            d.rectangle((tx0 + 3 * cw, yy, tx0 + 7 * cw, yy + rh), fill=(240, 230, 160))
        d.text((x0 + 40, yy + rh / 2), nm, font=font(HAND, 36), fill=HW, anchor="lm")
        for j, s_ in enumerate(shifts[i]):
            d.text((tx0 + j * cw + cw / 2, yy + rh / 2), s_, font=fb, fill=(170, 30, 30) if s_ in ("遅", "B") else HW, anchor="mm")
        d.line((x0 + 20, yy, tx0 + 7 * cw, yy), fill=(120, 120, 120), width=2)
    for j in range(8):
        d.line((tx0 + j * cw, ty0 + 45, tx0 + j * cw, ty0 + 45 + rh * len(names)), fill=(120, 120, 120), width=2)
    text_lines(d, x0 + 40, y0 + 622, ["早 6:30-15:00　中 10:00-19:00　遅 14:00-21:45　休",
                                      "お盆（13〜16日）10:00〜19:00 短縮営業：A 9:30-15:00　B 13:00-19:45"], SANS_R, 26, INK, 1.4)
    d.text((x0 + 40, y0 + 702), "※変更は店長まで　新人さんは遅番の閉店作業をおぼえてね", font=font(HAND, 26), fill=(170, 30, 30))
    cell("paper", "shift_board", (0, 0, 1024, 768), (W, H))
    # notice board (1024 x 768): cork with pinned notes; lost-property list hand-written (C1); rubbish = contracted collector (C2.3)
    x0, y0 = 1024, 0
    d.rectangle((x0, y0, x0 + 1024, y0 + 768), fill=(170, 125, 80))
    rng = np.random.default_rng(118)
    for _ in range(1400):
        px, py = int(rng.integers(x0, x0 + 1024)), int(rng.integers(y0, y0 + 768))
        d.point((px, py), fill=(140, 100, 60))
    notes = [((x0 + 30, y0 + 30, x0 + 500, y0 + 360), "今月の売上目標", ["目標　620万円", "前月比 +4%", "夏のクリームソーダ 1日30杯！"], SANS_R),
             ((x0 + 530, y0 + 30, x0 + 994, y0 + 360), "衛生チェック", ["・手洗い 1時間ごと", "・冷蔵庫温度は朝夕に記録", "・体調不良は出勤前に連絡"], SANS_R),
             ((x0 + 30, y0 + 390, x0 + 500, y0 + 740), "忘れ物リスト", ["8/9　黒い傘（長）", "8/11　ハンカチ（青）", "8/12　文庫本", "→ 休憩室の箱に保管"], HAND),
             ((x0 + 530, y0 + 390, x0 + 994, y0 + 740), "ゴミ回収", ["回収業者　月・水・金", "朝8時までに裏のストッカーへ", "段ボールは木曜（束ねて）", "油は缶に入れて別に"], SANS_R)]
    for (bx0, by0, bx1, by1), title, lines, fnt in notes:
        d.rectangle((bx0, by0, bx1, by1), fill=PAPER)
        d.ellipse(((bx0 + bx1) / 2 - 10, by0 + 6, (bx0 + bx1) / 2 + 10, by0 + 26), fill=(200, 40, 40))
        text_center(d, (bx0 + 10, by0 + 30, bx1 - 10, by0 + 90), title, SANS_B if fnt != HAND else HAND, INK, 44)
        text_lines(d, bx0 + 24, by0 + 110, lines, fnt, 32 if fnt != HAND else 36, INK if fnt != HAND else HW, 1.5)
    cell("paper", "notice_board", (1024, 0, 1024, 768), (W, H))
    # closing checklist (512 x 768, A4 portrait), RESEARCH_CAFE §7.3 steps in our own wording. Review C2.5: shutters, lights, alarm,
    # and locking the back door LAST, as staff leave through it.
    x0, y0 = 0, 768
    d.rectangle((x0, y0, x0 + 512, y0 + 768), fill=PAPER)
    text_center(d, (x0 + 10, y0 + 10, x0 + 502, y0 + 70), "閉店作業チェックリスト", SANS_B, INK, 40)
    steps = CLOSING_STEPS
    f = font(SANS_R, 22)
    for i, s_ in enumerate(steps):
        yy = y0 + 88 + i * 51
        d.rectangle((x0 + 22, yy + 4, x0 + 46, yy + 28), outline=INK, width=3)
        d.text((x0 + 58, yy + 4), "%d. %s" % (i + 1, s_), font=f, fill=INK)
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
            d.text((x0 + 160, yy + 2), "朝 %.0f℃" % (3 + (i * 7) % 4), font=font(HAND, 28), fill=(20, 40, 140))      # hand-filled (C1)
            d.text((x0 + 320, yy + 2), "夕 %.0f℃" % (4 + (i * 5) % 3), font=font(HAND, 28), fill=(20, 40, 140))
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
    # clock face (256; the hands are parts that turn, C5D-6), newspaper (256 x 512), order slip (256 x 256) in the last column
    x0, y0 = 1536, 1536
    im.paste(clock_face(256), (x0, y0))
    cell("paper", "clock", (x0, y0, 256, 256), (W, H))
    x0, y0 = 1792, 1536
    d.rectangle((x0, y0, x0 + 256, y0 + 512), fill=(226, 222, 210))
    text_center(d, (x0 + 10, y0 + 10, x0 + 246, y0 + 60), "埼玉地域新報", SERIF_B, INK, 34)
    for c in range(4):
        for r in range(20):                                              # the last text line ends above the date (14-11)
            yy = y0 + 80 + r * 19
            d.line((x0 + 16 + c * 60, yy, x0 + 16 + c * 60 + 50 - (r * 7 % 13), yy), fill=(90, 90, 90), width=5)
    text_center(d, (x0 + 10, y0 + 470, x0 + 246, y0 + 506), "8月11日（%s）　地域版" % aug(11), SANS_R, INK, 18)
    cell("paper", "newspaper", (x0, y0, 256, 512), (W, H))
    x0, y0 = 1536, 1792
    d.rectangle((x0, y0, x0 + 256, y0 + 256), fill=(250, 250, 246))
    text_lines(d, x0 + 16, y0 + 14, ["お呼び出し番号　5", "店内", "ブレンド（H）M ×1", "アイスラテ M ×1", "ピザトースト ×1", "20:12"], SANS_R, 24, (40, 40, 140), 1.45)
    cell("paper", "order_slip", (x0, y0, 256, 256), (W, H))
    save("Paper", im)


def mosaic():
    """Review F2: the upper floor's 1979 exterior tile, 45 x 95 mm (45二丁) glazed ivory tiles in running bond, 5 mm grey joints,
    +-4 % value jitter per tile. 1024 px = 0.6 m (6 x 12 tiles). Albedo mean about 0.84 sRGB. Own procedural."""
    n = 1024; rng = np.random.default_rng(141)
    tw, th = n / 6, n / 12
    g = 5 / 100 * tw                                                      # joint in px (5 mm of 100 mm pitch)
    yy, xx = np.mgrid[0:n, 0:n].astype(float)
    row = np.floor(yy / th).astype(int)
    xo = (xx + (row % 2) * tw / 2) % n
    col_i = np.floor(xo / tw).astype(int)
    u = xo - col_i * tw; v = yy - row * th
    joint = (u < g) | (v < g)
    jit = rng.uniform(-0.04, 0.04, (12, 7))
    tone = jit[row % 12, col_i % 7]
    f = fbm(n, 40, rng, 3)
    base = np.array([0.90, 0.88, 0.82])[None, None, :] * (1 + tone[..., None] + 0.03 * (f[..., None] - 0.5))
    col = np.where(joint[..., None], np.array([0.62, 0.61, 0.58])[None, None, :] * (0.95 + 0.1 * f[..., None]), base)
    h = np.where(joint, 0.0, 1.0)
    edge = np.minimum(np.minimum(u - g, tw - u), np.minimum(v - g, th - v))
    h = np.where(joint, 0.0, np.clip(edge / 4.0, 0, 1))                    # rounded tile edges
    save("Mosaic", to_img(col), normal_from_height(h, 3.0))


def extra_atlas():
    """Cafe_Extra (2048², + emission for the CCTV monitor and the TV): review B7, B8, D6, G1, G2 cells. All own drawings; every
    name and date is invented (no channel logos, no real event)."""
    W = H = 2048
    im = Image.new("RGB", (W, H), (60, 60, 60)); d = ImageDraw.Draw(im)
    em = Image.new("RGB", (W, H), (0, 0, 0))
    rng = np.random.default_rng(150)
    # --- CCTV 4-split (512 x 384): grey, grainy views of the register, entrance, back half, back door; labels and a fixed clock
    cc = Image.new("RGB", (512, 384), (10, 10, 10)); dc = ImageDraw.Draw(cc)
    views = [("CAM1 レジ", 0), ("CAM2 入口", 1), ("CAM3 奥", 2), ("CAM4 裏口", 3)]
    for k, (lab, v) in enumerate(views):
        x0, y0 = (k % 2) * 256, (k // 2) * 192
        a = np.linspace(0.15, 0.45, 192)[:, None] * np.ones((1, 254))
        a = a + 0.06 * rng.standard_normal((192, 254))
        tile = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), "L").convert("RGB")
        dt = ImageDraw.Draw(tile)
        # simple perspective: floor lines to a vanishing point, a box or two (counter, door, booths)
        vx, vy = 127 + (v - 1.5) * 30, 70
        for t in range(-4, 5):
            dt.line((vx, vy, vx + t * 60, 192), fill=(95, 95, 95), width=1)
        if v == 0:
            dt.rectangle((20, 90, 120, 150), fill=(60, 60, 60)); dt.rectangle((40, 70, 70, 90), fill=(40, 40, 40))
        elif v == 1:
            dt.rectangle((150, 40, 220, 170), outline=(170, 170, 170), width=3)
        elif v == 2:
            for b in range(3):
                dt.rectangle((30 + b * 70, 100, 80 + b * 70, 160), fill=(55, 60, 55))
        else:
            dt.rectangle((96, 30, 160, 170), fill=(80, 80, 82)); dt.ellipse((146, 96, 154, 104), fill=(150, 150, 150))
        cc.paste(tile, (x0 + 1, y0))
        dc.text((x0 + 8, y0 + 6), lab, font=font(SANS_B, 18), fill=(235, 235, 235))
    dc.line((256, 0, 256, 384), fill=(0, 0, 0), width=2); dc.line((0, 192, 512, 192), fill=(0, 0, 0), width=2)
    dc.text((506, 378), "08/11 20:47:12", font=font(SANS_R, 18), fill=(235, 235, 235), anchor="rd")
    im.paste(cc, (0, 0)); em.paste(cc, (0, 0))
    cell("extra", "cctv", (0, 0, 512, 384), (W, H))
    # --- TV (512 x 288): high-school baseball in mid-August, a static frame, no channel logo
    tv = Image.new("RGB", (512, 288), (60, 130, 60)); dv = ImageDraw.Draw(tv)
    dv.rectangle((0, 0, 512, 70), fill=(40, 70, 40))                                   # outfield wall / stands
    for k in range(60):
        x = int(rng.integers(0, 512)); y = int(rng.integers(4, 64))
        dv.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(200, 200, 210) if k % 3 else (220, 60, 60))
    dv.polygon([(256, 110), (380, 200), (256, 288), (132, 200)], fill=(170, 120, 70))   # infield dirt
    dv.polygon([(256, 140), (330, 200), (256, 258), (182, 200)], fill=(80, 150, 70))
    dv.ellipse((246, 190, 266, 206), fill=(180, 130, 80))
    for (x, y) in ((256, 200), (330, 200), (256, 140), (182, 200)):
        dv.rectangle((x - 4, y - 4, x + 4, y + 4), fill=(250, 250, 250))
    dv.rectangle((10, 236, 200, 280), fill=(20, 20, 30))
    dv.text((18, 244), "7回裏　2 - 3", font=font(SANS_B, 24), fill=(250, 250, 250))
    im.paste(tv, (512, 0)); em.paste(tv, (512, 0))
    cell("extra", "tv", (512, 0, 512, 288), (W, H))
    # --- awning valance print (G1), 1024 x 64: cream letters on the awning brown
    d.rectangle((1024, 0, 2048, 64), fill=(77, 49, 31))
    text_center(d, (1034, 4, 2038, 60), "珈琲・軽食・モーニング　　喫茶 よたか", SERIF_B, (236, 222, 190), 50)
    cell("extra", "valance", (1024, 0, 1024, 64), (W, H))
    # --- 風鈴 tanzaku strip (64 x 256)
    d.rectangle((1024, 64, 1088, 320), fill=(120, 170, 220))
    text_center(d, (1028, 80, 1084, 300), "涼", SERIF_B, (250, 250, 250), 50, vertical=True)
    cell("extra", "furin_strip", (1024, 64, 64, 256), (W, H))
    # --- のぼり (B7): 256 x 1024 each, vertical text, a coloured head band; generic designs
    for k, (txt, bgc, fg, band) in enumerate((("モーニング", (250, 246, 230), (150, 60, 20), (200, 120, 40)),
                                               ("クリームソーダ", (110, 190, 120), (255, 255, 255), (210, 50, 70)))):
        x0, y0 = k * 256, 384
        d.rectangle((x0, y0, x0 + 256, y0 + 1024), fill=bgc)
        d.rectangle((x0, y0, x0 + 256, y0 + 70), fill=band)
        for j in range(0, 1024, 64):
            d.rectangle((x0, y0 + j, x0 + 14, y0 + j + 32), fill=band)                   # chichi loops along the pole side
        text_center(d, (x0 + 30, y0 + 100, x0 + 236, y0 + 900), txt, SANS_B, fg, 150, vertical=True, spacing=1.02)
        text_center(d, (x0 + 30, y0 + 920, x0 + 236, y0 + 1000), "よたか珈琲店", SANS_B, fg, 34)
        cell("extra", "nobori_%d" % (k + 1), (x0, y0, 256, 1024), (W, H))
    # --- 氷 flag (B7), 512 x 512: white cloth, red 氷, blue waves, a red-white top edge (generic)
    x0, y0 = 512, 384
    d.rectangle((x0, y0, x0 + 512, y0 + 512), fill=(250, 250, 248))
    d.rectangle((x0, y0, x0 + 512, y0 + 30), fill=(200, 30, 30))
    for k in range(4):
        yy = y0 + 380 + k * 30
        pts = [(x0 + t, yy + 14 * math.sin(t / 512 * 4 * math.pi + k)) for t in range(0, 513, 16)]
        d.line(pts, fill=(30, 90, 190), width=12)
    text_center(d, (x0 + 60, y0 + 50, x0 + 452, y0 + 360), "氷", SERIF_B, (200, 25, 25), 330)
    cell("extra", "kori_flag", (x0, y0, 512, 512), (W, H))
    # --- sepia photo of the shop in 1979 (G2), 512 x 384
    ph = Image.new("RGB", (512, 384), (200, 180, 150)); dp = ImageDraw.Draw(ph)
    dp.rectangle((0, 260, 512, 384), fill=(150, 130, 105))                             # street
    dp.rectangle((60, 60, 452, 280), fill=(185, 165, 135)); dp.rectangle((60, 60, 452, 110), fill=(110, 90, 70))
    dp.text((256, 86), "喫茶 よたか", font=font(SERIF_B, 34), fill=(230, 215, 190), anchor="mm")
    for k in range(5):
        dp.rectangle((80 + k * 72, 130, 140 + k * 72, 260), fill=(90, 75, 60))
    dp.polygon([(60, 110), (452, 110), (470, 140), (42, 140)], fill=(130, 100, 75))     # awning
    dp.rectangle((330, 190, 370, 270), fill=(225, 210, 180))                           # the stand sign, already then
    dp.text((256, 360), "昭和54年　開店の日", font=font(HAND, 28), fill=(250, 240, 215), anchor="mm",
            stroke_width=1, stroke_fill=(250, 240, 215))                               # white pen on the dark street (was brown on brown, 14-11)
    a = np.asarray(ph).astype(float) / 255
    yy, xx = np.mgrid[0:384, 0:512]
    fade = 1 - 0.35 * (((xx - 256) / 256) ** 2 + ((yy - 192) / 192) ** 2)               # old-print fade (inside the photo only)
    a = a * fade[..., None] + 0.04 * rng.standard_normal((384, 512, 1))
    im.paste(to_img(a), (1024, 384))
    cell("extra", "sepia_photo", (1024, 384, 512, 384), (W, H))
    # --- coffee-origin chart (G2), 512 x 384: abstract continents, dots, a list
    x0, y0 = 1536, 384
    d.rectangle((x0, y0, x0 + 512, y0 + 384), fill=(232, 222, 196))
    text_center(d, (x0 + 10, y0 + 6, x0 + 502, y0 + 56), "珈琲豆の産地", SERIF_B, (70, 40, 20), 40)
    for (cx, cy, rx, ry) in ((110, 190, 60, 40), (150, 290, 40, 60), (270, 190, 50, 70), (390, 170, 90, 50), (430, 300, 40, 25)):
        d.ellipse((x0 + cx - rx, y0 + cy - ry, x0 + cx + rx, y0 + cy + ry), fill=(170, 150, 110))
    d.line((x0 + 20, y0 + 245, x0 + 492, y0 + 245), fill=(150, 60, 40), width=2)
    d.line((x0 + 20, y0 + 215, x0 + 492, y0 + 215), fill=(150, 60, 40), width=1)
    d.line((x0 + 20, y0 + 275, x0 + 492, y0 + 275), fill=(150, 60, 40), width=1)
    for (cx, cy) in ((120, 225), (150, 265), (290, 240), (400, 250), (440, 230)):
        d.ellipse((x0 + cx - 7, y0 + cy - 7, x0 + cx + 7, y0 + cy + 7), fill=(120, 40, 20))
    d.text((x0 + 20, y0 + 340), "ブラジル・コロンビア・エチオピア・グアテマラ・インドネシア", font=font(SANS_R, 15), fill=(70, 40, 20))
    cell("extra", "origin_map", (x0, y0, 512, 384), (W, H))
    # --- local summer-evening poster (G2), 384 x 512, invented event
    x0, y0 = 1024, 768
    d.rectangle((x0, y0, x0 + 384, y0 + 512), fill=(30, 40, 90))
    for k in range(40):
        x = int(rng.integers(0, 384)); y = int(rng.integers(0, 260))
        d.ellipse((x0 + x - 2, y0 + y - 2, x0 + x + 2, y0 + y + 2), fill=(250, 240, 200))
    for k in range(5):
        cx = x0 + 50 + k * 70
        d.line((cx, y0 + 150, cx, y0 + 170), fill=(60, 50, 40), width=2)
        d.ellipse((cx - 22, y0 + 170, cx + 22, y0 + 220), fill=(230, 80, 50))
    text_center(d, (x0 + 20, y0 + 240, x0 + 364, y0 + 330), "夕涼み盆踊り", SERIF_B, (250, 240, 210), 60)
    text_lines(d, x0 + 40, y0 + 350, ["8月23日（%s）18:00〜" % aug(23), "会場　町内会館前", "雨天中止", "主催　本町二丁目町内会"], SANS_R, 26, (250, 240, 210), 1.35)
    cell("extra", "festival", (x0, y0, 384, 512), (W, H))
    # --- paper calendar on the 8月 page (G2), 384 x 512
    x0, y0 = 1408, 768
    d.rectangle((x0, y0, x0 + 384, y0 + 512), fill=(250, 250, 246))
    d.rectangle((x0, y0, x0 + 384, y0 + 170), fill=(120, 170, 200))
    d.ellipse((x0 + 230, y0 + 40, x0 + 330, y0 + 140), fill=(250, 230, 120))
    text_center(d, (x0 + 10, y0 + 176, x0 + 374, y0 + 236), "8月", SERIF_B, (40, 40, 40), 52)
    wd = ["日", "月", "火", "水", "木", "金", "土"]
    for j, w in enumerate(wd):
        d.text((x0 + 30 + j * 50, y0 + 252), w, font=font(SANS_B, 20), fill=(200, 40, 40) if j == 0 else (40, 40, 40), anchor="mm")
    first = (datetime.date(YEAR, 8, 1).weekday() + 1) % 7              # column of the 1st, Sunday first (August 2025: Friday = 5)
    for day in range(1, 32):
        k = day - 1 + first
        r, c = divmod(k, 7)
        d.text((x0 + 30 + c * 50, y0 + 290 + r * 38), str(day), font=font(SANS_R, 22), fill=(200, 40, 40) if c == 0 else (40, 40, 40), anchor="mm")
    cell("extra", "calendar", (x0, y0, 384, 512), (W, H))
    # --- allergen chart (B8) 256 x 362 by the register; uniform check poster (B8) 256 x 362 in the staff room
    x0, y0 = 512, 896
    d.rectangle((x0, y0, x0 + 256, y0 + 362), fill=(250, 250, 246))
    text_center(d, (x0 + 8, y0 + 6, x0 + 248, y0 + 40), "アレルギー表示", SANS_B, (30, 30, 30), 24)
    allergen_table(d, x0, y0)
    cell("extra", "allergen", (x0, y0, 256, 362), (W, H))
    x0, y0 = 768, 896
    d.rectangle((x0, y0, x0 + 256, y0 + 362), fill=(240, 248, 240))
    text_center(d, (x0 + 8, y0 + 6, x0 + 248, y0 + 46), "身だしなみチェック", SANS_B, (30, 90, 40), 26)
    text_lines(d, x0 + 16, y0 + 64, ["□ 髪はまとめる", "□ 爪は短く", "□ 名札・エプロン", "□ アクセサリーなし", "□ 香水は控える", "□ 笑顔で！"], SANS_R, 22, (30, 30, 30), 1.7)
    cell("extra", "uniform", (x0, y0, 256, 362), (W, H))
    # --- payment stickers for the inner door (A3), 256 x 128: a QR-like block pattern (not a real code) + text
    x0, y0 = 1792, 768
    d.rectangle((x0, y0, x0 + 256, y0 + 128), fill=(250, 250, 250))
    q = rng.random((21, 21)) > 0.5
    for (a_, b_) in ((0, 0), (0, 14), (14, 0)):
        q[a_:a_ + 7, b_:b_ + 7] = False; q[a_:a_ + 7, b_] = q[a_:a_ + 7, b_ + 6] = True; q[a_, b_:b_ + 7] = q[a_ + 6, b_:b_ + 7] = True
        q[a_ + 2:a_ + 5, b_ + 2:b_ + 5] = True
    for i in range(21):
        for j in range(21):
            if q[i, j]:
                d.rectangle((x0 + 10 + j * 5, y0 + 12 + i * 5, x0 + 14 + j * 5, y0 + 16 + i * 5), fill=(20, 20, 20))
    text_lines(d, x0 + 124, y0 + 18, ["キャッシュレス", "決済できます", "QR・カード", "電子マネー"], SANS_B, 18, (30, 30, 30), 1.35)
    cell("extra", "qr", (x0, y0, 256, 128), (W, H))
    x0, y0 = 1792, 896
    d.rectangle((x0, y0, x0 + 256, y0 + 128), fill=(230, 240, 250))
    text_center(d, (x0 + 10, y0 + 10, x0 + 246, y0 + 118), "傘袋をご利用ください", SANS_B, (30, 60, 120), 30)
    cell("extra", "umbrella_bags", (x0, y0, 256, 128), (W, H))
    register_screens(im, d, em, rng, W, H)
    save("Extra", im, emission=em)


ALLERGENS = ["卵", "乳", "小麦", "そば", "落花生", "えび", "かに", "くるみ"]          # the eight items that must be declared (2025)
ALLERGY_FOOD = [("ナポリタン", "卵 乳 小麦"), ("ピザトースト", "乳 小麦"), ("ミックスサンド", "卵 乳 小麦"), ("プリン", "卵 乳"), ("チーズケーキ", "卵 乳 小麦"),
                ("ホットケーキ", "卵 乳 小麦"), ("パフェ", "卵 乳 小麦"), ("クリームソーダ", "卵 乳")]


def small_atlas():
    """Small printed things of the open café (graphics loop r1, IN-11, IN-12, IN-14): a folded newspaper, price tags, booth number plates, the
    bird plate of the espresso machine, order slips on their rail, a creased menu. Own wording, invented names."""
    W = 1024
    im = Image.new("RGB", (W, W), (214, 208, 194)); d = ImageDraw.Draw(im); rng = np.random.default_rng(611)
    ink, grey = (40, 38, 36), (118, 114, 106)

    def put(name, r):
        cell("small", name, (r[0], r[1], r[2] - r[0], r[3] - r[1]), (W, W))
        return r
    # newspaper, front page folded once (0..512 x 0..384)
    x0, y0, x1, y1 = put("newspaper", (0, 0, 512, 384))
    d.rectangle((x0, y0, x1, y1), fill=(203, 199, 186))
    d.rectangle((x1 - 74, y0 + 14, x1 - 16, y0 + 210), outline=ink, width=3)
    text_center(d, (x1 - 70, y0 + 20, x1 - 20, y0 + 204), "埼玉地域新報", SERIF_B, ink, vertical=True)
    text_center(d, (x0 + 20, y0 + 12, x1 - 90, y0 + 62), "真夏日 十二日続く", SERIF_B, ink)
    d.rectangle((x0 + 24, y0 + 78, x0 + 236, y0 + 214), fill=(132, 129, 121))
    d.polygon([(x0 + 24, y0 + 214), (x0 + 90, y0 + 130), (x0 + 150, y0 + 190), (x0 + 190, y0 + 150), (x0 + 236, y0 + 214)], fill=(92, 90, 84))
    d.ellipse((x0 + 170, y0 + 92, x0 + 200, y0 + 122), fill=(190, 187, 176))
    for bx0, by0, bx1, by1 in ((250, 78, 424, 214), (24, 228, 226, 366), (240, 228, 496, 366)):       # columns of vertical type
        x = x0 + bx1 - 7
        while x > x0 + bx0:
            h = y0 + by1 - (rng.integers(0, 40) if rng.random() < 0.2 else 0)
            for y in range(y0 + by0, int(h), 7):
                if rng.random() < 0.9:
                    d.rectangle((x - 4, y, x, y + 4), fill=(104, 101, 94) if rng.random() < 0.7 else (78, 76, 71))
            x -= 9
    d.line((x0 + 20, y0 + 221, x1 - 16, y0 + 221), fill=grey, width=2)
    # price tags of the pastry case (8 of 128 x 64)
    for k, (nm, pr) in enumerate((("クロワッサン", "280"), ("メロンパン", "260"), ("カレーパン", "300"), ("チーズトースト", "480"),
                                  ("プリン", "420"), ("レアチーズ", "520"), ("ガトーショコラ", "520"), ("たまごサンド", "460"))):
        x0, y0, x1, y1 = put("tag_%d" % (k + 1), (512 + (k % 4) * 128, (k // 4) * 64, 640 + (k % 4) * 128, 64 + (k // 4) * 64))
        d.rectangle((x0 + 2, y0 + 2, x1 - 3, y1 - 3), fill=(236, 230, 214), outline=(150, 118, 70), width=2)
        text_center(d, (x0 + 8, y0 + 6, x1 - 8, y0 + 30), nm, SANS_B, (70, 46, 28))
        text_center(d, (x0 + 24, y0 + 32, x1 - 24, y1 - 6), pr + "円", SANS_B, (138, 40, 26))
    # booth numbers on brass (3 of 128 x 128)
    for k in range(3):
        x0, y0, x1, y1 = put("booth_%d" % (k + 1), (512 + k * 128, 128, 640 + k * 128, 256))
        d.rectangle((x0, y0, x1, y1), fill=(176, 132, 66)); d.rectangle((x0 + 6, y0 + 6, x1 - 7, y1 - 7), outline=(98, 66, 28), width=4)
        text_center(d, (x0 + 20, y0 + 16, x1 - 20, y1 - 16), "一二三"[k], SERIF_B, (56, 34, 14))
    # the shop's bird on the guest side of the espresso machine
    x0, y0, x1, y1 = put("bird", (896, 128, 1024, 256))
    d.rectangle((x0, y0, x1, y1), fill=(34, 26, 21)); nightjar(d, (x0 + x1) / 2, (y0 + y1) / 2, 50, (214, 170, 92), (34, 26, 21))
    # order slips on the rail (4 of 96 x 144)
    for k in range(4):
        x0, y0, x1, y1 = put("slip_%d" % (k + 1), (512 + k * 96, 256, 608 + k * 96, 400))
        d.rectangle((x0, y0, x1, y1), fill=(232, 229, 218)); d.rectangle((x0, y0, x1, y0 + 18), fill=(150, 176, 160))
        text_center(d, (x0 + 6, y0 + 1, x1 - 6, y0 + 17), "伝票 %d" % (2 + k * 3), SANS_B, (40, 60, 50))
        for i in range(3 + k % 2):
            y = y0 + 32 + i * 22
            xs = [x0 + 10 + 7 * j for j in range(int(rng.integers(5, 10)))]
            d.line([(x, y + float(rng.normal(0, 3))) for x in xs], fill=(54, 62, 96), width=2); d.text((x1 - 16, y - 7), str(1 + (i + k) % 2), font=font(HAND, 14), fill=(54, 62, 96))
        d.line((x0 + 6, y1 - 24, x1 - 6, y1 - 24), fill=grey, width=1)
    # a card menu, handled for years (256 x 384)
    x0, y0, x1, y1 = put("menu_card", (0, 384, 256, 768))
    d.rectangle((x0, y0, x1, y1), fill=(96, 62, 38)); d.rectangle((x0 + 10, y0 + 10, x1 - 11, y1 - 11), fill=(222, 208, 178))
    text_center(d, (x0 + 30, y0 + 22, x1 - 30, y0 + 58), "おしながき", SERIF_B, (70, 40, 22))
    for i, (a, b) in enumerate((("ブレンド", "480"), ("モカ", "560"), ("水出し珈琲", "540"), ("ウインナ", "600"), ("クリームソーダ", "650"), ("ナポリタン", "880"), ("たまごサンド", "460"), ("プリン", "420"))):
        d.text((x0 + 26, y0 + 74 + i * 36), a, font=font(SERIF_R, 19), fill=(60, 44, 34)); d.text((x1 - 62, y0 + 76 + i * 36), b, font=font(SERIF_R, 17), fill=(60, 44, 34))
    d.line((x0 + 10, y0 + 196, x1 - 10, y0 + 190), fill=(188, 172, 142), width=2); d.line((x0 + 60, y1 - 12, x1 - 14, y1 - 74), fill=(192, 176, 148), width=2)
    work_prints(im, d, put)
    a = np.asarray(im).astype(np.float32) / 255.0
    wear = 1.0 - 0.10 * fbm(W, 6, np.random.default_rng(612))[..., None]
    save("Small", to_img(np.clip(a * wear, 0, 1)))


def work_prints(im, d, put):
    """The free half of the small atlas: what hangs, stands and is stuck on in the kitchen, the staff room and the yard (graphics loop r2, FR-352).
    Labels and lists of any small café; nothing in them is a hint."""
    rng = np.random.default_rng(613)
    ink, pen, red, grey, white = (44, 42, 40), (52, 60, 98), (176, 44, 34), (120, 117, 110), (238, 236, 228)

    def tick(x, y, s=7, c=pen):
        d.line([(x - s, y), (x - s * 0.3, y + s * 0.7), (x + s, y - s)], fill=c, width=2)
    # preparation list
    x0, y0, x1, y1 = put("prep_sheet", (256, 400, 392, 592))
    d.rectangle((x0, y0, x1, y1), fill=white); text_center(d, (x0 + 10, y0 + 6, x1 - 10, y0 + 28), "仕込み表", SANS_B, ink)
    for i, (t, n) in enumerate((("たまごサラダ", "2kg"), ("ナポリタンソース", "3L"), ("カレー", "20食"), ("玉ねぎ", "8個"), ("プリン", "24個"), ("アイスコーヒー", "6L"), ("ホイップ", "2本"))):
        y = y0 + 34 + i * 21
        d.line((x0 + 6, y + 20, x1 - 6, y + 20), fill=(190, 187, 178)); d.text((x0 + 8, y + 3), t, font=font(SANS_R, 11), fill=ink); d.text((x1 - 44, y + 2), n, font=font(HAND, 13), fill=pen)
        if i not in (3, 6):
            tick(x1 - 12, y + 10, 5)
    # cleaning list with a week of ticks
    x0, y0, x1, y1 = put("clean_sheet", (392, 400, 528, 592))
    d.rectangle((x0, y0, x1, y1), fill=white); text_center(d, (x0 + 10, y0 + 6, x1 - 10, y0 + 28), "清掃チェック", SANS_B, (30, 90, 70))
    for j, w in enumerate("月火水木金土日"):
        d.text((x0 + 62 + j * 10, y0 + 32), w, font=font(SANS_R, 9), fill=ink)
    for i, t in enumerate(("床", "排水口", "換気扇", "冷蔵庫", "ゴミ箱", "グリストラップ", "ダクト")):
        y = y0 + 46 + i * 20
        d.line((x0 + 5, y + 19, x1 - 5, y + 19), fill=(190, 187, 178)); d.text((x0 + 6, y + 4), t, font=font(SANS_R, 10 if len(t) < 5 else 7), fill=ink)
        for j in range(7):
            if rng.random() < 0.8 and not (i > 4 and j % 3):
                tick(x0 + 66 + j * 10, y + 10, 3)
    # what goes where
    x0, y0, x1, y1 = put("sorting", (528, 400, 664, 536))
    d.rectangle((x0, y0, x1, y1), fill=(238, 224, 150)); text_center(d, (x0 + 10, y0 + 6, x1 - 10, y0 + 28), "ゴミの分別", SANS_B, ink)
    for i, (t, c) in enumerate((("燃えるゴミ", (200, 70, 50)), ("びん・缶", (60, 110, 170)), ("ペットボトル", (70, 140, 90)), ("段ボール", (150, 110, 60)))):
        y = y0 + 34 + i * 25
        d.rectangle((x0 + 10, y, x0 + 28, y + 18), fill=c); d.text((x0 + 38, y + 1), t, font=font(SANS_B, 14), fill=ink)
    # meters
    x0, y0, x1, y1 = put("meter_power", (664, 400, 760, 536))
    d.rectangle((x0, y0, x1, y1), fill=(206, 206, 200)); d.rounded_rectangle((x0 + 8, y0 + 10, x1 - 8, y1 - 10), radius=8, fill=(222, 222, 216), outline=(150, 150, 146), width=2)
    d.rectangle((x0 + 16, y0 + 24, x1 - 16, y0 + 54), fill=(150, 162, 142)); text_center(d, (x0 + 18, y0 + 28, x1 - 18, y0 + 50), "3817.4", SANS_B, (30, 36, 30))
    text_center(d, (x0 + 16, y0 + 62, x1 - 16, y0 + 78), "電力量計", SANS_B, ink); text_center(d, (x0 + 16, y0 + 82, x1 - 16, y0 + 94), "100V 60A", SANS_R, grey)
    d.rectangle((x0 + 30, y0 + 102, x1 - 30, y0 + 110), fill=(90, 90, 88))
    x0, y0, x1, y1 = put("meter_gas", (760, 400, 856, 536))
    d.rectangle((x0, y0, x1, y1), fill=(196, 194, 184)); d.rectangle((x0 + 8, y0 + 30, x1 - 8, y0 + 56), fill=(28, 28, 28))
    for k, c in enumerate("0427315"):
        d.text((x0 + 14 + k * 10, y0 + 34), c, font=font(SANS_B, 14), fill=(236, 236, 230) if k < 4 else (232, 90, 70))
    text_center(d, (x0 + 12, y0 + 8, x1 - 12, y0 + 26), "ガスメーター", SANS_B, ink); d.ellipse((x0 + 34, y0 + 68, x0 + 62, y0 + 96), fill=(190, 40, 30)); text_center(d, (x0 + 12, y0 + 104, x1 - 12, y0 + 120), "使用期限 2031年", SANS_R, grey)
    # panel of the microwave, warning on the water heater
    x0, y0, x1, y1 = put("microwave", (856, 400, 912, 536))
    d.rectangle((x0, y0, x1, y1), fill=(214, 212, 204)); d.rectangle((x0 + 7, y0 + 8, x1 - 7, y0 + 28), fill=(18, 28, 24)); text_center(d, (x0 + 9, y0 + 10, x1 - 9, y0 + 26), "0:00", SANS_B, (110, 220, 180))
    for k, t in enumerate(("500W", "1500W", "解凍", "＋10秒")):
        d.rounded_rectangle((x0 + 7, y0 + 36 + k * 17, x1 - 7, y0 + 50 + k * 17), radius=3, fill=(178, 176, 168)); text_center(d, (x0 + 9, y0 + 37 + k * 17, x1 - 9, y0 + 49 + k * 17), t, SANS_B, ink)
    d.ellipse((x0 + 15, y0 + 107, x1 - 15, y0 + 131), fill=(70, 130, 90)); text_center(d, (x0 + 18, y0 + 111, x1 - 18, y0 + 127), "スタート", SANS_B, white)
    x0, y0, x1, y1 = put("heater", (912, 400, 1024, 536))
    d.rectangle((x0, y0, x1, y1), fill=(228, 226, 216)); d.rectangle((x0 + 8, y0 + 8, x1 - 8, y0 + 30), fill=(236, 196, 40)); text_center(d, (x0 + 12, y0 + 10, x1 - 12, y0 + 28), "必ず換気", SANS_B, ink)
    for k, t in enumerate(("使用中は換気扇を回す", "窓を開ける", "使い終わったら消す")):
        d.text((x0 + 10, y0 + 38 + k * 17), t, font=font(SANS_R, 9), fill=ink)
    text_center(d, (x0 + 10, y0 + 94, x1 - 10, y0 + 108), "都市ガス用 13A", SANS_B, grey); d.ellipse((x0 + 22, y0 + 114, x0 + 36, y0 + 128), fill=(60, 100, 170)); d.ellipse((x1 - 36, y0 + 114, x1 - 22, y0 + 128), fill=(190, 50, 40))
    # sacks, cartons, the oil can
    x0, y0, x1, y1 = put("sack_rice", (256, 592, 416, 800))
    d.rectangle((x0, y0, x1, y1), fill=(226, 218, 196)); d.rectangle((x0, y0 + 22, x1, y0 + 30), fill=red); d.rectangle((x0, y1 - 30, x1, y1 - 22), fill=red)
    text_center(d, (x0 + 52, y0 + 40, x1 - 52, y1 - 66), "コシヒカリ", SERIF_B, ink, vertical=True); text_center(d, (x0 + 10, y0 + 2, x1 - 10, y0 + 20), "埼玉県産", SANS_B, red); text_center(d, (x0 + 30, y1 - 62, x1 - 30, y1 - 34), "10kg", SANS_B, red)
    x0, y0, x1, y1 = put("sack_flour", (416, 592, 544, 800))
    d.rectangle((x0, y0, x1, y1), fill=(196, 172, 134)); d.rectangle((x0 + 14, y0 + 40, x1 - 14, y0 + 124), fill=(222, 210, 180), outline=(70, 90, 140), width=3)
    text_center(d, (x0 + 24, y0 + 50, x1 - 24, y0 + 90), "薄力粉", SERIF_B, (50, 70, 120)); text_center(d, (x0 + 30, y0 + 94, x1 - 30, y0 + 118), "25kg", SANS_B, (50, 70, 120)); d.line((x0, y0 + 12, x1, y0 + 12), fill=(150, 120, 80), width=3)
    kraft = (176, 140, 96)
    for nm, r, t, t2 in (("carton_milk", (544, 592, 720, 704), "業務用牛乳", "1L × 12"), ("carton_egg", (720, 592, 896, 704), "たまご", "10kg"), ("carton_up", (896, 592, 1024, 704), "", "天地無用")):
        x0, y0, x1, y1 = put(nm, r)
        d.rectangle((x0, y0, x1, y1), fill=kraft); d.rectangle((x0, y0 + 4, x1, y0 + 20), fill=(196, 168, 122))                     # tape
        if t:
            text_center(d, (x0 + 16, y0 + 28, x1 - 16, y0 + 66), t, SANS_B, (70, 52, 36)); text_center(d, (x0 + 40, y0 + 72, x1 - 40, y0 + 98), t2, SANS_B, (70, 52, 36))
        else:
            for sx in (0, 46):
                d.polygon([(x0 + 26 + sx, y0 + 50), (x0 + 41 + sx, y0 + 28), (x0 + 56 + sx, y0 + 50)], fill=(150, 40, 30)); d.rectangle((x0 + 36 + sx, y0 + 50, x0 + 46 + sx, y0 + 70), fill=(150, 40, 30))
            text_center(d, (x0 + 18, y0 + 78, x1 - 18, y0 + 102), t2, SANS_B, (150, 40, 30))
    x0, y0, x1, y1 = put("oil", (864, 704, 1024, 776))
    d.rectangle((x0, y0, x1, y1), fill=(222, 186, 52)); d.rectangle((x0, y0 + 50, x1, y1), fill=(176, 50, 34)); text_center(d, (x0 + 10, y0 + 8, x1 - 10, y0 + 44), "サラダ油", SERIF_B, (120, 30, 20)); text_center(d, (x0 + 20, y0 + 54, x1 - 20, y1 - 4), "業務用 16.5kg", SANS_B, white)
    # the grate of the floor drain, wet round its rim
    x0, y0, x1, y1 = put("drain", (544, 704, 672, 832))
    d.rectangle((x0, y0, x1, y1), fill=(104, 104, 100)); d.rectangle((x0 + 8, y0 + 8, x1 - 8, y1 - 8), fill=(150, 151, 150))
    for i in range(7):
        for k in range(7):
            cx, cy = x0 + 20 + i * 14.6, y0 + 20 + k * 14.6
            d.rounded_rectangle((cx - 5, cy - 5, cx + 5, cy + 5), radius=3, fill=(18, 18, 18))
    x0, y0, x1, y1 = put("noodle", (672, 704, 864, 776))
    d.rectangle((x0, y0, x1, y1), fill=(236, 230, 214)); d.rectangle((x0, y0 + 10, x1, y0 + 48), fill=red); text_center(d, (x0 + 8, y0 + 12, x0 + 92, y0 + 46), "しょうゆ", SERIF_B, white); text_center(d, (x0 + 104, y0 + 12, x1 - 8, y0 + 46), "ラーメン", SERIF_B, white)
    text_center(d, (x0 + 20, y0 + 52, x1 - 20, y1 - 4), "お湯を注いで3分", SANS_B, red)
    # masking tape with a felt pen
    for k, t in enumerate(("たまごサラダ", "玉ねぎ", "カレー", "ハム", "生クリーム", "プリン", "粉チーズ", "紅茶")):
        x0, y0, x1, y1 = put("tape_%d" % (k + 1), (672 + (k % 4) * 88, 776 + (k // 4) * 32, 760 + (k % 4) * 88, 808 + (k // 4) * 32))
        d.rectangle((x0, y0, x1, y1), fill=(222, 206, 164)); text_center(d, (x0 + 6, y0 + 5, x1 - 6, y1 - 5), t, HAND, (36, 34, 40))
    # notes on the wall
    for nm, r, t, c in (("note_fan", (544, 840, 704, 904), "換気扇 切り忘れ注意", white), ("note_fridge", (704, 840, 864, 904), "開けたら すぐ閉める", (240, 226, 140)), ("note_cloth", (864, 840, 1024, 904), "白は台 青は床", (206, 226, 236))):
        x0, y0, x1, y1 = put(nm, r)
        d.rectangle((x0, y0, x1, y1), fill=c); text_center(d, (x0 + 10, y0 + 12, x1 - 10, y1 - 12), t, HAND, (36, 34, 60))
    # a dial thermometer, the siphon card of the bar, the rubber mat of wet floors
    x0, y0, x1, y1 = put("dial", (544, 904, 640, 1000))
    d.rectangle((x0, y0, x1, y1), fill=(130, 126, 120)); d.ellipse((x0 + 4, y0 + 4, x1 - 4, y1 - 4), fill=white, outline=(120, 120, 120), width=4)
    for k in range(13):
        a = math.radians(130 + k * 23.3); d.line((x0 + 48 + 32 * math.cos(a), y0 + 48 + 32 * math.sin(a), x0 + 48 + 38 * math.cos(a), y0 + 48 + 38 * math.sin(a)), fill=ink, width=2)
    d.line((x0 + 48, y0 + 48, x0 + 68, y0 + 28), fill=red, width=3); d.ellipse((x0 + 44, y0 + 44, x0 + 52, y0 + 52), fill=ink)
    x0, y0, x1, y1 = put("siphon_card", (400, 800, 544, 1000))
    d.rectangle((x0, y0, x1, y1), fill=(230, 220, 196)); text_center(d, (x0 + 12, y0 + 8, x1 - 12, y0 + 34), "サイフォン 一人前", SERIF_B, (70, 44, 26))
    for i, (a, b) in enumerate((("豆", "15g"), ("湯", "160cc"), ("上がって", "60秒"), ("混ぜる", "2回"), ("火を引く", ""))):
        y = y0 + 48 + i * 28
        d.text((x0 + 12, y), a, font=font(SERIF_R, 16), fill=(70, 44, 26)); d.text((x1 - 52, y), b, font=font(HAND, 17), fill=pen)
    # what the shop sells to take home: three bags of beans, the band of a tea tin
    for k, (t, g, bg, fg) in enumerate((("よたかブレンド", "中煎り", (178, 142, 98), (56, 34, 22)), ("夜のブレンド", "深煎り", (44, 36, 34), (222, 206, 170)), ("カフェインレス", "浅煎り", (226, 220, 204), (52, 92, 70)))):
        x0, y0, x1, y1 = put("bag_%d" % (k + 1), (256 + k * 48, 800, 304 + k * 48, 900))
        d.rectangle((x0, y0, x1, y1), fill=bg); d.line((x0, y0 + 14, x1, y0 + 14), fill=tuple(int(c * 0.72) for c in bg), width=2)
        d.rectangle((x0 + 6, y0 + 26, x1 - 6, y1 - 12), fill=(236, 228, 208)); d.ellipse((x0 + 17, y0 + 30, x0 + 31, y0 + 44), fill=(56, 34, 22) if k < 2 else fg)
        text_center(d, (x0 + 8, y0 + 46, x1 - 8, y0 + 62), t, SERIF_B, (56, 34, 22) if k < 2 else fg); text_center(d, (x0 + 12, y0 + 64, x1 - 12, y0 + 76), g, SANS_B, (90, 70, 50)); d.rectangle((x0 + 12, y0 + 80, x1 - 12, y0 + 82), fill=red)
    x0, y0, x1, y1 = put("tin_label", (256, 904, 400, 1000))
    d.rectangle((x0, y0, x1, y1), fill=(38, 72, 60)); d.rectangle((x0, y0 + 6, x1, y0 + 10), fill=(196, 160, 88)); d.rectangle((x0, y1 - 10, x1, y1 - 6), fill=(196, 160, 88))
    d.rectangle((x0 + 38, y0 + 18, x1 - 38, y1 - 18), fill=(232, 222, 196)); text_center(d, (x0 + 44, y0 + 22, x1 - 44, y0 + 54), "狭山紅茶", SERIF_B, (38, 72, 60)); text_center(d, (x0 + 50, y0 + 56, x1 - 50, y0 + 74), "100g", SANS_B, (90, 70, 50))
    x0, y0, x1, y1 = put("mat", (0, 768, 256, 1024))
    d.rectangle((x0, y0, x1, y1), fill=(40, 40, 40))
    for i in range(8):
        for k in range(8):
            cx, cy = x0 + 16 + i * 32, y0 + 16 + k * 32
            d.ellipse((cx - 12, cy - 12, cx + 12, cy + 12), fill=(92, 92, 90), outline=(64, 64, 64), width=2)


def allergen_table(d, x0, y0):
    """Review FR 14-6: full food names, full head words written downwards, real marks (was cut to five letters / one letter with marks
    from a formula). Same 256 x 362 cell, so the stand's UVs stay. No text box may touch another one (checked here)."""
    boxes = []

    def put(xy, t, f, anchor):
        d.text(xy, t, font=f, fill=(30, 30, 30), anchor=anchor)
        b = d.textbbox(xy, t, font=f, anchor=anchor)
        for o, ot in boxes:
            assert b[0] >= o[2] or b[2] <= o[0] or b[1] >= o[3] or b[3] <= o[1], "allergen table: %s overlaps %s" % (t, ot)
        assert x0 <= b[0] and b[2] <= x0 + 256 and y0 <= b[1] and b[3] <= y0 + 362, "allergen table: %s leaves the cell" % t
        boxes.append((b, t))
    cx0, step, top, row = x0 + 116, 18, y0 + 88, 32
    for j, word in enumerate(ALLERGENS):
        for k, ch in enumerate(word):                                          # tategaki heads, standing on the head line
            put((cx0 + j * step, top - 8 - 13 * (len(word) - 1 - k)), ch, font(SANS_B, 11), "mm")
    d.line((x0 + 4, top, x0 + 252, top), fill=(90, 90, 90), width=1)
    for i, (food, has) in enumerate(ALLERGY_FOOD):
        yy = top + i * row
        put((x0 + 8, yy + row / 2), food, font(SANS_R, 13), "lm")
        for j, word in enumerate(ALLERGENS):
            put((cx0 + j * step, yy + row / 2), "●" if word in has.split() else "－", font(SANS_R, 13), "mm")
        d.line((x0 + 4, yy + row, x0 + 252, yy + row), fill=(160, 160, 160), width=1)


def register_screens(im, d, em, rng, W, H):
    """Review C2-B M2 / M4 / m5 (extra atlas, row y 1408): the staff POS screen (an order grid), the card-terminal screen, the two VFD
    displays (blue-green digits on black) and the queue-lane floor sticker. Screens and displays are drawn into colour AND emission
    (the materials IW_Cafe_ScreenPOS / IW_Cafe_DisplayVFD darken the colour and light the emission); the sticker is colour only.
    Generic invented UI, no real POS brand."""
    # --- POS order screen, 384 x 256 (the screen is 0.28 x 0.20 m)
    x0, y0 = 0, 1408
    sc = Image.new("RGB", (384, 256), (18, 24, 34)); ds = ImageDraw.Draw(sc)
    ds.rectangle((0, 0, 384, 26), fill=(40, 70, 110))
    ds.text((8, 4), "オーダー　テーブル 5", font=font(SANS_B, 16), fill=(235, 240, 245))
    ds.text((376, 4), "20:47", font=font(SANS_R, 16), fill=(235, 240, 245), anchor="ra")
    items = ["ブレンド", "アメリカン", "カフェラテ", "カプチーノ", "アイスコーヒー", "アイスラテ", "紅茶", "ソーダ",
             "トースト", "サンド", "ナポリタン", "ケーキ"]
    cols = [(150, 95, 60), (150, 95, 60), (120, 110, 70), (120, 110, 70), (60, 100, 150), (60, 100, 150), (150, 70, 90),
            (60, 140, 110), (170, 130, 60), (170, 130, 60), (170, 80, 60), (140, 90, 130)]
    for k, (t, c) in enumerate(zip(items, cols)):
        cx, cy = 6 + (k % 4) * 58, 34 + (k // 4) * 56
        ds.rectangle((cx, cy, cx + 54, cy + 50), fill=c)
        text_center(ds, (cx + 3, cy + 14, cx + 51, cy + 36), t, SANS_B, (250, 250, 250), 14)
    ds.rectangle((240, 32, 380, 220), fill=(235, 238, 240))                            # order list
    for j, (t, pr) in enumerate((("ブレンド", "480"), ("ナポリタン", "980"), ("ソーダ", "650"))):
        ds.text((246, 40 + j * 24), t, font=font(SANS_R, 14), fill=(30, 30, 30))
        ds.text((374, 40 + j * 24), pr, font=font(SANS_R, 14), fill=(30, 30, 30), anchor="ra")
    ds.line((246, 180, 374, 180), fill=(120, 120, 120), width=1)
    ds.text((246, 188), "合計", font=font(SANS_B, 16), fill=(30, 30, 30))
    ds.text((374, 188), "¥2,110", font=font(SANS_B, 16), fill=(30, 30, 30), anchor="ra")
    ds.rectangle((240, 226, 380, 252), fill=(60, 150, 90))
    text_center(ds, (244, 228, 376, 250), "会計", SANS_B, (250, 250, 250), 18)
    ds.rectangle((6, 204, 234, 252), fill=(55, 60, 70))
    text_center(ds, (10, 206, 230, 250), "取消　　保留　　小計", SANS_B, (220, 225, 230), 18)
    im.paste(sc, (x0, y0)); em.paste(sc, (x0, y0))
    cell("extra", "pos", (x0, y0, 384, 256), (W, H))
    # --- card-terminal screen, 128 x 96
    x0, y0 = 640, 1408
    ct = Image.new("RGB", (128, 96), (20, 30, 40)); dt = ImageDraw.Draw(ct)
    dt.rounded_rectangle((44, 10, 84, 40), radius=5, outline=(200, 220, 240), width=3)
    for r in (8, 14, 20):
        dt.arc((64 - r, 25 - r, 64 + r, 25 + r), 300, 60, fill=(200, 220, 240), width=2)
    text_center(dt, (4, 50, 124, 70), "タッチしてください", SANS_B, (230, 235, 240), 14)
    text_center(dt, (4, 72, 124, 92), "¥2,110", SANS_B, (230, 235, 240), 18)
    im.paste(ct, (x0, y0)); em.paste(ct, (x0, y0))
    cell("extra", "card_screen", (x0, y0, 128, 96), (W, H))
    # --- VFD displays: blue-green dot-matrix look, 256 x 96 (customer pole) and 256 x 128 (change machine)
    def vfd(w, h, lines):
        v = Image.new("RGB", (w, h), (4, 8, 7)); dv = ImageDraw.Draw(v)
        for yy in range(2, h, 4):                                                      # faint dot raster of an unlit grid
            for xx in range(2, w, 4):
                dv.point((xx, yy), fill=(10, 24, 20))
        lh = h / len(lines)
        for j, (left, right) in enumerate(lines):
            f = font(SANS_B, int(lh * 0.5))
            if left:
                dv.text((10, (j + 0.5) * lh), left, font=f, fill=(120, 255, 220), anchor="lm")
            if right:
                dv.text((w - 10, (j + 0.5) * lh), right, font=f, fill=(120, 255, 220), anchor="rm")
        return v
    x0, y0 = 384, 1408
    v = vfd(256, 96, [("ご注文", ""), ("合計", "¥2,110")])
    im.paste(v, (x0, y0)); em.paste(v, (x0, y0))
    cell("extra", "vfd_customer", (x0, y0, 256, 96), (W, H))
    x0, y0 = 384, 1504
    v = vfd(256, 128, [("お預り", "¥3,000"), ("お釣り", "¥890")])
    im.paste(v, (x0, y0)); em.paste(v, (x0, y0))
    cell("extra", "vfd_change", (x0, y0, 256, 128), (W, H))
    # --- queue-lane floor sticker (m5), 256 x 256: a cream disc with a brown arrow pointing up (= towards the pick-up), on the
    # floor's grey so the square cell edge disappears on the tile
    x0, y0 = 768, 1408
    d.rectangle((x0, y0, x0 + 256, y0 + 256), fill=(188, 188, 186))
    d.ellipse((x0 + 8, y0 + 8, x0 + 248, y0 + 248), fill=(236, 226, 200), outline=(120, 80, 50), width=6)
    d.polygon([(x0 + 128, y0 + 28), (x0 + 190, y0 + 100), (x0 + 150, y0 + 100), (x0 + 150, y0 + 160), (x0 + 106, y0 + 160),
               (x0 + 106, y0 + 100), (x0 + 66, y0 + 100)], fill=(120, 70, 40))
    text_center(d, (x0 + 40, y0 + 170, x0 + 216, y0 + 214), "お並びください", SANS_B, (120, 70, 40), 30)
    cell("extra", "queue_arrow", (x0, y0, 256, 256), (W, H))


def main():
    check_year()
    mosaic(); extra_atlas()
    tile_grey(); anti_slip(); checker(); woods(); brick_tile(); stones(); metals(); work_steel(); white_tile(); wall_paint(); small_atlas(); fabrics(); stained_glass(); misc_surfaces()
    signs_atlas(); vinyl_atlas(); menu_atlas(); paper_atlas()
    p = os.path.join(TEX, "Cafe_Signs", "Cafe_Atlas_index.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(INDEX, f, indent=1, sort_keys=True, ensure_ascii=False)
        f.write("\n")
    log("index", os.path.relpath(p, REPO), sum(len(v) for v in INDEX.values()), "cells")


if __name__ == "__main__":
    main()
