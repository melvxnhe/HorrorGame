"""earth_litter.py - where the leaves lie (family EARTH). Every leaf falls from a tree of the layout, the wind of the summer carries it over the plan of the town (earth_town.py) until
something holds it: a wall, a kerb, a corner, grass; cars clear the carriageway, feet and brooms the way people walk. Thick in corners and on the lee side, nothing on the trodden
line, and always the leaves of the tree that stands above. No bpy.

  rest = settle(t)     dict of arrays: x, y, z (m), kind (number in KINDS), order (0 = lies on the ground, 1, 2 .. on others), heavy (leaves per m2 around it)
  field(t, rest)       leaves per m2 on the cells of the plan / 2 (0.125 m)
"""
import hashlib
import math
import os
import sys

import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import earth_town as T  # noqa: E402

KINDS = ("zel", "cher", "cam", "oak", "shii", "crape", "bamboo", "petal", "needle", "straw", "twig")
K = {n: i for i, n in enumerate(KINDS)}
# leaves per m2 of crown that lie around in August, by plant of the layout: (mix, leaves per m2, height they fall from)
TREES = {
    "Tree_StreetTree": ({"zel": 1.0}, 17), "Tree_StreetTree_B": ({"cam": 0.4, "crape": 0.6}, 12), "Tree_StreetTree_C": ({"crape": 0.35, "petal": 0.65}, 34),
    "Tree_StreetTree_D": ({"zel": 1.0}, 4), "Tree_StreetTree_E": ({"cher": 1.0}, 18), "street_tree": ({"zel": 1.0}, 15), "cherry": ({"cher": 1.0}, 20),
    "crape_myrtle": ({"crape": 0.3, "petal": 0.7}, 38), "ginkgo": ({"zel": 1.0}, 3), "weeping_willow": ({"bamboo": 1.0}, 14), "garden_tree": ({"oak": 0.7, "cam": 0.3}, 14),
    "bamboo": ({"bamboo": 0.95, "twig": 0.05}, 46), "pine_niwaki": ({"needle": 1.0}, 40), "juniper_column": ({"needle": 1.0}, 8), "hedge": ({"crape": 1.0}, 9), "shrub": ({"cam": 0.5, "crape": 0.5}, 7),
    "garden_mix": ({"crape": 0.6, "oak": 0.4}, 5), "vine_wall": ({"cam": 1.0}, 4), "tall_weeds": ({"straw": 1.0}, 14), "weeds": ({"straw": 1.0}, 7), "crop_row": ({"straw": 1.0}, 9),
}
BROAD = ({"cam": 1.0}, {"oak": 1.0}, {"shii": 0.85, "oak": 0.15})                     # the evergreen trees of the mound, by number of the tree
# where water and wind leave things on the station plaza (graphics round 3 and 4, FR-455, FR-561): foot, heading of the line, length, leaves per metre
PLACES = ((338.5, 3.13, 55, 3.4, 40), (341.9, 5.51, 55, 0.9, 30), (350.2, 11.33, 55, 2.6, 40), (353.9, 13.92, 55, 0.9, 26), (357.5, 16.44, 55, 3.4, 42), (362.6, 20.02, 55, 1.7, 34),
          (325.9, 7.10, 145, 2.5, 34), (328.0, 4.10, 145, 0.9, 26), (337.2, -1.70, 100, 2.5, 34), (359.95, 12.35, 55, 1.7, 34), (352.75, 18.25, 55, 1.7, 44), (354.0, 16.75, 55, 1.6, 36),
          (368.2, 18.4, 145, 1.9, 44), (341.15, 6.75, 52, 2.4, 30), (362.1, 16.3, 10, 1.6, 40), (363.4, 15.6, 100, 1.2, 30))
REACH = 9.0                                    # m from a road, a pavement or the walk routes: further away nobody stands
STEP = 0.022                                   # m a leaf can be blown up


def _sources(t, rng):
    lay = t.lay
    try:
        import variants
        table = variants.table()
    except Exception:                          # noqa: BLE001 - no file yet: the kind alone decides
        table = {}
    xs, ys, ks = [], [], []

    def drop(x, y, r, mix, per):
        n = rng.poisson(per * math.pi * r * r)
        if not n:
            return
        a, q = rng.uniform(0, 2 * np.pi, n), r * np.sqrt(rng.uniform(0, 1.25, n))
        xs.append(x + np.cos(a) * q)
        ys.append(y + np.sin(a) * q)
        names = list(mix)
        p = np.array([mix[k] for k in names], float)
        ks.append(np.array([K[k] for k in names])[rng.choice(len(names), n, p=p / p.sum())])
    for i, v in enumerate(lay["vegetation"]):
        x, y = v["pos"][:2]
        r = float(v.get("radius") or 0.5)
        if v["kind"] == "broadleaf":
            drop(x, y, max(r, 2.5) + 0.8, BROAD[i % 3], 20)
            continue
        piece = (table.get(v["id"]) or [None])[0] if isinstance(table.get(v["id"]), (list, tuple)) else None
        e = TREES.get(piece) or TREES.get(v["kind"])
        if e:
            grow = {"street_tree": 0.8, "cherry": 0.8, "tall_weeds": 0.3, "weeds": 0.25, "crop_row": 0.4, "hedge": 0.4}.get(v["kind"], 0.4)
            drop(x, y, max(r, 0.35) + grow, *e)
    m = np.array(lay["mound"]["outline"], float)                                         # the wood sheds over its foot on every side
    edge = np.concatenate([np.linspace(a, b, max(2, int(np.hypot(*(b - a)) / 1.5)))[:-1] for a, b in zip(m, np.roll(m, -1, 0))])
    for k, (x, y) in enumerate(edge):
        drop(x, y, 2.6, {"cam": 0.36, "oak": 0.30, "shii": 0.26, "twig": 0.08} if fb(x, y, 16, 5) > 0.42 else {"bamboo": 0.7, "cam": 0.2, "twig": 0.1}, 3.2)
    b = np.array(lay["boundaries"][0]["polyline"], float)[:, :2]
    lo, hi = b.min(0), b.max(0)
    n = int((hi - lo).prod() * 0.16)                                                       # what the town sheds everywhere
    xs.append(rng.uniform(lo[0], hi[0], n))
    ys.append(rng.uniform(lo[1], hi[1], n))
    ks.append(np.array([K[q] for q in ("zel", "cam", "oak", "cher", "straw", "twig", "bamboo")])[rng.choice(7, n, p=(0.2, 0.2, 0.2, 0.1, 0.16, 0.08, 0.06))])
    return np.concatenate(xs), np.concatenate(ys), np.concatenate(ks)


def fb(x, y, scale, seed, octaves=3):
    """value noise by place, 0..1 (about 0.2 to 0.8)"""
    x, y = np.asarray(x, float) / scale, np.asarray(y, float) / scale
    out, amp, tot = 0.0, 1.0, 0.0
    for o in range(octaves):
        i, j = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
        u, v = x - i, y - j
        u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)

        def h(a, b):
            q = np.sin((a * 127.1 + b * 311.7 + (seed + o * 17) * 74.7) % 6283.185) * 43758.5453
            return q - np.floor(q)
        out = out + amp * ((h(i, j) * (1 - u) + h(i + 1, j) * u) * (1 - v) + (h(i, j + 1) * (1 - u) + h(i + 1, j + 1) * u) * v)
        tot, amp, x, y = tot + amp, amp * 0.5, x * 2.03 + 11.3, y * 2.03 + 5.7
    return out / tot


def lay_mound(t):
    return [p[:2] for p in t.lay["mound"]["outline"]]


def settle(t, seed=7, cache=True):
    key = hashlib.md5(open(__file__, "rb").read() + t.h[::16, ::16].tobytes() + t.shut[::8, ::8].tobytes()).hexdigest()[:12]
    path = os.path.join(T.CACHE, "litter_%s.npz" % key)
    if cache and os.path.exists(path):
        with np.load(path) as z:
            return {k: z[k] for k in z.files}
    rng = np.random.default_rng(seed)
    k2 = slice(None, None, 2)
    h = np.nan_to_num(t.h[k2, k2], nan=-0.08)
    kind = t.kind[k2, k2]
    shut = ndi.binary_dilation(t.shut, iterations=1)[k2, k2] | t.house[k2, k2]
    res = T.RES * 2
    nz, nx = h.shape
    walk = T.far(T.half(t.route), 2)
    hard = (kind == T.ROAD) | (kind == T.PAVE) | (kind == T.LID)
    reach = (np.minimum(ndi.distance_transform_edt(~hard) * res, walk) < REACH) & t.core[k2, k2]
    road = (kind == T.ROAD) | (kind == T.LID)
    lane = ndi.distance_transform_edt(road).astype(np.float32) * res                      # metres from the edge of the carriageway
    gz, gx = np.gradient(ndi.gaussian_filter(lane, 3))
    x, y, k = _sources(t, rng)

    def cell(px, py):
        return np.clip(((py - T.Z0) / res).astype(int), 0, nz - 1), np.clip(((px - T.X0) / res).astype(int), 0, nx - 1)
    a = cell(x, y)
    ok = reach[a] | (np.minimum(ndi.distance_transform_edt(~reach)[a] * res, 99) < 6)
    ok &= ~(shut[a] & (rng.random(len(x)) < 0.7))                                          # on the roof
    x, y, k = x[ok], y[ok], k[ok]
    n = len(x)
    still = np.zeros(n, bool)
    hold = np.select([kind == T.SOFT, kind == T.PLATE, kind == T.PAVE, kind == T.STONE], [0.16, 0.10, 0.035, 0.03], 0.012).astype(np.float32)      # chance to stay, per hop
    hold[(t.use[k2, k2] == 2) | (t.use[k2, k2] == 4)] = 0.30                                # lawn, weeds
    light = np.isin(k, [K["straw"], K["needle"], K["twig"], K["petal"]])
    gusts = np.array([(350, 0.42, 22), (20, 0.14, 25), (200, 0.24, 20), (90, 0.10, 40), (270, 0.10, 40)])          # heading the wind blows to, share, spread: SSE by day, NNE at night
    for step in range(110):
        go = np.flatnonzero(~still)
        if not len(go):
            break
        g = rng.choice(len(gusts), p=gusts[:, 1])                                          # one gust moves the whole town
        f = np.radians(gusts[g, 0] + rng.normal(0, gusts[g, 2], len(go)))
        d = rng.gamma(2.0, 0.16, len(go)) * np.where(light[go], 0.7, 1.0)
        dx, dy = np.sin(f) * d, np.cos(f) * d
        j, i = cell(x[go], y[go])
        ln = lane[j, i]
        car = (ln > 0.45) & (rng.random(len(go)) < 0.6)                                    # a car goes by: off the lane, to the nearer side
        dx = np.where(car, -gx[j, i] * 14 * d, dx)
        dy = np.where(car, -gz[j, i] * 14 * d, dy)
        h0 = h[j, i]

        def free(px, py):
            c = cell(px, py)
            return ~shut[c] & (h[c] < h0 + STEP)
        # half the way first, so that nothing jumps over a wall
        w = [free(x[go] + dx * q, y[go] + dy * q) for q in (0.35, 0.7, 1.0)]
        full = w[0] & w[1] & w[2]
        near = np.where(w[0] & w[1], 0.7, np.where(w[0], 0.35, 0.0))
        nx_, ny_ = x[go] + dx * np.where(full, 1, near), y[go] + dy * np.where(full, 1, near)
        slide = ~full & (near == 0)
        sx, sy = free(x[go] + dx * 0.6, y[go]), free(x[go], y[go] + dy * 0.6)
        nx_ = np.where(slide & sx, x[go] + dx * 0.6, nx_)
        ny_ = np.where(slide & ~sx & sy, y[go] + dy * 0.6, ny_)
        x[go], y[go] = nx_, ny_
        j, i = cell(nx_, ny_)
        stay = hold[j, i] + np.where(~full, 0.10, 0.0) + np.where(slide & ~sx & ~sy, 0.55, 0.0)
        stay *= np.where(walk[j, i] < 0.55, 0.05, 1.0) * np.where(lane[j, i] > 0.4, 0.03, 1.0)
        still[go] = rng.random(len(go)) < stay
    # what the broom takes: the line where people walk, and the middle of the lanes but for a stray one
    j, i = cell(x, y)
    gone = ((walk[j, i] < 0.6) & (rng.random(n) < 0.93)) | ((lane[j, i] > 0.5) & (rng.random(n) < 0.90)) | (t.paint[k2, k2][j, i] & (rng.random(n) < 0.5)) | ~reach[j, i] | shut[j, i]
    # a sweeper goes along the pavements: open paving keeps a tenth, the corners nearly all
    wall = ndi.distance_transform_edt(~shut).astype(np.float32) * res
    up = ndi.grey_dilation(h, size=(5, 5)) - h > 0.05
    foot = np.minimum(wall, ndi.distance_transform_edt(~up).astype(np.float32) * res)
    gone |= hard[j, i] & (foot[j, i] > 0.45) & (rng.random(n) < 0.72)
    gone |= T.polygon([lay_mound(t)])[k2, k2][j, i] > 0                                      # the floor of the wood is the mound builder's
    gone |= (k == K["straw"]) & (rng.random(n) < 0.5)
    x, y, k = x[~gone], y[~gone], k[~gone]
    # the plaza: placed by hand
    px, py, pk = [], [], []
    for cx, cy, line, run, per in PLACES:
        c = int(run * per)
        f = math.radians(line)
        s, q = rng.uniform(-0.5, 0.5, c) * run * (1 + 0.25 * rng.standard_normal(c)), rng.normal(0, 0.13, c)
        px.append(cx + math.sin(f) * s + math.cos(f) * q)
        py.append(cy + math.cos(f) * s - math.sin(f) * q)
        pk.append(np.where(rng.random(c) < 0.95, K["zel"], K["twig"]))
    x, y, k = np.concatenate([x] + px), np.concatenate([y] + py), np.concatenate([k] + pk)
    # exact place inside the cell, away from the wall; order in the pile
    x, y = x + rng.uniform(-0.05, 0.05, len(x)), y + rng.uniform(-0.05, 0.05, len(x))
    j, i = T.at(x, y)
    ok = ~t.shut[j, i] & np.isfinite(t.h[j, i])
    x, y, k, j, i = x[ok], y[ok], k[ok], j[ok], i[ok]
    big = ndi.maximum_filter(np.nan_to_num(t.h, nan=-9), size=3)
    small = ndi.minimum_filter(np.nan_to_num(t.h, nan=9), size=3)
    z = np.where(big[j, i] - small[j, i] < 0.03, big[j, i], t.h[j, i])
    q = np.floor(y / 0.07).astype(np.int64) * 1000003 + np.floor(x / 0.07).astype(np.int64)
    perm = rng.permutation(len(x))
    q = q[perm]
    s = np.argsort(q, kind="stable")
    first = np.r_[True, q[s][1:] != q[s][:-1]]
    start = np.maximum.accumulate(np.where(first, np.arange(len(s)), 0))
    order = np.empty(len(s), int)
    order[perm[s]] = np.arange(len(s)) - start
    out = {"x": x.astype(np.float32), "y": y.astype(np.float32), "z": z.astype(np.float32), "kind": k.astype(np.uint8), "order": order.astype(np.uint8)}
    f = field(t, out)
    out["heavy"] = f[T.at(x, y)[0] // 2, T.at(x, y)[1] // 2].astype(np.float32)
    if cache:
        os.makedirs(T.CACHE, exist_ok=True)
        for old in os.listdir(T.CACHE):
            if old.startswith("litter_"):
                os.remove(os.path.join(T.CACHE, old))
        np.savez_compressed(path, **out)
    return out


SIZE = np.array([1.0, 2.0, 1.7, 1.6, 1.2, 0.7, 0.8, 0.12, 0.15, 0.25, 0.6])                  # how much ground a piece covers, against a zelkova leaf


def field(t, rest, soft=1.1):
    """zelkova leaves per m2, on cells of 0.125 m"""
    j, i = T.at(rest["x"], rest["y"])
    f = np.zeros((T.NZ // 2, T.NX // 2), np.float32)
    np.add.at(f, (j // 2, i // 2), SIZE[rest["kind"]])
    return ndi.gaussian_filter(f, soft) / (T.RES * 2) ** 2


def report(t, rest):
    """how uneven it lies: share of the leaves in the fullest fifth of the ground within reach"""
    k2 = slice(None, None, 2)
    f = np.zeros((T.NZ // 16, T.NX // 16), np.float32)
    j, i = T.at(rest["x"], rest["y"])
    np.add.at(f, (j // 16, i // 16), 1)
    hard = np.isin(t.kind, (T.ROAD, T.PAVE, T.LID))
    near = (T.far(T.half(hard), 2) < REACH) & t.core[k2, k2] & ~t.house[k2, k2]
    ok = near[:T.NZ // 2, :T.NX // 2].reshape(T.NZ // 16, 8, T.NX // 16, 8).mean((1, 3)) > 0.5
    v = np.sort(f[ok])[::-1]
    n = max(1, int(len(v) * 0.2))
    return {"pieces": int(len(rest["x"])), "ground m2": int(ok.sum()), "share in the fullest fifth": round(float(v[:n].sum() / max(v.sum(), 1)), 3), "most per m2": int(v[0]), "median": float(np.median(v)),
            "by kind": {n: int((rest["kind"] == k).sum()) for k, n in enumerate(KINDS)}}


if __name__ == "__main__":
    import time
    from PIL import Image
    t = T.town()
    t0 = time.time()
    r = settle(t, cache="--again" not in sys.argv)
    print("%.0f s" % (time.time() - t0), report(t, r))
    f = field(t, r)
    g = np.clip(f / 120, 0, 1) ** 0.6
    base = np.array([(20, 20, 20), (70, 55, 35), (60, 60, 62), (95, 95, 95), (60, 80, 95), (50, 40, 30), (120, 120, 90)], np.float32)[t.kind[::2, ::2]]
    base[t.house[::2, ::2]] = (35, 30, 45)
    base[t.shut[::2, ::2]] = (150, 60, 50)
    p = base * (1 - g[..., None]) + np.array((255, 200, 60)) * g[..., None]
    Image.fromarray(p.astype(np.uint8)[::-1]).save("/home/user/pw/work/earth/litter.png")
