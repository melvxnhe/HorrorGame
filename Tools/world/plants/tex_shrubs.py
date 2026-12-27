"""tex_shrubs.py - pictures of the shrubs, hedges and conifers (family S): one set Plant_Shrubs, 2048 x 1024 (Color + Surf 5.3 MB in BC7).

    /home/user/bpyvenv/bin/python Tools/world/plants/tex_shrubs.py                  the whole set (about two minutes; repacks the picture)
    ... tex_shrubs.py photinia_f0 bark_pine                                          only these cells, at the places they have

Three kinds of cells:
  <species>_<leaf>      one flat leaf with its stalk, foot of the stalk at 0, 0: pl_shrubs.py cuts real leaves from it (a folded kite of two triangles, four or more for big leaves)
  <species>_f0, _t0     a shoot photographed from the front (f: a rosette that looks out of the clipped face) or from the side (t: a shoot that stands on top). The shoot is a template (SHOOTS):
                        pl_shrubs.py builds the SAME template leaf by leaf near the eye and lays this picture in its place further away, so the levels are the same plant
  sprays, needles, bark strips, brown inside of a hedge, web, flowers
Mean colours follow what stood here before (Nature_LeafAtlas and Nature_WildAtlas, brief: within 8 % for a plant as a whole); ratios between species: research/trees_shrubs.md chapter 7.
"""
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scipy import ndimage as ndi  # noqa: E402

import atlas as A  # noqa: E402
import flowers as F  # noqa: E402
import leaves as L  # noqa: E402
from atlas import Mat, Mesh, flatten  # noqa: E402,F401
from leaves import GOLDEN, fbm, frame_of, mix, noise, rng_of, smooth, unit  # noqa: E402

SET, SIZE = "Shrubs", (2048, 1024)


# ---------------------------------------------------------------- species: which leaves there are
# leaf set: name -> (species of leaves.py, seed, changes); ppm = pixels per metre of the leaf cells, sppm = of the shoot cells

def _oleander(seed, **k):
    d = dict(a=0.80, b=0.95, length=0.125, ratio=0.165, pairs=26, angle=1.15, arch=0.12, sec=0.00022, midrib=0.0016, quilt=0.00008, groove=0.0004, top=(0.185, 0.245, 0.115), vein=(0.44, 0.50, 0.26), vein_top=0.55,
             gloss=0.50, petiole=0.007, petiole_r=0.0013, lay="whorl", spacing=0.03, through=0.40, dust=0.4)
    d.update(k)
    return ("lance", seed, d)


OBLONG = [(0, 0), (0.05, 0.03), (0.30, 0.12), (0.70, 0.25), (0.93, 0.40), (1.0, 0.55), (0.96, 0.70), (0.74, 0.85), (0.38, 0.945), (0.10, 0.985), (0, 1)]         # red robin: long sides nearly parallel, short tip
AOKI = [(0, 0), (0.05, 0.03), (0.26, 0.13), (0.62, 0.29), (0.90, 0.45), (1.0, 0.58), (0.93, 0.71), (0.68, 0.84), (0.33, 0.93), (0.10, 0.98), (0, 1)]                 # widest beyond the middle, wedge foot

CAMELLIA = [(0, 0), (0.06, 0.02), (0.36, 0.09), (0.74, 0.21), (0.96, 0.35), (1.0, 0.45), (0.93, 0.59), (0.73, 0.73), (0.45, 0.85), (0.20, 0.925), (0.085, 0.965), (0, 1)]        # widest at the middle or below it, drawn out into a tip

SPECIES = {
    # the lacquered ones (camellia, aoki, yatsude, photinia, box) are dark and bluish; what makes them light is the sky on every third leaf (leaves "g", _gleam)
    "photinia": dict(ppm=1500, sppm=860, leaves={
        "a": ("photinia", 1, dict(points=OBLONG, ratio=0.35, teeth=58, tooth=0.0007, pairs=14, top=(0.112, 0.176, 0.072), vein=(0.40, 0.45, 0.22), vein_top=0.45, length=0.106)),
        "b": ("photinia", 2, dict(points=OBLONG, ratio=0.36, teeth=52, tooth=0.0007, pairs=13, top=(0.130, 0.198, 0.076), vein=(0.40, 0.45, 0.22), vein_top=0.45, length=0.092, wave=(0.001, 0.002))),
        "s": ("photinia", 5, dict(points=OBLONG, ratio=0.35, teeth=52, tooth=0.0007, pairs=13, top=(0.165, 0.194, 0.072), length=0.096, spots=16, age=0.35, tip_dry=0.8, chew=1.0, holes=1.0)),                     # leaf spot (goma-iro hanten-byo)
        "m": ("photinia", 7, dict(points=OBLONG, ratio=0.34, teeth=48, tooth=0.0006, pairs=13, top=(0.235, 0.170, 0.088), vein=(0.42, 0.20, 0.14), vein_top=0.6, under=(0.36, 0.28, 0.18), length=0.084, gloss=0.95, spots=0, holes=0)),       # half grown: bronze over green
        "n": ("photinia", 8, dict(points=OBLONG, ratio=0.32, teeth=44, tooth=0.0006, pairs=12, top=(0.350, 0.062, 0.078), vein=(0.50, 0.15, 0.13), under=(0.42, 0.15, 0.14), length=0.068, gloss=1.0, spots=0, holes=0, through=0.6, petiole_col=(0.42, 0.10, 0.10)))}),
    "camellia": dict(ppm=1870, sppm=1050, leaves={
        "a": ("photinia", 21, dict(points=CAMELLIA, length=0.058, ratio=0.50, teeth=22, tooth=0.0010, pairs=6, angle=0.95, arch=0.55, top=(0.090, 0.150, 0.070), gloss=1.0, petiole=0.006, wave=(0.0006, 0.0015))),
        "b": ("photinia", 22, dict(points=CAMELLIA, length=0.052, ratio=0.54, teeth=20, tooth=0.0010, pairs=6, angle=0.95, arch=0.55, top=(0.112, 0.178, 0.074), gloss=1.0, petiole=0.006)),
        "s": ("photinia", 23, dict(points=CAMELLIA, length=0.055, ratio=0.50, teeth=20, tooth=0.0010, pairs=6, top=(0.230, 0.230, 0.081), gloss=0.7, petiole=0.006, age=0.6, holes=3.0, chew=2.0, spots=6))}),
    "privet": dict(ppm=2000, sppm=1150, leaves={
        "a": ("photinia", 31, dict(a=0.62, b=0.55, tail=0.0, length=0.044, ratio=0.46, teeth=0, tooth=0.0, pairs=5, angle=0.85, arch=0.7, top=(0.168, 0.238, 0.100), gloss=0.62, petiole=0.003, petiole_r=0.0005, lay="opposite", dust=0.4)),
        "b": ("photinia", 32, dict(a=0.62, b=0.55, tail=0.0, length=0.036, ratio=0.50, teeth=0, tooth=0.0, pairs=5, angle=0.85, arch=0.7, top=(0.205, 0.285, 0.105), gloss=0.62, petiole=0.003, petiole_r=0.0005, lay="opposite"))}),
    "osmanthus": dict(ppm=1560, sppm=900, leaves={
        "a": ("photinia", 41, dict(a=0.80, b=0.85, tail=0.05, length=0.088, ratio=0.33, teeth=12, tooth=0.0004, tooth_from=0.5, pairs=9, angle=1.05, arch=0.45, quilt=0.00050, groove=0.0006, top=(0.150, 0.198, 0.092), gloss=0.55,
                                   petiole=0.009, wave=(0.002, 0.004), wave_n=(2.5, 4), dust=0.5, lay="opposite")),
        "s": ("photinia", 42, dict(a=0.80, b=0.85, tail=0.05, length=0.080, ratio=0.36, teeth=12, tooth=0.0004, tooth_from=0.5, pairs=9, angle=1.05, arch=0.45, quilt=0.00050, groove=0.0006, top=(0.235, 0.245, 0.105), gloss=0.45,
                                   petiole=0.009, wave=(0.002, 0.004), dust=0.5, stipple=2.0, tip_dry=1.0, chew=1.0, spots=6, age=0.3, lay="opposite"))}),
    "box": dict(ppm=3000, sppm=1500, leaves={
        "a": ("box", 1, dict(length=0.018, tooth=0.00018, top=(0.092, 0.142, 0.062))), "b": ("box", 2, dict(length=0.016, tooth=0.00018, top=(0.112, 0.166, 0.066))),
        "n": ("box", 3, dict(length=0.015, tooth=0.00015, top=(0.205, 0.268, 0.092), gloss=0.9))}),
    "azalea": dict(ppm=2000, sppm=1250, leaves={
        "a": ("azalea", 1, dict(length=0.044, ratio=0.36, top=(0.185, 0.245, 0.100))), "b": ("azalea", 2, dict(length=0.036, ratio=0.40, top=(0.205, 0.270, 0.108))),
        "s": ("azalea", 3, dict(length=0.042, ratio=0.37, top=(0.300, 0.315, 0.170), stipple=3.0, age=0.3, spots=4)),                                      # lace bug: bleached
        "n": ("azalea", 4, dict(length=0.032, ratio=0.38, top=(0.270, 0.345, 0.120), stipple=0, gloss=0.5))}),
    "aoki": dict(ppm=1250, sppm=680, leaves={
        "a": ("aoki", 1, dict(points=AOKI, teeth=8, tooth=0.0042, tooth_from=0.40, forward=0.9, length=0.158, ratio=0.38, top=(0.112, 0.206, 0.088), vein_top=0.42)),
        "b": ("aoki", 2, dict(points=AOKI, teeth=7, tooth=0.0040, tooth_from=0.42, forward=0.9, length=0.138, ratio=0.42, top=(0.134, 0.232, 0.092), vein_top=0.42)),
        "s": ("aoki", 3, dict(points=AOKI, teeth=8, tooth=0.0042, tooth_from=0.40, forward=0.9, length=0.150, ratio=0.38, top=(0.150, 0.215, 0.092), spots=5, age=0.35, tip_dry=1.2, holes=1.5, chew=1.5)),                              # black tips, torn: every old aoki
        "v": ("aoki", 4, dict(points=AOKI, teeth=8, tooth=0.0042, tooth_from=0.40, forward=0.9, length=0.142, ratio=0.40, top=(0.116, 0.200, 0.086)))}),                                                                      # with yellow flecks (fu-iri)
    "yatsude": dict(ppm=860, sppm=560, leaves={
        "a": ("maple", 1, dict(length=0.175, petiole=0.0, teeth=54, tooth=0.0022, tooth_kind="crenate", double=0.0, pairs=5, midrib=0.0024, sec=0.0008, vein_top=0.50, vein=(0.38, 0.45, 0.22), quilt=0.0006, under=(0.36, 0.43, 0.29),
                               lobes=dict(lobes=(0.86, 0.95, 0.99, 1.0, 0.99, 0.95, 0.86, 0.72, 0.72), angles=(-1.90, -1.26, -0.62, 0, 0.62, 1.26, 1.90, 2.56, -2.56), spread=(0.35, 0.36, 0.365, 0.365, 0.365, 0.36, 0.35, 0.33, 0.33),
                                          bay=0.30, sharp=1.55), top=(0.118, 0.198, 0.088), gloss=0.9, spots=2, holes=0.0, chew=0.0)),
        "b": ("maple", 2, dict(length=0.150, petiole=0.0, teeth=54, tooth=0.0020, tooth_kind="crenate", double=0.0, pairs=5, midrib=0.0022, sec=0.0008, vein_top=0.50, vein=(0.40, 0.47, 0.22), quilt=0.0006, under=(0.36, 0.43, 0.29),
                               lobes=dict(lobes=(0.84, 0.95, 1.0, 1.0, 0.95, 0.84, 0.68, 0.68), angles=(-1.75, -1.02, -0.34, 0.34, 1.02, 1.75, 2.48, -2.48), spread=(0.42,) * 6 + (0.36, 0.36), bay=0.33, sharp=1.55),
                               top=(0.140, 0.222, 0.092), gloss=0.9, spots=6, holes=1.5, chew=0.4, age=0.2))}),
    "oleander": dict(ppm=1300, sppm=800, leaves={"a": _oleander(1, top=(0.158, 0.222, 0.118)), "b": _oleander(2, length=0.105, ratio=0.19, top=(0.190, 0.258, 0.122)),
                                                 "s": _oleander(3, length=0.115, top=(0.400, 0.360, 0.120), age=0.9, spots=6, tip_dry=1.0)}),
    "nandina": dict(ppm=1870, sppm=1000, leaves={"a": ("nandina", 1, dict(length=0.050, top=(0.150, 0.225, 0.096))), "b": ("nandina", 2, dict(length=0.042, ratio=0.36, top=(0.180, 0.256, 0.102))),
                                                 "s": ("nandina", 3, dict(length=0.046, top=(0.370, 0.235, 0.110), vein=(0.45, 0.32, 0.18)))}),
}
# the sky in a waxy leaf (leaf "g"): how strongly it is painted, what share of the leaves of a shoot has it. Azalea none.
GLEAM = {"camellia": (0.86, 0.36), "aoki": (0.80, 0.34), "photinia": (0.70, 0.28), "yatsude": (0.62, 0.40), "box": (0.62, 0.26), "osmanthus": (0.46, 0.22), "privet": (0.50, 0.22), "oleander": (0.38, 0.22)}
SKY = (0.560, 0.650, 0.690)
for _sp_ in GLEAM:
    SPECIES[_sp_]["leaves"]["g"] = SPECIES[_sp_]["leaves"]["a"]
_leaf = {}


def leaf(sp, k, ppm=None):
    """The Leaf object of a species for photographs with ppm pixels per metre."""
    ppm = ppm or SPECIES[sp]["ppm"]
    key = (sp, k, ppm)
    if key not in _leaf:
        base, seed, ch = SPECIES[sp]["leaves"][k]
        ch = dict(ch)
        if k != "s":                                                                 # one picture stands for hundreds of leaves: a bite or a hole in it would be seen hundreds of times. They belong to the leaf "s"
            ch.update(chew=0.0, holes=0.0, spots=0.0)
        ch.setdefault("length_sd", 0.0)
        ch.setdefault("ratio_sd", 0.0)
        ch.setdefault("sabre", 0.05)
        lf = _green(L.leaf(base, "S%s" % seed, ppm, **ch), VIVID.get(k, 1.0), sp in GLEAM)
        if (sp, k) == ("aoki", "v"):
            lf = _flecks(lf)
        if k == "g":
            lf = _gleam(lf, sp)
        _leaf[key] = lf
    return _leaf[key]


VIVID = {"s": 0.6, "m": 0.0, "n": 0.7}                                      # how far _green goes for sick, bronze and fresh leaves


def _green(lf, k, waxy=False):
    """Pulls the green parts of a leaf to a fuller green (G : R about 1.45): after dust, sun and the smear of the picture the plain values read as grey-brown beside the plants of before.
    Brown edges, spots and red leaves stay."""
    if k <= 0:
        return lf
    m = lf.mat
    pics = []
    for a in (m.top, m.under):
        t = a.astype(np.float32) / 255
        w = (smooth(0.92, 1.14, t[..., 1] / np.maximum(t[..., 0], 0.02)) * k)[..., None]
        t[..., :3] *= 1 + w * np.array((-0.12, 0.12, 0.02) if waxy else (-0.11, 0.18, -0.13), np.float32)
        pics.append(t)
    n = Mat(pics[0], pics[1][..., :3], None, 0.5, 0.5, m.relief, m.under_gloss, m.name + "g%.1f" % k)
    n.surf = m.surf
    return L.Leaf(n, lf.box, lf.rows, lf.sp, lf.name + "g")


def _gleam(lf, sp):
    """The sky mirrored in one half of a lacquered leaf: a hard-edged patch between midrib and rim, broken by the side veins, brighter at the rim side; a weak second one on the other half. The light of the game has no
    direction outside of the sun, so what tells a camellia from a mulberry must be in the picture. The right half has it; meshes mirror the leaf so that the half that looks up has it."""
    k0 = GLEAM[sp][0]
    m = lf.mat
    t = m.top.astype(np.float32) / 255
    h, w = t.shape[:2]
    x0, y0, x1, y1 = lf.box
    x, y = np.meshgrid(x0 + (np.arange(w) + 0.5) / w * (x1 - x0), y1 - (np.arange(h) + 0.5) / h * (y1 - y0))
    rng = rng_of("gleam", sp)
    n1, n2 = fbm(rng, h, w, h / 7, 3), fbm(rng, h, w, h / 16, 2, cell_x=w / 3)
    nx, ny = m.surf[..., 0] / 127.5 - 1, m.surf[..., 1] / 127.5 - 1
    if sp == "yatsude":                                                     # every lobe has its own bend: a streak beside each of the large ribs
        r, a = np.hypot(x, y) / lf.length, np.arctan2(x, y)
        s = np.zeros((h, w), np.float32)
        lob = lf.sp["lobes"]
        for an, le, q in zip(lob["angles"], lob["lobes"], (0.5, 0.0, 0.8, 0.3, 1.0, 0.6, 0.9, 0.4, 0.0)):
            d = np.angle(np.exp(1j * (a - an))) * r                         # metres beside the rib, in lengths
            c = 0.055 + 0.022 * np.sin(9 * r + an * 3) + 0.02 * n1
            s = np.maximum(s, q * np.exp(-((d - c) / 0.036) ** 2) * smooth(0.22, 0.36, r / le) * smooth(0.93, 0.72, r / le))
        i = s + 0.30 * n2 + 0.55 * (nx + ny)
        k = smooth(0.22, 0.52, i) * smooth(0.10, 0.40, s)
    else:
        rows = lf.rows
        half = np.interp(y, rows[:, 0], rows[:, 2])
        other = np.interp(y, rows[:, 0], -rows[:, 1])
        ty = y / lf.length
        u, v = x / np.maximum(half, 1e-5), -x / np.maximum(other, 1e-5)
        e = np.sin(math.pi * np.clip((ty + 0.05 * n1 - 0.08) / 0.84, 0, 1)) ** 0.8                     # a lens: it runs out in a point at both ends
        lens = smooth(0.0, 0.10, 0.74 * e * (0.76 + 0.24 * n1) - (0.86 - u)) * smooth(0.90, 0.80, u) * smooth(0.04, 0.12, u)
        ribs = 0.5 + 0.5 * np.clip((0.75 * nx + 0.66 * ny) * 4.0, -1, 1)                               # between two side veins the blade is a cushion: one side of it shines, the groove does not
        k = lens * smooth(0.10, 0.62, ribs + 0.35 * n2 + 0.30 * n1) * (0.80 + 0.20 * n2)
        k = np.maximum(k, 0.26 * smooth(0.0, 0.25, 0.40 * e * (0.8 + 0.4 * n2) - np.abs(v - 0.62)) * smooth(0.1, 0.7, ribs))
    sky = np.asarray(SKY, np.float32) * (0.94 + 0.10 * n1)[..., None]
    c = mix(t[..., :3], sky, k0 * k)
    n = Mat(np.dstack([c, t[..., 3]]), m.under[..., :3], None, 0.5, 0.5, m.relief, m.under_gloss, m.name + "sky")
    n.surf = m.surf
    return L.Leaf(n, lf.box, lf.rows, lf.sp, lf.name + "sky")


CUT = {"photinia": ("a", 0.60), "camellia": ("a", 0.62), "privet": ("a", 0.60), "osmanthus": ("a", 0.55)}


def cut_leaf(sp):
    """A leaf that the shears took: ends in a slanting edge that dried brown."""
    k, at = CUT[sp]
    lf = leaf(sp, k)
    m = lf.mat
    t, un = m.top.astype(np.float32) / 255, m.under.astype(np.float32) / 255
    h, w = t.shape[:2]
    x0, y0, x1, y1 = lf.box
    x, y = np.meshgrid(x0 + (np.arange(w) + 0.5) / w * (x1 - x0), y1 - (np.arange(h) + 0.5) / h * (y1 - y0))
    e = at * lf.length + 0.45 * x + 0.0006 * np.sin(x * 2600) - y                  # metres inside the cut
    for p in (t, un):
        p[..., :3] = mix(mix(p[..., :3], (0.42, 0.36, 0.14), 0.75 * smooth(0.0060, 0.0024, e)), (0.24, 0.150, 0.085), smooth(0.0030, 0.0014, e))
    t[..., 3] *= smooth(-0.0002, 0.0002, e)
    n = Mat(t, un[..., :3], None, 0.5, 0.5, m.relief, m.under_gloss, m.name + "cut")
    n.surf = m.surf
    r = lf.rows[lf.rows[:, 0] < at * lf.length + 0.2 * lf.width]
    return L.Leaf(n, lf.box, r, lf.sp, lf.name + "cut")


def _flecks(lf):
    """Yellow flecks and one blotch along the midrib (Aucuba japonica 'Variegata', the common garden form)."""
    m = lf.mat
    t = m.top.astype(np.float32) / 255
    h, w = t.shape[:2]
    rng = rng_of("flecks", 3)
    k = smooth(0.42, 0.55, fbm(rng, h, w, h / 26, 3)) * 0.85
    y, x = np.mgrid[0:h, 0:w]
    k = np.maximum(k, smooth(0.16, 0.30, fbm(rng, h, w, h / 9, 3, cell_x=w / 9) - np.abs(x / w - 0.53) * 1.5))
    c = mix(t[..., :3], (0.52, 0.50, 0.17), k)
    n = Mat(np.dstack([c, t[..., 3]]), m.under[..., :3], None, 0.5, 0.5, m.relief, m.under_gloss, m.name + "v")
    n.surf = m.surf
    return L.Leaf(n, lf.box, lf.rows, lf.sp, lf.name + "v")


# ---------------------------------------------------------------- shoots as templates (one geometry for photograph and mesh)

class Shoot:
    """A twig with leaves in its own frame: foot at 0, 0, 0, axis +y. leaves: [(leaf key, R 3x3 (x across, y along the leaf, z its upper side), foot, scale, fold, droop)], twig: points and radii."""

    def __init__(self, sp, twig, r0, r1, leaves, col, col1):
        self.sp, self.twig, self.r0, self.r1, self.leaves, self.col, self.col1 = sp, np.asarray(twig, float), r0, r1, leaves, col, col1

    def scene(self, tilt=0.0, ppm=None):
        """Meshes for the photograph; tilt = the axis comes this far (radians) out of the picture to the eye."""
        out = [L.tube(self.twig, self.r0, self.r1, self.col, self.col1, sides=6, kind="bark")] if self.r0 > 0 else []
        for i, (k, R, p, s, fold, droop, mir) in enumerate(self.leaves):
            lf = leaf(self.sp, k, ppm)
            rng = rng_of("shootleaf", self.sp, i)
            v = rng.normal(1, 0.06)
            ms = L.stalked(lf, rng, s, pitch=0.0, tint=0.0, fold=fold, droop=droop, curl=0.0, twist=float(rng.normal(0, 0.06)), sabre=0.0, mirror=mir)
            out += [m.tint((v * 1.02, v, v * 0.98)).frame(R, p) for m in ms]
        return A.moved(out, axis=(1, 0, 0), angle=tilt) if tilt else out


def rosette(sp, keys, n, length, seed, open_=(1.30, 0.45), sizes=(0.95, 1.0, 0.62), lay=None, r0=0.0018, r1=0.0011, fold=(0.12, 0.42), droop=(0.10, 0.55), col=(0.31, 0.25, 0.17), col1=(0.36, 0.38, 0.17), start=0.30,
            tips=None, bend=0.0, skip=0.0):
    """n leaves round the upper part of a twig: open_ = angle to the axis at the lowest and the last leaf, sizes along it. keys = string of leaf names to choose from; tips = names of the last leaves."""
    rng = rng_of("rosette", sp, seed)
    lay = lay or L.SPECIES[SPECIES[sp]["leaves"][keys[0]][0]]["lay"]
    k = np.linspace(0, 1, 7)
    side = rng.uniform(0, 6.283)
    P = np.stack([bend * length * k ** 2 * math.cos(side), k * length, bend * length * k ** 2 * math.sin(side)], 1)
    out = []
    per = {"opposite": 2, "whorl": 3}.get(lay, 1)
    nodes = max(1, round(n / per))
    for i in range(nodes):
        t = i / max(1, nodes - 1)
        y = start + (1 - start) * t ** 0.85
        p = np.array([np.interp(y, k, P[:, j]) for j in range(3)])
        for q in range(per):
            if rng.random() < skip:
                continue
            a = (i * GOLDEN if per == 1 else i * math.pi / per + q * 2 * math.pi / per) + rng.normal(0, 0.14) + seed
            o = np.array([math.cos(a), 0, math.sin(a)])
            an = (open_[0] + (open_[1] - open_[0]) * t ** 1.2) * rng.uniform(0.85, 1.15)
            d = unit(np.array([0, 1, 0]) * math.cos(an) + o * math.sin(an) + rng.normal(0, 0.05, 3))
            up = np.array([0, 1, 0]) * math.sin(an) - o * math.cos(an) + rng.normal(0, 0.10, 3)
            s = float(np.interp(t, np.linspace(0, 1, len(sizes)), sizes)) * rng.uniform(0.88, 1.10)
            names = tips if tips and t > 0.72 else keys
            out.append((names[int(rng.integers(len(names)))], frame_of(d, up), p + o * r0 * 0.5, s, float(rng.uniform(*fold)), float(rng.uniform(*droop)), False))
    if sp in GLEAM:                                                          # the leaves that look to the sky and outwards carry it
        look = unit((0.0, 0.60, 0.80))
        can = [i for i, q in enumerate(out) if q[0] in "ab"]
        can.sort(key=lambda i: -float(np.dot(out[i][1][:, 2], look)))
        for i in can[:max(1, round(GLEAM[sp][1] * len(out)))] if can else ():
            q = out[i]
            out[i] = ("g", *q[1:6], bool(q[1][1, 0] > 0))
    return Shoot(sp, P, r0, r1, out, col, col1)


RED = (0.36, 0.105, 0.095)
SHOOTS = {
    # f = out of the clipped face, t = regrowth since the June cut
    "photinia_f0": rosette("photinia", "aaabbs", 9, 0.080, 1, fold=(0.10, 0.34), droop=(0.15, 0.60)), "photinia_f1": rosette("photinia", "aabb", 8, 0.065, 2, open_=(1.40, 0.70), fold=(0.10, 0.34), droop=(0.15, 0.60)),
    "photinia_t0": rosette("photinia", "mmbmn", 10, 0.170, 3, open_=(1.05, 0.30), sizes=(0.9, 1.0, 0.7), tips="nn", start=0.22, r0=0.0024, r1=0.0012, col=RED, col1=RED, fold=(0.25, 0.6), droop=(0.2, 0.8)),
    "camellia_f0": rosette("camellia", "aab", 9, 0.090, 1, lay="spiral", open_=(1.25, 0.60), start=0.15, sizes=(0.9, 1.0, 0.8)),
    "camellia_f1": rosette("camellia", "aabbas", 9, 0.080, 2, lay="spiral", open_=(1.35, 0.80), start=0.10, sizes=(1.0, 1.0, 0.75)),
    "camellia_t0": rosette("camellia", "bb", 9, 0.150, 3, lay="spiral", open_=(1.05, 0.40), start=0.10, sizes=(0.9, 1.0, 0.55), r0=0.0020, col1=(0.42, 0.33, 0.16)),
    "privet_f0": rosette("privet", "aab", 10, 0.070, 1, lay="opposite", open_=(1.25, 0.55), start=0.10, sizes=(0.9, 1.0, 0.7), r0=0.0013, r1=0.0008),
    "privet_t0": rosette("privet", "abb", 16, 0.170, 2, lay="opposite", open_=(1.05, 0.40), start=0.08, sizes=(0.85, 1.0, 0.8, 0.45), r0=0.0014, r1=0.0007, col1=(0.40, 0.42, 0.20), bend=0.12),
    "osmanthus_f0": rosette("osmanthus", "aaaaaaaaaaaas", 12, 0.080, 1, lay="opposite", open_=(1.30, 0.55), start=0.15),
    "osmanthus_t0": rosette("osmanthus", "aa", 10, 0.150, 2, lay="opposite", open_=(1.00, 0.35), start=0.15, sizes=(0.8, 0.9, 0.6), col1=(0.40, 0.42, 0.20)),
    "azalea_f0": rosette("azalea", "aabb", 12, 0.030, 1, open_=(1.45, 0.45), sizes=(1.0, 1.0, 0.55), r0=0.0013, r1=0.0010, tips="bn"),
    "azalea_f1": rosette("azalea", "aabs", 10, 0.030, 2, open_=(1.50, 0.70), sizes=(1.0, 0.9, 0.7), r0=0.0013, r1=0.0010),
    "azalea_t0": rosette("azalea", "bn", 14, 0.080, 3, open_=(1.15, 0.35), sizes=(0.8, 0.95, 1.0, 0.55), r0=0.0012, r1=0.0008, start=0.15, col1=(0.40, 0.36, 0.18), tips="n"),
    "aoki_f0": rosette("aoki", "aabs", 8, 0.090, 1, lay="opposite", open_=(1.45, 0.60), sizes=(1.0, 1.0, 0.55), r0=0.0040, r1=0.0034, col=(0.25, 0.34, 0.12), col1=(0.29, 0.40, 0.15), droop=(0.25, 0.9)),
    "aoki_v0": rosette("aoki", "vvva", 8, 0.090, 4, lay="opposite", open_=(1.45, 0.65), sizes=(1.0, 0.95, 0.55), r0=0.0040, r1=0.0034, col=(0.25, 0.34, 0.12), col1=(0.29, 0.40, 0.15), droop=(0.25, 0.9)),
    "oleander_f0": rosette("oleander", "aabs", 15, 0.170, 1, lay="whorl", open_=(1.15, 0.22), start=0.18, sizes=(0.95, 1.0, 0.75), r0=0.0028, r1=0.0018, col1=(0.36, 0.42, 0.19), fold=(0.1, 0.3), droop=(0.1, 0.5)),
}
TILT = {"f": 0.95, "t": 0.30, "v": 0.95}


def tilt_of(name):
    return 0.45 if name.startswith("oleander") else TILT[name.split("_")[1][0]]


def pinna(seed, n=5, length=0.125):
    """One fifth of a nandina leaf: leaflets in opposite groups on a fine stalk, flat."""
    def part(rng, scale):
        return L.pinnate([leaf("nandina", "a", 1300), leaf("nandina", "b", 1300)] + ([leaf("nandina", "s", 1300)] if rng.random() < 0.25 else []), pairs=1, length=0.030 * scale, seed=int(rng.integers(1 << 30)), r=0.0005,
                         col=(0.38, 0.24, 0.16), angle=1.05, stalk=0.85, sag=0.1, sizes=(0.80, 0.8), droop=0.3)
    return L.pinnate([part], pairs=2, length=length, seed=("pinna", seed), r=0.0007, col=(0.36, 0.26, 0.16), angle=0.95, stalk=0.22, sizes=(0.95, 0.85), sag=0.2)


# ---------------------------------------------------------------- juniper, pine

def juniper(seed, dead=0.0, grey=0.0, ends=84, height=0.125, thick=0.0029, col=(0.122, 0.200, 0.084), tip=(0.315, 0.420, 0.140)):
    """Spray of Kaizuka: cords covered with scale leaves that fork again and again and all rise, like coral or a flame; the last centimetre is the lightest. dead: brown, bare, half of the cords gone."""
    rng = rng_of("juniper", seed, dead)
    out = []
    todo = [(np.zeros(3), np.array((0, 1.0, 0)), height * (0.24 if dead else 0.10), 0)]
    if dead:
        ends, height, thick, col, tip = 26, 0.135, 0.0027, tuple(np.array((0.300, 0.190, 0.108)) * (1 - grey) + np.array((0.225, 0.195, 0.160)) * grey), tuple(np.array((0.380, 0.265, 0.165)) * (1 - grey) + np.array((0.300, 0.265, 0.220)) * grey)
    n = 1
    while todo:
        p, d, ln, lvl = todo.pop(0)
        last = n >= ends or lvl > (5 if dead else 7)
        f = max(0.0, 1 - p[1] / height)
        if last:
            ln = ((0.030 + 0.030 * f) if dead else (0.017 + 0.026 * f)) * rng.uniform(0.70, 1.30)
        k = max(6, int(ln / 0.0021))
        st = L.stem(p, d, ln, thick * 0.55, thick * (0.40 if last else 0.50), wobble=0.45, n=k, seed=(seed, len(out)), towards=(0, 1, 0.12), light=0.55 if dead else 0.40)
        i = np.arange(k)
        r = st.r * (1 + 0.24 * np.where(i % 2, 1, -1)) * (np.minimum(1, (k - i) / 2.2) if last else 1)
        v = rng.uniform(0.80, 1.18)
        c0 = np.asarray(col) * v * (0.80 + 0.35 * (p[1] / height))
        c1 = np.asarray(tip) * rng.uniform(0.85, 1.12) if last else c0 * 1.08
        g = np.clip((np.linspace(0, 1, k) * ln - (ln - 0.016)) / 0.016, 0, 1)[:, None] if last else np.linspace(0, 1, k)[:, None]
        c = c0 * (1 - g) + c1 * g
        m = L.tube(st.p, 0, 0, (1, 1, 1), sides=6, radii=np.maximum(r, 1e-4), mat=F._solid(0.30), through=0.30)
        m.col[:, :3] = np.repeat(c, 7, 0)
        out.append(m)
        if not dead and lvl > 0:                                                                  # short side cords all along: coral, not a brush
            for j in range(int(ln / (0.0060 if last else 0.0050) * rng.uniform(0.7, 1.2))):
                q, T, _ = st.at(ln * rng.uniform(0.10, 0.80))
                S = unit(np.cross(T, (0.1, 0.1, 1)))
                a = rng.uniform(0, 6.283)
                e = unit(T + (S * math.cos(a) + np.cross(S, T) * math.sin(a) * 0.8) * rng.uniform(0.40, 0.80))
                lb = rng.uniform(0.008, 0.019)
                kb = 5
                sb = L.stem(q, e, lb, thick * 0.46, thick * 0.38, wobble=0.3, n=kb, seed=(seed, len(out), j), towards=(0, 1, 0.1), light=0.5)
                mb = L.tube(sb.p, 0, 0, (1, 1, 1), sides=5, radii=np.asarray(sb.r) * np.array((1, 1.15, 0.95, 1.1, 0.55)), mat=F._solid(0.30), through=0.30)
                gb = np.linspace(0.1, 1, kb)[:, None]
                mb.col[:, :3] = np.repeat(np.asarray(col) * v * (1 - gb) + np.asarray(tip) * rng.uniform(0.80, 1.10) * gb, 6, 0)
                out.append(mb)
        if last:
            continue
        m = 3 if rng.random() < (0.55 if dead else 0.80) else 2
        n += m - 1
        a0 = rng.uniform(0, 6.283)
        for j in range(m):
            a = a0 + j * 2 * math.pi / m + rng.normal(0, 0.3)
            t = rng.uniform(0.62, 1.0) if j else 1.0
            q, T, _ = st.at(ln * t)
            S = unit(np.cross(T, (0.1, 0.1, 1)))
            o = S * math.cos(a) + np.cross(S, T) * math.sin(a) * 0.75
            todo.append((q, unit(T + o * (rng.uniform(0.45, 0.80) if dead else rng.uniform(0.30, 0.74))), height * rng.uniform(0.12, 0.20), lvl + 1))
    return out


def flame(seed, height=0.31, rad=0.060, n=34):
    """A whole tongue of the Kaizuka seen from the side: sprays round a spindle, all pointing along it, light tips, dark clefts between them. Body of the tongues and all there is of them further away."""
    rng = rng_of("flame", seed)
    sprays = [juniper(200 + i, ends=26, height=0.095, thick=0.0033) for i in range(4)]
    out = []
    for i in range(n):
        t = i / (n - 1.0)
        a = i * GOLDEN + rng.normal(0, 0.2)
        r = rad * math.sin(math.pi * (0.06 + 0.90 * t ** 0.75)) ** 0.8
        p = np.array((math.cos(a) * r, (height - 0.095) * t + 0.004, math.sin(a) * r * 0.8))
        k = 0.34 * smooth(0.0, 0.25, t) * (1 - 0.65 * t)
        d = unit((math.cos(a) * k + 0.10 * math.sin(3 * t + seed), 1.0, math.sin(a) * k))
        out += [m.frame(frame_of(d, (rng.normal(0, 0.7), 0.1, 1.0)), p) for m in A.moved(sprays[i % 4], scale=float(rng.uniform(0.82, 1.12)))]
    return out


def juniper_needle(seed):
    """Prickly juvenile shoots after a hard cut: needles of 8 mm all round, bluish, on one forked twig."""
    rng = rng_of("jneedle", seed)
    out = [L.tube([(0, 0, 0), (0.001, 0.02, 0), (0, 0.045, 0)], 0.0016, 0.0012, (0.27, 0.23, 0.14), sides=6, kind="bark")]
    for k in range(9):
        a = (k - 4) * 0.20 + rng.normal(0, 0.06)
        y0 = 0.012 + 0.0035 * (8 - 2 * abs(k - 4))
        ln = (0.115 - 0.010 * abs(k - 4)) * rng.uniform(0.85, 1.05) - y0 * 0.6
        ms = F.needles(n=int(ln * 750), length=0.0105, seed=(seed, k), twig=ln, width=0.0018, pairs=False, col=(0.140, 0.212, 0.112), tip=(0.23, 0.32, 0.16), cone=(0.45, 1.05), old=0.03, bark=(0.27, 0.25, 0.14))
        out += A.moved(A.moved(ms, axis=(0, 0, 1), angle=-a), (0, y0, rng.uniform(-0.008, 0.008)))
    return out


def pine_fan(seed, old=0.04, n=84, length=0.105):
    return F.needles(n=n, length=length, seed=("fan", seed), spread=1.0, twig=0.055, width=0.0023, pairs=True, col=(0.170, 0.262, 0.078), tip=(0.330, 0.425, 0.125), cone=(0.12, 1.05), old=old, bark=(0.32, 0.23, 0.15))


def pine_star(seed):
    ms = F.needles(n=100, length=0.100, seed=("star", seed), spread=1.0, twig=0.028, width=0.0024, pairs=True, col=(0.178, 0.272, 0.080), tip=(0.340, 0.430, 0.130), cone=(0.20, 1.45), old=0.03)
    bud = L.tube([(0, 0.026, 0), (0, 0.034, 0), (0, 0.047, 0)], 0, 0, (0.62, 0.50, 0.40), (0.55, 0.38, 0.26), radii=[0.0032, 0.0040, 0.0008], sides=8)
    return A.moved(ms + [bud], axis=(1, 0, 0), angle=1.45)


def pine_twigs(seed):
    """What carries a pad: a flat fan of grey crooked twigs, forked and forked again, old needle scars, a few brown needles left."""
    rng = rng_of("ptwig", seed)
    out = []
    todo = [((0.0, 0.0, 0.0), 0.0, 0.110, 0.0052, 0)]
    while todo:
        p, a, ln, r, lvl = todo.pop(0)
        s = L.stem(p, (math.sin(a), math.cos(a), rng.normal(0, 0.10)), ln, r, r * 0.62, wobble=0.9, zigzag=0.22, seed=(seed, len(out)))
        g = rng.uniform(0.80, 1.20)
        out.append(s.tube(np.array((0.270, 0.225, 0.190)) * g, np.array((0.330, 0.270, 0.215)) * g, kind="bark", sides=6))
        if lvl >= 3:
            continue
        for sd in ((-1, 1) if lvl else (-1, 0, 1)):
            q, T, _ = s.at(ln * (rng.uniform(0.55, 1.0) if sd else 1.0))
            todo.append((q, a + sd * rng.uniform(0.35, 0.70) + rng.normal(0, 0.08), ln * rng.uniform(0.62, 0.82), r * 0.62, lvl + 1))
    return out


# ---------------------------------------------------------------- the brown inside, web, flowers, berries

def inside(seed, w=0.36, h=0.36, leaves=()):
    """What lies behind 10 cm of green: grey twigs that fork outwards, dead leaves caught in them."""
    rng = rng_of("inside", seed)
    out = []
    for i in range(46):
        x, y = rng.uniform(-0.04, w + 0.04), rng.uniform(-0.12, h * 0.9)
        d = unit((rng.normal(0, 0.55), 1.0, rng.uniform(0.0, 0.6)))
        ln = rng.uniform(0.12, 0.30)
        s = L.stem((x, y, rng.uniform(-0.06, 0.0)), d, ln, rng.uniform(0.0016, 0.0042), 0.0009, wobble=0.9, zigzag=0.10, seed=(seed, i))
        g = rng.uniform(0.75, 1.2)
        out.append(s.tube(np.array((0.235, 0.185, 0.135)) * g, np.array((0.27, 0.21, 0.15)) * g, kind="bark", sides=6))
        for k in range(int(rng.integers(2, 5))):
            q, T, _ = s.at(ln * rng.uniform(0.25, 1.0))
            b = L.stem(q, unit(T + rng.normal(0, 0.75, 3)), ln * rng.uniform(0.25, 0.55), 0.0013, 0.0006, wobble=0.8, n=10, seed=(seed, i, k))
            out.append(b.tube(np.array((0.24, 0.185, 0.13)) * g, kind="bark", sides=5))
    ls = [leaf("photinia", "a", 935), leaf("camellia", "a", 935), leaf("privet", "a", 935)]
    ls = [L.tone(q, c, 0.8) for q in ls for c in ((0.27, 0.185, 0.105), (0.115, 0.125, 0.055), (0.125, 0.150, 0.062), (0.105, 0.130, 0.055))]
    for i in range(175):
        lf = ls[int(rng.integers(len(ls)))]
        m = lf.mesh(3, 5, rng.uniform(0.6, 1.0), seed=i, tint=(rng.uniform(0.7, 1.05),) * 3)
        R = frame_of(unit(rng.normal(0, 1, 3) * (1, 1, 0.5)), (rng.normal(0, 0.5), rng.normal(0, 0.5), 1))
        out.append(m.frame(R, (rng.uniform(-0.02, w + 0.02), rng.uniform(-0.02, h + 0.02), rng.uniform(-0.05, 0.03) if i % 3 else -0.07)))
    return out


def web(seed, n=128):
    """Dusty sheet web of a funnel spider (tana-ami): grey gauze with holes, crumbs and a dead leaf; soft edge torn along a few threads."""
    rng = rng_of("web", seed)
    y, x = np.mgrid[0:n, 0:n] / (n - 1.0) * 2 - 1
    a, r = np.arctan2(y, x), np.hypot(x, y)
    lim = 0.70 + 0.13 * np.sin(a * 2 + 0.6) + 0.10 * np.sin(a * 3 + 2.2) + 0.05 * np.sin(a * 7)
    th = np.zeros((n, n))
    for i in range(110):                                                    # threads: short crooked chords, laid over each other until they are felt
        t, d, c0 = rng.uniform(0, math.pi), rng.normal(0, 0.40), rng.normal(0, 0.35)
        u, v = x * math.cos(t) + y * math.sin(t), -x * math.sin(t) + y * math.cos(t)
        th = np.maximum(th, np.exp(-(((u - d - 0.05 * np.sin(v * 4 + i)) * n / 2) / 0.62) ** 2) * smooth(0.75, 0.35, np.abs(v - c0)) * rng.uniform(0.5, 1.0))
    q = r / lim
    felt = smooth(0.05, 0.40, fbm(rng, n, n, n / 9, 4) + 0.62 - 1.15 * q)   # closed in the middle, ragged holes outwards
    net = th * smooth(1.05, 0.80, q)
    al = np.clip(np.maximum(felt, net), 0, 1) * smooth(1.10, 0.98, q)
    c = np.full((n, n, 3), (0.205, 0.200, 0.172), np.float32) * (0.62 + 0.22 * fbm(rng, n, n, 9, 3) + 0.22 * th)[..., None]
    crumbs = smooth(0.66, 0.80, noise(rng, n, n, 5) * 0.5 + 0.5) * felt
    c = mix(c, (0.15, 0.11, 0.07), crumbs * 0.85)
    return {"albedo": c, "normal": np.dstack([fbm(rng, n, n, 14, 3) * 0.25] * 2), "through": 0.45, "gloss": 0.08, "alpha": np.maximum(al, crumbs)}


def berries(seed):
    """Green panicle of the nandina in August."""
    rng = rng_of("berries", seed)
    st = L.stem((0, 0, 0), (0, 1, 0), 0.20, 0.0018, 0.0009, wobble=0.25, seed=(seed, "b"))
    out = [st.tube((0.42, 0.30, 0.18), kind="green")]
    for i in range(16):
        t = 0.15 + 0.85 * i / 15
        p, T, _ = st.at(0.20 * t)
        a = i * GOLDEN
        d = unit(T * 0.55 + np.array([math.cos(a), 0.0, math.sin(a)]) * 0.85)
        ln = 0.062 * (1 - 0.75 * t) + 0.010
        s = L.stem(p, d, ln, 0.0009, 0.0005, sag=0.5, n=8, seed=(seed, i))
        out.append(s.tube((0.42, 0.32, 0.18), sides=5))
        for k in range(max(2, int(ln / 0.0085))):
            q, T2, _ = s.at(ln * (0.25 + 0.75 * (k + 0.5) / max(2, int(ln / 0.0085))))
            c = q + unit(rng.normal(0, 1, 3)) * 0.0055
            g = np.array((0.235, 0.320, 0.115)) * rng.uniform(0.85, 1.15) if rng.random() < 0.85 else np.array((0.42, 0.30, 0.13))
            out.append(L.tube([q, c], 0.0004, 0.0004, (0.40, 0.34, 0.18), sides=4))
            out.append(F.ball(c, 0.0033, g))
    return out


def oleander_flowers(seed):
    """Cluster of a pink kyochikuto: open flowers, buds, two wilted ones."""
    rng = rng_of("olea", seed)
    pk = dict(points=[(0, 0), (0.16, 0.10), (0.48, 0.34), (0.90, 0.68), (1.0, 0.84), (0.78, 0.97), (0.36, 1.0), (0, 0.97)], length=0.022, ratio=0.80, skew=0.35, stops=((0, (0.62, 0.30, 0.38)), (0.4, (0.74, 0.34, 0.46)), (1, (0.78, 0.42, 0.54))),
              veins=5, vein=0.08, ripple=0.00004, brown=0.1, wave=(0.0004, 0.0014), curl=(-0.2, 0.2), droop=(0.0, 0.5))
    pet = [F.petal("vinca", i, 2600, **pk) for i in range(4)]
    out = [L.tube([(0, -0.05, -0.02), (0, -0.01, -0.01), (0, 0.0, 0)], 0.002, 0.0016, (0.34, 0.40, 0.18))]
    for i in range(15):
        a, r = i * GOLDEN, 0.0135 * math.sqrt(i + 0.3)
        p = np.array([math.cos(a) * r, math.sin(a) * r * 0.85, 0.022 - 0.35 * r + rng.normal(0, 0.003)])
        out.append(L.tube([(0, 0, -0.012), p * (0.6, 0.6, 0.6), p], 0.0008, 0.0007, (0.42, 0.34, 0.20), sides=5))
        N = unit((p[0] * 14, p[1] * 14 + 0.2, 1.0))
        R = frame_of(np.cross(N, (1, 0.1, 0)), N)
        if i % 5 == 3:                                                       # bud
            out += [m.frame(R, p) for m in flatten(L.tube([(0, 0, 0), (0, 0, 0.008), (0, 0, 0.018)], 0, 0, (0.62, 0.26, 0.34), (0.72, 0.36, 0.46), radii=[0.0018, 0.0028, 0.0006]))]
            continue
        wilt = i in (6, 11)
        fl = F.simple_flower("vinca", petals=[L.tone(q, (0.46, 0.27, 0.20)) for q in pet] if wilt else pet, lift=0.9 if wilt else 0.15 + 0.2 * rng.random(), eye=(0.66, 0.36, 0.34), eye_r=0.0022, seed=i)
        out += [m.frame(R, p) for m in flatten(fl)]
    return out


# ---------------------------------------------------------------- bark strips (periodic both ways, coverage 1)

def _per(rng, h, w, cy, cx, octaves=4):
    """Periodic smooth noise -1..1, spots of cy x cx pixels."""
    out, a, s = np.zeros((h, w), np.float32), 1.0, 0.0
    for _ in range(octaves):
        gy, gx = max(1, round(h / max(cy, 1.5))), max(1, round(w / max(cx, 1.5)))
        g = rng.random((gy, gx)).astype(np.float32) * 2 - 1
        g = np.pad(g, 3, mode="wrap")
        z = ndi.zoom(g, (h / gy, w / gx), order=3, mode="grid-wrap", grid_mode=True)
        oy, ox = round(3 * h / gy), round(3 * w / gx)
        out += a * z[oy:oy + h, ox:ox + w]
        s += a
        a *= 0.55
        cy, cx = cy / 2, cx / 2
        if cy < 1.2 and cx < 1.2:
            break
    return out / s


def _bark(alb, height, px, gloss=0.18):
    """height in metres, px = metres per pixel."""
    p = np.pad(height, 2, mode="wrap")
    gy, gx = np.gradient(ndi.gaussian_filter(p, 0.6), px)
    n = np.dstack([-gx, gy])[2:-2, 2:-2]
    n = n / np.sqrt(1 + (n ** 2).sum(2, keepdims=True))
    return {"albedo": np.clip(alb, 0.01, 1), "normal": n, "through": 0.0, "gloss": gloss}


def bark_pine(w, h, px):
    """Kuromatsu: long dark plates of 4 to 8 cm that split again, deep furrows with red-brown walls, grey scales flaking on the plates."""
    rng = rng_of("bark", "pine")
    y0, x0 = np.mgrid[0:h, 0:w].astype(np.float32)

    def cells(area, sy, warp, seed):
        g = rng_of("bark", "pine", seed)
        n = max(6, int(w * h * px * px / area))
        pts = np.stack([(np.arange(n) + g.random(n)) / n * h, (np.arange(n) * 0.618 + g.random(n) * 0.35) % 1 * w], 1)
        x, y = x0 + _per(g, h, w, 34, 16, 4) * warp, y0 + _per(g, h, w, 16, 24, 3) * warp * 1.3
        d1, d2, idx = np.full((h, w), 1e9), np.full((h, w), 1e9), np.zeros((h, w), int)
        for i, (py, qx) in enumerate(pts):
            dy, dx = (y - py + h / 2) % h - h / 2, (x - qx + w / 2) % w - w / 2
            d = np.hypot(dy * sy, dx)
            m = d < d1
            d2 = np.where(m, d1, np.minimum(d2, d))
            idx = np.where(m, i, idx)
            d1 = np.where(m, d, d1)
        return (d2 - d1) * px, g.random(n)[idx]
    e, lvl = cells(0.075 * 0.028, 0.30, 15, 1)                                   # plates; distance to the furrow in metres
    e2, lvl2 = cells(0.022 * 0.014, 0.60, 6, 2)                                 # scales on them
    wide = 0.0024 + 0.0075 * np.clip(_per(rng, h, w, 40, 30, 3) * 0.5 + 0.5, 0, 1) ** 1.5
    plate = smooth(0.0004, 1.0, e / wide)
    scale = smooth(0.0002, 0.0014, e2)
    fine = _per(rng, h, w, 5, 9, 3)
    ht = plate * 0.0075 + plate * (0.0016 * lvl2 + 0.0008 * scale) + 0.0006 * fine
    c = mix(np.full((h, w, 3), (0.095, 0.070, 0.058), np.float32), (0.235, 0.175, 0.143), smooth(0.05, 0.55, plate))
    c = mix(c, (0.300, 0.268, 0.243), smooth(0.45, 0.95, plate) * (0.55 + 0.45 * lvl2))
    c = mix(c, (0.190, 0.148, 0.126), 0.55 * (1 - scale) * plate)
    c = mix(c, (0.385, 0.348, 0.318), 0.40 * plate * smooth(0.62, 0.95, lvl2) * scale)
    c = mix(c, (0.285, 0.300, 0.235), 0.40 * plate * smooth(0.45, 0.85, _per(rng, h, w, 24, 20, 4)))      # lichen dust
    c *= (0.90 + 0.14 * lvl + 0.13 * fine)[..., None]
    return _bark(c, ht, px)


def bark_juniper(w, h, px):
    """Kaizuka: red-brown to grey, long fibrous strips that lift at their ends."""
    rng = rng_of("bark", "juniper")
    yy = np.mgrid[0:h, 0:w][0]
    x = np.arange(w)[None] + _per(rng, h, w, 120, 60, 2) * 9

    def strips(cy, cx, oc):
        return ndi.map_coordinates(_per(rng, h, w, cy, cx, oc), [yy, x], order=1, mode="grid-wrap")
    broad, s1, s2, s3 = strips(150, 22, 2), strips(110, 7, 2), strips(80, 2.6, 1), strips(26, 1.7, 1)
    q = smooth(-0.25, 0.10, s1 + 0.25 * s2)
    lift = smooth(0.25, 0.32, s1 + 0.35 * strips(40, 6, 1))
    ht = 0.0030 * broad + 0.0022 * q + 0.0007 * s2 + 0.0005 * s3 + 0.0012 * lift
    c = mix(np.full((h, w, 3), (0.130, 0.092, 0.075), np.float32), (0.370, 0.305, 0.255), q)
    c = mix(c, (0.560, 0.505, 0.430), 0.75 * lift * smooth(-0.4, 0.4, s3 + broad))
    c = mix(c, (0.400, 0.230, 0.150), 0.50 * smooth(0.0, 0.5, _per(rng, h, w, 60, 9, 2)) * q)
    c *= (0.95 + 0.20 * s2 + 0.16 * s3 + 0.12 * broad)[..., None]
    return _bark(c, ht, px, 0.15)


def bark_grey(w, h, px):
    """Camellia, osmanthus, aoki foot: smooth pale grey-brown, lenticels, algae and dust below."""
    rng = rng_of("bark", "grey")
    a, b = _per(rng, h, w, 70, 14, 4), _per(rng, h, w, 9, 6, 3)
    c = mix(np.full((h, w, 3), (0.300, 0.255, 0.212), np.float32), (0.400, 0.362, 0.308), smooth(-0.2, 0.7, a))
    len_ = smooth(0.60, 0.80, _per(rng, h, w, 3.2, 8, 1) * smooth(-0.1, 0.5, _per(rng, h, w, 30, 14, 2)))
    c = mix(c, (0.250, 0.205, 0.165), 0.55 * len_)
    c = mix(c, (0.300, 0.325, 0.225), 0.55 * smooth(0.15, 0.7, _per(rng, h, w, 34, 18, 4)))
    c *= (0.96 + 0.10 * b)[..., None]
    return _bark(c, 0.0009 * a + 0.0004 * len_ + 0.0002 * b, px)


def bark_twig(w, h, px):
    """Stems and twigs of hedges: brown-grey, cracked lengthwise."""
    rng = rng_of("bark", "twig")
    a, b = _per(rng, h, w, 50, 5, 3), _per(rng, h, w, 40, 24, 3)
    q = smooth(-0.3, 0.3, a)
    c = mix(np.full((h, w, 3), (0.150, 0.118, 0.090), np.float32), (0.330, 0.275, 0.215), q)
    c = mix(c, (0.420, 0.385, 0.325), 0.5 * smooth(0.1, 0.7, b) * q)
    return _bark(c, 0.0012 * q + 0.0003 * b, px)


def bark_cane(w, h, px):
    """Green stem (aoki, oleander) on the left half, brown ribbed cane of the nandina on the right."""
    rng = rng_of("bark", "cane")
    a = _per(rng, h, w, 40, 6, 3)
    k = w // 2
    c = np.empty((h, w, 3), np.float32)
    c[:, :k], c[:, k:] = (0.235, 0.315, 0.130), (0.330, 0.245, 0.170)
    c = c * (0.92 + 0.22 * a)[..., None]
    y = np.arange(h)[:, None] * px
    ring = np.exp(-(((y + 0.02) % 0.06 - 0.03) / 0.0016) ** 2)
    c = mix(c, (0.40, 0.36, 0.22), 0.5 * ring * np.ones((1, w)))
    return _bark(c, 0.0002 * a + 0.0006 * ring, px, 0.35)


PINE = (0.84, 0.86, 0.84)                                                                      # the new, thicker pads stood at 1.22 of main's brightness by day, 1.5 at the lantern
BARKS = {"bark_pine": (bark_pine, 176, 352, 0.30), "bark_juniper": (bark_juniper, 112, 352, 0.16), "bark_grey": (bark_grey, 64, 256, 0.12), "bark_twig": (bark_twig, 48, 256, 0.06), "bark_cane": (bark_cane, 32, 256, 0.04)}      # w, h in pixels, width in metres


# ---------------------------------------------------------------- the set

def scenes():
    """name -> (scene, ppm, keywords of Atlas.cell)"""
    out = {}
    for sp, d in SPECIES.items():
        for k in d["leaves"]:
            lf = leaf(sp, k)
            p = lf.sp["petiole"]
            sc = L.stalked(lf, rng_of("cell", sp, k), 1.0, petiole=p, pitch=0.0, tint=0.0, fold=0.0, droop=0.0, curl=0.0, wave=0.0, twist=0.0, sabre=0.0, mirror=False)
            out["%s_%s" % (sp, k)] = (sc, d["ppm"], dict(foot=sp != "yatsude", pad=4, depth=0.0, thin=0.4, leaf=sp != "yatsude"))
    for sp in CUT:
        lf = cut_leaf(sp)
        sc = L.stalked(lf, rng_of("cell", sp, "c"), 1.0, pitch=0.0, tint=0.0, fold=0.0, droop=0.0, curl=0.0, wave=0.0, twist=0.0, sabre=0.0, mirror=False)
        out[sp + "_c"] = (sc, SPECIES[sp]["ppm"], dict(foot=True, pad=4, depth=0.0, thin=0.4, leaf=True))
    for n, s in SHOOTS.items():
        d = SPECIES[s.sp]
        out[n] = (s.scene(tilt_of(n), max(935, d["sppm"])), d["sppm"], dict(pad=5, depth=0.42))
    for i in range(4):
        sc = _box_spray(i)
        out["box_f%d" % i] = (sc, 1500, dict(pad=5, depth=0.42))
    out["nandina_p0"], out["nandina_p1"] = (pinna(1), 1150, dict(pad=5, thin=0.5)), (pinna(2), 1150, dict(pad=5, thin=0.5))
    for i in range(4):
        out["juniper_%d" % i] = (juniper(i + 1), 1350, dict(pad=5, depth=0.50, thin=0.3, kite=(1.28, 1.10)))
    for i in range(2):
        out["flame_%d" % i] = (flame(i + 1), 760, dict(pad=5, depth=0.62, thin=0.3))
    out["juniper_n"] = (juniper_needle(1), 1250, dict(pad=5, depth=0.45, thin=0.4, kite=(1.22, 1.08)))
    out["juniper_d0"], out["juniper_d1"] = (juniper(11, dead=1.0), 1150, dict(pad=5, depth=0.40, thin=0.4, kite=(1.22, 1.08))), (juniper(12, dead=1.0, grey=0.85), 1150, dict(pad=5, depth=0.40, thin=0.4, kite=(1.22, 1.08)))
    out["pine_0"], out["pine_1"] = (pine_fan(1), 1100, dict(gain=PINE, pad=5, depth=0.40, thin=0.7)), (pine_fan(2, old=0.07), 1100, dict(gain=PINE, pad=5, depth=0.40, thin=0.7))
    out["pine_star"] = (pine_star(1), 1100, dict(gain=PINE, pad=5, depth=0.40, thin=0.7))
    out["pine_old"] = (F.needles(n=34, length=0.085, seed=("old", 1), twig=0.06, width=0.0020, col=(0.40, 0.27, 0.13), tip=(0.42, 0.30, 0.17), cone=(1.2, 2.5), old=0.0), 900, dict(pad=5, depth=0.35, thin=0.7))
    out["pine_twigs"] = (pine_twigs(1), 560, dict(pad=4, depth=0.30, thin=0.8))
    out["inside"] = (inside(1), 620, dict(window=(0.0, 0.0, 0.36, 0.36), depth=0.62, soft=0.5))
    out["berries"] = (berries(1), 800, dict(pad=4, thin=0.5))
    out["oleander_fl"] = (oleander_flowers(1), 1250, dict(pad=5, depth=0.35))
    return out


def _box_spray(i):
    """A finger-long tip of inutsuge as the shears leave it: five to eight shoot ends, small thick leaves, two of the four with fresh light tips."""
    rng = rng_of("boxspray", i)
    out = []
    for k in range(7 + i % 2):
        a, r = k * GOLDEN + rng.uniform(0, 0.5), 0.0105 * math.sqrt(k)
        s = rosette("box", "aab", 13, rng.uniform(0.026, 0.036), 100 * i + k, lay="spiral", open_=(1.35, 0.55), sizes=(1.0, 1.0, 0.7), start=0.05, r0=0.0009, r1=0.0006, tips="n" if i % 2 and k % 2 else "b",
                    fold=(0.0, 0.3), droop=(-0.1, 0.3))
        lean = np.array([math.cos(a) * r * 26, 1.0, math.sin(a) * r * 26])
        R = frame_of(unit(lean), (0, 0, 1))
        out += [m.frame(R, (math.cos(a) * r, 0, math.sin(a) * r)) for m in s.scene(0.0, 1870)]
    return A.moved(out, axis=(1, 0, 0), angle=0.95)


WIDE = 1.07                                                                 # leaf cells: the outline is the picture, the mesh is a bent strip as wide as the cell


def pack(sizes, W, H, gap=2):
    """Largest first, each into the free rectangle that it fits best (maximal rectangles); returns {name: (x, y, w, h)}."""
    out, free = {}, [(0, 0, W + gap, H + gap)]
    for n in sorted(sizes, key=lambda n: (-max(sizes[n]), -min(sizes[n]), n)):
        w, h = sizes[n][0] + gap, sizes[n][1] + gap
        best = min(((min(f[2] - w, f[3] - h), max(f[2] - w, f[3] - h), f[1], f[0]) for f in free if f[2] >= w and f[3] >= h), default=None)
        if best is None:
            raise SystemExit("Plant_%s is full at %s (%d of %d cells)" % (SET, n, len(out), len(sizes)))
        x, y = best[3], best[2]
        out[n] = (x, y, w - gap, h - gap)
        left = []
        for fx, fy, fw, fh in free:
            if x >= fx + fw or x + w <= fx or y >= fy + fh or y + h <= fy:
                left.append((fx, fy, fw, fh))
                continue
            left += [r for r in ((fx, fy, x - fx, fh), (x + w, fy, fx + fw - x - w, fh), (fx, fy, fw, y - fy), (fx, y + h, fw, fy + fh - y - h)) if r[2] > 8 and r[3] > 8]
        free = [r for i, r in enumerate(left) if not any(j != i and q[0] <= r[0] and q[1] <= r[1] and q[0] + q[2] >= r[0] + r[2] and q[1] + q[3] >= r[1] + r[3] and (q != r or j < i) for j, q in enumerate(left))]
    print("packed %d cells, %.0f %% used" % (len(out), 100 * sum(a * b for a, b in sizes.values()) / (W * H)))
    return out


# Green to red as a plant shows it (ROUND2B: by day 1.20 to 1.40 for the mean of a plant, 0.75 to 0.90 beside a warm lantern), measured on the bench with work/shrubs/gr.sh.
# cell prefix -> share of its surplus of green over red that stays; brightness is kept. What is not named here lay inside already.
TEMPER = {"box": 0.86, "privet": 0.78, "juniper_d": 1.0, "juniper": 0.66, "flame": 0.66, "osmanthus": 0.88, "yatsude": 0.78, "aoki": 0.88, "nandina": 0.88, "azalea": 0.58}


def temper(k):
    """post function of Atlas.cell: G : R of the green pixels becomes 1 + (G : R - 1) x k with the same luma; bark, brown and red leaves stay."""
    def post(rgb, s, a):
        r, g = rgb[..., 0], rgb[..., 1]
        q = g / np.maximum(r, 1e-3)
        q2 = 1 + (q - 1) * k
        r2 = (0.299 * r + 0.587 * g) / (0.299 + 0.587 * q2)
        return np.where((q > 1)[..., None], np.dstack([r2, r2 * q2, rgb[..., 2]]), rgb).astype(np.float32), s, a
    return post


def main(only=()):
    todo = scenes()
    for n in todo:
        k = next((v for q, v in TEMPER.items() if n.startswith(q)), 1.0)
        if k != 1.0:
            todo[n][2]["post"] = temper(k)
    sizes = {}
    for n, (sc, ppm, kw) in todo.items():
        pad = kw.get("pad", 6)
        if "window" in kw:
            x0, y0, x1, y1 = kw["window"]
            sizes[n] = (round((x1 - x0) * ppm), round((y1 - y0) * ppm))
        elif "kite" in kw:                                                      # room for the kite of two triangles round a spray
            kx, ky = kw.pop("kite")
            lo, hi = A.bounds(flatten(sc))
            r, top = max(-lo[0], hi[0]) * kx, hi[1] * ky
            w, h = 2 * math.ceil(r * ppm), math.ceil((top - lo[1]) * ppm) + pad
            sizes[n] = (w, h)
            kw["window"] = (-w / 2 / ppm, lo[1] - pad / ppm, w / 2 / ppm, lo[1] - pad / ppm + h / ppm)
        else:
            lo, hi = A.bounds(flatten(sc))
            if kw.pop("leaf", False):
                w = math.ceil(2 * max(-lo[0], hi[0]) * WIDE * ppm)
                h = math.ceil(hi[1] * ppm) + 2 * pad
                sizes[n] = (w, h)
                kw["window"] = (-w / 2 / ppm, -pad / ppm, w / 2 / ppm, (h - pad) / ppm)
                continue
            sizes[n] = (math.ceil((hi[0] - lo[0]) * ppm) + 2 * pad, math.ceil((hi[1] - (0 if kw.get("foot") else lo[1])) * ppm) + 2 * pad)
    for n, (f, w, h, m) in BARKS.items():
        sizes[n] = (w, h)
    sizes["web"] = (128, 128)
    if only:
        with open(os.path.join(A.CELLS, SET + ".json"), encoding="utf-8") as f:
            rects = {k: tuple(v["px"]) for k, v in json.load(f)["cells"].items()}
    else:
        rects = pack(sizes, *SIZE)
    if "--dry" in sys.argv:
        for n, s in sorted(sizes.items(), key=lambda q: -q[1][0] * q[1][1])[:60]:
            print(n, s)
        return
    at = A.Atlas(SET, SIZE, rects, update=bool(only))
    for n, (sc, ppm, kw) in todo.items():
        if not only or n in only:
            at.cell(n, sc, None, **kw)
    for n, (f, w, h, m) in BARKS.items():
        if not only or n in only:
            px = m / w
            at.strip(n, None, f(w, h, px), size_m=(m, h * px))
    if not only or "web" in only:
        at.strip("web", None, web(1), size_m=(0.24, 0.24))
    at.save()


if __name__ == "__main__":
    main([a for a in sys.argv[1:] if not a.startswith("--")])
