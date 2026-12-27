"""pl_mound.py - the wood on the shrine mound (family M; Design/AssetQuality/plants/BRIEF.md, results/mound.md).

  Tree_Bamboo, _B, _C          clumps of moso for the kit (stations, scenery beside the railway)
  Nature_MoundTrees            the whole wood in cells of 7 m with _near / _mid / _away: bamboo, trees, undergrowth, floor (pl_mound_wood.py puts it together)

This file: material, mesh with cells, one culm of bamboo, the small plants of the shade, what lies on the floor. Every maker takes lod 0, 1, 2 (3) and a key of its own: same key, same plant.
Pictures: tex_mound.py (Plant_Mound). u of real geometry (culms, blades, single leaves, stems) is + 1, cards stay in 0..1; colours: R openness, G 1 - wind weight, B 1 - dryness, A phase.
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pl_common as PC  # noqa: E402
import atlas as A  # noqa: E402

FAMILY = "mound"
DAY_TINT = (0.70, 1.05, 0.50)                                          # green of the light that crosses a leaf: by day it is what makes the wood green (beside a lantern the red law of the shader eats it: 0.01 of G/R)
# little gloss: the mirrored sky lay as grey-blue milk over all shade by day (beside main the wood read as blue-grey, main's as green)
MAT = PC.leaf_material("IW_Plant_Mound", "Mound", trans=1.45, trans_tint=DAY_TINT, gloss=0.24, bump=1.0, sway=0.10, flutter=0.012, under=0.30, under_tint=(0.50, 0.62, 0.34), variation=0.55, inside=0.52, facet=0.45, give=0.10)


def tree_tone(want=1.16):
    """Colour of the material for the leaves of the trees builder: his pictures have a green to red of their own (1.33 to 1.41 on 2026-12-25), the wood wants the one of its own pictures (tex_mound.TEMPER), same luma.
    Read from his cells, so a new run follows when he changes them."""
    c = A.load_cells("TreeLeaf")
    m = np.mean([c[n].mean for n in ("shii_a", "shii_b", "cam_a", "cam_b", "oak_a", "zel_a")], axis=0)
    r = (0.299 * m[0] + 0.587 * m[1]) / (0.299 + 0.587 * want)
    return round(float(r / m[0]), 3), round(float(r * want / m[1]), 3), 1.0


# the leaves of the trees builder (his pictures) with the light of a wood: more light through the leaf, less gloss, one material for all species
TREE = PC.leaf_material("IW_Plant_MoundTree", "TreeLeaf", trans=1.40, trans_tint=DAY_TINT, gloss=0.20, bump=1.0, sway=0.045, flutter=0.010, under=0.40, under_tint=(0.44, 0.58, 0.25), variation=0.60, inside=0.50, facet=0.55, color=tree_tone())
for _m in (MAT, TREE):
    PC._mine[_m]["props"]["_Wrap"] = 0.80                             # only the sun knows it: by day light goes round the leaf, dusk and night stay
C = A.load_cells("Mound")
CULM_W, AGES, NODES = 48, 5, 4                                       # as in tex_mound.py
Z = np.array((0.0, 0.0, 1.0))


def unit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v) + 1e-12)


def lerp(a, b, t):
    return a + (b - a) * t


def smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- meshes

def new_mesh():
    import nature_lib as NL

    class Cells(NL.MB):
        """MB that remembers for every face the place (x, y) that decides about its cell (set mb.at before a part is made) and what it is: "l" leaves, "u" leaves of the undergrowth, "w" wood, "f" floor, "s" stone (mb.what)."""
        LISTS = ("faces", "uvs", "mats", "lnor", "cols", "where", "part", "own")

        def __init__(self):
            super().__init__()
            self.at, self.what, self.where, self.part = (0.0, 0.0), "l", [], []
            self.who, self.own = 0, []                                 # who = number of the plant that is being written (0: none); a cut takes whole plants of the undergrowth, never a part of a picture

        def face(self, *a, **k):
            super().face(*a, **k)
            self.where.append(self.at)
            self.part.append(self.what)
            self.own.append(self.who)

        def filled(self):
            """After lists were written directly (herbs' put()): fills where and part up."""
            n = len(self.faces) - len(self.where)
            self.where += [self.at] * n
            self.part += [self.what] * n
            self.own += [self.who] * n

        def only(self, keep):
            """Keeps the faces with these numbers."""
            for a in self.LISTS:
                old = getattr(self, a)
                setattr(self, a, [old[i] for i in keep])
    return Cells()


def strip_tube(mb, P, R, sides, age, v, cols, turn=0.0, mat=MAT):
    """Tube through the points P with radii R whose picture is a column of the culm strip: half way round and back, so it closes; v = one number per ring (nodes / 4)."""
    n = len(P)
    T = np.gradient(np.asarray(P), axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12
    ref = np.array((1.0, 0, 0)) if abs(T[0][2]) > 0.8 else Z
    a = np.array([turn + 2 * math.pi * j / sides for j in range(sides + 1)])
    u0, u1 = (age * CULM_W + 4) / 1024, ((age + 1) * CULM_W - 4) / 1024
    f = np.abs(((np.arange(sides + 1) / sides * 2 + 1) % 2) - 1)       # 0 1 0
    us = 1 + u0 + (u1 - u0) * (1 - f)
    rows, nors = [], []
    for i in range(n):
        s = unit(np.cross(ref, T[i]))
        b = np.cross(T[i], s)
        ref = np.cross(T[i], np.cross(ref, T[i])) if np.linalg.norm(np.cross(ref, T[i])) > 1e-3 else ref
        d = np.cos(a)[:, None] * s + np.sin(a)[:, None] * b
        d[-1] = d[0]
        nors.append(d)
        ring = [mb.v(P[i] + d[j] * R[i]) for j in range(sides)]
        rows.append(ring + [ring[0]])
    for i in range(n - 1):
        c0, c1 = tuple(cols[i]), tuple(cols[i + 1])
        for j in range(sides):
            mb.face([rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j]], [(us[j], v[i]), (us[j + 1], v[i]), (us[j + 1], v[i + 1]), (us[j], v[i + 1])], mat,
                    [tuple(nors[i][j]), tuple(nors[i][j + 1]), tuple(nors[i + 1][j + 1]), tuple(nors[i + 1][j])], [c0, c0, c1, c1])


def cell_card(mb, cell, place, col, nu=1, nv=2, mat=MAT, solid=False, normal=None, flip=False):
    """A trimmed card of an atlas cell: place(x, y) -> (point, normal) for a point of the picture in metres, col(x, y) -> vertex colour. solid: one leaf whose outline is in the picture, lit by its own face."""
    pts, uvs, quads = cell.card(nu, nv)
    ids, ns, cs = [], [], []
    for (x, y) in pts:
        p, n = place(x, y)
        ids.append(mb.v(p))
        ns.append(tuple(n))
        cs.append(tuple(col(x, y)))
    k = 1.0 if solid else 0.0
    for q in quads:
        if flip:
            q = q[::-1]
        mb.face([ids[i] for i in q], [(uvs[i][0] + k, uvs[i][1]) for i in q], mat, [ns[i] for i in q], [cs[i] for i in q])


# ---------------------------------------------------------------- bamboo

def internode(s, r0):
    """Length of the internode that begins s metres up the culm (research 2.5; madake and moso between them): 6 cm at the ground, 20 at 1 m, 29 at eye height, 36 from 3 to 7 m; thin culms have shorter ones."""
    k = min(1.0, 0.76 + 0.24 * r0 / 0.045)
    return float(np.interp(s, (0, 0.4, 1.0, 1.6, 3.0, 7.0), (0.060, 0.125, 0.215, 0.290, 0.355, 0.36))) * k


class Culm:
    """The line of one culm: nodes (points, distance from the foot, radius). lean = angle from the vertical at the foot, arch = what the weight of the leaves adds to the tip, az = where it goes."""

    def __init__(self, key, foot, H, r0, az, lean, arch, age, sink=0.12):
        rng = random.Random("culm:" + key)
        self.key, self.rng, self.H, self.r0, self.age, self.az = key, rng, H, r0, age, az
        s, p = -sink, np.asarray(foot, float) - Z * sink * math.cos(lean)
        self.P, self.S, self.R = [], [], []
        wob, wa = rng.uniform(0.0, 0.030), rng.uniform(0, 6.28)
        zd = rng.uniform(0, 6.28)
        L = H / math.cos(min(lean, 0.9)) * (1.0 + 0.05 * arch)
        while True:
            t = max(s, 0) / L
            self.P.append(p.copy()); self.S.append(s); self.R.append(self.radius(t))
            if s >= L:
                break
            q = min(1.0, max(0.0, (t - 0.50) / 0.50))
            a = lean * (1 - 0.15 * t) + arch * q ** 1.7 + wob * math.sin(5.0 * t + wa)
            b = az + 0.25 * math.sin(3.0 * t + wa)
            tip = 1.0 - 0.62 * max(0.0, (t - 0.72) / 0.28)            # shorter towards the tip
            ds = min(max(0.04, internode(max(s, 0), r0) * tip * rng.uniform(0.90, 1.10)), max(L - s, 0.03))
            zz = (0.016 if len(self.P) % 2 else -0.016) * rng.uniform(0.3, 1.5)      # at every node a small bend, to the left and to the right in turn
            p = p + (np.array((math.cos(b), math.sin(b), 0)) * math.sin(a) + np.array((-math.sin(zd), math.cos(zd), 0)) * zz + Z * math.cos(a)) * ds
            s += ds
        self.L = L
        self.P, self.S, self.R = np.array(self.P), np.array(self.S), np.array(self.R)
        self.v0 = rng.randrange(NODES)
        self.branch = rng.randrange(16)
        self.turn = rng.uniform(0, 6.28)

    def radius(self, t):
        return self.r0 * (1.0 - 0.18 * t - 0.70 * max(0.0, (t - 0.25) / 0.75) ** 1.8) + 0.0025

    def at(self, s):
        i = int(np.clip(np.searchsorted(self.S, s) - 1, 0, len(self.S) - 2))
        f = (s - self.S[i]) / max(self.S[i + 1] - self.S[i], 1e-6)
        return self.P[i] + (self.P[i + 1] - self.P[i]) * f, unit(self.P[i + 1] - self.P[i])

    def sway(self, s):
        """Wind weight on the way up: nothing below 2 m, all at the top."""
        return smooth((s - 1.5) / max(self.L - 1.5, 1)) * 0.75


def culm_wood(mb, c, lod, rich=False, top=1.0, cell_of=True, r_open=(0.55, 1.0)):
    """The culm as a tube with a ring at every node (level 0), every third, every ninth. rich: ridge at the nodes of the lowest 3 m as a step in the outline, six sides instead of five."""
    n = len(c.P)
    last = n - 1 if top >= 1 else max(2, int(np.searchsorted(c.S, c.L * top)))
    step, fat = ((1, 1.0), (4, 1.05), (9, 1.22), (24, 1.5))[lod]
    keep = sorted(set(list(range(0, last, step)) + [last]))
    if lod == 0:                                                       # the nodes are in the picture: rings follow the bend, and the outline of the nodes where somebody stands near
        keep = [i for i in keep if rich and c.S[i] < 3.4 or i % 3 == 0 or i == last]
    P, R, V, S = [], [], [], []
    for i in keep:
        r = c.R[i] * fat
        v = (i + c.v0) / NODES
        if rich and lod == 0 and 0 < i < last and c.S[i] < 3.0:         # the ring of the sheath and the ring of the culm, a groove between them: 3 to 4 mm out of the outline
            t = unit(c.P[i + 1] - c.P[i - 1])
            hi = 0.0036 / max(r, 0.012)
            near_eye = 0.35 < c.S[i] < 1.9
            for d, k in (((-0.013, 1.0), (-0.0055, 1 + 0.8 * hi), (0.0, 1 + 0.30 * hi), (0.006, 1 + hi), (0.015, 1.0)) if near_eye else ((-0.010, 1.0), (0.003, 1 + hi), (0.013, 1.0))):
                P.append(c.P[i] + t * d); R.append(r * k); V.append(v + d / 0.30 / NODES); S.append(c.S[i])
        else:
            P.append(c.P[i]); R.append(r); V.append(v); S.append(c.S[i])
    a = PC.phase(c.branch, 7)
    cols = [(lerp(*r_open, smooth(s / 2.5)), 1 - c.sway(s), 1.0, a) for s in S]
    k = 0
    while k < len(P) - 1:                                              # in pieces of about 3 m: a leaning culm belongs to several cells
        e = k + 1
        while e < len(P) - 1 and S[e] - S[k] < 3.0:
            e += 1
        if cell_of:
            mb.at = tuple(P[k][:2])
        old, mb.what = getattr(mb, "what", "l"), "w"
        low = S[k] < 2.6
        sides = ((8 if low else 6) if rich else (5 if low else 4), 5 if low and rich else 4 if low else 3, 3, 3)[lod]      # beside a way six corners were a pencil
        strip_tube(mb, P[k:e + 1], R[k:e + 1], sides, c.age, V[k:e + 1], cols[k:e + 1], c.turn)
        mb.what = old
        k = e


def culm_foot(mb, c, lod):
    """What sits on the lowest nodes of a culm that somebody can look at: on a culm of the first year the last sheaths, half loose; on older ones a stub or a dead twig here and there."""
    if lod:
        return
    rng = random.Random("foot:" + c.key)
    old, mb.what = mb.what, "l"
    ids = [i for i in range(1, len(c.P) - 1) if 0.10 < c.S[i] < 2.7]
    for i in ids:
        a = c.turn + (math.pi if i % 2 else 0) + rng.uniform(-0.3, 0.3)
        o = np.array((math.cos(a), math.sin(a), 0.0))
        T = unit(c.P[i + 1] - c.P[i])
        o = unit(o - T * o.dot(T))
        q = rng.random()
        mb.at = tuple(c.P[i][:2])
        if c.age == 0 and q < (0.75 if c.S[i] < 0.9 else 0.22) or c.age == 1 and q < 0.10 and c.S[i] < 1.2:
            u0, v0, u1, v1 = C["sheath"].rect                          # hugs the culm from its node up, the tip bent away
            ln = float(c.S[min(i + 1, len(c.S) - 1)] - c.S[i]) * rng.uniform(0.9, 1.25)
            w = np.cross(T, o)
            wide, off = rng.uniform(1.0, 1.7), rng.uniform(0.10, 0.75)
            rows, uv = [], []
            for f in (0.0, 0.40, 0.78, 1.0):
                r = c.R[i] + 0.0035 + off * 0.10 * f ** 2.6
                sp = wide * (1 - 0.70 * f ** 1.5)
                rows.append([c.P[i] + T * (0.004 + ln * f * (1 - 0.18 * off * f)) + o * (r * math.cos(x * sp)) + w * (r * math.sin(x * sp)) for x in (-1, 0, 1)])
                uv.append([(lerp(u0, u1, 0.5 + 0.46 * x), lerp(v0, v1, 0.04 + 0.90 * f)) for x in (-1, 0, 1)])
            PC.sheet(mb, rows, uv, MAT, None, (0.75, 1.0, 1.0, PC.phase(i, 3)))
        elif c.age > 0 and q < 0.16 and c.S[i] > 0.5:
            if rng.random() < 0.55:                                    # stub of a branch that broke
                stalk(mb, (c.P[i] + o * c.R[i] * 0.8, c.P[i] + o * (c.R[i] + rng.uniform(0.03, 0.09)) + T * 0.03), 0.0030, lambda t: (0.8, 1.0, 1.0, 0.3), "straw")
            else:
                branch_card(mb, _turned("bare"), c.P[i] + o * c.R[i] * 0.7, unit(o + T * rng.uniform(0.2, 0.8)), rng.uniform(0.5, 0.9), rng.uniform(-0.6, 0.6), rng.uniform(-0.4, 0.4), lambda x, y: (0.8, 0.96, 1.0, 0.3), 1, 1)
    mb.what = old


def branch_card(mb, cell, p, out, s, tilt, bend, col, nu=2, nv=2, up=Z, mirror=False):
    """A branch of the atlas (foot at 0, 0, grows to +x, hangs) from the point p in the direction out; tilt = how far the sheet lies over (0 upright), bend = sideways curve."""
    out = unit(out)
    side = unit(np.cross(up, out))
    u = unit(np.cross(out, side))
    e_y = u * math.cos(tilt) + side * math.sin(tilt)
    e_n = np.cross(out, e_y)
    w = cell.window[2]

    def place(x, y):
        f = max(0.0, x / w)
        q = p + out * (x * s * (1 - 0.10 * f * abs(bend))) + e_y * (y * s) + e_n * (bend * f * f * w * s * 0.5)
        n = unit(out * (0.35 + 0.35 * f) + Z * (0.75 + 0.5 * y / w) + e_n * 0.45 * (1 if e_n[2] >= 0 else -1))
        return q, n
    cell_card(mb, cell, place, col, nu, nv)


def culm_leaves(mb, c, lod, first=0.48, amount=1.0, leaves=("bamboo_a", "bamboo_b"), rich=False, keep=None, size=1.0, lite=False):
    """Two branches at every node from `first` of the height up, alternately left and right; long ones below, short ones at the top; the tip hangs. A branch is an arc of thin wood that disappears
    in its plumes; plumes begin at the culm. rich: more and smaller plumes; lite: fewer and larger ones without wood (nobody comes near). keep(p) = False drops a branch (sight windows, the way)."""
    rng = random.Random("leaves:" + c.key)
    n = len(c.P)
    i0 = int(np.searchsorted(c.S, c.L * first))
    base = rng.uniform(0, 6.28)
    leaf = rng.randrange(16)
    made = 0
    down = np.array((0, 0, -1.0))
    for i in range(i0, n - 1):
        t = c.S[i] / c.L
        side = 1 if i % 2 else -1
        T = unit(c.P[min(i + 1, n - 1)] - c.P[i])
        for b in range(2):
            leaf += 1
            q = [rng.random() for _ in range(24)]
            if q[0] > amount * (0.55 if t < first + 0.08 else 1.0):
                continue
            az = base + (0 if side > 0 else math.pi) + (b - 0.5) * 0.9 + (q[1] - 0.5) * 0.9 + i * 0.13
            Lb = size * lerp(1.45, 0.62, min(1, max(0.0, (t - first) / (1 - first)) ** 1.3)) * (1.0 if b == 0 else 0.68) * lerp(0.78, 1.2, q[2]) * min(1.25, c.H / 9.0 + 0.10)
            d = unit(np.array((math.cos(az), math.sin(az), 0)) + T * lerp(0.75, 0.30, q[3]))
            cell = C[leaves[int(q[4] * len(leaves)) % len(leaves)]] if lod == 0 else C["plume"]      # from the middle level on one card is a whole branch: its picture has leaves of true size
            w = cell.window[2]
            tilt, bend = (q[5] - 0.5) * 1.7, (q[6] - 0.5) * 0.9
            p, sw = c.P[i], c.sway(c.S[i])
            a = PC.phase(c.branch, leaf)
            dry = 1.0 if q[7] > 0.06 else 0.35

            def col(x, y, k0=0.0, k1=1.0, r0=0.45):
                f = min(1.0, max(0.0, lerp(k0, k1, x / w)))
                return (lerp(r0, 1.0, f), 1 - min(1.0, sw + 0.10 + 0.15 * f), dry, a)
            if keep is not None and not keep(p + d * Lb * 0.6):
                continue
            mb.at = tuple((p + d * Lb * 0.4)[:2])
            made += 1
            flat = unit(d + down * (0.12, 0.12, 0.15 + 0.25 * t, 0.15 + 0.60 * t)[lod])      # one card for several branches: near the top it must not rise over the tip
            if lod == 0:
                arc = [p + d * (Lb * f) + down * (0.42 * Lb * f * f) for f in (0.0, 0.36, 0.72)]
                if Lb > 0.75 and not lite:                               # the wood of the branch: ends inside its last plume
                    ca = (0.75, 1 - min(1, sw + 0.1), 1.0, a)
                    strip_tube(mb, np.array(arc), (0.0055, 0.0038, 0.0012), 3, c.age, (0.05, 0.11, 0.17), (ca, ca, ca))
                k = max(1, int(round(Lb / (0.40 if rich else 1.0 if lite else 0.62))))
                for j in range(k):
                    f = 0.0 if j == 0 else 0.72 * j / max(k - 1, 1)      # the first plume begins at the culm, the last where the wood ends
                    q0 = p + d * (Lb * f) + down * (0.42 * Lb * f * f)
                    dd = unit(d + down * (0.84 * f + 0.10))
                    turn = (q[8 + j] - 0.5) * 0.7 + (0.38 if j % 2 else -0.38) * (1 if k > 1 else 0)
                    dd = unit(np.array((dd[0] * math.cos(turn) - dd[1] * math.sin(turn), dd[0] * math.sin(turn) + dd[1] * math.cos(turn), dd[2])))
                    s = lerp(0.95, 1.22, q[14 + j]) * min(1.05, 0.78 + 0.30 * Lb) * (1.0 if rich else 1.42 if lite else 1.18)
                    branch_card(mb, C[leaves[(j + b) % len(leaves)]], q0, dd, s, tilt + (j % 2) * 1.0 - 0.4, bend, lambda x, y, f=f: col(x, y, f * 0.8, 1.0), 2 if rich and s * w > 0.8 else 1, 1 if lite else 2)
            elif lod == 1:
                if b == 1 and Lb < 0.6:
                    continue
                branch_card(mb, cell, p, flat, min(1.25, Lb / w * 1.55), tilt * 0.8, bend, col, 1, 1 if Lb < 0.9 else 2)
            elif lod == 2:
                if b == 1:
                    continue
                branch_card(mb, cell, p, flat, min(1.15, Lb / w * 1.65), tilt * 0.7, bend, col, 1, 1)
            elif b == 0 and i % 6 == 0:
                branch_card(mb, cell, p, flat, min(2.0, Lb / w * lerp(3.0, 2.3, t)), tilt * 0.6, bend, col, 1, 1)
    # the tip
    if keep is None or keep(c.P[-1]):
        T = unit(c.P[-1] - c.P[-3])
        for j in range((4 if rich else 3, 2, 1, 1)[lod]):
            f = rng.random()
            az = base + j * 2.1 + f
            p = c.P[max(0, n - 2 - j * 2 - (0, 0, 3, 9)[lod])]
            mb.at = tuple(p[:2])
            leaf += 1
            a = PC.phase(c.branch, leaf)
            sw = c.sway(c.L)
            branch_card(mb, C[("bamboo_a" if j % 2 else "bamboo_b") if lod == 0 else "plume"], p, unit(T * 0.9 + np.array((math.cos(az), math.sin(az), 0)) * 0.55), (1.0, 0.62, 0.78, 0.90)[lod] * lerp(0.8, 1.05, f), (f - 0.5) * 1.6, 0.3,
                        lambda x, y: (lerp(0.75, 1.0, min(1, max(0, x))), 1 - min(1.0, sw + 0.2), 1.0, a), 1, (2, 2, 1, 1)[lod])
    return made


def bare_branches(mb, c, lod, first=0.45, n=9):
    """What is left on a dead culm: some branches without leaves."""
    rng = random.Random("bare:" + c.key)
    i0 = int(np.searchsorted(c.S, c.L * first))
    ids = list(range(i0, len(c.P) - 1))
    rng.shuffle(ids)
    for k, i in enumerate(ids[:n if lod == 0 else n // 2 if lod == 1 else 0]):
        az = rng.uniform(0, 6.28)
        d = unit((math.cos(az), math.sin(az), rng.uniform(0.2, 0.9)))
        mb.at = tuple(c.P[i][:2])
        a = PC.phase(c.branch, k)
        branch_card(mb, _turned("bare"), c.P[i], d, rng.uniform(0.9, 1.4), rng.uniform(-0.7, 0.7), rng.uniform(-0.6, 0.6), lambda x, y: (0.8, 1 - min(1, c.sway(c.S[i]) + 0.05), 1.0, a), 1, 1)


class _turned:
    """A cell whose plant stands upright (grows to +y), read as one that grows to +x."""

    def __init__(self, name):
        self.c = C[name]
        x0, y0, x1, y1 = self.c.window
        self.window = (y0, -x1, y1, -x0)

    def card(self, nu, nv):
        pts, uvs, quads = self.c.card(nv, nu)
        return [(y, -x) for x, y in pts], uvs, quads


def bamboo_clump(mb, name, lod, H=8.0, R=2.0, n=10, dead=1, leaning=1):
    """A stand for the kit: culms of all ages round a common foot, some dead, one lying in the arms of the others."""
    rng = random.Random("clump:" + name)
    spots = []
    for i in range(n * 30):
        a, r = rng.uniform(0, 6.28), R * 0.52 * math.sqrt(rng.random())
        p = (math.cos(a) * r, math.sin(a) * r)
        if all(math.hypot(p[0] - q[0], p[1] - q[1]) > 0.26 for q in spots):
            spots.append(p)
        if len(spots) == n:
            break
    for i, (x, y) in enumerate(spots):
        age = 4 if i < dead else rng.choices((0, 1, 2, 3), (18, 30, 32, 14))[0]
        lean = rng.uniform(0.30, 0.50) if dead <= i < dead + leaning else rng.uniform(0.01, 0.10)
        az = math.atan2(y, x) + rng.uniform(-0.8, 0.8)
        h = H * (rng.uniform(0.80, 1.0) if i > dead else 0.7)
        if i == n - 1:
            h, lean = H * 0.97, 0.03
        c = Culm("%s:%d" % (name, i), (x, y, 0), h, rng.uniform(0.026, 0.046) * H / 8.0, az, lean, rng.uniform(0.7, 1.5) if age < 4 else 0.2, age)
        culm_wood(mb, c, lod, rich=True)
        culm_foot(mb, c, lod)
        if age < 4:
            culm_leaves(mb, c, lod, first=rng.uniform(0.40, 0.55), amount=0.76 if n > 11 else 0.80 if n > 10 else 0.9, rich=n < 10)
        else:
            bare_branches(mb, c, lod)
    for k in range(4):                                                  # stumps and sheaths at the foot
        a, r = rng.uniform(0, 6.28), rng.uniform(0.2, 1.1)
        if lod < 2:
            stump(mb, "%s:s%d" % (name, k), (math.cos(a) * r, math.sin(a) * r, 0), lod)
            sheath(mb, "%s:h%d" % (name, k), (math.cos(a + 1) * r * 1.2, math.sin(a + 1) * r * 1.2, 0.01), Z, lod)
    import nature_lib  # noqa: F401
    crown_light(mb)


def crown_light(mb, reach=2.4, voxel=0.3, floor=0.02):
    """Openness of a piece that stands alone: what the maker wrote (dark at the foot of a branch, light at its tip) times what the whole clump lets in."""
    f = Fog([mb], voxel=voxel)
    f.apply([mb], reach=reach, floor=floor, bend=0.45)


# ---------------------------------------------------------------- light in the wood

class Fog:
    """Leaf area of a level in voxels; how much of the sky a point sees through it, and from where. One fog for all levels, so a cell does not change its brightness with its level."""

    def __init__(self, meshes, voxel=0.35, ground=None):
        pts, area = [], []
        for mb in meshes:
            co = np.array(mb.co)
            for f, m, u in zip(mb.faces, mb.mats, mb.uvs):
                q = co[f]
                if len(q) == 4:
                    a = 0.5 * np.linalg.norm(np.cross(q[2] - q[0], q[3] - q[1]))
                    S = [(q[0] * (1 - s) + q[1] * s) * (1 - t) + (q[3] * (1 - s) + q[2] * s) * t for s in (0.2, 0.5, 0.8) for t in (0.2, 0.5, 0.8)]
                else:
                    a = 0.5 * np.linalg.norm(np.cross(q[1] - q[0], q[2] - q[0]))
                    S = [q.mean(0)]
                k = 1.0 if u[0][0] >= 1 else 0.42                          # a card is mostly air
                pts += S
                area += [a * k / len(S)] * len(S)
        P, w = np.array(pts), np.array(area)
        self.voxel, self.ground = voxel, ground
        self.o = P.min(0) - 2 * voxel
        self.dim = np.ceil((P.max(0) + 2 * voxel - self.o) / voxel).astype(int) + 1
        g = np.zeros(self.dim, np.float32)
        ix = ((P - self.o) / voxel).astype(int)
        np.add.at(g, tuple(ix.T), w)
        self.g = g * 0.5 / voxel ** 3                                     # extinction per metre

    def see(self, X, reach=3.6, sky=0.6):
        """(share of the sky that is free, mean direction of it) at the points X (n, 3)."""
        D = np.array([(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if (x, y, z) != (0, 0, 0) and z >= 0] + [(1, 0, -0.5), (-1, 0, -0.5), (0, 1, -0.5), (0, -1, -0.5)], float)
        D /= np.linalg.norm(D, axis=1, keepdims=True)
        w = np.maximum(0.15, 0.7 + sky * D[:, 2])
        n = max(4, int(reach / self.voxel))
        out, bent = np.empty(len(X)), np.empty((len(X), 3))
        for c0 in range(0, len(X), 20000):
            V = X[c0:c0 + 20000]
            tau = np.zeros((len(V), len(D)), np.float32)
            for k in range(1, n + 1):
                q = ((V[:, None] + D[None] * (self.voxel * (k - 0.35)) - self.o) / self.voxel).astype(int)
                ok = ((q >= 0) & (q < self.dim)).all(2)
                q = np.clip(q, 0, self.dim - 1)
                tau += np.where(ok, self.g[q[..., 0], q[..., 1], q[..., 2]], 0) * self.voxel
            t = np.exp(-tau) * w
            out[c0:c0 + 20000] = t.sum(1) / w.sum()
            bent[c0:c0 + 20000] = (t[..., None] * D[None]).sum(1)
        return out, bent / np.maximum(np.linalg.norm(bent, axis=1), 1e-6)[:, None]

    def apply(self, meshes, reach=3.6, floor=0.0, bend=0.5, lo=None, hi=None, power=1.0, grid=0.35, sel=None):
        """Multiplies vertex colour R of the leaf faces of all meshes with the openness at their corners (0 at `lo`, 1 at `hi`; quantiles 0.05 and 0.88 of the first mesh) and bends the normals of cards. sel(mesh) = numbers of the faces it is for (default: all leaves)."""
        import nature_lib as NL
        for k, mb in enumerate(meshes):
            fs = [i for i in (range(len(mb.mats)) if sel is None else sel(mb)) if NL.one_sheet(mb.mats[i])]
            if not fs:
                continue
            co = np.array(mb.co)
            ids = np.array(sorted({v for i in fs for v in mb.faces[i]}))
            key = np.floor(co[ids] / grid).astype(np.int64)               # points that share a small box share the answer
            _, first, back = np.unique(key, axis=0, return_index=True, return_inverse=True)
            s, b = self.see((key[first] + 0.5) * grid, reach)
            back = back.reshape(-1)
            s, b = s[back], b[back]
            if lo is None:
                lo, hi = float(np.quantile(s, 0.05)), float(np.quantile(s, 0.88))
            o = np.clip((s - lo) / max(hi - lo, 1e-3), 0, 1) ** power * (1 - floor) + floor
            at = {int(v): i for i, v in enumerate(ids)}
            for i in fs:
                f, card = mb.faces[i], mb.uvs[i][0][0] < 1
                c, n = mb.cols[i], mb.lnor[i]
                if isinstance(c[0], (int, float)):
                    c = [c] * len(f)
                j = [at[v] for v in f]
                mb.cols[i] = [(float(q[0] * o[a]), q[1], q[2], q[3]) for q, a in zip(c, j)]
                if card and bend > 0 and n is not None:
                    if isinstance(n[0], (int, float)):
                        n = [n] * len(f)
                    mb.lnor[i] = [tuple(unit(np.asarray(x) * (1 - bend) + b[a] * bend)) for x, a in zip(n, j)]
        return lo, hi


# ---------------------------------------------------------------- what stands and lies at the foot

def stump(mb, key, p, lod, r=None):
    """A culm that was cut: a hollow tube, dark inside."""
    rng = random.Random("stump:" + key)
    r = r or rng.uniform(0.022, 0.044)
    h, a = rng.uniform(0.07, 0.30), rng.uniform(0, 6.28)
    lean = np.array((math.cos(a), math.sin(a), 0)) * rng.uniform(0, 0.15)
    P = np.array([np.asarray(p, float) - Z * 0.06, np.asarray(p, float) + (Z + lean) * h])
    mb.at = tuple(P[0][:2])
    sides = 7 if lod == 0 else 4
    col = [(0.35, 1, 1, PC.phase(1, rng.randrange(16))), (0.9, 1, 1, PC.phase(1, 3))]
    strip_tube(mb, P, (r, r), sides, 4, (0.30, 0.30 + h), col, a)
    if lod == 0:                                                        # the cut: a pale ring, black in the middle
        top, k = P[1], len(mb.co)
        u = ((4 * CULM_W + 20) / 1024 + 1, 0.12)
        for j in range(sides):
            b = a + 2 * math.pi * j / sides
            mb.v(top + np.array((math.cos(b), math.sin(b), 0)) * r)
            mb.v(top + np.array((math.cos(b), math.sin(b), 0)) * r * 0.70 - Z * 0.001)
        for j in range(sides):
            q = (j + 1) % sides
            mb.face([k + 2 * j, k + 2 * q, k + 2 * q + 1, k + 2 * j + 1], [u] * 4, MAT, (0, 0, 1), [(1, 1, 1, 1)] * 4)
        mb.face([k + 2 * j + 1 for j in range(sides)], [u] * sides, MAT, (0, 0, 1), [(0.0, 1, 1, 1)] * sides)


def tangent(n):
    n = unit(n)
    s = unit(np.cross((0.0, 1.0, 0.0) if abs(n[1]) < 0.9 else (1.0, 0, 0), n))
    return s, np.cross(n, s)


def sheath(mb, key, p, n, lod):
    """Culm sheath on the floor: a boat of leather, 20 to 40 cm, hollow side up or down."""
    rng = random.Random("sheath:" + key)
    b = C["sheath"]
    u0, v0, u1, v1 = b.rect
    L, W, a = rng.uniform(0.22, 0.40), rng.uniform(0.09, 0.14), rng.uniform(0, 6.28)
    s, t = tangent(n)
    d = s * math.cos(a) + t * math.sin(a)
    w = np.cross(unit(n), d)
    up = 1 if rng.random() < 0.5 else -1
    mb.at = tuple(np.asarray(p)[:2])
    k = 4 if lod == 0 else 1
    rows, uv = [], []
    for i in range(k + 1):
        f = i / k
        bow = 0.05 * L * (1 - (2 * f - 1) ** 2)
        r = []
        for j, x in enumerate((-1, 0, 1)):
            r.append(np.asarray(p) + d * (f - 0.5) * L + w * x * W * 0.5 * (0.72 if lod == 0 else 1) + unit(n) * (0.012 + bow + (0.030 * abs(x) if up > 0 else 0.030 * (1 - abs(x)))))
        rows.append(r)
        uv.append([(lerp(u0, u1, 0.5 + 0.5 * x), lerp(v0, v1, f)) for x in (-1, 0, 1)])
    a_ = PC.phase(rng.randrange(16), rng.randrange(16))
    PC.sheet(mb, rows, uv, MAT, None, (0.8, 1.0, 1.0, a_))


# ---------------------------------------------------------------- small plants of the shade. p = foot, n = normal of the ground there

def _bent(p, out, side, L, el0, el1, power=1.3, k=12):
    """Line that leaves p at the elevation el0 and ends at el1 (radians), L long: function t -> (point, direction, normal)."""
    a = el0 + (el1 - el0) * (np.arange(k + 1) / k) ** power
    d = np.cos(a)[:, None] * out + np.sin(a)[:, None] * Z
    P = np.vstack([np.zeros(3), np.cumsum(0.5 * (d[1:] + d[:-1]) * L / k, axis=0)]) + np.asarray(p, float)

    def f(t):
        x = min(max(t, 0.0), 1.0) * k
        i = min(int(x), k - 1)
        g = x - i
        t_ = unit(d[i] * (1 - g) + d[i + 1] * g)
        return P[i] * (1 - g) + P[i + 1] * g, t_, unit(np.cross(t_, side))
    return f


def fern(mb, key, p, n=(0, 0, 1), S=0.5, lod=0, dim=0.9, num=None, face=None, spread=6.28, hang=0.0):
    """Rosette of fronds round a crown: benishida (soft, yellow green) or inode (dark, upright). Fronds rise, arch and hang at the tip; old ones lie flat below. face, spread: only to one side (joints of a wall)."""
    rng = random.Random("fern:" + key)
    kind = "fern_a" if rng.random() < 0.6 else "fern_b"
    cell = C[kind]
    m = num or rng.randint(6, 9)
    m = (m, max(4, int(m * 0.75)), 4, 3)[lod]
    base, br = rng.uniform(0, 6.28), rng.randrange(16)
    mb.at = tuple(np.asarray(p)[:2])
    Lc = cell.window[2]
    for i in range(m):
        q = [rng.random() for _ in range(6)]
        az = (face + (q[0] - 0.5) * spread) if face is not None else base + i * 2.399 + (q[0] - 0.5) * 0.5
        old = i / max(m - 1, 1)                                         # inner fronds are upright and young, outer ones lie
        el0 = lerp(1.25, 0.55, old) + (q[1] - 0.5) * 0.25 - hang
        L = S * lerp(0.80, 1.10, q[2]) * (1.0, 1.08, 1.20, 1.30)[lod]
        out = np.array((math.cos(az), math.sin(az), 0.0))
        side = np.array((-math.sin(az), math.cos(az), 0.0))
        f = _bent(np.asarray(p, float) + out * 0.02, out, side, L, el0, el0 - lerp(1.0, 1.35, q[3]) - 0.35 * hang)
        k = L / Lc
        wide = (1.0, 1.10, 1.30, 1.40)[lod]
        v = lerp(0.10, 0.42, q[4])
        a, dry = PC.phase(br, i), 0.25 if old > 0.8 and q[5] < 0.35 else 1.0

        def place(x, y):
            c, t_, nn = f(x / Lc)
            return c + side * (y * k * wide) + nn * (abs(y) * k * v), unit(nn * 0.75 + Z * 0.5 + side * (0.5 if y > 0 else -0.5 if y < 0 else 0) * v)

        def col(x, y):
            t = min(1, max(0, x / Lc))
            return (dim * lerp(0.12, 1.0, smooth(t * 1.5)), 1 - 0.55 * t * t, dry, a)
        cell_card(mb, cell, place, col, (4, 3, 2, 1)[lod], (2, 1, 1, 1)[lod])


def _strip(box, k=1.0):
    u0, v0, u1, v1 = C["blades"].boxes[box]
    return (u0 + 1, v0, u1 + 1, v1) if k else (u0, v0, u1, v1)


def lance(mb, p, d, L, W, box, col, segs=2, droop=0.6, fold=0.25, up=Z):
    """One leaf of bamboo or dwarf bamboo: lance shaped, folded along the middle, hanging."""
    d = unit(d)
    s = np.cross(d, up)
    s = unit(s) if np.linalg.norm(s) > 1e-3 else np.array((1.0, 0, 0))
    u0, v0, u1, v1 = _strip(box, 0)
    rows, uv, cs = [], [], []
    q = np.asarray(p, float)
    prof = {1: (0.35, 0.0), 2: (0.14, 0.50, 0.0), 3: (0.14, 0.50, 0.36, 0.0)}[segs]
    for i, h in enumerate(prof):
        t = i / segs
        if i:
            q = q + unit(d - Z * droop * (t - 0.5 / segs)) * L / segs
        nn = np.cross(s, d)
        c = (col[0] * lerp(0.75, 1.0, t), 1 - (1 - col[1]) * lerp(0.6, 1.0, t), col[2], col[3])
        v = lerp(v0, v1, t)
        if h == 0:
            rows.append([q]); uv.append([((u0 + u1) / 2, v)]); cs.append([c])
        elif fold > 0:
            rows.append([q - s * W * h, q - nn * (W * h * fold), q + s * W * h]); uv.append([(u0, v), ((u0 + u1) / 2, v), (u1, v)]); cs.append([c] * 3)
        else:
            rows.append([q - s * W * h, q + s * W * h]); uv.append([(u0, v), (u1, v)]); cs.append([c] * 2)
    PC.sheet(mb, rows, uv, MAT, None, cs)


def stalk(mb, P, r, col, box="straw", sides=3):
    """Thin stalk as a prism with a strip of the leaf colours."""
    u0, v0, u1, v1 = _strip(box)
    P = np.asarray(P, float)
    d = unit(P[-1] - P[0])
    a = unit(np.cross(d, (0.31, 0.95, 0.05)))
    b = np.cross(d, a)
    ring = []
    for i, q in enumerate(P):
        rr = r * (1 - 0.45 * i / (len(P) - 1))
        ring.append([mb.v(q + (a * math.cos(2 * math.pi * j / sides) + b * math.sin(2 * math.pi * j / sides)) * rr) for j in range(sides)])
    for i in range(len(P) - 1):
        for j in range(sides):
            k = (j + 1) % sides
            n = [tuple(a * math.cos(2 * math.pi * x / sides) + b * math.sin(2 * math.pi * x / sides)) for x in (j, k)]
            ca, cb = (col(i / (len(P) - 1)), col((i + 1) / (len(P) - 1)))
            u = lerp(u0, u1, 0.5)
            mb.face([ring[i][j], ring[i][k], ring[i + 1][k], ring[i + 1][j]], [(u, v0 + 0.01), (u + 0.004, v0 + 0.01), (u + 0.004, v0 + 0.05), (u, v0 + 0.05)], MAT, [n[0], n[1], n[1], n[0]], [ca, ca, cb, cb])


def on_slope(p, n):
    """f(x, y) -> how much higher or lower the ground is there than at p, on the plane with the normal n."""
    n = np.asarray(n, float)
    k = np.array((n[0], n[1])) / max(n[2], 0.45)
    return lambda q: -float((q[0] - p[0]) * k[0] + (q[1] - p[1]) * k[1])


def sasa(mb, key, p, n=(0, 0, 1), S=0.6, lod=0, dim=0.9, num=None):
    """Azumanezasa: thin stalks that stand side by side out of the ground, not out of one point, each with a hand of five to nine narrow leaves at its end; some taller than the rest, a fifth of the leaves
    dry, bare old stalks between them. Near: every leaf; far: the picture of a piece of the stand. n = normal of the ground: every stalk begins in it."""
    rng = random.Random("sasa:" + key)
    br = rng.randrange(16)
    p = np.asarray(p, float)
    dz = on_slope(p, n)
    mb.at = tuple(p[:2])
    if lod == 0:
        leaf = 0
        m0 = num or rng.randint(5, 7)
        for k in range(m0 + 1):
            a, r = k * 2.399 + rng.uniform(-0.5, 0.5), (0.10 + 0.34 * S) * math.sqrt((k + rng.random()) / (m0 + 1))
            o = np.array((math.cos(a), math.sin(a), 0))
            q0 = p + o * r
            q0[2] += dz(q0)
            h = S * (rng.uniform(1.10, 1.45) if rng.random() < 0.22 else rng.uniform(0.60, 1.0))
            b0 = a + rng.uniform(-1.2, 1.2)
            le = np.array((math.cos(b0), math.sin(b0), 0)) * rng.uniform(0.04, 0.36)
            mid = q0 + (Z + le * 0.45) * h * 0.50
            top = mid + (Z + le * 1.5) * h * 0.36
            pb = PC.phase(br, k)
            old = k == m0                                                  # a dead stalk
            stalk(mb, (q0 - Z * 0.05, mid, top), 0.0024, lambda t: (dim * lerp(0.10, 0.6, t), 1 - 0.35 * t, 1.0, pb), "straw" if old or k % 4 == 3 else "green")
            m = 2 if old else rng.randint(5, 8)
            tw = rng.uniform(0, 6.28)
            for i in range(m):
                t = i / max(m - 1, 1)
                b = tw + (math.pi if i % 2 else 0) + rng.uniform(-0.75, 0.75)
                f = lerp(0.18, 1.0, t)
                s0 = mid + (top - mid) * f
                d = np.array((math.cos(b), math.sin(b), lerp(0.10, 1.3, t)))
                leaf += 1
                dry = old or rng.random() < 0.17
                box = "sasa_straw" if dry else "sasa_a" if rng.random() < 0.6 else "sasa_b"
                L = rng.uniform(0.13, 0.22) * min(1.15, 0.65 + 0.55 * S) * (0.8 if dry else 1.0)
                lance(mb, s0, d, L, L * rng.uniform(0.105, 0.145), box, (dim * lerp(0.45, 1.0, t), 0.55, 1.0, PC.phase(br, leaf)), 2, rng.uniform(1.0, 2.2) if dry else rng.uniform(0.4, 1.2))
        sasa_cards(mb, rng, p, S * 0.86, 1, dim * 0.85, br, 2, dz)        # the stand behind and between them: pictures, a hand lower than the leaves
        return
    sasa_cards(mb, rng, p, S, lod, dim, br, None, dz)


def sasa_cards(mb, rng, p, S, lod, dim, br, m=None, dz=lambda q: 0.0):
    """The picture of a piece of the stand on two or three sheets that stand behind one another and cross at the edge, wider than high: a stand closes to a carpet. (All sheets through one foot read as
    spiky balls.) The foot of every sheet lies on the slope and in the soil."""
    cell = C["sasa"]
    m = m or (3 if lod < 2 else 2)
    a0 = rng.uniform(0, 3.14)
    for k in range(m):
        a = a0 + math.pi * k / m + rng.uniform(-0.25, 0.25)
        side = np.array((math.cos(a), math.sin(a), 0))
        nn = np.array((-math.sin(a), math.cos(a), 0))
        s = S * rng.uniform(0.92, 1.15) / 0.56
        w = s * rng.uniform(0.85, 1.08) * (-1 if rng.random() < 0.5 else 1) * (1.0, 1.0, 1.10, 1.22)[lod]
        o = p + nn * (S * (k - (m - 1) / 2) * 0.36) + side * (S * rng.uniform(-0.22, 0.22))
        lean = nn * (rng.uniform(0.05, 0.40) * (1 if k >= m / 2 else -1))
        pa = PC.phase(br, k * 5)

        def place(x, y):
            h = max(0.0, y) / 0.6
            q = o + side * (x * w)
            return q + Z * (dz(q) - 0.05) + (Z * (1 - 0.10 * h) + lean * h) * (y * s), unit(Z * 0.9 + nn * 0.35 + side * x)
        cell_card(mb, cell, place, lambda x, y: (dim * lerp(0.15, 1.0, min(1, max(0, y / 0.40))), 1 - 0.45 * min(1, max(0, y / 0.55)), 1.0, pa), 1, 2 if lod < 2 else 1, flip=w < 0)


def ryu(mb, key, p, n=(0, 0, 1), S=0.2, lod=0, dim=0.8):
    """Jano-hige: a tuft of dark thin arching blades, the carpet of every shrine wood."""
    rng = random.Random("ryu:" + key)
    p = np.asarray(p, float)
    mb.at = tuple(p[:2])
    dz, cell, a0, br = on_slope(p, n), C["ryu"], rng.uniform(0, 3.14), rng.randrange(16)
    k = S / 0.20
    for j in range((3, 2, 1, 1)[lod]):
        a = a0 + j * math.pi / (3, 2, 1, 1)[lod]
        side, nn = np.array((math.cos(a), math.sin(a), 0)), np.array((-math.sin(a), math.cos(a), 0))
        lean = rng.uniform(-0.3, 0.3)

        def place(x, y):
            q = p + side * (x * k * 1.1)
            return q + Z * (dz(q) - 0.012 + y * k) + nn * (lean * y * k), unit(Z + nn * 0.3 + side * x * 2)
        cell_card(mb, cell, place, lambda x, y: (dim * lerp(0.25, 1.0, min(1, max(0, y / 0.10))), 1 - 0.25 * min(1, max(0, y / 0.15)), 1.0, PC.phase(br, j)), 1, 1)


def seedling(mb, key, p, n=(0, 0, 1), S=0.35, lod=0, dim=0.85):
    """A tree of one to three years: one or two upright shoots with the leaves of camphor, shii or oak (pictures of the trees builder), a hand to a knee high."""
    import pl_trees as PT
    import tree_grow as G
    rng = random.Random("seedling:" + key)
    p = np.asarray(p, float)
    mb.at = tuple(p[:2])
    cell = PT.cells()[rng.choice(("cam_a", "cam_c", "shii_a", "shii_c", "oak_a", "oak_b"))]
    h, br, a0 = cell.window[3], rng.randrange(16), rng.uniform(0, 6.28)
    for j in range((3, 2, 1, 1)[lod]):
        a = a0 + j * 2.1
        d = unit(np.array((math.cos(a) * 0.30, math.sin(a) * 0.30, 1.0)) * (1, 1, 1.0 if j == 0 else 0.7))
        up = np.array((math.cos(a), math.sin(a), 0.45))
        s = dict(p=p - Z * 0.02, d=d, up=unit(up - d * up.dot(d)), size=S / h * (1.0 if j == 0 else 0.72), branch=br, n=j, dry=1.0)
        f0 = len(mb.faces)
        G.spray_card(mb, cell, s, TREE, 1, 1, droop=0.5, fold=0.20)
        for i in range(f0, len(mb.faces)):
            mb.cols[i] = [(c[0] * dim, c[1], c[2], c[3]) for c in mb.cols[i]]


BOUGH = {"shii": ("bough_a", "bough_b"), "oak": ("bough_b", "bough_a"), "cam": ("bough_c",), "zel": ("bough_d",)}


def bough_card(out, sp, q, at, width, o, dim=1.0, nu=1, nv=2):
    """A piece of the outside of a crown (picture with heads of leaves of true size) in the place of several sprays: q = the spray it stands for, at = middle of those, o = the way out of the crown there,
    width in metres. It stands on the crown like a scale and looks outwards, bent like a cap; one in five lies flat and closes the roof for those who stand below. Upper side light, foot dark."""
    k = q["n"]
    h1, h2, h3 = (k * 0.618034) % 1.0, (k * 0.414214 + 0.3) % 1.0, (k * 0.732051 + 0.7) % 1.0
    cell = C[BOUGH[sp][k % len(BOUGH[sp])]]
    o = np.asarray(o, float)
    n = unit(np.array((o[0], o[1], 0.0)) + 1e-6)
    el = lerp(-0.10, 0.75, h1) + 0.45 * float(np.clip(o[2], -0.4, 1.0))
    if h2 < 0.20:
        el = lerp(1.05, 1.45, h3)
    az = (h3 - 0.5) * 1.1
    n = np.array((n[0] * math.cos(az) - n[1] * math.sin(az), n[0] * math.sin(az) + n[1] * math.cos(az), 0.0))
    v = Z * math.cos(el) - n * math.sin(el)
    n = n * math.cos(el) + Z * math.sin(el)
    s = np.cross(v, n)
    roll = (h2 - 0.6) * 1.5
    v, s = v * math.cos(roll) + s * math.sin(roll), s * math.cos(roll) - v * math.sin(roll)
    m = -1.0 if k % 2 else 1.0
    f = width / 1.28
    ph = PC.phase(q["branch"], k)
    pts, uvs, quads = cell.card(nu, nv)
    ids, N, K = [], [], []
    for x, y in pts:
        y = y - 0.64
        r2 = x * x + y * y
        ids.append(out.v(np.asarray(at) + (s * (x * m) + v * y - n * (0.42 * r2 - 0.10)) * f))
        N.append(tuple(unit(n * 0.8 + (s * (x * m) + v * y) * 0.9 + Z * 0.25)))
        t = min(1.0, max(0.0, y / 1.1 + 0.55))
        K.append((dim * lerp(0.50, 1.0, t), 1.0 - (0.10 + 0.30 * t), q["dry"], ph))
    for a in quads:
        if m < 0:
            a = a[::-1]
        out.face([ids[i] for i in a], [uvs[i] for i in a], MAT, [N[i] for i in a], [K[i] for i in a])


def wall_root(mb, key, P, r, lod, face=None):
    """A root that comes over the coping: flat on the wall, twice as wide as thick, wandering, ever thinner until it is a thread; side roots leave it and do the same. P = points (the last ones on the wall),
    face = normal of the wall. The same line in every level; nothing ends in a cut."""
    import pl_trees as PT
    import tree_grow as G
    rng = random.Random("wallroot:" + key)
    x0, w = G.BARK["smooth"]
    u0, u1 = (x0 + G.GUT) / G.SIZE, (x0 + w - G.GUT) / G.SIZE

    def tube(P, r, k0):
        P = np.asarray(P, float)
        if lod:                                                        # fewer rings, the same ends
            ids = sorted(set(list(range(0, len(P), 1 + lod)) + [len(P) - 1]))
            P = P[ids]
        n, sides = len(P), (6, 4, 3)[lod]
        T = np.gradient(P, axis=0)
        T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        rows, nor = [], []
        for i in range(n):
            f = s[i] / s[-1]
            rr = r * (1 - f) ** 0.75 * (1 + 0.16 * math.sin(9 * f + k0)) + 0.0012
            down = smooth((0.55 - T[i][2]) / 0.9) if face is not None else 0
            nn = unit(Z * (1 - down) + np.asarray(face if face is not None else Z) * down)
            nn = unit(nn - T[i] * nn.dot(T[i]))
            b = np.cross(T[i], nn)
            wide, thick = 1.25, 0.62
            ring = [b * (math.cos(2 * math.pi * j / sides) * rr * wide) + nn * (math.sin(2 * math.pi * j / sides) * rr * thick + rr * thick * 0.45) for j in range(sides)]
            nor.append([tuple(unit(b * math.cos(2 * math.pi * j / sides) / wide + nn * math.sin(2 * math.pi * j / sides) / thick)) for j in range(sides)])
            rows.append([mb.v(P[i] + q) for q in ring])
        for i in range(n - 1):
            for j in range(sides):
                k = (j + 1) % sides
                a, c = u0 + (u1 - u0) * 0.6 * j / sides, u0 + (u1 - u0) * 0.6 * (j + 1) / sides
                mb.face([rows[i][j], rows[i][k], rows[i + 1][k], rows[i + 1][j]], [(a, s[i] * 0.8), (c, s[i] * 0.8), (c, s[i + 1] * 0.8), (a, s[i + 1] * 0.8)], PT.BARK,
                        [nor[i][j], nor[i][k], nor[i + 1][k], nor[i + 1][j]], [(1, 1, 1, 1)] * 4)
    old, mb.what = mb.what, "w"
    P = np.asarray(P, float)
    tube(P, r, 0.0)
    if lod < 2 and face is not None and len(P) > 7:
        al = unit(np.cross(face, Z))
        for j, i in enumerate(sorted(rng.sample(range(4, len(P) - 2), min(rng.randint(1, 3), len(P) - 6)))):
            q, sg, L, m = P[i].copy(), 1 if j % 2 else -1, rng.uniform(0.25, 0.7), 5
            pts = [q.copy()]
            for x in range(m):
                q = q + unit(al * sg * lerp(1.0, 0.25, x / m) - Z * lerp(0.5, 1.0, x / m) + al * rng.uniform(-0.3, 0.3)) * L / m
                pts.append(q.copy())
            tube(pts, r * 0.42 * (1 - i / len(P)) ** 0.5, float(j))
    mb.what = old


def leaf_on(mb, cell, p, d, L, W, col, nu=2, nv=2, droop=0.5, fold=0.22, roll=0.0, y0=0.0, up=Z):
    """One broad leaf from its picture (foot at 0, 0, tip at +y): L = length from the foot to the tip, W = width as a factor."""
    d = unit(d)
    s = np.cross(d, up)
    s = unit(s) if np.linalg.norm(s) > 1e-3 else np.array((1.0, 0, 0))
    nn = np.cross(s, d)
    s, nn = s * math.cos(roll) + nn * math.sin(roll), nn * math.cos(roll) - s * math.sin(roll)
    H = cell.window[3]
    k = L / H
    p = np.asarray(p, float)

    def place(x, y):
        t = max(0.0, y / H)
        return p + d * (y * k * (1 - 0.18 * droop * t * t)) - Z * (droop * 0.42 * L * t * t) + s * (x * k * W) + nn * (abs(x) * k * fold), unit(nn + d * (0.9 * droop * t) + s * (np.sign(x) * -fold))
    cell_card(mb, cell, place, col, nu, nv, solid=True)


def aoki(mb, key, p, n=(0, 0, 1), S=1.1, lod=0, dim=0.9, fine=True):
    """Aucuba: forked green stems, at every end a whorl of large glossy leaves with coarse teeth; one plant in three has the yellow speckled leaf."""
    rng = random.Random("aoki:" + key)
    br = rng.randrange(16)
    yellow = 0.75 if rng.random() < 0.3 else 0.08
    p = np.asarray(p, float)
    mb.at = tuple(p[:2])
    ends = []
    for k in range(max(2, int(round(2.2 + 2.0 * S)))):
        a = 2.4 * k + rng.uniform(-0.6, 0.6)
        o = np.array((math.cos(a), math.sin(a), 0))
        h = S * rng.uniform(0.55, 1.0)
        q1 = p + o * (0.10 * S) + Z * h * 0.45
        ends.append((p + o * 0.03 - Z * 0.03, q1, q1 + unit(Z + o * rng.uniform(0.15, 0.6)) * h * 0.42))
        for j in range(2 if rng.random() < 0.7 else 1):
            b = a + (j - 0.5) * 1.9 + rng.uniform(-0.4, 0.4)
            ends.append((q1, None, q1 + unit(Z * 0.8 + np.array((math.cos(b), math.sin(b), 0)) * rng.uniform(0.5, 0.9)) * h * rng.uniform(0.25, 0.42)))
    leaf = 0
    for e, (q0, q1, q2) in enumerate(ends):
        pb = PC.phase(br, e)
        if lod == 0:
            stalk(mb, (q0, q2) if q1 is None else (q0, q1, q2), 0.0055, lambda t: (dim * lerp(0.15, 0.6, t), 1 - 0.18 * t, 1.0, pb), "green")
        axis = unit(q2 - (q0 if q1 is None else q1))
        m = rng.randint(6, 8)
        tw = rng.uniform(0, 6.28)
        if lod == 3 and e % 2:
            continue
        for i in range((m, 4, 3, 2)[lod]):
            q = [rng.random() for _ in range(6)]
            b = tw + i * (2.399 if lod == 0 else 2.1 if lod == 1 else 3.14) + (q[0] - 0.5) * 0.4
            t = i / m if lod == 0 else 0.25
            L = lerp(0.14, 0.22, q[1]) * (1 - 0.25 * t) * min(1.15, 0.70 + 0.4 * S) * (1.0, 1.35, 1.60, 2.2)[lod]
            s0 = q2 - axis * (0.07 * (1 - t) * S)
            d = np.array((math.cos(b), math.sin(b), 0)) + axis * lerp(0.05, 1.3, t)
            leaf += 1
            cell = C["aoki_b" if q[2] < yellow else "aoki_a"]
            up = min(1.0, max(0.0, (q2[2] - p[2]) / S))
            pa = PC.phase(br, leaf)
            r = dim * lerp(0.35, 1.0, up)
            leaf_on(mb, cell, s0, d, L, 1.18, lambda x, y: (r * lerp(0.6, 1.0, max(0, y) / 0.18), 1 - 0.18 * up - 0.10 * max(0, y) / 0.18, 1.0, pa), (2 if fine else 1, 1, 1, 1)[lod], (2 if fine or L > 0.15 else 1, 1, 1, 1)[lod], lerp(0.25, 0.95, q[3]), 0.16, (q[4] - 0.5) * 0.7)


def yatsude(mb, key, p, n=(0, 0, 1), S=1.2, lod=0, dim=0.9, fine=True):
    """Fatsia: one to three thick stems, on long stalks leaves as large as a plate with seven to nine fingers, the lower ones yellow and hanging."""
    rng = random.Random("yatsude:" + key)
    br = rng.randrange(16)
    p = np.asarray(p, float)
    mb.at = tuple(p[:2])
    leaf = 0
    cell = C["yatsude"]
    H = cell.window[3]
    for k in range(1 + int(rng.random() < 0.7) + int(S > 1.2)):
        a = 2.1 * k + rng.uniform(-0.5, 0.5)
        o = np.array((math.cos(a), math.sin(a), 0))
        h = S * rng.uniform(0.5, 0.78) * (1.0 if k == 0 else 0.75)
        top = p + (Z + o * rng.uniform(0.05, 0.35)) * h
        if lod < 2:
            stalk(mb, (p - Z * 0.04 + o * 0.03, p + (top - p) * 0.5 + o * 0.03, top), 0.012, lambda t: (dim * lerp(0.05, 0.30, t), 1 - 0.10 * t, 1.0, PC.phase(br, k)), "green", 4 if lod == 0 else 3)
        m = rng.randint(9, 13)
        tw = rng.uniform(0, 6.28)
        k_ = (m, m // 2 + 2, 6, 4)[lod]
        for i in range(k_):
            q = [rng.random() for _ in range(6)]
            t = i / k_                                                   # 0 = lowest leaf
            b = tw + i * 2.399
            el = lerp(-0.25, 1.15, t) + (q[0] - 0.5) * 0.3
            d = np.array((math.cos(b) * math.cos(el), math.sin(b) * math.cos(el), math.sin(el)))
            q0 = top - Z * (1 - t) * 0.25 * h
            stem = lerp(0.34, 0.16, t) * S * lerp(0.8, 1.15, q[1])
            q1 = q0 + d * stem - Z * 0.05 * stem
            leaf += 1
            pa = PC.phase(br, leaf)
            old = t < 0.2 and q[2] < 0.5
            r = dim * lerp(0.35, 1.0, t)
            if lod == 0:
                stalk(mb, (q0, q1), 0.0045, lambda x: (r * lerp(0.4, 0.8, x), 1 - 0.18 * x, 1.0, pa), "green")
            dd = unit(np.array((math.cos(b), math.sin(b), 0)) - Z * lerp(0.55, 0.15, t))
            L = lerp(0.17, 0.25, q[3]) * min(1.15, 0.55 + 0.45 * S) * (1.0, 1.15, 1.32, 1.55)[lod]
            col = lambda x, y: (r * lerp(0.62, 1.0, min(1, math.hypot(x, y) / (0.8 * H))), 1 - 0.20 - 0.15 * max(0, y) / H, 0.3 if old else 1.0, pa)      # noqa: E731
            if lod:
                leaf_on(mb, cell, q1, dd, L, 1.0, col, 1, 2 if lod == 1 else 1, lerp(0.3, 0.9, q[4]), -0.10, (q[5] - 0.5) * 0.5)
                continue
            s_ = unit(np.cross(dd, Z)) if abs(dd[2]) < 0.98 else np.array((1.0, 0, 0))      # beside a player: a plate held level, a dish in the middle, every finger arched and its tip hanging
            nn = unit(np.cross(s_, dd) + s_ * (q[5] - 0.5) * 0.7)
            kk, dr = L / H, lerp(0.10, 0.30, q[4])

            def place(x, y):
                rr = math.hypot(x, y) / H
                wv = math.sin(7 * math.atan2(x, y + 1e-6)) * 0.035 * rr
                return q1 + dd * (y * kk * (1 - 0.10 * rr)) + s_ * (x * kk * (1 - 0.10 * rr)) + nn * (L * (0.16 * rr - (0.16 + dr) * rr ** 2.2 + wv)), unit(nn + (dd * y + s_ * x) / H * (0.9 * rr - 0.25))
            cell_card(mb, cell, place, col, 4 if fine else 2, 4 if fine else 2, solid=True)


def palm(mb, key, p, H=3.6, lod=0, dim=0.95):
    """Shuro: a trunk wrapped in brown fibre, stiff fans on long stalks, under them a skirt of dead ones that hang along the trunk."""
    rng = random.Random("palm:" + key)
    br = rng.randrange(16)
    p = np.asarray(p, float)
    mb.at = tuple(p[:2])
    a = rng.uniform(0, 6.28)
    lean = np.array((math.cos(a), math.sin(a), 0)) * 0.05
    P = np.array([p - Z * 0.1 + (Z * (H + 0.1) + lean * H * (t ** 1.5)) * t for t in np.linspace(0, 1, (9, 5, 3)[lod])])
    b = C["sheath"]
    u0, v0, u1, v1 = b.rect
    sides, n = (8, 6, 4)[lod], len(P)
    rows = []
    for i, q in enumerate(P):
        t = i / (n - 1)
        r = lerp(0.060, 0.082, min(1, t * 2)) * (1 + (0.14 if i % 2 else 0) * (lod == 0))
        rows.append([mb.v(q + np.array((math.cos(x), math.sin(x), 0)) * r) for x in [2 * math.pi * j / sides for j in range(sides)]])
    for i in range(n - 1):
        for j in range(sides):
            k = (j + 1) % sides
            f = lambda j: abs(((j / sides * 4 + 1) % 2) - 1)                                                                     # noqa: E731
            uu = [1 + lerp(u0, u1, 0.30 + 0.40 * f(x)) for x in (j, j + 1)]
            ns = [(math.cos(2 * math.pi * x / sides), math.sin(2 * math.pi * x / sides), 0.15) for x in (j, k)]
            va, vb = (v0 + (v1 - v0) * 0.12, v0 + (v1 - v0) * 0.62) if i % 2 == 0 else (v0 + (v1 - v0) * 0.62, v0 + (v1 - v0) * 0.12)
            c0, c1 = [(dim * lerp(0.3, 0.7, x / (n - 1)), 1.0, 0.25, PC.phase(br, 0)) for x in (i, i + 1)]
            mb.face([rows[i][j], rows[i][k], rows[i + 1][k], rows[i + 1][j]], [(uu[0], va), (uu[1], va), (uu[1], vb), (uu[0], vb)], MAT, [ns[0], ns[1], ns[1], ns[0]], [c0, c0, c1, c1])
    cell = C["palm"]
    top = P[-1]
    live = (20, 12, 7)[lod]
    for i in range(live):
        q = [rng.random() for _ in range(6)]
        t = i / live                                                    # 0 = youngest, upright
        el = lerp(1.35, -0.45, t ** 0.8)
        b_ = i * 2.399 + q[1] * 0.4
        d = np.array((math.cos(b_) * math.cos(el), math.sin(b_) * math.cos(el), math.sin(el)))
        q0 = top - Z * 0.30 * t
        stem = lerp(0.45, 0.75, q[3])
        q1 = q0 + d * stem - Z * 0.08 * stem * t
        pa = PC.phase(br, i)
        r = dim * lerp(1.0, 0.75, t)
        if lod < 2:
            stalk(mb, (q0, q1), 0.008, lambda x: (r * 0.8, 1 - 0.25 * x, 1.0, pa), "green")
        dd = unit(d - Z * (0.35 + 0.5 * t))
        s = unit(np.cross(d, Z) if abs(d[2]) < 0.98 else np.array((1.0, 0, 0)))
        nn = np.cross(s, dd)
        k = lerp(0.95, 1.20, q[4]) * (1.0, 1.1, 1.3)[lod]

        def place(x, y):
            rr = math.hypot(x, y)
            return q1 + dd * (y * k) + s * (x * k) - Z * (0.55 * rr * rr * k) - nn * (0.10 * abs(x) * k), unit(nn * (1 if nn[2] >= 0 else -1) + Z * 0.4)
        cell_card(mb, cell, place, lambda x, y: (r * lerp(0.6, 1.0, min(1, math.hypot(x, y) / 0.35)), 1 - 0.35 - 0.25 * min(1, math.hypot(x, y) / 0.35), 1.0, pa), (4, 2, 1)[lod], (4, 2, 2)[lod])
    old = C["palm_old"]
    for i in range((16, 9, 4)[lod]):                                    # the skirt: dead fans lie down along the trunk, the lowest ones oldest
        q = [rng.random() for _ in range(4)]
        t = i / (16, 9, 4)[lod]
        b_ = i * 2.399 + q[0] * 0.5
        o = np.array((math.cos(b_), math.sin(b_), 0))
        s = np.array((-o[1], o[0], 0))
        q0 = top - Z * (0.28 + 0.95 * t * min(1.0, H / 4)) + o * 0.07
        out = o * lerp(0.42, 0.10, t)
        k = lerp(0.95, 1.25, q[1]) * (1.0, 1.15, 1.5)[lod]
        pa = PC.phase(br, i + 3)
        r = dim * lerp(0.65, 0.9, t)
        cell_card(mb, old, lambda x, y: (q0 + (Z - out * (1 if y > 0 else 0)) * (y * k) + out * (-min(y, 0) * k) + s * (x * k) - o * (abs(x) * 0.5 * k), unit(o + Z * 0.35 + s * x)),
                  lambda x, y: (r, 1 - 0.12 * min(1, max(0, -y) / 0.5), 1.0, pa), (2, 1, 1)[lod], (2, 1, 1)[lod])


def stem(mb, P, r, sides=3):
    """Thin woody stem with the smooth bark of the trees builder."""
    import pl_trees as PT
    import tree_grow as G
    x0, w = G.BARK["smooth"]
    u0, u1 = (x0 + G.GUT) / G.SIZE, (x0 + w - G.GUT) / G.SIZE
    d = unit(P[-1] - P[0])
    a = unit(np.cross(d, (0.31, 0.95, 0.05)))
    b = np.cross(d, a)
    o = [a * math.cos(2 * math.pi * j / sides) + b * math.sin(2 * math.pi * j / sides) for j in range(sides)]
    ring = [[mb.v(q + x * r * (1 - 0.55 * i / (len(P) - 1))) for x in o] for i, q in enumerate(P)]
    v = 0.0
    for i in range(len(P) - 1):
        v1 = v + float(np.linalg.norm(P[i + 1] - P[i])) * 0.25
        for j in range(sides):
            k = (j + 1) % sides
            x, y = u0 + (u1 - u0) * 0.6 * j / sides, u0 + (u1 - u0) * 0.6 * (j + 1) / sides
            mb.face([ring[i][j], ring[i][k], ring[i + 1][k], ring[i + 1][j]], [(x, v), (y, v), (y, v1), (x, v1)], PT.BARK, [tuple(o[j]), tuple(o[k]), tuple(o[k]), tuple(o[j])], [(1, 1, 1, 1)] * 4)
        v = v1


class Sapling:
    """A young tree or a bush of the understorey (shii, oak, camphor, suckers of zelkova): two to five leaning stems, each with a rounded mass of sprays. This is what closes a shrine wood between
    knee and crown; without it the sky stands under the crowns. at = foot, o = way to the light (x, y), reach = how far it leans there."""

    def __init__(self, key, at, H, R, sp, o=(0, 0), reach=0.0, low=0.22, gap=0.40, near=None):
        import tree_grow as G
        rng = random.Random("sapling:" + key)
        self.at, self.sp = np.asarray(at, float), sp
        self.t = T = G.Tree("camphor", rng)
        self.lobes = []
        n = max(2, int(round(1.6 + H * 0.55 + R * 0.9)))
        a0 = rng.uniform(0, 6.28)
        lean = np.array((o[0], o[1], 0.0)) * reach
        for k in range(n):
            f = (k + 0.5) / n                                             # 0 = lowest, outside; 1 = the top
            a = a0 + k * 2.399 + rng.uniform(-0.4, 0.4)
            q = R * lerp(0.62, 0.50, f) * rng.uniform(0.85, 1.15)
            out = max(0.0, R - q) * lerp(1.0, 0.25, f)
            z = lerp(low * H + q * 0.75, H - q * 0.80, f)
            self.lobes.append((np.array((math.cos(a) * out, math.sin(a) * out, max(z, q * 0.7))) + lean * (0.3 + 0.7 * f), (q, q, q * rng.uniform(0.80, 1.10))))
        crown = G.Crown(self.lobes, zmin=min(0.35, 0.12 * H))
        c = np.array([x[0] for x in self.lobes])
        for q in crown.shell(rng, gap, inner=0.55 * R, under=0.55):
            k = int(np.argmin(np.linalg.norm(c - q, axis=1)))
            u = unit(q - c[k] + Z * 0.05)
            sz = rng.uniform(1.25, 1.75)
            d = unit(u * 0.75 + Z * rng.uniform(-0.15, 0.45) + G.rand_unit(rng) * 0.35)
            tilt = math.radians(rng.uniform(50, 82) if rng.random() < 0.62 else rng.uniform(-5, 22))
            up = unit(Z * math.cos(tilt) + unit(np.array((u[0], u[1], 0.0)) + 1e-6) * math.sin(tilt) + G.rand_unit(rng) * 0.20)
            T.spray(rng.choice(sp), q - d * 0.14 * sz, d, up, sz, k, near=bool(near and near(q + self.at)), dry=1.0 if rng.random() > 0.04 else 0.5)
        self.stems = []
        for k, (p, q) in enumerate(self.lobes):
            b = np.array((math.cos(k * 2.4), math.sin(k * 2.4), 0)) * 0.05 * R
            self.stems.append(((b - Z * 0.05), b * 1.5 + p * np.array((0.35, 0.35, 0.50)) + G.rand_unit(rng) * 0.06, p + Z * q[2] * 0.3))

    def write(self, mb, lod, mats=None, dim=1.0, droop=0.45):
        import pl_trees as PT
        import tree_grow as G
        mb.at = tuple(self.at[:2])
        T, out = self.t, G.Put(mb, tuple(self.at))
        if lod < 2:
            r = 0.007 + 0.0042 * max(p[2] for p, _ in self.lobes)
            for k, P in enumerate(self.stems):
                stem(mb, np.array(P) + self.at, r)
        n = len(T.sp)
        f0 = len(mb.faces)
        mid = np.array([p for p, _ in self.lobes])
        if lod == 0:
            for q in T.sp:
                if q["near"] and mats is not None and mats.boxes:
                    G.leaf_spray(out, dict(q, size=q["size"] * 0.8), mats.boxes, TREE, mats.lay, PT.BARK)
                    G.spray_card(out, PT.cells()[q["cell"]], dict(q, p=q["p"] - unit(q["d"]) * 0.10), TREE, 1, 1, droop=droop, fold=0.16)
                else:
                    G.spray_card(out, PT.cells()[q["cell"]], q, TREE, 1, 1, droop=droop, fold=0.16)
        else:
            for q, k, c in G.cluster(T.sp, max((8, 4)[lod - 1], int(n * (0.17, 0.11)[lod - 1]))):      # boughs with leaves of true size, no larger than the bush allows
                sp = {"cam": "cam", "shi": "shii", "oak": "oak", "zel": "zel"}[q["cell"][:3]]
                bough_card(out, sp, q, c, float(np.clip(0.52 * math.sqrt(k), 0.60, (1.20, 1.45)[lod - 1])), c - mid[int(np.argmin(np.linalg.norm(mid - c, axis=1)))], nv=2 if lod == 1 else 1)
        if dim < 1:
            for i in range(f0, len(mb.faces)):
                if mb.mats[i] in (TREE, MAT):
                    mb.cols[i] = [(q[0] * dim, q[1], q[2], q[3]) for q in mb.cols[i]]
        return mb


# ---------------------------------------------------------------- what lies there

def litter(mb, key, p, ground, S=0.45, lod=0, cell="litter_bamboo", dim=0.8, curl=5, lift=0.0):
    """A patch of fallen leaves that follows the ground (ground(x, y) -> (z, normal)); near ones have corners that stand up and some loose leaves of their own."""
    rng = random.Random("litter:" + key)
    c = C[cell]
    k = S / c.size[0]
    a = rng.uniform(0, 6.28)
    ca, sa = math.cos(a), math.sin(a)
    x0, y0 = p[0], p[1]
    mb.at = (x0, y0)
    pa = PC.phase(rng.randrange(16), rng.randrange(16))
    h = lift + rng.uniform(0.006, 0.014)
    nu = 2 if lod == 0 and S > 0.3 else 1

    def place(x, y):
        X, Y = x0 + (x * ca - y * sa) * k, y0 + (x * sa + y * ca) * k
        z, n = ground(X, Y)
        e = math.hypot(x, y) / (0.5 * c.size[0])
        return np.array((X, Y, z + h + (0.022 * (1 - e) if nu == 2 else 0.0) + 0.012 * rng.random() * (nu - 1))), n
    r = dim * rng.uniform(0.75, 1.05)
    cell_card(mb, c, place, lambda x, y: (r, 1.0, 1.0, pa), nu, nu, normal=None)
    if lod == 0:
        for i in range(curl):
            b, rr = rng.uniform(0, 6.28), S * 0.6 * math.sqrt(rng.random())
            X, Y = x0 + math.cos(b) * rr, y0 + math.sin(b) * rr
            z, n = ground(X, Y)
            t = rng.uniform(0, 6.28)
            s_, t_ = tangent(n)
            d = s_ * math.cos(t) + t_ * math.sin(t)
            L = rng.uniform(0.09, 0.15) if cell == "litter_bamboo" else rng.uniform(0.06, 0.10)
            lance(mb, np.array((X, Y, z + 0.010 + lift)), d + np.asarray(n) * rng.uniform(0.0, 0.6), L, L * (0.13 if cell == "litter_bamboo" else 0.42), "sasa_straw" if rng.random() < 0.6 else "straw",
                  (dim * rng.uniform(0.7, 1.0), 1.0, rng.uniform(0.2, 1.0), PC.phase(i, 3)), 2, rng.uniform(0.2, 1.0), 0.3, up=np.asarray(n))


def flat(mb, key, p, ground, S, cell="sticks", dim=0.8, lift=0.012):
    """One card on the ground: twigs, a drift."""
    rng = random.Random("flat:" + key)
    c = C[cell]
    k = S / c.size[0]
    a = rng.uniform(0, 6.28)
    ca, sa = math.cos(a), math.sin(a)
    mb.at = (p[0], p[1])
    pa = PC.phase(rng.randrange(16), 1)

    def place(x, y):
        X, Y = p[0] + (x * ca - y * sa) * k, p[1] + (x * sa + y * ca) * k
        z, n = ground(X, Y)
        return np.array((X, Y, z + lift)), n
    cell_card(mb, c, place, lambda x, y: (dim, 1.0, 1.0, pa), 1, 1)



PIECES = [
    PC.Piece("Tree_Bamboo", "bamboo", lambda mb, rng, lod: bamboo_clump(mb, "a", lod, n=11, dead=1, leaning=1), "tree", note="stand of moso, eleven culms of five ages"),
    PC.Piece("Tree_Bamboo_B", "bamboo", lambda mb, rng, lod: bamboo_clump(mb, "b", lod, n=9, dead=2, leaning=2), "tree", note="thinner stand, two dead culms, two that lean"),
    PC.Piece("Tree_Bamboo_C", "bamboo", lambda mb, rng, lod: bamboo_clump(mb, "c", lod, n=12, dead=1, leaning=0), "tree", note="dense stand"),
]
KINDS = {"bamboo": {"pieces": ["Tree_Bamboo", "Tree_Bamboo_B", "Tree_Bamboo_C"]}}


def chunks(lay):
    """Nature_MoundTrees (build.py --family mound --chunks)."""
    import pl_mound_wood
    return pl_mound_wood.chunks(lay)
