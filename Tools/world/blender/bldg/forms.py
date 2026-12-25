"""forms.py - what a detached house is made of: ground and upper floor as rectangles on the 910 mm module, the walls round them, the roofs on them, and openings that
belong to rooms. The recipes (which house has which form) are in form_recipes.py; the roofs' shapes in form_roofs.py. Manual: research/F1_house_forms.md (R1.4 = its section 1.4).

Plan coordinates: u from the flank the door stands at (0) to the other flank (W), v from the street front (0) to the back (D), metres. Sides of a plan: F front, B back,
L the door's flank, R the far flank. When the door is on the right the plan is mirrored: a recipe never has to think of it.
"""
import math

from .core import CTX, M, T, Z, Fa, bevel_slab, compass, dmb, fbox, fprofile, frect, mul, own_rng, pipe4, tube
from .walls import wallq
from . import form_roofs as fr

M("IW_Bldg_MortarSand", (0.80, 0.70, 0.53), T("Mortar"), T("Mortar", "Normal"), 0.08, tiling=(0.25, 0.25), note="sprayed render, sand")
M("IW_Bldg_MortarOlive", (0.62, 0.62, 0.50), T("Mortar"), T("Mortar", "Normal"), 0.08, tiling=(0.25, 0.25), note="sprayed render, olive grey")
M("IW_Bldg_MortarRose", (0.84, 0.69, 0.60), T("Mortar"), T("Mortar", "Normal"), 0.08, tiling=(0.25, 0.25), note="sprayed render, faded salmon")
M("IW_Bldg_MortarBrown", (0.52, 0.44, 0.36), T("Mortar"), T("Mortar", "Normal"), 0.08, tiling=(0.25, 0.25), note="sprayed render, brown")
M("IW_Bldg_MortarBlue", (0.61, 0.67, 0.72), T("Mortar"), T("Mortar", "Normal"), 0.08, tiling=(0.25, 0.25), note="sprayed render, blue grey")
M("IW_Bldg_SidingBrickDark", (0.36, 0.34, 0.33), T("SidingBrick"), T("SidingBrick", "Normal"), 0.2, tiling=(1 / 1.82, 1 / 1.82), note="ceramic siding, charcoal")
M("IW_Bldg_SidingBrickWhite", (0.95, 0.94, 0.91), T("SidingBrick"), T("SidingBrick", "Normal"), 0.2, tiling=(1 / 1.82, 1 / 1.82), note="ceramic siding, off-white")

ROUGH = ("IW_Bldg_Mortar", "IW_Bldg_Plaster", "IW_Bldg_Concrete")      # walls without corner trims
# head of the windows over the floor (ground, upper), storey heights, overhang of eaves and verges, by period (research 1.1 to 1.3)
TIME = {"s40": dict(head=(1.80, 1.80), s1=2.68, eave=0.72, verge=0.42, lower=0.60), "s50": dict(head=(1.80, 1.80), s1=2.75, eave=0.68, verge=0.42, lower=0.58),
        "h1": dict(head=(1.85, 1.95), s1=2.82, eave=0.58, verge=0.40, lower=0.45), "h10": dict(head=(2.00, 2.00), s1=2.88, eave=0.45, verge=0.30, lower=0.35),
        "r1": dict(head=(2.00, 2.00), s1=2.90, eave=0.32, verge=0.22, lower=0.28)}
OLD = ("s40", "s50")
WIDTHS = (0.36, 0.60, 0.74, 1.19, 1.65, 2.56, 3.47)                     # clear widths on the 910 mm module (research 1.2)
OUT = {"F": (0, -1), "R": (1, 0), "B": (0, 1), "L": (-1, 0)}


class Run:
    """One straight stretch of outer wall of one floor, with its facade frame F. lo, hi: from where to where in the plan (u on F and B, v on L and R)."""

    def __init__(self, form, side, floor, line, x0, x1):
        self.form, self.side, self.floor, self.line = form, side, floor, line               # side: the real one of the house frame
        self.F = {"F": lambda: Fa((x0, line, 0), (1, 0, 0), (0, -1, 0), x1 - x0), "B": lambda: Fa((x1, line, 0), (-1, 0, 0), (0, 1, 0), x1 - x0),
                  "R": lambda: Fa((line, x0, 0), (0, 1, 0), (1, 0, 0), x1 - x0), "L": lambda: Fa((line, x1, 0), (0, -1, 0), (-1, 0, 0), x1 - x0)}[side]()
        self.L = x1 - x0
        self.pside = form.plan_side(side)
        a, b = form.pos(side, x0), form.pos(side, x1)
        self.lo, self.hi = min(a, b), max(a, b)
        self.up = self.a(self.hi) > self.a(self.lo)             # does the facade coordinate grow with the plan's
        self.segs, self.occ = [], []
        self.depth = {"F": -line, "B": line, "L": -line, "R": line}[side]                   # how far out it stands
        self.ends = [True, True]                                # convex corners at a = 0 and a = L

    def a(self, pos):
        F, f = self.F, self.form
        x = f.coord(self.side, pos)
        return (x - F.o[0]) * F.r[0] if self.side in "FB" else (x - F.o[1]) * F.r[1]

    def pq(self, a0, a1):
        p, q = self.F.P(a0, 0.0), self.F.P(a1, 0.0)
        return (p[0], p[1]), (q[0], q[1])

    def seg(self, a0, a1):
        for s in self.segs:
            if s.a0 - 1e-6 <= a0 and a1 <= s.a1 + 1e-6:
                return s
        return None


class Seg:
    """Part of a run under one condition: kind flush (floor above or below stands on it), roof (a roof ends on it or starts from it), hang (nothing below / ceiling)."""

    def __init__(self, a0, a1, kind):
        self.a0, self.a1, self.kind, self.z0, self.z1, self.mat, self.col = a0, a1, kind, 0.0, 0.0, None, None


class Form:
    def __init__(self, mb, b, rng, era, a_door, gaps):
        self.mb, self.b, self.rng, self.era = mb, b, rng, era
        self.W, self.D = b["size"]
        self.mirror = a_door > self.W / 2
        self.base = 0.45
        self.t = TIME[era]
        self.p, self.q = self.W / round(self.W / 0.455), self.D / round(self.D / 0.455)
        self.gaps = gaps                    # free metres before each real side
        self.r = own_rng("form")
        self.G, self.Up = [], []            # rectangles of the floors (house frame)
        self.hi, self.lo = [], []           # roof bodies
        self.decks = []
        self.zones, self.columns = [], []
        self.open, self.balconies, self.doors = [], [], []
        self.f2 = self.base + self.t["s1"]
        self.zp = None                      # wall plate of the upper floor
        self.zl = self.f2 - 0.16            # wall plate of the lower roofs
        self.low, self.high, self.accent = None, None, None         # wall materials: ground floor, upper floor, one field that stands out
        self.belt = None                    # (material, height, depth) of the board between the floors
        self.look = {}                      # what a recipe says about the roof: layers and end tiles of the ridge
        self.tile = False
        self.canopies, self.porches, self.inners = [], [], []
        self.post = "IW_Bldg_FasciaBrown"
        self.inset = self.garage = None
        self.door_style, self.door_lim, self.hood = "carved", None, True
        self.hoods, self.back, self.pipes = [], [], []
        self.front_clear = 9.0              # metres of own ground before the front
        self.head = self.t["head"]
        self.runs = []
        self.trim = None
        # which way the plan's sides look, and which of them is the garden side
        self.bear = {self.plan_side(k): compass(Fa((0, 0, 0), (1, 0, 0), (*OUT[k], 0), 1)) for k in "FBLR"}
        self.role = {k: ("N", "E", "S", "W")[int(((v + 45) % 360) // 90)] for k, v in self.bear.items()}
        self.sun = min("FBLR", key=lambda k: abs((self.bear[k] - 180 + 180) % 360 - 180))
        self.shade = {"F": "B", "B": "F", "L": "R", "R": "L"}[self.sun]

    # ------------------------------------------------------------------ plan <-> house frame
    def plan_side(self, k):
        return {"L": "R", "R": "L"}.get(k, k) if self.mirror else k

    real_side = plan_side

    def mu(self, u):
        """Nearest line of the module across the front."""
        return max(0.0, min(self.W, round(u / self.p) * self.p))

    def mv(self, v):
        return max(0.0, min(self.D, round(v / self.q) * self.q))

    def coord(self, side, pos):
        return pos - self.D / 2 if side in "LR" else (self.W / 2 - pos if self.mirror else pos - self.W / 2)

    def pos(self, side, c):
        return c + self.D / 2 if side in "LR" else (self.W / 2 - c if self.mirror else c + self.W / 2)

    def rect(self, u0, u1, v0, v1):
        a, b = sorted((self.coord("F", u0), self.coord("F", u1)))
        return (a, b, v0 - self.D / 2, v1 - self.D / 2)

    def ground(self, u0, u1, v0, v1): self.G.append(self.rect(u0, u1, v0, v1))
    def upper(self, u0, u1, v0, v1): self.Up.append(self.rect(u0, u1, v0, v1))

    def gap(self, k):
        return self.gaps.get(self.real_side(k), 9.0)

    def over(self, k, o):
        """Overhang on a side: not nearer than 0.10 to the middle of the gap to the neighbour (research 1.4)."""
        return max(0.10, min(o, self.gap(k) / 2 - 0.06))

    def plate(self, pitch, eave):
        """Height of the upper wall plate so that the soffit lies a hand over the shutter boxes."""
        s2 = self.head[1] + 0.30 + pitch * eave + 0.18
        self.zp = self.f2 + max(2.48, min(2.90, s2))
        return self.zp

    # ------------------------------------------------------------------ roofs
    def body(self, u0, u1, v0, v1, z, inner=(), low=False, **sides):
        """Roof body over a plan rectangle; sides F, B, L, R as in form_roofs.Body; eaves and verges are cut back where the neighbour is near."""
        s = {}
        for k in "FBLR":
            v = sides.get(k, ("wall",))
            if v[0] == "eave":
                v = ("eave", v[1], self.over(k, v[2]))
            elif v[0] == "verge":
                v = ("verge", min(v[1], self.over(k, v[1])) if v[1] > 0.02 else v[1])
            s[self.real_side(k)] = v
        b = fr.Body(self.rect(u0, u1, v0, v1), z, inner=tuple((self.real_side(k), m) for k, m in inner), **s)
        (self.lo if low else self.hi).append(b)
        return b

    def hip(self, u0, u1, v0, v1, z, pitch, eave, low=False, **sides):
        e = ("eave", pitch, eave)
        return self.body(u0, u1, v0, v1, z, low=low, **{**dict(F=e, B=e, L=e, R=e), **sides})

    def gable(self, u0, u1, v0, v1, z, pitch, eave, verge, axis, low=False, inner=(), **sides):
        """axis "v": the gable looks to the street; "u": the ridge runs along it."""
        e, g = ("eave", pitch, eave), ("verge", verge)
        d = dict(F=g, B=g, L=e, R=e) if axis == "v" else dict(F=e, B=e, L=g, R=g)
        return self.body(u0, u1, v0, v1, z, low=low, inner=inner, **{**d, **sides})

    def irimoya(self, u0, u1, v0, v1, z, pitch, eave, verge, inset, axis, wall):
        """Hip-and-gable roof: a hip all round, a gable over its middle."""
        self.hip(u0, u1, v0, v1, z, pitch, eave)
        e, w = ("eave", pitch, eave), ("verge", verge)
        if axis == "u":
            self.body(u0 + inset, u1 - inset, v0, v1, z, F=e, B=e, L=w, R=w, inner=(("L", wall), ("R", wall)))
        else:
            self.body(u0, u1, v0 + inset, v1 - inset, z, L=e, R=e, F=w, B=w, inner=(("F", wall), ("B", wall)))

    def deck(self, u0, u1, v0, v1, z, kind, **kw):
        """Flat roof of a part of the ground floor that is a terrace: kind box (closed waist wall) or rail."""
        self.decks.append(dict(rect=self.rect(u0, u1, v0, v1), p=(u0, u1), z=z, kind=kind, **kw))

    def canopy(self, u0, u1, depth, z, pitch, ends=0.10):
        """Narrow lower roof along the front wall, over the windows and the door of the ground floor (胴差し庇)."""
        d = self.over("F", depth)
        self.canopies.append(fr.Body(self.rect(u0, u1, 0.0, 0.0), z, F=("eave", pitch, d), L=("verge", min(ends, self.over("L", ends))), R=("verge", min(ends, self.over("R", ends)))))

    def porch_gable(self, u0, u1, v0, v1, z, pitch=0.45):
        b = fr.Body(self.rect(u0, u1, v0, v1), z, F=("verge", 0.26), L=("eave", pitch, 0.20), R=("eave", pitch, 0.24), B=("wall",))
        self.porches.append((b, [self.rect(-0.5, self.W + 0.5, v1, self.D)]))

    def lo_over_door(self):
        """True when a lower roof, a terrace or the upper floor already covers the door."""
        x, y = self.coord("F", 1.1), -self.D / 2
        r = next(q for q in self.runs_of("F", 1) if q.lo - 0.01 <= 1.1 <= q.hi + 0.01)
        y = r.line - 0.3
        return any(b.covers(x, y) for b in self.lo + self.canopies + [p for p, _ in self.porches]) or any(a <= x <= c and d <= y <= e for a, c, d, e in self.Up + [k["rect"] for k in self.decks])

    # ------------------------------------------------------------------ outline of the floors
    def trace(self):
        xs = sorted({round(c, 5) for r in self.G + self.Up for c in r[:2]})
        ys = sorted({round(c, 5) for r in self.G + self.Up for c in r[2:]})
        nx, ny = len(xs) - 1, len(ys) - 1
        def fill(rects):
            return {(i, j) for i in range(nx) for j in range(ny) for x0, x1, y0, y1 in rects
                    if x0 - 1e-6 < (xs[i] + xs[i + 1]) / 2 < x1 + 1e-6 and y0 - 1e-6 < (ys[j] + ys[j + 1]) / 2 < y1 + 1e-6}
        g, u = fill(self.G), fill(self.Up)
        self.cells = (g, u, xs, ys)
        for floor, own, oth in ((1, g, u), (2, u, g)):
            for side, (dx, dy) in OUT.items():
                along = nx if side in "FB" else ny
                for line in range(ny if side in "FB" else nx):
                    k = 0
                    while k < along:
                        at = (lambda i: (i, line)) if side in "FB" else (lambda i: (line, i))
                        def edge(i): return 0 <= i < along and at(i) in own and (at(i)[0] + dx, at(i)[1] + dy) not in own
                        if not edge(k):
                            k += 1; continue
                        k0 = k
                        while edge(k):
                            k += 1
                        c = (xs if side in "FB" else ys)
                        pos = (ys[line + (side == "B")] if side in "FB" else xs[line + (side == "R")])
                        run = Run(self, side, floor, pos, c[k0], c[k])
                        flip = side in "BL"
                        for e, i, step in ((0, k0, -1), (1, k - 1, 1)):        # convex end: nothing of this floor round the corner
                            n = at(i + step)
                            run.ends[e ^ flip] = n not in own
                        parts = []
                        for i in range(k0, k):
                            inn, outn = at(i) in oth, (at(i)[0] + dx, at(i)[1] + dy) in oth
                            kind = ("hang" if outn else "flush" if inn else "roof") if floor == 1 else ("roof" if outn else "flush" if inn else "hang")
                            a0, a1 = (c[i] - c[k0], c[i + 1] - c[k0]) if not flip else (c[k] - c[i + 1], c[k] - c[i])
                            parts.append([a0, a1, kind])
                        parts.sort()
                        for a0, a1, kind in parts:
                            if run.segs and run.segs[-1].kind == kind:
                                run.segs[-1].a1 = a1
                            else:
                                run.segs.append(Seg(a0, a1, kind))
                        self.runs.append(run)

    def runs_of(self, side, floor):
        return sorted((r for r in self.runs if r.pside == side and r.floor == floor), key=lambda r: -r.depth)

    def split(self, run, a):
        for i, s in enumerate(run.segs):
            if s.a0 + 0.02 < a < s.a1 - 0.02:
                n = Seg(a, s.a1, s.kind); s.a1 = a
                n.z0, n.z1, n.mat, n.col = s.z0, s.z1, s.mat, s.col
                run.segs.insert(i + 1, n)
                return

    # ------------------------------------------------------------------ walls
    def lay(self):
        """Outline, material and height of every piece of wall; nothing is built yet, so openings and wall fields can still find their places."""
        self.trace()
        self.zb = self.f2 - 0.16
        for side, floor, p0, p1, mat in self.zones:
            for r in self.runs_of(side, floor):
                for p in (p0, p1):
                    self.split(r, r.a(p))
        for r in self.runs:
            for s in r.segs:
                mid = self.plan_at(r, (s.a0 + s.a1) / 2)
                s.mat = self.low if r.floor == 1 else self.high
                for side, floor, p0, p1, mat in self.zones:
                    if side == r.pside and floor == r.floor and p0 - 0.01 < mid < p1 + 0.01:
                        s.mat = mat or s.mat
                self.levels(r, s)
        for c in self.columns:
            self.column(*c)

    def levels(self, r, s):
        """Lower and upper edge of a piece of wall."""
        if r.floor == 1:
            s.z0 = self.base
            if s.kind == "flush":
                s.z1 = self.zb
            elif s.kind == "hang":
                s.z1 = self.soffit
            else:
                d = self.deck_at(r, (s.a0 + s.a1) / 2)
                s.z1 = (d["z"] if d["kind"] == "box" else d["z"] - 0.18) if d else self.plate_at(self.lo, r, s, self.zl)
        else:
            s.z1 = self.plate_at(self.hi, r, s, self.zp)
            if s.kind == "flush":
                s.z0 = self.zb
            elif s.kind == "hang":
                s.z0 = self.soffit
            else:
                z = [z for t in fr.profile(self.lo, *r.pq(s.a0, s.a1)) for z in (t[1], t[3])]
                s.z0 = min([self.zb] + [min(z) - 0.06] if z else [self.zb])

    def column(self, side, p0, p1, mat=None):
        """One field of wall from the foundation to the eave: the belt stops at it. False when the wall does not go through there."""
        for r in self.runs_of(side, 1):
            for r2 in self.runs_of(side, 2):
                if abs(r2.line - r.line) > 1e-4:
                    continue
                s, s2 = (q.seg(*sorted((q.a(p0) + (0.001 if q.up else -0.001), q.a(p1) - (0.001 if q.up else -0.001)))) for q in (r, r2))
                if s is None or s2 is None or s.kind != "flush" or s2.kind != "flush" or s.col or s2.col:
                    continue
                for q in (r, r2):
                    for p in (p0, p1):
                        self.split(q, q.a(p))
                s, s2 = (next(k for k in q.segs if k.a0 - 0.03 < (q.a(p0) + q.a(p1)) / 2 < k.a1 + 0.03) for q in (r, r2))
                s.col, s2.col = s2, s
                s.z1, s2.z0 = s2.z1, s2.z1              # the ground floor's piece takes it all
                if mat:
                    s.mat = mat
                return True
        return False

    def raise_walls(self):
        """The wall quads (openings are cut into them later), gable triangles, corner beads and trims, soffits under what hangs over, foundation, belts."""
        mb = self.mb
        for r in self.runs:
            for i, s in enumerate(r.segs):
                rough = s.mat.startswith(ROUGH)
                b0 = 0.012 if rough and i == 0 and r.ends[0] else 0.0
                b1 = 0.012 if rough and i == len(r.segs) - 1 and r.ends[1] else 0.0
                if s.z1 - s.z0 > 0.02:
                    wallq(mb, *r.pq(s.a0 + b0, s.a1 - b1), s.z0, s.z1, s.mat)
                roofs = self.lo if (r.floor == 1 and s.kind == "roof") else (self.hi if r.floor == 2 else [])
                self.gable_part(r.F, s.a0, s.a1, s.z1, roofs, s.mat)
            self.corners(r)
            self.feet(r)
        self.soffits()

    def gable_part(self, F, a0, a1, z, roofs, mat):
        """What rises above the plate z: the triangle of a gable, the cheek of a lower roof."""
        p, q = F.P(a0, 0.0), F.P(a1, 0.0)
        for t0, z0, t1, z1 in fr.profile(roofs, (p[0], p[1]), (q[0], q[1])) if roofs else []:
            if max(z0, z1) > z + 0.01:
                pts = [F.P(a0 + t0, z), F.P(a0 + t1, z), F.P(a0 + t1, max(z, z1 - 0.03)), F.P(a0 + t0, max(z, z0 - 0.03))]
                pts = [c for k, c in enumerate(pts) if math.dist(c, pts[k - 1]) > 1e-4]
                if len(pts) > 2:
                    self.mb.poly_n(pts, F.n, mat)

    def plan_at(self, r, a):
        q = r.F.P(a, 0.0)
        return self.pos(r.side, q[0] if r.side in "FB" else q[1])

    def plate_at(self, bodies, r, s, default):
        """Lowest height of the roofs along a piece of wall: up to there it is one quad."""
        p, q = r.pq(s.a0, s.a1)
        z = [z for t in fr.profile(bodies, p, q) for z in (t[1], t[3])]
        return min(z) if z else default

    def deck_at(self, r, a):
        q = r.F.P(a, 0.0, 0.05 if r.floor == 2 else -0.05)
        for d in self.decks:
            x0, x1, y0, y1 = d["rect"]
            if x0 - 0.01 <= q[0] <= x1 + 0.01 and y0 - 0.01 <= q[1] <= y1 + 0.01:
                return d
        return None

    def corners(self, r):
        """Mortar: a 12 mm bead cut off every outer corner, so the low sun draws the line; siding: corner posts 55 mm wide, 10 mm proud."""
        dm = dmb(self.mb)
        for e in (0, 1):
            if not r.ends[e] or not r.segs:
                continue
            s = r.segs[-1 if e else 0]
            if s.z1 - s.z0 < 0.02:
                continue
            if s.mat.startswith(ROUGH):
                if e == 1:                              # once per corner: at the right end of the run seen from outside
                    a = r.L
                    P0, P1 = r.F.P(a - 0.012, 0.0), r.F.P(a, 0.0, -0.012)
                    self.mb.poly_n([(P0[0], P0[1], s.z0), (P1[0], P1[1], s.z0), (P1[0], P1[1], s.z1), (P0[0], P0[1], s.z1)],
                                   (r.F.r[0] + r.F.n[0], r.F.r[1] + r.F.n[1], 0.0), s.mat)
            else:
                a0, a1, t, dz = (-0.010, 0.055, 0.010, 0.0) if e == 0 else (r.L - 0.055, r.L + 0.012, 0.012, 0.003)
                fbox(dm, r.F, a0, a1, s.z0 + 0.012, s.z1 - dz, 0.0, t, self.trim or s.mat, extra_skip=[(0, 0, -1)])

    def feet(self, r):
        """Foundation 20 mm behind the wall, the drip strip over it; belt between the floors where the wall goes on above."""
        dm = dmb(self.mb)
        e0, e1 = (0.02 if r.ends[0] else -0.02), (0.02 if r.ends[1] else -0.02)
        if r.floor == 1:
            self.mb.poly_n([r.F.P(a, z, -0.02) for a, z in ((e0, -0.03), (r.L - e1, -0.03), (r.L - e1, self.base), (e0, self.base))], r.F.n, "IW_Bldg_Base")
            fprofile(dm, r.F, -0.020 if r.ends[0] else 0.0, r.L + (0.024 if r.ends[1] else 0.0),
                     [(-0.02, self.base - 0.012), (0.020, self.base - 0.008), (0.022, self.base + 0.003), (0.0, self.base + 0.014)], "IW_Bldg_Flashing")
            if self.belt:
                mat, w, d = self.belt
                for i, s in enumerate(r.segs):
                    if s.kind == "flush" and not s.col:
                        a0 = s.a0 - (0.020 + 0.002 * (r.side in "LR") if i == 0 and r.ends[0] else 0.0)
                        a1 = s.a1 + (0.020 + 0.002 * (r.side in "LR") if i == len(r.segs) - 1 and r.ends[1] else 0.0)
                        bevel_slab(dm, r.F, a0, a1, self.zb - w / 2, self.zb + w / 2, 0.0, d, mat, bev=0.006)

    @property
    def soffit(self):
        return self.f2 - 0.26

    def soffits(self):
        """Ceiling under parts of the upper floor that stand over nothing, and the floor-level edge round them."""
        g, u, xs, ys = self.cells
        for i, j in sorted(u - g):
            self.mb.poly_n([(xs[i], ys[j], self.soffit), (xs[i + 1], ys[j], self.soffit), (xs[i + 1], ys[j + 1], self.soffit), (xs[i], ys[j + 1], self.soffit)], (0, 0, -1),
                           "IW_Bldg_Soffit")

    # ------------------------------------------------------------------ openings
    def top_of(self, floor):
        return self.base if floor == 1 else self.f2

    def place(self, side, floor, pos, w, h, sill, kind, **kw):
        """Hold a place for an opening. False when there is no wall for it, something is in the way, or a lower roof covers too much of it."""
        need = w / 2 + 0.05
        for r in self.runs_of(side, floor):
            a = r.a(pos)
            s = r.seg(a - need - 0.10, a + need + 0.10) if a - need - 0.10 > -1e-6 and a + need + 0.10 < r.L + 1e-6 else None
            if s is None:
                continue
            if s.col is not None and floor == 2 and s.z1 - s.z0 < 0.02:
                s = s.col                                        # stands in a field that runs over both floors
            z, h1 = self.top_of(floor) + sill, h
            if floor == 1 and sill < 0.06:
                z += 0.06                                       # the frame runs 50 mm round the clear opening: clear of the foundation
            if floor == 2 and s.kind == "roof":
                p, q = r.pq(max(s.a0, a - w / 2 - 0.1), min(s.a1, a + w / 2 + 0.1))
                pr = [c for t in fr.profile(self.lo, p, q) for c in (t[1], t[3])]
                deck = self.deck_at(r, a)
                zmin = deck["z"] + 0.06 if deck else ((max(pr) + 0.20) if pr else self.zb)
                if z < zmin:
                    if kind == "floor" and zmin - z > 0.3:
                        kind = "sash"
                    h1 = h - (zmin - z); z = zmin
                    if h1 < (0.55 if h < 0.75 else 0.72):
                        return False
            zt = z + h1 + 0.06
            if zt > max(s.z1, r_top(s)) - 0.01 or z - 0.06 < s.z0 - 1e-6:
                return False
            m = 0.10
            box = kw.get("shutter")
            if any(a - w / 2 - m < o[1] and a + w / 2 + m > o[0] and z - m < o[3] and zt + (0.24 if box else 0.0) > o[2] for o in r.occ):
                return False
            r.occ.append((a - w / 2 - 0.06, a + w / 2 + 0.06, z - 0.08, zt + (0.24 if box else 0.02)))
            self.open.append(dict(run=r, a=a, z=z, w=w, h=h1, kind=kind, floor=floor, side=side, **kw))
            return True
        return False

    def win(self, side, floor, pos, widths, h, sill, kind, slide=0.5, grid=True, **kw):
        """A window as wide as fits, at pos or up to `slide` beside it."""
        q = (self.p if side in "FB" else self.q) / 2
        for w in (widths if isinstance(widths, (tuple, list)) else (widths,)):
            for d in (0, 1, -1, 2, -2, 3, -3, 4, -4):
                if abs(d * q) <= slide + 1e-6:
                    p = (round(pos / q) * q if grid else pos) + d * q
                    if self.place(side, floor, p, w, h, sill, kind, **kw):
                        return p
        return None

    def reserve(self, side, floor, p0, p1, z0, z1):
        for r in self.runs_of(side, floor):
            a = sorted((r.a(p0), r.a(p1)))
            if a[1] > 0 and a[0] < r.L:
                r.occ.append((a[0], a[1], z0, z1))


def r_top(s):
    return s.col.z1 if s.col is not None and s.z1 - s.z0 < 0.02 else s.z1
