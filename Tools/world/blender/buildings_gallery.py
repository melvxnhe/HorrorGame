"""buildings_gallery.py - self-check gallery of the building catalogue (owner: buildings; fill pass U2). Not the look check.

Builds one sample of every catalogue type / variant (A-F, J) in a row on a flat preview ground, all facing south (front -Y),
with the real builder functions of buildings.py, and renders their backs, sides and fronts with Cycles (CPU, 960 x 540).
Nothing is exported. The samples copy real layout entries (by id) and override position, facing, yard and front, so a back-land
"front on a narrow passage" case is shown too.

    /home/user/bpyvenv/bin/python Tools/world/blender/buildings_gallery.py [--module-dir=<dir>] [--out=/tmp/gal_] [--view=back0 ...]
    --module-dir: build with the buildings.py found there (before / after renders). --list: print the views and exit.
"""
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def opt(name, default):
    for a in sys.argv[1:]:
        if a.startswith("--" + name + "="):
            return a.split("=", 1)[1]
    return default


MD = opt("module-dir", "")
if MD:
    sys.path.insert(0, MD)
import bpy  # noqa: E402
import wlib  # noqa: E402
import buildings as B  # noqa: E402
import buildings_preview as P  # noqa: E402

NONE_FRONT = {"wall": "none", "gate": "none", "parking_pad": False}
# (layout id or None, overrides): the sample row, west to east
SAMPLES = [
    ("b_origin_juniper_house", {"front": NONE_FRONT, "yard_depth": 0.8}),   # A hip_tile, back-land style (front on a passage)
    ("b_r122n_14", {}),                                                    # A gable, block wall + pad
    ("b_mound_blueroof", {"front": NONE_FRONT, "yard_depth": 0.6}),        # A hip
    ("b_mound_boxhouse", {}),                                              # B flat
    ("b_r122n_03", {"front": NONE_FRONT, "yard_depth": 0.5}),              # B shed
    ("b_r122n_02", {}),                                                    # C garage (gable)
    ("b_origin_cream3", {"id": "b_gal_cream3"}),                            # C shop shutter (flat), 3 storeys
    ("b_pref2_yellowsign", {}),                                            # C shop glass (gable)
    ("b_pref2_dollshop", {}),                                              # D machiya
    ("_E", {}),                                                            # E apartment (first E with a lobby)
    ("b_origin_white_office", {"id": "b_gal_office"}),                      # F office
    ("_J1", {}),                                                           # J workshop, shed roof, galvalume
    ("_J2", {}),                                                           # J storage, low gable, siding
]
J_SAMPLES = {
    "_J1": {"id": "b_gal_j1", "type": "J", "zone": "core", "size": [6.0, 8.0], "storeys": 1, "height": 3.8, "roof": "shed",
            "roof_color": "grey", "wall": "galvalume_dark", "ground": "garage_shutter", "front": NONE_FRONT, "shop": None,
            "variant": 0, "yard_depth": 0.8},
    "_J2": {"id": "b_gal_j2", "type": "J", "zone": "core", "size": [5.0, 7.0], "storeys": 1, "height": 3.6, "roof": "gable",
            "roof_color": "grey", "wall": "siding_metal", "ground": "garage_shutter", "front": NONE_FRONT, "shop": None,
            "variant": 1, "yard_depth": 0.5},
}


# U2 round 2 (--jrow): nine J workshops with the layout's usual fields, variants 10-18, to show the four J forms side by side
J_ROW = [([5.5, 7.0], 3.8, "shed", "siding_metal"), ([6.5, 8.0], 4.2, "shed", "galvalume_dark"), ([4.6, 6.0], 3.4, "gable", "siding_metal"),
         ([7.0, 9.0], 4.4, "shed", "siding_metal"), ([5.0, 6.5], 3.6, "gable", "galvalume_dark"), ([6.0, 7.5], 4.0, "shed", "siding_metal"),
         ([5.8, 7.2], 3.9, "shed", "siding_metal"), ([6.8, 8.5], 4.3, "gable", "siding_metal"), ([4.8, 6.2], 3.5, "shed", "siding_metal")]
if "--jrow" in sys.argv:
    SAMPLES = [("_JR%d" % i, {}) for i in range(len(J_ROW))]
    for i, (sz, h, rf, wl) in enumerate(J_ROW):
        J_SAMPLES["_JR%d" % i] = {"id": "b_gal_jr%d" % i, "type": "J", "zone": "core", "size": sz, "storeys": 1, "height": h,
                                  "roof": rf, "roof_color": "grey", "wall": wl, "ground": "garage_shutter", "front": NONE_FRONT,
                                  "shop": None, "variant": 10 + i, "yard_depth": 1.0, "u2": "backland"}


def samples():
    L = wlib.load_layout()
    by = {b["id"]: b for b in L["buildings"]}
    out, x = [], 0.0
    for sid, ov in SAMPLES:
        if sid in J_SAMPLES:
            if "J" not in B.BUILDERS:
                continue
            b = dict(J_SAMPLES[sid])
        elif sid == "_E":
            b = dict(next(bb for bb in L["buildings"] if bb["type"] == "E" and bb["zone"] == "core" and bb.get("ground") == "lobby"
                          and bb["id"] != "b_west_brown4"))
        else:
            b = dict(by[sid])
        b.update(ov)
        W, D = b["size"]
        b["center"] = [x + W / 2, 0.0]
        b["facing"] = 180.0
        x += W + 6.0
        out.append(b)
    return out


def build(bs):
    with open(B.SIGN_INDEX, encoding="utf-8") as f:
        B.SIGNS.update(json.load(f))
    B.PREVIEW.update(B.material_preview_colors())
    wlib.reset_scene()
    B.CTX.poles, B.CTX.cars = [], []
    col = bpy.context.scene.collection
    tris = 0
    for b in bs:
        rng = random.Random(B.seed_of(b["id"], b["variant"]))
        mb = B.MB()
        B.CTX.urng = random.Random(B.seed_of(b["id"], b["variant"], "u1"))
        if hasattr(B, "begin_fill"):
            B.begin_fill(b)
        det, dec = B.MB(), B.MB()
        B.CTX.det, B.CTX.walls, B.CTX.dec = det, [], dec
        B.CTX.xf = (math.radians(180 - b["facing"]), b["center"][0], b["center"][1])
        B.BUILDERS.get(b["type"], B.build_house)(mb, b, rng)
        B.flush_walls()
        if hasattr(B, "end_fill"):
            B.end_fill()
        B.CTX.det, B.CTX.walls, B.CTX.dec, B.CTX.xf = None, None, None, None
        rot = math.radians(180 - b["facing"])
        objs = []
        for m, suffix in ((mb, ""), (det, "_detail"), (dec, "_decal")):
            if m.F:
                part = B.MB(); part.append(m, rot=rot)
                objs.append(part.to_object(b["id"] + suffix, location=(b["center"][0], b["center"][1], 0.0), collection=col))
        t = wlib.tri_count(objs)
        tris += t
        wlib.log(f"gallery {b['id']} type {b['type']} {b['roof']} {b['size']} {t} tris")
    wlib.log(f"gallery total {tris} tris")
    return tris


def views(bs):
    """back<i>: from the north looking at the backs of samples i, i+1, i+2; side<i>: oblique from the north-east corner;
    front<i>: from the south."""
    out = {}
    for i in range(0, len(bs), 3):
        g = bs[i:i + 3]
        x0 = g[0]["center"][0] - g[0]["size"][0] / 2
        x1 = g[-1]["center"][0] + g[-1]["size"][0] / 2
        dmax = max(b["size"][1] for b in g)
        cx = (x0 + x1) / 2
        out[f"back{i}"] = (cx, dmax / 2 + 17.0, 1.6, 180.0, 6.0, 60.0)
        out[f"front{i}"] = (cx, -dmax / 2 - 15.0, 1.6, 0.0, 6.0, 60.0)
    for i, b in enumerate(bs):
        W, D = b["size"]
        out[f"side{i}"] = (b["center"][0] + W / 2 + 6.0, D / 2 + 7.0, 1.6, 225.0, 8.0, 60.0)
        out[f"close{i}"] = (b["center"][0] - 2.0, -D / 2 - 7.0, 1.6, 10.0, 18.0, 55.0)     # front, balconies, from 7 m
        out[f"backc{i}"] = (b["center"][0] + 1.5, D / 2 + 6.0, 1.6, 195.0, 6.0, 60.0)      # back wall from 6 m
    return out


def render(vs, prefix, only):
    import bmesh
    g = wlib.mat("IW_PreviewGround", (0.42, 0.42, 0.40))
    bm = bmesh.new()
    wlib.add_box(bm, (100, 0, -0.05), (400, 200, 0.1), 0)
    me = bpy.data.meshes.new("pv_ground"); bm.to_mesh(me); bm.free(); me.materials.append(g)
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("pv_ground", me))
    reg = wlib.load_material_registry()
    reg.update(B.MATERIALS)
    P._texture_materials(reg)
    P._transparent_plain(reg)
    cam = P._setup()
    bpy.context.scene.cycles.samples = 16
    for name, (x, y, h, heading, pitch, fov) in vs.items():
        if only and name not in only:
            continue
        cam.location = (x, y, h)
        cam.rotation_euler = (math.radians(90 + pitch), 0.0, math.radians(-heading))
        cam.data.angle = math.radians(fov)
        out = f"{prefix}{name}.png"
        bpy.context.scene.render.filepath = out
        bpy.ops.render.render(write_still=True)
        wlib.log("gallery render", out)


def main():
    bs = samples()
    vs = views(bs)
    if "--list" in sys.argv:
        for k, v in vs.items():
            print(k, v)
        return
    build(bs)
    only = [a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--view=")]
    if "--no-render" not in sys.argv:
        render(vs, opt("out", "/tmp/gal_"), only)


if __name__ == "__main__":
    main()
