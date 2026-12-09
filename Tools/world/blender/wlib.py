"""wlib.py - shared Blender helpers for the Iwatsuki world (WORLD.md). Owner: lead. Other scripts import, never edit.

Run any world script with the bpy venv:  /home/user/bpyvenv/bin/python Tools/world/blender/<script>.py
Blender frame: X = east, Y = north, Z = up, metres (WORLD.md "Coordinates").
"""
import json
import math
import os
import sys

import bpy
import bmesh

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
LAYOUT_PATH = os.path.join(REPO, "Assets", "Iwatsuki", "Layout", "iwatsuki_layout.json")
WORLD_DIR = os.path.join(REPO, "Assets", "Iwatsuki", "Art", "World")
KIT_DIR = os.path.join(REPO, "Assets", "Iwatsuki", "Art", "Kit")
MAT_DIR = os.path.join(REPO, "Tools", "world", "materials")


def reset_scene():
    """Empty scene, metric units."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.unit_settings.system = "METRIC"
    s.unit_settings.scale_length = 1.0
    return s


def load_layout():
    with open(LAYOUT_PATH, encoding="utf-8") as f:
        return json.load(f)


def lay2bl(p):
    """Layout [x, y, z] (Unity axes: x east, y up, z north) -> Blender (x, y, z) = (east, north, up)."""
    return (p[0], p[2], p[1] if len(p) > 2 else 0.0)


def facing_to_rot_z(facing_deg):
    """Kit piece front faces Blender -Y; returns rotation_euler.z so the front points to compass bearing `facing_deg`."""
    return math.radians(180.0 - facing_deg)


def load_material_registry():
    """Merged material registry: every Tools/world/materials/*.json except *_ids.json (data files such as nature_baked_ids.json),
    and only keys starting with IW_ (other keys are comments or data, not materials). Same rule as IwMaterialBuilder.LoadRegistry."""
    reg = {}
    if os.path.isdir(MAT_DIR):
        for fn in sorted(os.listdir(MAT_DIR)):
            if fn.endswith(".json") and not fn.endswith("_ids.json"):
                with open(os.path.join(MAT_DIR, fn), encoding="utf-8") as f:
                    reg.update({k: v for k, v in json.load(f).items() if k.startswith("IW_")})
    return reg


def mat(name, color=(0.5, 0.5, 0.5), emission=None):
    """Get or create a Blender material named `name` (must start with IW_). Viewport/preview colour only; Unity builds the real one."""
    assert name.startswith("IW_"), name
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        if bsdf is not None:
            bsdf.inputs["Base Color"].default_value = (*srgb_to_linear(color), 1.0)
            bsdf.inputs["Roughness"].default_value = 0.85
            if emission is not None:
                bsdf.inputs["Emission Color"].default_value = (*srgb_to_linear(emission), 1.0)
                bsdf.inputs["Emission Strength"].default_value = 1.0
        m.diffuse_color = (*srgb_to_linear(color), 1.0)
    return m


def srgb_to_linear(c):
    def f(x):
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    return tuple(f(v) for v in c[:3])


def new_object(name, bm, materials, collection=None):
    """Turn a bmesh into an object. `materials` = list of material names; faces use material_index into it."""
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for mn in materials:
        me.materials.append(bpy.data.materials.get(mn) or mat(mn))
    ob = bpy.data.objects.new(name, me)
    (collection or bpy.context.scene.collection).objects.link(ob)
    return ob


def box_uv_metric(bm, faces=None, scale=1.0):
    """Planar box-projection UVs in metres (1 UV unit = `scale` m) on the given faces (default all)."""
    uv = bm.loops.layers.uv.verify()
    for f in (faces if faces is not None else bm.faces):
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            co = l.vert.co
            if ax == 2:
                u, v = co.x, co.y
            elif ax == 0:
                u, v = co.y * (1 if n.x > 0 else -1), co.z
            else:
                u, v = co.x * (-1 if n.y > 0 else 1), co.z
            l[uv].uv = (u / scale, v / scale)


def add_box(bm, center, size, mat_index=0, rot_z=0.0):
    """Axis box (rotated about Z by rot_z radians) added to bm; returns its faces."""
    cx, cy, cz = center
    sx, sy, sz = size
    res = bmesh.ops.create_cube(bm, size=1.0)
    verts = res["verts"]
    c, s = math.cos(rot_z), math.sin(rot_z)
    for v in verts:
        x, y, z = v.co.x * sx, v.co.y * sy, v.co.z * sz
        v.co.x = cx + x * c - y * s
        v.co.y = cy + x * s + y * c
        v.co.z = cz + z
    faces = list({f for v in verts for f in v.link_faces})
    for f in faces:
        f.material_index = mat_index
    return faces


def export_fbx(path, objects=None):
    """The only FBX export used by the world (WORLD.md): Blender defaults -Z forward, Y up, mesh only."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if objects is not None:
        bpy.ops.object.select_all(action="DESELECT")
        for o in objects:
            o.select_set(True)
    bpy.ops.export_scene.fbx(
        filepath=path,
        use_selection=objects is not None,
        object_types={"MESH", "EMPTY"},
        axis_forward="-Z",
        axis_up="Y",
        apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_ALL",
        bake_space_transform=False,
        use_mesh_modifiers=True,
        mesh_smooth_type="FACE",
        add_leaf_bones=False,
        path_mode="STRIP",
        embed_textures=False,
        use_custom_props=False,
    )
    return path


def tri_count(objects):
    n = 0
    for o in objects:
        if o.type == "MESH":
            me = o.data
            me.calc_loop_triangles()
            n += len(me.loop_triangles)
    return n


def log(*a):
    print("[world]", *a)
    sys.stdout.flush()
