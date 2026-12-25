"""bldg/far.py - what of a house nobody sees (P12: cost). Two things, for every house and every module, without a word from them:

unseen()   Faces of its small parts that no eye can see: backs of pipes and boxes towards the wall, undersides near the ground, tops above the eye, what lies inside walls, frames and other
           pieces. Tested with rays from the face to eyes 0.7 to 25 m away on all sides, 1.6 and 1.0 m above the ground, near a LOOKOUT also from its height, and for faces wider than
           50 mm from 9 m up (the station). Neighbours do not count: a side towards the next house stays. A face that looks at the sun of the day stays when it is wider than 35 mm (its shadow). Large faces of the house
           itself stay (collider, light bake).
fine()     Pieces one stops seeing first: under 30 mm thick or under 150 mm long all round = half a pixel, 3 pixels at FINE_END (1080 rows, 60 degrees: 1 pixel = 1.07 mm per metre). They
           are the object `<id>_detail_fine`, which ends at FINE_END (IwWorldBuilder.Far.cs; without that rule it is simply drawn like `<id>_detail`). Whole pieces only (faces that share
           corners), so a piece has its light, wear and round shading from one object. What lights, moves or carries a picture stays (KEEPS).

The mesh is made whole and dressed whole (shade.dress looks at neighbouring faces for bright edges and round corners), then objects() takes the faces it needs out of it: what stays looks as before.
"""
import math

import numpy as np

from . import shade
from .core import CTX, MATERIALS

FINE_END = 40.0                 # metres from the nearest corner of the object (the middle: half its diagonal more); the number in IwWorldBuilder.Far.cs
NEAR = 1.2                      # metres: what covers a face stands this near; a face that something farther away hides counts as seen (short rays are ten times as fast)
THIN, TINY = 0.030, 0.150       # metres: thickness of a rod, length of a crumb
KEEPS = ("Cloth", "Lamp", "Light", "Sign", "Glass", "Window", "Lit")        # by the name of the material: C# finds these pieces in "<id>_detail"
SUN = (245.0, 42.0)             # azimuth it comes from, elevation: the day of IwWorldConfig.cs
EYES = [(r, z, a) for r, z, k in ((2.0, 1.6, 12), (6.0, 1.6, 12), (0.7, 1.6, 12), (25.0, 1.6, 16), (1.2, 1.0, 12), (3.5, 1.6, 12), (0.7, 1.0, 8)) for a in np.arange(k) * 2 * math.pi / k + r]
# and along the walls, where one looks up into the gap between a gutter or a pipe and the wall
EYES += [(r, 1.6, math.radians(k * 90 + o)) for r in (3.0, 8.0, 1.2) for k in range(4) for o in (1.5, -1.5, 4, -4, 9, -9, 16, -16)]
HIGH = [(30.0, 9.0, a) for a in np.arange(12) * math.pi / 6]
# places where the player stands higher: (x, z), height of the eye, metres round it: the roofs' corridor of b_mlse_03 (outside stairs), the mound
LOOKOUTS = (((21.65, 49.49), 7.4, 50.0), ((12.0, 80.0), 6.6, 75.0))
STATS = {"faces nobody sees": 0, "fine pieces": 0}


def _width(q):
    """Mean width of every face: area / longest side."""
    l = np.linalg.norm(q.v[q.after] - q.v, axis=1); L = np.maximum.reduceat(l, q.first); return q.area / np.maximum(L, 1e-6), L


def unseen(b, mb, det, kit):
    """Sets mb.gone and det.gone: True for each face that nobody sees. In the frame of the building, after everything is in the meshes."""
    meshes = [m for m in (mb, det) if m is not None and m.F]
    if shade.lib() is None or not meshes:
        return
    tris = [np.array([[(-60, -60, -0.004), (60, -60, -0.004), (60, 60, -0.004)], [(-60, -60, -0.004), (60, 60, -0.004), (-60, 60, -0.004)]])]; qs = [shade.Faces(m) for m in meshes]
    for m, q in zip([*meshes, *([kit] if kit is not None and kit.F else [])], [*qs, *([shade.Faces(kit)] if kit is not None and kit.F else [])]):
        solid = np.array([shade._solid(MATERIALS[n]) for n in m.mats], bool)[q.mi]
        for k in range(1, int(q.count.max()) - 1):
            f = q.first[solid & (q.count > k + 1)]; tris.append(np.stack([q.v[f], q.v[f + k], q.v[f + k + 1]], 1))
    a, e = math.radians(SUN[0]), math.radians(SUN[1]); w = (math.sin(a) * math.cos(e), math.cos(a) * math.cos(e)); c, s = math.cos(CTX.xf[0]), math.sin(CTX.xf[0]); sun = np.array([w[0] * c + w[1] * s, -w[0] * s + w[1] * c, math.sin(e)])
    here = [(math.dist(b["center"], p), z) for p, z, reach in LOOKOUTS if math.dist(b["center"], p) < reach]
    eyes = EYES + [(r, z, t) for d, z in here for r in ((0.7, 2.0) if d < 12 else ()) + (6.0, 15.0, 30.0) for t in np.arange(12) * math.pi / 6 + r]
    R = shade.Rays(np.concatenate(tris))
    for m, q in zip(meshes, qs):
        W, L = _width(q); test = (q.area > 1e-9) & ~((q.n @ sun > 0.05) & (W > 0.035)) & ~np.array([any(x in n for x in KEEPS) for n in m.mats])[q.mi]
        if m is mb:
            test &= (q.area < 0.3) | (W < 0.25)
        i = np.nonzero(test)[0]; seen = np.zeros(len(i), bool)
        if not len(i):
            continue
        # places on the face: its middle and its corners a little inwards (a sliver along one side of a long face is enough to leave a line of sky; pieces under 0.12 m: the middle alone), and on long ones the same at a sixth and a half of the length
        f = np.arange(len(i)); no = np.full(len(q.n), -1); no[i] = f; c = np.nonzero((no[q.face] >= 0) & (L[q.face] > 0.12))[0]; g = q.face[c]; w = np.where(L[g] > 0.3, np.minimum(0.012 / np.maximum(W[g], 1e-6), 0.12), 0.4)[:, None]; P = [q.mid[i], q.v[c] + (q.mid[g] - q.v[c]) * w]; F = [f, no[g]]
        l = L[g] > 0.5; e = q.v[q.after[c]] - q.v[c]; l &= np.linalg.norm(e, axis=1) > 0.4 * L[g]
        for x in (0.17, 0.5, 0.83):
            a = q.v[c[l]] + e[l] * x; P.append(a + (q.mid[g[l]] - q.v[c[l]] - e[l] * 0.5) * w[l]); F.append(no[g[l]])
        f = np.concatenate(F); N = q.n[i][f]; P = np.concatenate(P) + N * 0.003; wide = W[i][f] > 0.05
        def look(E, who):                                    # several eyes in one call: starting threads costs more than the rays
            E = np.array(E); E = np.stack([E[:, 0] * np.cos(E[:, 2]), E[:, 0] * np.sin(E[:, 2]), E[:, 1]], 1); j = np.nonzero(~seen[f] & who)[0]; j, k = np.repeat(j, len(E)), np.tile(np.arange(len(E)), len(j))
            eye = np.concatenate([P[j, :2] + E[k, :2], E[k, 2:]], 1); d = eye - P[j]; dist = np.linalg.norm(d, axis=1); d /= dist[:, None]; ok = np.einsum("ij,ij->i", d, N[j]) > 0.02; j, d, far = j[ok], d[ok], np.minimum(dist[ok] * 0.999, NEAR)
            if len(j):
                R.threads = 1 if len(j) < 4000 else 2; seen[f[j[R.hit(P[j], d, far) >= far * 0.999]]] = True
        for a in range(0, 24, 4):
            look(eyes[a:a + 4], True)
        for a in range(24, len(eyes), 24):
            look(eyes[a:a + 24], True)
        look(HIGH, wide)
        gone = np.zeros(len(m.F), bool); gone[i] = ~seen; m.gone = gone; STATS["faces nobody sees"] += int(gone.sum())
    R.close()


def fine(mb):
    """True for every face of a fine piece."""
    q = shade.Faces(mb); g = shade.pieces(q, q.weld()); n = int(g.max()) + 1; lo, hi = np.full((n, 3), 1e9), np.full((n, 3), -1e9); k = g[q.face]; np.minimum.at(lo, k, q.v); np.maximum.at(hi, k, q.v); size = np.linalg.norm(hi - lo, axis=1)
    thick = np.bincount(g, q.area, n) * np.where(np.bincount(g, minlength=n) == 1, 2, 1) / (np.pi * np.maximum(size, 1e-4))              # of a rod with this surface and length; a single card counts with both sides
    keep = np.bincount(g, np.array([any(w in m for w in KEEPS) for m in mb.mats])[q.mi], n) > 0; m = ((thick < THIN) | (size < TINY)) & ~keep; STATS["fine pieces"] += int(m.sum()); return m[g]


def take(ob, faces, name, collection):
    """An object with these faces of `ob` (bool per face): all layers as they are."""
    import bpy
    me = ob.data; n = len(me.polygons); start, count = np.empty(n, np.int32), np.empty(n, np.int32); me.polygons.foreach_get("loop_start", start); me.polygons.foreach_get("loop_total", count); mi = np.empty(n, np.int32); me.polygons.foreach_get("material_index", mi)
    corner = faces[np.repeat(np.arange(n), count)]; v = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", v); co = np.empty(3 * len(me.vertices), "f"); me.vertices.foreach_get("co", co); used, ix = np.unique(v[corner], return_inverse=True)
    cnt = count[faces]; at = np.concatenate([[0], np.cumsum(cnt)[:-1]]) if len(cnt) else np.zeros(0, int); ix = ix.reshape(-1).tolist(); out = bpy.data.meshes.new(name); out.from_pydata(co.reshape(-1, 3)[used].tolist(), [], [tuple(ix[a:a + c]) for a, c in zip(at.tolist(), cnt.tolist())])
    for u in me.uv_layers:
        x = np.empty(2 * len(corner), "f"); u.data.foreach_get("uv", x); out.uv_layers.new(name=u.name).data.foreach_set("uv", x.reshape(-1, 2)[corner].ravel())
    for c in me.color_attributes:
        x = np.empty(4 * len(corner), "f"); c.data.foreach_get("color_srgb", x); out.color_attributes.new(c.name, c.data_type, c.domain).data.foreach_set("color_srgb", x.reshape(-1, 4)[corner].ravel())
    if "custom_normal" in me.attributes:
        x = np.empty(3 * len(corner), "f"); me.attributes["custom_normal"].data.foreach_get("vector", x); out.attributes.new("custom_normal", "FLOAT_VECTOR", "CORNER").data.foreach_set("vector", x.reshape(-1, 3)[corner].ravel())
    slots, new = np.unique(mi[faces], return_inverse=True)
    for k in slots.tolist():
        out.materials.append(me.materials[k])
    out.polygons.foreach_set("material_index", new.reshape(-1).astype(np.int32)); out.update(); o = bpy.data.objects.new(name, out); o.location = ob.location; collection.objects.link(o); return o


def objects(mb, gone, name, at, collection, split=False):
    """The objects of a mesh: `name`, and with split `name`_fine. gone: faces to leave out or None."""
    gone = np.zeros(len(mb.F), bool) if gone is None or len(gone) != len(mb.F) else gone; f = fine(mb) if split else np.zeros(len(mb.F), bool); parts = [(name, ~gone & ~f), (name + "_fine", ~gone & f)]; ob = mb.to_object(name, location=at, collection=collection)
    if parts[0][1].all():
        return [ob]
    import bpy
    assert len(ob.data.polygons) == len(mb.F), name; ob.name = name + "_whole"; ob.data.name = ob.name; out = [take(ob, m, n, collection) for n, m in parts if m.any()]; me = ob.data; bpy.data.objects.remove(ob, do_unlink=True); bpy.data.meshes.remove(me); return out
