#!/usr/bin/env python3
"""tex_earth.py - ground of the plants thread (family EARTH): eight tiles that IW/Earth mixes by height, each 1024 x 1024, two files.

  Plant_Earth<X>_Color.png   RGB albedo (no light painted in but a little depth between crumbs), A = height, evenly spread over 0..1, so that a share s of the pixels lies above 1 - s:
                             IW/Earth lets two grounds meet, and a thin layer end, along the crumbs and leaves themselves
  Plant_Earth<X>_Surf.png    512 x 512: R, G = normal x right, y up; B = how open a pixel is (1 = free, 0 = deep between crumbs); A = smoothness
  X       side of the tile   what
  Yard    2.0 m    trodden yard: grey-brown, fines gone, stones of 3 to 30 mm set in flush
  Soil    1.6 m    black ash soil of the plots, crumbs of 1 to 5 mm between rounded clods
  Crust   2.0 m    the same soil dried: pale skin with a net of fine cracks
  Lawn    1.4 m    zoysia from above: a third of it straw
  Straw   1.6 m    dry clippings and thatch over soil
  Moss    1.0 m    cushions and mats in a dry August: olive, brown at the edges
  Litter  2.0 m    closed layer of old evergreen leaves, twigs, bits
  Gravel  1.4 m    crushed grey stone, dust between the lower stones

Made of CC0 scans (ambientCG, Poly Haven: CREDITS_PLANTS.md), two or three laid into each other by height, turned, toned to colours measured on photographs (research/grass_herbs_ground.md 7.1), freed of
every blotch wider than a hand that would show the repeat. The scans (1.2 GB) are not in the repository; the script fetches what it needs into WORK.
  /home/user/bpyvenv/bin/python Tools/world/plants/tex_earth.py [names]     about 20 s a tile
"""
import glob
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
TEX = os.path.join(REPO, "Assets", "Iwatsuki", "Art", "Textures")
WORK = os.environ.get("EARTH_WORK", "/home/user/pw/work/earth/dl")
N, OUT = 2048, 1024
SIZE = {"Yard": 2.0, "Soil": 1.6, "Crust": 2.0, "Lawn": 1.4, "Straw": 1.6, "Moss": 1.0, "Litter": 2.0, "Gravel": 1.4}
# mean colour (0-255) each tile must have
MEAN = {"Yard": (122, 112, 96), "Soil": (61, 50, 39), "Crust": (98, 87, 71), "Lawn": (86, 88, 50), "Straw": (105, 93, 66), "Moss": (68, 77, 34), "Litter": (69, 55, 37), "Gravel": (87, 84, 78)}


# ---------------------------------------------------------------- the scans

def fetch(name):
    d = os.path.join(WORK, name)
    if glob.glob(d + "/*Color.jpg") or glob.glob(d + "/Diffuse.*"):
        return d
    os.makedirs(d, exist_ok=True)

    def get(url, out):
        subprocess.run(["curl", "-sSfL", "-m", "300", "--retry", "3", "-o", out, url], check=True)
    if name[0].isupper():                       # ambientCG
        z = os.path.join(d, "a.zip")
        get("https://ambientcg.com/get?file=%s_2K-JPG.zip" % name, z)
        subprocess.run(["unzip", "-oqj", z, "*.jpg", "-d", d], check=True)
        os.remove(z)
    else:                                       # Poly Haven
        get("https://api.polyhaven.com/files/" + name, d + "/files.json")
        with open(d + "/files.json", encoding="utf-8") as f:
            j = json.load(f)
        for k in ("Diffuse", "nor_gl", "Rough", "AO", "Displacement"):
            if k in j:
                r = j[k]["2k"]
                e = "png" if k == "Displacement" and "png" in r else "jpg" if "jpg" in r else "png"
                get(r[e]["url"], "%s/%s.%s" % (d, k, e))
    return d


class Scan:
    """c colour 0..1, h height 0..1, n normal (x right, y up), o openness, r roughness: all N x N and tileable; every method returns a new one"""

    def __init__(self, name=None, parts=None):
        if parts is not None:
            self.c, self.h, self.n, self.o, self.r = parts
            return
        d = fetch(name)

        def rd(*pats, mode="RGB"):
            for p in pats:
                g = glob.glob(os.path.join(d, p))
                if g:
                    im = Image.open(g[0])
                    if mode == "L":
                        a = np.asarray(im, np.float32)
                        a = a if a.ndim == 2 else a[..., 0]
                        a = a / (65535.0 if a.max() > 255 else 255.0)
                        return a if a.shape == (N, N) else np.asarray(Image.fromarray(a).resize((N, N), Image.LANCZOS), np.float32)
                    im = im.convert("RGB")
                    return np.asarray(im if im.size == (N, N) else im.resize((N, N), Image.LANCZOS), np.float32) / 255
            return None
        self.c = rd("*_Color.jpg", "Diffuse.*")
        self.h = rd("*_Displacement.jpg", "Displacement.*", mode="L")
        n = rd("*_NormalGL.jpg", "nor_gl.*")
        self.n = n[..., :2] * 2 - 1
        self.o = rd("*_AmbientOcclusion.jpg", "AO.*", mode="L")
        if self.o is None:
            self.o = np.ones((N, N), np.float32)
        self.r = rd("*_Roughness.jpg", "Rough.*", mode="L")

    def _map(self, f, turn=lambda n: n):
        return Scan(parts=(f(self.c), f(self.h), turn(f(self.n)), f(self.o), f(self.r)))

    def move(self, dy, dx):
        return self._map(lambda a: np.roll(a, (int(dy * N), int(dx * N)), (0, 1)))

    def turned(self, k):
        """k quarter turns against the clock"""
        q = {0: lambda n: n, 1: lambda n: np.stack([-n[..., 1], n[..., 0]], -1), 2: lambda n: -n, 3: lambda n: np.stack([n[..., 1], -n[..., 0]], -1)}[k % 4]
        return self._map(lambda a: np.rot90(a, k % 4).copy(), q)

    def mirrored(self):
        return self._map(lambda a: a[:, ::-1].copy(), lambda n: n * np.array([-1, 1], np.float32))

    def times(self, k):
        """k x k repeats, the first one, and round it others turned and mirrored would not fit: so only where another scan is laid over it"""
        def f(a):
            im = [Image.fromarray(a[..., i]) if a.ndim == 3 else Image.fromarray(a) for i in range(a.shape[2] if a.ndim == 3 else 1)]
            q = [np.tile(np.asarray(i.resize((N // k, N // k), Image.LANCZOS), np.float32), (k, k)) for i in im]
            return np.stack(q, -1) if a.ndim == 3 else q[0]
        return self._map(f)

    def tone(self, mean, contrast=1.0, sat=1.0, hue=0.35):
        """to a mean colour (0-255): the light and dark of the scan stay (x contrast), of its differences in hue the share `hue`"""
        m = self.c.mean((0, 1))
        y = self.c @ LUM
        d = self.c - m
        grey = (y - y.mean())[..., None] * (m / max(m.mean(), 1e-3))                 # light and dark along its own colour
        t = np.array(mean, np.float32) / 255
        out = t + (grey * contrast * (1 - hue) + d * contrast * hue * sat) * (t.mean() / m.mean())
        s = Scan(parts=(out, self.h, self.n, self.o, self.r))
        s.c += t - np.clip(s.c, 0.012, 0.92).mean((0, 1))
        s.c = np.clip(s.c, 0.012, 0.92)
        return s

    def calm(self, metres, size, keep=0.15, height=True):
        """takes light and dark patches wider than `metres` out of colour and height (`keep` of them stays)"""
        s = metres / size * N / 2.5
        c = self.c - (blur(self.c, s) - self.c.mean((0, 1))) * (1 - keep)
        h = self.h - (blur(self.h, s) - self.h.mean()) * (1 - keep) if height else self.h
        return Scan(parts=(c, h, self.n, self.o, self.r))


LUM = np.array((0.299, 0.587, 0.114), np.float32)


def rank(a):
    """evenly spread over 0..1"""
    n, e = np.histogram(a, 8192)
    return np.interp(a, e, np.concatenate([[0], np.cumsum(n)]) / a.size).astype(np.float32)


def blur(a, s):
    """gaussian filter over a tile; a wide one on a smaller picture"""
    k = 1
    while s / k > 8 and k < 64:
        k *= 2
    if k == 1:
        return ndi.gaussian_filter(a, (s, s, 0)[:a.ndim], mode="wrap")
    q = a.reshape(N // k, k, N // k, k, -1).mean((1, 3))
    q = ndi.gaussian_filter(q, (s / k, s / k, 0), mode="wrap")
    x = (np.arange(N) + 0.5) / k - 0.5
    i = np.floor(x).astype(int)
    f = (x - i).astype(np.float32)
    q = q[i % (N // k)] * (1 - f)[:, None, None] + q[(i + 1) % (N // k)] * f[:, None, None]
    q = q[:, i % (N // k)] * (1 - f)[None, :, None] + q[:, (i + 1) % (N // k)] * f[None, :, None]
    return q.reshape(a.shape).astype(np.float32)


def noise(seed, lo, hi, slope=1.0):
    """tileable, spread evenly over 0..1; lo, hi = waves per tile"""
    g = np.random.default_rng(seed)
    k = np.hypot(*np.meshgrid(np.fft.fftfreq(N) * N, np.fft.rfftfreq(N) * N, indexing="ij"))
    amp = np.where((k >= lo) & (k <= hi), np.maximum(k, 1) ** -(slope + 1), 0)
    f = amp * np.exp(2j * np.pi * g.random(k.shape))
    return rank(np.fft.irfft2(f, (N, N)).astype(np.float32))


def lay(a, b, share, seed, lo=10, hi=60, grain=0.5, soft=0.10):
    """b covers `share` of a: where b's stones, leaves, blades stand higher than those of a, helped by a noise of lo to hi waves a tile (nothing coarser: a patch that repeats every two
    metres reads as camouflage; the patches of the town come from the shader, by world position)"""
    ha, hb = rank(a.h), rank(b.h)
    v = hb - ha + (noise(seed, lo, hi, 0.4) - 0.5) * 2 * grain
    t = np.clip((v - np.quantile(v[::3, ::3], 1 - share)) / soft + 0.5, 0, 1).astype(np.float32)
    t = t * t * (3 - 2 * t)
    q = t[..., None]
    return Scan(parts=(a.c * (1 - q) + b.c * q, ha * (1 - t) + (0.3 + 0.7 * hb) * t, a.n * (1 - q) + b.n * q, a.o * (1 - t) + b.o * t, a.r * (1 - t) + b.r * t))


def one_hue(c, k):
    """the share k of all differences in hue goes"""
    y = (c @ LUM)[..., None]
    return y + (c - y) * (1 - k) + k * y * (c.mean((0, 1)) / max(float(c.mean((0, 1)) @ LUM), 1e-3) - 1)


def tame(c, size, k=2.3):
    """single bright or dark things that would show the repeat: soft limit of what a patch of 4 cm differs from the mean"""
    s = 0.04 / size * N / 2.5
    y = c @ LUM
    m = blur(y, s)
    d = m - m.mean()
    y0 = float(m.mean())
    lim = min(k * d.std(), 0.55 * y0)
    e = np.tanh(d / lim) * lim - d
    return c * np.clip(1 + e / np.maximum(m, 0.04), 0.55, 1.6)[..., None]


def finish(name, s, bump=1.0, depth=0.45, smooth=(0.02, 0.22), even=0.0):
    """depth = how much of the shade between the crumbs goes into the colour"""
    size = SIZE[name]
    c = one_hue(tame(s.c, size), even)
    o = np.clip(s.o / np.percentile(s.o, 97), 0, 1)
    c = c * (1 - depth + depth * o)[..., None]
    n = s.n * bump
    g = np.clip(1 - s.r, 0, 1)
    lo, hi = np.percentile(g, (5, 95))
    g = smooth[0] + (smooth[1] - smooth[0]) * np.clip((g - lo) / max(hi - lo, 0.02), 0, 1)
    k = N // OUT

    def half(a):
        return a.reshape(OUT, k, OUT, k, -1).mean((1, 3)).squeeze()
    c, h, n, o, g = half(c), rank(half(s.h)), half(n), half(o), half(g)
    target = np.array(MEAN[name], np.float32) / 255
    for _ in range(4):
        c = np.clip(c * (target / np.clip(c, 0, 1).mean((0, 1))), 0.01, 0.95)
    ln = np.sqrt((n * n).sum(-1))
    n = n * np.minimum(1, 0.93 / np.maximum(ln, 1e-4))[..., None]
    d = os.path.join(TEX, "Plant_Earth" + name)
    os.makedirs(d, exist_ok=True)
    col = np.dstack([c, h])
    surf = np.dstack([n[..., 0] * 0.5 + 0.5, n[..., 1] * 0.5 + 0.5, o, g])
    surf = surf.reshape(OUT // 2, 2, OUT // 2, 2, 4).mean((1, 3))                      # the relief at half the size: the light falls flat at dusk, the outlines come from the height in Color
    for part, a in (("Color", col), ("Surf", surf)):
        Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save(os.path.join(d, "Plant_Earth%s_%s.png" % (name, part)), optimize=True)
    y = c @ LUM * 255
    print("%-7s mean %s  10-90 %% %3.0f-%3.0f  std %4.1f  tilt %.2f  open %.2f  smooth %.2f" % (name, (c.mean((0, 1)) * 255).round(0).astype(int).tolist(), *np.percentile(y, (10, 90)), y.std(),
                                                                                               float(np.sqrt((n * n).sum(-1)).mean()), float(o.mean()), float(g.mean())), flush=True)


def strew(s, size, count, seed, kinds, pale=0.45):
    """whole leaves of Plant_EarthBits (tex_earth_bits.py, built first) laid on the ground at true size: they stand highest, so a thin layer ends at whole leaves; `pale` of them show the
    grey underside"""
    import json
    d = os.path.join(TEX, "Plant_EarthBits", "Plant_EarthBits_")
    col, sur = (np.asarray(Image.open(d + q + ".png").convert("RGBA"), np.float32) / 255 for q in ("Color", "Surf"))
    from tex_earth_bits import LH, LW, SPECIES
    names, r = list(SPECIES), np.random.default_rng(seed)
    s = Scan(parts=(s.c.copy(), rank(s.h) * 0.72, s.n.copy(), s.o.copy(), s.r.copy()))
    ppm = N / size
    for q in range(count):
        sp = names.index(kinds[r.integers(len(kinds))])
        k = int(r.choice(8, p=(0.17, 0.17, 0.15, 0.17, 0.15, 0.13, 0.05, 0.01)))
        y0, x0 = sp * LH, k * LW
        L = SPECIES[names[sp]][0] * r.uniform(0.75, 1.15) * ppm                    # length in pixels
        R = int(L * 0.62) + 3
        yy, xx = np.mgrid[-R:R + 1, -R:R + 1].astype(np.float32)
        a, wide = r.uniform(0, 2 * np.pi), r.uniform(0.62, 1.0)                      # a curled leaf looks narrower from above
        u, v = xx * np.cos(a) + yy * np.sin(a), (-xx * np.sin(a) + yy * np.cos(a)) / wide
        at = (np.clip(v / L * LW + LH / 2, 0, LH - 1), np.clip(u / L * LW + LW / 2, 0, LW - 1))
        g = [ndi.map_coordinates(z[y0:y0 + LH, x0:x0 + LW], at, order=1) for z in (*np.moveaxis(col, 2, 0), sur[..., 0], sur[..., 1])]
        inside = (np.abs(v / L * LW) < LH / 2 - 1) & (np.abs(u / L * LW) < LW / 2 - 1)
        al = np.clip((g[3] * inside - 0.35) * 3.3, 0, 1)
        c, nx, ny = np.dstack(g[:3]), g[4] * 2 - 1, g[5] * 2 - 1                    # nx along the leaf, ny up across it
        cup = np.clip(v / L * LW / (LH * 0.4), -1, 1) * r.uniform(-0.15, 0.55)       # the two halves rise
        c = c * (1 + 0.22 * cup * np.cos(a))[..., None]
        if r.random() < pale:
            y = (c @ LUM)[..., None]
            c = (0.35 * c + 0.65 * y * np.array((1.10, 1.0, 0.84), np.float32)) * r.uniform(1.12, 1.4)
        else:
            y = (c @ LUM)[..., None]
            c = y + (c - y) * 0.7                                                    # nothing loud that the eye would find again two metres on
        c = c * r.uniform(0.80, 1.12)
        ny = ny - cup
        gx, gy = nx * np.cos(a) + ny * np.sin(a), -nx * np.sin(a) + ny * np.cos(a)
        cy, cx = r.integers(0, N, 2)
        iy, ix = np.ix_(np.arange(cy - R, cy + R + 1) % N, np.arange(cx - R, cx + R + 1) % N)
        sh = ndi.shift(ndi.gaussian_filter(al, 0.05 * L), (0.045 * L, 0.03 * L), order=1)             # the dark under it
        s.o[iy, ix] *= 1 - 0.62 * sh
        t = al[..., None]
        s.c[iy, ix] = s.c[iy, ix] * (1 - t) + c * t
        s.n[iy, ix] = s.n[iy, ix] * (1 - t) + np.dstack([gx, gy]) * t
        s.o[iy, ix] = s.o[iy, ix] * (1 - al) + al * (0.86 + 0.14 * np.abs(cup))
        s.h[iy, ix] = s.h[iy, ix] * (1 - al) + al * (0.78 + 0.22 * q / count)
        s.r[iy, ix] = s.r[iy, ix] * (1 - al) + al * 0.62
    return s


# ---------------------------------------------------------------- the eight grounds

def yard():
    s = Scan("Ground103").calm(0.25, 2.0, 0.1).tone((117, 106, 89), 1.15, 1.0, 0.4)                                     # trodden, nearly smooth
    s = lay(s, Scan("grass_path_3").turned(1).calm(0.2, 1.0, 0.05).tone((127, 119, 104), 1.0, 1.0, 0.6).times(2), 0.34, 3, 10, 60, 0.8, 0.25)       # stones set in
    s = lay(s, Scan("Gravel043").move(0.3, 0.1).calm(0.2, 1.6, 0.05).tone((128, 124, 114), 1.0, 1.0, 0.7), 0.22, 4, 10, 60, 0.6, 0.2)              # grey crushed stone trodden in
    finish("Yard", s.calm(0.2, 2.0, 0.2), 1.0, 0.40, (0.03, 0.20), 0.45)


def soil():
    a = Scan("farm_soil").calm(0.25, 2.0, 0.1)
    a.o = np.clip(a.o * (0.35 + 0.65 * rank(blur(a.h, 2) - blur(a.h, 24))), 0, 1)
    s = a.tone((62, 50, 40), 1.9, 0.8, 0.4)
    s = lay(s, Scan("Ground048").turned(1).calm(0.25, 1.4, 0.1).tone((54, 45, 37), 1.0, 0.5, 0.15), 0.28, 13)              # coarse, half rotten
    s = lay(s, Scan("forest_ground_06").move(0.2, 0.6).calm(0.25, 2.1, 0.1).tone((72, 60, 48), 1.2, 0.6, 0.3), 0.24, 14)
    finish("Soil", s.calm(0.25, 1.6, 0.3), 1.15, 0.60, (0.02, 0.14))


def crust():
    s = Scan("dirt").turned(1).calm(0.25, 2.0, 0.1).tone((99, 88, 72), 1.35, 1.0, 0.5)
    d = Scan("dry_ground_01").calm(0.3, 2.0, 0.1).tone((102, 91, 75), 1.0, 0.8, 0.4)
    d.h = rank(d.h) * 0.4 + 0.3
    s = lay(s, d, 0.55, 23, 6, 24, 1.2, 0.9)
    s = lay(s, Scan("farm_soil").move(0.4, 0.2).calm(0.25, 2.0, 0.1).tone((82, 70, 56), 1.5, 0.8, 0.4), 0.16, 24)
    finish("Crust", s.calm(0.2, 2.0, 0.2), 0.95, 0.35, (0.03, 0.16), 0.75)


def lawn():
    s = Scan("Grass008").calm(0.2, 1.4, 0.05).tone((84, 91, 47), 1.05, 1.0, 0.5)
    s = lay(s, Scan("Grass003").turned(1).calm(0.2, 1.4, 0.05).tone((74, 80, 41), 1.0, 0.8, 0.4), 0.30, 33, 16, 120, 0.4, 0.3)
    s = lay(s, Scan("withered_grass").turned(1).calm(0.2, 1.4, 0.1).tone((125, 112, 78), 0.95, 0.8, 0.5), 0.30, 34, 12, 160, 0.45, 0.5)
    s = lay(s, Scan("farm_soil").calm(0.25, 1.4, 0.1).tone((66, 57, 42), 1.3, 0.8, 0.4), 0.08, 35, 12, 80, 0.5, 0.3)
    finish("Lawn", s.calm(0.2, 1.4, 0.2), 0.9, 0.45, (0.04, 0.22), 0.25)


def straw():
    s = Scan("withered_grass").calm(0.25, 1.6, 0.1).tone((117, 103, 73), 1.15, 0.8, 0.5)
    s = lay(s, Scan("Ground072").turned(1).calm(0.25, 1.75, 0.1).tone((114, 99, 72), 0.8, 0.7, 0.3), 0.20, 43, 8, 60)
    s = lay(s, Scan("grass_ground").calm(0.25, 2.5, 0.1).tone((95, 94, 58), 1.3, 0.9, 0.6), 0.16, 44, 10, 90, 0.7, 0.6)
    s = lay(s, Scan("farm_soil").turned(1).calm(0.25, 1.6, 0.1).tone((74, 62, 47), 1.4, 0.8, 0.4), 0.15, 45, 14, 90)
    finish("Straw", s.calm(0.25, 1.6, 0.25), 1.0, 0.5, (0.03, 0.18), 0.15)


def moss():
    s = Scan("Moss002").calm(0.15, 1.0, 0.15).tone((71, 69, 34), 1.25, 0.6, 0.25)
    s = lay(s, Scan("Moss004").turned(1).calm(0.15, 1.0, 0.2).tone((62, 61, 30), 1.5, 0.6, 0.2), 0.42, 53, 5, 30, 0.6, 0.25)
    dry = (noise(54, 4, 40, 0.6) ** 2)[..., None]
    s.c = s.c * (1 - 0.5 * dry) + (s.c @ LUM)[..., None] * np.array([1.18, 1.03, 0.58], np.float32) * 0.5 * dry         # tips curled and brown
    s = lay(s, Scan("forest_leaves_02").turned(2).calm(0.25, 1.5, 0.1).tone((82, 74, 44), 0.8, 0.6, 0.3), 0.13, 55, 6, 40)
    finish("Moss", s.calm(0.15, 1.0, 0.4), 1.1, 0.5, (0.03, 0.20), 0.35)


def litter():
    s = Scan("forest_leaves_03").calm(0.3, 2.0, 0.15).tone((71, 57, 39), 1.15, 0.9, 0.7)
    s = lay(s, Scan("dry_decay_leaves").turned(2).calm(0.3, 2.0, 0.1).tone((80, 64, 45), 0.9, 0.55, 0.6), 0.05, 62, 5, 24)
    s = lay(s, Scan("forest_leaves_04").turned(1).calm(0.3, 1.5, 0.1).tone((76, 62, 45), 0.85, 0.55, 0.4), 0.30, 63, 6, 40)
    s = lay(s, Scan("farm_soil").calm(0.3, 2.0, 0.1).tone((48, 40, 30), 1.2, 0.8, 0.4), 0.14, 64, 6, 40)
    s = strew(s.calm(0.3, 2.0, 0.3), 2.0, 620, 65, ("cam", "oak", "shii", "shii", "zel", "zel", "cher"))
    finish("Litter", s, 1.1, 0.55, (0.03, 0.26), 0.0)


def gravel():
    s = Scan("Gravel040").calm(0.25, 1.4, 0.1).tone((89, 87, 82), 1.05, 0.7, 0.5)
    s = lay(s, Scan("Gravel043").turned(1).calm(0.25, 1.6, 0.1).tone((88, 86, 80), 1.0, 0.8, 0.6), 0.30, 73)
    s = lay(s, Scan("Ground103").calm(0.25, 2.0, 0.1).tone((94, 83, 67), 1.1, 0.9, 0.5), 0.16, 74)
    finish("Gravel", s.calm(0.25, 1.4, 0.3), 1.15, 0.5, (0.04, 0.24))


ALL = {"Yard": yard, "Soil": soil, "Crust": crust, "Lawn": lawn, "Straw": straw, "Moss": moss, "Litter": litter, "Gravel": gravel}

if __name__ == "__main__":
    for q in (sys.argv[1:] or ALL):
        ALL[q]()
