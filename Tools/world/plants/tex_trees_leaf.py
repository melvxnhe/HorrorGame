"""tex_trees_leaf.py - Plant_TreeLeaf (colour 2048 x 2048, relief 1024 x 1024): sprays, single leaves, blossom, moss of the trees. Called by tex_trees.py; layout CELLS; cells JSON plants/cells/TreeLeaf.json.

Every spray: foot of its twig at (0, 0), growing to +y, upper side of the leaves to the eye, true scale (about 600 pixels a metre). "<species>_leaf": single leaves for real geometry, slots of SLOTS
(leaf_boxes() gives the five points of tree_grow.leaf_quad). Other families may use the cells (material IW_Plant_TreeLeaf... of pl_trees.py): zel, cher, dog, crape, cam, shii, oak, osm, gink, kaki, maple, willow.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import atlas as A  # noqa: E402
import flowers as F  # noqa: E402
import leaves as L  # noqa: E402

Q = 256
CELLS = {}


def _row(y, names, x=0, w=Q, h=Q):
    for n in names:
        CELLS[n] = (x, y, w, h)
        x += w


_row(0, ["zel_a", "zel_b", "zel_c", "zel_d", "zel_e", "cher_a", "cher_b", "cher_c"])
_row(256, ["cher_d", "dog_a", "dog_b", "dog_c", "dog_d", "crape_a", "crape_b", "crape_c"])
_row(512, ["crape_d", "crape_e", "cam_a", "cam_b", "cam_c", "cam_d", "shii_a", "shii_b"])
_row(768, ["shii_c", "oak_a", "oak_b", "oak_c", "osm_a", "osm_b", "osm_c", "gink_a"])
_row(1024, ["gink_b", "gink_c", "gink_d", "kaki_a", "kaki_b", "maple_a", "maple_b", "maple_c"])
_row(1280, ["willow_a", "willow_b", "willow_c", "willow_d", "willow_e", "willow_f"], w=128, h=768)
_row(1280, ["zel_leaf", "cher_leaf", "dog_leaf", "crape_leaf", "cam_leaf"], x=768, h=128)
_row(1408, ["shii_leaf", "oak_leaf", "osm_leaf", "gink_leaf", "kaki_leaf"], x=768, h=128)
_row(1536, ["maple_leaf", "willow_leaf"], x=768)
_row(1536, ["twig_a", "twig_b"], x=1280)
_row(1536, ["bloom_a", "bloom_b"], x=1792, w=128, h=128)                            # single flowers of the crape myrtle from the front, 4.6 cm; c a little shut, from the side; d round buds and green capsules
_row(1664, ["bloom_c", "bloom_d"], x=1792, w=128, h=128)
_row(1792, ["moss", "lichen", "web", "litter", "flower_b"], x=768)

# what replaces what: mean albedo of the covered pixels (0-1 sRGB). Old: StreetLeafAtlas zelkova 0.265 0.357 0.117, crape 0.331 0.378 0.199 (with blossom), dogwood 0.236 0.349 0.142; wood x (0.82, 0.76, 0.66);
# LeafAtlas ginkgo 0.269 0.340 0.117, broad 0.161 0.224 0.087; willow 0.334 0.406 0.189. Hue from research/trees_shrubs.md section 7, value (0.3 R + 0.59 G + 0.11 B) within 8 % of the old cell.
MEAN = {"zel": (0.266, 0.343, 0.118), "cher": (0.259, 0.336, 0.114), "dog": (0.259, 0.334, 0.111), "crape": (0.255, 0.337, 0.116), "cam": (0.220, 0.281, 0.093),
        "shii": (0.205, 0.261, 0.089), "oak": (0.212, 0.269, 0.109), "osm": (0.246, 0.315, 0.107), "gink": (0.267, 0.339, 0.109), "kaki": (0.232, 0.323, 0.114), "maple": (0.257, 0.341, 0.124), "willow": (0.326, 0.431, 0.200)}
# G / R 1.27 to 1.39, one tenth less than in round 1 (ROUND2B point 2: beside a warm lantern a leaf goes olive; by day the plant keeps 1.20). Under 1.17 the shader takes the leaf for dry (AQ-B7)

SP = {                                                                             # own species: base in leaves.SPECIES and what differs
    "zel": ("zelkova", dict(length=0.062)),
    "cher": ("cherry", dict(tail=0.20, ratio=0.50, a=0.70, b=0.95, tooth=0.0020)),
    "dog": ("dogwood", dict(tail=0.13, ratio=0.54)),
    "crape": ("crape_myrtle", dict(length=0.054, spacing=0.026)),
    "cam": ("camphor", {}),
    "shii": ("oak", dict(length=0.090, ratio=0.36, teeth=0, tail=0.12, gloss=0.6, top=(0.170, 0.255, 0.095), under=(0.41, 0.38, 0.28), lay="alternate", petiole=0.010, spacing=0.018)),
    "oak": ("oak", dict(length=0.100, ratio=0.30, lay="spiral", spacing=0.008, under=(0.40, 0.44, 0.34))),
    "osm": ("oak", dict(length=0.095, ratio=0.36, teeth=7, tooth=0.0008, a=0.75, b=0.85, tail=0.05, lay="opposite", spacing=0.026, petiole=0.008, gloss=0.5, quilt=0.0005, fold=(0.25, 0.5), age=0.15, tip_dry=0.5)),
    "gink": ("ginkgo", dict(length=0.052)),
    "kaki": ("dogwood", dict(length=0.118, ratio=0.56, a=0.6, b=0.85, tail=0.13, gloss=0.8, vein_to=0.8, lay="alternate", spacing=0.030, under=(0.40, 0.45, 0.32), tip_dry=0.2, age=0.1, wave=(0.001, 0.003))),
    "maple": ("maple", dict(length=0.060, lobes=dict(lobes=(0.62, 0.90, 1.0, 0.90, 0.62, 0.32, 0.32), angles=(-1.42, -0.72, 0, 0.72, 1.42, 2.2, -2.2), spread=(0.40, 0.46, 0.48, 0.46, 0.40, 0.34, 0.34), bay=0.40, sharp=1.0),
                            petiole=0.026)),
    "willow": ("willow", {}),
}
SLOTS = {"willow": (14, 2)}                                                        # columns, rows of the leaf cell; else 4 x 2


SHINE = {"cam": (0.34, 0.50), "osm": (0.30, 0.42), "oak": (0.30, 0.40), "shii": (0.28, 0.36), "kaki": (0.36, 0.55), "crape": (0.16, 0.30)}      # share of the lacquered leaves that mirror the sky, how strongly


def leaves(sp, n, seed, ppm=1300, **ch):
    base, d = SP[sp]
    ls = L.leaf_set(base, n, seed=seed, ppm=ppm, **{**d, **ch})
    if sp in SHINE and n > 2 and "top" not in ch:                                  # light probes give no gleam: it is painted, else camphor, persimmon and mulberry look the same
        for i in range(int(round(n * SHINE[sp][0]))):
            ls[i * 2 % n] = shine(ls[i * 2 % n], SHINE[sp][1])
    return ls


def shine(lf, k):
    """The sky mirrored in one half of a lacquered leaf: a patch between midrib and rim, broken by the side veins."""
    m = lf.mat
    t = m.top.astype(np.float32) / 255
    h, w = t.shape[:2]
    x0, y0, x1, y1 = lf.box
    x, y = np.meshgrid(x0 + (np.arange(w) + 0.5) / w * (x1 - x0), y1 - (np.arange(h) + 0.5) / h * (y1 - y0))
    half = np.interp(y, lf.rows[:, 0], lf.rows[:, 2])
    u, v = x / np.maximum(half, 1e-5), y / lf.length
    sm = lambda a, b, q: np.clip((q - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((q - a) / (b - a), 0, 1))
    a = sm(0.10, 0.30, u) * sm(0.98, 0.70, u) * sm(0.06, 0.24, v) * sm(0.94, 0.66, v) * (0.84 + 0.16 * np.sin(38 * (v - 0.35 * u)))
    a = np.clip(a * k * 1.25, 0, 0.8)[..., None]
    t[..., :3] = t[..., :3] * (1 - a) + np.array((0.50, 0.59, 0.60), np.float32) * a
    n = L.Mat(t, m.under[..., :3].astype(np.float32) / 255, None, 0.5, 0.5, m.relief, m.under_gloss, m.name + "sh")
    n.surf = m.surf
    return L.Leaf(n, lf.box, lf.rows, lf.sp, lf.name + "sh")


def mixed(sp, seed, n=8, good=3, old=1, yellow=0, **ch):
    """Healthy leaves, some eaten and spotted ones, a yellow one."""
    ls = leaves(sp, n, seed, **ch) * good
    ls += leaves(sp, max(1, old), seed + 51, age=0.45, holes=2.5, chew=1.5, spots=6, **{k: v for k, v in ch.items() if k not in ("age", "holes", "spots")})
    if yellow:
        ls += leaves(sp, yellow, seed + 77, top=(0.46, 0.40, 0.12), vein=(0.52, 0.47, 0.20), age=0.3, spots=6)
    return ls


def zel(i):
    ls = mixed("zel", 10 * i, old=2, yellow=i == 3)
    if i == 4:                                                                     # sprout of an old cut: one long shoot, leaves in two rows
        return L.twig(ls, length=0.40, spacing=0.024, side=0, seed=44, sizes=(0.7, 1.0, 1.15, 0.8), flat=0.9, jitter=0.12, start=0.04, scale=1.0, zigzag=0.16)
    return L.twig(ls, length=(0.36, 0.38, 0.33, 0.37)[i], spacing=0.020, side=(10, 8, 11, 7)[i], side_len=(0.55, 0.62, 0.5, 0.6)[i], seed=3 + i, sizes=(0.7, 1.0, 1.05, 0.7), side_angle=(0.90, 0.8, 1.0, 0.75)[i],
                  depth=0.18, flat=0.93, jitter=0.11, scale=0.92, zigzag=0.14)


def spurs(ls, seed, length, every, per, side=3, scale=1.0, hang=0.5):
    """Twig with short spurs, a rosette of hanging leaves on each (cherry), and longer side shoots."""
    r = L.rng_of("spurs", seed)
    main = L.stem((0, 0, 0), (r.normal(0, 0.08), 1, 0), length, 0.0032, 0.0014, wobble=0.4, zigzag=0.10, n=26, seed=(seed, "m"))
    out, stems = [main.tube((0.27, 0.22, 0.18), (0.33, 0.27, 0.19), kind="bark")], [(main, 0.12)]
    for k in range(side):
        p, T, rr = main.at(length * (0.15 + 0.55 * (k + r.uniform(0.2, 0.8)) / side))
        s = 1 if k % 2 else -1
        st = L.stem(p, L.unit(T * 0.75 + np.array([s * 0.75, 0, r.uniform(-0.25, 0.2)])), length * r.uniform(0.35, 0.55), 0.0022, 0.0011, wobble=0.4, n=14, seed=(seed, k), towards=(0, 1, 0), light=0.3)
        out.append(st.tube((0.28, 0.23, 0.18), (0.33, 0.27, 0.19), kind="bark"))
        stems.append((st, 0.15))
    for q, (st, a) in enumerate(stems):
        n = max(2, int(st.length * (1 - a) / every))
        for i in range(n + 1):
            p, T, rr = st.at(st.length * (a + (1 - a) * i / n))
            m = per + (2 if i == n else 0)
            a0 = r.uniform(0, 6.28)
            for j in range(m):
                an = a0 + j * 2 * math.pi / m + r.normal(0, 0.25)
                d = L.unit(np.array([math.cos(an), math.sin(an) * 0.8 + 0.30, 0.10 - hang * 0.25]) + r.normal(0, 0.10, 3))
                R = L.frame_of(d, np.array([0, 0.15, 1.0]) + r.normal(0, 0.22, 3))
                f = scale * r.uniform(0.6, 1.08) * (0.85 if i < n else 1.0)
                out += [x.frame(R, p + np.array([0, 0, 0.004 * j])) for x in L.stalked(ls[int(r.integers(len(ls)))], r, f, pitch=r.uniform(0.0, 0.5))]
    return out


def cher(i):
    ls = mixed("cher", 200 + 10 * i, n=7, good=3, old=3, yellow=i in (1, 3))
    if i == 3:
        return L.twig(ls, length=0.36, spacing=0.036, side=3, side_len=0.6, seed=31, sizes=(0.7, 0.95, 0.9, 0.6), flat=0.85, jitter=0.2, scale=0.82, side_angle=0.7)
    return spurs(ls, 20 + i, (0.30, 0.33, 0.27)[i], (0.060, 0.07, 0.055)[i], (3, 3, 4)[i], side=(3, 4, 2)[i], scale=0.80)


def dog(i):
    """Opposite pairs, crowded at the shoot ends, leaves folded like a boat, brown edges."""
    ls = leaves("dog", 6, 300 + 10 * i) * 2 + leaves("dog", 4, 350 + i, age=0.30, tip_dry=1.6, spots=7, holes=1.0) * 2 + leaves("dog", 1 + (i == 2), 380 + i, top=(0.33, 0.17, 0.09), vein=(0.42, 0.30, 0.15), age=0.4)
    r = L.rng_of("dog", i)
    main = L.stem((0, 0, 0), (0.05, 1, 0), 0.30, 0.0034, 0.0015, wobble=0.5, n=20, seed=(i, "dm"))
    out = [main.tube((0.27, 0.24, 0.20), (0.33, 0.30, 0.18), kind="bark")]
    ends = [(main, 1.0)]
    for k in range(6 + i % 2):
        p, T, _ = main.at(0.30 * (0.12 + 0.66 * (k // 2) / 3))
        s = 1 if k % 2 else -1
        st = L.stem(p, L.unit([s * 0.9, 0.62, r.uniform(-0.2, 0.15)]), r.uniform(0.10, 0.17) * (1.15 - 0.12 * k), 0.0022, 0.0012, wobble=0.4, light=0.5, towards=(0, 1, 0.2), n=12, seed=(i, k))
        out.append(st.tube((0.29, 0.26, 0.20), (0.34, 0.32, 0.18), kind="bark"))
        ends.append((st, 0.9))
    for q, (st, f) in enumerate(ends):
        for t, pr in ((1.0, 2), (0.72, 2), (0.42, 2)) if q else ((1.0, 2), (0.85, 2), (0.6, 2)):
            p, T, _ = st.at(st.length * t)
            a0 = r.uniform(-0.4, 0.4) + (1.2 if t == 0.72 else 0)
            for j in range(pr):
                an = a0 + j * math.pi + math.atan2(T[1], T[0]) + (1.57 if t < 1 else 0.7 * (1 if j else -1) + j * math.pi)
                d = L.unit(np.array([math.cos(an), math.sin(an), -0.25]) * 0.8 + T * 0.55 + r.normal(0, 0.12, 3))
                R = L.frame_of(d, np.array([0, 0.1, 1.0]) + r.normal(0, 0.3, 3))
                out += [x.frame(R, p) for x in L.stalked(ls[int(r.integers(len(ls)))], r, f * r.uniform(0.62, 0.95), pitch=r.uniform(0.1, 0.6), fold=r.uniform(0.25, 0.65))]
        p, T, _ = st.at(st.length)
        out.append(F.ball(p + T * 0.004 + np.array([0, 0, 0.004]), 0.0026, (0.40, 0.42, 0.30), (1, 1, 0.8), n=5))
        if q in (1, 4) and i in (0, 3):
            for j in range(4):
                out.append(F.ball(p + np.array([0.006 * math.cos(j * 1.6), 0.006 * math.sin(j * 1.6), 0.012]), 0.0052, (0.40, 0.38, 0.14) if j % 2 else (0.52, 0.27, 0.08), (0.8, 1.2, 0.8), n=6))
    return out


PINK = [(0.95, 0.36, 0.69), (0.93, 0.28, 0.62), (0.97, 0.50, 0.78)]
G_STALK = (0.45, 0.36, 0.17)


def floret(seed, scale=1.0, lift=0.25, turn=0.0, ppm=2600):
    """One flower facing +z: six crinkled petals on thin claws with air between them, a tuft of yellow stamens in the middle, six long ones that bend out, the star of the calyx behind."""
    r = L.rng_of("floret", seed)
    c = np.array(PINK[seed % 3]) * r.uniform(0.96, 1.03)
    ch = {"stops": ((0, tuple(c * (0.94, 0.66, 0.90))), (0.38, tuple(c * (0.93, 0.70, 0.90))), (0.62, tuple(c)), (0.86, tuple(c * (0.96, 0.84, 0.94))), (1, tuple(np.minimum(c * (1.03, 1.22, 1.12), 1.0)))),
          "ratio": 1.05, "crinkle": 0.0030, "wave": (0.0022, 0.0042), "wave_n": (3.0, 6.0), "curl": (-0.9, 0.9), "vein": 0.22, "notches": 7, "notch": 0.13}
    pt = F.petal_set("crape_myrtle", 6, seed=seed, ppm=ppm, **ch)
    out = F.petals_round(pt, 6, 0.0022, lift, 1.08 * scale, seed=(seed, 1), turn=turn, jitter=0.24)
    out += [m for k in (1, 3, 4) for m in A.moved(F.petals_round(pt[k:k + 1], 1, 0.0050, lift + 0.55, 0.72 * scale, seed=(seed, k), turn=turn + k * 1.05 + 0.5, jitter=0.2), d=(0, 0, 0.0015))]      # crumpled folds that stand up
    for k in range(6):
        a = turn + k * math.pi / 3 + math.pi / 6
        d = np.array([math.cos(a), math.sin(a), 0.0])
        out.append(L.tube([d * 0.001, d * 0.0042 * scale + (0, 0, 0.001), d * 0.0056 * scale + (0, 0, -0.0005)], 0.0012 * scale, 0.0005 * scale, (0.62, 0.50, 0.28), sides=5))
        q = turn + k * math.pi / 3 + r.normal(0, 0.2)
        d = np.array([math.cos(q), math.sin(q), 0.0])
        e = d * 0.0100 * scale + np.array([0, 0, 0.006])
        out.append(L.tube([d * 0.0015, d * 0.006 * scale + (0, 0, 0.006), e], 0.00025, 0.00022, (0.80, 0.34, 0.46), sides=4))
        out.append(F.ball(e, 0.0006, (0.62, 0.46, 0.14), n=4))
    out.append(F.ball((0, 0, 0.0006), 0.0024 * scale, (0.52, 0.46, 0.20), (1, 1, 0.7), n=6))
    for k in range(20):
        a, l_ = r.uniform(0, 6.28), 0.0040 * math.sqrt(r.random()) * scale
        out.append(F.ball((math.cos(a) * l_, math.sin(a) * l_, 0.0045 + r.uniform(0, 0.002)), r.uniform(0.0004, 0.0008), (0.88, 0.66, 0.16), n=4))
    return out


def buds(seed, n=6, spread=0.017, cap=2):
    """Round buds, green with a red cheek, and a few swollen green capsules, each on its stalk; the bunch grows from (0, 0) to +y."""
    r = L.rng_of("buds", seed)
    out = []
    for k in range(n):
        a = -1.0 + 2.0 * k / max(1, n - 1) + r.normal(0, 0.15)
        e = np.array([math.sin(a) * spread * r.uniform(0.6, 1.1), 0.006 + abs(math.cos(a)) * spread * r.uniform(0.8, 1.7), r.uniform(-0.004, 0.006)])
        out.append(L.tube([(0, 0, 0), e * 0.5 + r.normal(0, 0.001, 3), e], 0.0004, 0.0004, G_STALK, sides=4))
        big = k < cap
        c = (0.42, 0.52, 0.20) if big else (0.50, 0.50, 0.22) if r.random() < 0.6 else (0.66, 0.34, 0.32)
        out.append(F.ball(e, (0.0052 if big else 0.0034) * r.uniform(0.85, 1.15), c, (1, 1, 1.1), n=7, axis=e))
    return out


def bloom(i):
    if i == 3:
        return A.moved(buds(5, 8, 0.016, 3), d=(0, 0.002, 0))
    return A.moved(floret(31 + i, (1.0, 0.95, 0.85)[i], (0.22, 0.30, 0.95)[i], turn=0.4 * i), d=(0, 0.023, 0))


def panicle(seed, length=0.20, width=0.15, flowers=18, nb=9):
    """The whole head from the side: a loose cone, flowers with gaps between them, buds at the tip and on the side twigs, capsules at the foot. Foot at 0, 0, grows to +y."""
    r = L.rng_of("panicle", seed)
    st = L.stem((0, 0, 0), (0.04, 1, 0), length * 0.95, 0.0014, 0.0005, wobble=0.35, seed=(seed, "pa"))
    out = [st.tube(G_STALK)]
    for i in range(flowers + nb):
        t = (i + 0.5) / (flowers + nb)
        p, T, _ = st.at((0.10 + 0.88 * t) * st.length)
        a = i * L.GOLDEN
        o = np.array([math.cos(a), 0.30 + 0.6 * t, math.sin(a)])
        ln = width * 0.5 * (1.05 - 0.75 * t) * r.uniform(0.65, 1.1)
        e = p + L.unit(o) * ln
        out.append(L.tube([p, (p + e) / 2 + (0, 0.004, 0), e], 0.0005, 0.0004, G_STALK, sides=4))
        bud = i % 3 == 2 if nb >= flowers / 2 else i % 4 == 3
        if bud or t > 0.88 or t < 0.06:
            out += [m.frame(L.frame_of(L.unit(o), (0, 0.2, 1.0)), e) for m in buds((seed, i), 5, 0.013, 2 if t < 0.35 else 0)]
        else:
            n = L.unit(o * (1, 0.6, 1) + np.array([0, 0.1, 0.55]) + r.normal(0, 0.25, 3))
            R = L.frame_of(np.cross(n, L.unit(r.normal(0, 1, 3))), n)
            out += [m.frame(R, e) for m in floret(int(r.integers(1, 60)), r.uniform(0.85, 1.05), r.uniform(0.15, 0.6))]
    return out


def crape(i):
    """Straight shoots of the year with leaves in close pairs; a, b, c end in a panicle with buds, open flowers and green capsules; d, e only leaves."""
    ls = leaves("crape", 9, 400 + 10 * i, ppm=1500) * 6 + leaves("crape", 3, 440 + i, age=0.3, spots=4, holes=1) + (leaves("crape", 1, 460 + i, top=(0.40, 0.22, 0.10)) if i in (1, 4) else [])
    arg = dict(spacing=0.027, flat=0.86, jitter=0.13, sizes=(0.8, 1.0, 1.0, 0.8), bark=(0.36, 0.25, 0.17), tip=(0.38, 0.27, 0.16))
    if i >= 3:
        return L.twig(ls, length=0.36, side=(4, 3)[i - 3], side_len=0.62, seed=50 + i, side_angle=0.62, depth=0.2, scale=1.05, **arg)
    out = L.twig(ls, length=0.25, side=(3, 4, 3)[i], side_len=0.62, seed=50 + i, side_angle=0.6, depth=0.2, scale=1.0, start=0.10, **arg)
    out += A.moved(panicle(3 + i, (0.16, 0.15, 0.13)[i], (0.125, 0.12, 0.11)[i], (30, 24, 18)[i], (6, 8, 9)[i]), d=(0.0, 0.235, 0.012))
    if i == 1:
        out += A.moved(A.moved(panicle(9, 0.09, 0.09, 12, 5), axis=(0, 0, 1), angle=0.7), d=(-0.075, 0.185, 0.02))
    return out


def cam(i):
    ls = leaves("cam", 9, 500 + 10 * i) * 3 + leaves("cam", 2, 540 + i, top=(0.30, 0.38, 0.13)) + leaves("cam", 1, 560 + i, age=0.5, spots=5, holes=2)
    if i % 2 == 0:
        ls += leaves("cam", 1, 580 + i, top=(0.42, 0.19, 0.08), vein=(0.5, 0.36, 0.16))
    return L.twig(ls, length=(0.33, 0.30, 0.35, 0.31)[i], seed=5 + i, side=(11, 9, 12, 8)[i], side_len=(0.45, 0.55, 0.42, 0.6)[i], side_angle=(0.8, 0.95, 0.75, 0.85)[i], spacing=0.0135, flat=0.66, scale=0.84, jitter=0.2)


def shii(i):
    ls = mixed("shii", 600 + 10 * i, good=4, old=2)
    return L.twig(ls, length=(0.36, 0.34, 0.37)[i], seed=61 + i, side=(8, 10, 7)[i], side_len=(0.55, 0.5, 0.62)[i], side_angle=0.8, spacing=0.020, flat=0.86, scale=0.86, jitter=0.14, depth=0.2)


def oak(i):
    ls = leaves("oak", 8, 700 + 10 * i) * 3 + leaves("oak", 2, 740 + i, top=(0.32, 0.38, 0.15)) + leaves("oak", 1, 760 + i, age=0.5, holes=2, spots=4)
    r = L.rng_of("oak", i)
    main = L.stem((0, 0, 0), (0.05, 1, 0), 0.28, 0.0032, 0.0014, wobble=0.5, n=20, seed=(i, "om"))
    out, ends = [main.tube((0.25, 0.23, 0.20), (0.30, 0.30, 0.18), kind="bark")], [main]
    for k in range(7):
        p, T, _ = main.at(0.28 * (0.12 + 0.72 * k / 7))
        s = 1 if k % 2 else -1
        st = L.stem(p, L.unit([s * 0.85, 0.75, r.uniform(-0.3, 0.3)]), r.uniform(0.07, 0.15), 0.002, 0.0011, wobble=0.4, n=12, seed=(i, k, "o"))
        out.append(st.tube((0.26, 0.24, 0.20), (0.30, 0.30, 0.18), kind="bark"))
        ends.append(st)
    for q, st in enumerate(ends):                                                 # tufts of 6 to 9 at the shoot ends
        for j in range(9):
            p, T, _ = st.at(st.length * (1 - 0.045 * j * (0.28 / st.length) ** 0.3))
            an = j * L.GOLDEN + q
            S = L.unit(np.cross(T, (0, 0, 1)))
            d = L.unit(T * (0.95 - 0.05 * j) + S * math.cos(an) * 0.85 + np.array([0, 0, 1.0]) * math.sin(an) * 0.45)
            R = L.frame_of(d, np.array([0, 0.1, 1.0]) + T * 0.2 + r.normal(0, 0.25, 3))
            out += [x.frame(R, p) for x in L.stalked(ls[int(r.integers(len(ls)))], r, r.uniform(0.65, 0.95))]
    return out


def osm(i):
    ls = leaves("osm", 9, 800 + 10 * i) * 4 + leaves("osm", 4, 840 + i, age=0.30, tip_dry=1.2, spots=6, holes=1.5) + (leaves("osm", 1, 860 + i, top=(0.34, 0.30, 0.12)) if i == 1 else [])
    return L.twig(ls, length=(0.32, 0.30, 0.33)[i], seed=81 + i, side=(8, 7, 9)[i], side_len=(0.5, 0.55, 0.45)[i], side_angle=0.70, spacing=0.026, flat=0.62, scale=0.80, jitter=0.2, lay="opposite", depth=0.3)


def gink(i):
    """A piece of a limb clothed with short shoots, 4 to 7 fans on long stalks on each: the green rope. d = long shoot of a sucker."""
    ls = leaves("gink", 9, 900 + 10 * i, ppm=1500) * 3 + leaves("gink", 3, 950 + i, tip_dry=1.0, age=0.4, spots=3)
    r = L.rng_of("gink", i)
    n = (0.34, 0.36, 0.32, 0.36)[i]
    main = L.stem((0, 0, 0), (r.normal(0, 0.06), 1, 0), n, 0.0040, 0.0018, wobble=0.4, n=24, seed=(i, "gm"))
    out = [main.tube((0.33, 0.29, 0.24), (0.36, 0.33, 0.24), kind="bark")]
    k = int(n / 0.026) if i < 3 else 14
    for j in range(k + 1):
        t = 0.06 + 0.94 * j / k
        p, T, rr = main.at(n * t)
        an = j * L.GOLDEN
        o = L.unit(np.array([math.cos(an), 0.25, math.sin(an) * 0.7 + 0.1]))
        e = p + o * r.uniform(0.006, 0.016) if i < 3 else p
        if i < 3:
            out.append(L.tube([p, (p + e) / 2, e], 0.0026, 0.0024, (0.34, 0.30, 0.24), sides=5, kind="bark"))
        m = int(r.integers(4, 7)) if i < 3 else 1 + (j == k) * 2
        for q in range(m):
            b = r.uniform(0, 6.28)
            d = L.unit(o * 0.9 + np.array([math.cos(b), math.sin(b) - 0.10, r.uniform(-0.4, 0.5)]) * 0.75)
            R = L.frame_of(d, np.array([0, 0.25, 1.0]) + r.normal(0, 0.35, 3))
            out += [x.frame(R, e) for x in L.stalked(ls[int(r.integers(len(ls)))], r, r.uniform(0.72, 1.1) * (0.92 if i < 3 else 1.1), petiole=r.uniform(0.028, 0.055), pitch=r.uniform(0, 0.7))]
        if i == 1 and j % 5 == 2:
            out.append(F.ball(e + o * 0.03 + np.array([0, -0.02, 0.02]), 0.0105, (0.42, 0.44, 0.20), n=8))
    return out


def kaki(i):
    ls = leaves("kaki", 8, 1000 + 10 * i) * 4 + leaves("kaki", 3, 1040 + i, age=0.25, spots=6, holes=1)
    out = L.twig(ls, length=0.30, seed=91 + i, side=(5, 6)[i], side_len=0.6, side_angle=0.8, spacing=0.030, flat=0.72, scale=0.82, jitter=0.2, depth=0.3)
    c = (0.36, 0.42, 0.17)
    for q, (x, y) in enumerate(((0.05, 0.13), (-0.07, 0.17))[:2 - i]):             # green fruit with its four-lobed collar
        out.append(F.ball((x, y, 0.045), 0.024, c, (1, 0.8, 1), n=12))
        for j in range(4):
            a = j * 1.57 + 0.5
            out.append(F.ball((x + 0.012 * math.cos(a), y + 0.017, 0.045 + 0.012 * math.sin(a)), 0.010, (0.33, 0.38, 0.17), (1, 0.25, 1), n=6))
    return out


def maple(i):
    """Twin forks, all blades nearly level: stars in one plane."""
    ls = leaves("maple", 9, 1100 + 10 * i, ppm=1600) * 3 + leaves("maple", 3, 1140 + i, age=0.4, tip_dry=1.0)
    r = L.rng_of("maple", i)
    out, tips = [], []

    def go(p, d, ln, lvl, s):
        st = L.stem(p, d, ln, 0.0010 + 0.0005 * lvl, 0.0008 + 0.0004 * lvl, wobble=0.35, n=10, seed=(i, s))
        out.append(st.tube((0.36, 0.24, 0.16), (0.40, 0.30, 0.17), kind="bark"))
        e, T, _ = st.at(ln)
        tips.append((e, T, lvl))
        if lvl:
            for q in (-1, 1):
                a = q * r.uniform(0.35, 0.62)
                go(e, L.unit([T[0] * math.cos(a) - T[1] * math.sin(a), T[0] * math.sin(a) + T[1] * math.cos(a), r.uniform(-0.12, 0.12)]), ln * r.uniform(0.72, 0.95), lvl - 1, s * 2 + (q > 0))
    go((0, 0, 0), (0, 1, 0), 0.115, 3, 1)
    for k, (e, T, lvl) in enumerate(tips):
        for q in (-1, 1) if lvl else (-1, 0, 1):
            a = q * r.uniform(0.6, 1.1)
            d = L.unit([T[0] * math.cos(a) - T[1] * math.sin(a), T[0] * math.sin(a) + T[1] * math.cos(a), r.uniform(-0.15, 0.1)])
            R = L.frame_of(d, np.array([0, 0, 1.0]) + r.normal(0, 0.16, 3))
            out.extend(x.frame(R, e + np.array([0, 0, 0.002 * k])) for x in L.stalked(ls[int(r.integers(len(ls)))], r, r.uniform(0.7, 1.05), pitch=r.uniform(0, 0.3)))
    return out


W_LEN = 1.17                                                                       # metres of a willow strand cell


def willow(i):
    """Hanging shoots seen from the side: the foot (0, 0) above, they hang to -y; three to five in a strand with air between them, leaves tip down, a third shows the pale underside.
    a, b full strands; c, d thin ones; e = the arch at the bough: bare brown twig first, leaves further on; f = short end."""
    ls = leaves("willow", 10, 1200 + 10 * i, ppm=1300) * 3 + leaves("willow", 2, 1240 + i, top=(0.50, 0.46, 0.14), age=0.3)
    r = L.rng_of("willow", i)
    out = []
    n, ln = ((5, 1.15), (4, 1.15), (4, 1.15), (3, 1.13), (4, 1.15), (3, 0.66))[i]
    short = (0.80, 0.62, 0.70, 0.45, 0.72, 0.60)[i]
    gap = (0.024, 0.025, 0.026, 0.027, 0.027, 0.025)[i]
    for k in range(n):
        x = (k - (n - 1) / 2) * (0.024, 0.030, 0.029, 0.040, 0.024, 0.026)[i] + r.normal(0, 0.005)
        l_ = ln * (1 if k == n // 2 else r.uniform(short, 0.98))
        st = L.stem((x * (0.15 if i == 4 else 0.75), 0, r.normal(0, 0.01)), (x * 0.6, -1, r.normal(0, 0.04)), l_, 0.0022 if i == 4 else 0.0017, 0.0008, sag=2.0, wobble=0.9, zigzag=0.08, n=60, seed=(i, k, "w2"))
        out.append(st.tube((0.40, 0.33, 0.17), (0.44, 0.42, 0.20)))
        a0 = 0.17 if i == 4 else 0.012
        m = int(l_ * (1 - a0) / gap)
        for j in range(m + 1):
            t = a0 + (1 - a0) * j / m
            p, T, _ = st.at(l_ * t)
            if r.random() < 0.08:                                                  # leaves that fell in the dry weeks
                continue
            an = j * L.GOLDEN + k
            o = np.array([math.cos(an), 0, math.sin(an)])
            a = r.uniform(0.15, 0.80)
            d = L.unit(np.array([0, -1.0, 0]) * math.cos(a) + o * math.sin(a))
            up = L.unit(o + np.array([0, 0.5, 0.35]) + r.normal(0, 0.5, 3)) * (-1 if r.random() < 0.30 else 1)
            f = (0.75 + 0.35 * math.sin(math.pi * min(1, t * 1.2 + 0.1))) * r.uniform(0.70, 1.1)
            out += [x_.frame(L.frame_of(d, up), p) for x_ in L.stalked(ls[int(r.integers(len(ls)))], r, f * 0.90, nu=2, nv=8, twist=r.uniform(-1.2, 1.2), pitch=0.1)]
    return out


def bare(i):
    """Dead twigs: grey, forked, broken ends, two dry leaves."""
    r = L.rng_of("bare", i)
    out = []

    def go(p, d, ln, rr, lvl, s):
        st = L.stem(p, d, ln, rr, rr * 0.55, wobble=0.7, zigzag=0.22, n=12, seed=(i, s, "b"), towards=(0, 0, 1))
        out.append(st.tube((0.33, 0.29, 0.25), (0.36, 0.32, 0.27), kind="bark"))
        if lvl:
            for q in range(4 if lvl == 2 else 3):
                e, T, _ = st.at(ln * r.uniform(0.25, 1.0))
                a = (1 if q % 2 else -1) * r.uniform(0.5, 1.0)
                go(e, [T[0] * math.cos(a) - T[1] * math.sin(a), T[0] * math.sin(a) + T[1] * math.cos(a), r.uniform(-0.3, 0.3)], ln * r.uniform(0.35, 0.6), rr * 0.55, lvl - 1, s * 5 + q)
    go((0, 0, 0), (0, 1, 0), 0.36, 0.0042, 2, 1)
    if i == 0:
        ls = leaves("zel", 4, 1301, top=(0.30, 0.21, 0.12), age=0.9)
        for k in range(5):
            m = out[int(r.integers(2, len(out)))]
            out += [x.frame(L.frame_of([r.normal(0, .6), -1, 0.2], [r.normal(0, .5), 0.4, 1]), m.v[-1]) for x in L.stalked(ls[k % 4], r, 0.8, fold=0.8, droop=0.8)]
    return out


def flower(i):
    return panicle(21, 0.185, 0.15, 54, 9)


def web():
    """Nest of the fall webworm at a branch end: brown lace leaves and silk."""
    ls = leaves("cher", 7, 1400, top=(0.34, 0.25, 0.14), age=0.95, holes=9, chew=4, spots=10) * 2
    out = spurs(ls, 141, 0.30, 0.055, 3, side=4, scale=0.75)
    r = L.rng_of("web", 0)
    ends = np.stack([r.uniform(-0.12, 0.12, 40), r.uniform(0.03, 0.33, 40), r.normal(0.015, 0.02, 40)], 1)   # silk from twig to twig: sheets of nearly parallel threads
    P, Qq = [], []
    for k in range(60):
        a, b, c, d = ends[r.integers(0, 40, 4)]
        for t in np.linspace(0, 1, 26):
            u = t + r.normal(0, 0.02)
            P.append(a + (b - a) * u + r.normal(0, 0.002, 3)); Qq.append(c + (d - c) * u + r.normal(0, 0.002, 3))
    P, Qq = np.array(P), np.array(Qq)
    m = np.linalg.norm(P - Qq, axis=1) < 0.16
    out.append(F.hairs(P[m], Qq[m], 0.0007, (0.60, 0.59, 0.55), through=0.9, gloss=0.3, tip=0.9))
    return out


def litter():
    """Fallen leaves of August, seen from above: zelkova and cherry brown, few yellow, some green."""
    ls = leaves("zel", 4, 1500, top=(0.30, 0.215, 0.125), age=0.8) + leaves("cher", 4, 1510, top=(0.33, 0.24, 0.12), age=0.7) + leaves("zel", 2, 1520) + leaves("cher", 2, 1530, top=(0.34, 0.20, 0.11), age=0.9)
    out = []
    for k, (n, w) in enumerate(((20, 0.16), (12, 0.25))):                          # thinning out to the rim, no leaf cut by the edge of the cell
        out += A.moved(F.scattered(ls, n, w, w, seed=5 + k, scale=(0.65, 0.95)), d=(0.20 - w / 2, 0.20 - w / 2, 0.004 * k))
    return out


def moss_post(lich):
    def f(rgb, s, a):
        h, w = a.shape
        import tex_trees as T
        r = np.random.default_rng(77 + lich)
        y, x = np.mgrid[0:h, 0:w]
        d = np.hypot(x / w - 0.5, y / h - 0.5) * 2 * (1 + 0.14 * np.sin(3 * np.arctan2(y / h - 0.5, x / w - 0.5) + lich) + 0.08 * np.sin(7 * np.arctan2(y / h - 0.5, x / w - 0.5)))
        if lich:
            c, z = T.rosettes(r, h, w, 58, (4, 24))
            c *= 1 - T.sm(0.62, 0.86, d)
            c *= np.clip(0.75 + 0.9 * T.tfbm(r, h, w, 34, 34, 3), 0, 1)                         # crumbs, old middles that fell out
            col = np.array((0.415, 0.455, 0.375)) * (0.86 + 0.30 * T.tfbm(r, h, w, 9, 9, 4) - 0.10 * (c < 0.45))[..., None]
            hh = T.tfbm(r, h, w, 6, 6, 3) * 1.2 + c * 3
            al = np.clip(c * 1.5 - 0.1, 0, 1)
        else:
            f1, f2 = T.tfbm(r, h, w, 60, 60, 5, 0.62), T.tfbm(r, h, w, 5, 5, 3)
            v = f1 + 0.25 * f2 + 0.55 * (1 - d) - 0.12
            al = np.clip(v * 9 + 0.5, 0, 1) * (1 - T.sm(0.80, 0.94, d))
            t = 0.5 + 0.5 * f2
            col = np.array((0.125, 0.145, 0.060)) * (1 - t[..., None]) + np.array((0.285, 0.315, 0.125)) * t[..., None]
            col = col * (1 + 0.35 * T.tfbm(r, h, w, 40, 40, 2))[..., None]
            hh = f2 * 2.5 + np.clip(v, 0, 0.5) * 6
        n = T.normal_of(hh, 0.8)
        s = np.dstack([n[..., 0] * 0.498 + 0.502, n[..., 1] * 0.498 + 0.502, np.full((h, w), 0.05), np.full((h, w), 0.12)])
        return np.clip(col, 0, 1), s, al
    return f


# ---------------------------------------------------------------- single leaves

def leaf_layout(sp):
    """[(foot x, foot y, length of stalk + blade, half width)] in metres and pixels per metre of the leaf cell; slots left to right, upper row first. Columns 0-4: healthy, the last ones damaged."""
    nx, ny = SLOTS.get(sp, (4, 2))
    x, y, w, h = CELLS[sp + "_leaf"]
    base, d = SP[sp]
    S = {**L.SPECIES[base], **d}
    Lb, W, st = S["length"], S["length"] * S["ratio"], min(S["petiole"], 0.012 if sp != "gink" else 0.022)
    sw, sh = w / nx, h / ny
    ppm = min((sh - 7) / ((Lb * 1.12) + st), (sw - 6) / (W * 1.16))
    return [((i % nx + 0.5) * sw / ppm, (h - (i // nx + 1) * sh + 3.5) / ppm, Lb + st, W / 2, st) for i in range(nx * ny)], ppm


def leaf_cell(sp, seed):
    slots, ppm = leaf_layout(sp)
    base, d = SP[sp]
    n = len(slots)
    bad = max(2, n // 4)
    ls = leaves(sp, n - bad, seed, ppm=ppm * 1.6, ratio_sd=0.03, length_sd=0.02) if False else leaves(sp, n - bad, seed, ppm=ppm * 1.6)
    ls += leaves(sp, bad, seed + 9, ppm=ppm * 1.6, age=0.55, tip_dry=1.0, spots=7, holes=2.5, chew=1.5)
    out = []
    r = L.rng_of("single", sp)
    for lf, (x, y, tot, hw, st) in zip(ls, slots):
        S = lf.sp
        k = min(1.0, (tot - st) * 1.10 / max(lf.length, 1e-6), hw * 2.25 / max(lf.width, 1e-6))
        ms = L.stalked(lf, r, k, petiole=st, pitch=0.0, tint=0.05, fold=0.12, droop=0.0, twist=0.0, sabre=0.10 if sp == "willow" else 0.0, wave=0.0005)
        t = (st + lf.length * k * 0.0)
        out += A.moved(ms, d=(x, y, 0))
    return out, ppm


def leaf_boxes(sp, cells):
    """For tree_grow.leaf_quad: [(foot, left, middle, right, tip, half width, place of the middle)] with UVs; widths as shares of the whole length."""
    c = cells[sp + "_leaf"]
    slots, ppm = leaf_layout(sp)
    out = []
    my, wide = {"willow": (0.45, 1.5), "gink": (0.72, 1.0), "maple": (0.55, 1.0)}.get(sp, (0.44, 1.42))
    nx, ny = SLOTS.get(sp, (4, 2))
    lim = (c.d["px"][2] / nx / 2 - 1.0) / ppm
    for (x, y, tot, hw, st) in slots:
        L_ = tot * 1.06
        h = min(hw * wide, lim)
        ym = y + L_ * my + st * 0.3
        out.append((c.uv(x, y), c.uv(x - h, ym), c.uv(x, ym), c.uv(x + h, ym), c.uv(x, y + L_), h / L_, (ym - y) / L_, L_, c.uv(x - h, y), c.uv(x + h, y), c.uv(x + h, y + L_), c.uv(x - h, y + L_)))
    return out


def surf_size(n):
    """The relief picture is kept at half the size of the colours (1.3 MB instead of 5.3): under the smear of the filter nobody sees its last octave, the form is in the colour."""
    p = os.path.join(A.TEX, "Plant_TreeLeaf", "Plant_TreeLeaf_Surf.png")
    im = A.Image.open(p).convert("RGBA")
    if im.size[0] != n:
        bands = [b.resize((n, n), A.Image.NEAREST if n > im.size[0] else A.Image.BOX) for b in im.split()]
        A.Image.merge("RGBA", bands).save(p, compress_level=6)


def main(only=()):
    if only:
        surf_size(2048)
    at = A.Atlas("TreeLeaf", (2048, 2048), CELLS, update=bool(only))
    for n in [n for n in at.cells if n not in CELLS]:                              # cells of an older layout
        del at.cells[n]
    fam = {"zel": zel, "cher": cher, "dog": dog, "crape": crape, "cam": cam, "shii": shii, "oak": oak, "osm": osm, "gink": gink, "kaki": kaki, "maple": maple, "willow": willow, "twig": bare, "flower": flower, "bloom": bloom}
    for n in CELLS:
        sp, _, i = n.partition("_")
        if only and n not in only and sp not in only:
            continue
        if i == "leaf":
            sc, ppm = leaf_cell(sp, 2000 + 10 * list(SP).index(sp))
            w, h = CELLS[n][2:]
            at.cell(n, sc, window=(0, 0, w / ppm, h / ppm), mean=MEAN[sp], depth=0.0)
        elif n in ("moss", "lichen"):
            at.cell(n, F.scattered(leaves("zel", 1, 1), 2, 0.4, 0.4, seed=1), window=(0, 0, 0.40, 0.40), post=moss_post(n == "lichen"))
        elif n == "web":
            at.cell(n, web(), thin=0.6)
        elif n == "litter":
            at.cell(n, litter(), window=(0, 0, 0.40, 0.40))
        else:
            k = "abcdef".index(i)
            m = MEAN.get(sp)
            if sp == "crape" and k < 3:                                            # blossom is not leaf: measured on the leaf cells
                at.cell(n, crape(k), gain=(0.95, 0.95, 0.95))
            elif sp == "flower":
                at.cell(n, flower(k), gain=(1.10, 1.06, 1.16))
            elif sp == "bloom":
                at.cell(n, bloom(k), window=(-0.023, 0.0, 0.023, 0.046), gain=(1.08, 1.05, 1.12) if k < 3 else (1, 1, 1))
            elif sp == "willow":
                at.cell(n, willow(k), window=(-0.0975, -W_LEN, 0.0975, 0.0), mean=m, thin=0.3)
            else:
                at.cell(n, fam[sp](k), mean=m, thin=0.3 if sp == "twig" else 0.0)
    at.save()
    surf_size(1024)


if __name__ == "__main__":
    main(sys.argv[1:])
