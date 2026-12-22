#!/usr/bin/env python3
"""town_edges.py - TownGround_EdgeAtlas: what has drifted over the borders of the ground (graphics loop r1, GR-9 / GR-11), 1024 x 1024 with alpha,
eight cells of 512 x 256 (1.2 x 0.6 m). The lower edge of a cell lies on the side the stuff comes from. Cells, row by row from the top:
  gravel | soil fan          soil with stones | dry leaves (drift along an edge)
  leaves (scattered) | moss  creeping grass | crape myrtle petals
Deterministic. Run: nice /home/user/bpyvenv/bin/python Tools/world/textures/town_edges.py   (10 s)"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

from town_wear import tile_band, rank01

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = os.path.join(ROOT, "Assets/Iwatsuki/Art/Textures/TownGround/TownGround_EdgeAtlas_Color.png")
W, H, SS = 512, 256, 3


def field(seed, f0=3, f1=60, slope=1.3):
    """0..1 noise of one cell (a crop of a square tile)"""
    return rank01(tile_band(512, f0, f1, seed, slope))[:H, :W]


def reach():
    """1 at the lower edge, 0 at the upper edge and at both ends: how far things have drifted"""
    v = 1 - (np.arange(H)[::-1] + 0.5)[:, None] / H
    u = (np.arange(W) + 0.5)[None, :] / W
    v = 1 - v
    ends = np.clip(np.minimum(u, 1 - u) / 0.16, 0, 1)
    ends = ends * ends * (3 - 2 * ends)
    return np.clip(1.15 * (1 - v ** 1.25) - 0.02, 0, 1) * ends


def solid(col, a):
    return np.dstack([col, a])


def soil(seed, stones):
    r, n, f = reach(), field(seed), field(seed + 1, 30, 200, 0.8)
    a = (r + 0.42 * n + 0.22 * f > 0.92).astype(np.float32)
    a = ndi.gaussian_filter(a, 0.7)
    c = np.array([88, 74, 55], np.float32) * (0.80 + 0.30 * n + 0.22 * f)[..., None]
    out = solid(c, a * 255)
    if stones:
        out = scatter(out, seed + 5, 260, lambda g: g.uniform(3, 7), lambda g: np.array([134, 129, 118]) * g.uniform(0.7, 1.15), 0.35)
    return out


def scatter(img, seed, count, size, colour, bias, squash=0.75):
    """stones: small lit ellipses, denser where the reach is large"""
    g = np.random.default_rng(seed)
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGBA").resize((W * SS, H * SS), Image.BILINEAR)
    d = ImageDraw.Draw(im)
    r = reach()
    k = 0
    while k < count:
        x, y = g.uniform(6, W - 6), g.uniform(6, H - 3)
        if r[int(y), int(x)] < bias + g.random() * 0.75:
            continue
        k += 1
        s, c = size(g), colour(g)
        t = g.uniform(0, math.pi)
        pts = [(x + math.cos(q + t) * s * g.uniform(0.85, 1.1), y + math.sin(q + t) * s * squash * g.uniform(0.85, 1.1)) for q in np.linspace(0, 2 * math.pi, 8)[:-1]]
        sh = [((px + 1.0) * SS, (py + 1.6) * SS) for px, py in pts]
        d.polygon(sh, fill=(38, 34, 28, 255))
        d.polygon([(px * SS, py * SS) for px, py in pts], fill=tuple(int(min(255, v)) for v in c) + (255,))
        d.polygon([((x + (px - x) * 0.55 - s * 0.12) * SS, (y + (py - y) * 0.55 - s * 0.16) * SS) for px, py in pts], fill=tuple(int(min(255, v * 1.13)) for v in c) + (255,))
    return np.asarray(im.resize((W, H), Image.LANCZOS), np.float32)


def leaves(seed, count, palette, length, bias, pw=0.42, ends=True):
    g = np.random.default_rng(seed)
    im = Image.new("RGBA", (W * SS, H * SS), (70, 52, 30, 0))
    d = ImageDraw.Draw(im)
    r = reach()
    k = 0
    while k < count:
        x, y = g.uniform(14, W - 14), g.uniform(14, H - 10)
        if r[int(y), int(x)] < bias + (1 - bias) * g.random():
            continue
        k += 1
        L, t = length * g.uniform(0.7, 1.25), g.uniform(0, 2 * math.pi)
        w = L * pw * g.uniform(0.55, 1.1)
        c = np.array(palette[g.integers(len(palette))]) * g.uniform(0.75, 1.15)
        ax, bx = (math.cos(t), math.sin(t)), (-math.sin(t), math.cos(t))
        bend = g.uniform(-0.18, 0.18) * L
        side = []
        for q in np.linspace(-1, 1, 7):
            hw = w * 0.5 * (1 - q * q) ** 0.75
            m = (x + ax[0] * q * L / 2 + bx[0] * bend * (1 - q * q), y + ax[1] * q * L / 2 + bx[1] * bend * (1 - q * q))
            side.append((m, hw))
        up = [((m[0] + bx[0] * h) * SS, (m[1] + bx[1] * h) * SS) for m, h in side]
        dn = [((m[0] - bx[0] * h) * SS, (m[1] - bx[1] * h) * SS) for m, h in side]
        mid = [(m[0] * SS, m[1] * SS) for m, h in side]
        d.polygon([(p[0] + 1.6 * SS, p[1] + 2.0 * SS) for p in up + dn[::-1]], fill=(30, 24, 16, 255))
        d.polygon(up + mid[::-1], fill=tuple(int(min(255, v)) for v in c * 1.08) + (255,))
        d.polygon(dn + mid[::-1], fill=tuple(int(min(255, v)) for v in c * 0.86) + (255,))
    return np.asarray(im.resize((W, H), Image.LANCZOS), np.float32)


def moss(seed):
    r, n, f = reach(), field(seed, 6, 90, 1.1), field(seed + 1, 40, 220, 0.6)
    a = ndi.gaussian_filter((r * 0.95 + 0.62 * n + 0.18 * f > 1.12).astype(np.float32), 0.7)
    c = np.array([62, 72, 34], np.float32) * (0.62 + 0.45 * n + 0.35 * f)[..., None]
    return solid(c, a * 255)


def grass(seed):
    """runners of crabgrass over the edge: thin blades in tufts"""
    g = np.random.default_rng(seed)
    im = Image.new("RGBA", (W * SS, H * SS), (60, 72, 34, 0))
    d = ImageDraw.Draw(im)
    r = reach()
    tufts = 0
    while tufts < 62:
        x, y = g.uniform(20, W - 20), g.uniform(20, H - 4)
        if r[int(y), int(x)] < 0.25 + 0.75 * g.random():
            continue
        tufts += 1
        for _ in range(int(g.integers(8, 17))):
            t = g.uniform(0, 2 * math.pi)
            L, w = g.uniform(14, 40), g.uniform(1.0, 2.1)
            c = np.array([[84, 98, 46], [70, 88, 38], [120, 112, 66]][g.integers(3)]) * g.uniform(0.75, 1.15)
            p = [(x + math.cos(t + 0.25 * q * g.uniform(-1, 1)) * L * q, y + math.sin(t) * L * q * 0.8) for q in (0, 0.35, 0.7, 1.0)]
            for a, b, k in zip(p, p[1:], (1.0, 0.8, 0.5)):
                d.line([(a[0] * SS, a[1] * SS), (b[0] * SS, b[1] * SS)], fill=tuple(int(v) for v in c) + (255,), width=max(1, int(w * k * SS)))
    return np.asarray(im.resize((W, H), Image.LANCZOS), np.float32)


def bleed(cell):
    """colour under the transparent texels = nearest opaque colour (mip maps and filtering show no dark rim)"""
    a = cell[..., 3]
    i = ndi.distance_transform_edt(a < 128, return_distances=False, return_indices=True)
    out = cell.copy()
    out[..., :3] = np.where((a < 200)[..., None], cell[..., :3][i[0], i[1]], cell[..., :3])
    out[:3, :, 3] = out[:, :3, 3] = out[:, -3:, 3] = 0          # nothing touches the neighbouring cell
    return out


def main():
    dry = [(122, 88, 46), (104, 70, 36), (140, 108, 60), (88, 62, 38), (112, 104, 58)]
    pink = [(196, 112, 140), (178, 92, 122), (206, 140, 158), (150, 96, 104)]
    clear = np.dstack([np.full((H, W, 3), 96.0, np.float32), np.zeros((H, W), np.float32)])
    cells = [scatter(clear, 3, 640, lambda g: g.uniform(2.6, 6.5), lambda g: np.array([132, 127, 117]) * g.uniform(0.68, 1.2), 0.12), soil(20, False),
             soil(30, True), leaves(41, 210, dry, 27, 0.10),
             leaves(43, 60, dry, 30, 0.0), moss(50),
             grass(60), leaves(70, 330, pink, 8.5, 0.0, 0.8)]
    out = np.zeros((1024, 1024, 4), np.float32)
    for k, c in enumerate(cells):
        y, x = (k // 2) * H, (k % 2) * W
        out[y:y + H, x:x + W] = bleed(c)
    Image.fromarray(np.clip(np.round(out), 0, 255).astype(np.uint8), "RGBA").save(OUT)
    print("wrote", os.path.basename(OUT), "cover per cell", [round(float((c[..., 3] > 127).mean()), 2) for c in cells])


if __name__ == "__main__":
    main()
