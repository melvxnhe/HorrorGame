#!/usr/bin/env python3
"""tex_mound.py - pictures of the wood on the shrine mound (family M): Plant_Mound, 1024 x 1024 (2.7 MB with both files).

  /home/user/bpyvenv/bin/python Tools/world/plants/tex_mound.py [cell ...]        all cells, or only the named ones over the pictures that are there

  culm        strip over the whole height (v repeats): five ages of bamboo side by side, u of a column = half way round the culm (the mesh runs there and back), 4 internodes in v 0..1,
              a node on every quarter. Ages: 0 = first year, waxy green; 1 = second to third, deep green; 2 = grey crust; 3 = old, yellow-green with lichen; 4 = dead, straw to grey.
  bamboo_a/b  a branch from its node (0, 0) outwards to +x, leaves in fans of two to four that hang; palm_old a dead fan of shuro, folded, hanging from (0, 0); bare a dead branch with a few straw leaves
  fern_a/b    fronds of benishida and inode, foot at the lower edge; sasa a leafy shoot of azumanezasa; blades solid strips: leaves of bamboo and dwarf bamboo, green and straw
  aoki_a/b    single leaves for real geometry; yatsude one leaf; palm one fan of shuro; sheath the culm sheath; litter_* patches of the floor; sticks dead twigs; ryu a tuft of jano-hige
  bough_a..d  whole boughs of 1.3 m (shii, shii, camphor, zelkova) with some 1,500 leaves of true size, in rounded heads; plume the same for bamboo: what one card stands for when the wood is seen from
              more than about 8 m (one spray blown up to a bough read as one giant leaf). Their sprays are those of the trees builder (tex_trees_leaf.py), whose pictures do the near leaves.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import atlas as A  # noqa: E402
import flowers as F  # noqa: E402
import leaves as L  # noqa: E402
import tex_trees_leaf as TL  # noqa: E402
from leaves import fbm, frame_of, noise, rng_of, smooth, unit  # noqa: E402

SET, SIZE = "Mound", (1024, 1024)
CULM_W, AGES, NODES = 48, 5, 4
CELLS = {                                                              # x, y from the top left, w, h
    "culm": (0, 0, CULM_W * AGES, 1024),
    "bamboo_a": (240, 0, 280, 236), "bamboo_b": (240, 236, 280, 236), "palm_old": (520, 0, 112, 236), "bare": (520, 236, 112, 236),
    "bough_a": (240, 472, 196, 188), "bough_b": (436, 472, 196, 188), "fern_a": (240, 660, 392, 176), "fern_b": (240, 836, 392, 188),
    "sasa": (632, 0, 264, 264), "aoki_a": (896, 0, 64, 180), "aoki_b": (960, 0, 64, 180), "blades": (896, 180, 128, 84),
    "litter_bamboo": (632, 264, 196, 196), "litter_broad": (828, 264, 196, 196),
    "palm": (632, 460, 168, 168), "plume": (800, 460, 224, 168),
    "yatsude": (632, 628, 200, 200), "sheath": (832, 628, 64, 200), "sticks": (896, 628, 128, 84), "ryu": (896, 712, 128, 116),
    "bough_c": (632, 828, 196, 196), "bough_d": (828, 828, 196, 196),
}
BOUGH = {k: tuple(1.26 * c for c in TL.MEAN[k]) for k in ("shii", "cam", "zel")}
GREEN = (0.282, 0.376, 0.142)                                          # main 0.268, 0.354, 0.132; bamboo is the lightest and yellowest green of the wood


def mix(a, b, t):
    """a to b by the picture t (h, w, 1)."""
    return a * (1 - t) + np.asarray(b, np.float32) * t


# ---------------------------------------------------------------- culms

def culm_picture():
    """albedo, normal, gloss of the five ages. One internode is 256 rows; v = 0 is the ridge of a node; under it (at the top of the internode) the white band of wax."""
    H, W = 1024, CULM_W * 4                                            # painted four times as wide, then scaled down
    n = H // NODES
    al, no, gl = [], [], []
    for age in range(AGES):
        rng = rng_of("culm", age)
        y = np.arange(H)[:, None].repeat(W, 1)
        v = 1 - (y + 0.5) / H                                          # 0 at the lower edge
        t = (v * NODES) % 1.0                                          # in the internode: 0 = just over the node, 1 = just under the next one
        k = np.floor(v * NODES).astype(int) % NODES

        def tiled(cell, cx, oc=4):                                     # noise that closes over the height
            a = fbm(rng, H + 256, W, cell, oc, cell_x=cx)
            f = np.clip(np.arange(256) / 255.0, 0, 1)[:, None]
            b = a[:H].copy()
            b[:256] = a[:256] * f + a[H:H + 256] * (1 - f)
            return b
        fibre, fine, patch, cloud = tiled(420, 5), tiled(60, 3, 3), tiled(70, 40), tiled(210, 90)
        spots, dots = tiled(20, 40, 2), tiled(34, 13, 2)                     # the columns are painted four times as wide: 10 rows and 13 columns are a centimetre; mould grows along the fibre
        base = ((0.335, 0.450, 0.245), (0.215, 0.315, 0.150), (0.440, 0.440, 0.270), (0.420, 0.445, 0.230), (0.525, 0.480, 0.370))[age]
        tint = np.array([[0.02, 0.015, 0.0], [-0.02, -0.01, 0.0], [0.0, 0.01, -0.01], [0.005, -0.01, 0.0]])[k] * (1.0 if age < 4 else 1.6)      # each internode a little different
        c = np.array(base, np.float32) + tint
        c = c * (1 + 0.10 * fibre + 0.05 * fine + 0.08 * cloud)[..., None]
        warp = np.interp(np.arange(W), np.linspace(0, W, 5), rng.uniform(-1.6, 1.6, 5))[None]                                                      # no node is a line drawn with a ruler
        wax = smooth(1 - (0.135, 0.110, 0.085, 0.05, 0.03)[age] * (1.0 + 0.45 * fibre + 0.25 * cloud), 0.955, t)                                    # the white band under the node, 2 to 3 cm, soft below
        if age == 0:
            c = mix(c, np.array([0.44, 0.52, 0.42]), 0.30 + 0.25 * cloud[..., None].clip(-1, 1) * 0.5)                                             # bloom of the first year
        if age == 1:
            c = mix(c, np.array([0.40, 0.46, 0.36]), (0.22 * smooth(0.15, 0.8, cloud + 0.5 * patch))[..., None])
        if age == 2:                                                                                                                              # grey crust in clouds, green left between
            m = smooth(-0.25, 0.45, cloud + 0.7 * patch + 0.35 * fibre)
            c = mix(np.array([0.255, 0.330, 0.205]) * (1 + 0.08 * fibre[..., None]), c, m[..., None])
        if age == 3:
            c = mix(c, np.array([0.50, 0.44, 0.17]), (0.55 * smooth(0.05, 0.6, fibre + 0.5 * cloud))[..., None])                                 # mustard in streaks
            c = mix(c, np.array([0.17, 0.24, 0.10]), (0.6 * smooth(0.15, 0.7, patch - 0.6 * cloud))[..., None])                                   # algae
            c = mix(c, np.array([0.60, 0.63, 0.54]), (0.7 * smooth(0.50, 0.62, spots + 0.55 * patch))[..., None])                                # lichen
        if age == 4:
            c = mix(c, np.array([0.60, 0.575, 0.49]), (0.75 * smooth(-0.1, 0.5, cloud + 0.4 * fibre))[..., None])                                 # bleached
            c = mix(c, np.array([0.33, 0.32, 0.29]), (0.62 * smooth(0.42, 0.85, dots + 0.75 * patch))[..., None])                                                              # black mould
            c = mix(c, np.array([0.30, 0.22, 0.14]), (0.55 * smooth(0.45, 0.95, fibre - 0.4 * cloud))[..., None])
        white = np.array([0.69, 0.71, 0.63]) if age < 4 else np.array([0.60, 0.56, 0.47])
        c = mix(c, white, (wax * (0.86, 0.74, 0.55, 0.36, 0.20)[age] * np.clip(0.85 + 0.35 * patch, 0.4, 1))[..., None])
        # the node: two rings a finger's breadth apart (the ring of the sheath below, the ring of the culm above), between them a groove; the brown scar of the sheath under the lower one; soot of mould on old ones
        q = np.where(t > 0.5, t - 1, t) * n + warp                                                                                                 # pixels (about 1.2 mm) over the node
        upper, lower = np.exp(-(((q - 4.5) / 2.6) ** 2)), np.exp(-(((q + 4.0) / 2.0) ** 2))
        scar = np.exp(-(((q + 7.0) / 1.5) ** 2)) * np.clip(0.75 + 0.6 * fine + 0.4 * patch, 0.1, 1)
        groove = np.exp(-(((q - 0.2) / 1.7) ** 2))
        c = c * (1 - 0.16 * np.exp(-(((q - 13.0) / 7.0) ** 2)) - 0.22 * groove)[..., None]
        c = c * (1 + 0.16 * upper + 0.10 * lower)[..., None]
        c = mix(c, np.array(((0.33, 0.27, 0.17), (0.28, 0.23, 0.13), (0.25, 0.20, 0.13), (0.22, 0.17, 0.10), (0.20, 0.16, 0.11))[age]), (0.62 * scar)[..., None])
        if age >= 2:
            c = mix(c, np.array([0.17, 0.155, 0.115]), (0.45 * np.exp(-((q / 9.0) ** 2)) * smooth(-0.2, 0.5, patch + 0.5 * fibre))[..., None])
        h = 1.9 * upper + 1.4 * lower - 0.7 * scar + 0.05 * fibre + (0.10 * spots if age >= 3 else 0)
        ny = -(np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5
        nx = -np.gradient(h, axis=1) * 0.6
        nor = np.dstack([nx, -ny])
        g = np.clip((0.62, 0.55, 0.28, 0.30, 0.14)[age] * (1 + 0.15 * cloud) * (1 - 0.6 * wax) * (1 - 0.6 * scar), 0, 1)

        def down(a):
            return a.reshape(H, CULM_W, 4, -1).mean(2)
        al.append(np.clip(down(c), 0.01, 1))
        no.append(np.clip(down(nor), -0.9, 0.9))
        gl.append(down(g)[..., 0])
    return {"albedo": np.concatenate(al, 1), "normal": np.concatenate(no, 1), "through": 0.0, "gloss": np.concatenate(gl, 1), "size_m": (0.08 * AGES, 0.25 * NODES)}


# ---------------------------------------------------------------- bamboo

def fan(leaves, rng, p, d, n, sc=1.0, hang=0.55, open_=0.62):
    """The end of a twig: two to four leaves from one point, spread like fingers, hanging."""
    out = []
    side = unit(np.cross(d, (0, 0, 1)) + 1e-6)
    for i in range(n):
        u = (i / (n - 1) * 2 - 1) if n > 1 else 0.0
        q = unit(d + side * u * open_ * rng.uniform(0.7, 1.3) + np.array([0, -hang * rng.uniform(0.5, 1.3), rng.normal(0, 0.30)]))
        lf = leaves[int(rng.integers(len(leaves)))]
        R = frame_of(q, (rng.normal(0, 0.45), 0.35, 1.0))
        out += [m.frame(R, p + d * 0.004 * i) for m in L.stalked(lf, rng, sc * rng.uniform(0.80, 1.15), droop=rng.uniform(0.2, 1.0))]
    return out


def bamboo_branch(seed, length=0.60, leaves=None, sag=0.55, twigs=11, rise=0.42, bark=(0.36, 0.40, 0.18), few=1.0, sc=1.0, r=0.0026, sides=3, deep=0.45):
    """Branch of a culm from its node: nodes every few centimetres, at each a twig that ends in one to three fans of leaves; `sides` side branches make it a plume."""
    rng = rng_of("bamboo branch", seed)
    out = []

    def branch(st, twigs, start, k0):
        out.append(st.tube(bark, tuple(np.array(bark) * 1.05), sides=6))
        for i in range(twigs + 1):
            u = min(max(start + (1 - start) * (i + rng.uniform(-0.2, 0.2)) / twigs, 0.08), 1.0)
            p, T, _ = st.at(u * st.length)
            s = 1 if i % 2 else -1
            a = s * rng.uniform(0.40, 0.95) if i < twigs else 0.0
            side = np.array([-T[1], T[0], 0.0])
            d = unit(T * math.cos(a) + side * math.sin(a) + np.array([0, -0.12, rng.uniform(-deep, deep)]))
            ln = length * rng.uniform(0.15, 0.32) * (1.15 - 0.55 * u) if i < twigs else 0.03
            tw = L.stem(p, d, ln, 0.0010, 0.0005, sag=0.9, wobble=0.15, n=9, seed=(seed, k0, i))
            out.append(tw.tube(bark, tuple(np.array(bark) * 1.1), sides=4))
            for f in (0.40, 0.70, 1.0) if ln > 0.09 else (0.6, 1.0) if ln > 0.05 else (1.0,):
                if rng.random() > few:
                    continue
                q, t2, _ = tw.at(f * tw.length)
                out.extend(fan(leaves, rng, q, t2, int(rng.integers(2, 5)) if f == 1.0 else int(rng.integers(1, 4)), sc * (0.88 + 0.22 * (1 - u))))
    st = L.stem((0, 0, 0), (1, rise, 0), length, r, 0.0009, sag=sag, wobble=0.10, zigzag=0.10, n=twigs + 6, seed=(seed, "b"))
    branch(st, twigs, 0.16, 0)
    for j in range(sides):
        u = 0.10 + 0.42 * (j + rng.uniform(0, 0.6)) / sides
        p, T, _ = st.at(u * st.length)
        a = (1 if j % 2 else -1) * rng.uniform(0.35, 0.80)
        d = unit(T * math.cos(a) + np.array([-T[1], T[0], 0.0]) * math.sin(a) + np.array([0, 0, rng.uniform(-deep, deep)]))
        ln = length * (1 - u) * rng.uniform(0.62, 0.85)
        branch(L.stem(p, d, ln, r * 0.6, 0.0007, sag=sag * 1.1, wobble=0.12, zigzag=0.10, n=twigs, seed=(seed, "s", j)), max(4, int(twigs * 0.62)), 0.15, j + 1)
    return out


def bamboo_leaves(seed, n=8, ppm=640, **k):
    return (L.leaf_set("bamboo", n, seed=seed, ppm=ppm, length=0.092, ratio=0.165, top=(0.225, 0.292, 0.118), under=(0.31, 0.37, 0.23), tip_dry=0.9, **k) * 3
            + L.leaf_set("bamboo", 3, seed=seed + 50, ppm=ppm, length=0.080, ratio=0.150, age=0.45, tip_dry=2.0, top=(0.300, 0.330, 0.120), spots=4)
            + L.leaf_set("bamboo", 1, seed=seed + 70, ppm=ppm, length=0.080, ratio=0.140, top=(0.46, 0.39, 0.20), age=0.0))


def straw(seed, n=6, ppm=640, length=0.075, ratio=0.13):
    a = L.leaf_set("bamboo", n, seed=seed, ppm=ppm, length=length, ratio=ratio, top=(0.50, 0.435, 0.315), under=(0.55, 0.50, 0.39), age=0.0, tip_dry=0.2, spots=3, gloss=0.2, through=0.3)
    b = L.leaf_set("bamboo", max(2, n // 2), seed=seed + 9, ppm=ppm, length=length, ratio=ratio, top=(0.375, 0.300, 0.195), under=(0.44, 0.37, 0.26), age=0.0, tip_dry=0.2, spots=5, gloss=0.2, through=0.2)
    return a, b


def culm_top(seed=5):
    """The end of a culm: hangs, short twigs all round."""
    return A.moved(bamboo_branch(seed, 0.40, bamboo_leaves(4, ppm=520), sag=0.35, twigs=13, rise=0.0, r=0.0020, sides=4), axis=(0, 0, 1), angle=-1.45)


# ---------------------------------------------------------------- ferns and what stands in the shade

def fern(seed, length=0.46, width=0.17, pairs=20, green=(0.205, 0.285, 0.120), axis=(0.36, 0.27, 0.13), cut=15, narrow=0.44, sag=0.5):
    """Frond cut twice: leaflets of a centimetre on 2 x pairs side axes, the lowest pairs a little shorter, the tip drawn out."""
    kw = dict(top=green, gloss=0.55, midrib=0.0004, sec=0.00015, quilt=0.00004, holes=0, spots=0.1, through=0.45, petiole=0.0, droop=(0.1, 0.5), fold=(0.0, 0.25), chew=0.02)
    a = L.leaf_set("box", 5, seed=seed, ppm=1500, length=0.0150, ratio=narrow, teeth=5, tooth=0.0005, tooth_kind="serrate", **kw)
    old = L.leaf_set("box", 2, seed=seed + 7, ppm=1500, length=0.0150, ratio=narrow, teeth=5, tooth=0.0005, tooth_kind="serrate", **{**kw, "top": (0.34, 0.27, 0.11)})
    pin = [L.pinnate(a * 4 + (old if i == 1 else []), cut, width * 0.52, seed=(seed, i), r=0.0004, col=axis, angle=1.05, sizes=(1.0, 1.0, 0.88, 0.62, 0.30), stalk=0.03, sag=0.35) for i in range(6)]
    return F.frond(pin, pairs=pairs, length=length, seed=seed, sag=sag, sizes=(0.82, 1.0, 1.0, 0.86, 0.62, 0.34, 0.12), stalk=0.09, col=axis, r=0.0016, angle=1.22)


def sasa_shoot(seed, length, start, d0, ls, n=7, first=0.52):
    """One shoot of azumanezasa: a thin bare stalk, at its end a hand of five to nine narrow leaves that spread and hang."""
    rng = rng_of("sasa", seed)
    st = L.stem(start, d0, length, 0.0019, 0.0010, sag=0.22, wobble=0.18, zigzag=0.06, n=14, seed=seed)
    out = [st.tube((0.36, 0.38, 0.17) if rng.random() < 0.7 else (0.46, 0.40, 0.24), sides=6)]
    for i in range(n):
        u = first + (1 - first) * i / (n - 1)
        p, T, _ = st.at(u * st.length)
        s = 1 if i % 2 else -1
        a = s * (1.30 - 0.75 * i / (n - 1)) * rng.uniform(0.75, 1.2) if i < n - 1 else rng.uniform(-0.2, 0.2)
        side = np.array([T[1], -T[0], 0.0])
        d = unit(T * math.cos(a) + side * math.sin(a) + np.array([0, -0.10, rng.uniform(-0.55, 0.65)]))
        R = frame_of(d, (rng.normal(0, 0.35), rng.normal(0.25, 0.25), 1.0))
        out += [m.frame(R, p) for m in L.stalked(ls[int(rng.integers(len(ls)))], rng, rng.uniform(0.80, 1.12) * (0.8 if i == 0 else 1.0), droop=rng.uniform(0.3, 1.2))]
    return out


def sasa(seed=1):
    """A piece of a stand of azumanezasa, 0.6 m wide and high: a dozen thin stalks side by side out of the ground at different heights, every one with its hand of leaves, a fifth of the leaves dry, last
    year's bare stalks between them. (The first picture was one star of broad leaves out of one point: a small palm.)"""
    rng = rng_of("sasa clump", seed)
    ls = L.leaf_set("bamboo", 8, seed=seed + 20, ppm=700, length=0.165, length_sd=0.15, ratio=0.112, parallel=11, midrib=0.0009, top=(0.222, 0.300, 0.128), under=(0.31, 0.37, 0.23), tip_dry=2.2, age=0.12, spots=3, chew=0.5) * 3
    dry_a, dry_b = straw(seed, 4, 700, 0.135, 0.095)
    ls += L.leaf_set("bamboo", 3, seed=seed + 31, ppm=700, length=0.14, ratio=0.10, top=(0.37, 0.37, 0.16), tip_dry=3.0, age=0.5, spots=5) + dry_a + dry_b[:1]
    out = []
    for i in range(17):
        x = (i - 8) / 8
        ln = (0.50, 0.36, 0.44, 0.28, 0.52, 0.40)[i % 6] * rng.uniform(0.90, 1.10) * (1 - 0.18 * abs(x))
        out += sasa_shoot((seed, i), ln, (0.235 * x + rng.normal(0, 0.012), 0, rng.uniform(-0.06, 0.06)), (0.16 * x + rng.normal(0, 0.10), 1, rng.uniform(-0.2, 0.25)), ls, int(rng.integers(6, 10)), rng.uniform(0.36, 0.58))
    for i in range(5):                                                 # young ones that close the foot, and bare dead stalks
        x = rng.uniform(-0.25, 0.25)
        out += sasa_shoot((seed, "y", i), rng.uniform(0.12, 0.22), (x, 0, 0.05), (rng.normal(0, 0.25), 1, 0.2), ls, 4, 0.40)
        out.append(L.stem((rng.uniform(-0.25, 0.25), 0, -0.05), (rng.normal(0, 0.15), 1, 0), rng.uniform(0.2, 0.42), 0.0016, 0.0008, wobble=0.2, n=8, seed=(seed, "d", i)).tube((0.48, 0.41, 0.28), sides=5))
    return out


def ryu(seed=2):
    """A tuft of jano-hige: dark, thin, arching blades out of one crown, 15 cm high."""
    rng = rng_of("ryu", seed)
    ls = L.leaf_set("miscanthus", 5, seed=seed, ppm=900, length=0.21, length_sd=0.08, ratio=0.026, top=(0.150, 0.215, 0.085), under=(0.22, 0.28, 0.15), vein=(0.19, 0.26, 0.11), midrib=0.0004, tip_dry=0.6, gloss=0.5)
    ls += L.leaf_set("miscanthus", 1, seed=seed + 5, ppm=900, length=0.19, ratio=0.026, top=(0.42, 0.35, 0.19), tip_dry=2.0)
    out = []
    for i in range(64):
        a = rng.uniform(-1.15, 1.15)
        lf = ls[int(rng.integers(len(ls)))]
        s = rng.uniform(0.6, 1.1)
        m = lf.mesh(2, 10, 1.0, droop=rng.uniform(0.8, 1.9), fold=0.4, twist=rng.normal(0, 0.3), wave=0).scale((s * 1.2, s, s))
        out.append(m.frame(frame_of(unit((math.sin(a), math.cos(a), rng.normal(0, 0.35))), (math.sin(a) * 0.9, 0.8, rng.normal(0.4, 0.4))), (0.030 * rng.normal(), 0, 0.02 * rng.normal())))
    return out


BOUGH_W = 1.40                                                          # metres across a bough cell


def bough(spray, seed, heads=11, sc=0.66, bark=(0.27, 0.23, 0.18)):
    """A piece of the outside of a crown, 1.3 m across: a dozen rounded heads of sprays of true size (leaves 6 to 9 cm) of different width, holes between them. spray(i) -> meshes of one spray
    (tex_trees_leaf), its foot at 0, 0, 0, growing to +y. Returns (meshes, heads as (x, y, radius)); head_light() paints the light of the heads."""
    rng = rng_of("bough", seed)
    kinds = [A.flatten(spray(i)) for i in range(3)]
    out, hs = [], []
    for i in range(400):
        a, r = rng.uniform(0, 6.283), math.sqrt(rng.random())
        q = rng.uniform(0.13, 0.21)
        x, y = math.cos(a) * r * (0.62 - q), 0.66 + math.sin(a) * r * (0.60 - q)
        if all(math.hypot(x - h[0], y - h[1]) > 0.80 * (q + h[2]) for h in hs):
            hs.append((x, y, q))
        if len(hs) == heads:
            break
    for h, (x, y, q) in enumerate(hs):
        c = np.array([x, y, rng.uniform(-0.10, 0.12)])
        root = np.array([x * 0.35, y - 0.30, -0.15])
        out.append(L.stem(root, unit(c - root), float(np.linalg.norm(c - root)), 0.006, 0.003, wobble=0.4, n=9, seed=(seed, h)).tube(bark, kind="bark", sides=5))
        m = max(6, int(round(230 * q * q)))
        for i in range(m):                                               # sprays all round, those in the middle look at the eye
            a = 2.399 * i + rng.uniform(-0.3, 0.3)
            r = math.sqrt((i + 0.5) / m)
            d = unit(np.array([math.cos(a) * r, math.sin(a) * r + 0.22, 0.15 + 0.85 * (1 - r)]))
            R = frame_of(d, unit(np.array([math.cos(a) * 0.2, 0.55, 1.0 - 0.3 * (1 - r)]) + rng.normal(0, 0.13, 3)))
            k = sc * rng.uniform(0.70, 1.15)
            out += [z.scale(k).frame(R, c + np.array([math.cos(a), math.sin(a), 0]) * q * r * rng.uniform(0.25, 0.75) + np.array([0, -0.04, 0.12 * (1 - r)])) for z in kinds[int(rng.integers(3))]]
    return out, hs


def head_light(hs, seed):
    """Every head of a bough is a ball: light on its upper side, dark in the joints to its neighbours, its normals turn away from its middle. At 20 to 40 m this is all that is left of the leaves."""
    def f(rgb, s, a):
        h, w = a.shape
        y, x = np.mgrid[0:h, 0:w]
        X, Y = (x + 0.5) / w * BOUGH_W - BOUGH_W / 2, (h - y - 0.5) / w * BOUGH_W - 0.02
        X, Y = X + 0.025 * noise(rng_of("hx", seed), h, w, 14), Y + 0.025 * noise(rng_of("hy", seed), h, w, 14)
        D = np.stack([np.hypot(X - q[0], Y - q[1]) / q[2] for q in hs])
        o = np.sort(D, 0)
        k = np.argmin(D, 0)
        H = np.array(hs)
        dx, dy = (X - H[k, 0]) / H[k, 2], (Y - H[k, 1]) / H[k, 2]
        joint = smooth(0.02, 0.42, o[1] - o[0]) * smooth(1.55, 0.85, o[0])
        light = (0.50 + 0.50 * joint) * (1.0 + 0.30 * np.clip(dy, -1.2, 1.0))
        s = s.copy()
        s[..., 0] = np.clip(s[..., 0] + 0.17 * np.clip(dx, -1, 1), 0.04, 0.96)
        s[..., 1] = np.clip(s[..., 1] + 0.17 * np.clip(dy, -1, 1), 0.04, 0.96)
        s[..., 2] = s[..., 2] * (0.45 + 0.55 * joint)
        return rgb * light[..., None], s, a
    return f


def aoki(seed, **k):
    return L.leaf("aoki", seed, 1100, length=0.150, length_sd=0.0, ratio_sd=0.0, ratio=0.36, top=(0.168, 0.246, 0.095), gloss=0.85, petiole=0.012, **k).mesh(6, 14, fold=0.12, droop=0.10, wave=0.0015)


def yatsude(seed=1):
    """Leaf of Fatsia: eight fingers, blunt teeth, pale veins."""
    lob = dict(lobes=(0.62, 0.84, 0.98, 1.0, 0.98, 0.84, 0.62, 0.40, 0.40), angles=(-1.95, -1.25, -0.62, 0, 0.62, 1.25, 1.95, 2.60, -2.60), spread=(0.30, 0.31, 0.32, 0.33, 0.32, 0.31, 0.30, 0.26, 0.26), bay=0.42, sharp=0.95, foot=0.05)
    lf = L.leaf("snakegourd", seed, 700, length=0.170, lobes=lob, teeth=70, tooth=0.0018, pairs=5, angle=0.7, quilt=0.0010, top=(0.165, 0.240, 0.105), vein=(0.40, 0.45, 0.22), gloss=0.95, petiole=0.0, midrib=0.0032, sec=0.0011, spots=4, holes=0.8, age=0.15, tip_dry=0.8)
    return lf.mesh(18, 18, fold=0.05, droop=0.15, wave=0.003, wave_n=3)


def palm(seed=1, n=36, r=0.37):
    """Fan of shuro: some forty folded strips round the end of the stalk, joined to a third, tips of the outer ones bent down."""
    rng = rng_of("palm", seed)
    bl = (L.leaf_set("miscanthus", 7, seed=seed, ppm=900, length=0.37, length_sd=0.05, ratio=0.105, top=(0.225, 0.292, 0.120), under=(0.29, 0.35, 0.19), vein=(0.42, 0.46, 0.24), midrib=0.0014, tip_dry=1.6, gloss=0.45) * 3
          + L.leaf_set("miscanthus", 2, seed=seed + 5, ppm=900, length=0.37, length_sd=0.05, ratio=0.070, top=(0.45, 0.38, 0.20), tip_dry=2.0))
    out = [L.tube(np.array([[0, -0.10, -0.004], [0, -0.05, -0.002], [0, 0, 0.0]]), 0.006, 0.007, (0.34, 0.36, 0.16), sides=7)]
    for i in range(n):
        u = (i + 0.5) / n * 2 - 1
        a = u * 2.75 + rng.normal(0, 0.03)
        ln = r * (1.0 - 0.22 * abs(u) ** 2) * rng.uniform(0.93, 1.04)
        lf = bl[int(rng.integers(len(bl)))]
        s = ln / lf.length
        m = lf.mesh(2, 14, 1.0, droop=rng.uniform(0.0, 0.35) + (1.6 if rng.random() < 0.14 else 0) * abs(u), fold=0.5, twist=rng.normal(0, 0.2), wave=0).scale((s * 1.05, s, s))
        d = unit((math.sin(a), math.cos(a), rng.normal(0, 0.05)))
        out.append(m.frame(frame_of(d, (rng.normal(0, 0.10), 0, 1)), (0, 0, 0.002 * (i % 2))))
    hub = L.leaf("dokudami", 3, 900, length=0.11, ratio=1.05, top=(0.225, 0.292, 0.120), vein=(0.26, 0.33, 0.14), edge=(0.225, 0.292, 0.120), under=(0.29, 0.35, 0.19), tip_dry=0, age=0, holes=0, petiole=0).mesh(6, 6)      # the web in the middle
    out.append(hub.move((0, -0.02, -0.004)))
    return out


def palm_old(seed=4, n=26, r=0.50):
    """A dead fan: strips folded together, hanging, straw outside and grey brown in the shade, ends torn."""
    rng = rng_of("palm_old", seed)
    bl = (L.leaf_set("miscanthus", 4, seed=seed, ppm=700, length=0.5, length_sd=0.10, ratio=0.075, top=(0.40, 0.31, 0.19), under=(0.34, 0.27, 0.17), vein=(0.46, 0.38, 0.25), tip_dry=2.0, gloss=0.2)
          + L.leaf_set("miscanthus", 3, seed=seed + 5, ppm=700, length=0.5, length_sd=0.12, ratio=0.070, top=(0.27, 0.215, 0.145), under=(0.24, 0.19, 0.13), vein=(0.32, 0.26, 0.17), tip_dry=2.0, gloss=0.2))
    out = [L.tube(np.array([[0, 0.05, -0.004], [0, 0.0, -0.002], [0, -0.05, 0.0]]), 0.006, 0.008, (0.36, 0.28, 0.17), sides=6)]
    for i in range(n):
        u = (i + 0.5) / n * 2 - 1
        a = u * 0.42 + rng.normal(0, 0.05)
        lf = bl[int(rng.integers(len(bl)))]
        s = r * rng.uniform(0.68, 1.08) / lf.length
        m = lf.mesh(2, 10, 1.0, droop=rng.uniform(0.0, 0.25), fold=0.6, twist=rng.normal(0, 0.7), wave=0).scale((s, s, s))
        out.append(m.frame(frame_of(unit((math.sin(a), -math.cos(a), rng.normal(0, 0.08))), (rng.normal(0, 0.5), 0, 1)), (0.10 * u * 0.3, -0.02, rng.uniform(-0.02, 0.02))))
    return out


# ---------------------------------------------------------------- the floor

def ragged(rgb, s, a, seed, soft=0.10):
    """Rounds a patch of litter off: no straight edge of the cell stays."""
    h, w = a.shape
    y, x = np.mgrid[0:h, 0:w]
    r = np.hypot((x + 0.5) / w * 2 - 1, (y + 0.5) / h * 2 - 1)
    m = r + 0.13 * noise(rng_of("ragged", seed), h, w, h / 5)
    return rgb, s, np.where(m < 0.93, a, np.where(m < 0.93 + soft, a * (a > 0.8), 0))


def round_scatter(pieces, n, r, seed, squash=1.0, **k):
    """Leaves thrown on a disc, thicker in the middle; whole leaves reach over the edge."""
    rng = rng_of("disc", seed)
    out = []
    for i in range(n):
        q, a = pieces[int(rng.integers(len(pieces)))], rng.uniform(0, 6.283)
        rr, b = r * math.sqrt(rng.random()) * rng.uniform(0.75, 1.0), rng.uniform(0, 6.283)
        up = (rng.normal(0, 0.22), rng.normal(0, 0.22), 1 if rng.random() < 0.6 else -1)
        out += [m.frame(frame_of((math.cos(a), math.sin(a), rng.normal(0, 0.12)), up), (rr * math.cos(b), rr * math.sin(b) * squash, i * 0.012 / n)) for m in L.stalked(q, rng, rng.uniform(0.8, 1.15), **k)]
    return out


def broad_dry(seed=0, ppm=700):
    """Dead leaves of the trees up there: camphor and oak rust and grey-brown, zelkova brown, a yellow one, pale undersides."""
    g = dict(age=0.0, tip_dry=0.0, gloss=0.3, through=0.15)
    ls = []
    for sp, top, n, ln in (("camphor", (0.335, 0.205, 0.120), 3, 0.075), ("camphor", (0.245, 0.170, 0.115), 3, 0.075), ("oak", (0.290, 0.215, 0.145), 3, 0.095), ("oak", (0.190, 0.135, 0.095), 2, 0.09),
                           ("zelkova", (0.300, 0.190, 0.105), 3, 0.055), ("camphor", (0.47, 0.37, 0.12), 1, 0.07)):
        ls += L.leaf_set(sp, n, seed=seed + len(ls), ppm=ppm, length=ln, top=top, under=tuple(0.55 * c + 0.18 for c in top), vein=tuple(min(1, c * 1.35) for c in top), **g)
    return ls


def sticks(seed=1):
    rng = rng_of("sticks", seed)
    out = []
    for i in range(9):
        a, b = rng.uniform(-0.5, 0.5) + (math.pi if rng.random() < 0.5 else 0), rng.uniform(0.12, 0.30)
        p = np.array([rng.uniform(-0.14, 0.14), rng.uniform(-0.06, 0.06), 0.004 * i])
        d = np.array([math.cos(a), math.sin(a), 0])
        r = rng.uniform(0.0020, 0.0052)
        col = np.array([(0.30, 0.25, 0.19), (0.22, 0.17, 0.13), (0.44, 0.39, 0.30)][int(rng.integers(3))])
        st = L.stem(p - d * b / 2, d, b, r, r * 0.5, wobble=0.5, zigzag=0.12, n=10, seed=(seed, i))
        out.append(st.tube(col, kind="bark"))
        for k in range(int(rng.integers(1, 4))):
            q, T, _ = st.at(rng.uniform(0.3, 0.9) * st.length)
            s = rng.choice((-1, 1)) * rng.uniform(0.5, 1.0)
            dd = np.array([T[0] * math.cos(s) - T[1] * math.sin(s), T[0] * math.sin(s) + T[1] * math.cos(s), 0.1])
            out.append(L.stem(q, dd, b * rng.uniform(0.2, 0.45), r * 0.55, r * 0.25, wobble=0.5, n=7, seed=(seed, i, k)).tube(col, kind="bark", sides=5))
    return out


def sheath_picture():
    """Culm sheath from the inside out: leathery, dark brown with black spots and stripes, pale along the edges; outline like a boat (coverage)."""
    H, W = 400, 128
    rng = rng_of("sheath")
    y, x = np.mgrid[0:H, 0:W]
    t, q = 1 - (y + 0.5) / H, (x + 0.5) / W * 2 - 1
    s = fbm(rng, H, W, 160, 4, cell_x=5)
    b = smooth(0.18, 0.5, fbm(rng, H, W, 26, 3, cell_x=13) + 0.25 * noise(rng, H, W, 90))
    c = mix(np.array([0.42, 0.315, 0.205]) * (1 + 0.14 * s[..., None]), np.array([0.175, 0.120, 0.085]), (0.72 * b)[..., None])
    c = mix(c, np.array([0.56, 0.47, 0.33]), (smooth(0.70, 1.0, np.abs(q)) * 0.55)[..., None])
    c = c * (1 - 0.35 * smooth(0.10, 0.0, t))[..., None]
    half = np.where(t < 0.93, np.interp(t, [0, 0.03, 0.25, 0.6, 0.85, 0.93], [0.75, 0.92, 0.98, 0.72, 0.36, 0.10]), np.interp(t, [0.93, 1], [0.07, 0.01]))
    a = (np.abs(q) < half).astype(np.float32)
    h = 0.8 * s
    n = np.dstack([-np.gradient(h, axis=1) * 0.5 + q * 0.25, np.zeros((H, W))])
    return {"albedo": np.clip(c, 0.01, 1), "normal": n, "through": 0.12, "gloss": 0.42 * (1 - 0.4 * b), "alpha": a, "size_m": (0.13, 0.36)}


def blades_picture():
    """Six leaves as solid strips: bamboo green, half dry, straw; dwarf bamboo green twice, straw."""
    w, h = CELLS["blades"][2:]
    ps = [L.blade_strip(1, seed=s, species="foxtail", w=w * 4 // 6, h=h * 4, blade=b, top=t, under=(0.31, 0.37, 0.23), tip_dry=d, vein=(0.36, 0.40, 0.20), spots=2)[0]
          for s, b, t, d in ((1, (0.012, 0.09), (0.228, 0.295, 0.120), 0.6), (2, (0.012, 0.09), (0.330, 0.340, 0.130), 1.6), (3, (0.012, 0.08), (0.49, 0.42, 0.29), 0.1),
                             (4, (0.018, 0.16), (0.276, 0.376, 0.150), 1.0), (5, (0.018, 0.16), (0.293, 0.379, 0.141), 2.0), (6, (0.018, 0.16), (0.47, 0.40, 0.25), 0.1))]
    pic = {k: np.concatenate([p[k] if np.ndim(p[k]) else np.full(ps[0]["albedo"].shape[:2], p[k], np.float32) for p in ps], 1) for k in ("albedo", "normal", "through", "gloss")}
    pic["size_m"] = (0.09, 0.16)
    return pic, {n: (i / 6, 0.0, (i + 1) / 6, 1.0) for i, n in enumerate(("green", "tired", "straw", "sasa_a", "sasa_b", "sasa_straw"))}


def tufts(seed):
    """Light and shade between the tufts of a whole branch of bamboo, as head_light() does it for the boughs of the trees: from 20 m on this is the grain that is left."""
    def f(rgb, s, a):
        h, w = a.shape
        t = fbm(rng_of("tufts", seed), h, w, 17, 2, cell_x=13)
        up = np.gradient(t, axis=0) * 9                                     # the upper side of a tuft is light
        s = s.copy()
        s[..., 0], s[..., 1] = np.clip(s[..., 0] - np.gradient(t, axis=1) * 1.6, 0.04, 0.96), np.clip(s[..., 1] + np.gradient(t, axis=0) * 1.6, 0.04, 0.96)
        return rgb * np.clip(0.80 + 0.55 * t + 0.22 * np.clip(up, -1, 1), 0.38, 1.35)[..., None], s, np.where(t < -0.62, 0, a)
    return f


def sheen(seed, much, cell=30, tone=(0.50, 0.58, 0.54)):
    """The gleam of the sky on a lacquered leaf (the light of the probes gives none): pale, on the side of the leaf that is turned to it, broken by the veins."""
    def f(rgb, s, a):
        h, w = a.shape
        m = smooth(0.05, 0.55, fbm(rng_of("sheen", seed), h, w, cell, 3) + 1.4 * (s[..., 0] - 0.5) * 2 + 0.3 * (s[..., 1] - 0.5) * 2)
        return mix(rgb * (0.97 - 0.10 * much), np.array(tone, np.float32), (much * m)[..., None]), s, a
    return f


# Green to red (ROUND2B: 0.75 to 0.90 beside a warm lantern, 1.20 to 1.40 by day), measured in the town with work/mound/meas.py. The shader takes the red of a warm lamp out of every leaf that is greener than
# 1.17 (law "e.r *= ..." in LightingIwFoliage_GI), so a leaf of 1.33 came out at 1.10 whatever its _TransTint was; at 1.12 the law is half off. cell prefix -> share of its surplus of green over red that stays.
TEMPER = {"bamboo": 0.40, "plume": 0.40, "fern": 0.38, "sasa": 0.40, "aoki": 0.40, "yatsude": 0.40, "palm": 0.42, "bough": 0.38, "ryu": 0.50, "blades": 0.40}


def temper(rgb, k):
    """Green to red of the green pixels becomes 1 + (G : R - 1) x k with the same luma; straw, wood and soil keep their hue. (The shrubs and the herbs do the same.)"""
    r, g = rgb[..., 0], rgb[..., 1]
    q = g / np.maximum(r, 1e-3)
    q2 = 1 + (q - 1) * k
    r2 = (0.299 * r + 0.587 * g) / (0.299 + 0.587 * q2)
    return np.where((q > 1)[..., None], np.dstack([r2, r2 * q2, rgb[..., 2]]), rgb).astype(np.float32)


class Tempered(A.Atlas):
    def _store(self, name, px, rgb, *a, **kw):
        k = next((v for q, v in TEMPER.items() if name.startswith(q) and name != "palm_old"), None)
        return super()._store(name, px, rgb if k is None else temper(rgb, k), *a, **kw)


def main(only=()):
    at = Tempered(SET, SIZE, CELLS, update=bool(only))
    fr = dict(axis=(0, 0, 1), angle=-math.pi / 2)                      # fronds lie: foot at the left edge, tip to the right
    dry_a, dry_b = straw(3)

    def boughs(n, spray, seed, sp, **k):
        ms, hs = bough(spray, seed, **k)
        w, h = CELLS[n][2:]
        at.cell(n, ms, window=(-BOUGH_W / 2, -0.02, BOUGH_W / 2, BOUGH_W * h / w - 0.02), mean=BOUGH[sp], depth=0.60, post=head_light(hs, seed))
    jobs = {
        "culm": lambda n: at.strip(n, None, culm_picture()),
        "bamboo_a": lambda n: at.cell(n, bamboo_branch(1, 0.56, bamboo_leaves(1), twigs=13, sides=4), mean=GREEN),
        "bamboo_b": lambda n: at.cell(n, bamboo_branch(2, 0.54, bamboo_leaves(2), twigs=13, sag=0.95, rise=0.66, sides=4), mean=GREEN),
        "palm_old": lambda n: at.cell(n, palm_old()),
        "bare": lambda n: at.cell(n, A.moved(bamboo_branch(7, 0.50, dry_a, twigs=9, bark=(0.50, 0.44, 0.34), few=0.30, r=0.0034, sides=2), axis=(0, 0, 1), angle=1.25), thin=0.5),
        "fern_a": lambda n: at.cell(n, A.moved(fern(1), **fr), mean=(0.282, 0.375, 0.146)),
        "fern_b": lambda n: at.cell(n, A.moved(fern(2, 0.50, 0.19, 23, green=(0.170, 0.245, 0.095), axis=(0.30, 0.22, 0.12), cut=16, narrow=0.50), **fr), mean=(0.249, 0.336, 0.128)),
        "sasa": lambda n: at.cell(n, sasa(), foot=True, mean=(0.307, 0.410, 0.159)),
        "aoki_a": lambda n: at.cell(n, aoki(1, age=0.10, spots=1), mean=(0.236, 0.340, 0.142), post=sheen(1, 0.42)),
        "aoki_b": lambda n: at.cell(n, aoki(4, age=0.35, spots=6, holes=2, tip_dry=2.0), mean=(0.250, 0.322, 0.132), post=sheen(2, 0.30)),
        "blades": lambda n: at.strip(n, None, blades_picture()),
        "yatsude": lambda n: at.cell(n, yatsude(), mean=(0.240, 0.340, 0.142), post=sheen(3, 0.45, 22)),
        "palm": lambda n: at.cell(n, palm(), mean=(0.245, 0.322, 0.126)),
        "litter_bamboo": lambda n: at.cell(n, round_scatter(dry_a * 2 + dry_b * 2 + bamboo_leaves(3)[-1:], 210, 0.150, 1), window=(-0.165, -0.165, 0.165, 0.165), depth=0.55, post=lambda c, s, a: ragged(c, s, a, 1)),
        "litter_broad": lambda n: at.cell(n, round_scatter(broad_dry(), 105, 0.116, 2) + round_scatter(dry_a, 9, 0.115, 3), window=(-0.19, -0.19, 0.19, 0.19), depth=0.55, post=lambda c, s, a: ragged(c, s, a, 2)),
        "ryu": lambda n: at.cell(n, ryu(), foot=True, thin=0.35),
        "bough_a": lambda n: boughs(n, TL.shii, 1, "shii"),
        "bough_b": lambda n: boughs(n, TL.shii, 2, "shii", heads=9),
        "bough_c": lambda n: boughs(n, TL.cam, 3, "cam"),
        "bough_d": lambda n: boughs(n, TL.zel, 4, "zel", heads=13),
        "plume": lambda n: at.cell(n, bamboo_branch(11, 1.22, bamboo_leaves(5, ppm=300), twigs=30, sag=0.75, rise=0.55, sides=10, r=0.0050, deep=0.7), mean=tuple(1.12 * c for c in GREEN), thin=0.3, post=tufts(9)),
        "sticks": lambda n: at.cell(n, sticks(), thin=0.3),
        "sheath": lambda n: at.strip(n, None, sheath_picture()),
    }
    assert set(jobs) == set(CELLS)
    for n in only or jobs:
        jobs[n](n)
    at.save()


if __name__ == "__main__":
    main(sys.argv[1:])
