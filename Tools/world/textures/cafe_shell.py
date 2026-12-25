"""cafe_shell.py - the surfaces of the café that are built in: floors, plaster, wallcloth, ceilings, panelling, bricks, the marks on them and the wear map of
the whole ground floor (asset quality, buildings, package P10). cafe.py runs it; alone:

    /home/user/bpyvenv/bin/python Tools/world/textures/cafe_shell.py [name ...]

Own work only: numpy and Pillow with fixed seeds, no pictures from outside. What each one is modelled on (sizes, wear) is in
Design/AssetQuality/buildings/research/F5_F10_shops_cafe.md, section 5. Sizes in the headers are what ONE repeat covers.
The rule for all of them: nothing in a repeating picture that the eye can find again (no single crack, no single stain). What happens once lies in the wear map
(floors: Cafe_FloorWear, one picture over the plan) or is a mark of its own (Cafe_Marks, laid on the wall by Tools/world/cafe/cafe_shell.py).
"""
import json
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from cafe import TEX, fbm, normal_from_height, save, tnoise, to_img, log


# ------------------------------------------------------------------------------------------------ helpers
def blur(a, r):
    """Soft copy of a tileable field (box, three times: close to a Gaussian)."""
    r = max(1, int(r))
    for ax in (0, 1):
        for _ in range(3):
            c = np.cumsum(np.concatenate([np.take(a, range(a.shape[ax] - r - 1, a.shape[ax]), ax), a, np.take(a, range(0, r), ax)], ax), ax)
            n = a.shape[ax]; a = (np.take(c, range(2 * r + 1, 2 * r + 1 + n), ax) - np.take(c, range(0, n), ax)) / (2 * r + 1)
    return a


def ramp(t, cs):
    """Colour along a list of (place 0-1, rgb)."""
    t = np.clip(t, 0, 1); xs = [c[0] for c in cs]
    return np.stack([np.interp(t, xs, [c[1][k] for c in cs]) for k in range(3)], -1)


def small(img, n):
    return img.resize((n, n), Image.LANCZOS)


# ------------------------------------------------------------------------------------------------ floors
def tile_grey():
    """Light-grey 600 mm porcelain, 2048 px = 2.4 m (4 x 4). Every tile is cut from another place of one cement-look slab and turned, so the clouds stop at the joints: that is
    what tells a laid floor from a printed one. Joints 3 mm, grey, each stretch dirtier or cleaner than the next; edges eased; every tile a little out of true (lean)."""
    n, k = 2048, 4; r = np.random.default_rng(1101); px = n // k
    slab = 0.55 * fbm(n, 5, r, 5) + 0.45 * fbm(n, 3, r, 4, aniso=(3, 1)); fine = fbm(n, 90, r, 3); speck = np.maximum(tnoise(n, 700, 700, r) - 0.80, 0) * 2.0
    v = np.zeros((n, n)); g = np.zeros((n, n, 2))
    for i in range(k):
        for j in range(k):
            y, x = int(r.integers(n)), int(r.integers(n)); c = np.roll(slab, (-y, -x), (0, 1))[:px, :px]; f = np.roll(fine, (-y, -x), (0, 1))[:px, :px]
            c = c[::-1, ::-1] if r.random() < 0.5 else c
            v[i * px:(i + 1) * px, j * px:(j + 1) * px] = 0.800 + r.uniform(-0.020, 0.020) + 0.085 * (c - 0.5) + 0.030 * (f - 0.5)
            g[i * px:(i + 1) * px, j * px:(j + 1) * px] = r.uniform(-0.9, 0.9, 2)                                    # its tilt, degrees
    v -= 0.10 * speck
    yy, xx = np.mgrid[0:n, 0:n] + 0.5; ex = np.minimum(xx % px, px - xx % px); ey = np.minimum(yy % px, px - yy % px); nick = tnoise(n, 260, 260, r)
    e = np.minimum(ex, ey) - 2.2 * np.maximum(nick - 0.80, 0) * 8 * (tnoise(n, 30, 30, r) > 0.62)                    # an edge knocked off here and there
    dirt = fbm(n, 7, r, 3); joint = np.clip(1.9 - e, 0, 1)
    v = v * (1 - 0.05 * np.clip(1 - (e - 1.8) / 5, 0, 1)); v = v * (1 - joint) + (0.40 + 0.34 * dirt) * joint
    col = np.stack([v * 0.930, v * 0.928, v * (0.920 - 0.035 * joint)], -1)
    h = np.clip((e - 0.9) / 3.2, 0, 1) ** 0.7 + 0.10 * fine + 0.5 * blur(fbm(n, 24, r, 2), 6)                       # the glaze is never quite flat
    nrm = np.asarray(normal_from_height(h, 1.6)).astype(np.float64); nrm[..., 0] += 127 * np.sin(np.radians(g[..., 0])) * (1 - joint); nrm[..., 1] += 127 * np.sin(np.radians(g[..., 1])) * (1 - joint)
    save("TileGrey", to_img(col), small(Image.fromarray(np.clip(nrm + 0.5, 0, 255).astype(np.uint8), "RGB"), 1024))


def anti_slip():
    """Grey 300 mm anti-slip tile, 1024 px = 1.2 m: raised studs worn bright on top, black dirt round their feet and in the joints."""
    n, k = 1024, 4; r = np.random.default_rng(1102); px = n // k; yy, xx = np.mgrid[0:n, 0:n] + 0.5
    d = np.hypot((xx % 32) - 16, (yy % 32) - 16); stud = np.clip((6.2 - d) / 1.6, 0, 1); foot = np.exp(-((d - 7.6) / 1.7) ** 2)
    cloud, fine, dirt = fbm(n, 5, r, 4), fbm(n, 110, r, 2), fbm(n, 9, r, 4); v = 0.545 + 0.07 * (cloud - 0.5) + 0.05 * (fine - 0.5)
    for i in range(k):
        for j in range(k):
            v[i * px:(i + 1) * px, j * px:(j + 1) * px] += r.uniform(-0.022, 0.022)
    e = np.minimum(np.minimum(xx % px, px - xx % px), np.minimum(yy % px, px - yy % px)); joint = np.clip(2.6 - e, 0, 1)
    v = v + 0.055 * stud * (0.5 + dirt) - 0.13 * foot * np.clip(dirt * 1.6 - 0.25, 0, 1); v = v * (1 - joint) + (0.24 + 0.16 * dirt) * joint
    col = np.stack([v * 0.85, v * 0.85, v * 0.825], -1); h = stud * 0.9 + np.clip((e - 1.6) / 3, 0, 1) * 1.2 + 0.08 * fine
    save("AntiSlip", to_img(col), normal_from_height(h, 1.5))


def checker():
    """Black and cream vinyl tiles of 300 mm, 1024 px = 1.2 m: marbling pressed into each tile, its direction turned from tile to tile as they are laid."""
    n, k = 1024, 4; r = np.random.default_rng(1103); px = n // k; big = fbm(n, 4, r, 5, aniso=(5, 1)); big2 = fbm(n, 6, r, 5, aniso=(4, 1)); col = np.zeros((n, n, 3)); fine = fbm(n, 160, r, 2)
    for i in range(k):
        for j in range(k):
            y, x = int(r.integers(n)), int(r.integers(n)); a = np.roll(big, (-y, -x), (0, 1))[:px, :px]; b = np.roll(big2, (-x, -y), (0, 1))[:px, :px]
            if (i + j) % 2:
                a, b = a.T, b.T
            m = np.clip((a - 0.52) * 5, 0, 1) * 0.6 + np.clip((b - 0.55) * 7, 0, 1) * 0.4; t = r.uniform(-0.02, 0.02)
            c = np.array([0.88, 0.835, 0.73]) * (1 + t - 0.16 * m[..., None] * np.array([0.8, 1.0, 1.3])) if (i + j) % 2 == 1 else np.array([0.085, 0.083, 0.088]) + (0.10 * m + t * 0.5)[..., None] * np.array([1.0, 0.98, 0.92])
            col[i * px:(i + 1) * px, j * px:(j + 1) * px] = c
    yy, xx = np.mgrid[0:n, 0:n] + 0.5; e = np.minimum(np.minimum(xx % px, px - xx % px), np.minimum(yy % px, px - yy % px)); joint = np.clip(1.5 - e, 0, 1)[..., None]
    col = (col + 0.02 * (fine - 0.5)[..., None]) * (1 - 0.65 * joint) + 0.05 * joint
    save("Checker", to_img(col), normal_from_height(np.clip(e / 2.2, 0, 1) + 0.25 * blur(fbm(n, 40, r, 2), 3), 1.1))


def wood_board(w, h, r, rings=(9, 17)):
    """One board, h px across and w px long, cut out of a tree: distance to the heart gives the rings, a slope along the board gives the arches (cathedral grain).
    -> (ring 0-1: early to late wood, fine pores 0-1). Not tileable: a board has two ends."""
    y = (np.arange(h) / h - 0.5)[:, None]; x = (np.arange(w) / w)[None, :]
    def slow(cx, cy):
        g = r.random((cy + 1, cx + 1)); gx = np.linspace(0, cx, w); gy = np.linspace(0, cy, h); x0 = np.minimum(gx.astype(int), cx - 1); y0 = np.minimum(gy.astype(int), cy - 1); fx = gx - x0; fy = (gy - y0)[:, None]; fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)
        return (g[y0][:, x0] * (1 - fx) + g[y0][:, x0 + 1] * fx) * (1 - fy) + (g[y0 + 1][:, x0] * (1 - fx) + g[y0 + 1][:, x0 + 1] * fx) * fy - 0.5
    heart = r.uniform(-0.55, 0.55); depth = r.uniform(0.05, 0.5) + r.uniform(-0.55, 0.55) * x + 0.25 * slow(2, 1); d = np.sqrt((y - heart + 0.20 * slow(3, 1) + 0.03 * slow(9, 3)) ** 2 + depth ** 2)
    p = d * r.uniform(*rings) + 0.25 * slow(5, 2); f = p - np.floor(p); ring = np.where(f < 0.80, (f / 0.80) ** 2.4, (1 - f) / 0.20)                      # slowly darker, then a sharp edge
    pores = slow(max(4, int(w / 26)), max(4, h // 2)) * 0.6 + slow(max(4, int(w / 9)), h - 1) * 0.4 + 0.5
    return ring, pores


def planks():
    """Dark stained oak boards of 143 mm, waxed over old varnish, 2048 px = 2.0 m (14 rows): boards of differing length, tone and cut, open V joints with dust in some of them,
    boards a little cupped (each one catches a lamp for itself), scratches across the grain where the stain is gone."""
    n, rows = 2048, 14; r = np.random.default_rng(1104); col = np.zeros((n, n, 3)); h = np.zeros((n, n)); edges = [round(i * n / rows) for i in range(rows + 1)]
    stains = (((0.105, 0.062, 0.038), (0.300, 0.185, 0.112)), ((0.090, 0.058, 0.040), (0.262, 0.172, 0.115)), ((0.125, 0.070, 0.038), (0.352, 0.212, 0.118)), ((0.100, 0.054, 0.034), (0.290, 0.160, 0.095)))
    for i in range(rows):
        y0, y1 = edges[i], edges[i + 1]; b = y1 - y0; cuts = sorted(r.choice(np.arange(160, n - 160), 2, replace=False)); cuts = [cuts[0], max(cuts[1], cuts[0] + 420) % n]; cuts.sort()
        for q in range(2):
            x0 = cuts[q]; w = (cuts[(q + 1) % 2] - x0) % n or n; ring, pores = wood_board(w, b, r); c0, c1 = stains[int(r.integers(len(stains)))]; tone = r.uniform(0.80, 1.24)
            t = np.clip(0.74 - 0.55 * ring + 0.55 * (pores - 0.5), 0, 1)[..., None]; c = (np.array(c0) * (1 - t) + np.array(c1) * t) * tone; yy = (np.arange(b) + 0.5) / b * 2 - 1
            e = np.minimum(np.arange(b) + 0.5, b - np.arange(b) - 0.5)[:, None]; ex = np.minimum(np.arange(w) + 0.5, w - np.arange(w) - 0.5)[None, :]; gap = r.uniform(0.9, 2.3)
            e = np.minimum(e, ex + 0.4); dust = 0.75 * (r.random() < 0.35); g = np.clip(gap + 0.6 - e, 0, 1)[..., None]
            c = c * (1 - 0.30 * np.clip(1 - (e - gap) / 4, 0, 1)[..., None]); c = c * (1 - g) + (np.array([0.030, 0.022, 0.018]) + dust * np.array([0.11, 0.10, 0.09])) * g
            hh = np.clip((e - gap * 0.6) / 3.5, 0, 1) * 2.2 - r.uniform(0.3, 2.0) * 1.6 * (yy[:, None] ** 2) * (1 if r.random() < 0.8 else -1) - 0.10 * ring + 0.10 * pores + r.uniform(-0.25, 0.25)
            ix = (x0 + np.arange(w)) % n; col[y0:y1, ix] = c; h[y0:y1, ix] = hh
    # scratches and dents: mostly along the way people walk and chairs are pushed, thin, short, light where the stain is through
    im = Image.new("L", (n, n), 0); d = ImageDraw.Draw(im); q = random.Random(1105)
    for _ in range(420):
        x, y, a, l = q.uniform(0, n), q.uniform(0, n), q.gauss(0, 0.5) + (math.pi / 2 if q.random() < 0.35 else 0), q.uniform(14, 150) * q.random() + 8; s = q.uniform(-0.3, 0.3) / max(l, 1); v = int(q.uniform(30, 120))
        p = [(x + math.cos(a + s * t * l / 5) * l * t / 5, y + math.sin(a + s * t * l / 5) * l * t / 5) for t in range(6)]
        for ox in (-n, 0, n):
            for oy in (-n, 0, n):
                if -160 < p[0][0] + ox < n + 160 and -160 < p[0][1] + oy < n + 160:
                    d.line([(u + ox, w + oy) for u, w in p], fill=v, width=1)
    s = (np.asarray(im) / 255.0)[..., None]; film = fbm(n, 5, r, 4); col = col * (0.94 + 0.12 * film[..., None]); col = col * (1 - s) + np.array([0.33, 0.24, 0.165]) * s
    save("PlankDark", to_img(col), small(normal_from_height(h - 0.9 * s[..., 0], 1.0), 1024))


# ------------------------------------------------------------------------------------------------ walls and ceilings
def plaster():
    """Cream plaster of 1979, thrown on and drawn once with the trowel, 1024 px = 1.6 m: wide arcs over one another, each a shallow dish with a soft ridge along the side where the
    trowel left it, some of it struck flat again; smoke lies in the hollows. Neutral; the material tints it. Relief 1 to 2 mm: it shows at 2 m and is gone at 8."""
    n = 1024; r = random.Random(1110); g = np.random.default_rng(1110); h = 0.8 * fbm(n, 4, g, 3); wob = fbm(n, 12, g, 3)
    for _ in range(330):
        l, w = r.uniform(150, 330), r.uniform(70, 150); a = r.gauss(0.5, 0.45) if r.random() < 0.75 else r.uniform(0, math.pi); cx, cy = r.uniform(0, n), r.uniform(0, n); m = int(l / 2 + w / 2) + 4
        yy, xx = np.mgrid[-m:m, -m:m]; iy = (int(cy) + np.arange(-m, m)) % n; ix = (int(cx) + np.arange(-m, m)) % n; q = (wob[np.ix_(iy, ix)] - 0.5) * 34
        u = xx * math.cos(a) + yy * math.sin(a) + q * 0.6; v = -xx * math.sin(a) + yy * math.cos(a) + r.uniform(-0.0024, 0.0024) * u * u + q
        t = np.clip((l / 2 - np.abs(u)) / 46, 0, 1) * np.clip((w / 2 - np.abs(v)) / 13, 0, 1); t = t * t * (3 - 2 * t); along = np.clip(0.55 + 0.45 * np.sin(u / l * 5 + r.uniform(0, 6)), 0, 1)
        lip = np.exp(-((v - w / 2 + 15) / 7.0) ** 2) * 0.30 * along; base = r.uniform(0.25, 0.75) + 0.0016 * v
        k = t * r.uniform(0.45, 0.85); old = h[np.ix_(iy, ix)]; h[np.ix_(iy, ix)] = old * (1 - k) + (base + lip) * k
    flat = np.clip((fbm(n, 5, g, 3) - 0.46) * 5, 0, 1); h = blur(h, 2); h = h * (1 - 0.6 * flat) + blur(h, 26) * 0.6 * flat
    grain = fbm(n, 200, g, 2); h = h + 0.09 * (grain - 0.5) + 0.05 * (fbm(n, 60, g, 2) - 0.5); hollow = np.clip((blur(h, 11) - h) * 4.0, -1, 1); cloud = fbm(n, 4, g, 4)
    v = 0.955 - 0.055 * np.maximum(hollow, 0) + 0.018 * np.maximum(-hollow, 0) + 0.050 * (cloud - 0.5) + 0.03 * (grain - 0.5)
    col = np.stack([v, v * (0.992 - 0.02 * np.maximum(hollow, 0)), v * (0.968 - 0.06 * np.maximum(hollow, 0))], -1)
    save("Plaster", to_img(col), normal_from_height(h, 6.0))


def spray():
    """Sprayed ceiling of the same year, 512 px = 0.64 m: grains of 2 to 5 mm thrown on wet, some fallen off, browner in between."""
    n = 512; r = np.random.default_rng(1111); h = np.zeros((n, n)); q = random.Random(1111)
    for _ in range(13000):
        s = q.uniform(1.0, 2.9) * (1.5 if q.random() < 0.08 else 1); x, y, m = q.uniform(0, n), q.uniform(0, n), int(s * 2) + 2; yy, xx = np.mgrid[-m:m + 1, -m:m + 1]; b = np.clip(1.15 - ((xx * q.uniform(0.7, 1.2)) ** 2 + (yy * q.uniform(0.7, 1.2)) ** 2) / (s * s), 0, 1) ** 0.5 * s * 0.42
        iy, ix = (int(y) + np.arange(-m, m + 1)) % n, (int(x) + np.arange(-m, m + 1)) % n; h[np.ix_(iy, ix)] = np.maximum(h[np.ix_(iy, ix)], b)
    low = np.clip(1 - h / 0.9, 0, 1); cloud = fbm(n, 4, r, 3); v = 0.955 - 0.075 * low + 0.05 * (cloud - 0.5)
    save("Spray", to_img(np.stack([v, v * (0.99 - 0.02 * low), v * (0.955 - 0.05 * low)], -1)), normal_from_height(h, 1.5))


def wall_cloth():
    """Vinyl wallcloth (ビニールクロス) and emulsion over it, 1024 px = 1.84 m, two widths of 92 cm: the fine woven grain, the butt joint at every 92 cm that opened a hair and
    yellowed. The same picture serves the painted plasterboard. Neutral; the materials tint it."""
    n = 1024; r = np.random.default_rng(1112); cloud = fbm(n, 3, r, 4); roll = fbm(n, 190, r, 2); warp = tnoise(n, 340, 28, r) * 0.5 + tnoise(n, 28, 340, r) * 0.5
    v = 0.957 + 0.035 * (roll - 0.5) + 0.055 * (cloud - 0.5) + 0.045 * (warp - 0.5); x = np.arange(n) + 0.5; d = np.minimum(np.abs((x - 6) % (n / 2)), n / 2 - np.abs((x - 6) % (n / 2)))[None, :]; torn = tnoise(n, 1, 13, r) + 0.5 * tnoise(n, 1, 61, r); torn = torn[:, :1]
    line = np.clip(1.25 - d, 0, 1) * np.clip(torn * 1.3 - 0.55, 0, 1); shade = np.exp(-d / 9) * np.clip(torn - 0.35, 0, 1)
    v = v * (1 - 0.23 * line) * (1 - 0.022 * shade); c = np.stack([v, v * (0.991 - 0.012 * shade), v * (0.966 - 0.045 * shade)], -1)
    save("WallPaint", to_img(c), normal_from_height(warp * 0.75 + roll * 0.45 + cloud * 3 + np.exp(-d / 3.0) * 0.5 * np.clip(torn, 0, 1) - line * 0.7, 1.2))


def ceiling_board():
    """Gypsum boards with the worm-track pattern (ジプトーン), 455 x 910 mm, screwed in the pattern, 1024 px = 1.82 m (4 x 2 boards): V joints, screw heads as pale dots, pits in
    three sizes. Neutral."""
    n = 1024; r = random.Random(1113); g = np.random.default_rng(1113); im = Image.new("L", (n * 2, n * 2), 0); d = ImageDraw.Draw(im); S = 2; pw, ph = n * S // 4, n * S // 2
    for bx in range(4):
        for by in range(2):
            for _ in range(330):
                x, y = (bx + r.uniform(0.035, 0.965)) * pw, (by + r.uniform(0.02, 0.98)) * ph; a = r.uniform(0, math.pi); l = r.choice((0, 0, 6, 12, 19)) * r.uniform(0.7, 1.2); p = [(x, y)]; w = r.choice((2, 3, 3, 4))
                for _ in range(3):
                    a += r.uniform(-0.7, 0.7); p.append((p[-1][0] + math.cos(a) * l / 3 * S, p[-1][1] + math.sin(a) * l / 3 * S))
                f = r.randint(110, 255)
                if l:
                    d.line(p, fill=f, width=w, joint="curve")
                else:
                    d.ellipse((x - w, y - w, x + w, y + w), fill=f)
    pit = np.asarray(im.resize((n, n), Image.LANCZOS)) / 255.0; cloud = fbm(n, 3, g, 4); fine = fbm(n, 150, g, 2); v = 0.960 + 0.04 * (cloud - 0.5) + 0.02 * (fine - 0.5); yy, xx = np.mgrid[0:n, 0:n] + 0.5
    ex = np.minimum(xx % (n / 4), n / 4 - xx % (n / 4)); ey = np.minimum(yy % (n / 2), n / 2 - yy % (n / 2)); e = np.minimum(ex, ey); joint = np.clip(1.9 - e, 0, 1)
    for i in range(4):
        for j in range(2):
            v[j * n // 2:(j + 1) * n // 2, i * n // 4:(i + 1) * n // 4] *= r.uniform(0.985, 1.012)
    v = v * (1 - 0.40 * pit) * (1 - 0.36 * joint)
    save("CeilBoard", to_img(np.stack([v, v * 0.992, v * (0.968 - 0.02 * joint)], -1)), small(normal_from_height(np.clip(e / 4.5, 0, 1) * 2.4 - pit * 1.6 + fine * 0.1, 1.2), 512))


def dado():
    """Washable paint of the back rooms up to 1.1 m, 1024 px = 2 m x 1.1 m (v = height), a darker line on top: brushed on by hand over an older cream coat that shows where boxes
    knocked it off. Only what is everywhere is in here; the single scrapes are marks (Cafe_Marks)."""
    n = 1024; r = np.random.default_rng(1114); z = (1 - (np.arange(n) + 0.5) / n)[:, None] * 1.1; cloud = fbm(n, 4, r, 4); brush = tnoise(n, 260, 7, r) * 0.6 + tnoise(n, 520, 13, r) * 0.4; fine = fbm(n, 130, r, 2)
    col = np.array([0.415, 0.495, 0.435])[None, None, :] * (0.97 + 0.10 * (cloud - 0.5) + 0.07 * (brush - 0.5) + 0.03 * (fine - 0.5))[..., None]
    mop = np.exp(-z / 0.055) * (0.6 + 0.8 * cloud) + 0.35 * np.exp(-z / 0.24) * cloud; col = col * (1 - 0.30 * np.clip(mop, 0, 1))[..., None] + np.array([0.09, 0.075, 0.055]) * (0.30 * np.clip(mop, 0, 1))[..., None]
    edge = 1.060 + 0.0022 * (tnoise(n, 60, 1, r)[0] - 0.5); line = np.clip((z - edge[None, :]) * 700, 0, 1)[..., None]; col = col * (1 - line) + np.array([0.165, 0.215, 0.192]) * (0.93 + 0.14 * brush)[..., None] * line
    save("Dado", to_img(col), normal_from_height(brush * 0.55 + cloud * 2 + np.clip((z - 1.058) * 500, 0, 1) * 0.8, 0.9))


def walnut():
    """Walnut veneer, 1024 px = 1 m x 1.1 m (v = height), grain upright in leaves of 125 to 250 mm laid side by side: the panels, stiles and doors of the old half; their mouldings
    are geometry. And the dark stained timber of beams and frames, 1024 px = 1 m, grain along u."""
    n = 1024
    def leaves(r, cuts, c0, c1, tones, rings):
        col = np.zeros((n, n, 3)); h = np.zeros((n, n)); x = 0
        for w in cuts:
            ring, pores = wood_board(n, w, r, rings); k = np.arange(n); m = np.minimum(k, n - k) / 90.0; m = np.clip(m, 0, 1)[None, :]; ring = ring * m + ring[:, ::-1] * (1 - m) * 0.5 + ring * (1 - m) * 0.5       # its ends meet when it repeats
            t = np.clip(0.66 - 0.40 * ring + 0.70 * (pores - 0.5), 0, 1)[..., None]; c = (np.array(c0) * (1 - t) + np.array(c1) * t) * r.uniform(*tones); col[x:x + w] = c; h[x:x + w] = pores * 0.35 - ring * 0.25; x += w
        return col, h
    r = np.random.default_rng(1115); col, h = leaves(r, (128, 176, 152, 208, 168, 192), (0.098, 0.054, 0.031), (0.335, 0.200, 0.118), (0.88, 1.10), (17, 30)); film = fbm(n, 4, r, 4); col = np.transpose(col, (1, 0, 2)) * (0.95 + 0.10 * film)[..., None]
    save("Walnut", to_img(col), normal_from_height(h.T, 0.6))
    r = np.random.default_rng(1116); col, h = leaves(r, (232, 184, 256, 160, 192), (0.066, 0.042, 0.028), (0.250, 0.155, 0.097), (0.88, 1.10), (13, 24)); film = fbm(n, 5, r, 4)
    im = Image.new("L", (n, n), 0); d = ImageDraw.Draw(im); q = random.Random(1117)      # drying checks along the grain
    for _ in range(46):
        x, y, l = q.uniform(0, n), q.uniform(6, n - 6), q.uniform(30, 260); p = [(x + l * t / 6, y + q.uniform(-1.6, 1.6) + t * q.uniform(-0.6, 0.6)) for t in range(7)]
        for o in (0, -n):
            d.line([(a + o, b) for a, b in p], fill=q.randint(90, 230), width=1)
    s = (np.asarray(im) / 255.0)[..., None]; col = col * (0.93 + 0.14 * film)[..., None] * (1 - 0.6 * s); save("WalnutPlain", to_img(col))


def brick_tile():
    """Glazed brick tiles of the siphon wall and the foot of the outer wall, 227 x 60 mm, joints 10 mm, 1024 px = 1.0 m: burnt darker at one end, some over-fired, edges eased, the
    joints struck back and smoked."""
    n = 1024; r = np.random.default_rng(1118); col = np.zeros((n, n, 3)); h = np.zeros((n, n)); cloud, fine = fbm(n, 9, r, 4), fbm(n, 150, r, 2); rows, per = 14, 4; bh, bw = n / rows, n / per; j = 10
    dirt = fbm(n, 6, r, 3); col[:] = (np.array([0.50, 0.465, 0.415]) * (0.78 + 0.30 * dirt[..., None] + 0.22 * (fine[..., None] - 0.5))); h[:] = 0.12 * fine
    reds = ((0.52, 0.255, 0.170), (0.575, 0.300, 0.190), (0.46, 0.215, 0.150), (0.535, 0.285, 0.205), (0.36, 0.175, 0.135), (0.60, 0.345, 0.215)); yy, xx = np.mgrid[0:n, 0:n] + 0.5
    for a in range(rows):
        for b in range(per):
            x0, y0 = (b + 0.5 * (a % 2)) * bw, a * bh; dx = (xx - x0) % n; dy = yy - y0; w, hh = bw - j, bh - j; m = (dx < w) & (dy >= 0) & (dy < hh); c = np.array(reds[int(r.choice(6, p=(0.24, 0.20, 0.20, 0.18, 0.09, 0.09)))]) * r.uniform(0.92, 1.08); u = dx / w; burnt = np.clip((u if r.random() < 0.5 else 1 - u) * 1.5 - r.uniform(0.5, 1.6), 0, 1)
            e = np.minimum(np.minimum(dx, w - dx), np.minimum(dy, hh - dy)); k = (0.90 + 0.24 * (cloud - 0.5) * 2 * 0.6 + 0.12 * (fine - 0.5) - 0.30 * burnt); k = k * (1 - 0.20 * np.clip(1 - e / 5, 0, 1)); col[m] = (c * k[..., None])[m]; h[m] = (np.clip(e / 7, 0, 1) ** 0.6 * r.uniform(1.5, 2.1) + 0.5 * (cloud - 0.5) + 0.16 * fine + r.uniform(-0.004, 0.004) * dy)[m]
    save("BrickTile", to_img(col), normal_from_height(h, 1.9))


def awning():
    """Canvas of the awning, 512 px = 1.2 m wide x its whole slope (v = 0 at the edge over the street, 1 at the wall): seams every 0.6 m, sun-bleached towards the edge, rain that
    carried dust down the slope and dried in tongues, a dark hem."""
    n = 512; r = np.random.default_rng(1119); v = 1 - (np.arange(n) + 0.5)[:, None] / n; weave = tnoise(n, 256, 256, r); run = tnoise(n, 90, 3, r) * 0.6 + tnoise(n, 34, 2, r) * 0.4; cloud = fbm(n, 3, r, 4)
    t = 1.06 - 0.30 * v + 0.16 * (cloud - 0.5) + 0.07 * (weave - 0.5); col = np.array([0.335, 0.215, 0.140])[None, None, :] * t[..., None] + np.array([0.075, 0.066, 0.055]) * (np.clip((run - 0.5) * 3.2, 0, 1) * (1 - v) ** 0.7 * 0.9 + 0.25 * (1 - v) ** 4)[..., None]
    x = np.arange(n) + 0.5; d = np.abs((x + n / 4) % (n / 2) - n / 4)[None, :]; col = col * (1 - 0.28 * np.clip(1.6 - np.abs(d - 5), 0, 1) - 0.10 * (d < 5))[..., None]; col = col * (1 - 0.25 * (v < 0.035))[..., None]
    save("Awning", to_img(col))


# ------------------------------------------------------------------------------------------------ the wear map of the floors
def floor_wear():
    """One picture over the plan of the ground floor (x 0-12 m left to right, y 0 = shop front at the BOTTOM, 14 m; 1024 px): red = dirt that stays, green = scuffed dull, blue =
    the coat worn through to a paler ground. The shader IW/Interior lays it over all floors (_WEAR). The lanes follow the walk through the shop: door - register - pick-up - tables -
    toilets, and behind the bar register - machine - siphons - kitchen."""
    n = 1024; r = np.random.default_rng(1120); q = random.Random(1120); X = lambda x: x / 12 * n; Y = lambda y: n - y / 14 * n       # noqa: E731
    def lane(points, w, power=1.0):
        im = Image.new("L", (n, n), 0); d = ImageDraw.Draw(im); p = [(X(a), Y(b)) for a, b in points]; d.line(p, fill=int(255 * power), width=int(w / 12 * n), joint="curve")
        for a, b in (p[0], p[-1]):
            s = w / 24 * n; d.ellipse((a - s, b - s, a + s, b + s), fill=int(255 * power))
        return np.asarray(im.filter(ImageFilter.GaussianBlur(w / 12 * n * 0.30))) / 255.0
    way = np.maximum.reduce([lane([(10.85, -0.2), (10.85, 2.1), (9.4, 3.0), (6.0, 3.25), (3.2, 2.9), (2.75, 2.2)], 0.95), lane([(2.75, 2.2), (2.65, 4.6), (2.9, 6.6), (3.6, 7.7)], 0.85, 0.9), lane([(3.6, 7.75), (10.1, 7.75), (10.1, 10.9)], 0.75, 0.85),
                             lane([(6.0, 3.25), (6.35, 5.0), (6.2, 7.6)], 0.65, 0.65), lane([(9.0, 3.1), (9.3, 5.6), (9.6, 7.6)], 0.6, 0.5), lane([(3.6, 7.75), (4.15, 9.4), (4.15, 13.6)], 0.7, 0.8), lane([(10.1, 10.9), (8.7, 11.4), (8.7, 13.0)], 0.5, 0.6), lane([(10.1, 10.9), (10.65, 12.6)], 0.5, 0.6),
                             lane([(1.0, 1.4), (1.05, 4.0), (1.0, 9.9)], 0.62, 1.0), lane([(1.0, 12.0), (3.5, 12.0)], 0.7, 0.8), lane([(2.0, 11.6), (2.2, 13.0)], 0.7, 0.7), lane([(4.2, 12.0), (6.4, 12.0), (6.4, 11.2)], 0.6, 0.6)])
    stand = np.zeros((n, n))                                                  # where people stand: queue, register, machine, siphons, sink, basins
    for x, y, s, p in ((2.75, 2.2, 0.42, 1.0), (3.6, 3.0, 0.40, 0.7), (4.6, 3.15, 0.38, 0.5), (2.75, 5.9, 0.40, 0.8), (1.05, 2.1, 0.34, 1.0), (1.05, 4.7, 0.40, 1.0), (1.0, 8.4, 0.42, 0.9), (2.9, 12.0, 0.4, 0.9), (1.1, 11.5, 0.4, 0.8), (8.7, 12.7, 0.3, 0.7), (10.6, 12.6, 0.3, 0.7), (4.1, 10.15, 0.3, 0.8)):
        yy, xx = np.mgrid[0:n, 0:n]; stand = np.maximum(stand, p * np.exp(-(((xx - X(x)) / X(s)) ** 2 + ((yy - Y(y)) / X(s)) ** 2)))
    im = Image.new("L", (n, n), 0); d = ImageDraw.Draw(im); im2 = Image.new("L", (n, n), 0); d2 = ImageDraw.Draw(im2)        # chair legs: bundles of short arcs beside every table
    for tx, ty in ((4.9, 2.15), (4.9, 4.55), (7.45, 2.6), (7.45, 4.9), (8.9, 4.4), (4.1, 5.6), (5.9, 1.2), (3.6, 1.2), (8.3, 1.2), (6.2, 6.3), (8.6, 6.3)):
        for side in (-1, 1):
            for _ in range(26):
                cx, cy, s = X(tx + q.gauss(0, 0.20)), Y(ty + side * q.uniform(0.42, 0.95)), q.uniform(10, 46); a = q.uniform(0, 360); d.arc((cx - s, cy - s, cx + s, cy + s), a, a + q.uniform(16, 70), fill=q.randint(70, 230), width=1)
                if q.random() < 0.3:
                    d2.line((cx, cy, cx + q.uniform(-14, 14), cy + q.uniform(-22, 22)), fill=q.randint(110, 255), width=1)
    for _ in range(260):                                                      # rubber soles along the lanes
        x, y = q.uniform(20, n - 20), q.uniform(20, n - 20)
        if way[int(y), int(x)] > 0.4:
            a = q.uniform(0, math.pi); l = q.uniform(4, 15); d2.line((x, y, x + math.cos(a) * l, y + math.sin(a) * l), fill=q.randint(90, 235), width=1)
    chair = np.asarray(im.filter(ImageFilter.GaussianBlur(0.6))) / 255.0; black = np.asarray(im2) / 255.0; c1, c2, fine = fbm(n, 9, r, 5), fbm(n, 26, r, 4), tnoise(n, 400, 400, r)
    way = np.clip(way * (0.70 + 0.75 * (c1 - 0.25)), 0, 1); dull = np.clip(way * 0.62 + stand * 0.45 + chair * 0.75 + 0.22 * np.clip(c2 - 0.5, 0, 1) * 2, 0, 1)
    room = Image.new("L", (n, n), 0); d = ImageDraw.Draw(room)               # corners and edges no mop reaches: along the walls and under the fixed furniture
    for x0, x1, y0, y1 in ((0.2, 11.8, 0.1, 10.54), (0.2, 3.48, 10.66, 13.8), (3.6, 4.7, 10.66, 13.8), (4.82, 7.84, 10.66, 13.8), (7.96, 9.57, 11.82, 13.8), (9.69, 11.8, 11.82, 13.8), (7.96, 11.8, 10.66, 11.70)):
        d.rectangle((X(x0) + 3, Y(y1) + 3, X(x1) - 3, Y(y0) - 3), fill=255)
    room = np.asarray(room.filter(ImageFilter.GaussianBlur(5))) / 255.0; corner = np.clip((1 - room) * 1.7 - 0.15, 0, 1)
    splash = np.zeros((n, n)); im = Image.new("L", (n, n), 0); d = ImageDraw.Draw(im)        # coffee that dried: rings and drops at pick-up, machine and siphons
    for x, y, s, k in ((2.6, 5.7, 0.5, 22), (1.05, 4.6, 0.4, 26), (1.1, 8.6, 0.4, 18), (3.2, 7.6, 0.7, 14), (2.7, 12.2, 0.5, 20)):
        for _ in range(k):
            a, b, w = X(x + q.gauss(0, s)), Y(y + q.gauss(0, s)), q.uniform(0.7, 3.4); d.ellipse((a - w, b - w, a + w, b + w), fill=q.randint(60, 190)) if q.random() < 0.7 else d.ellipse((a - w * 1.6, b - w * 1.6, a + w * 1.6, b + w * 1.6), outline=q.randint(80, 190))
    splash = np.asarray(im.filter(ImageFilter.GaussianBlur(0.5))) / 255.0
    dirt = np.clip(corner * (0.45 + 0.7 * c1) + 0.20 * way * c2 + black * 0.75 + splash * 0.55 + 0.35 * np.clip(c1 - 0.58, 0, 1) * 2 + stand * 0.10, 0, 1)
    bare = np.clip(way * 0.60 + stand * 0.55 + chair * 0.35 - 0.35 + 0.5 * (c2 - 0.5) + 0.15 * (fine - 0.5), 0, 1)
    save("FloorWear", to_img(np.stack([dirt, dull, bare], -1)))


# ------------------------------------------------------------------------------------------------ marks: one picture, each cell used once or twice
CELLS = {}


def marks():
    """Cafe_Marks, 1024 px, with alpha: what happened once on a wall or a ceiling of the café. The cells go into Cafe_Marks_index.json ({name: [u0, v0, u1, v1], v up})."""
    N = 1024; out = np.zeros((N, N, 4))
    def put(name, x, y, w, h, rgb, a):
        CELLS[name] = [round((x + 1) / N, 6), round(1 - (y + h - 1) / N, 6), round((x + w - 1) / N, 6), round(1 - (y + 1) / N, 6)]
        e = np.minimum(np.minimum(np.arange(w) + 0.0, w - 1 - np.arange(w))[None, :], np.minimum(np.arange(h) + 0.0, h - 1 - np.arange(h))[:, None]); a = np.clip(a, 0, 1) * np.clip((e - 2) / 4, 0, 1)
        c = np.broadcast_to(np.asarray(rgb, float), (h, w, 3)); out[y:y + h, x:x + w, :3] = c; out[y:y + h, x:x + w, 3] = a
    def field(w, h, base, seed, octaves=4, aniso=(1, 1)):
        m = 512; f = fbm(m, base, np.random.default_rng(seed), octaves, aniso); return np.asarray(Image.fromarray((f * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)) / 255.0
    def drawing(w, h, fn, seed, soft=0.0):
        im = Image.new("L", (w * 2, h * 2), 0); fn(ImageDraw.Draw(im), random.Random(seed), w * 2, h * 2); im = im.resize((w, h), Image.LANCZOS); im = im.filter(ImageFilter.GaussianBlur(soft)) if soft else im; return np.asarray(im) / 255.0
    def grid(w, h):
        yy, xx = np.mgrid[0:h, 0:w]; return (xx + 0.5) / w, (yy + 0.5) / h
    # 1 chair backs and bags along a wall, 2.0 x 0.25 m; the rub is brighter in the middle (polished) with black rubber strokes
    for k, (x, y) in enumerate(((0, 0), (0, 100))):
        w, h = 512, 96
        def rub(d, r, W, H):
            for _ in range(150):
                a, b, l = r.uniform(0, W), H * (0.5 + r.gauss(0, 0.15)), r.uniform(10, 90) * r.random() + 6; s = r.gauss(0, 0.10); d.line((a, b, a + l, b + s * l + r.uniform(-2, 2)), fill=r.randint(40, 235), width=r.choice((1, 1, 2, 3)))
            for _ in range(12):
                a, b, l = r.uniform(0, W * 0.9), H * (0.5 + r.gauss(0, 0.12)), r.uniform(40, 170); d.line([(a, b), (a + l * 0.5, b + r.uniform(-5, 5)), (a + l, b + r.uniform(-9, 9))], fill=r.randint(120, 255), width=r.choice((2, 3, 4)))
        a = drawing(w, h, rub, 40 + k, 0.4); there = np.clip((field(w, h, 5, 50 + k, 3) - 0.40) * 4, 0, 1); put("rub%d" % (k + 1), x, y, w, h, (0.10, 0.085, 0.07), a * there * 0.62)
    # 2 bare rectangles where a picture hung, with the nail hole and its rust: a paler field, smoke stopped at the frame
    u, v = grid(160, 200); f = field(160, 200, 6, 61); e = np.minimum(np.minimum(u, 1 - u) * 160, np.minimum(v, 1 - v) * 200); a = np.clip((e - 10) / 1.5, 0, 1) * (0.46 + 0.14 * f); rim = np.exp(-((e - 9) / 2.2) ** 2) * 0.30; c = np.where((e > 9)[..., None], np.array([0.965, 0.905, 0.775]), np.array([0.30, 0.20, 0.10])); a = np.maximum(a, rim)
    nail = np.hypot((u - 0.5) * 160, (v - 0.13) * 200); a = np.maximum(a, np.clip(3.0 - nail, 0, 1) * 0.95); c = np.where((nail < 3.2)[..., None], np.array([0.14, 0.09, 0.05]), c); put("ghost", 520, 0, 160, 200, c, a)
    # 3 smoke and dust fan over a lamp / an air outlet (fades upwards), 0.6 x 0.6 m
    for k, x in enumerate((688, 856)):
        w = 164; u, v = grid(w, 200); f = field(w, 200, 5, 70 + k); r = np.hypot((u - 0.5) * (1.3 + 1.4 * v), (1 - v) * 0.95); a = np.clip(1 - r * 1.35, 0, 1) ** 1.6 * (0.45 + 0.9 * f) * 0.62; put("smoke%d" % (k + 1), x, 0, w, 200, (0.20, 0.135, 0.075), a)
    # 4 water that came through the ceiling once: tide lines, brown at the rim, 0.9 x 0.7 m
    w, h = 300, 236; u, v = grid(w, h); f1, f2 = field(w, h, 4, 80, 5), field(w, h, 9, 81, 4); d = np.hypot((u - 0.49) * 2.35, (v - 0.5) * 2.45) + (f1 - 0.5) * 0.75; a = np.zeros((h, w))
    for s, p, t in ((0.86, 0.60, 0.030), (0.66, 0.40, 0.022), (0.45, 0.28, 0.018)):
        a = np.maximum(a, p * np.exp(-(np.maximum(d - s, 0) / (t * 0.45)) ** 2) * np.exp(-(np.maximum(s - d, 0) / (t * 4)) ** 1.0))
    a = np.maximum(a, 0.15 * np.clip((0.88 - d) * 6, 0, 1)) * (0.65 + 0.7 * f2); put("water", 0, 204, w, h, (0.36, 0.225, 0.095), a)
    # 5 hairline crack from the corner of an opening, 0.5 x 0.75 m
    def crack(d, r, W, H):
        def go(x, y, a, l, w):
            p = [(x, y)]
            while l > 0:
                s = r.uniform(5, 17); a += r.gauss(0, 0.34); a = a * 0.93 + 0.07 * -0.95; x += math.cos(a) * s; y += math.sin(a) * s; p.append((x, y)); l -= s
                if r.random() < 0.045 and l > 60:
                    go(x, y, a + r.choice((-0.8, 0.8)), l * 0.35, 1)
            for i in range(len(p) - 1):
                q = i / len(p); d.line((p[i], p[i + 1]), fill=int(255 * (1 - 0.55 * q)), width=max(1, int(round(w * (1 - q)))))
        go(4, H - 5, -0.75, H * 1.12, 3)
    a = drawing(150, 236, crack, 93); put("crack", 304, 204, 150, 236, (0.12, 0.085, 0.05), a * 0.75)
    # 6 a repaired place: filler and newer paint, squarish, its edge a brush's width, 0.5 x 0.4 m
    w, h = 220, 180; u, v = grid(w, h); f = field(w, h, 6, 95, 4); br = field(w, h, 5, 96, 3, (1, 14)); e = np.minimum(np.minimum(u, 1 - u) * w, np.minimum(v, 1 - v) * h) + (f - 0.5) * 34 + (br - 0.5) * 16; put("patch", 460, 204, w, h, np.stack([0.93 + 0.05 * br, 0.875 + 0.05 * br, 0.76 + 0.05 * br], -1), np.clip((e - 14) / 5, 0, 1) * 0.42)
    # 7 hands: beside a switch, on a door's edge and at a corner, 0.25 x 0.5 m
    for k, x in enumerate((688, 790)):
        w, h = 98, 200; u, v = grid(w, h); f, g = field(w, h, 5, 100 + k), field(w, h, 14, 104 + k); a = np.exp(-(((u - 0.5) / 0.25) ** 2 + ((v - 0.5) / 0.24) ** 2)) * np.clip(0.2 + 1.5 * (f - 0.25), 0, 1) * (0.6 + 0.8 * g); put("hand%d" % (k + 1), x, 204, w, h, (0.17, 0.125, 0.085), a * 0.55)
    # 8 kitchen grease: brown film running down in drops, 1.0 x 0.7 m
    w, h = 320, 200; u, v = grid(w, h); f = field(w, h, 5, 110); run = field(w, h, 5, 111, 4, (14, 1)); a = np.clip(1 - v * 1.05 + 0.7 * (run - 0.5), 0, 1) ** 1.3 * np.clip(np.minimum(u, 1 - u) * 6, 0, 1) * (0.4 + 0.9 * f); put("grease", 0, 444, w, h, (0.36, 0.225, 0.075), a * 0.62)
    # 9 a corner knocked by crates, plaster showing, 0.12 x 0.6 m; 10 scrapes of boxes and trolleys, 0.8 x 0.3 m
    w, h = 64, 236; u, v = grid(w, h); f = field(w, h, 5, 115, 5, (1, 4)); put("knock", 892, 204, w, h, np.stack([0.80 + 0.1 * f, 0.77 + 0.1 * f, 0.70 + 0.1 * f], -1), np.clip((np.clip(1 - np.abs(u - 0.5) * 2.2, 0, 1) * f - 0.27) * 14, 0, 1) * 0.9)
    def scrape(d, r, W, H):
        for _ in range(26):
            x, y, l, s = r.uniform(0, W * 0.8), H * r.uniform(0.12, 0.88), r.uniform(20, 190), r.gauss(-0.05, 0.10)
            for q in range(r.choice((1, 1, 2, 4))):
                d.line((x + q * 5, y + q * 5, x + l * r.uniform(0.7, 1), y + q * 5 + s * l), fill=r.randint(70, 255), width=r.choice((1, 2, 2, 4)))
    a = drawing(300, 110, scrape, 121); put("scrape", 324, 444, 300, 110, np.where((field(300, 110, 7, 122) > 0.52)[..., None], np.array([0.78, 0.75, 0.66]), np.array([0.09, 0.08, 0.07])), a * 0.8)
    # 11 dust under and behind an outlet of the ceiling: rays between the vanes, 0.9 x 0.9 m
    w = 200; u, v = grid(w, w); f = field(w, w, 6, 125); g = field(w, w, 22, 126); r1 = np.maximum(np.abs(u - 0.5), np.abs(v - 0.5)) * 2; a = np.exp(-(np.maximum(r1 - 0.56, 0) / 0.17) ** 1.2) * (r1 > 0.40) * (0.25 + 0.75 * f) * (0.6 + 0.8 * g); put("dust", 628, 444, w, w, (0.17, 0.125, 0.08), a * 0.70)
    # 12 tape and what it left, 0.3 x 0.3 m; 13 screw holes, filled and open, 0.3 x 0.3 m
    def tape(d, r, W, H):
        for x, y, a in ((0.2, 0.2, 0.1), (0.8, 0.2, -0.08), (0.2, 0.82, 0.05)):
            cx, cy, l, w2 = x * W, y * H, W * 0.13, H * 0.045; c, s = math.cos(a), math.sin(a); d.polygon([(cx + c * p * l - s * q * w2, cy + s * p * l + c * q * w2) for p, q in ((-1, -1), (1, -1), (0.96, 1), (-1, 1))], fill=r.randint(150, 230))
    put("tape", 832, 444, 96, 96, (0.80, 0.70, 0.46), drawing(96, 96, tape, 131) * 0.75)
    def holes(d, r, W, H):
        for x, y in ((0.2, 0.25), (0.8, 0.25), (0.2, 0.8), (0.79, 0.79)):
            d.ellipse((x * W - 5, y * H - 5, x * W + 5, y * H + 5), fill=255)
    put("holes", 928, 444, 96, 96, (0.07, 0.055, 0.04), drawing(96, 96, holes, 132) * 0.9)
    # 14 what the sun and the damp did to the sill and the foot of a wall: pale bloom, 1.0 x 0.25 m
    w, h = 324, 100; u, v = grid(w, h); f = field(w, h, 5, 135, 5); a = np.clip(v * 1.3 - 0.35 + 0.9 * (f - 0.5), 0, 1) * np.clip(np.minimum(u, 1 - u) * 8, 0, 1); put("damp", 0, 648, w, h, (0.30, 0.235, 0.155), a * 0.55)
    # outside: runs below the cap of the sign board, each other and other lengths, 2.0 x 0.6 m; the shadow of an old sign on the tiles, 2.4 x 0.7 m; rust under a bolt
    w, h = 512, 160; u, v = grid(w, h); f = field(w, h, 5, 141, 5, (26, 1)); g = field(w, h, 4, 142, 4, (9, 1)); a = np.clip((f - 0.30 - 0.75 * v * (0.4 + g)) * 2.6, 0, 1) * (1 - v) ** 0.5; put("runs", 0, 752, w, h, (0.46, 0.45, 0.42), a * 0.60)
    w, h = 512, 160; u, v = grid(w, h); e = np.minimum(np.minimum(u, 1 - u) * w, np.minimum(v, 1 - v) * h); f = field(w, h, 5, 145, 4, (3, 1)); a = np.clip((e - 9) / 2, 0, 1) * 0.18 * (0.6 + 0.8 * f); c = np.full((h, w, 3), 0.96) * np.array([1.0, 0.985, 0.94])
    bolt = np.zeros((h, w)); rust = np.zeros((h, w)); yy, xx = np.mgrid[0:h, 0:w]
    for bx, by in ((40, 30), (178, 30), (334, 30), (472, 30), (40, 126), (178, 126), (334, 126), (472, 126)):
        rr = np.hypot(xx - bx, yy - by); bolt = np.maximum(bolt, np.clip(4.2 - rr, 0, 1)); dy = yy - by; rust = np.maximum(rust, np.where(dy > 0, np.exp(-(np.abs(xx - bx - 1.5 * np.sin(dy / 11 + bx)) / (2.2 + 0.03 * dy)) ** 2) * np.exp(-dy / (18 + (bx * 7 + by) % 23)), 0))
    a = np.maximum(a, rust * 0.75); c = np.where((rust > 0.14)[..., None], np.array([0.36, 0.17, 0.06]), c); a = np.maximum(a, bolt); c = np.where((bolt > 0.3)[..., None], np.array([0.13, 0.08, 0.05]), c); put("oldsign", 512, 752, w, h, c, a)
    w, h = 512, 100
    def drops(d, r, W, H):
        for _ in range(34):
            x, l, w2 = r.uniform(0, W), H * r.uniform(0.2, 0.95) * r.random() + 8, r.choice((2, 3, 5, 8)); d.line([(x, 0), (x + r.uniform(-2, 2), l * 0.6), (x + r.uniform(-3, 3), l)], fill=r.randint(60, 220), width=w2)
    put("drip", 512, 648, w, h, (0.115, 0.10, 0.08), drawing(w, h, drops, 151, 1.4) * (1 - grid(w, h)[1]) ** 0.6 * 0.75)
    # colour under alpha 0 = that of the nearest mark, or the mip levels draw a dark line round everything
    rgb = out[..., :3]; al = out[..., 3:]; d = os.path.join(TEX, "Cafe_Marks"); os.makedirs(d, exist_ok=True)
    Image.fromarray((np.clip(np.concatenate([rgb, al], -1), 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save(os.path.join(d, "Cafe_Marks_Color.png"))
    with open(os.path.join(d, "Cafe_Marks_index.json"), "w", encoding="utf-8") as f:
        json.dump(CELLS, f, indent=1, sort_keys=True); f.write("\n")
    log("Cafe_Marks", N, len(CELLS), "cells")


ALL = (tile_grey, anti_slip, checker, planks, plaster, spray, wall_cloth, ceiling_board, dado, walnut, brick_tile, awning, floor_wear, marks)


def main(names=()):
    for f in ALL:
        if not names or f.__name__ in names:
            f()


if __name__ == "__main__":
    main(sys.argv[1:])
