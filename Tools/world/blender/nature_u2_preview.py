"""nature_u2_preview.py - contact sheets of the fill pass U2 nature kit (Tools/world/fill/PLAN.md, nature_U2.md).
Cycles CPU, 960 x 540, eye height 1.6 m, vertical FOV 60 (walking FOV); dusk = preview.py "evening" (lead's values), day = a
plain midday sun for reading colours. Not the look check (no FtfLook post stack).

  /home/user/bpyvenv/bin/python Tools/world/blender/nature_u2_preview.py <round> [views] [--lod1]
      views: comma list of garden, crops, street, ground (default all); light both dusk and day
Writes Captures/world/fill/nature_<view>_<dusk|day>_r<round>.png (--lod1: LOD1 meshes instead of LOD0, suffix _lod1).
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy  # noqa: E402
import wlib  # noqa: E402
import preview as PV  # noqa: E402  (lead's helpers, read-only use)
import nature_preview as NP  # noqa: E402
from mathutils import Vector, Matrix, Euler  # noqa: E402

OUT = os.path.join(wlib.REPO, "Captures", "world", "fill")
SAMPLES = 16
RES = (960, 540)
DAY = dict(sun=(1.0, 0.96, 0.88), az=20.0, el=50.0, lamps=False, night=False,
           sky=((0.70, 0.78, 0.86), (0.55, 0.68, 0.84), (0.40, 0.55, 0.78)), exposure=1.0)
LOD1 = "--lod1" in sys.argv
if "--front" in sys.argv:      # U2 round 2: sun behind the camera (SSW), so crown colours read (the default day sun is behind the trees)
    DAY = dict(DAY, az=200.0)


def scene_base(light):
    wlib.reset_scene()
    T = PV.TIMES["evening"] if light == "dusk" else DAY
    mats = PV.Materials(False)
    coll = bpy.context.scene.collection
    PV.setup_world(T)
    PV.setup_lights({"lamps": []}, T, coll)
    PV.setup_render(SAMPLES, RES)
    bpy.context.scene.view_settings.exposure = T["exposure"]
    return mats, coll


def kit(mats, piece, pos, facing=180.0, scale=1.0):
    objs = NP.import_fbx(os.path.join(wlib.KIT_DIR, piece + ".fbx"))
    drop = "_LOD0" if LOD1 else "_LOD1"
    for o in list(objs):
        if o.name.endswith(drop) or o.name.split(".")[0].endswith(drop):
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        if o.type != "MESH":
            continue
        o.matrix_world = Matrix.LocRotScale(Vector(pos), Euler((0, 0, wlib.facing_to_rot_z(facing))), Vector((scale,) * 3)) @ o.matrix_world
        mats.assign(o)


def plane(name, col, verts):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], [list(range(len(verts)))])
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*wlib.srgb_to_linear(col), 1)
    bs.inputs["Roughness"].default_value = 0.95
    o.data.materials.append(m)
    return o


def ground(col=(0.42, 0.41, 0.38), size=200):
    s = size / 2
    plane("pv_ground", col, [(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)])


def wall(x0, x1, y, h, col=(0.62, 0.60, 0.55)):
    plane("pv_wall", col, [(x0, y, 0), (x1, y, 0), (x1, y, h), (x0, y, h)])


def shoot(name, light, pos, heading, pitch):
    cam = PV.camera(bpy.context.scene.collection)
    PV.set_view(cam, pos, heading, pitch, PV.WALK_FOV)
    tag = "%s_%s_r%s%s%s" % (name, light, ROUND, "_lod1" if LOD1 else "", "_front" if "--front" in sys.argv else "")
    path = os.path.join(OUT, "nature_%s.png" % tag)
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    wlib.log("u2 preview", os.path.relpath(path, wlib.REPO))


def garden(light):
    """House front: wall stand-in 3 m away with green curtains, pots, ivy; flower beds and a garden mix in front."""
    mats, coll = scene_base(light)
    ground()
    wall(-5.5, 5.5, 3.2, 2.8)
    kit(mats, "Tree_GreenCurtain", (-3.0, 3.0, 0), 180)
    kit(mats, "Tree_PottedCluster", (-1.35, 2.9, 0), 180)
    kit(mats, "Tree_GreenCurtain_B", (0.3, 3.0, 0), 180)
    kit(mats, "Tree_PottedCluster_C", (1.8, 2.92, 0), 180)
    kit(mats, "Tree_VineWall", (3.7, 3.19, 0), 180)
    kit(mats, "Tree_PottedCluster_B", (4.8, 2.9, 0), 180)
    for i in range(3):
        kit(mats, "Tree_FlowerBed", (-3.5 + i, 1.4, 0), 180)
        kit(mats, "Tree_FlowerBed_B", (0.0 + i, 1.7, 0), 180)
    kit(mats, "Tree_GardenMix", (3.6, 1.2, 0), 180)
    kit(mats, "Tree_GardenMix_B", (-5.0, 1.0, 0), 200)
    shoot("garden", light, (-0.2, -3.6, 1.6), 0.0, -6.0)
    shoot("gardenclose", light, (-1.0, -0.6, 1.6), 0.0, -22.0)


def crops(light):
    mats, coll = scene_base(light)
    ground((0.33, 0.27, 0.21))
    kit(mats, "Tree_CropRow", (-0.5, 4.5, 0), 180)
    kit(mats, "Tree_CropRow_B", (-0.2, 3.0, 0), 180)
    kit(mats, "Tree_CropRow_C", (0.3, 6.5, 0), 180)
    kit(mats, "Tree_CropRow_Taro", (3.6, 3.0, 0), 180)
    kit(mats, "Tree_Sunflower", (-3.6, 3.6, 0), 180)
    kit(mats, "Tree_Sunflower", (4.3, 7.0, 0), 160, 0.95)
    kit(mats, "Tree_TallWeeds", (-5.2, 7.5, 0), 180)
    kit(mats, "Tree_TallWeeds", (-3.4, 8.6, 0), 60)
    kit(mats, "Tree_TallWeeds", (5.8, 4.0, 0), 120)
    shoot("crops", light, (0, -2.0, 1.6), 0.0, -8.0)


def street(light):
    mats, coll = scene_base(light)
    ground((0.55, 0.54, 0.51))
    kit(mats, "Tree_StreetTree", (-3.0, 10.0, 0), 180)
    kit(mats, "Tree_StreetTree_B", (3.5, 7.0, 0), 200)
    kit(mats, "Tree_StreetTree_C", (-9.5, 8.0, 0), 160)       # U2 round 2: crape myrtle in bloom
    kit(mats, "Tree_FlowerBed", (3.5, 5.6, 0), 180)
    kit(mats, "Tree_FlowerBed", (4.5, 5.6, 0), 180)
    shoot("street", light, (0.3, -1.0, 1.6), 0.0, 12.0)
    shoot("grate", light, (-2.0, 7.0, 1.6), 340.0, -38.0)


def ground_test(light):
    """U2 lot surfaces on a test layout (not the real one): a yard, a garden and a vegetable plot side by side, with the kit."""
    import nature_ground as NG
    tmp = "/tmp/nature_u2_ground.fbx"
    lots = [{"id": "t_yard", "use": "yard", "outline": [[-9, 2], [-2.2, 2], [-2.2, 10], [-9, 10]]},
            {"id": "t_garden", "use": "garden", "outline": [[-2, 2], [3, 2], [3, 8], [-2, 8]]},
            {"id": "t_veg", "use": "vegetable_plot", "outline": [[3.2, 2], [11, 2], [11, 12], [3.2, 12]]}]
    NG.build_ground({"lots": lots}, path=tmp)
    mats, coll = scene_base(light)
    ground((0.42, 0.41, 0.38))
    for o in NP.import_fbx(tmp):
        if o.type == "MESH":
            mats.assign(o)
    r = NG.VEG_RIDGES["t_veg"]
    free = [x for x in r if not x["planted"]]
    for i, x in enumerate(free[:3]):
        a, b = Vector(x["a"]), Vector(x["b"])
        m = (a + b) / 2
        ang = math.degrees(math.atan2(b.x - a.x, b.y - a.y))
        kit(mats, ["Tree_CropRow", "Tree_CropRow_B", "Tree_CropRow_Taro"][i], (m.x, m.y, x["top"]), ang + 90)
    kit(mats, "Tree_PottedCluster", (-6.0, 9.6, 0.02), 180)
    kit(mats, "Tree_GardenMix", (1.8, 6.8, 0.02), 200)
    shoot("ground", light, (0.0, -1.0, 1.6), 0.0, -24.0)


def weeds(light, pieces=("Tree_TallWeeds", "Tree_TallWeeds_B"), pitch=1.4, tag="weeds"):
    """U2 round 2 (review nature S2): an 9 x 6 m empty lot on dirt, items on a jittered grid `pitch` apart, pieces alternating
    (the layout's variant % 2), scale 0.8-1.15 (the layout's height / model height)."""
    import random
    mats, coll = scene_base(light)
    ground((0.40, 0.36, 0.30))
    r = random.Random("weeds")
    k = 0
    y = 4.0
    while y <= 10.0:
        x = -4.5
        while x <= 4.5:
            pc = pieces[k % len(pieces)]
            kit(mats, pc, (x + r.uniform(-0.25, 0.25), y + r.uniform(-0.25, 0.25), 0), r.uniform(0, 360), r.uniform(0.8, 1.15))
            k += 1
            x += pitch
        y += pitch
    shoot(tag, light, (0.0, -1.0, 1.6), 0.0, -14.0)


def weeds_old(light):
    weeds(light, ("Tree_TallWeeds",), 1.8, "weedsold")


VIEWS = {"garden": garden, "crops": crops, "street": street, "ground": ground_test, "weeds": weeds, "weedsold": weeds_old}

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    ROUND = args[0]
    only = args[1].split(",") if len(args) > 1 else list(VIEWS)
    os.makedirs(OUT, exist_ok=True)
    for v in only:
        for light in (("day",) if "--dayonly" in sys.argv else ("dusk", "day")):
            VIEWS[v](light)
