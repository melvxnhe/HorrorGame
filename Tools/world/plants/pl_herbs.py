"""pl_herbs.py - wild herbs and climbers (family W; Design/AssetQuality/plants/results/herbs.md, research/grass_herbs_ground.md = S).

  /home/user/bpyvenv/bin/python Tools/world/plants/build.py --family herbs [--only Tree_VineWall,...] [--tex | --mesh | --chunks | --places]

Kit pieces: Tree_VineWall and its variants (climbers on block walls, 2 m wide, wall face at y = 0, growing to -Y, made for a wall of 1.40 m).
Chunk Nature_WeedsHerbs: every herb at the foot of a wall, on lots, along the railway and in joints, and all climbers on fences and copings.

How it works: a Growth collects stems, leaves, flowers and cards of one plant from simulated shoots. emit(mb, level) writes it: level 0 with every leaf as bent geometry, level 1 with the larger
half of the same leaves as kites, level 2 as pictures of whole patches. So all levels are the same plant.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402

import atlas as A  # noqa: E402
import pl_common as PC  # noqa: E402

FAMILY = "herbs"
MAT = PC.leaf_material("IW_Plant_Herbs", "Herbs", trans=0.75, gloss=0.50, bump=1.0, sway=0.035, flutter=0.010, under=0.55, under_tint=(0.62, 0.66, 0.52), dust=0.10, variation=0.55, inside=0.32, facet=0.55)
STEM = {k: i for i, k in enumerate(("green", "bark", "wine", "pink", "poke", "straw", "olive", "ribbed"))}
C = {}


def cells():
    if not C:
        C.update(A.load_cells("Herbs"))
    return C


def unit(v):
    v = np.asarray(v, float)
    return v / max(np.linalg.norm(v), 1e-9)


def frame(y, z):
    """Columns x, y, z of a leaf: y = to the tip, z = the side that looks to the light (made square to y)."""
    y = unit(y)
    x = np.cross(y, z)
    if np.linalg.norm(x) < 1e-6:
        x = np.cross(y, (1.0, 0.13, 0.2))
    x = unit(x)
    return np.stack([x, y, np.cross(x, y)], 1)


# ---------------------------------------------------------------- one leaf as geometry

_shapes = {}
ROWS = {0: (0.0, 0.27, 0.60, 1.0), 1: (0.0, 0.42, 1.0), 2: None}                 # 10, 6 and 2 triangles


class Shape:
    """A leaf cut out of its cell and bent: points, normals, faces, uvs, t (0 foot .. 1 tip)."""

    def __init__(self, name, lv, fold, droop, curl, twist):
        c = cells()[name]
        x0, y0, x1, y1 = c.window
        used = [i for i, r in enumerate(c.rows) if r[1] > r[0]]
        st = c.size[1] / len(c.rows)
        yb, yt = y0 + used[0] * st, y0 + (used[-1] + 1) * st
        self.length = yt
        Y = np.array([y0 + (i + 0.5) * st for i in used])
        L, Rr = np.array([c.rows[i][0] for i in used]), np.array([c.rows[i][1] for i in used])
        if lv == 2:
            k = int(np.argmax(Rr - L))
            wl, wr = max(x0, L[k] * 1.22), min(x1, Rr[k] * 1.22)
            g = [[(0.0, yb)], [(wl, Y[k]), (wr, Y[k])], [(0.0, yt)]]
            fs = [((0, 0), (1, 1), (2, 0)), ((0, 0), (2, 0), (1, 0))]
        else:
            ys = [yb + (yt - yb) * f for f in ROWS[lv]]
            w = []
            for side, sg in ((L, -1), (Rr, 1)):                                 # least widths whose straight lines hold the outline
                q = [max(0.0, float(sg * np.interp(v, Y, side))) for v in ys]
                q[-1] = 0.0
                for _ in range(60):
                    now = np.interp(Y, ys, q)
                    d = sg * side - now
                    d[Y > ys[-2] + 0.75 * (ys[-1] - ys[-2])] = -1
                    j = int(np.argmax(d))
                    if d[j] < 0.0004:
                        break
                    i = min(len(ys) - 2, max(0, int(np.searchsorted(ys, Y[j]) - 1)))
                    f = (Y[j] - ys[i]) / (ys[i + 1] - ys[i])
                    if i + 1 == len(ys) - 1:
                        q[i] += d[j] / max(1 - f, 0.25)
                    else:
                        q[i] += d[j] * (1 - f) / ((1 - f) ** 2 + f * f)
                        q[i + 1] += d[j] * f / ((1 - f) ** 2 + f * f)
                w.append(q)
            g = [[(max(x0, -a), y), (0.0, y), (min(x1, b), y)] for a, b, y in zip(w[0][:-1], w[1][:-1], ys[:-1])] + [[(0.0, ys[-1])]]
            fs = []
            for i in range(len(g) - 1):
                if len(g[i + 1]) == 1:
                    fs += [((i, 0), (i, 1), (i + 1, 0)), ((i, 1), (i, 2), (i + 1, 0))]
                else:
                    fs += [((i, 0), (i, 1), (i + 1, 1), (i + 1, 0)), ((i, 1), (i, 2), (i + 1, 2), (i + 1, 1))]
        ids, pts = {}, []
        for i, r in enumerate(g):
            for j, p in enumerate(r):
                ids[(i, j)] = len(pts)
                pts.append(p)
        q = np.array(pts, float)
        W = max(1e-4, float(max(-L.min(), Rr.max())))

        def bent(x, y):
            s = y / yt
            a = droop * np.maximum(s, 0) ** 1.0 * 0.5
            yy, zz = y * np.sinc(a / math.pi), -y * np.sin(a)                   # a bow whose foot is level
            up = fold * np.abs(x) - curl * x * x / W
            tw = twist * s
            return np.stack([x * np.cos(tw) - up * np.sin(tw), yy + up * np.sin(a) * 0.6, zz + up * np.cos(tw) + x * np.sin(tw)], -1)
        e = 0.12 * W
        self.P = bent(q[:, 0], q[:, 1])
        n = np.cross(bent(q[:, 0] + e, q[:, 1]) - bent(q[:, 0] - e, q[:, 1]), bent(q[:, 0], q[:, 1] + e) - bent(q[:, 0], q[:, 1] - e))
        self.N = n / np.linalg.norm(n, axis=1)[:, None]
        self.t = np.clip(q[:, 1] / yt, 0, 1)
        self.faces = [[ids[k] for k in f] for f in fs]
        uv = [c.uv(*p) for p in pts]
        self.uvs = [[(uv[i][0] + 1.0, uv[i][1]) for i in f] for f in self.faces]


BENDS = 6


def shape(name, lv, k, kind="leaf"):
    key = (name, lv, k % BENDS, kind)
    if key not in _shapes:
        g = random.Random("plants:shape:%s:%d:%s" % (name, k % BENDS, kind))
        f, d, c, t = {"leaf": ((0.05, 0.42), (0.25, 1.0), (0.0, 0.5), 0.18), "flat": ((0.0, 0.18), (0.05, 0.4), (0.0, 0.3), 0.08), "hang": ((0.10, 0.50), (0.35, 1.5), (0.0, 0.5), 0.35),
                      "dead": ((0.2, 1.3), (0.6, 2.4), (-0.6, 0.9), 0.9), "strap": ((0.15, 0.5), (0.5, 1.7), (0.0, 0.2), 0.5)}[kind]
        _shapes[key] = Shape(name, lv, g.uniform(*f), g.uniform(*d), g.uniform(*c), g.uniform(-t, t))
    return _shapes[key]


def put(mb, S, o, R, s, w=(0.1, 0.3), dry=1.0, ph=1.0, sx=1.0):
    P = (S.P * (s * sx, s, s)) @ R.T + o
    N = ((S.N * (1 / sx, 1, 1)) @ R.T).tolist()
    b = len(mb.co)
    mb.co.extend(tuple(p) for p in P.tolist())
    col = [(1.0, 1.0 - (w[0] + (w[1] - w[0]) * t), dry, ph) for t in S.t.tolist()]
    for f, uv in zip(S.faces, S.uvs):
        mb.faces.append([i + b for i in f])
        mb.uvs.append(uv)
        mb.mats.append(MAT)
        mb.lnor.append([N[i] for i in f])
        mb.cols.append([col[i] for i in f])


def strip_uv(colour):
    u0, v0, u1, v1 = cells()["stems"].rect
    n, k = len(STEM), STEM[colour]
    d = (u1 - u0) / n
    return u0 + d * (k + 0.14), v0 + (v1 - v0) * 0.03, u0 + d * (k + 0.86), v0 + (v1 - v0) * 0.97


def rod(mb, pts, radii, colour, sides=3, w=0.0, dry=1.0, ph=1.0):
    """Stem as a tube of the leaf material (one draw call with the leaves); w = wind weight, one value or one per point."""
    pts = np.asarray(pts, float)
    n = len(pts)
    ra = np.broadcast_to(np.asarray(radii, float), (n,))
    wi = np.broadcast_to(np.asarray(w, float), (n,))
    T = np.gradient(pts, axis=0)
    T /= np.maximum(np.linalg.norm(T, axis=1), 1e-9)[:, None]
    u0, v0, u1, v1 = strip_uv(colour)
    nr = np.cross(T[0], (0.31, 0.2, 1.0) if abs(T[0][2]) < 0.9 else (1.0, 0.1, 0.1))
    rows, nors, uvs, cols = [], [], [], []
    for i in range(n):
        nr = unit(nr - T[i] * nr.dot(T[i]))
        b = np.cross(T[i], nr)
        a = np.arange(sides + 1) * 2 * math.pi / sides
        d = np.cos(a)[:, None] * nr + np.sin(a)[:, None] * b
        rows.append(pts[i] + d * ra[i])
        nors.append(d.tolist())
        v = v0 if i % 2 == 0 else v1
        uvs.append([(1.0 + u0 + (u1 - u0) * abs(2 * j / sides - 1), v) for j in range(sides + 1)])
        cols.append((1.0, 1.0 - float(wi[i]), dry, ph))
    k = len(mb.co)
    for r in rows:
        mb.co.extend(tuple(p) for p in r.tolist())
    m = sides + 1
    for i in range(n - 1):
        for j in range(sides):
            f = [i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j]
            mb.faces.append([k + q for q in f])
            mb.uvs.append([uvs[i][j], uvs[i][j + 1], uvs[i + 1][j + 1], uvs[i + 1][j]])
            mb.mats.append(MAT)
            mb.lnor.append([nors[i][j], nors[i][j + 1], nors[i + 1][j + 1], nors[i + 1][j]])
            mb.cols.append([cols[i], cols[i], cols[i + 1], cols[i + 1]])


def ribbon(mb, a, b, wd, colour, face, w=(0.1, 0.1), ph=1.0, dry=1.0, sag=0.0):
    """Stalk of a leaf: a narrow strip that looks to `face` (2 triangles, 4 with a sag)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    u0, v0, u1, v1 = strip_uv(colour)
    pts = [a, b] if not sag else [a, (a + b) / 2 - np.array([0, 0, sag]), b]
    k, m = len(mb.co), len(pts)
    s = np.cross(b - a, face)
    s = s / max(np.linalg.norm(s), 1e-9) * wd / 2
    n = tuple(unit(np.cross(s, b - a)).tolist())
    for p in pts:
        mb.co.append(tuple((p - s).tolist()))
        mb.co.append(tuple((p + s).tolist()))
    for i in range(m - 1):
        f = [2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2]
        t = [i / (m - 1), (i + 1) / (m - 1)]
        c = [(1.0, 1.0 - (w[0] + (w[1] - w[0]) * q), dry, ph) for q in t]
        v = [v0 + (v1 - v0) * 0.5 * q for q in t]
        mb.faces.append([k + q for q in f])
        mb.uvs.append([(1 + u0, v[0]), (1 + u1, v[0]), (1 + u1, v[1]), (1 + u0, v[1])])
        mb.mats.append(MAT)
        mb.lnor.append([n] * 4)
        mb.cols.append([c[0], c[0], c[1], c[1]])


def card(mb, name, o, R, s, nu=2, nv=2, bow=0.0, belly=0.0, w=(0.1, 0.1), dry=1.0, ph=1.0, normal=None, foot=False, window=None, nz=0.0, mirror=False):
    """A picture of several leaves: origin of the cell (foot = lower edge, else the middle) at o. bow = the top comes forward (radians), belly = the sides fall back (share of the width).
    normal = one direction for the light, else its own face, nz of it turned to the sky."""
    c = cells()[name]
    pts, uvs, quads = c.card(nu, nv, y=window)
    q = np.array(pts, float)
    x0, y0, x1, y1 = c.window
    cy = 0.0 if foot else (y0 + y1) / 2
    x, y = q[:, 0] - (0 if foot else (x0 + x1) / 2), q[:, 1] - cy
    if mirror:
        x = -x
        quads = [f[::-1] for f in quads]
    h = y1 - y0
    t = (q[:, 1] - y0) / h
    a = bow * (t if foot else t - 0.5)
    P = np.stack([x, y * np.cos(a * 0.5), y * np.sin(a * 0.5) - belly * x * x / (x1 - x0) * 2], -1) * s
    P = P @ R.T + o
    if normal is None:
        N = np.stack([belly * 4 * x / (x1 - x0), -np.sin(a), np.cos(a)], -1) @ R.T
        N = N * (1 - nz) + np.array([0, 0, nz])
        N /= np.linalg.norm(N, axis=1)[:, None]
    else:
        N = np.broadcast_to(unit(normal), P.shape)
    N = N.tolist()
    k = len(mb.co)
    mb.co.extend(tuple(p) for p in P.tolist())
    col = [(1.0, 1.0 - (w[0] + (w[1] - w[0]) * float(v)), dry, ph) for v in t]
    for f in quads:
        mb.faces.append([i + k for i in f])
        mb.uvs.append([uvs[i] for i in f])
        mb.mats.append(MAT)
        mb.lnor.append([N[i] for i in f])
        mb.cols.append([col[i] for i in f])


# ---------------------------------------------------------------- a plant

class Growth:
    """Stems, leaves, flowers and cards of one plant in its own frame (metres; walls: face at y = 0, plant towards -Y)."""

    def __init__(self, seed):
        self.g = random.Random("plants:" + seed)
        self.stems, self.leaves, self.cards, self.back, self.blooms, self.ribs = [], [], [], [], [], []
        self.n = 0

    def leaf(self, cell, p, R, s, stalk=None, colour="green", w=0.1, kind="leaf", br=0, dry=1.0, size=None, rank=None, thick=0.0026):
        """p foot of the blade, stalk = point on the stem or None; size = metres that count for the choice of its level."""
        self.n += 1
        L = cells()[cell].size[1] * s
        self.leaves.append(dict(cell=cell, p=np.asarray(p, float), R=R, s=s, stalk=None if stalk is None else np.asarray(stalk, float), colour=colour, w=w, kind=kind, br=br, dry=dry, L=size or L,
                                k=self.g.randrange(BENDS), leaf=self.n, rank=self.g.random() if rank is None else rank, mir=self.g.random() < 0.5, thick=thick))

    def stem(self, pts, r0, r1, colour, w=(0.0, 0.0), br=0, order=0, free=0.0):
        self.stems.append(dict(p=np.asarray(pts, float), r=(r0, r1), colour=colour, w=w, br=br, order=order))

    def bloom(self, cell, p, R, s, w=0.2, br=0, lv=1, cross=False, **k):
        self.blooms.append(dict(cell=cell, p=np.asarray(p, float), R=R, s=s, w=w, br=br, lv=lv, cross=cross, k=k))

    # ---- writing
    def emit(self, mb, lod, big=0.055, small=0.030, keep=0.45, grow=1.28, sides=(4, 3, 3), stem1=0.0032, petioles=0.7, leaf1=None):
        ph = lambda d: PC.phase(d["br"], d.get("leaf", 0))                                           # noqa: E731
        for d in self.stems if lod < 2 else ():
            P, (r0, r1) = d["p"], d["r"]
            if lod == 0 and d["order"] > 0 and len(P) > 4:                       # thin shoots: every second point
                P = P[sorted(set(list(range(0, len(P), 2)) + [len(P) - 1]))]
            if lod == 1:
                if max(r0, r1) < stem1:
                    continue
                P = P[sorted(set(list(range(0, len(P), 2)) + [len(P) - 1]))]
            n = len(P)
            t = np.linspace(0, 1, n)
            r = r0 + (r1 - r0) * t
            if lod == 1:
                r = np.maximum(r, 0.0045)
            rod(mb, P, r, d["colour"], sides[min(d["order"], 2)] if lod == 0 else 3, w=d["w"][0] + (d["w"][1] - d["w"][0]) * t, ph=PC.phase(d["br"], 0))
        for q, p, wd, colour, w, br in self.ribs if lod == 0 else ():
            ribbon(mb, q, p, wd, colour, np.array([0.1, -1.0, 0.5]), (w, w + 0.05), PC.phase(br, 0), sag=-0.10 * float(np.linalg.norm(p - q)))
        for d in self.leaves if lod < 2 else ():
            if lod == 0:
                lv, s = (0 if d["L"] > big else 1 if d["L"] > small else 2), d["s"]
            else:
                if d["rank"] > keep + 0.35 * min(1.0, max(0.0, d["L"] - small) / 0.06):
                    continue
                lv, s = 2 if (leaf1 is None or d["L"] < leaf1) else 1, d["s"] * grow
            R = d["R"]
            put(mb, shape(d["cell"], lv, d["k"], d["kind"]), d["p"], R, s, (d["w"] + 0.05, min(1.0, d["w"] + 0.25)), d["dry"], ph(d), -1.0 if False else 1.0)
            if d["stalk"] is not None and lod == 0 and d["rank"] < petioles:
                ribbon(mb, d["stalk"], d["p"] + R[:, 1] * 0.002, d["thick"], d["colour"], R[:, 2] + np.array([0, -0.3, 0.2]), (d["w"], d["w"] + 0.05), ph(d))
        for d in self.blooms:
            if lod <= d["lv"]:
                s = d["s"] * (1.0 if lod == 0 else 1.12)
                card(mb, d["cell"], d["p"], d["R"], s, 1, 1, w=(d["w"], d["w"] + 0.15), ph=PC.phase(d["br"], 9), **d["k"])
                if d["cross"] and lod == 0:
                    R = d["R"]
                    card(mb, d["cell"], d["p"], np.stack([R[:, 2], R[:, 1], -R[:, 0]], 1), s, 1, 1, w=(d["w"], d["w"] + 0.15), ph=PC.phase(d["br"], 9), **d["k"])
        for d in self.back:
            if lod in d["lods"]:
                card(mb, d["cell"], d["p"], d["R"], d["s"], d.get("nu", 2), d.get("nv", 2), bow=d.get("bow", 0.2), belly=d.get("belly", 0.1), w=(d["w"], d["w"] + 0.1), ph=PC.phase(d["br"], d["leaf"]), nz=0.25, mirror=d["mir"], dry=d.get("dry", 1.0))

    def patch(self, cell, p, R, s, lods, w=0.08, br=0, **k):
        self.n += 1
        self.back.append(dict(cell=cell, p=np.asarray(p, float), R=R, s=s, lods=lods, w=w, br=br, leaf=self.n, mir=self.g.random() < 0.5, **k))


def groups(P, W, n, seed, rounds=12):
    """n centres of the points P with weights W (k-means, always the same), returns (centres, member lists)."""
    g = np.random.default_rng(seed)
    n = min(n, len(P))
    c = [P[int(g.integers(len(P)))]]
    for _ in range(n - 1):                                                      # far from each other first
        d = np.min([((P - q) ** 2).sum(1) for q in c], 0) * W
        c.append(P[int(np.argmax(d * g.uniform(0.6, 1, len(P))))])
    c = np.array(c)
    for _ in range(rounds):
        k = np.argmin(((P[:, None] - c[None]) ** 2).sum(-1), 1)
        for i in range(n):
            m = k == i
            if m.any():
                c[i] = (P[m] * W[m, None]).sum(0) / W[m].sum()
    return c, [np.nonzero(k == i)[0] for i in range(n)]


# ---------------------------------------------------------------- climbers on a wall or fence

OUT, UP = np.array([0.0, -1.0, 0.0]), np.array([0.0, 0.0, 1.0])
SPECIES = {
    # cells with weights: adult, young, old; leaf metres = length of the blade of the largest leaves; gap = metres between nodes; stalk = metres; depth = how far the leaves stand off
    "ivy": dict(adult=(("ivy0", 4), ("ivy1", 5), ("ivy3", 4), ("ivy2", 0.7)), young=(("ivyy0", 2), ("ivyy1", 3), ("ivyy2", 1.5)), old=(("ivyo", 3), ("dry0", 1), ("dry1", 1)), patch="p_ivy", stem="bark", tipstem="wine", stalkc="wine",
                scale=(0.40, 1.0), gap=0.036, stalk=0.050, tilt=(0.25, 0.9), turn=0.55, kind="leaf", pair=False, big=0.092, small=0.040, old_share=0.045),
    "tsuta": dict(adult=(("tsuta0", 3), ("tsuta1", 4)), young=(("tsuta2", 2),), old=(("tsuta3", 3), ("dry0", 1)), patch="p_tsuta", stem="bark", tipstem="wine", stalkc="wine",
                  scale=(0.42, 1.12), gap=0.052, stalk=0.085, tilt=(0.30, 0.9), turn=0.38, kind="hang", pair=False, big=0.085, small=0.045, old_share=0.035),
    "skunk": dict(adult=(("skw0", 4), ("skw2", 2), ("skn0", 3), ("skn1", 3), ("skw1", 1)), young=(("sky", 1),), old=(("sko", 3), ("dry0", 0.6)), patch="p_skunk", stem="olive", tipstem="olive", stalkc="olive",
                  scale=(0.40, 0.98), gap=0.066, stalk=0.026, tilt=(0.05, 0.75), turn=0.50, kind="hang", pair=True, big=0.075, small=0.045, old_share=0.05),
    "bush": dict(adult=(("bush0", 4), ("bush1", 1.3)), side=(("bush2", 3), ("bush1", 0.6)), young=(("bush3", 1),), old=(("busho", 1),), patch="p_bush", stem="wine", tipstem="wine", stalkc="wine",
                 scale=(0.42, 1.12), gap=0.085, stalk=0.055, tilt=(0.25, 1.1), turn=0.6, kind="leaf", pair=False, big=0.105, small=0.058, old_share=0.04),
    "kudzu": dict(adult=(("kudzu0", 4), ("kudzu1", 2), ("kudzu2", 2)), side=(("kudzu1", 3), ("kudzu2", 1.4)), young=(("kudzuy", 1),), old=(("kudzuo", 1),), patch="p_kudzu", stem="olive", tipstem="olive", stalkc="olive",
                  scale=(0.36, 1.05), gap=0.13, stalk=0.11, tilt=(0.45, 1.3), turn=0.6, kind="hang", pair=False, big=0.10, small=0.06, old_share=0.05),
    "kara": dict(adult=(("kara0", 3), ("kara1", 2)), young=(("kara0", 1),), old=(("doku3", 1), ("dry1", 1)), patch="p_kara", stem="green", tipstem="green", stalkc="green",
                 scale=(0.30, 0.95), gap=0.080, stalk=0.040, tilt=(0.15, 0.9), turn=0.5, kind="hang", pair=False, big=0.09, small=0.05, old_share=0.04),
}


def pick(g, table):
    x = g.random() * sum(w for _, w in table)
    for n, w in table:
        x -= w
        if x <= 0:
            return n
    return table[-1][0]


class Climber(Growth):
    def __init__(self, seed, sp, W=2.0, H=1.40, both=False, wall=True):
        super().__init__(seed)
        self.sp, self.S, self.W, self.H, self.both, self.wall = sp, SPECIES[sp], W, H, both, wall
        self.br = 0
        self.front = []                                                          # centres of the leaves so far: they keep out of each other's light
        g = self.g
        self.waves = [(g.uniform(2, 9), g.uniform(2, 7), g.uniform(0, 6.3), g.uniform(0.3, 1)) for _ in range(6)]

    def bulge(self, x, z):
        """0 .. 1: where the mat stands far from the wall."""
        q = sum(a * math.sin(x * u + z * v + f) for u, v, f, a in self.waves) / sum(a for *_, a in self.waves)
        return min(1.0, max(0.0, 0.45 + 0.9 * q))

    def cling(self, x, z, ang, length, order=0, r=0.005, size=1.0, max_order=3, up=0.35, over=0.0):
        """A shoot that holds to the wall with roots or discs (ivy, tsuta): starts at x, z in the direction ang (0 = +x, pi/2 = up)."""
        g, S, step = self.g, self.S, 0.040
        n = max(3, int(length / step))
        self.br += 1
        br = self.br
        want = ang * 0.6 + math.pi / 2 * 0.4 if order else math.pi / 2 + g.uniform(-0.5, 0.5)
        P, free = [np.array([x, -0.006 - 0.004 * order, z])], []
        for i in range(n):
            ang += g.gauss(0, 0.17) + up * 0.12 * (want - ang)
            p = P[-1]
            if abs(p[0]) > self.W / 2 - 0.10:                                    # stays on its piece of the wall
                ang += 0.5 * math.copysign(1, p[0]) * (1 if math.sin(ang) > 0 else -1) * (1 if math.cos(ang) * p[0] > 0 else 0)
            q = p + np.array([math.cos(ang), 0, math.sin(ang)]) * step
            top = self.H + over
            if q[2] > top:                                                       # over the edge of the coping it hangs free
                f = q[2] - top
                q = p + np.array([math.cos(ang) * step * 0.6, -step * 0.8, step * (0.35 - 0.25 * len(free))])
                free.append(i)
                if len(free) > 9:
                    break
            elif q[2] < 0.02:
                q[2] = 0.02
                ang = abs(ang) % math.pi
            else:
                q[1] = -0.006 - 0.03 * self.bulge(q[0], q[2]) * min(1.0, i / 6) - 0.004 * order
            P.append(q)
        P = np.array(P)
        L = step * (len(P) - 1)
        self.stem(P, r, r * 0.35 + 0.0004, S["stem"] if order < 2 else S["tipstem"], (0.0, 0.15 if not free else 0.6), br, order)
        gap = S["gap"] * g.uniform(0.9, 1.15) * (0.75 + 0.25 * size)
        s, side = g.uniform(0.2, 1.0) * gap, 1 if g.random() < 0.5 else -1
        while s < L:
            i = min(len(P) - 2, int(s / step))
            q = P[i] + (P[i + 1] - P[i]) * (s / step - i)
            old = (L - s)
            sz = size * min(1.0, 0.0 + S["scale"][0] + (S["scale"][1] - S["scale"][0]) * min(1.0, old / 0.40)) * g.uniform(0.82, 1.12)
            bare = order == 0 and s < 0.35 and g.random() < 0.65                 # old wood at the foot has few leaves
            if not bare:
                self.wall_leaf(q, unit(P[i + 1] - P[i]), side, sz, br, min(1.0, old / 0.30), w=0.05 if not free or i < free[0] else 0.25 + 0.05 * (i - free[0]))
            side = -side
            s += gap * (0.55 + 0.45 * sz / max(size, 0.1))
        s = g.uniform(0.10, 0.22) if order else g.uniform(0.18, 0.30)
        while order < max_order and s < L - 0.12:
            i = min(len(P) - 2, int(s / step))
            t = P[i + 1] - P[i]
            a = math.atan2(t[2], t[0]) + g.choice((-1, 1)) * g.uniform(0.55, 1.15)
            q = P[i]
            if g.random() < 0.9 - 0.15 * order:
                self.cling(q[0], q[2], a, (L - s) * g.uniform(0.35, 0.75) * (1.0 if order else 0.75), order + 1, max(0.0012, r * 0.55), size * g.uniform(0.80, 1.0), max_order, up, over)
            s += g.uniform(0.13, 0.26) * (1 + 0.35 * order)

    def spread(self, q, need, tries, reach):
        """The free place near q where a new leaf takes the least light from others (leaf mosaic)."""
        best = None
        F = self.front[-900:]
        A_ = np.array(F) if F else None
        for t in tries:
            p = q + t
            d = 1.0 if A_ is None else float(np.min(np.hypot(A_[:, 0] - p[0], A_[:, 1] - p[2])))
            if best is None or d > best[0]:
                best = (d, p)
            if d > need:
                break
        return best

    def wall_leaf(self, q, t, side, sz, br, age, w=0.05, out=None):
        """One leaf of a climber: the stalk leaves the stem sideways, the blade looks to the light, its tip hangs."""
        g, S = self.g, self.S
        young = age < 0.45 and g.random() < 0.9
        old = not young and g.random() < S["old_share"] * (1.6 if q[2] < 0.5 else 0.8)
        cell = pick(g, S["young"] if young else S["old"] if old else S["adult"])
        s = sz * (1.25 if young and self.sp in ("skunk", "tsuta") else 1.0)
        L = cells()[cell].size[1] * s
        lat = np.cross(t, OUT) * side
        st = S["stalk"] * (0.45 + 0.65 * sz)
        face = 1.0
        if self.both and g.random() < 0.5:
            face = -1.0
        o = OUT * face
        tries = []
        for _ in range(6):
            v = lat * g.uniform(0.25, 1.0) + t * g.uniform(-0.1, 0.7) + UP * g.uniform(-0.1, 0.6) + o * g.uniform(0.25, 0.9)
            tries.append(unit(v) * st * g.uniform(0.7, 1.2))
        d, p = self.spread(q, L * 0.62, tries, st)
        b = self.bulge(p[0], p[2])
        off = (0.012 + 0.055 * b * min(1.0, age + 0.2)) if out is None else out
        if old:
            off *= 0.55
        yy = max(0.010 + 0.10 * L, -face * p[1] * 0.6 + off * g.uniform(0.7, 1.3))
        p = np.array([p[0], -face * yy, max(p[2], 0.45 * L + 0.01)])
        self.front.append((p[0], p[2] - L * 0.35))
        n = unit(o * 1.0 + UP * g.uniform(*S["tilt"]) + np.array([g.gauss(0, 0.30), 0, 0]))
        a = g.gauss(0, S["turn"])
        dn = -UP * math.cos(a) + np.array([1.0, 0, 0]) * math.sin(a) + lat * 0.25 * (1 - 0.6 * sz)
        y = unit(dn - n * dn.dot(n))
        if self.wall and face > 0:                                                # the tip may not go into the wall
            tip = p + y * L
            if tip[1] > -0.008:
                y = unit(y + OUT * (tip[1] + 0.012) / L)
        self.compound(cell, p, frame(y, n), s, q, br, w, old, young)

    def compound(self, cell, p, R, s, q, br, w, old, young):
        g, S = self.g, self.S
        dry = g.uniform(0.35, 0.7) if old else 1.0 if g.random() > 0.10 else g.uniform(0.75, 0.95)
        k = "dead" if cell.startswith("dry") else S["kind"]
        if self.sp not in ("bush", "kudzu"):
            self.leaf(cell, p, R, s, q, S["stalkc"], w, k, br, dry)
            return
        x, y, z = R[:, 0], R[:, 1], R[:, 2]
        side = S["old"] if old else S["young"] if young else S["side"]
        L = cells()[cell].size[1] * s
        rk = g.random()

        def let(c, o, a, sc, dip, stalk):
            d = unit(y * math.cos(a) + x * math.sin(a) - z * dip)
            self.leaf(c, o, frame(d, unit(z + x * math.sin(a) * -0.25 + np.array([g.gauss(0, 0.12), g.gauss(0, 0.12), g.gauss(0, 0.12)]))), sc, stalk, S["stalkc"], w, k, br, dry, rank=min(0.99, rk * g.uniform(0.85, 1.1)))
        if self.sp == "kudzu":                                                   # three broad leaflets (S 2.13)
            m = p + y * 0.022 * s / 0.8
            self.leaves_stalk(q, p, br, w)
            let(cell, m, g.gauss(0, 0.1), s, 0.15, p)
            for sg in (-1, 1):
                let(pick(g, side), p + x * sg * 0.004, sg * g.uniform(1.0, 1.35), s * 0.90, g.uniform(0.1, 0.45), None)
            return
        self.leaves_stalk(q, p, br, w)                                           # five leaflets, foot-shaped (S 2.9)
        let(cell, p + y * 0.016 * s, g.gauss(0, 0.1), s, 0.10, p)
        for sg in (-1, 1):
            a = sg * g.uniform(1.0, 1.25)
            h = p + (y * math.cos(a) + x * math.sin(a)) * 0.011 * s
            let(pick(g, side), h, sg * g.uniform(0.75, 1.0), s * 0.98 * (1.0 if young or old else 1.18), g.uniform(0.05, 0.35), p)
            let(pick(g, side), h, sg * g.uniform(1.75, 2.2), s * 0.74 * (1.0 if young or old else 1.18), g.uniform(0.15, 0.55), None)

    def leaves_stalk(self, q, p, br, w):
        self.ribs.append((np.asarray(q, float), np.asarray(p, float), 0.0032, self.S["stalkc"], w, br))

    def strand(self, p, d, length, order=0, r=0.0022, size=1.0, hang=0.30, off=0.035, up_tip=0.0, br_share=0.6, max_order=2, seekout=0.5, w=(0.05, 0.6), leaf_from=0.0, grow_up=False, flowers=0.0):
        """A shoot that hangs over an edge or climbs through a fence: d = first direction, hang = pull downwards per step (negative: climbs), off = distance it keeps from the face."""
        g, S, step = self.g, self.S, 0.045
        self.br += 1
        br = self.br
        d = unit(d)
        P = [np.asarray(p, float)]
        n = max(4, int(length / step))
        ph, tw = g.uniform(0, 6.28), g.uniform(5, 9)
        mine = off * g.uniform(0.5, 1.6)
        sgn = 1.0 if not self.both or g.random() < 0.5 else -1.0
        for i in range(n):
            t = i / n
            q = P[-1]
            v = d * 0.80 + np.array([g.gauss(0, 0.16), g.gauss(0, 0.10), g.gauss(0, 0.10)])
            if q[1] < 0.0 or self.both:
                v = v + UP * (-hang if t < 1 - up_tip else abs(hang) * 1.6)
                k = -mine * sgn - q[1]
                v[1] += k * 5.0 * seekout
            if self.both:                                                        # winds through the mesh
                v[1] += 0.35 * math.cos(ph + i * step * tw)
                v[0] += 0.12 * math.sin(ph + i * step * tw)
            elif q[2] < self.H - 0.01 and q[1] > -0.015:
                v[1] -= 0.5
            if abs(q[0]) > self.W / 2 - 0.12 and v[0] * q[0] > 0:
                v[0] *= -0.3
            if q[2] < 0.10 and v[2] < 0:
                v[2] *= -0.2
                v[1] -= 0.3
            d = unit(v)
            P.append(q + d * step)
        P = np.array(P)
        L = step * n
        self.stem(P, r, r * 0.45, S["stem"] if order == 0 else S["tipstem"], w, br, order + (0 if r > 0.0035 else 1))
        s, side = leaf_from + S["gap"] * g.uniform(0.3, 1.0), 1 if g.random() < 0.5 else -1
        while s < L:
            i = min(n - 1, int(s / step))
            q = P[i] + (P[i + 1] - P[i]) * (s / step - i)
            t = unit(P[i + 1] - P[i])
            old = L - s
            sz = size * (S["scale"][0] + (S["scale"][1] - S["scale"][0]) * min(1.0, old / 0.45)) * g.uniform(0.82, 1.12)
            wi = w[0] + (w[1] - w[0]) * s / L
            for z in ((-1, 1) if S["pair"] else (side,)):
                if g.random() < 0.93:
                    self.wall_leaf(q, t, z, sz * g.uniform(0.9, 1.08), br, min(1.0, old / 0.30), wi, out=abs(q[1]) + g.uniform(0.0, 0.03))
            if flowers and old > 0.12 and g.random() < flowers:
                self.flower(q, t, br, wi)
            side = -side
            s += S["gap"] * g.uniform(0.85, 1.2) * (0.5 + 0.5 * sz / max(size, 0.1))
        s = g.uniform(0.10, 0.35)
        while order < max_order and s < L - 0.15:
            if g.random() < br_share:
                i = min(n - 1, int(s / step))
                t = P[i + 1] - P[i]
                v = unit(t) + np.array([g.choice((-1, 1)) * g.uniform(0.6, 1.3), -0.4 * sgn, g.uniform(-0.2, 0.5)])
                self.strand(P[i], v, (L - s) * g.uniform(0.35, 0.8), order + 1, r * 0.75, size * g.uniform(0.82, 1.0), hang, off * 1.3, up_tip, br_share * 0.6, max_order, seekout, (w[0] + (w[1] - w[0]) * s / L, min(0.9, w[1] + 0.1)), flowers=flowers)
            s += g.uniform(0.16, 0.34)
        return P

    def flower(self, q, t, br, w):
        g = self.g
        if self.sp == "skunk":
            for _ in range(2 if g.random() < 0.4 else 1):
                f = -1.0 if self.both and q[1] > 0 else 1.0
                y = unit(np.array([g.gauss(0, 0.9), 0, g.uniform(-0.9, 0.7)]) + OUT * f * 0.35)
                p = q + OUT * f * g.uniform(0.035, 0.065)
                self.bloom(g.choice(("skfl0", "skfl1")), p, frame(y, unit(OUT * f + UP * g.uniform(0.1, 0.8) + np.array([g.gauss(0, 0.3), 0, 0]))), g.uniform(0.95, 1.25), w, br, foot=False)
        elif self.sp == "bush":
            y = unit(UP * 1.0 + OUT * g.uniform(0.3, 0.9) + np.array([g.gauss(0, 0.3), 0, 0]))
            p = q + y * 0.015
            self.stem([q, p + y * 0.03], 0.0014, 0.0012, "olive", (w, w + 0.05), br, 2)
            self.bloom("umb_side", p + y * 0.02, frame(y, unit(OUT + np.array([g.gauss(0, 0.6), 0, 0.2]))), g.uniform(0.9, 1.25), w, br, foot=True, cross=True)
            self.bloom("umb_top", p + y * 0.078, frame(unit(np.cross(y, (0.3, 1, 0.1))), y), g.uniform(0.85, 1.1), w, br, lv=0)

    def dark(self, n, d=(0.010, 0.022), s=(0.75, 1.0), lods=(0, 1), seed=1, dry=0.9):
        """Pictures of leaves close to the wall behind the real ones, only where the plant is dense."""
        P = np.array([l["p"] for l in self.leaves])
        W = np.array([l["L"] ** 2 for l in self.leaves])
        c, m = groups(P, W, n, seed)
        mean = np.median([W[k].sum() for k in m])
        for ci, k in zip(c, m):
            if W[k].sum() < 0.55 * mean:
                continue
            sc = self.g.uniform(*s) * 0.80
            h = cells()[self.S["patch"]].size
            x = max(-self.W / 2 + h[0] * sc / 2, min(self.W / 2 - h[0] * sc / 2, ci[0]))
            z = max(h[1] * sc * 0.47, min(self.H - h[1] * sc * 0.42, ci[2]))
            y = unit(UP + np.array([self.g.gauss(0, 0.25), 0, 0]))
            self.patch(self.S["patch"], (x, -self.g.uniform(*d), z), frame(y, OUT), sc, lods, 0.03, int(self.g.random() * 16), bow=0.0, belly=0.0, dry=dry)

    def far(self, n, seed=2, s=1.0, nu=2, nv=2, deep=0.5):
        """Level 2: the leaves gathered into n pictures of patches, at the places and with the sizes of the groups."""
        P = np.array([l["p"] for l in self.leaves])
        W = np.array([l["L"] ** 2 for l in self.leaves])
        c, m = groups(P, W, n, seed)
        h = cells()[self.S["patch"]].size
        for i, (ci, k) in enumerate(zip(c, m)):
            if len(k) < 2:
                continue
            e = np.sqrt(((P[k] - ci) ** 2 * W[k, None]).sum(0) / W[k].sum())
            sc = max(0.42, min(1.15, s * 3.6 * math.hypot(e[0], e[2]) / math.hypot(*h) + 0.10))
            y = unit(UP + np.array([self.g.gauss(0, 0.2), 0, 0]))
            f = -1.0 if self.both and ci[1] > 0 else 1.0
            self.patch(self.S["patch"], ci + OUT * f * 0.01 * (i % 3), frame(y, unit(OUT * f + UP * 0.2)), sc, (2,), 0.05, i, nu=nu, nv=nv, bow=0.25, belly=0.12)

    def litter(self, n, cells_=("dry0", "dry1", "doku5", "ivyo"), reach=0.22):
        """Fallen leaves and dust-brown ones caught at the foot."""
        g = self.g
        for _ in range(n):
            y = unit((g.gauss(0, 1), g.gauss(0, 1), g.uniform(-0.1, 0.1)))
            q = g.random() ** 1.7 * reach
            self.leaf(g.choice(cells_), (g.uniform(-0.9, 0.9) * self.W / 2, -0.035 - q, 0.012 + 0.03 * g.random() * (1 - q / reach)), frame(y, unit((g.gauss(0, 0.3), g.gauss(0, 0.3), 1))), g.uniform(0.55, 0.95), kind="dead", br=0,
                      w=0.0, dry=g.uniform(0.2, 0.6), rank=0.4 + 0.6 * g.random())


def with_wall(mb, W, H, **k):
    """openness() with the wall behind the plant: it takes the light from that side."""
    a, b = len(mb.co), len(mb.faces)
    q = [mb.v(p) for p in ((-W, 0.004, -0.02), (W, 0.004, -0.02), (W, 0.004, H), (-W, 0.004, H))]
    t = [mb.v(p) for p in ((-W, 0.004, H), (W, 0.004, H), (W, 0.12, H), (-W, 0.12, H))]
    mb.face(q, [(0, 0)] * 4, "IW_Concrete")
    mb.face(t, [(0, 0)] * 4, "IW_Concrete")
    PC.openness(mb, **k)
    del mb.co[a:], mb.faces[b:], mb.uvs[b:], mb.mats[b:], mb.lnor[b:], mb.cols[b:]


_grown = {}


def grown(key, make):
    if key not in _grown:
        _grown[key] = make()
    return _grown[key]


def fit(mb, v, lod, limit, **emit):
    """Writes a climber with at most `limit` triangles: level 0 cuts more leaves in the plain way and drops stalks, level 1 leaves more of them out and makes the rest larger. Never fewer leaves in level 0."""
    import nature_lib as NL
    f, keep, stalks = 1.0, emit.pop("keep", 0.50), emit.pop("petioles", 0.75)
    for _ in range(40):
        t = NL.MB()
        v.emit(t, lod, big=v.S["big"] * f, small=v.S["small"] * f, keep=keep, petioles=stalks, grow=1.0 + 0.62 * (1 - keep - 0.05), **emit)
        if t.tris() <= limit * 0.985:
            break
        if lod == 0:
            f, stalks = f * 1.05, stalks * 0.94
        else:
            keep *= 0.93
    mb.extend(t)


def vine(name, make, **emit):
    """Builder of a kit piece from a function that grows the plant once."""
    def build(mb, rng, lod):
        v = grown(name, lambda: make(name))
        fit(mb, v, lod, PC.LIMITS["shrub"][lod], **emit)
        with_wall(mb, 3.0, v.H, bend=0.25, reach=0.9, lo=0.06, rays=36)
    return build


def ivy(name, roots, seed_shoots, over=0.05, size=1.0, dark=12, far=22):
    def make(n):
        v = Climber(n, "ivy")
        g = v.g
        for x, k, ln in roots:
            for i in range(k):
                v.cling(x + g.uniform(-0.05, 0.05), 0.0, math.pi / 2 + (i - (k - 1) / 2) * 0.55 + g.uniform(-0.2, 0.2), ln * g.uniform(0.8, 1.1), 0, g.uniform(0.0045, 0.0085), size, 3, over=over)
        for x, z, a, ln in seed_shoots:
            v.cling(x, z, a, ln, 1, 0.003, size * 0.9, 2, over=over)
        v.litter(16)
        v.dark(dark)
        v.far(far)
        return v
    return make


def curtain(sp, tops, foot=(), size=1.0, dark=10, far=22, litter=12, flowers=0.0, heap=0, off=0.035, hang=0.30, after=None, darks=(0.75, 1.0)):
    """Comes over the wall from the garden behind and hangs down to the street. tops = (x, spread, shoots, longest), foot = (x, shoots, length) for shoots that climb from the ground,
    heap = shoots that lie on the coping and rise."""
    def make(n):
        v = Climber(n, sp)
        g = v.g
        for x, sprd, k, ln in tops:
            for i in range(k):
                q = max(-0.88, min(0.88, x + g.gauss(0, sprd)))
                far_ = abs(q - x) / (2.2 * sprd + 1e-6)                            # the middle of a curtain hangs lowest: a bib, not a fringe
                l_ = ln * (1.05 - 0.75 * min(1, far_)) * g.uniform(0.55, 1.10) + 0.22
                v.strand((q, g.uniform(0.06, 0.14), v.H + g.uniform(0.005, 0.05)), (g.gauss(0, 0.35), -1.0, 0.12), l_, 0, g.uniform(0.0018, 0.0034), size, hang, off, up_tip=0.14, flowers=flowers)
            for i in range(heap):
                q = max(-0.88, min(0.88, x + g.gauss(0, sprd)))
                v.strand((q, g.uniform(0.02, 0.12), v.H + 0.02), (g.gauss(0, 0.9), g.uniform(-0.5, 0.3), 0.5), g.uniform(0.18, 0.40), 1, 0.0018, size * 0.95, 0.03, 0.03, up_tip=0.9, br_share=0.2, flowers=flowers * 2.2, w=(0.15, 0.7))
        for x, k, ln in foot:
            for i in range(k):
                v.strand((x + g.gauss(0, 0.04), -0.03, 0.0), (g.gauss(0, 0.25), -0.05, 1.0), ln * g.uniform(0.6, 1.1), 0, g.uniform(0.0022, 0.0038), size * 0.92, -0.22, 0.02, br_share=0.45, w=(0.0, 0.35), leaf_from=0.10, flowers=flowers * 0.5)
        if after:
            after(v)
        v.litter(litter, cells_=("dry0", "dry1", "doku5", pick(g, v.S["old"])))
        v.dark(dark, s=darks)
        v.far(far)
        return v
    return make


def creeper(name, roots, shoots, over=0.06, size=1.0, dark=8, far=20):
    """Boston ivy: holds with discs, big leaves like tiles, long shoots that search over the bare wall (S 4.4)."""
    def make(n):
        v = Climber(n, "tsuta")
        g = v.g
        for x, k, ln in roots:
            for i in range(k):
                v.cling(x + g.uniform(-0.05, 0.05), 0.0, math.pi / 2 + (i - (k - 1) / 2) * 0.6 + g.uniform(-0.15, 0.15), ln * g.uniform(0.85, 1.1), 0, g.uniform(0.004, 0.007), size, 3, over=over)
        for x, z, a, ln in shoots:
            v.cling(x, z, a, ln, 1, 0.0028, size * 0.9, 2, over=over)
        v.litter(10, cells_=("dry0", "dry1", "tsuta3"))
        v.dark(dark)
        v.far(far)
        return v
    return make


def gourds(v):
    """Karasu-uri: green striped fruits on short stalks (S 4.4); the flowers are a piece of their own, for the night."""
    g = v.g
    L = [l for l in v.leaves if l["s"] > 0.6 and 0.35 < l["p"][2] < v.H + 0.05]
    for l in g.sample(L, min(5, len(L))):
        q = l["stalk"] if l["stalk"] is not None else l["p"]
        p = q + OUT * g.uniform(0.045, 0.075) + UP * -0.035
        v.stem([q, (q + p) / 2 + UP * 0.008, p + UP * 0.012], 0.0013, 0.0011, "green", (0.1, 0.3), l["br"], 2)
        v.bloom("gfruit", p, frame(UP + np.array([g.gauss(0, 0.12), 0, 0]), OUT), g.uniform(0.95, 1.2), 0.25, l["br"], lv=1, cross=True, foot=True)


def report(name):
    v = _grown.get(name)
    if v:
        print("%s: %d stems, %d leaves, %d flowers and fruits, %d pictures" % (name, len(v.stems), len(v.leaves), len(v.blooms), len(v.back)))


def wall_piece(name, make, note, **emit):
    return PC.Piece(name, "vine_wall", vine(name, make, **emit), "shrub", height=1.40, note=note)


PIECES = [
    wall_piece("Tree_VineWall", ivy("Tree_VineWall", [(-0.50, 3, 1.8), (0.42, 3, 1.6)], [(0.0, 0.5, 1.2, 0.6)]), "ivy (Hedera rhombea) from the foot of a wall: old wood, leaf mosaic, young shoots over the coping"),
    wall_piece("Tree_VineWall_B", curtain("bush", [(-0.28, 0.36, 12, 1.20), (0.62, 0.15, 5, 0.75)], [(0.20, 3, 0.8)], heap=7, flowers=0.06, dark=8, far=22), "yabugarashi (Cayratia japonica) hanging over a wall, five leaflets, flat umbels"),
    wall_piece("Tree_VineWall_C", curtain("skunk", [(0.22, 0.42, 17, 1.10), (-0.70, 0.12, 4, 0.6)], [(-0.25, 3, 1.1)], heap=5, flowers=0.11, dark=11, far=22), "hekusokazura (Paederia foetida) in flower over a wall"),
    wall_piece("Tree_VineWall_D", creeper("Tree_VineWall_D", [(-0.35, 3, 1.8), (0.5, 2, 1.7)], [(-0.1, 0.4, 1.7, 0.9), (0.5, 0.5, 2.4, 0.8), (-0.4, 0.7, 0.7, 0.8)]), "tsuta (Parthenocissus tricuspidata) from the foot of a wall"),
    wall_piece("Tree_VineWall_E", curtain("ivy", [(-0.15, 0.36, 15, 0.85), (0.72, 0.12, 5, 0.50)], [], heap=8, dark=10, far=20, off=0.03), "ivy that comes over the wall from the garden and hangs"),
    wall_piece("Tree_VineWall_F", curtain("kara", [(0.35, 0.34, 11, 1.10), (-0.60, 0.16, 4, 0.80)], [(-0.55, 3, 1.3)], heap=4, dark=9, far=20, after=gourds), "karasu-uri (Trichosanthes cucumeroides) with green fruits over a wall"),
]
KINDS = {"vine_wall": {"pieces": [p.name for p in PIECES if p.kind == "vine_wall"], "scale_clamp": [0.56, 1.3]}}
