"""check_figures.py - looks at the people of the built vehicles the way the player can see them (review round 4, R4V-1 to R4V-4; DECISIONS FR-460 to FR-463).

    /home/user/bpyvenv/bin/python Tools/world/people/check_figures.py [--fbx <folder with other copies of the FBX files>]          (about 1 min)

1. From the saddle of the bicycle and of the rental scooter, bar from lock to lock, pedals round: no look into an open arm or leg, nothing nearer than 0.4 m.
2. The cyclist of the traffic from all sides at four angles of the pedals: no look into an open leg.
3. Every passenger of the bus stays inside the inner wall and stands on the floor, not in it.
Reads the FBX files and the JSON files next to them; exit code 1 on a FAIL."""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import body_cut as BC  # noqa: E402
import people as PE  # noqa: E402

A = os.path.normpath(os.path.join(HERE, "..", "..", "..", "Assets"))
ALT = sys.argv[sys.argv.index("--fbx") + 1] if "--fbx" in sys.argv else None
TRAFFIC, BIKE, SHARE = os.path.join(A, "Iwatsuki", "Art", "Traffic"), os.path.join(A, "Game", "Art", "Bike"), os.path.join(A, "Game", "Art", "Share")
TURNS = ("Steer", "WheelF", "Lever", "Bell", "LampLens", "Forearm", "SpeedLamp", "Bar")            # parts that turn with the bar
bad = []


def row(ok, text):
    print("[figures] %s %s" % ("PASS" if ok else "FAIL", text))
    if not ok:
        bad.append(text)


def b(p):
    """vehicle space (Unity) -> Blender"""
    return np.array((-p[0], -p[2], p[1]), float)


def load(folder, name):
    """Triangles (world, Blender) and origin of every nearest-detail part of an FBX."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=os.path.join(ALT or folder, name + ".fbx"))
    bpy.context.view_layer.update()
    out = {}
    for o in bpy.data.objects:
        if o.type != "MESH" or "_LOD1" in o.name or "_LOD2" in o.name:
            continue
        o.data.calc_loop_triangles()
        m = np.array(o.matrix_world)
        v = np.array([tuple(q.co) for q in o.data.vertices]) @ m[:3, :3].T + m[:3, 3]
        out[o.name] = (v[np.array([t.vertices for t in o.data.loop_triangles])], m[:3, 3].copy())
    return out


def data(folder, name):
    with open(os.path.join(folder, name + ".json"), encoding="utf-8") as f:
        return json.load(f)


def legs(parts, j, deg):
    """The parts with thighs and shins where IwVehicleRig.Legs() puts them at this angle of the crank (Blender axes: front -y)."""
    r = {k: t for k, (t, _) in parts.items() if not k.startswith(("Rider_Thigh", "Rider_Shin"))}
    c, l1, l2 = b(j["crank"]["pos"]), j["thigh"], j["shin"]
    for i, s in enumerate("LR"):
        a = math.radians(deg + 180 * i)
        hip = parts["Rider_Thigh%s_LOD0" % s][1]
        foot = np.array((-j["legs"][s]["pedalX"], c[1] - math.sin(a) * j["crank"]["length"], c[2] + math.cos(a) * j["crank"]["length"]))
        d = foot - hip
        ln = min(max(np.linalg.norm(d), 0.05), l1 + l2 - 0.001)
        d = d / np.linalg.norm(d)
        w = math.degrees(math.acos(np.clip((l1 * l1 + ln * ln - l2 * l2) / (2 * l1 * ln), -1, 1)))
        side = np.cross(d, (0, -1, 0))
        up = min((PE.spin(d, (0, 0, 0), side, w), PE.spin(d, (0, 0, 0), side, -w)), key=lambda q: q[1])          # knee forward
        knee = hip + up * l1
        for nm, at, to in (("Rider_Thigh%s_LOD0" % s, hip, up), ("Rider_Shin%s_LOD0" % s, knee, foot - knee)):
            t, o = parts[nm]
            r[nm] = BC.turned({"P": t - o, "N": t}, np.zeros(3), (0, 0, -1), to)["P"] + at
    return r


def rider(name, parts, j, eye, cranks):
    st, worst, near = j["steer"], (0.0, None, None), 9.0
    pv, ax = b(st["pos"]), b(st["axis"])
    for deg in cranks:
        now = legs(parts, j, deg) if "legs" in j else {k: t for k, (t, _) in parts.items()}
        for bar in (-35, -20, 0, 20, 35):
            p = {k: PE.spin(t, pv, ax, bar) if k.startswith(TURNS) else t for k, t in now.items()}
            fig = np.concatenate([t for k, t in p.items() if k.startswith(("Forearm", "Rider"))])
            oth = np.concatenate([t for k, t in p.items() if not k.startswith(("Forearm", "Rider"))])
            near = min(near, np.linalg.norm(fig.reshape(-1, 3) - eye, axis=1).min())
            w = BC.seen_hollow(fig, oth, [eye])
            if w[0] > worst[0]:
                worst = (w[0], "bar %d, crank %d" % (bar, deg), w[2])
    row(worst[0] < 8, "%s from the saddle: at most %.1f cm2 of the inside of an arm or leg in sight (%s)" % (name, *worst[:2]))      # up to 5: into the sleeve, at a lock
    row(near > 0.4, "%s: nearest part of the own body %.3f m from the eye" % (name, near))


def main():
    rider("bicycle", load(BIKE, "PlayerBike"), data(BIKE, "PlayerBike"), np.array((0, 0.15, 1.52)), range(0, 360, 60))
    rider("rental scooter", load(SHARE, "ShareScooter"), data(SHARE, "ShareScooter"), np.array((0, 0.20, 1.45)), (0,))
    parts, j = load(TRAFFIC, "Veh_Bicycle"), data(TRAFFIC, "Vehicles")
    j = (j.get("vehicles") or j)["Veh_Bicycle"]
    eyes = [(2.4 * math.sin(math.radians(a)), 2.4 * math.cos(math.radians(a)), z) for a in range(0, 360, 45) for z in (1.0, 1.6)]
    worst = (0.0, None, None)
    for deg in (0, 90, 180, 270):
        p = legs(parts, j, deg)
        is_leg = [k for k in p if k.startswith(("Rider_Thigh", "Rider_Shin"))]
        w = BC.seen_hollow(np.concatenate([p[k] for k in is_leg]), np.concatenate([t for k, t in p.items() if k not in is_leg]), eyes)
        worst = max(worst, w, key=lambda q: q[0])
    row(worst[0] < 6, "cyclist: at most %.1f cm2 of the inside of a leg in sight" % worst[0])

    parts, j = load(TRAFFIC, "Veh_Bus"), data(TRAFFIC, "Bus")
    bus = np.concatenate([t for k, (t, _) in parts.items() if k.startswith(("Body", "Door"))])
    tree = BVHTree.FromPolygons([tuple(q) for q in bus.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(bus))])
    wall = j["width"] / 2 - 0.05
    for k in sorted(k for k in parts if k.startswith("Passenger")):
        v = parts[k][0].reshape(-1, 3)
        row(np.abs(v[:, 0]).max() < wall, "bus %s: %.3f m from the middle, inner wall at %.3f" % (k, np.abs(v[:, 0]).max(), wall))
        sole = v[v[:, 2] < v[:, 2].min() + 0.06]
        up = max(tree.ray_cast(Vector((x, y, z + 0.30)), Vector((0, 0, -1)))[0].z - v[:, 2].min() for x, y, z in sole[::7])
        row(up < 0.03, "bus %s: floor under the shoes at most %.3f m above the soles" % (k, up))
    print("[figures] %s" % ("ALL PASS" if not bad else "%d FAIL" % len(bad)))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
