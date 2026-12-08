"""nature_preview.py - self-check renders of the nature owner's FBX (re-imported, so the export is checked too).

  /home/user/bpyvenv/bin/python Tools/world/blender/nature_preview.py mound  [out.png] [--night]
  /home/user/bpyvenv/bin/python Tools/world/blender/nature_preview.py kit    [out.png]
  /home/user/bpyvenv/bin/python Tools/world/blender/nature_preview.py top    [out.png]
  /home/user/bpyvenv/bin/python Tools/world/blender/nature_preview.py shrine [out.png] [--notrees]

Cycles CPU, 960 x 540 (the container has no EGL, so Workbench cannot render here). The `mound` view is the layout spawn
"mound" (W§3.5 / W§10, P4 view): eye 1.6 m, vertical FOV 60 (CLAUDE.md camera). Grey stand-ins for the road, pavement,
railway, board fence and buildings are added for orientation only; they are not exported and belong to other owners.
Not the look check (no FtfLook post stack here).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import wlib  # noqa: E402
import nature_lib as NL  # noqa: E402
from mathutils import Vector  # noqa: E402

OUT_DIR = "/tmp/nature_preview"


def import_fbx(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path)
    return [o for o in bpy.data.objects if o not in before]


def setup_materials():
    reg = NL.MATERIALS
    for m in bpy.data.materials:
        name = m.name.split(".")[0]
        if name not in reg:
            continue
        e = reg[name]
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        outn = nt.nodes.new("ShaderNodeOutputMaterial")
        bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bs.outputs[0], outn.inputs[0])
        bs.inputs["Roughness"].default_value = 1.0 - e["smoothness"]
        bs.inputs["Metallic"].default_value = e["metallic"]
        tint = NL.wlib.srgb_to_linear(e["color"])
        if e["albedo"] and os.path.exists(os.path.join(wlib.REPO, e["albedo"])):
            img = bpy.data.images.load(os.path.join(wlib.REPO, e["albedo"]), check_existing=True)
            tx = nt.nodes.new("ShaderNodeTexImage")
            tx.image = img
            tx.interpolation = "Linear"
            mp = nt.nodes.new("ShaderNodeMapping")
            tc = nt.nodes.new("ShaderNodeTexCoord")
            mp.inputs["Scale"].default_value = (e["tiling"][0], e["tiling"][1], 1)
            nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
            nt.links.new(mp.outputs[0], tx.inputs["Vector"])
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = 1.0
            nt.links.new(tx.outputs["Color"], mix.inputs[6])
            mix.inputs[7].default_value = (*tint, 1)
            nt.links.new(mix.outputs[2], bs.inputs["Base Color"])
            if e["cutout"]:
                # alpha test at 0.5 like Standard Cutout
                gt = nt.nodes.new("ShaderNodeMath")
                gt.operation = "GREATER_THAN"
                gt.inputs[1].default_value = 0.5
                nt.links.new(tx.outputs["Alpha"], gt.inputs[0])
                # emulate Unity's backface culling: cards are double-sided by duplicated faces, Cycles must skip the back one
                geo = nt.nodes.new("ShaderNodeNewGeometry")
                inv = nt.nodes.new("ShaderNodeMath")
                inv.operation = "SUBTRACT"
                inv.inputs[0].default_value = 1.0
                nt.links.new(geo.outputs["Backfacing"], inv.inputs[1])
                mul = nt.nodes.new("ShaderNodeMath")
                mul.operation = "MULTIPLY"
                nt.links.new(gt.outputs[0], mul.inputs[0])
                nt.links.new(inv.outputs[0], mul.inputs[1])
                nt.links.new(mul.outputs[0], bs.inputs["Alpha"])
        else:
            bs.inputs["Base Color"].default_value = (*tint, 1)


def grey(name, col):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*wlib.srgb_to_linear(col), 1)
    bs.inputs["Roughness"].default_value = 0.9
    return m


def strip_mesh(name, polyline, half_w, z, mat, off=0.0):
    """Flat strip along a 2D polyline between lateral offsets off-half_w .. off+half_w (left positive)."""
    verts, faces = [], []
    for i, p in enumerate(polyline):
        a = Vector(polyline[max(i - 1, 0)])
        b = Vector(polyline[min(i + 1, len(polyline) - 1)])
        d = (b - a).normalized()
        n = Vector((-d.y, d.x))
        P = Vector(p)
        verts += [(*(P + n * (off - half_w)), z), (*(P + n * (off + half_w)), z)]
        if i:
            k = 2 * i
            faces.append([k - 2, k - 1, k + 1, k])
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def context_standins(lay, centre, radius):
    asphalt = grey("PV_Asphalt", (0.16, 0.16, 0.17))
    pave = grey("PV_Pave", (0.42, 0.42, 0.40))
    ground = grey("PV_Ground", (0.30, 0.29, 0.27))
    ballast = grey("PV_Ballast", (0.33, 0.31, 0.29))
    board = grey("PV_Board", (0.30, 0.24, 0.18))
    bldg = grey("PV_Building", (0.55, 0.54, 0.52))
    bpy.ops.mesh.primitive_plane_add(size=1000, location=(centre[0], centre[1], -0.02))
    bpy.context.object.data.materials.append(ground)
    for r in lay["roads"]:
        if min((Vector(p) - Vector(centre)).length for p in r["polyline"]) > radius * 2:
            continue
        strip_mesh("PV_" + r["id"], r["polyline"], r["width"] / 2, 0.0, asphalt)
        for side, sg in (("sidewalk_left", 1), ("sidewalk_right", -1)):
            sw = r.get(side)
            if sw:
                strip_mesh("PV_%s_%s" % (r["id"], side), r["polyline"], sw["width"] / 2, 0.01, pave, off=sg * (r["width"] / 2 + sw["width"] / 2))
    rw = lay["railway"]
    strip_mesh("PV_ballast", rw["polyline"], 4.0, 0.05, ballast)
    for f in rw["fence"]:
        pl = f["polyline"]
        a, b = Vector(pl[0]), Vector(pl[-1])
        L = (b - a).length
        bpy.ops.mesh.primitive_cube_add(size=1, location=((a.x + b.x) / 2, (a.y + b.y) / 2, f["height"] / 2))
        o = bpy.context.object
        o.scale = (L, 0.04, f["height"])
        o.rotation_euler.z = math.atan2(b.y - a.y, b.x - a.x)
        o.data.materials.append(board)
    for w in lay["walls"]:
        if w["kind"] != "guardrail":
            continue
        pl = w["polyline"]
        a, b = Vector(pl[0]), Vector(pl[-1])
        if min((a - Vector(centre)).length, (b - Vector(centre)).length) > radius * 2:
            continue
        L = (b - a).length
        bpy.ops.mesh.primitive_cube_add(size=1, location=((a.x + b.x) / 2, (a.y + b.y) / 2, 0.7))
        o = bpy.context.object
        o.scale = (L, 0.05, 0.3)
        o.rotation_euler.z = math.atan2(b.y - a.y, b.x - a.x)
        o.data.materials.append(grey("PV_Rail", (0.05, 0.05, 0.05)))
    for b in lay["buildings"]:
        c = Vector(b["center"])
        if (c - Vector(centre)).length > radius:
            continue
        bpy.ops.mesh.primitive_cube_add(size=1, location=(c.x, c.y, b["height"] / 2))
        o = bpy.context.object
        o.scale = (b["size"][0], b["size"][1], b["height"])
        o.rotation_euler.z = wlib.facing_to_rot_z(b["facing"])
        o.data.materials.append(bldg)


def place_kit_instances(lay, centre, radius, baked):
    """Instance kit pieces at layout.vegetation positions (not baked) near the camera, like the Unity builder will."""
    cache = {}
    meta = NL.load_kit_meta()
    for it in lay["vegetation"]:
        if it["id"] in baked or (Vector(it["pos"]) - Vector(centre)).length > radius:
            continue
        piece = NL.kit_piece_for(it)
        if piece not in cache:
            objs = import_fbx(os.path.join(wlib.KIT_DIR, piece + ".fbx"))
            src = objs[0]
            src.hide_render = True
            cache[piece] = src
        src = cache[piece]
        o = src.copy()
        o.hide_render = False
        bpy.context.scene.collection.objects.link(o)
        s = NL.kit_scale(it, meta[piece])
        o.location = (it["pos"][0], it["pos"][1], 0)
        o.rotation_euler = (src.rotation_euler.x, src.rotation_euler.y, wlib.facing_to_rot_z(it["facing"]))
        o.scale = (src.scale.x * s, src.scale.y * s, src.scale.z * s)


def lights(night=False, front=False):
    w = bpy.data.worlds.new("PV_World")
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    sun = bpy.data.lights.new("PV_Sun", "SUN")
    so = bpy.data.objects.new("PV_Sun", sun)
    bpy.context.scene.collection.objects.link(so)
    if night:
        bg.inputs[0].default_value = (0.010, 0.014, 0.024, 1)
        bg.inputs[1].default_value = 1.0
        sun.color = (0.14, 0.25, 0.34)
        sun.energy = 1.2
        so.rotation_euler = (math.radians(50), 0, math.radians(-130))
        lamp = bpy.data.lights.new("PV_Lamp", "POINT")
        lamp.energy = 600
        lamp.color = (0.85, 0.9, 1.0)
        lo = bpy.data.objects.new("PV_Lamp", lamp)
        bpy.context.scene.collection.objects.link(lo)
        return lo
    bg.inputs[0].default_value = (0.32, 0.30, 0.34, 1)
    bg.inputs[1].default_value = 1.0
    sun.color = (1.0, 0.62, 0.5)
    sun.energy = 2.5
    so.rotation_euler = (math.radians(70), 0, math.radians(-75))
    if front:
        so.rotation_euler = (math.radians(55), 0, math.radians(20))
        sun.color = (1.0, 0.9, 0.85)
    return None


def render(path, cam_loc, cam_rot, lens_fov_v=60.0, samples=24, ortho=None):
    s = bpy.context.scene
    cam = bpy.data.cameras.new("PV_Cam")
    if ortho:
        cam.type = "ORTHO"
        cam.ortho_scale = ortho
    else:
        cam.sensor_fit = "VERTICAL"
        cam.angle_y = math.radians(lens_fov_v)
    cam.clip_end = 2000
    co = bpy.data.objects.new("PV_Cam", cam)
    s.collection.objects.link(co)
    co.location = cam_loc
    co.rotation_euler = cam_rot
    s.camera = co
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples = samples
    s.cycles.use_denoising = False
    s.cycles.max_bounces = 3
    s.cycles.transparent_max_bounces = 48
    s.render.threads_mode = "FIXED"
    s.render.threads = 4
    s.render.resolution_x, s.render.resolution_y = 960, 540
    s.render.resolution_percentage = 100
    s.view_settings.view_transform = "Standard"
    s.render.filepath = path
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.render.render(write_still=True)
    wlib.log("preview", path)


def chunks():
    out = []
    for fn in sorted(os.listdir(wlib.WORLD_DIR)):
        if fn.startswith("Nature_") and fn.endswith(".fbx"):
            out += import_fbx(os.path.join(wlib.WORLD_DIR, fn))
    return out


def view_mound(path, night=False):
    wlib.reset_scene()
    lay = wlib.load_layout()
    sp = [s for s in lay["spawns"] if s["id"] == "mound"][0]
    eye = sp.get("eye_height", 1.6)
    loc = wlib.lay2bl(sp["pos"])
    centre = (loc[0], loc[1])
    chunks()
    baked = set(NL.load_baked_ids())
    place_kit_instances(lay, centre, 120, baked)
    context_standins(lay, centre, 90)
    setup_materials()
    lamp = lights(night)
    if lamp:
        lamp.location = (loc[0] + 12, loc[1] + 12, 6.5)
    rot = (math.radians(90 + sp.get("pitch", 0)), 0, -math.radians(sp["facing"]))
    render(path, (loc[0], loc[1], eye), rot, samples=20 if not night else 24)


def view_top(path):
    wlib.reset_scene()
    lay = wlib.load_layout()
    chunks()
    baked = set(NL.load_baked_ids())
    place_kit_instances(lay, (10, 80), 60, baked)
    context_standins(lay, (10, 80), 60)
    setup_materials()
    lights(False)
    render(path, (-30, 30, 45), (math.radians(55), 0, math.radians(-40)), samples=16)


def view_shrine(path, trees=True):
    """Debug view from the mound lane up the steps to the torii and shrine (and the memorial)."""
    wlib.reset_scene()
    lay = wlib.load_layout()
    objs = chunks()
    if not trees:
        for o in objs:
            if o.name.startswith("Nature_MoundTrees"):
                o.hide_render = True
    M = NL.Mound(lay)
    context_standins(lay, tuple(M.stairs_from), 40)
    for o in bpy.data.objects:  # buildings would hide the view from the lane
        if o.name.startswith("Cube") and (Vector(o.location[:2]) - M.stairs_from).length < 12:
            o.hide_render = True
    setup_materials()
    lights(False)
    eye = M.stairs_from - M.stair_dir * 9.0
    fac = (90.0 - math.degrees(math.atan2(M.stair_dir.y, M.stair_dir.x))) % 360
    render(path, (eye.x, eye.y, 1.6), (math.radians(90 + 12), 0, -math.radians(fac)), samples=16)


def view_kit(path):
    wlib.reset_scene()
    meta = NL.load_kit_meta()
    names = list(meta.keys())
    font_mat = grey("PV_Text", (0.9, 0.9, 0.9))
    disp = 3.0
    cols = 8
    for i, n in enumerate(names):
        objs = import_fbx(os.path.join(wlib.KIT_DIR, n + ".fbx"))
        h = meta[n]["model_height"]
        s = disp / max(h, 1.5 * meta[n]["model_radius"])
        row, col = divmod(i, cols)
        x = col * 4.2
        y = row * 0.0
        z = -row * 5.2 + (0.9 if row else 0.0)
        for o in objs:
            o.location = (x, y, z)
            o.scale = (o.scale.x * s, o.scale.y * s, o.scale.z * s)
        bpy.ops.object.text_add(location=(x - 1.7, -2.0, z - 0.75), rotation=(math.radians(90), 0, 0))
        t = bpy.context.object
        t.data.body = "%s\nh %.2f m  %d tris" % (n.replace("Tree_", ""), h, meta[n]["tris"])
        t.data.size = 0.33
        t.data.materials.append(font_mat)
    setup_materials()
    lights(False, front=True)
    bpy.ops.mesh.primitive_plane_add(size=300, location=(15, 30, -12))
    bpy.context.object.rotation_euler.x = math.radians(90)
    bpy.context.object.data.materials.append(grey("PV_Back", (0.55, 0.58, 0.62)))
    render(path, (14.7, -40, -0.9), (math.radians(90), 0, 0), samples=24, ortho=34)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    mode = args[0] if args else "mound"
    out = args[1] if len(args) > 1 else os.path.join(OUT_DIR, "nature_%s.png" % mode)
    if mode == "mound":
        view_mound(out, night="--night" in sys.argv)
    elif mode == "kit":
        view_kit(out)
    elif mode == "top":
        view_top(out)
    elif mode == "shrine":
        view_shrine(out, trees="--notrees" not in sys.argv)
