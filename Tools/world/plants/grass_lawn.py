"""grass_lawn.py - what grows ON the lots (family G): Nature_WeedsLawn.fbx, cells of 8 m with _near / _mid / _away. Called by pl_grass.chunks().

  turf   the gardens people can see from the streets (not behind a wall, at most 14 m away): 高麗芝, three weeks after the last mowing. Pieces of sod seen from above (two triangles each) and over them narrow tufts of
         blades at every angle (wide ones show as strings from above), a fifth of them straw; patches,
         seams of the sods (36 x 30 cm), long blades round every stepping stone and along the border where the mower does not reach, runners over the stones and the border, a few weeds.
  mat    the empty lots and the plot beside the lane: over half of the soil is green: mats of lying mehishiba (one picture from above, 8 triangles, the same on every level), out of them shoots, ohishiba wheels
         and young foxtail of 5 to 25 cm between the tall clumps; a worn path and bare places stay bare.
Detail follows the distance to the nearest road: single blades to 4.5 m, thinner to 8 m, beyond that the near mesh is the middle one.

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
METRES = [9, 24, 70]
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
    share = np.minimum(w / 0.18 / (h / 0.0475), 1.0)                          # the part of the strip that keeps blades as wide as they are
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


def far_from(road, x, y):
    """Metres to the nearest place of a road."""
    from scipy.spatial import cKDTree
    return cKDTree(road).query(np.stack([x, y], 1))[0] if len(x) else np.zeros(0)


def sods(x, y, size, rect, rng, dry, z0=0.004, z1=0.016, tilt=0.03, share=0.85):
    """n flat pieces of lawn seen from above: 0.36 x 0.28 m at size 1. Geometry for the shader (u + 1): they do not melt away at a flat angle."""
    n = len(x)
    az = rng.uniform(0, 2 * PI, n)
    c, s = np.cos(az), np.sin(az)
    q = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)], float) * [0.18, 0.14]
    a, b = q[None, :, 0] * size[:, None], q[None, :, 1] * size[:, None]
    dx, dy = a * c[:, None] - b * s[:, None], a * s[:, None] + b * c[:, None]
    zz = Z + rng.uniform(z0, z1, n)[:, None] + dx * rng.uniform(-tilt, tilt, n)[:, None] + dy * rng.uniform(-tilt, tilt, n)[:, None]
    V = np.stack([x[:, None] + dx, y[:, None] + dy, np.maximum(zz, Z + 0.002)], 2)
    u0, v0, u1, v1 = rect
    UV = np.broadcast_to(np.array([(u0 + 1, v0), (u1 + 1, v0), (u1 + 1, v1), (u0 + 1, v1)]), (n, 4, 2))
    C = np.ones((n, 4, 4))
    C[..., 0] = share
    C[..., 2] = dry[:, None]
    F = np.arange(n)[:, None, None] * 4 + np.array([[0, 1, 2], [0, 2, 3]])[None]            # A stays 1: every number of a leaf has its own tint, and the outlines of the pieces would show
    return {"V": V.reshape(-1, 3), "UV": UV.reshape(-1, 2).copy(), "N": np.tile([0.0, 0.0, 1.0], (4 * n, 1)), "C": C.reshape(-1, 4), "F": F.reshape(-1, 3)}


def far_from(road, x, y):
    """Metres to the nearest place of a road."""
    from scipy.spatial import cKDTree
    return cKDTree(road).query(np.stack([x, y], 1))[0] if len(x) else np.zeros(0)


def turf(L, lod, G, road):
    """The cards of a lawn at a level: pieces of sod and the tufts over them. Level 0 gets thinner with the distance to the road and its tufts wider."""
    rects = [G.cells()["lawn%d" % i].rect for i in (1, 2, 3)]
    rng = np.random.default_rng(L.seed + 5)
    x, y = grid(L.o, (0.165, 0.175, 0.36)[lod], rng)
    free, green, high, rim, bare = L.at(x, y)
    k = (free > 0.03) & (rng.random(len(x)) > bare * 0.9)
    if not k.any():
        return None
    x, y, free, green = (q[k] for q in (x, y, free, green))
    size = np.minimum(rng.uniform(0.95, 1.35, len(x)) * (1.0, 1.0, 2.0)[lod], np.maximum(0.35, free * 7))
    parts = [sods(x, y, size, G.cells()["sod"].rect, rng, np.clip(0.72 + 0.40 * green, 0.6, 1.0))]
    rng = np.random.default_rng(L.seed + 7)
    step, wide, tall = ((0.066, 0.075, 1.0), (0.170, 0.170, 1.15), (0.50, 0.36, 1.2))[lod]
    x, y = grid(L.o, step, rng)
    free, green, high, rim, bare = L.at(x, y)
    keep = rng.random(len(x)) > bare
    if lod == 0:
        thin = np.interp(far_from(road, x, y), (2.0, 4.0, 8.0), (1.0, 1.45, 2.3))            # step of the grid at that distance over the finest
        keep &= rng.random(len(x)) < np.maximum(thin ** -2.0, 0.8 * rim)                    # the rim keeps its blades
    else:
        thin = np.ones(len(x))
    k = (free > 0.004) & keep
    x, y, free, green, high, rim, thin = (q[k] for q in (x, y, free, green, high, rim, thin))
    n = len(x)
    if n:
        az = rng.uniform(0, 2 * PI, n)
        lean = np.where(rng.random(n) < 0.25, rng.uniform(0.75, 1.15, n), rng.uniform(0.10, 0.70, n)) * (1 - 0.35 * rim)
        g = green + rng.normal(0, 0.16, n)
        strip = np.where(g > 0.50, 0, np.where(g > 0.24, 1, 2))
        h = high * rng.uniform(0.75, 1.25, n) * tall * (0.85 + 0.15 * thin)
        w = np.minimum(wide * thin * rng.uniform(0.7, 1.35, n), np.maximum(0.04, free * 1.5 + 0.03))
        dry = np.clip(0.88 + 0.18 * green + rng.normal(0, 0.05, n), 0.70, 1.0)
        parts.append(tufts(rects, x, y, az, lean, w, h, strip, rng.random(n), 1.0, dry, rng.integers(0, 256, n)))
    return G.join(parts)


def single(L, rects_all, road):
    """Near only: long blades the mower missed, runners over the gravel and the stones, small weeds."""
    r = random.Random("lawn:" + L.id)
    P = M.Plant(r)
    o = np.array(L.o)
    rng = np.random.default_rng(L.seed + 9)
    x, y = grid(L.o, 0.13, rng)
    free, green, high, rim, bare = L.at(x, y)
    want = np.interp(far_from(road, x, y), (2.0, 4.5, 6.0), (1.0, 0.45, 0.0))
    for i in np.nonzero(free > 0.003)[0]:
        if r.random() < bare[i] * 0.8 or r.random() > want[i]:
            continue
        P.nstem += 1
        for _ in range(1 + (r.random() < 0.3 + rim[i])):
            fresh = r.random() < 0.35 + 0.65 * green[i]
            e = r.uniform(0.35, 1.45)
            P.leaf((x[i] + r.uniform(-0.01, 0.01), y[i] + r.uniform(-0.01, 0.01), Z - 0.004), r.uniform(0, 2 * PI), e, e - r.uniform(0.2, 1.3), high[i] * r.uniform(1.1, 1.75), r.uniform(0.0024, 0.0032),
                   "thin" if fresh else "straw", 2, r.uniform(-0.6, 0.6), 0, "thin", stem=P.nstem, flex=0.25, dry=r.uniform(0.88, 1.0))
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
    h = r.uniform(*hs) * {"sedge": 1.7, "seedling": 0.55, "goose": 0.95, "dry": 0.9, "foxtail": 1.7}.get(sp, 1.0)
    P = M.Plant(r)
    M.SPECIES[sp](P, h, q or 0.3, **({"spread": r.uniform(0.09, 0.20)} if sp == "crab" else {}))
    old = G.age_of(r)
    P.age(old).nstem += r.randrange(16)
    A = np.concatenate(P.P)
    size = float(A[:, 2].max()), max(0.03, float(np.percentile(np.hypot(A[:, 0], A[:, 1]), 88)) * 1.05)
    P.move((x, y, Z))
    m = G.shift(G.far_cards(sp, *size, r, 1, None, old, branch=P.nstem), (x, y, Z))
    a = G.shift(G.far_cards(sp, size[0], size[1] * 1.3, r, 2, None, old, branch=P.nstem), (x, y, Z)) if size[1] > 0.08 else None
    for c in (m, a):
        if c is not None:
            c["C"][:, 0] = 1.0                                                # chunk() measures the light and multiplies
    return (P.soup(rects_all, wind=lambda X, fx: np.clip((X[..., 2] - Z) / 0.45, 0, 1) ** 1.3 * fx) if q else m), m, a


def cover_of(x, y, o, seed, way):
    """How green the ground of a lot is, 0..1: closed and bare patches of 1 to 3 m, about 60 % in the mean; nothing grows on the worn path; closer to the border more."""
    f = 0.60 * noise(x, y, 1.9, seed + 1) + 0.40 * noise(x, y, 0.65, seed + 2)
    c = np.clip((f - 0.28) / 0.18, 0.03, 1.0)
    c = np.maximum(c, 0.85 * np.exp(-(_edge(x, y, o) / 0.45) ** 2))
    if way:
        a, b = np.array(way[0][:2], float), np.array(way[1][:2], float)
        c = c * np.clip((_edge(x, y, [a, b]) - 0.18) / 0.40, 0.0, 1)
    return c


def mat(lot, lay, road, rects_all, G):
    """[(near, mid, away)] of a lot: the floor of mats and what stands in it."""
    o = [tuple(p[:2]) for p in lot["outline"]]
    seed = int.from_bytes(lot["id"].encode()[-6:], "big") % (1 << 31)
    rng = np.random.default_rng(seed)
    way = path_of(lot, lay)
    out = []
    x, y = grid(o, 0.275, rng)                                                 # the floor
    near = far_from(road, x, y)
    c_, warm = cover_of(x, y, o, seed, way), noise(x, y, 1.3, seed + 4)
    gx, gy = (cover_of(x + a, y + b, o, seed, way) - cover_of(x - a, y - b, o, seed, way) for a, b in ((0.18, 0), (0, 0.18)))        # where the green gets thinner: runners creep there
    edge = _edge(x, y, o)
    k = (edge > 0.16) & (rng.random(len(x)) < c_)
    r = random.Random("floor:" + lot["id"])
    P = M.Plant(random.Random("rim:" + lot["id"]))
    for i in np.nonzero(k)[0]:
        rim = math.hypot(gx[i], gy[i]) > 0.35 or c_[i] < 0.6
        creep = r.random() < (0.55 if rim else 0.10)
        s = r.choice((0.48, 0.65, 0.85) if rim else (0.72, 1.00, 1.40)) * r.uniform(0.85, 1.15)                       # three sizes, small where a patch ends
        s = min(s, max(0.45, float(edge[i]) * 4.0)) * (1.15 if creep else 1.0)
        az = math.atan2(-gy[i], -gx[i]) + r.gauss(0, 0.5) if creep and rim else r.uniform(0, 2 * PI)
        old = 1 - 0.62 * min(1.0, max(0.0, 1.5 * float(warm[i]) - 0.45 + r.gauss(0, 0.16)))                            # yellower in drifts of a metre and from plant to plant
        a = dict(size=s, az=az, rng=r, branch=r.randrange(16), tilt=(r.uniform(-0.07, 0.07), r.uniform(-0.07, 0.07)), dome=s * r.uniform(0.02, 0.055), dry=old)
        p = float(x[i]), float(y[i]), Z + r.uniform(-0.006, 0.003)
        c = G.MATS[creep]
        m, f = G.floor_mat(c, *p, **a), G.floor_mat(c, *p, n=1, **{**a, "size": s * 1.1})
        q = r.uniform(0.45, 0.92)                                               # lies in the shade of the standing ones or on top
        m["C"][:, 0] *= q
        f["C"][:, 0] *= q
        out.append((m, m, f))
        if near[i] < 7.0:                                                      # shoots that rise from it, 2 to 8 cm: the outline is not flat
            P.nstem += 1
            for _ in range(r.choice((1, 1, 2, 2))):
                t, d = r.uniform(0, 2 * PI), s * r.uniform(0.05, 0.20)
                Ls = r.uniform(0.07, 0.15)
                e = r.uniform(0.25, 0.75)
                P.spray((p[0] + math.cos(t) * d, p[1] + math.sin(t) * d, Z + 0.004), t + r.gauss(0, 0.4), e, e - r.uniform(0.4, 0.9), Ls, Ls * 0.85, "scrab", 2, 0, r.uniform(-0.3, 0.3), 0.0, 4 if old < 0.55 else r.randrange(4), P.nstem,
                        0.3, old, 1.0, r.uniform(-0.4, 0.4))
    if P.P:
        out.append((P.soup(rects_all, wind=lambda X, fx: np.clip((X[..., 2] - Z) / 0.45, 0, 1) ** 1.3 * fx), None, None))
    x, y = grid(o, 0.125, rng)                                                 # short blades all over the green: without them the mats are flat pads with a hard rim
    d, edge, c_ = far_from(road, x, y), _edge(x, y, o), cover_of(x, y, o, seed, way)
    k = (edge > 0.06) & (rng.random(len(x)) < 0.55 * c_ * np.interp(d, (4.0, 9.0), (1.0, 0.35)))
    n = int(k.sum())
    x, y, d = x[k], y[k], d[k]
    strips = [G.cells()["lawn%d" % i].rect for i in (1, 2, 3)]
    h = rng.uniform(0.035, 0.085, n)
    t = tufts(strips, x, y, rng.uniform(0, 2 * PI, n), rng.uniform(0.1, 0.9, n), rng.uniform(0.06, 0.13, n) * np.interp(d, (4.0, 9.0), (1.0, 1.8)), h, rng.choice(3, n, p=(0.62, 0.28, 0.10)), rng.random(n), 1.0, 1 - 0.62 * np.clip(1.5 * noise(x, y, 1.3, seed + 4) - 0.45 + rng.normal(0, 0.16, n), 0, 1),
              rng.integers(0, 256, n))
    out.append((t, t, None))
    x, y = grid(o, 0.32, rng)                                                  # what stands
    edge, damp = _edge(x, y, o), noise(x, y, 2.6, seed + 3)
    k = (edge > 0.12) & (rng.random(len(x)) < 0.72 * cover_of(x, y, o, seed, way) + 0.03)
    d = far_from(road, x, y)
    for i in np.nonzero(k)[0]:
        w = float(damp[i])
        mix = (("crab", 0.44), ("goose", 0.14), ("foxtail", 0.12 + 0.12 * w), ("seedling", 0.10), ("sedge", 0.05), ("dry", 0.05 + 0.10 * (1 - w)))
        out.append(small(G, "%s:%d" % (lot["id"], i), float(x[i]), float(y[i]), rects_all, mix, (0.06, 0.11 + 0.09 * w), 0.36 if d[i] < 4.5 else 0.30 if d[i] < 8 else 0))
    return out


# ---------------------------------------------------------------- all

def split(s, key, by, lod):
    """Triangles of a soup into the cells of the grid (by the first corner of their card or blade)."""
    c = np.floor((s["V"][s["F"][:, 0]][:, :2] - np.array(ORIGIN)) / CELL).astype(int)
    k = c[:, 0] * 1000 + c[:, 1]
    import earth_town as E
    if not hasattr(split, "kind"):
        split.kind = E.town().kind
    p = s["V"][s["F"][:, 0]]
    paved = split.kind[E.at(p[:, 0], p[:, 1])] == E.PAVE                                     # the outline of a lot also runs over drives and paths: no blade on concrete
    k = np.where(paved, -1, k)
    for q in np.unique(k[k >= 0]):
        F = s["F"][k == q]
        used, inv = np.unique(F, return_inverse=True)
        by.setdefault((int(q) // 1000, int(q) % 1000), ([], [], []))[lod].append({**{n: s[n][used] for n in ("V", "UV", "N", "C")}, "F": inv.reshape(-1, 3)})


def chunk(G, lay):
    import wlib

    import grass_town as T
    rects_all = M.rects(G.cells())
    by, area = {}, [0.0, 0.0]
    for lot, use, d, road in seen(lay):
        if use == "turf":
            L = Lawn(lot)
            close = d < NEAR
            lv = [turf(L, i, G, road) for i in (0, 1, 2)]
            if lv[0] is None or lv[2] is None:
                continue
            split(lv[0] if close else lv[1], lot, by, 0)
            split(lv[1], lot, by, 1)
            split(lv[2], lot, by, 2)
            if close:
                for s in single(L, rects_all, road):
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
            a["C"][:, 0] *= T.light(a, 0.015 if i == 0 else 0.03) if i < 2 else 0.9        # a mat brings its own share: 0.78 on its back, 0.48 at its rim
            n[i] += len(a["F"])
            worst[i] = max(worst[i], len(a["F"]))
            obs.append(T.mesh("Nature_WeedsLawn_c%02d_%02d_%s" % (*key, suffix), a, G.GRASS))
    with T.Packed():
        path = wlib.export_fbx(os.path.join(wlib.WORLD_DIR, "Nature_WeedsLawn.fbx"), obs)
    print("%-20s %d cells, triangles %d / %d / %d, %.1f MB; lawns %.0f m2, lots %.0f m2; largest cell %d / %d / %d" % ("Nature_WeedsLawn", len(by), *n, os.path.getsize(path) / 1e6, *area, *worst), flush=True)
    return {"Nature_WeedsLawn": {"tris": n[0], "lod_tris": n, "lod_metres": METRES, "cells": len(by), "fbx": os.path.relpath(path, PC.REPO)}}


def _area(o):
    return abs(sum(o[i - 1][0] * o[i][1] - o[i][0] * o[i - 1][1] for i in range(len(o)))) / 2
