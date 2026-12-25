"""make_src.py - cuts the CC0 scans (ambientCG leaf sets, Poly Haven plants) into the library that leaves.scan_leaf / leaves.scan_model read. Run once; the npz files are committed.

    python -I make_src.py <folder with the downloads> [names]
Downloads: https://ambientcg.com/get?file=<Id>_2K-JPG.zip unpacked in <folder>/<Id>_2K-JPG/, Poly Haven glTF (2k) in <folder>/ph_<name>/ (api.polyhaven.com/files/<name>).
scan_<name>.npz: n, and per leaf i: c<i> (JPEG colour), a<i> (PNG outline), n<i> (JPEG normal x right, y up, light through in blue), g<i> (PNG gloss), m<i> (box in metres, foot at 0, 0).
model_<name>.npz: n, tex_c / tex_n / tex_g (JPEG), per plant i: v<i>, f<i>, u<i> (metres, y up, front to +z).
"""
import io
import json
import math
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
# name: (source, leaves to keep in reading order or None, side where the stalk is, real length of the longest leaf with stalk in metres, foot = share of the height where the stalk joins
# (leaves without a stalk), gloss of the species)
LEAVES = {
    "hornbeam": ("LeafSet001", None, "down", 0.085, 0, 0.40), "hornbeam_pale": ("LeafSet014", None, "down", 0.095, 0, 0.35), "elm": ("LeafSet005", (1, 2), "down", 0.080, 0, 0.40),
    "elm_twig": ("LeafSet005", (0,), "down", 0.150, 0, 0.40), "box_twig": ("LeafSet002", None, "down", 0.070, 0, 0.75), "plum": ("LeafSet003", None, "down", 0.090, 0, 0.40),
    "heart": ("LeafSet004", None, "down", 0.100, 0, 0.50), "ivy": ("LeafSet017", None, "down", 0.075, 0.015, 0.70), "ivy_young": ("LeafSet029", None, "left", 0.075, 0.13, 0.45),
    "dogwood": ("LeafSet018", None, "down", 0.095, 0, 0.35), "cypress": ("LeafSet019", None, "right", 0.260, 0, 0.35), "dandelion": ("LeafSet020", None, "down", 0.140, 0, 0.35),
    "dandelion_cut": ("LeafSet026", None, "left", 0.110, 0, 0.35), "laurel": ("LeafSet022", None, "down", 0.115, 0, 0.75), "bindweed": ("LeafSet023", None, "left", 0.095, 0, 0.40),
    "beech": ("LeafSet024", None, "down", 0.085, 0, 0.45), "geranium": ("LeafSet025", (0, 1, 2, 4, 5, 6), "down", 0.095, 0.36, 0.30), "hazel": ("LeafSet009", None, "down", 0.100, 0, 0.30),
    "hornbeam_old": ("LeafSet006", None, "left", 0.090, 0, 0.30), "hornbeam_yellow": ("LeafSet007", (0, 1, 3, 4), "left", 0.090, 0, 0.30), "hornbeam_dry": ("LeafSet011", None, "down", 0.090, 0, 0.20),
    "blade_wide": ("Foliage001", None, "down", 0.450, 0, 0.35), "blade_short": ("Foliage006", (0, 1, 2, 3, 5, 6, 7), "down", 0.300, 0, 0.35), "blade_lily": ("Foliage008", None, "left", 0.300, 0, 0.55),
    "ear_dry": ("Foliage002", None, "down", 0.450, 0, 0.15), "ear_brome": ("Foliage003", None, "down", 0.350, 0, 0.20), "ear_awn": ("Foliage004", None, "down", 0.160, 0, 0.20),
    "needles_dry": ("PineNeedles001", None, "left", 0.110, 0, 0.30),
}
SMALL = {"blade_wide": 900, "blade_short": 800, "blade_lily": 800, "ear_dry": 900, "ear_brome": 800, "ear_awn": 700, "cypress": 900, "needles_dry": 420}


def jpg(a, q=93):
    b = io.BytesIO()
    Image.fromarray(a).save(b, "JPEG", quality=q, subsampling=0)
    return np.frombuffer(b.getvalue(), np.uint8)


def png(a):
    b = io.BytesIO()
    Image.fromarray(a).save(b, "PNG", optimize=True)
    return np.frombuffer(b.getvalue(), np.uint8)


def load(folder, sid):
    d = [f for f in sorted(os.listdir(folder)) if f.startswith(sid + "_") and os.path.isdir(os.path.join(folder, f))][-1]
    p = os.path.join(folder, d)

    def rd(k, mode):
        f = [x for x in os.listdir(p) if x.endswith("_%s.jpg" % k)]
        return np.asarray(Image.open(os.path.join(p, f[0])).convert(mode)) if f else None
    return rd("Color", "RGB"), rd("Opacity", "L"), rd("NormalGL", "RGB"), rd("Roughness", "L"), rd("Scattering", "RGB")


def turn(a, k):
    return np.rot90(a, k) if a is not None else None


def leaf_set(folder, name):
    sid, keep, side, length, foot, gloss = LEAVES[name]
    col, op, nor, rough, scat = load(folder, sid)
    lab, n = ndi.label(ndi.binary_closing(op > 127, iterations=3))
    bx = ndi.find_objects(lab)
    area = ndi.sum(op > 127, lab, np.arange(1, n + 1))
    ids = [i for i in range(n) if area[i] > 0.12 * area.max()]
    H = col.shape[0]
    ids.sort(key=lambda i: (round((bx[i][0].start + bx[i][0].stop) / 2 / H * 3.2), bx[i][1].start))
    if keep is not None:
        ids = [ids[i] for i in keep]
    k90 = {"down": 0, "left": 1, "right": 3, "up": 2}[side]
    parts, longest = [], 0
    for i in ids:
        s = tuple(slice(max(0, q.start - 4), q.stop + 4) for q in bx[i])
        m = (lab[s] == i + 1)
        a = np.where(ndi.binary_dilation(m, iterations=2), op[s], 0)
        n_ = nor[s].astype(np.float32) / 127.5 - 1
        q = [turn(v, k90) for v in (col[s], a, n_, rough[s] if rough is not None else None, scat[s] if scat is not None else None)]
        c, a, n_, r, sc = q
        for _ in range(k90 % 4):                                          # the vectors turn with the picture (a quarter turn to the left: x' = -y, y' = x)
            n_ = np.dstack([-n_[..., 1], n_[..., 0], n_[..., 2]])
        # upright: the line from the stalk to the tip
        ys, xs = np.nonzero(a > 127)
        h = ys.max() - ys.min()
        b0 = xs[ys > ys.max() - 0.02 * h].mean()
        t0 = xs[ys < ys.min() + 0.02 * h].mean()
        if name not in ("elm_twig",):
            ang = math.atan2(t0 - b0, h)
            if foot == 0 and name not in ("cypress", "blade_wide", "blade_short", "blade_lily", "needles_dry", "ear_brome", "ear_awn", "ear_dry", "box_twig"):
                yb = ys.min() + 0.55 * h                                  # broad leaves: the axis of the blade, not of the bent stalk
                k = ys < yb
                ang = 0.5 * ang + 0.5 * math.atan2(t0 - xs[k & (ys > ys.min() + 0.45 * h)].mean(), 0.5 * h)
            deg = math.degrees(ang)

            def rot(v, fill=0):
                return np.asarray(Image.fromarray(v).rotate(deg, Image.BICUBIC, expand=True))
            c, a = rot(c), rot(a)
            r = rot(r) if r is not None else None
            sc = rot(sc) if sc is not None else None
            n_ = np.dstack([np.asarray(Image.fromarray(n_[..., j].astype(np.float32), "F").rotate(deg, Image.BICUBIC, expand=True)) for j in range(3)])
            ca, sa = math.cos(ang), math.sin(ang)
            n_ = np.dstack([ca * n_[..., 0] - sa * n_[..., 1], sa * n_[..., 0] + ca * n_[..., 1], n_[..., 2]])
        ys, xs = np.nonzero(a > 127)
        s = (slice(max(0, ys.min() - 3), ys.max() + 4), slice(max(0, xs.min() - 3), xs.max() + 4))
        parts.append((c[s], a[s], n_[s], None if r is None else r[s], None if sc is None else sc[s]))
        longest = max(longest, ys.max() - ys.min())
    out = {"n": len(parts), "source": sid}
    if name == "ivy_young":                                                    # the last two carry dark blue berries
        parts, out["n"] = parts[:7], np.int64(7)
    big = SMALL.get(name, 640)
    k = min(1.0, big / longest)
    for i, (c, a, n_, r, sc) in enumerate(parts):
        # the rim of a cut-out carries the colour of the table: take it from further in
        ins = a > 200
        thin = ndi.distance_transform_edt(ins).max() < 12
        core = ndi.binary_erosion(ins, iterations=1 if thin else 4)
        core = core if core.sum() > 0.3 * ins.sum() else ins
        o = ndi.distance_transform_edt(~core, return_distances=False, return_indices=True)
        c = c[o[0], o[1]]
        n_ = n_[o[0], o[1]]
        if not thin:
            a = (np.clip(ndi.gaussian_filter(a.astype(np.float32), 1.0) - 60, 0, 195) / 195 * 255).astype(np.uint8)
        h, w = a.shape
        sz = (max(8, round(w * k)), max(8, round(h * k)))
        cs = np.asarray(Image.fromarray(np.ascontiguousarray(c)).resize(sz, Image.LANCZOS))
        as_ = np.asarray(Image.fromarray(a).resize(sz, Image.LANCZOS))
        ns = np.dstack([np.asarray(Image.fromarray(np.ascontiguousarray(n_[..., j]).astype(np.float32), "F").resize(sz, Image.BOX)) for j in range(2)])
        m = as_ > 127
        ns -= ns[m].mean(0)                                                # a leaf lies flat: no tilt as a whole
        lum = cs.astype(np.float32) @ np.array([0.3, 0.59, 0.11]) / 255
        if sc is not None and sc.max() > 0:
            t = np.asarray(Image.fromarray(np.ascontiguousarray(sc)).resize(sz, Image.LANCZOS)).astype(np.float32).mean(2) / 255
            t = 0.5 * t / max(t[m].mean(), 1e-3)
        else:                                                              # what is brown or thick lets less through, what is pale more
            g = cs[..., 1].astype(np.float32) / np.maximum(cs[..., 0].astype(np.float32), 8)
            t = 0.5 * np.clip(0.55 + 0.45 * lum / lum[m].mean(), 0.4, 1.25) * np.clip(0.4 + 0.6 * g / max(np.median(g[m]), 0.5), 0.35, 1.1)
        if r is not None:
            rs = np.asarray(Image.fromarray(np.ascontiguousarray(r)).resize(sz, Image.LANCZOS)).astype(np.float32) / 255
            gl = gloss * np.clip(1 + (np.median(rs[m]) - rs) * 2.0, 0.3, 1.5)
        else:
            gl = np.full(as_.shape, gloss, np.float32)
        nb = np.dstack([np.clip(ns * 127 + 128, 0, 255), np.clip(t * 255, 0, 255)]).astype(np.uint8)
        out["c%d" % i], out["a%d" % i], out["n%d" % i], out["g%d" % i] = jpg(cs), png(as_), jpg(nb, 90), jpg((np.clip(gl, 0, 1) * 255).astype(np.uint8), 85)
        px = length / (longest * k)
        ys, xs = np.nonzero(m)
        hh = ys.max() - ys.min()
        low = ys > ys.max() - max(3, 0.03 * hh)
        fx = xs[low].mean() if foot == 0 else (xs.min() + xs.max()) / 2
        if foot:                                                           # palmate: the middle between the lowest lobes and the tip
            tip = xs[ys < ys.min() + 0.02 * hh].mean()
            fx = tip
        fy = ys.max() - foot * hh
        out["m%d" % i] = np.array([-fx * px, (fy - sz[1]) * px, (sz[0] - fx) * px, fy * px], np.float32)
    p = os.path.join(HERE, "scan_%s.npz" % name)
    np.savez(p, **out)
    print("%-16s %-10s %2d leaves  %4d px  %5.0f KB" % (name, sid, len(parts), int(longest * k), os.path.getsize(p) / 1000), flush=True)


# name: (Poly Haven asset, plants to keep (None = all), size of the pictures)
MODELS = {
    "fern": ("fern_02", None, 1024), "nettle": ("nettle_plant", None, 1536), "dandelion": ("dandelion_01", None, 1536), "vinca": ("periwinkle_plant", None, 1536),
    "dock": ("weed_plant_02", None, 1536), "bermuda": ("grass_bermuda_01", None, 1024), "moss": ("moss_01", None, 1024), "shrub2": ("shrub_02", None, 1024),
    "shrub3": ("shrub_03", None, 1536), "shrub4": ("shrub_04", None, 1536), "caladium": ("potted_plant_02", "leaves", 1024),
    "grass1": ("grass_medium_01", None, 1024), "grass2": ("grass_medium_02", None, 1024), "sorrel": ("shrub_sorrel_01", None, 1024),
}


def gltf(folder, asset):
    """[(node name, vertices, faces, uvs, material index)], materials [{colour, normal, rough}] of a glTF file."""
    d = os.path.join(folder, "ph_" + asset)
    g = json.load(open([os.path.join(d, f) for f in os.listdir(d) if f.endswith(".gltf")][0]))
    buf = [open(os.path.join(d, os.path.basename(b["uri"])), "rb").read() for b in g["buffers"]]
    types = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
    num = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}

    def acc(i):
        a = g["accessors"][i]
        v = g["bufferViews"][a["bufferView"]]
        t, k = np.dtype(types[a["componentType"]]), num[a["type"]]
        off = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        st = v.get("byteStride", 0) or t.itemsize * k
        raw = np.frombuffer(buf[v["buffer"]], np.uint8, st * (a["count"] - 1) + t.itemsize * k, off)
        raw = np.lib.stride_tricks.as_strided(raw, (a["count"], t.itemsize * k), (st, 1))
        return np.frombuffer(raw.tobytes(), t).reshape(a["count"], k)
    out = []
    for nd in g["nodes"]:
        if "mesh" not in nd:
            continue
        for pr in g["meshes"][nd["mesh"]]["primitives"]:
            v = acc(pr["attributes"]["POSITION"]).astype(np.float32) * np.array(nd.get("scale", (1, 1, 1)), np.float32)
            x, y, z, w = nd.get("rotation", (0, 0, 0, 1))
            R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
            v = v @ R.T.astype(np.float32)
            uv = acc(pr["attributes"]["TEXCOORD_0"]).astype(np.float32).copy()
            uv[:, 1] = 1 - uv[:, 1]
            out.append((nd.get("name", ""), v, acc(pr["indices"]).reshape(-1, 3).astype(np.int32), uv, pr.get("material", 0)))
    mats = []

    def img(t):
        if t is None:
            return None
        return Image.open(os.path.join(d, "textures", os.path.basename(g["images"][g["textures"][t["index"]]["source"]]["uri"])))
    for m in g["materials"]:
        p = m["pbrMetallicRoughness"]
        mats.append((m.get("name"), img(p.get("baseColorTexture")), img(m.get("normalTexture")), img(p.get("metallicRoughnessTexture"))))
    return out, mats


def model(folder, name):
    asset, keep, size = MODELS[name]
    parts, mats = gltf(folder, asset)
    if isinstance(keep, str):
        parts = [p for p in parts if keep in p[0]]
    elif keep:
        parts = [parts[i] for i in keep]
    parts.sort(key=lambda p: p[0])
    mi = parts[0][4]
    parts = [p for p in parts if p[4] == mi]
    _, col, nor, arm = mats[mi]
    q = lambda im, mode: np.asarray(im.convert(mode).resize((size, size), Image.LANCZOS))      # noqa: E731
    td = os.path.join(folder, "ph_" + asset, "textures")
    af = [f for f in os.listdir(td) if "_alpha_" in f or "_opacity_" in f]                      # the glTF of Poly Haven has no outline: its own file
    al = np.asarray(Image.open(os.path.join(td, af[0])).convert("L"))
    c0, n0 = np.asarray(col.convert("RGB").resize(al.shape[::-1])), np.asarray(nor.convert("RGB").resize(al.shape[::-1]))
    lit = c0.max(2) > 26                                                                        # some outlines are wider than the blade in the picture: black there
    core = ndi.binary_erosion((al > 200) & lit, iterations=2)
    o = ndi.distance_transform_edt(~core, return_distances=False, return_indices=True)
    c, n = q(Image.fromarray(c0[o[0], o[1]]), "RGB"), q(Image.fromarray(n0[o[0], o[1]]), "RGB")
    r = q(arm, "RGB")[..., 1].astype(np.float32) / 255
    gl = np.clip(0.5 + (0.55 - r) * 1.2, 0.05, 1)
    out = {"n": len(parts), "source": asset, "tex_c": jpg(c), "tex_n": jpg(np.dstack([n[..., :2], np.full(c.shape[:2], 128, np.uint8)]), 90), "tex_a": png(q(Image.fromarray(al), "L")), "tex_g": jpg((gl * 255).astype(np.uint8), 85), "names": np.array([p[0] for p in parts])}
    for i, (nm, v, f, u, _) in enumerate(parts):
        v = v - np.array([(v[:, 0].min() + v[:, 0].max()) / 2, 0, (v[:, 2].min() + v[:, 2].max()) / 2], np.float32) if abs(v[:, 0].mean()) > 0.3 else v
        out["v%d" % i], out["f%d" % i], out["u%d" % i] = v.astype(np.float32), f.astype(np.uint16) if len(v) < 65536 else f, u.astype(np.float32)
    p = os.path.join(HERE, "model_%s.npz" % name)
    np.savez_compressed(p, **out)
    print("model %-10s %-18s %2d plants %7d faces %6.0f KB" % (name, asset, len(parts), sum(len(q[2]) for q in parts), os.path.getsize(p) / 1000), flush=True)


if __name__ == "__main__":
    src, only = sys.argv[1], sys.argv[2:]
    for nm in LEAVES:
        if not only or nm in only:
            leaf_set(src, nm)
    for nm in MODELS:
        if nm in only or (not only and os.path.isdir(os.path.join(src, "ph_" + MODELS[nm][0]))):
            model(src, nm)
