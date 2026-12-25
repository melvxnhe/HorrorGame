"""sheds.py - back-land workshops, stores and garages (type J). Contracts: Design/AssetQuality/buildings/MODULES.md.

Eight different things, each with its own use (research/F1_house_forms.md, J1 to J3): a carpenter's workshop with a lean-to, a garage behind a false front, two steel garden sheds on an old
floor, an open car shed, a timber store with a wood pile, a tin barn, a prefab hut, a garage of concrete blocks. SHEDS says which is which; an id that is not there gets one by lot.
Nothing here is square: most of them lean by a degree (lean()), sheets are patched, doors hang low at one end. A shed has no living room: its windows are small, dark and barred.
"""
import math

from .core import CTX, FILL, M, V, Z, Fa, add, box, dmb, fbox, frect, mul, norm, obox, own_rng, pipe4, rect_facades, sub, tube
from .walls import cut, flush_walls, wallq
from .windows import EMPTY, FROST_OLD, WIRED, Recipe, window
from .roofs import gable_roof_on
from .fittings import acunit, vent_hood
from .shops import shutter
from .boxkit import box_gutter, coping, corner_piece, pipe_down
from .walls import LOOK
from entrances import door

M("IW_Bldg_Plywood", (0.66, 0.55, 0.40), None, None, 0.15, 0.0, note="workbenches, boards over a pane, ceilings of the workshops")
M("IW_Bldg_DrumBlue", (0.36, 0.48, 0.62), None, None, 0.35, 0.3, note="steel drum / clutter of the back-land workshops")
M("IW_Bldg_Crate", (0.80, 0.62, 0.30), None, None, 0.2, note="plastic crates (yellow-orange)")
M("IW_Bldg_Pallet", (0.66, 0.56, 0.42), None, None, 0.05, note="wooden pallets, ladders")
M("IW_Bldg_PlankGrey", (0.47, 0.44, 0.40), None, None, 0.05, note="planks of doors, hatches and boards that never saw paint", finish="wood_grey")
M("IW_Bldg_PlankPale", (0.56, 0.52, 0.46), None, None, 0.05, note="the same, a later board", finish="wood_grey")
M("IW_Bldg_PostOld", (0.38, 0.32, 0.26), None, None, 0.08, note="posts, beams and rafters inside sheds", finish="wood_grey")
M("IW_Bldg_ShedDoorBlue", (0.33, 0.43, 0.50), None, None, 0.22, 0.1, note="hanging doors of sheet steel, faded blue", finish="steel_paint")
M("IW_Bldg_ShedDoorGreen", (0.36, 0.44, 0.36), None, None, 0.22, 0.1, note="the same, green", finish="steel_paint")
M("IW_Bldg_ShedCream", (0.74, 0.70, 0.60), None, None, 0.30, 0.1, note="garden sheds of coated steel sheet, cream", finish="steel_paint")
M("IW_Bldg_ShedGreen", (0.29, 0.37, 0.30), None, None, 0.30, 0.1, note="doors and edges of garden sheds, dark green", finish="steel_paint")
M("IW_Bldg_ShedGrey", (0.50, 0.52, 0.52), None, None, 0.30, 0.1, note="garden sheds, silver grey", finish="steel_paint")
M("IW_Bldg_ShedBrown", (0.33, 0.25, 0.20), None, None, 0.30, 0.1, note="doors of garden sheds, brown", finish="steel_paint")
M("IW_Bldg_TyreBlack", (0.075, 0.075, 0.08), None, None, 0.12, note="old tyres", finish="rubber")
M("IW_Bldg_TarpBlue", (0.16, 0.33, 0.56), None, None, 0.28, note="blue plastic sheet over a heap", finish="plastic")
GREY, DARK, GALV, OLDWOOD = "IW_Bldg_SteelGrey", "IW_Bldg_SteelDark", "IW_Bldg_F8Galv", "IW_Bldg_PostOld"
DOWN = (0, 0, -1)


def W_(look):
    return "IW_Bldg_W" + look


def dark_pane(cloth=WIRED):
    """Glass of a store: dirty, nothing lit behind it."""
    return ("IW_Window_Dark", Recipe(EMPTY, 0, 0, cloth, 0))


class _Shed:
    def __init__(s, mb, b):
        s.mb, s.dm, s.b, s.r = mb, dmb(mb), b, own_rng("shed")
        s.W, s.D = b["size"]; s.H = float(b["height"])
        s.x0, s.x1, s.y0, s.y1 = -s.W / 2, s.W / 2, -s.D / 2, s.D / 2
        s.Fs = rect_facades(s.x0, s.x1, s.y0, s.y1)
        s.lit = (CTX.fill or {}).get("shop_lit", 0.4)

    def slab(s, h=0.08, mat="IW_Bldg_WConcrete_Old", foot=-0.22):
        """Goes into the ground (the back land lies up to 10 cm lower). Its sides in plain concrete, for the dirt that walls carry at their foot would cover all of them, and in two rings that do
        not touch: corners under z = 0 get no light from shade.py, and corners in one place share their value."""
        s.base = h; s.mb.poly_n([(s.x0, s.y0, h), (s.x1, s.y0, h), (s.x1, s.y1, h), (s.x0, s.y1, h)], Z, mat)
        for i, z0, z1 in ((0.0, 0.0, h), (0.003, foot, 0.002)):
            box(s.mb, s.x0 + i, s.x1 - i, s.y0 + i, s.y1 - i, z0, z1, "IW_Bldg_F8Concrete", skip=(DOWN, Z))

    def box_facades(s, x0, x1, y0, y1):
        return rect_facades(x0, x1, y0, y1)

    def wall(s, F, a0, a1, z0, z1, mat, prof=None, peaks=(), foot=0.0):
        """A wall up to z1 whose upper part follows the roof: prof(x, y) = height of the roof plane, peaks = a where its line breaks; foot = height of the concrete strip under it."""
        if foot:
            fbox(s.mb, F, a0, a1, s.base, z0, -0.10, 0.012, "IW_Bldg_WConcrete_Old", extra_skip=[DOWN])
        p, q = F.P(a0, 0.0), F.P(a1, 0.0)
        wallq(s.mb, p[:2], q[:2], z0, z1, mat)
        if prof:
            top = [(a, prof(*F.P(a, 0.0)[:2])) for a in [a0, *peaks, a1]]
            pts = [F.P(a0, z1), F.P(a1, z1)] + [F.P(a, z) for a, z in reversed(top) if z - z1 > 0.004]
            if len(pts) > 2:
                s.mb.poly_n(pts, F.n, mat)

    def corner(s, x, y, sx, sy, z0, z1, mat):
        """Bent sheet over an outer corner of a sheet wall."""
        k = len(s.mb.F); corner_piece(s.mb, x, y, sx, sy, z0, z1, 0.07, 0.07, mat, 0.012)
        if mat in LOOK:
            CTX.notes.setdefault("tone_of", []).extend((s.mb, i, LOOK[mat][1] + 125) for i in range(k, len(s.mb.F)))

    def patch(s, F, a, z, w, h, mat, tilt=0.0, d=0.004):
        """A sheet nailed over the wall later, a little out of true."""
        c, t = math.cos(tilt), math.sin(tilt)
        q = [F.P(a + x * c - y * t, z + h / 2 + x * t + y * c, d + 0.010) for x, y in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
        s.mb.poly_n(q, F.n, mat)
        for i in range(4):
            p0, p1 = q[i], q[(i + 1) % 4]; m = sub(mul(add(p0, p1), 0.5), mul(add(q[0], q[2]), 0.5))
            s.mb.poly_n([p0, p1, sub(p1, mul(F.n, d + 0.010)), sub(p0, mul(F.n, d + 0.010))], m, mat)

    def hole(s, F, a0, a1, z0, z1, deep=0.35):
        """An opening with darkness behind it."""
        if not cut(s.mb, F, a0, a1, z0, z1):
            return False
        frect(s.mb, F, a0, a1, z0, z1, -deep, DARK)
        for a, n in ((a0, 1), (a1, -1)):
            s.mb.poly_n([F.P(a, z0, 0), F.P(a, z0, -deep), F.P(a, z1, -deep), F.P(a, z1, 0)], mul(F.r, n), OLDWOOD)
        s.mb.poly_n([F.P(a0, z1, 0), F.P(a1, z1, 0), F.P(a1, z1, -deep), F.P(a0, z1, -deep)], DOWN, OLDWOOD)
        s.mb.poly_n([F.P(a0, z0, 0), F.P(a1, z0, 0), F.P(a1, z0, -deep), F.P(a0, z0, -deep)], Z, "IW_Bldg_WConcrete_Old" if z0 < 0.5 else OLDWOOD)
        return True

    def planks(s, F, a0, a1, z0, z1, d, t=0.022, n=None, droop=0.0, mb=None, cross=2):
        """A leaf of upright planks with battens; droop = how far its free (right) end hangs down."""
        n = n or max(2, int(round((a1 - a0) / 0.17))); m = mb or s.mb; w = (a1 - a0) / n
        for i in range(n):
            e = droop * (i + 0.5) / n; g = s.r.uniform(0.002, 0.007)
            fbox(m, F, a0 + i * w + g / 2, a0 + (i + 1) * w - g / 2, z0 - e + s.r.uniform(0.0, 0.02), z1 - e, d, d + t, "IW_Bldg_PlankPale" if s.r.random() < 0.16 else "IW_Bldg_PlankGrey", extra_skip=[Z])
        frect(m, F, a0 + 0.01, a1 - 0.01, z0 - droop / 2 + 0.03, z1 - droop / 2, d + 0.002, DARK)
        for k in range(cross):
            z = z0 + (z1 - z0) * ((k + 0.5) / cross); h = 0.045
            obox(s.dm, F.P(a0 + 0.02, z - h, d + t), sub(F.P(a1 - 0.02, z - h - droop, 0.0), F.P(a0 + 0.02, z - h, 0.0)), mul(F.n, 0.024), (0, 0, 2 * h), "IW_Bldg_PlankGrey", [mul(F.n, -1)])

    def rail(s, F, a0, a1, z, hood=0.30, mat=GREY):
        """Rail of hanging doors under a tin hood."""
        fbox(s.dm, F, a0, a1, z, z + 0.07, 0.0, 0.10, GREY, extra_skip=[DOWN])
        s.mb.poly_n([F.P(a0 - 0.1, z + 0.26, 0.0), F.P(a1 + 0.1, z + 0.26, 0.0), F.P(a1 + 0.12, z + 0.13, hood), F.P(a0 - 0.12, z + 0.13, hood)], Z, mat)
        s.mb.poly_n([F.P(a0 - 0.1, z + 0.25, 0.0), F.P(a1 + 0.1, z + 0.25, 0.0), F.P(a1 + 0.12, z + 0.12, hood), F.P(a0 - 0.12, z + 0.12, hood)], DOWN, mat)
        s.mb.poly_n([F.P(a0 - 0.12, z + 0.09, hood), F.P(a1 + 0.12, z + 0.09, hood), F.P(a1 + 0.12, z + 0.13, hood), F.P(a0 - 0.12, z + 0.13, hood)], F.n, mat)
        s.mb.poly_n([F.P(a0 - 0.12, z + 0.09, hood - 0.003), F.P(a1 + 0.12, z + 0.09, hood - 0.003), F.P(a1 + 0.12, z + 0.13, hood - 0.003), F.P(a0 - 0.12, z + 0.13, hood - 0.003)], mul(F.n, -1), mat)
        for a in (a0 + 0.05, (a0 + a1) / 2, a1 - 0.05):
            pipe4(s.dm, F.P(a, z - 0.02, 0.012), F.P(a, z + 0.115, hood - 0.03), 0.022, GREY)

    def steel_leaf(s, F, a0, a1, z0, z1, d, mat, droop=0.0, brace=1):
        """Hanging door of flat sheet in a frame of angle iron with a brace, two hangers, a grip."""
        o = F.P(a0, z0, d); A = sub(F.P(a1, z0 - droop, d), o); up = (0, 0, z1 - z0)
        obox(s.mb, o, A, mul(F.n, 0.035), up, mat)
        L = a1 - a0; at = lambda a, z: F.P(a0 + a, z0 + z - droop * a / L, d + 0.035)
        for z in (0.0, (z1 - z0) * 0.48, z1 - z0 - 0.05):
            obox(s.dm, at(0.003, z), sub(at(L - 0.003, z), at(0.003, z)), mul(F.n, 0.012), (0, 0, 0.05), mat, [mul(F.n, -1)])
        for a in (0.0, L - 0.05):
            obox(s.dm, at(a, 0.0), sub(at(a + 0.05, 0.0), at(a, 0.0)), mul(F.n, 0.011), up, mat, [mul(F.n, -1), Z, DOWN])
        if brace:
            p, q = at(0.05, 0.06) if brace > 0 else at(L - 0.05, 0.06), at(L - 0.05, (z1 - z0) * 0.47) if brace > 0 else at(0.05, (z1 - z0) * 0.47)
            pipe4(s.dm, add(p, mul(F.n, 0.003)), add(q, mul(F.n, 0.003)), 0.03, mat)
        for a in (0.16, L - 0.16):
            fbox(s.dm, F, a0 + a - 0.02, a0 + a + 0.02, z1 - droop - 0.05, z1 + 0.05, d + 0.036, d + 0.046, GREY)

    def bulb(s, F, a, z):
        """Enamel shade on a bent iron arm with a bare bulb; lit on some evenings. The bulb is one connected piece: one lamp."""
        dm, d = s.dm, 0.24; gm = "IW_Bldg_PorchLamp" if V().random() < s.lit else "IW_Bldg_LampFrost"
        FILL["porch_lamps"] += 1; FILL["porch_lamps_lit"] += int(gm == "IW_Bldg_PorchLamp")
        tube(dm, [F.P(a, z + 0.10, 0.0), F.P(a, z + 0.20, 0.13), F.P(a, z + 0.17, d)], 0.010, DARK, sides=5)
        ring = lambda q, zz, n=8: [F.P(a + q * math.cos(2 * math.pi * i / n), zz, d + q * math.sin(2 * math.pi * i / n)) for i in range(n)]
        c = F.P(a, z + 0.11, d)
        for A, B, m, sg in ((ring(0.13, z + 0.095), ring(0.03, z + 0.175), "IW_Bldg_ShedGreen", 1), (ring(0.128, z + 0.094), ring(0.029, z + 0.173), "IW_Bldg_PotWhite", -1)):
            for i in range(8):
                j = (i + 1) % 8; q = [A[i], A[j], B[j], B[i]]; n = sub(mul(add(add(q[0], q[1]), add(q[2], q[3])), 0.25), c); dm.poly_n(q, mul((n[0], n[1], abs(n[2]) + 0.02), sg), m)
        A, B, C = ring(0.018, z + 0.16, 6), ring(0.034, z + 0.075, 6), ring(0.016, z + 0.042, 6)
        for P, Q in ((A, B), (B, C)):
            for i in range(6):
                j = (i + 1) % 6; q = [P[i], P[j], Q[j], Q[i]]; n = sub(mul(add(add(q[0], q[1]), add(q[2], q[3])), 0.25), F.P(a, z + 0.09, d)); dm.poly_n(q, n, gm)
        dm.poly_n(C, DOWN, gm)

    def bars(s, F, a, z, w, h, n=5):
        """A small opening with bars of old wood."""
        if s.hole(F, a - w / 2, a + w / 2, z, z + h, 0.25):
            for i in range(n):
                x = a - w / 2 + w * (i + 0.5) / n
                fbox(s.dm, F, x - 0.017, x + 0.017, z, z + h, -0.045, -0.01, OLDWOOD, extra_skip=[Z, DOWN])
            for z0, z1, d in ((z - 0.06, z, 0.045), (z + h, z + h + 0.05, 0.03)):
                fbox(s.dm, F, a - w / 2 - 0.07, a + w / 2 + 0.07, z0, z1, 0.0, d, "IW_Bldg_PlankGrey")

    def post(s, x, y, z1, w=0.10, z0=None, mat=OLDWOOD, stone=True):
        z0 = s.base if z0 is None else z0
        if stone:
            box(s.mb, x - w * 0.9, x + w * 0.9, y - w * 0.9, y + w * 0.9, z0, z0 + 0.10, "IW_Bldg_WConcrete_Old"); z0 += 0.10
        box(s.mb, x - w / 2, x + w / 2, y - w / 2, y + w / 2, z0, z1, mat, skip=(Z, DOWN))

    def tin(s, x0, x1, y0, y1, z, fall, look, under="IW_Bldg_PlankGrey", board="IW_Bldg_PlankGrey", ridge=False, bow=0.0):
        """One plane of corrugated sheet (the waves are the picture's, F2 2.4) with its edges, the boards under them and laps every 1.8 m. z(x, y) = its height, fall = "x-" "x+" "y-" "y+": where the
        water goes. ridge = a bent cap along the upper edge."""
        mb, dm = s.mb, s.dm; ax = fall[0]; sg = -1 if fall[1] == "-" else 1
        e = ((0.0, 1.0, 0.0), (1.0, 0.0, 0.0)) if ax == "x" else ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0))
        P = lambda x, y, d=0.0: (x, y, z(x, y) + d)          # noqa: E731
        lo, hi = ((x0, x1) if sg < 0 else (x1, x0)) if ax == "x" else ((y0, y1) if sg < 0 else (y1, y0)); L = abs(hi - lo); n = max(1, int(round(L / 1.75)))
        for i in range(n):                                    # rows of sheets, each one over the edge of the lower
            a, b = lo + (hi - lo) * i / n + (sg * 0.018 if i == 0 else 0.0), lo + (hi - lo) * (i + 1) / n; h0, h1 = 0.034, 0.024
            q = [P(a, y0, h0), P(a, y1, h0), P(b, y1, h1), P(b, y0, h1)] if ax == "x" else [P(x0, a, h0), P(x1, a, h0), P(x1, b, h1), P(x0, b, h1)]
            mb.poly_n(q, Z, look, None, e)
            v = (sg, 0, 0) if ax == "x" else (0, sg, 0)
            mb.poly_n([q[0], q[1], (q[1][0], q[1][1], q[1][2] - (0.03 if i == 0 else 0.010)), (q[0][0], q[0][1], q[0][2] - (0.03 if i == 0 else 0.010))], v, look)
        mb.poly_n([P(x0, y0), P(x1, y0), P(x1, y1), P(x0, y1)], DOWN, under)
        c = [P(x0, y0), P(x1, y0), P(x1, y1), P(x0, y1)]
        for i, (nx, ny) in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))):
            up = (ax == "x" and nx == -sg) or (ax == "y" and ny == -sg)
            if up and ridge:
                continue
            p, q = c[i], c[(i + 1) % 4]; N = (nx, ny, 0.0); h, o = (0.10, 0.022) if (nx if ax == "x" else ny) == 0 else (0.075, 0.026)
            obox(dm, (p[0] - nx * o, p[1] - ny * o, p[2] - h), sub(q, p), (nx * 0.022, ny * 0.022, 0.0), (0, 0, h + 0.018), board)
        if ridge:
            w = 0.17; t = [P(hi, y0, 0.052), P(hi, y1, 0.052), P(hi + (w * sg), y1, 0.045), P(hi + (w * sg), y0, 0.045)] if ax == "x" else [P(x0, hi, 0.052), P(x1, hi, 0.052), P(x1, hi + w * sg, 0.045), P(x0, hi + w * sg, 0.045)]
            mb.poly_n(t, Z, GALV); mb.poly_n([t[2], t[3], sub(t[3], (0, 0, 0.02)), sub(t[2], (0, 0, 0.02))], (sg, 0, 0) if ax == "x" else (0, sg, 0), GALV)
            for k, m in ((0, -1), (1, 1)):
                f = (t[0], t[3]) if k == 0 else (t[1], t[2]); mb.poly_n([f[0], f[1], sub(f[1], (0, 0, 0.03)), sub(f[0], (0, 0, 0.03))], (0, m, 0) if ax == "x" else (m, 0, 0), GALV)

    def lean(s, kx, ky, tw=0.0):
        """The whole building out of plumb: the walls are finished first, then everything is pushed over by kx, ky (metres per metre of height), tw twists it."""
        flush_walls()
        for m in (s.mb, s.dm, CTX.dec, CTX.kit):
            if m is not None:
                m.V[:] = [(x + (kx - tw * y) * max(z - 0.1, 0.0), y + (ky + tw * x) * max(z - 0.1, 0.0), z) for x, y, z in m.V]


# ================================================================================================ what lies about
def crates(dm, F, a, r, n=3, d=0.04, z=0.0):
    for i in range(n):
        o = r.uniform(-0.03, 0.03); z0 = z + i * 0.30
        fbox(dm, F, a - 0.22 + o, a + 0.22 + o, z0, z0 + 0.285, d, d + 0.35, "IW_Bldg_Crate", skip_back=False, extra_skip=[DOWN])
        frect(dm, F, a - 0.07 + o, a + 0.07 + o, z0 + 0.20, z0 + 0.235, d + 0.352, DARK)


def drum(dm, F, a, d=0.36, z=0.0, mat="IW_Bldg_DrumBlue"):
    c = F.P(a, z, d); n = 10; ring = lambda q, zz: [(c[0] + q * math.cos(2 * math.pi * i / n), c[1] + q * math.sin(2 * math.pi * i / n), zz) for i in range(n)]
    R = [ring(0.285, z), ring(0.285, z + 0.29), ring(0.297, z + 0.30), ring(0.285, z + 0.31), ring(0.285, z + 0.87)]
    for A, B in zip(R[:-1], R[1:]):
        for i in range(n):
            j = (i + 1) % n; dm.poly_n([A[i], A[j], B[j], B[i]], (math.cos(2 * math.pi * (i + 0.5) / n), math.sin(2 * math.pi * (i + 0.5) / n), 0.0), mat)
    dm.poly_n(ring(0.285, z + 0.87), Z, mat)


def tyres(dm, F, a, d, z, k=3, r=None):
    n = 10
    for q in range(k):
        o = r.uniform(-0.03, 0.03) if r else 0.0; c = F.P(a + o, 0.0, d); z0 = z + q * 0.19; ring = lambda rr, zz: [(c[0] + rr * math.cos(2 * math.pi * i / n), c[1] + rr * math.sin(2 * math.pi * i / n), zz) for i in range(n)]
        A, B, C, D = ring(0.27, z0), ring(0.30, z0 + 0.09), ring(0.27, z0 + 0.185), ring(0.17, z0 + 0.185)
        for i in range(n):
            j = (i + 1) % n; o_ = (math.cos(2 * math.pi * (i + 0.5) / n), math.sin(2 * math.pi * (i + 0.5) / n), 0.0)
            dm.poly_n([A[i], A[j], B[j], B[i]], o_, "IW_Bldg_TyreBlack"); dm.poly_n([B[i], B[j], C[j], C[i]], o_, "IW_Bldg_TyreBlack")
            if q == k - 1: dm.poly_n([C[i], C[j], D[j], D[i]], Z, "IW_Bldg_TyreBlack")
        if q == k - 1: dm.poly_n(ring(0.17, z0 + 0.10), Z, DARK)


def pole_pile(dm, F, a0, a1, d0, d1, z, rows, r, rad=0.065, mat=("IW_Bldg_PlankGrey", "IW_Bldg_PlankPale", OLDWOOD)):
    """Round poles or trunks that lie along a wall, in rows on each other."""
    for q in range(rows):
        n = int((d1 - d0) / (2 * rad)) - q
        for i in range(n):
            rr = rad * r.uniform(0.80, 1.0); d = d0 + rad * (1 + 2 * i + q); zz = z + rad + q * rad * 1.74
            tube(dm, [F.P(a0 + r.uniform(0, 0.25), zz, d), F.P(a1 - r.uniform(0, 0.35), zz + r.uniform(-0.01, 0.01), d)], rr, r.choice(mat), sides=6, caps=True)


def heap(dm, F, a, d, w, h, r, z=0.0, mat="IW_Bldg_TarpBlue"):
    """Something under a blue sheet, held down by blocks."""
    n = 9; c = F.P(a, 0.0, d); ring = lambda q, zz, j: [add(add(c, mul(F.r, w / 2 * q * math.cos(2 * math.pi * i / n) * j[i])), add(mul(F.n, w * 0.36 * q * math.sin(2 * math.pi * i / n) * j[i]), (0, 0, zz * (0.86 + 0.14 * j[i])))) for i in range(n)]
    j = [r.uniform(0.86, 1.12) for _ in range(n)]
    R = [ring(1.10, z + 0.004, j), ring(0.98, z + h * 0.30, j), ring(0.88, z + h * 0.72, [q * r.uniform(0.95, 1.05) for q in j]), ring(0.55, z + h * 0.97, [q * r.uniform(0.92, 1.08) for q in j])]
    for A, B in zip(R[:-1], R[1:]):
        for i in range(n):
            k = (i + 1) % n; m = sub(mul(add(A[i], B[k]), 0.5), c)                 # (triangles: the corner shade of a bent face looks from behind it and comes out black)
            for q in ([A[i], A[k], B[k]], [A[i], B[k], B[i]]): dm.poly_n(q, (m[0], m[1], 0.3), mat)
    dm.poly_n(R[-1], Z, mat)
    for i in (1, 5):
        p = R[0][i]; box(dm, p[0] - 0.19, p[0] + 0.19, p[1] - 0.07, p[1] + 0.05, z, z + 0.18, "IW_Bldg_F8Concrete")


def ladder(dm, F, a, h, r, mat="IW_Bldg_AluFrame"):
    for x in (a - 0.20, a + 0.20):
        pipe4(dm, F.P(x, 0.09, 0.50), F.P(x, h, 0.05), 0.035, mat)
    for i in range(1, 8):
        t = i / 8.0; pipe4(dm, F.P(a - 0.19, 0.09 + (h - 0.09) * t, 0.50 - 0.45 * t), F.P(a + 0.19, 0.09 + (h - 0.09) * t, 0.50 - 0.45 * t), 0.022, mat)


def shelf(dm, F, a0, a1, r, z=0.0, levels=(0.45, 0.95, 1.45), depth=0.42):
    """A rack of angle iron with boxes, tins and a crate."""
    for a in (a0, a1 - 0.04):
        for d in (0.04, depth):
            fbox(dm, F, a, a + 0.04, z, z + levels[-1] + 0.35, d - 0.03, d, GREY, skip_back=False, extra_skip=[Z, DOWN])
    for lv in levels:
        fbox(dm, F, a0, a1, z + lv, z + lv + 0.025, 0.02, depth, "IW_Bldg_Plywood", skip_back=False)
        a = a0 + 0.08
        while a < a1 - 0.25:
            w, h = r.uniform(0.14, 0.42), r.uniform(0.12, 0.30); m = r.choice(("IW_Bldg_Pallet", "IW_Bldg_Plywood", "IW_Bldg_Crate", GREY, "IW_Bldg_PotWhite", "IW_Bldg_DrumBlue"))
            if a + w < a1 - 0.05:
                fbox(dm, F, a, a + w, z + lv + 0.025, z + lv + 0.025 + h, 0.06, depth - r.uniform(0.02, 0.12), m, extra_skip=[DOWN])
            a += w + r.uniform(0.03, 0.22)


# ================================================================================================ the eight
def _workshop(s):
    """J1: a carpenter's workshop, gable to the yard, green sheet; a closed lean-to in another colour, set back, came later."""
    s.slab(0.12); mb, r = s.mb, s.r; W, D, H = s.W, s.D, s.H
    main, late = W_("Corrugated_Green"), W_("Corrugated_Cream")
    xm = s.x0 + 4.55; k = 0.30; c = (s.x0 + xm) / 2; zt = H - 0.09 - k * (xm - s.x0) / 2
    prof = lambda x, y: zt + k * ((xm - s.x0) / 2 - abs(x - c))
    F = s.box_facades(s.x0, xm, s.y0, s.y1)
    for i, f in enumerate(F):
        s.wall(f, 0, f.L, 0.27, zt, main, prof if i in (0, 2) else None, [f.L / 2] if i in (0, 2) else (), foot=0.15)
    ys = s.y0 + 0.75; kl = 0.20; zl = 3.05
    G = s.box_facades(xm - 0.001, s.x1, ys, s.y1); lo = zl - kl * (s.x1 - xm); pl = lambda x, y: zl - kl * (x - xm)
    for i in (0, 1, 2):
        s.wall(G[i], 0, G[i].L, 0.27, lo, late, pl if i != 1 else None, foot=0.15)
    for x, y, sx, sy, m, z in ((s.x0, s.y0, 1, 1, main, zt), (xm, s.y0, -1, 1, main, zt), (s.x0, s.y1, 1, -1, main, zt), (s.x1, ys, -1, 1, late, lo), (s.x1, s.y1, -1, -1, late, lo)):
        s.corner(x, y, sx, sy, 0.28, z, m)
    # hanging doors on a rail, one pushed back a hand
    a0 = 0.62; am = a0 + 1.365; a1 = a0 + 2.73; h = 2.62
    s.mb.poly_n([F[0].P(a0, 0.12, 0.013), F[0].P(a1, 0.12, 0.013), F[0].P(a1, h, 0.013), F[0].P(a0, h, 0.013)], F[0].n, DARK)
    s.steel_leaf(F[0], a0 - 0.05, am + 0.03, 0.15, h, 0.035, "IW_Bldg_ShedDoorBlue", 0.0, 1)
    s.steel_leaf(F[0], am + 0.10, a1 + 0.16, 0.17, h + 0.01, 0.10, "IW_Bldg_ShedDoorBlue", 0.022, -1)
    s.rail(F[0], a0 - 0.15, a1 + 0.35, h + 0.03, 0.36, GALV)
    window(mb, F[3], F[3].L - 2.0, 1.35, 1.65, 0.85, r, small=True, frame=GREY, kind="sash", hisashi=0.0, screen=False, glass=dark_pane(WIRED))
    fbox(s.dm, F[3], F[3].L - 2.0 + 0.03, F[3].L - 2.0 + 0.84, 1.37, 2.19, 0.030, 0.042, "IW_Bldg_Plywood")          # a pane that broke: a board
    door(mb, G[0], 0.98, 0.78, 1.90, "steel", z=0.12, canopy=False, frame=GREY)
    s.bulb(G[0], 1.62, 2.18)
    s.patch(F[0], 3.95, 0.55, 0.85, 1.55, W_("Corrugated_Steel"), 0.012)
    s.patch(F[3], 1.4, 0.30, 1.8, 0.75, W_("Corrugated_Rust"), -0.008)
    gable_roof_on(mb, s.x0, xm, s.y0, s.y1, zt, k, "y", "IW_Roof_MetalRed", main, eave=0.22, verge=0.16, tri=False, sheet="bar", eave_kind="slope", soffit="IW_Bldg_Plywood", fascia=GREY, gutter=False, snow=False, pipes=False)
    s.tin(xm, s.x1 + 0.17, ys - 0.10, s.y1 + 0.08, pl, "x+", W_("Corrugated_Zinc"))
    pipe_down(s.dm, G[1], 0.2, lo - 0.16, 0.0, "IW_Bldg_PipeGrey", swan=0.17)
    # flue of the stove, ventilator on the ridge
    f = F[3]; q = [f.P(1.0, 2.35, 0.0), f.P(1.0, 2.35, 0.28), f.P(1.0, zt + 1.0, 0.28)]
    tube(s.dm, q, 0.055, GALV, sides=8); tube(s.dm, [f.P(1.0, zt + 1.05, 0.28), f.P(1.0, zt + 1.13, 0.28)], 0.10, GALV, sides=8, caps=True)
    drum(s.dm, F[0], 4.18, 0.34, 0.12); crates(s.dm, G[1], 3.6, r, 3, z=0.12)
    s.lean(0.010, 0.0, 0.0012)


def _false_front(s):
    """J2: a garage that wants to be a shop: a straight front panel before a low shed."""
    s.slab(0.08); mb, r = s.mb, s.r; W, D, H = s.W, s.D, s.H
    fr, fl = W_("Corrugated_Cream"), W_("Corrugated_Steel")
    zh, k = 3.42, 0.10; e = 0.10; yb = s.y0 + 0.14
    zt = zh - k * (s.y1 - yb); prof = lambda x, y: zh - k * (y - yb)
    P = s.box_facades(s.x0, s.x1, s.y0, yb)
    s.wall(P[0], 0, W, 0.08, H - 0.03, fr)
    for i in (1, 3):
        s.wall(P[i], 0, 0.14, 0.08, H - 0.03, fr)
    s.wall(P[2], 0, W, 2.6, H - 0.03, fl)                      # the back of the panel over the roof
    coping(s.dm, s.x0, s.x1, s.y0, yb, H, GREY, h=0.05, out=0.015)
    F = s.box_facades(s.x0 + e, s.x1 - e, yb, s.y1)
    for i in (1, 2, 3):
        s.wall(F[i], 0, F[i].L, 0.22, zt, fl, prof if i != 2 else None, foot=0.14)
    for x, sx in ((s.x0 + e, 1), (s.x1 - e, -1)):
        s.corner(x, s.y1, sx, -1, 0.24, zt, fl)
    for x, sx in ((s.x0, 1), (s.x1, -1)):
        s.corner(x, s.y0, sx, 1, 0.09, H - 0.06, fr)
    a0 = 0.32; shutter(mb, P[0], a0, a0 + 2.73, 2.32)
    door(mb, P[0], a0 + 2.73 + 0.80, 0.78, 1.92, "steel", z=0.08, canopy=False, frame=GREY)
    # sign panel nobody has written on again: frame, faded sheet, holes of the letters
    fbox(s.dm, P[0], 0.45, 3.15, 2.92, 3.62, 0.0, 0.07, "IW_Bldg_ShedCream")
    for z in (2.90, 3.60): fbox(s.dm, P[0], 0.42, 3.18, z, z + 0.04, 0.0, 0.085, GREY)
    for a in (0.42, 3.14): fbox(s.dm, P[0], a, a + 0.04, 2.94, 3.60, 0.0, 0.084, GREY, extra_skip=[Z, DOWN])
    for i in range(5):
        for z in (3.12, 3.42): frect(s.dm, P[0], 0.75 + 0.5 * i, 0.765 + 0.5 * i, z, z + 0.015, 0.0735, DARK)
    CTX.notes.setdefault("stains", []).extend([(P[0], 0.6, 2.88, 0.10, "rust"), (P[0], 2.9, 2.88, 0.14, "rust")])
    s.bulb(P[0], a0 + 2.73 + 0.80, 2.28)
    window(mb, F[1], 2.6, 1.62, 1.65, 0.60, r, small=True, grille=True, frame=GREY, kind="sash", hisashi=0.0, screen=False, glass=dark_pane(FROST_OLD))
    vent_hood(mb, F[1], 5.2, 2.35)
    s.patch(F[1], 4.6, 0.22, 1.2, 0.85, W_("Corrugated_Rust"), 0.01); s.patch(F[3], 2.2, 0.3, 0.9, 1.9, W_("Corrugated_Blue"), -0.012)
    gable_roof_on(mb, s.x0 + e, s.x1 - e, yb + 0.02, s.y1, zt, k, "x", "IW_Roof_MetalBlue", fl, kind="shed", eave=0.22, verge=0.08, high=-1, high_eave=0.0, tri=False, sheet="bar", eave_kind="slope", soffit="IW_Bldg_Plywood",
                  fascia=GREY, gutter_kind="square", snow=False, pipes=False)
    pipe_down(s.dm, F[2], 0.2, zt - 0.17, 0.0, "IW_Bldg_PipeGrey", swan=0.2)
    acunit(mb, F[3], 5.4, 0.14)
    ladder(s.dm, F[1], 6.1, 2.5, r)
    s.lean(0.0, 0.006, 0.0)


def _unit(s, cx, cy, turn, w, d, h, n, body, leaf, side, lean, z=0.08):
    """A garden shed of steel sheet (物置) on blocks: folded side sheets, a frame round n sliding doors, a flat roof that falls to the back. Its own axes: front = -y before the turn."""
    from .core import MB
    m, t = MB(), MB(); F = rect_facades(-w / 2, w / 2, -d / 2, d / 2); zb = z + 0.13
    for x in (-w / 2 + 0.10, w / 2 - 0.10) + ((0.0,) if w > 2.2 else ()):
        for y in (-d / 2 + 0.10, d / 2 - 0.10):
            box(m, x - 0.095, x + 0.095, y - 0.095, y + 0.095, z, zb, "IW_Bldg_F8Concrete", skip=(DOWN, Z))
    box(m, -w / 2, w / 2, -d / 2, d / 2, zb, zb + 0.09, leaf, skip=(Z,))
    z1 = zb + h - 0.13; zs = zb + 0.09
    for i in (1, 2, 3):
        L = F[i].L; frect(m, F[i], 0.0, L, zs, z1, -0.012, side)
        for k, a in enumerate((0.0, L - 0.05)):
            if (i, k) not in ((1, 0), (3, 1)):                     # (the front posts stand there)
                fbox(t, F[i], a, a + 0.05, zs, z1, -0.012, 0.0, body, extra_skip=[Z, DOWN] + ([mul(F[i].r, (-1, 1)[k])] if i == 2 else []))
    # front: posts, head, doors one behind the other
    f = F[0]; frect(m, f, 0.05, w - 0.05, zs, z1, -0.075, DARK)
    for a in (0.0, w - 0.06): fbox(m, f, a, a + 0.06, zs, z1, -0.08, 0.0, body, skip_back=False, extra_skip=[Z, DOWN])
    fbox(m, f, 0.06, w - 0.06, z1 - 0.16, z1, -0.07, 0.004, body); lw = (w - 0.12) / n
    for i in range(n):
        a0, a1 = 0.06 + lw * i - (0.02 if i else 0), 0.06 + lw * (i + 1) + (0.0 if i == n - 1 else 0.02); e = -0.060 + 0.020 * (i % 2)
        fbox(m, f, a0, a1, zs + 0.012, z1 - 0.165, e - 0.02, e, leaf, extra_skip=[DOWN])
        k = max(2, int((a1 - a0) / 0.22))
        for j in range(1, k):
            a = a0 + (a1 - a0) * j / k; fbox(t, f, a - 0.012, a + 0.012, zs + 0.03, z1 - 0.19, e, e + 0.006, leaf, extra_skip=[Z, DOWN])
        g = a1 - 0.07 if i < n - 1 else a0 + 0.07; fbox(t, f, g - 0.022, g + 0.022, zs + 0.75, zs + 1.05, e, e + 0.012, DARK)
    # roof: a tray with a folded edge, higher in front
    o, u = 0.07, 0.10; q = [(-w / 2 - o, -d / 2 - u, z1 + 0.075), (w / 2 + o, -d / 2 - u, z1 + 0.075), (w / 2 + o, d / 2 + o, z1 + 0.030), (-w / 2 - o, d / 2 + o, z1 + 0.030)]
    m.poly_n(q, Z, body); m.poly_n([(x, y, z1 - 0.004) for x, y, _ in q], DOWN, body)
    for i in range(4):
        p0, p1 = q[i], q[(i + 1) % 4]; m.poly_n([p0, p1, (p1[0], p1[1], z1 - 0.004), (p0[0], p0[1], z1 - 0.004)], ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, 0.0), leaf)
    ribs = int(w / 0.45)
    for i in range(1, ribs):
        x = -w / 2 + w * i / ribs; pipe4(t, (x, -d / 2 - u + 0.02, z1 + 0.080), (x, d / 2 + o - 0.02, z1 + 0.036), 0.030, body)
    c, sn = math.cos(turn), math.sin(turn)
    for src, dst in ((m, s.mb), (t, s.dm)):
        src.V[:] = [(cx + (x + lean[0] * (zz - z)) * c - (y + lean[1] * (zz - z)) * sn, cy + (x + lean[0] * (zz - z)) * sn + (y + lean[1] * (zz - z)) * c, zz) for x, y, zz in src.V]
        dst.append(src)


def _garden_sheds(s):
    """Two garden sheds of steel sheet on the floor of a shed that is gone; what did not go in stands beside."""
    s.slab(0.08); r = s.r; W, D = s.W, s.D; c = W_("Spandrel_White")
    _unit(s, s.x0 + 1.55, s.y1 - 1.45, 0.02, 2.66, 2.10, 2.12, 3, "IW_Bldg_ShedCream", "IW_Bldg_ShedGreen", W_("Spandrel_White"), (0.0, 0.006))
    _unit(s, s.x1 - 0.72, s.y0 + 2.35, -math.pi / 2 - 0.05, 1.80, 0.92, 1.82, 2, "IW_Bldg_ShedGrey", "IW_Bldg_ShedBrown", W_("Spandrel_Grey"), (0.010, 0.020))
    G = s.Fs[3]                                                # left edge of the floor, seen from outside: things lie along it
    Fi = Fa((s.x1, s.y1 - 0.25, 0.0), (-1, 0, 0), (0, -1, 0), W)
    pole_pile(s.dm, Fa((s.x0 + 0.35, s.y1 - 2.95, 0.08), (0, -1, 0), (1, 0, 0), 3.0), 0.1, 2.7, 0.0, 0.42, 0.0, 2, r, 0.05)
    crates(s.dm, Fi, 0.9, r, 3, z=0.08); drum(s.dm, Fi, 1.62, 0.36, 0.08, "IW_Bldg_ShedGreen")
    for i, (x, y) in enumerate(((0.0, 0.0), (0.21, 0.02), (0.10, 0.01))):          # concrete blocks left over
        box(s.dm, s.x0 + 0.5 + x, s.x0 + 0.69 + x, s.y0 + 0.5 + y, s.y0 + 0.89 + y, 0.08 + 0.10 * (i == 2) * 1.9, 0.27 + 0.19 * (i == 2), "IW_Bldg_F8Concrete")
    # clothes posts of the household behind
    for x in (s.x0 + 0.75, s.x1 - 1.35):
        s.post(x, s.y0 + 1.15, 1.78, 0.05, 0.08, GALV, False)
        for z in (1.40, 1.70): fbox(s.dm, Fa((x, s.y0 + 1.125, 0.0), (1, 0, 0), (0, -1, 0), 0.05), -0.012, 0.012, z, z + 0.05, 0.0, 0.07, GALV)
    tube(s.dm, [(s.x0 + 0.45, s.y0 + 1.09, 1.735), (s.x1 - 0.95, s.y0 + 1.085, 1.745)], 0.015, "IW_Bldg_AluFrame", sides=6, caps=True)


def _timber_store(s):
    """A timber store: grey boards, tin nailed over them where the rain hits, a lean-to on posts with poles under it."""
    s.slab(0.10); mb, r = s.mb, s.r; W, D, H = s.W, s.D, s.H
    wood, tin, rust = W_("Boards_Weathered"), W_("Corrugated_Steel"), W_("Corrugated_Rust")
    xm = s.x0 + 3.42; k = 0.42; zt = H - 0.09 - k * (xm - s.x0) / 2; c = (s.x0 + xm) / 2
    prof = lambda x, y: zt + k * ((xm - s.x0) / 2 - abs(x - c))
    F = s.box_facades(s.x0, xm, s.y0 + 0.02, s.y1); f, L = F[0], F[0].L
    s.wall(F[0], 0, L, 0.26, zt, wood, prof, [L / 2], foot=0.16); s.wall(F[1], 0, F[1].L, 0.26, zt, wood, foot=0.16)
    s.wall(F[2], 0, L, 0.26, zt, rust, prof, [L / 2], foot=0.16)
    s.wall(F[3], 0, F[3].L, 0.26, 1.46, rust, foot=0.16); s.wall(F[3], 0, F[3].L, 1.46, zt, wood)
    for x, y, sx, sy in ((s.x0, s.y0 + 0.02, 1, 1), (xm, s.y0 + 0.02, -1, 1), (s.x0, s.y1, 1, -1), (xm, s.y1, -1, -1)):          # corner posts one sees
        box(mb, x - (0.02 if sx > 0 else 0.10), x + (0.10 if sx > 0 else 0.02), y - (0.02 if sy > 0 else 0.10), y + (0.10 if sy > 0 else 0.02), 0.26, zt, OLDWOOD, skip=(DOWN, Z))
    # plank doors on a rail: the right one stands open a hand, behind it is night
    h = 2.26; a0, a1 = L / 2 - 0.98, L / 2 + 0.98
    s.hole(f, a0 + 0.02, a1 - 0.02, 0.10, h, 0.6)
    s.planks(f, a0 - 0.04, L / 2 + 0.02, 0.13, h + 0.02, 0.030); s.planks(f, L / 2 + 0.24, a1 + 0.26, 0.15, h + 0.03, 0.055, droop=0.03)
    for a, d in ((L / 2 - 0.07, 0.054), (L / 2 + 0.33, 0.079)): fbox(s.dm, f, a - 0.015, a + 0.015, 1.0, 1.24, d, d + 0.03, DARK)
    s.rail(f, a0 - 0.10, a1 + 0.42, h + 0.05, 0.30, GALV)
    s.planks(f, L / 2 - 0.38, L / 2 + 0.38, 2.78, 3.42, 0.004, cross=1)                               # hatch of the loft
    fbox(s.dm, f, L / 2 - 0.05, L / 2 + 0.05, 3.50, 3.60, 0.0, 0.42, OLDWOOD)
    s.bars(F[3], 1.9, 1.62, 0.80, 0.46); s.bars(F[3], 4.4, 1.62, 0.80, 0.46)
    s.patch(F[3], 3.2, 0.30, 0.95, 1.30, tin, 0.015); s.patch(F[3], 5.55, 1.5, 0.75, 1.2, tin, -0.01); s.patch(f, 0.40, 0.28, 0.62, 0.95, rust, 0.02)
    s.bulb(f, 0.36, 2.20)
    gable_roof_on(mb, s.x0, xm, s.y0 + 0.02, s.y1, zt, k, "y", "IW_Roof_MetalRed", wood, eave=0.24, verge=0.24, tri=False, sheet="bar", eave_kind="slope", soffit="IW_Bldg_PlankGrey", fascia="IW_Bldg_PlankGrey",
                  barge="IW_Bldg_PlankGrey", gutter=False, snow=False, pipes=False)
    # the lean-to
    zl, kl, dl = 2.66, 0.20, s.x1 - xm + 0.12
    s.tin(xm, xm + dl, s.y0 + 0.24, s.y1 - 0.28, lambda x, y: zl - kl * (x - xm), "x+", rust)
    xp = s.x1 - 0.12; zb = zl - kl * (xp - xm) - 0.05
    for y in (s.y0 + 0.36, s.y0 + D * 0.5, s.y1 - 0.42):
        s.post(xp, y, zb, 0.10)
        pipe4(s.dm, (xm, y, zl - 0.09), (xp + 0.05, y, zb - 0.0), 0.075, OLDWOOD)
    box(s.dm, xp - 0.045, xp + 0.045, s.y0 + 0.30, s.y1 - 0.36, zb - 0.13, zb, OLDWOOD, skip=())
    pole_pile(s.dm, F[1], 1.0, 4.9, 0.10, 1.15, 0.20, 4, r, 0.075)
    for y in (s.y0 + 1.5, s.y0 + 4.3): box(s.dm, xm + 0.06, xm + 1.20, y - 0.05, y + 0.05, 0.10, 0.20, OLDWOOD)
    heap(s.dm, F[1], 5.4, 0.62, 0.95, 0.75, r, 0.10)
    for i in range(4):                                         # bean poles that lean in the corner
        pipe4(s.dm, F[1].P(0.42 + 0.07 * i, 0.10, 0.50 + 0.03 * i), F[1].P(0.50 + 0.05 * i, 2.35 + 0.05 * i, 0.03), 0.026, "IW_Bldg_PlankPale")
    s.lean(0.016, -0.004, 0.0015)


def _tin_barn(s):
    """A tall store of blue sheet with one big hanging door; the roof falls to the side."""
    s.slab(0.10); mb, r = s.mb, s.r; W, D, H = s.W, s.D, s.H
    blue, rust = W_("Corrugated_Blue"), W_("Corrugated_Rust"); k = 0.16
    zt = H - 0.07 - k * W; prof = lambda x, y: zt + k * (s.x1 - x)
    for i, f in enumerate(s.Fs):
        s.wall(f, 0, f.L, 0.24, zt if i != 3 else H - 0.08, rust if i == 2 else blue, prof if i in (0, 2) else None, foot=0.14)
    for x, y, sx, sy in ((s.x0, s.y0, 1, 1), (s.x1, s.y0, -1, 1), (s.x0, s.y1, 1, -1), (s.x1, s.y1, -1, -1)):
        s.corner(x, y, sx, sy, 0.26, prof(x, y) - 0.02, blue)
    f = s.Fs[0]; a0, h = 0.55, 2.95
    s.mb.poly_n([f.P(a0 + 0.05, 0.10, 0.014), f.P(a0 + 2.55, 0.10, 0.014), f.P(a0 + 2.55, h, 0.014), f.P(a0 + 0.05, h, 0.014)], f.n, DARK)
    s.steel_leaf(f, a0 + 0.14, a0 + 2.75, 0.13, h, 0.05, "IW_Bldg_ShedDoorGreen", 0.035, 1)
    fbox(s.dm, f, a0 + 0.30, a0 + 0.34, 1.05, 1.32, 0.10, 0.13, DARK)
    s.rail(f, a0 - 0.05, a0 + 4.3, h + 0.04, 0.34, GALV)
    window(mb, f, 4.35, 1.45, 0.80, 0.55, r, small=True, frame=GREY, kind="louver", hisashi=0.0, screen=False, glass=dark_pane(FROST_OLD))
    s.patch(f, 4.45, 0.26, 1.35, 0.80, rust, 0.012); s.patch(s.Fs[1], 1.1, 0.26, 1.5, 1.1, rust, -0.01); s.patch(s.Fs[1], 3.5, 1.25, 0.8, 1.7, W_("Corrugated_Steel"), 0.02); s.patch(s.Fs[3], 3.0, 0.26, 2.2, 0.65, rust, 0.0)
    s.bars(s.Fs[1], 2.5, 2.05, 0.7, 0.45)
    s.tin(s.x0 - 0.10, s.x1 + 0.22, s.y0 - 0.14, s.y1 + 0.12, prof, "x+", W_("Corrugated_Zinc"))
    s.bulb(f, 4.35, 2.35)
    drum(s.dm, s.Fs[1], 4.45, 0.36, 0.0, "IW_Bldg_F8Rust"); drum(s.dm, s.Fs[1], 3.80, 0.40, 0.0)
    for i in range(3):                                         # sheets kept for the next patch
        d = 0.10 + 0.035 * i; obox(s.dm, s.Fs[3].P(1.0 + 0.1 * i, 0.0, d + 0.22), mul(s.Fs[3].r, 1.7), sub(s.Fs[3].P(0, 0.85, d), s.Fs[3].P(0, 0.0, d + 0.22)), mul(s.Fs[3].n, 0.012), rust)
    s.lean(-0.010, 0.012, 0.0)


def _prefab(s):
    """A prefab hut (プレハブ): panels between steel posts on a frame of steel, low roof that sticks out, aluminium door, one row of windows."""
    s.slab(0.06); mb, r = s.mb, s.r; W, D = s.W, s.D; wm = W_("Trim_White")
    x0, x1, y0, y1 = s.x0 + 0.15, s.x1 - 0.15, s.y0 + 0.30, s.y1 - 0.20; F = s.box_facades(x0, x1, y0, y1); zb, zt = 0.26, 2.72; k = 0.09
    c = 0.0; zh = zt; prof = lambda x, y: zt + k * ((x1 - x0) / 2 - abs(x))
    for x in (x0 + 0.1, 0.0, x1 - 0.1):
        for y in (y0 + 0.1, 0.0, y1 - 0.1): box(s.dm, x - 0.10, x + 0.10, y - 0.10, y + 0.10, 0.06, 0.16, "IW_Bldg_F8Concrete", skip=(DOWN, Z))
    box(mb, x0 + 0.02, x1 - 0.02, y0 + 0.02, y1 - 0.02, 0.16, zb, GREY, skip=(Z,))
    for i, f in enumerate(F):
        s.wall(f, 0, f.L, zb, zt, wm, prof if i in (0, 2) else None, [f.L / 2] if i in (0, 2) else ())
        n = int(round(f.L / 0.92))
        for q in range(n + 1):                                 # the posts that hold the panels
            a = f.L * q / n; z = zt if i in (1, 3) else prof(f.P(a, 0)[0], 0)
            if q in (0, n): fbox(s.dm, f, a - (0.0 if q == 0 else 0.05), a + (0.05 if q == 0 else 0.0), zb, z - 0.01, 0.0, 0.028, "IW_Bldg_ShedDoorBlue", extra_skip=[Z, DOWN])
            elif not (i == 0 and (0.3 < a < 1.3 or 1.8 < a < 3.7)): fbox(s.dm, f, a - 0.02, a + 0.02, zb, z - 0.01, 0.0, 0.022, GREY, extra_skip=[Z, DOWN])
        fbox(s.dm, f, 0.0, f.L, zb - 0.01, zb + 0.06, 0.0, 0.034, "IW_Bldg_ShedDoorBlue")
    door(mb, F[0], 0.80, 0.80, 1.92, "steel", z=0.28, canopy=False, frame="IW_Bldg_AluFrame")
    window(mb, F[0], 2.75, 1.08, 1.70, 0.90, r, small=True, frame="IW_Bldg_AluFrame", kind="sash", hisashi=0.0, screen=False, grille=True, glass=dark_pane(FROST_OLD))
    window(mb, F[1], F[1].L / 2, 1.08, 1.70, 0.90, r, small=True, frame="IW_Bldg_AluFrame", kind="sash", hisashi=0.0, screen=False, glass=dark_pane(FROST_OLD))
    gable_roof_on(mb, x0, x1, y0, y1, zt, k, "y", "IW_Roof_MetalDark", wm, eave=0.18, verge=0.30, tri=False, sheet="bar", eave_kind="slope", soffit="IW_Bldg_ShedCream", fascia=GREY, gutter_kind="square", snow=False, pipes=False)
    pipe_down(s.dm, F[1], F[1].L - 0.2, zt - 0.15, 0.0, "IW_Bldg_PipeGrey", swan=0.16)
    for a, z in ((0.8, 0.0),):                                 # two steps of blocks before the door
        for i in range(2): box(mb, x0 + 0.42 + 0.39 * i, x0 + 0.80 + 0.39 * i, y0 - 0.28, y0 - 0.08, 0.06, 0.25, "IW_Bldg_F8Concrete")
    acunit(mb, F[1], 0.75, 0.10); s.bulb(F[0], 1.45, 2.22)
    vent_hood(mb, F[3], 1.0, 2.2)
    CTX.notes["wall_age"] = 0.35


def _block_garage(s):
    """A garage of concrete blocks with tin in the gable and a roof of wavy sheet."""
    s.slab(0.08); mb, r = s.mb, s.r; W, D, H = s.W, s.D, s.H
    k = 0.34; zt = H - 0.09 - k * W / 2; prof = lambda x, y: zt + k * (W / 2 - abs(x)); blk, tin = "IW_Bldg_BlockWall", W_("Corrugated_Zinc"); F = s.Fs
    for i, f in enumerate(F):
        s.wall(f, 0, f.L, 0.08, zt, blk)
        if i in (0, 2):
            s.mb.poly_n([f.P(0, zt, -0.03), f.P(W, zt, -0.03), f.P(W / 2, zt + k * W / 2, -0.03)], f.n, tin)
            fbox(s.dm, f, 0.0, W, zt - 0.01, zt + 0.05, -0.04, 0.02, OLDWOOD)
    a0 = 0.42; h = 2.30; shutter(mb, F[0], a0, a0 + 2.55, h)
    door(mb, F[0], 3.72, 0.72, 1.86, "steel", z=0.08, canopy=False, frame=GREY)
    window(mb, F[1], 2.2, 1.50, 0.80, 0.55, r, small=True, frame=GREY, kind="louver", hisashi=0.0, screen=False, glass=dark_pane(FROST_OLD)); s.bars(F[3], 3.9, 1.60, 0.70, 0.42)
    for x0, x1, fall in ((s.x0 - 0.22, 0.0, "x-"), (0.0, s.x1 + 0.22, "x+")):
        s.tin(x0, x1, s.y0 - 0.20, s.y1 + 0.16, prof, fall, W_("Corrugated_Zinc"), ridge=True)
    for f in (F[1], F[3]): box_gutter(s.dm, f, -0.16, D + 0.12, zt - k * 0.22 - 0.012, 0.225, "IW_Bldg_PipeGrey")
    pipe_down(s.dm, F[1], 0.25, zt - 0.20, 0.0, "IW_Bldg_PipeGrey", swan=0.18); pipe_down(s.dm, F[3], D - 0.25, zt - 0.20, 0.9, "IW_Bldg_PipeGrey", swan=0.18)
    s.bulb(F[0], 3.72, 2.18)
    drum(s.dm, F[3], D - 0.28, 0.36, 0.0, "IW_Bldg_F8Blue")                                             # rain butt under the broken pipe
    tyres(s.dm, F[1], 3.3, 0.36, 0.0, 4, r); ladder(s.dm, F[1], 5.4, 2.3, r)
    CTX.notes.setdefault("stains", []).extend([(F[0], a0 + 0.2, zt, 0.4, "water"), (F[3], D - 0.4, 0.0, 0.8, "drain")])


def _car_shed(s):
    """J3: an open car shed of three bays, one of them closed with sheet; posts on stones, light through three yellowed plastic sheets."""
    s.slab(0.08, "IW_Bldg_WConcrete_Old"); mb, dm, r = s.mb, s.dm, s.r; W, D, H = s.W, s.D, s.H
    tin, rust = W_("Corrugated_Steel"), W_("Corrugated_Rust"); k = 0.15
    zh = H - 0.10; zt = zh - k * D; prof = lambda x, y: zh - k * (y - s.y0); F = s.Fs; T = 0.05
    xb = s.x0 + 2.22                                           # the closed bay ends here
    def both(f, a0, a1, z0, mat, inner, top):
        """A sheet wall seen from both sides: outside pending, inside on the frame."""
        s.wall(f, a0, a1, z0, top, mat, prof if f is not F[2] else None)
        q = [f.P(a0 + T, z0, -T), f.P(a1 - T, z0, -T)] + [f.P(a, prof(*f.P(a, 0)[:2]) - 0.02, -T) for a in (a1 - T, a0 + T)]
        mb.poly_n(q, mul(f.n, -1), inner)
        mb.poly_n([f.P(a0, z0, 0.0), f.P(a1, z0, 0.0), f.P(a1, z0, -T), f.P(a0, z0, -T)], DOWN, inner)
    both(F[1], 0.0, D, 0.20, tin, tin, zt); both(F[2], 0.0, W, 0.23, rust, tin, zt); both(F[3], 0.0, D, 0.20, rust, tin, zt)
    P = Fa((xb, s.y0, 0.0), (0, 1, 0), (1, 0, 0), D)           # partition, and the closed front of the first bay
    mb.poly_n([P.P(0.0, 0.10, 0.0), P.P(D - T, 0.10, 0.0), P.P(D - T, prof(0, s.y1) - 0.03, 0.0), P.P(0.0, prof(0, s.y0) - 0.03, 0.0)], P.n, tin)
    s.wall(F[0], 0.0, 2.22, 0.12, zh - 0.02, tin)
    mb.poly_n([F[0].P(2.22, 0.12, 0.0), F[0].P(2.22, zh - 0.02, 0.0), F[0].P(2.22, zh - 0.02, -T), F[0].P(2.22, 0.12, -T)], (1, 0, 0), tin)
    s.planks(F[0], 0.62, 1.50, 0.12, 1.98, 0.016, droop=0.02); fbox(dm, F[0], 1.38, 1.42, 1.0, 1.10, 0.038, 0.06, DARK)
    s.patch(F[0], 1.85, 0.14, 0.62, 1.1, rust, 0.015); s.patch(F[1], 1.4, 0.22, 1.7, 0.8, rust, 0.01)
    # frame
    beam = 2.92
    for x in (xb, xb + (s.x1 - xb) / 2, s.x1 - 0.07):
        y = s.y0 + 0.09
        s.post(x, y, prof(0, y) - 0.02, 0.105)
        pipe4(dm, (x, s.y0 + 0.05, prof(0, s.y0) - 0.09), (x, s.y1 - 0.06, zt - 0.08), 0.10, OLDWOOD)
        for sg in (-1, 1):
            if s.x0 + 0.3 < x + sg * 0.55 < s.x1 and not (x == xb and sg < 0): pipe4(dm, (x, y, beam - 0.55), (x + sg * 0.55, y, beam), 0.07, OLDWOOD)
    box(dm, xb, s.x1 - 0.02, s.y0 + 0.04, s.y0 + 0.15, beam, beam + 0.17, OLDWOOD, skip=())
    for y in (0.0, 0.33, 0.66):                                # purlins under the sheets
        yy = s.y0 + 0.75 + y * (D - 1.0); box(dm, s.x0 + 0.06, s.x1 - 0.06, yy - 0.035, yy + 0.035, prof(0, yy) - 0.115, prof(0, yy) - 0.035, OLDWOOD, skip=(Z,))
    s.tin(s.x0 - 0.10, s.x1 + 0.12, s.y0 - 0.30, s.y1 + 0.15, prof, "y+", W_("Corrugated_Zinc"), under=rust)
    # inside: rack, tyres, bundled poles on the wall, something under a sheet
    B = Fa((s.x1 - T, s.y1 - T, 0.0), (-1, 0, 0), (0, -1, 0), W); R = Fa((s.x1 - T, s.y0, 0.0), (0, 1, 0), (-1, 0, 0), D); R = Fa((s.x1 - T, s.y1, 0.0), (0, -1, 0), (-1, 0, 0), D)
    shelf(dm, B, 0.35, 1.95, r, 0.08); tyres(dm, B, 2.45, 0.40, 0.08, 4, r); heap(dm, B, 3.55, 0.75, 1.35, 0.95, r, 0.08)
    for i in range(4):
        z = 1.75 + 0.07 * (i // 2); d = 0.12 + 0.075 * (i % 2); tube(dm, [R.P(0.5 + 0.1 * i, z, d), R.P(3.9 - 0.12 * i, z + 0.01, d)], 0.030, "IW_Bldg_PlankPale", sides=6, caps=True)
    for a in (1.0, 3.2): fbox(dm, R, a - 0.02, a + 0.02, 1.68, 1.72, 0.0, 0.26, GREY)
    s.bulb(Fa((s.x1, s.y0 + 0.16, 0.0), (-1, 0, 0), (0, 1, 0), W), 1.25, beam - 0.28)
    crates(dm, F[1], 3.9, r, 2)
    s.lean(0.012, 0.004, 0.0)


SHEDS = {"b_u2_j_023": _workshop, "b_u2_j_025": _false_front, "b_u2_j_028": _garden_sheds, "b_u2_j_030": _car_shed, "b_u2_j_031": _timber_store, "b_u2_j_032": _tin_barn, "b_u2_j_033": _prefab, "b_u2_j_035": _block_garage}


def build_workshop(mb, b, rng):
    """U2 type J: one-storey back-land workshop / storage building / garage (作業所・倉庫・車庫), 4-8 m x 5-10 m."""
    FILL["workshops"] += 1
    f = SHEDS.get(b["id"]) or own_rng("form").choice((_false_front, _timber_store, _tin_barn, _block_garage, _garden_sheds))
    FILL["j" + f.__name__] = FILL.get("j" + f.__name__, 0) + 1
    CTX.roof_style = "metal"
    f(_Shed(mb, b))
