"""shopstore.py - the convenience store (type C, one storey behind its car park): a deep fascia box with joints, sheets lit by tubes, the lamp sign in relief over the door and
once more on the short side, silver bars, glass bays of unequal width between two piers, the automatic door, condensers on the roof. Research: F5_F10_shops_cafe.md section 4.
Fixed: glass in the old plane, middle of the door at 11.0 m, underside of the fascia at 2.60 m and its front edge 1.2 m before the glass (Tools/world/layout/lights_r2.py, STORE).
The room behind the glass: shop_rooms.py, theme "store"."""
from .core import CTX, M, T, Z, bevel_slab, box, cross, dmb, fbox, frect, mul, own_rng, rect, rect_facades, rect_uv, tube
from .walls import wallq
from .windows import window
from .roofs import flat_rainpipe, roof_flat
from .fittings import acunit, gas_meter
from .shopkit import Shop, _sub, board_of

_LIT, _EM = T("ShopLit"), T("ShopLit", "Emission")
M("IW_Bldg_SignVertLitWeak", (0.90, 0.88, 0.82), _LIT, None, 0.35, emission=(0.30, 0.28, 0.23), emissionTex=_EM, note="sheet of the store with old tubes behind it, evening and night")
M("IW_Bldg_StoreSilver", (0.80, 0.81, 0.81), None, None, 0.55, 0.35, note="bars and mullions of the store", finish="alu")
M("IW_Bldg_StorePanel", (0.90, 0.90, 0.87), None, None, 0.45, note="white sheet of the fascia above and below the lit band", finish="steel_paint")
M("IW_Bldg_StoreSoffit", (0.80, 0.80, 0.77), None, None, 0.30, note="underside of the fascia", finish="steel_paint")

Z_SOFFIT, OUT = 2.60, 1.20                     # underside and depth of the fascia box
BAND = (3.03, 4.08)                            # the lit band: 0.72 m white, 0.26 m stripes, 0.07 m white
TOP = 4.42
EDGES = [1.0, 3.4, 5.8, 7.95, 9.95, 12.05, 14.05, 16.45, 18.85, 21.2]      # posts of the glass front; the door is bay 4, its middle 11.0 m
DOOR = 4


def _sheets(mb, dm, F, a0, a1, d, weak=None, w=1.87):
    """The lit band as sheets with a silver bar over every joint. weak: number of the sheet whose tubes are old."""
    q = board_of("store_plain")["uv"]; n = max(1, int(round((a1 - a0) / w))); p = (a1 - a0) / n
    for i in range(n):
        u = (0.0, 0, 1.0, 1) if i % 2 == 0 else (1.0, 0, 0.0, 1)
        frect(mb, F, a0 + i * p, a0 + (i + 1) * p, BAND[0], BAND[1], d, "IW_Bldg_SignVertLitWeak" if i == weak else "IW_Bldg_SignBandLitAll", rect_uv(_sub(q, *u)))
        if i:
            fbox(dm, F, a0 + i * p - 0.011, a0 + i * p + 0.011, BAND[0], BAND[1], d, d + 0.006, "IW_Bldg_StoreSilver", extra_skip=[Z, (0, 0, -1)])


def _relief(mb, F, a, z, key, d, k=1.0, part=(0, 0, 1, 1), t=0.05):
    """Logo or name as a box of its own that stands before the band."""
    q = board_of(key); w, h = q["w"] * k, q["h"] * k * (part[3] - part[1])
    fbox(mb, F, a - w / 2, a + w / 2, z, z + h, d, d + t, "IW_Bldg_StoreSilver", skip_back=True, extra_skip=[F.n])
    frect(mb, F, a - w / 2, a + w / 2, z, z + h, d + t, "IW_Bldg_SignVertLitAll", rect_uv(_sub(q["uv"], *part)))
    return w


def _condenser(mb, dm, x, y, z, w=1.25, d=0.80, h=1.55):
    """Outdoor unit of the coolers on the roof: two fans in the front, slots, feet, pipes."""
    F = rect_facades(x - w / 2, x + w / 2, y - d / 2, y + d / 2)
    box(mb, x - w / 2, x + w / 2, y - d / 2, y + d / 2, z + 0.12, z + h, "IW_Bldg_StorePanel")
    for sx in (-0.42, 0.42):
        box(dm, x + sx * w - 0.05, x + sx * w + 0.05, y - d / 2 - 0.05, y + d / 2 + 0.05, z, z + 0.12, "IW_Bldg_SteelGrey")
    G = F[0]
    for k in range(2):
        zc = z + 0.12 + (h - 0.12) * (0.27 + 0.46 * k); n = 12
        import math
        ring = [G.P(w / 2 + 0.29 * math.cos(2 * math.pi * i / n), zc + 0.29 * math.sin(2 * math.pi * i / n), 0.006) for i in range(n)]
        dm.poly_n(ring, G.n, "IW_Bldg_SteelDark")
        for j in range(4):
            r = 0.07 + 0.07 * j; tube(dm, [G.P(w / 2 + r * math.cos(2 * math.pi * i / 10), zc + r * math.sin(2 * math.pi * i / 10), 0.012) for i in range(11)], 0.005, "IW_Bldg_StoreSilver", sides=3)
        fbox(dm, G, w / 2 - 0.05, w / 2 + 0.05, zc - 0.05, zc + 0.05, 0.007, 0.02, "IW_Bldg_StoreSilver")
    for j in range(6):
        fbox(dm, F[1], 0.10, d - 0.10, z + 0.35 + 0.16 * j, z + 0.37 + 0.16 * j, 0.0, 0.008, "IW_Bldg_SteelDark"); fbox(dm, F[3], 0.10, d - 0.10, z + 0.35 + 0.16 * j, z + 0.37 + 0.16 * j, 0.0, 0.008, "IW_Bldg_SteelDark")


def _fascia(s):
    mb, dm, F, W = s.mb, s.dm, s.F, s.W; e = 0.20; a0, a1 = -e, W + e
    P = F.P; k = OUT - 0.03                                                                   # the box: front field behind the bars, ends, underside, sloping lid
    lid = 0.10
    for z0, z1 in ((Z_SOFFIT + 0.13, BAND[0] - 0.045), (BAND[1] + 0.045, TOP)):              # white sheets under and over the band
        n = 6
        for i in range(n):
            x0, x1 = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
            frect(mb, F, x0, x1, z0, z1, k, "IW_Bldg_StorePanel")
            if i:
                fbox(dm, F, x0 - 0.006, x0 + 0.006, z0, z1, k, k + 0.003, "IW_Bldg_SteelGrey", extra_skip=[Z, (0, 0, -1)])
    _sheets(mb, dm, F, a0, a1, k, weak=11)
    for z0, z1, t in ((Z_SOFFIT, Z_SOFFIT + 0.13, 0.030), (BAND[0] - 0.045, BAND[0], 0.022), (BAND[1], BAND[1] + 0.045, 0.022), (TOP, TOP + 0.05, 0.030)):      # silver bars, sharp in every distance
        fbox(mb, F, a0 - (0.03 if t > 0.025 else 0), a1 + (0.03 if t > 0.025 else 0), z0, z1, 0.0 if t > 0.025 else k - 0.01, k + t, "IW_Bldg_StoreSilver", skip_back=True)
    for a, sg in ((a0, -1), (a1, 1)):                                                         # the two short ends
        q = [P(a, Z_SOFFIT + 0.13, 0), P(a, Z_SOFFIT + 0.13, k), P(a, TOP, k), P(a, TOP, 0)]; mb.poly_n(q, mul(F.r, sg), "IW_Bldg_StorePanel")
        for z0, z1, m in ((3.03, 3.10, None), (3.10, 3.28, "IW_Bldg_StorePurple"), (3.28, 3.36, "IW_Bldg_StoreYellow")):
            if m:
                S = s.L if sg < 0 else s.R; x0, x1 = (S.L, S.L + k) if sg < 0 else (-k, 0.0); frect(mb, S, x0, x1, z0, z1, e + 0.004, m)
    n = 9                                                                                       # underside in sheets
    for i in range(n):
        x0, x1 = a0 + 0.02 + (a1 - a0 - 0.04) * i / n, a0 + 0.02 + (a1 - a0 - 0.04) * (i + 1) / n
        if i:
            fbox(dm, F, x0 - 0.005, x0 + 0.005, Z_SOFFIT - 0.004, Z_SOFFIT + 0.001, 0.05, OUT - 0.04, "IW_Bldg_SteelGrey", extra_skip=[Z])
    mb.poly_n([P(a0, TOP + 0.05, k + 0.03), P(a1, TOP + 0.05, k + 0.03), P(a1, TOP + 0.05 + lid, 0), P(a0, TOP + 0.05 + lid, 0)], (0, 0, 1), "IW_Bldg_StoreSilver")
    for a, sg in ((a0, -1), (a1, 1)):
        mb.poly_n([P(a, TOP + 0.05, 0), P(a, TOP + 0.05, k + 0.03), P(a, TOP + 0.05 + lid, 0)], mul(F.r, sg), "IW_Bldg_StoreSilver")
    w = _relief(mb, F, 7.72, BAND[0] - 0.055, "store_mark", k + 0.022, 1.12, t=0.075)              # the lamp over the way to the door, the name beside it
    _relief(mb, F, 7.72 + w / 2 + 0.16 + 2.3, BAND[0] + 0.32, "store_name", k, 1.0, (0, 0.11, 1, 0.95), t=0.030)
    for S, a in ((s.R, 1.75), (s.L, s.D - 1.75)):                                               # short sides: a short box with the lamp, and the stripes go on along the wall
        x0, x1 = (0.0, 4.6) if S is s.R else (s.D - 4.6, s.D)
        fbox(mb, S, x0, x1, BAND[0] - 0.12, BAND[1] + 0.12, 0.0, 0.16, "IW_Bldg_StorePanel", extra_skip=[mul(S.r, -1 if S is s.R else 1)])
        frect(mb, S, x0, x1, 3.10, 3.28, 0.163, "IW_Bldg_StorePurple"); frect(mb, S, x0, x1, 3.28, 3.36, 0.163, "IW_Bldg_StoreYellow")
        _relief(mb, S, a + (0.55 if S is s.R else -0.55), BAND[0] + 0.02, "store_mark", 0.166, 0.96, t=0.06)


M("IW_Bldg_StorePurple", (0.355, 0.155, 0.505), None, None, 0.40, finish="steel_paint")
M("IW_Bldg_StoreYellow", (0.93, 0.73, 0.20), None, None, 0.40, finish="steel_paint")


def _front(s, h=2.92):
    """Glass from pier to pier: silver posts, rail at 2.1 m, foot of sheet; the automatic door goes down to the floor and has slim leaves, a rail box and its eye."""
    from .shops import store_room                                                              # (the room code lives beside the other shop rooms)
    from .core import MB
    mb, dm, F = s.mb, s.dm, s.F; fr = "IW_Bldg_StoreSilver"; bays = list(zip(EDGES[:-1], EDGES[1:])); fl = s.base; g = "IW_Bldg_StoreGlass"
    room = CTX.rooms is not None and store_room(mb, F, EDGES[0], EDGES[-1], h, bays, DOOR, fl)
    for i, (p0, p1) in enumerate(bays):
        if not room:
            frect(mb, F, p0, p1, fl if i == DOOR else 0.25, h - 0.08, 0.03, g, rect_uv((0, 0, 1, 1)))
        fbox(mb, F, p0 - 0.03, p0 + 0.03, 0.0, h - 0.08, 0, 0.085, fr)
        if i == DOOR:
            m = (p0 + p1) / 2
            for q0, q1 in ((p0 + 0.03, p0 + 0.075), (m - 0.05, m - 0.004), (m + 0.004, m + 0.05), (p1 - 0.075, p1 - 0.03)):
                fbox(dm, F, q0, q1, fl + 0.012, 2.12, 0.032, 0.068, fr, extra_skip=[Z, (0, 0, -1)])
            for q0, q1 in ((p0 + 0.075, m - 0.05), (m + 0.05, p1 - 0.075)):
                fbox(dm, F, q0, q1, fl + 0.012, fl + 0.12, 0.032, 0.064, fr)
            bevel_slab(dm, F, p0 + 0.03, p1 - 0.03, 2.12, 2.30, 0.031, 0.150, fr, bev=0.012)
            fbox(dm, F, m - 0.13, m + 0.13, 2.335, 2.40, 0.031, 0.115, "IW_Bldg_SteelDark")                      # the eye over the door
            fbox(mb, F, p0, p1, 0.0, fl, 0, 0.06, "IW_Bldg_SteelGrey"); fbox(dm, F, p0 + 0.05, p1 - 0.05, fl, fl + 0.012, 0.0, 0.075, fr, extra_skip=[(0, 0, -1)])
            bevel_slab(dm, F, p0 + 0.10, p1 - 0.10, 0.004, 0.030, 0.10, 1.05, "IW_Bldg_StoreMat", bev=0.008)        # rubber mat before the door
            for k in range(1, 7):
                fbox(dm, F, p0 + 0.14, p1 - 0.14, 0.0305, 0.0325, 0.10 + 0.135 * k, 0.12 + 0.135 * k, "IW_Bldg_StoreMatRib", extra_skip=[(0, 0, -1)])
        else:
            fbox(mb, F, p0 + 0.03, p1 - 0.03, 0.0, 0.25, 0, 0.055, "IW_Bldg_StoreSilver"); bevel_slab(dm, F, p0 + 0.03, p1 - 0.03, 0.25, 0.285, 0.0, 0.10, fr, bev=0.010)
            fbox(dm, F, p0 + 0.03, p1 - 0.03, 2.12, 2.17, 0.031, 0.075, fr)
    a1 = EDGES[-1]; fbox(mb, F, a1 - 0.03, a1 + 0.03, 0.0, h - 0.08, 0, 0.085, fr); fbox(mb, F, EDGES[0] - 0.03, a1 + 0.03, h - 0.08, h, 0, 0.09, fr)
    for q0, q1, m in ((0.0, EDGES[0] - 0.03, "IW_Bldg_ShopTileBrown"), (a1 + 0.03, s.W, "IW_Bldg_ShopTileBrown")):      # tiled piers at the two ends, with a stone foot
        fbox(mb, F, q0, q1, 0.12, h + 0.02, 0.0, 0.07, m, extra_skip=[(0, 0, -1)]); fbox(mb, F, q0, q1, 0.0, 0.12, 0.0, 0.085, "IW_Bldg_Stone")
    for S, x0, x1 in ((s.R, 0.0, 0.55), (s.L, s.D - 0.55, s.D)):
        fbox(mb, S, x0, x1, 0.12, h + 0.02, 0.0, 0.012, "IW_Bldg_ShopTileBrown", extra_skip=[(0, 0, -1)])
    # what hangs outside: ashtray stand and the box of the coiled cable at the pier, a bell for deliveries at the side
    fbox(dm, F, a1 + 0.13, a1 + 0.38, 0.95, 1.30, 0.07, 0.20, "IW_Bldg_StorePanel"); fbox(dm, F, a1 + 0.17, a1 + 0.34, 1.10, 1.24, 0.20, 0.206, "IW_Bldg_StoreYellow")


M("IW_Bldg_StoreMat", (0.12, 0.12, 0.13), None, None, 0.25, finish="rubber")
M("IW_Bldg_StoreMatRib", (0.22, 0.20, 0.28), None, None, 0.25, finish="rubber")


def build_store(mb, b, rng):
    W, D = b["size"]; H = float(b["height"]); base = 0.1; s = Shop(mb, b, base, [base], rng)
    rng.random(); x, y = W / 2, D / 2
    box(mb, -x, x, -y, y, 0, base, "IW_Bldg_Base")
    for p, q in (((-x, -y), (x, -y)), ((x, -y), (x, y)), ((x, y), (-x, y)), ((-x, y), (-x, -y))):
        wallq(mb, p, q, base, H, "IW_Bldg_WhitePanel")
    roof_flat(mb, rect(W, D), H, 0.5, "IW_Bldg_StoreSilver"); s.kind, s.top = "flat", H
    _fascia(s); _front(s)
    r = own_rng("store")
    for i, a in enumerate((-7.6, -5.9, -4.2, 4.9, 6.6)):                                          # condensers in a row behind the edge of the roof
        _condenser(mb, s.dm, a, -y + 1.35, H - 0.5, h=1.50 if i < 3 else 1.28)
    # back and sides: steel door, high windows, meters, the pipes of the coolers down the wall
    B, R, L = s.B, s.R, s.L
    from entrances import door
    door(mb, B, 4.2, 0.9, 2.0, ("steel",), z=base, canopy=False); door(mb, B, 9.0, 1.5, 2.1, ("steel",), z=base, canopy=False)
    fbox(mb, B, 3.4, 10.2, 2.35, 2.43, 0.0, 0.95, "IW_Bldg_StoreSilver")
    for a in (13.0, 15.4):
        window(mb, B, a, 1.75, 1.2, 0.55, rng, small=True)
    for a in (17.6, 18.7, 19.8):
        acunit(mb, B, a, base)
    for k in range(3):
        tube(s.dm, [B.P(17.3 + 0.10 * k, 0.6, 0.07), B.P(17.3 + 0.10 * k, H - 0.05, 0.07), B.P(17.3 + 0.10 * k, H + 0.10, -0.25)], 0.035, "IW_Bldg_PipeGrey", sides=6)
    gas_meter(mb, L, 3.0)
    flat_rainpipe(mb, B, H)
    for S in (R, L):                                                                                 # joints of the wall sheets and the sheet of the foot
        n = 5
        for i in range(1, n):
            a = D * i / n; fbox(s.dm, S, a - 0.008, a + 0.008, 0.36, 2.88, 0.0, 0.006, "IW_Bldg_SteelGrey", extra_skip=[Z, (0, 0, -1)])
        a0, a1 = (0.56, D) if S is R else (0.0, D - 0.56); fbox(mb, S, a0, a1, 0.1, 0.35, 0.0, 0.02, "IW_Bldg_SteelGrey", extra_skip=[(0, 0, -1)])
