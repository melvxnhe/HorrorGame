#!/usr/bin/env python3
"""tex_herbs.py - the picture set Plant_Herbs (2048 x 1024) of the wild herbs and climbers (family W; Design/AssetQuality/plants/results/herbs.md).

  /home/user/bpyvenv/bin/python Tools/world/plants/tex_herbs.py              the whole set (about a minute)
  ... tex_herbs.py --look [cell ...]                                         only the big preview of the finished set in /home/user/pw/work/herbs/look.png

Every leaf of the near meshes is a cell of its own (foot of the blade at 0, 0, tip to +y): pl_herbs.py bends it as geometry. Patches, sprays and whole stems are for the middle and far levels
and for the dark layer behind the leaves. The cells are laid out by pack(); their sizes follow from the size of the plant and the pixels per metre given here.
Sizes, colours and habits: research/grass_herbs_ground.md (S = section there); outlines after the photographs of the species (only looked at).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402

import atlas as A  # noqa: E402
import flowers as F  # noqa: E402
import leaves as L  # noqa: E402
from leaves import GOLDEN, frame_of, rng_of, unit  # noqa: E402

SET, SIZE = "Herbs", (2048, 1024)
_sp = L._sp
CORNER = lambda p: [p, p]                                   # noqa: E731  a doubled point is a sharp corner

# ---------------------------------------------------------------- species of this family that the library does not have
BUSH = _sp(name="bushkiller", points=[(0, 0), (0.30, 0.03), (0.70, 0.14), (0.95, 0.30), (1.0, 0.44), (0.88, 0.60), (0.60, 0.76), (0.30, 0.88), (0.10, 0.95), (0.02, 0.985), (0, 1)], length=0.078, ratio=0.47, teeth=11, tooth=0.0021,
           forward=0.9, pairs=8, angle=0.95, arch=0.55, loop=False, to_teeth=True, quilt=0.00060, groove=0.0005, midrib=0.0011, sec=0.0005, vein_top=0.30, top=(0.185, 0.262, 0.138), under=(0.33, 0.40, 0.26), gloss=0.45,
           petiole=0.006, holes=0.5, spots=1.2, wave=(0.0005, 0.002))                                                                                                        # yabugarashi, one leaflet (2.9)
TSUTA = _sp(name="tsuta", points=[(0, 0), (0.10, -0.06), (0.30, -0.10), (0.50, -0.03), (0.66, 0.12), (0.86, 0.30), (0.95, 0.44), (1.0, 0.62), (1.0, 0.62), (0.84, 0.585), (0.66, 0.55), (0.48, 0.545), (0.48, 0.545), (0.44, 0.68), (0.28, 0.83),
                                  (0.10, 0.95), (0.02, 0.99), (0, 1)], length=0.098, ratio=1.12, teeth=13, tooth=0.0034, tooth_from=0.12, forward=0.7, basal=(1.10, 1.75), vein_from=0.30, pairs=5, angle=0.75, arch=0.4,
            tert_size=0.005, quilt=0.00045, midrib=0.0014, sec=0.0007, top=(0.195, 0.280, 0.102), gloss=0.62, petiole=0.06, vein_top=0.36, holes=0.4)                                                                                        # tsuta (4.4)
SKUNK_W = _sp(name="skunkw", points=[(0, 0), (0.22, -0.045), (0.55, -0.07), (0.86, 0.0), (1.0, 0.15), (0.97, 0.30), (0.80, 0.48), (0.54, 0.66), (0.28, 0.81), (0.10, 0.92), (0.025, 0.975), (0, 1)], length=0.074, ratio=0.62,
              basal=(0.95,), pairs=5, vein_from=0.12, angle=0.95, arch=1.0, quilt=0.00042, top=(0.190, 0.282, 0.103), gloss=0.45, petiole=0.025, vein_top=0.33)              # hekusokazura, the broad form (2.10)
SKUNK_N = _sp(name="skunkn", points=[(0, 0), (0.35, -0.015), (0.75, 0.03), (0.97, 0.14), (1.0, 0.26), (0.88, 0.44), (0.62, 0.62), (0.36, 0.78), (0.15, 0.90), (0.04, 0.97), (0, 1)], length=0.080, ratio=0.38, pairs=6, angle=0.85,
              arch=1.0, quilt=0.00034, top=(0.187, 0.276, 0.100), gloss=0.45, petiole=0.015, vein_top=0.33)                                                                 # the narrow form of the same plant
KARA = _sp(name="karasu", points=[(0, 0), (0.09, -0.05), (0.17, -0.15), (0.35, -0.23), (0.60, -0.20), (0.80, -0.07), (0.92, 0.07), (1.0, 0.24), (0.97, 0.36), (0.82, 0.42), (0.71, 0.47), (0.69, 0.55), (0.64, 0.67), (0.46, 0.79), (0.23, 0.90),
                                    (0.07, 0.975), (0, 1)], length=0.086, ratio=1.14, teeth=19, tooth=0.0018, tooth_kind="crenate", basal=(0.80, 1.60), vein_from=0.24, pairs=4, angle=0.80, arch=0.22, loop=False, quilt=0.0008, groove=0.0009, top=(0.170, 0.245, 0.118), vein=(0.36, 0.42, 0.24),
           gloss=0.12, petiole=0.05, vein_top=0.38, holes=1.0, spots=2)                                                                                                  # karasu-uri, velvet, an open notch at the stalk and three to five shallow lobes (4.4)
KARA_H = dict(KARA, name="karasuheart", points=[(0, 0), (0.08, -0.06), (0.16, -0.17), (0.36, -0.25), (0.64, -0.20), (0.86, -0.04), (0.98, 0.14), (1.0, 0.29), (0.90, 0.46), (0.70, 0.62), (0.46, 0.77), (0.22, 0.90), (0.06, 0.98), (0, 1)], ratio=1.08, teeth=21)      # the heart form of the same plant
OXALIS = _sp(name="oxalis", points=[(0, 0), (0.30, 0.14), (0.66, 0.36), (0.93, 0.62), (1.0, 0.80), (0.86, 0.95), (0.58, 1.0), (0.28, 0.92), (0.10, 0.80), (0, 0.72)], length=0.0115, ratio=1.15, pairs=4, angle=0.6, sec=0.00012,
             midrib=0.0003, quilt=0.00005, groove=0.00012, net_relief=0, tert_relief=0, rim=0.00005, top=(0.215, 0.290, 0.115), gloss=0.2, petiole=0.0, holes=0.1, chew=0.05, spots=0.4, mottle=0.12, tip_dry=0, vein_to=0.6)      # katabami
OXALIS_RED = dict(OXALIS, name="oxalisred", top=(0.225, 0.172, 0.108), vein=(0.31, 0.25, 0.15), under=(0.28, 0.18, 0.15))                                               # aka-katabami of the hot joints (2.7)
SPURGE = _sp(name="spurge", a=0.85, b=0.5, length=0.0128, ratio=0.44, pairs=5, sec=0.00012, midrib=0.0003, quilt=0.00004, groove=0.00005, tert_relief=0, net_relief=0, rim=0.00005, top=(0.185, 0.248, 0.155), gloss=0.3, petiole=0.0006,
             petiole_r=0.0003, holes=0, chew=0, spots=0.2, tip_dry=0.05, edge=(0.42, 0.24, 0.22), edge_width=0.00015)                                                        # konishikiso (2.6)
HORSE = _sp(name="horse", a=0.9, b=0.95, length=0.080, ratio=0.145, pairs=7, angle=0.6, arch=0.7, quilt=0.00025, midrib=0.0010, sec=0.0003, teeth=5, tooth=0.0010, top=(0.212, 0.272, 0.146), under=(0.33, 0.38, 0.24), gloss=0.12,
            petiole=0.0, lay="spiral", tip_dry=0.6, age=0.15)                                                                                                               # oo-arechinogiku (2.8)
FLEA = _sp(name="flea", a=0.75, b=0.85, length=0.075, ratio=0.27, pairs=6, angle=0.7, arch=0.7, quilt=0.0003, teeth=5, tooth=0.0022, tooth_from=0.2, top=(0.215, 0.295, 0.120), gloss=0.2, petiole=0.004, lay="spiral", holes=0.6, spots=2)
LEAFLET_MUG = dict(ratio=0.86)
DEAD = (0.325, 0.235, 0.140)                                # a withered leaf


# ---------------------------------------------------------------- parts

def one(lf, fold=0.10, droop=0.10):
    """One blade nearly flat, foot at 0, 0: the picture for geometry; the mesh gives it its bend."""
    return [lf.mesh(8, 14, 1.0, fold=fold, droop=droop, curl=0.06, twist=0.0, sabre=0.05, seed=1, mirror=False)]


def dead(lf, k=1.0, sat=0.85):
    return L.tone(lf, mean=tuple(c * k for c in DEAD), spread=1.15, sat=sat)


def dot(p, r, col, **k):
    return F.ball(p, r, col, n=4, **k)


def star(c, d, r, n, col, eye, r_eye, cup=0.25, seed=0, frill=0.0):
    """Small corolla: n lobes round the direction d at c, a dark throat in the middle."""
    g = rng_of("star", seed)
    k = 6 * n
    a = np.linspace(0, 2 * math.pi, k, endpoint=False) + g.uniform(0, 6)
    ro = r * (0.70 + 0.30 * np.abs(np.cos((a - a[0]) * n / 2)) ** 0.7) * (1 + frill * g.normal(0, 1, k))
    R = frame_of(np.cross(d, [0.3, 1, 0.2]), d)
    ring = lambda q, z: np.stack([np.cos(a) * q, np.sin(a) * q, np.full(k, z)], 1)             # noqa: E731
    v = np.vstack([[[0, 0, -r * 0.45]], ring(np.full(k, r_eye), 0.0), ring(np.full(k, r_eye * 1.25), 0.02 * r), ring(ro, cup * r)]) @ R.T + np.asarray(c, float)
    f, col_ = [], [np.array(eye) * 0.45] + [eye] * k + [col] * (2 * k)
    i = np.arange(k)
    j = (i + 1) % k
    f.append(np.stack([np.zeros(k, int), 1 + i, 1 + j], 1))
    for s in (1, 1 + k):
        f += [np.stack([s + i, s + k + i, s + k + j], 1), np.stack([s + i, s + k + j, s + j], 1)]
    return A.Mesh(v, np.concatenate(f), None, F._solid(0.15), np.concatenate([np.array(col_, float), np.full((len(col_), 1), 0.7)], 1))


def skunk_cluster(seed, n=9):
    """Hekusokazura: a forked stalk with white-grey mealy tubes, some open with the wine-red throat, many closed like grains of rice (2.10)."""
    g = rng_of("skunkfl", seed)
    out = []
    W, R = (0.60, 0.58, 0.55), (0.27, 0.035, 0.075)
    hub = np.array([0, 0.0, 0.0])
    for i in range(n):
        a = g.uniform(-1.25, 1.25)
        d = unit((math.sin(a), math.cos(a) * 0.8 + 0.1, g.uniform(-0.1, 0.8)))
        p = hub + d * g.uniform(0.012, 0.026)
        out.append(L.tube([hub, (hub + p) / 2 + g.normal(0, 0.001, 3), p], 0.0007, 0.0005, (0.30, 0.31, 0.17)))
        out.append(dot(p, 0.0016, (0.31, 0.35, 0.18)))
        t = unit(d + (0, -0.5, 0.35) + g.normal(0, 0.35, 3))
        ln = g.uniform(0.0065, 0.0100)
        k = np.linspace(0, 1, 6)[:, None]
        op = g.random() < 0.45
        out.append(L.tube(p + t * ln * k, 0, 0, W, np.array(W) * 1.05, sides=8, mat=F._solid(0.12), through=0.6, radii=np.array([0.0009, 0.0014, 0.0017, 0.0018, 0.0019, 0.0019 if op else 0.0008])))
        if op:
            out.append(star(p + t * ln, unit(t + (0, 0, 0.6)), 0.0053, 5, (0.74, 0.71, 0.70), R, 0.0024, seed=(seed, i), frill=0.10))
        else:
            out.append(dot(p + t * ln, 0.0013, (0.55, 0.50, 0.48)))
    return out


def umbel(seed, r=0.046, order=3, flat=0.20, top=False):
    """Yabugarashi: flat forked umbrella; green buds, orange discs that fade to pink (2.9)."""
    g = rng_of("umbel", seed)
    out = []
    green, old = (0.44, 0.52, 0.25), (0.33, 0.38, 0.19)

    def fork(p, d, ln, lvl, rad):
        q = p + d * ln
        out.append(L.tube([p, (p + q) / 2 + g.normal(0, ln * 0.03, 3), q], rad, rad * 0.8, old, green))
        if lvl == 0:
            for i in range(int(g.integers(4, 7))):
                a = i * GOLDEN + g.uniform(0, 1)
                e = unit(np.array([math.cos(a), 0.9, math.sin(a)]) + g.normal(0, 0.2, 3))
                s = q + e * g.uniform(0.0030, 0.0055)
                out.append(L.tube([q, s], 0.00045, 0.0005, green))
                u = g.random()
                out.append(dot(s, 0.00165, np.array(green) * g.uniform(0.9, 1.15), squash=(1, 1.15, 1)))
                if u < 0.20:
                    c = (0.74, 0.34, 0.07) if u < 0.10 else (0.70, 0.40, 0.36)
                    out.append(F.ball(s + np.array([0, 0.0012, 0]), 0.00165, c, squash=(1, 0.5, 1), n=4))
            return
        n = 3 if lvl == order else 2 if g.random() < 0.6 else 3
        t0 = g.uniform(0, 6.28)
        for i in range(n):
            a = t0 + i * 2 * math.pi / n + g.normal(0, 0.18)
            e = unit(np.array([math.cos(a), 0.0, math.sin(a)]) * 1.0 + np.array([0, 0.62 if lvl == order else 0.42, 0]) + g.normal(0, 0.08, 3))
            fork(q, e, ln * (1.0 if lvl == order else 0.62) * g.uniform(0.85, 1.12), lvl - 1, rad * 0.72)
    fork(np.array([0.0, 0, 0]), unit((0.05, 1, 0)), r * 0.62, order, 0.0013)
    return A.moved(out, axis=(1, 0, 0), angle=math.pi / 2 - 0.12) if top else A.moved(out, axis=(1, 0, 0), angle=flat)


def daisy_head(seed, old=False, side=False, tired=0.0, bud=False):
    """Himejoon: narrow rays with gaps, a hint of lilac; tired = share of the rays that are gone; old = brown remains, bud = closed, green and lilac (S 4.3)."""
    g = rng_of("daisy_head", seed, tired, old, bud)
    p = F.petal_set("fleabane", 5, seed=seed, ppm=5200, ratio=0.10)
    if bud:
        q = F.daisy(p, n=26, r_disc=0.0026, rows=1, lift=1.30, scale=0.55, disc_col=(0.30, 0.36, 0.17), disc_in=(0.36, 0.40, 0.18), disc_n=50, seed=seed, stalk=0.018 if side else 0, stalk_r=0.0006, dome=0.9)
        q = [m.tint((0.88, 0.76, 0.92)) if k < 26 else m for k, m in enumerate(q)]
    elif old:
        q = F.daisy(p, n=16, r_disc=0.0036, rows=1, lift=0.9, disc_col=(0.33, 0.25, 0.12), disc_in=(0.42, 0.30, 0.10), disc_n=60, seed=seed, stalk=0.018 if side else 0, stalk_r=0.0006, droop=1.2, tint=(0.62, 0.55, 0.45))
    else:
        q = F.daisy(p, n=40, r_disc=0.0036, rows=2, inner=0.92, lift=0.06 - 0.25 * tired, disc_col=(0.66, 0.50, 0.05) if tired < 0.4 else (0.50, 0.35, 0.08), disc_in=(0.60, 0.52, 0.10), disc_n=70, seed=seed, stalk=0.022 if side else 0,
                    stalk_r=0.0006, droop=0.3 + 1.0 * tired)
        n = 40 + 35
        gone = {i for i in range(n) if g.random() < 0.12 + tired}
        q = [m.tint((0.955, 0.915, 1.0) if k < n and k % 3 == 0 else (1, 1, 1)) for k, m in enumerate(q) if k not in gone]
    return F.side(q, 0.35) if side else q


def tendril(seed, length=0.052, turns=2.6):
    """A tendril: straight, then a coil that found nothing or holds the wire."""
    g = rng_of("tendril", seed)
    p, a, out = np.array([0.0, 0, 0]), math.pi / 2, [np.array([0.0, 0, 0])]
    for i in range(14):
        a += g.normal(0, 0.05) + 0.012 * i
        p = p + np.array([math.cos(a), math.sin(a), 0]) * length / 14
        out.append(p)
    for i in range(int(turns * 14)):
        k = i / (turns * 14)
        a += 2 * math.pi / 14
        p = p + np.array([math.cos(a) + 0.10, math.sin(a) + 0.22, 0]) * 0.0030 * (1 - 0.55 * k)
        out.append(p)
    return [L.tube(np.array(out), 0.00075, 0.0004, (0.34, 0.42, 0.18), sides=5)]


def horse_panicle(seed, length=0.17, ripe=0.35, n=11):
    """Top of oo-arechinogiku: short side branches with bulbous heads, no rays; ripe ones are balls of buff wool (2.8)."""
    g = rng_of("horsep", seed)
    st = L.stem((0, 0, 0), (g.normal(0, 0.06), 1, 0), length, 0.0016, 0.0007, wobble=0.25, n=20, seed=(seed, "h"))
    G, B = (0.33, 0.37, 0.19), (0.56, 0.49, 0.36)
    out = [st.tube((0.36, 0.40, 0.21), G)]
    lf = L.leaf_set(HORSE, 4, seed=7, ppm=1870, length=0.030)

    def head(p, d, s):
        out.append(F.ball(p, 0.0026 * s, G, squash=(1, 1.0, 1.5), axis=d, n=5))
        if g.random() < ripe:
            for _ in range(26):
                e = unit(d * 0.6 + g.normal(0, 0.8, 3))
                q = p + d * 0.0022 * s
                out.append(F.hairs(q[None], (q + e * 0.0052 * s)[None], 0.00035, np.array(B) * 0.9, np.array(B) * 1.15, through=0.9))
        else:
            out.append(F.ball(p + d * 0.0032 * s, 0.0017 * s, (0.47, 0.45, 0.28), n=4))
    for i in range(n):
        t = 0.10 + 0.86 * i / n
        p, T, r = st.at(t * length)
        a = i * GOLDEN
        d = unit(T * 0.9 + np.array([math.cos(a), 0, math.sin(a)]) * 0.9)
        ln = length * (0.42 * (1 - t) + 0.08) * g.uniform(0.8, 1.2)
        s2 = L.stem(p, d, ln, 0.0008, 0.0005, light=0.3, towards=(0, 1, 0), wobble=0.3, n=8, seed=(seed, i))
        out.append(s2.tube(G))
        out += [m.frame(frame_of(unit(d + (0, -0.6, 0)), (0, 0.4, 1)), p) for m in L.stalked(lf[i % 4], g, g.uniform(0.6, 1.0), droop=0.6)]
        for k in range(max(2, int(ln / 0.010))):
            q, T2, _ = s2.at(ln * (1 - 0.8 * k / max(1, int(ln / 0.010))))
            e = unit(T2 + np.array([math.cos(k * GOLDEN), 0.4, math.sin(k * GOLDEN)]) * (0.0 if k == 0 else 0.9))
            q2 = q + e * (0.001 if k == 0 else 0.006)
            if k:
                out.append(L.tube([q, q2], 0.0004, 0.0004, G))
            head(q2, e, g.uniform(0.8, 1.1))
    p, T, _ = st.at(length)
    head(p, T, 1.0)
    return out


def raceme(seed, length=0.13, stage=(0.2, 0.5)):
    """Pokeweed: magenta axis, ribbed flat berries; below ripe and black, in the middle green, on top flowers (4.3). stage = where ripe ends and green ends."""
    g = rng_of("raceme", seed)
    M = (0.50, 0.085, 0.20)
    st = L.stem((0, 0, 0), (0, 1, 0), length, 0.0021, 0.0009, wobble=0.35, n=24, seed=(seed, "r"))
    out = [st.tube(M, (0.55, 0.22, 0.28))]
    n = int(length / 0.0026)
    for i in range(n):
        t = 0.12 + 0.88 * i / n
        p, T, _ = st.at(t * length)
        a = i * GOLDEN
        d = unit(np.array([math.cos(a), 0.25, math.sin(a)]) + g.normal(0, 0.1, 3))
        u = t + g.normal(0, 0.05)
        ln = 0.0075 * (1.1 - 0.5 * t)
        q = p + d * ln
        out.append(L.tube([p, q], 0.0006, 0.0006, M if u < stage[1] else (0.55, 0.30, 0.33)))
        if g.random() < 0.10:
            continue
        if u < stage[0]:
            out.append(F.ball(q + d * 0.003, 0.0040, (0.055, 0.030, 0.055) if g.random() < 0.7 else (0.20, 0.05, 0.10), squash=(1, 1, 0.75), axis=d, mat=F._solid(0.9), through=0.0))
        elif u < stage[1]:
            out.append(F.ball(q + d * 0.0022, 0.0032 * g.uniform(0.8, 1.05), (0.30, 0.38, 0.13), squash=(1, 1, 0.7), axis=d, mat=F._solid(0.55), through=0.2))
        else:
            out.append(star(q, d, 0.0028, 5, (0.70, 0.66, 0.62), (0.38, 0.46, 0.20), 0.0011, seed=(seed, i)))
    return out


def gourd_flower(seed, open_=1.0, petals=True):
    """Karasu-uri at night: a star of five broad white lobes, 2.2 cm long, and round it a net of much thinner and greyer threads that spring from the rim of the lobes, fork and curl at the ends (4.4). petals=False: the threads alone, for the second layer."""
    g = rng_of("gourd", seed)
    W, T = (0.86, 0.87, 0.85), (0.60, 0.62, 0.61)
    pet = L.leaf_set(_sp(name="gourdpetal", a=0.62, b=0.95, length=0.023, ratio=0.44, pairs=0, basal=(), tert_relief=0, net_relief=0.0, midrib=0.0006, quilt=0, top=W, vein=(0.66, 0.71, 0.60), under=W, gloss=0.1, through=0.6, holes=0,
                         chew=0, spots=0, tip_dry=0, dust=0, mottle=0.02, halo=0.02, age=0.0, vein_top=0.55), 3, seed=seed, ppm=2600)
    out, t0 = [], 0.3
    for i in range(5):
        a = t0 + i * 2 * math.pi / 5
        d = np.array([math.cos(a), math.sin(a), 0.10])
        if petals:
            out.append(pet[i % 3].mesh(3, 8, 1.0, fold=0.1, droop=0.15, seed=i).frame(frame_of(d, (0, 0, 1)), d * 0.002 + np.array([0, 0, 0.003])))
        for k in range(15):                                                                  # threads spring from the rim of each lobe, most of them near its tip
            s = (k / 14) * 2 - 1
            p = d * (0.010 + 0.013 * (1 - abs(s) ** 1.6)) + np.array([-d[1], d[0], 0]) * s * 0.0052
            e = unit(d + np.array([-d[1], d[0], 0]) * s * 1.25 + g.normal(0, 0.12, 3) * (1, 1, 0.5))
            ln = g.uniform(0.022, 0.034) * (0.9 + 0.2 * open_)

            def thread(p, e, ln, w, lvl):
                m = 5
                cv = g.normal(0, 0.16)
                for j in range(m):
                    q = p + e * ln / m
                    out.append(F.hairs(p[None], q[None], w, T, T, through=0.9, tip=0.92))
                    e = unit(e + np.array([-e[1], e[0], 0]) * (cv + (0.5 * np.sign(cv) if lvl == 0 and j > 2 else 0)) + g.normal(0, 0.08, 3) * (1, 1, 0.3))
                    p = q
                if lvl:
                    for z in (-1, 1):
                        thread(p, unit(e + np.array([-e[1], e[0], 0]) * z * g.uniform(0.3, 0.7)), ln * g.uniform(0.45, 0.7), w * 0.85, lvl - 1)
            thread(p, e, ln * 0.62, 0.00036, 1 if k % 2 else 0)
    if petals:
        out.append(F.ball((0, 0, 0.004), 0.0034, (0.66, 0.60, 0.30), n=6))
    return out


def gourd_fruit(seed=0):
    """Green egg with pale broken stripes: not yet red on 15 August."""
    n, k = 40, 48
    b, a = np.linspace(0, math.pi, n), np.linspace(0, 2 * math.pi, k + 1)
    R = 0.0175 * np.sin(b) ** 0.9 * (1 + 0.10 * np.cos(b))
    y = -0.052 * (1 - np.cos(b)) / 2
    v = np.stack([R[:, None] * np.cos(a), np.repeat(y[:, None], k + 1, 1), R[:, None] * np.sin(a)], -1)
    g = rng_of("fruit", seed)
    s = np.clip(np.cos(a * 10)[None] * 2.2 - 1.0 + 0.7 * L.noise(g, n, k + 1, 4), 0, 1)[..., None]
    c = (1 - s) * np.array([0.16, 0.24, 0.085]) + s * np.array([0.42, 0.48, 0.28])
    i = (np.arange(n - 1)[:, None] * (k + 1) + np.arange(k)[None]).reshape(-1)
    f = np.concatenate([np.stack([i, i + 1, i + k + 2], 1), np.stack([i, i + k + 2, i + k + 1], 1)])
    m = A.Mesh(v.reshape(-1, 3), f, None, F._solid(0.5), np.concatenate([c.reshape(-1, 3), np.full((n * (k + 1), 1), 0.1)], 1))
    return [m, L.tube([(0, 0, 0), (0.001, 0.010, 0), (0.0, 0.022, 0)], 0.0011, 0.0009, (0.30, 0.35, 0.16))]


def spike(seed, length=0.022):
    """Dokudami after bloom: a brown-green spike with four shrivelled brown bracts (2.4)."""
    g = rng_of("spike", seed)
    st = L.stem((0, 0, 0), (0.05, 1, 0), length + 0.016, 0.0009, 0.0011, n=10, seed=seed)
    out = [st.tube((0.33, 0.30, 0.16))]
    for i in range(130):
        p, T, _ = st.at(0.016 + length * i / 130)
        a = i * GOLDEN
        out.append(F.ball(p + np.array([math.cos(a), 0.1, math.sin(a)]) * 0.0020, 0.0011, np.array((0.36, 0.34, 0.17) if g.random() < 0.6 else (0.36, 0.25, 0.13)) * g.uniform(0.8, 1.2), n=3))
    b = L.tone(F.petal_set("bract", 3, seed=seed, ppm=3740), mean=(0.36, 0.26, 0.15))
    for i in range(3):
        a = i * 2.1 + 0.4
        out.append(b[i].mesh(3, 5, 0.62, fold=1.0, droop=1.6, seed=i).frame(frame_of((math.cos(a), -0.6, math.sin(a)), (0, 1, 0.2)), (0, 0.016, 0)))
    return out


def spathe(seed=0):
    """Commelina after noon: only the folded heart-shaped spathe between two leaves, a rag of melted blue here and there (4.2)."""
    lf = L.leaf(_sp(name="spathe", points=[(0, 0), (0.55, -0.10), (0.95, 0.10), (1.0, 0.30), (0.75, 0.58), (0.36, 0.84), (0.06, 0.985), (0, 1)], length=0.024, ratio=0.95, parallel=11, pairs=0, midrib=0.0004, ripple=0.00012, top=(0.245, 0.325, 0.145),
                    gloss=0.3, holes=0, spots=0.5, petiole=0.012), "s%s" % seed, 2600)
    g = rng_of("sp", seed)
    return A.moved(L.stalked(lf, g, 1.0, fold=0.95, droop=0.2), axis=(0, 1, 0), angle=0.9)


def tail(seed, length=0.15):
    """Spike of plantain: a rat-tail, no flowers (4.2)."""
    g = rng_of("tail", seed)
    st = L.stem((0, 0, 0), (0.06, 1, 0), length, 0.0010, 0.0008, wobble=0.3, n=26, seed=seed)
    out = [st.tube((0.34, 0.37, 0.18))]
    n = int(length * 0.62 / 0.00065)
    for i in range(n):
        p, T, _ = st.at(length * (0.38 + 0.62 * i / n))
        a = i * GOLDEN
        out.append(F.ball(p + np.array([math.cos(a), 0.25, math.sin(a)]) * 0.0018, 0.0012, np.array((0.32, 0.30, 0.15) if g.random() < 0.7 else (0.27, 0.18, 0.10)) * g.uniform(0.85, 1.15), n=3))
    return out


# ---------------------------------------------------------------- compound leaves and sprays

def three(leaflets, seed, r=0.0006, red=False):
    """A leaf of katabami or clover from above: three leaflets round the end of the stalk."""
    g = rng_of("three", seed)
    out = []
    for i in range(3):
        a = i * 2 * math.pi / 3 + g.normal(0, 0.08) + math.pi / 2 * 0
        d = np.array([math.sin(a), math.cos(a), 0.05])
        out.append(leaflets[int(g.integers(len(leaflets)))].mesh(4, 5, g.uniform(0.92, 1.05), fold=0.18, droop=0.1, seed=i).frame(frame_of(d, (0, 0, 1)), d * r))
    out.append(F.ball((0, 0, 0.0004), 0.0007, (0.36, 0.26, 0.16) if red else (0.34, 0.38, 0.18), n=4))
    return out


def spurge_spray(seed, length=0.125, side=7, mean=1.0):
    """Konishikiso: one branch pressed to the ground, seen from above: leaves in pairs in one plane, purple mark on the midrib, pink stem and knots of fruit (2.6)."""
    g = rng_of("spurge", seed)
    lf = [spot(q) for q in L.leaf_set(SPURGE, 7, seed=1, ppm=5200)]
    old = [spot(q) for q in L.leaf_set(SPURGE, 3, seed=4, ppm=5200, top=(0.275, 0.195, 0.130), age=0.2)]
    P = (0.40, 0.25, 0.20)
    out = []

    def shoot(p, d, ln, r, sd, sizes):
        st = L.stem(p, d, ln, r, r * 0.6, wobble=0.45, zigzag=0.05, n=max(8, int(ln / 0.006)), seed=(seed, sd), gravity=(0, 0, 0.001))
        st.p[:, 2] = np.clip(st.p[:, 2], -0.002, 0.004)
        out.append(st.tube(P, (0.36, 0.32, 0.19), sides=6))
        out.extend(L.leafy(st, lf * 5 + old, lay="opposite", spacing=0.0062, start=0.10, angle=1.05, sizes=sizes, facing=(0, 0, 1), flat=0.95, jitter=0.10, seed=(seed, sd), nu=3, nv=5, fold=0.12, droop=0.1))
        for i in range(int(ln / 0.0075)):
            q, T, _ = st.at(ln * (0.15 + 0.8 * i / max(1, int(ln / 0.0075))))
            for _ in range(3):
                out.append(F.ball(q + g.normal(0, 0.0011, 3) + (0, 0, 0.001), 0.0007, (0.50, 0.30, 0.27) if g.random() < 0.6 else (0.44, 0.40, 0.24), n=3))
        return st
    m = shoot((0, 0, 0), (g.normal(0, 0.1), 1, 0), length, 0.0006, 0, (0.7, 1.0, 1.0, 0.7))
    for i in range(side):
        t = 0.10 + 0.72 * i / side
        p, T, _ = m.at(t * length)
        a = 0.75 * g.uniform(0.85, 1.2) * (1 if i % 2 else -1)
        d = np.array([T[0] * math.cos(a) + T[1] * math.sin(a), T[1] * math.cos(a) - T[0] * math.sin(a), 0])
        shoot(p, d, length * (0.40 - 0.30 * t) * g.uniform(0.8, 1.25), 0.00045, i + 1, (0.7, 0.9, 0.95, 0.7))
    return out


def spot(lf):
    """The dark purple mark along the midrib of konishikiso."""
    m = lf.mat
    x0, y0, x1, y1 = lf.box
    h, w = m.top.shape[:2]
    X, Y = np.meshgrid(x0 + (np.arange(w) + 0.5) / w * (x1 - x0), y1 - (np.arange(h) + 0.5) / h * (y1 - y0))
    k = np.clip(1.4 - np.sqrt(((Y / lf.length - 0.45) / 0.24) ** 2 + (X / (lf.width * 0.17)) ** 2), 0, 1)[..., None] * 0.85
    top = m.top.copy()
    top[..., :3] = (top[..., :3] * (1 - k) + np.array([52, 22, 34]) * k).astype(np.uint8)
    n = A.Mat(top, m.under[..., :3], None, 0.5, 0.5, name=m.name + "spot")
    n.surf = m.surf
    return L.Leaf(n, lf.box, lf.rows, lf.sp, lf.name)


def bush_leaf(ls, seed, stalk=0.05, scale=1.0):
    """Yabugarashi: a foot-shaped leaf. The middle leaflet on its own stalk, the four others in two pairs that share a stalk (2.9), not a hand."""
    g = rng_of("bush", seed)
    out = [L.tube([(0, 0, 0), (0, stalk * 0.5, 0.003), (0, stalk, 0)], 0.0011, 0.0009, (0.31, 0.24, 0.17))]
    o = np.array([0, stalk, 0.0])

    def put(p, a, s, st=0.0):
        d = np.array([math.sin(a), math.cos(a), g.normal(0, 0.10)])
        if st:
            q = p + d * st
            out.append(L.tube([p, q], 0.0008, 0.0007, (0.31, 0.26, 0.17)))
            p = q
        lf = ls[int(g.integers(len(ls)))]
        out.extend(m.frame(frame_of(d, unit((g.normal(0, 0.2), g.normal(0, 0.2), 1))), p) for m in L.stalked(lf, g, s * scale, petiole=0.004, pitch=0.0, nu=4, nv=8))
        return p
    put(o, g.normal(0, 0.08), 1.0, 0.016)
    for z in (-1, 1):
        a = z * g.uniform(1.05, 1.25)
        p = o + np.array([math.sin(a), math.cos(a), 0]) * 0.010
        out.append(L.tube([o, p], 0.0009, 0.0008, (0.31, 0.26, 0.17)))
        put(p, z * g.uniform(0.80, 0.98), 0.74 * g.uniform(0.92, 1.05))
        put(p, z * g.uniform(1.85, 2.15), 0.56 * g.uniform(0.92, 1.05))
    return out


def leaves_of():
    """All leaf objects once (toned where the photographs ask for it)."""
    P = 1870
    iv, iy = [L.scan_leaf("ivy", i) for i in range(6)], [L.scan_leaf("ivy_young", i) for i in range(7)]
    d = {
        "ivy0": iv[0], "ivy1": iv[3], "ivy2": iv[4], "ivy3": iv[2],
        "ivyy0": L.tone(iy[0], mean=(0.225, 0.305, 0.115)), "ivyy1": L.tone(iy[5], mean=(0.205, 0.290, 0.105)), "ivyy2": L.tone(iy[2], mean=(0.245, 0.320, 0.125)),
        "ivyo": L.tone(iv[5], mean=(0.315, 0.275, 0.135), spread=0.9, sat=0.72),
    }
    t = L.leaf_set(TSUTA, 3, seed=1, ppm=1870)
    d.update(tsuta0=t[1], tsuta1=t[2], tsuta2=L.leaf(TSUTA, "9.1", 1870, length=0.052, top=(0.255, 0.235, 0.110), teeth=8, holes=0), tsuta3=L.leaf(TSUTA, "4.2", 1870, top=(0.330, 0.170, 0.095), age=0.3, holes=1.0, spots=6))
    d.update(skw0=L.leaf(SKUNK_W, "1.0", P), skw1=L.leaf(SKUNK_W, "1.1", P, holes=1.0), skw2=L.leaf(SKUNK_W, "1.3", P, length=0.084), skn0=L.leaf(SKUNK_N, "5.0", P), skn1=L.leaf(SKUNK_N, "5.2", P),
             sky=L.leaf(SKUNK_W, "2.1", P, length=0.040, top=(0.235, 0.320, 0.130), spots=0, holes=0), sko=L.tone(L.leaf(SKUNK_W, "9.0", P, age=0.55, holes=1.6, spots=7), sat=0.80))
    d.update(bush0=L.leaf(BUSH, "1.4", P), bush1=L.leaf(BUSH, "1.2", P, holes=1.5), bush2=L.leaf(BUSH, "5.0", P, ratio=0.60, length=0.050), bush3=L.leaf(BUSH, "3.0", P, length=0.045, top=(0.225, 0.215, 0.125), gloss=0.8, holes=0, spots=0),
             busho=L.tone(L.leaf(BUSH, "8.0", P, age=0.6, holes=2.0, spots=7), sat=0.72))
    K = 1300
    d.update(kudzu0=L.leaf("kudzu", "1.0", K), kudzu1=L.leaf("kudzu", "1.2", K, ratio=0.80, skew=0.45, holes=2.5), kudzu2=L.leaf("kudzu", "2.1", K, holes=5.0, chew=1.5, spots=6, skew=0.35), kudzuy=L.leaf("kudzu", "3.0", K, length=0.070, top=(0.250, 0.325, 0.145), holes=0.3),
             kudzuo=L.tone(L.leaf("kudzu", "5.0", K, age=0.65, holes=3.0, spots=9, tip_dry=1.0), sat=0.75))
    d.update(kara0=L.leaf(KARA, "1.1", K), kara1=L.leaf(KARA, "1.3", K, holes=3.0, spots=7, chew=1.6), kara2=L.leaf(KARA_H, "2.1", K, holes=1.4, spots=3))
    dk = dict(ppm=P)
    d.update(doku0=L.leaf("dokudami", "1.0", **dk), doku1=L.leaf("dokudami", "1.2", **dk), doku2=L.leaf("dokudami", "7.1", top=(0.245, 0.248, 0.122), spots=20, age=0.3, tip_dry=0.6, **dk), doku3=L.tone(L.leaf("dokudami", "8.0", age=0.7, spots=9, **dk), sat=0.75),
             doku4=L.leaf("dokudami", "3.1", top=(0.170, 0.250, 0.115), edge=(0.24, 0.26, 0.12), **dk), doku5=dead(L.leaf("dokudami", "8.3", age=0.5, spots=4, chew=1.0, **dk)))
    d.update(mug0=L.leaf("mugwort", "1.0", P, **LEAFLET_MUG), mug1=L.leaf("mugwort", "1.2", P, **LEAFLET_MUG), mug2=L.leaf("mugwort", "2.1", P, length=0.050, ratio=0.62, top=(0.240, 0.315, 0.165)), mug3=L.leaf("mugwort", "1.4", P, top=(0.37, 0.40, 0.31), vein=(0.46, 0.48, 0.38), spots=0),
             mugo=L.tone(L.leaf("mugwort", "6.0", P, age=0.75, tip_dry=1.0, spots=5), sat=0.78), mugd=dead(L.leaf("mugwort", "6.1", P, age=0.4)))
    d.update(horse0=L.leaf(HORSE, "1.0", P), horse1=L.leaf(HORSE, "1.2", P), horsed=dead(L.leaf(HORSE, "3.0", P, age=0.5)), flea0=L.leaf(FLEA, "1.0", P), flea1=L.leaf(FLEA, "1.2", P), gold0=L.leaf("lance", "1.0", P, top=(0.190, 0.268, 0.120)), gold1=L.leaf("lance", "1.1", P, length=0.095, spots=3))
    d.update(comm0=L.leaf("commelina", "1.1", P, length=0.068), comm1=L.leaf("commelina", "1.2", P, length=0.068, mines=1.5, tip_dry=0.9), poke0=L.leaf("pokeweed", "1.0", K), poke1=L.leaf("pokeweed", "1.1", K, holes=1.0, age=0.3))
    d.update(plan0=L.leaf("plantain", "1.1", P, length=0.075, dust=0.5), plan1=L.leaf("plantain", "1.2", P, length=0.075, dust=0.5, holes=2.5))
    d.update(dry0=L.scan_leaf("hornbeam_dry", 1, scale=0.8), dry1=L.scan_leaf("hornbeam_dry", 3, scale=0.8))
    for k, m in MEAN.items():
        up = next((q for n, q in VINES.items() if k.startswith(n)), 1.0)
        m = tuple(q * up for q in m) if isinstance(m, tuple) else m * up
        d[k] = L.tone(d[k], gain=m, sat=1.05) if isinstance(m, float) else L.tone(d[k], mean=m, sat=1.04)
    for k, (sky, side_) in SKY.items():
        d[k] = sheen(d[k], sky, side_)
    for k in d:                                                          # _Gloss of the material is that of ivy (0.36); the others are duller by their picture
        d[k] = duller(d[k], next((q for n, q in GLOSS.items() if k.startswith(n)), 0.55))
    return d


GLOSS = {"ivyo": 0.5, "ivy": 0.95, "tsuta": 0.9, "bush": 0.85, "skw": 0.7, "skn": 0.7, "poke": 0.7}
SKY = {"ivy0": (0.24, 1), "ivy2": (0.20, -1), "tsuta0": (0.16, 1), "bush0": (0.14, -1)}            # leaves with the sheen of the sky painted on one half: in shade and in probe light gloss does not show


def copy_of(lf, top=None, surf=None):
    m = lf.mat
    n = A.Mat(m.top if top is None else top, m.under[..., :3], None, 0.5, 0.5, m.relief, m.under_gloss, m.name)
    n.surf = m.surf if surf is None else surf
    return L.Leaf(n, lf.box, lf.rows, lf.sp, lf.name)


def duller(lf, k):
    s = lf.mat.surf.copy()
    s[..., 3] = np.clip(s[..., 3] * k, 0, 255).astype(np.uint8)
    return copy_of(lf, surf=s)


def sheen(lf, k, side_=1):
    """Pale blue-grey light of the sky on one half of the blade, soft, weaker over the veins and towards the rim."""
    t = lf.mat.top.copy()
    h, w = t.shape[:2]
    x0, y0, x1, y1 = lf.box
    X, Y = np.meshgrid(x0 + (np.arange(w) + 0.5) / w * (x1 - x0), y1 - (np.arange(h) + 0.5) / h * (y1 - y0))
    c, r = lf.width * 0.24 * side_, max(lf.width, 1e-4)
    q = np.exp(-(((X - c) / (0.20 * r)) ** 2 + ((Y / lf.length - 0.42) / 0.34) ** 2))
    a = t[..., :3].astype(np.float32) / 255
    g = a @ np.array([0.3, 0.59, 0.11], np.float32)
    q = (q * k * np.clip(1.25 - 0.6 * np.abs(g / max(g[t[..., 3] > 127].mean(), 1e-3) - 1), 0.3, 1.2))[..., None]
    t[..., :3] = np.clip((a * (1 - q) + np.array([0.47, 0.55, 0.53], np.float32) * q) * 255 + 0.5, 0, 255).astype(np.uint8)
    return copy_of(lf, top=t)


# Mean colour of the green leaves (or a factor), set by eye beside main's climbers and weeds, whose leaves are 0.27 to 0.29 bright: ours were 0.20 to 0.25 and read as black by day.
# G / R 1.25 to 1.5: below 1.17 the shader takes a leaf for a dry one and lets it turn gold beside a warm lantern (AQ-B7).
VINES = {"ivy": 1.08, "bush": 1.13, "tsuta": 1.08, "skw": 1.16, "skn": 1.16, "sky": 1.16, "kara": 1.13}       # the climbers of the walls once more lighter: by day they were 0.71 to 0.85 of main's
MEAN = {
    **{"ivy%d" % i: tuple(c * k for c in (0.166, 0.252, 0.134)) for i, k in ((0, 1.14), (1, 0.92), (2, 0.96), (3, 1.02))}, "ivyy0": (0.275, 0.365, 0.135), "ivyy1": (0.250, 0.345, 0.125), "ivyy2": (0.290, 0.385, 0.145),
    "bush0": (0.206, 0.292, 0.148), "bush1": (0.250, 0.328, 0.160), "bush2": (0.234, 0.312, 0.150), "bush3": (0.268, 0.318, 0.165), "tsuta0": 1.18, "tsuta1": 1.02, "tsuta2": (0.285, 0.345, 0.140), "tsuta3": (0.330, 0.235, 0.120), "skw0": 1.00, "skw1": 1.20, "skw2": 1.10, "skn0": 1.22, "skn1": 1.06, "sky": 1.08,
    "kara0": (0.212, 0.302, 0.138), "kara1": (0.240, 0.324, 0.142), "kara2": (0.186, 0.274, 0.134), "kudzu0": 1.20, "kudzu1": 1.02, "kudzu2": 1.12, "kudzuy": 1.06, "doku0": (0.246, 0.305, 0.140), "doku1": (0.242, 0.306, 0.138), "doku4": (0.222, 0.300, 0.140),
    "comm0": 1.13, "comm1": 1.08, "gold0": 1.12, "gold1": 1.12, "horse0": (0.252, 0.322, 0.168), "horse1": (0.256, 0.328, 0.172),
}


STEMS = {"green": (0.32, 0.36, 0.17), "bark": (0.30, 0.235, 0.165), "wine": (0.36, 0.205, 0.165), "pink": (0.47, 0.27, 0.23), "poke": (0.42, 0.105, 0.175), "straw": (0.42, 0.34, 0.21), "olive": (0.32, 0.30, 0.18), "ribbed": (0.38, 0.41, 0.22)}


def scenes():
    """{cell: (scene, pixels per metre, options)}"""
    lv = leaves_of()
    S = {k: (one(v), 1700, {}) for k, v in lv.items()}
    for k in lv:
        if k.startswith(("kudzu", "poke")):
            S[k] = (S[k][0], 1150, {})
        elif k.startswith(("tsuta", "kara")):
            S[k] = (S[k][0], 1350, {})
        elif k.startswith(("dry", "gold", "plan", "mug")):
            S[k] = (S[k][0], 1450, {})
    ox, oxr, cl = L.leaf_set(OXALIS, 5, seed=1, ppm=5200), L.leaf_set(OXALIS_RED, 5, seed=1, ppm=5200), L.leaf_set("clover", 5, seed=1, ppm=3740, length=0.013)
    S["ox0"], S["ox1"] = (three(ox, 1), 2500, {}), (three(oxr, 2, red=True), 2500, {})
    S["clover0"] = (three(cl, 3), 2200, {})
    S["spurge0"], S["spurge1"] = (spurge_spray(1), 2100, {}), (spurge_spray(2, 0.105, 6), 2100, {})
    S["skfl0"], S["skfl1"] = (skunk_cluster(1, 11), 2300, {}), (skunk_cluster(4, 9), 2300, {})
    S["umb_top"], S["umb_side"] = (umbel(1, top=True), 1500, {"thin": 0.3}), (umbel(3), 1500, {"thin": 0.3})
    S["flea_f"], S["flea_g"] = (daisy_head(1), 2800, {"thin": 0.3}), (daisy_head(5, tired=0.42), 2600, {"thin": 0.3})
    S["flea_b"], S["flea_o"] = (daisy_head(2, side=True, bud=True), 2000, {"thin": 0.4}), (daisy_head(3, old=True, side=True), 2000, {"thin": 0.4})
    S["tendril"] = (tendril(1), 1150, {"thin": 0.7})
    S["hpan0"], S["hpan1"] = (horse_panicle(1, ripe=0.15), 1250, {"thin": 0.5}), (horse_panicle(2, ripe=0.65), 1250, {"thin": 0.5})
    S["rac0"], S["rac1"] = (raceme(1, 0.14, (0.45, 0.8)), 1500, {}), (raceme(2, 0.10, (-0.1, 0.35)), 1500, {})
    S["gfl"], S["gthr"], S["gfruit"] = (gourd_flower(1), 1500, {"thin": 1.0}), (gourd_flower(2, petals=False), 1150, {"thin": 1.0}), (gourd_fruit(), 1300, {})
    S["dspike"], S["spathe"], S["ptail"] = (spike(1), 1700, {}), (spathe(1), 1700, {}), (tail(1), 1100, {"thin": 0.4})
    # ---- patches for the dark layer and the far levels
    g = lambda *n: [lv[k] for k in n]                                    # noqa: E731
    vine = dict(vine_col=STEMS["bark"])
    S["p_ivy"] = (L.wall_patch(g("ivy0", "ivy1", "ivy3", "ivy2", "ivyy1", "ivy0", "ivy1", "ivyo") + [L.scan_leaf("ivy", 1)], 0.50, 0.50, n=240, seed=2, vines=5, rough=0.30, scale=(0.45, 0.85), **vine), 520, {})
    S["p_tsuta"] = (L.wall_patch(g("tsuta0", "tsuta1", "tsuta0", "tsuta2"), 0.55, 0.55, n=95, seed=3, vines=3, rough=0.30, scale=(0.5, 1.0), face=0.5, fan=0.35, depth=0.06, **vine), 440, {})
    S["p_skunk"] = (L.wall_patch(g("skw0", "skw1", "skw2", "skn0", "skn1", "sky", "sko", "skn0", "skw0"), 0.50, 0.50, n=165, seed=4, vines=6, vine_col=STEMS["olive"], rough=0.35, scale=(0.6, 1.0), face=0.6, fan=0.6, depth=0.06)
                    + [m for i in range(9) for m in A.moved(skunk_cluster(20 + i), (rng_of("pf", i).uniform(-0.17, 0.17), rng_of("pf", i, 1).uniform(-0.17, 0.17), 0.065))], 520, {})
    bl = [bush_leaf(g("bush0", "bush1", "bush0", "bush2"), i, stalk=0.04) for i in range(8)] + [bush_leaf(g("busho"), 99, stalk=0.04), bush_leaf(g("bush3"), 98, stalk=0.03, scale=0.8)]
    S["p_bush"] = (L.wall_patch(bl, 0.62, 0.62, n=66, seed=5, vines=5, vine_col=STEMS["wine"], rough=0.25, scale=(0.55, 1.0), face=0.6, fan=0.7, depth=0.07)
                   + [m for i in range(5) for m in A.moved(umbel(30 + i, flat=0.75), (rng_of("pu", i).uniform(-0.2, 0.2), rng_of("pu", i, 1).uniform(-0.18, 0.2), 0.08))], 430, {})
    kl = [L.trifoliate(g("kudzu0", "kudzu1", "kudzu2", "kudzu1", "kudzu0"), seed=i, stalk=0.09, back=1.2, side=0.92) for i in range(9)] + [L.trifoliate(g("kudzuo", "kudzu2"), seed=50, stalk=0.09, back=1.2)]
    S["p_kudzu"] = (L.wall_patch(kl, 0.85, 0.85, n=52, seed=6, vines=3, vine_col=(0.33, 0.31, 0.17), scale=(0.55, 0.95), depth=0.12, fan=0.7, rough=0.20, face=0.6), 320, {})
    S["p_kara"] = (L.wall_patch(g("kara0", "kara1", "kara2", "kara0", "kara2"), 0.52, 0.52, n=75, seed=7, vines=4, vine_col=STEMS["green"], rough=0.35, scale=(0.5, 1.0), face=0.6, fan=0.5, depth=0.06), 380, {})
    dl = g("doku4", "doku1", "doku4", "doku0", "doku1", "doku4", "doku2", "doku4", "doku1", "doku3")
    S["c_doku"] = (A.moved(L.clump(dl, stems=30, radius=0.13, height=0.20, seed=4, spacing=0.030, start=0.15, light=(0, 0.7, 0.9), flat=0.65, scale=0.80, col=STEMS["wine"]), axis=(1, 0, 0), angle=0.30), 620, {"foot": True})
    S["t_doku"] = (L.wall_patch(dl, 0.34, 0.34, n=125, seed=8, vines=0, rough=0.35, scale=(0.5, 1.0), face=0.5, fan=1.6, depth=0.05), 560, {})
    ml = g("mug0", "mug1", "mug2", "mug0", "mug1", "mug2", "mug3", "mugo")
    S["c_mug"] = (A.moved(L.clump(ml, stems=17, radius=0.10, height=0.40, seed=5, spacing=0.020, start=0.12, light=(0, 0.75, 0.7), flat=0.5, scale=0.78, sizes=(0.9, 1.0, 0.8, 0.45), col=(0.31, 0.27, 0.17), r=0.0022), axis=(1, 0, 0), angle=0.2), 520, {"foot": True})
    hl, hd = g("horse0", "horse1"), g("horsed")
    # whole stems for the tall herbs
    S["s_horse"] = (stem_herb(hl, hd, 1.10, 1, 0.0115, (0.55, 1.0, 0.85, 0.40), top=lambda s: horse_panicle(s, 0.24, ripe=0.35, n=15), col=STEMS["ribbed"]), 330, {"foot": True, "thin": 0.4})
    S["s_gold"] = (stem_herb(g("gold0", "gold1"), hd, 1.10, 2, 0.0125, (0.7, 1.0, 1.0, 0.6), col=(0.33, 0.33, 0.18), angle=1.15), 330, {"foot": True, "thin": 0.4})
    S["s_flea"] = (fleabane(3, g("flea0", "flea1"), 0.62), 430, {"foot": True, "thin": 0.5})
    S["s_poke"] = (L.twig(g("poke0", "poke1", "poke0"), length=0.42, spacing=0.055, side=4, side_len=0.55, seed=4, lay="spiral", bark=STEMS["poke"], tip=(0.45, 0.20, 0.22), sizes=(1.0, 1.0, 0.8, 0.45), depth=0.3, scale=0.85)
                   + [m for i, (x, y) in enumerate(((0.10, 0.20), (-0.12, 0.26), (0.03, 0.36))) for m in A.moved(A.moved(raceme(40 + i, 0.12, (0.35, 0.7)), axis=(0, 0, 1), angle=2.6 + 0.5 * i), (x, y, 0.08))], 400, {})
    S["c_comm"] = (A.moved(L.clump(g("comm0", "comm1", "comm0"), stems=20, radius=0.12, height=0.20, seed=6, spacing=0.034, start=0.10, lean=0.9, light=(0, 0.7, 0.8), flat=0.5, lay="alternate", sag=1.1, zigzag=0.12, col=(0.33, 0.33, 0.17), r=0.0019), axis=(1, 0, 0), angle=0.3),
                   560, {"foot": True})
    pl = g("plan0", "plan1")
    S["r_plan"] = (L.rosette(pl, 11, seed=2, rise=(1.0, 0.12), petiole=0.035) + [m for i in range(4) for m in A.moved(A.moved(tail(5 + i, 0.12), axis=(1, 0, 0), angle=0.7), axis=(0, 0, 1), angle=i * 1.7)], 640, {"thin": 0.3})
    S["r_ox"] = (carpet([three(ox, 10 + i) for i in range(5)] + [three(oxr, 20 + i, red=True) for i in range(2)], 0.085, 95, 3), 1100, {})
    S["r_oxr"] = (carpet([three(oxr, 20 + i, red=True) for i in range(5)] + [three(ox, 10)], 0.070, 70, 4), 1100, {})
    S["r_clo"] = (carpet([three(cl, 30 + i) for i in range(6)], 0.12, 85, 5), 760, {})
    S["r_spu"] = ([m for i in range(9) for m in A.moved(spurge_spray(60 + i, 0.075 + 0.035 * ((i * 7) % 5) / 4, 5), axis=(0, 0, 1), angle=i * 0.70 + 0.2 * (i % 3), d=(0, 0, 0.0008 * i))], 900, {})
    return S


def stem_herb(ls, dead_, height, seed, spacing, sizes, top=None, col=(0.36, 0.40, 0.21), angle=0.95):
    """One tall stem: a bottle brush of narrow leaves in a dense spiral that hang down, dead ones on the lowest part (2.8, 4.3)."""
    g = rng_of("tallstem", seed)
    st = L.stem((0, 0, 0), (0.02, 1, 0), height * (0.80 if top else 1.0), 0.0034, 0.0016, wobble=0.18, n=60, seed=seed)
    out = [st.tube(col)]
    n = int(st.length * 0.95 / spacing)
    for i in range(n):
        t = 0.05 + 0.95 * i / n
        old = t < 0.26 + 0.05 * g.normal()
        if old and g.random() < 0.45:
            continue
        p, T, r = st.at(t * st.length)
        a = i * GOLDEN
        d = unit(np.array([math.cos(a), 0, math.sin(a)]) * math.sin(angle) + T * (math.cos(angle) if not old else -0.9))
        s = float(np.interp(t, np.linspace(0, 1, len(sizes)), sizes)) * g.uniform(0.85, 1.15) * (0.75 if old else 1)
        q = (dead_ if old else ls)[int(g.integers(len(dead_ if old else ls)))]
        out += [m.frame(frame_of(d, unit(T + (0, 0, 0.5))), p) for m in L.stalked(q, g, s, droop=g.uniform(0.7, 1.5), nu=2, nv=7)]
    if top:
        p, T, _ = st.at(st.length)
        out += A.moved(top(seed + 5), tuple(p))
    return out


def fleabane(seed, ls, height):
    """Himejoon: leaning ribbed stem, few narrow leaves, the last third forked, open and finished heads side by side (4.3)."""
    g = rng_of("fleab", seed)
    st = L.stem((0, 0, 0), (0.12, 1, 0), height * 0.72, 0.0022, 0.0013, wobble=0.35, n=30, seed=seed)
    out = [st.tube((0.35, 0.40, 0.20))]
    out += L.leafy(st, ls, lay="spiral", spacing=0.030, start=0.06, angle=0.9, sizes=(1.0, 0.9, 0.7, 0.45), facing=(0, 0.6, 0.8), flat=0.35, seed=seed, end_leaf=False)
    heads = [daisy_head(50), daisy_head(51, tired=0.4), daisy_head(60, old=True), daisy_head(61, bud=True)]
    for i in range(9):
        p, T, r = st.at(st.length * (0.58 + 0.42 * (i + 1) / 9))
        a = i * GOLDEN
        d = unit(np.array([math.cos(a) * 0.75, 1.0, math.sin(a) * 0.6]))
        s2 = L.stem(p, d, height * g.uniform(0.12, 0.30), 0.0010, 0.0006, light=0.35, towards=(0, 1, 0), wobble=0.4, n=12, seed=(seed, i))
        out.append(s2.tube((0.35, 0.40, 0.20)))
        for k in range(3):
            q, T2, _ = s2.at(s2.length * (1 - 0.22 * k))
            e = unit(T2 + np.array([math.cos(k * 2.2 + i), 0.2, math.sin(k * 2.2 + i)]) * (0 if k == 0 else 0.8))
            q2 = q + e * (0.0 if k == 0 else 0.022)
            if k:
                out.append(L.tube([q, q2], 0.0005, 0.0005, (0.35, 0.40, 0.20)))
            R = frame_of(np.cross(unit(e + (0, 0.2, 0.7)), (1, 0.1, 0)), unit(e + (0, 0.2, 0.7)))
            out += [m.frame(R, q2) for m in heads[int(g.integers(4))]]
    return out


def carpet(units, r, n, seed):
    """Leaves of a low mat from above, denser in the middle, frayed at the rim."""
    g = rng_of("carpet", seed)
    out = []
    for i in range(n):
        a, q = i * GOLDEN + g.normal(0, 0.25), math.sqrt((i + 0.5) / n) * g.uniform(0.86, 1.10)
        u = units[int(g.integers(len(units)))]
        R = A.rotation((0, 0, 1), g.uniform(0, 6.28)) @ A.rotation((1, 0, 0), g.normal(0, 0.28))
        s = g.uniform(0.62, 1.08)
        p = (q * r * math.cos(a), q * r * math.sin(a), 0.02 * (1 - q) + g.uniform(0, 0.008))
        out += [m.scale(s).frame(R, p) for m in u]
    return out


# ---------------------------------------------------------------- layout

def pack(sizes, W, H):
    """Cells (name -> (w, h)) into W x H, bottom-left by skyline, tall ones first; None if they do not fit. All on multiples of 4 (one block of BC7)."""
    sky = [(0, 0, W)]                                                    # x, y, width
    out = {}
    for n in sorted(sizes, key=lambda k: (-sizes[k][1], -sizes[k][0], k)):
        w, h = sizes[n]
        best = None
        for i, (x, _, _) in enumerate(sky):
            if x + w > W:
                continue
            y, left, j = 0, w, i
            while left > 0:
                y = max(y, sky[j][1])
                left -= sky[j][2]
                j += 1
            if y + h <= H and (best is None or (y + h, x) < best[:2]):
                best = (y + h, x, y)
        if best is None:
            return None
        _, x, y = best
        out[n] = (x, y, w, h)
        new = []
        for a, b, c in sky:
            if a + c <= x or a >= x + w:
                new.append((a, b, c))
                continue
            if a < x:
                new.append((a, b, x - a))
            if a + c > x + w:
                new.append((x + w, b, a + c - x - w))
        new.append((x, y + h, w))
        new.sort()
        sky = [new[0]]
        for s in new[1:]:
            if s[1] == sky[-1][1]:
                sky[-1] = (sky[-1][0], s[1], sky[-1][2] + s[2])
            else:
                sky.append(s)
    return out


PAD = 5
# Last correction of a cell, measured on the bench (ROUND2B: green to red of a plant 1.20 to 1.40 by day, 0.75 to 0.90 beside a warm lantern; brightness by day 0.9 or more of main's):
# prefix -> (share of the surplus of green over red that stays, gain).
TEMPER = {"ivyo": (1.0, 1.0), "ivy": (1.0, 1.05), "p_ivy": (1.0, 1.05), "kara": (0.60, 1.15), "p_kara": (0.60, 1.15), "tsuta": (0.95, 1.0), "p_tsuta": (0.95, 1.0), "bush": (1.25, 1.0), "p_bush": (1.25, 1.0)}


def temper(name):
    """post function of Atlas.cell: G : R of the green pixels becomes 1 + (G : R - 1) x k with the same luma, then the gain; brown and red parts keep their hue."""
    k, gain = next((v for q, v in TEMPER.items() if name.startswith(q)), (1.0, 1.0))
    if (k, gain) == (1.0, 1.0):
        return None

    def post(rgb, s, a):
        r, g = rgb[..., 0], rgb[..., 1]
        q = g / np.maximum(r, 1e-3)
        q2 = 1 + (q - 1) * k
        r2 = (0.299 * r + 0.587 * g) / (0.299 + 0.587 * q2)
        return np.clip(np.where((q > 1)[..., None], np.dstack([r2, r2 * q2, rgb[..., 2]]), rgb) * gain, 0, 1).astype(np.float32), s, a
    return post


def main():
    S = scenes()
    box = {n: A.bounds(A.flatten(s[0])) for n, s in S.items()}

    def sizes(k):
        d = {}
        for n, (_, ppm, o) in S.items():
            (x0, y0, _), (x1, y1, _) = box[n]
            y0 = 0.0 if o.get("foot") else y0
            d[n] = tuple(int(math.ceil((v * ppm * k + 2 * PAD) / 4)) * 4 for v in (x1 - x0, y1 - y0))
        d["stems"] = (128, 256)
        return d
    lo, hi = 0.5, 1.6
    for _ in range(12):                                                  # as large as they fit
        m = (lo + hi) / 2
        lo, hi = (m, hi) if pack(sizes(m), *SIZE) else (lo, m)
    R = pack(sizes(lo), *SIZE)
    print("scale of the cells %.3f, filled %.0f %%" % (lo, 100 * sum(r[2] * r[3] for r in R.values()) / (SIZE[0] * SIZE[1])))
    at = A.Atlas(SET, SIZE, R)
    for n in S:
        sc, ppm, o = S[n]
        (x0, y0, _), (x1, y1, _) = box[n]
        p = ppm * lo
        x, y, w, h = R[n]
        cy0 = -PAD / p if o.get("foot") else (y0 + y1) / 2 - h / 2 / p
        cx = (x0 + x1) / 2
        at.cell(n, sc, window=(cx - w / 2 / p, cy0, cx + w / 2 / p, cy0 + h / p), thin=o.get("thin", 0.0), post=temper(n))
    at.strip("stems", None, L.stem_strip(tuple(STEMS.values()), seed=3, w=256, h=512, kinds=["bark" if k in ("bark", "straw") else "green" for k in STEMS]))
    at.save(sheet=False)
    look()


def look(only=(), out="/home/user/pw/work/herbs/look.png"):
    from PIL import Image
    d = os.path.join(A.TEX, "Plant_" + SET)
    im = Image.open(os.path.join(d, "Plant_%s_Color.png" % SET))
    bg = Image.new("RGB", im.size, (110, 112, 115))
    bg.paste(im, (0, 0), im.split()[3])
    bg = bg.point(lambda v: min(255, int(v * 1.5)))
    if only:
        C = A.load_cells(SET)
        ps = [bg.crop((c.d["px"][0], c.d["px"][1], c.d["px"][0] + c.d["px"][2], c.d["px"][1] + c.d["px"][3])) for c in (C[n] for n in only)]
        ps = [p.resize((p.width * 3, p.height * 3), Image.LANCZOS) for p in ps]
        bg = Image.new("RGB", (sum(p.width for p in ps), max(p.height for p in ps)), (110, 112, 115))
        x = 0
        for p in ps:
            bg.paste(p, (x, 0))
            x += p.width
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bg.save(out)
    print(out)


if __name__ == "__main__":
    if "--look" in sys.argv:
        look([a for a in sys.argv[1:] if not a.startswith("-")])
    else:
        main()
