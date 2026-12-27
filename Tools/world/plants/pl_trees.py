"""pl_trees.py - family T: the trees of the street, the plaza and the gardens (Design/AssetQuality/plants/BRIEF.md, orders/trees.md). Species after research/trees_shrubs.md chapters 1 to 5.

Every species is a function <species>(rng, ...) -> Plan: a grown tree_grow.Tree, its materials and how it is written into the four levels; it is grown once and the same in every level.
Other families: pl_trees.species("camphor", rng, H=9) gives such a Plan; plan.emit(mb, lod, at=(x, y, z), yaw=.., scale=..) puts it into any mesh (the mound does this).

Build: /home/user/bpyvenv/bin/python Tools/world/plants/build.py --family trees [--only Tree_StreetTree,...]        pictures: tex_trees.py, tex_trees_leaf.py
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np  # noqa: E402

import atlas as A  # noqa: E402
import pl_common as PC  # noqa: E402
import tex_trees_leaf as TL  # noqa: E402
import tree_grow as G  # noqa: E402
from tree_grow import polar, rand_unit, unit  # noqa: E402

FAMILY = "trees"
LEAFSET, BARKSET = "TreeLeaf", "TreeBark"

# one atlas, four leaf surfaces. Matt street leaves; wax leaves (camphor, oaks, osmanthus, persimmon); willow with its pale underside and long swing; bark pictures twice (rough, half gloss)
MATT = PC.leaf_material("IW_Plant_TreeLeaf", LEAFSET, trans=0.80, gloss=0.22, bump=1.0, sway=0.045, flutter=0.012, under=0.35, under_tint=(0.43, 0.56, 0.26), dust=0.03, variation=0.45, inside=0.28, facet=0.55)
WAX = PC.leaf_material("IW_Plant_TreeLeafWax", LEAFSET, trans=0.50, gloss=0.34, bump=1.0, sway=0.035, flutter=0.008, under=0.55, under_tint=(0.42, 0.50, 0.28), dust=0.04, variation=0.55, inside=0.25, facet=0.55)
WILLOW = PC.leaf_material("IW_Plant_TreeLeafWillow", LEAFSET, trans=0.95, gloss=0.24, bump=1.0, sway=0.11, flutter=0.016, under=0.5, under_tint=(0.50, 0.60, 0.34), dust=0.02, variation=0.5, inside=0.60, facet=0.45)
CRAPE = PC.leaf_material("IW_Plant_TreeLeafCrape", LEAFSET, trans=0.90, trans_tint=(1.0, 0.94, 0.90), gloss=0.24, bump=1.0, sway=0.05, flutter=0.012, under=0.15, under_tint=(0.50, 0.55, 0.34), dust=0.02,
                         variation=0.22, inside=0.42, facet=0.45)
BARK = PC.plain_material("IW_Plant_TreeBark", (0.80, 0.80, 0.80), PC.tex_path(BARKSET), PC.tex_path(BARKSET, "Normal"), smooth=0.10, bump=1.0)
SKIN = PC.plain_material("IW_Plant_TreeSkin", (0.84, 0.84, 0.84), PC.tex_path(BARKSET), PC.tex_path(BARKSET, "Normal"), smooth=0.30, bump=0.8)

Z = np.array((0.0, 0.0, 1.0))
_cells = None


def cells():
    global _cells
    if _cells is None:
        _cells = A.load_cells(LEAFSET)
    return _cells


def mats(sp, leaf=MATT, bark=BARK):
    return G.Mats(bark, leaf, None, TL.leaf_boxes(sp, cells()), sp)


class Plan:
    """A grown tree and how it is written into the levels."""

    def __init__(self, tree, m, extra=None, light=None, **emit):
        """light: other values for pl_common.openness; dim in it = what the levels keep of the measured openness (few wide strips shade each other less than many thin ones)."""
        self.t, self.m, self.extra, self.arg = tree, m, extra, emit
        self.dim = (light or {}).pop("dim", None)
        self.light = {"bend": 0.7, "reach": 2.0, **(light or {})}

    def emit(self, mb, lod, at=None, yaw=0.0, scale=1.0, **over):
        a = {**self.arg, **over}
        if self.extra:
            n = mb.tris()
            self.extra(G.Put(mb, at, yaw, scale), lod)
            if "total" in a:
                a["total"] = [q - (mb.tris() - n) for q in a["total"]]
        self.t.emit(mb, lod, self.m, cells(), at=at, yaw=yaw, scale=scale, **a)


# ---------------------------------------------------------------- shared parts

PAVED = [False]                                                                    # set while a tree in a grate is grown: its roots stay inside the opening


def feet(t, r, n, rng, reach=2.6, wide=0.46, high=1.0):
    """The foot: n roots of unequal length and height that leave the trunk as ribs, run out 2 to 5 trunk radii and dive into the ground, hollows between them; the trunk itself hardly widens (no bell)."""
    for i in t.chains()[0]:
        z = t.p[i][2]
        if z < 2.6 * r:
            t.r[i] *= 1 + 0.16 * (1 - max(0.0, z) / (2.6 * r)) ** 2
    az0, out = rng.uniform(0, 6.28), []
    for k in range(n):
        big = k % 3 == 0
        L = r * reach * (rng.uniform(1.3, 1.9) if big else rng.uniform(0.70, 1.2))
        out.append((az0 + (k + rng.uniform(-0.32, 0.32)) * 2 * math.pi / n, min(L, 0.42) if PAVED[0] else L, r * wide * (rng.uniform(1.0, 1.3) if big else rng.uniform(0.62, 0.95)), r * high * (rng.uniform(1.7, 2.6) if big else rng.uniform(0.8, 1.6))))
    t.ribs(r, out)


def mat_round(rng, r, moss=5, litter=6, reach=1.0):
    """What lies round an old foot that nobody sweeps: moss on the trodden earth between the roots, fallen leaves further out. Flat pieces, levels 0 and 1."""
    todo = []
    for k in range(moss + litter):
        a = k * 2.4 + rng.uniform(-0.3, 0.3)
        m = k < moss
        d = r * rng.uniform(1.15, 1.7) + (0.0 if m else rng.uniform(0.15, 0.75) * reach)
        todo.append(("moss" if m else "litter", math.cos(a) * d, math.sin(a) * d, rng.uniform(0.17, 0.27) if m else rng.uniform(0.18, 0.24), rng.uniform(0, 6.28), 0.008 + 0.0016 * k))

    def f(mb, lod):
        if lod > 1:
            return
        for k, (cell, x, y, w, q, z) in enumerate(todo):
            c = cells()[cell]
            x0, y0, x1, y1 = c.window
            P_ = [(x + w * (u * math.cos(q) - v * math.sin(q)), y + w * (u * math.sin(q) + v * math.cos(q)), z) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            mb.face([mb.v(p) for p in P_], [c.uv(*o) for o in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], MATT, [(0.0, 0.0, 1.0)] * 4, [(1.0, 1.0, 1.0, PC.phase(k, 7))] * 4)
    return f


def crust(t, r, rng, moss=(), lichen=(), side=None):
    """Moss at the foot and lichen at eye height: moss, lichen = heights of the patches; most of them on the damp side."""
    side = rng.uniform(0, 6.28) if side is None else side
    for k, z in enumerate(moss):
        a = rng.uniform(0.85, 1.25)
        a *= 1.0 - 0.38 * min(1.0, z)                                              # it climbs from the foot: the higher, the smaller
        t.film("moss", z, side + (0.0 if k == 0 else rng.uniform(-0.55, 0.55) if z < 0.7 else rng.uniform(-1.5, 1.5)), min(0.44, 2.6 * r) * a, (0.36 if z > 0.25 else 0.40) * a)
    for z in lichen:
        a = rng.uniform(0.6, 1.0)
        t.film("lichen", z, side + rng.uniform(-2.2, 2.2), min(0.36, 2.2 * r) * a, 0.36 * a)


def grate_litter(mb, rng):
    """Leaves that the grate has caught: two pieces of the litter cell, flat, inside its 1.2 m."""
    c = cells()["litter"]
    for k in range(2):
        a, w = rng.uniform(0, 6.28), rng.uniform(0.17, 0.21)
        d = rng.uniform(0.25, 0.33)
        x, y = math.cos(a) * d, math.sin(a) * d
        q = rng.uniform(0, 6.28)
        P_ = [(x + w * (u * math.cos(q) - v * math.sin(q)), y + w * (u * math.sin(q) + v * math.cos(q)), 0.021 + 0.003 * k) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        x0, y0, x1, y1 = c.window
        mb.face([mb.v(p) for p in P_], [c.uv(*z) for z in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], MATT, [(0.0, 0.0, 1.0)] * 4, [(1.0, 1.0, 1.0, PC.phase(k, 5))] * 4)


def lowest(pts, n):
    """The n lowest places: what a player can come near to."""
    keep = {tuple(np.round(p, 4)) for p in sorted(pts, key=lambda p: p[2])[:n]}
    return lambda p: tuple(np.round(p, 4)) in keep


def dead_twigs(t, crown, n, rng, cells_=("twig_a", "twig_b"), size=1.0):
    """Grey twigs in the bare inside of the crown and a few that stand out of it."""
    ids = [i for i in range(1, len(t.p)) if t.order[i] >= 1 and t.kids and t.kids[i]] if t.r is not None else []
    if not ids:
        return
    P_ = np.array([t.p[i] for i in ids])
    d = crown.depth(P_)
    inside = [i for i, q in zip(ids, d) if q > 0.35] or ids
    edge = [i for i, q in zip(ids, d) if 0 < q < 0.25] or ids
    for k in range(n):
        i = rng.choice(inside if k % 3 else edge)
        o = unit(t.p[i] - crown.c.mean(0) + rand_unit(rng) * 0.4)
        t.spray(cells_[k % len(cells_)], t.p[i], unit(o + Z * rng.uniform(-0.5, 0.4) + rand_unit(rng) * 0.5), rand_unit(rng), rng.uniform(0.7, 1.1) * (1.0 if k % 3 else 1.3) * size, t.branch[i], small=True)


# ---------------------------------------------------------------- keyaki

def zelkova(rng, H=7.8, R=2.75, r0=0.140, fork=2.55, edge=3.15, stems=5, gap=0.235, n_near=85, size=(1.05, 1.4), limb_r=None, wood=(4300, 1500, 330, 70), roots=5, lift=0.30,
            low_lobes=1, inner=0.62):
    """Broom: short trunk, 3 to 5 steep stems out of one zone that turn upright and arch out late, flat two-rowed sprays that lie over each other like tiles, a vault underneath."""
    t = G.Tree("zelkova", rng, young="smooth", young_r=0.013)
    lean = polar(rng.uniform(0, 6.28), math.radians(88.5))
    tr = t.limb(0, lean, fork + 0.12, order=0, step=0.13, wob=0.05)
    lead = t.limb(tr[-1], (0.05, 0.02, 1), H * 0.22, order=0, step=0.14, wob=0.12)
    az0 = rng.uniform(0, 6.28)
    lobes = []
    starts = [tr[-4], tr[-3], tr[-2], tr[-1], lead[0], lead[1], lead[2], lead[3]]
    n_out = stems + 2
    b_ = 1
    for k in range(n_out):                                                         # steep limbs out of one zone; they lean out more and more and end near the outline: the vase
        az = az0 + (k * 3 % n_out + rng.uniform(-0.24, 0.24)) * 2 * math.pi / n_out
        up_ = k % 3 == 2                                                           # every third goes nearly straight up
        rr = R * (rng.uniform(0.26, 0.40) if up_ else rng.uniform(0.60, 0.80))
        q = R * rng.uniform(0.27, 0.36)
        zc = H - 0.24 - q * rng.uniform(0.9, 1.2) if up_ else H * rng.uniform(0.70, 0.84)
        c = np.array((math.cos(az) * rr, math.sin(az) * rr, zc))
        out_ = np.array((math.cos(az), math.sin(az), 0.0))
        m = t.reach(starts[k % len(starts)], c + out_ * q * 0.3, polar(az + rng.uniform(-0.2, 0.2), math.radians(rng.uniform(66, 76))), unit(out_ * (0.4 if up_ else 1.0) + Z * 0.55), order=1, branch=b_, step=0.15, pull=1.0, wob=0.035, kink=0.10)
        lobes.append((c, (q, q, q * rng.uniform(0.75, 0.95)), az))
        for j in range(2):                                                         # each limb forks twice into the same fan
            b_ += 1
            i = m[int(len(m) * (0.40 + 0.24 * j + rng.uniform(-0.05, 0.05)))]
            a2 = az + (1 if (j + k) % 2 else -1) * rng.uniform(0.35, 0.70)
            r2_ = min(R * 0.80, rr * rng.uniform(0.95, 1.25)) if not up_ else R * rng.uniform(0.45, 0.62)
            q = R * rng.uniform(0.21, 0.30)
            c = np.array((math.cos(a2) * r2_, math.sin(a2) * r2_, H * (rng.uniform(0.60, 0.72) if j == 0 and not up_ else rng.uniform(0.76, 0.87))))
            t.reach(i, c + polar(a2, 0) * q * 0.3, unit(t.dir(i) + polar(a2, 0.5) * 0.5), unit(polar(a2, 0) + Z * 0.35), order=1, branch=b_, step=0.14, pull=0.95, wob=0.04, kink=0.10)
            lobes.append((c, (q, q, q * 0.8), a2))
    for k in range(low_lobes):                                                     # small ones low at the edge, never over the whole round
        az = az0 + 0.4 + k * 6.28 / max(1, low_lobes) + rng.uniform(-0.4, 0.4)
        q = R * rng.uniform(0.17, 0.22)
        c = np.array((math.cos(az) * R * 0.52, math.sin(az) * R * 0.52, edge + q * 0.8 + rng.uniform(0.1, 0.5)))
        i = min((i for i in range(len(t.p)) if t.order[i] == 1), key=lambda i: np.linalg.norm(t.p[i] - c * (0.55, 0.55, 0.9)))
        t.reach(i, c, unit(polar(az, 0.7)), unit(polar(az, 0.1)), order=1, branch=b_ + k, step=0.13, pull=0.9, wob=0.04)
        lobes.append((c, (q * 1.2, q * 1.2, q * 0.7), az))
    crown = G.Crown([(c, q) for c, q, _ in lobes], zmin=edge - 0.15)
    pts = [p for p in crown.shell(rng, gap, inner=inner, under=0.55) if p[2] > edge - 0.1 + 0.26 * H * max(0.0, 1 - math.hypot(p[0], p[1]) / (0.72 * R))]      # the wedge between the limbs stays bare: one follows them to the outline
    t.fill(pts, step=0.13, kill=0.16, infl=1.4, order=2, keep=0.7, trop=(0, 0, 0.10))
    t.radii(tip=0.0021, root=r0)
    feet(t, r0, roots, rng)
    crust(t, r0, rng, moss=(0.10, 0.12, 0.34), lichen=(0.95, 1.45, 1.75) if H < 9 else (0.8, 1.3, 1.7, 2.2))
    dead_twigs(t, crown, 14, rng)
    t.sprays_on(pts, ["zel_a", "zel_b", "zel_c", "zel_d"], crown, size=size, out=0.40, light=0.10, faces=((0.45, -10, 16), (0.55, 46, 82)), near=lowest(pts, n_near))
    return Plan(t, mats("zel"), droop=0.55, wood=wood, flat_z=4.2, over=(1.0, 1.0, 0.80, 0.72))


# ---------------------------------------------------------------- hanamizuki

def dogwood(rng, H=5.35, R=1.95, r0=0.082, first=1.85, gap=0.150, n_near=110, size=(1.0, 1.3)):
    """One stem with a leader, limbs in opposite pairs that leave flat and turn up at their ends: storeys with air between them. Leaves folded and hanging, brown edges, fruit."""
    t = G.Tree("dogwood", rng, young="smooth", young_r=0.012)
    tr = t.limb(0, polar(rng.uniform(0, 6.28), math.radians(88)), H * 0.86, order=0, step=0.12, wob=0.10, kink=0.07, kink_every=0.5)
    zz = np.array([t.p[i][2] for i in tr])
    lobes, z, az = [], first, rng.uniform(0, 3.14)
    n = 0
    while z < H * 0.86:
        f = (z - first) / (H - first)
        ln = R * (0.98 if f < 0.35 else 1.0 - 0.72 * (f - 0.35) / 0.65) * (0.86 if n == 0 else 1.0)
        for s in (0, math.pi):
            if rng.random() < 0.04 and n:
                continue
            a = az + s + rng.uniform(-0.25, 0.25)
            l_ = ln * rng.uniform(0.80, 1.08)
            i = tr[int(np.argmin(abs(zz - z - rng.uniform(-0.05, 0.08))))]
            rise = l_ * rng.uniform(0.24, 0.40)
            out = np.array((math.cos(a), math.sin(a), 0.0))
            e = t.p[i] + out * l_ * 0.86 + Z * rise
            t.reach(i, e, unit(out + Z * rng.uniform(0.40, 0.62)), unit(out * 0.8 + Z * 0.5), order=1, branch=len(lobes) + 1, step=0.12, wob=0.05, kink=0.16, kink_every=0.35)
            c = t.p[i] + out * l_ * 0.60 + Z * (rise * 0.75 + 0.03)
            lobes.append((c, (l_ * 0.48, l_ * 0.48, 0.21 + 0.06 * rng.random())))
        az += math.pi / 2 + rng.uniform(-0.35, 0.35)
        z += rng.uniform(0.31, 0.44) * (1 - 0.25 * f)
        n += 1
    top = t.p[tr[-1]]
    lobes.append((top + Z * 0.02, (0.34, 0.34, 0.26)))
    crown = G.Crown(lobes, zmin=first + 0.02)
    pts = crown.shell(rng, gap, inner=0.5, under=0.75)
    t.fill(pts, step=0.11, kill=0.13, infl=1.1, order=2, keep=0.6, trop=(0, 0, 0.12))
    t.radii(tip=0.0022, root=r0)
    feet(t, r0, 5, rng)
    crust(t, r0, rng, moss=(0.08,), lichen=(0.7, 1.35))
    dead_twigs(t, crown, 10, rng)
    t.sprays_on(pts, ["dog_a", "dog_b", "dog_c", "dog_d"], crown, size=size, out=0.30, light=0.10, faces=((0.55, -10, 14), (0.45, 45, 80)), near=lowest(pts, n_near))
    return Plan(t, mats("dog"), droop=0.35, wood=(3900, 1400, 320, 60), flat_z=3.2, over=(1.0, 1.0, 0.80, 0.70), light=dict(reach=1.2, floor=0.10))


# ---------------------------------------------------------------- sarusuberi

def crape(rng, H=5.1, R=2.05, r0=0.050, stems=5, bloom=0.92, fists=3, shoot=(0.60, 1.05), n_near=40, single=False, knob=1.0, per=(9, 12), flower=1.75):
    """Several snaking stems with a skin like a cat's, a fist at each old cut, straight shoots of this year out of the fists, each ending in a panicle with buds, flowers and green capsules."""
    t = G.Tree("crape", rng, young="smooth", young_r=0.0075)
    t.flutes = (0.10, 4, 0.8)
    az0 = rng.uniform(0, 6.28)
    base = []
    if single:
        tr = t.limb(0, polar(az0, math.radians(86)), H * 0.42, order=0, step=0.10, wob=0.2, kink=0.22, kink_every=0.32)
        base = [tr[-1], tr[-2], tr[-3], tr[-4], tr[-5]][:stems]
    ends, r_end = [], {}
    for k in range(stems):
        az = az0 + (k + rng.uniform(-0.25, 0.25)) * 2 * math.pi / stems
        if single:
            st, h0 = base[k], 0
        else:
            t.p.append(np.array((math.cos(az) * 0.10, math.sin(az) * 0.10, -0.06))); t.par.append(0); t.order.append(0); t.branch.append(k)
            st = len(t.p) - 1
        mid = k == stems - 1 and stems > 3                                         # the stem in the middle carries the dome
        zt = H * (rng.uniform(0.71, 0.75) if mid else rng.uniform(0.54, 0.64))
        rr = R * rng.uniform(0.46, 0.64) * (0.18 if mid else 1)
        e = np.array((math.cos(az) * rr, math.sin(az) * rr, zt))
        m = t.reach(st, e, polar(az, math.radians(rng.uniform(62, 76) if not single else rng.uniform(45, 65))), unit(np.array((math.cos(az) * 0.5, math.sin(az) * 0.5, 1))), order=1, branch=k + 1, step=0.09, wob=0.05,
                    kink=0.38, kink_every=0.30)
        ends.append((m[-1], az))
        for f in range(fists + (1 if mid else 0)):                                 # side arms, each with a fist
            i = m[min(len(m) - 2, int(len(m) * (0.50 + (0.14 if mid else 0.22) * f + rng.uniform(-0.05, 0.05))))]
            a2 = az + (1 if f % 2 else -1) * rng.uniform(0.7, 1.4)
            l_ = R * rng.uniform(0.22, 0.42)
            m2 = t.limb(i, polar(a2, math.radians(rng.uniform(40, 65))), l_, order=1, step=0.08, trop=(0, 0, 0.8), wob=0.3, kink=0.35, kink_every=0.22, branch=k + 1)
            ends.append((m2[-1], a2))
    ctr = np.array((0, 0, H * 0.40))
    shoots = []
    for n, (i, az) in enumerate(ends):
        c = t.p[i]
        q = 0.021 * knob * rng.uniform(0.85, 1.25)
        r_end[i] = q
        t.knob(c, q * 1.55, q)
        for j in range(3):
            t.knob(c + rand_unit(rng) * q * 1.1, q * rng.uniform(0.7, 1.0), q * 0.6)
        o = unit(c - ctr)
        for j in range(rng.randint(*per)):                                         # this year's shoots: a loose broom round the way out
            a = j * 2.4 + n
            w = 0.25 + 0.62 * math.sqrt(rng.random())
            x = unit(np.cross(o, (0.2, 0.3, 0.9)))
            y = np.cross(o, x)
            d = unit(o * 0.72 + Z * 0.40 + (x * math.cos(a) + y * math.sin(a)) * w)
            ln = rng.uniform(*shoot) * (1.0 if d[2] > 0.3 else 0.75)
            m = t.limb(i, d, ln, order=3, step=0.12, trop=lambda p, dd, s: (0, 0, 0.5 - 1.3 * s), wob=0.12, branch=n)
            shoots.append(m)
    t.radii(tip=0.0031, root=r0 * 1.9 if not single else r0)
    for i, q in r_end.items():
        j = i
        while j > 0 and t.r[j] < q * 0.95:
            t.r[j] = q * 0.95
            j = t.par[j]
    if not single:                                                                 # the stems stand apart from the ground
        t.r[0] = 0.01
        for k in range(stems + 1):
            t.root(az0 + k * 6.28 / (stems + 1), 0.24 * rng.uniform(0.8, 1.2), r0 * 0.9, r0 * 0.3, drop=0.05, z0=0.03, k=r0 * 1.4)
    else:
        feet(t, r0, 5, rng)
    order = sorted(range(len(shoots)), key=lambda k: min(t.p[i][2] for i in shoots[k]))
    nearset = set()
    count = 0
    for k in order:
        if count > n_near:
            break
        nearset.add(k)
        count += 4
    count = 0
    for k, m in enumerate(shoots):
        nr = k in nearset
        for z in t.rope(m[1:-1], ["crape_d", "crape_e"], gap=0.098, size=(0.78, 1.08), rolls=1, spread=0.45, tilt=0.6, near=lambda p: nr):
            z["branch"] = k
        tip, dd = t.p[m[-1]], t.dir(m[-1])
        up = unit(np.cross(np.cross(dd, Z), dd))
        if rng.random() < bloom:
            low_ = tip[2] < 3.3 and count < 58
            c = ("crape_d", "crape_e") [k % 2] if low_ else ("crape_a", "crape_b", "crape_c")[int(rng.random() * 3)]
            t.spray(c, tip - dd * 0.16, dd, up, rng.uniform(0.95, 1.2), k, small=False)
            sd = unit(np.cross(dd, up))
            q = flower * rng.uniform(0.75, 1.15)
            fd = unit(dd - Z * rng.uniform(0.15, 0.75))                            # heavy heads nod
            low = low_                                                             # a head a player stands below: every flower a face of its own, buds at the tip, capsules at the foot, air between them
            count += low
            far = dict(lods=(1, 2, 3)) if low else {}
            for w in (sd, unit(up * 0.6 + sd), unit(up - sd * 0.5)):
                t.spray("flower_b", tip + dd * 0.02, fd, w, q * rng.uniform(0.88, 1.12) * (0.88 if low else 1.0), k, flower=True, **far)
            if low:
                h = 0.150 * q
                y_ = unit(np.cross(fd, sd))
                t.spray("flower_b", tip + dd * 0.02, fd, unit(sd + rand_unit(rng) * 0.5), q * 0.62, k, flower=True, small=True, plain=True, lods=(0,))
                nf = 27
                for j in range(nf + 6):
                    u = (j + 0.5) / nf if j < nf else (0.90, 1.0, 1.08, 0.80, 0.03, 0.12)[j - nf]
                    a = j * 2.39996 + k
                    rad = sd * math.cos(a) + y_ * math.sin(a)
                    ax = tip + fd * (0.03 + h * u) - Z * (0.30 * h * u * u)
                    c0 = ax + rad * (h * 0.40 * (1.08 - 0.80 * min(1.0, u)) * rng.uniform(0.62, 1.12))
                    if j < nf:
                        if rng.random() < 0.14:
                            continue
                        n_ = unit(rad * 0.9 + fd * (0.15 + 0.5 * u) + Z * 0.12 + rand_unit(rng) * 0.45)
                        d_ = unit(np.cross(n_, rand_unit(rng)))
                        z_ = q * rng.uniform(0.66, 0.90)
                        t.spray(("bloom_a", "bloom_b", "bloom_a", "bloom_c")[(j + k) % 4], c0 - d_ * 0.023 * z_, d_, n_, z_, k, flower=True, small=True, plain=True, lods=(0,), droop=0.3)
                    else:
                        t.spray("bloom_d", c0 - fd * 0.02 * q, unit(rad * 0.5 + fd * (1.0 if u > 0.5 else 0.1)), rand_unit(rng), q * rng.uniform(0.6, 0.85), k, flower=True, small=True, plain=True, lods=(0,))
        else:
            for w in (up, unit(np.cross(dd, up))):
                t.spray(("crape_d", "crape_e")[k % 2], tip - dd * 0.12, dd, w, rng.uniform(0.75, 0.95), k)
    return Plan(t, mats("crape", CRAPE, SKIN), droop=0.25, wood=(6700, 1700, 330, 60), nv0=2, rmin=(0.0030, 0.005, 0.014, 0.03), flat_z=3.0, over=(1.0, 1.0, 0.80, 0.60), light=dict(bend=0.50, reach=1.0, floor=0.42, top=75))


# ---------------------------------------------------------------- icho, young street tree

def ginkgo(rng, H=7.7, R=1.35, r0=0.128, first=2.35, limbs=31, n_near=40, storeys=7, gap=0.155):
    """One leader to the top, storeys of short stiff limbs with necks between them, every limb a green rope: tufts of fans on short shoots; bunches of sprouts at the old cuts."""
    t = G.Tree("ginkgo", rng, young="smooth", young_r=0.012)
    tr = t.limb(0, (0.01, 0.0, 1), H - 0.25, order=0, step=0.16, wob=0.05)
    zz = np.array([t.p[i][2] for i in tr])
    ropes, az = [], rng.uniform(0, 6.28)
    for k in range(limbs):
        f = (k + rng.uniform(-0.3, 0.3)) / (limbs - 1)
        f = max(0.0, min(1.0, f))
        s = f * storeys
        f = (math.floor(s) + (s - math.floor(s)) * 0.62) / storeys                 # gathered into storeys
        z = first + (H - 0.75 - first) * f
        az += 2.39996 + rng.uniform(-0.3, 0.3)
        ln = R * (0.80 + 0.30 * math.sin(math.pi * min(1, f * 1.5 + 0.15))) * (1.0 - 0.60 * f ** 1.6) * rng.uniform(0.72, 1.12)
        i = tr[int(np.argmin(abs(zz - z)))]
        el = math.radians(rng.uniform(22, 42) + 16 * f)
        m = t.limb(i, polar(az, el), ln, order=1, step=0.10, trop=(0, 0, 0.55), wob=0.14, kink=0.14, kink_every=0.4, branch=k + 1)
        ropes.append(m)
        q = 0.017 * (1 - 0.35 * f)
        t.rmin[m[int(len(m) * 0.55)]] = q
        if len(m) > 4:
            for j in range(rng.randint(2, 4)):                                     # side ropes
                a = m[rng.randint(len(m) // 3, len(m) - 2)]
                ropes.append(t.limb(a, unit(t.dir(a) + rand_unit(rng) * 0.9 + Z * 0.25), ln * rng.uniform(0.3, 0.6), order=2, step=0.09, trop=(0, 0, 0.8), wob=0.2, branch=k + 1))
        for j in range(rng.randint(2, 4)):                                         # sprouts round the last cut
            a = m[-1 - (j % 2)]
            ropes.append(t.limb(a, unit(polar(az + rng.uniform(-1.2, 1.2), math.radians(rng.uniform(45, 80)))), rng.uniform(0.30, 0.62) * (1 - 0.3 * f), order=3, step=0.10, trop=(0, 0, 0.5), wob=0.1, branch=k + 1))
    t.radii(tip=0.0028, root=r0)
    for i in tr:                                                                   # hardly any taper up to 60 % of the height
        h = t.p[i][2] / H
        t.r[i] = r0 * (1 - 0.28 * h) if h < 0.6 else r0 * (0.832 - 0.70 * ((h - 0.6) / 0.4) ** 1.2)
    feet(t, r0, 5, rng)
    crust(t, r0, rng, moss=(0.10, 0.30), lichen=(1.1, 1.7))
    low_ = sorted(range(len(ropes)), key=lambda k: min(t.p[i][2] for i in ropes[k]))
    nr = {k for k in low_[:n_near]}
    for k, m in enumerate(ropes):
        first_ = 0.10 if t.order[m[0]] == 1 else 0.0
        t.rope([t.par[m[0]]] + m, ["gink_a", "gink_b", "gink_c"], gap=gap, size=(0.6, 1.05), rolls=2, spread=0.55, tilt=0.1, start=first_, near=(lambda p: True) if k in nr else None)
    t.rope([i for i in tr if t.p[i][2] > H * 0.70], ["gink_a", "gink_b", "gink_c"], gap=0.14, size=(0.8, 1.0), rolls=2, spread=0.3)
    for k in range(9):                                                             # tufts out of the trunk
        i = tr[rng.randint(5, int(len(tr) * 0.6))]
        az = rng.uniform(0, 6.28)
        t.spray("gink_c" if k % 2 else "gink_b", t.p[i] + polar(az, 0) * t.r[i] * 0.8, polar(az, 0.7), Z, rng.uniform(0.45, 0.65), 0, near=True)
    return Plan(t, mats("gink"), droop=0.30, wood=(3900, 1300, 300, 60), flat_z=3.6, over=(1.0, 1.0, 0.80, 0.56))


# ---------------------------------------------------------------- someiyoshino

def cherry(rng, H=6.0, R=2.8, r0=0.150, fork=1.45, edge=2.05, limbs=4, gap=0.215, n_near=75, size=(1.05, 1.4), wood=(4300, 1500, 330, 70), web=False, suckers=5, stubs=2, inner=0.55,
           second=2, top=80):
    """Umbrella: low fork, long limbs that leave at 45 to 65 degrees from the vertical and end level, tips hanging; bare and dark inside; leaves hang in rosettes; stubs, suckers, one nest of the webworm."""
    t = G.Tree("cherry", rng, young="cherry", young_r=0.0)
    tr = t.limb(0, polar(rng.uniform(0, 6.28), math.radians(84)), fork, order=0, step=0.11, wob=0.10)
    az0, lobes = rng.uniform(0, 6.28), []
    flat = 0.62
    for k in range(limbs):
        az = az0 + (k + rng.uniform(-0.2, 0.2)) * 2 * math.pi / limbs
        up_ = k == limbs - 1
        st = tr[-1 - (k % 3)]
        l_ = R * (rng.uniform(0.66, 0.78) if not up_ else 0.26)
        z = H * (rng.uniform(0.60, 0.72) if not up_ else 0.80)
        e = np.array((math.cos(az) * l_, math.sin(az) * l_, z))
        m = t.reach(st, e, polar(az, math.radians(rng.uniform(35, 50) if not up_ else 75)), unit((math.cos(az), math.sin(az), 0.15 if not up_ else 0.8)), order=1, branch=k + 1, step=0.13, wob=0.07, kink=0.24, kink_every=0.5)
        q = R * rng.uniform(0.34, 0.42)
        lobes.append((e + Z * 0.02, (q, q, q * flat)))
        for j in range(second if not up_ else 3):
            i = m[int(len(m) * (0.35 + 0.33 * j / max(1, second - 1) + rng.uniform(-0.05, 0.05)))]
            a2 = az + (1 if j % 2 else -1) * rng.uniform(0.55, 0.95) + (2.1 * j if up_ else 0)
            l2 = R * rng.uniform(0.62, 0.80) if not up_ else R * 0.5
            e2 = np.array((math.cos(a2) * l2, math.sin(a2) * l2, H * rng.uniform(0.50, 0.74) if not up_ else H * 0.80))
            t.reach(i, e2, unit(t.dir(i) + polar(a2, 0.3) * 1.2), unit((math.cos(a2), math.sin(a2), 0.0)), order=1, branch=k * 3 + j + 5, step=0.13, wob=0.07, kink=0.22)
            q = R * rng.uniform(0.28, 0.38)
            lobes.append((e2, (q, q, q * flat)))
    lobes.append((np.array((0.1, 0.0, H - 0.25 - 0.3 * R * flat)), (R * 0.50, R * 0.50, R * 0.34 * flat + 0.05)))
    for k in range(4):                                                             # a closed top: rounded masses between the umbrella and the leader, else the sky stands in the middle of the crown
        a = az0 + 0.8 + k * math.pi / 2 + rng.uniform(-0.3, 0.3)
        q = R * rng.uniform(0.34, 0.40)
        lobes.append((np.array((math.cos(a) * R * 0.46, math.sin(a) * R * 0.46, H * rng.uniform(0.74, 0.80))), (q, q, q * flat * 1.1)))
    crown = G.Crown(lobes, zmin=edge)
    pts = crown.shell(rng, gap, inner=inner, under=0.45)
    t.fill(pts, step=0.13, kill=0.16, infl=1.5, order=2, keep=0.7, trop=(0, 0, 0.02))
    for k in range(stubs):                                                         # sawn off limbs
        i = tr[-3 - 2 * k] if k < 2 else tr[-1]
        d = polar(rng.uniform(0, 6.28), rng.uniform(0.35, 0.85))
        m = t.limb(i, d, r0 * rng.uniform(1.28, 1.62), order=1, step=0.05, wob=0.0)
        t.cut(m[-1], r0 * rng.uniform(0.32, 0.46))
        t.knob(t.p[i] + d * r0 * 0.86, r0 * 0.46, r0 * 0.55)                       # the collar of the old limb: the stub grows out of the trunk and is not stuck on it
    t.radii(tip=0.0022, root=r0)
    feet(t, r0, 6, rng, reach=2.7)
    crust(t, r0, rng, moss=(0.10, 0.14, 0.42, 0.95), lichen=(0.8, 1.2))
    for k in range(3):
        t.knob(t.p[tr[rng.randint(2, len(tr) - 2)]] + polar(rng.uniform(0, 6.28), 0) * r0 * 0.75, r0 * rng.uniform(0.35, 0.55), r0 * 0.5)
    dead_twigs(t, crown, 16, rng)
    t.sprays_on(pts, ["cher_a", "cher_b", "cher_c", "cher_d"], crown, size=size, out=0.45, light=-0.05, faces=((0.40, -8, 16), (0.60, 45, 82)), near=lowest(pts, n_near))
    for k in range(suckers):
        az = rng.uniform(0, 6.28)
        t.spray("cher_d", polar(az, 0) * r0 * 1.25 + Z * rng.choice((0.02, 0.03, 0.55, 0.9)), polar(az, 1.0), polar(az + 3.1, 0.5), rng.uniform(0.7, 1.1), 0, near=True)
    if web:
        q = min(pts, key=lambda p: abs(p[2] - edge - 0.45) + 0.3 * abs(math.hypot(p[0], p[1]) - R * 0.8))
        for k in range(4):
            t.spray("web", q + rand_unit(rng) * 0.05 - polar(0, 0) * 0.12, unit(rand_unit(rng) * 0.5 + unit((q[0], q[1], 0))), rand_unit(rng), rng.uniform(0.9, 1.15), 3, small=True)
    return Plan(t, mats("cher"), None if PAVED[0] else mat_round(rng, r0), droop=0.75, wood=wood, flat_z=3.6, light=dict(top=top, floor=0.08))


# ---------------------------------------------------------------- kinmokusei and other clipped evergreens

def osmanthus(rng, H=4.8, R=1.55, r0=0.034, stems=4, bottom=1.35, gap=0.106, n_near=60, size=(0.62, 0.90), sp="osm", cell=("osm_a", "osm_b", "osm_c"), shape="egg", bark="smooth"):
    """Garden tree cut to an egg every winter: a net of grey stems inside, a closed skin of stiff folded leaves outside, young shoots standing out of the cut face."""
    t = G.Tree(bark, rng, young="smooth", young_r=0.02)
    az0, tops = rng.uniform(0, 6.28), []
    for k in range(stems):
        az = az0 + (k + rng.uniform(-0.2, 0.2)) * 6.283 / stems
        t.p.append(np.array((math.cos(az) * 0.07, math.sin(az) * 0.07, -0.06))); t.par.append(0); t.order.append(0); t.branch.append(k)
        zt = H * rng.uniform(0.62, 0.80)
        m = t.reach(len(t.p) - 1, (math.cos(az) * R * 0.42, math.sin(az) * R * 0.42, zt), polar(az, math.radians(rng.uniform(70, 82))), (0, 0, 1), order=1, branch=k + 1, step=0.12, wob=0.05, kink=0.16, kink_every=0.4)
        for j in range(5):
            i = m[int(len(m) * rng.uniform(0.40, 0.95))]
            a2 = az + rng.uniform(-1.2, 1.2)
            t.limb(i, polar(a2, rng.uniform(0.35, 0.9)), R * rng.uniform(0.35, 0.65), order=1, step=0.10, trop=(0, 0, 0.5), wob=0.2, kink=0.2, branch=k * 5 + j + 5)
    zc = bottom + (H - bottom) * 0.46
    lobes = [(np.array((0, 0, zc)), (R * 0.80, R * 0.80, (H - bottom) * 0.48))]
    for k in range(9):                                                             # not a perfect egg: last year's cut left bulges
        a = k * 2.4 + az0
        f = rng.uniform(-0.6, 0.6)
        q = R * rng.uniform(0.36, 0.46)
        lobes.append((np.array((math.cos(a) * R * 0.60 * math.sqrt(1 - f * f * 0.8), math.sin(a) * R * 0.60 * math.sqrt(1 - f * f * 0.8), zc + f * (H - bottom) * 0.42)), (q, q, q * 1.05)))
    top = max(c[2] + q[2] for c, q in lobes)
    lobes = [(c * np.array((1, 1, (H - 0.16) / top)), q) for c, q in lobes]
    crown = G.Crown(lobes, zmin=bottom - 0.05)
    pts = crown.shell(rng, gap, inner=0.40, under=0.85)
    t.fill(pts, step=0.11, kill=0.14, infl=1.2, order=2, keep=0.5, trop=(0, 0, 0.10))
    t.radii(tip=0.0022, root=r0 * 2.1)
    t.r[0] = 0.01
    for k in range(stems + 1):
        t.root(az0 + k * 6.28 / (stems + 1), 0.20, r0 * 0.9, r0 * 0.3, drop=0.05, z0=0.03, k=r0 * 1.4)
    dead_twigs(t, crown, 10, rng)
    t.sprays_on(pts, list(cell), crown, size=size, out=0.40, light=0.30, rnd=0.9, faces=((0.40, 0, 36), (0.35, 40, 70), (0.25, 74, 95)), skin="rough", near=lowest(pts, n_near))      # half of them stand up: a cut face is rough, not shingled; a third stands straight out of it
    return Plan(t, mats(sp, WAX), droop=0.15, wood=(3300, 1200, 280, 50), flat_z=1.9, light=dict(bend=0.85, reach=0.6, floor=0.27, top=94))


# ---------------------------------------------------------------- shidare-yanagi, topped and grown again

def willow(rng, H=6.05, R=2.85, r0=0.25, n_near=60, size=1.0, lean=None, gap=0.092):
    """An old willow of a plaza, topped years ago and grown again: leaning, ridged trunk; five limbs of unequal height with elbows and closed knobs at the old cuts, each running on into boughs that rise, fan out and
    arch over. Strands leave the boughs along their whole outer length, upwards and to the sides, arch over within 0.3 to 0.8 m and hang, each to its own height: storeys of fringes, twigs and sky between them."""
    t = G.Tree("willow", rng, root=(-0.07, -0.04, -0.34), young="willow", young_r=0.0)
    t.flutes = (0.10, 7, 0.35)
    t.bump = 0.09
    t.thin = 0.5
    laz = 0.5 if lean is None else lean
    tr = t.limb(0, polar(laz, math.radians(73)), 2.25, order=0, step=0.14, wob=0.07, trop=(0, 0, 0.16))
    for k in range(5):
        t.knob(t.p[tr[rng.randint(1, len(tr) - 1)]] + polar(rng.uniform(0, 6.28), 0) * r0 * 0.80, r0 * rng.uniform(0.28, 0.48), r0 * 0.5)
    t.hollow(t.p[tr[4]] + polar(laz + 2.0, 0) * r0 * 1.12, r0 * 0.40, r0 * 0.3)
    az0, boughs, hv = rng.uniform(0, 6.28), [], {}
    #        height and reach of the limb's end as shares of H and R, elevation at its foot
    limbs = ((0.80, 0.16, 74), (0.655, 0.44, 52), (0.735, 0.38, 60), (0.57, 0.52, 44), (0.69, 0.42, 56))
    top = t.p[tr[-1]]
    for k, (hh, rr, el) in enumerate(limbs):
        az = az0 + (0.0 if k == 0 else (k + rng.uniform(-0.16, 0.16)) * math.pi / 2)
        e = np.array((math.cos(az) * R * rr + 0.45 * top[0], math.sin(az) * R * rr + 0.45 * top[1], H * hh))
        m = t.reach(tr[-1 - (0, 2, 1, 3, 1)[k]], e, polar(az, math.radians(el)), unit(polar(az, 0) * 0.5 + Z * 0.8), order=1, branch=k + 1, step=0.13, wob=0.06, kink=0.34, kink_every=0.42)
        q = rng.uniform(0.034, 0.042)
        t.rmin[m[-1]] = q
        t.rmin[m[int(len(m) * 0.45)]] = q * 1.75
        for j in (int(len(m) * 0.42), int(len(m) * 0.72)):                         # healed cuts: closed rolls of callus on the side of the limb
            t.knob(t.p[m[j]] + unit(rand_unit(rng) + polar(az, 0) * 0.4) * q * 1.2, q * rng.uniform(0.9, 1.4), q * 0.9)
        t.knob(t.p[m[-1]], q * 1.55, q)
        # boughs: from the end and from the elbows; the lower a bough starts, the flatter and the further it goes
        n = 5 if k == 0 else 4
        for j in range(n + 2):
            f = 1.0 if j < n - 1 else (0.72, 0.52, 0.80)[j - n + 1]
            i = m[max(1, int((len(m) - 1) * f))]
            p0 = t.p[i]
            a2 = az + (j * 2.4 if k == 0 else ((j % 4) - 1.5) * 0.62) + rng.uniform(-0.22, 0.22)
            if k and f < 1.0:
                a2 = az + (1 if j % 2 else -1) * rng.uniform(0.7, 1.25)
            far = R * (rng.uniform(0.55, 0.72) if k == 0 else rng.uniform(0.80, 1.0)) * (0.78 if rng.random() < 0.3 else 1.0)
            crest = min(H - 0.16, p0[2] + rng.uniform(0.35, 0.95) * (1.15 if k == 0 or j == 1 else 0.8))      # the highest point of its arch: every bough another one
            e = np.array((math.cos(a2) * far, math.sin(a2) * far, crest - rng.uniform(0.10, 0.45)))
            hd = float(np.linalg.norm(e[:2] - p0[:2]))
            if hd < 0.5:
                e[:2] += polar(a2, 0)[:2] * 0.5
            aa = math.atan2(e[1] - p0[1], e[0] - p0[0])
            mm = t.reach(i, e, unit(polar(aa, math.radians(rng.uniform(46, 70)))), unit(polar(aa, 0) * 0.8 - Z * rng.uniform(0.35, 0.8)), order=2, branch=len(boughs), step=0.10, pull=1.05, wob=0.035)
            t.rmin[mm[len(mm) // 4]] = rng.uniform(0.013, 0.021)
            boughs.append((mm, k))
            for w in range(2):                                                     # side twigs of the bough: they fan out flat and arch too
                i2 = mm[int(len(mm) * rng.uniform(0.30, 0.75))]
                dd = t.dir(i2)
                a3 = math.atan2(dd[1], dd[0]) + (1 if w else -1) * rng.uniform(0.45, 1.0)
                boughs.append((t.limb(i2, unit(polar(a3, rng.uniform(0.35, 0.75))), rng.uniform(0.45, 0.95), order=3, step=0.09, trop=(0, 0, -1.1), wob=0.08, branch=len(boughs)), k))
    for k in range(2):                                                             # two sawn limbs: closed knobs with shoots of finger thickness round them
        i = tr[-3 - 2 * k]
        az = az0 + 0.8 + k * 2.6 + rng.uniform(-0.2, 0.2)
        m = t.limb(i, polar(az, math.radians(38)), r0 * rng.uniform(1.7, 2.1), order=1, step=0.07, wob=0.0, branch=9)
        q = r0 * rng.uniform(0.27, 0.33)
        t.cut(m[-1], q)
        t.knob(t.p[m[-1]] - t.dir(m[-1]) * q * 0.75, q * 1.20, q * 0.9)
        for j in range(3):
            a2 = az + (j - 1) * 0.9 + rng.uniform(-0.2, 0.2)
            mm = t.limb(m[-3], polar(a2, math.radians(rng.uniform(48, 72))), rng.uniform(1.0, 1.6), order=2, step=0.09, trop=lambda p, d, s: (0, 0, 0.9 - 2.6 * s), wob=0.10, branch=len(boughs))
            t.rmin[mm[len(mm) // 2]] = rng.uniform(0.007, 0.010)
            boughs.append((mm, 5))
    t.radii(tip=0.0030, root=r0)
    feet(t, r0, 7, rng, reach=2.1, wide=0.40)
    crust(t, r0, rng, moss=(0.15, 0.22, 0.42, 0.66, 1.25), lichen=(1.2, 1.7), side=laz + 0.3)
    wind = polar(laz + 0.6, 0) * 0.035                                             # the whole curtain drifts a little with the evening wind
    for b, (mm, k) in enumerate(boughs):
        P_ = np.array([t.p[i] for i in [t.par[mm[0]]] + mm])
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P_, axis=0), axis=1))]
        own = rng.uniform(1.15, 1.6) if b % 3 == 0 else rng.uniform(1.4, 2.5)                 # the hem of the bough
        u, side = s[-1] * rng.uniform(0.20, 0.34), 1
        dense = rng.uniform(0.8, 1.35)
        while True:
            last = u > s[-1] - 0.05
            u = min(u, s[-1])
            i = min(len(s) - 2, int(np.searchsorted(s, u, side="right")) - 1)
            q = P_[i] + (P_[i + 1] - P_[i]) * ((u - s[i]) / max(s[i + 1] - s[i], 1e-6))
            T = unit(P_[i + 1] - P_[i])
            f = u / s[-1]
            H_ = unit(np.array((T[0], T[1], 0.0)) + 1e-6)
            S_ = np.array((-H_[1], H_[0], 0.0)) * side
            side = -side
            d = unit(H_ * rng.uniform(0.35, 0.9) + S_ * rng.uniform(0.15, 1.0) * (0.3 if last else 1) + Z * rng.uniform(0.05, 0.75) * (1.0 if T[2] > -0.2 else 0.3))
            arc = rng.uniform(0.30, 0.80) * (0.8 if last else 1.0)
            r_ = math.hypot(q[0], q[1])
            hem = own + rng.gauss(0, 0.18) + (0.0 if f > 0.6 else rng.uniform(0.0, 1.2))
            if r_ < 1.05:                                                          # nothing hangs into the ground spot at the foot, the trunk stays in view
                hem = max(hem, 2.45 + rng.uniform(0, 0.4))
            ln = q[2] - max(1.10, hem) + arc * 0.45
            ln = min(ln, rng.uniform(1.6, 3.2) if f < 0.5 else rng.uniform(2.4, 3.6) if b % 3 else rng.uniform(3.0, 4.3))       # every third bough ends in a long tress
            if ln > 0.45:
                t.hang(q, d, ln, ["willow_a", "willow_b", "willow_c", "willow_d", "willow_c"], ["willow_f", "willow_c", "willow_d"], first=["willow_e"], size=size, branch=b, arc=arc,
                       lean=wind + rand_unit(rng) * (0.05, 0.05, 0.0)[0] * np.array((1, 1, 0)), swing=rng.uniform(0.02, 0.09))
            if last:
                break
            u += gap * dense * rng.uniform(0.6, 1.5)
    r2 = np.random.default_rng(5)

    def lowest_(s):
        cl = (0.66 if s["cell"] in G.SHORT else 1.15) * s["size"]
        return G.line_at(s["line"], s["u"] + cl)[0]
    near_ = lambda q: abs(q[2] - 1.5) * 1.0 - 0.45 * min(3.0, math.hypot(q[0], q[1]))       # what hangs before the face of somebody who walks round the ring
    cand = sorted((k for k, s in enumerate(t.sp) if "hang" in s), key=lambda k: near_(lowest_(t.sp[k])) + 0.2 * r2.random())
    for k in cand[:n_near]:
        t.sp[k]["near"] = True
    for k in range(6):                                                             # sprouts on the trunk and at the knobs
        i = tr[rng.randint(3, len(tr) - 1)]
        az = rng.uniform(0, 6.28)
        t.hang(t.p[i] + polar(az, 0) * t.r[i] * 0.9, polar(az, 0.9), rng.uniform(0.35, 0.6), ["willow_f"], ["willow_f"], size=0.7, arc=0.3, branch=k)
        t.tress.pop()
    return Plan(t, mats("willow", WILLOW), mat_round(rng, r0, 6, 4, 0.6), wood=(8000, 2600, 520, 90), nv=(2, 1, 1, 1), flat_z=99.0, light=dict(bend=0.30, reach=0.7, floor=0.50, top=72, dim=(1.0, 1.22, 0.84, 1.60)))


# ---------------------------------------------------------------- icho, planted 1896

def ginkgo_old(rng, H=18.9, R=6.9, r0=0.72, n_near=60, gap=0.25):
    """Meiji 29, by the bell: a fluted trunk of four and a half metres round that breaks up into five trunks, cork ridges, "breasts" under the old limbs, a skirt of suckers, props under the lowest limbs,
    every branch a green rope of tufts on short shoots."""
    t = G.Tree("ginkgo", rng, young="ginkgo", young_r=0.0)
    t.flutes = (0.10, 7, 0.16)
    t.bump = 0.13
    tr = t.limb(0, (0.03, 0.02, 1), 3.9, order=0, step=0.26, wob=0.03)
    az0 = rng.uniform(0, 6.28)
    ropes, props, big = [], [], []
    tops = (H - 0.35, H * 0.90, H * 0.84, H * 0.76, H * 0.70)
    for k in range(5):                                                             # the trunks
        az = az0 + k * 2 * math.pi / 5 * 2
        rr = 0.0 if k == 0 else rng.uniform(1.3, 2.5)
        st = tr[-1 - (0 if k == 0 else k % 4)]
        e = np.array((math.cos(az) * rr, math.sin(az) * rr, tops[k]))
        m = t.reach(st, e, polar(az, math.radians(88 if k == 0 else rng.uniform(52, 64))), (0.05 * math.cos(az), 0.05 * math.sin(az), 1), order=0 if k == 0 else 1, branch=k + 1, step=0.32, wob=0.02, kink=0.06, kink_every=1.6)
        big.append(m)
        t.rmin[m[int(len(m) * 0.45)]] = r0 * (0.30 if k == 0 else rng.uniform(0.20, 0.26))
    n = 0
    bite = []                                                                      # windows: straight holes through the crown beside the trunks, and storms that took a piece of its surface
    for k in range(4):
        a = az0 + k * 0.85 + rng.uniform(-0.2, 0.2)
        off = np.array((-math.sin(a), math.cos(a), 0.0)) * rng.uniform(1.9, 2.9) * (1 if k % 2 else -1)
        bite.append((off + Z * H * (0.38, 0.52, 0.64, 0.46)[k], polar(a, rng.uniform(-0.05, 0.25)), rng.uniform(0.75, 1.05)))
    for k in range(4):
        a = az0 + 0.5 + k * 1.7
        bite.append((polar(a, 0) * R * (0.92, 0.80, 0.86, 0.62)[k] + Z * H * (0.42, 0.60, 0.33, 0.74)[k], None, rng.uniform(1.1, 1.6)))

    def gone(q):
        for c, d, r_ in bite:
            v = q - c
            if d is not None:
                v = v - d * v.dot(d)
            if v.dot(v) < r_ * r_:
                return True
        return False
    spar = 2                                                                       # this trunk lost its top in a storm: a grey spar stands out of the green
    for k, m in enumerate(big):
        zs = np.array([t.p[i][2] for i in m])
        z = 4.6 + 0.4 * k if k else 5.4
        while z < tops[k] - (2.0 if k == spar else 0.6):
            f = (z - 3.5) / (H - 3.5)
            i = m[int(np.argmin(abs(zs - z)))]
            n += 1
            away = math.atan2(t.p[i][1], t.p[i][0])
            az = n * 2.39996 + rng.uniform(-0.5, 0.5)
            if k and math.cos(az - away) < -0.25:
                az = away + rng.uniform(-1.3, 1.3)
            prof = R * (0.97 if f < 0.3 else 0.97 - 0.62 * ((f - 0.3) / 0.7) ** 1.7)
            u = rng.random()                                                       # limbs of an old tree are as unequal as its history: some leave the outline by one or two metres, many are short
            f_ = rng.uniform(1.06, 1.28) if u < 0.20 else rng.uniform(0.72, 0.98) if u < 0.58 else rng.uniform(0.34, 0.60)
            ln = max(0.7, (prof - math.hypot(*t.p[i][:2]) * 0.8) * f_)
            el = math.radians(rng.uniform(-6, 34) + 24 * f)
            mm = t.limb(i, polar(az, el), ln, order=1, step=0.22, trop=(0, 0, rng.uniform(-0.05, 0.20) if f < 0.5 else 0.22), wob=0.09, kink=0.20, kink_every=0.8, branch=n % 16, stop=lambda p: p[2] > H - 0.9)
            if len(mm) < 3:
                z += 0.5
                continue
            t.rmin[mm[int(len(mm) * 0.5)]] = min(0.085, 0.018 * ln)
            ropes.append(mm[1:])
            for j in range(int(ln / 0.40)):                                        # side ropes in every direction, some hanging
                i2 = mm[int(len(mm) * rng.uniform(0.22, 0.97))]
                dd = t.dir(i2)
                a3 = math.atan2(dd[1], dd[0]) + (1 if j % 2 else -1) * rng.uniform(0.45, 1.35)
                l2 = rng.uniform(0.35, 1.45) * (1.1 - 0.4 * f)
                mm2 = t.limb(i2, polar(a3, rng.uniform(-0.35, 0.80)), l2, order=2, step=0.18, trop=(0, 0, 0.14), wob=0.14, kink=0.14, branch=n % 16, stop=lambda p: p[2] > H - 0.6)
                ropes.append(mm2)
            if k and len(props) < 3 and z < 5.8 and ln > 2.6 and f_ > 0.7:
                props.append(mm[int(len(mm) * min(0.80, 2.4 / ln))])
            z += rng.uniform(0.36, 0.78)
    m = big[spar]
    t.cut(m[-1], 0.045)
    for j in range(3):
        i = m[-2 - j * 2]
        a = rng.uniform(0, 6.28)
        mm = t.limb(i, polar(a, rng.uniform(0.3, 0.9)), rng.uniform(0.35, 0.9), order=1, step=0.12, wob=0.1, kink=0.3, kink_every=0.3)
        t.dead.update(mm)
    ropes = [[i for i in mm if not gone(t.p[i])] for mm in ropes]
    ropes = [mm for mm in ropes if len(mm) > 1]
    for k in range(7):                                                             # chichi: they hang from the underside of thick wood
        m = big[1 + k % 4]
        i = m[rng.randint(1, 5)]
        q = r0 * rng.uniform(0.10, 0.15)
        o = polar(math.atan2(t.p[i][1], t.p[i][0]) + rng.uniform(-0.9, 0.9), 0) * 0.45
        mm = t.limb(i, unit(o - Z * 0.4), rng.uniform(0.40, 0.95), order=1, step=0.09, trop=(0, 0, -3.0), wob=0.05)
        for h, j in enumerate(mm):
            t.rmin[j] = q * (1 - 0.72 * (h / (len(mm) - 1)) ** 1.6)
    t.radii(tip=0.0045, root=r0)
    feet(t, r0, 9, rng, reach=1.55, wide=0.30)
    crust(t, 0.30, rng, moss=(0.18, 0.22, 0.20, 0.55, 0.95, 1.6, 2.3), lichen=(1.2, 1.5, 1.9, 2.4))
    for k in range(11):                                                            # burrs
        t.knob(t.p[tr[rng.randint(1, len(tr) - 2)]] + polar(k * 2.4 + rng.uniform(-0.4, 0.4), 0) * r0 * rng.uniform(0.80, 0.95), r0 * rng.uniform(0.16, 0.40), r0 * 0.25)
    t.hollow(polar(az0 + 1.0, 0) * r0 * 1.32 + Z * 0.45, r0 * 0.34, r0 * 0.25)
    C = ["gink_a", "gink_b", "gink_c"]
    for mm in ropes:
        f = t.p[mm[0]][2] / H
        t.rope(mm, C, gap=gap * (0.85 + 0.5 * f), size=(1.05 + 0.75 * f, 1.35 + 0.85 * f), rolls=2, spread=0.40, tilt=0.15)
    t.rope(big[0][-9:], C, gap=0.2, size=(1.2, 1.6), rolls=3, spread=0.5)
    foot = []
    for k in range(64):                                                            # skirt of suckers, a gap where people stand to look at the plate
        az = az0 + 0.35 + k * 5.4 / 64 + rng.uniform(-0.1, 0.1)
        rr = r0 * rng.uniform(1.18, 1.55)
        h = rng.uniform(0.5, 1.35)
        p = polar(az, 0) * rr - Z * 0.02
        d = unit(polar(az, 0) * rng.uniform(0.1, 0.5) + Z)
        for j in range(max(1, int(h / 0.32))):
            foot.append(t.spray("gink_d", p + d * (j * 0.30), unit(d + rand_unit(rng) * 0.16), polar(az, 0.3), rng.uniform(0.9, 1.25), k, near=j == int(h / 0.32) - 1 or k % 3 == 0, lay="ginkS"))
    for k in range(34):                                                            # tufts out of the bark of trunk and limbs: three sprays round one way out each, never a single flat one
        i = tr[rng.randint(4, len(tr) - 1)] if k % 3 else big[1 + k % 4][rng.randint(1, 6)]
        az = rng.uniform(0, 6.28)
        q = polar(az, 0)
        d = unit(q * 0.8 + Z * rng.uniform(-0.2, 0.9) + rand_unit(rng) * 0.3)
        x = unit(np.cross(d, Z + 0.1 * q))
        y = np.cross(x, d)
        a0 = rng.uniform(0, 3.14)
        for j in range(3):
            a = a0 + j * 1.047
            t.spray(C[(k + j) % 3], t.p[i] + q * t.r[i] * 1.0, unit(d + rand_unit(rng) * 0.35), x * math.cos(a) + y * math.sin(a), rng.uniform(0.65, 1.0), k, near=j < 2 and t.p[i][2] < 3.4)

    def extra(mb, lod):
        for n_, i in enumerate(props):                                             # timber props with a crosshead, rope and straw mat under the limb
            q = t.p[i]
            z = q[2] - t.r[i] - 0.05
            post(mb, (q[0] * 1.03, q[1] * 1.03, -0.05), (q[0], q[1], z), 0.085, lod)
            if lod < 2:
                a = unit(np.cross(t.dir(i), Z))
                post(mb, q - a * 0.42 - Z * (t.r[i] + 0.03), q + a * 0.42 - Z * (t.r[i] + 0.03), 0.065, lod)
    ground = mat_round(rng, r0, 7, 8, 1.6)
    return Plan(t, mats("gink"), lambda mb, lod: (extra(mb, lod), ground(mb, lod)), wood=(7600, 2700, 560, 110), droop=0.25, flat_z=5.0, over=(1.0, 1.0, 0.80, 0.72))


def post(mb, a, b, r, lod, sides=(10, 7, 4, 3), rope=None):
    """Round timber post from a to b, grey and cracked, with end faces."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = unit(b - a)
    x = unit(np.cross(d, (0.3, 0.9, 0.2)))
    y = np.cross(d, x)
    n = sides[lod]
    x0, w = G.BARK["misc"]
    y0, h = G.MISC["post"]
    u0, u1 = (x0 + 2) / G.SIZE, (x0 + w - 2) / G.SIZE
    v0, v1 = (y0 + 4) / G.SIZE, (y0 + h - 4) / G.SIZE
    ln = float(np.linalg.norm(b - a))
    v1 = min(v1, v0 + ln * 0.35)
    D = [x * math.cos(k * 2 * math.pi / n) + y * math.sin(k * 2 * math.pi / n) for k in range(n)]
    A_, B_ = [mb.v(a + o * r) for o in D], [mb.v(b + o * r * 0.94) for o in D]
    for k in range(n):
        j = (k + 1) % n
        mb.face([A_[k], A_[j], B_[j], B_[k]], [(u0 + (u1 - u0) * k / n, v0), (u0 + (u1 - u0) * (k + 1) / n, v0), (u0 + (u1 - u0) * (k + 1) / n, v1), (u0 + (u1 - u0) * k / n, v1)], BARK, [tuple(D[k]), tuple(D[j]), tuple(D[j]), tuple(D[k])])
    if lod < 2:
        cy, ch = G.MISC["cut"]
        uv = [((x0 + w * (0.5 + 0.42 * math.cos(k * 2 * math.pi / n))) / G.SIZE, (cy + ch * (0.5 + 0.42 * math.sin(k * 2 * math.pi / n))) / G.SIZE) for k in range(n)]
        mb.face(B_, uv, BARK, [tuple(d)] * n)
        mb.face(A_[::-1], uv[::-1], BARK, [tuple(-d)] * n)


# ---------------------------------------------------------------- kusunoki, shii, shirakashi: evergreen domes

def dome(rng, sp="cam", bark="camphor", H=12.9, R=6.0, r0=0.38, fork=2.7, limbs=5, lobes=22, base=4.0, q=(0.19, 0.27), gap=0.36, size=(1.6, 2.2), n_near=60, cell=("cam_a", "cam_b", "cam_c", "cam_d"), el=(35, 58),
         kink=0.30, wood=(7000, 2400, 480, 90), faces=((0.35, -5, 18), (0.65, 48, 88)), flat=0.85, young="smooth", flute=0.05):
    """Broad evergreen: short trunk, winding limbs with elbows, a crown of rounded cushions with dark gaps between them."""
    t = G.Tree(bark, rng, young=young, young_r=0.014)
    t.flutes = (flute, 6, 0.2)
    tr = t.limb(0, polar(rng.uniform(0, 6.28), math.radians(86)), fork, order=0, step=max(0.10, r0 * 0.6), wob=0.05)
    az0, L_, C_ = rng.uniform(0, 6.28), [], []
    for k in range(lobes):                                                         # cushions over the dome, evenly spread
        f = (k + 0.5) / lobes
        z = 1 - f * 1.12
        a = az0 + k * 2.39996
        rr = math.sqrt(max(0.0, 1 - max(z, 0) ** 2)) if z > 0 else 1.0
        s = R * rng.uniform(*q) * (1.15 if z > 0.4 else 1.0)
        c = np.array((math.cos(a) * rr * (R - s * 0.95), math.sin(a) * rr * (R - s * 0.95), base + (H - base - s * flat) * max(0.0, z) ** 0.9 + rng.uniform(-0.05, 0.10) * H * 0.4 + (s * 0.6 if z < 0.05 else 0)))
        c[2] = min(c[2], H - s * flat - 0.1)
        L_.append((c, (s, s, s * flat)))
    L_[0] = (np.array((0.0, 0.0, H - L_[0][1][2] - 0.10)), L_[0][1])
    ends = []
    for k in range(limbs):
        az = az0 + (k + rng.uniform(-0.2, 0.2)) * 2 * math.pi / limbs
        ends.append((k, az))
    used = {}
    for n, (c, s) in sorted(enumerate(L_), key=lambda x: x[1][0][2]):              # every cushion hangs on the nearest limb line
        a = math.atan2(c[1], c[0])
        k = min(range(limbs), key=lambda j: abs((ends[j][1] - a + math.pi) % (2 * math.pi) - math.pi))
        used.setdefault(k, []).append((c, s))
    for k, items in used.items():
        az = ends[k][1]
        items.sort(key=lambda x: -x[0][2])
        main = max(items, key=lambda x: x[0][2] * 0.6 + math.hypot(x[0][0], x[0][1]))
        st = tr[-1 - k % 3]
        e = main[0] - Z * main[1][2] * 0.35
        m = t.reach(st, e, polar(az, math.radians(rng.uniform(*el))), unit(np.array((math.cos(az) * 0.5, math.sin(az) * 0.5, 0.8))), order=1, branch=k + 1, step=max(0.13, H * 0.022), wob=0.07, kink=kink, kink_every=H * 0.09)
        for c, s in items:
            if c is main[0]:
                continue
            P_ = np.array([t.p[i] for i in m])
            j = int(np.argmin(np.linalg.norm(P_ - (c * np.array((0.55, 0.55, 0.62)) + np.array((0, 0, fork * 0.3))), axis=1)))
            j = max(1, min(len(m) - 2, j))
            e = c - Z * s[2] * 0.3
            t.reach(m[j], e, unit(t.dir(m[j]) * 0.6 + unit(e - P_[j]) + Z * 0.2), unit(unit((c[0], c[1], 0.01)) * 0.6 + Z * 0.6), order=1, branch=k * 3 + j, step=max(0.12, H * 0.02), wob=0.08, kink=kink, kink_every=H * 0.07)
    crown = G.Crown(L_, zmin=base - 0.4)
    pts = crown.shell(rng, gap, inner=min(0.9, gap * 2.2), under=0.5)
    t.fill(pts, step=gap * 0.55, kill=gap * 0.72, infl=gap * 6, order=2, keep=0.65, trop=(0, 0, 0.05))
    t.radii(tip=0.0025 if H < 6 else 0.004, root=r0)
    feet(t, r0, 7, rng)
    crust(t, r0, rng, moss=(0.12, 0.16, 0.5) if H > 6 else (0.08,), lichen=(1.3, 1.8) if H > 6 else (0.5,))
    dead_twigs(t, crown, 14 if H > 6 else 5, rng, size=1.0 if H > 6 else 0.55)
    t.sprays_on(pts, list(cell), crown, size=size, out=0.45, light=0.10, faces=faces, near=lowest(pts, n_near))
    return Plan(t, mats(sp, WAX), droop=0.35, wood=wood, flat_z=5.0 if H > 8 else 2.8)


# ---------------------------------------------------------------- small trees of the yards

def maple(rng, H=2.9, R=1.25, r0=0.036, gap=0.125, n_near=70, size=(0.95, 1.2)):
    """Iroha-momiji: low fork, thin S-curved stems, level clouds of stars with air between them."""
    t = G.Tree("smooth", rng, young="smooth", young_r=0.0)
    tr = t.limb(0, polar(rng.uniform(0, 6.28), math.radians(80)), H * 0.22, order=0, step=0.08, wob=0.2)
    az0, lobes, n = rng.uniform(0, 6.28), [], 7
    for k in range(n):
        f = (k + 0.5) / n
        az = az0 + k * 2.39996
        l_ = R * (0.98 - 0.55 * f) * rng.uniform(0.75, 1.0) * (0.35 if k == n - 1 else 0.72)
        z = H * (0.45 + 0.49 * f)
        e = np.array((math.cos(az) * l_, math.sin(az) * l_, z))
        t.reach(tr[-1 - k % 3], e, polar(az + rng.uniform(-0.5, 0.5), math.radians(rng.uniform(55, 78))), unit((math.cos(az), math.sin(az), 0.05)), order=1, branch=k + 1, step=0.09, wob=0.09, kink=0.18, kink_every=0.35)
        q = R * rng.uniform(0.40, 0.52)
        lobes.append((e, (q, q, 0.12)))
    crown = G.Crown(lobes, zmin=H * 0.36)
    pts = crown.shell(rng, gap, inner=0.35, under=0.9)
    t.fill(pts, step=0.08, kill=0.10, infl=0.9, order=2, keep=0.6, trop=(0, 0, 0.03))
    t.radii(tip=0.0018, root=r0)
    feet(t, r0, 5, rng)
    t.sprays_on(pts, ["maple_a", "maple_b", "maple_c"], crown, size=size, out=0.55, light=-0.02, faces=((0.8, -10, 12), (0.2, 50, 75)), near=lowest(pts, n_near))
    return Plan(t, mats("maple"), mat_round(rng, r0, 4, 3, 0.5), droop=0.25, wood=(3000, 1100, 260, 50), flat_z=2.2, light=dict(reach=0.9, floor=0.12))


def fruit(mb, c, r, lod):
    """A green persimmon: a flattened ball with four soft corners, over it the calyx of four broad lobes and a short stalk."""
    cell = cells()["kaki_a"]
    n, rows = (10, 5) if lod == 0 else (6, 3)
    uo, vo = 0.05, 0.13                                                            # the painted fruit of the cell: its colours round (0.05, 0.13)
    V, N, U = [], [], []
    for j in range(rows + 1):
        a = math.pi * j / rows - math.pi / 2
        for k in range(n):
            b = 2 * math.pi * k / n
            f = 1.0 + 0.055 * math.cos(4 * b)
            o = np.array((math.cos(a) * math.cos(b) * f, math.cos(a) * math.sin(b) * f, math.sin(a) * 0.80))
            V.append(mb.v(tuple(c + o * r)))
            N.append(tuple(unit(o)))
            U.append(cell.uv(uo + 0.011 * math.cos(b) * math.cos(a), vo + 0.008 * math.sin(a) - 0.003))
    white = (1.0, 0.75, 1.0, 0.3)
    for j in range(rows):
        for k in range(n):
            i = [j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k]
            i = i[1:] if j == 0 else i[:3] if j == rows - 1 else i
            mb.face([V[q] for q in i], [(U[q][0] + 1.0, U[q][1]) for q in i], WAX, [N[q] for q in i], [white] * len(i))
    top = c + Z * r * 0.80
    box = TL.leaf_boxes("kaki", cells())
    for k in range(4 if lod == 0 else 2):
        a = k * math.pi / (2 if lod == 0 else 1) + 0.4
        d = np.array((math.cos(a), math.sin(a), 0.10))
        G.leaf_quad(mb, box[1 + k % 3][:7], top + Z * 0.002, unit(d), Z, r * 1.15, WAX, 0.3, fold=0.10, droop=0.45, wide=1.9, wind=0.25, w0=0.25, tris=2)


def kaki(rng, H=3.3, R=1.35, r0=0.065, gap=0.16, n_near=70, size=(0.9, 1.15), fork=0.95):
    """Persimmon: open bowl, limbs with an elbow at every old cut, large lacquered leaves that hang, hard green fruit between them."""
    t = G.Tree("dogwood", rng, young="smooth", young_r=0.010)
    tr = t.limb(0, polar(rng.uniform(0, 6.28), math.radians(82)), fork, order=0, step=0.09, wob=0.15, kink=0.1, kink_every=0.4)
    az0, lobes = rng.uniform(0, 6.28), []
    for k in range(5):
        az = az0 + k * 2 * math.pi / 5 + rng.uniform(-0.3, 0.3)
        l_ = R * rng.uniform(0.50, 0.68) * (0.3 if k == 4 else 1)
        z = H * (rng.uniform(0.56, 0.72) if k < 4 else 0.82)
        e = np.array((math.cos(az) * l_, math.sin(az) * l_, z))
        m = t.reach(tr[-1 - k % 3], e, polar(az, math.radians(rng.uniform(35, 60))), unit((math.cos(az) * 0.7, math.sin(az) * 0.7, 0.5)), order=1, branch=k + 1, step=0.09, wob=0.05, kink=0.48, kink_every=0.35)
        i = m[len(m) // 2]
        t.cut(t.limb(i, unit(rand_unit(rng) + t.dir(i)), 0.09, order=1, step=0.045, wob=0)[-1], 0.014)
        q = R * rng.uniform(0.36, 0.46)
        lobes.append((e, (q, q, q * 0.72)))
    crown = G.Crown(lobes, zmin=H * 0.33)
    pts = crown.shell(rng, gap, inner=0.45, under=0.7)
    t.fill(pts, step=0.10, kill=0.12, infl=1.1, order=2, keep=0.5)
    t.radii(tip=0.0026, root=r0)
    feet(t, r0, 5, rng)
    sp = t.sprays_on(pts, ["kaki_a", "kaki_b"], crown, size=size, out=0.45, light=0.0, faces=((0.4, -8, 16), (0.6, 48, 84)), near=lowest(pts, n_near))
    hang_ = []
    for s in sorted(sp, key=lambda s: s["p"][2] - 0.55 * math.hypot(*s["p"][:2]) + rng.uniform(0, 0.5)):      # hard green fruit on the lower outer twigs, one here, two there
        q = s["p"] + s["d"] * rng.uniform(0.14, 0.26) - Z * rng.uniform(0.055, 0.095)
        if all(np.linalg.norm(q - o) > 0.075 for o, _ in hang_):
            hang_.append((q, rng.uniform(0.029, 0.036)))
        if len(hang_) >= 22:
            break
    ground = mat_round(rng, r0, 3, 3, 0.6)

    def extra(mb, lod):
        ground(mb, lod)
        for q, r in hang_ if lod < 2 else ():
            fruit(mb, q, r, lod)
    return Plan(t, mats("kaki", WAX), extra, droop=0.5, wood=(3300, 1200, 280, 50), flat_z=2.6, light=dict(reach=0.9, floor=0.12))


SPECIES = {"zelkova": zelkova, "dogwood": dogwood, "crape": crape, "ginkgo": ginkgo, "cherry": cherry, "osmanthus": osmanthus, "willow": willow, "ginkgo_old": ginkgo_old, "maple": maple, "kaki": kaki,
           "camphor": dome,
           "shii": lambda rng, **k: dome(rng, **{**dict(sp="shii", bark="camphor", H=11.0, R=4.6, r0=0.34, lobes=18, base=3.0, el=(40, 62), cell=("shii_a", "shii_b", "shii_c"), kink=0.2, flute=0.10), **k}),
           "oak": lambda rng, **k: dome(rng, **{**dict(sp="oak", bark="smooth", H=8.0, R=2.6, r0=0.13, lobes=14, base=2.2, el=(58, 74), cell=("oak_a", "oak_b", "oak_c"), kink=0.12, gap=0.27, size=(1.2, 1.6)), **k})}
_grown = {}


def species(name, rng, **k):
    return SPECIES[name](rng, **k)


def tree(name, grate=False, cls="tree", **k):
    """Builder of a piece: the seed gives the same tree in every level. grate: a street tree in its cast-iron grate."""
    def build(mb, rng, lod):
        key = (name, tuple(sorted(k.items())), rng.random())
        if key not in _grown:
            PAVED[0] = grate
            _grown[key] = species(name, rng, **k)
            PAVED[0] = False
        if grate:
            import nature_fill as NF
            NF.tree_grate(mb)
        _grown[key].emit(mb, lod, total=[a - b - c for a, b, c in zip(PC.LIMITS[cls], (60, 30, 12, 4), [mb.tris()] * 4)])
        if grate and lod < 2:
            grate_litter(mb, random.Random("litter" + str(len(mb.co))))
        PC.openness(mb, rays=40 if lod < 2 else 24, **_grown[key].light)
        if name == "crape":                                                        # blossom sits outside and lets light through: never brown in the shade of its own cards
            bright(mb, ("bloom_a", "bloom_b", "bloom_c", "bloom_d", "flower_b"), 0.78)
        q = _grown[key].dim
        if q and q[lod] != 1.0:
            for i, c in enumerate(mb.cols):
                if c is not None and not isinstance(c[0], (int, float)):
                    mb.cols[i] = [(x[0] * q[lod], *x[1:]) for x in c]
    return build


def bright(mb, names, least):
    """Openness of the faces that show these cells: at least `least`."""
    B = [(min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])) for c in (cells()[n] for n in names) for a, b in ((c.uv(c.window[0], c.window[1]), c.uv(c.window[2], c.window[3])),)]
    for i, c in enumerate(mb.cols):
        if c is None or isinstance(c[0], (int, float)) or not mb.uvs[i]:
            continue
        u, v = np.mean([(q[0] % 1.0, q[1]) for q in mb.uvs[i]], axis=0)
        if any(b[0] <= u <= b[2] and b[1] <= v <= b[3] for b in B):
            mb.cols[i] = [(max(least, x[0]), *x[1:]) for x in c]


P = PC.Piece
_yard_oak = dict(H=3.4, R=0.95, r0=0.045, fork=0.75, limbs=4, lobes=18, q=(0.27, 0.36), base=1.35, gap=0.118, size=(0.85, 1.1), n_near=44, wood=(3200, 1200, 280, 50))
PIECES = [
    P("Tree_StreetTree", "street_tree", tree("zelkova", True), "tree", collider="trunk", note="zelkova 7.8 m, 28 cm trunk, cast-iron grate"),
    P("Tree_StreetTree_B", "street_tree", tree("dogwood", True), "tree", collider="trunk", note="flowering dogwood 5.3 m, fruit and brown edges of August, grate"),
    P("Tree_StreetTree_C", "crape_myrtle", tree("crape", True), "tree", collider="trunk", note="crape myrtle in bloom, several stems, grate"),
    P("Tree_StreetTree_D", "street_tree", tree("ginkgo", True), "tree", collider="trunk", note="young ginkgo 7.7 m, a narrow spire, grate"),
    P("Tree_StreetTree_E", "street_tree", tree("cherry", True), "tree", collider="trunk", note="cherry 6 m, low umbrella, stubs and suckers, grate"),
    P("Tree_StreetTree_F", "street_tree", tree("zelkova", True, H=7.6, R=2.6, fork=2.25, stems=4, r0=0.132, low_lobes=2), "tree", collider="trunk", note="second zelkova: lower fork, four stems"),
    P("Tree_StreetTree_G", "street_tree", tree("dogwood", True, H=5.0, R=1.85, first=1.7, r0=0.088), "tree", collider="trunk", note="second dogwood"),
    P("Tree_StreetTree_H", "street_tree", tree("cherry", True, H=5.8, R=2.7, fork=1.65, limbs=3, second=3, r0=0.158, suckers=8, stubs=3), "tree", collider="trunk", note="second cherry: three limbs, more stubs"),
    P("Tree_StreetTree_I", "crape_myrtle", tree("crape", True, H=4.9, R=1.95, stems=4, per=(10, 14), bloom=0.86), "tree", collider="trunk", note="second crape myrtle"),
    P("Tree_GardenTree", "garden_tree", tree("osmanthus"), "tree", collider="trunk", note="kinmokusei cut to an egg"),
    P("Tree_GardenTree_B", "garden_tree", tree("crape", H=4.8, R=1.9, stems=4, knob=1.4, per=(10, 14), fists=2), "tree", collider="trunk", note="crape myrtle in bloom without a grate"),
    P("Tree_Cherry", "cherry", tree("cherry", H=7.4, R=3.35, r0=0.20, fork=1.5, limbs=5, gap=0.30, size=(1.25, 1.7), wood=(6500, 2300, 480, 90), n_near=130, web=True, stubs=3, second=3, top=97, cls="landmark"), "landmark",
      collider="trunk", note="old Somei-yoshino, one nest of the webworm"),
    P("Tree_WeepingWillow", "weeping_willow", tree("willow", cls="landmark"), "landmark", collider="trunk", note="willow of the plaza: topped long ago, leaning, a curtain down to 1.4 to 2.1 m"),
    P("Tree_Ginkgo", "ginkgo", tree("ginkgo_old", cls="landmark"), "landmark", collider="trunk", note="planted 1896: five trunks, chichi, props, skirt of suckers"),
    P("Tree_Broadleaf_0", "broadleaf", tree("zelkova", H=12.7, R=5.2, r0=0.27, fork=3.0, edge=4.3, gap=0.41, size=(1.7, 2.3), wood=(7000, 2400, 480, 90), n_near=60, roots=7, cls="landmark"), "landmark", collider="trunk",
      note="large zelkova"),
    P("Tree_Broadleaf_1", "broadleaf", tree("camphor", cls="landmark"), "landmark", collider="trunk", note="camphor"),
    P("Tree_Yard_Kaki", "broadleaf", tree("kaki"), "tree", collider="trunk", note="persimmon of a yard, green fruit"),
    P("Tree_Yard_Maple", "broadleaf", tree("maple"), "tree", collider="trunk", note="iroha maple of a yard"),
    P("Tree_Yard_Oak", "broadleaf", tree("oak", **_yard_oak), "tree", collider="trunk", note="clipped shirakashi of a yard"),
]
TRUNKS = {"Tree_StreetTree": 0.17, "Tree_StreetTree_B": 0.12, "Tree_StreetTree_C": 0.24, "Tree_StreetTree_D": 0.16, "Tree_StreetTree_E": 0.18, "Tree_StreetTree_F": 0.16, "Tree_StreetTree_G": 0.12, "Tree_StreetTree_H": 0.19,
          "Tree_StreetTree_I": 0.24, "Tree_GardenTree": 0.20, "Tree_GardenTree_B": 0.24, "Tree_Cherry": 0.24, "Tree_WeepingWillow": 0.32, "Tree_Ginkgo": 0.95, "Tree_Broadleaf_0": 0.34, "Tree_Broadleaf_1": 0.45,
          "Tree_Yard_Kaki": 0.10, "Tree_Yard_Maple": 0.08, "Tree_Yard_Oak": 0.12}      # radius of the capsule in metres of the model
for _p in PIECES:
    _p.trunk = TRUNKS[_p.name]
_far = "trees of the lots (2 to 3.2 m): persimmon, maple, clipped oak; the large Tree_Broadleaf_0/_1 stand for the 10 to 17 m trees, which the mound wood builds itself"
KINDS = {
    "street_tree": {"pieces": ["Tree_StreetTree", "Tree_StreetTree_B", "Tree_StreetTree_E", "Tree_StreetTree_D", "Tree_StreetTree_F", "Tree_StreetTree_G", "Tree_StreetTree_H"], "scale_clamp": [0.8, 1.2], "collider": "trunk",
                    "sets": [["Tree_StreetTree", "Tree_StreetTree_F"], ["Tree_StreetTree_B", "Tree_StreetTree_G"], ["Tree_StreetTree_E", "Tree_StreetTree_H"], ["Tree_StreetTree_D"]]},
    "crape_myrtle": {"pieces": ["Tree_StreetTree_C", "Tree_StreetTree_I"], "scale_clamp": [0.8, 1.2], "collider": "trunk", "sets": [["Tree_StreetTree_C", "Tree_StreetTree_I"]]},
    "broadleaf": {"pieces": ["Tree_Yard_Kaki", "Tree_Yard_Maple", "Tree_Yard_Oak"], "scale_clamp": [0.6, 1.15], "collider": "trunk", "note": _far},
}
