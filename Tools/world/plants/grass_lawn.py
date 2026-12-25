"""grass_lawn.py - what grows ON the lots (family G): Nature_WeedsLawn.fbx, cells of 8 m with _near / _mid / _away. Called by pl_grass.chunks().

  turf   the gardens people can see from the streets (not behind a wall, at most 14 m away): 高麗芝, three weeks after the last mowing. Tufts of blades criss-cross at every angle, a third of them straw; patches,
         seams of the sods (36 x 30 cm), long blades round every stepping stone and along the border where the mower does not reach, runners over the stones and the border, a few weeds.
  mat    the empty lots and the plot beside the lane: strimmed weeds of 4 to 15 cm between the tall clumps: lying mehishiba, ohishiba wheels, straw, seedlings; bare places stay bare.

Ground below: IW_Nature_Grass (tile Lawn of tex_earth.py, mean 86 88 50) has the mean colour of these blades, so the lawn does not change its tone where the blades end.
Stepping stones and the path worn into a lot are asked from the code of the ground (blender/nature_ground.py, pl_earth.py), so the plants keep off them.
"""
import math
import os
import random

import numpy as np

import grass_model as M
import pl_common as PC

CELL, ORIGIN = 8.0, (-200.0, -200.0)
Z = 0.02                                                                      # nature_ground.Z_GROUND
SEEN, NEAR = 14.0, 6.5                                                        # metres from a street: lawns farther away stay ground; nearer than NEAR they get single blades
PI = math.pi


# ---------------------------------------------------------------- which lots

def _inside(x, y, o):
    """Points in a polygon, arrays."""
    r = np.zeros(len(x), bool)
    for i in range(len(o)):
        (ax, ay), (bx, by) = o[i][:2], o[i - 1][:2]
        if ay == by:
            continue
        r ^= ((ay > y) != (by > y)) & (x < (bx - ax) * (y - ay) / (by - ay) + ax)
    return r


def _edge(x, y, o):
    """Distance to the outline."""
    out = np.full(len(x), 1e9)
    for i in range(len(o)):
        a, b = np.array(o[i - 1][:2], float), np.array(o[i][:2], float)
        d = b - a
        t = np.clip(((x - a[0]) * d[0] + (y - a[1]) * d[1]) / max(d @ d, 1e-9), 0, 1)
        out = np.minimum(out, np.hypot(x - a[0] - t * d[0], y - a[1] - t * d[1]))
    return out


def seen(lay):
    """[(lot, use, metres to the nearest place on a road from which its ground can be seen)], walls of 1.3 m and houses hide it."""
    segs = []
    for b in lay["buildings"]:
        w, d = b["size"][:2]
        f = math.radians(b["facing"])
        al, fr, c = np.array([math.cos(f), -math.sin(f)]), np.array([math.sin(f), math.cos(f)]), np.array(b["center"][:2])
        q = [c + al * sx * w / 2 + fr * sy * d / 2 for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        segs += [(q[i], q[(i + 1) % 4]) for i in range(4)]
    for w in lay["walls"]:
        if w["height"] >= 1.3 and "chain" not in w["kind"]:
            p = [np.array(q[:2], float) for q in w["polyline"]]
            segs += list(zip(p[:-1], p[1:]))
    A, B = np.array([s[0] for s in segs]), np.array([s[1] for s in segs])
    road = []
    for r in lay["roads"]:
        p = [np.array(q[:2], float) for q in r["polyline"]]
        for a, b in zip(p[:-1], p[1:]):
            n = np.hypot(*(b - a))
            d = (b - a) / n
            for s in np.arange(0, n, 1.5):
                for o in (-0.4, 0.4):
                    road.append(a + d * s + np.array([-d[1], d[0]]) * o * r["width"])
    road = np.array(road)

    def blocked(p, q):
        d, e, r = q - p, B - A, A - p
        den = d[0] * e[:, 1] - d[1] * e[:, 0]
        den = np.where(abs(den) < 1e-9, 1e-9, den)
        t, u = (r[:, 0] * e[:, 1] - r[:, 1] * e[:, 0]) / den, (r[:, 0] * d[1] - r[:, 1] * d[0]) / den
        return bool(((t > 0) & (t < 1) & (u > 0) & (u < 1)).any())
    out = []
    for l in lay["lots"]:
        mat = l["use"] == "empty_lot" or l["id"] == "lot_hiraya_reserved"
        if l["use"] != "garden" and not mat:
            continue
        o = l["outline"]
        gx, gy = np.meshgrid(np.arange(min(p[0] for p in o) + 0.4, max(p[0] for p in o), 1.0), np.arange(min(p[1] for p in o) + 0.4, max(p[1] for p in o), 1.0))
        k = _inside(gx.ravel(), gy.ravel(), o)
        best = 99.0
        for q in np.stack([gx.ravel()[k], gy.ravel()[k]], 1):
            d = np.hypot(*(road - q).T)
            for j in np.argsort(d)[:60]:
                if d[j] >= min(best, SEEN + 2):
                    break
                if not blocked(road[j], q):
                    best = float(d[j])
                    break
        if best <= SEEN:
            out.append((l, "mat" if mat else "turf", best, road))
    return out


def stones_of(lot):
    """(outline of the lawn, [(x, y, radius)] of the stepping stones), from the code that lays them (blender/nature_ground.py, pl_earth.py)."""
    import nature_ground as NG
    import nature_lib as NL
    poly = [tuple(p[:2]) for p in lot["outline"]]
    if NG._poly_area(poly) <= 12.0:
        return poly, []
    keep = len(NG.STONES)
    c = NG.stepping_stones(NL.MB(), random.Random("nature:garden:" + lot["id"]), poly)
    rad = [q[1] for q in NG.STONES[keep:]]
    del NG.STONES[keep:]
    return poly, [(p[0], p[1], r) for p, r in zip(c, rad if len(rad) == len(c) else [0.25] * len(c))]


_plan = None


def path_of(lot, lay):
    """The line people have worn into an empty lot (a, b), the same as in the ground of pl_earth.py, or None."""
    global _plan
    import pl_earth as E
    if _plan is None:
        _plan = E.Plan(E.T.town(lay))
    poly = [tuple(p[:2]) for p in lot["outline"]]
    x0, y0, x1, y1 = min(p[0] for p in poly), min(p[1] for p in poly), max(p[0] for p in poly), max(p[1] for p in poly)
    weeds = [(v["pos"][0], v["pos"][1], float(v.get("radius") or 0.4)) for v in lay["vegetation"] if v["kind"] in ("weeds", "tall_weeds", "grass_patch", "shrub", "sunflower")]
    weeds = [w for w in weeds if x0 - 1 < w[0] < x1 + 1 and y0 - 1 < w[1] < y1 + 1]
    return E._paths(poly, _plan, weeds, random.Random("earth:" + lot["id"]))


# ---------------------------------------------------------------- fields

def noise(x, y, size, seed):
    """Smooth value noise 0..1 on a grid of `size` metres."""
    r = np.random.default_rng(seed)
    T = r.random((64, 64))
    u, v = x / size, y / size
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    f, g = u - i, v - j
    f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g)
    a = lambda p, q: T[p % 64, q % 64]
    return (a(i, j) * (1 - f) + a(i + 1, j) * f) * (1 - g) + (a(i, j + 1) * (1 - f) + a(i + 1, j + 1) * f) * g


# ---------------------------------------------------------------- cards of blades

def tufts(rects, x, y, az, lean, w, h, strip, u0, r0, dry, num, z=Z, sink=0.006, bend=0.0):
    """n cards: root line of width w in the direction az + 90 degrees, height h, leaning by `lean` towards az. strip = number of the lawn strip, u0 = where its picture begins (0..1)."""
    n = len(x)
    R = np.array(rects)[strip]
    share = np.minimum(w / 0.36 / (h / 0.0475), 1.0)                          # the part of the strip that keeps blades as wide as they are
    a = R[:, 0] + (R[:, 2] - R[:, 0]) * (u0 * (1 - share))
    b = a + (R[:, 2] - R[:, 0]) * share
    d = np.stack([np.cos(az), np.sin(az), np.zeros(n)], 1)
    s = np.stack([np.sin(az), -np.cos(az), np.zeros(n)], 1)                   # to the right of somebody who looks along az: the card shows its front to the sky
    up = d * np.sin(lean)[:, None] + np.array([0, 0, 1.0]) * np.cos(lean)[:, None]
    p = np.stack([x, y, np.full(n, z - sink)], 1)
    V = np.stack([p - s * w[:, None] / 2, p + s * w[:, None] / 2, p + s * w[:, None] / 2 + up * (h + sink)[:, None], p - s * w[:, None] / 2 + up * (h + sink)[:, None]], 1)
    UV = np.stack([np.stack([a, R[:, 1]], 1), np.stack([b, R[:, 1]], 1), np.stack([b, R[:, 3]], 1), np.stack([a, R[:, 3]], 1)], 1)
    N = M._unit(np.array([0, 0, 0.80]) + d * 0.18 + s * (0.16 * np.sin(num * 2.4))[:, None])
    N = np.repeat(N[:, None], 4, 1)
    C = np.ones((n, 4, 4))
    C[:, 2:, 1] = 0.90                                                        # a lawn moves a little at its tips only
    C[..., 2] = dry[:, None]
    C[..., 3] = ((num % 256) / 255.0)[:, None]
    F = np.arange(n)[:, None, None] * 4 + np.array([[0, 1, 2], [0, 2, 3]])[None]
    return {"V": V.reshape(-1, 3), "UV": UV.reshape(-1, 2), "N": N.reshape(-1, 3), "C": C.reshape(-1, 4), "F": F.reshape(-1, 3)}


def grid(o, step, rng):
    x0, x1, y0, y1 = min(p[0] for p in o), max(p[0] for p in o), min(p[1] for p in o), max(p[1] for p in o)
    gx, gy = np.meshgrid(np.arange(x0, x1, step), np.arange(y0, y1, step))
    x, y = gx.ravel() + rng.uniform(0, step, gx.size), gy.ravel() + rng.uniform(0, step, gx.size)
    k = _inside(x, y, o)
    return x[k], y[k]


class Lawn:
    """The fields of one lawn: the same for every level."""

    def __init__(self, lot):
        self.id = lot["id"]
        self.o, self.stones = stones_of(lot)
        p = np.array(self.o)
        e = p - np.roll(p, 1, 0)
        d = e[np.argmax(np.hypot(*e.T))]
        self.t = math.atan2(d[1], d[0])
        self.seed = int.from_bytes(self.id.encode()[-6:], "big") % (1 << 31)

    def at(self, x, y):
        """free (metres to the next stone or border, negative = on a stone), green share, height."""
        edge = _edge(x, y, self.o)
        stone = np.full(len(x), 9.0)
        for a, b, r in self.stones:
            stone = np.minimum(stone, np.hypot(x - a, y - b) - r)
        c, s = math.cos(self.t), math.sin(self.t)
        u, v = x * c + y * s, -x * s + y * c
        row = np.floor(v / 0.30)
        su, sv = np.abs((u / 0.36 + 0.5 * (row % 2)) % 1.0 - 0.5) * 0.36, np.abs((v / 0.30) % 1.0 - 0.5) * 0.30       # distance from the middle of the sod
        seam = np.maximum(su / 0.18, sv / 0.15)
        slow, fine = noise(x, y, 0.75, self.seed), noise(x, y, 0.16, self.seed + 1)
        path = np.exp(-(np.maximum(stone, 0) / 0.30) ** 2) if self.stones else 0.0                                      # trodden beside the stones
        green = np.clip(0.30 + 0.75 * slow + 0.35 * (fine - 0.5) - 0.22 * np.clip(seam - 0.86, 0, 1) / 0.14 - 0.20 * path, 0.05, 1.0)
        high = 0.030 + 0.020 * noise(x, y, 0.9, self.seed + 2) + 0.012 * fine
        rim = np.exp(-(np.maximum(np.minimum(edge, stone), 0) / 0.045) ** 2)
        high = high * (1 + 0.75 * rim)
        bare = np.clip((0.20 - slow) / 0.20, 0, 1) * 0.8 + 0.25 * np.clip(seam - 0.90, 0, 1) / 0.1
        return np.minimum(edge, stone), green, high, rim, np.clip(bare, 0, 0.85)


def turf(L, lod, rects, close):
    """The cards of a lawn at a level."""
    rng = np.random.default_rng(L.seed + 7)
    step, wide, tall = ((0.050, 0.15, 1.0), (0.105, 0.33, 1.15), (0.27, 0.36, 1.2))[lod]
    x, y = grid(L.o, step, rng)
    free, green, high, rim, bare = L.at(x, y)
    k = (free > 0.004) & (rng.random(len(x)) > bare)
    x, y, free, green, high, rim = (q[k] for q in (x, y, free, green, high, rim))
    n = len(x)
    if not n:
        return None
    az = rng.uniform(0, 2 * PI, n)
    lean = np.where(rng.random(n) < 0.35, rng.uniform(0.85, 1.30, n), rng.uniform(0.15, 0.80, n)) * (1 - 0.35 * rim)
    if lod == 2:
        lean = rng.uniform(0.5, 0.9, n)
    g = green + rng.normal(0, 0.16, n)
    strip = np.where(g > 0.62, 0, np.where(g > 0.36, 1, 2))
    h = high * rng.uniform(0.75, 1.25, n) * tall
    w = np.minimum(wide * rng.uniform(0.7, 1.35, n), np.maximum(0.05, free * 1.5 + 0.04))
    dry = np.clip(0.80 + 0.25 * green + rng.normal(0, 0.07, n), 0.55, 1.0)
    return tufts(rects, x, y, az, lean, w, h, strip, rng.random(n), 1.0, dry, rng.integers(0, 256, n))


def single(L, rects_all):
    """Near only: long blades the mower missed, runners over the gravel and the stones, small weeds."""
    r = random.Random("lawn:" + L.id)
    P = M.Plant(r)
    o = np.array(L.o)
    rng = np.random.default_rng(L.seed + 9)
    x, y = grid(L.o, 0.115, rng)
    free, green, high, rim, bare = L.at(x, y)
    for i in np.nonzero(free > 0.003)[0]:
        if r.random() < bare[i] * 0.8:
            continue
        P.nstem += 1
        for _ in range(1 + (r.random() < 0.3 + rim[i])):
            fresh = r.random() < 0.35 + 0.65 * green[i]
            e = r.uniform(0.35, 1.45)
            P.leaf((x[i] + r.uniform(-0.01, 0.01), y[i] + r.uniform(-0.01, 0.01), Z - 0.004), r.uniform(0, 2 * PI), e, e - r.uniform(0.2, 1.3), high[i] * r.uniform(1.1, 1.75), r.uniform(0.0024, 0.0032),
                   "thin" if fresh else "straw", 2, r.uniform(-0.6, 0.6), 0, "thin", stem=P.nstem, flex=0.25, dry=r.uniform(0.75, 1.0))
    n = len(o)
    c = o.mean(0)
    for i in range(n):                                                        # runners
        a, b = o[i], o[(i + 1) % n]
        ln = np.hypot(*(b - a))
        out = np.array([(b - a)[1], -(b - a)[0]]) / ln
        out = out if out @ (a - c) > 0 else -out
        for _ in range(int(ln * 1.6)):
            p = a + (b - a) * r.random()
            runner(P, p, math.atan2(out[1], out[0]) + r.gauss(0, 0.8), r.uniform(0.05, 0.14))
    for a, b, rad in L.stones:
        for _ in range(2):
            t = r.uniform(0, 2 * PI)
            runner(P, (a + math.cos(t) * (rad + 0.02), b + math.sin(t) * (rad + 0.02)), t + PI + r.gauss(0, 0.8), r.uniform(0.05, 0.12), lift=0.016)
    s = [P.soup(rects_all, wind=lambda X, fx: np.clip((X[..., 2] - Z) / 0.3, 0, 1) * fx)]
    return s


def runner(P, p, az, L, lift=0.010):
    """A shoot of 高麗芝 over the border: a pale string, every 3 cm a tuft of two or three little leaves."""
    r = P.rng
    P.nstem += 1
    C, T = P.stem((p[0], p[1], Z + 0.002), az, 0.18, -0.10, L, 0.0021, "straw" if r.random() < 0.5 else "green", 3, r.uniform(-0.5, 0.5), P.nstem, 0.0)
    n = max(2, int(L / 0.032))
    for k in range(n):
        x = (k + 0.7) / n * (len(C) - 1)
        i = min(len(C) - 2, int(x))
        q = C[i] + (C[i + 1] - C[i]) * (x - i)
        q = (q[0], q[1], max(q[2], Z + 0.002) + lift * 0.3)
        for _ in range(2 if k < n - 1 else 3):
            e = r.uniform(0.45, 1.35)
            P.leaf(q, az + r.uniform(-1.3, 1.3), e, e - r.uniform(0.2, 0.9), r.uniform(0.018, 0.036), 0.0026, "thin" if r.random() < 0.8 else "straw", 1, 0, 0, "thin", stem=P.nstem, flex=0.1)


def weeds_in(L, close, rects_all, G):
    """[(near, mid, away)] of the few weeds in a lawn."""
    rng = np.random.default_rng(L.seed + 11)
    x, y = grid(L.o, 1.35, rng)
    free = L.at(x, y)[0]
    return [small(G, "%s:%d" % (L.id, i), float(a), float(b), rects_all, ((("crab", 0.45), ("goose", 0.20), ("sedge", 0.15), ("seedling", 0.20))), (0.05, 0.10), 0.5 if close else 0)
            for i, (a, b, f) in enumerate(zip(x, y, free)) if f > 0.06]


def small(G, seed, x, y, rects_all, mix, hs, q):
    r = random.Random("mat:" + seed)
    t = r.random() * sum(w for _, w in mix)
    for sp, w in mix:
        t -= w
        if t <= 0:
            break
    h = r.uniform(*hs) * {"sedge": 1.6, "seedling": 0.55, "goose": 0.9, "dry": 1.1}.get(sp, 1.0)
    P = M.Plant(r)
    M.SPECIES[sp](P, h, q or 0.3, **({"spread": r.uniform(0.09, 0.20)} if sp == "crab" else {}))
    P.nstem += r.randrange(16)
    A = np.concatenate(P.P)
    size = float(A[:, 2].max()), max(0.03, float(np.percentile(np.hypot(A[:, 0], A[:, 1]), 88)) * 1.05)
    P.move((x, y, Z))
    m = G.shift(G.far_cards(sp, *size, r, 1, None, branch=P.nstem), (x, y, Z))
    a = G.shift(G.far_cards(sp, size[0], size[1] * 1.3, r, 2, None, branch=P.nstem), (x, y, Z)) if size[1] > 0.08 else None
    return (P.soup(rects_all, wind=lambda X, fx: np.clip((X[..., 2] - Z) / 0.45, 0, 1) ** 1.3 * fx) if q else m), m, a


def mat(lot, lay, road, rects_all, G):
    """Strimmed weeds on an empty lot: cover changes between bare and closed in patches of 1 to 3 m; nearer than 7 m to a street the leaves are modelled."""
    o = [tuple(p[:2]) for p in lot["outline"]]
    seed = int.from_bytes(lot["id"].encode()[-6:], "big") % (1 << 31)
    rng = np.random.default_rng(seed)
    x, y = grid(o, 0.29, rng)
    edge = _edge(x, y, o)
    cover = np.clip(1.9 * (0.62 * noise(x, y, 1.9, seed + 1) + 0.38 * noise(x, y, 0.6, seed + 2)) - 0.42, 0.03, 0.95)
    way = path_of(lot, lay)
    if way:
        a, b = np.array(way[0][:2], float), np.array(way[1][:2], float)
        off = _edge(x, y, [a, b])
        cover = cover * np.clip((off - 0.18) / 0.40, 0.04, 1)                 # trodden: hardly anything stands
    k = (edge > 0.12) & (rng.random(len(x)) < cover)
    d = np.array([np.hypot(*(road - (a, b)).T).min() for a, b in zip(x, y)])
    damp = noise(x, y, 2.6, seed + 3)
    out = []
    for i in np.nonzero(k)[0]:
        mix = (("crab", 0.46), ("dry", 0.14 + 0.42 * (1 - damp[i])), ("goose", 0.12), ("seedling", 0.14), ("sedge", 0.04))
        out.append(small(G, "%s:%d" % (lot["id"], i), float(x[i]), float(y[i]), rects_all, mix, (0.05, 0.10 + 0.07 * float(damp[i])), 0.36 if d[i] < 7 else 0))
    return out


# ---------------------------------------------------------------- all

def split(s, key, by, lod):
    """Triangles of a soup into the cells of the grid (by the first corner of their card or blade)."""
    c = np.floor((s["V"][s["F"][:, 0]][:, :2] - np.array(ORIGIN)) / CELL).astype(int)
    k = c[:, 0] * 1000 + c[:, 1]
    for q in np.unique(k):
        F = s["F"][k == q]
        used, inv = np.unique(F, return_inverse=True)
        by.setdefault((int(q) // 1000, int(q) % 1000), ([], [], []))[lod].append({**{n: s[n][used] for n in ("V", "UV", "N", "C")}, "F": inv.reshape(-1, 3)})


def chunk(G, lay):
    import wlib

    import grass_town as T
    rects_all = M.rects(G.cells())
    rects = [G.cells()["lawn%d" % i].rect for i in (1, 2, 3)]
    by, area = {}, [0.0, 0.0]
    for lot, use, d, road in seen(lay):
        if use == "turf":
            L = Lawn(lot)
            close = d < NEAR
            lv = [turf(L, i, rects, close) for i in (0, 1, 2)]
            if lv[0] is None:
                continue
            split(lv[0] if close else lv[1], lot, by, 0)
            split(lv[1], lot, by, 1)
            split(lv[2], lot, by, 2)
            if close:
                for s in single(L, rects_all):
                    split(s, lot, by, 0)
            plants = weeds_in(L, close, rects_all, G)
        else:
            plants = mat(lot, lay, road, rects_all, G)
        for p in plants:
            for i in range(3):
                if p[i] is not None:
                    split(p[i], lot, by, i)
        area[use == "mat"] += _area(lot["outline"])
    obs, n, worst = [], [0, 0, 0], [0, 0, 0]
    wlib.reset_scene()
    for key in sorted(by):
        for i, suffix in enumerate(("near", "mid", "away")):
            a = G.join(by[key][i])
            if a is None:
                continue
            a["C"] = a["C"].copy()
            a["C"][:, 0] = T.light(a, 0.015 if i == 0 else 0.03) if i < 2 else 0.8
            n[i] += len(a["F"])
            worst[i] = max(worst[i], len(a["F"]))
            obs.append(T.mesh("Nature_WeedsLawn_c%02d_%02d_%s" % (*key, suffix), a, G.GRASS))
    with T.Packed():
        path = wlib.export_fbx(os.path.join(wlib.WORLD_DIR, "Nature_WeedsLawn.fbx"), obs)
    print("%-20s %d cells, triangles %d / %d / %d, %.1f MB; lawns %.0f m2, lots %.0f m2; largest cell %d / %d / %d" % ("Nature_WeedsLawn", len(by), *n, os.path.getsize(path) / 1e6, *area, *worst), flush=True)
    return {"Nature_WeedsLawn": {"tris": n[0], "lod_tris": n, "lod_metres": [5, 13, 32], "cells": len(by), "fbx": os.path.relpath(path, PC.REPO)}}


def _area(o):
    return abs(sum(o[i - 1][0] * o[i][1] - o[i][0] * o[i - 1][1] for i in range(len(o)))) / 2
