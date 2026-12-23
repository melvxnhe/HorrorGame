"""cabin_light.py - the light of a cabin's own lamps, baked into vertex blue of its meshes (shaders Iwatsuki/Cabin and Iwatsuki/Person; FR-331).

light(p, n) = sum over the lamp samples of cos * cos / distance^2 (0 where something solid is in between) + a share that comes back from walls and
ceiling (more open places get more). Written as 0..1 with `gain`; the colour and strength are the material's _CabinLight."""
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def split_large(ob, mats, edge):
    """Cuts long edges of the faces with these materials, so the light has corners to sit on (floor, ceiling, wall panels). Flat faces, UVs kept."""
    me = ob.data
    idx = {i for i, m in enumerate(me.materials) if m and m.name in mats}
    bm = bmesh.new()
    bm.from_mesh(me)
    for _ in range(4):
        es = {e for f in bm.faces if f.material_index in idx for e in f.edges if e.calc_length() > edge}
        if not es:
            break
        bmesh.ops.subdivide_edges(bm, edges=list(es), cuts=1, use_grid_fill=True)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bm.to_mesh(me)
    bm.free()
    me.update()


def soup(objs, skip=()):
    """World-space triangles of the solid faces (materials in `skip`, e.g. glass and the lamps themselves, let light through)."""
    vs, fs, o = [], [], 0
    for ob in objs:
        me = ob.data
        me.calc_loop_triangles()
        m = ob.matrix_world
        bad = {i for i, x in enumerate(me.materials) if x and x.name in skip}
        vs += [m @ v.co for v in me.vertices]
        fs += [tuple(o + i for i in t.vertices) for t in me.loop_triangles if t.material_index not in bad]
        o += len(me.vertices)
    return BVHTree.FromPolygons(vs, fs)


def lamp_points(ob, mat, spacing=0.35):
    """Sample points (position, normal, area) of the faces with material `mat`."""
    me = ob.data
    out = []
    for f in me.polygons:
        if me.materials[f.material_index].name != mat:
            continue
        p = [ob.matrix_world @ me.vertices[i].co for i in f.vertices]
        n = (ob.matrix_world.to_3x3() @ f.normal).normalized()
        c = sum(p, Vector()) / len(p)
        ax = max(((p[i] - p[i - 1]) for i in range(len(p))), key=lambda e: e.length)
        k = max(1, int(round(ax.length / spacing)))
        for i in range(k):
            out.append((c + ax * ((i + 0.5) / k - 0.5), n, f.area / k))
    return out


def bake(objs, bvh, lamps, mats=None, gain=1.0, back=0.30, reach=1.2, inside=None, dim=None):
    """Fills vertex blue of `objs`; mats = names of the materials that get light (None = all), the others get 0.
    inside(p) = is the point in the cabin (faces outside stay dark); dim(p) = a share per place, e.g. a front lamp that is switched off.
    Red stays, or becomes 1."""
    lp = np.array([tuple(p) for p, _, _ in lamps])
    ln = np.array([tuple(n) for _, n, _ in lamps])
    la = np.array([a for _, _, a in lamps])
    rs = np.random.RandomState(3)
    d = rs.normal(size=(24, 3))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    stat = {}
    for ob in objs:
        me = ob.data
        idx = {i for i, m in enumerate(me.materials) if m and (mats is None or m.name in mats or m.name.startswith("IW_People_"))}
        nl = len(me.loops)
        at = me.color_attributes.get("Col")
        col = np.tile(np.array([1, 0, 0, 1], np.float32), (nl, 1))
        if at is not None:
            buf = np.zeros(nl * 4, np.float32)
            at.data.foreach_get("color_srgb", buf)
            col = buf.reshape(-1, 4)
        else:
            at = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
        m3 = ob.matrix_world.to_3x3()
        cn = me.corner_normals
        cache = {}
        for f in me.polygons:
            for li in f.loop_indices:
                if f.material_index not in idx:
                    col[li, 2] = 0
                    continue
                vi = me.loops[li].vertex_index
                n = m3 @ Vector(cn[li].vector)
                k = (vi, round(n.x, 1), round(n.y, 1), round(n.z, 1))
                if k not in cache:
                    p = ob.matrix_world @ me.vertices[vi].co + n * 0.012
                    if inside is not None and not inside(p):
                        cache[k] = 0.0
                        col[li, 2] = 0
                        continue
                    pn, nn = np.array(p), np.array(n)
                    v = lp - pn
                    r2 = (v * v).sum(1)
                    r = np.sqrt(r2)
                    u = v / r[:, None]
                    w = np.clip(u @ nn, 0, 1) * np.clip(-(u * ln).sum(1), 0, 1) * la / (r2 + 0.04)
                    e = 0.0
                    for i in np.where(w > 1e-4)[0]:
                        if bvh.ray_cast(p, Vector(u[i]), r[i] - 0.03)[0] is None:
                            e += w[i]
                    o = 0.0
                    h = d * np.where(d @ nn < 0, -1, 1)[:, None]
                    for q in h:
                        hit = bvh.ray_cast(p, Vector(q), reach)
                        o += 1.0 if hit[0] is None else hit[3] / reach
                    cache[k] = min((e + back * o / len(h)) * gain * (dim(p) if dim else 1.0), 1.0)
                col[li, 2] = cache[k]
        at.data.foreach_set("color_srgb", col.astype(np.float32).ravel())
        q = np.array(list(cache.values()) or [0])
        stat[ob.name] = (len(q), round(float(q.mean()), 3), round(float(q.max()), 3))
    return stat
