"""flowers.py - petals, flower heads, ears, needles as real little models (metres) for the photographs of atlas.py. Same rules as leaves.py: seeds, card frame x right, y up, z to the eye.

    import atlas as A, leaves as L, flowers as F
    f = F.marigold(seed=1, color="orange")             # a head: centre at 0, 0, 0, face to +z, stalk to -z
    at.cell("mari_front", rect, f)                      # from the front
    at.cell("mari_side", rect, F.side(f))               # the same head from the side: face up (+y), stalk down
    F.daisy(F.petal_set("sunflower", 6, seed=1), n=34, r_disc=0.05, ...)      # any ray flower: sunflower, zinnia, fleabane, cosmos
    F.morning_glory(seed=2, open_=1.0), F.simple_flower("vinca", ...), F.salvia_spike(...), F.crape_myrtle(...), F.foxtail_ear(...), F.needles(...), F.scale_spray(...)
    F.hibiscus(seed=1), F.funnel(profile, F.funnel_mat(...)), F.frond(leaflets, pairs=24), F.scattered(leaves, n, w, h)       # litter lying flat
    F.culms(blades, n=13, height=0.45, ear=lambda s: F.foxtail_ear(s, ppm=1100))       # grass in ear: stalks with blades and ears; thin parts: at.cell(..., thin=0.5)
    F.petal("hibiscus", seed=3)                         # a Leaf object (leaves.Leaf): mesh(), tone() work as for leaves

Petal species are rows of PETALS; every field can be changed: F.petal("vinca", 1, stops=[(0, (.9, .9, .88)), (1, (.92, .92, .9))]). Petals let more light through than leaves.
"""
import hashlib
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scipy import ndimage as ndi  # noqa: E402

import atlas as A  # noqa: E402
import leaves as L  # noqa: E402
from atlas import Mat, Mesh, flatten  # noqa: E402,F401
from leaves import GOLDEN, fbm, frame_of, mix, noise, rng_of, smooth, unit  # noqa: E402

_P = dict(a=0.8, b=0.35, points=None, length=0.02, length_sd=0.08, ratio=0.5, ratio_sd=0.08, skew=0.06, notches=0, notch=0.0, uneven=0.6,           # outline; notch = depth in shares of the length
          stops=((0.0, (0.80, 0.55, 0.05)), (1.0, (0.85, 0.62, 0.06))), edge=None, edge_width=0.10, blotch=None, blotch_at=0.4, blotch_soft=0.25,   # colours from the foot to the tip
          veins=9, vein_col=None, vein=0.15, crinkle=0.0, ripple=0.00008, through=0.72, gloss=0.18, under=None, brown=0.15,
          fold=(0.0, 0.25), droop=(0.1, 0.6), curl=(-0.4, 0.3), wave=(0.0, 0.0006), wave_n=(1.0, 2.5), twist=0.15, sabre=0.10)


def _pt(**k):
    d = dict(_P)
    d.update(k)
    return d


_SPOON = [(0, 0), (0.10, 0.10), (0.16, 0.26), (0.34, 0.42), (0.72, 0.58), (0.98, 0.76), (0.90, 0.92), (0.55, 0.995), (0.25, 1.0), (0, 0.985)]
PETALS = {
    "marigold_red": _pt(points=_SPOON, length=0.0185, ratio=1.02, notches=1, notch=0.075, uneven=1.0, stops=((0, (0.78, 0.42, 0.03)), (0.28, (0.62, 0.13, 0.02)), (0.85, (0.50, 0.065, 0.02)), (1, (0.56, 0.10, 0.02))),
                        edge=(0.80, 0.42, 0.03), edge_width=0.055, crinkle=0.00035, wave=(0.0006, 0.0018), curl=(-0.5, 0.5), vein=0.10),
    "marigold_orange": _pt(points=_SPOON, length=0.0180, ratio=1.02, notches=1, notch=0.075, uneven=1.0, stops=((0, (0.80, 0.42, 0.02)), (0.5, (0.80, 0.33, 0.015)), (1, (0.83, 0.38, 0.02))), edge=(0.85, 0.47, 0.03),
                           crinkle=0.00040, wave=(0.0008, 0.0022), curl=(-0.5, 0.5)),
    "marigold_yellow": _pt(points=_SPOON, length=0.0180, ratio=1.02, notches=1, notch=0.075, uneven=1.0, stops=((0, (0.80, 0.54, 0.02)), (1, (0.83, 0.60, 0.04))), crinkle=0.00040, wave=(0.0008, 0.0022), curl=(-0.5, 0.5)),
    "sunflower": _pt(a=0.55, b=0.78, length=0.070, ratio=0.28, stops=((0, (0.72, 0.40, 0.02)), (0.3, (0.80, 0.52, 0.03)), (1, (0.82, 0.58, 0.04))), veins=11, vein=0.22, vein_col=(0.70, 0.42, 0.02), ripple=0.00020,
                     fold=(0.05, 0.4), droop=(0.0, 0.7), wave=(0.0005, 0.0015), brown=0.4),
    "zinnia": _pt(a=0.7, b=0.28, length=0.026, ratio=0.42, stops=((0, (0.50, 0.08, 0.10)), (1, (0.66, 0.10, 0.20))), veins=7, vein=0.18, ripple=0.00014, fold=(-0.1, 0.1), droop=(0.2, 0.9), curl=(0.1, 0.6)),
    "cosmos": _pt(a=0.8, b=0.22, length=0.034, ratio=0.62, notches=3, notch=0.05, stops=((0, (0.52, 0.18, 0.40)), (1, (0.74, 0.42, 0.62))), veins=9, vein=0.22, ripple=0.00012),
    "yellow_cosmos": _pt(a=0.8, b=0.22, length=0.026, ratio=0.66, notches=3, notch=0.06, stops=((0, (0.78, 0.36, 0.02)), (1, (0.82, 0.42, 0.02))), veins=9, vein=0.18, ripple=0.00011),
    "fleabane": _pt(a=0.5, b=0.25, length=0.0080, ratio=0.12, stops=((0, (0.80, 0.80, 0.76)), (1, (0.84, 0.82, 0.84))), veins=2, vein=0.06, ripple=0.00002),
    "vinca": _pt(points=[(0, 0), (0.14, 0.12), (0.44, 0.36), (0.85, 0.66), (1.0, 0.84), (0.80, 0.965), (0.45, 1.0), (0.12, 0.99), (0, 0.985)], length=0.021, ratio=1.18, skew=0.25,
                 stops=((0, (0.62, 0.03, 0.22)), (0.10, (0.62, 0.04, 0.25)), (0.24, (0.74, 0.27, 0.50)), (1, (0.77, 0.36, 0.58))), veins=9, vein=0.08, ripple=0.00003, brown=0.0, length_sd=0.03, ratio_sd=0.03, curl=(-0.1, 0.15), droop=(0.05, 0.25)),
    "hibiscus": _pt(a=0.75, b=0.22, length=0.075, ratio=0.95, skew=0.25, stops=((0, (0.42, 0.02, 0.06)), (0.3, (0.62, 0.05, 0.06)), (1, (0.70, 0.08, 0.08))), veins=15, vein=0.28, vein_col=(0.50, 0.03, 0.05),
                    ripple=0.00016, crinkle=0.0009, wave=(0.002, 0.006), curl=(-0.3, 0.3)),
    "crape_myrtle": _pt(points=[(0, 0), (0.05, 0.18), (0.06, 0.38), (0.30, 0.47), (0.82, 0.55), (1.0, 0.72), (0.84, 0.90), (0.45, 0.985), (0, 1.0)], length=0.017, ratio=0.80, notches=5, notch=0.10,
                        stops=((0, (0.66, 0.30, 0.44)), (0.4, (0.72, 0.18, 0.42)), (1, (0.76, 0.26, 0.50))), veins=6, vein=0.10, crinkle=0.0011, wave=(0.0012, 0.0026), wave_n=(2.0, 4.0), curl=(-0.6, 0.6), droop=(0.0, 0.8)),
    "bract": _pt(a=0.7, b=0.40, length=0.018, ratio=0.62, stops=((0, (0.68, 0.72, 0.55)), (0.25, (0.80, 0.80, 0.74)), (1, (0.82, 0.82, 0.77))), veins=7, vein=0.10, ripple=0.00008, brown=0.3),       # dokudami
    "sepal_blue": _pt(a=0.6, b=0.30, length=0.013, ratio=0.95, stops=((0, (0.52, 0.56, 0.50)), (0.3, (0.38, 0.46, 0.62)), (1, (0.40, 0.46, 0.66))), veins=9, vein=0.30, vein_col=(0.30, 0.38, 0.55), ripple=0.00010, brown=0.8),
    "salvia_lip": _pt(a=0.8, b=0.35, length=0.011, ratio=0.60, notches=1, notch=0.10, stops=((0, (0.62, 0.035, 0.02)), (1, (0.70, 0.045, 0.025))), veins=5, vein=0.10, curl=(0.2, 0.7), droop=(0.4, 1.0)),
    "commelina": _pt(a=0.9, b=0.18, length=0.013, ratio=1.15, stops=((0, (0.30, 0.34, 0.66)), (0.25, (0.07, 0.17, 0.62)), (1, (0.09, 0.20, 0.68))), veins=9, vein=0.12, crinkle=0.0002),
    "tomato": _pt(a=0.6, b=0.9, length=0.012, ratio=0.36, stops=((0, (0.74, 0.60, 0.05)), (1, (0.78, 0.66, 0.10))), veins=3, droop=(0.3, 1.2)),
}


def _petal(sp, seed, ppm, name):
    rng = rng_of("petal", name, seed)
    Lm = sp["length"] * float(np.clip(rng.normal(1, sp["length_sd"]), 0.7, 1.3))
    W = Lm * sp["ratio"] * float(np.clip(rng.normal(1, sp["ratio_sd"]), 0.75, 1.3))
    sides, sk = [], rng.choice([-1, 1]) * sp["skew"]
    for s in (1, -1):
        h = L.half_points(sp["points"]) if sp["points"] is not None else L.half_simple(sp["a"] * rng.uniform(0.92, 1.08), sp["b"] * rng.uniform(0.9, 1.1))
        h = h * [W / 2 * (1 + s * sk), Lm]
        if sp["notches"]:                                                      # no two teeth alike
            k = np.abs(h[:, 0]) / (W / 2)
            wob = 0.55 * np.interp(k, np.linspace(0, 1, 5), np.r_[0, rng.normal(0, 1, 4)]) * sp["uneven"]
            deep = 1 + sp["uneven"] * np.interp(k, np.linspace(0, 1, 6), rng.uniform(-0.9, 0.9, 6))
            h[:, 1] -= Lm * sp["notch"] * deep * (0.5 + 0.5 * np.cos(math.pi * (2 * k * sp["notches"] + (0 if sp["notches"] % 2 else 1)) + wob)) * smooth(0.55, 0.85, h[:, 1] / Lm)
        h[0, 0] = 0
        h[-1, 0] = 0
        sides.append(h * [s, 1])
    poly = np.vstack([sides[0], sides[1][::-1]])
    poly[:, 0] += 0.012 * W * noise(rng, 1, len(poly), 1, 25)[0]
    poly[:, 1] += 0.010 * Lm * noise(rng, 1, len(poly), 1, 30)[0] * smooth(0.3, 0.7, poly[:, 1] / Lm)
    lo, hi = poly.min(0), poly.max(0)
    H = int(np.clip((hi[1] - lo[1]) * ppm * 3, 96, 1024))
    mar = (hi - lo).max() * 0.02
    px = (hi[1] - lo[1] + 2 * mar) / H
    Wp = max(16, int(math.ceil((hi[0] - lo[0] + 2 * mar) / px)))
    cx = (lo[0] + hi[0]) / 2
    box = (cx - Wp * px / 2, lo[1] - mar, cx + Wp * px / 2, lo[1] - mar + H * px)
    F = L._Field(poly, box, H, Wp)
    D = F.d
    yy = (box[3] - (np.arange(H) + 0.5) * px)[:, None].astype(np.float32)
    xx = (box[0] + (np.arange(Wp) + 0.5) * px)[None].astype(np.float32)
    t = np.clip(yy / Lm, 0, 1)
    hw = np.maximum(np.interp(yy[:, 0], *L._half_width(poly, 160)), px)[:, None]
    q = np.clip(xx / hw, -1.1, 1.1)
    big, fine = fbm(rng, H, Wp, H * 0.4, 3), fbm(rng, H, Wp, max(3, H * 0.06), 3)
    streak = fbm(rng, H, Wp, H * 0.4, 3, cell_x=max(2, Wp * 0.05))
    # veins fan out from the foot, some fork
    ph = q * math.pi * sp["veins"] / 2 + 0.35 * noise(rng, H, Wp, H * 0.5, Wp * 0.3)
    v1 = 1 - smooth(0, 0.45, np.abs(np.sin(ph)))
    v2 = (1 - smooth(0, 0.35, np.abs(np.sin(ph * 2 + 0.7)))) * smooth(0.4, 0.7, t) * 0.6
    v = np.maximum(v1, v2) * smooth(1.02, 0.80, t)
    tt = np.clip(t + 0.05 * big + 0.05 * streak, 0, 1)
    st = sp["stops"]
    tone = rng.uniform(0.95, 1.05)
    c = np.dstack([np.interp(tt.repeat(Wp, 1) if tt.shape[1] == 1 else tt, [s[0] for s in st], [s[1][k] for s in st]) for k in range(3)]).astype(np.float32) * tone
    if sp["blotch"] is not None:
        c = mix(c, sp["blotch"], smooth(sp["blotch_at"] + sp["blotch_soft"] / 2, sp["blotch_at"] - sp["blotch_soft"] / 2, t + 0.10 * streak + 0.12 * np.abs(q)))
    if sp["edge"] is not None:
        c = mix(c, sp["edge"], smooth(1.45, 0.45, np.maximum(D, 0) / (sp["edge_width"] * W / 2) + 0.30 * fine + 0.55 * big + 0.65 * streak) * smooth(0.25, 0.6, t))
    vc = np.array(sp["vein_col"] if sp["vein_col"] is not None else np.asarray(st[-1][1]) * 0.72, np.float32)
    c = mix(c, vc, v * sp["vein"])
    c = c * (1 + 0.05 * big + 0.05 * streak + 0.02 * fine)[..., None]
    br = sp["brown"] * rng.uniform(0, 1.4)
    if br > 0.1:                                                              # tired rim in the heat of August
        e = np.maximum(D, 0) / (0.16 * W * br) + 0.9 * fine + 0.9 * big + 0.5
        c = mix(c, np.array([0.42, 0.28, 0.14]), smooth(0.7, 0.3, e) * 0.8 * smooth(0.4, 0.8, t))
    c = c * (1 + 0.015 * (rng.random((H, Wp, 1), np.float32) * 2 - 1))
    h = -sp["ripple"] * v * (Lm / sp["length"]) + sp["ripple"] * 0.6 * streak + sp["crinkle"] * fbm(rng, H, Wp, H * 0.16, 3) * smooth(0.2, 0.6, t)
    un = np.array(sp["under"], np.float32) * np.ones_like(c) if sp["under"] is not None else c * 0.82 + 0.10
    un = mix(un, vc, v * sp["vein"] * 1.3)
    th = sp["through"] * (1 - 0.25 * v) * (1 + 0.08 * big) * smooth(-0.25, 0.20, t)
    gl = sp["gloss"] * (1 + 0.2 * fine) * np.ones((H, Wp), np.float32)
    al = np.clip(D / px + 0.5, 0, 1)
    d = dict(L._BASE)
    d.update({k: sp[k] for k in ("fold", "droop", "curl", "wave", "wave_n", "twist", "sabre")})
    d.update(petiole=0.0, under_gloss=1.0)
    return L._finish(c, un, h, np.broadcast_to(th, al.shape), gl, al, px, px, box, D, d, name)


_cache = {}


def petal(kind, seed=0, ppm=3000, **change):
    """One petal (a leaves.Leaf) of PETALS[kind]."""
    sp = dict(PETALS[kind])
    bad = [k for k in change if k not in sp]
    if bad:
        raise KeyError("unknown field of a petal: %s" % bad)
    sp.update(change)
    key = hashlib.sha256(repr((kind, seed, ppm, sorted(sp.items(), key=lambda k: k[0]))).encode()).hexdigest()
    if key not in _cache:
        _cache[key] = _petal(sp, seed, ppm, "%s%s" % (kind, seed))
    return _cache[key]


def petal_set(kind, n=5, seed=0, ppm=3000, **change):
    return [petal(kind, "%s.%d" % (seed, i), ppm, **change) for i in range(n)]


# ---------------------------------------------------------------- small solids

def ball(p, r, col, squash=(1, 1, 1), n=6, mat=None, through=0.25, axis=None):
    """Buds, berries, anthers: a small sphere."""
    a, b = np.linspace(0, 2 * math.pi, 2 * n + 1), np.linspace(-math.pi / 2, math.pi / 2, n + 1)
    x = np.stack([np.cos(b)[:, None] * np.cos(a), np.cos(b)[:, None] * np.sin(a), np.sin(b)[:, None] * np.ones_like(a)], -1) * np.asarray(squash) * r
    if axis is not None:
        x = x @ frame_of(np.cross(axis, [0.3, 1, 0.2]), axis).T
    k = 2 * n + 1
    i = (np.arange(n)[:, None] * k + np.arange(2 * n)[None]).reshape(-1)
    f = np.concatenate([np.stack([i, i + 1, i + k + 1], 1), np.stack([i, i + k + 1, i + k], 1)])
    return Mesh(x.reshape(-1, 3) + np.asarray(p, float), f, None, mat or _solid(0.4), (*col, through))


def _solid(gloss, _m={}):
    if gloss not in _m:
        _m[gloss] = Mat.flat((1, 1, 1), 1.0, gloss, name="solid%.2f" % gloss)
    return _m[gloss]


def hairs(p0, p1, width, col, col1=None, through=0.8, gloss=0.3, tip=0.35):
    """Bristles, awns, stamens: flat threads from p0 to p1 (n, 3), always broadside to the eye (+z); width in metres at the foot, tip = share of it at the end.
    A thread is seen when it is about 0.7 pixels wide: give at least 0.7 / ppm, or use thin= of Atlas.cell."""
    p0, p1 = np.atleast_2d(p0).astype(float), np.atleast_2d(p1).astype(float)
    n = len(p0)
    d = p1 - p0
    s = np.stack([-d[:, 1], d[:, 0], np.zeros(n)], 1)
    ln = np.linalg.norm(s, axis=1, keepdims=True)
    s = np.where(ln > 1e-7, s / np.maximum(ln, 1e-7), [1.0, 0, 0]) * (np.broadcast_to(width, (n,))[:, None] / 2)
    v = np.stack([p0 + s, p0 - s, p1 - s * tip, p1 + s * tip], 1).reshape(-1, 3)
    i = np.arange(n)[:, None] * 4
    f = np.concatenate([i + [0, 1, 2], i + [0, 2, 3]])
    c0 = np.broadcast_to(np.asarray(col, float), (n, 3))
    c1 = np.broadcast_to(np.asarray(col if col1 is None else col1, float), (n, 3))
    c = np.stack([c0, c0, c1, c1], 1).reshape(-1, 3)
    m = Mesh(v, f, None, _solid(gloss), np.concatenate([c, np.full((len(c), 1), through)], 1))
    a, b, e = m.v[m.f[:, 0]], m.v[m.f[:, 1]], m.v[m.f[:, 2]]                        # front to the eye
    k = np.cross(b - a, e - a)[:, 2] < 0
    m.f = np.where(k[:, None], m.f[:, ::-1], m.f)
    return m


def side(scene, tilt=0.0):
    """A head whose face looks to +z, seen from the side: the face looks up (+y), the stalk down. tilt > 0 turns the face towards the eye (radians)."""
    return A.moved(scene, axis=(1, 0, 0), angle=-math.pi / 2 + tilt)


# ---------------------------------------------------------------- flowers (centre at 0, 0, 0, face to +z)

def petals_round(petals, n, r0, lift, scale=1.0, seed=0, turn=0.0, jitter=0.06, z=0.0, golden=False, **shape):
    """n petals round the axis: r0 = distance of their feet from it, lift = angle over the plane of the flower (radians; pi / 2 = upright, negative = hanging back)."""
    rng = rng_of("round", seed)
    out = []
    for i in range(n):
        a = turn + (i * GOLDEN if golden else i * 2 * math.pi / n) + rng.normal(0, jitter)
        e = lift + rng.normal(0, jitter * 1.5)
        d = (math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))
        up = (-math.cos(a) * math.sin(e), -math.sin(a) * math.sin(e), math.cos(e))
        m = petals[int(rng.integers(len(petals)))].mesh(4, 7, scale * rng.uniform(0.92, 1.08), seed=int(rng.integers(1 << 30)), **shape)
        out.append(m.frame(frame_of(d, np.asarray(up) + rng.normal(0, jitter, 3)), (math.cos(a) * r0, math.sin(a) * r0, z + rng.normal(0, 0.0003))))
    return out


def disc(r, n, col, col_in=None, size=None, dome=0.25, seed=0, height=None, tip=None):
    """Disc florets in the golden spiral: small tubes that stand on a dome of radius r. col outside, col_in in the middle, tip = colour of the open mouths."""
    rng = rng_of("disc", seed)
    size = size or r * 1.75 / math.sqrt(n)
    k = np.asarray(col if col_in is None else (np.asarray(col) + np.asarray(col_in)) / 2, float)
    out = [ball((0, 0, 0), r * 0.98, k * 0.55, (1, 1, max(dome, 0.05) * 0.9), n=12, through=0.1)]           # the solid ground under them
    for i in range(n):
        q = math.sqrt((i + 0.5) / n)
        a = i * GOLDEN
        p = np.array([q * r * math.cos(a), q * r * math.sin(a), dome * r * (1 - q * q)])
        d = unit((q * math.cos(a) * dome * 1.6, q * math.sin(a) * dome * 1.6, 1) + rng.normal(0, 0.10, 3))
        c = np.asarray(col, float) * q + np.asarray(col if col_in is None else col_in, float) * (1 - q)
        c = c * rng.uniform(0.85, 1.12)
        h = (height or size * 1.4) * rng.uniform(0.7, 1.2)
        out.append(L.tube([p, p + d * h * 0.6, p + d * h], size * 0.42, size * 0.55, c * 0.75, c if tip is None else tip, sides=5, mat=_solid(0.25), through=0.5))
        out.append(ball(p + d * h, size * 0.40, c if tip is None else tip, n=3))
    return out


def daisy(petals, n=21, r_disc=0.006, rows=1, lift=0.12, disc_col=(0.62, 0.42, 0.04), disc_in=None, disc_n=90, scale=1.0, seed=0, stalk=0.0, stalk_col=(0.30, 0.36, 0.15), stalk_r=0.0012, dome=0.35, tip=None,
          sepals=None, inner=0.75, **shape):
    """Ray flower: rows of petals round a disc (sunflower, zinnia with more rows, cosmos, fleabane). lift of the outer row; every row further in stands steeper and is `inner` as long."""
    rng = rng_of("daisy", seed)
    out = []
    for k in range(rows):
        f = k / max(1, rows)
        out += petals_round(petals, max(3, int(round(n * (1 - 0.25 * f)))), r_disc * (1 - 0.45 * f), lift + f * 0.75, scale * inner ** k, seed=(seed, k), turn=rng.uniform(0, 6), z=0.0012 * k * scale, **shape)
    out += disc(r_disc, disc_n, disc_col, disc_in, dome=dome, seed=seed, tip=tip)
    if sepals:
        out += petals_round(sepals, max(5, n // 2), r_disc * 0.5, lift - 0.35, scale, seed=(seed, "s"), z=-0.002 * scale)
    if stalk > 0:
        st = L.stem((0, 0, -0.001), (0, 0, -1), stalk, stalk_r, stalk_r * 1.2, wobble=0.2, seed=(seed, "st"))
        out.append(st.tube(stalk_col, sides=7))
    return out


def marigold(seed=0, color="orange", size=0.040, ppm=5000, stalk=0.05, full=1.0):
    """French marigold: ruffled outer florets, smaller upright ones in a crest, a green cup and a swollen stalk. color = red, orange, yellow or a list of petals; full = 0.3 (single) .. 1 (double)."""
    rng = rng_of("mari", seed)
    s = size / 0.040
    pt = petal_set("marigold_" + color, 6, seed=(seed, "a"), ppm=ppm) if isinstance(color, str) else color
    inn = petal_set("marigold_" + ("orange" if color == "red" else color), 5, seed=(seed, "b"), ppm=ppm, length=0.015, ratio=0.75) if isinstance(color, str) else color
    out = petals_round(pt, 8, 0.0040 * s, 0.10, s, seed=(seed, 0), jitter=0.10, z=0.0010 * s, droop=0.28)
    if full > 0.4:
        out += petals_round(pt, 8, 0.0034 * s, 0.30, 0.88 * s, seed=(seed, 1), turn=0.4, jitter=0.13, z=0.0020 * s, droop=0.35)
    if full > 0.7:
        out += petals_round(pt, 7, 0.0028 * s, 0.58, 0.70 * s, seed=(seed, 2), turn=0.1, jitter=0.18, z=0.0030 * s, droop=0.35)
    core = (0.52, 0.24, 0.02) if color != "yellow" else (0.52, 0.36, 0.02)
    out.append(ball((0, 0, 0.0025 * s), 0.0052 * s, core, (1, 1, 0.7), n=7, through=0.3))                                   # nothing green shows between the florets
    n = int(30 * full) + 8
    for i in range(n):
        q = math.sqrt((i + 0.5) / n)
        a = i * GOLDEN
        e = math.pi / 2 - 0.95 * q + rng.normal(0, 0.10)
        d = (math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))
        m = inn[int(rng.integers(len(inn)))].mesh(3, 5, s * rng.uniform(0.50, 0.78), seed=int(rng.integers(1 << 30)), curl=rng.uniform(-1.5, -0.5), fold=0.55, droop=rng.uniform(0.2, 1.0))
        out.append(m.frame(frame_of(d, rng.normal(0, 1, 3) + [0, 0, 0.5]), (math.cos(a) * q * 0.0052 * s, math.sin(a) * q * 0.0052 * s, 0.0035 * s)))
    if full < 0.7:
        out += [m.move((0, 0, 0.004 * s)) for m in disc(0.0050 * s, 46, (0.74, 0.40, 0.02), (0.50, 0.26, 0.03), dome=0.5, seed=seed, tip=(0.78, 0.50, 0.04))]
    prof = np.array([(0.0044, 0.0022), (0.0050, -0.0010), (0.0050, -0.0060), (0.0044, -0.0110), (0.0032, -0.0150), (0.0023, -0.0180), (0.0019, -0.0230), (0.0016, -0.0300)]) * s
    k = np.linspace(0, 7, 22)
    prof = np.stack([ndi.map_coordinates(prof[:, j], [k], order=2, mode="nearest") for j in (0, 1)], 1)
    out.append(L.tube(np.stack([np.zeros(22), np.zeros(22), prof[:, 1]], 1), 0, 0, (0.27, 0.34, 0.13), sides=14, radii=prof[:, 0]))
    rib = np.arange(9) * 2 * math.pi / 9 + rng.normal(0, 0.05, 9)                                                           # ribs of the cup, its teeth under the florets
    out += [L.tube([(math.cos(a) * r, math.sin(a) * r, z) for r, z in prof[:15:2]], 0.0006 * s, 0.0003 * s, (0.31, 0.37, 0.15), sides=5) for a in rib]
    if stalk > 0.03:
        st = L.stem((0, 0, prof[-1, 1]), (0, 0, -1), stalk - 0.03, 0.0016 * s, 0.0013 * s, wobble=0.25, seed=(seed, "st"))
        out.append(st.tube((0.27, 0.34, 0.13), sides=7))
    return out


def simple_flower(kind, n=5, size=1.0, seed=0, ppm=5000, lift=0.12, eye=(0.70, 0.62, 0.20), eye_r=0.0009, r0=0.001, tube_len=0.0, tube_r=0.0012, tube_col=(0.45, 0.50, 0.28), petals=None, **shape):
    """Vinca, hibiscus without its column, commelina, hydrangea floret, dokudami bracts: one ring of petals with an eye and perhaps a tube behind."""
    pt = petals or petal_set(kind, min(n, 5), seed=seed, ppm=ppm)
    out = petals_round(pt, n, r0 * size, lift, size, seed=seed, jitter=0.05, **shape)
    if eye_r:
        out.append(ball((0, 0, 0.0004 * size), eye_r * size, eye, n=4))
    if tube_len:
        out.append(L.tube([(0, 0, 0), (0, 0, -tube_len * 0.5), (0, 0, -tube_len)], tube_r * size, tube_r * 0.7 * size, tube_col, sides=7))
    return out


def hibiscus(seed=0, size=0.13, ppm=3000, **change):
    """Rose of China / rose mallow: five wide petals and the long column with its anthers."""
    rng = rng_of("hib", seed)
    s = size / 0.13
    out = petals_round(petal_set("hibiscus", 5, seed=seed, ppm=ppm, **change), 5, 0.001 * s, 0.30, s, seed=seed, jitter=0.06)
    tip = np.array([0.012, 0.018, 0.055]) * s
    k = np.linspace(0, 1, 10)[:, None]
    line = tip * k + np.array([0, 0.004, 0]) * np.sin(k * 3.14)
    out.append(L.tube(line, 0.0017 * s, 0.0009 * s, (0.70, 0.30, 0.30), (0.72, 0.16, 0.16), mat=_solid(0.3), through=0.6))
    n = 60
    t = rng.uniform(0.45, 0.95, n)
    p = np.stack([np.interp(t, k[:, 0], line[:, j]) for j in range(3)], 1)
    e = p + np.array([unit(v) for v in rng.normal(0, 1, (n, 3)) + [0, 0, 0.4]]) * 0.0042 * s
    out.append(hairs(p, e, 0.00025 * s, (0.72, 0.30, 0.28)))
    out += [ball(v, 0.0008 * s, (0.76, 0.62, 0.16), n=3) for v in e]
    out += [ball(tip + unit((math.cos(a), math.sin(a), 0.8)) * 0.004 * s, 0.0012 * s, (0.55, 0.05, 0.06), n=4) for a in np.arange(5) * 1.2566]
    return out


def funnel(profile, tex, folds=5, fold_depth=0.04, n=60, ruffle=0.0, seed=0):
    """A flower in one piece (morning glory, four-o'clock, datura): profile = [(radius, z), ...] from the throat to the rim; tex = Mat whose u goes round and v from the throat to the rim."""
    rng = rng_of("funnel", seed)
    p = np.asarray(profile, float)
    k = np.linspace(0, len(p) - 1, max(12, len(p) * 3))
    pr = np.stack([ndi.map_coordinates(p[:, j], [k], order=3, mode="nearest") for j in (0, 1)], 1)
    m = len(pr)
    a = np.linspace(0, 2 * math.pi, n + 1)
    t = np.linspace(0, 1, m)[:, None]
    star = np.cos(a * folds)[None]
    r = pr[:, :1] * (1 + fold_depth * star * t ** 2 + 0.012 * noise(rng, 1, n + 1, 1, 8) * t * smooth(0, 0.1, np.minimum(a, a[::-1]))[None])
    z = pr[:, 1:] + pr[-1, 0] * ((-0.10 * star + ruffle * np.sin(a * 13 + 1)[None]) * t ** 4) * 0.5
    V = np.stack([r * np.cos(a), r * np.sin(a), np.broadcast_to(z, r.shape)], -1).reshape(-1, 3)
    U = np.stack(np.broadcast_arrays(a[None] / (2 * math.pi), t), -1).reshape(-1, 2)
    i = (np.arange(m - 1)[:, None] * (n + 1) + np.arange(n)[None]).reshape(-1)
    F = np.concatenate([np.stack([i, i + n + 1, i + n + 2], 1), np.stack([i, i + n + 2, i + 1], 1)])
    me = Mesh(V, F, U, tex)
    q = np.cross(me.v[F[:, 1]] - me.v[F[:, 0]], me.v[F[:, 2]] - me.v[F[:, 0]])
    if q[:, 2].mean() < 0:                                                         # the inside of the funnel is the upper side
        me.f = me.f[:, ::-1]
    return me


def funnel_mat(rim=(0.24, 0.20, 0.62), throat=(0.80, 0.78, 0.82), star=(0.46, 0.34, 0.70), star_w=0.10, throat_at=0.42, folds=5, seed=0, w=768, h=256, through=0.75, edge=None):
    """Picture of a funnel: u round, v from the throat to the rim, with the paler star of the folds and fine veins."""
    rng = rng_of("fmat", seed)
    u = ((np.arange(w) + 0.5) / w)[None].repeat(h, 0).astype(np.float32)
    v = (1 - (np.arange(h) + 0.5) / h)[:, None].repeat(w, 1).astype(np.float32)
    big, st = fbm(rng, h, w, h * 0.4, 3), fbm(rng, h, w, h * 0.7, 3, cell_x=6)
    d = np.abs(((u * folds + 0.0) % 1.0) - 0.5) * 2                                 # 1 on a fold (the folds stand at cos(folds * a) = 1)
    s = smooth(1 - star_w * (2.2 - 1.2 * v), 1 - star_w * 0.25, d)
    c = np.ones((h, w, 3), np.float32) * np.asarray(rim, np.float32)
    ve = 1 - smooth(0, 0.35, np.abs(np.sin(u * math.pi * 60 + 0.5 * big)))
    c = c * (1 + 0.05 * big + 0.05 * st - 0.10 * ve)[..., None]
    c = mix(c, star, s * 0.85)
    c = mix(c, throat, smooth(throat_at + 0.16, throat_at - 0.12, v + 0.03 * st))
    if edge is not None:
        c = mix(c, edge, smooth(0.93, 0.965, v + 0.015 * big))
    r = -0.00008 * ve + 0.00020 * s + 0.0001 * big
    nrm = L._slopes(r, 0.0003, 0.0002)
    return Mat(np.clip(c, 0, 1), np.clip(c * 0.7 + 0.18, 0, 1), nrm, through * (1 - 0.25 * s), 0.18, under_gloss=1.0, name="funnel")


def morning_glory(seed=0, open_=1.0, size=0.065, color="blue", tube_col=(0.62, 0.62, 0.58)):
    """Asagao: funnel with a five-pointed star. open_ 1 = early morning, 0 = rolled up in the evening (a limp twisted bud)."""
    cols = {"blue": ((0.20, 0.20, 0.62), (0.40, 0.36, 0.72)), "purple": ((0.38, 0.12, 0.48), (0.54, 0.30, 0.62)), "pink": ((0.70, 0.26, 0.44), (0.78, 0.48, 0.60)), "white": ((0.80, 0.80, 0.80), (0.74, 0.78, 0.70))}
    rim, star = cols[color] if isinstance(color, str) else color
    tex = funnel_mat(rim, star=star, seed=seed)
    R = size / 2
    if open_ > 0.35:
        k = open_
        prof = [(0.055, -0.95), (0.070, -0.70), (0.13, -0.42), (0.30, -0.20), (0.62 * k + 0.1 * (1 - k), -0.06), (0.88 * k, 0.0), (1.0 * k, -0.015)]
        out = [funnel([(r * R, z * R) for r, z in prof], tex, seed=seed)]
        out.append(ball((0, 0, -0.45 * R), 0.05 * R, (0.80, 0.78, 0.66), (1, 1, 2.2)))
    else:                                                                        # closed: a drooping furled cone
        prof = [(0.05, -0.95), (0.07, -0.7), (0.12, -0.45), (0.15, -0.2), (0.12, 0.05), (0.05, 0.22), (0.01, 0.30)]
        m = funnel([(r * R, z * R) for r, z in prof], tex, fold_depth=0.45, ruffle=0.0, seed=seed)
        a = m.v[:, 2] / R * 2.5
        x, y = m.v[:, 0].copy(), m.v[:, 1].copy()
        m.v[:, 0], m.v[:, 1] = x * np.cos(a) - y * np.sin(a), x * np.sin(a) + y * np.cos(a)
        m.f = m.f[:, ::-1]
        m.uv = m.uv * [1, 0.45] + [0, 0.5]
        out = [m]
    sep = L.leaf_set("lance", 3, seed=(seed, "sep"), ppm=5000, length=0.016, ratio=0.25, petiole=0)
    out += petals_round(sep, 5, 0.05 * R, 1.35, R / 0.0325, seed=(seed, "s"), z=-1.0 * R, droop=0.1)
    out.append(L.tube([(0, 0, -0.95 * R), (0, 0, -1.5 * R), (0, 0.05 * R, -2.0 * R)], 0.04 * R, 0.035 * R, (0.36, 0.40, 0.20)))
    return out


def salvia_spike(seed=0, length=0.14, whorls=9, per=6, col=(0.66, 0.040, 0.022), bud_top=0.25, ppm=4000):
    """Scarlet sage from the side: foot at 0, 0, 0, growing to +y; red cups (calyx) in whorls, a tube with a lip out of the open ones."""
    rng = rng_of("salvia", seed)
    st = L.stem((0, 0, 0), (0, 1, 0), length, 0.0016, 0.0007, wobble=0.2, seed=(seed, 1))
    out = [st.tube((0.36, 0.14, 0.08), (0.52, 0.05, 0.04))]
    lip = petal_set("salvia_lip", 4, seed=seed, ppm=ppm)
    for i in range(whorls):
        t = (i + 0.3) / whorls
        p, T, r = st.at(t * length)
        s = 1.0 - 0.75 * max(0, (t - (1 - bud_top - 0.35)) / (bud_top + 0.35))
        for k in range(per):
            a = k * 2 * math.pi / per + (i % 2) * math.pi / per + rng.normal(0, 0.12)
            o = np.array([math.cos(a), 0, math.sin(a)])
            d = unit(o + T * (0.9 + 0.8 * t) + rng.normal(0, 0.08, 3))
            q = p + o * r
            c = np.asarray(col) * rng.uniform(0.80, 1.10)
            n = 5
            e = q + d * np.linspace(0, 0.013 * s, n)[:, None]
            out.append(L.tube(e, 0, 0, c * 0.85, c, sides=7, radii=np.array([0.0008, 0.0021, 0.0026, 0.0026, 0.0030]) * s, mat=_solid(0.25), through=0.9))
            if t < 1 - bud_top and rng.random() < 0.72:
                k2 = np.linspace(0, 1, 6)[:, None]
                b = e[-1] - d * 0.004 * s + d * k2 * 0.020 * s + np.array([0, -1, 0]) * k2 ** 2 * 0.004 * s
                out.append(L.tube(b, 0, 0, c * 1.05, c * 1.1, sides=6, radii=np.array([0.0012, 0.0014, 0.0016, 0.0018, 0.0021, 0.0022]) * s, mat=_solid(0.2), through=1.2))
                dd = unit(b[-1] - b[-2])
                for g in (0.35, -0.9):
                    out.append(lip[int(rng.integers(4))].mesh(3, 5, s * 0.75, seed=int(rng.integers(1 << 30))).frame(frame_of(unit(dd + np.array([0, g, 0])), (0, 1, 0)), b[-1] - dd * 0.001))
    return out


def crape_myrtle(seed=0, length=0.16, width=0.11, flowers=46, buds=40, color=None, ppm=4000):
    """Panicle of the crape myrtle from the side: foot at 0, 0, 0, to +y: crinkled petals on thin claws, yellow stamens, round buds."""
    rng = rng_of("crape", seed)
    ch = {} if color is None else {"stops": ((0, tuple(np.asarray(color) * 0.85)), (0.4, tuple(np.asarray(color) * 0.95)), (1, tuple(color)))}
    pt = petal_set("crape_myrtle", 8, seed=seed, ppm=ppm, **ch)
    st = L.stem((0, 0, 0), (0, 1, 0), length * 0.9, 0.0018, 0.0006, wobble=0.35, seed=(seed, "a"))
    g = (0.40, 0.34, 0.16)
    out = [st.tube(g)]
    tw = []
    for i in range(15):
        t = 0.12 + 0.86 * i / 14
        p, T, r = st.at(t * st.length)
        a = i * GOLDEN
        o = np.array([math.cos(a), 0.45 + 0.5 * t, math.sin(a)])
        ln = width * 0.5 * (1.15 - 0.80 * t) * rng.uniform(0.8, 1.15)
        s2 = L.stem(p, o, ln, 0.0009, 0.0005, wobble=0.5, seed=(seed, i), n=10)
        out.append(s2.tube(g, sides=5))
        tw.append(s2)
    w = np.array([s.length for s in tw])
    for i in range(flowers + buds):
        s2 = tw[int(rng.choice(len(tw), p=w / w.sum()))]
        q, T, _ = s2.at(s2.length * rng.uniform(0.25, 1.0))
        o = unit(rng.normal(0, 1, 3) * [1, 0.8, 1] + T * 0.8 + [0, 0.35, 0.35])
        e = q + o * rng.uniform(0.005, 0.012)
        out.append(L.tube([q, (q + e) / 2 + rng.normal(0, 0.0006, 3), e], 0.0004, 0.0004, g, sides=4))
        if i >= flowers:
            c = np.array([0.40, 0.42, 0.20]) * rng.uniform(0.85, 1.1) if rng.random() < 0.7 else np.array([0.55, 0.22, 0.26])
            out.append(ball(e, rng.uniform(0.0022, 0.0033), c, (1, 1, 1.1), n=5, axis=o))
            continue
        fl = petals_round(pt, 6, 0.0016, 0.35, rng.uniform(0.80, 1.05), seed=(seed, i), jitter=0.20)
        fl.append(ball((0, 0, -0.0008), 0.0024, (0.42, 0.40, 0.20), n=4))
        a = rng.uniform(0, 6.28, 12)
        l_ = rng.uniform(0.003, 0.006, 12)
        ends = np.stack([np.cos(a) * l_ * 0.5, np.sin(a) * l_ * 0.5, l_], 1)
        fl.append(hairs(np.zeros((12, 3)), ends, 0.0003, (0.66, 0.36, 0.40)))
        fl += [ball(v, 0.0007, (0.72, 0.56, 0.12), n=3) for v in ends]
        R = frame_of(np.cross(o, [0.3, 0.2, 1.0]), o)
        out += [m.frame(R, e) for m in fl]
    return out


# ---------------------------------------------------------------- ears, needles, scale leaves

def foxtail_ear(seed=0, length=0.055, width=0.0085, bristle=0.0095, col=(0.36, 0.42, 0.15), hair=(0.52, 0.53, 0.28), hair_tip=None, bend=0.7, ppm=2000, dense=1.0):
    """Ear of the green foxtail (enokorogusa) from its foot at 0, 0, 0 to +y, nodding by `bend`: rows of small grains and soft bristles. hair_tip e.g. (0.42, 0.20, 0.20) = purple form."""
    rng = rng_of("ear", seed)
    st = L.stem((0, 0, 0), (rng.normal(0, 0.05), 1, 0), length, width * 0.12, width * 0.05, sag=bend, wobble=0.15, n=20, seed=(seed, 0), gravity=(rng.choice([-1, 1]) * 0.8, -0.6, 0))
    n = int(length / 0.055 * 330 * dense)
    out, p0, p1, cc = [st.tube(col, sides=5)], [], [], []
    G = ball((0, 0, 0), 1.0, (1, 1, 1), n=4)
    many = 4.0 * dense
    V, F, C = [], [], []
    for i in range(n):
        t = (i + rng.random()) / n
        p, T, _ = st.at(t * length)
        S = unit(np.cross(T, (0, 0, 1)))
        N = np.cross(S, T)
        a = i * GOLDEN + rng.normal(0, 0.2)
        o = S * math.cos(a) + N * math.sin(a)
        r = width / 2 * min(1, 0.60 + 2.2 * t, (1 - t) * 4 + 0.30) * rng.uniform(0.65, 1.0)
        d = unit(o + T * 0.9)
        c = p + o * r * 0.72
        size = 0.00125 * rng.uniform(0.85, 1.15) * width / 0.009
        R = frame_of(np.cross(d, o + T * 0.1 + 0.01), d)
        V.append((G.v * [size * 0.62, size * 0.62, size]) @ R.T + c)
        F.append(G.f + len(G.v) * i)
        C.append(np.concatenate([np.tile(np.asarray(col) * rng.uniform(0.78, 1.18) * [1 + 0.12 * rng.random(), 1, 0.9], (len(G.v), 1)), np.full((len(G.v), 1), 0.9)], 1))
        for _ in range(int(many) + (rng.random() < many % 1)):
            b = unit(o + T * rng.uniform(0.35, 1.2) + rng.normal(0, 0.22, 3))
            p0.append(c)
            p1.append(c + b * bristle * rng.uniform(0.45, 1.1))
            cc.append(np.asarray(hair) * rng.uniform(0.85, 1.12))
    out.append(Mesh(np.concatenate(V), np.concatenate(F), None, _solid(0.3), np.concatenate(C)))
    out.append(hairs(p0, p1, max(0.00011, 0.36 / ppm), np.array(cc), None if hair_tip is None else hair_tip, tip=0.5))
    return out


def culms(blades, n=9, height=0.50, radius=0.03, seed=0, ear=None, leaves=4, lean=0.35, var=0.35, col=(0.34, 0.39, 0.18), col1=(0.40, 0.42, 0.20), r=0.0011, sag=0.35, light=(0, 0.5, 0.85), top_leaf=0.72, scale=1.0):
    """Grass in ear from the front, foot at y = 0: n stalks that lean out, each with some blades and an ear. ear = function (seed) -> meshes that grow from 0, 0, 0 to +y (foxtail_ear ...)."""
    rng = rng_of("culms", seed)
    out = []
    for i in range(n):
        a, q = i * GOLDEN + rng.uniform(-0.4, 0.4), math.sqrt((i + 0.3) / n)
        x, z = q * math.cos(a), q * math.sin(a)
        h = height * rng.uniform(1 - var, 1.0)
        st = L.stem((x * radius, 0, z * radius), (x * lean + rng.normal(0, 0.10), 1, z * lean + rng.normal(0, 0.10)), h, r, r * 0.55, sag=sag * q, wobble=0.35, zigzag=0.03, n=22, seed=(seed, i))
        out.append(st.tube(col, col1))
        for k in range(leaves):
            t = (0.06 + top_leaf * (k + rng.uniform(0, 0.5)) / leaves)
            p, T, rr = st.at(t * h)
            b = a + k * math.pi + rng.normal(0, 0.5)
            o = np.array([math.cos(b), 0, math.sin(b)])
            d = unit(T * 0.95 + o * rng.uniform(0.35, 0.75))
            m = blades[int(rng.integers(len(blades)))].mesh(2, 14, scale * rng.uniform(0.75, 1.15) * (1 - 0.35 * abs(t - 0.35)), seed=int(rng.integers(1 << 30)), tint=(rng.uniform(0.94, 1.08),) * 3)
            out.append(m.frame(frame_of(d, unit(T * 0.6 - o * 0.5 + np.asarray(light, float) * 0.6 + rng.normal(0, 0.15, 3))), p))
        if ear is not None:
            p, T, _ = st.at(h)
            for m in flatten(ear((seed, i))):
                out.append(m.frame(frame_of(T, (0, 0, 1)), p))
    return out


def needles(n=60, length=0.11, seed=0, spread=1.0, twig=0.05, width=0.0011, pairs=True, col=(0.16, 0.235, 0.10), tip=(0.26, 0.29, 0.13), cone=(0.25, 1.25), old=0.04, bark=(0.33, 0.25, 0.17)):
    """Shoot of a pine (two needles in a sheath) or fir from the side: twig from 0, 0, 0 to +y. cone = angle of the needles to the twig at its tip and at its foot."""
    rng = rng_of("needles", seed)
    st = L.stem((0, 0, 0), (0, 1, 0), twig, 0.0028, 0.0018, wobble=0.15, seed=(seed, 0))
    out = [st.tube(bark, kind="bark", sides=7)]
    V, F, C, k = [], [], [], 0
    m = 7
    for i in range(n):
        t = (i + rng.random()) / n
        p, T, r = st.at(twig * (0.15 + 0.85 * t))
        S = unit(np.cross(T, (0, 0, 1)))
        N = np.cross(S, T)
        a = i * GOLDEN
        o = S * math.cos(a) + N * math.sin(a)
        an = (cone[1] + (cone[0] - cone[1]) * t ** 1.3) * spread * rng.uniform(0.75, 1.2)
        d = unit(T * math.cos(an) + o * math.sin(an) + rng.normal(0, 0.05, 3))
        c = (np.array([0.46, 0.32, 0.16]) if rng.random() < old else np.asarray(col) * rng.uniform(0.82, 1.2))
        for s in ((-1, 1) if pairs else (0,)):
            dd = unit(d + np.cross(d, o + 0.01) * 0.055 * s)
            ln = length * rng.uniform(0.82, 1.1)
            q = np.linspace(0, 1, m)[:, None]
            bow = unit(np.cross(dd, rng.normal(0, 1, 3))) * ln * rng.uniform(0, 0.06)
            line = p + o * r + dd * q * ln + bow * (q * (1 - q)) * 4 + np.array([0, -1, 0]) * q ** 2 * ln * 0.04
            u = unit(np.cross(dd, o + rng.normal(0, 0.4, 3)))
            z = np.cross(dd, u)
            w = width / 2 * np.minimum(1, (1 - q) * 9 + 0.12)
            ring = np.stack([line - u * w, line + z * w * 0.55, line + u * w, line - z * w * 0.35], 1)
            V.append(ring.reshape(-1, 3))
            i0 = np.arange(m - 1)[:, None] * 4 + np.arange(4)[None]
            i1 = np.arange(m - 1)[:, None] * 4 + (np.arange(4)[None] + 1) % 4
            f = np.concatenate([np.stack([i0, i1, i1 + 4], -1).reshape(-1, 3), np.stack([i0, i1 + 4, i0 + 4], -1).reshape(-1, 3)])
            F.append(f[:, ::-1] + k)
            e = np.clip((q - 0.85) / 0.15, 0, 1)
            C.append(np.concatenate([(np.asarray(c) * (1 - 0.6 * e) + np.asarray(tip) * 0.6 * e).repeat(4, 0), np.full((m * 4, 1), 0.35)], 1))
            k += m * 4
    v, f = np.concatenate(V), np.concatenate(F)
    me = Mesh(v, f, None, _solid(0.55), np.concatenate(C))
    q = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    mid = v.reshape(-1, 4, 3).mean(1).repeat(4, 0)
    if (np.einsum("ij,ij->i", q, v[f[:, 0]] - mid[f[:, 0]]) > 0).mean() < 0.5:
        me.f = me.f[:, ::-1]
    out.append(me)
    return out


def scale_spray(seed=0, length=0.09, col=(0.17, 0.25, 0.10), tip=(0.26, 0.33, 0.13), thick=0.0016, density=1.0, wild=0.35, order=3):
    """Spray of a juniper / kaizuka-ibuki: rope-like shoots covered with scale leaves, branching in all directions like a flame. Foot at 0, 0, 0, to +y."""
    rng = rng_of("scale", seed)
    out = []

    def shoot(p, d, ln, lvl, s):
        n = max(5, int(ln / (thick * 0.9)))
        st = L.stem(p, d, ln, thick * 0.62, thick * 0.40, wobble=0.6 * wild, n=n, seed=(seed, s), towards=(0, 1, 0), light=0.45)
        k = np.arange(n)
        rad = st.r * (1 + 0.30 * np.where(k % 2, 1, -1)) * np.minimum(1, (n - k) / 2.5)                 # the scales make the shoot knobbly
        c = np.asarray(col) * rng.uniform(0.85, 1.15)
        out.append(L.tube(st.p, 0, 0, c, np.asarray(tip) * rng.uniform(0.9, 1.1), sides=5, radii=np.maximum(rad, 1e-4), mat=_solid(0.35), through=0.35))
        if lvl <= 0:
            return
        m = max(2, int(ln / (thick * 4.2) * density))
        for i in range(m):
            t = 0.12 + 0.80 * (i + rng.random() * 0.6) / m
            q, T, _ = st.at(t * ln)
            a = i * GOLDEN + rng.normal(0, 0.4)
            S = unit(np.cross(T, (0.1, 0.1, 1)))
            o = S * math.cos(a) + np.cross(S, T) * math.sin(a)
            shoot(q, unit(T + o * rng.uniform(0.55, 0.95)), ln * (0.62 - 0.32 * t) * rng.uniform(0.7, 1.2), lvl - 1, "%s.%d" % (s, i))
    shoot(np.zeros(3), (0, 1, 0), length, order - 1, "0")
    return out


def frond(leaflets, pairs=24, length=0.45, seed=0, sag=0.7, sizes=(0.55, 1.0, 0.9, 0.6, 0.18), stalk=0.12, col=(0.34, 0.33, 0.15), r=0.0016, angle=1.25, scale=1.0, **shape):
    """Frond of a fern: many leaflets in pairs, longest in the lower half. leaflets = leaves or whole small fronds (lists of meshes) for twice-cut ferns."""
    return L.pinnate(leaflets, pairs, length, seed, r, col, angle, True, sizes, stalk, sag, **shape) if scale == 1.0 else A.moved(L.pinnate(leaflets, pairs, length, seed, r, col, angle, True, sizes, stalk, sag, **shape), scale=scale)


def scattered(pieces, n, w, h, seed=0, flat=0.15, z=0.004, scale=(0.8, 1.2)):
    """Litter seen from above: n pieces (Leaf or lists of meshes) thrown on a w x h rectangle, turned at random, some with the underside up."""
    rng = rng_of("litter", seed)
    out = []
    for i in range(n):
        q = pieces[int(rng.integers(len(pieces)))]
        a = rng.uniform(0, 6.283)
        up = np.array([rng.normal(0, flat), rng.normal(0, flat), 1 if rng.random() < 0.6 else -1])
        R = frame_of((math.cos(a), math.sin(a), rng.normal(0, flat)), up)
        p = (rng.uniform(0, w), rng.uniform(0, h), i * z / max(n, 1) + rng.uniform(0, z))
        out += [m.frame(R, p) for m in L.stalked(q, rng, rng.uniform(*scale))]
    return out
