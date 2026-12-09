"""nature_textures.py - procedural, own textures for the nature owner (WORLD.md, W§3.5, W§6). Deterministic (fixed seeds).

Run:  /home/user/bpyvenv/bin/python Tools/world/textures/nature_textures.py
Writes Assets/Iwatsuki/Art/Textures/Nature_<Name>/Nature_<Name>_Color.png (RGBA for the cutout atlases).

Atlases (2 x 2 quadrants of 512 px, UV rects in nature_lib.QUAD):
  Nature_LeafAtlas   q0 broadleaf cluster (zelkova/oak/camphor/cherry), q1 juniper scale foliage, q2 pine needle tufts,
                     q3 ginkgo fan leaves (green, mid-August, W§1)
  Nature_PlantAtlas  q0 grass blades, q1 weeds (foxtail, broad weeds, small flowers), q2 bamboo leaf spray, q3 willow strands
Tileable: Nature_Bark, Nature_BambooCulm, Nature_FoliageDense, Nature_LeafLitter, Nature_Soil, Nature_DirtGrass, Nature_Stone,
          Nature_RetainingWall (4 m x 4 m, top of the wall = top of the image: rain streaks start there, W§3.5)
Single:   Nature_MorningGlory (vine strip 256 x 1024, cutout), Nature_Plaque (bronze plate with 愛宕神社, allowed real name W§5a / WORLD.md)
"""
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = os.path.join(REPO, "Assets", "Iwatsuki", "Art", "Textures")
FONT_SERIF = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"


def out_path(name):
    d = os.path.join(OUT, "Nature_" + name)
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, "Nature_%s_Color.png" % name)


def save_rgb(arr, name):
    a = np.clip(arr * 255.0 + 0.5, 0, 255).astype(np.uint8)
    Image.fromarray(a, "RGB").save(out_path(name), optimize=False)
    print("[nature-tex]", name, a.shape)


def save_rgba(img, name):
    img.save(out_path(name), optimize=False)
    print("[nature-tex]", name, img.size)


# ---------------------------------------------------------------- noise helpers (tileable)

def tile_noise(rng, size, cells):
    """Tileable value noise in [0,1]: random grid `cells` x `cells`, bicubic-ish (smoothstep) interpolation, wraps."""
    g = rng.random((cells, cells))
    x = np.arange(size) * cells / size
    i0 = np.floor(x).astype(int)
    f = x - i0
    f = f * f * (3 - 2 * f)
    i1 = (i0 + 1) % cells
    i0 = i0 % cells
    a = g[np.ix_(i0, i0)]
    b = g[np.ix_(i0, i1)]
    c = g[np.ix_(i1, i0)]
    d = g[np.ix_(i1, i1)]
    fy = f[:, None]
    fx = f[None, :]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def fbm(rng, size, base=4, octaves=5, gain=0.5):
    acc = np.zeros((size, size))
    amp, tot = 1.0, 0.0
    cells = base
    for _ in range(octaves):
        if cells > size:
            break
        acc += amp * tile_noise(rng, size, cells)
        tot += amp
        amp *= gain
        cells *= 2
    return acc / tot


def lerp3(a, b, t):
    a = np.array(a, float)
    b = np.array(b, float)
    return a[None, None, :] * (1 - t[..., None]) + b[None, None, :] * t[..., None]


# ---------------------------------------------------------------- cutout helpers

def finish_cutout(img_big, size):
    """Downsample a supersampled RGBA drawing, then bleed colour into transparent texels (no dark fringes in mips)."""
    img = img_big.resize((size, size), Image.LANCZOS)
    a = np.asarray(img).astype(np.float32) / 255.0
    rgb, al = a[..., :3], a[..., 3:4]
    pre = Image.fromarray(np.clip(rgb * al * 255, 0, 255).astype(np.uint8))
    alim = Image.fromarray(np.clip(al[..., 0] * 255, 0, 255).astype(np.uint8))
    filled = al >= 0.02
    for rad in (4, 16, 48):
        pb = np.asarray(pre.filter(ImageFilter.GaussianBlur(rad))).astype(np.float32) / 255.0
        ab = np.asarray(alim.filter(ImageFilter.GaussianBlur(rad))).astype(np.float32)[..., None] / 255.0
        fill = pb / np.maximum(ab, 1e-4)
        mask = (~filled) & (ab > 0.002)
        rgb = np.where(mask, fill, rgb)
        filled = filled | mask
    rgb = np.clip(rgb, 0, 1)
    out = np.concatenate([rgb, a[..., 3:4]], axis=2)
    return Image.fromarray(np.clip(out * 255 + 0.5, 0, 255).astype(np.uint8), "RGBA")


def jitter_col(rng, base, var=0.05, dark=1.0):
    return tuple(int(255 * max(0, min(1, (c + rng.uniform(-var, var)) * dark))) for c in base)


def leaf_poly(cx, cy, length, width, ang, pts=8, tip=1.0):
    """Pointed leaf outline (lanceolate/ovate), base at (cx, cy) pointing along ang (radians, image coords)."""
    out = []
    ca, sa = math.cos(ang), math.sin(ang)
    for k in range(pts + 1):
        t = k / pts
        w = width * math.sin(math.pi * t) ** tip * (1.0 - 0.3 * t)
        out.append((t * length, w * 0.5))
    for k in range(pts, -1, -1):
        t = k / pts
        w = width * math.sin(math.pi * t) ** tip * (1.0 - 0.3 * t)
        out.append((t * length, -w * 0.5))
    return [(cx + x * ca - y * sa, cy + x * sa + y * ca) for x, y in out]


# ---------------------------------------------------------------- atlas quadrants (drawn at 2x, 1024 px each)

Q = 1024  # supersampled quadrant size


def q_broadleaf(rng):
    im = Image.new("RGBA", (Q, Q), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx, cy = Q * 0.5, Q * 0.52
    # twigs
    for k in range(7):
        a = -math.pi / 2 + rng.uniform(-1.3, 1.3)
        L = rng.uniform(0.25, 0.42) * Q
        d.line([(cx, Q * 0.95), (cx + math.cos(a) * L, cy + math.sin(a) * L)], fill=(58, 46, 34, 255), width=7)
    base = (0.22, 0.30, 0.12)
    for k in range(430):
        r = Q * 0.43 * math.sqrt(rng.random())
        t = rng.random() * 2 * math.pi
        x, y = cx + r * math.cos(t), cy + r * math.sin(t) * 0.92
        dark = 0.62 + 0.5 * (1 - (y / Q)) * 0.6 + rng.uniform(-0.08, 0.08)  # lit from above
        L = rng.uniform(0.07, 0.10) * Q
        poly = leaf_poly(x, y, L, L * 0.48, rng.uniform(0, 2 * math.pi), tip=0.8)
        d.polygon(poly, fill=jitter_col(rng, base, 0.05, dark) + (255,))
        # midrib
        d.line(poly[0:1] + poly[8:9], fill=jitter_col(rng, base, 0.03, dark * 0.75) + (255,), width=2)
    return im


def q_juniper(rng):
    im = Image.new("RGBA", (Q, Q), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    base = (0.20, 0.31, 0.13)
    # several flame-shaped twisted tufts rising from the bottom
    for tuft in range(15):
        bx = rng.uniform(0.15, 0.85) * Q
        by = rng.uniform(0.8, 0.97) * Q
        h = rng.uniform(0.55, 0.9) * Q
        twist = rng.uniform(-0.25, 0.25)
        for k in range(420):
            t = rng.random()
            w = (1 - t) ** 0.7 * Q * 0.13
            x = bx + math.sin(t * 5 + twist * 9) * Q * 0.04 + rng.uniform(-w, w) + twist * t * Q * 0.3
            y = by - t * h
            dark = 0.65 + 0.45 * t + rng.uniform(-0.1, 0.1)
            L = rng.uniform(0.03, 0.05) * Q
            a = -math.pi / 2 + rng.uniform(-0.7, 0.7)
            d.polygon(leaf_poly(x, y, L, L * 0.7, a, pts=5, tip=0.6), fill=jitter_col(rng, base, 0.04, dark) + (255,))
    return im


def q_pine(rng):
    im = Image.new("RGBA", (Q, Q), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    base = (0.15, 0.23, 0.11)
    for tuft in range(48):
        r = Q * 0.40 * math.sqrt(rng.random())
        t = rng.random() * 2 * math.pi
        x, y = Q * 0.5 + r * math.cos(t), Q * 0.55 + r * math.sin(t) * 0.7
        n = 60
        for k in range(n):
            a = -math.pi / 2 + rng.uniform(-1.4, 1.4)
            L = rng.uniform(0.06, 0.11) * Q
            dark = 0.7 + 0.4 * (1 - y / Q) + rng.uniform(-0.1, 0.1)
            d.line([(x, y), (x + math.cos(a) * L, y + math.sin(a) * L)], fill=jitter_col(rng, base, 0.04, dark) + (255,), width=4)
        d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=(70, 55, 40, 255))
    return im


def q_ginkgo(rng):
    im = Image.new("RGBA", (Q, Q), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    base = (0.33, 0.42, 0.14)
    cx, cy = Q * 0.5, Q * 0.52
    for k in range(260):
        r = Q * 0.42 * math.sqrt(rng.random())
        t = rng.random() * 2 * math.pi
        x, y = cx + r * math.cos(t), cy + r * math.sin(t) * 0.9
        a = rng.uniform(0, 2 * math.pi)
        R = rng.uniform(0.05, 0.075) * Q
        dark = 0.6 + 0.45 * (1 - y / Q) + rng.uniform(-0.1, 0.1)
        col = jitter_col(rng, base, 0.05, dark) + (255,)
        # fan: sector of a circle, notch in the middle
        pts = [(x, y)]
        for j in range(13):
            s = a - 0.8 + 1.6 * j / 12
            rr = R * (0.82 if j == 6 else 1.0)
            pts.append((x + math.cos(s) * rr, y + math.sin(s) * rr))
        d.polygon(pts, fill=col)
        d.line([(x, y), (x - math.cos(a) * R * 0.6, y - math.sin(a) * R * 0.6)], fill=col, width=3)
    return im


def q_grass(rng, dry=0.0):
    im = Image.new("RGBA", (Q, Q), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for k in range(230):
        x0 = rng.uniform(0.05, 0.95) * Q
        h = rng.uniform(0.35, 0.97) * Q
        lean = rng.uniform(-0.22, 0.22) * h
        w = rng.uniform(7, 15)
        g = rng.random()
        if g < 0.15 + dry:
            base = (0.42, 0.40, 0.22)
        elif g < 0.5:
            base = (0.24, 0.34, 0.12)
        else:
            base = (0.30, 0.40, 0.15)
        col = jitter_col(rng, base, 0.05, rng.uniform(0.75, 1.1)) + (255,)
        pts_l, pts_r = [], []
        for j in range(9):
            t = j / 8
            x = x0 + lean * t * t
            y = Q - 1 - h * t
            ww = w * (1 - t) + 1
            pts_l.append((x - ww / 2, y))
            pts_r.append((x + ww / 2, y))
        d.polygon(pts_l + pts_r[::-1], fill=col)
    return im


def q_weeds(rng):
    im = q_grass(rng, dry=0.1)
    d = ImageDraw.Draw(im)
    # broad weed leaves at the bottom (plantain / mugwort-like)
    for k in range(40):
        x = rng.uniform(0.08, 0.92) * Q
        y = Q - rng.uniform(0.0, 0.25) * Q
        L = rng.uniform(0.08, 0.16) * Q
        a = -math.pi / 2 + rng.uniform(-1.2, 1.2)
        d.polygon(leaf_poly(x, y, L, L * 0.45, a), fill=jitter_col(rng, (0.22, 0.31, 0.12), 0.05, rng.uniform(0.7, 1.0)) + (255,))
    # foxtail seed heads on stalks
    for k in range(18):
        x0 = rng.uniform(0.1, 0.9) * Q
        h = rng.uniform(0.6, 0.95) * Q
        lean = rng.uniform(-0.15, 0.15) * Q
        tip = (x0 + lean, Q - h)
        d.line([(x0, Q - 1), tip], fill=(96, 104, 52, 255), width=4)
        ang = math.atan2(-h, lean)
        d.polygon(leaf_poly(tip[0], tip[1], 0.09 * Q, 0.028 * Q, ang + math.pi, tip=0.5), fill=jitter_col(rng, (0.55, 0.52, 0.30), 0.05) + (255,))
    # a few small flowers (white fleabane, yellow)
    for k in range(22):
        x = rng.uniform(0.1, 0.9) * Q
        y = Q - rng.uniform(0.3, 0.75) * Q
        c = (225, 222, 205, 255) if rng.random() < 0.6 else (210, 180, 60, 255)
        d.line([(x, y), (x + rng.uniform(-20, 20), Q - 1)], fill=(80, 96, 44, 255), width=3)
        d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=c)
        d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(200, 170, 40, 255))
    return im


def q_bamboo(rng):
    im = Image.new("RGBA", (Q, Q), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    base = (0.30, 0.40, 0.15)
    # a few twigs from the upper-left edge, drooping lanceolate leaves
    for tw in range(11):
        x0, y0 = rng.uniform(0.1, 0.9) * Q, rng.uniform(0.05, 0.45) * Q
        a0 = rng.uniform(0.2, 1.2) * (1 if rng.random() < 0.5 else -1) + math.pi / 2
        L = rng.uniform(0.3, 0.5) * Q
        x1, y1 = x0 + math.cos(a0) * L * 0.4, y0 + abs(math.sin(a0)) * L * 0.4
        d.line([(x0, y0), (x1, y1)], fill=(100, 110, 60, 255), width=4)
        for k in range(18):
            t = rng.random()
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            a = math.pi / 2 + rng.uniform(-1.0, 1.0)
            LL = rng.uniform(0.13, 0.22) * Q
            dark = rng.uniform(0.7, 1.1)
            d.polygon(leaf_poly(x, y, LL, LL * 0.16, a, tip=0.7), fill=jitter_col(rng, base, 0.05, dark) + (255,))
    return im


def q_willow(rng):
    im = Image.new("RGBA", (Q, Q), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    base = (0.34, 0.44, 0.18)
    for s in range(26):
        x0 = rng.uniform(0.04, 0.96) * Q
        sway = rng.uniform(-0.05, 0.05) * Q
        length = rng.uniform(0.7, 1.0) * Q
        prev = (x0, 0)
        for j in range(1, 21):
            t = j / 20
            p = (x0 + sway * t * t, t * length)
            d.line([prev, p], fill=(110, 105, 60, 255), width=3)
            prev = p
        for k in range(34):
            t = rng.random()
            x, y = x0 + sway * t * t, t * length
            a = math.pi / 2 + rng.uniform(-0.6, 0.6)
            LL = rng.uniform(0.04, 0.07) * Q
            d.polygon(leaf_poly(x, y, LL, LL * 0.22, a, tip=0.7), fill=jitter_col(rng, base, 0.05, rng.uniform(0.75, 1.1)) + (255,))
    return im


def atlas(name, makers, seed):
    big = Image.new("RGBA", (2 * Q, 2 * Q), (0, 0, 0, 0))
    for qi, mk in enumerate(makers):
        rng = random.Random("%s:%d" % (seed, qi))
        tile = mk(rng)
        big.paste(tile, ((qi % 2) * Q, (qi // 2) * Q), tile)
    save_rgba(finish_cutout(big, 1024), name)


# ---------------------------------------------------------------- morning glory strip (cutout, 256 x 1024: vine runs bottom -> top)

def morning_glory():
    rng = random.Random("nature:morningglory")
    W, H = 512, 2048
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for vine in range(2):
        ph = rng.uniform(0, 6)
        prev = None
        pts = []
        for j in range(60):
            t = j / 59
            x = W * 0.5 + math.sin(t * 18 + ph) * W * 0.18
            y = H - t * H
            pts.append((x, y))
            if prev:
                d.line([prev, (x, y)], fill=(70, 95, 40, 255), width=6)
            prev = (x, y)
        for k in range(16):
            x, y = pts[rng.randrange(2, 58)]
            a = rng.uniform(0, 2 * math.pi)
            R = rng.uniform(40, 70)
            col = jitter_col(rng, (0.24, 0.36, 0.13), 0.05, rng.uniform(0.75, 1.1)) + (255,)
            # heart leaf: two lobes + tip
            ca, sa = math.cos(a), math.sin(a)
            heart = []
            for j in range(24):
                s = 2 * math.pi * j / 24
                hx = 16 * math.sin(s) ** 3
                hy = 13 * math.cos(s) - 5 * math.cos(2 * s) - 2 * math.cos(3 * s) - math.cos(4 * s)
                hx, hy = hx * R / 17, -hy * R / 17
                heart.append((x + hx * ca - hy * sa, y + hx * sa + hy * ca))
            d.polygon(heart, fill=col)
        for k in range(5):
            x, y = pts[rng.randrange(4, 56)]
            R = rng.uniform(34, 46)
            c = (88, 70, 170, 255) if rng.random() < 0.6 else (150, 60, 150, 255)
            d.ellipse([x - R, y - R, x + R, y + R], fill=c)
            d.ellipse([x - R * 0.35, y - R * 0.35, x + R * 0.35, y + R * 0.35], fill=(232, 228, 236, 255))
    img = im.resize((W // 2, H // 2), Image.LANCZOS)
    a = np.asarray(img).astype(np.float32) / 255
    # simple bleed for this strip
    rgb = a[..., :3]
    al = a[..., 3:4]
    mean = (rgb * al).sum((0, 1)) / max(al.sum(), 1)
    rgb = np.where(al < 0.02, mean[None, None, :], rgb)
    out = np.concatenate([rgb, al], 2)
    save_rgba(Image.fromarray(np.clip(out * 255 + 0.5, 0, 255).astype(np.uint8), "RGBA"), "MorningGlory")


# ---------------------------------------------------------------- tileable surfaces

def bark():
    rng = np.random.default_rng(101)
    S = 512
    n = fbm(rng, S, 4, 5)
    # vertical fissures: noise stretched along v (columns)
    fiss = np.abs(np.sin((np.arange(S)[None, :] / S * 14 + fbm(rng, S, 4, 3) * 3) * math.pi))
    v = 0.55 + 0.35 * (n - 0.5) * 2 * 0.5 + 0.1 - 0.22 * np.clip((0.22 - fiss) / 0.22, 0, 1)
    col = lerp3((0.14, 0.12, 0.10), (0.36, 0.33, 0.29), np.clip(v, 0, 1))
    save_rgb(col, "Bark")


def bamboo_culm():
    rng = np.random.default_rng(102)
    S = 256
    n = fbm(rng, S, 4, 4)
    y = np.arange(S)[:, None] / S
    node = np.exp(-((y - 0.5) * 60) ** 2)
    v = 0.6 + 0.25 * n
    col = lerp3((0.20, 0.27, 0.10), (0.45, 0.50, 0.22), np.clip(v, 0, 1))
    col = col * (1 - 0.45 * node[..., None]) + np.array([0.5, 0.48, 0.3])[None, None, :] * 0.25 * node[..., None]
    save_rgb(np.clip(col, 0, 1) * np.ones((S, S, 1)), "BambooCulm")


def foliage_dense():
    """Opaque, tileable leaf mass for the inner crown cores (seen only through gaps)."""
    rng = random.Random("nature:foliagedense")
    S = 1024
    im = Image.new("RGB", (S, S), (22, 32, 14))
    d = ImageDraw.Draw(im)
    for k in range(2600):
        x, y = rng.random() * S, rng.random() * S
        L = rng.uniform(20, 40)
        col = jitter_col(rng, (0.17, 0.24, 0.10), 0.04, rng.uniform(0.55, 1.05))
        for ox in (-S, 0, S):
            for oy in (-S, 0, S):
                if -60 < x + ox < S + 60 and -60 < y + oy < S + 60:
                    d.polygon(leaf_poly(x + ox, y + oy, L, L * 0.5, rng.uniform(0, 6.3)), fill=col)
    im = im.resize((512, 512), Image.LANCZOS)
    save_rgb(np.asarray(im).astype(np.float32) / 255, "FoliageDense")


def leaf_litter():
    rng = random.Random("nature:litter")
    nrng = np.random.default_rng(103)
    S = 2048
    n = fbm(nrng, S // 2, 4, 6)
    base = lerp3((0.12, 0.09, 0.06), (0.28, 0.22, 0.15), n)
    im = Image.fromarray(np.clip(base * 255, 0, 255).astype(np.uint8)).resize((S, S), Image.BILINEAR)
    d = ImageDraw.Draw(im)
    pal = [(0.36, 0.26, 0.14), (0.42, 0.33, 0.17), (0.25, 0.18, 0.11), (0.30, 0.30, 0.15), (0.48, 0.38, 0.20)]
    for k in range(5200):
        x, y = rng.random() * S, rng.random() * S
        L = rng.uniform(22, 60)
        col = jitter_col(rng, rng.choice(pal), 0.04, rng.uniform(0.6, 1.05))
        a = rng.uniform(0, 6.3)
        for ox in (-S, 0, S):
            for oy in (-S, 0, S):
                if -80 < x + ox < S + 80 and -80 < y + oy < S + 80:
                    d.polygon(leaf_poly(x + ox, y + oy, L, L * 0.5, a), fill=col)
    for k in range(260):  # twigs
        x, y = rng.random() * S, rng.random() * S
        a = rng.uniform(0, 6.3)
        L = rng.uniform(40, 140)
        d.line([(x, y), (x + math.cos(a) * L, y + math.sin(a) * L)], fill=(52, 40, 28), width=5)
    im = im.resize((1024, 1024), Image.LANCZOS)
    save_rgb(np.asarray(im).astype(np.float32) / 255, "LeafLitter")


def soil():
    rng = np.random.default_rng(104)
    S = 1024
    n = fbm(rng, S, 8, 6)
    clods = tile_noise(rng, S, 128)
    v = 0.45 * n + 0.55 * clods
    col = lerp3((0.13, 0.10, 0.07), (0.34, 0.27, 0.19), np.clip(v, 0, 1))
    spots = tile_noise(rng, S, 256) > 0.93
    col[spots] = col[spots] * 0.6
    save_rgb(col, "Soil")


def dirt_grass():
    """Weedy waste-ground: patches of tired grass on bare compacted dirt and gravel (empty lots, W§3.2 / W§6)."""
    rng = np.random.default_rng(105)
    S = 1024
    patch = fbm(rng, S, 4, 5)
    fine = tile_noise(rng, S, 256)
    finer = tile_noise(rng, S, 512)
    dirt = lerp3((0.22, 0.19, 0.15), (0.40, 0.36, 0.30), np.clip(0.5 * fbm(rng, S, 16, 4) + 0.5 * finer, 0, 1))
    grass = lerp3((0.16, 0.22, 0.09), (0.36, 0.40, 0.17), np.clip(0.4 * fine + 0.6 * finer, 0, 1))
    m = np.clip((patch - 0.42) * 6, 0, 1)[..., None]
    col = dirt * (1 - m) + grass * m
    save_rgb(col, "DirtGrass")


def stone():
    rng = np.random.default_rng(106)
    S = 512
    n = fbm(rng, S, 4, 5)
    sp = tile_noise(rng, S, 256)
    v = 0.6 + 0.2 * n + 0.25 * (sp - 0.5)
    col = lerp3((0.30, 0.30, 0.29), (0.62, 0.61, 0.58), np.clip(v, 0, 1))
    dark = tile_noise(rng, S, 128) > 0.9
    col[dark] *= 0.7
    save_rgb(col, "Stone")


def retaining_wall():
    """Grey cast concrete, 4 m x 4 m (u wraps). Form-tie holes on a 0.6 x 0.6 m grid, weep pipes every 2 m at 0.9 m,
    rain streaks running down from the top edge and from each weep pipe, dark damp band at the foot (W§3.5 [V])."""
    rng = np.random.default_rng(107)
    S = 1024  # 1 px = 3.9 mm
    px = S / 4.0
    n = fbm(rng, S, 8, 6)
    base = 0.66 + 0.10 * (n - 0.5)
    y = np.arange(S)[:, None] / S  # 0 = top row of the image = top of the wall
    # vertical streaks: column noise, strongest near the top, fading downwards
    cols = np.zeros(S)
    for f, a in ((8, 0.5), (32, 0.35), (128, 0.25)):
        g = rng.random(f)
        xi = np.arange(S) * f / S
        i0 = np.floor(xi).astype(int) % f
        fr = xi - np.floor(xi)
        cols += a * (g[i0] * (1 - fr) + g[(i0 + 1) % f] * fr)
    cols = cols / 1.1
    streak_len = 0.25 + 0.75 * np.clip(cols, 0, 1)  # how far each column's streak runs down
    streak = np.clip(1.0 - y / streak_len[None, :], 0, 1) ** 1.5 * np.clip((cols[None, :] - 0.35) * 2.2, 0, 1)
    v = base - 0.30 * streak
    # weep pipes (every 2 m, 0.9 m above the foot -> 3.8 - 0.9 = 2.9 m below the top) with dark runs below
    for k in range(2):
        cx = int((k * 2.0 + 1.0) * px)
        cy = int((4.0 - 1.1) * px)  # 0.9 m above the foot (foot at 3.8 m below the top + 0.2 m slack)
        yy, xx = np.ogrid[:S, :S]
        dx = (xx - cx + S // 2) % S - S // 2
        run = (np.abs(dx) < 10 + (yy - cy) * 0.02) & (yy > cy) & (yy < cy + 0.9 * px)
        v = np.where(run, v - 0.18 * (1 - (yy - cy) / (0.9 * px)), v)
        hole = dx ** 2 + (yy - cy) ** 2 < 11 ** 2
        v = np.where(hole, 0.12, v)
    # form-tie holes
    for gx in np.arange(0.3, 4.0, 0.6):
        for gy in np.arange(0.4, 4.0, 0.6):
            cx, cy = int(gx * px), int(gy * px)
            yy, xx = np.ogrid[max(cy - 6, 0):cy + 6, max(cx - 6, 0):cx + 6]
            m = (xx - cx) ** 2 + (yy - cy) ** 2 < 4.5 ** 2
            v[max(cy - 6, 0):cy + 6, max(cx - 6, 0):cx + 6] -= 0.12 * m
    # horizontal lift line and the vertical expansion joint at u = 0
    v[int(1.9 * px):int(1.9 * px) + 2, :] -= 0.05
    v[:, 0:3] -= 0.2
    # damp, mossy foot (bottom 0.35 m of a 3.8 m wall starting 0.2 m below v=0 -> rows near the bottom)
    foot = np.clip((y - (1 - 0.45 / 4)) * 4 / 0.45, 0, 1)
    v = v - 0.22 * foot * (0.6 + 0.4 * n)
    tint = np.stack([v * 0.98, v * 0.99, v * 0.96], -1)
    moss = foot[..., None] * np.array([-0.02, 0.02, -0.03])[None, None, :] * (n[..., None] > 0.5)
    save_rgb(np.clip(tint + moss, 0, 1), "RetainingWall")


def plaque():
    """Small bronze plaque (W§3.5 [V]): raised border, the shrine name (real public name, allowed W§5a), then
    illegible raised line texture standing in for the text (our own; no real inscription copied)."""
    W, H = 512, 384
    im = Image.new("RGB", (W, H), (72, 58, 36))
    d = ImageDraw.Draw(im)
    d.rectangle([10, 10, W - 11, H - 11], outline=(128, 106, 66), width=8)
    try:
        f = ImageFont.truetype(FONT_SERIF, 66)
        d.text((W // 2, 82), "愛宕神社", font=f, fill=(140, 118, 74), anchor="mm")
    except Exception as e:  # font missing: plain plate
        print("[nature-tex] plaque font missing:", e)
    rng = random.Random("nature:plaque")
    y = 150
    while y < H - 40:
        x = 44
        while x < W - 60:
            w = rng.randint(10, 22)
            d.rectangle([x, y, x + w, y + 14], fill=(112, 94, 58))
            x += w + rng.randint(4, 9)
        y += 30
    a = np.asarray(im).astype(np.float32) / 255
    nrng = np.random.default_rng(108)
    n = tile_noise(nrng, 512, 32)[:H, :W]
    verd = np.clip((n - 0.6) * 3, 0, 1)[..., None]  # green-grey patina patches
    a = a * (1 - 0.5 * verd) + np.array([0.27, 0.33, 0.27])[None, None, :] * 0.5 * verd
    # power of two (review 2026-12-09): drawn at the plate's 4:3 aspect, stored 512 x 512; the plate's 0-1 UVs (0.45 x 0.34 m)
    # undo the vertical stretch, so the text keeps its true proportions on the wall
    img = Image.fromarray(np.clip(a * 255 + 0.5, 0, 255).astype(np.uint8)).resize((512, 512), Image.LANCZOS)
    save_rgb(np.asarray(img).astype(np.float32) / 255, "Plaque")


def main():
    atlas("LeafAtlas", [q_broadleaf, q_juniper, q_pine, q_ginkgo], "nature:leafatlas")
    atlas("PlantAtlas", [q_grass, q_weeds, q_bamboo, q_willow], "nature:plantatlas")
    morning_glory()
    bark()
    bamboo_culm()
    foliage_dense()
    leaf_litter()
    soil()
    dirt_grass()
    stone()
    retaining_wall()
    plaque()


if __name__ == "__main__":
    main()
