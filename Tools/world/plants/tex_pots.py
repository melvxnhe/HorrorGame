#!/usr/bin/env python3
"""tex_pots.py - pictures of the family pots (Design/AssetQuality/plants/orders/pots.md): Plant_Pots (2048 x 1024, colour + surf: single leaves, blades, stems, flowers, fruit, and small whole plants for
the far level) and Plant_PotWare (1024 x 1024, colour: the pots themselves, pots_ware.py).

  /home/user/bpyvenv/bin/python Tools/world/plants/tex_pots.py                 everything
  ... tex_pots.py ware | leaves | far                                           one part (far = whole plants photographed from the meshes of pl_pots.py; needs the leaves)
  ... tex_pots.py goya0 taro1 ...                                               single cells again
Leaves: outline and veins of leaves.py, one leaf per cell, flat, its foot at 0, 0 and its tip up; the mesh bends it. Sizes: 1 texture pixel per screen pixel at the nearest place of a player's eye
(climbers 0.5 m, pots 1.2 m). Botany and colours: research/flowers_pots_crops.md chapters 3, 6 and 7 (mid-August).
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import atlas as A  # noqa: E402
import flowers as F  # noqa: E402
import leaves as L  # noqa: E402
import pots_ware as W  # noqa: E402
from atlas import Mat, Mesh  # noqa: E402
from leaves import fbm, mix, noise, rng_of, smooth  # noqa: E402

SIZE = (2048, 1024)
PAD = 4
FAR = {}                                                            # name -> (w, h): filled from pl_pots.FAR_CELLS

# shield of the taro: round lobes behind the stalk, broad shoulders, a short point (half outline; 1 = half the width, y from the stalk = 0 to the tip = 1)
TARO = [(0, -0.36), (0.07, -0.46), (0.24, -0.62), (0.46, -0.68), (0.70, -0.60), (0.90, -0.38), (1.0, -0.06), (0.97, 0.22), (0.84, 0.48), (0.62, 0.70), (0.36, 0.87), (0.14, 0.96), (0.03, 0.995), (0, 1)]

# ---------------------------------------------------------------- species that leaves.py does not have (fields of leaves.SPECIES)
OWN = {
    "goya": ("goya", dict(length=0.066, lobes=dict(lobes=(0.66, 0.86, 1.0, 1.0, 1.0, 0.86, 0.66), angles=(-2.42, -1.62, -0.80, 0, 0.80, 1.62, 2.42), spread=(0.50, 0.53, 0.53, 0.54, 0.53, 0.53, 0.50), bay=0.36, sharp=1.9, foot=0.05),
                          teeth=24, tooth=0.0050, tooth_kind="serrate", forward=0.2, double=0.0, top=(0.262, 0.345, 0.128), vein=(0.46, 0.52, 0.27), vein_top=0.55, quilt=0.0007, through=0.66)),
    "taro": ("taro", dict(points=TARO, heart=0.0, ratio=1.20, ratio_sd=0.04, length=0.260, basal=(), pairs=0, sec=0.0028, midrib=0.0050, vein=(0.42, 0.50, 0.33), vein_top=0.50, quilt=0.0022, ripple=0.0006, top=(0.205, 0.300, 0.160),
                          gloss=0.22)),
    "mame": ("vinca", dict(length=0.075, ratio=0.62, a=0.55, b=0.85, tail=0.03, pairs=6, top=(0.220, 0.300, 0.125), gloss=0.28, quilt=0.0004, holes=1.5, midrib=0.0012, vein_top=0.35, petiole=0.004)),
    "okra": ("snakegourd", dict(length=0.170, lobes=dict(lobes=(0.62, 0.86, 1.0, 0.86, 0.62), angles=(-1.55, -0.74, 0, 0.74, 1.55), spread=(0.44, 0.40, 0.38, 0.40, 0.44), bay=0.36, sharp=0.80, foot=0.08), teeth=34, tooth=0.0050,
                                top=(0.205, 0.290, 0.130), gloss=0.30, holes=1.5, midrib=0.0020, sec=0.0009)),
    "cucumber": ("snakegourd", dict(length=0.130, lobes=dict(lobes=(0.70, 0.84, 1.0, 0.84, 0.70), angles=(-1.6, -0.75, 0, 0.75, 1.6), spread=(0.85, 0.70, 0.70, 0.70, 0.85), bay=0.74, sharp=0.9, foot=0.22), teeth=40, tooth=0.0022,
                                    top=(0.205, 0.285, 0.130), stipple=0.8, spots=6, holes=1.0)),
    "shiso": ("salvia", dict(length=0.085, ratio=0.74, teeth=17, tooth=0.0042, tooth_kind="serrate", tail=0.08, quilt=0.0010, groove=0.0009, top=(0.190, 0.275, 0.110), gloss=0.25, holes=3.0, chew=0.6)),
    "kiku": ("mugwort", dict(length=0.062, ratio=0.74, top=(0.170, 0.245, 0.115), under=(0.36, 0.40, 0.30), teeth=9, tooth=0.0014, gloss=0.25)),
    "crassula": ("vinca", dict(length=0.048, ratio=0.55, a=0.95, b=0.42, pairs=0, midrib=0.0003, vein_top=0.1, quilt=0.0, net=0.0, top=(0.180, 0.265, 0.110), edge=(0.42, 0.13, 0.09), edge_width=0.0016, gloss=0.75, through=0.12, spots=0.6, holes=0,
                                    chew=0, tip_dry=0, age=0.05)),
    "citrus": ("hibiscus", dict(length=0.068, ratio=0.46, teeth=0, a=0.7, b=0.8, basal=(), pairs=7, top=(0.165, 0.245, 0.085), gloss=0.85, spots=2, chew=0.7, quilt=0.0002, through=0.36)),
    "oleander": ("lance", dict(teeth=0, a=0.80, b=0.95, length=0.120, ratio=0.170, pairs=26, angle=1.15, arch=0.12, sec=0.00022, midrib=0.0016, quilt=0.00008, groove=0.0004, top=(0.185, 0.250, 0.110), vein=(0.44, 0.50, 0.26), vein_top=0.55, gloss=0.50, petiole=0.005, through=0.40)),
    "hibi": ("hibiscus", dict(length=0.082, ratio=0.70, teeth=9, tooth=0.0050, top=(0.170, 0.275, 0.085), gloss=0.80, holes=0.5)),
    "imo": ("morning_glory", dict(shape="simple", points=L.HEART, length=0.095, ratio=0.92, lobes=None, basal=(0.5, 1.1), pairs=3, vein=(0.34, 0.26, 0.18), top=(0.200, 0.285, 0.115), gloss=0.35, holes=2.0)),
}


def leaf(sp, seed, ppm=1870, **k):
    base, own = OWN.get(sp, (sp, {}))
    return L.leaf(base, "pots.%s.%s" % (sp, seed), ppm, **{**own, **k})


def flat(lf, nu=6, nv=12, **k):
    """The leaf as it lies in the picture: no bend (the mesh bends it)."""
    a = dict(fold=0.0, droop=0.0, curl=0.0, wave=0.0, twist=0.0, sabre=0.0, seed=1, mirror=False)
    a.update(k)
    return lf.mesh(nu, nv, **a)


GREEN = dict(age=0.10, holes=0.6, chew=0.5)
TIRED = dict(age=0.75, holes=2.0, chew=1.0, spots=9, tip_dry=1.2)
DRY = dict(top=(0.300, 0.215, 0.125), vein=(0.40, 0.31, 0.19), under=(0.36, 0.28, 0.18), age=0.3, tip_dry=1.5, spots=8, chew=2.0, holes=2.0, gloss=0.12, through=0.30)


def compound(kind, seed, length=0.23, big_k=1.0, bare=0.24, **k):
    """Tomato: a feather of uneven, lobed, limp leaflets on a hairy rib, air between the pairs, small ones in the gaps. The pairs stand at bare + (1 - bare) x 0, 1/3, 2/3: pots_mesh hangs each on its own hinge."""
    r = rng_of("comp", kind, seed)
    big = [leaf("tomato", "%s%d" % (seed, i), **{**dict(length=0.066, ratio=0.52, a=0.50, b=0.95, tooth=0.0105, double=0.30, teeth=4, forward=0.55, quilt=0.0011), **k}) for i in range(4)]
    out = L.pinnate(big, pairs=3, length=length, seed=("pots", seed), r=0.0019, col=k.get("petiole_col", (0.33, 0.40, 0.17)), angle=1.26, sizes=(0.74 * big_k, 1.02 * big_k, 0.98 * big_k), stalk=bare, sag=0.0, fold=0.22, droop=0.10, curl=0.3, twist=0.0)
    for t in (0.40, 0.655, 0.86):
        for s in (1, -1):
            a = s * r.uniform(1.1, 1.5)
            out += [m.frame(L.frame_of((math.sin(a), math.cos(a), 0), (0, 0, 1)), (0, length * t, 0.001)) for m in L.stalked(big[int(r.integers(4))], r, r.uniform(0.16, 0.32), fold=0.1, droop=0.0)]
    return out


def fruit_ball(p, R, col, low=None, axis=(0, 1, 0), n=14):
    """A smooth fruit with a little form in its colour (probe light has no direction): lighter above, darker below and at the edge, one soft spot of sky. axis = where its stalk is."""
    a, b = np.linspace(0, 2 * math.pi, 2 * n + 1), np.linspace(-math.pi / 2, math.pi / 2, n + 1)
    x = np.stack([np.cos(b)[:, None] * np.cos(a), np.cos(b)[:, None] * np.sin(a), np.sin(b)[:, None] * np.ones_like(a)], -1).reshape(-1, 3)
    up, front = x[:, 1], x[:, 2]
    c = mix(np.broadcast_to(np.asarray(low if low is not None else col, float), x.shape), col, smooth(-0.7, 0.6, x @ L.unit(np.asarray(axis, float))))
    c = c * (0.80 + 0.17 * up + 0.10 * np.clip(front, 0, 1))[:, None]
    h = np.clip(x @ L.unit((-0.42, 0.55, 0.75)), 0, 1) ** 26
    c = np.clip(c + 0.30 * h[:, None], 0, 0.9)
    k = 2 * n + 1
    i = (np.arange(n)[:, None] * k + np.arange(k - 1)[None]).reshape(-1)
    f = np.concatenate([np.stack([i, i + 1, i + k + 1], 1), np.stack([i, i + k + 1, i + k], 1)])
    return Mesh(x * R * [1.0, 0.94, 1.0] + np.asarray(p, float), f, None, Mat.flat((1, 1, 1), 0.10, 0.9), np.concatenate([c, np.ones((len(x), 1))], 1))


def calyx(seed=0, size=0.017, col=(0.215, 0.300, 0.115)):
    """Six narrow sepals that turn back, a stump of stalk; seen from the stalk."""
    sep = L.leaf_set("lance", 3, seed=("cal", seed), ppm=5200, length=size, ratio=0.20, petiole=0, top=col)
    r = rng_of("calx", seed)
    out = []
    for i in range(6):
        a = i * 1.047 + r.normal(0, 0.12)
        out.append(sep[i % 3].mesh(3, 7, r.uniform(0.8, 1.1), droop=-r.uniform(0.1, 0.6), sabre=r.normal(0, 0.5), seed=i).frame(L.frame_of((math.cos(a), math.sin(a), 0.12), (0, 0, 1)), (0.001 * math.cos(a), 0.001 * math.sin(a), 0)))
    out.append(L.tube([(0, 0, 0), (0.001, 0.001, 0.007)], 0.0017, 0.0013, (0.30, 0.37, 0.15)))
    return out


def truss(seed=0, n=10):
    """Cherry tomatoes as they ripen from the stem outwards: red, orange, yellow, green on a bent rib, each on its elbow with its green star. Foot at 0, 0, hangs down (the picture stands on its head in the mesh)."""
    r = rng_of("truss", seed)
    pts = np.array([(0.012 * math.sin(2.2 * t), -0.155 * t, 0.0) for t in np.linspace(0, 1, 12)])
    out = [L.tube(pts, 0.0021, 0.0011, (0.30, 0.37, 0.15))]
    cols = [((0.60, 0.085, 0.040), (0.50, 0.060, 0.035)), ((0.62, 0.150, 0.045), (0.56, 0.085, 0.040)), ((0.66, 0.330, 0.070), (0.62, 0.200, 0.050)), ((0.50, 0.480, 0.150), (0.54, 0.420, 0.120)), ((0.330, 0.430, 0.165), (0.400, 0.500, 0.230))]
    for i in range(n):
        t = 0.16 + 0.84 * i / (n - 1)
        q = pts[min(11, int(t * 11))]
        s = 1 if i % 2 else -1
        R = r.uniform(0.0125, 0.0150) * (1.0 - 0.28 * max(0, t - 0.6) / 0.4)
        c = q + np.array([s * (R * 0.95 + 0.004), -0.006 - 0.3 * R, 0.006 * (1 if i % 3 else -1)]) if i < n - 1 else q + np.array([0, -R, 0])
        g = min(4, max(0, int(t * 4.6 + r.normal(0, 0.45))))
        ax = L.unit(np.array([-s * 0.55, 0.85, 0.25]))
        k = c + ax * R * 0.92
        out.append(L.tube([q, (q + k) / 2 + [0, 0.003, 0.002], k], 0.0009, 0.0011, (0.30, 0.37, 0.15)))
        out.append(fruit_ball(c, R, cols[g][0], cols[g][1], ax))
        out += [m.scale(0.80 * R / 0.014).frame(L.frame_of(np.cross(ax, (0.2, 0.1, 1)), ax), k) for m in A.flatten(calyx(seed + i, 0.0135))]
    turn = np.diag([-1.0, -1.0, 1.0])                                            # foot at 0, 0 and growing to +y in the picture; the mesh points it to the ground
    return [m.frame(turn, (0, 0, 0)) for m in A.flatten(out)]


def tomato_spray(seed):
    """A piece of a tomato plant as one looks into it: two stems, eight limp feathers that hang over each other, one of them yellow. 44 x 46 cm, its middle at 0, 0."""
    r = rng_of("tospray", seed)
    fresh = [compound("t", "s%s%d" % (seed, i), bare=0.12, big_k=1.12, age=0.15, spots=2, holes=0.4) for i in range(3)] + [compound("t", "s%sy" % seed, bare=0.12, big_k=1.1, age=0.6, spots=8, top=(0.255, 0.300, 0.100))]
    out = [L.tube([(-0.03, -0.24, -0.05), (0.0, -0.05, -0.045), (0.02, 0.12, -0.04), (0.01, 0.20, -0.03)], 0.0050, 0.0036, (0.28, 0.35, 0.15)),
           L.tube([(-0.005, -0.06, -0.04), (-0.07, 0.02, -0.03), (-0.10, 0.12, -0.02)], 0.0034, 0.0022, (0.29, 0.36, 0.15))]
    n = 15
    for i in range(n):
        q = math.sqrt((i + 0.3) / n)
        a = i * L.GOLDEN + 0.6 * seed + r.normal(0, 0.12)
        c = np.array([0.080 * q * math.cos(a), 0.085 * q * math.sin(a) + 0.03, -0.035 + 0.050 * i / n])
        d = L.unit((math.cos(a) * 0.9, math.sin(a) * 0.7 - 0.45, 0.10))
        m = fresh[3 if i == 4 + seed else int(r.integers(3))]
        f = L.frame_of(d, (r.normal(0, 0.25), 0.35 + r.normal(0, 0.2), 1.0))
        k = r.uniform(0.66, 0.92)
        out += [q2.scale(k).frame(f, c) for q2 in A.flatten(m)]
    return out


def bean_spray(seed):
    """Green soya: leaves of three on their stalks, before the stems. 26 x 26 cm."""
    r = rng_of("mspray", seed)
    ls = [leaf("mame", "s%d" % i, 1300) for i in range(4)] + [leaf("mame", "sy", 1300, top=(0.265, 0.325, 0.110), **TIRED)]
    out = []
    n = 13
    for i in range(n):
        q, a = 0.092 * math.sqrt((i + 0.4) / n), i * L.GOLDEN
        c = np.array([q * math.cos(a), q * math.sin(a), 0.03 * i / n])
        d = L.unit((math.cos(a), math.sin(a) - 0.35, 0.1))
        out.append(L.tube([(0.2 * c[0], c[1] - 0.09, -0.03), 0.6 * c + [0, -0.03, -0.01], c], 0.0014, 0.0010, (0.30, 0.37, 0.16)))
        nn = np.array([r.normal(0, 0.2), 0.3 + r.normal(0, 0.2), 1.0])
        for w in (0.0, 1.3, -1.3):
            dd = np.array([d[0] * math.cos(w) - d[1] * math.sin(w), d[0] * math.sin(w) + d[1] * math.cos(w), 0.05])
            out.append(ls[4 if i == 3 else int(r.integers(4))].mesh(4, 8, r.uniform(0.75, 1.0), seed=i).frame(L.frame_of(dd, nn), c + dd * 0.006))
    return out


VINCA_W = ((0, (0.60, 0.10, 0.25)), (0.12, (0.62, 0.20, 0.33)), (0.24, (0.74, 0.70, 0.68)), (1, (0.78, 0.77, 0.74)))
VINCA_P = ((0, (0.52, 0.06, 0.20)), (0.14, (0.60, 0.10, 0.28)), (0.30, (0.74, 0.30, 0.48)), (1, (0.78, 0.40, 0.56)))


def vinca_flower(stops, seed):
    return F.simple_flower("vinca", 5, 1.0, seed=2, petals=F.petal_set("vinca", 5, seed=seed, ppm=5200, stops=stops, ratio=1.48))       # broad: the limb is a closed disc


def vinca_spray(seed, stops):
    """Periwinkle from the front above: glossy leaves in pairs and open flowers over them. 20 x 18 cm."""
    r = rng_of("vspray", seed)
    ls = [leaf("vinca", "v%d" % i, 2000) for i in range(4)]
    out = []
    for i in range(62):
        q, a = 0.088 * math.sqrt((i + 0.4) / 62), i * L.GOLDEN
        c = np.array([q * math.cos(a), 0.86 * q * math.sin(a), 0.028 * (i % 7) / 7 - 0.02])
        d = L.unit((math.cos(a) + r.normal(0, 0.5), math.sin(a) + r.normal(0, 0.5), 0.35))
        out.append(ls[i % 4].mesh(3, 6, r.uniform(0.8, 1.15), seed=i).frame(L.frame_of(d, (0.5 * math.cos(a), 0.3 + 0.4 * math.sin(a), 1.0)), c))
    fl = vinca_flower(stops, "sp%s" % seed)
    for i in range(6):
        q, a = 0.076 * math.sqrt((i + 0.5) / 6), i * L.GOLDEN + 0.9
        nn = L.unit((0.42 * q / 0.074 * math.cos(a) + r.normal(0, 0.12), 0.18 + 0.32 * q / 0.074 * math.sin(a), 1.0))      # they look at the eye: steep ones were pink scraps
        R = L.frame_of(np.cross(nn, (math.cos(i * 1.7), math.sin(i * 1.7), 0.1)), nn)
        out += [m.scale(r.uniform(0.95, 1.12)).frame(R, (q * math.cos(a), 0.86 * q * math.sin(a) + 0.006, 0.030)) for m in A.flatten(fl)]
    return out


def marigold_spray(seed):
    """Marigold cushion from the front above: feather leaves over each other, three heads. 20 x 18 cm."""
    r = rng_of("mrspray", seed)
    ls = [marigold_leaf("c%d" % i) for i in range(3)]
    out = []
    for i in range(34):
        q, a = 0.050 * math.sqrt((i + 0.4) / 34), i * L.GOLDEN
        c = np.array([q * math.cos(a), 0.86 * q * math.sin(a), 0.022 * (i % 6) / 6 - 0.02])
        d = L.unit((math.cos(a) + r.normal(0, 0.45), math.sin(a) + r.normal(0, 0.45), 0.25))
        out += [m.scale(r.uniform(0.75, 1.05)).frame(L.frame_of(d, (0.4 * math.cos(a), 0.3 + 0.3 * math.sin(a), 1.0)), c) for m in A.flatten(ls[i % 3])]
    for i, (x, y) in enumerate(((-0.036, 0.022), (0.030, 0.040), (0.018, -0.030))):
        nn = L.unit((x * 8, 0.5 + y * 6, 1.0))
        out += [m.scale(0.92).frame(L.frame_of(np.cross(nn, (1, 0.2, 0.1)), nn), (x, y, 0.034)) for m in A.flatten(F.marigold(5 + i, "orange", stalk=0.01))]
    return out


def leaf_spray(sp, seed, n, R, k, ppm=1300):
    """Body of a leafy pot plant: n leaves of sp over each other, R = half its width, its middle at 0, 0."""
    r = rng_of("lspray", sp, seed)
    ls = [leaf(sp, "ls%d" % i, ppm) for i in range(4)]
    out = []
    for i in range(n):
        q, a = R * 0.72 * math.sqrt((i + 0.4) / n), i * L.GOLDEN
        d = L.unit((math.cos(a) + r.normal(0, 0.4), math.sin(a) - 0.5 + r.normal(0, 0.3), 0.15))
        out.append(ls[i % 4].mesh(4, 8, k * r.uniform(0.8, 1.15), seed=i).frame(L.frame_of(d, (0.5 * math.cos(a), 0.35, 1.0)), (q * math.cos(a), q * math.sin(a), 0.030 * (i % 5) / 5)))
    return out


def rolled(seed=0):
    """Hibiscus of this morning, rolled up for good; foot down."""
    m = asagao_bud(("hib", seed), "red")
    return [m[0].tint((1.05, 0.42, 0.42)).scale((2.6, 1.25, 2.6))] + [q.scale((1.3, 0.55, 1.3)) for q in m[1:]]


def rag(sp, seed, n=5, length=0.15):
    """A dead leaf that hangs: brown, rolled, crumpled; foot up at 0, 0 after the mesh has turned it."""
    r = rng_of("rag", sp, seed)
    ls = [leaf(sp, "%sd%d" % (seed, i), **DRY) for i in range(3)]
    st = L.stem((0, 0, 0), (0.1, 1, 0), length, 0.0014, 0.0007, wobble=0.5, seed=("rag", seed))
    out = [st.tube((0.33, 0.25, 0.15), (0.27, 0.20, 0.12))]
    for i in range(n):
        p, d, _ = st.at(length * (0.25 + 0.75 * i / max(1, n - 1)))
        a = (1 if i % 2 else -1) * r.uniform(0.2, 0.7)
        m = ls[i % 3].mesh(4, 8, r.uniform(0.7, 1.0) * length / 0.15 * 0.055 / ls[i % 3].length, fold=r.uniform(0.7, 1.3), droop=r.uniform(0.5, 1.8), curl=r.uniform(-1, 1.6), wave=0.004, twist=r.uniform(-1.2, 1.2), seed=i)
        out.append(m.frame(L.frame_of((math.sin(a), math.cos(a), r.normal(0, 0.3)), (r.normal(0, 0.6), r.normal(0, 0.3), 1)), p))
    return out


# ---------------------------------------------------------------- strips for real geometry: v from the foot (0) to the tip (1), u across

def strip_pic(rng, h, w, base, parts):
    """albedo, normal, through, gloss from a function of q (-1..1 across) and t (0..1 up)."""
    q = ((np.arange(w) + 0.5) / w * 2 - 1)[None].repeat(h, 0).astype(np.float32)
    t = (1 - (np.arange(h) + 0.5) / h)[:, None].repeat(w, 1).astype(np.float32)
    c, th, gl, nx = parts(rng, h, w, q, t, np.array(base, np.float32))
    return {"albedo": np.clip(c, 0.01, 1), "normal": np.dstack([nx, np.zeros_like(nx)]), "through": np.clip(th, 0, 1), "gloss": np.clip(gl, 0, 1)}


def variegated(rng, h, w, q, t, b):                                                     # oridzururan: white middle, brown tip
    s = fbm(rng, h, w, h * 0.3, 3, cell_x=2.5)
    c = b * (1 + 0.10 * s + 0.08 * fbm(rng, h, w, 40, 3))[..., None]
    m = smooth(0.42, 0.30, np.abs(q + 0.06 * noise(rng, h, w, h * 0.3, w * 3)) + 0.05 * s) * smooth(0.97, 0.80, t)
    c = mix(c, (0.62, 0.64, 0.50), m)
    e = t + 0.05 * s
    c = mix(c, (0.42, 0.40, 0.18), smooth(0.86, 0.93, e))
    c = mix(c, (0.30, 0.215, 0.125), smooth(0.92, 0.955, e))
    c = mix(c, (0.52, 0.54, 0.40), 0.6 * smooth(0.10, 0.0, t))
    return c, 0.5 + 0.12 * m - 0.3 * smooth(0.9, 0.95, e), 0.45 - 0.35 * smooth(0.9, 0.95, e), 0.25 * np.sin(q * 9)


def strap(rng, h, w, q, t, b):                                                          # omoto, kunshiran: leathery strap, dusty, pale middle groove
    s = fbm(rng, h, w, h * 0.35, 3, cell_x=2.2)
    c = b * (1 + 0.09 * s + 0.09 * fbm(rng, h, w, 46, 3) - 0.10 * (np.cos(q * 22) * 0.5 + 0.5) * 0.7)[..., None]
    c = mix(c, (0.29, 0.36, 0.17), 0.55 * np.exp(-(q / 0.10) ** 2))
    e = t + 0.04 * s + 0.03 * np.abs(q)
    c = mix(c, (0.46, 0.43, 0.16), 0.8 * smooth(0.90, 0.95, e))
    c = mix(c, (0.30, 0.21, 0.12), smooth(0.945, 0.97, e))
    c = mix(c, (0.38, 0.355, 0.29), 0.22 * np.clip(0.4 + 0.8 * fbm(rng, h, w, 30, 3), 0, 1))
    c = mix(c, (0.46, 0.50, 0.32), 0.6 * smooth(0.10, 0.0, t))
    return c, 0.32 + 0 * t, 0.75 - 0.5 * smooth(0.94, 0.97, e), -0.45 * np.sign(q) * np.exp(-(np.abs(q) / 0.12) ** 2) + 0.2 * np.sin(q * 22)


def palm(rng, h, w, q, t, b):                                                           # shuro-chiku finger: ribs, blunt toothed brown end
    s = fbm(rng, h, w, h * 0.35, 3, cell_x=2.0)
    rib = np.cos(q * math.pi * 3) * 0.5 + 0.5
    c = b * (1 + 0.10 * s - 0.20 * (1 - rib))[..., None]
    e = t + 0.03 * s
    c = mix(c, (0.36, 0.33, 0.13), 0.7 * smooth(0.80, 0.90, e))
    c = mix(c, (0.29, 0.20, 0.115), smooth(0.90, 0.93, e))
    return c, 0.42 + 0 * t, 0.55 - 0.4 * smooth(0.90, 0.93, e), 0.5 * np.sin(q * math.pi * 3)


def negi(rng, h, w, q, t, b):                                                           # tubes with a wax bloom, white foot, dry tip
    s = fbm(rng, h, w, h * 0.3, 3, cell_x=2.5)
    c = b * (1 + 0.08 * s + 0.07 * fbm(rng, h, w, 36, 3))[..., None]
    c = mix(c, (0.40, 0.47, 0.40), 0.35 * np.clip(0.5 + fbm(rng, h, w, 26, 3), 0, 1))
    c = mix(c, (0.62, 0.65, 0.50), smooth(0.20, 0.04, t + 0.03 * s))
    e = t + 0.05 * s
    c = mix(c, (0.47, 0.44, 0.20), smooth(0.84, 0.92, e))
    c = mix(c, (0.47, 0.38, 0.24), smooth(0.92, 0.955, e))
    return c, 0.40 + 0 * t, 0.40 - 0.2 * smooth(0.9, 0.95, e), 0.9 * q


def aloe_scene(seed=0):
    """Kidachi-aloe leaf, 300 x 36 mm, with thorn teeth, pale spots, dry tip: a cell with an outline."""
    r = rng_of("aloe", seed)
    n = 40
    t = np.linspace(0, 1, n)
    half = 0.018 * (1 - t) ** 0.62 * (0.80 + 0.35 * np.sin(np.pi * np.minimum(1, t * 1.6 + 0.25)))
    h, w = 512, 64
    s = fbm(r, h, w, 120, 3, cell_x=8)
    d = fbm(r, h, w, 18, 3)
    tt = (1 - (np.arange(h) + 0.5) / h)[:, None]
    c = np.array([0.215, 0.300, 0.180]) * (1 + 0.10 * s + 0.09 * d)[..., None]
    c = mix(c, (0.35, 0.42, 0.28), 0.45 * smooth(0.45, 0.75, fbm(r, h, w, 9, 2)) * (tt < 0.55))
    c = mix(c, (0.36, 0.22, 0.14), 0.45 * smooth(0.45, 0.95, tt + 0.15 * s))
    c = mix(c, (0.27, 0.19, 0.12), smooth(0.93, 0.965, tt + 0.03 * s))
    m = Mat(np.clip(c, 0, 1), None, None, 0.22, 0.55, name="aloe%s" % seed)
    v = np.concatenate([np.stack([-half, t * 0.30, 0 * t], 1), np.stack([half, t * 0.30, 0 * t], 1)])
    uv = np.concatenate([np.stack([0 * t, t], 1), np.stack([0 * t + 1, t], 1)])
    i = np.arange(n - 1)
    f = np.concatenate([np.stack([i, i + n, i + n + 1], 1), np.stack([i, i + n + 1, i + 1], 1)])
    out = [Mesh(v, f, uv, m)]
    k = 26
    tq = np.linspace(0.03, 0.93, k)
    for sgn in (-1, 1):
        x = np.interp(tq, t, half) * sgn
        y = tq * 0.30
        p = np.stack([np.stack([x - sgn * 0.001, y - 0.0021, 0 * y], 1), np.stack([x - sgn * 0.001, y + 0.0021, 0 * y], 1), np.stack([x + sgn * 0.0036, y + 0.0022, 0 * y], 1)], 1).reshape(-1, 3)
        q = np.arange(k)[:, None] * 3 + ([0, 1, 2] if sgn < 0 else [0, 2, 1])
        out.append(Mesh(p, q, None, Mat.flat((0.44, 0.40, 0.24), 0.3, 0.3), (1, 1, 1, 1)))
    return out


# ---------------------------------------------------------------- flowers and fruit

def goya_flower(seed=0):
    """Bitter melon, cucumber: five broad lemon petals that lap over each other (slits between them read as a black cross from 1 m), crinkled face, orange anthers in the middle."""
    pt = F.petal_set("vinca", 4, seed=("goya", seed), ppm=5200, length=0.0190, ratio=1.42, stops=((0, (0.80, 0.62, 0.07)), (0.25, (0.86, 0.76, 0.16)), (1, (0.88, 0.80, 0.27))), vein=0.05, vein_col=(0.78, 0.68, 0.14), crinkle=0.0008)
    return F.petals_round(pt, 5, 0.0010, 0.10, seed=seed, jitter=0.07) + [F.ball((0.0012 * math.cos(q), 0.0012 * math.sin(q), 0.0016), 0.0016, (0.80, 0.42, 0.05), n=5) for q in (0.3, 2.4, 4.5)]


def glory_flower(seed=0):
    """Morning glory: a round, slightly waved limb of soft violet blue, five paler ribs, white throat with a yellow bottom (the old one was a pentagon of neon blue)."""
    tex = F.funnel_mat((0.250, 0.270, 0.600), throat=(0.80, 0.78, 0.72), star=(0.440, 0.390, 0.690), star_w=0.075, throat_at=0.44, seed=seed)
    R = 0.0425
    prof = [(0.055, -0.95), (0.070, -0.70), (0.13, -0.42), (0.30, -0.20), (0.62, -0.06), (0.88, 0.0), (1.0, -0.015)]
    out = [F.funnel([(q * R, z * R) for q, z in prof], tex, fold_depth=0.026, ruffle=0.10, n=90, seed=seed)]
    return out + [F.ball((0, 0, -0.45 * R), 0.06 * R, (0.80, 0.74, 0.46), (1, 1, 2.2))]


def ajisai_patch(seed, cols, n=34, brown=0.5, bare=0.0, crinkle=0.0004):
    """A piece of a hydrangea head, 10 cm wide, as it lies on the ball: florets of four sepals, uneven edge. Six of them round a ball make a head with a broken outline (pots_plants.mop)."""
    r = rng_of("ajp", seed)
    sets = [F.petal_set("sepal_blue", 4, seed=("ajp", seed, i), ppm=3740, stops=((0, a), (1, b)), brown=brown, crinkle=crinkle) for i, (a, b) in enumerate(cols)]
    out = []
    R, a0 = 0.072, 0.72
    for i in range(n):
        q, a = a0 * math.sqrt((i + 0.5) / n), i * L.GOLDEN + r.normal(0, 0.12)
        d = np.array([math.sin(q) * math.cos(a), math.sin(q) * math.sin(a), math.cos(q)])
        if bare and r.random() < bare:
            continue
        nn = L.unit(d + r.normal(0, 0.16, 3))
        p = d * R * r.uniform(0.94, 1.05)
        fl = F.petals_round(sets[int(r.choice(4, p=[0.42, 0.30, 0.18, 0.10]))], 4, 0.0004, 0.12, r.uniform(0.84, 1.10), seed=(seed, i), jitter=0.12, turn=r.uniform(0, 6))
        out += [m.frame(L.frame_of(np.cross(nn, [0.2, 1, 0.3]), nn), p) for m in fl]
    return out


AJ_BLUE = [((0.46, 0.52, 0.55), (0.42, 0.47, 0.64)), ((0.48, 0.52, 0.50), (0.50, 0.48, 0.62)), ((0.48, 0.54, 0.36), (0.46, 0.53, 0.42)), ((0.46, 0.42, 0.38), (0.54, 0.44, 0.48))]
AJ_ROSE = [((0.52, 0.44, 0.46), (0.62, 0.34, 0.46)), ((0.50, 0.46, 0.42), (0.60, 0.42, 0.50)), ((0.48, 0.52, 0.34), (0.50, 0.50, 0.38)), ((0.46, 0.36, 0.28), (0.48, 0.32, 0.30))]
AJ_OLD = [((0.42, 0.46, 0.28), (0.40, 0.44, 0.27)), ((0.36, 0.40, 0.30), (0.42, 0.36, 0.36)), ((0.40, 0.33, 0.22), (0.33, 0.24, 0.14)), ((0.33, 0.36, 0.36), (0.36, 0.40, 0.44))]


def goya_skin(seed=0, ripe=0.0, w=96, h=192):
    """Skin with rows of blunt warts; u goes round (seamless enough: one seam at the back), v along the fruit."""
    r = rng_of("goya", seed)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    ht = np.zeros((h, w), np.float32)
    ridges = 5                                                                      # broad ridges along the fruit, between them small warts of all sizes, never in rows like grains of corn
    ht += 0.30 * (0.5 + 0.5 * np.cos((x / w * ridges + 0.10 * fbm(r, h, w, 40, 2)) * 2 * np.pi))
    for i in range(int(w * h / 17)):
        x0, yy = r.uniform(0, w), r.uniform(-3, h + 3)
        on = 0.5 + 0.5 * math.cos(x0 / w * ridges * 2 * math.pi)
        s = r.uniform(1.6, 2.8) + 2.6 * on * r.random() ** 1.5
        a, b = max(0, int(yy - s) - 1), min(h, int(yy + s) + 2)
        for k in (-w, 0, w):
            d = np.hypot((x[a:b] - x0 - k) / (0.80 * s), (y[a:b] - yy) / (1.15 * s))
            ht[a:b] = np.maximum(ht[a:b], 0.30 * on + 0.55 * np.sqrt(np.clip(1 - d * d, 0, 1)) * (0.35 + s / 8))
    g, gx = np.gradient(ht)
    v = 1 - y / h
    green, orange = np.array([0.270, 0.400, 0.170]), np.array([0.800, 0.430, 0.045])
    k = smooth(0.0, 0.45, ripe * 1.5 - 0.25 - v * 0.9 + 0.22 * fbm(r, h, w, 40, 3)) if ripe else np.zeros((h, w))
    c = mix(np.broadcast_to(green, (h, w, 3)) * 1.0, orange, k)
    c = c * (0.66 + 0.60 * ht + 0.05 * (-g + -gx * 0.4) * 6)[..., None]
    return {"albedo": np.clip(c, 0.01, 1), "normal": np.clip(np.dstack([-gx * 5, g * 5]), -0.8, 0.8), "through": 0.06, "gloss": 0.75}


def skin(seed, w, h, col, col1=None, gloss=0.9, stripes=0.0, bloom=0.05, through=0.08):
    r = rng_of("skin", seed)
    v = (1 - (np.arange(h) + 0.5) / h)[:, None]
    c = np.array(col)[None, None] * (1 - v[..., None]) + np.array(col1 if col1 is not None else col)[None, None] * v[..., None]
    c = np.broadcast_to(c, (h, w, 3)) * (1 + bloom * fbm(r, h, w, h * 0.4, 3) + stripes * fbm(r, h, w, h * 0.8, 2, cell_x=w * 0.08))[..., None]
    return {"albedo": np.clip(c, 0.01, 1), "normal": 0.0, "through": through, "gloss": gloss}


def pelargonium(seed=0, brown=False):
    """Umbel, seen from the front above: red five-petalled flowers and hanging buds; brown: what August leaves of it."""
    r = rng_of("pel", seed, brown)
    out = []
    n = 17
    pt = F.petal_set("vinca", 5, seed=("pel", seed), ppm=5200, length=0.0145, ratio=0.72, stops=((0, (0.60, 0.05, 0.05)), (1, (0.66, 0.075, 0.055))), vein=0.18, vein_col=(0.46, 0.03, 0.04))
    dead = F.petal_set("vinca", 4, seed=("peld", seed), ppm=5200, length=0.010, ratio=0.5, stops=((0, (0.26, 0.15, 0.09)), (1, (0.36, 0.20, 0.12))), crinkle=0.001, curl=(-1.5, 1.5), droop=(0.3, 1.8))
    for i in range(n):
        q = math.sqrt((i + 0.5) / n)
        a = i * L.GOLDEN
        d = L.unit((q * math.cos(a), q * math.sin(a) + 0.15, 0.75))
        p = d * 0.030 * r.uniform(0.85, 1.1)
        out.append(L.tube([(0, -0.006, -0.01), p * 0.5 + [0, 0.002, 0], p], 0.0009, 0.0007, (0.24, 0.20, 0.10) if brown else (0.33, 0.34, 0.16)))
        R = L.frame_of(np.cross(d, [0.3, 1, 0.1]), d)
        if brown and r.random() < 0.85:
            fl = F.petals_round(dead, 5, 0.0005, r.uniform(0.4, 1.3), r.uniform(0.7, 1.1), seed=(seed, i), jitter=0.3)
        elif not brown and q > 0.9 and r.random() < 0.6:
            out.append(F.ball(p, 0.0030, (0.33, 0.33, 0.15), (1, 1, 1.6), n=4, axis=d))
            continue
        else:
            fl = F.petals_round(pt, 5, 0.0012, 0.25, r.uniform(0.85, 1.1), seed=(seed, i), jitter=0.10)
        out += [m.frame(R, p) for m in fl]
    if brown:
        out.append(L.tube([(0, -0.055, -0.018), (0, -0.02, -0.012), (0, -0.004, -0.008)], 0.0022, 0.0019, (0.27, 0.215, 0.12)))
    return out


def asagao_bud(seed=0, color="blue"):
    """Rolled up for tomorrow: slim, pointed, twisted like an umbrella, in its hairy cup; foot at 0, 0, tip up."""
    cols = {"blue": ((0.30, 0.30, 0.56), (0.55, 0.56, 0.62)), "red": ((0.52, 0.16, 0.36), (0.66, 0.52, 0.56))}[color]
    r = rng_of("bud", seed)
    n, m = 26, 17
    t = np.linspace(0, 1, n)
    rad = np.interp(t, [0, 0.15, 0.45, 0.7, 0.9, 1], [0.0030, 0.0036, 0.0044, 0.0040, 0.0020, 0.0002])
    a = np.linspace(0, 2 * math.pi, m)
    ang = a[None] + t[:, None] * 6.5
    rr = rad[:, None] * (1 + 0.16 * np.cos(5 * a)[None])
    v = np.stack([rr * np.cos(ang), np.repeat(t[:, None] * 0.042, m, 1), rr * np.sin(ang)], -1).reshape(-1, 3)
    c = mix(np.broadcast_to(np.asarray(cols[0]), (n, m, 3)), cols[1], smooth(0.2, 0.9, np.cos(5 * a))[None].repeat(n, 0) * 0.75)
    c = mix(c, (0.60, 0.62, 0.52), smooth(0.35, 0.0, t)[:, None].repeat(m, 1))
    i = (np.arange(n - 1)[:, None] * m + np.arange(m - 1)[None]).reshape(-1)
    f = np.concatenate([np.stack([i, i + m, i + m + 1], 1), np.stack([i, i + m + 1, i + 1], 1)])
    out = [Mesh(v, f, None, Mat.flat((1, 1, 1), 0.6, 0.25), np.concatenate([c.reshape(-1, 3), np.ones((n * m, 1))], 1))]
    sep = L.leaf_set("lance", 3, seed=("sep", seed), ppm=5200, length=0.024, ratio=0.17, petiole=0, top=(0.225, 0.300, 0.130))
    for k in range(5):
        b = k * 1.2566 + r.normal(0, 0.1)
        d = L.unit((math.cos(b) * 0.33, 1, math.sin(b) * 0.33))
        out.append(sep[k % 3].mesh(2, 8, 1, droop=r.uniform(0.5, 1.3), seed=k).frame(L.frame_of(d, (-math.cos(b), 0.3, -math.sin(b))), (0, -0.002, 0)))
    out.append(L.tube([(0, -0.016, 0), (0, -0.002, 0)], 0.0011, 0.0016, (0.30, 0.34, 0.16)))
    return out


def asagao_rag(seed=0):
    """Withered flower of this morning: wet violet rag, rolled in, hangs over its cup. Foot at 0, 0; the picture shows it hanging (tip down)."""
    r = rng_of("ragm", seed)
    pt = F.petal_set("crape_myrtle", 4, seed=("rag", seed), ppm=5200, length=0.024, ratio=0.55, stops=((0, (0.42, 0.36, 0.42)), (0.4, (0.25, 0.13, 0.36)), (1, (0.17, 0.075, 0.27))), crinkle=0.002, wave=(0.002, 0.004), through=0.4)
    out = []
    for i in range(6):
        a = i * 1.05 + r.normal(0, 0.2)
        d = L.unit((0.30 * math.cos(a), -1, 0.30 * math.sin(a)))
        out.append(pt[i % 4].mesh(5, 9, r.uniform(0.8, 1.1), fold=0.8, curl=r.uniform(1.0, 2.5), droop=r.uniform(-0.4, 0.5), twist=r.uniform(-1.5, 1.5), seed=i).frame(L.frame_of(d, (math.cos(a), 0, math.sin(a))), (0, -0.002, 0)))
    sep = L.leaf_set("lance", 3, seed=("sep", seed), ppm=5200, length=0.022, ratio=0.17, petiole=0, top=(0.225, 0.300, 0.130))
    for k in range(5):
        b = k * 1.2566
        out.append(sep[k % 3].mesh(2, 8, 1, droop=0.9, seed=k).frame(L.frame_of((math.cos(b) * 0.6, -0.8, math.sin(b) * 0.6), (math.cos(b), 0.3, math.sin(b))), (0, 0.001, 0)))
    out.append(L.tube([(0, 0.016, 0), (0, 0, 0)], 0.0011, 0.0018, (0.30, 0.34, 0.16)))
    return out


def okra_bud(seed=0):
    """The flower of the morning, shut: a rolled pale yellow cone in its cup; foot down."""
    m = asagao_bud(("ok", seed))
    out = [m[0].tint((1.45, 1.42, 0.80)).scale((1.7, 0.95, 1.7))] + [q.scale((1.3, 0.8, 1.3)) for q in m[1:]]
    c = out[0].col[:, :3]
    out[0].col[:, :3] = np.clip(0.35 * c + np.array([0.46, 0.45, 0.17]), 0, 0.72)
    return out


def star5(seed, col, col0, cone, size=0.019, droop=0.4):
    pt = F.petal_set("tomato", 4, seed=("st", seed), ppm=5200, length=size, ratio=0.42, stops=((0, col0), (1, col)))
    out = F.petals_round(pt, 5, 0.001, 0.05, seed=seed, jitter=0.12, droop=droop)
    out.append(L.tube([(0, 0, 0), (0, 0, 0.006), (0, 0, 0.010)], 0.0020, 0.0008, cone))
    return out


def eggplant_flower(seed=0):
    pt = F.petal_set("vinca", 4, seed=("egg", seed), ppm=5200, length=0.022, ratio=0.95, stops=((0, (0.40, 0.33, 0.46)), (1, (0.44, 0.32, 0.56))), vein=0.25, vein_col=(0.34, 0.22, 0.46), crinkle=0.0009)
    return F.petals_round(pt, 6, 0.0012, 0.12, seed=seed, jitter=0.08) + [L.tube([(math.cos(a) * 0.0018, math.sin(a) * 0.0018, z) for z in (0, 0.008)], 0.0015, 0.0010, (0.70, 0.52, 0.06)) for a in np.arange(6) * 1.047]


def dead_marigold(seed=0):
    r = rng_of("dm", seed)
    pt = F.petal_set("marigold_orange", 5, seed=("dm", seed), ppm=5200, stops=((0, (0.30, 0.16, 0.05)), (0.6, (0.27, 0.13, 0.05)), (1, (0.19, 0.095, 0.045))), edge=(0.23, 0.12, 0.05), length=0.013)
    out = []
    for i in range(16):
        a = i * L.GOLDEN
        d = L.unit((math.cos(a) * 0.45, 1.0, math.sin(a) * 0.45))
        out.append(pt[i % 5].mesh(3, 6, r.uniform(0.7, 1.1), fold=0.9, curl=r.uniform(-2, 2), droop=r.uniform(0, 2.2), twist=r.uniform(-1, 1), seed=i).frame(L.frame_of(d, (-math.cos(a), 0.2, -math.sin(a))), (math.cos(a) * 0.002, 0.010, math.sin(a) * 0.002)))
    out.append(L.tube([(0, y, 0) for y in np.linspace(-0.018, 0.012, 9)], 0, 0, (0.29, 0.33, 0.14), sides=12, radii=np.array([14, 15, 18, 26, 40, 48, 50, 50, 44]) * 1e-4))
    return out


def sorrel(seed=0):
    """Katabami as it grows in pots: a mat of folded hearts seen from above."""
    r = rng_of("kata", seed)
    lf = [leaf("crassula", "k%d" % i, 3740, length=0.011, ratio=1.05, a=1.35, b=0.16, heart=0.0, edge=None, gloss=0.25, top=(0.205, 0.300, 0.105) if i % 3 else (0.260, 0.170, 0.100), petiole=0.0, through=0.5) for i in range(5)]
    out = []
    for i in range(26):
        q, a = 0.034 * math.sqrt(r.random()), r.uniform(0, 6.283)
        c = np.array([q * math.cos(a), q * math.sin(a), r.uniform(0, 0.006)])
        t = r.uniform(0, 6)
        k = r.uniform(0.75, 1.15)
        for j in range(3):
            b = t + j * 2.094
            out.append(lf[(i + j) % 5].mesh(4, 4, k, fold=0.25, droop=0.5, seed=j).frame(L.frame_of((math.cos(b), math.sin(b), 0.1), (0, 0, 1)), c))
    return out


def litter(seed=0):
    ls = L.scan_set("hornbeam_dry", scale=0.62)
    return [flat(ls[seed % len(ls)])]


def marigold_leaf(seed):
    ls = [leaf("marigold", "%s%d" % (seed, i), 2600) for i in range(4)]
    return L.pinnate(ls, pairs=6, length=0.075, seed=("ml", seed), r=0.0007, angle=0.95, sizes=(0.55, 1.0, 0.85), stalk=0.12, sag=0.0, fold=0.1, droop=0.05)


def fern(seed):
    """Tamashida: 40 pairs of blunt leaflets on a brown rib, gaps and brown ends below."""
    ls = [leaf("vinca", "f%s%d" % (seed, i), 1870, length=0.026, ratio=0.30, a=0.5, b=0.55, teeth=10, tooth=0.0006, tooth_kind="crenate", gloss=0.35, top=(0.205, 0.300, 0.105) if i < 5 else (0.33, 0.24, 0.12), midrib=0.0004, vein_top=0.4, petiole=0.0,
               tip_dry=0.6, age=0.2) for i in range(6)]
    return F.frond(ls, pairs=34, length=0.44, seed=("tama", seed), sag=0.0, sizes=(0.35, 0.80, 1.0, 0.95, 0.75, 0.18), stalk=0.06, col=(0.26, 0.18, 0.10), r=0.0013, angle=1.42, fold=0.0, droop=0.0)


def patch(sp, seed):
    """A handful of leaves of a climber, 25 x 25 cm, for the layer behind; foot = lower edge."""
    r = rng_of("patch", sp, seed)
    n, R, k = {"goya": (34, 0.118, 1.05), "morning_glory": (22, 0.108, 1.0), "cucumber": (17, 0.122, 1.0), "eggplant": (13, 0.150, 1.0)}[sp]
    ls = [leaf(sp, "p%d" % i, 1300, **GREEN) for i in range(4)] + [leaf(sp, "py", 1300, top=(0.265, 0.330, 0.110), **GREEN)]      # no yellow one: the card stands a hundred times in a net
    out = []
    for i in range(n):
        q, a = R * math.sqrt((i + 0.5) / n), i * L.GOLDEN + r.normal(0, 0.2)
        c = np.array([q * math.cos(a), R + q * math.sin(a), r.uniform(-0.05, 0.0)])
        d = L.unit((r.normal(0, 0.8), -1.0 + r.normal(0, 0.5), r.uniform(-0.2, 0.3)))
        out.append(ls[4 if r.random() < 0.06 else int(r.integers(4))].mesh(4, 8, k * r.uniform(0.75, 1.15), seed=i).frame(L.frame_of(d, (r.normal(0, 0.35), r.normal(0.25, 0.3), 1)), c))
    for i in range(3):
        x = r.uniform(-0.6, 0.6) * R
        out.append(L.tube([(x + r.normal(0, 0.02), 0.01 + t * 2.0 * R, -0.03 + 0.02 * r.random()) for t in np.linspace(0, 1, 6)], 0.0016, 0.0013, (0.27, 0.33, 0.14)))
    return out


def olive_twig(seed):
    """A shoot of an olive, 24 cm: narrow leaves in crossed pairs, grey-green, some with the silver side to the eye."""
    r = rng_of("olive", seed)
    ls = [leaf("oleander", "o%s%d" % (seed, i), 1700, length=0.056, ratio=0.20, top=((0.200, 0.240, 0.150), (0.225, 0.262, 0.172), (0.330, 0.360, 0.290))[i], gloss=0.22) for i in range(3)]
    out = [L.tube([(0.004 * math.sin(3 * t), 0.235 * t, 0) for t in np.linspace(0, 1, 8)], 0.0017, 0.0008, (0.33, 0.31, 0.23))]
    for i in range(11):
        t = 0.05 + 0.90 * i / 10
        for s in (-1, 1):
            k = (0.80 + 0.35 * math.sin(math.pi * min(1, t * 1.1))) * (1 - 0.35 * t ** 4) * r.uniform(0.85, 1.12)
            a = 0.95 - 0.35 * t + r.normal(0, 0.16)
            d = L.unit((s * math.sin(a) * (1.0 if i % 2 else 0.72), math.cos(a), r.normal(0.12 if i % 2 else 0.35, 0.15)))
            out.append(ls[2 if r.random() < 0.24 else i % 2].mesh(3, 8, k, fold=0.15, droop=r.uniform(0.0, 0.5), seed=(i, s)).frame(L.frame_of(d, (r.normal(0, 0.3), 0, 1)), (0.004 * math.sin(3 * t), 0.235 * t, 0.001 * s)))
    out.append(ls[0].mesh(3, 8, 0.8, seed=99).frame(L.frame_of((0.05, 1, 0.1), (0, 0, 1)), (0.0006, 0.232, 0)))
    return out


CELLS = {                                                                        # name: (w, h, painter)
    # climbers, seen from 0.5 m
    **{"goya%d" % i: (134, 148, lambda i=i: flat(leaf("goya", i, length=0.078, **GREEN))) for i in range(3)},
    "goyaY": (116, 128, lambda: flat(leaf("goya", "y", length=0.074, top=(0.44, 0.44, 0.130), **{**TIRED, "age": 0.55, "spots": 5}))),
    **{"asagao%d" % i: (134, 142, lambda i=i: flat(leaf("morning_glory", i, length=0.088, **GREEN))) for i in range(3)},
    "asagaoY": (116, 122, lambda: flat(leaf("morning_glory", "y", length=0.080, top=(0.43, 0.42, 0.130), **{**TIRED, "age": 0.60}))),
    # vegetables
    **{"nasu%d" % i: (116, 180, lambda i=i: flat(leaf("eggplant", i, 1300, holes=2.5, chew=1.0, spots=4))) for i in range(2)},
    "nasuY": (96, 150, lambda: flat(leaf("eggplant", "y", 1300, top=(0.36, 0.33, 0.12), **TIRED))),
    **{"okra%d" % i: (148, 148, lambda i=i: flat(leaf("okra", i, 1300))) for i in range(2)},
    "okraY": (108, 108, lambda: flat(leaf("okra", "y", 1300, top=(0.38, 0.34, 0.12), **TIRED))),
    **{"kyuri%d" % i: (144, 144, lambda i=i: flat(leaf("cucumber", i, 1300))) for i in range(2)},
    "kyuriD": (116, 116, lambda: flat(leaf("cucumber", "d", 1300, **{**DRY, "top": (0.37, 0.30, 0.175)}))),
    **{"tomato%d" % i: (152, 200, lambda i=i: compound("t", i, age=(0.10, 0.45)[i], spots=3 + 3 * i, top=((0.195, 0.270, 0.105), (0.215, 0.262, 0.098))[i])) for i in range(2)},
    "tomatoD": (80, 144, lambda: rag("tomato", 1, 6, 0.17)),
    **{"taro%d" % i: (204, 252, lambda i=i: flat(leaf("taro", i, 935, holes=1.5, spots=5), 8, 16)) for i in range(2)},
    "taroY": (128, 156, lambda: flat(leaf("taro", "y", 700, top=(0.45, 0.42, 0.155), **TIRED), 8, 16)),
    "mame0": (68, 96, lambda: flat(leaf("mame", 0, 1300))), "mame1": (68, 96, lambda: flat(leaf("mame", 1, 1300, holes=4.0))), "mameY": (68, 96, lambda: flat(leaf("mame", "y", 1300, top=(0.40, 0.37, 0.12), **TIRED))),
    "goyaC": (208, 208, lambda: patch("goya", 0)), "asagaoC": (200, 200, lambda: patch("morning_glory", 0)), "kyuriC": (200, 200, lambda: patch("cucumber", 0)),
    "imo0": (112, 120, lambda: flat(leaf("imo", 0, 1300))), "imo1": (112, 120, lambda: flat(leaf("imo", 1, 1300))),
    # pots
    **{"pela%d" % i: (92, 92, lambda i=i: flat(L.scan_leaf("geranium", i, mean=(0.200, 0.270, 0.110)))) for i in range(3)},
    "pelaY": (84, 84, lambda: flat(L.scan_leaf("geranium", 3, mean=(0.40, 0.31, 0.12), spread=1.2))),
    "crassula0": (48, 76, lambda: flat(leaf("crassula", 0))), "crassula1": (48, 76, lambda: flat(leaf("crassula", 1, top=(0.23, 0.265, 0.115)))),
    "vinca0": (44, 88, lambda: flat(leaf("vinca", 0))), "vinca1": (44, 88, lambda: flat(leaf("vinca", 1, age=0.5))),
    "mari0": (72, 116, lambda: marigold_leaf(0)), "mari1": (72, 116, lambda: marigold_leaf(1)),
    "kiku0": (72, 92, lambda: flat(leaf("kiku", 0))), "kiku1": (72, 92, lambda: flat(leaf("kiku", 1))), "kikuD": (72, 92, lambda: rag("mugwort", 3, 3, 0.07)),
    "shiso0": (88, 116, lambda: flat(leaf("shiso", 0))), "shiso1": (88, 116, lambda: flat(leaf("shiso", 1, holes=6.0))),
    "ajisai0": (104, 150, lambda: flat(leaf("hydrangea", 0, 1300, age=0.4, spots=5, tip_dry=1.0))), "ajisaiD": (88, 130, lambda: flat(leaf("hydrangea", "d", 1300, top=(0.35, 0.30, 0.12), **TIRED))),
    "citrus0": (52, 104, lambda: flat(leaf("citrus", 0))), "citrus1": (52, 104, lambda: flat(leaf("citrus", 1, age=0.3))),
    "fuyo0": (76, 100, lambda: flat(leaf("hibiscus", 0))), "fuyo1": (76, 100, lambda: flat(leaf("hibiscus", 1, holes=2.5))),
    "fern0": (64, 264, lambda: fern(0)), "aloe0": (40, 240, lambda: aloe_scene(0)),
    "sorrel": (104, 104, lambda: sorrel(0)), "litter0": (52, 76, lambda: litter(0)), "litter1": (52, 76, lambda: litter(2)),
    # strips for blades and stems
    "varieg": (40, 256, ("strip", variegated, (0.200, 0.285, 0.115), 0.020, 0.30)), "strap": (52, 256, ("strip", strap, (0.165, 0.245, 0.105), 0.045, 0.34)), "palm": (36, 256, ("strip", palm, (0.180, 0.255, 0.095), 0.028, 0.26)),
    "negi": (40, 256, ("strip", negi, (0.235, 0.315, 0.200), 0.016, 0.50)), "blade": (64, 256, ("blade",)), "stems": (120, 256, ("stems",)),
    # flowers, fruit
    "goyaF": (76, 76, lambda: goya_flower(0)), "goyaS": (96, 160, ("pic", lambda w, h: goya_skin(0, 0, w, h))), "goyaR": (72, 112, ("pic", lambda w, h: goya_skin(1, 0.75, w, h))),
    "asaB": (44, 104, lambda: asagao_bud(0)), "asaR": (60, 72, lambda: asagao_rag(0)), "asaF": (92, 92, lambda: glory_flower(3)), "okraB": (40, 72, lambda: okra_bud(0)),
    "tomaK": (44, 44, lambda: calyx(3)), "tomaT": (92, 176, lambda: truss(0)), "tomaF": (44, 44, lambda: star5(0, (0.76, 0.64, 0.10), (0.70, 0.56, 0.05), (0.74, 0.50, 0.04))), "nasuF": (60, 60, lambda: eggplant_flower(0)),
    "pelaF": (92, 88, lambda: pelargonium(0)), "pelaD": (80, 88, lambda: pelargonium(1, True)),
    "mariF": (92, 92, lambda: F.marigold(3, "orange")), "mariD": (48, 76, lambda: dead_marigold(0)),
    "vincaF": (76, 76, lambda: vinca_flower(VINCA_W, "w")),
    "vincaP": (64, 64, lambda: vinca_flower(VINCA_P, "p")), "vincaCW": (172, 156, lambda: vinca_spray(0, VINCA_W)), "vincaCP": (172, 156, lambda: vinca_spray(1, VINCA_P)),
    "ajisaiF": (112, 112, lambda: ajisai_patch(0, AJ_OLD, 32, 1.6, 0.08, 0.0006)), "ajisaiB": (124, 124, lambda: ajisai_patch(1, AJ_BLUE)), "ajisaiR": (124, 124, lambda: ajisai_patch(2, AJ_ROSE)),
    "hibiF": (112, 112, lambda: F.hibiscus(1, 0.115)), "hibiR": (36, 88, lambda: rolled(0)), "hibi0": (72, 100, lambda: flat(leaf("hibi", 0))), "hibi1": (72, 100, lambda: flat(leaf("hibi", 1, age=0.35))),
    "olea0": (44, 168, lambda: flat(leaf("oleander", 0, 1500))), "oleaF": (112, 112, lambda: __import__("tex_shrubs").oleander_flowers(1)),
    "tomatoC0": (196, 204, lambda: tomato_spray(0)), "tomatoC1": (196, 204, lambda: tomato_spray(1)), "nasuC": (192, 192, lambda: patch("eggplant", 0)), "mameC": (144, 144, lambda: bean_spray(0)), "hibiC": (132, 132, lambda: leaf_spray("hibi", 0, 24, 0.13, 0.95)), "mariC": (156, 140, lambda: marigold_spray(0)),
    "oliveC": (88, 208, lambda: olive_twig(0)),
    "nasuS": (40, 96, ("pic", lambda w, h: skin("nasu", w, h, (0.040, 0.026, 0.042), (0.062, 0.036, 0.056), 1.0))), "kyuriO": (40, 88, ("pic", lambda w, h: skin("kyo", w, h, (0.520, 0.440, 0.120), (0.360, 0.370, 0.110), 0.6, 0.22))), "kyuriS": (48, 96, ("pic", lambda w, h: skin("kyuri", w, h, (0.150, 0.215, 0.080), (0.090, 0.165, 0.070), 0.6, 0.18))),
    "okraS": (32, 96, ("pic", lambda w, h: skin("okra", w, h, (0.225, 0.315, 0.115), (0.270, 0.350, 0.140), 0.35, 0.22))),
    "tomaR": (32, 32, ("pic", lambda w, h: skin("tr", w, h, (0.56, 0.095, 0.045), (0.52, 0.15, 0.05), 1.0))), "tomaO": (32, 32, ("pic", lambda w, h: skin("to", w, h, (0.60, 0.30, 0.055), (0.42, 0.38, 0.10), 1.0))),
    "tomaG": (32, 32, ("pic", lambda w, h: skin("tg", w, h, (0.290, 0.385, 0.140), (0.225, 0.315, 0.110), 0.9))),
}
STEMS = {"green": ((0.265, 0.325, 0.135), "green"), "violet": ((0.150, 0.095, 0.135), "green"), "brown": ((0.290, 0.225, 0.145), "bark"), "grey": ((0.330, 0.290, 0.225), "bark"), "straw": ((0.440, 0.350, 0.210), "green"),
         "cord": ((0.190, 0.330, 0.200), "green")}


# Round 1b: by day everything stood at 0.65 to 0.72 of main's brightness. Real leaves in the sun measure 0.38-0.41, 0.48-0.54, 0.29-0.32 (research 7), so the green pictures go up; flowers, fruit and dead leaves stay.
GREENS = ("goya", "asagao", "nasu", "okra", "kyuri", "tomato", "taro", "mame", "imo", "pela", "crassula", "vinca", "mari", "kiku", "shiso", "ajisai", "citrus", "fuyo", "fern", "hibi", "olea")
LIFT = (1.30, 1.36, 1.18)


# Round 2: green to red of the finished cells, measured; what was greener than 1.35 stood at 1.0 to 1.07 beside a warm lantern (aim 0.75 to 0.90). They go to 1.32 at the same brightness.
GREENER = {"ajisai0": 1.42, "asagao0": 1.45, "asagao1": 1.39, "asagao2": 1.43, "asagaoC": 1.39, "citrus0": 1.40, "fuyo0": 1.48, "fuyo1": 1.49, "goya1": 1.37, "hibi0": 1.54, "hibiC": 1.55, "imo0": 1.42, "imo1": 1.43, "kiku0": 1.43, "kiku1": 1.37,
           "kyuri1": 1.40, "mame0": 1.38, "mame1": 1.39, "nasu1": 1.37, "nasuC": 1.38, "okra0": 1.43, "okra1": 1.40, "pela0": 1.41, "pela1": 1.41, "pela2": 1.41, "shiso0": 1.45, "shiso1": 1.46, "taro0": 1.46, "taro1": 1.51, "tomato0": 1.38,
           "tomatoC0": 1.36, "tomatoC1": 1.36, "vinca0": 1.41, "vinca1": 1.41}


def gain(n):
    g = _gain(n)
    if n not in GREENER:
        return g
    f = 1.32 / GREENER[n]
    return g[0] * f ** -0.735, g[1] * f ** 0.265, g[2]


def _gain(n):
    stem = n.rstrip("0123456789")
    if n in ("crassula0", "crassula1", "tomato1"):                              # G / R 1.04 to 1.11 turned gold beside a warm lamp
        return (1.18, 1.42, 1.15)
    if stem in GREENS or stem in ("goyaC", "asagaoC", "kyuriC", "tomatoC", "nasuC", "mameC", "hibiC", "oliveC"):
        k = {"taro": 0.77, "nasu": 0.88, "nasuC": 0.86, "kyuri": 0.95, "kyuriC": 0.95, "hibiC": 0.80, "oliveC": 0.90}.get(stem, 1.0)
        return tuple(k * v for v in LIFT)
    return (1.30, 1.32, 1.20) if stem == "aloe" else (1.08, 1.08, 1.05) if stem in ("vincaCW", "vincaCP", "mariC") else (1.10, 1.10, 1.06) if stem in ("goyaY", "asagaoY", "nasuY") else (0.88, 0.90, 0.90) if stem == "okraY" else (1, 1, 1)


def lifted(pic, k):
    return {**pic, "albedo": np.clip(pic["albedo"] * np.array([k, k * 1.03, k * 0.95], np.float32), 0, 0.85)}


def matt(c, s, a):
    """A card with many glossy leaves shines as one slab beside a lamp: less gloss than the single leaf."""
    return c, np.dstack([s[..., :3], s[..., 3] * 0.45]) if s.ndim == 3 and s.shape[2] == 4 else s, a


def taro_veins(c, s, a):
    """Pale ribs that run from the stalk in the middle of the shield to its whole edge, also into the lobes behind; the blade swells between them."""
    h, w = c.shape[:2]
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    hub, L_ = np.array([w / 2, 3 + (h - 6) / 1.68]), (h - 6) / 1.68
    m, far = np.zeros((h, w), np.float32), np.full((h, w), 1e9, np.float32)
    for ang, ln, curl in ((0, 0.99, 0), (0.42, 0.90, -0.25), (0.80, 0.80, -0.22), (1.20, 0.70, -0.12), (1.62, 0.63, 0.02), (2.05, 0.66, 0.15), (2.52, 0.72, 0.22)):
        for sg in ((1, -1) if ang else (1,)):
            t = np.linspace(0, 1, 26)
            th = ang + curl * t
            q = np.cumsum(np.stack([np.sin(th) * sg, -np.cos(th)], 1) * ln * L_ / 25, 0) + hub
            for i in range(25):
                p0, d = q[i], q[i + 1] - q[i]
                u = np.clip(((x - p0[0]) * d[0] + (y - p0[1]) * d[1]) / (d @ d), 0, 1)
                r = np.hypot(x - p0[0] - u * d[0], y - p0[1] - u * d[1])
                wd = (2.1 if ang == 0 else 1.45) * (1 - 0.65 * t[i])
                m = np.maximum(m, np.clip(1.35 - r / wd, 0, 1) * (1 - 0.45 * t[i]))
                far = np.minimum(far, r)
    c = c * (1 + 0.10 * np.clip(far / (0.10 * w), 0, 1) - 0.05)[..., None]
    c = mix(c, np.array([0.36, 0.52, 0.29]), 0.62 * m * np.clip(a * 2 - 1, 0, 1))
    return np.clip(c, 0, 1), s, a


def paint(at, n):
    w, h, p = CELLS[n]
    if callable(p):
        return at.cell(n, p(), pad=3, gain=gain(n), post=matt if n in ("hibiC", "oliveC") else taro_veins if n.startswith("taro") else None)
    kind = p[0]
    r = rng_of("strip", n)
    if kind == "strip":
        return at.strip(n, None, lifted(strip_pic(r, h * 2, w * 2, p[2], p[1]), 1.10 if n == "varieg" else 1.24), size_m=(p[3], p[4]))
    if kind == "blade":
        pic, boxes = L.blade_strip(4, seed=("pots", 3), w=w * 4, h=h * 4, species="foxtail", blade=(0.007, 0.25))
        return at.strip(n, None, lifted(pic, 1.20), boxes=boxes, size_m=(0.028, 0.25))
    if kind == "stems":
        pic, boxes = L.stem_strip([c for c, _ in STEMS.values()], seed="pots", w=w, h=h, kinds=[k for _, k in STEMS.values()])
        return at.strip(n, None, pic, boxes={k: boxes[str(i)] for i, k in enumerate(STEMS)})
    return at.strip(n, None, p[1](w, h), size_m=(0.1, 0.1 * h / w))


SPLIT = 1712                                                        # leaves left of it, whole plants of level 2 right: a new plant does not move the leaves


def layout():
    import pl_pots as P
    a, ua = W.pack({k: v[:2] for k, v in CELLS.items()}, (SPLIT, SIZE[1]), PAD)
    b, ub = W.pack({k: v[:2] for k, v in P.FAR_CELLS.items()}, (SIZE[0] - SPLIT, SIZE[1]), PAD)
    return {**a, **{k: (x + SPLIT, y, w, h) for k, (x, y, w, h) in b.items()}}, (ua * SPLIT + ub * (SIZE[0] - SPLIT)) / SIZE[0]


def main(args):
    if not args or "ware" in args:
        W.build()
    names = [a for a in args if a not in ("ware", "leaves", "far")]
    rects, used = layout()
    print("Plant_Pots: %d cells, %.0f %% used" % (len(rects), used * 100), flush=True)
    todo = list(CELLS) if not args or "leaves" in args else [n for n in names if n in CELLS]
    if todo:
        at = A.Atlas("Pots", SIZE, rects, update=bool(names))
        for n in todo:
            paint(at, n)
        at.save()
    far = not args or "far" in args or [n for n in names if n not in CELLS]
    if far:
        import pl_pots as P
        P.photograph_far(rects, None if far is True or "far" in args else far)


if __name__ == "__main__":
    main(sys.argv[1:])
