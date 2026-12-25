"""leaves.py - leaves, blades, petals and flowers as real little models, for the photographs of atlas.py (and as curved cards for the meshes of the game).

A Leaf is a picture (atlas.Mat: colour of both sides, relief, light through, gloss, outline) with its true size. Leaf.mesh() bends it in 3D. A scene is a list of meshes in metres
in the frame of the card: x right, y up, z towards the eye. Every function takes a seed: same seed, same leaf.

    import atlas as A, leaves as L
    zel = L.leaf_set("zelkova", 6, seed=1, ppm=1870)       # 6 different leaves of SPECIES["zelkova"]; ppm = pixels per metre of the cell they are for
    old = L.leaf_set("zelkova", 3, seed=9, age=0.6, holes=3, chew=2, spots=8)             # damage: numbers per leaf, age 0-1 (yellow between the veins, brown tip)
    own = L.leaf_set("zelkova", 4, seed=2, length=0.03, top=(0.26, 0.30, 0.12))           # any field of a species can be changed
    m   = zel[0].mesh(fold=0.3, droop=0.5, wave=0.002)     # one blade, its foot at 0, 0, 0, tip to +y, upper side to +z
    sc  = L.twig(zel, length=0.45, spacing=0.028, seed=3)  # leaves in two rows on a bent twig with side twigs; arrangement = alternate, opposite, spiral, whorl
    sc  = L.clump(dok, stems=14, radius=0.10, height=0.25, seed=4)       # herb with upright leafy stems seen from the front (y = 0 is the ground)
    sc  = L.rosette(leaves, n=12, seed=5)                  # leaves round one point, seen from above; tilt it with atlas.moved(...)
    sc  = L.grass_tuft(blades, n=60, height=0.35, seed=6)
    kud = [L.trifoliate(leaflets, seed=i) for i in range(4)]             # a compound leaf is a list of meshes; twig, clump, rosette take it like a leaf
    pic = L.blade_strip(6, seed=7)                         # solid strip for blade geometry: at.strip("blade", rect, pic)
    iv  = L.scan_leaf("ivy", 0); L.scan_names()            # CC0 scans (src/*.npz, credits in CREDITS_PLANTS.md), the same kind of object
    sp  = L.scan_model("fern", 0)                          # whole scanned plants (MODELS); L.model_names()
    sc  = L.wall_patch(L.scan_set("ivy"), 0.8, 0.6, n=200) # climbers on a wall, leaves hanging over each other
    L.tone(leaf, mean=(0.20, 0.26, 0.11), spread=0.8)      # pulls any leaf, scanned or made, to a colour
    Flowers, petals, ears of grass, pine needles, juniper, fern fronds, litter: flowers.py
    Sixteen worked examples: atlas_demo.py. Dense enough for a card (coverage 40 % and more): repeat a set (leaf_set(...) * 3), one odd leaf among thirty, side=12 or more, spacing 0.014-0.02;
    trees in two flat ranks (zelkova, cherry): flat=0.94, jitter=0.09, depth=0.16; herbs: more leaves face the eye with light=(0, 0.6, 1), flat=0.7 and atlas.moved(sc, axis=(1, 0, 0), angle=0.35).

Colours are sRGB 0-1 albedo of August leaves (mean of the upper side about 0.18-0.24 / 0.24-0.32 / 0.08-0.14). Angles in radians, lengths in metres.
"""
import hashlib
import io
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from PIL import Image, ImageDraw  # noqa: E402
from scipy import ndimage as ndi  # noqa: E402

import atlas as A  # noqa: E402
from atlas import Mat, Mesh, flatten  # noqa: E402,F401

SRC = os.path.join(HERE, "src")
CACHE = os.environ.get("LEAF_CACHE", "/home/user/pw/work/atlas/cache")
VERSION = 2
GOLDEN = 2.399963


def rng_of(*key):
    """Random numbers that depend only on the key."""
    return np.random.default_rng(int.from_bytes(hashlib.sha256(repr(key).encode()).digest()[:8], "little"))


def unit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v) + 1e-12)


# ---------------------------------------------------------------- noise

def noise(rng, h, w, cell, cell_x=None):
    """Smooth noise, about -1..1, h x w pixels; cell = size of its spots in pixels (cell_x: another size across)."""
    cy, cx = max(cell, 1.0), max(cell_x or cell, 1.0)
    gh, gw = int(h / cy) + 4, int(w / cx) + 4
    g = rng.random((gh, gw)).astype(np.float32) * 2 - 1
    oy, ox = rng.random(2)
    im = Image.fromarray(g, "F").resize((w, h), Image.BICUBIC, box=(1 + ox * 0.9, 1 + oy * 0.9, 1 + ox * 0.9 + w / cx, 1 + oy * 0.9 + h / cy))
    return np.asarray(im)


def fbm(rng, h, w, cell, octaves=4, cell_x=None):
    out, a, s = np.zeros((h, w), np.float32), 1.0, 0.0
    for k in range(octaves):
        c = cell / 2 ** k
        if c < 1.5 and k:
            break
        out += a * noise(rng, h, w, c, cell_x / 2 ** k if cell_x else None)
        s += a
        a *= 0.55
    return out / s


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    t = np.asarray(t, np.float32)
    return a * (1 - t[..., None]) + np.asarray(b, np.float32) * t[..., None]


# ---------------------------------------------------------------- outlines (right half from the foot to the tip, x >= 0; then the left half back)

def half_simple(a=0.6, b=1.0, heart=0.0, tail=0.0, n=400):
    """Half outline of a simple leaf, length 1, greatest half width 1. a small = round foot, a = 1 wedge; b small = blunt tip, b > 1 drawn out; heart = depth of the bay at
    the stalk; tail = share of the length that is a thin drip tip."""
    s = np.linspace(0, 1, n)
    f = s ** a * (1 - s) ** b
    f /= f.max()
    if tail:
        k = np.clip((s - (1 - 2 * tail)) / (2 * tail), 0, 1)
        f = f * (1 - k) ** 0.75 + 0.10 * k * (1 - k) * (1 - s) / tail
    y = s.copy()
    if heart:
        y = s - heart * 1.9 * np.sin(np.pi * np.clip(s / 0.24, 0, 1)) ** 0.9 * (1 - 1.2 * s)
    return np.stack([f, y], 1)


def half_points(pts, n=400):
    """Half outline through given points (x, y) (Catmull-Rom)."""
    p = np.asarray(pts, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    m = max(2, n // (len(p) - 3))
    for i in range(1, len(p) - 2):
        t = np.linspace(0, 1, m, endpoint=False)[:, None]
        a, b, c, d = p[i - 1], p[i], p[i + 1], p[i + 2]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(p[-2][None])
    return np.vstack(out)


def teeth(half, n, depth, forward=0.6, kind="serrate", double=0.0, start=0.06, end=0.97, rng=None):
    """Adds n teeth to a half outline that is in metres; depth in metres. Returns (outline, tips of the teeth)."""
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(half, axis=0).T))]
    m = max(len(half), int(n * 16))
    s = np.linspace(0, d[-1], m)
    p = np.stack([np.interp(s, d, half[:, k]) for k in (0, 1)], 1)
    t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-12
    nrm = np.stack([t[:, 1], -t[:, 0]], 1)                          # outwards on the right side
    u = np.clip((s / d[-1] - start) / (end - start), 0, 1)
    if rng is not None:                                              # teeth of uneven width
        w = np.r_[0, np.cumsum(rng.uniform(0.75, 1.25, n))]
        k = np.interp(u, w / w[-1], np.arange(n + 1))
        amp = np.interp(k, np.arange(n + 1), rng.uniform(0.7, 1.2, n + 1))
    else:
        k, amp = u * n, 1.0
    q = np.where(u >= 1, 0, k - np.floor(k))
    pk = 0.80 if kind == "serrate" else 0.5
    if kind == "serrate":
        o = np.where(q < pk, (q / pk) ** 0.72, np.clip((1 - q) / (1 - pk), 0, 1) ** 0.8)
    else:
        o = np.abs(np.sin(np.pi * q)) ** 0.7
        forward = 0.0
    if double:
        q2 = k * 3 - np.floor(k * 3)
        o = o + double * np.where(q2 < pk, q2 / pk, np.clip((1 - q2) / (1 - pk), 0, 1)) * (u < 1)
    a = depth * amp * smooth(0, 0.06, u) * smooth(1.0, 0.90, u) * o
    out = p + nrm * a[:, None] + t * (a * forward)[:, None]
    tips = [i for i in range(1, m - 1) if q[i] <= pk < q[i + 1]] if kind == "serrate" else []
    return out, out[tips]


def outline_palmate(lobes, angles, length, spread, bay=0.45, foot=0.12, sharp=1.0, n=900):
    """Closed outline of a lobed leaf (ivy, maple, cucumber): lobes = lengths of the lobes, angles from the midrib, spread = half opening of a lobe (radians), bay = radius
    between the lobes as part of the length. Foot at 0, 0. Returns (outline, tips, axes)."""
    th = np.linspace(-math.pi, math.pi, n, endpoint=False)
    r = np.full(n, 0.0)
    for le, an, sp in zip(lobes, angles, spread):
        d = np.abs(np.angle(np.exp(1j * (th - an)))) / sp
        k = np.clip(1 - d, 0, 1)
        r = np.maximum(r, le * (bay + (1 - bay) * k ** (1 / sharp)) * smooth(0, 0.35, k))
    back = np.abs(np.abs(th) - math.pi)
    r = np.maximum(r, foot * np.clip(back / 0.7, 0, 1))
    r = ndi.gaussian_filter1d(r, n / 220, mode="wrap") * length
    p = np.stack([np.sin(th) * r, np.cos(th) * r], 1)
    tips = np.array([(math.sin(a) * le * length * 0.97, math.cos(a) * le * length * 0.97) for le, a in zip(lobes, angles)])
    return p, tips


# ---------------------------------------------------------------- species

_BASE = dict(
    shape="simple", a=0.6, b=1.0, heart=0.0, tail=0.0, points=None, length=0.06, length_sd=0.14, ratio=0.45, ratio_sd=0.08, skew=0.06,
    teeth=0, tooth=0.0, forward=0.6, tooth_kind="serrate", tooth_from=0.10, double=0.0, lobes=None,                 # tooth = depth in metres
    pairs=8, angle=0.85, arch=0.5, loop=True, to_teeth=False, basal=(), opposite=0.0, vein_from=0.05, vein_to=0.93, tert="net", tert_size=0.0035, net=0.0010, parallel=0,
    midrib=0.0011, sec=0.00045, vein_top=0.36, vein_under=0.9,                                     # widths in metres, how strongly veins show
    groove=0.00035, quilt=0.00030, ripple=0.00012, tert_relief=0.00010, net_relief=0.00003, rim=0.00020,       # relief in metres
    top=(0.205, 0.285, 0.115), vein=(0.42, 0.46, 0.23), under=(0.36, 0.42, 0.25), edge=None, edge_width=0.0006, mottle=0.10, halo=0.10,
    through=0.5, gloss=0.5, under_gloss=0.4, petiole=0.006, petiole_r=0.0007, petiole_col=(0.33, 0.36, 0.17),
    fold=(0.12, 0.40), droop=(0.1, 0.7), curl=(-0.15, 0.25), wave=(0.0004, 0.0016), wave_n=(1.5, 3.0), twist=0.20, sabre=0.12,
    age=0.12, holes=0.35, chew=0.25, spots=1.2, tip_dry=0.25, mines=0.0, stipple=0.0, dust=0.25, streaks=0.0,
    lay="alternate", spacing=0.03, stem_angle=0.95)


def _sp(**k):
    d = dict(_BASE)
    d.update(k)
    return d


HEART = [(0, 0), (0.16, -0.055), (0.42, -0.125), (0.72, -0.095), (0.94, 0.035), (1.0, 0.19), (0.92, 0.36), (0.70, 0.53), (0.42, 0.69), (0.185, 0.82), (0.06, 0.92), (0.012, 0.985), (0, 1)]
BROAD = [(0, 0), (0.30, -0.02), (0.66, 0.045), (0.92, 0.18), (1.0, 0.34), (0.90, 0.52), (0.66, 0.70), (0.38, 0.84), (0.14, 0.94), (0.03, 0.985), (0, 1)]
KEYAKI = [(0, 0), (0.34, 0.012), (0.70, 0.065), (0.93, 0.17), (1.0, 0.29), (0.94, 0.42), (0.78, 0.56), (0.55, 0.70), (0.32, 0.82), (0.14, 0.915), (0.04, 0.975), (0, 1)]
DRIP = [(0, 0), (0.10, 0.02), (0.42, 0.11), (0.78, 0.25), (0.97, 0.40), (1.0, 0.50), (0.90, 0.64), (0.64, 0.78), (0.32, 0.885), (0.125, 0.945), (0.045, 0.98), (0, 1)]          # wedge foot, drawn-out tip
FEATHER = [(0, 0), (0.045, 0.09), (0.085, 0.20), (0.28, 0.315), (0.52, 0.375), (0.80, 0.50), (0.80, 0.50), (0.60, 0.505), (0.40, 0.485), (0.15, 0.43), (0.15, 0.43), (0.42, 0.555), (0.72, 0.630), (1.0, 0.785),
           (1.0, 0.785), (0.74, 0.760), (0.48, 0.715), (0.17, 0.635), (0.17, 0.635), (0.34, 0.735), (0.58, 0.865), (0.58, 0.865), (0.38, 0.850), (0.23, 0.845), (0.30, 0.930), (0.30, 0.930), (0.14, 0.940), (0, 1)]   # yomogi: lobes that point forwards
SPECIES = {
    # trees
    "zelkova": _sp(points=KEYAKI, length=0.060, ratio=0.43, teeth=10, tooth=0.0021, tooth_from=0.14, forward=1.15, vein_top=0.24, pairs=10, angle=0.80, arch=0.25, loop=False, to_teeth=True, tert="ladder",
                   midrib=0.0009, quilt=0.00042, top=(0.200, 0.270, 0.120), gloss=0.34, petiole=0.004, spacing=0.022, stipple=0.2),                                             # keyaki
    "camphor": _sp(points=DRIP, length=0.088, ratio=0.44, dust=0.06, mottle=0.05, chew=0.12, vein_top=0.28, pairs=3, angle=0.75, arch=0.7, basal=(0.55,), vein_from=0.30, tert_size=0.0045, quilt=0.00016, groove=0.00035, ripple=0.00012,
                   top=(0.200, 0.300, 0.095), vein=(0.44, 0.50, 0.20), under=(0.40, 0.47, 0.34), gloss=0.85, petiole=0.022, petiole_col=(0.42, 0.38, 0.17), wave=(0.0012, 0.0030), wave_n=(2, 4),
                   lay="spiral", spacing=0.016, through=0.42, age=0.06),                                                                                                            # kusunoki
    "cherry": _sp(a=0.75, b=0.85, tail=0.09, length=0.095, ratio=0.55, teeth=34, tooth=0.0014, forward=1.1, double=0.5, pairs=9, angle=0.85, arch=0.55, tert="ladder", quilt=0.00040, midrib=0.0014,
                  top=(0.195, 0.265, 0.110), gloss=0.45, petiole=0.022, petiole_col=(0.45, 0.24, 0.16), spacing=0.030, holes=1.2, spots=3, stipple=0.4, age=0.22),                       # somei-yoshino
    "dogwood": _sp(a=0.55, b=0.85, tail=0.06, length=0.095, ratio=0.58, pairs=6, angle=0.95, arch=0.95, vein_from=0.06, vein_to=0.66, tert="ladder", tert_size=0.004, quilt=0.00055, groove=0.0005, top=(0.215, 0.285, 0.130),
                   under=(0.42, 0.47, 0.34), gloss=0.42, petiole=0.012, lay="opposite", spacing=0.045, tip_dry=0.6, age=0.18, wave=(0.001, 0.003)),                                 # hanamizuki
    "crape_myrtle": _sp(a=0.55, b=0.45, length=0.050, ratio=0.56, pairs=7, angle=0.95, arch=0.6, quilt=0.00022, top=(0.200, 0.275, 0.110), gloss=0.55, petiole=0.0015, lay="opposite", spacing=0.022,
                        petiole_col=(0.42, 0.27, 0.16)),                                                                                                                                # sarusuberi
    "ginkgo": _sp(shape="fan", length=0.050, ratio=1.45, ratio_sd=0.10, parallel=34, vein_top=0.8, ripple=0.00016, midrib=0.0002, quilt=0.0, groove=0.0, top=(0.240, 0.320, 0.120), gloss=0.36, petiole=0.045, petiole_r=0.0008,
                  petiole_col=(0.38, 0.42, 0.18), wave=(0.002, 0.004), wave_n=(1, 2), lay="spiral", spacing=0.010, spots=0.4, holes=0.1, fold=(0.0, 0.2)),
    "willow": _sp(a=0.7, b=1.25, length=0.110, ratio=0.125, teeth=46, tooth=0.0004, pairs=18, angle=0.75, arch=0.7, midrib=0.0009, sec=0.0002, quilt=0.00010, top=(0.225, 0.300, 0.120),
                  under=(0.40, 0.46, 0.36), gloss=0.5, petiole=0.006, spacing=0.020, droop=(0.1, 0.5), sabre=0.35, twist=0.5),                                                        # shidare-yanagi
    "maple": _sp(shape="palmate", length=0.055, ratio=1.0, lobes=dict(lobes=(0.55, 0.85, 1.0, 0.85, 0.55, 0.30, 0.30), angles=(-1.5, -0.78, 0, 0.78, 1.5, 2.3, -2.3), spread=(0.30, 0.34, 0.36, 0.34, 0.30, 0.28, 0.28),
                 bay=0.38, sharp=1.05), teeth=60, tooth=0.0010, double=0.4, pairs=6, angle=0.75, top=(0.215, 0.290, 0.110), gloss=0.35, petiole=0.030, petiole_col=(0.45, 0.27, 0.15), lay="opposite"),    # iroha-momiji
    "bamboo": _sp(a=0.35, b=1.15, length=0.080, ratio=0.125, parallel=9, pairs=0, midrib=0.0006, quilt=0.0, ripple=0.00008, top=(0.225, 0.295, 0.110), gloss=0.42, petiole=0.002, petiole_r=0.0005,
                  tip_dry=0.8, droop=(0.2, 0.9), spacing=0.018, twist=0.5),
    "photinia": _sp(a=0.75, b=0.70, tail=0.05, length=0.085, ratio=0.42, teeth=46, tooth=0.0006, pairs=11, angle=0.95, arch=0.5, quilt=0.00018, top=(0.180, 0.260, 0.090), gloss=0.85, petiole=0.012,
                    through=0.36, lay="spiral", spacing=0.012, holes=0.2),                                                                                                               # kaname-mochi / red robin
    "azalea": _sp(a=0.85, b=0.75, length=0.030, ratio=0.40, pairs=4, angle=0.9, quilt=0.00020, sec=0.0003, midrib=0.0006, top=(0.190, 0.255, 0.105), gloss=0.40, petiole=0.002, lay="spiral", spacing=0.005,
                  stipple=0.8, through=0.42),                                                                                                                                               # tsutsuji (lace bug stipple)
    "box": _sp(a=0.7, b=0.5, length=0.016, ratio=0.52, pairs=5, angle=1.0, sec=0.00015, midrib=0.0005, quilt=0.00006, teeth=8, tooth=0.0004, tooth_kind="crenate", top=(0.170, 0.245, 0.085), gloss=0.8,
               petiole=0.001, petiole_r=0.0004, lay="spiral", spacing=0.004, through=0.34, holes=0, spots=0.2),                                                                                  # inutsuge
    "aoki": _sp(a=0.75, b=0.85, tail=0.05, length=0.150, ratio=0.40, teeth=9, tooth=0.0022, pairs=8, angle=0.8, arch=0.8, quilt=0.00025, midrib=0.0020, top=(0.170, 0.260, 0.085), gloss=0.9, petiole=0.025,
                petiole_r=0.0015, lay="opposite", spacing=0.05, through=0.34),
    "nandina": _sp(a=0.8, b=1.0, tail=0.06, length=0.050, ratio=0.32, pairs=6, angle=0.8, quilt=0.00010, midrib=0.0006, sec=0.0002, top=(0.190, 0.265, 0.100), gloss=0.6, petiole=0.001, through=0.42),     # leaflet
    "hydrangea": _sp(a=0.55, b=0.75, tail=0.08, length=0.135, ratio=0.66, teeth=26, tooth=0.0030, pairs=8, angle=0.9, arch=0.5, tert="ladder", quilt=0.00060, midrib=0.0022, sec=0.0008, top=(0.195, 0.275, 0.105),
                     gloss=0.5, petiole=0.025, petiole_r=0.0018, lay="opposite", spacing=0.06, age=0.2, tip_dry=0.5),
    "oak": _sp(a=0.85, b=0.95, tail=0.08, length=0.100, ratio=0.36, teeth=14, tooth=0.0012, forward=1.5, pairs=13, angle=0.75, arch=0.25, loop=False, to_teeth=True, tert="ladder", quilt=0.00030,
               top=(0.195, 0.265, 0.105), gloss=0.55, petiole=0.018, spacing=0.02),                                                                                                            # kunugi, shirakashi
    # climbers and herbs
    "ivy": _sp(shape="palmate", length=0.055, ratio=1.0, lobes=dict(lobes=(0.62, 0.80, 1.0, 0.80, 0.62), angles=(-1.75, -0.85, 0, 0.85, 1.75), spread=(0.62, 0.62, 0.55, 0.62, 0.62), bay=0.62, sharp=1.1, foot=0.06),
               pairs=3, angle=0.8, sec=0.0004, midrib=0.0009, quilt=0.00012, top=(0.150, 0.235, 0.095), vein=(0.42, 0.50, 0.30), vein_top=0.75, gloss=0.75, petiole=0.045, through=0.36, spacing=0.035, age=0.08),
    "kudzu": _sp(points=BROAD,  length=0.125, ratio=0.86, ratio_sd=0.10, pairs=6, angle=0.95, arch=0.45, tert="ladder", tert_size=0.0045, quilt=0.00075, groove=0.0006, midrib=0.0016, sec=0.0008,
                 top=(0.225, 0.300, 0.120), vein=(0.44, 0.48, 0.24), under=(0.40, 0.46, 0.33), gloss=0.32, petiole=0.006, petiole_r=0.0013, wave=(0.002, 0.005), droop=(0.2, 0.9), holes=1.0, chew=0.6, spots=3),   # leaflet
    "dokudami": _sp(points=HEART,  length=0.058, ratio=0.88, basal=(0.35, 0.85, 1.5), pairs=2, angle=0.7, arch=0.9, vein_from=0.25, vein_to=0.6, quilt=0.00030, tert_size=0.004,
                    top=(0.205, 0.285, 0.115), vein=(0.37, 0.41, 0.20), edge=(0.42, 0.13, 0.12), edge_width=0.0008, under=(0.36, 0.33, 0.24), gloss=0.42, petiole=0.030, petiole_r=0.0010,
                    petiole_col=(0.42, 0.20, 0.16), spacing=0.035, holes=0.5, wave=(0.001, 0.003)),
    "mugwort": _sp(shape="pinnatifid", points=FEATHER, length=0.080, ratio=0.80, teeth=13, tooth=0.0018, tooth_from=0.22, pairs=3, angle=0.78, arch=0.15, vein_from=0.16, vein_to=0.62, loop=False,
                   top=(0.225, 0.300, 0.155), under=(0.50, 0.53, 0.46), gloss=0.25, petiole=0.012, spacing=0.022, lay="spiral", quilt=0.0002),                                                          # yomogi
    "plantain": _sp(a=0.55, b=0.55, length=0.090, ratio=0.58, basal=(0.30, 0.62), pairs=2, arch=1.4, vein_from=0.3, vein_to=0.6, quilt=0.0006, groove=0.0006, teeth=6, tooth=0.0012, tooth_kind="crenate",
                    top=(0.225, 0.300, 0.130), gloss=0.35, petiole=0.050, petiole_r=0.0020, wave=(0.002, 0.005), holes=1.5),                                                                           # oobako
    "clover": _sp(a=0.8, b=0.30, length=0.018, ratio=0.80, pairs=10, angle=0.8, arch=0.3, teeth=24, tooth=0.0002, sec=0.0002, midrib=0.0004, quilt=0.0001, mark="chevron", top=(0.195, 0.285, 0.115),
                  gloss=0.3, petiole=0.0008, petiole_r=0.0004),                                                                                                                                      # leaflet
    "commelina": _sp(a=0.38, b=0.90, length=0.060, ratio=0.32, parallel=9, pairs=0, midrib=0.0007, ripple=0.00015, top=(0.215, 0.305, 0.120), gloss=0.42, petiole=0.001, spacing=0.035, quilt=0.0),
    "lance": _sp(a=0.85, b=0.85, length=0.085, ratio=0.18, pairs=9, angle=0.7, arch=0.9, quilt=0.0002, midrib=0.0009, sec=0.0003, teeth=9, tooth=0.0006, top=(0.205, 0.280, 0.125), gloss=0.3, petiole=0.002,
                 lay="spiral", spacing=0.012),                                                                                                                                                          # goldenrod, fleabane
    "pokeweed": _sp(a=0.7, b=0.75, tail=0.04, length=0.170, ratio=0.42, pairs=10, angle=0.95, arch=0.5, quilt=0.0005, midrib=0.0024, sec=0.0009, top=(0.220, 0.310, 0.120), gloss=0.42, petiole=0.030, petiole_r=0.002,
                    petiole_col=(0.50, 0.16, 0.24), lay="spiral", spacing=0.045, wave=(0.002, 0.005)),
    "skunkvine": _sp(a=0.42, b=1.05, heart=0.10, tail=0.06, length=0.070, ratio=0.55, pairs=5, angle=0.85, arch=0.9, quilt=0.00035, top=(0.205, 0.285, 0.120), gloss=0.35, petiole=0.025, lay="opposite", spacing=0.07),     # hekusokazura
    "snakegourd": _sp(shape="palmate", length=0.090, ratio=1.0, lobes=dict(lobes=(0.70, 0.90, 1.0, 0.90, 0.70), angles=(-1.7, -0.8, 0, 0.8, 1.7), spread=(0.75, 0.62, 0.60, 0.62, 0.75), bay=0.66, sharp=0.9, foot=0.10),
                      teeth=44, tooth=0.0016, pairs=4, angle=0.8, quilt=0.0005, top=(0.195, 0.275, 0.125), gloss=0.2, petiole=0.05, spacing=0.09),                                                          # karasuuri, cucumber
    "goya": _sp(shape="palmate", length=0.065, ratio=1.0, lobes=dict(lobes=(0.62, 0.92, 1.0, 0.92, 0.62), angles=(-1.65, -0.80, 0, 0.80, 1.65), spread=(0.36, 0.36, 0.38, 0.36, 0.36), bay=0.34, sharp=0.75, foot=0.05),
                teeth=30, tooth=0.0022, pairs=4, angle=0.75, quilt=0.0003, top=(0.210, 0.305, 0.115), gloss=0.35, petiole=0.045, spacing=0.07),
    "morning_glory": _sp(shape="palmate", length=0.085, ratio=1.0, lobes=dict(lobes=(0.72, 1.0, 0.72), angles=(-1.05, 0, 1.05), spread=(0.80, 0.52, 0.80), bay=0.52, sharp=0.9, foot=0.30), pairs=4, angle=0.8,
                         quilt=0.00045, top=(0.205, 0.295, 0.115), gloss=0.28, petiole=0.05, spacing=0.08, holes=0.8),                                                                                         # asagao
    # garden
    "sunflower": _sp(a=0.42, b=0.85, heart=0.08, length=0.200, ratio=0.80, teeth=22, tooth=0.004, basal=(0.65,), pairs=6, vein_from=0.18, angle=0.75, arch=0.5, tert="ladder", tert_size=0.007, quilt=0.0011,
                     groove=0.0009, midrib=0.0030, sec=0.0014, top=(0.210, 0.285, 0.115), gloss=0.25, petiole=0.08, petiole_r=0.003, spacing=0.10, lay="spiral", age=0.25, tip_dry=0.6),
    "hibiscus": _sp(a=0.45, b=0.90, tail=0.04, length=0.090, ratio=0.72, teeth=12, tooth=0.0035, basal=(0.6,), pairs=4, vein_from=0.2, quilt=0.0004, top=(0.185, 0.280, 0.095), gloss=0.6, petiole=0.03, spacing=0.035),
    "four_oclock": _sp(a=0.42, b=1.0, heart=0.06, tail=0.05, length=0.070, ratio=0.56, pairs=6, angle=0.95, arch=0.6, quilt=0.0002, top=(0.195, 0.290, 0.110), gloss=0.45, petiole=0.02, lay="opposite", spacing=0.05),      # oshiroibana
    "salvia": _sp(a=0.5, b=0.85, heart=0.02, length=0.055, ratio=0.62, teeth=17, tooth=0.0012, tooth_kind="crenate", pairs=6, quilt=0.0005, top=(0.190, 0.270, 0.100), gloss=0.4, petiole=0.018, lay="opposite", spacing=0.045),
    "vinca": _sp(a=0.75, b=0.40, length=0.050, ratio=0.44, pairs=8, angle=1.1, arch=0.4, quilt=0.00015, vein_top=0.8, top=(0.175, 0.275, 0.095), gloss=0.7, petiole=0.004, lay="opposite", spacing=0.025),                    # nichinichisou
    "zinnia": _sp(a=0.4, b=0.85, heart=0.03, length=0.065, ratio=0.45, basal=(0.45,), pairs=3, arch=1.0, quilt=0.0003, top=(0.205, 0.285, 0.115), gloss=0.25, petiole=0.0, lay="opposite", spacing=0.05),
    "cockscomb": _sp(a=0.7, b=0.95, tail=0.05, length=0.100, ratio=0.30, pairs=10, quilt=0.0003, top=(0.215, 0.290, 0.110), gloss=0.4, petiole=0.015, lay="spiral", spacing=0.022),
    "marigold": _sp(a=0.8, b=0.9, length=0.024, ratio=0.26, teeth=10, tooth=0.0009, pairs=8, angle=0.7, sec=0.0002, midrib=0.0005, quilt=0.0001, top=(0.175, 0.255, 0.095), gloss=0.35, petiole=0.001, petiole_r=0.0003,
                    fold=(0.1, 0.4)),                                                                                                                                                                             # leaflet
    "tomato": _sp(a=0.55, b=0.85, length=0.055, ratio=0.52, teeth=5, tooth=0.0060, double=0.25, forward=0.8, pairs=5, quilt=0.0006, top=(0.195, 0.270, 0.105), gloss=0.35, petiole=0.006),                               # leaflet
    "eggplant": _sp(a=0.55, b=0.65, length=0.160, ratio=0.62, teeth=4, tooth=0.0060, tooth_kind="crenate", pairs=6, angle=0.9, quilt=0.0008, midrib=0.0026, sec=0.0010, vein=(0.36, 0.28, 0.30),
                    top=(0.190, 0.265, 0.125), gloss=0.3, petiole=0.05, petiole_r=0.0025, petiole_col=(0.26, 0.17, 0.24), lay="spiral", spacing=0.05),
    "taro": _sp(a=0.45, b=0.85, heart=0.22, length=0.380, ratio=0.80, basal=(1.0, 2.2), pairs=5, vein_from=0.12, angle=0.9, quilt=0.0014, midrib=0.004, sec=0.002, net=0.002, tert_size=0.010, top=(0.215, 0.305, 0.145),
                gloss=0.35, petiole=0.5, petiole_r=0.006, wave=(0.006, 0.014)),
    # grasses: the outline of a blade; parallel veins
    "grass": _sp(shape="blade", length=0.28, length_sd=0.25, ratio=0.017, parallel=7, pairs=0, midrib=0.0006, ripple=0.00007, quilt=0.0, top=(0.215, 0.295, 0.110), under=(0.25, 0.33, 0.16), gloss=0.38, petiole=0.0,
                 fold=(0.2, 0.7), droop=(0.4, 1.8), sabre=0.15, twist=0.8, tip_dry=1.0, holes=0, chew=0.3, spots=2, wave=(0, 0.0002), streaks=1.0),
    "miscanthus": _sp(shape="blade", length=0.70, length_sd=0.2, ratio=0.018, parallel=11, pairs=0, midrib=0.0024, vein_top=1.0, vein=(0.60, 0.62, 0.46), ripple=0.00012, quilt=0.0, top=(0.215, 0.285, 0.125),
                      under=(0.29, 0.36, 0.20), gloss=0.35, petiole=0.0, fold=(0.2, 0.6), droop=(0.5, 2.2), sabre=0.1, twist=0.7, tip_dry=1.0, holes=0, chew=0.2, spots=3, wave=(0, 0.0004), streaks=1.0),                      # susuki
    "foxtail": _sp(shape="blade", length=0.17, length_sd=0.2, ratio=0.062, parallel=9, pairs=0, midrib=0.0009, vein_top=0.6, ripple=0.00010, quilt=0.0, top=(0.215, 0.300, 0.115), under=(0.26, 0.34, 0.17),
                   gloss=0.36, petiole=0.0, fold=(0.1, 0.5), droop=(0.5, 1.7), sabre=0.15, twist=0.8, tip_dry=0.8, holes=0, chew=0.4, spots=2, wave=(0.0003, 0.0012), wave_n=(2, 5), streaks=1.0, spacing=0.07, stem_angle=0.6),   # also mehishiba
    "straw": _sp(shape="blade", length=0.26, length_sd=0.25, ratio=0.014, parallel=6, pairs=0, midrib=0.0005, ripple=0.00012, quilt=0.0, top=(0.46, 0.38, 0.22), under=(0.48, 0.41, 0.26), vein=(0.55, 0.47, 0.30),
                 gloss=0.2, petiole=0.0, fold=(0.4, 1.0), droop=(0.6, 2.6), twist=2.0, tip_dry=0.2, holes=0, chew=0, spots=4, wave=(0.0002, 0.0008), through=0.4, streaks=1.4, age=0.0),
}


# ---------------------------------------------------------------- the picture of a leaf

class Leaf:
    """mat: pictures; box: x0, y0, x1, y1 of the picture in metres (foot of the blade at 0, 0, tip to +y); rows: (y, left, right) of the outline; sp: the species fields."""

    def __init__(self, mat, box, rows, sp, name=""):
        self.mat, self.box, self.rows, self.sp, self.name = mat, tuple(box), np.asarray(rows, np.float32), sp, name

    @property
    def length(self):
        return float(self.rows[-1, 0])

    @property
    def width(self):
        return float((self.rows[:, 2] - self.rows[:, 1]).max())

    def grid(self, nu=4, nv=8):
        """Points x, y (nv + 1, nu + 1) that hug the outline, and their UVs in the picture of the leaf."""
        x0, y0, x1, y1 = self.box
        ys = np.linspace(self.rows[0, 0], self.rows[-1, 0], nv + 1)
        r = self.rows
        lo, hi = np.empty(nv + 1), np.empty(nv + 1)
        st = (ys[1] - ys[0]) * 0.55
        for j, y in enumerate(ys):                                   # widest place near the row, so that no lobe is cut off
            k = (r[:, 0] >= y - st) & (r[:, 0] <= y + st)
            k = k if k.any() else np.abs(r[:, 0] - y) == np.abs(r[:, 0] - y).min()
            lo[j], hi[j] = r[k, 1].min(), r[k, 2].max()
        m = 0.02 * self.width
        lo, hi = np.maximum(np.minimum(lo - m, -1e-5), x0), np.minimum(np.maximum(hi + m, 1e-5), x1)
        s = np.linspace(-1, 1, nu + 1)
        X = np.where(s < 0, -s * lo[:, None], s * hi[:, None])
        Y = np.repeat(ys[:, None], nu + 1, 1)
        return X, Y, (X - x0) / (x1 - x0), (Y - y0) / (y1 - y0)

    def mesh(self, nu=4, nv=8, scale=1.0, fold=None, droop=None, curl=None, wave=None, wave_n=None, twist=None, sabre=None, seed=None, mirror=None, tint=(1, 1, 1), through=1.0, phase=None):
        """The blade as a bent sheet. What is None is drawn from the range of the species with `seed`. fold = angle of each half upwards, droop = total bend of the tip down,
        curl = edges down (> 0), wave = height of the wavy margin (m), twist = turn of the tip, sabre = bend in the plane."""
        g = rng_of("mesh", self.name, seed)
        sp = self.sp

        def pick(v, key, sym=False):
            u = g.random()
            if v is not None:
                return v
            r = sp[key]
            return (u * 2 - 1) * r if sym else r[0] + (r[1] - r[0]) * u
        fold, droop, curl, wave, wave_n = pick(fold, "fold"), pick(droop, "droop"), pick(curl, "curl"), pick(wave, "wave"), pick(wave_n, "wave_n")
        twist, sabre = pick(twist, "twist", True), pick(sabre, "sabre", True)
        ph = g.random(2) * 6.283 if phase is None else phase
        mirror = g.random() < 0.5 if mirror is None else mirror
        X, Y, U, V = self.grid(nu, nv)
        if mirror:
            X, U = -X[:, ::-1], U[:, ::-1]
        P = bend(X, Y, self.length, self.width / 2, fold, droop, curl, wave, wave_n, twist, sabre, ph) * scale
        i = np.arange(nv)[:, None] * (nu + 1) + np.arange(nu)[None]
        i = i.reshape(-1)
        a, b, c, d = i, i + 1, i + nu + 2, i + nu + 1
        F = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
        return Mesh(P.reshape(-1, 3), F, np.stack([U, V], -1).reshape(-1, 2), self.mat, (*tint, through))


def bend(X, Y, length, half, fold=0.2, droop=0.4, curl=0.0, wave=0.0, wave_n=2.0, twist=0.0, sabre=0.0, phase=(0.0, 1.5), droop_from=0.0):
    """Bends flat points (metres, foot at 0, 0, tip at +y) like a leaf: returns (..., 3) with +z = upper side. Also for the vertices of a card in a mesh generator."""
    X, Y = np.asarray(X, float), np.asarray(Y, float)
    L, hw = max(length, 1e-6), max(half, 1e-6)
    s = np.abs(X) / hw
    x = np.sign(X) * np.abs(X) * math.cos(fold)
    z = np.abs(X) * math.sin(fold) - curl * hw * 0.5 * s * s
    t = np.clip(Y / L, -1.5, 1.2)
    z = z + wave * np.sin(6.283 * wave_n * t + np.where(X > 0, phase[0], phase[1])) * np.clip(s, 0, 1) ** 1.6 * smooth(-0.05, 0.2, t)
    tw = twist * np.clip(t, 0, 1.2) ** 1.3
    x, z = x * np.cos(tw) + z * np.sin(tw), -x * np.sin(tw) + z * np.cos(tw)
    k = np.linspace(-1.5, 1.2, 271)                                    # the bend along the length: angle grows towards the tip
    q = np.clip((k - droop_from) / (1 - droop_from), 0, 1.3)
    th = droop * q ** 1.5
    ph = sabre * np.clip(k, 0, 1.3)
    dk = (k[1] - k[0]) * L
    cy, cz, cx = np.cumsum(np.cos(th)) * dk, np.cumsum(-np.sin(th)) * dk, np.cumsum(np.sin(ph) * np.cos(th)) * dk
    i0 = np.argmin(np.abs(k))
    cy, cz, cx = cy - cy[i0], cz - cz[i0], cx - cx[i0]
    a, b = np.interp(t, k, th), np.interp(t, k, ph)
    py, pz, px = np.interp(t, k, cy), np.interp(t, k, cz), np.interp(t, k, cx)
    return np.stack([px + x * np.cos(b) + z * 0, py + z * np.sin(a) - x * np.sin(b), pz + z * np.cos(a)], -1)


def _polygon_mask(poly, box, h, w):
    k = 2
    x0, y0, x1, y1 = box
    p = np.stack([(poly[:, 0] - x0) / (x1 - x0) * w * k, (y1 - poly[:, 1]) / (y1 - y0) * h * k], 1)
    im = Image.new("L", (w * k, h * k))
    ImageDraw.Draw(im).polygon([tuple(q) for q in p], fill=255)
    return np.asarray(im) > 127


class _Field:
    """The outline as a distance field in metres (positive inside)."""

    def __init__(self, poly, box, h, w):
        self.box, self.h, self.w = box, h, w
        self.px = (box[3] - box[1]) / h
        m = _polygon_mask(poly, box, h, w)
        d = ndi.distance_transform_edt(m) - ndi.distance_transform_edt(~m)
        self.d = (d[0::2, 0::2] + d[1::2, 0::2] + d[0::2, 1::2] + d[1::2, 1::2]).astype(np.float32) * 0.125 * self.px
        gy, gx = np.gradient(ndi.gaussian_filter(self.d, 1.5))
        self.gx, self.gy = gx / self.px, -gy / self.px

    def ij(self, p):
        x = (p[:, 0] - self.box[0]) / self.px
        y = (self.box[3] - p[:, 1]) / self.px
        return np.clip(y.astype(int), 0, self.h - 1), np.clip(x.astype(int), 0, self.w - 1)

    def at(self, p):
        i, j = self.ij(p)
        return self.d[i, j], np.stack([self.gx[i, j], self.gy[i, j]], 1)


def _march(field, p, d, curv, loop, stop, axis=(0, 1), reach=0.1, steps=260):
    """Grows veins from points p in directions d; curv = turn per metre towards the axis (sign = side) until the vein runs along with it; loop: within this distance of the
    margin they bow and follow it instead of ending in it. Returns polylines."""
    ds = max(field.px * 2.0, reach / 220)
    p, d = p.astype(float).copy(), d.astype(float).copy()
    n = len(p)
    path, alive = [p.copy()], np.ones(n, bool)
    end = np.full(n, steps)
    ax = np.asarray(axis, float)
    for k in range(steps):
        dist, g = field.at(p)
        gone = alive & (dist < stop) & (k > 3)
        end[gone] = k
        alive &= ~gone
        if not alive.any():
            break
        a = curv * ds * np.clip((np.arccos(np.clip(d @ ax, -1, 1)) - 0.16) * 3, 0, 1)
        d = np.stack([d[:, 0] * np.cos(a) - d[:, 1] * np.sin(a), d[:, 0] * np.sin(a) + d[:, 1] * np.cos(a)], 1)
        if loop is not None:                                                  # near the margin only the part of the way along it is left
            k_ = np.clip(1.15 - dist / loop, 0, 1)
            out = -(d * g).sum(1) / (np.linalg.norm(g, axis=1) + 1e-9)
            d = d + g * (np.clip(out, 0, 1) * k_ * k_)[:, None] * 0.6
            d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
        p = np.where(alive[:, None], p + d * ds, p)
        path.append(p.copy())
    path = np.array(path)
    return [path[:max(3, end[i] + 1), i] for i in range(n)]


def _join(ls, eps, frac=0.35):
    """Veins of one side from the foot to the tip: each ends where it meets the next one."""
    out = []
    for i, q in enumerate(ls):
        m = len(q)
        for o in ls[i + 1:i + 3]:
            d = np.sqrt(((q[:, None] - o[None, ::2]) ** 2).sum(2)).min(1)
            k = np.flatnonzero((d < eps) & (np.arange(len(q)) > len(q) * 0.08))
            if len(k):
                m = min(m, k[0] + 1)
        out.append(q[:max(m, 4)])
    return out


def _lines(field, polys, widths):
    """Distance in metres to the nearest of the polylines and the width there. widths = (foot, end) per line."""
    im = Image.new("F", (field.w, field.h), 0.0)
    dr = ImageDraw.Draw(im)
    for p, (a, b) in zip(polys, widths):
        q = np.stack([(p[:, 0] - field.box[0]) / field.px, (field.box[3] - p[:, 1]) / field.px], 1)
        m = max(1, len(q) // 12)
        for i in range(0, len(q) - 1, m):
            t = i / max(1, len(q) - 1)
            dr.line([tuple(v) for v in q[i:i + m + 1]], fill=float(a + (b - a) * t), width=1)
    v = np.asarray(im)
    if not (v > 0).any():
        return np.full((field.h, field.w), 1.0, np.float32), np.zeros((field.h, field.w), np.float32)
    d, (iy, ix) = ndi.distance_transform_edt(v <= 0, return_indices=True)
    return d.astype(np.float32) * field.px, v[iy, ix]


def _net(rng, h, w, cell):
    """Fine meshwork: (lines 0-1, one random number per mesh)."""
    cell = max(cell, 3.0)
    gh, gw = int(h / cell) + 2, int(w / cell) + 2
    y = ((np.arange(gh)[:, None] + rng.random((gh, gw))) * cell).astype(int).reshape(-1)
    x = ((np.arange(gw)[None] + rng.random((gh, gw))) * cell).astype(int).reshape(-1)
    k = (y < h) & (x < w)
    y, x = y[k], x[k]
    s = np.zeros((h, w), np.int32)
    s[y, x] = np.arange(1, len(y) + 1)
    iy, ix = ndi.distance_transform_edt(s == 0, return_distances=False, return_indices=True)
    lab = s[iy, ix]
    e = np.zeros((h, w), np.float32)
    e[:, 1:] += lab[:, 1:] != lab[:, :-1]
    e[1:] += lab[1:] != lab[:-1]
    return np.minimum(ndi.gaussian_filter(np.minimum(e, 1), 0.6) * 1.6, 1), rng.random(len(y) + 1).astype(np.float32)[lab]


def _blobs(rng, field, pts, radii, wob=0.35):
    """Distance in metres to the edge of rough round spots (negative inside)."""
    h, w = field.h, field.w
    out = np.full((h, w), 1.0, np.float32)
    n = fbm(rng, h, w, max(4, float(np.mean(radii)) / field.px * 1.2), 3) if len(pts) else None
    yy = field.box[3] - (np.arange(h) + 0.5) * field.px
    xx = field.box[0] + (np.arange(w) + 0.5) * field.px
    for (x, y), r in zip(pts, radii):
        R = r * 5 + 0.003
        i0, i1 = np.searchsorted(-yy, -(y + R)), np.searchsorted(-yy, -(y - R))
        j0, j1 = np.searchsorted(xx, x - R), np.searchsorted(xx, x + R)
        if i1 <= i0 or j1 <= j0:
            continue
        a = rng.uniform(0, 3.14)
        dx, dy = xx[j0:j1][None] - x, yy[i0:i1][:, None] - y
        u, v = dx * math.cos(a) + dy * math.sin(a), -dx * math.sin(a) + dy * math.cos(a)
        d = np.sqrt(u * u + (v * rng.uniform(1.0, 1.6)) ** 2) - r * (1 + wob * n[i0:i1, j0:j1])
        out[i0:i1, j0:j1] = np.minimum(out[i0:i1, j0:j1], d)
    return out


BROWN, STRAW, YELLOW = np.array([0.34, 0.235, 0.130]), np.array([0.50, 0.41, 0.24]), np.array([0.47, 0.44, 0.13])


def _build(sp, seed, ppm, name):
    rng = rng_of("leaf", name, seed)
    Lm = sp["length"] * float(np.clip(rng.normal(1, sp["length_sd"]), 0.55, 1.5))
    W = Lm * sp["ratio"] * float(np.clip(rng.normal(1, sp["ratio_sd"]), 0.7, 1.35))
    kind = sp["shape"]
    tips = np.zeros((0, 2))
    axes = None
    tdep = sp["tooth"] * Lm / sp["length"]
    # ---- outline
    if kind in ("simple", "blade", "pinnatifid"):
        half = []
        for side in (1, -1):
            if kind == "blade":
                s = np.linspace(0, 1, 300)
                f = np.minimum(1, (0.75 + 0.9 * s)) * np.clip(1 - s, 0, 1) ** 0.42 * (1 - 0.35 * s)
                h = np.stack([f / f.max(), s], 1)
            else:
                pt = sp["points"]
                if kind == "pinnatifid" and pt is not None:                        # no two lobes alike; a doubled point is a sharp corner
                    pt = np.asarray(pt, float)
                    d = rng.normal(0, 1, pt.shape) * [0.05, 0.016] * (pt[:, :1] > 0.1)
                    d[1:][(pt[1:] == pt[:-1]).all(1)] = d[:-1][(pt[1:] == pt[:-1]).all(1)]
                    pt = pt + d
                h = half_points(pt) if pt is not None else half_simple(sp["a"] * rng.uniform(0.92, 1.08), sp["b"] * rng.uniform(0.92, 1.08), sp["heart"], sp["tail"])
            h = h * np.array([W / 2 * (1 + side * rng.uniform(0, sp["skew"])), Lm])
            if kind == "pinnatifid" and sp["points"] is None:
                lb = sp["lobes"]
                k = np.linspace(0, 1, len(h))
                u = np.clip((k - 0.10) / 0.72, 0, 1) * lb["pairs"]
                q = u - np.floor(u)
                cut = np.where((u > 0) & (u < lb["pairs"]), lb["depth"] * np.clip(np.abs(q * 2 - 1) * 1.7 - 0.75, 0, 1) ** 0.6, 0) * rng.uniform(0.85, 1.1)
                h[:, 1] += h[:, 0] * lb["point"] * smooth(0, 0.2, k) * (1 - k)
                h[:, 0] *= 1 - cut
            tp = np.zeros((0, 2))
            if sp["teeth"] and tdep > 0:
                h, tp = teeth(h, max(2, int(round(sp["teeth"] * rng.uniform(0.9, 1.1)))), tdep, sp["forward"], sp["tooth_kind"], sp["double"], sp["tooth_from"], rng=rng)
            h[0, 0] = 0
            half.append((h * [side, 1], tp * [side, 1]))
        poly = np.vstack([half[0][0], half[1][0][::-1]])
        tips = np.vstack([half[0][1], half[1][1]])
        top_y = Lm
    elif kind == "palmate":
        lb = dict(sp["lobes"])
        n = len(lb["lobes"])
        lb["lobes"] = [v * rng.uniform(0.90, 1.08) for v in lb["lobes"]]
        lb["angles"] = [v + rng.uniform(-0.08, 0.08) for v in lb["angles"]]
        poly, axes = outline_palmate(length=Lm, **lb)
        poly = poly * [W / Lm, 1]
        axes = axes * [W / Lm, 1]
        if sp["teeth"] and tdep > 0:
            r = np.roll(poly, -len(poly) // 2, 0)
            r = poly[np.r_[np.arange(0, len(poly)), 0]]
            poly, _ = teeth(r[::1], sp["teeth"], -tdep if _area(r) > 0 else tdep, 0.0, "serrate", sp["double"], 0.10, 0.90, rng)
        top_y = Lm
    elif kind == "fan":
        th = np.linspace(-1, 1, 500)
        half_a = 1.05 * rng.uniform(0.85, 1.12) * sp["ratio"] / 1.45
        notch = rng.uniform(0.0, 0.45) * np.exp(-(th / 0.055) ** 2)
        r = Lm * (1 + 0.018 * noise(rng, 1, 500, 1, 12)[0] + 0.030 * noise(rng, 1, 500, 1, 36)[0] - 0.10 * th ** 4 - notch)
        a = th * half_a
        arc = np.stack([np.sin(a) * r, np.cos(a) * r], 1)
        k = np.linspace(0, 1, 60)[1:-1, None]
        c0, c1 = np.array([[0.0009, 0.0]]), arc[-1][None]                    # hollow sides
        m = np.array([[c1[0, 0] * 0.42, c1[0, 1] * 0.28]])
        rs = (1 - k) ** 2 * c0 + 2 * k * (1 - k) * m + k ** 2 * c1
        c1b = arc[0][None]
        m = np.array([[c1b[0, 0] * 0.42, c1b[0, 1] * 0.28]])
        ls = (1 - k) ** 2 * -c0 + 2 * k * (1 - k) * m + k ** 2 * c1b
        poly = np.vstack([c0, rs, arc[::-1], ls[::-1], -c0])
        top_y = Lm
    else:
        raise ValueError(kind)
    lo, hi = poly.min(0), poly.max(0)
    size = hi - lo
    H = int(np.clip(size[1] * ppm * 3.0, 160, 1536))
    if kind == "blade":
        H = int(np.clip(size[1] * ppm * 1.6, 256, 2048))
    mar = max(size.max() * 0.012, 3 * size[1] / H)
    px = (size[1] + 2 * mar) / H
    Wp = max(12, int(math.ceil((size[0] + 2 * mar) / px)))
    if kind == "blade":                                                     # narrow pictures: finer across than along
        Wp = max(48, Wp)
    cx = (lo[0] + hi[0]) / 2
    box = (cx - Wp * px / 2, lo[1] - mar, cx + Wp * px / 2, lo[1] - mar + H * px)
    if kind == "blade":
        box = (lo[0] - 0.04 * size[0], box[1], hi[0] + 0.04 * size[0], box[3])
        return _blade_picture(sp, rng, poly, box, H, Wp, Lm, W, name)
    F = _Field(poly, box, H, Wp)
    D = F.d
    yy = (box[3] - (np.arange(H) + 0.5) * px)[:, None].astype(np.float32)
    xx = (box[0] + (np.arange(Wp) + 0.5) * px)[None].astype(np.float32)
    k_l = Lm / sp["length"]
    # ---- veins
    if axes is None:
        mid = [np.stack([np.zeros(40), np.linspace(0, top_y * 0.985, 40)], 1)]
        frames = [(mid[0], 1.0)]
    else:
        frames = []
        for a in axes:
            t = np.linspace(0, 1, 40)[:, None]
            side = np.array([a[1], -a[0]]) * 0.05 * np.sign(a[0])
            frames.append((a * t + side * (t * (1 - t)) * -1.0, float(np.linalg.norm(a) / np.linalg.norm(axes, axis=1).max())))
        mid = [f[0] for f in frames]
    d1, w1 = _lines(F, mid, [(sp["midrib"] * k_l * f[1] ** 0.5, sp["midrib"] * k_l * 0.18) for f in frames])
    secs, sw, fam = [], [], []
    if kind == "fan" or sp["parallel"]:
        pass
    else:
        for fi, (ax, sc) in enumerate(frames):
            n = max(0, int(round(sp["pairs"] * sc * rng.uniform(0.85, 1.15))))
            ln = np.linalg.norm(ax[-1])
            dv = unit(ax[-1])
            for side in (1, -1):
                if n == 0:
                    continue
                u = np.linspace(0, 1, n) ** 0.92
                f = sp["vein_from"] + (sp["vein_to"] - sp["vein_from"]) * u
                f = f + (0 if sp["opposite"] >= 1 or sp["lay"] == "opposite" else side * 0.22) * (sp["vein_to"] - sp["vein_from"]) / max(n, 2) + rng.normal(0, 0.10 / max(n, 2), n) * 0.5
                f = np.clip(f, 0.01, 0.97)
                p = np.stack([np.interp(f, np.linspace(0, 1, len(ax)), ax[:, k]) for k in (0, 1)], 1)
                an = sp["angle"] * (1.12 - 0.30 * f) + rng.normal(0, 0.05, n)
                ca, sa = np.cos(an), np.sin(an)
                d = np.stack([dv[0] * ca + dv[1] * sa * side, dv[1] * ca - dv[0] * sa * side], 1)
                cv = side * sp["arch"] / (W * 0.55)
                ls = _march(F, p, d, cv * np.ones(n), W * 0.10 if sp["loop"] else None, px * (3.0 if sp["loop"] else 1.5), dv, ln)
                if sp["loop"]:
                    ls = _join(ls, px * 3.0)
                if sp["to_teeth"] and len(tips):
                    ts = tips[tips[:, 0] * side > 0]
                    for i, q in enumerate(ls):
                        if len(ts):
                            e = ts[np.argmin(np.hypot(*(ts - q[-1]).T))]
                            k = np.linspace(0, 1, len(q))[:, None] ** 2
                            ls[i] = q + (e - q[-1]) * k * 0.98
                secs += ls
                sw += [(sp["sec"] * k_l * (0.75 + 0.5 * sc), sp["sec"] * k_l * 0.25)] * len(ls)
                fam.append(ls)
        for b in sp["basal"]:
            for side in (1, -1):
                q = _march(F, np.zeros((1, 2)) + [0, max(0.0, 0.02 * Lm)], np.array([[math.sin(b) * side, math.cos(b)]]), np.array([side * (0.25 + b * 0.9) / (W * 0.5)]), W * 0.10, px * 3, (0, 1), Lm)
                q = [q[0][:int(len(q[0]) * 0.93)]]
                secs += q
                sw += [(sp["sec"] * k_l * 1.5, sp["sec"] * k_l * 0.3)]
    d2, w2 = _lines(F, secs, sw) if secs else (np.full((H, Wp), 1.0, np.float32), np.zeros((H, Wp), np.float32))
    # third order
    d3 = np.full((H, Wp), 1.0, np.float32)
    tline = np.zeros((H, Wp), np.float32)
    if kind == "fan":
        ang = np.arctan2(xx, np.maximum(yy, 1e-6))
        rad = np.sqrt(xx * xx + yy * yy) / Lm
        c1_ = np.abs(np.sin(ang * sp["parallel"] * 1.5 + 0.25 * noise(rng, H, Wp, H / 6)))
        c2_ = np.abs(np.sin(ang * sp["parallel"] * 3.0 + 0.25 * noise(rng, H, Wp, H / 6)))
        s_ = smooth(0.40, 0.62, rad)
        par = (1 - smooth(0, 0.42, c1_)) * (1 - s_) + (1 - smooth(0, 0.42, c2_)) * s_
        tline = par * 0.9
    elif sp["parallel"]:
        hw = np.maximum(np.interp(yy[:, 0], *_half_width(poly, 200)), px)[:, None]
        q = xx / hw
        q = np.sign(q) * np.abs(q) ** 0.85
        c = np.abs(np.sin(q * math.pi * (sp["parallel"] + 1) / 2))
        tline = (1 - smooth(0, 0.5, c)) * 0.6
    elif sp["tert"] == "ladder" and fam:
        ter = []
        for ls in fam:
            for a, b in zip(ls[:-1], ls[1:]):
                la = float(np.hypot(*np.diff(a, axis=0).T).sum())
                m = max(2, int(la / (sp["tert_size"] * k_l) * 0.9))
                for u in (np.arange(1, m + 1) + rng.uniform(-0.25, 0.25, m)) / (m + 1):
                    p = a[int(u * (len(a) - 1))]
                    v = np.clip(u * rng.uniform(0.92, 1.0) - 0.03, 0.02, 1)
                    q = b[int(v * (len(b) - 1))]
                    t = np.linspace(0, 1, 9)[:, None]
                    nrm = np.array([-(q - p)[1], (q - p)[0]])
                    ter.append(p * (1 - t) + q * t + nrm * (np.sin(t * math.pi * 2) * rng.normal(0, 0.06) + np.sin(t * math.pi) * rng.normal(0.03, 0.05)))
        if ter:
            d3, _ = _lines(F, ter, [(1.0, 1.0)] * len(ter))
            tline = np.clip(1.2 - d3 / (px * 1.1 + 0.00010 * k_l), 0, 1)
    elif sp["pairs"] or sp["basal"]:
        wx = (noise(rng, H, Wp, sp["tert_size"] / px * 1.6) * sp["tert_size"] / px * 0.25)
        t_, _ = _net(rng, H, Wp, sp["tert_size"] * k_l / px)
        tline = ndi.map_coordinates(t_, [np.arange(H)[:, None] + wx, np.arange(Wp)[None] + wx[::-1]], order=1, mode="nearest")
        d3 = ndi.distance_transform_edt(tline < 0.45).astype(np.float32) * px
    if kind == "fan":
        net, mesh = np.zeros((H, Wp), np.float32), noise(rng, H, Wp, max(3, 0.0006 / px)) * 0.5 + 0.5
    else:
        net, mesh = _net(rng, H, Wp, sp["net"] * math.sqrt(k_l) / px)
    m1 = np.clip((w1 / 2 - d1) / px + 0.5, 0, 1)
    m2 = np.clip((w2 / 2 - d2) / px + 0.5, 0, 1) * np.clip(w2 / px, 0.25, 1)
    dv = np.minimum(d1, d2)
    inside = smooth(0, px * 2, D)
    # ---- relief (metres)
    puck = fbm(rng, H, Wp, Lm * 0.16 / px, 3)
    h = -sp["groove"] * np.exp(-d1 / (0.0011 * k_l)) + 0.45 * sp["groove"] * m1
    h -= sp["quilt"] * np.exp(-d2 / (0.0016 * k_l)) * np.clip(w2 / (sp["sec"] * k_l + 1e-9), 0.2, 1.3) * (0.8 + 0.4 * puck)
    if sp["tert_relief"] and (sp["tert"] == "ladder" or sp["pairs"]):
        h -= sp["tert_relief"] * (sp["quilt"] / 0.0003) ** 0.5 * np.exp(-d3 / (0.0007 * k_l))
    elif kind == "fan" or sp["parallel"]:
        h -= sp["ripple"] * 0.5 * ndi.gaussian_filter(tline, 0.8)
    h -= sp["net_relief"] * net * (1 - m1)
    h += sp["ripple"] * (1.6 * puck + 0.5 * fbm(rng, H, Wp, Lm * 0.05 / px, 2)) * k_l
    h -= sp["rim"] * np.exp(-np.maximum(D, 0) / (0.0012 * k_l))
    # ---- damage
    g_ = lambda lam: int(rng.poisson(max(0.0, lam)))                         # noqa: E731
    inner = np.argwhere(D > 0.06 * W)
    edge_p = poly[rng.integers(0, len(poly), 200)]

    def pts(n, where=None):
        c = inner[rng.integers(0, len(inner), n)] if len(inner) else np.zeros((n, 2))
        return np.stack([box[0] + c[:, 1] * px, box[3] - c[:, 0] * px], 1)
    age = float(np.clip(sp["age"] * rng.uniform(0.3, 1.8), 0, 1))
    cut = np.full((H, Wp), 1.0, np.float32)
    nh = g_(sp["holes"] * 1.6)
    if nh:
        cl = pts(1)
        hp = np.where(rng.random((nh, 1)) < 0.5, pts(nh), cl + rng.normal(0, 0.10 * W, (nh, 2)))
        r = np.clip(rng.lognormal(math.log(0.0013), 0.55, nh), 0.0005, 0.10 * W)
        cut = np.minimum(cut, _blobs(rng, F, hp, r, 0.5) + 0.0011 * np.exp(-d1 / 0.0006) + 0.0006 * np.exp(-d2 / 0.0004))
    nc = g_(sp["chew"])
    if nc:
        r = np.clip(rng.lognormal(math.log(0.045 * W + 0.0012), 0.5, nc * 2), 0.0008, 0.16 * W)
        c0 = edge_p[:nc].repeat(2, 0) + rng.normal(0, 0.05 * W, (nc * 2, 2))
        cut = np.minimum(cut, _blobs(rng, F, c0, r, 0.35))
    D = np.minimum(D, cut)
    # ---- colour of the upper side
    top = np.array(sp["top"], np.float32) * float(rng.uniform(0.92, 1.08)) * np.array([rng.uniform(0.95, 1.05), 1, rng.uniform(0.93, 1.07)], np.float32)
    big, midn = fbm(rng, H, Wp, Lm * 0.35 / px, 3), fbm(rng, H, Wp, 0.0040 / px, 3)
    val = 1 + sp["mottle"] * (0.75 * big + 0.45 * midn) + 0.085 * (mesh - 0.5) * (1 - m1)
    inter = 1 - np.exp(-dv / (0.0018 * k_l))
    val = val * (1 + sp["halo"] * (0.5 - inter))
    c = top[None, None] * val[..., None]
    c = c * (1 + np.array([0.10, 0.03, -0.12], np.float32) * (0.6 * big - 0.2 + 0.5 * (0.5 - inter))[..., None])              # warmer near the veins and in patches
    vein = np.array(sp["vein"], np.float32)
    vt = sp["vein_top"]
    c = mix(c, vein, np.clip(m1 * vt * 1.25, 0, 1))
    c = mix(c, vein, np.clip(m2 * vt * 0.95, 0, 1) * (1 - m1))
    c = mix(c, vein, tline * vt * (0.50 if kind == "fan" or sp["parallel"] else 0.26) * (1 - m1) * (1 - m2))
    c = mix(c, vein, net * vt * 0.10 * (1 - m1))
    if sp.get("mark") == "chevron":
        y_c = yy / Lm - 0.42 - 0.35 * (1 - np.abs(xx) / (W / 2))
        c = mix(c, (0.42, 0.50, 0.30), 0.55 * np.exp(-(y_c / 0.055) ** 2) * inside * (0.8 + 0.2 * midn))
    if sp["edge"] is not None:
        ew = sp["edge_width"] * k_l
        c = mix(c, sp["edge"], np.clip(np.exp(-np.maximum(D, 0) / ew) * 1.1 * (0.8 + 0.35 * big), 0, 1))
        c = mix(c, sp["edge"], 0.22 * np.exp(-np.maximum(D, 0) / (ew * 5)) * (0.8 + 0.4 * big))
    else:
        c = mix(c, np.array([0.36, 0.36, 0.16]), 0.45 * np.exp(-np.maximum(D, 0) / (px * 1.5 + 0.00020)))
    th = np.full((H, Wp), 1.0, np.float32)
    gl = np.full((H, Wp), 1.0, np.float32)
    # yellow between the veins
    ye = smooth(0.62, 0.05, dv / np.maximum(dv + np.maximum(D, 0), 1e-6) * 0 + (1 - age) + 0.35 * big + 0.12 * midn - 0.12 * inter)
    c = mix(c, YELLOW * (0.92 + 0.16 * mesh[..., None]), np.clip(ye * 0.85, 0, 0.9) * (1 - 0.5 * np.exp(-dv / 0.001)))
    th += 0.35 * ye
    # pale dots of leaf bugs along the veins
    if sp["stipple"] > 0:
        k = sp["stipple"] * rng.uniform(0.2, 1.6)
        s = smooth(0.80, 0.97, noise(rng, H, Wp, max(2.0, 0.00035 / px)) * 0.5 + 0.5 + 0.10 * k * (np.exp(-dv / 0.0022) - 0.5) + 0.10 * big)
        c = mix(c, (0.44, 0.45, 0.28), np.clip(s * k * 0.8, 0, 0.8))
    # tunnels of leaf miners
    for _ in range(g_(sp["mines"])):
        p = pts(1)[0]
        a, path = rng.uniform(0, 6.28), [p]
        for _ in range(90):
            a += rng.normal(0, 0.35)
            q = path[-1] + np.array([math.cos(a), math.sin(a)]) * 0.0009
            dd, gg = F.at(q[None])
            if dd[0] < 0.0015:
                a = math.atan2(gg[0, 1], gg[0, 0]) + rng.normal(0, 0.4)
                continue
            path.append(q)
        dm, wm = _lines(F, [np.array(path)], [(0.0006, 0.0020)])
        mm = np.clip((wm / 2 - dm) / px + 0.5, 0, 1)
        c = mix(c, (0.50, 0.50, 0.33), mm * 0.75)
        c = mix(c, (0.22, 0.20, 0.11), np.clip(1 - dm / 0.00018, 0, 1) * 0.6)
        th += 0.35 * mm
    # brown spots with a dark rim and a yellow halo
    ns = g_(sp["spots"])
    if ns:
        r = np.clip(rng.lognormal(math.log(0.0008), 0.6, ns), 0.0003, 0.05 * W + 0.0006)
        s = _blobs(rng, F, pts(ns), r, 0.45)
        c = mix(c, YELLOW, np.clip(np.exp(-np.maximum(s, 0) / 0.0008) * 0.45, 0, 1))
        c = mix(c, BROWN * 0.62, np.clip(1 - np.abs(s) / 0.00022, 0, 1) * 0.85)
        si = np.clip(-s / px, 0, 1)
        c = mix(c, (BROWN * 1.15 + 0.05 * (mesh[..., None] - 0.5)), si * 0.92)
        th -= 0.45 * si
        gl -= 0.75 * si
        h -= 0.00006 * si
    # dry tip and margin
    dry_w = np.clip(sp["tip_dry"] * rng.uniform(-0.2, 1.3) + age * 0.25, 0, 1.4)
    if dry_w > 0.05:
        tipd = np.hypot(xx, yy - top_y)
        e = np.maximum(D, 0) / (0.10 * W * dry_w) + 0.9 * smooth(0.0, 1, tipd / (0.55 * Lm * dry_w)) + 0.55 * fbm(rng, H, Wp, 0.10 * Lm / px, 4) + 0.35 * big
        dr = smooth(0.62, 0.50, e)
        c = mix(c, YELLOW, smooth(1.0, 0.55, e) * 0.55)
        c = mix(c, BROWN * (0.9 + 0.35 * mesh[..., None]) + 0.05 * midn[..., None], dr * 0.95)
        c = mix(c, BROWN * 0.6, np.clip(1 - np.abs(e - 0.56) / 0.035, 0, 1) * 0.6)
        th -= 0.35 * dr
        gl -= 0.7 * dr
        h += 0.00018 * dr * fbm(rng, H, Wp, 0.0022 / px, 3)
    # cut edges turn brown
    if nh or nc:
        c = mix(c, BROWN * 0.85, np.clip(np.exp(-np.maximum(cut, 0) / 0.00030), 0, 1) * 0.9)
        c = mix(c, YELLOW * 0.9, np.exp(-np.maximum(cut, 0) / 0.0012) * 0.25)
    if sp["dust"]:
        du = sp["dust"] * np.clip(0.55 + 0.5 * fbm(rng, H, Wp, 0.006 / px, 4) + 0.35 * np.exp(-dv / 0.0009), 0, 1)
        grey = c @ np.array([0.3, 0.59, 0.11], np.float32)
        c = c * (1 - 0.35 * du[..., None]) + (np.array([0.44, 0.41, 0.35], np.float32) * (0.45 + grey[..., None])) * 0.35 * du[..., None]
        gl -= 0.55 * du
    c = c * (1 + 0.022 * (rng.random((H, Wp, 1), np.float32) * 2 - 1))
    # ---- underside: paler, dull, veins stand out
    un = np.array(sp["under"], np.float32)[None, None] * (0.94 + 0.10 * big + 0.05 * (mesh - 0.5))[..., None]
    vu = np.minimum(vein * 1.08, 1)
    un = mix(un, vu, np.clip(m1 * sp["vein_under"], 0, 1))
    un = mix(un, vu, np.clip(m2 * sp["vein_under"], 0, 1) * (1 - m1))
    un = mix(un, vu * 0.95, tline * 0.40 * sp["vein_under"] * (1 - m1))
    un = mix(un, np.clip(c * 1.25, 0, 1), 0.28)
    if sp["edge"] is not None:
        un = mix(un, sp["edge"], 0.6 * np.exp(-np.maximum(D, 0) / (sp["edge_width"] * 1.3)))
    # ---- light through, gloss
    th = th * (1 - 0.62 * m1) * (1 - 0.30 * m2) * (1 + 0.12 * net * (1 - m1) + 0.10 * tline) * (1 + 0.10 * big + 0.08 * (mesh - 0.5)) * sp["through"]
    gl = np.clip(gl, 0.1, 1) * (1 - 0.35 * m1) * (1 + 0.10 * midn + 0.10 * (mesh - 0.5)) * sp["gloss"]
    al = np.clip(D / px + 0.5, 0, 1)
    return _finish(c, un, h, th, gl, al, px, px, box, D, sp, name)


def _area(p):
    x, y = p[:, 0], p[:, 1]
    return 0.5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))


def _half_width(poly, n):
    ys = np.linspace(poly[:, 1].min(), poly[:, 1].max(), n)
    k = np.clip(np.searchsorted(ys, poly[:, 1]), 0, n - 1)
    w = np.zeros(n)
    np.maximum.at(w, k, np.abs(poly[:, 0]))
    w = np.maximum(w, ndi.maximum_filter1d(w, 5) * (w == 0))
    return ys, w


def _slopes(h, px, py):
    """Relief in metres to a normal (x right, y up)."""
    gy, gx = np.gradient(h)
    nx, ny = -gx / px, gy / py
    k = 1 / np.sqrt(1 + nx * nx + ny * ny)
    return np.dstack([nx * k, ny * k])


def _finish(c, un, h, th, gl, al, px, py, box, D, sp, name):
    h = ndi.gaussian_filter(h.astype(np.float32), 0.7)
    n = _slopes(h, px, py)
    c, un = np.clip(c, 0.01, 1), np.clip(un, 0.01, 1)
    ys = np.flatnonzero((al > 0.4).any(1))
    H, W = al.shape
    rows = []
    for i in ys[::-1]:
        x = np.flatnonzero(al[i] > 0.4)
        rows.append((box[3] - (i + 0.5) * py, box[0] + x[0] * px, box[0] + (x[-1] + 1) * px))
    col = c
    if al.min() < 1:                                                       # nothing dark or grey bleeds in at the edge
        o = ndi.distance_transform_edt(al < 0.5, return_distances=False, return_indices=True)
        k = al < 0.5
        col, un = c.copy(), un.copy()
        col[k], un[k] = c[o[0][k], o[1][k]], un[o[0][k], o[1][k]]
    m = Mat(np.dstack([col, al]), un, n, np.clip(th, 0, 1).astype(np.float32), np.clip(gl, 0, 1).astype(np.float32), under_gloss=sp["under_gloss"], name=name)
    return Leaf(m, box, rows, sp, name)


def _blade_fields(rng, sp, H, W, q, t, lw, lh, name=""):
    """Colour, underside, relief, light through, gloss of a grass blade: q = -1..1 across, t = 0..1 foot to tip, lw / lh = width and length in metres."""
    top = np.array(sp["top"], np.float32) * float(rng.uniform(0.88, 1.12)) * np.array([rng.uniform(0.93, 1.10), 1, rng.uniform(0.90, 1.08)], np.float32)
    big = fbm(rng, H, W, H * 0.30, 3, cell_x=W * 1.5)
    fine = fbm(rng, H, W, H * 0.16, 3, cell_x=max(1.6, W * 0.055))              # long streaks
    dots = fbm(rng, H, W, max(3, H * 0.012), 2, cell_x=max(2, W * 0.10))
    nv = sp["parallel"]
    a = q * math.pi * (nv + 1) / 2 + 0.25 * noise(rng, H, W, H * 0.4, W * 0.6)
    ribs = np.cos(a * 2) * 0.5 + 0.5                                            # 1 on a vein
    fibre = np.cos(a * 6 + 1.0) * 0.5 + 0.5
    mw = sp["midrib"] / max(lw, 1e-6)
    m1 = smooth(mw * 1.35, mw * 0.6, np.abs(q)) * smooth(1.02, 0.55, t)
    val = 1 + 0.10 * big + 0.075 * sp["streaks"] * fine + 0.05 * dots - 0.10 * (ribs - 0.5) + 0.04 * (fibre - 0.5)
    c = top * val[..., None]
    vein = np.array(sp["vein"], np.float32)
    c = mix(c, vein, 0.16 * ribs * sp["vein_top"] * 1.3)
    c = mix(c, vein, np.clip(m1 * sp["vein_top"], 0, 1) * 0.85)
    c = mix(c, np.array([0.40, 0.42, 0.22]), 0.55 * smooth(0.16, 0.0, t) * (0.8 + 0.3 * fine))                       # pale foot
    if rng.random() < 0.35:
        c = mix(c, np.array([0.36, 0.20, 0.17]), 0.5 * smooth(0.10, 0.0, t) * (0.7 + 0.5 * big))                        # reddish sheath
    c = mix(c, np.array([0.33, 0.34, 0.17]), 0.35 * smooth(0.88, 1.0, np.abs(q)))
    th, gl, h = 1 - 0.10 * ribs - 0.5 * m1, 1 - 0.25 * ribs, -sp["ripple"] * ribs - 0.35 * sp["ripple"] * fibre
    h = h - sp["ripple"] * 2.5 * np.exp(-(q / max(mw * 2, 0.08)) ** 2) + sp["ripple"] * 1.0 * big
    age = float(np.clip(sp["age"] * rng.uniform(0, 2.2), 0, 1))
    ye = smooth(0.95, 0.25, (1 - t) * 1.1 - age * 1.2 + 0.30 * big + 0.25 * fine + 0.35)
    c = mix(c, YELLOW * 0.95, ye * 0.55)
    # spots, drawn out along the veins
    for _ in range(int(rng.poisson(sp["spots"]))):
        y0, x0, r = rng.uniform(0.1, 0.98), rng.uniform(-0.8, 0.8), rng.uniform(0.002, 0.006)
        s = np.sqrt(((t - y0) * lh / (r * rng.uniform(1.0, 2.2))) ** 2 + ((q - x0) * lw / 2 / (r * 0.16)) ** 2) + 0.35 * dots
        c = mix(c, YELLOW, 0.5 * smooth(2.0, 0.8, s))
        c = mix(c, BROWN * 1.1, 0.9 * smooth(1.0, 0.7, s))
        th = th - 0.4 * smooth(1.0, 0.7, s)
    # dry tip
    dl = float(np.clip(sp["tip_dry"] * rng.gamma(1.3, 0.11), 0, 0.6))
    if dl > 0.01:
        e = (1 - t) / dl + 0.45 * fine + 0.25 * big - 0.35 * smooth(0.5, 1.0, np.abs(q))
        c = mix(c, YELLOW, 0.75 * smooth(1.7, 0.9, e))
        dr = smooth(1.05, 0.70, e)
        c = mix(c, STRAW * (0.88 + 0.20 * fine + 0.12 * dots)[..., None], dr * 0.95)
        c = mix(c, BROWN * 0.8, np.clip(1 - np.abs(e - 0.95) / 0.10, 0, 1) * 0.45)
        th, gl = th - 0.25 * dr, gl - 0.6 * dr
        h = h - sp["ripple"] * 1.5 * dr * ribs
    if sp["dust"]:
        du = sp["dust"] * np.clip(0.5 + 0.6 * dots + 0.3 * big, 0, 1) * smooth(1.0, 0.2, t)
        c = c * (1 - 0.3 * du[..., None]) + np.array([0.40, 0.375, 0.31], np.float32) * 0.3 * du[..., None]
        gl = gl - 0.4 * du
    c = c * (1 + 0.02 * (rng.random((H, W, 1), np.float32) * 2 - 1))
    un = np.array(sp["under"], np.float32) * (1 + 0.08 * big + 0.05 * fine - 0.12 * (ribs - 0.5))[..., None]
    un = mix(un, np.clip(c * 1.12, 0, 1), 0.40)
    return c, un, h, th * sp["through"] * (1 + 0.08 * big), np.clip(gl, 0.1, 1) * sp["gloss"]


def _blade_picture(sp, rng, poly, box, H, W, Lm, wid, name):
    m = _polygon_mask(poly, box, H, W)
    al = (m[0::2, 0::2].astype(np.float32) + m[1::2, 0::2] + m[0::2, 1::2] + m[1::2, 1::2]) / 4
    py, px = (box[3] - box[1]) / H, (box[2] - box[0]) / W
    t = ((box[3] - (np.arange(H) + 0.5) * py) / Lm)[:, None].astype(np.float32)
    ys, hw = _half_width(poly, 200)
    x = (box[0] + (np.arange(W) + 0.5) * px)[None].astype(np.float32)
    q = np.clip(x / np.maximum(np.interp(t[:, 0] * Lm, ys, hw), wid * 0.04)[:, None], -1.2, 1.2).astype(np.float32)
    c, un, h, th, gl = _blade_fields(rng, sp, H, W, q, np.repeat(t, W, 1), wid, Lm)
    for _ in range(int(rng.poisson(sp["chew"]))):
        y0, s, r = rng.uniform(0.15, 0.9), rng.choice([-1, 1]), rng.uniform(0.25, 0.8)
        bite = ((t - y0) * Lm / (wid * rng.uniform(0.6, 1.8))) ** 2 + ((q - s) / r) ** 2 + 0.25 * noise(rng, H, W, H * 0.02, W * 0.3)
        al = np.where(bite < 1, 0, al)
        c = mix(c, BROWN, 0.8 * smooth(1.5, 1.0, bite))
    return _finish(c, un, h, th, gl, al, px, py, box, None, sp, name)


# ---------------------------------------------------------------- sets, cache, colour

def _pack(leaf):
    b = io.BytesIO()
    np.savez(b, top=leaf.mat.top, under=leaf.mat.under[..., :3], surf=leaf.mat.surf, box=np.array(leaf.box), rows=leaf.rows)
    return b.getvalue()


def leaf(species, seed=0, ppm=1500, **change):
    """One leaf of a species (name in SPECIES, or a dict made with leaves._sp); keywords change its fields."""
    sp = dict(SPECIES[species]) if isinstance(species, str) else _sp(**species)
    bad = [k for k in change if k not in sp and k != "mark"]
    if bad:
        raise KeyError("unknown field of a species: %s" % bad)
    sp.update(change)
    ppm = float(min((500, 700, 935, 1300, 1870, 2600, 3740, 5200, 7500), key=lambda v: abs(math.log(v / ppm)) + (0.3 if v < ppm * 0.95 else 0)))
    name = species if isinstance(species, str) else sp.get("name", "own")
    key = hashlib.sha256(repr((VERSION, name, seed, ppm, sorted(sp.items(), key=lambda k: k[0]))).encode()).hexdigest()[:24]
    path = os.path.join(CACHE, key + ".npz")
    if os.path.exists(path):
        try:
            with np.load(path) as z:
                m = Mat(z["top"], z["under"], None, 0.5, 0.5, under_gloss=sp["under_gloss"], name=name)
                m.surf = z["surf"]
                return Leaf(m, z["box"], z["rows"], sp, "%s%s" % (name, seed))
        except (OSError, ValueError, KeyError):
            pass
    lf = _build(sp, seed, ppm, name)
    lf.name = "%s%s" % (name, seed)
    try:
        os.makedirs(CACHE, exist_ok=True)
        tmp = "%s.%d.tmp" % (path, os.getpid())
        with open(tmp, "wb") as f:
            f.write(_pack(lf))
        os.replace(tmp, path)
    except OSError:
        pass
    return lf


def leaf_set(species, n=6, seed=0, ppm=1500, **change):
    """n different leaves; the damage differs from leaf to leaf by itself."""
    return [leaf(species, "%s.%d" % (seed, i), ppm, **change) for i in range(n)]


def tone(lf, mean=None, spread=1.0, sat=1.0, under=None, gain=1.0):
    """The same leaf in another colour: mean = sRGB mean of the upper side, spread = contrast round the mean (0-1 calmer), sat = saturation. Works for scans too."""
    if isinstance(lf, (list, tuple)):
        return [tone(q, mean, spread, sat, under, gain) for q in lf]
    m = lf.mat

    def go(p, a, target):
        c = p[..., :3].astype(np.float32) / 255
        k = a > 127
        mu = c[k].mean(0)
        t = np.asarray(target, np.float32) if target is not None else mu
        q = c * (t / np.maximum(mu, 1e-3))
        q = t + (q - t) * spread
        g = q @ np.array([0.3, 0.59, 0.11], np.float32)
        q = g[..., None] + (q - g[..., None]) * sat
        q = np.clip(q * gain, 0.012, 1)
        return np.clip(q * (t * gain / np.maximum(q[k].mean(0), 1e-3)) if target is not None else q, 0, 1)
    al = m.top[..., 3]
    top = np.dstack([(go(m.top, al, mean) * 255 + 0.5).astype(np.uint8), al])
    ratio = None if mean is None else np.asarray(mean, np.float32) / np.maximum(m.top[..., :3][al > 127].mean(0) / 255, 1e-3)
    ut = under if under is not None else (None if ratio is None else np.clip(m.under[..., :3][al > 127].mean(0) / 255 * ratio ** 0.7, 0, 1))
    n = Mat(top, (go(m.under, al, ut) * 255 + 0.5).astype(np.uint8), None, 0.5, 0.5, m.relief, m.under_gloss, m.name)
    n.surf = m.surf
    return Leaf(n, lf.box, lf.rows, lf.sp, lf.name)


# ---------------------------------------------------------------- stems

_bark = {}


def stem_mat(kind="green", gloss=0.35):
    """Small pictures for tubes: green (ribbed herb stem), bark (twig with lenticels). White: the colour comes from the tint."""
    if (kind, gloss) not in _bark:
        rng = rng_of("stem", kind)
        H, W = 256, 64
        s = fbm(rng, H, W, 60, 4, cell_x=5)
        d = fbm(rng, H, W, 9, 3, cell_x=5)
        v = 0.88 + 0.10 * s + 0.07 * d
        c = np.dstack([v, v, v])
        h = 0.00004 * s + 0.00003 * d
        if kind == "bark":
            l = smooth(0.62, 0.80, noise(rng, H, W, 5, 11) * 0.5 + 0.5)
            c = mix(c * (0.92 + 0.12 * d[..., None]), np.array([1.0, 0.97, 0.90]), 0.55 * l)
            h = 0.00010 * s + 0.00008 * d + 0.00012 * l
        _bark[(kind, gloss)] = Mat(np.clip(c, 0, 1), None, _slopes(h, 0.00012, 0.0004) * 1.0, 0.10 if kind == "green" else 0.0, gloss * (0.8 + 0.2 * s), name="stem_" + kind)
    return _bark[(kind, gloss)]


def tube(points, r0, r1=None, col=(0.33, 0.36, 0.17), col1=None, sides=6, mat=None, through=1.0, kind="green", bumps=0.0, radii=None):
    """A round stem along points (n, 3): radius r0 at the foot, r1 at the end (or radii, one per point), colour col to col1."""
    p = np.asarray(points, float)
    n = len(p)
    r = np.asarray(radii, float) if radii is not None else np.linspace(r0, r0 if r1 is None else r1, n)
    if bumps:
        r = r * (1 + bumps * np.sin(np.arange(n) * 2.1) * 0.5)
    t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-12
    ref = np.array([0, 0, 1.0]) if abs(t[0, 2]) < 0.9 else np.array([1.0, 0, 0])
    a = np.linspace(0, 2 * math.pi, sides + 1)
    V, U = [], []
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    for i in range(n):
        u = np.cross(ref, t[i])
        u /= np.linalg.norm(u) + 1e-12
        v = np.cross(t[i], u)
        ref = np.cross(t[i], np.cross(ref, t[i]))
        ref = ref / (np.linalg.norm(ref) + 1e-12)
        V.append(p[i] + (np.cos(a)[:, None] * u + np.sin(a)[:, None] * v) * r[i])
        U.append(np.stack([np.linspace(0, 1, sides + 1), np.full(sides + 1, d[i] / 0.10)], 1))
    k = sides + 1
    i = (np.arange(n - 1)[:, None] * k + np.arange(sides)[None]).reshape(-1)
    F = np.concatenate([np.stack([i, i + 1, i + k + 1], 1), np.stack([i, i + k + 1, i + k], 1)])
    c0, c1 = np.asarray(col, float), np.asarray(col1 if col1 is not None else col, float)
    f = np.linspace(0, 1, n)[:, None, None]
    C = np.broadcast_to(c0 * (1 - f) + c1 * f, (n, k, 3)).reshape(-1, 3)
    m = mat or stem_mat(kind)
    uv = np.concatenate(U)
    return Mesh(np.concatenate(V), F, _wrap_uv(uv), m, np.concatenate([C, np.full((len(C), 1), through)], 1))


def _wrap_uv(uv):
    uv = uv.copy()
    uv[:, 1] = np.abs((uv[:, 1] * 0.5) % 2.0 - 1.0)                         # to and fro inside the picture
    return uv


class Stem:
    """A bent line with radius: p (n, 3), r (n)."""

    def __init__(self, p, r):
        self.p, self.r = np.asarray(p, float), np.asarray(r, float)
        self.d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(self.p, axis=0), axis=1))]

    @property
    def length(self):
        return float(self.d[-1])

    def at(self, s):
        """Point, direction, radius at the length s."""
        s = min(max(s, 0), self.length)
        q = np.array([np.interp(s, self.d, self.p[:, k]) for k in range(3)])
        e = 0.02 * self.length + 1e-6
        a = np.array([np.interp(max(s - e, 0), self.d, self.p[:, k]) for k in range(3)])
        b = np.array([np.interp(min(s + e, self.length), self.d, self.p[:, k]) for k in range(3)])
        return q, unit(b - a), float(np.interp(s, self.d, self.r))

    def tube(self, col=(0.33, 0.36, 0.17), col1=None, sides=7, kind="green", **k):
        return tube(self.p, 0, 0, col, col1, sides, kind=kind, radii=self.r, **k)


def stem(start=(0, 0, 0), direction=(0, 1, 0), length=0.3, r0=0.002, r1=0.0008, sag=0.0, light=0.0, wobble=0.15, zigzag=0.0, n=24, seed=0, gravity=(0, -1, 0), towards=(0, 0, 1)):
    """A stem that bends down under its weight (sag, radians over its length), turns to the light (light), wavers (wobble) and may zigzag from node to node."""
    rng = rng_of("stem", seed)
    d, p, out = unit(direction), np.asarray(start, float), []
    g, l = unit(gravity), unit(towards)
    ds = length / (n - 1)
    w = np.stack([noise(rng, 1, n, 1, max(2, n / 3))[0] for _ in range(3)], 1)
    for i in range(n):
        out.append(p)
        t = i / (n - 1)
        d = unit(d + (g * sag * (0.35 + 1.3 * t) + l * light + w[i] * wobble) / (n - 1) * 1.5)
        q = d
        if zigzag:
            side = np.cross(d, l)
            q = unit(d + side * zigzag * (1 if i % 2 else -1))
        p = p + q * ds
    return Stem(out, r0 + (r1 - r0) * np.linspace(0, 1, n) ** 0.8)


def frame_of(direction, up):
    """Rotation matrix with columns x, y, z for a leaf that points along `direction` with its upper side to `up`."""
    y = unit(direction)
    z = np.asarray(up, float) - y * float(np.dot(up, y))
    if np.linalg.norm(z) < 1e-4:
        z = np.cross(y, [1.0, 0.1, 0.0])
    z = unit(z)
    return np.stack([np.cross(y, z), y, z], 1)


# ---------------------------------------------------------------- a leaf with its stalk, compound leaves

def stalked(lf, rng, scale=1.0, petiole=None, pitch=None, tint=0.07, nu=4, nv=8, **shape):
    """[stalk, blade] of a leaf: the stalk starts at 0, 0, 0 and runs to +y. lf may be a Leaf, a ready list of meshes (compound leaf), or a function (rng, scale) -> meshes."""
    if callable(lf):
        return flatten(lf(rng, scale))
    if not isinstance(lf, Leaf):
        return [m.scale(scale) for m in flatten(lf)]
    sp = lf.sp
    v = 1 + rng.normal(0, tint)
    t = (v * (1 + rng.normal(0, tint * 0.5)), v, v * (1 + rng.normal(0, tint * 0.6)))
    b = lf.mesh(nu, nv, scale, seed=int(rng.integers(1 << 30)), tint=t, **shape)
    p = (sp["petiole"] if petiole is None else petiole) * scale * rng.uniform(0.75, 1.25)
    out = []
    pitch = rng.uniform(-0.1, 0.45) if pitch is None else pitch
    if p > 0.0008:
        k = np.linspace(0, 1, 5)
        bow = rng.normal(0, 0.10) * p
        line = np.stack([bow * np.sin(k * 3.14), k * p, 0.06 * p * np.sin(k * 3.14)], 1)
        r = sp["petiole_r"] * scale
        c = np.array(sp["petiole_col"]) * rng.uniform(0.9, 1.1)
        out.append(tube(line, r * 1.15, r * 0.9, c, sides=5))
        b = b.turn((1, 0, 0), -pitch).move((0, p, 0))
    out.append(b)
    return out


def trifoliate(leaflets, seed=0, stalk=0.12, stalk_r=0.0016, col=(0.36, 0.40, 0.18), open_=1.25, end=0.03, side=0.86, spread=1.0, fold=None, droop=None, back=0.0, **shape):
    """Kudzu, clover, beans: three leaflets on a stalk. end = stalk of the middle leaflet, side = size of the side leaflets, open_ = their angle, back = how far the stalk comes from behind (0 .. 1.3 rad)."""
    rng = rng_of("tri", seed)
    out = []
    k = np.linspace(0, 1, 9)
    if stalk > 0:
        f = np.minimum(k * (stalk + end) - stalk, 0)                              # < 0 below the side leaflets
        line = np.stack([0.04 * stalk * np.sin(k * 3.1) * rng.uniform(-1, 1), k * (stalk + end), 0.05 * stalk * np.sin(k * 3.1)], 1)
        line[:, 1] = np.where(f < 0, stalk + f * math.cos(back), line[:, 1])
        line[:, 2] += f * math.sin(back)
        out.append(tube(line, stalk_r * 1.2, stalk_r * 0.7, col, sides=6))
    for i, a in enumerate((0, 1, -1)):
        lf = leaflets[int(rng.integers(len(leaflets)))]
        ang = a * open_ * spread * rng.uniform(0.85, 1.12) + rng.normal(0, 0.06)
        sh = {} if fold is None else {"fold": fold * rng.uniform(0.7, 1.3)}
        if droop is not None:
            sh["droop"] = droop * rng.uniform(0.6, 1.4)
        ms = stalked(lf, rng, (1.0 if a == 0 else side) * rng.uniform(0.94, 1.06), **sh, **shape)
        R = frame_of((math.sin(ang), math.cos(ang), rng.normal(0, 0.10)), (0.22 * a + rng.normal(0, 0.12), rng.normal(0, 0.12), 1))
        out += [m.frame(R, (0, stalk + (end if a == 0 else 0), 0)) for m in ms]
    return out


def pinnate(leaflets, pairs=5, length=0.12, seed=0, r=0.0008, col=(0.33, 0.36, 0.17), angle=1.0, end=True, sizes=(0.75, 1.0, 0.8), stalk=0.25, sag=0.4, **shape):
    """Rose, marigold, nandina, wisteria: leaflets in pairs along a stalk. stalk = bare share at the foot."""
    rng = rng_of("pin", seed)
    st = stem((0, 0, 0), (0, 1, 0), length, r * 1.3, r * 0.6, sag=sag, wobble=0.12, n=16, seed=(seed, "pin"), gravity=(0, 0, -1))
    out = [st.tube(col, sides=5)]
    for i in range(pairs + (1 if end else 0)):
        t = stalk + (1 - stalk) * i / max(1, pairs - (0 if end else 1)) if i < pairs else 1.0
        t = min(t, 0.995)
        p, d, _ = st.at(t * st.length)
        f = float(np.interp((t - stalk) / (1 - stalk), np.linspace(0, 1, len(sizes)), sizes))
        for s in ((1, -1) if i < pairs else (0,)):
            a = s * angle * rng.uniform(0.88, 1.12)
            up = unit(np.cross((1, 0, 0), d) * 1.0 + rng.normal(0, 0.12, 3))
            R0 = frame_of(d, up)
            dirv = R0 @ np.array([math.sin(a), math.cos(a), rng.normal(0.02, 0.08)])
            R = frame_of(dirv, up + rng.normal(0, 0.12, 3))
            out += [m.frame(R, p) for m in stalked(leaflets[int(rng.integers(len(leaflets)))], rng, f * rng.uniform(0.92, 1.08), **shape)]
    return out


def fingers(leaflets, n=5, seed=0, stalk=0.06, stalk_r=0.0010, col=(0.36, 0.36, 0.18), open_=2.2, sizes=(1.0, 0.85, 0.62), **shape):
    """Leaflets from one point like a hand (yabugarashi, horse chestnut, fatsia-like shrubs)."""
    rng = rng_of("fin", seed)
    out = [tube(np.stack([np.zeros(6), np.linspace(0, stalk, 6), np.zeros(6)], 1), stalk_r * 1.2, stalk_r, col)] if stalk > 0 else []
    for i in range(n):
        u = (i / (n - 1) * 2 - 1) if n > 1 else 0
        a = u * open_ / 2 * rng.uniform(0.92, 1.08)
        f = float(np.interp(abs(u), np.linspace(0, 1, len(sizes)), sizes))
        R = frame_of((math.sin(a), math.cos(a), rng.normal(0, 0.08)), (0.15 * u, 0, 1) + rng.normal(0, 0.12, 3))
        out += [m.frame(R, (0, stalk, 0)) for m in stalked(leaflets[int(rng.integers(len(leaflets)))], rng, f * rng.uniform(0.93, 1.07), **shape)]
    return out


# ---------------------------------------------------------------- arrangements

def leafy(st, leaves, lay="alternate", spacing=0.03, start=0.08, angle=0.95, sizes=(0.8, 1.0, 0.9, 0.55), facing=(0, 0, 1), flat=0.8, jitter=0.16, seed=0, whorl=3, end_leaf=True, scale=1.0, turn=None, skip=0.0, **leaf_args):
    """Leaves along a Stem. lay: alternate (two rows), opposite (two rows of pairs), cross (pairs turned by 90 degrees), spiral (golden angle), whorl. facing = where the light
    comes from, flat = how far the blades turn towards it (0 = as they grow, 1 = all face it); sizes from the foot to the tip; skip = share of leaves that fell."""
    rng = rng_of("leafy", seed)
    F = unit(facing)
    out = []
    n = max(1, int(st.length * (1 - start) / spacing))
    for i in range(n + (1 if end_leaf else 0)):
        u = min(1.0, (i + (rng.uniform(-0.15, 0.15) if 0 < i < n else 0)) / n)
        s = st.length * (start + (1 - start) * u)
        p, T, r = st.at(s)
        S = np.cross(T, F)
        S = unit(S) if np.linalg.norm(S) > 0.05 else unit(np.cross(T, [1, 0.2, 0]))
        N = unit(np.cross(S, T))
        if end_leaf and i == n:
            az = [None]
        elif lay == "alternate":
            az = [0 if i % 2 else math.pi]
        elif lay == "opposite":
            az = [0, math.pi]
        elif lay == "cross":
            az = [(i % 2) * math.pi / 2, (i % 2) * math.pi / 2 + math.pi]
        elif lay == "whorl":
            az = [k * 2 * math.pi / whorl + (i % 2) * math.pi / whorl for k in range(whorl)]
        else:
            az = [i * GOLDEN + (turn or 0)]
        f = float(np.interp(u, np.linspace(0, 1, len(sizes)), sizes))
        for a in az:
            if rng.random() < skip:
                continue
            if a is None:
                D, U0 = unit(T + rng.normal(0, 0.10, 3)), N
            else:
                a = a + rng.normal(0, jitter)
                out_dir = S * math.cos(a) + N * math.sin(a)
                an = angle * rng.uniform(0.85, 1.15)
                D = unit(T * math.cos(an) + out_dir * math.sin(an) + F * 0.10 * flat + rng.normal(0, jitter * 0.4, 3))
                U0 = unit(T - D * float(np.dot(T, D)))
            up = unit(U0 * (1 - flat) + F * flat + rng.normal(0, jitter, 3))
            ms = stalked(leaves[int(rng.integers(len(leaves)))], rng, scale * f * rng.uniform(0.88, 1.12), **leaf_args)
            R = frame_of(D, up)
            out += [m.frame(R, p + D * r * 0.6) for m in ms]
    return out


def twig(leaves, length=0.35, spacing=None, seed=0, lay=None, side=5, side_len=0.45, side_angle=0.85, r0=None, bark=(0.30, 0.24, 0.17), tip=(0.36, 0.36, 0.19), sag=0.25, flat=0.82, angle=None,
         start=0.12, sizes=(0.85, 1.0, 0.95, 0.6), scale=1.0, facing=(0, 0, 1), depth=0.18, zigzag=0.10, **k):
    """A spray of a tree or shrub seen from its upper side: a twig from 0, 0, 0 to +y with `side` side twigs of side_len x length, all in leaf. depth = how far the side twigs leave the plane."""
    rng = rng_of("twig", seed)
    first = next((q for q in leaves if isinstance(q, Leaf)), None)
    sp = first.sp if first is not None else _BASE
    spacing, lay, angle = spacing or sp["spacing"], lay or sp["lay"], sp["stem_angle"] if angle is None else angle
    r0 = r0 or 0.0012 + 0.0045 * length
    main = stem((0, 0, 0), (rng.normal(0, 0.08), 1, 0), length, r0, r0 * 0.35, sag=0, wobble=0.35, zigzag=zigzag, n=max(12, int(length / spacing) + 2), seed=(seed, "m"))
    out = [main.tube(bark, tip, kind="bark")]
    arg = dict(lay=lay, spacing=spacing, angle=angle, facing=facing, flat=flat, scale=scale, **k)
    out += leafy(main, leaves, start=max(start, 0.30 if side else start), sizes=sizes, seed=(seed, 0), **arg)
    for i in range(side):
        t = 0.10 + 0.68 * (i + rng.uniform(0.2, 0.8)) / side
        p, T, r = main.at(t * main.length)
        S = unit(np.cross(T, facing)) * (1 if i % 2 else -1)
        a = side_angle * rng.uniform(0.8, 1.2)
        d = T * math.cos(a) + S * math.sin(a) + np.asarray(facing, float) * rng.uniform(-1.3, 0.7) * depth
        ln = length * side_len * (1.15 - 0.75 * t) * rng.uniform(0.8, 1.2)
        st = stem(p, d, ln, r * 0.62, r0 * 0.26, sag=0, wobble=0.35, zigzag=zigzag, n=max(8, int(ln / spacing) + 2), seed=(seed, i + 1), towards=main.at(main.length)[0] - p, light=0.25)
        out.append(st.tube(np.array(bark) * 0.5 + np.array(tip) * 0.5, tip, kind="bark", sides=6))
        out += leafy(st, leaves, start=0.10, sizes=sizes, seed=(seed, i + 1), **arg)
    if sag:
        out = [m.turn((1, 0, 0), 0) for m in out]
    return out


def clump(leaves, stems=12, radius=0.08, height=0.25, seed=0, spacing=None, lean=0.35, col=(0.36, 0.30, 0.16), col1=None, r=0.0016, flat=0.45, angle=1.0, lay=None, sizes=(0.75, 1.0, 0.95, 0.55), light=(0, 0.75, 0.65),
          start=0.25, var=0.35, sag=0.25, scale=1.0, tops=None, wobble=0.22, zigzag=0.08, **k):
    """An herb with many upright leafy stems, seen from the front: ground at y = 0. More leaves face the eye with light=(0, 0.5, 1), or tip the whole thing towards it: moved(clump(...), axis=(1, 0, 0), angle=0.4).
    lean = how far the outer stems lean out, wobble / zigzag = how crooked they are, tops = function (rng, point, direction) -> meshes on each tip."""
    rng = rng_of("clump", seed)
    first = next((q for q in leaves if isinstance(q, Leaf)), None)
    sp = first.sp if first is not None else _BASE
    out = []
    for i in range(stems):
        a, q = i * GOLDEN + rng.uniform(-0.3, 0.3), math.sqrt((i + 0.5) / stems)
        x, z = q * math.cos(a), q * math.sin(a)
        h = height * (1 - var * q ** 2 * 0.8) * rng.uniform(1 - var * 0.6, 1.05)
        d = (x * lean + rng.normal(0, 0.08), 1, z * lean + rng.normal(0, 0.08))
        st = stem((x * radius, 0, z * radius), d, h, r * rng.uniform(0.8, 1.1), r * 0.55, sag=sag * q, wobble=wobble, zigzag=zigzag, n=18, seed=(seed, i))
        out.append(st.tube(col, col1 or col))
        face = unit(np.asarray(light, float) + np.array([x, 0, z]) * 0.8)
        out += leafy(st, leaves, lay=lay or sp["lay"], spacing=spacing or sp["spacing"], start=start, angle=angle, sizes=sizes, facing=face, flat=flat, seed=(seed, i), turn=rng.uniform(0, 6.28), scale=scale, **k)
        if tops:
            p, T, _ = st.at(st.length)
            out += flatten(tops(rng, p, T))
    return out


def rosette(leaves, n=12, seed=0, rise=(1.25, 0.35), sizes=(1.0, 0.45), scale=1.0, jitter=0.12, **k):
    """Leaves round 0, 0, 0 seen from above (z = up): the old outer ones lie flat (rise[1] over the ground, radians), the young ones in the middle stand (rise[0])."""
    rng = rng_of("ros", seed)
    out = []
    for i in range(n):                                                      # i = 0 the oldest
        u = i / max(1, n - 1)
        a = i * GOLDEN + rng.normal(0, jitter)
        e = rise[1] + (rise[0] - rise[1]) * u ** 1.3 + rng.normal(0, jitter)
        d = (math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))
        up = (-math.cos(a) * math.sin(e), -math.sin(a) * math.sin(e), math.cos(e))
        f = (sizes[0] + (sizes[1] - sizes[0]) * u) * rng.uniform(0.85, 1.15) * scale
        R = frame_of(d, np.asarray(up) + rng.normal(0, jitter, 3))
        out += [m.frame(R, (0.001 * math.cos(a), 0.001 * math.sin(a), 0.0015 * i * scale)) for m in stalked(leaves[int(rng.integers(len(leaves)))], rng, f, **k)]
    return out


def grass_tuft(blades, n=60, height=0.30, radius=0.03, seed=0, lean=0.55, var=0.45, dry=None, dry_share=0.12, nv=14, droop=None, light=(0, 0.5, 0.8)):
    """A tuft of blades from the front, foot at y = 0. blades = leaf_set("grass", ...); they are scaled to the height. dry = straw blades for the outer ring."""
    rng = rng_of("tuft", seed)
    out = []
    for i in range(n):
        a, q = i * GOLDEN + rng.uniform(-0.5, 0.5), math.sqrt((i + 0.5) / n)
        x, z = q * math.cos(a), q * math.sin(a)
        old = dry and rng.random() < dry_share * (0.4 + 1.6 * q)
        lf = (dry if old else blades)[int(rng.integers(len(dry if old else blades)))]
        ln = height * rng.uniform(1 - var, 1.1) * (1 - 0.22 * q)
        s = ln / lf.length
        le = lean * q * rng.uniform(0.5, 1.4) + rng.normal(0, 0.10)
        az = a + rng.normal(0, 0.5)
        d = unit((math.cos(az) * le, 1, math.sin(az) * le))
        up = unit(np.array([-math.cos(az), 0.25, -math.sin(az)]) + rng.normal(0, 0.25, 3))
        dr = (rng.uniform(*lf.sp["droop"]) if droop is None else droop * rng.uniform(0.4, 1.5)) * (0.5 + 0.8 * q)
        v = 1 + rng.normal(0, 0.07)
        m = lf.mesh(2, nv, 1.0, droop=dr, seed=int(rng.integers(1 << 30)), tint=(v * (1 + rng.normal(0, 0.04)), v, v))
        w = min(1.15, max(0.7, s)) / s                                       # a short blade is not much narrower
        m = m.scale((w * s, s, s))
        out.append(m.frame(frame_of(d, up), (x * radius, 0, z * radius)))
    return out


def blade_strip(k=6, seed=0, species="grass", w=512, h=2048, blade=(0.006, 0.30), **change):
    """Solid strip: k blades side by side, each 1 / k wide, foot at the bottom, tip at the top (the mesh narrows, the picture does not). Returns (picture, boxes)."""
    sp = dict(SPECIES[species])
    sp.update(change)
    parts, cols, boxes = [], np.linspace(0, w, k + 1).astype(int), {}
    for i in range(k):
        rng = rng_of("strip", species, seed, i)
        n = int(cols[i + 1] - cols[i])
        q = ((np.arange(n) + 0.5) / n * 2 - 1)[None].repeat(h, 0).astype(np.float32)
        t = (1 - (np.arange(h) + 0.5) / h)[:, None].repeat(n, 1).astype(np.float32)
        one = dict(sp, tip_dry=sp["tip_dry"] * float(rng.choice([0.0, 0.35, 0.8, 1.5])) * rng.uniform(0.7, 1.3))        # every blade dries differently
        c, _, r, th, gl = _blade_fields(rng, one, h, n, q, t, blade[0], blade[1])
        parts.append((np.clip(c, 0.01, 1), _slopes(ndi.gaussian_filter(r, 0.6), blade[0] / n, blade[1] / h), np.clip(th, 0, 1), np.clip(gl, 0, 1)))
        boxes[str(i)] = (i / k, 0.0, (i + 1) / k, 1.0)
    pic = {"albedo": np.concatenate([p[0] for p in parts], 1), "normal": np.concatenate([p[1] for p in parts], 1), "through": np.concatenate([p[2] for p in parts], 1),
           "gloss": np.concatenate([p[3] for p in parts], 1), "size_m": (blade[0] * k, blade[1])}
    return pic, boxes


def stem_strip(cols=((0.33, 0.36, 0.17), (0.40, 0.22, 0.16), (0.30, 0.24, 0.17)), seed=0, w=192, h=512, kinds=None):
    """Solid strip with stems side by side (one per colour) for tubes in the meshes; light through 0. Returns (picture, boxes)."""
    k = len(cols)
    n = w // k
    al, no, gl = [], [], []
    for i, c in enumerate(cols):
        rng = rng_of("sstrip", seed, i)
        s, d, b = fbm(rng, h, n, h / 5, 4, cell_x=max(2, n / 12)), fbm(rng, h, n, 9, 3, cell_x=5), fbm(rng, h, n, h / 3, 2)
        wood = (kinds or ["green"] * k)[i] == "bark"
        v = 0.92 + 0.13 * s + 0.08 * d + 0.08 * b
        a = np.asarray(c, np.float32) * v[..., None]
        r = 0.00004 * s + 0.00003 * d
        if wood:
            q = smooth(0.62, 0.80, noise(rng, h, n, 5, 11) * 0.5 + 0.5)
            a, r = mix(a, (0.50, 0.44, 0.34), 0.5 * q), r * 2.5 + 0.00012 * q
        al.append(a), no.append(_slopes(r, 0.00012, 0.0004)), gl.append(np.clip((0.2 if wood else 0.4) * (0.8 + 0.3 * s), 0, 1))
    pic = {"albedo": np.concatenate(al, 1), "normal": np.concatenate(no, 1), "through": 0.0, "gloss": np.concatenate(gl, 1), "size_m": (0.01 * k, 0.10)}
    return pic, {str(i): (i / k, 0.0, (i + 1) / k, 1.0) for i in range(k)}


# ---------------------------------------------------------------- scanned leaves

def scan_names():
    """Names in the library: {name: number of leaves}."""
    out = {}
    for f in sorted(os.listdir(SRC)) if os.path.isdir(SRC) else []:
        if f.startswith("scan_") and f.endswith(".npz"):
            with np.load(os.path.join(SRC, f)) as z:
                out[f[5:-4]] = int(z["n"])
    return out


# name: (what it is, for which plants of the town it can stand, species whose stiffness, stalk and spacing it takes)
SCANS = {
    "hornbeam": ("Carpinus, upper side", "zelkova, oak, inushide", "zelkova"), "hornbeam_pale": ("Carpinus, light", "zelkova in a lit crown, underside", "zelkova"),
    "elm": ("alder or elm, dark, bug-eaten", "cherry, zelkova", "cherry"), "elm_twig": ("twig with three leaves", "cherry, zelkova", "cherry"), "box_twig": ("Buxus twigs", "box and inutsuge hedges", "box"),
    "plum": ("Prunus, crinkled, eaten", "ume, cherry, hydrangea in pots", "cherry"), "heart": ("Syringa, heart-shaped, dark", "lilac, akamegashiwa, katsura, dokudami (tone it)", "skunkvine"),
    "ivy": ("Hedera helix, white veins", "ivy (kizuta, hedera)", "ivy"), "ivy_young": ("Hedera, young and old leaves", "ivy on walls and as ground cover", "ivy"),
    "dogwood": ("Cornus, bowed veins", "hanamizuki, yamaboshi", "dogwood"), "cypress": ("scale-leaved sprays", "hinoki, sawara, conote hiba, kaizuka juniper", "nandina"),
    "dandelion": ("Taraxacum", "dandelion, butana, onitabirako", "plantain"), "dandelion_cut": ("Taraxacum, toothed", "dandelion, butana", "plantain"),
    "laurel": ("Prunus laurocerasus, spotted", "camphor, photinia, sakaki, tobera", "photinia"), "bindweed": ("heart-shaped climber", "hirugao, hekusokazura, yamanoimo, dokudami", "skunkvine"),
    "beech": ("Fagus, bug-eaten", "dogwood, enoki, broadleaf shrubs", "cherry"), "geranium": ("cut round leaves", "pelargonium in pots, gennoshoko, mugwort from afar", "geranium"),
    "hazel": ("Corylus", "hydrangea, mulberry, enoki", "hydrangea"), "hornbeam_old": ("Carpinus, yellowing, damaged", "a few old leaves between the green, fresh litter", "zelkova"),
    "hornbeam_yellow": ("Carpinus, yellow", "single yellow leaves, litter", "zelkova"), "hornbeam_dry": ("Carpinus, brown", "litter of last year", "zelkova"),
    "blade_wide": ("wide grass blades, one twisted", "susuki, chikarashiba, corn", "miscanthus"), "blade_short": ("short wide blades", "foxtail, mehishiba, chijimizasa", "grass"),
    "blade_lily": ("strap leaves", "janohige, yaburan, amaryllis in pots", "miscanthus"), "ear_dry": ("dry panicles", "dry ears of grass, seiban-morokoshi", "straw"), "ear_brome": ("brome with ears", "inumugi, kamojigusa", "grass"),
    "ear_awn": ("awned ears", "kamojigusa, chigaya buds", "grass"), "needles_dry": ("bundles of dry pine needles", "litter under pines", "straw"),
}
SPECIES["geranium"] = _sp(length=0.08, petiole=0.06, petiole_r=0.0013, wave=(0.002, 0.005), fold=(0.0, 0.15), droop=(0.0, 0.4), spacing=0.04, lay="spiral")
_scan = {}


def _decode(b):
    return np.asarray(Image.open(io.BytesIO(b.tobytes())))


def scan_leaf(name, i=0, scale=1.0, like=None, stalk=None, mean="like", spread=0.9, **change):
    """Leaf i of a scanned set (SCANS says what it is and what it can stand for) at its true size, the same kind of object as leaf(). Its stalk is in the picture (stalk = extra tube, metres);
    ivy, ivy_young and geranium have none: they get the tube of the species. `like` = species that gives the ranges of the bend and the August colour; mean = another
    colour, or None = as it was scanned (spring green, too bright for this town)."""
    if (name, i) not in _scan:
        with np.load(os.path.join(SRC, "scan_%s.npz" % name)) as z:
            i = i % int(z["n"])
            col, al, nt, gl, box = _decode(z["c%d" % i]), _decode(z["a%d" % i]), _decode(z["n%d" % i]), _decode(z["g%d" % i]), z["m%d" % i]
        m = Mat(np.dstack([col, al]), None, nt[..., :2], nt[..., 2].astype(np.float32) / 255, gl.astype(np.float32) / 255, name="scan_" + name)
        _scan[(name, i)] = (m, box, al)
    m, box, al = _scan[(name, i)]
    sp = dict(SPECIES[like or SCANS[name][2]])
    own = name in ("ivy", "ivy_young", "geranium")
    sp["petiole"] = stalk if stalk is not None else (sp["petiole"] if own else 0.0)
    sp.update(change)
    box = np.asarray(box, float) * scale
    H, W = al.shape
    py, px = (box[3] - box[1]) / H, (box[2] - box[0]) / W
    rows = []
    for k in np.flatnonzero((al > 110).any(1))[::-1]:
        x = np.flatnonzero(al[k] > 110)
        rows.append((box[3] - (k + 0.5) * py, box[0] + x[0] * px, box[0] + (x[-1] + 1) * px))
    m.under_gloss = sp["under_gloss"]
    lf = Leaf(m, box, rows, sp, "scan_%s%d" % (name, i))
    if mean is None:
        return lf
    if name in ("hornbeam_old", "hornbeam_yellow", "hornbeam_dry", "needles_dry", "ear_dry", "ear_brome", "ear_awn"):
        return tone(lf, None, spread, 0.85, gain=0.72) if isinstance(mean, str) else tone(lf, mean, spread)
    if not isinstance(mean, str):
        return tone(lf, mean, spread)
    own_mean = lf.mat.top[..., :3][al > 127].mean(0) / 255.0                      # a little of the difference between the leaves of a set stays
    t = np.array(sp["top"]) * 1.05
    return tone(lf, t * (1 + 0.25 * np.clip(own_mean / own_mean.mean() / (t / t.mean()) - 1, -0.4, 0.4)), spread)


def scan_set(name, **k):
    """All leaves of a scanned set."""
    return [scan_leaf(name, i, **k) for i in range(scan_names()[name])]


# name: (what it is, for which plants of the town it can stand)
MODELS = {
    "fern": ("sword fern, 4 plants", "inode, benishida, yabusotetsu"), "nettle": ("nettle, 6 stems", "shiso, karamushi, yabumao, mint in pots"),
    "dandelion": ("dandelion, 5 plants, 2 in flower", "dandelion, butana (few flowers in August)"), "vinca": ("Catharanthus, 6 plants with pink flowers", "nichinichisou in beds and pots (its true species)"),
    "dock": ("broad leaves, 5 rosettes, one leaf brown", "gishigishi, itadori shoots, young pokeweed"), "bermuda": ("Cynodon, 21 small pieces, green and dry", "gyougishiba (its true species), mehishiba"),
    "moss": ("12 single moss shoots", "sugigoke, haigoke"), "shrub2": ("dry thin shrub, 4", "dead twigs, bare shrub"), "shrub3": ("basil-like stems with seed heads, 4", "shiso going to seed, inokozuchi, holy basil"),
    "shrub4": ("leafy twigs in a row (one mesh)", "olive, pittosporum, tobera, small-leaved shrub"), "caladium": ("arrow leaves with pale veins", "taro-like pot plant, caladium, syngonium"),
    "grass1": ("grass, 17 plants, small to tall, some with ears", "verge grass, mown edge"), "grass2": ("half-dry grass, 5 tufts", "dry tufts in joints"),
    "sorrel": ("Oxalis, 11 pieces, one pink flower", "murasaki-katabami, katabami, clover"),
}
_model = {}


def model_names():
    """Plants of the library: {name: number of plants}."""
    out = {}
    for f in sorted(os.listdir(SRC)) if os.path.isdir(SRC) else []:
        if f.startswith("model_") and f.endswith(".npz"):
            with np.load(os.path.join(SRC, f)) as z:
                out[f[6:-4]] = int(z["n"])
    return out


def scan_model(name, i=0, gain=(1, 1, 1), sat=1.0, through=0.5):
    """A whole scanned plant (MODELS says what it can stand for) as a scene: metres, y up, foot at 0, 0, front to +z. gain and sat pull its colour to August."""
    key = (name, tuple(np.round(gain, 3)), sat, through)
    if key not in _model:
        with np.load(os.path.join(SRC, "model_%s.npz" % name)) as z:
            c = _decode(z["tex_c"]).astype(np.float32) / 255
            n, gl, al = _decode(z["tex_n"]), _decode(z["tex_g"]), _decode(z["tex_a"]).astype(np.float32) / 255
        g = c @ np.array([0.3, 0.59, 0.11], np.float32)
        c = np.clip((g[..., None] + (c - g[..., None]) * sat) * np.asarray(gain, np.float32), 0.012, 1)
        t = through * np.clip(0.4 + 0.6 * c[..., 1] / np.maximum(c[..., 0], 0.03) / 1.2, 0.2, 1.1)              # brown stems let less through
        m = Mat(np.dstack([c, al]), None, n[..., :2], t, gl.astype(np.float32) / 255, name="model_" + name)
        m.surf[..., 0] = np.maximum(m.surf[..., 0], 1)
        _model[key] = m
    with np.load(os.path.join(SRC, "model_%s.npz" % name)) as z:
        i = i % int(z["n"])
        return [Mesh(z["v%d" % i], z["f%d" % i].astype(np.int32), z["u%d" % i], _model[key])]


def wall_patch(leaves, width=0.5, height=0.5, n=130, seed=0, tip=(0, -1, 0), face=0.35, fan=0.5, depth=0.035, vines=5, vine_col=(0.30, 0.25, 0.17), scale=(0.65, 1.15), rough=0.22, **leaf_args):
    """Ivy, vines and climbers on a wall seen from the front: the leaves hang over each other like tiles, tips along `tip`, vines behind. The outline is ragged (rough = 0 .. 1).
    face = how far a leaf stands off the wall (radians), fan = how much the tips differ in direction."""
    rng = rng_of("wall", seed)
    T0 = unit(tip)
    out, k, tries = [], 0, 0
    nx, ny = max(3, int(width / 0.12)), max(3, int(height / 0.12))
    edge = rng.uniform(-1, 1, (ny + 3, nx + 3))
    pts = []
    for i in range(vines):
        x = width * 0.8 * ((i + rng.uniform(0.2, 0.8)) / vines - 0.5)
        st = stem((x, -height * 0.42, 0), (rng.normal(-0.5 * x / width, 0.15), 1, 0), height * rng.uniform(0.70, 0.88), 0.0022, 0.0009, wobble=0.55, n=30, seed=(seed, i))
        st.p[:, 0] = np.clip(st.p[:, 0], -width * 0.42, width * 0.42)
        out.append(st.tube(vine_col, kind="bark"))
        pts.append(st)
    seen = np.zeros((0, 2))
    while k < n and tries < n * 6:
        tries += 1
        q = rng.uniform(-0.5, 0.5, (5, 2))                                         # of five places the one with the most room: no heaps, no holes
        e = ndi.map_coordinates(edge, [(q[:, 1] + 0.5) * ny + 1, (q[:, 0] + 0.5) * nx + 1], order=1)
        q = q[np.minimum(0.5 - abs(q[:, 0]), 0.5 - abs(q[:, 1])) >= 0.05 + rough * (0.12 + 0.18 * e)]
        if not len(q):
            continue
        if len(seen):
            q = q[[np.argmax(((q[:, None] - seen[None]) ** 2 * [width ** 2, height ** 2]).sum(2).min(1))]]
        x, y = q[0]
        seen = np.vstack([seen, q[:1]])
        lf = leaves[int(rng.integers(len(leaves)))]
        a = rng.normal(0, fan)
        d = np.array([T0[0] * math.cos(a) - T0[1] * math.sin(a), T0[0] * math.sin(a) + T0[1] * math.cos(a), 0])
        tilt = face * rng.uniform(0.3, 1.6)
        D = unit(d * math.cos(tilt) + np.array([0, 0, 0.35 * math.sin(tilt)]))
        up = unit(np.array([0, 0, 1.0]) + np.array([-d[0], -d[1], 0]) * math.sin(tilt) * 0.8 + np.array([-d[1], d[0], 0]) * rng.normal(0, 0.28) + np.array([0, 0.18, 0]))
        s = rng.uniform(*scale) * (0.8 + 0.2 * rng.random())
        z = depth * (0.15 + 0.85 * rng.random() ** 0.7)
        R = frame_of(D, up)
        ms = stalked(lf, rng, s, **leaf_args)
        out += [m.frame(R, (x * width, y * height, z)) for m in ms]
        k += 1
    return out
