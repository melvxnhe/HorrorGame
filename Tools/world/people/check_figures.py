"""check_figures.py - looks at the people of the built vehicles the way the player can see them (review rounds 4 and 5, R4V-1 to R4V-4, R5V-1; DECISIONS
FR-460 to FR-463, FR-520 to FR-523).

    /home/user/bpyvenv/bin/python Tools/world/people/check_figures.py [--fbx <folder with other copies of the FBX files>]          (about 20 s)

1. From the saddle of the bicycle and of the rental scooter, bar from lock to lock, pedals round, the arms where RideArms.cs puts them: no look into an open arm
   or leg, nothing nearer than 0.4 m, and the end of the sleeve at the shoulder never in a picture the player gets by looking around: a person's arm goes on there.
2. The cyclist of the traffic from all sides at four angles of the pedals: no look into an open leg.
3. Every passenger of the bus stays inside the inner wall and stands on the floor, not in it.
Reads the FBX files and the JSON files next to them; exit code 1 on a FAIL, 2 when an FBX is only a git LFS pointer and nothing else failed."""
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
TURNS = ("Steer", "WheelF", "Lever", "Bell", "LampLens", "Hand", "Forearm", "SpeedLamp", "Bar")            # parts that turn with the bar
FIGURE = ("Hand", "Forearm", "Upperarm", "Rider")
LOOKS = range(-110, 111, 10)                                                                                # as far as the head turns on the saddle
bad, away = [], []


def row(ok, text):
    print("[figures] %s %s" % ("PASS" if ok else "FAIL", text))
    if not ok:
        bad.append(text)


def b(p):
    """vehicle space (Unity) -> Blender"""
    return np.array((-p[0], -p[2], p[1]), float)


def load(folder, name):
    """Triangles (world, Blender) and origin of every nearest-detail part of an FBX; None: only the pointer is here."""
    with open(os.path.join(ALT or folder, name + ".fbx"), "rb") as f:
        if f.read(40).startswith(b"version https://git-lfs"):
            away.append(name)
            print("[figures] NOT CHECKED %s.fbx: a git LFS pointer (git lfs pull)" % name)
            return None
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


def in_sight(part, others, eye):
    """The triangles of `part` whose middle the eye sees from the front."""
    al = np.concatenate([part, others])
    tree = BVHTree.FromPolygons([tuple(p) for p in al.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(al))])
    d = part.mean(1) - eye
    ln = np.linalg.norm(d, axis=1)
    ok = np.zeros(len(part), bool)
    for i in np.where((d * np.cross(part[:, 1] - part[:, 0], part[:, 2] - part[:, 0])).sum(1) < 0)[0]:
        h = tree.ray_cast(Vector(eye), Vector(d[i] / ln[i]), ln[i] + 0.01)
        ok[i] = h[0] is not None and h[3] > ln[i] - 0.0015
    return part[ok]


def picture(t, eye, yaw, down):
    """Share of the player's picture (60 degrees, 16:9) that the triangles t fill when he looks yaw to the right and down."""
    y, p = math.radians(yaw), math.radians(down)
    f, r = np.array((-math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), -math.sin(p))), np.array((-math.cos(y), math.sin(y), 0.0))
    q = t - eye
    z = q @ f
    q, z = q[z.min(1) > 0.1], z[z.min(1) > 0.1] * math.tan(math.radians(30))
    u, v = q @ r / z / (16 / 9), q @ np.cross(r, f) / z
    a = np.abs((u[:, 1] - u[:, 0]) * (v[:, 2] - v[:, 0]) - (u[:, 2] - u[:, 0]) * (v[:, 1] - v[:, 0])) / 8
    return a[(np.abs(u.mean(1)) < 1) & (np.abs(v.mean(1)) < 1)].sum()


def rider(name, parts, j, eye, cranks):
    if parts is None:
        return
    st, worst, near, ends = j["steer"], (0.0, None, None), 9.0, {}
    pv, ax = b(st["pos"]), b(st["axis"])
    arms = {sd: {k: b(q) for k, q in a.items()} for sd, a in j["arms"].items()}
    three = "UpperarmL_LOD0" in parts                                                                       # else an arm of one part, which turned with the bar
    for k, (t, _) in parts.items():                                                                         # the round end: the sleeve beyond 60 % of the upper arm
        if k.startswith(("Forearm", "Upperarm")):
            a = arms[k.split("_")[0][-1]]
            ln = np.linalg.norm(a["shoulder"] - a["elbow"])
            u, q = (a["shoulder"] - a["elbow"]) / ln, t.mean(1) - a["elbow"]
            ends[k] = (q @ u > 0.6 * ln) & (np.linalg.norm(q - np.outer(q @ u, u), axis=1) < 0.1)
    low = {}
    for deg in cranks:
        now = legs(parts, j, deg) if "legs" in j else {k: t for k, (t, _) in parts.items()}
        for bar in (-35, -20, 0, 20, 35):
            put = PE.arm_moves(arms, pv, ax, -bar) if three else {}                                         # bar > 0: to the right, as in Unity
            p = {k: put[k](t) if k in put else PE.spin(t, pv, ax, -bar) if k.startswith(TURNS) else t for k, t in now.items()}
            fig = np.concatenate([t for k, t in p.items() if k.startswith(FIGURE)])
            oth = np.concatenate([t for k, t in p.items() if not k.startswith(FIGURE)])
            near = min(near, np.linalg.norm(fig.reshape(-1, 3) - eye, axis=1).min())
            w = BC.seen_hollow(fig, oth, [eye])
            if w[0] > worst[0]:
                worst = (w[0], "bar %d, crank %d" % (bar, deg), w[2])
            if deg == cranks[0]:
                e = in_sight(np.concatenate([p[k][m] for k, m in ends.items()]), np.concatenate([t[~ends[k]] if k in ends else t for k, t in p.items()]), eye)
                low[bar] = {y: next((d for d in range(0, 75, 5) if picture(e, eye, y, d) >= 0.007), 75) for y in LOOKS}
    row(worst[0] < 8, "%s from the saddle: at most %.1f cm2 of the inside of an arm or leg in sight (%s)" % (name, *worst[:2]))      # up to 5: into the sleeve, at a lock
    row(near > 0.4, "%s: nearest part of the own body %.3f m from the eye" % (name, near))
    # the first look down with the end of a sleeve on 0.7 % of the picture: 35 with the bar straight, so there nothing is asked of a turned bar that a straight one lacks
    for bar, at in low.items():
        y = min(at, key=at.get)
        ahead = min(d for q, d in at.items() if abs(q) <= 20)
        row(at[y] >= 35 and ahead >= 50, "%s, bar %d: the end of a sleeve comes into the picture from %d deg down (looking %d to the side), straight ahead from %d" % (name, bar, at[y], y, ahead))


def main():
    rider("bicycle", load(BIKE, "PlayerBike"), data(BIKE, "PlayerBike"), np.array((0, 0.15, 1.52)), range(0, 360, 60))
    rider("rental scooter", load(SHARE, "ShareScooter"), data(SHARE, "ShareScooter"), np.array((0, 0.20, 1.45)), (0,))
    cyclist(load(TRAFFIC, "Veh_Bicycle"), data(TRAFFIC, "Vehicles"))
    passengers(load(TRAFFIC, "Veh_Bus"), data(TRAFFIC, "Bus"))
    print("[figures] %s" % ("%d FAIL" % len(bad) if bad else "PASS, NOT CHECKED: " + ", ".join(away) if away else "ALL PASS"))
    sys.exit(1 if bad else 2 if away else 0)


def cyclist(parts, j):
    if parts is None:
        return
    j = (j.get("vehicles") or j)["Veh_Bicycle"]
    eyes = [(2.4 * math.sin(math.radians(a)), 2.4 * math.cos(math.radians(a)), z) for a in range(0, 360, 45) for z in (1.0, 1.6)]
    worst = (0.0, None, None)
    for deg in (0, 90, 180, 270):
        p = legs(parts, j, deg)
        is_leg = [k for k in p if k.startswith(("Rider_Thigh", "Rider_Shin"))]
        w = BC.seen_hollow(np.concatenate([p[k] for k in is_leg]), np.concatenate([t for k, t in p.items() if k not in is_leg]), eyes)
        worst = max(worst, w, key=lambda q: q[0])
    row(worst[0] < 6, "cyclist: at most %.1f cm2 of the inside of a leg in sight" % worst[0])


def passengers(parts, j):
    if parts is None:
        return
    bus = np.concatenate([t for k, (t, _) in parts.items() if k.startswith(("Body", "Door"))])
    tree = BVHTree.FromPolygons([tuple(q) for q in bus.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(bus))])
    wall = j["width"] / 2 - 0.05
    for k in sorted(k for k in parts if k.startswith("Passenger")):
        v = parts[k][0].reshape(-1, 3)
        row(np.abs(v[:, 0]).max() < wall, "bus %s: %.3f m from the middle, inner wall at %.3f" % (k, np.abs(v[:, 0]).max(), wall))
        sole = v[v[:, 2] < v[:, 2].min() + 0.06]
        up = max(tree.ray_cast(Vector((x, y, z + 0.30)), Vector((0, 0, -1)))[0].z - v[:, 2].min() for x, y, z in sole[::7])
        row(up < 0.03, "bus %s: floor under the shoes at most %.3f m above the soles" % (k, up))


if __name__ == "__main__":
    main()
