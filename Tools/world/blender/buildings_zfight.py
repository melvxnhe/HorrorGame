"""buildings_zfight.py - coplanar-overlap (z-fighting) finder for the building chunks (owner: buildings; review U1-2 Buildings 1).

    /home/user/bpyvenv/bin/python Tools/world/blender/buildings_zfight.py            # build in memory (no export) and check
    /home/user/bpyvenv/bin/python Tools/world/blender/buildings_zfight.py --fbx      # check the exported Bldg_*.fbx instead
    options: --tol=0.001 (plane distance, m)  --min-area=0.0001 (overlap, m^2)  --all (also hidden pairs)  --json=<path>
             --verts (polygon corners in the json)  --module-dir=<dir> (build with the buildings.py found there)

A pair is two faces (any object, also the same object) whose planes coincide (normals parallel within ~0.6 deg, same facing,
plane offsets within --tol) and whose polygons overlap by more than --min-area. Faces are compared triangle by triangle
(exact convex clipping in the plane), the tri overlaps are summed per polygon pair. A pair is "visible" when at least one
sample point of the overlap can be seen by a camera on its normal (faces turned away from the camera are culled, as in Unity; see
visible()), so overlaps covered by a part standing proud, or facing into a closed building, are not counted. Pairs of the same object and material whose UVs agree at
the sample point are listed apart ("same-uv"): they render the same pixels, so they cannot flicker.
Backdrop chunks (cheap boxes, never seen near) are left out unless --backdrop.
"""
import collections
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402

import bpy  # noqa: E402
import wlib  # noqa: E402


def opt(name, default):
    for a in sys.argv[1:]:
        if a.startswith("--" + name + "="):
            return type(default)(a.split("=", 1)[1])
    return default


TOL = opt("tol", 0.001)
MIN_AREA = opt("min-area", 0.0001)
REACH = opt("reach", 40.0)    # how far the ray looks for an occluder (m)


def gather_objects():
    if "--fbx" in sys.argv:
        wlib.reset_scene()
        out = []
        for fn in sorted(os.listdir(wlib.WORLD_DIR)):
            if not (fn.startswith("Bldg_") and fn.endswith(".fbx")):
                continue
            if "Backdrop" in fn and "--backdrop" not in sys.argv:
                continue
            before = set(bpy.data.objects)
            bpy.ops.import_scene.fbx(filepath=os.path.join(wlib.WORLD_DIR, fn))
            out += [(fn[:-4], o) for o in bpy.data.objects if o not in before and o.type == "MESH"]
        return out
    md = opt("module-dir", "")   # e.g. an older copy of buildings.py, for before / after counts
    if md:
        sys.path.insert(0, md)
    import buildings
    argv = sys.argv
    sys.argv = [argv[0], "--no-tex", "--no-export"]
    try:
        buildings.main()
    finally:
        sys.argv = argv
    bpy.context.view_layer.update()   # matrix_world from the object locations
    # chunk of each object: by the building's chunk; merged / decal objects carry the chunk in their name
    L = wlib.load_layout()
    bch = {b["id"]: buildings.chunk_of(b) for b in L["buildings"]}
    out = []
    for o in bpy.data.objects:
        if o.type != "MESH":
            continue
        base = o.name.split("_detail")[0]
        ch = bch.get(base) or o.name.rsplit("_", 1)[0]
        if "Backdrop" in ch and "--backdrop" not in sys.argv:
            continue
        out.append((ch, o))
    return out


def tri_data(objs):
    """Arrays over all triangles: verts (n,3,3), uv (n,3,2), obj index, poly index, material name index."""
    P, UVs, OI, PI, MI = [], [], [], [], []
    names, mats, matid = [], [], {}
    for k, (ch, o) in enumerate(objs):
        names.append((ch, o.name))
        me = o.data
        me.calc_loop_triangles()
        nv, nt = len(me.vertices), len(me.loop_triangles)
        if nt == 0:
            continue
        co = np.empty(nv * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        mw = np.array(o.matrix_world)
        co = co @ mw[:3, :3].T + mw[:3, 3]
        tv = np.empty(nt * 3, dtype=np.int64); me.loop_triangles.foreach_get("vertices", tv)
        tl = np.empty(nt * 3, dtype=np.int64); me.loop_triangles.foreach_get("loops", tl)
        tp = np.empty(nt, dtype=np.int64); me.loop_triangles.foreach_get("polygon_index", tp)
        tm = np.empty(nt, dtype=np.int64); me.loop_triangles.foreach_get("material_index", tm)
        uvl = np.zeros(len(me.loops) * 2)
        if me.uv_layers:
            me.uv_layers[0].data.foreach_get("uv", uvl)
        uvl = uvl.reshape(-1, 2)
        lm = []
        for m in me.materials:
            nm = m.name.split(".")[0] if m else "?"
            if nm not in matid:
                matid[nm] = len(mats); mats.append(nm)
            lm.append(matid[nm])
        lm = np.array(lm or [0])
        P.append(co[tv.reshape(-1, 3)]); UVs.append(uvl[tl.reshape(-1, 3)])
        OI.append(np.full(nt, k)); PI.append(tp); MI.append(lm[np.minimum(tm, len(lm) - 1)])
    return (np.concatenate(P), np.concatenate(UVs), np.concatenate(OI), np.concatenate(PI), np.concatenate(MI), names, mats)


def clip(subj, clipper):
    """Sutherland-Hodgman: convex polygon subj clipped by convex CCW polygon clipper (2D lists)."""
    out = subj
    n = len(clipper)
    for i in range(n):
        if not out:
            break
        ax, ay = clipper[i]; bx, by = clipper[(i + 1) % n]
        inp, out = out, []
        m = len(inp)
        for j in range(m):
            px, py = inp[j]; qx, qy = inp[(j + 1) % m]
            sp = (bx - ax) * (py - ay) - (by - ay) * (px - ax)
            sq = (bx - ax) * (qy - ay) - (by - ay) * (qx - ax)
            if sp >= 0:
                out.append((px, py))
            if (sp >= 0) != (sq >= 0):
                t = sp / (sp - sq)
                out.append((px + (qx - px) * t, py + (qy - py) * t))
    return out


def area2(poly):
    s = 0.0
    for i in range(len(poly)):
        x0, y0 = poly[i]; x1, y1 = poly[(i + 1) % len(poly)]
        s += x0 * y1 - x1 * y0
    return s / 2


def main():
    objs = gather_objects()
    P, UV, OI, PI, MI, names, mats = tri_data(objs)
    e1, e2 = P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]
    N = np.cross(e1, e2)
    A = np.linalg.norm(N, axis=1)
    keep = A > 2e-6                     # tri area > 1 mm^2
    idx_all = np.nonzero(keep)[0]
    N = N / np.maximum(A, 1e-12)[:, None]
    D = np.einsum("ij,ij->i", N, P[:, 0])
    wlib.log(f"zfight: {len(objs)} objects, {len(P)} triangles, tol {TOL * 1000:.1f} mm, min area {MIN_AREA * 1e4:.1f} cm2")
    kn = np.round(N * 60).astype(np.int64)
    kd = np.floor(D / TOL).astype(np.int64)
    buckets = collections.defaultdict(list)
    for i in idx_all:
        buckets[(kn[i, 0], kn[i, 1], kn[i, 2], kd[i])].append(i)
    import mathutils
    from mathutils.bvhtree import BVHTree
    verts = P.reshape(-1, 3)
    bvh = BVHTree.FromPolygons([tuple(v) for v in verts], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(P))],
                               all_triangles=True, epsilon=0.0)

    base_of = [nm[1].split("_detail")[0] for nm in names]
    tri_obj = OI

    def visible(pt, n, own):
        """Seen by a camera on the normal (back faces culled, as Unity does): walk the ray out from 1.5 mm above the plane; faces
        turned away from the camera are passed through. The point is hidden when a face turned towards the camera (normal . n > 0)
        lies within 0.5 m (no room for a camera), or anywhere up to REACH m on the same building (the point faces into a closed
        building, e.g. the back of a sill inside a wall opening). Points under the ground (z < -3 mm) are hidden by the terrain."""
        if pt[2] < -0.003:
            return False
        nv = mathutils.Vector(n); o = mathutils.Vector(pt) + nv * 0.0015
        went = 0.0
        while went < REACH:
            loc, nor, ti, dist = bvh.ray_cast(o, nv, REACH - went)
            if loc is None:
                return True
            went += dist
            if nor.dot(nv) > 0:
                return not (went < 0.5 or base_of[tri_obj[ti]] == own)
            o = loc + nv * 1e-4
            went += 1e-4
        return True

    pair_area = collections.defaultdict(float)
    pair_pt = {}
    for key, lst in buckets.items():
        cand = lst + buckets.get(key[:3] + (key[3] + 1,), [])
        if len(cand) < 2:
            continue
        n0 = N[lst[0]]
        a = np.array([1.0, 0, 0]) if abs(n0[0]) < 0.9 else np.array([0, 1.0, 0])
        u = np.cross(n0, a); u /= np.linalg.norm(u); v = np.cross(n0, u)
        Q = {i: [(float(P[i, k] @ u), float(P[i, k] @ v)) for k in range(3)] for i in cand}
        for i in cand:   # CCW in (u, v) for the clipper
            if area2(Q[i]) < 0:
                Q[i] = Q[i][::-1]
        BB = {i: (min(p[0] for p in Q[i]), max(p[0] for p in Q[i]), min(p[1] for p in Q[i]), max(p[1] for p in Q[i]))
              for i in cand}
        own = set(lst)
        order = sorted(cand, key=lambda i: BB[i][0])
        active = []
        for i in order:
            bi = BB[i]
            active = [j for j in active if BB[j][1] > bi[0]]
            for j in active:
                if i not in own and j not in own:
                    continue
                bj = BB[j]
                if bj[3] <= bi[2] or bi[3] <= bj[2]:
                    continue
                if OI[i] == OI[j] and PI[i] == PI[j]:
                    continue
                if float(N[i] @ N[j]) < 0.99995:
                    continue
                big, sml = (i, j) if A[i] >= A[j] else (j, i)   # distance of the small tri's corners to the big tri's plane
                if float(np.max(np.abs(P[sml] @ N[big] - D[big]))) > TOL:   # (normals of tiny tris are imprecise)
                    continue
                poly = clip(Q[i], Q[j])
                if len(poly) < 3:
                    continue
                ar = abs(area2(poly))
                if ar < 1e-6:
                    continue
                k = (min((OI[i], PI[i]), (OI[j], PI[j])), max((OI[i], PI[i]), (OI[j], PI[j])))
                pair_area[k] += ar
                cx = sum(p[0] for p in poly) / len(poly); cy = sum(p[1] for p in poly) / len(poly)
                prev = pair_pt.get(k)
                if prev is None or ar > prev[0]:
                    pair_pt[k] = (ar, i, j, [(cx, cy)] + [(cx + 0.7 * (p[0] - cx), cy + 0.7 * (p[1] - cy)) for p in poly],
                                  u, v, float(D[i]))
            active.append(i)
    rows = []
    for k, ar in pair_area.items():
        if ar < MIN_AREA:
            continue
        _a, i, j, pts, u, v, d = pair_pt[k]
        (oa, pa), (ob, pb) = k
        n = N[i]
        vis = False
        if n[2] < -0.5 and d * n[2] < 0.01 and abs(n[2]) > 0.99:
            pts = []                # facing down at or below ground level (z < 1 cm): under the terrain
        for (x, y) in pts:
            w = u * x + v * y + n * d
            if visible(tuple(w), tuple(n), base_of[oa]):
                vis = True; break
        same_uv = False
        if MI[i] == MI[j] and pts:
            # barycentric UV of the centroid in both tris
            x, y = pts[0]
            w = u * x + v * y + n * d

            def uv_at(t):
                p0, p1, p2 = P[t]
                m = np.array([p1 - p0, p2 - p0]).T
                s, _r, _k, _sv = np.linalg.lstsq(m, w - p0, rcond=None)
                return UV[t][0] + s[0] * (UV[t][1] - UV[t][0]) + s[1] * (UV[t][2] - UV[t][0])
            same_uv = bool(np.allclose(uv_at(i), uv_at(j), atol=2e-3))
        c0 = pair_pt[k][3][0]
        c = u * c0[0] + v * c0[1] + n * d
        ia, ib = (i, j) if (OI[i], PI[i]) == (oa, pa) else (j, i)
        rows.append({"a": names[oa][1], "b": names[ob][1], "chunk": names[oa][0], "mat_a": mats[MI[ia]], "mat_b": mats[MI[ib]],
                     "area_cm2": round(ar * 1e4, 1), "visible": vis,
                     "same_uv": same_uv, "at": [round(float(x), 2) for x in c], "n": [round(float(x), 2) for x in n]})
        if "--verts" in sys.argv:
            for key_, (oo, pp) in (("va", (oa, pa)), ("vb", (ob, pb))):
                ob_ = objs[oo][1]
                mw = ob_.matrix_world
                rows[-1][key_] = [[round(c_, 3) for c_ in (mw @ ob_.data.vertices[vi].co)]
                                  for vi in ob_.data.polygons[pp].vertices]
    vis_rows = [r for r in rows if r["visible"] and not r["same_uv"]]
    wlib.log(f"zfight: {len(rows)} coplanar polygon pairs > {MIN_AREA * 1e4:.1f} cm2; visible {sum(r['visible'] for r in rows)}"
             f" (same-uv {sum(r['visible'] and r['same_uv'] for r in rows)}); VISIBLE FLICKER PAIRS {len(vis_rows)}")
    cat = collections.Counter()
    ex = {}
    for r in (rows if "--all" in sys.argv else vis_rows):
        kk = (r["chunk"], *sorted([r["mat_a"], r["mat_b"]]), "same-obj" if r["a"] == r["b"] else "cross-obj")
        cat[kk] += 1
        ex.setdefault(kk, r)
    for kk, c in cat.most_common(60):
        r = ex[kk]
        print(f"ZF {c:5d}  {kk[0]:18s} {kk[1]} | {kk[2]}  ({kk[3]})  e.g. {r['a']} / {r['b']} at {r['at']} n {r['n']}"
              f" {r['area_cm2']} cm2")
    by_ch = collections.Counter(r["chunk"] for r in vis_rows)
    print("per chunk:", dict(sorted(by_ch.items())))
    jp = opt("json", "")
    if jp:
        with open(jp, "w") as f:
            json.dump(rows, f, indent=0)


if __name__ == "__main__":
    main()
