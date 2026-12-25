"""scene.py - the geometry of the house lab (../blender/bldg_lab.py): the committed town from its FBX files, and buildings fresh from the generator.

The town is read from the FBX files the game uses, once per file and machine: every file becomes a folder of plain arrays in the cache, named after the content of the
file, so several worktrees with different files share one cache and nothing goes stale. Layout props and plants are placed as IwWorldBuilder.Kit.cs does it.
All arrays are in Unity's axes (x east, y up, z north), one vertex per triangle corner.
"""
import contextlib
import fcntl
import glob
import hashlib
import importlib
import importlib.util
import json
import math
import os
import random
import re
import subprocess
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
HOME = os.environ.get("BQ_HOME", "/home/user/bq")
CACHE = os.path.join(HOME, "cache")
VTX = np.dtype([("p", "<f4", 3), ("n", "i1", 4), ("t", "<f4", 2), ("c", "u1", 4), ("w", "<f4", 2)])      # position, normal, uv, colour, second uv (light.cpp: Vtx)
CELL = 16.0
FORMAT = "v3"           # goes into every cache name: raise it when the arrays change


def log(*a):
    print("[lab]", *a, file=sys.stderr, flush=True)


@contextlib.contextmanager
def lock(name):
    os.makedirs(CACHE, exist_ok=True)
    with open(os.path.join(CACHE, name + ".lock"), "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield


_SHA = {}


def sha(path):
    """Content of a file as a short name; read once per process."""
    r = _SHA.get(path)
    if r is None:
        with open(path, "rb") as f:
            r = _SHA[path] = hashlib.sha1(f.read()).hexdigest()[:16]
    return r


def once(key, make):
    """Folder CACHE/key, made by make(tmp folder) if it is not there. Safe when several processes ask at the same time."""
    d = os.path.join(CACHE, key)
    if not os.path.isdir(d):
        with lock(key.replace("/", "_")):
            if not os.path.isdir(d):
                tmp = d + ".tmp%d" % os.getpid(); os.makedirs(tmp); make(tmp); os.replace(tmp, d)
    return d


# ------------------------------------------------------------------------------------------------ triangle soups
class Soup:
    """v: VTX[3 n], mat / obj: numbers per triangle into mats / objs."""

    def __init__(self, v, mat, obj, mats, objs):
        self.v, self.mat, self.obj, self.mats, self.objs = v, mat, obj, list(mats), list(objs)

    def __len__(self):
        return len(self.mat)

    def take(self, idx):
        v = self.v.reshape(-1, 3)[idx].reshape(-1)
        return Soup(np.array(v), np.array(self.mat[idx]), np.array(self.obj[idx]), self.mats, self.objs)

    @staticmethod
    def join(parts):
        parts = [p for p in parts if len(p)]
        mats, objs, mi, oi, M, O = [], [], {}, [], [], []
        for p in parts:
            m = np.empty(max(1, len(p.mats)), np.uint16)
            for k, n in enumerate(p.mats):
                if n not in mi:
                    mi[n] = len(mats); mats.append(n)
                m[k] = mi[n]
            M.append(m[p.mat]); O.append(p.obj.astype(np.int32) + len(objs)); objs += p.objs
        if not parts:
            return Soup(np.empty(0, VTX), np.empty(0, np.uint16), np.empty(0, np.int32), [], [])
        return Soup(np.concatenate([p.v for p in parts]), np.concatenate(M), np.concatenate(O), mats, objs)


def clean(n):
    """IwMaterialBuilder.CleanName: without Blender's .001"""
    return re.sub(r"\.\d+$", "", n)


def from_objects(objs, name_of=lambda o: o.name):
    """bpy mesh objects -> Soup (world space, Unity's axes)."""
    parts = []
    for o in objs:
        if o.type != "MESH" or not len(o.data.polygons):
            continue
        me = o.data; me.calc_loop_triangles(); n = len(me.loop_triangles)

        def arr(coll, attr, k, dim, t):
            a = np.empty(k * dim, t); coll.foreach_get(attr, a); return a.reshape(-1, dim) if dim > 1 else a
        co = arr(me.vertices, "co", len(me.vertices), 3, np.float32); li = arr(me.loop_triangles, "loops", n, 3, np.int32).reshape(-1); vi = arr(me.loop_triangles, "vertices", n, 3, np.int32).reshape(-1)
        nor = arr(me.corner_normals, "vector", len(me.loops), 3, np.float32); mw = np.array(o.matrix_basis if o.parent is None else o.matrix_world, np.float64); rot = mw[:3, :3]        # matrix_world is stale until Blender updates
        v = np.zeros(3 * n, VTX); p = co[vi] @ rot.T.astype(np.float32) + mw[:3, 3].astype(np.float32); nr = nor[li] @ np.linalg.inv(rot).astype(np.float32)
        nr /= np.maximum(np.linalg.norm(nr, axis=1, keepdims=True), 1e-12)
        v["p"] = p[:, [0, 2, 1]]; v["n"][:, :3] = np.round(nr[:, [0, 2, 1]] * 127)
        for k, f in ((0, "t"), (2 if len(me.uv_layers) > 2 else 1, "w")):       # of three layers the second is the lightmap's, the third is read by the shader (IwHousePart)
            if len(me.uv_layers) > k:
                v[f] = arr(me.uv_layers[k].data, "uv", len(me.loops), 2, np.float32)[li]
        v["c"] = 255
        if len(me.color_attributes):
            ca = me.color_attributes[0]; c = arr(ca.data, "color_srgb", len(ca.data), 4, np.float32)
            v["c"] = np.round(np.clip(c[li if ca.domain == "CORNER" else vi], 0, 1) * 255)
        mats = [clean(m.name) if m else "IW_None" for m in me.materials] or ["IW_None"]
        mat = arr(me.loop_triangles, "material_index", n, 1, np.int32)
        if np.linalg.det(rot) < 0:
            v = v.reshape(-1, 3)[:, ::-1].reshape(-1)
        parts.append(Soup(v, np.minimum(mat, len(mats) - 1).astype(np.uint16), np.zeros(n, np.int32), mats, [name_of(o)]))
    return Soup.join(parts)


def _bpy():
    import bpy
    return bpy


def wipe():
    bpy = _bpy()
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.meshes):
        bpy.data.meshes.remove(m)


def import_fbx(path):
    bpy = _bpy(); before = set(bpy.data.objects)
    with quiet():
        bpy.ops.import_scene.fbx(filepath=path)
    return [o for o in bpy.data.objects if o not in before]


@contextlib.contextmanager
def quiet():
    """Blender's own lines on the C level stdout."""
    sys.stdout.flush(); old = os.dup(1); nul = os.open(os.devnull, os.O_WRONLY); os.dup2(nul, 1)
    try:
        yield
    finally:
        sys.stdout.flush(); os.dup2(old, 1); os.close(old); os.close(nul)


# ------------------------------------------------------------------------------------------------ the town
def rects(L):
    """Footprint of every building: centre, half size, sine and cosine of its turn (Unity's x, z plane)."""
    B = [b for b in L["buildings"]]
    c = np.array([b["center"] for b in B], np.float64); h = np.array([b["size"] for b in B], np.float64) / 2; a = np.radians([180 - b["facing"] for b in B])
    return [b["id"] for b in B], c, h, np.cos(a), np.sin(a)


def nearest_building(xz, R):
    """Number of the building whose footprint is nearest to each point."""
    ids, c, h, co, si = R; best = np.full(len(xz), 1e9); out = np.zeros(len(xz), np.int32)
    for k in range(len(ids)):
        d = xz - c[k]; x = np.abs(d[:, 0] * co[k] + d[:, 1] * si[k]) - h[k, 0]; y = np.abs(-d[:, 0] * si[k] + d[:, 1] * co[k]) - h[k, 1]
        q = np.hypot(np.maximum(x, 0), np.maximum(y, 0)) + np.minimum(np.maximum(x, y), 0) * 0.01
        m = q < best; best[m] = q[m]; out[m] = k
    return out


def building_of(name):
    """Object name in a Bldg_ chunk -> building id, None for the merged objects of a chunk."""
    return re.sub(r"(_shop_detail|_detail_fine|_detail|_pane)$", "", re.sub(r"_c\d\d_\d\d$", "", clean(name))) if name.startswith("b_") else None


NO_COLLIDER = ("wire", "cable", "leaves", "leaf", "foliage", "canopy", "decal", "marking", "weed", "trees", "detail")      # IwWorldConfig.NoColliderTokens


class Town:
    def __init__(self, repo=REPO):
        self.repo = repo
        with open(os.path.join(repo, "Assets/Iwatsuki/Layout/iwatsuki_layout.json"), encoding="utf-8") as f:
            self.layout = json.load(f)
        self.rects = rects(self.layout); self.ids = self.rects[0]; self.by_id = {b["id"]: b for b in self.layout["buildings"]}
        self.world = os.path.join(repo, "Assets/Iwatsuki/Art/World"); self.kit = os.path.join(repo, "Assets/Iwatsuki/Art/Kit")
        self.chunks = sorted(f[:-4] for f in os.listdir(self.world) if f.endswith(".fbx"))
        self._sha = {}; self._kits = {}; self._cafe = None

    def load(self, path):
        """FBX -> (Soup on disk, extra): extra.cells = [(cell x, cell z, first, last triangle)], extra.bld = building number per triangle or -1."""
        k = self._sha.get(path)
        if k is None:
            k = self._sha[path] = sha(path)
        name = os.path.basename(path)[:-4]; chunk = os.path.dirname(path) == self.world

        def make(d):
            log("cache:", name); wipe(); s = from_objects(import_fbx(path)); wipe()
            c = s.v["p"].reshape(-1, 3, 3).mean(1)[:, [0, 2]]; bld = np.full(len(s), -1, np.int32); cells = []
            if chunk:
                if name.startswith("Bldg_"):
                    num = {n: i for i, n in enumerate(self.ids)}; ob = np.array([num.get(building_of(n) or "", -1) for n in s.objs] or [-1], np.int32); bld = ob[s.obj]
                    m = bld < 0; bld[m] = nearest_building(c[m], self.rects)
                ij = np.floor(c / CELL).astype(np.int64); key = (ij[:, 0] + 4096) * 8192 + ij[:, 1] + 4096; o = np.argsort(key, kind="stable"); s = s.take(o); bld = bld[o]; key = key[o]
                u, first = np.unique(key, return_index=True); last = np.append(first[1:], len(key)); cells = [[int(q // 8192 - 4096), int(q % 8192 - 4096), int(a), int(b)] for q, a, b in zip(u, first, last)]
            np.save(d + "/v.npy", s.v); np.save(d + "/mat.npy", s.mat); np.save(d + "/obj.npy", s.obj); np.save(d + "/bld.npy", bld)
            with open(d + "/info.json", "w") as f:
                json.dump({"mats": s.mats, "objs": s.objs, "cells": cells, "name": name}, f)
        d = once("fbx/%s_%s_%s" % (name, k, FORMAT), make)
        with open(d + "/info.json") as f:
            i = json.load(f)
        s = Soup(np.load(d + "/v.npy", mmap_mode="r"), np.load(d + "/mat.npy"), np.load(d + "/obj.npy"), i["mats"], i["objs"]); s.name = name; s.cells = i["cells"]; s.bld = np.load(d + "/bld.npy")
        return s

    # -------------------------------------------------------------------------------- props and plants
    def places(self):
        """Every layout prop and plant: [id, kit piece, x, y, z, facing, scale, {slot: material}]; the height comes from the ground under it (IwWorldBuilder.SnapY)."""
        src = [os.path.join(self.repo, "Assets/Iwatsuki/Layout/iwatsuki_layout.json"), os.path.join(self.kit, "Prop_Instances.json"), os.path.join(self.repo, "Tools/world/materials/nature_baked_ids.json")]
        ground = [os.path.join(self.world, c + ".fbx") for c in self.chunks if c.startswith(("Streets_Roads", "Streets_Ground", "Streets_Edges", "Nature_Ground", "Nature_Mound", "Nature_Shrine", "Cafe_Outside", "Bldg_"))]
        key = hashlib.sha1(("".join(sha(p) for p in src + ground) + FORMAT).encode()).hexdigest()[:16]

        def make(d):
            log("cache: heights of the props and plants")
            with open(src[1]) as f:
                inst = json.load(f)["instances"]
            with open(src[2]) as f:
                nat = json.load(f)
            kits = sorted(f[:-4] for f in os.listdir(self.kit) if f.endswith(".fbx")); out = []

            def find(name, variant):
                if name in kits:
                    return name
                vs = [k for k in kits if k.startswith(name + "_")]
                return vs[abs(variant) % len(vs)] if vs else None
            for p in self.layout["props"]:
                ov = inst.get(p["id"]) or {}; k = os.path.basename(ov.get("fbx") or "")[:-4]
                k = k if k in kits else find(p["kit"], int(p.get("variant", 0)))
                if k:
                    out.append([p["id"], k, p["pos"][0], p["pos"][1], p["pos"][2], float(p.get("facing", 0)), 1.0, ov.get("materials") or {}])
            baked = set(nat["baked_ids"]); hs = {k: v.get("model_height") for k, v in nat["kit"].items()}
            for v in self.layout["vegetation"]:
                sp = nat["kind_to_kit"].get(v["kind"])
                if v["id"] in baked or not sp:
                    continue
                k = sp["pieces"][int(v.get("variant", 0)) % len(sp["pieces"])]; s = v["height"] / (hs.get(k) or 1.0) if v.get("height", 0) > 0 else 1.0
                if sp.get("scale_clamp"):
                    s = min(max(s, sp["scale_clamp"][0]), sp["scale_clamp"][1])
                if k in kits:
                    out.append([v["id"], k, v["pos"][0], 0.0, v["pos"][1], float(v.get("facing", 0)), s, {}])
            parts = []
            for p in ground:
                s = self.load(p); solid = np.array([not any(t in n.lower() for t in NO_COLLIDER) for n in s.objs] or [False]); q = s.v["p"].reshape(-1, 3, 3); up = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
                m = solid[s.obj] & (np.abs(up[:, 1]) > 0.5 * np.linalg.norm(up, axis=1)) & (q[:, :, 1].min(1) < 8); parts.append(s.take(np.nonzero(m)[0]))
            g = Soup.join(parts); T = Tracer(g, np.zeros(len(g.mats), MAT), np.zeros(1, np.uint8))
            y = np.array([o[3] for o in out]); org = np.array([[o[2], o[3] + 0.26, o[4]] for o in out], np.float32); t, pr, ng = T.hits(org, np.tile(np.array([0, -1, 0], np.float32), (len(out), 1)), 0.42)
            hit = (t >= 0) & (y <= 0.5)
            for o, h, e in zip(out, hit, org[:, 1] - t):
                if h:
                    o[3] = float(e)
            T.close()
            with open(d + "/places.json", "w") as f:
                json.dump(out, f)
        with open(once("places_" + key, make) + "/places.json") as f:
            return json.load(f)

    def kit_soup(self, name):
        s = self._kits.get(name)
        if s is None:
            s = self._kits[name] = self.load(os.path.join(self.kit, name + ".fbx"))
            lod = np.array([int(re.search(r"_LOD(\d)", n).group(1)) if "_LOD" in n else -1 for n in s.objs] or [-1]); s.lod = lod[s.obj]; s.has1 = 1 in lod
        return s

    def place(self, pl, far):
        """One prop or plant in the world; its far version when `far`."""
        id_, kit, x, y, z, facing, sc, swap, roll = (*pl, 0.0)[:9]; s = self.kit_soup(kit); want = 1 if far and s.has1 else 0; t = s.take(np.nonzero((s.lod < 0) | (s.lod == want))[0])
        a = math.radians(180.0 - facing); c, n = math.cos(a), math.sin(a)          # Blender: rot z about up; x' = x c - z n, z' = x n + z c in (east, north)
        p = t.v["p"].copy(); q = t.v["n"].astype(np.float32)
        if roll:            # a chair on a table: turned about its front axis first
            cr, sr = math.cos(math.radians(roll)), math.sin(math.radians(roll))
            for u in (p, q):
                u[:, 0], u[:, 1] = u[:, 0] * cr + u[:, 1] * sr, u[:, 1] * cr - u[:, 0] * sr
        t.v["p"][:, 0] = (p[:, 0] * c - p[:, 2] * n) * sc + x; t.v["p"][:, 1] = p[:, 1] * sc + y; t.v["p"][:, 2] = (p[:, 0] * n + p[:, 2] * c) * sc + z
        t.v["n"][:, 0] = np.clip(np.round(q[:, 0] * c - q[:, 2] * n), -127, 127); t.v["n"][:, 2] = np.clip(np.round(q[:, 0] * n + q[:, 2] * c), -127, 127)
        t.mats = [swap.get(m, m) for m in t.mats]; t.objs = [id_ + "/" + n for n in t.objs]
        return t

    # -------------------------------------------------------------------------------- what the cameras need
    REACH = {"Nature_WeedsVerge": 70, "Nature_Weeds": 60, "Streets_Edges": 80, "Streets_Markings": 140, "Streets_Wires": 170, "Light_Fittings": 120, "Cafe_Props_Bar": 40, "Cafe_Props_Back": 40, "Cafe_Props_Floor": 40,
             "Cafe_Shell": 120, "Streets_Railway": 200, "Nature_Ground": 140, "Streets_Walls": 170, "Streets_Poles": 220, "Streets_Lamps": 170}

    def assemble(self, cams, fresh=None, without=(), near=45.0, plants=True, reach=1.0):
        """Everything the cameras [(x, y, z, yaw, pitch, fov)] can see or get shade from. `fresh` = Soup that replaces the buildings `without`."""
        P = np.array([[c[0], c[2]] for c in cams]); parts = [] if fresh is None else [fresh]; gone = np.zeros(len(self.ids) + 1, bool)
        for i in without:
            gone[self.ids.index(i)] = True
        yaw = np.radians([c[3] for c in cams]); half = np.radians([min(80.0, math.degrees(math.atan(math.tan(math.radians(c[5] / 2)) * 16 / 9)) + abs(c[4]) * 0.7 + 4) for c in cams]); F = np.stack([np.sin(yaw), np.cos(yaw)], 1)

        def wanted(c, r, size):
            """Is a place at c (n x 2) with radius `size` near a camera, or in front of one within r?"""
            out = np.zeros(len(c), bool)
            for k in range(len(P)):
                d = c - P[k]; l = np.hypot(d[:, 0], d[:, 1]); a = np.arccos(np.clip((d @ F[k]) / np.maximum(l, 1e-6), -1, 1)) - np.arcsin(np.clip(size / np.maximum(l, 1e-6), 0, 1))
                out |= (l < near + size) | ((l < r + size) & (a < half[k]))
            return out
        for name in self.chunks:
            s = self.load(os.path.join(self.world, name + ".fbx")); r = self.REACH.get(name, 1e9 if "Backdrop" in name or "Landmarks" in name or name == "Streets_GroundBase" else 330) * reach
            if not s.cells:
                continue
            cc = np.array([[(i + 0.5) * CELL, (j + 0.5) * CELL] for i, j, _, _ in s.cells]); m = wanted(cc, r, 12.0)
            idx = [np.arange(a, b) for (_, _, a, b), q in zip(s.cells, m) if q]
            if not idx:
                continue
            idx = np.concatenate(idx)
            if gone.any() and name.startswith("Bldg_"):
                idx = idx[~gone[s.bld[idx]]]
            parts.append(s.take(idx))
        pl = self.places(); xz = np.array([[p[2], p[4]] for p in pl]); small = np.array([p[1].startswith(("Prop_Can", "Tree_Weeds", "Tree_Grass", "Prop_WheelStop", "Tree_Potted", "Prop_Lock")) for p in pl])
        m = np.where(small, wanted(xz, 45 * reach, 1), wanted(xz, 110 * reach, 3)) if plants else np.zeros(len(pl), bool)
        for i in np.nonzero(m)[0]:
            parts.append(self.place(pl[i], np.hypot(*(P - xz[i]).T).min() > 28))
        for q in self.cafe_things():
            if wanted(np.array([[q[2], q[4]]]), 25 * reach, 1)[0]:
                parts.append(self.place(q, False))
        return Soup.join(parts)

    def cafe_things(self):
        """Chairs, doors, shutters ... of the café (cafe.json "props", "interactables"). Their names begin with the scenes they stand in: "[evening,day]chair_01" (see at_time)."""
        if self._cafe is None:
            self._cafe = []; p = os.path.join(self.repo, "Assets/Game/Content/cafe.json")
            if os.path.exists(p):
                with open(p, encoding="utf-8") as f:
                    d = json.load(f)
                for q in d["props"] + d["interactables"]:
                    for k, r in enumerate([q] if q.get("kit") else q.get("leaves") or []):
                        if r.get("kit") and os.path.exists(os.path.join(self.kit, r["kit"] + ".fbx")):
                            self._cafe.append(["[%s]%s" % (",".join(q.get("scenes", ["day", "evening", "night"])), q["id"] + ("_%d" % k if k else "")), r["kit"], *r["pos"], float(r.get("facing", 0)), 1.0, {}, float(r.get("roll") or 0)])
        return self._cafe


ONLY_OPEN = "Small_Open"      # cafe.json "chunkObjectScenes": not in the closed café
CAFE = {"night": "night_open"}      # state of the café (cafe.json "scenes") at a time of the day; bldg_lab.py --closed: "night"


def at_time(s, time):
    """The soup without what stands there at other times of the day only."""
    time = CAFE.get(time, time); off = np.array([(n[:1] == "[" and time not in n[1:n.index("]")].split(",")) or (time == "night" and n == ONLY_OPEN) for n in s.objs] or [False]); return s.take(np.nonzero(~off[s.obj])[0]) if off.any() else Soup(s.v, s.mat.copy(), s.obj, s.mats, s.objs)


# ------------------------------------------------------------------------------------------------ the generator
class Generator:
    """buildings.py of one folder (today's, an older one, a changed one). Two of them can live in one process: each keeps its own set of modules."""

    def __init__(self, folder=None):
        self.dir = os.path.abspath(folder or os.path.join(REPO, "Tools/world/blender")); self.mods = {}; self.repo = None
        t = time.time()
        with self.active():
            import wlib
            if not os.path.isfile(os.path.join(wlib.REPO, "Assets/Iwatsuki/Layout/iwatsuki_layout.json")):         # a bare folder with scripts: pictures, layout and looks from this repository
                wlib.REPO = REPO; wlib.LAYOUT_PATH = os.path.join(REPO, "Assets/Iwatsuki/Layout/iwatsuki_layout.json"); wlib.WORLD_DIR = os.path.join(REPO, "Assets/Iwatsuki/Art/World")
                wlib.KIT_DIR = os.path.join(REPO, "Assets/Iwatsuki/Art/Kit"); wlib.MAT_DIR = os.path.join(REPO, "Tools/world/materials")
            self.repo = wlib.REPO; self.wlib = wlib; self.B = importlib.import_module("buildings")
            wlib.log = lambda *a: None
        self.materials = self.B.MATERIALS; self.ready = False; self.L = None; self.parts = {}
        log("generator %s (%.1f s)" % (self.dir, time.time() - t))

    @contextlib.contextmanager
    def active(self):
        """Its own modules in sys.modules and its folder first in sys.path, for imports at load time and later ones."""
        old_path = list(sys.path); mine = {f[:-3] for f in os.listdir(self.dir) if f.endswith(".py")} | {f for f in os.listdir(self.dir) if os.path.isdir(os.path.join(self.dir, f))}
        saved = {k: v for k, v in sys.modules.items() if k.split(".")[0] in mine}
        for k in saved:
            del sys.modules[k]
        sys.modules.update(self.mods); sys.path.insert(0, self.dir)
        try:
            yield
        finally:
            self.mods = {k: v for k, v in sys.modules.items() if k.split(".")[0] in mine}
            for k in self.mods:
                del sys.modules[k]
            sys.modules.update(saved); sys.path[:] = old_path

    def _paints(self):
        """write_parts() (the picture of all plain paints) into the cache instead of the repository."""
        f = getattr(self.B, "write_parts", None)
        if f is None:
            return
        g = f.__globals__; old = g.get("REPO"); d = os.path.join(CACHE, "parts", str(os.getpid()) + "_" + hashlib.sha1(self.dir.encode()).hexdigest()[:8]); os.makedirs(d, exist_ok=True)
        try:
            g["REPO"] = d; f()
        finally:
            g["REPO"] = old
        for r, _, fs in os.walk(d):
            for n in fs:
                p = os.path.join(r, n); self.parts[os.path.relpath(p, d)] = p

    def build(self, ids):
        """Buildings `ids` as main() would write them -> Soup. Objects of one building keep its id in their name ("b_x", "b_x_detail", "b_x@decal" ...)."""
        t = time.time(); import bpy
        with self.active(), quiet():
            for o in list(bpy.data.objects):
                bpy.data.objects.remove(o, do_unlink=True)
            fn = getattr(self.B, "build_objects", None); r = None
            if fn is not None:
                r = fn(ids); objs = _flat(r)
            else:
                objs = self._as_main(ids)
            if not self.parts:
                self._paints()
        s = from_objects(objs); wipe(); log("built %d buildings, %d triangles (%.1f s)" % (len(ids), len(s), time.time() - t))
        return s

    # ---- today's single file: what main() does before and after the builders (keep in step with buildings.main)
    def _prepare(self):
        B = self.B
        for at, d in (("SIGN_INDEX", "SIGNS"), ("GOODS_INDEX", "GOODS"), ("STORE_INDEX", "STORE_GOODS"), ("MARKS_INDEX", "MARKS")):
            with open(getattr(B, at), encoding="utf-8") as f:
                getattr(B, d).update(json.load(f))
        L = self.L = self.wlib.load_layout(); C = B.CTX; B.LAYOUT_WALLS.extend(L.get("walls", []))
        C.poles = [(p["pos"][0], p["pos"][1], float(p.get("height", 12.0))) for p in L.get("poles", [])]
        C.cars = [(p["id"], p["kit"], p["pos"][0], p["pos"][2], float(p.get("facing", 0.0))) for p in L.get("props", []) if p["kit"] in B.CAR_DIMS]
        C.lanes = [([tuple(p[:2]) for p in r["polyline"]], r["width"] / 2) for r in L["roads"] if r["kind"] == "lane" and r.get("zone") == "core"]
        B.load_props(L); B.window_rims.set_routes(L["walk_route"], L["walk_route_2"]); B.PLAN.update(B.backdrop_kit.plan(L))

    def _as_main(self, ids):
        import bpy
        B, C = self.B, self.B.CTX
        if not self.ready:
            self._prepare(); self.ready = True
        want = set(ids); out = []; col = bpy.context.scene.collection
        for b in self.L["buildings"]:
            if b["id"] not in want or b["type"] == "cafe":
                continue
            rng = random.Random(B.seed_of(b["id"], b["variant"])); W, D = b["size"]
            if b.get("front") and b["front"].get("wall") in ("block", "block_fence") and B.layout_front_has_wall(b, W, D):
                b["_skip_front"] = True
            mb = B.MB(); core = b["zone"] == "core" or b["type"] in B.BUILDERS and b["type"] in B.LANDMARKS | {"G", "canopy"}
            C.urng = random.Random(B.seed_of(b["id"], b["variant"], "u1")); det = B.MB() if core else None; dec = B.MB() if core else None
            C.det, C.walls, C.dec = det, ([] if core else None), dec; C.xf = (math.radians(180 - b["facing"]), b["center"][0], b["center"][1]); C.home = tuple(b["center"])
            C.bid, C.rooms, C.panes = b["id"], ([] if core else None), ([] if core else None); C.kit = B.MB(); C.rims = B.window_rims.Rims() if core else None; rims = []
            if core:
                B.begin_fill(b); B.BUILDERS.get(b["type"], B.build_house)(mb, b, rng); B.side_wall_marks(mb, b); B.roof_kit(mb, b); B.flush_walls(); B.end_fill(); rims = C.rims.seen(*C.xf)
            else:
                B.build_backdrop(mb, b, rng)
            rooms, panes, kit = C.rooms, C.panes, C.kit; C.det = C.walls = C.dec = C.xf = C.rims = C.rooms = C.panes = C.kit = None
            rot = math.radians(180 - b["facing"]); x, z = b["center"]

            def add(m, name):
                if m is not None and m.F:
                    q = B.MB(); q.append(m, rot=rot); out.append(q.to_object(b["id"] + name, location=(x, z, 0.0), collection=col))
            add(mb, ""); add(det, "_detail"); add(kit, "@roofkit_detail"); add(dec, "@decal")
            if rooms:
                pp = B.MB()
                for q in panes:
                    pp.append(q, rot=rot)
                out.append(pp.to_object(b["id"] + "_pane", location=(x, z, 0.0), collection=col)); out.append(B.room_object(b["id"] + "_shop_detail", rooms, rot, (x, z, 0.0), col))
            if rims:
                out.append(B.window_rims.to_object(bpy, b["id"] + "@glow_decal", rims, B.get_bmat, col))
        return out


def _flat(r):
    """Whatever build_objects() returns (list, dict of lists, tuples ...) -> the mesh objects in it."""
    out, todo, seen = [], [r], set()
    while todo:
        q = todo.pop(0)
        if isinstance(q, dict):
            todo += list(q.values())
        elif isinstance(q, (list, tuple, set)):
            todo += list(q)
        elif getattr(q, "type", None) == "MESH" and q.name not in seen:
            seen.add(q.name); out.append(q)
    return out


# ------------------------------------------------------------------------------------------------ rays (light.cpp)
import ctypes as ct  # noqa: E402

MAT = np.dtype([("albedo", "<f4", 3), ("cutoff", "<f4"), ("tile", "<f4", 2), ("alpha", "<i4"), ("aw", "<i4"), ("ah", "<i4"), ("emit", "<f4", 3)])
LIGHT = np.dtype([("pos", "<f4", 3), ("range", "<f4"), ("dir", "<f4", 3), ("cosO", "<f4"), ("col", "<f4", 3), ("cosI", "<f4"), ("size", "<f4"), ("kind", "<i4"), ("right", "<f4", 3), ("hx", "<f4"), ("up", "<f4", 3), ("hy", "<f4")])
SKY = np.dtype([("dir", "<f4", 3), ("cosA", "<f4"), ("col", "<f4", 3), ("n", "<i4")])
PAR = np.dtype([("ambient", "<f4", 3), ("indirect", "<f4"), ("nEnv", "<i4"), ("nSky", "<i4"), ("nThreads", "<i4"), ("filter", "<i4"), ("texel", "<f4"), ("ao", "<f4"), ("vp", "<f4", 16)])
_LIB = None


def lib():
    """light.cpp as a shared library, compiled once per version and processor."""
    global _LIB
    if _LIB is None:
        src = os.path.join(HERE, "light.cpp")
        with open("/proc/cpuinfo") as f:
            cpu = next((l for l in f if l.startswith("flags")), "")
        key = sha(src) + hashlib.sha1(cpu.encode()).hexdigest()[:6]

        def make(d):
            log("compiling light.cpp"); r = subprocess.run(["g++", "-O3", "-march=native", "-ffast-math", "-shared", "-fPIC", "-std=c++17", src, "-o", d + "/light.so", "-lembree4", "-lpthread"], capture_output=True, text=True)
            if r.returncode:
                raise SystemExit("light.cpp does not compile (apt-get install -y libembree-dev g++):\n" + r.stderr[:2000])
        so = once("lib_" + key, make) + "/light.so"; d = importlib.util.find_spec("bpy")       # embree and tbb are in Blender too, newer than the system's: one process can only hold one of each
        for n in ("libtbb.so*", "libembree4.so*") if d and d.origin else ():
            for f in sorted(glob.glob(os.path.join(os.path.dirname(d.origin), "lib", n)))[:1]:
                ct.CDLL(f, mode=ct.RTLD_GLOBAL)
        _LIB = ct.CDLL(so); _LIB.lab_scene.restype = ct.c_void_p
    return _LIB


def _p(a):
    return a.ctypes.data_as(ct.c_void_p)


class Tracer:
    def __init__(self, soup, mats, alpha, threads=2):
        assert VTX.itemsize == 36 and MAT.itemsize == 48 and LIGHT.itemsize == 88 and SKY.itemsize == 32
        self.keep = (soup.v if soup.v.flags["C_CONTIGUOUS"] else np.ascontiguousarray(soup.v), np.ascontiguousarray(soup.mat.astype(np.uint16)), mats, alpha); self.threads = threads
        self.h = ct.c_void_p(lib().lab_scene(_p(self.keep[0]), ct.c_long(len(soup)), _p(self.keep[1]), _p(mats), len(mats), _p(alpha), ct.c_long(len(alpha)), threads))

    def close(self):
        if self.h:
            lib().lab_free(self.h); self.h = None

    def hits(self, o, d, tmax):
        o = np.ascontiguousarray(o, np.float32); d = np.ascontiguousarray(d, np.float32); n = len(o); tm = np.ascontiguousarray(np.broadcast_to(np.float32(tmax), n).copy()); t = np.empty(n, np.float32); p = np.empty(n, np.int32); g = np.zeros((n, 3), np.float32)
        lib().lab_hits(self.h, ct.c_long(n), _p(o), _p(d), _p(tm), _p(t), _p(p), _p(g)); return t, p, g

    def sun(self, pos, nrm, to, eye):
        H, W = pos.shape[:2]; out = np.empty((H, W), np.float32); lib().lab_sun(self.h, W, H, _p(pos), _p(nrm), _p(np.asarray(to, np.float32)), _p(np.asarray(eye, np.float32)), _p(out), self.threads); return out

    def light(self, pos, nrm, par, lights, skies):
        H, W = pos.shape[:2]; out = np.empty((H, W, 4), np.float32); d = np.empty((H, W, 4), np.float32); par = par.copy(); par["nThreads"] = self.threads
        lib().lab_light(self.h, W, H, _p(pos), _p(nrm), _p(par), _p(lights), len(lights), _p(skies), len(skies), _p(out), _p(d)); return out, d
