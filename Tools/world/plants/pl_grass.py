#!/usr/bin/env python3
"""pl_grass.py - family G: grass of the town (Design/AssetQuality/plants/BRIEF.md, orders/grass.md). Built by build.py --family grass; pictures: tex_grass.py; the plants: grass_model.py; places: pl_spots.py.

  kit      Tree_Weeds (A B C D), Tree_GrassPatch (A B C D), Tree_TallWeeds (A B C D), Plant_Lawn_* (lawns of the gardens)
  chunks   Nature_Weeds, Nature_WeedsVerge (with the object Nature_WeedsLow): every spot of pl_spots.grass_spots is one plant of its own, no two alike; cells of 8 m with _near / _mid / _away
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
GRASS = PC.leaf_material("IW_Plant_Grass", "Grass", trans=0.85, gloss=0.30, bump=0.8, sway=0.050, flutter=0.007, dust=0.22, variation=0.7, inside=0.30, facet=0.40, give=0.13)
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
CARDS = {"crab": ("crab1", "crab2"), "foxtail": ("fox1", "fox2"), "goose": ("goose1",), "kaze": ("kaze1",), "sedge": ("sedge1",), "chigaya": ("chigaya1",), "susuki": ("susuki1",), "horseweed": ("horse1",),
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
    low = sp in ("crab", "goose", "seedling")
    a0 = rng.uniform(0, 2 * PI) if away is None else math.atan2(away[1], away[0]) + rng.uniform(-0.5, 0.5)
    if level == 1:
        n = 3 if low else 2
        for k in range(n):
            az = a0 + (2 * PI * k / n if low else PI * k / n) + rng.uniform(-0.3, 0.3)
            back = 0.10 * spread
            le = rng.uniform(0.35, 0.7) if low else rng.uniform(-0.12, 0.20)
            out.append(card(name if k % 2 == 0 else names[-1], (-math.cos(az) * back * 0.3, -math.sin(az) * back * 0.3, -0.004), az, (sx * rng.uniform(0.9, 1.1), sy * rng.uniform(0.9, 1.08) * (1.1 if low else 1.0)), le,
                            rng.uniform(0.2, 0.6), 1, 2, branch, k * 5 + 1, 0.30, 1.0, dry, 0.8, rng.random() < 0.5))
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

def grow(sp, seed, h, q, **kw):
    P = M.Plant(random.Random("grass:%s" % seed))
    M.SPECIES[sp](P, h, q, **kw)
    return P


def size_of(P):
    """(height, reach) of a grown plant: its far cards take them."""
    A = np.concatenate(P.P)
    return float(A[:, 2].max()), float(np.percentile(np.hypot(A[:, 0], A[:, 1]), 88)) * 1.05


def plan(name, radius, n, mix, hmax, edge=0.45, gap=0.09, hole=0.0, fixed=(), squash=1.0):
    """The plants of a patch: clumps, not blades, are placed. A slow wave makes groups of one species and one height; [(species, x, y, h, seed, away)]. mix: (species, share, height as a share of hmax).
    fixed: (species, x, y, h) that stand where they are named. squash < 1: a long patch."""
    rng = random.Random("plan:" + name)
    ph = [rng.uniform(0, 7) for _ in range(6)]
    names, w = [m[0] for m in mix], [m[1] for m in mix]
    scale = {m[0]: m[2] for m in mix}
    out = [[sp, x, y, h, "%s:f%d" % (name, i), None] for i, (sp, x, y, h) in enumerate(fixed)]
    tries, n = 0, n + len(out)
    lump = [(rng.uniform(0.70, 1.15)) for _ in range(7)]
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
        h = hmax * scale[names[i]] * (0.55 + 0.45 * u) * (1 - edge * t ** 2.2) * rng.uniform(0.66, 1.12)
        out.append([names[i], x, y, h, "%s:%d" % (name, len(out)), (math.cos(a), math.sin(a)) if t > 0.62 and rng.random() < 0.7 else None])
    top = max(o[3] for o in out)
    for o in out:                                                               # the highest plant is as high as the piece says
        o[3] *= hmax / top if o[3] == top else 1.0
    return out


def patch(name, radius, n, mix, hmax, q=1.0, edge=0.45, gap=0.09, hole=0.0, straw=14, far=1.0, fixed=(), squash=1.0, away_n=0.34, verge=2):
    def build(mb, rng, lod):
        P = plan(name, radius, n, mix, hmax, edge, gap, hole, fixed, squash)
        parts = []
        size = {} if lod == 0 else {o[4]: size_of(grow(o[0], o[4], o[3], q, away=o[5])) for o in P}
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
                parts.append(shift(far_cards(sp, *size[seed], r, 1, away, branch=i), (x, y, 0)))
        else:
            r = random.Random("away:" + name)
            big = sorted(P, key=lambda o: -o[3])
            m = max(5, int(len(P) * away_n * far))
            for i, (sp, x, y, h, seed, away) in enumerate(big[:m]):
                parts.append(shift(far_cards(sp, size[seed][0], size[seed][1] * 1.4, r, 2, None, branch=i), (x, y, 0)))
            for k in range(verge):
                a = r.uniform(0, PI) + k * PI / 2
                c = cells()["verge%d" % (1 + k % 2)]
                sy = hmax * 0.80 / c.window[3]
                d = 0.0 if verge < 3 else radius * 0.35 * (1 if k % 4 < 2 else -1)
                parts.append(card("verge%d" % (1 + k % 2), (math.cos(a) * d, math.sin(a) * d, -0.01), a, (radius * 1.7 / (c.window[2] - c.window[0]), sy), 0, 0.1, 2, 1, 15, k * 6 + 2, 0.3, 1.0, mirror=k % 3 == 1))
        into(mb, join(parts))
        PC.openness(mb, rays=24, reach=0.55, cover=0.40, top=85, lo=0.0)
    return build


def _p(name, kind, cls, note, radius, n, mix, hmax, q, **kw):
    return PC.Piece(name, kind, patch(name, radius, n, mix, hmax, q, **kw), cls, note=note)


PIECES = [
    _p("Tree_Weeds", "weeds", "ground_m2", "crabgrass and foxtail, radius 0.6 m", 0.60, 25, (("crab", 0.40, 0.66), ("foxtail", 0.34, 1.0), ("dry", 0.18, 0.7), ("goose", 0.08, 0.6)), 0.50, 0.56, gap=0.10, hole=0.08),
    _p("Tree_Weeds_B", "weeds", "ground_m2", "low: lying crabgrass, goosegrass, a few sedges", 0.60, 24, (("crab", 0.58, 0.62), ("goose", 0.17, 0.62), ("sedge", 0.10, 1.0), ("dry", 0.15, 0.55)), 0.44, 0.52, gap=0.11, hole=0.12),
    _p("Tree_Weeds_C", "weeds", "ground_m2", "half dead: straw, golden foxtail, new shoots", 0.60, 27, (("dry", 0.46, 0.75), ("foxtail", 0.34, 1.0), ("crab", 0.20, 0.55)), 0.48, 0.55, gap=0.10, hole=0.10, straw=26),
    _p("Tree_Weeds_D", "weeds", "ground_m2", "kazekusa tufts with their violet haze over crabgrass", 0.60, 22, (("kaze", 0.36, 1.0), ("crab", 0.36, 0.50), ("dry", 0.16, 0.5), ("foxtail", 0.12, 0.8)), 0.52, 0.60, gap=0.11, hole=0.08),
    _p("Tree_Weeds_E", "weeds", "ground_m2", "a long, thin stand of foxtail", 0.74, 24, (("foxtail", 0.60, 1.0), ("dry", 0.22, 0.6), ("crab", 0.18, 0.5)), 0.52, 0.52, gap=0.09, squash=0.55),
    _p("Tree_GrassPatch", "grass_patch", "bed", "chigaya with crabgrass at its foot, radius 1.3 m", 1.25, 62, (("chigaya", 0.52, 1.0), ("crab", 0.18, 0.36), ("kaze", 0.14, 0.75), ("dry", 0.16, 0.45)), 0.80, 0.62, gap=0.17, hole=0.05, straw=40, verge=4, away_n=0.22),
    _p("Tree_GrassPatch_B", "grass_patch", "bed", "kazekusa and foxtail", 1.25, 52, (("kaze", 0.42, 0.85), ("foxtail", 0.30, 1.0), ("crab", 0.16, 0.35), ("dry", 0.12, 0.45)), 0.78, 0.62, gap=0.18, hole=0.06, straw=36, verge=4, away_n=0.24),
    _p("Tree_GrassPatch_C", "grass_patch", "bed", "a young susuki in chigaya", 1.25, 50, (("chigaya", 0.44, 0.75), ("dry", 0.22, 0.4), ("crab", 0.20, 0.32), ("foxtail", 0.14, 0.7)), 0.82, 0.60, gap=0.18, hole=0.06, straw=40,
       fixed=(("susuki", 0.25, 0.20, 0.82), ("susuki", -0.45, -0.10, 0.60)), verge=4, away_n=0.22),
    _p("Tree_GrassPatch_D", "grass_patch", "bed", "foxtail and straw, half dead", 1.25, 58, (("foxtail", 0.42, 1.0), ("dry", 0.32, 0.55), ("crab", 0.16, 0.36), ("kaze", 0.10, 0.8)), 0.76, 0.58, gap=0.17, hole=0.08, straw=52, verge=4, away_n=0.22),
    _p("Tree_TallWeeds", "tall_weeds", "bed", "susuki, tall foxtail, fleabane stalks, radius 1.0 m", 0.98, 36, (("foxtail", 0.44, 0.84), ("chigaya", 0.20, 0.72), ("horseweed", 0.12, 1.0), ("dry", 0.12, 0.42), ("crab", 0.12, 0.32)), 1.00, 0.66, edge=0.55, gap=0.15,
       straw=30, fixed=(("susuki", 0.15, 0.10, 0.92), ("susuki", -0.42, 0.30, 0.72)), verge=4, away_n=0.36),
    _p("Tree_TallWeeds_B", "tall_weeds", "bed", "dense foxtail mat with fleabane, radius 1.5 m", 1.45, 52, (("foxtail", 0.56, 0.92), ("horseweed", 0.12, 1.0), ("chigaya", 0.12, 0.7), ("dry", 0.12, 0.42), ("crab", 0.08, 0.30)), 1.00, 0.50, edge=0.25, gap=0.21,
       straw=40, verge=6, away_n=0.26),
    _p("Tree_TallWeeds_C", "tall_weeds", "bed", "chigaya and kazekusa with a susuki at the side", 1.02, 42, (("chigaya", 0.46, 0.80), ("kaze", 0.22, 0.85), ("horseweed", 0.08, 1.0), ("dry", 0.14, 0.42), ("crab", 0.10, 0.30)), 0.98, 0.70, edge=0.45, gap=0.15,
       straw=36, fixed=(("susuki", 0.48, -0.22, 0.98),), verge=4, away_n=0.34),
    _p("Tree_TallWeeds_D", "tall_weeds", "bed", "fleabane stalks over straw and foxtail", 1.08, 44, (("horseweed", 0.26, 1.0), ("foxtail", 0.30, 0.74), ("dry", 0.26, 0.48), ("crab", 0.18, 0.32)), 1.04, 0.62, edge=0.40, gap=0.16, straw=44, verge=4, away_n=0.40),
]
KINDS = {
    "weeds": {"pieces": ["Tree_Weeds", "Tree_Weeds_B", "Tree_Weeds_C", "Tree_Weeds_D", "Tree_Weeds_E"], "scale_clamp": [0.55, 1.55], "turn": "free"},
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
