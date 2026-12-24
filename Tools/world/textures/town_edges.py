#!/usr/bin/env python3
"""town_edges.py - TownGround_EdgeAtlas: what has drifted over the borders of the ground (graphics loop r1, GR-9 / GR-11), 1024 x 1024 with alpha,
eight cells of 512 x 256 (1.2 x 0.6 m). The lower edge of a cell lies on the side the stuff comes from. Cells, row by row from the top:
  gravel | soil fan with a few stones          four upright grass tufts (P2, round 2) | dry leaves (drift along an edge)
  leaves (scattered) | moss  creeping grass | crape myrtle petals
Deterministic. Run: nice /home/user/bpyvenv/bin/python Tools/world/textures/town_edges.py   (10 s)"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

from town_wear import tile_band, rank01
from town_road import rubble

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


def chips(seed, share, bias, sizes=((0.024, 0.004), (0.019, 0.008), (0.014, 0.012))):
    """broken stone, each piece whole or not there at all; a dark rim on the side away from the light of the texture (none: the light is the scene's)"""
    h, r, deep = rubble(seed, sizes, 1.2, W, tilt=0.42)
    h, r, deep = h[:H], r[:H], deep[:H]
    _, k = np.unique(np.round(r[..., 0] * 1e7).astype(np.int64), return_inverse=True)
    k = k.reshape(H, W)
    near = ndi.mean(reach() + 0.30 * (field(seed + 3, 4, 30) - 0.5), k, np.arange(k.max() + 1))[k]
    on = (near > bias + (1 - bias) * r[..., 3] ** share) & (deep < 0.80)
    on = on & (ndi.uniform_filter(on.astype(np.float32), 3) > 0.45)
    t = 0.47 + 0.17 * (r[..., 1] - 0.5) * 2
    warm = 0.02 + 0.10 * (r[..., 2] - 0.3)
    c = np.stack([t * (1 + warm), t, t * (1 - warm)], -1) * (1 - 0.55 * np.clip(deep * 1.3 - 0.25, 0, 1))[..., None] * 255
    return solid(c.astype(np.float32), on * 255.0)


def soil(seed, stones):
    r, n, f = reach(), field(seed), field(seed + 1, 30, 200, 0.8)
    a = (r + 0.42 * n + 0.22 * f > 0.92).astype(np.float32)
    a = ndi.gaussian_filter(a, 0.7)
    c = np.array([88, 74, 55], np.float32) * (0.80 + 0.30 * n + 0.22 * f)[..., None]
    out = solid(c, a * 255)
    if stones:
        p = chips(seed + 5, 0.12, 0.42)
        k = (p[..., 3] > 127)[..., None]
        out = np.where(k, p, out)
    return out


def tufts(seed):
    """four grass tufts seen from the side, 0.3 m wide and up to 0.24 m high each: blades from one root, some dry, some bent over"""
    g = np.random.default_rng(seed)
    im = Image.new("RGBA", (W * SS, H * SS), (60, 72, 34, 0))
    d = ImageDraw.Draw(im)
    for q in range(4):
        x0 = (q + 0.5) * W / 4
        for _ in range(int(g.integers(26, 38))):
            lean, L, w = g.normal(0, 0.42), g.uniform(70, 225) * (1.0, 0.8, 0.95, 0.6)[q], g.uniform(2.6, 4.6)
            sag = g.uniform(0.1, 0.75) * (1 if lean > 0 else -1)
            c = np.array([[86, 102, 48], [70, 88, 38], [96, 108, 58], [134, 122, 74]][g.integers(4)]) * g.uniform(0.72, 1.12)
            x = x0 + g.normal(0, 9)
            p = [(x0 + 60 * math.tanh((x - x0 + math.sin(lean) * L * t + sag * L * 0.30 * t * t) / 72), H - 1 - math.cos(lean) * L * t * (1 - 0.28 * abs(sag) * t)) for t in np.linspace(0, 1, 7)]
            for a, b, t in zip(p, p[1:], np.linspace(1, 0.35, 6)):
                shade = 0.62 + 0.45 * (1 - (a[1] / H))                                   # darker at the root
                d.line([(a[0] * SS, a[1] * SS), (b[0] * SS, b[1] * SS)], fill=tuple(int(min(255, v * shade)) for v in c) + (255,), width=max(1, int(w * t * SS)))
    return np.asarray(im.resize((W, H), Image.LANCZOS), np.float32)


def leaves(seed, count, palette, length, bias, pw=0.42, sizes=(0.7, 1.25), nests=0, mould=0.0, crumbs=0, edge=(30, 24, 16)):
    """Leaves lying flat, each half lighter and half darker along its rib.
    nests: they lie in so many heaps of unequal size instead of evenly; mould: share of the heap whose ground is dark broken leaf and dust, so that no bare paving shines
    between the leaves; crumbs: bits of broken leaves at the edge of the heap (FR-732: sixty equal leaves at equal distances read as a stippled sticker from 5 m)."""
    g = np.random.default_rng(seed)
    im = Image.new("RGBA", (W * SS, H * SS), (70, 52, 30, 0))
    d = ImageDraw.Draw(im)
    r = reach()
    rim = ((20, W - 20), (18, H - 12)) if mould else ((14, W - 14), (14, H - 10))
    if nests:
        q = np.zeros((H, W))
        yy, xx = np.mgrid[0:H, 0:W]
        for k in range(nests):
            cx, cy, s = g.uniform(0.18, 0.82) * W, g.uniform(0.25, 0.75) * H, g.uniform(0.6, 1.3) * 0.10 * W * (1.5 if k == 0 else 1.0)
            q = np.maximum(q, (1.0 if k == 0 else g.uniform(0.45, 0.9)) * np.exp(-(((xx - cx) / (1.6 * s)) ** 2 + ((yy - cy) / s) ** 2)))
        r = np.clip(q, 0, 1) * np.clip(6 * reach(), 0, 1)
    if mould:
        if not nests:                                                                    # the lower border can lie free on the paving: ragged, 6 to 40 rows short of the cell's end (FR-753)
            r = r * np.clip((np.arange(H)[::-1][:, None] - 6 - 34 * field(seed + 11, 5, 60, 1.2)) / 10, 0, 1)
        n = field(seed + 9, 5, 60, 1.2)
        a = ndi.gaussian_filter((r + 0.95 * (n - 0.5) > 1 - mould).astype(np.float32), 1.0) > 0.5
        f = field(seed + 10, 30, 220, 0.6)
        c = np.array([74, 56, 36], np.float32) * (0.62 + 0.75 * f)[..., None]
        ground = Image.fromarray(np.clip(np.dstack([c, a * 255.0]), 0, 255).astype(np.uint8), "RGBA").resize((W * SS, H * SS), Image.BICUBIC)
        im.paste(ground.convert("RGB"), (0, 0), ground.split()[3]); im.putalpha(ground.split()[3])
        d = ImageDraw.Draw(im)
    for _ in range(crumbs):
        x, y = g.uniform(10, W - 10), g.uniform(10, H - 8)
        if r[int(y), int(x)] < 0.10 + 0.5 * g.random():
            continue
        s, t = g.uniform(1.6, 4.2), g.uniform(0, 6.283)
        c = np.array(palette[g.integers(len(palette))]) * g.uniform(0.7, 1.0)
        d.polygon([((x + math.cos(t + q) * s * g.uniform(0.6, 1.3)) * SS, (y + math.sin(t + q) * s * g.uniform(0.5, 1.0)) * SS) for q in (0, 1.4, 2.9, 4.4)], fill=tuple(int(v) for v in c) + (255,))
    k = 0
    while k < count:
        x, y = g.uniform(*rim[0]), g.uniform(*rim[1])
        if r[int(y), int(x)] < bias + (1 - bias) * g.random():
            continue
        k += 1
        L, t = length * g.uniform(*sizes), g.uniform(0, 2 * math.pi)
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
        d.polygon([(p[0] + 1.6 * SS, p[1] + 2.0 * SS) for p in up + dn[::-1]], fill=edge + (255,))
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
    cells = [chips(3, 0.75, 0.10), soil(20, True), tufts(30), leaves(41, 290, dry, 26, 0.10, sizes=(0.45, 1.5), mould=0.40, crumbs=420, edge=(46, 36, 24)),
             leaves(43, 36, dry, 28, 0.0, sizes=(0.45, 1.45), nests=4, mould=0.12, crumbs=150, edge=(66, 54, 40)), moss(50),
             grass(60), leaves(70, 330, pink, 8.5, 0.0, 0.8)]
    out = np.zeros((1024, 1024, 4), np.float32)
    for k, c in enumerate(cells):
        y, x = (k // 2) * H, (k % 2) * W
        out[y:y + H, x:x + W] = bleed(c)
    Image.fromarray(np.clip(np.round(out), 0, 255).astype(np.uint8), "RGBA").save(OUT)
    print("wrote", os.path.basename(OUT), "cover per cell", [round(float((c[..., 3] > 127).mean()), 2) for c in cells])


if __name__ == "__main__":
    main()
