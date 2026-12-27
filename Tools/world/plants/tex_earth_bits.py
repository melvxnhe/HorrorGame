#!/usr/bin/env python3
"""tex_earth_bits.py - what lies on the ground (family EARTH): Plant_EarthBits, 1024 x 512, one material for real geometry (pl_earth.py).

  zel cher cam oak shii crape   eight fallen leaves each, 128 x 64 (tip to the right): the skin of scanned dry leaves (src/scan_hornbeam_*.npz, CREDITS_PLANTS.md) drawn over the outline of
                                the species, toned to what lies under such a tree in August: brown and grey ones of the last months, one or two yellow, one green
  bamboo                        eight sheaths of light, straw-coloured leaves, 128 x 32
  twig straw husk stone petal   strips and patches for tubes, blades, shells, pebbles
  /home/user/bpyvenv/bin/python Tools/world/plants/tex_earth_bits.py      about 10 s"""
import os
import sys

import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import atlas as A  # noqa: E402
import leaves as L  # noqa: E402

LW, LH = 128, 64
# length m, width / length, (rise, fall) of the outline, tail, depth of the teeth, share of the leaf that has them, colours of the eight leaves
SPECIES = {
    "zel": (0.055, 0.42, 0.55, 0.85, 0.08, 0.035, 1.0, ((.41, .30, .19), (.35, .27, .18), (.30, .23, .16), (.45, .34, .22), (.38, .31, .22), (.27, .20, .14), (.45, .39, .17), (.27, .30, .13))),
    "cher": (0.085, 0.50, 0.60, 0.70, 0.12, 0.020, 1.0, ((.42, .25, .14), (.36, .22, .13), (.47, .31, .16), (.28, .18, .12), (.40, .30, .19), (.32, .24, .16), (.48, .37, .15), (.25, .28, .12))),
    "cam": (0.080, 0.45, 0.60, 0.80, 0.16, 0.0, 0.0, ((.42, .26, .16), (.36, .24, .15), (.46, .23, .13), (.30, .21, .14), (.40, .31, .21), (.45, .34, .22), (.26, .19, .13), (.47, .38, .16))),
    "oak": (0.092, 0.36, 0.80, 0.75, 0.10, 0.030, 0.5, ((.36, .27, .17), (.29, .22, .15), (.44, .38, .29), (.40, .29, .17), (.24, .18, .13), (.47, .41, .32), (.33, .23, .14), (.42, .36, .18))),
    "shii": (0.072, 0.34, 0.65, 0.85, 0.16, 0.0, 0.0, ((.38, .27, .16), (.43, .35, .25), (.31, .22, .14), (.46, .37, .24), (.27, .20, .14), (.36, .29, .20), (.41, .28, .15), (.45, .37, .17))),
    "crape": (0.046, 0.46, 0.55, 0.60, 0.03, 0.0, 0.0, ((.46, .22, .13), (.40, .26, .16), (.50, .33, .15), (.33, .20, .14), (.43, .30, .19), (.36, .25, .16), (.49, .40, .17), (.27, .29, .13))),
    "bamboo": (0.105, 0.125, 0.45, 0.90, 0.05, 0.0, 0.0, ((.56, .49, .35), (.50, .43, .30), (.60, .53, .39), (.46, .38, .26), (.54, .49, .38), (.49, .43, .28), (.58, .50, .33), (.42, .35, .25))),
}


def _dry(c, keep=0.70, dust=0.12):
    """round 2, claim R3: leaves of last month have lost their orange and lie under dust: less colour, a little grey-brown over it"""
    y = 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]
    return tuple((y + (v - y) * keep) * (1 - dust) + d * dust for v, d in zip(c, (0.40, 0.36, 0.29)))


SPECIES = {k: (*v[:7], tuple(_dry(c) for c in v[7])) for k, v in SPECIES.items()}


def skins():
    """scanned dry leaves in their own frame: rows across the leaf (-1..1), columns base to tip"""
    out = []
    for name in ("hornbeam_dry", "hornbeam_old"):
        with np.load(os.path.join(L.SRC, "scan_%s.npz" % name)) as z:
            for i in range(int(z["n"])):
                c, a, n = (L._decode(z["%s%d" % (k, i)]) for k in "can")
                c, n = c[..., :3].astype(np.float32) / 255, (n[..., :2].astype(np.float32) - 128) / 127
                a = a.astype(np.float32) / 255
                w = (a > 0.5).sum(1).astype(float)
                rows = np.flatnonzero(ndi.uniform_filter1d(w, 9) > 0.12 * w.max())           # without the stalk
                top, foot = rows[0], rows[-1]
                H = []
                ts = np.linspace(foot, top, 256).round().astype(int)
                lo, hi = [], []
                for r in ts:
                    x = np.flatnonzero(a[r] > 0.5)
                    lo.append(x[0] if len(x) else np.nan)
                    hi.append(x[-1] if len(x) else np.nan)
                lo, hi = (ndi.gaussian_filter1d(np.interp(range(256), np.flatnonzero(np.isfinite(q)), np.array(q)[np.isfinite(q)]), 6) for q in (np.array(lo), np.array(hi)))
                v = np.linspace(0.05, 0.95, 128)[:, None]
                yy, xx = np.broadcast_to(ts[None, :].astype(float), (128, 256)), lo + (hi - lo) * v
                g = [ndi.map_coordinates(q, (yy, xx), order=1, mode="nearest") for q in (*np.moveaxis(c, 2, 0), *np.moveaxis(n, 2, 0), a)]
                H = np.dstack(g[:3]), np.dstack([g[4], -g[3]]), g[5]                         # the leaf lies on its side now: along = x, left half up
                out.append(H)
    return out


def cell(sp, k, skin, rng, w, h):
    length, ratio, a, b, tail, tooth, toothed, tones = SPECIES[sp]
    s = 4
    W, H = w * s, h * s
    x = (np.arange(W) + 0.5) / W
    m = 5 / w                                                                 # empty border
    t = (x - m) / (1 - 2 * m)
    stalk = 0.10
    q = np.clip((t - stalk) / (1 - stalk), 0, 1)
    body = q ** a * np.maximum(1 - q / (1 - tail * 0.45), 0) ** b
    half = body / body.max() * ratio * rng.uniform(0.88, 1.08)
    half = np.maximum(half, 0.012 * (q > 0.5) * (1 - q) ** 0.5 * (q < 0.995))
    if tooth:
        f = (q * 26 * rng.uniform(0.9, 1.1)) % 1.0
        half = half * (1 - tooth * 3.0 * (1 - f) * (q > 1 - toothed) * (q > 0.05))
    half *= (1 - 2 * m) * w / h                                               # in half cells
    y = ((np.arange(H) + 0.5) / H * 2 - 1)[:, None]
    bow = 0.10 * rng.uniform(-1, 1) * (4 * np.clip(t, 0, 1) * (1 - np.clip(t, 0, 1)) - 0.5) * (0.6 if h == 64 else 1.0)          # not straight
    y = y - bow
    v = y / np.maximum(half, 1e-4)
    col, nor, al = skin
    yy, xx = np.clip((v * 0.5 + 0.5) * 127, 0, 127), np.broadcast_to(q * 255, (H, W))
    g = [ndi.map_coordinates(z, (yy, xx), order=1, mode="nearest") for z in (*np.moveaxis(col, 2, 0), *np.moveaxis(nor, 2, 0), al)]
    c, n = np.dstack(g[:3]), np.dstack(g[3:5])
    inside = (np.abs(v) < 1) & (q > 0) & (q < 1)
    alpha = inside * (g[5] > 0.5)
    stem = (np.abs(y) < 1.5 / h) & (t > 0) & (q <= 0.04)
    c[stem] = c.mean((0, 1)) * 0.75
    if sp == "bamboo":
        c = c.mean() + (c - c.mean()) * 0.35
        c = c * (1 + 0.10 * np.sin(v * 24))[..., None]
        n = n * 0.4 + np.dstack([0 * v, 0.18 * np.cos(v * 24)])
    # brown edges and spots, darker veins stay from the scan
    dry = np.clip((np.abs(v) - 0.72) * 2.5, 0, 1) * rng.uniform(0.0, 0.35)
    c = c * (1 - dry[..., None] * 0.6)
    alpha = np.where(stem, 1.0, alpha).astype(np.float32)

    def down(z):
        return z.reshape(h, s, w, s, -1).mean((1, 3)).squeeze()
    wa = alpha[..., None]
    c, n, alpha = down(c * wa) / np.maximum(down(wa.repeat(3, 2)), 1e-3), down(n * wa), down(alpha)
    c = np.where(alpha[..., None] > 0.02, c, np.array(tones[k]))
    lum = (c @ np.array((0.3, 0.59, 0.11), np.float32))[..., None]                 # the hues of the scan (yellow, purple spots) only by half
    c = 0.42 * c + 0.58 * lum * np.array(tones[k]) / (np.array(tones[k]) @ np.array((0.3, 0.59, 0.11)))
    c = A.calibrate(np.clip(c, 0, 1).astype(np.float32), alpha, tones[k])
    c = np.array(tones[k]) + (c - np.array(tones[k])) * 1.25
    return dict(albedo=np.clip(c, 0.02, 0.9), normal=np.clip(n * 0.9, -0.8, 0.8), through=np.full((h, w), 0.42 if k > 5 else 0.22, np.float32),
                gloss=np.full((h, w), {"cam": 0.5, "oak": 0.45, "shii": 0.45}.get(sp, 0.28), np.float32), alpha=alpha, size_m=(length, length * h / w))


def noise(rng, h, w, sy, sx):
    f = ndi.gaussian_filter(rng.standard_normal((h, w)), (sy, sx), mode="wrap")
    return (f / f.std()).astype(np.float32)


def strip(rng, h, w, base, streak, spread, bump, through=0.0, gloss=0.2):
    f = 0.7 * noise(rng, h, w, *streak) + 0.3 * noise(rng, h, w, 0.7, 0.7)
    c = np.array(base, np.float32) * (1 + spread * f)[..., None]
    gy, gx = np.gradient(f)
    return dict(albedo=np.clip(c, 0.02, 0.9), normal=np.clip(np.dstack([-gx, gy]) * bump, -0.7, 0.7), through=np.full((h, w), through, np.float32), gloss=np.full((h, w), gloss, np.float32))


def main():
    at = A.Atlas("EarthBits", (1024, 512))
    sk = skins()
    y = 0
    for sp in SPECIES:
        h = 32 if sp == "bamboo" else LH
        for k in range(8):
            rng = L.rng_of("earthbits", sp, k)
            pic = cell(sp, k, sk[int(rng.integers(len(sk)))], rng, LW, h)
            at.strip("%s%d" % (sp, k), (k * LW, y, LW, h), pic, size_m=pic["size_m"])
        y += h
    r = L.rng_of("earthbits", "strips")
    at.strip("twig", (0, y, 384, 32), strip(r, 32, 384, (0.27, 0.225, 0.18), (1.2, 14), 0.20, 0.5))
    at.strip("twig_pale", (384, y, 384, 32), strip(r, 32, 384, (0.40, 0.35, 0.29), (1.2, 18), 0.16, 0.5))
    at.strip("straw", (768, y, 256, 32), strip(r, 32, 256, (0.56, 0.48, 0.32), (0.8, 40), 0.13, 0.35, through=0.3))
    y += 32
    husk = strip(r, 64, 128, (0.47, 0.29, 0.13), (2.0, 2.5), 0.15, 0.5, through=0.75, gloss=0.62)       # what a cicada leaves: clear amber
    ring = 0.5 + 0.5 * np.cos(np.linspace(0, 2 * np.pi * 8, 128))[None, :]
    husk["albedo"] = husk["albedo"] * (0.80 + 0.28 * ring)[..., None]
    at.strip("husk", (0, y, 128, 32), husk)
    at.strip("nut", (128, y, 64, 32), strip(r, 32, 64, (0.33, 0.20, 0.11), (1.0, 6.0), 0.10, 0.2, gloss=0.6))
    st = strip(r, 32, 192, (0.40, 0.385, 0.36), (2.2, 2.2), 0.13, 0.35, gloss=0.15)
    st["albedo"] = st["albedo"] * (np.array([(1, 1, 1), (0.82, 0.80, 0.78), (1.12, 1.06, 0.96)])[np.arange(192) // 64])[None]
    at.strip("stone", (192, y, 192, 32), st)
    at.strip("clod", (384, y, 128, 32), strip(r, 32, 128, (0.31, 0.26, 0.205), (1.6, 1.6), 0.22, 0.6, gloss=0.05))
    for k in range(8):                                                       # petals of the crape myrtle: crumpled, frayed, some already brown
        q = L.rng_of("earthbits", "petal", k)
        s, n = 4, 32
        yy, xx = np.mgrid[0:n * s, 0:n * s] / (n * s) * 2 - 1
        th, rad = np.arctan2(yy, xx + 0.25), np.hypot(yy, xx + 0.25)
        edge = 0.72 * (0.72 + 0.28 * np.cos(th)) * (1 + 0.10 * np.sin(th * 9 + q.uniform(0, 6)) + 0.05 * np.sin(th * 17 + q.uniform(0, 6)))
        al = ((rad < edge) | ((np.abs(yy) < 0.06) & (xx < -0.2) & (xx > -0.9))).astype(np.float32)
        f = noise(q, n * s, n * s, 5, 5)
        old = 0.15 + 0.75 * (k / 7) ** 1.5
        c = np.array((0.74, 0.33, 0.48)) * (1 - old) + np.array((0.45, 0.31, 0.24)) * old
        c = c * (1 + 0.10 * f)[..., None]
        gy, gx = np.gradient(f)

        def down(z):
            return z.reshape(n, s, n, s, -1).mean((1, 3)).squeeze()
        at.strip("petal%d" % k, (512 + 32 * k, y, 32, 32), dict(albedo=np.clip(down(c), 0, 0.9), normal=np.clip(down(np.dstack([-gx, gy]) * 1.2), -0.7, 0.7), through=np.full((n, n), 0.8, np.float32),
                                                                gloss=np.full((n, n), 0.1, np.float32), alpha=down(al)), size_m=(0.016, 0.016))
    at.save()
    import tex_earth
    tex_earth.fit_bits()


if __name__ == "__main__":
    main()
