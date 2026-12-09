"""nature_u1_preview.py - before/after close-up renders of the nature owner's assets for asset upgrade U1
(Tools/world/upgrade/PLAN.md, nature_U1.md). Cycles CPU, 960 x 540, eye height 1.6 m, vertical FOV 60 (walking FOV).
Not the look check (no FtfLook post stack); dusk light and materials as preview.py (lead) does it.

  /home/user/bpyvenv/bin/python Tools/world/blender/nature_u1_preview.py kit   <tag>   # cherry, broadleaf, garden, hedge, weeds
  /home/user/bpyvenv/bin/python Tools/world/blender/nature_u1_preview.py world <tag>   # wallbase, kerb, mound (nature + buildings
                                                                                          #  chunks, grey road stand-ins)
  /home/user/bpyvenv/bin/python Tools/world/blender/nature_u1_preview.py ground <tag> [Nature_Mound.fbx]  # mound ground, no trees
Writes Captures/world/upgrade/nature_<view>_<tag>.png (tag = before | after). Optional third arg: comma list of views.
Kit views place the Tree_* kit pieces on a plain ground plane against a dusk sky; world views load the nature and buildings chunks
(the streets FBX may be absent in this checkout: grey stand-ins for roads and pavements are added).
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy  # noqa: E402
import wlib  # noqa: E402
import preview as PV  # noqa: E402  (lead's helpers: materials, dusk world and sun, render settings; read-only use)
import nature_lib as NL  # noqa: E402
import nature_preview as NP  # noqa: E402
from mathutils import Vector, Matrix, Euler  # noqa: E402

OUT = os.path.join(wlib.REPO, "Captures", "world", "upgrade")
SAMPLES = 20
RES = (960, 540)


def scene_base(night=False):
    wlib.reset_scene()
    T = PV.TIMES["night" if night else "evening"]
    mats = PV.Materials(night)
    coll = bpy.context.scene.collection
    PV.setup_world(T)
    PV.setup_lights({"lamps": []}, T, coll)
    PV.setup_render(SAMPLES, RES)
    bpy.context.scene.view_settings.exposure = T["exposure"]
    return mats, coll


def kit_obj(mats, coll, piece, pos, facing=180.0, scale=1.0):
    objs = NP.import_fbx(os.path.join(wlib.KIT_DIR, piece + ".fbx"))
    for o in objs:
        if o.type != "MESH":
            continue
        o.matrix_world = Matrix.LocRotScale(Vector(pos), Euler((0, 0, wlib.facing_to_rot_z(facing))), Vector((scale,) * 3)) @ o.matrix_world
        mats.assign(o)
    return objs


def ground_plane(coll, col=(0.30, 0.28, 0.24), size=400, z=0.0):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, z))
    o = bpy.context.object
    m = bpy.data.materials.new("PV_GroundStandin")
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*wlib.srgb_to_linear(col), 1)
    bs.inputs["Roughness"].default_value = 0.95
    o.data.materials.append(m)
    return o


def shoot(cam, name, tag, pos, heading, pitch):
    PV.set_view(cam, pos, heading, pitch, PV.WALK_FOV)
    path = os.path.join(OUT, "nature_%s_%s.png" % (name, tag))
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    wlib.log("u1 preview", os.path.relpath(path, wlib.REPO))


# ---------------------------------------------------------------- kit views (camera looks north; dusk sun from WNW, az 285 el 10)

def kit_views(tag, only):
    def want(v):
        return not only or v in only
    if want("cherry"):
        mats, coll = scene_base()
        ground_plane(coll)
        kit_obj(mats, coll, "Tree_Cherry", (0, 7.0, 0), facing=200)
        cam = PV.camera(coll)
        shoot(cam, "cherry", tag, (0.4, 0, 1.6), 0.0, 18.0)
    if want("broadleaf"):
        mats, coll = scene_base()
        ground_plane(coll)
        kit_obj(mats, coll, "Tree_Broadleaf_0", (-5.5, 14.0, 0), facing=170)
        kit_obj(mats, coll, "Tree_Broadleaf_1", (7.0, 17.0, 0), facing=120)
        cam = PV.camera(coll)
        shoot(cam, "broadleaf", tag, (0, 0, 1.6), 0.0, 17.0)
    if want("garden"):
        mats, coll = scene_base()
        ground_plane(coll, (0.36, 0.35, 0.33))
        kit_obj(mats, coll, "Tree_PineNiwaki", (-1.4, 4.6, 0), facing=160)
        kit_obj(mats, coll, "Tree_JuniperColumn", (1.9, 5.2, 0), facing=200)
        kit_obj(mats, coll, "Tree_Shrub", (0.2, 6.6, 0), facing=180)
        cam = PV.camera(coll)
        shoot(cam, "garden", tag, (0, 0, 1.6), 0.0, 6.0)
    if want("hedge"):
        mats, coll = scene_base()
        ground_plane(coll, (0.36, 0.35, 0.33))
        for i in range(-4, 5):
            kit_obj(mats, coll, "Tree_Hedge", (i * 1.0, 3.0, 0), facing=180)
        cam = PV.camera(coll)
        shoot(cam, "hedge", tag, (0.6, 0, 1.6), 345.0, -14.0)
    if want("weeds"):
        mats, coll = scene_base()
        ground_plane(coll, (0.34, 0.33, 0.31))
        kit_obj(mats, coll, "Tree_Weeds", (-0.9, 2.6, 0), facing=180)
        kit_obj(mats, coll, "Tree_GrassPatch", (1.2, 3.0, 0), facing=180)
        cam = PV.camera(coll)
        shoot(cam, "weeds", tag, (0, 0, 1.6), 0.0, -24.0)


# ---------------------------------------------------------------- world views (nature + buildings chunks, road stand-ins)

def wall_view(lay, bid, back=2.4, along=0.0, side=1.0, pitch=-24.0):
    """Camera on the street side of a building's front-yard wall, `back` m out, `along` m along it, looking back at the wall
    foot obliquely (side = which end it looks towards)."""
    b = [x for x in lay["buildings"] if x["id"] == bid][0]
    W, D = b["size"]
    P = NL.building_frame(b)
    yd = float(b.get("yard_depth", 0.0))
    yw = -D / 2 - yd + 0.25
    a = Vector(P(-W / 2, yw)), Vector(P(W / 2, yw))
    mid = (a[0] + a[1]) / 2
    d = (a[1] - a[0]).normalized()
    th = math.radians(180 - b["facing"])
    n = Vector((math.sin(th), -math.cos(th)))
    eye = mid + n * back + d * along
    tgt = mid + d * (along + side * 2.6)
    v = tgt - eye
    heading = math.degrees(math.atan2(v.x, v.y)) % 360
    return (eye.x, eye.y, 1.6), heading, pitch


def world_views(tag, only):
    def want(v):
        return not only or v in only
    lay = wlib.load_layout()
    mats, coll = scene_base()
    n = 0
    for fn in sorted(os.listdir(wlib.WORLD_DIR)):
        if fn.endswith(".fbx") and (fn.startswith("Nature_") or fn.startswith("Bldg_")) and os.path.getsize(os.path.join(wlib.WORLD_DIR, fn)) > 1000:
            for o in PV.import_fbx(os.path.join(wlib.WORLD_DIR, fn), coll):
                if o.type == "MESH":
                    mats.assign(o)
            n += 1
    wlib.log("u1 world: chunks", n)
    # vegetation kit instances (not baked) and grey road / pavement stand-ins (streets owner's FBX may be LFS pointers here)
    import json
    lib = bpy.data.collections.new("kitlib")
    kits = PV.load_kits(lib)
    PV.place_vegetation(lay, kits, mats, coll, lambda i, x, z, y: 0.0)
    NP.context_standins(lay, (40, 40), 400)
    for o in list(bpy.data.objects):
        if o.name.startswith("Cube") or o.name.startswith("Plane"):
            bpy.data.objects.remove(o)       # building boxes and the big plane of the stand-ins: chunks are real here
    ground_plane(coll, (0.30, 0.29, 0.27), size=1200, z=-0.03)
    cam = PV.camera(coll)
    if want("wallbase"):
        pos, hd, pt = wall_view(lay, "b_mlse_05", back=2.3, along=-1.0, side=1.0)
        shoot(cam, "wallbase", tag, pos, hd, pt)
    if want("wallbase2"):
        pos, hd, pt = wall_view(lay, "b_origin_juniper_house", back=2.6, along=1.5, side=-1.0, pitch=-18.0)
        shoot(cam, "wallbase2", tag, pos, hd, pt)
    if want("mound"):
        sp = [s for s in lay["spawns"] if s["id"] == "mound"][0]
        loc = wlib.lay2bl(sp["pos"])
        shoot(cam, "mound", tag, (loc[0], loc[1], 1.6), sp["facing"], sp.get("pitch", 0.0))


def ground_view(tag, fbx):
    """Mound ground variety (U1 task D): only the Nature_Mound chunk `fbx` (no trees, so the dusk light reaches the ground),
    camera on the mound top beside the shrine forecourt looking across gravel, steps and slope."""
    lay = wlib.load_layout()
    mats, coll = scene_base()
    for o in PV.import_fbx(fbx, coll):
        if o.type == "MESH":
            mats.assign(o)
    ground_plane(coll, (0.30, 0.29, 0.27), size=600, z=-0.03)
    M = NL.Mound(lay)
    perp = Vector((M.stair_dir.y, -M.stair_dir.x))
    eye = M.shrine - M.stair_dir * 2.6 + perp * 2.2
    z = M.height(tuple(eye)) + 1.6
    v = (M.shrine - perp * 1.5) - eye
    heading = math.degrees(math.atan2(v.x, v.y)) % 360
    cam = PV.camera(coll)
    shoot(cam, "ground", tag, (eye.x, eye.y, z), heading, -22.0)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    mode, tag = args[0], args[1]
    only = set(args[2].split(",")) if len(args) > 2 else set()
    os.makedirs(OUT, exist_ok=True)
    if mode == "ground":
        ground_view(tag, args[2] if len(args) > 2 else os.path.join(wlib.WORLD_DIR, "Nature_Mound.fbx"))
    else:
        (kit_views if mode == "kit" else world_views)(tag, only)
