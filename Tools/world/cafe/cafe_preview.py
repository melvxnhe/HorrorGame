"""cafe_preview.py - Blender self-check renders of よたか珈琲店 (not the look check; the look is judged in Unity). Owner: café modeller.
Called by cafe_build.py --preview. Cycles on the CPU (the container has no GPU/EGL), 960 x 540, few samples, denoised.

Views (Captures/world/cafe_*.png):
  exterior_dusk  from the Route 122 side of the junction at dusk, lights on
  interior_front the front half from the window counter: bar, main floor, banquette
  interior_back  the back half: siphon counter, booths, sofa corner
  bar            bar close-up from the queue
  staffroom      staff room: lockers, bench, boards
  plan           top-down plan cut at 2.2 m with zone labels
The café's lights are Blender point/spot lights at the cafe.json positions (energy = Unity intensity x a fixed factor); street
context comes from the existing world chunks (registry colours only).
"""
import math
import os

import bpy

import wlib
import cafe_common as C

OUT = os.path.join(wlib.REPO, "Captures", "world")
CONTEXT = ["Bldg_Pref2", "Bldg_R122_South", "Bldg_R122_North", "Streets_GroundBase", "Streets_Ground_Lots", "Streets_Roads_Pref2",
           "Streets_Roads_R122", "Streets_Markings", "Streets_Lamps", "Streets_Poles", "Streets_Walls"]
WATT = 70.0


def bl(x, y, z):
    """Café-local -> Blender world."""
    wx, wz = C.to_world(x, y)
    return (wx, wz, z + C.FFL)


def unity_to_bl(p):
    return (p[0], p[2], p[1])


def look(cam, frm, to, fov):
    d = (to[0] - frm[0], to[1] - frm[1], to[2] - frm[2])
    yaw = math.atan2(d[1], d[0]) - math.pi / 2
    pitch = math.atan2(d[2], math.hypot(d[0], d[1]))
    cam.location = frm
    cam.rotation_euler = (math.pi / 2 + pitch, 0.0, yaw)
    cam.data.type = "PERSP"
    cam.data.angle = math.radians(fov)


def _context():
    reg = wlib.load_material_registry()
    objs = []
    for name in CONTEXT:
        p = os.path.join(wlib.WORLD_DIR, name + ".fbx")
        if not os.path.exists(p):
            continue
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=p, axis_forward="-Z", axis_up="Y")
        objs += [o for o in bpy.data.objects if o not in before]
    for m in bpy.data.materials:
        if m.name.startswith("IW_Cafe_"):
            continue
        spec = reg.get(m.name)
        if spec is None or m.node_tree is None:
            continue
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        if bsdf is None:
            continue
        col = spec.get("color") or (0.5, 0.5, 0.5)
        bsdf.inputs["Base Color"].default_value = (*wlib.srgb_to_linear(col), 1.0)
        if spec.get("emission") and not spec.get("night_only_emission"):
            bsdf.inputs["Emission Color"].default_value = (*wlib.srgb_to_linear(spec["emission"]), 1.0)
            bsdf.inputs["Emission Strength"].default_value = 1.5
    return objs


def _place_kits(kits, content, scene_key="evening"):
    """Kit pieces as collection instances at their cafe.json placements."""
    coll_of = {}
    for kit, objs in kits.items():
        kc = bpy.data.collections.new("kit_" + kit)
        for o in objs:
            for c in list(o.users_collection):
                c.objects.unlink(o)
            kc.objects.link(o)
        coll_of[kit] = kc
    host = bpy.data.collections.new("CafeKitInstances")
    bpy.context.scene.collection.children.link(host)

    def put(kit, pos, facing, roll=0.0):
        e = bpy.data.objects.new("inst_" + kit, None)
        e.instance_type = "COLLECTION"
        e.instance_collection = coll_of[kit]
        e.location = unity_to_bl(pos)
        e.rotation_mode = "XYZ"
        e.rotation_euler = (0.0, math.radians(roll), math.radians(180.0 - facing))
        host.objects.link(e)

    for d in content["interactables"]:
        if scene_key not in d.get("scenes", []):
            continue
        if d["type"] == "AutoDoor":
            for lf in d["leaves"]:
                put(lf["kit"], lf["pos"], lf["facing"])
        else:
            put(d["kit"], d["pos"], d["facing"])
    for d in content["props"]:
        if scene_key in d.get("scenes", []):
            put(d["kit"], d["pos"], d["facing"], d.get("roll", 0.0))


def _lights(content, scene_key="evening", factor=1.0):
    made = []
    for d in content["lights"]:
        if scene_key not in d["scenes"]:
            continue
        kind = "SPOT" if d["type"] == "Spot" else "POINT"
        ld = bpy.data.lights.new("pv_" + d["id"], kind)
        ld.color = d["color"]
        ld.energy = d["intensity"] * WATT * factor * (1.5 if kind == "SPOT" else 1.0)
        ld.shadow_soft_size = 0.05
        if kind == "SPOT":
            ld.spot_size = math.radians(d.get("spotAngle", 50.0))
            ld.spot_blend = 0.4
        ob = bpy.data.objects.new("pv_" + d["id"], ld)
        ob.visible_camera = False
        ob.location = unity_to_bl(d["pos"])
        if kind == "SPOT":
            v = d["direction"]
            dv = (v[0], v[2], v[1])                       # Unity -> Blender
            ob.rotation_mode = "QUATERNION"
            from mathutils import Vector
            ob.rotation_quaternion = Vector(dv).to_track_quat("-Z", "Y")
        bpy.context.scene.collection.objects.link(ob)
        made.append(ob)
    return made


def _setup(dusk):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples = 32
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 4
    s.render.resolution_x, s.render.resolution_y = 960, 540
    s.render.resolution_percentage = 100
    s.view_settings.view_transform = "Standard"
    s.view_settings.exposure = 0.0
    if s.world is None:
        s.world = bpy.data.worlds.new("pv_world")
    s.world.use_nodes = True
    bg = s.world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.20, 0.16, 0.22, 1.0) if dusk else (0.5, 0.55, 0.65, 1.0)
    bg.inputs["Strength"].default_value = 0.35 if dusk else 0.6
    cam = bpy.data.cameras.new("pv_cam")
    cam.sensor_fit = "HORIZONTAL"
    cam.clip_start = 0.05; cam.clip_end = 1500
    ob = bpy.data.objects.new("pv_cam", cam)
    s.collection.objects.link(ob)
    s.camera = ob
    sun = bpy.data.lights.new("pv_sun", "SUN"); sun.energy = 0.6; sun.color = (1.0, 0.55, 0.35); sun.angle = math.radians(3)
    so = bpy.data.objects.new("pv_sun", sun); s.collection.objects.link(so)
    so.rotation_euler = (math.radians(80), 0.0, math.radians(60))
    return ob, so


def _labels(theta):
    zones = [("KITCHEN", 1.8, 12.2), ("CORRIDOR", 4.15, 12.0), ("STAFF ROOM", 6.3, 12.2), ("WC", 8.8, 12.8), ("WC (acc.)", 10.7, 12.8),
             ("LOBBY", 9.6, 11.2), ("BAR", 1.1, 3.4), ("SIPHON", 1.1, 8.7), ("BOOTHS", 7.15, 9.7), ("SOFA", 11.0, 8.9),
             ("WINDOW CTR", 11.2, 4.6), ("MAIN FLOOR", 5.9, 4.1), ("BANQUETTE", 5.4, 0.5), ("VESTIBULE", 10.85, 0.9),
             ("SHOWCASE", 8.65, 0.3), ("SIDE PASSAGE", 12.75, 6.0), ("YARD", 7.0, 14.8), ("PREF. RD 2", 6.0, -2.4)]
    mat = bpy.data.materials.new("pv_label"); mat.use_nodes = True
    b = mat.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (1, 0.9, 0.1, 1); b.inputs["Emission Color"].default_value = (1, 0.9, 0.1, 1)
    b.inputs["Emission Strength"].default_value = 4.0
    for (t, x, y) in zones:
        cu = bpy.data.curves.new("lbl_" + t, "FONT"); cu.body = t; cu.size = 0.32; cu.align_x = "CENTER"; cu.align_y = "CENTER"
        cu.extrude = 0.0
        ob = bpy.data.objects.new("lbl_" + t, cu)
        ob.location = bl(x, y, 2.0)
        ob.rotation_euler = (0, 0, theta)
        ob.data.materials.append(mat)
        bpy.context.scene.collection.objects.link(ob)


VIEWS = {
    #               from (local x, y, z)     to (local)           fov  dusk
    "exterior_dusk": ((22.0, -10.5, 1.6), (6.5, 3.0, 2.6), 58, True),
    "interior_front": ((11.0, 6.6, 1.6), (2.2, 2.4, 1.0), 72, False),
    "interior_back": ((3.0, 6.2, 1.6), (10.5, 9.8, 0.9), 72, False),
    "bar": ((3.2, 1.6, 1.55), (0.6, 5.2, 1.1), 64, False),
    "staffroom": ((5.0, 10.95, 1.6), (7.4, 13.6, 0.9), 78, False),
    "corridor": ((4.15, 9.4, 1.6), (4.15, 13.9, 1.1), 70, False),          # review D1: staff door -> back door
    "yard": ((11.6, 15.1, 1.6), (3.6, 14.3, 2.2), 72, True),               # review D1 / A4: yard, back door, external stair
    "lobby": ((8.2, 4.6, 1.6), (11.0, 1.0, 1.3), 70, False),               # review C2-B M6: the 風除室 frames and glass
    "behind_bar": ((1.15, 1.9, 1.6), (2.0, 4.2, 1.35), 70, False),         # review C2-B M2: the POS screen, staff side
    "kitchen": ((3.25, 10.95, 1.6), (0.9, 13.6, 1.5), 78, False),          # review C2-B X1: back and NE walls from inside
}


def render_all(chunks, kits, content, only=None, scene_key="evening"):
    os.makedirs(OUT, exist_ok=True)
    _place_kits(kits, content, scene_key)
    ctx = _context()
    cam, sun = _setup(True)
    lights = _lights(content, scene_key)
    s = bpy.context.scene
    if scene_key == "night":
        # night self-check: the closed café from the window counter (chairs up, wet strips, only the switch lights)
        look(cam, bl(11.0, 6.6, 1.6), bl(2.2, 2.4, 1.0), 72)
        s.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.05
        sun.data.energy = 0.0
        s.render.filepath = os.path.join(OUT, "cafe_night_floor.png")
        bpy.ops.render.render(write_still=True)
        wlib.log("[cafe] preview", s.render.filepath)
        return
    for name, (frm, to, fov, dusk) in VIEWS.items():
        if only and name not in only:
            continue
        look(cam, bl(*frm), bl(*to), fov)
        s.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.35 if dusk else 0.15
        sun.data.energy = 0.8 if dusk else 0.3
        s.render.filepath = os.path.join(OUT, "cafe_%s.png" % name)
        bpy.ops.render.render(write_still=True)
        wlib.log("[cafe] preview", s.render.filepath)
    if not only or "plan" in only:
        # plan: orthographic, cut by the near clip at 2.2 m; no shadows from the café so the sun lights the floor
        for o in bpy.data.objects:
            if o.type == "MESH":
                o.visible_shadow = False
        bx, by = C.BACK
        theta = math.atan2(-bx, by)
        cx, cy = C.to_world(6.5, 6.2)
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = 25.0
        cam.location = (cx, cy, C.FFL + 2.25)
        cam.rotation_euler = (0.0, 0.0, theta)
        cam.data.clip_start = 0.01
        _labels(theta)
        sun.rotation_euler = (0.0, 0.0, 0.0); sun.data.energy = 2.5; sun.data.color = (1, 1, 1)
        s.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.5
        s.render.resolution_x, s.render.resolution_y = 960, 960
        s.render.filepath = os.path.join(OUT, "cafe_plan.png")
        bpy.ops.render.render(write_still=True)
        wlib.log("[cafe] preview", s.render.filepath)
