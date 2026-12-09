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


def weed_clump(mb, rng, p, h, z=0.0, away=None, flat=0.35, moss=False, tall_ok=True):
    """August weed clump (RESEARCH 3.4 / 5 item 13): 2 crossed upright cards of one species, 1-2 cards splayed outwards
    (fanning silhouette; `away` = 2D direction to lean to, e.g. away from a wall), sometimes a flat rosette or moss card on
    the ground. Species by height: dokudami / crabgrass low, foxtail / mugwort mid, fleabane tall. Normals point up (lit like
    the ground). Cards sink 3 cm so they never float on slopes."""
    if h < 0.22:
        cell = rng.choice((NL.W_CRAB, NL.W_CRAB, NL.W_DOKUDAMI, NL.W_DRY))
    elif h < 0.42 or not tall_ok:
        cell = rng.choice((NL.W_CRAB, NL.W_FOXTAIL, NL.W_FOXTAIL, NL.W_MUGWORT, NL.W_DOKUDAMI, NL.W_DRY))
    else:
        cell = rng.choice((NL.W_FOXTAIL, NL.W_FLEABANE, NL.W_MUGWORT, NL.W_DRY, NL.W_FLEABANE))
    mat = "IW_Nature_WeedAtlas"
    base = Vector((p[0], p[1], z - 0.03))
    a0 = rng.uniform(0, math.pi)
    for i in range(2):
        a = a0 + math.pi / 2 * i
        w = h * rng.uniform(0.9, 1.3)
        NL.card(mb, base, (math.cos(a), math.sin(a), rng.uniform(-0.12, 0.12)), w, h * rng.uniform(0.9, 1.1), NL.WEED[cell], mat,
                roll=rng.uniform(-0.12, 0.12), anchor=0.0, ln=(0.25 * math.cos(a), 0.25 * math.sin(a), 1.0))
    for k in range(rng.randint(1, 2)):
        if away is not None and k == 0:
            dirv = Vector((away[0], away[1], 0)).normalized()
            dirv = Vector((dirv.x + rng.uniform(-0.5, 0.5), dirv.y + rng.uniform(-0.5, 0.5), 0)).normalized()
        else:
            t = rng.uniform(0, 2 * math.pi)
            dirv = Vector((math.cos(t), math.sin(t), 0))
        tilt = rng.uniform(0.6, 1.0)  # 35-55 deg from vertical
        up = (Vector((0, 0, 1)) * math.cos(tilt) + dirv * math.sin(tilt)).normalized()
        side = Vector((-dirv.y, dirv.x, 0))
        n_ = up.cross(side).normalized()
        c2 = cell if rng.random() < 0.6 else rng.choice((NL.W_CRAB, NL.W_DRY, NL.W_FOXTAIL))
        hh = h * rng.uniform(0.6, 0.85)
        NL.card(mb, base + dirv * 0.03, n_, hh * rng.uniform(0.9, 1.2), hh, NL.WEED[c2], mat, anchor=0.0, up_hint=tuple(up),
                ln=(0.3 * dirv.x, 0.3 * dirv.y, 1.0))
    if rng.random() < flat:
        q = NL.W_MOSS if moss and rng.random() < 0.6 else NL.W_ROSETTE
        s_ = h * rng.uniform(0.9, 1.5) if q == NL.W_ROSETTE else rng.uniform(0.18, 0.35)
        ground_card(mb, rng, (p[0] + rng.uniform(-0.05, 0.05), p[1] + rng.uniform(-0.05, 0.05)), z, s_, s_ * rng.uniform(0.7, 1.0), q)


def ground_card(mb, rng, p, z, w, l, cell, along=None):
    """Flat cutout card on the ground (moss in joints, rosettes), 12 mm up, one-sided (seen from above only)."""
    if along is None:
        t = rng.uniform(0, 2 * math.pi)
        along = (math.cos(t), math.sin(t))
    d = Vector((along[0], along[1], 0)).normalized()
    s = Vector((-d.y, d.x, 0))
    c = Vector((p[0], p[1], z + 0.012))
    pts = [c - d * l / 2 - s * w / 2, c + d * l / 2 - s * w / 2, c + d * l / 2 + s * w / 2, c - d * l / 2 + s * w / 2]
    u0, v0, u1, v1 = NL.WEED[cell]
    NL.quad_pts(mb, pts, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], "IW_Nature_WeedAtlas", (0.0, 0.0, 1.0), double=False)


def weed_tuft(mb, rng, p, hmin, hmax, grass_bias=0.5, n=2):
    """Railway and empty-lot tufts: a grass card pair (PlantAtlas) or a species clump (WeedAtlas)."""
    h = rng.uniform(hmin, hmax)
    if rng.random() < grass_bias * 0.6:
        q = NL.PLANT_GRASS if rng.random() < grass_bias else NL.PLANT_WEEDS
        NL.tuft(mb, rng, (p[0], p[1], 0.0), h, h * rng.uniform(0.9, 1.3), NL.QUAD[q], n=n)
    else:
        weed_clump(mb, rng, p, h, flat=0.2)


def ground_z(p, roads):
    """Street-level height at p: the pavement top (kerb_height) where p lies on a raised pavement, else 0 (W§ streets)."""
    for r in roads:
        pl = r["polyline"]
        half = r["width"] / 2
        best = None
        for i in range(len(pl) - 1):
            dd = NL.seg_dist(p, pl[i], pl[i + 1])
            if best is None or dd < best[0]:
                best = (dd, i)
        dd, i = best
        if dd < half:
            return 0.0
        a, b = pl[best[1]], pl[best[1] + 1]
        side = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
        sw = r.get("sidewalk_left" if side > 0 else "sidewalk_right")
        if sw and half < dd < half + sw["width"] - 0.02:
            return float(sw.get("kerb_height", 0.15))
    return 0.0


def build_weeds(lay, M):
    """Nature_Weeds (U1): railway and empty lots as before (clumps richer), plus the RESEARCH 5 item 13 edges in the core:
    block-wall feet (layout walls and the buildings owner's front-yard walls), road edges without pavement, kerb feet in the
    gutter (small tufts + moss in the joints), the back of the pavement, and the bases of the utility poles. About one clump
    group per 1-3 m along every edge; heights 0.1-0.6 m."""
    wlib.reset_scene()
    mb = NL.MB()
    rng = random.Random("nature:weeds")
    rects = building_rects(lay)
    core = lay["bounds"]["core"]
    roads = [r for r in lay["roads"] if r.get("zone", "core") == "core"]
    all_roads = lay["roads"]
    stats = {}

    def count(k):
        stats[k] = stats.get(k, 0) + 1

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
                count("railway")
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
            count("railway")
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
            count("lots")
        xs = [p[0] for p in poly]
        ys = [p[1] for p in poly]
        area = abs(NL.signed_area(poly))
        for k in range(int(area / 1.4)):
            q = (rng.uniform(min(xs), max(xs)), rng.uniform(min(ys), max(ys)))
            if NL.inside(q, poly):
                weed_tuft(mb, rng, q, 0.15, 0.6, 0.55)
                count("lots")

    def group(q, away, hmin, hmax, z=0.0, spread=0.35, nmin=1, nmax=3, moss=False, tall_ok=True, tag="edge"):
        tq = (q.x, q.y)
        if not in_core(tq) or in_building(tq, rects):
            return
        along = Vector((-away[1], away[0]))
        for k in range(rng.randint(nmin, nmax)):
            qq = q + along * rng.uniform(-spread, spread) + Vector(away) * rng.uniform(-0.02, 0.06)
            h = rng.uniform(hmin, hmax) * (1.0 if k == 0 else rng.uniform(0.55, 0.9))
            weed_clump(mb, rng, (qq.x, qq.y), h, z=z, away=away, moss=moss, tall_ok=tall_ok)
        count(tag)
    # 3) walls: layout walls (both faces of solid walls; under chain-link / steel fences) and the front-yard block walls
    for w in lay["walls"]:
        k = w["kind"]
        if k in ("board", "hoarding"):
            continue
        faces = (0.0,) if k in ("chainlink", "steel_fence", "guardrail") else (-0.13, 0.13)
        for p, d, n in walk(w["polyline"], lambda: rng.uniform(1.0, 2.6), rng):
            for off in faces:
                if len(faces) == 2 and rng.random() < 0.35:
                    continue
                q = p + n * off
                away = tuple(n * (1 if off >= 0 else -1)) if off else (n.x, n.y)
                if on_road((q.x, q.y), all_roads):
                    continue
                group(q, away, 0.12, 0.6 if k in ("chainlink", "steel_fence") else 0.45, z=ground_z((q.x, q.y), roads), tag="walls")
    for a, b, nrm, kind in NL.front_wall_lines(lay):
        if kind == "return":
            continue
        for p, d, n in walk([a, b], lambda: rng.uniform(1.0, 2.8), rng):
            q = p + Vector(nrm) * rng.uniform(0.03, 0.1)
            if on_road((q.x, q.y), all_roads):
                continue
            group(q, nrm, 0.10, 0.45, z=ground_z((q.x, q.y), roads), moss=True, tag="yard_walls")
    # 4) road edges: lanes without pavement (asphalt meets walls / lots), the kerb foot in the gutter (small tufts, moss in the
    #    joints) and the back of the pavement
    for r in roads:
        half = r["width"] / 2
        for side, sg in (("sidewalk_left", 1), ("sidewalk_right", -1)):
            sw = r.get(side)
            raised = sw is not None and sw.get("kerb_height", 0.15) > 0.05
            edges = []
            if sw:
                edges.append(("back", half + sw["width"] + 0.08, (1.2, 3.0), (0.12, 0.5), 0.0, False))
                if raised:
                    edges.append(("kerb", half + 0.05, (1.6, 4.0), (0.08, 0.25), 0.0, True))
            else:
                edges.append(("edge", half + 0.06, (1.0, 2.6), (0.10, 0.45), 0.0, True))
            for tag, off, step, hr, z, moss in edges:
                for p, d, n in walk(r["polyline"], lambda: rng.uniform(*step), rng):
                    q = p + n * sg * off
                    tq = (q.x, q.y)
                    if not in_core(tq) or on_road(tq, all_roads, skip=r) or in_building(tq, rects):
                        continue
                    if NL.inside(tq, M.outline) and M.d_wall(tq) > 0.4:
                        continue
                    away = (n.x * -sg, n.y * -sg) if tag == "kerb" else (n.x * sg, n.y * sg)
                    if tag == "kerb":
                        if rng.random() < 0.45:   # moss / algae strip along the kerb foot (joint), no tuft
                            ground_card(mb, rng, (q.x - n.x * sg * 0.02, q.y - n.y * sg * 0.02), 0.0, rng.uniform(0.10, 0.2),
                                        rng.uniform(0.35, 0.8), NL.W_MOSS, along=(d.x, d.y))
                            count("kerb_moss")
                            continue
                        group(q, away, hr[0], hr[1], z=z, spread=0.2, nmin=1, nmax=2, moss=True, tall_ok=False, tag="kerb")
                    else:
                        group(q, away, hr[0], hr[1], z=z, moss=moss, tag=tag)
    # 5) utility pole bases: a ring of small clumps where the pole meets the ground
    for pole in lay["poles"]:
        x, y = pole["pos"]
        if not in_core((x, y)) or rng.random() < 0.15:
            continue
        z = ground_z((x, y), roads)
        for k in range(rng.randint(2, 4)):
            a = rng.uniform(0, 2 * math.pi)
            rr = rng.uniform(0.2, 0.3)
            q = (x + math.cos(a) * rr, y + math.sin(a) * rr)
            weed_clump(mb, rng, q, rng.uniform(0.1, 0.4), z=z, away=(math.cos(a), math.sin(a)), moss=True)
        count("poles")
    ob = mb.to_object("Nature_Weeds")
    wlib.export_fbx(os.path.join(wlib.WORLD_DIR, "Nature_Weeds.fbx"), [ob])
    wlib.log("Nature_Weeds groups", stats)
    return {"tris": mb.tris(), "groups": stats}


if __name__ == "__main__":
    lay = wlib.load_layout()
    wlib.log("Nature_Ground", build_ground(lay))
    wlib.log("Nature_Weeds", build_weeds(lay, NL.Mound(lay)))
