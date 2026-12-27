#!/usr/bin/env python3
"""tex_grass.py - the picture of the grasses: Plant_Grass 2048 x 1024 (family G; Design/AssetQuality/plants/BRIEF.md). 5.3 MB as BC7, both files.

  /home/user/bpyvenv/bin/python Tools/world/plants/tex_grass.py                 all cells
  ... tex_grass.py crab1 fox1                                                   only these (the rest stays as it is)

Upper half: solid strips for blades and culms as geometry, ears with an outline. Lower half: whole tufts, photographed from the same plants that are the near meshes (grass_model.py), for the cards of
the far levels. Colours after research/grass_herbs_ground.md chapter 1, mean albedo as the weed atlas had it (crabgrass 0.286 0.361 0.159, straw 0.401 0.390 0.222).
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402

import atlas as A  # noqa: E402
import flowers as F  # noqa: E402
import grass_model as M  # noqa: E402
import leaves as L  # noqa: E402
from atlas import Mesh  # noqa: E402

SIZE = (2048, 1024)
CELLS = {                                                             # x, y from the top left, w, h
    # row 1: solid strips for blades and culms, ears
    "green": (0, 0, 320, 256), "thin": (320, 0, 192, 256), "half": (512, 0, 128, 256), "straw": (640, 0, 192, 256), "susuki": (832, 0, 192, 256), "stem": (1024, 0, 96, 256),
    "ear0": (1120, 0, 80, 256), "ear1": (1200, 0, 80, 256), "ear2": (1280, 0, 80, 256), "ear3": (1360, 0, 80, 256),
    "fcrab0": (1440, 0, 24, 256), "fcrab1": (1464, 0, 24, 256), "fcrab2": (1488, 0, 24, 256), "fgoose0": (1512, 0, 32, 256), "fgoose1": (1544, 0, 32, 256), "fgoose2": (1576, 0, 32, 256),
    "panicle0": (1608, 0, 232, 256), "umbel0": (1840, 0, 208, 256),
    # row 2: sprays as large as a hand, the body of the near plants
    "scrab0": (0, 256, 176, 224), "scrab1": (176, 256, 176, 224), "scrab2": (352, 256, 176, 224), "scrab3": (528, 256, 176, 224), "scrab4": (704, 256, 176, 224),
    "sfox0": (880, 256, 200, 224), "sfox1": (1080, 256, 200, 224), "sfox2": (1280, 256, 200, 224), "sgoose0": (1480, 256, 200, 224), "sgoose1": (1680, 256, 200, 224), "sthin0": (1880, 256, 168, 224),
    # row 3
    "sstraw0": (0, 480, 176, 224), "sstraw1": (176, 480, 176, 224), "sstraw2": (352, 480, 176, 224), "sthin1": (528, 480, 176, 224),
    "lawn1": (704, 480, 288, 76), "lawn2": (704, 556, 288, 74), "lawn3": (704, 630, 288, 74), "sod": (992, 480, 288, 224), "fox1": (1280, 480, 256, 224), "fox2": (1536, 480, 256, 224), "sedge1": (1792, 480, 112, 224), "sorg1": (1904, 480, 144, 224),
    # row 4: whole plants for the far levels; felt = closed straw and dead grass over soil (the bank of a lawn), sod2 = a worn piece of lawn, half of it straw
    "susuki1": (0, 704, 288, 320), "chigaya1": (288, 704, 256, 320), "kaze1": (544, 704, 128, 160), "felt": (672, 704, 128, 160), "sod2": (544, 864, 256, 160), "verge1": (800, 704, 256, 80), "verge2": (800, 784, 256, 80),
    "mat1": (800, 864, 256, 160), "mat0": (1056, 704, 352, 320),                  # lying crabgrass and goosegrass seen from above: the green floor of lots and verges
    "crab1": (1408, 704, 320, 160), "crab2": (1408, 864, 320, 160), "dry1": (1728, 704, 160, 160), "dry2": (1888, 704, 160, 160), "goose1": (1728, 864, 320, 160),
}
GREEN, THIN, SPRAY = (0.292, 0.374, 0.152), (0.280, 0.362, 0.152), (0.293, 0.373, 0.152)      # G / R 1.28: green beside a lantern (the shader takes the red from leaves above 1.17); the yellower plants of a patch (Plant.age) stay warm there
STRAW_MEAN = (0.425, 0.385, 0.235)


# ---------------------------------------------------------------- strips

def folded(pic, k, tilt):
    """Adds the V of a grass blade to the relief: both halves look to the middle line."""
    p, boxes = pic
    h, w = p["normal"].shape[:2]
    q = ((np.arange(w) + 0.5) / w * k) % 1.0 * 2 - 1
    p["normal"] = np.asarray(p["normal"], np.float32).copy()
    p["normal"][..., 0] += (-np.sign(q) * tilt * np.clip(np.abs(q) * 6, 0, 1))[None]
    return p, boxes


def end_dark(pic, amount=0.30, reach=0.16, soil=(0.23, 0.20, 0.15)):
    """The foot of every blade is dull and dusty."""
    p, boxes = pic
    h = p["albedo"].shape[0]
    t = 1 - (np.arange(h) + 0.5) / h
    f = (amount * np.clip(1 - t / reach, 0, 1) ** 1.3)[:, None, None].astype(np.float32)
    p["albedo"] = p["albedo"] * (1 - f) + np.asarray(soil, np.float32) * f
    return p, boxes


def calm(pic, mean, spread=0.72, most=1.44):
    """August, not spring: colours drawn to their mean, never greener than `most` x red."""
    p, boxes = pic
    m = np.asarray(mean, np.float32)
    c = np.asarray(p["albedo"], np.float32)
    c = m + (c * (m / np.maximum(c.reshape(-1, 3).mean(0), 1e-3)) - m) * spread
    c[..., 0] = np.maximum(c[..., 0], c[..., 1] / most)
    c[..., 2] = np.minimum(c[..., 2], c[..., 1] * 0.66)
    p["albedo"] = np.clip(c, 0.02, 1)
    return p, boxes


def strips(at):
    g = L.blade_strip(10, seed=11, species="foxtail", w=640, h=512, blade=(0.0095, 0.11), top=(0.262, 0.345, 0.150), tip_dry=1.1, spots=3, vein_top=0.75)
    at.strip("green", None, end_dark(calm(folded(g, 10, 0.16), GREEN)), mean=GREEN)
    g = L.blade_strip(8, seed=12, species="grass", w=384, h=512, blade=(0.0050, 0.17), top=(0.235, 0.315, 0.135), tip_dry=1.6, spots=2)
    at.strip("thin", None, end_dark(calm(folded(g, 8, 0.30), THIN)), mean=THIN)
    g = L.blade_strip(4, seed=13, species="foxtail", w=256, h=512, blade=(0.0095, 0.11), top=(0.30, 0.33, 0.14), age=0.55, tip_dry=5.0, spots=4)
    at.strip("half", None, end_dark(calm(folded(g, 4, 0.18), (0.365, 0.350, 0.180))), mean=(0.365, 0.350, 0.180))
    g = L.blade_strip(8, seed=14, species="straw", w=384, h=512, blade=(0.0055, 0.16), spots=6)
    p, b = end_dark(folded(g, 8, 0.35), 0.45, 0.30)
    k = p["albedo"].shape[1] // 8
    for i, (v, c) in enumerate(((1.12, (1, 1, 1)), (0.80, (1, 0.96, 0.92)), (1.0, (1, 1, 1)), (0.62, (0.98, 0.90, 0.85)), (1.05, (1.0, 1.02, 0.95)), (0.90, (1, 0.93, 0.85)), (1.15, (0.98, 1.0, 1.0)), (0.72, (1.0, 0.98, 0.95)))):
        p["albedo"][:, i * k:(i + 1) * k] *= np.array(c, np.float32) * v              # fresh hay, weathered grey, rotting brown
    at.strip("straw", None, (p, b), mean=STRAW_MEAN)
    g = L.blade_strip(4, seed=15, species="miscanthus", w=384, h=512, blade=(0.0115, 0.75), top=(0.255, 0.325, 0.150), tip_dry=1.8, midrib=0.0030)
    at.strip("susuki", None, end_dark(calm(folded(g, 4, 0.20), (0.285, 0.368, 0.178), 0.8)), mean=(0.285, 0.368, 0.178))
    s, b = L.stem_strip(((0.33, 0.39, 0.18), (0.40, 0.235, 0.185), (0.47, 0.41, 0.26), (0.62, 0.66, 0.50), (0.37, 0.31, 0.27), (0.34, 0.27, 0.18)), seed=16, w=192, h=512)
    at.strip("stem", None, (s, b))


# ---------------------------------------------------------------- ears

def spikelets(rng, pts, dirs, size, col, vary=0.15, flat=0.6):
    """Little grains: ellipsoids of size (length, width) at pts, long axis along dirs."""
    g = F.ball((0, 0, 0), 1.0, (1, 1, 1), n=6)
    V, Fc, C = [], [], []
    for i, (p, d) in enumerate(zip(pts, dirs)):
        R = L.frame_of(np.asarray(d, float), np.array([0.05, 0.02, 1.0]))
        k = rng.uniform(0.85, 1.15)
        V.append((g.v * [size[1] / 2 * k, size[0] / 2 * k, size[1] / 2 * flat]) @ R.T + p)
        Fc.append(g.f + len(g.v) * i)
        C.append(np.concatenate([np.tile(np.asarray(col[i % len(col)]) * rng.uniform(1 - vary, 1 + vary), (len(g.v), 1)), np.full((len(g.v), 1), 0.8)], 1))
    return Mesh(np.concatenate(V), np.concatenate(Fc), None, F._solid(0.3), np.concatenate(C))


def crab_finger(seed, col):
    """One finger of メヒシバ: an axis like a thread, spikelets of 3 mm pressed to it in two rows, a fine plait."""
    rng = L.rng_of("fcrab", seed)
    n, ln = 46, 0.084
    y = np.linspace(0.004, ln - 0.002, n)
    x = np.where(np.arange(n) % 2 == 0, -1, 1) * 0.00062 + rng.normal(0, 0.00010, n)
    x *= np.clip((ln - y) / 0.02, 0.45, 1)
    p = np.stack([x, y, np.full(n, 0.0003)], 1)
    d = np.stack([np.sign(x) * 0.13, np.ones(n), np.zeros(n)], 1)
    return [L.tube(np.array([[0, 0, 0], [0.0002, ln / 2, 0], [0, ln, 0]]), 0.00048, 0.0003, (0.33, 0.40, 0.18)), spikelets(rng, p, d, (0.0036, 0.00125), col)]


def goose_finger(seed, cols, ripe):
    """One finger of オヒシバ: a flat green rail, spikelets of 5 mm in two dense rows like a comb."""
    rng = L.rng_of("fgoose", seed)
    n, ln = 58, 0.070
    y = np.linspace(0.001, ln - 0.004, n)
    s = np.where(np.arange(n) % 2 == 0, -1.0, 1.0)
    p = np.stack([s * (0.0012 + 0.0003 * rng.random(n)) * np.clip((ln - y) / 0.012, 0.5, 1), y + 0.0012, 0.0004 + 0.0003 * rng.random(n)], 1)
    d = np.stack([s * 0.62, np.ones(n), rng.uniform(0, 0.3, n)], 1)
    rail = L.tube(np.array([[0, 0, 0.0008], [0, ln / 2, 0.0009], [0, ln - 0.003, 0.0006]]), 0.00065, 0.0004, (0.27, 0.37, 0.15) if not ripe else (0.36, 0.40, 0.19))
    return [spikelets(rng, p, d, (0.0056, 0.0017), cols), rail]


def panicle(seed):
    """カゼクサ: whorls of hair-thin wavy branches, flat violet-grey spikelets with air between them."""
    rng = L.rng_of("panicle", seed)
    ln = 0.185
    ax = L.stem((0, 0, 0), (0, 1, 0), ln, 0.0006, 0.0002, sag=0.3, wobble=0.8, n=24, seed=(seed, 0))
    out, p0, p1, sp, sd = [ax.tube((0.36, 0.37, 0.21), (0.38, 0.30, 0.28))], [], [], [], []
    side = 1
    for i in range(34):
        t = 0.08 + 0.90 * (i + rng.uniform(-0.4, 0.4)) / 34
        a, T, _ = ax.at(t * ln)
        side = -side
        b = ln * 0.36 * math.sin(math.pi * min(1, 0.25 + 0.80 * (1 - t))) * rng.uniform(0.7, 1.1)
        d = L.unit((side * rng.uniform(0.7, 1.1), rng.uniform(0.55, 1.0), rng.uniform(-0.7, 0.7)))
        q, k = np.array(a, float), 7
        for j in range(k):
            d = L.unit(d + np.array([0, -0.10, 0]) + rng.normal(0, 0.16, 3))
            e = q + d * b / k
            p0.append(q); p1.append(e)
            if j:
                for m in range(2):
                    o = L.unit(d + np.array([-d[1], d[0], 0]) * (1 if m else -1) * rng.uniform(0.6, 1.2) + rng.normal(0, 0.25, 3))
                    f = e + o * rng.uniform(0.003, 0.010)
                    p0.append(e); p1.append(f)
                    sp.append(f + o * 0.0022); sd.append(o)
            q = e
        sp.append(q + d * 0.002); sd.append(d)
    out.append(F.hairs(p0, p1, 0.00038, (0.37, 0.33, 0.25), (0.38, 0.29, 0.27), tip=0.8))
    out.append(spikelets(rng, sp, sd, (0.0046, 0.0017), ((0.37, 0.29, 0.31), (0.33, 0.28, 0.27), (0.41, 0.36, 0.27), (0.36, 0.26, 0.30)), 0.18))
    return out


def umbel(seed):
    """カヤツリグサ: five to nine rays with golden-green combs."""
    rng = L.rng_of("umbel", seed)
    out, p0, p1, sp, sd = [], [], [], [], []
    for i, a in enumerate(np.linspace(-1.3, 1.3, 9)):
        d = L.unit((math.sin(a), math.cos(a) * 1.0 + 0.12, rng.uniform(-0.2, 0.5)))
        ln = rng.uniform(0.022, 0.044)
        q = d * ln
        p0.append((0, 0, 0)); p1.append(q)
        for j in range(15):                                                 # a brush of flat combs round the end of the ray
            e = q - d * 0.016 * (j / 15.0) + d * 0.004
            for s in (-1, 1):
                o = L.unit(d * 0.75 + np.array([-d[1], d[0], 0.0]) * s * rng.uniform(0.6, 1.2) + np.array([0, 0, rng.uniform(-0.3, 0.6)]))
                sp.append(e + o * 0.0048); sd.append(o)
    out.append(F.hairs(p0, p1, 0.0010, (0.36, 0.41, 0.19), tip=0.8))
    out.append(spikelets(rng, sp, sd, (0.0100, 0.0013), ((0.42, 0.45, 0.17), (0.50, 0.46, 0.20), (0.36, 0.42, 0.16), (0.46, 0.39, 0.19)), 0.15))
    return out


def brush(seed, core, hair, tip, length=0.060, half=0.0034, bristle=0.0086, n=360, k=0.0042, ppm=900):
    """The ear of a foxtail as a brush: a dark plait, over it bristles that point forwards, longest in the lower middle and short at the tip, so that the outline is a spindle with a round end.
    Few and thick bristles (one pixel of the cell): thousands of fine ones close to a slab in the small mip levels."""
    rng = L.rng_of("brush", seed)
    side = rng.choice([-1, 1])
    axis = lambda t: np.array([side * 0.0022 * t * t, 0.0015 + length * t, 0.0])
    full = lambda t: np.interp(t, (0.0, 0.10, 0.32, 0.68, 0.88, 1.0), (0.42, 0.74, 1.0, 0.86, 0.58, 0.30))
    pts, dirs, p0, p1, cc = [], [], [], [], []
    for i in range(n):
        t = (i + rng.random()) / n
        a = i * 2.399963 + rng.normal(0, 0.25)
        o = np.array([math.cos(a), 0.0, math.sin(a)])
        r = half * full(t)
        c = axis(t) + o * r * rng.uniform(0.55, 0.95)
        pts.append(c)
        dirs.append(L.unit(o * 0.8 + np.array([0, 1.0, 0])))
        if rng.random() < 0.70:
            d = L.unit(o * rng.uniform(0.55, 1.0) + np.array([0, rng.uniform(0.55, 1.15), 0]) + rng.normal(0, 0.14, 3))
            p0.append(axis(t) + o * r * 0.7)
            p1.append(p0[-1] + d * (r * 0.3 + bristle * full(t) * rng.uniform(0.55, 1.12)))
            cc.append(np.asarray(hair) * rng.uniform(0.82, 1.12))
    foot = L.tube(np.array([[0, -0.0015, 0], [0, length * 0.5, 0], axis(0.97)]), 0.0010, 0.0005, core)
    return [foot, spikelets(rng, pts, dirs, (k * 0.62, k * 0.36), (core, tuple(1.18 * c for c in core), tuple(0.80 * c for c in core)), 0.16), F.hairs(p0, p1, 0.36 / ppm, np.array(cc), tip, tip=0.62)]


def ears(at):
    ear = [brush(1, (0.30, 0.38, 0.13), (0.50, 0.55, 0.28), None), brush(2, (0.34, 0.39, 0.17), (0.58, 0.57, 0.38), (0.62, 0.57, 0.42)), brush(3, (0.40, 0.33, 0.19), (0.60, 0.52, 0.37), (0.56, 0.45, 0.33)),
           brush(4, (0.36, 0.34, 0.14), (0.62, 0.51, 0.25), (0.64, 0.48, 0.21), bristle=0.0068)]
    for i, e in enumerate(ear):                                                  # not brighter than the leaves by more than a third: they are small and catch every lamp
        at.cell("ear%d" % i, e, window=(-0.0112, -0.0015, 0.0112, 0.0702), thin=0.7, mean=((0.375, 0.435, 0.215), (0.425, 0.450, 0.270), (0.395, 0.350, 0.235), (0.418, 0.368, 0.178))[i], mean_strength=0.9)
    for i, c in enumerate((((0.36, 0.44, 0.20), (0.42, 0.47, 0.26)), ((0.40, 0.42, 0.24), (0.36, 0.33, 0.25)), ((0.52, 0.47, 0.31), (0.45, 0.42, 0.25)))):
        at.cell("fcrab%d" % i, crab_finger(i, c), window=(-0.0021, 0.0, 0.0021, 0.085), thin=0.4)
    for i, (c, r) in enumerate(((((0.27, 0.36, 0.15), (0.32, 0.41, 0.19)), 0), (((0.40, 0.43, 0.22), (0.50, 0.46, 0.28)), 0), (((0.58, 0.50, 0.33), (0.52, 0.45, 0.28)), 1))):
        at.cell("fgoose%d" % i, goose_finger(i, c, r), window=(-0.0040, 0.0, 0.0040, 0.071), thin=0.3)
    at.cell("panicle0", panicle(1), window=(-0.075, 0.0, 0.075, 0.198), thin=0.9)
    at.cell("umbel0", umbel(1), window=(-0.055, -0.004, 0.055, 0.076), thin=0.3)


# ---------------------------------------------------------------- sprays: a shoot with ten leaves on a card as large as a hand

def sprays(at):
    broad = L.leaf_set("foxtail", 9, seed=21, ppm=1400, length=0.082, length_sd=0.20, ratio=0.105, top=(0.262, 0.345, 0.150), tip_dry=0.9, spots=2)
    old = L.leaf_set("foxtail", 3, seed=22, ppm=1400, length=0.075, ratio=0.105, top=(0.37, 0.35, 0.17), age=0.6, tip_dry=5.0, spots=5)
    long_ = L.leaf_set("foxtail", 9, seed=23, ppm=1200, length=0.145, length_sd=0.18, ratio=0.070, top=(0.258, 0.340, 0.148), tip_dry=0.9, spots=2)
    thin = L.leaf_set("grass", 9, seed=24, ppm=1200, length=0.20, ratio=0.026, top=(0.245, 0.320, 0.140), tip_dry=1.5)
    goose = L.leaf_set("grass", 8, seed=25, ppm=1200, length=0.165, ratio=0.034, top=(0.225, 0.310, 0.130), tip_dry=1.2, droop=(0.2, 0.8), fold=(0.5, 0.9))
    hay = L.leaf_set("straw", 8, seed=26, ppm=1200, length=0.18, ratio=0.028) + L.leaf_set("straw", 5, seed=27, ppm=1200, length=0.10, ratio=0.050, top=(0.36, 0.28, 0.17))
    for i in range(5):                                                       # three shoots in a fan: one alone covers a seventh of its card, that is what made the clumps thin
        ls = broad * 3 + (old if i % 2 else old[:1]) + (old * 3 if i == 4 else [])
        r = L.rng_of("scrab", i)
        sc = []
        for k, (turn, size, z) in enumerate(((0.0, 1.0, 0.0), (0.50, 0.90, -0.016), (-0.46, 0.94, -0.026), (0.95, 0.72, -0.034), (-0.90, 0.76, -0.040), (0.22, 0.80, -0.048))):
            tw = L.twig(ls, length=0.125, spacing=0.0190, seed=30 + i + 10 * k, side=3 if (i + k) % 3 else 2, side_len=0.62, side_angle=0.70, r0=0.0011, bark=(0.40, 0.25, 0.20) if (i + k) % 3 else (0.34, 0.39, 0.18), tip=(0.35, 0.40, 0.19),
                        start=0.04, flat=0.60, angle=0.78, depth=0.40, sizes=(0.85, 1.05, 1.0, 0.8), lay="alternate")
            sc += A.moved(tw, (0, 0, z), (0, 0, 1), turn + r.normal(0, 0.08), size * r.uniform(0.94, 1.06))
        at.cell("scrab%d" % i, sc, window=spray_window(sc, 176, 224, 0.91), post=tame, mean=(0.274, 0.334, 0.144) if i < 4 else (0.320, 0.322, 0.168), mean_strength=0.85, depth=0.6)
    for i in range(3):
        sc = L.grass_tuft(long_ * 3 + (thin[:3] if i else []), n=58, height=0.175, radius=(0.088, 0.072, 0.055)[i], seed=40 + i, lean=(0.40, 0.55, 0.85)[i], var=0.66, dry=hay, dry_share=0.10)      # broad foot: a stand of shoots, no fan out of one point
        sc = A.moved(sc, (0, 0.016, 0), (1, 0, 0), 0.24, 1.0)                    # the same for its foot
        at.cell("sfox%d" % i, sc, window=spray_window(sc, 200, 224, 0.95), mean=SPRAY, mean_strength=0.8, thin=0.3, post=tame, depth=0.5)
    for i in range(2):
        sc = L.grass_tuft(goose * 2, n=100, height=0.165, radius=0.020, seed=50 + i, lean=1.5, dry=hay, dry_share=0.08, droop=0.5)
        at.cell("sgoose%d" % i, sc, window=spray_window(sc, 200, 224, 0.93), mean=THIN, mean_strength=0.8, thin=0.3, post=tame)
        sc = L.grass_tuft(thin * 2, n=170, height=0.21, radius=0.036, seed=60 + i, lean=0.75, dry=hay, dry_share=0.10)
        at.cell("sthin%d" % i, sc, window=spray_window(sc, 168 if i == 0 else 176, 224, 0.94), mean=(0.282, 0.378, 0.162), mean_strength=0.8, thin=0.3, post=tame)
    for i in range(3):
        sc = L.grass_tuft(hay, n=130, height=0.18, radius=0.040, seed=70 + i, lean=1.05, var=0.65, dry=broad, dry_share=(0.0, 0.10, 0.22)[i])
        at.cell("sstraw%d" % i, sc, window=spray_window(sc, 176, 224, 0.94), mean=((0.44, 0.395, 0.245), (0.385, 0.350, 0.215), (0.405, 0.385, 0.215))[i], mean_strength=0.8, thin=0.3, post=tame)


def tame(rgb, s, a):
    """post= of the cells: greens of August, see calm()."""
    m = a > 0.5
    c = np.asarray(rgb, np.float32).copy()
    mean = c[m].mean(0)
    c = mean + (c - mean) * 0.80
    c[..., 0] = np.maximum(c[..., 0], c[..., 1] / 1.48)
    c[..., 2] = np.minimum(np.maximum(c[..., 2], c[..., 1] * 0.38), c[..., 1] * 0.70)
    return np.clip(c, 0.02, 1), s, a


def spray_window(sc, w, h, share=0.965, high=1.0):
    """The densest window of a spray with its foot in the middle of the lower edge: single thin tips may be cut at the sides, never at the top."""
    ms = A.flatten(sc)
    v = np.concatenate([m.v[m.f].mean(1) for m in ms])
    top = np.quantile(v[:, 1], high) + 0.003
    x = np.quantile(np.abs(v[:, 0]), share)
    k = max(top / h, 2 * x / w)
    return (-w * k / 2, -0.004, w * k / 2, h * k - 0.004)


# ---------------------------------------------------------------- whole tufts, from the plants of grass_model

def picture_of(at):
    n = at.srf[..., :2] * 255
    return A.Mat(at.col.copy(), None, (n - 128) / 127, at.srf[..., 2].copy(), at.srf[..., 3].copy(), name="grass")


def scene(plant, at, mat, turn=0.0, above=False, level=False):
    """A Plant as a scene of the atlas, seen from the south after a turn about the vertical, or from above."""
    s = plant.soup(M.rects({k: A.Cell(v, k) for k, v in at.cells.items()}), up=0.0)
    c, q = math.cos(turn), math.sin(turn)
    V = s["V"]
    V = np.stack([V[:, 0] * c - V[:, 1] * q, V[:, 2], -(V[:, 0] * q + V[:, 1] * c)], 1) if not above else V.copy()
    if not above and not level:                                                 # seen a little from above: the feet stand at different heights, the foot of the picture is no ruler line
        V[:, 1] += 0.024 - 0.24 * np.clip(V[:, 2], -0.12, 0.12) * np.clip(1 - V[:, 1] / 0.25, 0.25, 1)
    uv = s["UV"].copy()
    uv[:, 0] -= np.floor(uv[:, 0])
    dry = s["C"][:, 2:3]
    tint = np.array([1.22, 1.02, 0.55]) * (1 - dry) + dry
    return [Mesh(V, s["F"], uv, mat, np.concatenate([tint, np.ones((len(V), 1))], 1))]


def tuft(seed, *parts):
    """parts: (species, x, y, arguments ...); a group of plants of one picture."""
    out = M.Plant(random.Random("grass:cell:%s" % seed))
    for i, (sp, x, y, kw) in enumerate(parts):
        p = M.Plant(random.Random("grass:cell:%s:%d" % (seed, i)))
        p.whole = False
        M.SPECIES[sp](p, **kw)
        out.add(p, (x, y, 0))
    return out


def floor(seed, w, d, runner=False):
    """Lying crabgrass from above, w x d metres. Stems radiate from two or three roots, fork, carry leaves in two rows and end at very different lengths: a ragged star with soil between its arms, never a disc.
    runner: a handful of shoots that creep from the left edge to the right."""
    r = random.Random("floor:%s" % seed)
    out = M.Plant(r)
    M.thatch(out, 44, min(w, d) * 0.42, None, z=0.0005, size=(0.03, 0.10), w=(0.003, 0.005))

    def arm(x, y, az, L, z, fork=True, size=1.0):
        """Two pieces of stem and the leaves on them."""
        out.nstem += 1
        st, red = out.nstem, r.random() < 0.6
        n, side, bend = max(3, int(L / 0.0165)), r.choice((-1, 1)), r.uniform(-0.7, 0.7)
        old = r.random() < 0.24
        p, a, step = np.array([x, y, z]), az, L / n
        for k in range(n):
            a += bend / n + r.gauss(0, 0.05)
            q = p + np.array([math.cos(a), math.sin(a), 0]) * step
            if abs(q[0]) > w / 2 - 0.012 or abs(q[1]) > d / 2 - 0.012:
                break
            out.leaf(p, a, 0.02, 0.0, step * 1.15, 0.0030, "stem", 1, 0, 0, "even", M.STEM["wine" if red else "green"], stem=st, kind="stem")
            t = (k + 1) / n
            for s_ in ((side,) if k < n - 1 else (side, 0, -side)):
                Lk = min(0.030 + 0.045 * math.sin(math.pi * min(1, 0.25 + 0.75 * t)) * r.uniform(0.75, 1.2), 0.07) * size
                ang = a + s_ * r.uniform(0.55, 1.15)
                e = r.uniform(0.15, 0.8)
                out.leaf(q + [0, 0, 0.001 + 0.004 * r.random()], ang, e, e - r.uniform(0.4, 1.2), Lk, min(0.0100, Lk * r.uniform(0.13, 0.175)), "straw" if old and r.random() < 0.5 else "half" if old or r.random() < 0.10 else "green", 3,
                         r.uniform(-0.5, 0.5), r.uniform(-0.4, 0.4), "broad", stem=st)
            if fork and 0.25 < t < 0.75 and r.random() < 0.24:
                arm(q[0], q[1], a - side * r.uniform(0.5, 0.95), L * (1 - t) * r.uniform(0.6, 1.0), z + 0.002, False, size * 0.92)
            side, p = -side, q
    if runner:
        for k in range(6):
            arm(-w / 2 + r.uniform(0.02, 0.05), r.uniform(-0.25, 0.25) * d, r.uniform(-0.55, 0.55) * (0.4 + 0.12 * k), w * (0.86, 0.50, 0.70, 0.34, 0.45, 0.28)[k], 0.002 + 0.002 * k, size=0.95)
        return out
    R = min(w, d) / 2
    for c, (x, y, n, k0) in enumerate(((-0.12, 0.05, 12, 1.0), (0.34, 0.22, 7, 0.72), (0.05, -0.38, 7, 0.70))):
        a0 = r.uniform(0, 6.3)
        for i in range(n):                                                     # a few long arms, many short ones
            L = R * k0 * ((1.0, 0.34, 0.60, 0.28, 0.86, 0.40, 0.52)[i % 7] + r.uniform(-0.08, 0.08))
            arm(x * R, y * R, a0 + i * 2.399963 + r.gauss(0, 0.15), L, 0.002 + 0.0015 * r.random() * i, size=1.05)
    for i in range(4):                                                          # the hearts stand a little
        p = M.Plant(random.Random("floor:%s:%d" % (seed, i)))
        p.whole = False
        M.crab(p, r.uniform(0.08, 0.12), 1.2, spread=r.uniform(0.04, 0.06), ears=0, dry=r.choice((0.05, 0.1, 0.35)))
        x, y = ((-0.12, 0.05), (0.32, 0.20), (0.05, -0.36))[i % 3]
        out.add(p, (x * R + r.gauss(0, 0.028), y * R + r.gauss(0, 0.028), r.uniform(0, 0.012)))
    return out


def verge(seed, width, h, dry):
    """A stretch of verge for the farthest cards."""
    r = random.Random("verge:%s" % seed)
    parts, x = [], -width / 2
    while x < width / 2:
        u = 0.55 + 0.45 * math.sin(3.1 * x / width * 3 + 7 * r.random())
        sp = r.choices(("foxtail", "crab", "dry", "kaze", "chigaya"), (0.40, 0.24, dry, 0.10, 0.08))[0]
        hh = h * (0.45 + 0.5 * u) * r.uniform(0.7, 1.1) * (0.6 if sp == "crab" else 1.0)
        parts.append((sp, x, r.uniform(-0.12, 0.12), {"h": hh, "q": 0.9}))
        x += r.uniform(0.05, 0.10)
    return tuft(seed, *parts)


def lawn(seed, width, green=0.62):
    """The edge of a lawn from the side: 高麗芝 criss-cross, half of the blades nearly lying, straw below, cut tips."""
    P = M.Plant(random.Random("lawn:%s" % seed))
    r = P.rng
    n = int(width / 0.00070)
    for i in range(n):
        x, y = r.uniform(-width / 2, width / 2), r.uniform(-0.02, 0.02)
        low = r.random() < 0.40
        fresh = r.random() < green * (0.35 if low else 1.25)
        e = r.uniform(0.2, 0.9) if low else r.uniform(0.75, 1.5)
        Lk = r.uniform(0.018, 0.034) if low else r.uniform(0.026, 0.046)
        P.leaf((x, y, -0.004), r.uniform(0, 2 * math.pi), e, e - r.uniform(0.1, 0.9), Lk, r.uniform(0.0016, 0.0021), "thin" if fresh else "straw", 3, r.uniform(-0.8, 0.8), 0, "thin" if r.random() < 0.5 else "stem")
    return P


def felt(seed, w, d):
    """Straw, dead runners and a few green blades lying on soil, closed: the side of a lawn, the ground of a verge."""
    P = M.Plant(random.Random("felt:%s" % seed))
    r = P.rng
    for i in range(1900):
        old = r.random()
        P.leaf((r.uniform(-0.6, 0.6) * w, r.uniform(-0.6, 0.6) * d, 0.0004 + 0.006 * i / 1900), r.uniform(0, 2 * math.pi), 0.12, -0.10, r.uniform(0.014, 0.042), r.uniform(0.0011, 0.0019), "straw" if old < 0.66 else "half" if old < 0.80 else "thin", 2,
               r.uniform(-0.8, 0.8), r.uniform(-0.8, 0.8), "even")
    return P


def sod(seed, w, d, straw=0.0):
    """A piece of 高麗芝 from above, as a lawn shows itself to somebody who stands: blades at every angle, straw and shade between them, lobed rim."""
    P = M.Plant(random.Random("sod:%s" % seed))
    r = P.rng
    ph = [r.uniform(0, 6.3) for _ in range(3)]
    n = 0
    while n < 3000:
        a, q = r.uniform(0, 2 * math.pi), math.sqrt(r.random())
        rim = 0.86 + 0.09 * math.sin(4 * a + ph[0]) + 0.06 * math.sin(7 * a + ph[1])
        if q > rim or r.random() < 0.92 * max(0.0, (q - rim + 0.50) / 0.50) ** 0.8:              # opens towards the rim: no outline shows where two pieces meet
            continue
        n += 1
        low = r.random() < 0.42                                                 # dead ones lie below
        e = r.uniform(0.0, 0.4) if low else r.uniform(0.35, 1.25)
        P.leaf((math.cos(a) * q * w / 2 * 0.93, math.sin(a) * q * d / 2 * 0.93, 0.0 if low else r.uniform(0.0, 0.012)), r.uniform(0, 2 * math.pi), e, e - r.uniform(0.2, 1.0), r.uniform(0.022, 0.046), r.uniform(0.0019, 0.0026),
               "straw" if r.random() < (0.72 if low else 0.10) + straw else "half" if r.random() < 0.10 else "thin", 3, r.uniform(-0.8, 0.8), 0, "thin")
    return P


def tufts():
    T = {
        "crab1": lambda: tuft("crab1", ("crab", 0, 0, {"h": 0.24, "q": 1.2, "ears": 3, "spread": 0.30}), ("runner", 0.07, 0.0, {"h": 0.08, "q": 1.2, "ears": 1}), ("runner", -0.08, 0.0, {"h": 0.08, "q": 1.2, "ears": 1}), ("crab", -0.06, 0.03, {"h": 0.15, "q": 1.0, "ears": 0})),
        "crab2": lambda: tuft("crab2", ("crab", 0, 0, {"h": 0.17, "q": 1.2, "ears": 1, "spread": 0.30, "dry": 0.3}), ("runner", -0.06, 0.0, {"h": 0.07, "q": 1.2, "ears": 1}), ("runner", 0.08, 0.0, {"h": 0.07, "q": 1.2, "ears": 1, "dry": 0.35})),
        "goose1": lambda: tuft("goose1", ("goose", 0, 0, {"h": 0.20, "q": 1.2, "ears": 4})),
        "fox1": lambda: tuft("fox1", ("foxtail", 0, 0, {"h": 0.42, "q": 1.2, "n": 11}), ("foxtail", 0.04, 0.05, {"h": 0.32, "q": 1.0, "n": 5})),
        "fox2": lambda: tuft("fox2", ("foxtail", 0, 0, {"h": 0.42, "q": 1.2, "n": 11, "dry": 0.2, "ripe": 0.3}), ("foxtail", -0.04, 0.05, {"h": 0.33, "q": 1.0, "n": 5, "ripe": 0.2}), ("crab", 0.03, 0.0, {"h": 0.15, "q": 0.9, "ears": 0})),
        "dry1": lambda: tuft("dry1", ("dry", 0, 0, {"h": 0.30, "q": 1.3}), ("dry", 0.05, 0.03, {"h": 0.22, "q": 1.0}), ("dry", -0.05, 0.02, {"h": 0.2, "q": 1.0})),
        "dry2": lambda: tuft("dry2", ("dry", 0, 0, {"h": 0.26, "q": 1.3, "green": 0.3}), ("crab", 0.03, 0.03, {"h": 0.14, "q": 0.9, "ears": 0, "dry": 0.5}), ("dry", 0.06, 0.0, {"h": 0.20, "q": 1.0})),
        "chigaya1": lambda: tuft("chigaya1", *[("chigaya", x, 0.04 * (i % 2), {"h": 0.50, "q": 1.0, "r": 0.06}) for i, x in enumerate((-0.11, -0.06, -0.02, 0.03, 0.08, 0.12))]),
        "sedge1": lambda: tuft("sedge1", ("sedge", 0, 0, {"h": 0.36, "q": 1.2}), ("sedge", 0.02, 0.02, {"h": 0.26, "q": 1.0})),
        "kaze1": lambda: tuft("kaze1", ("kaze", 0, 0, {"h": 0.60, "q": 1.2, "ears": 3})),
        "susuki1": lambda: tuft("susuki1", ("susuki", 0, 0, {"h": 1.30, "q": 1.3}), ("susuki", 0.02, 0.05, {"h": 1.1, "q": 1.2}), ("susuki", -0.05, 0.03, {"h": 1.2, "q": 1.2})),
        "sorg1": lambda: tuft("sorg1", *[("sorghum", x, y, {"h": h, "q": 1.0, "n": n}) for x, y, h, n in ((0, 0, 1.70, 5), (0.10, 0.06, 1.55, 4), (-0.10, 0.08, 1.60, 4), (0.03, 0.12, 1.35, 4), (-0.05, -0.05, 1.15, 3))]),
        "verge1": lambda: verge("a", 1.1, 0.46, 0.06), "verge2": lambda: verge("b", 1.1, 0.40, 0.18),
    }
    return T


def leafier(at, names, k=1.05):
    """Green to red of the green pixels x k, their brightness unchanged; straw, ears and soil stay. By day whole pieces stood at 1.05 to 1.10; photographs of these species have 1.17 to 1.21 in their green pixels
    and 1.09 to 1.13 with their straw; beside a lantern there was room (0.77 to 0.84, aim 0.75 to 0.90). One step after all cells, so that the cards keep the colour of the near leaves."""
    for n in names:
        x, y, w, h = at.cells[n]["px"]
        c = at.col[y:y + h, x:x + w]
        t = np.clip((c[..., 1] / np.maximum(c[..., 0], 1e-3) - 1.02) / 0.14, 0, 1)
        t = t * t * (3 - 2 * t)
        r, g = c[..., 0].copy(), c[..., 1].copy()
        q = 1 + (k - 1) * t
        s = (0.299 * r + 0.587 * g) / np.maximum(0.299 * r / q + 0.587 * g, 1e-6)
        c[..., 0], c[..., 1] = r / q * s, np.clip(g * s, 0, 1)


def main(only=()):
    """After a run with names, run everything once at the end: tufts photographed from the stored leaves get leafier() twice."""
    at = A.Atlas("Grass", SIZE, CELLS, update=bool(only))
    before = dict(at.cells)
    base = {"green", "thin", "half", "straw", "susuki", "stem"}
    if not only or set(only) & base:
        strips(at)
    if not only or any(n.startswith(("ear", "fcrab", "fgoose", "panicle", "umbel")) for n in only):
        ears(at)
    if not only or any(n.startswith("s") and n[-1].isdigit() for n in only):
        sprays(at)
    mat = picture_of(at)
    T = tufts()
    for n, f in T.items():
        if only and n not in only and "tufts" not in only:
            continue
        sc = scene(f(), at, mat)
        green = n.startswith(("crab", "fox", "goose", "verge", "chig", "susu", "sorg"))
        at.cell(n, sc, window=spray_window(sc, *CELLS[n][2:], share=0.985), thin=0.12 if n == "kaze1" else 0.35, mean=(0.298, 0.368, 0.156) if green else None, mean_strength=0.8)
    for n, k in (("mat0", False), ("mat1", True)):
        if not only or n in only or "tufts" in only:
            x, y, w, h = CELLS[n]
            w, h = w / 704, h / 704
            at.cell(n, scene(floor(n, w, h, k), at, mat, above=True), window=(-w / 2, -h / 2, w / 2, h / 2), thin=0.35, mean=(0.236, 0.268, 0.126), mean_strength=0.90, depth=0.9)
    for n, g in (("lawn1", 0.78), ("lawn2", 0.55), ("lawn3", 0.26)):
        if not only or n in only:
            w = 0.180
            at.cell(n, scene(lawn(n, w * 0.99, g), at, mat, level=True), window=(-w / 2, -0.001, w / 2, w / 288 * CELLS[n][3] - 0.001), thin=0.4, mean=((0.284, 0.330, 0.158), (0.326, 0.342, 0.188), (0.376, 0.352, 0.216))[int(n[-1]) - 1], mean_strength=0.8)
    for n, straw, mean in (("sod", 0.0, (0.306, 0.340, 0.180)), ("sod2", 0.34, (0.372, 0.352, 0.216))):       # August: a quarter straw, worn places two thirds
        if not only or n in only:
            w, h = CELLS[n][2] / 800, CELLS[n][3] / 800
            at.cell(n, scene(sod(1 if n == "sod" else 2, w, h, straw), at, mat, above=True), window=(-w / 2, -h / 2, w / 2, h / 2), thin=0.3, mean=mean, mean_strength=0.8, depth=0.6)
    if not only or "felt" in only:
        w, h = CELLS["felt"][2] / 640, CELLS["felt"][3] / 640
        ground = Mesh(np.array([[-w, -h, 0], [w, -h, 0], [w, h, 0], [-w, h, 0]], float), np.array([[0, 1, 2], [0, 2, 3]]), None, F._solid(0.1), np.tile([0.30, 0.245, 0.165, 1.0], (4, 1)))
        at.cell("felt", [ground] + scene(felt(1, w, h), at, mat, above=True), window=(-w / 2, -h / 2, w / 2, h / 2), thin=0.1, mean=(0.300, 0.282, 0.170), mean_strength=0.8, depth=0.8)
    leafier(at, [n for n, d in at.cells.items() if before.get(n) is not d])
    at.save()


if __name__ == "__main__":
    main(sys.argv[1:])
