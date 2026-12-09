"""clearance_closeups.py - before / after eye-height close-ups of layout clearance spots (owner: layout, U1 rounds 2 and 3).

Not the look check: a day-like sun so forms read (as in REVIEW_U1_1), Cycles, small and few samples. Assembles only what the
spots need with Tools/world/blender/preview.py's own functions (registry materials, kit placement, ground snap): the world
chunks except backdrop / wires / mound trees, and the kit props and plants within RADIUS m of a spot, from a layout JSON.

  /home/user/bpyvenv/bin/python Tools/world/layout/clearance_closeups.py --before /tmp/layout_v3.json \
      [--after Assets/Iwatsuki/Layout/iwatsuki_layout.json] [--res 960x540] [--samples 16]
Writes Captures/world/upgrade/layout_<spot>_r2.png: before (left) | after (right), the same camera (from the after layout).
Round 3 (props: bicycles, curve mirror, signal arm, wall props):
  /home/user/bpyvenv/bin/python Tools/world/layout/clearance_closeups.py --round r3 --before /tmp/layout_v4.json
writes Captures/world/upgrade/layout_<spot>_r3.png.
"""
import argparse
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "Tools", "world", "blender"))
import json  # noqa: E402

import bpy  # noqa: E402
import mathutils  # noqa: E402
import preview as PV  # noqa: E402
import wlib  # noqa: E402

RADIUS = 22.0
SKIP_CHUNKS = ("Bldg_Backdrop", "Streets_Wires", "Streets_Backdrop", "Nature_MoundTrees")
# spot: car id, camera offset in the car's frame (towards its front, towards its left, height), look-at in the car's frame
SPOTS = [
    ("minivan012_yard", "pr_minivan_012", (5.2, 2.6, 1.6), (1.6, 0.0, 0.8)),
    ("minivan007_wall", "pr_minivan_007", (-5.6, 2.2, 1.6), (1.4, 0.0, 0.7)),
    ("keicar019_pine", "pr_keicar_019", (-4.8, -2.6, 1.6), (0.9, 0.0, 1.0)),
    ("minivan015_kerb", "pr_minivan_015", (2.8, -4.6, 1.6), (0.0, -0.4, 0.3)),
]
# round 3: (spot, prop id, camera (towards the prop's front, its left, height), look-at) in the prop's frame (after layout).
# A house bicycle faces along the house front, its left points out of the yard to the lane.
SPOTS_R3 = [
    ("bicycle031_yardwall", "pr_bicycle_031", (-1.6, 3.4, 1.6), (-0.5, 0.0, 0.55)),
    ("bicycle012_yardwall", "pr_bicycle_012", (-1.6, 3.4, 1.6), (-0.5, 0.0, 0.55)),
    ("bicycle030_porch", "pr_bicycle_030", (-1.2, 3.6, 1.6), (-0.3, 0.0, 0.55)),
    ("curvemirror010_canopy", "pr_curvemirror_010", (3.6, -2.6, 1.6), (0.0, 0.0, 2.3)),
    ("signalarm004_eave", "pr_trafficsignalarm_004", (-4.5, -5.5, 1.6), (0.0, 1.0, 4.6)),
    ("waterheater002_wall", "pr_waterheater_002", (2.6, -1.2, 1.6), (0.0, 0.0, 0.9)),
]
LABELS = {"r2": ("before (layout v3)", "after (layout v4, U1 r2)"), "r3": ("before (layout v4)", "after (layout v5, U1 r3)")}


def car_frame(p):
    f = mathutils.Vector((math.sin(math.radians(p["facing"])), math.cos(math.radians(p["facing"])), 0.0))
    left = mathutils.Vector((-f.y, f.x, 0.0))
    return mathutils.Vector((p["pos"][0], p["pos"][2], 0.0)), f, left


def near(item_xy, centres):
    return any(abs(item_xy[0] - c.x) < RADIUS and abs(item_xy[1] - c.y) < RADIUS for c in centres)


def place_instances(L, kits, mats, coll, snap, centres):
    inst = {}
    if os.path.exists(PV.PROP_INSTANCES):
        inst = json.load(open(PV.PROP_INSTANCES, encoding="utf-8")).get("instances", {})
    for p in L["props"]:
        x, y, z = p["pos"]
        if not near((x, z), centres):
            continue
        ov = inst.get(p["id"]) or {}
        k = kits.get(os.path.splitext(os.path.basename(ov["fbx"]))[0]) if ov.get("fbx") else None
        k = k or PV.find_kit(kits, p["kit"], int(p.get("variant", 0)))
        if k is not None:
            PV.place(k, coll, mats, p["id"], (x, z, snap(x, z, y)), float(p.get("facing", 0.0)), 1.0, ov.get("materials") or {})
    nat = json.load(open(PV.NATURE_IDS, encoding="utf-8")) if os.path.exists(PV.NATURE_IDS) else {}
    baked, k2k = set(nat.get("baked_ids", [])), nat.get("kind_to_kit", {})
    heights = {k: v.get("model_height") for k, v in nat.get("kit", {}).items()}
    for v in L["vegetation"]:
        if v["id"] in baked or not near(v["pos"], centres):
            continue
        spec = k2k.get(v["kind"]) or {}
        pieces = spec.get("pieces") or []
        if not pieces:
            continue
        piece = pieces[int(v.get("variant", 0)) % len(pieces)]
        k = kits.get(piece)
        if k is None:
            continue
        mh = heights.get(piece) or k.height or 1.0
        s = v["height"] / mh if v.get("height", 0) > 0 else 1.0
        if spec.get("scale_clamp"):
            s = min(max(s, spec["scale_clamp"][0]), spec["scale_clamp"][1])
        x, z = v["pos"]
        PV.place(k, coll, mats, v["id"], (x, z, snap(x, z, 0.0)), float(v.get("facing", 0.0)), s)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--before", required=True)
    ap.add_argument("--after", default=wlib.LAYOUT_PATH)
    ap.add_argument("--res", default="960x540")
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--out", default=os.path.join(REPO, "Captures", "world", "upgrade"))
    ap.add_argument("--round", default="r2", choices=("r2", "r3"))
    ap.add_argument("--only", default="", help="comma list of spot names")
    args = ap.parse_args(argv)
    global SPOTS
    if args.round == "r3":
        SPOTS = SPOTS_R3
    if args.only:
        SPOTS = [sp for sp in SPOTS if sp[0] in args.only.split(",")]
    res = tuple(int(v) for v in args.res.lower().split("x"))
    half = (res[0] // 2, res[1])
    layouts = {"before": json.load(open(args.before, encoding="utf-8")), "after": json.load(open(args.after, encoding="utf-8"))}
    after_cars = {p["id"]: p for p in layouts["after"]["props"]}
    centres = [car_frame(after_cars[cid])[0] for _, cid, _, _ in SPOTS]

    wlib.reset_scene()
    sc = bpy.context.scene
    mats = PV.Materials(False)
    lib = bpy.data.collections.new("kitlib")
    world = bpy.data.collections.new("World")
    sc.collection.children.link(world)
    kits = PV.load_kits(lib)
    for fn in sorted(os.listdir(wlib.WORLD_DIR)):
        if fn.endswith(".fbx") and not fn.startswith(SKIP_CHUNKS):
            for o in PV.import_fbx(os.path.join(wlib.WORLD_DIR, fn), world):
                if o.type == "MESH":
                    mats.assign(o)
    snapper = PV.Snapper()
    PV.setup_world(PV.TIMES["evening"])
    # day-like light so the forms read (REVIEW_U1_1 did the same); flat ambient from the preview world
    sd = bpy.data.lights.new("cl_sun", "SUN")
    sd.energy, sd.color, sd.angle = 3.2, (1.0, 0.95, 0.88), math.radians(2.0)
    so = bpy.data.objects.new("cl_sun", sd)
    world.objects.link(so)
    PV.aim(so, mathutils.Vector((-0.55, 0.45, -0.70)))
    PV.setup_render(args.samples, half)
    sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 3.0
    cam = PV.camera(sc.collection)
    cam.data.angle = math.radians(PV.WALK_FOV)
    snaps = {}
    for L in layouts.values():          # every ray before any instance exists (as preview.build does)
        for p in L["props"]:
            if near((p["pos"][0], p["pos"][2]), centres):
                snaps[(round(p["pos"][0], 3), round(p["pos"][2], 3))] = snapper(p["id"], p["pos"][0], p["pos"][2], p["pos"][1])
        for v in L["vegetation"]:
            if near(v["pos"], centres):
                snaps[(round(v["pos"][0], 3), round(v["pos"][1], 3))] = snapper(v["id"], v["pos"][0], v["pos"][1], 0.0)
    for variant in ("before", "after"):
        L = layouts[variant]
        coll = bpy.data.collections.new("inst_" + variant)
        sc.collection.children.link(coll)
        place_instances(L, kits, mats, coll, lambda x, z, y: snaps.get((round(x, 3), round(z, 3)), y), centres)
        for name, cid, off, look in SPOTS:
            c, f, left = car_frame(after_cars[cid])
            eye = c + f * off[0] + left * off[1] + mathutils.Vector((0, 0, off[2]))
            tgt = c + f * look[0] + left * look[1] + mathutils.Vector((0, 0, look[2]))
            cam.location = eye
            cam.rotation_euler = (tgt - eye).to_track_quat("-Z", "Y").to_euler()
            sc.render.filepath = os.path.join("/tmp", "clr_%s_%s.png" % (name, variant))
            bpy.ops.render.render(write_still=True)
            PV.log("rendered", name, variant)
        for o in list(coll.objects):
            bpy.data.objects.remove(o)
        bpy.data.collections.remove(coll)
    # side by side with labels (PIL from the bpy venv)
    from PIL import Image, ImageDraw
    os.makedirs(args.out, exist_ok=True)
    for name, cid, _, _ in SPOTS:
        a = Image.open("/tmp/clr_%s_before.png" % name).convert("RGB")
        b = Image.open("/tmp/clr_%s_after.png" % name).convert("RGB")
        im = Image.new("RGB", (a.width + b.width + 4, a.height), (255, 255, 255))
        im.paste(a, (0, 0))
        im.paste(b, (a.width + 4, 0))
        d = ImageDraw.Draw(im)
        for x0, t in ((0, LABELS[args.round][0]), (a.width + 4, LABELS[args.round][1])):
            d.rectangle([x0, 0, x0 + 300, 18], fill=(0, 0, 0))
            d.text((x0 + 4, 3), "%s  %s" % (cid, t), fill=(255, 255, 255))
        path = os.path.join(args.out, "layout_%s_%s.png" % (name, args.round))
        im.save(path)
        PV.log("wrote", os.path.relpath(path, REPO))


if __name__ == "__main__":
    main()
