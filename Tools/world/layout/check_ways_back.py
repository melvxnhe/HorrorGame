#!/usr/bin/env python3
"""check_ways_back.py - wherever the player can walk or drop to, he can walk back (owner: layout; review round 4, R4F-1).

There is no jump in the game: who drops from a roof into a yard with a closed front stands there for good, and the autosave with him. This check walks the town like the
player's CharacterController (radius 0.30 m, step 0.30 m, slope 45 degrees, falls of any depth) over the chunk meshes that get a collider, the boxes of the props and the
boundaries of the layout (ways_back.c, compiled here with gcc):
  1. the whole town on a 10 cm grid from the first point of the walk route: gives the starts for the second pass;
  2. windows of 100 m, 20 m overlap, on a 5 cm grid: every place that can be reached must have a way back. A closed place of --area m2 or more is a FAIL
     (smaller ones are tips of steep banks). A place whose way back leaves one window is settled by the window beside it;
  3. the outside stairs in STAIRS still lead to their top corridor and back (the boundary bnd_roofs_mlse stands beside one of them).
  /home/user/bpyvenv/bin/python Tools/world/layout/check_ways_back.py [--at 28 58] [--jobs 3] [--art DIR] [--layout X.json] [--without bnd_roofs_mlse] [--radius 0.38]
  --radius: 0.30 is the capsule alone, which gets into the most places. Unity keeps the skin of the CharacterController (0.08 m by default, the game does not set it)
  free as well, so 0.38 is the body that has to get out again; on the town of review round 5 both give the same places apart from strips on the banks of the mound.
  --at x z = one window round a point and no first pass (1 to 2 min). The whole town: about 6 min with 3 jobs, 0.5 GB each. python3 with numpy is enough.
"""
import argparse
import concurrent.futures
import glob
import json
import math
import os
import re
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "Tools", "world", "blender"))
import fbx_diff  # noqa: E402  (reads binary FBX without Blender)

WORLD = os.path.join(REPO, "Assets", "Iwatsuki", "Art", "World")
LAYOUT = os.path.join(REPO, "Assets", "Iwatsuki", "Layout", "iwatsuki_layout.json")
COLLIDERS = os.path.join(REPO, "Assets", "Iwatsuki", "Art", "Kit", "Prop_Colliders.json")
CONFIG = os.path.join(REPO, "Assets", "Iwatsuki", "Editor", "IwWorldConfig.cs")
RADIUS, FINE, COARSE = 0.30, 0.05, 0.10
BODY = [RADIUS]                      # --radius
SIZE, STEP = 100.0, 80.0
STAIRS = {"b_mlse_03": 5.8}          # building -> height of the corridor that its outside stairs must still reach
FACES = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]


def no_collider():
    """IwWorldConfig.NoColliderTokens: meshes and chunks with one of these in the name get no collider."""
    with open(CONFIG, encoding="utf-8") as f:
        return re.findall(r'"([a-z]+)"', re.search(r"NoColliderTokens\s*=\s*\{([^}]*)\}", f.read()).group(1))


def mesh_tris(art):
    skip, out = no_collider(), []
    for f in sorted(glob.glob(os.path.join(art, "*.fbx"))):
        if any(t in os.path.basename(f)[:-4].lower() for t in skip):
            continue
        for m in fbx_diff.meshes(f):
            if any(t in m["name"].lower() for t in skip):
                continue
            p, s, n = m["loop"][:, :3].astype("f4"), m["start"], m["stop"] - m["start"]
            for j in range(1, int(n.max()) - 1 if len(n) else 0):
                k = s[n > j + 1]
                out.append(np.stack([p[k], p[k + j], p[k + j + 1]], 1))
    return np.concatenate(out)[..., [0, 2, 1]]                      # Blender x y z -> layout x, height, z


def box_tris(L, without=()):
    """Boxes of the props (Prop_Colliders.json; the kit's variants like the scene builder) and of the boundaries (0.3 m thick, 1.8 m or higher)."""
    with open(COLLIDERS, encoding="utf-8") as f:
        C = json.load(f)["colliders"]
    out = []

    def box(c, size, yaw, o):
        a = math.radians(yaw)
        P = []
        for i in range(8):
            x, y, z = (c[k] + size[k] / 2 * (1 if i >> k & 1 else -1) for k in range(3))
            P.append((o[0] + x * math.cos(a) + z * math.sin(a), o[1] + y, o[2] - x * math.sin(a) + z * math.cos(a)))
        for q in FACES:
            out.extend(((P[q[0]], P[q[1]], P[q[2]]), (P[q[0]], P[q[2]], P[q[3]])))
    for p in L["props"]:
        c = C.get(p["kit"])
        if p["kit"] not in C:
            v = sorted(k for k in C if k.startswith(p["kit"] + "_"))
            c = C[v[abs(p.get("variant", 0)) % len(v)]] if v else None
        if c:
            box(c["center"], c["size"], p["facing"] + 180, p["pos"])
    for b in L["boundaries"]:
        h = max(b["height"], 1.8)
        for (x1, z1), (x2, z2) in zip(b["polyline"][:-1], b["polyline"][1:]) if b["id"] not in without else ():
            n = math.hypot(x2 - x1, z2 - z1)
            if n > 0.05:
                box((0, 0, 0), (0.3, h, n + 0.3), math.degrees(math.atan2(x2 - x1, z2 - z1)), ((x1 + x2) / 2, h / 2, (z1 + z2) / 2))
    return np.array(out, "f4")


def walk(exe, tris, x0, z0, w, h, cell, starts, name):
    """Runs one grid; (n, 4) array x, z, height, way back, or None when no start stands free in it."""
    out = name + ".f32"
    args = [exe, tris, x0, z0, int(round(w / cell)), int(round(h / cell)), cell, BODY[0], out] + ["%.3f" % v for s in starts for v in s]
    r = subprocess.run([str(a) for a in args], capture_output=True, text=True)
    if r.returncode == 3:
        return None
    if r.returncode:
        raise RuntimeError("ways_back: exit %d %s" % (r.returncode, r.stderr))
    a = np.fromfile(out, "f4").reshape(-1, 4)
    os.remove(out)
    return a


def cells(a):
    return np.rint((a[:, :2].astype("f8") + 1000) / FINE - 0.5).astype(np.int64)                # the grids start on whole metres: cell centres at half cells


def keys(a, tol=0.25):
    """Place = 5 cm cell and height step; the heights beside it count too, so that rounding never splits a place."""
    c = cells(a)
    return (c[:, 0] * 1000000 + c[:, 1]) * 1000 + np.floor((a[:, 2] + 2) / tol).astype(np.int64)


def clusters(p):
    """Neighbouring closed places joined: [(area m2, places)], largest first."""
    ij = cells(p)
    at = {}
    for n, (i, j) in enumerate(ij):
        at.setdefault((i, j), []).append(n)
    left, out = set(range(len(p))), []
    while left:
        todo, m = [left.pop()], []
        while todo:
            k = todo.pop(); m.append(k)
            for di in (-1, 0, 1):
                for dj in (-1, 0, 1):
                    for o in at.get((ij[k][0] + di, ij[k][1] + dj), ()):
                        if o in left and abs(p[o, 2] - p[k, 2]) < 0.5:
                            left.discard(o); todo.append(o)
        out.append((len({tuple(ij[k]) for k in m}) * FINE ** 2, p[m]))
    return sorted(out, key=lambda c: -c[0])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--layout", default=LAYOUT); ap.add_argument("--art", default=WORLD)
    ap.add_argument("--at", nargs=2, type=float); ap.add_argument("--without", action="append", default=[])
    ap.add_argument("--jobs", type=int, default=3); ap.add_argument("--area", type=float, default=0.5)
    ap.add_argument("--radius", type=float, default=RADIUS)
    a = ap.parse_args(); BODY[0] = a.radius
    with open(a.layout, encoding="utf-8") as f:
        L = json.load(f)
    route = [(p[0], p[1], 0.4) for r in (L["walk_route"], L["walk_route_2"]) for p in r]
    with tempfile.TemporaryDirectory(prefix="ways_back_") as tmp:
        exe, tris = os.path.join(tmp, "ways_back"), os.path.join(tmp, "tris.f32")
        subprocess.run(["gcc", "-O2", "-o", exe, os.path.join(HERE, "ways_back.c"), "-lm"], check=True)
        T = np.concatenate([mesh_tris(a.art), box_tris(L, a.without)]).astype("f4")
        print("%d triangles with a collider" % len(T), flush=True)
        T.tofile(tris)
        if a.at:
            win, starts = [(round(a.at[0]) - SIZE / 2, round(a.at[1]) - SIZE / 2)], route
        else:
            c = np.array([p for b in L["boundaries"] if b["id"] == "bnd_core" for p in b["polyline"]] + [r[:2] for r in route], float)
            lo, hi = np.floor(c.min(0)) - 5, np.ceil(c.max(0)) + 5
            g = walk(exe, tris, lo[0], lo[1], hi[0] - lo[0], hi[1] - lo[1], COARSE, route[:1], os.path.join(tmp, "town"))
            g = g[g[:, 3] > 0]
            _, one = np.unique(np.floor(g[:, :2] / 4.0).astype(int), axis=0, return_index=True)
            starts = [tuple(p[:3]) for p in g[one]]
            print("whole town on 10 cm: %.0f m2 with a way back, %d starts" % (len(g) * COARSE ** 2, len(starts)), flush=True)
            win = [(x, z) for x in np.arange(lo[0], hi[0] - (SIZE - STEP), STEP) for z in np.arange(lo[1], hi[1] - (SIZE - STEP), STEP)]

        def one_window(w):
            near = [s for s in starts if w[0] < s[0] < w[0] + SIZE and w[1] < s[1] < w[1] + SIZE]
            return walk(exe, tris, w[0], w[1], SIZE, SIZE, FINE, near, os.path.join(tmp, "w%d_%d" % w)) if near else None
        with concurrent.futures.ThreadPoolExecutor(a.jobs) as ex:
            got = [(w, r) for w, r in zip(win, ex.map(one_window, win)) if r is not None]
        good = np.unique(np.concatenate([keys(r[r[:, 3] > 0]) for _, r in got]))
        closed = np.concatenate([r[r[:, 3] == 0] for _, r in got])
        k = keys(closed)
        closed = closed[~(np.isin(k, good) | np.isin(k - 1, good) | np.isin(k + 1, good))]
        closed = closed[np.unique(keys(closed), return_index=True)[1]]
        if a.at:                                                    # one window: what touches its edge may have its way back outside
            closed = closed[(np.abs(closed[:, :2] - np.array(a.at)) < SIZE / 2 - 10).all(1)]
        bad = 0
        found = clusters(closed) if len(closed) else []
        for area, p in found:
            if area < a.area:
                break
            bad += 1
            print("FAIL no way back: %.1f m2 at x %.1f..%.1f z %.1f..%.1f, height %.2f..%.2f" % (area, p[:, 0].min(), p[:, 0].max(), p[:, 1].min(), p[:, 1].max(), p[:, 2].min(), p[:, 2].max()))
        rest = [c for c in found if c[0] < a.area]
        for b in L["buildings"]:
            if b["type"] != "E" or b.get("zone") != "core":
                continue
            t = math.radians(b["facing"]); top = None
            for _, r in got:
                d = r[r[:, 3] > 0][:, :3] - np.array([b["center"][0], b["center"][1], 0.0], "f4")
                u, v = d[:, 0] * math.cos(t) - d[:, 1] * math.sin(t), d[:, 0] * math.sin(t) + d[:, 1] * math.cos(t)
                on = d[(np.abs(u) < b["size"][0] / 2 + 0.3) & (np.abs(v) < b["size"][1] / 2 + 0.3)]
                top = max(top or -1.0, float(on[:, 2].max())) if len(on) else top
            need = STAIRS.get(b["id"])
            if top is None or (need is None and top < 1.0):
                continue
            ok = need is None or need - 0.1 <= top <= need + 0.4
            bad += not ok
            print("%s outside stairs of %s: %.2f m up and back%s" % ("ok  " if ok else "FAIL", b["id"], top, "" if need is None else " (corridor at %.2f)" % need))
        print("%s check_ways_back: body %.2f m, %d windows, %d closed places of %.1f m2 or more, %d smaller (largest %.2f m2)" %
              ("FAIL" if bad else "PASS", a.radius, len(got), sum(c[0] >= a.area for c in found), a.area, len(rest), rest[0][0] if rest else 0.0))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
