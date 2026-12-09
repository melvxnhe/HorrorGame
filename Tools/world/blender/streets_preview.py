"""streets_preview.py - Blender Workbench self-check previews of the streets owner (not the look check).

Imports the exported FBX files (round trip of the real deliverables), dresses them with the material registry textures
(all owners' Tools/world/materials/*.json plus the streets registry), places kit props from the layout with the
Prop_Instances.json swaps, and renders one view at a time at <= 960 x 540.

  /home/user/bpyvenv/bin/python Tools/world/blender/streets_preview.py kit            # kit sheet of all props
  /home/user/bpyvenv/bin/python Tools/world/blender/streets_preview.py origin west mound crossing plaza p1 rail
  options: --out DIR (default /tmp/streets_preview), --noothers (skip Bldg_/Nature_ chunks),
           --cycles (small Cycles render, sun + sky, 24 samples), --suffix S (file name streets_<view><S>.png)
  U1 close-ups: u_pole u_pole2 u_kerb u_wall u_wall2 u_vend u_street; round 2: u_paint u_tomare u_lamp u_lantern u_wire u_wire2
  wire check (review U1-1 Streets 1):  streets_preview.py wirecheck   -> wire / pole-detail faces inside building meshes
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
    "u_wire2": (-38.0, 26.0, 20.0, 22.0, 60.0),       # rail road start: pole_rail_road_R00 without the span along the apartment (fed from pole_r122_L00 behind the camera)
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
                d[o.name.split(".")[0]] = (BVHTree.FromPolygons(vs, ps), vs, ps)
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


def world_views(views, out, others=True, cycles=False, suffix=""):
    wlib.reset_scene()
    L = wlib.load_layout()
    coll = bpy.data.collections.new("world")
    bpy.context.scene.collection.children.link(coll)
    pats = ["Streets_*.fbx"] + (["Bldg_*.fbx", "Nature_*.fbx"] if others else [])
    for pat in pats:
        for p in sorted(glob.glob(os.path.join(wlib.WORLD_DIR, pat))):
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
    if args:
        world_views(args, out, others, cycles, suffix)
