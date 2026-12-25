"""pl_common.py - shared code of the plant families (asset quality update; Design/AssetQuality/plants/BRIEF.md).

A family module pl_<family>.py has
    FAMILY = "grass"                       name of its files: materials/plants_grass.json, plants/kit/grass.json, Layout/plants/grass.json
    MATERIALS: made at import with leaf_material(...) / plain_material(...)
    PIECES = [Piece(...), ...]             kit pieces; every builder is called once per level: builder(mb, rng, lod)  lod = 0, 1, 2 (3)
    KINDS = {"weeds": {"pieces": [...]}}   optional: new variants of a layout kind (merged over nature_lib.KIND_TO_KIT)
    def chunks(lay): ...                   optional: world chunks; returns {"Nature_Weeds": {"tris": n, "fbx": path}, ...}
    def places(lay): ...                   optional: new plants; returns [(piece, x, y or None, z, yaw, scale), ...]
and is run by build.py. Same seed for every level: random.Random("plants:<piece>"), so all levels are the same plant.

Vertex colours (white = nothing special): R openness (openness() measures it), G 1 - wind weight, B 1 - dryness, A phase(branch, leaf); see Assets/Iwatsuki/Shaders/IwFoliage.shader.
Real geometry (blades, petals, leaves with their own shape) carries u + 1: sheet() and blade() do it, a card (NL.card, NL.bent_card) stays in 0..1. The shader gives geometry the light of its
own face and lets a card that is seen from its edge melt away.
"""
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "blender"))
import numpy as np  # noqa: E402

TEX = "Assets/Iwatsuki/Art/Textures"
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
KIT_DATA = os.path.join(HERE, "kit")
PLACES_DIR = os.path.join(REPO, "Assets", "Iwatsuki", "Layout", "plants")
MAT_DIR = os.path.join(REPO, "Tools", "world", "materials")

# triangles per level (BRIEF.md); a class is given to Piece(cls=...)
LIMITS = {
    "ground_m2": (2500, 700, 150), "tuft": (1500, 350, 60), "bed": (6000, 1200, 200), "pot": (3000, 700, 120), "pots": (8000, 1600, 250),
    "row": (8000, 1800, 300), "shrub": (8000, 2000, 300), "tree": (16000, 5000, 1100, 250), "landmark": (26000, 8000, 1600, 350),
}
# metres at which the next level takes over, and where the piece ends (0 = never); written into kit/<family>.json, read by IwWorldBuilder.Plants.cs
DISTANCES = {          # raised by half on 2026-12-25: the census showed 72,000 triangles of plants a view against 222,000 on main
    "ground_m2": (9, 24, 70), "tuft": (8, 22, 70), "bed": (9, 24, 80), "pot": (9, 24, 80), "pots": (9, 24, 80), "row": (10, 28, 100), "shrub": (12, 30, 120),
    "tree": (16, 40, 100, 0), "landmark": (20, 45, 110, 0),
}
_mine = {}          # name -> entry, materials of the family that is being built


# ---------------------------------------------------------------- materials

def _entry(name, d):
    assert name.startswith("IW_"), name
    _mine[name] = d
    try:
        import nature_lib as NL
        NL.EXTRA[name] = d
    except ImportError:                 # a texture script without bpy
        pass
    return name


def tex_path(set_, part="Color"):
    return "%s/Plant_%s/Plant_%s_%s.png" % (TEX, set_, set_, part)


def leaf_material(name, set_, trans=0.7, gloss=0.35, bump=1.0, sway=0.04, flutter=0.012, under=0.0, under_tint=(0.55, 0.60, 0.48), dust=0.0, variation=0.5, inside=0.35,
                  facet=0.5, give=0.0, trans_tint=(0.95, 1.0, 0.60), color=(1, 1, 1), cutoff=0.5, surf=True):
    """Leaves, blades, petals: shader IW/Foliage with the two pictures Plant_<set>_Color and _Surf. give = metres a low plant yields to the player's legs.
    gloss x the gloss of the picture stays under 0.4 (above it leaves burn white by day). facet: how much real geometry is lit by its own face (0.35 blades, 0.55 leaves, 0.7 big leaves)."""
    assert gloss <= 0.8 and 0 <= facet <= 1, name
    props = {"_Trans": trans, "_TransTint": [*trans_tint, 1.0], "_Gloss": gloss if surf else 0.0, "_Bump": bump if surf else 0.0, "_Sway": sway, "_Flutter": flutter, "_Under": under,
             "_UnderTint": [*under_tint, 1.0], "_Dust": dust, "_Variation": variation, "_Inside": inside, "_Give": give, "_Facet": facet}
    if surf:
        props["_SurfTex"] = tex_path(set_, "Surf")
    return _entry(name, {"color": [round(c, 3) for c in color], "albedo": tex_path(set_), "normal": None, "smoothness": 0.0, "metallic": 0.0, "emission": None, "emissionTex": None,
                         "tiling": [1, 1], "cutout": True, "cutoff": cutoff, "night_only_emission": False, "shader": "IW/Foliage", "props": props})


def plain_material(name, color=(1, 1, 1), albedo=None, normal=None, smooth=0.1, metal=0.0, tiling=(1, 1), bump=1.0, surface=None):
    """Bark, pots, soil, sticks: Standard shader (a look in looks/x_plants.json may lay another one over it)."""
    d = {"color": [round(c, 3) for c in color], "albedo": albedo, "normal": normal, "smoothness": smooth, "metallic": metal, "emission": None, "emissionTex": None, "tiling": list(tiling),
         "cutout": False, "night_only_emission": False}
    if normal:
        d["bumpScale"] = bump
    if surface:
        d["surface"] = surface
    return _entry(name, d)


def write_materials(family):
    path = os.path.join(MAT_DIR, "plants_%s.json" % family)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(_mine, f, indent=1, ensure_ascii=False, sort_keys=True)
        f.write("\n")
    return path


def mean_albedo(png, rect=(0, 0, 1, 1), cutoff=0.5):
    """(mean RGB 0-1 of the covered pixels, share of covered pixels) of a cell; rect = u0, v0, u1, v1 with v up."""
    from PIL import Image
    im = np.asarray(Image.open(png if os.path.isabs(png) else os.path.join(REPO, png)).convert("RGBA"), np.float32) / 255
    h, w = im.shape[:2]
    c = im[int(round((1 - rect[3]) * h)):int(round((1 - rect[1]) * h)), int(round(rect[0] * w)):int(round(rect[2] * w))]
    m = c[..., 3] > cutoff
    return (tuple(float(x) for x in c[m][:, :3].mean(0)) if m.any() else (0, 0, 0)), float(m.mean())


# ---------------------------------------------------------------- pieces

class Piece:
    def __init__(self, name, kind, builder, cls, levels=None, note="", dist=None, collider=None, height=None):
        """height: the height the layout item stands for, if that is not the top of the plant (a climber that comes over its wall); written as model_height."""
        self.name, self.kind, self.builder, self.cls, self.note, self.collider = name, kind, builder, cls, note, collider
        self.levels = levels or len(LIMITS[cls])
        self.dist = tuple(dist or DISTANCES[cls])
        self.height = height
        assert name.startswith(("Tree_", "Plant_")), name


def build_piece(p, scale=1.0):
    """All levels of a piece into one FBX. Returns the kit entry (model height and radius of LOD0, triangles per level)."""
    import nature_lib as NL
    import wlib
    wlib.reset_scene()
    lim = LIMITS[p.cls]
    obs, tris, out = [], [], {}
    for lod in range(p.levels):
        mb = NL.MB()
        p.builder(mb, random.Random("plants:" + p.name), lod)
        n = mb.tris()
        if n > lim[lod]:
            raise SystemExit("%s LOD%d has %d triangles, limit %d (%s)" % (p.name, lod, n, lim[lod], p.cls))
        co = np.array(mb.co)
        size = (round(float(co[:, 2].max()), 3), round(float(np.hypot(co[:, 0], co[:, 1]).max()), 3))
        if lod == 0:
            out = {"model_height": size[0], "model_radius": size[1]}
        elif abs(size[0] - out["model_height"]) > 0.06 * out["model_height"] + 0.02:
            print("WARN %s LOD%d is %.3f m high, LOD0 %.3f m" % (p.name, lod, size[0], out["model_height"]))
        tris.append(n)
        rep = leaf_report(mb)
        if rep and lod == 0:
            print("%-28s leaves: %d %% real geometry, openness %.2f / %.2f / %.2f, %d leaf numbers%s" % (p.name, rep[0] * 100, *rep[1], rep[2], ", %d FACES WITHOUT COLOURS" % rep[3] if rep[3] else ""))
            if rep[1][2] - rep[1][0] < 0.35 or rep[2] < 8:
                print("WARN %s: too even inside, lamp light will not show its shape (openness(), phase())" % p.name)
        obs.append(mb.to_object(p.name + "_LOD%d" % lod if p.levels > 1 else p.name))
    path = wlib.export_fbx(os.path.join(wlib.KIT_DIR, p.name + ".fbx"), obs)
    out.update({"tris": tris[0], "lod_tris": tris, "lod_metres": list(p.dist), "class": p.cls, "fbx": os.path.relpath(path, wlib.REPO), "kind": p.kind, "note": p.note})
    if p.collider:
        out["collider"] = p.collider
    if getattr(p, "trunk", None):                                  # radius of the capsule, metres of the model (PlantSpec.trunk)
        out["trunk_radius"] = p.trunk
    if p.height:
        out["model_height"] = p.height
    print("%-28s %s  h %.2f r %.2f" % (p.name, " / ".join(str(t) for t in tris), out["model_height"], out["model_radius"]), flush=True)
    return out


def write_kit(family, kit, kinds, chunks):
    os.makedirs(KIT_DATA, exist_ok=True)
    path = os.path.join(KIT_DATA, family + ".json")
    d = {"kit": {}, "kind_to_kit": {}, "chunks": {}}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            d.update(json.load(f))
    d["kit"].update(kit)
    d["kind_to_kit"] = kinds or {}
    d["chunks"].update(chunks or {})
    with open(path, "w", encoding="utf-8") as f:
        json.dump(d, f, indent=1, ensure_ascii=False, sort_keys=True)
        f.write("\n")
    return path


def merge_kit():
    """Tools/world/plants/kit/*.json over Tools/world/materials/nature_baked_ids.json (what the Unity builder reads)."""
    path = os.path.join(MAT_DIR, "nature_baked_ids.json")
    with open(path, encoding="utf-8") as f:
        base = json.load(f)
    for fn in sorted(os.listdir(KIT_DATA)):
        if fn.endswith(".json"):
            with open(os.path.join(KIT_DATA, fn), encoding="utf-8") as f:
                d = json.load(f)
            base["kit"].update(d["kit"])
            for k, v in d["kind_to_kit"].items():
                base["kind_to_kit"].setdefault(k, {}).update(v)
            base["chunks"].update(d["chunks"])
    base["chunk_tris_total"] = sum(v["tris"] for v in base["chunks"].values())
    for k, v in base["kind_to_kit"].items():
        for p in v["pieces"]:
            assert p in base["kit"], (k, p)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(base, f, indent=1, ensure_ascii=False)
        f.write("\n")


def write_places(family, rows):
    """New plants outside the layout JSON: Assets/Iwatsuki/Layout/plants/<family>.json, read by IwWorldBuilder.Plants.cs BuildPlants. Layout axes: x east, y up, z north; y None = on the ground;
    yaw = compass bearing of the front."""
    os.makedirs(PLACES_DIR, exist_ok=True)
    by = {}
    for piece, x, y, z, yaw, scale in rows:
        by.setdefault(piece, []).append([round(x, 3), None if y is None else round(y, 3), round(z, 3), round(yaw % 360, 1), round(scale, 3)])
    path = os.path.join(PLACES_DIR, family + ".json")
    with open(path, "w", encoding="utf-8") as f:
        f.write('{"family": "%s", "pieces": [\n' % family)
        f.write(",\n".join(' {"piece": "%s", "at": %s}' % (k, json.dumps(v, separators=(",", ":"))) for k, v in sorted(by.items())))
        f.write("\n]}\n")
    return path


# ---------------------------------------------------------------- geometry of leaves and blades (into a nature_lib.MB)

def phase(branch, leaf):
    """Vertex colour A: branch and leaf are any whole numbers. Leaves of one branch swing together, each leaf twitches and changes its level by itself: every corner of a leaf or card gets the same."""
    return ((int(branch) % 16) * 16 + int(leaf) % 16) / 255.0


def sheet(mb, rows, uv, mat, normals=None, cols=None, solid=True):
    """Grid of points rows[i][j] (Vector or tuple) with uv[i][j]: a bent leaf, petal or blade. normals / cols the same shape, or one value. A row with one point is a tip.
    solid = the outline is geometry (u + 1 for the shader); False for a bent card whose outline is in the picture and that shows several leaves."""
    if solid:
        uv = [[(q[0] + 1.0, q[1]) for q in r] for r in uv]
    ids = [[mb.v(p) for p in r] for r in rows]

    def at(src, i, j):
        return None if src is None else src if isinstance(src[0], (int, float)) else src[i][j]
    if normals is None:
        normals = _grid_normals(rows)
    for i in range(len(rows) - 1):
        a, b = rows[i], rows[i + 1]
        m = max(len(a), len(b)) - 1
        for j in range(m):
            ka = [(i, min(j, len(a) - 1)), (i, min(j + 1, len(a) - 1))]
            kb = [(i + 1, min(j + 1, len(b) - 1)), (i + 1, min(j, len(b) - 1))]
            ks = []
            for k in ka + kb:
                if k not in ks:
                    ks.append(k)
            if len(ks) < 3:
                continue
            mb.face([ids[p][q] for p, q in ks], [uv[p][q] for p, q in ks], mat, [tuple(at(normals, p, q)) for p, q in ks],
                    None if cols is None else [at(cols, p, q) for p, q in ks])


def openness(mb, f0=0, rays=40, reach=1.5, bend=0.0, floor=0.0, ground=True, cover=0.55, lo=0.04, top=88, skip=()):
    """Measures vertex colour R of all leaf faces from face f0 on: rays from every corner through the plant's own leaves and wood. 1 = free (the outermost tenth of the plant), 0 = deep inside or at the
    foot. bend > 0 also mixes the direction in which most light comes in into the vertex normals (0.7: crowns, shrubs; 0: petals, blades). cover = how much light a card stops (solid faces: 0.85).
    lo, top = free share that counts as 0, percentile of the plant that counts as 1. Call it once per level when the plant is complete; about 3 s for 10,000 corners."""
    import nature_lib as NL
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    leafy = [i for i in range(f0, len(mb.faces)) if NL.one_sheet(mb.mats[i]) and mb.mats[i] not in skip]
    if not leafy:
        return
    stop = []
    for i in range(len(mb.faces)):
        stop.append(1.0 if not NL.one_sheet(mb.mats[i]) else 0.85 if min(q[0] for q in mb.uvs[i]) >= 1.0 else cover)
    tree = BVHTree.FromPolygons(mb.co, mb.faces, all_triangles=False)
    k = np.arange(rays) + 0.5                                      # directions over the sphere above -0.35, even
    z = 1 - 1.35 * k / rays
    a = math.pi * (1 + 5 ** 0.5) * k
    D = np.stack([np.sqrt(1 - z * z) * np.cos(a), np.sqrt(1 - z * z) * np.sin(a), z], 1)
    V = [Vector(d) for d in D]
    corners = sorted({v for i in leafy for v in mb.faces[i]})
    see, dirs = {}, {}
    zmin = min(mb.co[v][2] for v in corners)
    for v in corners:
        p = Vector(mb.co[v])
        free = np.empty(rays)
        for j, d in enumerate(V):
            if ground and d.z < 0 and p.z + d.z * reach < zmin:
                free[j] = 0.0
                continue
            t, q, left = 1.0, p + d * 0.004, reach
            for _ in range(6):
                hit = tree.ray_cast(q, d, left)
                if hit[0] is None:
                    break
                t *= 1 - stop[hit[2]]
                left -= hit[3] + 0.002
                q = hit[0] + d * 0.002
                if t < 0.03 or left <= 0:
                    break
            free[j] = t
        see[v] = free.mean()
        b = (D * free[:, None]).sum(0)
        dirs[v] = b / max(np.linalg.norm(b), 1e-9)
    hi = max(np.percentile(list(see.values()), top), lo + 0.05)
    for i in leafy:
        f = mb.faces[i]
        old = mb.cols[i]
        c = [(1, 1, 1, 1)] * len(f) if old is None else [old] * len(f) if isinstance(old[0], (int, float)) else list(old)
        mb.cols[i] = [(max(floor, min(1.0, (see[v] - lo) / (hi - lo))), q[1], q[2], q[3] if len(q) > 3 else 1.0) for v, q in zip(f, c)]
        if bend > 0:
            n = mb.lnor[i]
            n = [(0, 0, 1.0)] * len(f) if n is None else [n] * len(f) if isinstance(n[0], (int, float)) else list(n)
            m = [np.array(x, float) * (1 - bend) + dirs[v] * bend for v, x in zip(f, n)]
            mb.lnor[i] = [tuple(x / max(np.linalg.norm(x), 1e-9)) for x in m]


def leaf_report(mb):
    """(share of leaf triangles that are real geometry, 10th / 50th / 90th percentile of R, how many numbers of leaves, faces without colours)"""
    import nature_lib as NL
    tri = solid = bare = 0
    r, a = [], set()
    for f, u, m, c in zip(mb.faces, mb.uvs, mb.mats, mb.cols):
        if not NL.one_sheet(m):
            continue
        n = len(f) - 2
        tri += n
        solid += n * (min(q[0] for q in u) >= 1.0)
        if c is None:
            bare += 1
            continue
        for q in ([c] if isinstance(c[0], (int, float)) else c):
            r.append(q[0])
            a.add(round((q[3] if len(q) > 3 else 1.0) * 255))
    if not tri:
        return None
    return round(solid / tri, 2), tuple(np.percentile(r, [10, 50, 90]).round(2).tolist()) if r else (1, 1, 1), len(a), bare


def _grid_normals(rows):
    out = []
    for i, r in enumerate(rows):
        o = []
        for j in range(len(r)):
            def g(ii, jj):
                rr = rows[max(0, min(len(rows) - 1, ii))]
                return np.array(rr[max(0, min(len(rr) - 1, jj * (len(rr) - 1) // max(1, len(r) - 1) if len(rr) != len(r) else jj))], float)
            du = g(i, j + 1) - g(i, j - 1)
            if np.linalg.norm(du) < 1e-9:
                k = i - 1 if i else i + 1
                rr = rows[k]
                du = np.array(rr[-1], float) - np.array(rr[0], float)
            dv = g(i + 1, j) - g(i - 1, j)
            n = np.cross(du, dv)
            ln = np.linalg.norm(n)
            o.append(tuple(n / ln) if ln > 1e-12 else (0.0, 0.0, 1.0))
        out.append(o)
    return out


def blade(mb, base, az, h, w, lean, curl, rect, mat, segs=4, r_open=(0.3, 1.0), dry=1.0, phase=1.0, twist=0.0, up_normal=0.6, fold=0.0, wind=1.0):
    """One grass blade as geometry. base (x, y, z), az = direction it leans to (radians), h length, w width, lean = angle at the root from the vertical, curl = angle added up to the tip (radians),
    rect = strip in the atlas (root at v0), fold = depth of the V as a share of the width (adds a middle line). Normals mostly up (up_normal), so a lawn shades as one surface.
    Triangles: 2 * segs - 1, twice that with a fold."""
    d = np.array((math.cos(az), math.sin(az), 0.0))
    s0 = np.array((-math.sin(az), math.cos(az), 0.0))
    p = np.array(base, float)
    rows, uvs, nors, cols = [], [], [], []
    u0, v0, u1, v1 = rect
    for i in range(segs + 1):
        t = i / segs
        a = lean + curl * t * t
        tang = d * math.sin(a) + np.array((0, 0, 1.0)) * math.cos(a)
        if i:
            p = p + tang * (h / segs)
        tw = twist * t
        s = s0 * math.cos(tw) + np.cross(tang, s0) * math.sin(tw)
        nf = np.cross(s, tang)
        half = 0.5 * w * (1 - t) ** 0.55 * (0.75 + 0.5 * math.sin(math.pi * min(1.0, t * 1.4 + 0.2)))
        n = np.array((0, 0, 1.0)) * up_normal + (nf if nf[2] >= 0 else -nf) * (1 - up_normal)
        n = n / np.linalg.norm(n)
        c = (r_open[0] + (r_open[1] - r_open[0]) * t, 1.0 - wind * t ** 1.5, dry, phase)
        if i == segs:
            rows.append([p]); uvs.append([((u0 + u1) / 2, v1)]); nors.append([n]); cols.append([c])
        elif fold > 0:
            rows.append([p - s * half, p - nf * (fold * w), p + s * half]); uvs.append([(u0, v0 + (v1 - v0) * t), ((u0 + u1) / 2, v0 + (v1 - v0) * t), (u1, v0 + (v1 - v0) * t)])
            nors.append([n, n, n]); cols.append([c, c, c])
        else:
            rows.append([p - s * half, p + s * half]); uvs.append([(u0, v0 + (v1 - v0) * t), (u1, v0 + (v1 - v0) * t)]); nors.append([n, n]); cols.append([c, c])
    sheet(mb, rows, uvs, mat, [[tuple(x) for x in r] for r in nors], cols)
