"""nature_mound.py - the Atago mound (W§3.5 [V]) as world chunks at true position (WORLD.md "Coordinates").

  Nature_Mound       earth mound (layout.mound.outline, top_height), the sheer grey retaining wall with streaks and the small bronze plaque.
  Nature_Shrine      steps from layout.mound.shrine.stairs_from, torii, shrine, lanterns, memorial: nature_shrine.py.
  Nature_MoundTrees  every layout.vegetation item with on_mound = true, baked at the mound surface height (the Unity builder
                     skips their ids: Tools/world/materials/nature_baked_ids.json), plus understorey and a band of shrubs
                     spilling over the wall edge, so the mound reads at night as a black mass of trees over a pale wall (W§8).

Run alone:  /home/user/bpyvenv/bin/python Tools/world/blender/nature_mound.py   (normally via nature_build.py)
"""
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wlib  # noqa: E402  (imports bpy first, which provides mathutils)
import nature_lib as NL  # noqa: E402
import nature_shrine  # noqa: E402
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
        mid = sum((Vector(p) for p in q), Vector((0, 0, 0))) / 4 - Vector(P(0.0, z0 + h / 2, t / 2))
        if NL.poly_normal([Vector(p) for p in q]).dot(mid) < 0:                      # the narrow edge looks away from the middle of the plate
            q = q[::-1]
        NL.add_poly(mb, q, "IW_Nature_Plaque", uv=[(0, 0), (0.02, 0), (0.02, 0.02), (0, 0.02)])


MARKS = os.path.join(wlib.REPO, NL.TEX, "Bldg_WallMarks", "Bldg_WallMarks_index.json")          # cells of the wall marks (rust, soot, lime, repairs) of buildings.py
# What hangs on the 66 m of wall along the railway road (critic of round 3, point 5; FR-453): three groups and bare wall between them. s = metres from the
# first point of the wall line. The pipes sit in the holes that the wall's picture has at every odd metre, 0.90 m up.
PIPES = {19: "lime", 21: "rust", 23: "soot", 25: "lime", 33: "soot", 35: "lime", 37: "rust", 39: "lime", 49: "lime", 51: "rust", 53: "lime", 55: "soot", 57: "lime"}
JOINTS = (12.0, 26.0, 40.0, 54.0)                      # expansion joints: open, a finger wide, on joints of the picture
CURTAINS = ((23.9, 3.0, 2.3), (50.6, 3.6, 2.7))         # ivy: middle, width, how far down


def wall_frame(M):
    a, b = Vector(M.wall[0]), Vector(M.wall[-1])
    d = (b - a).normalized()
    out = Vector((-d.y, d.x))
    cen = Vector((sum(p[0] for p in M.outline) / len(M.outline), sum(p[1] for p in M.outline) / len(M.outline)))
    return a, d, (-out if (cen - a).dot(out) > 0 else out), (b - a).length


def wall_things(M):
    """Weep pipes with their tongues, joints, repairs, a bill, a number plate, a drain: own object without collider ("detail"), 5 cm deep at most."""
    mb = NL.MB()
    rng = random.Random("nature:mound:wall")
    a, d, out, L = wall_frame(M)
    R = Vector((-out.y, out.x))                                  # to the right for somebody who looks at the wall
    with open(MARKS, encoding="utf-8") as f:
        cells = json.load(f)

    def P(s, x, z, o):
        q = a + d * s + R * x + out * o
        return (q.x, q.y, z)

    def rect(s, x, z, w, h, mat, uv, o):
        """Upright sheet, middle of its lower edge at (s, x, z)."""
        u0, v0, u1, v1 = uv
        NL.add_poly(mb, [P(s, x - w / 2, z, o), P(s, x + w / 2, z, o), P(s, x + w / 2, z + h, o), P(s, x - w / 2, z + h, o)], mat, uv=[(u0, v0), (u1, v0), (u1, v1), (u0, v1)])

    def mark(name, s, z, w, h, o=0.010, flip=False):
        u0, v0, u1, v1 = cells[name]
        rect(s, 0, z, w, h, "IW_Bldg_WallMarks", (u1, v0, u0, v1) if flip else (u0, v0, u1, v1), o)

    def bar(s, x0, x1, z0, z1, o0, o1, mat, scale=1.0):
        """Box on the wall without its back."""
        def q(*p):
            NL.add_poly(mb, [P(s, *v) for v in p], mat, scale)
        q((x0, z0, o1), (x1, z0, o1), (x1, z1, o1), (x0, z1, o1))
        q((x0, z1, o1), (x1, z1, o1), (x1, z1, o0), (x0, z1, o0))
        q((x0, z0, o0), (x1, z0, o0), (x1, z0, o1), (x0, z0, o1))
        q((x0, z0, o0), (x0, z0, o1), (x0, z1, o1), (x0, z1, o0))
        q((x1, z0, o1), (x1, z0, o0), (x1, z1, o0), (x1, z1, o1))

    top = lambda s: M.wall_top(tuple(a + d * s - out * 0.6))
    # weep pipes: a stub of grey tube, dark inside, and what has run out of it for thirty years
    N = 8
    ring = [(math.cos(2 * math.pi * k / N), math.sin(2 * math.pi * k / N)) for k in range(N)]
    for s, run in PIPES.items():
        z, r, o = 0.90, 0.036, rng.uniform(0.035, 0.05)
        c = [P(s, 0, z, 0.0), P(s, 0, z - 0.004, o)]
        NL.tube(mb, c, [r, r], N, "IW_Bldg_PipeGrey")
        for k in range(N):
            (x0, y0), (x1, y1) = ring[k], ring[(k + 1) % N]
            NL.add_poly(mb, [P(s, x0 * 0.74 * r, z + y0 * 0.74 * r, o), P(s, x0 * r, z + y0 * r, o), P(s, x1 * r, z + y1 * r, o), P(s, x1 * 0.74 * r, z + y1 * 0.74 * r, o)], "IW_Bldg_PipeGrey")
        NL.add_poly(mb, [P(s, x * 0.76 * r, z + y * 0.76 * r, o - 0.004) for x, y in ring], "IW_Pit_Dark")
        h = rng.uniform(0.66, 0.84)
        mark("soot_drip", s, z - h, 0.34, h, 0.008, rng.random() < 0.5)
        if run != "soot":
            mark(run + "_drip", s, z - 0.02 - h * 0.86, 0.26 if run == "lime" else 0.17, h * 0.86, 0.011, rng.random() < 0.5)
    # water over the coping, in the groups only
    for s, w, h in ((20.2, 0.9, 1.7), (22.4, 0.6, 1.1), (34.3, 0.8, 1.5), (38.2, 1.0, 2.0), (54.6, 0.9, 1.6), (56.2, 0.6, 1.2)):
        mark("soot_drip", s, top(s) - h, w, h, 0.007, rng.random() < 0.5)
    for s in JOINTS:
        rect(s, 0, -0.02, 0.022, top(s) + 0.02, "IW_Pit_Dark", (0, 0, 1, 1), 0.004)
    # 1) under the first lamp: a rough repair, and what is left of a bill for the summer festival
    mark("patch_grey", 21.9, 1.35, 1.7, 1.6, 0.006)
    s, z1, w = 19.75, 1.82, 0.42
    u0, u1, v1 = 701 / 1024, 963 / 1024, 1 - 78 / 1024                  # third sheet of the notice board; the torn edge ends in its second line
    k = w / (u1 - u0)
    edge = ((0.0, 0.245), (0.13, 0.262), (0.24, 0.225), (0.37, 0.250), (0.52, 0.205), (0.66, 0.232), (0.80, 0.180), (1.0, 0.128))      # share of the width, depth of the tear (m)
    for (f0, d0), (f1, d1) in zip(edge, edge[1:]):
        o0, o1 = (0.006 + 0.035 * max(0.0, f - 0.6) / 0.4 for f in (f0, f1))                                          # the free corner stands off
        x0, x1 = (-w / 2 + w * f0), (-w / 2 + w * f1)
        NL.add_poly(mb, [P(s, x0, z1 - d0, o0), P(s, x1, z1 - d1, o1), P(s, x1, z1, 0.006), P(s, x0, z1, 0.006)], "IW_Nature_Bill",
                    uv=[(u0 + f0 * w / k, v1 - d0 / k), (u0 + f1 * w / k, v1 - d1 / k), (u0 + f1 * w / k, v1), (u0 + f0 * w / k, v1)])
    mark("patch_pale", s + 0.02, z1 - 0.60, 0.40, 0.44, 0.005)                                                                          # the glue of the part that is gone
    # 2) beyond the bronze plate, out of the light: a panel cast anew, a crack from its corner, the drain, the number
    s, w, z0, h = 37.0, 1.9, 0.06, 1.62
    bar(s, -w / 2, w / 2, z0, z0 + h, 0.0, 0.016, "IW_Nature_ConcretePad", 0.5)
    mark("crack", 35.75, z0 + h - 0.1, 0.85, 1.7, 0.010)
    s, w, z0, h = 34.0, 0.52, 0.05, 0.40
    rect(s, 0, z0, w, h, "IW_Pit_Dark", (0, 0, 1, 1), 0.004)
    for x0, x1, y0, y1 in ((-w / 2 - 0.07, -w / 2, z0, z0 + h + 0.07), (w / 2, w / 2 + 0.07, z0, z0 + h + 0.07), (-w / 2, w / 2, z0 + h, z0 + h + 0.07)):
        bar(s, x0, x1, y0, y1, 0.0, 0.045, "IW_Nature_ConcretePad", 0.5)
    for i in range(7):
        x = -w / 2 + w * (i + 0.5) / 7
        if i == 4:                                                                                                                       # one bar has gone, its neighbour is bent
            continue
        bend = 0.055 if i == 5 else 0.0
        NL.tube(mb, [P(s, x, z0, 0.022), P(s, x + bend, z0 + h * 0.5, 0.022), P(s, x, z0 + h, 0.022)] if bend else [P(s, x, z0, 0.022), P(s, x, z0 + h, 0.022)], [0.007] * (3 if bend else 2), 4,
                "IW_Grate_Steel")
    s, z, w, h = 33.2, 1.62, 0.10, 0.157                                                                                                 # number plate: the two figures of a pole plate
    bar(s, -w / 2, w / 2, z, z + h, 0.0, 0.006, "IW_Pit_Dark")
    rect(s, 0, z + 0.004, w - 0.008, h - 0.008, "IW_Pole_Plates", (0.0664, 0.7676, 0.1211, 0.8535), 0.008)
    mark("rust_drip", s + 0.02, z - 0.50, 0.12, 0.50, 0.009)
    # 3) at the second lamp: a long pale repair behind the ivy, a crack
    mark("patch_long", 55.9, 1.9, 2.4, 0.8, 0.006)
    mark("crack", 57.4, 1.0, 0.8, 1.6, 0.010, True)
    return mb


def curtains(mb, M):
    """Two curtains of ivy over the coping, thick at the top, in tongues below (leaf cards of the kit, two triangles each)."""
    rng = random.Random("nature:mound:curtain")
    a, d, out, L = wall_frame(M)
    rect = NL.WILD[NL.W_KUDZU]
    for sm, width, deep in CURTAINS:
        ph = rng.uniform(0, 6)
        for k in range(int(width * deep * 15)):
            u, v = rng.uniform(-1, 1), rng.random() ** 1.25
            drop = deep * (1.0 - 0.62 * u * u) * (0.66 + 0.34 * math.sin(4.6 * u + ph))                                                  # tongues
            s = sm + u * width / 2
            top = M.wall_top(tuple(a + d * s - out * 0.6))
            size = rng.uniform(0.42, 0.66) * (1.0 - 0.35 * v)
            if k % 6 == 0:                                                                                                               # over the edge and back into the bushes
                p, z, n = a + d * s - out * rng.uniform(-0.05, 0.35), top + 0.05 + rng.uniform(0, 0.10), Vector((out.x * 0.35, out.y * 0.35, 1.0))
            else:
                p, z = a + d * s + out * rng.uniform(0.03, 0.13 - 0.07 * v), top + 0.04 - v * drop
                n = Vector((out.x, out.y, rng.uniform(0.05, 0.55)))
            n += Vector((d.x, d.y, 0)) * rng.uniform(-0.35, 0.35)
            deepness = rng.uniform(0.45, 1.0)
            u0, v0, u1, v1 = rect
            NL.card(mb, (p.x, p.y, z), tuple(n.normalized()), size, size, (u1, v0, u0, v1) if rng.random() < 0.5 else rect, NT.WILD, roll=rng.uniform(-0.5, 0.5),
                    ln=tuple((n + Vector((0, 0, 0.35))).normalized()), up_hint=(0, 0, 1), col=[(0.75 * deepness, 0.55, 1.0)] * 2 + [(deepness, 0.85, 1.0)] * 2)


def build_mound(lay):
    wlib.reset_scene()
    M = NL.Mound(lay)
    mb = NL.MB()
    build_terrain(mb, M)
    build_wall(mb, M, lay)
    ob = mb.to_object("Nature_Mound")
    things = wall_things(M)
    wlib.export_fbx(os.path.join(wlib.WORLD_DIR, "Nature_Mound.fbx"), [ob, things.to_object("Nature_Mound_detail")])
    return {"tris": mb.tris(), "wall_things": things.tris()}, M


CLEAR_W, CLEAR_H = 1.6, 2.6       # free way: half width beside the line stairs foot -> shrine, height over the ground


def build_shrine(M, trunks):
    """Nature_Shrine.fbx: everything that hands have made up there (graphics loop r2; nature_shrine.py)."""
    wlib.reset_scene()
    obs, r, lamp = nature_shrine.build(M, trunks, frame)
    wlib.export_fbx(os.path.join(wlib.WORLD_DIR, "Nature_Shrine.fbx"), obs)
    r["tris"] = r["solid"] + r["detail"]
    r["lamp"] = [round(lamp.x, 3), round(lamp.z, 3), round(lamp.y, 3)]        # layout axes: x east, y up, z north (IwWorldBuilder.Plants.cs)
    wlib.log("Nature_Shrine", r)
    return r


def way_ground(M, x, y):
    """Height somebody stands at on the way up. The first 3.1 m of the steps stand before the outline of the mound: M.height() is 0 there, the treads are
    up to 2.9 m high, and leaves hung over them at face height (C4C-3, FR-557)."""
    t = (Vector((x, y)) - M.stairs_from).dot(M.stair_dir) / M.stair_run
    return max(M.height((x, y)), M.h_top_stairs * min(1.0, max(0.0, t)))


def in_way(M):
    return lambda p: M.path_dist((p[0], p[1])) < CLEAR_W and p[2] < way_ground(M, p[0], p[1]) + CLEAR_H + 0.15


def way_blocked(mb, M, half=0.8, low=0.5):
    """Leaf cards whose middle hangs over the way at the height of a walker (0.5 to 2.3 m over the steps, 0.8 m to both sides)."""
    out = []
    for f, m in zip(mb.faces, mb.mats):
        if m == NT.BARK or not m.endswith("Atlas"):
            continue
        c = sum((Vector(mb.co[i]) for i in f), Vector((0, 0, 0))) / len(f)
        if M.path_dist((c.x, c.y)) < half and low < c.z - way_ground(M, c.x, c.y) < 2.3:
            out.append((round(c.x, 2), round(c.y, 2), round(c.z, 2), m))
    return out


def clear_way(mb, f0, M):
    """Drops leaf and twig faces from f0 on that hang into the way up to the shrine (GR-12)."""
    keep = []
    for i in range(f0, len(mb.faces)):
        thin = mb.mats[i] != NT.BARK or max((Vector(mb.co[a]) - Vector(mb.co[b])).length for a in mb.faces[i] for b in mb.faces[i]) < 0.45
        ok = True
        if thin:
            for v in mb.faces[i]:
                x, y, z = mb.co[v]
                if M.path_dist((x, y)) < CLEAR_W and z < way_ground(M, x, y) + CLEAR_H:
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
    for i in range(n_step):                                                        # on the steps: leaves in the corners only (the moss is in the stone's texture)
        for sg in (-1, 1):
            c = M.stairs_from + M.stair_dir * (run * (i + 0.72)) + perp * sg * rng.uniform(0.52, 0.64)
            z = rise * (i + 1)
            if rng.random() < 0.75:
                s = rng.uniform(0.20, 0.34)
                NL.card(mb, (c.x, c.y, z + 0.006), Z, s, s, NT.TWIG, NT.WOOD, roll=rng.uniform(-3, 3), ln=(0, 0, 1), up_hint=(1, 0, 0), col=(0.7, 1.0, 0.0))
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
    curtains(mb, M)
    # 6) the foot of the cheek walls and of the dry stone wall beside the steps: ferns out of the joints, grass and dokudami along the ground, ivy over the top
    out = -M.stair_dir
    cheek = 0.97
    for sg in (-1, 1):
        for k in range(26 if sg > 0 else 5):
            t = rng.uniform(0.2, 3.5) if sg > 0 else rng.uniform(2.6, 3.5)
            c = M.stairs_from + M.stair_dir * t + perp * sg * (cheek + rng.uniform(0.02, 0.10))
            hh = M.h_top_stairs / M.stair_run * t - 0.1
            z = 0.0 if rng.random() < 0.62 or hh < 0.5 else rng.uniform(0.25, hh)
            NT.ground_plant(mb, rng, (c.x, c.y, z), rng.uniform(0.18, 0.42), NL.W_FERN if z > 0 or rng.random() < 0.5 else NL.W_SASA, n=2, w=rng.uniform(0.35, 0.6))
        for k in range(16):
            lat = rng.uniform(cheek + 0.1, 2.5)
            c = M.stairs_from + M.stair_dir * (3.50 - rng.uniform(0.0, 0.08)) + perp * sg * lat
            top = M.height(tuple(c + M.stair_dir * 0.12))
            z = 0.0 if k % 3 == 0 else rng.uniform(0.3, max(0.35, top))
            NT.ground_plant(mb, rng, (c.x, c.y, z), rng.uniform(0.2, 0.5), NL.W_FERN, n=2, w=rng.uniform(0.4, 0.7))
        for k in range(3):
            lat = cheek + 0.25 + 0.55 * k + rng.uniform(-0.1, 0.1)
            c = M.stairs_from + M.stair_dir * 3.46 + perp * sg * lat
            top = M.height(tuple(c + M.stair_dir * 0.14)) + 0.12
            if top < 0.9:
                continue
            w, drop = rng.uniform(0.6, 0.9), rng.uniform(0.5, 1.1)
            u0, v0, u1, v1 = NL.WILD[NL.W_KUDZU]
            p0, p1 = c - perp * w / 2, c + perp * w / 2
            q = [Vector((v.x, v.y, z)) for v, z in ((p0 - M.stair_dir * 0.05, top - drop), (p1 - M.stair_dir * 0.05, top - drop), (p1 + M.stair_dir * 0.06, top), (p0 + M.stair_dir * 0.06, top))]
            mb.face([mb.v(v) for v in q], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], NT.WILD, tuple(Vector((out.x, out.y, 0.4)).normalized()),
                    [(0.8, 0.4, 1.0)] * 2 + [(1.0, 0.9, 1.0)] * 2)
    lamp_stone(mb, M)


def lamp_stone(mb, M):
    """Ferns before the squared stone under the upper lantern (nature_shrine.py, lampbase). Its front looks away from its own lantern and the cheek wall
    keeps the light of the lower one off: rightly black, but among lit leaves it read as a hole with straight edges (C5C-3, FR-636). A few fronds reach
    over its upper edge; the joint between stone and cheek stays open."""
    rng = random.Random("nature:mound:lampstone")
    perp = Vector((M.stair_dir.y, -M.stair_dir.x))
    c = M.stairs_from + M.stair_dir * 4.75 - perp * 1.40
    for lat, out, hh in LAMP_FERNS:
        p = c + perp * lat - M.stair_dir * out
        f0 = len(mb.faces)
        NT.ground_plant(mb, rng, (p.x, p.y, M.height(tuple(p)) + 0.02), hh, NL.W_FERN, n=3, w=hh * 1.25)
        for i in range(f0, len(mb.faces)):
            mb.cols[i] = [(0.18, 1.0, mb.cols[i][j][2]) if j < 2 else (0.75, 0.35, mb.cols[i][j][2]) for j in range(4)]


# beside the middle of the stone (m, to the right on the way up), before it (the stone ends at 0.22), height
LAMP_FERNS = ((-0.22, 0.30, 0.46), (0.00, 0.33, 0.50), (0.17, 0.28, 0.40), (-0.34, 0.12, 0.40))


def sky_window(mb, f0, M):
    """Who comes up the steps sees torii and roof in front of the evening sky, not in front of leaves (graphics loop r2): the sprays that stand behind
    them, seen from the lane and from the middle of the steps, are thinned out. The hole has a ragged edge, a few leaves stay in it, limbs too."""
    S0, d = M.stairs_from, M.stair_dir
    perp = Vector((d.y, -d.x))
    far = (M.stair_top + d * 1.2 - S0).dot(d)
    eyes = []
    for back, z, lo, hi, half in ((3.0, 1.6, 23.0, 40.0, 11.5), (-2.4, 4.1, 27.0, 50.0, 17.0)):        # eye before the foot of the steps, its height, elevations, half width
        p = S0 - d * back
        eyes.append((p, z, math.radians(lo), math.radians(hi), math.radians(half)))
    rng = random.Random("nature:mound:sky")
    keep, n = [], 0
    for i in range(f0, len(mb.faces)):
        ok = True
        if mb.mats[i] != NT.BARK:
            c = sum((Vector(mb.co[a]) for a in mb.faces[i]), Vector((0, 0, 0))) / len(mb.faces[i])
            if (Vector((c.x, c.y)) - S0).dot(d) > far:
                for p, z, lo, hi, half in eyes:
                    v = Vector((c.x, c.y)) - p
                    r = v.length
                    az, el = math.atan2(v.dot(perp), v.dot(d)), math.atan2(c.z - z, r)
                    e = math.hypot((az - 0.02) / half, (el - (lo + hi) / 2) / ((hi - lo) / 2))
                    e += 0.16 * math.sin(9.0 * az + 21.0 * el) + 0.12 * math.sin(33.0 * az - 17.0 * el + 1.0)
                    if e < 0.80 + 0.35 * rng.random() and rng.random() > 0.05:
                        ok = False
                        break
        if ok:
            keep.append(i)
        else:
            n += 1
    for a in ("faces", "uvs", "mats", "lnor", "cols"):
        old = getattr(mb, a)
        setattr(mb, a, old[:f0] + [old[i] for i in keep])
    wlib.log("sky window:", n, "leaf faces out")


# The edge of the wood where a lamp or the open sky reaches it (critic of round 3, point 16; FR-457): a hollow in the leaves, trunks in front of it, black behind.
# hollow: point on the edge, half width; trunks: (x, y) or (s along the wall, metres behind it); no lamp is added and the slope beside the steps stays as it is.
EDGE = ({"at": (-16.75, 66.0), "half": 1.7, "trunks": ((-16.75, 67.75), (-15.75, 65.05), (-14.55, 62.75)), "culm": ((-14.9, 63.6), (-17.0, 68.3)), "stand": 9},       # west, at the car park beside the road
        {"wall": 15.6, "half": 1.5, "trunks": ((13.0, 1.2), (16.9, 1.5), (21.2, 1.1))})                                                                     # over the wall, under the first lamp of the railway road


def wood_edge(mb, M):
    """Takes leaves out and puts trunks in. Returns the collider records of the trunks that stand on the ground side."""
    a, d, out, L = wall_frame(M)
    rng = random.Random("nature:mound:edge")
    records, dead = [], set()
    leaf = [(i, sum((Vector(mb.co[k]) for k in mb.faces[i]), Vector((0, 0, 0))) / len(mb.faces[i])) for i in range(len(mb.faces)) if mb.mats[i] not in (NT.BARK, "IW_Tree_BambooCulm", "IW_Nature_Stone")]

    def inward(p):
        """Unit vector from the edge into the mound (signed distance: on the edge itself the plain one has no direction)."""
        e = 0.15
        f = lambda x, y: M.d_edge((x, y)) * (1 if NL.inside((x, y), M.outline) else -1)
        return Vector((f(p[0] + e, p[1]) - f(p[0] - e, p[1]), f(p[0], p[1] + e) - f(p[0], p[1] - e))).normalized()

    def limb(p, u, ln, r, droop, n=4, sides=4):
        """Bare branch: rises, then hangs; one fork."""
        pts, q, v = [p], p, u.normalized()
        for k in range(n):
            v = (v + Vector((rng.uniform(-0.22, 0.22), rng.uniform(-0.22, 0.22), rng.uniform(-0.10, 0.10) - droop))).normalized()
            q = q + v * (ln / n)
            pts.append(q)
        NL.tube(mb, pts, [r * (1 - 0.78 * k / n) for k in range(n + 1)], sides, NT.BARK)
        return pts, v

    def trunk(x, y, z, H, r, lean, low):
        """Slender trunk of an edge tree, bare up to the crowns; `lean` = towards the light, `low` = heights of the first branches."""
        ph = rng.uniform(0, 6)
        pts = [Vector((x, y, z - 0.15)) + lean * (H * (k / 7) ** 1.6 * 0.10) + Vector((math.sin(ph + k * 1.1), math.cos(ph + k * 0.8), 0)) * 0.05 * min(k, 3) / 3 + Vector((0, 0, (H + 0.15) * k / 7)) for k in range(8)]
        NL.tube(mb, pts, [r * (1.55 if k == 0 else 1.08 if k == 1 else 1 - 0.55 * k / 7) for k in range(8)], 7, NT.BARK)
        for hh in low:
            f = hh / H * 7
            k = min(6, int(f))
            p = pts[k].lerp(pts[k + 1], f - k)
            b = math.atan2(lean.y, lean.x) + rng.uniform(-1.2, 1.2)
            u = Vector((math.cos(b), math.sin(b), rng.uniform(0.15, 0.55)))
            ln = rng.uniform(0.9, 1.9)
            q, v = limb(p, u, ln, r * rng.uniform(0.24, 0.34), 0.13)
            w = Vector((-u.y, u.x, 0.2)) * rng.choice((-1, 1))
            limb(q[2], u + w * 0.8, ln * 0.5, r * 0.12, 0.10, n=2, sides=3)
            if rng.random() < 0.6:                                                       # a last tuft of leaves at its tip
                NT.spray(mb, rng, q[-1], v, rng.uniform(0.45, 0.65), NT.DOG, NT.WOOD)
        return pts

    for e in EDGE:
        if "wall" in e:
            p = a + d * e["wall"]
            inn, along = -out, d
            z0 = M.height(tuple(p - out * 1.4)) + 1.9
        else:
            p = Vector(e["at"])
            inn = inward(p)
            along, z0 = Vector((-inn.y, inn.x)), 1.95
        for i, c in leaf:                                                                  # the hollow: ragged, a few sprays stay in it
            q = Vector((c.x, c.y)) - p
            u, v = q.dot(along) / e["half"], (q.dot(inn) - 0.9) / 2.5
            w = (c.z - z0) / 1.75
            k = math.sqrt(u * u + v * v + w * w) + 0.13 * math.sin(5.0 * c.x + 3.0 * c.z) + 0.10 * math.sin(7.0 * c.y - 4.0 * c.z)
            if k < 0.92 and rng.random() > 0.05:
                dead.add(i)
        for n, (x, y) in enumerate(e["trunks"]):
            if "wall" in e:
                q = a + d * x - out * y
                x, y = q.x, q.y
            g = -(inward((x, y)) if "wall" not in e else -out)
            assert NL.inside((x, y), M.outline) and M.d_edge((x, y)) > 0.3, ("edge trunk outside the mound", x, y)
            r, H = rng.uniform(0.10, 0.17), rng.uniform(6.6, 8.2)
            z = M.height((x, y))
            trunk(x, y, z, H, r, Vector((g.x, g.y, 0)), [rng.uniform(1.5, 2.1), rng.uniform(2.3, 2.9), rng.uniform(3.1, 4.0)] if "wall" not in e else [rng.uniform(0.9, 1.4), rng.uniform(1.7, 2.6), rng.uniform(2.8, 3.6)])
            records.append({"id": "edge_%d_%d" % (EDGE.index(e), n), "kind": "broadleaf", "pos": [round(x, 3), round(y, 3)], "ground_y": round(z, 3), "height": round(H, 3), "trunk_radius": round(r * 1.1, 3),
                            "collider_height": 2.4})
        for k in range(e.get("stand", 0)):                                                 # culms of bamboo, twice as pale as bark: they take the light of the sky where no lamp reaches
            for _ in range(40):                                                            # the edge has corners: nothing stands outside
                q = p + along * rng.uniform(-1.25, 1.25) * e["half"] + inn * rng.uniform(0.35, 1.3)
                if NL.inside(tuple(q), M.outline) and min(M.d_edge(tuple(q)), M.d_wall(tuple(q))) > 0.3:
                    break
            else:
                continue
            g = -inward((q.x, q.y))
            H, r, z, w = rng.uniform(7.0, 9.0), rng.uniform(0.028, 0.044), M.height((q.x, q.y)), rng.uniform(-0.9, 0.9)
            u = Vector((g.x + along.x * w, g.y + along.y * w, 0))
            NL.tube(mb, [Vector((q.x, q.y, z - 0.1 + H * k2 / 5)) + u * (H * 0.09 * (k2 / 5) ** 2) for k2 in range(6)], [r * (1 - 0.4 * k2 / 5) for k2 in range(6)], 6, "IW_Tree_BambooCulm")
        if "culm" in e:                                                                    # a bamboo that snow or wind has laid across the hollow
            p0, p1 = (Vector(v) for v in e["culm"])
            n = 9
            pts = []
            for k in range(n + 1):
                f = k / n
                q = p0.lerp(p1, f)
                pts.append(Vector((q.x, q.y, M.height(tuple(p0)) - 0.1 + 4.1 * math.sin(f * 1.75) / math.sin(1.75) * (1 - 0.18 * f ** 3))))
            NL.tube(mb, pts, [0.036 * (1 - 0.62 * k / n) for k in range(n + 1)], 6, "IW_Tree_BambooCulm")
            for k in range(5, n + 1):
                for _ in range(2):                                                         # sprays that hang from the nodes, as in nature_lib.tree_bamboo
                    sz = rng.uniform(0.55, 0.8)
                    NL.card(mb, pts[k].lerp(pts[k - 1], rng.random()), NL.rand_dir(rng, -0.2, 0.2), sz * 0.95, sz, NL.QUAD[NL.PLANT_BAMBOO], "IW_Tree_PlantAtlas", anchor=1.0, up_hint=(0, 0, 1))
    before = len(mb.faces)
    for attr in ("faces", "uvs", "mats", "lnor", "cols"):
        setattr(mb, attr, [v for i, v in enumerate(getattr(mb, attr)) if i not in dead])
    wlib.log("wood edge:", len(dead), "leaf faces out,", len(records), "trunks,", before)
    return records


def thin_inside(mb, share=0.07):
    """The shrine costs triangles, the wood pays for them: every second leaf face of the deepest `share` (vertex colour R after soften(): sees least sky,
    stands behind a metre or more of other leaves on every side) goes out. No outline changes."""
    leaf = [i for i in range(len(mb.faces)) if mb.mats[i] != NT.BARK and mb.cols[i]]
    deep = sorted(leaf, key=lambda i: (sum(c[0] for c in mb.cols[i]), i))[:int(len(leaf) * share)]
    out = set(deep[::2])
    for a in ("faces", "uvs", "mats", "lnor", "cols"):
        setattr(mb, a, [v for i, v in enumerate(getattr(mb, a)) if i not in out])
    wlib.log("thin inside:", len(out), "leaf faces out")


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
    sky_window(mb, 0, M)
    # depth of the whole wood in one go: a leaf in the middle sees less sky than one at the rim (vertex colour R, bent normals)
    NT.soften(mb, 0, voxel=0.4, reach=3.6, keep=0.22, ground=None)
    thin_inside(mb)
    floor = NL.MB()
    build_floor(floor, M, trunks)
    mb.extend(floor)
    trunks += wood_edge(mb, M)
    hang = way_blocked(mb, M)
    assert len(hang) == 0, "%d leaf cards hang across the steps: %s" % (len(hang), hang[:12])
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
    build_shrine(M, r2["trunks"])
