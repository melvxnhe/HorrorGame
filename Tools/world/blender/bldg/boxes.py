"""boxes.py - the builder houses of 1998 to 2025 (type B). Contracts: Design/AssetQuality/buildings/MODULES.md.

Nine forms (research/F1_house_forms.md, B1 to B3, A9 to A11), each with parameters; HOUSES says which house of the layout is which. Every form is a body of boxxes (boxkit.Solid)
with its roof; the openings follow the rooms, the compass and the distance to the neighbour; metal parts are painted like the wall. A house that is not in the table gets a form by lot.
"""
import json
import math
import os

from .core import CTX, M, REPO, V, Z, Fa, add, bevel_slab, compass, dmb, dot, fbox, fill_on, frect, mul, norm, own_rng, pipe4, poles_on, props_on, sub, to_local, tube
from .walls import base_look, holes_on, wall_covers
from .windows import style, window
from .roofs import gable_roof_on, pent_roof, roofs_on
from entrances import doorset, intercom
from .balcony import railing
from .fittings import acunit, elec_meter, empty_line, gas_meter, hang_laundry, is_free, lamp_box, pot_plant, services, vent_hood
from .boxkit import BASE_TOP, E, Opening, Solid, boards, box_gutter, coping, finish, pipe_down, soffit_boards, strip, top_rail, trim_of
from .yard import front_yard, yard_cars

M("IW_Bldg_FrpGrey", (0.60, 0.61, 0.60), None, None, 0.2, note="floor of balconies and loggias", finish="plastic")


def W(look):
    """Name of a wall look (wall_looks.py: finish and tone)."""
    return "IW_Bldg_W" + look


WOOD = "IW_Bldg_BoardDeep"                                    # behind the boards of a lining
TILE, DARK, ALU = "IW_Bldg_PorchTileGrey", "IW_Bldg_SteelDark", "IW_Bldg_AluFrame"
S_BLACK, S_WHITE, S_GREY, S_SILVER, S_BRONZE = ("IW_Bldg_Sash" + n for n in ("Black", "White", "Grey", "Silver", "Bronze"))
FOOT = -0.15                                                  # the foundations go into the ground, which is not level
_K, _W = "IW_Bldg_TrimBlack", "IW_Bldg_TrimWhite"
PLAIN = {WOOD, "IW_Bldg_Base", TILE, "IW_Bldg_FrpGrey"} | {"IW_Bldg_WBase_" + t for t in ("Grey", "Light", "Dark")}

# openings: name -> kind, width, height, sill over the floor, grille
OPEN = {
    "floor256": ("floor", 2.56, 2.00, 0.00, 0), "floor165": ("floor", 1.65, 2.00, 0.00, 0), "bal256": ("floor", 2.56, 1.95, 0.05, 0), "bal165": ("floor", 1.65, 1.95, 0.05, 0),
    "sash256": ("sash", 2.56, 1.10, 0.90, 0), "sash165": ("sash", 1.65, 1.10, 0.90, 0), "sash165t": ("sash", 1.65, 1.35, 0.65, 0), "sash119": ("sash", 1.19, 1.10, 0.90, 0), "low165": ("sash", 1.65, 0.90, 1.10, 0),
    "low119": ("sash", 1.19, 0.90, 1.10, 0), "kitchen": ("sash", 1.40, 0.70, 1.30, 1), "ribbon": ("sash", 1.65, 0.50, 1.50, 0), "tall74": ("small", 0.74, 1.10, 0.90, 0),
    "small60": ("small", 0.60, 0.90, 1.10, 0), "square60": ("small", 0.60, 0.60, 1.40, 0), "toilet": ("frosted", 0.60, 0.90, 1.10, 0), "bath": ("frosted", 0.74, 0.70, 1.30, 1),
    "slit": ("slit", 0.36, 1.17, 0.83, 0), "slit2": ("slit", 0.36, 1.37, 0.63, 0), "slit3": ("slit", 0.36, 1.90, 0.10, 0), "fix74": ("fix", 0.74, 1.95, 0.05, 0), "bay": ("bay", 1.65, 1.10, 0.90, 0)}
WET = {"toilet", "bath", "kitchen"}


class _House:
    """One house that is being built."""

    def __init__(self, mb, b, rng, p):
        self.mb, self.dm, self.b, self.p = mb, dmb(mb), b, p
        self.W, self.D = W, D = b["size"]
        self.H = float(b["height"])
        self.split = W * (0.35 + 0.25 * rng.random())          # first draw of the house: it fixes the door (lamps, props and cars of the layout count on it)
        self.door = self.split * 0.5
        self.base = 0.15
        self.x0, self.x1, self.y0, self.y1 = -W / 2, W / 2, -D / 2, D / 2
        self.sol = Solid(self.x0, self.x1, self.y0, self.y1)
        self.f1, self.f2 = 0.50, p.get("f2", 3.30)
        self.main, self.acc = p["main"], p.get("acc", p["main"])
        self.sash = p.get("sash", S_BLACK)
        style().mat = self.sash                                 # one colour of sashes for the whole house: windows, balcony and door follow it
        self.found = "IW_Bldg_W" + base_look()
        self.trim = trim_of(self.main)
        self.r = own_rng("box")
        self.win = own_rng("box windows")
        self.wins, self.caps, self.ceil, self.crowns, self.after = [], [], [], {}, []
        self.top = self.H
        self.gap = [_gap(b, self.sol.Fs[i], i) for i in range(4)]
        self.sun = [math.cos(math.radians(compass(F) - 180.0)) for F in self.sol.Fs]          # 1 = looks south, -1 = north
        self.done = set()                                       # sides whose openings the form gives itself

    def pitch(self, side):
        L = self.sol.Fs[side].L
        return L / round(L / 0.455)

    def snap(self, side, a):
        p = self.pitch(side) / 2
        return round(a / p) * p

    # ---- body
    def body(self, x0, x1, y0, y1, z1, mat, z0=None, top=None, under=None):
        """A volume that stands on its foundation (a strip 20 mm behind the siding)."""
        if z0 is None:
            i = 0.02
            self.sol.add(x0 + i, x1 - i, y0 + i, y1 - i, FOOT, BASE_TOP, self.found, None, None)
            z0 = BASE_TOP
        self.sol.add(x0, x1, y0, y1, z0, z1, mat, top, under or (None if z0 == BASE_TOP else "IW_Bldg_Soffit"))

    def front(self, a0, a1, t0, t1):
        """Plan box from front coordinates: a along, t behind the front."""
        return self.x0 + a0, self.x0 + a1, self.y0 + t0, self.y0 + t1

    def recess(self, a0, a1, dp, z1, lining, soffit=None, floor=0.15, tile=TILE, side_open=None):
        """A porch cut into the front: floor slab, lining; the soffit gets boards where the lining is wood."""
        q = self.front(a0, a1, 0.0, dp)
        self.sol.cut(*q, FOOT, z1, lining, None, soffit or (WOOD if lining == WOOD else "IW_Bldg_Soffit"))
        self.sol.add(*q, FOOT, floor, tile, tile)
        if (soffit or lining) == WOOD:
            self.ceil.append((*q, z1))

    def loggia(self, x0, x1, y0, y1, z1, lining, rail=None, wall=None, t=0.12, up=1.05, sides=("front",)):
        """An open room in the upper floor. rail = colour of a bar railing, wall = material of a closed waist wall."""
        z0 = self.f2 - 0.05
        self.sol.cut(x0, x1, y0, y1, z0, z1, lining, "IW_Bldg_FrpGrey", WOOD if lining == WOOD else "IW_Bldg_Soffit")
        if lining == WOOD:
            self.ceil.append((x0, x1, y0, y1, z1))
        for s in sides:
            q = {"front": (x0, x1, y0, y0 + t), "right": (x1 - t, x1, y0, y1), "left": (x0, x0 + t, y0, y1), "back": (x0, x1, y1 - t, y1)}[s]
            zt = z0 + (up if wall else 0.14)
            self.sol.add(*q, z0, zt, wall or self.main, None)
            self.caps.append((*q, zt + 0.02, trim_of(wall or self.main)))
            if rail:
                i = SIDES_.index(s); F = self.sol.Fs[i]
                p0, p1 = [(q[0], q[2]), (q[1], q[3])]
                a = sorted((dot(sub((*p0, 0), F.o), F.r), dot(sub((*p1, 0), F.o), F.r))); d = -abs(dot(sub(((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, 0), F.o), F.n))
                self.after.append(lambda F=F, a=a, d=d, zt=zt: railing(self.dm, F, a[0] + 0.01, a[1] - 0.01, zt + 0.06, z0 + 1.12, d, rail))

    def box_balcony(self, side, a0, a1, depth, mat, up=1.12, low=0.25, inn=0.0):
        """A balcony with closed waist walls that hangs before a wall, like a drawer."""
        s, t = self.sol, 0.10
        z0, z1 = self.f2 - low, self.f2 - 0.05 + up
        s.add(*s.at(side, a0, a1, -inn, depth - inn), z0, z1, mat, None)
        s.cut(*s.at(side, a0 + t, a1 - t, -inn, depth - inn - t), self.f2 - 0.05, z1, None, "IW_Bldg_FrpGrey")
        for q in (s.at(side, a0, a1, depth - inn - t, depth - inn), s.at(side, a0, a0 + t, -inn, depth - inn - t), s.at(side, a1 - t, a1, -inn, depth - inn - t)):
            self.caps.append((*q, z1 + 0.02, trim_of(mat)))
        F = s.F(side, inn)

        def late():
            G = Fa(F.P(0, 0, depth), F.r, F.n, F.L)
            a = a1 - 0.35 if a1 < F.L / 2 or self.r.random() < 0.5 else a0 + 0.35
            fbox(self.dm, F, a - 0.03, a + 0.03, z0 - 0.05, z0, depth - 0.14, depth - 0.08, trim_of(mat))                 # outlet of the balcony floor
            edge = a1 - 0.07 if a > (a0 + a1) / 2 else a0 + 0.07
            pipe_down(self.dm, F, edge, z0 - 0.03, 0.0, trim_of(mat), d=0.05, r=0.024)
            if fill_on():
                self.laundry(F, a0 + t, a1 - t, depth - t)
        self.after.append(late)

    def laundry(self, F, a0, a1, depth):
        zf = self.f2 - 0.05; zl = zf + 1.62
        for aa in (a0 + 0.35, a1 - 0.35):           # arms that fold down from the wall
            fbox(self.dm, F, aa - 0.02, aa + 0.02, zl - 0.02, zl + 0.16, 0.0, 0.03, ALU)
            pipe4(self.dm, F.P(aa, zl, 0.02), F.P(aa, zl, depth * 0.72), 0.022, ALU)
        tube(self.dm, [F.P(a0 + 0.15, zl + 0.025, depth * 0.62), F.P(a1 - 0.15, zl + 0.025, depth * 0.62)], 0.016, ALU, sides=6, caps=True)
        if self.p.get("wash"):
            hang_laundry(self.dm, F, a0 + 0.3, min(a1 - 0.3, a0 + 0.3 + self.p["wash"]), zl + 0.025, depth * 0.62, V(), clear=depth * 0.3)
        else:
            empty_line(self.dm, F, a0 + 0.3, a1 - 0.3, zl + 0.025, depth * 0.62, own_rng("line", round(a0, 2)))

    # ---- openings
    def put(self, side, a, name, floor=1, inn=0.0, z=None, exact=False, **kw):
        """An opening by name on a storey (1, 2, or a height), its middle on the half module."""
        kind, w, h, sill, grille = OPEN[name]
        f = {1: self.f1, 2: self.f2}.get(floor, floor)
        z = f + sill if z is None else z
        a = a if exact else self.snap(side, a)
        F0 = self.sol.Fs[side]
        a = min(max(a, w / 2 + 0.14), F0.L - w / 2 - 0.14)
        self.wins.append((side, inn, a, z, w, h, name, floor))

        def make(F):
            g = dict(hisashi=None if self.p.get("hoods") else 0.0, small=kind in ("small", "frosted", "slit"), grille=bool(grille) and floor == 1, frame=self.sash, kind=kind, cheap=self.gap[side] < self.p.get("blind", 1.0) and abs(inn) < E)
            g.update(kw)
            window(self.mb, F, a, z, w, h, self.win, **g)
        self.sol.opening(side, a, z, w, h, make, inn)
        return a

    def free(self, side, a, w, z0, z1, m=0.12):
        """No opening of this side in the way."""
        return not any(s == side and abs(aa - a) < (ww + w) / 2 + m and zz < z1 + 0.05 and zz + hh > z0 - 0.05 for s, _, aa, zz, ww, hh, _, _ in self.wins)

    def dress(self, side, lo=0.0, hi=None, upto=None, f1=True, f2=True, inn=0.0):
        """Openings of a wall nobody designed: rooms in a row, by compass and by what stands opposite."""
        F = self.sol.Fs[side]; hi = F.L if hi is None else hi
        L = hi - lo
        if L < 1.5:
            return
        g, s = self.gap[side], self.sun[side]
        r = own_rng("rooms", side)
        n = 1 if L < 3.4 else 2 if L < 7.4 else 3
        mid = [lo + L * (k + 0.5) / n for k in range(n)]
        if n == 2 and r.random() < 0.6:
            q = r.choice((-0.23, 0.23)); mid = [m + q for m in mid]
        if g < 0.9:
            one, two = ["toilet", "square60", "toilet"], ["square60", "small60", "square60"]
        elif s > 0.45:
            one = ["floor165", "sash165", "tall74"] if g > 2.0 else ["sash165", "sash119", "small60"]
            two = ["sash165", "sash165", "small60"]
        elif s > -0.45:
            one = ["kitchen", "sash165", "toilet"] if compass(F) < 180 else ["small60", "sash119", "slit"]
            two = ["sash119", "small60", "sash119"]
        else:
            one, two = ["bath", "kitchen", "toilet"], ["low119", "square60", "small60"]
        if r.random() < 0.5:
            mid = mid[::-1]
        for k, m in enumerate(mid):
            if f1: self.put(side, m, one[k], 1, inn)
            if f2: self.put(side, m, two[k], 2, inn)

    # ---- roofs
    def flat_top(self, x0, x1, y0, y1, top, mat, low="back", t=0.11, cap=None, slope=0.035):
        """Walls that end in a parapet on three sides and the low roof behind it; low = the side without parapet, where the gutter hangs. mat = wall material or a function side -> material.
        Returns the height at which the walls of the low side end."""
        L = (y1 - y0) if low in ("back", "front") else (x1 - x0)
        zl = top - 0.16 - slope * L
        zh = zl + slope * (L - t)
        m = mat if callable(mat) else (lambda s: mat)
        cap = cap or trim_of(m("front"))
        for s, q in (("front", (x0, x1, y0, y0 + t)), ("back", (x0, x1, y1 - t, y1)), ("left", (x0, x0 + t, y0, y1)), ("right", (x1 - t, x1, y0, y1))):
            if s != low:
                self.sol.add(*q, zl, top - 0.03, m(s), None)
        e = 0.03
        a0, a1, b0, b1 = x0 + t, x1 - t, y0 + t, y1 - t
        zz = {"back": (zh, zh, zl, zl), "front": (zl, zl, zh, zh), "left": (zl, zh, zh, zl), "right": (zh, zl, zl, zh)}[low]
        if low == "back": b1 = y1 + e
        elif low == "front": b0 = y0 - e
        elif low == "left": a0 = x0 - e
        else: a1 = x1 + e
        pts = [(a0, b0, zz[0] + 0.03), (a1, b0, zz[1] + 0.03), (a1, b1, zz[2] + 0.03), (a0, b1, zz[3] + 0.03)]
        sl = {"back": (0, -1, 0), "front": (0, 1, 0), "left": (1, 0, 0), "right": (-1, 0, 0)}[low]

        def late():
            self.mb.poly_n(pts, Z, self.p.get("deck", "IW_Roof_MetalDark"), basis=((-sl[1], sl[0], 0.0), sl))
            i = SIDES_.index(low); F0 = self.sol.Fs[i]
            G = {"back": Fa((x1, y1, 0), F0.r, F0.n, x1 - x0), "front": Fa((x0, y0, 0), F0.r, F0.n, x1 - x0), "left": Fa((x0, y1, 0), F0.r, F0.n, y1 - y0), "right": Fa((x1, y0, 0), F0.r, F0.n, y1 - y0)}[low]
            fbox(self.dm, G, t * 0.0 + 0.004, G.L - 0.004, zl - 0.09, zl + 0.028, 0.0, e, cap, extra_skip=[Z])
            box_gutter(self.dm, G, 0.02, G.L - 0.02, zl - 0.005, e, cap)
            a = 0.12 if self.r.random() < 0.5 else G.L - 0.12
            zf = self.p.get("low_foot", 0.0)
            pipe_down(self.dm, G, a, zl - 0.09, zf, cap, swan=0.08)
        self.after.append(late)
        for s, q, ends in (("front", (x0, x1, y0, y0 + t), None), ("back", (x0, x1, y1 - t, y1), None), ("left", (x0, x0 + t, y0 + t, y1 - t), 1), ("right", (x1 - t, x1, y0 + t, y1 - t), 1)):
            if s == low:
                continue
            q = list(q)
            if low == "back" and s in ("left", "right"): q[3] = y1
            if low == "front" and s in ("left", "right"): q[2] = y0
            if low == "left" and s in ("front", "back"): q[0] = x0
            self.caps.append((*q, top, cap))
        return zl

    def roof(self, x0, x1, y0, y1, z, k, axis, pipes=(), eave=0.42, high_eave=None, pipe=None, **kw):
        """A pitched roof with square gutters (roofs.py) and plain pipes; pipes = [(side, a, z_foot)]. Returns the height of its eave edge."""
        m = pipe or self.trim
        _, ze = gable_roof_on(self.mb, x0, x1, y0, y1, z, k, axis, self.p.get("roof", "IW_Roof_MetalDark"), self.main, eave=eave, high_eave=high_eave, pipes=False, gutter_kind="square", tri=False, snow=False,
                              pipe=m, **kw)
        for side, a, zf in pipes:
            self.pipe(side, a, ze, eave, zf, m)
        return ze

    def pipe(self, side, a, ze, eave, zf, m, inn=0.0):
        pipe_down(self.dm, self.sol.F(side, inn), a, ze - 0.125, zf, m, swan=max(0.0, eave - 0.02))

    def crown(self, prof):
        """Walls above the eave under a pitched roof: prof(x, y) = height of the roof plane there; peak = lines where it breaks."""
        self.prof = prof

    def make_crowns(self, z_eave, peaks=()):
        """Goes on with every wall piece that ends at the eave up to the roof; peaks = {side: [a, ...]} where the outline breaks."""
        for (side, inn), row in self.sol.pieces.items():
            F = self.sol.F(side, inn)
            for a0, a1, z0, z1, mat in row:
                if abs(z1 - z_eave) > 0.002:
                    continue
                aa = [a0] + [a for a in dict(peaks).get(side, ()) if a0 + 0.01 < a < a1 - 0.01] + [a1]
                up = [(a, self.prof(*F.P(a, 0.0)[:2])) for a in aa]
                if max(z for _, z in up) - z_eave < 0.01:
                    continue
                pts = [F.P(a0, z_eave), F.P(a1, z_eave)] + [F.P(a, max(z, z_eave)) for a, z in reversed(up)]
                q = []
                for v in pts:
                    if not q or max(abs(v[k] - q[-1][k]) for k in range(3)) > 1e-4:
                        q.append(v)
                if len(q) > 2:
                    self.mb.poly_n(q, F.n, mat)

    # ---- putting it together
    def raise_(self, z_eave=None, peaks=()):
        s = self.sol
        s.raise_(self.mb)
        s.fill_openings()
        if z_eave is not None:
            self.make_crowns(z_eave, peaks)
        finish(s, PLAIN, tops=(lambda x, y: self.prof(x, y) - 0.01) if z_eave is not None else None)
        for (side, inn), row in s.pieces.items():
            for a0, a1, z0, z1, mat in row:
                if mat == WOOD and a1 - a0 > 0.05:
                    boards(self.mb, s.F(side, inn), a0, a1, max(z0, 0.155), z1, d=0.012)
        for x0, x1, y0, y1, z in self.ceil:
            soffit_boards(self.mb, x0, x1, y0, y1, z - 0.010, "x" if x1 - x0 > y1 - y0 else "y")
        for x0, x1, y0, y1, z, m in self.caps:
            coping(self.dm, x0, x1, y0, y1, z, m)
        for f in self.after:
            f()

    def entry(self, a0, a1, dp, z1, kind=None, light=True):
        """The door in the back wall of a recess and what belongs to it."""
        mb, dm, p, r = self.mb, self.dm, self.p, own_rng("entrance")
        F, F2 = self.sol.Fs[0], self.sol.F(0, dp)
        w = 0.9; c = self.door
        room = a1 - (c + w / 2) - 0.12, (c - w / 2) - a0 - 0.12
        sg = 1 if room[0] >= room[1] else -1
        side = 0.26 if light and max(room) > 0.48 else 0.0

        def make(_):
            doorset(mb, F2, c, w, 2.12, self.base, kind or p.get("door", "modern"), r, p.get("door_frame", DARK), side=side, side_at=sg)
        lo, hi = c - w / 2 - (side + 0.05 if side and sg < 0 else 0), c + w / 2 + (side + 0.05 if side and sg > 0 else 0)
        self.sol.open.append(Opening(0, dp, lo - 0.06, hi + 0.06, self.base, self.base + 2.18, make))

        def late():
            # a step before the slab where nothing stands
            s0, s1 = max(a0, c - 0.9), min(a1, c + 0.9)
            nose = 0.34
            for x in yard_cars(self.b, self.W, self.D):
                if x[1] > self.x0 + s0 - 0.1 and x[0] < self.x0 + s1 + 0.1:
                    nose = min(nose, max(0.0, self.y0 - x[3] - 0.10))
            for q in props_on(F, s0 - 0.05, s1 + 0.05, 0.45):
                nose = min(nose, max(0.0, q[2] - 0.06))
            if nose > 0.10:
                bevel_slab(mb, F, s0, s1, 0.0, 0.147, 0.0, nose, TILE, bev=0.012)
            elif nose > 0.03:
                bevel_slab(mb, F, s0, s1, 0.0, 0.147, 0.0, 0.03, TILE, bev=0.008)
            if fill_on():
                V().random()
                if dp > 0.5:
                    lamp_box(dm, self.sol.F(0, dp - 0.12), c, z1 - 0.012, down=True)
                else:
                    x = hi + 0.24 if hi + 0.4 < self.W and self.free(0, hi + 0.24, 0.14, 1.6, 2.1) else lo - 0.24
                    lamp_box(dm, F if not a0 < x < a1 else F2, x, self.base + 1.62)
            fbox(dm, F2, c - 0.36, c + 0.36, self.base + 0.003, self.base + 0.016, 0.12, 0.55, r.choice(("IW_Bldg_SteelBrown", DARK, "IW_Bldg_PlantLeafDark")))
            x = next((x for x in (hi + 0.17, lo - 0.17) if a0 + 0.09 < x < a1 - 0.09), None)
            if x is not None:
                intercom(dm, F2, x, self.base + 1.20)
            else:
                x = a1 + 0.14 if a1 + 0.3 < self.W and self.free(0, a1 + 0.14, 0.12, 1.3, 1.6) else a0 - 0.14
                if 0.08 < x < self.W - 0.08:
                    intercom(dm, F, x, self.base + 1.20)
            free = [(q, k) for q, k in ((a0 + 0.17, lo - a0), (a1 - 0.17, a1 - hi)) if k > 0.42]
            if free and dp > 0.7 and r.random() < 0.7:
                pot_plant(dm, F2, free[0][0], self.base + 0.004, 0.24 + 0.3 * r.random(), r)
        self.after.append(late)

    def lid(self, a0, a1, z, depth, mat=None, t=0.07):
        """A thin flat canopy with a drip and two stays."""
        def late():
            F, dm = self.sol.Fs[0], self.dm
            b0, b1 = a0, a1
            for fa, fd, rr in poles_on(F, a0, a1, z, depth + 0.05):
                if fa < (a0 + a1) / 2: b0 = max(b0, fa + rr + 0.05)
                else: b1 = min(b1, fa - rr - 0.05)
            m = mat or _K
            bevel_slab(self.mb, F, b0, b1, z, z + t, 0.0, depth, m, bev=0.008)
            fbox(dm, F, b0, b1, z - 0.018, z, depth - 0.02, depth, m, skip_back=False)
            fbox(dm, F, b0, b1, z + t, z + t + 0.06, 0.0, 0.012, m)
            for a in (b0 + 0.05, b1 - 0.08):
                pipe4(dm, F.P(a, z + t + 0.55, 0.01), F.P(a, z + t, depth * 0.78), 0.014, m)
        self.after.append(late)

    def services(self, back=2):
        """What hangs on the walls nobody looks at first (fittings.py): meters, one or two coolers, then per wall hoods, waste pipes and lines between its openings; air inlets of the rooms."""
        s, mb = self.sol, self.mb
        r = own_rng("services")
        order = sorted((1, 2, 3), key=lambda k: (self.gap[k] < 0.7, self.sun[k] + (0.4 if k == self.p.get("show") else 0.0) + (0.0 if k == back else 0.15)))
        L = [s.Fs[k].L for k in range(4)]
        room = lambda k, w, z0, z1, cands, m=0.3: next((x for x in cands if m + w / 2 < x < L[k] - m - w / 2 and is_free(mb, s.Fs[k], x - w / 2, x + w / 2, z0, z1, gap=0.05)
                                                        and wall_covers(mb, s.Fs[k], x - w / 2, x + w / 2, 1.2)), None)
        k = order[0]
        if self.gap[k] > 0.5 and self.p.get("gas", True):       # gas=False: one of the many all-electric houses since 2005
            x = room(k, 0.9, 0.0, 1.3, _tries(L[k], r))
            if x is not None:
                gas_meter(mb, s.Fs[k], x)
        k = 1 if self.gap[1] >= self.gap[3] else 3
        if self.gap[k] > 0.5:
            x = room(k, 0.3, 1.5, 2.1, [0.45, 0.65, 0.95] if k == 1 else [L[k] - 0.45, L[k] - 0.65, L[k] - 0.95], 0.2)
            if x is not None:
                elec_meter(mb, s.Fs[k], x)
        n = 0
        for k in order[:2] + order[:1]:
            if self.gap[k] < 0.75 or n == self.p.get("coolers", 1):
                continue
            x = room(k, 1.1, 0.0, 0.8, _tries(L[k], r))
            if x is not None:
                acunit(mb, s.Fs[k], x, 0.08); n += 1
        # one hood per wet room, one air inlet per room (24 h ventilation since 2003), where somebody can see them: the pipes of these houses run inside the walls
        wet = [q for q in self.wins if q[0] and q[1] == 0.0 and q[6] in WET and self.gap[q[0]] > 0.5]
        dry = [q for q in self.wins if q[0] and q[1] == 0.0 and q[6].startswith(("sash", "low", "tall")) and self.gap[q[0]] > 0.5] if CTX.era == "r1" else []
        for row, most, what in ((wet, 3, None), (dry, 2, "air")):
            row = sorted(row, key=lambda q: (-self.gap[q[0]], q[7], q[2]))
            for sd, inn, a, z, w, h, name, floor in row[:most]:
                x = room(sd, 0.24, z + h - 0.25, z + h + 0.1, [a + w / 2 + 0.26, a - w / 2 - 0.26], 0.2)
                if x is not None:
                    vent_hood(mb, s.Fs[sd], x, z + h - 0.20, room=what or ("kitchen" if name == "kitchen" and floor == 1 else "wet"))
        if self.gap[order[0]] > 0.5 and self.p.get("tap", True):
            services(mb, s.Fs[order[0]], BASE_TOP, want={"tap"})


SIDES_ = ("front", "right", "back", "left")


def _tries(L, r):
    v = [0.8 + 0.25 * i for i in range(int((L - 1.4) / 0.25))]
    return v if r.random() < 0.5 else v[::-1]


_NEAR = {}


def _gap(b, F, side):
    """Free metres before a side up to the next building of the layout, 6 at most."""
    if CTX.xf is None:
        return 6.0
    if not _NEAR:
        with open(os.path.join(REPO, "Assets", "Iwatsuki", "Layout", "iwatsuki_layout.json"), encoding="utf-8") as f:
            _NEAR["all"] = [(q["id"], q["center"][0], q["center"][1], math.radians(180 - q.get("facing", 0.0)), q["size"][0] / 2, q["size"][1] / 2) for q in json.load(f)["buildings"] if q.get("size")]
    rot, cx, cy = CTX.xf
    c, s_ = math.cos(rot), math.sin(rot)
    rows = [q for q in _NEAR["all"] if q[0] != b["id"] and abs(q[1] - cx) + abs(q[2] - cy) < 45]
    best = 6.0
    for k in range(5):
        p = F.P(F.L * (0.1 + 0.2 * k), 0.0)
        for i in range(1, 60):
            d = i * 0.1
            if d >= best:
                break
            x, y = p[0] + F.n[0] * d, p[1] + F.n[1] * d
            wx, wy = cx + x * c - y * s_, cy + x * s_ + y * c
            for _, qx, qy, t, hw, hd in rows:
                u, v = wx - qx, wy - qy
                if abs(u * math.cos(t) + v * math.sin(t)) < hw and abs(-u * math.sin(t) + v * math.cos(t)) < hd:
                    best = d; break
    return best


# ================================================================================================ the forms
def _wedge(h):
    """W: one roof plane. fall = "back" (high side to the street) or "front"."""
    p, W, D, H = h.p, h.W, h.D, h.H
    k = p.get("pitch", 0.15)
    high = H - 0.07; low = high - k * D
    ze = low
    fr = p.get("fall", "back") == "front"
    s = h.sol
    h.top = low
    ac = p.get("field")                        # width of the accent field at the door
    dp = p.get("porch", 0.91)
    a0 = 0.0 if p.get("corner") else h.pitch(0) / 2
    a1 = h.snap(0, max(h.door + 0.86, a0 + 1.6))
    if ac:                                     # the field stands at the outline, the rest 70 mm behind it
        ac = h.snap(0, max(ac, a1 + 0.3))
        h.body(h.x0, h.x1, h.y0 + 0.07, h.y1, ze, h.main)
        h.body(h.x0, h.x0 + ac, h.y0, h.y0 + 0.5, ze, h.acc)
    else:
        h.body(h.x0, h.x1, h.y0, h.y1, ze, h.main)
    inn = 0.07 if ac else 0.0
    z1 = 2.62
    lining = p.get("lining", WOOD)
    if dp:
        h.recess(a0, a1, dp, z1, lining)
    if fr:
        h.prof = lambda x, y: low + k * (y - h.y0)
    else:
        h.prof = lambda x, y: high - k * (y - h.y0)
    h.entry(a0, a1, dp, z1)
    R = W - (ac or 0.0)
    if not fr:
        c = h.snap(0, (ac or a1) + (W - (ac or a1)) / 2)
        if p.get("left_balcony"):              # the balcony over the door is its roof
            bw = 3.64; b0 = 0.0
            h.box_balcony(0, b0, b0 + bw, 0.91, p.get("box", h.acc), inn=0.0)
            h.put(0, bw / 2, "bal256", 2)
            h.put(0, c, "floor165" if W - a1 < 4.0 else "floor256", 1, inn)
            h.put(0, (bw + W) / 2 + 0.1, "tall74" if W - bw < 2.6 else "sash119", 2, inn)
        else:
            bw = min(3.64, W - (ac or a1) - 0.25)
            b1 = W - 0.16
            h.box_balcony(0, b1 - bw, b1, 0.91, p.get("box", h.main), inn=inn)
            h.put(0, b1 - bw / 2, "bal256", 2, inn, exact=True)
            h.put(0, b1 - bw / 2, "floor256", 1, inn, exact=True)
            x = h.snap(0, (ac or a1) / 2)
            h.put(0, x, "sash119", 2)
    else:                                      # north front: rows of small windows with one grid
        g = [h.snap(0, a1 + (W - a1) * t) for t in (0.28, 0.76)]
        h.put(0, g[0], "slit3", 1); h.put(0, g[0] + h.pitch(0), "slit3", 1)
        h.put(0, g[1], "kitchen", 1)
        for x in (h.door, g[0] + h.pitch(0) / 2, g[1]):
            h.put(0, x, "low119" if x != h.door else "small60", 2)
        h.lid(a0, a1 + 0.5, z1 + 0.10, 0.95, trim_of(h.main))
    for q in (1, 2, 3):
        h.dress(q)
    h.raise_(ze)
    wood = p.get("eave_wood", True)
    h.roof(h.x0, h.x1, h.y0 + (inn if ac else 0.0), h.y1, low, k, "x", [(0, 0.14, 0.0) if fr else (2, W - 0.14, 0.0)], kind="shed", eave=0.18, verge=0.12, high=1 if fr else -1,
           high_eave=0.12 if fr else 0.45, fascia=p.get("fascia", _K), soffit="IW_Bldg_BoardMid" if wood else "IW_Bldg_Soffit", fascia_h=0.13)


def _slant(h):
    """S: the roof falls along the front; long balcony box; two tones."""
    p, W, D, H = h.p, h.W, h.D, h.H
    k = p.get("pitch", 0.18); up = p.get("up", "right")
    high = H - 0.07; low = high - k * W
    h.top = low
    h.prof = (lambda x, y: low + k * (x - h.x0)) if up == "right" else (lambda x, y: high - k * (x - h.x0))
    dp = 0.91
    a0 = 0.0 if p.get("corner") else h.pitch(0) / 2
    a1 = h.snap(0, max(h.door + 0.80, a0 + 1.55))
    ac = h.snap(0, p.get("field", 0.0) * W) if p.get("field") else 0.0
    if ac:                                     # field on the right side, 80 mm before the rest
        h.body(h.x0, h.x1, h.y0 + 0.08, h.y1, low, h.main)
        h.body(h.x1 - ac, h.x1, h.y0, h.y0 + 0.5, low, h.acc)
        h.body(h.x0, h.x0 + a1 + 0.2, h.y0 + 0.0, h.y0 + 0.5, 2.62 + 0.4, h.main)      # the porch keeps the outline
    else:
        h.body(h.x0, h.x1, h.y0, h.y1, low, h.main)
    h.recess(a0, a1, dp, 2.62, p.get("lining", WOOD), side_open=p.get("corner"))
    h.entry(a0, a1, dp, 2.62)
    inn = 0.08 if ac else 0.0
    sunny = h.sun[0] > -0.3
    if sunny:
        bw = p.get("bal", 4.55); b1 = W - (0.0 if ac else 0.14); b0 = max(0.14, b1 - bw)
        d = 0.91
        h.box_balcony(0, b0, b1, d, p.get("box", h.acc), inn=0.0 if not ac else 0.0)
        c = h.snap(0, a1 + (W - a1) / 2 + 0.1)
        x = (W - ac / 2) if ac else c
        h.put(0, x, "floor256" if W - a1 > 3.1 and (not ac or ac > 2.9) else "floor165", 1, 0.0, exact=bool(ac))
        h.put(0, x, "bal165", 2, 0.0, exact=bool(ac))
        y = b0 + 0.95 if not ac else (b0 + W - ac) / 2
        if x - y > 1.9 and y > b0 + 0.85:
            h.put(0, y, "tall74" if x - y < 2.2 else "bal165", 2, inn)
        elif b0 > 1.2:
            h.put(0, b0 / 2, "small60", 2, inn)
    else:
        for x in (h.door, a1 + (W - a1) * 0.5):
            h.put(0, x, "low119", 2, inn)
        h.put(0, a1 + (W - a1) * 0.5, "sash165", 1, inn)
    for q in (1, 2, 3):
        h.dress(q)
    h.raise_(low)
    h.roof(h.x0, h.x1, h.y0, h.y1, low, k, "y", [(3, 0.14, 0.0) if up == "right" else (1, D - 0.14, 0.0)], kind="shed", eave=0.22, verge=0.28, high=1 if up == "right" else -1, high_eave=0.30,
           fascia=p.get("fascia", _K), soffit="IW_Bldg_Soffit", fascia_h=0.14)


def _gable(h):
    """G: a sharp gable to the street, no eaves, one material; the door under a thin lid."""
    p, W, D, H = h.p, h.W, h.D, h.H
    k = p.get("pitch", 0.5)
    ze = H - 0.08 - k * W / 2
    h.top = ze
    h.prof = lambda x, y: ze + k * (W / 2 - abs(x))
    h.body(h.x0, h.x1, h.y0, h.y1, ze, h.main)
    dp = p.get("porch", 0.28)
    a0, a1 = h.snap(0, h.door - 0.85), h.snap(0, h.door + 0.85)
    if a1 - a0 < 1.5: a1 += h.pitch(0) / 2
    a0 = max(0.16, a0)
    h.recess(a0, a1, dp, 2.55, p.get("lining", WOOD))
    h.entry(a0, a1, dp, 2.55)
    h.lid(a0 - 0.12, a1 + p.get("lid", 0.5), 2.64, 0.9, p.get("lid_mat", _K))
    sunny = h.sun[0] > -0.2
    x = h.snap(0, a1 + (W - a1) / 2 + 0.05)
    if sunny:
        big = W - a1 > 3.05
        h.put(0, x, "floor256" if big else "floor165", 1)
        if p.get("balcony"):
            bw = 2.73 if big else 2.0
            h.box_balcony(0, x - bw / 2, x + bw / 2, 0.80, p["balcony"], low=0.18)
            h.put(0, x, "bal165", 2)
        else:
            h.put(0, x, "sash165t", 2)
        h.put(0, h.door, "sash119", 2)
    else:
        h.put(0, x, "low165", 1)
        h.put(0, x, "sash119", 2); h.put(0, h.door, "sash119", 2)
    for q in (1, 2, 3):
        h.dress(q)
    h.raise_(ze, {0: [W / 2], 2: [W / 2]})
    h.roof(h.x0, h.x1, h.y0, h.y1, ze, k, "y", [(3, D - 0.14 if p.get("pipe_front") else 0.14, 0.0), (1, D - 0.14, 0.0)], eave=0.06, verge=0.07, fascia=h.trim if p.get("same_edge") else _K,
           soffit="IW_Bldg_Soffit", fascia_h=0.12)


def _ridge(h):
    """L: ridge along the street (the builders' plain house around 2000): eaves all round, two tones with a belt, balcony over the full width or none in the north."""
    p, W, D, H = h.p, h.W, h.D, h.H
    k = p.get("pitch", 0.3); k = k if isinstance(k, tuple) else (k, k)
    wr = k[1] * D / (k[0] + k[1])                                # ridge line behind the front
    ze = H - 0.10 - k[0] * wr
    h.top = ze
    h.prof = lambda x, y: ze + min(k[0] * (y - h.y0), k[1] * (h.y1 - y))
    belt = h.f2 - 0.16
    low = p.get("low", h.main)
    h.body(h.x0, h.x1, h.y0, h.y1, belt, low)
    h.body(h.x0, h.x1, h.y0, h.y1, ze, h.main, z0=belt)
    a0 = 0.0 if p.get("corner") else h.pitch(0) / 2
    a1 = h.snap(0, max(h.door + 0.80, a0 + 1.5))
    dp = 0.91
    h.recess(a0, a1, dp, 2.55, p.get("lining", low))
    h.entry(a0, a1, dp, 2.55)
    if h.sun[0] > -0.2:
        x = h.snap(0, a1 + (W - a1) / 2 + 0.05)
        h.put(0, x, "floor256" if W - a1 > 3.05 else "floor165", 1)
        q = h.snap(0, W * 0.27), h.snap(0, W * 0.73)
        for y in q:
            h.put(0, y, "bal165", 2)
        h.box_balcony(0, 0.12 if not p.get("half") else W * 0.45, W - 0.12, 0.91, p.get("box", h.main))
    else:
        x = h.snap(0, a1 + (W - a1) * 0.55)
        h.put(0, x, "bay" if p.get("bay") else "sash165", 1)
        h.put(0, x, "sash165", 2); h.put(0, h.door + 0.1, "low119", 2)
        h.lid(a0 - 0.05, a1 + 0.25, 2.66, 0.75, trim_of(h.main), t=0.09)
    for q in (1, 2, 3):
        h.dress(q)
    h.raise_(ze, {1: [wr], 3: [D - wr]})
    for i, F in enumerate(h.sol.Fs):                             # the belt between the tones
        strip(h.dm, F, -0.02, F.L + 0.02, belt - 0.02, 0.06, 0.022, h.trim)
    h.roof(h.x0, h.x1, h.y0, h.y1, ze, k, "x", [(0, W - 0.14, 0.0), (2, W - 0.14, 0.0)], eave=0.42, verge=0.30, fascia=p.get("fascia", "IW_Bldg_Fascia"), soffit="IW_Bldg_Soffit", pipe=p.get("pipe", "IW_Bldg_Fascia"))


def _hip(h):
    """H: low hipped roof, the ground floor reaches 0.91 further to the street under its own roof (north and west fronts of about 2000)."""
    p, W, D, H = h.p, h.W, h.D, h.H
    k = p.get("pitch", 0.4); sb = 0.91
    al = W if p.get("full", True) else h.snap(0, p.get("part", 0.58) * W)
    zw = h.f2 + 0.46; kp = 0.3                                   # lower roof on the wall
    low = p.get("low", h.main)
    full = al > W - 0.1
    y_up = h.y0 + sb
    ze = H - 0.08 - k * min(W, D - sb) / 2
    h.top = ze
    h.prof = lambda x, y: ze
    zl = zw - kp * sb
    belt = zl if full else h.f2 - 0.16
    h.body(h.x0, h.x1, h.y0, h.y1, min(belt, zl), low)
    if not full:
        h.body(h.x0 + al, h.x1, h.y0, h.y1, ze, h.main, z0=belt)
        h.body(h.x0, h.x0 + al, h.y0, h.y0 + sb, zl, h.main, z0=belt)
    h.body(h.x0, h.x1, y_up, h.y1, ze, h.main, z0=min(belt, zl))
    a0 = 0.0 if p.get("corner") else h.pitch(0) / 2
    a1 = h.snap(0, max(h.door + 0.78, a0 + 1.5))
    h.recess(a0, a1, 0.91 if p.get("deep", True) else 0.2, 2.50, p.get("lining", low))
    h.entry(a0, a1, 0.91 if p.get("deep", True) else 0.2, 2.50)
    x = h.snap(0, a1 + (W - a1) * 0.52)
    north = h.sun[0] < -0.2
    h.put(0, x, ("sash165" if not p.get("bay") else "bay") if north else "floor256" if W - a1 > 3.05 else "floor165", 1)
    if full:
        for y in (h.snap(0, W * 0.25), h.snap(0, W * 0.72)):
            h.put(0, y, "low119" if north else "sash165", 2, sb)
    else:
        h.put(0, al * 0.5, "low119", 2, sb)
        h.put(0, (al + W) / 2, "low119" if W - al > 1.9 else "tall74", 2)
    h.dress(1, f2=False); h.dress(1, lo=sb if full else 0.0, f1=False); h.dress(2)
    h.dress(3, f2=False); h.dress(3, hi=D - sb, f1=False)
    h.raise_()
    F2 = h.sol.F(0, sb)
    wh = p.get("pipe", "IW_Bldg_Fascia")
    pent_roof(h.mb, F2, 0.0, al, zw, sb + 0.32, kp, p.get("roof", "IW_Roof_SlateDark"), ends=(True, True if full else "wall"), wall_d=sb, wall_mat=low if full else h.main, verge=0.22,
              snow=False, fascia="IW_Bldg_Fascia", pipe=wh, soffit="IW_Bldg_Soffit", pipes=False, gutter_kind="square")
    pipe_down(h.dm, h.sol.Fs[0], p.get("low_pipe", 0.14), zw - kp * (sb + 0.32) - 0.125, 0.0, wh, swan=0.30)
    if full:
        e = h.roof(h.x0, h.x1, y_up, h.y1, ze, k, "x", [(2, W - 0.14, 0.0)], kind="hip", eave=0.42, fascia="IW_Bldg_Fascia", soffit="IW_Bldg_Soffit", pipe=wh)
        h.pipe(0, W - 0.14, e, 0.42, zw - 0.1, wh, inn=sb)
    else:                                                        # L plan: the deep half gets its own hip that dies into the main one
        t = dict(eave=0.42, pipes=False, gutter_kind="square", tri=False, snow=False, fascia="IW_Bldg_Fascia", soffit="IW_Bldg_Soffit", pipe=wh, pitch=k, z_eave=ze, kind="hip")
        xa = h.x0 + al
        (_, e), _ = roofs_on(h.mb, [dict(t, x0=h.x0, x1=h.x1, y0=y_up, y1=h.y1, axis="x"), dict(t, x0=xa, x1=h.x1, y0=h.y0, y1=y_up + (W - al), axis="y", ends=("hip", "open"))], h.main, p.get("roof", "IW_Roof_SlateDark"))
        h.pipe(2, W - 0.14, e, 0.42, 0.0, wh); h.pipe(0, W - 0.14, e, 0.42, 0.0, wh)
    if not full:
        for i in (1, 2, 3):
            strip(h.dm, h.sol.Fs[i], -0.02, h.sol.Fs[i].L + 0.02, belt - 0.02, 0.06, 0.022, h.trim)


def _cube(h):
    """C1: a cube with a loggia above and a porch below on the diagonal."""
    p, W, D, H = h.p, h.W, h.D, h.H
    zl = h.flat_top(h.x0, h.x1, h.y0, h.y1, H, h.main)
    h.top = zl
    fld = p.get("ground")                                         # ground floor field right of the porch in a second material, 70 mm behind
    h.body(h.x0, h.x1, h.y0, h.y1, zl, h.main)
    a0 = 0.0 if p.get("corner", True) else 0.3
    a1 = h.snap(0, max(h.door + 0.92, 1.9))
    h.recess(a0, a1, 0.91, 2.66, WOOD, side_open=True)
    h.entry(a0, a1, 0.91, 2.66)
    lw = min(3.64, W - 2.6)
    e = 0.0 if p.get("open_corner") else 0.32
    x1 = h.x1 - e; x0 = x1 - lw
    d = 1.365
    zt = min(h.f2 + 2.45, H - 0.45)
    inn = 0.0
    if fld:
        q = h.front(a1, W, 0.0, 0.07)
        h.sol.cut(*q, FOOT, h.f2 - 0.30, None, None, None)
        h.sol.paint(h.x0 + a1, h.x1, h.y0 + 0.07, h.y0 + 0.6, BASE_TOP, h.f2 - 0.30, fld)
        inn = 0.07
    h.loggia(x0, x1, h.y0, h.y0 + d, zt, p.get("lining", WOOD), rail=p.get("rail"), wall=None if p.get("rail") else h.main, sides=("front", "right") if p.get("open_corner") else ("front",))
    c = (x0 + x1) / 2 - h.x0
    h.put(0, c, "bal256", 2, d, exact=True)
    h.put(0, c, "floor256", 1, inn, exact=True)
    m = (W - lw - e) / 2
    pw = h.pitch(0)
    if W - lw - e > 1.5:
        for t in (-0.5, 0.5):
            h.put(0, m + t * pw * 1.15, "slit2", 2, exact=True)
    else:
        h.put(0, m, "slit2", 2, exact=True)

    def late():
        F2 = h.sol.F(0, d)
        if fill_on():
            h.laundry(F2, x0 - h.x0 + 0.06, x1 - h.x0 - 0.06, d - 0.15)
            lamp_box(h.dm, h.sol.F(0, d - 0.3), c + 0.9, zt - 0.012, down=True)
    h.after.append(late)
    if p.get("open_corner"):
        h.dress(1, lo=d + 0.2, f1=False); h.dress(1, f2=False)
    else:
        h.dress(1)
    h.dress(2); h.dress(3, hi=D - 1.0, f2=False); h.dress(3, f1=False)
    h.raise_()


def _over(h):
    """C2: a light upper box that hangs over a darker ground floor."""
    p, W, D, H = h.p, h.W, h.D, h.H
    of, ob = p.get("out", 0.45), p.get("out_back", 0.0)
    yb = h.y1 + ob
    zb = h.f2 - 0.32
    zl = h.flat_top(h.x0, h.x1, h.y0 - of, yb, H, h.main, low=p.get("low_side", "back"))
    h.top = zl
    low = h.acc
    h.body(h.x0, h.x1, h.y0, h.y1, zb, low)
    i = 0.05                                                      # the ground floor stands 50 mm behind the flanks of the upper box: a line of shadow all round
    h.sol.cut(h.x0, h.x0 + i, h.y0, h.y1, BASE_TOP, zb - 0.0, None, None, None)
    h.sol.cut(h.x1 - i, h.x1, h.y0, h.y1, BASE_TOP, zb - 0.0, None, None, None)
    h.sol.add(h.x0, h.x1, h.y0 - of, yb, zb, zl, h.main, None, WOOD if p.get("soffit_wood", True) else "IW_Bldg_Soffit")
    a0, a1 = max(0.25, h.snap(0, h.door - 0.9)), h.snap(0, h.door + 0.9)
    h.recess(a0, a1, 0.46, zb, WOOD)
    h.entry(a0, a1, 0.46, zb)
    if p.get("soffit_wood", True):
        h.ceil.append((h.x0, h.x1, h.y0 - of, h.y0, zb))
    x = h.snap(0, a1 + (W - a1) * 0.52)
    sunny = h.sun[0] > -0.2
    if sunny:
        h.put(0, x, "floor165", 1); h.put(0, x, "sash165t", 2, -of); h.put(0, h.door, "sash119", 2, -of)
    elif p.get("trio"):                                           # the staircase behind three tall slits, a small square over the door, a wide sill window below
        for t in (-1, 0, 1):
            h.put(0, x + t * 0.66, "slit2", 2, -of, exact=True)
        h.put(0, h.door, "square60", 2, -of); h.put(0, x, "low165", 1)
    else:                                                         # north: one ribbon under the parapet, a slit pair below
        h.put(0, x - h.pitch(0) / 2, "slit3", 1); h.put(0, x + h.pitch(0) / 2, "slit3", 1)
        h.put(0, x, "ribbon", 2, -of); h.put(0, h.door + 0.1, "ribbon", 2, -of)
    if ob:                                                        # the garden side is the sunny one: glass below, an open loggia above
        lw = 3.64; s0 = (W - lw) - 0.55
        q = h.sol.at(2, s0, s0 + lw, ob - 1.30, ob)
        h.loggia(q[0], q[1], q[2], q[3], min(h.f2 + 2.40, zl - 0.25), p.get("lining", WOOD), rail=p.get("rail", DARK), sides=("back",))
        c = s0 + lw / 2
        h.put(2, c, "bal256", 2, 1.30 - ob, exact=True)
        h.put(2, c, "floor256", 1, exact=True)
        h.put(2, s0 / 2 + 0.02, "sash119" if s0 > 1.6 else "tall74", 2, -ob)
        h.put(2, s0 / 2 + 0.25, "kitchen" if s0 > 1.7 else "tall74", 1)
        h.ceil.append((h.x0, h.x1, h.y1, yb, zb))
        h.after.append(lambda: h.laundry(h.sol.F(2, 1.30 - ob), s0 + 0.05, s0 + lw - 0.05, 1.15) if fill_on() else None)
    else:
        h.dress(2)
    for q in (1, 3):
        h.dress(q, f1=False)
        F = h.sol.Fs[q]
        for sd, inn, a, z, w, hh, name, fl in [t for t in h.wins if t[0] == q and t[7] == 2]:      # below: under the same axes, small
            h.put(q, a, "toilet" if h.gap[q] < 1.2 or h.sun[q] < 0 else "sash119", 1, i)
    h.raise_()


def _frame(h):
    """C3: a dark metal frame round a field of light wall and wood, two storeys high."""
    p, W, D, H = h.p, h.W, h.D, h.H
    zl = h.flat_top(h.x0, h.x1, h.y0, h.y1, H, h.main)
    h.top = zl
    h.body(h.x0, h.x1, h.y0, h.y1, zl, h.main)
    t = 0.30; d = 1.05
    m = h.snap(0, h.door + 1.05)                                  # between the hall and the rooms
    zt = H - 0.62
    zf = h.f2 - 0.05
    # hall: two storeys, wood
    q = h.front(t, m, 0.0, d)
    h.sol.cut(*q, FOOT, zt, WOOD, None, WOOD)
    h.sol.add(*q, FOOT, 0.15, TILE, TILE)
    h.ceil.append((*q, zt))
    h.entry(t, m, d, zt)
    # rooms: a light wall, a terrace under a loggia
    q = h.front(m, W - t, 0.0, d)
    h.sol.cut(*q, FOOT, zt, h.acc, None, WOOD)
    h.ceil.append((*q, zt))
    h.sol.add(*q, FOOT, 0.32, "IW_Bldg_FrpGrey", "IW_Bldg_FrpGrey")
    h.sol.add(*h.front(m - 0.10, W - t, 0.0, d), h.f2 - 0.33, zf, h.main, "IW_Bldg_FrpGrey", WOOD)
    h.ceil.append((*h.front(m - 0.10, W - t, 0.0, d), h.f2 - 0.33))
    h.sol.add(*h.front(m - 0.10, m, 0.0, d), zf, zt, h.main)      # fin between the two
    c = (m + W - t) / 2
    h.put(0, c, "floor256", 1, d, exact=True)
    h.put(0, c, "bal256", 2, d, exact=True)
    h.put(0, (t + m) / 2 - 0.05, "fix74", 2, d, z=h.f2 + 0.25, exact=True)

    def late():
        F = h.sol.Fs[0]
        railing(h.dm, F, m + 0.02, W - t - 0.02, zf + 0.03, zf + 1.08, -0.07, DARK)
        if fill_on():
            h.laundry(h.sol.F(0, d), m + 0.05, W - t - 0.05, d - 0.15)
    h.after.append(late)
    h.dress(1); h.dress(2); h.dress(3)
    h.raise_()
    if p.get("seams"):                                            # standing seams on the frame and the flank one sees
        for side in range(4):
            for (s, inn), row in h.sol.pieces.items():
                if s != side or inn != 0.0:
                    continue
                F = h.sol.F(s, inn)
                for a0, a1, z0, z1, mat in row:
                    if mat == h.main and z1 - z0 > 0.4:
                        _seams(h, F, a0, a1, z0, z1)


def _seams(h, F, a0, a1, z0, z1, pitch=0.40):
    """Standing seams 22 mm high as folded edges, split round the openings."""
    hs = holes_on(h.mb, F)
    n0 = int(math.ceil((a0 + 0.08) / pitch)); n1 = int((a1 - 0.08) // pitch)
    for i in range(n0, n1 + 1):
        a = i * pitch
        cov = sorted((q[2] - 0.02, q[3] + 0.02) for q in hs if q[0] - 0.02 < a < q[1] + 0.02)
        lo = z0 + (0.02 if z0 < 0.5 else 0.0)
        for c0, c1 in cov + [(z1, z1)]:
            if c0 - lo > 0.05:
                fbox(h.dm, F, a - 0.006, a + 0.006, lo, min(c0, z1), 0.0, 0.022, _K, extra_skip=[Z, (0, 0, -1)])
            lo = max(lo, c1)


def _steps(h):
    """C4: two cubes: a one-storey one with the door before (or beside) the tall one, a terrace on it."""
    p, W, D, H = h.p, h.W, h.D, h.H
    flank = p.get("flank")                                        # the low cube runs along the right side
    zc = h.f2 + 0.02 + 0.42                                       # parapet of the low cube
    deck = h.f2 - 0.06
    sb = p.get("back", 1.82)
    if not flank:
        al = h.snap(0, max(h.door + 1.2, p.get("part", 0.56) * W))
        X = h.front(0.0, al, 0.0, sb)
        zl = h.flat_top(h.x0, h.x1, h.y0, h.y1, H, h.main)
        h.top = zl
        h.body(h.x0, h.x1, h.y0, h.y1, zl, h.main)
        # upper floor steps back over the low cube
        h.sol.cut(*X, deck, H + 0.1, h.main, "IW_Bldg_FrpGrey", None)
        h.caps = [c for c in h.caps if c[2] > h.y0 + 0.01 or c[3] - c[2] > 1.0 and c[0] > h.x0 + 0.5]
        t = 0.11
        x0, x1, y0, y1 = X
        h.sol.add(x0, x1, y0 + sb, y0 + sb + t, zl, H - 0.03, h.main)
        h.sol.add(x1, x1 + t, y0, y0 + sb, zl, H - 0.03, h.main)
        h.sol.paint(x0, x1, y0, y0 + 0.6, BASE_TOP, deck, h.acc)
        h.sol.paint(x0, x0 + 0.6, y0, y0 + sb, BASE_TOP, deck, h.acc)
        for q in ((x0, x1, y0, y0 + t), (x0, x0 + t, y0 + t, y0 + sb)):
            h.sol.add(*q, deck, zc, h.acc)
            h.caps.append((*q, zc + 0.02, trim_of(h.acc)))
        cap = trim_of(h.main)
        h.caps = [c for c in h.caps if not (c[4] == H)]
        h.caps += [(x1, h.x1, y0, y0 + t, H, cap), (x0, x1, y0 + sb, y0 + sb + t, H, cap), (x1, x1 + t, y0 + t, y0 + sb + t, H, cap), (x0, x0 + t, y0 + sb + t, h.y1, H, cap), (h.x1 - t, h.x1, y0 + t, h.y1, H, cap)]
        a0 = 0.0 if p.get("corner") else h.pitch(0) / 2
        a1 = h.snap(0, h.door + 0.86)
        h.recess(a0, a1, 0.91, 2.62, WOOD)
        h.entry(a0, a1, 0.91, 2.62)
        if al - a1 > 1.0:
            h.put(0, (a1 + al) / 2, "slit3" if al - a1 < 1.6 else "tall74", 1)
        c = h.snap(0, (al + W) / 2)
        r = W - al
        h.put(0, c, "floor165" if r > 2.1 else "tall74", 1)
        h.put(0, c, "sash165t" if r > 2.1 else "tall74", 2)
        h.put(0, al * 0.55, "bal165", 2, sb)

        def late():
            F = h.sol.Fs[0]
            top_rail(h.dm, F, 0.06, al - 0.03, zc + 0.02, h.f2 + 1.08, -0.055, DARK)
            G = h.sol.Fs[3]
            top_rail(h.dm, G, D - sb + 0.02, D - 0.10, zc + 0.02, h.f2 + 1.077, -0.055, DARK)
            if fill_on():
                pot_plant(h.dm, h.sol.F(0, sb), 0.45, deck + 0.004, 0.5, h.r)
        h.after.append(late)
        h.dress(1); h.dress(2)
        h.dress(3, hi=D - 1.0, f2=False); h.dress(3, hi=D - sb, f1=False)
        h.raise_()
        return
    al = p.get("wing", 1.82)
    xw = h.x1 - al
    zl = h.flat_top(h.x0, xw, h.y0, h.y1, H, h.main)
    h.top = zl
    h.body(h.x0, h.x1, h.y0, h.y1, deck, h.acc)
    h.sol.add(h.x0, xw, h.y0, h.y1, deck - 0.12, zl, h.main, None)
    h.sol.add(xw - 0.001 + 0.001, h.x1, h.y0, h.y1, deck - 0.01, deck, h.acc, "IW_Bldg_FrpGrey")
    h.sol.paint(h.x0, xw, h.y0, h.y1, BASE_TOP, deck, h.main)
    t = 0.11
    for q in ((xw, h.x1, h.y0, h.y0 + t), (h.x1 - t, h.x1, h.y0 + t, h.y1 - t), (xw, h.x1, h.y1 - t, h.y1)):
        h.sol.add(*q, deck, zc, h.acc)
        h.caps.append((*q, zc + 0.02, trim_of(h.acc)))
    a0 = h.pitch(0) / 2
    a1 = h.snap(0, h.door + 0.9)
    h.recess(a0, a1, 0.91, 2.62, WOOD)
    h.entry(a0, a1, 0.91, 2.62)
    h.put(0, W - al / 2 - 0.02, "tall74", 1)
    h.put(0, (a1 + W - al) / 2, "slit3", 1) if W - al - a1 > 0.8 else None
    for x in (h.door, W - al - 0.75):
        h.put(0, x, "low119" if x == h.door else "tall74", 2)
    F1 = h.sol.Fs[1]
    for y in (D * 0.27, D * 0.73):
        h.put(1, y, "floor165", 1); h.put(1, y, "bal165", 2, al)

    def late():
        F = h.sol.Fs[1]
        top_rail(h.dm, F, 0.06, D - 0.06, zc + 0.02, h.f2 + 1.08, -0.055, DARK)
        for i, G in ((0, h.sol.Fs[0]), (2, h.sol.Fs[2])):
            b0, b1 = (W - al + 0.03, W - 0.10) if i == 0 else (0.10, al - 0.03)
            top_rail(h.dm, G, b0, b1, zc + 0.02, h.f2 + 1.077, -0.055, DARK)
        if fill_on():
            h.laundry(h.sol.F(1, al), D * 0.45, D * 0.98, 1.2)
    h.after.append(late)
    h.dress(2, lo=al); h.dress(3)
    h.raise_()


# ================================================================================================ which house is which
HOUSES = {
    # the row on route 122, seen from the street
    "b_r122n_03": (_wedge, dict(main=W("Groove_White"), acc=W("Ledge_Umber"), field=2.5)),
    "b_r122n_09": (_cube, dict(wash=1.6, main=W("Kakunami_Black"))),
    "b_r122n_10": (_gable, dict(main=W("Roller_White"), pitch=0.5, balcony=W("Spandrel_Wood"), lid=0.5)),
    "b_r122n_15": (_ridge, dict(wash=1.3, main=W("Groove_Ivory"), low=W("SmallTile_Cream"), sash=S_WHITE, pitch=0.25, f2=3.25, roof="IW_Roof_SlateDark", pipe=_W)),
    "b_r122s_04": (_hip, dict(main=W("Stucco_Sand"), low=W("BrickBoard_Brown"), sash=S_BRONZE, pitch=0.35, full=False, part=0.60, f2=3.20, roof="IW_Roof_SlateGrey")),
    "b_r122s_05": (_wedge, dict(main=W("Kakunami_Silver"), fall="front", lining=WOOD, eave_wood=False, porch=0.91, gas=False)),
    # back lanes
    "b_mound_boxhouse": (_frame, dict(main=W("Kakunami_Black"), acc=W("Roller_White"))),
    "b_mlse_00": (_over, dict(wash=2.2, main=W("Groove_White"), acc=W("Ledge_Umber"), out=0.30, out_back=0.75, low_side="left", show=2)),
    "b_mlnw_00": (_slant, dict(main=W("Ledge_Grey"), acc=W("Groove_Ivory"), box=W("Groove_Ivory"), sash=S_WHITE, pitch=0.15, up="left", f2=3.25, roof="IW_Roof_Galvalume", gas=False)),
    "b_mlnw_03": (_slant, dict(main=W("Roller_White"), acc=W("Spandrel_Wood"), box=W("Spandrel_Wood"), pitch=0.18, up="left", bal=4.10, gas=False, tap=False, blind=2.0)),
    "b_rrd_01": (_gable, dict(main=W("Groove_Blue"), sash=S_WHITE, pitch=0.4, f2=3.20, lining=WOOD, lid_mat=_W, pipe_front=True)),
    "b_rrd_02": (_hip, dict(main=W("Groove_Beige"), low=W("Ledge_Umber"), sash=S_BRONZE, pitch=0.38, f2=3.25, full=True, bay=True, low_pipe=7.42, roof="IW_Roof_SlateGrey")),
    "b_rrd_04": (_ridge, dict(main=W("Groove_Ivory"), low=W("Ledge_Stone"), sash=S_GREY, pitch=(0.30, 0.30), f2=3.20, roof="IW_Roof_SlateGrey", pipe=_W)),
    "b_p6l_03": (_ridge, dict(main=W("Groove_White"), low=W("BrickBoard_Red"), box=W("Groove_White"), sash=S_BRONZE, pitch=0.35, half=True, f2=3.25, roof="IW_Roof_SlateDark")),
    "b_p6l_06": (_wedge, dict(wash=1.8, main=W("Roller_Greige"), acc=W("Groove_White"), box=W("Groove_White"), left_balcony=True, pitch=0.14, f2=3.20)),
    "b_p1sl_02": (_hip, dict(main=W("Groove_White"), low=W("Ledge_Grey"), sash=S_GREY, pitch=0.35, full=True, f2=3.25, roof="IW_Roof_SlateDark")),
    "b_southl_00": (_slant, dict(wash=1.4, main=W("Groove_Beige"), acc=W("BrickBoard_Brown"), box=W("Groove_Beige"), sash=S_WHITE, field=0.52, pitch=0.13, up="right", f2=3.20)),
    "b_lbl_01": (_steps, dict(main=W("Stucco_WarmGrey"), acc=W("Groove_White"), f2=3.25, gas=False, tap=False)),
    # on their own
    "b_p2se2_00": (_cube, dict(main=W("Roller_White"), ground=W("Ledge_Umber"), open_corner=True, rail=DARK)),
    "b_u2_b_018": (_steps, dict(main=W("Groove_Ivory"), acc=W("BrickBoard_Brown"), sash=S_WHITE, flank=True, f2=3.20, gas=False, tap=False, blind=3.5)),
    "b_u2_b_020": (_over, dict(main=W("Roller_White"), acc=W("Ledge_Slate"), out=0.55, trio=True)),
    "b_u2_b_024": (_gable, dict(main=W("Stucco_Cream"), sash=S_WHITE, pitch=0.4, f2=3.20, lid_mat=_W, same_edge=True, roof="IW_Roof_SlateGrey")),
}
_PAD = {"b_r122n_10": -1, "b_p2se2_00": -1, "b_mlse_00": -1, "b_u2_b_018": -1, "b_u2_b_024": -1, "b_mlnw_00": 1, "b_u2_b_020": 1}          # side of the parking pad where no car says it


class _First:
    """The house's row for front_yard: its first draw chooses the side of the pad, as it always did."""

    def __init__(self, v):
        self.v, self.r = v, own_rng("yard")

    def __getattr__(self, k):
        return getattr(self.r, k)

    def random(self):
        v, self.v = self.v, None
        return self.r.random() if v is None else v


def build_box_house(mb, b, rng):
    """W§4 B: a builder's house of 1998 to 2025."""
    form, p = HOUSES.get(b["id"], (None, None))
    if form is None:
        r = own_rng("form")
        form, p = r.choice([v for k, v in sorted(HOUSES.items()) if v[1]["main"] != W("Kakunami_Black")])
    h = _House(mb, b, rng, p)
    form(h)
    h.services()
    front_yard(mb, b, _First(0.25 if _PAD.get(b["id"], -1) > 0 else 0.75), h.W, h.D, h.door, yard_cars(b, h.W, h.D) if (b.get("front") or {}).get("parking_pad") else [])
