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
MATT = PC.leaf_material("IW_Plant_TreeLeaf", LEAFSET, trans=0.72, gloss=0.30, bump=1.0, sway=0.045, flutter=0.012, under=0.55, under_tint=(0.46, 0.53, 0.33), dust=0.10, variation=0.22, inside=0.30, facet=0.55)
WAX = PC.leaf_material("IW_Plant_TreeLeafWax", LEAFSET, trans=0.42, gloss=0.50, bump=1.0, sway=0.035, flutter=0.008, under=0.75, under_tint=(0.44, 0.47, 0.34), dust=0.12, variation=0.45, inside=0.26, facet=0.55)
WILLOW = PC.leaf_material("IW_Plant_TreeLeafWillow", LEAFSET, trans=0.70, gloss=0.30, bump=1.0, sway=0.11, flutter=0.016, under=0.7, under_tint=(0.52, 0.57, 0.42), dust=0.05, variation=0.5, inside=0.36, facet=0.45)
CRAPE = PC.leaf_material("IW_Plant_TreeLeafCrape", LEAFSET, trans=0.55, trans_tint=(1.0, 0.92, 0.80), gloss=0.34, bump=1.0, sway=0.05, flutter=0.012, under=0.25, under_tint=(0.50, 0.55, 0.40), dust=0.06,
                         variation=0.22, inside=0.32, facet=0.55)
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

    def __init__(self, tree, m, extra=None, **emit):
        self.t, self.m, self.extra, self.arg = tree, m, extra, emit

    def emit(self, mb, lod, at=None, yaw=0.0, scale=1.0, **over):
        self.t.emit(mb, lod, self.m, cells(), at=at, yaw=yaw, scale=scale, **{**self.arg, **over})
        if self.extra:
            self.extra(G.Put(mb, at, yaw, scale), lod)


# ---------------------------------------------------------------- shared parts

def feet(t, r, n, rng, reach=2.2, up=0.30, az0=None, wide=0.75):
    """Flare: root ribs all round, 1.4 to 1.8 trunk widths in the lowest 0.4 m."""
    az0 = rng.uniform(0, 6.28) if az0 is None else az0
    for k in range(n):
        az = az0 + (k + rng.uniform(-0.25, 0.25)) * 2 * math.pi / n
        t.root(az, r * reach * rng.uniform(0.75, 1.3), r * wide * rng.uniform(0.75, 1.1), r * 0.22, drop=r * 0.5, z0=r * up * 10 * rng.uniform(0.7, 1.1) * 0.35, k=r * 1.5)


def lowest(pts, n):
    """The n lowest places: what a player can come near to."""
    keep = {tuple(np.round(p, 4)) for p in sorted(pts, key=lambda p: p[2])[:n]}
    return lambda p: tuple(np.round(p, 4)) in keep


def dead_twigs(t, crown, n, rng, cells_=("twig_a", "twig_b")):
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
        t.spray(cells_[k % len(cells_)], t.p[i], unit(o + Z * rng.uniform(-0.5, 0.4) + rand_unit(rng) * 0.5), rand_unit(rng), rng.uniform(0.7, 1.1) * (1.0 if k % 3 else 1.3), t.branch[i], small=True)


# ---------------------------------------------------------------- keyaki

def zelkova(rng, H=7.8, R=2.6, r0=0.075, fork=2.55, edge=3.15, stems=5, gap=0.235, n_near=85, size=(1.05, 1.4), limb_r=None, wood=(4300, 1500, 330, 70), roots=5, lift=0.30,
            low_lobes=3, inner=0.62):
    """Broom: short trunk, 3 to 5 steep stems out of one zone that turn upright and arch out late, flat two-rowed sprays that lie over each other like tiles, a vault underneath."""
    t = G.Tree("zelkova", rng, young="smooth", young_r=0.013)
    lean = polar(rng.uniform(0, 6.28), math.radians(88.5))
    tr = t.limb(0, lean, fork + 0.12, order=0, step=0.13, wob=0.05)
    lead = t.limb(tr[-1], (0.05, 0.02, 1), H * 0.22, order=0, step=0.14, wob=0.12)
    az0 = rng.uniform(0, 6.28)
    lobes = []
    n_out = stems + 2
    for k in range(n_out):                                                         # outer lobes, one per limb end; heights differ, so the outline is a broken fan
        az = az0 + (k + rng.uniform(-0.22, 0.22)) * 2 * math.pi / n_out
        f = rng.uniform(0.58, 0.80)
        rr = R * rng.uniform(0.56, 0.72)
        q = R * rng.uniform(0.33, 0.42)
        lobes.append((np.array((math.cos(az) * rr, math.sin(az) * rr, H * f)), (q, q, q * rng.uniform(0.85, 1.1)), az))
    for k in range(3):
        az = az0 + 1.0 + k * 2.1 + rng.uniform(-0.3, 0.3)
        q = R * rng.uniform(0.34, 0.42)
        lobes.append((np.array((math.cos(az) * R * 0.30, math.sin(az) * R * 0.30, H - 0.24 - q * rng.uniform(0.95, 1.35))), (q, q, q), az))
    for k in range(low_lobes):                                                     # low ones at the edge, never over the whole round
        az = az0 + 0.4 + k * 6.28 / max(1, low_lobes) + rng.uniform(-0.4, 0.4)
        q = R * rng.uniform(0.26, 0.32)
        lobes.append((np.array((math.cos(az) * R * 0.72, math.sin(az) * R * 0.72, edge + q * 0.9 + rng.uniform(0, 0.35))), (q, q, q * 0.8), az))
    starts = [tr[-4], tr[-3], tr[-2], tr[-1], lead[0], lead[1], lead[2], lead[3], lead[4]]
    order = sorted(range(len(lobes)), key=lambda i: lobes[i][0][2])
    for n, i in enumerate(order):
        c, q, az = lobes[i]
        st = starts[min(len(starts) - 1, n * len(starts) // len(order))]
        el = math.radians(rng.uniform(48, 58) if n < 6 else rng.uniform(62, 74))
        end = unit(np.array((math.cos(az), math.sin(az), 0)) * 0.9 + Z * (0.35 if c[2] > H * 0.55 else 0.1))
        t.reach(st, c + end * q[0] * 0.25, polar(az + rng.uniform(-0.25, 0.25), el), end, order=1, branch=n + 1, step=0.15, pull=0.9, wob=0.045, kink=0.12)
    crown = G.Crown([(c, q) for c, q, _ in lobes], zmin=edge - 0.15)
    pts = [p for p in crown.shell(rng, gap, inner=inner, under=0.55) if p[2] > edge - 0.1 + 0.17 * H * max(0.0, 1 - math.hypot(p[0], p[1]) / (0.62 * R))]      # the vault: bare limbs in full view
    t.fill(pts, step=0.13, kill=0.16, infl=1.4, order=2, keep=0.7, trop=(0, 0, 0.10))
    t.radii(tip=0.0021, root=r0)
    feet(t, r0, roots, rng)
    dead_twigs(t, crown, 14, rng)
    t.sprays_on(pts, ["zel_a", "zel_b", "zel_c", "zel_d"], crown, size=size, out=0.40, light=0.10, faces=((0.45, -10, 16), (0.55, 46, 82)), near=lowest(pts, n_near))
    return Plan(t, mats("zel"), droop=0.55, wood=wood, flat_z=4.2)


# ---------------------------------------------------------------- hanamizuki

def dogwood(rng, H=5.35, R=1.75, r0=0.055, first=1.85, gap=0.165, n_near=75, size=(0.95, 1.25)):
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
            if rng.random() < 0.10 and n:
                continue
            a = az + s + rng.uniform(-0.25, 0.25)
            l_ = ln * rng.uniform(0.80, 1.08)
            i = tr[int(np.argmin(abs(zz - z - rng.uniform(-0.05, 0.08))))]
            rise = l_ * rng.uniform(0.24, 0.40)
            out = np.array((math.cos(a), math.sin(a), 0.0))
            e = t.p[i] + out * l_ * 0.86 + Z * rise
            t.reach(i, e, unit(out + Z * rng.uniform(0.40, 0.62)), unit(out * 0.8 + Z * 0.5), order=1, branch=len(lobes) + 1, step=0.12, wob=0.05, kink=0.16, kink_every=0.35)
            c = t.p[i] + out * l_ * 0.60 + Z * (rise * 0.75 + 0.03)
            lobes.append((c, (l_ * 0.44, l_ * 0.44, 0.15 + 0.05 * rng.random())))
        az += math.pi / 2 + rng.uniform(-0.35, 0.35)
        z += rng.uniform(0.34, 0.50) * (1 - 0.25 * f)
        n += 1
    top = t.p[tr[-1]]
    lobes.append((top + Z * 0.02, (0.34, 0.34, 0.26)))
    crown = G.Crown(lobes, zmin=first + 0.02)
    pts = crown.shell(rng, gap, inner=0.5, under=0.75)
    t.fill(pts, step=0.11, kill=0.13, infl=1.1, order=2, keep=0.6, trop=(0, 0, 0.12))
    t.radii(tip=0.0022, root=r0)
    feet(t, r0, 5, rng)
    dead_twigs(t, crown, 10, rng)
    t.sprays_on(pts, ["dog_a", "dog_b", "dog_c", "dog_d"], crown, size=size, out=0.30, light=0.10, faces=((0.55, -10, 14), (0.45, 45, 80)), near=lowest(pts, n_near))
    return Plan(t, mats("dog"), droop=0.35, wood=(3900, 1400, 320, 60), flat_z=3.2)


# ---------------------------------------------------------------- sarusuberi

def crape(rng, H=4.7, R=1.9, r0=0.040, stems=5, bloom=0.62, fists=2, shoot=(0.65, 1.15), n_near=55, single=False, knob=1.0, per=(7, 10)):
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
        zt = H * rng.uniform(0.54, 0.66)
        rr = R * rng.uniform(0.34, 0.52) * (0.35 if k == stems - 1 and stems > 3 else 1)
        e = np.array((math.cos(az) * rr, math.sin(az) * rr, zt))
        m = t.reach(st, e, polar(az, math.radians(rng.uniform(66, 80) if not single else rng.uniform(45, 65))), unit(np.array((math.cos(az) * 0.5, math.sin(az) * 0.5, 1))), order=1, branch=k + 1, step=0.09, wob=0.05,
                    kink=0.38, kink_every=0.30)
        ends.append((m[-1], az))
        for f in range(fists):                                                     # side arms, each with a fist
            i = m[int(len(m) * (0.50 + 0.22 * f + rng.uniform(-0.05, 0.05)))]
            a2 = az + (1 if f % 2 else -1) * rng.uniform(0.7, 1.4)
            l_ = R * rng.uniform(0.22, 0.42)
            m2 = t.limb(i, polar(a2, math.radians(rng.uniform(25, 55))), l_, order=1, step=0.08, trop=(0, 0, 0.8), wob=0.3, kink=0.35, kink_every=0.22, branch=k + 1)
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
    t.radii(tip=0.0022, root=r0 * 1.9 if not single else r0)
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
    for k, m in enumerate(shoots):
        nr = k in nearset
        for z in t.rope(m[1:-1], ["crape_d", "crape_e"], gap=0.120, size=(0.68, 0.98), rolls=1, spread=0.75, tilt=0.8, near=lambda p: nr):
            z["branch"] = k
        tip, dd = t.p[m[-1]], t.dir(m[-1])
        up = unit(np.cross(np.cross(dd, Z), dd))
        if rng.random() < bloom:
            c = ("crape_a", "crape_b", "crape_c")[int(rng.random() * 3)]
            t.spray(c, tip - dd * 0.16, dd, up, rng.uniform(0.95, 1.2), k, small=False)
            sd = unit(np.cross(dd, up))
            for w in (sd, unit(up * 0.6 + sd)):
                t.spray(("flower_a", "flower_b")[int(rng.random() * 2)], tip + dd * 0.055, dd, w, rng.uniform(0.85, 1.1), k, flower=True)
        else:
            for w in (up, unit(np.cross(dd, up))):
                t.spray(("crape_d", "crape_e")[k % 2], tip - dd * 0.12, dd, w, rng.uniform(0.75, 0.95), k)
    return Plan(t, mats("crape", CRAPE, SKIN), droop=0.25, wood=(4200, 1500, 330, 60), flat_z=3.0)


# ---------------------------------------------------------------- icho, young street tree

def ginkgo(rng, H=7.7, R=1.25, r0=0.085, first=2.35, limbs=27, n_near=30, storeys=7, gap=0.15):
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
            for j in range(rng.randint(1, 3)):                                     # side ropes
                a = m[rng.randint(len(m) // 3, len(m) - 2)]
                ropes.append(t.limb(a, unit(t.dir(a) + rand_unit(rng) * 0.9 + Z * 0.25), ln * rng.uniform(0.3, 0.5), order=2, step=0.09, trop=(0, 0, 0.8), wob=0.2, branch=k + 1))
        for j in range(rng.randint(2, 4)):                                         # sprouts round the last cut
            a = m[-1 - (j % 2)]
            ropes.append(t.limb(a, unit(polar(az + rng.uniform(-1.2, 1.2), math.radians(rng.uniform(45, 80)))), rng.uniform(0.30, 0.62) * (1 - 0.3 * f), order=3, step=0.10, trop=(0, 0, 0.5), wob=0.1, branch=k + 1))
    t.radii(tip=0.0028, root=r0)
    for i in tr:                                                                   # hardly any taper up to 60 % of the height
        h = t.p[i][2] / H
        t.r[i] = r0 * (1 - 0.28 * h) if h < 0.6 else r0 * (0.832 - 0.70 * ((h - 0.6) / 0.4) ** 1.2)
    feet(t, r0, 5, rng, reach=1.9)
    low_ = sorted(range(len(ropes)), key=lambda k: min(t.p[i][2] for i in ropes[k]))
    nr = {k for k in low_[:n_near]}
    for k, m in enumerate(ropes):
        first_ = 0.10 if t.order[m[0]] == 1 else 0.0
        t.rope([t.par[m[0]]] + m, ["gink_a", "gink_b", "gink_c"], gap=gap, size=(0.62, 1.0), rolls=2, spread=0.42, tilt=0.1, start=first_, near=(lambda p: True) if k in nr else None)
    t.rope([i for i in tr if t.p[i][2] > H * 0.70], ["gink_a", "gink_b", "gink_c"], gap=0.14, size=(0.8, 1.0), rolls=2, spread=0.3)
    for k in range(9):                                                             # tufts out of the trunk
        i = tr[rng.randint(5, int(len(tr) * 0.6))]
        az = rng.uniform(0, 6.28)
        t.spray("gink_c" if k % 2 else "gink_b", t.p[i] + polar(az, 0) * t.r[i] * 0.8, polar(az, 0.7), Z, rng.uniform(0.45, 0.65), 0)
    return Plan(t, mats("gink"), droop=0.30, wood=(3900, 1300, 300, 60), flat_z=3.6)


# ---------------------------------------------------------------- someiyoshino

def cherry(rng, H=6.0, R=2.7, r0=0.085, fork=1.45, edge=2.05, limbs=4, gap=0.235, n_near=75, size=(1.05, 1.4), wood=(4300, 1500, 330, 70), web=False, suckers=5, stubs=2, inner=0.55,
           second=2):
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
    lobes.append((np.array((0.1, 0.0, H - 0.25 - 0.3 * R * flat)), (R * 0.42, R * 0.42, R * 0.30 * flat + 0.05)))
    crown = G.Crown(lobes, zmin=edge)
    pts = crown.shell(rng, gap, inner=inner, under=0.45)
    t.fill(pts, step=0.13, kill=0.16, infl=1.5, order=2, keep=0.7, trop=(0, 0, 0.02))
    for k in range(stubs):                                                         # sawn off limbs
        i = tr[-3 - 2 * k] if k < 2 else tr[-1]
        m = t.limb(i, polar(rng.uniform(0, 6.28), rng.uniform(0.2, 0.8)), r0 * rng.uniform(1.5, 2.2), order=1, step=0.05, wob=0.0)
        t.cut(m[-1], r0 * rng.uniform(0.40, 0.55))
    t.radii(tip=0.0022, root=r0)
    feet(t, r0, 6, rng, reach=2.5)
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
    return Plan(t, mats("cher"), droop=0.75, wood=wood, flat_z=3.6)


# ---------------------------------------------------------------- kinmokusei and other clipped evergreens

def osmanthus(rng, H=4.8, R=1.35, r0=0.034, stems=4, bottom=1.35, gap=0.145, n_near=75, size=(0.92, 1.2), sp="osm", cell=("osm_a", "osm_b", "osm_c"), shape="egg", bark="smooth"):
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
    lobes = [(np.array((0, 0, zc)), (R * 0.86, R * 0.86, (H - bottom) * 0.50))]
    for k in range(7):                                                             # not a perfect egg: last year's cut left bulges
        a = k * 2.4 + az0
        f = rng.uniform(-0.6, 0.6)
        q = R * rng.uniform(0.36, 0.46)
        lobes.append((np.array((math.cos(a) * R * 0.52 * math.sqrt(1 - f * f * 0.8), math.sin(a) * R * 0.52 * math.sqrt(1 - f * f * 0.8), zc + f * (H - bottom) * 0.42)), (q, q, q * 1.05)))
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
    t.sprays_on(pts, list(cell), crown, size=size, out=0.25, light=0.55, faces=((0.15, 0, 20), (0.85, 55, 100)), near=lowest(pts, n_near))
    return Plan(t, mats(sp, WAX), droop=0.15, wood=(3300, 1200, 280, 50), flat_z=2.6)


SPECIES = {"zelkova": zelkova, "dogwood": dogwood, "crape": crape, "ginkgo": ginkgo, "cherry": cherry, "osmanthus": osmanthus}
_grown = {}


def species(name, rng, **k):
    return SPECIES[name](rng, **k)


def tree(name, grate=False, cls="tree", **k):
    """Builder of a piece: the seed gives the same tree in every level. grate: a street tree in its cast-iron grate."""
    def build(mb, rng, lod):
        key = (name, tuple(sorted(k.items())), rng.random())
        if key not in _grown:
            _grown[key] = species(name, rng, **k)
        if grate:
            import nature_fill as NF
            NF.tree_grate(mb)
        _grown[key].emit(mb, lod, total=[a - b - c for a, b, c in zip(PC.LIMITS[cls], (60, 30, 12, 4), [mb.tris()] * 4)])
        PC.openness(mb, bend=0.7, reach=2.0, rays=40 if lod < 2 else 24)
    return build


P = PC.Piece
PIECES = [
    P("Tree_StreetTree", "street_tree", tree("zelkova", True), "tree", collider="trunk"),
    P("Tree_StreetTree_B", "street_tree", tree("dogwood", True), "tree", collider="trunk"),
    P("Tree_StreetTree_C", "crape_myrtle", tree("crape", True), "tree", collider="trunk"),
    P("Tree_StreetTree_D", "street_tree", tree("ginkgo", True), "tree", collider="trunk"),
    P("Tree_StreetTree_E", "street_tree", tree("cherry", True), "tree", collider="trunk"),
    P("Tree_GardenTree", "garden_tree", tree("osmanthus"), "tree", collider="trunk"),
    P("Tree_GardenTree_B", "garden_tree", tree("crape", H=4.6, R=1.8, stems=4, knob=1.5, per=(6, 9), fists=1), "tree", collider="trunk"),
    P("Tree_Cherry", "cherry", tree("cherry", H=7.4, R=3.9, r0=0.17, fork=1.5, limbs=5, gap=0.30, size=(1.25, 1.7), wood=(6500, 2300, 480, 90), n_near=130, web=True, stubs=3, second=3, cls="landmark"), "landmark",
      collider="trunk"),
]
