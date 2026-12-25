"""bldg_views_cost.py - what the buildings cost in the pictures of the game: triangles and draws in the camera at the engine's fixed views and along the walk, without Unity (owner: buildings).

    P=/home/user/bpyvenv/bin/python;  T="$P Tools/world/blender/bldg_views_cost.py"
    $T                                       # the generator of this worktree against main (git:bq-base): mean over the views, per family, per kind of object
    $T --a=git:bq-base --b=../p3             # any two versions: a worktree, a folder, git:<commit>, a --freeze name of the lab; fbx: before it = the FBX files of that version instead of a run of its generator
    $T --per-view --md=<file>                # the table per view (and as Markdown)
    $T --functions=40                        # the functions whose triangles stand in the most pictures: where to cut
    $T --types                               # per building type and family, triangles as built: the budget
    $T --textures                            # memory of the pictures of the building materials after import (IwImportRules.cs), against main: seconds
    $T --calibrate                           # everything in the town at main against the engine's own count (Tools/game/render_census_baseline.json = Captures/perf/render_census_fr.json)
    options: --rules=today|far (distance rules, see RULES), --views=engine|walk|all, --json=<file>

How it counts. A renderer counts in a view when its box is in the picture and not hidden: the opaque houses, walls, the cafe and the mound of main are drawn as a depth picture (rays, 256 x 144), and a box that is behind it in all its pixels is
hidden. This is what Unity's occlusion culling does, which also tests boxes; it knows less than the rays about narrow gaps, so the engine draws a little more (--calibrate). The same depth picture is used for all versions. Distances: RULES.
"draws" = renderers x material slots, before Unity joins some of them. "shadow" = triangles of the casters within 40 m of the eye, wherever they stand.
Families: a face belongs to the module whose function made it (the innermost frame that is not core.py), so a run of the generator without the shading rays (12 to 40 s, then kept in the cache) is needed.
"""
import collections
import json
import math
import os
import pickle
import re
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "lab"))
os.environ["BLDG_SHADE"] = "0"
import scene  # noqa: E402
import versions  # noqa: E402

FAMILY = {"walls": "walls", "wall_build": "walls", "wall_stains": "walls", "wall_looks": "walls", "marks": "walls", "roofs": "roofs", "roof_shape": "roofs", "roof_cover": "roofs", "roof_edge": "roofs", "windows": "windows",
          "window_rims": "windows", "entrances": "doors", "balcony": "balconies", "fittings": "fittings", "yard": "yard", "signs": "shops", "shops": "shops", "shop_rooms": "shops", "house": "forms", "boxes": "forms",
          "sheds": "forms", "blocks": "forms", "scaffold": "forms", "forms": "forms", "far": "far version", "backdrop": "far town", "backdrop_kit": "far town", "backdrop_cells": "far town", "landmarks": "far town"}
FAMS = ["walls", "roofs", "windows", "doors", "balconies", "fittings", "yard", "shops", "forms", "far town", "far version", "other"]
KINDS = [("_roofkit_detail", "kit"), ("_glow_decal", "glow"), ("_decal", "decal"), ("_shop_detail", "room"), ("_pane", "pane"), ("_detail_fine", "fine"), ("_detail", "detail"), ("_far", "far"), ("_Merged", "merged")]
TABLE = 2                                               # one more when generated() counts something else (its results are kept)
W, H = 256, 144                                         # the depth picture
KIT_CELL, KIT_END, ROOM_FAR, ROOM_KEEPS = 60.0, 130.0, 45.0, 0.745      # IwWorldBuilder.Far.cs; the far version of a room keeps three quarters of its triangles (LO_result.md)
# rule -> {kind: (from, to)} in metres from the middle of the object (LODGroup), None = no end, "40" = 40 m from its nearest corner (half its diagonal more)
RULES = {"today": {"kit": (0, KIT_END)}, "far": {"kit": (0, KIT_END), "fine": (0, "40")}}
EDITOR = {"st_shop_doll": (155, 453), "st_r122_long": (814, 3139), "st_pref2_long": (467, 2282), "st_lane_dark": (733, 2062), "st_lane_corner": (529, 1952), "st_mound_wall": (340, 765), "in_street": (412, 1658)}      # LO_result.md: IwDrawCount after occlusion
WIDER = 3                                               # pixels by which gaps in the depth picture are widened: 3 fits the engine best (it hides less than rays do)
SHADOW = ("near", "detail", "fine", "pane", "merged"); SHADOW_M = 40.0


def kind_of(name):
    return next((k for s, k in KINDS if name.endswith(s)), "near")


# ------------------------------------------------------------------------------------------------ objects of a version
def new_table():
    return {"name": [], "chunk": [], "kind": [], "lo": [], "hi": [], "tris": [], "slots": [], "fam": [], "fun": [], "bld": []}


def put(t, name, chunk, lo, hi, tris, slots, fam=None, fun=None, bld=""):
    t["name"].append(name); t["chunk"].append(chunk); t["kind"].append(kind_of(name) if chunk.startswith("Bldg_") else "town"); t["lo"].append(lo); t["hi"].append(hi); t["tris"].append(int(tris)); t["slots"].append(int(slots))
    t["fam"].append(fam or {}); t["fun"].append(fun or {}); t["bld"].append(bld)


class Face(tuple):
    tag = ("other", "?")


def generated(where):
    """Table of a version from its generator, without Blender meshes: the faces are counted where the objects would be made."""
    v = versions.Version(where); f = os.path.join(scene.CACHE, "cost", "%s_%d.pkl" % (v.key, TABLE))
    if os.path.exists(f):
        with open(f, "rb") as h:
            return pickle.load(h), v
    t0 = time.time(); g = scene.Generator(v.dir); t = new_table()
    with g.active(), scene.quiet():
        import bpy
        B = g.B; core = sys.modules["bldg.core"]; MB = core.MB; shade = sys.modules.get("bldg.shade")
        if shade is not None:
            shade.FAST = True
        paints = getattr(B, "write_parts", None)

        def aside():                                      # write_parts() writes pictures: not into the repository
            old = core.REPO; core.REPO = os.path.join(scene.CACHE, "parts", "cost%d" % os.getpid()); os.makedirs(core.REPO, exist_ok=True)
            try:
                paints()
            finally:
                core.REPO = old
        if paints is not None:
            B.write_parts = aside
        code = {}; poly, append = MB.poly, MB.append

        def where_from():
            q = sys._getframe(2); fam = None; name = "?"
            while q is not None:
                c = q.f_code; m = code.get(c)
                if m is None:
                    n = os.path.basename(c.co_filename)[:-3]; m = code[c] = n if n in FAMILY else ""
                if m and fam is None:
                    fam, name = m, c.co_name
                    first = name
                elif fam is not None:
                    if m != fam:
                        break
                    name = c.co_name
                q = q.f_back
            return (FAMILY.get(fam, "other"), "%s.%s" % (fam, name) + ("" if fam is None or first == name else " > " + first))

        def poly2(self, *a, **k):
            poly(self, *a, **k); x = Face(self.F[-1]); x.tag = where_from(); self.F[-1] = x

        def append2(self, other, *a, **k):
            n = len(self.F); append(self, other, *a, **k)
            for i, q in enumerate(other.F):
                x = Face(self.F[n + i]); x.tag = getattr(q, "tag", Face.tag); self.F[n + i] = x

        class Stub:
            type = "NONE"

        def rows(self, name, location=(0, 0, 0), collection=None, only=None):
            for f_ in getattr(core, "DRESS", []):
                f_(self)
            mats, mi = self.share_parts() or (self.mats, self.MI)             # main changes the mesh itself and returns nothing
            V = np.array(self.V, np.float64) + np.array(location); n = np.array([len(f_) for f_ in self.F]); first = np.concatenate([[0], np.cumsum(n)[:-1]]); ix = np.fromiter((i for f_ in self.F for i in f_), np.int64, int(n.sum())); P = V[ix][:, [0, 2, 1]]
            lo, hi = np.minimum.reduceat(P, first), np.maximum.reduceat(P, first); tri = n - 2; mi = np.array(mi); groups = [(name, np.arange(len(n)) if only is None else np.nonzero(only)[0])]
            if name.endswith("_roofkit_detail"):
                c = np.floor((lo + hi)[:, [0, 2]] / 2 / KIT_CELL).astype(int); key = c[:, 0] * 10000 + c[:, 1]; groups = [("%s_cell_%d_roofkit_detail" % (name[:-15], k), np.nonzero(key == k)[0]) for k in np.unique(key)]
            for nm, idx in groups:
                fam, fun = collections.Counter(), collections.Counter()
                for i in idx.tolist():
                    a, b = getattr(self.F[i], "tag", Face.tag); fam[a] += int(tri[i]); fun[b] += int(tri[i])
                put(t, nm, chunk, lo[idx].min(0), hi[idx].max(0), tri[idx].sum(), len(np.unique(mi[idx])), dict(fam), dict(fun))
            return Stub()
        MB.poly, MB.append, MB.to_object = poly2, append2, rows; far = sys.modules.get("bldg.far")
        if far is not None:

            def objects(mb, gone, name, at, collection, split=False):
                gone = np.zeros(len(mb.F), bool) if gone is None else gone; f = far.fine(mb) if split else np.zeros(len(mb.F), bool)
                for nm, m in ((name, ~gone & ~f), (name + "_fine", ~gone & f)):
                    if m.any():
                        rows(mb, nm, at, collection, m)
                return [Stub()]
            far.objects = objects
        L = B.load_data(); chunks = {}; col = bpy.context.scene.collection
        for b in L["buildings"]:
            if b["type"] != "cafe":
                chunks.setdefault(B.chunk_of(b), []).append(B.build_mesh(b))
        B.split_chunks(chunks)
        for chunk in sorted(chunks):
            for o in [o for i in chunks[chunk] if i[2] for o in B.core_objects(i, col)] + B.shared_objects(chunk, chunks[chunk], col):
                if o.type == "MESH":                       # the rooms and the rims make their own mesh
                    s = scene.from_objects([o]); p = s.v["p"]; fam = "shops" if o.name.endswith("_shop_detail") else "windows"; put(t, scene.clean(o.name), chunk, p.min(0), p.max(0), len(s), len(set(s.mat.tolist())), {fam: len(s)}, {"room" if fam == "shops" else "rims": len(s)})
        types = {b["id"]: b["type"] if B.is_core(b) else "backdrop" for b in L["buildings"]}
        # per building, for the budget: what the merged objects hide
        t["types"] = {}; small = collections.Counter()
        for i, k in enumerate(t["kind"]):
            if k == "fine":
                small[types[t["name"][i][:-len("_detail_fine")]]] += t["tris"][i]
        for chunk in chunks:
            for b, mb, core_, det, dec in chunks[chunk]:
                c = t["types"].setdefault(types[b["id"]], {"n": 0, "near": collections.Counter(), "detail": collections.Counter(), "fine": int(small[types[b["id"]]])}); c["n"] += 1
                for m, k in ((mb, "near"), (det, "detail"), (dec, "near"), (B.KITS.get(b["id"]), "detail")):
                    gone = getattr(m, "gone", None)
                    for i, q in enumerate(m.F if m is not None else ()):
                        if gone is None or i >= len(gone) or not gone[i]:
                            c[k][getattr(q, "tag", Face.tag)[0]] += len(q) - 2
    scene.wipe(); finish(t); os.makedirs(os.path.dirname(f), exist_ok=True)
    with open(f + ".tmp%d" % os.getpid(), "wb") as h:
        pickle.dump(t, h)
    os.replace(f + ".tmp%d" % os.getpid(), f); scene.log("generator %s: %d objects, %d triangles (%.0f s)" % (v.name, len(t["name"]), t["tris"].sum(), time.time() - t0))
    return t, v


def finish(t):
    for k in ("lo", "hi"):
        t[k] = np.array(t[k], np.float64).reshape(-1, 3)
    t["tris"], t["slots"] = np.array(t["tris"], np.int64), np.array(t["slots"], np.int64)
    return t


def soup_rows(t, s, chunk, name=lambda n: n):
    if not len(s):
        return
    o = np.argsort(s.obj, kind="stable"); u, first = np.unique(s.obj[o], return_index=True); p = s.v["p"].reshape(-1, 3, 3)[o]; lo, hi = np.minimum.reduceat(p.min(1), first), np.maximum.reduceat(p.max(1), first); last = np.append(first[1:], len(o))
    for k, i in enumerate(u):
        n = name(scene.clean(s.objs[i])); q = o[first[k]:last[k]]
        if chunk.startswith("Bldg_") and n.endswith("_roofkit_detail"):
            c = np.floor(p[first[k]:last[k]].mean(1)[:, [0, 2]] / KIT_CELL).astype(int); key = c[:, 0] * 10000 + c[:, 1]
            for z in np.unique(key):
                m = key == z; r = p[first[k]:last[k]][m]; put(t, "%s_cell_%d_roofkit_detail" % (n[:-15], z), chunk, r.min((0, 1)), r.max((0, 1)), m.sum(), len(set(s.mat[q][m].tolist())))
            continue
        put(t, n, chunk, lo[k], hi[k], len(q), len(set(s.mat[q].tolist())))


def from_fbx(where):
    v = versions.Version(where); T = scene.Town(v.repo); t = new_table()
    for c in T.chunks:
        if c.startswith("Bldg_"):
            soup_rows(t, T.load(os.path.join(T.world, c + ".fbx")), c)
    return finish(t), v


def rest_of_town(T):
    """All that is not a building, at main: streets, plants, cafe, props with the level each shows from near (level 1: far)."""
    t = new_table(); t["end"] = []; t["begin"] = []

    def fill(a, b):
        t["begin"] += [a] * (len(t["name"]) - len(t["begin"])); t["end"] += [b] * (len(t["name"]) - len(t["end"]))
    for c in T.chunks:
        if not c.startswith("Bldg_"):
            soup_rows(t, T.load(os.path.join(T.world, c + ".fbx")), c); fill(0, 110.0 if c.startswith(("Streets_Edges", "Nature_WeedsLow")) else 1e9)
    for pl in T.places():
        for far in (False, True):
            k = T.kit_soup(pl[1])
            if far and not k.has1:
                continue
            s = T.place(pl, far)
            if not len(s):
                continue
            p = s.v["p"]; lo, hi = p.min(0), p.max(0); d = hi - lo; wide = max(d[0], d[2]); plant = pl[1].startswith("Tree_"); small = d[1] < 2 and wide < (4 if plant or d[1] < 0.65 else 2)
            for m in np.unique(s.obj):          # an object of the piece = a renderer
                q = s.take(np.nonzero(s.obj == m)[0]); r = q.v["p"]; put(t, pl[0], "Kit_" + pl[1], r.min(0), r.max(0), len(q), len(set(q.mat.tolist())))
            fill(28.0 if far else 0, 28.0 if k.has1 and not far else (100.0 if d[1] < 0.65 else 200.0) if small and not k.has1 else 1e9)
    for c in T.cafe_things():
        if "evening" in c[0]:
            soup_rows(t, T.place(c, False), "Cafe_Things"); fill(0, 30.0)
    t["end"], t["begin"] = np.array(t["end"]), np.array(t["begin"]); return finish(t)


# ------------------------------------------------------------------------------------------------ views
def views(which):
    """[(name, set, eye, yaw, pitch, fov)]"""
    out = []; spots = {"home": (30.04, 80.42), "p1": (-38, 10), "r122_bus_stop": (146.5, -32.03), "p7": (229, -43), "cafe_inside": (234.19, -26), "pref2_lanterns": (276.5, -9.5), "mound": (-8.33, 81.97), "plaza": (362.53, 13.87)}     # RenderCensus.cs
    if which != "walk":
        out += [("%s_%03d" % (n, y), "engine", (x, 1.6, z), y, 0.0, 60.0) for n, (x, z) in spots.items() for y in range(0, 360, 45)]
    if which != "engine":
        with open(os.path.join(HERE, "..", "lab", "judge_views.json"), encoding="utf-8") as f:
            out += [(s["name"], "walk" if s["name"].startswith("walk") else "near" if s["name"].startswith("near") else "camera", tuple(s["cam"][:3]), s["cam"][3], s["cam"][4], s["cam"][5]) for s in json.load(f)["shots"]]
    return out


def rays(v):
    _, _, eye, yaw, pitch, fov = v; y, p = math.radians(yaw), math.radians(pitch); f = np.array([math.sin(y) * math.cos(p), -math.sin(p), math.cos(y) * math.cos(p)]); r = np.array([math.cos(y), 0, -math.sin(y)]); u = np.cross(f, r); h = math.tan(math.radians(fov) / 2)
    X = ((np.arange(W) + 0.5) / W * 2 - 1) * h * W / H; Y = (1 - (np.arange(H) + 0.5) / H * 2) * h; d = f + X[None, :, None] * r + Y[:, None, None] * u; return d, f, r, u, h      # not normalised: depth along f


def occluders(T):
    """Opaque houses, walls, cafe and mound of main."""
    see = set()
    for f in ("buildings", "streets", "cafe", "nature"):
        with open(os.path.join(T.repo, "Tools/world/materials", f + ".json"), encoding="utf-8") as h:
            see |= {n for n, m in json.load(h).items() if m.get("cutout") or m.get("transparent")}
    parts = []
    for c in T.chunks:
        if c.startswith(("Bldg_", "Streets_Walls", "Cafe_")) or c == "Nature_Mound":
            s = T.load(os.path.join(T.world, c + ".fbx")); ok = np.array([m not in see and "Glass" not in m for m in s.mats]); solid = np.array([not re.search("_decal|_shop_detail|_roofkit", n) for n in s.objs]); parts.append(s.take(np.nonzero(ok[s.mat] & solid[s.obj])[0]))
    return scene.Soup.join(parts)


def depth_pictures(V, T):
    key = scene.hashlib.sha1((json.dumps(V) + T.repo + "%dx%d" % (W, H)).encode()).hexdigest()[:16]; f = os.path.join(scene.CACHE, "cost", "depth_%s.npy" % key)
    if os.path.exists(f):
        return np.load(f)
    s = occluders(T); tr = scene.Tracer(s, np.zeros(len(s.mats), scene.MAT), np.zeros(1, np.uint8)); out = []
    for v in V:
        d, *_ = rays(v); t, _, _ = tr.hits(np.tile(np.array(v[2], np.float32), (W * H, 1)), d.reshape(-1, 3).astype(np.float32), 2000.0); t = np.where(t < 0, 1e9, t).reshape(H, W); out.append(t)
    tr.close(); out = np.array(out, np.float32); os.makedirs(os.path.dirname(f), exist_ok=True); np.save(f + ".tmp%d.npy" % os.getpid(), out); os.replace(f + ".tmp%d.npy" % os.getpid(), f); return out


CORNER = np.array([[i, j, k] for i in (0, 1) for j in (0, 1) for k in (0, 1)], np.float64)


def seen(v, depth, lo, hi):
    """Which boxes have a pixel in this view that nothing hides (bool per box), and which are in the picture at all."""
    d, f, r, u, h = rays(v); eye = np.array(v[2]); n = len(lo); C = lo[:, None] + (hi - lo)[:, None] * CORNER[None] - eye; z = C @ f; front = z > 0.05; out = np.zeros(n, bool); inside = np.zeros(n, bool)
    zz = np.maximum(z, 0.05); x = (C @ r) / zz / (h * W / H); y = (C @ u) / zz / h; whole = ~front.all(1)      # crosses the eye plane: all pixels are tested
    x0, x1 = np.where(whole, -1, x.min(1)), np.where(whole, 1, x.max(1)); y0, y1 = np.where(whole, -1, y.min(1)), np.where(whole, 1, y.max(1)); ok = front.any(1) & (x1 > -1) & (x0 < 1) & (y1 > -1) & (y0 < 1)
    c0 = np.clip(np.floor((x0 + 1) / 2 * W), 0, W - 1).astype(int); c1 = np.clip(np.ceil((x1 + 1) / 2 * W), 1, W).astype(int); r0 = np.clip(np.floor((1 - y1) / 2 * H), 0, H - 1).astype(int); r1 = np.clip(np.ceil((1 - y0) / 2 * H), 1, H).astype(int)
    c1, r1 = np.maximum(c1, c0 + 1), np.maximum(r1, r0 + 1); inv = 1.0 / np.where(np.abs(d) < 1e-9, 1e-9, d); near = np.maximum(np.where(whole, 0, z.min(1)), 0)
    for i in np.nonzero(ok)[0]:
        D = depth[r0[i]:r1[i], c0[i]:c1[i]]
        if not whole[i] and D.size <= 9:                  # a few pixels: no ray through a pixel's middle needs to meet it
            inside[i] = True; a, b, e, g = max(r0[i] - 1, 0), r1[i] + 1, max(c0[i] - 1, 0), c1[i] + 1; out[i] = near[i] < depth[a:b, e:g].max() + 0.05; continue
        q = inv[r0[i]:r1[i], c0[i]:c1[i]]; a = (lo[i] - eye) * q; b = (hi[i] - eye) * q; t0 = np.minimum(a, b).max(2); t1 = np.maximum(a, b).min(2); m = t1 >= np.maximum(t0, 0)
        inside[i] = m.any(); out[i] = (m & (np.maximum(t0, 0) < D + 0.05)).any()
    return out, inside


def count(t, V, depth, rules, more=None):
    """Per view and object: triangles that the camera draws, draws, and what casts shadows near the eye."""
    lo, hi = t["lo"], t["hi"]; mid = (lo + hi) / 2; kind = np.array(t["kind"]); begin, end = np.zeros(len(lo)), np.full(len(lo), 1e9)
    for k, (a, b) in rules.items():
        m = kind == k; begin[m] = a; end[m] = 1e9 if b is None else float(b) + np.linalg.norm(hi - lo, axis=1)[m] / 2 if isinstance(b, str) else b
    if "end" in t:
        begin, end = t["begin"], t["end"]
    room = kind == "room"; out = []
    for v, D in zip(V, wider(depth)):
        eye = np.array(v[2]); d = np.linalg.norm(mid - eye, axis=1); on = (d >= begin) & (d < end); vis, _ = seen(v, D, lo, hi); on &= vis; tris = t["tris"] * np.where(room & (d > ROOM_FAR), ROOM_KEEPS, 1.0)
        box = np.linalg.norm(np.maximum(np.maximum(lo - eye, eye - hi), 0), axis=1); sh = (box < SHADOW_M) & np.isin(kind, SHADOW + ("town",)) & (d < end); out.append((np.where(on, tris, 0), np.where(on, t["slots"], 0), np.where(sh, t["tris"], 0), on))
    return [np.array(x) for x in zip(*out)]


def wider(depth):
    n = int(opt("wider", WIDER))
    if not n:
        return depth
    from scipy.ndimage import maximum_filter
    return [maximum_filter(D, 2 * n + 1) for D in depth]


def by_family(t, per_object):
    """Triangles of the pictures (sum over objects) split by the shares of the families in each object."""
    out = dict.fromkeys(FAMS, 0.0)
    for i in np.nonzero(per_object)[0]:
        n = sum(t["fam"][i].values())
        for f, k in t["fam"][i].items():
            out[f] += per_object[i] * k / n
    return out


# ------------------------------------------------------------------------------------------------ reports
def opt(name, default=None):
    return next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--" + name + "=")), default)


def table_of(where):
    return from_fbx(where[4:]) if where.startswith("fbx:") else generated(where)


def pc(a, b):
    return "%+5.0f %%" % (100.0 * (b - a) / a) if a else "     -"


def the_rest(T):
    f = os.path.join(scene.CACHE, "cost", "rest_%s.pkl" % os.path.basename(os.path.abspath(T.repo)))
    if os.path.exists(f):
        with open(f, "rb") as h:
            return pickle.load(h)
    r = rest_of_town(T)
    with open(f, "wb") as h:
        pickle.dump(r, h)
    return r


def calibrate(T, V, depth):
    """All of main against the engine's census (all passes) at its 64 places."""
    with open(os.path.join(scene.REPO, "Tools/game/render_census_baseline.json")) as f:
        C = {v["view"]: v for v in json.load(f)["views"]}
    b, _ = from_fbx("git:bq-base"); r = the_rest(T)
    bt, bs, bh, bo = count(b, V, depth, RULES["today"]); rt, rs, rh, ro = count(r, V, depth, {})
    k = [i for i, v in enumerate(V) if v[0] in C]; E = np.array([[C[V[i][0]][x] for x in ("triangles", "drawCalls", "visibleRenderers")] for i in k], float); M = np.array([[bt[i].sum(), rt[i].sum(), bh[i].sum() + rh[i].sum(), bs[i].sum() + rs[i].sum(), bo[i].sum() + ro[i].sum()] for i in k], float)
    print("%-20s %10s %10s %10s | %9s %6s | %9s %6s" % ("view", "buildings", "all", "shadow", "engine", "x", "renderers", "engine"))
    for n, i in enumerate(k):
        print("%-20s %10d %10d %10d | %9d %6.2f | %9d %6d" % (V[i][0], M[n, 0], M[n, 0] + M[n, 1], M[n, 2], E[n, 0], E[n, 0] / max(1, M[n, 0] + M[n, 1]), M[n, 4], E[n, 2]))
    ed = [(i, v[0]) for i, v in enumerate(V) if v[0] in EDITOR]; print("camera only, against the Editor's count of 2026-12-22 (thousands of triangles / draws, here and engine): " + "  ".join("%s %d/%d %d/%d" % (n, (bt[i].sum() + rt[i].sum()) / 1000, bs[i].sum() + rs[i].sum(), *EDITOR[n]) for i, n in ed))
    all_ = M[:, 0] + M[:, 1]; A = np.stack([all_, M[:, 2]], 1); x, *_ = np.linalg.lstsq(A, E[:, 0], rcond=None)
    print("mean: camera %d (buildings %.0f %%), engine %d in all passes = %.2f x; correlation %.3f; fit engine = %.2f x camera + %.2f x shadow, R %.3f" % (all_.mean(), 100 * M[:, 0].sum() / all_.sum(), E[:, 0].mean(), E[:, 0].mean() / all_.mean(), np.corrcoef(all_, E[:, 0])[0, 1], x[0], x[1], np.corrcoef(A @ x, E[:, 0])[0, 1]))
    print("renderers: correlation %.3f, engine / here %.2f;  draws: correlation %.3f, engine / here %.2f" % (np.corrcoef(M[:, 4], E[:, 2])[0, 1], E[:, 2].sum() / M[:, 4].sum(), np.corrcoef(M[:, 3], E[:, 1])[0, 1], E[:, 1].sum() / M[:, 3].sum()))
    return r, rt


def textures(repo):
    """{folder/file: bytes on the graphics card} of every picture that a building material names: DXT1 without alpha, DXT5 with it and for normal maps, BC7 for *_Relief and Bldg_Finish, none for Bldg_Parts; IwImportRules.OnPreprocessTexture."""
    from PIL import Image
    with open(os.path.join(repo, "Tools/world/materials/buildings.json"), encoding="utf-8") as f:
        mats = json.load(f)
    with open(os.path.join(repo, "Assets/Iwatsuki/Editor/IwImportRules.cs") if os.path.exists(os.path.join(repo, "Assets/Iwatsuki/Editor/IwImportRules.cs")) else os.path.join(scene.REPO, "Assets/Iwatsuki/Editor/IwImportRules.cs"), encoding="utf-8") as f:
        small = {n: int(size) for size, names in re.findall(r"\{ (\d+), new\[\] \{([^}]*)\}", f.read()) for n in re.findall(r'"(\w+)"', names)}
    files = set(re.findall(r'Assets/[^"]+?\.(?:png|jpg)', json.dumps(mats))); out = {}
    for rel in sorted(files):
        path = os.path.join(repo, rel); folder, name = rel.split("/")[-2:]
        if not os.path.exists(path):
            print("missing:", rel); continue
        with Image.open(path) as im:
            w, h = im.size; alpha = im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info
        top = small.get(folder, 2048 if max(w, h) >= 2048 else 1024); k = min(1.0, top / max(w, h)); raw = folder == "Bldg_Parts"
        per = 4.0 if raw else 1.0 if alpha or folder == "Bldg_Finish" or name.endswith(("_Normal.png", "_Normal.jpg", "_Relief.png")) else 0.5
        out[folder + "/" + name] = w * k * h * k * per * (1 if raw or folder == "Bldg_WTones" else 4 / 3)
    return out


def main():
    if "--textures" in sys.argv:
        x, y = [textures(versions.Version(w).repo) for w in (opt("a", "git:bq-base"), opt("b", ""))]; mb = lambda t: sum(t.values()) / 2 ** 20
        for n in sorted(set(x) | set(y), key=lambda n: -abs(y.get(n, 0) - x.get(n, 0))):
            if abs(y.get(n, 0) - x.get(n, 0)) > 1e5:
                print("%-52s %6.1f -> %6.1f MB" % (n, x.get(n, 0) / 2 ** 20, y.get(n, 0) / 2 ** 20))
        print("pictures of the building materials: %d -> %d, %.1f -> %.1f MB (%+.1f, limit +60)" % (len(x), len(y), mb(x), mb(y), mb(y) - mb(x))); return
    t0 = time.time(); V = views(opt("views", "all")); T = scene.Town(versions.Version("git:bq-base").repo); depth = depth_pictures(V, T); print("[%.0f s] %d views" % (time.time() - t0, len(V)), flush=True)
    if "--calibrate" in sys.argv:
        calibrate(T, V, depth); print("%.0f s" % (time.time() - t0)); return
    a, b = opt("a", "git:bq-base"), opt("b", ""); (ta, _), (tb, _) = table_of(a), table_of(b); rules = RULES[opt("rules", "today")]; A, B = count(ta, V, depth, RULES["today"]), count(tb, V, depth, rules)
    print("a = %s: %d objects, %d triangles;  b = %s: %d objects, %d triangles (%s)" % (a, len(ta["name"]), ta["tris"].sum(), b or "this worktree", len(tb["name"]), tb["tris"].sum(), pc(ta["tris"].sum(), tb["tris"].sum()).strip()))
    for s in dict.fromkeys(v[1] for v in V):
        m = np.array([v[1] == s for v in V]); x, y = [[q[m].sum(1).mean() for q in Q[:3]] for Q in (A, B)]
        print("%-7s %3d views: triangles %8d -> %8d %s   draws %6.0f -> %6.0f %s   shadow %8d -> %8d %s" % (s, m.sum(), x[0], y[0], pc(x[0], y[0]), x[1], y[1], pc(x[1], y[1]), x[2], y[2], pc(x[2], y[2])))
    R = count(the_rest(T), V, depth, {})[0].sum(1); e = np.array([v[1] == "engine" for v in V]); e = e if e.any() else ~e; x, y, z = A[0][e].sum(1), B[0][e].sum(1), R[e]
    print("the whole picture (the rest of the town as at main, %d triangles): %s of triangles in the mean, limit +8 %%; views over +8 %%: %d of %d, worst %s" % (z.mean(), pc((x + z).mean(), (y + z).mean()).strip(), (y + z > 1.08 * (x + z)).sum(), e.sum(), ", ".join("%s %s" % (V[np.nonzero(e)[0][i]][0], pc((x + z)[i], (y + z)[i]).strip()) for i in np.argsort(-(y + z) / (x + z))[:4])))
    for title, get in (("family", None), ("object", "kind")):
        rows = []
        if get is None:
            x, y = by_family(ta, A[0].mean(0)), by_family(tb, B[0].mean(0)); rows = [(f, x[f], y[f]) for f in FAMS]
        else:
            ks = [k for k in ["near", "detail", "fine", "far", "pane", "room", "kit", "decal", "glow", "merged"]]; rows = [(k, A[0].mean(0)[np.array(ta["kind"]) == k].sum(), B[0].mean(0)[np.array(tb["kind"]) == k].sum()) for k in ks]
        print("mean of all views by %s: " % title + "  ".join("%s %.1fk -> %.1fk" % (n, p / 1000, q / 1000) for n, p, q in rows if p or q))
    if "--per-view" in sys.argv or opt("md"):
        rows = [(v[0], v[1], A[0][i].sum(), B[0][i].sum(), A[1][i].sum(), B[1][i].sum(), A[2][i].sum(), B[2][i].sum()) for i, v in enumerate(V)]
        for r in rows if "--per-view" in sys.argv else ():
            print("%-20s %-7s tris %8d %8d %s  draws %5d %5d %s" % (r[0], r[1], r[2], r[3], pc(r[2], r[3]), r[4], r[5], pc(r[4], r[5])))
        if opt("md"):
            with open(opt("md"), "w", encoding="utf-8") as f:
                f.write("| View | Triangles before | after | | Draws before | after | |\n|---|---|---|---|---|---|---|\n" + "".join("| %s | %d | %d | %s | %d | %d | %s |\n" % (r[0], r[2], r[3], pc(r[2], r[3]).strip(), r[4], r[5], pc(r[4], r[5]).strip()) for r in rows))
    n = int(opt("functions", "0"))
    if n:
        w = B[0].mean(0); f, built = collections.Counter(), collections.Counter(); kinds = collections.defaultdict(collections.Counter)
        for i in range(len(w)):
            s = sum(tb["fun"][i].values())
            for k, c in tb["fun"][i].items():
                built[k] += c; f[k] += w[i] * c / s; kinds[k][tb["kind"][i]] += c
        print("%-62s %9s %9s  %s" % ("function (b)", "in a view", "built", "in"))
        for k, c in f.most_common(n):
            print("%-62s %9d %9d  %s" % (k, c, built[k], " ".join("%s %d" % q for q in kinds[k].most_common(3))))
    if "--types" in sys.argv:
        for t, c in sorted(tb["types"].items()):
            print("%-10s %3d houses, per house: near %6d (%s)  detail %6d (%s)" % (t, c["n"], sum(c["near"].values()) / c["n"], " ".join("%s %d" % (k, n / c["n"]) for k, n in c["near"].most_common(8)), sum(c["detail"].values()) / c["n"], " ".join("%s %d" % (k, n / c["n"]) for k, n in c["detail"].most_common(8))))
    if opt("json"):
        with open(opt("json"), "w") as f:
            json.dump({"views": [v[0] for v in V], "a": {"tris": A[0].sum(1).tolist(), "draws": A[1].sum(1).tolist()}, "b": {"tris": B[0].sum(1).tolist(), "draws": B[1].sum(1).tolist()}, "types": tb.get("types"), "atypes": ta.get("types"), "rest": R.tolist()}, f)
    print("%.0f s" % (time.time() - t0))


if __name__ == "__main__":
    main()
