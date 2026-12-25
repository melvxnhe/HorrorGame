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


def low(z=2.9, r=None):
    return lambda p: p[2] < z


# ---------------------------------------------------------------- keyaki

def zelkova(rng, H=6.4, R=2.0, r0=0.062, fork=2.15, edge=2.75, stems=5, gap=0.20, near_z=3.0, n_near=80, cards=None):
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
        lobes.append((np.array((math.cos(az) * R * 0.30, math.sin(az) * R * 0.30, H - 0.22 - q * rng.uniform(0.9, 1.35))), (q, q, q), az))
    for k in range(3):                                                             # low ones at the edge, never over the whole round
        az = az0 + 0.4 + k * 2.2 + rng.uniform(-0.4, 0.4)
        q = R * rng.uniform(0.26, 0.32)
        lobes.append((np.array((math.cos(az) * R * 0.72, math.sin(az) * R * 0.72, edge + q * 0.9 + rng.uniform(0, 0.35))), (q, q, q * 0.8), az))
    starts = [tr[-4], tr[-3], tr[-2], tr[-1], lead[0], lead[1], lead[2], lead[3], lead[4]]
    order = sorted(range(len(lobes)), key=lambda i: lobes[i][0][2])
    limbs = []
    for n, i in enumerate(order):
        c, q, az = lobes[i]
        st = starts[min(len(starts) - 1, n * len(starts) // len(order))]
        el = math.radians(rng.uniform(48, 58) if n < 6 else rng.uniform(62, 74))
        b = len(limbs) + 1
        end = unit(np.array((math.cos(az), math.sin(az), 0)) * 0.9 + Z * (0.35 if c[2] > H * 0.55 else 0.1))
        limbs.append(t.reach(st, c + end * q[0] * 0.25, polar(az + rng.uniform(-0.25, 0.25), el), end, order=1, branch=b, step=0.15, pull=0.9, wob=0.045, kink=0.12))
    crown = G.Crown([(c, q) for c, q, _ in lobes], zmin=edge - 0.15)
    pts = crown.shell(rng, gap, inner=0.62, under=0.55)
    t.fill(pts, step=0.13, kill=0.16, infl=1.4, order=2, keep=0.7, trop=(0, 0, 0.10))
    t.radii(tip=0.0021, root=r0)
    feet(t, r0, 5, rng)
    near = sorted(range(len(pts)), key=lambda i: pts[i][2])[:n_near]
    nearset = {tuple(np.round(pts[i], 4)) for i in near}
    t.sprays_on(pts, ["zel_a", "zel_b", "zel_c", "zel_d"], crown, size=(0.95, 1.25), out=0.40, light=0.10, tilt=0.30, near=lambda p: tuple(np.round(p, 4)) in nearset)
    return Plan(t, mats("zel"), droop=0.55, wood=(4400, 1500, 330, 70), cards=(None, None, 370, 85))


SPECIES = {"zelkova": zelkova}
_grown = {}


def species(name, rng, **k):
    return SPECIES[name](rng, **k)


def street(name, **k):
    """A tree in its cast-iron grate: the seed gives the same tree in every level."""
    def build(mb, rng, lod):
        import nature_fill as NF
        key = (name, tuple(sorted(k.items())), rng.random())
        if key not in _grown:
            _grown[key] = species(name, rng, **k)
        NF.tree_grate(mb)
        _grown[key].emit(mb, lod)
        PC.openness(mb, bend=0.7, reach=2.0, rays=40 if lod < 2 else 24)
    return build


P = PC.Piece
PIECES = [
    P("Tree_StreetTree", "street_tree", street("zelkova"), "tree", collider="trunk"),
]
