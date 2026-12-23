"""people.py - puts the prepared figures (src/<pose>.npz, made by people_prepare.py) into a vehicle: one mesh, one material IW_People_<figure>.

Vertex colours "Col" (corner, bytes): r = open sky of the place (self shadow), g = tint mask of the top, b = light of the cabin lamps (0 here;
blender/cabin_light.py fills it). Used by traffic/vehicles_build.py, transit/taxi_build.py, transit/bus_build.py and car/ride_body_build.py."""
import json
import math
import os

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REG = os.path.join(HERE, "..", "materials", "people.json")


def load(pose):
    return np.load(os.path.join(HERE, "src", pose + ".npz"))


def joints(pose):
    """Joint positions in the figure's own space (hip-local Blender axes) by name."""
    z = load(pose)
    return {str(n): z["joints"][i] for i, n in enumerate(z["jnames"])}


def material(char):
    name = "IW_People_" + char
    return bpy.data.materials.get(name) or bpy.data.materials.new(name)


def add(name, pose, hip, yaw=0.0, keep=None, origin=None, shift=(0, 0, 0)):
    """The figure as object `name`: seat point at `hip` (world, Blender), turned by yaw degrees. keep = mask over its triangles, origin = object origin
    (default hip), shift = offset in the figure's own axes."""
    z = load(pose)
    a = math.radians(yaw)
    r = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    o = np.array(hip if origin is None else origin, float)
    v = (z["V"].astype(float) + np.array(shift, float)) @ r.T + np.array(hip, float) - o
    t, uv, n, k = z["T"].astype(int), z["U"].astype(float), (z["N"] / 127.0) @ r.T, np.arange(len(z["T"]))
    if keep is not None:
        k = np.where(keep)[0]
    t, uv, n = t[k], uv[k], n[k]
    used, inv = np.unique(t, return_inverse=True)
    t = inv.reshape(-1, 3)
    c = z["C"][used] / 255.0
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in v[used]], [], [tuple(map(int, q)) for q in t])
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.ravel())
    me.polygons.foreach_set("use_smooth", [True] * len(t))
    me.normals_split_custom_set([tuple(q) for q in n.reshape(-1, 3)])
    col = np.concatenate([c, np.zeros((len(c), 1)), np.ones((len(c), 1))], 1)[t.ravel()]
    me.color_attributes.new("Col", "BYTE_COLOR", "CORNER").data.foreach_set("color_srgb", col.astype(np.float32).ravel())
    me.materials.append(material(str(z["char"])))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = tuple(o)
    return ob


def centres(pose):
    """Triangle centres in the figure's own space, to cut a figure into parts (add(keep=...))."""
    z = load(pose)
    return z["V"].astype(float)[z["T"].astype(int)].mean(1), z["K"]


def arm_keep(pose, hip, side, eye, pivot, axis, near=0.37, turn=35.0):
    """Triangles of one arm (side +1 = left) of a first-person pose that never come nearer than `near` to the eye while the bar turns +-turn degrees about
    `axis` through `pivot` (the arms turn with it): the upper arm beside the camera is cut away."""
    z = load(pose)
    v, t = z["V"].astype(float) + np.array(hip, float), z["T"].astype(int)
    ok = np.ones(len(v), bool)
    k = np.array(axis, float) / np.linalg.norm(axis)
    p, e = np.array(pivot, float), np.array(eye, float)
    for a in np.radians([0.0, turn, -turn]):
        d = v - p
        w = d * math.cos(a) + np.cross(k, d) * math.sin(a) + np.outer(d @ k, k) * (1 - math.cos(a)) + p
        ok &= np.linalg.norm(w - e, axis=1) > near
    return ok[t].all(1) & (v[t].mean(1)[:, 0] * side > 0)


def belt(m, ob, hip, mat, inboard=1, width=0.046):
    """A worn seat belt laid on the figure `ob` as strips of builder m: from the outboard shoulder over the chest to the buckle, and over the lap.
    inboard = +1 when the buckle is on the figure's left (a right-hand driver)."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    me = ob.data
    h = Vector(hip)
    o = ob.location
    tree = BVHTree.FromPolygons([v.co + o - h for v in me.vertices], [tuple(q.vertices) for q in me.polygons])

    def lay(p, d, back):
        """first hit along d that is not a hand or forearm in front of the body (nearer than `back`)"""
        q, d = Vector(p) - Vector(d) * 0.7, Vector(d).normalized()
        for _ in range(6):
            loc, n, _, _ = tree.ray_cast(q, d, 1.2)
            if loc is None:
                return None
            if loc.y > back:
                return loc - d * 0.006
            q = loc + d * 0.004
        return None

    def strip(a, b, d, back, n):
        side = (Vector(b) - Vector(a)).cross(Vector(d)).normalized() * width / 2
        rows = []
        for i in range(n + 1):
            p = Vector(a).lerp(Vector(b), i / n)
            r = [lay(p + side * k, d, back) for k in (1, -1)]
            if None not in r:
                rows.append(r)
        for r, q in zip(rows, rows[1:]):
            m.poly([r[0] + h, r[1] + h, q[1] + h, q[0] + h], mat, None, out=-Vector(d))
        return len(rows)
    s = inboard
    top = max((v.co + o - h).z for v in me.vertices)
    zs = top - 0.27                                               # the shoulder, by the height of the head
    a = strip((-s * 0.135, 0, zs), (s * 0.150, 0, 0.12), (0, 1, 0.0), -0.26, 14)
    b = strip((-s * 0.165, 0, 0.10), (s * 0.165, 0, 0.10), (0, 0.75, -0.66), -0.40, 8)
    return a, b


def merge(ob, extra):
    """Joins the own geometry of `extra` (phone, bag, belt; an object with its materials) into the figure; keeps the figure's origin and normals."""
    if "Col" not in extra.data.color_attributes:
        n = len(extra.data.loops)
        extra.data.color_attributes.new("Col", "BYTE_COLOR", "CORNER").data.foreach_set("color_srgb", np.tile([1.0, 0, 0, 1], n).astype(np.float32))
    if not extra.data.uv_layers:
        extra.data.uv_layers.new(name="UVMap")
    extra.data.uv_layers[0].name = "UVMap"
    with bpy.context.temp_override(active_object=ob, object=ob, selected_objects=[ob, extra], selected_editable_objects=[ob, extra]):
        bpy.ops.object.join()
    return ob


def instrument_light(ob, at, gain=0.045, top=0.22):
    """The weak light of the instruments on a driver (chest, hands, the face from below), as vertex blue like the cabin lamps (FR-331): at night the
    figure behind the glass is a person in half shadow, not a black shape. at = the instruments, world (Blender)."""
    me = ob.data
    n = len(me.loops)
    at = np.array(at, float) - np.array(ob.location)
    co = np.zeros(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    vi = np.zeros(n, np.int32)
    me.loops.foreach_get("vertex_index", vi)
    nr = np.array([tuple(q.vector) for q in me.corner_normals])
    d = at - co.reshape(-1, 3)[vi]
    r = np.linalg.norm(d, axis=1)
    e = np.clip((d * nr).sum(1) / r * 0.8 + 0.2, 0, 1) * gain / (r * r + 0.03)
    at_ = me.color_attributes["Col"]
    col = np.zeros(n * 4, np.float32)
    at_.data.foreach_get("color_srgb", col)
    col = col.reshape(-1, 4)
    col[:, 2] = np.minimum(e, top) * (0.35 + 0.65 * col[:, 0])
    at_.data.foreach_set("color_srgb", col.ravel())
    return ob


def registry(chars):
    """Writes Tools/world/materials/people.json: one material per figure (shader Iwatsuki/Person)."""
    d = {}
    for c in sorted(chars):
        t = "Assets/Iwatsuki/Art/People/People_%s_" % c
        d["IW_People_" + c] = {"color": [1.0, 1.0, 1.0], "albedo": t + "Albedo.png", "normal": None, "smoothness": 0.22, "metallic": 0.0, "emission": None, "emissionTex": None,
                               "tiling": [1.0, 1.0], "cutout": True, "cutoff": 0.45, "night_only_emission": False, "shader": "Iwatsuki/Person",
                               "props": {"_PackMap": t + "Pack.png"}}
    with open(REG, "w", encoding="utf-8") as f:
        json.dump(d, f, indent=1, sort_keys=True)
        f.write("\n")
