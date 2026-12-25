#!/usr/bin/env python3
"""world.py - pictures of the real town with the same materials and light as studio.py: chunks, kit props, plants and lamps round the camera. README.md.

    /home/user/bpyvenv/bin/python Tools/world/studio/world.py --view "79,-12.5,38,4" --lights evening --out <folder>          x, z, heading, pitch (down +) [, fov]
    ... --views Design/FullReview/graphics/views/ground_evening.json --only gr_vending --lights evening,night --out <folder>"""
import argparse
import fnmatch
import json
import math
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy                                                              # noqa: E402
import numpy as np                                                      # noqa: E402
from mathutils import Matrix                                            # noqa: E402
from mathutils.bvhtree import BVHTree                                   # noqa: E402

import gamelight as L                                                   # noqa: E402
import gamemat                                                          # noqa: E402
import rigs                                                             # noqa: E402
import scene as S                                                       # noqa: E402
import studio                                                           # noqa: E402

NO_COLLIDER = ("wire", "cable", "leaves", "leaf", "foliage", "canopy", "decal", "marking", "weed", "trees", "detail")      # IwWorldConfig.NoColliderTokens
PROBE_LIT = ("Streets_Wires", "Streets_Railway_Wires", "Nature_MoundTrees", "Nature_Weeds")                                # IwWorldBuilder.LightmapScale.cs
SOURCES = (("IW_Bldg_ShopGlassLit", "shop"), ("IW_Bldg_StoreGlass", "store"), ("IW_Bldg_CivicGlassLit", "civic"), ("IW_Bldg_SignBandLit", "sign"), ("IW_Sign_Store", "sign"), ("IW_Vend_Front_", "vending"),
           ("IW_Bldg_PorchLamp", "porch"), ("IW_Fill_LampGlass", "porch"), ("IW_Fill_BoothLight", "booth"))
PORCH_ROADS = ("lane_mound", "p6_cross", "lane_a", "lane_b", "rail_road")
LOD_ROWS = [("Streets_Poles", (16, 45, 90)), ("Streets_Lamps", (16, 45, 90)), ("Streets_Walls", (12, 35, 80)), ("Streets_Roads", (10, 28, 70)), ("Streets_Edges", (10, 28, 70)), ("", (14, 40, 90))]   # IwWorldBuilder.Lods.cs
PINNED = ((73.46, 102.73), (269.61, -28.54))
NEAR, KEEP = 60.0, 45.0                                                  # metres: full pictures on the surfaces; everything round the camera, also behind it (shadows)


def u(v):
    """Blender <-> Unity axes."""
    return np.array((v[0], v[2], v[1]), float)


class Item:
    """One thing of the town: parts of a model at a place."""
    __slots__ = ("id", "parts", "matrix", "swaps", "lit", "lo", "hi", "size", "probe", "far", "eve", "body")

    def __init__(self, id_, parts, matrix, swaps, lit, far=False, facing=180.0, collider=None):
        self.id, self.parts, self.matrix, self.swaps, self.lit, self.probe, self.far = id_, parts, matrix, swaps, lit, {}, far
        self.eve = {}                                                      # door lamps, phone boxes: what glows at dusk already
        self.lo, self.hi = S.bounds(parts, matrix)
        self.size = float(np.linalg.norm(self.hi - self.lo))
        self.body = studio.body_of(parts, matrix, facing, collider) if lit == "probe" else None

    def gap(self, p):
        """Metres from p (Blender axes) to the box."""
        return float(np.linalg.norm(np.maximum(np.maximum(self.lo - p, p - self.hi), 0)))


class Town:
    def __init__(self, root):
        t = time.time()
        self.root, self.lib, self.cfg = root, S.Library(root), L.Config(root)
        self.layout = json.load(open(os.path.join(root, "Assets/Iwatsuki/Layout/iwatsuki_layout.json"), encoding="utf-8"))
        self.items = []
        wd = os.path.join(root, "Assets/Iwatsuki/Art/World")
        for f in sorted(os.listdir(wd)):
            if f.endswith(".fbx"):
                things = {}                                                # the levels of one thing (X_LOD0, X_LOD1 ...) are one item; X_COL is never drawn
                for p in self.lib.load(os.path.join(wd, f)):
                    if not p.name.endswith("_COL"):
                        things.setdefault(re.sub(r"_LOD\d$", "", p.name), []).append(p)
                for name, ps in things.items():
                    ps.sort(key=lambda p: p.lod or 0)
                    self.items.append(Item(name, ps, Matrix(), None, "probe" if name.startswith(PROBE_LIT) else "map", "Backdrop" in f))
        self.chunks = self.items
        self.lod0 = self.cfg.num(self.cfg.src, "KitLod0ScreenHeight", 0.11)
        self.cull = self.cfg.num(self.cfg.src, "KitLodCullScreenHeight", 0.012)
        self.at, self.glows, self.tris = None, {}, {}
        f = os.path.join(root, "Assets/Iwatsuki/Editor/IwWorldBuilder.Lods.cs")
        rows = re.findall(r'new LodRow \{ name = "(\w*)", to = new\[\] \{ ([^}]+) \}', open(f, encoding="utf-8").read()) if os.path.exists(f) else []
        self.lod_rows = [(n, [float(q.strip().rstrip("f")) for q in t.split(",")]) for n, t in rows] or LOD_ROWS
        print("town: %d meshes of the chunks, %.1f s" % (len(self.chunks), time.time() - t), flush=True)

    def go(self, x, z):
        """Walls for rays, props, plants round this place."""
        if self.at is not None and math.hypot(x - self.at[0], z - self.at[1]) < 12:
            return
        self.at, self.glows = (x, z), {}
        v, f, n = [], [], 0
        for it in self.chunks:
            if any(q in it.id.lower() for q in NO_COLLIDER) or it.gap(np.array([x, z, 1.0])) > 75:
                continue
            if it.id not in self.tris:
                me = it.parts[0].mesh
                me.calc_loop_triangles()
                t = np.empty(len(me.loop_triangles) * 3, np.int32)
                me.loop_triangles.foreach_get("vertices", t)
                co = np.empty(len(me.vertices) * 3, np.float32)
                me.vertices.foreach_get("co", co)
                m = np.array(it.parts[0].matrix)
                self.tris[it.id] = (co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3], t.reshape(-1, 3))
            co, t = self.tris[it.id]
            near = np.abs(co[:, :2] - (x, z)).max(1) < 80
            t = t[near[t].any(1)]
            if len(t):
                used, inv = np.unique(t, return_inverse=True)
                v.append(co[used])
                f.append(inv.reshape(-1, 3) + n)
                n += len(used)
        self.bvh = BVHTree.FromPolygons(np.concatenate(v).tolist(), np.concatenate(f).tolist(), all_triangles=True)
        self.props = self.kit(x, z)
        self.items = self.chunks + self.props

    def ray(self, p, d, dist):
        """Unity axes. (distance, normal) of the first wall, or None."""
        loc, nor, _, t = self.bvh.ray_cast((p[0], p[2], p[1]), (d[0], d[2], d[1]), dist)
        return None if loc is None else (t, np.array((nor[0], nor[2], nor[1])))

    def ground(self, x, z, y=0.0):
        """IwWorldBuilder.SnapY."""
        if y > 0.5:
            return y
        top, best = y + 0.26, None
        while top > y - 0.16:
            h = self.ray((x, top, z), (0, -1, 0), top - y + 0.17)
            if h is None:
                break
            if h[1][1] > 0.5:
                best = top - h[0]
                break
            top -= h[0] + 1e-3
        return y if best is None else best

    # ---- props and plants
    def kit(self, x0, z0, reach=130.0):
        out = []
        kd = "Assets/Iwatsuki/Art/Kit"
        names = {f[:-4] for f in os.listdir(os.path.join(self.root, kd)) if f.endswith(".fbx")}
        f = os.path.join(self.root, kd, "Prop_Instances.json")
        inst = json.load(open(f, encoding="utf-8")).get("instances", {}) if os.path.exists(f) else {}

        def find(name, variant):
            if name in names:
                return name
            v = sorted(n for n in names if n.startswith(name + "_"))
            return v[abs(variant) % len(v)] if v else None
        for p in self.layout["props"]:
            o = inst.get(p["id"]) or {}
            k = os.path.basename(o["fbx"])[:-4] if o.get("fbx") and os.path.basename(o["fbx"])[:-4] in names else find(p["kit"], int(p.get("variant", 0)))
            if k is None:
                continue
            x, y, z = p["pos"]
            if math.hypot(x - x0, z - z0) < reach:
                fc = float(p.get("facing", 0.0))
                out.append(Item(p["id"], self.lib.load(os.path.join(kd, k + ".fbx")), S.placed((x, self.ground(x, z, y), z), fc), dict(o.get("materials") or {}), "probe", facing=fc, collider=self.lib.collider(k)))
        f = os.path.join(self.root, "Tools/world/materials/nature_baked_ids.json")
        nat = json.load(open(f, encoding="utf-8")) if os.path.exists(f) else {}
        baked, k2k, kit = set(nat.get("baked_ids", [])), nat.get("kind_to_kit", {}), nat.get("kit", {})
        for v in self.layout["vegetation"]:
            sp = k2k.get(v["kind"]) or {}
            x, z = v["pos"]
            if v["id"] in baked or not sp.get("pieces") or math.hypot(x - x0, z - z0) > reach:
                continue
            piece = sp["pieces"][int(v.get("variant", 0)) % len(sp["pieces"])]
            if piece not in names:
                continue
            parts = self.lib.load(os.path.join(kd, piece + ".fbx"))
            mh = (kit.get(piece) or {}).get("model_height") or float(S.bounds(parts)[1][2])
            s = v["height"] / mh if v.get("height", 0) > 0 else 1.0
            if sp.get("scale_clamp"):
                s = min(max(s, sp["scale_clamp"][0]), sp["scale_clamp"][1])
            fc = float(v.get("facing", 0.0))
            out.append(Item(v["id"], parts, S.placed((x, self.ground(x, z), z), fc, scale=s), None, "probe", facing=fc))
        return out

    def shown(self, it, eye, fov):
        """Parts of the LOD that the game shows at this distance (IwWorldBuilder.SetKitLods)."""
        lods = sorted({p.lod for p in it.parts if p.lod is not None})
        if len(lods) < 2:
            return it.parts
        if it.lit == "map":                                                # IwWorldBuilder.Lods.cs: metres from the edge of the thing, seen from above
            e = (it.hi - it.lo)[:2] / 2
            d = float(np.linalg.norm((it.lo + it.hi) / 2 - eye)) - float(np.linalg.norm(e))
            row = next(r for n, r in self.lod_rows if it.id.startswith(n))
            return [p for p in it.parts if p.lod == lods[min(sum(d > q for q in row), len(lods) - 1)]]
        d = max(float(np.linalg.norm((it.lo + it.hi) / 2 - eye)), 0.3)
        h = float(max(it.hi - it.lo)) / (2 * d * math.tan(math.radians(fov / 2)))
        for i, l in enumerate(lods):
            t = i / (len(lods) - 1)
            if h >= (self.cull if i == len(lods) - 1 else self.lod0 + (2 * self.cull - self.lod0) * t):
                return [p for p in it.parts if p.lod is None or p.lod == l]
        return []

    # ---- lights that the builder takes from glowing faces (IwWorldBuilder.LightSources.cs)
    def sources(self, time_, shaders):
        """Lamps of shop windows, signs, drinks machines, doors and phone boxes; swaps of door lamps that burn in the evening; their glowing skins."""
        if time_ in self.glows:
            return self.glows[time_]
        ts = self.cfg.sets[time_]
        out, skins = [], []
        if not ts["lamps"]:
            self.glows[time_] = (out, skins)
            return self.glows[time_]
        c0, c1 = np.array(self.layout["meta"]["core_polygon"]).min(0), np.array(self.layout["meta"]["core_polygon"]).max(0)
        panels, doors, booths, vend = [], [], [], []
        for it in self.items:
            for p in it.parts:
                if p.lod not in (None, 0):
                    continue
                for si, slot in enumerate(p.slots):
                    s = (it.swaps or {}).get(slot, slot)
                    kind = next((k for m, k in SOURCES if s.startswith(m)), None)
                    if kind is None:
                        continue
                    name, e = shaders.reg.spec(s, time_)
                    if kind not in ("porch", "booth") and not (e and e.get("emits")):
                        continue
                    for g in self.join(p, it, si, kind in ("porch", "booth")):
                        g.update(kind=kind, item=it, slot=slot, mat=s, entry=e)
                        (doors if kind == "porch" else booths if kind == "booth" else vend if kind == "vending" else panels).append(g)
        panels += self.join_row(vend)
        scale = dict(sign=(0.9 * ts["scale"]["signLight"], 40, 1.2, 9), vending=(1.7 * ts["scale"]["vendingLight"], 16, 1.2, 8), civic=(1.8 * ts["scale"]["shopLight"], 20, 2.6, 14),
                     store=(1.5 * ts["scale"]["shopLight"], 26, 1.7, 14), shop=(1.3 * ts["scale"]["shopLight"], 26, 1.7, 14))
        for g in panels:
            n = np.array([g["n"][0], 0.0, g["n"][2]])
            c = (g["lo"] + g["hi"]) / 2
            if n @ n < 0.25 or not (c0[0] - 30 < c[0] < c1[0] + 30 and c0[1] - 30 < c[2] < c1[1] + 30):
                continue
            col, luma = self.emission(g, shaders)
            if luma < 0.02:
                continue
            n = n / np.linalg.norm(n)
            r = np.cross((0, 1, 0), n)
            v = g["tri"].reshape(-1, 3)
            x, y, d = (v - c) @ r, v[:, 1], max(float(((v - c) @ n).max()), g.get("front", -1e9))
            w, h = float(np.ptp(x)), float(np.ptp(y))
            if w * h < 0.12:
                continue
            k, tilt, mh, rng = scale[g["kind"]]
            hh, y0, y1, a = min(h, mh), float(y.min()), float(y.max()), math.radians(tilt)
            mid = c + r * (float(x.min() + x.max()) / 2) + n * (d + 0.08 + 0.5 * hh * math.sin(a))
            mid[1] = (y0 + y1) / 2 if g["kind"] == "sign" else min(y0 + 0.05 + hh / 2, (y0 + y1) / 2 + (h - hh) / 2)
            st = k * min(max(math.sqrt(luma / 0.45), 0.6), 1.25)
            out.append(L.Lamp("area", mid, col, st, rng, n * math.cos(a) - np.array([0, math.sin(a), 0]), wh=(max(0.3, w - 0.1), max(0.15, hh - 0.05)), name="src_" + g["kind"]))
            if g["kind"] == "vending":
                out.append(L.Lamp("point", mid + n * 0.45 + np.array([0, 0.1, 0]), col, st * 0.5, 4.5, size=0.1, name="src_vending_fill"))
        key = lambda c: "%d_%d" % (round(c[0] * 2), round(c[2] * 2))
        for g in doors + booths:
            g["c"] = (g["lo"] + g["hi"]) / 2
        eve = self.evening_doors(doors, key)
        for g in doors:
            if time_ == "evening" and id(g) not in eve:
                continue
            if time_ == "evening":
                (g["item"].eve.__setitem__(g["slot"], g["mat"] + "_Night") if g["item"].lit == "probe" and g["item"].swaps is not None else skins.append(g))
            cold = L.hash01("door" + key(g["c"])) < 0.1
            pos = self.in_front(g)
            rng = 4.5
            if ts["night"]:
                for p in self.layout["props"]:
                    if p["kit"] in ("Prop_KeiCar", "Prop_Minivan"):
                        rng = min(rng, max(2.4, math.hypot(p["pos"][0] - pos[0], p["pos"][2] - pos[2]) - 0.6))
            out.append(L.Lamp("point", pos, (0.86, 0.93, 1.0) if cold else (1.0, 0.62, 0.36), 2.0 * ts["scale"]["porchLight"] * (0.85 + 0.3 * L.hash01("p" + key(g["c"]))), rng, size=0.08, name="src_door"))
        for g in booths:
            out.append(L.Lamp("point", g["c"] - np.array([0, 0.25, 0]), (0.86, 0.95, 0.92), 2.0 * ts["scale"]["boothLight"], 6.0, size=0.1, name="src_booth"))
            if time_ == "evening" and g["item"].swaps is not None:
                for q in g["item"].parts:
                    for s in q.slots:
                        if s and s.startswith("IW_Fill_Booth") and s + "_Night" in shaders.reg.reg:
                            g["item"].eve[s] = s + "_Night"
        self.glows[time_] = (out, skins)
        return self.glows[time_]

    def join(self, part, it, si, lamp):
        """Triangles of one slot, joined where they lie side by side (panels: in one plane)."""
        me = part.mesh
        me.calc_loop_triangles()
        nt = len(me.loop_triangles)
        a = lambda attr, k, t: (lambda b: (me.loop_triangles.foreach_get(attr, b), b)[1])(np.empty(nt * k, t))
        pick = a("material_index", 1, np.int32) == si
        if not pick.any():
            return []
        vi, li = a("vertices", 3, np.int32).reshape(nt, 3)[pick], a("loops", 3, np.int32).reshape(nt, 3)[pick]
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", co)
        m = np.array(it.matrix @ part.matrix)
        co = (co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])[:, [0, 2, 1]]
        tri = co[vi]
        uv = np.zeros((len(me.loops), 2), np.float32)
        if me.uv_layers:
            b = uv.ravel().copy()
            me.uv_layers[0].uv.foreach_get("vector", b)
            uv = b.reshape(-1, 2)
        uvs = uv[li]
        cr = np.cross(tri[:, 2] - tri[:, 0], tri[:, 1] - tri[:, 0])            # Unity axes are left-handed
        ar = np.linalg.norm(cr, axis=1) / 2
        nr = cr / np.maximum(ar[:, None] * 2, 1e-12)
        lo, hi = tri.min(1), tri.max(1)
        n, gap = len(tri), 0.35 if lamp else 0.45
        root = list(range(n))

        def find(i):
            while root[i] != i:
                root[i] = root[root[i]]
                i = root[i]
            return i
        order = np.argsort(lo[:, 0], kind="stable")
        for q in range(n):
            i = order[q]
            js = order[q + 1:]
            js = js[: np.searchsorted(lo[js, 0], hi[i, 0] + gap, "right")]
            ok = ((lo[js] <= hi[i] + gap) & (hi[js] >= lo[i] - gap)).all(1)
            if not lamp:
                ok &= (nr[js] @ nr[i] >= 0.97) & (np.abs(((lo[js] + hi[js]) / 2 - (lo[i] + hi[i]) / 2) @ nr[i]) <= 0.35)
            for j in js[ok]:
                root[find(i)] = find(j)
        ids = np.array([find(i) for i in range(n)])
        out = []
        for r in np.unique(ids):
            k = ids == r
            nn = (nr[k] * ar[k][:, None]).sum(0)
            out.append(dict(tri=tri[k], uv=uvs[k], area=float(ar[k].sum()), n=nn / max(np.linalg.norm(nn), 1e-9), lo=lo[k].min(0), hi=hi[k].max(0)))
        return out

    @staticmethod
    def join_row(v):
        """Drinks machines side by side are one glowing wall."""
        far = lambda g, c: float((np.maximum(np.maximum(g["lo"] - c, c - g["hi"]), 0) ** 2).sum())
        rows = []
        for g in sorted(v, key=lambda q: ((q["lo"][0] + q["hi"][0]), (q["lo"][2] + q["hi"][2]))):
            c = (g["lo"] + g["hi"]) / 2
            row = next((r for r in rows if r["n"] @ g["n"] > 0.95 and far(r, c) < 1.69), None)
            if row is None:
                rows.append(dict(g))
                continue
            row.update(tri=np.concatenate([row["tri"], g["tri"]]), uv=np.concatenate([row["uv"], g["uv"]]), area=row["area"] + g["area"], lo=np.minimum(row["lo"], g["lo"]), hi=np.maximum(row["hi"], g["hi"]))
        keep = [r for r in rows if not any(o is not r and o["area"] > r["area"] and far(o, (r["lo"] + r["hi"]) / 2) < 0.25 for o in rows)]
        for r in rows:
            if not any(r is k for k in keep):
                c = (r["lo"] + r["hi"]) / 2
                k = min(keep, key=lambda o: far(o, c))
                k["front"] = max(k.get("front", -1e9), float(((r["tri"].reshape(-1, 3) - (k["lo"] + k["hi"]) / 2) @ k["n"]).max()))
        return keep

    def emission(self, g, shaders):
        """(hue, luma) of a glowing panel."""
        e = g["entry"]
        c = np.asarray((e.get("emission") or [1, 1, 1])[:3], float)
        tex = e.get("emissionTex")
        if tex:
            from PIL import Image
            key = ("em", tex)
            if key not in shaders.tex.memo:
                with Image.open(os.path.join(self.root, tex)) as im:
                    shaders.tex.memo[key] = np.asarray(im.convert("RGB").resize((min(im.width, 512), min(im.height, 512)), Image.BOX), float) / 255
            a = shaders.tex.memo[key]
            h, w = a.shape[:2]
            q = [((i + 0.33) / 7, (j + 0.33) / 7) for i in range(7) for j in range(7 - i)]
            b = np.array([(1 - x - y, x, y) for x, y in q])
            t = np.einsum("ks,nsd->nkd", b, g["uv"]) * np.asarray(e.get("tiling") or [1, 1])
            px = a[np.clip(((1 - np.mod(t[..., 1], 1)) * h).astype(int), 0, h - 1), np.clip((np.mod(t[..., 0], 1) * w).astype(int), 0, w - 1)]
            ar = np.linalg.norm(np.cross(g["tri"][:, 1] - g["tri"][:, 0], g["tri"][:, 2] - g["tri"][:, 0]), axis=1)
            c = c * (px.mean(1) * ar[:, None]).sum(0) / max(ar.sum(), 1e-6)
        m = max(float(c.max()), 1e-4)
        return tuple((c / m) ** 1.5), L.luma(c)

    def evening_doors(self, doors, key):
        on_ = set()
        for road in sorted((r for r in self.layout["roads"] if r["id"] in PORCH_ROADS), key=lambda r: r["id"]):
            pl = np.array([(q[0], q[-1]) for q in road["polyline"]], float)
            pts = [pl[0]]
            for a, b in zip(pl[:-1], pl[1:]):
                n = max(1, int(np.linalg.norm(b - a)))
                pts += [a + (b - a) * (i + 1) / n for i in range(n)]
            pts = np.array(pts)
            row = []
            for g in doors:
                d = np.linalg.norm(pts - g["c"][[0, 2]], axis=1)
                if d.min() < 16:
                    row.append((int(d.argmin()), float(d.min()), g))
            run = 0
            for _, _, g in sorted(row, key=lambda q: q[:2]):
                on = id(g) in on_ or (L.hash01("eve" + key(g["c"])) < 0.5 and run < 2) or g["item"].id == "pr_entrancelight_022"
                run = run + 1 if on else 0
                if on:
                    on_.add(id(g))
        for x, z in PINNED:
            on_ |= {id(g) for g in doors if math.hypot(g["c"][0] - x, g["c"][2] - z) < 1}
        return on_

    def in_front(self, g):
        """A place outside the globe, away from the wall."""
        c, r = g["c"], float(max(g["hi"][0] - g["lo"][0], g["hi"][2] - g["lo"][2])) / 2
        away = np.zeros(3)
        for i in range(16):
            d = np.array([math.sin(i * math.pi / 8), 0, math.cos(i * math.pi / 8)])
            h = self.ray(c + d * (r + 0.03), d, 1.5)
            away += d * (h[0] if h else 1.5)
        ln = float(np.linalg.norm(away))
        away = np.array([0, 0, -1.0]) if ln < 0.7 else away / ln
        return c + away * (r + 0.25) - np.array([0, 0.05, 0])

    # ---- light probe of one thing
    def probe(self, it, rig, lamps):
        rig.lamps = lamps
        near = [o.body for o in self.props if o.body is not None and o.gap((it.lo + it.hi) / 2) < it.size / 2 + 1.2]

        def solid(p):
            """IwWorldBuilder.InSolid: in or against something, or in a gap of less than 1.1 m."""
            if any(b.holds(p) for b in near):
                return True
            def far(d):
                h = self.ray(p, d, 1.1)
                return min([h[0] if h else 1e9] + [b.reach(p, d) for b in near])
            return any(far(d) + far(-d) < 1.1 for d in SLIT) or self.ray(it.body.c * (1, 0, 1) + (0, p[1], 0), *unit((p - it.body.c) * (1, 0, 1))) is not None
        return rig.probe(it.body, self.ray, solid)


def unit(v):
    n = float(np.linalg.norm(v))
    return v / max(n, 1e-9), n


SLIT = [np.array(d) for d in ((1.0, 0, 0), (0, 0, 1.0), (0.707, 0, 0.707), (0.707, 0, -0.707))]


def skin_mesh(groups):
    """Glowing skins of door lamps that burn in the evening (IwWorldBuilder.LightDoors)."""
    v, f = [], []
    for g in groups:
        for t in g["tri"]:
            n = np.cross(t[2] - t[0], t[1] - t[0])
            n = n / max(np.linalg.norm(n), 1e-9)
            i = len(v)
            for q in t:
                d = (q - g["c"]) / max(np.linalg.norm(q - g["c"]), 1e-9) * 0.5 + n * 0.5
                q = q + d / max(np.linalg.norm(d), 1e-9) * 0.004
                v.append((q[0], q[2], q[1]))
            f.append((i, i + 1, i + 2))
    me = bpy.data.meshes.new("aq_doors")
    me.from_pydata(v, [], f)
    me.uv_layers.new(name="UV0")
    me.materials.append(None)
    return me


def views_of(a, town):
    out = []
    for s in a.view or []:
        q = [float(x) for x in s.split(",")]
        town.go(q[0], q[1])
        out.append(dict(name="v_%g_%g_%g" % (q[0], q[1], q[2]), pos=[q[0], town.ground(q[0], q[1]) + 1.6, q[1]], yaw=q[2], pitch=q[3] if len(q) > 3 else 0.0, fov=q[4] if len(q) > 4 else 60.0))
    for f in a.views or []:
        d = json.load(open(f, encoding="utf-8"))
        for v in d if isinstance(d, list) else d.get("views", d.get("shots", [])):
            out.append(dict(v, name=v.get("name") or v["id"], yaw=v.get("yaw", v.get("heading", 0)), pitch=v.get("pitch", 0), fov=v.get("fov", 60)))
    return [v for v in out if not a.only or any(fnmatch.fnmatch(v["name"], q) for q in a.only.split(","))]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--view", action="append", help='"x,z,heading,pitch[,fov]", pitch down is positive (as in the view lists); may be given several times')
    ap.add_argument("--views", action="append", help="list of views (Design/FullReview/graphics/views/*.json)")
    ap.add_argument("--only", default="")
    ap.add_argument("--out", required=True)
    ap.add_argument("--root", default=S.REPO)
    ap.add_argument("--tag", default="")
    ap.add_argument("--lights", default="day,evening,night")
    ap.add_argument("--res", default="1280x720")
    ap.add_argument("--samples", type=int, default=0)
    ap.add_argument("--raw", action="store_true")
    ap.add_argument("--filter", action="store_true")
    ap.add_argument("--reach", type=float, default=NEAR, help="metres with full pictures and lamps; beyond it surfaces get 256-pixel pictures")
    ap.add_argument("--threads", type=int, default=0)
    a = ap.parse_args(argv)
    t0 = time.time()
    if os.nice(0) < 10:
        os.nice(10 - os.nice(0))
    root, res = os.path.abspath(a.root), tuple(int(x) for x in a.res.lower().split("x"))
    out = os.path.join(os.path.abspath(a.out), a.tag) if a.tag else os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    S.reset()
    town = Town(root)
    views = views_of(a, town)
    if not views:
        print("no views: give --view or --views (and a matching --only)")
        return 1
    reg, tex, small = gamemat.Registry(root), gamemat.Textures(root), gamemat.Textures(root, 256)
    sc = bpy.context.scene
    coll = bpy.data.collections.new("aq_town")
    sc.collection.children.link(coll)
    count, all_shaders = 0, []
    kits = {}
    for light in a.lights.split(","):
        rig = rigs.Rig(town.cfg, light, root)
        near, far = gamemat.Shaders(root, rig, reg, tex), gamemat.Shaders(root, rig, reg, small)
        far.groups, far.env = near.groups, near.env
        kits[light] = (rig, near, far, [q for lp in town.layout["lamps"] for q in L.street_lamp(lp, rig.ts)] if rig.ts["lamps"] else [])
        all_shaders += [near, far]
    for v in views:
        for light in a.lights.split(","):
            t1 = time.time()
            rig, near, far, base = kits[light]
            town.go(v["pos"][0], v["pos"][2])
            more, skins = town.sources(light, near)
            doors = skin_mesh(skins) if skins else None
            eye_u = np.asarray(v["pos"], float)
            eye, d = u(eye_u), u(L.from_bearing(v["yaw"], -v["pitch"]))
            fwd = eye + d * 25
            for ob in list(coll.objects):
                bpy.data.objects.remove(ob)
            half = math.atan(math.tan(math.radians(v["fov"] / 2)) * math.hypot(1, res[0] / res[1]))
            n = 0
            for it in town.items:
                gap = it.gap(eye)
                c = (it.lo + it.hi) / 2 - eye
                ang = math.acos(max(-1.0, min(1.0, float(c @ d) / max(float(np.linalg.norm(c)), 1e-6))))
                inside = ang < half + math.atan2(it.size / 2, max(float(np.linalg.norm(c)), 0.1)) + 0.05 or it.size > 80
                if not (inside and gap < (400 if it.lit == "map" else 120) or gap < KEEP):
                    continue
                parts = town.shown(it, eye, v["fov"])
                if not parts:
                    continue
                pr = None
                if it.lit == "probe":
                    pr = it.probe.get(light)
                    if pr is None:
                        pr = town.probe(it, rig, [q for q in base + more if np.linalg.norm(u(q.pos) - (it.lo + it.hi) / 2) < q.range + it.size]) if gap < 70 and inside else rig.open_probe()
                        if inside:
                            it.probe[light] = pr
                sh = near if gap < a.reach else far
                for p in parts:
                    S.add_part(coll, p, it.matrix, sh, it.lit, pr, {**(it.swaps or {}), **it.eve} if light == "evening" else it.swaps)
                    n += 1
            if doors is not None:
                ob = bpy.data.objects.new("aq_doors", doors)
                coll.objects.link(ob)
                ob.material_slots[0].link = "OBJECT"
                ob.material_slots[0].material = near.get("IW_Bldg_PorchLamp_Night", "map")
            rig.lamps = [q for q in base + more if min(np.linalg.norm(u(q.pos) - eye), np.linalg.norm(u(q.pos) - fwd)) < a.reach + 10]
            rig.build(sc)
            S.setup(sc, res, a.samples or {"day": 16, "evening": 32, "night": 32}[light], rig, a.threads)
            S.camera(sc, eye_u, None, v["fov"], v["yaw"], -v["pitch"])
            t2 = time.time()
            pic = S.decode(S.render(sc, os.path.join(out, ".aq_%d.exr" % os.getpid())), rig)
            path = os.path.join(out, "%s.%s" % (v["name"], light))
            names = []
            if a.raw or not a.filter:
                S.save_png(pic, path + ".raw.png")
                names.append(path + ".raw.png")
            if a.filter or not a.raw:
                S.save_png(S.filtered(pic, rig), path + ".game.png")
                names.append(path + ".game.png")
            count += 1
            print("%s  %.1f s%s  (%d meshes, %d lamps, build %.1f s)" % (names[0], time.time() - t1, "  + .game.png" if len(names) > 1 else "", n, len(rig.lamps), t2 - t1), flush=True)
    for s in all_shaders[::2]:
        s.save_groups()
    miss = sorted({m for s in all_shaders for m in s.missing})
    if miss:
        print("NO MATERIAL (magenta in the picture): " + ", ".join(miss))
    if tex.missing:
        print("NO TEXTURE: " + ", ".join(sorted(tex.missing)))
    print("%d pictures in %.0f s, peak memory %.0f MB, root %s" % (count, time.time() - t0, S.peak_mb(), root))
    return 0


if __name__ == "__main__":
    code = main()
    sys.stdout.flush()
    os._exit(code)
