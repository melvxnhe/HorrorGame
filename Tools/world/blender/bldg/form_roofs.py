"""form_roofs.py - the shape of roofs over plans that are more than one rectangle: several roof bodies become one skin with hips, valleys, hip-and-gable ends, lower
roofs that wrap a corner and die against the wall of the upper floor. forms.py says which bodies a house has.

A Body stands on a rectangle of the plan. Each side of it is one of
    ("eave", pitch, overhang)         a slope that falls to this side; it passes through the wall line at plate height z
    ("verge", overhang)               a gable end, or the upper edge of a single slope
    ("wall",)                         the roof ends there against something
and its height at a point is the lowest of its slopes. Where bodies overlap the higher one is seen, so valleys and dormers come by themselves; `blocks` are
rectangles of the plan where the walls of the floor above stand: no roof there, flashing round them.

skin(bodies, blocks) -> faces (one per slope, as convex pieces) and lines (eave, verge, ridge, hip, valley, wall, top). build(...) hands them to the roof kit
(roofs.build_plan), which gives them their cover, eaves, barge boards, gutters and pipes by the period of the house.
"""
import math

from . import roof_shape as rs
from .core import M, own_rng
from .roof_cover import Slope
from .roofs import _high_edge, _look_of, build_plan

M("IW_Bldg_Flashing", (0.42, 0.42, 0.42), None, None, 0.35, 0.2, finish="steel_paint", note="folded sheet: drip strips, edges of terraces")

EPS = 1e-6
SIDES = {"F": (0.0, -1.0), "R": (1.0, 0.0), "B": (0.0, 1.0), "L": (-1.0, 0.0)}        # outward direction of each side, house frame (front = -y)


# ---------------------------------------------------------------------------------------------- plane geometry
def half(poly, a, b, c):
    """Part of a convex polygon where a x + b y + c >= 0."""
    out, n = [], len(poly)
    for i in range(n):
        p, q = poly[i], poly[(i + 1) % n]
        fp, fq = a * p[0] + b * p[1] + c, a * q[0] + b * q[1] + c
        if fp >= -EPS:
            out.append(p)
        if (fp > EPS and fq < -EPS) or (fp < -EPS and fq > EPS):
            t = fp / (fp - fq)
            out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return out


def area(poly):
    return 0.5 * sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly))) if len(poly) > 2 else 0.0


def without(poly, planes):
    """The convex polygon minus the convex region where all planes (a, b, c) are positive: convex pieces."""
    out, rest = [], poly
    for a, b, c in planes:
        o = half(rest, -a, -b, -c)
        if area(o) > 1e-5:
            out.append(o)
        rest = half(rest, a, b, c)
        if area(rest) <= 1e-5:
            break
    return out


class Body:
    def __init__(self, rect, z, F=("wall",), B=("wall",), L=("wall",), R=("wall",), inner=()):
        """rect = (x0, x1, y0, y1) in the house frame, z = height of the wall plate. inner: sides whose gable wall stands on the roof (hip-and-gable, clerestory):
        ((side, wall material), ...)."""
        self.x0, self.x1, self.y0, self.y1 = rect
        self.z, self.spec, self.inner = z, dict(F=F, B=B, L=L, R=R), inner
        at = dict(F=-self.y0, B=self.y1, L=-self.x0, R=self.x1)
        self.slopes = {}            # side: (c, gx, gy): height = c + gx x + gy y
        for k, s in self.spec.items():
            if s[0] == "eave":
                nx, ny = SIDES[k]
                self.slopes[k] = (z + s[1] * at[k], -s[1] * nx, -s[1] * ny)
        o = {k: (s[2] if s[0] == "eave" else s[1] if s[0] == "verge" else 0.0) for k, s in self.spec.items()}
        self.dom = [(self.x0 - o["L"], self.y0 - o["F"]), (self.x1 + o["R"], self.y0 - o["F"]), (self.x1 + o["R"], self.y1 + o["B"]), (self.x0 - o["L"], self.y1 + o["B"])]
        self.box = [(1, 0, -(self.x0 - o["L"])), (-1, 0, self.x1 + o["R"]), (0, 1, -(self.y0 - o["F"])), (0, -1, self.y1 + o["B"])]
        self.over = o

    def h(self, x, y):
        return min(c + gx * x + gy * y for c, gx, gy in self.slopes.values())

    def on(self, x, y, e=1e-4):
        return self.x0 - e <= x <= self.x1 + e and self.y0 - e <= y <= self.y1 + e

    def covers(self, x, y, e=1e-7):
        return all(a * x + b * y + c >= -e for a, b, c in self.box)

    def top(self):
        """Highest point (x, y, z) of the body (middle of its ridge)."""
        best = None
        for i in range(41):
            for j in range(41):
                x, y = self.x0 + (self.x1 - self.x0) * i / 40, self.y0 + (self.y1 - self.y0) * j / 40
                k = (round(self.h(x, y), 4), -abs(i - 20) - abs(j - 20))
                if best is None or k > best[0]:
                    best = (k, (x, y, self.h(x, y)))
        return best[1]


class Face:
    """One slope: point = o + e u + g w, height z + pitch w; w = 0 on the wall line, -over at the eave."""

    def __init__(self, body, side):
        self.body, self.side = body, side
        n = SIDES[side]
        self.g = (-n[0], -n[1]); self.e = (self.g[1], -self.g[0])
        self.pitch, self.over = body.spec[side][1], body.spec[side][2]
        self.o = {"F": (0.0, body.y0), "B": (0.0, body.y1), "L": (body.x0, 0.0), "R": (body.x1, 0.0)}[side]
        self.z = body.z
        k = 1.0 / math.sqrt(1.0 + self.pitch ** 2)
        self.cos = k
        self.s = (self.g[0] * k, self.g[1] * k, self.pitch * k)
        self.n = (-self.pitch * self.g[0] * k, -self.pitch * self.g[1] * k, k)
        self.e3 = (self.e[0], self.e[1], 0.0)
        self.polys = []             # convex pieces in the plan (x, y), counter-clockwise

    def uw(self, p):
        d = (p[0] - self.o[0], p[1] - self.o[1])
        return d[0] * self.e[0] + d[1] * self.e[1], d[0] * self.g[0] + d[1] * self.g[1]

    def xy(self, u, w):
        return self.o[0] + self.e[0] * u + self.g[0] * w, self.o[1] + self.e[1] * u + self.g[1] * w

    def P(self, u, w, h=0.0):
        """Point on the plane, h off it at right angles."""
        x, y = self.xy(u, w)
        return x + self.n[0] * h, y + self.n[1] * h, self.z + self.pitch * w + self.n[2] * h

    def D(self, u, w, dz=0.0):
        """Point straight above (dz > 0) or below the plane."""
        x, y = self.xy(u, w)
        return x, y, self.z + self.pitch * w + dz

    def H(self, x, y):
        return self.z + self.pitch * self.uw((x, y))[1]

    def spans(self, w):
        """Stretches [u0, u1] of the face on the level line w."""
        got = []
        for p in self.polys:
            q = [self.uw(c) for c in p]; us = []
            for i in range(len(q)):
                a, b = q[i], q[(i + 1) % len(q)]
                if (a[1] - w) * (b[1] - w) < 0:
                    us.append(a[0] + (b[0] - a[0]) * (w - a[1]) / (b[1] - a[1]))
                elif abs(a[1] - w) < 1e-6:
                    us.append(a[0])
            if len(us) > 1 and max(us) - min(us) > 1e-4:
                got.append((min(us), max(us)))
        got.sort(); out = []
        for a, b in got:
            if out and a <= out[-1][1] + 2e-3:
                out[-1] = (out[-1][0], max(out[-1][1], b))
            else:
                out.append((a, b))
        return out


# ---------------------------------------------------------------------------------------------- the skin
def skin(bodies, blocks=()):
    faces = []
    for i, b in enumerate(bodies):
        for k, (c, gx, gy) in b.slopes.items():
            poly = b.dom
            for k2, (c2, hx, hy) in b.slopes.items():
                if k2 != k:
                    poly = half(poly, hx - gx, hy - gy, c2 - c)
            polys = [poly] if area(poly) > 1e-5 else []
            for j, o in enumerate(bodies):
                if j == i:
                    continue
                e = 1e-4 if j > i else -1e-4        # equal height: the first body keeps the ground
                reg = list(o.box) + [(hx - gx, hy - gy, c2 - c - e) for c2, hx, hy in o.slopes.values()]
                polys = [q for p in polys for q in without(p, reg)]
            for x0, x1, y0, y1 in blocks:
                polys = [q for p in polys for q in without(p, [(1, 0, -x0), (-1, 0, x1), (0, 1, -y0), (0, -1, y1)])]
            if polys:
                f = Face(b, k); f.polys = [tidy(p) for p in polys]; f.plane = (c, gx, gy)
                f.polys = [p for p in f.polys if not sliver(p)]
                if f.polys:
                    faces.append(f)
    return faces, outline(faces, blocks)


def sliver(p):
    """True for what is left of a slope where another one of the same height begins: under 3 mm wide. It would get hips and valleys of its own."""
    return area(p) < 0.003 * max((math.hypot(c[0] - p[i - 1][0], c[1] - p[i - 1][1]) for i, c in enumerate(p)), default=1.0) + 1e-5


def hull(pts):
    pts = sorted(set((round(x, 6), round(y, 6)) for x, y in pts))
    def half_of(q):
        out = []
        for c in q:
            while len(out) > 1 and (out[-1][0] - out[-2][0]) * (c[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (c[0] - out[-2][0]) <= 1e-7:
                out.pop()
            out.append(c)
        return out[:-1]
    return half_of(pts) + half_of(pts[::-1])


def joined(polys):
    """Convex pieces of one slope put together again where the sum is convex too: every piece costs the tile roof a row of rolls. First those that lie one above the other."""
    polys = [list(q) for q in polys]
    def wide(p, q): return min(max(c[0] for c in p), max(c[0] for c in q)) - max(min(c[0] for c in p), min(c[0] for c in q))
    while True:
        best = None
        for i, p in enumerate(polys):
            for j in range(i):
                h = hull(p + polys[j])
                if len(h) > 2 and abs(abs(area(h)) - abs(area(p)) - abs(area(polys[j]))) < 2e-5:
                    g = wide(p, polys[j])
                    if best is None or g > best[0]:
                        best = (g, i, j, h)
        if best is None:
            return polys
        _, i, j, h = best
        polys[j] = h if area(h) * area(polys[j]) > 0 else h[::-1]
        polys.pop(i)


def tidy(p):
    """Without repeated and collinear corners."""
    q = [c for i, c in enumerate(p) if math.hypot(c[0] - p[i - 1][0], c[1] - p[i - 1][1]) > 1e-5]
    out = []
    for i, c in enumerate(q):
        a, b = q[i - 1], q[(i + 1) % len(q)]
        if abs((c[0] - a[0]) * (b[1] - a[1]) - (c[1] - a[1]) * (b[0] - a[0])) > 1e-7:
            out.append(c)
    return out


def inside(poly, x, y, e=1e-7):
    n = len(poly)
    return all((poly[(i + 1) % n][0] - poly[i][0]) * (y - poly[i][1]) - (poly[(i + 1) % n][1] - poly[i][1]) * (x - poly[i][0]) >= -e for i in range(n))


class Line:
    def __init__(self, kind, face, a, b, other=None):
        self.kind, self.face, self.a, self.b, self.other = kind, face, a, b, other      # a -> b as the edge runs round its face (counter-clockwise)

    def za(self): return self.face.H(*self.a)
    def zb(self): return self.face.H(*self.b)
    def p3(self, dz=0.0): return (*self.a, self.za() + dz), (*self.b, self.zb() + dz)
    def L(self): return math.hypot(self.b[0] - self.a[0], self.b[1] - self.a[1])


def outline(faces, blocks):
    corners = [c for f in faces for p in f.polys for c in p]
    corners += [c for x0, x1, y0, y1 in blocks for c in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    raw = []
    for fi, f in enumerate(faces):
        for p in f.polys:
            for i in range(len(p)):
                a, b = p[i], p[(i + 1) % len(p)]
                dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy)
                if L < 1e-5:
                    continue
                t = sorted({0.0, 1.0} | {k for k in (((c[0] - a[0]) * dx + (c[1] - a[1]) * dy) / L / L for c in corners
                                                     if abs((c[0] - a[0]) * dy - (c[1] - a[1]) * dx) / L < 1e-5) if 1e-5 < k < 1 - 1e-5})
                for t0, t1 in zip(t[:-1], t[1:]):
                    if (t1 - t0) * L < 1e-4:
                        continue
                    q0, q1 = (a[0] + dx * t0, a[1] + dy * t0), (a[0] + dx * t1, a[1] + dy * t1)
                    m = ((q0[0] + q1[0]) / 2 + dy / L * 2e-3, (q0[1] + q1[1]) / 2 - dx / L * 2e-3)       # a point just outside
                    raw.append((*sort_edge(faces, fi, m, q0, q1, blocks), fi, q0, q1))
    out = []
    for kind, oi, fi, a, b in raw:              # join what was cut into pieces
        if kind is None:
            continue
        for l in out:
            if l[0] == kind and l[1] == oi and l[2] == fi:
                d = (b[0] - a[0], b[1] - a[1]); e = (l[4][0] - l[3][0], l[4][1] - l[3][1])
                if abs(d[0] * e[1] - d[1] * e[0]) < 1e-5 * math.hypot(*d) * math.hypot(*e) + 1e-9:
                    if math.hypot(l[4][0] - a[0], l[4][1] - a[1]) < 1e-4:
                        l[4] = b; break
                    if math.hypot(l[3][0] - b[0], l[3][1] - b[1]) < 1e-4:
                        l[3] = a; break
        else:
            out.append([kind, oi, fi, a, b])
    again = True
    while again:                                # a run may have been started at two places
        again = False
        for i, l in enumerate(out):
            for j, k in enumerate(out):
                if i != j and l[:3] == k[:3] and math.hypot(l[4][0] - k[3][0], l[4][1] - k[3][1]) < 1e-4:
                    d, e = (l[4][0] - l[3][0], l[4][1] - l[3][1]), (k[4][0] - k[3][0], k[4][1] - k[3][1])
                    if abs(d[0] * e[1] - d[1] * e[0]) < 1e-5 * math.hypot(*d) * math.hypot(*e) + 1e-9:
                        l[4] = k[4]; out.pop(j); again = True
                        break
            if again:
                break
    return [Line(k, faces[fi], a, b, faces[oi] if oi is not None else None) for k, oi, fi, a, b in out]


def sort_edge(faces, fi, m, q0, q1, blocks):
    """(kind, other face) of one piece of an edge; m = a point just outside its middle."""
    f = faces[fi]
    if any(x0 < m[0] < x1 and y0 < m[1] < y1 for x0, x1, y0, y1 in blocks):
        return "wall", None
    here = f.H(*m)
    best = None
    for i, o in enumerate(faces):
        if i != fi and any(inside(p, *m) for p in o.polys):
            z = o.H(*m)
            if best is None or z > best[0]:
                best = (z, i)
    if any(inside(p, *m) for p in f.polys):
        return None, None
    level = abs(f.H(*q0) - f.H(*q1)) < 1e-4
    if best is not None and abs(best[0] - here) < 0.02:
        z, i = best
        c, gx, gy = faces[i].plane
        if abs(c - f.plane[0]) < 1e-6 and abs(gx - f.plane[1]) < 1e-6 and abs(gy - f.plane[2]) < 1e-6:
            return None, None               # the same plane goes on in another body
        if i < fi:
            return None, None               # told once, by the first of the two
        convex = z < here - 1e-7
        return ("ridge" if level else "hip") if convex else ("fold" if level else "valley"), i
    if best is not None and best[0] > here:
        return "under", None
    n = (q1[1] - q0[1], q0[0] - q1[0])
    down = n[0] * f.g[0] + n[1] * f.g[1]
    if level:
        return ("eave" if down < 0 else "top"), None
    return "verge", None


def height(bodies, x, y, roofed=False):
    """Height of the roof over a point; roofed: only bodies whose walls enclose the point count (the wall line itself counts)."""
    z = [b.h(x, y) for b in bodies if (b.on(x, y) if roofed else b.covers(x, y))]
    return max(z) if z else None


def profile(bodies, p, q):
    """[(t0, z0, t1, z1), ...]: height of the roof along the wall line p -> q (metres from p), None where no body stands."""
    L = math.hypot(q[0] - p[0], q[1] - p[1]); d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
    fn = [(c + gx * p[0] + gy * p[1], gx * d[0] + gy * d[1]) for b in bodies for c, gx, gy in b.slopes.values()]
    ts = {0.0, L}
    for i, (a, m) in enumerate(fn):
        for b, k in fn[:i]:
            if abs(m - k) > 1e-9:
                ts.add((b - a) / (m - k))
    for b in bodies:
        for v, w, o in ((b.x0, d[0], p[0]), (b.x1, d[0], p[0]), (b.y0, d[1], p[1]), (b.y1, d[1], p[1])):
            if abs(w) > 1e-9:
                ts.add((v - o) / w)
    ts = sorted(t for t in ts if -1e-9 <= t <= L + 1e-9)
    out = []
    for a, b in zip(ts[:-1], ts[1:]):
        if b - a < 1e-5:
            continue
        x = (a + (b - a) * 0.25, a + (b - a) * 0.75)
        z = [height(bodies, p[0] + d[0] * t, p[1] + d[1] * t, True) for t in x]
        if None in z:
            continue
        k = (z[1] - z[0]) / (x[1] - x[0])
        out.append((a, z[0] - k * (x[0] - a), b, z[1] + k * (b - x[1])))
    return out


# ---------------------------------------------------------------------------------------------- the skin in the words of the roof kit
CLEAR = 0.065           # tiles end so far before the middle of a valley (level)


def _near(p, q, e=0.02):
    return abs(p[0] - q[0]) < e and abs(p[1] - q[1]) < e


def past_walls(bodies, blocks):
    """Blocks made longer where the wall above stands in one plane with the wall under a verge: the overhang of the lower roof ends at the corner of the upper floor
    instead of running on before its wall and windows."""
    out = []
    for x0, x1, y0, y1 in blocks:
        k = dict(F=0.0, B=0.0, L=0.0, R=0.0)
        for b in bodies:
            if min(x1, b.x1) - max(x0, b.x0) > 0.02 and min(y1, b.y1) - max(y0, b.y0) > 0.02:
                for s, d in (("L", x0 - b.x0), ("R", x1 - b.x1), ("F", y0 - b.y0), ("B", y1 - b.y1)):
                    if abs(d) < 0.02 and b.spec[s][0] in ("verge", "eave"):
                        k[s] = max(k[s], b.over[s] + 0.05)
        out.append((x0 - k["L"], x1 + k["R"], y0 - k["F"], y1 + k["B"]))
    return out


def plan(bodies, blocks=(), real=None):
    """The bodies as one roof_shape.Plan: faces with their eave runs and verges, lines with the kinds of their ends (see roof_shape.plan_of). real = the walls the blocks
    stand for: no flashing beyond them, there the end of the overhang is closed (p.caps)."""
    faces, lines = skin(bodies, blocks)
    p = rs.Plan(None); p.caps = []
    if real is not None:
        for l in [l for l in lines if l.kind == "wall"]:
            t = [i / 200.0 for i in range(201)]
            on = [any(x0 - 0.03 <= x <= x1 + 0.03 and y0 - 0.03 <= y <= y1 + 0.03 for x0, x1, y0, y1 in real) for k in t for x, y in [(l.a[0] + (l.b[0] - l.a[0]) * k, l.a[1] + (l.b[1] - l.a[1]) * k)]]
            def at(k): return l.a[0] + (l.b[0] - l.a[0]) * k, l.a[1] + (l.b[1] - l.a[1]) * k
            if all(on):
                continue
            if not any(on):
                p.caps.append((l.face, l.a, l.b)); lines.remove(l)
                continue
            i, j = on.index(True), len(on) - 1 - on[::-1].index(True)
            a, b = l.a, l.b
            if i > 0:
                p.caps.append((l.face, a, at(t[i]))); l.a = at(t[i])
            if j < len(on) - 1:
                p.caps.append((l.face, at(t[j]), b)); l.b = at(t[j]) if i == 0 else (a[0] + (b[0] - a[0]) * t[j], a[1] + (b[1] - a[1]) * t[j])
    p.z_ridge = max((max(l.za(), l.zb()) for l in lines), default=0.0)
    p.ze = min((l.za() for l in lines if l.kind == "eave"), default=0.0)
    at = {}
    for l in lines:
        for k in (l.a, l.b):
            at.setdefault((round(k[0], 2), round(k[1], 2)), []).append(l)

    def here(q, kinds, but=None):
        return [l for l in lines if l is not but and l.kind in kinds and (_near(l.a, q) or _near(l.b, q))]
    of, shift = {}, {}
    for f in faces:
        f.key = len(of)
        uw = [[f.uw(c) for c in q] for q in f.polys]
        u0 = min(c[0] for q in uw for c in q); o = f.P(u0, -f.over)
        S = Slope(o, f.e, f.pitch)
        val = [l for l in lines if l.kind == "valley" and (l.face is f or l.other is f)]
        polys = []
        for q in f.polys:
            cut = []
            for l in val:                                                       # the cover stops short of the channel
                if not _edge_on(q, l):
                    continue
                dx, dy = l.b[0] - l.a[0], l.b[1] - l.a[1]; n = math.hypot(dx, dy); a, b = -dy / n, dx / n
                if l.other is f:
                    a, b = -a, -b
                cut.append([(-a, -b, a * l.a[0] + b * l.a[1] + CLEAR), (dx / n, dy / n, -(dx * l.a[0] + dy * l.a[1]) / n + 0.01), (-dx / n, -dy / n, (dx * l.b[0] + dy * l.b[1]) / n + 0.01)])
            rest = [q]
            for c in cut:                                                       # only along the channel: the slope may go on past its end
                rest = [k for q in rest for k in without(q, c)]
            polys += [[S.uw(*c) for c in q] for q in map(tidy, rest) if len(q) > 2 and not sliver(q)]
        g = rs.Face(S, joined(polys), f.over); g.high_all = []
        of[f.key] = g; p.faces.append(g)
    for l in lines:
        f, g = l.face, of[l.face.key]; S = g.S
        if l.kind == "eave":
            run = [S.uw(*l.a)[0], S.uw(*l.b)[0], 0.0, 0.0, "wall", "wall"]
            for k, q in ((0, l.a), (1, l.b)):
                o = here(q, ("eave",), l); s = 1 if k == 0 else -1
                if o and o[0].face.side != f.side:
                    u, w = f.uw(q)
                    inner = any(inside(c, *f.xy(u - s * 0.01, w + 0.02)) for c in f.polys)          # does the face run on past the corner higher up: an inner corner
                    run[4 + k] = "valley" if inner else "hip"; run[2 + k] = f.pitch / o[0].face.pitch * (-1 if inner else 1)
                elif here(q, ("verge",)):
                    run[4 + k] = "verge"
                elif here(q, ("valley",)):
                    run[4 + k] = "valley"; run[2 + k] = -1.0
            if run[1] - run[0] > 0.05:
                g.eaves.append(run)
        elif l.kind == "verge":
            (ua, wa), (ub, wb) = S.uw(*l.a), S.uw(*l.b)
            if abs(ua - ub) > 0.02 or abs(wa - wb) < 0.03:
                continue
            sd = 1 if wb > wa else -1
            n = ((l.b[1] - l.a[1]) / l.L(), -(l.b[0] - l.a[0]) / l.L())
            side = max(SIDES, key=lambda k: SIDES[k][0] * n[0] + SIDES[k][1] * n[1])
            g.verges.append((ua, sd, max(0.0, min(wa, wb)), max(wa, wb), f.body.over[side]))
        elif l.kind == "top":
            a, b = sorted((S.uw(*l.a)[0], S.uw(*l.b)[0])); W = S.uw(*l.a)[1]
            n = ((l.b[1] - l.a[1]) / l.L(), -(l.b[0] - l.a[0]) / l.L())
            side = max(SIDES, key=lambda k: SIDES[k][0] * n[0] + SIDES[k][1] * n[1])
            g.high_all.append((a, b, W, f.body.over[side]))
        elif l.kind in ("ridge", "hip"):
            a, b = l.p3() if l.za() <= l.zb() else l.p3()[::-1]
            if l.L() < 0.10:
                continue
            tan = (l.face.pitch + l.other.pitch) / 2 if l.other else l.face.pitch
            if l.kind == "hip":
                p.lines.append(("hip", a, b, max(l.face.pitch, l.other.pitch), "corner" if here(a, ("eave",)) else "wall", "top"))
            else:
                e = ["gable" if here(q, ("verge",)) else "hip" if here(q, ("hip",)) else "wall" if here(q, ("wall",)) else "roof" for q in (a, b)]
                p.lines.append(("ridge", a, b, tan, *e))
        elif l.kind in ("valley", "fold"):
            a, b = l.p3() if l.za() <= l.zb() else l.p3()[::-1]
            if l.L() > 0.05:
                p.lines.append(("valley", a, b, S.tan, S, of[l.other.key].S))
        elif l.kind == "wall":
            a, b = l.p3(); ua, ub = S.uw(*l.a), S.uw(*l.b)
            if l.L() < 0.05:
                continue
            e = l.L(); d = tuple((y - x) / e * 0.012 for x, y in zip(a, b))        # past the corner of the wall it stands on: else its end lies in the plane of the next wall
            if not here(l.a, ("wall",), l):
                a = tuple(x - k for x, k in zip(a, d))
            if not here(l.b, ("wall",), l):
                b = tuple(x + k for x, k in zip(b, d))
            if (ua[0] > ub[0]) if abs(ua[1] - ub[1]) < 0.02 else (ua[1] > ub[1]):
                a, b = b, a
            n = (-(l.b[1] - l.a[1]) / l.L(), (l.b[0] - l.a[0]) / l.L())
            p.lines.append(("wall", a, b, S.tan, n, S))
    for b in bodies:                                                            # 降り棟: along the small gables of a hip-and-gable roof
        for side, _ in b.inner:
            for f in faces:
                if f.body is b and side in "FBLR" and SIDES[side][0] * f.e[0] + SIDES[side][1] * f.e[1]:
                    c = {"F": b.y0, "B": b.y1, "L": b.x0, "R": b.x1}[side]
                    u = f.uw((c, 0.0) if side in "LR" else (0.0, c))[0]
                    w = [f.uw(q)[1] for r in f.polys for q in r]
                    w0 = next((k for k in (0.02 * i for i in range(1, 400)) if any(o.h(*f.xy(u, k)) < f.H(*f.xy(u, k)) - 0.004 for o in bodies if o is not b and o.covers(*f.xy(u, k)))), None)
                    if w0 is not None and max(w) - w0 > 0.35:
                        p.lines.append(("rake", f.P(u, w0), f.P(u, max(w)), f.pitch, of[f.key].S, None))
    return p


def _edge_on(poly, l):
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        if all(abs((c[0] - l.a[0]) * (l.b[1] - l.a[1]) - (c[1] - l.a[1]) * (l.b[0] - l.a[0])) / max(1e-9, l.L()) < 1e-4 for c in (a, b)) and \
           math.hypot(a[0] - b[0], a[1] - b[1]) > 1e-3:
            return True
    return False


def build(mb, bodies, blocks, mat, pipes=False, gutter=True, steps=None, tag="", real=None, **look):
    """Builds a group of bodies with the roof kit. pipes: [(x, y, z_foot)] on the wall line or False. Returns the look."""
    p = plan(bodies, blocks, real)
    lk = _look_of(mat, None, look)
    b = bodies[0]
    if steps is None and lk.style == "jtile":                                   # no single stepped tiles on low roofs: from the ground one sees their front row, not the
        steps = 0                                                               # courses behind it, and they cost four times the rolls
    build_plan(mb, p, lk, own_rng("roof", tag, round(b.x0, 2), round(b.y0, 2), round(b.z, 2)), gutter, pipes or False, 0.0, steps, None, False)
    for g in p.faces:
        for h in g.high_all:
            g.high = h; _high_edge(mb, g, lk)
    for face, a, b in p.caps:                                                   # board on the cut end of an overhang
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L < 0.03:
            continue
        n = ((b[1] - a[1]) / L, -(b[0] - a[0]) / L, 0.0); za, zb = face.H(*a), face.H(*b)
        q = [(a[0], a[1], za - 0.17), (b[0], b[1], zb - 0.17), (b[0], b[1], zb + 0.055), (a[0], a[1], za + 0.055)]
        q = [tuple(c + k * 0.003 for c, k in zip(x, n)) for x in q]             # a hair before the end of the boarding
        o = [tuple(c + k * 0.022 for c, k in zip(x, n)) for x in q]
        mb.poly_n(o, n, lk.barge); mb.poly_n(q, (-n[0], -n[1], 0.0), lk.barge)
        for i, m in ((0, (0, 0, -1)), (2, (0, 0, 1))):
            mb.poly_n([q[i], q[i + 1], o[i + 1], o[i]], m, lk.barge)
        d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L, 0.0)
        mb.poly_n([q[1], q[2], o[2], o[1]], d, lk.barge); mb.poly_n([q[0], q[3], o[3], o[0]], (-d[0], -d[1], 0.0), lk.barge)
    return lk


def inner_gable(mb, b, side, others, mat, sheet=None):
    """Wall under the gable end of a body that stands on other roofs (hip-and-gable end, clerestory): from the roof below up to its own slopes.
    sheet = a material: the covers of one skin stop where another roof stands over them, so the strip under the verge gets a sheet of metal on the lower slope."""
    p, q = {"F": ((b.x0, b.y0), (b.x1, b.y0)), "R": ((b.x1, b.y0), (b.x1, b.y1)), "B": ((b.x1, b.y1), (b.x0, b.y1)), "L": ((b.x0, b.y1), (b.x0, b.y0))}[side]
    own, low = profile([b], p, q), profile(others, p, q) if others else []
    L = math.hypot(q[0] - p[0], q[1] - p[1]); d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
    n = (d[1], -d[0], 0.0)
    if b.spec[side][0] == "wall":                           # the high side of a lean-to: behind the board on its edge, not in one plane with it
        p, q = [(c[0] - n[0] * 0.012, c[1] - n[1] * 0.012) for c in (p, q)]
    for a0, z0, a1, z1 in own:
        for c0, y0, c1, y1 in low:
            t0, t1 = max(a0, c0), min(a1, c1)
            if t1 - t0 < 1e-4:
                continue
            def at(t, u0, v0, u1, v1): return v0 + (v1 - v0) * (t - u0) / (u1 - u0)
            hi = [at(t, a0, z0, a1, z1) - 0.03 for t in (t0, t1)]
            lo = [at(t, c0, y0, c1, y1) - 0.03 for t in (t0, t1)]
            if hi[0] < lo[0] and hi[1] < lo[1]:
                continue
            if hi[0] < lo[0] or hi[1] < lo[1]:              # the wall runs out to nothing on the way
                k = (lo[0] - hi[0]) / ((hi[1] - lo[1]) - (hi[0] - lo[0])); tm = t0 + (t1 - t0) * k; zm = lo[0] + (lo[1] - lo[0]) * k
                tri = [(tm, zm), (t1, lo[1]), (t1, hi[1])] if hi[0] < lo[0] else [(t0, lo[0]), (tm, zm), (t0, hi[0])]
            else:
                tri = [(t0, lo[0]), (t1, lo[1]), (t1, hi[1]), (t0, hi[0])]
            tri = [c for i, c in enumerate(tri) if math.hypot(c[0] - tri[i - 1][0], c[1] - tri[i - 1][1]) > 1e-4]
            if len(tri) > 2:
                mb.poly_n([(p[0] + d[0] * t, p[1] + d[1] * t, z) for t, z in tri], n, mat)
                o = b.over[side] + 0.05
                q4 = [(p[0] + d[0] * t + n[0] * w, p[1] + d[1] * t + n[1] * w) for t, w in ((t0, 0.0), (t1, 0.0), (t1, o), (t0, o))]
                if sheet and o > 0.1 and all(any(k.covers(*c) for k in others) for c in q4):
                    mb.poly_n([(*c, max(k.h(*c) for k in others if k.covers(*c)) + 0.03) for c in q4], (0, 0, 1), sheet)
