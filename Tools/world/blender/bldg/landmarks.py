"""landmarks.py - civic buildings (type G), the canopy, the bell tower, the station as seen from the town and the condominium tower (type H).
Contracts: Design/AssetQuality/buildings/MODULES.md."""
import math

from .core import M, T, box, Fa, fbox, frect, obox, pipe4, rect, rect_facades, slots
from .walls import walls
from .roofs import extrude_down, roof_flat, roof_pitched, slope_basis
from .signs import SIGNS, sign_band, sign_quad, text_board

M("IW_Bldg_Louvre", (1, 1, 1), T("Louvre"), T("Louvre", "Normal"), 0.15, tiling=(0.5, 0.5),
  note="dark timber-look louvres of museum and hall (W§3.6)")
M("IW_Bldg_WhiteMetal", (0.97, 0.97, 0.97), T("WhiteMetal"), T("WhiteMetal", "Normal"), 0.35, 0.1, tiling=(0.25, 0.25))
M("IW_Bldg_Earth", (1, 1, 1), T("Earth"), None, 0.02, tiling=(0.25, 0.25), note="bell tower earth platform (W§3.7)")
M("IW_Bldg_Solar", (1, 1, 1), T("Solar"), None, 0.75, 0.2, tiling=(1.0, 1 / 1.65), note="museum roof solar panels (W§2.1 P10)")
M("IW_Bldg_Bronze", (0.30, 0.24, 0.17), None, None, 0.45, 0.8, note="bell (W§3.7)")
M("IW_Bldg_CivicGlass", (0.9, 0.9, 0.95), T("CurtainWall"), None, 0.9, tiling=(1 / 3, 1 / 3))
M("IW_Bldg_CivicGlassLit", (0.9, 0.9, 0.95), T("CurtainWall"), None, 0.9, emission=(0.95, 0.86, 0.70),
  emissionTex=T("CurtainWall", "Emission"), tiling=(1 / 3, 1 / 3), note="lit lobby / café / station concourse")


def build_civic(mb, b, rng):
    """W§4 G / W§3.6: museum and community hall: long and low, dark timber-look louvres, big glass,
    shallow dark-metal Japanese-style roof."""
    W, D = b["size"]
    H = float(b["height"])
    museum = b.get("civic") == "museum"
    sb = SIGNS["by_building"].get(b["id"], {})
    Fs = rect_facades(-W / 2, W / 2, -D / 2, D / 2)
    if museum:
        z_eave = 4.6
        walls(mb, rect(W, D), 0, z_eave, "IW_Bldg_Louvre")
        # glazed entrance front (plaza side) with lit lobby
        F = Fs[0]
        frect(mb, F, W * 0.25, W * 0.75, 0.0, 3.8, 0.05, "IW_Bldg_CivicGlassLit")
        frect(mb, F, W * 0.25, W * 0.75, 3.8, z_eave, 0.05, "IW_Bldg_Louvre")
        for a in slots(W * 0.5, 0.0, 3.0):
            fbox(mb, F, W * 0.25 + a - 0.06, W * 0.25 + a + 0.06, 0, z_eave, 0.05, 0.2, "IW_Bldg_SteelDark")
        for F2 in Fs[1:]:
            frect(mb, F2, F2.L * 0.15, F2.L * 0.45, 0.0, 3.2, 0.04, "IW_Bldg_CivicGlass")
        # perimeter hip ring + flat centre with solar panels (W§2.1 P10)
        o = 2.0; ins = 7.0; zc = 6.2
        ze = z_eave - (zc - z_eave) / ins * o
        X0, X1, Y0, Y1 = -W / 2 - o, W / 2 + o, -D / 2 - o, D / 2 + o
        x0, x1, y0, y1 = -W / 2 + ins, W / 2 - ins, -D / 2 + ins, D / 2 - ins
        polys = [[(X0, Y0, ze), (X1, Y0, ze), (x1, y0, zc), (x0, y0, zc)], [(X1, Y0, ze), (X1, Y1, ze), (x1, y1, zc), (x1, y0, zc)],
                 [(X1, Y1, ze), (X0, Y1, ze), (x0, y1, zc), (x1, y1, zc)], [(X0, Y1, ze), (X0, Y0, ze), (x0, y0, zc), (x0, y1, zc)]]
        for p in polys:
            extrude_down(mb, p, 0.15, "IW_Roof_MetalDark", slope_basis(p), lambda i: i == 0)
        mb.poly([(x0, y0, zc), (x1, y0, zc), (x1, y1, zc), (x0, y1, zc)], "IW_Roof_Flat")
        walls(mb, rect(W, D), z_eave, zc - 0.1, "IW_Bldg_Louvre")
        nrow = int((y1 - y0 - 2) // 3.2)
        for i in range(nrow):
            yy = y0 + 1.5 + i * 3.2
            top = [(x0 + 1.5, yy, zc + 0.35), (x1 - 1.5, yy, zc + 0.35), (x1 - 1.5, yy + 1.65 * 0.98, zc + 0.35 + 0.29),
                   (x0 + 1.5, yy + 1.65 * 0.98, zc + 0.35 + 0.29)]
            mb.poly(top, "IW_Bldg_Solar", uv=[(0, 0), (x1 - x0 - 3, 0), (x1 - x0 - 3, 1.65), (0, 1.65)])
            obox(mb, (x0 + 1.5, yy, zc), (x1 - x0 - 3, 0, 0), (0, 0.08, 0), (0, 0, 0.35), "IW_Bldg_SteelGrey", skip=[(0, 0, -1)])
        if "plate" in sb:
            text_board(mb, F, W / 2 - 3.0, W / 2 + 3.0, 3.1 - 0.375, 3.1 + 0.375, 0.25, sb["plate"], "IW_Bldg_SignBand")
            fbox(mb, F, W / 2 - 3.1, W / 2 + 3.1, 2.7, 3.5, 0.05, 0.24, "IW_Bldg_SteelDark")
    else:
        z_eave = H - 1.4
        walls(mb, rect(W, D), 0, 0.15, "IW_Bldg_Stone")
        walls(mb, rect(W, D), 4.2, z_eave, "IW_Bldg_Louvre")
        F = Fs[0]
        for F2 in Fs:
            cafe_end = F2 is F
            lo = F2.L * (0.62 if cafe_end else 0.0)
            frect(mb, F2, 0.0, lo, 0.15, 4.2, 0.0, "IW_Bldg_CivicGlass") if lo > 0 else None
            frect(mb, F2, lo, F2.L, 0.15, 4.2, 0.0, "IW_Bldg_CivicGlassLit" if (cafe_end or F2 is Fs[2]) else "IW_Bldg_CivicGlass")
            for a in slots(F2.L, 0.0, 5.0):
                fbox(mb, F2, a - 0.1, a + 0.1, 0.0, 4.2, 0.0, 0.25, "IW_Bldg_SteelDark")
            fbox(mb, F2, 0.0, F2.L, 4.0, 4.3, 0.0, 0.35, "IW_Bldg_SteelDark")
        roof_pitched(mb, W, D, z_eave, H, "hip", "IW_Roof_MetalDark", "IW_Bldg_Louvre", overhang=1.8, t=0.15, gutter=False)
        if "band" in sb:
            sign_band(mb, F, W * 0.66, W * 0.66 + 5.0, 3.35, 3.95, sb["band"], True, d_out=0.4)


def build_canopy(mb, b, rng):
    """W§3.6: long flat steel canopy on thin black posts from the road to the museum entrance (~3 m high)."""
    W, D = b["size"]
    H = float(b["height"])
    sp = float(b.get("post_spacing", 4.0))
    box(mb, -W / 2 - 0.2, W / 2 + 0.2, -D / 2, D / 2, H - 0.22, H, "IW_Roof_MetalDark", skip=())
    n = int(D // sp)
    for i in range(n + 1):
        y = -D / 2 + 0.3 + i * (D - 0.6) / n
        for x in (-W / 2 + 0.15, W / 2 - 0.15):
            pipe4(mb, (x, y, 0.0), (x, y, H - 0.22), 0.11, "IW_Bldg_SteelDark")
    for x in (-W / 2 + 0.15, W / 2 - 0.15):
        box(mb, x - 0.06, x + 0.06, -D / 2, D / 2, H - 0.42, H - 0.22, "IW_Bldg_SteelDark")


def build_bell_tower(mb, b, rng):
    """W§3.7 Toki no Kane: two-storey timber bell tower, hipped clay-tile roof, open frame on four ~25 cm posts on
    stone footings, earth platform ~2.1 m, total ~10.5 m, bell inside."""
    ph = float(b.get("platform_height", 2.1))
    H = float(b["height"])
    ps = (b.get("posts") or [0.25, 0.25])[0]
    tm = "IW_Bldg_TimberDark"
    # earth platform (truncated pyramid) with a stone kerb and steps on the front
    B0, T0 = 5.2, 3.6
    bot = [(-B0, -B0), (B0, -B0), (B0, B0), (-B0, B0)]
    top = [(-T0, -T0), (T0, -T0), (T0, T0), (-T0, T0)]
    for i in range(4):
        a, c = bot[i], bot[(i + 1) % 4]
        d_, e = top[i], top[(i + 1) % 4]
        mb.poly([(a[0], a[1], 0.3), (c[0], c[1], 0.3), (e[0], e[1], ph), (d_[0], d_[1], ph)], "IW_Bldg_Earth")
    walls(mb, [(x * 1.0, y * 1.0) for x, y in bot], 0.0, 0.3, "IW_Bldg_Stone")
    mb.poly([(x, y, ph) for x, y in top], "IW_Bldg_Earth")
    F = Fa((-0.8, -B0, 0), (1, 0, 0), (0, -1, 0), 1.6)
    for i in range(7):   # stone steps up the front slope
        zz = 0.3 * (i + 1)
        yy = -B0 + (B0 - T0) * (i / 7.0)
        box(mb, -0.8, 0.8, yy - 0.05, yy + (B0 - T0) / 7.0 + 0.05, zz - 0.3, min(zz, ph) + (0.004 if zz >= ph - 1e-6 else 0.0),
            "IW_Bldg_Stone")   # r3: the top step stands 4 mm over the platform top
    # four posts on stone footings
    hs = 1.25
    zt = H - 2.45         # eave line (bracket layer on top)
    zf2 = ph + 3.0        # upper storey floor
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * hs, sy * hs
            box(mb, x - 0.3, x + 0.3, y - 0.3, y + 0.3, ph, ph + 0.35, "IW_Bldg_Stone")
            # slight inward lean (uchikorobi) like a shōrō
            pipe4(mb, (x * 1.12, y * 1.12, ph + 0.35), (x, y, zt), ps, tm)
    # tie beams (nuki) and the upper floor with a railing
    for z in (ph + 1.6, ph + 3.2, zt - 0.2):
        for k, (p0, p1) in enumerate((((-hs, -hs), (hs, -hs)), ((hs, -hs), (hs, hs)), ((hs, hs), (-hs, hs)), ((-hs, hs), (-hs, -hs)))):
            zk = z + (0.003 if k % 2 else 0.0)   # r3: crossing beams 3 mm apart
            pipe4(mb, (p0[0] * 1.2, p0[1] * 1.2, zk), (p1[0] * 1.2, p1[1] * 1.2, zk), 0.16, tm)
    box(mb, -hs - 0.55, hs + 0.55, -hs - 0.55, hs + 0.55, zf2 - 0.18, zf2, tm, skip=())
    for (p0, p1) in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
        q0 = (p0[0] * (hs + 0.5), p0[1] * (hs + 0.5)); q1 = (p1[0] * (hs + 0.5), p1[1] * (hs + 0.5))
        pipe4(mb, (q0[0], q0[1], zf2 + 0.75), (q1[0], q1[1], zf2 + 0.75), 0.08, tm)
        for t in range(4):   # r3: the corner post comes once (was built by both sides: duplicate faces)
            u = t / 4.0
            pq = (q0[0] + (q1[0] - q0[0]) * u, q0[1] + (q1[1] - q0[1]) * u)
            pipe4(mb, (pq[0], pq[1], zf2), (pq[0], pq[1], zf2 + 0.75), 0.07, tm)
    # bracket layer under the eaves
    box(mb, -hs - 0.35, hs + 0.35, -hs - 0.35, hs + 0.35, zt - 0.05, zt + 0.35, tm, skip=())
    # bell (octagonal, flared) hanging in the upper storey
    zb1, zb0 = zt - 0.35, zt - 1.85
    nseg = 10
    for i in range(nseg):
        a0 = 2 * math.pi * i / nseg; a1 = 2 * math.pi * (i + 1) / nseg
        r0, r1 = 0.55, 0.40
        mb.poly([(r0 * math.cos(a0), r0 * math.sin(a0), zb0), (r0 * math.cos(a1), r0 * math.sin(a1), zb0),
                 (r1 * math.cos(a1), r1 * math.sin(a1), zb1), (r1 * math.cos(a0), r1 * math.sin(a0), zb1)], "IW_Bldg_Bronze")
    mb.poly([(0.40 * math.cos(2 * math.pi * i / nseg), 0.40 * math.sin(2 * math.pi * i / nseg), zb1) for i in range(nseg)],
            "IW_Bldg_Bronze")
    mb.poly([(0.55 * math.cos(-2 * math.pi * i / nseg), 0.55 * math.sin(-2 * math.pi * i / nseg), zb0) for i in range(nseg)],
            "IW_Bldg_Bronze")
    pipe4(mb, (0, 0, zb1), (0, 0, zt), 0.12, tm)
    # hipped clay-tile roof, deep eaves
    roof_pitched(mb, 2 * hs + 1.2, 2 * hs + 0.5, zt + 0.35, H, "hip", "IW_Roof_TileDark", tm, overhang=1.3, t=0.25,
                 caps=True, gutter=False)


def build_station(mb, b, rng):
    """W§5: steel-frame bridge-type station (~17 m), glass east-west free passage over the tracks,
    station name 岩槻駅 / Iwatsuki on white panels, no operator logo (W§5a). Local x = across the tracks."""
    W, D = b["size"]
    H = float(b["height"])
    zp0, zp1 = 7.2, 12.6
    # columns between the tracks and at the ends
    for x in (-11.0, -3.5, 3.5, 11.0):
        for y in (-D / 2 + 1.0, D / 2 - 1.0):
            box(mb, x - 0.35, x + 0.35, y - 0.35, y + 0.35, 0, zp0 - 0.05, "IW_Bldg_SteelGrey")   # r3: top inside the deck
    # passage deck and glass walls
    box(mb, -W / 2 + 0.005, W / 2 - 0.005, -D / 2, D / 2, zp0 - 0.9, zp0, "IW_Bldg_WhiteMetal", skip=())   # r3: ends inside the towers
    Fs = rect_facades(-W / 2, W / 2, -D / 2, D / 2)
    for F in (Fs[0], Fs[2]):
        frect(mb, F, 0, F.L, zp0, zp1, 0.0, "IW_Bldg_CivicGlassLit")
        for a in slots(F.L, 0.0, 3.0):
            fbox(mb, F, a - 0.08, a + 0.08, zp0, zp1, 0.0, 0.25, "IW_Bldg_SteelGrey")
    box(mb, -W / 2 - 0.4, W / 2 + 0.4, -D / 2 - 0.4, D / 2 + 0.4, zp1, zp1 + 0.6, "IW_Bldg_WhiteMetal", skip=())
    # central station hall (ticket gates) rising to ~17 m
    hw = 9.0
    walls(mb, rect(2 * hw, D + 1.0), zp1 + 0.6, H - 0.5, "IW_Bldg_WhiteMetal")
    roof_flat(mb, rect(2 * hw, D + 1.0), H, 0.5)
    Fh = rect_facades(-hw, hw, -D / 2 - 0.5, D / 2 + 0.5)
    for F in (Fh[0], Fh[2]):
        frect(mb, F, 1.5, F.L - 1.5, zp1 + 1.2, H - 1.4, 0.02, "IW_Bldg_CivicGlass")
    # end stair / escalator towers down to street level, both ends
    for sx in (-1, 1):
        xa = W / 2 - 8.0 if sx > 0 else -W / 2   # inside the layout footprint (45 m)
        tw = rect(8.0, D, xa, -D / 2)
        walls(mb, rect(8.0, D - 0.01, xa, -D / 2 + 0.005), 0, zp1 + 0.6, "IW_Bldg_WhiteMetal")   # r3: 5 mm behind the deck faces
        roof_flat(mb, tw, zp1 + 0.6, 0.4)
        Ft = rect_facades(xa, xa + 8.0, -D / 2, D / 2)
        outer = Ft[1] if sx > 0 else Ft[3]
        frect(mb, outer, 1.0, D - 1.0, 0.0, 5.5, 0.02, "IW_Bldg_CivicGlassLit")
        for F in (Ft[0], Ft[2]):
            frect(mb, F, 0.8, 7.2, 2.5, zp1 - 0.5, 0.02, "IW_Bldg_CivicGlass")
        # street-level canopy at the exit
        oc = Fa(outer.o, outer.r, outer.n, outer.L)
        fbox(mb, oc, 0.0, D, 3.4, 3.65, 0.0, 3.5, "IW_Bldg_WhiteMetal")
        for a in (0.5, D - 0.5):
            pipe4(mb, oc.P(a, 0.0, 3.3), oc.P(a, 3.4, 3.3), 0.15, "IW_Bldg_SteelGrey")
        # station name boards (east exit = local -x end, and both ends' long faces)
        r = SIGNS["band"]["station"]
        sign_quad(mb, oc.P(D / 2, zp1 - 1.2, 0.05), oc.n, 8.0, 2.0, "IW_Bldg_SignBandLit", r)
    r = SIGNS["band"]["station"]
    for F in (Fh[0], Fh[2]):
        sign_quad(mb, F.P(F.L / 2, H - 0.95, 0.06), F.n, 6.4, 1.6, "IW_Bldg_SignBandLit", r)


def build_tower(mb, b, rng):
    """W§4 H / W§3.5: 14-storey beige condominium with horizontal balcony bands (backdrop)."""
    W, D = b["size"]
    H = float(b["height"]); st = int(b["storeys"])
    sh = (H - 1.2) / st
    fm = "IW_Bldg_FacadeBeige"
    pts = rect(W, D)
    for i in range(4):
        a, c = pts[i], pts[(i + 1) % 4]
        L = math.hypot(c[0] - a[0], c[1] - a[1])
        mb.poly([(a[0], a[1], 0), (c[0], c[1], 0), (c[0], c[1], H), (a[0], a[1], H)], fm,
                uv=[(0, 0), (L, 0), (L, H * 2.9 / sh), (0, H * 2.9 / sh)])
    roof_flat(mb, pts, H, 1.0)
    box(mb, -4, 4, -2, 3, H - 1.0, H + 3.0, "IW_Bldg_MortarBeige")
    Fs = rect_facades(-W / 2, W / 2, -D / 2, D / 2)
    for F, dep in ((Fs[0], 1.6), (Fs[2], 1.3)):
        for k in range(1, st):
            zf = k * sh
            fbox(mb, F, -0.3, F.L + 0.3, zf - 0.2, zf, 0, dep, "IW_Bldg_ConcreteWhite")
            fbox(mb, F, -0.3, F.L + 0.3, zf, zf + 1.05, dep - 0.12, dep, "IW_Bldg_MortarBeige", extra_skip=[(0, 0, -1)])
        for a in slots(F.L, 0.0, 6.0):
            fbox(mb, F, a - 0.1, a + 0.1, sh, H - 1.2, 0, dep + 0.004, "IW_Bldg_ConcreteWhite")   # r3: 4 mm proud of the parapets
    F = Fs[0]
    frect(mb, F, W / 2 - 4, W / 2 + 4, 0, 3.0, 0.03, "IW_Bldg_CivicGlassLit")
    fbox(mb, F, W / 2 - 5, W / 2 + 5, 3.0, 3.3, 0, 2.5, "IW_Bldg_ConcreteWhite")
    sb = SIGNS["by_building"].get(b["id"], {})
    if "apt" in sb:
        sign_quad(mb, F.P(W / 2, 3.65, 0.04), (0, -1, 0), 3.2, 0.8, "IW_Bldg_SignBand", SIGNS["band"][sb["apt"]])
