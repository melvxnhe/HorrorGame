"""people.py - puts the prepared figures (src/<pose>.npz, made by people_prepare.py) into a vehicle: one mesh, one material IW_People_<figure>.

Vertex colours "Col" (corner, bytes): r = open sky of the place (self shadow), g = tint mask of the top, b = light of the cabin lamps (0 here;
blender/cabin_light.py fills it). Used by traffic/vehicles_build.py, transit/taxi_build.py, transit/bus_build.py and car/ride_body_build.py."""
import json
import math
import os

import bpy
import numpy as np

import body_cut as BC

HERE = os.path.dirname(os.path.abspath(__file__))
REG = os.path.join(HERE, "..", "materials", "people.json")
# seat point (Blender axes of the vehicle) of the player's own arms, for the pose (people_prepare.py) and the builders of bike and scooter
FP_SEAT = {"fp_bike": np.array((0.0, 0.56, 0.510)), "fp_share": np.array((0.0, 0.44, 0.455))}


def load(pose):
    return np.load(os.path.join(HERE, "src", pose + ".npz"))


def joints(pose):
    """Joint positions in the figure's own space (hip-local Blender axes) by name."""
    z = load(pose)
    return {str(n): z["joints"][i] for i, n in enumerate(z["jnames"])}


def material(char):
    name = "IW_People_" + char
    return bpy.data.materials.get(name) or bpy.data.materials.new(name)


def add(name, pose, hip, yaw=0.0, keep=None, origin=None, shift=(0, 0, 0), mirror=False):
    """The figure as object `name`: seat point at `hip` (world, Blender), turned by yaw degrees. keep = mask over its triangles, origin = object origin
    (default hip), shift = offset in the figure's own axes, mirror = left and right changed."""
    z = load(pose)
    a = math.radians(yaw)
    r = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    s = BC.soup(z, shift, keep)
    if mirror:
        s = {k: v[:, [0, 2, 1]] * (np.array((-1, 1, 1)) if k in ("P", "N") else 1) if k != "K" else v for k, v in s.items()}
    s["P"], s["N"] = s["P"] @ r.T + np.array(hip, float), s["N"] @ r.T
    return add_soup(name, s, str(z["char"]), hip if origin is None else origin)


def add_soup(name, s, char, origin):
    """A part of a figure (body_cut.py, world coordinates) as object `name` with the figure's material."""
    o = np.array(origin, float)
    ids, first, inv = np.unique(np.round(s["P"].reshape(-1, 3) * 5e4).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    t = inv.reshape(-1, 3)
    ok = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])
    t, uv, n, c = t[ok], s["U"][ok], s["N"][ok], s["C"][ok]
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in s["P"].reshape(-1, 3)[first] - o], [], [tuple(map(int, q)) for q in t])
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.astype(np.float32).ravel())
    me.polygons.foreach_set("use_smooth", [True] * len(t))
    me.normals_split_custom_set([tuple(q) for q in n.reshape(-1, 3)])
    c = c.reshape(-1, 2)
    col = np.concatenate([c, np.zeros((len(c), 1)), np.ones((len(c), 1))], 1)
    me.color_attributes.new("Col", "BYTE_COLOR", "CORNER").data.foreach_set("color_srgb", col.astype(np.float32).ravel())
    me.materials.append(material(char))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = tuple(o)
    return ob


def arm(pose, side, origin, end=0.60):
    """One arm (side +1 = left) of a first-person pose as three objects: Hand<S>_LOD0 (origin at the wrist) that stays on the grip, Forearm<S>_LOD0 (origin
    where the builder wants it) and Upperarm<S>_LOD0 with the sleeve (origin at the shoulder), which the run-time sets with the two bones of arm_pose().
    Wrist and elbow are cut where the tube of the skin is round, a ball of the same skin on one side and a flat lid on the other, so they are closed at every
    bend (FR-520). The sleeve ends square to the upper arm (`end` = share of the way from elbow to shoulder joint), rounded off with its own cloth.
    -> objects, {"shoulder", "elbow", "wrist"} (Blender world, bar straight)"""
    z, j = load(pose), joints(pose)
    k, sd = ("l", "L") if side > 0 else ("r", "R")
    hip = FP_SEAT[pose]
    s = BC.soup(z, hip)
    s = BC.pick(s, s["P"][:, :, 0].mean(1) * side > 0)
    w, a, b = (j[n + k] + hip for n in ("hand_", "lowerarm_", "upperarm_"))
    cloth = s["K"] == 3
    skin, sleeve = BC.pick(s, ~cloth), BC.pick(s, cloth)
    n = (a - w) / np.linalg.norm(a - w)
    (tube, qw), (hand, qh) = BC.halves(skin, w + n * 0.012, -n)
    u = (b - a) / np.linalg.norm(b - a)
    m = (n + u) / np.linalg.norm(n + u)                                          # half way between the two bones: nothing is lost or doubled in the pose itself
    (fore, qe), (upper, qu) = BC.halves(tube, a, m)
    wrist, elbow = BC.middle(qh), BC.middle(qe)
    hand = BC.join(hand, BC.dome(qh, n, 0.024, rings=2))
    fore = BC.join(fore, BC.dome(qw, -n, 0.006, rings=1), BC.dome(qe, m, 0.040, rings=3))
    at = a + (b - a) * end
    upper = BC.join(BC.closed_cut(upper, at, u, 0.02, whole=True, rings=1), BC.dome(qu, -m, 0.008, rings=1))
    sleeve = BC.closed_cut(sleeve, at, u, 0.060, straight=0.05, whole=True, end_open=0.95, room=0.03, rings=3,
                           centre=b + np.array((-side * 0.03, 0.0, 0.0)))                     # the shoulder leans towards the neck
    c = str(z["char"])
    return ([add_soup("Hand%s_LOD0" % sd, hand, c, wrist), add_soup("Forearm%s_LOD0" % sd, fore, c, origin), add_soup("Upperarm%s_LOD0" % sd, BC.join(upper, sleeve), c, b)],
            {"shoulder": b, "elbow": elbow, "wrist": wrist})


def spin(p, pivot, axis, deg):
    """Points turned about an axis through pivot."""
    k, a = np.array(axis, float) / np.linalg.norm(axis), math.radians(deg)
    d = np.asarray(p, float) - np.array(pivot, float)
    return d * math.cos(a) + np.cross(k, d) * math.sin(a) + (d @ k)[..., None] * k * (1 - math.cos(a)) + np.array(pivot, float)


def reach(shoulder, elbow, wrist, now):
    """Where the run-time puts shoulder and elbow when the wrist is at `now` (RideArms.Reach, the same maths). The first three are the
    pose with the bar straight. The shoulder stays where it is as long as the arm is long enough; towards the end of the arm it comes forward by what is
    missing (along the arm of the pose), as a rider leans, softly, so that the elbow never snaps straight. The elbow bends to the side it has in the pose."""
    s, e, w, g = (np.array(q, float) for q in (shoulder, elbow, wrist, now))
    l1, l2, rest = np.linalg.norm(e - s), np.linalg.norm(w - e), np.linalg.norm(w - s)
    d, out, fwd = g - s, e - s, (w - s) / rest
    ln, soft = np.linalg.norm(d), (l1 + l2) * 0.998 - rest
    if ln > rest:
        ln = rest + soft * (1 - math.exp(-(ln - rest) / soft))
        a = float(d @ fwd)
        s = s + fwd * (a - math.sqrt(max(a * a - float(d @ d) + ln * ln, 0.0)))
        d = g - s
    d = d / np.linalg.norm(d)
    out = out - d * (out @ d)
    c = np.clip((l1 * l1 + ln * ln - l2 * l2) / (2 * l1 * ln), -1, 1)
    return s, s + (d * c + out / np.linalg.norm(out) * math.sqrt(1 - c * c)) * l1


def arm_moves(joints, pivot, axis, deg):
    """The arms with the bar turned by deg: {object name: function from points of the pose to points now}. joints = {"L"/"R": arm()'s joints}."""
    def part(o, a, o1, b):
        m = BC.swing(a, b)
        return lambda p: (np.asarray(p, float) - o) @ m.T + o1
    r = {}
    for sd, j in joints.items():
        s, e, w = (np.array(j[k], float) for k in ("shoulder", "elbow", "wrist"))
        w1 = spin(w, pivot, axis, deg)
        s1, e1 = reach(s, e, w, w1)
        r["Hand%s_LOD0" % sd] = lambda p: spin(p, pivot, axis, deg)
        r["Forearm%s_LOD0" % sd] = part(e, w - e, e1, w1 - e1)
        r["Upperarm%s_LOD0" % sd] = part(s, e - s, s1, e1 - s1)
    return r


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
