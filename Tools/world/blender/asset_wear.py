"""asset_wear.py - materials and wear for assetlib.py (read the manual there), painted in numpy on the baked pictures.

Everything is computed in space, not in the picture: noise is read by the position of the pixel on the asset, water runs down the real shape, distances
are metres. So nothing shows at the seams of the texture and nothing stretches. Colours are sRGB 0-1 as in the game (Gamma project), heights are metres.
A stack is a list of layers; a layer is a function of the Surf. The makers below (enamel(...), rust(...)) return such functions.
"""
import math
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
from scipy.special import ndtr

import asset_bake as K
from asset_bake import note

VOL, WAVE = 128, 16.0                 # noise volume: cells, cells per feature
_vol = {}
_four = ThreadPoolExecutor(4)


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


def _octaves(size, seed, octaves, gain, stretch):
    turn, a = [], 1.0
    for o in range(octaves):
        q, off = _turned(seed * 31 + o)
        q = q * (WAVE / size * 2 ** o) / (1.0 if stretch is None else np.array(stretch, float))
        turn.append((q.astype(np.float32).T, off.astype(np.float32), _soft((seed + o) % 3), a, size / 2 ** o))
        a *= gain
    return turn, 1 / (math.sqrt(sum(t[3] ** 2 for t in turn)) * 0.965)


def _sum(P, turn):
    """Gaussian clouds of these octaves at the points, not normalised."""
    def part(p):
        out = np.zeros(len(p), np.float32)
        for q, off, vol, w, _ in turn:
            out += w * ndimage.map_coordinates(vol, (p @ q + off).T, order=1, mode="grid-wrap", prefilter=False)
        return out
    if len(P) < 40000:
        return part(P)
    return np.concatenate(list(_four.map(part, np.array_split(P, 8 if len(P) < 1e6 else 24))))


def noise_at(P, size, seed=1, octaves=4, gain=0.55, stretch=None):
    """Clouds with features `size` metres wide, evenly spread over 0-1: noise < 0.2 is true on a fifth of the surface. stretch = (1, 1, 6): six times as
    long along z."""
    turn, norm = _octaves(size, int(seed), octaves, gain, stretch)
    return _even(_sum(np.asarray(P, np.float32), turn) * norm)


_NDTR = ndtr(np.linspace(-6, 6, 4097)).astype(np.float32)


def _even(x):
    """Normal distribution -> evenly spread 0-1 (table: ten times as fast as ndtr)."""
    x = np.clip((x + 6) * (4096 / 12), 0, 4095.999)
    i = x.astype(np.int32)
    return _NDTR[i] + (_NDTR[i + 1] - _NDTR[i]) * (x - i)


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
    written by the layers: col (n, 3), smo smoothness, met metallic, hgt height (m), dirt, emi (n, 3), alpha, fine (share of the detail map, 0 on films),
    mark (prints that glow, films that throw light back)."""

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
        s.fine, s.mark = np.ones(s.n, np.float32), np.zeros(s.n, np.float32)         # share of the detail map here (0 on films and prints); prints that glow, film that throws light back
        s._tree, s._grid = None, {}

    # ---------------- a part of it (a layer for the rubber need not look at the paint)
    def take(s, idx):
        t = object.__new__(Surf)
        t.__dict__.update(s.__dict__)
        for k in ("P", "N", "up", "ao", "sky", "near", "cav", "kap", "mpp", "col", "smo", "met", "hgt", "dirt", "alpha", "fine", "mark"):
            setattr(t, k, getattr(s, k)[idx])
        t.emi = None if s.emi is None else s.emi[idx]
        t.w, t.tags, t.groups = ({k: a[idx] for k, a in d.items()} for d in (s.w, s.tags, s.groups))
        t.keep = {k: a[idx] for k, a in s.keep.items() if isinstance(a, np.ndarray) and len(a) == s.n}
        t.n, t.at, t._tree, t._grid = len(idx), (s.at[0][idx], s.at[1][idx]), None, {}
        t.v = np.zeros_like(s.v)
        t.v[t.at] = True
        return t

    def back(s, t, idx):
        for k in ("col", "smo", "met", "hgt", "dirt", "alpha", "fine", "mark"):
            getattr(s, k)[idx] = getattr(t, k)
        if t.emi is not None:
            s.emi = np.zeros((s.n, 3), np.float32) if s.emi is None else s.emi
            s.emi[idx] = t.emi
        for k, a in t.keep.items():
            if isinstance(k, str):
                if k not in s.keep:
                    s.keep[k] = np.zeros((s.n,) + a.shape[1:], np.float32)
                s.keep[k][idx] = a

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
        """Clouds `size` metres wide (noise_at), 0-1. What is wider than a dozen pixels is worked out on every 2nd or 4th pixel only."""
        if P is not None:
            return noise_at(P, size, seed + s.seed * 101, octaves, gain, stretch)
        turn, norm = _octaves(size, int(seed + s.seed * 101), octaves, gain, stretch)
        px = float(np.median(s.mpp))
        out, left = np.zeros(s.n, np.float32), turn
        if s.n > 30000:
            for k in (4, 2):
                on = [t for t in left if t[4] > 5.0 * k * px]
                if on:
                    left = [t for t in left if t[4] <= 5.0 * k * px]
                    out += s._coarse(k, on)
        if left:
            out += _sum(s.P, left)
        return _even(out * norm)

    def _coarse(s, k, turn):
        """The octaves on blocks of k x k pixels, drawn out to the pixels; exact where a chart ends."""
        from PIL import Image
        if k not in s._grid:
            y, x = s.at
            n = s.v.shape[0] // k
            c, inv = np.unique((y // k).astype(np.int64) * n + x // k, return_inverse=True)
            cnt = np.bincount(inv).astype(np.float32)
            P = np.stack([np.bincount(inv, s.P[:, i]) for i in range(3)], 1).astype(np.float32) / cnt[:, None]
            whole = np.zeros(n * n, np.uint8)
            whole[c] = cnt == k * k
            whole = ndimage.minimum_filter(whole.reshape(n, n), 3, mode="constant")
            rim = np.nonzero((whole[y // k, x // k] == 0) | (s.mpp > 1.3 * np.median(s.mpp)))[0]
            s._grid[k] = (n, c, P, rim)
        n, c, P, rim = s._grid[k]
        im = np.zeros(n * n, np.float32)
        im[c] = _sum(P, turn)
        out = np.asarray(Image.fromarray(im.reshape(n, n)).resize((s.v.shape[1], s.v.shape[0]), Image.BILINEAR))[s.at]
        if len(rim):
            out = out.copy()
            out[rim] = _sum(s.P[rim], turn)
        return out

    def inside(s, mask, reach=0.02):
        """Metres from the rim of a mask (> 0.5), counted inwards (0 outside); fast, in the picture: the end of a chart is no rim."""
        return s._edt(np.asarray(mask) > 0.5, reach)

    def outside(s, mask, reach=0.02):
        """Metres to a mask (> 0.5), 0 inside; fast, in the picture (dist() also looks round corners and over seams)."""
        return s._edt(np.asarray(mask) <= 0.5, reach)

    def _edt(s, m, reach):
        if m.all():
            return np.full(s.n, reach, np.float32)
        im = np.ones(s.v.shape, bool)
        im[s.at] = m
        d = ndimage.distance_transform_edt(im)[s.at].astype(np.float32)
        return np.minimum(np.maximum(d - 0.5, 0) * s.mpp, reach) * m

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

    def even(s, d):
        """Pixels about d metres apart, evenly over the surface whatever its scale in the picture."""
        q = np.floor(s.P / d).astype(np.int64)
        key = (q[:, 0] + 5000) * 100000007 + (q[:, 1] + 5000) * 10007 + q[:, 2]
        return np.unique(key, return_index=True)[1]

    def spread(s, idx, val, d):
        """Values known at some pixels (even(d)) brought to all of them."""
        t = cKDTree(s.P[idx], balanced_tree=False, compact_nodes=False)
        dd, i = t.query(s.P, k=4, distance_upper_bound=d * 4, workers=-1)
        w = np.where(i < len(idx), 1 / (dd.astype(np.float32) ** 2 + (0.35 * d) ** 2), 0)
        v = np.append(np.asarray(val, np.float32), 0)[i]
        return ((v * w).sum(1) / np.maximum(w.sum(1), 1e-9)).astype(np.float32)

    def bulge(s, r=0.025):
        """How exposed a spot is, over r metres: 0 on a flat face, about 1 on a straight edge, 1.6 on a corner, below 0 in a hollow. What a hand, a bag or a broom hits first."""
        key = "bulge%g" % r
        if key not in s.keep:
            d = r / 4.5
            i = s.even(d)
            P, N = s.P[i], s.N[i]
            dd, k = cKDTree(P).query(P, k=80, distance_upper_bound=r, workers=-1)
            ok = k < len(P)
            q = np.where(ok[..., None], P[np.minimum(k, len(P) - 1)] - P[:, None], 0).sum(1) / np.maximum(ok.sum(1), 1)[:, None]
            s.keep[key] = s.spread(i, -(q * N).sum(1) / (0.30 * r), d)
        return s.keep[key]

    def below(s, src, reach=0.5, cell=0.004, out=(0.0, 0.004, 0.010)):
        """Metres down from the next spot straight above where src > 0.5 (`reach` = none). src may stand out over the pixel by the metres in `out`."""
        on = np.asarray(src) > 0.5
        got = np.full(s.n, reach, np.float32)
        if not on.any():
            return got
        code = lambda P: ((np.floor(P[:, 0] / cell) + 20000) * 40000 + np.floor(P[:, 1] / cell) + 20000) * 64.0 + P[:, 2] + 8  # noqa: E731
        have = np.unique(np.round(code(s.P[on].astype(np.float64)), 3))
        have = np.append(have, np.inf)
        flat = s.N * [1, 1, 0]
        for o in out:
            q = code(s.P.astype(np.float64) + flat * o)
            got = np.minimum(got, np.maximum(have[np.searchsorted(have, q)] - q, 0))
        return np.minimum(got, reach).astype(np.float32)

    def ledges(s):
        """1 where water gathers and lets go: undersides, gaps, the lower lips of everything that sticks out."""
        if "ledges" not in s.keep:
            s.keep["ledges"] = np.maximum(np.maximum(step(s.up, -0.25, -0.5), step(s.near, 0.62, 0.45) * step(s.cav, 0.85, 0.6)), step(s.kap, 60, 110) * step(s.up, 0.5, 0.2)).astype(np.float32)
        return s.keep["ledges"]

    def cells(s, size, seed=1, where=None, warp=0.0, field=None):
        """Cells `size` metres wide: distance to the middle (0-1), random number per cell, distance to the next wall (0-1). warp = ragged walls (0.3).
        field = values per pixel: also returns the value at the middle of the cell, so that a whole cell decides as one."""
        on = np.ones(s.n, bool) if where is None else np.asarray(where) > 0
        d, idn, wall = np.ones(s.n, np.float32), np.zeros(s.n, np.float32), np.ones(s.n, np.float32)
        mid = np.zeros(s.n, np.float32)
        P = s.P[on]
        if not len(P):
            return (d, idn, wall) if field is None else (d, idn, wall, mid)
        if warp:
            P = P + size * warp * 2 * (np.stack([noise_at(P, size * 0.45, seed * 7 + i + s.seed, 3, 0.7) for i in range(3)], 1) - 0.5)
        r = np.random.default_rng(seed * 131 + s.seed)
        q = np.unique(np.floor(P[:: max(1, len(P) // 2000000)] / size).astype(np.int64), axis=0)
        q = np.unique((q[:, None] + np.array([(a, b, c) for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1)])).reshape(-1, 3), axis=0)
        pts = (q + r.uniform(0.08, 0.92, q.shape)) * size
        num = r.uniform(0, 1, len(pts)).astype(np.float32)
        dd, ii = cKDTree(pts).query(P, k=2, workers=-1)
        d[on], idn[on], wall[on] = np.minimum(dd[:, 0] / size, 1), num[ii[:, 0]], np.minimum((dd[:, 1] - dd[:, 0]) / size, 1)
        if field is None:
            return d, idn, wall
        use = np.unique(ii[:, 0])
        dn, k = s.tree.query(pts[use], workers=-1)
        val = np.zeros(len(pts), np.float32)
        val[use] = np.where(dn < size * 1.5, np.asarray(field)[np.minimum(k, s.n - 1)], 0)
        mid[on] = val[ii[:, 0]]
        return d, idn, wall, mid

    def cracks(s, size, seed=1, where=None, share=0.5, rough=0.0016):
        """A net of cracks about `size` metres wide: (metres to the next crack, `size` where there is none; its number 0-1). share = of the net that is there: single cracks that
        end at the next one. rough = metres of zigzag."""
        on = np.ones(s.n, bool) if where is None else np.asarray(where) > 0.01
        far, num = np.full(s.n, size, np.float32), np.zeros(s.n, np.float32)
        P = s.P[on].astype(np.float64)
        if not len(P):
            return far, num
        P = P + size * 0.16 * (np.stack([noise_at(P, size * 0.7, seed * 7 + i + s.seed, 1) for i in range(3)], 1) - 0.5)
        P = P + rough * 2 * (np.stack([noise_at(P, rough * 9, seed * 11 + i + s.seed, 2, 0.6) for i in range(3)], 1) - 0.5)
        r = np.random.default_rng(seed * 137 + s.seed)
        q = np.unique(np.floor(P[:: max(1, len(P) // 500000)] / size).astype(np.int64), axis=0)
        q = np.unique((q[:, None] + np.array([(a, b, c) for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1)])).reshape(-1, 3), axis=0)
        pts = (q + r.uniform(0.05, 0.95, q.shape)) * size
        dd, ii = cKDTree(pts).query(P, k=3, workers=-1)
        best, nr = np.full(len(P), size, np.float32), np.zeros(len(P), np.float32)
        for a, b in ((0, 1), (0, 2), (1, 2)):                                                      # the wall between two cells, by its real distance; every wall is there or not as a whole
            lo, hi = np.minimum(ii[:, a], ii[:, b]).astype(np.uint64), np.maximum(ii[:, a], ii[:, b]).astype(np.uint64)
            h = ((lo * np.uint64(2654435761) ^ hi * np.uint64(40503) * np.uint64(65537)) * np.uint64(11400714819323198485) >> np.uint64(40)).astype(np.float32) / 2 ** 24
            w = (dd[:, b] ** 2 - dd[:, a] ** 2) / (2 * np.maximum(np.linalg.norm(pts[ii[:, a]] - pts[ii[:, b]], axis=1), 1e-6))
            ok = (h < share) & (w < best) & ((a, b) != (1, 2))
            best, nr = np.where(ok, w, best).astype(np.float32), np.where(ok, h / max(share, 1e-6), nr).astype(np.float32)
        far[on], num[on] = best, nr
        return far, num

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
        if float(np.max(width)) > 3.0 * float(np.median(s.mpp)):                    # broad: every pixel looks for the line, not the line for its pixels
            t = cKDTree(pts, balanced_tree=False, compact_nodes=False)
            d, i = t.query(s.P, k=3, distance_upper_bound=float(np.max(width)) * 2.0, workers=-1)
            ok = i < len(pts)
            i = np.minimum(i, len(pts) - 1)
            w, a = (np.broadcast_to(x, len(pts)) for x in (width, amount))
            np.maximum(out, (np.where(ok, np.exp(-(np.where(ok, d, 0) / w[i]) ** 2) * a[i], 0)).max(1).astype(np.float32), out=out)
            return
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
        st, fine = 0.0035, max(float(np.median(s.mpp)) * 0.8, 0.0005)
        on = np.ones(n, bool)
        path = []
        for _ in range(int(np.max(L) / st) + 2):
            j = np.nonzero(on)[0]
            if not len(j):
                break
            g = np.zeros((len(j), 3))
            g[:, 2] = -1
            nn = nor[j]
            g -= nn * (g * nn).sum(1)[:, None]
            fall = np.linalg.norm(g, axis=1)
            side = np.cross(nn, g)
            drift[j] = drift[j] * 0.90 + r.normal(0, 0.45, len(j))
            d = g + side * (drift[j] * wander)[:, None]
            d /= np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]
            q = pos[j] + d * st
            dd, k = s.tree.query(q, distance_upper_bound=st * 2 + 0.003, workers=1 if len(j) < 300 else -1)
            good = (k < s.n) & (fall > 0.03) & (way[j] < L[j])
            on[j[~good]] = False
            j, q, k = j[good], q[good], k[good]
            if not len(j):
                break
            nn = s.N[k].astype(np.float64)
            old = pos[j].copy()
            pos[j] = q - nn * ((q - s.P[k]) * nn).sum(1)[:, None]
            nor[j] = nn
            path.append((j, old, pos[j].copy(), way[j].copy()))
            way[j] += st
        if not path:
            return out
        j, a, b, w = (np.concatenate(x) for x in zip(*path))
        m = max(1, int(round(st / (fine if W.max() < 3 * np.median(s.mpp) else max(fine, W.max() * 0.3)))))
        f = np.tile((np.arange(m) + 0.5) / m, len(j))
        j, a, b, w = (np.repeat(x, m, 0) for x in (j, a, b, w))
        t = (w + f * st) / L[j]
        s._lay(a + (b - a) * f[:, None], A[j] * step(t, 1.0, taper) * step(w + f * st, -1e-6, start + 1e-6), W[j] * (1.15 - 0.5 * t), out)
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


MATERIALS = ("enamel", "zinc", "metal", "plastic", "rubber", "concrete", "stone", "wood", "ceramic", "leather", "velvet", "cloth", "paper", "glass", "plain", "scratches", "scuffs")


def paint(B, stack, seed=1):
    """Runs a stack of layers over the bakes and returns the Surf."""
    t0 = time.time()
    s = Surf(B, seed)
    slow = []
    for f in stack:
        t = time.time()
        own = getattr(f, "own", None)
        idx = np.nonzero(s.part(own) > 0.002)[0] if own is not None else None
        if idx is not None and len(idx) < 0.85 * s.n:                              # a material: only its own pixels
            if len(idx):
                sub = s.take(idx)
                f(sub)
                s.back(sub, idx)
        else:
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
        if f.__name__ in MATERIALS:
            go.own = a[0] if a else k["part"]
        return go
    make.__name__, make.__doc__, make.plain = f.__name__, f.__doc__, f
    return make


# ==================================================================================================== base materials (what it is made of)
@layer
def enamel(s, part, colour, gloss=0.62, age=0.4, peel=1.0, seed=1, panels=0.6):
    """Sprayed and baked paint on sheet metal. gloss = smoothness when new, age 0 new - 1 thirty years: bleached, chalky and dull where the open sky gets at it, washed in bands
    where rain runs, still deep and glossy in the lee of roofs and handles. peel = orange peel. Powder coat: gloss 0.45, peel 1.8. panels = how much one sheet (bake group)
    differs from the next. A sheet is never quite flat: the long waves show in the highlights."""
    m = s.part(part)
    c = rgb(*colour)
    big, blot, wash = s.noise(0.45, seed, 2), s.noise(0.085, seed + 6, 4, 0.6), s.noise(0.016, seed + 1, 3, stretch=(1, 1, 16))
    mid = s.noise(0.011, seed + 2, 3)
    wall = step(abs(s.up), 0.75, 0.4)
    sun = np.clip(s.sky * 1.8, 0, 1) * (0.55 + 0.45 * np.clip(s.near, 0, 1))
    lee = step(s.sky, 0.40, 0.16)
    chalk = np.clip(age * sun * (0.30 + 0.55 * blot + 0.45 * (wash - 0.3) * wall + 0.35 * (big - 0.5)), 0, 1)
    col = np.tile(c, (s.n, 1))
    if panels:
        q = np.random.default_rng(seed * 313 + 7)
        for g in sorted(s.groups):
            v, h = q.normal(0, 1, 2).clip(-1.6, 1.6)
            col *= 1 + (panels * s.groups[g])[:, None] * (rgb(0.014, 0.014, 0.014) * v + rgb(0.008, 0, -0.012) * h)
    lum = col.mean(1, keepdims=True)
    col = col + (lum - col) * (0.42 * chalk)[:, None] + (0.105 * chalk * (1.15 - lum[:, 0]))[:, None]
    col = col * (1 + (age * lee * (0.5 + 0.5 * blot))[:, None] * rgb(-0.050, -0.062, -0.115))          # the lee side: not bleached, but yellowed and with old dirt in it
    col = col * (1 + 0.030 * age * (blot - 0.5) + 0.018 * age * (mid - 0.5))[:, None]
    smo = gloss * (1 - 0.58 * chalk - 0.10 * age) + 0.05 * age * (blot - 0.5) + 0.03 * age * (mid - 0.5)
    waves = 0.00042 * (s.noise(0.30, seed + 3, 2) - 0.5) + 0.00005 * (s.noise(0.05, seed + 4, 2) - 0.5)
    fine = 0.0000060 * peel * (s.noise(0.0034, seed + 5, 2) - 0.5) * 2
    s.put(m, col, smo, 0.0)
    s.hgt += m * (waves + fine)


@layer
def zinc(s, part, tone=0.60, spangle=0.010, age=0.5, seed=1, white=0.5):
    """Hot-dip galvanised steel. age 0: bright crystals (spangle) of different gloss; 0.5: grey, the crystals only just there; 1: dull and dark. white = white rust in clouds and
    under runs of water. A thing dipped after welding: spangle 0.018; electro-galvanised screws: spangle 0.002."""
    m = s.part(part)
    px = float(np.median(s.mpp))
    d, idn, wall = s.cells(spangle, seed, m, 0.10)
    n, f, run = s.noise(0.09, seed, 4), s.noise(0.006, seed + 1, 3), s.noise(0.045, seed + 4, 3, stretch=(1, 1, 7))
    a = idn * 61.0
    way = np.stack([np.cos(a), np.sin(a), np.cos(a * 1.7)], 1).astype(np.float32)
    t = max(spangle * 0.20, 4.5 * px)                                                         # each crystal grows ribs in its own direction (none where the picture is too coarse for them)
    fern = np.sin((s.P * way).sum(1) * (2 * math.pi / t) + 2.5 * f) * step(t, spangle * 0.55, spangle * 0.3) * step(d, 0.75, 0.2)
    crisp, bright = 1 - 0.72 * age, 2 * abs(idn * 7 % 1 - 0.5) ** 0.8 - 0.62                  # few crystals flash, few stay black, most lie between
    val = tone * (1.05 - 0.20 * age) * (1 + crisp * (0.34 * bright + 0.045 * fern - 0.10 * step(wall, 0.09, 0.0)) + 0.13 * (n - 0.5) + 0.06 * (f - 0.5) + 0.07 * age * (run - 0.5))
    col = val[:, None] * rgb(0.985, 0.998, 1.010)
    col = mix(col, col * rgb(1.02, 0.985, 0.93), age * step(n, 0.75, 0.2) * 0.7)
    cloud = s.noise(0.060, seed + 5, 6, 0.66)
    bloom = white * age * step(0.70 * cloud + 0.30 * run + 0.15 * (1 - s.near), 0.55, 0.98)
    col = mix(col, rgb(0.72, 0.725, 0.71) * (0.92 + 0.14 * f)[:, None], bloom * 0.60)
    s.put(m, col, 0.56 + 0.34 * crisp * bright + 0.04 * crisp * fern - 0.24 * age - 0.20 * bloom + 0.06 * (f - 0.5), 0.74 - 0.40 * bloom - 0.20 * age)
    s.hgt += m * (0.000025 * crisp * bright + 0.00005 * (s.noise(0.02, seed + 2, 3) - 0.5) + 0.000012 * (f - 0.5) + 0.00003 * bloom * f)


@layer
def metal(s, part, kind="stainless", brush=None, age=0.3, seed=1):
    """stainless, aluminium, chrome, steel (bare, oiled), castiron, brass, zinc_cast. brush = (x, y, z) direction of the grinding marks: long fine lines that change the gloss more
    than the colour, a few deep ones, clouds where hands and cloths went over it."""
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
        px = float(np.median(s.mpp))
        g, w = _grain(s, brush, max(0.0011, 1.6 * px), 0.055, seed + 5), _grain(s, brush, 0.0065, 0.35, seed + 6)
        deep = step(_grain(s, brush, max(0.0016, 1.8 * px), 0.16, seed + 7), 0.955, 0.99)
        col = col * (1 + 0.085 * (g - 0.5) + 0.05 * (w - 0.5) - 0.10 * deep)[:, None]
        smo = smo - 0.05 + 0.20 * (g - 0.5) + 0.10 * (w - 0.5) - 0.14 * deep + 0.05 * (n - 0.5)
        h = h + 0.000009 * (g - 0.5) - 0.00002 * deep
    tarnish = age * step(n, 0.45, 1.0)
    col = mix(col, col * rgb(0.80, 0.77, 0.72), tarnish)
    s.put(m, col, smo - 0.22 * tarnish, me - 0.25 * tarnish)
    s.hgt += m * h
    if kind == "chrome":
        s.fine *= 1 - 0.9 * m


def _grain(s, way, fine, long, seed, P=None):
    """Noise drawn out along a direction: fine metres wide, long metres long."""
    a = np.array(way, float); a /= np.linalg.norm(a)
    P = s.P if P is None else P
    t = (P @ a.astype(np.float32))[:, None]
    q = (P - t * a.astype(np.float32)) + t * a.astype(np.float32) * (fine / long)
    return noise_at(q, fine, seed + s.seed * 101, 3, 0.7)


@layer
def plastic(s, part, colour, gloss=0.45, age=0.4, grain=0.3, seed=1):
    """Moulded plastic; age bleaches and chalks what the sky sees; grain = the texture of the mould. Really old outdoor plastic: add chalk() after it."""
    m = s.part(part)
    n, f = s.noise(0.08, seed, 4), s.noise(0.0018, seed + 1, 2)
    sun = np.clip(s.sky * 1.6, 0, 1) * (0.6 + 0.4 * n)
    c = rgb(*colour) * (1 + 0.04 * (n - 0.5))[:, None]
    lum = c.mean(1, keepdims=True)
    fade = age * sun
    c = c + (lum - c) * (0.45 * fade)[:, None]
    c = mix(c, 0.35 * c + 0.65 * rgb(0.80, 0.79, 0.75), fade * 0.38 * step(s.noise(0.03, seed + 2, 4), 0.2, 0.9))
    s.put(m, c, gloss * (1 - 0.55 * fade) + 0.04 * (n - 0.5), 0.0)
    s.hgt += m * 0.00002 * grain * (f - 0.5)


@layer
def chalk(s, part="*", amount=0.5, colour=(0.80, 0.80, 0.77), seed=1, wiped=()):
    """White bloom of plastic, gelcoat or old paint that has stood in the sun for years: thick on top and on the sunny upper half, washed out in lines by the rain, gone where sleeves
    and hands wipe it off (wiped = [((x, y, z), radius), ...]). Put it after the base material."""
    m = s.part(part)
    n, run, f = s.noise(0.06, seed, 5, 0.62), s.noise(0.010, seed + 1, 3, stretch=(1, 1, 22)), s.noise(0.0022, seed + 2, 3)
    sun = np.clip(s.sky * 1.7, 0, 1) ** 1.5 * (0.45 + 0.55 * step(s.up, -0.1, 0.6))
    d = sun * (0.45 + 0.9 * (n - 0.35)) * (1 - 0.65 * step(run, 0.55, 0.9) * step(abs(s.up), 0.8, 0.5))
    for at_, r in wiped:
        d = d * (1 - step(s.spot(at_, r * 1.5) + 0.35 * (n - 0.5), 0.12, 0.5))
    d = d + 0.35 * s.edge(0.004, 90) * sun * step(n, 0.4, 0.8)
    d = np.clip(d * amount * 1.5, 0, 0.92) * (0.90 + 0.2 * f)
    lum = s.col.mean(1, keepdims=True)
    s.put(m * d, 0.40 * (0.55 * s.col + 0.45 * lum) + 0.60 * rgb(*colour), 0.10, 0.0)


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


def _planks(s, along, width, seed, length=1.8):
    """Boards of a form or a wall: (number of the board 0-1, metres to its long edge, metres to its end)."""
    a = np.array(along, float); a /= np.linalg.norm(a)
    x = np.cross(s.N, a.astype(np.float32))
    k = np.linalg.norm(x, axis=1)
    x = np.where((k > 0.3)[:, None], x / np.maximum(k, 1e-6)[:, None], 0)
    x *= np.sign(x[np.arange(s.n), np.argmax(abs(x), 1)])[:, None]                             # the same way on both sides of the wall
    t, u = (s.P * x).sum(1) / width + 0.37, s.P @ a.astype(np.float32)
    r = np.random.default_rng(seed + 3).uniform(0, 1, 8192)
    i = np.floor(t).astype(np.int64)
    e = u / length + r[i % 4096]
    j = np.floor(e).astype(np.int64)
    return r[(i * 31 + j * 7 + 4096) % 8192].astype(np.float32), (np.minimum(t - i, 1 - (t - i)) * width).astype(np.float32), (np.minimum(e - j, 1 - (e - j)) * length).astype(np.float32)


@layer
def concrete(s, part, tone=(0.60, 0.59, 0.565), kind="cast", age=0.5, worn=0.5, seed=1, board=None):
    """cast (smooth from the form, air holes, sand skin), block (open, coarse), washed (exposed gravel), old (thirty years of rain: the skin is gone in fields, sand and stones show,
    air holes of all sizes, hair cracks with lime), board (cast against rough boards: grain, joints with burrs, every board another tone; board = (direction of the boards, width),
    e.g. ((1, 0, 0), 0.12)). worn = lost skin at the edges, down to sand and stone. Leaves "crack" for streaks(): L.streaks("crack", (0.78, 0.77, 0.73)) = lime running out."""
    m = s.part(part)
    old = kind in ("old", "board")
    big, mid, f, g = s.noise(0.22, seed, 3), s.noise(0.035, seed + 1, 4), s.noise(0.0020, seed + 2, 3), s.noise(0.008, seed + 3, 3)
    col = rgb(*tone) * (1 + 0.10 * (big - 0.5) + 0.08 * (mid - 0.5) + 0.05 * (g - 0.5) + 0.12 * (f - 0.5))[:, None]
    col = mix(col, col * rgb(1.0, 0.975, 0.93), step(big, 0.3, 0.9) * 0.6)
    k = {"cast": 1.0, "block": 3.2, "washed": 2.0, "old": 1.8, "board": 1.2}[kind]
    h = 0.00007 * k * (f - 0.5) + 0.00022 * k * (g - 0.5) + 0.0006 * (big - 0.5)
    smo = 0.16 + 0.10 * (mid - 0.5) - 0.03 * k
    if kind == "board":
        way, width = board or ((1, 0, 0), 0.12)
        num, long_, end = _planks(s, way, width, seed)
        gr, ring = _grain(s, way, 0.0024, 0.10, seed + 21), _grain(s, way, 0.011, 0.45, seed + 22)
        rag = s.noise(0.012, seed + 23, 3)
        joint = np.minimum(long_, end * 0.8)
        burr = step(joint, 0.0034, 0.0010) * step(rag, 0.30, 0.55)
        gap = step(joint, 0.0030, 0.0008) * step(rag, 0.30, 0.12)
        knot = np.zeros(s.n, np.float32)
        kd, ki, _ = s.cells(0.16, seed + 24, m)
        rr = 0.055 + 0.03 * (ki * 13 % 1)
        knot = step(kd, rr, rr * 0.5) * (ki > 0.62)
        fib = step(gr, 0.25, 0.85) * 0.6 + 0.4 * ring
        col = col * (1 + 0.17 * (num - 0.5) + 0.10 * (fib - 0.5) - 0.10 * knot)[:, None]
        col = mix(col, col * 1.10, burr) * (1 - 0.35 * gap)[:, None]
        smo = smo + 0.09 * (num * 7 % 1 - 0.5) + 0.05 * (fib - 0.5)
        h = h + 0.0011 * (num * 3 % 1 - 0.5) + 0.00034 * (fib - 0.5) + 0.0016 * burr - 0.0018 * gap + 0.0004 * knot
    # skin lost: sand, then stones
    e = s.edge(0.022, 60, part if isinstance(part, str) else None)
    e = e * (0.30 + 0.95 * step(s.noise(0.15, seed + 13, 3), 0.30, 0.85))                             # not every stretch of an edge gets knocked
    field = e * 0.75 + 0.55 * (mid - 0.5) + 0.35 * (g - 0.5) + 0.30 * (big - 0.5)
    if kind == "old":
        field = field + 0.30 * age + 0.55 * (s.noise(0.13, seed + 31, 5, 0.62) - 0.5) + 0.15 * np.clip(s.up, 0, 1) + 0.10 * step(s.P[:, 2] - max(s.foot, 0.0), 0.35, 0.0)
    lost = step(field, 0.98 - 0.62 * worn, 1.05 - 0.62 * worn)
    sand = step(field, 0.98 - 0.62 * worn - (0.30 if old else 0.12), 1.0 - 0.62 * worn)            # the skin gets thin before it goes
    if kind == "washed":
        lost = sand = np.ones(s.n, np.float32)
    s.put(m, col, smo, 0.0)
    s.put(m * sand * 0.55, col * rgb(0.93, 0.905, 0.85) * (0.86 + 0.28 * f)[:, None], 0.09, None, -0.0003)
    s.hgt += m * (h + sand * 0.00016 * (f - 0.5))
    # air holes, a few big ones and many small
    holes = np.zeros(s.n, np.float32)
    for sz, few, i in ((0.034, 0.80, 0), (0.011, 0.72, 1)) if old else ((0.011, 0.72, 1),) if kind == "cast" else ((0.006, 0.35, 1),):
        d, idn, _ = s.cells(sz, seed + 5 + 40 * (1 - i), m, 0.10)
        r = (0.05 + 0.30 * np.clip(idn - few, 0, 1)) * (0.75 if i == 0 else 1.0)
        hole = step(d, r, r * 0.55) * (idn > few) * (1 - lost)
        lip = step(d, r * 1.5, r) * step(d, r * 0.8, r) * (idn > few)
        s.put(m * hole, col * (0.50 if old else 0.62), 0.06, None, -0.0011 if i else -0.0022)
        s.shade(1 + m * lip * 0.05)
        holes = np.maximum(holes, hole)
    ds, ids, ws = s.cells(0.0085, seed + 7, m * (lost > 0.01), 0.12)
    stone_ = step(ws, 0.05, 0.16) * (ids > 0.35)
    sc = (0.36 + 0.34 * ids)[:, None] * mix(np.tile(rgb(1.0, 0.97, 0.90), (s.n, 1)), rgb(0.90, 0.96, 1.0), ids * 3 % 1)
    raw = mix(rgb(0.56, 0.53, 0.47) * (0.82 + 0.36 * f)[:, None], sc * (0.92 + 0.16 * f)[:, None], stone_ * 0.85)
    raw = raw * (1 - 0.38 * step(ws, 0.14, 0.02) * (ids > 0.35))[:, None]                          # the shadow round each stone
    s.put(m * lost, raw * (rgb(*tone) / 0.585), 0.08 + 0.14 * stone_, 0.0)
    s.hgt += m * lost * (-0.0016 + 0.0013 * stone_ * np.sqrt(np.clip(1 - ds ** 2 * 2.2, 0, 1)) + 0.0004 * (f - 0.5))
    if old:                                                                                         # hair cracks: a coarse net, only here and there open
        px = float(np.median(s.mpp))
        w, num = s.cracks(0.34, seed + 51, m, 0.22 + 0.40 * age)
        open_ = step(s.noise(0.10, seed + 52, 3), 0.55 - 0.45 * age, 0.95 - 0.35 * age) * (0.35 + 0.65 * num)      # wide in places, closed in others
        wide = 0.00030 + 0.00055 * age * open_
        cr = np.clip((wide - w) / px + 0.5, 0, 1) * np.clip(wide / (0.5 * px), 0, 1) * step(open_, 0.02, 0.20) * m
        s.put(cr * 0.85, s.col * 0.38, 0.05, None, -0.0005)
        lime = np.exp(-(w / 0.0055) ** 2) * step(mid, 0.40, 0.8) * step(open_, 0.25, 0.7)
        s.put(m * lime * 0.38 * (1 - cr), rgb(0.76, 0.755, 0.72), 0.10, None, 0.0001)
        s.keep["crack"] = np.maximum(s.keep.get("crack", 0), cr)
    # damp from the ground with a ragged upper line and a rim of salt, dirt in the corners
    z = s.P[:, 2] - max(s.foot, 0.0) + 0.05 * (s.noise(0.09, seed + 9, 4) - 0.5)
    wet = age * np.clip(step(z, 0.055, 0.015) + 0.5 * (1 - s.near), 0, 1)
    s.put(m * wet * 0.62, s.col * rgb(0.60, 0.585, 0.53), s.smo + 0.03, None)
    s.put(m * age * 0.22 * step(z, 0.045, 0.06) * step(z, 0.085, 0.065) * step(mid, 0.4, 0.8), rgb(0.74, 0.73, 0.70), 0.08, None)


@layer
def stone(s, part, tone=(0.55, 0.54, 0.52), grain=0.0035, polish=0.15, seed=1):
    """Granite: three minerals, split faces rough, sawn faces with polish."""
    m = s.part(part)
    d, idn, wall = s.cells(grain, seed, m, 0.15)
    d2, id2, _ = s.cells(grain * 0.62, seed + 9, m, 0.20)
    n, f = s.noise(0.12, seed, 4), s.noise(0.0015, seed + 1, 3)
    c = mix(rgb(0.555, 0.545, 0.525), rgb(0.70, 0.69, 0.665), step(idn, 0.30, 0.80)) * (1 - 0.10 * step(wall, 0.16, 0.0))[:, None]     # quartz and feldspar ...
    fleck = step(d2, 0.56, 0.40) * (id2 < 0.13 + 0.10 * (n - 0.5))                                    # ... and small dark flecks of mica
    c = mix(c, rgb(0.235, 0.235, 0.24), fleck * 0.85)
    c = c * (rgb(*tone) / 0.60) * (0.90 + 0.12 * n + 0.10 * f)[:, None]
    s.put(m, c, polish + 0.25 * (idn - 0.5) * polish + 0.05 * (f - 0.5) + 0.10 * fleck, 0.0)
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
def ceramic(s, part, colour=(0.86, 0.85, 0.81), gloss=0.86, craze=0.0, seed=1, pool=0.5):
    """Glazed ceramic, porcelain insulators, tiles, cups. pool = the glaze runs: thin and pale on edges, thick and deeper in the hollows and at the lower rim, a few pinholes.
    craze = net of fine cracks with dirt in them."""
    m = s.part(part)
    n, b = s.noise(0.05, seed, 3), s.noise(0.012, seed + 4, 3)
    thick = np.clip(0.5 + 0.55 * (1 - s.cav) - 0.55 * s.edge(0.004, 90) + 0.25 * (n - 0.5), 0, 1)
    c = rgb(*colour) * (1 + pool * (0.10 * (0.5 - thick)) + 0.05 * (n - 0.5) + 0.02 * (b - 0.5))[:, None]
    c = mix(c, c * rgb(0.985, 1.0, 1.01), pool * thick)
    s.put(m, c, gloss - 0.05 * pool * step(thick, 0.35, 0.05) + 0.02 * (b - 0.5), 0.0)
    s.hgt += m * (0.00006 * (s.noise(0.02, seed + 1, 2) - 0.5) + 0.00003 * pool * (thick - 0.5))
    s.fine *= 1 - 0.85 * m
    if pool:
        d, idn, _ = s.cells(0.022, seed + 5, m)
        s.put(m * step(d, 0.045, 0.02) * (idn > 1 - 0.10 * pool), c * 0.45, 0.4, None, -0.0002)
    if craze:
        px = float(np.median(s.mpp))
        w1, i1 = s.cracks(0.015, seed, m, 0.95, 0.0004)
        w2, _ = s.cracks(0.006, seed + 8, m, 0.55, 0.0003)
        k = min(1.0, 0.00040 / max(1.2 * px, 0.00022))                                            # a tenth of a millimetre and its dirt: paler where a pixel is wider than that
        w = max(1.2 * px, 0.00022)
        net = np.maximum(step(w1, w, 0.0) * (0.5 + 0.5 * i1), 0.6 * step(w2, w, 0.0)) * k * step(n, 0.10, 0.6)
        s.put(m * net * craze * 0.8, c * rgb(0.60, 0.53, 0.42), None, None, -0.00002)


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
    s.fine *= 1 - m


@layer
def plain(s, part, colour, smooth=0.3, metallic=0.0, height=0.0):
    """Nothing but a colour (the dark inside of a slot)."""
    s.put(s.part(part), np.tile(rgb(*colour), (s.n, 1)), smooth, metallic, height)


# ==================================================================================================== what happened to it
RUST = (rgb(0.60, 0.315, 0.125), rgb(0.40, 0.205, 0.10), rgb(0.205, 0.125, 0.088), rgb(0.66, 0.44, 0.23))     # fresh at the rim, old, black core, loose ochre powder


def _rust_colour(s, seed, stage):
    a, b, f = s.noise(0.018, seed, 4), s.noise(0.005, seed + 1, 3), s.noise(0.0016, seed + 2, 2)
    c = mix(np.tile(RUST[1], (s.n, 1)), RUST[0], np.clip(step(a, 0.45, 0.95) * (1.15 - 0.6 * stage), 0, 1))
    c = mix(c, RUST[2], step(b, 0.62 - 0.30 * stage, 0.95))
    return c * (0.84 + 0.32 * f)[:, None], a, b, f


def _crust(s, m, deep, seed, stage, lift=0.0):
    """Lays rust where m (0-1). deep = metres inwards from its rim: orange and thin there, brown, then a dark scaly core that stands up; powder in places; the shadow of the
    paint's broken edge (`lift` metres high) falls on its rim."""
    on = np.nonzero(m > 0.004)[0]
    if not len(on):
        return
    t = s.take(on) if len(on) < 0.6 * s.n else s
    dm = deep[on] if t is not s else deep
    px = float(np.median(s.mpp))
    a, b, f = t.noise(0.012, seed, 4, 0.6), t.noise(0.0042, seed + 1, 3, 0.65), t.noise(max(0.0016, 1.5 * px), seed + 2, 2)
    big = t.noise(0.05, seed + 3, 3)
    ripe = step(dm + 0.0042 * (a - 0.5) + 0.0016 * (b - 0.5), 0.0002, 0.0078 - 0.0046 * stage)
    c = mix(np.tile(RUST[0], (t.n, 1)), RUST[1], step(ripe + 0.35 * (b - 0.5), 0.10, 0.55))
    core = step(ripe + 0.55 * (b - 0.5) + 0.25 * (big - 0.5), 0.62, 1.02) * (0.35 + 0.65 * stage)
    c = mix(c, RUST[2], core)
    dust_ = step(0.6 * a + 0.4 * f + 0.25 * (big - 0.5), 0.66, 0.84) * (0.75 - 0.35 * stage)
    c = mix(c, RUST[3], dust_ * 0.55)
    c = c * (0.80 + 0.40 * f)[:, None] * (0.94 + 0.12 * a)[:, None]
    flake = np.zeros(t.n, np.float32)
    if stage > 0.25 and core.max() > 0.2:                                                          # scales: plates of a few millimetres, dark cracks between them
        _, idn, w = t.cells(max(0.0065, 6 * px), seed + 4, core > 0.05, 0.28)
        flake = core * (0.5 + 0.8 * (idn - 0.5)) * step(w, 0.03, 0.14)
        c = c * (1 + core * (0.34 * (idn - 0.5) - 0.42 * step(w, 0.13, 0.02)))[:, None]
    sh = np.exp(-(dm / max(0.0011, 1.15 * px)) ** 2) * np.clip(lift / 0.00016, 0, 1)
    c = c * (1 - 0.50 * sh)[:, None]
    q = m[on] if t is not s else m
    t.put(q, c, 0.07 + 0.07 * (1 - b) + 0.09 * core * (1 - dust_), 0.0)
    t.hgt += q * (0.00010 * (b - 0.5) + 0.00005 * (f - 0.5) + stage * (0.00016 * ripe + 0.00034 * flake + 0.00020 * core * (a - 0.3)))
    if t is not s:
        s.back(t, on)


@layer
def chips(s, part, amount=0.5, reach=0.006, under="rust", primer=(0.45, 0.27, 0.21), bolts=0.5, scatter=0.3, size=0.009, depth=0.00011, seed=1, where=None, colour=None):
    """Paint broken off: slivers along those stretches of an edge that get knocked, more at the corners that stick out, crescents round bolts, a few single knocks elsewhere
    (scatter). Whole stretches stay sound. The broken edge stands up a little, a rim of primer shows, below it `under`: rust, steel, zinc, wood, plastic (or `colour`).
    where = part, or function (s -> 0-1) that gets more. The bare spots are what rust(...) and streaks("bare") start from."""
    m = s.part(part)
    px = float(np.median(s.mpp))
    far = reach * 3.5
    to = (1 - s.edge(far, 110, part if isinstance(part, str) and part in s.w else None)) * far          # metres to the next edge
    zone, spots, rag, fine = s.noise(0.17, seed, 2), s.noise(0.045, seed + 1, 3), s.noise(size * 0.9, seed + 2, 3, 0.7), s.noise(max(size * 0.28, 2.2 * px), seed + 3, 2)
    gate = step(zone, 1.02 - 0.72 * amount, 1.30 - 0.72 * amount)
    corner = np.clip(s.bulge(0.022) - 0.75, 0, 1) ** 1.5
    w = reach * amount * (2.6 * gate * step(spots, 0.38, 0.95) + 5.0 * corner * (0.35 + spots) + 0.9 * step(spots, 0.86, 1.0))
    if where is not None:
        w = w + reach * amount * 3.2 * np.clip(s.part(where), 0, 1) ** 1.5 * step(spots, 0.30, 0.85)
    ragged = 0.30 + 1.35 * rag
    live = step(w, 0.0002, 0.0014)                                                            # 0 on the sound stretches: there neither crumbs nor a rim of primer
    field = np.where(to < far * 0.97, w * ragged - to + 0.0011 * (fine - 0.75) * live - 0.0012 * (1 - live), -1.0)
    if "bolt" in s.tags and bolts:
        b = s.dist(s.tags["bolt"], 0.012)
        x = np.where(b < 0.0118, 0.0085 * bolts * amount * 2 * step(s.noise(0.028, seed + 4, 2), 0.55, 1.0) * ragged - b, -1.0)
        live = np.where(x > field, step(x, -0.004, 0.0), live)
        field = np.maximum(field, x)
    if scatter > 0:                                                                          # single knocks on the open face, each its own size: mostly pinheads, now and then a big one
        i = s.even(0.01)
        i = i[(m[i] > 0.5) & (zone[i] > 0.35)]
        q = np.random.default_rng(seed * 17 + s.seed)
        i = i[q.random(len(i)) < 0.0021 * scatter * (0.4 + 2 * zone[i])]
        if len(i):
            r = size * 0.42 * np.exp(q.normal(-0.9, 0.75, len(i)))
            d, j = cKDTree(s.P[i]).query(s.P, distance_upper_bound=float(r.max()) * 1.8, workers=-1)
            ok = j < len(i)
            x = np.where(ok, r[np.minimum(j, len(i) - 1)] * (0.40 + 1.15 * rag) - np.where(ok, d, 0), -1.0)
            live = np.where(x > field, 1.0, live)
            field = np.maximum(field, x)
    field = field.astype(np.float32)
    bare = np.clip(field / px + 0.5, 0, 1) * m
    rim = ((0.0004 + 0.0022 * step(s.noise(size * 1.6, seed + 6, 3), 0.40, 1.0)) * live).astype(np.float32)
    prim = np.maximum(np.clip((field + rim) / px + 0.5, 0, 1) * m, bare)
    lip = m * (1 - prim) * live * np.exp(-(np.clip(-(field + rim), 0, 1) / max(0.0012, 1.4 * px)) ** 2) * (field > -0.02)
    f = s.noise(0.002, seed + 5, 3)
    s.put(lip * 0.30, np.clip(s.col * 1.06 + 0.02, 0, 1), None, None, 0.00007 + 0.4 * depth)              # the broken edge catches the light
    s.put(prim, rgb(*primer) * (0.90 + 0.20 * f)[:, None], 0.22, 0.0, -depth * 0.45)
    if under == "rust" and colour is None:
        s.hgt -= bare * depth * 0.55
        _crust(s, bare, s.inside(bare, 0.02), seed + 7, 0.45, depth)
    else:
        tone = colour or {"steel": (0.46, 0.455, 0.44), "zinc": (0.58, 0.59, 0.59), "wood": (0.55, 0.42, 0.29), "plastic": (0.30, 0.30, 0.30)}[under]
        hard = under in ("steel", "zinc")
        s.put(bare, rgb(*tone) * (0.88 + 0.24 * f)[:, None], 0.42 if hard else 0.15, 0.6 if hard else 0.0, -depth * 0.55)
        s.shade(1 - 0.30 * bare * np.exp(-(s.inside(bare, 0.004) / (1.1 * px)) ** 2))
    s.keep["bare"] = np.maximum(s.keep.get("bare", 0), bare)
    return bare


@layer
def rust(s, part, amount=0.4, stage=0.5, edge=0.4, seams=0.6, bolts=0.5, foot=0.3, seed=1, size=0.022, run=0.5):
    """Rust that comes through: eats outwards from chips, sits in seams, round bolts and at the foot, in some places and not in others. Each spot has a dark scaly core, an orange rim,
    paint that lifts round it with a shadow under its edge, blisters beside it, a yellow stain in the paint and a brown wash below it (run). stage 0 = thin orange film,
    0.5 = blistered paint and brown crust, 1 = black scale."""
    m = s.part(part)
    px = float(np.median(s.mpp))
    zone, a, b = s.noise(0.24, seed, 2), s.noise(size, seed + 1, 5, 0.66), s.noise(size * 0.2, seed + 2, 3)
    x = 0.30 * edge * s.edge(0.010, 100) * np.clip(0.4 + s.bulge(0.022) - 0.6, 0, 1.3)
    x = np.maximum(x, 0.50 * seams * step(s.near, 0.60, 0.35) * step(s.cav, 0.9, 0.55))
    if "bolt" in s.tags and bolts:
        x = np.maximum(x, 0.50 * bolts * (1 - s.dist(s.tags["bolt"], 0.014) / 0.014))
    x = np.maximum(x, foot * 0.55 * step(s.P[:, 2] - s.foot, 0.20, 0.0))
    x = x * (0.15 + 1.35 * step(zone, 0.42, 0.95))
    if "bare" in s.keep:
        big = s.soft(s.keep["bare"] * m, 0.004)                                               # a large chip rusts on, a pinhead stays one
        x = np.maximum(x, np.clip(0.40 + 0.55 * big, 0, 0.72) * (1 - s.dist(s.keep["bare"] * m, 0.009) / 0.009) * (0.35 + 0.85 * zone))
    x = x + 0.52 * (a - 0.5) + 0.14 * (b - 0.5)
    t = 0.86 - 0.55 * amount
    core = step(x, t, t + 0.03) * m
    lift = 0.00006 + 0.00022 * stage
    out = s.outside(core, 0.03)
    near_ = out < 0.0299
    # paint round it: stained, blistered, lifted
    tight, wide = np.exp(-out / (0.0016 + 0.0050 * a)) * near_, np.exp(-out / 0.011) * step(a, 0.25, 0.9) * near_
    s.shade(1 + (m * (1 - core) * np.clip(tight, 0, 1) * 0.85)[:, None] * rgb(-0.07, -0.25, -0.47))
    s.shade(1 + (m * (1 - core) * wide * 0.55)[:, None] * rgb(-0.02, -0.09, -0.20))
    if run:
        z = s.below(core, 0.45, max(0.004, 2 * px)) + 0.02 * (b - 0.5)
        line = s.noise(0.006, seed + 17, 3, stretch=(1, 1, 30))
        wash = np.exp(-np.maximum(z, 0) / (0.012 + 0.16 * line ** 2 * (0.4 + zone))) * step(line, 0.15, 0.8) * step(abs(s.up), 0.8, 0.5) * (z < 0.44)
        s.shade(1 + (s.part("*") * (1 - core) * wash * run * 0.9)[:, None] * rgb(-0.14, -0.36, -0.58))
        s.smo -= 0.10 * wash * run * (1 - core)
    d, idn, _ = s.cells(max(0.0055, 5 * px), seed + 15, m * (1 - core) * (out < 0.010) > 0.05)
    s.hgt += (1 - core) * m * stage * 0.00030 * (idn > 0.62) * step(out, 0.010, 0.002) * np.sqrt(np.clip(1 - (d / 0.40) ** 2, 0, 1))
    lip = m * (1 - core) * np.exp(-(out / max(0.0013, 1.4 * px)) ** 2) * step(s.noise(0.007, seed + 18, 2), 0.2, 0.7)
    s.hgt += lip * lift
    s.shade(1 + 0.07 * lip)
    _crust(s, core, s.inside(core, 0.03), seed + 11, stage, lift)
    s.keep["rust"] = np.maximum(s.keep.get("rust", 0), core)


@layer
def streaks(s, src="rust", colour=(0.42, 0.22, 0.10), n=500, length=0.22, width=0.0026, strength=0.6, on="*", seed=1, smo=None):
    """Runs below a source: 'rust' or 'bare' (what those layers left), 'crack' (lime), a part, or a function. They follow gravity over the real shape. Thin ends are only a stain in
    the paint, thick beginnings lie on it."""
    a = s.keep[src] if isinstance(src, str) and src in s.keep else s.part(src)
    if a.max() <= 0:
        return
    side = np.clip(1.15 - abs(s.up) * 1.2, 0, 1)
    go = a * (0.15 + side) * (0.25 + s.soft(a, 0.006))                                                    # large spots bleed more than pinheads
    wide = s.runs(go, n // 3, length * 0.7, width * 3.2, 0.10, seed + 1)
    thin = s.runs(go, n, length, width, 0.16, seed)
    r = np.clip(0.45 * wide + 0.80 * thin, 0, 1) * (0.55 + 0.75 * (s.noise(0.02, seed + 2, 4, stretch=(1, 1, 3)) - 0.2))
    r = np.clip(r, 0, 1) * strength * s.part(on)
    c = rgb(*colour)
    light = c.mean() > 0.55
    if not light:
        s.shade(1 + np.clip(r * 1.3, 0, 1)[:, None] * (np.sqrt(c / c.max()) - 1) * 0.9)
    s.put(r * step(r, 0.10, 0.65) * (1.0 if light else 0.75), s.col * 0.25 + c * 0.75, smo, None)


@layer
def rain(s, part="*", strength=0.5, length=0.28, colour=(0.215, 0.20, 0.165), clean=0.5, n=260, seed=1, src=None):
    """Dirt drawn down by rain under everything that sticks out, under gaps and lower edges: in groups, with clean stretches between them, many thin lines of different length, broad
    pale veils, a few long runs that follow the shape. clean = lighter lines where the water washes."""
    m = s.part(part) * step(abs(s.up), 0.75, 0.45)
    led = s.ledges() if src is None else s.part(src)
    z = s.below(led, 1.2)
    fine, line, wide = (s.noise(w, seed + i, 2, stretch=(1, 1, k)) for i, (w, k) in enumerate(((0.0022, 60), (0.0075, 60), (0.045, 14))))
    group = step(s.noise(0.16, seed + 7, 3, stretch=(1, 1, 5)), 0.32, 0.88)                       # water has its ways: some stretches get all of it
    L_ = length * (0.10 + 1.7 * line ** 2.4) * (0.25 + 1.3 * wide) * (0.35 + 1.1 * group)
    d = np.exp(-z / np.maximum(L_, 0.004)) * (0.25 + 0.75 * step(fine, 0.25, 0.9)) * (0.12 + 1.05 * step(line, 0.42, 0.97))
    d = d * step(wide, 0.10, 0.75) * (0.20 + 0.95 * group) * (z < 1.19)
    veil = np.exp(-z / (length * 1.3)) * step(wide, 0.45, 1.0) * 0.40 * (0.3 + group) * (z < 1.19)
    k = m * np.clip(d + veil, 0, 1) * strength
    s.shade(1 + (k * 0.55)[:, None] * rgb(-0.26, -0.30, -0.40))                                     # thin dirt is a glaze ...
    s.put(k * step(d + veil, 0.15, 0.9) * 0.70, s.col * 0.40 + rgb(*colour) * 0.60, s.smo * 0.72, None, dirt=np.maximum(s.dirt, 0.6 * d))      # ... thick dirt a crust
    w = np.exp(-z / (length * 2.0)) * step(line, 0.55, 0.15) * step(fine, 0.7, 0.2) * step(wide, 0.35, 0.8) * (0.3 + 0.7 * group) * (z < 1.19)
    s.put(m * w * clean * strength * 0.7, np.clip(s.col * 1.07 + 0.015, 0, 1), s.smo + 0.03, None)
    if n:
        go = led * step(s.noise(0.05, seed + 3, 3), 0.65, 0.95) * np.clip(s.sky * 2.2, 0.1, 1) * (0.1 + group)
        a = s.runs(go, n, length * 1.6, 0.0022, 0.08, seed)
        s.put(m * a * strength * (0.25 + 0.6 * fine), s.col * 0.45 + rgb(*colour) * 0.55, s.smo * 0.75, None, dirt=np.maximum(s.dirt, 0.6 * a))


@layer
def algae(s, part="*", amount=0.5, length=0.6, colour=(0.135, 0.14, 0.12), src=None, seed=1, width=0.05):
    """The black and grey-green tongues below copings, sills and wall tops of concrete, plaster and stone: broad, ragged, darkest right under the edge, of very different length.
    src = where they start (default: upper edges and undersides)."""
    m = s.part(part) * step(abs(s.up), 0.85, 0.5)
    led = np.maximum(s.ledges(), step(s.kap, 40, 80) * step(s.up, 0.15, 0.45)) if src is None else s.part(src)
    z = s.below(led, 2.5, max(0.006, 2 * float(np.median(s.mpp))))
    big, col_, rag, f = s.noise(width * 6, seed, 2, stretch=(1, 1, 4)), s.noise(width, seed + 1, 3, stretch=(1, 1, 18)), s.noise(0.016, seed + 2, 4, 0.62, stretch=(1, 1, 2.5)), s.noise(0.0028, seed + 3, 3)
    L_ = length * (0.05 + 1.9 * col_ ** 2.6) * (0.25 + 1.3 * step(big, 0.25, 0.9)) * (0.6 + amount)
    d = step(z / np.maximum(L_, 0.01) + 0.9 * (rag - 0.5), 1.15, 0.05) * (z < 2.49)
    d = d * (0.45 + 0.35 * np.exp(-z / 0.10) + 0.45 * (rag - 0.3)) * np.clip(0.35 + 1.1 * amount, 0, 1.2)
    d = np.clip(d * (0.75 + 0.5 * f), 0, 0.93)
    s.shade(1 + (m * d * 0.5)[:, None] * rgb(-0.30, -0.26, -0.36))
    s.put(m * d * 0.80, rgb(*colour) * (0.80 + 0.45 * f)[:, None] + 0.12 * s.col, 0.10, 0.0, 0.00006, np.maximum(s.dirt, 0.5 * d))


@layer
def tide(s, part="*", amount=0.4, size=0.09, colour=(0.30, 0.27, 0.21), seed=1, level=True):
    """Dried water: pools on level faces (level=True) or damp stains on walls and ceilings, each with a darker rim where the dirt was left, older rims inside."""
    m = s.part(part) * (step(s.up, 0.75, 0.95) if level else 1.0)
    n, f = s.noise(size, seed, 4, 0.48), s.noise(0.0024, seed + 1, 3)
    out = np.zeros(s.n, np.float32)
    top = 0.97 - 0.45 * amount
    for i, (t, w, k) in enumerate(((top, 0.012, 1.0), (top + 0.07, 0.009, 0.65), (top + 0.13, 0.008, 0.45))):
        out = np.maximum(out, k * np.exp(-((n - t) / w) ** 2 * np.where(n > t, 0.25, 1.0)) * (n > t - 3 * w))
    out = out * (0.15 + 0.95 * step(s.noise(size * 0.6, seed + 2, 3), 0.25, 0.80))                  # the rim is not the same all round
    film = step(n, top, top + 0.10) * 0.20
    s.put(m * np.clip(out * 0.62 + film, 0, 1) * (0.7 + 0.6 * f), s.col * rgb(*colour) / max(colour) * 0.72, s.smo * 0.85, None, dirt=np.maximum(s.dirt, 0.4 * out))


@layer
def grime(s, amount=0.5, colour=(0.20, 0.185, 0.15), part="*", seed=1):
    """Old dirt that nobody wipes away: in gaps, round everything screwed on, in the louvres. Sits tight, spreads out unevenly."""
    m = s.part(part)
    n, f = s.noise(0.018, seed, 4), s.noise(0.0025, seed + 1, 3)
    x = 1.15 * (1 - s.near) + 0.55 * (1 - s.cav) + 0.55 * (n - 0.5) + 0.15 * (f - 0.5)
    d = step(x, 0.78 - 0.45 * amount, 1.35 - 0.45 * amount)
    s.put(m * d * (0.35 + 0.5 * amount), rgb(*colour) * (0.85 + 0.3 * f)[:, None], 0.12, 0.0, 0.00003, np.maximum(s.dirt, d))


@layer
def dust(s, amount=0.5, colour=(0.44, 0.41, 0.34), part="*", seed=1):
    """What settles: level faces, ledges, corners of the upper side; next to nothing on walls. Rain has pushed it into drifts and left clean lanes."""
    m = s.part(part)
    n, f, b = s.noise(0.045, seed, 4), s.noise(0.0025, seed + 1, 3), s.noise(0.25, seed + 2, 2)
    lev = step(s.up, 0.35, 0.92)
    corner = np.clip(1.15 - s.near * 1.05, 0, 1)
    d = lev * (0.12 + 0.75 * step(0.75 * n + 0.25 * b, 0.25, 0.85) + 0.75 * corner + 0.20 * (b - 0.5)) + 0.10 * corner * (s.up > -0.2)
    d = np.clip(d * amount * (0.80 + 0.4 * f), 0, 1)
    s.put(m * d * 0.92, rgb(*colour) * (0.84 + 0.30 * f)[:, None], 0.07, 0.0, 0.00004, np.maximum(s.dirt, d))
    s.hgt += m * lev * d * 0.000025 * (f - 0.5)


@layer
def road(s, part="*", wheels=(), amount=0.5, height=0.75, r=0.32, colour=(0.335, 0.315, 0.275), forward=(0, -1, 0), seed=1, wiped=()):
    """What a vehicle picks up on the road: a grey-brown film, thick at the sills and thin at the belt line, fans of spray behind each wheel, a dusty tail (air whirls behind a car), dried
    drops, clean runs under ledges, clean places where hands and sleeves go (wiped = [((x, y, z), radius), ...]). wheels = middles of the wheels, r = their radius,
    height = up to where the film reaches above the ground, forward = direction of travel."""
    m = s.part(part)
    fw = np.array(forward, np.float32)
    n, big, f, line = s.noise(0.07, seed, 5, 0.6), s.noise(0.45, seed + 1, 2), s.noise(0.0026, seed + 2, 3), s.noise(0.010, seed + 3, 2, stretch=(1, 1, 25))
    z = np.maximum(s.P[:, 2], 0)
    film = np.clip(1 - z / height, 0, 1) ** 1.7 * (0.55 + 0.8 * (n - 0.25)) * (0.8 + 0.4 * big)
    for c in wheels:
        q = s.P - np.array(c, np.float32)
        back, up = -(q @ fw), q[:, 2]
        side = np.sqrt(np.maximum((q ** 2).sum(1) - back ** 2 - up ** 2, 0))
        fan = np.exp(-np.maximum(back - r, 0) / 0.40) * step(back, r * 0.55, r * 1.05) * step(up - 0.30 * np.maximum(back, 0), r * 0.95, -r * 0.4)
        ring = step(np.hypot(back, up), r * 1.55, r * 1.05) * 0.45
        film = np.maximum(film, np.maximum(fan * (0.45 + 1.0 * n), ring * (0.4 + n)) * step(side, 0.45, 0.25))
    tail = step(-(s.N @ fw), 0.45, 0.9)
    film = np.maximum(film, tail * step(z, height * 1.9, height * 0.5) * (0.30 + 0.75 * n) * (0.65 + 0.5 * big))
    film = film * (0.75 + 0.5 * (1 - s.near)) + 0.35 * step(s.near, 0.75, 0.4) * step(z, height * 1.6, height * 0.6)
    drops = np.zeros(s.n, np.float32)
    for i, sz in enumerate((0.011, 0.0055)):
        d, idn, _ = s.cells(max(sz, 4 * float(np.median(s.mpp))), seed + 5 + i, m * film > 0.03)
        rr = 0.34 * (0.3 + 0.7 * (idn * 37 % 1))
        drops = np.maximum(drops, step(d, rr, rr * 0.7) * (idn < 0.75 * np.clip(film, 0, 0.8)) * (0.35 + 0.65 * step(d, rr * 0.2, rr)))
    washed = np.exp(-s.below(s.ledges(), 0.6) / 0.22) * step(line, 0.72, 0.92)
    film = film * (1 - 0.6 * washed)
    for at_, rad in wiped:
        film = film * (1 - 0.85 * step(s.spot(at_, rad * 1.5) + 0.3 * (n - 0.5), 0.12, 0.5))
    k = np.clip((film + 0.45 * drops) * amount * 1.35, 0, 0.94) * np.clip(1.3 - s.up, 0.35, 1)
    s.put(m * k, rgb(*colour) * (0.86 + 0.26 * f)[:, None], s.smo * (1 - k) + 0.08 * k, 0.0, 0.00002, np.maximum(s.dirt, k))


@layer
def splash(s, height=0.35, amount=0.6, colour=(0.36, 0.32, 0.26), part="*", seed=1):
    """Mud and drops thrown up from the ground: a dense foot, single dried drops above it."""
    foot = max(s.foot, 0.0)
    idx = np.nonzero(s.P[:, 2] - foot < height * 0.98)[0]
    if len(idx) < 0.85 * s.n:
        if len(idx):
            t = s.take(idx)
            t.foot = s.foot
            splash.plain(t, height, amount, colour, part, seed)
            s.back(t, idx)
        return
    m = s.part(part)
    fall = np.clip(1 - (s.P[:, 2] - foot) / height, 0, 1)
    side = np.clip(1.25 - abs(s.up), 0.15, 1) * np.clip(s.sky * 2.2 + 0.15, 0, 1)
    n, f, w = s.noise(0.05, seed, 4), s.noise(0.003, seed + 1, 3), s.noise(0.22, seed + 2, 2)
    film = np.clip(fall ** 3.0 * (0.25 + 0.9 * n) * (0.6 + 0.8 * w) - 0.03, 0, 1)
    drops = np.zeros(s.n, np.float32)
    for i, sz in enumerate((0.013, 0.0065, 0.0036)):
        d, idn, _ = s.cells(sz, seed + 5 + i, m > 0)
        r = 0.36 * (0.25 + 0.75 * (idn * 37 % 1)) * (0.35 + 0.65 * fall)
        few = 0.55 * fall ** 1.7 * (0.35 + 1.3 * w)
        drops = np.maximum(drops, step(d, r, r * 0.75) * (idn < few) * (0.25 + 0.75 * step(d, r * 0.2, r)))
    d = np.clip((film + 0.55 * drops) * amount * side, 0, 1)
    s.put(m * d * 0.9, rgb(*colour) * (0.86 + 0.26 * f)[:, None], 0.08, 0.0, 0.00005, np.maximum(s.dirt, d))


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
def moss(s, amount=0.4, part="*", height=0.3, colour=(0.24, 0.29, 0.13), seed=1, side=(0, 1, 0), top=0.0):
    """Moss and algae where it stays damp: near the ground (up to `height`), in joints and corners, on the side away from the sun (`side`), on level faces (`top` 0-1): first a green
    film, then cushions with a bright rim of young shoots."""
    m = s.part(part)
    n, f, c = s.noise(0.03, seed, 5), s.noise(0.0022, seed + 1, 2), s.noise(0.011, seed + 2, 3)
    away = np.array(side, np.float32) / max(float(np.linalg.norm(side)), 1e-6)
    damp = np.clip(1.15 - 1.2 * s.near, 0, 1) * 0.7 + 0.45 * step(s.P[:, 2] - s.foot, height, 0) + 0.18 * np.clip(s.N @ away, 0, 1) + 0.45 * top * step(s.up, 0.5, 0.95)
    x = damp + 0.8 * (n - 0.5) + 0.25 * (c - 0.5)
    t = 1.0 - 0.6 * amount
    d = step(x, t, t + 0.06)
    film = step(x, t - 0.32, t + 0.05)
    fat = step(x, t, t + 0.35)
    s.shade(1 + (m * film * 0.55)[:, None] * rgb(-0.33, -0.20, -0.46))
    g = mix(np.tile(rgb(*colour) * rgb(1.30, 1.28, 1.05), (s.n, 1)), rgb(*colour) * 0.72, step(fat + 0.3 * (c - 0.5), 0.1, 0.8))
    g = mix(g, rgb(0.36, 0.31, 0.16), step(s.noise(0.05, seed + 3, 3), 0.72, 0.95) * 0.5)                       # dry patches
    s.put(m * d, g * (0.55 + 0.90 * f)[:, None], 0.05, 0.0, 0.0004, np.maximum(s.dirt, 0.3))
    s.hgt += m * d * (0.0016 * fat * (0.4 + 0.6 * c) + 0.0006 * (f - 0.5))
    s.fine *= 1 - 0.8 * m * d


@layer
def lichen(s, part="*", amount=0.4, size=0.028, seed=1, colours=((0.60, 0.62, 0.54), (0.47, 0.49, 0.41), (0.68, 0.50, 0.20), (0.76, 0.76, 0.72)), up=0.5):
    """Lichen on old stone, concrete, roof tiles, bark: flat rosettes with a lobed pale rim and a crusty, sometimes dead middle, in colonies, on what sees the sky (up = how much more on
    top than on walls). `size` = the largest."""
    m = s.part(part) * np.clip(s.sky * 2.2, 0, 1) * (1 - up + up * step(s.up, 0.0, 0.7))
    colony, lobes, f = s.noise(size * 6, seed, 3), s.noise(size * 0.16, seed + 1, 3, 0.7), s.noise(0.0018, seed + 2, 2)
    px = float(np.median(s.mpp))
    for i, k in enumerate((1.0, 0.55, 0.32)):
        sz = size * 1.5 * k
        if sz < 7 * px:
            break
        d, idn, _, q = s.cells(sz, seed + 10 + i, m > 0.02, 0.0, m * step(colony, 0.95 - 0.75 * amount, 1.2 - 0.75 * amount))
        kind = (idn * 53 % 1)
        r = 0.44 * (0.45 + 0.55 * (idn * 17 % 1)) * (0.74 + 0.52 * lobes)
        on = (idn < 0.55 * np.clip(q, 0, 1)).astype(np.float32)
        body = np.clip((r - d) * sz / px + 0.5, 0, 1) * on
        rel_ = np.clip(d / np.maximum(r, 1e-3), 0, 1)
        rim, hollow = step(rel_, 0.70, 0.92), step(rel_ + 0.5 * (lobes - 0.5), 0.55, 0.20) * ((idn * 91 % 1) > 0.45)
        c = np.array(colours, np.float32)[np.minimum((kind ** 1.4 * len(colours)).astype(int), len(colours) - 1)]
        c = c * (0.76 + 0.20 * rim + 0.30 * (f - 0.3))[:, None]
        body = body * (1 - 0.75 * hollow)
        s.put(body * 0.92, c, 0.07, 0.0, 0.00016)
        s.hgt += body * (0.00022 * rim + 0.00022 * (f - 0.5))


@layer
def touch(s, places, part="*", amount=0.6, seed=1, edges=0.0, bare=None):
    """Polished by hands, sleeves and cloths over years: places = [((x, y, z), radius), ...]; edges 0-1 also takes the edges near them. The grain is worn flat and shines, metal gets
    brighter, wood and paint deeper in tone; bare = colour under a coat that is rubbed through in the middle."""
    n, f = s.noise(0.02, seed, 4), s.noise(0.004, seed + 1, 3)
    w = np.zeros(s.n, np.float32)
    for at_, r in places:
        w = np.maximum(w, s.spot(at_, r * 1.7))
    if not w.any():
        return
    prom = np.clip(0.55 + 0.55 * s.bulge(max(0.012, 4 * float(np.median(s.mpp)))), 0.15, 1.2) + edges * s.edge(0.006, 90)
    w = np.clip(step(w * prom + 0.28 * (n - 0.5), 0.10, 0.70), 0, 1) * s.part(part) * amount
    s.hgt = mix(s.hgt, s.soft(s.hgt, 0.004), np.clip(w * 1.2, 0, 1))
    metal_ = np.clip(s.met * 1.3, 0, 1)
    s.col = np.clip(s.col * (1 + w * (0.16 * metal_ - 0.13 * (1 - metal_)))[:, None], 0, 1)
    s.smo += w * (np.maximum(s.smo, 0.62 + 0.10 * metal_) - s.smo) * (0.85 + 0.3 * (f - 0.5))
    s.dirt *= 1 - 0.8 * w
    s.fine *= 1 - 0.6 * w
    if bare is not None:
        s.put(step(w + 0.20 * (n - 0.5) + 0.12 * (f - 0.5), 0.72 * amount + 0.12, 0.80 * amount + 0.18), np.tile(rgb(*bare), (s.n, 1)), 0.55, None, -0.00006)


@layer
def film(s, part, mark=1.0, smooth=None):
    """Retro-reflecting film of a traffic sign (entry(retro=...)) - lies flat, without the detail map."""
    m = s.part(part)
    s.mark = np.maximum(s.mark, m * mark)
    s.fine *= 1 - m
    if smooth is not None:
        s.smo += (smooth - s.smo) * m


@layer
def lit(s, part, mark=1.0):
    """This print glows in its own colours (entry(glow=(r, g, b)) times the colour picture): lit panels, displays, buttons. No emission picture is written for it."""
    m = s.part(part)
    s.mark = np.maximum(s.mark, m * mark)
    s.fine *= 1 - m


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
    s.hgt = mix(s.hgt, s.soft(s.hgt, 0.004), k * 0.85)                                                  # a film bridges the orange peel under it ...
    s.fine *= 1 - k                                                                                     # ... and has none of its own: no detail map here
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
    s.fine *= 1 - 0.9 * m * s.part(on)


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
