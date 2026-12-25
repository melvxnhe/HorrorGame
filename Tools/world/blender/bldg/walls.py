"""walls.py - the outer walls: their materials, the queue of pending wall quads into which windows and doors cut their openings, free places on a facade,
corner trims, the siding of the ground floors and the vents at their feet. Used by buildings.py; contracts: Design/AssetQuality/buildings/MODULES.md."""
import math

from .core import CTX, M, T, dmb, dot, fbox, frect, own_rng, rect_facades, slots, sub
from window_rims import rim_look

# walls (W§4: mortar beige/grey, ribbed siding, galvalume, brick tile, mosaic, white panel, dark timber)
M("IW_Bldg_MortarBeige", (0.90, 0.82, 0.68), T("Mortar"), T("Mortar", "Normal"), 0.08, tiling=(0.25, 0.25))
M("IW_Bldg_MortarGrey", (0.74, 0.74, 0.72), T("Mortar"), T("Mortar", "Normal"), 0.08, tiling=(0.25, 0.25))
M("IW_Bldg_PlasterWhite", (0.95, 0.94, 0.91), T("Mortar"), T("Mortar", "Normal"), 0.1, tiling=(0.25, 0.25))
M("IW_Bldg_ConcreteWhite", (0.88, 0.88, 0.86), T("Mortar"), T("Mortar", "Normal"), 0.08, tiling=(0.25, 0.25))
M("IW_Bldg_WhitePanel", (0.95, 0.95, 0.94), T("Panel"), T("Panel", "Normal"), 0.2, tiling=(0.25, 0.25))
M("IW_Bldg_SidingMetal", (0.84, 0.85, 0.86), T("Siding"), T("Siding", "Normal"), 0.35, 0.2, tiling=(0.5, 0.5))
# U2 round 2 (review buildings S2): dark coated galvalume less near-black: tint 0.30-0.33 -> 0.33-0.36 (albedo 0.267 -> 0.294,
# +10 %; small share of the walls: back-land B / J only) and metallic 0.4 -> 0.15 (the Standard shader took 40 % off its diffuse)
M("IW_Bldg_Galvalume", (0.33, 0.34, 0.36), T("Siding"), T("Siding", "Normal"), 0.4, 0.15, tiling=(0.5, 0.5))
# U2 round 2 (review buildings S1, J variety): tinted corrugated siding of back-land workshops / stores (light to mid)
M("IW_Bldg_SidingCream", (0.86, 0.80, 0.66), T("Siding"), T("Siding", "Normal"), 0.35, 0.15, tiling=(0.5, 0.5))
M("IW_Bldg_SidingBlue", (0.62, 0.69, 0.75), T("Siding"), T("Siding", "Normal"), 0.35, 0.15, tiling=(0.5, 0.5))
M("IW_Bldg_SidingGreen", (0.64, 0.71, 0.63), T("Siding"), T("Siding", "Normal"), 0.35, 0.15, tiling=(0.5, 0.5))
M("IW_Bldg_BrickTile", (0.82, 0.70, 0.64), T("BrickTile"), T("BrickTile", "Normal"), 0.15, tiling=(0.5, 0.5),
  note="brown brick tile (W§3.2, W§3.6)")
M("IW_Bldg_BrickRed", (1.0, 0.86, 0.82), T("BrickTile"), T("BrickTile", "Normal"), 0.15, tiling=(0.5, 0.5),
  note="red-brick tile ground floor of the P2 clinic (W§3.3)")
M("IW_Bldg_MosaicWhite", (0.95, 0.94, 0.92), T("Mosaic"), T("Mosaic", "Normal"), 0.3, tiling=(1, 1))
M("IW_Bldg_TimberDark", (1, 1, 1), T("Timber"), T("Timber", "Normal"), 0.15, tiling=(0.5, 0.5))
M("IW_Bldg_Concrete", (0.92, 0.92, 0.90), T("Concrete"), None, 0.05, tiling=(0.25, 0.25))
M("IW_Bldg_Base", (0.62, 0.62, 0.60), T("Mortar"), T("Mortar", "Normal"), 0.05, tiling=(0.25, 0.25),
  note="foundation band; P3: smooth cement mortar (the rough concrete picture was a speckled dark band at the feet of the houses)")
# P3: ceramic siding (yogyo-kei) of the ground floors, three colours of one off-white brick bond, about as bright as the mortar it replaces
M("IW_Bldg_SidingBrickCream", (0.93, 0.84, 0.70), T("SidingBrick"), T("SidingBrick", "Normal"), 0.18, tiling=(1 / 1.82, 1 / 1.82))
M("IW_Bldg_SidingBrickGrey", (0.72, 0.73, 0.73), T("SidingBrick"), T("SidingBrick", "Normal"), 0.18, tiling=(1 / 1.82, 1 / 1.82))
M("IW_Bldg_SidingBrickBrown", (0.66, 0.50, 0.40), T("SidingBrick"), T("SidingBrick", "Normal"), 0.18, tiling=(1 / 1.82, 1 / 1.82))
M("IW_Bldg_Stone", (0.66, 0.64, 0.60), T("Concrete"), None, 0.1, tiling=(0.25, 0.25))

WALL_MAT = {"mortar_beige": "IW_Bldg_MortarBeige", "mortar_grey": "IW_Bldg_MortarGrey", "siding_metal": "IW_Bldg_SidingMetal",
            "galvalume_dark": "IW_Bldg_Galvalume", "white_panel": "IW_Bldg_WhitePanel", "brick_tile": "IW_Bldg_BrickTile",
            "mosaic_white": "IW_Bldg_MosaicWhite", "timber_dark": "IW_Bldg_TimberDark", "concrete_white": "IW_Bldg_ConcreteWhite",
            "plaster_white": "IW_Bldg_PlasterWhite", "none": "IW_Bldg_MortarGrey"}


class _Wall:
    def __init__(self, mb, a, b, z0, z1, mat):
        self.mb, self.a, self.b, self.z0, self.z1, self.mat = mb, a, b, z0, z1, mat
        dx, dy = b[0] - a[0], b[1] - a[1]
        self.L = math.hypot(dx, dy)
        self.d = (dx / self.L, dy / self.L, 0.0) if self.L > 1e-9 else (1.0, 0.0, 0.0)
        self.holes = []

    def emit(self):
        a, d, mb = self.a, self.d, self.mb

        def P(u, z):
            return (a[0] + d[0] * u, a[1] + d[1] * u, z)
        holes = [h for h in self.holes]
        zs = sorted({self.z0, self.z1} | {h[2] for h in holes} | {h[3] for h in holes})
        zs = [z for z in zs if self.z0 - 1e-6 <= z <= self.z1 + 1e-6]
        for zb0, zb1 in zip(zs[:-1], zs[1:]):
            if zb1 - zb0 < 1e-5:
                continue
            cov = sorted((h[0], h[1]) for h in holes if h[2] <= zb0 + 1e-6 and h[3] >= zb1 - 1e-6)
            u = 0.0
            for u0, u1 in cov + [(self.L, self.L)]:
                if u0 - u > 1e-5:
                    mb.poly([P(u, zb0), P(u0, zb0), P(u0, zb1), P(u, zb1)], self.mat)
                u = max(u, u1)


def wallq(mb, a, b, z0, z1, mat):
    """One wall quad from 2D point a to b (outward normal on the right of a->b for a CCW footprint)."""
    w = _Wall(mb, a, b, z0, z1, mat)
    if CTX.walls is not None:
        CTX.walls.append(w)
    else:
        w.emit()


def flush_walls():
    if CTX.rims is not None:
        CTX.rims.flush(CTX.walls or [], rim_look)
    if CTX.walls:
        for w in CTX.walls:
            w.emit()
    CTX.walls = [] if CTX.walls is not None else None


def cut(mb, F, a0, a1, z0, z1):
    """Cut an opening [a0, a1] x [z0, z1] of facade F into a pending wall of mb. False when no wall matches (the caller then
    builds its part proud of the wall, as before U1)."""
    if not CTX.walls:
        return False
    for w in CTX.walls:
        if w.mb is not mb or dot(w.d, F.r) < 0.999:
            continue
        off = sub(F.o, (w.a[0], w.a[1], 0.0))
        if abs(off[0] * w.d[1] - off[1] * w.d[0]) > 1e-3:
            continue
        u0 = dot(off, w.d) + a0
        u1 = dot(off, w.d) + a1
        if u0 < 0.02 or u1 > w.L - 0.02 or z0 < w.z0 - 1e-6 or z1 > w.z1 + 1e-6:
            continue
        if any(not (u1 <= h[0] + 0.01 or u0 >= h[1] - 0.01 or z1 <= h[2] + 0.01 or z0 >= h[3] - 0.01) for h in w.holes):
            return False
        w.holes.append((u0, u1, z0, z1))
        return True
    return False


def holes_on(mb, F):
    """Openings already cut into the pending walls of mb along facade F, in F's coordinates (a0, a1, z0, z1)."""
    out = []
    for w in (CTX.walls or []):
        if w.mb is not mb or dot(w.d, F.r) < 0.999:
            continue
        off = sub(F.o, (w.a[0], w.a[1], 0.0))
        if abs(off[0] * w.d[1] - off[1] * w.d[0]) > 1e-3:
            continue
        base = dot(off, w.d)
        out += [(h[0] - base, h[1] - base, h[2], h[3]) for h in w.holes]
    return out


def free_spot(mb, F, cands, w, z0, z1):
    """First a of cands where [a - w/2, a + w/2] x [z0, z1] is clear of openings and inside the facade, else None."""
    hs = holes_on(mb, F)
    for a in cands:
        if a - w / 2 < 0.05 or a + w / 2 > F.L - 0.05:
            continue
        if not any(h[0] < a + w / 2 + 0.05 and h[1] > a - w / 2 - 0.05 and h[2] < z1 and h[3] > z0 for h in hs):
            return a
    return None


def walls(mb, pts, z0, z1, mat, bevel=0.0):
    """Wall ring; U1: registered as pending quads so windows and doors can cut openings (flushed after the building).
    U1 round 2 (review U1-1 Buildings 5): bevel > 0 cuts every corner with a 45 degree chamfer of that leg (mortar corner bead),
    so the low sun draws the corner line."""
    n = len(pts)
    if bevel <= 0:
        for i in range(n):
            wallq(mb, pts[i], pts[(i + 1) % n], z0, z1, mat)
        return
    def d(i):
        a, b = pts[i], pts[(i + 1) % n]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        return ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
    for i in range(n):
        a, b, e = pts[i], pts[(i + 1) % n], d(i)
        wallq(mb, (a[0] + e[0] * bevel, a[1] + e[1] * bevel), (b[0] - e[0] * bevel, b[1] - e[1] * bevel), z0, z1, mat)
        en = d((i + 1) % n)
        mb.poly([(b[0] - e[0] * bevel, b[1] - e[1] * bevel, z0), (b[0] + en[0] * bevel, b[1] + en[1] * bevel, z0),
                 (b[0] + en[0] * bevel, b[1] + en[1] * bevel, z1), (b[0] - e[0] * bevel, b[1] - e[1] * bevel, z1)], mat)


TRIM_WALLS = {"IW_Bldg_SidingMetal", "IW_Bldg_Galvalume", "IW_Bldg_WhitePanel"}


def corner_finish(mb, W, D, z0, z1, wm, trim_only=False):
    """U1 round 2 (review U1-1 Buildings 5, R§2.3): siding / panel houses get 70 mm L-shaped corner trims 10 mm proud (both legs,
    in the wall's own material); mortar corners are chamfered by walls(bevel=...)."""
    if wm not in TRIM_WALLS and not trim_only:
        return
    dm = dmb(mb)
    for F_ in rect_facades(-W / 2, W / 2, -D / 2, D / 2):
        for a0, a1, t, zt in ((-0.01, 0.07, 0.01, z1), (F_.L - 0.07, F_.L + 0.012, 0.012, z1 - 0.003)):   # r3: legs 10 / 12 mm
            fbox(dm, F_, a0, a1, z0 + 0.012, zt, 0.0, t, wm, extra_skip=[(0, 0, -1)])   # proud; U2: tops 3 mm apart (corner cap)


def wall_covers(mb, F, a0, a1, z):
    """True when a pending wall of mb along facade F covers [a0, a1] at height z (no opening or part on thin air, e.g. at the
    open pilotis or where two wall pieces meet)."""
    for w in (CTX.walls or []):
        if w.mb is not mb or dot(w.d, F.r) < 0.999:
            continue
        off = sub(F.o, (w.a[0], w.a[1], 0.0))
        if abs(off[0] * w.d[1] - off[1] * w.d[0]) > 1e-3:
            continue
        u0 = dot(off, w.d) + a0
        u1 = dot(off, w.d) + a1
        if u0 >= 0.02 and u1 <= w.L - 0.02 and w.z0 - 1e-6 <= z <= w.z1 + 1e-6:
            return True
    return False


def spot(mb, F, occ, cands, w, z0, z1, margin=0.5, gap=0.08):
    """free_spot() that also keeps clear of the parts already hung on this facade (occ: [(a0, a1, z0, z1)]) and of the corners,
    on a stretch of real wall."""
    hs = holes_on(mb, F) + list(occ)
    for a in cands:
        if a is None or a - w / 2 < margin or a + w / 2 > F.L - margin:
            continue
        if not wall_covers(mb, F, a - w / 2, a + w / 2, max(z0, 1.0) if z1 > 1.0 else z1):
            continue
        if not any(h[0] < a + w / 2 + gap and h[1] > a - w / 2 - gap and h[2] < z1 and h[3] > z0 for h in hs):
            return a
    return None


def wall_mat_of(b):
    return WALL_MAT.get(b.get("wall", "mortar_grey"), "IW_Bldg_MortarGrey")


def siding_below(b, wm):
    """P3: material of the ground floor of a younger pitched-roof house (about half of the mortar and panel houses), else None. One seed per house."""
    if b["type"] != "A" or b["roof"] == "hip_tile" or wm not in ("IW_Bldg_MortarBeige", "IW_Bldg_MortarGrey", "IW_Bldg_WhitePanel", "IW_Bldg_PlasterWhite",
                                                                   "IW_Bldg_ConcreteWhite", "IW_Bldg_SidingMetal"):
        return None
    r = own_rng("siding").random()
    if r >= 0.56:
        return None
    if wm == "IW_Bldg_MortarBeige":
        return "IW_Bldg_SidingBrickBrown" if r < 0.19 else "IW_Bldg_SidingBrickCream"
    return "IW_Bldg_SidingBrickBrown" if r < 0.13 else ("IW_Bldg_SidingBrickCream" if r < 0.24 else "IW_Bldg_SidingBrickGrey")


def base_vents(mb, Fs, base, skip):
    """P3: openings of the crawl space (yukashita kanki-ko) in the foundation of a wooden house, 400 x 150 mm with bars, every 2.6 m on three sides."""
    dm = dmb(mb)
    for i, F in enumerate((Fs[0], Fs[1], Fs[3])):
        for a in slots(F.L, 1.0, 3.4):
            if i == 0 and skip[0] - 0.3 < a < skip[1] + 0.3:
                continue
            z0, z1 = base * 0.42, base * 0.42 + 0.15
            frect(dm, F, a - 0.20, a + 0.20, z0, z1, 0.004, "IW_Bldg_SteelDark")
            fbox(dm, F, a - 0.215, a + 0.215, z1, z1 + 0.015, 0.0, 0.014, "IW_Bldg_SteelGrey")
            for k in range(4):
                x = a - 0.12 + 0.08 * k
                frect(dm, F, x - 0.007, x + 0.007, z0, z1, 0.008, "IW_Bldg_SteelGrey")
