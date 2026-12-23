"""nature_trees.py - trees and shrubs of the graphics loop (GR-4 / GR-5 / GR-6 / GR-15; DECISIONS FR-190 ..).

A tree here is grown, not stamped: leaf pads are laid out in the outline of the species (vase, tiers, spire, umbrella, cloud dome), branches
grow towards them (space colonisation: every pad is reached by a twig that hangs on a limb), and the leaf sprays sit on the ends of the twigs.
What is left empty between the pads is the hole the sky shows through; a loose rim of single twigs breaks the outline. No opaque core.
soften() then looks from every leaf corner through the finished crown and writes how open it is (vertex colour R), bends the normals towards the
open side and gives the wind weight (G): one soft body with depth from single cards.

Every generator takes q: 1 = LOD0, below 1 = LOD1 (same skeleton and pads, a fraction of the cards, larger).
"""
import math

import numpy as np
from mathutils import Vector

import nature_lib as NL

Z = Vector((0, 0, 1))
BARK = "IW_Tree_Bark"
U1, STREET, WOOD, WILD = "IW_Tree_LeafAtlas", "IW_Tree_StreetLeafAtlas", "IW_Tree_WoodLeafAtlas", "IW_Nature_WildAtlas"
ZEL, CRAPE, DOG, TWIG = NL.QUAD[0], NL.QUAD[1], NL.QUAD[2], NL.QUAD[3]      # Nature_StreetLeafAtlas cells
BROAD, JUNIPER, PINE, GINKGO = (NL.QUAD[i] for i in range(4))               # Nature_LeafAtlas cells


# ---------------------------------------------------------------- skeleton

class Skel:
    """Nodes (position, parent). A parent always has the lower index."""

    def __init__(self, root):
        self.p, self.par, self.d = [np.array(root, float)], [-1], [np.array((0.0, 0.0, 1.0))]

    def add(self, p, par):
        p = np.array(p, float)
        d = p - self.p[par]
        self.p.append(p)
        self.par.append(par)
        self.d.append(d / max(np.linalg.norm(d), 1e-9))
        return len(self.p) - 1

    def path(self, start, pts):
        """Appends a polyline to node `start`; returns the node ids."""
        ids = []
        for p in pts:
            start = self.add(p, start)
            ids.append(start)
        return ids

    def grow(self, attr, step, kill, infl, trop=(0, 0, 0), keep=0.45, rounds=60):
        """Space colonisation: each attractor pulls the nearest node; a node that is pulled grows one step; reached attractors go."""
        A = np.array(attr, float)
        nd = np.full(len(A), np.inf)
        ni = np.zeros(len(A), int)
        trop = np.array(trop, float)

        def see(ids):
            for i in ids:
                d = np.linalg.norm(A - self.p[i], axis=1)
                m = d < nd
                nd[m], ni[m] = d[m], i
        see(range(len(self.p)))
        alive = nd > kill
        for _ in range(rounds):
            act = np.nonzero(alive & (nd < infl))[0]
            if not len(act):
                break
            new = []
            for i in np.unique(ni[act]):
                v = A[act[ni[act] == i]] - self.p[i]
                v = (v / np.linalg.norm(v, axis=1)[:, None]).sum(0)
                v /= max(np.linalg.norm(v), 1e-6)
                v = v + self.d[i] * keep + trop
                p = self.p[i] + v / max(np.linalg.norm(v), 1e-6) * step
                if np.linalg.norm(np.array(self.p[max(0, i - 400):]) - p, axis=1).min() > 0.35 * step:
                    new.append(self.add(p, i))
            if not new:
                break
            see(new)
            alive &= nd > kill

    def prune(self, bad):
        """Takes away every node for which bad(position) holds, with all that grows on it."""
        gone, idx = [False] * len(self.p), {}
        q = Skel(self.p[0])
        idx[0] = 0
        for i in range(1, len(self.p)):
            gone[i] = gone[self.par[i]] or bad(self.p[i])
            if not gone[i]:
                idx[i] = q.add(self.p[i], idx[self.par[i]])
        self.p, self.par, self.d = q.p, q.par, q.d

    def radii(self, tip, root, expo=2.3):
        n = len(self.p)
        a = np.zeros(n)
        kids = np.zeros(n, int)
        for i in range(n - 1, -1, -1):
            if a[i] == 0:
                a[i] = 1.0
            if self.par[i] >= 0:
                a[self.par[i]] += a[i]
                kids[self.par[i]] += 1
        r = a ** (1 / expo)                                   # in tip radii
        k = math.log(root / tip) / max(math.log(r[0]), 1e-6)
        self.r, self.kids = tip * r ** k, kids
        return self.r

    def chains(self):
        """[(node ids)]: every node belongs to the chain of its thickest line; a side chain starts at its parent node."""
        heavy = {}
        for i in range(1, len(self.p)):
            p = self.par[i]
            if p not in heavy or self.r[i] > self.r[heavy[p]]:
                heavy[p] = i
        out = []
        for i in range(len(self.p)):
            if i and heavy.get(self.par[i]) == i:
                continue
            c = [self.par[i]] if i else []
            j = i
            while j is not None:
                c.append(j)
                j = heavy.get(j)
            if len(c) > 1:
                out.append(c)
        return out

    def draw(self, mb, rmin, sides=(8, 6, 4, 3), flare=1.5, mat=BARK, coarse=1):
        """Tubes: sides by radius (> 9 cm, > 4 cm, > 1.8 cm, thinner), fewer rings on thin wood."""
        for c in self.chains():
            if self.r[c[1]] < rmin:
                continue
            side_chain = c[0] != 0
            keep, r0 = [], self.r[c[1]]
            every = coarse * (1 if r0 > 0.05 else 2) + (1 if coarse > 1 and r0 < 0.03 else 0)
            for k, i in enumerate(c):
                if self.r[i] < rmin * 0.8 and k > 1:
                    keep.append(i)
                    break
                if k % every == 0 or k == len(c) - 1:
                    keep.append(i)
            if len(keep) < 2:
                continue
            pts = [Vector(self.p[i]) for i in keep]
            rad = [self.r[i] for i in keep]
            if side_chain:
                rad[0] = min(rad[0] * 0.85, rad[1] * 1.35)
            else:
                rad[0] *= flare
                if len(rad) > 2:
                    rad[1] *= 1.0 + (flare - 1) * 0.25
            if len(c) == len(keep) or keep[-1] == c[-1]:
                rad[-1] *= 0.5
            n = sides[0] if r0 > 0.09 else sides[1] if r0 > 0.04 else sides[2] if r0 > 0.018 else sides[3]
            NL.tube(mb, pts, rad, n, mat)

    def tips(self):
        return [i for i in range(len(self.p)) if self.kids[i] == 0]


def pads(rng, centres, per, radius, flat):
    """Attractors: a cloud of points round every pad centre."""
    out = []
    for c, k in centres:
        for _ in range(per):
            v = NL.rand_dir(rng) * (radius * k * rng.random() ** 0.4)
            out.append((c[0] + v.x, c[1] + v.y, c[2] + v.z * flat))
    return out


def spaced(rng, n, sample, gap, tries=60):
    """n samples (point, size factor) at least gap x mean size apart (the gaps are the sky)."""
    out = []
    for _ in range(n):
        for _ in range(tries):
            p, k = sample()
            if all((p - q).length > gap * (k + kq) * 0.5 for q, kq in out):
                out.append((p, k))
                break
    return out


# ---------------------------------------------------------------- leaves

def spray(mb, rng, p, d, size, rect, mat, up=0.5, droop=0.15, bend=True, aspect=1.0, roll=None, tint=None, anchor=0.05):
    """One leaf spray: its stem at p, growing along d, the blade turned towards the sky by `up` (0 = any way, 1 = flat), tip drooping."""
    d = Vector(d).normalized()
    n = NL.rand_dir(rng)
    n = n - d * n.dot(d)
    s = Z - d * d.z
    n = (n.normalized() if n.length > 1e-3 else Vector((1, 0, 0))) * (1 - up) + (s.normalized() if s.length > 0.05 else n) * up
    n = n - d * n.dot(d)
    n = n.normalized() if n.length > 1e-3 else d.orthogonal().normalized()
    side = d.cross(n).normalized()
    if rng.random() < 0.5:
        rect = (rect[2], rect[1], rect[0], rect[3])
    h, w = size * aspect, size
    b = Vector(p) - d * (h * anchor)
    y = tint if tint is not None else (1.0 if rng.random() > 0.05 else rng.uniform(0.3, 0.7))
    c0, c1 = (1.0, 0.7, y), (1.0, 0.0, y)
    if bend:
        d2 = (d - Z * (droop * 2.2)).normalized()
        m = b + d * (h * 0.5)
        NL.bent_card(mb, [b, m, m + d2 * (h * 0.5)], [side, side, side], w, rect, mat, n, cols=[c0, (1.0, 0.35, y), c1])
    else:
        NL.card(mb, b, n, w, h, rect, mat, anchor=0.0, up_hint=tuple(d), ln=tuple(n), col=[c0, c0, c1, c1])


def leaves(mb, rng, sk, rects, mat, size, per_tip, q, along=0.35, zmin=None, up=0.4, droop=0.15, rleaf=0.02, bend=0.35, aspect=1.0,
           spread=0.7, centre=None):
    """Sprays on every twig end and (with probability `along`) on the thin wood behind it."""
    big = 1.0 + 0.8 * (1 - q)
    for i in range(1, len(sk.p)):
        tip = sk.kids[i] == 0
        if not tip and (sk.r[i] > rleaf or rng.random() > along):
            continue
        if q < 1 and rng.random() > 0.2 + 0.8 * q:
            continue
        n = per_tip if tip else 1
        if q < 1:
            n = max(1, int(n * 0.6))
        p, d = Vector(sk.p[i]), Vector(sk.d[i])
        for k in range(n):
            v = (d + NL.rand_dir(rng) * (spread if tip else 1.2) * (0.5 if k == 0 else 1.0)).normalized()
            s = size * big * rng.uniform(0.8, 1.2)
            if zmin is not None and p.z + min(0.0, v.z - droop) * s * aspect - 0.35 * s * (1 - abs(v.z)) < zmin:
                v = (v + Z * 0.9).normalized()
                if p.z - 0.25 * s < zmin:
                    continue
            rect = rects(p, rng) if callable(rects) else rects
            spray(mb, rng, p, v, s, rect, mat, up=up, droop=droop, bend=q >= 1 and rng.random() < bend, aspect=aspect)


def rim(mb, rng, sk, centre, n, size, rect, mat, zmin, out=0.3, bare=0, twig=0.004):
    """Single twigs that stand out of the crown: the outline is loose, not cut. The outermost twig ends get them."""
    c = np.array(centre, float)
    tips = sk.tips()
    tips.sort(key=lambda i: -np.linalg.norm(sk.p[i] - c))
    tips = tips[:max(n * 2, 1)]
    rng.shuffle(tips)
    for k, i in enumerate(tips[:n + bare]):
        p = Vector(sk.p[i])
        o = Vector(sk.p[i] - c)
        d = (o.normalized() * 0.8 + Vector(sk.d[i]) * 0.5 + NL.rand_dir(rng) * 0.35 + Z * 0.12).normalized()
        s = size * rng.uniform(0.75, 1.25)
        if p.z + min(0.0, d.z) * s < zmin:
            continue
        if k < n:
            spray(mb, rng, p + d * (s * out * rng.uniform(0.2, 0.8)), d, s, rect, mat, up=0.3, droop=0.2, bend=False, anchor=0.12)
        else:
            e = p + d * s * 0.7
            NL.tube(mb, [p, p.lerp(e, 0.5) + NL.rand_dir(rng) * 0.04, e], [twig * 1.6, twig, twig * 0.5], 3, BARK)


def _dirs(n=26):
    i = np.arange(n) + 0.5
    ph = np.arccos(1 - 2 * i / n)
    th = math.pi * (1 + 5 ** 0.5) * i
    return np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1)


def soften(mb, f0, voxel=0.22, reach=2.4, dense=0.55, keep=0.25, lo=None, hi=None, sky=0.5, floor=0.0, ground=None):
    """Vertex colour R (openness) and bent normals for the leaf faces from f0 on. The crown is a fog of leaf area in voxels; every corner looks
    in 26 directions and adds up what it can see. keep = weight of the card's own normal (a little life between the cards)."""
    fs = [i for i in range(f0, len(mb.faces)) if NL.one_sheet(mb.mats[i])]
    if not fs:
        return
    co = np.array(mb.co)
    P, area = [], []
    for i in fs:
        q = co[mb.faces[i]]
        a = 0.5 * np.linalg.norm(np.cross(q[1] - q[0], q[2] - q[0]))
        if len(q) == 4:
            a += 0.5 * np.linalg.norm(np.cross(q[2] - q[0], q[3] - q[0]))
            S = [(q[0] * (1 - u) + q[1] * u) * (1 - v) + (q[3] * (1 - u) + q[2] * u) * v for u in (0.2, 0.5, 0.8) for v in (0.2, 0.5, 0.8)]
        else:
            S = [q.mean(0), q[0] * 0.6 + q[1] * 0.2 + q[2] * 0.2, q[0] * 0.2 + q[1] * 0.6 + q[2] * 0.2, q[0] * 0.2 + q[1] * 0.2 + q[2] * 0.6]
        P += S
        area += [a / len(S)] * len(S)
    P, area = np.array(P), np.array(area)
    o = P.min(0) - voxel
    dim = np.ceil((P.max(0) + voxel - o) / voxel).astype(int) + 1
    g = np.zeros(dim)
    ix = ((P - o) / voxel).astype(int)
    np.add.at(g, tuple(ix.T), area)
    g *= 0.5 * dense / voxel ** 3                              # extinction per metre (random leaf angles: half the area)
    corners = np.array(sorted({v for i in fs for v in mb.faces[i]}))
    D = _dirs()
    w = 1.0 + sky * D[:, 2]
    steps = max(4, int(reach / voxel))
    see, bent = np.empty(len(corners)), np.empty((len(corners), 3))
    for c0 in range(0, len(corners), 12000):                   # in slices: the whole mound at once would take gigabytes
        V = co[corners[c0:c0 + 12000]]
        tau = np.zeros((len(V), len(D)))
        for k in range(1, steps + 1):
            X = V[:, None, :] + D[None] * (voxel * (k - 0.35))
            J = ((X - o) / voxel).astype(int)
            ok = ((J >= 0) & (J < dim)).all(2)
            J = np.clip(J, 0, dim - 1)
            tau += np.where(ok, g[J[..., 0], J[..., 1], J[..., 2]], 0) * voxel
            if ground is not None:
                tau += np.where(X[..., 2] < ground, 3.0, 0)
        T = np.exp(-tau) * w
        see[c0:c0 + 12000] = T.sum(1) / w.sum()
        bent[c0:c0 + 12000] = (T[..., None] * D[None]).sum(1)
    bent /= np.maximum(np.linalg.norm(bent, axis=1), 1e-6)[:, None]
    a, b = np.quantile(see, 0.04) if lo is None else lo, np.quantile(see, 0.9) if hi is None else hi
    openn = np.clip((see - a) / max(b - a, 1e-3), 0, 1) * (1 - floor) + floor
    at = {v: k for k, v in enumerate(corners)}
    for i in fs:
        f = mb.faces[i]
        ln, c = mb.lnor[i], mb.cols[i]
        own = [np.array(ln if isinstance(ln[0], (int, float)) else ln[j]) for j in range(len(f))]
        N, C = [], []
        for j, v in enumerate(f):
            k = at[v]
            n0 = own[j] if own[j] @ bent[k] >= 0 else -own[j]
            n = bent[k] * (1 - keep) + n0 * keep + np.array((0, 0, 0.12))
            N.append(tuple(n / max(np.linalg.norm(n), 1e-6)))
            c0 = (1.0, 1.0, 1.0) if c is None else c if isinstance(c[0], (int, float)) else c[j]
            C.append((float(openn[k]) * c0[0], c0[1], c0[2]))
        mb.lnor[i], mb.cols[i] = N, C


# ---------------------------------------------------------------- species

def _trunk(sk, rng, base, z1, lean, step=0.3, wander=0.012, start=0):
    """Trunk nodes from the ground to height z1 above base."""
    b = np.array(base, float)
    n = max(2, int(round(z1 / step)))
    ph = rng.uniform(0, 6.28)
    pts = [b + np.array((lean[0] * (k / n) + wander * math.sin(2.1 * k + ph), lean[1] * (k / n) + wander * math.cos(1.7 * k + ph), z1 * k / n))
           for k in range(1, n + 1)]
    return sk.path(start, pts)


def _limb(p, az, el, L, n, curve=0.0, rng=None, wob=0.0):
    """Polyline of n points from p: starts at elevation el and bends by `curve` (radians, + = up) over its length."""
    out, q = [], np.array(p, float)
    a = az
    for k in range(n):
        e = el + curve * (k + 0.5) / n
        if rng:
            a += rng.uniform(-wob, wob)
            e += rng.uniform(-wob, wob)
        q = q + np.array((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))) * (L / n)
        out.append(q.copy())
    return out


# form: how the crown is laid out. fork: height of the first limbs (x H); limbs (n, elevation lo/hi, length x H, curve);
# top(r) / bot(r): crown surface and underside over the relative radius; pads (n, radius x R, flat, per pad); card size x H^0.5
FORM = {
    "zelkova": dict(fork=0.27, limbs=(7, 1.08, 1.30, 0.30, -0.10), top=lambda r: 1.0 - 0.26 * r ** 2.4, bot=lambda r: 0.40 + 0.20 * r, low=0.30,
                    pads=(84, 0.19, 0.7, 9), gap=0.95, size=0.215, up=0.35, droop=0.10, edge=1.0),
    "camphor": dict(fork=0.20, limbs=(6, 0.55, 1.10, 0.30, 0.25), top=lambda r: 0.42 + 0.58 * math.sqrt(max(0.0, 1 - 0.92 * r * r)),
                    bot=lambda r: 0.32 + 0.06 * r, low=0.14, pads=(92, 0.21, 0.72, 10), gap=1.02, size=0.225, up=0.3, droop=0.12, edge=1.0),
    "oak": dict(fork=0.24, limbs=(5, 0.45, 1.15, 0.32, 0.20), top=lambda r: 0.50 + 0.50 * (1 - r ** 2.2), bot=lambda r: 0.30 + 0.10 * r, low=0.15,
                pads=(70, 0.22, 0.65, 11), gap=1.12, size=0.225, up=0.3, droop=0.15, edge=1.0),
    "cherry": dict(fork=0.24, limbs=(4, 0.38, 0.70, 0.42, -0.15), top=lambda r: 1.0 - 0.36 * r ** 2.0, bot=lambda r: 0.60 - 0.16 * r, low=0.45,
                   pads=(74, 0.18, 0.45, 9), gap=1.0, size=0.215, up=0.45, droop=0.35, edge=1.0),
    "crape": dict(fork=0.0, limbs=(5, 1.18, 1.36, 0.50, -0.45), top=lambda r: 1.0 - 0.30 * r ** 2.0, bot=lambda r: 0.52 + 0.04 * r, low=0.5,
                  pads=(52, 0.22, 0.7, 9), gap=0.95, size=0.235, up=0.3, droop=0.05, edge=1.0),
}


def grown(mb, rng, base, H, R, form, trunk_r, q=1.0, low=False, rects=ZEL, mat=WOOD, zmin=None, twig_rect=None, twig_mat=None, n_rim=40, bare=8,
          cards=3, wood=1.0, size=1.0, lean=0.03, along=0.35, fill=1.0, avoid=None):
    """A tree of a FORM. avoid(position) = space that stays free (no branch, no leaf). Returns (skeleton, index of its first face)."""
    F = FORM[form]
    f0 = len(mb.faces)
    b = np.array(base, float)
    sk = Skel(b - np.array((0, 0, 0.15)))
    ln = (rng.uniform(-lean, lean) * H, rng.uniform(-lean, lean) * H)
    n, e0, e1, L, curve = F["limbs"]
    a0 = rng.uniform(0, 6.28)
    step = max(0.2, 0.036 * H)
    if F["fork"] > 0:
        tr = _trunk(sk, rng, b, F["fork"] * H * (0.7 if low else 1.0), ln, step)
    for k in range(n):
        az = a0 + 2 * math.pi * k / n + rng.uniform(-0.3, 0.3)
        el = rng.uniform(e0, e1)
        LL = L * H * rng.uniform(0.85, 1.15)
        m = max(3, int(LL / step))
        if F["fork"] > 0:
            s = tr[-1] if k < 2 else tr[max(0, len(tr) - 1 - rng.randrange(0, max(1, len(tr) // 3) + 1))]
            sk.path(s, _limb(sk.p[s], az, el, LL, m, curve, rng, 0.05))
        else:                                                    # many stems from the ground
            q0 = b + np.array((math.cos(az), math.sin(az), 0)) * trunk_r * 1.6
            s = sk.add(q0 + np.array((0, 0, 0.05)), 0)
            sk.path(s, _limb(sk.p[s], az, el, LL, m, curve, rng, 0.05))
    bot = (lambda r: F["low"]) if low else F["bot"]
    np_, pr, flat, per = F["pads"]
    big = min(1.5, max(1.0, H / 8.0))                            # a large crown has more pads, not larger holes
    np_, pr, per = int(np_ * big ** 1.4 * fill), pr / big ** 0.35, max(6, int(per / big ** 0.5))
    sq = rng.uniform(0.88, 1.0)
    skew = [(rng.uniform(0, 6.28), rng.uniform(0.05, 0.14), k) for k in (1, 2, 3)]

    def sample():
        a = rng.uniform(0, 6.28)
        r = math.sqrt(rng.random()) * 0.95
        f = min(1.02, 0.94 + sum(am * math.cos(kk * a + ph) for ph, am, kk in skew))      # no tree is round; never wider than the layout says
        zt, zb = F["top"](r) * H, bot(r) * H
        z = zb + (zt - zb) * (rng.random() ** 0.55 if r < 0.75 else rng.random() ** 0.8)
        k = rng.uniform(0.75, 1.25)
        z = min(z, zt - pr * R * k * flat * 0.5)
        return Vector((b[0] + ln[0] + math.cos(a) * r * R * f, b[1] + ln[1] + math.sin(a) * r * R * f * sq, b[2] + z)), k * pr * R
    cs = spaced(rng, np_, sample, F["gap"] * 1.55 / big ** 0.4)
    cs = [(c, 1.0 * k / (pr * R)) for c, k in cs]
    sk.grow(pads(rng, cs, per, pr * R, flat), step, step * 0.95, 0.6 * H, trop=(0, 0, 0.10), keep=0.5)
    if avoid:
        sk.prune(avoid)
    sk.radii(0.006 * (H / 6.0) ** 0.5, trunk_r)
    full = q >= 1
    sk.draw(mb, (0.0085 if full else min(0.03, 0.45 * trunk_r)) / wood, sides=((8, 5, 3, 3) if wood >= 1 else (6, 4, 3, 3)) if full else (5, 4, 3, 3), coarse=(1 if wood >= 1 else 2) if full else 3)
    s = F["size"] * math.sqrt(H) * size
    zlow = None if zmin is None else b[2] + zmin
    leaves(mb, rng, sk, rects, mat, s, cards, q, zmin=zlow, up=F["up"], droop=F["droop"], along=along)
    if full and n_rim:
        c = b + np.array((ln[0], ln[1], H * 0.6))
        rim(mb, rng, sk, c, n_rim, s * 0.85, twig_rect or TWIG, twig_mat or mat, b[2] if zlow is None else zlow, bare=bare)
    return sk, f0


def _finish(mb, f0, H, **kw):
    soften(mb, f0, voxel=kw.pop("voxel", max(0.16, 0.05 * H ** 0.8)), **kw)


def dogwood(mb, rng, base, H, R, rt, q=1.0, zmin=1.9):
    """Dogwood (ハナミズキ, the most planted street tree of Saitama): a slim leader with flat tiers of branches, gaps between the tiers."""
    f0 = len(mb.faces)
    b = np.array(base, float)
    sk = Skel(b - np.array((0, 0, 0.15)))
    step = 0.2
    tr = _trunk(sk, rng, b, 0.86 * H, (rng.uniform(-0.1, 0.1), rng.uniform(-0.1, 0.1)), step, 0.02)
    cs = []
    a = rng.uniform(0, 6.28)
    for t, f, n in ((0.40, 0.80, 4), (0.52, 1.0, 5), (0.66, 0.90, 5), (0.79, 0.66, 4), (0.91, 0.36, 3)):
        s = tr[min(len(tr) - 1, max(0, int(t * H / step) - 2))]
        a += 0.6
        for k in range(n):
            az = a + 2 * math.pi * k / n + rng.uniform(-0.25, 0.25)
            L = R * f * rng.uniform(0.75, 1.0)
            sk.path(s, _limb(sk.p[s], az, 0.42, L * 0.62, max(2, int(L * 0.62 / step)), -0.35, rng, 0.04))
            for rr, da in ((0.55, -0.22), (0.62, 0.25), (0.92, 0.0)):
                c = b + np.array((math.cos(az + da) * L * rr, math.sin(az + da) * L * rr, t * H + rng.uniform(-0.05, 0.12)))
                cs.append((Vector(c), rng.uniform(0.9, 1.25)))
    cs.append((Vector(b + np.array((0, 0, 0.95 * H))), 0.9))
    sk.grow(pads(rng, cs, 9, 0.18 * R, 0.45), step, step * 0.95, 0.5 * H, trop=(0, 0, 0.04))
    sk.radii(0.006, rt)
    full = q >= 1
    sk.draw(mb, 0.008 if full else 0.02, sides=(8, 5, 3, 3) if full else (4, 3, 3, 3), coarse=1 if full else 3)
    leaves(mb, rng, sk, DOG, STREET, 0.50, 4, q, zmin=b[2] + zmin, up=0.62, droop=0.2, along=0.4, spread=0.6)
    if full:
        rim(mb, rng, sk, b + np.array((0, 0, 0.6 * H)), 30, 0.42, TWIG, STREET, b[2] + zmin, bare=5)
    _finish(mb, f0, H)


def ginkgo_young(mb, rng, base, H, R, rt, q=1.0, zmin=2.2):
    """Young street ginkgo: a straight leader and short steep side branches clothed with leaves along their whole length; a narrow, spiky spire."""
    f0 = len(mb.faces)
    b = np.array(base, float)
    sk = Skel(b - np.array((0, 0, 0.15)))
    step = 0.22
    tr = _trunk(sk, rng, b, 0.97 * H, (rng.uniform(-0.06, 0.06), rng.uniform(-0.06, 0.06)), step, 0.012)
    a, n = rng.uniform(0, 6.28), 30
    spurs = []
    for k in range(n):
        t = 0.29 + 0.62 * (k + rng.uniform(-0.3, 0.3)) / n
        a += 2.4 + rng.uniform(-0.3, 0.3)
        u = (t - 0.29) / 0.62
        L = R * (1.25 - 0.85 * u) * rng.uniform(0.7, 1.12) * (0.75 if u < 0.06 else 1.0)
        el = 0.62 + 0.25 * u + rng.uniform(-0.12, 0.12)
        s = tr[min(len(tr) - 1, int(t * H / step))]
        ids = sk.path(s, _limb(sk.p[s], a, el, L, max(2, int(L / step)), 0.35, rng, 0.05))
        spurs += ids
        if L > 0.9 and rng.random() < 0.6:
            m = ids[len(ids) // 3]
            spurs += sk.path(m, _limb(sk.p[m], a + rng.choice((-1, 1)) * rng.uniform(0.5, 0.9), el - 0.1, L * 0.5, max(2, int(L * 0.5 / step)), 0.35, rng, 0.05))
    spurs += tr[-4:]
    sk.radii(0.007, rt, 2.0)
    full = q >= 1
    sk.draw(mb, 0.007 if full else 0.02, sides=(8, 5, 4, 3) if full else (4, 3, 3, 3), coarse=1 if full else 3)
    for i in spurs:
        if not full and rng.random() > 0.2 + 0.8 * q:
            continue
        p, d = Vector(sk.p[i]), Vector(sk.d[i])
        for k in range((3 if sk.kids[i] == 0 else 2) if full else 1):
            v = (d * 0.7 + NL.rand_dir(rng) * 0.75 + Z * 0.15).normalized()
            s = rng.uniform(0.42, 0.60) * (1.0 + 0.8 * (1 - q))
            if p.z + min(0, v.z) * s < b[2] + zmin:
                continue
            spray(mb, rng, p, v, s, GINKGO, U1, up=0.25, droop=0.1, bend=full and k == 0, anchor=0.12)
    _finish(mb, f0, H)


def crape_rect(b, H, R):
    """Crape myrtle: the panicles sit on the outside of the upper crown only."""
    def f(p, rng):
        h = (p.z - b[2]) / H
        r = math.hypot(p.x - b[0], p.y - b[1]) / R
        return CRAPE if (h > 0.62 and rng.random() < 0.35 + 0.6 * max(r, (h - 0.62) * 2.4)) else ZEL
    return f


def street_tree(mb, rng, variant, q=1.0):
    """The five street trees: 0 zelkova (vase), 1 dogwood (tiers), 2 crape myrtle in bloom (many stems), 3 young ginkgo (spire), 4 cherry (umbrella)."""
    O = (0.0, 0.0, 0.0)
    if variant == 0:
        f0 = grown(mb, rng, O, 7.2, 2.9, "zelkova", 0.125, q, mat=STREET, zmin=2.35, n_rim=46, bare=8)[1]
        _finish(mb, f0, 7.2)
    elif variant == 1:
        dogwood(mb, rng, O, 4.7, 2.05, 0.085, q)
    elif variant == 2:
        f0 = grown(mb, rng, O, 4.3, 1.95, "crape", 0.042, q, rects=crape_rect(O, 4.3, 1.95), mat=STREET, zmin=1.6, n_rim=26, bare=4, size=0.95)[1]
        _finish(mb, f0, 4.3)
    elif variant == 3:
        ginkgo_young(mb, rng, O, 7.4, 1.65, 0.11, q)
    else:
        f0 = grown(mb, rng, O, 5.6, 2.8, "cherry", 0.13, q, mat=STREET, zmin=2.0, n_rim=42, bare=8)[1]
        _finish(mb, f0, 5.6)


def yard_tree(mb, rng, variant, q=1.0):
    """Small trees of the front gardens that stand in the light of a street lamp (FR-343): 0 a round evergreen, 1 a crape myrtle. No grate."""
    if variant == 1:
        return street_tree(mb, rng, 2, q)
    f0 = grown(mb, rng, (0.0, 0.0, 0.0), 4.4, 1.75, "camphor", 0.085, q, mat=STREET, zmin=1.45, n_rim=34, bare=4)[1]
    _finish(mb, f0, 4.4)


def garden_tree(mb, rng, base, H, R, form, q=1.0, low=False, trunk_r=None, rects=ZEL, n_rim=46, bare=9, cards=3, soft=True, wood=1.0, fill=1.0, size=1.0, avoid=None):
    """Old trees of the mound and the gardens (camphor, oak, zelkova, cherry): thick trunk, WoodLeafAtlas (darker leaves)."""
    rt = trunk_r or (0.030 * H + 0.05 if form == "cherry" else 0.026 * H + 0.09)
    sk, f0 = grown(mb, rng, base, H, R, form, rt, q, low=low, rects=rects, n_rim=n_rim, bare=bare, cards=cards, wood=wood, fill=fill, size=size, avoid=avoid)
    if soft:
        _finish(mb, f0, H)
    return sk


# ---------------------------------------------------------------- shrubs, hedges, junipers

def bush(mb, rng, c, rx, ry, h, n, size, rect=BROAD, mat=U1, shoots=0, lobes=3, inner=0.35, dry=0.04, z0=0.0, sides=None, twigs=3):
    """A mass of short sprays on a lumpy half dome that stands on the ground: outer sprays point out and up, an inner layer fills the depth.
    n = cards (one quad each). shoots = longer sprigs over the outline."""
    c = Vector(c)
    L = [(Vector((rng.uniform(-0.35, 0.35) * rx, rng.uniform(-0.35, 0.35) * ry, 0)), rng.uniform(0.7, 1.0)) for _ in range(lobes)] or [(Vector((0, 0, 0)), 1.0)]
    L[0] = (L[0][0] * 0.4, 1.0)

    def surf(d):
        """Distance to the outside of the lobes along unit direction d (dome radii rx, ry, h)."""
        best = 0.0
        for o, k in L:
            kx, ky, kz = rx * 0.72 * k, ry * 0.72 * k, h * k
            A = (d.x / kx) ** 2 + (d.y / ky) ** 2 + (d.z / kz) ** 2
            B = -2 * (d.x * o.x / kx ** 2 + d.y * o.y / ky ** 2)
            C = (o.x / kx) ** 2 + (o.y / ky) ** 2 - 1
            D = B * B - 4 * A * C
            if D > 0:
                best = max(best, (-B + math.sqrt(D)) / (2 * A))
        return best
    for k in range(twigs):
        a = rng.uniform(0, 6.28)
        d = Vector((math.cos(a) * 0.5, math.sin(a) * 0.5, 1)).normalized()
        e = c + d * surf(d) * 0.75 + Z * z0
        NL.tube(mb, [c + Vector((math.cos(a) * 0.04, math.sin(a) * 0.04, -0.04)), c.lerp(e, 0.5) + NL.rand_dir(rng) * 0.04, e], [0.018, 0.012, 0.006], 3, BARK)
    for k in range(n):
        d = NL.rand_dir(rng, 0.02, 1.0)
        r = surf(d)
        inside = k < n * inner
        f = rng.uniform(0.45, 0.72) if inside else rng.uniform(0.80, 0.98)
        s = size * rng.uniform(0.8, 1.2) * (1.15 if inside else 1.0)
        p = c + d * r * f + Z * z0 - d * s * 0.45
        v = (d * 0.9 + Z * 0.45 + NL.rand_dir(rng) * 0.6).normalized()
        if p.z < c.z + 0.02:
            p.z = c.z + 0.02
        spray(mb, rng, p, v, s, rect, mat, up=0.25, bend=False, tint=rng.uniform(0.0, 0.4) if rng.random() < dry else None)
    for k in range(shoots):
        d = NL.rand_dir(rng, 0.45, 1.0)
        p = c + d * surf(d) * 0.80 + Z * z0
        s = size * rng.uniform(0.9, 1.35)
        spray(mb, rng, p, (d * 0.5 + Z + NL.rand_dir(rng) * 0.25).normalized(), s * 0.8, TWIG if mat in (STREET, WOOD) else rect, mat, up=0.1, bend=False, aspect=1.25)


def shrub(mb, rng, H, R, variant=0):
    """Garden shrub 2-3 m (camellia / osmanthus): several stems, egg-shaped, loose; variant 1 leans and has a thin side."""
    f0 = len(mb.faces)
    b = Vector((0, 0, 0))
    for k in range(5):
        a = 2 * math.pi * k / 5 + rng.uniform(-0.4, 0.4)
        o = Vector((math.cos(a), math.sin(a), 0))
        NL.tube(mb, [b + o * 0.07 - Z * 0.05, b + o * R * 0.22 + Z * H * 0.22, b + o * R * 0.38 + Z * H * 0.5, b + o * R * 0.45 + Z * H * 0.72],
                [0.032, 0.024, 0.016, 0.008], 4, BARK)
    lean = Vector((0.12, 0.05, 0)) * (variant * R)
    parts = ((0.0, 0.0, 0.30, 0.86, 0.95), (0.35, 0.22, 0.20, 0.55, 0.62), (-0.32, -0.25, 0.26, 0.50, 0.60), (0.05, -0.36, 0.14, 0.44, 0.55))
    for i, (x, y, z, hh, r) in enumerate(parts[:4 if variant == 0 else 3]):
        bush(mb, rng, b + Vector((x * R, y * R, 0)) + lean * z * 2, R * r, R * r * 0.92, H * (hh - z * 0.55), int((190, 95, 95, 70)[i]), 0.33, ZEL if variant else DOG, WOOD,
             shoots=(16, 6, 6, 5)[i], lobes=3, z0=z * H, twigs=0)
    soften(mb, f0, voxel=0.14, reach=1.0, ground=0.0)


def hedge(mb, rng, L=1.35, H=1.28, D=0.60, variant=0):
    """Clipped hedge piece along X (front faces -Y). Pieces stand every 1.2 m and overlap by 0.15 m, so a row has no joints. The clip of June has
    grown out: the top runs +-6 cm and carries 8-20 cm shoots, the faces belly; variant 1 has a thin place, variant 2 a brown patch; cut and
    fallen leaves lie at the foot."""
    f0 = len(mb.faces)
    hx, hy, zb = L / 2, D / 2, 0.07
    ph = rng.uniform(0, 6.28)
    top = lambda x: H - 0.06 + 0.045 * math.sin(3.1 * x + ph) + 0.02 * math.sin(9 * x + 2 * ph)  # noqa: E731
    thin = (rng.uniform(-0.25, 0.25), H * 0.52, 0.26) if variant == 1 else None
    brown = (rng.uniform(-0.3, 0.3), H * 0.62, 0.27) if variant == 2 else None
    for k in range(5):
        x, y = -hx + (k + 0.5) * L / 5 + rng.uniform(-0.08, 0.08), rng.uniform(-0.12, 0.12)
        NL.tube(mb, [(x, y, -0.03), (x + rng.uniform(-0.06, 0.06), y + rng.uniform(-0.05, 0.05), H * 0.35), (x + rng.uniform(-0.1, 0.1), y, H * 0.7)],
                [0.018, 0.013, 0.008], 3, BARK)

    def put(x, y, z, v, s, up):
        t = None
        if thin and math.hypot(x - thin[0], z - thin[1]) < thin[2] and rng.random() < 0.85:
            return
        if brown and math.hypot(x - brown[0], z - brown[1]) < brown[2] and rng.random() < 0.8:
            t = rng.uniform(0.0, 0.25)
        spray(mb, rng, Vector((x, y, z)), v, s, BROAD, U1, up=up, bend=False, tint=t)
    for k in range(34):                                                                    # the inside: dark, half as dense
        put(rng.uniform(-hx, hx), rng.uniform(-hy * 0.55, hy * 0.55), rng.uniform(zb + 0.1, H - 0.3), (NL.rand_dir(rng) + Z * 0.5).normalized(), 0.34, 0.2)
    nx, nz = 7, 7
    for side in (-1, 1):
        for iz in range(nz):
            for ix in range(nx):
                x = -hx + (ix + rng.uniform(0.05, 0.95)) * L / nx
                z = zb + (iz + rng.uniform(0.05, 0.95)) * (top(x) - zb - 0.10) / nz
                y = side * (hy - 0.15 + 0.035 * math.sin(math.pi * z / H) + 0.02 * math.sin(5 * x + 3 * z + ph) + rng.uniform(-0.03, 0.02))
                v = Vector((rng.uniform(-0.7, 0.7), side * rng.uniform(0.35, 0.9), rng.uniform(0.2, 1.0))).normalized()
                put(x, y, z, v, rng.uniform(0.24, 0.31), 0.0)
    for ix in range(9):
        for iy in range(4):
            x = -hx + (ix + rng.uniform(0.05, 0.95)) * L / 9
            y = -hy + 0.06 + (iy + rng.uniform(0.05, 0.95)) * (D - 0.12) / 4
            put(x, y, top(x) - rng.uniform(0.16, 0.22), Vector((rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), 1)).normalized(), rng.uniform(0.24, 0.30), 0.0)
    for k in range(15):                                                                    # shoots of July and August
        x, y = rng.uniform(-hx, hx), rng.uniform(-hy + 0.06, hy - 0.06)
        h = rng.uniform(0.14, 0.26)
        NL.card(mb, (x, y, top(x) - 0.06), NL.rand_dir(rng, -0.2, 0.2), h * 0.6, h, TWIG, WOOD, anchor=0.0, up_hint=(rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), 1),
                ln=(0, 0, 1), col=[(1, 0.8, 1), (1, 0.8, 1), (1, 0.0, 0.9), (1, 0.0, 0.9)])
    soften(mb, f0, voxel=0.11, reach=0.8, ground=0.0)
    for k in range(9):                                                                     # cut leaves on the ground (after soften: they lie open)
        x, y = rng.uniform(-hx, hx), rng.choice((-1, 1)) * rng.uniform(hy - 0.08, hy + 0.10)
        s = rng.uniform(0.14, 0.24)
        NL.card(mb, (x, y, 0.008 + 0.002 * k / 9), (rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03), 1), s, s, BROAD, U1, roll=rng.uniform(-3, 3), ln=(0, 0, 1),
                up_hint=(1, 0, 0), col=(0.7, 1.0, rng.uniform(0.0, 0.35)))


def palm(mb, rng, base, H, n=21):
    """Windmill palm (シュロ, sown by birds in every old wood of the Kanto plain): shaggy pole, a head of stiff fans, dead fans hanging below it."""
    f0 = len(mb.faces)
    b = Vector(base)
    lean = Vector((rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12), 0)) * H
    top = b + lean + Z * H
    pts = [b - Z * 0.1, b.lerp(top, 0.35) - lean * 0.08, b.lerp(top, 0.7) - lean * 0.05, top]
    NL.tube(mb, pts, [0.075, 0.06, 0.07, 0.06], 6, BARK)
    for k in range(n):
        dead = k >= n - 5
        a = 2.4 * k + rng.uniform(-0.2, 0.2)
        el = rng.uniform(-1.25, -0.8) if dead else 1.25 - 1.45 * k / (n - 5) + rng.uniform(-0.12, 0.12)
        d = Vector((math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)))
        s = rng.uniform(0.95, 1.2) * (0.85 if dead else 1.0)
        side = Vector((-math.sin(a), math.cos(a), 0))
        n0 = side.cross(d).normalized()
        c0, c1 = ((0.8, 0.6, 0.0 if dead else 1.0), (0.9, 0.2, 0.05 if dead else 1.0))
        p0 = top - Z * (0.10 if not dead else 0.22)
        m = p0 + d * s * 0.5
        e = m + (d - Z * (0.10 if dead else 0.45)).normalized() * s * 0.5
        NL.bent_card(mb, [p0, m, e], [side] * 3, s * 0.98, NL.WILD[NL.W_PALM], WILD, tuple(n0 if n0.z > 0 else -n0), cols=[c0, (0.9, 0.4, c0[2]), c1])
    soften(mb, f0, voxel=0.2, reach=1.0, keep=0.5)


def ground_plant(mb, rng, p, h, cell, n=3, w=None, spread=0.12, lean=0.18, tint=None):
    """Sasa, fern, aoki, yatsude, susuki, tall weeds: n upright cards of the wild atlas about one foot, turned evenly, leaning outwards a little."""
    p = Vector(p)
    rect = cell if isinstance(cell, tuple) else NL.WILD[cell]
    w = w or h
    a0 = rng.uniform(0, math.pi)
    for k in range(n):
        a = a0 + math.pi * k / n + rng.uniform(-0.2, 0.2)
        nn = Vector((math.cos(a), math.sin(a), 0))
        o = nn * rng.uniform(-spread, spread) * w
        up = (Z + nn * rng.uniform(-lean, lean) + Vector((-nn.y, nn.x, 0)) * rng.uniform(-lean, lean) * 0.6).normalized()
        s = rng.uniform(0.85, 1.15)
        y = tint if tint is not None else (1.0 if rng.random() > 0.08 else rng.uniform(0.3, 0.8))
        r = (rect[2], rect[1], rect[0], rect[3]) if rng.random() < 0.5 else rect
        NL.card(mb, p + o - Z * 0.03, nn, w * s, h * s, r, WILD, anchor=0.0, up_hint=tuple(up), ln=tuple((up + nn * 0.35).normalized()),
                col=[(0.22, 1.0, y)] * 2 + [(1.0, 0.1, y)] * 2)


def juniper(mb, rng, H, R, variant):
    """The clipped Kaizuka junipers of the plaza row: NL.tree_juniper with a character of its own (GR-15). 1: open foot, the stem shows for 35 cm;
    3: leans 5 degrees towards the light."""
    f0, v0 = len(mb.faces), len(mb.co)
    foot = 0.34 if variant == 1 else 0.10
    NL.tree_juniper(mb, rng, (0, 0, 0), H - foot, R)
    lean = 0.09 if variant == 3 else rng.uniform(-0.025, 0.025)
    for i in range(v0, len(mb.co)):
        x, y, z = mb.co[i]
        t = max(0.0, z) / (H - foot)
        k = 0.62 + 0.38 * min(1.0, t / 0.14)                      # drawn in at the foot
        if variant == 2:
            k *= 1.0 + 0.10 * math.sin(3.0 * t + 1.0)
        mb.co[i] = (x * k + lean * z, y * k, z + foot)
    NL.tube(mb, [(0.02, 0, -0.08), (-0.01, 0.01, foot * 0.7), (lean * foot, 0, foot + 0.25)], [0.075, 0.06, 0.05], 6, BARK)
    soften(mb, f0, voxel=0.12, reach=0.8, keep=0.4)


def planter_plants(mb, rng):
    """What grows in the granite troughs of the plaza (GR-6; streets_kit.planter, soil at z = 0.38): two dwarf azaleas, unequal, over the rim on the
    front, a gap with soil and dry leaves, three weeds at the rim. About 270 cards."""
    f0 = len(mb.faces)
    z = 0.375
    bush(mb, rng, (-0.29, -0.01, z), 0.30, 0.25, 0.40, 125, 0.17, DOG, STREET, shoots=9, lobes=4, dry=0.06, twigs=3)
    bush(mb, rng, (0.36, 0.01, z), 0.225, 0.22, 0.31, 90, 0.16, DOG, STREET, shoots=6, lobes=3, dry=0.14, twigs=3)
    for x, s in ((-0.44, 0.24), (-0.26, 0.27), (-0.12, 0.20), (0.34, 0.20), (0.46, 0.17)):                 # branches lying over the front rim
        d = Vector((rng.uniform(-0.3, 0.3), -1.0, -0.25)).normalized()
        spray(mb, rng, Vector((x, -0.15, 0.475)), d, s, DOG, STREET, up=0.9, droop=0.45, bend=True)
    soften(mb, f0, voxel=0.06, reach=0.45, ground=0.36)
    for x, y, h in ((0.07, -0.13, 0.20), (0.14, 0.12, 0.27), (-0.53, 0.13, 0.17)):
        NL.tuft(mb, rng, (x, y, z), h, h * 0.9, NL.QUAD[NL.PLANT_GRASS], n=2)
    for k in range(9):                                                                                     # dry leaves in the gap
        x, y, s = rng.uniform(-0.02, 0.17), rng.uniform(-0.13, 0.13), rng.uniform(0.07, 0.13)
        NL.card(mb, (x, y, 0.386 + 0.002 * k), NL.rand_dir(rng, 0.9, 1.0), s, s, TWIG, STREET, roll=rng.uniform(-3, 3), ln=(0, 0, 1), up_hint=(1, 0, 0), col=(0.8, 1.0, 0.0))
