"""nature_textures.py - procedural, own textures for the nature owner (WORLD.md, W§3.5, W§6). Deterministic (fixed seeds).

Run:  /home/user/bpyvenv/bin/python Tools/world/textures/nature_textures.py
Writes Assets/Iwatsuki/Art/Textures/Nature_<Name>/Nature_<Name>_Color.png (RGBA for the cutout atlases).

Atlases (2 x 2 quadrants of 512 px, UV rects in nature_lib.QUAD):
  Nature_LeafAtlas   q0 broadleaf cluster (zelkova/oak/camphor/cherry), q1 two juniper flame tufts (half cells), q2 pine needle tufts,
                     q3 ginkgo fan leaves (green, mid-August, W§1)
  Nature_PlantAtlas  q0 grass blades, q1 weeds (foxtail, broad weeds, small flowers), q2 bamboo leaf spray, q3 willow strands
Tileable: Nature_Bark, Nature_BambooCulm, Nature_FoliageDense, Nature_LeafLitter, Nature_Soil, Nature_DirtGrass, Nature_Stone,
          Nature_RetainingWall (8 m x 4 m, top of the wall = top of the image: rain streaks start there, W§3.5)
Single:   Nature_MorningGlory (vine strip 256 x 1024, cutout), Nature_Plaque (bronze plate with 愛宕神社, allowed real name W§5a / WORLD.md)
"""
import math
import os
import random
import sys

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
    img = img_big.resize(size if isinstance(size, tuple) else (size, size), Image.LANCZOS)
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


# ---------------------------------------------------------------- atlas quadrants (U1 2026-12-09: drawn at Q px, stored at Q / 2 per quadrant)
# Leaf-cluster sprays with twigs and sky gaps (not leaf discs): crowns are built from clumps of these cards (nature_lib).

Q = 2048  # supersampled quadrant size (LeafAtlas / PlantAtlas stored 2048 x 2048, 1024 per quadrant)


def _shade(rng, base, y, x, dark_lo=0.55, depth=1.0):
    """Leaf tone: lit from above (image top), random lit / shaded leaves, `depth` < 1 for back-layer leaves."""
    lit = 0.70 + 0.45 * (1 - y / Q) + rng.uniform(-0.12, 0.12)
    if rng.random() < 0.18:
        lit *= 1.22            # leaves turned to the sky
    return jitter_col(rng, base, 0.04, max(dark_lo, lit * depth))


def _twig(d, pts, col, w0, w1):
    n = len(pts) - 1
    for i in range(n):
        w = int(round(w0 + (w1 - w0) * i / max(1, n - 1)))
        d.line([pts[i], pts[i + 1]], fill=col, width=max(1, w))


def _branch_pts(rng, x0, y0, ang, L, segs=6, wobble=0.18):
    pts = [(x0, y0)]
    a = ang
    for i in range(segs):
        a += rng.uniform(-wobble, wobble)
        x0 += math.cos(a) * L / segs
        y0 += math.sin(a) * L / segs
        pts.append((x0, y0))
    return pts


def _spray(d, rng, x0, y0, ang, L, depth, leaf, twig_col, w, layer):
    """Recursive twig spray: leaves alternate along every twig, side twigs fork off at 35-60 degrees."""
    pts = _branch_pts(rng, x0, y0, ang, L, segs=8)
    _twig(d, pts, twig_col, w, max(1, w * 0.45))
    n = len(pts)
    for i in range(1, n):
        x, y = pts[i]
        if depth > 0 and i in (2, 4, 6) and rng.random() < 0.8:
            side = 1 if (i // 2) % 2 else -1
            _spray(d, rng, x, y, ang + side * rng.uniform(0.55, 1.0), L * rng.uniform(0.4, 0.6), depth - 1, leaf, twig_col, w * 0.6, layer)
        if i >= 2 or depth == 0:
            px, py = pts[i - 1]
            for f in (0.5, 1.0):
                for side in (-1, 1):
                    if rng.random() < 0.85:
                        leaf(px + (x - px) * f, py + (y - py) * f, ang + side * rng.uniform(0.45, 1.1), layer)
    leaf(pts[-1][0], pts[-1][1], ang + rng.uniform(-0.2, 0.2), layer)


def q_broadleaf(rng):
    """Zelkova / cherry / camphor leaf spray: 5-7 twigs fanning up from the bottom centre, ovate leaves with midribs,
    two layers (back layer darker), irregular lobed outline with sky gaps."""
    im = Image.new("RGBA", (Q, Q), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    base = (0.22, 0.31, 0.12)

    def leaf(x, y, a, layer):
        if not (40 < x < Q - 40 and 40 < y < Q - 40):
            return
        L = rng.uniform(0.040, 0.058) * Q
        poly = leaf_poly(x, y, L, L * rng.uniform(0.42, 0.52), a, pts=7, tip=0.8)
        col = _shade(rng, base, y, x, depth=(0.62 if layer == 0 else 1.0))
        d.polygon(poly, fill=col + (255,))
        if layer:
            d.line([poly[0], poly[7]], fill=tuple(int(c * 0.78) for c in col) + (255,), width=3)
    for layer in (0, 1):
        k = rng.randint(4, 5) if layer else 4
        for s in range(k):
            a = -math.pi / 2 + (s - (k - 1) / 2) / max(1, k - 1) * 1.7 + rng.uniform(-0.2, 0.2)
            x0 = Q * 0.5 + rng.uniform(-0.06, 0.06) * Q
            L = rng.uniform(0.55, 0.72) * Q * (1 - 0.3 * abs(a + math.pi / 2))
            _spray(d, rng, x0, Q * 0.96, a, L, 2, leaf, (62, 50, 36), 12, layer)
    return im


def _flame(d, rng, base, cx, y0, h, w, twist, tone=1.0, sub=True, n=None):
    """One Kaizuka flame tongue rising from (cx, y0) (image y grows down) with height h and base width w: an S-twisting centre
    line, a lobed irregular outline (sprig lobes alternate left / right with the twist), scale sprigs drawn back to front,
    dark in the throat and along the centre, lit at the lobe edges and the curling tip; optional side tongues curling up."""
    ph = rng.uniform(0, 6.28)
    lob = [(rng.uniform(5.0, 9.0), rng.uniform(0, 6.28), rng.uniform(0.10, 0.22)) for _ in range(3)]

    def centre(t):
        return cx + w * (0.32 * math.sin(t * 3.0 * twist + ph) * (1 - 0.4 * t) + 0.42 * twist * t * t)

    def width(t):
        env = (1 - t) ** 0.7 * (0.55 + 0.45 * math.sin(math.pi * min(1.0, t * 2.6)))
        lobes = 1 + sum(a * math.sin(t * f * 6.28 / 3 + p_) for f, p_, a in lob)
        return w * 0.5 * env * max(0.35, lobes)
    if sub:     # side tongues first (behind the main one)
        for k in range(rng.randint(2, 3)):
            t0 = rng.uniform(0.12, 0.5)
            side = 1 if k % 2 == 0 else -1
            sx = centre(t0) + side * width(t0) * 0.7
            _flame(d, rng, base, sx, y0 - t0 * h, h * rng.uniform(0.35, 0.5), w * rng.uniform(0.45, 0.6),
                   twist * rng.uniform(0.6, 1.2) + side * 0.5, tone * 0.9, sub=False, n=int((n or 3000) * 0.35))
    n = n or 3000
    for k in range(n):
        t = rng.random() ** 0.8
        u = rng.gauss(0, 0.5)
        if abs(u) > 1.05:
            continue
        ww = width(t)
        c = centre(t)
        x = c + u * ww
        y = y0 - t * h
        edge = abs(u)                    # 0 centre .. 1 outline
        lit = (0.78 + 0.18 * t + 0.22 * edge ** 1.5 + rng.uniform(-0.1, 0.1)) * tone
        if (u > 0) == (math.sin(t * 9.0 * twist + ph) > 0):
            lit *= 1.12                  # the side of each lobe that faces up / out
        L = rng.uniform(0.012, 0.022) * Q * (1 - 0.3 * t)
        slope = (centre(min(1, t + 0.02)) - c) / max(1e-3, 0.02 * h)
        a = -math.pi / 2 + math.atan(slope) + u * 0.7 + rng.uniform(-0.3, 0.3)
        d.polygon(leaf_poly(x, y, L, L * 0.6, a, pts=4, tip=0.6), fill=jitter_col(rng, base, 0.035, lit) + (255,))


def q_juniper(rng):
    """Kaizuka juniper (U1 round 2, REVIEW_U1_1 Nature 1): two flame tufts side by side, each in a half-width cell
    (nature_lib.JUNIPER_TUFT rects): a twisting tongue with irregular lobed outline and 2-3 side tongues, dark throat and
    centre, lit lobe edges. The column is built of crossed, bent cards of these (nature_lib.tree_juniper)."""
    im = Image.new("RGBA", (Q, Q), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    base = (0.20, 0.31, 0.13)
    for k in range(2):        # each tuft drawn in its own half cell (no spill into the neighbour)
        half = Image.new("RGBA", (Q // 2, Q), (0, 0, 0, 0))
        tw = (0.8 + 0.3 * k) * (1 if k == 0 else -1)
        _flame(ImageDraw.Draw(half), rng, base, Q * 0.25, Q * 0.985, Q * 0.93, Q * 0.29, tw, 1.0, sub=True, n=7000)
        im.paste(half, (k * Q // 2, 0), half)
    return im


def q_pine(rng):
    """Black-pine pad spray: needle brushes (fascicles radiating up and out) on 4 horizontal twigs, a wide flat cloud
    outline with a brushy top edge; dark under the twigs."""
    im = Image.new("RGBA", (Q, Q), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    base = (0.15, 0.23, 0.11)
    twigs = []
    for t in range(6):
        y = Q * (0.40 + 0.09 * t + rng.uniform(-0.03, 0.03))
        x0 = Q * rng.uniform(0.06, 0.2)
        x1 = Q * rng.uniform(0.8, 0.94)
        pts = [(x0 + (x1 - x0) * i / 8, y + math.sin(i * 0.9 + t) * Q * 0.02) for i in range(9)]
        twigs.append(pts)
    for pts in twigs:
        _twig(d, pts, (58, 44, 32, 255), 10, 6)
    brushes = []
    for pts in twigs:
        for i in range(1, 9):
            for k in range(2):
                x, y = pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * rng.random(), pts[i][1]
                brushes.append((x, y + rng.uniform(-0.02, 0.01) * Q))
    brushes.sort(key=lambda p: p[1])
    for x, y in brushes[::-1]:  # lower brushes first (behind)
        nb = 46
        top = 1 - (y / Q - 0.5) * 1.4
        for k in range(nb):
            a = -math.pi / 2 + rng.uniform(-1.25, 1.25)
            L = rng.uniform(0.07, 0.12) * Q * (1 - 0.35 * abs(a + math.pi / 2))
            dark = 0.62 + 0.45 * max(0.0, -math.sin(a)) * top + rng.uniform(-0.1, 0.1)
            d.line([(x, y), (x + math.cos(a) * L, y + math.sin(a) * L)], fill=jitter_col(rng, base, 0.035, dark) + (255,), width=5)
        d.ellipse([x - 10, y - 10, x + 10, y + 10], fill=(64, 50, 36, 255))
    return im


def q_ginkgo(rng):
    """Ginkgo spur clusters: 3-6 fan leaves radiating from short spurs along two twigs (green, mid-August)."""
    im = Image.new("RGBA", (Q, Q), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    base = (0.33, 0.42, 0.14)
    for layer in (0, 1):
        for tw in range(3 if layer else 2):
            pts = _branch_pts(rng, Q * 0.5 + rng.uniform(-0.08, 0.08) * Q, Q * 0.97, -math.pi / 2 + rng.uniform(-0.55, 0.55), Q * rng.uniform(0.55, 0.72), segs=7, wobble=0.10)
            pts = [(min(max(x, 0.2 * Q), 0.8 * Q), min(max(y, 0.18 * Q), 0.97 * Q)) for x, y in pts]
            _twig(d, pts, (78, 66, 50, 255), 10, 5)
            for i in range(1, len(pts)):
                x, y = pts[i]
                for k in range(rng.randint(3, 6)):
                    a = rng.uniform(0, 2 * math.pi)
                    st = rng.uniform(0.03, 0.05) * Q
                    lx, ly = x + math.cos(a) * st, y + math.sin(a) * st
                    d.line([(x, y), (lx, ly)], fill=(90, 100, 50, 255), width=3)
                    R = rng.uniform(0.045, 0.065) * Q
                    col = _shade(rng, base, ly, lx, depth=(0.64 if layer == 0 else 1.0))
                    pts2 = [(lx, ly)]
                    for j in range(15):
                        s = a - 0.85 + 1.7 * j / 14
                        rr = R * (0.78 if j == 7 else 1.0) * (0.96 + 0.04 * math.cos(j * 2.1))
                        pts2.append((lx + math.cos(s) * rr, ly + math.sin(s) * rr))
                    d.polygon(pts2, fill=col + (255,))
    return im


def _blade(d, x0, y0, h, lean, w, col, curl=0.0):
    pts_l, pts_r = [], []
    for j in range(11):
        t = j / 10
        x = x0 + lean * t * t
        y = y0 - h * t + curl * h * t ** 3
        ww = w * (1 - t) ** 0.8 + 1
        pts_l.append((x - ww / 2, y))
        pts_r.append((x + ww / 2, y))
    d.polygon(pts_l + pts_r[::-1], fill=col)


def q_grass(rng, dry=0.0, clumps=3):
    """Grass clumps: blades fan out from 2-4 narrow bases, darker at the base, some arching over, a few dry blades."""
    im = Image.new("RGBA", (Q, Q), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    bases = [rng.uniform(0.25, 0.75) * Q for _ in range(clumps)]
    blades = []
    for k in range(300):
        bx = rng.choice(bases) + rng.gauss(0, 0.05) * Q
        h = rng.uniform(0.3, 0.96) * Q
        lean = (bx - Q * 0.5) * rng.uniform(0.2, 0.9) + rng.uniform(-0.18, 0.18) * h
        blades.append((h, bx, lean))
    blades.sort(reverse=True)  # tall blades behind
    own = random.Random("nature:grassfoot")  # C7H-3: no straight cut foot and no straight sides, or the tuft is a bale of hay (own numbers: the other cells keep their pixels)
    for h, bx, lean in blades:
        g = rng.random()
        if g < 0.12 + dry:
            base = (0.44, 0.41, 0.23)
        elif g < 0.5:
            base = (0.24, 0.34, 0.12)
        else:
            base = (0.30, 0.40, 0.15)
        col = jitter_col(rng, base, 0.05, rng.uniform(0.72, 1.1) * (0.8 + 0.25 * h / Q)) + (255,)
        w, curl = rng.uniform(12, 24), rng.uniform(0, 0.35) if h > 0.6 * Q else 0.0
        side = (bx - Q * 0.5) / (0.3 * Q)                                          # -1..1: how far out the blade stands
        h *= (1 - 0.45 * min(1, abs(side)) ** 2) * own.uniform(0.75, 1.0)
        lean = lean * 1.25 + side * own.uniform(0.0, 0.22) * h
        lean = max(0.03 * Q - bx, min(0.97 * Q - bx, lean))
        foot = Q * (own.uniform(0, 0.02) + 0.03 * own.random() * min(1, abs(side)))
        _blade(d, bx + own.gauss(0, 0.025) * Q, Q - 1 - foot, h, lean, w * own.uniform(0.6, 1.0), col, curl=curl)
    return im


def q_weeds(rng):
    """Mixed August road-edge weeds: grass, broad weed leaves at the base, foxtail heads, fleabane daisies."""
    im = q_grass(rng, dry=0.08, clumps=2)
    d = ImageDraw.Draw(im)
    for k in range(60):
        x = rng.uniform(0.15, 0.85) * Q
        y = Q - rng.uniform(0.0, 0.22) * Q
        L = rng.uniform(0.08, 0.15) * Q
        a = -math.pi / 2 + rng.uniform(-1.3, 1.3)
        d.polygon(leaf_poly(x, y, L, L * 0.45, a), fill=jitter_col(rng, (0.22, 0.31, 0.12), 0.05, rng.uniform(0.65, 1.0)) + (255,))
    _foxtails(d, rng, 14, (0.15, 0.85), (0.55, 0.95))
    _daisies(d, rng, 16, (0.15, 0.85), (0.35, 0.75), (225, 222, 205))
    return im


def _foxtails(d, rng, n, xr, hr, droop=0.6):
    for k in range(n):
        x0 = rng.uniform(*xr) * Q
        h = rng.uniform(*hr) * Q
        lean = rng.uniform(-0.2, 0.2) * Q
        pts = [(x0 + lean * (j / 8) ** 2, Q - 1 - h * j / 8) for j in range(9)]
        _twig(d, pts, (96, 104, 52, 255), 5, 4)
        tip = pts[-1]
        ang = math.atan2(pts[-1][1] - pts[-2][1], pts[-1][0] - pts[-2][0]) + droop * (1 if lean > 0 else -1)
        L = rng.uniform(0.07, 0.11) * Q
        for j in range(26):  # bristly head: short strokes around the axis
            t = j / 25
            cx, cy = tip[0] + math.cos(ang) * L * t, tip[1] + math.sin(ang) * L * t
            for s in (-1, 1):
                a2 = ang + s * rng.uniform(0.9, 1.5)
                r = 0.016 * Q * math.sin(math.pi * (0.15 + 0.85 * t)) + 4
                d.line([(cx, cy), (cx + math.cos(a2) * r, cy + math.sin(a2) * r)], fill=jitter_col(rng, (0.56, 0.54, 0.32), 0.05) + (255,), width=4)


def _daisies(d, rng, n, xr, yr, col):
    for k in range(n):
        x = rng.uniform(*xr) * Q
        y = Q - rng.uniform(*yr) * Q
        d.line([(x, y), (x + rng.uniform(-30, 30), Q - 1)], fill=(80, 96, 44, 255), width=4)
        R = rng.uniform(13, 19)
        for p in range(10):
            a = 2 * math.pi * p / 10
            d.line([(x, y), (x + math.cos(a) * R, y + math.sin(a) * R * 0.6)], fill=col + (255,), width=6)
        d.ellipse([x - 6, y - 5, x + 6, y + 5], fill=(205, 175, 45, 255))


# ---------------------------------------------------------------- Nature_WeedAtlas (U1, RESEARCH 3.4 / 5 item 13): 4 x 2 cells
# c0 crabgrass (メヒシバ) | c1 foxtail (エノコログサ) | c2 fleabane (ヒメジョオン) | c3 mugwort (ヨモギ)
# c4 dokudami (ドクダミ) mat | c5 rosette, top view (plantain / clover; flat ground card) | c6 moss patch, top view | c7 dry grass clump

QW = 1024  # drawn per cell, stored 512


def w_crabgrass(rng):
    im = Image.new("RGBA", (QW, QW), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for k in range(120):  # low sprawling blades from one base, many lying sideways
        bx = QW * 0.5 + rng.gauss(0, 0.08) * QW
        h = rng.uniform(0.15, 0.55) * QW
        lean = rng.choice((-1, 1)) * rng.uniform(0.2, 0.75) * h
        col = jitter_col(rng, (0.27, 0.38, 0.14), 0.05, rng.uniform(0.7, 1.08)) + (255,)
        _blade(d, bx, QW - 1, h, lean, rng.uniform(10, 18), col)
    for k in range(9):  # digitate seed heads: 3-6 thin fingers at the stalk top
        x0 = QW * 0.5 + rng.gauss(0, 0.12) * QW
        h = rng.uniform(0.55, 0.92) * QW
        lean = rng.uniform(-0.15, 0.15) * QW
        tip = (x0 + lean, QW - h)
        d.line([(x0, QW - 1), tip], fill=(92, 100, 54, 255), width=4)
        for f in range(rng.randint(3, 6)):
            a = -math.pi / 2 + rng.uniform(-0.9, 0.9)
            L = rng.uniform(0.08, 0.14) * QW
            pts = [(tip[0] + math.cos(a) * L * j / 5 + (j / 5) ** 2 * 10, tip[1] + math.sin(a) * L * j / 5 + (j / 5) ** 2 * 18) for j in range(6)]
            _twig(d, pts, (120, 104, 70, 255), 4, 3)
    return im


def w_foxtail(rng):
    im = Image.new("RGBA", (QW, QW), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for k in range(90):
        bx = QW * 0.5 + rng.gauss(0, 0.07) * QW
        h = rng.uniform(0.2, 0.6) * QW
        lean = (bx - QW * 0.5) * 1.5 + rng.uniform(-0.25, 0.25) * h
        col = jitter_col(rng, (0.28, 0.38, 0.15), 0.05, rng.uniform(0.7, 1.08)) + (255,)
        _blade(d, bx, QW - 1, h, lean, rng.uniform(14, 24), col, curl=rng.uniform(0, 0.3))
    global Q
    q0, Q = Q, QW
    _foxtails(d, rng, 12, (0.3, 0.7), (0.6, 0.95), droop=0.9)
    Q = q0
    return im


def w_fleabane(rng):
    im = Image.new("RGBA", (QW, QW), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for k in range(5):
        x0 = QW * rng.uniform(0.3, 0.7)
        h = rng.uniform(0.7, 0.97) * QW
        lean = rng.uniform(-0.1, 0.1) * QW
        pts = [(x0 + lean * (j / 10) ** 2, QW - 1 - h * j / 10) for j in range(11)]
        _twig(d, pts, (78, 98, 46, 255), 7, 4)
        for j in range(1, 9):  # lanceolate stem leaves
            x, y = pts[j]
            L = rng.uniform(0.06, 0.11) * QW * (1 - j / 14)
            d.polygon(leaf_poly(x, y, L, L * 0.28, (-0.6 if j % 2 else -2.5) + rng.uniform(-0.2, 0.2), tip=0.7),
                      fill=jitter_col(rng, (0.25, 0.35, 0.13), 0.04, rng.uniform(0.75, 1.05)) + (255,))
        top = pts[-1]
        for f in range(rng.randint(6, 11)):  # branched panicle of small daisies
            a = -math.pi / 2 + rng.uniform(-1.1, 1.1)
            L = rng.uniform(0.04, 0.13) * QW
            fx, fy = top[0] + math.cos(a) * L, top[1] + math.sin(a) * L * 0.7 + 0.04 * QW
            d.line([(top[0], top[1] + 0.05 * QW), (fx, fy)], fill=(84, 100, 50, 255), width=3)
            R = rng.uniform(13, 18)
            for p in range(14):
                b = 2 * math.pi * p / 14
                d.line([(fx, fy), (fx + math.cos(b) * R, fy + math.sin(b) * R * 0.55)], fill=(232, 230, 222, 255), width=4)
            d.ellipse([fx - 6, fy - 4, fx + 6, fy + 4], fill=(212, 180, 50, 255))
    for k in range(40):  # basal grass
        bx = QW * 0.5 + rng.gauss(0, 0.1) * QW
        h = rng.uniform(0.1, 0.32) * QW
        _blade(d, bx, QW - 1, h, rng.uniform(-0.5, 0.5) * h, 12, jitter_col(rng, (0.27, 0.37, 0.14), 0.05, rng.uniform(0.7, 1.0)) + (255,))
    return im


def w_mugwort(rng):
    im = Image.new("RGBA", (QW, QW), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for k in range(7):
        x0 = QW * rng.uniform(0.25, 0.75)
        h = rng.uniform(0.45, 0.92) * QW
        lean = rng.uniform(-0.12, 0.12) * QW
        pts = [(x0 + lean * (j / 10) ** 2, QW - 1 - h * j / 10) for j in range(11)]
        _twig(d, pts, (88, 86, 60, 255), 8, 4)
        for j in range(1, 11):
            x, y = pts[j]
            for s in (-1, 1):  # deeply lobed leaf: 3-5 lobes on a short petiole
                a = -math.pi / 2 + s * rng.uniform(0.7, 1.4)
                L = rng.uniform(0.05, 0.09) * QW * (1 - j / 16)
                silver = rng.random() < 0.3
                col = jitter_col(rng, (0.40, 0.45, 0.33) if silver else (0.27, 0.36, 0.16), 0.04, rng.uniform(0.75, 1.05)) + (255,)
                for lb in (-0.55, 0.0, 0.55):
                    d.polygon(leaf_poly(x, y, L * (1 - abs(lb) * 0.3), L * 0.32, a + lb, tip=0.7), fill=col)
    return im


def w_dokudami(rng):
    im = Image.new("RGBA", (QW, QW), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    leaves = []
    for k in range(70):
        x = QW * (0.5 + rng.gauss(0, 0.17))
        y = QW * (1 - rng.uniform(0.03, 0.55) ** 1.4)
        leaves.append((y, x))
    leaves.sort()
    for y, x in leaves:
        d.line([(x, y), (x + rng.uniform(-20, 20), QW - 1)], fill=(80, 60, 50, 255), width=4)   # reddish stems
        R = rng.uniform(0.045, 0.075) * QW
        a = -math.pi / 2 + rng.uniform(-0.8, 0.8)
        ca, sa = math.cos(a + math.pi / 2), math.sin(a + math.pi / 2)
        heart = []
        for j in range(24):
            s = 2 * math.pi * j / 24
            hx = 16 * math.sin(s) ** 3
            hy = 13 * math.cos(s) - 5 * math.cos(2 * s) - 2 * math.cos(3 * s) - math.cos(4 * s)
            hx, hy = hx * R / 17, -hy * R / 17
            heart.append((x + hx * ca - hy * sa, y + hx * sa + hy * ca))
        d.polygon(heart, fill=jitter_col(rng, (0.17, 0.27, 0.11), 0.04, 0.75 + 0.45 * (1 - y / QW)) + (255,))
    for k in range(4):  # a few late white bracts
        x, y = QW * rng.uniform(0.3, 0.7), QW * rng.uniform(0.45, 0.6)
        for p in range(4):
            b = p * math.pi / 2 + 0.4
            d.polygon(leaf_poly(x, y, 26, 18, b, tip=0.5), fill=(225, 226, 215, 255))
        d.line([(x, y), (x, y - 22)], fill=(210, 190, 80, 255), width=6)
    return im


def w_rosette(rng):
    im = Image.new("RGBA", (QW, QW), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for c in range(3):  # plantain rosettes, top view
        cx, cy = QW * rng.uniform(0.3, 0.7), QW * rng.uniform(0.3, 0.7)
        for k in range(rng.randint(7, 11)):
            a = rng.uniform(0, 2 * math.pi)
            L = rng.uniform(0.15, 0.26) * QW
            d.polygon(leaf_poly(cx, cy, L, L * 0.45, a, tip=0.9), fill=jitter_col(rng, (0.22, 0.32, 0.12), 0.05, rng.uniform(0.75, 1.1)) + (255,))
    for k in range(60):  # clover-ish trefoils between
        x, y = QW * rng.uniform(0.12, 0.88), QW * rng.uniform(0.12, 0.88)
        col = jitter_col(rng, (0.26, 0.37, 0.15), 0.05, rng.uniform(0.75, 1.1)) + (255,)
        for p in range(3):
            b = 2 * math.pi * p / 3 + rng.uniform(0, 1)
            R = rng.uniform(13, 19)
            d.ellipse([x + math.cos(b) * R - R, y + math.sin(b) * R - R, x + math.cos(b) * R + R, y + math.sin(b) * R + R], fill=col)
    return im


def w_moss(rng):
    """Moss / algae patch for gutter joints and wall feet, top view: irregular blob with stippled cushions."""
    n = np.random.default_rng(rng.randrange(1 << 30))
    S = QW
    yy, xx = np.mgrid[0:S, 0:S] / S
    blob = np.zeros((S, S))
    for c in range(6):
        cx, cy = rng.uniform(0.3, 0.7), rng.uniform(0.3, 0.7)
        r = rng.uniform(0.12, 0.25)
        blob = np.maximum(blob, 1 - np.hypot((xx - cx) / 1.0, (yy - cy) / 0.8) / r)
    nz = fbm(n, S, 8, 6)
    a = np.clip((blob + (nz - 0.5) * 0.9) * 4, 0, 1)
    fine = tile_noise(n, S, 256)
    v = 0.55 + 0.45 * fine + 0.2 * (nz - 0.5)
    col = lerp3((0.10, 0.15, 0.05), (0.30, 0.38, 0.12), np.clip(v, 0, 1))
    rgba = np.concatenate([col, a[..., None]], 2)
    return Image.fromarray(np.clip(rgba * 255, 0, 255).astype(np.uint8), "RGBA")


def w_dry(rng):
    im = Image.new("RGBA", (QW, QW), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for k in range(150):
        bx = QW * 0.5 + rng.gauss(0, 0.09) * QW
        h = rng.uniform(0.25, 0.95) * QW
        lean = (bx - QW * 0.5) * 1.2 + rng.uniform(-0.2, 0.2) * h
        g = rng.random()
        base = (0.50, 0.45, 0.28) if g < 0.55 else ((0.40, 0.38, 0.22) if g < 0.8 else (0.28, 0.37, 0.15))
        _blade(d, bx, QW - 1, h, lean, rng.uniform(8, 16), jitter_col(rng, base, 0.05, rng.uniform(0.7, 1.08)) + (255,),
               curl=rng.uniform(0, 0.5) if h > 0.5 * QW else 0)
    return im


def calibrate(img, target_luma):
    """Scale RGB of the opaque texels (alpha > 0.5) so their mean Rec.709 luma = target (brightness safety, PLAN.md U1)."""
    a = np.asarray(img).astype(np.float32) / 255.0
    m = a[..., 3] > 0.5
    if not m.any():
        return img
    lum = float((a[..., :3][m] @ np.array([0.2126, 0.7152, 0.0722])).mean())
    a[..., :3] = np.clip(a[..., :3] * (target_luma / max(lum, 1e-4)), 0, 1)
    return Image.fromarray(np.clip(a * 255 + 0.5, 0, 255).astype(np.uint8), "RGBA")


# alpha-weighted mean luma of each quadrant before U1 (measured 2026-12-09 on the old atlases; kept within +-8 %)
LEAF_TARGET = [0.201, 0.237, 0.180, 0.309]
PLANT_TARGET = [0.325, 0.331, 0.319, 0.376]
WEED_TARGET = [0.330, 0.335, 0.340, 0.320, 0.262, 0.300, 0.250, 0.380]


def atlas(name, makers, seed, targets=None, cols=2, rows=2, cell=Q, out_cell=1024, keep=None):
    big = Image.new("RGBA", (cols * cell, rows * cell), (0, 0, 0, 0))
    for qi, mk in enumerate(makers):
        rng = random.Random("%s:%d" % (seed, qi))
        if keep is not None and keep[qi] is not None:
            tile = keep[qi].resize((cell, cell), Image.LANCZOS)
        else:
            tile = mk(rng)
        big.paste(tile, ((qi % cols) * cell, (qi // cols) * cell), tile)
    out = finish_cutout(big, (cols * out_cell, rows * out_cell))
    if targets:
        for qi in range(len(makers)):
            box = ((qi % cols) * out_cell, (qi // cols) * out_cell, (qi % cols + 1) * out_cell, (qi // cols + 1) * out_cell)
            out.paste(calibrate(out.crop(box), targets[qi]), box[:2])
    save_rgba(out, name)


def q_bamboo(rng):
    """Bamboo leaf spray (U1 round 2), hung from the top centre of the cell (the card hangs from its branch tip): a twig curving
    down and out, 3-4 side twiglets, each ending in a drooping palmate fan of 4-7 narrow lanceolate leaves (Phyllostachys);
    back leaves darker. Everything stays inside the cell (round 1 clipped at the cell edge)."""
    im = Image.new("RGBA", (Q, Q), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    base = (0.30, 0.40, 0.15)
    m = 0.04 * Q

    def inside(poly):
        return all(m < x < Q - m and m < y < Q - m for x, y in poly)

    def fan(x, y, a0, n, layer):
        for k in range(n):
            a = a0 + (k - (n - 1) / 2) * rng.uniform(0.22, 0.34) + rng.uniform(-0.08, 0.08)
            for shrink in (1.0, 0.8, 0.62, 0.48):
                LL = rng.uniform(0.24, 0.34) * Q * shrink
                poly = leaf_poly(x, y, LL, LL * rng.uniform(0.13, 0.17), a, pts=8, tip=0.7)
                if inside(poly):
                    dark = rng.uniform(0.82, 1.1) * (0.66 if layer == 0 else 1.0)
                    d.polygon(poly, fill=jitter_col(rng, base, 0.05, dark) + (255,))
                    d.line([poly[0], poly[8]], fill=jitter_col(rng, base, 0.03, dark * 0.75) + (255,), width=3)
                    break
    for layer in (0, 1):
        for tw in range(3 if layer == 0 else 4):
            side = (-1) ** tw
            a0 = math.pi / 2 + side * rng.uniform(0.12, 0.5)
            pts = _branch_pts(rng, Q * 0.5 + rng.uniform(-0.03, 0.03) * Q, Q * 0.05, a0, Q * rng.uniform(0.38, 0.58), segs=6,
                              wobble=0.12)
            _twig(d, pts, (96, 104, 58, 255), 9, 4)
            for i in (2, 4):            # twiglets with their own fans
                x, y = pts[i]
                a1 = a0 + side * rng.uniform(0.3, 0.6)
                x1, y1 = x + math.cos(a1) * Q * 0.08, y + abs(math.sin(a1)) * Q * 0.08
                d.line([(x, y), (x1, y1)], fill=(96, 104, 58, 255), width=4)
                fan(x1, y1, math.pi / 2 + side * rng.uniform(0.05, 0.35), rng.randint(3, 5), layer)
            fan(pts[-1][0], pts[-1][1], math.pi / 2 + side * rng.uniform(0.0, 0.25), rng.randint(4, 7), layer)
    return im


# U1 round 3 (REVIEW_U1_2 Nature 1): the willow cell is drawn to scale, 4 columns of hanging branchlets. One column = one strand
# card of nature_lib.tree_willow: WILLOW_WC metres wide, the cell height = WILLOW_LC metres of strand; column k holds strands up to
# WILLOW_COLS[k] x the cell height (long, medium, short, dome shoots), all hanging from the top edge (the card hangs from its twig).
WILLOW_LC = 3.2
WILLOW_WC = 0.30
WILLOW_COLS = (1.0, 0.8, 0.55, 0.32)


def q_willow(rng):
    """Weeping willow branchlets (Salix babylonica, August): 4-5 thin pendulous shoots per column with gaps between them, uneven
    lengths (ragged hem), a slight sway, some forking once; narrow lanceolate leaves (8-12 cm x 1-1.6 cm) alternate along each
    shoot, angled 15-35 degrees down from the stem, smaller at the shoot base and at the tip; a few yellowing and pale (glaucous
    underside) leaves. Drawn in metres and mapped anisotropically (WILLOW_WC across a column, WILLOW_LC down the cell), so the
    leaves have their real shape on the bent strand cards."""
    im = Image.new("RGBA", (Q, Q), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cw = Q / 4.0
    sx, sy = cw / WILLOW_WC, Q / WILLOW_LC          # px per metre across / down
    mx = 0.03                                         # metres of margin inside a column (mip bleed)
    stem_col = (104, 100, 58, 255)

    def strand(x0, y0, L, sway, ph, col_x, depth=0):
        pts = []
        n = max(6, int(L / 0.04))
        for j in range(n + 1):
            t = j / n
            y = y0 + t * L
            x = x0 + sway * t * t + 0.004 * math.sin(y * 3.1 + ph)
            pts.append((x, y))
        P = [(col_x + x * sx, y * sy) for x, y in pts]
        _twig(d, P, stem_col, max(3, int(0.0032 * sx)), max(2, int(0.0022 * sx)))
        y = y0 + rng.uniform(0.02, 0.05)
        side = rng.choice((-1, 1))
        while y < y0 + L:
            t = (y - y0) / L
            x = x0 + sway * t * t + 0.004 * math.sin(y * 3.1 + ph)
            grow = min(1.0, (y - y0) / 0.22 + 0.35) * (0.55 + 0.45 * min(1.0, (y0 + L - y) / 0.25))
            LL = rng.uniform(0.075, 0.115) * grow
            W = LL * rng.uniform(0.13, 0.17)
            a = math.pi / 2 - side * rng.uniform(0.26, 0.6)      # image coords: pi/2 points down the cell
            poly = leaf_poly(x, y, LL, W, a, pts=8, tip=0.8)
            lo, hi = min(q[0] for q in poly), max(q[0] for q in poly)
            if lo < mx or hi > WILLOW_WC - mx:                    # keep inside the column: mirror the leaf to the other side
                a = math.pi - a
                poly = leaf_poly(x, y, LL, W, a, pts=8, tip=0.8)
            r = rng.random()
            if r < 0.10:
                base, dark = (0.50, 0.50, 0.20), rng.uniform(0.85, 1.05)       # yellowing
            elif r < 0.25:
                base, dark = (0.40, 0.48, 0.34), rng.uniform(0.85, 1.0)        # glaucous underside turned out
            else:
                base, dark = (0.34, 0.44, 0.18), rng.uniform(0.72, 1.08)
            d.polygon([(col_x + px * sx, py * sy) for px, py in poly], fill=jitter_col(rng, base, 0.04, dark) + (255,))
            y += rng.uniform(0.020, 0.032)
            side = -side
        if depth == 0 and rng.random() < 0.45 and L > 0.5:           # one side shoot hanging beside the main one
            yb = y0 + L * rng.uniform(0.12, 0.4)
            t = (yb - y0) / L
            xb = x0 + sway * t * t
            dx = rng.choice((-1, 1)) * rng.uniform(0.03, 0.05)
            if not (mx + 0.02 < xb + dx < WILLOW_WC - mx - 0.02):
                dx = -dx
            Lb = (y0 + L - yb) * rng.uniform(0.4, 0.8)
            d.line([(col_x + xb * sx, yb * sy), (col_x + (xb + dx * 0.6) * sx, (yb + 0.05) * sy)], fill=stem_col,
                   width=max(2, int(0.0022 * sx)))
            strand(xb + dx * 0.6, yb + 0.05, Lb, sway * 0.5, ph + 1.3, col_x, depth=1)

    for k, cm in enumerate(WILLOW_COLS):
        col_x = k * cw
        Lmax = cm * WILLOW_LC - 0.05
        n = rng.randint(4, 5)
        a0, a1 = mx + 0.03, WILLOW_WC - mx - 0.03
        slot = (a1 - a0) / n                               # one strand per slot, jittered (gaps between the strands)
        xs = [a0 + slot * (i + rng.uniform(0.2, 0.8)) for i in range(n)]
        longest = rng.randrange(n)
        for i, x in enumerate(sorted(xs)):
            L = Lmax if i == longest else Lmax * rng.uniform(0.45, 0.97)
            sw = rng.uniform(-0.025, 0.025)
            if not (mx + 0.03 < x + sw < WILLOW_WC - mx - 0.03):
                sw = -sw
            strand(x, 0.004, L, sw, rng.uniform(0, 6.28), col_x)
    return im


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
    """1 m x 1 m of an old trunk: long broken ridges 2 to 6 cm wide with dark fissures between them, colour and relief from the same height (FR-749).
    The mean colour is that of the first picture (72.5, 65.7, 57.3), which was a smooth brown sheet with a spread of 3 of 255: now 18."""
    rng = np.random.default_rng(101); S = 512; Y, X = np.mgrid[0:S, 0:S] / S
    def noise(cy, cx, octaves=1, dy=0.0, dx=0.0):
        """Noise with cy x cx cells on the metre, read at a place bent by dy, dx; wraps."""
        out, amp, tot = 0.0, 1.0, 0.0
        for _ in range(octaves):
            g = rng.random((cy, cx)); a, b = (Y + dy) % 1 * cy, (X + dx) % 1 * cx; i, k = a.astype(int), b.astype(int); fy, fx = a - i, b - k; fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
            i, k = i % cy, k % cx; i1, k1 = (i + 1) % cy, (k + 1) % cx
            out = out + amp * ((g[i, k] * (1 - fx) + g[i, k1] * fx) * (1 - fy) + (g[i1, k] * (1 - fx) + g[i1, k1] * fx) * fy); tot += amp; amp *= 0.5; cy *= 2; cx *= 2
        return out / tot
    bend = 0.030 * (noise(4, 4, 2) - 0.5) + 0.020 * (noise(22, 18, 3) - 0.5); lift = 0.10 * (noise(4, 14, 2) - 0.5)
    # fissures: where a noise stretched along the trunk passes its middle; two such nets, so the ridges split and join again
    def net(cy, cx, wide): return np.clip(np.abs(noise(cy, cx, 2, lift, bend) - 0.5) / wide, 0, 1)
    w = 0.07 + 0.13 * noise(5, 8, 3); a, b = net(3, 19, w), net(2, 13, w * 0.6); ridge = np.minimum(a, b); ridge = ridge * ridge * (3 - 2 * ridge)
    across = np.clip(np.abs(noise(13, 12, 3, lift, bend * 3) - 0.5) / 0.045, 0, 1); across = 1 - (1 - across) * np.clip((noise(7, 7, 2) - 0.45) * 6, 0, 1)      # short breaks across the ridges, not everywhere
    fibre, fine, broad = noise(9, 120, 2, lift, bend), noise(40, 60, 3), noise(3, 6, 2)
    flake = noise(9, 26, 3, lift, bend)
    high = ridge * (0.70 + 0.60 * (flake - 0.5) + 0.25 * (broad - 0.5)) - 0.20 * (1 - across) * ridge + 0.10 * (fine - 0.5) + 0.10 * (fibre - 0.5) * ridge
    v = high + 0.35 * (flake - 0.5) + 0.25 * (fibre - 0.5) + 0.25 * (fine - 0.5); v = (v - v.mean()) / v.std()
    grey = np.clip((noise(4, 5, 3) - 0.5) * 3, -1, 1) * ridge                                                    # some ridges grey with lichen, some redder
    mean = np.array([72.5, 65.7, 57.3]) / 255; col = np.clip(mean * (1 + 0.275 * v.clip(-2.4, 2.4))[..., None] * (1 + grey[..., None] * np.array([-0.05, 0.01, 0.06])), 0.03, 1)
    save_rgb(col * (mean / col.mean((0, 1))), "Bark")
    h = high * 0.007 * S; gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2          # 7 mm deep; rows run down, v runs up
    n = np.stack([-gx, gy, np.ones_like(gx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    Image.fromarray((n * 127.5 + 128).clip(0, 255).astype(np.uint8), "RGB").save(out_path("Bark").replace("_Color", "_Normal"), optimize=True)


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
    """The mound's wall: grey cast concrete, 8 m x 4 m (u wraps, 1 px = 3.9 mm; C5E-2, FR-621; before: 4 m with wide soft folds that hung like a stage curtain).
    A place where concrete was poured between boards and has stood in the rain for forty years: sheets of 1 x 0.95 m whose tones differ a little and whose
    seams show as thin lines, tie holes every 0.6 m of which some rust and some are plugged, a joint every 2 m, the line between the two pours at 1.9 m with
    a rough strip under it, two hairline cracks. The water takes ITS OWN ways: single runs from the coping, bunched where the coping leaks and none for a
    metre elsewhere, each with its own width, length and darkness, frayed and thinning out; under every weep pipe (odd metres, 0.9 m up, wall_things() puts
    the pipes there) another run. The damp foot climbs unevenly."""
    rng = np.random.default_rng(1072)
    W, H = 2048, 1024
    px = H / 4.0
    X, Y = np.meshgrid(np.arange(W) / px, np.arange(H) / px)                       # metres; Y = 0 is the top of the wall, the ground is at 3.8

    def noise(cx, cy, octaves=1):
        """Tileable value noise, cx cells along the 8 m, cy up the 4 m; mean 0.5."""
        acc, amp, tot = np.zeros((H, W)), 1.0, 0.0
        for _ in range(octaves):
            g = rng.random((cy, cx))
            x, y = np.arange(W) * cx / W, np.arange(H) * cy / H
            i, j = np.floor(x).astype(int), np.floor(y).astype(int)
            fx, fy = x - i, (y - j)[:, None]
            fx, fy = (fx * fx * (3 - 2 * fx))[None, :], fy * fy * (3 - 2 * fy)
            i1, j1 = (i + 1) % cx, (j + 1) % cy
            acc += amp * ((g[np.ix_(j, i)] * (1 - fx) + g[np.ix_(j, i1)] * fx) * (1 - fy) + (g[np.ix_(j1, i)] * (1 - fx) + g[np.ix_(j1, i1)] * fx) * fy)
            tot += amp; amp *= 0.55; cx, cy = cx * 2, cy * 2
            if cx > W or cy > H:
                break
        return acc / tot

    def around(x0):
        return (X - x0 + 4.0) % 8.0 - 4.0                                           # metres from x0, across the edge of the picture

    big, mid, fine = noise(6, 3, 4), noise(24, 12, 4), noise(512, 256, 2)
    rag = noise(96, 14, 3) - 0.5                                                    # frays the edges of the runs, longer than wide
    v = 0.625 + 0.13 * (big - 0.5) + 0.09 * (mid - 0.5) + 0.05 * (fine - 0.5)
    # ---- the boards: 1 m wide, 0.95 m high, the upper row shifted by half a board on some bays
    seam = np.zeros((H, W))
    for r in range(4):
        y0 = r * 0.95 - (0.0 if r else 0.05)
        for k in range(8):
            shift = 0.5 if r in (1, 2) else 0.0
            m = (np.abs(around(k + shift + 0.5)) <= 0.5) & (Y >= y0) & (Y < (r + 1) * 0.95 if r < 3 else Y <= 4.0)
            v = np.where(m, v + rng.uniform(-0.030, 0.030) + rng.uniform(-0.02, 0.02) * (Y - y0) / 0.95, v)
            d = np.abs(around(k + shift)); on = (Y >= y0) & (Y < (r + 1) * 0.95)
            seam = np.maximum(seam, on * np.exp(-(d / 0.0045) ** 2) * rng.uniform(0.25, 1.0))
        d = np.abs(Y - (r + 1) * 0.95) if r != 1 else 9.0
        seam = np.maximum(seam, np.exp(-(d / 0.0045) ** 2) * (0.25 + 0.75 * noise(16, 4)))
    v = v - 0.085 * seam * (0.4 + 1.2 * mid)
    # pinholes left by air bubbles, denser under the line between the pours
    pits = (noise(1024, 512) > 0.93) & (noise(40, 20, 2) > 0.52 - 0.12 * np.exp(-((Y - 2.05) / 0.12) ** 2))
    v = v - 0.10 * pits
    # ---- tie holes: 7 mm radius plugs, some darker, some of them rust
    rust = np.zeros((H, W))
    for gx in np.arange(0.2, 8.0, 0.6):
        for gy in np.arange(0.45, 3.8, 0.6):
            if rng.random() < 0.10:
                continue                                                            # plastered over, nothing to see
            x0, y0 = gx + rng.normal(0, 0.006), gy + rng.normal(0, 0.006); a, b = max(int((y0 - 0.05) * px), 0), int((y0 + 0.9) * px)
            dx = around(x0)[a:b]; dy = (Y - y0)[a:b]; r2 = dx ** 2 + dy ** 2
            v[a:b] -= rng.uniform(0.06, 0.20) * (r2 < 0.015 ** 2) - 0.035 * ((r2 >= 0.015 ** 2) & (r2 < 0.026 ** 2))
            if rng.random() < 0.16:
                L = rng.uniform(0.12, 0.7)
                rust[a:b] = np.maximum(rust[a:b], np.exp(-(dx / (0.006 + 0.010 * rng.random())) ** 2) * (dy > 0) * np.clip(1 - dy / L, 0, 1) * rng.uniform(0.3, 0.8))
    # ---- the line between the two pours, wavy, with a rough strip and lime under it here and there
    wave = 1.9 + 0.010 * np.sin(2 * np.pi * X / 8 * 3 + 1) + 0.008 * (noise(40, 1)[:1] - 0.5)
    dy = Y - wave; rough = np.clip((noise(20, 2, 3)[:1] - 0.45) * 5, 0, 1)
    v = v - 0.13 * np.exp(-(dy / 0.006) ** 2) * (0.5 + 0.5 * rough) - 0.07 * np.exp(-((dy - 0.05) / 0.05) ** 2) * (dy > 0) * rough * (0.3 + 1.4 * noise(256, 128, 2))
    lime = np.clip(1 - dy / (0.10 + 0.9 * noise(110, 1)[:1] ** 3), 0, 1) * (dy > 0) * np.clip((noise(26, 1, 2)[:1] - 0.62) * 6, 0, 1)
    # ---- joints every 2 m: open 12 mm, the damp creeps out of them and keeps to their lower part
    for k in range(4):
        d = np.abs(around(2.0 * k))
        v = v - 0.30 * (d < 0.006) + 0.04 * ((d >= 0.006) & (d < 0.012)) - (0.03 + 0.05 * rng.random()) * np.exp(-(d / (0.03 + 0.16 * mid * (0.3 + Y / 4))) ** 2)
    # ---- water. wet = 0..1 how dark a place is; every run by itself
    wet = np.zeros((H, W)); gaps = [np.clip(0.55 + 1.1 * (noise(180, 10, 2) - 0.32), 0.15, 1) for _ in range(3)]

    def run(x0, y0, width, length, dark, lean=0.0):
        """One run from (x0, y0) down: soft on one side, a little sharper on the other, frayed, narrower towards its end."""
        t = np.clip((Y - y0) / length, 0, 1.0001); a = int(max(y0, 0) * px)
        w = width * (1.0 - 0.55 * t) * (0.75 + 0.9 * (rag + 0.5))
        x = around(x0) - lean * t * length - 0.35 * width * rag
        prof = np.exp(-np.abs(x / np.maximum(w, 1e-3)) ** 2.6)
        fade = np.clip(1 - t, 0, 1) ** rng.uniform(0.55, 1.3) * np.clip((Y - y0) / 0.02, 0, 1)
        broken = gaps[int(rng.integers(3))]
        wet[a:] = 1 - (1 - wet[a:]) * (1 - (dark * prof * fade * broken)[a:])

    for x0, n, reach in ((0.55, 7, 2.6), (2.35, 3, 1.1), (3.30, 9, 3.3), (5.15, 5, 1.7), (6.85, 4, 2.9), (7.5, 2, 0.8)):      # where the coping leaks
        for _ in range(n):
            wd = float(np.clip(rng.lognormal(-3.55, 0.75), 0.008, 0.16))
            run(x0 + rng.normal(0, 0.24), -0.02, wd, float(np.clip(reach * rng.lognormal(-0.6, 0.6), 0.18, 3.7)), rng.uniform(0.25, 0.85) * (1.0 if wd < 0.07 else 0.7), rng.normal(0, 0.006))
    for _ in range(46):                                                             # thin short ones everywhere, the rim of dirt under a coping
        run(rng.uniform(0, 8), -0.02, rng.uniform(0.004, 0.018), float(np.clip(rng.lognormal(-1.5, 0.7), 0.06, 1.3)), rng.uniform(0.15, 0.6))
    wet = np.maximum(wet, 0.45 * np.clip(1 - Y / (0.04 + 0.22 * noise(48, 1, 3)[:1] ** 2), 0, 1))
    # weep pipes at 1, 3, 5, 7 m: (width of the run, how long, how dark, side runs)
    for x0, wd, L, dark, side in ((1.0, 0.055, 1.05, 0.85, 3), (3.0, 0.022, 0.45, 0.55, 1), (5.0, 0.085, 1.2, 0.62, 4), (7.0, 0.035, 0.8, 0.75, 2)):
        run(x0, 2.92, wd, L, dark, rng.normal(0, 0.03))
        for _ in range(side):
            run(x0 + rng.normal(0, 0.6) * wd, 2.93, wd * rng.uniform(0.15, 0.4), L * rng.uniform(0.35, 1.3), dark * rng.uniform(0.5, 1.0), rng.normal(0, 0.02))
        hole = around(x0) ** 2 + (Y - 2.9) ** 2
        v = np.where(hole < 0.043 ** 2, 0.12, v - 0.10 * np.exp(-hole / 0.09 ** 2))
    # ---- two short hairline cracks, broken off again and again: a long one would give the 8 m away
    for x0, y0, x1, y1 in ((3.35, 1.95, 3.75, 2.95), (6.05, 0.0, 5.80, 0.85)):
        t = np.clip((Y - y0) / (y1 - y0), 0, 1); wob = 0.30 * (noise(16, 9, 4) - 0.5) + 0.03 * (noise(120, 90, 2) - 0.5)
        d = np.abs(around(x0) - (x1 - x0) * t - wob); on = (Y > y0) & (Y < y1)
        v = v - on * np.clip((noise(60, 50, 2) - 0.36) * 6, 0, 1) * (0.11 * np.exp(-(d / 0.003) ** 2) + 0.03 * np.exp(-(d / 0.03) ** 2) * mid)
    # ---- the damp foot, the lowest 0.2-0.9 m, and its moss
    top = 3.8 - (0.16 + 0.85 * np.clip(noise(14, 1, 4)[:1] - 0.18, 0, 1) ** 1.5)
    foot = np.clip((Y - top - 0.25 * (mid - 0.5)) / 0.42, 0, 1)
    v = v * (1 - 0.64 * np.clip(wet, 0, 1)) - 0.20 * foot * (0.55 + 0.7 * big)
    c = np.stack([v * 0.985, v * 0.985, v * 0.955], -1)
    stain = np.clip(wet, 0, 1)[..., None]
    c = c * (1 - 0.10 * stain * np.array([0.35, 0.0, 0.5]))                         # soot and algae: dark with a breath of green
    c = c + (np.array([0.46, 0.30, 0.18]) * (v / 0.6)[..., None] - c) * (0.62 * rust)[..., None]
    c = c + (np.array([0.80, 0.79, 0.74]) - c) * (0.42 * lime)[..., None]
    moss = (0.80 * foot * np.clip((mid * 0.6 + big * 0.4 - 0.43) * 6, 0, 1) + 0.30 * np.clip(wet - 0.5, 0, 1) * np.clip((mid - 0.5) * 6, 0, 1))[..., None]
    c = c * (1 - moss) + np.array([0.245, 0.265, 0.155]) * (0.55 + 0.9 * fine)[..., None] * moss
    save_rgb(np.clip(c, 0, 1), "RetainingWall")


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


def gravel():
    """Shrine-ground gravel (玉砂利 / 砂利, U1 mound ground variety): rounded grey pebbles 1-3 cm on dark grit, tileable 1 m."""
    rng = random.Random("nature:gravel")
    nrng = np.random.default_rng(108)
    S = 1024
    base = lerp3((0.20, 0.19, 0.17), (0.33, 0.31, 0.28), fbm(nrng, S, 8, 5))
    im = Image.fromarray(np.clip(base * 255, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    for k in range(9000):
        x, y = rng.random() * S, rng.random() * S
        r = rng.uniform(5, 14)
        g = rng.uniform(0.45, 0.72)
        col = jitter_col(rng, (g, g * 0.98, g * 0.94), 0.03)
        for ox in (-S, 0, S):
            for oy in (-S, 0, S):
                if -20 < x + ox < S + 20 and -20 < y + oy < S + 20:
                    e = [x + ox - r, y + oy - r * rng.uniform(0.6, 0.9), x + ox + r, y + oy + r * 0.8]
                    d.ellipse([e[0] + 2, e[1] + 3, e[2] + 2, e[3] + 3], fill=tuple(int(c * 0.45) for c in col))   # contact shadow
                    d.ellipse(e, fill=col)
    save_rgb(np.asarray(im).astype(np.float32) / 255, "Gravel")


def moss_ground():
    """Moss carpet with leaf litter showing through (shaded north slope of the mound), tileable 2 m."""
    rng = np.random.default_rng(109)
    S = 1024
    n = fbm(rng, S, 8, 6)
    fine = tile_noise(rng, S, 256)
    finer = tile_noise(rng, S, 512)
    moss = lerp3((0.10, 0.14, 0.05), (0.27, 0.33, 0.11), np.clip(0.5 * fine + 0.5 * finer, 0, 1))
    litter = lerp3((0.13, 0.10, 0.07), (0.30, 0.24, 0.15), np.clip(0.6 * finer + 0.4 * n, 0, 1))
    m = np.clip((n - 0.38) * 5, 0, 1)[..., None]
    save_rgb(moss * m + litter * (1 - m), "MossGround")


def main():
    only = set(sys.argv[1:])
    atlas("LeafAtlas", [q_broadleaf, q_juniper, q_pine, q_ginkgo], "nature:leafatlas", LEAF_TARGET)
    atlas("PlantAtlas", [q_grass, q_weeds, q_bamboo, q_willow], "nature:plantatlas", PLANT_TARGET)
    atlas("WeedAtlas", [w_crabgrass, w_foxtail, w_fleabane, w_mugwort, w_dokudami, w_rosette, w_moss, w_dry], "nature:weedatlas",
          WEED_TARGET, cols=4, rows=2, cell=QW, out_cell=512)
    if only:
        return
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
    gravel()
    moss_ground()
    import nature_fill_textures      # fill pass U2: Nature_GardenAtlas, Yard, ConcretePad, SoilDry, TreeGrate
    nature_fill_textures.main()


if __name__ == "__main__":
    main()
