"""roofs.py - the roofs other modules ask for: gable_roof_on / roofs_on (gable, hip, half hip, hip-and-gable, mono-pitch over any rectangle, cut where they meet), pent_roof
(lean-to roofs and canopies on a wall), add_roof (the roof the layout names), flat roofs with parapet, downpipes, solar water heaters and what stands on the flat roofs
(roof_kit). roof_shape.py finds the planes, roof_cover.py lays the tiles, roof_edge.py makes eaves and gutters. Contracts: Design/AssetQuality/buildings/MODULES.md."""
import math
import random

import backdrop_kit
import wlib

from .core import (CTX, FILL, M, MB, T, U, V, Z, add, cross, dmb, dot, era_of, fbox, fill_on, mul, newell, norm, offset_convex, own_rng, pipe4, rect,
                   seed_of, sub, tube, world_to_local_dir)
from .walls import free_spot, wall_mat_of
from .signs import SIGNS
from .roof_cover import JC, JP, JT, ROOF_STYLE, GLAZED, WAVES, eave_outs, end_tile, eave_tiles, flat_courses, juv, metal_ridge, pantiles, sheets, tile_ridge, verge_tiles, DARK
from .roof_edge import (snow_guards, wall_pipe, pipe_run, ring, barge, downpipe, drip_edge, eave_box, edge_u, flashing, gutter as hang_gutter, hip_rafter, plane_z, slope_quad, suv, upright_quad, verge_trim)
from .roof_shape import Face, Plan, meet, plan_of, roof_look, tan_of
from .roof_cover import Slope, clip2

M("IW_Roof_Flat", (0.85, 0.85, 0.84), T("FlatRoof"), None, 0.05, tiling=(0.125, 0.125))
M("IW_Roof_FlatGreen", (0.50, 0.68, 0.56), T("FlatRoof"), None, 0.12, tiling=(0.125, 0.125), note="urethane coat on a flat roof, green")
M("IW_Roof_FlatSilver", (0.98, 0.99, 1.00), T("FlatRoof"), None, 0.20, tiling=(0.125, 0.125), note="waterproofing with a silver top coat")
M("IW_Bldg_SolarCollector", (0.30, 0.34, 0.40), None, None, 0.75, 0.2, note="solar water heater collector glazing (太陽熱温水器)")

ROOF_MAT = {"grey": "IW_Roof_TileGrey", "dark_grey": "IW_Roof_TileDark", "blue_glazed": "IW_Roof_TileBlue",
            "dark_metal": "IW_Roof_MetalDark"}


def rainpipe(mb, F, a, ztop):
    """Downpipe of a flat roof at a on facade F: outlet, hopper, 75 mm pipe with clamps, shoe or collar at the foot. ztop = top of the parapet."""
    wall_pipe(dmb(mb), F, a, ztop, _look_of("IW_Roof_MetalDark", None, {}), own_rng("rainpipe", round(a, 2), round(ztop, 2), round(F.n[0], 1)))


def extrude_down(mb, top, t, mat, basis, keep_edge):
    """Slab from a top polygon (CCW from above), thickness t straight down; side faces only where keep_edge(i)."""
    bot = [(p[0], p[1], p[2] - t) for p in top]
    mb.poly(top, mat, basis=basis)
    mb.poly(bot[::-1], mat)
    for i in range(len(top)):
        if not keep_edge(i):
            continue
        a, b = top[i], top[(i + 1) % len(top)]
        mb.poly([bot[i], bot[(i + 1) % len(top)], b, a], mat)


def slope_basis(pts):
    e = norm(sub(pts[1], pts[0]))
    n = newell(pts)
    return (e, norm(cross(n, e)))


# =============================================================================================== pitched roofs
WAYS = []           # the ways one can walk or drive, once: [(x0, y0, x1, y1)]


def near_way(S, u, reach=13.0):
    """True when somebody on a way sees the slope S at u from near: a way within `reach` metres on the side the slope looks to."""
    if CTX.xf is None:
        return True
    if not WAYS:
        L = wlib.load_layout()
        for line in [r["polyline"] for r in L["roads"]] + [L["walk_route"], L["walk_route_2"]]:
            WAYS.extend((p[0], p[1], q[0], q[1]) for p, q in zip(line[:-1], line[1:]))
    rot, cx, cy = CTX.xf; c, s = math.cos(rot), math.sin(rot)
    p = S.P(u, 0.0); x, y = cx + p[0] * c - p[1] * s, cy + p[0] * s + p[1] * c
    dx, dy = -(S.g[0] * c - S.g[1] * s), -(S.g[0] * s + S.g[1] * c)
    for x0, y0, x1, y1 in WAYS:
        ax, ay = x1 - x0, y1 - y0; l2 = ax * ax + ay * ay
        t = min(1.0, max(0.0, ((x - x0) * ax + (y - y0) * ay) / l2)) if l2 > 0 else 0.0
        vx, vy = x0 + ax * t - x, y0 + ay * t - y
        if math.hypot(vx, vy) < reach and vx * dx + vy * dy > -0.5:
            return True
    return False


def looks_north(S):
    """True when the slope falls to the north (moss, no sun). [4.3]"""
    rot = CTX.xf[0] if CTX.xf else 0.0
    return -(S.g[0] * math.sin(rot) + S.g[1] * math.cos(rot)) > 0.35


def _cover(mb, det, f, look, r, steps):
    """Tiles, slates or sheets of one plane, its eave row and its verges."""
    S, st = f.S, look.style
    north, age = looks_north(S), look.age
    us = [p[0] for q in f.polys for p in q]
    u0, u1 = min(us), max(us)
    vl, vr = [any(v[1] == sg and v[2] < 0.01 for v in f.verges) for sg in (-1, 1)]
    if st == "jtile":
        if look.mat in GLAZED:                                                  # a glaze keeps its colour: even tone, little lichen
            age *= 0.55
        pitch, phase = JP, u0
        if (vl and vr) or u1 - u0 < 4.0:                                        # both edges finished: a whole number of tiles
            pitch = min(0.276, max(0.254, (u1 - u0) / max(1, round((u1 - u0) / JP))))
            phase = u0 if vl else u1 - pitch * math.ceil((u1 - u0) / pitch)
        outs = eave_outs(r, age)
        polys = [[(u, w if w > 1e-6 else -0.02) for u, w in q] for q in f.polys]
        H = WAVES[look.wave]
        pantiles(mb, S, polys, look.mat, r, age, north, phase, pitch, steps, outs=outs if f.eaves else None, H=H)
        for run in f.eaves:
            eave_tiles(mb, S, run[0], run[1], look.mat, r, age, phase, pitch, JT if steps else 0.0, outs, H=H)
        for u, side, w0, w1, gap in f.verges:
            verge_tiles(mb, S, u, side, w0, w1, look.mat, r, age, north)
        if age > 0.6 and not steps:                                             # single tiles put back or in later: another tone, a little crooked
            odd_tiles(mb, S, f.polys, look.mat, r, phase, pitch, H)
        return
    cap = look.cap
    if st == "slate":
        mossy = north and age > 0.4                                             # moss: north slopes of old roofs, mostly the lower half
        flat_courses(mb, S, f.polys, look.mat, r, 0.182, 20, 0.91, 3.64,
                     own_rows=lambda j: range(14, 20) if mossy and r.random() < 0.85 - 0.05 * j else range(0, 14))
    elif st == "ftile":
        flat_courses(mb, S, f.polys, look.mat, r, 0.280, 10, 0.306, 3.06, step=0.022 if steps else 0.0, h0=0.020)
        for run in f.eaves:
            a, b = run[0], run[1]; h = 0.042 if steps else 0.020
            mb.poly_n([S.P(a, 0, -0.012), S.P(b, 0, -0.012), S.P(b, 0, h), S.P(a, 0, h)], mul(S.s, -1), look.mat, [(a, 0.0), (b, 0.0), (b, 0.03), (a, 0.03)])
    else:
        kind = look.sheet
        ph = u0 + 0.03
        n = {"seam": 0.355, "bar": 0.418}.get(kind)
        if n:                                                                   # pans of one width between the verges
            k = max(1, round((u1 - u0 - 0.06) / n)); n = min(n * 1.12, max(n * 0.88, (u1 - u0 - 0.06) / k))
        sheets(mb, S, f.polys, look.mat, r, kind, ph, age, n, over=f.over + 0.05)
        if kind == "fold":
            for run in f.eaves:                                                 # the closed end of the folds, set back in the shade
                mb.poly_n([S.P(run[0], 0.09, 0.0), S.P(run[1], 0.09, 0.0), S.P(run[1], 0.09, 0.094), S.P(run[0], 0.09, 0.094)], mul(S.s, -1), "IW_Bldg_SteelDark")
        elif kind == "wave":
            for run in f.eaves:                                                 # the filler strip in the hollows of corrugated sheets
                mb.poly_n([S.P(run[0], 0.035, -0.013), S.P(run[1], 0.035, -0.013), S.P(run[1], 0.035, 0.024), S.P(run[0], 0.035, 0.024)], mul(S.s, -1), "IW_Bldg_SteelDark")
    if not (st == "metal" and look.sheet in ("fold", "wave")) and st != "ftile":
        for run in f.eaves:
            drip_edge(mb, S, run, cap if st == "slate" else look.mat)
    for u, side, w0, w1, gap in f.verges:
        if st == "ftile":
            verge_trim(mb, S, u, side, w0, w1, look.mat, h=0.085, top=0.055)
        else:
            verge_trim(mb, S, u, side, w0, w1, cap if st == "slate" else look.mat, h=0.045 if look.sheet != "fold" else 0.12,
                       **({"fold": dict(rise=0.108, top=0.13), "wave": dict(rise=0.036, top=0.07)}.get(look.sheet, {}) if st == "metal" else {}))


def odd_tiles(mb, S, polys, mat, r, phase, pitch, H):
    """A few single tiles that lie differently: replaced ones in another tone, one that has slipped."""
    big = max(polys, key=lambda q: abs(sum(q[i][0] * q[(i + 1) % len(q)][1] - q[(i + 1) % len(q)][0] * q[i][1] for i in range(len(q)))))
    u0, u1, w0, w1 = min(p[0] for p in big), max(p[0] for p in big), min(p[1] for p in big), max(p[1] for p in big)
    used = set()
    for _ in range(r.randrange(2, 6)):
        k, j = int(r.uniform(0, (u1 - u0) / pitch)), int(r.uniform(2, (w1 - w0) * S.k / JC - 2))
        if used & {(k, j - 1), (k, j), (k, j + 1)}:
            continue
        used.add((k, j))
        x0, v0 = phase + k * pitch, j * JC + r.uniform(-0.03, 0.0)
        q = [(x0 + a, (v0 + b) / S.k) for a, b in ((0.004, 0.0), (pitch - 0.004, 0.0), (pitch - 0.004, JC), (0.004, JC))]
        if not all(_in_poly(big, *p) for p in q):
            continue
        slot, row = r.choice((0, 2, 9, 4)), r.randrange(8)
        pantiles(mb, S, [q], mat, _Fixed(slot, row), 0.0, False, x0, pitch, 0, lift=0.011, H=H)


class _Fixed:
    """Stands in for a random row where one tile takes a given place of the picture."""

    def __init__(self, slot, row):
        self.slot, self.row = slot, row

    def choice(self, _):
        return self.slot

    def randrange(self, _):
        return self.row


def _in_poly(q, u, w):
    s = [(q[(i + 1) % len(q)][0] - q[i][0]) * (w - q[i][1]) - (q[(i + 1) % len(q)][1] - q[i][1]) * (u - q[i][0]) for i in range(len(q))]
    return all(x > 0 for x in s) or all(x < 0 for x in s)


def _lines(mb, det, p, look, r):
    """Ridges, hips, valleys and the flashing against walls."""
    J = look.style == "jtile"
    for kind, a, b, tan, ea, eb in p.lines:
        if kind == "ridge":
            if J:
                n = look.layers
                stretch = lambda q, o, e: add(q, mul(norm(sub(q, o)), 0.02)) if e == "gable" else (add(q, mul(norm(sub(q, o)), 0.05)) if e == "roof" else q)  # noqa: E731
                a2, b2 = stretch(a, b, ea), stretch(b, a, eb)
                ends = "".join(k for k, e in (("a", ea), ("b", eb)) if e in ("gable", "open"))
                N = 1 if not p.dip else max(4, int(math.sqrt(dot(sub(b2, a2), sub(b2, a2))) / 1.06))           # a sagging ridge: pieces of four caps
                pts = [add(mul(a2, 1 - i / N), mul(b2, i / N)) for i in range(N + 1)]
                if p.dip:
                    L2 = dot(sub(b, a), sub(b, a)); pts = [add(q, (0, 0, -p.dip(dot(sub(q, a), sub(b, a)) / L2))) for q in pts]
                for i in range(N):
                    top = tile_ridge(mb, pts[i], pts[i + 1], look.mat, r, look.age, layers=n, tan=tan,
                                     ends="".join(k for k in ends if k == "a" and i == 0 or k == "b" and i == N - 1))
                size = (0.24 + 0.034 * n) * look.crest
                for q, o, e in ((a2, b2, ea), (b2, a2, eb)):
                    if e == "gable" or e == "hip" and n >= 3:
                        d = norm(sub(q, o))
                        end_tile(mb, add(add(q, mul(d, 0.045 if e == "gable" else 0.02)), (0, 0, 0.012 - 0.35 * tan * 0.1)), d, max(size, top + 0.075), look.mat, r, look.oni)
            elif look.style == "ftile":
                tile_like_cap(mb, a, b, look, tan, r, ea, eb)
            else:
                metal_ridge(mb, a, b, look.cap if look.style == "slate" else look.mat_cap, tan, det, lift=max(0.012, _high(look)), w=0.15 if _high(look) > 0.06 else 0.105)
        elif kind == "hip":
            d = norm(sub(b, a))
            t = abs(tan) / math.sqrt(2)                                         # the slopes fall away from a hip less steeply than from a ridge
            if J:
                n = max(1, look.layers - 1) if look.layers > 1 else 1
                a2 = add(a, mul(d, 0.10))
                top = tile_ridge(mb, a2, b, look.mat, r, look.age, layers=min(n, 3), w0=0.205, cap=0.074, tan=t, ends="a")
                if ea != "wall":
                    end_tile(mb, add(add(a2, mul(norm((d[0], d[1], 0)), -0.05)), (0, 0, -0.012)), mul(d, -1), (0.19 + 0.03 * min(n, 3)) * look.crest, look.mat, r, look.oni if look.oni != "scroll" else "arch")
            elif look.style == "ftile":
                tile_like_cap(mb, a, b, look, t, r, "gable", "hip")
            else:
                metal_ridge(mb, a, b, look.cap if look.style == "slate" else look.mat_cap, t, det, w=0.095, ends="a", lift=max(0.012, _high(look)))
        elif kind == "rake":                                                    # 降り棟 of the hip-and-gable roof: the hip goes on along the small gable
            if J:
                d = norm(sub(b, a))
                tile_ridge(mb, add(a, mul(d, -0.06)), add(b, mul(d, -0.10)), look.mat, r, look.age, layers=max(1, min(look.layers - 1, 3)), w0=0.205, cap=0.074, tan=0.0, ends="a")
        elif kind == "valley":                                                  # 谷樋: a folded sheet under the tiles, tiles cut back 7 cm on both sides
            for S in (ea, eb):
                pa, pb = S.uw(a[0], a[1]), S.uw(b[0], b[1])
                dx, dy = pb[0] - pa[0], pb[1] - pa[1]; l = math.hypot(dx, dy); nx, ny = -dy / l, dx / l
                o = ea if S is eb else eb                                       # to the side where S is the higher one
                m = S.P((pa[0] + pb[0]) / 2 + nx * 0.2, (pa[1] + pb[1]) / 2 + ny * 0.2)
                if o.z(m[0], m[1]) > S.z(m[0], m[1]):
                    nx, ny = -nx, -ny
                q = [S.P(pa[0], pa[1], 0.004), S.P(pb[0], pb[1], 0.004), S.P(pb[0] + nx * 0.24, pb[1] + ny * 0.24, 0.004), S.P(pa[0] + nx * 0.24, pa[1] + ny * 0.24, 0.004)]
                mb.poly_n(q, S.n, look.valley)
        elif kind == "wall":
            S = eb
            pa, pb = S.uw(a[0], a[1]), S.uw(b[0], b[1])
            level = abs(pa[1] - pb[1]) < 0.02
            lift = {"jtile": 0.062, "ftile": 0.045}.get(look.style, 0.03)
            if look.style == "metal" and look.sheet == "fold":
                lift = 0.11
            run = None
            if level:
                run = mul(S.s, -1)
            if J and level and look.layers > 1:                                 # two flat tiles and lime under the metal
                off = mul(norm((ea[0], ea[1], 0)), 0.055)
                side = norm((ea[0], ea[1], 0.0))
                z0 = JB_TOP
                half_ridge(mb, a, b, side, look, r, z0, S.tan)
                lift = z0 + 0.062
                flashing(mb, a, b, ea, look.flash, up=0.09, apron=0.10, lift=lift, run=norm(add(side, (0, 0, -0.18))))
                continue
            flashing(mb, a, b, ea, look.flash, lift=lift * S.k, run=run, up=0.09, apron=0.10)


def _high(look):
    """How high the folds, waves or seams of a sheet stand over the plane: what lies on it has to clear them."""
    return {"fold": 0.102, "wave": 0.030, "bar": 0.034, "seam": 0.022}.get(look.sheet, 0.012) if look.style == "metal" else 0.0


JB_TOP = 0.052


def half_ridge(mb, a, b, side, look, r, z, tan):
    """のし瓦 against a wall: lime in the hollows and two flat courses that slope away from it."""
    from .roof_cover import NOSHI, bar_along
    row = r.randrange(8)
    bar_along(mb, a, b, side, Z, 0.0, 0.085, z - 0.16 * tan - 0.055, z + 0.004, "IW_Bldg_RoofPlaster", skip="tbl", ends="ab")
    for j in range(2):
        bar_along(mb, a, b, side, Z, 0.0, 0.125 - 0.012 * j, z + 0.028 * j, z + 0.018 + 0.028 * j, look.mat, lambda t, k, j=j: juv(NOSHI, 0.04 + 0.3 * j + 0.26 * k, t / 0.265 + row + 0.13 * j),
                  skip="l", ends="ab")
        if not j:
            bar_along(mb, a, b, side, Z, 0.0, 0.095, z + 0.018, z + 0.028, look.mat, lambda t, k: juv(DARK, 0.1 + 0.3 * k, t / 0.265 + row), skip="tbl")


def tile_like_cap(mb, a, b, look, tan, r, ea, eb):
    """Ridge of flat tile roofs: one angled cap, a joint every 300 mm in the picture."""
    metal_ridge(mb, a, b, look.mat_cap, tan, None, w=0.125, box=0.045, lift=0.045)


def build_plan(mb, p, look, r, gutter=True, pipes=None, z_foot=0.0, steps=None, wall_mat=None, tri=True):
    """Makes the parts of a finished plan. See gable_roof_on for the arguments."""
    out = MB()
    det = dmb(mb) if CTX.det is not None else out
    drops = []
    _settle(p, look, r)
    for f in p.faces:
        if not f.polys:
            continue
        S = f.S
        n = steps
        if n is None:                                                           # single stepped tiles where the edge hangs low and a way runs near
            mid = sum(sum(e[:2]) for e in f.eaves) / (2 * len(f.eaves)) if f.eaves else 0.0
            n = min(7, int(max(q[1] for g in f.polys for q in g) * S.k / JC + 0.999)) if S.o[2] < 3.8 and f.eaves and near_way(S, mid) else 0
        _cover(out, det, f, look, r, n)
        zbox = None
        for run in f.eaves:
            gaps = [0.0, 0.0]
            for u, side, w0, w1, gap in f.verges:
                if w0 < 0.01 and abs(u - run[0 if side < 0 else 1]) < 0.02:
                    gaps[0 if side < 0 else 1] = gap
            z = eave_box(out, det, S, run, f.over, look, gaps)
            if look.eave == "box" and f.over >= 0.16:
                zbox = z
            if look.eave == "open":
                for k, sg in ((0, 1), (1, -1)):
                    if run[4 + k] == "hip" and run[2 + k] > 0 and k == 0:
                        hip_rafter(det, S, run[0], run[2], f.over)
            if gutter:
                crown = run[4] == "crown" and run[5] == "crown" and pipes is not False
                k = int(r.random() < 0.5) if crown else 0
                where = [] if pipes is False else [((run[1] - 0.16) if k else (run[0] + 0.16), None)] if crown else _pipe_places(p, f, run, gaps, pipes, r)
                tops = hang_gutter(det, S, run, (run[4], run[5]), look, r, drops=[w[0] for w in where], over=f.over)
                if crown:
                    _crown_pipe(det, p, f, run, k, tops[0][1], look)
                    continue
                for (u, top), (_, zf) in zip(tops, where):
                    drops.append((S, u, top, f.over, z_foot if zf is None else zf))
        wall_w = [(f.over, True)] + [(f.over + 0.91 * k, False) for k in range(1, 12)]
        for u, side, w0, w1, gap in f.verges:
            barge(out, det, S, u, side, w0, w1, look, gap, f.over, zbox if w0 < 0.01 and f.eaves else None,
                  [q for q in wall_w if q[0] < w1 - 0.3] + [(w1 - 0.05, True)] if look.eave == "open" else (), f.lean.get(side, 0.0))
        if hasattr(f, "high"):
            _high_edge(out, f, look)
    _lines(out, det, p, look, r)
    if tri and wall_mat:
        for g in p.gables:
            out.poly(g, wall_mat)
    for S, u, top, over, zf in drops:
        if top[2] - zf > 0.6:
            downpipe(det, S, u, top, over, zf, look, r)
    if look.snow and CTX.det is not None:
        for f in p.faces:
            if f.polys and f.eaves and f.over > 0.1 and f.S.o[2] > 3.8:
                snow_guards(det, f.S, f.polys, f.over, look.style, look.mat if look.style == "jtile" else look.cap, r)
    mb.append(out)


def _settle(p, look, r):
    """The ridge of an old tile roof hangs 15 to 45 mm between its gables and waves a little over the posts; the slopes follow it down to the straight eave."""
    ridge = [q for q in p.lines if q[0] == "ridge"]
    p.dip = None
    if look.style != "jtile" or look.age < 0.6 or len(p.lines) != 1 or not ridge or len(p.faces) != 2:
        return
    a, b = ridge[0][1], ridge[0][2]
    dx, dy = b[0] - a[0], b[1] - a[1]; L2 = dx * dx + dy * dy; L = math.sqrt(L2)
    if L < 4.0:
        return
    A = r.uniform(0.012, 0.028) + 0.0022 * L * look.age; n = max(2, round(L / 2.7)); ph = [r.uniform(-1, 1) * 0.006 for _ in range(n + 1)]
    ph[0] = ph[-1] = 0.0

    def dip(t):
        t = min(1.0, max(0.0, t)); k = min(n - 1, int(t * n)); q = t * n - k; q = q * q * (3 - 2 * q)
        return A * (4 * t * (1 - t)) ** 0.8 + ph[k] * (1 - q) + ph[k + 1] * q
    p.dip = dip
    for f in p.faces:
        W = max(q[1] for g in f.polys for q in g)
        f.S.dip = lambda x, y, w, W=W: dip(((x - a[0]) * dx + (y - a[1]) * dy) / L2) * max(0.0, w) / W


def _pipe_places(p, f, run, gaps, pipes, r):
    """[(u, foot)] of the downpipes of one eave: named places (x, y, z_foot[, outward normal of its wall]) next to it, else one near a corner of the wall, two on long eaves."""
    a, b = edge_u(run, f.over)
    a, b = a + gaps[0], b - gaps[1]
    if pipes is not None:
        out = []
        for q in pipes:
            if len(q) > 3 and q[3][0] * f.S.g[0] + q[3][1] * f.S.g[1] > -0.9:   # a place for the other eave at this corner: one pipe drains both
                continue
            u, w = f.S.uw(q[0], q[1])
            if abs(w - f.over) < 0.35 and run[0] - 0.05 < u < run[1] + 0.05:
                out.append((min(run[1] - 0.12, max(run[0] + 0.12, u)), q[2] if len(q) > 2 else None))
        return out
    L = b - a
    ends = [k for k in (0, 1) if run[4 + k] not in ("valley", "wall")]
    if L < 2.0 or not ends:
        return []
    if run[4] == "hip" and run[5] == "hip" and len(p.faces) == 4 and L < 9.5 and f in p.faces[2:]:
        return []                                                               # hip roofs drain the short sides round the corner
    pick = ends if L > 10.5 else [r.choice(ends)]
    return [((a + 0.14) if k == 0 else (b - 0.14), None) for k in pick]


def _crown_pipe(det, p, f, run, k, top, look):
    """這い樋: the short gutter of a half hip empties through a thin pipe along the barge board into the gutter of the long eave."""
    S, sg = f.S, 1 if k else -1
    e, out = mul(S.e3, sg), (-S.g[0], -S.g[1], 0.0)
    low = [g for g in p.faces if g is not f and g.eaves and g.S.g[0] * e[0] + g.S.g[1] * e[1] < -0.9]
    c = S.P(run[k], 0.0)
    if not low or not run[2 + k]:
        return
    tan = S.tan / run[2 + k]; fall = c[2] - low[0].S.o[2]
    if fall < 0.4:
        return
    R = 0.021
    d = 0.135 if look.style == "jtile" else 0.105                               # so far under the edge of the cover, on the board

    def Q(x, h=0.0, o=0.0):                                                     # x along the slope from the corner, on the face of the board
        a = add(add(c, mul(e, x)), mul(out, R + 0.010 + (0.012 if look.style == "jtile" else 0.0) + o)); return (a[0], a[1], c[2] - tan * x - d + h)
    L = fall / tan
    pipe_run(det, [(top[0], top[1], top[2] + 0.01), (top[0], top[1], top[2] - 0.05), Q(0.22), Q(L - 0.16), add(Q(L - 0.10, -0.01), mul(out, -0.10))], R, look.pipe, sides=8)
    n = max(2, int(L / 0.9))
    for i in range(n):
        ring(det, Q(0.35 + (L - 0.65) * i / (n - 1)), (e[0], e[1], -tan), R, R + 0.004, 0.02, look.bracket, sides=8)


def _high_edge(mb, f, look):
    """The high edge of a mono-pitch roof: board, cover strip, and the soffit that rises to it."""
    S = f.S; a, b, W, he = f.high
    fh = look.fascia_h
    zt = plane_z(S, W, 0.0)
    mat = look.fascia; h = max(0.030, _high(look) + 0.004)
    upright_quad(mb, S, a, b, W, zt - fh, zt + h, 1, mat)
    p0, p1 = S.P(a, W - 0.028), S.P(b, W - 0.028); q0, q1 = S.P(a, W), S.P(b, W)
    mb.poly_n([(p0[0], p0[1], zt - fh), (p1[0], p1[1], zt - fh), (q1[0], q1[1], zt - fh), (q0[0], q0[1], zt - fh)], (0, 0, -1), mat)
    if he > 0.05:
        upright_quad(mb, S, a, b, W - 0.028, zt - fh, zt - 0.02, -1, mat)
        run = [a, b, 0, 0]
        slope_quad(mb, S, run, W - he, W - 0.028, -0.030, look.soffit, lambda u, w: suv(look.band, u, w - (W - he)))
    cap = look.cap if look.style == "slate" else look.mat_cap
    t0, t1 = S.P(a, W - 0.10, h), S.P(b, W - 0.10, h)
    k0, k1 = (q0[0] + S.g[0] * 0.008, q0[1] + S.g[1] * 0.008, zt + h + 0.004), (q1[0] + S.g[0] * 0.008, q1[1] + S.g[1] * 0.008, zt + h + 0.004)
    mb.poly_n([t0, t1, k1, k0], S.n, cap)
    mb.poly_n([k0, k1, (k1[0], k1[1], zt - 0.03), (k0[0], k0[1], zt - 0.03)], (S.g[0], S.g[1], 0.0), cap)
    s0, s1 = S.P(a, W - 0.10, 0.008), S.P(b, W - 0.10, 0.008)
    mb.poly_n([s0, s1, t1, t0], mul(S.s, -1), cap)


def _finish_look(mat, era, over):
    """roof_look with the metals and end tiles that go with it."""
    look = roof_look(mat, era, **over)
    look.mat_cap = {"jtile": look.mat, "ftile": look.mat}.get(look.style, look.cap if look.style == "slate" else over.get("mat_cap") or _cap_of(look))
    look.flash = over.get("flash") or (look.cap if look.style != "metal" else look.mat_cap)
    look.valley = over.get("valley") or "IW_Bldg_SteelGrey"
    r = own_rng("end tiles")
    look.oni = over.get("oni") or r.choice(("scroll", "scroll", "arch", "step") if look.age > 0.4 else ("arch", "step"))
    look.crest = over.get("crest") or 1.0
    look.wave = "S" if look.mat in S_SHAPE else "J"
    if look.wave == "S":                                                        # the Spanish look: a bare round ridge, no plaque
        look.layers, look.oni = 1, "arch"
        look.crest *= 0.8
    look.snow = over.get("snow") if over.get("snow") is not None else look.style in ("slate", "jtile", "ftile") and own_rng("snow guards").random() < {"s40": 0.05, "s50": 0.2}.get(look.era, 0.45)
    return look


S_SHAPE = ("IW_Roof_JOrange", "IW_Roof_JTerra")


def _cap_of(look):
    return {"IW_Roof_PDark": "IW_Bldg_FasciaBlack", "IW_Roof_PGalvalume": "IW_Bldg_SteelGrey", "IW_Roof_PRed": "IW_Bldg_RoofCapBrown"}.get(look.mat, "IW_Bldg_RoofCapSteel")


LOOK_KEYS = ("style", "sheet", "age", "eave_kind", "bare", "fascia", "barge", "soffit", "band", "timber", "pipe", "bracket", "gutter_kind", "cap", "layers", "fascia_h", "barge_h", "rafter",
             "mat_cap", "flash", "valley", "oni", "crest", "snow")


def _look_of(mat, era, kw):
    bad = [k for k in kw if k not in LOOK_KEYS]
    assert not bad, ("not a word of roof_look", bad)
    kw = dict(kw)
    for a, b in (("eave_kind", "eave"), ("gutter_kind", "gutter")):
        if a in kw:
            kw[b] = kw.pop(a)
    return _finish_look(mat, era, kw)


ERA_EAVE = {"s40": (0.72, 0.42), "s50": (0.66, 0.40), "h1": (0.52, 0.45), "h10": (0.42, 0.30), "r1": (0.28, 0.16)}      # depth of eave and verge when nobody says (F1 table 1.2)


def _others():
    """Footprints of all houses of the town, once: [(id, middle, corners, height, True when it has eaves of its own)]."""
    if not OTHERS:
        for b in wlib.load_layout()["buildings"]:
            t = math.radians(180 - b["facing"]); c, s = math.cos(t), math.sin(t); (W, D), (cx, cy) = b["size"], b["center"]
            OTHERS.append((b["id"], (cx, cy), [(cx + x * c - y * s, cy + x * s + y * c) for x, y in ((-W / 2, -D / 2), (W / 2, -D / 2), (W / 2, D / 2), (-W / 2, D / 2))],
                           float(b["height"]), b.get("roof") in ("hip", "hip_tile", "gable")))
    return OTHERS


OTHERS = []


def eave_room(x0, x1, y0, y1, z, want=9.0, side=(0, -1)):
    """How deep an eave may be, at most `want`, on one side (0, -1), (1, 0), (0, 1), (-1, 0) of the walls [x0, x1] x [y0, y1] with its wall top at z: up to a neighbour's wall less
    a gutter, or half the gap when that house has eaves too. 63 of 86 houses stand under 1.4 m from the next: there the eaves used to run into each other."""
    if CTX.xf is None:
        return want
    rot, cx, cy = CTX.xf; c, s = math.cos(rot), math.sin(rot); best = want
    (a0, a1), wall = ((x0, x1) if side[1] else (y0, y1)), {(0, -1): -y0, (0, 1): y1, (1, 0): x1, (-1, 0): -x0}[side]
    for i, (ox, oy), q, h, eaves in _others():
        if i == CTX.bid or abs(ox - cx) + abs(oy - cy) > 40 or h < z - 0.4:
            continue
        p = [((x - cx) * c + (y - cy) * s, -(x - cx) * s + (y - cy) * c) for x, y in q]
        p = [(x if side[1] else y, x * side[0] + y * side[1] - wall) for x, y in p]                 # along the wall, distance from it
        if sum(p[k][0] * p[(k + 1) % 4][1] - p[(k + 1) % 4][0] * p[k][1] for k in range(4)) < 0:
            p = p[::-1]
        p = clip2(clip2(p, 1, 0, -a0 + 0.2), -1, 0, a1 + 0.2) if p else p
        if not p or max(d for _, d in p) < 0.5:
            continue
        gap = max(0.0, min(d for _, d in p))
        best = min(best, max(0.10, gap / 2 - 0.12 if eaves else gap - 0.17))
    return best


def _fit(eave, verge, x0, x1, y0, y1, z, axis, kind, ends):
    """The usual depths of eave and verge cut back where the neighbour stands close: pairs for gables, one depth for hip roofs."""
    r = [eave_room(x0, x1, y0, y1, z, max(eave, verge), q) for q in ((0, -1), (0, 1), (-1, 0), (1, 0))]
    if any(q in ("hip", "irimoya") for q in (ends or (kind, kind))):
        e = min(eave, max(0.24, min(r))); return e, min(verge, e)
    lo, hi = (r[:2], r[2:]) if axis == "x" else (r[2:], r[:2])
    return tuple(min(eave, q) for q in lo), tuple(min(verge, q) for q in hi)


def roof_plan(x0, x1, y0, y1, z_eave, pitch, axis="x", kind="gable", ends=None, eave=None, verge=None, high=1, setback=0.91, high_eave=None, era=None):
    """The planes of a roof without building them: hand it to `meets` of another roof."""
    e, v = ERA_EAVE[era or CTX.era]                                             # (each roof of an L plan asks for itself)
    if eave is None or verge is None:
        e, v = _fit(e, v, x0, x1, y0, y1, z_eave, axis, kind, ends)
    tan = tuple(tan_of(q) for q in pitch) if isinstance(pitch, (tuple, list)) else tan_of(pitch)
    p = plan_of(x0, x1, y0, y1, z_eave, tan, axis, kind, ends, e if eave is None else eave, v if verge is None else verge, high, setback, high_eave)
    return p


def gable_roof_on(mb, x0, x1, y0, y1, z_eave, pitch, axis, mat, wall_mat, kind="gable", ends=None, eave=None, verge=None, high=1, setback=0.91, high_eave=None, meets=(), walls=(),
                  valleys=True, gutter=True, pipes=None, z_foot=0.0, steps=None, tri=True, era=None, **look):
    """A pitched roof over the walls [x0, x1] x [y0, y1] (metres in the frame of the building).

    z_eave   height of the wall top: there the plane crosses the outer face of the wall. The eave edge hangs lower by eave x pitch.
    pitch    rise in 寸 per 10 of run (4.5) or as a slope (0.45); two values = (front or low-y / low-x side, other side): then the ridge stands off centre.
    axis     "x" or "y": direction of the ridge. A gable with its triangle to the street has axis "y". (hip: the longer side wins.)
    mat      public name of the cover: IW_Roof_Tile*, IW_Roof_Slate*, IW_Roof_FTile*, IW_Roof_Metal*, IW_Roof_Galvalume.
    kind     "gable", "hip", "half_hip", "irimoya" (hip-and-gable, setback = how far its small gable stands back), "shed" (mono-pitch, high = 1: the side with the larger y or x
             is the high one, -1 the other; high_eave = overhang there). ends = kind of each end of the ridge, (low x or y, high x or y), out of
             "gable", "hip", "half_hip", "irimoya", "wall" (dies against a higher wall), "open".
    eave, verge   overhang past the walls at eaves and gables, None = by era, less where a neighbour stands close (eave_room). One value or a pair = (side with the lower
             y or x, other side); hip roofs take the larger one all round.
    meets    roof_plan() of other roofs of the house: this roof is cut where it dives under them, valleys are laid (valleys=False in one of two calls that name each
             other: build both with roofs_on and nothing has to be thought of).   walls = higher volumes [(x0, x1, y0, y1, z_top)]: cut and flashed there.
    gutter, pipes  pipes: None = one per eave near a corner, False = none, or places [(x, y)] or [(x, y, z_foot)] on the wall line; z_foot = where they end (the lower
             roof under them).
    steps    pantiles: how many courses from the eave are single stepped tiles; None = all on roofs with an eave under 3.8 m beside a way, else none.
    tri      False: the caller makes the gable triangles.
    look     any word of roof_look: fascia=, soffit=, pipe=, sheet= ("seam" "bar" "fold" "wave"), eave_kind= ("open" "box" "slope"), age=, layers=, cap= ...
    Returns (height of the ridge, height of the eave edge)."""
    p = roof_plan(x0, x1, y0, y1, z_eave, pitch, axis, kind, ends, eave, verge, high, setback, high_eave, era)
    meet(p, meets, walls, valleys)
    build_plan(mb, p, _look_of(mat, era, look), own_rng("roof", round(x0, 2), round(y0, 2), round(z_eave, 2)), gutter, pipes, z_foot, steps, wall_mat, tri)
    return p.z_ridge, p.ze


PLAN_KEYS = ("x0", "x1", "y0", "y1", "z_eave", "pitch", "axis", "kind", "ends", "eave", "verge", "high", "setback", "high_eave", "era")


def roofs_on(mb, specs, wall_mat, mat=None, walls=()):
    """Several roofs of one house that meet each other (L and T plans, cross gables, porch gables). specs = dicts with the arguments of gable_roof_on (mat and wall_mat may
    be given here once for all). Every roof is cut by all others; each valley is made once. Returns [(ridge, eave edge)]."""
    plans = [roof_plan(**{k: s[k] for k in PLAN_KEYS if k in s}) for s in specs]
    for p in plans:
        for f in p.faces:
            f.polys0 = list(f.polys)
    for i, p in enumerate(plans):
        meet(p, plans[:i], (), True)
        meet(p, plans[i + 1:], tuple(walls) + tuple(specs[i].get("walls", ())), False)
    for s, p in zip(specs, plans):
        kw = {k: v for k, v in s.items() if k in LOOK_KEYS}
        build_plan(mb, p, _look_of(s.get("mat", mat), s.get("era"), kw), own_rng("roof", round(s["x0"], 2), round(s["y0"], 2), round(s["z_eave"], 2)), s.get("gutter", True),
                   s.get("pipes"), s.get("z_foot", 0.0), s.get("steps"), s.get("wall_mat", wall_mat), s.get("tri", True))
    return [(p.z_ridge, p.ze) for p in plans]


def pent_roof(mb, F, a0, a1, z_wall, depth, pitch, mat, ends=(True, True), corner=None, gutter=True, wall_d=0.0, wall_mat=None, verge=None, pipes=None, z_foot=0.0, steps=None,
              arms=None, era=None, **look):
    """A lean-to roof on facade F between a0 and a1 (下屋, 庇): its top edge lies at z_wall on the wall, it falls `depth` outwards (measured level, eave included).

    ends     (left, right) as seen from outside: True = a finished end (verge, barge board), "wall" = dies against a wall that stands out from F (flashing up the slope),
             False = plain (something else covers it).
    corner   (left, right), over `ends`: "hip" = the roof turns the outer corner of the house at a0 / a1 and goes on on the next facade (call pent_roof there with "hip" at the
             other end, same z_wall and pitch); "valley" = the same at an inner corner; None = see ends. A number instead = depth of the neighbour when it is another one (+ hip, - valley).
             The call whose RIGHT end is the corner lays the hip or valley line.
    wall_d   how far the ground floor under the roof stands out of F: the soffit ends there. wall_mat = then the triangles at the finished ends are closed with it.
             0 = a canopy with nothing under it.
    verge    overhang past a0 / a1 at a finished end (0.20 with wall_d, else 0).
    arms     brackets under a canopy: None = by era when nothing is under it.
    pipes    None = one at a finished end if the gutter is over 2 m long, False, or places along F [(a, z_foot)].
    Everything else as in gable_roof_on. The lower wall under the roof must end at z_wall - wall_d x pitch. Returns (height of the plane over the lower wall, height of the eave edge)."""
    tan = tan_of(pitch)
    lk = _look_of(mat, era, look)
    r = own_rng("pent", round(a0, 2), round(z_wall, 2), round(F.n[0], 1), round(F.n[1], 1))
    corner = corner or (None, None)
    vg = (0.20 if wall_d > 0.05 else 0.0) if verge is None else verge
    ext, m, kinds = [0.0, 0.0], [0.0, 0.0], [None, None]
    for k in (0, 1):
        c = corner[k]
        if c is not None and c is not False:
            c = {"hip": depth, "valley": -depth}.get(c, c)
            ext[k], m[k], kinds[k] = c, c / depth, "hip" if c > 0 else "valley"
        elif ends[k] == "wall":
            kinds[k] = "wall"
        elif ends[k]:
            ext[k], kinds[k] = vg, "verge"
        else:
            kinds[k] = "open"
    ze = z_wall - tan * depth
    S = Slope(F.P(a0 - ext[0], ze, depth), (F.r[0], F.r[1]), tan)
    L = a1 - a0 + ext[0] + ext[1]
    f = Face(S, [[(0.0, 0.0), (L, 0.0), (L - m[1] * depth, depth), (m[0] * depth, depth)]], depth - wall_d)
    f.eaves.append([0.0, L, m[0], m[1], kinds[0], kinds[1]])
    p = Plan(None)
    p.faces.append(f); p.z_ridge, p.ze = z_wall, ze
    n = (F.n[0], F.n[1], 0.0)
    p.lines.append(("wall", S.P(m[0] * depth, depth), S.P(L - m[1] * depth, depth), tan, n, S))
    for k, u, sd in ((0, 0.0, -1), (1, L, 1)):
        if kinds[k] == "verge":
            f.verges.append((u, sd, 0.0, depth, vg))
        elif kinds[k] == "wall":
            p.lines.append(("wall", S.P(u, 0.02), S.P(u, depth), tan, mul(S.e3, -sd), S))
        elif kinds[k] in ("hip", "valley") and k == 1:
            if kinds[k] == "hip":
                p.lines.append(("hip", S.P(L, 0.0), S.P(L - ext[1], depth), tan, "corner", "top"))
            else:                                                               # the neighbour's plane: falls to the left end of this one
                T2 = Slope(S.P(L, 0.0), (F.n[0], F.n[1]), tan * depth / abs(ext[1]))
                p.lines.append(("valley", S.P(L, 0.0), S.P(L - ext[1], depth), tan, S, T2))
    if wall_d > 0.05 and wall_mat:
        zl = z_wall - tan * wall_d
        for k, a, sd in ((0, a0, -1), (1, a1, 1)):
            if kinds[k] == "verge":
                p.gables.append([F.P(a, zl, 0.0), F.P(a, zl, wall_d), F.P(a, z_wall, 0.0)][::-1 if k == 0 else 1])
    if pipes is None:
        ek = [k for k in (0, 1) if kinds[k] == "verge"] or [k for k in (0, 1) if kinds[k] == "hip"]
        pl = [((a0 + 0.12, z_foot) if ek[0] == 0 else (a1 - 0.12, z_foot))] if ek and L > 2.0 and wall_d > 0.05 else ([(a0 + 0.10, z_foot) if r.random() < 0.5 else (a1 - 0.10, z_foot)] if L > 2.6 and ek else [])
    else:
        pl = pipes or []
    places = [F.P(q[0], 0.0, wall_d)[:2] + (q[1] if len(q) > 1 else z_foot,) for q in pl]
    sub_ = build_plan
    sub_(mb, p, lk, r, gutter, places if places else False, z_foot, steps, wall_mat, True)
    if wall_d < 0.05 and (arms if arms is not None else depth <= 1.2 and lk.eave == "open"):
        _arms(dmb(mb), F, a0, a1, z_wall, depth, tan, lk)
    return z_wall - tan * wall_d, ze


def _arms(dm, F, a0, a1, z_wall, depth, tan, look):
    """Brackets under a canopy: a level arm on a short post on the wall, every 1.8 m, and a beam along their ends."""
    n = max(1, int(round((a1 - a0 - 0.2) / 1.82)))
    d1 = depth - 0.14; zb = z_wall - tan * d1 - 0.085
    fbox(dm, F, a0 + 0.02, a1 - 0.02, zb - 0.075, zb, d1 - 0.035, d1 + 0.035, look.timber, skip_back=False)
    for k in range(n + 1):
        a = a0 + 0.10 + (a1 - a0 - 0.20) * k / n
        fbox(dm, F, a - 0.03, a + 0.03, zb - 0.145, zb - 0.075, 0.0, d1 + 0.06, look.timber)
        fbox(dm, F, a - 0.035, a + 0.035, zb - 0.42, zb - 0.145, 0.0, 0.03, look.timber)
        pipe4(dm, F.P(a, zb - 0.40, 0.02), F.P(a, zb - 0.14, d1 * 0.62), 0.045, look.timber)


def _old_rows(kind, swap, gutter, pipes, fascia_mat, pipe_mat):
    """The draws of the first version from the building's row U(): every later choice of the house hangs on their number (MODULES.md, part 3)."""
    u = U()
    if not fascia_mat and u.random() >= 0.45:
        u.random()
    if not pipe_mat and u.random() >= 0.5:
        u.random()
    if gutter and pipes:
        sides = 2 if kind == "gable" and not swap else (0 if kind == "gable" else 2)
        for _ in range(sides):
            u.random()


def roof_pitched(mb, W, D, z_eave, z_ridge, kind, mat, wall_mat, overhang=0.6, verge=0.35, t=0.14, caps=False,
                 gutter=True, cap_mat=None, style=None, fascia_mat=None, pipe_mat=None, pipes=True, **look):
    """Hip or gable roof over the box [-W/2, W/2] x [-D/2, D/2]; ridge along the longer side. The same as gable_roof_on for a house of one box; caps = the heavy ridge of
    old tile roofs. Returns the height of the eave's edge."""
    swap = D > W
    _old_rows(kind, swap, gutter, pipes, fascia_mat, pipe_mat)
    tan = (z_ridge - z_eave) / (min(W, D) / 2)
    p = plan_of(-W / 2, W / 2, -D / 2, D / 2, z_eave, tan, "y" if swap else "x", kind, None, overhang, verge)
    if style == "metal" and "sheet" not in look and tan < 0.35:                 # workshops, garages
        look["sheet"] = shed_sheet(W, D)
        if look["sheet"] == "fold":
            look["eave_kind"] = "plate"
    lk = _look_of(mat, None, dict({"fascia": fascia_mat, "barge": fascia_mat, "pipe": pipe_mat, "layers": 5 if caps and CTX.era in ("s40", "s50") else None,
                                   "crest": 1.12 if caps else None}, **look))
    build_plan(mb, p, lk, own_rng("roof", kind), gutter, None if pipes else False, 0.0, None, wall_mat)
    return p.ze


COPINGS = {"s40": 0.75, "s50": 0.55, "h1": 0.15}          # share of flat roofs whose parapet ends in smoothed mortar instead of folded aluminium


def roof_flat(mb, pts, z_top, parapet, coping="IW_Bldg_SteelGrey", inset=0.15):
    """Flat roof with parapet over a convex footprint polygon pts (CCW, 2D). The membrane runs up the inside of the parapet; the coping falls to the inside, stands 30 to 45 mm
    over the wall with a drip edge below, and is made of lengths with a cover at each joint (metal) or smoothed in mortar (old houses, when nobody names a coping)."""
    n = len(pts); inner = offset_convex(pts, inset); zr = z_top - parapet; r = own_rng("coping", round(z_top, 2), round(pts[0][0], 2))
    mortar = coping == "IW_Bldg_SteelGrey" and parapet >= 0.3 and r.random() < COPINGS.get(CTX.era, 0.0)
    cm = "IW_Bldg_Concrete" if mortar else coping
    q = own_rng("waterproofing").random(); mm = "IW_Roof_Flat" if q < 0.5 else "IW_Roof_FlatGreen" if q < 0.8 else "IW_Roof_FlatSilver"
    mb.poly([(p[0], p[1], zr) for p in inner], mm)
    eo, th, lip, fall = (0.045, 0.035, 0.035, 0.018) if mortar else (0.030, 0.030, 0.050, 0.010)
    if parapet < 0.2:                                                           # huts: a broad metal edge down to the wall, which ends at the membrane
        lip = parapet + 0.03
    oo, ii = offset_convex(pts, -eo), offset_convex(pts, inset + 0.03)
    zo, zi, zd = z_top + th + fall, z_top + th, z_top - lip                      # outer and inner height of its top, its lower edge
    up = min(0.22, parapet * 0.6)                                               # how far the membrane goes up
    mem = offset_convex(pts, inset + 0.012)
    for i in range(n):
        j = (i + 1) % n
        a, b, A, B, o0, o1, i0, i1, m0, m1 = inner[i], inner[j], pts[i], pts[j], oo[i], oo[j], ii[i], ii[j], mem[i], mem[j]

        def q(*p):
            return [(x[0], x[1], z) for x, z in p]
        mb.poly(q((b, zr + up), (a, zr + up), (a, z_top), (b, z_top)), "IW_Bldg_Concrete")                     # inside of the parapet, over the membrane
        mb.poly(q((m1, zr), (m0, zr), (m0, zr + up), (m1, zr + up)), mm)
        mb.poly(q((m1, zr + up), (m0, zr + up), (a, zr + up), (b, zr + up)), mm)
        mb.poly(q((o0, zo), (o1, zo), (i1, zi), (i0, zi)), cm)
        mb.poly(q((o0, zd), (o1, zd), (o1, zo), (o0, zo)), cm)
        mb.poly(q((A, zd), (B, zd), (o1, zd), (o0, zd)), cm)
        mb.poly(q((i1, z_top - 0.02), (i0, z_top - 0.02), (i0, zi), (i1, zi)), cm)
        mb.poly(q((b, z_top - 0.02), (a, z_top - 0.02), (i0, z_top - 0.02), (i1, z_top - 0.02)), cm)
        L = math.hypot(o1[0] - o0[0], o1[1] - o0[1])
        if mortar or CTX.det is None or L < 2.4:
            continue
        d = ((o1[0] - o0[0]) / L, (o1[1] - o0[1]) / L); nn = (d[1], -d[0], 0.0); k = max(1, int(round(L / r.choice((2.0, 2.4)))))
        det = dmb(mb); w = inset + 0.03 + eo
        for g in range(1, k):                                                   # joint covers, 45 mm wide, 4 mm proud
            s0 = L * g / k - 0.0225

            def J(t, e, z):
                return (o0[0] + d[0] * (s0 + t) + nn[0] * e, o0[1] + d[1] * (s0 + t) + nn[1] * e, z)
            t0, t1 = 0.0, 0.045
            det.poly_n([J(t0, 0.004, zd - 0.004), J(t1, 0.004, zd - 0.004), J(t1, 0.004, zo + 0.004), J(t0, 0.004, zo + 0.004)], nn, cm)
            det.poly_n([J(t0, 0.004, zo + 0.004), J(t1, 0.004, zo + 0.004), J(t1, -w, zi + 0.004), J(t0, -w, zi + 0.004)], Z, cm)
            det.poly_n([J(t0, 0.004, zd - 0.004), J(t1, 0.004, zd - 0.004), J(t1, -eo, zd - 0.004), J(t0, -eo, zd - 0.004)], (0, 0, -1), cm)
            for t, sg in ((0.0, -1), (0.045, 1)):
                det.poly_n([J(t, 0.004, zd - 0.004), J(t, 0.0, zd), J(t, 0.0, zo), J(t, 0.004, zo + 0.004)], (d[0] * sg, d[1] * sg, 0.0), cm)
    if CTX.det is not None and parapet >= 0.3:                                  # the drain in one inner corner: cast dome over the outlet
        c, o = inner[r.randrange(n)], (sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n)
        k = 0.45 / max(0.5, math.hypot(o[0] - c[0], o[1] - c[1])); x, y = c[0] + (o[0] - c[0]) * k, c[1] + (o[1] - c[1]) * k
        ring_ = [(math.cos(2 * math.pi * g / 8), math.sin(2 * math.pi * g / 8)) for g in range(8)]
        for (c0, s0), (c1, s1) in zip(ring_, ring_[1:] + ring_[:1]):
            for (r0, z0), (r1_, z1) in (((0.11, 0.004), (0.075, 0.05)), ((0.075, 0.05), (0.0, 0.075))):
                f = [(x + c0 * r0, y + s0 * r0, zr + z0), (x + c1 * r0, y + s1 * r0, zr + z0)] + ([(x + c1 * r1_, y + s1 * r1_, zr + z1)] if r1_ else []) + [(x + c0 * r1_, y + s0 * r1_, zr + z1)]
                dmb(mb).poly_n(f, norm((c0 + c1, s0 + s1, 1.2)), "IW_Bldg_SteelDark")


def solar_heater(mb, W, D, z_eave, H, overhang):
    """太陽熱温水器 on an old tile roof: flat collector 2.0 x 1.4 m on a low frame and a horizontal tank (d 0.40) along its top, on the
    long slope that faces most to the south; kept on the other half of the roof from the TV antenna."""
    dm = dmb(mb)
    swap = D > W
    Lx, Ly = (D / 2, W / 2) if swap else (W / 2, D / 2)

    def R(p):
        return (-p[1], p[0], p[2]) if swap else p
    s = (H - z_eave) / Ly
    best = None
    for sg in (-1, 1):
        n = R((0.0, sg, 0.0))
        wd = world_to_local_dir(0.0, -1.0)       # south in local coordinates
        k = n[0] * wd[0] + n[1] * wd[1]
        if best is None or k > best[0]:
            best = (k, sg)
    if best[0] < -0.2:
        return
    sg = best[1]
    y_lo, y_hi = 0.30 * Ly, min(0.30 * Ly + 1.4, 0.92 * Ly)
    if y_hi - y_lo < 1.0:
        return
    rl = max(0.0, Lx - Ly)
    half = min(1.0, rl + (Lx + overhang - rl) * y_lo / (Ly + overhang) - 0.35)   # hip roofs narrow towards the ridge
    if half < 0.7:
        return
    xc = 0.0
    if CTX.antenna is not None:
        ax, ay = CTX.antenna
        fx = ay if swap else ax                   # antenna x in the roof frame
        xc = -math.copysign(min(Lx - half - 0.3, 0.9), fx) if abs(fx) > 0.05 else min(Lx - half - 0.3, 0.9)
        xc = max(-(Lx - half - 0.2), min(Lx - half - 0.2, xc))
    FILL["solar_heaters"] += 1

    def zs(y):
        return H - s * abs(y)
    lift = 0.17
    corners = [(xc - half, sg * y_lo), (xc + half, sg * y_lo), (xc + half, sg * y_hi), (xc - half, sg * y_hi)]
    top = [R((x, y, zs(y) + lift + 0.06)) for x, y in corners]
    bot = [R((x, y, zs(y) + lift)) for x, y in corners]
    out = norm(cross(sub(top[1], top[0]), sub(top[3], top[0])))
    if out[2] < 0:
        out = mul(out, -1)
    dm.poly_n(top, out, "IW_Bldg_SolarCollector")
    dm.poly_n(bot, mul(out, -1), "IW_Bldg_AluFrame")
    for i in range(4):
        j = (i + 1) % 4
        q = [bot[i], bot[j], top[j], top[i]]
        nn = norm(sub(mul(add(bot[i], bot[j]), 0.5), mul(add(add(bot[0], bot[2]), (0, 0, 0)), 0.5)))
        dm.poly_n(q, nn, "IW_Bldg_AluFrame")
    for k in range(1, 4):   # glazing bars
        x = xc - half + 2 * half * k / 4
        p0, p1 = R((x, sg * y_lo, zs(y_lo) + lift + 0.063)), R((x, sg * y_hi, zs(y_hi) + lift + 0.063))
        pipe4(dm, p0, p1, 0.02, "IW_Bldg_AluFrame")
    for x in (xc - half + 0.15, xc + half - 0.15):   # frame legs
        for y in (y_lo + 0.1, y_hi - 0.1):
            pipe4(dm, R((x, sg * y, zs(y) - 0.02)), R((x, sg * y, zs(y) + lift)), 0.04, "IW_Bldg_SteelGrey")
    yt = y_lo - 0.22
    zt = zs(yt) + 0.30
    tube(dm, [R((xc - half - 0.05, sg * yt, zt)), R((xc + half + 0.05, sg * yt, zt))], 0.20, "IW_Bldg_ACBody", sides=8, caps=True)
    for x in (xc - half + 0.3, xc + half - 0.3):   # saddles
        pipe4(dm, R((x, sg * yt, zs(yt) - 0.02)), R((x, sg * yt, zt - 0.17)), 0.06, "IW_Bldg_SteelGrey")


def flat_rainpipe(mb, F, top):
    """Back downpipe of a flat roof (scupper + 60 mm pipe), at the corner farther from the existing parts."""
    if not fill_on():
        return
    a = free_spot(mb, F, [0.15, F.L - 0.15], 0.2, 0.0, top) or (0.15 if V().random() < 0.5 else F.L - 0.15)
    rainpipe(mb, F, a, top)
    FILL["rainpipes"] += 1


def _layout_mat(b):
    return ROOF_MAT.get(b.get("roof_color", "grey"), "IW_Roof_TileGrey")


def roof_mat_of(b):
    """The material of a building's pitched roofs: the cover chosen for the house (cover_of), else the colour the layout names."""
    return _town().get(b.get("id"), (_layout_mat(b),))[0]


# share of covers by period on houses with a pitched roof [research F1 1.2, F2_F3 3]: (public name without IW_Roof_, sheet, share). "Tile" and "Slate" take their colour from TONES.
COVERS = {"s40": (("Tile", None, 0.78), ("MetalRed", "bar", 0.12), ("MetalBlue", "bar", 0.10)),
          "s50": (("Tile", None, 0.66), ("Slate", None, 0.14), ("MetalRed", "bar", 0.12), ("MetalBlue", "bar", 0.08)),
          "h1": (("Slate", None, 0.52), ("Tile", None, 0.26), ("STileOrange", None, 0.08), ("STileBrown", None, 0.05), ("FTileBrown", None, 0.05), ("MetalDark", "seam", 0.04)),
          "h10": (("Slate", None, 0.58), ("FTileDark", None, 0.17), ("FTileBrown", None, 0.08), ("STileOrange", None, 0.04), ("MetalDark", "seam", 0.13)),
          "r1": (("MetalDark", "seam", 0.45), ("Slate", None, 0.40), ("FTileDark", None, 0.15))}
TONES = {"Tile": {"s40": ("TileGrey", "TileGrey", "TileGrey", "TileDark"), "s50": ("TileGrey", "TileDark", "TileDark", "TileBrown", "TileBlue", "TileGreen"),
                  "h1": ("TileDark", "TileDark", "TileGrey", "TileBrown", "TileBlue"), "h10": ("TileDark", "TileGrey"), "r1": ("TileDark",)},
         "Slate": {"s50": ("SlateGrey", "SlateBrown", "SlateGreen"), "h1": ("SlateGrey", "SlateDark", "SlateBrown", "SlateGreen", "SlateGrey"),
                   "h10": ("SlateDark", "SlateGrey", "SlateBrown"), "r1": ("SlateDark", "SlateDark", "SlateGrey")}}
TOWN = {}           # the covers of all houses, chosen once so that no two neighbours have the same: {id: (public name, sheet)}


def _draw_cover(b, era, r):
    """One draw of (public name, sheet). A blue or metal roof of the layout stays, a roof of type hip_tile stays a tile roof."""
    rm = _layout_mat(b); name, sheet = "Tile", None
    if "Metal" in rm or "Blue" in rm:
        return rm, None
    if b.get("roof") != "hip_tile":
        x = r.random()
        for name, sheet, p in COVERS[era]:
            x -= p
            if x < 0:
                break
    if name in TONES:
        name = r.choice(TONES[name].get(era, ("SlateGrey",)))
        name = rm[8:] if name in ("TileGrey", "TileDark") and r.random() < 0.6 else name
    return "IW_Roof_" + name, sheet


def _town():
    """Fills TOWN: house after house, each draws until it differs from the houses beside and opposite that have their roof already (24 m), at most eight times."""
    if not TOWN:
        done = []
        for b in sorted(wlib.load_layout()["buildings"], key=lambda q: q["id"]):
            if b["type"] in ("A", "C") and b.get("roof") in ("hip", "hip_tile", "gable") and b.get("zone") != "backdrop":
                r, (x, y) = random.Random(seed_of(b["id"], "p3", "roof cover")), b["center"]
                near = [q for q, c in done if math.hypot(c[0] - x, c[1] - y) < 24.0]
                for _ in range(8):
                    c = _draw_cover(b, era_of(b), r)
                    if c[0] not in near:
                        break
                TOWN[b["id"]] = c; done.append((c[0], (x, y)))
    return TOWN


def cover_of(b):
    """(public name of the roof's material, kind of sheet) of a house, by its period and unlike its neighbours'."""
    return _town().get(b["id"]) or _draw_cover(b, era_of(b), random.Random(seed_of(b["id"], "p3", "roof cover")))


def shed_sheet(W, D):
    """The sheets of a workshop or garage by its size: folded plate on steel (big ones), battens or corrugated iron (small, old ones)."""
    x, big = own_rng("shed sheet").random(), W * D > 42
    if CTX.era in ("h10", "r1"):
        return "fold" if big or x < 0.5 else "seam"
    return ("fold" if x < 0.55 else "wave" if x < 0.8 else "bar") if big else ("wave" if x < 0.55 else "bar" if x < 0.9 else "fold")


def add_roof(mb, b, W, D, z_eave, wall_mat, rng, overhang=0.6, caps=None, t=0.14, gutter=True, shed_mat=None):
    """The roof the layout names, over the box W x D round the origin, its top at b["height"]. Cover, eaves, gutters follow the period of the house. t is not used any more."""
    H = float(b["height"]); roof = b["roof"]
    rm = _layout_mat(b); u = U()
    if roof in ("hip", "hip_tile", "gable"):
        kind = "gable" if roof == "gable" else "hip"
        old = rm                                                                # the draws of the first version keep their number (MODULES.md, part 3) ...
        if roof != "hip_tile" and b["type"] in ("A", "C") and rm in ("IW_Roof_TileGrey", "IW_Roof_TileDark") and u.random() < 0.5:
            old = rm.replace("Tile", "Slate")
        free = abs(overhang - 0.6) < 1e-9
        if free and b["type"] in ("A", "C"):
            x = u.random()
            overhang = ERA_EAVE[CTX.era][0] * (0.88 + 0.24 * x) if b["type"] == "A" else 0.42 + 0.15 * x
        CTX.roof_style, CTX.roof_overhang = ROOF_STYLE.get(old, "metal"), overhang          # ... and so does what doors and solar heaters ask for
        rm, sheet = cover_of(b) if b["type"] in ("A", "C") else (rm, None)
        r = own_rng("roof kind")
        tiled = ROOF_STYLE.get(rm) == "jtile"
        if kind == "hip" and tiled and CTX.era in ("s40", "s50") and abs(W - D) > 1.0 and r.random() < 0.55:
            kind = "irimoya"                                                    # the hip-and-gable roof of the farm and carpenter houses
        elif kind == "gable" and CTX.era in ("h1", "h10") and b["type"] == "A" and r.random() < 0.18:
            kind = "half_hip"
        verge = ERA_EAVE[CTX.era][1] if b["type"] == "A" else 0.22
        box_ = (-W / 2, W / 2, -D / 2, D / 2)
        if b["type"] in ("A", "C"):
            overhang, verge = _fit(overhang, verge, *box_, z_eave, "y" if D > W else "x", kind, None)
        roof_pitched(mb, W, D, z_eave, H, kind, rm, wall_mat, overhang=overhang, verge=verge, caps=(roof == "hip_tile" and tiled) if caps is None else caps, gutter=gutter, sheet=sheet)
    elif roof == "shed":
        lo = H - 0.9; box_ = b["type"] == "B"
        sm = shed_mat or ("IW_Roof_Galvalume" if box_ else cover_of(b)[0])
        fm = "IW_Bldg_SteelDark" if u.random() < 0.6 else ("IW_Bldg_SteelGrey" if box_ else None)
        x = 0.15 if u.random() < 0.5 else W - 0.15
        if box_:                                                                # the box house of the 2010s: no eaves (軒ゼロ), a deep dark board all round, standing seams
            kw = dict(eave=0.05, verge=0.035, high_eave=0.035, sheet="seam", fascia="IW_Bldg_FasciaBlack" if fm == "IW_Bldg_SteelDark" else fm, fascia_h=0.20, barge_h=0.21, gutter_kind="square")
        else:
            sheet = shed_sheet(W, D) if ROOF_STYLE.get(sm) is None else None
            kw = dict(eave=0.30, verge=0.12, high_eave=0.10, sheet=sheet, eave_kind="plate" if sheet == "fold" else None)
        gable_roof_on(mb, -W / 2, W / 2, -D / 2, D / 2, lo, 0.9 / D, "x", sm, wall_mat, kind="shed", pipes=[(x - W / 2, -D / 2)], **kw)
        CTX.roof_style = "metal"
    else:
        roof_flat(mb, rect(W, D), H, H - z_eave if z_eave < H else 0.5)


def roof_kit(mb, b):
    """ST-11 on the core buildings: tank, lift hut, railing and aerial on flat roofs of offices, flats and shops of 3 and more storeys. A builder that furnishes the roof of
    its house itself sets CTX.notes["own_roof"]."""
    if b.get("roof") != "flat" or b["type"] not in ("C", "E", "F") or CTX.kit is None or b["id"] in ("b_p2_clinic", "b_p3_store") or b.get("scaffolding") \
            or CTX.notes.get("own_roof"):
        return
    k = backdrop_kit; kit = CTX.kit
    r = random.Random(seed_of(b["id"], b["variant"], "v5 roof"))
    W, D = b["size"]; H = float(b["height"]); st = int(b["storeys"])
    zr = H - 0.55
    x0, x1, y0, y1 = -W / 2 + 0.9, W / 2 - 0.9, -D / 2 + (2.2 if b["type"] == "E" else 0.9), D / 2 - (2.2 if b["type"] == "E" else 0.9)
    if b["type"] == "E":
        x0, x1 = x0 + 2.6, x1 - 2.6
    rot = CTX.xf[0]
    if st >= 4 and x1 - x0 > 5.0:
        hx = r.choice((x0 + 1.3, x1 - 1.3))
        k.lift_hut(mb, hx, (y0 + y1) / 2 + 0.3, zr, wall_mat_of(b), r)
        k.water_tank(mb, kit, x0 + x1 - hx, (y0 + y1) / 2, zr, r)
    elif st >= 3 and r.random() < 0.7 and x1 - x0 > 2.0 and y1 - y0 > 2.0:
        k.water_tank(mb, kit, r.uniform(x0 + 0.9, x1 - 0.9), max(y0 + 0.9, min(y1 - 0.9, 0.3)), zr, r)
    if r.random() < 0.65:
        k.aerial(kit, r.choice((x0, x1)), y1 - 0.3, zr, rot, r, 0.025, guys=True, tall=1.25)
    if b["type"] != "E" and st >= 2 and r.random() < (0.7 if st >= 3 else 0.3) and "roof" not in SIGNS["by_building"].get(b["id"], {}):
        k.railing(kit, W, D, H + 0.04, inset=0.5, thick=0.035, pitch=1.6)
    if r.random() < 0.6:
        for q in range(r.choice((1, 2))):
            k.ac_box(mb, x0 + 0.3 + q * 1.1, y0 + 0.2, zr)
