"""fittings.py - things that hang on or stand at a house: air conditioners and their lines, meters, gas, water and power lines, vent hoods, stacks, taps, lamps, plant
pots, laundry, dishes, aerials, water heaters. Contracts: Design/AssetQuality/buildings/MODULES.md; sizes and the way the lines run: research/F4_F8_openings_fittings.md
sections 4.1 and 4.2 (F4F8 below).

Rule of this file: nothing ends in the air. A pipe comes out of the ground, a wall, a device or the eave and goes into one of them. The single calls bring their own
lines; services() hangs what the rooms behind one wall need. The bodies of cooler, heater and meters are kept as they were: thread C builds new ones for these places.
"""
import json
import math
import os
import random

from .core import (CTX, FILL, M, MATERIALS, REPO, T, V, Z, Fa, add, bevel_slab, cross, dmb, dot, fbox, fill_on, frect, mul, norm, own_rng, pipe4, props_on, sub, to_local, tube,
                   world_to_local_dir)
from .walls import free_spot, holes_on, wall_covers

# U2 fill pass (Tools/world/fill/PLAN.md "buildings"): backs, balconies, summer facade fill, porch lamps, type J; mid-to-light albedo
M("IW_Bldg_PorchLamp", (0.92, 0.90, 0.84), None, None, 0.5, emission=(0.95, 0.72, 0.42), night=True,
  note="entrance / porch / gate / back-door lamp (門灯), lit only in the night scene (night_only_emission)")
M("IW_Bldg_LampFrost", (0.90, 0.89, 0.84), None, None, 0.5, note="gate lamp globe (unlit)", finish="plastic")
M("IW_Bldg_PotTerracotta", (0.66, 0.43, 0.30), None, None, 0.2, note="plant pot, terracotta", finish="ceramic")
M("IW_Bldg_PotWhite", (0.80, 0.79, 0.76), None, None, 0.3, note="plant pot / planter, white plastic", finish="plastic")
M("IW_Bldg_PlantLeaf", (0.40, 0.55, 0.28), None, None, 0.15, note="potted plant foliage (low-poly blob)", finish="leaf")
M("IW_Bldg_PlantLeafDark", (0.30, 0.44, 0.24), None, None, 0.15, finish="leaf")
# laundry. Cloth* hangs at any hour (the small life code finds it by its material and lets it swing); ClothDay* is taken in before the evening
# (IwWorldBuilder.SmallLife.cs hides it in the evening and night scenes: F4F8 section 3, 8 of 10 households)
CLOTHS = {"White": (0.79, 0.79, 0.77), "Navy": (0.12, 0.14, 0.21), "Grey": (0.50, 0.51, 0.52), "Blue": (0.52, 0.62, 0.72), "Red": (0.47, 0.13, 0.12), "Cream": (0.80, 0.73, 0.58)}
M("IW_Bldg_ClothPink", (0.86, 0.70, 0.72), None, None, 0.05)
M("IW_Bldg_ClothYellow", (0.92, 0.86, 0.60), None, None, 0.05)
for q, c_ in CLOTHS.items():
    M("IW_Bldg_Cloth" + q, c_, None, None, 0.05, note="laundry")
    M("IW_Bldg_ClothDay" + q, c_, None, None, 0.05, note="laundry that is taken in before the evening")
# colours for cloth that does not hang on a line (umbrellas, petals, the far backdrop): part of IW_Bldg_Parts
for q, c_ in (("White", (0.82, 0.82, 0.80)), ("Blue", (0.62, 0.72, 0.84)), ("Pink", (0.86, 0.70, 0.72)), ("Yellow", (0.92, 0.86, 0.60)), ("Grey", (0.66, 0.67, 0.68))):
    M("IW_Bldg_Fabric" + q, c_, None, None, 0.05, finish="cloth")
M("IW_Bldg_DishWhite", (0.80, 0.80, 0.78), None, None, 0.4, note="BS satellite dish", finish="steel_paint")
M("IW_Bldg_ACBody", (0.85, 0.84, 0.80), None, None, 0.3, finish="steel_paint")
M("IW_Bldg_ACFront", (1, 1, 1), T("ACUnit"), None, 0.3)
# F8 (asset quality, 2026-12-25): what the lines and fittings are made of
M("IW_Bldg_F8Stainless", (0.66, 0.67, 0.67), None, None, 0.55, 0.6, note="vent hoods, post boxes, taps", finish="alu")
M("IW_Bldg_F8Galv", (0.57, 0.58, 0.57), None, None, 0.30, 0.4, note="sheet metal hoods, brackets, supports", finish="galvanised")
M("IW_Bldg_F8Conduit", (0.76, 0.71, 0.60), None, None, 0.30, note="conduits and gas pipes, cream", finish="plastic")
M("IW_Bldg_F8Tape", (0.74, 0.69, 0.58), None, None, 0.10, note="cooler lines wrapped in tape", finish="cloth")
M("IW_Bldg_F8Foam", (0.62, 0.62, 0.60), None, None, 0.08, note="foam round hot water pipes", finish="rubber")
M("IW_Bldg_F8Cable", (0.035, 0.035, 0.038), None, None, 0.25, note="power and aerial cables", finish="rubber")
M("IW_Bldg_F8CableGrey", (0.42, 0.42, 0.41), None, None, 0.20, note="telephone cable, earth wire", finish="rubber")
M("IW_Bldg_F8White", (0.85, 0.85, 0.83), None, None, 0.35, note="white plastic: covers, boxes, wind-up reels", finish="plastic")
M("IW_Bldg_F8Beige", (0.70, 0.66, 0.57), None, None, 0.30, note="yellowed plastic boxes", finish="plastic")
M("IW_Bldg_F8Hose", (0.13, 0.36, 0.24), None, None, 0.35, note="garden hose, green", finish="rubber")
M("IW_Bldg_F8Blue", (0.20, 0.33, 0.50), None, None, 0.35, note="blue plastic: buckets, pots, hose", finish="plastic")
M("IW_Bldg_F8Concrete", (0.56, 0.55, 0.52), None, None, 0.08, note="small concrete slabs, blocks and traps", finish="concrete")
M("IW_Bldg_F8Rust", (0.27, 0.17, 0.12), None, None, 0.08, note="rusty iron", finish="rust")

CREAM, CABLE, GALV, STEEL = "IW_Bldg_F8Conduit", "IW_Bldg_F8Cable", "IW_Bldg_F8Galv", "IW_Bldg_F8Stainless"
OLD = ("s40", "s50")            # periods whose services lie bare on the wall


# =============================================================================================== lines on a wall
def lay_pipe(mb, pts, r, mat, sides=6, bend=0.0, caps=(False, False)):
    """Pipe along a polyline with mitred joints (one closed skin, no overlapping ends as in core.tube). bend = length cut off each corner, so that an elbow has two
    knees. 2 x sides triangles per piece."""
    k = sides; high = min(p[2] for p in pts) > 2.9          # P12: as many sides as one can tell from the nearest place of an eye, 2 m (from 2.9 m up: 3 m); shaded round either way
    sides = min(sides, 3 if r < 0.0036 else 4 if r < (0.010 if high else 0.0065) else 6 if high or r < 0.012 else 8)
    if sides < min(k, 5):
        r *= 1.18                                            # as wide as the round one on average
    if bend:
        q = [pts[0]]
        for a, b, c in zip(pts[:-2], pts[1:-1], pts[2:]):
            u, w = sub(a, b), sub(c, b); lu, lw = math.sqrt(dot(u, u)), math.sqrt(dot(w, w))
            if lu < 1e-6 or lw < 1e-6 or dot(u, w) / (lu * lw) < -0.97:
                q.append(b); continue
            q += [add(b, mul(u, min(bend, lu * 0.45) / lu)), add(b, mul(w, min(bend, lw * 0.45) / lw))]
        pts = q + [pts[-1]]
    pts = [p for i, p in enumerate(pts) if i == 0 or dot(sub(p, pts[i - 1]), sub(p, pts[i - 1])) > 1e-10]
    dirs = [norm(sub(b, a)) for a, b in zip(pts[:-1], pts[1:])]
    if not dirs:
        return
    e1 = norm(cross(dirs[0], Z if abs(dirs[0][2]) < 0.9 else (1.0, 0.0, 0.0))); e2 = cross(e1, dirs[0])
    ring = [add(pts[0], add(mul(e1, r * math.cos(2 * math.pi * (k + 0.5) / sides)), mul(e2, r * math.sin(2 * math.pi * (k + 0.5) / sides)))) for k in range(sides)]
    if caps[0]:
        mb.poly_n(ring, mul(dirs[0], -1), mat)
    for i, d in enumerate(dirs):
        m = d if i + 1 == len(dirs) else norm(add(d, dirs[i + 1])); p = pts[i + 1]; k0 = dot(d, m)
        if k0 < 0.25:
            m, k0 = d, 1.0
        nxt = [add(q, mul(d, dot(sub(p, q), m) / k0)) for q in ring]
        for k in range(sides):
            j = (k + 1) % sides; mb.poly([nxt[k], nxt[j], ring[j], ring[k]], mat)          # the ring runs clockwise about its direction: this side out, also where two bends meet
        ring = nxt
    if caps[1]:
        mb.poly_n(ring, dirs[-1], mat)


def collar(mb, p, q, r, mat, sides=6):
    """Socket, nut or valve body on a pipe: a short thicker piece from p to q, closed at both ends."""
    lay_pipe(mb, [p, q], r, mat, sides, caps=(True, True))


def lay_cable(mb, pts, r=0.006, mat=CABLE, sag=0.0, steps=4):
    """Thin cable (three sides); sag = how far each piece hangs through."""
    if sag:
        q = [pts[0]]
        for a, b in zip(pts[:-1], pts[1:]):
            q += [add(add(a, mul(sub(b, a), t / steps)), (0, 0, -4 * sag * (t / steps) * (1 - t / steps))) for t in range(1, steps + 1)]
        pts = q
    lay_pipe(mb, pts, r, mat, 3)


def clip_on(mb, F, a, z, d, w, mat, flat=True):
    """Pipe clip: a strap over the pipe (flat = for an upright pipe)."""
    if flat:
        fbox(mb, F, a - w, a + w, z - 0.010, z + 0.010, 0.0, d, mat)
    else:
        fbox(mb, F, a - 0.010, a + 0.010, z - w, z + w, 0.0, d, mat)


# ----------------------------------------------------------------------------------------------- what hangs on a wall already
def _key(F):
    return (round(F.P(0, 0)[0], 2), round(F.P(0, 0)[1], 2), round(F.n[0], 2), round(F.n[1], 2))


def hung(F):
    """Boxes (a0, a1, z0, z1) of everything this module has fixed to facade F of this building so far; append to it what you hang up yourself."""
    return CTX.notes.setdefault("hung", {}).setdefault(_key(F), [])


def is_free(mb, F, a0, a1, z0, z1, gap=0.02, more=()):
    """No opening and nothing of this module in the box, and the box lies on the wall."""
    if a0 < 0.03 or a1 > F.L - 0.03:
        return False
    return not any(h[0] < a1 + gap and h[1] > a0 - gap and h[2] < z1 + gap and h[3] > z0 - gap for h in (*holes_on(mb, F), *hung(F), *more))


def upright(mb, F, cands, w, z0, z1, gap=0.02, more=()):
    """First a of cands where a pipe of width w fits from z0 to z1, or None."""
    return next((a for a in cands if is_free(mb, F, a - w / 2, a + w / 2, z0, z1, gap, more)), None)


def near_row(a, step=0.12, n=14):
    """a, then places further and further to both sides of it."""
    return [a] + [a + s * step * k for k in range(1, n + 1) for s in (1, -1)]


def wall_pieces(mb):
    """The pending walls of mb as [(facade, z0, z1)]."""
    out = []
    for w in CTX.walls or []:
        if w.mb is mb and w.L > 0.3:
            out.append((Fa((w.a[0], w.a[1], 0.0), w.d, (w.d[1], -w.d[0], 0.0), w.L), w.z0, w.z1))
    return out


def wall_top(mb, F, a, z=1.0):
    """Upper edge of the wall that stands over (a, z) on facade F, storeys on top of each other counted as one; None = no pending wall known."""
    p = F.P(a, 0.0); top = None
    rows = sorted((z0, z1) for G, z0, z1 in wall_pieces(mb)
                  if dot(G.r, F.r) > 0.999 and abs(dot(sub(p, G.o), G.n)) < 0.05 and -0.01 < dot(sub(p, G.o), G.r) < G.L + 0.01)
    for z0, z1 in rows:
        if z0 <= (z if top is None else top + 0.35) and z1 > (top or 0.0):
            top = z1
    return top


def stain(F, a, z, w, what):
    """Remembers a place where water, grease or rust runs down the wall, for the marks: what = hood, grease, drain, bracket, overflow."""
    CTX.notes.setdefault("stains", []).append((F, a, z, w, what))


# =============================================================================================== air conditioner and its line
def _duct(mb, F, a, z0, z1, w=0.076, d=0.063, mat="IW_Bldg_PipeIvory", joints=2.0):
    """Cover of a cooler line (化粧カバー, F4F8 4.1: 76 x 63), upright on the wall: front, two chamfers, two sides, a joint every two metres."""
    c = 0.012; h = w / 2; prof = [(-h, 0.0), (-h, d - c), (-h + c, d), (h - c, d), (h, d - c), (h, 0.0)]
    for (x0, y0), (x1, y1) in zip(prof[:-1], prof[1:]):
        mb.poly_n([F.P(a + x0, z0, y0), F.P(a + x1, z0, y1), F.P(a + x1, z1, y1), F.P(a + x0, z1, y0)], norm(add(mul(F.r, y0 - y1), mul(F.n, x1 - x0))), mat)
    z = z1 - joints
    while z > z0 + 0.4:
        fbox(mb, F, a - h - 0.003, a + h + 0.003, z - 0.030, z + 0.030, 0.0, d + 0.003, mat)
        z -= joints
    mb.poly_n([F.P(a + x, z0, y) for x, y in prof], (0, 0, -1), "IW_Bldg_SteelDark")


def _wall_cap(mb, F, a, z, mat, w=0.100, h=0.150, d=0.072):
    """Cap where a cooler line comes out of the wall: a box whose top falls to the front. z = its lower edge."""
    p = [(0.0, z), (d, z), (d, z + h * 0.55), (d * 0.45, z + h), (0.0, z + h)]
    for (d0, z0), (d1, z1) in zip(p[1:-1], p[2:]):
        mb.poly_n([F.P(a - w / 2, z0, d0), F.P(a + w / 2, z0, d0), F.P(a + w / 2, z1, d1), F.P(a - w / 2, z1, d1)], norm(add(mul(F.n, z1 - z0), (0, 0, d0 - d1))), mat)
    for s in (-1, 1):
        mb.poly_n([F.P(a + s * w / 2, zz, dd) for dd, zz in p], mul(F.r, s), mat)
    mb.poly_n([F.P(a - w / 2, z, 0), F.P(a + w / 2, z, 0), F.P(a + w / 2, z, d), F.P(a - w / 2, z, d)], (0, 0, -1), "IW_Bldg_SteelDark")


def cooler_line(mb, F, a, z, xs, d0, ad, zc, taped, mat="IW_Bldg_PipeIvory"):
    """From the hole in the wall at (ad, zc) down to the valves of an outdoor unit that stands at z with its valve side at xs: a plastic cover that ends 0.4 m over the
    ground, or on older houses the bundle wrapped in tape, on clips and never quite straight; then the bare pipes; and the drain hose that ends open on the ground."""
    dm, r = dmb(mb), own_rng("cooler", round(ad, 2), round(z, 2)); s = 1 if xs > a else -1; low = z + (0.34 if z < 1.0 else 0.20)
    if taped:
        q = [F.P(ad, zc, 0.0), F.P(ad, zc, 0.050)]; n = max(1, int((zc - low) / 1.1))
        for k in range(1, n + 1):
            zz = zc + (low - zc) * k / n
            q.append(F.P(ad + r.uniform(-0.016, 0.016) * (k < n), zz, 0.046 + r.uniform(0.0, 0.014)))
            if zz < zc - 0.25 and k < n:
                clip_on(dm, F, ad, zz + 0.10, 0.082, 0.042, GALV)
        q += [F.P((ad + xs) / 2 + s * 0.02, z + 0.17, d0 * 0.4 + 0.075), F.P(xs + s * 0.01, z + 0.14, d0 + 0.13)]
        lay_pipe(dm, q, 0.032, "IW_Bldg_F8Tape", 6)
        bevel_slab(dm, F, ad - 0.055, ad + 0.055, zc - 0.055, zc + 0.055, 0.0, 0.018, "IW_Bldg_F8Beige", bev=0.006)                      # putty and rosette round the hole
    else:
        _wall_cap(dm, F, ad, zc - 0.05, mat); _duct(dm, F, ad, low, zc - 0.05, mat=mat)
        fbox(dm, F, ad - 0.041, ad + 0.041, low - 0.004, low + 0.05, 0.0, 0.067, mat, extra_skip=[Z])                                     # end piece
        for k, (rr, m) in enumerate(((0.017, "IW_Bldg_F8Foam"), (0.012, "IW_Bldg_F8Foam"))):
            lay_pipe(dm, [F.P(ad + (0.018 - 0.034 * k), low + 0.02, 0.032), F.P(ad + (0.018 - 0.034 * k), z + 0.24 - 0.06 * k, 0.040), F.P(xs + s * 0.01, z + 0.17 - 0.075 * k, d0 + 0.13)],
                     rr, m, 5, bend=0.05)
    zg = max(0.004, z - 0.10) if z < 1.0 else z + 0.004                                                                                  # drain hose, open end on the ground
    x1 = ad + s * r.uniform(0.02, 0.10); out = r.uniform(0.10, 0.22)
    lay_pipe(dm, [F.P(ad - 0.020 * s, low + 0.02, 0.030), F.P(ad - 0.010 * s, zg + 0.06, 0.045), F.P(x1, zg + 0.012, 0.045 + out * 0.5), F.P(x1 + s * 0.02, zg + 0.010, 0.045 + out)], 0.0085,
             "IW_Bldg_PipeIvory", 5, caps=(False, True))
    stain(F, x1, 0.0, 0.3, "drain")


def acunit(mb, F, a, z, d0=0.0, bracket=False):
    """AC outdoor unit 0.675 x 0.539 x 0.240 (R§2.6): fan opening as a real cavity (d 0.40) with grille bars on the left 2/3,
    valve cover on the right side, its line up the wall to a wall cap (F8: cooler_line), feet or wall brackets."""
    dm = dmb(mb)
    hw, H, D = 0.3375, 0.539, 0.24
    body = "IW_Bldg_ACBody"
    x0, x1 = a - hw, a + hw
    fd = d0 + D
    # body without its front
    fbox(dm, F, x0, x1, z, z + H, d0, fd, body, skip_back=(d0 == 0.0), extra_skip=[F.n])
    # front with a round fan opening: square ring around a 16-gon, then the rest of the front
    cx, cz, r, s = a - 0.07, z + H / 2, 0.20, 0.235
    nseg = 16   # vertices at every 45 deg reach the square's corners
    for i in range(nseg):
        t0, t1 = 2 * math.pi * i / nseg, 2 * math.pi * (i + 1) / nseg

        def sq(t):
            c, sn = math.cos(t), math.sin(t)
            k = s / max(abs(c), abs(sn))
            return (cx + c * k, cz + sn * k)
        c0 = (cx + r * math.cos(t0), cz + r * math.sin(t0)); c1 = (cx + r * math.cos(t1), cz + r * math.sin(t1))
        s0, s1 = sq(t0), sq(t1)
        dm.poly_n([F.P(c0[0], c0[1], fd), F.P(c1[0], c1[1], fd), F.P(s1[0], s1[1], fd), F.P(s0[0], s0[1], fd)], F.n, body)
        # cavity wall (dark) 0.04 deep
        dm.poly_n([F.P(c0[0], c0[1], fd), F.P(c1[0], c1[1], fd), F.P(c1[0], c1[1], fd - 0.045), F.P(c0[0], c0[1], fd - 0.045)],
                  norm(add(mul(F.r, -(math.cos(t0) + math.cos(t1))), (0, 0, -(math.sin(t0) + math.sin(t1))))),
                  "IW_Bldg_SteelDark")
    dm.poly_n([F.P(cx + r * math.cos(2 * math.pi * i / nseg), cz + r * math.sin(2 * math.pi * i / nseg), fd - 0.045) for i in range(nseg)],
              F.n, "IW_Bldg_SteelDark")
    for (b0, b1, c0, c1) in ((x0, cx - s, z, z + H), (cx + s, x1, z, z + H), (cx - s, cx + s, z, cz - s), (cx - s, cx + s, cz + s, z + H)):
        if b1 - b0 > 1e-4 and c1 - c0 > 1e-4:
            frect(dm, F, b0, b1, c0, c1, fd, body)
    for k in range(-3, 4):   # grille bars across the opening
        zz = cz + k * 0.055
        fbox(dm, F, cx - s + 0.02, cx + s - 0.02, zz - 0.004, zz + 0.004, fd, fd + 0.008, "IW_Bldg_PipeGrey", skip_back=False)
    fbox(dm, F, cx - 0.004, cx + 0.004, cz - s + 0.02, cz + s - 0.02, fd + 0.008, fd + 0.014, "IW_Bldg_PipeGrey", skip_back=False)
    for k in range(6):   # louvre slots on the right third
        zz = z + 0.12 + k * 0.05
        frect(dm, F, cx + s + 0.03, x1 - 0.03, zz, zz + 0.012, fd + 0.002, "IW_Bldg_SteelDark")
    fbox(dm, F, x1, x1 + 0.06, z + 0.04, z + 0.22, d0 + 0.05, d0 + 0.2, body, skip_back=False)       # valve cover on the right side
    # the line: out of the wall 2.1-2.4 m over the floor of its room; a unit on the ground may also serve the floor above (one of three)
    q = own_rng("cooler line", round(a, 2), round(z, 2)); hung(F).append((x0, x1 + 0.06, max(0.0, z - 0.5 if bracket else z), z + H)); top = wall_top(mb, F, a, z) or z + 2.6
    zc = z + q.uniform(2.15, 2.35) if z < 1.0 else z + max(0.95, 2.0 - z % 0.2)
    zc = min(zc, top - 0.22); places = [x1 + 0.10, x0 - 0.10, x1 + 0.22, x0 - 0.22, x1 + 0.36, x0 - 0.36]; ad = None
    if z < 1.0:                                   # not behind a water heater or another thing of the layout that stands against the wall
        places = [x for x in places if not props_on(F, x - 0.13, x + 0.13, 0.22)] or places
    if z < 1.0 and top > 4.9 and q.random() < 0.34:
        hi = top - q.uniform(0.45, 0.60); ad = upright(mb, F, places, 0.09, z + 0.3, hi + 0.12); zc = hi if ad is not None else zc
    if ad is None:
        ad = upright(mb, F, places, 0.09, z + 0.3, zc + 0.12)
    while ad is None and zc > z + H + 0.35:       # a window sits over the unit: the hole is under its sill
        zc -= 0.15; ad = upright(mb, F, places, 0.09, z + 0.3, zc + 0.12)
    if ad is None:
        ad, zc = x1 + 0.10, z + H + 0.18
    taped = q.random() < {"s40": 0.70, "s50": 0.55, "h1": 0.30, "h10": 0.08}.get(CTX.era, 0.0)
    cooler_line(mb, F, a, z, x1 + 0.06 if ad > a else x0, d0, ad, zc, taped, "IW_Bldg_PipeBrown" if CTX.era in ("h10", "r1") and q.random() < 0.3 else "IW_Bldg_PipeIvory")
    hung(F).append((ad - 0.06, ad + 0.06, 0.0 if z < 1.0 else z, zc + 0.12))
    if bracket:       # wall rack: two arms with a strut each, a rail along the wall, rust runs from its bolts
        for aa in (a - 0.25, a + 0.22):
            fbox(dm, F, aa, aa + 0.03, z - 0.05, z, 0, d0 + D + 0.04, GALV)
            pipe4(dm, F.P(aa + 0.015, z - 0.45, 0.0), F.P(aa + 0.015, z - 0.03, d0 + D), 0.025, GALV)
            fbox(dm, F, aa - 0.002, aa + 0.032, z - 0.50, z + 0.02, 0.0, 0.008, GALV)
            stain(F, aa + 0.015, z - 0.50, 0.12, "bracket")
    elif z < 0.3:
        for aa in (a - 0.26, a + 0.2):   # plastic feet blocks
            fbox(dm, F, aa, aa + 0.08, 0.0, z, d0 + 0.01, fd - 0.01, "IW_Bldg_SteelDark")


# =============================================================================================== gas, water, power
def cock(dm, F, a, z, d, r, mat):
    """Valve body on an upright pipe with its lever."""
    collar(dm, F.P(a, z - 0.030, d), F.P(a, z + 0.030, d), r * 1.5, mat); fbox(dm, F, a - 0.006, a + 0.055, z - 0.006, z + 0.006, d + r * 1.4, d + r * 1.4 + 0.012, mat, skip_back=False)


def wall_gas(mb, F, a, z, c, z_to, mat=CREAM):
    """Gas pipe that leaves (a, z) downwards, runs along the wall over the ground and goes into the wall at the height z_to beside c (the kitchen or the heater)."""
    dm = dmb(mb); lo = 0.30; d = 0.038
    lay_pipe(dm, [F.P(a, z, d), F.P(a, lo, d), F.P(c, lo, d), F.P(c, z_to, d), F.P(c, z_to, 0.0)], 0.0125, mat, 6, bend=0.030)
    n = int(abs(c - a) / 0.9)
    for k in range(n):
        clip_on(dm, F, a + (c - a) * (k + 0.5) / n, lo, 0.053, 0.020, GALV, flat=False)
    collar(dm, F.P(c, z_to, 0.0), F.P(c, z_to, 0.012), 0.026, "IW_Bldg_F8Beige", 8)


def openings(mb, F):
    """The openings of a wall and what lies behind them: [(a0, a1, z0, z1, kind)], kind = door, wet (bath, toilet, stairs), kitchen, room, floor (down to the floor)."""
    out = []
    for h in holes_on(mb, F):
        w, t = h[1] - h[0], h[3] - h[2]
        if t > 1.7:
            k = "door" if w < 1.25 else "floor"
        elif w < 0.98 and t < 1.05:
            k = "wet"
        elif w < 1.75 and t < 0.92:
            k = "kitchen"
        else:
            k = "room"
        out.append((*h, k))
    return sorted(out)


def gas_meter(mb, F, a):
    """Gas water heater 24-go 0.35 x 0.53 x 0.17 at 0.62-1.15 m and gas meter 0.22 x 0.25 x 0.15 at 0.62-0.87 m beside it (R§2.6), and all their pipes (F8, F4F8 4.2): the
    gas comes out of the ground through a cock and over a bend into the top of the meter, over a second bend down again and along the wall to the heater and to
    the kitchen; two foam-lagged water pipes, the cold one with its tap, go into the ground."""
    dm = dmb(mb); r = own_rng("gas", round(a, 2)); era = CTX.era
    hz0, hz1 = 0.62, 1.15
    bevel_slab(dm, F, a - 0.175, a + 0.175, hz0, hz1, 0.0, 0.17, "IW_Bldg_ACBody", bev=0.012)
    frect(dm, F, a - 0.12, a + 0.12, hz1 - 0.08, hz1 - 0.04, 0.174, "IW_Bldg_SteelDark")          # exhaust grille (r3: 4 mm proud)
    frect(dm, F, a - 0.05, a + 0.05, hz0 + 0.16, hz0 + 0.22, 0.174, "IW_Bldg_SteelGrey")           # badge-less panel
    covered = r.random() < {"s40": 0.1, "s50": 0.35}.get(era, 0.7)
    if covered:
        fbox(dm, F, a - 0.15, a + 0.15, 0.22, hz0, 0.0, 0.11, "IW_Bldg_ACBody", extra_skip=[Z])                        # pipe cover
    for k, (dx, m, rr) in enumerate(((-0.11, "IW_Bldg_F8Foam", 0.021), (-0.045, "IW_Bldg_F8Foam", 0.021), (0.02, "IW_Bldg_PipeGrey", 0.012))):
        t = 0.0 if covered else r.uniform(-0.012, 0.012)
        lay_pipe(dm, [F.P(a + dx, 0.24 if covered else hz0, 0.06), F.P(a + dx + t, 0.12, 0.06 + 0.01 * k), F.P(a + dx, -0.02, 0.06)], rr, m, 6)
    # meter: hung by its two connections, 130 mm apart, on top
    am = a + 0.48; c0, c1, zt = am - 0.065, am + 0.065, 0.87
    body = "IW_Bldg_F8White" if r.random() < 0.6 else "IW_Bldg_F8Beige"
    fbox(dm, F, am - 0.0975, am + 0.0975, 0.735, zt, 0.0, 0.15, body, extra_skip=[(0, 0, -1)])
    bevel_slab(dm, F, am - 0.0875, am + 0.0875, 0.625, 0.735, 0.012, 0.142, body, bev=0.030)
    fbox(dm, F, am - 0.058, am + 0.058, 0.775, 0.835, 0.15, 0.158, "IW_Bldg_SteelGrey")
    frect(dm, F, am - 0.046, am + 0.046, 0.788, 0.822, 0.1615, "IW_Bldg_SteelDark")
    pr = 0.0135; out = 0.113 if props_on(F, am + 0.10, am + 0.18, 0.2) else 0.135                                       # closer in where a water heater stands beside it
    for c, s in ((c0, -1), (c1, 1)):
        o = am + (s * 0.135 if s < 0 else out)
        z0 = -0.02 if s < 0 else 0.34
        lay_pipe(dm, [F.P(c, zt, 0.075), F.P(c, zt + 0.105, 0.075), F.P(o, zt + 0.105, 0.055), F.P(o, z0, 0.045)], pr, CREAM, 6, bend=0.034)
        collar(dm, F.P(c, zt, 0.075), F.P(c, zt + 0.032, 0.075), 0.022, CREAM)
        clip_on(dm, F, o, 0.58, 0.062, 0.021 if out > 0.12 or s < 0 else 0.015, GALV)
    cock(dm, F, am - 0.135, 0.46, 0.045, pr, CREAM)
    # from the meter to the heater (from below) and, when the kitchen is on this wall, on to it
    zb = 0.24 if covered else hz0
    lay_pipe(dm, [F.P(am + out, 0.34, 0.045), F.P(am + out, 0.17, 0.045), F.P(a + 0.095, 0.17, 0.05), F.P(a + 0.095, zb, 0.06)], pr, CREAM, 6, bend=0.034)
    hung(F).append((a - 0.19, am + 0.17, 0.0, hz1 + 0.02))
    kit = [o for o in openings(mb, F) if o[4] in ("kitchen", "door") and o[2] < 2.2]
    if kit:
        o = min(kit, key=lambda q: abs((q[0] + q[1]) / 2 - am)); s = 1 if o[0] > am else -1; c = o[0] - 0.16 if s > 0 else o[1] + 0.16; a0 = am + 0.135 if s > 0 else a - 0.22
        if abs(c - a0) > 0.25 and is_free(mb, F, min(c, a0) + 0.03, max(c, a0) + 0.03, 0.26, 0.34) and is_free(mb, F, c - 0.03, c + 0.03, 0.26, 0.62):
            if s > 0:
                wall_gas(mb, F, a0, 0.33, c, 0.56)
            else:       # to the left: branches off the line to the heater
                lay_pipe(dm, [F.P(a + 0.06, 0.17, 0.040), F.P(c, 0.17, 0.040), F.P(c, 0.50, 0.040), F.P(c, 0.50, 0.0)], 0.0125, CREAM, 6, bend=0.030)
            hung(F).append((min(a0, c) - 0.03, max(a0, c) + 0.03, 0.10, 0.36))
    # tap on the cold water pipe of older houses, else on its own later (services)
    if era in OLD and not covered and r.random() < 0.5:
        tap_on_wall(mb, F, a - 0.30, 0.52, r)


def tap_on_wall(mb, F, a, z, r, hose=None):
    """Garden tap: riser on the wall with two clips, the brass tap, often a hose on a hanger beside it."""
    dm = dmb(mb)
    if not is_free(mb, F, a - 0.05, a + 0.05, 0.0, z + 0.08):
        return False
    lay_pipe(dm, [F.P(a, -0.02, 0.028), F.P(a, z, 0.028), F.P(a, z, 0.075)], 0.0135, "IW_Bldg_PipeGrey", 6, bend=0.02)
    clip_on(dm, F, a, z * 0.55, 0.044, 0.022, GALV)
    lay_pipe(dm, [F.P(a, z, 0.070), F.P(a, z, 0.150), F.P(a, z - 0.055, 0.165)], 0.0105, STEEL, 6, bend=0.02, caps=(True, True))
    fbox(dm, F, a - 0.028, a + 0.028, z + 0.030, z + 0.040, 0.092, 0.108, STEEL, skip_back=False); collar(dm, F.P(a, z, 0.100), F.P(a, z + 0.032, 0.100), 0.008, STEEL, 4)
    hung(F).append((a - 0.05, a + 0.05, 0.0, z + 0.08)); stain(F, a, z, 0.25, "overflow")
    if hose if hose is not None else r.random() < 0.55:
        for s in (1, -1):
            c = a + s * 0.30
            if is_free(mb, F, c - 0.20, c + 0.20, 0.45, 1.05):
                hose_coil(dm, F, c, 0.78, r, F.P(a, z - 0.055, 0.165)); hung(F).append((c - 0.20, c + 0.20, 0.45, 1.05)); break
    return True


def hose_coil(dm, F, a, z, r, end=None):
    """Garden hose in three loose turns on a bracket; its end hangs to the tap."""
    m = "IW_Bldg_F8Hose" if r.random() < 0.6 else "IW_Bldg_F8Blue"; R = 0.150
    fbox(dm, F, a - 0.05, a + 0.05, z + 0.10, z + 0.125, 0.0, 0.13, "IW_Bldg_F8Galv")
    pts, n = [], 26
    for k in range(n + 1):
        t = 2 * math.pi * 2.6 * k / n; rr = R * (1 + 0.10 * math.sin(k * 1.7))
        pts.append(F.P(a + rr * math.sin(t), z + 0.13 - rr * 1.10 + rr * 1.10 * math.cos(t), 0.030 + 0.080 * k / n))
    if end is not None:
        pts += [F.P((a + dot(sub(end, F.o), F.r)) / 2, z - 0.30, 0.13), end]
    lay_pipe(dm, pts, 0.0095, m, 3)


_DROPS = {}         # building -> pole of its service drop (x, y), number of cables; read once from the layout


def _drop(bid):
    if not _DROPS:
        with open(os.path.join(REPO, "Assets", "Iwatsuki", "Layout", "iwatsuki_layout.json"), encoding="utf-8") as f:
            L = json.load(f)
        at = {p["id"]: p["pos"] for p in L["poles"]}; _DROPS[""] = None
        for w in L["wires"]:
            if w.get("building") and w["from"] in at:
                _DROPS[w["building"]] = (at[w["from"]][0], at[w["from"]][1], int(w.get("count", 1)))
    return _DROPS.get(bid)


def service_hook(mb):
    """Where the service drop from the pole reaches the house: (facade, a, z) of the hook that streets_world.drop_hooks will screw to the wall, by the same rule: over the ground
    4.5 m, then 4.2, 4.8 ..., from the pole towards the middle of the house, clear of the openings. None = no drop."""
    if "hook" in CTX.notes:
        return CTX.notes["hook"]
    CTX.notes["hook"] = None; p = _drop(CTX.bid) if CTX.xf is not None else None
    if p is None:
        return None
    o = to_local(p[0], p[1]); L = math.hypot(*o); d = (-o[0] / L, -o[1] / L); lat = (-d[1], d[0]); pieces = wall_pieces(mb)
    for zs, los in (((4.5, 4.2, 4.8, 3.9, 5.0, 3.6, 3.3, 3.0), (0.0, 1.2, -1.2, 2.4, -2.4, 3.6, -3.6)),):
        for z in zs:
            for lo in los:
                t = (lat[0] * lo - o[0], lat[1] * lo - o[1]); q = math.hypot(*t); t = (t[0] / q, t[1] / q); best = None
                for F, z0, z1 in pieces:
                    k = t[0] * F.n[0] + t[1] * F.n[1]
                    if k > -0.35 or not z0 + 0.1 <= z <= z1 - 0.1:
                        continue
                    s = ((F.o[0] - o[0]) * F.n[0] + (F.o[1] - o[1]) * F.n[1]) / k; a = (o[0] + t[0] * s - F.o[0]) * F.r[0] + (o[1] + t[1] * s - F.o[1]) * F.r[1]
                    if s > 0 and 0.05 < a < F.L - 0.05 and (best is None or s < best[0]):
                        best = (s, F, a)
                if best and not any(h[0] - 0.2 < best[2] < h[1] + 0.2 and h[2] - 0.2 < z and z - 0.15 * (p[2] - 1) < h[3] + 0.2 for h in holes_on(mb, best[1])):
                    CTX.notes["hook"] = (best[1], best[2], z); return CTX.notes["hook"]
    return None


def _round_corner(mb, F0, a0, F1, a1):
    """The way along the walls from (F0, a0) to (F1, a1) round one corner or none: [(facade, from, to)], or None."""
    if dot(F0.n, F1.n) > 0.999 and abs(dot(sub(F1.o, F0.o), F0.n)) < 0.05:
        k = dot(sub(F1.o, F0.o), F0.r); return [(F0, a0, k + a1)]
    if abs(dot(F0.n, F1.n)) < 0.05:
        e0, e1 = F0.P(F0.L, 0), F1.P(0, 0); s0, s1 = F0.P(0, 0), F1.P(F1.L, 0)
        if math.hypot(e0[0] - e1[0], e0[1] - e1[1]) < 0.06:
            return [(F0, a0, F0.L + 0.012), (F1, -0.012, a1)]
        if math.hypot(s0[0] - s1[0], s0[1] - s1[1]) < 0.06:
            return [(F0, a0, -0.012), (F1, F1.L + 0.012, a1)]
    return None


def service_line(mb, F, a, z):
    """Power from the hook of the drop to the top of the meter at (a, z): black cable with a drip loop into the bent head of a conduit, conduit or bare cable (older houses)
    along the wall on clips, clear of the openings, round the corner, down to the meter. Without a hook on this side of the house the line goes up into the eave."""
    dm = dmb(mb); r = own_rng("power", round(a, 2)); top = wall_top(mb, F, a, z) or z + 1.2; bare = r.random() < (0.55 if CTX.era in OLD else 0.12)
    m, rr, d = (CABLE, 0.0075, 0.012) if bare else (CREAM, 0.0135, 0.026); sides = 4 if bare else 6
    aa = upright(mb, F, near_row(a, 0.10, 9), 0.06, z + 0.05, top - 0.10); hook = service_hook(mb); way = None
    if aa is None:
        aa, top = a, next((zz for zz in (z + 0.9, z + 0.6, z + 0.45) if is_free(mb, F, a - 0.03, a + 0.03, z + 0.03, zz)), z + 0.35)
        lay_pipe(dm, [F.P(a, z, d), F.P(a, top, d), F.P(a, top, 0.0)], rr, m, sides, bend=0.02); return
    if hook is not None:
        G, ah, zh = hook; way = _round_corner(mb, G, ah, F, aa)
    down = [F.P(aa, z + 0.10, d), F.P(a, z + 0.05, d), F.P(a, z, d)] if abs(aa - a) > 0.02 else [F.P(a, z, d)]
    if way is not None:
        for zr in (top - 0.16, zh + 0.10, zh - 0.12, zh + 0.32, zh - 0.35, top - 0.40):         # the height of the run along the wall
            if z + 0.35 < zr < top - 0.08 and all(is_free(mb, G, min(x0, x1), max(x0, x1), zr - 0.03, zr + 0.03) or min(x0, x1) < 0.03 or max(x0, x1) > G.L - 0.03
                                                  and not any(h[0] < max(x0, x1) and h[1] > min(x0, x1) and h[2] < zr + 0.04 and h[3] > zr - 0.04 for h in holes_on(mb, G)) for G, x0, x1 in way):
                break
        else:
            way = None
    if way is None:                    # up into the eave
        lay_pipe(dm, [F.P(aa, top - 0.05, 0.0), F.P(aa, top - 0.05, d), *down], rr, m, sides, bend=0.02); up = top - 0.05
    else:
        G, x0, _ = way[0]; s = 1 if way[0][2] > x0 else -1; x1 = x0 + s * min(0.16, abs(way[0][2] - x0) * 0.6)
        pts = [G.P(x1, zr - 0.10, 0.075), G.P(x1, zr, 0.055)] if not bare else [G.P(x1, zr, d)]             # head of the conduit: bent down, so that no rain runs in
        for i, (H, b0, b1) in enumerate(way):
            pts.append(H.P(b1 if i + 1 < len(way) else aa, zr, d))
        lay_pipe(dm, pts + down, rr, m, sides, bend=0.03); up = zr
        for k in range(2):             # the drip loop: from the hook down and up again into the head
            y = 0.10 + 0.02 * k; lo = min(zh, zr) - 0.22 - 0.05 * k
            lay_cable(dm, [G.P(x0, zh - 0.02 - 0.15 * k, 0.11), G.P(x0 + s * 0.02, lo + 0.06, y), G.P(x0 + s * 0.07, lo, y - 0.02), G.P(x1 - s * 0.01, lo + 0.07, 0.08), G.P(x1, zr - 0.07 - 0.02 * k, 0.074)], 0.0055)
        for H, b0, b1 in way:
            n = min(5, int(abs(b1 - b0) / 1.1))
            for k in range(n):
                clip_on(dm, H, b0 + (b1 - b0) * (k + 0.5) / n, zr, d + rr + 0.003, rr + 0.006, GALV, flat=False)
            hung(H).append((min(b0, b1), max(b0, b1), zr - 0.04, zr + 0.04))
    n = min(3, int((up - z) / 0.9))
    for k in range(n):
        clip_on(dm, F, aa, z + (up - z) * (k + 0.7) / max(n, 1), d + rr + 0.003, rr + 0.007, GALV)
    hung(F).append((min(a, aa) - 0.04, max(a, aa) + 0.04, z, up + 0.03))


def elec_meter(mb, F, a, z=1.55):
    """Smart electricity meter in a grey box 0.22 x 0.30 x 0.12 at 1.55-1.85 m (R§2.6); F8: its line from the service drop (service_line), the outlet back into the wall, the
    earth wire of older houses, the telephone box beside it."""
    dm = dmb(mb); r = own_rng("meter", round(a, 2))
    bevel_slab(dm, F, a - 0.11, a + 0.11, z, z + 0.30, 0.0, 0.12, "IW_Bldg_SteelGrey", bev=0.01)
    frect(dm, F, a - 0.07, a + 0.07, z + 0.14, z + 0.24, 0.124, "IW_Bldg_SteelDark")   # r3: 4 mm proud of the box face
    hung(F).append((a - 0.12, a + 0.12, z - 0.02, z + 0.31))
    service_line(mb, F, a, z + 0.30)
    if r.random() < 0.5:
        lay_pipe(dm, [F.P(a + 0.04, z, 0.05), F.P(a + 0.04, z - 0.11, 0.05), F.P(a + 0.04, z - 0.11, 0.0)], 0.0135, CREAM, 6, bend=0.03)
        hung(F).append((a, a + 0.08, z - 0.13, z))
    elif is_free(mb, F, a - 0.07, a - 0.01, 0.0, z - 0.03):                            # earth wire down to its rod
        lay_cable(dm, [F.P(a - 0.04, z, 0.03), F.P(a - 0.04, 0.45, 0.010), F.P(a - 0.035, -0.02, 0.014)], 0.004, "IW_Bldg_F8CableGrey"); hung(F).append((a - 0.06, a - 0.02, 0.0, z))
    b = upright(mb, F, [a + 0.30, a - 0.30, a + 0.42, a - 0.42], 0.16, z + 0.10, z + 0.36)
    if b is not None and r.random() < 0.75:
        phone_box(mb, F, b, z + 0.12, r)


def phone_box(mb, F, a, z, r):
    """Protector or fibre box of the telephone line, 120 x 180 x 40, with its thin cable up to the eave and one spare loop."""
    dm = dmb(mb); m = "IW_Bldg_F8Beige" if CTX.era in OLD else "IW_Bldg_F8White"
    bevel_slab(dm, F, a - 0.058, a + 0.058, z, z + 0.18, 0.0, 0.042, m, bev=0.008); fbox(dm, F, a - 0.050, a + 0.050, z + 0.056, z + 0.060, 0.042, 0.044, "IW_Bldg_SteelGrey")
    top = wall_top(mb, F, a, z) or z + 1.0; e = upright(mb, F, near_row(a, 0.08, 6), 0.03, z + 0.20, top - 0.10); hung(F).append((a - 0.07, a + 0.07, z - 0.02, z + 0.20))
    if e is not None:
        lay_cable(dm, [F.P(a, z + 0.18, 0.02), F.P(e, z + 0.24, 0.010), F.P(e + r.uniform(-0.01, 0.01), (z + top) / 2, 0.009), F.P(e, top - 0.06, 0.009), F.P(e, top - 0.04, 0.0)], 0.0042, "IW_Bldg_F8CableGrey")
        hung(F).append((e - 0.03, e + 0.03, z + 0.18, top - 0.05))


# =============================================================================================== hoods, covers, stacks
def _arch(w, h):
    return [(-w / 2, 0.0), (-w / 2, h * 0.52), (-w * 0.37, h * 0.85), (0.0, h), (w * 0.37, h * 0.85), (w / 2, h * 0.52), (w / 2, 0.0)]


def round_hood(dm, F, a, z, w, h, d, mat):
    """Deep vent hood (深型フード, F4F8 4.1): a quarter dome on a flange, open below. z = lower edge. About 50 triangles."""
    o = _arch(w, h); rows = [(1.0, 1.0, 0.008), (0.96, 0.955, d * 0.62), (0.66, 0.70, d)]
    P = [[F.P(a + x * s, z + y * t, dd) for x, y in o] for s, t, dd in rows]; c = F.P(a, z + h * 0.35, d * 0.35)
    for A, B in zip(P[:-1], P[1:]):
        for i in range(6):
            q = [A[i], A[i + 1], B[i + 1], B[i]]; mid = mul(add(add(q[0], q[1]), add(q[2], q[3])), 0.25)
            dm.poly_n(q, norm(sub(mid, c)), mat)
    dm.poly_n(P[2], F.n, mat)
    k = _arch(w * 1.09, h * 1.05); e = [F.P(a + x, z + y - 0.006, 0.008) for x, y in k]                                   # flange with its line of sealant
    dm.poly_n(e, F.n, "IW_Bldg_F8Beige")
    dm.poly_n([P[0][0], P[0][6], P[1][6], P[1][0]], (0, 0, -1), "IW_Bldg_SteelDark"); dm.poly_n([P[1][0], P[1][6], P[2][6], P[2][0]], (0, 0, -1), "IW_Bldg_SteelDark")


def flat_cover(dm, F, a, z, r, mat, slots=3):
    """Flat round cover of a small inlet (24-hour ventilation of newer houses): bevelled disc with slots. z = middle."""
    n = 10; ring = lambda rr, dd: [F.P(a + rr * math.cos(2 * math.pi * (i + 0.5) / n), z + rr * math.sin(2 * math.pi * (i + 0.5) / n), dd) for i in range(n)]
    A, B, C = ring(r, 0.0), ring(r, 0.016), ring(r * 0.80, 0.036); c = F.P(a, z, 0.0)
    for i in range(n):
        j = (i + 1) % n
        for q in ([A[i], A[j], B[j], B[i]], [B[i], B[j], C[j], C[i]]):
            dm.poly_n(q, norm(add(sub(mul(add(q[0], q[1]), 0.5), c), mul(F.n, 0.02))), mat)
    dm.poly_n(C, F.n, mat)
    for k in range(slots):
        zz = z + (k - (slots - 1) / 2) * r * 0.42; w = r * 0.52
        frect(dm, F, a - w, a + w, zz - 0.0045, zz + 0.0045, 0.039, "IW_Bldg_SteelDark")


def fan_box(dm, F, a, z, w, h, d, mat):
    """Sheet metal hood over the propeller fan of an older kitchen: sloped front, open below, folded edge. z = lower edge."""
    p = [(0.0, h), (d * 0.42, h), (d, h * 0.42), (d, 0.0)]; x0, x1 = a - w / 2, a + w / 2
    for (d0, z0), (d1, z1) in zip(p[:-1], p[1:]):
        dm.poly_n([F.P(x0, z + z0, d0), F.P(x1, z + z0, d0), F.P(x1, z + z1, d1), F.P(x0, z + z1, d1)], norm(add(mul(F.n, z0 - z1), (0, 0, d1 - d0))), mat)
    for x, s in ((x0, -1), (x1, 1)):
        dm.poly_n([F.P(x, z, 0.0), *[F.P(x, z + zz, dd) for dd, zz in p]], mul(F.r, s), mat)
    fbox(dm, F, x0 - 0.012, x1 + 0.012, z - 0.004, z + 0.016, d, d + 0.010, mat, skip_back=False)
    dm.poly_n([F.P(x0, z + 0.03, 0.0), F.P(x1, z + 0.03, 0.0), F.P(x1, z + 0.03, d), F.P(x0, z + 0.03, d)], (0, 0, -1), "IW_Bldg_SteelDark")


def ring_fan(dm, F, a, z, s, mat):
    """Propeller fan seen from outside: frame, dark hole with four slanting flaps, guard of wire rings (12 corners) and four rays. z = middle, s = side of the frame."""
    h = s / 2; t = 0.022
    for x0, x1, z0, z1 in ((a - h, a + h, z + h - t, z + h), (a - h, a + h, z - h, z - h + t), (a - h, a - h + t, z - h + t, z + h - t), (a + h - t, a + h, z - h + t, z + h - t)):
        fbox(dm, F, x0, x1, z0, z1, 0.0, 0.050, mat)
    frect(dm, F, a - h + t, a + h - t, z - h + t, z + h - t, 0.004, "IW_Bldg_SteelDark"); n = 4
    for k in range(n):
        zz = z - h + t + (s - 2 * t) * k / n; e = (s - 2 * t) / n
        dm.poly_n([F.P(a - h + t, zz, 0.034), F.P(a + h - t, zz, 0.034), F.P(a + h - t, zz + e * 0.96, 0.010), F.P(a - h + t, zz + e * 0.96, 0.010)], norm(add(F.n, (0, 0, 0.35))), "IW_Bldg_F8Galv")
    for rr in (0.30, 0.62, 0.94):
        for i in range(12):
            q = [(rr + u) * h for u in (-0.022, 0.022)]; t0, t1 = 2 * math.pi * i / 12, 2 * math.pi * (i + 1) / 12
            dm.poly_n([F.P(a + q[0] * math.cos(t0), z + q[0] * math.sin(t0), 0.066), F.P(a + q[1] * math.cos(t0), z + q[1] * math.sin(t0), 0.066),
                       F.P(a + q[1] * math.cos(t1), z + q[1] * math.sin(t1), 0.066), F.P(a + q[0] * math.cos(t1), z + q[0] * math.sin(t1), 0.066)], F.n, "IW_Bldg_SteelGrey")
    for x0, x1, z0, z1 in ((a - h, a + h, z - 0.003, z + 0.003), (a - 0.003, a + 0.003, z - h, z + h)):
        fbox(dm, F, x0, x1, z0, z1, 0.050, 0.064, "IW_Bldg_SteelGrey")


def vent_hood(mb, F, a, z, kind=None, room="wet"):
    """Outlet of a bath or toilet (room="wet"), a kitchen ("kitchen") or an air inlet ("air") at a, between z and z + 0.20 (R§2.6; the places are older than the forms). kind: deep,
    large, fanbox, fan, flat, None = by the building period (F4F8 4.1). Hoods stand 80 to 130 mm out and are open below only."""
    dm = dmb(mb); r = own_rng("hood", round(a, 2), round(z, 2)); era = CTX.era
    if kind is None:
        x = r.random()
        if room == "kitchen":
            kind = {"s40": "fanbox" if x < 0.6 else "fan", "s50": "fanbox" if x < 0.45 else ("fan" if x < 0.6 else "large")}.get(era, "large")
        elif room == "air":
            kind = "flat"
        else:
            kind = "flat" if era in ("h10", "r1") and x < 0.30 else "deep"
    mats = {"s40": (GALV,), "s50": (GALV, STEEL, STEEL), "h1": (STEEL, STEEL, "IW_Bldg_F8White"), "h10": (STEEL, "IW_Bldg_F8White", "IW_Bldg_SteelBrown")}.get(era, (STEEL, "IW_Bldg_F8White", "IW_Bldg_SteelDark"))
    m = CTX.notes.setdefault("hood_mat", own_rng("hood mat").choice(mats))              # one make per house
    zm = z + 0.10
    if kind == "deep":
        round_hood(dm, F, a, zm - 0.105, 0.205, 0.215, 0.095, m); box = (0.11, 0.11); stain(F, a, zm - 0.105, 0.20, "hood")
    elif kind == "large":
        round_hood(dm, F, a, zm - 0.133, 0.265, 0.266, 0.118, m); box = (0.14, 0.14); stain(F, a, zm - 0.133, 0.27, "grease")
    elif kind == "flat":
        flat_cover(dm, F, a, zm, 0.078, "IW_Bldg_F8White" if m != "IW_Bldg_SteelDark" else m); box = (0.08, 0.08)
    elif kind == "fanbox":
        fan_box(dm, F, a, zm - 0.19, 0.38, 0.38, 0.24, GALV if r.random() < 0.7 else "IW_Bldg_F8Rust"); box = (0.20, 0.20); stain(F, a, zm - 0.19, 0.40, "grease")
    else:
        ring_fan(dm, F, a, zm, 0.30, "IW_Bldg_F8Galv"); box = (0.16, 0.16); stain(F, a, zm - 0.16, 0.30, "grease")
    hung(F).append((a - box[0], a + box[0], zm - box[1], zm + box[1]))


def stack_pipe(mb, F, a, z0, z1, r=0.030, mat="IW_Bldg_PipeGrey", cap="cowl", d=None):
    """Upright vent or waste stack on clips from z0 (-0.02 = out of the ground) to z1, a socket every 4 m; cap: cowl = T piece of a privy vent, bend = into the wall, open."""
    dm = dmb(mb); d = d or r + 0.030
    p = [F.P(a, z0, d), F.P(a, z1, d)]
    if cap == "bend":
        p.append(F.P(a, z1, 0.0))
    lay_pipe(dm, p, r, mat, 8, bend=r * 1.3 if cap == "bend" else 0.0, caps=(False, cap == "open"))
    z = z0 + 0.55 if z0 < 0.3 else z0 + 0.2
    while z < z1 - 0.15:
        clip_on(dm, F, a, z, d + r + 0.004, r + 0.006, GALV); z += 1.25
    z = z0 + 0.30
    while z < z1 - 0.25:
        collar(dm, F.P(a, z, d), F.P(a, z + 0.055, d), r * 1.17, mat, 8); z += 2.9
    if cap == "cowl":
        collar(dm, F.P(a, z1 - 0.02, d), F.P(a, z1 + 0.05, d), r * 1.25, mat, 8); collar(dm, F.P(a - r * 2.3, z1 + 0.05 + r, d), F.P(a + r * 2.3, z1 + 0.05 + r, d), r, mat, 8)
    hung(F).append((a - r - 0.02, a + r + 0.02, max(0.0, z0), z1 + 0.05))


# =============================================================================================== dishes
BS_AZIMUTH = 225.0      # BS / CS dishes all point south-west (110 deg E satellites seen from Saitama), elevation ~38 deg
TV_AZIMUTH = 152.0      # UHF aerials all point at the one transmitter of the region, south-south-east of the town


def faces_sw(F, min_dot=0.25):
    az = math.radians(BS_AZIMUTH)
    d = world_to_local_dir(math.sin(az), math.cos(az))
    return dot(F.n, d) > min_dot


# =============================================================================================== lamps
LAMPS = {"s40": ("bowl", "bowl", "bulkhead"), "s50": ("bowl", "lantern", "lantern", "bulkhead"), "h1": ("lantern", "lantern", "cylinder"), "h10": ("cylinder", "cylinder", "lantern", "block"),
         "r1": ("block", "block", "cylinder")}


def lamp_box(dm, F, a, z, lit_p=0.7, down=False, form=None):
    """Small wall lamp (門灯 / porch bracket lamp) at a, its glass between z and z + 0.18; lit at night only (IW_Bldg_PorchLamp, night_only_emission) with probability
    lit_p, else unlit frosted glass. The glass is one connected piece: every piece becomes a lamp. down: ceiling light under a canopy, z = its underside.
    form (None = by the building period): bowl of milk glass, lantern with bars, cylinder, block (LED), bulkhead with a wire guard (back doors, sheds)."""
    lit = V().random() < lit_p
    gm = "IW_Bldg_PorchLamp" if lit else "IW_Bldg_LampFrost"
    FILL["porch_lamps"] += 1
    FILL["porch_lamps_lit"] += int(lit)
    r = own_rng("lamp", round(a, 2), round(z, 2)); iron = "IW_Bldg_SteelDark" if r.random() < 0.6 else "IW_Bldg_SteelBrown"

    def turned(c, rows, mat, n=10, up=True, lo=None, hi=None, y0=0.0):
        """Body of revolution round an upright axis through c = (a, d): rows of (radius, z)."""
        R = [[F.P(c[0] + rr * math.cos(2 * math.pi * i / n), zz, c[1] + rr * math.sin(2 * math.pi * i / n)) for i in range(n)] for rr, zz in rows]; o = F.P(c[0], sum(q[1] for q in rows) / len(rows), c[1])
        for A, B in zip(R[:-1], R[1:]):
            for i in range(n):
                j = (i + 1) % n; q = [A[i], A[j], B[j], B[i]]; dm.poly_n(q, norm(sub(mul(add(add(q[0], q[1]), add(q[2], q[3])), 0.25), o)), mat)
        for S, s in ((R[0], -1), (R[-1], 1)):
            dm.poly_n(S, (0, 0, s if rows[0][1] < rows[-1][1] else -s), mat)
    if down:   # round ceiling light: z is the canopy underside
        turned((a, 0.32), ((0.105, z - 0.003), (0.105, z - 0.016)), iron if r.random() < 0.4 else "IW_Bldg_F8White", 12)
        turned((a, 0.32), ((0.090, z - 0.017), (0.088, z - 0.050), (0.055, z - 0.068)), gm, 12)
        return
    form = form or r.choice(LAMPS.get(CTX.era, LAMPS["h1"]))
    if form == "bowl":                                                      # porcelain base, bent arm, bowl of milk glass that hangs from it
        bevel_slab(dm, F, a - 0.045, a + 0.045, z + 0.10, z + 0.215, 0.0, 0.028, "IW_Bldg_F8Beige", bev=0.008)
        lay_pipe(dm, [F.P(a, z + 0.175, 0.02), F.P(a, z + 0.205, 0.045), F.P(a, z + 0.205, 0.085)], 0.010, iron, 6)
        turned((a, 0.082), ((0.036, z + 0.170), (0.032, z + 0.205)), iron, 8)
        turned((a, 0.082), ((0.034, z + 0.004), (0.060, z + 0.028), (0.073, z + 0.075), (0.066, z + 0.125), (0.034, z + 0.169)), gm, 10)
    elif form == "lantern":                                                 # tapering glass between four bars, a little roof
        fbox(dm, F, a - 0.035, a + 0.035, z + 0.02, z + 0.21, 0.0, 0.018, iron)
        t, b, c = 0.062, 0.046, 0.078
        P = {(u, w, k): F.P(a + u * q, zz, c + w * q) for k, q, zz in ((0, b, z + 0.012), (1, t, z + 0.165)) for u in (-1, 1) for w in (-1, 1)}
        for (u0, w0), (u1, w1), n in (((-1, 1), (1, 1), F.n), ((1, 1), (1, -1), F.r), ((1, -1), (-1, -1), mul(F.n, -1)), ((-1, -1), (-1, 1), mul(F.r, -1))):
            dm.poly_n([P[u0, w0, 0], P[u1, w1, 0], P[u1, w1, 1], P[u0, w0, 1]], n, gm)
            lay_pipe(dm, [P[u0, w0, 0], P[u0, w0, 1]], 0.0062, iron, 4)
        dm.poly_n([P[u, w, 0] for u, w in ((-1, -1), (1, -1), (1, 1), (-1, 1))], (0, 0, -1), gm)
        q = 0.078; top = F.P(a, z + 0.232, c)
        E = [F.P(a + u * q, z + 0.168, c + w * q) for u, w in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; dm.poly_n(E, (0, 0, -1), iron)
        for i in range(4):
            f = [E[i], E[(i + 1) % 4], top]; dm.poly_n(f, norm(add(sub(mul(add(f[0], f[1]), 0.5), F.P(a, z + 0.168, c)), (0, 0, 0.06))), iron)
    elif form == "cylinder":
        fbox(dm, F, a - 0.030, a + 0.030, z + 0.00, z + 0.20, 0.0, 0.016, iron); fbox(dm, F, a - 0.012, a + 0.012, z + 0.186, z + 0.202, 0.016, 0.075, iron)
        turned((a, 0.075), ((0.049, z + 0.004), (0.049, z + 0.168)), gm, 10)
        turned((a, 0.075), ((0.056, z + 0.169), (0.056, z + 0.196)), iron, 10); turned((a, 0.075), ((0.052, z - 0.010), (0.052, z + 0.003)), iron, 10)
    elif form == "block":                                                   # LED: a flat body, light out of a frosted band at its foot
        m = "IW_Bldg_SteelDark" if r.random() < 0.7 else "IW_Bldg_F8White"
        bevel_slab(dm, F, a - 0.055, a + 0.055, z + 0.062, z + 0.205, 0.0, 0.092, m, bev=0.006)
        fbox(dm, F, a - 0.055, a + 0.055, z, z + 0.061, 0.0, 0.020, m, extra_skip=[Z]); fbox(dm, F, a - 0.050, a + 0.050, z + 0.004, z + 0.061, 0.020, 0.088, gm, extra_skip=[Z])
        if r.random() < 0.6:                                                # eye of the motion sensor
            turned((a, 0.050), ((0.012, z - 0.026), (0.020, z - 0.012), (0.018, z - 0.001)), m, 6)
    else:                                                                   # bulkhead: oval glass on a base, three wires round it
        n = 12; o = [(math.cos(2 * math.pi * i / n) * 0.058, math.sin(2 * math.pi * i / n) * 0.088) for i in range(n)]; zc = z + 0.09
        R = [[F.P(a + x * s, zc + y * s, dd) for x, y in o] for s, dd in ((1.22, 0.0), (1.22, 0.026), (1.0, 0.027), (0.96, 0.070), (0.62, 0.100))]; c = F.P(a, zc, 0.0)
        for A, B, m in ((R[0], R[1], "IW_Bldg_F8Galv"), (R[1], R[2], "IW_Bldg_F8Galv"), (R[2], R[3], gm), (R[3], R[4], gm)):
            for i in range(n):
                j = (i + 1) % n; q = [A[i], A[j], B[j], B[i]]; dm.poly_n(q, F.n if A is R[1] else norm(add(sub(mul(add(q[0], q[1]), 0.5), c), mul(F.n, 0.02))), m)
        dm.poly_n(R[4], F.n, gm)
        for zz in (zc - 0.040, zc, zc + 0.040):
            lay_pipe(dm, [F.P(a - 0.066, zz, 0.026), F.P(a - 0.062, zz, 0.085), F.P(a, zz, 0.108), F.P(a + 0.062, zz, 0.085), F.P(a + 0.066, zz, 0.026)], 0.0028, "IW_Bldg_F8Galv", 3)


def sensor_lamp(dm, F, a, z, r):
    """Two swivelling heads on a base with a sensor (back door, carport): glass always dark, the thing only burns when somebody comes."""
    m = "IW_Bldg_SteelDark" if r.random() < 0.5 else "IW_Bldg_F8White"; bevel_slab(dm, F, a - 0.045, a + 0.045, z, z + 0.07, 0.0, 0.045, m, bev=0.008)
    for s in (-1, 1):
        p, q = F.P(a + s * 0.075, z + 0.035, 0.075), F.P(a + s * 0.105, z - 0.010, 0.150); lay_pipe(dm, [F.P(a + s * 0.03, z + 0.035, 0.04), p], 0.009, m, 4)
        collar(dm, p, q, 0.044, m, 8); u = norm(sub(q, p)); collar(dm, q, add(q, mul(u, 0.004)), 0.036, "IW_Bldg_LampFrost", 8)
    collar(dm, F.P(a, z, 0.03), F.P(a, z - 0.035, 0.045), 0.018, m, 6)


def porch_lamp(mb, F, a_door, w, z_floor, z_canopy=None):
    """Entrance lamp beside the front door (left or right of the frame, clear of windows), else a downlight under the canopy."""
    if not fill_on():
        return
    dm = dmb(mb)
    v = V()
    sides = (1, -1) if v.random() < 0.5 else (-1, 1)
    zl = z_floor + 1.55
    for sg in sides:
        a = a_door + sg * (w / 2 + 0.24)
        if 0.15 < a < F.L - 0.15 and free_spot(mb, F, [a], 0.12, zl - 0.05, zl + 0.3) is not None:
            lamp_box(dm, F, a, zl)
            hung(F).append((a - 0.08, a + 0.08, zl - 0.03, zl + 0.24))
            return
    if z_canopy is not None:
        lamp_box(dm, F, a_door, z_canopy, down=True)


# =============================================================================================== pots
def pot_plant(dm, F, a, z, d, v):
    """Plant pot (r 0.10-0.16, with a rolled rim and a saucer) with a low-poly foliage blob or a tall plant."""
    FILL["pots"] += 1
    r = 0.10 + 0.06 * v.random()
    h = 0.16 + 0.14 * v.random()
    c = F.P(a, z, d)
    pm = "IW_Bldg_PotTerracotta" if v.random() < 0.55 else "IW_Bldg_PotWhite"
    n = 10 if z < 2.6 else 8; q = random.Random(int((r * 7919 + h * 104729) * 1e6)); k_ = q.random()
    if pm == "IW_Bldg_PotWhite" and k_ < 0.5:
        pm = "IW_Bldg_F8Blue" if k_ < 0.22 else "IW_Bldg_SteelBrown"
    ring = lambda rr, zz: [(c[0] + rr * math.cos(2 * math.pi * i / n), c[1] + rr * math.sin(2 * math.pi * i / n), zz) for i in range(n)]
    rows = [ring(r * 0.72, z + 0.006), ring(r * 0.92, z + h * 0.80), ring(r, z + h * 0.80), ring(r, z + h), ring(r * 0.90, z + h), ring(r * 0.88, z + h - 0.03)]
    for t, (A, B) in enumerate(zip(rows[:-1], rows[1:])):
        for i in range(n):
            j = (i + 1) % n; o = (math.cos(2 * math.pi * (i + 0.5) / n), math.sin(2 * math.pi * (i + 0.5) / n), 0.0)
            dm.poly_n([A[i], A[j], B[j], B[i]], o if t in (0, 2) else ((0, 0, -1) if t == 1 else (Z if t == 3 else mul(o, -1))), pm)
    dm.poly_n(ring(r * 0.885, z + h - 0.028), Z, "IW_Bldg_SteelBrown")
    if q.random() < 0.5:
        s0, s1 = ring(r * 0.86, z + 0.002), ring(r * 1.02, z + 0.026)
        for i in range(n):
            j = (i + 1) % n; o = (math.cos(2 * math.pi * (i + 0.5) / n), math.sin(2 * math.pi * (i + 0.5) / n), -0.3)
            dm.poly_n([s0[i], s0[j], s1[j], s1[i]], norm(o), pm)
        dm.poly_n(ring(r * 1.0, z + 0.022), Z, pm)
    lm = "IW_Bldg_PlantLeaf" if v.random() < 0.6 else "IW_Bldg_PlantLeafDark"
    # P3: single leaves instead of a green diamond (the draws of the U2 row stay the same: 2 for a bush, 4 for a tall plant)
    bush = v.random() < 0.7
    if bush:
        br = min(0.22, r * (1.2 + 0.8 * v.random()))
    else:
        th = 0.45 + 0.45 * v.random()
        for _ in range(3):
            v.random()
    q = random.Random(int((r * 7919 + h * 104729) * 1e6))
    zt = z + h - 0.02
    def leaf(base, tip, side, fold):
        """One leaf: two triangles over a mid rib, seen from both sides."""
        m_ = add(mul(add(base, tip), 0.5), (0, 0, fold))
        a_, b_ = add(m_, side), sub(m_, side)
        for t in ((base, a_, tip), (tip, b_, base)):
            dm.poly(list(t), lm); dm.poly(list(t)[::-1], lm)
    if bush:               # leaves all over a ball of shoots
        n_ = 17
        for i in range(n_):
            t = i * 2.39996; el = 0.12 + 1.30 * ((i + 0.5) / n_)          # golden angle, from the rim up to the crown
            rr = br * q.uniform(0.75, 1.10)
            o = (math.cos(t) * math.cos(el), math.sin(t) * math.cos(el), math.sin(el))
            b0 = (c[0] + o[0] * rr * 0.25, c[1] + o[1] * rr * 0.25, zt + o[2] * rr * 0.55)
            tip = (c[0] + o[0] * rr, c[1] + o[1] * rr, zt + 0.02 + o[2] * rr * 1.45 - 0.03 * math.cos(el))
            w_ = br * q.uniform(0.26, 0.36)
            leaf(b0, tip, (-math.sin(t) * w_, math.cos(t) * w_, q.uniform(-0.3, 0.3) * w_), 0.012)
        if q.random() < 0.45:          # a few blossoms
            fm = q.choice(("IW_Bldg_FabricPink", "IW_Bldg_FabricWhite", "IW_Bldg_FabricYellow"))
            for i in range(5):
                t, rr = q.uniform(0, 6.28), br * q.uniform(0.2, 0.95)
                p_ = (c[0] + math.cos(t) * rr, c[1] + math.sin(t) * rr, zt + br * 1.5 * math.sqrt(max(0.1, 1 - (rr / br) ** 2)) + 0.012)
                k = 0.020
                nn = norm((math.cos(t) * rr, math.sin(t) * rr, br * 0.8)); e1 = norm(cross(nn, Z)) if abs(nn[2]) < 0.99 else (1.0, 0.0, 0.0); e2 = cross(nn, e1)
                dm.poly_n([add(p_, mul(e1, k)), add(p_, mul(e2, k)), sub(p_, mul(e1, k)), sub(p_, mul(e2, k))], nn, fm)
    else:                  # tall blades that bend over (aspidistra, agapanthus)
        for i in range(9):
            t = i * 2.39996 + q.uniform(-0.2, 0.2); L_ = th * q.uniform(0.62, 1.0); lean = q.uniform(0.16, 0.55)
            o = (math.cos(t), math.sin(t)); s_ = (-o[1] * 0.026, o[0] * 0.026, 0.0)
            p0 = (c[0] + o[0] * 0.03, c[1] + o[1] * 0.03, zt)
            p1 = (c[0] + o[0] * (0.03 + lean * L_ * 0.45), c[1] + o[1] * (0.03 + lean * L_ * 0.45), zt + L_ * 0.66)
            p2 = (c[0] + o[0] * (0.03 + lean * L_ * 1.05), c[1] + o[1] * (0.03 + lean * L_ * 1.05), zt + L_ * 0.86)
            for f in ([sub(p0, mul(s_, 0.5)), add(p0, mul(s_, 0.5)), add(p1, s_), sub(p1, s_)], [sub(p1, s_), add(p1, s_), p2]):
                dm.poly(f, lm); dm.poly(f[::-1], lm)




# =============================================================================================== laundry
LINE_DAY = ("White", "White", "White", "White", "Navy", "Navy", "Grey", "Grey", "Blue", "Red")      # what hangs out in August (F4F8 section 3: light and very dark things lead)
LINE_LATE = ("White", "White", "Grey", "Blue")


def turned_frame(F, a, d, t):
    """Facade frame through (a, d) of F, turned by t round the upright axis; a = 0 in its middle."""
    c, s = math.cos(t), math.sin(t); p = F.P(a, 0.0, d)
    return Fa((p[0], p[1], 0.0), add(mul(F.r, c), mul(F.n, s)), add(mul(F.n, c), mul(F.r, -s)), 1.0)


def _cloth(dm, G, cols, mat, rows=(0.0, 0.42, 1.0), thick=0.026, wave=0.014, k=0.0, pitch=0.115):
    """One hanging piece as a closed flat bag: cols = [(x, z top, z bottom[, z top of the back])]; upright folds of the given pitch grow towards the hem, the hem is uneven. Where
    the back stands higher than the front (neck) its inner side shows. One connected body."""
    n = len(cols); A, B = [], []
    for i, c in enumerate(cols):
        x, zt, zb = c[:3]; back = c[3] if len(c) > 3 else zt; ed = i in (0, n - 1); fa, fb = [], []; ph = 2 * math.pi * x / pitch + k
        for j, t in enumerate(rows):
            fold = wave * (0.15 + 0.85 * t) * (math.sin(ph + 0.35 * t) + 0.35 * math.sin(2.3 * ph + 1.0)); dz = 0.010 * math.sin(0.6 * ph + 2.3 * k) if j == len(rows) - 1 else 0.0; h = 0.004 if ed else max(0.0095, thick * (0.45 + 0.55 * t) * (0.8 + 0.2 * math.sin(ph * 0.7)))
            xx = x * (1.0 - 0.04 * t); fa.append(G.P(xx, zt + (zb - zt) * t + dz, fold + h)); fb.append(G.P(xx, back + (zb - back) * t + dz, fold - h))
        A.append(fa); B.append(fb)
    m = len(rows) - 1
    for i in range(n - 1):
        if cols[i + 1][0] - cols[i][0] < 1e-6:
            continue
        for j in range(m):
            for S, s in ((A, 1), (B, -1)):
                dm.poly_n([S[i][j], S[i + 1][j], S[i + 1][j + 1], S[i][j + 1]], mul(G.n, s), mat)
        if len(cols[i]) > 3 or len(cols[i + 1]) > 3:
            q = [add(p, mul(G.n, 0.002)) for p in (B[i][0], B[i + 1][0], B[i + 1][1], B[i][1])]; dm.poly_n(q, G.n, mat)
        dm.poly_n([A[i][m], A[i + 1][m], B[i + 1][m], B[i][m]], (0, 0, -1), mat)
    for i, s in ((0, -1), (n - 1, 1)):
        for j in range(m):
            dm.poly_n([A[i][j], A[i][j + 1], B[i][j + 1], B[i][j]], mul(G.r, s), mat)


def _mirror(half):
    """Columns of the right half, from the middle outwards, made whole."""
    return [(-c[0], *c[1:]) for c in reversed(half) if c[0] > 0] + list(half)


def _hanger(dm, F, a, z, d, t, w, mat):
    """Clothes hanger on the pole at (a, d), z = middle of the pole: hook and two arms."""
    G = turned_frame(F, a, d, t); zz = z - 0.090
    lay_pipe(dm, [G.P(-0.020, z + 0.004, 0), G.P(0.0, z + 0.024, 0), G.P(0.020, z + 0.004, 0), G.P(0.0, z - 0.035, 0), G.P(0.0, zz, 0)], 0.0022, "IW_Bldg_SteelGrey", 3)
    for s in (-1, 1):
        lay_pipe(dm, [G.P(0.0, zz, 0), G.P(s * w, zz - 0.075, 0)], 0.0055, mat, 3)
    return G, zz


def _garment(dm, F, a, z, d, kind, mat, r, turn=None):
    """One piece of washing on the pole; gives its half width. turn = how far its hanger is turned out of the wall's direction."""
    k = r.uniform(0.0, 6.0); hm = r.choice(("IW_Bldg_F8Blue", "IW_Bldg_PotWhite", "IW_Bldg_F8Stainless"))
    if kind in ("tee", "small", "vest"):
        q = 0.72 if kind == "small" else 1.0; t = r.uniform(-0.55, 0.55) if turn is None else turn; G, zs = _hanger(dm, F, a, z, d, t, 0.17 * q, hm); L = r.uniform(0.60, 0.72) * q; e = r.uniform(-0.02, 0.02) * q
        if kind == "vest":
            half = [(0.0, zs - 0.16, zs - L, zs - 0.10), (0.060, zs - 0.13, zs - L, zs - 0.075), (0.088, zs - 0.012, zs - L), (0.125, zs - 0.030, zs - L), (0.155, zs - 0.17, zs - L), (0.215, zs - 0.225, zs - L)]
        else:                                                                # shoulders fall with the hanger, the sleeves hang down beyond it
            half = [(0.0, zs - 0.075 * q, zs - L, zs - 0.034 * q), (0.058 * q, zs - 0.050 * q, zs - L, zs - 0.026 * q), (0.090 * q, zs + 0.014, zs - L), (0.150 * q, zs - 0.026 * q, zs - L), (0.215 * q, zs - 0.074 * q, zs - L),
                    (0.216 * q, zs - 0.076 * q, zs - 0.245 * q), (0.268 * q, zs - 0.140 * q, zs - 0.325 * q + e), (0.318 * q, zs - 0.225 * q, zs - 0.285 * q + e)]
        _cloth(dm, G, _mirror(half), mat, k=k, pitch=0.115 * q); return (half[-1][0]) * abs(math.cos(t)) + 0.02
    if kind == "shirt":                                                      # long sleeves hang beside the body; collar, open at the top
        t = r.uniform(-0.45, 0.45) if turn is None else turn; G, zs = _hanger(dm, F, a, z, d, t, 0.17, hm); L = r.uniform(0.70, 0.80); e = r.uniform(-0.03, 0.03)
        half = [(0.0, zs - 0.090, zs - L + 0.03, zs + 0.020), (0.050, zs - 0.010, zs - L + 0.02, zs + 0.024), (0.082, zs + 0.026, zs - L), (0.150, zs - 0.024, zs - L - 0.02), (0.215, zs - 0.060, zs - L + 0.03), (0.217, zs - 0.062, zs - 0.21), (0.256, zs - 0.095, zs - 0.70 + e), (0.312, zs - 0.185, zs - 0.69 + e)]
        _cloth(dm, G, _mirror(half), mat, k=k); return 0.33
    if kind == "trousers":                                                   # by the waistband, from two pegs
        G = turned_frame(F, a, d, r.uniform(-0.12, 0.12)); zs = z - 0.030; L = r.uniform(0.86, 1.00); w = 0.20
        for s in (-1, 1):
            fbox(dm, G, s * 0.13 - 0.006, s * 0.13 + 0.006, zs - 0.035, zs + 0.045, -0.012, 0.012, hm, skip_back=False)
        cols = [(-w, zs, zs - L), (-0.135, zs - 0.003, zs - L + 0.01), (-0.070, zs - 0.004, zs - L + 0.02), (-0.012, zs - 0.008, zs - L), (0.0, zs - 0.010, zs - 0.27), (0.012, zs - 0.008, zs - L - 0.01), (0.070, zs - 0.004, zs - L), (0.135, zs - 0.003, zs - L), (w, zs, zs - L + 0.015)]
        _cloth(dm, G, cols, mat, (0.0, 0.30, 1.0), 0.030, 0.012, k, 0.14); return w + 0.02
    # towel or sheet over the pole: one sheet with both its sides
    w, La, Lb = {"towel": (0.17, 0.36, 0.42), "bath": (0.31, 0.62, 0.68), "sheet": (0.62, 0.96, 0.84)}[kind]; La *= r.uniform(0.92, 1.08); Lb *= r.uniform(0.90, 1.10); n = {"towel": 5, "bath": 8, "sheet": 13}[kind]
    if r.random() < 0.5:
        La, Lb = Lb, La
    prof = [(-0.050, -Lb), (-0.036, -Lb * 0.5), (-0.019, -0.012), (0.0, 0.0185), (0.019, -0.012), (0.036, -La * 0.5), (0.050, -La)]; amp = {0: 0.019, 1: 0.010, 5: 0.010, 6: 0.019}
    P = [[F.P(a + (-w + 2 * w * i / (n - 1)) * (1.0 - 0.03 * amp.get(j, 0.0) / 0.019), z + zz + (0.012 * math.sin(1.1 * i + k) if j in (0, 6) else 0.0), d + dd + amp.get(j, 0.0) * (math.sin(2.2 * i + k + (j > 3) * 2.2) + 0.4 * math.sin(0.9 * i + 2 * k))) for j, (dd, zz) in enumerate(prof)] for i in range(n)]
    for i in range(n - 1):
        for j in range(6):
            q = [P[i][j], P[i + 1][j], P[i + 1][j + 1], P[i][j + 1]]; dm.poly(q, mat); dm.poly(q[::-1], mat)
    for s in (-1, 1):
        x = a + s * w * 0.8; fbox(dm, F, x - 0.006, x + 0.006, z - 0.040, z + 0.036, d - 0.026, d + 0.026, hm, skip_back=False)
    return w + 0.02


def _peg_frame(dm, F, a, z, d, r, colours, empty=False):
    """Square hanger with pegs (ピンチハンガー): frame on four cords; socks, face towels and small wash under it, or nothing when it has been taken in (it stays folded)."""
    m = r.choice(("IW_Bldg_F8Blue", "IW_Bldg_PotWhite", "IW_Bldg_F8Stainless")); t = r.uniform(-0.25, 0.25); G = turned_frame(F, a, d, t); w, h = 0.33, (0.15 if not empty else 0.020); zf = z - 0.23
    lay_pipe(dm, [G.P(-0.020, z + 0.004, 0), G.P(0.0, z + 0.024, 0), G.P(0.020, z + 0.004, 0), G.P(0.0, z - 0.045, 0)], 0.0035, m, 3)
    for sx in (-1, 1):
        for sy in (-1, 1):
            lay_pipe(dm, [G.P(0, z - 0.045, 0), G.P(sx * w, zf, sy * h)], 0.0014, m, 3)
        fbox(dm, G, sx * w - 0.007, sx * w + 0.007, zf - 0.008, zf + 0.008, -h, h, m, skip_back=False); fbox(dm, G, -w, w, zf - 0.008, zf + 0.008, sx * h - 0.007, sx * h + 0.007, m, skip_back=False)
    if empty:
        return w + 0.02
    x = -w + 0.05
    while x < w - 0.02:
        for y in (-h, h):
            if r.random() < 0.20:
                continue
            c = colours[int(r.random() * len(colours))]; u = r.random(); hw, L = (0.040, r.uniform(0.18, 0.30)) if u < 0.62 else ((0.085, r.uniform(0.22, 0.34)) if u < 0.85 else (0.065, 0.16))
            fbox(dm, G, x - 0.005, x + 0.005, zf - 0.050, zf - 0.008, y - 0.007, y + 0.007, m, skip_back=False); z0 = zf - 0.040; b = 0.012 * math.sin(9 * x + y)
            q = [G.P(x - hw, z0, y), G.P(x + hw, z0, y), G.P(x + hw * 0.94, z0 - L, y + b), G.P(x - hw * 0.94, z0 - L + 0.008, y - b)]
            dm.poly(q, c); dm.poly(q[::-1], c)
        x += r.uniform(0.10, 0.16)
    return w + 0.02


def hang_laundry(dm, F, a0, a1, zl, d, v, clear=0.0):
    """The washing of one household on a pole at height zl (its middle), distance d: 4 to 14 pieces of several forms and lengths, unevenly spaced, some hangers empty; clear = free room on both sides of the
    pole: where there is some, half of the hangers hang across it, as in a wardrobe. Four
    of five households take it in before the evening (IW_Bldg_ClothDay*), what stays are the empty hangers and the folded peg frame."""
    a, room = a0 + 0.1, a1 - a0 - 0.2                  # the draws of the U2 row stay as they were
    while a < a1 - 0.3:
        k = v.random(); v.random()
        if k < 0.4:
            w = 0.30 + 0.15 * v.random(); v.random(); a += w + 0.08 + 0.1 * v.random()
        elif k < 0.8:
            a += 0.52 + 0.1 * v.random()
        else:
            for _ in range(8):
                if v.random() < 0.75:
                    v.random()
            a += 0.52
        FILL["laundry_items"] += 1
    r = own_rng("laundry", round(a0, 2), round(zl, 2), round(d, 2)); late = r.random() < 0.18; pre = "IW_Bldg_Cloth" if late else "IW_Bldg_ClothDay"
    pal = [pre + c for c in (LINE_LATE if late else LINE_DAY)]
    if not late:                                       # one loud piece at most, and each house leans to one tone
        lean = r.choice(("White", "Navy", "Grey", "White")); pal += [pre + lean] * 3
    kinds = r.choice((("tee", "tee", "shirt", "towel", "towel", "trousers", "pegs"), ("bath", "bath", "towel", "tee", "vest", "pegs"), ("sheet", "tee", "small", "small", "bath", "pegs"),
                      ("shirt", "shirt", "shirt", "trousers", "towel", "vest"), ("tee", "small", "small", "towel", "pegs", "tee")))
    wide = {"tee": 0.32, "small": 0.24, "vest": 0.22, "shirt": 0.31, "trousers": 0.22, "towel": 0.19, "bath": 0.33, "sheet": 0.64, "pegs": 0.36}; a = a0 + r.uniform(0.02, 0.20); peg = False; last = None; across = r.random() < 0.55
    while a < a1 - 0.2:
        k = r.choice(kinds)
        if k == "sheet" and (last == "sheet" or room < 1.7):
            k = "towel"
        if k == "pegs" and peg:
            k = "tee"
        hw = wide[k] * (0.86 if k in ("tee", "shirt") else 1.0); turn = None         # shoulders may overlap a little: the hangers are turned
        if k in ("tee", "small", "vest", "shirt") and clear > 0.17 and (across if r.random() < 0.8 else r.random() < 0.3):
            turn = r.choice((-1, 1)) * min(r.uniform(0.95, 1.45), math.asin(min(0.99, clear / wide[k]))); hw = 0.045 + wide[k] * math.cos(turn) * 0.72
        if a + 2 * hw > a1:
            if a + 0.40 < a1:
                k, hw = "towel", 0.19
            else:
                break
        if k == "pegs":
            peg = True; _peg_frame(dm, F, a + hw, zl, d, r, [q for q in pal if not q.endswith("Red")])
        elif r.random() < 0.10 and k in ("tee", "shirt"):
            _hanger(dm, F, a + 0.06, zl, d, r.uniform(-0.9, 0.9), 0.19, "IW_Bldg_F8Blue"); hw = 0.10
        else:
            c = r.choice(pal) if k != "sheet" else pre + ("White" if r.random() < 0.7 else "Blue"); _garment(dm, F, a + hw, zl, d, k, c, r, turn)
            if c.endswith("Red"):
                pal = [q for q in pal if q != c]
        a += 2 * hw + (r.uniform(0.02, 0.10) if r.random() < 0.75 else r.uniform(0.20, 0.45)); last = k


def empty_line(dm, F, a0, a1, zl, d, r):
    """A pole from which the washing has been taken in: one to three empty hangers, sometimes the folded peg frame."""
    for k in range(r.randint(0, 3)):
        _hanger(dm, F, a0 + 0.2 + k * r.uniform(0.05, 0.14), zl, d, r.uniform(-1.0, 1.0), 0.19, r.choice(("IW_Bldg_F8Blue", "IW_Bldg_PotWhite", "IW_Bldg_F8Stainless")))
    if r.random() < 0.35 and a1 - a0 > 1.4:
        _peg_frame(dm, F, a1 - 0.45, zl, d, r, (), empty=True)


# =============================================================================================== dish and aerial
def bs_dish(dm, F, a, z, d, v):
    """BS satellite dish 0.45 m: hollow reflector with a rim, arm with its receiver, tilting mount on a clamp post, cable to the wall; aimed SW, 38 deg up."""
    FILL["dishes"] += 1
    az = math.radians(BS_AZIMUTH)
    dl = world_to_local_dir(math.sin(az), math.cos(az))
    el = math.radians(38.0)
    ax = norm((dl[0] * math.cos(el), dl[1] * math.cos(el), math.sin(el)))     # dish axis (towards the satellite)
    base = F.P(a, z, d); m = "IW_Bldg_DishWhite"
    lay_pipe(dm, [add(base, (0, 0, -0.14)), add(base, (0, 0, 0.33))], 0.0165, GALV, 6, caps=(True, True)); fbox(dm, F, a - 0.035, a + 0.035, z - 0.10, z - 0.02, d - 0.030, d + 0.026, GALV, skip_back=False)
    c = add(base, (0, 0, 0.42)); e1 = norm(cross(ax, Z)); e2 = norm(cross(e1, ax)); n = 12
    ring = lambda q, s: [add(add(c, mul(ax, s)), add(mul(e1, 0.225 * q * math.cos(2 * math.pi * i / n)), mul(e2, 0.25 * q * math.sin(2 * math.pi * i / n)))) for i in range(n)]
    R0, R1, R2 = ring(1.0, 0.0), ring(0.62, -0.030), sub(c, mul(ax, 0.050)); Q0, Q1 = ring(1.02, -0.012), ring(0.45, -0.056)
    for i in range(n):
        j = (i + 1) % n; o = norm(sub(mul(add(R0[i], R0[j]), 0.5), c))
        dm.poly_n([R0[i], R0[j], R1[j], R1[i]], norm(add(mul(o, -0.3), ax)), m); dm.poly_n([R1[i], R1[j], R2], ax, m)
        dm.poly_n([R0[i], R0[j], Q0[j], Q0[i]], o, m); dm.poly_n([Q0[i], Q0[j], Q1[j], Q1[i]], norm(add(mul(o, 0.3), mul(ax, -1))), m)
    dm.poly_n(Q1, mul(ax, -1), m)
    lnb = add(add(c, mul(ax, 0.30)), mul(e2, -0.17)); foot = add(sub(c, mul(e2, 0.235)), mul(ax, -0.02))
    lay_pipe(dm, [sub(foot, mul(ax, 0.05)), lnb], 0.010, m, 4, caps=(True, True))
    t = norm(sub(add(c, mul(ax, -0.02)), lnb)); collar(dm, sub(lnb, mul(t, 0.055)), add(lnb, mul(t, 0.030)), 0.024, "IW_Bldg_F8White", 8); collar(dm, add(lnb, mul(t, 0.030)), add(lnb, mul(t, 0.052)), 0.030, "IW_Bldg_F8Beige", 8)
    back = sub(c, mul(ax, 0.070)); lay_pipe(dm, [add(base, (0, 0, 0.24)), add(base, (0, 0, 0.36)), back], 0.022, GALV, 6, caps=(True, True))
    # cable: from the receiver along the arm, round the post, then to the wall behind (over the floor of a balcony, or straight in)
    q = [sub(lnb, mul(t, 0.05)), add(foot, (0, 0, -0.05)), add(base, (0, 0, 0.05))]
    if d > 0.45:
        q += [F.P(a + 0.05, z - 0.45, d - 0.05), F.P(a + 0.09, z - 1.06, d - 0.09), F.P(a + 0.14, z - 1.075, d * 0.5), F.P(a + 0.12, z - 1.06, 0.03), F.P(a + 0.12, z - 0.86, 0.012), F.P(a + 0.12, z - 0.86, 0.0)]
    else:
        q += [F.P(a + 0.03, z - 0.18, d * 0.8), F.P(a + 0.10, z - 0.26, 0.03), F.P(a + 0.16, z - 0.14, 0.02), F.P(a + 0.16, z - 0.14, 0.0)]
    lay_cable(dm, q, 0.0036, CABLE)


def roof_at(mb, x, y, lo=2.0):
    """Height of the uppermost face of mb over the point (x, y), or None."""
    best = None
    for f in mb.F:
        P = [mb.V[i] for i in f]
        if max(p[0] for p in P) < x or min(p[0] for p in P) > x or max(p[1] for p in P) < y or min(p[1] for p in P) > y or max(p[2] for p in P) < lo:
            continue
        n = cross(sub(P[1], P[0]), sub(P[2], P[0])); ins = False
        for k in range(len(P)):
            a, b = P[k], P[k - 1]
            if (a[1] > y) != (b[1] > y) and x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0]:
                ins = not ins
        L = math.sqrt(dot(n, n))
        if not ins or L < 1e-9 or abs(n[2]) / L < 0.25:
            continue
        z = P[0][2] - (n[0] * (x - P[0][0]) + n[1] * (y - P[0][1])) / n[2]
        if z > lo and (best is None or z > best):
            best = z
    return best


def tv_antenna(mb, x, y, z0, rng):
    """UHF aerial on a mast over the roof (F4F8 4.1): a frame of four legs on the tiles, mast, boom with 14 elements and a mesh reflector, all aimed at the one transmitter
    of the region; four stays that end on the roof; the cable down the mast, over the slope and under the eave into the wall. Old houses still carry the wide VHF aerial below."""
    h = 2.2 + rng.random() * 1.0; rng.random()                # both draws of the old aerial stay
    CTX.antenna = (x, y); dm = dmb(mb); r = own_rng("aerial"); m = "IW_Bldg_AluFrame"; h = min(h, 2.7)
    zr = roof_at(mb, x, y); zr = z0 - 0.3 if zr is None or abs(zr - z0) > 1.4 else zr; foot = zr + 0.16; top = zr + h; lean = (r.uniform(-0.025, 0.025), r.uniform(-0.025, 0.025))
    at = lambda z: (x + lean[0] * (z - foot), y + lean[1] * (z - foot), z)
    for k in range(4):                                        # roof frame
        t = math.pi / 4 + k * math.pi / 2; px, py = x + 0.26 * math.cos(t), y + 0.26 * math.sin(t); pz = roof_at(mb, px, py); pz = zr if pz is None or abs(pz - zr) > 0.4 else pz
        lay_pipe(dm, [(px, py, pz - 0.01), (x, y, foot + 0.05)], 0.012, GALV, 4)
    lay_pipe(dm, [at(foot), at(top)], 0.016, GALV, 6, caps=(False, True))
    b = math.radians(TV_AZIMUTH + r.uniform(-4, 4)); u = norm((*world_to_local_dir(math.sin(b), math.cos(b))[:2], 0.0)); s = (-u[1], u[0], 0.0)

    def rod(c, half, rr=0.0042):
        lay_pipe(dm, [sub(c, mul(s, half)), add(c, mul(s, half))], rr, m, 3)
    zb = top - 0.10; c0 = at(zb); L = r.choice((1.05, 1.35, 1.60)); n = {1.05: 9, 1.35: 12, 1.60: 15}[L]; tail = add(c0, mul(u, -0.32)); lay_pipe(dm, [tail, add(tail, mul(u, L))], 0.0085, m, 4, caps=(True, True))
    for k in range(n):
        q = add(tail, mul(u, 0.30 + (L - 0.33) * k / (n - 1))); rod((q[0], q[1], q[2] + 0.010), 0.150 - 0.035 * k / (n - 1))
    collar(dm, add(add(tail, mul(u, 0.20)), (0, 0, -0.030)), add(add(tail, mul(u, 0.20)), (0, 0, 0.030)), 0.030, "IW_Bldg_SteelDark", 6); rod(add(tail, mul(u, 0.20)), 0.135, 0.0070)
    for sg in (-1, 1):                                        # corner reflector
        for k in range(1, 4):
            rod(add(tail, add(mul(u, 0.02 + 0.045 * k), (0, 0, sg * 0.055 * k))), 0.17)
        lay_pipe(dm, [tail, add(tail, add(mul(u, 0.155), (0, 0, sg * 0.165)))], 0.0060, m, 3)
    if CTX.era in OLD and r.random() < 0.5:                   # VHF aerial, dead since 2011 and still up
        c1 = at(zb - 0.62); w = norm(add(mul(u, 0.95), mul(s, 0.3))); s1 = (-w[1], w[0], 0.0); lay_pipe(dm, [add(c1, mul(w, -0.75)), add(c1, mul(w, 0.75))], 0.0095, m, 4, caps=(True, True))
        for k in range(7):
            q = add(add(c1, mul(w, -0.72 + 0.24 * k)), (0, 0, 0.012)); hl = 0.78 - 0.055 * k; lay_pipe(dm, [sub(q, mul(s1, hl)), add(q, mul(s1, hl))], 0.0050, m, 3)
    za = foot + (top - foot) * 0.55; a0 = r.uniform(-0.12, 0.12)
    for k in range(4):                                        # stays
        t = math.pi / 4 + a0 + k * math.pi / 2
        for reach in (1.9, 1.6, 1.3, 1.0, 0.7):
            px, py = x + reach * math.cos(t), y + reach * math.sin(t); pz = roof_at(mb, px, py)
            if pz is not None and zr - 1.6 < pz < zr + 0.3:
                lay_pipe(dm, [at(za), (px, py, pz)], 0.0022, GALV, 3); break
    # cable: the way down the slope that ends over a wall of this house
    best = None
    for F, w0, w1 in wall_pieces(mb):
        a = dot(sub((x, y, 0.0), F.o), F.r); dd = dot(sub((x, y, 0.0), F.o), F.n)
        if w1 > zr - 3.2 and 0.1 < a < F.L - 0.1 and dd < 0 and (best is None or -dd < best[0]):
            best = (-dd, F, a, w1)
    pts = [add(at(zb - 0.02), mul(u, -0.10)), at(zb - 0.16)]; pts += [(p[0] + 0.022, p[1], p[2]) for p in (at(za), at(foot + 0.10))]
    if best is not None:
        run, F, a, w1 = best; q = []; k = 1
        while k * 0.4 < run + 1.0:
            p = (x + F.n[0] * 0.4 * k, y + F.n[1] * 0.4 * k); z = roof_at(mb, *p)
            if z is None or z > zr + 0.3:
                break
            q.append((p[0], p[1], z + 0.012)); k += 1
        if len(q) > 1 and dot(sub(q[-1], F.o), F.n) > -0.1:
            e = q[-1]; out = dot(sub(e, F.o), F.n) + 0.16; keep = q[::2] + ([e] if len(q) % 2 == 0 else [])
            pts += keep + [F.P(a, e[2] - 0.03, out), F.P(a, e[2] - 0.22, out), F.P(a, min(w1 - 0.06, e[2] - 0.16), 0.012), F.P(a, min(w1 - 0.06, e[2] - 0.16) - 0.10, 0.008), F.P(a, min(w1 - 0.06, e[2] - 0.16) - 0.12, 0.0)]
    lay_cable(dm, pts, 0.0040, CABLE)


# =============================================================================================== water
def drain_pipe(dm, F, a, z_top):
    """Waste pipe (R§2.6 back-wall plumbing). Low: outlet of a sink, 50 mm, bent into the ground beside its concrete trap. Tall: stack from the upper floor with clips and sockets."""
    FILL["drain_pipes"] += 1; r = own_rng("drain", round(a, 2)); m = "IW_Bldg_PipeGrey" if r.random() < 0.75 else "IW_Bldg_PipeIvory"; low = z_top < 1.2; rr = 0.025 if low else 0.041; d = rr + 0.030
    lay_pipe(dm, [F.P(a, z_top, 0.0), F.P(a, z_top, d), F.P(a, -0.05, d)], rr, m, 8, bend=rr * 1.5)
    collar(dm, F.P(a, z_top, 0.0), F.P(a, z_top, 0.010), rr * 1.8, "IW_Bldg_F8Beige", 8)
    z = 0.42 if low else 0.7
    while z < z_top - 0.15:
        clip_on(dm, F, a, z, d + rr + 0.004, rr + 0.006, GALV); z += 1.25
    z = 0.12
    while z < z_top - 0.3:
        collar(dm, F.P(a, z, d), F.P(a, z + 0.05, d), rr * 1.16, m, 8); z += 2.4
    hung(F).append((a - 0.16, a + 0.16, 0.0, z_top + 0.06) if low else (a - rr - 0.02, a + rr + 0.02, 0.0, z_top + 0.06))
    if low:
        c = F.P(a, 0.0, 0.24); n = 10; ring = lambda q, z_: [(c[0] + q * math.cos(2 * math.pi * i / n), c[1] + q * math.sin(2 * math.pi * i / n), z_) for i in range(n)]
        R = [ring(0.150, -0.02), ring(0.145, 0.030), ring(0.112, 0.030), ring(0.110, 0.022)]
        for A, B in zip(R[:-1], R[1:]):
            for i in range(n):
                j = (i + 1) % n; o = norm(sub(mul(add(A[i], A[j]), 0.5), c)); dm.poly_n([A[i], A[j], B[j], B[i]], norm((o[0], o[1], 0.0)) if A is R[0] else (Z if A is R[1] else norm((-o[0], -o[1], 0.2))), "IW_Bldg_F8Concrete")
        dm.poly_n(R[3], Z, "IW_Bldg_PipeGrey")
    stain(F, a, 0.0, 0.3, "drain")


def water_heater_tank(mb, F, a):
    """Slim heat-pump water heater (エコキュート 薄型): tank 0.65 x 0.45 x 1.85 on feet, its lagged pipes with their stop cocks, the overflow, on a concrete slab."""
    dm = dmb(mb)
    FILL["water_heaters"] += 1
    fbox(dm, F, a - 0.42, a + 0.42, -0.02, 0.045, 0.0, 0.60, "IW_Bldg_F8Concrete")
    for x in (a - 0.26, a + 0.20):
        for dd in (0.05, 0.36):
            fbox(dm, F, x, x + 0.06, 0.045, 0.085, dd, dd + 0.08, GALV, skip_back=False)
    bevel_slab(dm, F, a - 0.325, a + 0.325, 0.08, 1.93, 0.02, 0.47, "IW_Bldg_ACBody", bev=0.02)
    frect(dm, F, a - 0.12, a + 0.12, 1.35, 1.55, 0.474, "IW_Bldg_SteelGrey")
    fbox(dm, F, a - 0.305, a + 0.305, 0.095, 0.385, 0.470, 0.476, "IW_Bldg_ACBody")
    for k, dx in enumerate((-0.18, -0.10, -0.02)):
        rr, m = ((0.021, "IW_Bldg_F8Foam"), (0.021, "IW_Bldg_F8Foam"), (0.013, "IW_Bldg_PipeGrey"))[k]
        lay_pipe(dm, [F.P(a + dx, 0.24, 0.47), F.P(a + dx, 0.24, 0.535), F.P(a + dx, 0.0, 0.535)], rr, m, 6, bend=0.025)
        fbox(dm, F, a + dx - 0.006, a + dx + 0.006, 0.150, 0.162, 0.555, 0.590, "IW_Bldg_F8Blue" if k else "IW_Bldg_SteelDark", skip_back=False)
    hung(F).append((a - 0.42, a + 0.42, 0.0, 1.95))


# =============================================================================================== a believable whole for one wall
def gas_bottles(mb, F, a, r):
    """Two 50 kg gas cylinders (1.25 m high, 0.37 across) on a slab, chained to the wall, with the regulator over them: houses without town gas."""
    dm = dmb(mb); m = "IW_Bldg_SteelGrey"
    fbox(dm, F, a - 0.44, a + 0.44, -0.02, 0.05, 0.0, 0.46, "IW_Bldg_F8Concrete"); n = 12
    for s in (-1, 1):
        c = F.P(a + s * 0.205, 0.0, 0.225); ring = lambda q, z: [(c[0] + q * math.cos(2 * math.pi * i / n), c[1] + q * math.sin(2 * math.pi * i / n), z) for i in range(n)]
        R = [ring(0.165, 0.052), ring(0.165, 0.110), ring(0.182, 0.135), ring(0.182, 1.030), ring(0.135, 1.120), ring(0.060, 1.150)]
        for k, (A, B) in enumerate(zip(R[:-1], R[1:])):
            for i in range(n):
                j = (i + 1) % n; o = (math.cos(2 * math.pi * (i + 0.5) / n), math.sin(2 * math.pi * (i + 0.5) / n), 0.0); dm.poly_n([A[i], A[j], B[j], B[i]], norm((o[0], o[1], (0.0, -0.8, 0.0, 1.0, 3.0)[k])), m)
        G = ring(0.105, 1.115); H = ring(0.105, 1.235)        # guard round the valve, open to the wall
        for i in range(n):
            j = (i + 1) % n; o = (math.cos(2 * math.pi * (i + 0.5) / n), math.sin(2 * math.pi * (i + 0.5) / n), 0.0)
            if dot(o, F.n) > -0.7:
                dm.poly_n([G[i], G[j], H[j], H[i]], o, m); dm.poly_n([G[i], G[j], H[j], H[i]], mul(o, -1), m)
        v = (c[0], c[1]); collar(dm, (*v, 1.150), (*v, 1.205), 0.016, "IW_Bldg_F8Beige", 6)
        lay_cable(dm, [(*v, 1.190), F.P(a + s * 0.19, 1.27, 0.14), F.P(a + s * 0.10, 1.40, 0.055), F.P(a + s * 0.045, 1.43, 0.055)], 0.0075, "IW_Bldg_SteelDark")
        fbox(dm, F, a + s * 0.205 - 0.075, a + s * 0.205 + 0.075, 0.66, 0.82, 0.4005, 0.4085, "IW_Bldg_F8White")           # plate without words
    bevel_slab(dm, F, a - 0.045, a + 0.045, 1.385, 1.475, 0.020, 0.095, "IW_Bldg_F8Galv", bev=0.012)
    lay_cable(dm, [F.P(a - 0.43, 0.90, 0.0), F.P(a - 0.40, 0.88, 0.26), F.P(a - 0.205, 0.86, 0.412), F.P(a + 0.205, 0.86, 0.412), F.P(a + 0.40, 0.88, 0.26), F.P(a + 0.43, 0.90, 0.0)], 0.0045, GALV)
    hung(F).append((a - 0.44, a + 0.44, 0.0, 1.50))
    return F.P(a, 1.385, 0.055)


def services(mb, F, base, fl=None, occ=None, want=None, dens=1.0):
    """What the rooms behind one side or back wall need, laid between its openings: hoods beside the bath and kitchen windows, the stack of an old toilet, waste pipes, a cooler
    with a long line for a room upstairs, a tap. Call it ONCE per wall, after windows, doors, meters and coolers of that wall. fl = floor heights; occ = your list of boxes
    (a0, a1, z0, z1): it is respected and added to; want = set of "hood" "stack" "waste" "cooler" "tap" "gas" (None = all); dens scales the optional ones."""
    seen = CTX.notes.setdefault("served", set()); key = _key(F)
    if key in seen or not fill_on():
        return []
    seen.add(key); r = own_rng("services", *key); era = CTX.era; dm = dmb(mb); occ = occ if occ is not None else []; ops = openings(mb, F); top = wall_top(mb, F, F.L / 2) or base + 5.4
    ask = lambda k: want is None or k in want; n0 = len(hung(F)); hv = hung(F); free = lambda *q: is_free(mb, F, *q, more=occ); old = era in OLD
    for a0, a1, z0, z1, kind in ops:
        up = z0 > base + 2.3
        if kind in ("wet", "kitchen") and ask("hood"):
            big = kind == "kitchen" and not up; w = 0.21 if big and old else 0.15; zt = min(z1 - 0.18, top - 0.45); side = (a1 + w + 0.08, a0 - w - 0.08) if r.random() < 0.5 else (a0 - w - 0.08, a1 + w + 0.08)
            a = next((q for q in side if free(q - w, q + w, zt - 0.12, zt + 0.32)), None)
            if a is not None:
                vent_hood(mb, F, a, zt, room="kitchen" if big else "wet"); FILL["vent_hoods"] += 1
        if kind == "wet" and not up and old and ask("stack") and r.random() < 0.6 * dens:
            a = upright(mb, F, (a0 - 0.14, a1 + 0.14, a0 - 0.30, a1 + 0.30), 0.10, 0.0, top - 0.12, more=occ)
            if a is not None:
                stack_pipe(mb, F, a, -0.02, min(top - 0.12, base + 2.75 if r.random() < 0.6 else top - 0.12), 0.030, "IW_Bldg_PipeGrey", "cowl")
        if kind in ("wet", "kitchen") and up and ask("waste"):
            a = upright(mb, F, ((a0 + a1) / 2, a0 + 0.1, a1 - 0.1, a0 - 0.18, a1 + 0.18, a0 - 0.4, a1 + 0.4), 0.11, 0.0, z0 - 0.25, more=occ)
            if a is not None:
                drain_pipe(dm, F, a, z0 - 0.30)
        if kind == "kitchen" and not up and ask("waste") and not any(h[3] < 1.3 and h[1] - h[0] < 0.4 and h[1] > a0 - 0.8 and h[0] < a1 + 0.8 for h in hv):
            a = upright(mb, F, ((a0 + a1) / 2 - 0.2, (a0 + a1) / 2 + 0.2, a0 + 0.1, a1 - 0.1), 0.10, 0.0, base + 0.28, more=occ)
            if a is not None and base > 0.18:
                drain_pipe(dm, F, a, base - 0.06 if base > 0.35 else base + 0.18)
    if ask("cooler") and r.random() < 0.55 * dens:
        rooms = [o for o in ops if o[4] in ("room", "floor") and o[2] > base + 2.0]
        for o in rooms[:2]:
            a = next((q for q in near_row(min(max(o[1] + 0.35, 0.7), F.L - 0.7), 0.25, 6) if 0.6 < q < F.L - 0.6 and free(q - 0.40, q + 0.52, 0.0, 0.75)), None)
            if a is not None:
                acunit(mb, F, a, 0.1); FILL["ac_units"] += 1; break
    if ask("tap") and r.random() < 0.45 * dens and not CTX.notes.get("tap"):
        a = next((q for q in [r.uniform(0.3, max(0.31, F.L - 0.3)) for _ in range(6)] if free(q - 0.06, q + 0.06, 0.0, 0.62)), None)
        if a is not None and tap_on_wall(mb, F, a, 0.52, r):
            CTX.notes["tap"] = True
    new = hv[n0:]; occ += new
    return new
