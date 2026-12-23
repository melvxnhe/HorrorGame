"""streets_ao.py - vertex colours of the street kit for the shader Iwatsuki/Prop (graphics loop round 2, P4; DECISIONS FR-322).

R = how open a corner of a face is: 24 rays over the half sphere, up to 0.35 m, against the piece itself (not the ground: the shader darkens the foot by
height). Kit pieces are lit by probes, one colour from every side; with this a gap, an underside or the back of a pocket is darker than the front.
A corner speaks for its quarter of the face, so it is measured in the middle of that quarter, not in the corner itself: a plate in a frame has corners only
under the frame, and came out black all over (FR-563); where faces of one plane share a corner it takes their mean by area. Glass lets the light through, a grid or a lattice half of it.
G = 1 - edge: chamfers (strips under 14 mm beside a face over 40 mm) are where paint wears through first.
"""
import math

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import wlib

_REG = {}

REACH, RAYS = 0.35, 24
AT = 0.5               # a corner is measured this share of the way to the middle of its face
LARGE = 0.02           # m2: from here on at four more places of its quarter (one place alone can lie under a louvre or a handle, and that would darken the whole side)


def _dirs(n):
    """Cosine-weighted directions round +Z (golden angle, always the same)."""
    out = []
    for i in range(n):
        u, t = (i + 0.5) / n, i * 2.399963
        r = math.sqrt(u)
        out.append((r * math.cos(t), r * math.sin(t), math.sqrt(1 - u)))
    return out


DIRS = _dirs(RAYS)


def _see_through(name):
    """0 solid, 1 a grid or lattice (cut-out picture), 2 glass."""
    if not _REG:
        _REG.update(wlib.load_material_registry())
    m = _REG.get(name, {})
    return 2 if m.get("transparent") is not None and m["transparent"] < 0.6 else 1 if m.get("cutout") else 0


def _open(solid, grid, o, q):
    """Share of the light over a point of a face: 1 = nothing within REACH."""
    s = 0.0
    for d in DIRS:
        d = q @ Vector(d); a, b = (t.ray_cast(o, d, REACH) if t else (None,) for t in (solid, grid))
        s += (1.0 if a[0] is None else math.sqrt(a[3] / REACH)) * (1.0 if b[0] is None else 0.5 + 0.5 * math.sqrt(b[3] / REACH))
    return s / RAYS


def _spots(v, a, b, c, large):
    """Places that stand for the corner v of a face with the neighbours a and b and the middle c."""
    m = v.lerp(c, AT)
    return [m] + ([v.lerp(c, 0.25), v.lerp(c, 0.75), m.lerp(a, 0.25), m.lerp(b, 0.25)] if large else [])


def bake(ob):
    me = ob.data
    n = len(me.loops)
    if n == 0 or me.color_attributes.get("Col") is not None:
        return
    vs = [v.co.copy() for v in me.vertices]
    skip = {i for i, m in enumerate(me.materials) if m and m.name.split(".")[0] == "IW_Contact_Shadow"}
    look = [_see_through(m.name.split(".")[0]) if m else 0 for m in me.materials] or [0]
    polys = [[tuple(p.vertices) for p in me.polygons if p.material_index not in skip and look[min(p.material_index, len(look) - 1)] == k] for k in (0, 1)]
    if not polys[0] and not polys[1]:
        return
    solid, grid = (BVHTree.FromPolygons(vs, q) if q else None for q in polys)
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
    at, seen = {}, {}
    for p in me.polygons:
        if p.material_index in skip:
            continue
        edge = 1.0 if width[p.index] < 0.014 and big.get(p.index, 0) > 0.04 else 0.0
        nn, c, q = p.normal, p.center, p.normal.to_track_quat("Z", "Y")
        ring = list(p.vertices)
        for j, li in enumerate(p.loop_indices):
            v = vs[ring[j]]
            k = at[li] = key(v) + (round(nn.x * 20), round(nn.y * 20), round(nn.z * 20))
            e = seen.setdefault(k, [0.0, 0.0]); a = max(p.area, 1e-9)
            spots = _spots(v, vs[ring[j - 1]], vs[ring[(j + 1) % len(ring)]], c, p.area > LARGE)
            e[0] += a * sum(_open(solid, grid, o + nn * 0.002, q) for o in spots) / len(spots); e[1] += a
            col[li, 1] = 1.0 - edge
    for li, k in at.items():
        col[li, 0] = 0.22 + 0.78 * seen[k][0] / seen[k][1]
    me.color_attributes.new("Col", "BYTE_COLOR", "CORNER").data.foreach_set("color_srgb", col.ravel())
