#!/usr/bin/env python3
"""What the plants cost, counted without Unity: triangles by level, copies, draw calls, mesh and picture memory at the fixed views of the town, beside those of main.

  /home/user/bpyvenv/bin/python Tools/world/plants/census.py                        all views of the evening, night and day; about 25 seconds, the first time a minute
        --time evening            one time of day          --views "gr_*"     views by name          --ref origin/main    what to compare with ("" = nothing)
        --worst 12                views in the table       --csv out.csv      all views              --pieces             triangles of every piece, by level        --no-views    only meshes and pictures (10 seconds)

Same rules as the scene builder (IwWorldBuilder.PlantLods.cs, Kit.cs SetKitLods, PlantLight.cs), distances and frustum of the walking camera (60 degrees, 16:9), like IwDrawCount.cs, which counts the finished scene:
  - everything in the frustum counts, also what houses hide: the game draws less. Same for both trees, so the comparison holds.
  - triangles are those of one pass. The game draws each visible plant three times (depth, depth-normals, colour); by day the casters within 40 m of the eye once more for each cascade they touch ("sun").
  - draws: material slots; copies of an instanced piece in the same level are one (the best case), a plant with a light volume and everything not instanced is one for each copy and slot.
  - "rest" = houses, streets, props of the town as they lie in the tree: people, cars and trains are not in it. PLAN.md: draws not above main, triangles at most 5 % more on average.
  - pictures: BC7, 1 byte a pixel and a third for the mips, in the import size. A family pays for the materials of its file Tools/world/materials/plants_<family>.json; a picture two families use is paid by the first.
  - meshes: bytes on the graphics card of a player, every level of every mesh once. Small corners (IwPlantMesh.cs) have 24 bytes, 28 where a material has a normal map; as Unity would import them 28 and 36 (Player Settings, vertex
    compression); triangles 2 bytes a corner, 4 in a mesh of more than 65,535 corners. "batches": what is neither instanced nor a cell lies in the static batches of the scene, each copy with all its corners.
  - LIMIT: near triangles of a whole chunk, ROUND1B.md.
Reads the files as they lie in the tree: a family in the middle of its work shows as it is now."""
import argparse
import collections
import csv
import fnmatch
import json
import math
import os
import re
import sys
import time

import numpy as np

import bench_gl as G
import bench_world as W
import plant_light

TAN = math.tan(math.radians(30.0))
LOD0, CULL = 0.11, 0.012                                                                      # IwWorldConfig.KitLod0ScreenHeight, KitLodCullScreenHeight
INSTANCE_FROM, CAST_MID, CAST_ALL, HEAVY_CASTER, SHADOW = 500, 0.4, 1.2, 3000, 40.0            # PlantLods.cs, IwPlantBuildStep.cs, IwDrawDistance.cs
LIMIT = (("weeds", ("Nature_Weeds", "Nature_WeedsVerge"), 800), ("herbs", ("Nature_WeedsHerbs",), 450), ("lawn", ("Nature_WeedsLawn",), 450), ("wood", ("Nature_MoundTrees",), 500), ("litter", ("Nature_LeafLitter",), 250))        # thousand
BUDGET = {"grass": 6, "herbs": 6, "flowers": 6.5, "pots": 7, "trees": 11, "mound": 3, "shrubs": 5.5, "earth": 8}        # BRIEF.md, MB over the family's old sets
PLANT_CHUNKS = ("Nature_Weeds", "Nature_MoundTrees", "Nature_Ground_decal")                                                      # the last: leaves, moss and dirt lying on the ground (family earth)
FAR = 1e9


class Copies:
    """Everything of one tree that stands in the town, as arrays: one row for each copy of a piece, each prop and each chunk mesh or cell."""

    def __init__(self, source):
        self.town = town = W.Town(source)
        self.rows, self.family = [], {}
        for f in source.listdir("Tools/world/plants/kit"):
            if f.endswith(".json"):
                for n in json.loads(source.read("Tools/world/plants/kit/" + f)).get("kit", {}):
                    self.family[n] = f[:-5]
        self.plants = plant_light.plants(town)
        ground = {}
        for pid, name, x, y, z, facing, s, _, _ in town.placed():
            if name in town.files:
                self.piece(name, (x, y, z), facing, s, name.startswith(("Tree_", "Plant_")))
                self.rows[-1]["id"] = pid
        cells = {}
        for m in town.chunks:
            if m.level is None:
                self.rows.append(self.row(re.sub(r"(_c?\d+)+$", "", m.name), m.name.startswith(PLANT_CHUNKS), m.lo, m.hi, [FAR], [m], False, "chunk"))
            else:
                cells.setdefault((m.file, m.cell), {})[m.level] = m
        for (chunk, base), lv in sorted(cells.items()):
            near, keys = lv[min(lv)], sorted(lv)
            edge = float(np.linalg.norm((near.hi - near.lo)[[0, 2]])) / 2
            self.rows.append(self.row(re.sub(r"(_c?\d+)+$", "", base), True, near.lo, near.hi, [e + edge if e > 0 else FAR for e in town.ends(near).values()], [lv[k] for k in keys], False, "cell"))
        self.lo, self.hi, self.mid = (np.array([r[k] for r in self.rows]) for k in ("lo", "hi", "mid"))
        self.ends = np.array([r["ends"] for r in self.rows])
        self.tris = np.array([r["tris"] for r in self.rows])
        self.slots = np.array([r["slots"] for r in self.rows])
        self.cast = np.array([r["cast"] for r in self.rows])
        self.plant = np.array([r["plant"] for r in self.rows])
        self.inst = np.array([r["inst"] for r in self.rows])
        self.when = {t: np.array([W.at_time(r.get("id", ""), t) for r in self.rows]) for t in W.TIMES}
        names = sorted({r["name"] for r in self.rows})
        self.names, self.which = names, np.array([names.index(r["name"]) for r in self.rows])

    def row(self, name, plant, lo, hi, ends, levels, inst, kind):
        n = len(levels)
        tris = [m.tris for m in levels]
        high = float(hi[1] - lo[1])
        cast = list(tris)
        if len(ends) > 1 and (kind == "cell" or name in self.family or self.town.kit.get(name, {}).get("lod_metres")):        # levels of this update: LevelCasts and the simple casters of the player
            cast = [t if k == 0 or high >= CAST_ALL or k == 1 and high >= CAST_MID else 0 for k, t in enumerate(tris)]
            if tris[0] > HEAVY_CASTER:
                cast[0] = tris[1]
        if name.endswith("_decal"):
            cast = [0] * n
        pad = [0] * (4 - n)
        return {"name": name, "plant": plant, "lo": np.asarray(lo, float), "hi": np.asarray(hi, float), "mid": (np.asarray(lo, float) + hi) / 2, "ends": (list(ends) + [ends[-1]] * 4)[:4], "tris": (tris + pad)[:4],
                "slots": ([len(m.parts) for m in levels] + pad)[:4], "cast": (cast + pad)[:4], "inst": inst, "kind": kind}

    _made = None

    def piece(self, name, at, facing, s, plant):
        self._made = self._made or {}
        if name not in self._made:
            lv = self.town.piece(name)[:4]
            metres = (self.town.kit.get(name) or {}).get("lod_metres") if plant else None
            size = max(float((m.hi - m.lo).max()) for m in lv)
            n = len(lv)
            if metres:
                ends = [metres[min(i, len(metres) - 1)] if i < n - 1 else metres[-1] for i in range(n)]
                ends = [e if e > 0 else FAR for e in ends]
            elif n > 1:
                ends = [size / (2 * TAN * (CULL if i == n - 1 else LOD0 + (CULL * 2 - LOD0) * i / (n - 1))) for i in range(n)]
            else:
                ends = [FAR]
            self._made[name] = lv, ends, bool(metres) and sum(len(m.v) for m in lv) >= INSTANCE_FROM
        lv, ends, inst = self._made[name]
        a = math.radians(facing + 180.0)
        c, q = math.cos(a), math.sin(a)
        m = lv[0]
        r = np.array([(X, Y, Z) for X in (m.lo[0], m.hi[0]) for Y in (m.lo[1], m.hi[1]) for Z in (m.lo[2], m.hi[2])]) * s
        r = np.stack([c * r[:, 0] + q * r[:, 2] + at[0], r[:, 1] + (at[1] or 0.0), c * r[:, 2] - q * r[:, 0] + at[2]], 1)
        self.rows.append(self.row(name, plant, r.min(0), r.max(0), [e * s if e < FAR else FAR for e in ends], lv, inst, "piece"))

    def volumes(self, when):
        """Rows with a light volume at this time of day."""
        e = plant_light.judge(G.Probes(when), [(r[2], r[3]) for r in self.plants], [r[4] for r in self.plants], [0.0] * len(self.plants), [k for k, r in enumerate(self.plants) if r[5]])
        own = [k for k, r in enumerate(self.rows) if r["kind"] == "piece" and r["plant"]]        # the same order as plant_light.plants
        out = np.zeros(len(self.rows), bool)
        out[[own[k] for k, q in enumerate(e) if q["volume"]]] = True
        return out & self.when[when]

    def view(self, cam, volume, when):
        r, u, f = cam.axes()
        t = TAN if cam.fov == 60.0 else math.tan(math.radians(cam.fov) / 2)
        seen = self.when[when].copy()
        for n in (f, r + f * t * 16 / 9, -r + f * t * 16 / 9, u + f * t, -u + f * t):
            seen &= np.where(n > 0, self.hi, self.lo) @ n >= cam.pos @ n
        d = np.linalg.norm(self.mid - cam.pos, axis=1)
        level = (d[:, None] > self.ends).sum(1)
        there = level < (self.tris > 0).sum(1)
        level = np.minimum(level, 3)
        k = np.arange(len(level))
        tris, slots = self.tris[k, level] * there, self.slots[k, level] * there
        near = np.linalg.norm(np.maximum(0, np.maximum(self.lo - cam.pos, cam.pos - self.hi)), axis=1) < SHADOW
        near &= self.when[when]
        out = {"rest": int(tris[seen & ~self.plant].sum()), "rest_draws": int(slots[seen & ~self.plant].sum()), "sun": int((self.cast[k, level] * there)[near & self.plant].sum())}
        p = seen & self.plant & there
        one = p & self.inst & ~volume
        groups = {(w, v): s for w, v, s in zip(self.which[one], level[one], slots[one])}
        out.update(tris=int(tris[p].sum()), levels=[int(tris[p & (level == q)].sum()) for q in range(4)], copies=int(p.sum()), draws=int(sum(groups.values()) + slots[p & ~one].sum()), volumes=int((p & volume).sum()))
        out["by"] = collections.Counter()
        for w, v in zip(self.which[p], tris[p]):
            out["by"][re.sub(r"_(c?\d+_\d+|\d{3})$", "", self.names[w])] += int(v)
        return out


def meshes(copies):
    """[(group, name, meshes, near / mid / away triangles, corners of the largest mesh, MB, MB as Unity would import them, MB in the static batches)] of all plants that stand: chunks, then the kits of the families."""
    town, reg, out = copies.town, G.load_registry(copies.town.source), {}
    bumpy = {n for n, e in reg.items() if isinstance(e, dict) and e.get("normal") and e.get("shader") != "IW/Foliage"}

    def add(group, name, m, level, small, batched=0):
        c, relief = len(m.v), any(G.clean_name(q[0]) in bumpy for q in m.parts)
        index = len(m.i) * (2 if c < 65536 else 4)
        plain = c * (36 if relief else 28) + index
        e = out.setdefault((group, name), [0, [0, 0, 0, 0], 0, 0.0, 0.0, 0.0])
        e[0] += 1
        e[1][level] += m.tris
        e[2] = max(e[2], c)
        e[3] += (0 if batched else c * (28 if relief else 24) + index if small else plain) / 1048576
        e[4] += (0 if batched else plain) / 1048576
        e[5] += batched * plain / 1048576
    for m in town.chunks:
        if m.level is not None:
            add("chunk", m.file, m, m.level, True)
        elif m.name.startswith(PLANT_CHUNKS):
            add("chunk", re.sub(r"(_c?\d+)+$", "", m.name), m, 0, False)
    stand = collections.Counter(r["name"] for r in copies.rows if r["kind"] == "piece" and r["plant"])
    inst = {r["name"] for r in copies.rows if r["inst"]}
    for n, k in stand.items():
        small = bool((town.kit.get(n) or {}).get("lod_metres"))
        for q, m in enumerate(town.piece(n)[:4]):
            add("kit", copies.family.get(n, "old pieces"), m, q, small, 0 if small or n in inst else k)
    return [(*k, *v) for k, v in sorted(out.items())]


def pictures(source, materials=None, prefix=None):
    """{family or "": {picture: MB}} of the materials named, or of those in the files plants_<family>.json."""
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    reg, out, paid = G.load_registry(source), {}, set()
    groups = {"": materials} if materials is not None else {f[7:-5]: list(json.loads(source.read(G.MAT_DIR + "/" + f))) for f in source.listdir(G.MAT_DIR) if f.startswith("plants_") and f.endswith(".json")}
    for fam, names in groups.items():
        for n in names:
            e = reg.get(n)
            if not isinstance(e, dict):
                continue
            files = [e.get("albedo"), e.get("normal"), e.get("emissionTex"), *(v for v in (e.get("props") or {}).values() if isinstance(v, str) and v.endswith(".png"))]
            for p in files:
                if p and p not in paid and source.exists(p):
                    paid.add(p)
                    with Image.open(source.path(p)) as im:
                        w, h = im.size
                    k = min(1.0, G.import_settings(source, p, w, h)[0] / max(w, h))
                    out.setdefault(fam, {})[p] = w * k * h * k * 4 / 3 / 1048576
    return out


def used(copies):
    """Materials of all plants of a tree."""
    names = {n for n, r in zip((r["name"] for r in copies.rows), copies.rows) if r["plant"] and r["kind"] == "piece"}
    out = {G.clean_name(m) for n in names for lv in copies.town.piece(n) for m, _, _ in lv.parts}
    return sorted(out | {G.clean_name(m) for c in copies.town.chunks if c.name.startswith(PLANT_CHUNKS) for m, _, _ in c.parts})


def show_views(a, table, by, old):
    k = lambda v: "%6.0f" % (v / 1000)
    head = "%-24s %-7s %6s | %6s %6s %6s %6s %6s | %6s %5s %4s | %6s" % ("view, thousand triangles", "", "rest", "plants", "near", "mid", "far", "last", "copies", "draws", "vol", "sun")
    print(head + (" || %6s %6s %5s | %7s %7s" % ("main", "copies", "draws", "all", "draws") if a.ref else ""))
    both = lambda e, q: e[q]["tris"] + e[q]["rest"]
    more = lambda e: 100.0 * (both(e, "now") / both(e, "main") - 1) if a.ref else e["now"]["tris"]
    for e in sorted(table, key=more, reverse=True)[:a.worst]:
        n = e["now"]
        line = "%-24s %-7s %s | %s %s %s %s %s | %6d %5d %4d | %s" % (e["view"], e["time"], k(n["rest"]), k(n["tris"]), *(k(v) for v in n["levels"]), n["copies"], n["draws"], n["volumes"], k(n["sun"]) if e["time"] == "day" else "     -")
        if a.ref:
            m = e["main"]
            line += " || %s %6d %5d | %+6.0f%% %+7d" % (k(m["tris"]), m["copies"], m["draws"], more(e), n["draws"] + n["rest_draws"] - m["draws"] - m["rest_draws"])
        print(line)
    for when in a.time.split(","):
        rows = [e for e in table if e["time"] == when]
        if not rows:
            continue
        s = lambda tree, key: np.mean([e[tree][key] for e in rows])
        line = "%-7s mean of %d views: plants %.0f thousand triangles, %.0f draws, %.0f copies" % (when, len(rows), s("now", "tris") / 1000, s("now", "draws"), s("now", "copies"))
        if a.ref:
            line += "; main %.0f, %.0f, %.0f; everything %+.1f %% triangles, %+.0f draws (of %.0f)" % (s("main", "tris") / 1000, s("main", "draws"), s("main", "copies"), 100 * (sum(both(e, "now") for e in rows) / sum(both(e, "main") for e in rows) - 1),
                                                                                                s("now", "draws") + s("now", "rest_draws") - s("main", "draws") - s("main", "rest_draws"), s("main", "draws") + s("main", "rest_draws"))
        print(line)
    print("largest shares of the triangles over all views: " + ", ".join("%s %.0f %% (main %.0f k a view)" % (n, 100 * v / max(sum(by.values()), 1), old[n] / len(table) / 1000) if a.ref else "%s %.0f %%" % (n, 100 * v / max(sum(by.values()), 1)) for n, v in by.most_common(8)))


def show_meshes(now, main):
    """Memory of the meshes, and the near triangles of the chunks against the limits of the lead."""
    rows = meshes(now)
    print("meshes of the plants, MB on the graphics card (the same as Unity would import them), all levels once:")
    for group, name, n, tris, most, mb, plain, batch in rows:
        print("  %-5s %-22s %5d meshes  %s thousand triangles, largest mesh %6d corners: %6.1f (%.1f)%s" % (group, name, n, " / ".join("%.0f" % (t / 1000) for t in tris if t), most, mb, plain, ", static batches %.1f" % batch if batch else ""))
    s = lambda q, r=rows: sum(e[q] for e in r)
    line = "  all: %.1f (%.1f), static batches %.1f in each town scene" % (s(5), s(6), s(7))
    if main:
        old = meshes(main)
        line += "; main: %.1f and %.1f" % (s(5, old), s(7, old))
    print(line)
    near = {e[1]: e[3][0] / 1000 for e in rows if e[0] == "chunk"}
    print("near triangles of a whole chunk against its limit, thousand: " + ", ".join("%s %.0f of %d%s" % (n, v, top, " (OVER)" if v > top else "") for n, names, top in LIMIT for v in [sum(near.get(c, 0) for c in names)]))
    big = [e[1] for e in rows if e[4] > 65535]
    print("meshes with 32-bit indices: " + (", ".join(big) if big else "none"))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--time", default="evening,night,day")
    ap.add_argument("--views", default="*")
    ap.add_argument("--ref", default="origin/main")
    ap.add_argument("--worst", type=int, default=12)
    ap.add_argument("--csv")
    ap.add_argument("--pieces", action="store_true")
    ap.add_argument("--no-views", action="store_true")
    a = ap.parse_args()
    t0 = time.time()
    trees = [("now", Copies(G.Source()))] + ([("main", Copies(G.Source(a.ref)))] if a.ref else [])
    now = trees[0][1]
    print("census: %d plants and %d cells of plants stand in the town%s; read in %.0f s" % (sum(r["plant"] and r["kind"] == "piece" for r in now.rows), sum(r["kind"] == "cell" for r in now.rows),
          ", main has %d plants" % sum(r["plant"] and r["kind"] == "piece" for r in trees[1][1].rows) if a.ref else "", time.time() - t0))
    table, by, old = [], collections.Counter(), collections.Counter()
    for when in [] if a.no_views else a.time.split(","):
        vol = now.volumes(when)
        for name, cam in W.views("*", when):
            if fnmatch.fnmatch(name, a.views):
                e = {"time": when, "view": name, "now": now.view(cam, vol, when)}
                by += e["now"]["by"]
                if a.ref:
                    e["main"] = trees[1][1].view(cam, np.zeros(len(trees[1][1].rows), bool), when)
                    old += e["main"]["by"]
                table.append(e)
    if table:
        show_views(a, table, by, old)
    elif not a.no_views:
        print("census: no view of this name", file=sys.stderr)
        return 1
    show_meshes(now, trees[1][1] if a.ref else None)
    if a.pieces:
        for i, n in enumerate(now.names):
            rows = [r for r, w in zip(now.rows, now.which) if w == i]
            r = max(rows, key=lambda q: q["tris"][0])
            if not r["plant"]:
                continue
            ends = " / ".join("-" if q >= FAR else "%.0f" % q for q in r["ends"][:sum(v > 0 for v in r["tris"])])
            if r["kind"] == "piece":
                print("  %-26s %-8s %5d x  %s triangles, ends %s m%s" % (n, now.family.get(n, "old"), len(rows), " / ".join("%d" % v for v in r["tris"] if v), ends, ", instanced" if r["inst"] else ""))
            else:
                print("  %-26s %-8s %5d cells, together %s triangles; the largest %s, ends %s m" % (n, "chunk", len(rows), " / ".join("%d" % v for v in np.sum([q["tris"] for q in rows], 0) if v), " / ".join("%d" % v for v in r["tris"] if v), ends))
    now_mb = {p: v for q in pictures(now.town.source, used(now)).values() for p, v in q.items()}
    fams, lines = pictures(now.town.source), []
    old_mb = {p: v for q in pictures(trees[1][1].town.source, used(trees[1][1])).values() for p, v in q.items()} if a.ref else {}
    for f in sorted(set(fams) | set(BUDGET)):
        mb = sum(fams.get(f, {}).values())
        lines.append("%s %.1f of %s%s" % (f, mb, BUDGET.get(f, "?"), " (over)" if mb > BUDGET.get(f, 0) + 0.05 else ""))
    print("pictures, MB as BC7, new sets of each family against its budget (+ what it frees): " + ", ".join(lines))
    left = sorted(p for p in old_mb if p not in now_mb)
    print("pictures of all plants that stand: %.1f MB%s" % (sum(now_mb.values()), "; main %.1f; old ones still used %.1f, freed %.1f (%s)" % (sum(old_mb.values()), sum(v for p, v in old_mb.items() if p in now_mb), sum(old_mb[p] for p in left), ", ".join(sorted({os.path.basename(os.path.dirname(p)) for p in left})[:10]) or "none") if a.ref else ""))
    if a.csv:
        with open(a.csv, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["time", "view", "tree", "rest_tris", "rest_draws", "plant_tris", "level0", "level1", "level2", "level3", "copies", "draws", "volumes", "sun_tris"])
            for e in table:
                for q in ("now", "main"):
                    if q in e:
                        v = e[q]
                        w.writerow([e["time"], e["view"], q, v["rest"], v["rest_draws"], v["tris"], *v["levels"], v["copies"], v["draws"], v["volumes"], v["sun"]])
    print("census: %.0f s" % (time.time() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
