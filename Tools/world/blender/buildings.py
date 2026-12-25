"""buildings.py - procedural buildings of the Iwatsuki world (owner: buildings; WORLD.md, brief W§3, W§4, W§5a, W§8). The entry point; the parts are in bldg/.

One command rebuilds everything the buildings owner writes:
    /home/user/bpyvenv/bin/python Tools/world/blender/buildings.py            # textures + chunks + materials json
    /home/user/bpyvenv/bin/python Tools/world/blender/buildings.py --no-tex   # skip the texture script
    /home/user/bpyvenv/bin/python Tools/world/blender/buildings.py --preview [--view=origin ...] [--no-others]
                                                                    # also render Cycles previews to /tmp (no export needed: --no-export)
A part of them, while one works on it (seconds instead of minutes; nothing is written but the two pictures Bldg_Parts, nothing is deleted):
    ... buildings.py --only=b_pref2_dollshop2,J,Bldg_Pref2           # building ids, types (A-J, canopy ...: core and landmarks; "backdrop") or chunks
    ... buildings.py --only=b_pref2_dollshop2 --export              # writes the whole chunks these stand in and adds their materials to the registry
    ... --tex runs the texture script first
From Python: build_one(building) and build_objects(ids) return the Blender objects of a building exactly as main() makes them.

Reads every building of Assets/Iwatsuki/Layout/iwatsuki_layout.json and builds it at its true world position
(Blender X east, Y north = layout z, Z up). Core buildings get catalogue detail (W§4 A-G), backdrop buildings are
cheap boxes with roof shapes and a window atlas, landmarks (condo tower, station, bell tower) are modelled.
Writes Assets/Iwatsuki/Art/World/Bldg_*.fbx (via wlib.export_fbx) and Tools/world/materials/buildings.json.
Deterministic: every random choice comes from random.Random(md5(building id + variant)).
"""
import json
import math
import os
import random
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import wlib  # noqa: E402
import shop_rooms  # noqa: E402,F401
import backdrop_kit  # noqa: E402
import entrances  # noqa: E402
import window_rims  # noqa: E402
# Every public name of the parts is a name of this module too (buildings_gallery.py, check_houses.py ... use them). A new function or material in a part needs
# no line here; only a new module does.
from bldg import far, shade  # noqa: E402
from bldg.core import *  # noqa: E402,F401,F403
from window_rims import RIM, rim_look  # noqa: E402,F401
from bldg.walls import *  # noqa: E402,F401,F403
from bldg.windows import *  # noqa: E402,F401,F403
from bldg.signs import *  # noqa: E402,F401,F403
from bldg.fittings import *  # noqa: E402,F401,F403
from bldg.roofs import *  # noqa: E402,F401,F403
from entrances import back_door, door  # noqa: E402,F401
from bldg.balcony import *  # noqa: E402,F401,F403
from bldg.marks import *  # noqa: E402,F401,F403
from bldg.yard import *  # noqa: E402,F401,F403
from bldg.house import *  # noqa: E402,F401,F403
from bldg.shops import *  # noqa: E402,F401,F403
from bldg.boxes import *  # noqa: E402,F401,F403
from bldg.sheds import *  # noqa: E402,F401,F403
from bldg.scaffold import *  # noqa: E402,F401,F403
from bldg.blocks import *  # noqa: E402,F401,F403
from bldg.landmarks import *  # noqa: E402,F401,F403
from bldg.backdrop import *  # noqa: E402,F401,F403
# what this file itself uses
from bldg.core import (CAR_DIMS, CTX, FILL, GOODS_INDEX, KEEP, MARKS_INDEX, MAT_JSON, MATERIALS, MB, PREVIEW, REPO, SIGN_INDEX, STATS, STORE_INDEX, YARD,  # noqa: E402
                       begin_fill, end_fill, get_bmat, load_props, material_preview_colors, parts_cells, seed_of, write_parts)
from bldg.walls import flush_walls  # noqa: E402
from bldg.signs import SIGNS  # noqa: E402
from bldg.roofs import roof_kit  # noqa: E402
from bldg.marks import MARKS, side_wall_marks  # noqa: E402
from bldg.yard import LAYOUT_WALLS, layout_front_has_wall  # noqa: E402
from bldg.house import build_house  # noqa: E402
from bldg.shops import GOODS, STORE_GOODS, build_machiya, build_shop_house, room_object  # noqa: E402
from bldg.boxes import build_box_house  # noqa: E402
from bldg.sheds import build_workshop  # noqa: E402
from bldg.blocks import build_apartment, build_office  # noqa: E402
from bldg.landmarks import build_bell_tower, build_canopy, build_civic, build_station, build_tower  # noqa: E402
from bldg.backdrop import PLAN, build_backdrop  # noqa: E402

CHUNK_SPLIT = 270000   # U2: core chunks over this many tris are split (budget 300 k per chunk FBX)
KITS = {}       # ST-10 / ST-11: building id -> thin parts (MB)
ROOMS = {}      # ST-9: building id -> (rooms, panes)
RIMS = {}       # r3: building id -> window rims near the walk routes
LAYOUT = {}     # the layout file, once load_data() has read it
BUILDERS = {"A": build_house, "B": build_box_house, "C": build_shop_house, "D": build_machiya, "E": build_apartment,
            "F": build_office, "G": build_civic, "canopy": build_canopy, "bell_tower": build_bell_tower,
            "I_station": build_station, "H": build_tower, "J": build_workshop}
LANDMARKS = {"H", "I_station", "bell_tower"}


# =============================================================================================== chunks
def chunk_of(b):
    t = b["type"]
    if t in LANDMARKS:
        return "Bldg_Landmarks"
    if t in ("G", "canopy"):
        return "Bldg_Civic"
    if b["zone"] == "core":
        fr = b.get("frontage")
        if b["id"].startswith(("b_origin", "b_west_pharmacy", "b_builder")) or (fr == "r122" and b.get("side") == "L") or fr == "r122_w":
            return "Bldg_R122_North"
        if fr in ("r122", "p1_south") or b["id"] in ("b_p2_clinic", "b_west_brown4"):
            return "Bldg_R122_South"
        if fr in ("rail_road", "p6_cross"):
            return "Bldg_RailRoad"
        if fr == "lane_mound" or b["id"].startswith("b_mound"):
            return "Bldg_MoundLane"
        if fr == "pref2" or b["id"].startswith("b_pref2"):
            return "Bldg_Pref2"
        return "Bldg_BackLanes"
    x, z = b["center"]
    if x < -60:
        return "Bldg_Backdrop_West"
    if x > 230:
        return "Bldg_Backdrop_East"
    if z > 20:
        return "Bldg_Backdrop_North"
    return "Bldg_Backdrop_South"


def split_chunks(chunks):
    """U2: the back-land infill makes core chunks grow; a chunk over CHUNK_SPLIT tris is split west -> east into <chunk>,
    <chunk>_2, ... (Unity loads every FBX of Art/World; split parts no longer written are deleted by a full run)."""
    for ch in sorted(list(chunks)):
        est = sum(m.tris() + (d.tris() if d else 0) + (e.tris() if e else 0) for _, m, _, d, e in chunks[ch])
        if est > CHUNK_SPLIT:
            k = int(math.ceil(est / (CHUNK_SPLIT * 0.9)))
            items = sorted(chunks.pop(ch), key=lambda it: it[0]["center"][0])
            acc, part, groups = 0, [], []
            for it in items:
                t_ = it[1].tris() + (it[3].tris() if it[3] else 0) + (it[4].tris() if it[4] else 0)
                if part and acc + t_ > est / k * 1.02 and len(groups) < k - 1:
                    groups.append(part); part, acc = [], 0
                part.append(it); acc += t_
            groups.append(part)
            for i, g in enumerate(groups):
                chunks[ch if i == 0 else f"{ch}_{i + 1}"] = g
            wlib.log(f"{ch}: ~{est} tris, split into {len(groups)} chunks")


# =============================================================================================== one building
def load_data():
    """The layout, and what the modules read before the first building: indexes of the picture atlases, poles, props, walls and walk routes. Once per process."""
    if LAYOUT:
        return LAYOUT
    for path, table in ((SIGN_INDEX, SIGNS), (GOODS_INDEX, GOODS), (STORE_INDEX, STORE_GOODS), (MARKS_INDEX, MARKS)):
        with open(path, encoding="utf-8") as f:
            table.update(json.load(f))
    write_parts()
    PREVIEW.update(material_preview_colors())
    L = wlib.load_layout()
    LAYOUT_WALLS.extend(L.get("walls", []))
    CTX.poles = [(p["pos"][0], p["pos"][1], float(p.get("height", 12.0))) for p in L.get("poles", [])]
    CTX.cars = [(p["id"], p["kit"], p["pos"][0], p["pos"][2], float(p.get("facing", 0.0))) for p in L.get("props", [])
                if p["kit"] in CAR_DIMS]
    CTX.lanes = [([tuple(p[:2]) for p in r["polyline"]], r["width"] / 2) for r in L["roads"] if r["kind"] == "lane" and r.get("zone") == "core"]
    load_props(L)
    window_rims.set_routes(L["walk_route"], L["walk_route_2"])
    PLAN.update(backdrop_kit.plan(L))
    LAYOUT.update(L)
    return LAYOUT


def is_core(b):
    """Built with catalogue detail by one of BUILDERS (else a cheap backdrop house)."""
    return b["zone"] == "core" or b["type"] in BUILDERS and b["type"] in LANDMARKS | {"G", "canopy"}


def build_mesh(b):
    """The polygons of one building in its own frame (front = -y, centre at the origin): (b, mb, core, det, dec). Its thin roof parts, shop rooms and window
    rims go to KITS, ROOMS and RIMS under its id."""
    rng = random.Random(seed_of(b["id"], b["variant"]))
    W, D = b["size"]
    if b.get("front") and b["front"].get("wall") in ("block", "block_fence") and layout_front_has_wall(b, W, D):
        b["_skip_front"] = True
    mb = MB()
    core = is_core(b)
    CTX.urng = random.Random(seed_of(b["id"], b["variant"], "u1"))
    det = MB() if core else None
    dec = MB() if core else None
    CTX.det, CTX.walls, CTX.dec = det, ([] if core else None), dec
    CTX.xf = (math.radians(180 - b["facing"]), b["center"][0], b["center"][1])
    CTX.home = tuple(b["center"])
    CTX.era = era_of(b)
    CTX.bid, CTX.rooms, CTX.panes = b["id"], ([] if core else None), ([] if core else None)
    CTX.kit = MB()
    CTX.rims = window_rims.Rims() if core else None
    CTX.notes, CTX.shop_floor = {}, 0.1
    if core:
        begin_fill(b)
        fn = BUILDERS.get(b["type"], build_house)
        fn(mb, b, rng)
        side_wall_marks(mb, b)
        roof_kit(mb, b)
        flush_walls()
        end_fill()
        shade.house(b, [mb, det, CTX.kit], parts_cells(), MATERIALS, CTX.era)         # P0: corner shade, touching sides, wear of the small parts
        far.unseen(b, mb, det, CTX.kit)
    else:
        build_backdrop(mb, b, rng)
    if CTX.rims is not None:
        RIMS[b["id"]] = CTX.rims.seen(*CTX.xf)
    CTX.rims = None
    CTX.det, CTX.walls, CTX.dec, CTX.xf = None, None, None, None
    if CTX.rooms:
        ROOMS[b["id"]] = (CTX.rooms, CTX.panes)
    CTX.rooms = CTX.panes = None
    if CTX.kit.F:
        KITS[b["id"]] = CTX.kit
    CTX.kit = None
    return b, mb, core, det, dec


def place(b):
    """(rotation, position) of a building: its own frame -> the world."""
    return math.radians(180 - b["facing"]), (b["center"][0], b["center"][1], 0.0)


def core_objects(item, collection):
    """The objects a core building has for itself: <id>, <id>_detail, <id>_pane, <id>_shop_detail."""
    b, mb, _, det, _ = item
    rot, at = place(b)
    part = MB()
    part.append(mb, rot=rot)
    objs = far.objects(part, mb.gone, b["id"], at, collection)          # P12: without the faces nobody sees
    if det is not None and det.F:   # U1: small parts without collider (IwWorldConfig.NoColliderTokens "detail"); P12: the thin and tiny ones as <id>_detail_fine, which end at 40 m
        dpart = MB()
        dpart.append(det, rot=rot)
        objs += far.objects(dpart, det.gone, b["id"] + "_detail", at, collection, split=True)
    if b["id"] in ROOMS:   # ST-9: "_pane" (collider in the glass plane, never an occluder) and "_shop_detail" (no collider)
        rooms, panes = ROOMS[b["id"]]
        pp = MB()
        for q in panes:
            pp.append(q, rot=rot)
        objs.append(pp.to_object(b["id"] + "_pane", location=at, collection=collection))
        objs.append(room_object(b["id"] + "_shop_detail", rooms, rot, at, collection))
        wlib.log("shop room", b["id"], sum(r.tris() for _, _, r in rooms), "tris")
    return objs


def shared_objects(name, items, collection):
    """What several buildings have in one object, already at its place in the world: <name>_roofkit_detail, and per cell <name>_c14_12_Merged, _decal, _glow_decal."""
    objs = []
    kits = MB()
    for b, *_ in items:
        if b["id"] in KITS:
            rot, at = place(b); kits.append(KITS[b["id"]], rot=rot, off=at)
    if kits.F:     # ST-10 / ST-11: thin roof and balcony parts, one object per chunk (no collider "detail", no shadow: IwWorldBuilder.Fronts.cs; cut into cells there: IwWorldBuilder.Far.cs)
        objs.append(kits.to_object(name + "_roofkit_detail", collection=collection))
        wlib.log(f"{name}: roof kit {kits.tris()} tris")
    # P12: far houses, decals and light on walls in cells: one mesh of 300 m stood in every picture with all its triangles; 80 m hide behind the houses before them (a third of the triangles, 3 draws more)
    for cell, part in cells(items, 80.0).items():
        merged, decals = MB(), MB()
        for b, mb, core, _, dec in part:
            rot, at = place(b)
            if not core:
                merged.append(mb, rot=rot, off=at)
            elif dec is not None and dec.F:
                decals.append(dec, rot=rot, off=at)
        if merged.F:
            objs.append(merged.to_object(name + cell + "_Merged", collection=collection))
        if decals.F:   # U1 round 2: transparent contact shadows / oil stains (no collider, "decal")
            objs.append(decals.to_object(name + cell + "_decal", collection=collection))
        rims = [p for b, *_ in part for p in RIMS.get(b["id"], [])]
        if rims:       # r3: light of the lit windows on the wall round them ("_decal": no collider, no shadow; IwWorldBuilder.Fronts.cs: no lightmap)
            objs.append(window_rims.to_object(bpy, name + cell + "_glow_decal", rims, get_bmat, collection))
            wlib.log(f"{name}{cell}: window rims {2 * len(rims)} tris")
    return objs


def cells(items, size):
    """The buildings of a chunk by the cell of `size` metres their middle stands in: {"_c14_12": [items]}; {"": items} when there is one building only."""
    if len(items) < 2:
        return {"": items}
    out = {}
    for it in items:
        out.setdefault("_c%02d_%02d" % tuple(math.floor((q + 1000) / size) for q in it[0]["center"]), []).append(it)
    return dict(sorted(out.items()))


def build_one(b, collection=None):
    """Builds one building (an entry of the layout, or a dict like one) at its place in the world and returns its Blender objects. <id>, <id>_detail, <id>_pane
    and <id>_shop_detail are the objects of a full run; <id>_roofkit_detail, <id>_decal and <id>_glow_decal are its share of the chunk objects with these
    endings, and a backdrop house comes as <id>_Merged. The scene is not emptied first."""
    load_data()
    collection = collection or bpy.context.scene.collection
    item = build_mesh(b)
    return (core_objects(item, collection) if item[2] else []) + shared_objects(b["id"], [item], collection)


def select(words):
    """Buildings of the layout by id, type ("A" ... "J", "canopy", ...: those with catalogue detail; "backdrop": the cheap ones) or chunk ("Bldg_Pref2"; "_2" and
    so on mean the same chunk), in the order of the layout."""
    words = [re.sub(r"^(Bldg_\w+?)_\d+$", r"\1", w) for w in words]
    known = {w: 0 for w in words}
    out = []
    for b in load_data()["buildings"]:
        if b["type"] == "cafe":
            continue                      # Phase C café (b_cafe_yotaka): built by Tools/world/cafe/cafe_build.py (Cafe_* chunks)
        hit = [w for w in words if w in (b["id"], chunk_of(b), b["type"] if is_core(b) else "backdrop")]
        for w in hit:
            known[w] += 1
        if hit:
            out.append(b)
    assert all(known.values()), ("no such building, type or chunk", [w for w, n in known.items() if not n])
    return out


def build_objects(words, collection=None):
    """build_one() for all buildings that select() finds: [objects]."""
    return [o for b in select([words] if isinstance(words, str) else words) for o in build_one(b, collection)]


# =============================================================================================== all of them
def main():
    t0 = time.time()
    args = sys.argv[1:]
    only = [w for a in args if a.startswith("--only=") for w in a.split("=", 1)[1].split(",") if w]
    export = "--export" in args if only else "--no-export" not in args
    shade.FAST = shade.FAST or "--fast" in args                             # P0: no rays, no corner shade: only for a quick look at forms
    if "--tex" in args if only else "--no-tex" not in args:
        subprocess.run([sys.executable, os.path.join(REPO, "Tools", "world", "textures", "buildings_textures.py")], check=True)
    wlib.reset_scene()
    L = load_data()
    if only:
        todo = select(only)
        if export:                        # a chunk is one file: all of it, so that it is split as in a full run
            todo = select(sorted({chunk_of(b) for b in todo}))
    else:
        todo = [b for b in L["buildings"] if b["type"] != "cafe"]           # Phase C café (b_cafe_yotaka): built by Tools/world/cafe/cafe_build.py (Cafe_* chunks)
    chunks = {}
    for b in todo:
        chunks.setdefault(chunk_of(b), []).append(build_mesh(b))
    os.makedirs(wlib.WORLD_DIR, exist_ok=True)
    split_chunks(chunks)
    for fn_ in os.listdir(wlib.WORLD_DIR):   # stale split parts of an earlier run
        m_ = re.match(r"(Bldg_[A-Za-z0-9]+(?:_[A-Za-z0-9]+)*)_(\d+)\.fbx(\.meta)?$", fn_)
        if m_ and export and not only and f"{m_.group(1)}_{m_.group(2)}" not in chunks:
            os.remove(os.path.join(wlib.WORLD_DIR, fn_))
            wlib.log("removed stale split chunk", fn_)
    col = bpy.context.scene.collection
    report = {}
    for ch in sorted(chunks):
        objs = [o for item in chunks[ch] if item[2] for o in core_objects(item, col)] + shared_objects(ch, chunks[ch], col)
        tris = wlib.tri_count(objs)
        report[ch] = {"objects": len(objs), "buildings": len(chunks[ch]), "tris": tris}
        assert tris < 300000, (ch, tris)   # U1 budget (PLAN.md, DECISIONS U1-1)
        if export:
            wlib.export_fbx(os.path.join(wlib.WORLD_DIR, ch + ".fbx"), objs)
        wlib.log(f"{ch}: {len(chunks[ch])} buildings, {len(objs)} objects, {tris} tris")
    total = sum(r["tris"] for r in report.values())
    materials = 0
    if export or not only:
        materials = write_registry(add=bool(only))
    with open("/tmp/buildings_report.json", "w") as f:
        json.dump({"chunks": report, "total_tris": total, "materials": materials, "windows": STATS, "yard": YARD, "fill": FILL}, f, indent=1,
                  sort_keys=True)
    wlib.log(f"total {total} tris in {len(report)} chunks, {materials} materials, windows {STATS}, {time.time() - t0:.1f} s")
    wlib.log("front yards (U1 round 2): " + ", ".join(f"{k} {round(v, 1)}" for k, v in YARD.items()))
    wlib.log("outline (ST-10, ST-11, ST-13): " + ", ".join(f"{k} {v}" for k, v in sorted(backdrop_kit.STATS.items())))
    wlib.log("entrances (P3): " + ", ".join(f"{k} {v}" for k, v in entrances.STAT.items()))
    wlib.log("window rims (r3): " + ", ".join(f"{k} {v}" for k, v in window_rims.STATS.items()) + f", {sum(len(v) for v in RIMS.values()) * 2} tris near the walk routes")
    wlib.log("cost (P12): " + ", ".join(f"{k} {v}" for k, v in far.STATS.items()))
    wlib.log("fill (U2): " + ", ".join(f"{k} {v}" for k, v in FILL.items()))
    if "--preview" in args:
        import buildings_preview
        buildings_preview.render_all(L, only=[a.split("=", 1)[1] for a in args if a.startswith("--view=")], materials=MATERIALS)


def registry_of(used):
    """The registry entries for the materials `used` (names that meshes carry)."""
    # a used material's <name>_Night state (IwNightEmissives swap, 2026-12-09) is listed too, though no mesh carries it
    keep = set(used) | set(KEEP) | {k for k in MATERIALS if k.endswith("_Night") and k[:-len("_Night")] in used}
    return {k: {kk: vv for kk, vv in v.items() if kk != "note" or vv} for k, v in MATERIALS.items() if k in keep}


def write_registry(add=False):
    """Tools/world/materials/buildings.json: the materials that the objects of the scene carry. add: keep what is in the file (a part of the buildings was built).
    Returns their number."""
    out = registry_of({m.name for o in bpy.data.objects if o.type == "MESH" for m in o.data.materials})
    if add and os.path.exists(MAT_JSON):
        with open(MAT_JSON, encoding="utf-8") as f:
            out = {**json.load(f), **out}
    os.makedirs(os.path.dirname(MAT_JSON), exist_ok=True)
    with open(MAT_JSON, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, sort_keys=True, ensure_ascii=False)
        f.write("\n")
    return len(out)


if __name__ == "__main__":
    main()
