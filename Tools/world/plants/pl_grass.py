#!/usr/bin/env python3
"""pl_grass.py - family G: grass of the town (Design/AssetQuality/plants/BRIEF.md, orders/grass.md). Built by build.py --family grass; pictures: tex_grass.py; the plants: grass_model.py; places: pl_spots.py.

  kit      Tree_Weeds (A to E), Tree_GrassPatch (A to D), Tree_TallWeeds (A to D): clumps of grass over a green floor, with fleabane, horseweed and goldenrod of the herbs family (their material, a second draw)
  chunks   Nature_Weeds, Nature_WeedsVerge (with the object Nature_WeedsLow): every spot of pl_spots.grass_spots is one plant of its own, no two alike (grass_town.py); Nature_WeedsLawn: lawns and the floor
           of the lots (grass_lawn.py); cells of 8 m with _near / _mid / _away
Near = blades, culms and ears as geometry; mid = cards with the picture of the same plants, bent and leaning outwards, with single blades at the outline; away = one or two cards a plant.
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "blender"))
import numpy as np  # noqa: E402

import grass_model as M  # noqa: E402
import pl_common as PC  # noqa: E402

FAMILY = "grass"
PI = math.pi
GRASS = PC.leaf_material("IW_Plant_Grass", "Grass", trans=0.85, gloss=0.30, bump=0.8, sway=0.050, flutter=0.007, dust=0.12, variation=0.5, inside=0.32, facet=0.40, give=0.13)
_cells = None


def cells():
    global _cells
    if _cells is None:
        import atlas as A
        _cells = A.load_cells("Grass")
    return _cells


# ---------------------------------------------------------------- arrays of corners

def join(soups):
    soups = [s for s in soups if s is not None and len(s["F"])]
    if not soups:
        return None
    out, n = {k: np.concatenate([s[k] for s in soups]) for k in ("V", "UV", "N", "C")}, 0
    F = []
    for s in soups:
        F.append(s["F"] + n)
        n += len(s["V"])
    out["F"] = np.concatenate(F)
    return out


def tris(s):
    return 0 if s is None else len(s["F"])


def ribbons(P):
    return P.soup(M.rects(cells()))


# species -> cells of the far levels: (cell, height of the plant in the picture)
CARDS = {"plume": ("fox1", "fox2"), "crab": ("crab1", "crab2"), "runner": ("crab2", "crab1"), "foxtail": ("fox1", "fox2"), "goose": ("goose1",), "kaze": ("kaze1",), "sedge": ("sedge1",), "chigaya": ("chigaya1",), "susuki": ("susuki1",), "sorghum": ("sorg1",),
         "dry": ("dry1", "dry2"), "seedling": ("crab2",), "verge": ("verge1", "verge2")}


def card(cell, root, az, scale=(1.0, 1.0), lean=0.0, bend=0.3, nu=1, nv=2, branch=0, leaf=0, foot=0.32, top=1.0, dry=1.0, flex=1.0, mirror=False, clip=None, wide=0.0):
    """A bent card with a picture of whole plants. az = direction its front looks to, lean = angle at the foot from the vertical away from the front's back (towards az), bend = angle added to the top.
    wide = curl across: the sides come forward (metres at the edge)."""
    c = cells()[cell]
    pts, uvs, quads = c.card(nu, nv)
    p = np.array(pts, float)
    uv = np.array(uvs, float)
    h = c.window[3]
    r, d = np.array([-math.sin(az), math.cos(az), 0.0]), np.array([math.cos(az), math.sin(az), 0.0])       # right of somebody who looks at the front; the front
    x = p[:, 0] * scale[0] * (-1 if mirror else 1)
    y = p[:, 1] * scale[1]
    rows = y.reshape(nv + 1, nu + 1)[:, 0]
    H = max(rows.max(), 1e-3)
    pos, q, ang, nor = [], np.zeros(2), [], []
    prev = rows[0]
    q = np.array([0.0, rows[0]])
    for k, yy in enumerate(rows):
        a = lean + bend * max(0.0, yy) / H
        if k:
            am = lean + bend * max(0.0, (yy + prev) / 2) / H
            q = q + (yy - prev) * np.array([math.sin(am), math.cos(am)])
        prev = yy
        pos.append(q.copy())
        ang.append(a)
    pos = np.repeat(np.array(pos), nu + 1, 0)
    ang = np.repeat(np.array(ang), nu + 1)
    half = max(np.abs(x).max(), 1e-3)
    V = np.asarray(root, float) + r * x[:, None] + d * (pos[:, :1] + wide * (np.abs(x)[:, None] / half) ** 2) + np.array([0, 0, 1.0]) * pos[:, 1:]
    t = np.clip(y / H, 0, 1)
    face = d * np.cos(ang)[:, None] - np.array([0, 0, 1.0]) * np.sin(ang)[:, None]
    N = M._unit(face * 0.25 + r * (0.5 * x / half)[:, None] + np.array([0, 0, 0.75]))
    C = np.stack([foot + (top - foot) * t ** 0.8, 1 - np.clip(t ** 1.4 * min(1.0, H / 0.45) * flex, 0, 1), np.full(len(t), dry), np.full(len(t), PC.phase(branch, leaf))], 1)
    q4 = np.array(quads)
    F = np.concatenate([q4[:, [0, 1, 2]], q4[:, [0, 2, 3]]])
    if mirror:
        F = F[:, ::-1]
    return {"V": V, "UV": uv, "N": N, "C": C, "F": F}


def far_cards(sp, h, spread, rng, level, away=None, dry=1.0, ref=None, branch=0):
    """The cards of one plant for level 1 or 2, around its root at 0, 0, 0."""
    names = CARDS[sp]
    name = names[rng.randrange(len(names))]
    c = cells()[name]
    box = c.card(1, 1)[0]
    full = max(p[1] for p in box) * 0.97
    sy = h / full
    wide = sum(abs(p[0]) for p in box) / len(box) * 0.85
    sx = min(1.5 * sy, max(0.6 * sy, spread / max(wide, 1e-3)))
    out = []
    low = sp in ("crab", "goose", "seedling", "runner")
    a0 = rng.uniform(0, 2 * PI) if away is None else math.atan2(away[1], away[0]) + rng.uniform(-0.5, 0.5)
    if level == 1:
        n = 3 if low else 2
        if low:                                                                 # a rosette: each card as long as the plant reaches and as flat as the plant is low. Upright cards were green feathers in the bare soil
            ln = max(1.1 * h, 1.05 * spread)
            sy, flat = ln / full, min(1.20, max(0.45, math.acos(min(0.9, h / ln)))) - 0.10
        for k in range(n):
            az = a0 + (2 * PI * k / n if low else PI * k / n) + rng.uniform(-0.3, 0.3)
            back = 0.10 * spread
            le = flat + rng.uniform(-0.16, 0.12) if low else rng.uniform(-0.12, 0.20)
            out.append(card(name if k % 2 == 0 else names[-1], (-math.cos(az) * back * 0.3, -math.sin(az) * back * 0.3, -0.004), az, (sx * rng.uniform(0.9, 1.1), sy * rng.uniform(0.9, 1.08)), le,
                            rng.uniform(0.10, 0.32) if low else rng.uniform(0.2, 0.6), 1, 2, branch, k * 5 + 1, 0.30, 1.0, dry, 0.8, rng.random() < 0.5))
    else:
        n = 1 if h < 0.55 else 2
        for k in range(n):
            az = a0 + PI * k / 2 + rng.uniform(-0.4, 0.4)
            out.append(card(name, (0, 0, -0.004), az, (sx * 1.1, sy), rng.uniform(0.0, 0.25) if low else rng.uniform(-0.1, 0.1), 0.15, 1, 1, branch, k * 5 + 1, 0.35, 1.0, dry, 0.7, rng.random() < 0.5))
    return join(out)


def shift(s, d):
    s = dict(s)
    s["V"] = s["V"] + np.asarray(d, float)
    return s


def into(mb, s, mat=GRASS):
    """Arrays into the mesh builder of the kit."""
    V, UV, N, C = (s[k].tolist() for k in ("V", "UV", "N", "C"))
    b = len(mb.co)
    for v in V:
        mb.v(v)
    for f in s["F"].tolist():
        mb.face([b + i for i in f], [tuple(UV[i]) for i in f], mat, [tuple(N[i]) for i in f], [tuple(C[i]) for i in f])


# ---------------------------------------------------------------- kit pieces: groups of plants

def age_of(rng, least=0.60):
    """How green a plant still is, 1 .. least: most are, one in four is yellow."""
    return 1 - (1 - least) * rng.random() ** 1.8


def grow(sp, seed, h, q, **kw):
    P = M.Plant(random.Random("grass:%s" % seed))
    if sp == "runner":
        kw["length"], q = (0.14, 0.27), max(q, 0.45)
    M.SPECIES[sp](P, h, q, **kw)
    return P.age(age_of(random.Random("age:%s" % seed)))


def size_of(P):
    """(height, reach) of a grown plant: its far cards take them."""
    A = np.concatenate(P.P)
    return float(A[:, 2].max()), float(np.percentile(np.hypot(A[:, 0], A[:, 1]), 88)) * 1.05


def plan(name, radius, n, mix, hmax, edge=0.45, gap=0.09, hole=0.0, fixed=(), squash=1.0, tall=0, outside=0):
    """The plants of a patch: clumps, not blades, are placed. A slow wave makes groups of one species and one height; [(species, x, y, h, seed, away)]. mix: (species, share, height as a share of hmax).
    fixed: (species, x, y, h) that stand where they are named. squash < 1: a long patch."""
    rng = random.Random("plan:" + name)
    ph = [rng.uniform(0, 7) for _ in range(6)]
    names, w = [m[0] for m in mix], [m[1] for m in mix]
    scale = {m[0]: m[2] for m in mix}
    out = [[sp, x, y, h, "%s:f%d" % (name, i), None] for i, (sp, x, y, h) in enumerate(fixed)]
    tries, n = 0, n + len(out)
    lump = [(rng.uniform(0.58, 1.18)) for _ in range(7)]
    while len(out) < n and tries < n * 80:
        tries += 1
        a = rng.uniform(0, 2 * PI)
        r = radius * 1.15 * math.sqrt(rng.random())
        k = a / (2 * PI) * 7
        rim = radius * (lump[int(k) % 7] * (1 - k % 1) + lump[(int(k) + 1) % 7] * (k % 1))
        if r > rim:
            continue
        x, y = r * math.cos(a), r * math.sin(a) * squash
        u = 0.5 + 0.25 * (math.sin(3.4 * x / radius + ph[0]) + math.sin(3.1 * y / radius + ph[1]))
        v = 0.5 + 0.25 * (math.sin(4.7 * y / radius + ph[2]) + math.sin(4.3 * x / radius + ph[3]))
        if rng.random() < hole * 2 * (1 - u):
            continue
        near = gap * (1 - 0.35 * tries / (n * 80))
        if any((x - o[1]) ** 2 + (y - o[2]) ** 2 < (near * (0.6 + 0.6 * min(1.0, o[3] / hmax))) ** 2 for o in out):
            continue
        pick = (v + rng.uniform(-0.22, 0.22)) % 1.0 * sum(w)
        i = 0
        while i < len(w) - 1 and pick > w[i]:
            pick -= w[i]
            i += 1
        t = r / rim
        h = hmax * scale[names[i]] * (0.72 + 0.28 * u) * (1 - edge * t ** 2.6) * rng.uniform(0.76, 1.10)
        sp = names[i]
        if t > 0.58 and rng.random() < 0.40 + 0.8 * (t - 0.58):                 # towards the rim low crabgrass takes over: the patch slopes down to the soil and frays
            sp = "crab" if rng.random() < 0.5 else "runner"
            h = rng.uniform(0.08, 0.17) if sp == "crab" else rng.uniform(0.07, 0.11)
        out.append([sp, x, y, h, "%s:%d" % (name, len(out)), (math.cos(a), math.sin(a)) if (t > 0.62 and rng.random() < 0.7) or sp == "runner" else None])
    r = random.Random("tall:" + name)                                          # one in six stands over the others with pale ears: in two or three groups, not at the rim, not evenly
    free = [o for o in out[len(fixed):] if math.hypot(o[1], o[2] / squash) < 0.80 * radius and o[0] != "susuki"]
    c = [(r.uniform(0.15, 0.6) * radius, r.uniform(0, 2 * PI)) for _ in range(2 if tall < 6 else 3)]
    c = [(d * math.cos(a), d * math.sin(a) * squash) for d, a in c]
    free.sort(key=lambda o: min(math.hypot(o[1] - x, o[2] - y) for x, y in c) + r.uniform(0, 0.35) * radius)
    for i, o in enumerate(free[:tall]):
        o[0], o[3], o[5] = "plume", hmax * (1.0 if i == 0 else r.uniform(0.74, 0.97)), None
    r = random.Random("outside:" + name)                                       # the patch runs out: creeping crabgrass out of its rim, single plants up to 30 cm outside of it. No cushion with an end
    for i in range(outside):
        a = 2 * PI * (i + r.uniform(-0.45, 0.45)) / max(1, outside)
        k = a % (2 * PI) / (2 * PI) * 7
        rim = radius * (lump[int(k) % 7] * (1 - k % 1) + lump[(int(k) + 1) % 7] * (k % 1))
        if r.random() < 0.62:
            sp, d, hh = "runner", rim * r.uniform(0.86, 1.06), r.uniform(0.07, 0.11)
        else:
            sp, d, hh = r.choice((("crab", 0.0, r.uniform(0.07, 0.12)), ("foxtail", 0.0, r.uniform(0.14, 0.24)), ("goose", 0.0, r.uniform(0.07, 0.12)), ("seedling", 0.0, 0.05)))
            d = rim + r.uniform(0.04, 0.24)
        d = min(d, radius * 1.36 - 0.24 if sp == "runner" else radius * 1.17)      # nothing reaches farther than about 1.4 radii: variants.py keeps the patch off the road by its farthest corner
        out.append([sp, d * math.cos(a), d * math.sin(a) * squash, hh, "%s:o%d" % (name, i), (math.cos(a), math.sin(a))])
    top = max(o[3] for o in out)
    for o in out:                                                               # the highest plant is as high as the piece says
        o[3] *= hmax / top if o[3] == top else 1.0
    return out


MATS = ("mat0", "mat1")


def floor_mat(cell, x, y, z, size, az, rng, branch, tilt=(0.0, 0.0), dome=0.035, n=2, dry=1.0):
    """A mat of lying crabgrass seen from above, on the ground: a low dome of n x n quads, its rim at z. Geometry for the shader (u + 1): it must not melt away when it is seen from a flat angle."""
    c = cells()[cell]
    x0, y0, x1, y1 = c.window
    w, d = (x1 - x0) * size, (y1 - y0) * size
    g = np.linspace(0, 1, n + 1)
    u, v = (q.ravel() for q in np.meshgrid(g, g))
    a, b = (u - 0.5) * w, (v - 0.5) * d
    r2 = np.clip(((u - 0.5) ** 2 + (v - 0.5) ** 2) * 4, 0, 1)                   # n = 1: flat
    h = z + dome * (1 - r2) * np.where(r2 < 0.9, 1.0, 0.0)
    ca, sa = math.cos(az), math.sin(az)
    X, Y = x + a * ca - b * sa, y + a * sa + b * ca
    h = h + (X - x) * tilt[0] + (Y - y) * tilt[1]
    R = c.rect
    k = n + 1
    i = np.array([[p * k + q, p * k + q + 1, (p + 1) * k + q + 1, (p + 1) * k + q] for p in range(n) for q in range(n)])
    F = np.concatenate([i[:, [0, 1, 2]], i[:, [0, 2, 3]]])
    N = M._unit(np.stack([(X - x) * 1.6 / max(w, 1e-3), (Y - y) * 1.6 / max(w, 1e-3), np.ones(len(u))], 1))
    C = np.stack([0.78 - 0.12 * r2, np.ones(len(u)), np.full(len(u), dry), np.full(len(u), PC.phase(branch, rng.randrange(16)))], 1)
    return {"V": np.stack([X, Y, h], 1), "UV": np.stack([R[0] + (R[2] - R[0]) * (0.004 + 0.992 * u) + 1.0, R[1] + (R[3] - R[1]) * (0.004 + 0.992 * v)], 1), "N": N, "C": C, "F": F}


def herb(mb, kind, size, k, lod, at, yaw, scale, half=True):
    """One plant of the herbs family (pl_herbs.template) into the mesh builder, with its own material."""
    import pl_herbs as W
    S = W.template(kind, size, k)[2][lod if lod or not half else 3]
    c, s = math.cos(yaw), math.sin(yaw)
    R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    co, nor = (S.co * scale) @ R.T + np.asarray(at, float), S.nor @ R.T
    b, j = len(mb.co), 0
    for v in co.tolist():
        mb.v(v)
    for n in S.n.tolist():
        q = range(j, j + n)
        mb.face([b + int(S.idx[i]) for i in q], [tuple(S.uv[i].tolist()) for i in q], W.MAT, [tuple(nor[i].tolist()) for i in q], [tuple(S.col[i].tolist()) for i in q])
        j += n


HERB_H = {("flea", 0): 0.36, ("flea", 1): 0.62, ("flea", 2): 0.88, ("horse", 0): 0.32, ("horse", 1): 0.75, ("horse", 2): 1.15, ("gold", 0): 0.48, ("gold", 1): 0.95, ("mug", 1): 0.25, ("mug", 2): 0.42, ("mug", 3): 0.64}


def patch(name, radius, n, mix, hmax, q=1.0, edge=0.45, gap=0.09, hole=0.0, straw=14, far=1.0, fixed=(), squash=1.0, away_n=0.34, verge=2, herbs=(), mats=6, tall=0, outside=9):
    """tall: so many foxtails of the full height with pale ears. herbs: (kind, size, x, y, height) in shares of the radius and of hmax."""
    def build(mb, rng, lod):
        P = plan(name, radius, n, mix, hmax, edge, gap, hole, fixed, squash, tall, outside)
        parts = []
        size = {} if lod == 0 else {o[4]: size_of(grow(o[0], o[4], o[3], q, away=o[5])) for o in P}
        r = random.Random("mats:" + name)                                       # the green floor between the clumps, the same on every level
        for k in range(mats if lod < 2 else (mats + 1) // 2):
            a, d = k * 2.399963 + r.uniform(-0.4, 0.4), max(0.62 * radius, radius - 0.30) * math.sqrt((k + 0.4) / mats)
            out = k >= 0.55 * mats                                              # at the rim bundles of runners that point outwards, no pads
            parts.append(floor_mat(MATS[out or r.random() < 0.15], math.cos(a) * d, math.sin(a) * d * squash, r.uniform(-0.004, 0.004), r.uniform(0.80, 1.20) * (1 if lod < 2 else 1.25),
                                   math.atan2(math.sin(a) * squash, math.cos(a)) + r.gauss(0, 0.5) if out else r.uniform(0, 7), r, k, tilt=(r.uniform(-0.05, 0.05), r.uniform(-0.05, 0.05)), dome=r.uniform(0.01, 0.03) if out else r.uniform(0.02, 0.05), dry=r.uniform(0.60, 1.0)))
        if lod == 0:
            for i, (sp, x, y, h, seed, away) in enumerate(P):
                p = grow(sp, seed, h, q, away=away)
                p.nstem += i * 3
                parts.append(shift(ribbons(p), (x, y, 0)))
            t = M.Plant(random.Random("straw:" + name))                         # hay and dead blades over the whole patch and beyond its border
            M.thatch(t, straw, radius * 1.08, None, z=0.008, size=(0.06, 0.16))
            parts.append(ribbons(t))
        elif lod == 1:
            for i, (sp, x, y, h, seed, away) in enumerate(P):
                r = random.Random("mid:" + seed)
                if sp == "plume":                                               # culms and ears stay geometry to 24 m: they are the outline of the patch
                    p = grow(sp, seed, h, 0.3, away=away)
                    p.nstem += i * 3
                    parts.append(shift(ribbons(p), (x, y, 0)))
                    continue
                if sp == "runner":                                              # lies flat: a bundle of runners from above, pointing outwards, and nothing else
                    parts.append(floor_mat("mat1", x + away[0] * 0.08, y + away[1] * 0.08, 0.006, min(1.0, size[seed][1] / 0.18), math.atan2(away[1], away[0]), r, i, n=1, dry=age_of(random.Random("age:%s" % seed))))
                    continue
                parts.append(shift(far_cards(sp, *size[seed], r, 1, away, age_of(random.Random("age:%s" % seed)), branch=i), (x, y, 0)))
        else:
            r = random.Random("away:" + name)
            big = sorted(P, key=lambda o: -o[3])
            m = max(5, int(len(P) * away_n * far))
            for i, (sp, x, y, h, seed, away) in enumerate(big[:m]):
                parts.append(shift(far_cards(sp, size[seed][0], size[seed][1] * 1.4, r, 2, None, age_of(random.Random("age:%s" % seed)), branch=i), (x, y, 0)))
            for k in range(verge):
                a = r.uniform(0, PI) + k * PI / 2
                c = cells()["verge%d" % (1 + k % 2)]
                sy = hmax * 0.80 / c.window[3]
                d = 0.0 if verge < 3 else radius * 0.35 * (1 if k % 4 < 2 else -1)
                parts.append(card("verge%d" % (1 + k % 2), (math.cos(a) * d, math.sin(a) * d, -0.01), a, (radius * 1.7 / (c.window[2] - c.window[0]), sy), 0, 0.1, 2, 1, 15, k * 6 + 2, 0.3, 1.0, mirror=k % 3 == 1))
        into(mb, join(parts))
        own = len(mb.cols)
        r = random.Random("herbs:" + name)
        for i, (kind, sz, x, y, h) in enumerate(herbs):
            yaw, k = r.uniform(0, 2 * PI), r.randrange(4)
            herb(mb, kind, sz, k, lod, (x * radius, y * radius, 0.0), yaw, h * hmax / HERB_H[kind, sz])
        PC.openness(mb, rays=24, reach=0.45, cover=0.30, top=80, lo=0.0)
        flat = 8 * (mats if lod < 2 else (mats + 1) // 2)
        gamma = (0.46, 0.90, 0.60)[lod] if hmax > 0.95 else (0.52, 0.74, 0.62)[lod]
        for i, c in enumerate(mb.cols):                                          # grass lets more light in than a crown: by day the clump was a third darker than main's; the floor stays darker than the tips
            mb.cols[i] = [(max(q[0] ** gamma * (0.62 if i < flat else 1.0), 0.0 if i < own else 0.40), *q[1:]) for q in c]
    return build


def _p(name, kind, cls, note, radius, n, mix, hmax, q, stands=None, **kw):
    """stands: the height the layout means (the body of the patch), when single plants rise above it."""
    return PC.Piece(name, kind, patch(name, radius, n, mix, hmax, q, **kw), cls, note=note, dist=(9, 24, 80) if cls == "row" else None, height=stands)


# August: green first; straw stays low and under a quarter. "row" = 8,000 / 1,800 / 300 triangles for patches of 3 to 6.5 m2 (BRIEF: 2,500 / 700 / 150 a m2)
PIECES = [
    _p("Tree_Weeds", "weeds", "bed", "crabgrass and green foxtail, a fleabane, radius 0.65 m", 0.60, 26, (("crab", 0.46, 0.66), ("foxtail", 0.42, 1.0), ("goose", 0.12, 0.6)), 0.64, 0.50, edge=0.34, gap=0.105, hole=0.04, straw=10, tall=7, stands=0.56,
       herbs=(("flea", 0, 0.20, 0.30, 1.15), ("flea", 0, -0.45, -0.10, 0.95), ("flea", 0, 0.50, -0.25, 1.0))),
    _p("Tree_Weeds_B", "weeds", "bed", "low: lying crabgrass, goosegrass, a few sedges", 0.60, 27, (("crab", 0.62, 0.62), ("goose", 0.20, 0.62), ("sedge", 0.10, 1.0), ("dry", 0.08, 0.5)), 0.52, 0.48, edge=0.34, gap=0.105, hole=0.06, straw=12, tall=2, stands=0.48, mats=8,
       herbs=(("mug", 1, 0.45, 0.25, 0.7),)),
    _p("Tree_Weeds_C", "weeds", "bed", "golden foxtail over crabgrass, old straw below", 0.60, 27, (("foxtail", 0.48, 1.0), ("crab", 0.34, 0.60), ("dry", 0.18, 0.55)), 0.61, 0.50, edge=0.34, gap=0.105, hole=0.06, straw=20, tall=8, stands=0.54,
       herbs=(("horse", 0, -0.25, 0.35, 1.0),)),
    _p("Tree_Weeds_D", "weeds", "bed", "kazekusa tufts with their violet haze over crabgrass", 0.60, 26, (("kaze", 0.34, 1.0), ("crab", 0.44, 0.52), ("foxtail", 0.22, 0.85)), 0.64, 0.52, edge=0.34, gap=0.105, hole=0.05, straw=12, tall=5, stands=0.56, mats=8,
       herbs=(("flea", 0, 0.35, -0.20, 0.95),)),
    _p("Tree_Weeds_E", "weeds", "bed", "a long stand of foxtail with mugwort", 0.76, 28, (("foxtail", 0.66, 1.0), ("crab", 0.26, 0.55), ("dry", 0.08, 0.5)), 0.61, 0.45, edge=0.34, gap=0.10, squash=0.55, straw=10, tall=8, stands=0.54,
       herbs=(("mug", 2, -0.55, 0.05, 0.85), ("flea", 0, 0.35, 0.10, 1.05))),
    _p("Tree_GrassPatch", "grass_patch", "row", "chigaya with crabgrass at its foot, radius 1.3 m", 1.25, 62, (("chigaya", 0.54, 1.0), ("crab", 0.22, 0.38), ("kaze", 0.14, 0.75), ("foxtail", 0.10, 0.75)), 0.80, 0.46, gap=0.17, hole=0.04, straw=30, verge=4, away_n=0.22, mats=12, tall=5,
       herbs=(("horse", 1, 0.3, 0.2, 1.2), ("flea", 1, -0.5, 0.1, 0.9))),
    _p("Tree_GrassPatch_B", "grass_patch", "row", "kazekusa and foxtail", 1.25, 44, (("kaze", 0.36, 0.85), ("foxtail", 0.42, 1.0), ("crab", 0.22, 0.40)), 0.78, 0.50, gap=0.19, hole=0.04, straw=26, verge=4, away_n=0.24, mats=12, tall=7,
       herbs=(("flea", 1, 0.4, 0.3, 1.0), ("flea", 1, 0.1, -0.5, 0.9), ("mug", 3, -0.6, 0.2, 0.7))),
    _p("Tree_GrassPatch_C", "grass_patch", "row", "a young susuki in chigaya", 1.25, 54, (("chigaya", 0.50, 0.75), ("crab", 0.26, 0.36), ("foxtail", 0.18, 0.8), ("dry", 0.06, 0.4)), 0.82, 0.60, gap=0.18, hole=0.05, straw=30,
       fixed=(("susuki", 0.25, 0.20, 0.82), ("susuki", -0.45, -0.10, 0.60)), verge=4, away_n=0.22, mats=12, tall=4, herbs=(("gold", 1, -0.3, 0.55, 1.05),)),
    _p("Tree_GrassPatch_D", "grass_patch", "row", "foxtail with old straw below", 1.25, 50, (("foxtail", 0.56, 1.0), ("crab", 0.22, 0.40), ("dry", 0.12, 0.50), ("kaze", 0.10, 0.8)), 0.76, 0.48, gap=0.19, hole=0.05, straw=40, verge=4, away_n=0.22, mats=12, tall=8,
       herbs=(("horse", 1, -0.2, -0.3, 1.25), ("horse", 1, 0.5, 0.2, 1.05), ("flea", 1, 0.1, 0.5, 0.95))),
    _p("Tree_TallWeeds", "tall_weeds", "row", "susuki, tall foxtail, fleabane in flower, radius 0.95 m", 0.86, 33, (("foxtail", 0.70, 0.76), ("chigaya", 0.22, 0.68), ("crab", 0.08, 0.36)), 1.06, 0.49, edge=0.42, gap=0.16, straw=22,
       fixed=(("susuki", 0.15, 0.10, 0.90), ("susuki", -0.42, 0.30, 0.72)), verge=4, away_n=0.36, mats=9, tall=8, stands=0.80,
       herbs=(("flea", 2, 0.45, 0.30, 1.0), ("flea", 2, -0.05, -0.40, 0.95), ("flea", 2, 0.25, 0.05, 1.05), ("flea", 1, 0.62, -0.30, 0.78), ("flea", 1, -0.70, 0.15, 0.80), ("horse", 2, -0.55, -0.15, 1.12), ("gold", 1, 0.10, 0.62, 0.92))),
    _p("Tree_TallWeeds_B", "tall_weeds", "row", "dense foxtail with fleabane and goldenrod, radius 1.2 m", 1.12, 33, (("foxtail", 0.72, 0.88), ("chigaya", 0.18, 0.80), ("crab", 0.06, 0.34), ("dry", 0.04, 0.40)), 1.10, 0.41, edge=0.30, gap=0.23,
       straw=30, verge=6, away_n=0.26, mats=13, tall=7, stands=0.84,
       herbs=(("flea", 2, 0.35, 0.40, 0.92), ("flea", 2, -0.45, 0.10, 0.88), ("flea", 1, 0.10, -0.60, 0.72), ("horse", 2, 0.62, -0.20, 1.10), ("horse", 2, -0.25, 0.62, 1.05), ("gold", 1, -0.60, -0.42, 0.95), ("gold", 1, 0.05, 0.05, 1.0))),
    _p("Tree_TallWeeds_C", "tall_weeds", "row", "chigaya and kazekusa with a susuki at the side", 0.88, 42, (("chigaya", 0.46, 0.84), ("kaze", 0.22, 0.85), ("foxtail", 0.18, 0.80), ("crab", 0.14, 0.34)), 1.04, 0.60, edge=0.36, gap=0.14, straw=26,
       fixed=(("susuki", 0.48, -0.22, 0.98),), verge=4, away_n=0.34, mats=9, tall=7, stands=0.78, herbs=(("gold", 1, -0.35, 0.25, 0.98), ("gold", 1, -0.60, -0.15, 0.86), ("flea", 1, -0.05, -0.62, 0.75), ("mug", 3, 0.10, 0.60, 0.70))),
    _p("Tree_TallWeeds_D", "tall_weeds", "row", "horseweed and fleabane over foxtail", 0.92, 36, (("foxtail", 0.70, 0.76), ("crab", 0.14, 0.36), ("dry", 0.06, 0.45), ("kaze", 0.10, 0.8)), 1.08, 0.48, edge=0.30, gap=0.15, straw=30, verge=4, away_n=0.40, mats=10, tall=8, stands=0.81,
       herbs=(("horse", 2, 0.10, 0.20, 1.0), ("horse", 2, -0.50, 0.30, 0.90), ("horse", 1, 0.55, 0.05, 0.78), ("horse", 1, -0.15, -0.60, 0.70), ("flea", 2, 0.40, -0.45, 0.85), ("flea", 2, -0.55, -0.25, 0.80), ("mug", 3, 0.20, 0.70, 0.62))),
]
KINDS = {
    "weeds": {"pieces": ["Tree_Weeds", "Tree_Weeds_B", "Tree_Weeds_C", "Tree_Weeds_D", "Tree_Weeds_E"], "scale_clamp": [0.55, 1.25], "turn": "free"},
    "grass_patch": {"pieces": ["Tree_GrassPatch", "Tree_GrassPatch_B", "Tree_GrassPatch_C", "Tree_GrassPatch_D"], "scale_clamp": [0.55, 1.45], "turn": "free"},
    "tall_weeds": {"pieces": ["Tree_TallWeeds", "Tree_TallWeeds_B", "Tree_TallWeeds_C", "Tree_TallWeeds_D"], "scale_clamp": [0.6, 1.3], "collider": "none", "turn": "free",
                   "note": "patches of 1.0 to 1.5 m radius; 1.2-1.5 m apart for 70-90 % cover; height 0.6-1.25"},
}


def chunks(lay):
    """GRASS_CHUNKS=lawn or town: only one of them (for work on it)."""
    import grass_lawn
    import grass_town
    import pl_grass
    only, out = os.environ.get("GRASS_CHUNKS", ""), {}
    if only != "lawn":
        out.update(grass_town.chunks(pl_grass, lay))
    if only != "town":
        out.update(grass_lawn.chunk(pl_grass, lay))
    return out
