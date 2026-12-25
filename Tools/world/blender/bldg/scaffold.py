"""scaffold.py - the steel scaffolding with its net round a building that is being repainted (W§3.5). Contracts: Design/AssetQuality/buildings/MODULES.md.

A wedge scaffold (kusabi-shiki) by its real kit (research F6 section 6): standards of 48.6 mm with a pocket ring every 475 mm on jack bases and sole boards, ledgers of 42.7 mm
with wedge heads, bays of 1829 mm closed by one of the shorter lengths, lifts of 1900 mm, one steel plank of 490 mm per bay that hangs on hooks, rails at 475 and 950 mm, toe
boards, zigzag braces at the ends, ties to the slab edges, a stair of light metal in one bay. Outside hangs one skin of net sheets, one bay wide, edge to edge, tied to the
standards through eyelets every 450 mm; it ends at one straight edge, behind it the scaffold stands open. The lowest lift is higher than the others and has neither foot
ledgers nor planks: the shop under it stays open and its sign can be read."""
from .core import M, T, Fa, add, dmb, fbox, frect, mul, own_rng, pipe4, tube

M("IW_Bldg_ScaffoldNet", (1, 1, 1), T("ScaffoldNet"), None, 0.05, cutout=True, tiling=(0.5, 0.5))
M("IW_Bldg_ScaffoldTube", (0.62, 0.64, 0.65), None, None, 0.42, 0.45, finish="galvanised")
M("IW_Bldg_ScaffoldTubeOld", (0.47, 0.48, 0.47), None, None, 0.30, 0.30, finish="galvanised", note="the same tubes, years in the rain")
M("IW_Bldg_ScaffoldPlank", (0.60, 0.61, 0.61), None, None, 0.35, 0.35, finish="galvanised", note="steel planks and toe boards")
M("IW_Bldg_ScaffoldSole", (0.40, 0.34, 0.26), None, None, 0.05, finish="wood", note="boards under the jack bases")
M("IW_Bldg_ScaffoldWedge", (0.50, 0.47, 0.38), None, None, 0.30, 0.35, finish="galvanised", note="wedge heads, clamps, base plates: yellow zinc")
M("IW_Bldg_NetHem", (0.115, 0.125, 0.12), None, None, 0.1, finish="cloth", note="seams and hems of the scaffold net")
M("IW_Bldg_NetCord", (0.74, 0.72, 0.62), None, None, 0.1, finish="cloth", note="cords that tie the net")
M("IW_Bldg_SafetyYellow", (0.93, 0.74, 0.12), None, None, 0.25, finish="plastic")
M("IW_Bldg_SafetyGreen", (0.10, 0.45, 0.28), None, None, 0.25, finish="plastic", note="cross of the works safety sign")
M("IW_Bldg_SiteBoard", (0.90, 0.90, 0.88), None, None, 0.3, finish="steel_paint", note="white notice boards and panels of a building site, no writing")
M("IW_Bldg_SiteBoardGrey", (0.55, 0.56, 0.57), None, None, 0.2, finish="paper", note="rows of small writing nobody can read")
M("IW_Bldg_SheetBlue", (0.16, 0.34, 0.62), None, None, 0.3, finish="cloth")

BAYS = (1.829, 1.524, 1.219, 0.914, 0.61)      # lengths of the ledgers of the kit
LIFT, WIDTH = 1.90, 0.61
IN = 0.30               # inner standards before the slab edge
FIRST = 3.05            # first deck: over the shop's sign (2.28 to 2.82 m, seen from the other pavement)
RT, RL = 0.0243, 0.0213     # standard, ledger


def _bays(L):
    """Places of the standards along a run of length L: as many bays of 1829 as fit, closed by the length that comes nearest."""
    n = int((L - 0.55) // BAYS[0]); at = [i * BAYS[0] for i in range(n + 1)]; rest = L - at[-1]
    if rest > 0.3:
        at.append(at[-1] + min(BAYS, key=lambda q: abs(q - rest)))
    return at


def _standard(mb, F, a, d, top, sole, rings, r, sleeve=False):
    """A standard: its foot (what one walks into) belongs to the house, the rest to the small parts."""
    dm = dmb(mb); z0 = 0.045 if sole else 0.006
    old = "IW_Bldg_ScaffoldTubeOld" if r.random() < 0.4 else "IW_Bldg_ScaffoldTube"
    jack = 0.16 + 0.10 * r.random()
    di = d - (0.17 if d > 0.5 else 0.048)                                     # the inner row keeps clear of what stands before the house (the notice board)
    if sole:
        s = r.uniform(-0.04, 0.04)
        fbox(dm, F, a - 0.12 + s, a + 0.12 + s, 0.0, 0.038, di, d + 0.17, "IW_Bldg_ScaffoldSole", skip_back=False, extra_skip=[(0, 0, -1)])
    fbox(dm, F, a - 0.07, a + 0.07, z0 - 0.007, z0, max(di, d - 0.07), d + 0.07, "IW_Bldg_ScaffoldWedge", skip_back=False, extra_skip=[(0, 0, -1)])
    tube(dm, [F.P(a, z0, d), F.P(a, z0 + jack, d)], 0.017, "IW_Bldg_ScaffoldWedge", sides=5)
    fbox(dm, F, a - 0.075, a + 0.075, z0 + jack - 0.030, z0 + jack - 0.012, d - 0.014, d + 0.014, "IW_Bldg_ScaffoldWedge", skip_back=False)      # nut with its two wings
    zf = z0 + jack - 0.02
    tube(mb, [F.P(a, zf, d), F.P(a, 2.90, d)], RT, old, sides=6)
    tube(dm, [F.P(a, 2.90, d), F.P(a, top, d)], RT, "IW_Bldg_ScaffoldTube" if r.random() < 0.6 else old, sides=5 if rings > 3.5 else 3)
    z = zf + 0.10
    while z < rings:                                                         # pocket rings of the kit
        m = "IW_Bldg_ScaffoldWedge" if r.random() < 0.3 else old
        if d > 0.5 or z > 1.6:                                               # the inner row stands behind the outer one: its low rings nobody sees
            fbox(dm, F, a - 0.041, a + 0.041, z, z + 0.034, d - 0.041, d + 0.041, m, skip_back=False, extra_skip=[(0, 0, 1)] if z > 2.0 else [(0, 0, -1)])
        z += 0.475
    if r.random() < 0.8 and not sleeve:                                      # the owner's colours: two rings of paint
        tube(dm, [F.P(a, 1.23, d), F.P(a, 1.29, d)], RT + 0.0015, "IW_Bldg_FabricBlue", sides=6)
        if d > 0.5:
            tube(dm, [F.P(a, 1.30, d), F.P(a, 1.33, d)], RT + 0.0015, "IW_Bldg_FabricWhite", sides=6)
    if sleeve:                                                               # soft sleeve, yellow and black, where people walk through
        for k in range(8):
            tube(dm, [F.P(a, 0.42 + 0.18 * k, d), F.P(a, 0.42 + 0.18 * (k + 1), d)], 0.040, "IW_Bldg_SafetyYellow" if k % 2 == 0 else "IW_Bldg_SteelDark", sides=6,
                 caps=k in (0, 7))


def _ledger(dm, F, a0, a1, z, d, r, heads=True, mat=None):
    tube(dm, [F.P(a0 + RT, z, d), F.P(a1 - RT, z, d)], RL, mat or ("IW_Bldg_ScaffoldTubeOld" if r.random() < 0.35 else "IW_Bldg_ScaffoldTube"), sides=5 if heads else 3)      # behind the net: three sides
    if heads:                                                                # wedge head: a cast shoe round the ring, the wedge sticks out above
        for a, s in ((a0, 1), (a1, -1)):
            fbox(dm, F, min(a + s * 0.030, a + s * 0.085), max(a + s * 0.030, a + s * 0.085), z - 0.032, z + 0.032, d - 0.019, d + 0.019, "IW_Bldg_ScaffoldWedge", skip_back=False,
                 extra_skip=[mul(F.r, -s)])
            if d > 0.5:
                fbox(dm, F, min(a + s * 0.040, a + s * 0.056), max(a + s * 0.040, a + s * 0.056), z + 0.032, z + 0.105, d - 0.005, d + 0.005, "IW_Bldg_ScaffoldWedge", skip_back=False,
                     extra_skip=[(0, 0, -1), mul(F.r, -s), mul(F.r, s)])


def _transom(dm, F, a, z, mat):
    tube(dm, [F.P(a, z, IN + RT), F.P(a, z, IN + WIDTH - RT)], RL, mat, sides=4)


def _plank(dm, F, a0, a1, z, near):
    """Steel plank of 490 mm: from below one sees two folded edges, the cross ribs and the four hooks over the transoms."""
    m = "IW_Bldg_ScaffoldPlank"; c = IN + WIDTH / 2; d0, d1 = c - 0.245, c + 0.245; b0, b1 = a0 + 0.030, a1 - 0.030
    if not near:                                                             # behind the net: a plain board
        fbox(dm, F, b0, b1, z - 0.050, z, d0, d1, m, skip_back=False)
        return
    fbox(dm, F, b0, b1, z - 0.012, z, d0, d1, m, skip_back=False)
    for e0, e1 in ((d0, d0 + 0.028), (d1 - 0.028, d1)):
        fbox(dm, F, b0, b1, z - 0.050, z - 0.012, e0, e1, m, skip_back=False, extra_skip=[(0, 0, 1)])
    if near:
        n = max(2, int(round((b1 - b0) / 0.42)))
        for i in range(1, n):
            x = b0 + (b1 - b0) * i / n
            fbox(dm, F, x - 0.018, x + 0.018, z - 0.040, z - 0.012, d0 + 0.028, d1 - 0.028, "IW_Bldg_ScaffoldTubeOld", extra_skip=[(0, 0, 1)])
        for e in (d0 + 0.05, d1 - 0.05):
            for x0, x1 in ((a0 - 0.030, b0), (b1, a1 + 0.030)):
                fbox(dm, F, x0, x1, z - 0.006, z + 0.006, e - 0.020, e + 0.020, "IW_Bldg_ScaffoldWedge", skip_back=False, extra_skip=[F.r, mul(F.r, -1)])


def _stair(dm, F, a0, a1, z0, z1):
    """Flight of light metal in one bay: two stringers with hooks, open steps, a rail on the outer side."""
    m = "IW_Bldg_AluFrame"; c = IN + WIDTH / 2 - 0.02; h = z1 - z0; u0, u1 = a0 + 0.16, a1 - 0.10
    for e in (c - 0.225, c + 0.195):
        q = [F.P(u0, z0 - 0.02, e), F.P(u1, z1 - 0.13, e), F.P(u1, z1 + 0.02, e), F.P(u0, z0 + 0.13, e)]
        w = [add(p, mul(F.n, 0.030)) for p in q]
        dm.poly_n(q, mul(F.n, -1), m); dm.poly_n(w, F.n, m)
        dm.poly_n([q[3], q[2], w[2], w[3]], (0, 0, 1), m); dm.poly_n([q[0], q[1], w[1], w[0]], (0, 0, -1), m)
        dm.poly_n([q[0], q[3], w[3], w[0]], mul(F.r, -1), m); dm.poly_n([q[1], q[2], w[2], w[1]], F.r, m)
    n = int(round(h / 0.237))
    for i in range(1, n):
        x, z = u0 + (u1 - u0) * i / n, z0 + h * i / n
        fbox(dm, F, x - 0.075, x + 0.075, z - 0.028, z, c - 0.195, c + 0.195, m, skip_back=True)
    e = c + 0.21
    tube(dm, [F.P(u0, z0 + 0.95, e), F.P(u1, z1 + 0.85, e)], 0.016, m, sides=5)
    for t in (0.12, 0.62):
        x, z = u0 + (u1 - u0) * t, z0 + h * t
        tube(dm, [F.P(x, z + 0.05, e), F.P(x, z + 0.93, e)], 0.014, m, sides=4)


def _net(mb, F, a0, a1, z0, z1, d, belly, seam_l, seam_r, r):
    """Net sheets of one bay. The small life code (IwWorldBuilder.SmallLife.cs, SheetPiece) makes a swinging sheet of every upright rectangle that has a front and, 1 cm behind,
    a back: so the slack is a fold in the middle of the bay, the same over the whole height, not a curved face."""
    dm = dmb(mb); n = max(1, int(round((z1 - z0) / LIFT)))
    p, q = a0 + (a1 - a0) * r.uniform(0.27, 0.36), a0 + (a1 - a0) * r.uniform(0.62, 0.72); mid = belly * r.uniform(0.55, 1.0)
    parts = ((a0, p, d, d + belly), (p, q, d + belly, d + mid), (q, a1, d + mid, d)) if a1 - a0 > 1.0 else ((a0, a1, d, d),)
    # the picture (2 m wide, a rope every metre) has two torn places between 0.80 and 1.38 m: a sheet takes the clean part from 1.40 to 2.79, turned back at its folds
    lo, hi = 1.40, 2.79; w = [u1 - u0 for u0, u1, _, _ in parts]; u = lo if r.random() < 0.5 else hi; us = []; dv = r.choice((0.0, 1.0))
    for i, x in enumerate(w):
        s = 1 if u + x <= hi and (u == lo or u - x < lo) else -1
        us.append((u, u + s * x)); u += s * x
    for k in range(n):
        b, t = z0 + (z1 - z0) * k / n, z0 + (z1 - z0) * (k + 1) / n
        for (u0, u1, e0, e1), (v0, v1) in zip(parts, us):
            uv = [(v0, b + dv), (v1, b + dv), (v1, t + dv), (v0, t + dv)]
            mb.poly_n([F.P(u0, b, e0), F.P(u1, b, e1), F.P(u1, t, e1), F.P(u0, t, e0)], F.n, "IW_Bldg_ScaffoldNet", uv)
            mb.poly_n([F.P(u0, b, e0 - 0.010), F.P(u1, b, e1 - 0.010), F.P(u1, t, e1 - 0.010), F.P(u0, t, e0 - 0.010)], mul(F.n, -1), "IW_Bldg_ScaffoldNet", uv)
    # hems: the lower one with its rope, one where the next length of sheet begins, the upper one
    for z, h in ((z0, 0.055), (z0 + 5.10, 0.045), (z1 - 0.05, 0.05)):
        if z > z1 - 0.04:
            continue
        for u0, u1, e0, e1 in parts:
            for s in (1, -1):
                g = 0.006 if s > 0 else -0.016
                dm.poly_n([F.P(u0, z, e0 + g), F.P(u1, z, e1 + g), F.P(u1, z + h, e1 + g), F.P(u0, z + h, e0 + g)], mul(F.n, s), "IW_Bldg_NetHem")
    for a, on in ((a0, seam_l), (a1, seam_r)):
        if not on:
            continue
        fbox(dm, F, a - 0.030, a + 0.030, z0, z1, d + 0.004, d + 0.010, "IW_Bldg_NetHem")
        z = z0 + 0.10
        while z < z1 - 0.05:                                                 # eyelet and cord every 450 mm, here and there one came loose and hangs
            s = r.uniform(-0.006, 0.006)
            if r.random() < 0.93:
                frect(dm, F, a - 0.034 + s, a + 0.034 + s, z, z + 0.012, d + 0.014, "IW_Bldg_NetCord")
            else:
                frect(dm, F, a - 0.006, a + 0.006, z - 0.17, z + 0.01, d + 0.014, "IW_Bldg_NetCord")
            z += 0.45


def _site_board(dm, F, a0, a1, z0, z1, d):
    """Plywood board with the white sheets every site has to show (rows of grey: nobody can read them) and the green cross of works safety."""
    fbox(dm, F, a0, a1, z0, z1, d, d + 0.018, "IW_Bldg_Plywood", skip_back=False)
    e = d + 0.018; w = (a1 - a0 - 0.10) / 4; h = z1 - z0
    for i, (x, zb, zt, ww) in enumerate(((0.03, 0.08, 0.92, 1.0), (1.05, 0.50, 0.94, 0.9), (1.05, 0.06, 0.44, 0.9), (2.02, 0.10, 0.90, 0.95), (3.02, 0.42, 0.93, 0.95))):
        b0, b1, c0, c1 = a0 + 0.03 + x * w, a0 + 0.03 + (x + ww) * w, z0 + zb * h, z0 + zt * h
        fbox(dm, F, b0, b1, c0, c1, e, e + 0.004, "IW_Bldg_SiteBoard")
        for k in range(2, int((c1 - c0) / 0.055)):
            zz = c1 - 0.055 * k
            fbox(dm, F, b0 + 0.03, b1 - 0.03 - 0.10 * ((k * 7 + i) % 3) / 2, zz - 0.014, zz, e + 0.004, e + 0.0075, "IW_Bldg_SiteBoardGrey")
        frect(dm, F, b0 + 0.03, b1 - 0.03, c1 - 0.065, c1 - 0.025, e + 0.0075, "IW_Bldg_SteelDark" if i % 2 else "IW_Bldg_SafetyGreen")
    x, z = a0 + 0.03 + 3.5 * w, z0 + 0.21 * h                              # white with a green cross
    fbox(dm, F, x - 0.13, x + 0.13, z - 0.13, z + 0.13, e, e + 0.004, "IW_Bldg_SiteBoard")
    frect(dm, F, x - 0.09, x + 0.09, z - 0.03, z + 0.03, e + 0.0075, "IW_Bldg_SafetyGreen")
    for q0, q1 in ((z - 0.09, z - 0.03), (z + 0.03, z + 0.09)):
        frect(dm, F, x - 0.03, x + 0.03, q0, q1, e + 0.0075, "IW_Bldg_SafetyGreen")


def _panel(mb, F, a0, a1, z1, d, door=False):
    """White steel panel of a site fence, folded every 150 mm; as a door with frame, bolt and padlock."""
    dm = dmb(mb); fbox(mb, F, a0, a1, 0.06, z1, d, d + 0.012, "IW_Bldg_SiteBoard", skip_back=False)
    n = max(1, int(round((a1 - a0) / 0.15)))
    for i in range(1, n):
        x = a0 + (a1 - a0) * i / n
        fbox(dm, F, x - 0.022, x + 0.022, 0.075, z1 - 0.015, d + 0.012, d + 0.022, "IW_Bldg_SiteBoard")
    if door:
        for x0, x1, c0, c1 in ((a0, a1, 0.06, 0.10), (a0, a1, z1 - 0.04, z1), (a0, a0 + 0.035, 0.10, z1 - 0.04), (a1 - 0.035, a1, 0.10, z1 - 0.04)):
            fbox(dm, F, x0, x1, c0, c1, d + 0.012, d + 0.034, "IW_Bldg_SteelGrey")
        fbox(dm, F, a0 + 0.01, a0 + 0.17, 1.00, 1.03, d + 0.034, d + 0.05, "IW_Bldg_SteelGrey")
        fbox(dm, F, a0 + 0.055, a0 + 0.10, 0.93, 0.985, d + 0.05, d + 0.07, "IW_Bldg_ScaffoldWedge")
        fbox(dm, F, a0 + 0.08, a1 - 0.08, 1.35, 1.62, d + 0.034, d + 0.038, "IW_Bldg_SafetyYellow")
        for k in range(3):
            fbox(dm, F, a0 + 0.12, a1 - 0.14 - 0.06 * k, 1.53 - 0.06 * k, 1.55 - 0.06 * k, d + 0.038, d + 0.0415, "IW_Bldg_SteelDark")


def scaffolding(mb, W, D, H, rng):
    """Front and right side of the building. On the left the neighbour's wall is a hand's breadth away: the run ends there with a rail and a strip of net."""
    r = own_rng("scaffold"); dm = dmb(mb)
    x0 = -W / 2 + 0.145                                                      # so that no standard stands before the door of the shop
    front = Fa((x0, -D / 2, 0), (1, 0, 0), (0, -1, 0), W / 2 + IN - x0)
    side = Fa((W / 2, -D / 2 - IN, 0), (0, 1, 0), (1, 0, 0), D + IN)
    at = _bays(front.L); at.append(at[-1] + WIDTH)                           # the last, short bay is the corner
    bt = _bays(side.L)
    decks = [FIRST + LIFT * k for k in range(int((H - 0.5 - FIRST) // LIFT) + 1)]
    net0, net1 = FIRST - 0.14, decks[-1] + 1.12; top = net1 + 0.42
    dn = IN + WIDTH + RT + 0.014                                             # net: outside of the outer standards
    walk = {a for a in at if 1.0 < a < 4.0 or 12.0 < a < 16.0}                # the door bay of the shop, the passage to the stairs of the house
    # ---- front
    for i, a in enumerate(at):
        for d in (IN, IN + WIDTH):
            _standard(mb, front, a, d, top - (0.0 if d > 0.5 else 0.45), True, 3.0, r, sleeve=d > 0.5 and a in walk)
    for i, (a0, a1) in enumerate(zip(at, at[1:])):
        corner = i == len(at) - 2
        for k, z in enumerate(decks):
            near = k == 0
            for d in (IN, IN + WIDTH):
                _ledger(dm, front, a0, a1, z - 0.075, d, r, heads=near)
            for q in (0.95, 0.475):                                          # rails: on the inner side the house stands near enough
                _ledger(dm, front, a0, a1, z + q, IN + WIDTH, r, heads=False)
            _plank(dm, front, a0, a1, z, near)
            fbox(dm, front, a0 + 0.03, a1 - 0.03, z + 0.004, z + 0.155, IN + WIDTH - 0.034, IN + WIDTH - 0.030, "IW_Bldg_ScaffoldPlank", skip_back=False, extra_skip=[front.r, mul(front.r, -1), (0, 0, -1)])
        for k, z in enumerate(decks):
            _transom(dm, front, a0, z - 0.032, "IW_Bldg_ScaffoldTube")
            if corner:
                _transom(dm, front, a1, z - 0.032, "IW_Bldg_ScaffoldTube")
    for k, z in enumerate(decks):                                            # rails over the end at the neighbour's wall
        for q in (0.475, 0.95):
            _transom(dm, front, at[0], z + q, "IW_Bldg_ScaffoldTube")
    # braces: zigzag at both ends and once in the middle, outside of the ledgers
    e = IN + WIDTH - 0.052
    for col in (0, 4, len(at) - 3):
        zz = [FIRST - 0.075] + [z - 0.075 for z in decks[1:]] + [decks[-1] + 0.95]
        for k, (q0, q1) in enumerate(zip(zz, zz[1:])):
            a0, a1 = (at[col], at[col + 1]) if k % 2 else (at[col + 1], at[col])
            pipe4(dm, front.P(a0, q0, e), front.P(a1, q1, e), 0.034, "IW_Bldg_ScaffoldTubeOld")
    pipe4(dm, front.P(at[0], 0.42, e), front.P(at[1], FIRST - 0.10, e), 0.034, "IW_Bldg_ScaffoldTubeOld")      # the one of the lowest lift, away from door and passage
    # ties into the slab edges of the balconies, every third bay, at every floor
    fh = (H - 0.7) / 3
    for i in range(0, len(at) - 2, 3):
        for k in (1, 2, 3):
            z = 0.1 + fh * k - 0.10
            if front.o[0] + at[i] < W / 2 - 2.6 or k == 3:
                tube(dm, [front.P(at[i] + 0.05, z, IN + 0.05), front.P(at[i] + 0.05, z, 0.012)], 0.017, "IW_Bldg_ScaffoldWedge", sides=5)
                fbox(dm, front, at[i], at[i] + 0.10, z - 0.05, z + 0.05, 0.0, 0.012, "IW_Bldg_ScaffoldWedge")
                fbox(dm, front, at[i] - 0.035, at[i] + 0.085, z - 0.035, z + 0.035, IN - 0.035, IN + 0.035, "IW_Bldg_ScaffoldWedge", skip_back=False)
    belly = [r.uniform(0.018, 0.055) if r.random() < 0.75 else -r.uniform(0.0, 0.012) for _ in range(30)]
    for i, (a0, a1) in enumerate(zip(at, at[1:])):
        _net(mb, front, a0 if i else a0 - 0.03, a1 if i < len(at) - 2 else a1 + 0.039, net0, net1, dn, belly[i], True, False, r)
    end = Fa((x0 - 0.040, -D / 2, 0), (0, -1, 0), (-1, 0, 0), 1.0)            # the end at the neighbour
    _net(mb, end, IN - 0.03, dn - 0.012, net0, net1, 0.0, 0.0, True, False, r)
    # ---- right side: two bays under the net, then a straight edge; in the next bay the stair
    lo = FIRST - LIFT
    for i, a in enumerate(bt):
        for d in (IN, IN + WIDTH):
            if i:                                                            # the first pair stands at the corner already
                _standard(mb, side, a, d, top - (0.0 if d > 0.5 else 0.45), True, 4.4 if i > 1 and d > 0.5 else 3.0, r)
    st = 2                                                                   # the stair's bay
    for i, (a0, a1) in enumerate(zip(bt, bt[1:])):
        opn = i >= st
        for d in (IN, IN + WIDTH):
            _ledger(dm, side, a0, a1, 0.34, d, r)                             # foot ledger
        for k, z in enumerate([lo] + decks):
            if k == 0 and i < 1:
                continue
            for d in (IN, IN + WIDTH):
                _ledger(dm, side, a0, a1, z - 0.075, d, r, heads=k < 2 or opn and k < 3)
                for q in ((0.95, 0.475) if d > 0.5 else (0.95,)):
                    if not (i == st and d < 0.5):
                        _ledger(dm, side, a0, a1, z + q, d, r, heads=opn and d > 0.5 and k == 1)
            if i != st:
                _plank(dm, side, a0, a1, z, k < 2 or opn and k == 2)
            fbox(dm, side, a0 + 0.03, a1 - 0.03, z + 0.004, z + 0.155, IN + WIDTH - 0.034, IN + WIDTH - 0.030, "IW_Bldg_ScaffoldPlank", skip_back=False)
            _transom(dm, side, a1, z - 0.032, "IW_Bldg_ScaffoldTube")
            if i == len(bt) - 2:
                for q in (0.475, 0.95):
                    _transom(dm, side, a1, z + q, "IW_Bldg_ScaffoldTube")
    levels = [0.045, lo] + decks
    for z0_, z1_ in zip(levels, levels[1:]):
        _stair(dm, side, bt[st], bt[st + 1], z0_, z1_) if z1_ - z0_ > 1.5 else None
    for k in range(4):                                                       # loose steps up to the lowest deck
        fbox(dm, side, bt[st + 1] - 0.42 - 0.24 * (3 - k), bt[st + 1] - 0.18 - 0.24 * (3 - k), 0.0 if k == 0 else 0.23 * k, 0.23 * (k + 1), IN + 0.10, IN + WIDTH - 0.12,
             "IW_Bldg_ScaffoldPlank", skip_back=False)
    last = len(bt) - 2
    zz = [0.40] + [z - 0.075 for z in [lo] + decks] + [decks[-1] + 0.95]
    for col in (last, 0):
        for k, (q0, q1) in enumerate(zip(zz, zz[1:])):
            a0, a1 = (bt[col], bt[col + 1]) if k % 2 else (bt[col + 1], bt[col])
            pipe4(dm, side.P(a0, q0, e), side.P(a1, q1, e), 0.034, "IW_Bldg_ScaffoldTubeOld")
    for i in range(st):
        a0 = bt[i] - (dn - IN) if i == 0 else bt[i]
        _net(mb, side, a0, bt[i + 1], net0, net1, dn, belly[20 + i], True, i == st - 1, r)
    # ---- what the workers left at the corner: door, boards, planks under a blue sheet, a bucket on its rope
    _panel(mb, front, at[-2] + 0.03, at[-1] - 0.03, 1.92, IN + WIDTH - 0.02, door=True)
    _panel(mb, side, bt[0] - 0.22, bt[0] + 0.58, 1.92, IN + WIDTH - 0.01)
    _panel(mb, side, bt[0] + 0.61, bt[1] - 0.04, 1.92, IN + WIDTH - 0.01)
    _site_board(dm, side, bt[0] - 0.18, bt[1] - 0.10, 0.98, 1.80, IN + WIDTH + 0.030)
    a0, a1 = bt[3] + 0.10, bt[3] + 0.10 + 3.2
    for k in range(3):
        fbox(dm, side, a0, a1 - 0.12 * k, 0.05 + 0.055 * k, 0.10 + 0.055 * k, IN + 0.06, IN + 0.55, "IW_Bldg_ScaffoldPlank", skip_back=False)
    q = [(0.0, IN - 0.02), (0.30, IN + 0.03), (0.33, IN + 0.30), (0.27, IN + 0.57), (0.0, IN + 0.66)]
    for (h0, d0), (h1, d1) in zip(q, q[1:]):                                 # the sheet falls over the stack in folds
        for s0, s1, k in ((a0 + 0.3, a0 + 0.95, 0.0), (a0 + 0.95, a0 + 1.5, 0.02), (a0 + 1.5, a0 + 2.2, -0.015)):
            dm.poly_n([side.P(s0, h0 + (k if h0 else 0), d0), side.P(s1, h0 + (k * 0.4 if h0 else 0), d0), side.P(s1, h1 + (k * 0.4 if h1 else 0), d1), side.P(s0, h1 + (k if h1 else 0), d1)],
                      add(mul(side.n, (h0 - h1) * 1.0), (0, 0, abs(d1 - d0))), "IW_Bldg_SheetBlue")
    b = side.P(bt[4] + 0.5, 0.0, IN + WIDTH + 0.09)
    tube(dm, [(b[0], b[1], decks[1] + 0.95), (b[0], b[1], lo + 0.62)], 0.006, "IW_Bldg_NetCord", sides=4)
    tube(dm, [(b[0], b[1], lo + 0.30), (b[0], b[1], lo + 0.56)], 0.11, "IW_Bldg_SafetyYellow", sides=8, caps=True)
