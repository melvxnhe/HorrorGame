"""people_prepare.py - makes the figures of the vehicles (drivers, riders, bus passengers) from the MakeHuman CC0 data: morphs a general body, dresses it,
sits it down with the hands on the wheel / the lap / the bars, bakes the self-shadow, reduces it and packs one small atlas per figure.

    <bpy python> people_prepare.py --mh <data folder, see mhdata.py> [--only a,b] [--preview <folder>]

Out: src/<figure>.npz (posed mesh, hip-local Blender axes: x = the person's left, front -Y, z up, metres; origin = the seat cushion under the pelvis)
and Assets/Iwatsuki/Art/People/People_<figure>_Albedo.png + People_<figure>_Pack.png (R normal x, G normal y, B = 1, A = cut-out of the hair).
The generators of the vehicles only read src/ (people.py), so the data folder is needed only to change a figure. DECISIONS FR-330."""
import argparse
import copy
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402
from PIL import Image, ImageFilter  # noqa: E402

import drape as DR  # noqa: E402
import mhdata as H  # noqa: E402
from people import FP_SEAT  # noqa: E402

ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
ART = os.path.join(ROOT, "Assets", "Iwatsuki", "Art", "People")
SRC = os.path.join(HERE, "src")
Image.MAX_IMAGE_PIXELS = 10 ** 9

# ------------------------------------------------------------------------------------------------ colours of the parts


def lum(a):
    return a[..., :3] @ np.array([0.299, 0.587, 0.114])


def blur(a, r):
    return np.asarray(Image.fromarray(np.uint8(np.clip(a, 0, 1) * 255)).filter(ImageFilter.GaussianBlur(r)), float) / 255


def op_mul(rgb):
    return lambda a, m: a[..., :3] * np.array(rgb)


def op_cloth(rgb, detail=0.6, ao=0.7):
    """Plain cloth in one colour: the folds of the source texture (its fine light and dark) and of its shadow map stay, its print goes."""
    def f(a, m):
        v = lum(a)
        d = np.clip(v / np.maximum(blur(v, max(a.shape[0] // 40, 2)), 0.05), 0.6, 1.4)
        out = np.ones(v.shape) * (1 + detail * (d - 1))
        if m.get("ao") is not None:
            out = out * (1 - ao + ao * np.clip(m["ao"], 0.25, 1))
        return np.array(rgb) * out[..., None]
    return f


def op_ao(rgb, ao=0.8):
    """One colour times the shadow map only (for prints that must go completely)."""
    def f(a, m):
        o = np.ones(a.shape[:2]) if m.get("ao") is None else 1 - ao + ao * np.clip(m["ao"], 0.25, 1)
        return np.array(rgb) * o[..., None]
    return f


def op_gray(rgb, gain=1.0, gamma=1.0):
    return lambda a, m: np.array(rgb) * (np.clip(lum(a) * gain, 0, 1) ** gamma)[..., None]


def op_mute(k, rgb):
    """k = how much of the colour goes (prints that would shout), then a tint."""
    return lambda a, m: (a[..., :3] * (1 - k) + lum(a)[..., None] * k) * np.array(rgb)


def op_shoe(rgb, sock=(0.10, 0.10, 0.12)):
    """Shoes tinted, the pale socks of the source in another colour."""
    def f(a, m):
        v = lum(a)
        pale = np.clip((v - 0.42) * 6, 0, 1) * np.clip(1 - (a[..., :3].max(2) - a[..., :3].min(2)) * 5, 0, 1)
        return a[..., :3] * np.array(rgb) * (1 - pale[..., None]) + np.array(sock) * (0.6 + 0.6 * v[..., None]) * pale[..., None]
    return f


# ------------------------------------------------------------------------------------------------ parts
class Part:
    def __init__(self, name, kind, v, w, f, ft, vt, img, op=None, nrm=None, ao=None, tint=False, cut=False, px=1.0, share=1.0):
        self.name, self.kind, self.v, self.w, self.f, self.ft, self.vt = name, kind, np.asarray(v, float), w, f, ft, np.asarray(vt, float)
        self.img, self.op, self.nrm, self.ao, self.tint, self.cut, self.px, self.share = img, op, nrm, ao, tint, cut, px, share

    def drop(self, keep):
        self.f = [x for x, k in zip(self.f, keep) if k]
        self.ft = [x for x, k in zip(self.ft, keep) if k]


def find(d, *pats):
    for p in pats:
        for q in sorted(os.listdir(d)):
            if p in q.lower() and q.lower().endswith((".png", ".jpg")):
                return os.path.join(d, q)
    return None


CLO = {"casual1": "sys/x/clothes/male_casualsuit01/male_casualsuit01", "casual3": "sys/x/clothes/male_casualsuit03/male_casualsuit03",
       "tee4": "sys/x/clothes/male_casualsuit04/male_casualsuit04", "tee6": "sys/x/clothes/male_casualsuit06/male_casualsuit06",
       "suit": "sys/x/clothes/male_elegantsuit01/male_elegantsuit01", "fsuit": "sys/x/clothes/female_elegantsuit01/female_elegantsuit01",
       "ftee1": "sys/x/clothes/female_casualsuit01/female_casualsuit01", "work": "sys/x/clothes/male_worksuit01/male_worksuit01",
       "polo": "shirts/x/clothes/namuhekam_male_polo_shirt/namuhekam_male_polo_shirt", "wool": "pants/x/clothes/toigo_wool_pants/toigo_wool_pants",
       "cargo": "pants/x/clothes/cortu_cargo_pants/cortu_cargo_pants", "sweater": "shirts/x/clothes/toigo_fisherman_sweater/toigo_fisherman_sweater",
       "tshirt": "shirts/x/clothes/toigo_basic_tucked_t-shirt/toigo_basic_tucked_t-shirt",
       "shoes1": "sys/x/clothes/shoes01/shoes01", "shoes4": "sys/x/clothes/shoes04/shoes04", "shoes5": "sys/x/clothes/shoes05/shoes05"}
HAIR = {k: "sys/x/hair/%s/%s" % (k, k) for k in ("short01", "short02", "short03", "short04", "bob01", "bob02", "ponytail01")}


def clothing(key, body, **k):
    c = H.load_clo(os.path.join(H.D, (CLO.get(key) or HAIR.get(key) or key) + ".mhclo"))
    dif = find(c["dir"], "diff", "base_color", "wool", "basic.png", "knit.png", "cap.png", "eyebrow")
    p = Part(key, k.pop("kind", "cloth"), H.to_blender(H.fit(c, body)), H.clo_weights(c), c["f"], c["ft"], c["vt"], dif,
             nrm=find(c["dir"], "normal_opengl", "normal", "norm"), ao=find(c["dir"], "_ao"), **k)
    p.delete = c["delete"]
    return p


def split_suit(p, zc):
    """A one-piece suit of the source (shirt + trousers in one file) as two parts, by its loose shells: centre above zc = top."""
    par = list(range(len(p.v)))

    def fnd(x):
        while par[x] != x:
            par[x] = par[par[x]]
            x = par[x]
        return x
    for q in p.f:
        for i in q[1:]:
            par[fnd(i)] = fnd(q[0])
    z = {}
    for i in range(len(p.v)):
        z.setdefault(fnd(i), []).append(p.v[i, 2])
    up = {k for k, v in z.items() if np.mean(v) > zc}
    one = {k for k, v in z.items() if min(v) < zc - 0.5 and max(v) > zc + 0.3}            # shirt and trousers in one shell: cut at the belt
    a, b = copy.copy(p), copy.copy(p)
    top = [np.mean([p.v[i, 2] for i in q]) > zc + 0.045 if fnd(q[0]) in one else fnd(q[0]) in up for q in p.f]
    a.drop(top)
    b.drop([not t for t in top])
    a.name, b.name = p.name + "_top", p.name + "_legs"
    return a, b


def swatch(rgb, seed=0, band=None):
    """Small plain cloth / lacquer picture for own geometry (hats)."""
    r = np.random.RandomState(seed)
    a = np.ones((64, 64, 3)) * np.array(rgb) * (1 + 0.05 * (r.rand(64, 64, 1) - 0.5))
    if band is not None:
        a[44:60] = np.array(band) * (1 + 0.05 * (r.rand(16, 64, 1) - 0.5))
    return a


def hat(kind, rig, body, rgb, band=None):
    """Own caps on the skull: 'peaked' (driver's cap), 'ball' (baseball cap), 'half' (half helmet). Rest pose, all on the head bone."""
    p = H.to_blender(body)
    sel = np.where(H.WM[:H.NBODY, H.BI["head"]] > 0.6)[0]
    q = p[sel]
    top = q[:, 2].max()
    eye = rig.J["head"][2] + 0.62 * (top - rig.J["head"][2]) if "eye" not in rig.J else rig.J["eye"][2]
    zl = eye + 0.043                                             # hat line on the forehead
    s = q[np.abs(q[:, 2] - zl) < 0.012]
    cx, cy = 0.0, (s[:, 1].min() + s[:, 1].max()) / 2
    a, b = np.abs(s[:, 0]).max() + 0.011, (s[:, 1].max() - s[:, 1].min()) / 2 + 0.011
    n = 28
    rows = {"peaked": [(0.0, 1.0, 1.0), (0.029, 1.02, 1.02), (0.031, 1.03, 1.03), (0.049, 1.13, 1.12), (0.059, 1.15, 1.13), (0.069, 1.05, 1.04), (0.081, 0.6, 0.6), (0.087, 0, 0)],
            "ball": [(-0.004, 1.0, 1.0), (0.03, 1.02, 1.02), (0.065, 0.93, 0.93), (0.092, 0.72, 0.74), (0.108, 0.40, 0.42), (0.113, 0, 0)],
            "half": [(-0.026, 1.07, 1.07), (-0.022, 1.12, 1.11), (0.02, 1.13, 1.12), (0.060, 1.02, 1.02), (0.090, 0.78, 0.78), (0.109, 0.44, 0.44), (0.115, 0, 0)]}[kind]
    V, F, FT, VT = [], [], [], []
    for i, (h, kx, ky) in enumerate(rows):
        for j in range(n + 1):
            t = 2 * math.pi * j / n + math.pi                       # the seam of the picture at the back
            tilt = -0.10 * (math.cos(t)) * b * (1 if kind != "half" else 0.6)        # front (-y, t = 0) a little higher... back lower
            y = -math.cos(t) * b * ky
            back = 0.020 * (1 - math.cos(t)) / 2 if h < 0.05 else 0.0
            V.append((cx + math.sin(t) * a * kx, cy + y, zl + h - back - tilt * 0.5 + (0.012 * math.cos(t) if kind == "peaked" and h > 0.05 else 0)))
            VT.append((j / n, 0.30 + 0.68 * i / (len(rows) - 1)))
    for i in range(len(rows) - 1):
        for j in range(n):
            q4 = [i * (n + 1) + j, i * (n + 1) + j + 1, (i + 1) * (n + 1) + j + 1, (i + 1) * (n + 1) + j]
            g4 = [i * (n + 1) + j, i * (n + 1) + (j + 1) % n, (i + 1) * (n + 1) + (j + 1) % n, (i + 1) * (n + 1) + j]      # one closed shell
            if i == len(rows) - 2:
                g4, q4 = [g4[0], g4[1], (i + 1) * (n + 1)], q4[:3]
            F.append(g4), FT.append(q4)
    if kind != "half":                                            # the visor: a curved plate in front, both faces
        m = 12
        ln, dr = (0.052, 0.030) if kind == "peaked" else (0.072, 0.012)
        half = math.radians(62 if kind == "peaked" else 56)
        for side in (0, 1):
            o = len(V)
            for r_ in range(4):
                for j in range(m + 1):
                    t = -half + 2 * half * j / m
                    k = r_ / 3
                    e = math.cos(t / half * math.pi / 2) ** 0.6
                    x, y = math.sin(t) * a * 1.02, -math.cos(t) * b * 1.02
                    z = zl + 0.004 + 0.045 * 0.10 * b
                    V.append((x * (1 + 0.10 * k * e), cy + y - ln * k * e, z - dr * k * e - 0.010 * abs(math.sin(t)) * k - 0.0025 * side))
                    VT.append((j / m, 0.02 + 0.2 * k))
            for r_ in range(3):
                for j in range(m):
                    q4 = [o + r_ * (m + 1) + j, o + r_ * (m + 1) + j + 1, o + (r_ + 1) * (m + 1) + j + 1, o + (r_ + 1) * (m + 1) + j]
                    q4 = q4[::-1] if side == 0 else q4
                    F.append(q4), FT.append(q4)
    w = np.zeros((len(V), len(H.BONES)))
    w[:, H.BI["head"]] = 1
    f2, ft2 = [], []
    for x, y in zip(F, FT):                                       # drop the degenerate corners at the pole
        f2.append(x), ft2.append(y)
    pt = Part("hat", "hat", V, w, f2, ft2, VT, swatch(rgb, 3, band), px=0.35, share=0.5)
    pt.line = zl
    return pt


# ------------------------------------------------------------------------------------------------ geometry helpers
def tri_list(f):
    return [(q[0], q[i], q[i + 1]) for q in f for i in range(1, len(q) - 1)]


def normals(v, f):
    t = np.array(tri_list(f))
    n = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    o = np.zeros_like(v)
    for k in range(3):
        np.add.at(o, t[:, k], n)
    ln = np.linalg.norm(o, axis=1, keepdims=True)
    return o / np.maximum(ln, 1e-12)


def hide_under(inner, outer, dist=0.035, rings=2):
    """Faces of `inner` that lie under `outer` (rest pose), without the last rings at the hems, so nothing shows a gap."""
    bvh = BVHTree.FromPolygons([tuple(x) for x in outer.v], outer.f)
    n = normals(inner.v, inner.f)
    used = sorted({i for q in inner.f for i in q})
    cov = np.zeros(len(inner.v), bool)
    for i in used:
        p = Vector(inner.v[i])
        hit = bvh.ray_cast(p - Vector(n[i]) * 0.004, Vector(n[i]), dist)
        cov[i] = hit[0] is not None
    for _ in range(2):                                           # close pin holes in the covered area
        nx = cov.copy()
        for q in inner.f:
            if sum(cov[i] for i in q) * 2 >= len(q):
                nx[list(q)] = True
        cov = nx
    inner.under = getattr(inner, "under", np.zeros(len(inner.v), bool)) | cov
    for _ in range(rings + 2):
        nx = cov.copy()
        for q in inner.f:
            if not all(cov[i] for i in q):
                nx[list(q)] = False
        cov = nx
    inner.drop([not all(cov[i] for i in q) for q in inner.f])


def islands(p):
    """Connected UV pieces of the faces that are left, as (bbox, face list); pieces whose boxes overlap are taken together."""
    par = {}

    def fnd(x):
        while par.setdefault(x, x) != x:
            par[x] = par[par[x]]
            x = par[x]
        return x
    for q in p.ft:
        for i in q[1:]:
            par[fnd(i)] = fnd(q[0])
    g = {}
    for k, q in enumerate(p.ft):
        g.setdefault(fnd(q[0]), []).append(k)
    box = []
    for fs in g.values():
        uv = p.vt[[i for k in fs for i in p.ft[k]]]
        box.append([uv[:, 0].min(), uv[:, 1].min(), uv[:, 0].max(), uv[:, 1].max(), fs])
    go = True
    while go:
        go = False
        for i in range(len(box)):
            for j in range(i + 1, len(box)):
                a, b = box[i], box[j]
                if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
                    box[i] = [min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]), a[4] + b[4]]
                    del box[j]
                    go = True
                    break
            if go:
                break
    return box


def pack(rects, size, pad=3):
    """rects = [(w, h)] in px at scale 1 -> (scale, [(x, y, w, h)]) on a size x size sheet; skyline packing, largest scale that fits."""
    def attempt(s):
        order = sorted(range(len(rects)), key=lambda i: -rects[i][1])
        sky = [0] * size
        out = [None] * len(rects)
        for i in order:
            w, h = max(int(rects[i][0] * s), 2) + 2 * pad, max(int(rects[i][1] * s), 2) + 2 * pad
            if w > size or h > size:
                return None
            best = None
            x = 0
            while x + w <= size:
                y = max(sky[x:x + w])
                if y + h <= size and (best is None or y < best[1]):
                    best = (x, y)
                x += 4
            if best is None:
                return None
            for k in range(best[0], best[0] + w):
                sky[k] = best[1] + h
            out[i] = (best[0] + pad, best[1] + pad, w - 2 * pad, h - 2 * pad)
        return out
    lo, hi, res = 0.02, 6.0, None
    for _ in range(18):
        mid = (lo + hi) / 2
        r = attempt(mid)
        if r:
            lo, res = mid, r
        else:
            hi = mid
    return lo, res


_IMG = {}


def picture(src):
    if isinstance(src, np.ndarray):
        a = src
        return a if a.shape[2] == 4 else np.concatenate([a, np.ones(a.shape[:2] + (1,))], 2)
    if src not in _IMG:
        im = Image.open(src)
        if max(im.size) > 2048:
            im = im.resize((2048, 2048 * im.size[1] // im.size[0]), Image.LANCZOS)
        _IMG[src] = np.asarray(im.convert("RGBA"), np.float32) / 255
    return _IMG[src]


def crop(a, box, w, h, pad=3):
    """Part of picture a (v up) at uv box, resized to w x h plus a border of pad px (taken from the picture around it)."""
    ph, pw = a.shape[:2]
    u0, v0, u1, v1 = box
    du, dv = (u1 - u0) / w * pad, (v1 - v0) / h * pad
    x0, x1, y0, y1 = (u0 - du) * pw, (u1 + du) * pw, (1 - v1 - dv) * ph, (1 - v0 + dv) * ph
    out = []
    for c in range(a.shape[2]):
        im = Image.fromarray(np.pad(a[..., c], 64, mode="edge").astype(np.float32))
        out.append(np.asarray(im.resize((w + 2 * pad, h + 2 * pad), Image.LANCZOS, box=(max(x0 + 64, 0), max(y0 + 64, 0), min(x1 + 64, pw + 128), min(y1 + 64, ph + 128)))))
    return np.clip(np.stack(out, 2), 0, 1)


def atlas(parts, size, psize):
    rect, ref = [], []
    for p in parts:
        t3 = p.v
        for b in islands(p):
            a3 = auv = 0.0
            for k in b[4]:
                q, r = p.f[k], p.ft[k]
                for i in range(1, len(q) - 1):
                    a3 += np.linalg.norm(np.cross(t3[q[i]] - t3[q[0]], t3[q[i + 1]] - t3[q[0]])) / 2
                    e, g = p.vt[r[i]] - p.vt[r[0]], p.vt[r[i + 1]] - p.vt[r[0]]
                    auv += abs(e[0] * g[1] - e[1] * g[0]) / 2
            k = math.sqrt(a3 / max(auv, 1e-9)) * 1000 * p.px            # px per uv unit at 1000 px per metre
            rect.append(((b[2] - b[0]) * k, (b[3] - b[1]) * k))
            ref.append((p, b))
    s, pos = pack(rect, size)
    col = np.ones((size, size, 3)) * 0.2
    nrm = np.ones((size, size, 3)) * np.array([0.5, 0.5, 1.0])
    alp = np.ones((size, size))
    for p in parts:
        p.uv = np.zeros((sum(len(q) for q in p.f), 2))
        p.base = np.cumsum([0] + [len(q) for q in p.f])
    for (p, b), (x, y, w, h) in zip(ref, pos):
        c = crop(picture(p.img), b[:4], w, h)
        m = {"ao": crop(picture(p.ao), b[:4], w, h)[..., 0] if p.ao else None}
        sl = (slice(y - 3, y + h + 3), slice(x - 3, x + w + 3))
        if p.cut:                                                       # colour under the cut-out: pull the hair colour outwards
            al = c[..., 3]
            wgt = blur(al, 6) + 1e-3
            fill = np.stack([blur(c[..., i] * al, 6) / wgt for i in range(3)], 2)
            c = np.concatenate([np.clip(np.where(al[..., None] > 0.5, c[..., :3], fill), 0, 1), al[..., None]], 2)
            alp[sl] = al
        col[sl] = np.clip(p.op(c, m) if p.op else c[..., :3], 0, 1)
        if p.nrm:
            nrm[sl] = crop(picture(p.nrm), b[:4], w, h)[..., :3]
        for k in b[4]:
            for i, j in enumerate(p.ft[k]):
                u = (p.vt[j] - (b[0], b[1])) / (max(b[2] - b[0], 1e-9), max(b[3] - b[1], 1e-9))
                p.uv[p.base[k] + i] = ((x + u[0] * w) / size, 1 - (y + (1 - u[1]) * h) / size)
    pk = np.concatenate([nrm[..., :2], np.ones((size, size, 1)), alp[..., None]], 2)
    pk = Image.fromarray(np.uint8(pk * 255 + 0.5), "RGBA")
    if psize != size:
        pk = pk.resize((psize, psize), Image.BOX)
    return Image.fromarray(np.uint8(col * 255 + 0.5)), pk, s


# ------------------------------------------------------------------------------------------------ reduce + shade
def reduce_part(p, tris):
    """Collapse decimation (keeps the UV seams), then the smooth normals of the full mesh on the corners. -> V (n,3), tri (m,3), uv (m,3,2), N (m,3,3)"""
    me = bpy.data.meshes.new(p.name)
    me.from_pydata([tuple(x) for x in p.pv], [], p.f)
    uv = me.uv_layers.new()
    uv.data.foreach_set("uv", p.uv.ravel())
    me.polygons.foreach_set("use_smooth", [True] * len(p.f))
    ob = bpy.data.objects.new(p.name, me)
    bpy.context.scene.collection.objects.link(ob)
    n0 = len(tri_list(p.f))
    if tris < n0:
        md = ob.modifiers.new("d", "DECIMATE")
        md.ratio = tris / n0
        md.use_collapse_triangulate = True
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    ev.calc_loop_triangles()
    lt = ev.loop_triangles
    V = np.array([v.co for v in ev.vertices]).reshape(-1, 3)
    T = np.array([t.vertices for t in lt], int).reshape(-1, 3)
    L = np.array([t.loops for t in lt], int).reshape(-1, 3)
    U = np.zeros(len(ev.loops) * 2)
    ev.uv_layers[0].data.foreach_get("uv", U)
    U = U.reshape(-1, 2)[L]
    fn = normals(p.pv, p.f)
    bvh = BVHTree.FromPolygons([tuple(x) for x in p.pv], tri_list(p.f))
    tl = tri_list(p.f)
    N = np.zeros_like(V)
    own = normals(V, [tuple(t) for t in T])
    for i, v in enumerate(V):
        loc, nn, k, _ = bvh.find_nearest(Vector(v))
        a, b, c = tl[k]
        N[i] = fn[a] + fn[b] + fn[c] if p.kind == "hat" else sum(fn[j] / (np.linalg.norm(p.pv[j] - v) + 1e-3) for j in (a, b, c))
        N[i] /= max(np.linalg.norm(N[i]), 1e-9)
        if N[i] @ own[i] < -0.2 and p.kind != "hair":
            N[i] = own[i]
    bpy.data.objects.remove(ob)
    return V, T, U, N[T]


def shade(V, N, bvhs, seat, rays=72, reach=0.45):
    """Open sky fraction of a point (cosine weighted), against the figure itself and its seat; soft, for the ambient light."""
    r = np.random.RandomState(5)
    u1, u2 = r.rand(rays), r.rand(rays)
    d = np.stack([np.sqrt(u1) * np.cos(2 * np.pi * u2), np.sqrt(u1) * np.sin(2 * np.pi * u2), np.sqrt(1 - u1)], 1)
    out = np.ones(len(V))
    for i, (p, n) in enumerate(zip(V, N)):
        t = np.cross(n, [0, 0, 1.0] if abs(n[2]) < 0.9 else [1.0, 0, 0])
        t /= max(np.linalg.norm(t), 1e-9)
        m = np.stack([t, np.cross(n, t), n], 1)
        q = Vector(p + n * 0.006)
        s = 0.0
        for k in d:
            w = Vector(m @ k)
            h = None
            for b in bvhs:
                a = b.ray_cast(q, w, reach)
                if a[0] is not None:
                    h = a[3] if h is None else min(h, a[3])
            if h is None:
                s += 1
            else:
                s += (h / reach) ** 1.2 * 0.8
        out[i] = s / rays
    return out


def seat_mesh(back=True):
    v = [(-0.25, -0.45, -0.02), (0.25, -0.45, -0.02), (0.25, 0.16, -0.02), (-0.25, 0.16, -0.02), (-0.25, 0.29, 0.62), (0.25, 0.29, 0.62)]
    return v, [(0, 1, 2, 3), (3, 2, 5, 4)] if back else [(0, 1, 2, 3)]


# ------------------------------------------------------------------------------------------------ the people
MH_SKIN = "sys/x/skins/%s/%s"
SKINS = {"m1": ("young_asian_male", None), "m2": ("middleage_asian_male", None), "m3": ("old_asian_male", None),
         "f1": ("young_asian_female", None), "f2": ("middleage_asian_female", None), "f3": ("old_asian_female", None)}
TONE = (0.86, 0.80, 0.76)                      # the source skins are lit pictures: a little darker and less pink, so they do not glow in the evening
NAVY, BLACK = (0.045, 0.055, 0.09), (0.05, 0.05, 0.055)

CHARS = {
    "man": dict(sex="male", age=46, fat=0.22, height=0.12, skin="m2", brow="eyebrow006", hair=("short02", op_gray((0.38, 0.33, 0.30), 1.1)),
                clothes=[("polo", op_ao((0.62, 0.62, 0.62)), True), ("wool", op_mul((0.55, 0.56, 0.60)), False), ("shoes4", op_shoe((0.9, 0.9, 0.9)), False)],
                poses=("ride", "drive_m")),
    "woman": dict(sex="female", age=34, fat=0.0, height=0.16, skin="f1", brow="eyebrow003", hair=("bob01", op_gray((0.51, 0.42, 0.36), 1.3)),
                  clothes=[("fsuit", op_mute(0.72, (0.98, 0.97, 1.02)), False), ("shoes4", op_shoe((0.8, 0.8, 0.8), (0.16, 0.14, 0.14)), False)], poses=("bus_f", "drive_f")),
    "youth": dict(sex="male", age=25, fat=-0.15, height=0.17, skin="m1", brow="eyebrow001", hair=("short01", op_gray((0.62, 0.56, 0.52), 1.2)),
                  clothes=[("tee6", (op_ao((0.80, 0.80, 0.79), 0.5), op_mul((0.62, 0.62, 0.66))), True), ("shoes5", op_mul((0.75, 0.75, 0.75)), False)], hand_px=2.4,
                  poses=("bus_phone", "cycle", "fp_bike", "fp_share")),
    "elder": dict(sex="female", age=82, fat=0.15, height=0.02, skin="f3", brow="eyebrow003", hair=("short03", op_gray((0.66, 0.63, 0.60), 1.5, 0.8)),
                  clothes=[("casual3", (op_ao((0.66, 0.59, 0.57), 0.7), op_gray((0.34, 0.32, 0.33), 1.5)), False), ("shoes1", op_shoe((0.45, 0.42, 0.42), (0.45, 0.42, 0.40)), False)],
                  poses=("bus_bag",)),
    "taxi": dict(sex="male", age=64, fat=0.1, height=0.10, skin="m3", tone=(0.76, 0.80, 0.82), brow="eyebrow006", hair=("short04", op_gray((0.42, 0.41, 0.40), 1.7)),
                 clothes=[("suit", None, False), ("shoes4", op_shoe((0.8, 0.8, 0.8)), False)], hats={"": ("peaked", BLACK, (0.10, 0.10, 0.11))}, gloves=True,
                 poses=("taxi",)),
    "busman": dict(sex="male", age=52, fat=0.3, height=0.13, skin="m2", brow="eyebrow006", hair=("short04", op_gray((0.36, 0.34, 0.32), 1.2)),
                   clothes=[("casual3", (op_ao((0.62, 0.68, 0.76), 0.6), op_gray((0.10, 0.11, 0.16), 2.2)), False), ("shoes4", op_shoe((0.8, 0.8, 0.8)), False)], hats={"": ("peaked", NAVY, (0.02, 0.025, 0.05))}, gloves=True,
                   poses=("busman",)),
    "worker": dict(sex="male", age=58, fat=-0.1, height=0.08, skin="m3", tone=(0.78, 0.80, 0.80), brow="eyebrow006", hair=("short04", op_gray((0.35, 0.33, 0.31), 1.5)),
                   clothes=[("casual1", (op_gray((0.62, 0.62, 0.60), 2.0), op_mul((0.8, 0.8, 0.8))), True), ("shoes1", op_shoe((0.5, 0.5, 0.5)), False)],
                   hats={"drive_o": ("ball", (0.16, 0.20, 0.17), None), "scoot": ("half", (0.72, 0.72, 0.70), None)}, size=512, psize=512, poses=("drive_o", "scoot")),
}


def wheel_hands(rig, c, tilt, r, deg, tube=0.016):
    """Hands at ten to two on a rim: centre c, tilt = angle of the wheel's normal above the horizontal (towards the driver)."""
    nr = np.array([0, math.cos(tilt), math.sin(tilt)])
    up = np.array([0, -math.sin(tilt), math.cos(tilt)])
    miss = []
    for s, sg in (("l", 1), ("r", -1)):
        rad = np.array([sg * math.sin(math.radians(deg)), 0, 0]) + up * math.cos(math.radians(deg))
        ph = math.radians(38)
        n = -rad * math.cos(ph) - nr * math.sin(ph)
        d = -nr * math.cos(ph) + rad * math.sin(ph)
        miss.append(rig.hand(s, np.array(c) + rad * r, d, n, curl=(52, 112, 150), pole=(sg * 0.55, 0.25, -1), off=tube + 0.012, thumb=12))
    return miss


def legs(rig, ankles, foot=0.0, out=8, pole=None):
    m = []
    for s, sg in (("l", 1), ("r", -1)):
        a = ankles[0 if s == "l" else 1] if isinstance(ankles[0], (tuple, list)) else (sg * ankles[0], ankles[1], ankles[2])
        m.append(rig.limb("thigh_" + s, "calf_" + s, "foot_" + s, a, pole or (sg * 0.10, -0.5, 1), (0, -1, 0)))
        rig.R["foot_" + s] = H.rot((0, 0, 1), sg * out) @ H.rot((1, 0, 0), foot)
    rig.solve()
    return m


def torso(rig, pelvis, chest, neck, head, yaw=0.0, turn=0.0):
    """Lean (deg, + = forward) of pelvis, chest, neck and head; yaw / turn = head / chest to the person's left."""
    x, z = (1, 0, 0), (0, 0, 1)
    for b, k in (("pelvis", 0.0), ("spine_01", 0.35), ("spine_02", 0.7), ("spine_03", 1.0)):
        rig.R[b] = H.rot(z, turn * k) @ H.rot(x, pelvis + (chest - pelvis) * k)
    rig.R["neck_01"] = H.rot(z, turn + (yaw - turn) * 0.45) @ H.rot(x, neck)
    rig.R["head"] = H.rot(z, yaw) @ H.rot(x, head)
    rig.solve()


def shoulders(rig, fwd=8, drop=0):
    for s, sg in (("l", 1), ("r", -1)):
        rig.R["clavicle_" + s] = H.rot((0, 0, 1), -sg * fwd) @ H.rot((0, 1, 0), sg * drop) @ rig.Q["spine_03"]
    rig.solve()


def P_ride(r):
    torso(r, -16, -6, 8, 3, yaw=5)
    shoulders(r, 10, 4)
    return legs(r, (0.12, -0.70, -0.25), foot=-24) + wheel_hands(r, (0, -0.48, 0.39), 0.45, 0.185, 62)


def P_drive_m(r):
    torso(r, -15, -5, 7, 2, yaw=-3)
    shoulders(r, 10, 4)
    return legs(r, (0.12, -0.70, -0.25), foot=-24) + wheel_hands(r, (0, -0.50, 0.38), 0.45, 0.185, 66)


def P_drive_f(r):
    torso(r, -12, -1, 10, 4, yaw=4)
    shoulders(r, 13, 5)
    return legs(r, (0.09, -0.66, -0.25), foot=-24) + wheel_hands(r, (0, -0.48, 0.38), 0.45, 0.185, 70)


def P_drive_o(r):
    torso(r, -10, 5, 14, 5)
    shoulders(r, 12, 2)
    return legs(r, (0.13, -0.62, -0.32), foot=-14) + wheel_hands(r, (0, -0.42, 0.34), 0.75, 0.185, 76)


def P_taxi(r):
    torso(r, -15, -5, 9, 3)
    shoulders(r, 10, 4)
    return legs(r, (0.13, -0.68, -0.25), foot=-22) + wheel_hands(r, TAXI_WHEEL[0], TAXI_WHEEL[1], 0.185, 60)


def P_busman(r):
    torso(r, -10, 0, 9, 4)
    shoulders(r, 14, 3)
    return legs(r, (0.16, -0.50, -0.37), foot=-6, out=12) + wheel_hands(r, (0, -0.46, 0.33), math.pi / 3, 0.22, 60)


def P_bus_f(r):                                   # looks out of the window, one hand on the other in the lap
    torso(r, -14, -8, 3, -4, yaw=38, turn=5)
    shoulders(r, 6, 6)
    m = legs(r, [(0.075, -0.46, -0.36), (-0.055, -0.44, -0.36)], foot=0, out=2)
    m.append(r.hand("l", (0.03, -0.28, 0.165), (-0.75, -0.65, -0.10), (-0.1, 0, -1), curl=(18, 34, 44), pole=(0.7, 0.35, -1), off=0.016))
    m.append(r.hand("r", (-0.03, -0.26, 0.19), (0.80, -0.55, -0.10), (0.1, 0, -1), curl=(22, 40, 50), pole=(-0.7, 0.35, -1), off=0.016))
    return m


def P_bus_phone(r):                               # bent over the phone in his left hand, the forearm on the thigh; the other hand lies there
    torso(r, -6, 18, 32, 38, yaw=6)
    shoulders(r, 12, 6)
    m = legs(r, [(0.15, -0.43, -0.36), (-0.17, -0.50, -0.36)], foot=0, out=12)
    m.append(r.hand("l", PHONE_AT, (-0.30, -0.62, 0.72), (-0.25, 0.75, 0.62), curl=(28, 58, 74), pole=(0.7, 0.35, -1), off=0.016, thumb=30))
    m.append(r.hand("r", (-0.13, -0.32, 0.165), (0.42, -0.90, -0.12), (0.1, 0, -1), curl=(24, 46, 60), pole=(-0.2, 0.6, -1), off=0.018))   # the elbow stays inside the bus (FR-462)
    return m


PHONE_AT = (0.055, -0.385, 0.315)                # palm of the phone hand (bus_build.py puts the phone there)


def P_bus_bag(r):                                 # both hands on the bag in her lap, a little bent, looks at it
    torso(r, -8, 12, 22, 16, yaw=-4)
    shoulders(r, 10, 6)
    m = legs(r, (0.09, -0.40, -0.35), foot=0, out=6)
    m.append(r.hand("l", (0.09, -0.27, 0.36), (-0.62, -0.75, -0.25), (-0.1, -0.2, -1), curl=(30, 62, 80), pole=(0.6, 0.35, -1), off=0.018))
    m.append(r.hand("r", (-0.08, -0.29, 0.37), (0.62, -0.75, -0.25), (0.1, -0.2, -1), curl=(30, 62, 80), pole=(-0.6, 0.35, -1), off=0.018))
    return m


def P_cycle(r):                                   # legs hang straight: the run-time turns thigh and shin to the pedals
    torso(r, 4, 13, 10, 2)
    shoulders(r, 8, 4)
    r.solve()
    m = []
    for s, sg in (("l", 1), ("r", -1)):
        h = r.X["thigh_" + s]
        l = np.linalg.norm(r.J["calf_" + s] - r.J["thigh_" + s]) + np.linalg.norm(r.J["foot_" + s] - r.J["calf_" + s])
        m.append(r.limb("thigh_" + s, "calf_" + s, "foot_" + s, h + np.array([0, 0, -l * 0.9949]), (0, -1, 0), (0, -1, 0)))
        r.R["foot_" + s] = H.rot((1, 0, 0), 6)
        m.append(r.hand(s, (sg * 0.285, -0.40, 0.17), (-sg * 0.45, -0.9, -0.18), (0, -0.25, -1), curl=(48, 105, 140), pole=(sg * 0.8, 0.5, -0.7), off=0.026, thumb=14))
    return m


def P_scoot(r):
    torso(r, 4, 16, 10, 0)
    shoulders(r, 16, 3)
    m = legs(r, (0.12, -0.50, -0.385), foot=0, out=5, pole=(0.0, -0.5, 1))
    for s, sg in (("l", 1), ("r", -1)):
        m.append(r.hand(s, (sg * 0.275, -0.635, 0.22), (-sg * 0.12, -1, -0.12), (0, -0.25, -1), curl=(48, 105, 140), pole=(sg * 0.7, 0.4, -0.8), off=0.026, thumb=14))
    return m


def fore_aft_grip(r, s, sg, at, roll, across, curl, thumb, pole=(0.5, 0.5, -0.9), off=0.027):
    """A hand on a grip that runs front to back (swept bar of a city bike): roll = how far the palm turns from facing down to facing in, across = angle of
    the fingers to the grip (90 = square to it), both in degrees; a negative thumb goes round the other side than the fingers."""
    a, b = math.radians(roll), math.radians(across)
    n = (-sg * math.sin(a), 0, -math.cos(a))
    d = (sg * math.cos(a) * math.sin(b), -math.cos(b), -math.sin(a) * math.sin(b))
    return r.hand(s, at, d, n, curl=curl, pole=(sg * pole[0], pole[1], pole[2]), off=off, thumb=thumb)


def fp_torso(r, lean):
    """First-person arms: the shoulders stand behind and a little below the eye (people.py FP_SEAT), so elbow, sleeve and shoulder leave the picture under the
    camera like the arms of a real rider, and no part comes nearer to the eye than 0.4 m at either lock of the bar (FR-460)."""
    torso(r, lean, lean + 6, 10, 4)
    shoulders(r, 6, 8)


def P_fp_bike(r):
    """The player's own arms on the bar of the city bike (grips run front to back)."""
    fp_torso(r, 6)
    x, y, z = np.array((0.2925, -0.095, 1.028)) - FP_SEAT["fp_bike"]
    return [fore_aft_grip(r, s, sg, (sg * x, y, z), *FP_GRIP) for s, sg in (("l", 1), ("r", -1))]


FP_GRIP = (40, 55, (52, 114, 150), -22)


def P_fp_share(r):
    """The player's own arms on the rental scooter: bar across, wrists low."""
    fp_torso(r, 2)
    x, y, z = np.array((0.222, -0.211, 1.002)) - FP_SEAT["fp_share"]
    return [r.hand(s, (sg * x, y, z), (-sg * 0.10, -1, -0.10), (0, -0.25, -1), curl=(50, 110, 145), pole=(sg * 0.7, 0.4, -0.8), off=0.027, thumb=14)
            for s, sg in (("l", 1), ("r", -1))]


TAXI_WHEEL = ((0, -0.49, 0.39), 0.42)           # taxi_build.py: wheel station 1.58, seat 2.07
POSES = {  # name: (function, triangles, seat back for the self shadow, pose of the hat)
    "ride": (P_ride, 9000, True), "drive_m": (P_drive_m, 2800, True), "drive_f": (P_drive_f, 2800, True), "drive_o": (P_drive_o, 2800, True), "taxi": (P_taxi, 8000, True),
    "busman": (P_busman, 8000, True), "bus_f": (P_bus_f, 8000, True), "bus_phone": (P_bus_phone, 8000, True), "bus_bag": (P_bus_bag, 8000, True),
    "fp_bike": (P_fp_bike, 3000, False), "fp_share": (P_fp_share, 3000, False), "cycle": (P_cycle, 4200, False), "scoot": (P_scoot, 3800, False)}
SHARE = {"skin": 1.7, "eye": 0.6, "brow": 0.35, "cloth": 1.0, "hair": 0.9, "shoe": 0.35, "hat": 0.8}


def build_char(key):
    c = CHARS[key]
    body = H.human(c["sex"], c["age"], c.get("fat", 0), c.get("height", 0), c.get("extra", ()))
    rig = H.Rig(body)
    eye_v = H.to_blender(body)
    eyes = clothing("sys/x/eyes/low-poly/low-poly", body, kind="eye", px=1.2)
    eyes.img = os.path.join(H.D, "sys/x/eyes/materials/brown_eye.png")
    eyes.op, eyes.ao, eyes.nrm = op_mul((0.62, 0.60, 0.58)), None, None
    rig.J["eye"] = eyes.v.mean(0)
    sk = SKINS[c["skin"]][0]
    sd = os.path.join(H.D, MH_SKIN % (sk, ""))
    gl = c.get("gloves")

    skin = Part("skin", "skin", eye_v[:H.NBODY], H.WM[:H.NBODY], H.F0, H.FT0, H.VT0, find(sd, "diffuse"), op=op_mul(c.get("tone", TONE)), px=1.35)
    parts = []
    dele = set()
    for k, op, tint in c["clothes"]:
        op, op2 = op if isinstance(op, tuple) else (op, None)
        p = clothing(k, body, op=op, tint=tint, kind="shoe" if k.startswith("shoes") else "cloth", px=0.5 if k.startswith("shoes") else 0.8)
        dele |= set(p.delete.tolist())
        parts.append(p)
        if k == "fsuit":                                          # the skirt spans both thighs instead of splitting between them
            zc, zh = rig.J["calf_l"][2], rig.J["thigh_l"][2] + 0.03
            t = np.clip((zh - p.v[:, 2]) / 0.12, 0, 1) * (p.v[:, 2] > zc - 0.02) * (np.abs(p.v[:, 0]) < 0.30)
            hd = p.w[:, [H.BI[b] for b in H.BONES if b.startswith(("hand", "lowerarm", "upperarm"))]].sum(1)
            t = t * (hd < 0.05)
            sx = np.clip(p.v[:, 0] / 0.18 + 0.5, 0, 1)
            sx = sx * sx * (3 - 2 * sx)
            w = np.zeros_like(p.w)
            w[:, H.BI["thigh_l"]], w[:, H.BI["thigh_r"]] = sx, 1 - sx
            p.w = p.w * (1 - t[:, None]) + w * t[:, None]
        if op2 is not None:
            p, q = split_suit(p, rig.J["pelvis"][2])
            q.op, q.tint = op2, False
            print("   split %s: %d / %d faces" % (k, len(p.f), len(q.f)))
            parts[-1:] = [p, q]
    skin.drop([not any(i in dele for i in q) for q in skin.f])
    bn, tree = normals(skin.v, H.F0), cKDTree(skin.v)
    for p in parts:                                               # lining (faces that look at the body): the relaxed cloth would let it through as dark patches
        if p.kind == "cloth":
            n = normals(p.v, p.f)
            k = tree.query(p.v)[1]
            d = (n * bn[k]).sum(1)
            n0 = len(p.f)
            p.drop([np.mean(d[list(q)]) > -0.35 for q in p.f])
            print("   lining %s: %d of %d faces dropped" % (p.name, n0 - len(p.f), n0))
    for i, p in enumerate(parts):
        hide_under(skin, p, rings=3)
        for q in parts[i + 1:]:
            hide_under(q, p, dist=0.05, rings=4)
    hr = clothing(c["hair"][0], body, op=c["hair"][1], kind="hair", cut=True, px=0.75)
    hr.nrm = hr.ao = None
    br = clothing("sys/x/eyebrows/%s/%s" % (c["brow"], c["brow"]), body, kind="brow", cut=True, px=1.0)
    br.nrm = br.ao = None
    parts += [skin, eyes, br, hr]
    if True:                                                     # the hands with their own texel size; white cotton gloves = their own creases in white
        hands = [i for i, q in enumerate(skin.f) if all(H.WM[j, [H.BI[b] for b in H.BONES if b.startswith(("hand_", "thumb", "index", "middle", "ring", "pinky"))]].sum() > 0.5 for j in q)]
        hs = set(hands)
        g = Part("hands", "skin", skin.v + (normals(skin.v, H.F0) * 0.0025 if gl else 0), skin.w, [skin.f[i] for i in hands], [skin.ft[i] for i in hands], skin.vt, skin.img,
                 op=op_cloth((0.80, 0.80, 0.78), 1.6) if gl else op_mul(c.get("tone", TONE)), px=0.7 if gl else c.get("hand_px", 1.2))
        rest = {j for i, q in enumerate(skin.f) if i not in hs for j in q}                        # the arm keeps one ring under the hand: no gap at the wrist
        skin.drop([i not in hs or any(j in rest for j in q) for i, q in enumerate(skin.f)])
        parts.append(g)
    for ps, (kind, rgb, band) in c.get("hats", {}).items():
        h = hat(kind, rig, body, rgb, band)
        h.pose = ps
        parts.append(h)
        if kind != "half" or True:                               # hair above the hat line is under the hat (the helmet and caps of one figure share the line)
            zl = h.line + 0.012
            hr.drop([np.mean(hr.v[list(q)][:, 2]) < zl for q in hr.f])
    size, ps = c.get("size", 1024), c.get("psize", 512)
    col, pk, s = atlas(parts, size, ps)
    os.makedirs(ART, exist_ok=True)
    col.save(os.path.join(ART, "People_%s_Albedo.png" % key), optimize=True)
    pk.save(os.path.join(ART, "People_%s_Pack.png" % key), optimize=True)
    print("[people] %s height %.3f, atlas %d (%.0f px per metre)" % (key, np.ptp(eye_v[:H.NBODY, 2]), size, s * 1000))
    return body, parts


NO_DRAPE = False
DRAPE = {  # part: subdivisions, looseness, bending stiffness, pins (function of the rest position: collar, cuffs, waist)
    "polo": (1, 1.05, 0.05), "wool": (1, 1.04, 0.10), "tee6": (0, 1.05, 0.04), "sweater": (1, 1.04, 0.15), "casual3": (1, 1.05, 0.06), "casual1": (0, 1.04, 0.08),
    "suit": (0, 1.03, 0.4), "fsuit": (1, 1.04, 0.05)}


def drape_all(key, rig, use, body, back):
    """Folds (drape.py) for the clothes, trousers first; the cloth that is already draped is a collider for the next."""
    sk = H.to_blender(body)[:H.NBODY]
    ps = rig.skin(sk, H.WM[:H.NBODY])
    used = np.array(sorted({i for q in H.F0 for i in q}))
    pts, nrs = ps[used], normals(ps, H.F0)[used]
    a = math.atan2(0.13, 0.64)
    todo = [p for p in use if p.kind == "cloth" and p.name.split("_")[0] in DRAPE]
    for p in reversed(todo):
        lv, loose, bend = DRAPE[p.name.split("_")[0]]
        w = p.w
        neck = w[:, [H.BI["neck_01"], H.BI["head"]]].sum(1)
        nz = rig.J["neck_01"]
        near = np.linalg.norm((p.v - nz) * (1, 1, 0.7), axis=1)
        pin = np.clip((neck - 0.15) * 4, 0, 1)
        pin = np.maximum(pin, np.clip((0.115 - near) / 0.03, 0, 1))                                      # collar
        front = (np.abs(p.v[:, 0]) < 0.022) & (p.v[:, 1] < nz[1]) & (p.v[:, 2] > nz[2] - 0.24)
        pin = np.maximum(pin, np.where(front, 0.9, 0))                                                    # button band
        hd = np.min([np.linalg.norm(p.v - rig.J["hand_" + s], axis=1) for s in "lr"], axis=0)
        pin = np.maximum(pin, np.clip((0.045 - hd) / 0.02, 0, 1) * 0.9)                                  # cuffs of long sleeves
        z0 = p.v[[i for q in p.f for i in q], 2].max()
        if z0 < rig.J["spine_02"][2] + 0.05:                                                              # trousers: the waistband
            pin = np.maximum(pin, np.clip((p.v[:, 2] - (z0 - 0.05)) / 0.03, 0, 1))
        elif p.v[:, 2].min() < rig.J["thigh_l"][2] - 0.15:                                                # a whole suit: the waist
            pin = np.maximum(pin, 0.75 * np.clip(1 - np.abs(p.v[:, 2] - rig.J["spine_01"][2]) / 0.03, 0, 1))
        (pv, rv, pn), f, uv = DR.subdivide([p.pv, p.v, np.repeat(pin[:, None], 3, 1)], p.f, p.uv, lv)
        t0 = time.process_time()
        planes = [(np.array([0, 0, -0.02]), np.array([0, 0, 1.0]), (pv[:, 1] > -0.42) & (pv[:, 2] > -0.05))]
        if back:
            planes.append((np.array([0, 0.165, 0]), np.array([0, -math.cos(a), math.sin(a)]), pv[:, 2] > 0.05))
        out = DR.drape(pv, rv, f, pn[:, 0], (pts, nrs), planes, loose=loose, bend=bend)
        bad = np.linalg.norm(out - pv, axis=1)
        print("   drape %-10s %6d verts, moved mean %.1f mm, max %.0f mm, %.0f s" % (p.name, len(out), bad.mean() * 1000, bad.max() * 1000, time.process_time() - t0))
        p.pv, p.f, p.uv = out, f, uv
        pts, nrs = np.concatenate([pts, out]), np.concatenate([nrs, normals(out, f)])


def build_pose(key, body, parts, name):
    fn, tris, back = POSES[name][:3]
    rig = H.Rig(body)
    use = [copy.copy(p) for p in parts if getattr(p, "pose", "") in ("", name) and p.f]
    if name.startswith("fp_"):                                   # only the arms
        arm = [H.BI[b] for b in H.BONES if b.startswith(("upperarm", "lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky"))]
        for p in use:
            a = p.w[:, arm].sum(1)
            k = [min(a[i] for i in q) > 0.5 for q in p.f]
            p.uv = np.concatenate([p.uv[p.base[i]:p.base[i + 1]] for i in range(len(p.f)) if k[i]] or [np.zeros((0, 2))])
            p.drop(k)
        use = [p for p in use if p.f]
        sk, hd = [next(p for p in use if p.kind == "skin" and (p.name == "hands") == h) for h in (False, True)]
        if sk.v.shape == hd.v.shape and np.allclose(sk.v, hd.v):         # bare hands: one skin with the forearm (reduced apart, the two left fine slits at the
            own = {tuple(q) for q in hd.f}                               # wrist, half a metre from the player's eye)
            base = np.cumsum([0] + [len(q) for q in sk.f])
            k = [tuple(q) not in own for q in sk.f]
            sk.uv = np.concatenate([sk.uv[base[i]:base[i + 1]] for i in range(len(sk.f)) if k[i]] + [hd.uv])
            sk.drop(k)
            sk.f, sk.ft = sk.f + hd.f, sk.ft + hd.ft
            use.remove(hd)
    skin_v = H.to_blender(body)[:H.NBODY]
    pel = np.where(H.WM[:H.NBODY, H.BI["pelvis"]] + H.WM[:H.NBODY, H.BI["thigh_l"]] + H.WM[:H.NBODY, H.BI["thigh_r"]] > 0.9)[0]
    rig.root = -rig.J["pelvis"]
    for _ in range(3):                                           # sit: the seat bones on the cushion at the origin
        miss = fn(rig)
        q = rig.skin(skin_v[pel], H.WM[pel])
        if name == "cycle" or name.startswith("fp_"):            # legs hang: the lowest place between them is on the saddle
            q = q[(H.WM[pel, H.BI["pelvis"]] > 0.5) & (np.abs(q[:, 0]) < 0.09)]
            low = np.array([0, rig.X["pelvis"][1] + 0.03, np.sort(q[:, 2])[5]])
        else:
            z = np.partition(q[:, 2], 40)[:40]
            near = q[np.abs(q[:, 1] - rig.X["pelvis"][1]) < 0.12]
            low = np.array([0, rig.X["pelvis"][1] + 0.01, np.sort(near[:, 2])[20]])
        rig.root = rig.root - low + np.array([0, 0, -0.018])
    miss = fn(rig)
    print("[people] %s pose %s: reach missing %s" % (key, name, ["%.3f" % x for x in miss]))
    rig.solve()
    tot = 0.0
    for p in use:
        p.pv = rig.skin(p.v, p.w)
    if POSES[name][1] > 3000 and not name.startswith("fp_") and not NO_DRAPE:
        drape_all(key, rig, use, body, back)
    for p in use:
        if getattr(p, "under", None) is not None and len(p.under) == len(p.pv):      # skin and trousers under cloth stay clear of it
            p.pv = p.pv - normals(p.pv, p.f) * (p.under * 0.008)[:, None]
        p.n0 = len(tri_list(p.f))
        a = p.pv[np.array(tri_list(p.f))]
        p.area = np.linalg.norm(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]), axis=1).sum() / 2
        p.want = SHARE[p.kind] * math.sqrt(p.area) * p.share
    left, todo = tris, list(use)
    while True:                                                  # triangle budget by size and kind, never more than a part has
        tot = sum(p.want for p in todo)
        full = [p for p in todo if p.want / tot * left >= p.n0]
        if not full:
            break
        for p in full:
            p.t = p.n0
            left -= p.n0
            todo.remove(p)
    for p in todo:
        p.t = max(int(p.want / tot * left), 60 if p.kind == "brow" else 12)
    bvhs = [BVHTree.FromPolygons([tuple(x) for x in p.pv], p.f) for p in use if p.kind not in ("brow", "eye")]
    sv, sf = seat_mesh(back)
    bvhs.append(BVHTree.FromPolygons(sv, sf))
    out = dict(V=[], T=[], U=[], N=[], C=[], K=[])
    o = 0
    for p in use:
        V, T, U, N = reduce_part(p, p.t)
        nv = np.zeros_like(V)
        for k in range(3):
            np.add.at(nv, T[:, k], N[:, k])
        nv /= np.maximum(np.linalg.norm(nv, axis=1, keepdims=True), 1e-9)
        ao = shade(V, nv, bvhs, None)
        if p.kind == "eye":
            ao = ao * 0.75
        out["V"].append(V), out["T"].append(T + o), out["U"].append(U), out["N"].append(N)
        out["C"].append(np.stack([ao, np.full(len(V), 1.0 if p.tint else 0.0)], 1))
        out["K"].append(np.full(len(T), ["skin", "eye", "brow", "cloth", "hair", "shoe", "hat"].index(p.kind)))
        o += len(V)
        print("   %-28s %5d -> %5d" % (p.name[-28:], p.n0, len(T)))
    d = {k: np.concatenate(v) for k, v in out.items()}
    os.makedirs(SRC, exist_ok=True)
    j = {b: rig.X[b] for b in ("thigh_l", "thigh_r", "calf_l", "calf_r", "foot_l", "foot_r", "ball_l", "ball_r", "hand_l", "hand_r", "lowerarm_l", "lowerarm_r", "upperarm_l",
                                "upperarm_r", "head")}
    np.savez_compressed(os.path.join(SRC, name + ".npz"), V=d["V"].astype(np.float32), T=d["T"].astype(np.uint16), U=d["U"].astype(np.float32), N=np.int8(np.clip(d["N"], -1, 1) * 127),
                        C=np.uint8(np.clip(d["C"], 0, 1) * 255 + 0.5), K=d["K"].astype(np.uint8), char=key, joints=np.array([j[k] for k in sorted(j)], np.float32), jnames=np.array(sorted(j)))
    return d


def preview(key, name, folder, shots):
    """Quick picture of the finished figure with its atlas (sun + sky, no look filter): only to judge the shapes."""
    z = np.load(os.path.join(SRC, name + ".npz"))
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in z["V"]], [], [tuple(map(int, t)) for t in z["T"]])
    uv = me.uv_layers.new()
    uv.data.foreach_set("uv", z["U"].astype(float).ravel())
    me.polygons.foreach_set("use_smooth", [True] * len(z["T"]))
    me.normals_split_custom_set([tuple(v) for v in (z["N"].reshape(-1, 3) / 127.0)])
    col = me.color_attributes.new("ao", "FLOAT_COLOR", "POINT")
    a = np.repeat(z["C"][:, :1] / 255.0, 4, 1)
    col.data.foreach_set("color", a.ravel())
    ob = bpy.data.objects.new(name, me)
    sc = bpy.context.scene
    sc.collection.objects.link(ob)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bs = nt.nodes["Principled BSDF"]
    bs.inputs["Roughness"].default_value = 0.75

    def tex(suffix, data):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(os.path.join(ART, "People_%s_%s.png" % (key, suffix)))
        if data:
            n.image.colorspace_settings.name = "Non-Color"
            n.image.alpha_mode = "CHANNEL_PACKED"
        return n
    alb, pk = tex("Albedo", False), tex("Pack", True)
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
    mix.inputs[0].default_value = 1
    at = nt.nodes.new("ShaderNodeAttribute")
    at.attribute_name = "ao"
    nt.links.new(alb.outputs[0], mix.inputs[6])
    nt.links.new(at.outputs[0], mix.inputs[7])
    nt.links.new(mix.outputs[2], bs.inputs["Base Color"])
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(pk.outputs[0], nm.inputs[1])
    nt.links.new(nm.outputs[0], bs.inputs["Normal"])
    gt = nt.nodes.new("ShaderNodeMath")
    gt.operation = "GREATER_THAN"
    gt.inputs[1].default_value = 0.45
    nt.links.new(pk.outputs[1], gt.inputs[0])
    nt.links.new(gt.outputs[0], bs.inputs["Alpha"])
    me.materials.append(m)
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 12
    sc.cycles.use_denoising = False
    sc.render.threads_mode, sc.render.threads = "FIXED", 2
    w = bpy.data.worlds.get("w") or bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.45, 0.47, 0.55, 1)
    lt = bpy.data.lights.new("k", "SUN")
    lt.energy, lt.color = 2.2, (1, 0.9, 0.8)
    lo = bpy.data.objects.new("k", lt)
    lo.rotation_euler = (math.radians(52), 0, math.radians(-42))
    sc.collection.objects.link(lo)
    cam = bpy.data.cameras.new("c")
    co = bpy.data.objects.new("c", cam)
    sc.collection.objects.link(co)
    sc.camera = co
    sc.render.resolution_x, sc.render.resolution_y = 420, 520
    ims = []
    hd = z["joints"][list(z["jnames"]).index("head")]
    for loc, tgt, fov in (((-1.35, -1.75, 0.75), (0, -0.2, 0.18), 48), ((hd[0] - 0.42, hd[1] - 0.66, hd[2] + 0.10), (hd[0], hd[1] - 0.05, hd[2] - 0.02), 44), ((1.0, 0.25, 0.75), (0, -0.25, 0.28), 60)):
        co.location = loc
        co.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        cam.angle = math.radians(fov)
        sc.render.filepath = os.path.join(folder, "_t.png")
        bpy.ops.render.render(write_still=True)
        ims.append(Image.open(sc.render.filepath).convert("RGB").copy())
    im = Image.new("RGB", (420 * len(ims), 520))
    for i, a in enumerate(ims):
        im.paste(a, (420 * i, 0))
    im.save(os.path.join(folder, name + ".jpg"), quality=88)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--mh", required=True)
    a.add_argument("--only", default="")
    a.add_argument("--poses", default="")
    a.add_argument("--preview", default="")
    o = a.parse_args(sys.argv[1:])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    H.init(o.mh)
    for key in ([x for x in o.only.split(",") if x] or list(CHARS)):
        body, parts = build_char(key)
        for p in CHARS[key]["poses"]:
            if o.poses and p not in o.poses.split(","):
                continue
            build_pose(key, body, parts, p)
            if o.preview:
                os.makedirs(o.preview, exist_ok=True)
                preview(key, p, o.preview, None)


if __name__ == "__main__":
    main()
