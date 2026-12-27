"""tree_grow.py - the shared grower of the trees (family T; the mound builder uses it too). Skeleton, wood with real forks, sprays, levels.

    import tree_grow as G
    t = G.Tree("zelkova", rng)                       # bark column of the species; every length in metres, Blender frame, root at 0, 0, 0
    tr = t.limb(0, (0, 0, 1), 2.2, order=0)          # trunk: node ids; limb(start node, direction, length, ...) bends, wanders, kinks
    a = t.limb(tr[-1], d, 2.5, order=1, trop=(0, 0, 0.1), kink=0.2)
    pts = crown.shell(rng, 0.3)                      # places of the sprays: Crown = union of rounded masses
    t.fill(pts, step=0.14, kill=0.16)                # thin wood grows from what is there to every point (space colonisation)
    t.radii(tip=0.0025, root=0.07)                   # pipe rule: a limb gets thinner at its branches, not between them
    t.sprays_on(pts, ["zel_a", "zel_b"], crown)      # one leaf spray at every point, on the nearest twig (or t.spray(cell, p, d, up, size, branch) one by one)
    t.emit(mb, lod, mats, cells, at=(x, y, z), yaw=0, scale=1)      # wood and leaves of one level into a nature_lib.MB; mats = G.Mats(...)
    PC.openness(mb, bend=0.7, reach=2)               # once, when the piece is complete

Wood: every limb is a tube whose rings are pushed onto ONE smooth surface (union of the cones of all thick limbs, blended by the thinner one's radius). So a fork has a collar, a crotch line where
two barks meet, and one shading over both; flare and root ribs (t.root), burls (t.knob), stubs with a callus ring (t.cut), hollows (t.hollow) are parts of the same surface.
The thick wood of the levels 0 to 2 lies on the same surface with fewer rings and sides, so it does not jump.

Bark: picture Plant_TreeBark (tex_trees.py), one column a species, column wraps round the limb a whole number of times, the picture repeats upwards. BARK below is the layout.
Sprays: cells of Plant_TreeLeaf. Root of the twig at (0, 0) of the cell, growing to +y, upper side of the leaves to the front. Sprays marked near are built leaf by leaf in level 0 (LAY).
"""
import math
import os

import numpy as np
from scipy.spatial import cKDTree

import pl_common as PC

# columns of Plant_TreeBark: x0, width in pixels of the 2048 picture. 8 pixels on each side repeat the other side (mips). 1560 pixels per metre: the picture is 1.313 m high.
PPM, GUT, SIZE = 1560.0, 8, 2048
_c = [("zelkova", 352), ("cherry", 288), ("willow", 288), ("ginkgo", 288), ("camphor", 256), ("dogwood", 160), ("crape", 256), ("smooth", 96), ("misc", 64)]
BARK, _x = {}, 0
for _n, _w in _c:
    BARK[_n] = (_x, _w)
    _x += _w
assert _x == SIZE
# parts of the column "misc" (y from the bottom in pixels, height): end grain of a cut, black hollow, dead grey wood, rope
MISC = {"cut": (0, 64), "hollow": (72, 48), "dead": (128, 1024), "rope": (1160, 256), "post": (1424, 616)}


Z3 = np.array((0.0, 0.0, 1.0))


def unit(v):
    v = np.asarray(v, float)
    return v / max(float(np.linalg.norm(v)), 1e-9)


def polar(az, el):
    """Unit vector: azimuth and elevation in radians."""
    return np.array((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))


def rand_unit(rng):
    z, a = rng.uniform(-1, 1), rng.uniform(0, 2 * math.pi)
    r = math.sqrt(1 - z * z)
    return np.array((r * math.cos(a), r * math.sin(a), z))


def _smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


class Put:
    """A nature_lib.MB seen from the tree's own frame: turns, scales and moves everything that is written into it."""

    def __init__(self, mb, at=None, yaw=0.0, scale=1.0):
        self.mb, self.s, self.o = mb, scale, np.zeros(3) if at is None else np.asarray(at, float)
        self.cy, self.sy = math.cos(yaw), math.sin(yaw)

    def v(self, p):
        s, o = self.s, self.o
        return self.mb.v((o[0] + s * (p[0] * self.cy - p[1] * self.sy), o[1] + s * (p[0] * self.sy + p[1] * self.cy), o[2] + s * p[2]))

    def face(self, idx, uv, mat, ln=None, col=(1, 1, 1, 1)):
        if ln is not None:
            ln = [(n[0] * self.cy - n[1] * self.sy, n[0] * self.sy + n[1] * self.cy, n[2]) for n in ln]
        self.mb.face(idx, uv, mat, ln, col)


SHORT = ("willow_f",)                                                              # strand cells of 0.66 m


def strand_line(p, d, ln, arc, lean, swing, ph, amp, step=0.06):
    """Points, directions and arc lengths of a hanging shoot: out of the bough in direction d, over within `arc` metres, then down, drifting aside and swinging a little more the lower it hangs."""
    n = max(4, int(math.ceil(ln / step)))
    h = ln / n
    q, P, D = np.asarray(p, float), [np.asarray(p, float)], [unit(d)]
    side = unit(np.array((-d[1], d[0], 0.0)) + 1e-6)
    for i in range(n):
        t = (i + 0.5) * h
        a = min(1.0, t / arc)
        v = d * (1 - a) ** 1.3 + np.array((0, 0, -1.0)) * (1.25 * a ** 1.2) + lean * a
        w = swing * amp * math.cos(ph + t * 2.1) * min(1.0, t / 1.2)
        v = unit(v + side * w + np.array((d[0], d[1], 0.0)) * 0.4 * swing * math.sin(ph * 1.7 + t * 1.6) * a)
        q = q + v * h
        P.append(q)
        D.append(v)
    return np.array(P), np.array(D), np.arange(n + 1) * h


def line_at(line, u):
    P, D, S = line
    i = min(len(S) - 2, max(0, int(u / S[1])))
    f = (u - S[i]) / S[1]
    if f > 1.0:                                                                    # past the end: straight on
        return P[-1] + D[-1] * (u - S[-1]), D[-1]
    return P[i] + (P[i + 1] - P[i]) * f, unit(D[i] * (1 - f) + D[i + 1] * f)


class Mats:
    """Materials of a tree: bark, young = smooth young wood (None: bark), leaf; boxes = single leaves for the near sprays: tex_trees_leaf.leaf_boxes(species, cells); lay = a key of LAY."""

    def __init__(self, bark, leaf, young=None, boxes=None, lay="two"):
        self.bark, self.leaf, self.young, self.boxes, self.lay = bark, leaf, young, boxes, lay


# how the leaves of a species sit on a shoot: lay, distance of the nodes, length of the spray, number of side shoots, their share and angle, angle of the leaf to the shoot, hang (turned down), fold, size
LAY = {
    "zel": dict(lay="two", gap=0.030, L=0.34, side=4, share=0.55, ang=0.85, leaf=0.95, hang=0.20, fold=0.30, size=1.0),
    "cher": dict(lay="tuft", gap=0.080, L=0.30, side=2, share=0.55, ang=0.8, leaf=1.1, hang=0.65, fold=0.30, size=0.95, n=5),
    "dog": dict(lay="opp", gap=0.060, L=0.26, side=4, share=0.55, ang=1.0, leaf=0.85, hang=0.75, fold=0.55, size=0.9),
    "crape": dict(lay="two", gap=0.024, L=0.32, side=3, share=0.6, ang=0.6, leaf=1.0, hang=0.10, fold=0.25, size=1.0),
    "cam": dict(lay="spiral", gap=0.018, L=0.28, side=4, share=0.55, ang=0.8, leaf=0.9, hang=0.25, fold=0.28, size=0.95),
    "shii": dict(lay="two", gap=0.026, L=0.32, side=4, share=0.55, ang=0.8, leaf=0.8, hang=0.25, fold=0.25, size=0.95),
    "oak": dict(lay="tuft", gap=0.070, L=0.26, side=4, share=0.5, ang=0.9, leaf=0.85, hang=0.10, fold=0.25, size=0.95, n=7),
    "osm": dict(lay="opp", gap=0.030, L=0.26, side=4, share=0.55, ang=0.7, leaf=0.75, hang=0.0, fold=0.45, size=0.95),
    "gink": dict(lay="tuft", gap=0.034, L=0.32, side=0, share=0.5, ang=0.8, leaf=1.2, hang=0.55, fold=0.20, size=1.0, n=5),
    "ginkS": dict(lay="spiral", gap=0.030, L=0.36, side=0, share=0.5, ang=0.8, leaf=1.1, hang=0.35, fold=0.20, size=1.25),
    "kaki": dict(lay="two", gap=0.036, L=0.28, side=3, share=0.6, ang=0.8, leaf=0.9, hang=0.55, fold=0.35, size=1.0),
    "willow": dict(lay="two", gap=0.030, L=1.0, side=0, share=0.5, ang=0.8, leaf=0.5, hang=0.6, fold=0.2, size=1.0),
    "maple": dict(lay="opp", gap=0.050, L=0.24, side=5, share=0.6, ang=0.6, leaf=0.9, hang=0.12, fold=0.10, size=1.0, flat=True),
}


class Tree:
    def __init__(self, bark, rng, root=(0, 0, -0.12), young="smooth", young_r=0.016):
        self.rng, self.bark, self.young, self.young_r = rng, bark, young, young_r
        self.p, self.par, self.order, self.branch = [np.array(root, float)], [-1], [0], [0]
        self.rmin = {}                      # node -> smallest radius (stubs, old limbs that lost their crown)
        self.cuts, self.dead = {}, set()    # node at the end of a cut limb -> face normal; nodes of dead wood
        self.glue, self.holes = [], []      # (a, b, ra, rb, k) cones that belong to the trunk's surface; (centre, radius, k) taken away
        self.sp = []                        # sprays
        self.tress = []                     # hanging strands: hang()
        self.r = None
        self._chains = None
        self.flutes = (0.0, 5, 0.0)         # amplitude as a share of the radius, number, twist per metre
        self.thin = 1.0                     # distance of the rings of twigs under 12 mm: less = smooth arches
        self.bump = 0.05                    # uneven wood, share of the radius
        self.films = []                     # moss and lichen that lie on the wood: film()
        self.rooty = set()                  # first nodes of the roots: ribs()

    # ------------------------------------------------------------ skeleton
    def add(self, p, par, order=None, branch=None):
        self.p.append(np.array(p, float))
        self.par.append(par)
        self.order.append(self.order[par] if order is None else order)
        self.branch.append(self.branch[par] if branch is None else branch)
        return len(self.p) - 1

    def dir(self, i):
        j = self.par[i]
        return unit(self.p[i] - self.p[j]) if j >= 0 else np.array((0, 0, 1.0))

    def limb(self, start, d, L, order=1, step=None, trop=(0, 0, 0), wob=0.10, kink=0.0, kink_every=0.4, branch=None, stop=None, bend=None):
        """A limb of L metres from node `start`. d = direction at its foot, trop = pull per metre (vector or function (position, direction, share of the length) -> vector): light, weight.
        wob = slow wander (radians a metre), kink = angle of the bends at old nodes and cuts, every kink_every metres. stop(p) True = it ends there. Returns the node ids."""
        rng = self.rng
        step = step or max(0.06, min(0.22, L / 9))
        n = max(2, int(round(L / step)))
        step = L / n
        d, p, out, w = unit(d), self.p[start], [], np.zeros(3)
        nxt = kink_every * rng.uniform(0.5, 1.2)
        s = 0.0
        for k in range(n):
            t = (k + 0.5) / n
            w = w * 0.6 + rand_unit(rng) * 0.4
            pull = np.asarray(trop(p, d, t) if callable(trop) else trop, float)
            d = unit(d + pull * step + w * (wob * step * 2.2))
            s += step
            if kink and s > nxt:
                q = rand_unit(rng)
                d = unit(d + unit(q - d * q.dot(d)) * math.tan(kink * rng.uniform(0.6, 1.3)))
                nxt = s + kink_every * rng.uniform(0.6, 1.4)
            q = p + d * step
            if stop and stop(q):
                break
            p = q
            start = self.add(p, start, order, branch)
            out.append(start)
        return out

    def path(self, start, pts, order=1, branch=None):
        out = []
        for q in pts:
            start = self.add(q, start, order, branch)
            out.append(start)
        return out

    def reach(self, start, target, d0, d1=None, order=1, branch=None, step=0.16, pull=1.0, wob=0.06, kink=0.0, kink_every=0.5):
        """A limb from node `start` to the point `target`: leaves in direction d0, arrives in direction d1 (None: straight on), wanders (wob = share of its length), kinks. Returns the node ids."""
        rng = self.rng
        a, b = self.p[start], np.asarray(target, float)
        L = float(np.linalg.norm(b - a))
        t0 = unit(d0) * L * pull
        t1 = (unit(d1) if d1 is not None else unit(b - a)) * L * pull
        n = max(3, int(round(L * 1.08 / step)))
        ph = [rng.uniform(0, 6.28) for _ in range(4)]
        x = unit(np.cross(b - a, (0.2, 0.31, 0.93)))
        y = unit(np.cross(b - a, x))
        off, nxt = np.zeros(3), kink_every * rng.uniform(0.4, 1.0)
        last, out, sl = a, [], np.zeros(3)
        for i in range(1, n + 1):
            t = i / n
            q = (2 * t ** 3 - 3 * t * t + 1) * a + (t ** 3 - 2 * t * t + t) * t0 + (3 * t * t - 2 * t ** 3) * b + (t ** 3 - t * t) * t1
            w = wob * L * math.sin(math.pi * min(1, t * 1.15)) ** 0.7
            q = q + (x * (math.sin(2.1 * t * math.pi + ph[0]) * 0.6 + math.sin(5.2 * t * math.pi + ph[1]) * 0.3) + y * (math.sin(2.6 * t * math.pi + ph[2]) * 0.6 + math.sin(6.1 * t * math.pi + ph[3]) * 0.3)) * w * 0.6
            if kink and t * L > nxt and t < 0.85:                                  # an elbow: the line leaves its course and comes back
                r = rand_unit(rng)
                sl = unit(r - unit(b - a) * r.dot(unit(b - a))) * math.tan(kink * rng.uniform(0.6, 1.3))
                nxt += kink_every * rng.uniform(0.6, 1.4)
            off = off * 0.86 + sl * (L / n)
            sl = sl * 0.55
            q = q + off * min(1.0, (1 - t) * 4)
            start = self.add(q, start, order, branch)
            out.append(start)
        return out

    def fill(self, pts, step=0.14, kill=0.17, infl=1.2, order=3, keep=0.55, trop=(0, 0, 0.0), roots=None, rounds=60, smooth=2, avoid=None):
        """Space colonisation: every point pulls the nearest node; pulled nodes grow by one step. New nodes get `order`. roots = nodes that may sprout (default: all of order 1 and more)."""
        A = np.array(pts, float)
        if not len(A):
            return []
        roots = [i for i in range(len(self.p)) if self.order[i] >= 1] if roots is None else list(roots)
        ids = np.array(roots)
        tree = cKDTree(np.array([self.p[i] for i in ids]))
        nd, k = tree.query(A)
        ni = ids[k]
        alive = nd > kill
        first = len(self.p)
        trop = np.array(trop, float)
        D = {}
        for _ in range(rounds):
            act = np.nonzero(alive & (nd < infl))[0]
            if not len(act):
                break
            new = []
            for i in np.unique(ni[act]):
                v = A[act[ni[act] == i]] - self.p[i]
                v = unit((v / np.linalg.norm(v, axis=1)[:, None]).sum(0))
                old = D.get(i)
                if old is None:
                    old = self.dir(i)
                    if i < first:                            # a new twig leaves thick wood at an angle, not along it
                        v = unit(v - old * 0.25)
                        old = v
                q = self.p[i] + unit(v + old * keep + trop) * step
                if avoid is not None and avoid(q):
                    continue
                if i in D and any(self.par[j] == i and np.linalg.norm(self.p[j] - q) < 0.45 * step for j in range(max(first, i), len(self.p))):
                    continue
                if i not in D and any(self.par[j] == i and np.linalg.norm(self.p[j] - q) < 0.45 * step for j in range(first, len(self.p))):
                    continue
                j = self.add(q, i, max(order, self.order[i] if i >= first else order))
                D[j] = unit(q - self.p[i])
                D.setdefault(i, old)
                new.append(j)
            if not new:
                break
            t2 = cKDTree(np.array([self.p[i] for i in new]))
            d2, k2 = t2.query(A)
            m = d2 < nd
            nd[m], ni[m] = d2[m], np.array(new)[k2[m]]
            alive &= nd > kill
        kids = {}
        for i in range(first, len(self.p)):
            kids.setdefault(self.par[i], []).append(i)
        for _ in range(smooth):
            q = {}
            for i in range(first, len(self.p)):
                ch = kids.get(i)
                if ch:
                    q[i] = self.p[i] * 0.5 + self.p[self.par[i]] * 0.25 + sum(self.p[c] for c in ch) / len(ch) * 0.25
            for i, v in q.items():
                self.p[i] = v
        return list(range(first, len(self.p)))

    # ------------------------------------------------------------ thickness
    def radii(self, tip=0.0025, root=0.07, weight=None):
        """Pipe rule from the tips down: cross sections add up; the exponent is chosen so that the trunk gets `root`. rmin holds stubs and old limbs at their size."""
        n = len(self.p)
        a = np.zeros(n)
        self.kids = [[] for _ in range(n)]
        for i in range(1, n):
            self.kids[self.par[i]].append(i)
        for i in range(n - 1, -1, -1):
            if not self.kids[i]:
                a[i] = 1.0 if weight is None else weight(i)
            if self.par[i] >= 0:
                a[self.par[i]] += a[i]
        k = math.log(root / tip) / max(math.log(a[0]), 1e-6)
        self.r = tip * a ** k
        for i in range(n):                                                      # a little taper along the limb, 1 % of the thickness per thickness of length
            pass
        for i, v in self.rmin.items():
            j = i
            while j >= 0 and self.r[j] < v:
                self.r[j] = v
                j = self.par[j]
        self._chains = None
        return self.r

    def chains(self):
        """[(node ids)]: each node belongs to the line of its thickest child; a side line starts at its parent's node."""
        if self._chains is None:
            heavy = {}
            for i in range(len(self.p)):
                ch = self.kids[i]
                if ch:
                    d0 = self.dir(i)
                    heavy[i] = max(ch, key=lambda c: self.r[c] * (1 + 0.25 * float(self.dir(c) @ d0)) * (0.2 if c in self.dead and i not in self.dead else 1))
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
            self._chains = out
        return self._chains

    # ------------------------------------------------------------ parts of the surface
    def root(self, az, L, r0, r1=None, drop=0.10, z0=0.10, sag=0.0, k=None):
        """A root rib at the foot: a cone from the trunk outwards into the ground."""
        d = np.array((math.cos(az), math.sin(az), 0.0))
        a = d * (r0 * 0.2) + np.array((0, 0, z0))
        b = d * L + np.array((0, 0, -drop))
        self.glue.append((a, b, r0, r1 if r1 is not None else r0 * 0.45, k or r0 * 1.2))

    def ribs(self, r, roots, z0=None):
        """Real roots at the foot, after radii(): each leaves the trunk as a rib, runs out along the ground, thins and dives into it. roots = [(azimuth, length from the axis, radius at the trunk, height at the trunk)]:
        different lengths and heights, so the trunk stands on fingers, not on a bell. They are limbs of the skeleton: the blended surface makes the hollows between them."""
        rng, trunk = self.rng, self.chains()[0]
        rad, kids = list(self.r), self.kids
        for az, L, q, z in roots:
            i = min(trunk, key=lambda j: abs(self.p[j][2] - z))
            a, out, nodes = self.p[i], [], []
            w, ph = rng.uniform(0.06, 0.16) * rng.choice((-1, 1)), rng.uniform(0, 6.28)
            for t in (0.10, 0.24, 0.40, 0.58, 0.78, 1.0):
                b = az + w * math.sin(2.6 * t + ph) * (1 if t > 0.2 else 0)
                d = r * 0.75 + (L - r * 0.75) * t
                h = max(0.0, 1 - t / 0.62) ** 1.8 * (a[2] * 0.62) + q * 0.30 * (1 - t) - (0.0 if t < 0.5 else 1.35 * q * ((t - 0.5) / 0.5) ** 1.3)
                nodes.append(np.array((math.cos(b) * d, math.sin(b) * d, h)))
                out.append(q * (1.0 - 0.68 * t ** 0.8))
            prev = i
            for k, (n_, r_) in enumerate(zip(nodes, out)):
                j = self.add(n_, prev, 1, self.branch[i])
                rad.append(r_)
                kids.append([])
                kids[prev].append(j)
                if not k:
                    self.rooty.add(j)
                prev = j
        self.r = np.array(rad)
        self._chains = None

    def knob(self, c, r, k=None):
        c = np.asarray(c, float)
        self.glue.append((c, c + 1e-4, r, r, k or r * 0.6))

    def hollow(self, c, r, k=None):
        self.holes.append((np.asarray(c, float), r, k or r * 0.5))

    def film(self, cell, z, az, w=0.30, h=0.40, line=None):
        """A patch of moss or lichen (cells of the leaf picture) on the bark: height z, side az, size in metres; line = nodes of another limb than the trunk. Levels 0 and 1."""
        self.films.append((cell, z, az, w, h, line))

    def _films(self, mb, out, f0, lod, mats, cells):
        """Lays the patches on the wood faces f0.. of the mesh: rays from outside against them."""
        from mathutils import Vector
        from mathutils.bvhtree import BVHTree
        used = sorted({v for f in mb.faces[f0:] for v in f})
        if not used:
            return
        lo = used[0]
        tree = BVHTree.FromPolygons(mb.co[lo:], [[v - lo for v in f] for f in mb.faces[f0:]], all_triangles=False)
        nu, nv = ((6, 5), (3, 2))[lod]
        s = out.s

        def world(p):
            return Vector((out.o[0] + s * (p[0] * out.cy - p[1] * out.sy), out.o[1] + s * (p[0] * out.sy + p[1] * out.cy), out.o[2] + s * p[2]))
        for n, (cell, z, az, w, h, line) in enumerate(self.films):
            line = line or self.chains()[0]
            P = np.array([self.p[i] for i in line])
            rad = np.array([self.r[i] for i in line])
            x0, y0, x1, y1 = cells[cell].window
            mir = -1 if n % 2 else 1
            G_ = []
            for j in range(nv + 1):
                v = j / nv
                zz = z + (v - 0.5) * h
                k = int(np.argmin(abs(P[:, 2] - zz)))
                row = []
                for i in range(nu + 1):
                    u = i / nu
                    c = np.array([np.interp(zz, P[:, 2], P[:, a]) for a in range(2)] + [zz]) if np.all(np.diff(P[:, 2]) > 0) else P[k]
                    r = float(rad[k])
                    a = az + (u - 0.5) * min(2.4, w / max(r * 1.15, 0.03))
                    d = np.array((math.cos(a), math.sin(a), 0.0))
                    A_, B_ = world(c + d * (r * 3 + 0.15)), world(c)
                    hit = tree.ray_cast(A_, (B_ - A_).normalized(), (B_ - A_).length)
                    if hit[0] is None:
                        row = None
                        break
                    nn = hit[1] if hit[1].dot(A_ - B_) > 0 else -hit[1]
                    q = hit[0] + nn * (0.0045 * s) + (A_ - B_).normalized() * (0.002 * s)
                    row.append((q, nn, cells[cell].uv(x0 + (x1 - x0) * (0.02 + 0.96 * (u if mir > 0 else 1 - u)), y0 + (y1 - y0) * (0.02 + 0.96 * v))))
                if row is None:
                    break
                G_.append(row)
            if len(G_) < nv + 1:
                continue
            ph = PC.phase(n, 3)
            ids = [[mb.v(tuple(q[0])) for q in r] for r in G_]
            for j in range(nv):
                for i in range(nu):
                    k4 = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]
                    mb.face([ids[a][b] for a, b in k4], [G_[a][b][2] for a, b in k4], mats.leaf, [tuple(G_[a][b][1]) for a, b in k4], [(1.0, 1.0, 1.0, ph)] * 4)

    # ------------------------------------------------------------ leaves
    def spray(self, cell, p, d, up, size=1.0, branch=0, near=False, dry=1.0, **k):
        """One leaf spray: cell name, place and direction of its twig, up = where the upper side looks. near: real leaves in level 0."""
        d = unit(d)
        up = np.asarray(up, float)
        up = up - d * up.dot(d)
        if np.linalg.norm(up) < 1e-3:
            up = np.cross(d, (1.0, 0.3, 0.2))
        self.sp.append(dict(cell=cell, p=np.asarray(p, float), d=d, up=unit(up), size=size, branch=int(branch), near=near, dry=dry, n=len(self.sp), **k))

    def sprays_on(self, pts, cells, crown=None, size=(0.9, 1.15), out=0.45, light=0.35, faces=((0.45, -8, 18), (0.55, 45, 80)), hang=0.0, near=None, roots=None, rnd=0.25, reach=0.9, dry=0.06, pick=None, skin=False, **k):
        """One spray for every point of pts: its foot sits on the nearest thin twig, it grows past the point. out = share of the crown's outward direction in its own, light = share of the way up, hang = down.
        faces: how the upper sides look, [(share, from, to)], degrees from the vertical towards the outside of the crown. A flat picture that points at the eye is a line: leave out the angles under which the
        crown is seen from below (about 20 to 45 degrees). skin = the angles count from the crown's own surface (clipped trees); "rough": leaning every way. near(p) True = built leaf by leaf. pick(p, outward) -> cell name (default: cells in turn). Returns the entries."""
        rng = self.rng
        ids = [i for i in range(1, len(self.p)) if self.order[i] >= 2 and i not in self.dead] if roots is None else list(roots)
        tree = cKDTree(np.array([self.p[i] for i in ids]))
        ctr = np.mean([p for p in pts], axis=0) if crown is None else None
        first = len(self.sp)
        for n, q in enumerate(pts):
            q = np.asarray(q, float)
            dd, j = tree.query(q)
            if dd > min(reach, 0.62 * max(size)):                                   # no twig reaches it: a spray there would float beside the crown
                continue
            i = ids[j]
            if crown is not None:
                e = 0.05
                o = -np.array([float((crown.depth(q + a) - crown.depth(q - a))[0]) for a in np.eye(3) * e])
                o = unit(o) if np.linalg.norm(o) > 1e-6 else unit(q - crown.c.mean(0))
            else:
                o = unit(q - ctr)
            a = q - self.p[i]
            la = float(np.linalg.norm(a))
            d = unit((a / la if la > 0.03 else self.dir(i)) * (1 - out) + self.dir(i) * 0.35 + o * out + np.array((0, 0, light - hang)) + rand_unit(rng) * rnd)
            w = rng.random() * sum(f[0] for f in faces)
            for f in faces:
                w -= f[0]
                if w <= 0:
                    break
            t = math.radians(rng.uniform(f[1], f[2]))
            h = np.array((o[0], o[1], 0.0)) + 0.15 * np.array((rng.uniform(-1, 1), rng.uniform(-1, 1), 0))
            up = unit(Z3 * math.cos(t) + unit(h) * math.sin(t) + rand_unit(rng) * 0.16) if not skin else unit(o * math.cos(t) + Z3 * abs(math.sin(t)) + rand_unit(rng) * 0.22)
            if skin == "rough":                                                  # they lean every way round the outward direction, a little more often upwards: no storeys, no shingles
                e = rand_unit(rng) + Z3 * 0.45
                up = unit(o * math.cos(t) + unit(e - o * e.dot(o)) * math.sin(t))
            d = d - up * d.dot(up)
            if np.linalg.norm(d) < 0.2:
                d = np.cross(up, rand_unit(rng))
            d = unit(d)
            sz = rng.uniform(*size)
            foot = self.p[i]
            if la > 0.30 * sz:                                                     # far from its twig: it grows towards its place from the twig on, never beside it
                d = unit(a / la * 0.75 + d * 0.25)
                up = unit(up - d * up.dot(d)) if abs(up.dot(d)) < 0.95 else unit(np.cross(d, rand_unit(rng)))
                foot = self.p[i] + a * max(0.0, 1 - 0.30 * sz / la) * 0.35
            c = pick(q, o) if pick else cells[(n * 7 + int(rng.random() * 3)) % len(cells)]
            self.spray(c, foot, d, up, sz, self.branch[i], near=bool(near and near(q)), dry=1.0 - rng.random() * dry - (0.35 if rng.random() < dry else 0), **k)
        return self.sp[first:]

    def hang(self, p, out, length, cells, tails, first=None, size=1.0, branch=0, rolls=1, near=False, dry=1.0, uneven=0.72, arc=0.45, lean=None, swing=0.05):
        """A strand of hanging shoots (willow) from the point p: it leaves in direction `out` (upwards or sideways), arches over within `arc` metres and hangs. The whole strand is ONE line (s["line"]), its cards
        follow each other on it. cells = strand cells (foot at the top, hanging to -y, 1.17 m long), first = those of the arch (bare twig at its foot), tails = shorter ones for the lower end;
        rolls = cards crossed on one another, uneven = shortest of them as a share of the length; lean = horizontal drift per metre of the hanging part, swing = its slow curve in metres.
        The far levels draw every strand as long strips on the same line."""
        rng = self.rng
        a0 = rng.uniform(0, 3.14)
        lean = np.zeros(3) if lean is None else np.asarray(lean, float)
        for z in range(rolls):
            ln = length * (1.0 if z == 0 else rng.uniform(uneven, 0.97))
            line = strand_line(p, unit(unit(out) + rand_unit(rng) * (0.0 if z == 0 else 0.18)), ln, arc * rng.uniform(0.85, 1.15), lean, swing, rng.uniform(0, 6.28), rng.uniform(0.6, 1.4))
            if z == 0:
                self.tress.append((line, ln, int(branch), dry))
            h = np.array((out[0], out[1], 0.0))
            az = (math.atan2(h[1], h[0]) + math.pi / 2 + rng.uniform(-0.9, 0.9)) if np.linalg.norm(h) > 0.1 and z == 0 else a0 + z * math.pi / rolls + rng.uniform(-0.4, 0.4)   # the arch is seen from its side
            u, k = 0.0, 0
            while u < ln - 0.10:
                left = ln - u
                pool = first if (first and u == 0.0 and left > 0.6) else cells if left > 0.95 else tails
                c = pool[int(rng.random() * len(pool))]
                cl = 0.66 if c in SHORT else 1.15
                f = size if left > 1.45 * cl * size else max(0.55, min(1.35, left / cl))
                self.sp.append(dict(cell=c, p=line_at(line, u)[0], d=line_at(line, u)[1], up=np.array((math.cos(az), math.sin(az), 0.0)), size=f, branch=int(branch), near=near and z == 0, dry=dry, n=len(self.sp),
                                    hang=(u / 3.4, (u + cl * f) / 3.4), line=line, u=u))
                u += cl * f * 0.985
                k += 1

    def rope(self, nodes, cells, gap=0.16, size=(0.9, 1.1), rolls=2, spread=0.25, tilt=0.0, start=0.0, near=None, skip=0.0, **k):
        """Sprays strung along the line of `nodes`, their twig on the limb itself: limbs clothed with leaves (ginkgo short shoots, willow, epicormic tufts). rolls = cards round the limb at each place,
        spread = how far they leave its direction, skip = share of the places left bare."""
        rng = self.rng
        P = np.array([self.p[i] for i in nodes])
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        u, first, roll = start + gap * rng.random() * 0.5, len(self.sp), rng.uniform(0, 3.1)
        while u < s[-1]:
            i = min(len(s) - 2, int(np.searchsorted(s, u, side="right")) - 1)
            q = P[i] + (P[i + 1] - P[i]) * ((u - s[i]) / max(s[i + 1] - s[i], 1e-6))
            T = unit(P[i + 1] - P[i])
            a = unit(np.cross(T, (0.13, 0.21, 0.97)) if abs(T[2]) < 0.9 else np.cross(T, (1.0, 0.1, 0.1)))
            b = np.cross(a, T)
            for z in range(rolls):
                if rng.random() < skip:
                    continue
                an = roll + z * math.pi / rolls
                up = a * math.cos(an) + b * math.sin(an)
                if up[2] < -0.05:
                    up = -up
                up = unit(up + Z3 * tilt)
                d = unit(T + rand_unit(rng) * spread)
                self.spray(cells[int(rng.random() * len(cells))], q, d, up, rng.uniform(*size), self.branch[nodes[i]], near=bool(near and near(q)), **k)
            roll += 1.1 + rng.uniform(-0.3, 0.3)
            u += gap * rng.uniform(0.8, 1.2)
        return self.sp[first:]

    def cut(self, node, r=None):
        """The limb that ends at node was sawn off here."""
        self.cuts[node] = True
        if r:
            self.rmin[node] = r

    # ------------------------------------------------------------ all of one level
    def emit(self, mb, lod, mats, cells, at=None, yaw=0.0, scale=1.0, wood=(4200, 1500, 330, 70), total=(15900, 4950, 1080, 245), over=(1.0, 1.0, 0.80, 0.80), droop=0.45, fold=0.14, wind=(0.02, 0.75),
             nv=(2, 1, 1, 1), nv0=3, col=(1, 1, 1, 1), rmin=(0.0035, 0.006, 0.014, 0.03), twig=None, flat_z=3.6):
        """Wood and leaves of one level. wood = most triangles of the wood, total = most triangles of everything: the sprays marked near are built leaf by leaf, the lowest first, as long as that leaves room
        for the others as cards; where there are more sprays than room, one card stands for n of them, over x sqrt(n) as large. Cards above flat_z have no bend; nv0 = bends of a card of level 0."""
        out = Put(mb, at, yaw, scale)
        n0, f0 = mb.tris(), len(mb.faces)
        self.wood(out, lod, mats.bark, rmin=rmin, budget=wood[lod], mat_young=mats.young, col=col)
        n1 = mb.tris()
        if self.films and lod < 2 and cells:
            self._films(mb, out, f0, lod, mats, cells)
        n2 = mb.tris()
        if not self.sp:
            return
        room = total[lod] - (n2 - n0)
        every = self.sp
        self.sp = [s for s in every if lod in s.get("lods", (0, 1, 2, 3))]           # what is there in some levels only (single flowers near, whole heads far away)
        try:
            self._leaves(mb, out, lod, mats, cells, room, n1, n0, nv, nv0, flat_z, droop, fold, wind, twig, over)
        finally:
            self.sp = every

    def _leaves(self, mb, out, lod, mats, cells, room, n1, n0, nv, nv0, flat_z, droop, fold, wind, twig, over):
        cost = [2 if s.get("plain") else (2 * (3, 2, 1, 1)[lod] if s["u"] == 0 else 2 * (2, 1, 1, 1)[lod]) if "hang" in s else 2 * nv[lod] if s["p"][2] < flat_z else 2 for s in self.sp]
        k = 0
        if sum(cost) <= room:
            left = room - sum(cost)
            for s, c in sorted(zip(self.sp, cost), key=lambda q: (not q[0]["near"], q[0]["p"][2])):
                if lod == 0 and s["near"] and mats.boxes and left > 170:
                    m = mb.tris()
                    leaf_spray(out, s, mats.boxes, mats.leaf, s.get("lay") or mats.lay, twig or mats.bark, wind=wind)
                    left -= mb.tris() - m - c
                    k += 1
                else:
                    spray_card(out, cells[s["cell"]], s if not lod or "hang" not in s else dict(s, wide=1.12), mats.leaf, 1, c // 2, droop=droop, fold=fold, wind=wind)
        elif self.tress:
            self._tresses(out, lod, cells, mats, room, nv[lod])
        else:
            full = [s for s in self.sp if not s.get("small")]
            ztop = max(s["p"][2] + max(0.0, s["d"][2]) * cells[s["cell"]].window[3] * s["size"] for s in full) - 0.02
            for s, n, c in cluster(full, room // (2 * (nv[lod] if lod else 1))):
                f = max(1.0, over[lod] * math.sqrt(n))
                h = cells[s["cell"]].window[3]
                b = c - s["d"] * (0.5 * h * s["size"] * f)
                for w in (0.0, h * s["size"] * f):                               # large cards stay inside the outline of the tree
                    e = b + s["d"] * w
                    if e[2] > ztop:
                        b = b - Z3 * (e[2] - ztop)
                q = dict(s, p=b, size=s["size"] * f)
                v0 = len(mb.co)
                spray_card(out, cells[s["cell"]], q, mats.leaf, 1, nv[lod] if lod else 1, droop=droop / max(1.0, f * 0.8), fold=fold, wind=wind)
                more = max(v[2] for v in mb.co[v0:]) - (out.o[2] + out.s * (ztop + 0.06))  # the corners of a tilted card too
                if more > 0:
                    mb.co[v0:] = [(v[0], v[1], v[2] - more) for v in mb.co[v0:]]
        if os.environ.get("TREE_COUNT"):
            print("lod %d: wood %d, leaves %d in %d sprays, %d of them leaf by leaf" % (lod, n1 - n0, mb.tris() - n1, len(self.sp), k))

    def _tresses(self, out, lod, cells, mats, room, nv, far=(0.70, 1.28)):
        """Far level of a weeping crown: every strand as strips of up to 1.9 m on its own line, from its bough down to its end; where there are more strands than room, the evenly spread ones, wider. far = width of
        the strips against the picture, level 2 and 3. The arches, the storeys and the uneven hem stay."""
        T = [q for q in self.tress if q[1] > 0.45]
        long_ = 1.9 if lod < 3 else 9.0
        n_of = lambda q: max(1, int(math.ceil(q[1] / long_ - 0.15)))
        # a strip of level 2 that carries the arch has one bend; level 3: one flat strip a strand
        quads = room // 2
        w = np.array([0.4 + 0.6 * min(1.0, q[1] / 2.0) for q in T])
        E = np.array([line_at(q[0], q[1] * 0.5)[0] for q in T])
        cost = lambda q: n_of(q) + (1 if lod < 3 else 0)
        wide = far[min(1, lod - 2)]
        if sum(cost(q) for q in T) > quads:                                       # an even spread of the middles, long ones first
            C = [int(np.argmax(w))]
            d = np.linalg.norm(E - E[C[0]], axis=1)
            used = cost(T[C[0]])
            while True:
                i = int(np.argmax(d * w))
                if used + cost(T[i]) > quads or d[i] <= 0:
                    break
                C.append(i)
                used += cost(T[i])
                d = np.minimum(d, np.linalg.norm(E - E[i], axis=1))
            wide *= min(4.0, (sum(q[1] for q in T) / sum(T[i][1] for i in C)) ** 0.9)
            T = [T[i] for i in C]
        r = np.random.default_rng(11 + lod)
        names = [c for c in ("willow_a", "willow_b") if c in cells]
        for k, (line, ln, b, dry) in enumerate(T):
            n = n_of((line, ln))
            seg = ln / n
            d = line[1][0]
            h = math.atan2(d[1], d[0]) + math.pi / 2 if math.hypot(d[0], d[1]) > 0.1 else r.uniform(0, 6.28)
            az = h + r.uniform(-0.9, 0.9)
            for j in range(n):
                c = names[(k + j) % len(names)]
                s = dict(cell=c, p=line_at(line, j * seg)[0], d=d, up=np.array((math.cos(az), math.sin(az), 0.0)), size=1.0, wide=wide, branch=b, dry=dry, n=k + j, hang=(j * seg / 3.4, (j + 1) * seg / 3.4), line=line, u=j * seg, flat=True)
                strand_card(out, cells[c], s, mats.leaf, 2 if j == 0 and lod < 3 else 1, span=seg)

    # ------------------------------------------------------------ surface
    def _segments(self, rblend):
        """Cones of all chains thicker than rblend at their foot: arrays sorted by chain."""
        A, B, RA, RB, C, base = [], [], [], [], [], []
        self.thick = []
        for c in self.chains():
            r0 = self.r[c[1]]
            if r0 < rblend:
                continue
            k = len(self.thick)
            self.thick.append(c)
            base.append(r0)
            for i, j in zip(c[:-1], c[1:]):
                A.append(self.p[i]); B.append(self.p[j]); C.append(k)
                RA.append(self.r[j] if i == c[0] and k else self.r[i])
                RB.append(self.r[j])
        self.seg = (np.array(A), np.array(B), np.array(RA), np.array(RB), np.array(C), np.array(base))
        A, B, C = self.seg[0], self.seg[1], self.seg[4]
        self.glue_at = []                                                        # a knob or root belongs to the limb it sits on
        for g in self.glue:
            t = np.clip(((g[0] - A) * (B - A)).sum(1) / np.maximum(((B - A) ** 2).sum(1), 1e-12), 0, 1)
            self.glue_at.append(int(C[np.argmin(np.linalg.norm(g[0] - A - (B - A) * t[:, None], axis=1) - self.seg[2])]) if len(A) else 0)

    def _field(self, P, own):
        """Signed distance to the blended wood, distance to the own line minus the distance to the nearest other line (negative = own ground)."""
        A, B, RA, RB, C, base = self.seg
        starts = np.flatnonzero(np.r_[True, C[1:] != C[:-1]])
        F, S = np.empty(len(P)), np.empty(len(P))
        AB = B - A
        L2 = np.maximum((AB ** 2).sum(1), 1e-12)
        for a in range(0, len(P), 1500):
            q, o = P[a:a + 1500], own[a:a + 1500]
            t = np.clip(((q[:, None] - A[None]) * AB[None]).sum(2) / L2, 0, 1)
            d = np.linalg.norm(q[:, None] - A[None] - AB[None] * t[..., None], axis=2) - (RA + (RB - RA) * t)
            d = np.minimum.reduceat(d, starts, axis=1)
            m = np.arange(len(q))
            f = d[m, o].copy()
            for (ga, gb, gr, gs, gk), gi in zip(self.glue, self.glue_at):
                g = gb - ga
                tt = np.clip(((q - ga) @ g) / max(g @ g, 1e-12), 0, 1)
                e = np.linalg.norm(q - ga - g * tt[:, None], axis=1) - (gr + (gs - gr) * tt)
                h = np.clip(gk - np.abs(d[:, gi] - e), 0, None) / gk
                d[:, gi] = np.minimum(d[:, gi], e) - h * h * gk * 0.25
            f = d[m, o].copy()
            d[m, o] = 1e9
            sep = np.full(len(q), 1e9)
            for _ in range(min(2, d.shape[1] - 1)):
                j = d.argmin(1)
                e = d[m, j]
                k = 0.75 * np.minimum(base[o], base[j]) + 1e-4
                sep = np.minimum(sep, e - f)
                h = np.clip(k - np.abs(f - e), 0, None) / k
                f = np.minimum(f, e) - h * h * k * 0.25
                d[m, j] = 1e9
            for (hc, hr, hk) in self.holes:
                e = hr - np.linalg.norm(q - hc, axis=1)
                h = np.clip(hk - np.abs(f - e), 0, None) / hk
                f = np.maximum(f, e) + h * h * hk * 0.25
            F[a:a + 1500], S[a:a + 1500] = f, sep
        return F, S

    def _noise(self, P, r):
        """Uneven wood: -1..1, features of about 3 r and 1 r."""
        q = P / np.maximum(r, 0.02)[:, None]
        s = np.zeros(len(P))
        for a, (kx, ky, kz, ph) in ((0.6, (0.7, 0.9, 0.45, 1.0)), (0.35, (-1.3, 0.8, 0.9, 2.2)), (0.3, (1.9, -1.6, 1.1, 0.3)), (0.22, (-2.6, 2.9, 1.9, 4.0))):
            s += a * np.sin(q[:, 0] * kx + q[:, 1] * ky + q[:, 2] * kz + ph)
        return s

    def _gap(self, r, lod, ring):
        return min(max(r * 1.25 * ring, 0.045 * ring), 0.42 * max(1, ring * 0.6)) if r > 0.012 else self.thin * (0.22, 0.4, 0.8, 1.6)[lod] * min(1.6, max(1.0, ring / (1.0, 2.2, 5.0, 9.0)[lod]))

    @staticmethod
    def _low(z, r, lod):
        """Rings are fine where a player stands before the wood and coarse above him."""
        return float(np.interp(z, (1.0, 2.3, 3.6, 7.0), (0.62, 0.72, 1.15, 1.6))) if lod < 2 and r > 0.018 else 1.0

    def _cost(self, c, r0, lod, ring, sides):
        """About how many triangles the tube of a chain takes."""
        P = np.array([self.p[i] for i in c])
        ln = np.linalg.norm(np.diff(P, axis=0), axis=1)
        if c[1] in self.rooty:
            return 2 * (8, 5, 4, 3)[lod] * (8, 4, 3, 2)[lod]
        return 2 * next(n for lim, n in sides if r0 >= lim) * (1 + sum(l_ / (self._gap(self.r[i], lod, ring) * self._low(self.p[i][2], self.r[i], lod)) for l_, i in zip(ln, c[1:])))

    def wood(self, mb, lod, mat, rmin=(0.0035, 0.006, 0.014, 0.03), rblend=0.018, ring=(1.0, 2.2, 5.0, 9.0), sides=None, col=(1, 1, 1, 1), mat_young=None, budget=None):
        """Tubes of all limbs thicker than rmin[lod], the thickest first until `budget` triangles are used."""
        self._segments(rblend)
        thick = {id(c): k for k, c in enumerate(self.thick)}
        sides = sides or [((0.30, 22), (0.16, 18), (0.09, 14), (0.055, 11), (0.035, 8), (0.018, 6), (0.009, 4), (0, 3)),
                          ((0.30, 16), (0.16, 12), (0.09, 9), (0.055, 7), (0.035, 5), (0.018, 4), (0, 3)), ((0.30, 9), (0.16, 7), (0.09, 6), (0.05, 4), (0, 3)), ((0.2, 5), (0, 3))][lod]
        todo = []
        for ci, c in enumerate(self.chains()):
            r0 = self.r[c[1]]
            if r0 < rmin[lod] or (self.par[c[1]] >= 0 and lod and c[-1] in self.dead and r0 < rmin[lod] * 1.6):
                continue
            todo.append((c, r0, thick.get(id(c))))
        todo.sort(key=lambda q: -q[1])
        rk = (0.0065, 0.013, 0.024, 0.05)[lod]                                   # limbs of this size must be there: rings and sides give way
        easy = 1.0
        if budget:
            for easy in (1.0, 1.2, 1.45, 1.75, 2.1, 2.6, 3.2) + ((4.5, 6.5, 9.0) if lod == 3 else ()):
                if sum(self._cost(c, r0, lod, ring[lod] * easy, sides) for c, r0, _ in todo if r0 >= rk or c[0] == 0) < budget * 0.92:
                    break
        spent = 0
        rings_P, rings_C, rings_D, own, meta, R_ = [], [], [], [], [], []
        for c, r0, k in todo:
            side = c[0] != 0 or c[1] in getattr(self, "suckers", ())
            pts = np.array([self.p[i] for i in c])
            rad = np.array([self.r[i] for i in c])
            if side:
                rad[0] = rad[1]
            # smooth line through the nodes
            s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
            keepi = [0] + [i for i in range(1, len(s)) if s[i] - s[i - 1] > 1e-6]
            s, pts, rad, cc = s[keepi], pts[keepi], rad[keepi], [c[i] for i in keepi]
            end = len(s)
            for i in range(1, len(s)):
                if rad[i] < rmin[lod] * 0.75 and i > 1:
                    end = i + 1
                    break
            s, pts, rad = s[:end], pts[:end], rad[:end]
            cut = cc[end - 1] in self.cuts and end == len(cc)
            L = s[-1]
            rp = self.r[c[0]] if side else 0.0
            at_s = [min(0.45 * rp, 0.3 * L) if side else 0.0]
            rooty = c[1] in self.rooty
            while at_s[-1] < L - 1e-6:
                u = at_s[-1]
                r = float(np.interp(u, s, rad))
                ds = self._gap(r, lod, ring[lod] * easy)
                ds *= self._low(float(np.interp(u, s, pts[:, 2])), r, lod)
                if side and u < 2.4 * rp and r > 0.02:
                    ds *= 0.6
                if rooty:
                    ds = (L - at_s[0]) / (8, 4, 3, 2)[lod] + 1e-4
                if not side and u < 0.7 and self.glue:
                    ds *= 0.6
                at_s.append(min(L, u + ds))
            if len(at_s) > 2 and at_s[-1] - at_s[-2] < 0.35 * (at_s[-2] - at_s[-3]):
                at_s.pop(-2)
            at_s = np.array(at_s)
            if len(s) > 2:
                T = np.gradient(pts, s, axis=0)
                X = _hermite(s, pts, T, at_s)
            else:
                X = np.stack([np.interp(at_s, s, pts[:, a]) for a in range(3)], 1)
            rr = np.interp(at_s, s, rad)
            if not cut and rr[-1] < 0.02:
                rr[-1] *= 0.35
            ns = next(n for lim, n in sides if r0 >= lim) if not rooty else (8, 5, 4, 3)[lod]
            young = r0 < self.young_r
            name = self.young if young else self.bark
            if c[-1] in self.dead and r0 < 0.04:
                name = "misc"
            x0, w = BARK[name]
            colw = (w - 2 * GUT) / PPM
            rb = float(np.median(rr[:max(2, len(rr) // 2)]))
            wraps = max(1, int(round(2 * math.pi * rb / (colw * 1.25))))
            if rooty:
                wraps = 1
            if wraps > 1:
                ns = max(ns, 3 * wraps) if lod == 0 else max(ns, wraps * 2) if lod == 1 else ns
                if ns % wraps:
                    ns += wraps - ns % wraps
                if lod == 2 and ns // wraps < 1:
                    ns = wraps
            spent += 2 * ns * (len(at_s) - 1) + (7 * ns if cut and lod < 2 else 0)
            if budget and spent > budget and c[0] != 0:
                break
            tang = np.gradient(X, at_s, axis=0) if len(at_s) > 2 else np.repeat((X[-1] - X[0])[None], len(X), 0)
            tang /= np.maximum(np.linalg.norm(tang, axis=1), 1e-9)[:, None]
            ref = np.array((0, -1.0, 0)) if abs(tang[0][1]) < 0.8 else np.array((1.0, 0, 0))
            nn = unit(ref - tang[0] * ref.dot(tang[0]))
            seed = (c[1] * 0.618) % 1.0
            v, vv = seed, [seed]
            for i in range(1, len(at_s)):
                sc = 2 * math.pi * max(0.5 * (rr[i] + rr[i - 1]), 1e-4) / (wraps * colw)
                v += (at_s[i] - at_s[i - 1]) / (max(sc, 0.12) * SIZE / PPM)
                vv.append(v)
            P, D, Cc = [], [], []
            for i in range(len(at_s)):
                nn = unit(nn - tang[i] * nn.dot(tang[i]))
                bb = np.cross(tang[i], nn)
                th = np.arange(ns) * 2 * math.pi / ns + (0 if not side else seed * 6.28) + self.flutes[2] * at_s[i]
                d = nn[None] * np.cos(th)[:, None] + bb[None] * np.sin(th)[:, None]
                P.append(X[i] + d * rr[i]); D.append(d); Cc.append(np.repeat(X[i][None], ns, 0))
            if k is not None:
                n = len(at_s) * ns
                own += [k] * n
                rings_P.append(np.concatenate(P)); rings_D.append(np.concatenate(D)); rings_C.append(np.concatenate(Cc)); R_.append(np.repeat(rr, ns))
                meta.append((len(meta), n))
                ref_id = len(meta) - 1
            else:
                ref_id = None
            self_ = dict(P=P, D=D, X=X, rr=rr, ns=ns, wraps=wraps, x0=x0, w=w, vv=vv, ref=ref_id, tang=tang, cut=cut, c=c, side=side, name=name, r0=r0, s=at_s)
            meta_list = self.__dict__.setdefault("_ml", [])
            meta_list.append(self_)
        ml = self.__dict__.pop("_ml", [])
        if rings_P:
            C0, D0, R0, O0 = np.concatenate(rings_C), np.concatenate(rings_D), np.concatenate(R_), np.array(own)
            t = R0.copy()
            foot = C0[:, 2] < 0.12 + 5 * R0 if self.glue else np.zeros(len(t), bool)
            top = np.where(foot, 6.0, 1.7) * R0
            for g in self.glue:                                                  # knobs are wider than their limb
                top = np.where(np.linalg.norm(C0 - g[0], axis=1) < 2.5 * g[2], np.maximum(top, 2.6 * g[2]), top)
            n_it = 9
            for _ in range(n_it):
                f, sep = self._field(C0 + D0 * t[:, None], O0)
                sink = np.clip(-sep, 0, None) * 0.30
                sink = np.minimum(sink, 0.3 * R0)
                t = np.clip(t - (f + sink) * 0.85, 0.15 * R0, top)
            P1 = C0 + D0 * t[:, None]
            f, sep = self._field(P1, O0)
            e = 0.12 * np.maximum(R0, 0.01)
            G = np.stack([(self._field(P1 + np.eye(3)[a] * e[:, None], O0)[0] - self._field(P1 - np.eye(3)[a] * e[:, None], O0)[0]) for a in range(3)], 1)
            G /= np.maximum(np.linalg.norm(G, axis=1), 1e-9)[:, None]
            G = np.where((G * D0).sum(1)[:, None] > 0.02, G, D0)
            am = self.bump * _smooth(0.012, 0.05, R0) * R0
            if self.flutes[0]:
                ang = np.arctan2(D0[:, 1], D0[:, 0])
                fl = np.abs(np.sin(ang * self.flutes[1] * 0.5 + 0.7 * np.sin(C0[:, 2] * 1.1) + 0.4)) ** 0.7 - 0.6
                P1 = P1 + D0 * (self.flutes[0] * R0 * fl * (O0 == 0))[:, None]
            P1 = P1 + D0 * (am * self._noise(P1, R0 * 1.3))[:, None]
            near = 1 - _smooth(0.6, 1.8, np.abs(sep) / np.maximum(R0, 1e-4))
            off = np.cumsum([0] + [n for _, n in meta])
        for q in ml:
            m, ns = len(q["rr"]), q["ns"]
            if q["ref"] is not None:
                a, b = off[q["ref"]], off[q["ref"] + 1]
                P, D, GG, w = P1[a:b].reshape(m, ns, 3), D0[a:b].reshape(m, ns, 3), G[a:b].reshape(m, ns, 3), near[a:b].reshape(m, ns, 1)
            else:
                P, D = np.array(q["P"]), np.array(q["D"])
                GG, w = D, np.zeros((m, ns, 1))
            if q["side"] and q["ref"] is not None and m > 2:                     # the first ring hides inside the parent, else its edge shows at flat forks
                P[0] = q["X"][0] + (P[0] - q["X"][0]) * 0.25
            du = np.roll(P, -1, 1) - np.roll(P, 1, 1)                           # normals of the finished surface, the blended field at the forks
            dv = np.empty_like(P)
            dv[1:-1], dv[0], dv[-1] = P[2:] - P[:-2], P[1] - P[0], P[-1] - P[-2]
            N = np.cross(du, dv)
            N /= np.maximum(np.linalg.norm(N, axis=2), 1e-9)[..., None]
            N = np.where((N * D).sum(2)[..., None] > 0.05, N, D)
            N = N * (1 - w) + GG * w
            N /= np.maximum(np.linalg.norm(N, axis=2), 1e-9)[..., None]
            Pw, Nw = P, N
            mname = mat_young if (mat_young and q["name"] != self.bark) else mat
            ids = [[mb.v(x) for x in row] for row in Pw]
            u0, u1 = (q["x0"] + GUT) / SIZE, (q["x0"] + q["w"] - GUT) / SIZE
            per = ns / q["wraps"]
            fissured = q["name"] in ("ginkgo", "willow", "camphor")
            vv = q["vv"]
            if q["name"] == "misc":
                y0, h = MISC["dead"]
                vv = [(y0 + 4 + (h - 8) * min(1.0, x / max(q["s"][-1], 1e-3))) / SIZE for x in q["s"]]
            wander = q["name"] == "ginkgo" and q["wraps"] > 2                      # cork ridges of an old trunk lean, meet and part: the picture sways inside each turn, its seams stay

            def lean(f, turn, h):
                return f + 0.21 * math.sin(math.pi * f) * (math.sin(4.3 * h + 2.4 * turn) + 0.45 * math.sin(9.7 * h + 4.1 * turn)) if wander and f < 1 else f
            for i in range(m - 1):
                for j in range(ns):
                    k = (j + 1) % ns
                    f0 = (j % per) / per
                    f1 = min(1.0, f0 + 1 / per)
                    (ua, ub), (uc, ud) = [[u0 + (u1 - u0) * lean(f, j // per, q["s"][z]) for f in (f0, f1)] for z in (i, i + 1)]
                    dv_ = (int(j // per) * 0.381966) % 1.0 if fissured and q["wraps"] > 2 else 0.0      # bark with cracks along the trunk: every turn of the picture at another height, else a thick trunk is a pleated skirt
                    mb.face([ids[i][j], ids[i][k], ids[i + 1][k], ids[i + 1][j]], [(ua, vv[i] + dv_), (ub, vv[i] + dv_), (ud, vv[i + 1] + dv_), (uc, vv[i + 1] + dv_)], mname,
                            [tuple(Nw[i][j]), tuple(Nw[i][k]), tuple(Nw[i + 1][k]), tuple(Nw[i + 1][j])], col)
            if q["cut"] and lod < 2:
                self._cap(mb, ids[-1], Pw[-1], q["tang"][-1], mat, lod, q["rr"][-1], col)

    def _cap(self, mb, ids, ring, n, mat, lod, r, col):
        """Old pruning cut: a callus ring that rolls over the edge, inside it a sunken face of grey end grain."""
        x0, w = BARK["misc"]
        y0, h = MISC["cut"]
        c = ring.mean(0)
        k = len(ids)

        def uv(q, s):
            a = 2 * math.pi * q / k
            return ((x0 + w * (0.5 + 0.44 * s * math.cos(a))) / SIZE, (y0 + h * (0.5 + 0.44 * s * math.sin(a))) / SIZE)
        bump = [1.0 + 0.10 * math.sin(3.1 * q + k) + 0.07 * math.sin(5.3 * q + 1.7) for q in range(k)]      # the callus is a roll of uneven thickness, never an edge
        R1 = [c + (p - c) * 0.94 + n * (0.26 * r * w) for p, w in zip(ring, bump)]
        R2 = [c + (p - c) * 0.66 * w + n * (0.42 * r * w) for p, w in zip(ring, bump)]
        R3 = [c + (p - c) * 0.40 * w + n * (0.30 * r) for p, w in zip(ring, bump)]
        r1, r2, r3 = [[mb.v(p) for p in R] for R in (R1, R2, R3)]
        mid = mb.v(c + n * (0.24 * r))
        nn = tuple(n)
        O = [unit(p - c) for p in ring]
        N0, N1, N2, N3 = O, [unit(o + n * 0.55) for o in O], [unit(o * 0.15 + n) for o in O], [unit(n - o * 0.8) for o in O]
        u0 = (BARK[self.bark][0] + GUT) / SIZE
        u1 = u0 + (BARK[self.bark][1] - 2 * GUT) / SIZE
        dv = 0.34 * r * PPM / SIZE
        for q in range(k):
            j = (q + 1) % k
            a, b = u0 + (u1 - u0) * q / k, u0 + (u1 - u0) * (q + 1) / k
            mb.face([ids[q], ids[j], r1[j], r1[q]], [(a, 0.3), (b, 0.3), (b, 0.3 + dv), (a, 0.3 + dv)], mat, [tuple(N0[q]), tuple(N0[j]), tuple(N1[j]), tuple(N1[q])], col)
            mb.face([r1[q], r1[j], r2[j], r2[q]], [(a, 0.3 + dv), (b, 0.3 + dv), (b, 0.3 + 2 * dv), (a, 0.3 + 2 * dv)], mat, [tuple(N1[q]), tuple(N1[j]), tuple(N2[j]), tuple(N2[q])], col)
            mb.face([r2[q], r2[j], r3[j], r3[q]], [uv(q, 1.0), uv(j, 1.0), uv(j, 0.8), uv(q, 0.8)], mat, [tuple(N2[q]), tuple(N2[j]), tuple(N3[j]), tuple(N3[q])], col)
            mb.face([r3[q], r3[j], mid], [uv(q, 0.8), uv(j, 0.8), uv(0, 0.0)], mat, [tuple(N3[q]), tuple(N3[j]), nn], col)


def _hermite(s, p, T, x):
    i = np.clip(np.searchsorted(s, x, side="right") - 1, 0, len(s) - 2)
    h = (s[i + 1] - s[i])
    t = np.clip((x - s[i]) / h, 0, 1)[:, None]
    h = h[:, None]
    return ((1 + 2 * t) * (1 - t) ** 2) * p[i] + (t * (1 - t) ** 2 * h) * T[i] + (t * t * (3 - 2 * t)) * p[i + 1] + (t * t * (t - 1) * h) * T[i + 1]


# ---------------------------------------------------------------- crown: rounded lobes

class Crown:
    """Outline of a crown as a union of rounded masses: (centre, (rx, ry, rz)). depth(P) = metres under the surface (negative = outside)."""

    def __init__(self, lobes, zmin=None):
        self.c = np.array([l[0] for l in lobes], float)
        self.q = np.array([l[1] for l in lobes], float)
        self.zmin = zmin

    def depth(self, P):
        P = np.atleast_2d(np.asarray(P, float))
        d = (P[:, None] - self.c[None]) / self.q[None]
        l = np.linalg.norm(d, axis=2)
        g = np.linalg.norm(d / self.q[None], axis=2)
        e = ((1 - l) * l / np.maximum(g, 1e-6))
        m = e.max(1)
        if self.zmin is not None:
            m = np.minimum(m, P[:, 2] - self.zmin)
        return m

    def shell(self, rng, gap, inner=0.55, under=0.45, tries=40, jitter=0.0, n=None):
        """Points in the leafy shell, about `gap` apart: all over the outside, `under` = how many of those on the underside stay, inner = depth of the shell."""
        lo, hi = (self.c - self.q).min(0), (self.c + self.q).max(0)
        vol = np.prod(hi - lo)
        N = int(vol / gap ** 3 * 9)
        r = np.random.default_rng(rng.randrange(1 << 30))
        P = lo + r.random((N, 3)) * (hi - lo)
        d = self.depth(P)
        ok = (d > 0) & (d < inner)
        P, d = P[ok], d[ok]
        k = np.argmax(-np.linalg.norm((P[:, None] - self.c[None]) / self.q[None], axis=2), axis=1)
        nz = ((P - self.c[k]) / self.q[k] ** 2)
        nz = nz[:, 2] / np.maximum(np.linalg.norm(nz, axis=1), 1e-9)
        keep = r.random(len(P)) < np.where(nz > -0.2, 1.0, under) * (1 - 0.6 * d / inner)
        P = P[keep]
        out, grid = [], {}
        for q in P:                                                             # dart throwing
            key = tuple((q // gap).astype(int))
            if any(np.dot(q - o, q - o) < gap * gap for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1) for o in grid.get((key[0] + a, key[1] + b, key[2] + c), ())):
                continue
            grid.setdefault(key, []).append(q)
            out.append(q)
        return out


# ---------------------------------------------------------------- leaves into the mesh

def spray_card(mb, cell, s, mat, nu=1, nv=2, droop=0.5, fold=0.12, wind=(0.02, 0.75)):
    """One spray as a bent card trimmed to its picture. s = entry of Tree.sp. droop = angle by which its tip hangs under the direction of its foot, fold = the two halves hang down by this share."""
    if "hang" in s:
        return strand_card(mb, cell, s, mat, nv)
    size, d, up = s["size"], s["d"], s["up"]
    side = np.cross(d, up)
    m = -1.0 if (s["n"] * 7) % 3 == 1 else 1.0                                   # mirrored: another spray
    pts, uvs, quads = cell.card(nu, nv)
    h = max(cell.window[3], 1e-3)
    P, N, C = [], [], []
    g = np.array((0, 0, -1.0))
    dr = droop * s.get("droop", 1.0)
    ph = PC.phase(s["branch"], s["n"])
    for (x, y) in pts:
        t = max(0.0, y / h)
        a = dr * t                                                               # the direction bends towards the ground: the angle grows evenly along the twig
        dd = unit(d + g * math.tan(min(1.2, a)) * 0.9) if a > 0 else d
        dm = unit(d + g * math.tan(min(1.2, a * 0.5)) * 0.9) if a > 0 else d
        uu = unit(up - dd * up.dot(dd))
        P.append(s["p"] + (dm * y + side * (x * m) - uu * (fold * abs(x))) * size)
        N.append(tuple(unit(uu + side * (m * fold * (1 if x > 0 else -1 if x < 0 else 0)))))
        C.append((1.0, 1.0 - (wind[0] + (wind[1] - wind[0]) * t ** 1.3), s["dry"], ph))
    ids = [mb.v(p) for p in P]
    for q in quads:
        if m < 0:
            q = q[::-1]
        mb.face([ids[i] for i in q], [uvs[i] for i in q], mat, [N[i] for i in q], [C[i] for i in q])


def strand_card(mb, cell, s, mat, nv, span=None):
    """A strand cell on its line: s["line"], from arc length s["u"]; s["up"] = the way its picture looks (horizontal). span = metres of the line it covers (default: the length of the cell x size)."""
    pts, uvs, quads = cell.card(1, nv)
    ln, size = -cell.window[1], s["size"]
    span = span or ln * size
    m = -1.0 if s["n"] % 2 else 1.0
    n = s["up"]
    ph = PC.phase(s["branch"], s["n"])
    w0, w1 = s["hang"]
    ids, C, N = [], [], []
    for (x, y) in pts:
        t = min(1.0, max(0.0, -y / ln))
        q, D = line_at(s["line"], s["u"] + t * span)
        if s.get("flat"):                                                         # far strips: wide to the side, never upwards
            D = np.array((0.0, 0.0, -1.0))
        nn = n - D * n.dot(D)
        nn = unit(nn if np.linalg.norm(nn) > 0.15 else np.cross(D, (0.0, 0.0, 1.0)) + 1e-6)
        ids.append(mb.v(q + np.cross(nn, -D) * (-x * m * size * s.get("wide", 1.0))))
        N.append(tuple(nn))
        C.append((1.0, 1.0 - min(1.0, 0.10 + w0 + (w1 - w0) * t), s["dry"], ph))
    for q in quads:
        q = q[::-1] if m > 0 else q
        q = q[::-1]
        mb.face([ids[i] for i in q], [uvs[i] for i in q], mat, [N[i] for i in q], [C[i] for i in q])


def strand_leaves(mb, s, boxes, mat, bark, shoots=2, gap=0.034):
    """The same strand leaf by leaf: thin shoots, long leaves with their tips down, a third turned with the pale side out."""
    r = np.random.default_rng(3000 + s["n"])
    x0, w = BARK["smooth"]
    u0, u1 = (x0 + GUT) / SIZE, (x0 + w - GUT) / SIZE
    w0, w1 = s["hang"]
    cl = (0.66 if s["cell"] in SHORT else 1.15) * s["size"]
    P0 = np.array([line_at(s["line"], s["u"] + cl * k / 6)[0] for k in range(7)])
    a = np.cross(s["up"], (0, 0, 1.0))
    bare = 0.16 if s["cell"] in ("willow_e",) else 0.0
    for k in range(shoots):
        ln = cl * (1.0 if k == 0 else r.uniform(0.62, 1.0))
        n = 6
        t_ = np.linspace(0, ln / cl, n + 1)
        P = np.stack([np.interp(t_ * 6, np.arange(7), P0[:, q]) for q in range(3)], 1)
        P = P + np.outer(np.linspace(0.12, 1, n + 1) if s["u"] == 0 else np.ones(n + 1), a * (0.0 if k == 0 else r.choice((-1, 1)) * r.uniform(0.02, 0.05)) + s["up"] * r.normal(0, 0.02))
        P = P + np.outer(np.linspace(0, 1, n + 1) ** 2, r.normal(0, 0.03, 3) * (1, 1, 0.1) * (k > 0))
        D = np.gradient(P, axis=0)
        D = np.array([unit(d) for d in D])
        ids = []
        for i in range(n + 1):
            e = unit(np.cross(D[i], (0.3, 0.9, 0.1)))
            f = np.cross(D[i], e)
            dirs = [e * math.cos(z) + f * math.sin(z) for z in (0, 2.094, 4.189)]
            ids.append(([mb.v(P[i] + o * 0.0019 * (1 - 0.6 * i / n)) for o in dirs], dirs))
        for i in range(n):
            for z in range(3):
                y = (z + 1) % 3
                mb.face([ids[i][0][z], ids[i][0][y], ids[i + 1][0][y], ids[i + 1][0][z]], [(u0, i * 0.1), (u1, i * 0.1), (u1, i * 0.1 + 0.1), (u0, i * 0.1 + 0.1)], bark,
                        [tuple(ids[i][1][z]), tuple(ids[i][1][y]), tuple(ids[i + 1][1][y]), tuple(ids[i + 1][1][z])])
        m = int(ln / gap)
        for j in range(m + 1):
            t = 0.02 + 0.98 * j / m
            if t * ln < bare:
                continue
            i = min(n - 1, int(t * n))
            p = P[i] + (P[i + 1] - P[i]) * (t * n - i)
            an = j * 2.39996 + k
            o = np.array((math.cos(an), math.sin(an), 0.0))
            b = r.uniform(0.18, 0.72)
            ld = unit(unit(D[i] + np.array((0, 0, -0.9))) * math.cos(b) + o * math.sin(b))
            lu = unit(o + np.array((0, 0, 0.4)) + r.normal(0, 0.45, 3)) * (-1 if r.random() < 0.33 else 1)
            bx = boxes[int(r.integers(len(boxes)))]
            wd = min(1.0, 0.10 + w0 + (w1 - w0) * t)
            leaf_quad(mb, bx[:7], p, ld, lu, bx[7] * (0.72 + 0.32 * math.sin(math.pi * min(1, t * 1.2 + 0.1))) * r.uniform(0.75, 1.12) * s["size"] ** 0.5, mat, PC.phase(s["branch"], int(r.integers(16))), fold=0.25,
                      droop=r.uniform(0.1, 0.5), mirror=r.random() < 0.5, dry=s["dry"], wind=wd, w0=wd, tris=4 if p[2] < 2.3 else 2)


def leaf_spray(mb, s, boxes, mat, lay, bark, wind=(0.02, 0.75)):
    """One spray leaf by leaf (LAY says how the species does it): a twig of three sides, side shoots, leaves of four triangles."""
    if "hang" in s:
        return strand_leaves(mb, s, boxes, mat, bark)
    q = dict(LAY[lay]) if isinstance(lay, str) else dict(lay)
    r = np.random.default_rng(1000 + s["n"])
    size, d, up = s["size"], s["d"], s["up"]
    L = q["L"] * size
    side = np.cross(d, up)
    ph = PC.phase(s["branch"], s["n"])
    g = np.array((0, 0, -1.0))
    bx = [b for b in boxes]
    axes = [(s["p"], d, L, 0.0)]
    for k in range(q["side"]):
        t = 0.10 + 0.62 * (k + 0.5 * r.random()) / q["side"]
        sg = 1 if k % 2 else -1
        a = q["ang"] * r.uniform(0.8, 1.15)
        axes.append((None, unit(d * math.cos(a) + side * (sg * math.sin(a)) + up * r.uniform(-0.15, 0.15)), L * q["share"] * r.uniform(0.8, 1.15) * (1.1 - 0.5 * t), t))
    x0, w = BARK["smooth"]
    u0, u1 = (x0 + GUT) / SIZE, (x0 + w - GUT) / SIZE
    main = None
    for ai, (p0, dr, ln, t0) in enumerate(axes):
        n = 3 if ai == 0 else 1
        if p0 is None:
            p0 = main(t0)[0]
        pts, D = [np.array(p0, float)], [dr]
        dd = dr
        for i in range(n):
            dd = unit(dd + g * (0.10 + 0.25 * i / n) * (1.0 if ai == 0 else 0.7) * s.get("droop", 1.0))
            pts.append(pts[-1] + dd * (ln / n)); D.append(dd)

        def at(t, pts=pts, D=D, n=n):
            i = min(n - 1, int(t * n))
            f = t * n - i
            return pts[i] * (1 - f) + pts[i + 1] * f, D[i + 1]
        if ai == 0:
            main = at
        rr = (0.0026 if ai == 0 else 0.0015) * size
        ids = []
        for i, p in enumerate(pts):                                              # twig
            f = 1 - 0.65 * i / n
            a = unit(np.cross(D[min(i + 1, n)], (0.31, 0.2, 0.93)))
            b = np.cross(D[min(i + 1, n)], a)
            dirs = [a * math.cos(z) + b * math.sin(z) for z in (0, 2.094, 4.189)]
            ids.append(([mb.v(p + o * rr * f) for o in dirs], dirs))
        for i in range(n):
            for z in range(3):
                y = (z + 1) % 3
                mb.face([ids[i][0][z], ids[i][0][y], ids[i + 1][0][y], ids[i + 1][0][z]], [(u0 + (u1 - u0) * z / 3, i * 0.05), (u0 + (u1 - u0) * (z + 1) / 3, i * 0.05), (u0 + (u1 - u0) * (z + 1) / 3, i * 0.05 + 0.05),
                        (u0 + (u1 - u0) * z / 3, i * 0.05 + 0.05)], bark, [tuple(ids[i][1][z]), tuple(ids[i][1][y]), tuple(ids[i + 1][1][y]), tuple(ids[i + 1][1][z])])

        def one(p, ld, lu, f, wd):
            b = bx[int(r.integers(len(bx)))] if r.random() > 0.8 else bx[int(r.integers(max(1, len(bx) * 3 // 4)))]
            ld = unit(ld + g * q["hang"] * r.uniform(0.6, 1.4) + r.normal(0, 0.10, 3))
            lu = unit(lu + r.normal(0, 0.16, 3))
            if abs(ld @ lu) > 0.9:
                lu = unit(-dr if abs(dr @ ld) < 0.9 else side)
            leaf_quad(mb, b[:7], p, ld, lu, b[7] * f * size * q["size"], mat, PC.phase(s["branch"], int(r.integers(16))), fold=q["fold"] * r.uniform(0.6, 1.4), droop=r.uniform(0.1, 0.6), mirror=r.random() < 0.5,
                      dry=s["dry"], wind=wd, w0=wd * 0.85, tris=q.get("tris", 2))
        m = max(2, int(round(ln * (1 - (0.16 if ai == 0 else 0.1)) / (q["gap"] * size))))
        for j in range(m):
            t = (0.16 if ai == 0 else 0.1) + (1 - (0.16 if ai == 0 else 0.1)) * (j + 0.6) / m
            p, T = at(min(t, 0.999))
            U = unit(up - T * (up @ T))
            S = np.cross(T, U)
            f = (0.70 + 0.42 * math.sin(math.pi * min(1.0, 0.15 + 0.85 * (j + 1) / m))) * r.uniform(0.85, 1.12)
            wd = wind[0] + (wind[1] - wind[0]) * (0.3 + 0.7 * (t if ai == 0 else t0 + (1 - t0) * 0.6 * t))
            a = q["leaf"] * (1 - 0.35 * j / m)
            if q["lay"] == "two":
                sg = 1 if (j + ai) % 2 else -1
                one(p, T * math.cos(a) + S * (sg * math.sin(a)), U, f, wd)
            elif q["lay"] == "opp":
                X = S if (j % 2 == 0 or q.get("flat")) else unit(U * 0.6 + S * 0.5)
                for sg in (-1, 1):
                    one(p, T * math.cos(a) + X * (sg * math.sin(a)), U + X * sg * -0.2, f, wd)
            elif q["lay"] == "spiral":
                an = j * 2.39996 + ai
                R = S * math.cos(an) + U * (0.45 * math.sin(an))
                one(p, T * math.cos(a) + R * math.sin(a), U + T * 0.3, f, wd)
            else:
                k = q.get("n", 5)
                for z in range(k):
                    an = z * 2 * math.pi / k + j * 1.1 + ai
                    R = S * math.cos(an) + U * (0.6 * math.sin(an) + 0.1)
                    one(p + T * (0.004 * z), T * math.cos(a) + R * math.sin(a), U + T * 0.25, f * r.uniform(0.8, 1.05), wd)
        if q["lay"] in ("two", "spiral"):
            one(at(0.999)[0], D[-1], up, 0.95, wind[1])


def leaf_quad(mb, box, p, d, up, L, mat, ph, fold=0.25, droop=0.4, mirror=False, dry=1.0, wind=0.7, w0=0.35, wide=1.0, tris=4):
    """One real leaf of 4 triangles (foot, folded middle, tip) or 2 (halves folded along the midrib). box = (uv of foot, left, middle, right, tip) and its sizes (half width, height of the middle as shares
    of the length)."""
    d = unit(d)
    up = unit(up - d * np.dot(up, d))
    s = np.cross(d, up) * (-1 if mirror else 1)
    uf, ul, um, ur, ut, hw, my = box
    g = np.array((0, 0, -1.0))
    m = p + d * (L * my)
    d2 = unit(d + g * math.tan(min(1.2, droop)))
    t = m + d2 * (L * (1 - my))
    hang = up * (-fold * hw * L)
    l, r = m - s * (hw * L * wide) + hang * -0.0, m + s * (hw * L * wide)
    if tris == 4:
        m = m + hang
    else:
        l, r = l - hang, r - hang                                               # hang points up here: the edges rise, the midrib stays low
    nl, nr = unit(up + s * fold * 0.8), unit(up - s * fold * 0.8)
    nf, nt = up, unit(np.cross(s * (-1 if mirror else 1), d2))
    cf, cm, ct = (1, 1 - w0, dry, ph), (1, 1 - (w0 + wind) * 0.5, dry, ph), (1, 1 - wind, dry, ph)
    if tris == 2:
        t = p + unit(d * 0.75 + d2 * 0.55) * L
        l, r = l + (t - p) * my - d * (L * my) - hang * 0.0, r + (t - p) * my - d * (L * my)
        ids = [mb.v(x) for x in (p, l, r, t)]
        F = [((0, 3, 1), (uf, ut, ul), (nl, nl, nl), (cf, ct, cm)), ((0, 2, 3), (uf, ur, ut), (nr, nr, nr), (cf, cm, ct))]
        for f, u, n, c in F:
            if mirror:
                f, u, n, c = f[::-1], u[::-1], n[::-1], c[::-1]
            mb.face([ids[i] for i in f], [(q[0] + 1.0, q[1]) for q in u], mat, [tuple(x) for x in n], list(c))
        return
    ids = [mb.v(x) for x in (p, l, m, r, t)]
    F = [((0, 2, 1), (uf, um, ul), (nf, up, nl), (cf, cm, cm)), ((0, 3, 2), (uf, ur, um), (nf, nr, up), (cf, cm, cm)), ((1, 2, 4), (ul, um, ut), (nl, up, nt), (cm, cm, ct)),
         ((2, 3, 4), (um, ur, ut), (up, nr, nt), (cm, cm, ct))]
    for f, u, n, c in F:
        if mirror:
            f, u, n, c = f[::-1], u[::-1], n[::-1], c[::-1]
        mb.face([ids[i] for i in f], [(q[0] + 1.0, q[1]) for q in u], mat, [tuple(x) for x in n], list(c))


def cluster(sprays, k, rng_seed=0):
    """k representatives of the sprays (their places evenly spread), for the far levels: [(spray, how many it stands for, middle of those)]."""
    P = np.array([s["p"] + (np.array((0, 0, -0.5)) if "hang" in s else s["d"] * 0.17) * s["size"] for s in sprays])
    if k >= len(P):
        return [(s, 1, P[i] + s["d"] * 0.0) for i, s in enumerate(sprays)]
    r = np.random.default_rng(rng_seed)
    C = [int(np.argmax(np.linalg.norm(P - P.mean(0), axis=1)))]
    d = np.linalg.norm(P - P[C[0]], axis=1)
    out = P - P.mean(0)
    w = 0.6 + 0.4 * np.linalg.norm(out, axis=1) / max(np.linalg.norm(out, axis=1).max(), 1e-6)      # rather the outer ones
    while len(C) < k:
        i = int(np.argmax(d * w * (0.9 + 0.2 * r.random(len(P)))))
        C.append(i)
        d = np.minimum(d, np.linalg.norm(P - P[i], axis=1))
    _, own = cKDTree(P[C]).query(P)
    return [(sprays[c], int((own == j).sum()), P[own == j].mean(0) * 0.6 + P[c] * 0.4) for j, c in enumerate(C)]
