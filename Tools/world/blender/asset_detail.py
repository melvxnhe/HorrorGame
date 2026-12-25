"""asset_detail.py - the tiling detail maps of the shader Iwatsuki/Asset (keyword IW_DETAIL): what a surface shows from half a metre on, below the pixels of its own set.

  /home/user/bpyvenv/bin/python Tools/world/blender/asset_detail.py            writes Assets/Iwatsuki/Art/Textures/Asset_Detail/Asset_Detail_<Kind>_Pack.png (512 px, linear)

One picture per kind for the whole town: R colour, G normal y, B smoothness, A normal x, all round 0.5, so its small mips are neutral and it fades out by itself with
distance. TILE = metres one repeat covers; assetlib.entry() works out _DetailTiling from the pixels per metre of the set."""
import os
import sys

import numpy as np

N = 512
TILE = {"Paint": 0.11, "Plastic": 0.08, "Stone": 0.14, "Metal": 0.11, "Fabric": 0.06}
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "Assets", "Iwatsuki", "Art", "Textures", "Asset_Detail")


def clouds(r, lo, hi, tilt=0.0):
    """Periodic noise with features between lo and hi pixels, spread 1."""
    f = np.fft.rfft2(r.standard_normal((N, N)))
    y, x = np.fft.fftfreq(N)[:, None], np.fft.rfftfreq(N)[None]
    k = np.hypot(y, x) + 1e-9
    a = np.exp(-(k * lo) ** 4) * (1 - np.exp(-(k * hi) ** 4)) * k ** tilt
    a[0, 0] = 0
    v = np.fft.irfft2(f * a, s=(N, N))
    return v / v.std()


def lines(r, n, long, wide, one_way=None):
    """Hair-fine scratches that run over the edge of the tile."""
    out = np.zeros((N, N))
    for _ in range(n):
        a = r.uniform(0, np.pi) if one_way is None else r.normal(one_way, 0.12)
        L, c = long * np.exp(r.normal(-0.3, 0.6)), r.uniform(0, N, 2)
        t = np.arange(-L / 2, L / 2, 0.35)
        b = r.normal(0, 0.0012)
        y, x = c[0] + np.sin(a) * t + np.cos(a) * b * t * t, c[1] + np.cos(a) * t - np.sin(a) * b * t * t
        v = r.uniform(0.25, 1) * np.clip(1.2 - abs(t) / (L / 2), 0, 1)
        for dy in (0, 1):
            for dx in (0, 1):
                iy, ix = np.floor(y).astype(int) + dy, np.floor(x).astype(int) + dx
                w = (1 - abs(y - iy)) * (1 - abs(x - ix)) * v * wide
                np.maximum.at(out, (iy % N, ix % N), w)
    return out


def pits(r, n, lo, hi):
    """Round holes or grains: 0-1 in the middle."""
    out = np.zeros((N, N))
    yy, xx = np.mgrid[0:N, 0:N]
    for _ in range(n):
        cy, cx, q = r.uniform(0, N), r.uniform(0, N), np.exp(r.uniform(np.log(lo), np.log(hi)))
        dy, dx = (yy - cy + N / 2) % N - N / 2, (xx - cx + N / 2) % N - N / 2
        out = np.maximum(out, np.clip(1 - np.hypot(dy, dx) / q, 0, 1))
    return out


def pack(h, colour, smooth, slope):
    """h height (any unit; slope = its steepness after scaling), colour and smooth as deviations (-1..1)."""
    gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2
    k = slope / np.sqrt((gx ** 2 + gy ** 2).mean())
    c = [colour - colour.mean(), np.clip(-gy * k, -1, 1), smooth - smooth.mean(), np.clip(-gx * k, -1, 1)]
    return np.clip(np.stack(c, 2) * 0.5 + 0.5, 0, 1)


def kinds():
    r = np.random.default_rng(41)
    out = {}
    peel, fine, spots, sc, dot = clouds(r, 9, 30), clouds(r, 2, 6), clouds(r, 20, 90), lines(r, 210, 90, 1.0), pits(r, 90, 1.0, 2.4)
    out["Paint"] = pack(peel * 0.85 + fine * 0.10 - sc * 0.55 + dot * 1.2, 0.10 * fine + 0.10 * spots + 0.35 * sc - 0.5 * dot, 0.16 * spots + 0.14 * fine - 0.75 * sc - 0.5 * dot, 0.045)
    a, b = clouds(r, 5, 11), clouds(r, 2, 5)
    g = np.tanh(a * 1.4)
    out["Plastic"] = pack(g + 0.15 * b - 0.6 * lines(r, 60, 60, 1.0), 0.10 * g + 0.10 * b, -0.22 * g + 0.12 * b + 0.12 * clouds(r, 20, 90), 0.085)
    sand, grit, hole = clouds(r, 2.2, 7), pits(r, 420, 1.6, 6.5), pits(r, 70, 2.0, 7.0)
    tone = np.sin(clouds(r, 5, 12) * 2)
    out["Stone"] = pack(sand * 0.55 + 1.6 * np.sqrt(grit) - 3.2 * np.sqrt(hole), 0.28 * sand + 0.16 * tone * (grit > 0) - 0.55 * hole, 0.20 * sand + 0.2 * tone * (grit > 0), 0.22)
    s2 = lines(r, 420, 130, 1.0)
    out["Metal"] = pack(clouds(r, 6, 40) * 0.35 + clouds(r, 2, 5) * 0.2 - s2 * 1.1 + pits(r, 60, 1, 2.2) * 0.8, 0.12 * clouds(r, 8, 60) + 0.30 * s2, 0.26 * clouds(r, 8, 60) + 0.14 * clouds(r, 2, 5) - 0.45 * s2, 0.05)
    y, x = np.mgrid[0:N, 0:N] / N * np.pi * 2 * 26                                 # 52 threads each way in 6 cm
    over = np.sin(x) * np.sin(y) > 0
    h = np.where(over, abs(np.sin(x / 1)), abs(np.sin(y / 1)))
    fib = clouds(r, 1.5, 4)
    out["Fabric"] = pack(h * 2.2 + 0.25 * fib, 0.5 * (h - 0.5) + 0.12 * fib + 0.10 * clouds(r, 10, 60), 0.1 * fib, 0.30)
    return out


if __name__ == "__main__":
    from PIL import Image
    to = sys.argv[1] if len(sys.argv) > 1 else OUT
    os.makedirs(to, exist_ok=True)
    for k, a in kinds().items():
        Image.fromarray((a * 255 + 0.5).astype(np.uint8), "RGBA").save(os.path.join(to, "Asset_Detail_%s_Pack.png" % k), optimize=True)
        print("Asset_Detail_%s_Pack.png" % k, "mean %.3f %.3f %.3f %.3f" % tuple(a.reshape(-1, 4).mean(0)), "spread %.3f %.3f %.3f %.3f" % tuple(a.reshape(-1, 4).std(0)))
