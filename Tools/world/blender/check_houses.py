"""check_houses.py - five things of the houses and the street kit that a picture shows only by chance (repairs before the big bake, DECISIONS FR-562 to FR-564, FR-655, FR-656).

    /home/user/bpyvenv/bin/python Tools/world/blender/check_houses.py          # about a minute, reads the finished FBX files

rims    light of the lit windows on their walls: every piece carries the uv of its wall, and all lights on one point of a wall together stay under half of white, evening
        and night (round 3 multiplied them: a strip between two windows was brighter than both)
twice   no face of a house is built twice in one place (R8-1: the light on a window's frame came once from every wall in line with it, and light ADDS: twice as bright)
signs   the face of a sign is one plane: no sheet of it hangs a few mm before another (C6B-4: each gets its own piece of the light map, so the text field stood out as a rectangle)
plates  corner shade of kit pieces (streets_ao.py): no face over 200 cm2 whose corners are much darker than its middle really is (plates in frames were black)
hooks   service cables: no hook within 0.2 m of a window, a door, a shutter or a sign
"""
import glob
import os
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import buildings  # noqa: E402
import streets_ao  # noqa: E402
import wlib  # noqa: E402
from streets_world import SOFT  # noqa: E402

PLATES = ("SignStop", "ABoard", "BusStop", "RecycleCage", "BicycleShelter_B6", "VendingMachine", "PSign", "HydrantSign")
fails = 0


def load(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path)
    return [o for o in bpy.data.objects if o not in before and o.type == "MESH"]


def say(what, bad, text):
    global fails
    fails += bool(bad)
    print("[houses] %s: %s %s%s" % (what, "FAIL" if bad else "PASS", text, "".join("\n    " + str(b) for b in bad[:12])))


def fall(x, y):
    r = min(1.0, (x * x + y * y) ** 0.5); k = 1 - r
    return 0.55 * k * k * 2.71828 ** (-1.2 * r) + 0.45 * (1 - r * r) ** 2          # IwWindowRim.shader


def rims(ob):
    """Problems of one <chunk>_glow_decal; number of pieces; most light on one point."""
    me, bad, P, most = ob.data, [], [], 0.0
    if len(me.uv_layers) < 2:
        return ["%s: no uv of the wall" % ob.name], 0, 0.0
    uv, wall, col = me.uv_layers[0].data, me.uv_layers[1].data, me.color_attributes[0].data
    for p in me.polygons:
        li = p.loop_indices; v = [ob.matrix_world @ me.vertices[i].co for i in p.vertices]; n = (ob.matrix_world.to_3x3() @ p.normal).normalized()
        if max(z.uv[0] for z in (uv[i] for i in li)) < 0.61 and max(z.uv[1] for z in (uv[i] for i in li)) == 0.0 and min((me.vertices[p.vertices[i]].co - me.vertices[p.vertices[i - 1]].co).length for i in range(4)) < 0.08:
            continue                                             # the frame's own faces (window_rims._reveal), 2 to 6 cm deep
        t = Vector((-n.y, n.x, 0)); a = [q.dot(t) for q in v]; z = [q.z for q in v]; w = [wall[i].uv for i in li]
        if abs((max(a) - min(a)) - (max(q.x for q in w) - min(q.x for q in w))) > 0.01 or abs((max(z) - min(z)) - (max(q.y for q in w) - min(q.y for q in w))) > 0.01:
            bad.append("%s: the wall's picture is stretched at %s" % (ob.name, [round(x, 1) for x in v[0]]))
        c = col[li[0]].color_srgb
        P.append((round(n.x, 2), round(n.y, 2), round(v[0].dot(n), 1), min(a), max(a), min(z), max(z), [(a[i], z[i], uv[li[i]].uv) for i in range(4)], c[3], max(c[:3])))
    for night in (False, True):
        by = {}
        for q in P:
            if (q[8] < 0.75) if night else (q[8] > 0.25):
                by.setdefault(q[:3], []).append(q)
        for g in by.values():
            for q in g:
                a, z = (q[3] + q[4]) / 2, (q[5] + q[6]) / 2; s = 0.0
                for r in g:
                    if r[3] <= a <= r[4] and r[5] <= z <= r[6]:
                        x, y = (sum(abs(1 - abs(a - c[0]) / max(r[4] - r[3], 1e-6)) * abs(1 - abs(z - c[1]) / max(r[6] - r[5], 1e-6)) * c[2][k] for c in r[7]) for k in (0, 1))
                        s += r[9] * fall(x, y) * buildings.RIM
                most = max(most, s)
                if s > 0.5:
                    bad.append("%s: light %.2f on the wall at %s" % (ob.name, s, [round(x, 1) for x in (a, z)]))
    return bad, len(P), most


def twice(ob):
    """Faces of one object with the same corners that look the same way. Light of windows (<chunk>_glow_decal) only when it also falls off the same way and burns at the same
    hour: the strip of wall between two windows is lit from both sides, and that is two lights."""
    me, glow, seen, bad = ob.data, ob.name.split(".")[0].endswith("_glow_decal"), {}, []
    co = [ob.matrix_world @ v.co for v in me.vertices]; mm = [tuple(round(c * 1000) for c in v) for v in co]; m3 = ob.matrix_world.to_3x3()
    uv = me.uv_layers[0].data if glow else None; col = me.color_attributes[0].data if glow else None
    for p in me.polygons:
        k = tuple(sorted(mm[v] + ((round(uv[i].uv[0], 1), round(uv[i].uv[1], 1)) if glow else ()) for i, v in zip(p.loop_indices, p.vertices)))
        n = m3 @ p.normal; when = col[p.loop_indices[0]].color_srgb[3] if glow else 0.5
        for m, w, i in seen.get(k, ()):
            if m.dot(n) > 0.9 and (min(when, w) > 0.25 or max(when, w) < 0.75):
                bad.append("%s: twice at %s, %s and %s" % (ob.name, [round(x, 2) for x in co[p.vertices[0]]], me.materials[i].name, me.materials[p.material_index].name)); break
        seen.setdefault(k, []).append((n, when, p.material_index))
    return bad


def signs(ob):
    """Sheets of a sign's face (IW_Bldg_SignBand*) that hang 0.5 to 20 mm before another one; number of sheets."""
    me, P, bad = ob.data, [], []
    for p in me.polygons:
        if me.materials[p.material_index].name.startswith("IW_Bldg_SignBand"):
            v = [ob.matrix_world @ me.vertices[i].co for i in p.vertices]; n = (ob.matrix_world.to_3x3() @ p.normal).normalized(); t = Vector((-n.y, n.x, 0)); a = [q.dot(t) for q in v]
            P.append((v[0], n, min(a), max(a), min(q.z for q in v), max(q.z for q in v)))
    for i, q in enumerate(P):
        for r in P[:i]:
            w, h = min(q[3], r[3]) - max(q[2], r[2]), min(q[5], r[5]) - max(q[4], r[4])
            if q[1].dot(r[1]) > 0.999 and 0.0005 < abs((q[0] - r[0]).dot(q[1])) < 0.02 and min(w, h) > 0.02:
                bad.append("%s: %.2f x %.2f m of one sheet %.0f mm before another at %s" % (ob.name, w, h, 1000 * abs((q[0] - r[0]).dot(q[1])), [round(x, 1) for x in q[0]]))
    return bad, len(P)


def plates(name):
    bad = []
    for o in load(os.path.join(wlib.REPO, "Assets", "Iwatsuki", "Art", "Kit", "Prop_%s.fbx" % name)):
        me = o.data
        if "_LOD1" in o.name or "_LOD2" in o.name or not me.color_attributes.get("Col"):
            continue
        vs = [v.co.copy() for v in me.vertices]; mats = [m.name.split(".")[0] for m in me.materials]; see = [streets_ao._see_through(m) for m in mats]
        trees = [[tuple(p.vertices) for p in me.polygons if see[p.material_index] == k and mats[p.material_index] != "IW_Contact_Shadow"] for k in (0, 1)]
        trees = [BVHTree.FromPolygons(vs, q) if q else None for q in trees]; col = me.color_attributes["Col"].data
        for p in me.polygons:
            if p.area < 0.02 or mats[p.material_index] == "IW_Contact_Shadow":
                continue
            have = max(col[i].color_srgb[0] for i in p.loop_indices); true = 0.22 + 0.78 * streets_ao._open(*trees, p.center + p.normal * 0.002, p.normal.to_track_quat("Z", "Y"))
            if have < true - 0.35:
                bad.append("%s %s: corners %.2f, middle %.2f, %.2f m2" % (o.name, mats[p.material_index], have, true, p.area))
    return bad


def hooks(faces):
    V, F, L = faces
    tree = BVHTree.FromPolygons(V, F); G = []
    for o in load(os.path.join(wlib.WORLD_DIR, "Streets_Wires.fbx")):
        names = [m.name for m in o.data.materials]
        for p in o.data.polygons:
            if "Pole_Steel" in names[p.material_index]:
                q = o.matrix_world @ p.center
                g = next((g for g in G if (g[0] / g[1] - q).length < 0.45), None)
                if g:
                    g[0] += q; g[1] += 1
                else:
                    G.append([q, 1])
    P = [g[0] / g[1] for g in G]
    return [(L[h[2]], [round(x, 1) for x in q]) for q in P for h in [tree.find_nearest(q, 0.2)] if h[0] is not None], len(P)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    V, F, L, bad, n, most, double, sheets, faces, ns = [], [], [], [], 0, 0.0, [], [], 0, 0
    for f in sorted(glob.glob(os.path.join(wlib.WORLD_DIR, "Bldg_*.fbx"))):
        if "Backdrop" in f:
            continue
        for o in load(f):
            double += twice(o); faces += len(o.data.polygons); b, k = signs(o); sheets += b; ns += k
            if o.name.split(".")[0].endswith("_glow_decal"):
                b, k, m = rims(o); bad += b; n += k; most = max(most, m)
            if "decal" in o.name:
                continue
            soft = [any(t in m.name for t in SOFT) for m in o.data.materials]; n0 = len(V)
            if any(soft):
                V += [o.matrix_world @ v.co for v in o.data.vertices]
                for p in o.data.polygons:
                    if soft[p.material_index]:
                        F.append(tuple(i + n0 for i in p.vertices)); L.append((o.name, o.data.materials[p.material_index].name))
    say("rims", bad or ([] if n else ["none found"]), "%d pieces of wall with the light of a window, at most %.2f of white" % (n, most))
    say("twice", double or ([] if faces else ["none found"]), "%d faces, %d of them built twice" % (faces, len(double)))
    say("signs", sheets or ([] if ns else ["none found"]), "%d sheets of sign faces" % ns)
    say("plates", [b for k in PLATES for b in plates(k)], "%d kit pieces" % len(PLATES))
    bad, n = hooks((V, F, L))
    say("hooks", bad or ([] if n else ["none found"]), "%d brackets" % n)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
