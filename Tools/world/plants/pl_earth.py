"""pl_earth.py - soil, moss, litter, bare ground (family EARTH; Design/AssetQuality/plants/results/earth.md): the foot of everything that grows.

  Nature_Ground       yards, gardens, plots, empty lots: ground(), called by Tools/world/blender/nature_ground.py. Heights, ridge lines, pads and stones as before
  Streets_Edges       thin layers over the borders of the ground: soil, moss, gravel, litter: films(), called by Tools/world/blender/streets_edges.py
  Nature_LeafLitter   the leaves themselves, twigs, straw, petals, stones, what the cicadas left: litter(), cells of 7 m with _near / _mid / _away

Where everything lies comes from the plan of the finished town (earth_town.py) and from the wind (earth_litter.py). Vertex colours of the ground: see Assets/Iwatsuki/Shaders/IwEarth.shader.
"""
import math
import os
import random
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "blender"))
import atlas as A  # noqa: E402
import pl_common as PC  # noqa: E402
import earth_litter as EL  # noqa: E402
import earth_foot as EF  # noqa: E402
import earth_town as T  # noqa: E402

FAMILY = "earth"
PIECES, KINDS = [], {}
BITS = PC.leaf_material("IW_Plant_EarthBits", "EarthBits", trans=0.45, gloss=0.35, bump=0.9, sway=0.0, flutter=0.0, under=0.25, under_tint=(0.62, 0.56, 0.47), variation=0.25, inside=0.30, facet=0.70)
EDGE, GRAVEL, LITTER = "IW_Ground_Edges", "IW_Plant_EdgeGravel", "IW_Plant_EdgeLitter"
Z_GROUND = 0.02
CELL = 7.0
METRES = (9.0, 24.0, 60.0)


def _ground_entry(name, a, b, size_a, size_b, color, second, **props):
    """registry entry of a thin layer (IW/Earth, cut by height)"""
    pic = "Assets/Iwatsuki/Art/Textures/Plant_Earth%s/Plant_Earth%s_%s.png"
    town = "Assets/Iwatsuki/Art/Textures/Town/"
    pr = {"_SurfTex": pic % (a, a, "Surf"), "_SecondTex": pic % (b, b, "Color"), "_SecondSurf": pic % (b, b, "Surf"), "_SecondScale": round(size_a / size_b, 5), "_Second": second, "_TownMap": town + "Town_WearMap.png",
          "_TownNoise": town + "Town_Noise.png", "_Tone": 0.8, "_Mottle": 0.25, "_Dust": 0.2, "_Moss": 0.3}
    pr.update(props)
    PC._entry(name, {"color": list(color), "albedo": pic % (a, a, "Color"), "normal": None, "smoothness": 0.05, "metallic": 0.0, "emission": None, "emissionTex": None, "tiling": [round(1 / size_a, 6)] * 2,
                     "cutout": True, "cutoff": 0.5, "night_only_emission": False, "surface": "Grass", "shader": "IW/Earth", "keywords": ["_EARTH_SECOND"], "props": pr})


_ground_entry(GRAVEL, "Gravel", "Crust", 1.4, 2.0, (0.97, 0.97, 0.96), 0.10, _Patch=0.5)
_ground_entry(LITTER, "Litter", "Straw", 2.0, 1.6, (0.95, 0.95, 0.95), 0.0, _Patch=0.35, _SecondColor=[0.85, 0.85, 0.85, 1.0], _Cavity=0.8, _Dust=0.1)

fb = EL.fb


def _lib():
    import nature_lib as NL
    NL.EXTRA.setdefault(EDGE, {"color": [0.38, 0.34, 0.28]})                    # its entry is in materials/streets.json, its look in looks/x_plants.json
    return NL


def ramp(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def swell(x, y):
    """normal of a ground that has settled here and there by a hand's breadth of 2 cm; the height itself stays flat (colliders, check_walkable)"""
    e = 0.06

    def h(a, b):
        return 0.030 * EL.fb(a, b, 1.7, 41, 2) + 0.010 * EL.fb(a, b, 0.45, 42, 2)
    n = np.stack([-(h(x + e, y) - h(x - e, y)) / (2 * e), -(h(x, y + e) - h(x, y - e)) / (2 * e), np.ones_like(np.asarray(x, float))], -1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


# ---------------------------------------------------------------- Nature_Ground

class Plan:
    """distances every maker needs, once per run"""

    def __init__(self, t):
        self.t = t
        self.wall = T.far(T.half(t.shut | t.house), 2)
        self.walk = T.far(T.half(t.route), 2)
        self.hard = T.far(T.half(np.isin(t.kind, (T.ROAD, T.PAVE, T.LID))), 2)
        self.swept = T.far(T.half(t.swept > 0), 2)
        self.trod = None

    def __call__(self, name, x, y):
        j, i = T.at(x, y)
        return getattr(self, name)[j // 2, i // 2]


def tracks(t, places):
    """how much every ground is trodden, 0..1 in cells of 0.125 m (claim R4: yards without a track): the shortest ways from the places (middle of yards and gardens, doors) out to the street, along
    stepping stones where there are some, not close along walls, and the more go the same way, the clearer it is"""
    from scipy import ndimage as ndi
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import dijkstra
    q = 4
    H, W = T.NZ // q, T.NX // q

    def small(m, f=np.any):
        return f(m.reshape(H, q, W, q), axis=(1, 3))
    shut, road = small(t.shut | t.house, np.mean) > 0.2, small(t.kind == T.ROAD, np.mean) > 0.5
    soft, stones = small(t.kind == T.SOFT, np.mean) > 0.5, small(t.kind == T.STONE)
    free = ~shut & small(t.core)
    X, Y = np.meshgrid(T.X0 + (np.arange(W) + 0.5) * 0.25, T.Z0 + (np.arange(H) + 0.5) * 0.25)
    d = ndi.distance_transform_edt(~shut) * 0.25
    cost = (1 + 2.2 * np.exp(-(d / 0.32) ** 2)) * np.where(stones, 0.55, np.where(soft, 1.15, 1.0)) * (0.75 + 0.5 * fb(X, Y, 1.6, 111, 2))
    num = np.arange(H * W).reshape(H, W)
    I, J, V = [], [], []
    for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1)):
        a = np.s_[0:H - dy, max(0, -dx):W - max(0, dx)]
        b = np.s_[dy:H, max(0, dx):W + min(0, dx)]
        ok = free[a] & free[b]
        I.append(num[a][ok]); J.append(num[b][ok]); V.append((0.5 * (cost[a] + cost[b]) * math.hypot(dx, dy))[ok])
    I, J, V = np.concatenate(I), np.concatenate(J), np.concatenate(V).astype(np.float32)
    g = coo_matrix((np.concatenate([V, V]), (np.concatenate([I, J]), np.concatenate([J, I]))), shape=(H * W,) * 2).tocsr()
    start = np.flatnonzero((road & free).ravel())
    far, before, _ = dijkstra(g, directed=False, indices=start, min_only=True, return_predecessors=True, limit=60.0)
    many = np.zeros(H * W, np.float32)
    lost = 0
    for x, y in places:
        j, i = int((y - T.Z0) / 0.25), int((x - T.X0) / 0.25)
        if not (0 <= j < H and 0 <= i < W):
            continue
        k = num[j, i]
        if not np.isfinite(far[k]):
            box = np.s_[max(j - 4, 0):j + 5, max(i - 4, 0):i + 5]
            f = far[num[box]]
            if not np.isfinite(f).any():
                lost += 1
                continue
            k = num[box].ravel()[np.argmin(np.where(np.isfinite(f), f, np.inf))]
        while k >= 0 and before[k] >= 0:
            many[k] += 1
            k = before[k]
    m = many.reshape(H, W)
    w = np.maximum(np.clip(ndi.gaussian_filter(np.minimum(m, 3.0), 0.75) * 1.7, 0, 1), 0)
    w = np.clip(w - 0.10, 0, 1) / 0.9
    print("[world] tracks: %d places, %d without a way out, %.0f m on soft ground" % (len(places), lost, ((m > 0) & soft).sum() * 0.27), flush=True)
    return ndi.zoom(w.astype(np.float32), 2, order=1)


def _places(lay, t):
    """where people go: the middle of every yard and garden (its cell furthest from the rim), what hangs or stands there, doors"""
    from scipy import ndimage as ndi
    out = []
    for lot in lay["lots"]:
        if lot["use"] in ("yard", "garden"):
            p = np.array([q[:2] for q in lot["outline"]], float)
            e = np.roll(p, -1, 0) - p
            area = abs((p[:, 0] * np.roll(p[:, 1], -1) - p[:, 1] * np.roll(p[:, 0], -1)).sum()) / 2
            if area > 5:
                out.append(tuple(p.mean(0)))
            if area > 22:                                                        # and along its longest side to the end
                k = int(np.hypot(*e.T).argmax())
                c = p.mean(0)
                out += [tuple(c + (p[k] - c) * 0.72), tuple(c + (p[(k + 1) % len(p)] - c) * 0.72)]
    lab, n = ndi.label(ndi.binary_dilation(t.door[::2, ::2], iterations=2))
    for j, i in ndi.center_of_mass(t.door[::2, ::2], lab, range(1, n + 1)):
        out.append((T.X0 + (i + 0.5) * 0.125, T.Z0 + (j + 0.5) * 0.125))
    return out


def _paths(poly, plan, weeds, r):
    """the line people wear into an empty lot: from where it opens to the street, the way with the fewest weeds"""
    import nature_lib as NL
    pts = [p for p in NL.resample(poly, 1.0)]
    x, y = np.array(pts).T
    d = plan("hard", x, y)
    gates = [p for p, q in zip(pts, d) if q < 1.2] or pts
    size = max(max(x) - min(x), max(y) - min(y))
    best = None
    for _ in range(400):
        a, b = r.choice(gates), r.choice(pts)
        L = math.hypot(a[0] - b[0], a[1] - b[1])
        if L < 0.55 * size or not NL.inside(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), poly):
            continue
        gap = min([NL.seg_dist(w[:2], a, b) - w[2] for w in weeds] + [1.0])
        s = gap + 0.15 * r.random()
        if best is None or s > best[0]:
            best = (s, a, b)
    return best[1:] if best else None


def _line_dist(x, y, a, b, sway, seed):
    d = np.array((b[0] - a[0], b[1] - a[1]))
    L = max(float(np.hypot(*d)), 1e-3)
    d /= L
    s = (x - a[0]) * d[0] + (y - a[1]) * d[1]
    off = -(x - a[0]) * d[1] + (y - a[1]) * d[0] - sway * (EL.fb(s, 0 * s, 2.2, seed, 2) - 0.5) * 2
    return np.hypot(off, np.maximum(0, np.maximum(-s, s - L)))


def _marks(use, x, y, plan, ctx):
    """R second ground, G damp, B trodden (as shares 0..1) at places of a soft lot"""
    n1, n2 = fb(x, y, 1.3, 61), fb(x, y, 0.5, 62, 2)
    wall, edge = plan("wall", x, y), ctx["edge"](x, y)
    foot = 1 - ramp(0.05, 0.25 + (0.85 if use == "yard" else 0.5) * n1, wall)
    damp = foot * ramp(0.35, 0.75, fb(x, y, 3.5, 63)) * 0.9
    worn = np.zeros_like(x)
    second = np.zeros_like(x)
    for a, b, wide in ctx.get("paths", ()):
        d = _line_dist(x, y, a, b, 0.35, 64)
        worn = np.maximum(worn, (1 - ramp(0.4 * wide, 1.7 * wide, d)) * (0.65 + 0.5 * n2))
    stones = ctx.get("stones")
    if stones is not None and len(stones):
        d = np.sqrt(((x[:, None] - stones[None, :, 0]) ** 2 + (y[:, None] - stones[None, :, 1]) ** 2).min(1))
        near = 1 - ramp(0.18, 0.55, d)
    else:
        near = np.zeros_like(x)
    if use == "yard":
        edge = np.minimum(plan("hard", x, y), wall)                              # its rim is the street and the walls, not the line to the next yard
        second = 0.75 * foot + 0.35 * ramp(0.55, 0.8, n1)
        worn = np.maximum(worn, ramp(0.35, 1.3, edge) * ramp(0.45, 0.78, n1) * 0.4)
        second = np.maximum(second, 0.4 * near)
    elif use == "garden":
        second = np.maximum.reduce([0.95 * foot, 0.75 * near * (0.6 + 0.6 * n2), 0.55 * ramp(0.62, 0.82, n1), 1.1 * worn])
        worn = worn * 0.5
    elif use == "vegetable_plot":
        second = 0.55 * (1 - ramp(0.2, 0.8, edge)) + 0.25 * ramp(0.5, 0.8, n1)
        worn = 0.7 * (1 - ramp(0.25, 0.65, edge)) * (0.5 + n2)
    else:
        second = np.maximum(0.85 * ramp(0.50, 0.70, n1) * (0.5 + n2), 0.9 * foot)
        for w in ctx.get("weeds", ()):                                          # old leaves and shade round the clumps: dark earth
            second = np.maximum(second, 0.8 * (1 - ramp(0.5 * w[2], 1.3 * w[2] + 0.2, np.hypot(x - w[0], y - w[1]))))
        damp = np.maximum(damp, 0.4 * ramp(0.6, 0.85, fb(x, y, 5.0, 66)))
    if plan.trod is not None and use in ("yard", "garden"):
        d = plan("trod", x, y) * (0.75 + 0.5 * n2)
        worn, second, damp = np.maximum(worn, d if use == "yard" else 0.7 * d), np.maximum(second * (1 - d), 0 if use == "yard" else 0.8 * d), damp * (1 - 0.8 * d)
    if use in ("yard", "garden"):                                                # before a door the ground is trodden and clean
        d = 1 - ramp(0.0, 0.5 + 0.4 * n1, plan("swept", x, y))
        worn, second, damp = np.maximum(worn, 0.85 * d), second * (1 - 0.8 * d), damp * (1 - 0.8 * d)
    tap = ctx.get("tap")
    if tap is not None:                                                         # where the hose drips and is dragged away
        a, b = tap
        damp = np.maximum(damp, 1.0 * (1 - ramp(0.15, 0.75 + 0.3 * n2, np.hypot(x - a[0], y - a[1]))))
        damp = np.maximum(damp, 0.85 * (1 - ramp(0.05, 0.30, _line_dist(x, y, a, b, 0.55, 67))))
    return np.clip(np.stack([second, damp * (1 - 0.6 * worn), worn], -1), 0, 1)


def veil(cover):
    """cover of a thin layer (-1 .. 1.5; it shows from 0 up) as IW/Earth reads it out of the alpha of a corner"""
    return (np.clip(cover, -1, 1.5) + 1) / 2.5


def _cols(m, cover=None):
    c = np.concatenate([1 - m, np.ones(m.shape[:-1] + (1,)) if cover is None else veil(np.asarray(cover))[..., None]], -1)
    return np.clip(c, 0, 1)


def ground(mb, dec, lay, old):
    """fills the two mesh builders of nature_ground.build_ground. old = that module: SOFT, RESERVED, VEG_RIDGES, rim, pads, places of the stones, ridge lines"""
    NL = _lib()
    t = T.town(lay)
    plan = Plan(t)
    core = [tuple(p[:2]) for p in lay["boundaries"][0]["polyline"]]
    routes = [(tuple(a[:2]), tuple(b[:2])) for k in ("walk_route", "walk_route_2") for a, b in zip(lay[k][:-1], lay[k][1:])]
    _ways[:] = routes
    _plan0[0] = t
    soft = [[tuple(p[:2]) for p in lot["outline"]] for lot in lay["lots"] if lot["use"] in old.SOFT]
    soft = [(min(p[0] for p in o), min(p[1] for p in o), max(p[0] for p in o), max(p[1] for p in o), o) for o in soft]
    weeds = [(v["pos"][0], v["pos"][1], float(v.get("radius") or 0.4)) for v in lay["vegetation"] if v["kind"] in ("weeds", "tall_weeds", "grass_patch", "shrub", "sunflower")]
    stats = {"rims": 0, "ridges": 0, "stones": 0}
    plan.trod = tracks(t, _places(lay, t))
    for lot in lay["lots"]:
        use = lot["use"]
        if use not in old.SOFT:
            continue
        kept = lot["id"] in old.RESERVED
        mat = "IW_Nature_DirtGrass" if kept else old.SOFT[use]
        poly = [tuple(p[:2]) for p in lot["outline"]]
        P = np.array(poly)
        x0, y0, x1, y1 = *P.min(0), *P.max(0)
        d = min(NL.seg_dist(tuple(q), a, b) for a, b in routes for q in [*P, P.mean(0)])
        area = old._poly_area(poly)
        r = random.Random("earth:" + lot["id"])
        a, b = P, np.roll(P, -1, 0)

        def edge(x, y, a=a, b=b):
            e = b - a
            s = np.clip(((x[:, None] - a[None, :, 0]) * e[None, :, 0] + (y[:, None] - a[None, :, 1]) * e[None, :, 1]) / np.maximum((e * e).sum(1), 1e-9)[None], 0, 1)
            return np.sqrt(((x[:, None] - a[None, :, 0] - s * e[None, :, 0]) ** 2 + (y[:, None] - a[None, :, 1] - s * e[None, :, 1]) ** 2).min(1))
        ctx = {"edge": edge, "weeds": [w for w in weeds if x0 - 1 < w[0] < x1 + 1 and y0 - 1 < w[1] < y1 + 1]}
        pad = None
        if use == "yard":
            r2 = random.Random("nature:yard:" + lot["id"])
            pad = old.concrete_pad(dec, r2, poly) if area > 25.0 else None
            STYLE[0] = random.Random("style:" + lot["id"]).choice(("disc", "slab", "field", "field", "mixed"))
            ctx["stones"] = old.stepping_stones(dec, r2, poly, avoid=[pad] if pad else ())
            if pad and r.random() < 0.6:
                c = np.mean(pad, 0)
                ctx["tap"] = (pad[2], (P.mean(0) * 1.3 - c * 0.3))
        elif use == "garden" and area > 12.0:
            STYLE[0] = random.Random("style:" + lot["id"]).choice(("field", "field", "field", "slab", "mixed"))
            ctx["stones"] = old.stepping_stones(dec, random.Random("nature:garden:" + lot["id"]), poly)
        elif use == "empty_lot" or kept:
            q = _paths(poly, plan, ctx["weeds"], r)
            if q:
                ctx["paths"] = [(q[0], q[1], 0.26)]
        stats["stones"] += len(ctx.get("stones", ()))
        if ctx.get("stones") is not None:
            ctx["stones"] = np.array(ctx["stones"], float).reshape(-1, 2)
        step = 0.36 if d < 11 and (area > 60 or use == "empty_lot") else 0.5 if d < 11 else 1.1 if d < 25 else 2.0
        pts, tris = NL.triangulate(poly, interior_step=step, boundary_step=max(step, 0.5))
        X = np.array(pts, float)
        inner = edge(X[:, 0], X[:, 1]) > 0.35 * step
        w = np.array([(math.sin(q[0] * 91.7 + q[1] * 37.3), math.sin(q[0] * 53.1 - q[1] * 71.9)) for q in X]) * 0.22 * step
        X[inner] += w[inner]                                                    # no squares in the light
        col = _cols(_marks(use, X[:, 0], X[:, 1], plan, ctx))
        nor = swell(X[:, 0], X[:, 1])
        idx = [mb.v((p[0], p[1], Z_GROUND)) for p in X]
        col, nor = [tuple(c) for c in col], [tuple(n) for n in nor]
        for q in tris:
            mb.face([idx[i] for i in q], [(X[i][0], X[i][1]) for i in q], mat, [nor[i] for i in q], [col[i] for i in q])
        stats["rims"] += old.rim(mb, poly, mat, random.Random("nature:rim:" + lot["id"]), core, routes, soft)
        if use == "vegetable_plot" and not kept:
            lines = old.ridge_lines(poly)
            old.VEG_RIDGES[lot["id"]] = [q[2] for q in lines]
            for p, q, e in lines:
                stats["ridges"] += _ridge(mb, p, q, d < 14, dec if mulched(lot["id"], e) else None)
    for c, rad, outline in old.STONES:
        if outline is not None:
            _stone_ring(dec, c, rad, outline)
    return stats


def mulched(lot, entry):
    """every other plot has straw on its planted ridges: it keeps the water in the ground in August"""
    return entry["planted"] and random.Random("mulch:" + lot).random() < 0.55


def _ridge(mb, a, b, near, straw):
    """a hoed ridge: rounded, never the same width for a metre, crumbled at both ends; dry on top, walked soil between. straw: mesh builder for the mulch over it, or None"""
    a, b = np.array(a, float), np.array(b, float)
    L = float(np.hypot(*(b - a)))
    d = (b - a) / L
    n = np.array((-d[1], d[0]))
    m = max(3, int(round(L / (0.42 if near else 1.6))))
    across = np.array((-0.36, -0.27, -0.17, -0.07, 0.07, 0.17, 0.27, 0.36)) if near else np.array((-0.34, -0.15, 0.15, 0.34))
    high = np.array((0.0, 0.075, 0.155, 0.180, 0.180, 0.155, 0.075, 0.0)) if near else np.array((0.0, 0.178, 0.178, 0.0))
    dry = np.array((0.0, 0.15, 0.55, 0.8, 0.8, 0.55, 0.15, 0.0)) if near else np.array((0.0, 0.7, 0.7, 0.0))
    rows, cols = [], []
    for i in range(m + 1):
        s = L * i / m
        p = a + d * s
        w = 1 + 0.16 * (fb(p[0], p[1], 0.9, 71) - 0.5) * 2
        lean = 0.03 * (fb(p[0], p[1], 1.3, 72) - 0.5) * 2
        end = min(1.0, (min(s, L - s) + 0.02) / 0.30)
        q = p[None] + n[None] * (across * w + lean * (high > 0.1))[:, None]
        z = high * end ** 0.7 * (1 + 0.10 * (fb(q[:, 0], q[:, 1], 0.35, 73, 2) - 0.5) * 2)
        z[[0, -1]] = -0.006
        rows.append(np.column_stack([q, Z_GROUND + z]))
        g = fb(q[:, 0], q[:, 1], 0.8, 74)
        c = np.stack([np.clip(dry * (0.55 + 0.9 * g) * min(1.0, end * end * 1.2), 0, 1), np.clip(0.55 * (1 - high / 0.18) * g, 0, 1), 0 * g], -1)
        cols.append(_cols(c))
    R = np.array(rows)
    du, dv = np.gradient(R, axis=0), np.gradient(R, axis=1)
    N = np.cross(dv, du)
    N *= np.sign(N[..., 2:3])
    N /= np.linalg.norm(N, axis=-1, keepdims=True)
    ids = [[mb.v(p) for p in r] for r in R]
    for i in range(m):
        for j in range(len(across) - 1):
            k = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            mb.face([ids[u][v] for u, v in k], [tuple(R[u, v][:2]) for u, v in k], "IW_Nature_Soil", [tuple(N[u, v]) for u, v in k], [tuple(cols[u][v]) for u, v in k])
    if straw is not None:
        L2 = np.abs(across)[None, :] / 0.36
        ends = np.minimum(np.arange(m + 1), m - np.arange(m + 1))[:, None] * (L / m)
        g = fb(R[..., 0], R[..., 1], 0.55, 82)
        cover = np.minimum(1.15, np.minimum(1.75 - 1.75 * L2, ends / 0.35 - 0.2) + 1.1 * (g - 0.5))
        S = R + N * (0.012 + 0.014 * np.clip(cover, 0, 1) * g)[..., None]
        c = _cols(np.stack([np.ones_like(g), 0 * g, 0 * g], -1), cover)
        at = [[straw.v(p) for p in r] for r in S]
        for i in range(m):
            for j in range(len(across) - 1):
                k = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                if max(cover[u, v] for u, v in k) > 0.04:
                    straw.face([at[u][v] for u, v in k], [tuple(S[u, v][:2]) for u, v in k], LITTER, [tuple(N[u, v]) for u, v in k], [tuple(c[u, v]) for u, v in k])
    return 2 * m * (len(across) - 1)


def bank(mb, ring, o, mat, d):
    """the side of a soft lot: ring = [(point on its edge, point outwards of it)], o = outwards. Until round 2 it fell 11 cm on 6 to 13 cm and a lot looked like a slab, with a ditch before the
    next one (claims C2, R2, R5). Now every station looks where the ground goes on (_reach): it slumps a hand to two wide into the open, meets the next lot half way in a shallow dip, lies
    against a wall, runs out on a lid or a kerb. -> triangles"""
    P, Q = np.array([q[0] for q in ring], float), np.array([q[1] for q in ring], float)
    o3 = np.array((*o, 0.0))
    L = np.concatenate([[0], np.cumsum(np.hypot(*(P[1:] - P[:-1])[:, :2].T))])
    if d < 34:
        n = max(len(ring) - 1, int(round(L[-1] / (0.30 if d < 6 else 0.5 if d < 14 else 1.2))))
        s = np.unique(np.concatenate([L[[0, -1]], np.linspace(0, L[-1], n + 1)[1:-1]]))
        P, Q = (np.stack([np.interp(s, L, a[:, k]) for k in range(3)], -1) for a in (P, Q))
        inner = np.minimum(1, np.minimum(s, L[-1] - s) / 0.25)                      # the ends meet the next side
    else:
        inner = np.zeros(len(P))
    way = Q - P
    way[:, 2] = 0
    way /= np.maximum(np.hypot(way[:, 0], way[:, 1]), 1e-6)[:, None]
    far, low, joined = _reach(P, way)
    us = (0.0, 0.22, 0.55, 1.0) if d < 14 else (0.0, 0.45, 1.0) if d < 34 else (0.0, 1.0)
    R, C = [], []
    grass, dug = mat in ("IW_Nature_Grass", "IW_Nature_DirtGrass"), mat == "IW_Nature_Soil"
    for u in us:
        q = P + way * (u * far)[:, None]
        g = (fb(q[:, 0], q[:, 1], 0.45, 77, 2) - 0.5) * 2
        mid = 4 * u * (1 - u)
        q += o3[None] * (0.05 * mid * inner * g * np.minimum(1, far / 0.15))[:, None]
        fall = u * u * (3 - 2 * u) * 0.75 + 0.25 * u
        q[:, 2] = P[:, 2] + (low - P[:, 2]) * fall + 0.012 * mid * inner * (fb(q[:, 0], q[:, 1], 0.6, 78, 2) - 0.5) * 2
        R.append(q)
        bare = 0.55 + 0.6 * u if grass else 0.50 - 0.10 * u if dug else 0.02 + 0.12 * u          # as _marks has it at the rim of the lot, or the side is a line of another colour
        g2 = fb(q[:, 0], q[:, 1], 1.7, 80)                                          # hardly darker than the ground above and below it: a dark line there reads as a cut with the spade
        m = np.stack([np.clip((0.9 if grass else 0.5) * fb(q[:, 0], q[:, 1], 0.8, 79) - 0.20 + bare, 0, 1), np.full(len(q), 0.04 + 0.12 * u) * (0.6 + 0.8 * g2), 0.35 * mid * (1 - g2)], -1)
        m *= np.where(joined, 0.45 if grass else 0.9 if dug else 0.12, 1.0)[:, None]                  # where the next lot goes on there is no rim to see
        C.append(_cols(m))
    R = np.array(R)
    du, dv = np.gradient(R, axis=0), np.gradient(R, axis=1) if len(P) > 1 else None
    N = np.cross(du, dv)
    N *= np.sign(N[..., 2:3] + 1e-12)
    N /= np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9)
    N[0] = N[0] * 0.4 + np.array((0, 0, 0.6))                                       # the lip is round
    N = N + np.array((0, 0, 0.7))
    N /= np.linalg.norm(N, axis=-1, keepdims=True)
    ids = [[mb.v(p) for p in r] for r in R]
    for i in range(len(us) - 1):
        for j in range(len(P) - 1):
            k = [(i, j + 1), (i, j), (i + 1, j), (i + 1, j + 1)]
            mb.face([ids[a][b] for a, b in k], [tuple(R[a][b][:2]) for a, b in k], mat, [tuple(N[a][b]) for a, b in k], [tuple(C[a][b]) for a, b in k])
    return 2 * (len(us) - 1) * (len(P) - 1)


_plan0 = [None]                     # the town, for _reach


def _reach(P, way):
    """how far the side of a lot falls outwards, and to what height. P n x 3, way n x 2 or 3 unit vectors"""
    t = _plan0[0]
    e = np.arange(0.05, 0.72, 0.03)
    X, Y = P[:, 0, None] + way[:, 0, None] * e, P[:, 1, None] + way[:, 1, None] * e
    j, i = T.at(X, Y)
    lot, hard, wall = t.use[j, i] > 0, np.isin(t.kind0[j, i], (T.ROAD, T.PAVE, T.LID)), (t.shut & ~t.prop)[j, i] | t.house[j, i]
    h = np.nan_to_num(t.h0[j, i], nan=-0.08)

    def first(a):
        return np.where(a.any(1), e[a.argmax(1)], 9.0), a.argmax(1)
    (dl, _), (dh, kh), (dw, _) = first(lot), first(hard), first(wall)
    n1, n2 = fb(P[:, 0], P[:, 1], 0.7, 83, 2), fb(P[:, 0], P[:, 1], 2.4, 84)
    far = 0.13 + 0.26 * n1 * (0.4 + 1.2 * n2)                                       # into the open
    low = np.full(len(P), -0.079)
    near = (dh < 0.55) & (dh < dl) & (dh < dw)
    z = h[np.arange(len(P)), kh]
    f = np.maximum(dh + 0.015, 0.05)
    use = near & (dh < far + 0.06)                                                   # a lid, a kerb, a pavement: the earth runs out on it, or against it when it stands higher
    far, low = np.where(use, f, far), np.where(use, np.where(z > Z_GROUND - 0.004, Z_GROUND - 0.012, z + 0.003), low)
    joined = use = (dl < 0.66) & (dl < dh) & (dl < dw)
    far, low = np.where(use, dl / 2 + 0.03 + 0.07 * n1, far), np.where(use, Z_GROUND - 0.004 - np.minimum(0.014, 0.05 * dl) * (0.3 + n1), low)
    use = (dw < 0.34) & (dw <= dh) & (dw <= dl)
    far, low = np.where(use, dw + 0.01, far), np.where(use, Z_GROUND - 0.006 - 0.012 * n1, low)
    # no neighbour jumps: the shortest of three
    if len(far) > 2:
        q = np.pad(far, 1, mode="edge")
        far[1:-1] = np.minimum(far, np.maximum(q[:-2], q[2:]) + 0.05)[1:-1]
    return far, low, joined


_ways = []                          # the walk routes, for what is only looked at from afar


STYLE = ["field"]                    # what the stones of the present path are: field (split natural stone), disc (cast concrete), slab (cut granite), mixed


def _outline(r, style):
    """outline of a stepping stone round (0, 0), radius about 1: every one another (claim R2: all of one form)"""
    if style == "mixed":
        style = r.choice(("field", "field", "slab", "disc"))
    if style == "disc":
        return [(math.cos(a), math.sin(a)) for a in (2 * math.pi * i / 14 for i in range(14))]
    turn = r.uniform(0, 6.283)
    if style == "slab":
        w = r.uniform(0.58, 0.95)
        q = [(1.0, w), (-1.0, w), (-1.0, -w), (1.0, -w)]
        cut, out = [r.uniform(0.05, 0.16) if r.random() < 0.75 else r.uniform(0.2, 0.42) for _ in q], []
        for i, (x, y) in enumerate(q):
            a, b = q[i - 1], q[(i + 1) % 4]
            for t in (a, b):
                L = math.hypot(t[0] - x, t[1] - y)
                f = cut[i] / L * r.uniform(0.8, 1.25)
                out.append((x + (t[0] - x) * f, y + (t[1] - y) * f))
        turn = r.gauss(0, 0.10)
    else:                                                                        # five to eight corners, worn round: each corner cut once
        n = r.randint(6, 9)
        long = r.uniform(0.68, 1.0)
        q = [(math.cos(a) * d, math.sin(a) * d * long) for a, d in ((2 * math.pi * (i + r.uniform(-0.30, 0.30)) / n, r.uniform(0.82, 1.12)) for i in range(n))]
        out = []
        for i, p in enumerate(q):
            a, b = q[i - 1], q[(i + 1) % n]
            f = r.uniform(0.22, 0.36)
            out += [(p[0] + (a[0] - p[0]) * f, p[1] + (a[1] - p[1]) * f), (p[0] + (b[0] - p[0]) * f, p[1] + (b[1] - p[1]) * f)]
    c, s = math.cos(turn), math.sin(turn)
    return [(x * c - y * s, x * s + y * c) for x, y in out]


def stone(mb, r, c, rad, z):
    """a stepping stone: its own outline, worn round edge, a hollow in the middle, a little askew, sunk into the ground; flat but with its outline far from the walk routes.
    -> centre, radius, outline (None = far)"""
    import nature_lib as NL
    d = min((NL.seg_dist(tuple(c), a, b) for a, b in _ways), default=0)
    q = np.array(_outline(r, STYLE[0])) * rad
    k = len(q)
    tx, ty, z = r.gauss(0, 0.016), r.gauss(0, 0.016), z + r.uniform(-0.004, 0.006)

    def at(p, f, h):
        return (c[0] + p[0] * f, c[1] + p[1] * f, h + (p[0] * tx + p[1] * ty) * f)
    if d > 9:                                                                    # its side and its top
        if d < 20:
            lo, hi = [mb.v(at(p, 1.04, Z_GROUND - 0.008)) for p in q], [mb.v(at(p, 0.98, z)) for p in q]
            for i in range(k):
                j = (i + 1) % k
                f = [lo[i], lo[j], hi[j], hi[i]]
                w = q[i] / np.linalg.norm(q[i]) * 0.5, q[j] / np.linalg.norm(q[j]) * 0.5
                mb.face(f, [mb.co[v][:2] for v in f], "IW_Nature_Stone", [(*w[0], 0.85), (*w[1], 0.85), (*w[1], 0.85), (*w[0], 0.85)])
        mb.face([mb.v(at(p, 0.98, z)) for p in q], [(c[0] + p[0], c[1] + p[1]) for p in q], "IW_Nature_Stone", (0, 0, 1))
        return c, rad, None
    rings = [(1.03, Z_GROUND - 0.012), (0.99, z - 0.006), (0.88, z + 0.001)]
    ids = [[mb.v(at(p, f, h)) for p in q] for f, h in rings]
    e = q / np.linalg.norm(q, axis=1, keepdims=True)
    nor = [[(p[0] * 0.8, p[1] * 0.8, 0.6) for p in e], [(p[0] * 0.45, p[1] * 0.45, 0.89) for p in e], [(p[0] * 0.06, p[1] * 0.06, 0.998) for p in e]]
    m = mb.v((c[0], c[1], z - 0.001))
    for g in range(2):
        for i in range(k):
            j = (i + 1) % k
            f = [ids[g][i], ids[g][j], ids[g + 1][j], ids[g + 1][i]]
            mb.face(f, [mb.co[v][:2] for v in f], "IW_Nature_Stone", [nor[g][i], nor[g][j], nor[g + 1][j], nor[g + 1][i]])
    for i in range(k):
        j = (i + 1) % k
        f = [ids[2][i], ids[2][j], m]
        mb.face(f, [mb.co[v][:2] for v in f], "IW_Nature_Stone", [nor[2][i], nor[2][j], (0, 0, 1)])
    return c, rad, q


def _stone_ring(mb, c, rad, q):
    """soil and moss that have crept to the stone"""
    k = len(q)
    o = np.array(c)
    grown = [0.97 - 0.26 * max(0.0, float(fb(*(o + p * 2), 0.30, 85, 2)) - 0.52) / 0.48 for p in q]                                                 # here and there earth and moss have grown over its rim
    a = [mb.v((*(o + p * f), Z_GROUND + 0.007 + 0.014 * (0.97 - f) / 0.26)) for p, f in zip(q, grown)]
    out = np.array([p * (1 + (0.05 + 0.17 * fb(*(o + p * 1.4), 0.35, 75, 2)) / rad) for p in q])
    b = [mb.v((*(o + p), Z_GROUND + 0.002)) for p in out]
    g = np.clip((fb(o[0] + q[:, 0], o[1] + q[:, 1], 0.9, 76) - 0.35) * 2.2, 0, 1)
    for i in range(k):
        j = (i + 1) % k
        f = [a[i], b[i], b[j], a[j]]
        mb.face(f, [mb.co[v][:2] for v in f], EDGE, [(0, 0, 1)] * 4, [(1 - g[i], .75, 1, veil(1.0)), (1 - g[i], .85, 1, veil(-0.1)), (1 - g[j], .85, 1, veil(-0.1)), (1 - g[j], .75, 1, veil(1.0))])


# ---------------------------------------------------------------- Streets_Edges

class Sheets:
    """thin layers as arrays, one mesh per 60 m cell and material: 100,000 faces in a list of tuples took 4 GB"""

    def __init__(self):
        self.parts = {}                                                          # (material, cell east, cell north) -> [(co, triangles, normals, colours)]
        self.n = {}

    def add(self, mat, key, co, tri, nor, col, name, m2):
        self.parts.setdefault((mat, *key), []).append((co, tri, nor, col))
        self.n[name] = self.n.get(name, 0) + len(tri)
        self.n[name + " m2"] = round(self.n.get(name + " m2", 0) + m2, 1)

    def objects(self, name):
        """-> Blender objects <name>[_layer]_decal_cXX_ZZ; the layers lie over each other, so each has a light page of its own"""
        import bpy
        import nature_lib as NL
        layer = {EDGE: "", GRAVEL: "_gravel", LITTER: "_litter"}
        out = []
        for (mat, i, j), ps in sorted(self.parts.items()):
            off = np.cumsum([0] + [len(q[0]) for q in ps])
            co, nor, col = (np.concatenate([q[k] for q in ps]).astype(np.float32) for k in (0, 2, 3))
            tri = np.concatenate([q[1] + o for q, o in zip(ps, off)]).astype(np.int32)
            n = "%s%s_decal_c%02d_%02d" % (name, layer[mat], i, j)
            me = bpy.data.meshes.new(n)
            me.vertices.add(len(co)); me.loops.add(tri.size); me.polygons.add(len(tri))
            me.vertices.foreach_set("co", co.ravel())
            me.loops.foreach_set("vertex_index", tri.ravel())
            me.polygons.foreach_set("loop_start", np.arange(0, tri.size, 3, dtype=np.int32))
            me.polygons.foreach_set("use_smooth", np.ones(len(tri), bool))
            me.materials.append(NL.material(mat))
            me.uv_layers.new(name="UVMap", do_init=False).data.foreach_set("uv", co[tri.ravel(), :2].ravel())
            me.update(calc_edges=True)
            me.normals_split_custom_set(nor[tri.ravel()])
            me.color_attributes.new("Col", "BYTE_COLOR", "CORNER").data.foreach_set("color_srgb", col[tri.ravel()].ravel())
            ob = bpy.data.objects.new(n, me)
            bpy.context.scene.collection.objects.link(ob)
            out.append(ob)
        return out


def _mesh(out, key, w, X, Y, cover, marks, mat, cell, lift, heap, keep, name):
    """cells of the plan where a layer lies: cover at the corners of the grid X, Y. A cell over a step takes the lower ground (what is on the kerb side runs under the kerb).
    w: hi, lo = highest and lowest ground round every corner and inside every cell"""
    cover = np.clip(cover, -1, 1.5)
    brink = np.minimum(cover, w["brink"])                                           # over a drop a layer thins out before the edge; at its foot it lies against the step
    c4 = np.where(w["step"], *(np.stack([c[:-1, :-1], c[:-1, 1:], c[1:, 1:], c[1:, :-1]]) for c in (cover, brink)))
    use = (c4.max(0) > 0.04) & keep
    if not use.any():
        return
    dz = heap * np.clip(cover * 1.25 - 0.35, 0, 1) ** 1.5 * (0.6 + 0.8 * fb(X, Y, 0.45, 81, 2))
    gy, gx = np.gradient(dz, cell)
    nor = swell(X, Y) + np.stack([-gx, -gy, 0 * gx], -1)
    nor /= np.linalg.norm(nor, axis=-1, keepdims=True)
    js, is_ = np.nonzero(use)
    nx = X.shape[1]
    low = w["step"][js, is_]
    at = np.stack([js * nx + is_, js * nx + is_ + 1, (js + 1) * nx + is_ + 1, (js + 1) * nx + is_], -1)
    z = np.where(low[:, None], w["low"][js, is_][:, None], w["corner"].ravel()[at])
    thick = c4[:, js, is_]
    other = thick[0] + thick[2] < thick[1] + thick[3]                              # split along the thicker diagonal: rounder edges
    q = np.where(other[:, None, None], np.array([[0, 1, 3], [1, 2, 3]])[None], np.array([[0, 1, 2], [0, 2, 3]])[None]).reshape(-1, 3)
    f = np.repeat(np.arange(len(js)), 2)
    ok = thick.T[f[:, None], q].max(1) > 0.04
    f, q = f[ok], q[ok]
    pts, zs = at[f[:, None], q].ravel(), z[f[:, None], q].ravel()
    code, back = np.unique(np.stack([pts, np.round(zs * 1000).astype(np.int64), np.repeat(low[f], 3)], -1), axis=0, return_inverse=True)
    v, h = code[:, 0], code[:, 1] / 1000.0
    col = _cols(marks.reshape(-1, 3)[v], np.where(code[:, 2] > 0, cover.ravel()[v], brink.ravel()[v]))
    co = np.stack([X.ravel()[v], Y.ravel()[v], h + lift + dz.ravel()[v] + np.where(h < -0.05, 0.004, 0)], -1)
    out.add(mat, key, co, back.reshape(-1, 3), nor.reshape(-1, 3)[v], col, name, float(np.clip(c4, 0, 1).mean(0)[use].sum()) * cell * cell)


FINE = 5.6                                                                       # m from the walk routes: cells of 0.1875 m, further away 0.375 m
FAR = 34.0


def films(lay, closed=None):
    """-> Sheets. closed: cells of the plan (0.0625 m) that a crack leaves open and soil must fill (streets_edges.cracks). Works through the town in cells of 60 m (memory)"""
    _lib()
    import wlib
    from scipy import ndimage as ndi
    t = T.town(lay)
    rest = EL.settle(t)
    heavy = EL.field(t, rest, 1.3).astype(np.float32)
    del rest
    walk = T.far(T.half(t.route), 2)
    out = Sheets()
    for ci in range(int((T.X0 - wlib.CELL_ORIGIN[0]) // 60), int((T.X0 + T.NX * T.RES - wlib.CELL_ORIGIN[0]) // 60) + 1):
        for cj in range(int((T.Z0 - wlib.CELL_ORIGIN[1]) // 60), int((T.Z0 + T.NZ * T.RES - wlib.CELL_ORIGIN[1]) // 60) + 1):
            x0, y0 = wlib.CELL_ORIGIN[0] + 60 * ci, wlib.CELL_ORIGIN[1] + 60 * cj
            # window in cells of the plan, a multiple of 12 (0.75 m) from the corner of the plan, 4 m wider than the cell
            i0, i1 = (int(np.floor((x0 + a - T.X0) / T.RES / 12)) * 12 for a in (-4, 64.8))
            j0, j1 = (int(np.floor((y0 + a - T.Z0) / T.RES / 12)) * 12 for a in (-4, 64.8))
            i0, j0, i1, j1 = max(i0, 0), max(j0, 0), min(i1, T.NX - 12), min(j1, T.NZ - 12)
            if i1 - i0 < 24 or j1 - j0 < 24:
                continue
            box = (slice(j0, j1 + 6), slice(i0, i1 + 6))
            half = (slice(j0 // 2, (j1 + 6) // 2), slice(i0 // 2, (i1 + 6) // 2))
            if not t.core[box].any() or walk[half].min() > FAR:
                continue
            _films_cell(out, (ci, cj), (x0, y0), t, walk[half], heavy[half], closed[box] if closed is not None else None, box, i0, j0, i1, j1, ndi)
    out.foot = Sheets()                                                          # over the films, so on a light page of its own
    stats = {}
    EF.feet(t, out.foot, damp_at(t), EDGE, veil, fb, ramp, wlib.CELL_ORIGIN, stats)
    out.n["foot"] = stats
    return out


def damp_at(t):
    """function (x, y) -> 0..1: walls all round, hours without sun; as the films take it"""
    from scipy import ndimage as ndi
    solid = (t.shut & ~t.prop) | t.house
    a = 1.2 * ndi.uniform_filter(solid[::4, ::4].astype(np.float32), 13) + 1.5 * (ndi.gaussian_filter(T.shaded(t.house, solid), 1.2) - 0.42)

    def f(x, y):
        j, i = T.at(x, y)
        return np.clip(a[np.minimum(j // 4, a.shape[0] - 1), np.minimum(i // 4, a.shape[1] - 1)] + 0.5 * (fb(x, y, 7.0, 93) - 0.5) + 0.22, 0, 1)
    return f


def _films_cell(out, key, corner, t, walk, heavy, closed, box, i0, j0, i1, j1, ndi):
    kind_, house, shut, paint, core_, swept = t.kind[box], t.house[box], t.shut[box], t.paint[box], t.core[box], t.swept[box]
    kept = T.far(t.mark[box] | (t.kerb[box] & ~shut))                             # edge lines, tactile paving, kerbs: they stay bright everywhere
    solid = (shut & ~t.prop[box]) | house
    hf = np.where(np.isfinite(t.h[box]), t.h[box], -0.076)
    hard = np.isin(kind_, (T.ROAD, T.PAVE, T.LID))
    wall = T.far(solid)
    soft = T.far(np.isin(kind_, (T.SOFT, T.PLATE)) & ~house)
    eaves = T.far(house)
    inside = T.far(hard | (kind_ == T.PLATE))                                    # how far into a soft lot
    kerb = T.far(ndi.maximum_filter(hf, size=5) - hf > 0.05)                      # the lower side of a step
    drop = T.far(hf - ndi.minimum_filter(hf, size=3) > 0.028)                     # the upper side of a step
    lane = T.far(~np.isin(kind_, (T.ROAD, T.LID)))
    shade = ndi.uniform_filter(solid[::4, ::4].astype(np.float32), 13)            # walls all round: damp
    north = ndi.gaussian_filter(T.shaded(house, solid), 1.2)                      # hours without sun
    yard = ndi.grey_dilation(np.where(kind_ == T.SOFT, t.use[box], 0)[::2, ::2], size=(7, 7))
    crack = T.far(closed) if closed is not None and closed.any() else None
    top = ndi.maximum_filter(hf, size=2)                                          # the highest of the four cells that touch a corner
    for cell in (0.1875, 0.375):
        k = int(round(cell / T.RES))
        jj, ii = np.arange(0, j1 - j0 + 1, k), np.arange(0, i1 - i0 + 1, k)
        X, Y = np.meshgrid(T.X0 + (i0 + ii) * T.RES, T.Z0 + (j0 + jj) * T.RES)
        g = np.ix_(jj, ii)

        def s(a, f=1):
            return a[np.ix_(np.minimum(jj // f, a.shape[0] - 1), np.minimum(ii // f, a.shape[1] - 1))]
        d_wall, d_walk, d_soft, d_in, d_kerb, d_lane, d_kept, tidy = s(wall), s(walk, 2), s(soft), s(inside), s(kerb), s(lane), s(kept), s(swept)
        kind = kind_[g]
        # fine or coarse by blocks of 0.375 m, so that the two grids fill the plan without a gap
        r = 0.375 / cell
        a, b = np.arange(len(jj) - 1) // int(r) * int(r), np.arange(len(ii) - 1) // int(r) * int(r)
        mid = d_walk[np.ix_(a, b)]
        reach = (mid < FINE) if cell < 0.2 else (mid >= FINE) & (mid < FAR)
        mx, my = X[:-1, :-1] + cell / 2, Y[:-1, :-1] + cell / 2
        reach &= (mx >= corner[0]) & (mx < corner[0] + 60) & (my >= corner[1]) & (my < corner[1] + 60)
        body = house[g]
        body = body[:-1, :-1] & body[1:, 1:] & body[:-1, 1:] & body[1:, :-1]
        core = core_[g]
        keep = reach & ~body & core[:-1, :-1] & core[1:, 1:]
        if not keep.any():
            continue
        n = (len(jj) - 1, len(ii) - 1)
        w = np.lib.stride_tricks.sliding_window_view(np.pad(hf, 1, mode="edge"), (k + 2, k + 2))[jj[:-1]][:, ii[:-1]].reshape(*n, -1)
        lo = np.partition(w, w.shape[-1] // 16, -1)[..., w.shape[-1] // 16]
        z = {"low": lo, "step": w.max(-1) - lo > 0.028, "corner": s(top), "brink": (s(drop) - 0.05) / cell}
        del w
        n1, n2, n3 = fb(X, Y, 0.62, 91), fb(X, Y, 2.6, 92), fb(X, Y, 7.0, 93)
        damp = np.clip(1.2 * s(shade, 4) + 1.5 * (s(north, 4) - 0.42) + 0.5 * (n3 - 0.5) + 0.22 * (1 - ramp(0, 0.3, np.minimum(d_wall, d_kerb))), 0, 1)
        firm = np.isin(kind, (T.ROAD, T.PAVE, T.LID))
        # -- soil and moss: washed over the borders, blown against walls and kerbs; never as wide for two metres
        w = 0.03 + 0.62 * np.clip(n1 * 1.5 - 0.28, 0, 1) ** 1.6 * (0.35 + 1.1 * n2)
        gone = 1.3 * (1 - ramp(0.36, 0.52, n1 + 0.35 * (n2 - 0.5)))                  # on paving half of the length has none at all
        thin = 0.25                                                                 # and nowhere a hand's length more: this is a kept Japanese street
        w = np.where(firm, np.minimum(w, thin), w)

        def fall(d, w):                                                            # 0 at the distance w; never steeper than the grid can draw, or the edge follows the triangles
            return (w - d) / np.maximum(w, cell)
        border = np.where(firm, fall(d_soft, w), fall(np.maximum(d_in - 0.05, 0), 0.4 * w + 0.03)) + 0.12
        border = np.where(d_in > 0.5, -1, border)
        w = 0.02 + 0.30 * np.clip(n1 * 1.6 - 0.35, 0, 1) * (0.3 + 1.2 * n2) * (1 + 1.1 * damp)
        w = np.where(firm, np.minimum(w, thin), w)
        foot = fall(np.maximum(d_wall - 0.05, 0), w) + 0.05
        w = 0.02 + 0.26 * np.clip(n2 * 1.8 - 0.55 + 0.4 * damp, 0, 1) * (0.4 + n1)
        gut = np.where(firm, fall(np.maximum(d_kerb - 0.03, 0), np.minimum(w, 0.14)) - 0.15, -1)
        cover = np.maximum.reduce([border, np.where(firm, -1, foot), gut])          # against the wall itself lies the fillet of earth_foot.py
        cover -= 0.9 * (1 - ramp(0.35, 1.0, d_walk)) + 1.2 * ramp(0.25, 0.7, np.where(np.isin(kind, (T.ROAD, T.LID)), d_lane, 0)) * (d_wall > 0.3)
        cover -= 0.8 * paint[g] + 0.55 * (kind == T.LID) * (1 - ramp(0.55, 0.75, n1)) + 0.5 * (kind == T.STONE)
        cover = np.where(n3 < 0.30, cover - 0.35, cover)                       # whole stretches somebody keeps clean
        clean = 1.6 * (1 - ramp(0.02, 0.02 + 0.6 * cell, d_kept))
        cover -= np.where(firm, gone, 0) + clean + np.where(tidy == 2, 1.1, np.where(tidy == 1, 0.6, 0))
        if crack is not None:
            cover = np.maximum(cover, 1.25 - s(crack) / max(0.16, 0.7 * cell))
        moss = np.clip(ramp(0.30, 0.62, damp + 0.5 * (n2 - 0.5)) * ramp(0.25, 0.6, n1) * 1.1, 0, 1) * np.where(tidy > 0, 0.25, np.where(firm, 0.35, 1))
        marks = np.stack([moss, 0.45 * damp, 0.25 * (1 - moss) * n2], -1)
        u = s(yard, 2)
        stony = np.clip(np.where(u == 1, (n2 - 0.46) * 14, np.where(u == 2, (n3 - 0.55) * 20, -1.0)), -1, 1.5)       # yards and gardens: gravel here, soil there
        _mesh(out, key, z, X, Y, np.minimum(cover, 0.9 - stony), marks, EDGE, cell, 0.005, 0.014, keep, "soil")
        # -- under the eaves of a house: a hand's row of gravel where the rain drips (until round 2 a dotted line of stones along the rim of every lawn)
        band = np.where((u > 0) & (u < 3) & (kind == T.SOFT) & (n3 > 0.42), 1.25 - np.maximum(s(eaves) - 0.30 - 0.12 * n1, 0) / max(0.18, cell), -1)
        # -- before a shop fine gravel where the rain drips from the eaves, trodden earth between: raked, no leaf lies there long
        rain = np.where((tidy == 2) & ~firm, 1.1 - np.maximum(d_wall - 0.16 - 0.10 * n1, 0) / max(0.16, 0.8 * cell) - 0.5 * (n2 < 0.36), -1)
        band = np.maximum(band, np.minimum(rain, 1.1))
        _mesh(out, key, z, X, Y, np.maximum(band, np.minimum(cover, 0.6 + stony)), marks * (0.3, 0.7, 1.0), GRAVEL, cell, 0.007, 0.012, keep, "gravel")
        # -- leaves, where many lie: the layer under them
        f = s(heavy, 2)
        straw = np.clip(ramp(0.45, 0.65, n2) * 0.5, 0, 1)
        bed = np.minimum((f - 24) / 55 - 0.5 * (n1 - 0.5), 1.05)
        bed = np.where(firm, np.where((kind == T.LID) | (np.minimum(d_wall, d_kerb) < 0.30), np.minimum(bed, (thin - 0.04 - np.maximum(d_wall - 0.05, 0)) / max(thin, cell)) - 0.6 * gone - 0.25, -1), bed) - clean - np.where(tidy > 0, 1.2, 0) - np.where(np.isin(kind, (T.ROAD, T.LID)), 0.8, 0)
        _mesh(out, key, z, X, Y, bed, np.stack([straw, 0.45 * damp, 0 * damp], -1), LITTER, cell, 0.009, 0.028, keep, "litter")


# ---------------------------------------------------------------- Nature_LeafLitter

C = None
LONG = {"zel": 0.064, "cher": 0.085, "cam": 0.080, "oak": 0.092, "shii": 0.072, "crape": 0.046, "bamboo": 0.105, "petal": 0.030}


def _rect(name):
    global C
    C = C or A.load_cells("EarthBits")
    return C[name]


def leaf(mb, p, name, r, length, wide, order, lod, dark):
    """a dry leaf: folded along the midrib, curled along its length, lying on its tips or on its back. lod 0: 8 or 12 triangles, 1: a curled strip of 4, 2: a flat piece of 2"""
    u0, v0, u1, v1 = _rect(name).rect
    turn = r.uniform(0, 2 * math.pi)
    d, n = np.array((math.cos(turn), math.sin(turn), 0.0)), np.array((-math.sin(turn), math.cos(turn), 0.0))
    up = np.array((0.0, 0.0, 1.0))
    petal = name.startswith("petal")
    curl = r.gauss(0, 1.0) * (0.5 if name.startswith("bamboo") else 1.15)              # radians from base to tip
    fold = abs(r.gauss(0.15, 0.40)) * (1 if curl > 0 else 0.6)
    tilt, roll = r.gauss(0, 0.10 + 0.16 * min(order, 4)), r.gauss(0, 0.12 + 0.16 * min(order, 4))
    na = 1 if lod == 2 else (3 if length > 0.06 and not petal and not lod else 2)
    if lod == 2:
        curl, fold = 0, 0
    s = np.linspace(-0.5, 0.5, na + 1)
    if na == 1:
        P = [(-0.5 * length, 0.0), (0.5 * length, 0.0)]
    else:
        ang = curl * s
        x = np.concatenate([[0], np.cumsum(np.cos((ang[1:] + ang[:-1]) / 2) / na)]) - 0.5
        z = np.concatenate([[0], np.cumsum(np.sin((ang[1:] + ang[:-1]) / 2) / na)])
        P = list(zip(x * length, z * length))
    half = wide * length / 2
    vs = (-1, 1) if lod or petal else (-1, 0, 1)
    pts = np.zeros((na + 1, len(vs), 3))
    for i, (x, z) in enumerate(P):
        for j, q in enumerate(vs):
            y, e = q * half * math.cos(fold), abs(q) * half * math.sin(fold)
            pts[i, j] = d * (x + 0.0) + n * (y + x * math.sin(roll) * 0.0) + up * (z + e + y * math.sin(roll) + x * math.sin(tilt))
    pts[..., 2] -= pts[..., 2].min()
    base = 0.0035 + 0.0065 * min(order, 6)
    pts += np.array((p[0], p[1], p[2] + base))
    du, dv = np.gradient(pts, axis=0), np.gradient(pts, axis=1)
    N = np.cross(du, dv)
    N *= np.sign(N[..., 2:3] + 1e-9)
    N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9
    N = N * 0.6 + up * 0.4
    a = r.random()
    ids = [[mb.v(q) for q in row] for row in pts]
    flip = r.random() < 0.5
    for i in range(na):
        for j in range(len(vs) - 1):
            k = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            uv, col, nn = [], [], []
            for e, f in k:
                v = f / (len(vs) - 1)
                uv.append((1 + u0 + (u1 - u0) * e / na, v0 + (v1 - v0) * (1 - v if flip else v)))
                h = pts[e, f, 2] - p[2] - base
                o = min(1.0, (0.70 + 14 * h) * (1 - 0.30 * dark) + 0.10 * order)
                col.append((max(0.25, o), 1.0, 1.0, a))
                nn.append(tuple(N[e, f] / np.linalg.norm(N[e, f])))
            mb.face([ids[e][f] for e, f in k], uv, BITS, nn, col)


def stick(mb, p, name, r, length, rad, lod, bent=0.25, sides=3):
    """twig, straw or needle: a thin three-sided tube of one to three pieces"""
    u0, v0, u1, v1 = _rect(name).rect
    turn, m = r.uniform(0, 6.283), 1 if lod or length < 0.05 else 3 if length > 0.12 else 2
    q = [np.array((p[0], p[1], p[2] + rad + 0.002))]
    for i in range(m):
        q.append(q[-1] + np.array((math.cos(turn), math.sin(turn), 0)) * length / m)
        turn += r.gauss(0, bent)
    q = np.array(q) - np.array((math.cos(turn), math.sin(turn), 0)) * length / 2
    q[:, 2] += [r.uniform(0, 0.006) for _ in q]
    rings, a, vv = [], r.random(), r.uniform(0, 0.7)
    for i, c in enumerate(q):
        t = q[min(i + 1, m)] - q[max(i - 1, 0)]
        t = t / np.linalg.norm(t)
        side = np.array((-t[1], t[0], 0.0))
        ra = rad * (1 - 0.45 * i / m)
        rings.append([(mb.v(c + (side * math.cos(w) + np.array((0, 0, 1.0)) * math.sin(w)) * ra), side * math.cos(w) + np.array((0, 0, 1.0)) * math.sin(w)) for w in (math.pi * (0.0 + k / (sides - 1)) for k in range(sides))])
    for i in range(m):
        for k in range(sides - 1):
            f = [rings[i][k], rings[i][k + 1], rings[i + 1][k + 1], rings[i + 1][k]]
            f = f[::-1]
            e = [(i + 1, k), (i + 1, k + 1), (i, k + 1), (i, k)]
            mb.face([w[0] for w in f], [(1 + u0 + (u1 - u0) * min(1, x / m * min(1, length / 0.25) + 0.0), v0 + (v1 - v0) * (vv + 0.3 * y / (sides - 1))) for x, y in e], BITS,
                    [tuple(w[1]) for w in f], [(0.55 + 0.45 * y % 2, 1, 1, a) for x, y in e])


def lump(mb, p, name, r, size, flat=0.6, sides=5, third=None):
    """stone, clod, acorn: half of a rough ball in the ground"""
    u0, v0, u1, v1 = _rect(name).rect
    if third is not None:
        u0, u1 = u0 + (u1 - u0) * third / 3, u0 + (u1 - u0) * (third + 1) / 3
    turn = r.uniform(0, 6.28)
    sq = r.uniform(0.6, 1.0)
    ct, st = math.cos(turn), math.sin(turn)

    def at(a, f, h):
        x, y = math.cos(a) * f * size, math.sin(a) * f * size * sq
        return (p[0] + x * ct - y * st, p[1] + x * st + y * ct, p[2] + h * size * flat)
    lo = [(2 * math.pi * k / sides + r.uniform(-0.25, 0.25), r.uniform(0.85, 1.1)) for k in range(sides)]
    A0, A1 = [at(a, f, -0.12) for a, f in lo], [at(a, f * 0.62, r.uniform(0.75, 1.05)) for a, f in lo]
    ids0, ids1 = [mb.v(q) for q in A0], [mb.v(q) for q in A1]
    c = np.array(p)
    a = r.random()

    def nn(q, w):
        v = np.array(q) - c
        v = v / (np.linalg.norm(v) + 1e-9) * (1 - w) + np.array((0, 0, w))
        return tuple(v / np.linalg.norm(v))

    def uv(k, y):
        return 1 + u0 + (u1 - u0) * (0.08 + 0.84 * abs((k / sides * 2 + 1) % 2 - 1)), v0 + (v1 - v0) * y
    for k in range(sides):
        j = (k + 1) % sides
        mb.face([ids0[k], ids0[j], ids1[j], ids1[k]], [uv(k, 0.05), uv(k + 1, 0.05), uv(k + 1, 0.6), uv(k, 0.6)], BITS, [nn(A0[k], 0.1), nn(A0[j], 0.1), nn(A1[j], 0.6), nn(A1[k], 0.6)],
                [(0.4, 1, 1, a), (0.4, 1, 1, a), (1, 1, 1, a), (1, 1, 1, a)])
    mb.face(ids1, [uv(k, 0.6 + 0.35 * (k % 2)) for k in range(sides)], BITS, [nn(q, 0.8) for q in A1], [(1, 1, 1, a)] * sides)


def shell(mb, p, r):
    """what a cicada leaves behind: a split back, a round head with two eyes, six bent legs. 30 mm"""
    u0, v0, u1, v1 = _rect("husk").rect
    turn, roll = r.uniform(0, 6.28), r.gauss(0, 0.5)
    ct, st = math.cos(turn), math.sin(turn)
    a = r.random()

    def put(x, y, z):
        y, z = y * math.cos(roll) - z * math.sin(roll), y * math.sin(roll) + z * math.cos(roll)
        return (p[0] + x * ct - y * st, p[1] + x * st + y * ct, p[2] + 0.0065 + z)
    prof = ((-0.015, 0.0008, 0.0), (-0.011, 0.0042, -0.0002), (-0.004, 0.0060, 0.0004), (0.004, 0.0062, 0.0010), (0.009, 0.0052, 0.0006), (0.0135, 0.0036, -0.0004), (0.0150, 0.0012, -0.0008))
    sides = 6
    rows, co = [], []
    for i, (x, rad, z) in enumerate(prof):
        ring = []
        for k in range(sides):
            w = 2 * math.pi * k / sides + math.pi / 2
            f = 0.62 if k == 0 and 2 <= i <= 4 else 1.0                                        # the split along the back
            ring.append(put(x, math.cos(w) * rad * 1.08, z + math.sin(w) * rad * f))
        rows.append([mb.v(q) for q in ring])
        co.append(ring)
    mid = [np.mean(c, 0) for c in co]
    for i in range(len(prof) - 1):
        for k in range(sides):
            j = (k + 1) % sides
            f = [(i, k), (i + 1, k), (i + 1, j), (i, j)]
            nn = []
            for x, y in f:
                q = np.array(co[x][y]) - mid[x]
                nn.append(tuple(q / (np.linalg.norm(q) + 1e-9)))
            mb.face([rows[x][y] for x, y in f], [(1 + u0 + (u1 - u0) * (0.05 + 0.9 * x / 6), v0 + (v1 - v0) * (0.1 + 0.8 * abs(((k + (y != k)) / sides * 2) % 2 - 1))) for x, y in f], BITS, nn,
                    [(0.9 if co[x][y][2] > mid[x][2] else 0.5, 1, 1, a) for x, y in f])
    for sd in (-1, 1):
        for x, out, back in ((0.0095, 0.0085, 0.006), (0.003, 0.0095, -0.002), (-0.001, 0.0100, -0.008)):
            q = [put(x, sd * 0.004, -0.003), put(x + back * 0.4, sd * out, -0.0005), put(x + back, sd * (out + 0.003), -0.0060)]
            ids = [mb.v(z) for z in q] + [mb.v((z[0] + 0.0009 * ct, z[1] + 0.0009 * st, z[2] + 0.0009)) for z in q]
            for i in range(2):
                mb.face([ids[i], ids[i + 1], ids[i + 4], ids[i + 3]], [(1 + u0 + 0.02 + 0.01 * k, v0 + 0.01) for k in range(4)], BITS, (0, 0, 1), (0.8, 1, 1, a))


def _choose(t, plan, rest):
    """the pieces that become geometry: near where one can walk, the top ones of a pile"""
    x, y, k, o = rest["x"], rest["y"], rest["kind"], rest["order"].astype(int)
    d = np.minimum(plan("walk", x, y), plan("hard", x, y) + 2.5)
    h = np.sin(x * 917.3 + y * 531.7) * 43758.5453
    h -= np.floor(h)
    top = o >= 0
    # how many of the pile lie above this one is not known here: thin out by weight of the pile instead
    most = np.where(d < 4, 62.0, np.where(d < 7, 34.0, 16.0))
    keep = h < np.minimum(1, most / np.maximum(rest["heavy"], 1))
    keep &= (d < 9.5) & top
    keep &= ~((k == EL.K["straw"]) & (h > 0.35)) & ~((k == EL.K["needle"]) & (h > 0.5))
    return keep


def _dress(t, plan, lay):
    """stones on trodden ground, clods in the plots, acorns, cicada shells: (x, y, z, kind)"""
    rng = np.random.default_rng(11)
    out = []
    k2 = t.kind[::4, ::4]
    use = t.use[::4, ::4]
    free = ~(t.shut | t.house)[::4, ::4] & t.core[::4, ::4]
    jj, ii = np.nonzero(((k2 == T.SOFT) | (k2 == T.PLATE)) & free)
    X, Y = T.X0 + (ii + rng.random(len(ii))) * 0.25, T.Z0 + (jj + rng.random(len(jj))) * 0.25
    near = np.minimum(plan("walk", X, Y), plan("hard", X, Y) + 2.0)
    n = fb(X, Y, 1.4, 101)
    edge = plan("hard", X, Y)
    u = use[jj, ii]
    rate = np.select([u == 1, u == 3, u == 4, u == 2], [0.9, 0.9, 0.35, 0.10], 0.45) * ramp(0.40, 0.75, n) * (near < 7.5) * (1 + np.where(u == 1, 1.9, 0.8) * (edge < 0.4))
    hit = rng.random(len(X)) < rate * 0.42
    for x, y, q in zip(X[hit], Y[hit], u[hit]):
        out.append((x, y, "clod" if q == 3 else "stone"))
    sp = {"cherry": 5, "street_tree": 4, "ginkgo": 3, "broadleaf": 3, "garden_tree": 4, "crape_myrtle": 2, "weeping_willow": 2}
    for v in lay["vegetation"]:
        c = sp.get(v["kind"], 0)
        for _ in range(int(rng.poisson(c)) if c else 0):
            a, q = rng.uniform(0, 6.283), 0.22 + 1.1 * rng.random() ** 1.7
            out.append((v["pos"][0] + math.cos(a) * q, v["pos"][1] + math.sin(a) * q, "husk"))
    return out


def join(cells, least=160, wide=23.0, few=40):
    """squares with little in them go to a neighbour until each group has `least` near triangles or would be wider than `wide` m: every mesh costs a draw and its lines in the scene file.
    What then still has fewer than `few` goes to the nearest group, or, alone on its street, is left out"""
    box = {}
    for k, ms in list(cells.items()):
        if not any(m.faces for m in ms) or not ms[0].faces:
            del cells[k]
            continue
        c = np.array(ms[0].co)[:, :2]
        box[k] = np.concatenate([c.min(0), c.max(0)])

    def union(a, b):
        return np.concatenate([np.minimum(a[:2], b[:2]), np.maximum(a[2:], b[2:])])

    def size(b):
        return float(np.hypot(*(b[2:] - b[:2])))
    n = {k: ms[0].tris() for k, ms in cells.items()}
    done = set()
    while True:
        rest = [k for k in n if k not in done]
        if not rest:
            break
        k = min(rest, key=lambda q: (n[q], q))
        if n[k] >= least:
            break
        limit = wide if n[k] >= few else 1.5 * wide
        near = [(size(union(box[k], box[q])), q) for q in n if q != k]
        d, q = min(near)
        if d > limit:
            done.add(k)
            if n[k] < few:
                del cells[k], box[k], n[k]
            continue
        for a, b in zip(cells[q], cells.pop(k)):
            a.extend(b)
        box[q] = union(box[q], box.pop(k))
        n[q] += n.pop(k)
        done.discard(q)
    return cells


def litter(lay):
    import nature_lib as NL
    import wlib
    t = T.town(lay)
    plan = Plan(t)
    rest = EL.settle(t)
    keep = _choose(t, plan, rest)
    cells = {}

    def mb_of(x, y, lod):
        key = int((x - T.X0) // CELL), int((y - T.Z0) // CELL)
        return cells.setdefault(key, [NL.MB(), NL.MB(), NL.MB()])[lod]
    n = {}
    far = plan("walk", rest["x"], rest["y"])
    for q in np.flatnonzero(keep):
        x, y, z, k, o, hv = (float(rest[c][q]) for c in ("x", "y", "z", "kind", "order", "heavy"))
        name, fresh = EL.KINDS[int(k)], bool(rest["fresh"][q])
        n[name] = n.get(name, 0) + 1
        fine = 0 if far[q] < 3.5 else 1 if far[q] < 14 else 2                      # who walks by sees the curl, from the lane one sees that it lies there
        lot = random.Random("bit:%.3f:%.3f" % (x, y)).random()
        for lod in range(3):
            if lot > ((1, 0.62, 0.28) if name in LONG and name != "petal" else (1, 0.22, 0.05))[lod]:
                break
            mb, rr = mb_of(x, y, lod), random.Random("leaf:%.3f:%.3f" % (x, y))
            grow = (1, 1.27, 1.85)[lod]
            if name in LONG:
                j = rr.choices(range(8), (1.0, 1.0, 1.1, 1.1, 0.9, 0.6, 0.65, 0.35) if fresh else (1.3, 1.3, 1.1, 1.1, 1.2, 1.2, 0.35, 0.10))[0]
                c = _rect("%s%d" % (name, j)).size
                leaf(mb, (x, y, z), "%s%d" % (name, j), rr, LONG[name] * rr.uniform(0.72, 1.15) * grow, c[1] / c[0], int(o), fine if lod == 0 else 2, min(1.0, hv / 90))
            elif name == "straw":
                stick(mb, (x, y, z), "straw", rr, rr.uniform(0.05, 0.19) * grow, rr.uniform(0.0011, 0.0020) * grow, lod + fine, 0.18)
            elif name == "needle":
                stick(mb, (x, y, z), "nut", rr, rr.uniform(0.07, 0.11) * grow, 0.0009 * grow, 1, 0.1)
            else:
                stick(mb, (x, y, z), "twig" if rr.random() < 0.6 else "twig_pale", rr, rr.uniform(0.06, 0.30) * grow, rr.uniform(0.0016, 0.0042) * grow, lod + fine, 0.32)
    import nature_ground as NG
    for lot in lay["lots"]:
        if lot["use"] != "vegetable_plot" or lot["id"] in NG.RESERVED:
            continue
        for a, b, e in NG.ridge_lines([tuple(p[:2]) for p in lot["outline"]]):
            if not mulched(lot["id"], e):
                continue
            a, b, r = np.array(a), np.array(b), random.Random("mulch:%.2f:%.2f" % a)
            L = float(np.hypot(*(b - a)))
            f = (b - a) / L
            if min(plan("walk", *a), plan("walk", *b), plan("walk", *((a + b) / 2))) > 12:
                continue
            for _ in range(int(L * 34)):
                q, w = r.uniform(0.1, L - 0.1), r.gauss(0, 0.13)
                if abs(w) > 0.30:
                    continue
                p = a + f * q + np.array((-f[1], f[0])) * w
                z = Z_GROUND + float(np.interp(abs(w), (0, 0.07, 0.17, 0.27, 0.36), (0.180, 0.180, 0.155, 0.075, 0.0))) + 0.012 + 0.012 * r.random()
                n["mulch"] = n.get("mulch", 0) + 1
                for lod in range(2):
                    if lod == 0 or r.random() < 0.25:
                        stick(mb_of(p[0], p[1], lod), (p[0], p[1], z), "straw", r, r.uniform(0.14, 0.38), r.uniform(0.0016, 0.0027) * (1 + 0.6 * lod), lod, 0.12)
    for x, y, what in _dress(t, plan, lay):
        j, i = T.at(x, y)
        if t.shut[j, i] or not np.isfinite(t.h[j, i]) or plan("walk", x, y) > 14:
            continue
        r = random.Random("bit:%.3f:%.3f" % (x, y))
        p = (x, y, float(t.h[j, i]))
        n[what] = n.get(what, 0) + 1
        if what == "husk":
            shell(mb_of(x, y, 0), p, r)
            continue
        size = min(0.035, 0.006 + r.expovariate(1 / 0.0065))
        if t.swept[j, i] and size > 0.012 or t.mark[j, i] or t.kerb[j, i]:
            continue
        if what == "clod":
            size *= 1.5
        third = None if what == "clod" else r.randrange(3)
        lump(mb_of(x, y, 0), p, what, r, size, third=third)
        if size > 0.016:
            lump(mb_of(x, y, 1), p, what, r, size, sides=4, third=third)
    small = len(cells)
    cells = join(cells)
    wlib.reset_scene()
    obs, tris, worst = [], [0, 0, 0], 0
    for (i, j), ms in sorted(cells.items()):
        for lod, (m, tag) in enumerate(zip(ms, ("near", "mid", "away"))):
            if m.tris() >= (1, 8, 16)[lod]:                                          # a level of three leaves costs more than it shows: the group ends before it
                obs.append(m.to_object("Nature_LeafLitter_%02d_%02d_%s" % (i, j, tag)))
                tris[lod] += m.tris()
        worst = max(worst, ms[0].tris())
    path = os.path.join(wlib.WORLD_DIR, "Nature_LeafLitter.fbx")
    wlib.export_fbx(path, obs)
    print("Nature_LeafLitter: %d cells of %d squares, %d meshes, leanest %d, triangles %s, fullest cell %d (%.0f per m2), pieces %s, %.1f MB" % (len(cells), small, len(obs), min(m[0].tris() for m in cells.values()), tris, worst, worst / CELL ** 2, n, os.path.getsize(path) / 1e6), flush=True)
    return {"tris": sum(tris), "lod_tris": tris, "lod_metres": list(METRES), "cells": len(cells), "pieces": n}


# ---------------------------------------------------------------- build.py

def chunks(lay):
    import nature_ground
    import streets_edges
    out = {"Nature_Ground": nature_ground.build_ground(lay)}
    streets_edges.build()
    out["Nature_LeafLitter"] = litter(lay)
    return out
