"""asset_wear.py - materials and wear for assetlib.py (read the manual there), painted in numpy on the baked pictures.

Everything is computed in space, not in the picture: noise is read by the position of the pixel on the asset, water runs down the real shape, distances
are metres. So nothing shows at the seams of the texture and nothing stretches. Colours are sRGB 0-1 as in the game (Gamma project), heights are metres.
A stack is a list of layers; a layer is a function of the Surf. The makers below (enamel(...), rust(...)) return such functions.
"""
import math
import time

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
from scipy.special import ndtr

import asset_bake as K
from asset_bake import note

VOL, WAVE = 128, 16.0                 # noise volume: cells, cells per feature
_vol = {}


def _soft(which):
    """Periodic Gaussian noise volume with features about WAVE cells wide, mean 0, spread 1."""
    if which not in _vol:
        r = np.random.default_rng(9000 + which)
        f = np.fft.rfftn(r.standard_normal((VOL,) * 3).astype(np.float32))
        k = np.fft.fftfreq(VOL)[:, None, None] ** 2 + np.fft.fftfreq(VOL)[None, :, None] ** 2 + np.fft.rfftfreq(VOL)[None, None, :] ** 2
        k = np.sqrt(k) * WAVE
        v = np.fft.irfftn(f * np.exp(-((k - 1.0) / 0.42) ** 2), s=(VOL,) * 3, axes=(0, 1, 2)).astype(np.float32)
        _vol[which] = v / v.std()
    return _vol[which]


def _turned(seed):
    r = np.random.default_rng(int(seed) * 7919 + 13)
    q = r.standard_normal((3, 3))
    q, _ = np.linalg.qr(q)
    return q, r.uniform(0, VOL, 3)


def noise_at(P, size, seed=1, octaves=4, gain=0.55, stretch=None):
    """Clouds with features `size` metres wide, evenly spread over 0-1: noise < 0.2 is true on a fifth of the surface. stretch = (1, 1, 6): six times as
    long along z (before the turn)."""
    P = np.asarray(P, np.float32)
    if stretch is not None:
        P = P / np.array(stretch, np.float32)
    out, var, a = np.zeros(len(P), np.float32), 0.0, 1.0
    for o in range(octaves):
        q, off = _turned(seed * 31 + o)
        c = (P @ (q * (WAVE / size * 2 ** o)).astype(np.float32).T + off.astype(np.float32)).T
        out += a * ndimage.map_coordinates(_soft((seed + o) % 3), c, order=1, mode="grid-wrap", prefilter=False)
        var += a * a
        a *= gain
    return ndtr(out / (math.sqrt(var) * 0.965)).astype(np.float32)


def step(x, a, b):
    """Smooth 0 -> 1 between a and b (a > b: 1 -> 0)."""
    w = np.asarray(b, np.float32) - np.asarray(a, np.float32)
    t = np.clip((x - a) / np.where(w == 0, 1e-9, w), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    t = np.asarray(t)
    return a + (b - a) * (t[:, None] if t.ndim == 1 and np.ndim(b) and (np.ndim(b) == 2 or np.shape(b) == (3,)) else t)


def rgb(*c):
    return np.array(c, np.float32)


class Surf:
    """The surface while it is painted. Per valid pixel: P position, N normal, up = N.z, ao, sky, near, cav, kap (see Bakes), mpp;
    written by the layers: col (n, 3), smo smoothness, met metallic, hgt height (m), dirt, emi (n, 3), alpha."""

    def __init__(s, B, seed=1):
        s.B, s.seed, s.v = B, seed, B.valid
        s.at = np.nonzero(s.v)
        g = lambda a: a[s.v]  # noqa: E731
        s.P, s.N = g(B.P).astype(np.float32), g(B.N).astype(np.float32)
        s.up = s.N[:, 2]
        s.ao, s.sky, s.near, s.cav, s.kap, s.mpp = (g(x).astype(np.float32) for x in (B.ao, B.sky, B.near, B.cav, B.kap, B.mpp))
        s.n = len(s.P)
        s.w = {k: g(a) for k, a in B.ids.items()}
        s.tags = {k: g(a) for k, a in B.tags.items()}
        s.groups = {k: g(a) for k, a in B.groups.items()}
        s.col, s.smo, s.met = np.full((s.n, 3), 0.5, np.float32), np.full(s.n, 0.3, np.float32), np.zeros(s.n, np.float32)
        s.hgt, s.dirt, s.alpha, s.emi = np.zeros(s.n, np.float32), np.zeros(s.n, np.float32), np.ones(s.n, np.float32), None
        s.foot = float(s.P[:, 2].min())
        s.keep = {}
        s._tree = None

    # ---------------- where
    def part(s, name):
        """Share of the pixel that is this material key, tag or bake group; '*' = everything, 'a|b' = either, a function gets the Surf."""
        if callable(name):
            return np.asarray(name(s), np.float32)
        if name == "*":
            return np.ones(s.n, np.float32)
        out = np.zeros(s.n, np.float32)
        for k in name.split("|"):
            a = s.w.get(k, s.tags.get(k, s.groups.get(k)))
            if a is None:
                raise KeyError("no material, tag or group %r; there are %s" % (k, sorted(set(s.w) | set(s.tags) | set(s.groups))))
            out = np.maximum(out, a)
        return out

    def noise(s, size, seed=1, octaves=4, gain=0.55, stretch=None, P=None):
        return noise_at(s.P if P is None else P, size, seed + s.seed * 101, octaves, gain, stretch)

    def img(s, a, empty=0.0):
        o = np.full(s.v.shape + a.shape[1:], empty, np.float32)
        o[s.at] = a
        return o

    def soft(s, a, metres):
        """Blurred by `metres` inside the charts."""
        return K.blur(s.img(a), s.v, metres / float(np.median(s.mpp)))[s.at]

    @property
    def tree(s):
        if s._tree is None:
            s._tree = cKDTree(s.P, balanced_tree=False, compact_nodes=False)
        return s._tree

    def dist(s, mask, reach):
        """Metres to the nearest pixel where mask > 0.5, at most `reach` (over the whole shape, also round corners and over seams)."""
        out = np.full(s.n, reach, np.float32)
        src = s.P[np.asarray(mask) > 0.5]
        if not len(src):
            return out
        if len(src) > 150000:
            src = src[:: len(src) // 150000 + 1]
        t = cKDTree(src, balanced_tree=False, compact_nodes=False)
        y, x = s.at
        half = (y % 2 == 0) & (x % 2 == 0) if s.n > 1200000 else np.ones(s.n, bool)
        d, _ = t.query(s.P[half], distance_upper_bound=reach, workers=-1)
        d = np.minimum(d, reach).astype(np.float32)
        if half.all():
            return d
        im, on = np.zeros((s.v.shape[0] // 2,) * 2, np.float32), np.zeros((s.v.shape[0] // 2,) * 2, bool)
        im[y[half] // 2, x[half] // 2], on[y[half] // 2, x[half] // 2] = d, True
        im = K.fill(im, on) if not on.all() else im
        return ndimage.map_coordinates(im, [y / 2.0, x / 2.0], order=1, mode="nearest", prefilter=False).astype(np.float32)

    def edge(s, reach=0.006, k=110.0, of=None):
        """1 on outer edges, falling to 0 at `reach` metres beside them (k = curvature 1/m from which a bend is an edge)."""
        key = ("edge", reach, k, of)
        if key not in s.keep:
            m = s.kap > k
            if of:
                m &= s.part(of) > 0.4
            s.keep[key] = 1 - s.dist(m, reach) / reach
        return s.keep[key]

    def spot(s, at, r):
        """1 at a place (x, y, z), 0 from r metres on."""
        return np.clip(1 - np.linalg.norm(s.P - np.array(at, np.float32), axis=1) / r, 0, 1)

    def cells(s, size, seed=1, where=None):
        """Cells `size` metres wide: distance to the middle (0-1), random number per cell, distance to the next wall (0-1)."""
        on = np.ones(s.n, bool) if where is None else np.asarray(where) > 0
        d, idn, wall = np.ones(s.n, np.float32), np.zeros(s.n, np.float32), np.ones(s.n, np.float32)
        P = s.P[on]
        if not len(P):
            return d, idn, wall
        r = np.random.default_rng(seed * 131 + s.seed)
        q = np.unique(np.floor(P[:: max(1, len(P) // 2000000)] / size).astype(np.int64), axis=0)
        q = np.unique((q[:, None] + np.array([(a, b, c) for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1)])).reshape(-1, 3), axis=0)
        pts = (q + r.uniform(0.08, 0.92, q.shape)) * size
        num = r.uniform(0, 1, len(pts)).astype(np.float32)
        dd, ii = cKDTree(pts).query(P, k=2, workers=-1)
        d[on], idn[on], wall[on] = np.minimum(dd[:, 0] / size, 1), num[ii[:, 0]], np.minimum((dd[:, 1] - dd[:, 0]) / size, 1)
        return d, idn, wall

    # ---------------- write
    def put(s, m, col=None, smo=None, met=None, up=None, dirt=None):
        """Lays something over the surface where m (0-1): colour, smoothness, metallic, `up` metres of height on top, loose dirt."""
        m = np.clip(m, 0, 1).astype(np.float32)
        if col is not None:
            col = np.asarray(col, np.float32)
            s.col += (np.clip(col, 0, 1) - s.col) * m[:, None]
        if smo is not None:
            s.smo += (np.clip(smo, 0, 1) - s.smo) * m
        if met is not None:
            s.met += (met - s.met) * m
        if up is not None:
            s.hgt += up * m
        if dirt is not None:
            s.dirt += (dirt - s.dirt) * m
        return s

    def shade(s, f):
        """Multiplies the colour (f: number per pixel or (n, 3))."""
        f = np.asarray(f, np.float32)
        s.col = np.clip(s.col * (f if f.ndim == 2 else f[:, None]), 0, 1)
        return s

    # ---------------- things that move over the surface
    def _lay(s, pts, amount, width, out, k=9):
        w = np.maximum(width, float(np.median(s.mpp)) * 0.55)
        d, i = s.tree.query(pts, k=k, distance_upper_bound=float(np.max(w)) * 2.2, workers=-1)
        g = np.exp(-(d / (w[:, None] if np.ndim(w) else w)) ** 2) * (amount[:, None] if np.ndim(amount) else amount)
        ok = i < s.n
        np.maximum.at(out, i[ok], g[ok].astype(np.float32))

    def runs(s, src, n=900, length=0.35, width=0.0022, wander=0.22, seed=1, start=0.0, taper=0.5):
        """Water that starts where src (0-1 per pixel) is high and runs down over the real shape, round edges and over gaps, until it is used up or drips
        off. Returns 0-1 per pixel. n = number of runs per call, length and width in metres (each run differs)."""
        out = np.zeros(s.n, np.float32)
        p = np.asarray(src, np.float64)
        if p.sum() <= 0:
            return out
        r = np.random.default_rng(seed * 577 + s.seed)
        c = np.cumsum(p)
        i = np.searchsorted(c, r.uniform(0, c[-1], n)).clip(0, s.n - 1)
        pos = s.P[i].astype(np.float64)
        nor = s.N[i].astype(np.float64)
        L = length * np.exp(r.normal(-0.35, 0.65, n))
        W = width * np.exp(r.normal(0, 0.45, n))
        A = r.uniform(0.35, 1.0, n) ** 1.3 * np.clip(p[i] / max(p.max(), 1e-9), 0.2, 1)
        way = np.zeros(n)
        drift = r.normal(0, 1, n)
        st = max(float(np.median(s.mpp)) * 1.3, 0.0011)
        on = np.ones(n, bool)
        for _ in range(int(length * 5 / st)):
            j = np.nonzero(on)[0]
            if not len(j):
                break
            g = np.zeros((len(j), 3))
            g[:, 2] = -1
            nn = nor[j]
            g -= nn * (g * nn).sum(1)[:, None]
            fall = np.linalg.norm(g, axis=1)
            side = np.cross(nn, g)
            drift[j] = drift[j] * 0.96 + r.normal(0, 0.28, len(j))
            d = g + side * (drift[j] * wander)[:, None]
            d /= np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]
            q = pos[j] + d * st
            dd, k = s.tree.query(q, distance_upper_bound=st * 4 + 0.003, workers=-1)
            good = (k < s.n) & (fall > 0.03) & (way[j] < L[j])
            on[j[~good]] = False
            j, q, k = j[good], q[good], k[good]
            if not len(j):
                break
            nn = s.N[k].astype(np.float64)
            pos[j] = q - nn * ((q - s.P[k]) * nn).sum(1)[:, None]
            nor[j] = nn
            way[j] += st
            t = way[j] / L[j]
            s._lay(pos[j], A[j] * step(t, 1.0, taper) * step(way[j], -1e-6, start + 1e-6), W[j] * (1.15 - 0.5 * t), out)
        return out

    def strokes(s, where, n=300, length=0.03, width=0.0003, along=None, spread=25.0, seed=1, bend=0.15):
        """Scratches: n strokes on the places where `where` is high, along a direction (x, y, z) laid into the surface (None: any), off by up to `spread`
        degrees. 0-1 per pixel."""
        out = np.zeros(s.n, np.float32)
        p = np.asarray(where, np.float64)
        if p.sum() <= 0:
            return out
        r = np.random.default_rng(seed * 911 + s.seed)
        c = np.cumsum(p)
        i = np.searchsorted(c, r.uniform(0, c[-1], n)).clip(0, s.n - 1)
        N = s.N[i].astype(np.float64)
        d = r.standard_normal((n, 3)) if along is None else np.array(along, float) + np.tan(np.radians(spread)) * r.standard_normal((n, 3)) * 0.6
        d -= N * (d * N).sum(1)[:, None]
        d /= np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]
        side = np.cross(N, d)
        L = length * np.exp(r.normal(-0.3, 0.7, n))
        st = float(np.median(s.mpp)) * 0.6
        m = np.clip((L / st).astype(int), 2, 900)
        k = np.repeat(np.arange(n), m)
        t = (np.arange(len(k)) - np.repeat(np.concatenate([[0], np.cumsum(m)[:-1]]), m)) / np.repeat(m, m)
        b = r.normal(0, bend, n)
        pts = s.P[i][k] + d[k] * ((t - 0.5) * L[k])[:, None] + side[k] * (b[k] * L[k] * (t - 0.5) ** 2)[:, None]
        a = r.uniform(0.25, 1, n)[k] * np.sin(math.pi * np.clip(t, 0.02, 0.98)) ** 0.5
        s._lay(pts, a, width * np.exp(r.normal(0, 0.3, n))[k], out, 5)
        return out

    def project(s, at, normal, w, h, up=(0, 0, 1), deep=0.004, turn=0.0):
        """Places a flat picture: returns u, v (0-1 inside) and the mask of the pixels it covers (soft by a pixel)."""
        n = np.array(normal, float); n /= np.linalg.norm(n)
        y = np.array(up, float) - n * (np.array(up, float) @ n)
        y /= np.linalg.norm(y)
        x = np.cross(y, n)
        a = math.radians(turn)
        x, y = x * math.cos(a) + y * math.sin(a), y * math.cos(a) - x * math.sin(a)
        d = s.P - np.array(at, np.float32)
        u, v = (d @ x) / w + 0.5, (d @ y) / h + 0.5
        px = s.mpp
        m = np.clip(np.minimum(np.minimum(u, 1 - u) * w, np.minimum(v, 1 - v) * h) / px + 0.5, 0, 1) * (abs(d @ n) < deep) * (s.N @ n > 0.5)
        return u.astype(np.float32), v.astype(np.float32), m.astype(np.float32)

    def picture(s, pic, u, v, w):
        """Reads a picture (array (h, w, 3 or 4) 0-1, first row on top) at u, v, sharp for w metres of width."""
        a = np.asarray(pic, np.float32)
        f = a.shape[1] / w * float(np.median(s.mpp))                                # picture pixels per texture pixel
        if f > 1.15:
            a = ndimage.gaussian_filter(a, (f * 0.42, f * 0.42, 0), mode="nearest")
        c = [(1 - v) * a.shape[0] - 0.5, u * a.shape[1] - 0.5]
        return np.stack([ndimage.map_coordinates(a[..., i], c, order=1, mode="nearest", prefilter=False) for i in range(a.shape[2])], 1)

    # ---------------- result
    def normal(s):
        """Baked normal plus the height of the layers."""
        h = s.img(s.hgt)
        h = K.fill(h, s.v)
        gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * s.B.mpp)
        gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * s.B.mpp)
        T = s.B.TN
        nz = np.maximum(T[..., 2], 0.05)
        n = np.stack([T[..., 0] / nz - gx, T[..., 1] / nz - gy, np.ones_like(nz)], 2)
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        n[~s.v] = (0, 0, 1)
        return n


def paint(B, stack, seed=1):
    """Runs a stack of layers over the bakes and returns the Surf."""
    t0 = time.time()
    s = Surf(B, seed)
    slow = []
    for f in stack:
        t = time.time()
        f(s)
        slow.append((time.time() - t, getattr(f, "called", "layer")))
    note("paint: %d layers in %.0f s; slowest %s" % (len(stack), time.time() - t0, ", ".join("%s %.1f" % (n, t) for t, n in sorted(slow, reverse=True)[:5])))
    return s


def layer(f):
    """Maker of a layer: name(args)(surf)."""
    def make(*a, **k):
        def go(s):
            return f(s, *a, **k)
        go.called = f.__name__
        return go
    make.__name__, make.__doc__, make.plain = f.__name__, f.__doc__, f
    return make


# ==================================================================================================== base materials (what it is made of)
@layer
def enamel(s, part, colour, gloss=0.62, age=0.4, peel=1.0, seed=1):
    """Sprayed and baked paint on sheet metal. gloss = smoothness when new, age 0 new - 1 thirty years: uneven tone, yellowed, dull where the sun gets at it.
    peel = orange peel. Powder coat: gloss 0.45, peel 1.8. A sheet is never quite flat: the long waves show in the highlights."""
    m = s.part(part)
    c = rgb(*colour)
    big, mid = s.noise(0.35, seed, 3), s.noise(0.05, seed + 1, 4)
    sun = np.clip(s.sky * 1.7, 0, 1)
    warm = rgb(1.03, 1.0, 0.93)
    col = c * (1 + 0.05 * age * (big - 0.5) * 2 + 0.035 * age * (mid - 0.5) * 2)[:, None]
    col = mix(col, col * warm, age * 0.8 * step(big, 0.2, 0.9))
    grey = col.mean(1, keepdims=True)
    col = col + (grey - col) * (0.22 * age * sun)[:, None] + (0.06 * age * sun * (0.4 + mid))[:, None]
    dull = age * (0.35 + 0.65 * sun) * (0.55 + 0.45 * big)
    smo = gloss * (1 - 0.5 * dull) + 0.05 * (mid - 0.5)
    waves = 0.00035 * (s.noise(0.28, seed + 3, 2) - 0.5) + 0.00006 * (s.noise(0.06, seed + 4, 2) - 0.5)
    fine = 0.0000085 * peel * (s.noise(0.0032, seed + 5, 2) - 0.5) * 2
    s.put(m, col, smo, 0.0)
    s.hgt += m * (waves + fine)


@layer
def zinc(s, part, tone=0.60, spangle=0.010, age=0.5, seed=1):
    """Hot-dip galvanised steel: crystals, dull grey-white bloom with age."""
    m = s.part(part)
    d, idn, wall = s.cells(spangle, seed, m)
    n, f = s.noise(0.09, seed, 4), s.noise(0.006, seed + 1, 3)
    val = tone * (1 + (0.20 * (idn - 0.5) * (1 - 0.6 * age)) + 0.10 * (n - 0.5) + 0.06 * (f - 0.5))
    col = val[:, None] * rgb(0.985, 1.0, 1.012)
    white = age * step(n + 0.25 * (f - 0.5), 0.55, 0.95)
    col = mix(col, rgb(0.70, 0.71, 0.70) * (0.92 + 0.16 * f)[:, None], white * 0.55)
    s.put(m, col, 0.50 + 0.16 * (idn - 0.5) - 0.20 * age - 0.14 * white + 0.05 * (f - 0.5), 0.72 - 0.35 * white - 0.15 * age)
    s.hgt += m * (0.00002 * (idn - 0.5) + 0.00005 * (s.noise(0.02, seed + 2, 3) - 0.5) + 0.000012 * (f - 0.5))


@layer
def metal(s, part, kind="stainless", brush=None, age=0.3, seed=1):
    """stainless, aluminium, chrome, steel (bare, oiled), castiron, brass, zinc_cast. brush = (x, y, z) direction of the grinding marks."""
    T = {"stainless": ((0.66, 0.655, 0.64), 0.66, 0.85), "aluminium": ((0.74, 0.745, 0.75), 0.56, 0.8), "chrome": ((0.80, 0.81, 0.82), 0.90, 0.95), "steel": ((0.50, 0.49, 0.47), 0.52, 0.8),
         "castiron": ((0.23, 0.225, 0.22), 0.34, 0.45), "brass": ((0.72, 0.60, 0.34), 0.60, 0.85), "zinc_cast": ((0.60, 0.605, 0.61), 0.52, 0.8)}
    c, sm, me = T[kind]
    m = s.part(part)
    n, f = s.noise(0.05, seed, 4), s.noise(0.004, seed + 1, 3)
    col = rgb(*c) * (1 + 0.08 * (n - 0.5) + 0.05 * (f - 0.5))[:, None]
    smo = sm + 0.08 * (n - 0.5)
    h = 0.000008 * (f - 0.5)
    if kind in ("castiron", "zinc_cast"):
        k = 6 if kind == "castiron" else 1.2
        h = h + k * 0.00002 * (s.noise(0.0025, seed + 2, 3) - 0.5) + k * 0.00003 * (s.noise(0.012, seed + 3, 3) - 0.5)
    if brush is not None:
        g = _grain(s, brush, 0.0011, 0.05, seed + 5)
        col = col * (1 + 0.07 * (g - 0.5))[:, None]
        smo = smo + 0.12 * (g - 0.5)
        h = h + 0.000006 * (g - 0.5)
    tarnish = age * step(n, 0.45, 1.0)
    col = mix(col, col * rgb(0.80, 0.77, 0.72), tarnish)
    s.put(m, col, smo - 0.22 * tarnish, me - 0.25 * tarnish)
    s.hgt += m * h


def _grain(s, way, fine, long, seed, P=None):
    """Noise drawn out along a direction: fine metres wide, long metres long."""
    a = np.array(way, float); a /= np.linalg.norm(a)
    P = s.P if P is None else P
    t = (P @ a.astype(np.float32))[:, None]
    q = (P - t * a.astype(np.float32)) + t * a.astype(np.float32) * (fine / long)
    return noise_at(q, fine, seed + s.seed * 101, 3, 0.7)


@layer
def plastic(s, part, colour, gloss=0.45, age=0.4, grain=0.3, seed=1):
    """Moulded plastic; age bleaches and chalks what the sky sees; grain = the texture of the mould."""
    m = s.part(part)
    n, f = s.noise(0.08, seed, 4), s.noise(0.0018, seed + 1, 2)
    sun = np.clip(s.sky * 1.6, 0, 1) * (0.6 + 0.4 * n)
    c = rgb(*colour) * (1 + 0.04 * (n - 0.5))[:, None]
    lum = c.mean(1, keepdims=True)
    chalk = age * sun
    c = c + (lum - c) * (0.45 * chalk)[:, None]
    c = mix(c, 0.35 * c + 0.65 * rgb(0.80, 0.79, 0.75), chalk * 0.38 * step(s.noise(0.03, seed + 2, 4), 0.2, 0.9))
    s.put(m, c, gloss * (1 - 0.55 * chalk) + 0.04 * (n - 0.5), 0.0)
    s.hgt += m * 0.00002 * grain * (f - 0.5)


@layer
def rubber(s, part, colour=(0.075, 0.073, 0.07), age=0.5, seed=1):
    """Black rubber: grey bloom with age, fine cracks where it is bent."""
    m = s.part(part)
    n, f = s.noise(0.04, seed, 4), s.noise(0.002, seed + 1, 3)
    c = mix(rgb(*colour) * (1 + 0.2 * (f - 0.5))[:, None], rgb(0.23, 0.225, 0.21), age * 0.55 * step(n, 0.3, 1.0))
    s.put(m, c, 0.28 - 0.12 * age + 0.06 * (n - 0.5), 0.0)
    d, _, wall = s.cells(0.004, seed, m)
    cr = step(wall, 0.10, 0.02) * age * step(s.noise(0.02, seed + 3, 3), 0.55, 0.9)
    s.put(m * cr, rgb(0.03, 0.03, 0.03), None, None, -0.00008)
    s.hgt += m * 0.00001 * (f - 0.5)


@layer
def concrete(s, part, tone=(0.60, 0.59, 0.565), kind="cast", age=0.5, worn=0.5, seed=1):
    """cast (smooth from the form, air holes, sand skin), block (open, coarse), washed (exposed gravel). worn = lost skin at the edges, down to sand and stone."""
    m = s.part(part)
    big, mid, f, g = s.noise(0.25, seed, 4), s.noise(0.04, seed + 1, 5), s.noise(0.0022, seed + 2, 3), s.noise(0.009, seed + 3, 3)
    col = rgb(*tone) * (1 + 0.16 * (big - 0.5) + 0.12 * (mid - 0.5) + 0.10 * (f - 0.5))[:, None]
    col = mix(col, col * rgb(1.0, 0.965, 0.90), step(mid, 0.5, 1.0) * 0.7)
    k = {"cast": 1.0, "block": 3.2, "washed": 2.0}[kind]
    h = 0.00007 * k * (f - 0.5) + 0.00022 * k * (g - 0.5) + 0.0006 * (big - 0.5)
    smo = 0.16 + 0.10 * (mid - 0.5) - 0.03 * k
    # air holes
    size = 0.011 if kind == "cast" else 0.006
    d, idn, _ = s.cells(size, seed + 5, m)
    r = 0.05 + 0.30 * np.clip(idn - (0.72 if kind == "cast" else 0.35), 0, 1)
    hole = step(d, r, r * 0.55) * (idn > (0.72 if kind == "cast" else 0.35))
    # skin lost: sand, then stones
    e = s.edge(0.022, 60, part if isinstance(part, str) else None)
    lost = step(e * 0.75 + 0.55 * (mid - 0.5) + 0.35 * (g - 0.5) + 0.30 * (big - 0.5), 0.98 - 0.62 * worn, 1.05 - 0.62 * worn)
    if kind == "washed":
        lost = np.ones(s.n, np.float32)
    ds, ids, ws = s.cells(0.0085, seed + 7, m * (lost > 0.01))
    stone = step(ws, 0.05, 0.16) * (ids > 0.35)
    sc = (0.40 + 0.34 * ids)[:, None] * mix(np.tile(rgb(1.0, 0.97, 0.90), (s.n, 1)), rgb(0.90, 0.96, 1.0), ids)
    raw = mix(rgb(0.56, 0.53, 0.47) * (0.86 + 0.28 * f)[:, None], sc, stone * 0.8)
    s.put(m, col, smo, 0.0)
    s.hgt += m * h
    s.put(m * hole * (1 - lost), col * 0.62, 0.06, None, -0.0011)
    s.put(m * lost, raw, 0.10 + 0.10 * stone, 0.0)
    s.hgt += m * lost * (-0.0016 + 0.0011 * stone * np.sqrt(np.clip(1 - ds ** 2 * 2.2, 0, 1)) + 0.0003 * (f - 0.5))
    # rain has washed the cement out: darker, greener below and in the corners
    wet = age * np.clip(0.75 * step(s.P[:, 2] - s.foot, 0.16, 0.0) + 0.6 * (1 - s.near) + 0.5 * (big - 0.45), 0, 1)
    s.put(m * wet * 0.55 * (0.4 + 0.6 * mid), col * rgb(0.60, 0.59, 0.53), None, None)


@layer
def stone(s, part, tone=(0.55, 0.54, 0.52), grain=0.0035, polish=0.15, seed=1):
    """Granite: three minerals, split faces rough, sawn faces with polish."""
    m = s.part(part)
    d, idn, wall = s.cells(grain, seed, m)
    n, f = s.noise(0.12, seed, 4), s.noise(0.0015, seed + 1, 3)
    c = np.where(idn[:, None] < 0.16, rgb(0.17, 0.17, 0.18), np.where(idn[:, None] < 0.55, rgb(0.62, 0.60, 0.56), rgb(0.74, 0.73, 0.70)))
    c = c * (rgb(*tone) / 0.60) * (0.90 + 0.12 * n + 0.10 * f)[:, None]
    s.put(m, c, polish + 0.25 * (idn - 0.5) * polish + 0.05 * (f - 0.5), 0.0)
    s.hgt += m * ((1 - polish) * (0.00015 * (idn - 0.5) + 0.00012 * (f - 0.5)) + 0.0004 * (1 - polish) * (s.noise(0.02, seed + 3, 4) - 0.5))


@layer
def wood(s, part, tone=(0.52, 0.38, 0.25), along=(1, 0, 0), age=0.5, gloss=0.15, coat=None, worn=0.5, ring=0.012, seed=1):
    """Wood with rings cut by the real faces, end grain included. coat = colour of the paint on it, worn off at edges and along the grain; age greys it."""
    m = s.part(part)
    a = np.array(along, float); a /= np.linalg.norm(a)
    r = np.random.default_rng(seed)
    o = np.array([0, 0, 1.0]) if abs(a[2]) < 0.9 else np.array([1.0, 0, 0])
    x = np.cross(a, o); x /= np.linalg.norm(x); y = np.cross(a, x)
    t = s.P @ a
    X, Y = s.P @ x + r.uniform(0.05, 0.12), s.P @ y + r.uniform(0.03, 0.10)
    q = np.stack([X, Y, t * 0.12], 1)
    rad = np.sqrt(X ** 2 + Y ** 2) + 0.010 * (noise_at(q, 0.05, seed + 3, 3) - 0.5) + 0.0015 * (noise_at(q, 0.012, seed + 4, 2) - 0.5)
    ph = rad / ring
    fr = ph % 1.0
    late = step(fr, 0.45, 0.93) * step(fr, 1.0, 0.95)
    late *= 0.6 + 0.4 * np.random.default_rng(seed + 5).uniform(0, 1, 4096)[(ph.astype(int)) % 4096]
    fib = _grain(s, a, 0.0008, 0.04, seed + 6)
    pore = step(_grain(s, a, 0.0011, 0.02, seed + 7), 0.80, 0.92)
    c = rgb(*tone) * (1 + 0.10 * (fib - 0.5))[:, None]
    c = mix(c, rgb(*tone) * rgb(0.66, 0.58, 0.50), late * 0.75)
    c = c * (1 - 0.25 * pore)[:, None]
    sky = np.clip(s.sky * 1.6, 0, 1)
    grey = np.clip(age * (0.35 + 0.65 * sky) * (0.7 + 0.6 * (s.noise(0.12, seed + 8, 4) - 0.3)), 0, 1)
    c = mix(c, rgb(0.50, 0.49, 0.46) * (0.80 + 0.35 * fib - 0.30 * late)[:, None], grey * 0.85)
    h = 0.00010 * age * (late - 0.5) + 0.00005 * (fib - 0.5) - 0.00016 * pore * (0.3 + age)
    crack = step(_grain(s, a, 0.004, 0.16, seed + 9), 0.965 - 0.03 * age, 0.985) * age
    c = c * (1 - 0.75 * crack)[:, None]
    s.put(m, c, gloss * (1 - 0.6 * grey) + 0.05 * (fib - 0.5), 0.0)
    s.hgt += m * (h - 0.0008 * crack)
    if coat is not None:
        n = s.noise(0.03, seed + 11, 4)
        off = step(0.55 * s.edge(0.010, 90) + 0.45 * n + 0.28 * late + 0.25 * (fib - 0.5) + 0.35 * crack + 0.2 * (s.noise(0.3, seed + 12, 3) - 0.5), 1.10 - 0.62 * worn, 1.14 - 0.62 * worn)
        on = m * (1 - off)
        cc = rgb(*coat) * (1 + 0.06 * (n - 0.5) + 0.05 * (fib - 0.5))[:, None]
        s.put(on, cc, 0.34 - 0.18 * age * sky, 0.0, 0.00014)


@layer
def ceramic(s, part, colour=(0.86, 0.85, 0.81), gloss=0.86, craze=0.0, seed=1):
    """Glazed ceramic, porcelain insulators; craze = net of fine cracks with dirt in them."""
    m = s.part(part)
    n = s.noise(0.05, seed, 3)
    s.put(m, rgb(*colour) * (0.97 + 0.06 * n)[:, None], gloss, 0.0)
    s.hgt += m * 0.00006 * (s.noise(0.02, seed + 1, 2) - 0.5)
    if craze:
        _, _, w = s.cells(0.012, seed, m)
        s.put(m * step(w, 0.05, 0.01) * craze, rgb(0.42, 0.36, 0.28), None, None, -0.00002)


@layer
def leather(s, part, colour, age=0.4, grain=0.0024, seed=1):
    """Vinyl leather: pebbled skin, polished where people sit, cracked at the folds."""
    m = s.part(part)
    d, idn, w = s.cells(grain, seed, m)
    n = s.noise(0.10, seed, 4)
    peb = step(w, 0.0, 0.35)
    c = rgb(*colour) * (0.90 + 0.12 * peb + 0.06 * (idn - 0.5) + 0.10 * (n - 0.5))[:, None]
    rub = age * np.clip(s.edge(0.04, 25) * 0.6 + np.clip(s.up, 0, 1) * 0.5, 0, 1) * (0.5 + n * 0.7)
    s.put(m, mix(c, c * 1.18 + 0.03, rub * 0.5), 0.36 + 0.22 * rub - 0.05 * (1 - peb), 0.0)
    s.hgt += m * 0.00009 * peb * (1 - 0.6 * rub)
    _, _, cw = s.cells(0.016, seed + 3, m)
    cr = step(cw, 0.06, 0.012) * step(rub + 0.4 * (n - 0.5), 0.45, 0.7)
    s.put(m * cr, c * 0.45 + 0.10, 0.15, None, -0.00025)


@layer
def velvet(s, part, colour, worn=0.4, seed=1):
    """Pile fabric: no gloss, brushed patches lighter or darker, bald where it is used."""
    m = s.part(part)
    n, f, b = s.noise(0.07, seed, 3), s.noise(0.0012, seed + 1, 2), s.noise(0.02, seed + 2, 3)
    brush = step(n, 0.35, 0.65)
    c = rgb(*colour) * (0.78 + 0.34 * brush + 0.30 * (f - 0.5))[:, None]
    bald = worn * step(s.edge(0.03, 30) + 0.5 * (b - 0.5), 0.55, 1.1)
    s.put(m, mix(c, rgb(*colour) * 0.75 + 0.14, bald), 0.05 + 0.10 * bald, 0.0)
    s.hgt += m * 0.00012 * (f - 0.5) * (1 - bald)


@layer
def cloth(s, part, colour, thread=0.0011, seed=1, gloss=0.06):
    """Woven fabric along the unrolled chart of G.cloth: threads over and under."""
    m = s.part(part)
    uv = s.keep.get("uv")
    x, z = (s.P[:, 0], s.P[:, 2]) if uv is None else (uv[:, 0], uv[:, 1])
    a, b = x / thread * math.pi, z / thread * math.pi
    over = np.sin(a) * np.sin(b) > 0
    h = np.where(over, abs(np.sin(a)), abs(np.sin(b)))
    n = s.noise(0.06, seed, 4)
    s.put(m, rgb(*colour) * (0.86 + 0.16 * h + 0.10 * (n - 0.5))[:, None], gloss, 0.0)
    s.hgt += m * 0.00010 * h


@layer
def paper(s, part, colour=(0.86, 0.84, 0.78), age=0.5, seed=1):
    m = s.part(part)
    n, f = s.noise(0.05, seed, 4), s.noise(0.0012, seed + 1, 3)
    c = mix(rgb(*colour) * (0.97 + 0.05 * f)[:, None], rgb(0.74, 0.63, 0.44), age * 0.6 * step(n + 0.4 * s.edge(0.02, 100), 0.5, 1.2))
    s.put(m, c, 0.12, 0.0)
    s.hgt += m * (0.00001 * (f - 0.5) + 0.0004 * age * (s.noise(0.05, seed + 2, 2) - 0.5))


@layer
def glass(s, part, tint=(0.05, 0.06, 0.06), dirty=0.3, clear=0.12, seed=1):
    """Pane: alpha = how much it covers; dirt covers more, most at the lower edge and in the corners."""
    m = s.part(part)
    n = s.noise(0.06, seed, 5)
    d = np.clip(dirty * (0.25 + 0.9 * (1 - s.near) + 0.5 * step(n, 0.5, 1.0)), 0, 1)
    s.put(m, mix(np.tile(rgb(*tint), (s.n, 1)), rgb(0.42, 0.40, 0.35), d), 0.94 - 0.55 * d, 0.0)
    s.alpha += (clear + (1 - clear) * 0.75 * d - s.alpha) * m


@layer
def plain(s, part, colour, smooth=0.3, metallic=0.0, height=0.0):
    """Nothing but a colour (the dark inside of a slot)."""
    s.put(s.part(part), np.tile(rgb(*colour), (s.n, 1)), smooth, metallic, height)


# ==================================================================================================== what happened to it
RUST = (rgb(0.58, 0.30, 0.12), rgb(0.40, 0.20, 0.10), rgb(0.24, 0.13, 0.085))     # fresh, old, black


def _rust_colour(s, seed, stage):
    a, b, f = s.noise(0.018, seed, 4), s.noise(0.005, seed + 1, 3), s.noise(0.0016, seed + 2, 2)
    c = mix(np.tile(RUST[1], (s.n, 1)), RUST[0], np.clip(step(a, 0.45, 0.95) * (1.15 - 0.6 * stage), 0, 1))
    c = mix(c, RUST[2], step(b, 0.62 - 0.30 * stage, 0.95))
    return c * (0.84 + 0.32 * f)[:, None], a, b, f


@layer
def chips(s, part, amount=0.5, reach=0.008, under="rust", primer=(0.46, 0.27, 0.21), bolts=0.6, scatter=0.3, size=0.012, depth=0.00012, seed=1, where=None):
    """Paint broken off: along outer edges, round bolts, a few knocks elsewhere (scatter). A rim of primer, below it `under`: rust, steel, zinc, wood.
    The bare metal is what later layers (rust) may start from: s.keep['bare']."""
    m = s.part(part)
    e = s.edge(reach, 110, part if isinstance(part, str) and part in s.w else None)
    if "bolt" in s.tags and bolts:
        e = np.maximum(e, bolts * (1 - s.dist(s.tags["bolt"], 0.012) / 0.012))
    big, a, b, c = s.noise(0.16, seed, 3), s.noise(size, seed + 1, 4, 0.6), s.noise(size * 0.28, seed + 2, 3, 0.6), s.noise(size * 2.2, seed + 3, 4)
    x = 0.80 * e + 0.42 * (a - 0.5) + 0.18 * (b - 0.5) + 0.38 * (big - 0.5)
    t = 1.02 - 0.62 * amount
    knocks = 0.30 * (c - 0.5) + 0.46 * (a - 0.5) + 0.2 * (b - 0.5) + 0.16 * (big - 0.5)
    x = np.maximum(x - t, knocks - (0.52 - 0.17 * scatter) if scatter > 0 else -1)
    if where is not None:
        x = x - 0.6 * (1 - np.clip(s.part(where), 0, 1))
    px = 0.012
    bare = step(x, 0.0, px) * m
    prim = step(x, -0.030, -0.030 + px) * m
    f = s.noise(0.002, seed + 5, 3)
    s.put(prim, rgb(*primer) * (0.92 + 0.16 * f)[:, None], 0.22, 0.0, -depth * 0.45)
    if under == "rust":
        col, ra, rb, rf = _rust_colour(s, seed + 7, 0.45)
        s.put(bare, col, 0.10 + 0.12 * (1 - rb), 0.0, -depth * 0.55)
        s.hgt += bare * (0.00016 * (rb - 0.4) + 0.00007 * (rf - 0.5))
    else:
        tone = {"steel": (0.46, 0.455, 0.44), "zinc": (0.58, 0.59, 0.59), "wood": (0.55, 0.42, 0.29), "plastic": (0.30, 0.30, 0.30)}[under]
        s.put(bare, rgb(*tone) * (0.90 + 0.20 * f)[:, None], 0.42 if under in ("steel", "zinc") else 0.15, 0.6 if under in ("steel", "zinc") else 0.0, -depth * 0.55)
    # the paint stands up a little round the hole
    s.hgt += m * (step(x, -0.10, -0.03) * (1 - prim)) * depth * 0.5
    s.keep["bare"] = np.maximum(s.keep.get("bare", 0), bare)
    return bare


@layer
def rust(s, part, amount=0.4, stage=0.5, edge=0.6, seams=0.6, bolts=0.5, foot=0.3, seed=1, size=0.03):
    """Rust that comes through: from edges, seams, bolts and from the foot upwards. stage 0 = thin orange film, 0.5 = blistered paint and brown crust, 1 = black scale."""
    m = s.part(part)
    big, a, b = s.noise(0.20, seed, 3), s.noise(size, seed + 1, 5, 0.62), s.noise(size * 0.2, seed + 2, 3)
    x = 0.55 * edge * s.edge(0.016, 100)
    x = np.maximum(x, 0.62 * seams * np.clip(1.25 - 1.6 * s.near, 0, 1))
    if "bolt" in s.tags and bolts:
        x = np.maximum(x, 0.60 * bolts * (1 - s.dist(s.tags["bolt"], 0.02) / 0.02))
    if "bare" in s.keep:
        x = np.maximum(x, 0.35 * s.soft(s.keep["bare"], 0.003))
    x = np.maximum(x, foot * 0.75 * step(s.P[:, 2] - s.foot, 0.22, 0.0))
    x = x + 0.60 * (a - 0.5) + 0.14 * (b - 0.5) + 0.32 * (big - 0.5)
    t = 0.92 - 0.72 * amount
    core, rim, halo = step(x, t, t + 0.05), step(x, t - 0.05, t), step(x, t - 0.24, t + 0.02)
    col, ra, rb, rf = _rust_colour(s, seed + 11, stage)
    s.put(m * halo * 0.42, s.col * rgb(0.93, 0.76, 0.56), None, None)                        # stained paint
    s.hgt += m * rim * (1 - core) * 0.00022 * stage                                           # paint lifted by it
    s.put(m * core, col, 0.09 + 0.10 * (1 - rb), 0.0)
    s.hgt += m * core * ((0.00010 + 0.00030 * stage) * (rb - 0.35) + 0.00010 * (rf - 0.5) + 0.00018 * stage)
    s.keep["rust"] = np.maximum(s.keep.get("rust", 0), m * core)


@layer
def streaks(s, src="rust", colour=(0.42, 0.22, 0.10), n=500, length=0.22, width=0.0026, strength=0.6, on="*", seed=1, smo=None):
    """Runs below a source: 'rust' or 'bare' (what those layers left), a part, or a function. They follow gravity over the real shape."""
    a = s.keep[src] if isinstance(src, str) and src in s.keep else s.part(src)
    side = np.clip(1.15 - abs(s.up) * 1.2, 0, 1)
    wide = s.runs(a * (0.15 + side), n // 3, length * 0.7, width * 3.2, 0.10, seed + 1)
    thin = s.runs(a * (0.15 + side), n, length, width, 0.16, seed)
    r = np.clip(0.45 * wide + 0.80 * thin, 0, 1) * (0.55 + 0.75 * (s.noise(0.02, seed + 2, 4, stretch=(1, 1, 3)) - 0.2))
    s.put(s.part(on) * np.clip(r, 0, 1) * strength, s.col * 0.35 + rgb(*colour) * 0.65, smo, None)


@layer
def rain(s, part="*", strength=0.5, n=1100, length=0.6, width=0.0035, colour=(0.20, 0.19, 0.165), clean=0.35, seed=1, src=None):
    """Dirt drawn down by rain: dark runs from ledges, seams and the lower edges of everything that sticks out, and lighter ones where water washes."""
    m = s.part(part)
    side = np.clip(1.2 - 1.4 * abs(s.up), 0, 1)
    if src is None:
        ledge = np.clip(s.edge(0.004, 140), 0, 1) * 0.6 + np.clip(1.1 - 1.5 * s.near, 0, 1)
        src = ledge * (0.05 + step(s.noise(0.05, seed + 3, 3), 0.55, 0.9)) * np.clip(s.sky * 2.2, 0.08, 1)
    a = s.runs(src, n, length, width, 0.10, seed)
    b = s.runs(src, n // 5, length * 0.8, width * 4.5, 0.06, seed + 1)
    veil = s.noise(0.05, seed + 4, 4, stretch=(1, 1, 7))
    d = np.clip(a * 0.55 + b * 0.55, 0, 1) * (0.45 + 0.8 * veil) * side
    s.put(m * d * strength, s.col * 0.45 + rgb(*colour) * 0.55, s.smo * 0.75, None, dirt=np.maximum(s.dirt, 0.6 * d))
    w = s.runs(np.clip(s.up, 0, 1) * 0.0 + src, n // 3, length, width * 1.6, 0.08, seed + 2) * side
    s.put(m * w * clean * strength, np.clip(s.col * 1.10 + 0.02, 0, 1), s.smo * 0.9 + 0.05, None)


@layer
def dust(s, amount=0.5, colour=(0.44, 0.41, 0.34), part="*", seed=1):
    """What settles: level faces, ledges, corners of the upper side; thin film elsewhere. Washed off where the rain runs down."""
    m = s.part(part)
    n, f, b = s.noise(0.06, seed, 5), s.noise(0.0025, seed + 1, 3), s.noise(0.25, seed + 2, 3)
    lev = step(s.up, 0.35, 0.92)
    corner = np.clip(1.15 - s.near * 1.05, 0, 1)
    d = lev * (0.30 + 0.55 * n + 0.75 * corner + 0.25 * (b - 0.5)) + 0.16 * corner * (s.up > -0.2) + 0.05 * n
    d = np.clip(d * amount * (0.80 + 0.4 * f), 0, 1)
    s.put(m * d * 0.92, rgb(*colour) * (0.84 + 0.30 * f)[:, None], 0.07, 0.0, 0.00006, np.maximum(s.dirt, d))
    s.hgt += m * lev * d * 0.00008 * (f - 0.5)


@layer
def splash(s, height=0.35, amount=0.6, colour=(0.36, 0.32, 0.26), part="*", seed=1):
    """Mud and drops thrown up from the ground: a dense foot, single dried drops above it."""
    m = s.part(part)
    z = (s.P[:, 2] - max(s.foot, 0.0)) / height
    side = np.clip(1.25 - abs(s.up), 0.15, 1) * np.clip(s.sky * 2.2 + 0.15, 0, 1)
    n, f = s.noise(0.05, seed, 5), s.noise(0.003, seed + 1, 3)
    fall = np.clip(1 - z, 0, 1)
    film = np.clip(fall ** 2.2 * (0.35 + 0.9 * n) - 0.05, 0, 1)
    drops = np.zeros(s.n, np.float32)
    on = m * (fall > 0.02)
    for i, sz in enumerate((0.012, 0.006, 0.0035)):
        d, idn, _ = s.cells(sz, seed + 5 + i, on)
        r = 0.42 * idn ** 2 * (0.35 + 0.65 * fall)
        drops = np.maximum(drops, step(d, r, r * 0.72) * (idn > 1.0 - 0.75 * fall) * (0.4 + 0.6 * (d / np.maximum(r, 1e-3))))
    d = np.clip((film + 0.70 * drops * fall ** 0.5) * amount * side, 0, 1)
    s.put(m * d * 0.9, rgb(*colour) * (0.84 + 0.30 * f)[:, None], 0.08, 0.0, 0.00005, np.maximum(s.dirt, d))


@layer
def fingers(s, at, r=0.07, strength=0.5, n=40, seed=1, part="*"):
    """Grease and wear of hands round a place: a dark shiny film, single prints dragged downwards."""
    m = s.part(part) * s.spot(at, r * 1.6)
    q = np.random.default_rng(seed + 71)
    film = step(m, 0.05, 0.9) * (0.35 + 0.65 * s.noise(0.02, seed, 4))
    pr = np.zeros(s.n, np.float32)
    N = s.N[np.argmin(np.linalg.norm(s.P - np.array(at, np.float32), axis=1))]
    up = np.array([0, 0, 1.0]); x = np.cross(up, N); x /= max(np.linalg.norm(x), 1e-6)
    for _ in range(n):
        c = np.array(at) + x * q.normal(0, r * 0.5) + up * q.normal(-r * 0.15, r * 0.55)
        a = q.normal(0.5, 0.5)
        d = s.P - c.astype(np.float32)
        u, v = d @ (x * math.cos(a) + up * math.sin(a)), d @ (up * math.cos(a) - x * math.sin(a))
        e = np.sqrt((u / 0.0062) ** 2 + (v / (0.0095 if q.random() < 0.7 else 0.022)) ** 2)
        pr = np.maximum(pr, step(e, 1.0, 0.75) * (0.6 + 0.4 * np.sin(np.sqrt((u * 1.0) ** 2 + (v * 0.8 + 0.004) ** 2) / 0.00055 * math.pi)) * q.uniform(0.3, 1) * (s.N @ N > 0.8))
    s.put(np.clip(film * 0.35 + pr * 0.5, 0, 1) * strength * s.part(part), s.col * rgb(0.72, 0.69, 0.63), np.clip(s.smo + 0.14, 0, 0.8), None)


@layer
def scratches(s, part, n=250, length=0.035, width=0.00035, along=None, spread=30, where=None, colour=None, strength=0.6, depth=0.00004, seed=1):
    """Fine lines: lighter (colour None: the paint scuffed white), or down to `colour`."""
    m = s.part(part)
    w = m * (s.part(where) if where is not None else (0.2 + s.noise(0.12, seed, 3) ** 3 * 2))
    k = s.strokes(w, n, length, width, along, spread, seed) * m
    s.put(k * strength, np.clip(s.col * 0.75 + 0.22, 0, 1) if colour is None else np.tile(rgb(*colour), (s.n, 1)), s.smo * 0.8, None, -depth)


@layer
def scuffs(s, part, height=(0.0, 0.35), n=60, colour=(0.10, 0.10, 0.10), strength=0.45, seed=1, along=(1, 0, 0.15)):
    """Marks of shoes, tyres and bags: broad soft strokes between two heights."""
    z = s.P[:, 2]
    w = s.part(part) * step(z, height[0], height[0] + 0.03) * step(z, height[1], height[1] - 0.05) * np.clip(1.2 - abs(s.up) * 1.4, 0, 1)
    k = s.strokes(w, n, 0.05, 0.0035, along, 18, seed, 0.5) * step(s.noise(0.004, seed + 1, 3), 0.25, 0.7)
    s.put(k * strength * s.part(part), np.tile(rgb(*colour), (s.n, 1)), 0.3, None)


@layer
def dents(s, part, places, seed=1):
    """places = [((x, y, z), radius, depth), ...] pressed into the sheet, with a soft rim (no geometry needed)."""
    m = s.part(part)
    for at_, r, d in places:
        x = np.linalg.norm(s.P - np.array(at_, np.float32), axis=1) / r
        x = x * (0.85 + 0.3 * s.noise(r * 0.9, seed, 2))
        s.hgt += m * d * (-np.exp(-(x ** 2) * 2.4) + 0.22 * np.exp(-((x - 1.15) ** 2) * 9))


@layer
def moss(s, amount=0.4, part="*", height=0.3, colour=(0.24, 0.29, 0.13), seed=1):
    """Moss and algae in damp corners near the ground and on the side away from the sun."""
    m = s.part(part)
    n, f = s.noise(0.03, seed, 5), s.noise(0.0022, seed + 1, 2)
    damp = np.clip(1.15 - 1.2 * s.near, 0, 1) * 0.7 + 0.45 * step(s.P[:, 2] - s.foot, height, 0) + 0.18 * np.clip(s.N[:, 1], 0, 1)
    x = damp + 0.8 * (n - 0.5)
    d = step(x, 1.0 - 0.6 * amount, 1.12 - 0.6 * amount)
    film = step(x, 0.7 - 0.6 * amount, 1.05 - 0.6 * amount)
    s.put(m * film * 0.35, s.col * rgb(0.72, 0.80, 0.55), None, None)
    s.put(m * d, rgb(*colour) * (0.65 + 0.75 * f)[:, None], 0.05, 0.0, 0.0006, np.maximum(s.dirt, 0.3))
    s.hgt += m * d * 0.0005 * (f - 0.5)


@layer
def sticker(s, pic, at, w, h, normal=(0, -1, 0), up=(0, 0, 1), turn=0.0, gloss=0.45, age=0.4, lift=None, torn=0.0, thick=0.00018, bleach=0.5, on="*", seed=1):
    """A print or film from a picture (array or path; first row on top, alpha = cut-out). lift = corner that comes off: 'tl', 'tr', 'bl', 'br'. torn = share
    that is gone (glue stays). age: yellowed and cracked, bleach: red and yellow go first."""
    a = load(pic) if isinstance(pic, str) else np.asarray(pic, np.float32)
    u, v, m = s.project(at, normal, w, h, up, turn=turn)
    m = m * s.part(on)
    if m.max() <= 0:
        return note("WARN sticker finds no surface at", at)
    c = s.picture(a, u, v, w)
    if c.shape[1] == 4:
        m = m * c[:, 3]
        c = c[:, :3]
    n, f = s.noise(0.02, seed, 4), s.noise(0.0015, seed + 1, 3)
    if bleach:
        g = c.mean(1, keepdims=True)
        c = c + (np.stack([0.5 * c[:, 0] + 0.5 * g[:, 0] + 0.08, 0.85 * c[:, 1] + 0.15 * g[:, 0] + 0.05, 0.92 * c[:, 2] + 0.08 * g[:, 0] + 0.04], 1) - c) * (bleach * (0.6 + 0.5 * (n - 0.3)))[:, None]
    c = mix(c, c * rgb(0.97, 0.91, 0.76), age * 0.7) * (0.96 + 0.08 * f)[:, None]
    gone = np.zeros(s.n, np.float32)
    if torn > 0:
        rag = 0.55 * s.noise(max(w, h) * 0.5, seed + 2, 5, 0.6) + 0.45 * np.clip(1.3 * np.maximum(abs(u - 0.5), abs(v - 0.5)) * 2 - 0.3, 0, 1)
        q = np.quantile(rag[m > 0.5], 1 - torn) if (m > 0.5).any() else 1.0
        gone = step(rag, q - 0.006, q + 0.006)
        s.put(m * gone * 0.7, s.col * 0.8 + rgb(0.58, 0.54, 0.44) * 0.2, 0.12, None, 0.00002)        # glue with dust in it
    k = m * (1 - gone)
    cr = np.zeros(s.n, np.float32)
    if age > 0.3:
        _, _, wl = s.cells(0.009, seed + 4, k)
        cr = step(wl, 0.05, 0.012) * step(n, 0.55, 0.85) * (age - 0.3)
    s.put(k, c * (1 - 0.45 * cr)[:, None], gloss * (1 - 0.5 * age) + 0.05 * (n - 0.5), 0.0, thick)
    s.hgt += k * 0.00004 * (s.noise(0.012, seed + 6, 3) - 0.5) * (0.4 + age)
    if lift:
        x = (u if "l" in lift else 1 - u) * w + ((1 - v) if "t" in lift else v) * h
        z = np.clip(1 - x / (0.30 * min(w, h) + 0.004), 0, 1)
        s.hgt += k * 0.0016 * z ** 1.6
        s.put(k * step(z, 0.55, 1.0) * 0.5, c * 0.55 + rgb(0.78, 0.76, 0.70) * 0.45, 0.2, None)
        dark = m * step(z, 0.0, 0.25) * (1 - step(z, 0.25, 0.6))
        s.put(dark * 0.25, s.col * 0.7, None, None)
    # dirt gathers at the edge of the film
    rim = np.clip(1 - np.minimum(np.minimum(u, 1 - u) * w, np.minimum(v, 1 - v) * h) / 0.0022, 0, 1) * k
    s.put(rim * 0.40 * (0.4 + n), s.col * rgb(0.55, 0.52, 0.45), None, None)


@layer
def sign(s, pic, at, w, h, normal=(0, -1, 0), up=(0, 0, 1), turn=0.0, gloss=0.6, on="*", deep=0.004):
    """A print that is part of the thing (enamelled sign, name plate, dial): sharp, no edge of its own. Alpha = where it covers."""
    a = load(pic) if isinstance(pic, str) else np.asarray(pic, np.float32)
    u, v, m = s.project(at, normal, w, h, up, deep, turn)
    c = s.picture(a, u, v, w)
    s.put(m * s.part(on) * (c[:, 3] if c.shape[1] == 4 else 1), c[:, :3], gloss, 0.0)


@layer
def glow(s, part, colour, strength=1.0, pic=None):
    """Emission: writes _Emission.png."""
    if s.emi is None:
        s.emi = np.zeros((s.n, 3), np.float32)
    s.emi += (rgb(*colour) * strength - s.emi) * s.part(part)[:, None]


@layer
def corners(s, strength=0.35, small=0.5, part="*"):
    """Baked corners in the colour itself (dirt sits there, and the game's probes light everything from all sides). Keep it low: the mask carries the rest."""
    m = s.part(part)
    s.shade(1 - m * strength * (1 - s.ao) * 0.8 - m * strength * small * (1 - s.cav) * 0.8)


@layer
def tune(s, part="*", bright=1.0, smooth=0.0, tint=(1, 1, 1)):
    """Last corrections."""
    m = s.part(part)
    s.col = np.clip(s.col * (1 + (rgb(*tint) * bright - 1) * m[:, None]), 0, 1)
    s.smo = np.clip(s.smo + smooth * m, 0, 1)


def load(path):
    from PIL import Image
    return np.asarray(Image.open(path).convert("RGBA"), np.float32) / 255.0
