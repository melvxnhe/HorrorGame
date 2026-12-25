"""balcony.py - balconies, railings and what people keep on them. Contracts: Design/AssetQuality/buildings/MODULES.md; forms and sizes: research/F4_F8_openings_fittings.md
section 3 (F4F8 below).

balcony()    one balcony before a wall, in five kinds:
             alu    kit of aluminium sections in front of a timber house: front beam 165 x 70, side beams, joists, deck of hollow boards, posts 70 x 70 down to the ground where
                    the yard has room for them, else wall brackets; bars, frosted panels or slats; some with a polycarbonate roof
             steel  painted angle iron of 1955 to 1985 on brackets: boards or sheet as a floor, round bars or crosses, rust where water stands
             box    cantilevered with a waist wall in the cladding of the house, metal coping, flat soffit with a dark gap; closed, with a rail on it, with slots or a barred opening
             inset  a recess behind the front wall: call balcony() BEFORE its window and put the window on the facade that comes back
             slab   concrete floor of flats: drip groove, upstand, bars or wall, downpipe through the floors, escape hatch, hangers under the floor above
railing()    bars on their own; partition() = board between two flats
Every balcony gets its drain to the ground, holders for the poles and, in summer, washing, pots, cooler and dish (balcony_fill). All choices by core.own_rng: the draws of
rng, U() and V() stay in number and order.
"""
import json
import math
import os

from entrances import BLACK, BRONZE, IVORY, SILVER, disc, section_colour

from .core import (CTX, FILL, M, MATERIALS, REPO, T, U, V, Z, add, bevel_slab, dmb, Fa, fbox, fill_on, fprofile, mul, norm, own_rng, pipe4, poles_on, props_on, slots,
                   to_local)
from .fittings import (GALV, OLD, STEEL, acunit, bs_dish, clip_on, empty_line, faces_sw, hang_laundry, hung, is_free, lay_pipe, pot_plant, stain, wall_pieces, wall_top)
from .walls import TRIM_WALLS, cut, holes_on

M("IW_Bldg_Rail", (0.85, 0.85, 0.85), T("Rail"), None, 0.4, 0.5, cutout=True)
M("IW_Bldg_F8IronBlue", (0.22, 0.30, 0.36), None, None, 0.25, note="old balconies of angle iron, faded blue", finish="steel_paint")
M("IW_Bldg_F8IronGreen", (0.26, 0.36, 0.31), None, None, 0.25, note="the same, green", finish="steel_paint")
M("IW_Bldg_F8IronBrown", (0.33, 0.20, 0.16), None, None, 0.25, note="the same, red-brown", finish="steel_paint")
M("IW_Bldg_F8IronCream", (0.68, 0.64, 0.54), None, None, 0.25, note="the same, cream", finish="steel_paint")
M("IW_Bldg_F8Frost", (0.60, 0.63, 0.63), None, None, 0.50, note="frosted panels of balconies", finish="plastic")
M("IW_Bldg_F8Smoke", (0.36, 0.34, 0.31), None, None, 0.60, note="smoked panels of balconies", finish="plastic")
M("IW_Bldg_F8Deck", (0.50, 0.48, 0.44), None, None, 0.20, note="deck of hollow aluminium boards, grey-brown", finish="alu")
_IRON = ("IW_Bldg_F8IronBlue", "IW_Bldg_F8IronGreen", "IW_Bldg_F8IronBrown", "IW_Bldg_F8IronBrown", "IW_Bldg_F8IronCream")
_KINDS = {"s40": ("steel", "steel", "steel", "alu"), "s50": ("alu", "alu", "steel", "box"), "h1": ("alu", "alu", "box", "box"), "h10": ("box", "box", "alu"), "r1": ("box", "box", "box", "alu")}
_UP, _DOWN = Z, (0.0, 0.0, -1.0)
_LAYOUT = {}


def _yard(bid):
    """Depth of the free ground before the front of a building (layout), 0 when it is unknown."""
    if not _LAYOUT:
        with open(os.path.join(REPO, "Assets", "Iwatsuki", "Layout", "iwatsuki_layout.json"), encoding="utf-8") as f:
            _LAYOUT.update({q["id"]: float(q.get("yard_depth", 0.0) or 0.0) for q in json.load(f)["buildings"]})
    return _LAYOUT.get(bid, 0.0)


def _ends(F, a0, a1, d1):
    """The two side faces of a box a0..a1 that stands d1 out of facade F, as facades seen from outside: (left, place(d)), (right, place(d)); place = along the facade."""
    return ((Fa(F.P(a0, 0.0, 0.0), F.n, mul(F.r, -1), d1), lambda d: d), (Fa(F.P(a1, 0.0, d1), mul(F.n, -1), F.r, d1), lambda d: d1 - d))


def _wall_under(mb, F, a, z):
    """Material of the pending wall at (a, z) of facade F, None when there is none."""
    p = F.P(a, 0.0)
    for (G, z0, z1), w in zip(wall_pieces(mb), [w for w in CTX.walls or [] if w.mb is mb and w.L > 0.3]):
        q = (p[0] - G.o[0], p[1] - G.o[1])
        if G.r[0] * F.r[0] + G.r[1] * F.r[1] > 0.999 and abs(q[0] * G.n[0] + q[1] * G.n[1]) < 0.05 and -0.01 < q[0] * G.r[0] + q[1] * G.r[1] < G.L + 0.01 and z0 <= z <= z1:
            return w.mat
    return None


# =============================================================================================== railings
def _bar(mb, G, x0, x1, z0, z1, w, mat, r=0.010, caps=True):
    """Lengthwise section with two rounded upper edges, w thick, centred on the frame's plane."""
    h = w / 2; r = min(r, h * 0.8, (z1 - z0) * 0.45); fprofile(mb, G, x0, x1, [(-h, z0), (h, z0), (h, z1 - r), (h - r, z1), (r - h, z1), (-h, z1 - r)], mat, caps)


def _post(mb, G, x, z0, z1, w, mat, top=False):
    fbox(mb, G, x - w / 2, x + w / 2, z0, z1, -w / 2, w / 2, mat, skip_back=False, extra_skip=[_DOWN] if top else [_DOWN, _UP])


def _bays(x0, x1, pitch):
    n = max(1, int(math.ceil((x1 - x0) / pitch - 0.02))); return [x0 + (x1 - x0) * i / n for i in range(n + 1)]


def rail_alu(mb, G, x0, x1, z0, z1, mat, fill="bars", first=True, last=True):
    """Aluminium railing in the plane of frame G from z0 (deck) to z1: posts each 1.2 m, broad hand rail, lower rail, between them bars 24 x 20 (109 clear), panels in their
    frames or slats. first / last: a post at this end."""
    X = _bays(x0, x1, 1.22); h = 0.050; zb, zt = z0 + 0.075, z1 - h; _bar(mb, G, x0 - 0.03, x1 + 0.03, zt, z1, 0.066, mat, 0.014); _bar(mb, G, x0, x1, zb, zb + 0.036, 0.034, mat, 0.005, caps=False)
    for i, x in enumerate(X):
        if (i or first) and (i < len(X) - 1 or last):
            _post(mb, G, x, z0, zt, 0.045, mat)
    for u, w in zip(X[:-1], X[1:]):
        u, w = u + 0.0225, w - 0.0225
        if fill == "bars":
            n = max(1, int(round((w - u) / 0.133)) - 1)
            for k in range(1, n + 1):
                x = u + (w - u) * k / (n + 1); fbox(mb, G, x - 0.012, x + 0.012, zb + 0.036, zt, -0.010, 0.010, mat, skip_back=False, extra_skip=[_UP, _DOWN])
        elif fill in ("IW_Bldg_F8Frost", "IW_Bldg_F8Smoke"):
            for y0, y1 in ((zb + 0.036, zt),):
                for d, n in ((0.004, G.n), (-0.004, mul(G.n, -1))):
                    mb.poly_n([G.P(u, y0, d), G.P(w, y0, d), G.P(w, y1, d), G.P(u, y1, d)], n, fill)
                for x, s in ((u, 1), (w, -1)):
                    a, b = sorted((x, x + s * 0.014)); fbox(mb, G, a, b, y0, y1, -0.012, 0.012, mat, skip_back=False, extra_skip=[_UP, _DOWN])
        else:                                                       # slats, each leaning a little, so that one sees only what is below
            y = zb + 0.050
            while y + 0.070 < zt:
                P = [(y, 0.012), (y + 0.066, 0.000), (y + 0.066, -0.008), (y, 0.004)]
                for (p0, d0), (p1, d1), n in ((P[0], P[1], add(G.n, (0, 0, 0.18))), (P[1], P[2], _UP), (P[2], P[3], mul(G.n, -1)), (P[3], P[0], _DOWN)):
                    mb.poly_n([G.P(u, p0, d0), G.P(w, p0, d0), G.P(w, p1, d1), G.P(u, p1, d1)], n, mat)
                y += 0.088


def rail_iron(mb, G, x0, x1, z0, z1, mat, form, rust, first=True, last=True):
    """Railing of angle and round iron, about 1965: posts each 0.9 m, flat bar on top, upright rods or crosses between two rails."""
    X = _bays(x0, x1, 0.95); _bar(mb, G, x0 - 0.02, x1 + 0.02, z1 - 0.022, z1, 0.042, mat, 0.004); zb = z0 + 0.09; fbox(mb, G, x0, x1, zb, zb + 0.028, -0.004, 0.004, mat, skip_back=False)
    for i, x in enumerate(X):
        if (i or first) and (i < len(X) - 1 or last):
            _post(mb, G, x, z0 + 0.05, z1 - 0.022, 0.032, mat); _post(mb, G, x, z0 - 0.002, z0 + 0.05, 0.035, rust, top=True)
    mid = z1 - 0.20 if form == "bars" else z1 - 0.34; fbox(mb, G, x0, x1, mid, mid + 0.026, -0.004, 0.004, mat, skip_back=False)
    for u, w in zip(X[:-1], X[1:]):
        if form == "bars":
            n = max(2, int(round((w - u) / 0.112)))
            for k in range(1, n):
                x = u + (w - u) * k / n; fbox(mb, G, x - 0.0065, x + 0.0065, zb + 0.028, z1 - 0.022, -0.0065, 0.0065, mat, skip_back=False, extra_skip=[_UP, _DOWN])
        else:
            for p, q, d in (((u, zb + 0.02), (w, mid), 0.005), ((u, mid), (w, zb + 0.02), -0.005)):
                pipe4(mb, G.P(p[0], p[1], d), G.P(q[0], q[1], d), 0.012, mat)
            c = (u + w) / 2; disc(mb, G, c, (zb + mid) / 2 + 0.01, 0.010, 0.016, 0.030, mat, 8)
            for k in (1, 2, 3):
                x = u + (w - u) * k / 4; fbox(mb, G, x - 0.0065, x + 0.0065, mid + 0.026, z1 - 0.022, -0.0065, 0.0065, mat, skip_back=False, extra_skip=[_UP, _DOWN])


def railing(mb, F, a0, a1, z0, z1, d, mat, posts=True, pitch=0.11):
    """Bar railing on facade F at distance d: hand rail 50 x 40, lower rail, posts every ~1.6 m, bars 18 mm (R§2.4)."""
    G = Fa(F.P(0.0, 0.0, d), F.r, F.n, F.L); _bar(mb, G, a0, a1, z1 - 0.04, z1, 0.05, mat); fbox(mb, G, a0, a1, z0, z0 + 0.03, -0.015, 0.015, mat, skip_back=False); L = a1 - a0
    if posts:
        for x in _bays(a0, a1, 1.6):
            _post(mb, G, x, z0 - 0.06, z1 - 0.04, 0.04, mat)
    for aa in slots(L, 0.04, pitch):
        fbox(mb, G, a0 + aa - 0.009, a0 + aa + 0.009, z0 + 0.03, z1 - 0.04, -0.009, 0.009, mat, skip_back=False, extra_skip=[_UP, _DOWN])


def partition(mb, F, a, zf, z1, depth, era=None):
    """Board between two flats (to be broken through when it burns): two fields in a light metal frame, 60 mm off the floor and as much off the slab above, a blank sheet where
    the notice was. z1 = underside of the slab above."""
    dm = dmb(mb); m = IVORY if (era or CTX.era) in OLD else SILVER; z0, zt = zf + 0.10, min(z1 - 0.06, zf + 2.05); d0, d1 = 0.03, depth - 0.10; mid = z0 + (zt - z0) * 0.44
    for s in (-1, 1):
        G = Fa(F.P(a, 0.0, 0.0 if s < 0 else d1 + d0), F.n if s < 0 else mul(F.n, -1), mul(F.r, s), depth); x0, x1 = d0, d1
        for q in ((x0, x1, z0, mid - 0.015), (x0, x1, mid + 0.015, zt)):
            dm.poly_n([G.P(q[0], q[2], 0.004), G.P(q[1], q[2], 0.004), G.P(q[1], q[3], 0.004), G.P(q[0], q[3], 0.004)], G.n, "IW_Bldg_WhitePanel")
        if s > 0:
            c = (x0 + x1) / 2; fbox(dm, G, c - 0.12, c + 0.12, mid + 0.55, mid + 0.72, 0.004, 0.007, "IW_Bldg_F8Beige")
    H = Fa(F.P(a, 0.0, 0.0), F.r, F.n, 1.0)
    for y0, y1 in ((z0 - 0.03, z0), (mid - 0.015, mid + 0.015), (zt, zt + 0.03)):
        fbox(dm, H, -0.016, 0.016, y0, y1, d0, d1, m, skip_back=False)
    for d in (d0, d1 - 0.032):
        fbox(dm, H, -0.016, 0.016, zf, zt + 0.03, d, d + 0.032, m, skip_back=False)


# =============================================================================================== floors, roofs, drains
def _boards(dm, F, a0, a1, z, d0, d1, w, mat, top):
    """Floor of boards along the wall, seen from below: strips with dark gaps; one sheet on top."""
    n = max(1, int(round((d1 - d0) / w))); dm.poly_n([F.P(a0, z, d0), F.P(a1, z, d0), F.P(a1, z, d1), F.P(a0, z, d1)], _DOWN, "IW_Bldg_SteelDark")
    for i in range(n):
        u, v = d0 + (d1 - d0) * i / n + 0.004, d0 + (d1 - d0) * (i + 1) / n - 0.004; dm.poly_n([F.P(a0, z - 0.007, u), F.P(a1, z - 0.007, u), F.P(a1, z - 0.007, v), F.P(a0, z - 0.007, v)], _DOWN, mat)
        for x, s in ((u, -1), (v, 1)):
            dm.poly_n([F.P(a0, z - 0.007, x), F.P(a1, z - 0.007, x), F.P(a1, z, x), F.P(a0, z, x)], mul(F.n, s), mat)
    dm.poly_n([F.P(a0, top, d0), F.P(a1, top, d0), F.P(a1, top, d1), F.P(a0, top, d1)], _UP, mat)


def _feet(mb, F, xs, d):
    """Can posts stand on the ground at (x, d)? Only in a front yard deep enough, clear of doors, their steps, parked cars, poles and things of the layout."""
    if CTX.xf is None or CTX.bid is None or F.n[1] > -0.999 or _yard(CTX.bid) < d + 0.30:
        return False
    for x in xs:
        if any(h[2] < 0.75 and h[0] - 0.36 < x < h[1] + 0.36 for h in holes_on(mb, F)) or any(True for _ in props_on(F, x - 0.15, x + 0.15, d + 0.25)) or any(abs(q[0] - x) < 0.35 and q[1] < d + 0.5 for q in poles_on(F, x - 0.1, x + 0.1, 1.0, d + 0.4)):
            return False
        p = F.P(x, 0.0, d)
        for _, kit, cx, cy, facing in CTX.cars:
            q = to_local(cx, cy); u = (p[0] - q[0], p[1] - q[1])
            if math.hypot(*u) < 2.6:
                c, s = math.cos(CTX.xf[0]), math.sin(CTX.xf[0]); f = math.radians(facing); w = (math.sin(f), math.cos(f)); w = (w[0] * c + w[1] * s, -w[0] * s + w[1] * c)
                if abs(u[0] * w[0] + u[1] * w[1]) < 2.55 and abs(-u[0] * w[1] + u[1] * w[0]) < 1.12:
                    return False
    return True


def _bracket_at(mb, F, x, lo, hi, zf, zb):
    """Place, height and reach (share of the depth) of a wall bracket near x: full size where the wall is free, else a little beside it, else a short one over what is there."""
    for h, e in ((0.66, 0.72), (0.46, 0.55), (0.30, 0.36)):
        for q in (0.0, 0.16, -0.16, 0.32, -0.32):
            if lo - 1e-6 <= x + q <= hi + 1e-6 and not any(b[0] < x + q + 0.06 and b[1] > x + q - 0.06 and b[2] < zb and b[3] > zf - h - 0.12 for b in (*holes_on(mb, F), *hung(F))):
                return x + q, h, e
    return x, 0.30, 0.36


def _downpipe(mb, dm, F, a0, a1, zt, r, mat, first=1, z_foot=0.0, near=()):
    """A pipe on the wall from zt to the ground at one of the two ends of the balcony, where nothing hangs yet. Gives its place, or None."""
    cands = [q for k in ((a1, a0) if first > 0 else (a0, a1)) for q in ((k - 0.06, k + 0.07, k - 0.20, k + 0.20) if k == a1 else (k + 0.06, k - 0.07, k + 0.20, k - 0.20))]; d = r + 0.030
    a = next((q for q in cands if is_free(mb, F, q - r - 0.01, q + r + 0.01, z_foot + 0.5, zt, more=near)), None)
    if a is None:
        return None
    lay_pipe(dm, [F.P(a, zt, d), F.P(a, z_foot + 0.10, d), F.P(a, z_foot + 0.045, d + 0.075)], r, mat, 8, bend=0.02, caps=(True, True)); z = z_foot + 0.70
    while z < zt - 0.15:
        clip_on(dm, F, a, z, d + r + 0.004, r + 0.010, mat); z += 1.1
    hung(F).append((a - r - 0.02, a + r + 0.02, z_foot, zt)); return a


def _shelter(mb, dm, F, a0, a1, zf, depth, mat, sheet, iron=False, wave=False):
    """Light roof over the balcony: ledger on the wall at 2.42 m, front beam on two thin posts at 2.2 m, rafters, sheets. False when the eave hangs too low."""
    top = wall_top(mb, F, (a0 + a1) / 2, zf + 0.5)
    if top is None or top < zf + 2.62 + 0.30 * (CTX.roof_overhang or 0.5):
        return False
    zw, zo, d1 = zf + 2.40, zf + 2.20, depth + 0.06; t = 0.030 if iron else 0.045; bm = 0.035 if iron else 0.055; g = (zw - zo) / d1
    fbox(dm, F, a0, a1, zw - 0.050, zw + 0.012, 0.0, 0.035, mat); fbox(dm, F, a0 - 0.03, a1 + 0.03, zo - bm, zo, depth - 0.02 - t, depth - 0.02, mat, skip_back=False)
    for x in (a0 + 0.03, a1 - 0.03):
        fbox(dm, F, x - t / 2, x + t / 2, zf + 1.05, zo - bm, depth - 0.02 - t, depth - 0.02, mat, skip_back=False, extra_skip=[_UP, _DOWN])
    for x in _bays(a0 + 0.02, a1 - 0.02, 0.62):
        P = [F.P(x - 0.012, zw - 0.004, 0.030), F.P(x - 0.012, zw - 0.004 - g * d1, d1), F.P(x - 0.012, zw - 0.040 - g * d1, d1), F.P(x - 0.012, zw - 0.040, 0.030)]; Q = [add(p, mul(F.r, 0.024)) for p in P]
        dm.poly_n(P, mul(F.r, -1), mat); dm.poly_n(Q, F.r, mat); dm.poly_n([P[2], Q[2], Q[3], P[3]], _DOWN, mat); dm.poly_n([P[1], Q[1], Q[2], P[2]], F.n, mat)
    n = norm(add(F.n, (0, 0, 1.0 / g))) if g > 1e-6 else _UP
    if wave:                                                       # corrugated plastic: the ribs run down the slope
        k = max(4, int((a1 - a0 + 0.1) / 0.076)); X = [(a0 - 0.05 + (a1 - a0 + 0.1) * i / k, 0.018 if i % 2 else 0.0) for i in range(k + 1)]
        for (u, hu), (v, hv) in zip(X[:-1], X[1:]):
            q = [F.P(u, zo + hu + 0.006 - g * 0.07, d1 + 0.07), F.P(v, zo + hv + 0.006 - g * 0.07, d1 + 0.07), F.P(v, zw + hv + 0.006, 0.0), F.P(u, zw + hu + 0.006, 0.0)]; dm.poly_n(q, n, sheet); dm.poly_n(q, mul(n, -1), sheet)
    else:
        q = [F.P(a0 - 0.03, zo + 0.004 - g * 0.05, d1 + 0.05), F.P(a1 + 0.03, zo + 0.004 - g * 0.05, d1 + 0.05), F.P(a1 + 0.03, zw + 0.004, 0.0), F.P(a0 - 0.03, zw + 0.004, 0.0)]; dm.poly_n(q, n, sheet); dm.poly_n(q, mul(n, -1), sheet)
        fbox(dm, F, a0 - 0.04, a1 + 0.04, zo - 0.050 - g * 0.05, zo + 0.012 - g * 0.05, d1 + 0.045, d1 + 0.100, mat, skip_back=False)                                                          # gutter
    return True


def _pierced(mb, G, x0, x1, z0, z1, t, mat, holes=(), ends=(True, True), inner=True, trim=None):
    """Free wall t thick whose outer face lies in the plane of frame G, with openings (x0, x1, z0, z1) and their reveals."""
    xs = sorted({x0, x1, *[c for h in holes for c in h[:2]]})
    for d, n in ((0.0, G.n), (-t, mul(G.n, -1))):
        if d and not inner:
            continue
        for u, w in zip(xs[:-1], xs[1:]):
            m = (u + w) / 2; y = z0
            for h0, h1 in [*sorted((h[2], h[3]) for h in holes if h[0] < m < h[1]), (z1, z1)]:
                if h0 - y > 1e-4:
                    mb.poly_n([G.P(u, y, d), G.P(w, y, d), G.P(w, h0, d), G.P(u, h0, d)], n, mat)
                y = h1
    for h in holes:
        for q, n in ((((h[0], h[2]), (h[1], h[2])), _UP), (((h[0], h[3]), (h[1], h[3])), _DOWN), (((h[0], h[2]), (h[0], h[3])), G.r), (((h[1], h[2]), (h[1], h[3])), mul(G.r, -1))):
            mb.poly_n([G.P(*q[0], 0.0), G.P(*q[1], 0.0), G.P(*q[1], -t), G.P(*q[0], -t)], n, trim or mat)
    for x, s, on in ((x0, -1, ends[0]), (x1, 1, ends[1])):
        if on:
            mb.poly_n([G.P(x, z0, 0.0), G.P(x, z1, 0.0), G.P(x, z1, -t), G.P(x, z0, -t)], mul(G.r, s), mat)


def _coping(dm, F, a0, a1, z, depth, t, mat, back=True):
    """Metal cap on a waist wall round three sides: 25 mm over both faces, lip of 32 mm; the joints of the front piece show."""
    prof = lambda d0, d1: [(d0, z - 0.032), (d1, z - 0.032), (d1, z + 0.004), (d1 - 0.008, z + 0.012), (d0 + 0.008, z + 0.010), (d0, z + 0.002)]
    fprofile(dm, F, a0 - 0.022, a1 + 0.022, prof(depth - t - 0.022, depth + 0.022), mat)
    for G, at in _ends(F, a0, a1, depth) if back else ():
        x0, x1 = sorted((at(0.0), at(depth - t - 0.022))); H = Fa(G.P(0.0, 0.0, -t), G.r, G.n, G.L); fprofile(dm, H, x0, x1, [(q, w - 0.001) for q, w in prof(-0.022, t + 0.022)], mat, caps=False)
    if a1 - a0 > 2.6:
        x = a0 + (a1 - a0) * 0.5; fprofile(dm, F, x - 0.020, x + 0.020, [(p + (0.002 if p > depth else -0.002 if p < depth - t else 0.0), q + (0.002 if q > z else 0.0)) for p, q in prof(depth - t - 0.022, depth + 0.022)], mat)


# =============================================================================================== the balcony
def balcony(mb, F, a0, a1, zf, rng, depth=0.9, solid=False, wall_mat=None, laundry=True, ac=False, units=1, unit_ac=False, kind=None):
    """Balcony before facade F from a0 to a1, floor at zf, depth out of the wall (R§2.4, F4F8 section 3); kind: see the top of the file, None = by period and by solid / units.
    Returns the facade its window belongs on: F, for "inset" the back wall of the recess (then call this before window()). Nothing under 2.6 m stands out of the wall
    except the posts of a kit in a yard with room for them, and its downpipe."""
    dm = dmb(mb); r = own_rng("balcony", round(a0, 2), round(zf, 1)); house = own_rng("balconies"); era = CTX.era or "h1"
    if not solid:
        U().random()                                                # (the old choice of the rail's colour: the U1 row stays in step)
    asked = kind; kind = kind or ("slab" if units > 1 else "box" if solid else house.choice(_KINDS.get(era, _KINDS["h1"])))
    if kind == "box" and asked is None and depth < 0.62:
        kind = "alu" if era not in OLD else "steel"
    F2, back = F, 0.0
    if kind == "inset":
        F2 = _inset(mb, F, a0, a1, zf, depth, wall_mat, r, house)
        if F2 is None:
            kind, F2 = "box", F
        else:
            back = depth
    zl = zf + 1.58; low = False
    if kind == "alu": _alu(mb, F, a0, a1, zf, depth, r, house)
    elif kind == "steel": _steel(mb, F, a0, a1, zf, depth, r, house)
    elif kind == "box": low = _box(mb, F, a0, a1, zf, depth, wall_mat, r, house)
    elif kind == "slab": _slab(mb, F, a0, a1, zf, depth, solid, wall_mat, units, r, house)
    FILL["balcony_" + kind] = FILL.get("balcony_" + kind, 0) + 1; CTX.notes["balcony"] = kind
    b0, b1 = (a0, a1) if not back else (a0 + 0.02, a1 - 0.02)
    poles = (depth * 0.52,) if depth < 0.95 else (depth * 0.45, depth * 0.7)
    if laundry:
        zl = zf + 1.60 if kind in ("inset", "slab") else (zf + 1.02 if low else zf + 1.55); poles = (max(0.18, depth - 0.36),) if low else poles
        _gear(mb, dm, F2, b0, b1, zf, zl, depth, poles, units, kind, low, house)
    if ac:
        aa = a0 + 0.6 if rng.random() < 0.5 else a1 - 0.6
        acunit(mb, F2, aa, zf + 0.02, d0=0.12)
    if laundry:
        balcony_fill(mb, F2, a0, a1, zf, depth, "both" if ac else ("right" if unit_ac else False), units=units, zl=zl, poles=poles)   # U2 fill
    return F2


def _alu(mb, F, a0, a1, zf, depth, r, house):
    """Kit of aluminium sections (F4F8 section 3, A)."""
    dm = dmb(mb); era = CTX.era or "h1"; m = house.choice({"s40": (SILVER, BRONZE), "s50": (SILVER, BRONZE, BRONZE), "h1": (BRONZE, BRONZE, SILVER, IVORY)}.get(era, (BLACK, BRONZE, IVORY, SILVER))); L = a1 - a0; hb = 0.165; zb = zf - hb
    fill = house.choice(("bars",) * 6 + ("IW_Bldg_F8Frost", "slats") if era in OLD else ("bars",) * 4 + ("slats", "IW_Bldg_F8Frost", "IW_Bldg_F8Frost", "IW_Bldg_F8Smoke")); d1 = depth - 0.01
    fprofile(mb, F, a0, a1, [(d1 - 0.070, zb), (d1 - 0.006, zb), (d1, zb + 0.006), (d1, zf - 0.006), (d1 - 0.006, zf), (d1 - 0.070, zf)], m)                                                       # front beam with two lines in its face
    for z, h in ((zf - 0.040, 0.034), (zb + 0.012, 0.012)):
        fbox(dm, F, a0 - 0.004, a1 + 0.004, z, z + h, d1, d1 + 0.007, m)
    for x0, x1 in ((a0, a0 + 0.050), (a1 - 0.050, a1)):
        fbox(mb, F, x0, x1, zb + 0.012, zf - 0.002, 0.0, d1 - 0.070, m)
    fbox(dm, F, a0 + 0.050, a1 - 0.050, zb + 0.030, zf - 0.008, 0.0, 0.045, m)                                                                                                                      # ledger on the wall
    _boards(dm, F, a0 + 0.050, a1 - 0.050, zf - 0.040, 0.045, d1 - 0.070, 0.125, "IW_Bldg_F8Deck", zf - 0.004)
    for x in _bays(a0 + 0.05, a1 - 0.05, 0.92)[1:-1]:                                                                                                                                              # joists
        fbox(dm, F, x - 0.022, x + 0.022, zb + 0.040, zf - 0.047, 0.045, d1 - 0.070, m, skip_back=False)
    G = Fa(F.P(0.0, 0.0, d1 - 0.035), F.r, F.n, F.L); rail_alu(dm, G, a0 + 0.028, a1 - 0.028, zf, zf + 1.13, m, fill)
    for (H, at), s in zip(_ends(F, a0 + 0.028, a1 - 0.028, d1 - 0.035), (0, 1)):
        x0, x1 = sorted((at(0.030), at(d1 - 0.035))); rail_alu(dm, H, x0, x1, zf - 0.002, zf + 1.128, m, fill, first=s == 0, last=s == 1)
    # what carries it
    px = (a0 + 0.035, a1 - 0.035); dp = d1 - 0.036; feet = _feet(mb, F, px, dp); side = r.choice((-1, 1))
    if feet:
        FILL["balcony_posts"] = FILL.get("balcony_posts", 0) + 1
        for x in px:
            fbox(mb, F, x - 0.035, x + 0.035, -0.03, zb, dp - 0.035, dp + 0.035, m, skip_back=False, extra_skip=[_UP]); bevel_slab(dm, F, x - 0.095, x + 0.095, -0.03, 0.035, dp - 0.095, dp + 0.095, "IW_Bldg_F8Concrete", bev=0.012)
            fbox(dm, F, x - 0.038, x + 0.038, zb - 0.10, zb, dp - 0.038, dp + 0.038, m, skip_back=False); hung(F).append((x - 0.06, x + 0.06, 0.0, zb))
        x = px[(side + 1) // 2]; q = 1 if x < (a0 + a1) / 2 else -1; e = x + q * 0.062                                                                                                             # drain down the post
        lay_pipe(dm, [F.P(e, zb + 0.01, dp - 0.01), F.P(e, 0.16, dp - 0.01), F.P(e + q * 0.02, 0.055, dp + 0.05)], 0.0225, m if m != BLACK else "IW_Bldg_PipeGrey", 8, bend=0.02, caps=(False, True))
        for z in (0.55, 1.45, 2.35):
            fbox(dm, F, *sorted((x + q * 0.034, e + q * 0.030)), z, z + 0.018, dp - 0.040, dp + 0.020, m, skip_back=False)
    else:
        for x in ([a0 + 0.045, a1 - 0.045] if L < 3.0 else [a0 + 0.045, (a0 + a1) / 2, a1 - 0.045]):                                                                                              # brackets
            x, h, e = _bracket_at(mb, F, x, a0 + 0.045, a1 - 0.045, zf, zb); fbox(dm, F, x - 0.040, x + 0.040, zf - h - 0.06, zb + 0.030, 0.0, 0.010, m); pipe4(dm, F.P(x, zf - h, 0.018), F.P(x, zb + 0.008, depth * e), 0.042, m)
            fbox(dm, F, x - 0.024, x + 0.024, zb - 0.030, zb + 0.013, 0.010, depth * 0.80, m, skip_back=False); stain(F, x, zf - h - 0.06, 0.08, "bracket")
        e = (a1 - 0.10) if side > 0 else (a0 + 0.10); lay_pipe(dm, [F.P(e, zb + 0.01, d1 - 0.10), F.P(e, zb - 0.055, d1 - 0.10), F.P(e, zb - 0.16, 0.055), F.P(e, zb - 0.22, 0.055)], 0.020, "IW_Bldg_PipeGrey", 8, bend=0.02)
        a = _downpipe(mb, dm, F, e - 0.06 if side < 0 else a0, e + 0.06 if side > 0 else a1, zb - 0.21, 0.020, "IW_Bldg_PipeGrey", side)
        if a is not None and abs(a - e) > 0.01:
            lay_pipe(dm, [F.P(e, zb - 0.205, 0.055), F.P(a, zb - 0.225, 0.055)], 0.020, "IW_Bldg_PipeGrey", 6, caps=(True, True))
        elif a is None:
            stain(F, e, zb - 0.22, 0.10, "drain")
    if house.random() < 0.40:
        _shelter(mb, dm, F, a0, a1, zf, depth, m, "IW_Bldg_Polycarbonate")


def _steel(mb, F, a0, a1, zf, depth, r, house):
    """Painted angle iron on brackets, wooden or sheet floor (F4F8 section 3, E)."""
    dm = dmb(mb); m = house.choice(_IRON); rust = "IW_Bldg_F8Rust"; form = house.choice(("bars", "bars", "bars", "cross")); d1 = depth - 0.01; zb = zf - 0.065; wood = house.random() < 0.5
    for q in ((a0, a1, zb, zf - 0.004, d1 - 0.008, d1), (a0, a1, zb - 0.007, zb, d1 - 0.062, d1)):                                                                                                 # angle at the front, its flange inwards
        fbox(mb, F, *q[:4], *q[4:], m, skip_back=False)
    for x0, x1, y0, y1 in ((a0, a0 + 0.008, a0, a0 + 0.06), (a1 - 0.008, a1, a1 - 0.06, a1)):
        fbox(mb, F, x0, x1, zb, zf - 0.004, 0.0, d1 - 0.008, m, skip_back=False); fbox(dm, F, y0, y1, zb - 0.007, zb, 0.0, d1 - 0.062, m, skip_back=False)
    fbox(dm, F, a0, a1, zb, zf - 0.010, 0.0, 0.008, m)
    _boards(dm, F, a0 + 0.008, a1 - 0.008, zf - 0.028, 0.008, d1 - 0.008, 0.105 if wood else 0.090, "IW_Bldg_F8Timber" if wood else GALV, zf - 0.006)
    X = _bays(a0 + 0.03, a1 - 0.03, 1.35)
    for i, x in enumerate(X):                                                                                                                                                                    # bracket: arm, strut, plate, bolts; joints rusty
        x, h, e = _bracket_at(mb, F, x, a0 + 0.03, a1 - 0.03, zf, zb); fbox(dm, F, x - 0.022, x + 0.022, zb - 0.052, zb - 0.007, 0.0, d1 - 0.012, m, skip_back=False); pipe4(dm, F.P(x, zf - h - 0.04, 0.016), F.P(x, zb - 0.045, depth * (e + 0.06)), 0.032, m)
        fbox(dm, F, x - 0.030, x + 0.030, zf - h - 0.12, zb - 0.052, 0.0, 0.007, m); fbox(dm, F, x - 0.034, x + 0.034, zf - h - 0.13, zf - h - 0.04, 0.0, 0.0095, rust); stain(F, x, zf - h - 0.13, 0.09, "bracket")
    for x in _bays(a0 + 0.02, a1 - 0.02, 0.46)[1:-1]:
        fbox(dm, F, x - 0.018, x + 0.018, zb, zf - 0.036, 0.008, d1 - 0.062, m, skip_back=False, extra_skip=[_UP])
    G = Fa(F.P(0.0, 0.0, d1 - 0.025), F.r, F.n, F.L); rail_iron(dm, G, a0 + 0.022, a1 - 0.022, zf - 0.004, zf + 1.02, m, form, rust)
    for (H, at), s in zip(_ends(F, a0 + 0.022, a1 - 0.022, d1 - 0.025), (0, 1)):
        x0, x1 = sorted((at(0.025), at(d1 - 0.025))); rail_iron(dm, H, x0, x1, zf - 0.006, zf + 1.018, m, form, rust, first=s == 0, last=s == 1)
    if house.random() < 0.45:
        _shelter(mb, dm, F, a0, a1, zf, depth, m, house.choice(("IW_Bldg_Polycarbonate", "IW_Bldg_F8Beige", "IW_Bldg_FabricBlue")), iron=True, wave=True)


def _box(mb, F, a0, a1, zf, depth, wall_mat, r, house):
    """Waist wall in the cladding of the house (F4F8 section 3, B). True when its poles hang low, behind the wall."""
    dm = dmb(mb); era = CTX.era or "h1"; wm = wall_mat or _wall_under(mb, F, (a0 + a1) / 2, zf + 0.3) or "IW_Bldg_ConcreteWhite"; cap = section_colour("IW_Bldg_AluFrame", "balcony cap"); L = a1 - a0; t = 0.13; zb = zf - 0.24; form = house.choice(("plain", "plain", "rail", "slots", "bars"))
    rh = 0.80 if form == "rail" else 1.10; zt = zf + rh; holes = []; c = (a0 + a1) / 2
    if form == "slots":
        n = 3 if L > 3.2 else 2; w = 0.10 if r.random() < 0.5 else 0.34; h = 0.42 if w < 0.2 else 0.11; holes = [(c + (i - (n - 1) / 2) * (w + 0.20) - w / 2, c + (i - (n - 1) / 2) * (w + 0.20) + w / 2, zf + 0.62 - h / 2, zf + 0.62 + h / 2) for i in range(n)]
    elif form == "bars":
        w = min(1.6, L * 0.42); x = r.choice((c, a0 + 0.32 + w / 2, a1 - 0.32 - w / 2)); holes = [(x - w / 2, x + w / 2, zf + 0.22, zf + 0.92)]
    G = Fa(F.P(0.0, 0.0, depth), F.r, F.n, F.L); _pierced(mb, G, a0, a1, zb, zt, t, wm, holes, ends=(False, False))
    for (H, at), s in zip(_ends(F, a0, a1, depth), (0, 1)):
        x0, x1 = 0.0, depth; mb.poly_n([H.P(x0, zb), H.P(x1, zb), H.P(x1, zt), H.P(x0, zt)], H.n, wm); y0, y1 = sorted((at(0.0), at(depth - t))); mb.poly_n([H.P(y0, zf, -t), H.P(y1, zf, -t), H.P(y1, zt, -t), H.P(y0, zt, -t)], mul(H.n, -1), wm)
    if wm in TRIM_WALLS:                                                                                                                                                                       # corner strips, as on the house
        for x0, x1 in ((a0 - 0.010, a0 + 0.055), (a1 - 0.055, a1 + 0.010)):
            fbox(dm, F, x0, x1, zb + 0.02, zt - 0.03, depth, depth + 0.010, wm)
    for H, at in _ends(F, a0, a1, depth):
        x0, x1 = sorted((at(0.0), at(depth + 0.012))); fbox(dm, H, x0, x1, zb - 0.006, zb + 0.028, 0.0, 0.012, cap)                                                                              # drip strip along the lower edge
    fbox(dm, F, a0, a1, zb - 0.006, zb + 0.028, depth, depth + 0.012, cap)
    zs = zb + 0.012; q = lambda x0, x1, u, w, z, mm: dm.poly_n([F.P(x0, z, u), F.P(x1, z, u), F.P(x1, z, w), F.P(x0, z, w)], _DOWN, mm); q(a0, a1, 0.0, depth, zs, "IW_Bldg_SteelDark")          # soffit boards behind a dark gap
    X = _bays(a0 + 0.02, a1 - 0.02, 1.82)
    for u, w in zip(X[:-1], X[1:]):
        q(u + 0.003, w - 0.003, 0.028, depth - 0.02, zs - 0.004, "IW_Bldg_Soffit")
    q(c - 0.30, c + 0.30, depth - 0.16, depth - 0.12, zs - 0.0075, "IW_Bldg_SteelDark")                                                                                                         # vent
    dm.poly_n([F.P(a0, zf, 0.0), F.P(a1, zf, 0.0), F.P(a1, zf, depth - t), F.P(a0, zf, depth - t)], _UP, "IW_Bldg_SteelGrey")
    _coping(dm, F, a0, a1, zt, depth, t, cap)
    if form == "rail":
        K = Fa(F.P(0.0, 0.0, depth - t / 2), F.r, F.n, F.L); z1 = zf + 1.14
        def low(H, x0, x1, ends):
            _bar(dm, H, x0, x1, z1 - 0.045, z1, 0.050, cap, 0.012)
            for x in _bays(x0 + 0.05, x1 - 0.05, 1.0): _post(dm, H, x, zt + 0.008, z1 - 0.045, 0.034, cap)
            _bar(dm, H, x0, x1, zt + 0.130, zt + 0.150, 0.020, cap, 0.004, caps=False)
        low(K, a0 + 0.04, a1 - 0.04, True)
        for H, at in _ends(F, a0 + t / 2, a1 - t / 2, depth - t / 2):
            low(H, *sorted((at(0.02), at(depth - t / 2 - 0.03))), False)
    for h in holes:
        K = Fa(F.P(0.0, 0.0, depth - 0.045), F.r, F.n, F.L)
        if form == "bars":
            for y0, y1 in ((h[2], h[2] + 0.035), (h[3] - 0.035, h[3])): fbox(dm, K, h[0], h[1], y0, y1, -0.018, 0.018, cap, skip_back=False)
            for x in (h[0], h[1] - 0.035): fbox(dm, K, x, x + 0.035, h[2] + 0.035, h[3] - 0.035, -0.018, 0.018, cap, skip_back=False)
            if house.random() < 0.55:
                n = max(2, int((h[1] - h[0] - 0.07) / 0.105))
                for k in range(1, n): x = h[0] + 0.035 + (h[1] - h[0] - 0.07) * k / n; fbox(dm, K, x - 0.010, x + 0.010, h[2] + 0.035, h[3] - 0.035, -0.010, 0.010, cap, skip_back=False, extra_skip=[_UP, _DOWN])
            else:
                n = max(2, int((h[3] - h[2] - 0.07) / 0.085))
                for k in range(n): y = h[2] + 0.045 + (h[3] - h[2] - 0.07) * k / n; fbox(dm, K, h[0] + 0.035, h[1] - 0.035, y, y + 0.058, -0.006, 0.006, cap, skip_back=False)
        elif h[1] - h[0] < 0.2:
            fbox(dm, K, (h[0] + h[1]) / 2 - 0.008, (h[0] + h[1]) / 2 + 0.008, h[2], h[3], -0.008, 0.008, cap, skip_back=False, extra_skip=[_UP, _DOWN])
    # drain: head box on the side face, pipe under the edge back to the wall and down; two overflow stubs in the front
    s = r.choice((-1, 1)); pm = house.choice(("IW_Bldg_PipeIvory", "IW_Bldg_PipeGrey", "IW_Bldg_PipeBrown" if cap in (BRONZE, BLACK) else "IW_Bldg_PipeIvory")); rr = 0.030
    for s in (s, -s):
        x = (a1 + 0.075) if s > 0 else (a0 - 0.075)
        if x < 0.05 or x > F.L - 0.05 or not is_free(mb, F, x - 0.04, x + 0.04, 0.5, zb + 0.10):
            continue
        dh = depth * 0.52; H = Fa(F.P(x, 0.0, dh), F.r, F.n, 1.0); fprofile(dm, H, -0.050, 0.050, [(-0.050, zf - 0.02), (-0.034, zf - 0.13), (0.034, zf - 0.13), (0.050, zf - 0.02), (0.050, zf + 0.03), (-0.050, zf + 0.03)], pm)
        fbox(dm, H, *sorted((-s * 0.050, -s * 0.075)), zf - 0.05, zf - 0.01, -0.03, 0.03, pm, skip_back=False)
        lay_pipe(dm, [F.P(x, zf - 0.13, dh), F.P(x, zb - 0.10, dh), F.P(x, zb - 0.30, 0.060), F.P(x, 0.10, 0.060), F.P(x, 0.045, 0.135)], rr, pm, 8, bend=0.035, caps=(False, True))
        z = 0.75
        while z < zb - 0.40:
            clip_on(dm, F, x, z, 0.060 + rr + 0.004, rr + 0.010, pm); z += 1.0
        hung(F).append((x - 0.06, x + 0.06, 0.0, zb)); break
    else:
        stain(F, a0 + 0.3, zb, 0.10, "overflow")
    for x in (a0 + 0.24, a1 - 0.24):
        disc(dm, G, x, zf + 0.035, 0.0, 0.030, 0.019, "IW_Bldg_PipeGrey", 8); dm.poly_n([G.P(x + 0.013 * math.cos(k * math.pi / 3), zf + 0.035 + 0.013 * math.sin(k * math.pi / 3), 0.0315) for k in range(6)], G.n, "IW_Bldg_SteelDark")
    if house.random() < 0.28:
        _shelter(mb, dm, F, a0, a1, zf, depth, cap, "IW_Bldg_Polycarbonate")
    return era in ("h10", "r1", "h1") and house.random() < 0.45


def _slab(mb, F, a0, a1, zf, depth, solid, wall_mat, units, r, house):
    """Concrete floor before flats (F4F8 section 3, D)."""
    dm = dmb(mb); era = CTX.era or "s50"; con = "IW_Bldg_Concrete"; t = 0.12; z0 = zf - 0.20; g = depth - 0.085; rh = 1.12; uw = (a1 - a0) / units
    fprofile(mb, F, a0, a1, [(0.0, z0 + 0.012), (depth - 0.008, z0 + 0.012), (depth, z0 + 0.020), (depth, zf - 0.010), (depth - 0.010, zf), (0.0, zf)], con)
    for d0, d1, z, m in ((0.0, g, z0, "IW_Bldg_Soffit"), (g + 0.022, depth, z0, con), (g, g + 0.022, z0 + 0.0075, "IW_Bldg_SteelDark")):                                                        # soffit and its drip groove
        if m != "IW_Bldg_SteelDark":
            dm.poly_n([F.P(a0, z, d0), F.P(a1, z, d0), F.P(a1, z, d1), F.P(a0, z, d1)], _DOWN, m)
            for d, s in ((d0, -1), (d1, 1)):
                if 0.0 < d: dm.poly_n([F.P(a0, z, d), F.P(a1, z, d), F.P(a1, z + 0.0075, d), F.P(a0, z + 0.0075, d)], mul(F.n, s), m)
        else:
            dm.poly_n([F.P(a0, z, d0), F.P(a1, z, d0), F.P(a1, z, d1), F.P(a0, z, d1)], _DOWN, m)
    G = Fa(F.P(0.0, 0.0, depth), F.r, F.n, F.L); cap = {"s40": SILVER, "s50": SILVER, "h1": BRONZE}.get(era, BLACK if house.random() < 0.5 else SILVER)
    if solid:
        holes = []
        if house.random() < 0.55:                                    # an opening with bars before each living room
            holes = [(a0 + uw * i + uw * 0.16, a0 + uw * i + uw * 0.60, zf + 0.16, zf + rh - 0.14) for i in range(units)]
        wm = wall_mat or con; _pierced(mb, G, a0, a1, zf, zf + rh, t, wm, holes, ends=(False, False))
        for H, at in _ends(F, a0, a1, depth):
            mb.poly_n([H.P(0, zf), H.P(depth, zf), H.P(depth, zf + rh), H.P(0, zf + rh)], H.n, wm); y0, y1 = sorted((at(0.0), at(depth - t))); mb.poly_n([H.P(y0, zf, -t), H.P(y1, zf, -t), H.P(y1, zf + rh, -t), H.P(y0, zf + rh, -t)], mul(H.n, -1), wm)
        _coping(dm, F, a0, a1, zf + rh, depth, t, cap)
        for h in holes:
            K = Fa(F.P(0.0, 0.0, depth - 0.05), F.r, F.n, F.L)
            for y in (h[2] + 0.03, h[3] - 0.06): fbox(dm, K, h[0], h[1], y, y + 0.03, -0.012, 0.012, cap, skip_back=False)
            n = max(2, int(round((h[1] - h[0]) / 0.125)))
            for k in range(1, n): x = h[0] + (h[1] - h[0]) * k / n; fbox(dm, K, x - 0.009, x + 0.009, h[2] + 0.06, h[3] - 0.06, -0.009, 0.009, cap, skip_back=False, extra_skip=[_UP, _DOWN])
    else:
        fbox(mb, F, a0, a1, zf, zf + 0.10, depth - 0.11, depth - 0.004, con, extra_skip=[_DOWN], skip_back=False); K = Fa(F.P(0.0, 0.0, depth - 0.055), F.r, F.n, F.L); fill = house.choice(("bars", "bars", "bars", "IW_Bldg_F8Frost")) if era not in ("h10", "r1") else house.choice(("bars", "IW_Bldg_F8Smoke", "IW_Bldg_F8Frost"))
        rail_alu(dm, K, a0 + 0.05, a1 - 0.05, zf + 0.10, zf + rh, cap, fill)
        for (H, at), s in zip(_ends(F, a0 + 0.05, a1 - 0.05, depth - 0.055), (0, 1)):
            x0, x1 = sorted((at(0.03), at(depth - 0.055))); rail_alu(dm, H, x0, x1, zf + 0.097, zf + rh - 0.003, cap, fill, first=s == 0, last=s == 1); y0, y1 = sorted((at(0.0), at(depth - 0.11))); fbox(mb, H, y0, y1, zf, zf + 0.10, -0.05, 0.046, con, extra_skip=[_DOWN], skip_back=False)
    # downpipe through the floors beside the boards between the flats, an elbow from the gutter of every floor; hatch to the floor below
    key = ("slab", round(a0, 1), round(F.o[0], 1), round(F.o[1], 1)); low = CTX.notes.get(key); CTX.notes[key] = zf; pm = "IW_Bldg_PipeGrey" if house.random() < 0.7 else "IW_Bldg_PipeIvory"; rr = 0.0415; pd = depth - t - 0.075
    for i in range(1, units, 2) if units > 1 else (0,):
        x = a0 + uw * i + 0.095
        if low is None:
            if CTX.bid == "b_mound_apartment80s" or not is_free(mb, F, x - 0.06, x + 0.06, 0.2, z0 - 0.45): stain(F, x, z0, 0.12, "drain"); continue                                     # a shop front below: the pipe ends in the slab
            lay_pipe(dm, [F.P(x, z0 + 0.02, pd), F.P(x, z0 - 0.10, pd), F.P(x, z0 - 0.42, 0.07), F.P(x, 0.0, 0.07)], rr, pm, 8, bend=0.05); hung(F).append((x - 0.07, x + 0.07, 0.0, z0)); z = 0.9
            while z < z0 - 0.6: clip_on(dm, F, x, z, 0.07 + rr + 0.004, rr + 0.012, pm); z += 1.3
        else:
            lay_pipe(dm, [F.P(x, z0 + 0.02, pd), F.P(x, low, pd)], rr, pm, 8)
            for z in (z0 - 0.24, low + 0.12): lay_pipe(dm, [F.P(x, z, pd), F.P(x, z + 0.07, pd)], rr + 0.007, pm, 8, caps=(True, True))
            lay_pipe(dm, [F.P(x + 0.24, z0 + 0.01, pd), F.P(x + 0.24, z0 - 0.09, pd), F.P(x, z0 - 0.17, pd)], 0.026, pm, 6, bend=0.03)
    if units > 1:
        i = own_rng("hatch").randrange(units); x = a0 + uw * i + uw * (0.62 if int(round(zf * 3)) % 2 else 0.36); w = 0.33; d0 = max(0.10, g - 0.74)
        for q0, q1, u, v, z, m in ((x - w - 0.03, x + w + 0.03, d0 - 0.03, d0 + 2 * w + 0.03, z0 - 0.008, STEEL), (x - w, x + w, d0, d0 + 2 * w, z0 - 0.012, "IW_Bldg_SteelGrey")): fbox(dm, F, q0, q1, z, z0 + 0.002, u, min(v, g - 0.01), m, skip_back=False, extra_skip=[_UP])


def _inset(mb, F, a0, a1, zf, depth, wall_mat, r, house):
    """Recess behind the front wall (F4F8 section 3, C): the wall of the house is its parapet, or bars stand in it. Returns the facade of its back wall, None = no room."""
    from .walls import wallq
    dm = dmb(mb); wm = _wall_under(mb, F, (a0 + a1) / 2, zf + 0.3) or wall_mat or "IW_Bldg_ConcreteWhite"; bars = house.random() < 0.45; top = wall_top(mb, F, (a0 + a1) / 2, zf + 0.5); lo = zf + (0.12 if bars else 1.08); t = 0.13
    if top is None:
        return None
    hi = next((h for h in (min(zf + 2.42, top - 0.12), zf + 2.20, zf + 2.06) if h <= top - 0.10 and cut(mb, F, a0, a1, lo, h)), None)
    if hi is None:
        return None
    F2 = Fa(F.P(0.0, 0.0, -depth), F.r, F.n, F.L); p, q = F2.P(a0, 0.0), F2.P(a1, 0.0); wallq(mb, (p[0], p[1]), (q[0], q[1]), zf, hi, wall_mat or wm)
    for x, n in ((a0, F.r), (a1, mul(F.r, -1))):
        mb.poly_n([F.P(x, zf, -t), F.P(x, zf, -depth), F.P(x, hi, -depth), F.P(x, hi, -t)], n, wall_mat or wm); mb.poly_n([F.P(x, lo, 0.0), F.P(x, lo, -t), F.P(x, hi, -t), F.P(x, hi, 0.0)], n, wm)
    mb.poly_n([F.P(a0, hi, 0.0), F.P(a1, hi, 0.0), F.P(a1, hi, -depth), F.P(a0, hi, -depth)], _DOWN, "IW_Bldg_Soffit"); mb.poly_n([F.P(a0, zf, -t), F.P(a1, zf, -t), F.P(a1, zf, -depth), F.P(a0, zf, -depth)], _UP, "IW_Bldg_SteelGrey")
    mb.poly_n([F.P(a0, zf, -t), F.P(a1, zf, -t), F.P(a1, lo, -t), F.P(a0, lo, -t)], mul(F.n, -1), wm); cap = section_colour("IW_Bldg_AluFrame", "balcony cap")
    fbox(dm, F, a0 - 0.02, a1 + 0.02, hi - 0.004, hi + 0.022, 0.0, 0.020, cap)
    if bars:
        mb.poly_n([F.P(a0, lo, 0.0), F.P(a1, lo, 0.0), F.P(a1, lo, -t), F.P(a0, lo, -t)], _UP, "IW_Bldg_SteelGrey"); rail_alu(dm, Fa(F.P(0.0, 0.0, -0.055), F.r, F.n, F.L), a0 + 0.023, a1 - 0.023, lo, zf + 1.12, cap, house.choice(("bars", "bars", "slats", "IW_Bldg_F8Frost")))
        fbox(dm, F, a0 - 0.01, a1 + 0.01, lo - 0.030, lo + 0.004, -0.02, 0.016, cap, skip_back=False)
    else:
        fprofile(dm, F, a0 + 0.001, a1 - 0.001, [(-t - 0.02, lo - 0.030), (-t - 0.02, lo + 0.006), (0.020, lo + 0.012), (0.024, lo + 0.004), (0.024, lo - 0.030)], cap)
    x = a0 + 0.35 if r.random() < 0.5 else a1 - 0.35; lay_pipe(dm, [F.P(x, zf + 0.03, -0.02), F.P(x, zf + 0.025, 0.075)], 0.020, "IW_Bldg_PipeGrey", 8, caps=(False, True)); stain(F, x, zf, 0.10, "drain")         # water spout
    return F2


def _gear(mb, dm, F, a0, a1, zf, zl, depth, poles, units, kind, low, house):
    """Holders and poles for the washing: arms on the wall beside the window, arms on the inner face of a waist wall (low), or V-shaped hangers under the floor above."""
    m = house.choice((STEEL, BRONZE, IVORY)); pm = house.choice((STEEL, STEEL, "IW_Bldg_F8Blue", BRONZE)); uw = (a1 - a0) / units; top = None
    if kind in ("inset", "slab"):                                     # what is over it: the soffit of the next floor (flats: as high as a storey) or of the recess
        top = zf + (2.30 if kind == "inset" else 2.40)
    for i in range(units):
        s0, s1 = a0 + uw * i + 0.22, a0 + uw * (i + 1) - 0.22; reach = min(0.55, max(poles) + 0.06)
        for x in (s0 + 0.10, s1 - 0.10):
            if low:
                d = depth - 0.13; fbox(dm, F, x - 0.022, x + 0.022, zl - 0.16, zl + 0.00, d - 0.012, d, m, skip_back=False); fbox(dm, F, x - 0.010, x + 0.010, zl - 0.052, zl - 0.018, poles[0] - 0.03, d - 0.012, m, skip_back=False)
                fbox(dm, F, x - 0.010, x + 0.010, zl - 0.052, zl + 0.012, poles[0] - 0.034, poles[0] - 0.026, m, skip_back=False)
            else:
                fbox(dm, F, x - 0.022, x + 0.022, zl - 0.115, zl + 0.045, 0.0, 0.012, m); fbox(dm, F, x - 0.011, x + 0.011, zl - 0.052, zl - 0.018, 0.012, max(poles) + 0.05, m, skip_back=False)
                pipe4(dm, F.P(x, zl - 0.110, 0.012), F.P(x, zl - 0.050, 0.20), 0.014, m)
                for d in poles:                                       # the pole lies in a fork
                    for e in (-0.026, 0.020): fbox(dm, F, x - 0.011, x + 0.011, zl - 0.018, zl + 0.012, d + e, d + e + 0.006, m, skip_back=False, extra_skip=[_DOWN])
        for k, d in enumerate(poles):
            lay_pipe(dm, [F.P(s0 - 0.06 + 0.05 * k, zl, d), F.P(s1 + 0.06 - 0.03 * k, zl, d)], 0.0155, pm, 6)                                                 # its caps close the ends
            for x in (s0 - 0.062 + 0.05 * k, s1 + 0.032 - 0.03 * k): lay_pipe(dm, [F.P(x, zl, d), F.P(x + 0.03, zl, d)], 0.0175, "IW_Bldg_SteelDark" if pm != STEEL else "IW_Bldg_F8Blue", 6, caps=(True, True))





def balcony_fill(mb, F, a0, a1, zf, depth, has_ac, units=1, rail=True, zl=None, poles=None):
    """Mid-August balcony: potted plants along the railing, laundry on the poles (some units), an AC unit where none stands yet, a BS dish clamped on the railing of a few
    south-west facing balconies; where nothing hangs, the empty hangers."""
    if not fill_on():
        return
    dm, v = dmb(mb), V()
    uw = (a1 - a0) / units
    zl = zl or zf + 1.55
    poles = poles or ((depth * 0.62,) if depth < 0.95 else (depth * 0.45, depth * 0.7))
    for i in range(units):
        s0, s1 = a0 + i * uw + 0.15, a0 + (i + 1) * uw - 0.15
        used = []
        if has_ac == "both":
            used += [(s0, s0 + 1.0), (s1 - 1.0, s1)]
        elif has_ac == "right":   # apartment units: the builder's AC stands at 0.8 of the unit (some units)
            used.append((s1 - 1.0, s1))
        elif v.random() < 0.45 and s1 - s0 > 1.6:
            aa = s0 + 0.55 if v.random() < 0.5 else s1 - 0.6
            acunit(mb, F, aa, zf + 0.02, d0=min(0.12, max(0.0, depth - 0.5)))
            FILL["ac_units"] += 1
            used.append((aa - 0.45, aa + 0.5))
        for _ in range(v.randrange(0, 4)):
            ap = s0 + 0.2 + v.random() * max(0.0, s1 - s0 - 0.4)
            if any(u0 - 0.2 < ap < u1 + 0.2 for u0, u1 in used):
                continue
            used.append((ap - 0.17, ap + 0.17))
            pot_plant(dm, F, ap, zf + 0.003, max(0.2, depth - 0.3), v)
        if v.random() < 0.4:
            d = poles[int(v.random() * len(poles))]; hang_laundry(dm, F, s0 + 0.25, s1 - 0.3, zl, d, v, clear=min(d - 0.03, depth - 0.09 - d))
        else:
            empty_line(dm, F, s0 + 0.25, s1 - 0.3, zl, poles[0], own_rng("line", round(s0, 2), round(zf, 1)))
        if rail and depth >= 0.8 and faces_sw(F) and v.random() < 0.22 and (CTX.fill or {}).get("dishes", True):
            bs_dish(dm, F, s1 - 0.35, zf + 1.10, depth - 0.03, v)
