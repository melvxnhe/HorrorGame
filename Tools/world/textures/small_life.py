"""small_life.py - own drawings for the small life of the town (graphics loop r2, P10; DECISIONS FR-380..): Assets/Iwatsuki/Art/Textures/SmallLife/
  SmallLife_Creatures_Color.png  512 x 256, RGBA, cells of 128 px (u right, v up from the BOTTOM row, as Unity counts):
     top row     0 brown moth at rest   1 pale geometer, wings flat   2 dark noctuid at rest   3 pale moth in flight (from above)
     bottom row  0-1 Japanese gecko from above, head to the right (256 x 128)   2 lacewing at rest   3 empty (for dots drawn by the shader)
  SmallLife_Noren_Soba_Color.png  512 x 256: the curtain outside the door of the noodle shop; four panels, the slits are cut in the mesh
Run: python3 Tools/world/textures/small_life.py [out folder]   (seed 7310, same picture every time; no external file)
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(REPO, "Assets", "Iwatsuki", "Art", "Textures", "SmallLife")
S = 4                       # supersampling
C = 128


def noise(w, h, cell, rng, octaves=3):
    a = np.zeros((h, w))
    amp = 1.0
    for _ in range(octaves):
        g = Image.fromarray((rng.random((max(2, int(h / cell) + 2), max(2, int(w / cell) + 2))) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
        a += amp * (np.asarray(g) / 255.0 - 0.5)
        amp *= 0.5
        cell = max(2, cell / 2)
    return a


def layer(w=C, h=C):
    return Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))


def P(pts, w=C, h=C):
    """0-1 coordinates (y down) -> pixels."""
    return [(x * w * S, y * h * S) for x, y in pts]


def smooth(pts, n=10):
    """Closed Catmull-Rom curve through the points."""
    o = []
    m = len(pts)
    for i in range(m):
        p0, p1, p2, p3 = (pts[(i + k) % m] for k in (-1, 0, 1, 2))
        for j in range(n):
            t = j / n
            o.append(tuple(0.5 * ((2 * p1[k]) + (-p0[k] + p2[k]) * t + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t * t + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t ** 3) for k in (0, 1)))
    return o


def textured(mask, col, rng, cell=26, amount=0.35, bands=None):
    """Fills an L mask with a colour, scales of noise and optional dark bands (function of the pixel grid)."""
    w, h = mask.size
    n = noise(w, h, cell * S / 2, rng)
    f = 1.0 + amount * n
    if bands is not None:
        yy, xx = np.mgrid[0:h, 0:w]
        f = f * bands(xx / w, yy / h)
    a = np.clip(np.asarray(col)[None, None, :] * f[..., None], 0, 255).astype(np.uint8)
    im = Image.fromarray(np.dstack([a, np.asarray(mask)]).astype(np.uint8), "RGBA")
    return im


def mask_of(polys, w=C, h=C):
    m = Image.new("L", (w * S, h * S), 0)
    d = ImageDraw.Draw(m)
    for p in polys:
        d.polygon(P(p, w, h), fill=255)
    return m


def mirror(p):
    return [(1 - x, y) for x, y in p]


def moth_rest(col, dark, rng, wide=1.0):
    """A moth sitting with its fore wings folded back to a triangle (head up)."""
    im = layer()
    wing = smooth([(0.50, 0.20), (0.50 + 0.13 * wide, 0.24), (0.50 + 0.26 * wide, 0.52), (0.50 + 0.30 * wide, 0.74), (0.50 + 0.17 * wide, 0.82), (0.505, 0.72)])
    for side in (wing, mirror(wing)):
        m = mask_of([side])
        bands = lambda x, y: 1 - 0.45 * np.exp(-((y + 0.35 * np.abs(x - 0.5) - 0.55 + 0.012 * np.sin(x * 70)) / 0.022) ** 2) - 0.35 * np.exp(-((y + 0.3 * np.abs(x - 0.5) - 0.76 + 0.012 * np.sin(x * 90)) / 0.02) ** 2) + 0.18 * np.exp(-((y - 0.66) / 0.05) ** 2)
        im.alpha_composite(textured(m, col, rng, 14, 0.55, bands))
    d = ImageDraw.Draw(im)
    d.line(P([(0.5, 0.24), (0.5, 0.74)]), fill=dark + (255,), width=int(1.6 * S))
    body = smooth([(0.5, 0.13), (0.56, 0.18), (0.565, 0.28), (0.53, 0.36), (0.47, 0.36), (0.435, 0.28), (0.44, 0.18)])
    im.alpha_composite(textured(mask_of([body]), tuple(int(c * 0.8) for c in col), rng, 8, 0.6))
    for sg in (-1, 1):
        d.line(P([(0.5 + 0.02 * sg, 0.15), (0.5 + 0.10 * sg, 0.07), (0.5 + 0.20 * sg, 0.055)]), fill=dark + (255,), width=int(0.9 * S))
    return im


def moth_flat(col, dark, rng, span=1.0):
    """A geometer with all four wings spread flat (head up)."""
    im = layer()
    fore = smooth([(0.50, 0.34), (0.66, 0.24), (0.86 * span + 0.5 * (1 - span), 0.25), (0.93 * span + 0.5 * (1 - span), 0.33), (0.80, 0.50), (0.51, 0.50)])
    hind = smooth([(0.51, 0.46), (0.74, 0.47), (0.80, 0.60), (0.72, 0.74), (0.58, 0.72), (0.51, 0.60)])
    line = lambda x, y: 1 - 0.28 * np.exp(-((y - 0.42 - 0.25 * np.abs(x - 0.5) + 0.01 * np.sin(x * 80)) / 0.012) ** 2) - 0.22 * np.exp(-((y - 0.58 + 0.12 * np.abs(x - 0.5)) / 0.012) ** 2)
    for p in (hind, mirror(hind), fore, mirror(fore)):
        im.alpha_composite(textured(mask_of([p]), col, rng, 18, 0.28, line))
    body = smooth([(0.5, 0.27), (0.53, 0.31), (0.53, 0.45), (0.515, 0.62), (0.485, 0.62), (0.47, 0.45), (0.47, 0.31)])
    im.alpha_composite(textured(mask_of([body]), tuple(int(c * 0.78) for c in col), rng, 8, 0.5))
    d = ImageDraw.Draw(im)
    for sg in (-1, 1):
        d.line(P([(0.5 + 0.012 * sg, 0.28), (0.5 + 0.08 * sg, 0.18), (0.5 + 0.14 * sg, 0.155)]), fill=dark + (255,), width=int(0.8 * S))
    return im


def lacewing(rng):
    im = layer()
    wing = smooth([(0.50, 0.26), (0.58, 0.30), (0.63, 0.62), (0.58, 0.88), (0.52, 0.80)])
    for p in (wing, mirror(wing)):
        m = mask_of([p])
        im.alpha_composite(Image.merge("RGBA", [Image.new("L", m.size, v) for v in (188, 206, 160)] + [m.point(lambda v: int(v * 0.42))]))
    d = ImageDraw.Draw(im)
    for sg in (-1, 1):
        for k in range(5):
            d.line(P([(0.5 + 0.01 * sg, 0.30 + 0.03 * k), (0.5 + (0.12 - 0.015 * k) * sg, 0.56 + 0.06 * k)]), fill=(150, 176, 118, 190), width=int(0.6 * S))
        d.line(P([(0.5, 0.2), (0.5 + 0.10 * sg, 0.05), (0.5 + 0.16 * sg, 0.02)]), fill=(120, 140, 90, 255), width=int(0.6 * S))
    d.polygon(P(smooth([(0.5, 0.17), (0.52, 0.22), (0.515, 0.62), (0.485, 0.62), (0.48, 0.22)])), fill=(150, 186, 96, 255))
    return im


def gecko(rng):
    """Yamori from above, head to the right, 256 x 128: flat grey-brown body with paler and darker blotches, short legs, fan toes."""
    w, h = 2 * C, C
    im = layer(w, h)
    d = ImageDraw.Draw(im)
    col = (150, 138, 118)
    legs = [((0.66, 0.44), (0.70, 0.24), (0.77, 0.16)), ((0.66, 0.56), (0.62, 0.77), (0.67, 0.88)), ((0.42, 0.45), (0.36, 0.26), (0.29, 0.20)), ((0.42, 0.55), (0.43, 0.77), (0.36, 0.86))]
    m = Image.new("L", (w * S, h * S), 0)
    dm = ImageDraw.Draw(m)
    for a, b, c in legs:
        dm.line(P([a, b], w, h), fill=255, width=int(11 * S)); dm.line(P([b, c], w, h), fill=255, width=int(8.5 * S))
        bx, by = P([b], w, h)[0]
        dm.ellipse([bx - 4 * S, by - 4 * S, bx + 4 * S, by + 4 * S], fill=255)
        ang = math.atan2((c[1] - b[1]) * h, (c[0] - b[0]) * w)
        cx, cy = P([c], w, h)[0]
        for k in range(5):
            t = ang + (k - 2) * 0.55
            ex, ey = cx + math.cos(t) * 8.5 * S, cy + math.sin(t) * 8.5 * S
            dm.line([(cx, cy), (ex, ey)], fill=255, width=int(3 * S)); dm.ellipse([ex - 2.5 * S, ey - 2.5 * S, ex + 2.5 * S, ey + 2.5 * S], fill=255)
    body = smooth([(0.965, 0.50), (0.93, 0.42), (0.86, 0.385), (0.79, 0.415), (0.72, 0.405), (0.58, 0.375), (0.45, 0.395), (0.37, 0.44), (0.28, 0.455), (0.17, 0.475), (0.03, 0.495),
                   (0.03, 0.505), (0.17, 0.53), (0.28, 0.55), (0.37, 0.56), (0.45, 0.605), (0.58, 0.625), (0.72, 0.595), (0.79, 0.585), (0.86, 0.615), (0.93, 0.58)])
    dm.polygon(P(body, w, h), fill=255)
    rings = lambda x, y: 1 - 0.28 * np.clip(np.sin(x * 46 + 1.1 * np.sin(y * 21)), 0, 1) * (np.abs(y - 0.5) < 0.16) + 0.12 * (np.abs(y - 0.5) < 0.03)
    im.alpha_composite(textured(m.filter(ImageFilter.GaussianBlur(0.4 * S)), col, rng, 12, 0.55, rings))
    d = ImageDraw.Draw(im)
    for y in (0.405, 0.595):
        x0, y0 = P([(0.885, y)], w, h)[0]
        d.ellipse([x0 - 2.6 * S, y0 - 2.2 * S, x0 + 2.6 * S, y0 + 2.2 * S], fill=(22, 18, 14, 255))
    return im


def bleed(a):
    """Colour of the drawing pushed out under the transparent pixels, so mip levels get no dark rim."""
    rgb = a.convert("RGB"); al = a.getchannel("A"); out = rgb
    solid = Image.composite(rgb, Image.new("RGB", rgb.size, (0, 0, 0)), al.point(lambda v: 255 if v > 60 else 0)); cover = al.point(lambda v: 255 if v > 60 else 0)
    for r in (2, 4, 8, 16, 32):
        b = np.asarray(solid.filter(ImageFilter.GaussianBlur(r)), float); c = np.asarray(cover.filter(ImageFilter.GaussianBlur(r)), float)[..., None]
        fill = Image.fromarray(np.clip(b * 255 / np.maximum(c, 1), 0, 255).astype(np.uint8)); ok = Image.fromarray(((c[..., 0] > 6) * 255).astype(np.uint8))
        out = Image.composite(out, Image.composite(fill, out, ok), cover); solid = Image.composite(out, solid, ok); cover = ImageChops.lighter(cover, ok)
    return Image.merge("RGBA", list(out.split()) + [al])


def creatures():
    rng = np.random.default_rng(7310)
    at = Image.new("RGBA", (4 * C, 2 * C), (0, 0, 0, 0))
    top = [moth_rest((150, 118, 84), (52, 38, 28), rng), moth_flat((206, 200, 178), (92, 84, 66), rng), moth_rest((92, 80, 74), (30, 26, 24), rng, 0.72), moth_flat((226, 218, 196), (120, 108, 84), rng, 1.05)]
    for k, im in enumerate(top):
        at.paste(im.resize((C, C), Image.LANCZOS), (k * C, 0))
    at.paste(gecko(rng).resize((2 * C, C), Image.LANCZOS), (0, C)); at.paste(lacewing(rng).resize((C, C), Image.LANCZOS), (2 * C, C))
    return bleed(at)


def noren(text, base, ink, panels):
    """Shop curtain: woven cloth, faded towards the hem and at the folds, one character per panel, stitched hem and rod loops at the top."""
    sys.path.insert(0, HERE)
    from bldg_tex import common as bt
    from shop_textures import center_text
    w, h = 512, 256
    rng = np.random.default_rng(sum(map(ord, text)))
    yy, xx = np.mgrid[0:h, 0:w]
    u = xx / w * panels
    f = 1 + 0.05 * np.sin(2 * math.pi * u * 1.5 + 0.6) + 0.10 * noise(w, h, 60, rng) + 0.03 * ((xx % 2) - 0.5) + 0.03 * ((yy % 2) - 0.5)
    fade = 0.10 * (yy / h) ** 2                                                                         # sun and hands: paler below
    a = np.asarray(base)[None, None, :] * f[..., None] * (1 - fade[..., None]) + 200 * fade[..., None]
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    n = len(text)
    for i, ch in enumerate(text):
        center_text(d, (w * i / n, h * 0.16, w * (i + 1) / n, h * 0.90), ch, bt.SERIF_B, int(min(h * 0.62, w / n * 0.80)), ink)
    d.rectangle([0, 0, w, h * 0.055], fill=tuple(int(c * 0.72) for c in base)); d.line([(0, h * 0.975), (w, h * 0.975)], fill=tuple(int(c * 0.8) for c in base), width=2)
    g = noise(w, h, 9, rng)[..., None] * 16
    return Image.fromarray(np.clip(np.asarray(im, float) + g, 0, 255).astype(np.uint8))


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else OUT
    os.makedirs(out, exist_ok=True)
    creatures().save(os.path.join(out, "SmallLife_Creatures_Color.png"))
    noren("手打そば", (28, 44, 92), (232, 228, 214), 4).save(os.path.join(out, "SmallLife_Noren_Soba_Color.png"))
    print("small life textures ->", out)


if __name__ == "__main__":
    main()
