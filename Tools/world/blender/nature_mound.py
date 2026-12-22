"""nature_mound.py - the Atago mound (W§3.5 [V]) as world chunks at true position (WORLD.md "Coordinates").

  Nature_Mound       earth mound (layout.mound.outline, top_height), the sheer grey retaining wall with streaks and the small
                     bronze plaque, stone steps from layout.mound.shrine.stairs_from, torii, a small wooden shrine, two stone
                     lanterns, the 1894-95 memorial stone, stepping stones.
  Nature_MoundTrees  every layout.vegetation item with on_mound = true, baked at the mound surface height (the Unity builder
                     skips their ids: Tools/world/materials/nature_baked_ids.json), plus understorey and a band of shrubs
                     spilling over the wall edge, so the mound reads at night as a black mass of trees over a pale wall (W§8).

Run alone:  /home/user/bpyvenv/bin/python Tools/world/blender/nature_mound.py   (normally via nature_build.py)
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wlib  # noqa: E402  (imports bpy first, which provides mathutils)
import nature_lib as NL  # noqa: E402
import nature_trees as NT  # noqa: E402
from mathutils import Vector  # noqa: E402


def frame(origin, facing):
    """Local -> world transform; local front faces -Y and ends up pointing to compass `facing` (WORLD.md)."""
    rz = wlib.facing_to_rot_z(facing)
    c, s = math.cos(rz), math.sin(rz)
    o = Vector(origin)

    def xf(p):
        p = Vector(p)
        return Vector((o.x + p.x * c - p.y * s, o.y + p.x * s + p.y * c, o.z + p.z))
    return xf


def lbox(mb, xf, center, size, mat, scale=1.0):
    NL.add_box(mb, center, size, mat, scale=scale, xf=xf)


def slab(mb, pts, t, mat):
    """Roof slab: top quad pts (4 world points, CCW from above) extruded down by t."""
    top = [Vector(p) for p in pts]
    bot = [p - Vector((0, 0, t)) for p in top]
    NL.add_poly(mb, top, mat)
    NL.add_poly(mb, list(reversed(bot)), mat)
    for i in range(4):
        j = (i + 1) % 4
        NL.add_poly(mb, [bot[i], bot[j], top[j], top[i]], mat)


def stone_lantern(mb, xf):
    """Simple granite lantern (tōrō), about 1.6 m."""
    lbox(mb, xf, (0, 0, 0.05), (0.52, 0.52, 0.2), "IW_Nature_Stone")
    NL.tube(mb, [xf((0, 0, 0.15)), xf((0, 0, 0.82))], [0.085, 0.075], 6, "IW_Nature_Stone")
    lbox(mb, xf, (0, 0, 0.87), (0.44, 0.44, 0.1), "IW_Nature_Stone")
    lbox(mb, xf, (0, 0, 1.07), (0.3, 0.3, 0.3), "IW_Nature_Stone")
    for sgn in (-1, 1):  # light windows
        NL.add_poly(mb, [xf((-0.08, sgn * 0.152, 0.98)), xf((0.08, sgn * 0.152, 0.98)), xf((0.08, sgn * 0.152, 1.15)), xf((-0.08, sgn * 0.152, 1.15))][::sgn],
                    "IW_Nature_ShrineDark")
    # roof: frustum + pyramid
    b, t, z0, z1, z2 = 0.33, 0.12, 1.22, 1.32, 1.47
    lo = [xf((-b, -b, z0)), xf((b, -b, z0)), xf((b, b, z0)), xf((-b, b, z0))]
    mid = [xf((-b, -b, z1)), xf((b, -b, z1)), xf((b, b, z1)), xf((-b, b, z1))]
    for i in range(4):
        j = (i + 1) % 4
        NL.add_poly(mb, [lo[i], lo[j], mid[j], mid[i]], "IW_Nature_Stone")
        NL.add_poly(mb, [mid[i], mid[j], xf((0, 0, z2))], "IW_Nature_Stone")
    NL.add_poly(mb, list(reversed(lo)), "IW_Nature_Stone")
    lbox(mb, xf, (0, 0, z2 + 0.05), (0.09, 0.09, 0.12), "IW_Nature_Stone")


def torii(mb, xf):
    """Small wooden torii, faded vermilion with black kasagi [I]; 2.8 m."""
    for x in (-0.95, 0.95):
        NL.tube(mb, [xf((x * 1.02, 0, -0.1)), xf((x, 0, 2.62))], [0.12, 0.105], 8, "IW_Nature_ToriiRed")
        lbox(mb, xf, (x * 1.02, 0, 0.08), (0.34, 0.34, 0.2), "IW_Nature_ShrineDark")
    lbox(mb, xf, (0, 0, 2.2), (2.45, 0.12, 0.17), "IW_Nature_ToriiRed")       # nuki
    lbox(mb, xf, (0, 0, 2.66), (2.7, 0.24, 0.14), "IW_Nature_ToriiRed")       # shimaki
    # kasagi with upturned ends
    segs = [(-1.62, 2.86), (-1.0, 2.78), (1.0, 2.78), (1.62, 2.86)]
    for (xa, za), (xb, zb) in zip(segs[:-1], segs[1:]):
        top = [xf((xa, -0.17, za + 0.06)), xf((xb, -0.17, zb + 0.06)), xf((xb, 0.17, zb + 0.06)), xf((xa, 0.17, za + 0.06))]
        slab(mb, top, 0.16, "IW_Nature_ShrineDark")


def shrine(mb, xf):
    """Small wooden shrine on a stone plinth (W§3.5 [V] Atago Shrine; form [I]): gabled roof with a long front slope over
    a small porch (nagare style), dark doors, offertory box."""
    lbox(mb, xf, (0, 0.1, 0.2), (2.9, 3.0, 0.5), "IW_Nature_Stone")
    lbox(mb, xf, (0, 0.3, 1.2), (1.6, 1.4, 1.5), "IW_Nature_ShrineWood")
    NL.add_poly(mb, [xf((-0.5, -0.405, 0.62)), xf((0.5, -0.405, 0.62)), xf((0.5, -0.405, 1.72)), xf((-0.5, -0.405, 1.72))], "IW_Nature_ShrineDark")
    lbox(mb, xf, (0, -0.65, 0.55), (1.9, 0.5, 0.08), "IW_Nature_ShrineWood")   # porch floor
    lbox(mb, xf, (0, -1.0, 0.5), (0.9, 0.22, 0.1), "IW_Nature_ShrineWood")     # step
    for x in (-0.82, 0.82):
        lbox(mb, xf, (x, -0.85, 1.22), (0.1, 0.1, 1.45), "IW_Nature_ShrineWood")  # porch posts
    # gable roof, ridge along local X
    yr, zr = 0.3, 2.62
    yf, zf = -1.22, 1.98
    yb, zb = 1.25, 2.06
    ex = 1.12
    slab(mb, [xf((-ex, yf, zf)), xf((ex, yf, zf)), xf((ex, yr, zr)), xf((-ex, yr, zr))], 0.09, "IW_Nature_ShrineRoof")
    slab(mb, [xf((-ex, yr, zr)), xf((ex, yr, zr)), xf((ex, yb, zb)), xf((-ex, yb, zb))], 0.09, "IW_Nature_ShrineRoof")
    lbox(mb, xf, (0, yr, zr + 0.04), (2.4, 0.16, 0.12), "IW_Nature_ShrineRoof")
    for x in (-0.8, 0.8):  # gable infill
        sgn = 1 if x > 0 else -1
        tri = [xf((x, -0.4, 1.95)), xf((x, 1.0, 1.95)), xf((x, yr, zr - 0.1))]
        NL.add_poly(mb, tri if sgn > 0 else tri[::-1], "IW_Nature_ShrineWood")
    lbox(mb, xf, (0, -1.75, 0.22), (0.72, 0.44, 0.5), "IW_Nature_ShrineWood")  # offertory box


def memorial(mb, xf):
    """Memorial stone of the 1894-95 war (W§3.5 [V on the map]): two-step base, tall stele, no inscription."""
    lbox(mb, xf, (0, 0, 0.08), (1.5, 1.1, 0.36), "IW_Nature_Stone")
    lbox(mb, xf, (0, 0, 0.4), (1.0, 0.76, 0.3), "IW_Nature_Stone")
    lbox(mb, xf, (0, 0, 1.45), (0.62, 0.24, 1.8), "IW_Nature_Stone")
    a = [xf((-0.31, -0.12, 2.35)), xf((0.31, -0.12, 2.35)), xf((0, -0.12, 2.52))]
    b = [xf((-0.31, 0.12, 2.35)), xf((0.31, 0.12, 2.35)), xf((0, 0.12, 2.52))]
    NL.add_poly(mb, a, "IW_Nature_Stone")
    NL.add_poly(mb, b[::-1], "IW_Nature_Stone")
    NL.add_poly(mb, [a[1], b[1], b[2], a[2]], "IW_Nature_Stone")
    NL.add_poly(mb, [b[0], a[0], a[2], b[2]], "IW_Nature_Stone")


GRAVEL_R = 3.0      # shrine forecourt gravel radius (U1 ground variety)


def _terrain_mesh(M):
    """CDT of the mound outline (1 m grid) with a constrained circle around the shrine, so the gravel forecourt gets a clean
    round edge (no 1 m triangle stairs)."""
    from mathutils.geometry import delaunay_2d_cdt
    poly = [tuple(p) for p in M.outline]
    if NL.signed_area(poly) < 0:
        poly = poly[::-1]
    bnd = NL.resample(poly, 1.0)
    pts = [Vector(p) for p in bnd]
    n_b = len(pts)
    circ = []
    for k in range(40):
        a = 2 * math.pi * k / 40
        q = (M.shrine.x + math.cos(a) * GRAVEL_R, M.shrine.y + math.sin(a) * GRAVEL_R)
        if NL.inside(q, poly) and min(NL.seg_dist(q, poly[i], poly[(i + 1) % len(poly)]) for i in range(len(poly))) > 0.4:
            circ.append(q)
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    x = min(xs) + 0.5
    while x < max(xs):
        y = min(ys) + 0.5
        while y < max(ys):
            if NL.inside((x, y), poly) and min(NL.seg_dist((x, y), poly[i], poly[(i + 1) % len(poly)]) for i in range(len(poly))) > 0.4 \
                    and abs((Vector((x, y)) - M.shrine).length - GRAVEL_R) > 0.3:
                pts.append(Vector((x, y)))
            y += 1.0
        x += 1.0
    # GR-12: a 0.5 m grid within 5 m of the way, the shrine and the memorial (relief, worn edges), 1 m elsewhere
    ex = []
    y0 = min(ys) + 0.5
    for i in range(int((max(xs) - min(xs)) * 2)):
        for j in range(int((max(ys) - min(ys)) * 2)):
            if i % 2 == 0 and j % 2 == 0:
                continue
            q = (min(xs) + 0.5 + 0.5 * i, y0 + 0.5 * j)
            v = Vector(q)
            if min(M.path_dist(q), (v - M.shrine).length - 3.0, (v - M.memorial).length - 1.5) > 5.0 or not NL.inside(q, poly):
                continue
            if min(NL.seg_dist(q, poly[k], poly[(k + 1) % len(poly)]) for k in range(len(poly))) > 0.4 and abs((v - M.shrine).length - GRAVEL_R) > 0.3:
                ex.append(v)
    pts += ex
    c0 = len(pts)
    pts += [Vector(q) for q in circ]
    edges = [(c0 + i, c0 + (i + 1) % len(circ)) for i in range(len(circ))] if len(circ) == 40 else []
    res = delaunay_2d_cdt(pts, edges, [list(range(n_b))], 1, 1e-6)
    verts, faces = res[0], res[2]
    out = []
    for f in faces:
        a, b, c = verts[f[0]], verts[f[1]], verts[f[2]]
        if (b - a).cross(c - a) < 0:
            f = [f[0], f[2], f[1]]
        out.append(f)
    return [tuple(v) for v in verts], out


def ground_material(M, c, noise):
    """Mound ground variety (U1, task D): gravel forecourt in front of the shrine, worn bare earth along the steps and at the
    memorial, moss on the shaded north / north-east slope and in hollows, leaf litter elsewhere."""
    q = Vector(c)
    if (q - M.shrine).length < GRAVEL_R - 0.05:
        return "IW_Nature_Gravel"
    rel = q - M.stairs_from
    t = rel.dot(M.stair_dir)
    lat = abs(rel.x * M.stair_dir.y - rel.y * M.stair_dir.x)
    if (-1.0 < t < M.stair_run + 1.5 and lat < 1.5 + 0.5 * noise(c, 0.7)) or (q - M.memorial).length < 2.2 + 0.4 * noise(c, 0.9):
        return "IW_Nature_Soil"
    e = 0.4
    dx = M.height((c[0] + e, c[1])) - M.height((c[0] - e, c[1]))
    dy = M.height((c[0], c[1] + e)) - M.height((c[0], c[1] - e))
    north = (-dy) / (2 * e)            # slope falling to the north (normal points north) -> shaded
    if north * 0.8 + 0.6 * noise(c, 0.25) > 0.55:
        return "IW_Nature_MossGround"
    return "IW_Nature_LeafLitter"


def build_terrain(mb, M):
    pts, tris = _terrain_mesh(M)
    hs = [M.height(p) + 0.02 for p in pts]
    rng = random.Random("nature:mound:groundvariety")
    terms = [(rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0.7, 1.3)) for _ in range(3)]

    def noise(p, f):
        return sum(math.sin(p[0] * f * k + a) * math.cos(p[1] * f * k * 1.1 + b) for a, b, k in terms) / 3.0

    def nrm(p):
        e = 0.35
        dx = M.height((p[0] + e, p[1])) - M.height((p[0] - e, p[1]))
        dy = M.height((p[0], p[1] + e)) - M.height((p[0], p[1] - e))
        return tuple(Vector((-dx / (2 * e), -dy / (2 * e), 1)).normalized())
    ns = [nrm(p) for p in pts]
    idx = [mb.v((p[0], p[1], h)) for p, h in zip(pts, hs)]
    counts = {}
    for t in tris:
        c = (sum(pts[i][0] for i in t) / 3, sum(pts[i][1] for i in t) / 3)
        mat = ground_material(M, c, noise)
        counts[mat] = counts.get(mat, 0) + 1
        mb.face([idx[i] for i in t], [(pts[i][0], pts[i][1]) for i in t], mat, [ns[i] for i in t])
    # edging stones around the gravel forecourt (hide the material seam, typical shrine detail)
    for k in range(28):
        a = 2 * math.pi * (k + 0.5) / 28
        q = (M.shrine.x + math.cos(a) * GRAVEL_R, M.shrine.y + math.sin(a) * GRAVEL_R)
        rel = Vector(q) - M.stairs_from
        if abs(rel.x * M.stair_dir.y - rel.y * M.stair_dir.x) < 0.9 and rel.dot(M.stair_dir) < M.stair_run + 1.0:
            continue          # leave the stair top open
        if not NL.inside(q, M.outline):
            continue
        z = M.height(q) + 0.02
        NL.add_box(mb, (q[0], q[1], z + 0.02), (0.62, 0.14, 0.12), "IW_Nature_Stone", rot=a + math.pi / 2, scale=0.5)
    wlib.log("mound ground faces", counts)


def build_wall(mb, M, lay):
    a, b = Vector(M.wall[0]), Vector(M.wall[-1])
    d = (b - a).normalized()
    out = Vector((-d.y, d.x))
    cen = Vector((sum(p[0] for p in M.outline) / len(M.outline), sum(p[1] for p in M.outline) / len(M.outline)))
    if (cen - a).dot(out) > 0:
        out = -out
    L = (b - a).length
    T = 0.35
    n = int(math.ceil(L / 1.0))
    base = -0.3
    out3 = Vector((out.x, out.y, 0.0))
    d3 = Vector((d.x, d.y, 0.0))

    def oriented(pts, want, uv=None):
        """Add the polygon facing `want` (integration fix 2026-12-08: the faces were wound by the polyline direction, so for this
        wall the shell was inside out and Unity's back-face culling showed the road side's inner face in its own shadow)."""
        if NL.poly_normal([Vector(p) for p in pts]).dot(want) < 0:
            pts = pts[::-1]
            uv = uv[::-1] if uv else None
        NL.add_poly(mb, pts, "IW_Nature_RetainingWall", uv=uv)

    prev = None
    for i in range(n + 1):
        s = L * i / n
        p = a + d * s
        top = M.wall_top(tuple(p - out * 0.6))
        o = Vector((p.x, p.y))
        inn = o - out * T
        cur = (o, inn, top, s)
        if prev:
            po, pin, ptop, ps = prev
            # outer face (UV v = z + 0.2 so the 3.8 m wall top meets the top of the 4 m texture, tiling 0.25)
            oriented([(po.x, po.y, base), (o.x, o.y, base), (o.x, o.y, top), (po.x, po.y, ptop)], out3,
                     uv=[(ps, base + 0.2), (s, base + 0.2), (s, top + 0.2), (ps, ptop + 0.2)])
            oriented([(po.x, po.y, ptop), (o.x, o.y, top), (inn.x, inn.y, top), (pin.x, pin.y, ptop)], Vector((0, 0, 1)),
                     uv=[(ps, 0.05), (s, 0.05), (s, 0.05 + T), (ps, 0.05 + T)])
            oriented([(inn.x, inn.y, base), (pin.x, pin.y, base), (pin.x, pin.y, ptop), (inn.x, inn.y, top)], -out3,
                     uv=[(-s, base), (-ps, base), (-ps, ptop), (-s, top)])
        prev = cur
    # end faces
    for s, sgn in ((0.0, -1), (L, 1)):
        p = a + d * s
        o = Vector((p.x, p.y))
        inn = o - out * T
        top = M.wall_top(tuple(p - out * 0.6))
        q = [(o.x, o.y, base), (inn.x, inn.y, base), (inn.x, inn.y, top), (o.x, o.y, top)]
        oriented(q, d3 * sgn)
    # bronze plaque at layout.mound.retaining_wall.plaque, 1.5 m up, 0.45 x 0.34 m
    pq = Vector(lay["mound"]["retaining_wall"]["plaque"])
    s = (pq - a).dot(d)
    c = a + d * s + out * 0.0
    w, h, z0, t = 0.45, 0.34, 1.38, 0.025
    def P(u, z, o):
        q = c + d * u + out * o
        return (q.x, q.y, z)
    front = [P(-w / 2, z0, t), P(w / 2, z0, t), P(w / 2, z0 + h, t), P(-w / 2, z0 + h, t)]
    # outer face normal = out; ensure CCW seen from outside
    if NL.poly_normal([Vector(p) for p in front]).dot(Vector((out.x, out.y, 0))) < 0:
        front = [P(w / 2, z0, t), P(-w / 2, z0, t), P(-w / 2, z0 + h, t), P(w / 2, z0 + h, t)]
    NL.add_poly(mb, front, "IW_Nature_Plaque", uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
    for (u0, z0_, u1, z1_) in ((-w / 2, z0, w / 2, z0), (w / 2, z0 + h, -w / 2, z0 + h), (w / 2, z0, w / 2, z0 + h), (-w / 2, z0 + h, -w / 2, z0)):
        q = [P(u0, z0_, 0.0), P(u1, z1_, 0.0), P(u1, z1_, t), P(u0, z0_, t)]
        if NL.poly_normal([Vector(p) for p in q]).dot(Vector((out.x, out.y, 0))) < -0.5:
            q = q[::-1]
        NL.add_poly(mb, q, "IW_Nature_Plaque", uv=[(0, 0), (0.02, 0), (0.02, 0.02), (0, 0.02)])


def worn_step(mb, xf, W, D, top, h, rng):
    """One granite step (GR-12): the nose is rounded and hollowed in the middle by feet (up to 14 mm), the block edges are chipped; the tread
    behind the nose stays at `top` (what the player walks on does not change)."""
    nx = 6
    chip = [rng.uniform(0.0, 0.012) for _ in range(nx + 1)]
    chip[rng.choice((0, nx))] += rng.uniform(0.01, 0.03)
    Q = []
    for i in range(nx + 1):
        u = i / nx
        x = (u - 0.5) * W
        wear = 0.014 * math.exp(-((u - 0.5 + rng.uniform(-0.05, 0.05)) / 0.22) ** 2) + 0.4 * chip[i]
        y = -D / 2
        Q.append([xf((x, y + 0.004 + chip[i] * 0.3, top - h)), xf((x, y + 0.004 + chip[i] * 0.3, top - 0.030 - wear)), xf((x, y + 0.012 + chip[i], top - 0.010 - wear)),
                  xf((x, y + 0.036 + chip[i], top - wear * 0.8)), xf((x, y + 0.16, top - wear * 0.25)), xf((x, D / 2, top))])
    s = 0.0
    for i in range(nx):
        a, b = Q[i], Q[i + 1]
        for k in range(5):
            NL.add_poly(mb, [a[k], b[k], b[k + 1], a[k + 1]], "IW_Nature_Stone")
        s += W / nx
    for e, sg in ((Q[0], 1), (Q[-1], -1)):
        foot = xf((sg * -W / 2, D / 2, top - h))
        NL.add_poly(mb, ([foot] + e)[::-1] if sg < 0 else [foot] + e, "IW_Nature_Stone")


def build_shrine_area(mb, M):
    # steps from stairs_from up to the stair top
    n = max(6, int(round(M.h_top_stairs / 0.2)))
    rise = M.h_top_stairs / n
    run = M.stair_run / n
    fac = (90.0 - math.degrees(math.atan2(M.stair_dir.y, M.stair_dir.x))) % 360  # compass bearing of the climb
    for i in range(n):
        c = M.stairs_from + M.stair_dir * (run * (i + 0.5))
        top = rise * (i + 1)
        xf = frame((c.x, c.y, 0.0), fac + 180.0)                 # the nose looks down the steps
        worn_step(mb, xf, 1.5, run + 0.02, top, rise + 0.35, random.Random("nature:mound:step:%d" % i))
    # torii just past the top step, shrine at the layout position, both facing the layout facing (front to the stairs)
    tp = M.stair_top + M.stair_dir * 0.7
    torii(mb, frame((tp.x, tp.y, M.height(tuple(tp))), M.facing))
    sh = M.shrine
    xf = frame((sh.x, sh.y, M.h_shrine), M.facing)
    shrine(mb, xf)
    for x in (-1.45, 1.45):
        stone_lantern(mb, frame(tuple(xf((x, -2.2, 0)))[:2] + (M.h_shrine,), M.facing))
    # stepping stones torii -> offertory box
    for k in range(2):
        p = tp + M.stair_dir * (0.4 + 0.46 * k)
        z = M.height(tuple(p)) + 0.02
        lbox(mb, frame((p.x, p.y, z), M.facing), (0, 0, 0.0), (0.9, 0.42, 0.1), "IW_Nature_Stone")
    m = M.memorial
    memorial(mb, frame((m.x, m.y, M.h_memorial), M.facing))


def build_mound(lay):
    wlib.reset_scene()
    M = NL.Mound(lay)
    mb = NL.MB()
    build_terrain(mb, M)
    build_wall(mb, M, lay)
    build_shrine_area(mb, M)
    ob = mb.to_object("Nature_Mound")
    wlib.export_fbx(os.path.join(wlib.WORLD_DIR, "Nature_Mound.fbx"), [ob])
    return {"tris": mb.tris()}, M


CLEAR_W, CLEAR_H = 1.6, 2.6       # free way: half width beside the line stairs foot -> shrine, height over the ground


def in_way(M):
    return lambda p: M.path_dist((p[0], p[1])) < CLEAR_W and p[2] < M.height((p[0], p[1])) + CLEAR_H + 0.15


def clear_way(mb, f0, M):
    """Drops leaf and twig faces from f0 on that hang into the way up to the shrine (GR-12)."""
    keep = []
    for i in range(f0, len(mb.faces)):
        thin = mb.mats[i] != NT.BARK or max((Vector(mb.co[a]) - Vector(mb.co[b])).length for a in mb.faces[i] for b in mb.faces[i]) < 0.45
        ok = True
        if thin:
            for v in mb.faces[i]:
                x, y, z = mb.co[v]
                if M.path_dist((x, y)) < CLEAR_W and z < M.height((x, y)) + CLEAR_H:
                    ok = False
                    break
        if ok:
            keep.append(i)
    for a in ("faces", "uvs", "mats", "lnor", "cols"):
        old = getattr(mb, a)
        setattr(mb, a, old[:f0] + [old[i] for i in keep])


def draped(M, p, d, L, n, rng, wob=0.35):
    """Polyline on the ground from p in direction d (2D), wandering."""
    a = math.atan2(d[1], d[0])
    q = Vector(p)
    out = [q.copy()]
    for _ in range(n):
        a += rng.uniform(-wob, wob)
        q = q + Vector((math.cos(a), math.sin(a))) * (L / n)
        out.append(q.copy())
    return [Vector((v.x, v.y, M.height((v.x, v.y)) + 0.02)) for v in out]


def build_floor(mb, M, trunks):
    """The ground of the wood (GR-12), all in Nature_MoundTrees (no collider): roots, half-sunk stones, drifts of leaves, sasa in patches, aoki and
    yatsude in the shade, ferns at the stones and the steps, ivy over the wall, windmill palms at the rim, moss on the steps, a rope to hold."""
    rng = random.Random("nature:mound:floor")
    Z = Vector((0, 0, 1))
    xs, ys = [p[0] for p in M.outline], [p[1] for p in M.outline]
    perp = Vector((M.stair_dir.y, -M.stair_dir.x))

    def h(p):
        return M.height((p[0], p[1])) + 0.02

    def free(p, way=1.0):
        q = Vector((p[0], p[1]))
        return NL.inside((q.x, q.y), M.outline) and M.path_dist((q.x, q.y)) > way and (q - M.shrine).length > 3.15 and (q - M.memorial).length > 1.5

    def spot(way=1.0, near=None, tries=60):
        for _ in range(tries):
            if near is not None:
                a, r = rng.uniform(0, 6.28), near[1] * math.sqrt(rng.random())
                p = (near[0][0] + math.cos(a) * r, near[0][1] + math.sin(a) * r)
            else:
                p = (rng.uniform(min(xs), max(xs)), rng.uniform(min(ys), max(ys)))
            if free(p, way):
                return p
        return None
    # 1) roots: of the broadleaf trees nearest to the way
    big = sorted((t for t in trunks if t["kind"] == "broadleaf"), key=lambda t: min(M.path_dist(t["pos"]), (Vector(t["pos"]) - M.shrine).length - 3))[:13]
    for t in big:
        c, r = Vector(t["pos"]), t["trunk_radius"]
        n = rng.randint(5, 7)
        a0 = rng.uniform(0, 6.28)
        for k in range(n):
            a = a0 + 2 * math.pi * k / n + rng.uniform(-0.35, 0.35)
            d = Vector((math.cos(a), math.sin(a)))
            pts = draped(M, c + d * r * 0.7, d, rng.uniform(1.0, 2.6), 6, rng)
            for i, p in enumerate(pts):                # a root ends before the steps, the wall and the street
                if i > 1 and (M.path_dist((p.x, p.y)) < 0.9 or not NL.inside((p.x, p.y), M.outline) or min(M.d_wall((p.x, p.y)), M.d_edge((p.x, p.y))) < 0.45):
                    pts = pts[:i]
                    break
            if len(pts) < 3:
                continue
            r0 = r * rng.uniform(0.32, 0.45)
            m = len(pts) - 1
            q = [p + Z * (r0 * (0.75 if i == 0 else 0.30 * (1 - i / m)) - 0.02 * i / m) for i, p in enumerate(pts)]
            NL.tube(mb, q, [r0 * (1.25 if i == 0 else (1 - i / m) ** 0.8) + 0.008 for i in range(m + 1)], 5, NT.BARK)
    # 2) stones, half in the ground: along the steps, round the platform, some on the slope
    stones = []
    for k in range(44):
        if k < 20:
            t = rng.uniform(0.2, M.stair_run + 0.8)
            p = M.stairs_from + M.stair_dir * t + perp * rng.choice((-1, 1)) * rng.uniform(0.98, 1.7)
            if not NL.inside(tuple(p), M.outline):
                continue
            r = rng.uniform(0.10, 0.24)
        else:
            q = spot(1.6)
            if q is None:
                continue
            p, r = Vector(q), rng.uniform(0.12, 0.38)
        hh = r * rng.uniform(0.5, 0.8)
        NL.blob(mb, (p.x, p.y, h(p) + hh * 0.15), r, r * rng.uniform(0.6, 0.95), hh, "IW_Nature_Stone", sub=1, lump=NL.lump_fn(rng, 0.20, 4), uv_scale=0.7)
        stones.append((p, r))
    # 3) leaves on the ground: drifts at the feet of stones, risers and trunks, a thin scatter elsewhere
    def litter(p, s, dry, lift=0.0):
        n = Vector((0, 0, 1))
        e = 0.2
        n.x = -(M.height((p[0] + e, p[1])) - M.height((p[0] - e, p[1]))) / (2 * e)
        n.y = -(M.height((p[0], p[1] + e)) - M.height((p[0], p[1] - e))) / (2 * e)
        n.normalize()
        NL.card(mb, (p[0], p[1], h(p) + 0.012 + lift), n + NL.rand_dir(rng) * 0.10, s, s, NT.TWIG if rng.random() < 0.6 else NT.DOG, NT.WOOD, roll=rng.uniform(-3, 3), ln=tuple(n),
                up_hint=(1, 0, 0), col=(rng.uniform(0.35, 0.7), 1.0, 0.0 if rng.random() < dry else 1.0))
    for p, r in stones:
        for _ in range(2):
            a = rng.uniform(0, 6.28)
            litter((p.x + math.cos(a) * r * 1.2, p.y + math.sin(a) * r * 1.2), rng.uniform(0.3, 0.5), 0.8)
    for t in trunks:
        for _ in range(3):
            q = spot(0.9, (t["pos"], 1.4))
            if q:
                litter(q, rng.uniform(0.35, 0.65), 0.8)
    for _ in range(380):
        q = spot(0.85)
        if q:
            litter(q, rng.uniform(0.35, 0.7), 0.8)
    n_step = max(6, int(round(M.h_top_stairs / 0.2)))
    rise, run = M.h_top_stairs / n_step, M.stair_run / n_step
    for i in range(n_step):                                                        # on the steps: leaves and moss in the corners only
        for sg in (-1, 1):
            c = M.stairs_from + M.stair_dir * (run * (i + 0.72)) + perp * sg * rng.uniform(0.52, 0.64)
            z = rise * (i + 1)
            if rng.random() < 0.75:
                s = rng.uniform(0.20, 0.34)
                NL.card(mb, (c.x, c.y, z + 0.006), Z, s, s, NT.TWIG, NT.WOOD, roll=rng.uniform(-3, 3), ln=(0, 0, 1), up_hint=(1, 0, 0), col=(0.7, 1.0, 0.0))
            if rng.random() < 0.7:
                w, l = rng.uniform(0.14, 0.24), rng.uniform(0.25, 0.5)
                u0, v0, u1, v1 = NL.WEED[NL.W_MOSS]
                e, f = M.stair_dir * l * 0.30, perp * w
                q0 = c + perp * sg * 0.04
                q = [Vector((v.x, v.y, z + 0.004)) for v in (q0 - e - f / 2, q0 + e - f / 2, q0 + e + f / 2, q0 - e + f / 2)]
                NL.quad_pts(mb, q, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], "IW_Nature_WeedAtlas", (0.0, 0.0, 1.0))
    # 4) groups: sasa patches, aoki / yatsude, ferns
    def shade(col_r):
        return lambda i: [(col_r * (0.25 if j < 2 else 1.0), 1.0 if j < 2 else 0.35, mb.cols[i][j][2]) for j in range(4)]

    def plant(p, hh, cell, n=3, w=None, dim=0.7):
        f0 = len(mb.faces)
        NT.ground_plant(mb, rng, (p[0], p[1], h(p)), hh, cell, n=n, w=w)
        f = shade(dim)
        for i in range(f0, len(mb.faces)):
            mb.cols[i] = f(i)
    for k in range(64):
        c = spot(1.4) if k > 3 else tuple(M.stairs_from + M.stair_dir * rng.uniform(1.5, M.stair_run) + perp * (-1) ** k * rng.uniform(2.2, 3.0))
        if c is None:
            continue
        R = rng.uniform(1.0, 2.1)
        for _ in range(int(7 * R * R * 0.75)):
            q = spot(1.15, (c, R), tries=6)
            if q:
                plant(q, rng.uniform(0.40, 0.72), NL.W_SASA, n=2, w=rng.uniform(0.6, 0.85))
    for k in range(150):
        q = spot(1.35, None if k > 11 else (tuple(M.stairs_from + M.stair_dir * M.stair_run * 0.6), 5.5))
        if q:
            plant(q, rng.uniform(0.7, 1.35), NL.W_AOKI if rng.random() < 0.62 else NL.W_YATSUDE, n=3)
    for p, r in stones:
        if rng.random() < 0.6:
            a = rng.uniform(0, 6.28)
            q = (p.x + math.cos(a) * r, p.y + math.sin(a) * r)
            if M.path_dist(q) > 0.98:
                plant(q, rng.uniform(0.28, 0.5), NL.W_FERN, n=2, w=rng.uniform(0.5, 0.8))
    for _ in range(230):
        q = spot(1.2)
        if q:
            plant(q, rng.uniform(0.35, 0.65), NL.W_FERN, n=2, w=rng.uniform(0.7, 1.0))
    # 4b) the foot of the open slopes (all sides but the wall): the wood edge is closed up to knee height, with aoki in it and a few bare places
    ph = rng.uniform(0, 6)
    for _ in range(int(6.0 * (max(xs) - min(xs)) * (max(ys) - min(ys)))):
        p = (rng.uniform(min(xs), max(xs)), rng.uniform(min(ys), max(ys)))
        if not free(p, 1.6) or M.d_wall(p) < 1.2:
            continue
        e = M.d_edge(p)
        if not 0.35 < e < 6.5 or rng.random() < (e - 3.0) / 5.0:
            continue
        if math.sin(p[0] * 0.9 + ph) * math.sin(p[1] * 0.8 + 2 * ph) > 0.35:
            continue
        if rng.random() < 0.05:
            plant(p, rng.uniform(0.8, 1.4), NL.W_AOKI if rng.random() < 0.7 else NL.W_YATSUDE, n=3, dim=0.9)
        elif rng.random() < 0.16:
            plant(p, rng.uniform(0.4, 0.65), NL.W_FERN, n=2, w=rng.uniform(0.7, 1.0), dim=0.9)
        else:
            plant(p, rng.uniform(0.50, 0.90), NL.W_SASA, n=2, w=rng.uniform(0.9, 1.3), dim=0.9)
    # 5) the wall edge seen from the road: bushes, sasa and ivy hanging 0.3-0.8 m over the coping, palms behind it
    a, b = Vector(M.wall[0]), Vector(M.wall[-1])
    d = (b - a).normalized()
    out = Vector((-d.y, d.x))
    cen = Vector((sum(xs) / len(xs), sum(ys) / len(ys)))
    if (cen - a).dot(out) > 0:
        out = -out
    L = (b - a).length
    pq = (Vector(M.m["retaining_wall"]["plaque"]) - a).dot(d)
    s = 1.6
    while s < L - 1.6:
        p = a + d * s - out * rng.uniform(0.6, 1.3)
        if free((p.x, p.y), 1.6):
            if rng.random() < 0.62:
                R = rng.uniform(0.55, 0.95)
                f0 = len(mb.faces)
                NT.bush(mb, rng, (p.x, p.y, h(p) - 0.04), R, R * 0.8, rng.uniform(0.8, 1.6), 62, 0.36, NT.DOG if rng.random() < 0.5 else NT.ZEL, NT.WOOD, shoots=9, twigs=2)
                NT.soften(mb, f0, voxel=0.16, reach=1.0)
            else:
                for _ in range(5):
                    q = (p.x + rng.uniform(-0.6, 0.6), p.y + rng.uniform(-0.3, 0.3))
                    if free(q, 1.6):
                        plant(q, rng.uniform(0.45, 0.8), NL.W_SASA, n=2, dim=0.95)
        s += rng.uniform(1.1, 2.0)
    s = 1.0
    while s < L - 1.0:                                                               # ivy: hangs in tongues, thick in some places, none in others
        w = rng.uniform(0.7, 1.5)
        if rng.random() < 0.62 and abs(s - pq) > 1.1:
            c = a + d * s
            top = M.wall_top(tuple(c - out * 0.6))
            if top > 1.0:
                drop = rng.uniform(0.35, 0.85)
                u0, v0, u1, v1 = NL.WILD[NL.W_KUDZU]
                if rng.random() < 0.5:
                    u0, u1 = u1, u0
                P = [c - d * w / 2, c + d * w / 2]
                rows = [(-0.34, 0.10), (0.035, 0.07), (0.055, -drop * 0.5), (0.045, -drop)]
                vv = [v1, v1 - (v1 - v0) * 0.28, v1 - (v1 - v0) * 0.62, v0]
                sh = [(0.8, 1.0, 1.0), (1.0, 0.9, 1.0), (0.9, 0.7, 1.0), (0.8, 0.45, 1.0)]
                for i in range(3):
                    (o0, z0), (o1, z1) = rows[i], rows[i + 1]
                    pts = [P[0] + out * o1, P[1] + out * o1, P[1] + out * o0, P[0] + out * o0]
                    zz = [top + z1, top + z1, top + z0, top + z0]
                    n = (Vector((out.x, out.y, 0)) * (0.2 if i == 0 else 1.0) + Z * (1.0 if i == 0 else 0.35)).normalized()
                    mb.face([mb.v((q.x, q.y, z)) for q, z in zip(pts, zz)], [(u0, vv[i + 1]), (u1, vv[i + 1]), (u1, vv[i]), (u0, vv[i])], NT.WILD, tuple(n),
                            [sh[i + 1], sh[i + 1], sh[i], sh[i]])
        s += w * rng.uniform(0.7, 1.1)
    for f, H in ((0.17, 3.6), (0.46, 4.6), (0.52, 3.0), (0.83, 4.0)):
        p = a + d * L * f - out * rng.uniform(1.4, 2.0)
        if free((p.x, p.y), 2.2):
            NT.palm(mb, rng, (p.x, p.y, h(p)), H)
    # 6) the rope beside the steps: two leaning posts, one at the foot, one on top
    sg = 1
    tops = []
    for t, lean in ((0.35, 0.10), (M.stair_run * 0.52, -0.06), (M.stair_run + 0.1, 0.05)):
        p = M.stairs_from + M.stair_dir * t + perp * sg * 0.98
        z = M.height(tuple(p))
        e = Vector((p.x, p.y, z + 0.86)) + Vector((perp.x, perp.y, 0)) * lean + Vector((M.stair_dir.x, M.stair_dir.y, 0)) * lean * 0.5
        NL.tube(mb, [Vector((p.x, p.y, z - 0.15)), e], [0.038, 0.032], 6, "IW_Nature_ShrineWood")
        tops.append(e - Z * 0.08)
    for q0, q1 in zip(tops, tops[1:]):
        n = 7
        NL.tube(mb, [q0.lerp(q1, i / n) - Z * 0.16 * 4 * (i / n) * (1 - i / n) for i in range(n + 1)], [0.013] * (n + 1), 4, "IW_Tree_Stick")


def build_mound_trees(lay, M):
    wlib.reset_scene()
    mb = NL.MB()
    baked = []
    moved = {}
    trunks = []          # collider records for the Unity builder (fix 2026-12-09: baked mound trees had no colliders)
    for it in lay["vegetation"]:
        if not it.get("on_mound"):
            continue
        x, y = M.clear_spot(it["pos"])
        if (abs(x - it["pos"][0]) > 0.01 or abs(y - it["pos"][1]) > 0.01):
            moved[it["id"]] = [x, y]
        z = M.height((x, y)) - 0.12
        rng = random.Random("nature:mound:" + it["id"])
        k = it["kind"]
        f0 = len(mb.faces)
        if k == "broadleaf":
            # GR-5: grown trees; evergreen camphor and oak with the zelkovas, crowns that start low (the wood edge)
            style = "zelkova" if it.get("species", "zelkova") == "zelkova" else rng.choice(("camphor", "oak"))
            H = float(it["height"])
            NT.garden_tree(mb, rng, (x, y, z), 0.96 * H, 0.90 * it["radius"], style, low=True, trunk_r=0.022 * H + 0.08, rects=NT.DOG if rng.random() < 0.4 else NT.ZEL,
                           n_rim=34, bare=8, cards=2, soft=False, wood=0.6, fill=0.80, size=1.22, avoid=in_way(M))
        elif k == "bamboo":
            NL.tree_bamboo(mb, rng, (x, y, z), it["height"], it["radius"], detail=0.5)
        elif k == "shrub":
            NT.bush(mb, rng, (x, y, z), it["radius"], it["radius"] * 0.92, it["height"], int(110 + 40 * it["height"]), 0.42, NT.DOG, NT.WOOD, shoots=16, lobes=4)
        else:
            raise ValueError(k)
        clear_way(mb, f0, M)
        baked.append(it["id"])
        H, R = float(it["height"]), float(it["radius"])
        if k == "broadleaf":
            tr = 1.25 * (0.022 * H + 0.08)          # tree_broadleaf r_trunk at the foot
        elif k == "bamboo":
            tr = max(0.2, 0.25 * R)                 # culm cluster radius (tree_bamboo rr <= R * 0.25)
        else:
            tr = min(0.6, 0.6 * R)                  # shrub: solid bush core
        # pos = layout [x, z] (after clear_spot), ground_y = mound surface (Blender z = Unity y), trunk capsule radius / height
        trunks.append({"id": it["id"], "kind": k, "pos": [round(x, 3), round(y, 3)], "ground_y": round(M.height((x, y)), 3),
                       "height": round(H, 3), "trunk_radius": round(tr, 3),
                       "collider_height": round(min(H, 2.4 if k != "shrub" else H * 0.8), 3)})
    # depth of the whole wood in one go: a leaf in the middle sees less sky than one at the rim (vertex colour R, bent normals)
    NT.soften(mb, 0, voxel=0.4, reach=3.6, keep=0.22, ground=None)
    floor = NL.MB()
    build_floor(floor, M, trunks)
    mb.extend(floor)
    ob = mb.to_object("Nature_MoundTrees")
    # FR-91: the densest mesh of the town (159 k triangles on 62 x 73 m) is cut finer than the others
    wlib.export_fbx(os.path.join(wlib.WORLD_DIR, "Nature_MoundTrees.fbx"), wlib.split_wide([ob], cell=30.0, min_width=30.0))
    return {"tris": mb.tris(), "moved": moved, "trunks": trunks}, baked


if __name__ == "__main__":
    lay = wlib.load_layout()
    r, M = build_mound(lay)
    wlib.log("Nature_Mound", r)
    r2, baked = build_mound_trees(lay, M)
    wlib.log("Nature_MoundTrees", r2, len(baked), "baked ids")
