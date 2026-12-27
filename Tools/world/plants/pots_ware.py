"""pots_ware.py - paints Plant_PotWare_Color.png (1024 x 1024): the outsides of pots, planters, fish boxes, buckets, blocks, planks, poles and the soil in them, with the marks of years.
Part of tex_pots.py (family pots; Design/AssetQuality/plants/research/flowers_pots_crops.md chapters 4 and 5). Only colour: the pots use Standard materials without a normal map (probe light hardly shows
relief, results/bench.md), so relief is painted as a little shade. Base pictures: CC0 scans in src/potware.npz (make_potware.py).

A wall cell shows half the way round a pot, u runs to and fro (no seam); v = 0 the foot, v = 1 the upper edge of the rim. cells/PotWare.json: {name: [u0, v0, u1, v1]}, half a pixel inside the cell.
"""
import io
import json
import os

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

import atlas as A
import leaves as L
from leaves import fbm, mix, noise, smooth

SIZE = 1024
PAD = 3
_src = {}
SOIL = (0.205, 0.165, 0.130)
EARTH = (0.33, 0.27, 0.205)                                        # dried splashes
LIME = (0.66, 0.62, 0.55)
ALGAE = (0.215, 0.245, 0.115)

CELLS = {                                                          # name: w, h
    "clay_lime": (224, 176), "clay_new": (208, 160), "clay_moss": (208, 160), "clay_glazed": (224, 176),
    "pl_brown": (176, 144), "pl_white": (192, 160), "pl_grey": (176, 144), "pl_black": (128, 112), "pl_green": (144, 112), "pl_blue": (160, 128),
    "gl_blue": (224, 192), "gl_brown": (192, 144),
    "box_salmon": (352, 104), "box_brown": (352, 104), "styro": (336, 148), "styro_edge": (96, 48),
    "bucket": (192, 176), "tin": (160, 208), "zinc": (160, 128),
    "block": (240, 120), "block_side": (128, 128), "brick": (128, 56), "plank": (384, 44), "plank_end": (40, 44), "crate": (160, 112),
    "pole_green": (24, 256), "bamboo": (28, 256), "stick": (20, 256),
    "soil_a": (168, 168), "soil_b": (168, 168), "soil_c": (120, 120), "soil_box": (320, 112), "straw": (320, 112), "gravel": (112, 112), "water": (72, 72), "film": (128, 128),
    "inner_clay": (96, 40), "inner_plastic": (96, 40), "can_green": (128, 112), "hose": (32, 128), "label": (28, 96), "tape_blue": (24, 48), "jute": (24, 48), "wire": (16, 48), "dark": (24, 24),
    "steel": (48, 48), "trowel_red": (32, 48),
}


def src(name, h, w, scale=1.0, at=(0, 0), turn=False):
    """A piece of a scan, h x w pixels, `scale` source pixels per pixel, mirrored at its borders."""
    if name not in _src:
        with np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "src", "potware.npz")) as z:
            for k in z.files:
                _src[k] = np.asarray(Image.open(io.BytesIO(z[k].tobytes())).convert("RGB"), np.float32) / 255
    s = _src[name]
    if turn:
        s = s.transpose(1, 0, 2)
    y = np.arange(h) * scale + at[1]
    x = np.arange(w) * scale + at[0]
    if scale > 1.2:
        s = ndi.gaussian_filter(s, (scale * 0.4, scale * 0.4, 0), mode="wrap")
    yy, xx = np.meshgrid(y, x, indexing="ij")
    return np.dstack([ndi.map_coordinates(s[..., k], [yy, xx], order=1, mode="grid-wrap") for k in range(3)])


def tone(p, mean, contrast=1.0, sat=1.0):
    """The scan with another mean colour; contrast and share of its own colour changes."""
    m = p.mean((0, 1))
    lum = p.mean(2, keepdims=True) / m.mean()
    r = lum * (1 - sat) + (p / m) * sat
    return np.clip(np.power(np.clip(r, 0.02, 4), contrast) * np.asarray(mean, np.float32), 0, 1).astype(np.float32)


class Wall:
    """One cell while it is painted: c (h, w, 3), v height 0 (foot) .. 1, u 0 .. 1."""

    def __init__(self, name, base):
        self.w, self.h = CELLS[name]
        self.r = L.rng_of("ware", name)
        self.v = (1 - (np.arange(self.h) + 0.5) / self.h)[:, None].repeat(self.w, 1).astype(np.float32)
        self.u = ((np.arange(self.w) + 0.5) / self.w)[None].repeat(self.h, 0).astype(np.float32)
        self.c = np.array(np.broadcast_to(np.asarray(base, np.float32), (self.h, self.w, 3))) if np.ndim(base) == 1 else base(self) if callable(base) else np.asarray(base, np.float32)

    def f(self, cell, cx=None, oct=4):
        return fbm(self.r, self.h, self.w, cell, oct, cx)

    def lay(self, col, m):
        self.c = mix(self.c, np.asarray(col, np.float32), np.clip(m, 0, 1))
        return self

    def mul(self, k):
        self.c = np.clip(self.c * (k[..., None] if np.ndim(k) == 2 else k), 0, 1)
        return self

    def clouds(self, amount=0.10, cell=40):
        return self.mul(1 + amount * self.f(cell) + amount * 0.5 * self.f(6, oct=2))

    def rings(self, amount=0.05, step=5):
        """Lines of the turning wheel or of the mould."""
        n = noise(self.r, self.h, 1, step)[:, 0]
        return self.mul(1 + amount * n[:, None].repeat(self.w, 1) * (0.7 + 0.3 * self.f(60)))

    def lime(self, low=0.05, high=0.62, amount=0.8, col=LIME, under_rim=0.0, rim=0.80):
        """White bloom: clouds over the lower two thirds, a hard dried edge in places, a line under the rim."""
        n = self.f(34) * 0.62 + self.f(9, oct=3) * 0.38
        band = smooth(low - 0.10, low + 0.10, self.v) * smooth(high + 0.22, high - 0.22, self.v + 0.20 * self.f(70))
        m = smooth(0.02, 0.42, n + band * 0.75 - 0.42) * band
        edge = smooth(0.10, 0.0, np.abs(n + band * 0.75 - 0.52)) * band * 0.35
        self.lay(col, (m * 0.75 + edge) * amount * (0.78 + 0.22 * self.f(4, oct=2)))
        if under_rim:
            self.lay(col, under_rim * smooth(0.10, 0.0, np.abs(self.v - rim + 0.05)) * smooth(-0.1, 0.5, self.f(18, 40)))
        return self

    def algae(self, top=0.30, amount=0.7, side=0.0, col=ALGAE):
        """Green film from the foot up, more on the shaded side (u = side)."""
        k = top * (0.55 + 0.9 * np.exp(-((self.u - side) / 0.35) ** 2)) + 0.16 * self.f(30) + 0.06 * self.f(7)
        return self.lay(np.asarray(col) * (1 + 0.0), amount * smooth(0.0, 0.16, k - self.v) * (0.72 + 0.5 * self.f(8, oct=3)))

    def wet_foot(self, top=0.10, k=0.62):
        return self.mul(1 - (1 - k) * smooth(0.03, -0.03, self.v - top - 0.05 * self.f(36) - 0.02 * self.f(8)))

    def splash(self, n=160, top=0.40, col=EARTH, size=(0.6, 2.2), amount=0.8, veil=0.35):
        """Earth thrown up by rain and by the watering can: a veil at the foot and drops above."""
        m = np.zeros((self.h, self.w), np.float32)
        yy, xx = np.mgrid[0:self.h, 0:self.w]
        for _ in range(n):
            y = self.h * (1 - top * abs(self.r.normal(0, 0.55)))
            x, s = self.r.uniform(0, self.w), self.r.uniform(*size) ** 1.0
            y0, y1, x0, x1 = int(max(0, y - 6)), int(min(self.h, y + 7)), int(max(0, x - 6)), int(min(self.w, x + 7))
            if y1 <= y0 or x1 <= x0:
                continue
            d = np.hypot(yy[y0:y1, x0:x1] - y, (xx[y0:y1, x0:x1] - x) * self.r.uniform(0.8, 1.6))
            m[y0:y1, x0:x1] = np.maximum(m[y0:y1, x0:x1], np.clip(s - d + 0.5, 0, 1) * self.r.uniform(0.4, 1.0))
        self.lay(col, m * amount)
        return self.lay(col, veil * smooth(top * 0.75, 0.0, self.v + 0.10 * self.f(28)) * (0.8 + 0.35 * self.f(6, oct=2)))

    def runs(self, col, amount=0.5, n=9, start=1.0, length=(0.25, 0.8), width=(1.2, 3.5), wob=1.5):
        """Marks of water that ran down from the rim."""
        m = np.zeros((self.h, self.w), np.float32)
        ys = np.arange(self.h)
        for _ in range(n):
            x = self.r.uniform(0, self.w) + np.cumsum(self.r.normal(0, 0.12, self.h)) * wob
            ln, w = self.r.uniform(*length), self.r.uniform(*width)
            t = (start - self.v[:, 0]) / ln
            a = np.where((t >= 0) & (t <= 1), (1 - np.clip(t, 0, 1)) ** 0.6, 0) * self.r.uniform(0.4, 1)
            xs = np.arange(self.w)[None]
            m = np.maximum(m, np.exp(-((xs - x[:, None]) / w) ** 2) * a[:, None])
        del ys
        return self.lay(col, m * amount * (0.8 + 0.3 * self.f(10, oct=2)))

    def rim(self, at, glaze=None, shade=0.45, light=0.10):
        """The band of the rim: shade under its edge, a lighter worn upper edge."""
        d = (at - self.v) * self.h
        self.mul(1 - shade * np.exp(-np.clip(d, 0, None) / (0.035 * self.h)) * (d >= 0))
        if glaze is not None:
            m = smooth(-1.0, 1.0, (self.v - at) * self.h + 2.0 * self.f(16) + 0.8)
            g = np.asarray(glaze, np.float32) * (1 + 0.18 * self.f(20) + 0.10 * self.f(5, 30))[..., None]
            self.c = mix(self.c, np.clip(g, 0, 1), m)
        top = smooth(0.965, 0.995, self.v + 0.008 * self.f(10))
        return self.mul(1 + light * top)

    def chips(self, n=3, col=(0.62, 0.36, 0.22), size=(3, 7), at=0.99):
        """Bits knocked out of the rim."""
        yy, xx = np.mgrid[0:self.h, 0:self.w]
        wob = self.f(6, oct=2)
        for _ in range(n):
            x, y, s = self.r.uniform(0, self.w), self.h * (1 - at) + self.r.uniform(-1, 3), self.r.uniform(*size)
            d = np.hypot((xx - x) * 0.6, yy - y) + 1.6 * wob
            self.lay(np.asarray(col) * 0.55, smooth(s + 1.6, s, d))
            self.lay(col, smooth(s + 0.2, s - 1.2, d - 0.8))
        return self

    def scratches(self, n=30, col=(0.75, 0.74, 0.70), amount=0.35):
        im = Image.new("L", (self.w * 2, self.h * 2), 0)
        from PIL import ImageDraw
        dr = ImageDraw.Draw(im)
        for _ in range(n):
            x, y, a, ln = self.r.uniform(0, self.w * 2), self.r.uniform(0, self.h * 2), self.r.normal(0, 0.5), self.r.uniform(6, 50)
            dr.line([(x, y), (x + np.cos(a) * ln, y + np.sin(a) * ln)], fill=int(self.r.uniform(60, 255)), width=1)
        return self.lay(col, np.asarray(im.resize((self.w, self.h), Image.BOX), np.float32) / 255 * amount)


def clay(name, mean, contrast=1.0, scan="GlazedTerracotta001", scale=1.6):
    return Wall(name, lambda s: tone(src(scan, s.h, s.w, scale, at=(s.r.integers(512), s.r.integers(512))), mean, contrast, 0.7))


def lumps(w, n, size, cols, seed=0, light=0.35, dark=0.45, where=None):
    """Grains, stones, balls of baked clay lying on soil: each a lit ball with its own small shade below left. w = Wall seen from above."""
    r = L.rng_of("lumps", seed, w.w, w.h)
    c = w.c
    cols = np.asarray(cols, np.float32)
    for _ in range(n):
        s = r.uniform(*size)
        x, y = r.uniform(0, w.w), r.uniform(0, w.h)
        if where is not None and r.random() > where(x / w.w, y / w.h):
            continue
        k = int(s + 3)
        y0, y1, x0, x1 = int(max(0, y - k)), int(min(w.h, y + k + 1)), int(max(0, x - k)), int(min(w.w, x + k + 1))
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        dx, dy = (xx - x) / s, (yy - y) / s
        a = r.uniform(0, 3.14)
        q = r.uniform(0.7, 1.0)
        ex, ey = dx * np.cos(a) + dy * np.sin(a), (-dx * np.sin(a) + dy * np.cos(a)) / q
        d = np.sqrt(ex * ex + ey * ey)
        sh = smooth(1.55, 0.7, np.sqrt((dx + 0.35) ** 2 + (dy - 0.35) ** 2))
        p = c[y0:y1, x0:x1]
        p = p * (1 - dark * sh)[..., None]
        m = np.clip((1 - d) * s + 0.5, 0, 1)
        z = np.sqrt(np.clip(1 - d * d, 0, 1))
        col = cols[r.integers(len(cols))] * r.uniform(0.85, 1.12)
        b = col * (0.78 + light * (0.5 * z + 0.45 * dx * 0.6 - 0.45 * dy * 0.6))[..., None]
        c[y0:y1, x0:x1] = p * (1 - m[..., None]) + np.clip(b, 0, 1) * m[..., None]
    return w


def soil(name, mean=SOIL, scan="Ground048", scale=1.1, contrast=1.15):
    w = Wall(name, lambda s: tone(src(scan, s.h, s.w, scale, at=(s.r.integers(512), s.r.integers(512))), mean, contrast, 0.5))
    return w.clouds(0.16, 46)


# ---------------------------------------------------------------- the cells

def paint(name):
    P = PAINT[name]
    return np.clip(P().c, 0.012, 0.97)


def _clay_lime():                                                                  # old plain terracotta: strong bloom, green foot
    return clay("clay_lime", (0.475, 0.285, 0.195)).rings(0.05).lime(0.10, 0.66, 0.85, under_rim=0.5).splash(120, 0.35).algae(0.20, 0.75, side=0.0).wet_foot(0.07).rim(0.80, shade=0.38).runs(LIME, 0.35, 5, 0.80).chips(2)


def _clay_new():
    return clay("clay_new", (0.545, 0.300, 0.190)).rings(0.045).lime(0.02, 0.30, 0.50).splash(110, 0.30).wet_foot(0.05).rim(0.80, shade=0.34)


def _clay_moss():
    w = clay("clay_moss", (0.375, 0.235, 0.165), 1.2).rings(0.05).lime(0.15, 0.75, 0.55, col=(0.56, 0.52, 0.45), under_rim=0.35)
    w.algae(0.62, 0.80, side=0.15)
    m = src("Moss002", w.h, w.w, 1.3)
    k = smooth(0.05, 0.40, w.f(26) + 0.45 - w.v * 1.6)
    w.c = w.c * (1 - k[..., None] * 0.85) + tone(m, (0.215, 0.245, 0.090), 1.2, 0.5) * k[..., None] * 0.85
    return w.wet_foot(0.08).rim(0.80, shade=0.40).chips(4, (0.50, 0.30, 0.20), (3, 9))


def _clay_glazed():                                                                # daon-bachi: brown glaze on the rim only, bloom in clouds
    w = clay("clay_glazed", (0.430, 0.265, 0.185), 1.1).rings(0.055, 4).lime(0.06, 0.52, 0.75, under_rim=0.25).splash(140, 0.35).wet_foot(0.06)
    w.rim(0.80, glaze=(0.255, 0.135, 0.085), shade=0.42, light=0.35)
    hl = np.exp(-((w.v - 0.90) / 0.018) ** 2) * (0.6 + 0.4 * w.f(30, 60))
    return w.lay((0.52, 0.40, 0.32), 0.30 * hl).chips(3, (0.55, 0.33, 0.23))


def plastic(name, col, fade=0.0, dirt=0.35, scratch=20):
    w = Wall(name, col).clouds(0.05, 60)
    w.lay((0.62, 0.60, 0.56), fade * smooth(0.25, 1.0, w.v + 0.25 * w.f(50)))            # chalky where the sun gets it
    ribs = 1 - 0.10 * smooth(0.5, 1.0, np.abs((w.u * 12) % 1 * 2 - 1)) * (w.v < 0.80)
    w.mul(ribs)
    return w.scratches(scratch, amount=0.25).splash(150, 0.38, amount=0.7, veil=dirt).runs(EARTH, 0.35, 6, 1.0, (0.3, 0.9)).rim(0.84, shade=0.42, light=0.18)


def _pl_brown():
    return plastic("pl_brown", (0.285, 0.205, 0.155), 0.22)


def _pl_white():                                                                   # white gone grey-beige, streaks (flickr_pots 10)
    w = plastic("pl_white", (0.585, 0.565, 0.505), 0.15, 0.45)
    return w.runs((0.33, 0.33, 0.24), 0.55, 14, 0.84, (0.3, 0.9), (1.0, 3.0)).algae(0.20, 0.55, side=0.9, col=(0.30, 0.33, 0.20))


def _pl_grey():
    return plastic("pl_grey", (0.315, 0.345, 0.310), 0.18).algae(0.22, 0.5, side=0.1)


def _pl_black():
    return plastic("pl_black", (0.095, 0.092, 0.090), 0.10, 0.45, 40)


def _pl_green():
    return plastic("pl_green", (0.165, 0.250, 0.155), 0.25)


def _pl_blue():
    return plastic("pl_blue", (0.105, 0.225, 0.420), 0.28, 0.30, 36)


def _gl_blue():                                                                    # namako glaze: deep blue, thin and brown at the edge, pools and drips above the foot
    w = Wall("gl_blue", lambda s: tone(src("GlazedTerracotta002", s.h, s.w, 1.5), (0.070, 0.125, 0.255), 1.7, 0.9))
    st = w.f(60, 5, 4)
    w.lay((0.225, 0.330, 0.455), 0.55 * smooth(0.0, 0.7, st) * smooth(0.15, 0.55, w.v))
    w.lay((0.030, 0.050, 0.120), 0.65 * smooth(0.45, 0.16, w.v + 0.10 * st))
    foot = smooth(0.02, -0.02, w.v - 0.10 - 0.05 * w.f(20, 14))                    # the body shows under the glaze
    w.lay((0.330, 0.225, 0.160), foot)
    w.mul(1 - 0.35 * np.exp(-((w.v - 0.115 - 0.05 * 0) / 0.02) ** 2))
    w.lay((0.300, 0.190, 0.115), 0.75 * smooth(0.955, 0.985, w.v + 0.015 * w.f(14)))
    w.mul(1 - 0.30 * np.exp(-np.clip((0.86 - w.v) * w.h, 0, None) / 7) * (w.v < 0.86))
    hl = np.exp(-((w.u - 0.28 - 0.02 * w.f(40)) / 0.035) ** 2) * smooth(0.2, 0.5, w.v)
    return w.lay((0.42, 0.52, 0.62), 0.30 * hl).splash(150, 0.30, veil=0.30)


def _gl_brown():                                                                   # stoneware with a dark drip glaze
    w = clay("gl_brown", (0.330, 0.270, 0.215), 1.2, "Clay005", 1.4).rings(0.07, 5)
    e = 0.52 + 0.14 * noise(w.r, 1, w.w, 1, 15)[0][None].repeat(w.h, 0)
    w.lay((0.110, 0.078, 0.060), smooth(-0.012, 0.012, w.v - e))
    w.lay((0.300, 0.200, 0.115), 0.5 * smooth(0.0, 0.6, w.f(40, 7)) * (w.v > e + 0.03))
    w.lay((0.45, 0.40, 0.34), 0.25 * np.exp(-((w.u - 0.3) / 0.05) ** 2) * (w.v > e))
    return w.splash(110, 0.35).wet_foot(0.05)


def planter(name, col, fade, dirt=0.30):
    w = Wall(name, col).clouds(0.06, 60)
    pw = np.minimum(np.abs(w.u - 0.27), np.abs(w.u - 0.73)) / 0.20                      # two sunk panels per side
    ph = np.abs(w.v - 0.42) / 0.27
    d = np.maximum(pw, ph)
    w.mul(1 - 0.20 * np.exp(-((d - 1) / 0.05) ** 2) * (w.v < 0.8)).mul(1 + 0.05 * (d < 1))
    w.lay((0.80, 0.70, 0.62), fade * smooth(0.15, 1.0, w.v + 0.30 * w.f(70)))
    return w.scratches(50, amount=0.2).splash(320, 0.40, amount=0.7, veil=dirt).runs(EARTH, 0.35, 14, 1.0, (0.3, 0.9)).rim(0.86, shade=0.45, light=0.15)


def _box_salmon():
    return planter("box_salmon", (0.590, 0.395, 0.315), 0.45)


def _box_brown():
    return planter("box_brown", (0.265, 0.205, 0.170), 0.18, 0.38)


def _styro():
    """Fish box: white beads gone grey, moulded grip, brown tape, green and earth at the foot; no print."""
    w = Wall("styro", lambda s: tone(src("Styrofoam005", s.h, s.w, 1.2), (0.625, 0.620, 0.590), 2.2, 0.2))
    w.mul(1 + 0.05 * w.f(70) + 0.05 * w.f(3, oct=1))
    g = np.maximum(np.abs(w.u - 0.5) / 0.115, np.abs(w.v - 0.66) / 0.105)                  # the grip
    w.mul(1 - 0.42 * smooth(1.03, 0.97, g) * (0.6 + 0.9 * np.clip((w.v - 0.55) / 0.22, 0, 1))).mul(1 + 0.08 * np.exp(-((g - 1.06) / 0.04) ** 2))
    dents = smooth(0.52, 0.72, w.f(9, oct=2) * 0.5 + 0.5)
    w.mul(1 - 0.20 * dents)
    w.lay((0.42, 0.38, 0.29), 0.50 * smooth(0.0, 0.7, w.f(60, 24)) * smooth(0.95, 0.2, w.v))            # rain and earth, brownish veil
    w.algae(0.22, 0.60, side=0.05, col=(0.30, 0.33, 0.19)).splash(420, 0.45, amount=0.8, veil=0.55)
    w.runs((0.30, 0.25, 0.18), 0.45, 9, 0.98, (0.2, 0.7), (1.5, 4.5))
    t = np.abs(w.u - 0.845 - 0.012 * w.f(50, 400)) < 0.042                                         # brown parcel tape, one end peeling
    tc = np.asarray((0.415, 0.290, 0.170)) * (1 + 0.14 * w.f(14, 4) + 0.10 * w.f(40))[..., None]
    w.c = np.where((t & (w.v > 0.10))[..., None], np.clip(tc, 0, 1), w.c)
    return w.mul(1 - 0.30 * smooth(0.06, 0.0, w.v))


def _styro_edge():
    w = Wall("styro_edge", lambda s: tone(src("Styrofoam005", s.h, s.w, 0.6), (0.600, 0.595, 0.560), 3.0, 0.2))
    w.mul(1 + 0.16 * w.f(4, oct=2))
    return w.lay((0.36, 0.32, 0.25), 0.45 * smooth(0.1, 0.8, w.f(20)))


def _bucket():                                                                     # paint tin, white with drips of the last colour, rust at the seams
    w = Wall("bucket", (0.520, 0.515, 0.485)).clouds(0.07, 40)
    seam = np.exp(-((w.v - 0.93) * w.h / 1.6) ** 2) + np.exp(-((w.v - 0.06) * w.h / 1.6) ** 2) + 0.7 * np.exp(-((w.v - 0.72) * w.h / 1.4) ** 2)
    w.mul(1 - 0.35 * np.clip(seam, 0, 1))
    w.runs((0.165, 0.265, 0.235), 1.0, 9, 1.0, (0.15, 0.75), (2.0, 5.0), 0.3)
    w.lay((0.165, 0.265, 0.235), smooth(0.93, 0.96, w.v + 0.03 * w.f(20)))
    ru = smooth(0.18, 0.46, w.f(16) * 0.6 + w.f(5, oct=2) * 0.3 + 0.55 * smooth(0.22, 0.0, w.v) + 0.35 * np.clip(seam, 0, 1) - 0.12)
    w.c = w.c * (1 - ru[..., None]) + tone(src("Rust007", w.h, w.w, 1.3), (0.290, 0.150, 0.080), 1.2, 0.8) * ru[..., None]
    return w.runs((0.36, 0.20, 0.11), 0.6, 10, 0.72, (0.15, 0.5), (0.8, 2.2)).splash(120, 0.35)


def _tin():                                                                        # square oil tin (18 l) without its label: grey tinplate, rust from the edges
    w = Wall("tin", (0.400, 0.400, 0.380)).clouds(0.10, 26).scratches(60, amount=0.3)
    e = np.minimum(np.minimum(w.u, 1 - w.u) * w.w, np.minimum(w.v, 1 - w.v) * w.h) / 26
    x = np.minimum(np.abs(w.u - w.v * 0.8 - 0.1), np.abs(1 - w.u - w.v * 0.8 - 0.1))
    w.mul(1 - 0.16 * np.exp(-(x / 0.018) ** 2)).mul(1 + 0.10 * np.exp(-((x - 0.035) / 0.018) ** 2))    # the pressed cross
    ru = smooth(0.10, 0.45, w.f(30) * 0.55 + w.f(7, oct=3) * 0.35 + 0.62 * np.exp(-e) + 0.25 * smooth(0.35, 0.0, w.v) - 0.10)
    w.c = w.c * (1 - ru[..., None]) + tone(src("Rust007", w.h, w.w, 1.2), (0.275, 0.145, 0.080), 1.3, 0.9) * ru[..., None]
    return w.runs((0.34, 0.19, 0.11), 0.55, 14, 0.98, (0.2, 0.8), (0.8, 2.5)).splash(140, 0.30)


def _zinc():
    w = Wall("zinc", (0.415, 0.425, 0.425)).clouds(0.16, 12).rings(0.10, 9).scratches(50, amount=0.3)
    ru = smooth(0.25, 0.55, w.f(14) * 0.6 + 0.7 * smooth(0.18, 0.0, w.v) - 0.05)
    w.lay((0.30, 0.17, 0.10), ru * 0.8)
    return w.lay((0.62, 0.62, 0.58), 0.35 * smooth(0.2, 0.7, w.f(8))).splash(100, 0.30).rim(0.92, shade=0.35)


def _block():                                                                      # hollow block on its side, holes to the street: the front face with its webs (holes are geometry)
    w = Wall("block", lambda s: tone(src("Concrete036", s.h, s.w, 1.7), (0.395, 0.390, 0.365), 1.5, 0.4))
    lumps(w, 1500, (0.7, 1.7), [(0.45, 0.44, 0.41), (0.27, 0.26, 0.24), (0.36, 0.35, 0.32)], 3, 0.3, 0.45)
    return w.algae(0.40, 0.55, side=0.0, col=(0.235, 0.260, 0.150)).lay((0.22, 0.21, 0.18), 0.45 * smooth(0.0, 0.8, w.f(50))).splash(200, 0.35, veil=0.35)


def _block_side():
    w = Wall("block_side", lambda s: tone(src("Concrete036", s.h, s.w, 1.7, at=(200, 90)), (0.405, 0.400, 0.375), 1.4, 0.4))
    lumps(w, 700, (0.7, 1.6), [(0.46, 0.45, 0.42), (0.28, 0.27, 0.25)], 4, 0.3, 0.4)
    return w.algae(0.30, 0.5, side=0.5, col=(0.235, 0.260, 0.150)).splash(100, 0.3)


def _brick():
    w = clay("brick", (0.400, 0.205, 0.145), 1.6, "Clay005", 2.2).clouds(0.16, 12)
    lumps(w, 90, (0.6, 1.6), [(0.24, 0.13, 0.10), (0.50, 0.30, 0.22)], 5, 0.2, 0.4)
    return w.lime(0.2, 0.9, 0.4).algae(0.35, 0.5, side=0.2).splash(50, 0.4)


def _plank():
    w = Wall("plank", lambda s: tone(src("Planks009", s.h, s.w, 1.15, at=(10, 60), turn=True), (0.365, 0.325, 0.270), 1.9, 0.35))
    w.mul(1 + 0.20 * w.f(3, 90, 3) + 0.12 * w.f(20, 120))
    cr = smooth(0.62, 0.86, w.f(2.6, 70, 2) * 0.5 + 0.5)
    w.mul(1 - 0.55 * cr)
    return w.lay((0.20, 0.21, 0.14), 0.35 * smooth(0.1, 0.8, w.f(26))).mul(1 - 0.35 * smooth(0.12, 0.0, np.minimum(w.v, 1 - w.v)))


def _plank_end():
    w = Wall("plank_end", (0.31, 0.27, 0.21)).clouds(0.12, 8)
    return w.mul(1 + 0.14 * np.sin(np.hypot(w.u * 40 - 20, w.v * 44 + 14) * 1.5))


def _crate():
    """Bottle crate, turned over: its open rim with the grip below, ribs over the whole height, a band in the middle; the yellow bleached by the sun. No writing."""
    w = Wall("crate", (0.500, 0.385, 0.125)).clouds(0.08, 40).lay((0.60, 0.54, 0.37), 0.42 * smooth(0.2, 1.0, w_v(CELLS["crate"])))
    U, V = w.u * w.w, w.v
    soft = lambda x, e: np.clip(x / e + 0.5, 0, 1)
    inside = np.zeros_like(V)
    for v0, v1 in ((0.07, 0.40), (0.475, 0.83)):                                      # panels between the ribs lie deeper
        for k in range(8):
            c0, c1 = (k / 8 + 0.018) * w.w, ((k + 1) / 8 - 0.018) * w.w
            m = soft(U - c0, 1.2) * soft(c1 - U, 1.2) * soft((V - v0) * w.h, 1.2) * soft((v1 - V) * w.h, 1.2)
            inside = np.maximum(inside, m)
            w.mul(1 - 0.42 * m * np.exp(-np.maximum((v1 - V) * w.h, 0) / 3.2) - 0.25 * m * np.exp(-np.maximum(U - c0, 0) / 1.8))       # shade under the band and beside the rib
            w.mul(1 + 0.20 * m * np.exp(-np.abs((V - v0) * w.h - 1) / 1.2))
    w.mul(1 - 0.16 * inside)
    q = np.maximum(np.abs(w.u - 0.5) * w.w - 0.135 * w.w, 0), np.maximum(np.abs(V - 0.235) * w.h - 0.045 * w.h, 0)      # the grip: a slot with round ends and a raised lip
    d = np.hypot(*q)
    w.lay((0.56, 0.45, 0.19), np.clip(6.2 - d, 0, 1)).mul(1 - 0.35 * np.clip(1 - np.abs(d - 6.6) / 1.2, 0, 1) * (V < 0.24))
    return w.scratches(26, amount=0.25).splash(160, 0.5, veil=0.35).runs(EARTH, 0.4, 10, 1.0, (0.3, 0.9)).lay((0.040, 0.034, 0.022), np.clip(3.6 - d, 0, 1))


def w_v(size):
    w, h = size
    return (1 - (np.arange(h) + 0.5) / h)[:, None].repeat(w, 1).astype(np.float32)


def _pole_green():                                                                 # steel tube in green plastic with its small thorns
    w = Wall("pole_green", (0.235, 0.330, 0.190)).clouds(0.07, 50)
    for k in range(19):
        y, x = 6 + k * 13.5, (k * 9.7) % w.w
        yy, xx = np.mgrid[0:w.h, 0:w.w]
        d = np.hypot(xx - x, yy - y)
        w.mul(1 - 0.35 * np.exp(-((np.hypot(xx - x - 0.8, yy - y - 1.2)) / 1.5) ** 2)).mul(1 + 0.45 * np.exp(-(d / 1.1) ** 2))
    return w.lay((0.44, 0.48, 0.38), 0.30 * smooth(0.0, 0.8, w.f(60, 9))).splash(40, 0.15)


def _bamboo():
    w = Wall("bamboo", lambda s: tone(src("Bamboo001C", s.h, s.w, 0.8, at=(38, 0)), (0.415, 0.375, 0.265), 0.8, 0.3))
    w.mul(1 + 0.10 * w.f(70, 2.5, 2))
    for y in (0.13, 0.40, 0.69, 0.95):
        d = (w.v - y) * w.h
        w.mul(1 - 0.42 * np.exp(-(d / 1.4) ** 2)).mul(1 + 0.20 * np.exp(-((d - 3) / 1.8) ** 2))
    return w.lay((0.22, 0.21, 0.17), 0.4 * smooth(0.1, 0.8, w.f(30, 10)))


def _stick():
    w = Wall("stick", (0.335, 0.265, 0.180)).clouds(0.12, 30)
    return w.mul(1 + 0.22 * w.f(40, 2.2, 3))


def _soil_a():                                                                     # washed potting soil: light grains on top, a crust, perlite and baked clay
    w = soil("soil_a")
    lumps(w, 420, (1.0, 2.6), [(0.245, 0.200, 0.160), (0.180, 0.145, 0.115), (0.215, 0.175, 0.135)], 1, 0.45, 0.5)
    lumps(w, 85, (1.2, 2.6), [(0.440, 0.285, 0.170), (0.400, 0.260, 0.160)], 2, 0.45, 0.5)
    lumps(w, 60, (0.9, 1.9), [(0.62, 0.60, 0.55), (0.55, 0.53, 0.47)], 3, 0.35, 0.5)
    lumps(w, 5, (2.6, 3.2), [(0.40, 0.44, 0.50), (0.58, 0.57, 0.52)], 4, 0.4, 0.55)                 # tablets of fertiliser
    return w


def _soil_b():                                                                     # green with moss and seedlings
    w = soil("soil_b", (0.185, 0.155, 0.115))
    lumps(w, 260, (1.0, 2.2), [(0.24, 0.195, 0.15), (0.17, 0.14, 0.105)], 5, 0.4, 0.5)
    m = tone(src("Moss002", w.h, w.w, 0.9), (0.200, 0.245, 0.085), 1.3, 0.6)
    k = smooth(-0.05, 0.22, w.f(40) + 0.25 * w.f(9))
    w.c = w.c * (1 - 0.9 * k[..., None]) + m * (0.9 * k[..., None])
    lumps(w, 150, (1.0, 2.0), [(0.225, 0.325, 0.110), (0.260, 0.350, 0.130), (0.200, 0.280, 0.100)], 6, 0.25, 0.55)
    return lumps(w, 26, (1.0, 2.0), [(0.44, 0.29, 0.17), (0.55, 0.52, 0.45)], 7, 0.4, 0.5)


def _soil_c():                                                                     # dried out: pale, cracked, shrunk
    w = soil("soil_c", (0.330, 0.275, 0.210), contrast=0.9)
    r = L.rng_of("cracks", 1)
    p = r.random((26, 2)) * (w.w, w.h)
    yy, xx = np.mgrid[0:w.h, 0:w.w]
    d = np.sort(np.stack([np.hypot(xx - a + 3 * w.f(20), yy - b + 3 * w.f(20)) for a, b in p]), 0)
    w.mul(1 - 0.72 * smooth(2.4, 0.4, d[1] - d[0]))
    return lumps(w, 120, (0.9, 2.0), [(0.40, 0.34, 0.26), (0.26, 0.21, 0.16), (0.60, 0.57, 0.50)], 8, 0.4, 0.45)


def _soil_box():
    w = soil("soil_box", (0.215, 0.175, 0.135))
    lumps(w, 800, (1.0, 2.8), [(0.25, 0.205, 0.16), (0.18, 0.145, 0.115), (0.22, 0.18, 0.14)], 9, 0.45, 0.5)
    lumps(w, 90, (1.0, 2.4), [(0.43, 0.28, 0.17), (0.58, 0.56, 0.50)], 10, 0.4, 0.5)
    m = tone(src("Moss002", w.h, w.w, 0.9), (0.200, 0.240, 0.090), 1.3, 0.6)
    k = smooth(0.20, 0.45, w.f(34) + 0.25 * w.f(8))
    w.c = w.c * (1 - 0.8 * k[..., None]) + m * (0.8 * k[..., None])
    return w


def _straw():                                                                      # straw mulch: many stalks across each other
    w = soil("straw", (0.200, 0.160, 0.115))
    im = np.asarray(w.c)
    r = L.rng_of("straw", 2)
    from PIL import ImageDraw
    S = 3
    pic = Image.fromarray((im * 255).astype(np.uint8)).resize((w.w * S, w.h * S), Image.BILINEAR)
    d = ImageDraw.Draw(pic)
    for i in range(900):
        x, y, a, ln = r.uniform(0, w.w * S), r.uniform(0, w.h * S), r.normal(0, 0.42), r.uniform(40, 260)
        k = 0.45 + 0.55 * i / 900
        c = np.array([0.56, 0.47, 0.32]) * k * r.uniform(0.75, 1.15) * (1, r.uniform(0.95, 1.02), r.uniform(0.85, 1.0))
        p = [(x, y), (x + np.cos(a) * ln, y + np.sin(a) * ln)]
        d.line([(q[0] + 1.5, q[1] + 3) for q in p], fill=(38, 30, 22), width=5)
        d.line(p, fill=tuple(int(255 * v) for v in np.clip(c, 0, 1)), width=int(r.integers(4, 8)))
        d.line([(q[0], q[1] - 1) for q in p], fill=tuple(int(255 * v) for v in np.clip(c * 1.18, 0, 1)), width=2)
    w.c = np.asarray(pic.resize((w.w, w.h), Image.LANCZOS), np.float32) / 255
    return w.clouds(0.12, 50)


def _gravel():                                                                     # kanuma and pumice on top of succulents
    w = soil("gravel", (0.26, 0.21, 0.155))
    lumps(w, 700, (2.0, 4.2), [(0.52, 0.45, 0.31), (0.47, 0.40, 0.29), (0.45, 0.31, 0.20), (0.55, 0.52, 0.45), (0.36, 0.33, 0.28)], 11, 0.5, 0.6)
    return w


def _water():
    w = Wall("water", (0.110, 0.120, 0.075)).clouds(0.15, 20)
    w.lay((0.215, 0.270, 0.095), 0.8 * smooth(0.05, 0.35, w.f(18) + 0.2 * w.f(5)))
    return w.lay((0.42, 0.45, 0.42), 0.25 * smooth(0.3, 0.8, w.f(30)))


def _film():                                                                       # black mulch film: dull, dusty, folds, puddle marks
    w = Wall("film", (0.090, 0.092, 0.095))
    w.lay((0.27, 0.27, 0.27), 0.55 * smooth(0.35, 0.95, w.f(14, 60) * 0.5 + 0.5) + 0.30 * smooth(0.55, 0.9, w.f(5, 26, 2) * 0.5 + 0.5))
    w.lay((0.33, 0.28, 0.215), 0.70 * smooth(0.05, 0.6, w.f(44)))
    return w.splash(260, 1.4, amount=0.75, veil=0.0)


def _inner_clay():
    w = clay("inner_clay", (0.300, 0.190, 0.135))
    return w.lay((0.56, 0.52, 0.45), 0.5 * smooth(0.18, 0.0, np.abs(w.v - 0.45 + 0.1 * w.f(20)))).mul(0.55 + 0.45 * w.v)


def _inner_plastic():
    w = Wall("inner_plastic", (0.20, 0.175, 0.15)).clouds(0.12, 20)
    return w.lay((0.42, 0.38, 0.31), 0.5 * smooth(0.16, 0.0, np.abs(w.v - 0.5 + 0.1 * w.f(20)))).mul(0.55 + 0.45 * w.v)


def _can_green():
    return plastic("can_green", (0.155, 0.330, 0.205), 0.40, 0.25, 40)


def _hose():
    w = Wall("hose", (0.130, 0.330, 0.330)).clouds(0.08, 20)
    w.lay((0.40, 0.46, 0.40), 0.55 * (np.abs(w.u - 0.3) < 0.07))
    return w.lay(EARTH, 0.35 * smooth(0.1, 0.8, w.f(24)))


def _label():
    w = Wall("label", (0.660, 0.655, 0.615)).clouds(0.05, 20)
    w.lay((0.36, 0.40, 0.52), 0.35 * (np.abs(w.u - 0.5) < 0.25) * smooth(0.35, 0.7, w.f(5, 3, 2) * 0.5 + 0.5) * (w.v > 0.45) * (w.v < 0.9))         # faded pencil, not readable
    return w.lay(EARTH, 0.5 * smooth(0.25, 0.0, w.v + 0.1 * w.f(10)))


def swatch(name, col, var=0.10, cell=10):
    return lambda: Wall(name, col).clouds(var, cell)


def _jute():
    w = Wall("jute", (0.440, 0.350, 0.235)).clouds(0.10, 8)
    return w.mul(1 + 0.25 * np.sin((w.u * 24 + (1 - w.v) * 48) * 1.3))


PAINT = {
    "clay_lime": _clay_lime, "clay_new": _clay_new, "clay_moss": _clay_moss, "clay_glazed": _clay_glazed, "pl_brown": _pl_brown, "pl_white": _pl_white, "pl_grey": _pl_grey, "pl_black": _pl_black,
    "pl_green": _pl_green, "pl_blue": _pl_blue, "gl_blue": _gl_blue, "gl_brown": _gl_brown, "box_salmon": _box_salmon, "box_brown": _box_brown, "styro": _styro, "styro_edge": _styro_edge,
    "bucket": _bucket, "tin": _tin, "zinc": _zinc, "block": _block, "block_side": _block_side, "brick": _brick, "plank": _plank, "plank_end": _plank_end, "crate": _crate, "pole_green": _pole_green,
    "bamboo": _bamboo, "stick": _stick, "soil_a": _soil_a, "soil_b": _soil_b, "soil_c": _soil_c, "soil_box": _soil_box, "straw": _straw, "gravel": _gravel, "water": _water, "film": _film,
    "inner_clay": _inner_clay, "inner_plastic": _inner_plastic, "can_green": _can_green, "hose": _hose, "label": _label, "tape_blue": swatch("tape_blue", (0.235, 0.455, 0.600)), "jute": _jute,
    "wire": swatch("wire", (0.235, 0.275, 0.205)), "dark": swatch("dark", (0.040, 0.036, 0.032), 0.05), "steel": swatch("steel", (0.40, 0.40, 0.39), 0.15, 8), "trowel_red": swatch("trowel_red", (0.50, 0.105, 0.070)),
}


def pack(cells, size, pad):
    """Packs rectangles (free rectangles; eight orders and two rules are tried, the first that fits wins): {name: (x, y, w, h)} of the inner areas, share used. Deterministic."""
    orders = [lambda k: -max(k), lambda k: -k[0] * k[1], lambda k: -k[1], lambda k: -k[0], lambda k: -(k[0] + k[1]), lambda k: -min(k), lambda k: -max(k) * 3 - min(k), lambda k: (-k[1], -k[0])]
    rules = [lambda f, W, H: (min(f[2] - W, f[3] - H), max(f[2] - W, f[3] - H)), lambda f, W, H: (f[1] + H, f[0]), lambda f, W, H: (f[0] + W, f[1])]
    used = sum((q[0] + 2 * pad) * (q[1] + 2 * pad) for q in cells.values()) / size[0] / size[1]
    for rule in rules:
        for order in orders:
            out = _try(sorted(cells.items(), key=lambda k: (order(k[1]), k[0])), size, pad, rule)
            if out:
                return out, used
    raise SystemExit("no room: %.2f of the picture asked for" % used)


def _try(items, size, pad, rule):
    free, out = [(0, 0, size[0], size[1])], {}
    for n, (w, h) in items:
        W, H = w + 2 * pad, h + 2 * pad
        fit = [(*rule(f, W, H), f[1], f[0]) for f in free if f[2] >= W and f[3] >= H]
        if not fit:
            return None
        y, x = min(fit)[-2:]
        out[n] = (x + pad, y + pad, w, h)
        new = []
        for fx, fy, fw, fh in free:
            if x >= fx + fw or x + W <= fx or y >= fy + fh or y + H <= fy:
                new.append((fx, fy, fw, fh))
                continue
            new += [q for q in ((fx, fy, x - fx, fh), (x + W, fy, fx + fw - x - W, fh), (fx, fy, fw, y - fy), (fx, y + H, fw, fy + fh - y - H)) if q[2] > 0 and q[3] > 0]
        new = sorted(set(new))
        free = [q for q in new if not any(p != q and p[0] <= q[0] and p[1] <= q[1] and p[0] + p[2] >= q[0] + q[2] and p[1] + p[3] >= q[1] + q[3] for p in new)]
    return out


# Round 1b: the groups stood at 0.7 of main's brightness; measured on photographs (research 4) white boxes, faded planters and poles are lighter than they were painted here.
GAIN = {"styro": 1.60, "styro_edge": 1.48, "pl_white": 1.50, "clay_lime": 1.28, "clay_new": 1.20, "clay_moss": 1.34, "clay_glazed": 1.10, "box_salmon": 1.18, "box_brown": 1.35, "gl_blue": 1.45, "gl_brown": 1.75, "pl_blue": 1.22, "pl_grey": 1.22,
        "pl_green": 1.20, "pole_green": 1.35, "bamboo": 1.25, "block": 1.22, "block_side": 1.22, "soil_a": 1.12, "soil_b": 1.10, "soil_box": 1.12, "straw": 1.60, "bucket": 1.18, "can_green": 1.12, "plank": 1.20, "tin": 1.15}


def lifted(n, c):
    c = c * GAIN.get(n, 1.0) * 1.10                                                          # round 2: another tenth, the groups stood at 0.84 of the brightness by day
    return np.where(c > 0.72, 0.72 + 0.16 * np.tanh((c - 0.72) / 0.16), c)


def build(out=None):
    rects, used = pack(CELLS, (SIZE, SIZE), PAD)
    pic = np.zeros((SIZE, SIZE, 3), np.float32) + 0.2
    js = {}
    for n, (x, y, w, h) in rects.items():
        c = lifted(n, paint(n))
        assert c.shape == (h, w, 3), n
        pic[y - PAD:y + h + PAD, x - PAD:x + w + PAD] = np.pad(c, ((PAD, PAD), (PAD, PAD), (0, 0)), "edge")
        js[n] = [round((x + 0.5) / SIZE, 6), round(1 - (y + h - 0.5) / SIZE, 6), round((x + w - 0.5) / SIZE, 6), round(1 - (y + 0.5) / SIZE, 6)]
    d = out or os.path.join(A.TEX, "Plant_PotWare")
    os.makedirs(d, exist_ok=True)
    f = os.path.join(d, "Plant_PotWare_Color.png")
    Image.fromarray((np.clip(pic, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB").save(f, compress_level=9)
    with open(os.path.join(A.CELLS, "PotWare.json"), "w", encoding="utf-8") as fh:
        json.dump({"set": "PotWare", "size": [SIZE, SIZE], "cells": js}, fh, separators=(",", ":"), sort_keys=True)
        fh.write("\n")
    print("Plant_PotWare: %d cells, %.0f %% used" % (len(js), used * 100), flush=True)
    return f


if __name__ == "__main__":
    print(build())
