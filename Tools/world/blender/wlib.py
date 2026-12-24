"""wlib.py - shared Blender helpers for the Iwatsuki world (WORLD.md). Owner: lead. Other scripts import, never edit.

Run any world script with the bpy venv:  /home/user/bpyvenv/bin/python Tools/world/blender/<script>.py
Blender frame: X = east, Y = north, Z = up, metres (WORLD.md "Coordinates").
"""
import json
import math
import os
import re
import sys

import bpy
import bmesh
import numpy as np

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


# ---------------------------------------------------------------- town-wide meshes cut into cells (FR-91, finding 12-1)
# One mesh as wide as the town is always in view, in every shadow cascade and in every lamp's shadow map. Cells of it can be culled.
CELL = 60.0                    # m; the same grid for every mesh, so the cells of different chunks lie on each other
CELL_ORIGIN = (-600.0, -600.0)  # outside bounds.world: indices are never negative
CELL_MIN_TRIS = 5000           # smaller meshes stay whole: more objects would cost more than the culling saves
CELL_MIN_WIDTH = 120.0         # m (larger side of the plan bounds)
CELL_WHOLE = 15.0              # m: a connected part up to this size (pole, lamp, wall piece, tree crown) stays in one cell, never cut through


def _islands(nv, loops, start, total):
    """Connected part number per face (faces that share vertices), numbered in face order."""
    first = np.repeat(loops[start], total)                          # each corner's face -> the face's first vertex
    lab = np.arange(nv)
    while True:                                                     # min-label propagation with pointer jumping (few rounds)
        m = np.minimum(lab[first], lab[loops])
        new = lab.copy()
        np.minimum.at(new, first, m)
        np.minimum.at(new, loops, m)
        new = new[new]
        if np.array_equal(new, lab):
            break
        lab = new
    return np.unique(lab[loops[start]], return_inverse=True)[1]


def split_cells(ob, cell=CELL, whole=CELL_WHOLE):
    """Cuts a mesh object into one object per grid cell it covers, named `<name>_cXX_ZZ` (XX east, ZZ north), and removes it. Faces go by the
    centre of their connected part (part <= `whole` m) or by their own centre; no face is cut, no vertex moves, UVs, materials and corner
    normals (also across the new edges) stay exactly as they were. Returns the new objects in cell order.
    The names keep the old name as prefix: IwWorldConfig.NoColliderTokens, GROUND_CHUNKS and check_clearance select by it."""
    me = ob.data
    nf, nl, nv = len(me.polygons), len(me.loops), len(me.vertices)

    def arr(coll, attr, n, dim=1, dtype=np.float32):
        a = np.empty(n * dim, dtype)
        coll.foreach_get(attr, a)
        return a.reshape(-1, dim) if dim > 1 else a
    co = arr(me.vertices, "co", nv, 3)
    loops = arr(me.loops, "vertex_index", nl, dtype=np.int32)
    start, total = arr(me.polygons, "loop_start", nf, dtype=np.int32), arr(me.polygons, "loop_total", nf, dtype=np.int32)
    mat_i, smooth = arr(me.polygons, "material_index", nf, dtype=np.int32), arr(me.polygons, "use_smooth", nf, dtype=bool)
    nor = arr(me.corner_normals, "vector", nl, 3)
    uvs = [(u.name, arr(u.data, "uv", nl, 2)) for u in me.uv_layers]
    assert np.array_equal(start, np.concatenate([[0], np.cumsum(total)[:-1]])), ob.name
    world = co @ np.array(ob.matrix_world, np.float32)[:3, :3].T + np.array(ob.matrix_world, np.float32)[:3, 3]
    c = world[loops][:, :2]
    lo, hi = np.minimum.reduceat(c, start), np.maximum.reduceat(c, start)
    centre = (np.add.reduceat(c.astype(np.float64), start) / total[:, None])
    isl = _islands(nv, loops, start, total)
    n_isl = isl.max() + 1
    ilo, ihi = np.full((n_isl, 2), np.inf), np.full((n_isl, 2), -np.inf)
    np.minimum.at(ilo, isl, lo)
    np.maximum.at(ihi, isl, hi)
    small = ((ihi - ilo).max(1) <= whole)[isl]
    centre[small] = ((ilo + ihi) / 2)[isl][small]
    ij = np.floor((centre - np.array(CELL_ORIGIN)) / cell).astype(int)
    assert ij.min() >= 0 and ij.max() < 100, (ob.name, ij.min(0), ij.max(0))
    key = ij[:, 0] * 100 + ij[:, 1]
    name, mats, colls = ob.name, list(me.materials), list(ob.users_collection)
    corner_face = np.repeat(np.arange(nf), total)
    out = []
    for k in np.unique(key):
        fs = np.nonzero(key == k)[0]
        cs = np.nonzero(key[corner_face] == k)[0]                   # corners of those faces, in the old order
        vs, vi = np.unique(loops[cs], return_inverse=True)
        used = np.unique(mat_i[fs])
        n = bpy.data.meshes.new("%s_c%02d_%02d" % (name, k // 100, k % 100))
        n.vertices.add(len(vs)); n.loops.add(len(cs)); n.polygons.add(len(fs))
        n.vertices.foreach_set("co", co[vs].ravel())
        n.loops.foreach_set("vertex_index", vi.astype(np.int32))
        n.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(total[fs])[:-1]]).astype(np.int32))
        for m in used:
            n.materials.append(mats[m])
        n.polygons.foreach_set("material_index", np.searchsorted(used, mat_i[fs]).astype(np.int32))
        n.polygons.foreach_set("use_smooth", smooth[fs])
        for un, uv in uvs:
            n.uv_layers.new(name=un).data.foreach_set("uv", uv[cs].ravel())
        n.update(calc_edges=True)
        if smooth[fs].any():                                        # the normals of the whole mesh, also where the cut ends a smooth surface
            n.attributes.new("custom_normal", "FLOAT_VECTOR", "CORNER").data.foreach_set("vector", nor[cs].ravel())
        o = bpy.data.objects.new(n.name, n)
        o.matrix_world = ob.matrix_world
        for q in colls:
            q.objects.link(o)
        out.append(o)
    bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.meshes.remove(me)
    return out


def split_wide(objects, cell=CELL, min_width=CELL_MIN_WIDTH):
    """The objects to export, with every mesh of at least CELL_MIN_TRIS triangles that is wider than `min_width` cut into cells."""
    out = []
    for ob in objects:
        bb = np.array([ob.matrix_world @ v.co for v in ob.data.vertices])[:, :2] if ob.type == "MESH" and len(ob.data.vertices) else np.zeros((1, 2))
        if ob.type == "MESH" and tri_count([ob]) >= CELL_MIN_TRIS and np.ptp(bb, axis=0).max() > min_width:
            name, parts = ob.name, split_cells(ob, cell)
            log("split %s into %d cells of %.0f m" % (name, len(parts), cell))
            out += parts
        else:
            out.append(ob)
    return out


def cell_base(name):
    """`Streets_Walls_c08_09` (also `....001`) -> `Streets_Walls`: the mesh a cell was cut from; other names stay."""
    return re.sub(r"_c\d\d_\d\d$", "", name.split(".")[0])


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
