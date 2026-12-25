"""asset_geo.py - modelling part of assetlib.py (read the manual there). Metres, Z up, front to -Y. Everything returns a Piece; nothing needs a window.

A Piece is a mesh in numpy arrays: fast to move, copy and join; Blender's modifiers do bevels, booleans and subdivision (Piece.bevel, .cut, .subdiv).
Every face carries a material key ("paint", "rubber" ...: the smart materials look for it), a chart (0 = unwrap finds one, else its UVs are already
unrolled, in metres), a tag (a name for the wear layers, "bolt"), a texel weight (0.5 = half as many pixels) and a share key (copies lie on the same pixels).
"""
import math

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon

MATS, TAGS, GROUPS = [], [""], []
_count = {"chart": 0, "share": 0}


def intern(table, name):
    if name not in table:
        table.append(name)
    return table.index(name)


def new_chart(n=1):
    a = _count["chart"] + 1
    _count["chart"] += n
    return a


def rng(seed):
    return np.random.default_rng(seed)


class Piece:
    F = (("m", np.int32), ("ch", np.int32), ("tag", np.int32), ("dn", np.float32), ("sk", np.int32), ("inst", np.int32), ("grp", np.int32))     # per face

    def __init__(s, co, lv, fn, mat="paint", uv=None, ch=0):
        s.co = np.asarray(co, float).reshape(-1, 3)
        s.lv, s.fn = np.asarray(lv, np.int32), np.asarray(fn, np.int32)
        n = len(s.fn)
        s.m = np.full(n, intern(MATS, mat), np.int32)
        s.ch = np.broadcast_to(np.asarray(ch, np.int32), (n,)).copy()
        s.uv = np.zeros((len(s.lv), 2), np.float32) if uv is None else np.asarray(uv, np.float32).reshape(-1, 2)
        s.tag, s.sk, s.inst, s.grp = (np.zeros(n, np.int32) for _ in range(4))
        s.dn = np.ones(n, np.float32)
        s.si = np.zeros(len(s.lv), np.int32)

    @staticmethod
    def of(co, faces, mat="paint", uvs=None, ch=0):
        """From lists: faces = tuples of vertex numbers, counter-clockwise seen from outside; uvs = one (u, v) per corner, in face order."""
        return Piece(co, [i for f in faces for i in f], [len(f) for f in faces], mat, uvs, ch)

    def copy(s):
        p = object.__new__(Piece)
        for k, v in s.__dict__.items():
            setattr(p, k, v.copy())
        return p

    # ------------------------------------------------ joining
    @staticmethod
    def join(ps):
        ps = [p for p in ps if p is not None and len(p.fn)]
        if not ps:
            return Piece(np.zeros((0, 3)), [], [])
        q = object.__new__(Piece)
        off = np.cumsum([0] + [len(p.co) for p in ps])
        for k in ("co", "uv", "fn", "si") + tuple(f for f, _ in Piece.F):
            setattr(q, k, np.concatenate([getattr(p, k) for p in ps]))
        q.lv = np.concatenate([p.lv + o for p, o in zip(ps, off)]).astype(np.int32)
        return q

    def __add__(s, o):
        return Piece.join([s, o])

    def dup(s, share=False, inst=0):
        """A copy whose unrolled charts are its own (share: it lies on the same pixels as the first one)."""
        p = s.copy()
        if not share:
            on = p.ch > 0
            if on.any():
                u, inv = np.unique(p.ch[on], return_inverse=True)
                p.ch[on] = new_chart(len(u)) + inv
        else:
            p.inst[:] = inst
        return p

    def shared(s):
        """Marks a finished piece: all copies made with array(..., share=True) lie on the same pixels of the texture."""
        p = s.copy()
        _count["share"] += 1
        p.sk[:], p.si[:] = _count["share"], np.arange(len(p.lv))
        return p

    def array(s, places, share=False):
        """Copies: places = list of (x, y, z) or of 4 x 4 matrices (at()), share: every copy uses the pixels of the first."""
        src = s.shared() if share and not s.sk.any() else s
        out = []
        for i, t in enumerate(places):
            p = src.dup(share, i)
            out.append(p.tf(t) if isinstance(t, (Matrix, np.ndarray)) and np.ndim(t) == 2 else p.move(*t))
        return Piece.join(out)

    # ------------------------------------------------ transforms (each returns the piece itself: chain them)
    def tf(s, M):
        M = np.array(M, float)
        s.co = s.co @ M[:3, :3].T + M[:3, 3]
        if np.linalg.det(M[:3, :3]) < 0:
            s.flip()
        return s

    def move(s, x=0.0, y=0.0, z=0.0):
        s.co = s.co + np.array([x, y, z], float)
        return s

    def rot(s, axis, deg, about=(0, 0, 0)):
        a = np.array(about, float)
        ax = {"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}.get(axis, axis)
        s.co = (s.co - a) @ np.array(Matrix.Rotation(math.radians(deg), 3, Vector(ax))).T + a
        return s

    def scale(s, x, y=None, z=None):
        k = np.array([x, x if y is None else y, x if z is None else z], float)
        s.co = s.co * k
        if np.prod(k) < 0:
            s.flip()
        return s

    def mirror(s, axis="x"):
        """The piece mirrored at 0 (use p + p.dup().mirror() for both halves, p.shared() first when they may share pixels)."""
        k = [1, 1, 1]
        k["xyz".index(axis)] = -1
        return s.scale(*k)

    def flip(s):
        st = np.concatenate([[0], np.cumsum(s.fn)])
        idx = np.concatenate([np.arange(b - 1, a - 1, -1) for a, b in zip(st[:-1], st[1:])]) if len(s.fn) else np.zeros(0, int)
        s.lv, s.uv, s.si = s.lv[idx], s.uv[idx], s.si[idx]
        return s

    # ------------------------------------------------ marks
    def _set(s, k, v, where):
        a = getattr(s, k)
        a[slice(None) if where is None else where(*s.middles())] = v
        return s

    def mat(s, name, where=None):
        """Material key; where(c, n) -> bool array picks faces by their middles c (n, 3) and normals n (n, 3)."""
        return s._set("m", intern(MATS, name), where)

    def label(s, name, where=None):
        return s._set("tag", intern(TAGS, name), where)

    def texels(s, k, where=None):
        """Texel weight of these faces: 0.5 for undersides and backs, 1.5 for a label at eye height."""
        return s._set("dn", k, where)

    def drop(s, where):
        """Without the faces where(c, n) picks."""
        return s.pick(lambda c, n: ~where(c, n))

    def pick(s, where):
        keep = np.asarray(where(*s.middles()), bool)
        kl = np.repeat(keep, s.fn)
        p = s.copy()
        for k, _ in Piece.F:
            setattr(p, k, getattr(s, k)[keep])
        p.fn, p.uv, p.si = s.fn[keep], s.uv[kl], s.si[kl]
        v, inv = np.unique(s.lv[kl], return_inverse=True)
        p.co, p.lv = s.co[v], inv.astype(np.int32)
        return p

    # ------------------------------------------------ measures
    def middles(s):
        """Middles and unit normals of the faces."""
        n, c, _ = s.areas()
        return c, n

    def areas(s):
        if not len(s.fn):
            z = np.zeros((0, 3))
            return z, z, np.zeros(0)
        st = np.concatenate([[0], np.cumsum(s.fn)[:-1]])
        p = s.co[s.lv]
        c = np.add.reduceat(p, st) / s.fn[:, None]
        q = p - np.repeat(c, s.fn, 0)
        nxt = np.arange(len(p)) + 1
        nxt[st + s.fn - 1] = st
        n = np.add.reduceat(np.cross(q, q[nxt]), st)
        a = np.linalg.norm(n, axis=1)
        return n / np.maximum(a, 1e-20)[:, None], c, a / 2

    def tris(s):
        return int((s.fn - 2).sum())

    def bounds(s):
        return s.co.min(0), s.co.max(0)

    # ------------------------------------------------ Blender mesh and back
    def to_mesh(s, name="piece"):
        me = bpy.data.meshes.new(name)
        nf = len(s.fn)
        me.vertices.add(len(s.co)); me.loops.add(len(s.lv)); me.polygons.add(nf)
        me.vertices.foreach_set("co", s.co.astype(np.float32).ravel())
        me.loops.foreach_set("vertex_index", s.lv)
        me.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(s.fn)[:-1]]).astype(np.int32) if nf else np.zeros(0, np.int32))
        for m in MATS:
            me.materials.append(bpy.data.materials.get("key_" + m) or bpy.data.materials.new("key_" + m))
        me.polygons.foreach_set("material_index", s.m)
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", s.uv.ravel())
        for k in ("ch", "tag", "sk", "inst", "grp"):
            me.attributes.new(k, "INT", "FACE").data.foreach_set("value", getattr(s, k))
        me.attributes.new("dn", "FLOAT", "FACE").data.foreach_set("value", s.dn)
        me.attributes.new("si", "INT", "CORNER").data.foreach_set("value", s.si)
        me.update(calc_edges=True)
        return me

    @staticmethod
    def from_mesh(me):
        p = object.__new__(Piece)
        nv, nl, nf = len(me.vertices), len(me.loops), len(me.polygons)

        def get(c, a, n, t, d=1):
            x = np.empty(n * d, t)
            c.foreach_get(a, x)
            return x.reshape(-1, d) if d > 1 else x
        p.co = get(me.vertices, "co", nv, np.float32, 3).astype(float)
        p.lv, p.fn = get(me.loops, "vertex_index", nl, np.int32), get(me.polygons, "loop_total", nf, np.int32)
        p.m = get(me.polygons, "material_index", nf, np.int32)
        p.uv = get(me.uv_layers[0].data, "uv", nl, np.float32, 2) if me.uv_layers else np.zeros((nl, 2), np.float32)
        for k, t in (("ch", np.int32), ("tag", np.int32), ("sk", np.int32), ("inst", np.int32), ("grp", np.int32), ("dn", np.float32), ("si", np.int32)):
            a = me.attributes.get(k)
            n = nl if k == "si" else nf
            p.__dict__[k] = get(a.data, "value", n, t) if a is not None and len(a.data) == n else np.full(n, k == "dn", t)
        return p

    def _mods(s, mods, prepare=None):
        me = s.to_mesh()
        ob = bpy.data.objects.new("tmp", me)
        bpy.context.scene.collection.objects.link(ob)
        if prepare:
            prepare(ob)
        for t, kw in mods:
            m = ob.modifiers.new("m", t)
            for k, v in kw.items():
                setattr(m, k, v)
        dg = bpy.context.evaluated_depsgraph_get()
        out = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        p = Piece.from_mesh(out)
        for x in (ob, me, out):
            (bpy.data.objects if x is ob else bpy.data.meshes).remove(x)
        return p

    def bevel(s, r, seg=2, angle=30.0, where=None, profile=0.5, clamp=True):
        """Rounds every edge sharper than `angle` with radius r. where(mid, dir) -> bool array picks edges by middle and direction."""
        if r <= 0 or seg <= 0:
            return s
        kw = dict(width=r, segments=int(seg), profile=profile, use_clamp_overlap=clamp, limit_method="ANGLE", angle_limit=math.radians(angle),
                  miter_outer="MITER_ARC" if seg > 1 else "MITER_SHARP", harden_normals=False)

        def weights(ob):
            me = ob.data
            e = np.empty(len(me.edges) * 2, np.int32)
            me.edges.foreach_get("vertices", e)
            a, b = s.co[e[::2]], s.co[e[1::2]]
            d = b - a
            on = np.asarray(where((a + b) / 2, d / np.maximum(np.linalg.norm(d, axis=1), 1e-12)[:, None]), bool) & (_edge_angles(me) > math.radians(angle))
            me.attributes.new("bevel_weight_edge", "FLOAT", "EDGE").data.foreach_set("value", on.astype(np.float32))
        if where is not None:
            kw["limit_method"] = "WEIGHT"
        return s._mods([("BEVEL", kw)], weights if where is not None else None)

    def cut(s, other, op="DIFFERENCE"):
        """Boolean: the piece without `other` (op UNION, INTERSECT); both must be closed. Faces keep their own material, and coplanar leftovers are
        dissolved, so that a bevel afterwards runs clean."""
        o = bpy.data.objects.new("cutter", other.to_mesh())
        bpy.context.scene.collection.objects.link(o)
        p = s._mods([("BOOLEAN", dict(object=o, operation=op, solver="EXACT", use_self=False)), ("WELD", dict(merge_threshold=2e-5))])
        me = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(me)
        return p.clean()

    def clean(s, angle=0.5):
        """Dissolves flat leftovers (needless edges inside a plane, doubled corners)."""
        bm = bmesh.new()
        me = s.to_mesh()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=2e-5)
        bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(angle), use_dissolve_boundaries=False, verts=bm.verts[:], edges=bm.edges[:], delimit={"MATERIAL"})
        bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges[:])
        bm.to_mesh(me)
        bm.free()
        p = Piece.from_mesh(me)
        bpy.data.meshes.remove(me)
        return p

    def subdiv(s, n=1, simple=False):
        """Subdivision surface (Catmull-Clark) for a high-poly; simple = only more faces."""
        return s if n <= 0 else s._mods([("SUBSURF", dict(levels=n, render_levels=n, subdivision_type="SIMPLE" if simple else "CATMULL_CLARK", uv_smooth="PRESERVE_BOUNDARIES"))])

    def thick(s, t, offset=1.0, rim=True):
        """Gives an open sheet a thickness (offset 1 = outwards of the back, -1 = inwards)."""
        return s._mods([("SOLIDIFY", dict(thickness=t, offset=offset, use_rim=rim, use_even_offset=True))])

    def fine(s, d):
        """Splits edges until none is longer than d (before displace, dent, wobble on a high-poly)."""
        bm = bmesh.new()
        me = s.to_mesh()
        bm.from_mesh(me)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        for _ in range(12):
            long = [e for e in bm.edges if e.calc_length() > d * 1.4]
            if not long:
                break
            bmesh.ops.subdivide_edges(bm, edges=long, cuts=1, use_grid_fill=True)
            bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
        bm.to_mesh(me)
        bm.free()
        p = Piece.from_mesh(me)
        bpy.data.meshes.remove(me)
        return p

    def vnormals(s):
        n, _, a = s.areas()
        v = np.zeros_like(s.co)
        np.add.at(v, s.lv, np.repeat(n * a[:, None], s.fn, 0))
        return v / np.maximum(np.linalg.norm(v, axis=1), 1e-20)[:, None]

    def displace(s, fn):
        """Moves every point along its normal by fn(co) metres (co = (n, 3) array)."""
        s.co = s.co + s.vnormals() * np.asarray(fn(s.co))[:, None]
        return s

    def dent(s, at, r, depth):
        """A dent (depth > 0 goes inwards) with a soft rim; use fine() first."""
        d = np.linalg.norm(s.co - np.array(at, float), axis=1) / r
        return s.displace(lambda c: -depth * (np.exp(-(d ** 2) * 3) - 0.18 * np.exp(-((d - 1.0) ** 2) * 14)))

    def bend(s, fn):
        """co -> fn(co): any warp."""
        s.co = np.asarray(fn(s.co), float)
        return s

    # ------------------------------------------------ the finished object
    def to_object(s, name, smooth=40.0, weighted=True, triangulate=True):
        """Blender object: edges sharper than `smooth` degrees are hard, the others soft with face-weighted normals (flat faces stay flat, bevels
        carry the turn). Triangulated here, so that bake, tangents and Unity see the same triangles."""
        me = s.to_mesh(name)
        me.name = name
        if triangulate:
            bm = bmesh.new()
            bm.from_mesh(me)
            bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3], quad_method="BEAUTY", ngon_method="BEAUTY")
            bad = [f for f in bm.faces if f.calc_area() < 1e-12]
            if bad:
                bmesh.ops.delete(bm, geom=bad, context="FACES")
            bm.to_mesh(me)
            bm.free()
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        set_normals(ob, smooth, weighted)
        return ob


def _edge_angles(me):
    """Angle between the two faces of every edge (pi at a border)."""
    ne = len(me.edges)
    le = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("edge_index", le)
    fn = np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get("loop_total", fn)
    nor = np.empty(len(me.polygons) * 3, np.float32)
    me.polygons.foreach_get("normal", nor)
    nor = nor.reshape(-1, 3)
    lf = np.repeat(np.arange(len(fn)), fn)
    order = np.argsort(le, kind="stable")
    e, f = le[order], lf[order]
    cnt = np.bincount(e, minlength=ne)
    first = np.concatenate([[0], np.cumsum(cnt)[:-1]])
    out = np.full(ne, math.pi)
    two = np.nonzero(cnt == 2)[0]
    a, b = nor[f[first[two]]], nor[f[first[two] + 1]]
    out[two] = np.arccos(np.clip((a * b).sum(1), -1, 1))
    return out


def set_normals(ob, smooth=40.0, weighted=True):
    me = ob.data
    ang = _edge_angles(me)
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    a = me.attributes.get("sharp_edge") or me.attributes.new("sharp_edge", "BOOLEAN", "EDGE")
    a.data.foreach_set("value", ang > math.radians(smooth))
    if not weighted or not len(me.polygons):
        return ob
    m = ob.modifiers.new("wn", "WEIGHTED_NORMAL")
    m.mode, m.weight, m.keep_sharp, m.thresh = "FACE_AREA", 50, True, 0.01
    dg = bpy.context.evaluated_depsgraph_get()
    new = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    ob.modifiers.clear()
    ob.data = new
    n = me.name
    bpy.data.meshes.remove(me)
    new.name = n
    return ob


# ==================================================================================================== places and paths
def at(pos=(0, 0, 0), normal=None, up=(0, 0, 1), spin=0.0, scale=1.0):
    """Matrix that puts a piece made on the XY plane (Z = away from the wall: bolts, rivets, plates) at pos, facing `normal`, turned by spin degrees."""
    M = Matrix.Translation(Vector(pos))
    if normal is not None:
        n, u = Vector(normal).normalized(), Vector(up)
        if abs(n.dot(u.normalized())) > 0.99:
            u = Vector((0, 1, 0))
        x = u.cross(n).normalized()
        y = n.cross(x)
        M = M @ Matrix((x, y, n)).transposed().to_4x4()
    return M @ Matrix.Rotation(math.radians(spin), 4, "Z") @ Matrix.Scale(scale, 4)


def fillet(path, r, seg=6):
    """Polyline with its corners rounded by radius r."""
    P = [Vector(p) for p in path]
    out = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        u, w = (a - b), (c - b)
        ang = u.angle(w)
        if ang > math.pi - 1e-3 or r <= 0:
            out.append(b)
            continue
        t = min(r / math.tan(ang / 2), u.length * 0.499, w.length * 0.499)
        rr = t * math.tan(ang / 2)
        u.normalize(); w.normalize()
        mid = b + (u + w).normalized() * (rr / math.sin(ang / 2))
        s, e = b + u * t - mid, b + w * t - mid
        k = s.angle(e)
        for i in range(seg + 1):
            f = i / seg
            out.append(mid + (s * math.sin((1 - f) * k) + e * math.sin(f * k)) / math.sin(k))
    out.append(P[-1])
    return [tuple(p) for p in out]


def resample(path, step):
    """Points along a polyline, at most `step` apart; its corners stay."""
    out = [tuple(path[0])]
    for a, b in zip(path, path[1:]):
        a, b = np.array(a, float), np.array(b, float)
        n = max(1, int(math.ceil(np.linalg.norm(b - a) / step - 1e-6)))
        out += [tuple(a + (b - a) * i / n) for i in range(1, n + 1)]
    return out


def hang(a, b, sag, n=16, side=0.0):
    """Points of a cable that hangs from a to b with `sag` metres in the middle; side = drift out of the plane."""
    a, b = np.array(a, float), np.array(b, float)
    d = np.cross(b - a, (0, 0, 1.0))
    d = d / max(np.linalg.norm(d), 1e-9)
    return [tuple(a + (b - a) * t + np.array([0, 0, -4 * sag * t * (1 - t)]) + d * side * math.sin(math.pi * t) * math.sin(2 * math.pi * t + 0.7))
            for t in np.linspace(0, 1, n + 1)]


# ==================================================================================================== 2D outlines (counter-clockwise lists of (x, y))
def circle(r, n=24, cx=0.0, cy=0.0):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def rect(w, h, r=0.0, seg=4, cx=0.0, cy=0.0):
    """Rectangle with corners rounded by r (r = h / 2: a slot)."""
    if r <= 0:
        return [(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2), (cx + w / 2, cy + h / 2), (cx - w / 2, cy + h / 2)]
    r = min(r, w / 2 - 1e-6, h / 2 - 1e-6)
    out = []
    for sx, sy, a0 in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)):
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg)
            out.append((cx + sx * (w / 2 - r) + r * math.cos(a), cy + sy * (h / 2 - r) + r * math.sin(a)))
    return out


def ccw(poly):
    a = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(poly, poly[1:] + poly[:1]))
    return list(poly) if a > 0 else list(poly)[::-1]


# ==================================================================================================== solids
def box(size, at=(0, 0, 0), r=0.0, seg=2, mat="paint", where=None):
    """Box with its middle at `at`, edges rounded by r."""
    x, y, z = (v / 2 for v in size)
    co = [(a * x, b * y, c * z) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
    F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    p = Piece.of(co, F, mat).bevel(min(r, min(x, y, z) * 0.98), seg, where=where)
    return p.move(*at)


def plate(outline, t, holes=(), r=0.0, seg=2, mat="paint", angle=35.0):
    """Outline (list of (x, y)) with holes, extruded from z = 0 to z = t, edges rounded by r. Turn it up with .rot('x', 90): (x, y) then becomes
    (x, z) and the old top (+Z) looks to -Y, to the street. The base of perforated sheets, brackets, letters, gaskets."""
    loops = [ccw(list(outline))] + [ccw(list(h))[::-1] for h in holes]
    pts = [p for l in loops for p in l]
    n = len(pts)
    if holes:
        caps = [tuple(t_) for t_ in tessellate_polygon([[Vector((x, y, 0)) for x, y in l] for l in loops])]
        a = np.array(pts)
        caps = [c if np.cross(np.append(a[c[1]] - a[c[0]], 0), np.append(a[c[2]] - a[c[0]], 0))[2] > 0 else c[::-1] for c in caps]
    else:
        caps = [tuple(range(n))]
    co = [(x, y, 0.0) for x, y in pts] + [(x, y, t) for x, y in pts]
    F = [tuple(i + n for i in c) for c in caps] + [tuple(c[::-1]) for c in caps]
    k = 0
    for l in loops:
        m = len(l)
        F += [(k + i, k + (i + 1) % m, k + (i + 1) % m + n, k + i + n) for i in range(m)]
        k += m
    return Piece.of(co, F, mat).bevel(r, seg, angle)


def prism(outline, h, r=0.0, seg=2, mat="paint"):
    return plate(outline, h, (), r, seg, mat)


def pan(w, h, path, corner=0.0, cseg=4, mat="paint", close=(False, True)):
    """Rounded rectangles laid behind each other: path = [(inset, y), ...], y = depth (back is +). Front to -Y, middle at 0, standing in XZ.
    One call makes folded doors, trays, lids, frames, pressed fields: [(0, .02), (0, .003), (.003, 0)] is a panel 20 mm deep with a soft front edge.
    close = face at the first / last ring. Put the first ring flush and it is a pressed field to lay on a sheet of the high-poly (a floater)."""
    n = 4 * (cseg + 1)
    co, F = [], []
    for ins, y in path:
        ww, hh, rr = w - 2 * ins, h - 2 * ins, corner - ins
        for sx, sy, a0 in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)):
            for i in range(cseg + 1):
                a = math.radians(a0 + 90 * i / cseg) if cseg else math.radians(a0 + 45)
                k = max(rr, 0.0) if cseg else 0.0
                co.append((sx * (ww / 2 - k) + k * math.cos(a), y, sy * (hh / 2 - k) + k * math.sin(a)))
    for j in range(len(path) - 1):
        for i in range(n):
            a, b = j * n + i, j * n + (i + 1) % n
            F.append((a, b, b + n, a + n))
    if close[1]:
        F.append(tuple(range((len(path) - 1) * n, len(path) * n)))
    if close[0]:
        F.append(tuple(range(n))[::-1])
    p = Piece.of(co, F, mat)
    if corner <= max(i for i, _ in path) + 1e-9:                               # corners that came together
        p = p._mods([("WELD", dict(merge_threshold=1e-6))])
    return p


def arc(a, b, bulge, seg=4):
    """Points (inset, y) of a quarter round from a to b for pan(): bulge = the corner point it bends towards."""
    a, b, c = np.array(a, float), np.array(b, float), np.array(bulge, float)
    t = np.linspace(0, math.pi / 2, seg + 1)
    return [tuple(c + (a - c) * (1 - math.sin(x)) + (b - c) * (1 - math.cos(x))) for x in t]


def folded(w, h, depth, t=0.0016, r=0.003, seg=3, corner=0.004, lip=0.0, mat="paint", inside=True):
    """Sheet-metal panel or door: front sheet, bent edges `depth` deep with bend radius r, real thickness t, optional second fold (lip) to the inside."""
    out = [(0.0, depth)] + arc((0.0, r), (r, 0.0), (0.0, 0.0), seg)
    p = pan(w, h, out, corner, max(1, seg), mat)
    if not inside:
        return p
    q = [(0.0, depth)]
    if lip > 0:
        q += [(lip, depth), (lip, depth - t)]
    q += [(t, depth - (t if lip > 0 else 0.0)), (t, max(r, t)), (max(r, t), t)]
    return Piece.join([p, pan(w, h, q, corner, max(1, seg), mat).flip().texels(0.5)])


def frame(w, h, bar, depth, r=0.002, seg=2, corner=0.0, cseg=4, mat="paint"):
    """Rectangular frame: bar wide, depth deep, front to -Y."""
    path = [(0.0, depth)] + arc((0, r), (r, 0), (0, 0), seg) + arc((bar - r, 0), (bar, r), (bar, 0), seg) + [(bar, depth)]
    p = pan(w, h, path, corner, cseg, mat, close=(False, False))
    return Piece.join([p, pan(w, h, [(bar, depth), (0.0, depth)], corner, cseg, mat, close=(False, False))])


def loft(rings, mat="paint", caps=(True, True), closed=True, uv=True):
    """Skin over rings of equal point count (each counter-clockwise seen against the direction of travel, i.e. from the last ring back)."""
    R = np.array(rings, float)
    k, n = R.shape[:2]
    m = n if closed else n - 1
    F, U = [], []
    su = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(R, axis=0), axis=2).mean(1))])
    nx = np.concatenate([R, R[:, :1]], 1) if closed else R
    pv = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(nx, axis=1), axis=2).mean(0))])
    for j in range(k - 1):
        for i in range(m):
            a, b = j * n + i, j * n + (i + 1) % n
            F.append((a, b, b + n, a + n))
            U += [(su[j], pv[i]), (su[j], pv[i + 1]), (su[j + 1], pv[i + 1]), (su[j + 1], pv[i])]
    c = new_chart() if uv else 0
    p = Piece.of(R.reshape(-1, 3), F, mat, U, c)
    e = []
    if closed and caps[0]:
        e.append(Piece.of(R[0], [tuple(range(n))[::-1]], mat))
    if closed and caps[1]:
        e.append(Piece.of(R[-1], [tuple(range(n))], mat))
    p = Piece.join([p] + e)
    return _weld(p) if e else p


def _weld(p, eps=1e-6):
    """Joins equal corners of a piece (numpy; keeps faces, charts, UVs)."""
    _, first, inv = np.unique(np.round(p.co / eps).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    p.co, p.lv = p.co[first], inv.ravel()[p.lv].astype(np.int32)
    return p


def sweep(profile, path, mat="paint", caps=(True, True), closed=False, up=None, twist=0.0):
    """Extrudes an outline (counter-clockwise (x, y) list) along a 3D path. x lies sideways, y points along `up` (default: the frame rolls as little
    as possible). Mitred corners; use fillet() for bends. The seam of the texture runs along the first point of the outline."""
    P = [Vector(p) for p in path]
    n = len(P)
    T = []
    for i in range(n):
        a = P[i] - P[i - 1] if i or closed else P[1] - P[0]
        b = P[(i + 1) % n] - P[i] if i < n - 1 or closed else P[-1] - P[-2]
        T.append(((a.normalized() + b.normalized()).normalized(), a.normalized()))
    t0 = T[0][0]
    ref = Vector(up) if up is not None else (Vector((0, 0, 1)) if abs(t0.z) < 0.9 else Vector((0, 1, 0)))
    y = (ref - t0 * ref.dot(t0)).normalized()
    rings = []
    for i, p in enumerate(P):
        t, seg = T[i]
        y = (Vector(up) if up is not None else y)
        y = (y - t * y.dot(t)).normalized()
        x = y.cross(t).normalized() * -1.0
        x = t.cross(y)                                                          # right-hand frame: x sideways, y up, t along
        k = 1.0 / max(0.25, t.dot(seg))                                         # mitre: the ring lies in the bisecting plane
        side = seg - t * seg.dot(t)
        a = math.radians(twist) * i / max(1, n - 1)
        ring = []
        for u, v in profile:
            u, v = u * math.cos(a) - v * math.sin(a), u * math.sin(a) + v * math.cos(a)
            q = x * u + y * v
            if side.length > 1e-6:
                s = side.normalized()
                q = q + s * (q.dot(s) * (k - 1.0))
            ring.append(tuple(p + q))
        rings.append(ring)
    prof = np.array(profile)
    area = np.sum(prof[:, 0] * np.roll(prof[:, 1], -1) - np.roll(prof[:, 0], -1) * prof[:, 1])
    if area < 0:
        rings = [r[::-1] for r in rings]
    if closed:
        rings.append(rings[0])
    # x = t x y: seen against the direction of travel the outline is clockwise, so the skin is turned
    p = loft([r[::-1] for r in rings], mat, (False, False) if closed else caps)
    return _weld(p) if closed else p


def pipe(path, r, n=12, bend=0.0, bseg=5, mat="galv", caps=(True, True), closed=False, step=None):
    """Round tube or cable along a path, corners bent with radius `bend`. step = a ring at least every `step` metres."""
    q = fillet(path, bend, bseg) if bend > 0 else [tuple(p) for p in path]
    if step:
        q = resample(q, step)
    return sweep(circle(r, n), q, mat, caps, closed)


def lathe(prof, n=24, mat="paint", seam=90.0, arc_deg=360.0):
    """Turned part about Z: prof = [(radius, z), ...] from the bottom outside to the top (radius 0 closes it). seam = bearing of the texture seam in
    degrees (90 = back, +Y). Sides are unrolled, flat rings lie as discs."""
    prof = [(max(float(r), 0.0), float(z)) for r, z in prof]
    full = abs(arc_deg - 360.0) < 1e-6
    m = n if full else n + 1
    th = [math.radians(seam + arc_deg * i / n) for i in range(n + 1)]
    co, ids = [], []
    for r, z in prof:
        if r < 1e-9:
            ids.append([len(co)] * (n + 1))
            co.append((0, 0, z))
        else:
            b = len(co)
            co += [(r * math.cos(t), r * math.sin(t), z) for t in th[:m]]
            ids.append([b + (i % m) for i in range(n + 1)])
    F, U, C = [], [], []
    kind = chart = None
    v = 0.0
    r0 = 0.0
    for j in range(len(prof) - 1):
        (ra, za), (rb, zb) = prof[j], prof[j + 1]
        L = math.hypot(rb - ra, zb - za)
        if L < 1e-9:
            continue
        k = "disc" if abs(rb - ra) > 1.4 * abs(zb - za) else "side"
        rm = max(ra, rb)
        if k != kind or (k == "side" and not 0.7 < rm / max(r0, 1e-9) < 1.4) or (k == "disc" and (rb - ra) * way < 0):
            kind, chart, v, r0 = k, new_chart(), 0.0, rm
        way = rb - ra
        for i in range(n):
            a, b, c, d = ids[j][i], ids[j][i + 1], ids[j + 1][i + 1], ids[j + 1][i]
            if k == "side":
                q = [(th[i] * r0, v), (th[i + 1] * r0, v), (th[i + 1] * r0, v + L), (th[i] * r0, v + L)]
            else:
                s = -1 if rb > ra else 1                                        # a disc that looks down is laid mirrored
                q = [(s * R * math.cos(t), R * math.sin(t)) for R, t in ((ra, th[i]), (ra, th[i + 1]), (rb, th[i + 1]), (rb, th[i]))]
            f, u = [], []
            for x, y in zip((a, b, c, d), q):
                if x not in f:
                    f.append(x)
                    u.append(y)
            if len(f) > 2:
                F.append(tuple(f)); U += u; C.append(chart)
        v += L
    return Piece.of(co, F, mat, U, C)


def tube_ring(r_out, r_in, z0, z1, n=24, bev=0.0, mat="paint", seam=90.0):
    """Ring or sleeve with bevelled edges."""
    b = bev
    p = [(r_in, z0 + b), (r_in + b, z0), (r_out - b, z0), (r_out, z0 + b), (r_out, z1 - b), (r_out - b, z1), (r_in + b, z1), (r_in, z1 - b), (r_in, z0 + b)] if b > 0 \
        else [(r_in, z0), (r_out, z0), (r_out, z1), (r_in, z1), (r_in, z0)]
    return _weld(lathe(p, n, mat, seam))


# ==================================================================================================== hardware (made on the XY plane, Z away from the wall: place with at())
def head(af, h, n=6, detail=1, chamfer=30.0, mat="steel"):
    """Hexagon head or nut (af = width across flats) with the turned chamfer of real ones. detail 0 = six sides, 1 up = for the high-poly."""
    m = 6 * max(1, detail * 4)
    ang = np.arange(m) * 2 * math.pi / m
    a = (ang + math.pi / 6) % (math.pi / 3) - math.pi / 6
    rho = af / 2 / np.cos(a) if n == 6 else np.full(m, af / 2)
    ri = af / 2 * 0.94
    top = h - np.maximum(rho - ri, 0) * math.tan(math.radians(chamfer))
    ring = lambda r, z: np.stack([r * np.cos(ang), r * np.sin(ang), np.broadcast_to(z, r.shape)], 1)  # noqa: E731
    R = [ring(rho, 0.0), ring(rho, top), ring(np.full(m, ri), h)]
    return loft(R, mat, (False, True), uv=False)


def washer(d, D, t, n=20, mat="steel"):
    return lathe([(D / 2, 0), (D / 2, t * 0.75), (D / 2 - t * 0.25, t), (d / 2, t)], n, mat)


def bolt(d=0.008, kind="hex", wash=True, hi=False, stud=0.0, mat="steel", tag="bolt"):
    """Fastener head for thread d: hex, nut (with `stud` metres of thread), dome (carriage bolt), pan (cross recess), socket, rivet. hi = high-poly."""
    ps, z = [], 0.0
    n = 32 if hi else 8
    if wash and kind in ("hex", "nut", "pan", "socket"):
        ps.append(washer(d, d * 2.1, d * 0.18, n if hi else 10, mat))
        z = d * 0.18
    if kind in ("hex", "nut"):
        ps.append(head(d * 1.65, d * (0.65 if kind == "hex" else 0.8), 6, 3 if hi else 0, mat=mat).move(z=z))
        z += d * (0.65 if kind == "hex" else 0.8)
        if stud > 0:
            pitch, k = d * 0.16, max(1, int(stud / (d * 0.16))) if hi else 1
            pr = [(d * 0.5 - (d * 0.09 if j % 2 else 0), z + j * pitch / 2) for j in range(2 * k)] if hi else [(d * 0.48, z)]
            ps.append(lathe(pr + [(d * 0.5, z + stud - d * 0.08), (d * 0.42, z + stud), (0, z + stud)], n if hi else 8, mat))
    elif kind in ("dome", "rivet", "pan"):
        D, H = (d * 2.0, d * 0.5) if kind != "pan" else (d * 1.95, d * 0.6)
        k = 8 if hi else 3
        pr = [(D / 2, z)] + [(D / 2 * math.cos(a), z + H * (0.12 + 0.88 * math.sin(a))) for a in np.linspace(0, math.pi / 2, k + 1)]
        p = lathe(pr, n, mat)
        if hi and kind == "pan":
            x = Piece.join([box((D * 0.62, D * 0.13, H * 1.6), (0, 0, z + H * 1.25), mat=mat), box((D * 0.13, D * 0.62, H * 1.6), (0, 0, z + H * 1.25), mat=mat)])
            p = Piece.join([p, lathe([(D / 2, z), (0, z)], n, mat).flip()])
            p = _weld(p).cut(box((D * 0.13, D * 0.62, H * 1.6), (0, 0, z + H * 1.25), mat=mat).cut(box((D * 0.62, D * 0.13, H * 1.6), (0, 0, z + H * 1.25), mat=mat), "UNION"))
            del x
        ps.append(p)
    elif kind == "socket":
        pr = [(d * 0.75, z), (d * 0.75, z + d * 0.85), (d * 0.66, z + d)]
        if hi:
            pr += [(d * 0.43, z + d), (d * 0.41, z + d * 0.4), (0, z + d * 0.4)]
        else:
            pr += [(0, z + d)]
        ps.append(lathe(pr, n, mat))
    return Piece.join(ps).label(tag)


def weld(path, w=0.006, h=0.0025, pitch=0.0022, normal=(0, 0, 1), seed=1, mat="steel", hi=True):
    """Weld bead along a path: scales behind each other, slightly uneven. For the high-poly; hi = False gives a plain strip."""
    q = np.array(resample(path, pitch / 5 if hi else 1e9), float)
    R = rng(seed)
    T = np.gradient(q, axis=0) if len(q) > 1 else np.array([[1, 0, 0.0]])
    T /= np.maximum(np.linalg.norm(T, axis=1), 1e-12)[:, None]
    N = np.array(normal, float)
    N = N - T * (T @ N)[:, None]
    N /= np.linalg.norm(N, axis=1)[:, None]
    S = np.cross(N, T)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    k = 11 if hi else 3
    a = np.linspace(0, math.pi, k)
    wob = np.interp(s, np.linspace(0, s[-1] + 1e-9, 9), R.uniform(0.85, 1.15, 9))
    lay = R.uniform(-0.18, 0.18, int(s[-1] / pitch) + 3)
    rings = []
    for i in range(len(q)):
        ph = (s[i] + w * 0.35 * np.sin(a)) / pitch if hi else np.zeros(k)
        up = np.sin(a) * h * wob[i] * (1 + (lay[np.clip(ph.astype(int), 0, len(lay) - 1)] + 0.35 * (1 - (ph % 1.0)) ** 2 if hi else 0))
        rings.append(q[i] + S[i] * (np.cos(a) * w / 2 * wob[i])[:, None] + N[i] * up[:, None])
    return loft(rings, mat, closed=False).label("weld")


def hinge(h=0.09, r=0.007, knuckles=3, leaf=0.0, hi=False, gap=0.0006, mat="steel"):
    """Barrel hinge along Z with its middle at 0: knuckles with gaps, pin ends; leaf > 0 adds the flaps (towards -X and +X, in the XZ plane)."""
    n = 28 if hi else 10
    L = (h - gap * (knuckles - 1)) / knuckles
    b = r * 0.12
    ps = []
    for i in range(knuckles):
        z = -h / 2 + i * (L + gap)
        ps.append(lathe([(r * 0.55, z), (r - b, z), (r, z + b), (r, z + L - b), (r - b, z + L), (r * 0.55, z + L)], n, mat) if hi or i == 0 else None)
    if not hi:
        ps = [lathe([(0, -h / 2), (r - b, -h / 2), (r, -h / 2 + b), (r, h / 2 - b), (r - b, h / 2), (0, h / 2)], n, mat)]
    else:
        ps.append(lathe([(0, -h / 2 - r * 0.35), (r * 0.5, -h / 2 - r * 0.3), (r * 0.62, -h / 2), (r * 0.55, 0), (r * 0.62, h / 2), (r * 0.5, h / 2 + r * 0.3), (0, h / 2 + r * 0.35)], n, mat))
    if leaf > 0:
        for sx in (-1, 1):
            ps.append(box((leaf, r * 0.35, h), (sx * (leaf / 2 + r * 0.6), r * 0.7, 0), 0.0008, 2 if hi else 1, mat))
    return Piece.join(ps).label("hinge")


def louvre(w, h, d, hi=False, mat="paint", dark="dark", t=0.0012):
    """Pressed louvre, hood open to below; middle at 0 on the sheet y = 0, front to -Y. The slot under the lip is real."""
    nx, nz = (40, 14) if hi else (7, 3)
    e = min(0.45, d * 1.5 / w)
    x = np.linspace(0, 1, nx + 1)
    x = np.sort(np.unique(np.concatenate([e * (1 - np.cos(np.linspace(0, math.pi / 2, nx // 3 + 1))), 1 - e * (1 - np.cos(np.linspace(0, math.pi / 2, nx // 3 + 1))),
                                          np.linspace(e, 1 - e, max(2, nx - 2 * (nx // 3)))]).round(6)))
    g = np.sqrt(np.clip(1 - np.clip(1 - np.minimum(x, 1 - x) / e, 0, 1) ** 2, 0, 1))
    s = np.linspace(0, 1, nz + 1)
    f = np.where(s < 0.5, 2 * s * s, 1 - 2 * (1 - s) ** 2) * 0.55 + s * 0.45
    X, S = np.meshgrid((x - 0.5) * w, s, indexing="ij")
    Y = -d * f[None, :] * g[:, None]
    Z = h / 2 - S * h
    n = nz + 1
    co = np.stack([X, Y, Z], 2).reshape(-1, 3)
    F = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(len(x) - 1) for j in range(nz)]
    lip = np.stack([X[:, -1], Y[:, -1], Z[:, -1]], 1)
    inner = lip.copy()
    inner[:, 1] = np.minimum(inner[:, 1] + t, 0)
    inner[:, 2] += t * 0.2
    deep = inner.copy()
    deep[:, 1], deep[:, 2] = np.minimum(inner[:, 1] * 0.45, 0), inner[:, 2] + h * 0.42 * g
    back = lip.copy()
    back[:, 1] = 0.0
    m = len(x)
    strip = lambda a, b, mt: Piece.of(np.concatenate([a, b]), [(i, i + 1 + 0, i + 1 + m, i + m)[::-1] for i in range(m - 1)], mt)  # noqa: E731
    return Piece.join([Piece.of(co, F, mat), strip(lip, inner, mat), strip(inner, deep, dark), strip(deep, back, dark)]).drop(lambda c, nn: np.linalg.norm(nn, axis=1) < 0.5)


def grid_wire(w, h, pitch, r, n=6, mat="steel", weave=True):
    """Wire mesh in the XZ plane as real wires (high-poly or near); for a far one use a cut-out picture."""
    ps = []
    k = int(w / pitch), int(h / pitch)
    a = r * 1.02 if weave else 0
    st = 4 if weave else 1
    for i in range(k[0] + 1):
        x = -w / 2 + i * w / k[0]
        ps.append(pipe([(x, a * math.cos(math.pi * (j / st + i)), -h / 2 + j * h / (k[1] * st)) for j in range(k[1] * st + 1)] if weave else [(x, 0, -h / 2), (x, 0, h / 2)], r, n, mat=mat))
    for i in range(k[1] + 1):
        z = -h / 2 + i * h / k[1]
        ps.append(pipe([(-w / 2 + j * w / (k[0] * st), -a * math.cos(math.pi * (j / st + i)), z) for j in range(k[0] * st + 1)] if weave else [(-w / 2, 0, z), (w / 2, 0, z)], r, n, mat=mat))
    return Piece.join(ps)


def letters(text, size, depth=0.001, font=None, bevel=0.0, mat="paint", align="CENTER", hi=True):
    """Raised letters (cast or pressed) on the XY plane, Z away from the wall. font = path of a .ttf."""
    c = bpy.data.curves.new("t", "FONT")
    c.body, c.size, c.extrude, c.align_x, c.align_y = text, size, depth, align, "CENTER"
    c.bevel_depth, c.bevel_resolution, c.resolution_u = bevel, 2 if hi else 0, 8 if hi else 2
    if font:
        c.font = bpy.data.fonts.load(font, check_existing=True)
    o = bpy.data.objects.new("t", c)
    bpy.context.scene.collection.objects.link(o)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg)
    p = Piece.from_mesh(me)
    p.uv = np.zeros((len(p.lv), 2), np.float32)
    bpy.data.objects.remove(o); bpy.data.curves.remove(c); bpy.data.meshes.remove(me)
    return p.mat(mat)


def cloth(w, h, nx=40, nz=40, pins=None, sag=0.3, steps=600, wind=(0, 0, 0), seed=1, stiff=0.35, mat="cloth", ground=None, solid=None):
    """Cloth that really hangs: a sheet in the XZ plane (top at z = 0) held at pins = [(u, v), ...] (0-1, v = 1 top; default: the upper edge gathered
    by `sag`), relaxed until it rests. solid(co) -> co may push points out of a body. Returns an open sheet: give it .thick() or draw it from both sides."""
    R = rng(seed)
    u, v = np.meshgrid(np.linspace(0, 1, nx + 1), np.linspace(0, 1, nz + 1), indexing="ij")
    P = np.stack([(u - 0.5) * w, R.normal(0, 0.002, u.shape), (v - 1) * h], 2)
    hold = np.zeros(u.shape, bool)
    if pins is None:
        hold[:, -1] = True
        P[:, -1, 0] *= 1 - sag
        P[:, -1, 1] += 0.5 * w * sag * 0.35 * np.sin(np.linspace(0, 2 * math.pi * max(2, round(w * 7)), nx + 1) + R.uniform(0, 6))
    else:
        for a, b in pins:
            i, j = round(a * nx), round(b * nz)
            hold[i, j] = True
            P[i, j, 0] *= 1 - sag * 0.5
    fix, Q = P.copy(), P.copy()
    lx, lz = w / nx, h / nz
    links = [((1, 0), lx, 1.0), ((0, 1), lz, 1.0), ((1, 1), math.hypot(lx, lz), 0.5), ((1, -1), math.hypot(lx, lz), 0.5), ((2, 0), 2 * lx, stiff), ((0, 2), 2 * lz, stiff)]
    g = np.array([0, 0, -9.81]) + np.array(wind, float)
    for it in range(steps):
        V = (P - Q) * 0.97
        Q = P.copy()
        P = P + V + g * (0.004 ** 2) * 4
        for _ in range(4):
            for (di, dj), L, k in links:
                a = (slice(0, nx + 1 - di), slice(max(0, -dj), nz + 1 - max(0, dj)))
                b = (slice(di, nx + 1), slice(max(0, dj), nz + 1 + min(0, dj)))
                d = P[b] - P[a]
                l_ = np.linalg.norm(d, axis=2, keepdims=True)
                m = d * ((l_ - L) / np.maximum(l_, 1e-9) * 0.5 * k)
                D = np.zeros_like(P)
                D[a] += m
                D[b] -= m
                P = P + D * 0.5 * (1 if max(di, abs(dj)) > 1 else 1.6)
            P[hold] = fix[hold]
        if ground is not None:
            P[..., 2] = np.maximum(P[..., 2], ground)
        if solid is not None:
            P = solid(P.reshape(-1, 3)).reshape(P.shape)
    n = nz + 1
    F, U = [], []
    for i in range(nx):
        for j in range(nz):
            F.append((i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1))
            U += [(i * lx, j * lz), ((i + 1) * lx, j * lz), ((i + 1) * lx, (j + 1) * lz), (i * lx, (j + 1) * lz)]
    return Piece.of(P.reshape(-1, 3), F, mat, U, new_chart())


def row(n, step, start=0.0, jitter=0.0, seed=1):
    """n positions `step` apart, each off by up to `jitter` metres (always the same for one seed)."""
    return [start + i * step + d for i, d in enumerate(rng(seed).uniform(-jitter, jitter, n))]


class Quality:
    """What a build function gets: q.hi is True for the high-poly, q.lod is 0, 1, 2 for the game meshes (-1 = high-poly)."""

    def __init__(self, lod):
        self.lod, self.hi, self.parts = lod, lod < 0, []                       # parts: the pieces that were added

    def seg(self, *n):
        """Segments by level: q.seg(8, 3, 2, 1) = high-poly, LOD0, LOD1, LOD2 (the last one counts for the rest)."""
        return n[min(self.lod + 1, len(n) - 1)]

    def upto(self, lod):
        """True for the high-poly and for LOD0 ... lod."""
        return self.lod <= lod

    def add(self, group, *pieces):
        """group = bake group: its low-poly only sees its own high-poly, so a bolt never prints itself on the door behind it."""
        for p in pieces:
            if p is not None and len(p.fn):
                p = p.copy()
                p.grp[:] = intern(GROUPS, group)
                self.parts.append(p)

    def piece(self):
        return Piece.join(self.parts)
