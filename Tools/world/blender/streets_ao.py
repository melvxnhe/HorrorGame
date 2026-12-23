"""streets_ao.py - vertex colours of the street kit for the shader Iwatsuki/Prop (graphics loop round 2, P4; DECISIONS FR-322).

R = how open a corner of a face is: 24 rays over the half sphere, up to 0.35 m, against the piece itself (not the ground: the shader darkens the foot by
height). Kit pieces are lit by probes, one colour from every side; with this a gap, an underside or the back of a pocket is darker than the front.
G = 1 - edge: chamfers (strips under 14 mm beside a face over 40 mm) are where paint wears through first.
"""
import math

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

REACH, RAYS = 0.35, 24


def _dirs(n):
    """Cosine-weighted directions round +Z (golden angle, always the same)."""
    out = []
    for i in range(n):
        u, t = (i + 0.5) / n, i * 2.399963
        r = math.sqrt(u)
        out.append((r * math.cos(t), r * math.sin(t), math.sqrt(1 - u)))
    return out


DIRS = _dirs(RAYS)


def bake(ob):
    me = ob.data
    n = len(me.loops)
    if n == 0 or me.color_attributes.get("Col") is not None:
        return
    vs = [v.co.copy() for v in me.vertices]
    skip = {i for i, m in enumerate(me.materials) if m and m.name.split(".")[0] == "IW_Contact_Shadow"}
    polys = [tuple(p.vertices) for p in me.polygons if p.material_index not in skip]
    if not polys:
        return
    tree = BVHTree.FromPolygons(vs, polys)
    width, by_edge = {}, {}
    key = lambda v: (round(v.x * 5000), round(v.y * 5000), round(v.z * 5000))  # noqa: E731
    for p in me.polygons:
        k = [key(vs[i]) for i in p.vertices]
        per = sum((vs[a] - vs[b]).length for a, b in zip(p.vertices, list(p.vertices)[1:] + [p.vertices[0]]))
        # width of the strip: twice the area through the longest side for triangles, close to the short side for quads
        longest = max((vs[a] - vs[b]).length for a, b in zip(p.vertices, list(p.vertices)[1:] + [p.vertices[0]]))
        width[p.index] = (2 if len(k) == 3 else 1) * p.area / max(longest, 1e-6) if per > 0 else 0
        for a, b in zip(k, k[1:] + k[:1]):
            by_edge.setdefault((a, b) if a < b else (b, a), []).append(p.index)
    big = {}
    for f in by_edge.values():
        m = max(width[i] for i in f)
        for i in f:
            big[i] = max(big.get(i, 0), m)
    col = np.ones((n, 4), np.float32)
    seen = {}
    for p in me.polygons:
        if p.material_index in skip:
            continue
        edge = 1.0 if width[p.index] < 0.014 and big.get(p.index, 0) > 0.04 else 0.0
        nn = p.normal
        q = nn.to_track_quat("Z", "Y")
        c = p.center
        for li in p.loop_indices:
            v = vs[me.loops[li].vertex_index]
            k = key(v) + (round(nn.x * 20), round(nn.y * 20), round(nn.z * 20))
            if k not in seen:
                o = v + (c - v) * min(0.2, 0.004 / max((c - v).length, 1e-6)) + nn * 0.002      # a hair inside the face
                s = 0.0
                for d in DIRS:
                    h = tree.ray_cast(o, q @ Vector(d), REACH)
                    s += 1.0 if h[0] is None else math.sqrt(h[3] / REACH)
                seen[k] = 0.22 + 0.78 * s / RAYS
            col[li, 0], col[li, 1] = seen[k], 1.0 - edge
    me.color_attributes.new("Col", "BYTE_COLOR", "CORNER").data.foreach_set("color_srgb", col.ravel())
