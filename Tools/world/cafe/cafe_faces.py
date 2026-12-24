"""cafe_faces.py - one-sided geometry check for よたか珈琲店 (review C2-B X1). Owner: café modeller. Runs inside cafe_build.py
after the clearance check, or alone with the bpy venv from the repository root:

    /home/user/bpyvenv/bin/python Tools/world/cafe/cafe_faces.py [-v]

Why: the chunks are one-sided polygon soups and Unity culls back faces. Blender's Cycles previews render back faces, so a missing
inner wall face (X1: the interior faces of the outer walls were built but never exported) looked fine in every preview while the
engine showed the yard and the sky through the kitchen, corridor and staff-room walls.

What it does (café-local frame, cafe_common.py): it rebuilds the chunk meshes (cafe_geo, no bpy objects), puts every exported
polygon into one BVH tree, and casts 4000 rays (a Fibonacci sphere) from a few points in every room. For each ray the first face hit
must face the ray's origin (its normal against the ray). A back-face hit is a hole the player sees through in Unity. Rays that hit
nothing left through an opening (doors are kit pieces, not in the chunks; windows) and are only counted.

Kit pieces are not chunk geometry; the closed door leaves and fridge doors are added as two-sided proxy rectangles (DOOR_PROXIES:
any hit on them counts as a front face), so with the doors shut every ray must stay inside the building. The layout's buildings are
not in the tree.

Exit 1 when a room has back-face hits on more than BACK_TOL of its rays (0.2 %: a few rays grazing thin open-ended pieces such as
the stool foot rings are allowed), a back-face cluster of 3 or more rays on a wall, ceiling or floor object (Int_Walls,
Int_Partitions, Int_Ceiling, Ext_Shell, Floor_*), or (inside) more than ESC_TOL of its rays escaping (a hole to the outside).
A coplanar pair of opposite faces (the awning) is a two-sided surface: a hit on it is never a back face.
"""
import argparse
import json
import math
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "blender"))

import bpy  # noqa: E402,F401  (bpy makes mathutils importable)
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import cafe_common as C  # noqa: E402
import cafe_geo as G  # noqa: E402
import cafe_lib as L  # noqa: E402

REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
ATLAS_INDEX = os.path.join(REPO, "Assets", "Iwatsuki", "Art", "Textures", "Cafe_Signs", "Cafe_Atlas_index.json")
N_RAYS = 4000
BACK_TOL = 0.002
ESC_TOL = 0.002
# closed kit leaves as (axis, plane, a0, a1, z0, z1): axis "x" = a rectangle in the plane y = plane spanning x a0..a1
DOOR_PROXIES = [
    ("x", C.Y_SERVICE, C.STAFF_DOOR_X0, C.STAFF_DOOR_X1, 0.0, 2.05),              # staff door
    ("x", C.DEPTH - C.WALL_T / 2, C.BACK_DOOR_X0, C.BACK_DOOR_X1, 0.0, 2.05),     # back door
    ("y", C.X_CORR_E, C.Y_SIDE_DOOR0, C.Y_SIDE_DOOR1, 0.0, 2.05),                  # staff-room door
    ("y", C.X_CORR0 + 0.025, C.Y_SIDE_DOOR0, C.Y_SIDE_DOOR1, 0.0, 2.05),           # kitchen sliding door (corridor face)
    ("x", C.Y_TOILET_LOBBY, 8.3, 9.0, 0.0, 2.05),                                  # WC
    ("x", C.Y_TOILET_LOBBY - 0.08, 10.2, 11.1, 0.0, 2.05),                         # accessible WC (sliding)
    ("x", 0.10, 10.5, 11.5, 0.0, 2.38),                                            # outer automatic door
    ("x", 1.86, 10.35, 11.35, 0.0, 2.2),                                           # inner 風除室 door
    ("y", 1.02, 10.82, 11.98, 0.06, 1.82),                                         # kitchen fridge doors
    ("y", 1.56, 3.62, 4.76, 0.09, 0.77),                                           # milk fridge door
]
CONTENT = os.path.join(REPO, "Assets", "Game", "Content", "cafe.json")
FRONT_FREE = 0.5
HIDDEN_TOL = 0.3
HAND_FAR = 2.5              # metres: light for a hand at work comes from nearer than that
BURIED_TOL = 0.35           # part of all directions in which a light probe may see back faces first (a loose cup or a leaf near it is no harm)
STRUCTURE = ("Int_Walls", "Int_Partitions", "Int_Ceiling", "Ext_Shell", "Floor_")

# rooms: name -> sample points (x, y, z above FFL), inside the room, clear of furniture
ROOMS = {
    "front floor": [(6.0, 4.4, 1.5), (9.0, 3.0, 1.6), (4.0, 2.0, 1.2)],
    "queue / bar front": [(3.1, 3.8, 1.6)],
    "bar aisle": [(1.1, 3.0, 1.5), (1.1, 8.5, 1.5)],
    "風除室": [(11.0, 1.0, 1.5)],
    "back half / booths": [(6.0, 7.8, 1.5), (10.0, 9.5, 1.4), (3.4, 9.6, 1.4)],
    "kitchen": [(1.8, 11.4, 1.5), (2.0, 12.9, 1.4)],
    "pantry": [(0.8, 13.45, 1.2)],
    "corridor": [(4.15, 11.0, 1.5), (4.15, 13.2, 1.5)],
    "staff room": [(6.3, 11.6, 1.5), (6.3, 12.8, 1.4)],
    "toilet lobby": [(9.0, 11.2, 1.5)],
    "WC": [(8.8, 12.6, 1.5)],
    "accessible WC": [(10.7, 12.4, 1.5)],
    # outside (escaping rays are the sky: allowed); a back face here is a hole in the café's outer skin
    "pavement (outside)": [(6.0, -2.0, 1.4), (11.0, -1.5, 1.4)],
    "yard (outside)": [(3.0, 15.4, 1.3), (6.5, 15.3, 1.3)],
    "side passage (outside)": [(12.6, 8.0, 1.3)],
}


def fib_dirs(n):
    out = []
    ga = math.pi * (3 - math.sqrt(5))
    for i in range(n):
        z = 1 - 2 * (i + 0.5) / n
        r = math.sqrt(max(0.0, 1 - z * z))
        a = ga * i
        out.append(Vector((r * math.cos(a), r * math.sin(a), z)))
    return out


def build_tree():
    with open(ATLAS_INDEX, encoding="utf-8") as f:
        G.ATLAS.update(json.load(f))
    groups = {"Cafe_Shell": G.shell()}
    groups.update(G.props())
    groups.update(G.outside())
    V, F, meta = [], [], []
    twins = defaultdict(list)            # centroid -> normals: a coplanar opposite pair (the awning) is a two-sided surface
    for chunk, objs in groups.items():
        for name, mb in objs.items():
            b = len(V)
            V.extend(mb.V)
            for f, mi, lm in zip(mb.F, mb.MI, mb.L):
                if lm is not None and lm[0] in L.RIMS:          # the rim of a glass ball: Unity culls its near half on purpose (cafe_shapes.bulb)
                    continue
                F.append([i + b for i in f])
                pts = [Vector(mb.V[i]) for i in f]
                cen = sum(pts, Vector((0, 0, 0))) / len(pts)
                nrm = (pts[1] - pts[0]).cross(pts[2] - pts[0]).normalized()
                key = (round(cen.x, 3), round(cen.y, 3), round(cen.z, 3))
                twins[key].append(nrm)
                meta.append((name, mb.mats[mi], key))
    for (ax, c, a0, a1, z0, z1) in DOOR_PROXIES:              # two-sided: both windings
        P = (lambda a, z: (a, c, z)) if ax == "x" else (lambda a, z: (c, a, z))
        quad = [P(a0, z0), P(a1, z0), P(a1, z1), P(a0, z1)]
        for q in (quad, quad[::-1]):
            b = len(V)
            V.extend(q)
            F.append([b, b + 1, b + 2, b + 3])
            meta.append(("(door proxy)", "-", None))
    two_sided = {k for k, ns in twins.items() if any(a.dot(b) < -0.99 for a in ns for b in ns)}
    meta = [(m[0], m[1], m[2] in two_sided) for m in meta]
    return BVHTree.FromPolygons([Vector(v) for v in V], F, all_triangles=False, epsilon=0.0), meta


def fridge_fronts(tree, meta):
    """C4E-2 (FR-584): the front (handle side) of every fridge leaf looks into the room, not into its own appliance (the second kitchen
    door hung inside out: the gasket and a buried handle). A ray from the leaf's middle along its front must run free for FRONT_FREE."""
    with open(CONTENT, encoding="utf-8") as f:
        d = json.load(f)
    n = fails = 0
    for e in d["props"] + d["interactables"]:
        if not e.get("kit", "").startswith("Cafe_Fridge_Door"):
            continue
        fx, fy = min(((1, 0), (-1, 0), (0, 1), (0, -1)), key=lambda v: abs((C.bearing_of_local(*v) - e["facing"] + 180.0) % 360.0 - 180.0))
        x, y, z = e["local"]
        up = 1.5 if "Tall" in e["kit"] else 0.3                                                # above the cold table that stands before the left leaf
        o = Vector((x + fy * 0.28 + fx * 0.025, y - fx * 0.28 + fy * 0.025, z + up))        # the leaf runs along the kit's +X
        _, _, idx, dist = tree.ray_cast(o, Vector((fx, fy, 0.0)), FRONT_FREE)
        n += 1
        if idx is not None:
            fails += 1
            print("  FAIL %-20s its front looks into %s after %.2f m" % (e["id"], meta[idx][0], dist))
    print("[faces] fridge fronts: %d leaves, %d inside out" % (n, fails))
    return fails + (n < 3)


TWO_ROOMS = ("cafe_door_staffroom", "cafe_door_back")          # doors one stands before in the dark while the other room has another light


def probe_sight(tree, meta):
    """C4E-6 (FR-585): things that hang on a wall are lit by the light probes of their own room. Unity blends the four probes of the
    tetrahedron round the thing; those behind a wall or a closed door may weigh HIDDEN_TOL at most. A door leaf in two halves (`probeSides`) takes its light so
    far before each face, there the same holds; the doors in TWO_ROOMS have to have such halves (C6B-1, FR-641). A hand at work behind the bar takes no more than that
    from places HAND_FAR away (C6B-2, FR-642)."""
    from scipy.spatial import Delaunay
    import numpy as np
    with open(CONTENT, encoding="utf-8") as f:
        d = json.load(f)
    probes = np.array([(*C.to_local(p[0], p[2]), p[1] - C.FFL) for p in d["lightProbes"]])
    net = Delaunay(probes)
    n = fails = 0
    looks = []                                                 # (name, place, the way it looks)
    along = lambda deg: min(((1, 0), (-1, 0), (0, 1), (0, -1)), key=lambda v: abs((C.bearing_of_local(*v) - deg + 180.0) % 360.0 - 180.0))
    for e in d["interactables"]:
        side = along(e["facing"]) if "facing" in e else None
        if e.get("type") in ("Inspectable", "LightSwitch") and "local" in e and e["local"][2] <= 3.0:
            looks.append((e["id"], e["local"], side))
        elif "probeSides" in e:                                # before the middle of the leaf, on both sides
            (x, y, z), leaf, m, p = e["local"], along(e["facing"] - 90.0), 0.415 if "Plain" in e["kit"] else 0.48, e["probeSides"]
            for k in (1, -1):
                looks.append((e["id"] + (" front" if k > 0 else " back"), (x + leaf[0] * m + k * side[0] * p, y + leaf[1] * m + k * side[1] * p, z + 1.0), (k * side[0], k * side[1])))
        elif e["id"] in TWO_ROOMS:
            fails += 1
            print("  FAIL %-20s one leaf, one light for two rooms: it needs probeSides (C6B-1)" % e["id"])
    looks += [("hand at the bar, y %.1f" % y, (1.25, y, 0.9), None) for y in (2.7, 4.2, 5.7, 7.2, 8.6)]
    for name, q, look in looks:
        q = np.array(q, float) + 1e-4
        s = int(net.find_simplex(q))
        if s < 0:
            if q[1] < C.DEPTH and (look is None or name.startswith("cafe_door")):          # in the yard the town's probes join in
                fails += 1
                print("  FAIL %-20s stands outside the net of the light probes" % name)
            continue
        b = net.transform[s, :3] @ (q - net.transform[s, 3])
        hidden = 0.0
        for w, i in zip((*b, 1.0 - b.sum()), net.simplices[s]):
            if look is None:                                   # a hand has no front: it counts how far away the light was taken
                hidden += w * (np.linalg.norm(probes[i] - q) > HAND_FAR)
                continue
            o = Vector(q) + Vector((look[0] * 0.06, look[1] * 0.06, 0.02))
            v = Vector(probes[i]) - o
            left, way = v.length, v.normalized()
            while left > 0.0:                                  # through furniture, to the first wall
                loc, _, idx, dist = tree.ray_cast(o, way, left)
                if idx is None:
                    break
                if meta[idx][0].startswith(STRUCTURE + ("(door proxy)",)):
                    hidden += w
                    break
                o, left = loc + way * 0.002, left - dist - 0.002
        n += 1
        if hidden > HIDDEN_TOL:
            fails += 1
            print("  FAIL %-20s %2.0f %% of its probe light comes from %s" % (name, hidden * 100.0, "behind a wall" if look else "more than %.1f m away" % HAND_FAR))
    print("[faces] probe light of wall things, two-sided doors and hands: %d tested, %d from the wrong room" % (n, fails))
    return fails


def buried_probes(tree, meta, dirs):
    """FR-608: no light probe inside a piece of furniture. Such a point sees back faces, bakes black and darkens moving things beside it."""
    with open(CONTENT, encoding="utf-8") as f:
        pts = [(*C.to_local(p[0], p[2]), p[1] - C.FFL) for p in json.load(f)["lightProbes"]]
    fails = 0
    for p in pts:
        back = sum(1 for d in dirs for _, nrm, idx, _ in (tree.ray_cast(Vector(p), d, 30.0),) if idx is not None and nrm.dot(d) > 0 and meta[idx][0] != "(door proxy)" and not meta[idx][2])
        if back > BURIED_TOL * len(dirs):
            fails += 1
            print("  FAIL light probe at %.2f, %.2f, %.2f sees back faces in %.0f %% of all directions" % (*p, 100.0 * back / len(dirs)))
    print("[faces] light probes: %d tested, %d inside something" % (len(pts), fails))
    return fails


def wall_clocks(tree, meta):
    """C5D-6 (FR-633): where Unity puts the hands (cafe.json "clocks") there is a round face that looks at the room: paper up to its rim in every direction and
    none beyond it (it was a square card on a round case), the numerals the right way round for somebody who looks at it, and a wall close behind."""
    with open(CONTENT, encoding="utf-8") as f:
        clocks = json.load(f)["clocks"]
    u0, v0, u1, v1 = G.cellr("paper", "clock"); faces = []
    groups = [*G.props().values()]
    for objs in groups:
        for mb in objs.values():
            for f, uv, mi in zip(mb.F, mb.UV, mb.MI):
                if mb.mats[mi] == "IW_Cafe_Paper" and all(u0 - 1e-4 <= u <= u1 + 1e-4 and v0 - 1e-4 <= v <= v1 + 1e-4 for u, v in uv):
                    faces.append(([Vector(mb.V[i]) for i in f], uv))
    fails = 0
    for e in clocks:
        fx, fy = min(((1, 0), (-1, 0), (0, 1), (0, -1)), key=lambda v: abs((C.bearing_of_local(*v) - e["facing"] + 180.0) % 360.0 - 180.0))
        o, n, side = Vector(e["local"]), Vector((fx, fy, 0.0)), Vector((fy, -fx, 0.0))          # side: to the right of the one who looks (the plan is left-handed)
        near = [q for q in faces if (sum(q[0], Vector()) / len(q[0]) - o).length < 0.02]
        why = "" if len(near) == 1 else "%d faces there" % len(near)
        if not why:
            pts, uv = near[0]; rs = [(p - o).length for p in pts]
            if max(rs) - min(rs) > 0.002 or abs(max(rs) - e["face"]) > 0.002:
                why = "not round: %.3f to %.3f m" % (min(rs), max(rs))
            elif max((p - o).dot(side) * (u - (u0 + u1) / 2) for p, (u, _) in zip(pts, uv)) <= 0 or min((p - o).dot(side) * (u - (u0 + u1) / 2) for p, (u, _) in zip(pts, uv)) < -1e-6:
                why = "its picture is mirrored"
            elif min(p.z * v for p, (_, v) in ((q - o, (a, b - (v0 + v1) / 2)) for q, (a, b) in zip(pts, uv))) < -1e-6:
                why = "its picture stands on its head"
        if not why:
            for a in range(0, 360, 45):                                          # beyond the case: the wall, not a corner of the card
                p = o + (side * math.cos(math.radians(a)) + Vector((0, 0, math.sin(math.radians(a))))) * (e["face"] + C.CLOCK_RIM + 0.012)
                _, _, idx, dist = tree.ray_cast(p + n * 0.1, -n, 0.3)
                if idx is None or meta[idx][1] == "IW_Cafe_Paper" or dist < 0.1 + C.CLOCK_FACE * 0.5:
                    why = "something stands out beyond the case at %d degrees" % a
        if why:
            fails += 1
            print("  FAIL %-20s %s" % (e["id"], why))
    if len(faces) != len(clocks):
        fails += 1
        print("  FAIL %d clock faces, hands for %d" % (len(faces), len(clocks)))
    print("[faces] wall clocks: %d with hands, %d wrong" % (len(clocks), fails))
    return fails


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-v", action="store_true", help="list every back-face cluster")
    a = ap.parse_args([x for x in sys.argv[1:] if x != "--"])
    tree, meta = build_tree()
    dirs = fib_dirs(N_RAYS)
    fails = 0
    print("[faces] one-sided check: %d polygons, %d rays per point (review C2-B X1)" % (len(meta), N_RAYS))
    for room, pts in ROOMS.items():
        n = back = esc = 0
        clusters = defaultdict(int)
        for p in pts:
            o = Vector(p)
            for d in dirs:
                n += 1
                loc, nrm, idx, dist = tree.ray_cast(o, d, 60.0)
                if loc is None:
                    esc += 1
                    continue
                if nrm.dot(d) > 1e-6 and meta[idx][0] != "(door proxy)" and not meta[idx][2]:
                    back += 1
                    name, mat, _ = meta[idx]
                    key = (name, mat, round(loc.x * 2) / 2, round(loc.y * 2) / 2, round(loc.z * 2) / 2)
                    clusters[key] += 1
        struct = {k: v for k, v in clusters.items() if k[0].startswith(STRUCTURE) and v >= 3}   # 1-2 grazing rays on an edge: noise
        bad = back > BACK_TOL * n or bool(struct) or (esc > ESC_TOL * n and "(outside)" not in room)
        fails += bad
        print("  %s %-20s rays %5d  back-face %4d (%.2f %%)  escaped %4d (%.1f %%)" % (
            "FAIL" if bad else "ok  ", room, n, back, 100.0 * back / n, esc, 100.0 * esc / n))
        if bad or a.v:
            for k, v in sorted(clusters.items(), key=lambda kv: -kv[1])[:12]:
                print("       %4d rays  %-16s %-24s near (%.1f, %.1f, %.1f)" % (v, k[0], k[1], k[2], k[3], k[4]))
    fails += fridge_fronts(tree, meta) + probe_sight(tree, meta) + buried_probes(tree, meta, fib_dirs(200)) + wall_clocks(tree, meta)
    print("[faces] %s (%d failing rooms)" % ("OK" if fails == 0 else "FAILED", fails))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
