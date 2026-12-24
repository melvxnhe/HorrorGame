"""cafe_build.py - builds よたか珈琲店 (b_cafe_yotaka, Phase C): textures, world chunks, kit pieces, the material registry and the
café content file. Owner: café modeller. Run with the bpy venv from the repository root:

    /home/user/bpyvenv/bin/python Tools/world/cafe/cafe_build.py [--skip-textures] [--preview] [--skip-clearance]

Writes:
  Assets/Iwatsuki/Art/Textures/Cafe_*/            (Tools/world/textures/cafe.py, unless --skip-textures)
  Assets/Iwatsuki/Art/World/Cafe_Shell.fbx, Cafe_Props_Bar.fbx, Cafe_Props_Floor.fbx, Cafe_Props_Back.fbx, Cafe_Outside.fbx
      world chunks in world position (IwWorldBuilder imports them like every other chunk)
  Assets/Iwatsuki/Art/Kit/Cafe_*.fbx               kit pieces (own origin, front -Y; cafe_kits.py)
  Tools/world/materials/cafe.json                  the IW_Cafe_* registry entries a mesh uses, plus their _Night and _Late states
  Assets/Game/Content/cafe.json                    interactables, props, lights, probes (cafe_place.py) for GameAssembler.Cafe
  Captures/world/cafe_clearance.png                the walk-path clearance map (cafe_clearance.py, run after the content; review D1)
Checks (review C2-B X1): every chunk exports exactly cafe_geo.EXPECTED_OBJECTS and every filled MB (hard stop before the export;
each FBX is read back for its Model names), then cafe_clearance.py (walk paths, needs scipy: Tools/setup_env.sh) and cafe_faces.py
(one-sided faces). The build exits 1 when one of the two fails or cannot run; --skip-clearance leaves the first one out.
  --preview: Captures/world/cafe_*.png             Blender renders (cafe_preview.py)
The layout patch (Tools/world/cafe/cafe_layout.py) and Tools/world/blender/buildings.py run before this script.
"""
import argparse
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "blender"))

import bpy  # noqa: E402

import wlib  # noqa: E402
import cafe_common as C  # noqa: E402
import cafe_lib as L  # noqa: E402
import cafe_lightmap  # noqa: E402
import cafe_geo as G  # noqa: E402
import cafe_kits as K  # noqa: E402
import cafe_materials as CM  # noqa: E402
import cafe_place as P  # noqa: E402

REPO = wlib.REPO
ATLAS_INDEX = os.path.join(REPO, "Assets", "Iwatsuki", "Art", "Textures", "Cafe_Signs", "Cafe_Atlas_index.json")
REGISTRY_OUT = os.path.join(REPO, "Tools", "world", "materials", "cafe.json")
CONTENT_OUT = os.path.join(REPO, "Assets", "Game", "Content", "cafe.json")
TRI_LIMIT = 150000


def log(*a):
    wlib.log("[cafe]", *a)


def setup_materials():
    L.REPO = REPO
    for name, d in CM.MATERIALS.items():
        L.MAT_SPECS[name] = d
        L.MAT_COLORS[name] = (tuple(d["color"]), tuple(d["emission"]) if d.get("emission") else None)


LIGHTMAP = {}            # object -> {side, area, uv, charts}: written to cafe.json for GameAssembler.CafeChunks


def density(name, mat, n, p):
    """Lightmap texels per metre of one chart (cafe_lightmap.py; IN-4, FR-210): enough for a pool of light on what the guest looks at (a floor, a
    table top, the counter, the booths), less where nobody stands close, and hardly any on roofs and the outside."""
    up = n is not None and n[2] > 0.9; under = n is not None and n[2] < -0.9
    guest = p[1] < C.Y_SERVICE
    if name == "Small_Rims":
        return 1.0                                           # outside the bake (GameAssembler.CafeChunks): the page is never used
    if name.startswith("Ext_"):
        if name == "Ext_Outside":
            return 3.0
        if n is not None and p[2] > 3.6 and (n[1] < -0.9 and p[1] < 0.3 or n[0] > 0.9 and p[0] > 11.7):
            return 4.0                                       # the upper floor to both streets: the largest light surface of the title picture (FR-494)
        return 6.0 if p[2] < 3.1 and p[1] < 1.0 else 2.0 if p[2] < 3.9 else 1.0
    if name.startswith("Floor_"):
        return 20.0 if guest else 14.0
    if name == "Int_Ceiling":
        return 8.0 if guest else 5.0
    if name == "Int_BackProps" or name in ("Small_Back", "Small_Staff") or not guest:
        return 9.0
    if under:
        return 6.0
    if name.startswith("Small_"):
        return 20.0                                          # cups and plates: at 14 a saucer was one texel wide
    if name in ("Int_Walls", "Int_Partitions"):
        return 10.0
    if name == "Int_FloorProps" and up and 0.35 < p[2] < 1.05:
        return 24.0                                          # table tops
    if name == "Int_Joinery" and up and p[2] > 0.4:
        return 20.0
    return 14.0


def build_chunks(coll):
    """Café-local MBs -> Blender objects in world position, grouped by chunk."""
    groups = {}
    L.TRACK = []                        # review C2-B X1: log every MB the geometry functions create
    try:
        shell = G.shell()
        groups["Cafe_Shell"] = shell
        groups.update(G.props())
        groups.update(G.outside())
        made = list(L.TRACK)
    finally:
        L.TRACK = None
    check_groups(groups, made)
    out, quilts = {}, []
    for chunk, objs in groups.items():
        out[chunk] = []
        for name, mb in objs.items():
            if not mb.F:
                continue
            quilts += ["%s: %d facets of %s near %s" % (name, *q) for q in cafe_lightmap.patchwork(mb, L.newell, density, name)] if name != "Small_Rims" else []
            mb.recolour(CM.shared())
            ob = mb.to_object(name, world=True, collection=coll, lightmap=density)
            out[chunk].append(ob)
            LIGHTMAP[name] = {"side": mb.lm["side"], "charts": mb.lm["charts"], **uv2_area(ob)}
    if quilts:
        raise SystemExit("bent surfaces with one lightmap texel per facet, give them one strip (cafe_lightmap.patchwork, FR-631):\n  " + "\n  ".join(quilts))
    log("lightmap: no patchwork; %d thousand texels: %s" % (sum(d["side"] ** 2 for d in LIGHTMAP.values()) / 1000,
                                              ", ".join("%s %d^2 (%d charts)" % (k, d["side"], d["charts"]) for k, d in LIGHTMAP.items())))
    return out


def uv2_area(ob):
    """Area of the mesh in the world and in its lightmap UVs: Unity gives an object sqrt(area / uv) x resolution x scale texels along its page."""
    me = ob.data; me.calc_loop_triangles()
    uv = me.uv_layers["Lightmap"].data; a = u = 0.0
    for t in me.loop_triangles:
        a += t.area
        q = [uv[i].uv for i in t.loops]
        u += abs((q[1][0] - q[0][0]) * (q[2][1] - q[0][1]) - (q[2][0] - q[0][0]) * (q[1][1] - q[0][1])) / 2
    return {"area": round(a, 4), "uv": round(u, 6)}


def check_groups(groups, made):
    """Review C2-B X1 (the interior wall faces were modelled into an MB that no chunk exported): every chunk exports exactly the
    objects of cafe_geo.EXPECTED_OBJECTS, none of them empty, and every MB with faces made while building the chunks is exported
    (or merged into one that is). Any miss stops the build."""
    errs = []
    if set(groups) != set(G.EXPECTED_OBJECTS):
        errs.append("chunks %s, expected %s" % (sorted(groups), sorted(G.EXPECTED_OBJECTS)))
    for chunk, names in G.EXPECTED_OBJECTS.items():
        objs = groups.get(chunk, {})
        for n in names:
            if n not in objs:
                errs.append("%s: object %s not exported" % (chunk, n))
            elif not objs[n].F:
                errs.append("%s: object %s is empty" % (chunk, n))
        for n in objs:
            if n not in names:
                errs.append("%s: object %s is not in cafe_geo.EXPECTED_OBJECTS (add it there)" % (chunk, n))
    exported = {id(mb) for objs in groups.values() for mb in objs.values()}
    for mb, site in made:
        if mb.F and not mb.consumed and id(mb) not in exported:
            errs.append("an MB with %d faces made at %s reaches no chunk (never exported)" % (len(mb.F), site))
    if errs:
        raise SystemExit("chunk export check FAILED (review C2-B X1):\n  " + "\n  ".join(errs))
    log("export check: %d chunks, %d objects, %d MBs made, all exported" % (
        len(groups), sum(len(v) for v in groups.values()), len(made)))


def check_fbx(path, names):
    """After the export: every expected object is a Model node in the written FBX (the check the review did with `strings`)."""
    with open(path, "rb") as f:
        data = f.read()
    missing = [n for n in names if (n.encode("utf-8") + b"\x00\x01Model") not in data]
    if missing:
        raise SystemExit("%s lacks the objects %s (review C2-B X1)" % (os.path.relpath(path, REPO), ", ".join(missing)))


def build_kits(coll):
    out = {}
    for kit, objs in K.all_kits().items():
        lst = []
        for name, (mb, loc) in objs.items():
            # lies on the floor and is lit like it (IN-5); the front shutter (FR-493); the side grille keeps Unity's unwrap
            own = 20.0 if kit.startswith("Cafe_WetStrip") else 8.0 if kit.startswith("Cafe_Roll") else None
            lst.append(mb.to_object(name, world=False, location=loc, collection=coll, lightmap=(lambda *_, d=own: d) if own else None))
            if own:
                LIGHTMAP[kit] = {"side": mb.lm["side"], "charts": mb.lm["charts"], **uv2_area(lst[-1])}
        if len(lst) > 1:                    # extra objects (the switch Toggle) are children of the main object
            for o in lst[1:]:
                o.parent = lst[0]
        out[kit] = lst
    return out


def used_materials(objs):
    names = set()
    for o in objs:
        for m in o.data.materials:
            names.add(m.name)
    return names


def write_registry(names):
    reg = {}
    for n in sorted(names):
        if n not in CM.MATERIALS:
            raise SystemExit("material %s is used by a mesh but missing in cafe_materials.py" % n)
        reg[n] = CM.MATERIALS[n]
        for state in ("_Night", "_Late"):
            if n + state in CM.MATERIALS:
                reg[n + state] = CM.MATERIALS[n + state]
    # C6B-3 (FR-643): a lit picture at the evening's strength is a white blob under the night's gain (2.0, not 1.3)
    white = [n for n, d in reg.items() if d.get("emissionTex") and max(d["emission"] or [0]) > 0.7 and not n.endswith(("_Night", "_Late")) and n + "_Night" not in reg]
    if white:
        raise SystemExit("lit pictures without a night state (cafe_materials.py, FR-643): " + ", ".join(white))
    with open(REGISTRY_OUT, "w", encoding="utf-8") as f:
        json.dump(reg, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")
    return reg


def write_content(items_ids):
    c = P.content()
    # review C2-B X1: GameAssembler.CafeChunks checks that every one of these objects has a renderer in the scene
    c["chunkObjects"] = {k: list(v) for k, v in G.EXPECTED_OBJECTS.items()}
    c["lightmap"] = LIGHTMAP                                                  # IN-4: page side in texels per object
    # "@items" transcripts come from items.json (one source for the pocket text)
    for d in c["interactables"]:
        if d.get("transcript") == "@items":
            d["transcript"] = items_ids.get(d.get("itemId"), {}).get("transcript", "")
        for key in ("itemId", "keyItemId"):
            v = d.get(key)
            if v and v not in items_ids:
                raise SystemExit("%s: %s %s is not in Assets/Game/Content/items.json" % (d["id"], key, v))
    os.makedirs(os.path.dirname(CONTENT_OUT), exist_ok=True)
    with open(CONTENT_OUT, "w", encoding="utf-8") as f:
        json.dump(c, f, ensure_ascii=False, indent=1)
        f.write("\n")
    return c


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-textures", action="store_true")
    ap.add_argument("--preview", action="store_true", help="render Captures/world/cafe_*.png after the build")
    ap.add_argument("--only-preview", default="", help="comma list of preview names (with --preview)")
    ap.add_argument("--preview-night", action="store_true", help="render Captures/world/cafe_night_floor.png (night dressing)")
    ap.add_argument("--skip-clearance", action="store_true", help="do not run the walk-path check (cafe_clearance.py)")
    a = ap.parse_args([x for x in sys.argv[1:] if x != "--"])
    t0 = time.time()
    if not a.skip_textures:
        log("textures: Tools/world/textures/cafe.py")
        subprocess.run([sys.executable, os.path.join(REPO, "Tools", "world", "textures", "cafe.py")], check=True)
    with open(ATLAS_INDEX, encoding="utf-8") as f:
        G.ATLAS.update(json.load(f))
    setup_materials()
    wlib.reset_scene()
    scene = bpy.context.scene
    cw = bpy.data.collections.new("CafeChunks"); scene.collection.children.link(cw)
    ck = bpy.data.collections.new("CafeKits"); scene.collection.children.link(ck)

    chunks = build_chunks(cw)
    kits = build_kits(ck)
    report = {"chunks": {}, "kits": {}}
    allobjs = []
    for chunk, objs in chunks.items():
        n = wlib.tri_count(objs)
        if n > TRI_LIMIT:
            raise SystemExit("%s has %d triangles (limit %d)" % (chunk, n, TRI_LIMIT))
        wlib.export_fbx(os.path.join(wlib.WORLD_DIR, chunk + ".fbx"), objs)
        check_fbx(os.path.join(wlib.WORLD_DIR, chunk + ".fbx"), G.EXPECTED_OBJECTS[chunk])
        report["chunks"][chunk] = {"tris": n, "objects": {o.name: wlib.tri_count([o]) for o in objs}}
        allobjs += objs
        log("chunk %-18s %7d tris  %s" % (chunk, n, ", ".join("%s %d" % (o.name, wlib.tri_count([o])) for o in objs)))
    for kit, objs in kits.items():
        n = wlib.tri_count(objs)
        wlib.export_fbx(os.path.join(wlib.KIT_DIR, kit + ".fbx"), objs)
        report["kits"][kit] = n
        allobjs += objs
    log("kits: %d pieces, %d tris total: %s" % (len(kits), sum(report["kits"].values()),
                                                 ", ".join("%s %d" % (k, v) for k, v in sorted(report["kits"].items()))))
    reg = write_registry(used_materials(allobjs))
    log("registry: %s (%d entries)" % (os.path.relpath(REGISTRY_OUT, REPO), len(reg)))
    with open(os.path.join(REPO, "Assets", "Game", "Content", "items.json"), encoding="utf-8") as f:
        items = {d["id"]: d for d in json.load(f)["items"]}
    c = write_content(items)
    log("content: %s (%d interactables, %d props, %d lights, %d light probes)" % (
        os.path.relpath(CONTENT_OUT, REPO), len(c["interactables"]), len(c["props"]), len(c["lights"]), len(c["lightProbes"])))
    # review D1: the walk-path clearance check (cafe_clearance.py, its own process: it rebuilds the meshes with the box recorder on)
    if a.skip_clearance:
        log("clearance check skipped (--skip-clearance)")
        report["clearance_ok"] = None
    else:
        cr = subprocess.run([sys.executable, os.path.join(HERE, "cafe_clearance.py"), "--png"], capture_output=True, text=True)
        for ln in cr.stdout.splitlines():
            if ln.startswith(("[clearance]", "  FAIL", "  INFO")) or "PASS" in ln:
                log(ln)
        report["clearance_ok"] = cr.returncode == 0
        if cr.returncode != 0:
            log("ERROR: clearance check FAILED or could not run (exit %d) %s" % (cr.returncode, cr.stderr.strip()[-400:]))
    # review C2-B X1: one-sided geometry check (cafe_faces.py): from every room the first face a ray hits must face it
    fr = subprocess.run([sys.executable, os.path.join(HERE, "cafe_faces.py")], capture_output=True, text=True)
    for ln in fr.stdout.splitlines():
        if ln.startswith(("[faces]", "  FAIL")) or ln.startswith("       "):
            log(ln)
    report["faces_ok"] = fr.returncode == 0
    if fr.returncode != 0:
        log("WARNING: one-sided face check FAILED (exit %d) %s" % (fr.returncode, fr.stderr.strip()[-400:]))
    total = sum(v["tris"] for v in report["chunks"].values())
    log("total chunk tris %d, kit tris %d, %.1f s" % (total, sum(report["kits"].values()), time.time() - t0))
    with open("/tmp/cafe_build_report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=1, sort_keys=True)
    if a.preview or a.preview_night:
        import cafe_preview
        cafe_preview.render_all(chunks, kits, c, only=[s for s in a.only_preview.split(",") if s],
                                scene_key="night" if a.preview_night else "evening")
    if not report["faces_ok"] or report["clearance_ok"] is False:
        sys.exit(1)


if __name__ == "__main__":
    main()
