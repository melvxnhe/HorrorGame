"""grass_town.py - the loose grasses of the town as world chunks (family G): Nature_Weeds.fbx and Nature_WeedsVerge.fbx (the latter with the cells Nature_WeedsLow_*). Called by pl_grass.chunks().

Every spot of pl_spots.grass_spots is one plant of its own with its own numbers, so there are no twins. Species follow the place (joints and kerbs: ohishiba, mehishiba, seedlings; wall feet and lots: foxtail,
mehishiba, kazekusa, sedges; ballast and verge: chigaya, susuki, straw) in drifts of about 1.5 m. The detail follows the distance to the ways of the player. Plants stay on their side of fences, lean up
at walls, hang over kerbs, stay outside the gauge of the trains (grass_model.Plant.settle, pl_spots).
Cells of 8 m on the grid of wlib (thin ones joined to 16 m), three meshes each: <chunk>_cXX_ZZ_near / _mid / _away. A cell belongs to one chunk only (the one most of its plants had), so the number of cells stays low.
"""
import math
import os
import random

import numpy as np

import grass_model as M
import pl_common as PC
import pl_spots as SP

CELL, ORIGIN = 8.0, (-200.0, -200.0)
JOINT = {"kerb", "poles", "edge_joint"}
METRES = [9, 24, 70]
THIN = 2600                                                                   # near triangles up to which the four cells of a 16 m square are one
LOW = 0.17                                                                    # a cell with nothing higher than this casts no shadow (Nature_WeedsLow)


# ---------------------------------------------------------------- how close the player comes

def _segments(lines):
    a, b = [], []
    for l in lines:
        p = [(q[0], q[1]) for q in l]
        a += p[:-1]
        b += p[1:]
    return np.array(a, float), np.array(b, float)


def _dist(P, a, b):
    d = b - a
    out = np.full(len(P), 1e9)
    for i in range(len(a)):
        t = np.clip(((P - a[i]) @ d[i]) / max(d[i] @ d[i], 1e-9), 0, 1)
        out = np.minimum(out, np.hypot(*(P - a[i] - t[:, None] * d[i]).T))
    return out


def detail(lay, P):
    """0.24 .. 0.66 for every place: how many leaves are modelled; 0 = farther than 14 m from every road: cards are enough (nobody comes within 6 m)."""
    line = lambda r: [q if isinstance(q, (list, tuple)) else q["pos"] for q in r]
    walk = _dist(P, *_segments([line(lay["walk_route"]), line(lay["walk_route_2"])]))
    road = np.full(len(P), 1e9)
    for r in lay["roads"]:
        w = r["width"] / 2 + sum((r[k] or {}).get("width", 0) for k in ("sidewalk_left", "sidewalk_right")) / 2
        road = np.minimum(road, _dist(P, *_segments([r["polyline"]])) - w)
    lamp = np.full(len(P), 1e9)
    for l in lay["lamps"]:
        lamp = np.minimum(lamp, np.hypot(P[:, 0] - l["pos"][0], P[:, 1] - l["pos"][1]))
    road = np.where((road < 14) & (walk > 5), np.maximum(road, in_sight(lay, P, road)), road)
    q = np.where(road < 3, 0.47, np.where(road < 6, 0.32, np.where(road < 14, 0.24, 0.0)))        # full where he passes within 3 m
    q = np.where((walk < 5) & (road < 4), 0.66, q)
    return np.where((lamp < 5) & (road < 4), np.maximum(q, 0.66), q)


def in_sight(lay, P, near):
    """Metres to the nearest place on a road from which the foot of a plant can be seen; 99 behind walls of 1.3 m and houses: there cards are enough (a third of the loose grass stands in closed gardens)."""
    import grass_lawn as GL
    from scipy.spatial import cKDTree
    road, blocked = GL.sight(lay)
    T = cKDTree(road)
    out = np.full(len(P), 99.0)
    for i in np.nonzero(near < 14)[0]:
        d, j = T.query(P[i], k=48, distance_upper_bound=16.0)
        for a, b in zip(d[::3], j[::3]):                                          # places every 1.5 m on both sides: each third is enough
            if a > 15.9:
                break
            if not blocked(road[b], P[i] + (road[b] - P[i]) * min(0.5, 0.10 / max(a, 0.2))):      # aims 10 cm before the plant: it may stand in the joint of the wall itself
                out[i] = max(0.0, a - 1.5)
                break
    return out


FENCE = (4.1, 5.25)                                                           # metres from the middle of the track: behind the board fence (1.2 m high, 5.3 m from the track)


def boards(lay):
    """(Rail, [(s0, s1)] of the board fence, s of the level crossing)"""
    import nature_verge as NV
    R = NV.Rail(lay)
    return R, [tuple(sorted(R.st(p)[0] for p in f["polyline"])) for f in lay["railway"]["fence"]], R.cross


def hidden(lay, S):
    """True for low plants behind the boards: nobody on the road sees them, passengers of a train pass at speed: cards are enough."""
    R, runs, _ = boards(lay)
    out = []
    for s in S:
        u, t = R.st((s.x, s.y))
        out.append(s.h < 1.0 and FENCE[0] < -t < FENCE[1] and any(a < u < b for a, b in runs))
    return np.array(out)


FACE = 5.12                                                                   # the boards stand 5.18 to 5.27 m from the track: leaves behind them end here


def behind(lay, S):
    """Plants on the track side of the boards keep to that side with every leaf."""
    R, runs, _ = boards(lay)
    n = (float(R.n.x), float(R.n.y))
    wall = (*n, n[0] * float(R.a.x) + n[1] * float(R.a.y) - FACE)
    for s in S:
        u, t = R.st((s.x, s.y))
        if FENCE[0] < -t < 5.22 and any(a < u < b for a, b in runs):
            s.x, s.y = R.xy(u, max(t, -FACE + 0.05))
            s.planes = [wall]


def stand(lay):
    """Tall grasses behind the boards, so that the fence has green over its edge as on main (there horseweed as wide cards): colonies of sorghum and susuki, gaps, nothing within 9 m of the crossing."""
    R, runs, cross = boards(lay)
    r = random.Random("grass:stand")
    out = []
    for a, b in runs:
        u = a + 0.8
        while u < b - 0.8:
            wave = 0.5 + 0.5 * math.sin(u * 0.55 + 1.0) * math.sin(u * 0.21)
            if abs(u - cross) > 9.0 and r.random() < 0.55 + 0.6 * wave:
                x, y = R.xy(u, -r.uniform(4.55, 4.92))
                kind = "susuki" if math.sin(u * 0.33) + r.gauss(0, 0.35) > 0.15 else "sorghum"
                h = (r.uniform(1.85, 2.25) if kind == "susuki" else r.uniform(1.90, 2.30)) * (0.84 + 0.16 * wave)
                out.append(SP.Spot(id=100000 + len(out), x=x, y=y, z=-0.06, h=h, away=None, kind=kind, tall=False, group="belt", chunk="Nature_WeedsVerge", planes=[], free=[0.5] * 8, stems=[]))
            u += r.uniform(0.38, 0.80)
    u = runs[0][0] - 10.0                                                      # beyond both tracks, along the wire fence (5.3 m): seen from the road over the boards, 13 m away
    while u < cross - 9.0:
        wave = 0.5 + 0.5 * math.sin(u * 0.40 + 2.0) * math.sin(u * 0.17 + 0.6)
        if r.random() < 1.5 * wave - 0.25:
            x, y = R.xy(u, r.uniform(5.50, 6.10))
            kind = "susuki" if math.sin(u * 0.27) + r.gauss(0, 0.35) > 0.35 else "sorghum"
            out.append(SP.Spot(id=100000 + len(out), x=x, y=y, z=-0.06, h=r.uniform(1.35, 2.05) * (0.70 + 0.30 * wave), away=None, kind=kind, tall=False, group="far", chunk="Nature_WeedsVerge", planes=[], free=[0.5] * 8, stems=[]))
        u += r.uniform(0.40, 1.00)
    return out


# ---------------------------------------------------------------- which plant

MIX = {                                                                       # old kind -> (species, weight, extra arguments)
    "joint": (("goose", 0.34, {}), ("crab", 0.24, {}), ("runner", 0.20, {}), ("seedling", 0.17, {}), ("dry", 0.05, {})),
    "crab": (("crab", 0.38, {}), ("runner", 0.28, {}), ("kaze", 0.10, {}), ("sedge", 0.10, {}), ("goose", 0.14, {})),
    "foxtail": (("foxtail", 0.82, {}), ("foxtail", 0.08, {"gold": True}), ("kaze", 0.10, {})),
    "dry": (("dry", 0.26, {}), ("foxtail", 0.36, {"dry": 0.25, "ripe": 0.35}), ("crab", 0.38, {"dry": 0.30})),
    "grass": (("chigaya", 0.50, {}), ("kaze", 0.28, {}), ("foxtail", 0.22, {})),
    "weeds": (("foxtail", 0.45, {}), ("kaze", 0.28, {}), ("sedge", 0.27, {})),
    "moss": (("seedling", 0.50, {}), ("crab", 0.14, {}), ("runner", 0.12, {}), ("goose", 0.24, {})),
}


def species(s):
    """(species, height, arguments) of a spot."""
    r = s.rng("species")
    if s.kind in ("susuki", "sorghum"):
        return s.kind, s.h, {}
    joint = s.group in JOINT
    if s.h < 0.06 and s.kind != "moss":
        return "seedling", max(0.03, s.h), {}
    mix = MIX["joint" if joint and s.kind in ("crab", "dry", "foxtail") and s.h < 0.22 else s.kind if s.kind in MIX else "weeds"]
    drift = random.Random("drift:%d:%d:%s" % (math.floor(s.x / 1.5), math.floor(s.y / 1.5), s.kind)).random()
    x = drift if r.random() < 0.55 else r.random()
    for sp, w, kw in mix:
        x -= w
        if x <= 0:
            break
    h = s.h
    if sp in ("crab", "goose"):
        h = min(h, 0.34 if sp == "crab" else 0.30)
    elif sp == "runner":
        h = min(h, 0.12)
    elif sp == "seedling":
        h = min(h, 0.06)
    elif sp in ("kaze", "sedge", "chigaya"):
        h = max(h, 0.16)
    kw = dict(kw)
    if sp == "crab":
        kw["spread"] = min(0.27, 0.07 + 0.75 * h) * r.uniform(0.8, 1.15)
    if sp == "runner":
        kw["length"] = (0.07, 0.15) if joint else (0.11, 0.25)
    return sp, h, kw


# ---------------------------------------------------------------- into the place

def _reach(s):
    f = np.array(s.free or [0.5] * 8)

    def reach(az):
        k = (az / (math.pi / 4)) % 8
        i = k.astype(int) % 8
        t = k - np.floor(k)
        a, b = f[i], f[(i + 1) % 8]
        return np.minimum(np.minimum(0.5, a * (1 - t) + b * t), 1.45 * np.minimum(a, b))
    return reach


def _ground(s):
    def g(x, y):
        return np.array([SP.ground(float(a), float(b), s.z)[0] for a, b in zip(x, y)], float)
    return g


_rail = {"railway", "belt", "verge_lots", "tufts"}


def _clear(P, s):
    if s.group in _rail:
        for q in P:
            for i in range(len(q)):
                q[i, 0], q[i, 1] = SP.clear(float(q[i, 0]), float(q[i, 1]))


def age(s):
    """How green the plant is, 1 .. 0.45: in drifts of two metres and by itself."""
    drift = random.Random("age:%d:%d" % (math.floor(s.x / 2), math.floor(s.y / 2))).random()
    return 1 - 0.45 * (0.55 * drift + 0.45 * s.rng("age").random()) ** 1.8


def grow(s, q):
    """[plants] of a spot at their places (a tall clump has several stems)."""
    sp, h, kw = species(s)
    out = []
    parts = [(0.0, 0.0, h)]
    if s.tall and s.stems and sp != "susuki":
        parts = [(dx, dy, hh) for dx, dy, hh in s.stems][:9]
    for i, (dx, dy, hh) in enumerate(parts):
        rng = s.rng("plant%d" % i)
        P = M.Plant(rng)
        a = sp if i == 0 or rng.random() < 0.6 else rng.choice(("foxtail", "chigaya", "kaze", "foxtail"))
        k = kw if a == sp else {}
        M.SPECIES[a](P, max(0.03, hh), q or 0.3, away=s.away if len(parts) == 1 else None, **k)
        P.age(age(s)).nstem += (s.id + i) * 3
        size = _size(P)
        P.settle(s.x + dx, s.y + dy, s.z, s.planes or (), _reach(s), _ground(s))
        _clear(P.P, s)
        out.append((P, a, size, (s.x + dx, s.y + dy, s.z), i))
    return out


def _size(P):
    A = np.concatenate(P.P)
    return float(A[:, 2].max()), max(0.03, float(np.percentile(np.hypot(A[:, 0], A[:, 1]), 88)) * 1.05)


def fit(soup, s, at):
    """The far cards of a plant obey the same walls."""
    p = M.Plant(random.Random(0))
    p.P = [soup["V"]]
    p.settle(at[0], at[1], at[2], s.planes or (), _reach(s), _ground(s))
    if s.group in _rail:
        _clear(p.P, s)
    return dict(soup, V=p.P[0])


def press(soup, planes):
    """The corners of the wide sprays, which come after settle(), obey the walls too."""
    V = soup["V"]
    for nx, ny, d in planes or ():
        k = np.maximum(0.0, d + 0.010 - (V[:, 0] * nx + V[:, 1] * ny))
        V[:, 0] += nx * k
        V[:, 1] += ny * k
    return soup


# ---------------------------------------------------------------- light and mesh

def light(soup, voxel=0.03):
    """Vertex colour R from the leaves of the whole cell."""
    V, F, UV = soup["V"], soup["F"], soup["UV"]
    T = V[F]
    area = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / 2
    area = area * np.where(UV[F][:, :, 0].min(1) >= 1.0, 1.0, 0.24)                # a card is a quarter leaf, three quarters air
    big = area > 0.35 * voxel ** 2
    q, a = [T.mean(1)], [np.where(big, area * 0.25, area)]
    for w in ((0.66, 0.17, 0.17), (0.17, 0.66, 0.17), (0.17, 0.17, 0.66)):
        q.append(np.einsum("ijk,j->ik", T[big], np.array(w)))
        a.append(area[big] * 0.25)
    sky = M.sky_light(np.concatenate(q), np.concatenate(a), V, voxel)
    return np.clip((sky - 0.05) / 0.90, 0, 1) ** 1.25


def mesh(name, s, mat):
    """Arrays -> Blender object: UV, corner normals, byte colours; rounded so that the FBX packs well."""
    import bpy
    import nature_lib as NL
    F = s["F"].astype(np.int32)
    V = np.round(s["V"] * 5000) / 5000
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", V.astype(np.float32).ravel())
    me.loops.add(F.size)
    me.loops.foreach_set("vertex_index", F.ravel())
    me.polygons.add(len(F))
    me.polygons.foreach_set("loop_start", np.arange(0, F.size, 3, dtype=np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    me.update(calc_edges=True)
    k = F.ravel()
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", (np.round(s["UV"][k] * 8192) / 8192).astype(np.float32).ravel())
    N = np.round(s["N"] * 64) / 64
    me.normals_split_custom_set(M._unit(N)[k].astype(np.float32))
    me.color_attributes.new("Col", "BYTE_COLOR", "CORNER").data.foreach_set("color_srgb", np.clip(s["C"], 0, 1)[k].astype(np.float32).ravel())
    me.materials.append(NL.material(mat))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


# ---------------------------------------------------------------- all

class Packed:
    """While it is open, the FBX exporter writes rounded normals, colours, UVs and places: they come out of Blender with noise in the last digits, which zlib cannot pack (65 MB became 56)."""
    STEP = {b"Normals": 100.0, b"Colors": 255.0, b"UV": 8192.0, b"Vertices": 5000.0}

    def __enter__(self):
        from io_scene_fbx import export_fbx_bin as X
        self.X, self.old = X, X.elem_data_single_float64_array

        def f(elem, name, data):
            k = self.STEP.get(name)
            return self.old(elem, name, data if k is None else np.round(np.asarray(data, np.float64) * k) / k)
        X.elem_data_single_float64_array = f

    def __exit__(self, *a):
        self.X.elem_data_single_float64_array = self.old


def cells_of(S):
    by = {}
    for s in S:
        by.setdefault((math.floor((s.x - ORIGIN[0]) / CELL), math.floor((s.y - ORIGIN[1]) / CELL)), []).append(s)
    return by


def chunk_name(L):
    low = max(species(s)[1] for s in L) <= LOW
    n = {}
    for s in L:
        n[s.chunk] = n.get(s.chunk, 0) + 1
    big = max(sorted(n), key=lambda k: n[k])
    return "Nature_WeedsLow" if low else "Nature_WeedsVerge" if big != "Nature_Weeds" else big


def build_cell(G, L, qs):
    """(near, mid, away) of one cell."""
    rects = M.rects(G.cells())
    near, mid, far = [], [], []
    for s, q in zip(L, qs):
        old = age(s)
        for P, sp, size, at, i in grow(s, q):
            away = s.away if i == 0 else None
            r = s.rng("mid%d" % i)
            if sp == "crab" and s.group not in JOINT and size[1] > 0.10:           # its lying stems: a mat under the leaves, the same near and far
                k = r.uniform(1.5, 2.0) * size[1] / 0.45
                m = fit(G.floor_mat(G.MATS[r.random() < 0.70], 0.0, 0.0, r.uniform(-0.004, 0.002), k, r.uniform(0, 6.3), r, s.id, dome=0.018 * k, dry=old), s, at)
                near.append(m)
                mid.append(m)
            mid.append(fit(G.far_cards(sp, *size, r, 1, away, old, branch=s.id + i), s, at))
            near.append(press(P.soup(rects, wind=lambda X, fx, z=at[2]: np.clip((X[..., 2] - z) / 0.45, 0, 1) ** 1.3 * fx), s.planes) if q else mid[-1])
            far.append(fit(G.far_cards(sp, size[0], size[1] * 1.15, r, 2, away, old, branch=s.id + i), s, at))
    out = []
    for lod, parts in enumerate((near, mid, far)):
        a = G.join(parts)
        a["C"] = a["C"].copy()
        a["C"][:, 0] = light(a, 0.03 if lod == 0 else 0.05)
        out.append(a)
    return out


def chunks(G, lay, only=None, verbose=True):
    import wlib
    S = SP.grass_spots(lay)
    Q = np.where(hidden(lay, S), 0.0, detail(lay, np.array([(s.x, s.y) for s in S])))
    S2 = stand(lay)
    behind(lay, S + S2)
    S, Q = S + S2, np.concatenate([Q, [0.42 if s.group == "belt" else 0.0 for s in S2]])
    q_of = {s.id: float(q) for s, q in zip(S, Q)}
    by = cells_of(S)
    files = {"Nature_Weeds": [], "Nature_WeedsVerge": []}
    out, worst = {}, [0, 0, 0]
    wlib.reset_scene()
    count = {k: [0, 0, 0, 0] for k in files}
    built = {}
    for key in sorted(by):
        L = by[key]
        built.setdefault((chunk_name(L), key[0] // 2, key[1] // 2), []).append((key, build_cell(G, L, [q_of[s.id] for s in L])))
    parts = []                                                                  # four thin cells of one 16 m square become one: every mesh costs the scene file and a draw
    for (name, _, _), q in sorted(built.items()):
        if len(q) > 1 and sum(len(lv[0]["F"]) for _, lv in q) <= THIN:
            q = [(q[0][0], [G.join([lv[i] for _, lv in q]) for i in range(3)])]
        parts += [(key, name, lv) for key, lv in q]
    for key, name, lv in sorted(parts, key=lambda p: p[:2]):
        file = "Nature_Weeds" if name == "Nature_Weeds" else "Nature_WeedsVerge"
        for i, (a, suffix) in enumerate(zip(lv, ("near", "mid", "away"))):
            files[file].append(mesh("%s_c%02d_%02d_%s" % (name, key[0], key[1], suffix), a, G.GRASS))
            count[file][i] += len(a["F"])
            worst[i] = max(worst[i], len(a["F"]))
        count[file][3] += 1
    for f, obs in files.items():
        with Packed():
            path = wlib.export_fbx(os.path.join(wlib.WORLD_DIR, f + ".fbx"), obs)
        n = count[f]
        out[f] = {"tris": n[0], "lod_tris": n[:3], "lod_metres": METRES, "cells": n[3], "fbx": os.path.relpath(path, PC.REPO)}
        print("%-20s %d cells, triangles %d / %d / %d, %.1f MB" % (f, n[3], n[0], n[1], n[2], os.path.getsize(path) / 1e6), flush=True)
    print("largest cell %d / %d / %d" % tuple(worst))
    return out
