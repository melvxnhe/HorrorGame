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
MAT = PC.leaf_material("IW_Plant_Herbs", "Herbs", trans=0.90, gloss=0.30, bump=1.0, sway=0.035, flutter=0.010, under=0.32, under_tint=(0.52, 0.61, 0.40), dust=0.08, variation=0.80, inside=0.74, facet=0.35)
PC._mine[MAT]["props"]["_Wrap"] = 0.90                               # only the sun knows it: vine walls stood at 0.76 to 0.85 of main's brightness by day while they were 1.3 to 1.5 beside lamps; light through the leaf (trans) and round it lifts the day alone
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
GRID = {0: (2, (0.0, 0.30, 0.66, 1.0)), 1: (2, (0.0, 0.46, 1.0)), 2: (1, (0.0, 0.50, 1.0)), 3: (1, (0.0, 1.0))}      # columns, rows: 12 or 10, 8 or 6, 4 or 3, 2 triangles


def hold(Y, side, ys, most, tip):
    """Least half widths at the rows ys whose straight lines hold the outline `side` at the heights Y (no edge of a triangle may cut a leaf: ROUND2, the kites of round 1). tip False: the last row is a point."""
    n = len(ys)
    q = [most] * n
    k = np.clip(np.searchsorted(ys, Y, side="right") - 1, 0, n - 2)
    f = (Y - np.array(ys)[k]) / np.diff(ys)[k]
    use = np.ones(len(Y), bool)
    if not tip:
        q[-1] = 0.0
        use = Y < ys[-1] - 0.045 * (ys[-1] - ys[0])
    for i in ([n - 1] if tip else []) + [0] + list(range(1, n - 1)) + list(range(n)):      # the ends first: the middle rows carry them
        if i == n - 1 and not tip:
            continue
        need = 0.0
        for a, w, o in ((k == i, 1 - f, i + 1), (k == i - 1, f, i - 1)):
            m = a & use & (w > 1e-3)
            if m.any():
                need = max(need, float(np.max((side[m] - q[o] * (1 - w[m])) / w[m])))
        q[i] = min(most, max(0.0, need))
    return q


class Shape:
    """A leaf bent softly: points, normals, faces, uvs, t (0 foot .. 1 tip). The outline is that of the picture (teeth, lobes, notch): the mesh always stands a little outside of it."""

    def __init__(self, name, lv, fold, droop, curl, twist, wave=0.0):
        c = cells()[name]
        x0, y0, x1, y1 = c.window
        used = [i for i, r in enumerate(c.rows) if r[1] > r[0]]
        st = c.size[1] / len(c.rows)
        yb, yt = y0 + used[0] * st, y0 + (used[-1] + 1) * st
        self.length = yt
        Y = np.array([y0 + (i + 0.5) * st for i in used])
        L, Rr = np.array([c.rows[i][0] for i in used]), np.array([c.rows[i][1] for i in used])
        cols, F_ = GRID[lv]
        ys = [yb + (yt - yb) * f for f in F_]
        best = None
        for tip in (True, False) if lv < 3 else (True,):
            w = [hold(Y, np.maximum(side, 0), ys, m, tip) for side, m in ((-L, -x0), (Rr, x1))]
            miss = max(float(np.max((side - np.interp(Y, ys, q))[Y < yt - 0.05 * (yt - yb)])) for side, q in zip((-L, Rr), w))
            area = sum((a + b) / 2 * d for q in w for a, b, d in zip(q, q[1:], np.diff(ys)))
            if miss < 0.0006 and (best is None or area < best[0] * 1.10):
                best = (area, w, tip)
        if best is None:                                                         # broader than its cell: the whole cell
            best = (0, [[-x0] * len(ys), [x1] * len(ys)], True)
        _, w, tip = best
        g = []
        for i, y in enumerate(ys):
            a, b = -w[0][i], w[1][i]
            g.append([(0.0, y)] if i == len(ys) - 1 and not tip else [(a, y), (min(max(0.0, a), b), y), (b, y)] if cols == 2 else [(a, y), (b, y)])
        fs = []
        for i in range(len(g) - 1):
            for j in range(cols):
                fs.append(((i, j), (i, j + 1), (i + 1, 0)) if len(g[i + 1]) == 1 else ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)))
        ids, pts = {}, []
        for i, r in enumerate(g):
            for j, p in enumerate(r):
                ids[(i, j)] = len(pts)
                pts.append(p)
        q = np.array(pts, float)
        W = max(1e-4, float(max(-L.min(), Rr.max())))
        flat = 0.0 if cols == 1 else 1.0

        def bent(x, y, k):
            s = y / yt
            a = droop * np.maximum(s, 0) ** 1.0 * 0.5
            yy, zz = y * np.sinc(a / math.pi), -y * np.sin(a)                   # a bow whose foot is level
            ax = np.minimum(np.abs(x), 1.15 * W)
            up = k * (fold * ax * ax / (ax + 0.25 * W) * 1.2) - curl * ax * ax / W + wave * W * np.sin(4.2 * s + (x > 0) * 1.9 + fold * 40) * (ax / W) ** 2      # a trough with a round floor, not one crease; the rim goes up and down
            tw = twist * s
            return np.stack([x * np.cos(tw) - up * np.sin(tw), yy + up * np.sin(a) * 0.6, zz + up * np.cos(tw) + x * np.sin(tw)], -1)
        e = 0.12 * W
        self.P = bent(q[:, 0], q[:, 1], flat)
        n = np.cross(bent(q[:, 0] + e, q[:, 1], 1.0) - bent(q[:, 0] - e, q[:, 1], 1.0), bent(q[:, 0], q[:, 1] + e, 1.0) - bent(q[:, 0], q[:, 1] - e, 1.0))
        self.N = n / np.linalg.norm(n, axis=1)[:, None]
        self.t = np.clip(q[:, 1] / yt, 0, 1)
        self.faces = [[ids[k] for k in f] for f in fs]
        uv = [c.uv(*p) for p in pts]
        self.uvs = [[(uv[i][0] + 1.0, uv[i][1]) for i in f] for f in self.faces]


BENDS = 8


def shape(name, lv, k, kind="leaf"):
    key = (name, lv, k % BENDS, kind)
    if key not in _shapes:
        g = random.Random("plants:shape:%s:%d:%s" % (name, k % BENDS, kind))
        f, d, c, t, w = {"leaf": ((0.05, 0.40), (0.25, 1.0), (0.0, 0.35), 0.18, 0.07), "flat": ((0.0, 0.18), (0.05, 0.4), (0.0, 0.3), 0.08, 0.04), "hang": ((0.05, 0.42), (0.35, 1.4), (0.0, 0.35), 0.35, 0.10),
                         "dead": ((0.2, 1.3), (0.6, 2.4), (-0.6, 0.9), 0.9, 0.2), "strap": ((0.15, 0.5), (0.5, 1.7), (0.0, 0.2), 0.5, 0.0)}[kind]
        _shapes[key] = Shape(name, lv, g.uniform(*f), g.uniform(*d), g.uniform(*c), g.uniform(-t, t), w)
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


def tape(mb, pts, wd, colour, face, w=0.0, ph=1.0):
    """A thin stem as a flat strip through its points (2 triangles per piece): for stems under 3 mm, where nobody sees the round."""
    pts = np.asarray(pts, float)
    n = len(pts)
    wi = np.broadcast_to(np.asarray(w, float), (n,))
    T = np.gradient(pts, axis=0)
    s = np.cross(T, face)
    s = s / np.maximum(np.linalg.norm(s, axis=1), 1e-9)[:, None]
    N = np.cross(s, T)
    N = (N / np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]).tolist()
    u0, v0, u1, v1 = strip_uv(colour)
    k = len(mb.co)
    for p, q in zip(pts, s):
        mb.co.append(tuple((p - q * wd / 2).tolist()))
        mb.co.append(tuple((p + q * wd / 2).tolist()))
    for i in range(n - 1):
        a, b = (v0, v1) if i % 2 == 0 else (v1, v0)
        c, d = (1.0, 1.0 - float(wi[i]), 1.0, ph), (1.0, 1.0 - float(wi[i + 1]), 1.0, ph)
        mb.faces.append([k + 2 * i, k + 2 * i + 1, k + 2 * i + 3, k + 2 * i + 2])
        mb.uvs.append([(1 + u0, a), (1 + u1, a), (1 + u1, b), (1 + u0, b)])
        mb.mats.append(MAT)
        mb.lnor.append([N[i], N[i], N[i + 1], N[i + 1]])
        mb.cols.append([c, c, d, d])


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
        self.n = self.grp = 0                                                     # numbers of the leaves; of the compound leaf that is being made

    def leaf(self, cell, p, R, s, stalk=None, colour="green", w=0.1, kind="leaf", br=0, dry=1.0, size=None, rank=None, thick=0.0026):
        """p foot of the blade, stalk = point on the stem or None; size = metres that count for the choice of its level."""
        self.n += 1
        L = cells()[cell].size[1] * s
        rank, raw = rank if isinstance(rank, tuple) else (rank, None)             # raw = rank for the levels without stems
        self.leaves.append(dict(cell=cell, p=np.asarray(p, float), R=R, s=s, stalk=None if stalk is None else np.asarray(stalk, float), colour=colour, w=w, kind=kind, br=br, dry=dry, L=size or L, raw=raw,
                                k=self.g.randrange(BENDS), leaf=self.n, rank=self.g.random() if rank is None else rank, mir=self.g.random() < 0.5, thick=thick, grp=self.grp or -self.n))

    def stem(self, pts, r0, r1, colour, w=(0.0, 0.0), br=0, order=0, free=0.0):
        self.stems.append(dict(p=np.asarray(pts, float), r=(r0, r1), colour=colour, w=w, br=br, order=order))

    def bloom(self, cell, p, R, s, w=0.2, br=0, lv=1, cross=False, **k):
        self.blooms.append(dict(cell=cell, p=np.asarray(p, float), R=R, s=s, w=w, br=br, lv=lv, cross=cross, k=k))

    # ---- writing
    tapes = False                                                                # herbs: stems of order 2 as strips
    tall = False                                                                 # herbs whose stems are still there in the middle level

    def emit(self, mb, lod, half=False, big=0.055, small=0.030, keep=0.45, grow=1.28, sides=(4, 3, 3), stem1=0.0032, petioles=1.0, leaf1=None, tiny=0.030, stay=1.0, tol=0.004):
        """big, small, tiny = lengths of a leaf above which it gets 12, 8, 4 triangles (2 below). stay = share of the leaves of level 0 (the most hidden ones go first), petioles = share with a stalk, tol = metres a stem may
        differ from its line. half = share for the herbs away from the ways: all leaves of 2 triangles, larger."""
        ph = lambda d: PC.phase(d["br"], d.get("leaf", 0))                                           # noqa: E731
        for d in self.stems if lod < 2 else ():
            P, (r0, r1) = d["p"], d["r"]
            if d["order"] == 3:                                                  # the short side twig of a leaf that stands off
                if lod == 0:
                    tape(mb, P, 2.2 * r0, d["colour"], (0.2, -1.0, 0.3), np.linspace(*d["w"], len(P)), PC.phase(d["br"], 0))
                continue
            T = np.linspace(0, 1, len(P))
            if lod == 0 and d["order"] >= 0 and len(P) > 4:
                i = line_of(P, tol)
                P, T = P[i], T[i]
            if lod == 1:
                if max(r0, r1) < stem1:
                    continue
                i = sorted(set(list(range(0, len(P), 2)) + [len(P) - 1]))
                P, T = P[i], T[i]
            if half and half < 0.5 and self.back and len(self.blooms) < 8 and d["br"] % 5 > 1 and max(r0, r1) < 0.004:                     # their stems are in the picture
                continue
            if self.tapes and d["order"] == 2 or half and max(r0, r1) < 0.004:
                if len(P) > 3:
                    i = [0, len(P) - 1] if half and (max(r0, r1) < 0.002 or half < 0.5) else [0, len(P) // 2, len(P) - 1] if half else sorted({0, len(P) // 3, 2 * len(P) // 3, len(P) - 1})
                    P = P[i]
                a = (d["br"] * 2.39996) % 3.14159
                tape(mb, P, 2.1 * max(r0, r1), d["colour"], (math.cos(a), math.sin(a), 0.35), np.linspace(*d["w"], len(P)), PC.phase(d["br"], 0))
                continue
            r = r0 + (r1 - r0) * T
            r = np.maximum(r, 0.0045) if lod == 1 else np.maximum(r, 0.0011) if not self.tapes else r
            rod(mb, P, r, d["colour"], sides[min(d["order"], 2)] if lod == 0 else 3, w=d["w"][0] + (d["w"][1] - d["w"][0]) * T, ph=PC.phase(d["br"], 0))
        for q, p, wd, colour, w, br in self.ribs if lod == 0 and not half else ():
            ribbon(mb, q, p, wd, colour, np.array([0.1, -1.0, 0.5]), (w, w + 0.05), PC.phase(br, 0), sag=-0.10 * float(np.linalg.norm(p - q)))
        for d in self.leaves if lod < 2 else ():
            if lod == 0:
                lv, s = (0 if d["L"] > big else 1 if d["L"] > small else 2 if d["L"] > tiny else 3), d["s"]
                if half:                                                          # half = share of the leaves that stay, all plain and larger
                    if d["rank"] > half:
                        continue
                    lv, s = 3, s * min(1.36, half ** -0.52)
                elif stay < 1:
                    if d["rank"] > stay:
                        continue
                    s *= min(1.25, stay ** -0.45)
            else:
                if (d["rank"] if d["raw"] is None or self.tall else d["raw"]) > keep + 0.35 * min(1.0, max(0.0, d["L"] - small) / 0.06):
                    continue
                lv, s = 3 if (leaf1 is None or d["L"] < leaf1) else 2, d["s"] * grow
            R = d["R"]
            put(mb, shape(d["cell"], lv, d["k"], d["kind"]), d["p"], R, s, (d["w"] + 0.05, min(1.0, d["w"] + 0.25)), d["dry"], ph(d))
            if d["stalk"] is not None and lod == 0 and d["rank"] < petioles and not half:
                ribbon(mb, d["stalk"], d["p"] + R[:, 1] * 0.002, d["thick"], d["colour"], R[:, 2] + np.array([0, -0.3, 0.2]), (d["w"], d["w"] + 0.05), ph(d))
        for i, d in enumerate(self.blooms):
            if half and half < 0.5 and i % 5 > 2 and len(self.blooms) > 8:         # three fifths of the flowers or little leaves, larger
                continue
            if lod <= d["lv"]:
                s = d["s"] * (1.0 if lod == 0 else 1.12) * (1.18 if half and half < 0.5 and len(self.blooms) > 8 else 1.0)
                k = dict({"nu": 1, "nv": 1}, **d["k"]) if lod == 0 else dict(d["k"], nu=1, nv=1)
                card(mb, d["cell"], d["p"], d["R"], s, w=(d["w"], d["w"] + 0.15), ph=PC.phase(d["br"], 9), **k)
                if d["cross"] and lod == 0 and not half:
                    R = d["R"]
                    card(mb, d["cell"], d["p"], np.stack([R[:, 2], R[:, 1], -R[:, 0]], 1), s, w=(d["w"], d["w"] + 0.15), ph=PC.phase(d["br"], 9), **k)
        body = [d for d in self.back if 1 in d["lods"]] if half and half < 0.5 and lod == 0 else []      # light: the pictures of the middle level stand inside, plain leaves round them
        for d in body[:1] + body[-2:] if len(body) > 3 else body:
            card(mb, d["cell"], d["p"], d["R"], d["s"] * 0.94, 1, 1, w=(d["w"], d["w"] + 0.1), ph=PC.phase(d["br"], d["leaf"]), nz=d.get("nz", 0.25), mirror=d["mir"], dry=d.get("dry", 1.0), foot=d.get("foot", False))
        for d in self.back:
            if lod in d["lods"]:
                card(mb, d["cell"], d["p"], d["R"], d["s"], d.get("nu", 2), d.get("nv", 2), bow=d.get("bow", 0.2), belly=d.get("belly", 0.1), w=(d["w"], d["w"] + 0.1), ph=PC.phase(d["br"], d["leaf"]), nz=d.get("nz", 0.25), mirror=d["mir"], dry=d.get("dry", 1.0), foot=d.get("foot", False))

    def patch(self, cell, p, R, s, lods, w=0.08, br=0, **k):
        self.n += 1
        self.back.append(dict(cell=cell, p=np.asarray(p, float), R=R, s=s, lods=lods, w=w, br=br, leaf=self.n, mir=self.g.random() < 0.5, **k))


def line_of(P, tol):
    """Indices of the points a line needs to stay within tol of all of them (Douglas-Peucker)."""
    P = np.asarray(P, float)
    keep, todo = {0, len(P) - 1}, [(0, len(P) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        d = P[b] - P[a]
        q = P[a + 1:b] - P[a]
        t = np.clip(q @ d / max(d @ d, 1e-12), 0, 1)
        e = np.linalg.norm(q - t[:, None] * d, axis=1)
        k = int(np.argmax(e))
        if e[k] > tol:
            k += a + 1
            keep.add(k)
            todo += [(a, k), (k, b)]
    return sorted(keep)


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
    "kara": dict(adult=(("kara0", 3), ("kara1", 2), ("kara2", 3)), young=(("kara2", 1), ("kara0", 1)), old=(("doku3", 1), ("dry1", 1)), patch="p_kara", stem="green", tipstem="green", stalkc="green",
                 scale=(0.34, 1.04), gap=0.088, stalk=0.048, tilt=(0.15, 0.9), turn=0.5, kind="hang", pair=False, big=0.09, small=0.05, old_share=0.04),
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
        q = random.Random("rim:%s:%s" % (seed, sp))
        self.rim = [(q.uniform(0, 6.28), q.uniform(3.2, 5.0), q.uniform(0, 6.28), q.uniform(9.0, 14.0)) for _ in (0, 1)]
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
            if abs(p[0]) > self.side(p[0], p[2]) - 0.05:                                    # stays on its piece of the wall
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
        n = unit(o * 1.0 + UP * g.uniform(*S["tilt"]) + np.array([g.gauss(0, 0.36) + self.sideways(p[0]), 0, 0]))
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
        self.grp = self.n + 1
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

    def sideways(self, x):
        """How much a leaf at x turns to the end of the mat: seen along the fence it is a plant with leaves that face the eye, not a stack of edges."""
        e = max(0.0, abs(x) - (self.W / 2 - 0.34)) / 0.34
        return math.copysign(min(1.0, e) * self.g.uniform(0.2, 1.3), x) if e else 0.0

    def side(self, x, z):
        """How far to the side it may grow at the height z: the width of the piece minus 0 to 20 cm that change along the height, or the end of a mat would be a plumb line."""
        a, k, b, m = self.rim[int(x > 0)]
        return self.W / 2 - (0.20 if self.wall else 0.10) * (0.5 + 0.34 * math.sin(a + k * z) + 0.16 * math.sin(b + m * z))

    def fill(self, n, r=0.15, size=1.0, need=0.46, foot=0.0, deep=0.075, young=0.35, edge=0.06):
        """Closes the mat: leaves at the free places beside the shoots, large and far out in the middle, small, light and flat at the rim. foot = how much wider the mat is at the ground (metres).
        need = least distance of two leaves as a share of their length."""
        g, S = self.g, self.S
        Q, B, T = [], [], []
        for d in self.stems:
            P = d["p"]
            for a, b in zip(P, P[1:]):
                Q.append((a + b) / 2)
                B.append((d["br"], d["w"]))
                T.append(unit(b - a))
        Q = np.array(Q)
        many = 1.0 if self.sp not in ("bush", "kudzu") else 1.75                    # a leaf of three or five parts covers more
        F = [np.array(self.front).reshape(-1, 2)]
        new = []
        placed = 0
        for _ in range(n * 16):
            if placed >= n:
                break
            i = g.randrange(len(Q))
            q = Q[i]
            low = max(0.0, 1 - q[2] / 0.45)
            rr = r + foot * low
            a, d = g.uniform(0, 2 * math.pi), rr * math.sqrt(g.random())
            x, z = q[0] + d * math.cos(a), q[2] + d * math.sin(a) * (1.0 if q[2] < self.H - 0.1 else 0.7)
            if abs(x) > self.side(x, z) - edge * 0.6 or z < 0.03 or z > self.H + (0.10 if self.both or q[2] > self.H - 0.03 else -0.02):
                continue
            dd = (Q[:, 0] - x) ** 2 + (Q[:, 2] - z) ** 2
            near = float(np.min(dd)) ** 0.5
            if near > 0.15:
                continue
            inner = max(0.0, 1 - near / rr)
            light = (inner < 0.45 or z > self.H - 0.05) and g.random() < young or g.random() < 0.09
            old = not light and g.random() < S["old_share"] * (1.3 if z < 0.5 else 0.6)
            cell = pick(g, S["young"] if light else S["old"] if old else S["adult"])
            s = size * (0.62 + 0.50 * min(1.0, inner * 1.6)) * g.uniform(0.84, 1.18) * (0.95 if light else 1.0) * S["scale"][1]
            L = cells()[cell].size[1] * s
            c = np.array([x, z])
            k = need * L * many
            if any(len(f) and np.min(np.abs(f[:, 0] - x) + 0.9 * np.abs(f[:, 1] - z)) < k * 1.15 for f in (F[0],)) or any(abs(u - x) + 0.9 * abs(v - z) < k * 1.15 for u, v in new):
                continue
            new.append((x, z))
            b = self.bulge(x, z)
            face = -1.0 if self.both and g.random() < 0.5 else 1.0
            o = OUT * face
            off = 0.014 + deep * b * (0.35 + 0.65 * inner) + 0.10 * L
            nn = unit(o + UP * g.uniform(*S["tilt"]) + np.array([g.gauss(0, 0.34) + self.sideways(x), 0, 0]))
            a = g.gauss(0, S["turn"] * 0.85)
            dn = -UP * math.cos(a) + np.array([1.0, 0, 0]) * math.sin(a)
            y = unit(dn - nn * dn.dot(nn))
            p = np.array([x, -face * off, max(z + 0.38 * L, 0.45 * L + 0.01)])
            tip = p + y * L
            if self.wall and tip[1] > -0.010:
                y = unit(y + OUT * (tip[1] + 0.014) / L)
            q, br, w = self.reach_for(Q, B, p)
            self.compound(cell, p, frame(y, nn), s, q, br, 0.06 + 0.5 * w[1] * 0.5, old, light)
            placed += 1
        self.front += new
        return placed

    def reach_for(self, Q, B, p, stalk=0.075):
        """(point, number, wind) of the stem that carries a leaf whose blade begins at p: the nearest one; farther off than a stalk is long, a short twig grows from it (no leaf hangs in the air)."""
        i = int(np.argmin(((Q - p) ** 2).sum(1)))
        br, w = B[i]
        v = p - Q[i]
        d = float(np.linalg.norm(v))
        if d <= stalk:
            return Q[i], br, w
        e = Q[i] + v * (1 - stalk * 0.75 / d)
        m = (Q[i] + e) / 2 + UP * 0.10 * d
        self.stem([Q[i], m, e], 0.0013, 0.0010, self.S["tipstem"], (w[0], w[1]), br, 3)
        return e, br, w

    def twine(self, x, r, H, size=1.0, flowers=0.0, turn=1):
        """A shoot that winds round a post at x (radius r) and carries its leaves on it."""
        g, S = self.g, self.S
        self.br += 1
        br = self.br
        a0, pitch = g.uniform(0, 6.28), g.uniform(0.20, 0.27)
        step = pitch / 9
        n = int(H / step)
        P = np.array([[x + (r + 0.004) * math.cos(a0 + turn * i / 9 * 2 * math.pi), (r + 0.004) * math.sin(a0 + turn * i / 9 * 2 * math.pi), step * i] for i in range(n + 1)])
        self.stem(P, 0.0026, 0.0014, S["tipstem"], (0.0, 0.05), br, -1)           # -1: keeps all its points, it is round
        s = 0.05
        while s < H - 0.02:
            i = min(n - 1, int(s / step))
            q = P[i] + (P[i + 1] - P[i]) * (s / step - i)
            o = unit((q - (x, 0, q[2])) * (1, 1, 0))
            for sg in (-1, 1) if S["pair"] else (0,):
                v = unit(o * 1.0 + 0.55 * sg * np.cross(UP, o) + 0.4 * np.cross(UP, o) * g.gauss(0, 1))
                young = H - s < 0.25
                cell = pick(g, S["young"] if young else S["adult"])
                sz = size * (S["scale"][0] + (S["scale"][1] - S["scale"][0]) * min(1.0, (H - s) / 0.5)) * g.uniform(0.8, 1.1)
                nn = unit(v + UP * g.uniform(*S["tilt"]))
                y = -UP + v * 0.25 + 0.25 * np.array([g.gauss(0, 1), g.gauss(0, 1), 0])
                p = q + v * S["stalk"] * g.uniform(0.6, 1.0) + UP * 0.012
                self.compound(cell, p, frame(unit(y - nn * y.dot(nn)), nn), sz, q, br, 0.06, False, young)
            if flowers and g.random() < flowers * 2:
                self.flower(q, unit(P[i + 1] - P[i]), br, 0.05)
            s += S["gap"] * g.uniform(0.60, 0.95)

    def run_out(self, ends, size, off, hang, flowers=0.0):
        """Single shoots of 20 to 60 cm that run on along the coping beyond both ends and hang there, with small leaves: the mass ends ragged."""
        g, W = self.g, self.W
        for sg, room in zip((-1, 1), ends):
            for k in range(0 if room < 0.12 else 3 if room < 0.35 else 5):
                ln = room * g.uniform(0.45, 1.0)
                self.W = W + 2 * room + 0.4
                z = self.H + g.uniform(0.004, 0.03) if k % 3 else self.H - g.uniform(0.05, 0.30)
                y = g.uniform(0.02, 0.10) if k % 3 else -0.03
                self.strand((sg * (W / 2 - 0.22), y, z), (sg, -0.12 if k % 3 else -0.05, 0.05), ln + 0.18, 1, 0.0018, size * g.uniform(0.60, 0.85), hang * (0.25 if k % 3 else 0.12), off, up_tip=0.15, br_share=0.25, w=(0.05, 0.45), flowers=flowers)
                self.W = W

    def rank_hidden(self):
        """Who goes first when triangles run out: leaves that lie behind others (half chance, half how much stands before them)."""
        P = np.array([l["p"] + l["R"][:, 1] * l["L"] * 0.4 for l in self.leaves])
        r = np.array([l["L"] for l in self.leaves]) * 0.42
        for i, l in enumerate(self.leaves):
            if l["kind"] == "dead" and l["p"][2] < 0.06:
                l["rank"] = min(l["rank"], 0.45)
                continue
            f = -1.0 if self.both and P[i, 1] > 0.0 else 1.0
            m = (f * (P[:, 1] - P[i, 1]) < -0.008) & ((P[:, 0] - P[i, 0]) ** 2 + (P[:, 2] - P[i, 2]) ** 2 < (0.9 * r[i]) ** 2 + 0.4 * r * r)
            hid = min(1.0, m.sum() / 2.5) if not (self.both and f < 0) else min(1.0, 0.35 + m.sum() / 2.5)
            l["rank"] = float(0.38 * l["rank"] + 0.62 * hid * (0.7 + 0.3 * l["rank"]))
        G = {}
        for l in self.leaves:
            G.setdefault(l["grp"], []).append(l["rank"])
        for l in self.leaves:                                                    # a compound leaf goes as a whole
            l["rank"] = float(np.mean(G[l["grp"]])) + 1e-6 * l["leaf"]
        order = np.argsort([l["rank"] for l in self.leaves])
        for k, i in enumerate(order):                                            # shares are shares again
            self.leaves[int(i)]["rank"] = (k + 0.5) / len(order)

    def under(self, n, d=(0.012, 0.022), s=1.0, lods=(0, 1), seed=5, nu=1, nv=1, least=0.35, dry=0.95, mid=0.0, cover=0.0):
        """The inside of a closed mat: pictures of leaves that cover its whole area close to the wall; what one sees between the leaves in front is leaf, not wall. mid = share that hangs half way out.
        cover: no picture larger than the leaves before it can hide (fences: a bare one is a flat dark sheet with straight edges)."""
        P = np.array([l["p"] + l["R"][:, 1] * l["L"] * 0.4 for l in self.leaves])
        W = np.array([l["L"] ** 2 for l in self.leaves])
        c, m = groups(P, W, max(3, int(n * 0.55)), seed)                      # few and large: a small picture has leaves the size of confetti
        h = cells()[self.S["patch"]].size
        mean = np.median([W[k].sum() for k in m])
        for i, (ci, k) in enumerate(zip(c, m)):
            if len(k) < 3 or W[k].sum() < least * mean:
                continue
            e = np.sqrt(((P[k] - ci) ** 2 * W[k, None]).sum(0) / W[k].sum())
            sc = max(0.72, min(1.25, s * 3.3 * math.hypot(e[0], e[2]) / math.hypot(*h)))
            if cover:                                                            # a net of points over the picture: so many of them have a leaf before them, and half as many one behind
                while sc >= 0.52:
                    net = [(ci[0] + a * h[0] * sc, ci[2] + b * h[1] * sc) for a in (-0.42, -0.21, 0, 0.21, 0.42) for b in (-0.42, -0.21, 0, 0.21, 0.42)]
                    hid = [np.mean([bool(np.any((P[q, 0] - u) ** 2 + (P[q, 2] - v) ** 2 < 0.25 * W[q])) for u, v in net]) for q in (P[:, 1] < -0.008, P[:, 1] > 0.0)]
                    if hid[0] >= cover and hid[1] >= 0.5 * cover:
                        break
                    sc *= 0.92
                if sc < 0.52:
                    continue
            z = max(h[1] * sc * 0.46, min(self.H - h[1] * sc * 0.44, ci[2]) if self.wall else ci[2])
            x = max(-self.W / 2 + h[0] * sc / 2, min(self.W / 2 - h[0] * sc / 2, ci[0]))
            y = unit(UP + np.array([self.g.gauss(0, 0.5), 0, 0]))
            q = self.g.uniform(*d) + (0.45 * abs(ci[1]) if self.g.random() < mid else 0.0)
            f = -1.0 if self.both and ci[1] > 0 else 1.0
            self.patch(self.S["patch"], (x, -q * f, z), frame(y, OUT * f), sc, lods, 0.03, int(self.g.random() * 16), nu=nu, nv=nv, bow=0.0, belly=0.0, dry=dry)

    def leaves_stalk(self, q, p, br, w):
        if q is None:
            return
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
            if abs(q[0]) > self.side(q[0], q[2]) - 0.07 and v[0] * q[0] > 0:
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
            if self.sp in ("kara", "bush") and old < 0.6 and g.random() < 0.30:
                f = -1.0 if self.both and q[1] > 0 else 1.0
                y = unit(np.cross(t, OUT) * -side * 0.8 + t * 0.6 + OUT * f * g.uniform(0.1, 0.8))
                self.bloom("tendril", q, frame(y, unit(OUT * f + np.array([g.gauss(0, 0.5), 0, g.gauss(0, 0.5)]))), g.uniform(0.7, 1.15), wi, br, lv=0, foot=True, nz=0.3)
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
        L = [l for l in self.leaves if l["kind"] != "dead" and not (self.wall and l["p"][2] < 0.06)]            # not the fallen ones: they would lie there as a green strip
        P = np.array([l["p"] for l in L])
        W = np.array([l["L"] ** 2 for l in L])
        c, m = groups(P, W, n, seed)
        h = cells()[self.S["patch"]].size
        for i, (ci, k) in enumerate(zip(c, m)):
            if len(k) < 2:
                continue
            e = np.sqrt(((P[k] - ci) ** 2 * W[k, None]).sum(0) / W[k].sum())
            s = 1.35 if self.sp == "bush" else s                                 # its picture has the most gaps
            sc = max(0.42, min(1.30, s * 3.6 * math.hypot(e[0], e[2]) / math.hypot(*h) + 0.10))
            y = unit(UP + np.array([self.g.gauss(0, 0.2), 0, 0]))
            f = -1.0 if self.both and ci[1] > 0 else 1.0
            ci[2] = min(ci[2], max(P[:, 2].max() - h[1] * sc * 0.40, h[1] * sc * 0.3))                  # no taller than the near level
            self.patch(self.S["patch"], ci + OUT * f * 0.01 * (i % 3), frame(y, unit(OUT * f + UP * 0.2)), sc, (2,), 0.05, i, nu=nu, nv=nv, bow=0.25, belly=0.12)

    def litter(self, n, cells_=("dry0", "dry1", "doku5", "ivyo"), reach=0.22):
        """Fallen leaves and dust-brown ones caught at the foot."""
        g = self.g
        for _ in range(n):
            y = unit((g.gauss(0, 1), g.gauss(0, 1), g.uniform(-0.1, 0.1)))
            q = g.random() ** 1.7 * reach
            self.leaf(g.choice(cells_), (g.uniform(-0.9, 0.9) * self.W / 2, -0.035 - q, 0.012 + 0.03 * g.random() * (1 - q / reach)), frame(y, unit((g.gauss(0, 0.3), g.gauss(0, 0.3), 1))), g.uniform(0.55, 0.95), kind="dead", br=0,
                      w=0.0, dry=g.uniform(0.2, 0.6), rank=0.4 + 0.6 * g.random())


def with_wall(mb, W, H, power=0.62, most=1.0, **k):
    """openness() with the wall behind the plant: it takes the light from that side. power < 1: half of the sky is wall here, so the outer leaves count as free although they see less than those of a bush.
    most: the pictures of the far level shade nothing in the sun; a little less light for all of them keeps the change at 30 m between -14 % (evening) and +19 % (day)."""
    a, b = len(mb.co), len(mb.faces)
    q = [mb.v(p) for p in ((-W, 0.004, -0.02), (W, 0.004, -0.02), (W, 0.004, H), (-W, 0.004, H))]
    t = [mb.v(p) for p in ((-W, 0.004, H), (W, 0.004, H), (W, 0.12, H), (-W, 0.12, H))]
    mb.face(q, [(0, 0)] * 4, "IW_Concrete")
    mb.face(t, [(0, 0)] * 4, "IW_Concrete")
    PC.openness(mb, **k)
    del mb.co[a:], mb.faces[b:], mb.uvs[b:], mb.mats[b:], mb.lnor[b:], mb.cols[b:]
    for i, c in enumerate(mb.cols):
        if c is not None:
            mb.cols[i] = [(q[0] ** power * most, *q[1:]) for q in ([c] * len(mb.faces[i]) if isinstance(c[0], (int, float)) else c)]


_grown = {}


def grown(key, make):
    if key not in _grown:
        _grown[key] = make()
    return _grown[key]


def fit(mb, v, lod, limit, **emit):
    """Writes a climber with at most `limit` triangles. Level 0 gives up in this order: soft bends of the smaller leaves (never the outline, never below 4 triangles), the leaves that lie hidden behind others, then the bend of the small
    ones, then stalks. Level 1 leaves more of the leaves out and makes the rest larger."""
    import nature_lib as NL
    keep, thin = emit.pop("keep", 0.50), emit.pop("stem1", 0.0032)
    emit.pop("petioles", None)

    def stage(n):
        a, b, c, d = (min(1.0, max(0.0, (n - q) / 12)) for q in (0, 12, 24, 36))
        f = 1.10 ** (12 * a)
        return dict(big=v.S["big"] * f, small=v.S["small"] * f, tiny=0.026 + 0.05 * c, stay=1.0 - 0.28 * b - 0.34 * d, petioles=1.0 - 0.45 * c, tol=0.004 + 0.004 * a + 0.006 * d)

    def write(n):
        t = NL.MB()
        if lod == 0:
            v.emit(t, 0, False, **stage(n), **emit)
        else:
            k = keep * 0.95 ** n
            v.emit(t, lod, False, big=v.S["big"], small=v.S["small"], keep=k, grow=1.0 + 0.62 * (1 - k - 0.05), stem1=thin * 1.05 ** n, **emit)
        return t
    lo, hi = 0, 48
    t = write(0)
    if t.tris() > limit * 0.985:
        while hi - lo > 1:                                                       # the first stage that fits
            m = (lo + hi) // 2
            if write(m).tris() <= limit * 0.985:
                hi = m
            else:
                lo = m
        t = write(hi)
    v.stage = getattr(v, "stage", {})
    v.stage[lod] = (hi if lo or hi < 48 else 0, t.tris(), limit)
    mb.extend(t)


def lighten(mb, power, least):
    """The lower and inner leaves of a mat on a fence keep some light: with the full measure they were one dead dark blot by day (C_low herbs 1)."""
    for i, c in enumerate(mb.cols):
        if c is not None:
            mb.cols[i] = [(least + (1 - least) * x[0] ** power, *x[1:]) for x in ([c] * len(mb.faces[i]) if isinstance(c[0], (int, float)) else c)]


def speckle(mb, k=0.30):
    """Every leaf gets its own share of light: without it the leaves of a mat in even shade melt into one dark body."""
    for i, c in enumerate(mb.cols):
        if c is not None:
            q = [c] * len(mb.faces[i]) if isinstance(c[0], (int, float)) else c
            n = int(round(q[0][3] * 255))
            h = ((n * 73 + 41) % 101) / 100.0
            mb.cols[i] = [(x[0] * (1 - k * h) if h > 0.35 else min(1.0, x[0] * (1 - k * 0.35) + k * 0.25), *x[1:]) for x in q]


def vine(name, make, **emit):
    """Builder of a kit piece from a function that grows the plant once."""
    def build(mb, rng, lod):
        v = grown(name, lambda: make(name))
        fit(mb, v, lod, PC.LIMITS["shrub"][lod], **emit)
        with_wall(mb, 3.0, v.H, power=(0.54, 0.54, 1.5)[lod], most=(1.0, 1.0, 0.62)[lod], bend=(0.12, 0.25, 0.25)[lod], reach=0.9, lo=0.06, rays=36)
        lighten(mb, 1.0, (0.33, 0.30, 0.0)[lod])
        if lod < 2:
            speckle(mb)
    return build


def ivy(name, roots, seed_shoots, over=0.05, size=1.0, dark=26, far=22, fill=(330, 0.13, 0.12)):
    def make(n):
        v = Climber(n, "ivy")
        g = v.g
        for x, k, ln in roots:
            for i in range(k):
                v.cling(x + g.uniform(-0.05, 0.05), 0.0, math.pi / 2 + (i - (k - 1) / 2) * 0.55 + g.uniform(-0.2, 0.2), ln * g.uniform(0.8, 1.1), 0, g.uniform(0.0045, 0.0085), size, 3, over=over)
        for x, z, a, ln in seed_shoots:
            v.cling(x, z, a, ln, 1, 0.003, size * 0.9, 2, over=over)
        v.fill(*fill[:2], size, foot=fill[2])
        v.under(dark)
        v.litter(12)
        v.far(far)
        v.rank_hidden()
        return v
    return make


def curtain(sp, tops, foot=(), size=1.0, dark=24, far=22, litter=10, flowers=0.0, heap=0, off=0.035, hang=0.30, after=None, fill=(200, 0.14, 0.0), W=2.0, H=1.40, trail=0, ends=(0.0, 0.0)):
    """Comes over the wall from the garden behind and hangs down to the street. tops = (x, spread, shoots, longest), foot = (x, shoots, length) for shoots that climb from the ground,
    heap = shoots that lie on the coping and rise, trail = single long shoots with small leaves that hang out of the lower edge,
    ends = metres that single shoots run on along the coping beyond the left and the right end (a mass is not cut off with a knife)."""
    def make(n):
        v = Climber(n, sp, W, H)
        g = v.g

        def at(x, sprd):                                                         # no shoot beyond the end of the piece, and none piled up there: the sides run out
            t = [x + g.gauss(0, sprd) for _ in range(9)]
            return next((q for q in t if abs(q) < v.W / 2 - 0.12), max(-v.W / 2 + 0.12, min(v.W / 2 - 0.12, x)))
        for x, sprd, k, ln in tops:
            for i in range(k):
                q = at(x, sprd)
                far_ = abs(q - x) / (2.2 * sprd + 1e-6)                            # the middle of a curtain hangs lowest: a bib, not a fringe
                l_ = ln * (1.05 - 0.75 * min(1, far_)) * g.uniform(0.55, 1.10) + 0.22
                v.strand((q, g.uniform(0.06, 0.14), v.H + g.uniform(0.005, 0.05)), (g.gauss(0, 0.35), -1.0, 0.12), l_, 0, g.uniform(0.0018, 0.0034), size, hang, off, up_tip=0.14, flowers=flowers)
            for i in range(heap):
                q = at(x, sprd)
                v.strand((q, g.uniform(0.02, 0.12), v.H + 0.02), (g.gauss(0, 0.9), g.uniform(-0.5, 0.3), 0.5), g.uniform(0.18, 0.40), 1, 0.0018, size * 0.95, 0.03, 0.03, up_tip=0.9, br_share=0.2, flowers=flowers * 2.2, w=(0.15, 0.7))
        for x, k, ln in foot:
            for i in range(k):
                v.strand((x + g.gauss(0, 0.04), -0.03, 0.0), (g.gauss(0, 0.25), -0.05, 1.0), ln * g.uniform(0.6, 1.1), 0, g.uniform(0.0022, 0.0038), size * 0.92, -0.22, 0.02, br_share=0.45, w=(0.0, 0.35), leaf_from=0.10, flowers=flowers * 0.5)
        if fill:
            v.fill(*fill[:2], size, foot=fill[2])
        for i in range(trail):                                                   # after the filling: they stay thin, and the lower edge is no longer cut with scissors
            x, sprd, _, ln = tops[i % len(tops)]
            q = max(-v.W / 2 + 0.10, min(v.W / 2 - 0.10, x + (i / max(1, trail - 1) - 0.5) * 2.6 * sprd + g.gauss(0, 0.05)))
            l_ = min(v.H * 0.93, (ln + 0.20) * g.uniform(0.95, 1.75))
            v.strand((q, g.uniform(0.04, 0.10), v.H + 0.02), (g.gauss(0, 0.5), -1.0, 0.1), l_, 1, g.uniform(0.0014, 0.0020), size * g.uniform(0.60, 0.82), hang * 1.3, off * 1.5, up_tip=0.10 if g.random() < 0.6 else 0.0, br_share=0.12, w=(0.10, 0.75), flowers=flowers)
        v.run_out(ends, size, off, hang, flowers)
        if after:
            after(v)
        v.under(dark)
        v.litter(litter, cells_=("dry0", "dry1", "doku5", pick(g, v.S["old"])))
        v.far(far)
        v.rank_hidden()
        return v
    return make


def creeper(name, roots, shoots, over=0.06, size=1.0, dark=24, far=20, fill=(200, 0.15, 0.12)):
    """Boston ivy: holds with discs, big leaves like tiles, long shoots that search over the bare wall (S 4.4)."""
    def make(n):
        v = Climber(n, "tsuta")
        g = v.g
        for x, k, ln in roots:
            for i in range(k):
                v.cling(x + g.uniform(-0.05, 0.05), 0.0, math.pi / 2 + (i - (k - 1) / 2) * 0.6 + g.uniform(-0.15, 0.15), ln * g.uniform(0.85, 1.1), 0, g.uniform(0.004, 0.007), size, 3, over=over)
        for x, z, a, ln in shoots:
            v.cling(x, z, a, ln, 1, 0.0028, size * 0.9, 2, over=over)
        v.fill(*fill[:2], size, foot=fill[2])
        v.under(dark)
        v.litter(10, cells_=("dry0", "dry1", "tsuta3"))
        v.far(far)
        v.rank_hidden()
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


def blossoms(v, n, seed):
    """The flowers of karasu-uri for one plant v, in its frame: white stars with a lace of threads 8 to 10 cm wide on a pale tube, open from dusk to dawn only (S 4.4). A Growth of its own: a piece for the night scene."""
    f = Growth(seed)
    g = f.g
    L = [l for l in v.leaves if l["s"] > 0.5 and 0.30 < l["p"][2] < v.H + 0.08 and not l["cell"].startswith("dry")]
    out = max(abs(l["p"][1]) for l in L)
    done = []
    for l in sorted(L, key=lambda l: g.random() - 0.8 * abs(l["p"][1]) / out - (0.55 * l["p"][2] / v.H + (0.5 if l["p"][1] < 0 else 0.0) if v.both else 0.0)):    # those of the outermost leaves first; on a fence most of them at the top and in front
        if len(done) >= n:
            break
        face = -1.0 if v.both and l["p"][1] > 0 else 1.0
        d = unit(OUT * face + UP * g.uniform(0.0, 0.45) + np.array([g.gauss(0, 0.32), 0, 0]))
        c = l["p"] + d * g.uniform(0.045, 0.070) + UP * g.uniform(-0.02, 0.03)
        if any(np.linalg.norm(c - q) < 0.13 for q in done):
            continue
        done.append(c)
        k, a = g.uniform(1.15, 1.45), g.uniform(0, 6.28)
        f.stem([c - d * 0.062 - UP * 0.010, c - d * 0.030 - UP * 0.003, c - d * 0.002], 0.0018, 0.0036, "ribbed", (0.25, 0.35), len(done), 0)
        x = unit(np.cross(d, (0.2, 0.1, 1.0)))
        y = np.cross(d, x)
        f.bloom("gfl", c, frame(x * math.cos(a) + y * math.sin(a), d), k, 0.35, len(done), lv=2, nu=2, nv=2, belly=0.22, bow=0.0)       # star and threads; they hang back a little
        f.bloom("gthr", c - d * 0.006, frame(x * math.cos(a + 0.63) + y * math.sin(a + 0.63), d), k * 1.02, 0.35, len(done), lv=0, nu=2, nv=2, belly=0.62, bow=0.0)       # a second net of threads behind them: the star stays one star
    f.S = v.S
    return f


def night_piece(name, source, make, n):
    """The flowers that belong to the climber `source` as a kit piece: same origin, turn and size as the climber."""
    def build(mb, rng, lod):
        f = grown(name, lambda: blossoms(grown(source, lambda: make(source)), n, name))
        f.emit(mb, lod, sides=(4, 4, 4))
        PC.openness(mb, reach=0.2, rays=24, floor=0.8)
    return PC.Piece(name, "night", build, "tuft", dist=(6, 16, 45), height=1.40, note="flowers of karasu-uri (Trichosanthes cucumeroides) on %s: night scene only" % source)


NIGHT_RUN = {"Plant_GourdFlowers_B": "herbs:run5.0", "Plant_GourdFlowers_C": "herbs:run5.1"}       # the wire fence at the crossing: lamp at 4 m, the walk of the player at 7 m


def run_part(name):
    """(Growth, x, y, z, yaw, ...) of one part of a fence of the chunk."""
    import wlib
    return next(q for q in climber_parts(wlib.load_layout()) if q[6] == name)


def night_run(name, part, n):
    """The flowers of one part of a karasu-uri fence, in the frame of that part."""
    def build(mb, rng, lod):
        f = grown(name, lambda: blossoms(run_part(part)[0], n, name))
        f.emit(mb, lod, sides=(4, 4, 4))
        PC.openness(mb, reach=0.2, rays=24, floor=0.8)
    return PC.Piece(name, "night", build, "tuft", dist=(6, 16, 45), height=1.40, note="flowers of karasu-uri (Trichosanthes cucumeroides) on the fence %s of Nature_WeedsHerbs: night scene only" % part)


def report(name):
    v = _grown.get(name)
    if v:
        print("%s: %d stems, %d leaves, %d flowers and fruits, %d pictures" % (name, len(v.stems), len(v.leaves), len(v.blooms), len(v.back)))


def wall_piece(name, make, note, **emit):
    return PC.Piece(name, "vine_wall", vine(name, make, **emit), "shrub", height=1.40, note=note)



# ---------------------------------------------------------------- climbers through a fence (chunk)

def fence(sp, W, H, inner, outer, foot=5.0, top=4.0, creep=0.0, size=1.0, flowers=0.0, dark=9.0, far=7.0, fill=(60, 0.17), deep=0.09, after=None, posts=(), front=0.5):
    """Winds up through the wires, searches over the top, falls back on both sides (S 2.9, 2.10, 2.13). foot, top, creep, dark, fill = shoots, pictures, leaves per metre; inner, outer = metres it may reach to the front and the back; posts = (x, radius) of the posts of the fence that a shoot winds round."""
    def make(n):
        v = Climber(n, sp, W, H, both=True, wall=False)
        g = v.g
        hill = [(g.uniform(-W / 2, W / 2), g.uniform(0.35, 0.8)) for _ in range(max(2, int(W * 1.2)))]          # it does not cover the fence evenly: stocks with heaps, wires between
        at = lambda: max(-W / 2 + 0.06, min(W / 2 - 0.06, g.gauss(*g.choice(hill)[:1], 0.30)))                   # noqa: E731
        for i in range(int(W * foot)):
            v.strand((at(), g.uniform(-0.10, 0.03), 0.0), (g.gauss(0, 0.35), 0, 1.0), H * g.uniform(0.55, 1.25), 0, g.uniform(0.0022, 0.0042), size, -0.24, 0.05, br_share=0.4, w=(0.0, 0.45), leaf_from=0.05, flowers=flowers)
        for i in range(int(W * top)):
            f = -1 if g.random() < 0.68 else 1
            v.strand((at(), 0.0, H + g.uniform(-0.05, 0.04)), (g.gauss(0, 0.5), 0.5 * f, 0.55), H * g.uniform(0.30, 0.85), 0, g.uniform(0.0018, 0.0030), size, 0.22, 0.10, up_tip=0.15, br_share=0.4, w=(0.15, 0.6), flowers=flowers * 1.5)
        for i in range(int(W * top * 0.5)):
            v.strand((at(), 0.0, H), (g.gauss(0, 0.8), g.gauss(0, 0.4), 0.9), g.uniform(0.18, 0.42), 1, 0.0018, size * 0.9, 0.05, 0.04, up_tip=0.9, br_share=0.1, w=(0.3, 0.8), flowers=flowers * 1.5)
        for i in range(int(W * creep)):
            x = at()
            v.strand((x, -0.05, 0.10), (g.gauss(0, 0.8), -1.0, 0.1), g.uniform(0.25, 0.7), 0, 0.0026, size, 0.05, inner * 1.2, br_share=0.4, w=(0.05, 0.3))
        v.fill(int(W * fill[0]), fill[1], size, foot=0.05, deep=min(deep, inner * 0.7))
        lim = lambda y, a, b: a - 0.12 * min(0.1, a - y) if y < a else min(y, b)                                  # noqa: E731  inside the strip that was cleared for it, stems and leaves alike
        for d in v.stems:
            d["p"][:, 1] = [lim(y, -inner + 0.02, outer - 0.01) for y in d["p"][:, 1]]
        for l in v.leaves:
            y = lim(l["p"][1], -inner + l["L"] * 0.35, outer - l["L"] * 0.15)
            l["p"] = np.array([l["p"][0], y, l["p"][2]])
            if l["stalk"] is not None:
                l["stalk"] = np.array([l["stalk"][0], lim(l["stalk"][1], -inner + 0.02, outer - 0.01), l["stalk"][2]])
        v.ribs = [(np.array([a[0], lim(a[1], -inner + 0.02, outer - 0.01), a[2]]), np.array([b[0], lim(b[1], -inner + 0.02, outer - 0.01), b[2]]), *r) for a, b, *r in v.ribs]
        for d in v.blooms:
            d["p"] = np.array([d["p"][0], lim(d["p"][1], -inner + 0.02, outer - 0.01), d["p"][2]])
        for k, (x, r) in enumerate(posts):
            v.twine(x, r, H * g.uniform(0.80, 1.0), size * 0.95, flowers, 1 if k % 2 else -1)
        if after:
            after(v)
        v.litter(int(W * 5), reach=min(0.3, inner))
        if dark:
            v.under(int(W * dark), d=(0.006, 0.030), s=1.0, mid=0.0, cover=0.72)
        v.far(int(W * far))
        v.rank_hidden()
        return v
    return make


# ---------------------------------------------------------------- herbs on the ground: templates in three levels, several of each kind and size

class Herb(Growth):
    """r = radius it covers, h = height."""
    tapes = True
    r = 0.15
    h = 0.2

    def lay_leaf(self, cell, stem, az, el, s, stalk, br, colour="green", w=0.2, kind="leaf", dry=1.0, roll=0.0, rank=None, thick=0.0026, droop=0.0, plain=False):
        """A leaf at a place of a stem, to the side az, el radians over the level."""
        d = np.array([math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)])
        p = np.asarray(stem, float) + d * stalk
        y = unit(d + np.array([0, 0, -droop]))
        z = UP + 0.25 * np.array([self.g.gauss(0, 1), self.g.gauss(0, 1), 0]) * 0.5
        if abs(y[2]) > 0.85:
            z = z - 0.8 * np.array([math.cos(az), math.sin(az), 0]) * math.copysign(1, y[2])
        R = frame(y, z)
        if roll:
            c, s_ = math.cos(roll), math.sin(roll)
            R = np.stack([R[:, 0] * c + R[:, 2] * s_, R[:, 1], R[:, 2] * c - R[:, 0] * s_], 1)
        self.leaf(cell, p, R, s, stem if stalk > 0.004 else None, colour, w, kind, br, dry, rank=rank, thick=thick, size=0.02 if plain else None)

    def stalk_line(self, p, d, length, bend=0.3, n=4, up=0.35):
        """Points of a stem that starts in the direction d and turns to the light."""
        g = self.g
        d, P = unit(d), [np.asarray(p, float)]
        for i in range(n):
            P.append(P[-1] + d * length / n)
            d = unit(d + UP * up / n + np.array([g.gauss(0, 1), g.gauss(0, 1), 0]) * bend / n)
        return np.array(P)

    def rank_at(self, t):
        """The leaves at the end of a stem are the last to go: no bare stem end above the leaves. The lower ones go a little sooner, so that the number stays."""
        u = self.g.random()
        return u * (0.0 if t > 0.965 else 1.0 if t > 0.80 else 1.6), u

    def dead_foot(self, n, r, cells_=("doku5", "dry0", "dry1", "horsed", "mugd")):
        g = self.g
        for _ in range(n):
            a, q = g.uniform(0, 6.28), r * math.sqrt(g.random())
            self.leaf(g.choice(cells_), (q * math.cos(a), q * math.sin(a), g.uniform(0.006, 0.018)), frame((math.cos(a + g.gauss(0, 1.5)), math.sin(a + g.gauss(0, 1.5)), g.uniform(-0.05, 0.12)), (g.gauss(0, 0.3), g.gauss(0, 0.3), 1)),
                      g.uniform(0.45, 0.85), kind="dead", w=0.0, dry=g.uniform(0.15, 0.6), br=0)

    def upright(self, cell, n, s, lods, x=0.0, z=0.0, spread=0.0, nu=2, nv=2, w=0.25, bow=0.35, turn=None, dry=1.0):
        """n side views of the plant through its middle."""
        t0 = self.g.uniform(0, math.pi) if turn is None else turn
        for i in range(n):
            a = t0 + i * math.pi / n + self.g.gauss(0, 0.12)
            f = np.array([math.cos(a), math.sin(a), 0.0])
            y = unit(UP + f * -0.12)
            R = frame(y, f)
            self.n += 1
            self.back.append(dict(cell=cell, p=f * spread * self.g.uniform(-1, 1) + UP * z, R=R, s=s, lods=lods, w=w, br=i, leaf=self.n, mir=self.g.random() < 0.5, nu=nu, nv=nv, bow=bow, belly=0.12, foot=True, dry=dry, nz=0.62 if cell.startswith("s_") else 0.25))   # tall herbs: light from the sky as on their leaves, or the side away from the sun is black

    def lying(self, cell, s, z, lods, nu=2, nv=2, tilt=0.12, w=0.1, belly=0.3, dry=1.0):
        a = self.g.uniform(0, 6.28)
        self.n += 1
        R = frame((math.cos(a), math.sin(a), self.g.gauss(0, tilt)), (self.g.gauss(0, tilt), self.g.gauss(0, tilt), 1))
        self.back.append(dict(cell=cell, p=np.array([0, 0, z]), R=R, s=s, lods=lods, w=w, br=7, leaf=self.n, mir=False, nu=nu, nv=nv, bow=0.0, belly=belly, dry=dry))


def disc(g, r, n, i, power=0.5):
    a = i * 2.39996 + g.gauss(0, 0.35)
    q = r * ((i + 0.5) / n) ** power * g.uniform(0.85, 1.12)
    return np.array([q * math.cos(a), q * math.sin(a), 0.0])


def dokudami(seed, H, r, n, bronze=0.15):
    """A colony: red stems in every direction, each with 4 to 7 heart leaves on stalks, one storey of leaves over the next; no flowers in August, dried spikes here and there (S 2.4)."""
    v = Herb(seed)
    g = v.g
    v.r, v.h = r + 0.04, H
    lop = [g.uniform(0, 6.28), g.uniform(0.15, 0.4)]
    for i in range(n):
        o = disc(g, r, n, i)
        q = np.hypot(o[0], o[1]) / r
        o *= 1 + lop[1] * math.cos(math.atan2(o[1], o[0]) - lop[0])
        ln = H * (1 - 0.38 * q * q) * g.uniform(0.62, 1.04)
        P = v.stalk_line(o, (o[0] / r * 0.55 + g.gauss(0, 0.16), o[1] / r * 0.55 + g.gauss(0, 0.16), 1.0), ln, 0.5, 3)
        v.stem(P, 0.0016, 0.0011, "wine", (0.0, 0.35), i, 2)
        k = max(3, int(ln / 0.041))
        a = g.uniform(0, 6.28)
        red = g.random() < bronze
        for j in range(k):
            t = 0.28 + 0.72 * (j + 0.6) / k if j < k - 1 else 1.0
            x = t * (len(P) - 1)
            m = min(len(P) - 2, int(x))
            q_ = P[m] + (P[m + 1] - P[m]) * (x - m)
            a += 2.4 + g.gauss(0, 0.4)
            top = (j + 1) / k
            s = (0.82 + 0.48 * math.sin(math.pi * min(1, top * 0.9 + 0.12))) * g.uniform(0.80, 1.12) * (0.62 if j == k - 1 else 1.0) * min(1.0, 0.75 + H)
            u = g.random()
            cell = "doku3" if t < 0.5 and u < 0.10 else "doku2" if u < (0.55 if red else 0.08) else g.choice(("doku0", "doku1", "doku4", "doku4"))
            v.lay_leaf(cell, q_, a, g.uniform(0.15, 0.75) * (0.6 + top), s, 0.026 * s * (1.2 - 0.6 * top) * (1 if j < k - 1 else 0.12), i, "wine", 0.12 + 0.25 * t, "leaf", 1.0 if g.random() > 0.08 else 0.7, droop=g.uniform(0.35, 0.8), roll=g.gauss(0, 0.2), plain=t < 0.62, rank=v.rank_at(t))
        if g.random() < 0.10:
            v.bloom("dspike", P[-1], frame(unit(UP + 0.2 * np.array([g.gauss(0, 1), g.gauss(0, 1), 0])), (math.cos(a), math.sin(a), 0.2)), 1.0, 0.35, i, lv=0, foot=True)
    v.dead_foot(3 + n // 5, r, ("doku5", "doku5", "dry1"))
    k = 2 * v.r / cells()["c_doku"].size[0]
    v.upright("c_doku", 3, k * 1.0, (1,), nu=1, nv=2, spread=0.03)
    v.lying("t_doku", 2 * r / cells()["t_doku"].size[0] * 1.05, H * 0.62, (1,), w=0.2)
    v.lying("t_doku", 2 * r / cells()["t_doku"].size[0] * 1.05, H * 0.62, (2,), nu=1, nv=1, w=0.2)
    v.upright("c_doku", 2, k * 1.05, (2,), nu=1, nv=1)
    return v


def mugwort(seed, H, r, n):
    """Yomogi: grooved stems that lean out, cut leaves in a spiral, large below, small and narrow on top, white felt under them; the lowest leaves withered (S 2.5)."""
    v = Herb(seed)
    g = v.g
    v.r, v.h = r + 0.30 * H, H
    for i in range(n):
        o = disc(g, r, n, i)
        q = np.hypot(o[0], o[1]) / max(r, 1e-3)
        ln = H * g.uniform(0.55, 1.05) * (1 - 0.15 * q)
        P = v.stalk_line(o, (o[0] / r * 0.45 + g.gauss(0, 0.14), o[1] / r * 0.45 + g.gauss(0, 0.14), 1.0), ln, 0.35, 4 if H > 0.35 else 3)
        v.stem(P, 0.0016 + 0.002 * H, 0.0012, "wine" if g.random() < 0.4 else "ribbed", (0.0, 0.6), i, 1)
        gap = 0.026 + 0.012 * H
        k = max(5, int(ln / gap))
        a = g.uniform(0, 6.28)
        for j in range(k):
            t = 0.08 + 0.92 * (j + 0.5) / k if j < k - 1 else 1.0
            a += 2.39996 + g.gauss(0, 0.2)
            old = H > 0.3 and t < 0.30
            if old and g.random() < 0.55:
                continue
            x = t * (len(P) - 1)
            m = min(len(P) - 2, int(x))
            q_ = P[m] + (P[m + 1] - P[m]) * (x - m)
            s = float(np.interp(t, (0, 0.35, 0.7, 1.0), (0.92, 1.15, 0.98, 0.62))) * g.uniform(0.82, 1.1) * min(1.0, 0.62 + 0.9 * H)
            u = g.random()
            cell = ("mugd" if u < 0.6 else "mugo") if old else "mug2" if t > 0.82 else "mug3" if u < 0.05 else "mugo" if u < 0.08 else g.choice(("mug0", "mug1"))
            v.lay_leaf(cell, q_, a, (1.15 if t > 0.95 else 0.75 if t > 0.8 else 0.55) * g.uniform(0.7, 1.3) - (1.1 if old else 0), s, 0.004, i, "ribbed", 0.1 + 0.5 * t, "dead" if old else "hang", 0.4 if old else 1.0, droop=g.uniform(0.1, 0.5) + (0.7 if old else 0), roll=g.gauss(0, 0.25), plain=old or t < 0.45, rank=v.rank_at(t))
    v.dead_foot(4, r + 0.08, ("mugd", "horsed", "dry0"))
    c = cells()["c_mug"].size
    k = max(H / c[1] * 1.05, 0.5)
    v.upright("c_mug", 3, k, (1,), nu=1, spread=0.04, w=0.35)
    v.upright("c_mug", 2, k * 1.05, (2,), nu=1, nv=2, w=0.35)
    return v


def commelina(seed, H, r, n):
    """Tsuyukusa: jointed stems that lie, root and rise at the end; two rows of leaves; after noon only the closed spathes (S 4.2)."""
    v = Herb(seed)
    g = v.g
    v.r, v.h = r + 0.06, H
    for i in range(n):
        a0 = i * 2.39996 + g.gauss(0, 0.4 if i % 3 else 2.0)
        o = disc(g, r * 0.55, n, i)
        mid = 0.45 if i % 3 == 0 else 1.0                                         # every third one is short and stands
        ln = (r * 1.0 + H * 0.4) * g.uniform(0.65, 1.1) * (0.5 + 0.5 * mid)
        P = v.stalk_line(o, (math.cos(a0) * mid, math.sin(a0) * mid, 0.35 + 0.5 * g.random()), ln, 0.7, 4, up=1.3 * H / 0.2 * g.uniform(0.6, 1.2))
        v.stem(P, 0.0018, 0.0013, "olive" if g.random() < 0.7 else "wine", (0.0, 0.4), i, 2)
        k = max(3, int(ln / 0.037))
        for j in range(k):
            t = 0.15 + 0.85 * (j + 0.7) / k if j < k - 1 else 1.0
            x = t * (len(P) - 1)
            m = min(len(P) - 2, int(x))
            q_, d = P[m] + (P[m + 1] - P[m]) * (x - m), P[m + 1] - P[m]
            az = math.atan2(d[1], d[0]) + (1 if j % 2 else -1) * g.uniform(0.6, 1.15)
            v.lay_leaf(g.choice(("comm0", "comm0", "comm1")), q_, az, g.uniform(0.2, 0.8), g.uniform(0.88, 1.24) * (0.8 if t < 0.3 else 1), 0.0, i, w=0.1 + 0.3 * t, kind="strap", droop=0.35, rank=v.rank_at(t))
        if g.random() < 0.45:
            v.bloom("spathe", P[-1], frame(unit(P[-1] - P[-2] + UP * 0.3), (math.cos(a0 + 1.4), math.sin(a0 + 1.4), 0.3)), 1.1, 0.4, i, lv=0, foot=True)
    v.dead_foot(3, r)
    c = cells()["c_comm"].size
    k = 2 * v.r / c[0] * 1.05
    v.upright("c_comm", 3, k, (1,), spread=0.03, nv=1)
    v.upright("c_comm", 2, k * 1.05, (2,), nu=1, nv=1)
    return v


def tall_stem(v, o, H, i, leaves, gap, scale, top=None, el=0.45, dead=0.24, colour="ribbed", lean=0.08, r0=0.0032, droop=0.45):
    """One stem of horseweed, goldenrod, fleabane: narrow leaves in a dense spiral."""
    g = v.g
    P = v.stalk_line(o, (g.gauss(0, lean), g.gauss(0, lean), 1.0), H, 0.22, 5, up=0.15)
    v.stem(P, r0, 0.0015, colour, (0.0, 0.75), i, 0 if H > 0.9 else 1)
    k = max(6, int(H * 0.96 / gap))
    a = g.uniform(0, 6.28)
    for j in range(k):
        t = 0.05 + 0.95 * ((j + 0.5) / k) ** 0.93 if j < k - 1 else 1.0          # closer together towards the top, the last ones upright round the tip
        a += 2.39996 + g.gauss(0, 0.12)
        old = t < dead * g.uniform(0.7, 1.3)
        if old and g.random() < 0.45:
            continue
        x = t * (len(P) - 1)
        m = min(len(P) - 2, int(x))
        q_ = P[m] + (P[m + 1] - P[m]) * (x - m)
        s = float(np.interp(t, (0, 0.3, 0.6, 1.0), scale)) * g.uniform(0.85, 1.12)
        v.lay_leaf("horsed" if old else g.choice(leaves), q_, a, (-0.9 if old else el * g.uniform(0.7, 1.4) + 6.0 * max(0.0, t - 0.88)), s * (0.8 if old else 1), 0.0, i, w=0.05 + 0.7 * t * t, kind="strap", dry=0.4 if old else 1.0, droop=droop * g.uniform(0.6, 1.4), roll=g.gauss(0, 0.3), rank=v.rank_at(t))
    return P


def horseweed(seed, H, n):
    """Oo-arechinogiku: a dull green bottle brush, bare or brown below, at the top the panicle with buff wool (S 2.8)."""
    v = Herb(seed)
    v.tall = True
    g = v.g
    v.r, v.h = 0.10 + 0.05 * n, H
    young = H < 0.55
    for i in range(n):
        o = disc(g, 0.045 * n, n, i) if n > 1 else np.zeros(3)
        h = H * (1.0 if i == 0 else g.uniform(0.55, 0.92))
        hb = h if young else h * g.uniform(0.78, 0.88)
        P = tall_stem(v, o, hb, i, ("horse0", "horse1"), 0.0125 if not young else 0.016, (0.75, 1.1, 1.0, 0.65 if young else 0.5), r0=0.0022 + 0.0016 * h)
        if not young:
            d = unit(P[-1] - P[-2])
            a = g.uniform(0, 6.28)
            v.bloom(g.choice(("hpan0", "hpan1")), P[-1] - d * 0.015, frame(d, (math.cos(a), math.sin(a), 0)), (h - hb) / 0.17, 0.8, i, lv=1, cross=True, foot=True, nz=0.6)
            for j in range(3):                                                    # side branches of the panicle further down
                a += 2.1
                q = P[-1] - d * 0.05 * (j + 1)
                v.bloom(g.choice(("hpan0", "hpan1")), q, frame(unit(d * 1.2 + np.array([math.cos(a), math.sin(a), 0])), (math.cos(a + 1.6), math.sin(a + 1.6), 0.2)), (h - hb) / 0.17 * 0.6, 0.75, i, lv=0, foot=True, nz=0.6)
    v.dead_foot(3, 0.10, ("horsed", "dry1"))
    c = cells()["s_horse"].size
    v.upright("s_horse", 2, H / c[1], (1, 2), nu=1, nv=3, spread=0.0 if n == 1 else 0.05, w=0.6, bow=0.1)
    if n > 1:
        v.upright("s_horse", 1, H / c[1] * 0.8, (1, 2), nu=1, nv=2, spread=0.08, w=0.6, bow=0.1)
    return v


def goldenrod(seed, H, n):
    """Seitaka-awadachisou: a stand of straight dark stems with lance leaves to the top; no yellow before October (S 4.3)."""
    v = Herb(seed)
    v.tall = True
    g = v.g
    v.r, v.h = 0.12 + 0.03 * n, H
    for i in range(n):
        o = disc(g, 0.05 + 0.028 * n, n, i)
        tall_stem(v, o, H * (g.uniform(0.62, 1.0) if i else 1.0), i, ("gold0", "gold0", "gold1"), 0.0175, (0.85, 1.12, 1.10, 0.74), el=0.35, dead=0.30, colour="olive" if g.random() < 0.6 else "wine", lean=0.05, r0=0.0035, droop=0.35)
    v.dead_foot(4, 0.14, ("horsed", "dry0"))
    c = cells()["s_gold"].size
    for k in range(min(n, 4)):
        v.upright("s_gold", 1, H / c[1] * (1.0 if k == 0 else g.uniform(0.7, 0.95)), (1, 2) if k < 3 else (1,), nu=1, nv=2, spread=0.03 + 0.02 * n, w=0.6, bow=0.1)
    return v


def fleabane(seed, H, n):
    """Himejoon: tired by August: leaning, forked in the last third, small daisies and brown heads side by side (S 4.3)."""
    v = Herb(seed)
    g = v.g
    v.r, v.h = 0.12 + 0.2 * H, H
    for i in range(n):
        o = disc(g, 0.05, n, i)
        h = H * (g.uniform(0.7, 1.0) if i else 1.0)
        P = tall_stem(v, o, h * 0.70, i, ("flea0", "flea1"), 0.034, (1.0, 1.0, 0.8, 0.5), el=0.6, dead=0.2, lean=0.16, r0=0.0024)
        for j in range(int(6 + 7 * h)):                                          # a loose white head that reads across the road
            t = 0.58 + 0.42 * (j + 1) / int(6 + 7 * h)
            x = t * (len(P) - 1)
            m = min(len(P) - 2, int(x))
            q = P[m] + (P[m + 1] - P[m]) * (x - m)
            a = j * 2.39996 + i
            B = v.stalk_line(q, (0.6 * math.cos(a), 0.6 * math.sin(a), 1.0), h * g.uniform(0.12, 0.30), 0.3, 2)
            v.stem(B, 0.0011, 0.0009, "ribbed", (0.6, 0.8), i, 2)
            for z in range(2 if g.random() < 0.6 else 1):
                e = unit(B[-1] - B[-2] + (0 if z == 0 else 0.9) * np.array([math.cos(a + 2), math.sin(a + 2), 0.2]))
                p = B[-1] + (e * 0.022 if z else 0)
                if z:
                    v.stem([B[-1] - e * 0.004, p], 0.0009, 0.0008, "ribbed", (0.8, 0.8), i, 2)
                u = g.random()                                                   # mid August: 48 % open, some of them with few rays, 17 % in bud and nodding, 35 % brown
                f = unit(e * 1.1 + UP * 0.4 + 0.55 * np.array([g.gauss(0, 1), g.gauss(0, 1), 0]))
                if u < 0.35:
                    v.bloom("flea_o", p - e * 0.010, frame(unit(e + 0.4 * np.array([g.gauss(0, 1), g.gauss(0, 1), -0.3])), (math.cos(a), math.sin(a), 0.1)), g.uniform(0.85, 1.05), 0.8, i, lv=0, foot=True)
                elif u < 0.52:
                    v.bloom("flea_b", p, frame(unit(e * 0.5 + np.array([math.cos(a + 1), math.sin(a + 1), 0]) * 0.8 - UP * g.uniform(0.2, 0.9)), (math.cos(a), math.sin(a), 0.1)), g.uniform(0.85, 1.1), 0.8, i, lv=0, foot=True)
                else:
                    v.bloom("flea_g" if u > 0.80 else "flea_f", p, frame(np.cross(f, (0.3, 1, 0.1)), f), g.uniform(0.88, 1.12), 0.8, i, lv=1, belly=g.uniform(-0.25, 0.45))
    v.dead_foot(3, 0.10, ("horsed", "dry1"))
    c = cells()["s_flea"].size
    v.upright("s_flea", 2 + (n > 2), H / c[1], (1, 2), nu=1, nv=2, spread=0.05, w=0.6, bow=0.1)
    return v


def pokeweed(seed, H):
    """Youshu-yamagobou: magenta forked stems, big soft leaves, hanging bunches from green to black (S 4.3)."""
    v = Herb(seed)
    v.tall = True
    g = v.g
    v.r, v.h = 0.34 * H + 0.1, H
    ln = H * 0.42
    P = v.stalk_line((0, 0, 0), (g.gauss(0, 0.12), g.gauss(0, 0.12), 1.0), ln, 0.35, 4)
    v.stem(P, 0.0085 * H + 0.002, 0.0055, "poke", (0.0, 0.3), 0, 0)
    a0 = g.uniform(0, 6.28)
    tips = [(P[-1], P[-1] - P[-2], a0 + k * 2.1 + g.gauss(0, 0.3), g.uniform(0.85, 1.15)) for k in range(3)] + [(P[k], P[k] - P[k - 1], a0 + 1.0 + 2.2 * k, 0.75) for k in (2, 3)]
    for b, (o, d, a, k) in enumerate(tips):
        L = H * 0.62 * k
        d, B, m0 = unit(unit(d) * 0.8 + np.array([math.cos(a), math.sin(a), 0]) * 0.9), [np.asarray(o, float)], 8
        for j in range(m0):                                                       # forks at every node, arches over with the weight of the bunches
            z = 1 if j % 2 else -1
            B.append(B[-1] + unit(d + 0.16 * z * np.array([-math.sin(a), math.cos(a), 0])) * L / m0)
            d = unit(d + UP * (0.20 if j < 3 else -0.22) + 0.10 * np.array([g.gauss(0, 1), g.gauss(0, 1), 0]))
        B = np.array(B)
        v.stem(B, 0.0052, 0.0013, "poke", (0.3, 0.7), b + 1, 0)
        nl = 13
        for j in range(nl):
            t = 0.06 + 0.94 * (j + 0.5) / nl if j < nl - 1 else 1.0
            x = t * m0
            m = min(m0 - 1, int(x))
            q = B[m] + (B[m + 1] - B[m]) * (x - m)
            az = a + j * 2.39996 + g.gauss(0, 0.3)
            s = float(np.interp(t, (0, 0.5, 1), (1.05, 0.95, 0.42))) * g.uniform(0.85, 1.12)
            v.lay_leaf(g.choice(("poke0", "poke1", "poke0")), q, az, g.uniform(-0.1, 0.5) + (0.5 if t > 0.9 else 0), s, 0.020 if j < nl - 1 else 0.005, b + 1, "poke", 0.3 + 0.4 * t, "hang", droop=0.45, roll=g.gauss(0, 0.2), rank=v.rank_at(t))
            if j in (5, 8) or (j == 3 and b % 2):
                f = np.array([math.cos(az + 2.6), math.sin(az + 2.6), 0])
                y = unit(f * 0.55 - UP) if j < 8 else unit(f + UP * 0.2)
                v.bloom("rac0" if j < 8 else "rac1", q, frame(y, unit(f + UP * 0.3 + 0.01)), g.uniform(0.9, 1.15), 0.5, b + 1, lv=1, cross=True, foot=True, nz=0.35)
    v.dead_foot(5, 0.2, ("doku3", "dry0", "kudzuo"))
    c = cells()["s_poke"].size
    k = H * 0.80 / c[1]
    v.upright("s_poke", 3, k, (1, 2), z=H * 0.18, spread=0.05, w=0.5)
    return v


def mat_of(seed, r, n, units, carpet, lift=0.030, share=(1, 1), pods=None, h=0.05):
    """Katabami, clover: a low mat of small three-part leaves, denser in the middle (S 2.7); the picture of a mat lies under them."""
    v = Herb(seed)
    g = v.g
    v.r, v.h = r, h
    lop = g.uniform(0, 6.28)
    for i in range(n):
        o = disc(g, r, n, i) * (1 + 0.25 * math.cos(i * 2.39996 - lop))
        q = np.hypot(o[0], o[1]) / r
        z = lift * (1.25 - 0.8 * q) * g.uniform(0.5, 1.25)
        f = unit(UP * 1.6 + np.array([o[0], o[1], 0]) / r * 0.55 + 0.30 * np.array([g.gauss(0, 1), g.gauss(0, 1), 0]))
        a = g.uniform(0, 6.28)
        v.bloom(g.choice(units), o + UP * z, frame((math.cos(a), math.sin(a), 0.0) - f * np.dot((math.cos(a), math.sin(a), 0.0), f), f), g.uniform(0.62, 1.12), 0.12, i, lv=0, belly=g.uniform(-0.2, 0.55))
        if i % 3 == 0 and q > 0.5:
            v.ribs.append((o * 0.75 + UP * 0.002, o + UP * z, 0.0022, "wine" if units[0] == "ox1" else "olive", 0.05, i))
    k = 2 * r / cells()[carpet].size[0]
    v.lying(carpet, k * 1.0, 0.007, (0,), nu=1, nv=1, tilt=0.0, w=0.02, belly=0.0, dry=0.95)
    v.lying(carpet, k * 1.08, lift * 0.55, (1,), nu=2, nv=2, tilt=0.03, w=0.05, belly=0.25)
    v.lying(carpet, k * 1.10, lift * 0.55, (2,), nu=1, nv=1, tilt=0.02, w=0.05, belly=0.0)
    return v


def spurge(seed, r, n, along=0.0):
    """Konishikiso: threads that press themselves to the asphalt in all directions, longest along the joint (local x) (S 2.6)."""
    v = Herb(seed)
    g = v.g
    v.r, v.h = r, 0.012
    t0 = g.uniform(0, 6.28)
    for i in range(n):
        a = t0 + i * 2 * math.pi / n + g.gauss(0, 0.22)
        k = 1 - along + along * abs(math.cos(a)) ** 1.5
        s = max(0.35, r * k * g.uniform(0.62, 1.05) / 0.130)
        y = np.array([math.cos(a), math.sin(a), 0.03])
        v.bloom(g.choice(("spurge0", "spurge0", "spurge1")), y * 0.004 + UP * (0.0035 + 0.0011 * i), frame(y, UP + 0.05 * np.array([g.gauss(0, 1), g.gauss(0, 1), 0])), min(1.35, s), 0.02, i, lv=0, foot=True, nv=2, nu=1)
    k = 2 * r / cells()["r_spu"].size[0] * (1 - 0.35 * along)
    v.lying("r_spu", k, 0.008, (1, 2), nu=1, nv=1, tilt=0.0, w=0.02, belly=0.0)
    return v


def plantain(seed, k, n, tails):
    """Oobako: a flat rosette that bears being stepped on, with rat-tails (S 4.2)."""
    v = Herb(seed)
    g = v.g
    v.r, v.h = 0.10 * k, 0.05 * k + (0.10 if tails else 0)
    for i in range(n):
        t = i / n
        v.lay_leaf(g.choice(("plan0", "plan0", "plan1")), (0, 0, 0.004), i * 2.39996 + g.gauss(0, 0.15), 0.12 + 0.75 * t, k * (1.1 - 0.45 * t) * g.uniform(0.85, 1.1), 0.028 * k * (1.1 - 0.5 * t), i, w=0.05 + 0.1 * t, droop=0.10, kind="flat", thick=0.005)
    for i in range(tails):
        a = g.uniform(0, 6.28)
        d = unit((0.5 * math.cos(a), 0.5 * math.sin(a), 1.0))
        v.bloom("ptail", (0, 0, 0.004), frame(d, (math.cos(a + 1.5), math.sin(a + 1.5), 0.1)), k * g.uniform(0.6, 1.0), 0.15, i, lv=0, cross=True, foot=True, nz=0.6)
    v.dead_foot(1, 0.08)
    v.lying("r_plan", 0.21 * k / cells()["r_plan"].size[0], 0.02 * k, (1, 2), nu=2, nv=2, tilt=0.0, w=0.05, belly=-0.3)
    return v


def runner(seed, L, n, size):
    """Kudzu that creeps over the ground: a hairy stem and broad leaves in threes on tall stalks (S 2.13)."""
    v = Climber(seed, "kudzu", 6.0, 3.0, both=False, wall=False)
    g = v.g
    v.r, v.h = L * 0.6, 0.32 * size
    P = [np.array([-L / 2, 0, 0.012])]
    a = g.uniform(-0.3, 0.3)
    m = 8
    for i in range(m):
        a += g.gauss(0, 0.25)
        P.append(P[-1] + np.array([math.cos(a), math.sin(a), 0]) * L / m + UP * (g.uniform(-0.004, 0.012)))
    P = np.array(P)
    P[:, 2] = np.clip(P[:, 2], 0.008, 0.05)
    v.stem(P, 0.0042, 0.0022, "olive", (0, 0.1), 0, 0)
    for j in range(n):
        x = (j + 0.5) / n * m
        i = min(m - 1, int(x))
        q = P[i] + (P[i + 1] - P[i]) * (x - i)
        az = math.atan2(*(P[i + 1] - P[i])[1::-1]) + (1 if j % 2 else -1) * g.uniform(0.5, 1.4)
        d = np.array([math.cos(az), math.sin(az), 0])
        h = g.uniform(0.10, 0.24) * size
        p = q + d * h * 0.55 + UP * h
        s = size * float(np.interp(j / n, (0, 0.6, 1.0), (1.0, 0.95, 0.45))) * g.uniform(0.85, 1.05)
        z = unit(UP + d * 0.35 + 0.2 * np.array([g.gauss(0, 1), g.gauss(0, 1), 0]))
        y = unit(d - z * d.dot(z))
        old = g.random() < 0.06
        v.compound("kudzuo" if old else "kudzuy" if j > n * 0.8 else pick(g, v.S["adult"]), p, frame(y, z), s, q, j, 0.25, old, j > n * 0.8)
    for k in range(3):
        v.patch("p_kudzu", (L * (-0.3 + 0.3 * k), g.uniform(-0.05, 0.05), 0.13 * size), frame((math.cos(k * 2), math.sin(k * 2), 0.1), UP + 0.2 * np.array([g.gauss(0, 1), g.gauss(0, 1), 0])), 0.42 * size, (1, 2) if k != 1 else (1,), 0.2, k)
    return v


# kind -> sizes: (height that counts for the choice, function of the seed) ; every size in VARIANTS plants
VARIANTS = 4
HERBS = {
    "doku": [(0.10, lambda s: dokudami(s, 0.11, 0.10, 8)), (0.18, lambda s: dokudami(s, 0.18, 0.15, 14)), (0.27, lambda s: dokudami(s, 0.27, 0.19, 20)), (0.36, lambda s: dokudami(s, 0.36, 0.21, 22))],
    "dokured": [(0.10, lambda s: dokudami(s, 0.10, 0.10, 8, 0.8)), (0.18, lambda s: dokudami(s, 0.17, 0.14, 13, 0.7))],
    "mug": [(0.12, lambda s: mugwort(s, 0.13, 0.05, 5)), (0.24, lambda s: mugwort(s, 0.25, 0.07, 8)), (0.40, lambda s: mugwort(s, 0.42, 0.09, 9)), (0.62, lambda s: mugwort(s, 0.64, 0.11, 9)), (0.95, lambda s: mugwort(s, 0.95, 0.14, 10))],
    "comm": [(0.12, lambda s: commelina(s, 0.12, 0.12, 9)), (0.22, lambda s: commelina(s, 0.21, 0.16, 14)), (0.32, lambda s: commelina(s, 0.31, 0.19, 17))],
    "horse": [(0.30, lambda s: horseweed(s, 0.32, 1)), (0.70, lambda s: horseweed(s, 0.75, 1)), (1.15, lambda s: horseweed(s, 1.15, 2)), (1.60, lambda s: horseweed(s, 1.60, 2))],
    "gold": [(0.45, lambda s: goldenrod(s, 0.48, 3)), (0.90, lambda s: goldenrod(s, 0.95, 4)), (1.40, lambda s: goldenrod(s, 1.40, 5))],
    "flea": [(0.35, lambda s: fleabane(s, 0.36, 2)), (0.60, lambda s: fleabane(s, 0.62, 3)), (0.90, lambda s: fleabane(s, 0.88, 3))],
    "poke": [(0.80, lambda s: pokeweed(s, 0.80)), (1.35, lambda s: pokeweed(s, 1.35))],
    "ox": [(0.03, lambda s: mat_of(s, 0.055, 15, ("ox0",), "r_ox")), (0.06, lambda s: mat_of(s, 0.095, 34, ("ox0", "ox0", "ox0", "ox1"), "r_ox", 0.04)), (0.10, lambda s: mat_of(s, 0.13, 52, ("ox0",), "r_ox", 0.05))],
    "oxred": [(0.03, lambda s: mat_of(s, 0.05, 14, ("ox1",), "r_oxr", 0.018)), (0.06, lambda s: mat_of(s, 0.085, 30, ("ox1", "ox1", "ox1", "ox0"), "r_oxr", 0.025))],
    "clover": [(0.05, lambda s: mat_of(s, 0.11, 36, ("clover0",), "r_clo", 0.045)), (0.10, lambda s: mat_of(s, 0.17, 60, ("clover0",), "r_clo", 0.06))],
    "spurge": [(0.03, lambda s: spurge(s, 0.085, 6, 0.35)), (0.05, lambda s: spurge(s, 0.14, 8, 0.45)), (0.08, lambda s: spurge(s, 0.18, 9, 0.2))],
    "plan": [(0.04, lambda s: plantain(s, 0.75, 8, 0)), (0.10, lambda s: plantain(s, 1.0, 10, 3)), (0.18, lambda s: plantain(s, 1.35, 12, 4))],
    "runner": [(0.25, lambda s: runner(s, 0.9, 8, 0.75)), (0.40, lambda s: runner(s, 1.1, 10, 0.95))],
}
CUTS = {"doku": (0.085, 0.052), "dokured": (0.085, 0.052), "mug": (0.2, 0.082), "comm": (0.2, 0.078), "horse": (0.3, 0.12), "gold": (0.3, 0.12), "flea": (0.3, 0.09), "poke": (0.11, 0.05), "plan": (0.3, 0.05), "runner": (0.12, 0.06)}
TINY = {"doku": 0.040, "dokured": 0.040, "mug": 0.055, "comm": 0.075, "horse": 0.12, "gold": 0.12, "flea": 0.07}            # shorter leaves are flat pictures of 2 triangles with their full outline
KEEP = {"doku": 0.26, "dokured": 0.26, "mug": 0.22, "comm": 0.28, "horse": 0.0, "gold": 0.10, "flea": 0.15, "poke": 0.55, "plan": 0.0, "runner": 0.6}


def herb_mesh(kind, size, k, lod, half=0):
    """MB of one template at one level, with its light measured. half: level 0 for places a little away from the way: that share of the leaves, all plain."""
    import nature_lib as NL
    name = "%s:%d:%d" % (kind, size, k)
    v = grown(name, lambda: HERBS[kind][size][1](name))
    mb = NL.MB()
    big, small = CUTS.get(kind, (0.06, 0.03))
    v.emit(mb, lod, half, big=big, small=small, keep=KEEP.get(kind, 0.3), grow=1.30, sides=(3, 3, 3), stem1=0.0030 if kind in ("horse", "gold", "poke") else 0.05, petioles=0.38, leaf1=0.13, tiny=TINY.get(kind, 0.045))
    PC.openness(mb, bend=0.35, reach=0.7, rays=32, lo=0.05, top=85)
    return v, mb


# ---------------------------------------------------------------- the chunk: every template once as numbers, put down as often as wanted

class Sheet:
    """The arrays of a mesh builder (all faces of the one leaf material)."""

    def __init__(self, mb):
        self.co = np.array(mb.co, np.float64).reshape(-1, 3)
        self.n = np.array([len(f) for f in mb.faces], np.int32)
        self.idx = np.array([i for f in mb.faces for i in f], np.int32)
        self.uv = np.array([q for u in mb.uvs for q in u], np.float32).reshape(-1, 2)
        nor = [([x] * len(f) if isinstance(x[0], (int, float)) else x) for f, x in zip(mb.faces, mb.lnor)]
        self.nor = np.array([q for x in nor for q in x], np.float64).reshape(-1, 3)
        col = [([x] * len(f) if isinstance(x[0], (int, float)) else x) for f, x in zip(mb.faces, mb.cols)]
        self.col = np.array([q for x in col for q in x], np.float32).reshape(-1, 4)
        assert set(mb.mats) <= {MAT}

    tris = property(lambda s: int((s.n - 2).sum()))


class Bulk:
    """Many sheets in one mesh."""

    def __init__(self):
        self.parts, self.k, self.tris = [], 0, 0

    def add(self, S, co, nor, col):
        self.parts.append((co, S.n, S.idx + self.k, S.uv, nor, col))
        self.k += len(co)
        self.tris += S.tris

    def to_object(self, name):
        import bpy
        import nature_lib as NL
        co, n, idx, uv, nor, col = (np.concatenate([p[i] for p in self.parts]) for i in range(6))
        co, uv = np.rint(co * 4096) / 4096, np.rint(uv * 16384) / 16384           # a quarter of a millimetre, an eighth of a pixel: the file packs much better
        me = bpy.data.meshes.new(name)
        me.vertices.add(len(co))
        me.vertices.foreach_set("co", co.astype(np.float32).ravel())
        me.loops.add(len(idx))
        me.loops.foreach_set("vertex_index", idx)
        me.polygons.add(len(n))
        me.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(n)[:-1]]).astype(np.int32))
        me.polygons.foreach_set("loop_total", n)
        me.update(calc_edges=True)
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.ravel())
        me.polygons.foreach_set("use_smooth", np.ones(len(n), bool))
        me.normals_split_custom_set(nor.astype(np.float32).tolist())
        me.color_attributes.new("Col", "BYTE_COLOR", "CORNER").data.foreach_set("color_srgb", col.astype(np.float32).ravel())
        me.update()
        me.materials.append(NL.material(MAT))
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob


def other_phase(col, br, lf):
    """The same leaves with other numbers: neighbours of one template do not swing or change their level together."""
    a = np.rint(col[:, 3] * 255).astype(int)
    out = col.copy()
    out[:, 3] = ((((a >> 4) + br) % 16) * 16 + ((a & 15) + lf) % 16) / 255.0
    return out


_sheets = {}


def template(kind, size, k):
    """(radius, height, [Sheet of level 0, 1, 2, of the plain level 0 and of the light level 0])"""
    key = (kind, size, k)
    if key not in _sheets:
        q = [herb_mesh(kind, size, k, lod) for lod in range(3)] + [herb_mesh(kind, size, k, 0, h) for h in (0.70, 0.26)]
        _sheets[key] = (q[0][0].r, q[0][0].h, [Sheet(mb) for _, mb in q])
    return _sheets[key]


# What grows where (S 3 "planting table"). Shares per group of places; the picks of neighbours hang together because field() changes slowly over the ground.
SEALED = {2, 3, 4, 5}                                         # pl_spots: ASPHALT, PAVING, LID, KERB
FLAT = {True: (("spurge", 46), ("oxred", 24), ("plan", 14), ("ox", 9), ("clover", 3), ("mug", 4)),                                       # joints of asphalt and paving (S 2.6, 2.7)
        False: (("ox", 30), ("plan", 22), ("clover", 16), ("spurge", 14), ("dokured", 8), ("oxred", 6), ("comm", 4))}
PLANT = {
    "dokudami": (("doku", 80), ("comm", 14), ("mug", 6)),
    "mugwort": (("mug", 62), ("comm", 11), ("flea", 17), ("gold", 10)),
    "fleabane": (("flea", 58), ("horse", 18), ("mug", 14), ("gold", 10)),
    "horse": (("horse", 66), ("flea", 24), ("poke", 10)),
    "gold": (("gold", 74), ("flea", 12), ("poke", 7), ("mug", 7)),
}


def field(x, y, seed, scale=2.6):
    """0 .. 1, changes slowly over the ground: colonies."""
    def h(i, j):
        return random.Random("plants:herbs:%d:%d:%d" % (seed, i, j)).random()
    u, v = x / scale, y / scale
    i, j = math.floor(u), math.floor(v)
    a, b = u - i, v - j
    a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
    return (h(i, j) * (1 - a) + h(i + 1, j) * a) * (1 - b) + (h(i, j + 1) * (1 - a) + h(i + 1, j + 1) * a) * b


def choose(table, x, y, g, seed):
    """One kind out of a table: 70 % the word of the place, 30 % chance."""
    f = field(x, y, seed)
    f = min(0.9999, max(0.0, 0.5 + (f - 0.5) * 1.75))                          # the middle values are too frequent
    u = f if g.random() < 0.72 else g.random()
    t = u * sum(w for _, w in table)
    for k, w in table:
        t -= w
        if t <= 0:
            return k
    return table[-1][0]


def detail(lay, P, H, behind):
    """behind = stands behind the fence of the railway. Which mesh is the near one, by the distance to the ways of the player (ROUND1B; the same measures as grass_town.detail): 0 every leaf bent (beside the walks of the game and at lamps), 3 plain leaves
    (beside a road near a walk), 4 light (beside the other roads), 1 the middle level, 2 the far level (more than 10 m from every road: nobody comes near)."""
    from grass_town import _dist, _segments
    line = lambda r: [q if isinstance(q, (list, tuple)) else q["pos"] for q in r]                        # noqa: E731
    walk = _dist(P, *_segments([line(lay["walk_route"]), line(lay["walk_route_2"])]))
    road = np.full(len(P), 1e9)
    for r in lay["roads"]:
        w = r["width"] / 2 + sum((r[k] or {}).get("width", 0) for k in ("sidewalk_left", "sidewalk_right")) / 2
        road = np.minimum(road, _dist(P, *_segments([r["polyline"]])) - w)
    lamp = np.full(len(P), 1e9)
    for l in lay["lamps"]:
        lamp = np.minimum(lamp, np.hypot(P[:, 0] - l["pos"][0], P[:, 1] - l["pos"][1]))
    tall = np.where(H > 0.5, 2.0, 0.0)
    out = np.where(road < 7 + tall, 1, 2)
    out = np.where(road < 2.2 + tall, 4, out)
    out = np.where((road < 2.0 + tall / 2) & (walk < 9), 3, out)
    out = np.where((out == 3) & behind, 4, out)
    out = np.where((out == 4) & (walk > 40), 1, out)                             # streets the walks of the game never come near
    out = np.where((out == 4) & behind & (H < 0.5), 1, out)                      # low ones behind the boards of the railway: seen over the fence only, from 3 m and more
    return np.where((walk < 4.2) & (road < 1.8) | (lamp < 4) & (road < 2.2) & (walk < 6), 0, out)


def plan_herbs(lay):
    """[(kind, size, variant, x, y, z, yaw, scale, mirror, spot, detail)] for every spot, and what stands between two dokudami of one wall foot."""
    import pl_spots as SP
    spots = SP.herb_spots(lay)
    xy = np.array([(s.x, s.y) for s in spots])
    out, taken = [], {}
    kudzu = [((r.a[0] + r.b[0]) / 2, (r.a[1] + r.b[1]) / 2, math.dist(r.a, r.b) / 2) for r in SP.climber_runs(lay) if r.kind == "kudzu"]
    shade = []

    def sow(kind, h, x, y, z, s, g):
        sizes = HERBS[kind]
        i = min(range(len(sizes)), key=lambda q: abs(math.log(sizes[q][0] / max(h, 0.02))))
        k = 1.0 if kind in ("spurge", "ox", "oxred", "clover") else min(1.22, max(0.80, h / sizes[i][0]))
        k *= g.uniform(0.90, 1.10)
        near = [taken.get((int(x // 3) + a, int(y // 3) + b), ()) for a in (-1, 0, 1) for b in (-1, 0, 1)]
        used = [q for c in near for q in c if q[0] == kind and q[1] == i and math.hypot(q[3] - x, q[4] - y) < 6]
        best = None
        for t in range(8):                                                       # no twin within 6 m that looks the same way
            v, yaw, mir = g.randrange(VARIANTS), g.uniform(0, 2 * math.pi), g.random() < 0.5
            d = min([9.0 if (q[2], q[6]) != (v, mir) else abs((yaw - q[5] + math.pi) % (2 * math.pi) - math.pi) for q in used] or [9.0])
            if best is None or d > best[0]:
                best = (d, v, yaw, mir)
            if d > 1.0:
                break
        _, v, yaw, mir = best
        if kind == "spurge" and s.away is not None and s.h < 0.05:                # along the joint
            yaw = math.atan2(s.away[1], s.away[0]) + (math.pi if g.random() < 0.5 else 0) + g.gauss(0, 0.12)
        rec = (kind, i, v, x, y, yaw, mir)
        taken.setdefault((int(x // 3), int(y // 3)), []).append(rec)
        out.append((kind, i, v, x, y, z, yaw, k, mir, s, h))
    for n, s in enumerate(spots):
        g = s.rng("herb")
        z, what = SP.ground(s.x, s.y, s.z)
        z = z if abs(z - s.z) < 0.12 else s.z
        sealed = what in SEALED
        h = s.h
        if s.kind in PLANT and h > 0.05:
            kind = choose(PLANT[s.kind], s.x, s.y, g, 1)
            if s.kind == "horse" and h < 0.25:
                kind = "horse"
            if kind == "poke" and (h < 0.7 or min(s.free or [0.5]) < 0.30):
                kind = "gold" if s.kind == "gold" else "horse"
            if kind == "gold" and h < 0.28:
                kind = "mug"
            if s.group in ("railway", "belt") and kind in ("mug", "gold", "comm") and h < 0.75 and any(math.hypot(s.x - a, s.y - b) < L + 2.5 for a, b, L in kudzu) and g.random() < 0.6 and min(s.free or [0.5]) > 0.2:
                kind = "runner"
            if sealed and h < 0.16 and kind in ("mug", "comm"):
                kind = "mug" if g.random() < 0.5 else "oxred"
        else:
            kind = choose(FLAT[sealed], s.x, s.y, g, 2)
            h = g.choice((0.03, 0.03, 0.05, 0.06, 0.09)) if kind in ("spurge", "ox", "oxred", "clover") else g.uniform(0.04, 0.12) if kind == "plan" else g.uniform(0.08, 0.13)
        sow(kind, h, s.x, s.y, z, s, g)
        if kind == "doku":
            shade.append(n)
    # a wall foot in the shade is one colony, not a row of tufts: plants between two neighbours that stand less than 1.1 m apart, on the same kind of ground
    D = xy[shade]
    done = set()
    for a, n in enumerate(shade):
        s = spots[n]
        g = s.rng("between")
        d = np.hypot(D[:, 0] - s.x, D[:, 1] - s.y)
        for b in np.argsort(d)[1:3]:
            m = shade[int(b)]
            t = spots[m]
            if d[b] > 1.15 or d[b] < 0.30 or (min(n, m), max(n, m)) in done or abs(s.z - t.z) > 0.06 or s.group != t.group:
                continue
            done.add((min(n, m), max(n, m)))
            for f in ((0.5,) if d[b] < 0.62 else (0.33, 0.67)):
                x, y = s.x + (t.x - s.x) * f + g.gauss(0, 0.03), s.y + (t.y - s.y) * f + g.gauss(0, 0.03)
                z, what = SP.ground(x, y, s.z)
                if what is None or what in SEALED or what >= SP.WALL or abs(z - s.z) > 0.08:
                    continue
                q = SP.Spot(id=s.id * 10 + 5, x=x, y=y, z=z, h=min(s.h, t.h) * g.uniform(0.65, 0.95), away=s.away, kind="dokudami", tall=False, group=s.group, chunk=s.chunk, planes=s.planes, free=[min(i, j) for i, j in zip(s.free or [0.5] * 8, t.free or [0.5] * 8)],
                            stems=[], size=None)
                sow("doku", q.h, x, y, z, q, g)
    D = detail(lay, np.array([(r[3], r[4]) for r in out]), np.array([r[10] for r in out]), np.array([r[9].group in ("railway", "belt") for r in out]))
    return [(*r[:10], int(d)) for r, d in zip(out, D)]


BINS = np.linspace(0, 2 * math.pi, 33)[:-1]


def lay_down(S, rec, SP, low):
    """Points, normals and colours of a template at its place: turned, pressed flat against walls and fences, the low ones on the ground under every corner."""
    kind, i, v, x, y, z, yaw, k, mir, s, d = rec
    co, nor = S.co * k, S.nor
    if mir:
        co, nor = co * (-1, 1, 1), nor * (-1, 1, 1)
    c, q = math.cos(yaw), math.sin(yaw)
    M = np.array([[c, -q, 0], [q, c, 0], [0, 0, 1.0]])
    co, nor = co @ M.T, nor @ M.T
    if s.free and min(s.free) < 0.499:                                            # walls
        lim = np.array([SP.reach(s, a) for a in BINS])
        r = np.hypot(co[:, 0], co[:, 1])
        a = (np.arctan2(co[:, 1], co[:, 0]) / (2 * math.pi) * 32) % 32
        j = a.astype(int) % 32
        L = lim[j] * (1 - (a - j)) + lim[(j + 1) % 32] * (a - j)
        L = np.maximum(L - 0.012, 0.006)
        soft = L * (1 - 0.28 * np.exp(-np.maximum(r / L - 0.72, 0) * 2.0))         # leaves near the wall crowd before it
        r2 = np.where(L > 0.48, r, np.where(r > 0.72 * L, np.minimum(soft, r), r))
        co[:, :2] *= (r2 / np.maximum(r, 1e-6))[:, None]
    co = co + (x, y, z)
    for nx, ny, e in s.planes or ():
        t = np.maximum(0, e + 0.01 - (co[:, 0] * nx + co[:, 1] * ny))
        co[:, 0] += nx * t
        co[:, 1] += ny * t
    if s.group == "railway" or s.group == "belt":
        for m in range(len(co)):
            co[m, :2] = SP.clear(co[m, 0], co[m, 1])
    if low:                                                                      # mats follow the ground
        g = np.array([SP.ground(a, b, z)[0] for a, b in co[:, :2]])
        g = np.where(np.abs(g - z) < 0.05, g, z)
        co[:, 2] += (g - z) + 0.003
    g = s.rng("tone")
    col = other_phase(S.col, g.randrange(16), g.randrange(16))
    col[:, 2] *= 1.0 - 0.22 * g.random() ** 2 - (0.10 if s.group in ("kerb", "edge", "edge_joint") else 0.0) * g.random()
    if mir:                                                                      # a mirrored sheet is turned round: both sides are drawn, the order of the corners does not matter
        pass
    return co, nor, col


RUNS = {5: "kara", 7: "bush", 9: "skunk", 10: "skunk", 12: "bush", 6: "bush"}       # instead of the morning glory of main (it belongs on green curtains: family flowers); the others stay kudzu
RAIL_KUDZU = (0, 1, 2, 3, 4)
COPING = ([(0.0, 0.26, 9, 0.66)], [(-0.30, 0.17, 6, 0.74), (0.34, 0.13, 4, 0.36)], [(0.22, 0.20, 7, 0.52), (-0.34, 0.12, 3, 0.78)], [(-0.05, 0.36, 10, 0.40)], [(0.30, 0.15, 5, 0.86), (-0.20, 0.22, 5, 0.42)])       # masses of ivy on a coping: no two forms alike


def wall_lines(lay):
    """[(a, b, kind)] of every straight piece of wall and fence of the layout and of the front walls of the lots."""
    import nature_lib as NL
    out = [(tuple(a), tuple(b), w["kind"]) for w in lay["walls"] for a, b in zip(w["polyline"], w["polyline"][1:])]
    return out + [(tuple(a)[:2], tuple(b)[:2], k) for a, b, _, k in NL.front_wall_lines(lay)]


def along(lines, x, y, ux, uy, kinds=None):
    """(metres to the end of the wall towards -u, towards +u, a, b, kind) of the wall that runs through x, y in the direction u; None if there is none."""
    best = None
    for a, b, k in lines:
        L = math.dist(a, b)
        if L < 0.3 or kinds and k not in kinds:
            continue
        dx, dy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        c, s = dx * ux + dy * uy, (x - a[0]) * dx + (y - a[1]) * dy
        off = abs((x - a[0]) * dy - (y - a[1]) * dx)
        if abs(c) > 0.985 and -0.1 < s < L + 0.1 and off < 0.30 and (best is None or off < best[0]):
            best = (off, (s, L - s) if c > 0 else (L - s, s), a, b, k)
    return best and (*best[1], *best[2:])


def climber_parts(lay):
    """[(Growth, x, y, z, yaw, wall?, name, triangles of the near mesh)] of all fences and copings; long runs in pieces of 2 to 2.7 m."""
    import pl_spots as SP
    from grass_town import _dist, _segments
    line = lambda r: [q if isinstance(q, (list, tuple)) else q["pos"] for q in r]                        # noqa: E731

    def room(r):
        """Triangles of the near mesh of a piece (2 to 2.7 m), by the distance to the ways of the player."""
        P = np.array([[(r.a[i] + r.b[i]) / 2 for i in (0, 1)]])
        walk = _dist(P, *_segments([line(lay["walk_route"]), line(lay["walk_route_2"])]))[0]
        road = min(_dist(P, *_segments([q["polyline"]]))[0] - q["width"] / 2 for q in lay["roads"])
        k = 1.0 if r.kind != "ivy" else 0.62
        return int(k * (6550 if walk < 10 and road < 4 else 4100 if road < 5 else 2400 if road < 13 else 1500))
    out, lines = [], wall_lines(lay)
    for r in SP.climber_runs(lay):
        L = math.dist(r.a, r.b)
        n = max(1, round(L / 2.4))
        yaw = math.atan2(r.side[0], -r.side[1])                                   # local -y looks to `side`
        for i in range(n):
            f = (i + 0.5) / n
            x, y = r.a[0] + (r.b[0] - r.a[0]) * f, r.a[1] + (r.b[1] - r.a[1]) * f
            name = "herbs:run%d.%d" % (r.id, i)
            w = L / n + (0.35 if n > 1 else 0.0)
            ux, uy = math.cos(yaw), math.sin(yaw)
            on = along(lines, x, y, ux, uy)
            if r.kind == "ivy":
                ends = tuple(max(0.0, min(0.55, q - 0.75 - 0.08)) for q in on[:2]) if on else (0.0, 0.0)
                make = curtain("ivy", COPING[r.id % len(COPING)], [], heap=6, dark=11, far=11, litter=6, off=0.03, size=1.2, fill=(110, 0.12, 0.0), W=1.5, H=r.top, trail=4, ends=ends)
                out.append((grown(name, lambda: make(name)), x + r.side[0] * 0.10, y + r.side[1] * 0.10, r.ground, yaw, True, name, room(r)))
                continue
            sp = "kudzu" if r.kind == "kudzu" and r.id != 6 else RUNS[r.id]
            rail = r.id in RAIL_KUDZU
            top = max(0.8, r.top - 0.06)
            posts = []
            if on and on[4] == "chainlink":                                       # the posts as streets_world.posts_along sets them: every 2.5 m at most, pipe of 6 cm
                a, b = on[2:4]
                m = math.ceil(math.dist(a, b) / 2.5)
                for q in range(m + 1):
                    px = (a[0] + (b[0] - a[0]) * q / m - x) * ux + (a[1] + (b[1] - a[1]) * q / m - y) * uy
                    if -w / 2 - (0.40 if i == 0 or i == n - 1 else 0.0) < px < w / 2 + (0.40 if i == 0 or i == n - 1 else 0.0) and (px, 0.03) not in posts and not (n > 1 and i > 0 and px < -L / n / 2) and not (n > 1 and i < n - 1 and px > L / n / 2):
                        posts.append((px, 0.03))
            make = {"kudzu": fence("kudzu", w, top, r.inner, r.outer, foot=4.2 if rail else 3.0, top=3.6 if rail else 2.6, creep=2.0 if rail else 0.4, size=1.0 if rail else 0.86, fill=(46, 0.20), dark=3.0 if rail else 6.0),
                    "skunk": fence("skunk", w, top, r.inner, r.outer, foot=4.5, top=3.5, flowers=0.11, fill=(90, 0.16)),
                    "bush": fence("bush", w, top, r.inner, r.outer, foot=3.2, top=2.6, flowers=0.07, size=1.08, fill=(48, 0.18)),
                    "kara": fence("kara", w, top, r.inner, r.outer, foot=3.6, top=3.0, fill=(44, 0.16), after=gourds, posts=posts)}[sp]
            out.append((grown(name, lambda: make(name)), x, y, r.ground, yaw, False, name, room(r)))
    return out


CHUNK, CELL = "Nature_WeedsHerbs", 7.5
FAR_ROOM = 2400                                               # climbers that stand more than 5 m from every way: the near mesh is a rich middle level, no stalks


def chunks(lay):
    import nature_lib as NL
    import pl_spots as SP
    import wlib
    wlib.reset_scene()
    cells_ = {}
    parts = plan_herbs(lay)
    runs = climber_parts(lay)

    def cell(x, y):
        return cells_.setdefault((math.floor(x / CELL), math.floor(y / CELL)), [Bulk(), Bulk(), Bulk()])
    count = {}
    for rec in parts:
        kind, i, v, x, y, first = rec[0], rec[1], rec[2], rec[3], rec[4], rec[10]
        r, h, sh = template(kind, i, v)
        low = kind in ("spurge", "ox", "oxred", "clover")
        c = cell(x, y)
        for lod in range(3):
            if lod == 2 and h * rec[7] < 0.09:
                continue                                                         # 9 cm are half a pixel row at 60 m; mats end with the middle level
            S = sh[first if lod == 0 else max(lod, 2 if first == 2 else 0)]
            c[lod].add(S, *lay_down(S, rec, SP, low))
        count[kind] = count.get(kind, 0) + 1
    for v, x, y, z, yaw, wall, name, room in runs:
        c, q = math.cos(yaw), math.sin(yaw)
        M = np.array([[c, -q, 0], [q, c, 0], [0, 0, 1.0]])
        b = cell(x, y)
        for lod in range(3):
            mb = NL.MB()
            fit(mb, v, 1 if lod == 0 and room <= FAR_ROOM else lod, (room, max(500, min(1500, int(room * 0.42))), 200)[lod])
            if wall:
                with_wall(mb, 3.0, v.H, power=(0.54, 0.54, 1.5)[lod], most=(1.0, 1.0, 0.62)[lod], bend=(0.12, 0.25, 0.25)[lod], reach=0.9, lo=0.06, rays=36)
            else:
                PC.openness(mb, bend=(0.15, 0.35, 0.35)[lod], reach=0.8, rays=36, lo=0.05)
                lighten(mb, (0.55, 0.55, 0.80)[lod], (0.38, 0.34, 0.15)[lod])
            if lod < 2:
                speckle(mb)
            S = Sheet(mb)
            b[lod].add(S, S.co @ M.T + (x, y, z), S.nor @ M.T, S.col)
        report(name)
    # a cell with next to nothing joins its neighbour
    for key in sorted(cells_, key=lambda k: cells_[k][0].tris):
        if cells_[key][0].tris > 500:
            continue
        near = [(cells_[q][0].tris, q) for q in ((key[0] + a, key[1] + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))) if q in cells_ and q != key and not isinstance(cells_[q], tuple) and len(cells_[q]) == 3]
        if near:
            q = min(near)[1]
            if len(cells_[q]) == 3 and not getattr(cells_[q][0], "guest", False):
                for a, b in zip(cells_[q], cells_[key]):
                    for co, n, idx, uv, nor, col in b.parts:
                        a.parts.append((co, n, idx + a.k, uv, nor, col))
                    a.k += b.k
                    a.tris += b.tris
                cells_[q][0].guest = True
                del cells_[key]
    obs, tris = [], [0, 0, 0]
    for n, key in enumerate(sorted(cells_)):
        for lod, b in enumerate(cells_[key]):
            if not b.parts:                                                      # a trio needs three meshes: the smallest thing there is
                b = cells_[key][1]
            obs.append(b.to_object("%s_%03d%s" % (CHUNK, n, ("_near", "_mid", "_away")[lod])))
            tris[lod] += b.tris
    from grass_town import Packed
    with Packed():
        path = wlib.export_fbx(os.path.join(wlib.WORLD_DIR, CHUNK + ".fbx"), obs)
    print("%s: %d plants %s, %d climbers, %d cells, triangles %s, largest near mesh %d" % (CHUNK, len(parts), dict(sorted(count.items())), len(runs), len(cells_), tris, max(c[0].tris for c in cells_.values())))
    print("%s: %.1f MB" % (path, os.path.getsize(path) / 1e6))
    return {CHUNK: {"tris": tris[0], "lod_tris": tris, "fbx": os.path.relpath(path, wlib.REPO), "lod_metres": [9, 24, 70]}}


GOURD = curtain("kara", [(0.35, 0.36, 11, 1.15), (-0.60, 0.18, 5, 0.90)], [(-0.55, 3, 1.3), (0.4, 2, 0.8)], heap=4, after=gourds, trail=4)
PIECES = [
    wall_piece("Tree_VineWall", ivy("Tree_VineWall", [(-0.62, 2, 1.5), (0.02, 3, 1.9), (0.60, 2, 1.3)], [(-0.2, 0.5, 1.2, 0.6)], size=1.25), "ivy (Hedera) from the foot of a wall: old wood, leaf mosaic, young shoots over the coping"),
    wall_piece("Tree_VineWall_B", curtain("bush", [(-0.28, 0.36, 8, 1.25), (0.62, 0.17, 4, 0.85)], [(0.20, 2, 0.8), (-0.45, 2, 0.7)], heap=5, flowers=0.09, size=1.12, fill=(88, 0.16, 0.05), trail=2), "yabugarashi (Cayratia japonica) hanging over a wall, five leaflets, flat umbels"),
    wall_piece("Tree_VineWall_C", curtain("skunk", [(0.22, 0.42, 16, 1.15), (-0.70, 0.14, 5, 0.7)], [(-0.25, 4, 1.1), (0.5, 3, 0.7)], heap=5, flowers=0.11, fill=(260, 0.13, 0.05), trail=5), "hekusokazura (Paederia foetida) in flower over a wall"),
    wall_piece("Tree_VineWall_D", creeper("Tree_VineWall_D", [(-0.45, 3, 1.8), (0.45, 3, 1.7)], [(-0.1, 0.4, 1.7, 0.9), (0.5, 0.5, 2.4, 0.8), (-0.4, 0.7, 0.7, 0.8)], size=1.15), "tsuta (Parthenocissus tricuspidata) from the foot of a wall"),
    wall_piece("Tree_VineWall_E", curtain("ivy", [(-0.15, 0.40, 15, 1.0), (0.72, 0.14, 5, 0.60)], [], heap=8, off=0.03, size=1.2, fill=(280, 0.13, 0.0), trail=6), "ivy that comes over the wall from the garden and hangs"),
    wall_piece("Tree_VineWall_F", GOURD, "karasu-uri (Trichosanthes cucumeroides) with green fruits over a wall"),
]
PIECES.append(night_piece("Plant_GourdFlowers", "Tree_VineWall_F", GOURD, 11))
PIECES += [night_run(k, part, 17) for k, part in NIGHT_RUN.items()]
KINDS = {"vine_wall": {"pieces": [p.name for p in PIECES if p.kind == "vine_wall"], "scale_clamp": [0.56, 1.3]}}


def wall_choice(lay):
    """{id: (piece, degrees, factor)} of every vine_wall as variants.py chooses it. The file counts when it was made with these six pieces; otherwise the same search runs here (it looks only at its own kind, so
    the later run over all kinds gives the same)."""
    import json
    P = list(KINDS["vine_wall"]["pieces"])
    with open(os.path.join(PC.PLACES_DIR, "variants.json"), encoding="utf-8") as f:
        d = json.load(f)
    walls = [q for q in lay["vegetation"] if q["kind"] == "vine_wall"]
    own = {q["id"]: (P[int(q.get("variant", 0)) % len(P)], 0.0, 1.0) for q in walls}
    if d["kinds"].get("vine_wall") == P:
        return {k: tuple(d["items"].get(k, v)) for k, v in own.items()}
    import variants as V
    kinds = V.Kinds()
    ps = [p for p in V.plants(kinds) if p.kind == "vine_wall"]
    V.neighbours(ps)
    V.solve(kinds, ps)
    return {p.id: (p.piece, p.yaw, p.scale) for p in ps}


def places(lay):
    """Layout/plants/night/herbs.json: the flowers at every Tree_VineWall_F that variants.py chooses. The folder night/ is for the night scene only (PlantPlaceFiles); herbs.json itself stays empty."""
    lo, hi = KINDS["vine_wall"]["scale_clamp"]
    it, rows = wall_choice(lay), []
    for q in lay["vegetation"]:
        if q["kind"] == "vine_wall" and it[q["id"]][0] == "Tree_VineWall_F":
            _, yaw, k = it[q["id"]]
            rows.append(("Plant_GourdFlowers", q["pos"][0], None, q["pos"][-1], q["facing"] + yaw, min(hi, max(lo, q["height"] * k / 1.40))))
    for k, part in NIGHT_RUN.items():
        _, x, y, z, yaw = run_part(part)[:5]
        rows.append((k, x, z, y, 180.0 - math.degrees(yaw), 1.0))                 # local -y looks out of the fence: bearing of that side
    os.makedirs(os.path.join(PC.PLACES_DIR, "night"), exist_ok=True)
    print("%s: %d places" % (PC.write_places("night/" + FAMILY, rows), len(rows)))
    return []
