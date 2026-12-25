"""yard.py - the front yard of a house: block walls, fences, gate piers, letter box and lamp, parking pads, carports. Garden walls of the layout belong to the
streets owner (streets_world.py). Contracts: Design/AssetQuality/buildings/MODULES.md."""
import math

from .core import CAR_DIMS, CTX, FILL, M, MB, T, TEXREL, U, V, YARD, Z, _clip, bevel_slab, box, dmb, Fa, fbox, fill_on, fprofile, mul, own_rng, pole_r, poles_on, props_on, to_local

# U1 round 2 (R§2.3, R§2.5): front-yard block walls at the streets owner's numbers, gate piers, entrance items, carports, pads
M("IW_Bldg_ConcretePad", (0.80, 0.80, 0.78), T("Concrete"), None, 0.05, tiling=(0.25, 0.25), note="parking pads")
M("IW_Bldg_BlockWall", (1, 1, 1), T("Block"), T("Block", "Normal"), 0.05, tiling=(0.5, 0.5),
  note="concrete-block front walls 390 x 190 mm (W§5)")
M("IW_Bldg_BlockMortar", (0.34, 0.34, 0.32), None, None, 0.05, note="recessed mortar joints (block walls, pad cut joints)")
M("IW_Bldg_WallCap", (0.84, 0.84, 0.82), T("Concrete"), None, 0.08, tiling=(0.25, 0.25),
  note="block wall footing, capping (kasagi) and pier caps")
M("IW_Bldg_BlockPierced", (1, 1, 1), T("BlockPierced"), None, 0.05, cutout=True,
  note="decorative pierced block row, UV u = s / 1.6 m, v = 0..1 over the 0.2 m course")
M("IW_Bldg_ContactShadow", (0, 0, 0), T("ContactShadow"), None, 0.0, transparent=1.0,
  note="wall-foot contact shadow decal (chunk object *_decal: no collider)")
M("IW_Bldg_OilStain", (0, 0, 0), T("OilStain"), None, 0.2, transparent=1.0, note="oil stain on parking pads (decal)")
M("IW_Bldg_Mailbox", (0.24, 0.22, 0.20), None, None, 0.45, 0.5, note="post / pier mailbox, dark bronze")
M("IW_Bldg_Nameplate", (0.80, 0.78, 0.72), None, None, 0.35, note="BLANK nameplate (no 表札 text, W§5a)")
M("IW_Bldg_Polycarbonate", (0.50, 0.42, 0.30), None, None, 0.8, transparent=0.45, note="carport roof, bronze polycarbonate")
M("IW_Bldg_Fence", (1, 1, 1), T("Fence"), None, 0.3, 0.3, cutout=True)

M("IW_Bldg_GravelBed", (0.80, 0.80, 0.78), TEXREL + "/Nature_Gravel/Nature_Gravel_Color.png", None, 0.02, tiling=(0.65, 0.65), note="strip of gravel along the foundation (防犯砂利)")
M("IW_Bldg_Nureen", (0.50, 0.46, 0.40), None, None, 0.06, finish="wood_grey", note="bench of boards under a garden window (濡れ縁), grey with age")
M("IW_Bldg_DeckBoards", (0.43, 0.29, 0.19), None, None, 0.12, finish="wood", note="wood deck, stained")

LAYOUT_WALLS = []
# U1 round 2 (review U1-1 Buildings 1, 2, 4; R§2.3, R§2.5): the front-yard block walls use the visual language of the streets
# owner's layout walls (streets_world.block_wall: footing 50 mm proud, 400 x 200 module with 4 mm recessed bed joints as geometry,
# pierced decorative row with real webs, capping 25 mm wider each side, buttresses over 1.2 m, contact shadow at the foot), gate
# piers with a cap carry the intercom, mailbox and a BLANK nameplate (no 表札), parking pads fit the layout car on them (cut joints,
# oil stain), a few get an aluminium carport.
YARD_Z0 = 0.06          # top of the concrete footing; block courses of 0.2 m start here (streets_world.WALL_Z0)


def seg_frame(a, b):
    """Facade frame of a wall run from 2D point a to b (r along the run, n on its right)."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    r = (dx / L, dy / L, 0.0)
    return Fa((a[0], a[1], 0.0), r, (r[1], -r[0], 0.0), L)


def block_run(mb, dm, dec, F, s0, s1, bh, pierced=False, ends=(True, True), us=0.0, buttress=0, cap_from=0.0,
              wall="IW_Bldg_BlockWall", foot_dz=0.0):
    """One straight block wall run along F from s0 to s1 (R§2.3). Returns the built height (footing + whole courses).
    foot_dz raises the footing top (r3: side returns +3 mm, so their footing does not share the front footing's top plane)."""
    t = 0.15 if bh > 1.0 + 1e-6 else 0.12
    zc = YARD_Z0
    nc = max(1, int(round((bh - zc) / 0.2)))
    bh = zc + 0.2 * nc
    L = s1 - s0
    YARD["wall_m"] += L
    YARD["pierced_m"] += L if pierced and nc >= 3 else 0.0
    hb = t / 2 + 0.05
    fprofile(mb, F, s0 - (0.055 if ends[0] else 0.0), s1 + (0.055 if ends[1] else 0.0),   # r3: 5 mm past a side-return footing
             [(-hb, -0.08), (hb, -0.08), (hb, zc - 0.012 + foot_dz), (hb - 0.012, zc + foot_dz), (-hb + 0.012, zc + foot_dz),
              (-hb, zc - 0.012 + foot_dz)], "IW_Bldg_WallCap")
    pk = nc - 2 if pierced and nc >= 3 else -9
    for sg in (1, -1):
        nrm = mul(F.n, sg)
        df, dg = sg * t / 2, sg * (t / 2 - 0.004)

        def U_(ss):
            return sg * (us + ss - s0)
        for k in range(nc):
            z0, z1 = zc + 0.2 * k, zc + 0.2 * (k + 1)
            if k == pk:
                continue
            zf0 = z0 + (0.005 if k > 0 and k - 1 != pk else 0.0)
            zf1 = z1 - (0.005 if k < nc - 1 and k + 1 != pk else 0.0)
            mb.poly_n([F.P(s0, zf0, df), F.P(s1, zf0, df), F.P(s1, zf1, df), F.P(s0, zf1, df)], nrm, wall,
                      [(U_(s0), zf0 - zc - 0.005), (U_(s1), zf0 - zc - 0.005), (U_(s1), zf1 - zc - 0.005), (U_(s0), zf1 - zc - 0.005)])
            if k < nc - 1 and k + 1 != pk and k != pk:   # recessed bed joint, 10 mm high, 4 mm deep
                zj0, zj1 = z1 - 0.005, z1 + 0.005
                mb.poly_n([F.P(s0, zj0, dg), F.P(s1, zj0, dg), F.P(s1, zj1, dg), F.P(s0, zj1, dg)], nrm, "IW_Bldg_BlockMortar")
                mb.poly_n([F.P(s0, zj0, dg), F.P(s1, zj0, dg), F.P(s1, zj0, df), F.P(s0, zj0, df)], Z, wall)
                mb.poly_n([F.P(s0, zj1, dg), F.P(s1, zj1, dg), F.P(s1, zj1, df), F.P(s0, zj1, df)], (0, 0, -1), wall)
        if pk >= 0:   # decorative pierced row: cutout card on both faces, two-sided (the far card is seen through the holes)
            zp0, zp1 = zc + 0.2 * pk, zc + 0.2 * (pk + 1)
            q = [F.P(s0, zp0, df), F.P(s1, zp0, df), F.P(s1, zp1, df), F.P(s0, zp1, df)]
            uv = [(U_(s0) / 1.6, 0), (U_(s1) / 1.6, 0), (U_(s1) / 1.6, 1), (U_(s0) / 1.6, 1)]
            mb.poly_n(q, nrm, "IW_Bldg_BlockPierced", uv)
            mb.poly_n(q, mul(nrm, -1), "IW_Bldg_BlockPierced", uv)
        # contact shadow at the foot: sloped decal from the footing edge 0.35 m out, alpha fades outwards
        o0, o1 = sg * (hb + 0.002), sg * (hb + 0.35)
        dec.poly_n([F.P(s0, 0.025, o0), F.P(s1, 0.025, o0), F.P(s1, -0.045, o1), F.P(s0, -0.045, o1)], Z, "IW_Bldg_ContactShadow",
                   [((us) / 2, 0), ((us + L) / 2, 0), ((us + L) / 2, 1), (us / 2, 1)])
    if pk >= 0:   # bed faces and the webs between the openings (one every 0.4 m, on the block joints)
        zp0, zp1 = zc + 0.2 * pk, zc + 0.2 * (pk + 1)
        mb.poly_n([F.P(s0, zp0, -t / 2), F.P(s1, zp0, -t / 2), F.P(s1, zp0, t / 2), F.P(s0, zp0, t / 2)], Z, wall)
        mb.poly_n([F.P(s0, zp1, -t / 2), F.P(s1, zp1, -t / 2), F.P(s1, zp1, t / 2), F.P(s0, zp1, t / 2)], (0, 0, -1), wall)
        sx = s0 + (math.ceil(us / 0.4 - 1e-6) * 0.4 - us)
        while sx <= s1 + 1e-6:
            if min(s1 - 0.002, sx + 0.01) - max(s0 + 0.002, sx - 0.01) > 0.004:   # r3: 2 mm inside the run ends
                fbox(mb, F, max(s0 + 0.002, sx - 0.01), min(s1 - 0.002, sx + 0.01), zp0, zp1, -t / 2 + 0.002, t / 2 - 0.002, wall,
                     skip_back=False, extra_skip=[Z, (0, 0, -1)])
            sx += 0.4
    for e, want in ((0, -1), (1, 1)):
        if ends[e]:
            ss = s1 if e else s0
            mb.poly_n([F.P(ss, zc, -t / 2), F.P(ss, zc, t / 2), F.P(ss, bh, t / 2), F.P(ss, bh, -t / 2)], mul(F.r, want), wall)
    # capping (笠木): 0.6 m pieces, 6 mm joints over a mortar bed, 25 mm wider each side, 60 mm tall, chamfered top
    hc = t / 2 + 0.025
    cap = [(-hc, bh), (hc, bh), (hc, bh + 0.042), (hc - 0.014, bh + 0.06), (-hc + 0.014, bh + 0.06), (-hc, bh + 0.042)]
    c0 = s0 + cap_from
    mb.poly_n([F.P(c0, bh, -t / 2), F.P(s1, bh, -t / 2), F.P(s1, bh, t / 2), F.P(c0, bh, t / 2)], Z, "IW_Bldg_BlockMortar")
    n = max(1, int(round((s1 - c0) / 0.6)))
    for i in range(n):
        ga = c0 + (s1 - c0) * i / n + (0.003 if i > 0 else 0.0)
        gb = c0 + (s1 - c0) * (i + 1) / n - (0.003 if i < n - 1 else 0.0)
        fprofile(mb, F, ga, gb, cap, "IW_Bldg_WallCap")
    # buttresses (控壁) 0.19 x 0.4 m every 3.4 m on the `buttress` side when the wall is over 1.2 m (R§2.3)
    if bh > 1.2 and buttress:
        nb = int(L // 3.4)
        for k in range(1, nb + 1):
            sb = s0 + (L * k / (nb + 1) if L / (nb + 1) <= 3.4 else 3.4 * k)
            YARD["buttresses"] += 1
            d0, d1 = (t / 2, t / 2 + 0.4) if buttress > 0 else (-t / 2 - 0.4, -t / 2)
            fbox(mb, F, sb - 0.095, sb + 0.095, 0.0, bh - 0.2, d0, d1, wall, skip_back=False,
                 extra_skip=[(0, 0, -1), Z, mul(F.n, -buttress)])
            bevel_slab(mb, Fa(F.P(sb + 0.11, 0, d0 - 0.01 if buttress > 0 else d1 + 0.01), mul(F.r, -1), mul(F.n, buttress), 0.22),
                       0.0, 0.22, bh - 0.2, bh - 0.17, 0.0, 0.42, "IW_Bldg_WallCap", bev=0.008)
    return bh


def fence_top(dm, F, s0, s1, z0, fh, us=0.0):
    """Black steel bar fence on a block wall (block_fence, W§4 A): bar card, top and bottom rails, posts every ~2 m."""
    L = s1 - s0
    q = [F.P(s0, z0, 0), F.P(s1, z0, 0), F.P(s1, z0 + fh, 0), F.P(s0, z0 + fh, 0)]
    uv = [(us, 0), (us + L, 0), (us + L, 1), (us, 1)]
    dm.poly_n(q, F.n, "IW_Bldg_Fence", uv)
    dm.poly_n(q, mul(F.n, -1), "IW_Bldg_Fence", uv)
    fbox(dm, F, s0 + 0.003, s1 - 0.003, z0 + fh - 0.035, z0 + fh, -0.02, 0.02, "IW_Bldg_SteelDark", skip_back=False)   # r3: rails
    fbox(dm, F, s0 + 0.003, s1 - 0.003, z0, z0 + 0.03, -0.015, 0.015, "IW_Bldg_SteelDark", skip_back=False,       # end inside
         extra_skip=[(0, 0, -1)])                                                                                 # the end posts
    npst = max(1, int(math.ceil(L / 2.0)))
    for i in range(npst + 1):
        x = min(s1 - 0.025, max(s0 + 0.025, s0 + L * i / npst))
        fbox(dm, F, x - 0.025, x + 0.025, z0, z0 + fh + 0.01, -0.025, 0.025, "IW_Bldg_SteelDark", skip_back=False,
             extra_skip=[(0, 0, -1)])


def gate_pier(mb, dm, x, y, top, mat, lamp=False):
    """Gate pier (門柱, R§2.5) 0.36 m square with a chamfered 0.42 m cap."""
    YARD["piers"] += 1
    box(mb, x - 0.18, x + 0.18, y - 0.18, y + 0.18, 0.0, top - 0.07, mat)
    Fc = Fa((x - 0.21, y, 0.0), (1, 0, 0), (0, -1, 0), 0.42)
    fprofile(mb, Fc, 0.0, 0.42, [(-0.21, top - 0.07), (0.21, top - 0.07), (0.21, top - 0.03), (0.17, top), (-0.17, top),
                                 (-0.21, top - 0.03)], "IW_Bldg_WallCap")
    if lamp:   # small gate lamp on the cap (unlit globe)
        box(dm, x - 0.08, x + 0.08, y - 0.08, y + 0.08, top, top + 0.03, "IW_Bldg_SteelDark")
        lit = fill_on() and V().random() < 0.7   # U2: most gate lamps are lit at night (night_only_emission)
        FILL["gate_lamps_lit"] += int(lit)
        box(dm, x - 0.065, x + 0.065, y - 0.065, y + 0.065, top + 0.03, top + 0.21, "IW_Bldg_PorchLamp" if lit else "IW_Bldg_LampFrost")
        box(dm, x - 0.075, x + 0.075, y - 0.075, y + 0.075, top + 0.21, top + 0.235, "IW_Bldg_SteelDark", skip=())


def entrance_kit(dm, Fp, ac, z_mail=0.72):
    """Intercom (0.10 x 0.15, centre 1.375), BLANK nameplate and mailbox (0.30 x 0.35 x 0.12) on face Fp around a = ac (R§2.5).
    The nameplate stays blank on purpose: no 表札, no names (W§5a)."""
    YARD["kits"] += 1
    fbox(dm, Fp, ac - 0.15, ac + 0.15, z_mail, z_mail + 0.35, 0.0, 0.12, "IW_Bldg_Mailbox")
    fbox(dm, Fp, ac - 0.11, ac + 0.11, z_mail + 0.28, z_mail + 0.295, 0.12, 0.123, "IW_Bldg_SteelDark", skip_back=False)   # slot
    fbox(dm, Fp, ac - 0.12, ac + 0.12, z_mail + 0.295, z_mail + 0.32, 0.12, 0.128, "IW_Bldg_Mailbox", skip_back=False)    # flap
    fbox(dm, Fp, ac - 0.10, ac + 0.10, z_mail + 0.42, z_mail + 0.52, 0.0, 0.015, "IW_Bldg_Nameplate")
    fbox(dm, Fp, ac - 0.05, ac + 0.05, 1.30, 1.45, 0.0, 0.03, "IW_Bldg_AluFrame")
    fbox(dm, Fp, ac - 0.016, ac + 0.016, 1.395, 1.427, 0.03, 0.036, "IW_Bldg_SteelDark", skip_back=False)    # camera lens
    fbox(dm, Fp, ac - 0.022, ac + 0.022, 1.32, 1.36, 0.03, 0.038, "IW_Bldg_LampFrost", skip_back=False)      # call button
    for zz in (1.37, 1.38):                                                                               # speaker slots
        fbox(dm, Fp, ac - 0.025, ac + 0.025, zz, zz + 0.004, 0.03, 0.032, "IW_Bldg_SteelDark", skip_back=False)


def yard_cars(b, W, D):
    """Layout car props standing on this building's front yard, as local rectangles (x0, x1, y0, y1, id, kit)."""
    yd = float(b.get("yard_depth", 0.0) or 0.0)
    out = []
    if CTX.xf is None:
        return out
    rot = CTX.xf[0]
    c, s_ = math.cos(rot), math.sin(rot)
    for cid, kit, cx, cy, facing in CTX.cars:
        lx, ly = to_local(cx, cy)
        if abs(lx) > W / 2 + 0.5 or not (-D / 2 - yd - 1.0 < ly < -D / 2 + 0.3):
            continue
        cw, cl = CAR_DIMS.get(kit, (1.7, 4.4))
        f = math.radians(facing)
        dx, dy = math.sin(f), math.cos(f)
        ax = (dx * c + dy * s_, -dx * s_ + dy * c)
        ex = abs(ax[0]) * cl / 2 + abs(ax[1]) * cw / 2
        ey = abs(ax[1]) * cl / 2 + abs(ax[0]) * cw / 2
        out.append((lx - ex, lx + ex, ly - ey, ly + ey, cid, kit))
    return out


def porch_steps_side(b, W, D, a_door, w, depth, cars):
    """+1 / -1 when a car on the pad stands in front of the door porch (the steps then run along the wall), else 0; and the
    landing depth that keeps 5 cm off the car."""
    xd = a_door - W / 2
    for x0, x1, y0, y1, _, _ in cars:
        if x0 < xd + w / 2 + 0.35 and x1 > xd - w / 2 - 0.35 and y1 > -D / 2 - depth - 0.05:
            gap = -D / 2 - y1
            side = -1 if (x0 + x1) / 2 > xd else 1
            return side, max(0.25, min(0.35, gap - 0.05))
    return 0, 0.35


LANE_GUTTER = 0.36       # covered U-gutter beside a lane without a kerb (streets_world.GUTTER_W)


def road_cuts(x0, x1, y0, y1):
    """R4S-6: half planes (point, normal) in the yard's coordinates that keep a pad off the lanes: the edge of every lane segment plus its gutter that the
    pad crosses (b_lal_00 stands at a bend: the far end of its pad lay on the asphalt)."""
    out = []
    if CTX.xf is None:
        return out
    c = to_local(*CTX.home)
    for pts, half in CTX.lanes:
        for p, q in zip(pts[:-1], pts[1:]):
            A, B = to_local(*p), to_local(*q)
            L = math.hypot(B[0] - A[0], B[1] - A[1])
            t = ((B[0] - A[0]) / L, (B[1] - A[1]) / L)
            n = (-t[1], t[0])
            if (c[0] - A[0]) * n[0] + (c[1] - A[1]) * n[1] < 0:
                n = (n[0] * -1, n[1] * -1)
            r = half + LANE_GUTTER
            inside = 0                                       # does the strip of this segment hold a piece of the pad?
            for i in range(9):
                for j in range(9):
                    x, y = x0 + (x1 - x0) * i / 8 - A[0], y0 + (y1 - y0) * j / 8 - A[1]
                    inside += -0.3 < x * t[0] + y * t[1] < L + 0.3 and abs(x * n[0] + y * n[1]) < r - 0.05
            if inside:
                out.append(((A[0] + n[0] * r, A[1] + n[1] * r), n))
    return out


def clipped(pts, cuts):
    for (px, py), (nx, ny) in cuts:
        pts = _clip(pts, lambda p: (p[0] - px) * nx + (p[1] - py) * ny) if len(pts) > 2 else []
    return pts


def poly_area(q):
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(q, q[1:] + q[:1]))) / 2


def parking_pad(mb, dec, x0, x1, y0, y1, cars, u):
    """Concrete parking pad (R§2.5): 30 mm slabs with 15 mm cut joints every ~2.2 m (and one along the middle of a double
    pad), a dark oil stain under the middle of each car."""
    g = 0.015
    YARD["pads"] += 1
    YARD["pads_fit_car"] += 1 if cars else 0
    cuts = road_cuts(x0, x1, y0, y1)
    if cuts:
        YARD["pads_cut"] = YARD.get("pads_cut", 0) + 1
    ny = max(1, int(round((y1 - y0) / 2.2)))
    nx = 2 if x1 - x0 > 3.8 else 1
    for i in range(ny):
        for j in range(nx):
            sx0 = x0 + (x1 - x0) * j / nx + (g / 2 if j > 0 else 0.0)
            sx1 = x0 + (x1 - x0) * (j + 1) / nx - (g / 2 if j < nx - 1 else 0.0)
            sy0 = y0 + (y1 - y0) * i / ny + (g / 2 if i > 0 else 0.0)
            sy1 = y0 + (y1 - y0) * (i + 1) / ny - (g / 2 if i < ny - 1 else 0.0)
            if not cuts:
                box(mb, sx0, sx1, sy0, sy1, 0.0, 0.03, "IW_Bldg_ConcretePad", skip=((0, 0, -1), (0, 1, 0)))
                continue
            top = clipped([(sx0, sy0, 0.03), (sx1, sy0, 0.03), (sx1, sy1, 0.03), (sx0, sy1, 0.03)], cuts)
            if len(top) < 3 or poly_area(top) < 0.05:
                continue
            mb.poly_n(top, Z, "IW_Bldg_ConcretePad")
            for a, c in zip(top, top[1:] + top[:1]):
                if a[1] < sy1 - 1e-6 or c[1] < sy1 - 1e-6:
                    mb.poly_n([(a[0], a[1], 0.0), (c[0], c[1], 0.0), c, a], (c[1] - a[1], a[0] - c[0], 0.0), "IW_Bldg_ConcretePad")
    for i in range(1, ny):
        yy = y0 + (y1 - y0) * i / ny
        q = clipped([(x0, yy - g / 2, 0.012), (x1, yy - g / 2, 0.012), (x1, yy + g / 2, 0.012), (x0, yy + g / 2, 0.012)], cuts)
        if len(q) > 2:
            mb.poly_n(q, Z, "IW_Bldg_BlockMortar")
    if nx == 2:
        xx = (x0 + x1) / 2
        q = clipped([(xx - g / 2, y0, 0.014), (xx + g / 2, y0, 0.014), (xx + g / 2, y1, 0.014), (xx - g / 2, y1, 0.014)], cuts)
        if len(q) > 2:
            mb.poly_n(q, Z, "IW_Bldg_BlockMortar")
    spots = [((c[0] + c[1]) / 2, (c[2] + c[3]) / 2 + (u.random() - 0.5) * 0.6) for c in cars] or [((x0 + x1) / 2, (y0 + y1) / 2)]
    for cx, cy in spots:
        sw, sl = 0.7 + 0.4 * u.random(), 0.9 + 0.6 * u.random()
        if any((cx + sx * sl - px) * nx_ + (cy + sy * sl - py) * ny_ < 0 for (px, py), (nx_, ny_) in cuts for sx in (-1, 1) for sy in (-1, 1)):
            continue                                            # no stain over the cut edge (R4S-6)
        dec.poly_n([(cx - sw / 2, cy - sl / 2, 0.0335), (cx + sw / 2, cy - sl / 2, 0.0335), (cx + sw / 2, cy + sl / 2, 0.0335),
                    (cx - sw / 2, cy + sl / 2, 0.0335)], Z, "IW_Bldg_OilStain", [(0, 0), (1, 0), (1, 1), (0, 1)])


def carport(mb, dm, x0, x1, y0, y1, side, u):
    """Aluminium carport (R§2.5): two 70 mm posts on the outer side of the pad, a beam on them, a frame with rafters and a bronze
    polycarbonate roof falling from 2.42 m (house side) to 2.30 m (street side)."""
    mat = "IW_Bldg_SteelBrown" if u.random() < 0.6 else "IW_Bldg_AluFrame"
    YARD["carports"] += 1
    xp = x0 + 0.06 if side < 0 else x1 - 0.06
    ya, yb = y0 + 0.45, y1 - 0.55
    zf, zb = 2.30, 2.42

    def zr(y):
        return zf + (zb - zf) * (y - y0) / (y1 - y0)
    for yy in (ya, yb):
        box(mb, xp - 0.035, xp + 0.035, yy - 0.035, yy + 0.035, 0.0, zr(yy) - 0.12, mat)
        box(dm, xp - 0.055, xp + 0.055, yy - 0.055, yy + 0.055, 0.03, 0.036, mat)    # base plate on the pad (r3: was in its edge)
    rx0, rx1 = x0 - 0.05, x1 + 0.05
    F = Fa((xp, y0, 0.0), (0, 1, 0), (1, 0, 0), y1 - y0)
    for xx, hh in ((xp, 0.15), (rx0 if side > 0 else rx1, 0.10)):     # main beam on the posts, front-edge beam opposite
        Fb = Fa((xx, y0, 0.0), (0, 1, 0), (1, 0, 0), y1 - y0)
        pts = [Fb.P(0, zf - hh, -0.035), Fb.P(Fb.L, zb - hh, -0.035), Fb.P(Fb.L, zb, -0.035), Fb.P(0, zf, -0.035)]
        for dd, sg in ((-0.037, -1), (0.037, 1)):   # r3: beam faces 2 mm proud of the 70 mm posts
            q = [Fb.P(0, zf - hh, dd), Fb.P(Fb.L, zb - hh, dd), Fb.P(Fb.L, zb, dd), Fb.P(0, zf, dd)]
            dm.poly_n(q, mul(Fb.n, sg), mat)
        dm.poly_n([Fb.P(0, zf - hh, -0.037), Fb.P(Fb.L, zb - hh, -0.037), Fb.P(Fb.L, zb - hh, 0.037), Fb.P(0, zf - hh, 0.037)], (0, 0, -1), mat)
        del pts
    for yy in (y0 + 0.03, y1 - 0.03):                                     # end frames
        box(dm, rx0, rx1, yy - 0.03, yy + 0.03, zr(yy) - 0.10, zr(yy), mat, skip=())
    k = max(2, int(round((y1 - y0) / 0.9)))
    for i in range(1, k):                                                 # rafters
        yy = y0 + (y1 - y0) * i / k
        box(dm, rx0, rx1, yy - 0.02, yy + 0.02, zr(yy) - 0.06, zr(yy), mat, skip=())
    q = [(rx0, y0, zf + 0.005), (rx1, y0, zf + 0.005), (rx1, y1, zb + 0.005), (rx0, y1, zb + 0.005)]
    dm.poly_n(q, Z, "IW_Bldg_Polycarbonate", [(0, 0), (rx1 - rx0, 0), (rx1 - rx0, y1 - y0), (0, y1 - y0)])
    dm.poly_n(q, (0, 0, -1), "IW_Bldg_Polycarbonate", [(0, 0), (rx1 - rx0, 0), (rx1 - rx0, y1 - y0), (0, y1 - y0)])
    del F

# Detached houses keep the pad's side and the lamp on the gate pier that the town was furnished and lit for, whatever the house behind them draws from the random stream
# (props, parked cars, ways and lamps count on them). Names without "b_".
_PAD_LEFT = (
    "eastr_00 lal_00 lar_02 lar_03 lar_04 lar_05 lbl_02 mlse_04 mlse_05 mlse_06 mlse_08 p1sl_03 p1sr_00 p2nw_08 p2nw_10 p2se_06 p2se_09 p2se_10 p6l_02 "
    "p6l_05 r122n_13 r122n_14 r122s_06 r122s_08 r122s_12 r122wl_00 rrd_03 southl_01 southl_03 southr_00 u2_a_003 u2_a_007 u2_a_012 u2_a_027")
_PAD_RIGHT = (
    "mlnw_01 mlse_01 southl_02")
_GATE_LAMP = (
    "lar_01 lar_03 lbl_00 mlse_04 p2nw_08 p2nw_10 p2se_06 p2se_09 p6r_02 r122n_07 r122n_13 r122s_08 r122wl_00 southr_00 u2_a_003 u2_a_007 u2_a_011 u2_a_015 "
    "u2_a_016 u2_a_021 u2_a_022 u2_a_027")
_GATE_DARK = (
    "eastr_00 lal_00 lal_01 lar_02 lar_04 lar_05 lar_06 lar_07 lbl_02 lbr_01 lbr_02 mlnw_01 mlse_01 mlse_02 mlse_05 mlse_06 mlse_08 mound_blueroof p1sl_01 "
    "p1sl_03 p1sr_00 p2se_10 p6l_02 p6l_04 p6l_05 p6l_07 r122n_14 r122n_16 r122s_00 r122s_06 r122s_12 rrd_03 southl_01 southl_02 southl_03 southl_04 "
    "southr_01 u2_a_004 u2_a_010 u2_a_012 u2_a_013 u2_a_017 u2_a_026")
KEPT_PAD = {**{"b_" + k: -1 for k in _PAD_LEFT.split()}, **{"b_" + k: 1 for k in _PAD_RIGHT.split()}}
KEPT_LAMP = {**{"b_" + k: True for k in _GATE_LAMP.split()}, **{"b_" + k: False for k in _GATE_DARK.split()}}


def front_yard(mb, b, rng, W, D, a_door, cars=None):
    fr = b.get("front") or {}
    yd = float(b.get("yard_depth", 0.0) or 0.0)
    if yd < 1.0 or b.get("_skip_front"):
        return
    dm, u = dmb(mb), U()
    dec = CTX.dec if CTX.dec is not None else MB()
    cars = cars or []
    yl = -D / 2 - yd                  # lot front (lane edge)
    yw = yl + 0.25                    # wall line
    park = bool(fr.get("parking_pad")) and yd >= 2.0
    ps = 1 if rng.random() < 0.5 else -1
    ps = KEPT_PAD.get(b["id"], ps)
    if park and cars:                 # review U1-1 Buildings 2: the pad is where the layout car stands, and long enough for it
        ps = -1 if sum((c[0] + c[1]) / 2 for c in cars) < 0 else 1
    openings, pad = [], None
    if park:
        c = ps * (W / 2 - 1.55)
        px0, px1 = c - 1.4, c + 1.4
        for cr in cars:
            px0, px1 = min(px0, cr[0] - 0.35), max(px1, cr[1] + 0.35)
        px0, px1 = max(px0, -W / 2), min(px1, W / 2)
        if px0 < -W / 2 + 0.6:
            px0 = -W / 2
        if px1 > W / 2 - 0.6:
            px1 = W / 2
        pad = CTX.notes["pad"] = (px0, px1)
        openings.append((px0, px1))
        parking_pad(mb, dec, px0, px1, yl, -D / 2, cars, u)
    xd = a_door - W / 2
    walk = None
    if not any(o0 - 0.5 <= xd <= o1 + 0.5 for o0, o1 in openings):
        walk = (xd - 0.55, xd + 0.55)
        openings.append(walk)
    wk = fr.get("wall", "none")
    if wk not in ("block", "block_fence"):
        if wk == "none" and b["type"] == "B" and park:   # 機能門柱: aluminium entrance post beside the pad (R§2.5)
            xp = pad[1] + 0.45 if ps < 0 else pad[0] - 0.45
            if -W / 2 + 0.15 < xp < W / 2 - 0.15:
                pm = "IW_Bldg_SteelDark" if u.random() < 0.5 else "IW_Bldg_AluFrame"
                yp = yw + 0.1
                for px, py, fc, hw, hl in (CTX.props if CTX.xf is not None else []):   # FR-718: a drinks machine beside it: the post stands behind the row, not before its side
                    lx, ly = to_local(px, py)
                    if abs(lx - xp) < hw + 0.6 and abs(ly - yp) < hl + 0.6 and abs(math.cos(math.radians(fc - b["facing"]))) > 0.99:
                        yp = max(yp, min(ly + hl + 0.55, -D / 2 - 1.5))
                        print("[world] entrance post of %s steps back from a prop: %.2f m from the street" % (b["id"], yp - yw))
                box(mb, xp - 0.11, xp + 0.11, yp - 0.05, yp + 0.05, 0.0, 1.30, pm)
                box(dm, xp - 0.13, xp + 0.13, yp - 0.07, yp + 0.07, 0.0, 0.02, pm)
                box(dm, xp - 0.12, xp + 0.12, yp - 0.06, yp + 0.06, 1.30, 1.33, pm, skip=())
                entrance_kit(dm, Fa((xp - 0.11, yp - 0.05, 0.0), (1, 0, 0), (0, -1, 0), 0.22), 0.11, z_mail=0.70)
                YARD["post_kits"] += 1
        return
    hb = 1.25 if wk == "block" else 1.0
    pierced = wk == "block" and u.random() < 0.6
    lpoles = []           # layout poles standing in the wall line: the wall stops 5 cm short of them (no pier there)
    for (px, py, h) in (CTX.poles if CTX.xf is not None else []):
        lx, ly = to_local(px, py)
        r = pole_r(h, 0.0)
        if -W / 2 - r < lx < W / 2 + r and abs(ly - yw) < 0.6 + r:
            lpoles.append((lx, ly, r))
    segs = [(-W / 2, W / 2)]
    for o0, o1 in sorted(openings + [(lx - r - 0.05, lx + r + 0.05) for lx, ly, r in lpoles if abs(ly - yw) < 0.15 + r]):
        ns = []
        for s0, s1 in segs:
            if o1 <= s0 or o0 >= s1:
                ns.append((s0, s1))
            else:
                if o0 > s0:
                    ns.append((s0, o0))
                if o1 < s1:
                    ns.append((o1, s1))
        segs = ns
    # gate piers: both sides of the walkway opening; without one, a single pier at the inner edge of the pad (none across the drive)
    piers = []
    if walk:
        piers = [walk[0] - 0.18, walk[1] + 0.18]
    elif pad:
        piers = [pad[0] - 0.18] if ps > 0 else [pad[1] + 0.18]
    piers = [x for x in piers if -W / 2 + 0.18 <= x <= W / 2 - 0.18 and
             not any(math.hypot(x - lx, yw - ly) < r + 0.33 for lx, ly, r in lpoles)]
    F = seg_frame((-W / 2, yw), (W / 2, yw))
    bh = hb
    for s0, s1 in segs:
        if s1 - s0 < 0.3:
            continue
        ends = tuple(not any(abs(px - e) < 0.2 for px in piers) for e in (s0, s1))   # a wall end inside a pier has no face
        # U1 r3 (review U1-2 Buildings 1): a run that ends at a pier stops 4 cm inside it, so its footing / capping end caps
        # and the fence's end post do not lie in the pier face (z-fight)
        r0, r1 = s0 - (0.0 if ends[0] else -0.04), s1 - (0.0 if ends[1] else 0.04)
        bh = block_run(mb, dm, dec, F, r0 + W / 2, r1 + W / 2, hb, pierced=pierced, ends=ends, us=r0 + W / 2,
                       buttress=-1 if yd >= 1.8 else 0)
        if wk == "block_fence":
            fence_top(dm, F, r0 + W / 2, r1 + W / 2, bh + 0.06, 0.6, us=r0 + W / 2)
    ptop = max(1.6, bh + 0.3) if wk == "block" else 1.6
    pmat = ("IW_Bldg_BrickTile", "IW_Bldg_BlockWall", "IW_Bldg_PlasterWhite", "IW_Bldg_MortarBeige")[int(u.random() * 4)]
    kit_x = None
    if piers:
        kit_x = piers[0] if len(piers) == 1 else (piers[1] if (pad is None or ps < 0) else piers[0])
    lamp = KEPT_LAMP.get(b["id"], u.random() < 0.4)
    for x in piers:
        gate_pier(mb, dm, x, yw, ptop, pmat, lamp=lamp and x == kit_x)
    if kit_x is not None:
        entrance_kit(dm, Fa((kit_x - 0.18, yw - 0.18, 0.0), (1, 0, 0), (0, -1, 0), 0.36), 0.18)
    # side returns (yard sides), block only, up to the house front
    for sx in (-1, 1):
        if park and sx == ps:
            continue
        x = sx * (W / 2 - 0.06)
        CTX.notes.setdefault("returns", set()).add("L" if sx < 0 else "R")
        y0r = yw + (0.075 if hb > 1.0 else 0.06)
        Fr = seg_frame((x, y0r), (x, -D / 2))
        if Fr.L > 0.3:
            block_run(mb, dm, dec, Fr, 0.0, Fr.L, min(hb, 1.0), ends=(False, False), us=0.0, cap_from=0.03, foot_dz=0.003)
    if fr.get("gate") == "slide" and walk:   # closed sliding gate leaf (aluminium frame + bars) in the walkway opening
        g0, g1 = walk[0] + 0.03, walk[1] - 0.03
        Fg = Fa((-W / 2, yw, 0.0), (1, 0, 0), (0, -1, 0), W)
        L = g1 - g0
        q = [Fg.P(g0 + W / 2, 0.06, 0), Fg.P(g1 + W / 2, 0.06, 0), Fg.P(g1 + W / 2, 1.2, 0), Fg.P(g0 + W / 2, 1.2, 0)]
        mb.poly_n(q, Fg.n, "IW_Bldg_Fence", [(0, 0), (L, 0), (L, 1), (0, 1)])
        mb.poly_n(q, mul(Fg.n, -1), "IW_Bldg_Fence", [(0, 0), (L, 0), (L, 1), (0, 1)])
        for z0, z1 in ((0.04, 0.08), (1.18, 1.23)):
            fbox(dm, Fg, g0 + W / 2, g1 + W / 2, z0, z1, -0.02, 0.02, "IW_Bldg_SteelDark", skip_back=False)
        for aa in (g0, g1 - 0.04):   # r3: stiles 2 mm proud of the rails and 5 mm over the top rail (no shared faces)
            fbox(dm, Fg, aa + W / 2, aa + W / 2 + 0.04, 0.035, 1.235, -0.022, 0.022, "IW_Bldg_SteelDark", skip_back=False)
        fbox(dm, Fg, g0 + W / 2, g1 + W / 2, 0.0, 0.012, -0.03, 0.03, "IW_Bldg_SteelGrey", skip_back=False)   # floor rail
    elif fr.get("gate") == "slide" and pad:   # folded accordion gate (伸縮門扉) at the inner edge of the pad
        xg = pad[0] + 0.12 if ps > 0 else pad[1] - 0.12
        box(dm, xg - 0.09, xg + 0.09, yw - 0.12, yw + 0.12, 0.02, 1.15, "IW_Bldg_AluFrame")
        box(dm, xg - 0.1, xg + 0.1, yw - 0.13, yw + 0.13, 1.15, 1.2, "IW_Bldg_SteelDark", skip=())
    if park and cars and pad and walk and u.random() < 0.45:   # carport on a few pads whose door is not on the pad
        carport(mb, dm, pad[0], pad[1], yl + 0.1, -D / 2 - 0.3, ps, u)


def layout_front_has_wall(b, W, D):
    """True when a layout `walls` item already runs along this building's front yard (e.g. the origin block fence)."""
    yd = float(b.get("yard_depth", 0) or 0)
    th = math.radians(180 - b["facing"])
    c, s = math.cos(th), math.sin(th)
    lx, ly = 0.0, -D / 2 - yd + 0.25
    wx, wy = b["center"][0] + lx * c - ly * s, b["center"][1] + lx * s + ly * c
    for w in LAYOUT_WALLS:
        pl = w["polyline"]
        for (x0, y0), (x1, y1) in zip(pl[:-1], pl[1:]):
            dx, dy = x1 - x0, y1 - y0
            L2 = dx * dx + dy * dy
            t = max(0, min(1, ((wx - x0) * dx + (wy - y0) * dy) / L2)) if L2 > 0 else 0
            if math.hypot(x0 + t * dx - wx, y0 + t * dy - wy) < 2.0:
                return True
    return False


# ------------------------------------------------------------------------------------------------ the edge between house and ground
def house_edge(f, b):
    """What lies along the foundation of a detached house: 犬走り (a strip of concrete cast in lengths, falling a little outwards) or a bed of gravel behind a thin kerb,
    and under one garden window the bench of boards one sits down on. f = the Form of the house (forms.py); call it when the pad, the doors and the services are there."""
    r = own_rng("edge")
    era, old = f.era, f.era in ("s40", "s50")
    kind = "concrete" if r.random() < {"s40": 0.85, "s50": 0.85, "h1": 0.75, "h10": 0.5, "r1": 0.35}[era] else "gravel" if era in ("h1", "h10", "r1") else None
    pad, half = CTX.notes.get("pad"), f.W / 2
    want = r.choice((0.45, 0.5, 0.6)) if kind == "concrete" else 0.55
    room = {k: (f.front_clear if f.front_clear >= 1.0 else 0.0) if k == "F" else f.gap(f.plan_side(k)) for k in "FRBL"}
    for q in f.runs:
        if q.floor == 1 and q.side != "F":                                      # up to the garden wall, not through it
            near = wall_before(q.F, 0.1, q.L - 0.1, 1.2)
            room[q.side] = min(room[q.side], 2 * near if near < 1.2 else 9.0)
    wide = {k: 0.0 if room[k] < 0.45 else min(want, room[k] / 2 - 0.02 if k != "F" else want) for k in "FRBL"}
    stand = {}                                                                  # what the layout has standing there stays on the ground: the strip ends behind it or leaves a gap
    for q in f.runs:
        if q.floor == 1 and wide[q.side]:
            for a0, a1, d in props_on(q.F, -0.6, q.L + 0.6, wide[q.side] + 0.13):
                if d > 0.32:
                    wide[q.side] = min(wide[q.side], d - 0.12)
                else:
                    stand.setdefault(id(q), []).append((a0 - 0.17, a1 + 0.17))
    if kind:
        g = 0.010 if kind == "concrete" else 0.0
        for q in f.runs:
            if q.floor != 1 or q.L < 0.3 or wide[q.side] < 0.2:
                continue
            w, F = wide[q.side], q.F
            if q.side in "FB":                                                  # front and back strips take the corners, the flanks stop at them
                nxt = {"F": ("L", "R"), "B": ("R", "L")}[q.side]
                cut_at = CTX.notes.get("returns", ()) if q.side == "F" else ()  # the yard's side wall stands on the corner: the strip ends at it
                a0, a1 = -(wide[nxt[0]] if q.ends[0] and nxt[0] not in cut_at else 0.0), F.L + (wide[nxt[1]] if q.ends[1] and nxt[1] not in cut_at else 0.0)
            else:
                nxt = {"R": ("F", "B"), "L": ("B", "F")}[q.side]
                a0, a1 = 0.02 if q.ends[0] else wide[nxt[1]], F.L - (0.02 if q.ends[1] else wide[nxt[0]])
            parts = [(a0, a1)]
            if q.side == "F" and pad and q.depth > f.D / 2 - 0.05:              # the pad's concrete runs up to the wall
                x = sorted(((c - F.o[0]) * F.r[0] for c in pad))
                parts = [(a0, min(a1, x[0])), (max(a0, x[1]), a1)]
            for x0, x1 in stand.get(id(q), ()):
                parts = [k for p0, p1 in parts for k in ((p0, min(p1, x0)), (max(p0, x1), p1))]
            for p0, p1 in parts:
                if p1 - p0 < 0.12:
                    continue
                n = max(1, int(round((p1 - p0) / r.uniform(2.0, 2.7)))) if kind == "concrete" else 1
                for i in range(n):
                    c0, c1 = p0 + (p1 - p0) * i / n + (g / 2 if i else 0.0), p0 + (p1 - p0) * (i + 1) / n - (g / 2 if i < n - 1 else 0.0)
                    _strip(f.mb, F, c0, c1, w, kind)
    bench(f, r, pad, half, room)


def wall_before(F, a0, a1, reach):
    """Distance from facade F to the nearest garden wall or fence of the layout between a0 and a1, at most `reach`."""
    d = reach
    if CTX.xf is None:
        return d
    for w in LAYOUT_WALLS:
        for p, q in zip(w["polyline"][:-1], w["polyline"][1:]):
            if min(abs(p[0] - CTX.xf[1]) + abs(p[1] - CTX.xf[2]), abs(q[0] - CTX.xf[1]) + abs(q[1] - CTX.xf[2])) > 60:
                continue
            P, Q = to_local(*p), to_local(*q)
            n = max(1, int(math.dist(P, Q) / 0.1))
            for i in range(n + 1):
                x, y = P[0] + (Q[0] - P[0]) * i / n - F.o[0], P[1] + (Q[1] - P[1]) * i / n - F.o[1]
                if a0 < x * F.r[0] + y * F.r[1] < a1:
                    k = x * F.n[0] + y * F.n[1]
                    if -0.05 < k < d:
                        d = k
    return d


DEEP = -0.14                                # the ground beside a lot may lie a hand lower than the lot


def _strip(mb, F, a0, a1, w, kind):
    """One length of the strip on the foundation of facade F, cut off at the gutter of a lane that runs close by."""
    p, q = F.P(a0, 0.0), F.P(a1, 0.0, w)
    cuts = road_cuts(*sorted((p[0], q[0])), *sorted((p[1], q[1])))
    zi, zo, mat, top = (0.052, 0.040, "IW_Bldg_ConcretePad", w) if kind == "concrete" else (0.024, 0.024, "IW_Bldg_GravelBed", w - 0.05)
    pts = [F.P(a0, zi, -0.02), F.P(a0, zo, top), F.P(a1, zo, top), F.P(a1, zi, -0.02)]
    if cuts:
        pts = clipped(pts, cuts)
        if len(pts) < 3 or poly_area(pts) < 0.03:
            return
        mb.poly_n(pts, Z, mat)
        for a, c in zip(pts, pts[1:] + pts[:1]):                                # edges: down to the ground
            n = (c[1] - a[1], a[0] - c[0], 0.0); m = ((a[0] + c[0]) / 2 - F.P((a0 + a1) / 2, 0.0, w / 2)[0], (a[1] + c[1]) / 2 - F.P((a0 + a1) / 2, 0.0, w / 2)[1])
            if n[0] * m[0] + n[1] * m[1] < 0:
                n = (-n[0], -n[1], 0.0)
            if n[0] * F.n[0] + n[1] * F.n[1] > -0.9 * math.hypot(n[0], n[1]):
                mb.poly_n([(a[0], a[1], DEEP), (c[0], c[1], DEEP), c, a], n, "IW_Bldg_ConcretePad")
        return
    mb.poly_n(pts, Z, mat)
    if kind == "gravel":
        fbox(mb, F, a0, a1, DEEP, 0.062, w - 0.05, w, "IW_Bldg_WallCap", skip_back=False, extra_skip=[(0, 0, -1)])
        return
    mb.poly_n([F.P(a0, DEEP, w), F.P(a1, DEEP, w), F.P(a1, zo, w), F.P(a0, zo, w)], F.n, mat)
    for a, s in ((a0, -1), (a1, 1)):
        mb.poly_n([F.P(a, DEEP, 0.0), F.P(a, DEEP, w), F.P(a, zo, w), F.P(a, zi, 0.0)], mul(F.r, s), mat)


def bench(f, r, pad, half, room):
    """濡れ縁 before one sweep window of the ground floor, on short posts; since 2010 a deck. Only where nothing stands and the yard has room."""
    p = {"s40": 0.75, "s50": 0.65, "h1": 0.40, "h10": 0.25, "r1": 0.45}[f.era]
    if r.random() > p:
        return
    from . import fittings
    mb, dm = f.mb, dmb(f.mb)
    deck = f.era in ("h10", "r1")
    for o in sorted((o for o in f.open if o["floor"] == 1 and o["kind"] == "floor"), key=lambda o: -o["w"]):
        q = o["run"]; F, side = q.F, q.side
        d = 0.44 if not deck else min(1.5, room[side] - 0.9 if side != "F" else room[side] - 1.1)
        fence = wall_before(F, o["a"] - 1.5, o["a"] + 1.5, 9.0) - 0.7
        if fence < d and deck:
            d = fence if fence > 0.8 else 0.0
        if room[side] < d + 0.75 or d < 0.4 or fence < d:
            continue
        a0, a1 = o["a"] - o["w"] / 2 - (0.08 if not deck else 0.25), o["a"] + o["w"] / 2 + (0.08 if not deck else 0.25)
        a0, a1 = max(a0, 0.05), min(a1, q.L - 0.05)
        if any(k[0] < a1 and k[1] > a0 and k[2] < 0.5 and not (k[0] < o["a"] < k[1] and k[2] > 0.2) for k in q.occ + fittings.hung(F)):
            continue
        x = sorted((F.P(a0, 0.0)[0], F.P(a1, 0.0)[0]))
        if side == "F" and (pad and x[0] < pad[1] + 0.1 and x[1] > pad[0] - 0.1 or abs((x[0] + x[1]) / 2 - f.coord("F", 1.1)) < (a1 - a0) / 2 + 1.3):
            continue
        c = [F.P(a0, 0.0), F.P(a1, 0.0, d)]
        y = sorted((c[0][1], c[1][1])); x = sorted((c[0][0], c[1][0]))
        if any(k[0] < x[1] + 0.3 and k[1] > x[0] - 0.3 and k[2] < y[1] + 0.3 and k[3] > y[0] - 0.3 for k in f.cars) or props_on(F, a0 - 0.1, a1 + 0.1, d + 0.15) or \
           poles_on(F, a0, a1, 0.3, d + 0.2) or road_cuts(*x, *y):
            continue
        top, t = f.base - (0.06 if not deck else 0.03), 0.028
        mat = "IW_Bldg_Nureen" if old_wood(f, r) else "IW_Bldg_AluFrame" if f.era == "h1" else "IW_Bldg_DeckBoards"
        n = 4 if not deck else max(4, int(round((d - 0.03) / 0.145)))
        bw = (d - 0.04) / n
        for i in range(n):                                                      # boards along the wall
            fbox(mb, F, a0, a1, top - t, top, 0.04 + bw * i, 0.04 + bw * (i + 1) - 0.010, mat, skip_back=False)
        fbox(dm, F, a0 + 0.03, a1 - 0.03, top - t - 0.085, top - t, d - 0.065, d - 0.025, mat, skip_back=False)          # the beam under the outer board
        m = max(2, int(round((a1 - a0) / 1.1)) + 1)
        for i in range(m):
            x = a0 + 0.06 + (a1 - a0 - 0.18) * i / (m - 1)
            fbox(dm, F, x, x + 0.06, 0.06, top - t - 0.085, d - 0.075, d - 0.015, mat, skip_back=False, extra_skip=[(0, 0, 1), (0, 0, -1)])
            fbox(dm, F, x - 0.04, x + 0.10, 0.0, 0.06 + 0.002 * (i % 2), d - 0.115, d + 0.025, "IW_Bldg_ConcretePad", skip_back=False, extra_skip=[(0, 0, -1)])
            fbox(dm, F, x + 0.01, x + 0.05, top - t - 0.06, top - t, 0.0, d - 0.065, mat, extra_skip=[(0, 0, 1)])
        FILL["benches"] = FILL.get("benches", 0) + 1
        return


def old_wood(f, r):
    return f.era in ("s40", "s50") or f.era == "h1" and r.random() < 0.5
