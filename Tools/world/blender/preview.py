"""preview.py - Blender composition previews of the WHOLE assembled Iwatsuki world (owner: lead; WORLD.md "Pipeline").

NOT the look check: no FtfLook grain / bleed / bloom / gain, no lightmaps, no Unity shading. The lighting is an approximation of the
Unity scenes (sun / moon colour and direction, flat ambient, lamps from layout.lamps), brightened by a preview exposure so the
composition can be read. Brightness, colour and the lo-fi look are judged only in Unity captures (Tools/world/unity/README.md step 8-9).

Assembles the world the way IwWorldBuilder does (Assets/Iwatsuki/Editor/IwWorldBuilder*.cs), from the EXPORTED FBX files (re-importing
them is the honest test of the export):
  - chunks: every Assets/Iwatsuki/Art/World/*.fbx at the origin (Unity: wrapper yaw 180 under the importer's (-x, z, -y) = Blender (x, y, z)
    -> Unity (x, z, y); Blender's own FBX import undoes the export axes, so the chunk lands at its Blender coordinates).
  - props: layout.props; FBX = Prop_Instances.json `fbx` for the prop id when that kit exists, else <kit>.fbx (exact name, else <kit>_*
    by variant, FindKit); material swaps {slot: replacement} per prop id; position layout pos, total yaw = facing (Blender rot z =
    180 - facing, WORLD.md), scale 1.
  - vegetation: layout.vegetation minus nature_baked_ids.json `baked_ids`; piece = kind_to_kit[kind].pieces[variant % n], uniform scale =
    height / kit[piece].model_height clamped to scale_clamp; y = 0 (IwWorldBuilder.BuildVegetation).
  - ground snap (props and vegetation): highest upward chunk surface (collider objects only) within [y - 0.15, y + 0.25] under the
    footprint centre (IwWorldBuilder.SnapY); layout y when there is none.
  - materials: every slot replaced by the registry material of the same name (Tools/world/materials/*.json except *_ids.json, IW_ keys
    only; Blender's ".001" suffixes dropped, IwMaterialBuilder.CleanName); in the night renders <name>_Night when the registry has it. Albedo x colour, tiling, cutout alpha test 0.5, emission
    (night_only_emission only in the night renders), backface culling like Unity's Standard shader. Names missing from the registry are
    MAGENTA and listed in the log.
  - lights: sun / moon from IwWorldConfig (evening (0.49, 0.18, 0.16) from azimuth 285 elevation 10; night (0.14, 0.25, 0.34) from 160 / 40),
    ambient (0.158, 0.162, 0.165); lamps of layout.lamps in BOTH scenes (IwWorldConfig.Evening.lampsOn = true): pole_arm / plain_pole /
    wall = 120 deg spot tilted 15 deg towards `facing`, lanterns = point; cool (0.86, 0.93, 1.0) / warm (0.91, 0.55, 0.35).
  - cameras: layout.spawns (pos + eye_height, facing, pitch, vertical FOV 60 = walking FOV) and one high oblique overview.

  /home/user/bpyvenv/bin/python Tools/world/blender/preview.py                         # all spawns + overview, evening + night
  /home/user/bpyvenv/bin/python Tools/world/blender/preview.py --only origin,overview --time night --samples 8 --res 640x360
Writes Captures/world/preview_<spawn>_<evening|night>.png (or --out DIR). Cycles CPU (no EGL in the container), denoised.
"""
import argparse
import json
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wlib  # noqa: E402
import bpy  # noqa: E402
import mathutils  # noqa: E402

REPO = wlib.REPO
PROP_INSTANCES = os.path.join(wlib.KIT_DIR, "Prop_Instances.json")
NATURE_IDS = os.path.join(wlib.MAT_DIR, "nature_baked_ids.json")
AXIS_PROBE = "IW_AxisProbe"

# ---------------------------------------------------------------- IwWorldConfig values (keep in step with Assets/Iwatsuki/Editor/IwWorldConfig.cs)
TIMES = {
    "evening": dict(sun=(0.49, 0.18, 0.16), az=285.0, el=10.0, lamps=True, night=False,
                    sky=((0.62, 0.36, 0.30), (0.30, 0.30, 0.42), (0.10, 0.12, 0.22)), exposure=2.2),
    "night": dict(sun=(0.14, 0.25, 0.34), az=160.0, el=40.0, lamps=True, night=True,
                  sky=((0.05, 0.07, 0.11), (0.025, 0.035, 0.06), (0.01, 0.015, 0.03)), exposure=2.6),
}
SUN_INTENSITY = 0.48
AMBIENT = (0.158, 0.162, 0.165)
WARM_LAMP = (0.91, 0.55, 0.35)
COOL_LAMP = (0.86, 0.93, 1.00)
POLE_SPOT_ANGLE = 120.0
POLE_SPOT_TILT = 15.0
SPOT_KINDS = ("pole_arm", "plain_pole", "wall")
POLE_LIGHT_DROP, LANTERN_LIGHT_OUT, LANTERN_LIGHT_DROP = 0.12, 0.55, 0.32   # IwWorldBuilder.LampLightPosition (light out of the lamp mesh)
LAMP_WATTS = 2500.0         # preview power per unit layout intensity: chosen so the pools read; NOT a match of Unity (see Captures/world/README.md)
EMISSION_STRENGTH = 1.5
WALK_FOV = 60.0             # CLAUDE.md camera: walking FOV 60 (vertical, as Unity)
NO_COLLIDER_TOKENS = ("wire", "cable", "leaves", "leaf", "foliage", "canopy", "decal", "marking", "weed", "trees", "detail")   # IwWorldConfig.NoColliderTokens
SNAP_UP, SNAP_DOWN, SNAP_MAX_LAYOUT_Y = 0.25, 0.15, 0.5                                                              # IwWorldConfig ground snap
OVERVIEW = dict(id="overview", pos=(95.0, 150.0, -215.0), facing=28.0, pitch=-33.0, fov=55.0)   # pos = layout [x, y(height), z]


def log(*a):
    print("[preview]", *a)
    sys.stdout.flush()


def lin(c):
    return tuple(wlib.srgb_to_linear(c))


def clean(name):
    """IwMaterialBuilder.CleanName: drop Blender's .001 suffix."""
    base, dot, tail = name.rpartition(".")
    return base if dot and tail.isdigit() else name


# ---------------------------------------------------------------- materials (registry -> preview shader)

class Materials:
    def __init__(self, night):
        self.reg = wlib.load_material_registry()
        self.night = night
        self.cache = {}
        self.missing = set()

    def get(self, name):
        name = clean(name)
        # night scene: a registry entry <name>_Night replaces <name> (IwWorldBuilder.BuildNightEmissives / IwNightEmissives), e.g.
        # evening-only lit windows and the backdrop facades' night emission (2026-12-09)
        if self.night and not name.endswith("_Night") and (name + "_Night") in self.reg:
            name = name + "_Night"
        m = self.cache.get(name)
        if m is None:
            m = self.cache[name] = self._make(name)
        return m

    def _img(self, rel, non_color=False):
        if not rel:
            return None
        p = os.path.join(REPO, rel)
        if not os.path.exists(p):
            log("WARN texture missing", rel)
            return None
        img = bpy.data.images.load(p, check_existing=True)
        if non_color:
            img.colorspace_settings.name = "Non-Color"
        return img

    def _make(self, name):
        r = self.reg.get(name)
        m = bpy.data.materials.new("PV_" + name)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        if r is None:
            self.missing.add(name)
            bsdf.inputs["Base Color"].default_value = (1.0, 0.0, 1.0, 1.0)
            nt.links.new(bsdf.outputs[0], out.inputs["Surface"])
            return m
        col = r.get("color") or [0.5, 0.5, 0.5]
        bsdf.inputs["Base Color"].default_value = (*lin(col), 1.0)
        bsdf.inputs["Roughness"].default_value = max(0.05, 1.0 - float(r.get("smoothness", 0.1)))
        bsdf.inputs["Metallic"].default_value = float(r.get("metallic", 0.0))
        t = r.get("tiling") or [1, 1]
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (t[0], t[1], 1.0)
        nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
        alpha = None
        img = self._img(r.get("albedo"))
        if img is not None:
            tex = nt.nodes.new("ShaderNodeTexImage")
            tex.image = img
            nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = 1.0
            mix.inputs[7].default_value = (*lin(col), 1.0)
            nt.links.new(tex.outputs["Color"], mix.inputs[6])
            nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
            if r.get("cutout"):
                cut = r.get("cutoff", 0.5)
                if not isinstance(cut, (int, float)) or isinstance(cut, bool):
                    cut = 0.5
                gt = nt.nodes.new("ShaderNodeMath")          # alpha test like Standard Cutout (cutoff 0.5)
                gt.operation = "GREATER_THAN"
                gt.inputs[1].default_value = float(cut)
                nt.links.new(tex.outputs["Alpha"], gt.inputs[0])
                alpha = gt.outputs[0]
        tr_a = r.get("transparent")
        if isinstance(tr_a, (int, float)) and not isinstance(tr_a, bool) and tr_a >= 0 and not r.get("cutout"):
            # U1: registry "transparent" (Unity Standard Transparent): coverage = texture alpha x transparent
            ta = nt.nodes.new("ShaderNodeMath")
            ta.operation = "MULTIPLY"
            ta.inputs[1].default_value = float(tr_a)
            if img is not None:
                nt.links.new(tex.outputs["Alpha"], ta.inputs[0])
            else:
                ta.inputs[0].default_value = 1.0
            alpha = ta.outputs[0]
        nimg = self._img(r.get("normal"), non_color=True)
        if nimg is not None:
            nt_ = nt.nodes.new("ShaderNodeTexImage")
            nt_.image = nimg
            nt.links.new(mp.outputs["Vector"], nt_.inputs["Vector"])
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nt.links.new(nt_.outputs["Color"], nm.inputs["Color"])
            nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
        emissive = r.get("emission") is not None or r.get("emissionTex")
        if emissive and (self.night or not r.get("night_only_emission")):
            ecol = r.get("emission") or [1.0, 1.0, 1.0]
            bsdf.inputs["Emission Color"].default_value = (*lin(ecol), 1.0)
            eimg = self._img(r.get("emissionTex"))
            if eimg is not None:
                et = nt.nodes.new("ShaderNodeTexImage")
                et.image = eimg
                nt.links.new(mp.outputs["Vector"], et.inputs["Vector"])
                em = nt.nodes.new("ShaderNodeMix")
                em.data_type = "RGBA"
                em.blend_type = "MULTIPLY"
                em.inputs["Factor"].default_value = 1.0
                em.inputs[7].default_value = (*lin(ecol), 1.0)
                nt.links.new(et.outputs["Color"], em.inputs[6])
                nt.links.new(em.outputs[2], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = EMISSION_STRENGTH
        # Unity Standard: back faces culled, cutout = alpha test. Back face or cut-away -> transparent.
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        keep = geo.outputs["Backfacing"]
        if alpha is not None:
            inv = nt.nodes.new("ShaderNodeMath")
            inv.operation = "SUBTRACT"
            inv.inputs[0].default_value = 1.0
            nt.links.new(alpha, inv.inputs[1])
            mx = nt.nodes.new("ShaderNodeMath")
            mx.operation = "MAXIMUM"
            nt.links.new(geo.outputs["Backfacing"], mx.inputs[0])
            nt.links.new(inv.outputs[0], mx.inputs[1])
            keep = mx.outputs[0]
        mixs = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(keep, mixs.inputs["Fac"])
        nt.links.new(bsdf.outputs[0], mixs.inputs[1])
        nt.links.new(tr.outputs[0], mixs.inputs[2])
        nt.links.new(mixs.outputs[0], out.inputs["Surface"])
        return m

    def assign(self, obj):
        """IwWorldBuilder.AssignMaterials: every slot -> the registry material of the same name (object-level slots, so shared meshes
        of kit instances keep their own swaps)."""
        for ms in obj.material_slots:
            if ms.material is None:
                continue
            src = ms.material.name
            ms.link = "OBJECT"
            ms.material = self.get(src[3:] if src.startswith("PV_") else src)


# ---------------------------------------------------------------- import

def import_fbx(path, coll):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        coll.objects.link(o)
    return new


def axis_check(lib_coll):
    """IwWorldBuilder.CheckAxisMapping analogue on the Blender side: the probe tip must come back at Blender (10, 20, 3)."""
    p = os.path.join(wlib.KIT_DIR, AXIS_PROBE + ".fbx")
    if not os.path.exists(p):
        log("axis probe: WARN missing", p)
        return
    objs = [o for o in import_fbx(p, lib_coll) if o.type == "MESH"]
    want = mathutils.Vector((10.0, 20.0, 3.0))
    best = min((o.matrix_world @ v.co for o in objs for v in o.data.vertices), key=lambda c: (c - want).length)
    d = (best - want).length
    log("axis probe round trip:", "PASS" if d < 1e-3 else "FAIL", tuple(round(x, 4) for x in best), "(Unity (x, z, y) =", (round(best.x, 3), round(best.z, 3), round(best.y, 3)), ")")
    for o in objs:
        bpy.data.objects.remove(o)


def load_chunks(mats, coll):
    n, tris = 0, 0
    for fn in sorted(os.listdir(wlib.WORLD_DIR)):
        if not fn.endswith(".fbx"):
            continue
        objs = import_fbx(os.path.join(wlib.WORLD_DIR, fn), coll)
        for o in objs:
            if o.type == "MESH":
                mats.assign(o)
        tris += wlib.tri_count(objs)
        n += 1
    log("chunks:", n, "FBX,", tris, "triangles")


class Kit:
    """One Art/Kit/<piece>.fbx: its mesh objects with their matrices relative to the kit origin, plus the model height."""

    def __init__(self, name, objs):
        self.name = name
        self.parts = [(o.data, o.matrix_world.copy(), [ms.material.name if ms.material else None for ms in o.material_slots]) for o in objs if o.type == "MESH"]
        zs = [(mw @ v.co).z for (me, mw, _) in self.parts for v in me.vertices]
        self.height = (max(zs) - min(zs)) if zs else 0.0


def load_kits(lib_coll):
    kits = {}
    for fn in sorted(os.listdir(wlib.KIT_DIR)):
        if not fn.endswith(".fbx"):
            continue
        name = fn[:-4]
        if name == AXIS_PROBE:
            continue
        objs = import_fbx(os.path.join(wlib.KIT_DIR, fn), lib_coll)
        kits[name] = Kit(name, objs)
        for o in objs:
            bpy.data.objects.remove(o)        # keep the meshes (users via the instances), drop the library objects
    log("kit pieces:", len(kits))
    return kits


def find_kit(kits, name, variant):
    """IwWorldBuilder.FindKit: exact name, else <name>_* ordinal-sorted by variant."""
    if name in kits:
        return kits[name]
    vs = sorted(k for k in kits if k.startswith(name + "_"))
    return kits[vs[abs(variant) % len(vs)]] if vs else None


def place(kit, coll, mats, inst_id, pos_bl, facing, scale, swaps=None):
    m = mathutils.Matrix.LocRotScale(mathutils.Vector(pos_bl), mathutils.Euler((0.0, 0.0, wlib.facing_to_rot_z(facing))), mathutils.Vector((scale, scale, scale)))
    out = []
    for i, (me, mw, slots) in enumerate(kit.parts):
        o = bpy.data.objects.new(inst_id if i == 0 else "%s_%d" % (inst_id, i), me)
        coll.objects.link(o)
        o.matrix_world = m @ mw
        for si, ms in enumerate(o.material_slots):
            src = clean(slots[si]) if si < len(slots) and slots[si] else None
            if src is None:
                continue
            ms.link = "OBJECT"
            ms.material = mats.get((swaps or {}).get(src, src))
        out.append(o)
    return out


class Snapper:
    """IwWorldBuilder.SnapY: highest upward-facing chunk surface (objects that get a MeshCollider in Unity) within
    [y - SNAP_DOWN, y + SNAP_UP] under (x, z); layout y when there is none. Built while only the chunks are in the scene."""

    def __init__(self):
        self.dg = bpy.context.evaluated_depsgraph_get()
        self.sc = bpy.context.scene
        self.missed = []

    def __call__(self, inst_id, x, z, y):
        if y > SNAP_MAX_LAYOUT_Y:
            return y
        top, bottom = y + SNAP_UP, y - SNAP_DOWN
        o = mathutils.Vector((x, z, top + 0.01))
        down = mathutils.Vector((0.0, 0.0, -1.0))
        while o.z > bottom:
            hit, loc, nor, idx, ob, mx = self.sc.ray_cast(self.dg, o, down, distance=o.z - bottom + 0.01)
            if not hit:
                break
            if nor.z > 0.5 and not any(t in ob.name.lower() for t in NO_COLLIDER_TOKENS):
                return loc.z
            o = loc + down * 1e-4
        self.missed.append(inst_id)
        return y


def place_props(L, kits, mats, coll, snap):
    inst = {}
    if os.path.exists(PROP_INSTANCES):
        inst = json.load(open(PROP_INSTANCES, encoding="utf-8")).get("instances", {})
    placed, fbx_swaps, mat_props, bad, unmatched, missing = 0, 0, 0, [], set(), set()
    for p in L["props"]:
        ov = inst.get(p["id"]) or {}
        k = None
        if ov.get("fbx"):
            piece = os.path.splitext(os.path.basename(ov["fbx"]))[0]
            k = kits.get(piece)
            if k is None:
                bad.append(p["id"])
            elif piece != p["kit"]:
                fbx_swaps += 1
        if k is None:
            k = find_kit(kits, p["kit"], int(p.get("variant", 0)))
        if k is None:
            missing.add(p["kit"])
            continue
        swaps = ov.get("materials") or {}
        have = {clean(s) for (_, _, sl) in k.parts for s in sl if s}
        for s in swaps:
            if s not in have:
                unmatched.add("%s:%s" % (p["id"], s))
        x, y, z = p["pos"]
        place(k, coll, mats, p["id"], (x, z, snap(p["id"], x, z, y)), float(p.get("facing", 0.0)), 1.0, swaps)
        mat_props += 1 if swaps else 0
        placed += 1
    log("props: %d of %d placed; Prop_Instances.json %d entries, %d FBX variants, %d props with material swaps" % (placed, len(L["props"]), len(inst), fbx_swaps, mat_props))
    if bad:
        log("WARN Prop_Instances fbx without a kit:", bad[:12])
    if unmatched:
        log("WARN material swap slot not on the model:", sorted(unmatched)[:12])
    if missing:
        log("WARN no kit FBX for:", sorted(missing))


def place_vegetation(L, kits, mats, coll, snap):
    nat = json.load(open(NATURE_IDS, encoding="utf-8")) if os.path.exists(NATURE_IDS) else {}
    baked = set(nat.get("baked_ids", []))
    k2k = nat.get("kind_to_kit", {})
    heights = {k: v.get("model_height") for k, v in nat.get("kit", {}).items()}
    placed, skipped, missing = 0, 0, set()
    for v in L["vegetation"]:
        if v["id"] in baked:
            skipped += 1
            continue
        spec = k2k.get(v["kind"])
        if not spec or not spec.get("pieces"):
            missing.add(v["kind"])
            continue
        pieces = spec["pieces"]
        piece = pieces[int(v.get("variant", 0)) % len(pieces)]
        k = kits.get(piece)
        if k is None:
            missing.add(piece)
            continue
        mh = heights.get(piece) or k.height or 1.0
        s = v["height"] / mh if v.get("height", 0) > 0 else 1.0
        if spec.get("scale_clamp"):
            s = min(max(s, spec["scale_clamp"][0]), spec["scale_clamp"][1])
        x, z = v["pos"]
        place(k, coll, mats, v["id"], (x, z, snap(v["id"], x, z, 0.0)), float(v.get("facing", 0.0)), s)
        placed += 1
    log("vegetation: %d placed, %d skipped (baked_ids), missing %s" % (placed, skipped, sorted(missing)))


# ---------------------------------------------------------------- lights, world, camera

def unity_dir_to_bl(v):
    return mathutils.Vector((v[0], v[2], v[1]))


def sun_forward(az, el):
    """IwTimeSet.SunForward in Unity axes (light travels from azimuth `az` downwards)."""
    a, e = math.radians(az + 180.0), math.radians(el)
    return (math.sin(a) * math.cos(e), -math.sin(e), math.cos(a) * math.cos(e))


def aim(obj, direction_bl, up_bl=None):
    obj.rotation_euler = direction_bl.normalized().to_track_quat("-Z", "Y").to_euler()


def setup_world(T):
    sc = bpy.context.scene
    w = bpy.data.worlds.new("pv_world")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    lp = nt.nodes.new("ShaderNodeLightPath")
    amb = nt.nodes.new("ShaderNodeBackground")          # flat ambient (Unity AmbientMode.Flat, Source Color)
    amb.inputs["Color"].default_value = (*lin(AMBIENT), 1.0)
    amb.inputs["Strength"].default_value = 1.0
    tc = nt.nodes.new("ShaderNodeTexCoord")             # camera rays: a dusk / night gradient instead of the skybox material
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position = 0.0
    cr.elements[0].color = (*lin(T["sky"][0]), 1.0)
    cr.elements[1].position = 0.35
    cr.elements[1].color = (*lin(T["sky"][2]), 1.0)
    e = cr.elements.new(0.08)
    e.color = (*lin(T["sky"][1]), 1.0)
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    sky = nt.nodes.new("ShaderNodeBackground")
    nt.links.new(ramp.outputs["Color"], sky.inputs["Color"])
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
    nt.links.new(amb.outputs[0], mix.inputs[1])
    nt.links.new(sky.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])


def setup_lights(L, T, coll):
    # Unity gamma-space directional: out = albedo * colour * 0.48 * NdotL; in linear terms colour_lin * 0.48^2.2, irradiance x pi
    sd = bpy.data.lights.new("pv_sun", "SUN")
    sd.color = lin(T["sun"])
    sd.energy = math.pi * SUN_INTENSITY ** 2.2
    sd.angle = math.radians(3.0)
    so = bpy.data.objects.new("pv_sun", sd)
    coll.objects.link(so)
    aim(so, unity_dir_to_bl(sun_forward(T["az"], T["el"])))
    n = 0
    if T["lamps"]:
        for lp in L["lamps"]:
            spot = lp.get("kind", "pole_arm") in SPOT_KINDS
            ld = bpy.data.lights.new(lp["id"], "SPOT" if spot else "POINT")
            ld.color = lin(WARM_LAMP if lp.get("color") == "warm" else COOL_LAMP)
            ld.energy = LAMP_WATTS * float(lp.get("intensity", 1.0)) * (1.0 if spot else 0.45)
            ld.shadow_soft_size = 0.15
            try:
                ld.use_custom_distance = True
                ld.cutoff_distance = float(lp.get("range", 10.0)) * 1.6
            except Exception:
                pass
            o = bpy.data.objects.new(lp["id"], ld)
            coll.objects.link(o)
            x, y, z = lp["pos"]
            fr = math.radians(lp.get("facing", 0.0))
            if spot:
                o.location = (x, z, y - POLE_LIGHT_DROP)
            else:
                o.location = (x + math.sin(fr) * LANTERN_LIGHT_OUT, z + math.cos(fr) * LANTERN_LIGHT_OUT, y - LANTERN_LIGHT_DROP)
            if spot:
                ld.spot_size = math.radians(POLE_SPOT_ANGLE)
                ld.spot_blend = 0.4
                fr, tl = math.radians(lp.get("facing", 0.0)), math.radians(POLE_SPOT_TILT)
                f = mathutils.Vector((math.sin(fr), math.cos(fr), 0.0))
                aim(o, mathutils.Vector((0, 0, -math.cos(tl))) + f * math.sin(tl))
            n += 1
    log("lights: sun", T["sun"], "az", T["az"], "el", T["el"], "; lamps", n)


def camera(coll):
    cd = bpy.data.cameras.new("pv_cam")
    cd.sensor_fit = "VERTICAL"
    cd.clip_start = 0.1
    cd.clip_end = 3000.0
    co = bpy.data.objects.new("pv_cam", cd)
    coll.objects.link(co)
    bpy.context.scene.camera = co
    return co


def set_view(cam, pos_bl, heading, pitch, fov):
    cam.location = pos_bl
    cam.rotation_euler = (math.radians(90.0 + pitch), 0.0, math.radians(-heading))
    cam.data.angle = math.radians(fov)


def setup_render(samples, res):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 1
    sc.cycles.transmission_bounces = 2
    sc.cycles.transparent_max_bounces = 24
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 4
    sc.render.use_persistent_data = True
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"


# ---------------------------------------------------------------- main

def build(time_name, args):
    T = TIMES[time_name]
    wlib.reset_scene()
    sc = bpy.context.scene
    L = wlib.load_layout()
    mats = Materials(T["night"])
    lib = bpy.data.collections.new("kitlib")
    world = bpy.data.collections.new("World")
    sc.collection.children.link(world)
    axis_check(lib)
    kits = load_kits(lib)
    load_chunks(mats, world)
    snap = Snapper()
    targets = [(p["id"], p["pos"][0], p["pos"][2], p["pos"][1]) for p in L["props"]] + [(v["id"], v["pos"][0], v["pos"][1], 0.0) for v in L["vegetation"]]
    snap.y = {i: snap(i, x, z, y) for (i, x, z, y) in targets}                  # all rays before any instance exists
    place_props(L, kits, mats, world, lambda i, x, z, y: snap.y.get(i, y))
    place_vegetation(L, kits, mats, world, lambda i, x, z, y: snap.y.get(i, y))
    if snap.missed:
        log("WARN no chunk surface within -%.2f/+%.2f m (layout y kept):" % (SNAP_DOWN, SNAP_UP), len(snap.missed), snap.missed[:20])
    setup_world(T)
    setup_lights(L, T, world)
    setup_render(args.samples, args.res)
    sc.view_settings.exposure = T["exposure"]
    if mats.missing:
        log("WARN materials not in the registry (MAGENTA):", sorted(mats.missing))
    return L


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="", help="comma list of spawn ids and/or 'overview'")
    ap.add_argument("--time", default="both", choices=["evening", "night", "both"])
    ap.add_argument("--samples", type=int, default=12)
    ap.add_argument("--res", default="1280x720")
    ap.add_argument("--out", default=os.path.join(REPO, "Captures", "world"))
    args = ap.parse_args(argv)
    args.res = tuple(int(x) for x in args.res.lower().split("x"))
    only = [s for s in args.only.split(",") if s]
    os.makedirs(args.out, exist_ok=True)
    t_all = time.time()
    for tn in (["evening", "night"] if args.time == "both" else [args.time]):
        t0 = time.time()
        L = build(tn, args)
        log("%s scene assembled in %.0f s" % (tn, time.time() - t0))
        cam = camera(bpy.context.scene.collection)
        views = [(s["id"], wlib.lay2bl(s["pos"]), s.get("eye_height", 1.6), s.get("facing", 0.0), s.get("pitch", 0.0), WALK_FOV) for s in L["spawns"]]
        o = OVERVIEW
        views.append((o["id"], wlib.lay2bl(o["pos"]), 0.0, o["facing"], o["pitch"], o["fov"]))
        for vid, pbl, eye, heading, pitch, fov in views:
            if only and vid not in only:
                continue
            t1 = time.time()
            # Unity pitch: the layout's pitch is positive = look up (spawn note "pitch 3" at the mound looks up the wall)
            set_view(cam, (pbl[0], pbl[1], pbl[2] + eye), heading, pitch, fov)
            path = os.path.join(args.out, "preview_%s_%s.png" % (vid, tn))
            bpy.context.scene.render.filepath = path
            bpy.ops.render.render(write_still=True)
            log("wrote", os.path.relpath(path, REPO), "in %.0f s" % (time.time() - t1))
    log("total %.0f s" % (time.time() - t_all))


if __name__ == "__main__":
    main()
