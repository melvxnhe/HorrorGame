"""pl_mound_wood.py - puts the wood of the shrine mound together: chunk Nature_MoundTrees in cells of 7 m, each with a near, a middle and an away mesh (family M; results/mound.md).

What was decided by earlier reviews stays and is taken from nature_mound.py, not copied: places, heights and trunks of the 70 plants of the layout and the 6 trunks of the wood edge (their collider records
are baked_trunks of nature_baked_ids.json), the free way (clear_way), the sky window behind torii and roof (sky_window), the two hollows of the edge (wood_edge), the bays of ivy on the wall (CURTAINS).
These functions only take leaves away; here they run on a shadow copy of a mesh (cut()) and say which faces stay.

  /home/user/bpyvenv/bin/python Tools/world/plants/pl_mound_wood.py [--dry]        builds the chunk and writes kit/mound.json (not the shared nature_baked_ids.json); --dry: numbers only
MOUND_CACHE=<folder> keeps the result of every step there (delete the file of a step that was changed: trees edge bamboo saplings undergrowth wall ivy steps floor); without it everything is built.
"""
import json
import math
import os
import pickle
import random
import sys
import time
import zlib

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pl_common as PC  # noqa: E402
import pl_mound as B  # noqa: E402
from pl_mound import Z, lerp, smooth, unit  # noqa: E402

CELL = 7.0
LEVELS = ("near", "mid", "away")
METRES = [9, 24, 0]                                                     # from the edge of the cell; half its diagonal (about 9 m) comes on top
SIDES = (((0.30, 16), (0.16, 12), (0.09, 9), (0.055, 7), (0.035, 5), (0.018, 4), (0, 3)), ((0.30, 10), (0.16, 8), (0.09, 6), (0.055, 5), (0.035, 4), (0, 3)))      # corners of a limb by its radius: near, middle
CROWN = {                                                               # leaf cells, bark column, how the crown is built: share of the height where it begins inside the wood, lobes round, droop of the sprays
    "camphor": dict(cells=["cam_a", "cam_b", "cam_c", "cam_d"], sp="cam", bark="camphor", low=0.40, lobes=6, droop=0.30, light=0.30),
    "shii": dict(cells=["shii_a", "shii_b", "shii_c"], sp="shii", bark="camphor", low=0.34, lobes=7, droop=0.45, light=0.15),
    "oak": dict(cells=["oak_a", "oak_b", "oak_c"], sp="oak", bark="ginkgo", low=0.42, lobes=6, droop=0.35, light=0.30),
    "zelkova": dict(cells=["zel_a", "zel_b", "zel_c", "zel_d"], sp="zel", bark="zelkova", low=0.45, lobes=6, droop=0.55, light=0.12),
}


LAMP_ROOM = 1.7                                                         # metres round a lamp head without leaves
_HALF = [(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if (x, y, z) > (0, 0, 0)]


def _root(box, k):
    while box[k] != k:
        box[k] = box[box[k]]
        k = box[k]
    return k


def whole(mb, dead, share=0.35):
    """dead = numbers of the faces a cut wants to take. A picture goes or stays as a whole: a sheet of two rows of faces that lost one row ended in a level line and hung over the slope like a shelf. A plant of
    the undergrowth that would lose more than `share` of its faces goes altogether, stalks too. Returns the full set."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    if not dead:
        return set()
    soft = [i for i, p in enumerate(mb.part) if p in "lu"]
    a = np.concatenate([np.full(len(mb.faces[i]), mb.faces[i][0]) for i in soft])
    b = np.concatenate([np.asarray(mb.faces[i]) for i in soft])
    _, lab = connected_components(coo_matrix((np.ones(len(a), np.int8), (a, b)), shape=(len(mb.co),) * 2), directed=False)
    bad = {lab[mb.faces[i][0]] for i in dead if mb.part[i] in "lu"}
    out = set(dead) | {i for i in soft if lab[mb.faces[i][0]] in bad}
    n, k = {}, {}
    for i, w in enumerate(mb.own):
        if w:
            n[w] = n.get(w, 0) + 1
            k[w] = k.get(w, 0) + (i in out)
    gone = {w for w in n if k[w] > share * n[w]}
    return out | {i for i, w in enumerate(mb.own) if w in gone}


def cut(mb, f, *a, spare=()):
    """Runs one of the functions of nature_mound.py that take leaf faces out of a mesh on a shadow copy of mb and keeps what it keeps (whole pictures, whole small plants). spare = plants it may not touch."""
    import nature_lib as NL
    import nature_mound as NM
    s = NL.MB()
    s.co, s.faces, s.uvs = list(mb.co), [list(x) for x in mb.faces], list(mb.uvs)
    s.mats = ["IW_Mound_Atlas" if p in "lu" and w not in spare else NM.NT.BARK for p, w in zip(mb.part, mb.own)]
    s.lnor = [None] * len(mb.faces)
    s.cols = [(1.0, 1.0, 1.0, float(i)) for i in range(len(mb.faces))]
    r = f(s, *a)
    n = len(mb.faces)
    keep = []
    for c in s.cols[:n]:                                                # what the function added stands behind the old faces and has other colours
        if isinstance(c, tuple) and len(c) == 4 and isinstance(c[3], float) and c[3] == int(c[3]) and (not keep or c[3] > keep[-1]):
            keep.append(int(c[3]))
        else:
            break
    dead = whole(mb, set(range(n)) - set(keep))
    mb.only([i for i in range(n) if i not in dead])
    return r


class Ground:
    """The earth as it is drawn: the triangles of Nature_Mound (nature_mound._terrain_mesh)."""

    def __init__(self, M):
        import nature_mound as NM
        from mathutils.bvhtree import BVHTree
        pts, tris = NM._terrain_mesh(M)
        self.M = M
        self.tree = BVHTree.FromPolygons([(p[0], p[1], M.height(p) + 0.02) for p in pts], tris)

    def __call__(self, x, y):
        h = self.tree.ray_cast((x, y, 40.0), (0, 0, -1.0))
        if h[0] is None:
            return self.M.height((x, y)) + 0.02, (0.0, 0.0, 1.0)
        n = h[1] if h[1].z > 0 else -h[1]
        if self.M.d_wall((x, y)) < 1.0:                                  # between two corners of the terrain the earth dips behind the coping, where nobody can look: what was laid down there came out of the wall
            top = self.M.wall_top((float(x), float(y)))
            if h[0].z < top - 0.12:
                return top - 0.04, (0.0, 0.0, 1.0)
        return h[0].z, tuple(n)

    def at(self, x, y, up=0.0):
        return np.array((x, y, self(x, y)[0] + up))


class Wood:
    def __init__(self, lay):
        import nature_lib as NL
        import nature_mound as NM
        self.NL, self.NM, self.lay = NL, NM, lay
        self.M = M = NL.Mound(lay)
        self.g = Ground(M)
        self.L = [B.new_mesh() for _ in LEVELS]
        with open(os.path.join(PC.MAT_DIR, "nature_baked_ids.json"), encoding="utf-8") as f:
            self.rec = {r["id"]: r for r in json.load(f)["baked_trunks"]}
        self.items = [dict(v, xy=tuple(M.clear_spot(v["pos"]))) for v in lay["vegetation"] if v.get("on_mound")]
        for v in self.items:                                            # the colliders of the game stand where the trunks stand
            assert v["id"] in self.rec and np.hypot(*(np.array(v["xy"]) - self.rec[v["id"]]["pos"])) < 0.02, v["id"]
        a, d, out, self.wallL = NM.wall_frame(M)
        self.wa, self.wd, self.wo = np.array(a), np.array(d), np.array(out)      # the wall: first point, along it, out to the road
        self.in_way = NM.in_way(M)
        self.t0 = time.time()
        self.kinds = {}
        self.over = []                                                  # roots that come over the wall: (points, radius)

    @staticmethod
    def number(*a):
        """A number for one plant (mb.who), the same in every level and in every run."""
        return 1 + zlib.crc32(":".join(str(x) for x in a).encode())

    def log(self, *a):
        print("mound %5.1f s " % (time.time() - self.t0), *a, " triangles", [m.tris() for m in self.L], flush=True)

    def stage(self, name, f, keep=()):
        """Runs one step, or takes its faces out of MOUND_CACHE. Every step has a random row of its own, so one can be changed alone."""
        d = os.environ.get("MOUND_CACHE")
        path = os.path.join(d, name + ".pkl") if d else None
        lists = self.L[0].LISTS
        if path and os.path.exists(path):
            with open(path, "rb") as h:
                parts, attr = pickle.load(h)
            for mb, q in zip(self.L, parts):
                off = len(mb.co)
                mb.co += q["co"]
                q["faces"] = [[i + off for i in x] for x in q["faces"]]
                for a in lists:
                    getattr(mb, a).extend(q[a])
            for k, v in attr.items():
                setattr(self, k, v)
            return self.log(name, "(cache)")
        at = [(len(mb.co), len(mb.faces)) for mb in self.L]
        f()
        self.log(name)
        if path:
            os.makedirs(d, exist_ok=True)
            parts = [dict({a: getattr(mb, a)[n:] for a in lists}, co=mb.co[c:], faces=[[i - c for i in x] for x in mb.faces[n:]]) for mb, (c, n) in zip(self.L, at)]
            with open(path, "wb") as h:
                pickle.dump((parts, {k: getattr(self, k) for k in keep}), h)

    # ---- places
    def seen(self, p):
        """Metres to where a player can stand: the ways of the mound and the open strip before its west foot (car park at the road)."""
        M = self.M
        q = (float(p[0]), float(p[1]))
        return min(self.way(q), self.NL.seg_dist(q, (-19.6, 67.2), (-16.9, 62.0)), self.NL.seg_dist(q, (-16.9, 62.0), (-12.0, 57.5)) + 1.0)

    def way(self, p):
        """Metres to the places where people go: steps, shrine, memorial."""
        M = self.M
        return min(M.path_dist((p[0], p[1])), math.hypot(p[0] - M.shrine.x, p[1] - M.shrine.y) - 3.0, math.hypot(p[0] - M.memorial.x, p[1] - M.memorial.y) - 1.6)

    def inside(self, p, edge=0.25):
        M = self.M
        q = (float(p[0]), float(p[1]))
        return self.NL.inside(q, M.outline) and min(M.d_edge(q), M.d_wall(q)) > edge

    def free(self, p, way=1.0):
        M = self.M
        q = (float(p[0]), float(p[1]))
        return self.NL.inside(q, M.outline) and M.path_dist(q) > way and math.hypot(q[0] - M.shrine.x, q[1] - M.shrine.y) > 3.15 and math.hypot(q[0] - M.memorial.x, q[1] - M.memorial.y) > 1.5

    def outward(self, p):
        """Unit vector (x, y) from the wood to the light, and metres to the edge."""
        M, e = self.M, 0.2
        f = lambda x, y: min(M.d_edge((x, y)), M.d_wall((x, y))) * (1 if self.NL.inside((x, y), M.outline) else -1)      # noqa: E731
        v = np.array((f(p[0] - e, p[1]) - f(p[0] + e, p[1]), f(p[0], p[1] - e) - f(p[0], p[1] + e)))
        n = np.linalg.norm(v)
        return (v / n if n > 1e-6 else np.zeros(2)), f(p[0], p[1])

    # ---- trees
    def plan(self):
        """Crowns of all trees first, so that each knows where the others stand."""
        import tree_grow as G
        self.trees = []
        for v in self.items:
            if v["kind"] != "broadleaf":
                continue
            rng = random.Random("oldtree:" + v["id"])
            sp = v.get("species", "zelkova")
            sp = ("shii" if rng.random() < 0.6 else "oak") if sp == "oak" else sp
            c = CROWN[sp]
            H, R = 0.97 * float(v["height"]), 0.92 * float(v["radius"])
            x, y = v["xy"]
            o, de = self.outward((x, y))
            edge = 1 - smooth((de - 1.5) / 4.0)                          # 1 = at the edge of the wood: leans out, crown to the light, low branches on that side
            r0 = self.rec[v["id"]]["trunk_radius"] / 1.25
            s, off = float((np.array((x, y)) - self.wa) @ self.wd), float((np.array((x, y)) - self.wa) @ self.wo)
            if 0 < s < self.wallL and off > -(1.7 * r0 + 0.12):             # five trees of the layout stand on the line of the wall or close to it: half the trunk hung over the pavement. Drawn behind the coping
                x, y = np.array((x, y)) - self.wo * (off + 1.7 * r0 + 0.12)      # (0.2 to 0.9 m); their colliders stay, up there nobody walks
            z = self.g(x, y)[0] - 0.02
            low = lerp(c["low"], 0.20, edge) * H
            ao = math.atan2(o[1], o[0])
            lean = lerp(0.03, rng.uniform(0.10, 0.22), edge)
            az0, lobes = rng.uniform(0, 6.28), []
            shift = np.array((o[0], o[1], 0)) * R * 0.22 * edge
            n = c["lobes"]
            for k in range(n):
                az = az0 + (k + rng.uniform(-0.25, 0.25)) * 2 * math.pi / n
                side = math.cos(az - ao)                                  # 1 = to the light
                q = R * rng.uniform(0.36, 0.46) * lerp(1.0, 1.0 + 0.18 * side, edge)
                zc = lerp(low + q, H * 0.74, rng.random() ** (1.0 + 0.6 * edge * side)) + (0.10 * H * edge if side < 0 else 0)
                rr = R * rng.uniform(0.50, 0.66)
                lobes.append((np.array((math.cos(az) * rr, math.sin(az) * rr, zc)) + shift, (q, q, q * rng.uniform(0.85, 1.15)), az))
            if edge > 0.3:                                               # the skirt of the wood: low masses on the side of the light only
                for k in range(4):                                       # down to 2 m over the ground: boughs hang over the fence into the light of the lanterns
                    az = ao + (k - 1.5) * 0.62 + rng.uniform(-0.2, 0.2)
                    q = R * rng.uniform(0.24, 0.32)
                    lobes.append((np.array((math.cos(az) * R * 0.80, math.sin(az) * R * 0.80, max(low * (0.45, 0.85)[k % 2], 1.5) + q * 0.8)) + shift, (q, q, q * 0.8), az))
            for k in range(3):
                az = az0 + 1.0 + k * 2.1 + rng.uniform(-0.3, 0.3)
                q = R * rng.uniform(0.34, 0.44)
                lobes.append((np.array((math.cos(az) * R * 0.28, math.sin(az) * R * 0.28, H - q * rng.uniform(0.95, 1.5))) + shift, (q, q, q), az))
            lobes = [l for l in lobes if not self.window(np.array((x, y, z)) + l[0])] or lobes      # no limb grows into the sky window behind torii and roof: its leaves went, the bare pole stayed
            crown = G.Crown([(a, b) for a, b, _ in lobes], zmin=lerp(max(1.7, low * 0.8), 1.5, edge))
            self.trees.append(dict(id=v["id"], sp=sp, c=c, H=H, R=R, at=np.array((x, y, z)), rng=rng, o=o, ao=ao, edge=edge, de=de, lean=lean, lobes=lobes, crown=crown, r0=self.rec[v["id"]]["trunk_radius"] / 1.25))

    def grow(self, t):
        """Skeleton, sprays, roots of one tree in its own frame."""
        import tree_grow as G
        rng, H, R, crown = t["rng"], t["H"], t["R"], t["crown"]
        fall = self.fall(t["at"], 2.4 * t["r0"])                          # how far the ground drops within the reach of the ribs
        T = G.Tree(t["c"]["bark"], rng, root=(0, 0, -0.12 - fall), young="smooth", young_r=0.018)
        d0 = unit(np.array((t["o"][0] * math.sin(t["lean"]), t["o"][1] * math.sin(t["lean"]), math.cos(t["lean"]))))
        fork = H * rng.uniform(0.26, 0.36)
        snag = sum(self.window(t["at"] + np.array((0, 0, H * k))) for k in (0.4, 0.5, 0.6, 0.7, 0.8, 0.9)) >= 5
        if snag:                                                           # the sacred tree behind the shrine stands in the sky window: without a leaf it was a bare pole in the air. It has lost its top long ago:
            fork = 0.40 * H                                                # a closed cut, low limbs that leave the window to the sides, a crown of young shoots round the old wound
            t["lobes"] = [l for l in t["lobes"] if not self.window(t["at"] + l[0]) and np.hypot(l[0][0], l[0][1]) > 0.35 * R]
            t["lobes"] += [(np.array((math.cos(a) * 0.55, math.sin(a) * 0.55, fork - 0.15)), (0.62, 0.62, 0.55), a) for a in (0.4, 2.5, 4.6)]
            crown = t["crown"] = G.Crown([(a, b) for a, b, _ in t["lobes"]], zmin=0.45 * fork)
        tr = T.limb(0, d0, fork + 0.12, order=0, step=0.30, trop=(0, 0, 0.02), wob=0.045, kink=0.07, kink_every=1.1)
        if snag:
            T.cut(tr[-1], t["r0"] * 0.72)
        free = [k for k in np.arange(0.05, 0.41, 0.05) if not self.window(t["at"] + np.array((0, 0, fork + H * k)))]
        lead = [] if snag else T.limb(tr[-1], unit(d0 * 0.7 + Z * 0.5 + G.rand_unit(rng) * 0.22), H * (0.40 if len(free) >= 7 else max(0.08, 0.05 * len(free))), order=0, step=0.36, trop=(0, 0, 0.06), wob=0.09, kink=0.16, kink_every=1.0)
        spine = tr[len(tr) // 3:] + lead
        zs = np.array([T.p[i][2] for i in spine])
        for n, (c, q, az) in enumerate(sorted(t["lobes"], key=lambda l: l[0][2])):
            back = 0.55 * math.hypot(c[0], c[1]) + 0.12 * H                # the limb leaves the trunk lower than its mass of leaves
            st = spine[int(np.argmin(np.abs(zs - (c[2] - back))))]
            end = unit(np.array((math.cos(az), math.sin(az), 0)) * 0.9 + Z * 0.25)
            el = math.radians(rng.uniform(28, 48) if c[2] < 0.6 * H else rng.uniform(50, 70))
            T.reach(st, c + end * q[0] * 0.25, G.polar(az + rng.uniform(-0.35, 0.35), el), end, order=1, branch=n + 1, step=0.30, pull=0.95, wob=0.065, kink=0.20, kink_every=0.9)
        if self.way(t["at"]) < 7 or t["de"] < 3:                            # what an old tree in a damp wood has: stubs of dead boughs, moss on the side away from the light, lichen
            ns = [i for i in tr if 1.5 < T.p[i][2] < 0.9 * fork]
            for k in range(2 if ns else 0):
                T.limb(rng.choice(ns), G.polar(t["ao"] + rng.uniform(-2.2, 2.2), rng.uniform(0.2, 0.8)), rng.uniform(0.22, 0.75), order=1, step=0.10, trop=(0, 0, -0.1), wob=0.12, kink=0.25, kink_every=0.2, branch=14 + k)
            shade = t["ao"] + math.pi
            for k in range(3):
                T.film("moss", (0.40, 1.05, 2.0)[k] * rng.uniform(0.85, 1.15), shade + rng.uniform(-0.9, 0.9), rng.uniform(0.35, 0.60) * (1.2 - 0.12 * k), rng.uniform(0.45, 0.80))
            for k in range(1):
                T.film("lichen", rng.uniform(1.0, 2.9), shade + rng.uniform(1.0, 2.6) * rng.choice((-1, 1)), rng.uniform(0.18, 0.30), rng.uniform(0.18, 0.32))
        # leaves: coarse shell, finer where somebody stands under it
        at = t["at"]
        others = [o for o in self.trees if o is not t and np.hypot(*(o["at"] - at)[:2]) < o["R"] + R + 1.0]

        def ok(P, share):
            P = np.array(P)
            if not len(P):
                return P
            W = P + at
            deep = np.zeros(len(P))
            for o in others:
                deep = np.maximum(deep, o["crown"].depth(W - o["at"]))
            r = np.array([rng.random() for _ in P])
            keep = (deep < 0.7) | (r < share)                              # crowns fit into one another: no leaves deep in the neighbour
            for i, w in enumerate(W):
                if keep[i] and (self.in_way(w) or w[2] < self.floor(w) + 1.2):
                    keep[i] = False
            return P[keep]

        def close(P):
            return np.array([self.way(p + at) < 4.5 and (p + at)[2] - self.M.h_top_stairs < 4.2 and p[2] < 7.5 for p in P], bool)
        A, F = ok(crown.shell(rng, 0.60, inner=1.25, under=0.45), 0.10), ok(crown.shell(rng, 0.36, inner=0.8, under=0.7), 0.10) if self.way(at) < 9 else np.zeros((0, 3))
        A = A[~close(A)] if len(A) else A
        F = F[close(F)] if len(F) else F
        pts = [p for p in A] + [p for p in F]
        T.fill([p for p in A] + [p for p in F[::3]], step=0.34, kill=0.40, infl=3.2, order=2, keep=0.65, trop=(0, 0, 0.06), smooth=1)
        r0 = t["r0"]
        self.roots(T, t, r0)
        T.radii(tip=0.0040, root=r0)
        c = t["c"]
        k = len(T.sp)
        if len(A):
            T.sprays_on([p for p in A], c["cells"], crown, size=(1.0, 1.25), out=0.42, light=c["light"], tilt=0.40, reach=1.8, rnd=0.35, dry=0.05)
        for s in T.sp[k:]:                                                 # far up a spray stands for a whole twig, near the ground it has its true size
            zz = s["p"][2] + at[2]
            s["size"] *= lerp(1.45, 2.05, smooth((zz - 4.0) / 5.0))
        if len(F):
            T.sprays_on([p for p in F], c["cells"], crown, size=(0.95, 1.2), out=0.42, light=c["light"], tilt=0.35, reach=1.4, rnd=0.3, near=lambda p: self.way(p + at) < 3.0, dry=0.05)
            best = sorted((q for q in T.sp[k:] if q["near"]), key=lambda q: self.way(q["p"] + at) + 0.5 * abs(q["p"][2] + at[2] - self.floor(q["p"] + at) - 1.8))
            for q in best[14:]:                                            # leaf by leaf only what hangs beside the way at eye height
                q["near"] = False
        return T, len(pts)

    def floor(self, p):
        return max(self.g(p[0], p[1])[0] if self.NL.inside((float(p[0]), float(p[1])), self.M.outline) else 0.0, self.NM.way_ground(self.M, float(p[0]), float(p[1])))

    def window(self, p):
        """Does this place stand in the sky window behind torii and roof (nature_mound.sky_window, without its ragged edge)?"""
        M = self.M
        S0, d = np.array(M.stairs_from), np.array(M.stair_dir)
        perp, q = np.array((d[1], -d[0])), np.asarray(p, float)
        if (q[:2] - S0) @ d <= (np.array(M.stair_top) + d * 1.2 - S0) @ d:
            return False
        for back, z, lo, hi, half in ((3.0, 1.6, 23.0, 40.0, 11.5), (-2.4, 4.1, 27.0, 50.0, 17.0)):
            v = q[:2] - (S0 - d * back)
            az, el = math.atan2(v @ perp, v @ d), math.degrees(math.atan2(q[2] - z, np.hypot(*v)))
            if math.hypot((az - 0.02) / math.radians(half), (el - (lo + hi) / 2) / ((hi - lo) / 2)) < 1:
                return True
        return False

    def fall(self, at, r):
        """Metres by which the ground is lower than the foot of a trunk, at most, on a circle of the radius r."""
        z = [self.g(at[0] + math.cos(a) * r, at[1] + math.sin(a) * r)[0] for a in np.linspace(0, 6.28, 12, endpoint=False) if self.inside((at[0] + math.cos(a) * r, at[1] + math.sin(a) * r), 0.0)]
        return float(np.clip(at[2] - min(z), 0, 0.7)) if z else 0.0

    def roots(self, T, t, r0):
        """Ribs at the foot and roots that run over the ground; beside the wall they come over its edge and down its face."""
        rng, at, M = t["rng"], t["at"], self.M
        n = rng.randint(5, 7)
        a0 = rng.uniform(0, 6.28)
        dw = M.d_wall(tuple(at[:2]))
        near = self.way(at) < 9 or dw < 2.5
        for k in range(n):
            az = a0 + (k + rng.uniform(-0.3, 0.3)) * 2 * math.pi / n
            d = np.array((math.cos(az), math.sin(az)))
            Lr = r0 * rng.uniform(1.7, 2.6)
            e = at[:2] + d * Lr
            zr = self.g(e[0], e[1])[0] - at[2] if self.inside(e, 0.0) else 0.0      # a rib follows the slope: on the lower side it goes down with it (level ribs stood out of the slope like a shelf)
            T.root(az, Lr, r0 * rng.uniform(0.55, 0.8), r0 * 0.25, drop=r0 * 0.5 + 0.05 - float(np.clip(zr, -0.8, 0.5)), z0=r0 * rng.uniform(0.7, 1.2), k=r0 * 1.3)
            if not near and k % 2:
                continue
            L, a, p, pts = rng.uniform(1.2, 2.8), az, at[:2] + d * r0 * 1.1, []
            m = 7
            for i in range(m):
                a += rng.uniform(-0.38, 0.38)
                q = p + np.array((math.cos(a), math.sin(a))) * L / m
                rr = r0 * 0.34 * (1 - i / m)
                if not self.inside(q, 0.12):
                    s = float((q - self.wa) @ self.wd)
                    if dw < 2.5 and M.d_wall(tuple(q)) < 0.5 and 1 < s < self.wallL - 1:
                        self.over.append((t.get("id", "edge") + ":%d" % k, ([pts[-1]] if pts else []) + self.over_wall(rng, s, rr), min(0.055, max(rr, 0.022))))
                    break
                if self.way(q) < 1.05 or M.path_dist(tuple(q)) < 1.1:
                    break
                pts.append(np.array((q[0], q[1], self.g(q[0], q[1])[0] + rr * lerp(0.55, 0.05, i / m) - 0.01)))
                p = q
            if len(pts) >= 2:
                ids = T.path(0, [np.array((d[0] * r0 * 0.7, d[1] * r0 * 0.7, 0.06))] + [q - at for q in pts], order=1, branch=8 + k)
                e = len(ids)
                T.__dict__.setdefault("runners", []).extend(ids)
                for i, j in enumerate(ids):
                    T.rmin[j] = max(0.010, r0 * 0.36 * (1 - 0.85 * i / e))

    def over_wall(self, rng, s, r, long=None):
        """Points of a root from the coping down the face of the wall: over the edge in a tight bend, then flat on the concrete, wandering."""
        top = self.M.wall_top(tuple(float(v) for v in (self.wa + self.wd * s - self.wo * 0.6)))
        P = []
        for o, z in ((-0.42, 0.01), (-0.20, 0.02), (-0.03, 0.02), (0.006, -0.03)):
            q = self.wa + self.wd * s + self.wo * o
            P.append(np.array((q[0], q[1], top + z)))
            s += rng.uniform(-0.04, 0.04)
        L = long or rng.uniform(0.5, 1.7)
        z = top - 0.05
        k = max(3, int(L / 0.22))
        go = rng.uniform(-0.5, 0.5)
        for i in range(k):                                                 # never plumb: it wanders along the concrete
            z -= L / k * rng.uniform(0.7, 1.1)
            go = 0.7 * go + rng.uniform(-0.35, 0.35)
            s += go * L / k
            q = self.wa + self.wd * s + self.wo * 0.006
            P.append(np.array((q[0], q[1], z)))
        return P

    def cells_of(self, mb, f0, at=None, r=0.0):
        """Faces from f0 on belong to the cell in which they stand; near the trunk (at, r) all to its own."""
        for i in range(f0, len(mb.faces)):
            p = np.mean([mb.co[v] for v in mb.faces[i]], axis=0)
            mb.where[i] = tuple(at[:2]) if at is not None and np.hypot(p[0] - at[0], p[1] - at[1]) < r else (float(p[0]), float(p[1]))

    def write_tree(self, T, t, mats, sp, wood, share, over=(0.62, 0.62, 0.66), droop=0.4, rich=False, rmin=None):
        import pl_trees as PT
        import tree_grow as G
        n = len(T.sp)
        for lod, mb in enumerate(self.L):
            f0 = len(mb.faces)
            mb.what = "l"
            out = G.Put(mb, tuple(t["at"]))
            if lod == 1 and getattr(T, "runners", None):                    # roots that run over the ground only near: with few rings they are planks that stick out of the slope
                T.r = np.array(T.r)
                T.r[T.runners] = 0.0
            T.wood(out, lod, mats.bark, rmin=rmin or (0.012 if rich else 0.020, 0.024, 0.05), ring=(1.5 if rich else 2.6, 3.6, 5.0, 9.0), sides=SIDES[lod] if lod < 2 else None, budget=wood[lod], mat_young=mats.young)
            if T.films and lod < 2:
                f1 = len(mb.faces)
                mb.what = "m"
                T._films(mb, out, f0, lod, mats, PT.cells())
                for i in range(f1, len(mb.faces)):
                    mb.cols[i] = [(0.85, 1.0, 1.0, q[3]) for q in mb.cols[i]]
                mb.what = "l"
            low, high = [], []                                             # high up one picture of a whole bough with leaves of true size stands for several sprays; a spray blown up to a bough read as one giant leaf
            for q in T.sp:
                (low if lod == 0 and (q["near"] or q["p"][2] + t["at"][2] < self.floor(q["p"] + t["at"]) + 3.4) else high).append(q)
            for q in sorted(low, key=lambda q: not q["near"]):
                if q["near"] and mats.boxes and q["size"] < 1.4:
                    G.leaf_spray(out, q, mats.boxes, mats.leaf, q.get("lay") or mats.lay, mats.bark)
                else:
                    G.spray_card(out, PT.cells()[q["cell"]], q, mats.leaf, 1, 1, droop=droop, fold=0.16)
            if lod == 0:
                for q in high[::3]:                                        # and single sprays that stick out of the heads
                    G.spray_card(out, PT.cells()[q["cell"]], dict(q, size=min(q["size"], 1.30), p=q["p"] + q["d"] * 0.12), mats.leaf, 1, 1, droop=droop, fold=0.16)
            mid = np.array([l[0] for l in t["lobes"]]) if t.get("lobes") else None
            for q, k, c in (G.cluster(high, max(3, int(len(high) * share[lod]))) if high else ()):
                o = c - (mid[int(np.argmin(np.linalg.norm(mid - c, axis=1)))] if mid is not None else np.array((0, 0, c[2] - 0.3)))
                B.bough_card(out, sp, q, c, float(np.clip(over[lod] * math.sqrt(k), 0.80, (1.30, 1.50, 1.75)[lod])), o, nu=(2, 1, 1)[lod], nv=(2, 2, 1)[lod])
            for i in range(f0, len(mb.faces)):
                if mb.mats[i] in (PT.BARK, PT.SKIN):
                    mb.part[i] = "w"
            self.cells_of(mb, f0, t["at"], 1.0)

    def all_trees(self):
        import pl_trees as PT
        tot = 0
        for t in self.trees:
            T, n = self.grow(t)
            tot += n
            rich = self.way(t["at"]) < 6 or t["de"] < 2.5
            self.write_tree(T, t, PT.mats(t["c"]["sp"], B.TREE), t["c"]["sp"], (1250 if rich else 800, 340, 80), (0.24, 0.17, 0.16), droop=t["c"]["droop"], rich=rich)
        print("mound: %d trees, %d sprays, %d roots over the wall" % (len(self.trees), tot, len(self.over)))
        for key, P, r in self.over:
            for lod, mb in enumerate(self.L):
                mb.at = tuple(float(v) for v in P[0][:2])
                B.wall_root(mb, key, P, r, lod, (self.wo[0], self.wo[1], 0.0))
        self.over = []

    def edge_trees(self):
        """The slender trunks of the wood edge (records edge_*): bare up to the crowns, a few long branches to the light, a last tuft at their tips."""
        import pl_trees as PT
        import tree_grow as G
        for id_, r in self.rec.items():
            if not id_.startswith("edge"):
                continue
            rng = random.Random("edge:" + id_)
            x, y = r["pos"]
            o, _ = self.outward((x, y))
            wall = id_.startswith("edge_1")
            H, r0 = r["height"], r["trunk_radius"] / 1.1
            sp = rng.choice(("shii", "zelkova", "oak"))
            c = CROWN[sp]
            T = G.Tree(c["bark"], rng, young="smooth", young_r=0.016)
            d = unit(np.array((o[0] * 0.10, o[1] * 0.10, 1)))
            tr = T.limb(0, d, H, order=0, step=0.35, trop=(o[0] * 0.02, o[1] * 0.02, 0.03), wob=0.06, kink=0.09, kink_every=0.9)
            for k, hh in enumerate((rng.uniform(0.9, 1.4), rng.uniform(1.7, 2.6), rng.uniform(2.8, 3.6)) if wall else (rng.uniform(1.5, 2.1), rng.uniform(2.3, 2.9), rng.uniform(3.1, 4.0))):
                st = min(tr, key=lambda i: abs(T.p[i][2] - hh))
                b = math.atan2(o[1], o[0]) + rng.uniform(-1.2, 1.2)
                L = rng.uniform(0.9, 1.9)
                ids = T.limb(st, G.polar(b, rng.uniform(0.15, 0.5)), L, order=1, step=0.16, trop=(0, 0, -0.35), wob=0.16, kink=0.3, kink_every=0.35, branch=k + 1)
                T.limb(ids[len(ids) // 2], G.polar(b + rng.choice((-1, 1)) * 0.9, 0.2), L * 0.5, order=2, step=0.14, trop=(0, 0, -0.2), wob=0.2, kink=0.3, kink_every=0.3, branch=k + 1)
                if rng.random() < 0.65:
                    for j in range(3):
                        q = ids[-1 - j * 2]
                        T.spray(rng.choice(c["cells"]), T.p[q], T.dir(q) + G.rand_unit(rng) * 0.5, Z, rng.uniform(1.0, 1.3), k + 1)
            for k in range(26):                                            # the thin top that reaches for the light between the big crowns
                q = tr[int(len(tr) * rng.uniform(0.62, 0.999))]
                dd = unit(G.rand_unit(rng) + np.array((o[0], o[1], 0.2)) * 0.7)
                T.spray(rng.choice(c["cells"]), T.p[q] + dd * rng.uniform(0.1, 0.7), dd, Z, rng.uniform(1.3, 1.8), 5 + k % 5)
            t = dict(at=np.array((x, y, r["ground_y"])), o=o, rng=rng)
            self.roots(T, t, r0 * 0.9)
            T.radii(tip=0.0035, root=r0)
            self.over = []
            self.write_tree(T, t, PT.mats(c["sp"], B.TREE), c["sp"], (1500, 420, 90), (0.4, 0.35, 0.25), droop=0.45, rich=not wall, rmin=(0.0045, 0.008, 0.03))      # their bare limbs carry the last tufts

    # ---- bamboo
    def culm(self, key, x, y, H, r0, az, lean, arch, age, first=0.5, amount=1.0, rich=False, top=1.0):
        g = self.g(x, y)[0]
        c = B.Culm(key, (x, y, g), H, r0, az, lean, arch, age)
        if any(self.in_way(p) for p in c.P) or any(self.NM.math.hypot(p[0] - self.M.shrine.x, p[1] - self.M.shrine.y) < 2.6 and p[2] < 9.5 for p in c.P):
            return None
        for lod, mb in enumerate(self.L):
            mb.what = "l"
            B.culm_wood(mb, c, lod, rich=rich, top=top)
            if rich:
                B.culm_foot(mb, c, lod)
            if age < 4:
                B.culm_leaves(mb, c, lod, first=first, amount=amount, rich=False, lite=not rich, keep=lambda p: not self.in_way(p))
            else:
                B.bare_branches(mb, c, lod, n=6)
        return c

    def bamboo(self):
        rng = random.Random("mound:bamboo")
        self.feet, n = [], 0
        trunks = [(t["at"][:2], t["r0"]) for t in self.trees]
        for v in (v for v in self.items if v["kind"] == "bamboo"):
            x, y = v["xy"]
            H, R = float(v["height"]), float(v["radius"])
            want = int(round(9 + 2.2 * (R - 1.5) / 0.5 * 0.8))
            for i in range(want * 25):
                a, r = rng.uniform(0, 6.28), R * 0.98 * rng.random() ** 0.62      # thicker in the middle, single ones outside
                p = (x + math.cos(a) * r, y + math.sin(a) * r)
                if not self.free(p, 1.25) or not self.inside(p, 0.22) or any(math.hypot(p[0] - q[0], p[1] - q[1]) < 0.24 for q in self.feet) or any(math.hypot(p[0] - q[0], p[1] - q[1]) < s + 0.15 for q, s in trunks):
                    continue
                o, de = self.outward(p)
                dead = rng.random() < 0.12
                lean = rng.uniform(0.28, 0.62) if rng.random() < 0.10 else rng.uniform(0.005, 0.10)
                az = math.atan2(o[1], o[0]) + rng.uniform(-1.0, 1.0) if de < 3 or lean > 0.2 else rng.uniform(0, 6.28)
                h = H * rng.uniform(0.74, 1.0) * (0.75 if dead else 1.0)
                age = 4 if dead else rng.choices((0, 1, 2, 3), (18, 32, 32, 14))[0]
                c = self.culm("%s:%d" % (v["id"], i), p[0], p[1], h, rng.uniform(0.024, 0.052) * (0.6 + 0.4 * h / 9), az, lean, rng.uniform(0.6, 1.5) if not dead else 0.15, age, first=rng.uniform(0.38, 0.55),
                              rich=self.seen(p) < 2.8, top=rng.uniform(0.5, 0.95) if dead else 1.0)
                if c is None:
                    continue
                self.feet.append(p)
                n += 1
                if sum(1 for q in self.feet if math.hypot(q[0] - x, q[1] - y) < R) >= want:
                    break
            for k in range(3):                                             # what lies and stands between them
                a, r = rng.uniform(0, 6.28), R * math.sqrt(rng.random())
                p = (x + math.cos(a) * r, y + math.sin(a) * r)
                if self.free(p, 1.0) and self.inside(p):
                    z, nn = self.g(*p)
                    for lod in (0, 1):
                        self.L[lod].what = "f"
                        B.stump(self.L[lod], "%s:s%d" % (v["id"], k), (p[0], p[1], z), lod)
            for k in range(5):
                a, r = rng.uniform(0, 6.28), R * math.sqrt(rng.random())
                p = (x + math.cos(a) * r, y + math.sin(a) * r)
                if self.free(p, 1.0) and self.inside(p):
                    z, nn = self.g(*p)
                    self.L[0].what = "f"
                    B.sheath(self.L[0], "%s:h%d" % (v["id"], k), (p[0], p[1], z + 0.02), nn, 0)
            for k in range(rng.choice((1, 1, 2, 3))):
                self.lying("%s:lie%d" % (v["id"], k), (x, y), R)
        # the stand at the west edge and the culm that snow has laid across the hollow (nature_mound.EDGE)
        e = self.NM.EDGE[0]
        p = np.array(e["at"])
        o, _ = self.outward(p)
        along, k = np.array((-o[1], o[0])), 0
        for i in range(400):
            q = p + along * rng.uniform(-1.25, 1.25) * e["half"] - o * rng.uniform(0.35, 1.5)
            if k >= e["stand"] or not self.inside(q, 0.3) or any(math.hypot(q[0] - f[0], q[1] - f[1]) < 0.24 for f in self.feet):
                continue
            if self.culm("west:%d" % i, q[0], q[1], rng.uniform(7.0, 9.0), rng.uniform(0.028, 0.046), math.atan2(o[1], o[0]) + rng.uniform(-0.9, 0.9), rng.uniform(0.01, 0.08), rng.uniform(0.7, 1.3), 4 if k == 3 else rng.choice((0, 1, 1, 2, 2, 3)),
                         first=rng.uniform(0.50, 0.60), rich=self.seen(q) < 4.0):
                self.feet.append(tuple(q))
                k += 1
                n += 1
        p0, p1 = (np.array(v) for v in e["culm"])
        self.arch("west:arch", p0, p1)
        print("mound: bamboo, %d culms" % n)

    def arch(self, key, p0, p1):
        """A living culm bent over by snow: rises at p0, its tip hangs at p1."""
        c = B.Culm(key, (p0[0], p0[1], self.g(*p0)[0]), 6.4, 0.036, math.atan2(p1[1] - p0[1], p1[0] - p0[0]), 0.20, 1.75, 2)
        for lod, mb in enumerate(self.L):
            mb.what = "l"
            B.culm_wood(mb, c, lod, rich=True)
            B.culm_leaves(mb, c, lod, first=0.55, amount=0.8)

    def lying(self, key, at, R):
        """A fallen culm: follows the ground, one end a hand up on the others."""
        rng = random.Random("lying:" + key)
        a = rng.uniform(0, 6.28)
        d = np.array((math.cos(a), math.sin(a)))
        L = rng.uniform(3.0, 5.5)
        p = np.array(at) - d * L * 0.5 + np.array((-d[1], d[0])) * rng.uniform(-0.6, 0.6) * R
        r0, lift = rng.uniform(0.026, 0.042), rng.uniform(0.05, 0.5)
        for lod, n in ((0, 15), (1, 6), (2, 3)):
            pts = [p + d * L * i / n for i in range(n + 1)]
            if not all(self.free(q, 1.4) and self.inside(q, 0.3) for q in pts):
                return
            P = np.array([(q[0], q[1], self.g(*q)[0] + r0 + lift * (i / n) ** 2) for i, q in enumerate(pts)])
            for _ in range(2):                                             # stiff: it bridges the hollows
                P[1:-1, 2] = np.maximum(P[1:-1, 2], 0.5 * (P[:-2, 2] + P[2:, 2]))
            mb = self.L[lod]
            mb.at, mb.what = tuple(P[n // 2][:2]), "w"
            col = [(0.8, 1.0, 1.0, PC.phase(1, 1))] * (n + 1)
            B.strip_tube(mb, P, [r0 * (1 - 0.55 * i / n) for i in range(n + 1)], (5, 4, 3)[lod], 4 if rng.random() < 0.8 or lod else 4, [i * L / n / 0.27 / 4 for i in range(n + 1)], col)

    # ---- understorey: what closes the wood between knee and crown
    def saplings(self):
        """Young trees and bushes 1.4 to 4.5 m high. A skirt behind the open edge and behind the wall, screens across the inside (from the way one looks 5 to 8 m into the wood, not through it at the houses),
        walls of leaves beside the steps. Not in the culms of the west foot: there one looks into the bamboo, and black stands behind it."""
        import pl_trees as PT
        M, sd, sf, perp = self.M, self.sd, self.sf, self.perp
        rng = random.Random("mound:saplings")
        self.young, n = [], 0
        trunks = [(t["at"][:2], t["r0"]) for t in self.trees]
        mats = {k: PT.mats(k, B.TREE) for k in ("shii", "oak", "cam", "zel")}

        def put(p, H, R, gap, way=1.9, reach=None, low=0.22, dim=0.95):
            nonlocal n
            p = (float(p[0]), float(p[1]))
            if not self.free(p, way) or not self.inside(p, 0.45) or self.way(p) < 0.35 * R + 0.4 or any(math.hypot(p[0] - q[0], p[1] - q[1]) < gap + 0.25 * r for q, r in self.young) \
                    or any(math.hypot(p[0] - q[0], p[1] - q[1]) < r + 0.25 for q, r in trunks):
                return False
            n += 1
            o, de = self.outward(p)
            sp = rng.choices(("shii", "oak", "cam", "zel"), (40, 28, 20, 12))[0]
            cells = CROWN[{"cam": "camphor", "zel": "zelkova"}.get(sp, sp)]["cells"]
            at = self.g.at(p[0], p[1], -0.02)
            s = B.Sapling("m%d" % n, at, H, R, cells, o, (0.45 if de < 2.5 else 0.10) * R if reach is None else reach, low, near=lambda q: self.way(q) < 2.3 and q[2] - self.floor(q) < 2.6)
            for q in s.t.sp:                                               # at most a handful leaf by leaf
                if q["near"] and rng.random() > 0.35:
                    q["near"] = False
            for lod, mb in enumerate(self.L):
                mb.what = "u"
                f0 = len(mb.faces)
                s.write(mb, lod, mats[sp], dim)
                for i in range(f0, len(mb.faces)):
                    if mb.mats[i] == PT.BARK:                              # the stems
                        mb.part[i] = "w"
            self.young.append((p, R))
            return True
        # beside the steps and the platform: close, tall, the first things one sees
        for sg, t0, t1 in ((1, 3.4, 5.9), (-1, 3.4, 5.8)):                  # the ground falls away beside the steps: what stands there must be tall to reach the eye of somebody on them
            for k in range(90):
                q = sf + sd * rng.uniform(t0, t1) + perp * sg * rng.uniform(2.15, 4.6)
                up = M.h_top_stairs * min(1.0, max(0.0, float((q - sf) @ sd) / M.stair_run)) - self.g(q[0], q[1])[0]
                put(q, max(1.9, min(6.4, up + rng.uniform(1.0, 2.3))), rng.uniform(0.85, 1.20), 0.70, 2.0, 0.15, 0.08)
        for x, H, R in ((21.9, 4.3, 1.45), (23.3, 5.0, 1.70), (25.0, 4.5, 1.60), (26.6, 5.2, 1.70), (28.2, 4.6, 1.55)):       # their crowns lean over the fence into the light of the lower lantern
            put((x - 0.45, 84.43 + (x - 22.0) * 0.928 + 0.50), H, R, 0.30, 1.6, 1.0, 0.40, 1.0)
        for k in range(120):                                               # the edge of the wood behind the fence, right of the lantern: leaves from the ground up
            q = sf + perp * rng.uniform(2.4, 9.5) + sd * rng.uniform(1.0, 9.0)
            if 0.45 < M.d_edge(tuple(q)) < 2.6:
                put(q, rng.uniform(2.2, 4.2), rng.uniform(0.90, 1.30), 0.95, 2.0, None, 0.06)
        def stand(p):
            return sum(1 for q in self.feet if math.hypot(q[0] - p[0], q[1] - p[1]) < 1.1)
        west = lambda p: math.hypot(p[0] + 15.6, p[1] - 65.8)               # noqa: E731
        xs, ys = [p[0] for p in M.outline], [p[1] for p in M.outline]
        box = lambda: (rng.uniform(min(xs), max(xs)), rng.uniform(min(ys), max(ys)))      # noqa: E731
        for _ in range(9000):                                              # the skirt of the open sides
            p = box()
            if not self.NL.inside(p, M.outline):
                continue
            e = M.d_edge(p)
            if not 0.7 < e < 3.4 or M.d_wall(p) < 0.9 or west(p) < 4.6 or stand(p) > 3:
                continue
            put(p, rng.uniform(1.5, 2.6) + 0.35 * e, rng.uniform(0.85, 1.25), 1.30, low=0.12)
        s = 1.2
        while s < self.wallL - 1.2:                                        # over the wall: seen from 5 m lower, so they stand a step behind the coping
            put(self.wa + self.wd * s - self.wo * rng.uniform(1.0, 2.1), rng.uniform(1.4, 2.7), rng.uniform(0.80, 1.20), 0.95, low=0.10)
            s += rng.uniform(1.0, 1.9)
        mem = (M.memorial.x, M.memorial.y)
        for _ in range(900):                                               # the memorial stands in a green room: whoever is there must not look out between the trunks at the sky over the houses
            a, r = rng.uniform(0, 6.28), rng.uniform(3.6, 9.0)
            p = (mem[0] + math.cos(a) * r, mem[1] + math.sin(a) * r)
            u = min(1.0, max(0.0, ((p[0] - mem[0]) * 6.0 + (p[1] - mem[1]) * 6.2) / 74.4))      # the open strip from the stone towards the shrine: from there one comes and looks
            if stand(p) < 4 and west(p) > 4.6 and math.hypot(p[0] - mem[0] - 6.0 * u, p[1] - mem[1] - 6.2 * u) > 2.3:
                put(p, rng.uniform(2.6, 4.0) + 0.28 * (r - 3.6), rng.uniform(1.0, 1.45), 1.05, 2.0, low=0.12)
        for _ in range(9000):                                              # inside
            p = box()
            if not self.NL.inside(p, M.outline) or min(M.d_edge(p), M.d_wall(p)) < 2.4 or west(p) < 5.2 or stand(p) > 1 or self.way(p) < 2.6:
                continue
            put(p, rng.uniform(2.0, 4.4), rng.uniform(0.90, 1.45), 1.75 if self.way(p) < 9 else 1.55, low=0.16)
        print("mound: %d saplings" % n)

    # ---- undergrowth and floor
    def spot(self, rng, way=1.0, near=None, tries=60, bamboo=None):
        M = self.M
        xs, ys = [p[0] for p in M.outline], [p[1] for p in M.outline]
        for _ in range(tries):
            if near is not None:
                a, r = rng.uniform(0, 6.28), near[1] * math.sqrt(rng.random())
                p = (near[0][0] + math.cos(a) * r, near[0][1] + math.sin(a) * r)
            else:
                p = (rng.uniform(min(xs), max(xs)), rng.uniform(min(ys), max(ys)))
            if self.free(p, way) and (bamboo is None or all(math.hypot(p[0] - q[0], p[1] - q[1]) > bamboo for q in self.feet)):
                return p
        return None

    def plant(self, f, key, p, S, dim=0.8, away=True, z=None, full=None, **k):
        """One small plant in all levels. Leaf by leaf only where a player passes (3 m); elsewhere the near mesh has its middle form. Far from every way and edge its away mesh is left out."""
        q = np.array((p[0], p[1], self.g(p[0], p[1])[0] if z is None else z))
        self.n += 1
        w = self.seen(p)
        n0 = len(self.L[0].faces)
        n = self.g(p[0], p[1])[1] if z is None else (0, 0, 1)
        for lod, mb in enumerate(self.L):
            if lod == 2 and not away:
                continue
            mb.what, mb.who = "u", self.number(self.tag, key, self.n)
            form = lod + 1 if lod else int(not (w < (2.0 if f is B.aoki else 2.6) if full is None else full))      # forms of a plant: 0 leaf by leaf, 1 large leaves, 2, 3
            f(mb, "%s:%s:%d" % (self.tag, key, self.n), q, n=n, S=S, lod=form, dim=dim, **(dict(k, fine=w < 1.3) if f in (B.aoki, B.yatsude) else k))
            mb.who = 0
        self.kinds[f.__name__] = self.kinds.get(f.__name__, 0) + 2 * (len(self.L[0].faces) - n0)

    def sasa_at(self, rng, p, S, dim, away, share=0.0):
        """One clump: leaf by leaf beside the ways, elsewhere pictures (share = how many of those are built all the same); from eye height nobody can tell them in a stand."""
        self.n += 1
        z, n = self.g(p[0], p[1])
        q = np.array((p[0], p[1], z))
        own = self.seen(p) < 2.0 or rng.random() < share
        n0 = len(self.L[0].faces)
        for lod, mb in enumerate(self.L):
            if lod == 2 and not away:
                continue
            mb.what, mb.who = "u", self.number(self.tag, "s", self.n)
            B.sasa(mb, "%s:s%d" % (self.tag, self.n), q, n=n, S=S, lod=lod + 1 if lod else int(not own), dim=dim, num=4)
            mb.who = 0
        k = "sasa leaf by leaf" if own else "sasa"
        self.kinds[k] = self.kinds.get(k, 0) + 2 * (len(self.L[0].faces) - n0)

    def low(self, rng, p, dim=0.9):
        """What stands between the culms and stands and closes the floor: jano-hige in carpets, seedlings of the trees. Only near and middle."""
        self.n += 1
        z, n = self.g(p[0], p[1])
        u, S = rng.random(), rng.uniform(0.8, 1.25)
        for lod in (0, 1):
            mb = self.L[lod]
            mb.what, mb.who = "u", self.number(self.tag, "low", self.n)
            f = B.ryu if u < 0.62 else B.seedling
            f(mb, "%s:l%d" % (self.tag, self.n), (p[0], p[1], z), n, S=S * (0.20 if f is B.ryu else 0.34), lod=int(self.seen(p) > 3.5) if lod == 0 else 2, dim=dim)
            mb.who = 0

    def tally(self, name):
        """Near triangles of the plants by kind, for the budget."""
        import collections
        c = collections.Counter()
        for f, p in zip(self.L[0].faces, self.L[0].part):
            c[p] += len(f) - 2
        print("mound: near triangles after %s by part %s, plants %s" % (name, dict(c), {k: v for k, v in sorted(self.kinds.items(), key=lambda q: -q[1])}), flush=True)

    def undergrowth(self):
        rng = random.Random("mound:undergrowth")
        M, self.n, self.tag = self.M, 0, "u"
        sd, sf, perp = self.sd, self.sf, self.perp
        for v in self.items:                                               # the shrubs of the layout: aoki and yatsude, waist to head high
            if v["kind"] != "shrub":
                continue
            H, R = float(v["height"]), float(v["radius"])
            for k in range(4 + int(R > 1.3)):
                a = 2.4 * k + rng.uniform(-0.5, 0.5)
                r = 0 if k == 0 else R * rng.uniform(0.35, 0.62)
                p = (v["xy"][0] + math.cos(a) * r, v["xy"][1] + math.sin(a) * r)
                if self.inside(p, 0.2):
                    self.plant(B.yatsude if (k + len(v["id"])) % 3 == 1 else B.aoki, v["id"], p, H * (1.0 if k == 0 else rng.uniform(0.6, 0.85)), 0.95)
        far = lambda p: min(M.d_edge(p), M.d_wall(p)) < 3.5 or self.way(p) < 5      # noqa: E731
        for k in range(58):                                                # dwarf bamboo in stands with an edge, never under the tall bamboo
            c = self.spot(rng, 1.4, bamboo=1.2)
            if c is None:
                continue
            R = rng.uniform(1.0, 2.0)
            for _ in range(int(5.6 * R * R)):
                q = self.spot(rng, 1.2, (c, R), tries=6, bamboo=0.45)
                if q:
                    e = 1 - math.hypot(q[0] - c[0], q[1] - c[1]) / R
                    self.sasa_at(rng, q, rng.uniform(0.45, 0.66) + 0.24 * e, 0.9, far(q))
        for k in range(146):                                               # aoki and yatsude in groups of two or three
            c = self.spot(rng, 1.45, bamboo=0.4)
            for j in range(rng.choice((1, 2, 3)) if c else 0):
                q = c if j == 0 else self.spot(rng, 1.45, (c, 0.9), tries=8, bamboo=0.3)
                if q:
                    self.plant(B.aoki if rng.random() < 0.68 else B.yatsude, "u", q, rng.uniform(0.7, 1.55), 0.92, far(q))
        for _ in range(120):                                               # ferns in families
            c = self.spot(rng, 1.2, bamboo=0.3)
            for j in range(rng.randint(2, 4) if c else 0):
                q = c if j == 0 else self.spot(rng, 1.15, (c, 0.8), tries=8, bamboo=0.2)
                if q:
                    self.plant(B.fern, "f", q, rng.uniform(0.36, 0.66), 0.92, far(q))
        for k in range(170):                                               # carpets of jano-hige and seedlings, also in the bamboo
            c = self.spot(rng, 1.05)
            R = rng.uniform(0.4, 1.0)
            for _ in range(rng.randint(3, 9) if c else 0):
                q = self.spot(rng, 1.0, (c, R), tries=5, bamboo=0.10)
                if q:
                    self.low(rng, q)
        for _ in range(900):                                               # the floor of the west foot, beside the pavement
            q = (-15.6 + rng.uniform(-5.5, 5.5), 65.8 + rng.uniform(-5.5, 5.5))
            if self.inside(q, 0.15) and self.free(q, 1.2) and math.hypot(q[0] + 15.6, q[1] - 65.8) < 5.5 and math.sin(q[0] * 1.7) * math.sin(q[1] * 1.9 + 1) > -0.35 and rng.random() < 0.42:
                self.low(rng, q, 1.0)
        # the foot of the open slopes: closed up to the knee, with bare places
        xs, ys = [p[0] for p in M.outline], [p[1] for p in M.outline]
        ph = random.Random("nature:mound:foot").uniform(0, 6)
        west = lambda p: math.hypot(p[0] + 15.6, p[1] - 65.8)               # noqa: E731
        for _ in range(int(6.5 * (max(xs) - min(xs)) * (max(ys) - min(ys)))):
            p = (rng.uniform(min(xs), max(xs)), rng.uniform(min(ys), max(ys)))
            if not self.free(p, 1.6) or M.d_wall(p) < 1.2:
                continue
            e = M.d_edge(p)
            w = west(p) < 5.5                                              # the slope under the bamboo at the west foot, the first of the mound one meets on the street: closed higher up
            if not 0.30 < e < (7.5 if w else 6.0) or rng.random() < (e - (4.0 if w else 2.5)) / 4.0 or math.sin(p[0] * 0.9 + ph) * math.sin(p[1] * 0.8 + 2 * ph) > (0.75 if w else 0.42):
                continue
            u = rng.random()
            if u < (0.07 if w else 0.035):
                self.plant(B.aoki if rng.random() < 0.7 else B.yatsude, "e", p, rng.uniform(0.8, 1.4), 0.98)
            elif u < 0.13:
                self.plant(B.fern, "e", p, rng.uniform(0.40, 0.65), 0.98, e < 3)
            elif all(math.hypot(p[0] - q[0], p[1] - q[1]) > 0.16 for q in self.feet):
                self.sasa_at(rng, p, rng.uniform(0.50, 0.86) if not w else rng.uniform(0.42, 0.95), 1.0, e < 3)

    def ivy(self, key, s, width, deep, shoots, size=1.0):
        """Ivy that comes out of the wood, over the coping and down the wall: grown shoot by shoot with the climbers of the herbs family."""
        import pl_herbs as PH
        top = self.M.wall_top(tuple(float(v) for v in (self.wa + self.wd * s - self.wo * 0.6)))
        v = PH.Climber("mound:" + key, "ivy", W=width + 1.2, H=top)
        g = v.g
        for i in range(shoots):
            q = max(-0.5, min(0.5, g.gauss(0, 0.24))) * width
            f = 1 - 0.7 * abs(q) / (0.5 * width)
            v.strand((q, g.uniform(0.10, 0.45), top + g.uniform(0.01, 0.07)), (g.gauss(0, 0.35), -1.0, 0.12), deep * f * g.uniform(0.50, 1.08) + 0.35, 0, g.uniform(0.002, 0.004), size, 0.30, 0.04, up_tip=0.10)
        v.dark(max(3, int(width * deep * 5)), s=(0.8, 1.15))
        v.far(max(4, int(width * deep * 7)))
        o = self.wa + self.wd * s
        R = np.array([[self.wd[0], self.wd[1], 0], [-self.wo[0], -self.wo[1], 0], [0, 0, 1.0]])      # its x along the wall, its -y out to the road
        if np.linalg.det(R) < 0:
            R[0] *= -1
        for lod, mb in enumerate(self.L):
            t = self.NL.MB()
            lim = int(width * deep * (190, 95, 20)[lod]) + 40
            PH.fit(t, v, lod, lim)
            if lod == 2 and not t.faces:
                continue
            P = np.array(t.co) @ R + np.array((o[0], o[1], 0))
            t.co = [tuple(p) for p in P.tolist()]
            t.lnor = [None if n is None else tuple((np.array(n) @ R).tolist()) if isinstance(n[0], (int, float)) else [tuple(x) for x in (np.array(n) @ R).tolist()] for n in t.lnor]
            mb.at, mb.what = (float(o[0] - self.wo[0] * 0.3), float(o[1] - self.wo[1] * 0.3)), "l"
            mb.extend(t)

    def wall_edge(self):
        """The upper edge of the wall as the road sees it: bushes, dwarf bamboo and ferns lean over, ivy in tongues, bare coping between them, roots, four windmill palms."""
        M, L = self.M, self.wallL
        rng, self.n, self.tag = random.Random("mound:walledge"), 0, "w"
        s = 1.4
        while s < L - 1.4:
            p = self.wa + self.wd * s - self.wo * rng.uniform(0.50, 1.0)
            if self.free(p, 1.6):
                u = rng.random()
                if u < 0.40:
                    self.plant(B.aoki if rng.random() < 0.7 else B.yatsude, "w", p, rng.uniform(0.7, 1.4), 1.0, full=False)
                elif u < 0.80:
                    for _ in range(rng.randint(3, 5)):
                        q = p + self.wd * rng.uniform(-0.6, 0.6) + self.wo * rng.uniform(-0.2, 0.15)
                        if self.free(q, 1.6) and M.d_wall(tuple(q)) > 0.38:
                            self.sasa_at(rng, q, rng.uniform(0.45, 0.8), 1.0, True)
                else:
                    for _ in range(2):
                        q = self.wa + self.wd * (s + rng.uniform(-0.4, 0.4)) - self.wo * rng.uniform(0.40, 0.6)
                        self.plant(B.fern, "w", q, rng.uniform(0.40, 0.60), 1.0, face=math.atan2(self.wo[1], self.wo[0]), spread=3.6)
            s += rng.uniform(0.6, 1.3)
        for f, H in ((0.17, 3.6), (0.46, 4.6), (0.52, 3.0), (0.83, 4.0)):
            p = self.wa + self.wd * L * f - self.wo * rng.uniform(1.4, 2.0)
            if self.free(p, 2.2):
                z = self.g(*p)[0]
                for lod, mb in enumerate(self.L):
                    mb.what = "u"
                    B.palm(mb, "p%.2f" % f, (p[0], p[1], z), H, lod)

    def all_ivy(self):
        """Tongues of ivy over the coping, bare concrete between them, and the two curtains of nature_mound.py."""
        M, L = self.M, self.wallL
        rng = random.Random("mound:ivy")
        pq = float((np.array(M.m["retaining_wall"]["plaque"]) - self.wa) @ self.wd)
        s, k = 1.0, 0
        while s < L - 1.0:
            w = rng.uniform(0.7, 1.5)
            if rng.random() < 0.55 and abs(s - pq) > 1.1 and M.wall_top(tuple(float(v) for v in (self.wa + self.wd * s - self.wo * 0.6))) > 1.0 and all(abs(s - c[0]) > c[1] / 2 + 0.3 for c in self.NM.CURTAINS):
                self.ivy("t%d" % k, s, w, rng.uniform(0.35, 0.90), int(5 * w) + 2)
                k += 1
            s += w * rng.uniform(0.9, 1.5)
        for i, (sm, width, deep) in enumerate(self.NM.CURTAINS):
            self.ivy("c%d" % i, sm, width, deep, int(width * 9))

    def steps_edge(self):
        """Both sides of the steps, the place where every player stands: a bank of ferns, dwarf bamboo, aoki and yatsude that leans over the cheek walls, so that neither the stones nor the bare soil in the
        light of the lanterns show; ferns out of the joints of the dry stone wall; ferns before the stone under the upper lantern."""
        M, sd, sf, perp = self.M, self.sd, self.sf, self.perp
        rng, self.n, self.tag = random.Random("mound:steps"), 0, "c"
        cheek = 0.97
        face = math.atan2(-sd[1], -sd[0])
        for sg in (-1, 1):
            for k in range(26 if sg > 0 else 6):
                t = rng.uniform(0.2, 3.5) if sg > 0 else rng.uniform(2.6, 3.5)
                c = sf + sd * t + perp * sg * (cheek + rng.uniform(0.03, 0.10))
                hh = M.h_top_stairs / M.stair_run * t - 0.1
                z = 0.0 if rng.random() < 0.62 or hh < 0.5 else rng.uniform(0.25, hh)
                S = rng.uniform(0.20, 0.42)
                a = math.atan2(perp[1] * sg, perp[0] * sg)
                if z > 0 or rng.random() < 0.6:
                    self.plant(B.fern, "c", c, S, 0.95, z=z, num=rng.randint(4, 6), face=a, spread=2.6, hang=0.25 if z > 0 else 0.0)
                else:
                    self.plant(B.sasa, "c", c + perp * sg * 0.12, S * 1.2, 0.95, z=z, num=3)
            for k in range(18):
                lat = rng.uniform(cheek + 0.1, 2.6)
                c = sf + sd * (3.46 - rng.uniform(0.0, 0.05)) + perp * sg * lat
                top = M.height(tuple(float(v) for v in (c + sd * 0.16)))
                z = 0.0 if k % 3 == 0 else rng.uniform(0.3, max(0.35, top))
                self.plant(B.fern, "j", c, rng.uniform(0.24, 0.50), 0.95, z=z, num=rng.randint(4, 6), face=face, spread=2.4, hang=0.35 if z > 0 else 0.0)
            # the bank: rows by distance from the steps, low in front, waist to head high behind; first the large leaves that reach over the rail
            done = []
            for t, lat, f, S in ((3.72, 1.40, B.yatsude, 1.05), (4.22, 1.60, B.yatsude, 1.35), (4.72, 1.38, B.aoki, 1.05), (5.12, 1.72, B.yatsude, 1.40), (5.62, 2.05, B.aoki, 1.45), (4.55, 2.05, B.yatsude, 1.75), (3.85, 1.95, B.aoki, 1.60)) if sg > 0 else \
                    ((3.80, 1.50, B.aoki, 1.00), (4.15, 1.95, B.yatsude, 1.45), (5.45, 1.85, B.yatsude, 1.25)):
                q = sf + sd * t + perp * sg * lat
                self.plant(f, "rail", q, S, 1.0)
                done.append(q)
            if sg > 0:                                                         # this side is out of the light of the upper lantern: it must be as full as the other or it reads as a hole
                for t, lat, f, S in ((3.45, 1.32, B.yatsude, 1.20), (4.00, 1.34, B.yatsude, 1.15), (4.48, 1.26, B.yatsude, 1.05), (4.92, 1.34, B.yatsude, 1.15), (3.60, 1.68, B.yatsude, 2.30), (4.85, 1.85, B.yatsude, 2.10),
                                     (4.25, 1.95, B.yatsude, 2.70), (4.30, 2.45, B.aoki, 3.00), (3.60, 2.35, B.yatsude, 3.40), (5.45, 1.62, B.aoki, 1.25), (5.75, 2.35, B.yatsude, 1.90), (5.10, 2.60, B.aoki, 2.60)):
                    self.plant(f, "rail2", sf + sd * t + perp * lat, S, 1.0)
                    done.append(sf + sd * t + perp * lat)
                for k in range(12):                                            # their stems stand in ferns, and the bare earth behind the cheek wall is closed
                    self.plant(B.fern, "rail2", sf + sd * (3.5 + 0.155 * k + rng.uniform(-0.05, 0.05)) + perp * rng.uniform(1.13, 1.30), rng.uniform(0.30, 0.44), 1.0)
            for lat0, lat1, n, gap in ((1.16, 1.50, 22, 0.24), (1.50, 2.20, 26, 0.40), (2.10, 3.40, 26, 0.55)):
                for _ in range(n * 6):
                    if n == 0:
                        break
                    q = sf + sd * rng.uniform(3.55, M.stair_run + 1.6) + perp * sg * rng.uniform(lat0, lat1)
                    if not self.free(q, 1.12) or not self.inside(q, 0.05) or any(math.hypot(q[0] - d[0], q[1] - d[1]) < gap for d in done):
                        continue
                    if sg < 0 and abs(float((q - sf) @ sd) - 4.75) < 0.42 and lat0 < 1.6:      # the stone of the lantern: its own ferns below
                        continue
                    n -= 1
                    done.append(q)
                    u = rng.random()
                    if lat0 < 1.4:
                        self.plant(B.fern, "b", q, rng.uniform(0.32, 0.50), 1.0) if u < 0.50 else self.sasa_at(rng, q, rng.uniform(0.36, 0.50), 1.0, True) if u < 0.72 else \
                            self.plant(B.yatsude if u < 0.86 else B.aoki, "b", q, rng.uniform(0.85, 1.25), 1.0)
                    elif lat0 < 2:
                        self.plant(B.aoki, "b", q, rng.uniform(0.80, 1.25), 1.0) if u < 0.42 else self.plant(B.yatsude, "b", q, rng.uniform(1.1, 1.6), 1.0) if u < 0.66 else self.plant(B.fern, "b", q, rng.uniform(0.50, 0.70), 1.0) if u < 0.82 else self.sasa_at(rng, q, rng.uniform(0.55, 0.75), 1.0, True)
                    else:
                        self.plant(B.aoki if u < 0.58 else B.yatsude, "b", q, rng.uniform(1.3, 2.0), 1.0)
        # right of the steps behind the fence, in the light of the lower lantern: large leaves from the ground to over the rail, ferns before them; behind them the wood may be black
        lat, k = 2.75, 0
        while lat < 12.5:
            q = sf + sd * rng.uniform(3.75, 4.35) + perp * lat
            if self.inside(q, 0.30) and all(np.hypot(*(t["at"][:2] - q)) > t["r0"] + 0.35 for t in self.trees):
                self.plant(B.yatsude if k % 3 == 1 else B.aoki, "fence", q, rng.uniform(1.25, 1.95), 1.0, full=lat < 4.5)
            q = sf + sd * rng.uniform(3.30, 3.60) + perp * (lat + rng.uniform(0.2, 0.5))
            if self.inside(q, 0.12):
                self.plant(B.fern, "fence", q, rng.uniform(0.45, 0.70), 1.0, full=lat < 4.5) if rng.random() < 0.7 else self.sasa_at(rng, q, rng.uniform(0.55, 0.75), 1.0, True)
            lat, k = lat + rng.uniform(0.50, 0.85), k + 1
        c = sf + sd * 4.75 - perp * 1.40
        for lat, out, hh in self.NM.LAMP_FERNS:
            self.plant(B.fern, "lamp", c + perp * lat - sd * out, hh, 0.8, num=5)

    def ground(self):
        """What lies: leaves under and between everything, thick where they gather, twigs, fallen limbs, half-sunk stones."""
        import tree_grow as G
        import pl_trees as PT
        rng = random.Random("mound:floor")
        M, g, L0 = self.M, self.g, self.L[0]
        stones = []
        perp, sd, sf = self.perp, self.sd, self.sf
        for k in range(26):
            if k < 9:
                p = sf + sd * rng.uniform(0.2, M.stair_run + 0.8) + perp * rng.choice((-1, 1)) * rng.uniform(1.05, 1.7)
                if not self.NL.inside(tuple(float(v) for v in p), M.outline):
                    continue
                r = rng.uniform(0.07, 0.15)
            else:
                p = self.spot(rng, 1.6)
                if p is None:
                    continue
                r = rng.uniform(0.12, 0.30)
                if math.hypot(p[0] + 15.6, p[1] - 65.8) < 7:                 # on the slope at the west foot, in the sun, a grey stone is a white ball between the culms
                    continue
            h = r * rng.uniform(0.40, 0.60)
            a, b, lump = r, r * rng.uniform(0.6, 0.95), self.NL.lump_fn(rng, 0.20, 4)
            for lod, mb in enumerate(self.L[:1 if r < 0.2 else 2]):            # pale balls on the slope from afar: they end early and sit deep
                mb.at, mb.what = (float(p[0]), float(p[1])), "s"
                self.NL.blob(mb, (p[0], p[1], g(*p)[0] - h * 0.32), a, b, h, "IW_Nature_Stone", sub=1, lump=lump, uv_scale=0.7)
            stones.append((p, r))

        def leaves(p, S, near, lift=0.0, kind=None):
            if not self.free(p, 0.9):
                return
            bam = any(math.hypot(p[0] - q[0], p[1] - q[1]) < 1.5 for q in self.feet)
            kind = kind or ("litter_bamboo" if rng.random() < (0.85 if bam else 0.10) else "litter_broad")
            if kind == "litter_bamboo" and self.way(p) < 6:                 # pale straw: in the light of a lantern it lay like lace on the dark floor
                kind = "litter_broad"
            dim = 0.95 if kind != "litter_bamboo" else 0.5
            k = "l%d" % len(L0.faces)
            L0.what = "f"
            B.litter(L0, k, p, g, S, 0 if near else 1, kind, dim=dim, curl=4 if near else 0, lift=lift)
            if S > 0.42 and rng.random() < 0.6:
                self.L[1].what = "f"
                B.litter(self.L[1], k, p, g, S * 1.25, 1, kind, dim=dim, curl=0, lift=lift)
        for p, r in stones:
            for _ in range(2):
                a = rng.uniform(0, 6.28)
                leaves((p[0] + math.cos(a) * r * 1.2, p[1] + math.sin(a) * r * 1.2), rng.uniform(0.3, 0.45), self.way(p) < 4, 0.02)
        for t in self.trees:
            for _ in range(5):
                a = rng.uniform(0, 6.28)
                r = t["r0"] * 1.3 + rng.uniform(0.1, 0.6)
                leaves((t["at"][0] + math.cos(a) * r, t["at"][1] + math.sin(a) * r), rng.uniform(0.4, 0.6), self.way(t["at"]) < 5, 0.02)
        for _ in range(1350):
            p = self.spot(rng, 0.9)
            if p:
                w = self.way(p)
                leaves(p, rng.uniform(0.38, 0.62), w < 2.5)
        for _ in range(420):                                               # thicker along the way: here the eye is 1.5 m over it
            a = rng.random()
            p = tuple(sf + sd * rng.uniform(0.0, M.stair_run + 6) + perp * rng.choice((-1, 1)) * rng.uniform(0.95, 4.0)) if a < 0.55 else \
                (M.memorial.x + rng.uniform(-4, 4), M.memorial.y + rng.uniform(-4, 4)) if a < 0.8 else (M.shrine.x + rng.uniform(-6, 6), M.shrine.y + rng.uniform(-6, 6))
            leaves(p, rng.uniform(0.34, 0.55), True)
        for p in self.feet:                                                # the floor of the bamboo: nothing but its own leaves
            for _ in range(2):
                a, r = rng.uniform(0, 6.28), rng.uniform(0.1, 0.8)
                leaves((p[0] + math.cos(a) * r, p[1] + math.sin(a) * r), rng.uniform(0.42, 0.62), self.way(p) < 3, kind="litter_bamboo")
        for _ in range(620):
            p = self.spot(rng, 1.0)
            if p:
                L0.what = "f"
                B.flat(L0, "t%d" % len(L0.faces), p, g, rng.uniform(0.35, 0.8), "sticks", 0.9 if self.way(p) > 6 else 0.25, 0.022)
        # leaves in the corners of the steps
        n = max(6, int(round(M.h_top_stairs / 0.2)))
        rise, run = M.h_top_stairs / n, M.stair_run / n
        for i in range(n):
            for sg in (-1, 1):
                if rng.random() < 0.7:
                    c = sf + sd * (run * (i + 0.72)) + perp * sg * rng.uniform(0.50, 0.62)
                    z = rise * (i + 1)
                    for lod in (0, 1):
                        self.L[lod].what = "f"
                        B.litter(self.L[lod], "step%d%d" % (i, sg), tuple(c), lambda x, y, z=z: (z, (0, 0, 1.0)), rng.uniform(0.18, 0.28), 1, "litter_broad", dim=0.95, curl=0, lift=0.002)
        # fallen limbs: one for every 40 m2, bark gone in places
        for k in range(30):
            p = self.spot(rng, 1.6)
            if p is None:
                continue
            T = G.Tree("camphor", rng, root=(0, 0, 0.0), young="smooth", young_r=0.02)
            a, L = rng.uniform(0, 6.28), rng.uniform(1.0, 2.8)
            q, pts, m = np.array(p), [], 7
            z0 = g(*p)[0]
            r0 = rng.uniform(0.018, 0.045)
            for i in range(m):
                a += rng.uniform(-0.25, 0.25)
                q = q + np.array((math.cos(a), math.sin(a))) * L / m
                if not self.free(q, 1.3) or not self.inside(q):
                    break
                pts.append(np.array((q[0] - p[0], q[1] - p[1], g(*q)[0] - z0 + r0 * 0.6 + rng.uniform(0, 0.03))))
            if len(pts) < 4:
                continue
            ids = T.path(0, pts, order=1)
            for j in (2, 3):
                b = a + rng.choice((-1, 1)) * rng.uniform(0.6, 1.1)
                T.limb(ids[j], G.polar(b, rng.uniform(0.0, 0.5)), rng.uniform(0.3, 0.8), order=2, step=0.12, trop=(0, 0, -0.3), wob=0.15, kink=0.3, kink_every=0.25)
            T.radii(tip=0.005, root=r0)
            t = dict(at=np.array((p[0], p[1], z0)))
            for lod in (0, 1):
                mb = self.L[lod]
                f0 = len(mb.faces)
                mb.what = "w"
                T.wood(G.Put(mb, tuple(t["at"])), lod, PT.BARK, rmin=(0.004, 0.012, 1), budget=(260, 60, 0)[lod])
                self.cells_of(mb, f0, t["at"], 4.0)

    # ---- cuts, light, cells
    def cuts(self):
        """Way, sky window and hollows of nature_mound.py, on every level."""
        NM, M = self.NM, self.M
        for lod, mb in enumerate(self.L):
            n = [len(mb.faces)]
            cut(mb, NM.sky_window, 0, M)
            n.append(len(mb.faces))
            top = {}                                                       # the hollow is one of boughs: what stands on the ground below it and ends under 1.3 m stays
            for i, w in enumerate(mb.own):
                if w:
                    z = [mb.co[v][2] for v in mb.faces[i]]
                    a = top.get(w)
                    top[w] = (min(z), max(z)) if a is None else (min(a[0], min(z)), max(a[1], max(z)))
            cut(mb, NM.wood_edge, M, spare={w for w, (a, b) in top.items() if b - a < 1.4})
            n.append(len(mb.faces))
            self.gate_view(mb)
            n.append(len(mb.faces))
            out = set()
            for i, f in enumerate(mb.faces):                               # nothing hangs into the way at the height of a walker
                if mb.part[i] not in "lu":
                    continue
                c = np.mean([mb.co[v] for v in f], axis=0)
                if M.path_dist((c[0], c[1])) < 0.85 and 0.45 < c[2] - NM.way_ground(M, c[0], c[1]) < 2.4:
                    out.add(i)
            out = whole(mb, out, 0.6)
            mb.only([i for i in range(len(mb.faces)) if i not in out])
            n.append(len(mb.faces))
            self.lamp_room(mb)
            n.append(len(mb.faces))
            lod or self.tally("cuts")
            print("mound level %d: sky window %d faces, hollows %d, view of the gate %d, way %d, lamps %d" % (lod, n[0] - n[1], n[1] - n[2], n[2] - n[3], n[3] - n[4], n[4] - n[5]))
        self.orphans()
        self.lonely()
        self.log("cuts")

    def lamp_room(self, mb):
        """No bough within reach of a lamp head: a leaf half a metre from a street lamp burns out to lime green (and the men who look after the lamps cut them free). A lamp that throws its light
        to one side has a longer room there. Votive lanterns keep their ferns: only what would touch the box goes."""
        co = [np.mean([mb.co[v] for v in f], axis=0) for f in mb.faces]
        c = np.array(co)
        dead = np.zeros(len(c), bool)
        rag = 0.14 * np.sin(6.1 * c[:, 0] + 4.0 * c[:, 2]) + 0.12 * np.sin(7.7 * c[:, 1] - 5.0 * c[:, 2])
        thin = np.array([p in "lu" for p in mb.part])
        for b in self.lay["buildings"]:                                    # nor do boughs hang before the walls of the houses beside the mound: what the cuts leave there floats before a lit wall
            a = math.radians(b["facing"])
            q = c[:, :2] - np.array(b["center"])
            if np.abs(q).max(1).min() > 9:
                continue
            u, w = np.abs(q @ np.array((math.cos(a), -math.sin(a)))), np.abs(q @ np.array((math.sin(a), math.cos(a))))
            dead |= (u < b["size"][0] / 2 + 0.45 + rag) & (w < b["size"][1] / 2 + 0.45 + rag) & (c[:, 2] < b["height"] + 0.5 + rag)
        q = c[:, :2] - self.sf
        t, lat = q @ self.sd, q @ self.perp
        dead |= thin & (t > -4) & (t < 3.2 + rag) & (lat < 1.1 + rag) & (lat > -5) & (c[:, 2] < 6.2 + 2 * rag)      # the foot of the steps, before the house
        for l in self.lay["lamps"]:
            h = np.array((l["pos"][0], l["pos"][2], l["pos"][1]), float)
            d = c - h
            r = np.linalg.norm(d, axis=1)
            if r.min() > 6:
                continue
            if l["kind"] == "votive":
                dead |= thin & (r + rag < 0.42)
                continue
            room = np.full(len(c), LAMP_ROOM)
            t = l.get("throw")
            if t:
                a, e = math.radians(t["to"]), math.radians(t["down"])
                room = room + 1.5 * np.clip((d @ np.array((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), -math.sin(e)))) / np.maximum(r, 1e-3), 0, 1)
            dead |= (r + rag < room) & (thin | (r < 1.2))
        o = (c[:, :2] - self.wa) @ self.wo                                 # what lies does not come out of the face of the wall
        s = (c[:, :2] - self.wa) @ self.wd
        dead |= np.array([p in "fs" for p in mb.part]) & (o > -0.35) & (o < 1.0) & (s > 0) & (s < self.wallL) & (c[:, 2] < np.array([self.M.wall_top(tuple(float(v) for v in p[:2] - self.wo * 0.6)) if -0.35 < a < 1.0 else 0 for p, a in zip(c, o)]) - 0.15)
        out = whole(mb, set(np.nonzero(dead)[0].tolist()), 0.6)
        mb.only([i for i in range(len(c)) if i not in out])

    def lonely(self):
        """A single picture of leaves with neither wood nor two other pictures near it is a green scrap in the sky."""
        from scipy.spatial import cKDTree
        for lod, mb in enumerate(self.L):
            c = np.array([np.mean([mb.co[v] for v in f], axis=0) for f in mb.faces])
            wood = np.array([i for i, p in enumerate(mb.part) if p == "w"])
            leaf = np.array([i for i, p in enumerate(mb.part) if p == "l"])
            first = np.array([min(mb.faces[i]) for i in leaf])
            reach = (0.75, 1.10, 1.50)[lod]
            P = np.concatenate([c[wood]] + [np.array([mb.co[mb.faces[i][k % len(mb.faces[i])]] for i in wood]) for k in range(4)])
            d, _ = cKDTree(P).query(c[leaf], distance_upper_bound=reach)
            near = cKDTree(c[leaf]).query_ball_point(c[leaf], reach)
            dead = {int(leaf[j]) for j in range(len(leaf)) if not np.isfinite(d[j]) and len({int(first[k]) // 6 for k in near[j]}) < 4}
            dead = whole(mb, dead)
            print("mound level %d: %d faces of lonely pictures" % (lod, len(dead)))
            mb.only([i for i in range(len(mb.faces)) if i not in dead])

    def orphans(self):
        """After the cuts: what is no longer joined to the ground, a trunk or the wall falls (a bough hung in the air before the house beside the steps). Joined = a chain of boxes of 0.3 m with something
        in them. The coarser levels lose what hangs at the same places."""
        from mathutils.kdtree import KDTree
        n0 = [len(mb.faces) for mb in self.L]
        lost = None
        for lod, mb in enumerate(self.L):
            v = (0.30, 0.45, 0.70)[lod]
            box, of = {}, []
            for f in mb.faces:
                q = np.array([mb.co[i] for i in f])
                m = max(1, int(np.ceil(max(np.linalg.norm(q - q[0], axis=1)) / (0.8 * v))))
                pts = [q[0] + (q[i] - q[0]) * a / m + (q[j] - q[0]) * b / m for i, j in ((k, k + 1) for k in range(1, len(q) - 1)) for a in range(m + 1) for b in range(m + 1 - a)]
                ks = {tuple(k) for k in np.floor(np.array(pts) / v).astype(int).tolist()}
                of.append(next(iter(ks)))
                first = None
                for k in ks:
                    r = _root(box, k) if k in box else box.setdefault(k, k)
                    first = r if first is None else first
                    box[_root(box, k)] = _root(box, first)
            for k in list(box):
                for dx, dy, dz in _HALF:
                    o = (k[0] + dx, k[1] + dy, k[2] + dz)
                    if o in box:
                        a, b = _root(box, k), _root(box, o)
                        if a != b:
                            box[a] = b
            held, size = set(), {}
            for i, f in enumerate(mb.faces):
                r = _root(box, of[i])
                size[r] = size.get(r, 0) + 1
                if r not in held:
                    p = np.min([mb.co[j] for j in f], axis=0)
                    if p[2] < self.g(p[0], p[1])[0] + 0.45:
                        held.add(r)
            hang = [i for i in range(len(mb.faces)) if _root(box, of[i]) not in held]
            if lod == 0:
                c = [np.mean([mb.co[j] for j in mb.faces[i]], axis=0) for i in hang]
                lost = KDTree(max(1, len(c)))
                for i, p in enumerate(c or [np.array((0, 0, -99.0))]):
                    lost.insert(p, i)
                lost.balance()
                keep = KDTree(len(mb.faces))
                gone = set(hang)
                for i, f in enumerate(mb.faces):
                    if i not in gone:
                        keep.insert(np.mean([mb.co[j] for j in f], axis=0), i)
                keep.balance()
                for r, k in sorted(((r, k) for r, k in size.items() if r not in held), key=lambda t: -t[1])[:8]:
                    print("mound: %d faces hang free about %s" % (k, np.round((np.array(r) + 0.5) * v, 1)))
            else:
                gone = set(hang)
                for i, f in enumerate(mb.faces):
                    p = np.mean([mb.co[j] for j in f], axis=0)
                    if i not in gone and lost.find(p)[2] < 0.35 and keep.find(p)[2] > 0.6:
                        gone.add(i)
            mb.only([i for i in range(len(mb.faces)) if i not in gone])
        print("mound: boughs that hung free", [a - len(mb.faces) for a, mb in zip(n0, self.L)])

    def gate_view(self, mb):
        """Nothing hangs between the torii and somebody who stands before the steps or climbs them (sky_window of nature_mound.py thins only what is behind it): the opening from the threshold to a metre
        over the lintel, with a ragged edge. Leaves and thin twigs go."""
        M, sf, sd, perp = self.M, self.sf, self.sd, self.perp
        T = float((np.array(M.stair_top) - sf) @ sd)
        z0, z1 = M.h_top_stairs - 0.2, M.h_top_stairs + 4.3
        eyes = [(-b, 0.0 + 1.56, x) for b in (4.0, 2.6, 1.4) for x in (-0.6, 0.0, 0.6)] + [(b, M.h_top_stairs * b / T + 1.56, x) for b in (0.8, 1.9, 3.0) for x in (-0.3, 0.3)]
        ids = [i for i in range(len(mb.faces)) if mb.part[i] in "lu"]
        c = np.array([np.mean([mb.co[v] for v in mb.faces[i]], axis=0) for i in ids])
        rel = c[:, :2] - sf
        t, lat = rel @ sd, rel @ perp
        rag = 0.16 * np.sin(5.1 * c[:, 0] + 3.0 * c[:, 2]) + 0.12 * np.sin(8.3 * c[:, 1] - 4.0 * c[:, 2])
        dead = np.zeros(len(ids), bool)
        for te, ze, xe in eyes:
            ok = (t > te + 0.4) & (t < T + 0.3)
            f = (T - te) / np.maximum(t - te, 0.2)
            X, H = xe + (lat - xe) * f, ze + (c[:, 2] - ze) * f
            dead |= ok & (np.abs(X) < 1.75 + rag * f.clip(1, 3)) & (H > z0) & (H < z1 + rag)
        gone = whole(mb, {ids[i] for i in np.nonzero(dead)[0]}, 0.6)
        mb.only([i for i in range(len(mb.faces)) if i not in gone])

    def light(self):
        """Crowns: how much sky a leaf has within 3.6 m. Undergrowth: only its neighbours within 1.3 m; that crowns stand over it is already in the light probes, and dark twice was a black hole
        beside the lanterns."""
        fog = B.Fog([self.L[0]], voxel=0.40)
        fog.apply(self.L, reach=3.6, floor=0.20, bend=0.45, grid=0.40, sel=lambda mb: [i for i, p in enumerate(mb.part) if p not in "um"])
        fog = B.Fog([self.L[0]], voxel=0.22)
        fog.apply(self.L, reach=1.3, floor=0.16, bend=0.35, grid=0.22, power=0.62, sel=lambda mb: [i for i, p in enumerate(mb.part) if p == "u"])
        # beside the steps the lanterns shine into the plants from the front, not from the sky: there the leaves open up, or the bank is a black hole beside a lit stair
        a, b = np.append(self.sf - self.sd * 0.5, 1.2), np.append(self.sf + self.sd * (self.M.stair_run + 1.2), self.M.h_top_stairs + 1.2)
        for mb in self.L:
            co = np.array(mb.co)
            u = np.clip((co - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
            side = np.clip(((co[:, :2] - self.sf) @ self.perp - 0.8) / 0.6, 0, 1)      # the right side has no lantern of its own above
            e = 1 - (0.65 + 0.17 * side) * np.clip((11.0 - np.linalg.norm(co - (a + u[:, None] * (b - a)), axis=1)) / 5.0, 0, 1)
            for i, p in enumerate(mb.part):
                if p in "lu" and min(e[v] for v in mb.faces[i]) < 1 and not isinstance(mb.cols[i][0], (int, float)):
                    mb.cols[i] = [(float(c[0] ** e[v]), c[1], c[2], c[3]) for c, v in zip(mb.cols[i], mb.faces[i])]
        self.log("light")

    def cells(self):
        """{(ix, iy): [mesh per level]}; a cell with next to nothing in it goes to its neighbour."""
        key = lambda p: (int(math.floor(p[0] / CELL)), int(math.floor(p[1] / CELL)))      # noqa: E731
        count = {}
        for f, w in zip(self.L[0].faces, self.L[0].where):
            count[key(w)] = count.get(key(w), 0) + len(f) - 2
        big = {k for k, n in count.items() if n > 1200}
        self.move = {}
        for mb in self.L:
            for w in mb.where:
                k = key(w)
                if k not in big and k not in self.move:
                    self.move[k] = min(big, key=lambda b: (b[0] - k[0]) ** 2 + (b[1] - k[1]) ** 2)
        out = {k: [] for k in sorted(big)}
        for mb in self.L:
            part = {k: [] for k in out}
            for i, w in enumerate(mb.where):
                k = key(w)
                part[self.move.get(k, k)].append(i)
            for k, ids in part.items():
                m, new = self.NL.MB(), {}
                for i in ids:
                    f = []
                    for v in mb.faces[i]:
                        if v not in new:
                            new[v] = len(m.co)
                            m.co.append(mb.co[v])
                        f.append(new[v])
                    ln = mb.lnor[i]
                    if mb.part[i] == "w" and ln is not None:                # a root in a tight bend folds a face: it takes the light of its own side
                        q = [mb.co[v] for v in mb.faces[i]]
                        a = np.cross(np.subtract(q[1], q[0]), np.subtract(q[-1], q[0])) + (np.cross(np.subtract(q[2], q[1]), np.subtract(q[3], q[1])) if len(q) > 3 else 0)
                        if np.dot(a, np.mean(ln, axis=0) if not isinstance(ln[0], (int, float)) else ln) <= 0:
                            ln = tuple(unit(a))
                    m.face(f, mb.uvs[i], mb.mats[i], ln, mb.cols[i])
                out[k].append(m)
        return out

    def build(self):
        M = self.M
        self.sd, self.sf = np.array(M.stair_dir), np.array(M.stairs_from)
        self.perp = np.array((self.sd[1], -self.sd[0]))
        self.plan()
        self.stage("trees", self.all_trees)
        self.stage("edge", self.edge_trees)
        self.stage("bamboo", self.bamboo, ("feet",))
        self.stage("saplings", self.saplings, ("young",))
        self.stage("undergrowth", self.undergrowth)
        self.stage("wall", self.wall_edge)
        self.stage("ivy", self.all_ivy)
        self.stage("steps", self.steps_edge)
        self.stage("floor", self.ground)
        self.cuts()
        self.light()
        return self.cells()


def chunks(lay, dry=False):
    import wlib
    import pl_herbs  # noqa: F401  (materials: a step that comes out of the cache does not import them)
    import pl_trees  # noqa: F401
    w = Wood(lay)
    cells = w.build()
    tris = [m.tris() for m in w.L]
    print("cells %d, triangles near / mid / away %s, near per cell %d to %d" % (len(cells), tris, min(c[0].tris() for c in cells.values()), max(c[0].tris() for c in cells.values())))
    entry = {"tris": sum(tris), "lod_tris": tris, "lod_metres": METRES, "cells": len(cells), "fbx": "Assets/Iwatsuki/Art/World/Nature_MoundTrees.fbx",
             "moved": {v["id"]: list(v["xy"]) for v in w.items if math.hypot(v["xy"][0] - v["pos"][0], v["xy"][1] - v["pos"][1]) > 0.01}}
    if dry:
        return {"Nature_MoundTrees": entry}
    wlib.reset_scene()
    obs = []
    for (ix, iy), ms in cells.items():
        for name, m in zip(LEVELS, ms):
            if m.faces:
                obs.append(m.to_object("Nature_MoundTrees_c%02d_%02d_%s" % (ix + 10, iy, name)))
    path = wlib.export_fbx(os.path.join(wlib.WORLD_DIR, "Nature_MoundTrees.fbx"), obs)
    print("%s %.1f MB, %d meshes" % (path, os.path.getsize(path) / 1e6, len(obs)))
    return {"Nature_MoundTrees": entry}


if __name__ == "__main__":
    import wlib
    e = chunks(wlib.load_layout(), "--dry" in sys.argv)
    if "--dry" not in sys.argv:
        PC.write_kit("mound", {}, B.KINDS, e)
