"""bldg_budget.py - what the buildings cost: triangles, vertices, materials and objects per building and per type, and the video memory of their textures (owner: buildings).

    /home/user/bpyvenv/bin/python Tools/world/blender/bldg_budget.py                       # the whole set (about half a minute)
    ... bldg_budget.py --compare=Design/AssetQuality/buildings/baseline_budget.json        # against a saved table: what got heavier, what lighter
    ... bldg_budget.py --only=C,b_r122n_14,Bldg_Pref2                                      # buildings.select(): ids, types, chunks (compares these only)
    ... bldg_budget.py --json=<file>                                                       # saves the table
    options: --list = every building, not only the 12 heaviest; --textures = every texture; --no-build = textures only (a second; from the registry file)

Triangles and vertices are those of the meshes that go into the FBX files (each polygon has its own vertices; Unity joins equal ones on import). "materials" are the
different materials of a building, "slots" the sum over its objects (what a camera draws if it sees all of it). Decals, roof kit, window rims and backdrop houses
are one object per chunk: they count as triangles of their building, but not as its objects.
Textures: size after import (IwImportRules: 1024 or 2048 px, SmallTextures smaller), DXT1 = half a byte per pixel, with alpha or as normal map 1 byte, plus mip levels:
the sum that IwMaterialBuilder.TextureMegabytes prints in Unity (checked: 281.4 MB on 2026-12-24, there and here), looks/*.json included.
"""
import collections
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import buildings  # noqa: E402
import wlib  # noqa: E402

REPO = wlib.REPO
SHARED = ("_Merged", "_roofkit_detail", "_glow_decal", "_decal")        # one object per chunk in the game
CHUNK_LIMIT = 300000                                                    # triangles of one FBX (buildings.main), over buildings.CHUNK_SPLIT it is split
RULES = os.path.join(REPO, "Assets", "Iwatsuki", "Editor", "IwImportRules.cs")
MATERIAL_BUILDER = os.path.join(REPO, "Assets", "Iwatsuki", "Editor", "IwMaterialBuilder.cs")


def opt(name, default=""):
    return next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--" + name + "=")), default)


# ------------------------------------------------------------------------------------------------ meshes
def measure(words):
    """({id: {"type", "chunk", "tris", "verts", "objects", "materials", "slots"}}, names of all materials used)."""
    out, used = {}, set()
    wlib.reset_scene()
    L = buildings.load_data()
    for b in (buildings.select(words) if words else [b for b in L["buildings"] if b["type"] != "cafe"]):
        obs = buildings.build_one(b)
        mats = [{m.name for m in o.data.materials} for o in obs]
        own = [k for k, o in enumerate(obs) if not o.name.endswith(SHARED)]
        out[b["id"]] = {"type": b["type"] if buildings.is_core(b) else "backdrop", "chunk": buildings.chunk_of(b), "tris": wlib.tri_count(obs),
                        "verts": sum(len(o.data.vertices) for o in obs), "objects": len(own), "materials": len(set().union(*mats)), "slots": sum(len(mats[k]) for k in own)}
        used |= set().union(*mats)
        buildings.bpy.data.batch_remove([o.data for o in obs])          # takes the objects with it
    return out, used


def by_type(rows):
    """{type: sums and the heaviest building}, "all" at the end."""
    out = {}
    groups = collections.defaultdict(list)
    for i, r in rows.items():
        groups[r["type"]].append((r["tris"], i, r)); groups["all"].append((r["tris"], i, r))
    for t in sorted(groups, key=lambda t: (t == "all", t == "backdrop", len(t), t)):
        g = groups[t]
        out[t] = {"buildings": len(g), "heaviest": max(g)[1], **{k: sum(r[k] for *_, r in g) for k in ("tris", "verts", "objects", "slots")}}
    return out


# ------------------------------------------------------------------------------------------------ textures
def with_looks(reg):
    """The registry with Tools/world/materials/looks/*.json laid over it (IwMaterialLooks.Over)."""
    looks = os.path.join(wlib.MAT_DIR, "looks")
    out = {n: dict(m) for n, m in reg.items()}
    for fn in sorted(os.listdir(looks)):
        if fn.endswith(".json"):
            with open(os.path.join(looks, fn), encoding="utf-8") as f:
                rules = json.load(f)["rules"]
            for r in rules:
                for n, m in out.items():
                    if any(n.startswith(p[:-1]) if p.endswith("*") else n == p for p in r["match"]):
                        for k, v in r["set"].items():
                            m[k] = {**(m.get("props") or {}), **v} if k == "props" else v
    return out


def pictures(reg):
    """All textures that the materials of a registry name."""
    out = set()
    for m in reg.values():
        out |= {m.get("albedo"), m.get("normal"), m.get("emissionTex")} | {v for v in (m.get("props") or {}).values() if isinstance(v, str)}
    return out - {None, ""}


def stored(path, small):
    """(width, height, format, bytes with mip levels) of a texture as Unity stores it, None when the file is missing."""
    from PIL import Image
    p = os.path.join(REPO, path)
    if not os.path.exists(p):
        return None
    with Image.open(p) as im:
        w, h = im.size; alpha = "A" in im.mode or "transparency" in im.info
    town = "/Textures/Town/Town_" in path                               # painted maps of the town: BC7, full size
    limit = 4096 if town else small.get(os.path.basename(os.path.dirname(path)), 2048 if max(w, h) >= 2048 else 1024)
    if max(w, h) > limit:
        w, h = max(1, round(w * limit / max(w, h))), max(1, round(h * limit / max(w, h)))
    normal = "_Normal" in os.path.basename(path)                        # also the _NormalGL.jpg of the Look Lab
    kind = "BC7" if town else "normal" if normal else "DXT5" if alpha else "DXT1"
    size, x, y = 0, w, h
    while True:
        size += ((x + 3) // 4) * ((y + 3) // 4) * (8 if kind == "DXT1" else 16)
        if x == y == 1:
            return w, h, kind, size
        x, y = max(1, x // 2), max(1, y // 2)


def textures(reg):
    """({path of a Bldg_ texture: [w, h, format, MB]}, MB of all registries, its limit). reg = entries that replace those of buildings.json."""
    with open(RULES, encoding="utf-8") as f:
        small = {d: int(n) for n, dirs in re.findall(r"\{ (\d+), new\[\] \{(.*?)\} \}", f.read(), re.S) for d in re.findall(r'"([^"]+)"', dirs)}
    with open(MATERIAL_BUILDER, encoding="utf-8") as f:
        limit = float(re.search(r"TextureLimitMb = ([\d.]+)f", f.read()).group(1))
    every = {**wlib.load_material_registry(), **reg}
    size = {p: stored(p, small) for p in pictures(with_looks(every))}
    for p in sorted(p for p, s in size.items() if s is None):
        print("[budget] MISSING texture " + p)
    mb = {p: [*s[:3], round(s[3] / 2 ** 20, 3)] for p, s in size.items() if s and os.path.basename(p).startswith("Bldg_")}
    return dict(sorted(mb.items())), sum(s[3] for s in size.values() if s) / 2 ** 20, limit


# ------------------------------------------------------------------------------------------------ report
def show_meshes(rows, old):
    was = by_type({i: r for i, r in old.items() if i in rows}) if old else {}

    def d(a, b):
        return "" if not old else "  %+7d %+4.0f%%" % (a - b, 100.0 * (a - b) / b if b else 0) if a != b else "        =     "
    print("\n%-10s %5s %9s%s %8s %9s %8s %7s  %s" % ("type", "n", "tris", "        change" if old else "", "mean", "verts", "objects", "slots", "heaviest"))
    for t, r in by_type(rows).items():
        print("%-10s %5d %9d%s %8d %9d %8d %7d  %s %d" % (t, r["buildings"], r["tris"], d(r["tris"], was.get(t, {}).get("tris", 0)), r["tris"] / r["buildings"], r["verts"], r["objects"],
                                                       r["slots"], r["heaviest"], rows[r["heaviest"]]["tris"]))
    chunks = collections.Counter()
    for r in rows.values():
        chunks[r["chunk"]] += r["tris"]
    print("\nchunks (over %d split, limit %d): " % (buildings.CHUNK_SPLIT, CHUNK_LIMIT) + ", ".join("%s %d" % (c[5:], n) for c, n in sorted(chunks.items())))
    key = (lambda i: -abs(rows[i]["tris"] - old.get(i, {}).get("tris", 0))) if old else (lambda i: -rows[i]["tris"])
    listed = sorted((i for i in rows if not old or rows[i] != old.get(i)), key=lambda i: (key(i), i))
    print("\n%s\n%-28s %-10s %7s%s %8s %7s %9s %5s" % ("changed buildings" if old else "heaviest buildings", "id", "type", "tris", "        change" if old else "", "verts", "objects", "materials", "slots"))
    for i in listed[:None if "--list" in sys.argv else 12]:
        r = rows[i]
        print("%-28s %-10s %7d%s %8d %7d %9d %5d" % (i, r["type"], r["tris"], d(r["tris"], old.get(i, {}).get("tris", 0)), r["verts"], r["objects"], r["materials"], r["slots"]))
    if len(listed) > 12 and "--list" not in sys.argv:
        print("... %d more (--list)" % (len(listed) - 12))


def show_textures(tex, total, limit, old):
    mine = sum(t[3] for t in tex.values())
    print("\ntextures of the buildings: %d, %.1f MB%s; all registries %.1f MB (limit %.0f)" % (
        len(tex), mine, " (%+.1f)" % (mine - sum(t[3] for t in old.values())) if old else "", total, limit))
    for p in sorted(set(tex) | set(old), key=lambda p: (-tex.get(p, old.get(p))[3], p)):
        a, b = tex.get(p), old.get(p)
        if "--textures" in sys.argv or old and a != b:
            print("  %-34s %s%s" % (os.path.basename(p), "%4d x %4d %-6s %6.2f MB" % tuple(a) if a else "gone", "  was %d x %d %s %.2f MB" % tuple(b) if b and a != b else "  new" if old and not b else ""))
    if total > limit:
        print("[budget] OVER the texture limit of the material check (FR-254)")


def main():
    words = [w for w in opt("only").split(",") if w]
    old = {}
    if opt("compare"):
        with open(opt("compare"), encoding="utf-8") as f:
            old = json.load(f)
    rows, reg = {}, {}
    if "--no-build" not in sys.argv:
        rows, used = measure(words)
        reg = buildings.registry_of(used)
        show_meshes(rows, old.get("buildings", {}))
    tex, total, limit = textures(reg)
    show_textures(tex, total, limit, old.get("textures", {}))
    if opt("json"):
        table = {"types": by_type(rows), "texture_mb": round(sum(t[3] for t in tex.values()), 2), "registries_mb": round(total, 2), "textures": tex, "buildings": rows}
        with open(opt("json"), "w", encoding="utf-8") as f:              # one line per building, so that a diff can be read
            f.write("{\n" + ",\n".join('"%s": %s' % (k, json.dumps(v) if not isinstance(v, dict) else "{\n" + ",\n".join(' "%s": %s' % (i, json.dumps(r)) for i, r in v.items()) + "\n}")
                                       for k, v in table.items()) + "\n}\n")


if __name__ == "__main__":
    main()
