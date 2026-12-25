"""balcony.py - balconies, railings and what people keep on them. Contracts: Design/AssetQuality/buildings/MODULES.md."""
import math

from .core import CTX, FILL, M, T, U, V, Z, bevel_slab, dmb, Fa, fbox, fill_on, mul, pipe4, slots, tube
from .fittings import acunit, bs_dish, faces_sw, hang_laundry, pot_plant

M("IW_Bldg_Rail", (0.85, 0.85, 0.85), T("Rail"), None, 0.4, 0.5, cutout=True)


def balcony(mb, F, a0, a1, zf, rng, depth=0.9, solid=False, wall_mat=None, laundry=True, ac=False, units=1, unit_ac=False, kind=None):
    """Balcony (R§2.4). U1: 0.20 slab with bevelled edges and a drip groove, FRP upstand, real bar railing at 1.1 m
    (posts every ~1.6 m, bars 18 mm at 0.11 m), laundry poles 32 mm on wall brackets at 1.55 m."""
    dm = dmb(mb)
    bevel_slab(mb, F, a0, a1, zf - 0.20, zf, 0.0, depth, "IW_Bldg_Concrete", bev=0.018)
    zg = zf - 0.203   # r3: drip groove strip 3 mm under the slab soffit (was 1 mm: z-fight)
    mb.poly_n([F.P(a0 + 0.03, zg, depth - 0.07), F.P(a1 - 0.03, zg, depth - 0.07),
               F.P(a1 - 0.03, zg, depth - 0.055), F.P(a0 + 0.03, zg, depth - 0.055)], (0, 0, -1), "IW_Bldg_SteelDark")
    rh = 1.1
    if solid:
        fbox(mb, F, a0, a1, zf, zf + rh - 0.06, depth - 0.12, depth, wall_mat, extra_skip=[(0, 0, -1)])
        for aa in (a0, a1 - 0.12):
            fbox(mb, F, aa, aa + 0.12, zf, zf + rh - 0.06, 0, depth - 0.12, wall_mat, extra_skip=[(0, 0, -1)])
        bevel_slab(dm, F, a0 - 0.02, a1 + 0.02, zf + rh - 0.06, zf + rh, depth - 0.15, depth + 0.02, "IW_Bldg_AluFrame", bev=0.01)
    else:
        rm = "IW_Bldg_SteelBrown" if U().random() < 0.35 else "IW_Bldg_AluFrame"
        fbox(mb, F, a0, a1, zf, zf + 0.06, depth - 0.08, depth, "IW_Bldg_Concrete", extra_skip=[(0, 0, -1)])   # FRP upstand
        railing(dm, F, a0 + 0.025, a1 - 0.025, zf + 0.06, zf + rh, depth - 0.03, rm)   # r3: end posts 5 mm inside the upstand ends
        for aa, sgn in ((a0 + 0.025, 1), (a1 - 0.025, -1)):   # side returns back to the wall
            Fs_ = Fa(F.P(aa, 0.0, depth - 0.03), mul(F.n, -1), mul(F.r, -sgn), depth)
            railing(dm, Fs_, 0.0, depth - 0.05, zf + 0.057, zf + rh - 0.003, 0.0, rm, posts=False)   # r3: 3 mm lower than the front
    if laundry:
        zl = zf + 1.55
        for aa in (a0 + 0.3, a1 - 0.33):   # wall brackets (monohoshi kanagu)
            fbox(dm, F, aa, aa + 0.03, zl + 0.2, zl + 0.24, 0, depth * 0.7, "IW_Bldg_AluFrame")
            pipe4(dm, F.P(aa + 0.015, zl + 0.2, depth * 0.7), F.P(aa + 0.015, zl - 0.02, depth * 0.7), 0.02, "IW_Bldg_AluFrame")
        for dd in ((depth * 0.62,) if depth < 0.95 else (depth * 0.45, depth * 0.7)):
            tube(dm, [F.P(a0 + 0.22, zl, dd), F.P(a1 - 0.22, zl, dd)], 0.016, "IW_Bldg_AluFrame", sides=6, caps=True)
    if ac:
        aa = a0 + 0.6 if rng.random() < 0.5 else a1 - 0.6
        acunit(mb, F, aa, zf + 0.02, d0=0.12)
    if laundry:
        balcony_fill(mb, F, a0, a1, zf, depth, "both" if ac else ("right" if unit_ac else False), units=units)   # U2 fill


def railing(mb, F, a0, a1, z0, z1, d, mat, posts=True, pitch=0.11):
    """Bar railing on facade F at distance d: top rail 50 x 40, bottom rail, posts every ~1.6 m, bars 18 mm (R§2.4)."""
    fbox(mb, F, a0, a1, z1 - 0.04, z1, d - 0.025, d + 0.025, mat, skip_back=False)
    fbox(mb, F, a0, a1, z0, z0 + 0.03, d - 0.015, d + 0.015, mat, skip_back=False)
    L = a1 - a0
    if posts:
        npst = max(1, int(math.ceil(L / 1.6)))
        for i in range(npst + 1):
            x = a0 + L * i / npst
            fbox(mb, F, x - 0.02, x + 0.02, z0 - 0.06, z1 - 0.04, d - 0.02, d + 0.02, mat, skip_back=False, extra_skip=[Z])
    for aa in slots(L, 0.04, pitch):
        x = a0 + aa
        fbox(mb, F, x - 0.009, x + 0.009, z0 + 0.03, z1 - 0.04, d - 0.009, d + 0.009, mat, skip_back=False,
             extra_skip=[Z, (0, 0, -1)])


def balcony_fill(mb, F, a0, a1, zf, depth, has_ac, units=1, rail=True):
    """Mid-August balcony: potted plants along the railing, laundry on the poles (some units), an AC unit where none stands yet,
    a sudare hung in front of a unit now and then, a BS dish clamped on the railing of a few south-west facing balconies."""
    if not fill_on():
        return
    dm, v = dmb(mb), V()
    uw = (a1 - a0) / units
    zl = zf + 1.55
    poles = (depth * 0.62,) if depth < 0.95 else (depth * 0.45, depth * 0.7)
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
            hang_laundry(dm, F, s0 + 0.25, s1 - 0.3, zl, poles[int(v.random() * len(poles))], v)
        if rail and depth >= 0.8 and faces_sw(F) and v.random() < 0.22 and (CTX.fill or {}).get("dishes", True):
            bs_dish(dm, F, s1 - 0.35, zf + 1.10, depth - 0.03, v)
