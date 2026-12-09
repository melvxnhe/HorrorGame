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


def build_terrain(mb, M):
    pts, tris = NL.triangulate(M.outline, interior_step=1.0, boundary_step=1.0)
    hs = [M.height(p) + 0.02 for p in pts]

    def nrm(p):
        e = 0.35
        dx = M.height((p[0] + e, p[1])) - M.height((p[0] - e, p[1]))
        dy = M.height((p[0], p[1] + e)) - M.height((p[0], p[1] - e))
        return tuple(Vector((-dx / (2 * e), -dy / (2 * e), 1)).normalized())
    ns = [nrm(p) for p in pts]
    idx = [mb.v((p[0], p[1], h)) for p, h in zip(pts, hs)]
    for t in tris:
        mb.face([idx[i] for i in t], [(pts[i][0], pts[i][1]) for i in t], "IW_Nature_LeafLitter", [ns[i] for i in t])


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


def build_shrine_area(mb, M):
    # steps from stairs_from up to the stair top
    n = max(6, int(round(M.h_top_stairs / 0.2)))
    rise = M.h_top_stairs / n
    run = M.stair_run / n
    fac = (90.0 - math.degrees(math.atan2(M.stair_dir.y, M.stair_dir.x))) % 360  # compass bearing of the climb
    for i in range(n):
        c = M.stairs_from + M.stair_dir * (run * (i + 0.5))
        top = rise * (i + 1)
        xf = frame((c.x, c.y, 0.0), fac)
        lbox(mb, xf, (0, 0, top - (rise + 0.35) / 2), (1.5, run + 0.02, rise + 0.35), "IW_Nature_Stone")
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
        if k == "broadleaf":
            style = "zelkova" if it.get("species", "zelkova") == "zelkova" else "round"
            NL.tree_broadleaf(mb, rng, (x, y, z), it["height"], it["radius"], style, detail=0.5, low=True)
        elif k == "bamboo":
            NL.tree_bamboo(mb, rng, (x, y, z), it["height"], it["radius"], detail=0.5)
        elif k == "shrub":
            NL.tree_shrub(mb, rng, (x, y, z), it["height"], it["radius"], detail=0.6)
        else:
            raise ValueError(k)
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
    # understorey: jittered grid inside the outline, away from the steps, shrine platform and memorial
    rng = random.Random("nature:mound:understorey")
    xs = [p[0] for p in M.outline]
    ys = [p[1] for p in M.outline]
    step = 1.7
    gx = min(xs)
    while gx < max(xs):
        gy = min(ys)
        while gy < max(ys):
            p = (gx + rng.uniform(-0.6, 0.6), gy + rng.uniform(-0.6, 0.6))
            gy += step
            if not NL.inside(p, M.outline):
                continue
            q = Vector(p)
            rel = q - M.stairs_from
            t = rel.dot(M.stair_dir)
            lat = abs(rel.x * M.stair_dir.y - rel.y * M.stair_dir.x)
            if (-1 < t < M.stair_run + 4.5 and lat < 1.6) or (q - M.shrine).length < 3.2 or (q - M.memorial).length < 1.5:
                continue
            z = M.height(p)
            if rng.random() < 0.55:
                h = rng.uniform(0.6, 1.4)
                NL.crown(mb, rng, (p[0], p[1], z + h * 0.45), h * 0.7, h * 0.65, h * 0.45, 5, h * 0.75, NL.QUAD[NL.LEAF_BROAD],
                         core=False, rmin=0.4, rmax=0.9, zbias=-0.2)
            else:
                NL.tuft(mb, rng, (p[0], p[1], z), rng.uniform(0.35, 0.8), rng.uniform(0.5, 0.9),
                        NL.QUAD[rng.choice([NL.PLANT_WEEDS, NL.PLANT_GRASS, NL.PLANT_BAMBOO])], n=2)
        gx += step
    # band of shrubs and bamboo grass spilling over the wall edge (seen from the road)
    a, b = Vector(M.wall[0]), Vector(M.wall[-1])
    d = (b - a).normalized()
    out = Vector((-d.y, d.x))
    cen = Vector((sum(xs) / len(xs), sum(ys) / len(ys)))
    if (cen - a).dot(out) > 0:
        out = -out
    L = (b - a).length
    s = 2.0
    while s < L - 2.0:
        p = a + d * s - out * rng.uniform(0.5, 1.4)
        z = M.height(tuple(p))
        h = rng.uniform(0.9, 1.8)
        NL.crown(mb, rng, (p.x, p.y, z + h * 0.45), h * 0.75, h * 0.7, h * 0.5, 8, h * 0.8, NL.QUAD[NL.LEAF_BROAD],
                 core=(z > 2.0), core_scale=0.7, rmin=0.6, rmax=1.0, zbias=-0.5)
        s += rng.uniform(1.4, 2.4)
    ob = mb.to_object("Nature_MoundTrees")
    wlib.export_fbx(os.path.join(wlib.WORLD_DIR, "Nature_MoundTrees.fbx"), [ob])
    return {"tris": mb.tris(), "moved": moved, "trunks": trunks}, baked


if __name__ == "__main__":
    lay = wlib.load_layout()
    r, M = build_mound(lay)
    wlib.log("Nature_Mound", r)
    r2, baked = build_mound_trees(lay, M)
    wlib.log("Nature_MoundTrees", r2, len(baked), "baked ids")
