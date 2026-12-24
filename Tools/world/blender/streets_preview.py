"""streets_preview.py - Blender Workbench self-check previews of the streets owner (not the look check).

Imports the exported FBX files (round trip of the real deliverables), dresses them with the material registry textures
(all owners' Tools/world/materials/*.json plus the streets registry), places kit props from the layout with the
Prop_Instances.json swaps, and renders one view at a time at <= 960 x 540.

  /home/user/bpyvenv/bin/python Tools/world/blender/streets_preview.py kit            # kit sheet of all props
  /home/user/bpyvenv/bin/python Tools/world/blender/streets_preview.py origin west mound crossing plaza p1 rail
  options: --out DIR (default /tmp/streets_preview), --noothers (skip Bldg_/Nature_ chunks),
           --cycles (small Cycles render, sun + sky, 24 samples), --suffix S (file name streets_<view><S>.png)
  U1 close-ups: u_pole u_pole2 u_kerb u_wall u_wall2 u_vend u_street; round 2: u_paint u_tomare u_lamp u_lantern u_wire u_wire2;
  round 3: u_manhole u_gutter u_arrow (--world DIR renders the Streets_*.fbx of DIR, e.g. a copy of the previous round)
  wire check (review U1-1 Streets 1):  streets_preview.py wirecheck   -> wire / pole-detail faces inside building meshes
  manhole lids (round 3):              streets_preview.py manholes [--world DIR]  -> lids whose top is the first surface hit from above
  coplanar finder (round 3):           streets_preview.py coplanar [--world DIR]  -> parallel overlapping faces < 1 mm / 1-4 mm apart
"""
import glob
import json
import math
import os
import subprocess
import sys
import time


def _ensure_display():
    """Workbench needs a GL context: the bpy module here has no EGL, so use GLX on an Xvfb display."""
    if os.environ.get("DISPLAY"):
        return
    for n in range(91, 99):
        if not os.path.exists("/tmp/.X11-unix/X%d" % n) and not os.path.exists("/tmp/.X%d-lock" % n):
            subprocess.Popen(["Xvfb", ":%d" % n, "-screen", "0", "1280x1024x24"], stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)
            time.sleep(2)
            os.environ["DISPLAY"] = ":%d" % n
            return


_ensure_display()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import streets_lib as S  # noqa: E402
import wlib  # noqa: E402
import bpy  # noqa: E402

REPO = wlib.REPO

VIEWS = {
    # name: (eye x, z (layout), heading, pitch, fov_v)
    "origin": (0.0, 0.0, 49.0, 0.0, 60.0),
    "west": (0.0, 0.0, 300.0, 0.0, 60.0),
    "mound": (-8.33, 81.97, 47.0, 3.0, 60.0),
    "crossing": (46.92, 134.31, 250.0, 0.0, 60.0),
    "plaza": (330.33, 14.52, 145.0, 0.0, 60.0),
    "p1": (-30.0, 30.0, 190.0, -4.0, 60.0),
    "rail": (20.0, 112.0, 225.0, 0.0, 60.0),
    "p7": (205.0, -35.0, 70.0, 0.0, 60.0),
    "lane": (40.0, -38.0, 280.0, 0.0, 60.0),
    "pref2": (262.0, -24.0, 50.0, 2.0, 60.0),
    "store": (12.0, -30.0, 165.0, 0.0, 60.0),
    "car": (36.5, -5.0, 55.0, -5.0, 60.0),
    "hoarding": (-37.0, -28.0, 185.0, 0.0, 60.0),
    "deadend": (115.0, -55.0, 195.0, 0.0, 60.0),
    # top-down checks: (x, z, heading, pitch, fov, eye height)
    "top_p1": (-30.0, 12.0, 0.0, -90.0, 60.0, 45.0),
    "top_p7": (229.0, -43.0, 0.0, -90.0, 60.0, 45.0),
    "top_p6": (40.0, 128.0, 0.0, -90.0, 60.0, 40.0),
    "top_origin": (10.0, 0.0, 0.0, -90.0, 60.0, 35.0),
    # asset upgrade U1 (Tools/world/upgrade/streets_U1.md): close-ups at eye 1.6 m, same cameras before / after
    "u_pole": (2.4, 3.0, 336.0, 45.0, 60.0),          # pole_r122_L01 (3 arms, transformer, sleeve) against the sky
    "u_pole2": (4.0, 0.4, 333.2, 42.0, 32.0),         # same pole, 8 m away, 32 deg lens: crossarm / transformer silhouettes
    "u_kerb": (6.2, -4.75, 88.0, -32.0, 60.0),        # Route 122 south pavement: kerb, gutter, catch basin, looking down
    "u_wall": (8.0, 2.9, 25.0, -8.0, 60.0),           # origin block fence at about 3.5 m
    "u_wall2": (-21.0, 22.6, 345.0, -6.0, 60.0),      # P1 rusty block wall (1.4 m, buttresses) from the empty lot
    "u_vend": (81.8, -10.9, 11.0, -6.0, 60.0),        # Route 122 vending machines at 3 m
    "u_street": (0.0, 0.0, 100.0, -3.0, 60.0),        # Route 122 east from the origin spawn: road surface, kerb line
    # round 2 (Tools/world/upgrade/streets_U1.md "Round 2")
    "u_paint": (-22.6, 8.6, 282.0, -24.0, 60.0),      # Route 122 stop line + P1 zebra: raised worn paint, side faces
    "u_tomare": (22.6, 149.0, 137.0, -20.0, 60.0),    # 止まれ + stop line on the P6 cross road (worn cut-out text, side layer)
    "u_lamp": (-28.6, 9.6, 316.0, 54.0, 24.0),        # pole_r122_L00 arm lamp head from below
    "u_lantern": (213.2, -53.4, 315.0, 28.0, 50.0),   # Pref Rd 2 lantern post lamp_pref2_lantern_L00
    "u_wire": (95.0, -17.5, 62.0, 22.0, 60.0),        # Route 122 north side: telecom on a road-side comms arm past b_r122n_06
    "u_wire2": (-38.0, 26.0, 20.0, 22.0, 60.0),
    # round 3 (review U1-2 Streets 1-3): the manhole by the origin spawn (its lid lay under the patch), the lane_a bend gutter
    # (lids over lids / grating), the Pref Rd 2 bicycle arrow at (177, -83) (on the edge line, apron and grating)
    "u_manhole": (11.26, 0.43, 71.9, -41.1, 50.0),
    "u_gutter": (71.2, -41.9, 57.0, -33.9, 55.0),
    "u_arrow": (174.16, -82.98, 91.0, -30.5, 60.0),       # rail road start: pole_rail_road_R00 without the span along the apartment (fed from pole_r122_L00 behind the camera)
}


def load_registry():
    reg = wlib.load_material_registry()
    for k, v in S.REG.items():
        reg.setdefault(k, v)
    return reg


def dress_materials(reg):
    """Image textures for the Workbench TEXTURE mode; colour + emission for the rest."""
    cache = {}
    for m in bpy.data.materials:
        base = m.name.split(".")[0]
        r = reg.get(base)
        if r is None:
            continue
        col = r.get("_pv") or r.get("color") or [0.5, 0.5, 0.5]
        m.diffuse_color = (*wlib.srgb_to_linear(col), 1.0)
        m.use_nodes = True
        nt = m.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        for n in list(nt.nodes):
            if n.type == "TEX_IMAGE":
                nt.nodes.remove(n)
        if r.get("albedo"):
            p = os.path.join(REPO, r["albedo"])
            if os.path.exists(p):
                img = cache.get(p) or bpy.data.images.load(p)
                cache[p] = img
                tn = nt.nodes.new("ShaderNodeTexImage")
                tn.image = img
                tn.interpolation = "Closest" if False else "Linear"
                t = r.get("tiling") or [1, 1]
                if t != [1, 1]:
                    mp = nt.nodes.new("ShaderNodeMapping")
                    tc = nt.nodes.new("ShaderNodeTexCoord")
                    mp.inputs["Scale"].default_value = (t[0], t[1], 1)
                    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
                    nt.links.new(mp.outputs["Vector"], tn.inputs["Vector"])
                if bsdf:
                    nt.links.new(tn.outputs["Color"], bsdf.inputs["Base Color"])
                    if r.get("cutout"):
                        nt.links.new(tn.outputs["Alpha"], bsdf.inputs["Alpha"])
                nt.nodes.active = tn
        if r.get("cutout"):
            try:
                m.surface_render_method = "DITHERED"
            except Exception:
                pass
            try:
                m.blend_method = "CLIP"
            except Exception:
                pass


def import_fbx(path, coll):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        coll.objects.link(o)
    return new


def kit_library(prefix=""):
    lib = bpy.data.collections.new("kitlib")
    out = {}
    for p in sorted(glob.glob(os.path.join(wlib.KIT_DIR, prefix + "*.fbx"))):
        name = os.path.splitext(os.path.basename(p))[0]
        objs = [o for o in import_fbx(p, lib) if o.type == "MESH"]
        if objs:
            out[name] = objs[0]
    return out, lib


def place_props(L, lib, coll):
    inst = {}
    ip = os.path.join(wlib.KIT_DIR, "Prop_Instances.json")
    if os.path.exists(ip):
        inst = json.load(open(ip, encoding="utf-8"))["instances"]
    n = 0
    for p in L["props"]:
        spec = inst.get(p["id"], {})
        name = os.path.splitext(os.path.basename(spec.get("fbx", p["kit"] + ".fbx")))[0]
        src = lib.get(name)
        if src is None:
            continue
        o = bpy.data.objects.new(p["id"], src.data)
        o.location = wlib.lay2bl(p["pos"])
        o.rotation_euler = (0, 0, wlib.facing_to_rot_z(p["facing"]))
        coll.objects.link(o)
        for slot_from, slot_to in spec.get("materials", {}).items():
            for i, ms in enumerate(o.material_slots):
                if ms.material and ms.material.name.split(".")[0] == slot_from:
                    mt = bpy.data.materials.get(slot_to) or S.bl_mat(slot_to)
                    ms.link = "OBJECT"
                    ms.material = mt
        n += 1
    return n


def setup_render(w=960, h=540):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = 100
    sh = sc.display.shading
    sh.light = "STUDIO"
    sh.color_type = "TEXTURE"
    sh.show_shadows = True
    sh.shadow_intensity = 0.45
    sh.show_cavity = False
    sh.background_type = "WORLD"
    if sc.world is None:
        sc.world = bpy.data.worlds.new("w")
    sc.world.color = (0.32, 0.38, 0.48)
    sc.display.light_direction = (0.55, -0.35, 0.75)
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "Standard"
    try:
        sc.display.render_aa = "8"
    except Exception:
        pass


def setup_cycles(w=960, h=540, samples=24):
    """Small Cycles render (sun + sky colour) for the U1 before / after views: shows contact shadows and bevel highlights that the
    Workbench preview flattens. Registry colours / textures / normal maps / emission go onto each Principled BSDF."""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.max_bounces = 4
    try:
        sc.cycles.use_denoising = True
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = 100
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 4
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.exposure = 0.0
    if sc.world is None:
        sc.world = bpy.data.worlds.new("w")
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.42, 0.55, 0.78, 1.0)
    bg.inputs["Strength"].default_value = 0.9
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy = 3.5
    sun.angle = math.radians(1.0)
    so = bpy.data.objects.new("sun", sun)
    so.rotation_euler = (math.radians(55), 0, math.radians(-35))   # elevation 35 deg, from the south-west
    bpy.context.scene.collection.objects.link(so)


def cycles_materials(reg):
    cache = {}
    for m in bpy.data.materials:
        r = reg.get(m.name.split(".")[0])
        if r is None or not m.use_nodes:
            continue
        nt = m.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        if bsdf is None:
            continue
        if not r.get("albedo"):
            bsdf.inputs["Base Color"].default_value = (*wlib.srgb_to_linear(r.get("color") or [0.5] * 3), 1.0)
        elif not bsdf.inputs["Base Color"].is_linked:
            bsdf.inputs["Base Color"].default_value = (*wlib.srgb_to_linear(r.get("color") or [1, 1, 1]), 1.0)
        elif any(abs(c - 1.0) > 1e-3 for c in (r.get("color") or [1, 1, 1])):
            # round 2: albedo x tint (the registry colour multiplies the texture, as in Unity's Standard shader)
            src = bsdf.inputs["Base Color"].links[0].from_socket
            mx = nt.nodes.new("ShaderNodeMix")
            mx.data_type = "RGBA"
            mx.blend_type = "MULTIPLY"
            mx.inputs["Factor"].default_value = 1.0
            nt.links.new(src, mx.inputs[6])
            mx.inputs[7].default_value = (*wlib.srgb_to_linear(r["color"]), 1.0)
            nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 1.0 - 0.8 * float(r.get("smoothness", 0.1))
        if r.get("transparent") is not None:
            tn = next((n for n in nt.nodes if n.type == "TEX_IMAGE"), None)
            if tn is not None:
                nt.links.new(tn.outputs["Alpha"], bsdf.inputs["Alpha"])
            else:
                bsdf.inputs["Alpha"].default_value = float(r["transparent"])
        bsdf.inputs["Metallic"].default_value = float(r.get("metallic", 0.0)) * 0.5
        if r.get("emission"):
            bsdf.inputs["Emission Color"].default_value = (*wlib.srgb_to_linear(r["emission"]), 1.0)
            bsdf.inputs["Emission Strength"].default_value = 2.0
            if r.get("emissionTex"):
                p = os.path.join(REPO, r["emissionTex"])
                if os.path.exists(p):
                    img = cache.get(p) or bpy.data.images.load(p)
                    cache[p] = img
                    tn = nt.nodes.new("ShaderNodeTexImage")
                    tn.image = img
                    nt.links.new(tn.outputs["Color"], bsdf.inputs["Emission Color"])
                    # same UV transform as the albedo node, if any
                    for n in nt.nodes:
                        if n.type == "MAPPING":
                            nt.links.new(n.outputs["Vector"], tn.inputs["Vector"])
        if r.get("normal"):
            p = os.path.join(REPO, r["normal"])
            if os.path.exists(p):
                img = cache.get(p) or bpy.data.images.load(p)
                cache[p] = img
                img.colorspace_settings.name = "Non-Color"
                tn = nt.nodes.new("ShaderNodeTexImage")
                tn.image = img
                nm = nt.nodes.new("ShaderNodeNormalMap")
                nm.inputs["Strength"].default_value = 1.0
                for n in nt.nodes:
                    if n.type == "MAPPING":
                        nt.links.new(n.outputs["Vector"], tn.inputs["Vector"])
                nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
                nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])


def camera(x, z, heading, pitch, fov, eye=1.6):
    cam = bpy.data.cameras.new("cam")
    cam.sensor_fit = "VERTICAL"
    cam.angle_y = math.radians(fov)
    cam.clip_start = 0.1
    cam.clip_end = 2000
    o = bpy.data.objects.new("cam", cam)
    bpy.context.scene.collection.objects.link(o)
    o.location = (x, z, eye)
    o.rotation_euler = (math.radians(90 + pitch), 0, math.radians(-heading))
    bpy.context.scene.camera = o
    return o


def render(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    wlib.log("preview", path)


def kit_sheet(out, tw=240, th=180, cols=4, rows=3, only=None, cycles=False, suffix="", kit_dir=None):
    """Each Prop_ piece rendered alone (front-left, from above), composed into 960 x 540 contact sheets. Round 2: `only` = list of kit
    names (command line kit:Prop_A,Prop_B), --cycles, --suffix, --kitdir DIR (e.g. a copy of the old kit for a before sheet)."""
    from PIL import Image, ImageDraw
    from mathutils import Vector
    wlib.reset_scene()
    kd = wlib.KIT_DIR
    if kit_dir:
        wlib.KIT_DIR = kit_dir
    lib, coll = kit_library("Prop_")
    wlib.KIT_DIR = kd
    if only:
        for o in coll.objects:
            o.hide_render = True
        lib = {k: v for k, v in lib.items() if k in only}
    bpy.context.scene.collection.children.link(coll)
    reg = load_registry()
    dress_materials(reg)
    if cycles:
        cycles_materials(reg)
        setup_cycles(tw, th, samples=32)
    else:
        setup_render(tw, th)
        bpy.context.scene.world.color = (0.55, 0.58, 0.62)
    import bmesh
    me = bpy.data.meshes.new("g")
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=30)
    bm.to_mesh(me)
    g = bpy.data.objects.new("ground", me)
    g.location = (0, 0, -0.005)
    bpy.context.scene.collection.objects.link(g)
    cam = bpy.data.cameras.new("cam")
    cam.angle_y = math.radians(30)
    cam.sensor_fit = "VERTICAL"
    co = bpy.data.objects.new("cam", cam)
    bpy.context.scene.collection.objects.link(co)
    bpy.context.scene.camera = co
    names = sorted(lib)
    tiles = []
    tmp = os.path.join(out, "_tile.png")
    for n in names:
        for o in lib.values():
            o.hide_render = (o is not lib[n])
        ob = lib[n]
        bb = [Vector(c) for c in ob.bound_box]
        lo = Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb)))
        hi = Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
        c = (lo + hi) / 2
        r = max((hi - lo).length / 2, 0.3)
        d = r / math.tan(math.radians(15)) * 1.05
        dirv = Vector((-0.45, -1.0, 0.55)).normalized()
        co.location = c + dirv * d
        co.rotation_euler = (-dirv).to_track_quat("-Z", "Y").to_euler()
        render(tmp)
        im = Image.open(tmp).convert("RGB")
        ImageDraw.Draw(im).text((4, 2), n.replace("Prop_", ""), fill=(0, 0, 0))
        tiles.append(im)
    per = cols * rows
    for k in range(0, len(tiles), per):
        sheet = Image.new("RGB", (cols * tw, rows * th), (40, 40, 40))
        for i, im in enumerate(tiles[k:k + per]):
            sheet.paste(im, ((i % cols) * tw, (i // cols) * th))
        sheet.save(os.path.join(out, "streets_kit_%d%s.png" % (k // per, suffix)))
    os.remove(tmp)


def wire_check(zmin=5.75):
    """Round 2: overlap of Streets_Wires / Streets_Poles_detail triangles with every building mesh (b_<id>, b_<id>_detail) from the
    exported FBX (the reviewer's U1-1 test): objects hit above `zmin` and at any height."""
    from mathutils.bvhtree import BVHTree
    wlib.reset_scene()
    coll = bpy.data.collections.new("wc")
    bpy.context.scene.collection.children.link(coll)
    d = {}
    for p in sorted(glob.glob(os.path.join(wlib.WORLD_DIR, "Bldg_*.fbx"))) + [os.path.join(wlib.WORLD_DIR, "Streets_Wires.fbx"),
                                                                             os.path.join(wlib.WORLD_DIR, "Streets_Poles.fbx")]:
        for o in import_fbx(p, coll):
            if o.type == "MESH":
                mw = o.matrix_world
                vs = [mw @ v.co for v in o.data.vertices]
                ps = [q.vertices[:] for q in o.data.polygons]
                k = wlib.cell_base(o.name)                      # FR-91: the cells of one mesh are tested as one mesh again
                if k in d:
                    n0 = len(d[k][1])
                    vs, ps = d[k][1] + vs, d[k][2] + [[i + n0 for i in q] for q in ps]
                d[k] = (None, vs, ps)
    d = {k: (BVHTree.FromPolygons(vs, ps), vs, ps) for k, (_, vs, ps) in d.items()}
    for s in ("Streets_Wires", "Streets_Poles_detail", "Streets_Poles"):
        t, vs, ps = d[s]
        high, low = [], []
        for k, (bt, _, _) in sorted(d.items()):
            if not k.startswith("b_"):
                continue
            ov = t.overlap(bt)
            if not ov:
                continue
            zz = [min(vs[i].z for i in ps[a]) for a, _ in ov]
            (high if max(zz) > zmin else low).append((k, round(max(zz), 2)))
        print("[wirecheck] %s: objects hit above %.2f m: %d %s; lower: %d %s" % (s, zmin, len(high), high, len(low), low))


def coplanar_check(world_dir=None, pats=("Streets_*.fbx",), sep_max=0.004, min_area=1e-4, verbose=True):
    """Round 3: coplanar-overlap finder over the exported streets chunks (round trip of the FBX). Two triangles (any objects, any
    chunks, including the same mesh) count when they face the same way (normals within 1.8 deg), every vertex of each lies within
    `sep_max` of the other's plane, and their projections overlap by more than `min_area` (1 cm2). Pairs are reported in two
    bands: < 1 mm (coplanar, z-fight at any distance) and 1-4 mm (stacked decals closer than the 4 mm step that is safe at 40-60 m
    with a 24-bit depth buffer, near 0.05-0.1 m; streets_U1.md round 3). Returns {band: (pairs, area m2, {material pair: n})}."""
    import numpy as np
    from collections import defaultdict
    world_dir = world_dir or wlib.WORLD_DIR
    wlib.reset_scene()
    coll = bpy.data.collections.new("cp")
    bpy.context.scene.collection.children.link(coll)
    V, M, O = [], [], []
    onames = []
    for pat in pats:
        for p in sorted(glob.glob(os.path.join(world_dir, pat))):
            for o in import_fbx(p, coll):
                if o.type != "MESH":
                    continue
                me = o.data
                me.calc_loop_triangles()
                mw = o.matrix_world
                co = np.array([tuple(mw @ v.co) for v in me.vertices], dtype=np.float64)
                if not len(me.loop_triangles):
                    continue
                tri = np.array([t.vertices[:] for t in me.loop_triangles], dtype=np.int64)
                mi = np.array([t.material_index for t in me.loop_triangles], dtype=np.int64)
                slots = [(s.material.name.split(".")[0] if s.material else "-") for s in o.material_slots] or ["-"]
                V.append(co[tri])
                M.extend(slots[min(k, len(slots) - 1)] for k in mi)
                O.extend([len(onames)] * len(tri))
                onames.append(o.name.split(".")[0])
    T = np.concatenate(V)                                   # (n, 3, 3)
    M = np.array(M)
    O = np.array(O)
    e1, e2 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
    N = np.cross(e1, e2)
    A2 = np.linalg.norm(N, axis=1)
    keep = A2 > 2e-6
    T, M, O, N, A2 = T[keep], M[keep], O[keep], N[keep], A2[keep]
    N = N / A2[:, None]
    D = np.einsum("ij,ij->i", N, T[:, 0])
    ax = np.argmax(np.abs(N), axis=1)                        # dominant axis, dropped for the 2D projection
    nkey = np.round(N * 40).astype(np.int64)
    wlib.log("coplanar", len(T), "triangles from", len(onames), "objects in", world_dir)

    def proj(i):
        a = ax[i]
        k = [c for c in range(3) if c != a]
        return [(float(T[i, v, k[0]]), float(T[i, v, k[1]])) for v in range(3)]

    def clip(poly, a, b):
        out = []
        n = len(poly)
        for k in range(n):
            p, q = poly[k], poly[(k + 1) % n]
            cp = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
            cq = (b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0])
            if cp >= 0:
                out.append(p)
            if (cp >= 0) != (cq >= 0):
                t = cp / (cp - cq)
                out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
        return out

    def area(poly):
        return 0.5 * sum(poly[k][0] * poly[(k + 1) % len(poly)][1] - poly[(k + 1) % len(poly)][0] * poly[k][1] for k in range(len(poly)))

    def overlap(i, j):
        P, Q = proj(i), proj(j)
        if area(P) < 0:
            P = P[::-1]
        if area(Q) < 0:
            Q = Q[::-1]
        for k in range(3):
            P = clip(P, Q[k], Q[(k + 1) % 3])
            if len(P) < 3:
                return 0.0
        return abs(area(P)) / max(1e-9, abs(N[i, ax[i]]))        # projected area -> area in the plane

    # candidate pairs: 2 m cells in the plane of the dominant axis; per cell, sort by the plane height at the cell centre along that
    # axis and pair entries closer than sep_max (+1 cm slack for non-exact parallels); then exact filters, then polygon clipping
    CS = 2.0
    oth = np.array([[1, 2], [0, 2], [0, 1]])[ax]
    tmin, tmax = T.min(axis=1), T.max(axis=1)
    rows = np.arange(len(T))
    u0 = np.floor(tmin[rows, oth[:, 0]] / CS).astype(np.int64)
    u1 = np.floor(tmax[rows, oth[:, 0]] / CS).astype(np.int64)
    v0 = np.floor(tmin[rows, oth[:, 1]] / CS).astype(np.int64)
    v1 = np.floor(tmax[rows, oth[:, 1]] / CS).astype(np.int64)
    nu, nv = u1 - u0 + 1, v1 - v0 + 1
    cnt = nu * nv
    tri = np.repeat(rows, cnt)
    k = np.arange(cnt.sum()) - np.repeat(np.cumsum(cnt) - cnt, cnt)
    cu = u0[tri] + k % nu[tri]
    cv = v0[tri] + k // nu[tri]
    na = N[tri, ax[tri]]
    h = (D[tri] - N[tri, oth[tri, 0]] * (cu + 0.5) * CS - N[tri, oth[tri, 1]] * (cv + 0.5) * CS) / na
    sign = np.sign(na).astype(np.int64)
    cell = ((ax[tri] * 3 + sign + 1) * 1000003 + (cu + 500000)) * 1000003 + (cv + 500000)
    order = np.lexsort((h, cell))
    tri, h, cell = tri[order], h[order], cell[order]
    win = sep_max / np.maximum(0.1, np.abs(N[tri, ax[tri]])) + 0.01
    pairs = []
    for off in range(1, 4000):
        same = (cell[off:] == cell[:-off]) & (h[off:] - h[:-off] < win[:-off])
        if not same.any():
            break
        ii, jj = tri[:-off][same], tri[off:][same]
        pairs.append(np.stack([np.minimum(ii, jj), np.maximum(ii, jj)], axis=1))
    P = np.unique(np.concatenate(pairs), axis=0) if pairs else np.zeros((0, 2), np.int64)
    P = P[P[:, 0] != P[:, 1]]
    i, j = P[:, 0], P[:, 1]
    ok = np.einsum("ij,ij->i", N[i], N[j]) > 0.9995
    ok &= np.all(tmin[i] <= tmax[j] + sep_max, axis=1) & np.all(tmin[j] <= tmax[i] + sep_max, axis=1)
    i, j = i[ok], j[ok]
    di = np.abs(np.einsum("nvk,nk->nv", T[j] - T[i][:, :1, :], N[i])).max(axis=1)
    dj = np.abs(np.einsum("nvk,nk->nv", T[i] - T[j][:, :1, :], N[j])).max(axis=1)
    sep = np.maximum(di, dj)
    ok = sep < sep_max
    i, j, sep = i[ok], j[ok], sep[ok]
    wlib.log("coplanar", len(P), "candidate pairs,", len(i), "parallel within %.0f mm" % (sep_max * 1000))
    res = {"<1mm": [0, 0.0, defaultdict(int), []], "1-4mm": [0, 0.0, defaultdict(int), []]}
    for a_, b_, s_ in zip(i.tolist(), j.tolist(), sep.tolist()):
        ar = overlap(a_, b_)
        if ar <= min_area:
            continue
        if s_ >= sep_max - 5e-5:                 # 4 mm steps exactly (float32 FBX coordinates: 0.05 mm tolerance)
            continue
        band = "<1mm" if s_ < 0.001 else "1-4mm"
        r = res[band]
        r[0] += 1
        r[1] += ar
        r[2][" / ".join(sorted((M[a_], M[b_])))] += 1
        c = (T[a_].mean(axis=0) + T[b_].mean(axis=0)) / 2
        r[3].append((onames[O[a_]], onames[O[b_]], M[a_], M[b_], float(c[0]), float(c[1]), float(c[2]), s_ * 1000))
        if os.environ.get("CP_SITE"):
            sx, sy, sr = [float(v) for v in os.environ["CP_SITE"].split(",")]
            if (c[0] - sx) ** 2 + (c[1] - sy) ** 2 < sr * sr:
                print("  pair %s %s | %s %s | z %.4f %.4f | sep %.2f mm area %.1f cm2 | %s n %s" % (onames[O[a_]], M[a_], onames[O[b_]], M[b_],
                      T[a_, :, 2].mean(), T[b_, :, 2].mean(), s_ * 1000, ar * 1e4, np.round(T[a_].mean(axis=0)[:2], 2), np.round(N[a_], 2)))
    for band in ("<1mm", "1-4mm"):
        n, a, bym, ex = res[band]
        print("[coplanar] %s: %d triangle pairs, %.3f m2 overlap" % (band, n, a))
        for k, v in sorted(bym.items(), key=lambda kv: -kv[1])[:25]:
            print("    %6d  %s" % (v, k))
        if verbose:
            sites = defaultdict(int)
            for e in ex:
                sites[(e[2], e[3], round(e[4] / 4) * 4, round(e[5] / 4) * 4)] += 1
            zz = {}
            for e in ex:
                zz.setdefault((e[2], e[3], round(e[4] / 4) * 4, round(e[5] / 4) * 4), e[6])
            for k, v in sorted(sites.items(), key=lambda kv: -kv[1])[:20 if verbose is True else int(verbose)]:
                print("      site %-44s (%6.0f, %6.0f) z %7.3f  %d" % (k[0] + " / " + k[1], k[2], k[3], zz[k], v))
    by_obj = defaultdict(int)
    for band in res:
        for e in res[band][3]:
            by_obj[(band, " / ".join(sorted((e[0], e[1]))))] += 1
    print("[coplanar] by object pair:")
    for k, v in sorted(by_obj.items(), key=lambda kv: (kv[0][0], -kv[1])):
        print("    %-6s %6d  %s" % (k[0], v, k[1]))
    return {b: (res[b][0], res[b][1], dict(res[b][2])) for b in res}


def manhole_check(world_dir=None):
    """Round 3 (review U1-2 Streets 1): for every manhole lid (IW_Road_Manhole disc in Streets_Markings) cast rays straight down at
    its centre and 4 points 0.2 m out, against Streets_Markings + Streets_Roads_*; the lid shows when every ray's first hit is the
    lid. Prints lids, visible lids, and the patch ring check (the frame ring IW_Grate_Steel hit just outside the lid)."""
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    world_dir = world_dir or wlib.WORLD_DIR
    wlib.reset_scene()
    coll = bpy.data.collections.new("mh")
    bpy.context.scene.collection.children.link(coll)
    V, P, MAT = [], [], []
    for pat in ("Streets_Markings.fbx", "Streets_Roads_*.fbx"):
        for p in sorted(glob.glob(os.path.join(world_dir, pat))):
            for o in import_fbx(p, coll):
                if o.type != "MESH":
                    continue
                mw = o.matrix_world
                base = len(V)
                V += [mw @ v.co for v in o.data.vertices]
                names = [(s.material.name.split(".")[0] if s.material else "-") for s in o.material_slots]
                for f in o.data.polygons:
                    P.append([base + i for i in f.vertices])
                    MAT.append(names[f.material_index])
    bvh = BVHTree.FromPolygons(V, P)
    lids = [k for k, m in enumerate(MAT) if m == "IW_Road_Manhole"]
    # one lid = one disc polygon (n-gon) or its triangles: cluster triangle centres within 0.7 m (manholes are >= 20 m apart)
    groups = []
    for k in lids:
        c = sum((V[i] for i in P[k]), Vector()) / len(P[k])
        for g in groups:
            if (c.xy - g[0].xy).length < 0.7:
                g[1].extend(V[i] for i in P[k])
                break
        else:
            groups.append([c, [V[i] for i in P[k]]])
    cen = [sum(g[1], Vector()) / len(g[1]) for g in groups]
    vis = ring = 0
    hidden = []
    for c in cen:
        ok = True
        first = None
        for dx, dy in ((0, 0), (0.15, 0), (-0.15, 0), (0, 0.15), (0, -0.15)):
            hit = bvh.ray_cast(Vector((c.x + dx, c.y + dy, c.z + 1.0)), Vector((0, 0, -1)))
            if hit[2] is None or MAT[hit[2]] != "IW_Road_Manhole":
                ok = False
                first = MAT[hit[2]] if hit[2] is not None else None
        hit = bvh.ray_cast(Vector((c.x + 0.322, c.y, c.z + 1.0)), Vector((0, 0, -1)))
        ring += hit[2] is not None and MAT[hit[2]] == "IW_Grate_Steel"
        vis += ok
        if not ok:
            hidden.append((round(c.x, 1), round(c.y, 1), first))
    print("[manholes] %s: %d lids, %d visible, %d with the frame ring showing; hidden at %s" % (world_dir, len(cen), vis, ring, hidden[:40]))
    return len(cen), vis


def world_views(views, out, others=True, cycles=False, suffix="", streets_dir=None):
    """streets_dir (round 3, --world DIR): take the Streets_*.fbx from DIR (e.g. a copy of the previous round, for before renders)."""
    wlib.reset_scene()
    L = wlib.load_layout()
    coll = bpy.data.collections.new("world")
    bpy.context.scene.collection.children.link(coll)
    pats = ["Streets_*.fbx"] + (["Bldg_*.fbx", "Nature_*.fbx"] if others else [])
    for pat in pats:
        d = streets_dir if (streets_dir and pat.startswith("Streets_")) else wlib.WORLD_DIR
        for p in sorted(glob.glob(os.path.join(d, pat))):
            import_fbx(p, coll)
    lib, libc = kit_library()
    bpy.context.scene.collection.children.link(libc)
    libc.hide_render = True
    props = bpy.data.collections.new("props")
    bpy.context.scene.collection.children.link(props)
    n = place_props(L, lib, props)
    wlib.log("props placed", n)
    reg = load_registry()
    dress_materials(reg)
    if cycles:
        cycles_materials(reg)
        setup_cycles(960, 540)
    else:
        setup_render(960, 540)
    for v in views:
        cam = camera(*VIEWS[v])
        render(os.path.join(out, "streets_%s%s.png" % (v, suffix)))
        bpy.data.objects.remove(cam, do_unlink=True)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:]]
    out = "/tmp/streets_preview"
    if "--out" in args:
        i = args.index("--out")
        out = args[i + 1]
        del args[i:i + 2]
    others = "--noothers" not in args
    cycles = "--cycles" in args
    suffix = ""
    if "--suffix" in args:
        i = args.index("--suffix")
        suffix = args[i + 1]
        del args[i:i + 2]
    args = [a for a in args if not a.startswith("--")]
    os.makedirs(out, exist_ok=True)
    kitdir = None
    if "--kitdir" in sys.argv:
        kitdir = sys.argv[sys.argv.index("--kitdir") + 1]
        args = [a for a in args if a != kitdir]
    if "kit" in args:
        kit_sheet(out, cycles=cycles, suffix=suffix, kit_dir=kitdir)
        args.remove("kit")
    for a in [a for a in args if a.startswith("kit:")]:
        kit_sheet(out, only=a[4:].split(","), cycles=cycles, suffix=suffix, kit_dir=kitdir)
        args.remove(a)
    if "wirecheck" in args:
        wire_check()
        args.remove("wirecheck")
    wd = None
    if "--world" in sys.argv:
        wd = sys.argv[sys.argv.index("--world") + 1]
        args = [a for a in args if a != wd]
    if "manholes" in args:                    # round 3: manhole_check [--world DIR]
        manhole_check(wd)
        args.remove("manholes")
    if "coplanar" in args:                    # round 3: coplanar_check [--world DIR] [--sites]; CP_SITE=x,y,r lists pairs there
        coplanar_check(wd, verbose=400 if "--sites" in sys.argv else True)
        args.remove("coplanar")
    if args:
        world_views(args, out, others, cycles, suffix, streets_dir=wd)
