#!/usr/bin/env python3
"""tex_flowers.py - the pictures of the plant family FLOWERS: Plant_Flowers_Color.png / _Surf.png, 2048 x 1024 (5.6 MB as BC7), cells in cells/Flowers.json.

  /home/user/bpyvenv/bin/python Tools/world/plants/tex_flowers.py                 everything (about 2 minutes with a warm leaf cache)
  ... tex_flowers.py parts                                                        only leaves, petals, heads (not the pictures of whole plants)
  ... tex_flowers.py plants                                                       only the pictures of whole plants (LOD2), photographed from the meshes of pl_flowers.py
  ... tex_flowers.py ware                                                         only Plant_BedWare_Color.png (1024 x 512, 0.7 MB): concrete, brick, plank, roof tile, stones, poles of the beds
  ... tex_flowers.py mg_leaf0,vi_petal_w0                                         only these cells (the places of the cells stay as long as PARTS is unchanged)

Leaves and petals lie flat in their cells (foot at x = 0, y = 0, tip up, true scale): the meshes bend them. The four `crape_` cells belong to the trees builder (blossom of the crape
myrtle): they lie at fixed places in the upper left corner. Research: Design/AssetQuality/plants/research/flowers_pots_crops.md chapters 2, 3, 6 and 8 (states of the 15th of August).
Petal colours are painted as photographed daylight colour x 0.6 (chapter 0 there); GAIN brings petals and leaves to the brightness of the town.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import atlas as A  # noqa: E402
import flowers as F  # noqa: E402
import leaves as L  # noqa: E402
from leaves import GOLDEN, frame_of, mix, rng_of, smooth, unit  # noqa: E402

SET = "Flowers"
SIZE = (2048, 1024)
FIXED = {"crape_a": (0, 0, 192, 224), "crape_b": (192, 0, 160, 224), "crape_young": (352, 0, 96, 160), "crape_petals": (352, 160, 96, 64)}        # used by pl_trees.py: do not move


# How bright the picture is: factor on what the painter makes (first match counts). Round 1, second part: the beds were 0.6 as bright as main's. Petals now have their colour in daylight, leaves the
# green of main's garden plants (mean about 62, 88, 37) with green : red at 1.3 to 1.45, so that a warm lamp leaves them green (AQ-B7). The blossom of the crape myrtle stays: the trees builder set it.
GAIN = (("crape*", 1.0), ("im_*", 1.0),
        ("mg_*_o*", (1.50, 1.64, 2.4)), ("mg_*_y*", (1.48, 1.55, 2.6)), ("mg_*_m*", (1.55, 1.70, 1.8)), ("mg_bud", (1.25, 1.40, 1.2)), ("mg_old", 1.2),
        ("vi_*_w*", (1.22, 1.24, 1.23)), ("vi_*_p*", (1.44, 1.75, 1.50)),
        ("sa_calyx_old", 1.25), ("sa_spike_brown", 1.25), ("sa_spike_half", (1.60, 1.50, 1.45)), ("sa_calyx*", (1.68, 3.0, 2.2)), ("sa_tube", (1.42, 3.0, 2.2)), ("sa_spike*", (1.68, 3.0, 2.2)),
        ("ce_*_m*", (1.82, 1.70, 1.85)), ("ce_*_y*", (1.85, 2.00, 1.7)), ("ce_crest", (1.40, 1.25, 1.35)), ("ce_brain", (1.40, 1.25, 1.35)), ("ce_leaf1", (1.30, 1.20, 1.2)),
        ("mi_limb_m", (1.33, 1.42, 1.33)), ("mi_limb_w", 1.20), ("mi_tube*", 1.35), ("mi_bud*", 1.35), ("mi_string", 1.2),
        ("zi_ray_p*", (1.34, 2.3, 1.30)), ("zi_front_p", (1.36, 1.85, 1.33)), ("zi_ray_r*", (1.58, 1.95, 1.7)), ("zi_front_r", (1.58, 1.85, 1.7)), ("zi_ray_f", 1.35), ("zi_core", (1.60, 1.60, 1.5)),
        ("go_head", (1.62, 1.85, 1.62)), ("hi_petal*", (1.30, 1.34, 1.30)), ("hi_rolled", (1.60, 1.45, 1.50)), ("hy_sepal*", (1.35, 1.45, 1.45)), ("hy_floret*", (1.40, 1.50, 1.50)), ("hy_head*", (1.45, 1.60, 1.60)),
        ("su_ray3", 1.35), ("su_ray*", (1.62, 1.74, 3.0)), ("su_front_old", 1.35), ("su_front", (1.58, 1.70, 2.0)), ("su_back_old", 1.15), ("su_disc", 1.25), ("su_seeds", 1.2),
        ("mg_leaf3", 1.15), ("mg_leaf*", (1.18, 1.40, 1.20)), ("mg_spray0", (1.18, 1.40, 1.20)), ("mg_spray1", (1.12, 1.36, 1.14)), ("vi_leaf3", (1.05, 1.18, 1.0)), ("*_leaf2", 1.1), ("*_spray1", (1.02, 1.24, 1.05)), ("su_leaf1", (0.96, 1.22, 1.05)), ("mi_*", (1.22, 1.45, 1.22)), ("vi_leaf*", (1.18, 1.40, 1.20)), ("vi_spray0", (1.18, 1.40, 1.20)), ("sa_*", (1.18, 1.34, 1.12)),
        ("dead*", 1.15), ("ear", (0.94, 1.20, 1.0)), ("blades", (0.95, 1.20, 1.0)), ("stems", (1.12, 1.30, 1.10)), ("*", (1.09, 1.29, 1.12)))


def gain_of(name):
    import fnmatch
    g = next(v for k, v in GAIN if fnmatch.fnmatch(name, k))
    return (g, g, g) if isinstance(g, (int, float)) else g


# ---------------------------------------------------------------- helpers

def flat(lf, seed=0, sabre=0.0, petiole=None, tint=(1, 1, 1), scale=1.0):
    """A leaf or petal pressed flat, with its stalk; foot at 0, 0."""
    g = rng_of("flat", lf.name, seed)
    p = (lf.sp.get("petiole", 0) if petiole is None else petiole) * scale
    m = lf.mesh(10, 22, scale, fold=0.0, droop=0.0, curl=0.0, wave=0.0, wave_n=1.0, twist=0.0, sabre=sabre, seed=int(g.integers(1 << 30)), mirror=False, tint=tint)
    m.v[:, 2] *= 0.02
    out = [m.move((0, p, 0))]
    if p > 0.001:
        r = lf.sp.get("petiole_r", 0.001) * scale
        out.append(L.tube([(0, 0, -0.0004), (0, p * 0.5, -0.0004), (0, p + 0.02 * lf.length, -0.0004)], r * 1.2, r, lf.sp.get("petiole_col", (0.34, 0.37, 0.18)), sides=6))
    return out


def recolour(stops, **k):
    return dict(stops=tuple((a, tuple(c)) for a, c in stops), **k)


def tube_side(r, z, col0, col1, folds=0, seed=0, through=0.6, ribs=0.0):
    """Tube flower or bud from the side, foot at 0, 0, growing to +y: radii r at heights z."""
    k = np.linspace(0, len(z) - 1, 24)
    from scipy import ndimage as ndi
    rr, zz = (ndi.map_coordinates(np.asarray(q, float), [k], order=2, mode="nearest") for q in (r, z))
    line = np.stack([np.zeros(24), zz, np.zeros(24)], 1)
    m = L.tube(line, 0, 0, col0, col1, sides=24, radii=np.maximum(rr, 1e-5), mat=F._solid(0.2), through=through)
    if ribs:
        a = np.arctan2(m.v[:, 2], m.v[:, 0])
        f = 1 + ribs * np.cos(a * max(1, folds) + m.v[:, 1] * 90)
        m.v[:, 0] *= f
        m.v[:, 2] *= f
        m.col[:, :3] *= (0.86 + 0.14 * (f - 1 + ribs) / (2 * ribs))[:, None]
    return m


# ---------------------------------------------------------------- marigold

ORANGE = dict(recolour([(0, (0.62, 0.27, 0.015)), (0.5, (0.64, 0.25, 0.012)), (1, (0.67, 0.30, 0.018))]), edge=(0.69, 0.36, 0.03))
YELLOW = recolour([(0, (0.62, 0.40, 0.015)), (0.5, (0.64, 0.45, 0.02)), (1, (0.68, 0.51, 0.05))])
MAHOG = dict(recolour([(0, (0.60, 0.30, 0.02)), (0.25, (0.46, 0.09, 0.02)), (0.85, (0.36, 0.045, 0.018)), (1, (0.42, 0.075, 0.018))]), edge=(0.64, 0.34, 0.025))
TONGUE = [(0, 0), (0.20, 0.04), (0.42, 0.22), (0.74, 0.48), (0.98, 0.74), (0.93, 0.92), (0.55, 0.995), (0.25, 1.0), (0, 0.985)]        # broader foot than the library's: eight of them close the ring
STRAW = recolour([(0, (0.34, 0.24, 0.10)), (0.4, (0.42, 0.29, 0.13)), (1, (0.50, 0.33, 0.16))])
MARI = {"o": ("marigold_orange", ORANGE), "y": ("marigold_yellow", YELLOW), "m": ("marigold_red", MAHOG)}


def mg_leaf(k):
    age = (0.05, 0.1, 0.1, 0.55)[k]
    ls = L.leaf_set("marigold", 6, seed=("mg", k), ppm=3000, age=age, top=((0.180, 0.250, 0.100), (0.165, 0.240, 0.095), (0.190, 0.255, 0.110), (0.27, 0.27, 0.11))[k], stipple=0.7, ratio=0.24, length=0.021)
    return L.pinnate(ls, pairs=(6, 5, 7, 6)[k], length=(0.068, 0.058, 0.074, 0.064)[k], seed=("mg", k), r=0.0008, col=(0.30, 0.34, 0.15), angle=0.95, sizes=(0.55, 1.0, 0.85), stalk=0.16, sag=0.0,
                     fold=0.1, droop=0.05)


def spray(leaves, seed, length=0.125, spacing=0.017, scale=0.9, lay="opposite", col=(0.30, 0.30, 0.15), r=0.0016, start=0.02, sizes=(0.9, 1.0, 0.95, 0.6), angle=0.95, flat=0.75, turn=None, **k):
    """A leafy shoot for the inside of a bush: many leaves on few triangles."""
    st = L.stem((0, 0, 0), (0, 1, 0), length, r, r * 0.6, wobble=0.25, seed=("spray", seed))
    return [st.tube(col, sides=6)] + L.leafy(st, leaves, lay=lay, spacing=spacing, start=start, angle=angle, sizes=sizes, facing=(0, 0.1, 1), flat=flat, jitter=0.22, seed=("spray", seed), scale=scale, turn=turn, **k)


def mg_spray(k):
    return spray([mg_leaf(i) for i in ((0, 1, 2, 0, 2) if k == 0 else (0, 2, 3, 1, 3))], ("mg", k), 0.115, 0.013, 0.82, turn=0.4 + k)


def mari_petals(c, n=6, seed=0, **k):
    kind, ch = MARI[c]
    return F.petal_set(kind, n, seed=("bed", c, seed), ppm=5000, **dict(ch, points=TONGUE, **k))


def mg_head(c, seed=0, full=1.0):
    out = F.petals_round(mari_petals(c, 6, seed), 8, 0.0040, 0.10, seed=(seed, 0), jitter=0.10, z=0.0010, droop=0.28)
    if full > 0.4:
        out += F.petals_round(mari_petals(c, 6, seed), 8, 0.0034, 0.30, 0.88, seed=(seed, 1), turn=0.4, jitter=0.13, z=0.0020, droop=0.35)
    return out + [m.move((0, 0, 0.002)) for m in mg_crest("o" if c == "m" else c, seed, 1.0)]


def mg_crest(c, seed=0, size=1.0, wide=0.0060):
    """The cushion of small rolled florets in the middle."""
    rng = rng_of("crest", c, seed)
    inn = mari_petals(c, 5, ("in", seed), length=0.013, ratio=0.85)
    core = np.asarray(MARI[c][1]["stops"][0][1]) * 0.55
    out = [F.ball((0, 0, 0), wide * 0.95, core, (1, 1, 0.5), n=8, through=0.3)]
    for i in range(44):
        q = math.sqrt((i + 0.5) / 44)
        a = i * GOLDEN
        e = math.pi / 2 - 0.80 * q + rng.normal(0, 0.12)
        d = (math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))
        m = inn[int(rng.integers(len(inn)))].mesh(3, 5, size * rng.uniform(0.45, 0.72), seed=int(rng.integers(1 << 30)), curl=rng.uniform(-1.5, -0.5), fold=0.55, droop=rng.uniform(0.3, 1.2),
                                                  tint=(1, rng.uniform(0.86, 1.12), 1))
        out.append(m.frame(frame_of(d, rng.normal(0, 1, 3) + [0, 0, 0.5]), (math.cos(a) * q * wide, math.sin(a) * q * wide, 0.001)))
    return out


def mg_cup():
    prof = np.array([(0.0056, 0.0), (0.0058, -0.004), (0.0050, -0.010), (0.0036, -0.0150), (0.0025, -0.0190), (0.0020, -0.0240)])
    m = L.tube(np.stack([np.zeros(6), np.zeros(6), prof[:, 1]], 1), 0, 0, (0.27, 0.32, 0.13), (0.27, 0.34, 0.14), sides=18, radii=prof[:, 0])
    m.col[:, :3] *= (1 - 0.35 * smooth(-0.004, 0.0, m.v[:, 2]))[:, None] * np.array([1.0, 0.86, 0.8]) ** smooth(-0.008, 0.0, m.v[:, 2])[:, None]
    rib = np.arange(10) * 2 * math.pi / 10
    return F.side([m] + [L.tube([(math.cos(a) * r, math.sin(a) * r, z) for r, z in prof], 0.0007, 0.0004, (0.31, 0.36, 0.15), sides=5) for a in rib])


def mg_old(seed=0):
    """Dry brush in its cup: stays for weeks."""
    pt = F.petal_set("marigold_orange", 6, seed=("old", seed), ppm=5000, **dict(STRAW, edge=None, brown=0.9, length=0.015))
    out = F.petals_round(pt, 11, 0.0030, 1.22, seed=(seed, 0), jitter=0.16, z=0.001, droop=0.2, curl=-1.3) + F.petals_round(pt, 8, 0.0015, 1.38, 0.9, seed=(seed, 1), jitter=0.12, z=0.001, droop=0.1, curl=-1.3)
    return F.side(out) + [m.move((0, 0.0012, 0)) for m in mg_cup()]


def mg_bud():
    out = F.petals_round(mari_petals("o", 4, "bud", length=0.010), 8, 0.0022, 1.35, seed=3, jitter=0.08, z=-0.001, droop=0.05, curl=-0.8)
    cup = [m.scale((0.72, 0.72, 0.72)) for m in mg_cup()]
    return F.side(out) + cup


# ---------------------------------------------------------------- vinca

V_W = recolour([(0, (0.50, 0.05, 0.16)), (0.15, (0.50, 0.05, 0.17)), (0.24, (0.60, 0.36, 0.43)), (0.38, (0.66, 0.64, 0.62)), (1, (0.68, 0.67, 0.645))])
V_P = recolour([(0, (0.44, 0.025, 0.20)), (0.16, (0.46, 0.025, 0.22)), (0.32, (0.57, 0.17, 0.41)), (1, (0.60, 0.24, 0.47))])
PROP = [(0, 0), (0.13, 0.10), (0.42, 0.32), (0.80, 0.55), (0.99, 0.70), (1.0, 0.78), (0.88, 0.885), (0.62, 0.965), (0.30, 1.0), (0, 1.0)]              # overlaps like a propeller
VINCA = {c: dict(k, points=PROP, ratio=1.30, skew=0.18) for c, k in (("w", V_W), ("p", V_P))}


def vi_leaf(k):
    lf = L.leaf("vinca", ("vi", k), 1870, age=(0, 0, 0.05, 0.5)[k], length=0.052, top=((0.165, 0.255, 0.095), (0.180, 0.270, 0.100), (0.160, 0.245, 0.095), (0.30, 0.31, 0.12))[k], vein=(0.46, 0.52, 0.32), ratio=0.42)
    return flat(lf)


def vi_spray(k):
    return spray([L.leaf("vinca", ("vi", i), 1870, age=0.05 * i, length=0.050, top=((0.165, 0.255, 0.095), (0.180, 0.270, 0.100), (0.160, 0.245, 0.095))[i % 3], vein=(0.46, 0.52, 0.32), ratio=0.42) for i in range(4)], ("vi", k), 0.10, 0.0145, 0.92,
                 turn=0.5 + 0.9 * k, col=(0.28, 0.30, 0.14), angle=1.05, sizes=(1.0, 1.0, 0.9, 0.55))


def mi_spray(k):
    return spray([L.leaf("four_oclock", ("mis", i), 1870, age=0.08 * i, length=0.066, ratio=0.62, holes=i % 2, top=((0.175, 0.258, 0.098), (0.195, 0.275, 0.105))[i % 2]) for i in range(4)], ("mi", k), 0.17, 0.034, 0.95, turn=0.6 + k,
                 col=(0.30, 0.33, 0.15), r=0.0026, angle=1.0, sizes=(1.1, 1.05, 0.85, 0.6), petiole=0.014)


def zi_spray(k):
    return spray([L.leaf("zinnia", ("zis", i), 1870, age=0.1 * i, length=0.066, top=(0.205, 0.280, 0.120)) for i in range(4)], ("zi", k), 0.16, 0.030, 1.0, turn=0.7, col=(0.27, 0.32, 0.14), r=0.0020, angle=1.0, sizes=(1.0, 1.05, 0.9, 0.6))


def vi_flower(c, seed=0):
    return F.simple_flower("vinca", 5, seed=seed, petals=F.petal_set("vinca", 5, seed=(c, seed), ppm=5000, **dict(VINCA[c], ratio=1.12, length=0.0232)), eye=(0.55, 0.42, 0.08), eye_r=0.0011, r0=0.0012, lift=0.08)


def vi_bud(c):
    k = VINCA[c]["stops"][-1][1]
    m = tube_side((0.0011, 0.0012, 0.0013, 0.0014, 0.0026, 0.0030, 0.0018, 0.0002), (0, 0.008, 0.015, 0.021, 0.026, 0.031, 0.037, 0.041), (0.42, 0.46, 0.27), np.asarray(k) * 0.95, folds=5, ribs=0.10)
    return [m] + [L.tube([(x, 0, 0.0005), (x * 2.4, 0.005, 0.001)], 0.0005, 0.0002, (0.28, 0.36, 0.14), sides=4) for x in (-0.0009, 0.0002, 0.0010)]


# ---------------------------------------------------------------- salvia

S_RED, S_OLD = (0.60, 0.035, 0.035), (0.46, 0.33, 0.25)


def sa_leaf(k):
    lf = L.leaf("salvia", ("sa", k), 1870, age=(0, 0.1, 0.5)[k], length=0.062, ratio=0.70, quilt=0.0008, groove=0.0005, top=((0.175, 0.255, 0.115), (0.190, 0.265, 0.120), (0.31, 0.30, 0.12))[k])
    return flat(lf, petiole=0.012)


def sa_spray(k):
    return spray([sa_leaf(i) for i in ((0, 1, 0, 1), (0, 2, 1, 2))[k]], ("sa", k), 0.125, 0.030, 1.0, turn=0.5 + k, col=(0.26, 0.31, 0.14), r=0.0020, angle=1.05, sizes=(1.05, 1.05, 0.9, 0.6))


def sa_calyx(col, seed=0, torn=0.0):
    """Bell with two pointed lips from the side; foot at 0, 0, mouth up."""
    rng = rng_of("calyx", seed)
    c = np.asarray(col)
    m = L.tube(np.stack([np.zeros(9), np.linspace(0, 0.015, 9), np.zeros(9)], 1), 0, 0, c * 0.75, c * 1.05, sides=20, radii=np.array([0.8, 1.7, 2.5, 2.9, 3.1, 3.3, 3.6, 4.1, 4.6]) * 1e-3, mat=F._solid(0.25), through=1.1)
    a = np.arctan2(m.v[:, 2], m.v[:, 0])
    m.v[:, 1] += smooth(0.010, 0.015, m.v[:, 1]) * 0.0042 * (np.abs(np.cos(a)) ** 1.5) * rng.uniform(0.7, 1.1)
    m.col[:, :3] *= (0.88 + 0.12 * np.cos(a * 8))[:, None]
    return [m]


def sa_tube(seed=0):
    rng = rng_of("sat", seed)
    c = np.asarray(S_RED) * 1.10
    lip = F.petal_set("salvia_lip", 4, seed=seed, ppm=4000, **recolour([(0, tuple(c)), (1, tuple(c * 1.08))]))
    n = 9
    k = np.linspace(0, 1, n)
    line = np.stack([0.003 * k ** 2, 0.026 * k, np.zeros(n)], 1)
    out = [L.tube(line, 0, 0, c * 0.9, c * 1.05, sides=12, radii=np.array([1.0, 1.3, 1.6, 1.8, 2.0, 2.1, 2.3, 2.5, 2.6]) * 1e-3, mat=F._solid(0.2), through=1.2)]
    for g, s in ((0.5, 0.85), (-0.5, 0.95)):
        out.append(lip[int(rng.integers(4))].mesh(4, 6, s, seed=int(rng.integers(1 << 30)), droop=0.5, fold=0.5).frame(frame_of((g, 0.9, 0.1), (0.1, -0.2, 1)), line[-1] - [0, 0.001, 0]))
    return out


def sa_spike(state, seed=0, length=0.15):
    """The spike from the side for the far levels: fresh, half (lower whorls beige), brown."""
    rng = rng_of("spike", state, seed)
    st = L.stem((0, 0, 0), (0, 1, 0), length, 0.0017, 0.0008, wobble=0.2, seed=(seed, 1))
    out = [st.tube((0.30, 0.14, 0.08), (0.42, 0.06, 0.04))]
    wh = 12
    for i in range(wh):
        t = (i + 0.2) / wh
        p, T, r = st.at(t * length)
        s = 1.0 - 0.70 * smooth(0.55, 1.0, t)
        dead = {"fresh": -1, "half": 0.50, "brown": 1.2}[state]
        if state != "fresh" and t < 0.25 and rng.random() < 0.6:
            continue
        for k in range(5):
            a = k * 2 * math.pi / 5 + (i % 2) * math.pi / 5 + rng.normal(0, 0.15)
            o = np.array([math.cos(a), 0, math.sin(a)])
            d = unit(o * 0.9 + T * (0.8 + 0.9 * t) + rng.normal(0, 0.10, 3))
            old = smooth(dead + 0.12, dead - 0.12, t + rng.normal(0, 0.05))
            c = (np.asarray(S_RED) * (1 - old) + np.asarray(S_OLD) * old) * rng.uniform(0.78, 1.12)
            R = frame_of(d, o)
            out += [m.scale(s).frame(R, p + o * r) for m in sa_calyx(c, int(rng.integers(1 << 20)))]
            if old < 0.3 and t < 0.8 and rng.random() < 0.28:
                out += [m.scale(s * 0.95).frame(R, p + o * r + d * 0.006) for m in sa_tube(int(rng.integers(6)))]
    return out


# ---------------------------------------------------------------- celosia (feather and comb)

C_MAG, C_GOLD, C_FOOT = (0.56, 0.035, 0.245), (0.68, 0.42, 0.04), (0.46, 0.39, 0.32)


def ce_leaf(k):
    lf = L.leaf("cockscomb", ("ce", k), 1870, age=(0, 0.15, 0.4)[k], length=(0.105, 0.09, 0.10)[k], top=((0.190, 0.262, 0.110), (0.26, 0.145, 0.115), (0.30, 0.27, 0.12))[k], vein=((0.40, 0.42, 0.22), (0.42, 0.10, 0.16), (0.46, 0.30, 0.18))[k])
    return flat(lf, petiole=0.010, sabre=(0.15, -0.2, 0.1)[k])


def scales_spike(col, foot, length=0.055, width=0.0105, n=300, seed=0, bend=0.12, tip=1.12):
    """A side spike of the feather celosia: hundreds of dry shiny scales, pale at the foot."""
    rng = rng_of("scales", seed)
    st = L.stem((0, 0, 0), (rng.normal(0, 0.08), 1, 0), length, 0.0012, 0.0004, wobble=bend, seed=(seed, "s"))
    out = [st.tube(np.asarray(col) * 0.6, sides=6)]
    sc = F.petal_set("fleabane", 4, seed=seed, ppm=6000, length=0.0062, ratio=0.36, a=0.6, b=0.9, gloss=0.55, brown=0.0, **recolour([(0, (0.9, 0.9, 0.9)), (1, (1, 1, 1))]))
    for i in range(n):
        t = (i + rng.random()) / n
        p, T, r = st.at(t * length)
        a = i * GOLDEN
        o = np.array([math.cos(a), 0, math.sin(a)])
        w = width / 2 * (0.75 + 0.45 * math.sin(math.pi * min(1, t * 1.15 + 0.12))) * (1 - 0.72 * t ** 3)
        d = unit(o + T * (0.55 + 1.3 * t) + rng.normal(0, 0.16, 3))
        f = smooth(0.26, 0.02, t + rng.normal(0, 0.05))
        c = np.asarray(col) * (1 - f) + np.asarray(foot) * f
        c = c * rng.uniform(0.62, 1.25) * (1 + (tip - 1) * t)
        out.append(sc[i % 4].mesh(2, 3, w / 0.0062 * 1.15, seed=i, tint=tuple(c), droop=0.2, fold=0.3).frame(frame_of(d, unit(T + o * 0.3)), p + o * r))
    return out


def ce_plume(col, seed=0, length=0.17, n=26):
    rng = rng_of("plume", seed)
    st = L.stem((0, 0, 0), (0, 1, 0), length, 0.0035, 0.001, wobble=0.12, seed=(seed, "p"))
    sp = [scales_spike(col, C_FOOT, seed=(seed, i), n=110, width=0.012) for i in range(4)]
    out = [st.tube(np.asarray(col) * 0.7, sides=8)]
    for i in range(n):
        t = 0.02 + 0.94 * (i + 0.5) / n
        p, T, r = st.at(t * length)
        a = i * GOLDEN
        o = np.array([math.cos(a), 0, math.sin(a)])
        s = (0.95 - 0.35 * t) * rng.uniform(0.75, 1.1)
        out += [m.scale(s).frame(frame_of(unit(o * (0.80 - 0.45 * t) + T), o), p) for m in A.flatten(sp[int(rng.integers(4))])]
    return out + [m.move((0, length * 0.86, 0)) for m in A.flatten(sp[0])]


CREST = ((0.20, 0.006, 0.045), (0.50, 0.034, 0.130), (0.60, 0.090, 0.200))         # velvet of the comb: groove, ridge, the light rim of a ridge


def worms(h, w, wave, seed, steps=14, stretch=1.0):
    """Labyrinth of ridges `wave` pixels apart, like the folds of a brain: noise that is again and again held to one wavelength and pushed to its limits. 0 groove .. 1 ridge, repeats at its edges."""
    x = rng_of("worms", seed).normal(0, 1, (h, w))
    fy, fx = np.fft.fftfreq(h)[:, None], np.fft.fftfreq(w)[None] / stretch
    k = np.exp(-((np.sqrt(fx * fx + fy * fy) * wave - 1) / 0.30) ** 2)
    for _ in range(steps):
        x = np.real(np.fft.ifft2(np.fft.fft2(x) * k))
        x = np.tanh(x / x.std() * 1.1)
    return (0.5 + 0.5 * x).astype(np.float32)


def ce_brain(w=160, h=88):
    """The crest of the cockscomb from above, 0.16 x 0.088 m: thick velvet lips that touch each other and run to and fro like a brain, narrow dark folds between them, crimped every 2 to 3 mm."""
    q = 4
    rng = rng_of("brain", 1)
    H, W = h * q, w * q
    from scipy import ndimage as ndi
    f = 0.68 * worms(H, W, 11.0 * q, 3, 6) + 0.32 * worms(H, W, 6.0 * q, 4, 6)
    dx, dy = (L.fbm(rng, H, W, 9 * q, 3) * 4.5 * q for _ in range(2))                                                 # crooked, no two lips of one breadth
    f = ndi.map_coordinates(f, [np.arange(H)[:, None] + dy, np.arange(W)[None] + dx], order=1, mode="wrap").astype(np.float32)
    big, mid, fine = L.fbm(rng, H, W, 22 * q, 2), L.fbm(rng, H, W, 2.6 * q, 2), L.fbm(rng, H, W, 1.0 * q, 2)
    lip = np.clip((f - 0.10) / 0.62, 0, 1) ** 0.65 * (1 + 0.14 * mid)
    g, r, e = (np.asarray(c, np.float32) for c in CREST)
    c = mix(np.broadcast_to(g, (H, W, 3)), r, 0.22 + 0.78 * smooth(0.0, 0.75, lip))
    c = mix(c, e, smooth(0.75, 1.05, lip) * (0.20 + 0.45 * smooth(-0.2, 0.5, mid)))
    c = c * (1 + 0.22 * big + 0.20 * mid + 0.14 * fine)[..., None]
    return {"albedo": np.clip(c, 0.004, 1), "normal": L._slopes(0.0032 * lip + 0.0006 * mid, 0.001 / q, 0.001 / q), "through": 0.20 + 0.15 * f, "gloss": np.full(f.shape, 0.08, np.float32), "size_m": (w / 1000, h / 1000)}


def ce_crest(w=192, h=80, seed=5):
    """The flank of the cockscomb: velvet in fine pleats that fan out of the neck, pale scales with the seed below. u runs round the head (0.24 m), v from the neck to
    the edge."""
    rng = rng_of("crest", seed)
    q = 4
    v = (1 - (np.arange(h * q) + 0.5) / (h * q))[:, None].repeat(w * q, 1).astype(np.float32)
    u = ((np.arange(w * q) + 0.5) / (w * q))[None].repeat(h * q, 0).astype(np.float32)
    big, fine = L.fbm(rng, h * q, w * q, 20 * q, 3), L.fbm(rng, h * q, w * q, 1.5 * q, 2)
    ph = u * 2 * math.pi * 30 + 1.1 * big + 1.5 * smooth(0.55, 1.0, v) * np.sin(u * 2 * math.pi * 9 + 1)             # a pleat every 8 mm at the rim
    fold = 0.5 + 0.5 * np.cos(ph)
    half = 0.5 + 0.5 * np.cos(2 * ph + 1.0)                          # and between two of them a second one, near the rim only
    k = smooth(0.55, 0.9, v)
    ridge = fold * (1 - 0.4 * k) + half * 0.4 * k
    g, r, e = (np.asarray(c, np.float32) for c in CREST)
    c = mix(np.broadcast_to(g, u.shape + (3,)), r, smooth(0.05, 0.75, ridge) * (0.70 + 0.30 * smooth(0.3, 0.9, v)))
    c = mix(c, e, smooth(0.90, 0.99, v) * 0.55)
    pale = smooth(0.50, 0.14, v + 0.12 * big)
    husk = smooth(0.35, 0.75, L.fbm(rng, h * q, w * q, 2.6 * q, 2, cell_x=1.6 * q))                                   # chaffy scales, silvery pink, dark between them
    c = mix(c, (0.46, 0.17, 0.20), pale * 0.75 * (0.25 + 0.75 * husk))
    c = c * (1 + 0.10 * fine)[..., None]
    rel = 0.0016 * ridge * smooth(0.1, 0.8, v) + 0.0006 * husk * pale
    return {"albedo": np.clip(c, 0.004, 1), "normal": L._slopes(rel, 0.24 / (w * q), 0.10 / (h * q)), "through": 0.25 + 0.1 * v, "gloss": np.full(v.shape, 0.08, np.float32), "size_m": (0.24, 0.10)}


# ---------------------------------------------------------------- four-o'clock (oshiroibana)

MIRA = {"m": ((0.60, 0.05, 0.36), (0.44, 0.03, 0.27), (0.62, 0.16, 0.42)), "w": ((0.68, 0.67, 0.63), (0.60, 0.61, 0.50), (0.70, 0.69, 0.66))}         # limb, throat, folds


def mi_leaf(k):
    lf = L.leaf("four_oclock", ("mi", k), 1870, age=(0, 0.1, 0.45)[k], length=(0.078, 0.066, 0.074)[k], ratio=0.62, top=((0.175, 0.258, 0.098), (0.195, 0.275, 0.105), (0.32, 0.31, 0.12))[k], holes=(0.3, 2, 1)[k])
    return flat(lf, petiole=0.016)


def mi_limb(c, seed=0):
    """The open mouth from the front: a disc of ten bumps, creased like a fan; the hole of the tube in the middle."""
    rim, thr, star = MIRA[c]
    m = F.funnel([(0.0012, -0.008), (0.0016, -0.004), (0.0032, -0.0012), (0.0080, 0.0), (0.0130, 0.0006), (0.0150, 0.0)], F.funnel_mat(rim, throat=thr, star=star, star_w=0.16, throat_at=0.20, seed=seed, through=0.8),
                 folds=5, fold_depth=0.10, ruffle=0.02, seed=seed)
    a = np.arctan2(m.v[:, 1], m.v[:, 0])
    r = np.hypot(m.v[:, 0], m.v[:, 1])
    f = 1 - 0.10 * smooth(0.010, 0.015, r) * (0.5 + 0.5 * np.cos(a * 10 + 0.0)) ** 2
    m.v[:, 0] *= f
    m.v[:, 1] *= f
    out = [m]
    if c == "m":                                                                                      # five bent stamens with yellow balls
        col = (0.50, 0.06, 0.32)
    else:
        col = (0.58, 0.40, 0.46)
    rng = rng_of("stam", seed)
    a = np.arange(6) * 1.05 + rng.normal(0, 0.2, 6)
    e = np.stack([np.cos(a) * 0.0042, np.sin(a) * 0.0042 - 0.001, np.full(6, 0.010)], 1)
    out.append(F.hairs(np.zeros((6, 3)) + [0, 0, 0.002], e, 0.0006, col))
    return out + [F.ball(p, 0.0009, (0.62, 0.50, 0.12), n=4) for p in e]


def mi_tube(c, closed=False):
    """Tube from the side, foot at 0, 0; closed = the club of tomorrow."""
    rim, thr, _ = MIRA[c]
    pale = np.asarray((0.52, 0.30, 0.26)) if c == "m" else np.asarray((0.52, 0.55, 0.38))
    if closed:
        m = tube_side((0.0011, 0.0010, 0.0011, 0.0013, 0.0020, 0.0030, 0.0028, 0.0010), (0, 0.006, 0.013, 0.019, 0.024, 0.029, 0.033, 0.037), pale, np.asarray(rim) * 0.85, folds=5, ribs=0.14)
    else:
        m = tube_side((0.0013, 0.0011, 0.0012, 0.0014, 0.0018, 0.0026, 0.0044), (0, 0.007, 0.014, 0.020, 0.025, 0.029, 0.032), pale, np.asarray(rim) * 0.92, folds=5, ribs=0.05)
    return [m] + mi_bell()


def mi_bell(open_=0.0):
    sep = L.leaf_set("lance", 3, seed="mib", ppm=5000, length=0.0115, ratio=0.36, petiole=0, top=(0.215, 0.300, 0.120))
    return F.side(F.petals_round(sep, 5, 0.0008, 1.15 - open_, seed=2, z=-0.001, droop=0.1))


def mi_string():
    """Withered: black-brown curled string with a knob."""
    k = np.linspace(0, 1, 14)
    line = np.stack([0.0035 * np.sin(k * 7) * k, 0.021 * k, 0.002 * np.cos(k * 6) * k], 1)
    return [L.tube(line, 0, 0, (0.20, 0.10, 0.07), (0.13, 0.06, 0.06), sides=8, radii=np.r_[np.linspace(0.0010, 0.0008, 9), 0.0011, 0.0017, 0.0020, 0.0015, 0.0004]), F.ball((0, 0.0005, 0), 0.0016, (0.25, 0.30, 0.13), n=5)] + mi_bell(0.2)


def mi_seed():
    sep = L.leaf_set("lance", 3, seed="mis", ppm=5000, length=0.0095, ratio=0.42, petiole=0, top=(0.225, 0.295, 0.120))
    out = F.petals_round(sep, 5, 0.0015, 0.15, seed=4, droop=0.2)
    b = F.ball((0, 0, 0.0030), 0.0036, (0.05, 0.048, 0.045), (1, 1, 1.0), n=8, mat=F._solid(0.55))
    return out + [b]


# ---------------------------------------------------------------- zinnia

ZINN = {"p": recolour([(0, (0.44, 0.045, 0.22)), (0.6, (0.57, 0.07, 0.31)), (1, (0.60, 0.12, 0.37))]), "r": recolour([(0, (0.52, 0.10, 0.03)), (0.5, (0.60, 0.13, 0.045)), (1, (0.63, 0.18, 0.06))]),
        "f": recolour([(0, (0.42, 0.20, 0.16)), (0.5, (0.50, 0.31, 0.25)), (1, (0.52, 0.38, 0.27))])}


def zi_leaf(k):
    lf = L.leaf("zinnia", ("zi", k), 1870, age=(0, 0.12, 0.45)[k], length=(0.072, 0.064, 0.07)[k], top=((0.200, 0.275, 0.120), (0.215, 0.290, 0.125), (0.33, 0.31, 0.15))[k], dust=(0.1, 0.2, 0.5)[k])
    return flat(lf)


def zi_core(seed=0):
    rng = rng_of("zcore", seed)
    out = F.disc(0.0062, 60, (0.30, 0.09, 0.05), (0.22, 0.20, 0.08), dome=0.5, seed=seed, tip=(0.40, 0.13, 0.05))
    st = F.petal_set("fleabane", 3, seed=1, ppm=6000, length=0.0024, ratio=0.5, **recolour([(0, (0.62, 0.42, 0.03)), (1, (0.68, 0.52, 0.06))]))
    for i in range(13):
        a = i * 2 * math.pi / 13 + rng.normal(0, 0.1)
        q = 0.0045 + rng.uniform(-0.0004, 0.0012)
        out += [m.move((math.cos(a) * q, math.sin(a) * q, 0.0028)) for m in F.petals_round(st, 5, 0.0002, 0.25, seed=(seed, i), turn=a)]
    return out


def zi_head(c, seed=0, rows=4, n=14):
    """Zinnia as the gardens have it: four rows of stiff rays laid like the tiles of a roof, the inner ones shorter and steeper, a small core."""
    pt = F.petal_set("zinnia", 6, seed=("z", c, seed), ppm=5000, ratio=0.46, **dict(ZINN[c], brown=0.8 if c == "f" else 0.1))
    out = []
    for k in range(rows):
        out += F.petals_round(pt, n - 2 * k, 0.0046 - 0.0010 * k, 0.05 + 0.23 * k, 0.80 - 0.145 * k, seed=(seed, k), turn=0.24 * k, z=0.001 + 0.0013 * k, droop=0.35, curl=0.3)
    return out + [m.scale(0.72).move((0, 0, 0.0040)) for m in zi_core(seed)]


def zi_cup():
    """Scales with a black rim, like a fish."""
    sc = F.petal_set("bract", 4, seed="zc", ppm=6000, length=0.0062, ratio=0.95, a=0.7, b=0.3, edge=(0.045, 0.04, 0.03), edge_width=0.20, brown=0.0, veins=5, **recolour([(0, (0.24, 0.31, 0.13)), (1, (0.29, 0.36, 0.16))]))
    out = [L.tube([(0, 0, 0), (0, 0.004, 0), (0, 0.012, 0)], 0, 0, (0.24, 0.31, 0.13), sides=14, radii=[0.002, 0.0055, 0.0085])]
    for j in range(4):
        r, y = (0.0036, 0.0062, 0.0076, 0.0084)[j], 0.0012 + j * 0.0026
        for i in range(9):
            a = (i + 0.5 * (j % 2)) * 2 * math.pi / 9
            o = np.array([math.cos(a), 0, math.sin(a)])
            out.append(sc[i % 4].mesh(4, 5, 1.0, seed=i, fold=-0.2, droop=0.1, curl=-0.3).frame(frame_of(unit(o * 0.45 + [0, 1, 0]), o), o * r + [0, y, 0]))
    return out


# ---------------------------------------------------------------- sunflower

S_RAY = recolour([(0, (0.56, 0.31, 0.015)), (0.3, (0.61, 0.42, 0.015)), (1, (0.63, 0.47, 0.025))])
S_RAY_OLD = recolour([(0, (0.40, 0.24, 0.05)), (0.4, (0.50, 0.34, 0.08)), (1, (0.42, 0.27, 0.11))])


def su_ray(k):
    if k < 3:
        return flat(F.petal("sunflower", ("su", k), 3000, length=(0.068, 0.062, 0.071)[k], ratio=(0.27, 0.32, 0.25)[k], **dict(S_RAY, vein_col=(0.50, 0.28, 0.01))))
    return flat(F.petal("sunflower", ("su", k), 3000, length=0.058, ratio=0.24, **dict(S_RAY_OLD, brown=1.6)))


def su_disc(state, seed=0, r=0.062):
    if state == "bloom":                                          # brown rings with yellow dust outside, grey-green buttons in the middle
        rng = rng_of("sud", seed)
        n = 520
        out = [F.ball((0, 0, -0.004), r * 0.99, (0.10, 0.065, 0.04), (1, 1, 0.10), n=16, through=0.0)]
        size = r * 1.8 / math.sqrt(n)
        for i in range(n):
            q = math.sqrt((i + 0.5) / n)
            a = i * GOLDEN
            p = np.array([q * r * math.cos(a), q * r * math.sin(a), 0.010 * (1 - q * q) - 0.004 * math.exp(-(q / 0.35) ** 2)])
            c = np.array([0.20, 0.115, 0.055]) if q > 0.55 else np.array([0.20, 0.175, 0.085]) * (1 - 0.3 * (0.55 - q))
            tip = np.array([0.46, 0.27, 0.05]) if 0.62 < q + rng.normal(0, 0.04) < 0.84 else c * 1.35 if q < 0.62 else np.array([0.17, 0.09, 0.045])
            h = size * (1.5 if q > 0.55 else 0.7) * rng.uniform(0.8, 1.25)
            d = unit((q * math.cos(a) * 0.5, q * math.sin(a) * 0.5, 1) + rng.normal(0, 0.10, 3))
            out.append(L.tube([p, p + d * h], size * 0.44, size * 0.40, c * 0.6, c, sides=5, mat=F._solid(0.2), through=0.2))
            out.append(F.ball(p + d * h, size * 0.42, tip * rng.uniform(0.8, 1.15), n=3))
        return out
    rng = rng_of("suds", seed)                                    # ripe: black and white seeds in spirals, rags of dry florets, some eaten out by birds
    n = 430
    size = r * 1.85 / math.sqrt(n)
    out = [F.ball((0, 0, -0.004), r * 0.99, (0.20, 0.155, 0.10), (1, 1, 0.12), n=16, through=0.0)]
    for i in range(n):
        q = math.sqrt((i + 0.5) / n)
        a = i * GOLDEN
        p = np.array([q * r * math.cos(a), q * r * math.sin(a), 0.012 * (1 - q * q)])
        gone = math.hypot(p[0] - 0.024, p[1] + 0.018) < 0.017 * (1 + 0.3 * math.sin(a * 5))
        if gone:
            out.append(F.ball(p + [0, 0, -0.001], size * 0.45, np.array([0.33, 0.27, 0.18]) * rng.uniform(0.7, 1.2), (1, 1, 0.5), n=3))
            continue
        c = np.array([0.14, 0.12, 0.105]) * rng.uniform(0.7, 1.35)
        out.append(F.ball(p + [0, 0, size * 0.3], size * 0.5, c, (0.62, 1, 0.9), n=4, axis=None))
        if rng.random() < 0.35:
            out.append(L.tube([p + [0, 0, size * 0.5], p + [rng.normal(0, 0.002), rng.normal(0, 0.002), size * 1.5]], size * 0.26, size * 0.16, (0.30, 0.20, 0.10), sides=4, mat=F._solid(0.2)))
    return out


def su_leaf(k):
    """Heart-shaped with a long tip, rough, blistered between pale veins, grey-green: as the photographs of ref/sunflower have it."""
    form = dict(a=0.36, b=1.02, heart=0.10, tail=0.05, quilt=0.0028, sec=0.0019, midrib=0.0040, vein=(0.47, 0.50, 0.31), pairs=8, angle=0.92, arch=0.45, loop=False, basal=(), vein_from=0.02, vein_to=0.90, net=0.004, wave=(0.002, 0.006), teeth=20, tooth=0.0040)
    if k < 2:
        lf = L.leaf("sunflower", ("su", k), 1300, age=(0.12, 0.35)[k], length=(0.215, 0.190)[k], ratio=(0.80, 0.84)[k], top=((0.232, 0.290, 0.170), (0.246, 0.294, 0.166))[k], holes=(1, 4)[k], chew=(0.2, 0.5)[k], spots=(5, 11)[k], **form)
    else:
        lf = L.tone(L.leaf("sunflower", ("su", k), 1300, age=0.9, length=0.20, ratio=0.66, holes=5, chew=1.2, spots=12, **dict(form, wave=(0.004, 0.010))), mean=(0.30, 0.225, 0.125), spread=0.9)
    return flat(lf, petiole=0.0)


def su_bract():
    return flat(F.petal("bract", "sub", 4000, length=0.034, ratio=0.34, a=0.45, b=1.1, brown=0.5, **recolour([(0, (0.23, 0.30, 0.13)), (0.6, (0.21, 0.29, 0.12)), (1, (0.27, 0.28, 0.13))])))


def su_back(old=False, r=0.078):
    """The head from behind: a thick pale bowl, ribbed towards the stalk, with three rows of green bracts laid over each other round it."""
    rng = rng_of("suback")
    bowl, stops = ((0.30, 0.34, 0.18), [(0, (0.24, 0.31, 0.14)), (0.6, (0.20, 0.28, 0.12)), (1, (0.29, 0.28, 0.13))]) if not old else ((0.47, 0.37, 0.14), [(0, (0.36, 0.28, 0.12)), (0.5, (0.27, 0.19, 0.10)), (1, (0.20, 0.14, 0.08))])
    out = [F.ball((0, 0, 0), r * 0.90, bowl, (1, 1, 0.30), n=20, through=0.1)]
    br = F.petal_set("bract", 6, seed="sback", ppm=2600, length=0.036, ratio=0.40, a=0.45, b=1.1, brown=1.4 if old else 0.6, **recolour(stops))
    for k, (n, q, z) in enumerate(((17, 0.052, 0.012), (15, 0.040, 0.017), (12, 0.028, 0.021))):
        out += F.petals_round(br, n, q, 0.05, (1.0, 0.92, 0.80)[k], seed=("sback", k), turn=0.21 * k, z=z, droop=0.35, jitter=0.12)
    out.append(L.tube([(0, 0, 0.02), (0, 0, 0.034)], 0.013, 0.011, *(((0.40, 0.31, 0.15), (0.42, 0.32, 0.16)) if old else ((0.26, 0.33, 0.14), (0.28, 0.35, 0.16))), sides=14))
    return out


def su_front(old=False, seed=0):
    st = S_RAY_OLD if old else S_RAY
    pt = F.petal_set("sunflower", 7, seed=("front", old), ppm=2200, **dict(st, brown=1.2 if old else 0.3))
    out = []
    for k, (n, s) in enumerate(((17, 1.0), (15, 0.86))):
        out += F.petals_round(pt, n if not old else n - 6, 0.055, 0.05 + 0.25 * k, s * (0.8 if old else 1), seed=(seed, k), turn=0.18 * k, z=0.002 * k, droop=0.8 if old else 0.3, jitter=0.16 if old else 0.07)
    return out + [m.move((0, 0, 0.005)) for m in su_disc("seed" if old else "bloom", seed)]


# ---------------------------------------------------------------- rose mallow (fuyo): rolled in the evening

H_PINK = recolour([(0, (0.55, 0.22, 0.36)), (0.25, (0.62, 0.36, 0.49)), (1, (0.63, 0.40, 0.53))])


def hi_leaf(k):
    lf = L.leaf("maple", ("hi", k), 1300, length=(0.120, 0.105)[k], ratio=1.05, lobes=dict(lobes=(0.50, 0.80, 1.0, 0.80, 0.50), angles=(-1.45, -0.72, 0, 0.72, 1.45), spread=(0.70, 0.62, 0.60, 0.62, 0.70), bay=0.62, sharp=0.95, foot=0.18),
                teeth=36, tooth=0.0018, double=0.2, pairs=5, quilt=0.0007, midrib=0.0016, sec=0.0007, top=((0.180, 0.260, 0.115), (0.205, 0.280, 0.120))[k], gloss=0.18, petiole=0.0, age=(0.05, 0.25)[k], holes=(1, 3)[k])
    return flat(lf)


def hi_petal(k):
    return flat(F.petal("hibiscus", ("fu", k), 2600, length=0.060, ratio=0.98, vein_col=(0.50, 0.20, 0.36), vein=0.30, **H_PINK))


def hi_rolled():
    """Yesterday's or this evening's flower: like a wet cigar, deep pink, in its cup."""
    m = tube_side((0.004, 0.0085, 0.0105, 0.0105, 0.0095, 0.0075, 0.0035), (0, 0.010, 0.020, 0.030, 0.040, 0.047, 0.052), (0.46, 0.14, 0.27), (0.52, 0.17, 0.33), folds=3, ribs=0.12)
    a = m.v[:, 1] * 38
    x, z = m.v[:, 0].copy(), m.v[:, 2].copy()
    m.v[:, 0], m.v[:, 2] = x * np.cos(a) - z * np.sin(a), x * np.sin(a) + z * np.cos(a)
    return [m] + hi_cup()


def hi_cup():
    sep = L.leaf_set("lance", 3, seed="hic", ppm=4000, length=0.024, ratio=0.44, petiole=0, top=(0.235, 0.305, 0.140))
    thin = L.leaf_set("lance", 3, seed="hit", ppm=4000, length=0.020, ratio=0.12, petiole=0, top=(0.225, 0.290, 0.130))
    return F.side(F.petals_round(sep, 5, 0.003, 1.15, seed=1, z=-0.004, droop=-0.1, curl=0.4) + F.petals_round(thin, 9, 0.004, 0.75, seed=2, z=-0.006, droop=-0.4)) + [L.tube([(0, -0.014, 0), (0, -0.004, 0)], 0.0022, 0.004, (0.25, 0.31, 0.14), sides=8)]


def hi_bud():
    return hi_cup() + [F.ball((0, 0.008, 0), 0.0075, (0.235, 0.305, 0.140), (1, 1.0, 1.35), n=8, axis=(0, 1, 0))]


# ---------------------------------------------------------------- hydrangea after bloom

HY = {"g": recolour([(0, (0.34, 0.39, 0.22)), (0.5, (0.36, 0.40, 0.27)), (1, (0.38, 0.33, 0.33))], vein_col=(0.34, 0.30, 0.26)),
      "w": recolour([(0, (0.32, 0.27, 0.27)), (0.4, (0.40, 0.24, 0.34)), (1, (0.44, 0.24, 0.36))], vein_col=(0.30, 0.14, 0.20)),
      "b": recolour([(0, (0.32, 0.25, 0.16)), (0.5, (0.42, 0.33, 0.23)), (1, (0.38, 0.27, 0.18))], vein_col=(0.26, 0.17, 0.10))}


def hy_leaf(k):
    lf = L.leaf("hydrangea", ("hy", k), 1870 if k < 2 else 1300, age=(0.08, 0.2, 0.65)[k], length=(0.135, 0.120, 0.125)[k], top=((0.170, 0.250, 0.100), (0.190, 0.265, 0.105), (0.31, 0.27, 0.12))[k], tip_dry=(0.1, 0.7, 1.6)[k],
                spots=(2, 6, 12)[k], holes=(0.2, 1, 2)[k], gloss=0.6)
    return flat(lf, petiole=0.014)


def hy_sepal(c, k=0):
    return flat(F.petal("sepal_blue", ("hy", c, k), 5000, length=0.0165, ratio=1.0, veins=9, vein=0.55, brown=(0.8 if c != "b" else 1.5), through=0.6, **HY[c]))


def hy_floret(c, seed, size=1.0):
    return F.petals_round(F.petal_set("sepal_blue", 4, seed=("hf", c), ppm=3000, vein=0.5, brown=0.9, length=0.0145, **HY[c]), 4, 0.0012, 0.12, size, seed=seed, droop=0.3, curl=0.5) + [F.ball((0, 0, 0.001), 0.0013, (0.28, 0.27, 0.13), n=4)]


def hy_head(kinds, seed=0, r=0.062):
    """Old mophead from the front: dry sepals, green, wine-red and brown side by side."""
    rng = rng_of("hyh", seed)
    fl = [hy_floret(c, (c, i)) for c in kinds for i in range(2)]
    out = [F.ball((0, 0, 0), r * 0.80, (0.12, 0.12, 0.06), n=12, through=0.0)]
    n = 120
    for i in range(n):
        z = 1 - 1.35 * (i + 0.5) / n
        a = i * GOLDEN
        q = math.sqrt(max(0, 1 - z * z))
        d = unit(np.array([q * math.cos(a), q * math.sin(a), z]) + rng.normal(0, 0.06, 3))
        rr = r * (1 + 0.08 * math.sin(a * 2 + 1) + rng.normal(0, 0.05)) * (1.0, 0.86, 1.0)[0]
        out += [m.frame(frame_of(rng.normal(0, 1, 3), d + rng.normal(0, 0.22, 3)), d * rr * [1, 0.88, 1]) for m in fl[int(rng.integers(len(fl)))]]
    return out


# ---------------------------------------------------------------- globe amaranth, weeds, litter

def go_head(seed=0):
    """Sennichiko: ball of stiff scales on two leaf-like bracts, from the side."""
    rng = rng_of("go", seed)
    sc = F.petal_set("fleabane", 4, seed="go", ppm=6000, length=0.0085, ratio=0.42, a=0.6, b=0.9, gloss=0.4, brown=0.0, **recolour([(0, (0.52, 0.30, 0.46)), (0.4, (0.40, 0.05, 0.33)), (1, (0.44, 0.07, 0.37))]))
    out = [F.ball((0, 0.011, 0), 0.0085, (0.26, 0.03, 0.20), (1, 1, 1.05), n=8, axis=(0, 1, 0))]
    n = 130
    for i in range(n):
        y = -0.75 + 1.72 * (i + 0.5) / n
        a = i * GOLDEN
        q = math.sqrt(max(0, 1 - y * y))
        o = np.array([q * math.cos(a), y, q * math.sin(a)])
        d = unit(o * 0.8 + np.array([0, 0.75, 0]) + rng.normal(0, 0.08, 3))
        out.append(sc[i % 4].mesh(2, 4, rng.uniform(0.8, 1.05), seed=i, fold=0.5, droop=-0.2, tint=(rng.uniform(0.75, 1.15),) * 3).frame(frame_of(d, o), np.array([0, 0.011, 0]) + o * 0.0060))
    st = L.leaf_set("lance", 2, seed="gob", ppm=4000, length=0.0125, ratio=0.46, petiole=0, top=(0.105, 0.145, 0.078))
    return out + [st[0].mesh(4, 6, 1, seed=1, droop=0.3).frame(frame_of((1, 0.10, 0.25), (0, 1, 0.3)), (0, 0.002, 0)), st[1].mesh(4, 6, 1, seed=2, droop=0.4).frame(frame_of((-1, 0.05, 0.2), (0, 1, 0.3)), (0, 0.002, 0))]


def dead_leaf(k):
    lf = L.leaf(("four_oclock", "cherry")[k], ("dead", k), 1870, age=0.95, length=0.062, spots=9, holes=2)
    return flat(L.tone(lf, mean=((0.300, 0.235, 0.160), (0.345, 0.275, 0.175))[k], spread=1.1), petiole=0.012, sabre=0.2)


# ---------------------------------------------------------------- the list of cells: name -> (pixels per metre, scene, further arguments of Atlas.cell)

def parts():
    P = {}

    def add(name, ppm, scene, **k):
        P[name] = (ppm and ppm * (1.0 if name[:2] in ("su", "hy", "hi") else 1.16), scene, k)
    for k in range(4):
        add("mg_leaf%d" % k, 1500, lambda k=k: mg_leaf(k), thin=0.3)
    for k in range(2):
        add("mg_spray%d" % k, 1100, lambda k=k: mg_spray(k), thin=0.3)
    for c in "oym":
        for k in range(2):
            add("mg_ray_%s%d" % (c, k), 2100, lambda c=c, k=k: flat(mari_petals(c, 2, "ray")[k]))
        add("mg_front_%s" % c, 1250, lambda c=c: mg_head(c, 1))
    for c in "oy":
        add("mg_crest_%s" % c, 2600, lambda c=c: mg_crest(c, 2, 1.0), window=(-0.0090, -0.0090, 0.0090, 0.0090))
    add("mg_cup", 2100, mg_cup, window=(-0.0052, -0.0235, 0.0052, -0.0005))
    add("mg_old", 1800, mg_old)
    add("mg_bud", 1800, mg_bud)
    for k in range(2):
        add("vi_spray%d" % k, 1150, lambda k=k: vi_spray(k))
    for k in range(2):
        add("sa_spray%d" % k, 900, lambda k=k: sa_spray(k))
    add("mi_spray", 900, lambda: mi_spray(0))
    add("zi_spray", 900, lambda: zi_spray(0))
    for k in range(4):
        add("vi_leaf%d" % k, 1500, lambda k=k: vi_leaf(k))
    for c in "wp":
        for k in range(2):
            add("vi_petal_%s%d" % (c, k), 2100, lambda c=c, k=k: flat(F.petal("vinca", ("bed", c, k), 5000, **VINCA[c])))
        add("vi_front_%s" % c, 1400, lambda c=c: vi_flower(c, 1))
        add("vi_bud_%s" % c, 1600, lambda c=c: vi_bud(c), thin=0.3)
    for k in range(3):
        add("sa_leaf%d" % k, 1400, lambda k=k: sa_leaf(k))
    add("sa_calyx0", 2200, lambda: sa_calyx(S_RED, 1))
    add("sa_calyx1", 2200, lambda: sa_calyx(np.asarray(S_RED) * 0.86, 2))
    add("sa_calyx_old", 2200, lambda: sa_calyx(S_OLD, 3))
    add("sa_tube", 2200, lambda: sa_tube(1))
    for s in ("fresh", "half", "brown"):
        add("sa_spike_" + s, 1000, lambda s=s: sa_spike(s, 1), foot=True)
    for k in range(3):
        add("ce_leaf%d" % k, 1300, lambda k=k: ce_leaf(k))
    for c, col in (("m", C_MAG), ("y", C_GOLD)):
        for k in range(2):
            add("ce_spike_%s%d" % (c, k), 1700, lambda c=c, col=col, k=k: scales_spike(col, C_FOOT, seed=(c, k)))
        add("ce_plume_" + c, 900, lambda c=c, col=col: ce_plume(col, seed=c))
    add("ce_crest", None, ce_crest, strip=(192, 80))
    add("ce_brain", None, ce_brain, strip=(160, 88))
    for k in range(3):
        add("mi_leaf%d" % k, 1400, lambda k=k: mi_leaf(k))
    for c in "mw":
        add("mi_limb_" + c, 2300, lambda c=c: mi_limb(c, 2))
        add("mi_tube_" + c, 1900, lambda c=c: mi_tube(c))
        add("mi_bud_" + c, 1900, lambda c=c: mi_tube(c, True))
    add("mi_string", 1700, mi_string, thin=0.3)
    add("mi_seed", 2000, mi_seed)
    for k in range(3):
        add("zi_leaf%d" % k, 1400, lambda k=k: zi_leaf(k))
    for c in "pr":
        for k in range(2):
            add("zi_ray_%s%d" % (c, k), 1900, lambda c=c, k=k: flat(F.petal("zinnia", ("bed", c, k), 5000, ratio=0.48, length=0.0215, **ZINN[c])))
        add("zi_front_" + c, 1200, lambda c=c: zi_head(c, 1))
    add("zi_ray_f", 1900, lambda: flat(F.petal("zinnia", ("bed", "f"), 5000, ratio=0.42, length=0.020, **dict(ZINN["f"], brown=1.2))))
    add("zi_core", 2600, lambda: zi_core(1))
    add("zi_cup", 2200, zi_cup)
    for k in range(4):
        add("su_ray%d" % k, 1700, lambda k=k: su_ray(k))
    add("su_disc", 1870, lambda: su_disc("bloom", 1))
    add("su_seeds", 1500, lambda: su_disc("seed", 2))
    for k in range(3):
        add("su_leaf%d" % k, (1250, 1250, 950)[k], lambda k=k: su_leaf(k))
    add("su_bract", 1500, su_bract)
    for k in range(2):
        add("su_back" + ("", "_old")[k], 560, lambda k=k: su_back(k == 1), window=(-0.080, -0.080, 0.080, 0.080))
    add("su_front", 560, lambda: su_front(False))
    add("su_front_old", 520, lambda: su_front(True))
    for k in range(2):
        add("hi_leaf%d" % k, 1200, lambda k=k: hi_leaf(k))
        add("hi_petal%d" % k, 1400, lambda k=k: hi_petal(k))
    add("hi_rolled", 1500, hi_rolled)
    add("hi_bud", 1500, hi_bud)
    for k in range(3):
        add("hy_leaf%d" % k, (1300, 1300, 1100)[k], lambda k=k: hy_leaf(k))
    for c in "gwb":
        add("hy_sepal_" + c, 2100, lambda c=c: hy_sepal(c))
    add("hy_floret", 1600, lambda: hy_floret("w", 3))
    add("hy_floret_g", 1600, lambda: hy_floret("g", 5))
    add("hy_head_a", 950, lambda: hy_head("gw", 1))
    add("hy_head_b", 950, lambda: hy_head("wb", 2))
    add("go_head", 1900, go_head)
    add("ear", 1500, lambda: F.foxtail_ear(3, length=0.050, width=0.0085, bristle=0.0062, bend=0.10, ppm=2400, dense=1.25, col=(0.33, 0.38, 0.17), hair=(0.45, 0.45, 0.25), hair_tip=(0.46, 0.38, 0.26)))
    add("dead0", 1200, lambda: dead_leaf(0))
    add("dead1", 1200, lambda: dead_leaf(1))
    add("stems", None, lambda: L.stem_strip(cols=((0.265, 0.310, 0.130), (0.36, 0.20, 0.13), (0.33, 0.29, 0.17), (0.40, 0.035, 0.05)), seed=3, w=96, h=128, kinds=("green", "green", "bark", "green")), strip=(96, 128))
    add("blades", None, lambda: L.blade_strip(3, seed=5, w=72, h=256, species="foxtail", blade=(0.009, 0.20)), strip=(72, 256))
    return P


PLANTS = {"im_mari_o": (112, 112), "im_mari_y": (112, 112), "im_vinca_w": (112, 112), "im_vinca_p": (112, 112), "im_salvia": (112, 144), "im_celo_m": (96, 160), "im_celo_y": (96, 160), "im_mira_m": (128, 128),
          "im_mira_w": (128, 128), "im_zinnia_p": (112, 160), "im_zinnia_r": (112, 160), "im_gomph": (112, 112), "im_comb": (96, 160),
          "im_sun": (96, 240), "im_sun_old": (96, 240), "im_hydr": (152, 152), "im_fuyo": (152, 152)}        # whole plants for LOD2, photographed from the meshes

CRAPE = {"crape_a": lambda: F.crape_myrtle(1, length=0.185, width=0.15, flowers=78, buds=46, color=(0.60, 0.17, 0.40)),
         "crape_b": lambda: F.crape_myrtle(7, length=0.17, width=0.11, flowers=50, buds=60, color=(0.60, 0.17, 0.40)),
         "crape_young": lambda: F.crape_myrtle(4, length=0.12, width=0.07, flowers=9, buds=70, color=(0.58, 0.16, 0.38))}


def crape_petals():
    pt = F.petal_set("crape_myrtle", 6, seed="fall", ppm=4000, brown=0.8, **recolour([(0, (0.50, 0.26, 0.34)), (1, (0.60, 0.22, 0.42))]))
    return F.scattered(pt, 46, 0.09, 0.06, seed=3, flat=0.3)


def pack(sizes):
    """Shelf-free packing: every cell at the lowest, then leftmost free place (skyline of 4-pixel columns). Deterministic; tallest first."""
    W, H = SIZE
    sky = np.zeros(W // 4, int)
    for x, y, w, h in FIXED.values():
        sky[x // 4:(x + w) // 4] = np.maximum(sky[x // 4:(x + w) // 4], y + h)
    out = dict(FIXED)
    for n, (w, h) in sorted(sizes.items(), key=lambda q: (q[0] in LATE, -q[1][1], -q[1][0], q[0])):
        k = w // 4
        tops = np.array([sky[i:i + k].max() for i in range(len(sky) - k + 1)])
        i = int(np.argmin(tops))
        y = int(tops[i])
        assert y + h <= H, "the picture is full at %s (%d + %d)" % (n, y, h)
        out[n] = (i * 4, y, w, h)
        sky[i:i + k] = y + h
    return out


def r4(v):
    return int(math.ceil(v / 4.0) * 4)


LATE = ("ce_brain", "su_back", "su_back_old")                                                # cells of round 2: placed after all others, which stay where they are
KEEP = ("vi_front_w", "vi_front_p", "go_head", "su_leaf0", "su_leaf1", "su_leaf2", "zi_front_p", "zi_front_r")                      # cells whose drawing became smaller: they keep their size, so that no other cell moves (meshes of other families hold their places)


def _old_sizes():
    import json
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cells", SET + ".json"), encoding="utf-8") as f:
        return {n: tuple(c["px"][2:]) for n, c in json.load(f)["cells"].items()}


def main(only=()):
    pad = 4
    P = parts()
    scenes, sizes = {}, dict(PLANTS)
    for n, (ppm, fn, k) in P.items():
        if "strip" in k:
            sizes[n] = k["strip"]
        elif "window" in k:
            x0, y0, x1, y1 = k["window"]
            sizes[n] = (r4((x1 - x0) * ppm), r4((y1 - y0) * ppm))
        else:
            scenes[n] = fn()
            lo, hi = A.bounds(scenes[n])
            if k.get("foot"):
                lo[1] = 0
            sizes[n] = (r4((hi[0] - lo[0]) * ppm + 2 * pad), r4((hi[1] - lo[1]) * ppm + 2 * pad))
    old = _old_sizes()
    sizes.update({n: old[n] for n in KEEP if n in old})
    rects = pack(sizes)
    used = sum(r[2] * r[3] for r in rects.values()) / (SIZE[0] * SIZE[1])
    print("%d cells, %.0f %% of the picture, lowest %d" % (len(rects), used * 100, max(r[1] + r[3] for r in rects.values())), flush=True)
    todo = [n for n in rects if not only or n in only or ("parts" in only and n not in PLANTS) or ("plants" in only and n in PLANTS)]
    at = A.Atlas(SET, SIZE, rects, update=bool(only) and "parts" not in only)
    for n in [n for n in at.cells if n not in rects or tuple(at.cells[n]["px"]) != tuple(rects[n])]:
        if only and n in rects and n not in todo:
            raise SystemExit("%s has moved: run without names" % n)
        del at.cells[n]
    for n in todo:
        if n == "crape_petals":
            at.cell(n, crape_petals(), window=(0, 0, 0.09, 0.06))
        elif n in CRAPE:
            at.cell(n, CRAPE[n](), pad=pad, thin=0.3)
        elif n in P:
            ppm, fn, k = P[n]
            k = dict(k)
            if k.pop("strip", None):
                pic = fn()
                q = pic[0] if isinstance(pic, tuple) else pic
                q = dict(q, albedo=np.clip(np.asarray(q["albedo"])[..., :3] * np.asarray(gain_of(n), np.float32), 0, 1))
                at.strip(n, None, (q, pic[1]) if isinstance(pic, tuple) else q)
                continue
            sc = scenes[n] if n in scenes else fn()
            w, h = rects[n][2:]
            win = k.pop("window", None)
            if win is None and not k.get("foot"):
                lo, hi = A.bounds(sc)
                cx, cy = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2
                win = (cx - w / 2 / ppm, cy - h / 2 / ppm, cx + w / 2 / ppm, cy + h / 2 / ppm)
            at.cell(n, sc, window=win, ppm=None if win else ppm, pad=pad, gain=gain_of(n), **k)
    at.save()
    if not only or "plants" in only:
        import pl_flowers
        at = A.Atlas(SET, SIZE, rects, update=True)
        pl_flowers.photograph_plants(at)
        at.save()


# ---------------------------------------------------------------- the edging of the beds: Plant_BedWare_Color.png, 1024 x 512, colour only (0.7 MB)

WARE = {                                                           # name: metres wide, metres high (760 pixels per metre)
    "con_face": (0.39, 0.19), "con_top": (0.39, 0.10), "kerb": (0.50, 0.12), "kerb_top": (0.50, 0.10), "brick_a": (0.21, 0.10), "brick_b": (0.21, 0.10), "brick_c": (0.21, 0.06), "plank": (0.90, 0.14), "plank_b": (0.90, 0.12), "plank_end": (0.05, 0.05),
    "tile": (0.27, 0.15), "stone_a": (0.22, 0.15), "stone_b": (0.18, 0.14), "stone_c": (0.18, 0.12), "pole": (0.022, 0.42), "bamboo": (0.022, 0.42), "stake": (0.045, 0.36), "label": (0.022, 0.10), "string": (0.012, 0.10), "dark": (0.02, 0.02), "bark": (0.05, 0.30),
}
WARE_PPM = 760


def ware():
    """Painted with the tools of the pots family (pots_ware.py: CC0 scans, lime, algae, splashes of earth); own names, own picture."""
    import json
    import pots_ware as W
    from PIL import Image
    W.CELLS.update({"bw_" + k: (int(round(w * WARE_PPM)), int(round(h * WARE_PPM))) for k, (w, h) in WARE.items()})
    MOSS, WET = (0.215, 0.250, 0.115), (0.20, 0.19, 0.16)

    def concrete(n, mean, scale=1.5, at_=(0, 0), top=0.45, seed=0, grain=1400, algae=0.75):
        w = W.Wall("bw_" + n, lambda s: W.tone(W.src("Concrete036", s.h, s.w, scale, at=at_), mean, 1.6, 0.4))
        W.lumps(w, int(grain * w.w * w.h / 40000), (0.7, 2.0), [(0.45, 0.44, 0.40), (0.25, 0.24, 0.22), (0.35, 0.34, 0.31), (0.30, 0.27, 0.23)], 20 + seed, 0.3, 0.5)
        w.lay(WET, 0.50 * smooth(-0.1, 0.8, w.f(70)))
        w.runs((0.17, 0.165, 0.14), 0.55, 14, 1.0, (0.3, 1.0), (1.5, 6))
        w.algae(top, algae, side=0.3, col=MOSS)
        return w.splash(260, 0.45, veil=0.45)

    def flat(w, amount=0.5, cell=34):                              # seen from above: moss in patches, dust
        k = smooth(0.10, 0.45, w.f(cell) + 0.30 * w.f(8))
        m = W.tone(W.src("Moss002", w.h, w.w, 0.9), (0.185, 0.225, 0.080), 1.3, 0.6)
        w.c = w.c * (1 - amount * k[..., None]) + m * (amount * k[..., None])
        return w

    def brick(n, mean, seed, lime=0.35):
        w = W.Wall("bw_" + n, lambda s: W.tone(W.src("Clay005", s.h, s.w, 1.6, at=(seed * 97, seed * 53)), mean, 1.7, 0.6)).clouds(0.20, 26)
        W.lumps(w, 170, (0.7, 2.2), [(0.22, 0.12, 0.09), (0.48, 0.30, 0.22), (0.30, 0.16, 0.12)], 30 + seed, 0.2, 0.45)
        e = np.minimum(np.minimum(w.u, 1 - w.u) * w.w, np.minimum(w.v, 1 - w.v) * w.h)
        w.lay((0.47, 0.34, 0.27), 0.55 * smooth(5, 1, e + 3 * w.f(12)))
        return flat(w.lime(0.1, 1.0, lime).splash(90, 0.6, veil=0.3), 0.55, 40)

    def plank(n, seed, mean):
        w = W.Wall("bw_" + n, lambda s: W.tone(W.src("Planks009", s.h, s.w, 0.85, at=(10 + 300 * seed, 60 + 140 * seed), turn=True), mean, 2.0, 0.35))
        w.mul(1 + 0.20 * w.f(4, 150, 3) + 0.12 * w.f(34, 200))
        w.mul(1 - 0.60 * smooth(0.60, 0.86, w.f(3.2, 130, 2) * 0.5 + 0.5))
        yy, xx = np.mgrid[0:w.h, 0:w.w]
        for x, y in ((0.05, 0.3), (0.05, 0.72), (0.52, 0.34), (0.95, 0.68)):         # nails with rust below
            d = np.hypot(xx - x * w.w, yy - (1 - y) * w.h)
            w.lay((0.28, 0.13, 0.06), 0.75 * smooth(5, 1.5, d)).lay((0.26, 0.15, 0.09), 0.5 * np.exp(-((xx - x * w.w) / 2.6) ** 2) * smooth(0, 4, yy - (1 - y) * w.h) * smooth(46, 6, yy - (1 - y) * w.h))
        w.lay((0.19, 0.21, 0.12), 0.45 * smooth(0.0, 0.8, w.f(40))).algae(0.45, 0.65, side=0.6, col=MOSS)
        return w.splash(300, 0.5, veil=0.5).mul(1 - 0.35 * smooth(0.10, 0.0, np.minimum(w.v, 1 - w.v)))

    def tile_():                                                   # old roof tile, silver-grey smoked clay, set upright
        w = W.Wall("bw_tile", lambda s: W.tone(W.src("Clay005", s.h, s.w, 1.2, at=(40, 300)), (0.235, 0.240, 0.245), 1.2, 0.15)).clouds(0.16, 60)
        w.lay((0.36, 0.37, 0.37), 0.35 * smooth(0.1, 0.8, w.f(44))).lay((0.43, 0.42, 0.36), 0.6 * smooth(0.62, 0.72, w.f(12) * 0.5 + 0.5))         # smoke worn off, lichen
        return w.algae(0.40, 0.7, side=0.2, col=MOSS).splash(160, 0.5, veil=0.4).chips(2, (0.33, 0.32, 0.30), (3, 8))

    def stone(n, seed, mean, moss):
        w = W.Wall("bw_" + n, lambda s: W.tone(W.src("Concrete036", s.h, s.w, 0.8, at=(90 * seed, 170 * seed)), mean, 1.5, 0.4)).clouds(0.24, 34).mul(1 + 0.16 * W.Wall("bw_" + n, mean).f(5, oct=2))
        w.lay(np.array(mean) * 1.5, 0.5 * smooth(0.55, 0.75, w.f(16, 60) * 0.5 + 0.5))
        w.lay((0.46, 0.46, 0.38), 0.55 * smooth(0.70, 0.80, w.f(9) * 0.5 + 0.5))
        return flat(w.algae(0.45, 0.6, col=MOSS).splash(110, 0.5, veil=0.45), moss, 30)

    def rod(n, like):
        w0, h0 = W.CELLS[like]
        c = np.asarray(W.paint(like), np.float32)
        w = W.Wall("bw_" + n, (0, 0, 0))
        w.c = np.asarray(Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8)).resize((w.w, h0), Image.LANCZOS), np.float32)[np.minimum(np.arange(w.h) * h0 // w.h, h0 - 1)] / 255
        x = np.abs(w.u - 0.5) * 2
        return w.mul(1 - 0.35 * x ** 3).splash(30, 0.2)

    def plain(n, col, amount=0.12, cell=9):
        return W.Wall("bw_" + n, col).clouds(amount, cell)
    make = {
        "con_face": lambda: concrete("con_face", (0.330, 0.322, 0.295), 1.5, (0, 0), 0.50, 1), "con_top": lambda: flat(concrete("con_top", (0.300, 0.290, 0.262), 1.3, (300, 80), 0.0, 2, algae=0.0).lay((0.20, 0.17, 0.13), 0.35), 0.65),
        "kerb": lambda: concrete("kerb", (0.355, 0.348, 0.325), 0.9, (500, 40), 0.40, 3, 700, 0.6), "kerb_top": lambda: flat(concrete("kerb_top", (0.345, 0.337, 0.312), 0.9, (120, 400), 0.0, 4, 700, 0.0), 0.35),
        "brick_a": lambda: brick("brick_a", (0.370, 0.190, 0.135), 1), "brick_b": lambda: brick("brick_b", (0.310, 0.165, 0.125), 2, 0.2), "brick_c": lambda: brick("brick_c", (0.400, 0.225, 0.155), 3, 0.45),
        "plank": lambda: plank("plank", 0, (0.300, 0.270, 0.225)), "plank_b": lambda: plank("plank_b", 1, (0.255, 0.225, 0.185)), "plank_end": lambda: plain("plank_end", (0.25, 0.215, 0.165)),
        "tile": tile_, "stone_a": lambda: stone("stone_a", 1, (0.270, 0.262, 0.242), 0.55), "stone_b": lambda: stone("stone_b", 2, (0.235, 0.238, 0.230), 0.70), "stone_c": lambda: stone("stone_c", 3, (0.300, 0.270, 0.230), 0.35),
        "pole": lambda: rod("pole", "pole_green"), "bamboo": lambda: rod("bamboo", "bamboo"), "stake": lambda: W.Wall("bw_stake", lambda s: W.tone(W.src("Planks009", s.h, s.w, 0.8, at=(400, 20)), (0.27, 0.235, 0.185), 1.9, 0.35)).algae(0.3, 0.6, col=MOSS).splash(60, 0.4),
        "label": lambda: plain("label", (0.50, 0.495, 0.455), 0.08, 12).lay((0.30, 0.27, 0.21), 0.4 * smooth(0.45, 0.0, W.Wall("bw_label", (0, 0, 0)).v)).splash(30, 0.6), "string": lambda: plain("string", (0.42, 0.34, 0.22), 0.25, 3), "dark": lambda: plain("dark", (0.05, 0.045, 0.04)),
        "bark": lambda: plain("bark", (0.24, 0.205, 0.165), 0.22, 7),
    }
    size = (1024, 512)
    rects, used = W.pack({k: W.CELLS["bw_" + k] for k in WARE}, size, 3)
    pic = np.zeros((size[1], size[0], 3), np.float32) + 0.2
    js = {}
    for n, (x, y, w, h) in rects.items():
        c = make[n]().c * (1.15 if n in ("pole", "bamboo", "string", "stake") else 1.0 if n in ("label", "dark", "bark") else 1.36)           # as bright as the walls and kerbs of the town
        assert c.shape == (h, w, 3), n
        pic[y - 3:y + h + 3, x - 3:x + w + 3] = np.pad(c, ((3, 3), (3, 3), (0, 0)), "edge")
        js[n] = [round((x + 0.5) / size[0], 6), round(1 - (y + h - 0.5) / size[1], 6), round((x + w - 0.5) / size[0], 6), round(1 - (y + 0.5) / size[1], 6), *WARE[n]]
    d = os.path.join(A.TEX, "Plant_BedWare")
    os.makedirs(d, exist_ok=True)
    f = os.path.join(d, "Plant_BedWare_Color.png")
    Image.fromarray((np.clip(pic, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB").save(f, compress_level=9)
    with open(os.path.join(A.CELLS, "BedWare.json"), "w", encoding="utf-8") as fh:
        json.dump({"set": "BedWare", "size": list(size), "cells": js}, fh, separators=(",", ":"), sort_keys=True)
        fh.write("\n")
    print("Plant_BedWare: %d cells, %.0f %% used" % (len(js), used * 100), flush=True)
    return f


if __name__ == "__main__":
    if sys.argv[1:] in ([], ["ware"]):
        ware()
    if sys.argv[1:] != ["ware"]:
        main(set(",".join(sys.argv[1:]).split(",")) if len(sys.argv) > 1 else ())
