"""buildings_preview.py - self-check renders of the building chunks (owner: buildings). Not the look check.

Called by `buildings.py --preview [--view=origin]`, after the chunks are built (the objects are still in the scene).
Adds a flat preview ground and dark road ribbons from the layout (preview only, never exported) and, when present,
imports the other owners' Streets_* / Nature_* chunks for context. Renders 960 x 540 PNGs to /tmp/bldg_preview_<view>.png.
The container has no GPU/EGL, so Workbench cannot run: previews use Cycles on the CPU (few samples, denoised) with the
real albedo / emission / cutout textures wired into the materials, which also checks the UVs and the sign atlas.
"""
import math
import os

import bpy

import wlib

VIEWS = {
    # name: (layout x, z, eye height, heading, pitch, vertical fov)
    "origin": (0.0, 0.0, 1.6, 49.0, 2.0, 60.0),        # W§3.1 / W§10 acceptance view from P0
    "west": (0.0, 0.0, 1.6, 300.0, 1.0, 60.0),         # W§3.2
    "south": (0.0, 2.0, 1.6, 170.0, 4.0, 60.0),        # W§3.3 clinic P2
    "pref2": (222.0, -50.0, 1.6, 55.0, 2.0, 60.0),     # W§3.6 Prefectural Road 2 from P7
    "plaza": (330.33, 14.52, 1.6, 145.0, 2.0, 60.0),   # W§3.6 museum forecourt P8
    "mound": (-8.33, 81.97, 1.6, 225.0, 3.0, 60.0),    # W§3.5 towards the scaffolded block and the condo tower
    "bell": (520.0, 22.0, 1.6, 45.0, 10.0, 55.0),      # W§3.7 bell tower
    "station": (-200.0, -88.0, 1.6, 230.0, 8.0, 60.0),  # W§5 station
    "scaffold": (-41.0, 27.0, 1.6, 38.0, 8.0, 60.0),  # W§3.5 the 1980s block in scaffolding, café below
    "store": (16.0, -29.0, 1.6, 200.0, 4.0, 60.0),     # W§3.3 convenience store behind its car park (P3)
    "r122e": (95.0, -17.0, 1.6, 105.0, 3.0, 60.0),     # W§3.4 Route 122 east: mixed frontage
    "hall": (300.0, -3.0, 1.6, 150.0, 4.0, 60.0),      # W§3.6 community hall with café (P9)
    "aerial": (120.0, -150.0, 120.0, 20.0, -32.0, 60.0),
    # U1 asset upgrade before/after views (Tools/world/upgrade/buildings_U1.md), eye height 1.6 m
    "u1_facade": (-11.5, 1.1, 1.6, 191.2, 12.0, 60.0),   # A house b_r122s_00 (hip tile), 5 m from its front
    "u1_eaves": (201.5, -34.4, 1.6, 292.0, 16.0, 60.0),  # Route 122 north houses, roof edges against the sky
    "u1_apartment": (50.4, -3.2, 1.6, 191.2, 10.0, 60.0),  # E block b_r122s_03 from across the road
    "u1_shop": (39.9, -7.4, 1.6, 196.0, 7.0, 60.0),      # C shop fronts b_r122s_02 / b_r122s_01
    "u1_street": (60.0, -12.0, 1.6, 101.0, 3.0, 60.0),   # Route 122 looking east, mixed frontage
    "u1_roofedge": (-14.6, 0.8, 1.6, 188.0, 36.0, 60.0),  # eave corner of the hip-tile house b_r122s_00, looking up
    # U1 round 2 (buildings_U1.md "Round 2"): front-yard walls, piers, pads, carports along a back lane, eye height 1.6 m
    "r2_lane": (28.36, -35.59, 1.6, 106.0, -3.0, 60.0),   # lane "lar" looking east along the block walls of b_lar_02..05
    "r2_gate": (45.56, -37.73, 1.6, 204.0, -8.0, 60.0),   # b_lar_03: gate pier with intercom / mailbox / blank plate, pad
    "r2_mlse": (31.76, 70.27, 1.6, 50.0, -4.0, 60.0),     # mound-lane south-east houses b_mlse_04..08 along the lane
    "r2_pole": (-1.2, 2.6, 1.6, 12.0, 14.0, 60.0),        # origin spawn: garage shutter box / canopy beside pole_r122_L01
    # U1 round 3 (review U1-2 Buildings 1, coplanar faces): close-ups at eye height 1.6 m of the spots the review named
    "r3_eave_origin": (18.5, 9.5, 1.6, 312.0, 44.7, 55.0),     # origin spawn: J-tile eave corner of b_origin_juniper_house
    "r3_eave_p1sl": (-36.5, -23.0, 1.6, 112.3, 43.5, 55.0),    # J-tile eave of b_p1sl_01 (-32.6, -24.6, 5.6)
    "r3_gable": (26.02, -36.58, 1.6, 171.5, 46.7, 55.0),       # gable verge / barge board / fascia corner of b_lar_02 (west)
    "r3_balcony": (381.7, 31.99, 1.6, 227.6, 16.8, 55.0),      # balcony slab, upstand, railing, sash sill of b_eastr_00
    "r3_pier": (35.4, -35.35, 1.6, 350.2, -11.2, 50.0),        # gate pier of b_lal_01: wall footing / capping / fence ends
    "r3_condo": (-185.33, -40.48, 1.6, 325.0, 31.5, 60.0),     # condo tower balcony bands and fins
    # U2 fill pass (Tools/world/fill/buildings_U2.md): backs, balconies, back land with type J, eye height 1.6 m
    "u2_backland": (51.71, -58.86, 1.6, 191.2, 4.0, 60.0),     # back land behind lane "lar": J workshop b_u2_j_009 and its neighbours
    "u2_back_lar": (37.46, -58.14, 1.6, 11.2, 8.0, 60.0),      # back wall of the hip-tile house b_lar_03
    "u2_back_shop": (156.99, -5.49, 1.6, 198.3, 8.0, 60.0),    # back of the Route 122 shop house b_r122n_08
    "u2_apt_back": (45.82, -34.14, 1.6, 11.2, 8.0, 60.0),      # apartment b_r122s_03 from behind
    "u2_balcony": (29.95, 72.21, 1.6, 137.0, 14.0, 60.0),      # front / balcony of b_mlse_05 from the mound lane
}
CAR_VIEWS = {"r2_lane", "r2_gate", "r2_mlse"}    # these views also place the layout cars (Prop_Instances.json FBX)


def _preview_ground(L):
    import bmesh
    col = bpy.data.collections.new("PreviewOnly")
    bpy.context.scene.collection.children.link(col)
    g = wlib.mat("IW_PreviewGround", (0.42, 0.42, 0.40))
    r = wlib.mat("IW_PreviewRoad", (0.20, 0.20, 0.21))
    bm = bmesh.new()
    wlib.add_box(bm, (150, 20, -0.05), (1100, 700, 0.1), 0)
    me = bpy.data.meshes.new("pv_ground"); bm.to_mesh(me); bm.free(); me.materials.append(g)
    ob = bpy.data.objects.new("pv_ground", me); col.objects.link(ob)
    bm = bmesh.new()
    k = 0
    for rd in L["roads"]:
        pl = rd["polyline"]; w = rd.get("width", 6.0)
        for (x0, z0), (x1, z1) in zip(pl[:-1], pl[1:]):
            dx, dz = x1 - x0, z1 - z0
            ln = math.hypot(dx, dz)
            if ln < 0.01:
                continue
            ux, uz = dx / ln, dz / ln
            nx, nz = -uz * w / 2, ux * w / 2
            ax, az = x0 - ux * w / 2, z0 - uz * w / 2
            bx, bz = x1 + ux * w / 2, z1 + uz * w / 2
            k += 1
            h = 0.005 + 0.0004 * (k % 20)   # flat quads at slightly different heights (no coplanar overlaps)
            vs = [bm.verts.new((ax - nx, az - nz, h)), bm.verts.new((bx - nx, bz - nz, h)),
                  bm.verts.new((bx + nx, bz + nz, h)), bm.verts.new((ax + nx, az + nz, h))]
            bm.faces.new(vs)
    me = bpy.data.meshes.new("pv_roads"); bm.to_mesh(me); bm.free(); me.materials.append(r)
    ob = bpy.data.objects.new("pv_roads", me); col.objects.link(ob)
    # other owners' chunks, if any (skip with --no-others)
    import sys
    for fn in ([] if "--no-others" in sys.argv else sorted(os.listdir(wlib.WORLD_DIR))):
        if fn.endswith(".fbx") and fn.startswith(("Streets_", "Nature_")):
            try:
                bpy.ops.import_scene.fbx(filepath=os.path.join(wlib.WORLD_DIR, fn))
            except Exception as e:  # noqa: BLE001
                wlib.log("preview import failed", fn, e)


def _texture_materials(materials):
    """Wire the registry textures into the Blender materials (preview only; Unity builds its own materials)."""
    for name, m in materials.items():
        bm = bpy.data.materials.get(name)
        if bm is None or not m.get("albedo") or not os.path.exists(os.path.join(wlib.REPO, m["albedo"])):
            continue
        if bm.node_tree is None or bm.node_tree.nodes.get("Principled BSDF") is None:
            continue
        nt = bm.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (m["tiling"][0], m["tiling"][1], 1.0)
        nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(os.path.join(wlib.REPO, m["albedo"]), check_existing=True)
        nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        mix.inputs[7].default_value = (*wlib.srgb_to_linear(m["color"]), 1.0)
        nt.links.new(tex.outputs["Color"], mix.inputs[6])
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 1.0 - 0.6 * m.get("smoothness", 0.1)
        if m.get("cutout"):
            nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
        elif m.get("transparent") is not None:   # registry "transparent": alpha = texture alpha x transparent (round 2)
            mul_ = nt.nodes.new("ShaderNodeMath"); mul_.operation = "MULTIPLY"
            mul_.inputs[1].default_value = float(m["transparent"])
            nt.links.new(tex.outputs["Alpha"], mul_.inputs[0])
            nt.links.new(mul_.outputs[0], bsdf.inputs["Alpha"])
        if m.get("emissionTex"):
            et = nt.nodes.new("ShaderNodeTexImage")
            et.image = bpy.data.images.load(os.path.join(wlib.REPO, m["emissionTex"]), check_existing=True)
            nt.links.new(mp.outputs["Vector"], et.inputs["Vector"])
            nt.links.new(et.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = 2.0


def _setup():
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples = 24
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 3
    s.render.resolution_x, s.render.resolution_y = 960, 540
    s.render.resolution_percentage = 100
    if s.world is None:
        s.world = bpy.data.worlds.new("pv_world")
    s.world.use_nodes = True
    bg = s.world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.45, 0.52, 0.65, 1.0)
    bg.inputs["Strength"].default_value = 0.9
    sun = bpy.data.lights.new("pv_sun", "SUN"); sun.energy = 3.2; sun.angle = math.radians(2.0)
    so = bpy.data.objects.new("pv_sun", sun); s.collection.objects.link(so)
    so.rotation_euler = (math.radians(50), 0.0, math.radians(-120))
    s.view_settings.view_transform = "Standard"
    cam = bpy.data.cameras.new("pv_cam")
    cam.sensor_fit = "VERTICAL"
    cam.clip_start = 0.1; cam.clip_end = 2000
    ob = bpy.data.objects.new("pv_cam", cam)
    s.collection.objects.link(ob)
    s.camera = ob
    return ob


def _transparent_plain(materials):
    """Registry materials with "transparent" and no texture (carport polycarbonate): constant alpha."""
    for name, m in materials.items():
        bm = bpy.data.materials.get(name)
        if bm is None or m.get("albedo") or m.get("transparent") is None or bm.node_tree is None:
            continue
        bsdf = bm.node_tree.nodes.get("Principled BSDF")
        if bsdf is not None:
            bsdf.inputs["Alpha"].default_value = float(m["transparent"])


def _place_cars(L, x, z, radius=45.0):
    """Layout car props near (x, z) from their Prop_Instances.json FBX (preview only), so the pads can be judged with the cars."""
    import json
    import mathutils
    inst = json.load(open(os.path.join(wlib.KIT_DIR, "Prop_Instances.json")))["instances"]
    col = bpy.data.collections.get("PreviewCars") or bpy.data.collections.new("PreviewCars")
    if col.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(col)
    lib = {}
    for p in L["props"]:
        if p["kit"] not in ("Prop_KeiCar", "Prop_Minivan") or math.hypot(p["pos"][0] - x, p["pos"][2] - z) > radius:
            continue
        if bpy.data.objects.get("pvcar_" + p["id"]):
            continue
        fbx = (inst.get(p["id"]) or {}).get("fbx") or os.path.join("Assets/Iwatsuki/Art/Kit", p["kit"] + ".fbx")
        if fbx not in lib:
            before = set(bpy.data.objects)
            bpy.ops.import_scene.fbx(filepath=os.path.join(wlib.REPO, fbx))
            new = [o for o in bpy.data.objects if o not in before]
            lib[fbx] = [(o.data, o.matrix_world.copy()) for o in new if o.type == "MESH"]
            for o in new:
                bpy.data.objects.remove(o)
        m = mathutils.Matrix.LocRotScale(mathutils.Vector((p["pos"][0], p["pos"][2], p["pos"][1])),
                                         mathutils.Euler((0.0, 0.0, wlib.facing_to_rot_z(p["facing"]))), None)
        for i, (me, mw) in enumerate(lib[fbx]):
            o = bpy.data.objects.new("pvcar_%s_%d" % (p["id"], i), me)
            col.objects.link(o)
            o.matrix_world = m @ mw


def render_all(L, only=None, materials=None):
    _preview_ground(L)
    for name in VIEWS:
        if name in CAR_VIEWS and (not only or name in only):
            _place_cars(L, VIEWS[name][0], VIEWS[name][1])
    reg = wlib.load_material_registry()       # every owner's registry (colours / textures for imported chunks)
    reg.update(materials or {})
    for name, m in reg.items():
        bm = bpy.data.materials.get(name)
        if bm is not None and bm.node_tree is not None and name not in (materials or {}):
            bsdf = bm.node_tree.nodes.get("Principled BSDF")
            if bsdf is not None:
                bsdf.inputs["Base Color"].default_value = (*wlib.srgb_to_linear(m.get("color") or (0.5, 0.5, 0.5)), 1.0)
    _texture_materials(reg)
    _transparent_plain(reg)
    cam = _setup()
    for name, (x, z, h, heading, pitch, fov) in VIEWS.items():
        if only and name not in only:
            continue
        cam.location = (x, z, h)
        cam.rotation_euler = (math.radians(90 + pitch), 0.0, math.radians(-heading))
        cam.data.angle = math.radians(fov)
        out = f"/tmp/bldg_preview_{name}.png"
        bpy.context.scene.render.filepath = out
        bpy.ops.render.render(write_still=True)
        wlib.log("preview", out)
