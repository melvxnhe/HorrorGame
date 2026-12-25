"""fittings.py - things that hang on or stand at a house: air conditioners, meters, vent hoods, pipes, lamps, plant pots, laundry, dishes, aerials, water heaters.
Contracts: Design/AssetQuality/buildings/MODULES.md."""
import math
import random

from .core import (CTX, FILL, M, MATERIALS, T, V, Z, add, bevel_slab, cross, dmb, dot, fbox, fill_on, frect, mul, norm, pipe4, sub, tube,
                   world_to_local_dir)
from .walls import free_spot

# U2 fill pass (Tools/world/fill/PLAN.md "buildings"): backs, balconies, summer facade fill, porch lamps, type J; mid-to-light albedo
M("IW_Bldg_PorchLamp", (0.92, 0.90, 0.84), None, None, 0.5, emission=(0.95, 0.72, 0.42), night=True,
  note="entrance / porch / gate / back-door lamp (門灯), lit only in the night scene (night_only_emission)")
M("IW_Bldg_LampFrost", (0.90, 0.89, 0.84), None, None, 0.5, note="gate lamp globe (unlit)")
M("IW_Bldg_PotTerracotta", (0.66, 0.43, 0.30), None, None, 0.2, note="plant pot, terracotta")
M("IW_Bldg_PotWhite", (0.80, 0.79, 0.76), None, None, 0.3, note="plant pot / planter, white plastic")
M("IW_Bldg_PlantLeaf", (0.40, 0.55, 0.28), None, None, 0.15, note="potted plant foliage (low-poly blob)")
M("IW_Bldg_PlantLeafDark", (0.30, 0.44, 0.24), None, None, 0.15)
M("IW_Bldg_ClothWhite", (0.82, 0.82, 0.80), None, None, 0.05, note="laundry: towels, shirts (light colours)")
M("IW_Bldg_ClothBlue", (0.62, 0.72, 0.84), None, None, 0.05)
M("IW_Bldg_ClothPink", (0.86, 0.70, 0.72), None, None, 0.05)
M("IW_Bldg_ClothYellow", (0.92, 0.86, 0.60), None, None, 0.05)
M("IW_Bldg_ClothGrey", (0.66, 0.67, 0.68), None, None, 0.05)
for q in ("White", "Blue", "Pink", "Yellow", "Grey"):     # the same colours for cloth that does not hang on a line (umbrellas, petals, the far backdrop): part of IW_Bldg_Parts
    M("IW_Bldg_Fabric" + q, MATERIALS["IW_Bldg_Cloth" + q]["color"][:3], None, None, 0.05)
M("IW_Bldg_DishWhite", (0.80, 0.80, 0.78), None, None, 0.4, note="BS satellite dish")
M("IW_Bldg_ACBody", (0.85, 0.84, 0.80), None, None, 0.3)
M("IW_Bldg_ACFront", (1, 1, 1), T("ACUnit"), None, 0.3)


def acunit(mb, F, a, z, d0=0.0, bracket=False):
    """AC outdoor unit 0.675 x 0.539 x 0.240 (R§2.6): fan opening as a real cavity (d 0.40) with grille bars on the left 2/3,
    valve cover on the right side, insulated pipe duct up the wall to a wall cap, feet or wall brackets."""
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
    # valve cover on the right side, pipe duct up the wall (R§2.6: 60-80 mm, ivory)
    fbox(dm, F, x1, x1 + 0.06, z + 0.04, z + 0.22, d0 + 0.05, d0 + 0.2, body, skip_back=False)
    zc = max(z + H + 0.35, 2.15 if z < 1.0 else z + H + 0.6)
    ad = free_spot(mb, F, [x1 + 0.1, x0 - 0.1], 0.1, z, zc + 0.1)
    if ad is None:
        ad, zc = x1 + 0.1, z + H + 0.2
    xs = x1 + 0.06 if ad > a else x0
    pipe4(dm, F.P(xs, z + 0.13, d0 + 0.12), F.P(ad, z + 0.13, 0.045), 0.07, "IW_Bldg_PipeIvory")
    pipe4(dm, F.P(ad, z + 0.09, 0.045), F.P(ad, zc, 0.045), 0.07, "IW_Bldg_PipeIvory")
    fbox(dm, F, ad - 0.06, ad + 0.06, zc - 0.03, zc + 0.09, 0.0, 0.06, "IW_Bldg_PipeIvory")      # wall cap
    tube(dm, [F.P(x0 + 0.05, z + 0.01, d0 + 0.1), F.P(x0 + 0.05, max(0.0, z - 0.4), d0 + 0.1)], 0.008, "IW_Bldg_SteelDark", sides=4)
    if bracket:
        for aa in (a - 0.25, a + 0.22):
            fbox(dm, F, aa, aa + 0.03, z - 0.05, z, 0, d0 + D + 0.04, "IW_Bldg_SteelGrey")
            pipe4(dm, F.P(aa + 0.015, z - 0.45, 0.0), F.P(aa + 0.015, z - 0.03, d0 + D), 0.025, "IW_Bldg_SteelGrey")
    elif z < 0.3:
        for aa in (a - 0.26, a + 0.2):   # plastic feet blocks
            fbox(dm, F, aa, aa + 0.08, 0.0, z, d0 + 0.01, fd - 0.01, "IW_Bldg_SteelDark")


def gas_meter(mb, F, a):
    """Gas water heater 24-go 0.35 x 0.53 x 0.17 at 1.0-1.53 m with pipes and pipe cover, gas meter 0.22 x 0.25 x 0.15 at
    0.75 m beside it (R§2.6)."""
    dm = dmb(mb)
    hz0, hz1 = 0.62, 1.15
    bevel_slab(dm, F, a - 0.175, a + 0.175, hz0, hz1, 0.0, 0.17, "IW_Bldg_ACBody", bev=0.012)
    frect(dm, F, a - 0.12, a + 0.12, hz1 - 0.08, hz1 - 0.04, 0.174, "IW_Bldg_SteelDark")          # exhaust grille (r3: 4 mm proud)
    frect(dm, F, a - 0.05, a + 0.05, hz0 + 0.16, hz0 + 0.22, 0.174, "IW_Bldg_SteelGrey")           # badge-less panel
    fbox(dm, F, a - 0.15, a + 0.15, 0.22, hz0, 0.0, 0.11, "IW_Bldg_ACBody")                        # pipe cover
    for k, dx in enumerate((-0.11, -0.04, 0.03, 0.1)):
        tube(dm, [F.P(a + dx, 0.22, 0.06), F.P(a + dx, 0.0, 0.06)], 0.012, "IW_Bldg_PipeGrey" if k % 2 else "IW_Bldg_SteelBrown", sides=5)
    am = a + 0.48
    fbox(dm, F, am - 0.11, am + 0.11, 0.62, 0.87, 0.0, 0.15, "IW_Bldg_SteelGrey")
    frect(dm, F, am - 0.06, am + 0.06, 0.76, 0.81, 0.154, "IW_Bldg_SteelDark")
    tube(dm, [F.P(am - 0.05, 0.62, 0.07), F.P(am - 0.05, 0.0, 0.07)], 0.014, "IW_Bldg_SteelDark", sides=5)
    tube(dm, [F.P(am + 0.05, 0.62, 0.07), F.P(am + 0.05, 0.45, 0.07), F.P(a + 0.1, 0.45, 0.07)], 0.012, "IW_Bldg_SteelDark", sides=5)


def elec_meter(mb, F, a, z=1.55):
    """Smart electricity meter in a grey box 0.22 x 0.30 x 0.12 at 1.55-1.85 m with a conduit up to the eave (R§2.6)."""
    dm = dmb(mb)
    bevel_slab(dm, F, a - 0.11, a + 0.11, z, z + 0.30, 0.0, 0.12, "IW_Bldg_SteelGrey", bev=0.01)
    frect(dm, F, a - 0.07, a + 0.07, z + 0.14, z + 0.24, 0.124, "IW_Bldg_SteelDark")   # r3: 4 mm proud of the box face
    tube(dm, [F.P(a, z + 0.30, 0.03), F.P(a, z + 0.75, 0.03)], 0.012, "IW_Bldg_PipeGrey", sides=5)


def vent_hood(mb, F, a, z):
    """Kitchen / bath vent hood 0.18 cube, hooded, at 1.8-2.2 m (R§2.6)."""
    dm = dmb(mb)
    fbox(dm, F, a - 0.09, a + 0.09, z, z + 0.18, 0.0, 0.16, "IW_Bldg_ACBody")
    fbox(dm, F, a - 0.1, a + 0.1, z + 0.18, z + 0.2, 0.0, 0.19, "IW_Bldg_ACBody", skip_back=False)
    dm.poly_n([F.P(a - 0.075, z - 0.003, 0.02), F.P(a + 0.075, z - 0.003, 0.02), F.P(a + 0.075, z - 0.003, 0.14),
                F.P(a - 0.075, z - 0.003, 0.14)], (0, 0, -1), "IW_Bldg_SteelDark")   # r3: 3 mm under the hood


BS_AZIMUTH = 225.0      # BS / CS dishes all point south-west (110 deg E satellites seen from Saitama), elevation ~38 deg


def faces_sw(F, min_dot=0.25):
    az = math.radians(BS_AZIMUTH)
    d = world_to_local_dir(math.sin(az), math.cos(az))
    return dot(F.n, d) > min_dot


def lamp_box(dm, F, a, z, lit_p=0.7, down=False):
    """Small wall lamp (門灯 / porch bracket lamp): steel back plate, frosted box 0.12 x 0.18 x 0.10; lit at night only
    (IW_Bldg_PorchLamp, night_only_emission) with probability lit_p, else the unlit frosted globe. down: ceiling downlight."""
    lit = V().random() < lit_p
    gm = "IW_Bldg_PorchLamp" if lit else "IW_Bldg_LampFrost"
    FILL["porch_lamps"] += 1
    FILL["porch_lamps_lit"] += int(lit)
    if down:   # downlight under a canopy: z is the canopy underside
        fbox(dm, F, a - 0.07, a + 0.07, z - 0.05, z - 0.004, 0.25, 0.39, gm, skip_back=False)
        return
    fbox(dm, F, a - 0.05, a + 0.05, z - 0.02, z + 0.22, 0.0, 0.025, "IW_Bldg_SteelDark")
    bevel_slab(dm, F, a - 0.06, a + 0.06, z, z + 0.18, 0.025, 0.125, gm, bev=0.01)
    fbox(dm, F, a - 0.065, a + 0.065, z + 0.18, z + 0.205, 0.02, 0.135, "IW_Bldg_SteelDark", skip_back=False)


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
            return
    if z_canopy is not None:
        lamp_box(dm, F, a_door, z_canopy, down=True)


def pot_plant(dm, F, a, z, d, v):
    """Plant pot (8-gon frustum, r 0.10-0.16) with a low-poly foliage blob or a tall plant."""
    FILL["pots"] += 1
    r = 0.10 + 0.06 * v.random()
    h = 0.16 + 0.14 * v.random()
    c = F.P(a, z, d)
    pm = "IW_Bldg_PotTerracotta" if v.random() < 0.55 else "IW_Bldg_PotWhite"
    n = 8
    ring = lambda rr, zz: [(c[0] + rr * math.cos(2 * math.pi * i / n), c[1] + rr * math.sin(2 * math.pi * i / n), zz) for i in range(n)]
    lo, hi = ring(r * 0.78, z), ring(r, z + h)
    for i in range(n):
        j = (i + 1) % n
        dm.poly_n([lo[i], lo[j], hi[j], hi[i]], norm((math.cos(2 * math.pi * (i + 0.5) / n), math.sin(2 * math.pi * (i + 0.5) / n), 0.0)), pm)
    soil = ring(r * 0.94, z + h - 0.025)
    dm.poly_n(soil, Z, "IW_Bldg_SteelBrown")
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


CLOTH = ("IW_Bldg_ClothWhite", "IW_Bldg_ClothWhite", "IW_Bldg_ClothBlue", "IW_Bldg_ClothPink", "IW_Bldg_ClothYellow", "IW_Bldg_ClothGrey")


def hang_laundry(dm, F, a0, a1, zl, d, v):
    """Laundry on a pole at height zl, distance d: towels folded over the pole, shirts on hangers, a square pinch hanger."""
    a = a0 + 0.1
    while a < a1 - 0.3:
        k = v.random()
        cm = CLOTH[int(v.random() * len(CLOTH))]
        if k < 0.4:     # towel over the pole: thin slab both sides of the pole
            w = 0.30 + 0.15 * v.random(); L = 0.30 + 0.25 * v.random()
            for sg in (-1, 1):
                fbox(dm, F, a, a + w, zl - L, zl + 0.012, d + sg * 0.018 - 0.004, d + sg * 0.018 + 0.004, cm, skip_back=False)
            fbox(dm, F, a, a + w, zl + 0.012, zl + 0.02, d - 0.022, d + 0.022, cm, skip_back=False)
            a += w + 0.08 + 0.1 * v.random()
        elif k < 0.8:   # shirt on a hanger: hook, shoulders, body (both faces)
            w = 0.46
            ac = a + w / 2
            fbox(dm, F, ac - 0.004, ac + 0.004, zl - 0.06, zl + 0.03, d - 0.004, d + 0.004, "IW_Bldg_SteelGrey", skip_back=False)
            zt = zl - 0.06
            pts = [(ac - 0.07, zt), (ac + 0.07, zt), (ac + w / 2, zt - 0.06), (ac + w / 2, zt - 0.22), (ac + 0.17, zt - 0.22),
                   (ac + 0.17, zt - 0.66), (ac - 0.17, zt - 0.66), (ac - 0.17, zt - 0.22), (ac - w / 2, zt - 0.22), (ac - w / 2, zt - 0.06)]
            for dd, nn in ((d + 0.004, F.n), (d - 0.004, mul(F.n, -1))):   # shoulders 0-1-2-3-8-9, body 7-4-5-6 (no overlap)
                for tri in ((0, 1, 2), (0, 2, 9), (9, 2, 3), (9, 3, 8), (7, 4, 5), (7, 5, 6)):
                    dm.poly_n([F.P(pts[i][0], pts[i][1], dd) for i in tri], nn, cm)
            a += w + 0.06 + 0.1 * v.random()
        else:           # square pinch hanger with small items
            w = 0.42
            fbox(dm, F, a, a + w, zl - 0.14, zl - 0.12, d - 0.2, d + 0.2, "IW_Bldg_PotWhite", skip_back=False)
            fbox(dm, F, a + w / 2 - 0.005, a + w / 2 + 0.005, zl - 0.12, zl + 0.02, d - 0.005, d + 0.005, "IW_Bldg_PotWhite", skip_back=False)
            for i in range(4):
                aa = a + 0.04 + i * 0.1
                for dd in (d - 0.12, d + 0.1):
                    if v.random() < 0.75:
                        fbox(dm, F, aa, aa + 0.08, zl - 0.36, zl - 0.14, dd - 0.003, dd + 0.003, CLOTH[int(v.random() * len(CLOTH))],
                             skip_back=False)
            a += w + 0.1
        FILL["laundry_items"] += 1


def bs_dish(dm, F, a, z, d, v):
    """BS satellite dish 0.45 m (offset reflector as a shallow 8-gon cone), LNB arm, clamp post; reflector aimed SW / up."""
    FILL["dishes"] += 1
    az = math.radians(BS_AZIMUTH)
    dl = world_to_local_dir(math.sin(az), math.cos(az))
    el = math.radians(38.0)
    ax = norm((dl[0] * math.cos(el), dl[1] * math.cos(el), math.sin(el)))     # dish axis (towards the satellite)
    base = F.P(a, z, d)
    fbox(dm, F, a - 0.02, a + 0.02, z, z + 0.32, d - 0.02, d + 0.02, "IW_Bldg_SteelGrey", skip_back=False)   # clamp post
    c = add(base, (0, 0, 0.42))
    e1 = norm(cross(ax, Z)); e2 = norm(cross(e1, ax))
    rim = [add(c, add(mul(e1, 0.225 * math.cos(2 * math.pi * i / 10)), mul(e2, 0.25 * math.sin(2 * math.pi * i / 10)))) for i in range(10)]
    apex = sub(c, mul(ax, 0.06))
    for i in range(10):
        j = (i + 1) % 10
        mid = norm(add(sub(rim[i], c), sub(rim[j], c)))
        dm.poly_n([rim[i], rim[j], apex], norm(add(mul(mid, -0.3), ax)), "IW_Bldg_DishWhite")         # face
        dm.poly_n([rim[j], rim[i], apex], norm(add(mul(mid, 0.3), mul(ax, -1))), "IW_Bldg_DishWhite")  # back
    pipe4(dm, sub(c, mul(e2, 0.24)), add(add(c, mul(ax, 0.36)), mul(e2, -0.08)), 0.018, "IW_Bldg_SteelGrey")   # LNB arm
    lnb = add(add(c, mul(ax, 0.36)), mul(e2, -0.08))
    pipe4(dm, lnb, add(lnb, mul(ax, -0.09)), 0.05, "IW_Bldg_DishWhite")
    pipe4(dm, add(base, (0, 0, 0.30)), sub(c, mul(ax, 0.03)), 0.03, "IW_Bldg_SteelGrey")


def drain_pipe(dm, F, a, z_top):
    """Grey 50 mm drain from a kitchen / bath outlet down into the ground (R§2.6 back-wall plumbing)."""
    FILL["drain_pipes"] += 1
    tube(dm, [F.P(a, z_top, 0.0), F.P(a, z_top, 0.07), F.P(a, -0.05, 0.07)], 0.025, "IW_Bldg_PipeGrey", sides=6)
    for zz in (0.5, z_top - 0.3):
        if zz > 0.3:
            fbox(dm, F, a - 0.03, a + 0.03, zz, zz + 0.025, 0.0, 0.045, "IW_Bldg_PipeGrey")


def water_heater_tank(mb, F, a):
    """Slim heat-pump water heater (エコキュート 薄型): tank 0.65 x 0.45 x 1.85 on feet, heat-pump unit beside it, pipes."""
    dm = dmb(mb)
    FILL["water_heaters"] += 1
    fbox(dm, F, a - 0.30, a + 0.30, 0.0, 0.08, 0.04, 0.42, "IW_Bldg_SteelGrey", skip_back=False)
    bevel_slab(dm, F, a - 0.325, a + 0.325, 0.08, 1.93, 0.02, 0.47, "IW_Bldg_ACBody", bev=0.02)
    frect(dm, F, a - 0.12, a + 0.12, 1.35, 1.55, 0.474, "IW_Bldg_SteelGrey")
    for dx in (-0.18, -0.06):
        tube(dm, [F.P(a + dx, 0.30, 0.47), F.P(a + dx, 0.30, 0.52), F.P(a + dx, 0.0, 0.52)], 0.014, "IW_Bldg_PipeGrey", sides=5)


def tv_antenna(mb, x, y, z0, rng):
    """Old-style rooftop UHF (Yagi) antenna on a mast: a typical skyline detail of 1970s-90s houses."""
    h = 2.2 + rng.random() * 1.0
    CTX.antenna = (x, y)
    pipe4(mb, (x, y, z0), (x, y, z0 + h), 0.04, "IW_Bldg_AluFrame")
    ang = rng.random() * math.pi
    dx, dy = math.cos(ang), math.sin(ang)
    for k, zz in enumerate((h - 0.1, h - 0.55)):
        L = 1.6 - 0.3 * k
        pipe4(mb, (x - dx * L / 2, y - dy * L / 2, z0 + zz), (x + dx * L / 2, y + dy * L / 2, z0 + zz), 0.025, "IW_Bldg_AluFrame")
        for t in range(5):
            u = -L / 2 + L * t / 4
            px, py = x + dx * u, y + dy * u
            pipe4(mb, (px + dy * 0.22, py - dx * 0.22, z0 + zz), (px - dy * 0.22, py + dx * 0.22, z0 + zz), 0.015, "IW_Bldg_AluFrame")
    for sx in (-1, 1):   # guy wires as thin struts
        pipe4(mb, (x, y, z0 + h * 0.7), (x + sx * 0.9, y + 0.5, z0 - 0.3), 0.012, "IW_Bldg_SteelDark")
