"""bldg_hash.py - proves that a change of the building generator changed nothing, or says which objects it changed (owner: buildings).

    /home/user/bpyvenv/bin/python Tools/world/blender/bldg_hash.py --ref=HEAD              # the generator as it is now against the one of a commit (about a minute)
    /home/user/bpyvenv/bin/python Tools/world/blender/bldg_hash.py --ref=HEAD --list       # name every object that differs
    /home/user/bpyvenv/bin/python Tools/world/blender/bldg_hash.py --json=a.json           # write the table of the generator as it is now ...
    /home/user/bpyvenv/bin/python Tools/world/blender/bldg_hash.py --compare=a.json        # ... and compare with it after the next change
    options: --module-dir=<dir> (the buildings.py found there)  --one (also: buildings.build_one() makes the same meshes as the whole run)

Builds the whole set in memory (buildings.main with --no-tex --no-export) and takes two hashes of every mesh object:
    exact    vertices, faces, smooth flags, own normals, every UV and colour layer, material slots, all in their order, plus the transform
    content  the faces as a set: material, corner positions in the world, UVs, colours; the order of faces, vertices and slots does not matter
"same" = exact is equal; "order" = only content is equal (nobody sees that); "changed" / "gone" / "new" = look at it. Files are compared too: the registry
materials/buildings.json and the two pictures Bldg_Parts, which the generator writes. Textures of the texture script: `md5sum`, see MODULES.md.
Exit code 0 = everything is the same or only in another order.
"""
import collections
import hashlib
import json
import os
import re
import subprocess
import sys
import tarfile
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
FILES = ("Tools/world/materials/buildings.json", "Assets/Iwatsuki/Art/Textures/Bldg_Parts/Bldg_Parts_Color.png", "Assets/Iwatsuki/Art/Textures/Bldg_Parts/Bldg_Parts_Table.png")


def opt(name, default=""):
    return next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--" + name + "=")), default)


# ------------------------------------------------------------------------------------------------ hashes of one mesh
def _mix(h):
    """64-bit finaliser (splitmix64): neighbouring inputs give unrelated numbers, so sums of them can stand for a set."""
    import numpy as np
    h = h ^ (h >> np.uint64(30)); h = h * np.uint64(0xBF58476D1CE4E5B9)
    h = h ^ (h >> np.uint64(27)); h = h * np.uint64(0x94D049BB133111EB)
    return h ^ (h >> np.uint64(31))


def _rows(a, step):
    """One 64-bit number per row of a float array, rounded to `step`."""
    import numpy as np
    q = np.round(np.asarray(a, np.float64) / step).astype(np.int64).astype(np.uint64)
    h = np.zeros(len(q), np.uint64)
    for k in range(q.shape[1]):
        h = _mix(h * np.uint64(31) + q[:, k] + np.uint64(k + 1))
    return h


def mesh_hash(ob):
    """{"exact", "content", "tris", "verts", "faces", "mats"} of a mesh object."""
    import numpy as np
    me = ob.data
    nv, nl, nf = len(me.vertices), len(me.loops), len(me.polygons)

    def arr(coll, attr, n, dim=1, dtype=np.float32):
        a = np.empty(n * dim, dtype)
        coll.foreach_get(attr, a)
        return a.reshape(-1, dim)
    co, vi = arr(me.vertices, "co", nv, 3), arr(me.loops, "vertex_index", nl, 1, np.int32)
    start, total = arr(me.polygons, "loop_start", nf, 1, np.int32)[:, 0], arr(me.polygons, "loop_total", nf, 1, np.int32)[:, 0]
    mi, smooth = arr(me.polygons, "material_index", nf, 1, np.int32)[:, 0], arr(me.polygons, "use_smooth", nf, 1, bool)
    mats = [m.name if m else "" for m in me.materials]
    layers = [("uv " + u.name, arr(u.data, "uv", nl, 2)) for u in me.uv_layers]
    layers += [("col %s %s %s" % (c.name, c.domain, c.data_type), arr(c.data, "color", len(c.data), 4)) for c in me.color_attributes]
    if me.has_custom_normals:
        layers.append(("normals", arr(me.corner_normals, "vector", nl, 3)))
    mw = np.array([list(r) for r in ob.matrix_world], np.float64)

    h = hashlib.md5()
    for a in (co, vi, start, total, mi, smooth):
        h.update(a.tobytes())
    for name, a in layers:
        h.update(name.encode()); h.update(a.tobytes())
    h.update(repr(mats).encode()); h.update(mw.tobytes())

    content = 0
    if nf:
        with np.errstate(over="ignore"):
            world = co @ mw[:3, :3].T + mw[:3, 3]
            corner = _rows(world[vi[:, 0]], 1e-4)
            for k, (name, a) in enumerate(layers):
                if len(a) == nl:
                    corner = _mix(corner * np.uint64(33) + _rows(a, 1e-5) + np.uint64(k + 1))
            nxt = np.arange(nl) + 1                                     # the next corner of the same face: its pairs say the direction, not where the face begins
            nxt[start + total - 1] = start
            pair = _mix(corner * np.uint64(3) + corner[nxt])
            face = np.add.reduceat(pair, start)
            names = np.array([int(hashlib.md5(m.encode()).hexdigest()[:16], 16) for m in mats] or [0], np.uint64)
            content = int(np.sum(_mix(face + names[mi])))
    return {"exact": h.hexdigest(), "content": "%016x" % content, "tris": int((total - 2).sum()), "verts": nv, "faces": nf, "mats": sorted(set(mats))}


# ------------------------------------------------------------------------------------------------ tables
def table(module_dir):
    """{"objects": {name: mesh_hash}, "files": {path: md5}} of the generator in module_dir."""
    sys.path.insert(0, module_dir)
    import buildings
    import bpy
    argv, sys.argv = sys.argv, ["buildings.py", "--no-tex", "--no-export"]
    try:
        buildings.main()
    finally:
        sys.argv = argv
    bpy.context.view_layer.update()                                     # matrix_world from the object locations
    objects = {o.name: mesh_hash(o) for o in bpy.data.objects if o.type == "MESH"}
    files = {}
    for p in FILES:
        if not os.path.exists(os.path.join(buildings.REPO, p)):          # Bldg_Parts_Table is younger than some states to compare with
            continue
        with open(os.path.join(buildings.REPO, p), "rb") as f:
            files[p] = hashlib.md5(f.read()).hexdigest()
    return {"objects": objects, "files": files}


def one_by_one(whole):
    """buildings.build_one() of every building against the whole run. What a chunk has in one object (decals, roof kit, window rims, backdrop houses) is compared as
    the sum of its buildings: the content hash of a mesh is the sum of the hashes of its faces."""
    import buildings
    import bpy
    shared = ("_Merged", "_roofkit_detail", "_glow_decal", "_decal")
    buildings.wlib.reset_scene()                                        # the objects of the whole run have the same names
    parts, want = collections.Counter(), collections.Counter()
    bad = 0; seen = set()
    for b in buildings.load_data()["buildings"]:
        if b["type"] == "cafe":
            continue
        obs = buildings.build_one(b)
        bpy.context.view_layer.update()
        for o in obs:
            h = mesh_hash(o); part = o.name[len(b["id"]):]
            if part in shared:
                parts[buildings.chunk_of(b), part] += int(h["content"], 16)
            else:
                seen.add(o.name)
                if whole["objects"].get(o.name, {}).get("exact") != h["exact"]:
                    bad += 1; print("[hash] build_one: %s differs" % o.name)
    for n, h in whole["objects"].items():
        part = next((p for p in shared if n.endswith(p)), None)
        if part and n.startswith("Bldg_"):
            want[re.sub(r"^(Bldg_\w+?)_\d+$", r"\1", n[:-len(part)]), part] += int(h["content"], 16)      # <chunk>_2 is a part of <chunk>
        elif n not in seen:
            bad += 1; print("[hash] build_one: %s is missing" % n)
    for k in sorted(set(want) | set(parts)):
        if want[k] % 2 ** 64 != parts[k] % 2 ** 64:
            bad += 1; print("[hash] build_one: the parts of %s%s do not add up" % k)
    print("[hash] build_one: %s" % ("the same meshes as the whole run" if not bad else "%d DIFFERENCES" % bad))
    return bad


def of_ref(ref):
    """The table of the generator of a commit: its Tools/world in a temporary tree, the assets it reads linked, the folders it writes its own."""
    repo = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
    with tempfile.TemporaryDirectory(prefix="bldg_ref_") as tmp:
        tar = os.path.join(tmp, "tools.tar")
        subprocess.run(["git", "-C", repo, "archive", "-o", tar, ref, "Tools/world/blender", "Tools/world/materials"], check=True)
        with tarfile.open(tar) as t:
            t.extractall(tmp, filter="data")
        art, new = os.path.join(repo, "Assets", "Iwatsuki"), os.path.join(tmp, "Assets", "Iwatsuki")
        tex = os.path.join(new, "Art", "Textures"); os.makedirs(tex); os.makedirs(os.path.join(new, "Art", "World"))
        os.symlink(os.path.join(art, "Layout"), os.path.join(new, "Layout")); os.symlink(os.path.join(art, "Art", "Kit"), os.path.join(new, "Art", "Kit"))
        for d in os.listdir(os.path.join(art, "Art", "Textures")):
            if d.startswith("Bldg_") and d != "Bldg_Parts" and not d.endswith(".meta"):
                os.symlink(os.path.join(art, "Art", "Textures", d), os.path.join(tex, d))
        out = os.path.join(tmp, "ref.json")
        r = subprocess.run([sys.executable, os.path.abspath(__file__), "--module-dir=" + os.path.join(tmp, "Tools", "world", "blender"), "--json=" + out], stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, text=True)
        if r.returncode:
            sys.exit("the generator of %s failed:\n%s" % (ref, r.stdout[-3000:]))
        with open(out) as f:
            return json.load(f)


def compare(old, new, names=False):
    """Prints what differs, returns the number of differences that one could see."""
    rows = collections.defaultdict(list)
    a, b = old["objects"], new["objects"]
    for n in sorted(set(a) | set(b)):
        k = "gone" if n not in b else "new" if n not in a else "same" if a[n]["exact"] == b[n]["exact"] else "order" if a[n]["content"] == b[n]["content"] else "changed"
        rows[k].append(n)
    print("[hash] objects: " + ", ".join("%d %s" % (len(rows[k]), k) for k in ("same", "order", "changed", "gone", "new")))
    for k in ("changed", "gone", "new"):
        for n in rows[k][:None if names else 12]:
            t0, t1 = a.get(n, {}).get("tris", 0), b.get(n, {}).get("tris", 0)
            m0, m1 = set(a.get(n, {}).get("mats", ())), set(b.get(n, {}).get("mats", ()))
            print("  %-7s %-34s %6d -> %6d tris%s%s" % (k, n, t0, t1, "  +" + ",".join(sorted(m1 - m0)) if m1 - m0 and m0 else "", "  -" + ",".join(sorted(m0 - m1)) if m0 - m1 and m1 else ""))
        if len(rows[k]) > 12 and not names:
            print("  ... %d more (--list)" % (len(rows[k]) - 12))
    bad = sum(len(rows[k]) for k in ("changed", "gone", "new"))
    for p in sorted(set(old["files"]) | set(new["files"])):
        same = old["files"].get(p) == new["files"].get(p); bad += not same
        print("[hash] file %s: %s" % (p, "the same bytes" if same else "DIFFERS"))
    print("[hash] %s" % ("IDENTICAL" if not bad else "%d DIFFERENCES" % bad))
    return bad


def main():
    new = table(os.path.abspath(opt("module-dir", HERE)))
    n = len(new["objects"])
    print("[hash] %d mesh objects, %d triangles" % (n, sum(o["tris"] for o in new["objects"].values())))
    if opt("json"):
        with open(opt("json"), "w") as f:
            json.dump(new, f, indent=0, sort_keys=True)
    bad = 0
    if opt("compare"):
        with open(opt("compare")) as f:
            bad += compare(json.load(f), new, "--list" in sys.argv)
    if opt("ref"):
        bad += compare(of_ref(opt("ref")), new, "--list" in sys.argv)
    if "--one" in sys.argv:
        bad += one_by_one(new)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
