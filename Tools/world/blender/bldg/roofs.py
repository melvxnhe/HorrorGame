"""roofs.py - pitched roofs (tiles, slate, metal; ridges, eaves, soffits, gutters), flat roofs and their parapets, downpipes, solar water heaters and what stands
on the flat roofs (roof_kit). Contracts: Design/AssetQuality/buildings/MODULES.md."""
import math
import random

import backdrop_kit

from .core import (CTX, FILL, M, MB, T, U, V, Z, _clip, add, box, cross, dmb, dot, fbox, fill_on, mul, newell, norm, obox, offset_convex, pipe4, rect,
                   rect_facades, seed_of, slots, sub, tube, world_to_local_dir)
from .walls import free_spot, wall_mat_of
from .signs import SIGNS

# roofs (W§4 A/B, W§3.6 G, W§3.7)
M("IW_Roof_TileGrey", (0.66, 0.67, 0.68), T("RoofTile"), T("RoofTile", "Normal"), 0.25, tiling=(0.5, 0.5))
M("IW_Roof_TileDark", (0.40, 0.41, 0.43), T("RoofTile"), T("RoofTile", "Normal"), 0.25, tiling=(0.5, 0.5))
M("IW_Roof_TileBlue", (0.32, 0.44, 0.66), T("RoofTile"), T("RoofTile", "Normal"), 0.6, tiling=(0.5, 0.5),
  note="blue glazed tile (W§3.5)")
M("IW_Roof_MetalDark", (0.26, 0.27, 0.28), T("RoofSeam"), T("RoofSeam", "Normal"), 0.45, 0.5, tiling=(0.5, 0.5))
M("IW_Roof_Galvalume", (0.40, 0.41, 0.43), T("RoofSeam"), T("RoofSeam", "Normal"), 0.45, 0.5, tiling=(0.5, 0.5))
M("IW_Roof_MetalRed", (0.52, 0.30, 0.24), T("RoofSeam"), T("RoofSeam", "Normal"), 0.4, 0.35, tiling=(0.5, 0.5))   # U2 r2: J roofs
M("IW_Roof_MetalBlue", (0.34, 0.44, 0.54), T("RoofSeam"), T("RoofSeam", "Normal"), 0.4, 0.35, tiling=(0.5, 0.5))
M("IW_Roof_Flat", (0.85, 0.85, 0.84), T("FlatRoof"), None, 0.05, tiling=(0.125, 0.125))
# U1 (R§2.2): slate / colonial roofs (same tint and texture mean as the tile roofs they replace), eave box and rainwater parts
M("IW_Roof_SlateGrey", (0.66, 0.67, 0.68), T("RoofSlate"), T("RoofSlate", "Normal"), 0.3, tiling=(0.5, 0.5),
  note="slate (colonial) roof, 182 mm courses; U1 roofing by era")
M("IW_Roof_SlateDark", (0.40, 0.41, 0.43), T("RoofSlate"), T("RoofSlate", "Normal"), 0.3, tiling=(0.5, 0.5))
M("IW_Bldg_Fascia", (0.86, 0.85, 0.82), None, None, 0.3, note="painted fascia / barge boards (hana-kakushi, hafu)")
M("IW_Bldg_FasciaBrown", (0.36, 0.29, 0.23), None, None, 0.3)
M("IW_Bldg_Soffit", (0.78, 0.78, 0.76), None, None, 0.1, note="eave soffit board (noki-ten)")
M("IW_Bldg_PipeIvory", (0.86, 0.83, 0.74), None, None, 0.3, note="gutters / downpipes / AC pipe ducts, ivory")
M("IW_Bldg_PipeBrown", (0.36, 0.29, 0.23), None, None, 0.3, note="gutters / downpipes, brown")
M("IW_Bldg_SolarCollector", (0.30, 0.34, 0.40), None, None, 0.75, 0.2, note="solar water heater collector glazing (太陽熱温水器)")

ROOF_MAT = {"grey": "IW_Roof_TileGrey", "dark_grey": "IW_Roof_TileDark", "blue_glazed": "IW_Roof_TileBlue",
            "dark_metal": "IW_Roof_MetalDark"}


def rainpipe(mb, F, a, ztop):
    """Downpipe of a flat roof: 60 mm round pipe from a scupper box at the parapet, brackets every 1 m, shoe (R§2.2)."""
    dm = dmb(mb)
    d = 0.065
    fbox(dm, F, a - 0.09, a + 0.09, ztop - 0.55, ztop - 0.3, 0.0, 0.14, "IW_Bldg_PipeGrey")
    tube(dm, [F.P(a, ztop - 0.55, d), F.P(a, 0.12, d), F.P(a, 0.03, d + 0.09)], 0.03, "IW_Bldg_PipeGrey", sides=8)
    zz = 1.0
    while zz < ztop - 0.7:
        fbox(dm, F, a - 0.035, a + 0.035, zz, zz + 0.03, 0.0, d + 0.035, "IW_Bldg_PipeGrey")
        zz += 1.0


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


# U1 roofing by era (R§2.2, R§5 items 2 and 14): J-tile courses with an eave row of round lips, noshi ridge stacks and oni
# end tiles; slate (colonial) courses with folded steel caps; metal plain. Course pitch matches the RoofTile texture rows.
ROOF_STYLE = {"IW_Roof_TileGrey": "jtile", "IW_Roof_TileDark": "jtile", "IW_Roof_TileBlue": "jtile",
              "IW_Roof_SlateGrey": "slate", "IW_Roof_SlateDark": "slate"}
COURSE = {"jtile": (2.0 / 9, 0.028), "slate": (2.0 / 11, 0.012)}   # (course pitch along the slope, step height), metres
TILE_PITCH = 2.0 / 7          # J-tile roll pitch across the slope (RoofTile texture columns)


def plane_frame(poly):
    """(eave origin, eave direction e, up-slope direction s, upward normal n, slope length) of a roof plane whose first edge is
    the eave."""
    P0 = poly[0]
    e = norm(sub(poly[1], P0))
    n = newell(poly)
    if n[2] < 0:
        n = mul(n, -1)
    s = norm(cross(n, e))
    if dot(s, sub(poly[2], P0)) < 0:
        s = mul(s, -1)
    return P0, e, s, n, max(dot(sub(p, P0), s) for p in poly)


def roof_plane(mb, poly, mat, t, keep_edge, style):
    """One roof plane (top outline poly, first edge = eave): stepped courses for tile / slate (each course tilted so its lower
    edge stands `h` proud, the riser faces down the slope), slab underside and the chosen edge faces."""
    if style not in COURSE:
        extrude_down(mb, poly, t, mat, slope_basis(poly), keep_edge)
        return
    c, h = COURSE[style]
    P0, e, s, n, vmax = plane_frame(poly)
    k = 0
    while k * c < vmax - 1e-4:
        v0 = k * c
        v1 = min(vmax, v0 + c)
        cp = _clip(poly, lambda p: dot(sub(p, P0), s) - v0)
        cp = _clip(cp, lambda p: v1 - dot(sub(p, P0), s)) if len(cp) >= 3 else []
        if len(cp) >= 3:
            ds = [dot(sub(p, P0), s) for p in cp]
            top = [add(p, mul(n, h * (1 - (d - v0) / c))) for p, d in zip(cp, ds)]
            mb.poly_n(top, n, mat, [(dot(p, e), d) for p, d in zip(cp, ds)])
            lo = [p for p, d in zip(cp, ds) if abs(d - v0) < 1e-5]
            if len(lo) >= 2 and dot(sub(lo[-1], lo[0]), sub(lo[-1], lo[0])) > 1e-6:
                q0, q1 = lo[0], lo[-1]
                mb.poly_n([q0, q1, add(q1, mul(n, h)), add(q0, mul(n, h))], mul(s, -1), mat,
                          [(dot(q0, e), v0 - 0.03), (dot(q1, e), v0 - 0.03), (dot(q1, e), v0), (dot(q0, e), v0)])
        k += 1
    bot = [(p[0], p[1], p[2] - t) for p in poly]
    mb.poly(bot[::-1], mat)
    for i in range(len(poly)):
        if keep_edge(i):
            a, b = poly[i], poly[(i + 1) % len(poly)]
            mb.poly([bot[i], bot[(i + 1) % len(poly)], b, a], mat)


def roll(mb, p0, p1, r, up, mat, segs=4, cap0=True, cap1=False):
    """Upper half-cylinder from p0 to p1 around `up` (J-tile roll, ridge cap), optional half-disc end caps."""
    dn = norm(sub(p1, p0))
    side = norm(cross(dn, up))
    u2 = norm(cross(side, dn))
    ring = [add(mul(side, math.cos(math.pi * i / segs) * r), mul(u2, math.sin(math.pi * i / segs) * r)) for i in range(segs + 1)]
    L = math.sqrt(dot(sub(p1, p0), sub(p1, p0)))
    for i in range(segs):
        c0, c1 = ring[i], ring[i + 1]
        mb.poly_n([add(p0, c0), add(p0, c1), add(p1, c1), add(p1, c0)], norm(add(c0, c1)), mat,
                  [(i * 0.05, 0), ((i + 1) * 0.05, 0), ((i + 1) * 0.05, L), (i * 0.05, L)])
    if cap0:
        mb.poly_n([add(p0, c) for c in ring], mul(dn, -1), mat)
    if cap1:
        mb.poly_n([add(p1, c) for c in ring], dn, mat)


def oni(mb, p, out, sc, mat):
    """Oni-gawara end tile: a horned plaque 0.58 x 0.46 (x sc) facing `out` (horizontal), base at p (R§2.2: 0.35-0.60 tall)."""
    o = norm((out[0], out[1], 0.0))
    side = norm(cross(Z, o))
    outline = [(-0.27, 0.0), (0.27, 0.0), (0.29, 0.28), (0.21, 0.42), (0.12, 0.33), (0.0, 0.46), (-0.12, 0.33), (-0.21, 0.42),
               (-0.29, 0.28)]
    th = 0.09 * max(sc, 0.7)

    def P(u, w, d):
        return add(add(add(p, mul(side, u * sc)), (0.0, 0.0, w * sc)), mul(o, d))
    cu, cw = 0.0, 0.2
    for d, nn in ((0.06, o), (0.06 - th, mul(o, -1))):
        for i in range(len(outline)):
            a, b = outline[i], outline[(i + 1) % len(outline)]
            mb.poly_n([P(cu, cw, d), P(a[0], a[1], d), P(b[0], b[1], d)], nn, mat)
    for i in range(len(outline)):
        a, b = outline[i], outline[(i + 1) % len(outline)]
        en = norm(add(mul(side, b[1] - a[1]), (0, 0, -(b[0] - a[0]))))
        if dot(en, add(mul(side, (a[0] + b[0]) / 2 - cu), (0, 0, (a[1] + b[1]) / 2 - cw))) < 0:
            en = mul(en, -1)
        mb.poly_n([P(a[0], a[1], 0.06), P(b[0], b[1], 0.06), P(b[0], b[1], 0.06 - th), P(a[0], a[1], 0.06 - th)], en, mat)


def line_up(dn):
    """Unit vector perpendicular to the line direction dn in its vertical plane, pointing up."""
    hz = cross(dn, Z)
    if dot(hz, hz) < 1e-9:
        return (1.0, 0.0, 0.0)
    up = norm(cross(hz, dn))
    return up if up[2] > 0 else mul(up, -1)


def ridge_stack(mb, a, b, mat, style, layers=2, w0=0.26, oni_a=0.0, oni_b=0.0, sink=0.03):
    """Ridge along a -> b. J-tile: `layers` noshi courses (35 mm, each 20 mm narrower) under a round kanmuri cap, oni plaques
    of size oni_a / oni_b at the ends (0 = none). Slate / metal: folded steel cap 0.18 wide, 50 mm tall."""
    dn = norm(sub(b, a))
    up = line_up(dn)
    side = norm(cross(dn, up))
    a2, b2 = sub(a, mul(dn, 0.03)), add(b, mul(dn, 0.03))
    A = sub(b2, a2)
    if style == "jtile":
        z = -sink
        for j in range(layers):
            w = w0 - 0.02 * j
            o = add(add(a2, mul(side, -w / 2)), mul(up, z))
            obox(mb, o, A, mul(side, w), mul(up, 0.035), mat, skip=[mul(up, -1)])
            z += 0.035
        roll(mb, add(a2, mul(up, z)), add(b2, mul(up, z)), 0.085, up, mat, segs=5, cap0=True, cap1=True)
        if oni_a > 0:
            oni(mb, add(a2, mul(up, -sink - 0.04)), mul(dn, -1), oni_a, mat)
        if oni_b > 0:
            oni(mb, add(b2, mul(up, -sink - 0.04)), dn, oni_b, mat)
    else:
        top = mul(up, 0.05)
        for sgn in (-1, 1):
            edge = add(mul(side, 0.09 * sgn), mul(up, 0.0))
            pts = [add(a2, top), add(b2, top), add(b2, edge), add(a2, edge)]
            mb.poly_n(pts, norm(add(mul(side, 0.6 * sgn), up)), mat)
            mb.poly_n(pts[::-1], norm(add(mul(side, -0.6 * sgn), mul(up, -1))), mat)


def eave_lips(mb, poly, mat, r=0.072, L=0.30):
    """J-tile eave row (noki-gawara): a round lip on every roll of the first course, so the eave edge reads scalloped against
    the sky (R§2.2: rounded front lip 50-60 mm)."""
    c, h = COURSE["jtile"]
    P0, e, s, n, vmax = plane_frame(poly)
    ua = dot(P0, e)
    Le = math.sqrt(dot(sub(poly[1], P0), sub(poly[1], P0)))
    k0 = math.ceil((ua - TILE_PITCH * 0.25) / TILE_PITCH)
    k = k0
    while True:
        u = TILE_PITCH * (k + 0.25)
        x = u - ua
        k += 1
        if x > Le - 0.12:
            break
        if x < 0.12:
            continue
        base = add(add(add(P0, mul(e, x)), mul(n, h * 0.5)), mul(s, -0.004))   # U1 r3: lip face 4 mm proud of the riser (no z-fight)
        roll(mb, base, add(base, mul(s, L)), r, n, mat, segs=4, cap0=True)


def _pipe_path_down(mb, pts, mat, r=0.03):
    tube(mb, pts, r, mat, sides=8)


def roof_pitched(mb, W, D, z_eave, z_ridge, kind, mat, wall_mat, overhang=0.6, verge=0.35, t=0.14, caps=False,
                 gutter=True, cap_mat=None, style=None, fascia_mat=None, pipe_mat=None, pipes=True):
    """Hip or gable roof over the box [-W/2, W/2] x [-D/2, D/2]; ridge along the longer side.
    Built in a frame with the long axis = X, rotated by 90 deg when D > W.
    U1 (R§2.2): courses per roofing era, eave box (fascia 0.19, horizontal soffit with a vent strip), half-round 120 mm gutters
    on brackets every 0.55 m, 60 mm downpipes with swan-necks, J-tile eave lips / verge rolls / noshi ridges with oni tiles."""
    swap = D > W
    Lx, Ly = (D / 2, W / 2) if swap else (W / 2, D / 2)
    style = style or ROOF_STYLE.get(mat, "metal")
    urng = U()
    fascia_mat = fascia_mat or ("IW_Bldg_Fascia", "IW_Bldg_FasciaBrown", "IW_Bldg_SteelGrey")[
        0 if urng.random() < 0.45 else (1 if urng.random() < 0.55 else 2)]
    pipe_mat = pipe_mat or ("IW_Bldg_PipeGrey" if urng.random() < 0.5 else ("IW_Bldg_PipeBrown" if urng.random() < 0.5 else "IW_Bldg_PipeIvory"))

    def R(p):
        return (-p[1], p[0], p[2]) if swap else p

    o = overhang
    s = (z_ridge - z_eave) / Ly
    ze = z_eave - s * o
    zr = z_ridge
    out = MB()
    det = dmb(mb) if CTX.det is not None else out
    cm = cap_mat or mat
    h = COURSE.get(style, (0, 0.0))[1]
    if kind == "gable":
        R0, R1 = (-Lx - verge, 0, zr), (Lx + verge, 0, zr)
        front = [(-Lx - verge, -Ly - o, ze), (Lx + verge, -Ly - o, ze), R1, R0]
        back = [(Lx + verge, Ly + o, ze), (-Lx - verge, Ly + o, ze), R0, R1]
        planes = [[R(p) for p in poly] for poly in (front, back)]
        for pr in planes:
            roof_plane(out, pr, mat, t, lambda i: i != 2, style)
        for sx in (-1, 1):
            tri = [(sx * Lx, -Ly * sx, z_eave), (sx * Lx, Ly * sx, z_eave), (sx * Lx, 0, zr - 0.02)]
            out.poly([R(p) for p in tri], wall_mat)
        x0, x1, y0, y1 = -Lx - verge, Lx + verge, -Ly - o, Ly + o
        runs = [((x0, y0), (x1, y0), (0, -1)), ((x1, y1), (x0, y1), (0, 1))]
    else:
        rl = max(0.0, Lx - Ly)
        R0, R1 = (-rl, 0, zr), (rl, 0, zr)
        x0, x1, y0, y1 = -Lx - o, Lx + o, -Ly - o, Ly + o
        polys = [[(x0, y0, ze), (x1, y0, ze), R1, R0], [(x1, y1, ze), (x0, y1, ze), R0, R1],
                 [(x1, y0, ze), (x1, y1, ze), R1], [(x0, y1, ze), (x0, y0, ze), R0]]
        planes = []
        for poly in polys:
            if len(poly) == 4 and rl < 1e-3:
                poly = poly[:3]
            pr = [R(p) for p in poly]
            planes.append(pr)
            roof_plane(out, pr, mat, t, lambda i: i == 0, style)
        runs = [((x0, y0), (x1, y0), (0, -1)), ((x1, y0), (x1, y1), (1, 0)), ((x1, y1), (x0, y1), (0, 1)), ((x0, y1), (x0, y0), (-1, 0))]
    # ---- eave box: fascia (behind the tile drip edge), horizontal soffit with a vent strip
    fi = 0.05 if style == "jtile" else 0.012
    fh = max(0.19, t + 0.07)
    zs = ze - fh
    zt = ze - min(t, 0.1) * 0.5
    for ri, ((ax, ay), (bx, by), (nx, ny)) in enumerate(runs):
        dx, dy = bx - ax, by - ay
        Lr = math.hypot(dx, dy)
        ex, ey = dx / Lr, dy / Lr
        hip_run = kind != "gable"
        ins = fi if hip_run else 0.0      # fascia ends meet at the hip corners; gable fascia runs under the barge boards

        def RP(u, d, z):   # point u along the run, d inward from the eave line
            return R((ax + ex * u - nx * d, ay + ey * u - ny * d, z))
        a_f0, a_f1 = ins, Lr - ins
        fq = [RP(a_f0, fi, zs), RP(a_f1, fi, zs), RP(a_f1, fi, zt), RP(a_f0, fi, zt)]
        nrm = R((nx, ny, 0.0))
        out.poly_n(fq, nrm, fascia_mat)
        mi = 0.025 if hip_run else 0.0   # r3: bottom strips mitred at the hip corners (were overlapping squares)
        out.poly_n([RP(a_f0, fi, zs), RP(a_f1, fi, zs), RP(a_f1 - mi, fi + 0.025, zs), RP(a_f0 + mi, fi + 0.025, zs)], (0, 0, -1),
                   fascia_mat)
        # soffit: from behind the fascia to the wall line (inset o), trapezoid on hip runs
        wi = o if hip_run else o
        if hip_run:
            sq = [RP(fi + 0.025, fi + 0.025, zs), RP(Lr - fi - 0.025, fi + 0.025, zs), RP(Lr - wi, wi, zs), RP(wi, wi, zs)]
        else:
            sq = [RP(0.03, fi + 0.025, zs), RP(Lr - 0.03, fi + 0.025, zs), RP(Lr - 0.03, wi, zs), RP(0.03, wi, zs)]
        out.poly_n(sq, (0, 0, -1), "IW_Bldg_Soffit", uv=[(0, 0), (Lr, 0), (Lr, wi), (0, wi)])
        if wi > 0.25:
            v0, v1 = (wi, wi) if hip_run else (0.3, 0.3)
            out.poly_n([RP(v0, wi - 0.09, zs - 0.002), RP(Lr - v1, wi - 0.09, zs - 0.002), RP(Lr - v1, wi - 0.06, zs - 0.002),
                        RP(v0, wi - 0.06, zs - 0.002)], (0, 0, -1), "IW_Bldg_SteelDark")
        if not gutter:
            continue
        # ---- half-round gutter 120 mm, hung just under the drip edge, bead on the outer lip, brackets every 0.55 m
        gr = 0.06
        gd = fi - 0.075                     # centre line, measured inward from the eave line (negative: outside)
        gz = ze - min(t, 0.1) - 0.035 - 0.003 * (ri % 2)   # U1 r3: crossing hip-corner runs 3 mm apart (no coplanar faces)
        ext = (0.075 - fi + gr) if hip_run else 0.0
        g0, g1 = -ext, Lr + ext
        tube(det, [RP(g0, gd, gz), RP(g1, gd, gz)], gr, pipe_mat, sides=5, half=True)
        pipe4(det, RP(g0, gd - gr - 0.006, gz + 0.004), RP(g1, gd - gr - 0.006, gz + 0.004), 0.014, pipe_mat)
        if not hip_run:
            for uu, sg in ((g0, -1), (g1, 1)):
                det.poly_n([RP(uu, gd - gr * math.cos(math.pi * i / 4), gz - gr * math.sin(math.pi * i / 4)) for i in range(5)],
                           R((ex * sg, ey * sg, 0.0)), pipe_mat)
        for uu in slots(Lr, 0.25, 0.55):
            p_in, p_out = RP(uu, fi, gz + 0.001), RP(uu, gd - gr - 0.02, gz + 0.001)   # r3: 3 mm under the bead's faces
            pipe4(det, p_in, p_out, 0.012, "IW_Bldg_SteelGrey" if pipe_mat == "IW_Bldg_PipeGrey" else pipe_mat)
        # ---- downpipes with swan-necks (1 per run, near a wall corner; R§2.2 one per 8-10 m of gutter, at the corners)
        if not pipes:
            continue
        nb = R((nx, ny, 0.0))
        wall_half = (Lr - 2 * o) / 2 if hip_run else Lx
        if nb[1] < -0.7 or nb[1] > 0.7:
            ends = [0] if urng.random() < 0.5 else [1]
        elif swap and abs(nb[0]) > 0.7 and kind == "gable":
            ends = [None]
        else:
            continue
        for end in ends:
            cands = [Lr / 2 - wall_half + 0.3, Lr / 2 + wall_half - 0.3]
            if end is None:   # the end nearer the street (building -y)
                end = 0 if RP(cands[0], 0, 0)[1] < RP(cands[1], 0, 0)[1] else 1
            uu = cands[end]
            zp1 = zs - 0.10
            dz = (o - 0.09 - gd) * 0.9
            pts = [RP(uu, gd, gz - gr + 0.01), RP(uu, gd, zp1), RP(uu, o - 0.065, zp1 - dz), RP(uu, o - 0.065, 0.16),
                   RP(uu, o - 0.17, 0.04)]
            tube(det, pts, 0.03, pipe_mat, sides=8)
            zz = 1.0
            while zz < zp1 - dz - 0.4:
                pipe4(det, RP(uu, o, zz), RP(uu, o - 0.07, zz), 0.035, pipe_mat)
                zz += 1.0
    # ---- verges (gable): barge boards, J-tile verge rolls
    if kind == "gable":
        for sx in (-1, 1):
            xv = sx * (Lx + verge)
            for ye in (-Ly - o, Ly + o):
                # U1 r3: the barge board stands 4 mm proud of the verge (slab edge) and 5 mm past the eave line, so its faces
                # never lie in the plane of the slab edge faces or the gutter end caps (review U1-2 Buildings 1)
                xb = xv + sx * 0.004
                A0, A1 = (xb, ye, ze - t * 0.3), (xb, 0.0, zr - t * 0.3)
                A0 = add(A0, mul(norm(sub(A0, A1)), 0.005))
                obox(out, R(A0), R(sub(A1, A0)), R((-sx * 0.034, 0, 0)), (0, 0, -0.2), fascia_mat)
                if style == "jtile":
                    B0 = (xv - sx * 0.07, ye, ze + h)
                    B1 = (xv - sx * 0.07, 0.0, zr + h * 0.5)
                    pl = planes[0] if ye < 0 else planes[1]
                    roll(det if CTX.det is not None else out, R(B0), R(B1), 0.07, plane_frame(pl)[3], cm, segs=4, cap0=True)
    # ---- J-tile eave lips, ridges
    if style == "jtile":
        for pr in planes:
            eave_lips(det if CTX.det is not None else out, pr, mat)
        heavy = caps
        if kind == "gable":
            ridge_stack(out, R((-Lx - verge, 0, zr + h)), R((Lx + verge, 0, zr + h)), cm, "jtile", layers=5 if heavy else 3,
                        oni_a=1.0 if heavy else 0.7, oni_b=1.0 if heavy else 0.7)
        else:
            rl = max(0.0, Lx - Ly)
            if rl > 0.05:
                ridge_stack(out, R((-rl, 0, zr + h)), R((rl, 0, zr + h)), cm, "jtile", layers=5 if heavy else 2,
                            oni_a=1.0 if heavy else 0.0, oni_b=1.0 if heavy else 0.0)
            for (cx, cy), rx in (((x0, y0), -rl), ((x1, y0), rl), ((x1, y1), rl), ((x0, y1), -rl)):
                ridge_stack(out, R((cx, cy, ze + h)), R((rx, 0, zr + h)), cm, "jtile", layers=3 if heavy else 2, w0=0.24,
                            oni_a=0.55 if heavy else 0.0, sink=0.04)
    else:
        if kind == "gable":
            ridge_stack(out, R((-Lx - verge, 0, zr + h)), R((Lx + verge, 0, zr + h)), cm, style)
        else:
            rl = max(0.0, Lx - Ly)
            if rl > 0.05:
                ridge_stack(out, R((-rl, 0, zr + h)), R((rl, 0, zr + h)), cm, style)
            for (cx, cy), rx in (((x0, y0), -rl), ((x1, y0), rl), ((x1, y1), rl), ((x0, y1), -rl)):
                ridge_stack(out, R((cx, cy, ze + h)), R((rx, 0, zr + h)), cm, style)
    mb.append(out)
    return ze


def roof_flat(mb, pts, z_top, parapet, coping="IW_Bldg_SteelGrey", inset=0.15):
    """Flat roof with parapet over a convex footprint polygon pts (CCW, 2D)."""
    inner = offset_convex(pts, inset)
    zr = z_top - parapet
    mb.poly([(p[0], p[1], zr) for p in inner], "IW_Roof_Flat")
    n = len(pts)
    oo = offset_convex(pts, -0.03)          # U1: coping cap (kasagi) 30 mm over both faces, 40 mm drip lip outside (R§0 bevel/
    ii = offset_convex(pts, inset + 0.03)   # shadow line at every parapet top)
    zc = z_top + 0.04
    for i in range(n):
        j = (i + 1) % n
        a, b = inner[i], inner[j]
        A, B = pts[i], pts[j]
        # inner parapet face (normal inward)
        mb.poly([(b[0], b[1], zr), (a[0], a[1], zr), (a[0], a[1], z_top), (b[0], b[1], z_top)], "IW_Bldg_Concrete")
        mb.poly([(oo[i][0], oo[i][1], zc), (oo[j][0], oo[j][1], zc), (ii[j][0], ii[j][1], zc), (ii[i][0], ii[i][1], zc)], coping)
        mb.poly([(oo[i][0], oo[i][1], z_top - 0.04), (oo[j][0], oo[j][1], z_top - 0.04), (oo[j][0], oo[j][1], zc), (oo[i][0], oo[i][1], zc)], coping)
        mb.poly([(A[0], A[1], z_top - 0.04), (oo[i][0], oo[i][1], z_top - 0.04), (oo[j][0], oo[j][1], z_top - 0.04), (B[0], B[1], z_top - 0.04)], coping)
        mb.poly([(ii[j][0], ii[j][1], z_top - 0.02), (ii[i][0], ii[i][1], z_top - 0.02), (ii[i][0], ii[i][1], zc), (ii[j][0], ii[j][1], zc)], coping)
        mb.poly([(b[0], b[1], z_top - 0.02), (ii[j][0], ii[j][1], z_top - 0.02), (ii[i][0], ii[i][1], z_top - 0.02), (a[0], a[1], z_top - 0.02)], coping)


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


def roof_mat_of(b):
    return ROOF_MAT.get(b.get("roof_color", "grey"), "IW_Roof_TileGrey")


def add_roof(mb, b, W, D, z_eave, wall_mat, rng, overhang=0.6, caps=None, t=0.14, gutter=True, shed_mat=None):
    H = float(b["height"]); roof = b["roof"]
    rm = roof_mat_of(b)
    if roof in ("hip", "hip_tile", "gable"):
        kind = "gable" if roof == "gable" else "hip"
        u = U()
        # U1 roofing by era (R§2.2, R§5 item 14): hip_tile = old J-tile house; plain hip / gable houses and shops: half of the grey
        # ones get 1980s-2010s slate; eaves 0.6-0.9 m on houses (R§2.2 [V]), 0.45-0.6 on shop houses
        if roof != "hip_tile" and b["type"] in ("A", "C") and rm in ("IW_Roof_TileGrey", "IW_Roof_TileDark") and u.random() < 0.5:
            rm = rm.replace("Tile", "Slate")
        if b["type"] == "A" and abs(overhang - 0.6) < 1e-9:
            overhang = (0.65 + 0.15 * u.random()) if roof == "hip_tile" else (0.6 + 0.3 * u.random())
        elif b["type"] == "C" and abs(overhang - 0.6) < 1e-9:
            overhang = 0.45 + 0.15 * u.random()
        st = ROOF_STYLE.get(rm, "metal")
        CTX.roof_style, CTX.roof_overhang = st, overhang   # U2: solar water heaters go on J-tile roofs only
        if abs(t - 0.14) < 1e-9:
            t = 0.08 if st == "jtile" else (0.05 if st == "slate" else t)
        roof_pitched(mb, W, D, z_eave, H, kind, rm, wall_mat, overhang=overhang, caps=(roof == "hip_tile") if caps is None else caps,
                     t=t, gutter=gutter)
    elif roof == "shed":
        lo, hi = H - 0.9, H
        sm = shed_mat or ("IW_Roof_Galvalume" if b["type"] == "B" else rm)
        # sloped wall tops: front low, back high
        for sx in (-1, 1):
            x = sx * W / 2
            pts = [(x, -D / 2, lo), (x, D / 2, hi), (x, D / 2, lo)]
            mb.poly_n(pts, (sx, 0, 0), wall_mat)
        box(mb, -W / 2, W / 2, D / 2 - 0.001, D / 2, lo, hi, wall_mat, skip=((0, 0, -1), (0, -1, 0), (1, 0, 0), (-1, 0, 0), Z))
        # U1 (R§2.2): 2010s box house, zero eave (nokizero) galvalume shed with 25 mm standing seams every 0.455 m and a deep
        # 0.22 m fascia all round, a 60 mm downpipe at a front corner
        o, sv = 0.06, 0.04
        s = (hi - lo) / D
        top = [(-W / 2 - sv, -D / 2 - o, lo - s * o), (W / 2 + sv, -D / 2 - o, lo - s * o),
               (W / 2 + sv, D / 2 + o, hi + s * o), (-W / 2 - sv, D / 2 + o, hi + s * o)]
        top = [(p[0], p[1], p[2] + 0.06) for p in top]
        extrude_down(mb, top, 0.06, sm, slope_basis(top), lambda i: True)
        dm = dmb(mb)
        for x in slots(W + 2 * sv, 0.1, 0.455):
            xx = -W / 2 - sv + x
            p0 = (xx, -D / 2 - o, lo - s * o + 0.06)
            p1 = (xx, D / 2 + o, hi + s * o + 0.06)
            for sg in (-1, 1):
                q = [(xx + sg * 0.015, p0[1], p0[2]), (xx + sg * 0.015, p1[1], p1[2]), (xx, p1[1], p1[2] + 0.025), (xx, p0[1], p0[2] + 0.025)]
                dm.poly_n(q, norm((sg * 0.025, 0.0, 0.015)), sm)
        fm = "IW_Bldg_SteelDark" if U().random() < 0.6 else sm
        ft = 0.22
        for (ax, ay, az), (bx, by, bz), nn in ((top[0], top[1], (0, -1, 0)), (top[1], top[2], (1, 0, 0)), (top[2], top[3], (0, 1, 0)),
                                               (top[3], top[0], (-1, 0, 0))):
            off = (nn[0] * 0.02, nn[1] * 0.02)
            q = [(ax + off[0], ay + off[1], az - ft), (bx + off[0], by + off[1], bz - ft), (bx + off[0], by + off[1], bz + 0.02),
                 (ax + off[0], ay + off[1], az + 0.02)]
            mb.poly_n(q, nn, fm)
            mb.poly_n([(ax, ay, az - ft), (bx, by, bz - ft), q[1], q[0]], (0, 0, -1), fm)
        rainpipe(mb, rect_facades(-W / 2, W / 2, -D / 2, D / 2)[0], 0.15 if U().random() < 0.5 else W - 0.15, lo + 0.05)
    else:
        roof_flat(mb, rect(W, D), H, H - z_eave if z_eave < H else 0.5)


def roof_kit(mb, b):
    """ST-11 on the core buildings: tank, lift hut, railing and aerial on flat roofs of offices, flats and shops of 3 and more storeys."""
    if b.get("roof") != "flat" or b["type"] not in ("C", "E", "F") or CTX.kit is None or b["id"] in ("b_p2_clinic", "b_p3_store") or b.get("scaffolding") or CTX.notes.get("own_roof"):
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
