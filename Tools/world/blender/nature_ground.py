"""nature_ground.py - soft ground and loose weeds as world chunks at true position (W§3.2, W§3.5, W§6).

  Nature_Ground  grass / dirt surfaces of layout.lots with use garden, empty_lot and vegetable_plot, 2 cm above street level;
                 vegetable plots get soil with ridged furrows and rows of leafy crops (the reserved player-house lot
                 lot_hiraya_reserved stays flat weedy ground, W§9). Asphalt and paving are the streets owner's.
  Nature_Weeds   grass and weed cards that are not layout items: the railway edge and both sides of the board fence, the
                 empty-lot margins and floors, and tufts in the gutters / wall feet along the core roads (W§6 [V]).
                 The layout's own weeds / grass_patch items stay kit instances (Tree_Weeds, Tree_GrassPatch).

Run alone:  /home/user/bpyvenv/bin/python Tools/world/blender/nature_ground.py   (normally via nature_build.py)
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wlib  # noqa: E402
import nature_lib as NL  # noqa: E402
from mathutils import Vector  # noqa: E402

Z_GROUND = 0.02
SOFT = {"garden": "IW_Nature_Grass", "empty_lot": "IW_Nature_DirtGrass", "vegetable_plot": "IW_Nature_Soil"}
RESERVED = {"lot_hiraya_reserved"}


def flat_poly(mb, outline, z, mat):
    pts, tris = NL.triangulate(outline, interior_step=2.0, boundary_step=2.0)
    idx = [mb.v((p[0], p[1], z)) for p in pts]
    for t in tris:
        mb.face([idx[i] for i in t], [(pts[i][0], pts[i][1]) for i in t], mat, (0.0, 0.0, 1.0))


def inset_poly(poly, d):
    """Inset a convex-ish CCW polygon by d (edge offset, vertex = intersection of neighbouring offset edges)."""
    if NL.signed_area(poly) < 0:
        poly = poly[::-1]
    n = len(poly)
    lines = []
    for i in range(n):
        a, b = Vector(poly[i]), Vector(poly[(i + 1) % n])
        e = (b - a).normalized()
        nn = Vector((-e.y, e.x))  # inward for CCW
        lines.append((a + nn * d, e))
    out = []
    for i in range(n):
        p1, d1 = lines[i - 1]
        p2, d2 = lines[i]
        den = d1.x * d2.y - d1.y * d2.x
        if abs(den) < 1e-9:
            out.append(tuple(p2))
            continue
        t = ((p2.x - p1.x) * d2.y - (p2.y - p1.y) * d2.x) / den
        q = p1 + d1 * t
        out.append((q.x, q.y))
    return out


def clip_line(poly, o, d):
    """Interval [t0, t1] of the line o + t d inside a convex polygon, or None."""
    ts = []
    n = len(poly)
    for i in range(n):
        a, b = Vector(poly[i]), Vector(poly[(i + 1) % n])
        e = b - a
        den = d.x * e.y - d.y * e.x
        if abs(den) < 1e-9:
            continue
        t = ((a.x - o.x) * e.y - (a.y - o.y) * e.x) / den
        u = ((a.x - o.x) * d.y - (a.y - o.y) * d.x) / den
        if -1e-6 <= u <= 1 + 1e-6:
            ts.append(t)
    if len(ts) < 2:
        return None
    return min(ts), max(ts)


def furrows(mb, rng, poly):
    """Ridges along the lot's longest edge, 0.9 m pitch, 0.2 m high; leafy crop cards on most ridges."""
    n = len(poly)
    best = max(range(n), key=lambda i: (Vector(poly[(i + 1) % n]) - Vector(poly[i])).length)
    d = (Vector(poly[(best + 1) % n]) - Vector(poly[best])).normalized()
    nrm = Vector((-d.y, d.x))
    inner = inset_poly(poly, 0.6)
    proj = [Vector(p).dot(nrm) for p in inner]
    o0 = Vector(inner[0])
    pitch, hw, hh = 0.9, 0.3, 0.2
    off = min(proj) + pitch / 2
    row = 0
    while off < max(proj) - hw:
        o = o0 + nrm * (off - o0.dot(nrm))
        iv = clip_line(inner, o, d)
        off += pitch
        row += 1
        if not iv or iv[1] - iv[0] < 1.0:
            continue
        a = o + d * iv[0]
        b = o + d * iv[1]
        L = iv[1] - iv[0]
        z0 = Z_GROUND
        A = [(*(a - nrm * hw), z0), (*a, z0 + hh), (*(a + nrm * hw), z0)]
        B = [(*(b - nrm * hw), z0), (*b, z0 + hh), (*(b + nrm * hw), z0)]
        for (p, q), side in (((0, 1), -1), ((1, 2), 1)):
            quad = [A[p], B[p], B[q], A[q]]
            nv = (side * nrm.x * 0.55, side * nrm.y * 0.55, 1.0)
            NL.add_poly(mb, quad, "IW_Nature_Soil", ln=nv)
        NL.add_poly(mb, [A[0], A[1], A[2]][::-1], "IW_Nature_Soil")
        NL.add_poly(mb, [B[0], B[1], B[2]], "IW_Nature_Soil")
        # fix winding so ridge faces point up/out
        if row % 4 != 0:  # most rows planted
            s = 0.3
            while s < L - 0.2:
                p = a + d * s
                h = rng.uniform(0.3, 0.55)
                NL.tuft(mb, rng, (p.x, p.y, z0 + hh - 0.03), h, h * 1.1, NL.QUAD[NL.LEAF_BROAD], n=2, mat="IW_Tree_LeafAtlas")
                s += rng.uniform(0.45, 0.6)


def build_ground(lay):
    wlib.reset_scene()
    mb = NL.MB()
    rng = random.Random("nature:ground")
    for lot in lay["lots"]:
        use = lot["use"]
        if use not in SOFT:
            continue
        mat = SOFT[use]
        if lot["id"] in RESERVED:
            mat = "IW_Nature_DirtGrass"
        flat_poly(mb, lot["outline"], Z_GROUND, mat)
        if use == "vegetable_plot" and lot["id"] not in RESERVED:
            furrows(mb, random.Random("nature:furrows:" + lot["id"]), [tuple(p) for p in lot["outline"]])
    _fix_winding(mb)
    ob = mb.to_object("Nature_Ground")
    wlib.export_fbx(os.path.join(wlib.WORLD_DIR, "Nature_Ground.fbx"), [ob])
    return {"tris": mb.tris()}


def _fix_winding(mb):
    """Flip any hard-surface (non-card) face whose geometric normal points down."""
    for i, f in enumerate(mb.faces):
        if mb.mats[i] in ("IW_Nature_Soil", "IW_Nature_Grass", "IW_Nature_DirtGrass"):
            pts = [Vector(mb.co[k]) for k in f]
            n = NL.poly_normal(pts)
            if n.z < -0.2:
                mb.faces[i] = f[::-1]
                mb.uvs[i] = mb.uvs[i][::-1]
                ln = mb.lnor[i]
                if ln is not None and not isinstance(ln[0], (int, float)):
                    mb.lnor[i] = ln[::-1]


# ---------------------------------------------------------------- weeds

def building_rects(lay):
    out = []
    for b in lay["buildings"]:
        f = math.radians(b["facing"])
        front = Vector((math.sin(f), math.cos(f)))
        along = Vector((math.cos(f), -math.sin(f)))
        out.append((Vector(b["center"]), along, front, b["size"][0] / 2, b["size"][1] / 2))
    return out


def in_building(p, rects):
    q = Vector(p)
    for c, al, fr, hw, hd in rects:
        r = q - c
        if abs(r.dot(al)) < hw - 0.05 and abs(r.dot(fr)) < hd - 0.05:
            return True
    return False


def on_road(p, roads, skip=None):
    for r in roads:
        if r is skip:
            continue
        half = r["width"] / 2 - 0.1
        if NL.poly_dist(p, r["polyline"]) < half:
            return True
    return False


def walk(polyline, step_fn, rng):
    """Yield (point, tangent, normal-left) every step_fn() metres along a polyline."""
    segs = []
    for i in range(len(polyline) - 1):
        a, b = Vector(polyline[i]), Vector(polyline[i + 1])
        if (b - a).length > 1e-6:
            segs.append((a, b))
    s = step_fn() * rng.random()
    for a, b in segs:
        L = (b - a).length
        d = (b - a) / L
        while s < L:
            yield a + d * s, d, Vector((-d.y, d.x))
            s += step_fn()
        s -= L


def weed_tuft(mb, rng, p, hmin, hmax, grass_bias=0.5, n=2):
    h = rng.uniform(hmin, hmax)
    q = NL.PLANT_GRASS if rng.random() < grass_bias else NL.PLANT_WEEDS
    NL.tuft(mb, rng, (p[0], p[1], 0.0), h, h * rng.uniform(0.9, 1.3), NL.QUAD[q], n=n)


def build_weeds(lay, M):
    wlib.reset_scene()
    mb = NL.MB()
    rng = random.Random("nature:weeds")
    rects = building_rects(lay)
    core = lay["bounds"]["core"]
    roads = [r for r in lay["roads"] if r.get("zone", "core") == "core"]
    all_roads = lay["roads"]

    def in_core(p):
        return core[0] - 5 < p[0] < core[2] + 5 and core[1] - 5 < p[1] < core[3] + 5
    # 1) railway: both sides of the board fence, and the ballast shoulders / lot edges inside the core
    for f in lay["railway"]["fence"]:
        for side in (-1, 1):
            for p, d, n in walk(f["polyline"], lambda: rng.uniform(0.35, 0.7), rng):
                q = p + n * side * rng.uniform(0.15, 0.6)
                if on_road(tuple(q), all_roads):
                    continue
                # low near the fence (review 2026-12-09: tall tufts hid the fence foot and the rails in the mound view, W§3.5)
                weed_tuft(mb, rng, q, 0.15, 0.45, 0.55)
    rw = lay["railway"]["polyline"]
    for off, (hmin, hmax), step in ((4.6, (0.15, 0.45), (0.6, 1.1)), (-4.6, (0.15, 0.45), (0.6, 1.1)),
                                    (3.4, (0.12, 0.35), (1.5, 3.5)), (-3.4, (0.12, 0.35), (1.5, 3.5))):
        for p, d, n in walk(rw, lambda: rng.uniform(*step), rng):
            if not (-75 < p.x < 85 and 30 < p.y < 175):
                continue
            q = p + n * (off + rng.uniform(-0.4, 0.4))
            if on_road(tuple(q), all_roads):
                continue
            weed_tuft(mb, rng, q, hmin, hmax, 0.6)
    # 2) empty lots: tall margin band + scattered floor tufts (the lot floor itself is Nature_Ground)
    for lot in lay["lots"]:
        if lot["use"] != "empty_lot":
            continue
        poly = [tuple(p) for p in lot["outline"]]
        if NL.signed_area(poly) < 0:
            poly = poly[::-1]
        closed = poly + [poly[0]]
        for p, d, n in walk(closed, lambda: rng.uniform(0.3, 0.55), rng):
            q = p + n * rng.uniform(0.15, 0.9)
            weed_tuft(mb, rng, q, 0.4, 1.05, 0.5)
        xs = [p[0] for p in poly]
        ys = [p[1] for p in poly]
        area = abs(NL.signed_area(poly))
        for k in range(int(area / 1.4)):
            q = (rng.uniform(min(xs), max(xs)), rng.uniform(min(ys), max(ys)))
            if NL.inside(q, poly):
                weed_tuft(mb, rng, q, 0.15, 0.6, 0.55)
    # 3) gutters and wall feet along the core roads (back of the pavement where there is one)
    for r in roads:
        for side, sg in (("sidewalk_left", 1), ("sidewalk_right", -1)):
            sw = r.get(side)
            off = r["width"] / 2 + (sw["width"] if sw else 0.0) + 0.08
            for p, d, n in walk(r["polyline"], lambda: rng.uniform(2.0, 6.5), rng):
                q = p + n * sg * off
                tq = tuple(q)
                if not in_core(tq) or on_road(tq, all_roads, skip=r) or in_building(tq, rects):
                    continue
                if NL.inside(tq, M.outline) and M.d_wall(tq) > 0.4:
                    continue
                for k in range(rng.randint(1, 3)):
                    qq = q + d * rng.uniform(-0.4, 0.4) + n * sg * rng.uniform(-0.05, 0.12)
                    weed_tuft(mb, rng, qq, 0.12, 0.42, 0.65)
    ob = mb.to_object("Nature_Weeds")
    wlib.export_fbx(os.path.join(wlib.WORLD_DIR, "Nature_Weeds.fbx"), [ob])
    return {"tris": mb.tris()}


if __name__ == "__main__":
    lay = wlib.load_layout()
    wlib.log("Nature_Ground", build_ground(lay))
    wlib.log("Nature_Weeds", build_weeds(lay, NL.Mound(lay)))
